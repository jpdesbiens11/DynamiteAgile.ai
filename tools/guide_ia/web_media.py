"""Guide Co-Intelligence: the files of the website's home page (site/co-intelligence/), from what make.py, guide_pdf.py and
deck.py wrote.

    python3 tools/guide_ia/web_media.py --videos /tmp/guide_ia --docs /tmp/guide_ia/docs [--lang en]

The videos are encoded again for the web (1600 × 900, smaller; the voice-over of narrate.py kept as it is, with its captions file
co-intelligence-<lang>.vtt), the posters reduced, the guide and the slides copied as they are. --lang: only these videos; without
--docs, the guide and the slides stay as they are. Development tool only: the platform never serves these files (site/ is not part
of an update).
"""
import argparse
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "site" / "co-intelligence"
DOCS = ("guide-co-intelligence.pdf", "guide-co-intelligence-en.pdf",
        "presentation-co-intelligence.pptx", "presentation-co-intelligence-en.pptx")


def video(src, dest):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", "scale=1600:900:flags=lanczos,format=yuv420p",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-tune", "stillimage", "-c:a", "copy", "-movflags", "+faststart", str(dest)],
                   check=True)


def picture(src, dest, size, crop=None):
    from PIL import Image  # development tool only
    im = Image.open(src).convert("RGB")
    if crop:  # (left, top) as a share of the picture; the crop keeps 16:9
        w = int(im.width * crop[2])
        h = w * 9 // 16
        x, y = int(im.width * crop[0]), int(im.height * crop[1])
        im = im.crop((x, y, x + w, y + h))
    im.resize(size, Image.LANCZOS).save(dest, "JPEG", quality=82, optimize=True, progressive=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--videos", type=Path, required=True, help="make.py's --out (fr/ and en/ inside)")
    ap.add_argument("--docs", type=Path, help="where guide_pdf.py and deck.py wrote")
    ap.add_argument("--lang", default="en,fr")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in args.lang.split(","):
        video(args.videos / lang / "video.mp4", OUT / "co-intelligence-{}.mp4".format(lang))
        picture(args.videos / lang / "poster.jpg", OUT / "poster-{}.jpg".format(lang), (1280, 720))
        vtt = args.videos / lang / "narration.vtt"
        if vtt.exists():
            shutil.copyfile(vtt, OUT / "co-intelligence-{}.vtt".format(lang))
    if "en" in args.lang.split(","):  # the thumbnail of the home page: the Rover's functional structure, the most telling screen
        picture(args.videos / "en" / "shots" / "p3_structure.jpg", OUT / "thumb.jpg", (640, 360), crop=(0.17, 0.0, 0.62))
    for name in DOCS if args.docs else ():
        shutil.copyfile(args.docs / name, OUT / name)
    for f in sorted(OUT.iterdir()):
        print("{} ({:.1f} Mo)".format(f.relative_to(OUT.parent.parent), f.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
