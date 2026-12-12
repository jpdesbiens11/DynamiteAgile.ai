"""Guide Co-Intelligence: the procedural guide in PDF, French and English, with the stills of the video.

    python3 tools/guide_ia/guide_pdf.py --shots /tmp/guide_ia --out /tmp/guide_ia [--lang fr,en]

`--shots` holds `<lang>/shots/*.jpg` (written by make.py while it records the video). One HTML page per Letter page, in the look
of the website (guide.css), images inlined; Chromium prints it (print_pdf.js) and says if a page overflows.
Development tool only: nothing of it runs in the platform.
"""
import argparse
import base64
import html
import io
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent.parent
sys.path.insert(0, str(BASE))

from tools.guide_ia import guide_text_en, guide_text_fr  # noqa: E402

TEXTS = {"fr": guide_text_fr.TEXT, "en": guide_text_en.TEXT}
COLORS = ["#ffd23f", "#ff8a3d", "#3ec6e0", "#5fd08a", "#9b7bff", "#ff6f91"]
MARK = ('<svg viewBox="0 0 32 32"><rect x="3" y="3" width="26" height="26" rx="4" fill="#ffd23f" stroke="#26323f" stroke-width="2"/>'
        '<path d="M18 6 L11 17 H16 L14 26 L22 14 H17 Z" fill="#26323f" stroke="#26323f" stroke-width="1.5" stroke-linejoin="round"/></svg>')
LOGO = '<span class="logo">' + MARK + '<span><span class="d">Dynamite</span><span class="a">Agile</span></span></span>'


def inline(text):
    """**bold**, `code`, [[CODE]] → HTML, everything else escaped."""
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"\[\[([^\]]+)\]\]", r'<span class="xref">\1</span>', out)
    return out


def picture(path, width=1600):
    """A still, reduced for the PDF, as a data URI."""
    from PIL import Image  # development tool only
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


class Doc:
    def __init__(self, t, shots):
        self.t, self.shots, self.pages = t, shots, []

    def page(self, body, cls=""):
        n = len(self.pages) + 1
        head = "" if cls == "cover" else ('<div class="head">' + LOGO + "<span>" + inline(self.t["brand"]) + " · " + inline(self.t["doc"])
                                           + "</span></div>")
        foot = "" if cls == "cover" else ('<div class="foot"><span>dynamiteagile.ca</span><span>' + self.t["page"] + " " + str(n) + "</span></div>")
        self.pages.append('<section class="page ' + cls + '">' + head + '<div class="body">' + body + "</div>" + foot + "</section>")

    def shot(self, key, caption, mid=False):
        path = self.shots / (key + ".jpg")
        if not path.exists():
            raise SystemExit("Image manquante : {}".format(path))
        return ('<figure class="' + ("mid" if mid else "") + '"><img src="' + picture(path) + '" alt=""><figcaption>' + inline(caption)
                + "</figcaption></figure>")

    def cover_shot(self, key):  # the cover shows the tool: a still of the Rover's functional structure, tilted like a pinned print
        path = self.shots / (key + ".jpg")
        return '<div class="cover-shot"><img src="' + picture(path) + '" alt=""></div>' if path.exists() else ""

    def loop(self, steps):
        cells = "".join('<div class="hand"><i style="background:' + COLORS[i] + '">' + str(i) + "</i>" + inline(s) + "</div>"
                        for i, s in enumerate(steps))
        return '<div class="loop">' + cells + '</div><div class="loop-back"></div>'


def ul(items, cls="ticks"):
    return '<ul class="' + cls + '">' + "".join("<li>" + inline(i) + "</li>" for i in items) + "</ul>"


def box(cls, title, inner):
    return '<div class="box hand ' + cls + '"><h4>' + inline(title) + "</h4>" + inner + "</div>"


def table(head, rows, numeric=()):
    th = "".join("<th>" + inline(h) + "</th>" for h in head)
    trs = "".join("<tr>" + "".join('<td class="n">' + inline(c) + "</td>" if i in numeric else "<td>" + inline(c) + "</td>"
                                   for i, c in enumerate(r)) + "</tr>" for r in rows)
    return '<div class="wrap-t"><table class="t"><tr>' + th + "</tr>" + trs + "</table></div>"


