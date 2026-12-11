"""The mark of DynamiteAgile (0.60.144, D-O-157): a yellow square with sharp corners, a black border, a lightning bolt
filled in black. One source for every place the logo appears:

- static/favicon.svg: the tab icon and the logo of the tool (top bar, sign-in page; app.js `companyBrand`);
- the showcase page and the website: header and tab icon (tools/build_vitrine.py, tools/build_site.py);
- the header picture of the Word exports and of the PDF exports (word/media/image1.png of
  modules/testing/templates/document.docx, read by modules/diamond/pdf_doc.py).

    python3 tools/brand_mark.py                      # rewrites favicon.svg and the picture of the Word template
    python3 tools/brand_mark.py --png 1024 mark.png  # the mark for a video or a poster (a multiple of 32: sharp edges)

JP (2026-12-11): « très carré, pas d'arrondis dans les coins du logo, l'éclair rempli noir partout ». So: two
rectangles and a polygon, no stroke at all (no line join or line cap that could round a corner), no rx. The word
« DynamiteAgile » beside it is unchanged (Baloo 2, D-O-040). Standard library only: the PNG is drawn here.
"""
import base64
import struct
import sys
import zlib
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
YELLOW, BLACK = "#ffd23f", "#000000"
OUTER = (2, 2, 30, 30)  # the black square, in a 32-unit box
INNER = (4, 4, 28, 28)  # the yellow square inside it: a border of 2 units
BOLT = ((19, 5), (10, 18), (15.5, 18), (13, 27), (22, 13.5), (16.5, 13.5))  # sharp points, filled
PNG_SIZE = 256  # 8 px per unit: the edges of both squares fall on whole pixels
TEMPLATE = BASE / "modules" / "testing" / "templates" / "document.docx"


def _num(v):
    return ("%g" % v)


def _rect(box, color):
    x0, y0, x1, y1 = box
    return '<rect x="{}" y="{}" width="{}" height="{}" fill="{}"/>'.format(x0, y0, x1 - x0, y1 - y0, color)


def body():
    """The shapes, without the <svg> element."""
    path = "M" + "L".join("{} {}".format(_num(x), _num(y)) for x, y in BOLT) + "Z"
    return _rect(OUTER, BLACK) + _rect(INNER, YELLOW) + '<path d="{}" fill="{}"/>'.format(path, BLACK)


def svg(cls=None):
    """Inline mark for a page (decorative: the word next to it carries the name)."""
    attrs = ' class="{}" viewBox="0 0 32 32" aria-hidden="true"'.format(cls) if cls else ' viewBox="0 0 32 32"'
    return '<svg xmlns="http://www.w3.org/2000/svg"{}>{}</svg>'.format(attrs, body())


def data_uri():
    """The tab icon of a self-contained page."""
    return "data:image/svg+xml;base64," + base64.b64encode(svg().encode("ascii")).decode("ascii")


# ---------------------------------------------------------------- PNG (the Word header, the PDF header)
def _overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def _spans(y):
    """x-intervals of the bolt on the horizontal line at height y (even-odd rule)."""
    xs = []
    for (x1, y1), (x2, y2) in zip(BOLT, BOLT[1:] + BOLT[:1]):
        if (y1 <= y < y2) or (y2 <= y < y1):
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    return list(zip(xs[0::2], xs[1::2]))


def _hex(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def png(size=PNG_SIZE, rows_per_pixel=8):
    """The mark as an RGB PNG on white, anti-aliased: exact coverage across each pixel, `rows_per_pixel` samples down it."""
    unit = 32.0 / size
    white, black, yellow = (255, 255, 255), _hex(BLACK), _hex(YELLOW)
    raw = bytearray()
    for py in range(size):
        y0, y1 = py * unit, (py + 1) * unit
        subs = [_spans(y0 + (k + 0.5) * unit / rows_per_pixel) for k in range(rows_per_pixel)]
        raw.append(0)
        for px in range(size):
            x0, x1 = px * unit, (px + 1) * unit
            area = unit * unit
            layers = [(_overlap(x0, x1, OUTER[0], OUTER[2]) * _overlap(y0, y1, OUTER[1], OUTER[3]) / area, black),
                      (_overlap(x0, x1, INNER[0], INNER[2]) * _overlap(y0, y1, INNER[1], INNER[3]) / area, yellow),
                      (sum(_overlap(x0, x1, a, b) for spans in subs for a, b in spans) / (unit * rows_per_pixel), black)]
            color = white
            for alpha, top in layers:
                if alpha:
                    color = tuple(c * (1 - alpha) + t * alpha for c, t in zip(color, top))
            raw.extend(int(round(c)) for c in color)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def square_header(xml):
    """The picture of the Word header drawn square (it was 0.93 wide for 1 high, so the square looked stretched)."""
    import re
    xml = re.sub(r'<wp:extent cx="(\d+)" cy="\d+"/>', r'<wp:extent cx="\1" cy="\1"/>', xml)
    xml = re.sub(r'<a:ext cx="(\d+)" cy="\d+"/>', r'<a:ext cx="\1" cy="\1"/>', xml)
    return re.sub(r'descr="[^"]*"', 'descr="DynamiteAgile"', xml)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--png"]:
        size, out = int(argv[1]), Path(argv[2])
        out.write_bytes(png(size, rows_per_pixel=4))
        print("{} ({} × {} px)".format(out, size, size))
        return
    (BASE / "static" / "favicon.svg").write_text(svg() + "\n", encoding="utf-8")
    sys.path.insert(0, str(BASE / "tools"))
    import brand_doc_template
    changed = brand_doc_template.rebrand(TEMPLATE, logo=png(), header=square_header)
    print("static/favicon.svg ; {} : {}".format(TEMPLATE.relative_to(BASE), ", ".join(changed) or "rien"))


if __name__ == "__main__":
    main()
