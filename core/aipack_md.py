"""Markdown read back into a Dynamite page body, for the AI package of a Space (0.60.144, D-O-157). The inverse of
core/aipack_mdout.py, with its markers ([[CODE]], > [!NOTE], {{ticket:…}}, {{status:…}}, ++…++, {{color:…|…}}).

The result is a plain JSON tree that modules/dynamite/content.py validates like any page saved from the editor: nothing here is
trusted, the page route still refuses what the whitelist refuses. HTML is never read (it stays text).
  parse(md, key, resolve, image) -> body
    key       the Space key (links [[CODE]] become #/xref/<KEY>/<CODE>)
    resolve   resolve(code) -> the code to write (a « +F1 » of the package becomes the real F12), or the code itself
    image     image(src, alt) -> an image block, or None (the line stays a paragraph with its text)
"""
import re

LIST = re.compile(r"^( *)([-*+]|\d{1,3}[.)])(?: +|$)(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([\w+#.\-]{0,20})")
RULE = re.compile(r"^ {0,3}([-*_])( *\1){2,} *$")
IMAGE = re.compile(r"^!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)\s*$")
SEPARATOR = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
CALLOUT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(.*)$", re.I)
PANELS = {"NOTE": "note", "TIP": "success", "IMPORTANT": "info", "WARNING": "warning", "CAUTION": "warning"}
SPECIAL = re.compile(r"^\{\{(toc|children|ticket:([A-Z][A-Z0-9]{1,9}-\d+))\}\}\s*$")
LINK_OK = re.compile(r"^(https?://[^\s\"<>]+|#/[\w/.\-]*)$")
XREF_IN = re.compile(r"^(?:([a-z_]+):)?([+\w.\-]{1,40})(?:\|(.*))?$", re.S)
STATUS = re.compile(r"^status:([^|}]{1,40})\|(gray|blue|green|yellow|red)$")
COLORS = ("red", "orange", "green", "blue", "purple", "gray")
PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")
TASK = re.compile(r"^\[([ xX])\]\s+")


class _Inline:
    def __init__(self, key, resolve):
        self.key, self.resolve, self.codes = key, resolve or (lambda c: c), []

    def run(self, s):
        out = []
        self._parse(s, frozenset(), None, None, out)
        return _merge(out)

    def _text(self, out, text, marks, link, color):
        if text:
            out.append(_node(text, marks, link, color))

    def _parse(self, s, marks, link, color, out):
        buf, i, n = [], 0, len(s)

        def flush():
            self._text(out, "".join(buf), marks, link, color)
            buf.clear()
        while i < n:
            ch = s[i]
            if ch == "\\" and i + 1 < n and s[i + 1] in PUNCT:
                buf.append(s[i + 1])
                i += 2
                continue
            if ch == "`":
                ticks = len(s[i:]) - len(s[i:].lstrip("`"))
                close = s.find("`" * ticks, i + ticks)
                while close != -1 and close + ticks < n and s[close + ticks] == "`":
                    close = s.find("`" * ticks, close + ticks + 1)
                if close != -1:
                    code = s[i + ticks:close]
                    if ticks > 1 and code.startswith(" ") and code.endswith(" ") and code.strip():
                        code = code[1:-1]
                    flush()
                    self._text(out, code, marks | {"code"}, link, color)
                    i = close + ticks
                    continue
            if s.startswith("[[", i):
                close = s.find("]]", i + 2)
                m = XREF_IN.match(s[i + 2:close]) if close != -1 else None
                if m:
                    flush()
                    kind, code, label = m.group(1), m.group(2), m.group(3)
                    real = self.resolve(code) or code
                    self.codes.append(real)
                    href = "#/xref/{}/{}{}".format(self.key, real, "/" + kind if kind else "")
                    if real.startswith("+"):  # an item of the package not created yet: the text stays, the link comes later
                        href = link
                        label = label or s[i:close + 2]
                    self._text(out, (label or "").strip() or real, marks, href, color)
                    i = close + 2
                    continue
            if s.startswith("{{", i):
                close = s.find("}}", i + 2)
                inner = s[i + 2:close] if close != -1 else ""
                st = STATUS.match(inner)
                if st:
                    flush()
                    out.append({"type": "status", "text": st.group(1).strip() or "?", "color": st.group(2)})
                    i = close + 2
                    continue
                if inner.startswith("color:") and "|" in inner and inner[6:inner.index("|")] in COLORS:
                    flush()
                    self._parse(inner[inner.index("|") + 1:], marks, link, inner[6:inner.index("|")], out)
                    i = close + 2
                    continue
            if s.startswith("![", i):
                end = _bracket(s, i + 1)
                if end != -1 and end + 1 < n and s[end + 1] == "(" and s.find(")", end) != -1:
                    buf.append(s[i + 2:end])  # an image inside a sentence: its text only (an image is a block of its own)
                    i = s.find(")", end) + 1
                    continue
            if ch == "[" and not s.startswith("[[", i):
                end = _bracket(s, i)
                if end != -1 and end + 1 < n and s[end + 1] == "(":
                    close = s.find(")", end + 2)
                    href = s[end + 2:close].strip().strip("<>") if close != -1 else ""
                    if close != -1 and " " not in href:
                        flush()
                        self._parse(s[i + 1:end], marks, href if LINK_OK.match(href) else link, color, out)
                        i = close + 1
                        continue
            if ch == "<" and s.startswith(("<http://", "<https://"), i):
                close = s.find(">", i)
                href = s[i + 1:close] if close != -1 else ""
                if href and LINK_OK.match(href):
                    flush()
                    self._text(out, href, marks, href, color)
                    i = close + 1
                    continue
            hit = self._delim(s, i, marks)
            if hit:
                mark, size, close = hit
                flush()
                self._parse(s[i + size:close], marks | {mark}, link, color, out)
                i = close + size
                continue
            buf.append(ch)
            i += 1
        flush()

    def _delim(self, s, i, marks):
        for token, mark in (("**", "bold"), ("__", "bold"), ("~~", "strike"), ("++", "underline"), ("*", "italic"), ("_", "italic")):
            if not s.startswith(token, i) or mark in marks:
                continue
            if token == "*" and s.startswith("**", i):
                continue
            after = s[i + len(token):i + len(token) + 1]
            if not after or after.isspace():
                continue
            if token in ("_", "__") and i > 0 and (s[i - 1].isalnum()):
                continue
            close = _close(s, i + len(token), token)
            if close != -1:
                return mark, len(token), close
        return None


