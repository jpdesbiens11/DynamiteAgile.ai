"""Paquet IA (0.60.144, D-O-157): a wiki page handed back as HTML (.html, .htm), read with the standard library (html.parser).

read(text, key, folder, files) -> (title, markdown, images {path: (bytes, mime)})

Kept: h1-h6 (h4-h6 become level 3), p, div, br, b / strong, i / em, u / ins, s / del / strike, code, a href (web or platform),
ul / ol / li with their levels, table / tr / th / td (first row = header), blockquote, pre, hr, img. An image is a file of the
package (src relative to the page, or to the root of the .zip) or a data: URI (PNG, JPEG, GIF, WebP). Scripts, styles, forms and
everything else are left out: the page is rebuilt from text, never from the HTML itself. A [[CODE]] typed in the text is a link.
"""
import base64
import binascii
import posixpath
import re
from html.parser import HTMLParser

from . import uploads
from .aipack_tree import Tree

SKIP = {"script", "style", "noscript", "template", "svg", "math", "iframe", "object", "button", "select", "textarea", "form"}
INLINE = {"b": "bold", "strong": "bold", "i": "italic", "em": "italic", "u": "underline", "ins": "underline",
          "s": "strike", "del": "strike", "strike": "strike", "code": "code", "kbd": "code", "tt": "code"}
DATA = re.compile(r"^data:(image/(?:png|jpeg|gif|webp));base64,(.+)$", re.S | re.I)
MAX_DATA_IMAGES = 200


class _Html(HTMLParser):
    def __init__(self, key, folder, files, base):
        super().__init__(convert_charrefs=True)
        self.tree = Tree(key)
        self.folder, self.files, self.base = folder, files, base
        self.images = {}
        self.marks = []
        self.links = []
        self.lists = []           # stack of « ol » / « ul »
        self.skip = 0
        self.pre = None           # text of a <pre> being read
        self.heading = None
        self.quote = 0
        self.table = None         # rows being read
        self.row = None
        self.title, self.in_title = "", False
        self.count = 0

    # ------------------------------------------------------------ helpers
    def _flush(self):
        if self.table is not None:
            return
        if self.lists:
            self.tree.list_item(self.lists[-1] == "ol", len(self.lists) - 1)
        elif self.heading:
            self.tree.paragraph("heading", self.heading)
        else:
            self.tree.paragraph("quote" if self.quote else "paragraph")

    def _image(self, attrs):
        src, alt = (attrs.get("src") or "").strip(), attrs.get("alt") or attrs.get("title") or ""
        data = None
        m = DATA.match(src)
        if m and self.count < MAX_DATA_IMAGES:
            try:
                data = base64.b64decode(re.sub(r"\s+", "", m.group(2)), validate=True)
            except (binascii.Error, ValueError):
                data = None
            if data and uploads.sniff_image(data):
                self.count += 1
                src = "{}/img-{}.{}".format(self.folder, self.count, uploads.IMAGE_TYPES[uploads.sniff_image(data)][0])
                self.images[src] = (data, uploads.sniff_image(data))
            else:
                return
        elif src and not src.startswith(("http://", "https://", "//", "data:")):
            path = posixpath.normpath(posixpath.join(self.base, src.split("?")[0].split("#")[0])).lstrip("./")
            src = path if path in self.files else src.lstrip("./")
        else:
            return  # a picture of the web is never fetched (no outbound call)
        if self.table is not None:
            self.tree.text(" ({}) ".format(alt or "image"))
            return
        self._flush()
        self.tree.image(src, alt)

    # ------------------------------------------------------------ parser
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = True
        elif tag == "pre":
            self._flush()
            self.pre = []
        elif tag in INLINE:
            self.marks.append(INLINE[tag])
        elif tag == "a":
            self.links.append(attrs.get("href") or None)
        elif tag == "br":
            self.handle_data(" " if self.pre is None else "\n")
        elif tag == "img":
            self._image(attrs)
        elif tag == "hr":
            self._flush()
            self.tree.rule()
        elif re.match(r"^h[1-6]$", tag):
            self._flush()
            self.heading = min(3, int(tag[1]))
        elif tag in ("ul", "ol"):
            self._flush()
            self.lists.append(tag)
        elif tag == "li":
            self._flush()
        elif tag == "blockquote":
            self._flush()
            self.quote += 1
        elif tag == "table":
            self._flush()
            self.table = []
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.tree.take()
        elif tag in ("p", "div", "section", "article", "dd", "dt", "figure", "figcaption", "header", "footer", "main"):
            self._flush()

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag == "title":
            self.in_title = False
        elif tag == "pre" and self.pre is not None:
            text, self.pre = "".join(self.pre), None
            self.tree.code(text)
        elif tag in INLINE and INLINE[tag] in self.marks:
            self.marks.reverse()
            self.marks.remove(INLINE[tag])
            self.marks.reverse()
        elif tag == "a" and self.links:
            self.links.pop()
        elif re.match(r"^h[1-6]$", tag):
            self._flush()
            self.heading = None
        elif tag in ("ul", "ol") and self.lists:
            self._flush()
            self.lists.pop()
            if not self.lists:
                self.tree.end_list()
        elif tag == "li":
            self._flush()
        elif tag == "blockquote":
            self._flush()
            self.quote = max(0, self.quote - 1)
        elif tag in ("td", "th") and self.row is not None:
            self.row.append(self.tree.take())
        elif tag == "tr" and self.table is not None and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            rows, self.table = self.table, None
            self.tree.table(rows)
        elif tag in ("p", "div", "section", "article", "dd", "dt", "figure", "figcaption", "header", "footer", "main"):
            self._flush()

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_title:
            self.title += data
            return
        if self.pre is not None:
            self.pre.append(data)
            return
        text = re.sub(r"\s+", " ", data)
        if text:
            href = next((h for h in reversed(self.links) if h), None)
            self.tree.text(text, self.marks, href)


def read(text, key, folder, files=(), base=""):
    parser = _Html(key, folder, set(files), base)
    parser.feed(str(text or ""))
    parser.close()
    parser._flush()
    md = parser.tree.markdown()
    return (parser.title.strip() or parser.tree.title)[:200], md, parser.images
