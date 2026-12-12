"""Guide Co-Intelligence: the presentation (.pptx), French and English, from the stills of the video.

    python3 tools/guide_ia/deck.py --shots /tmp/guide_ia --out /tmp/guide_ia [--lang fr,en] [--soffice CMD]

Prepares the pictures (grid paper of the website, the DynamiteAgile mark, the stills reduced to 1600 px), then slides.js builds the
deck with pptxgenjs (npm install -g pptxgenjs). With --soffice (a LibreOffice command), also the PDF of each deck for the website.
Development tool only: nothing of it runs in the platform.
"""
import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOTS = ("p0_dashboard", "p0_check", "p1_preview", "p1_requirement", "p1_test", "p2_tree", "p3_dfmea", "p4_page", "p4_backlog", "p5_preview")


def assets(shots, folder):
    from PIL import Image, ImageDraw, ImageFont  # development tool only
    folder.mkdir(parents=True, exist_ok=True)
    paper, line = (252, 251, 247), (237, 241, 246)  # #fcfbf7 with the grid at 6 % of #0c66e4
    grid = Image.new("RGB", (1920, 1080), paper)
    d = ImageDraw.Draw(grid)
    for x in range(0, 1920, 36):
        d.line([(x, 0), (x, 1080)], fill=line, width=2)
    for y in range(0, 1080, 36):
        d.line([(0, y), (1920, y)], fill=line, width=2)
    grid.save(folder / "grid.png")
    mark = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    m = ImageDraw.Draw(mark)
    m.rounded_rectangle([20, 20, 236, 236], radius=34, fill=(255, 210, 63, 255), outline=(38, 50, 63, 255), width=16)
    m.polygon([(144, 48), (88, 136), (128, 136), (112, 208), (176, 112), (136, 112)], fill=(38, 50, 63, 255))
    mark.save(folder / "mark.png")
    font = ImageFont.truetype(str(HERE.parent.parent / "static" / "fonts" / "baloo2-logo.woff2"), 160)
    for name, agile in (("logo.png", (14, 138, 138, 255)), ("logo-dark.png", (46, 196, 182, 255))):
        w1 = font.getlength("Dynamite")
        box = font.getbbox("DynamiteAgile")
        word = Image.new("RGBA", (int(font.getlength("DynamiteAgile")) + 8, box[3] - box[1] + 16), (0, 0, 0, 0))
        w = ImageDraw.Draw(word)
        w.text((0, 8 - box[1]), "Dynamite", font=font, fill=(224, 96, 47, 255))
        w.text((w1, 8 - box[1]), "Agile", font=font, fill=agile)
        word.save(folder / name)
    for key in SHOTS:
        im = Image.open(shots / (key + ".jpg")).convert("RGB")
        im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS).save(folder / (key + ".jpg"), "JPEG", quality=84, optimize=True)


def strip_folders(pptx):
    """pptxgenjs writes folder entries in the zip; cloud services refuse to open or co-edit such a file."""
    import zipfile
    with zipfile.ZipFile(pptx) as src:
        items = [(info, src.read(info)) for info in src.infolist() if not info.filename.endswith("/")]
    with zipfile.ZipFile(pptx, "w", zipfile.ZIP_DEFLATED) as out:
        for info, data in items:
            out.writestr(info, data)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--shots", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--lang", default="fr,en")
    ap.add_argument("--soffice", default="", help="LibreOffice command, e.g. \"soffice\", to write the PDF of each deck")
    args = ap.parse_args()
    for lang in args.lang.split(","):
        folder = args.out / "deck_{}".format(lang)
        assets(args.shots / lang / "shots", folder)
        pptx = args.out / ("presentation-co-intelligence.pptx" if lang == "fr" else "presentation-co-intelligence-en.pptx")
        subprocess.run(["node", str(HERE / "slides.js"), "--lang", lang, "--assets", str(folder), "--out", str(pptx)], check=True,
                       env=dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()))
        strip_folders(pptx)
        if args.soffice:
            subprocess.run(shlex.split(args.soffice) + ["--headless", "--convert-to", "pdf", "--outdir", str(args.out), str(pptx)], check=True)
        print("{}: {}".format(lang, pptx))


if __name__ == "__main__":
    main()
