"""Exploration (0.60.143, D-O-156): vector shapes of the plan PDF -- the colours of the screen, rectangles, rounded
rectangles, dashed lines, diamonds, circles and the country flags drawn from their SVG (`static/img/flags/<code>.svg`).

Every function returns PDF content operators (bytes) for modules/diamond/pdf_doc.Writer.ops. Standard library only.
A colour with an opacity on screen is mixed with white here (the page is white): mix(EXPLO, .8) = the planned bar.
"""
import re
from functools import lru_cache
from pathlib import Path

FLAGS = Path(__file__).resolve().parent.parent.parent / "static" / "img" / "flags"


def rgb(value):
    """'#7446b0' / '#fff' -> (r, g, b) in 0..1 (an alpha digit -- '#0003' -- is mixed with white)."""
    h = value.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if len(h) == 8:
        a = int(h[6:8], 16) / 255
        r, g, b = (1 - a * (1 - r), 1 - a * (1 - g), 1 - a * (1 - b))
    return (r, g, b)


def mix(color, k):
    """The colour at opacity k over white."""
    return tuple(1 - (1 - c) * k for c in color)


# Default theme (static/css/app.css)
EXPLO, OK, DANGER, WARN, DYNAMITE = rgb("#7446b0"), rgb("#2d7a52"), rgb("#b83a2e"), rgb("#9a6512"), rgb("#e0602f")
INK, MUTED, LINE, SURFACE2, WHITE = rgb("#16222d"), rgb("#5a6a79"), rgb("#d6dde4"), rgb("#e9eef2"), (1.0, 1.0, 1.0)


def _fill(color):
    return b"%.3f %.3f %.3f rg " % color


def _stroke(color, lw, dash=None):
    return b"%.3f %.3f %.3f RG %.2f w %s " % (color + (lw, (b"[%s] 0 d" % b" ".join(b"%.2f" % d for d in dash)) if dash else b"[] 0 d"))


def _paint(fill, stroke, lw, dash):
    if fill and stroke:
        return _fill(fill) + _stroke(stroke, lw, dash), b"B"
    if fill:
        return _fill(fill), b"f"
    return _stroke(stroke, lw, dash), b"S"


def rect(x, y, w, h, fill=None, stroke=None, lw=0.6, dash=None):
    head, op = _paint(fill, stroke, lw, dash)
    return b"q " + head + b"%.2f %.2f %.2f %.2f re %s Q" % (x, y, w, h, op)


def round_rect(x, y, w, h, r, fill=None, stroke=None, lw=0.6, dash=None):
    r = max(0.0, min(r, w / 2, h / 2))
    if r < 0.2:
        return rect(x, y, w, h, fill, stroke, lw, dash)
    k = 0.5523 * r
    head, op = _paint(fill, stroke, lw, dash)
    path = (b"%.2f %.2f m %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c "
            b"%.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c h ") % (
        x + r, y, x + w - r, y, x + w - r + k, y, x + w, y + r - k, x + w, y + r,
        x + w, y + h - r, x + w, y + h - r + k, x + w - r + k, y + h, x + w - r, y + h,
        x + r, y + h, x + r - k, y + h, x, y + h - r + k, x, y + h - r,
        x, y + r, x, y + r - k, x + r - k, y, x + r, y)
    return b"q " + head + path + op + b" Q"


def line(x1, y1, x2, y2, color, lw=0.6, dash=None):
    return b"q " + _stroke(color, lw, dash) + b"%.2f %.2f m %.2f %.2f l S Q" % (x1, y1, x2, y2)


def polyline(points, color, lw=1.0):
    """Several segments in one path: [((x1, y1), (x2, y2)), ...] -- round joins, as the screen's staircase."""
    if not points:
        return b""
    body = b" ".join(b"%.2f %.2f m %.2f %.2f l" % (a[0], a[1], b[0], b[1]) for a, b in points)
    return b"q 1 J 1 j " + _stroke(color, lw) + body + b" S Q"


def polygon(points, fill=None, stroke=None, lw=0.6):
    head, op = _paint(fill, stroke, lw, None)
    first, rest = points[0], points[1:]
    return b"q " + head + b"%.2f %.2f m " % first + b" ".join(b"%.2f %.2f l" % p for p in rest) + b" h " + op + b" Q"