def build(t, shots):
    d = Doc(t, shots)
    c, g, lab = t["cover"], t["glance"], t["labels"]
    d.page(LOGO + '<div class="kick">' + inline(c["kicker"]) + "</div><h1>" + inline(c["h1"])
           + '<br><span class="hl">' + inline(c["hl"]) + '</span></h1><div class="sub">' + inline(c["sub"]) + '</div><div class="note hand">'
           + inline(c["note"]) + "</div>" + d.loop(c["loop"]) + d.cover_shot("p3_structure") + '<div class="meta">' + inline(c["meta"])
           + "</div>", "cover")
    d.page("<h2>" + inline(g["title"]) + '</h2><p class="lead">' + inline(g["lead"]) + "</p><h3>" + inline(g["rules_title"]) + "</h3>"
           + '<ol class="steps">' + "".join("<li>" + inline(r) + "</li>" for r in g["rules"]) + "</ol><h3>" + inline(g["need_title"]) + "</h3>"
           + ul(g["need"], "dots"))
    d.page("<h2>" + inline(g["rover_title"]) + "</h2>" + d.loop(c["loop"]) + '<div style="height:26px"></div>'
           + table(g["rover_head"], g["rover"], numeric=(2, 3)) + '<p style="margin-top:14px">' + inline(g["rover_note"]) + "</p>"
           + d.shot("p0_story", t["passes"][0]["title"] + " · Storyline", mid=True))
    for p in t["passes"]:
        head = ('<div class="passhead"><span class="tag">' + lab["pass"] + " " + str(p["n"]) + "</span><h2>" + inline(p["title"])
                + '</h2></div><p class="goal">' + inline(p["goal"]) + "</p>")
        parts = [head]
        if p.get("objective"):
            parts.append(box("obj", lab["objective"], '<p class="q">' + inline(p["objective"]) + "</p>"))
        parts.append("<h3>" + lab["steps"] + '</h3><ol class="steps">' + "".join("<li>" + inline(s) + "</li>" for s in p["steps"]) + "</ol>")
        if p.get("message"):
            parts.append(box("msg", lab["message"], '<p class="q">' + inline(p["message"]) + "</p>"))
        if p.get("box"):
            parts.append(box("usr", p["box_title"], ul(p["box"], "dots")))
        if p.get("stable"):
            parts.append(box("chk", p["stable_title"], ul(p["stable"])))
        if p.get("check"):
            parts.append(box("chk", lab["check"], ul(p["check"])))
        shots = list(p["shots"])
        if len(shots) == 1:  # a short pass: text and its still on one page
            d.page("".join(parts) + d.shot(shots[0][0], shots[0][1], mid=True))
            continue
        d.page("".join(parts))
        while shots:
            two, shots = shots[:2], shots[2:]
            d.page("".join(d.shot(k, cap) for k, cap in two))
    r = t["review"]
    rows = "".join("<tr><td>" + inline(a) + "</td><td>" + inline(b) + "</td></tr>" for a, b in r["items"])
    d.page("<h2>" + inline(r["title"]) + '</h2><div class="wrap-t"><table class="t">' + rows + "</table></div>"
           + "<h3>" + inline(r["en_title"]) + "</h3><p>" + inline(r["en"]) + "</p>" + d.shot(r["en_shot"][0], r["en_shot"][1], mid=True))
    trouble = "".join("<tr><td>" + inline(a) + "</td><td>" + inline(b) + "</td></tr>" for a, b in r["trouble"])
    e = t["end"]
    d.page("<h2>" + inline(r["reuse_title"]) + "</h2>" + ul(r["reuse"], "dots") + "<h3>" + inline(r["trouble_title"]) + "</h3>"
           + '<div class="wrap-t"><table class="t">' + trouble + "</table></div>" + '<div class="end">' + '<h1><span class="hl">' + inline(e["h1"])
           + '</span></h1><div class="sub">' + inline(e["sub"]) + '</div><div class="note hand">' + inline(e["foot"]) + "</div></div>")
    font = base64.b64encode((BASE / "static" / "fonts" / "baloo2-logo.woff2").read_bytes()).decode("ascii")
    css = (HERE / "guide.css").read_text(encoding="utf-8")
    return ('<!DOCTYPE html><html lang="' + t["lang"] + '"><head><meta charset="utf-8"><title>' + html.escape(c["h1"] + " — " + t["doc"])
            + "</title><style>@font-face { font-family: \"DA Logo\"; src: url(data:font/woff2;base64," + font + ") format(\"woff2\"); font-weight: 800; }\n"
            + css + "</style></head><body>" + "".join(d.pages) + "</body></html>")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--shots", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--lang", default="fr,en")
    args = ap.parse_args()
    for lang in args.lang.split(","):
        page = args.out / "guide_{}.html".format(lang)
        page.write_text(build(TEXTS[lang], args.shots / lang / "shots"), encoding="utf-8")
        pdf = args.out / ("guide-co-intelligence.pdf" if lang == "fr" else "guide-co-intelligence-en.pdf")
        subprocess.run(["node", str(HERE / "print_pdf.js"), str(page), str(pdf), "letter"], check=True)
        print("{}: {} ({:.1f} Mo)".format(lang, pdf, pdf.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
