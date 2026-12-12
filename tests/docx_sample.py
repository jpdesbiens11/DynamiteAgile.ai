"""A small Word document built with the standard library, for tests/test_aipack.py (0.60.144, D-O-157)."""
import io
import zipfile

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" ' \
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ' \
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" ' \
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" ' \
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'


def para(text, style=None, num=None, runs=None):
    ppr = ""
    if style or num:
        ppr = "<w:pPr>" + ('<w:pStyle w:val="{}"/>'.format(style) if style else "") + \
              ('<w:numPr><w:ilvl w:val="{}"/><w:numId w:val="{}"/></w:numPr>'.format(num[1], num[0]) if num else "") + "</w:pPr>"
    body = runs if runs is not None else '<w:r><w:t xml:space="preserve">{}</w:t></w:r>'.format(text)
    return "<w:p>{}{}</w:p>".format(ppr, body)


def run(text, b=False, i=False, u=False):
    rpr = ("<w:b/>" if b else "") + ("<w:i/>" if i else "") + ('<w:u w:val="single"/>' if u else "")
    return '<w:r>{}<w:t xml:space="preserve">{}</w:t></w:r>'.format("<w:rPr>" + rpr + "</w:rPr>" if rpr else "", text)


def image(rid="rIdImg1", alt="Banc d'essai"):
    return ('<w:p><w:r><w:drawing><wp:inline><wp:docPr id="1" name="Picture 1" descr="{}"/><a:graphic><a:graphicData>'
            '<pic:pic><pic:blipFill><a:blip r:embed="{}"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline>'
            '</w:drawing></w:r></w:p>').format(alt, rid)


def table(rows):
    return "<w:tbl>" + "".join("<w:tr>" + "".join("<w:tc>" + para(c) + "</w:tc>" for c in r) + "</w:tr>" for r in rows) + "</w:tbl>"


def docx(body_xml, png=None, title=""):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="xml" ContentType="application/xml"/></Types>')
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document {}><w:body>{}</w:body></w:document>'.format(W, body_xml))
        z.writestr("word/_rels/document.xml.rels", '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rIdImg1" Type="image" Target="media/image1.png"/>'
                   '<Relationship Id="rIdL" Type="hyperlink" Target="https://example.com/doc" TargetMode="External"/></Relationships>')
        z.writestr("word/styles.xml", '<?xml version="1.0"?><w:styles {}>'
                   '<w:style w:styleId="Titre1"><w:name w:val="heading 1"/></w:style>'
                   '<w:style w:styleId="Titre2"><w:name w:val="heading 2"/></w:style>'
                   '<w:style w:styleId="Title"><w:name w:val="Title"/></w:style></w:styles>'.format(W))
        z.writestr("word/numbering.xml", '<?xml version="1.0"?><w:numbering {}>'
                   '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/></w:lvl>'
                   '<w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum>'
                   '<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl></w:abstractNum>'
                   '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
                   '</w:numbering>'.format(W))
        if png:
            z.writestr("word/media/image1.png", png)
        if title:
            z.writestr("docProps/core.xml", '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                       'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{}</dc:title></cp:coreProperties>'.format(title))
    return out.getvalue()