def _close(s, start, token):
    """Index of the delimiter that closes `token`, skipping escapes and code spans; -1 if none."""
    i, n = start, len(s)
    while i < n:
        if s[i] == "\\":
            i += 2
            continue
        if s[i] == "`":
            end = s.find("`", i + 1)
            i = end + 1 if end != -1 else i + 1
            continue
        if s.startswith(token, i) and i > start and not s[i - 1].isspace():
            if token == "*" and s.startswith("**", i):
                nxt = _close(s, i + 2, "**")
                if nxt != -1:
                    i = nxt + 2
                    continue
                i += 2
                continue
            if token in ("_", "__") and i + len(token) < n and s[i + len(token)].isalnum():
                i += 1
                continue
            return i
        i += 1
    return -1


def _bracket(s, i):
    """Index of the « ] » that closes the « [ » at i (escapes and nested brackets respected); -1 if none."""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "\\":
            j += 2
            continue
        if s[j] == "[":
            depth += 1
        elif s[j] == "]":
            depth -= 1
            if depth == 0:
                return j
        j += 1
    return -1


def _node(text, marks, link, color):
    order = [m for m in ("bold", "italic", "underline", "strike", "code") if m in marks]
    out = list(order)
    if link:
        out.append({"type": "link", "href": link})
    if color:
        out.append({"type": "color", "color": color})
    node = {"type": "text", "text": text}
    if out:
        node["marks"] = out
    return node


def _merge(nodes):
    out = []
    for node in nodes:
        if (node.get("type") == "text" and out and out[-1].get("type") == "text"
                and out[-1].get("marks") == node.get("marks")):
            out[-1] = dict(out[-1], text=out[-1]["text"] + node["text"])
        else:
            out.append(node)
    return out


# ---------------------------------------------------------------- blocks