def diamond(cx, cy, k, fill=None, stroke=None, lw=0.8):
    return polygon([(cx, cy + k), (cx + k, cy), (cx, cy - k), (cx - k, cy)], fill, stroke, lw)


def circle(cx, cy, r, fill=None, stroke=None, lw=0.8):
    k = 0.5523 * r
    head, op = _paint(fill, stroke, lw, None)
    path = b"%.2f %.2f m %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f %.2f %.2f %.2f %.2f c " % (
        cx + r, cy, cx + r, cy + k, cx + k, cy + r, cx, cy + r, cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    path += b"%.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f %.2f %.2f %.2f %.2f c h " % (
        cx - r, cy - k, cx - k, cy - r, cx, cy - r, cx + k, cy - r, cx + r, cy - k, cx + r, cy)
    return b"q " + head + path + op + b" Q"


# --------------------------------------------------------------------------
# Flags: the same SVG as the screen (rect, circle, path of M L H V Z), in a 30 x 20 box, clipped to it
# --------------------------------------------------------------------------
_TAG = re.compile(r"<(rect|circle|path)\s([^>]*?)/?>")
_ATTR = re.compile(r"([\w-]+)=\"([^\"]*)\"")
_TOKEN = re.compile(r"[MLHVZmlhvz]|-?\d*\.?\d+")


def _path(d):
    out, x, y, cmd, nums = [], 0.0, 0.0, None, []
    tokens = _TOKEN.findall(d)

    def flush():
        nonlocal x, y
        if cmd in ("M", "L"):
            for i in range(0, len(nums) - 1, 2):
                x, y = nums[i], nums[i + 1]
                out.append(b"%.3f %.3f %s" % (x, y, b"m" if cmd == "M" and i == 0 else b"l"))
        elif cmd == "H":
            for v in nums:
                x = v
                out.append(b"%.3f %.3f l" % (x, y))
        elif cmd == "V":
            for v in nums:
                y = v
                out.append(b"%.3f %.3f l" % (x, y))
    for tok in tokens:
        if tok.isalpha():
            flush()
            cmd, nums = tok.upper(), []
            if cmd == "Z":
                out.append(b"h")
        else:
            nums.append(float(tok))
    flush()
    return b" ".join(out)


@lru_cache(maxsize=32)
def _flag_ops(code):
    try:
        text = (FLAGS / (code + ".svg")).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    ops = []
    for tag, raw in _TAG.findall(text):
        a = dict(_ATTR.findall(raw))
        fill = a.get("fill")
        stroke = a.get("stroke")
        fill = None if fill == "none" or (fill is None and stroke) else rgb(fill or "#000")
        stroke = rgb(stroke) if stroke and stroke != "none" else None
        if not fill and not stroke:
            continue
        lw = float(a.get("stroke-width", 1))
        head, op = _paint(fill, stroke, lw, None)
        if tag == "rect":
            shape = b"%.3f %.3f %.3f %.3f re " % (float(a.get("x", 0)), float(a.get("y", 0)), float(a.get("width", 0)),
                                                  float(a.get("height", 0)))
        elif tag == "circle":
            cx, cy, r = float(a.get("cx", 0)), float(a.get("cy", 0)), float(a.get("r", 0))
            ops.append(circle(cx, cy, r, fill, stroke, lw))
            continue
        else:
            shape = _path(a.get("d", "")) + b" "
        ops.append(b"q " + head + shape + op + b" Q")
    return b" ".join(ops)


def flag(code, x, y, w=15, h=10):
    """The flag of a country with its lower-left corner at (x, y); a code without a flag -> a grey box with the code."""
    ops = _flag_ops(code) if code and re.fullmatch(r"[A-Z]{2}", code) else None
    if ops is None:
        return rect(x, y, w, h, fill=SURFACE2, stroke=LINE, lw=0.5)
    # SVG units (30 x 20, y down) -> the box (y up)
    return b"q %.4f 0 0 %.4f %.2f %.2f cm 0 0 30 20 re W n %s Q" % (w / 30, -h / 20, x, y + h, ops)
