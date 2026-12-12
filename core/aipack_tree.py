"""Paquet IA (0.60.144, D-O-157): a page handed back as a Word (.docx) or HTML file becomes the Markdown of the package.

The readers (core/aipack_docx.py, core/aipack_html.py) feed this builder with what they read -- text runs with their marks
and links, paragraphs, headings, list items, tables, images, rules, code -- and it builds the page tree of Dynamite
(modules/dynamite/content.py) then writes it in the Markdown of the package (core/aipack_mdout.py), so a Word page goes on
exactly like a .md page: the same checks, the same [[CODE]] links, the same images. A [[CODE]] typed in the text becomes a link.
"""
import re

from . import aipack_links, aipack_mdout

LINK_OK = re.compile(r"^(https?://[^\s\"<>]+|#/[\w/.\-+]*)$")
MAX_LEVEL = 3          # Dynamite headings: 1 to 3
MAX_LIST_DEPTH = 4
MAX_COLS = 30


class Tree:
    def __init__(self, key):
        self.key = key
        self.blocks = []
        self.inline = []
        self.items = []      # list paragraphs waiting to be nested: (ordered, level, inline nodes)
        self.title = ""

    # ------------------------------------------------------------ inline
    def text(self, text, marks=(), href=None):
        """A run of text; a [[CODE]] inside it becomes a link to that artefact."""
        text = str(text or "").replace("\r", "").replace("\t", " ").replace(" ", " ")
        if not text:
            return
        names = [m for m in ("bold", "italic", "underline", "strike", "code") if m in set(marks)]
        link = href if href and LINK_OK.match(href) else None
        pos = 0
        for m in aipack_links.LINK.finditer(text):
            if m.start() > pos:
                self._run(text[pos:m.start()], names, link)
            kind, code, label = m.group(1), m.group(2), (m.group(3) or "")[1:].strip()
            xref = "#/xref/{}/{}{}".format(self.key, code, "/" + kind if kind else "")
            self._run(label or code, [n for n in names if n != "code"], xref)
            pos = m.end()
        if pos < len(text):
            self._run(text[pos:], names, link)

    def _run(self, text, names, link):
        marks = list(names) + ([{"type": "link", "href": link}] if link else [])
        node = {"type": "text", "text": text}
        if marks:
            node["marks"] = marks
        self.inline.append(node)

    def take(self):
        """The inline nodes gathered so far (spaces at both ends trimmed), and a fresh start."""
        nodes, self.inline = self.inline, []
        while nodes and nodes[0]["text"].strip() == "":
            nodes.pop(0)
        while nodes and nodes[-1]["text"].strip() == "":
            nodes.pop()
        if nodes:
            nodes[0] = dict(nodes[0], text=nodes[0]["text"].lstrip())
            nodes[-1] = dict(nodes[-1], text=nodes[-1]["text"].rstrip())
        return nodes

    # ------------------------------------------------------------ blocks
    def _block(self, node):
        self.end_list()
        self.blocks.append(node)

    def paragraph(self, kind="paragraph", level=1):
        nodes = self.take()
        if not nodes:
            return
        if kind == "heading":
            level = max(1, min(MAX_LEVEL, int(level or 1)))
            if not self.title:
                self.title = "".join(n["text"] for n in nodes).strip()[:200]
            self._block({"type": "heading", "level": level, "content": nodes})
        elif kind == "quote":
            self._block({"type": "quote", "content": [{"type": "paragraph", "content": nodes}]})
        else:
            self._block({"type": "paragraph", "content": nodes})

    def list_item(self, ordered, level):
        nodes = self.take()
        if nodes:
            self.items.append((bool(ordered), max(0, min(MAX_LIST_DEPTH - 1, int(level or 0))), nodes))

    def end_list(self):
        entries, self.items = self.items, []
        i = 0
        while i < len(entries):
            node, i = _nest(entries, i, min(e[1] for e in entries[i:]))
            self.blocks.append(node)

    def image(self, src, alt=""):
        self.paragraph()
        self._block({"type": "image", "id": 0, "alt": str(alt or "")[:200], "src": src})

    def code(self, text):
        self.paragraph()
        text = str(text or "").strip("\n")
        if text.strip():
            self._block({"type": "code", "text": text[:20000], "lang": ""})

    def rule(self):
        self.paragraph()
        self._block({"type": "rule"})

    def table(self, rows):
        """rows: [[inline nodes of a cell, ...], ...]; the first row is the header."""
        self.paragraph()
        rows = [r[:MAX_COLS] for r in rows if any(any(n.get("text", "").strip() for n in c) for c in r)]
        if rows:
            width = max(len(r) for r in rows)
            self._block({"type": "table", "header": True, "rows": [r + [[]] * (width - len(r)) for r in rows]})

    def markdown(self):
        self.paragraph()
        self.end_list()
        return aipack_mdout.render({"type": "doc", "content": self.blocks}, self.key, image=lambda node: node.get("src") or "")


def _nest(entries, i, level):
    """One list (bullet or ordered) from entries[i], its deeper items nested in the item above them."""
    ordered = entries[i][0]
    items = []
    while i < len(entries) and entries[i][1] >= level:
        o, lv, nodes = entries[i]
        if lv == level:
            if items and o != ordered:
                break
            items.append([{"type": "paragraph", "content": nodes}])
            i += 1
        else:
            sub, i = _nest(entries, i, lv)
            if items:
                items[-1].append(sub)
            else:
                items.append([sub])
    return {"type": "ordered_list" if ordered else "bullet_list", "items": items}, i