class _Blocks:
    def __init__(self, key, resolve, image):
        self.inline = _Inline(key, resolve)
        self.image = image

    def para(self, text):
        return {"type": "paragraph", "content": self.inline.run(text.strip())}

    def parse(self, lines):
        out, i = [], 0
        while i < len(lines):
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            fence = FENCE.match(line)
            if fence:
                body, i = [], i + 1
                while i < len(lines) and not (lines[i].strip().startswith(fence.group(1)[0] * len(fence.group(1)))
                                              and not lines[i].strip().strip(fence.group(1)[0])):
                    body.append(lines[i])
                    i += 1
                out.append({"type": "code", "text": "\n".join(body), "lang": fence.group(2)})
                i += 1
                continue
            special = SPECIAL.match(line.strip())
            if special:
                kind = special.group(1)
                out.append({"type": "ticket", "key": special.group(2)} if special.group(2) else {"type": kind})
                i += 1
                continue
            head = HEADING.match(line)
            if head:
                out.append({"type": "heading", "level": min(3, len(head.group(1))), "content": self.inline.run(head.group(2))})
                i += 1
                continue
            if RULE.match(line):
                out.append({"type": "rule"})
                i += 1
                continue
            if line.lstrip().startswith(">"):
                inner = []
                while i < len(lines) and lines[i].lstrip().startswith(">"):
                    text = lines[i].lstrip()[1:]
                    inner.append(text[1:] if text.startswith(" ") else text)
                    i += 1
                call = CALLOUT.match(inner[0].strip()) if inner else None
                if call:
                    rest = ([call.group(2)] if call.group(2).strip() else []) + inner[1:]
                    out.append({"type": "panel", "kind": PANELS[call.group(1).upper()], "content": self.parse(rest)})
                else:
                    out.append({"type": "quote", "content": self.parse(inner)})
                continue
            if line.lstrip().startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip()):
                i = self._table(lines, i, out)
                continue
            if LIST.match(line):
                i = self._list(lines, i, out)
                continue
            img = IMAGE.match(line.strip())
            if img:
                node = self.image(img.group(2), img.group(1)) if self.image else None
                out.append(node or self.para(img.group(1) or img.group(2)))
                i += 1
                continue
            text = [line.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not _starts_block(lines, i):
                text.append(lines[i].strip())
                i += 1
            out.append(self.para(" ".join(text)))
        return out

    def _table(self, lines, i, out):
        rows = []
        head = _cells(lines[i])
        i += 2
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            rows.append(_cells(lines[i]))
            i += 1
        width = max([len(head)] + [len(r) for r in rows]) or 1
        has_head = any(c.strip() for c in head)
        table = ([head] if has_head else []) + rows
        if not table:
            table = [[""] * width]
        out.append({"type": "table", "header": has_head,
                    "rows": [[self.inline.run(c.strip()) for c in (r + [""] * width)[:width]] for r in table]})
        return i

    def _list(self, lines, i, out):
        first = LIST.match(lines[i])
        indent, ordered = len(first.group(1)), first.group(2)[0].isdigit()
        items = []
        while i < len(lines):
            m = LIST.match(lines[i])
            if m and len(m.group(1)) == indent and m.group(2)[0].isdigit() == ordered:
                pad = m.start(3) if m.group(3) else len(lines[i])
                body = [TASK.sub(lambda t: "☑ " if t.group(1).strip() else "☐ ", m.group(3))]
                i += 1
                while i < len(lines):
                    line = lines[i]
                    if not line.strip():
                        nxt = next((k for k in range(i + 1, len(lines)) if lines[k].strip()), None)
                        if nxt is not None and _lead(lines[nxt]) >= pad:
                            body.append("")
                            i += 1
                            continue
                        break
                    if _lead(line) >= pad:
                        body.append(line[pad:])
                        i += 1
                        continue
                    if body[-1].strip() and not _starts_block(lines, i) and not LIST.match(line):
                        body.append(line.strip())  # a lazy continuation of the item's sentence
                        i += 1
                        continue
                    break
                items.append(self.parse(body) or [{"type": "paragraph", "content": []}])
                continue
            break
        out.append({"type": "ordered_list" if ordered else "bullet_list", "items": items})
        return i


def _lead(line):
    return len(line) - len(line.lstrip(" "))


def _cells(line):
    """The cells of a table row: « | » splits, except escaped (\\|) or inside [[…]] and {{…}}."""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    cells, cur, i, depth = [], [], 0, 0
    while i < len(text):
        two = text[i:i + 2]
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] == "|":
            cur.append("\\|")
            i += 2
            continue
        if two in ("[[", "{{"):
            depth += 1
        elif two in ("]]", "}}") and depth:
            depth -= 1
        if text[i] == "|" and not depth:
            cells.append("".join(cur))
            cur = []
        else:
            cur.append(text[i])
        i += 1
    cells.append("".join(cur))
    return cells


def _starts_block(lines, i):
    line = lines[i]
    return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line) or line.lstrip().startswith(">")
                or LIST.match(line) or SPECIAL.match(line.strip()) or IMAGE.match(line.strip())
                or (line.lstrip().startswith("|") and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1].strip())))


def parse(md, key="", resolve=None, image=None):
    """The page body ({type: doc, content}) of a Markdown text, and the codes its [[…]] links name."""
    reader = _Blocks(key, resolve, image)
    lines = str(md or "").replace("\r\n", "\n").replace("\r", "\n").replace("\t", "    ").split("\n")
    body = {"type": "doc", "content": reader.parse(lines)}
    return body, list(dict.fromkeys(reader.inline.codes))
