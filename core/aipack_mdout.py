"""A Dynamite page body (JSON tree, modules/dynamite/content.py) written as Markdown, for the AI package of a Space (0.60.144,
D-O-157). An assistant reads and writes Markdown far better than a JSON tree; core/aipack_md.py reads it back. The pair is stable:
render(parse(render(body))) == render(body), so an unchanged page comes back « Identique ».

What is not plain Markdown keeps a short marker the parser knows:
  [[CODE]] / [[CODE|texte]]      a link to an artefact of the Space (#/xref/<KEY>/<CODE>, core/xref.py)
  > [!NOTE] / [!TIP] / [!IMPORTANT] / [!WARNING]   the panels note / success / info / warning
  {{ticket:EQP-4}}  {{toc}}  {{children}}           the blocks of the same name
  {{status:EN COURS|green}}                          a status lozenge
  ++souligné++  ~~barré~~  {{color:red|texte}}       underline, strike, colour
  ![alt](files/PG-12/img-55.png)                      an image of the page, its file in the package
"""
import re

CALLOUT = {"note": "NOTE", "success": "TIP", "info": "IMPORTANT", "warning": "WARNING"}
XREF = re.compile(r"^#/xref/([A-Z][A-Z0-9]{1,9})/([+\w.\-]+)(?:/([a-z_]+))?$")
LINE_START = re.compile(r"^(#|>|[-*+]( |$)|\||```|~~~|---|___)")
ORDERED = re.compile(r"^(\d{1,3})([.)])( |$)")
SPECIAL = re.compile(r"^\{\{(toc|children|ticket:[A-Z][A-Z0-9]{1,9}-\d+)\}\}$")
MARK_ORDER = ("bold", "italic", "underline", "strike")
WRAP = {"bold": "**", "italic": "*", "underline": "++", "strike": "~~"}


def _escape(text):
    """Plain text that the parser reads back as the same plain text."""
    text = text.replace("\\", "\\\\").replace("`", "\\`").replace("*", "\\*")
    text = re.sub(r"~~", r"\\~\\~", text)
    text = re.sub(r"\+\+", r"\\+\\+", text)
    text = text.replace("{{", "\\{\\{")
    text = text.replace("[[", "\\[[")  # [[X]] typed as text stays text (a link to an artefact is a link mark)
    text = re.sub(r"(?<![\[\\])\[(?!\[)([^\]\n]*)\]\(", r"\\[\1](", text)  # [x](y) typed as text is not a link
    text = re.sub(r"(?<![^\W_])_", r"\\_", text)  # _x_ typed as text is not italic (an « _ » after a letter stays)
    return text


def _marks(node):
    marks = node.get("marks") or []
    names = {m for m in marks if isinstance(m, str)}
    link = next((m.get("href") for m in marks if isinstance(m, dict) and m.get("type") == "link"), None)
    color = next((m.get("color") for m in marks if isinstance(m, dict) and m.get("type") == "color"), None)
    return names, link, color


def _key(node):
    names, link, color = _marks(node)
    return (tuple(sorted(names)), link, color)


def _merge(nodes):
    """Adjacent text nodes with the same marks become one (« **a****b** » is never written)."""
    out = []
    for node in nodes or []:
        if not isinstance(node, dict):
            continue
        if node.get("type") == "text" and out and out[-1].get("type") == "text" and _key(out[-1]) == _key(node):
            out[-1] = dict(out[-1], text=out[-1]["text"] + node.get("text", ""))
        else:
            out.append(node)
    return out


def _run(node, key):
    if node.get("type") == "status":
        return "{{status:" + node.get("text", "").replace("|", "/").replace("}", ")") + "|" + node.get("color", "gray") + "}}"
    text = node.get("text", "")
    names, link, color = _marks(node)
    lead, core, tail = _split_space(text)
    if not core:
        return text
    if link:
        m = XREF.match(link)
        if m and m.group(1) == key:  # a link to an artefact of the Space: [[CODE]]
            code = (m.group(3) + ":" if m.group(3) else "") + m.group(2)
            plain = core.replace("]", ")").replace("|", "/")
            inner = code if plain in (m.group(2), code) else code + "|" + plain
            return lead + _wrap("[[" + inner + "]]", names - {"code"}, color) + tail
    if "code" in names:
        ticks = "``" if "`" in core else "`"
        body = ticks + (" " + core + " " if ticks == "``" else core) + ticks
    else:
        body = _escape(core)
    body = _wrap(body, names - {"code"}, color)
    if link:
        body = "[" + body.replace("]", "\\]") + "](" + link.replace(")", "%29") + ")"
    return lead + body + tail


