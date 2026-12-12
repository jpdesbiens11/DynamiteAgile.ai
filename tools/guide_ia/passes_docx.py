"""A page of the Rover as the Word document an AI agent would hand back (pass 4 of tools/guide_ia/passes.py).

The Markdown of the page becomes headings, paragraphs with bold runs, bullet lists and tables, written with the standard library;
the importer of the platform (core/aipack_docx.py) reads it back into a Dynamite page, its [[CODE]] links included.
"""
import io
import re
import zipfile
from xml.sax.saxutils import escape

W = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
     'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def _runs(text):
    out = []
    for i, piece in enumerate(re.split(r"\*\*", text)):
        if piece:
            out.append('<w:r>{}<w:t xml:space="preserve">{}</w:t></w:r>'.format("<w:rPr><w:b/></w:rPr>" if i % 2 else "",
                                                                             escape(piece)))
    return "".join(out)


def _p(text, style=None, num=None):
    ppr = ""
    if style or num:
        ppr = "<w:pPr>" + ('<w:pStyle w:val="{}"/>'.format(style) if style else "") + \
              ('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{}"/></w:numPr>'.format(num) if num else "") + "</w:pPr>"
    return "<w:p>{}{}</w:p>".format(ppr, _runs(text))


def _table(rows):
    return "<w:tbl>" + "".join("<w:tr>" + "".join("<w:tc>" + _p(c.strip()) + "</w:tc>" for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def body_xml(md):
    out, rows = [], []
    for line in md.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|"):
            if not re.fullmatch(r"\|[\s\-:|]+\|", s):
                rows.append(s.strip("|").split("|"))
            continue
        if rows:
            out.append(_table(rows))
            rows = []
        if not s or s in ("> [!NOTE]", "> [!IMPORTANT]"):
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)", s)
        if heading:
            out.append(_p(heading.group(2), "Titre{}".format(len(heading.group(1)))))
        elif re.match(r"^[-*]\s+", s):
            out.append(_p(re.sub(r"^[-*]\s+", "", s), num=1))
        elif re.match(r"^\d+\.\s+", s):
            out.append(_p(re.sub(r"^\d+\.\s+", "", s), num=2))
        else:
            out.append(_p(re.sub(r"^>\s*", "", s)))
    return "".join(out)


def page(title, md, code, parent):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                   '</Types>')
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document {}><w:body>{}</w:body></w:document>'.format(W, body_xml(md)))
        z.writestr("word/styles.xml", '<?xml version="1.0"?><w:styles {}>'.format(W) + "".join(
            '<w:style w:styleId="Titre{0}"><w:name w:val="heading {0}"/></w:style>'.format(n) for n in (1, 2, 3)) + "</w:styles>")
        z.writestr("word/numbering.xml", '<?xml version="1.0"?><w:numbering {}>'
                   '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum>'
                   '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl></w:abstractNum>'
                   '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
                   '</w:numbering>'.format(W))
        z.writestr("docProps/core.xml", '<?xml version="1.0"?><cp:coreProperties '
                   'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{}</dc:title></cp:coreProperties>'.format(escape(title)))
    return out.getvalue()