def _split_space(text):
    """Markers hug the words: « ** gras ** » would not read back as bold."""
    m = re.match(r"^(\s*)(.*?)(\s*)$", text, re.S)
    return m.group(1), m.group(2), m.group(3)


def _wrap(text, names, color):
    for name in reversed(MARK_ORDER):
        if name in names:
            text = WRAP[name] + text + WRAP[name]
    if color:
        text = "{{color:" + color + "|" + text + "}}"
    return text


def inline(nodes, key=""):
    return "".join(_run(n, key) for n in _merge(nodes)).replace("\n", " ")


def _line_safe(text):
    """A paragraph that would read as a list, a heading, a table, a block… keeps its first marker escaped."""
    m = ORDERED.match(text)
    if m:
        return m.group(1) + "\\" + text[len(m.group(1)):]
    if LINE_START.match(text) or SPECIAL.match(text):
        return "\\" + text
    return text


def _pipes(text):
    """« | » escaped in a table cell, except inside [[…]] and {{…}} (the parser keeps those whole)."""
    out, depth, i = [], 0, 0
    while i < len(text):
        two = text[i:i + 2]
        if two in ("[[", "{{") or (two in ("]]", "}}") and depth):
            depth += 1 if two in ("[[", "{{") else -1
            out.append(two)
            i += 2
            continue
        if text[i] == "\\" and i + 1 < len(text):
            out.append(two)
            i += 2
            continue
        out.append("\\|" if text[i] == "|" and not depth else text[i])
        i += 1
    return "".join(out)


def _cell(nodes, key):
    return _pipes(inline(nodes, key)).strip() or " "


def _table(node, key):
    rows = node.get("rows") or []
    width = max((len(r) for r in rows), default=1)
    lines = []
    body = rows
    if node.get("header") and rows:
        head, body = rows[0], rows[1:]
    else:
        head = [[] for _ in range(width)]
    lines.append("| " + " | ".join(_cell(c, key) if c else " " for c in list(head) + [[]] * (width - len(head))) + " |")
    lines.append("|" + "|".join(" --- " for _ in range(width)) + "|")
    for r in body:
        lines.append("| " + " | ".join(_cell(c, key) for c in list(r) + [[]] * (width - len(r))) + " |")
    return lines


def _indent(lines, pad):
    return [(pad + ln) if ln else "" for ln in lines]


def blocks(nodes, key="", image=None):
    """Lines of Markdown for a list of blocks; image(node) -> the path of the file of an image block."""
    out = []
    for node in nodes or []:
        part = _block(node, key, image)
        if part is None:
            continue
        if out:
            out.append("")
        out += part
    return out


def _block(node, key, image):
    kind = node.get("type") if isinstance(node, dict) else None
    if kind == "paragraph":
        text = inline(node.get("content"), key).strip()
        return [_line_safe(text)] if text else None
    if kind == "heading":
        text = inline(node.get("content"), key).strip()
        return ["#" * int(node.get("level") or 1) + " " + (text or "…")]
    if kind in ("bullet_list", "ordered_list"):
        lines = []
        for i, item in enumerate(node.get("items") or []):
            marker = "- " if kind == "bullet_list" else "{}. ".format(i + 1)
            sub = blocks(item, key, image) or [""]
            lines.append(marker + sub[0])
            lines += _indent(sub[1:], " " * len(marker))
        return lines
    if kind in ("quote", "panel"):
        inner = blocks(node.get("content"), key, image)
        head = ["[!" + CALLOUT.get(node.get("kind"), "NOTE") + "]"] if kind == "panel" else []
        return [("> " + ln) if ln else ">" for ln in head + inner] or [">"]
    if kind == "code":
        text = node.get("text", "")
        fence = "~~~~" if "```" in text else "```"
        return [fence + (node.get("lang") or "")] + text.split("\n") + [fence]
    if kind == "rule":
        return ["---"]
    if kind == "ticket":
        return ["{{ticket:" + str(node.get("key", "")) + "}}"]
    if kind in ("toc", "children"):
        return ["{{" + kind + "}}"]
    if kind == "image":
        alt = str(node.get("alt") or "").replace("]", ")").replace("\n", " ")
        src = image(node) if image else "files/img-{}.png".format(node.get("id"))
        return ["![" + alt + "](" + src + ")"]
    if kind == "table":
        return _table(node, key)
    return None


def render(body, key="", image=None):
    """The Markdown of a page body (a dict {type: doc, content: [...]})."""
    content = body.get("content") if isinstance(body, dict) else None
    text = "\n".join(blocks(content, key, image)).rstrip()
    return text + "\n" if text else ""
