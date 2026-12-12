"""Guide Co-Intelligence: record the video of the Rover, pass by pass, on a fresh development server, in French and in English.

    python3 tools/guide_ia/make.py --out /tmp/guide_ia [--lang fr,en] [--scenes intro,pass0,...] [--no-video]

For each language: a new server on an empty data folder, record.js plays the scenes (Playwright, Chromium), then ffmpeg assembles
the frames into `<out>/<lang>/video.mp4` with its poster. The stills for the PDF and the slides land in `<out>/<lang>/shots/`.
Development tool only (Playwright and ffmpeg): nothing of it runs in the platform.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE))

from tools.guide_ia import source  # noqa: E402


def encode(folder):
    """frames.txt (each frame with its duration) → video.mp4 at 30 images/s, 1920 × 1080, and poster.jpg."""
    video = folder / "video.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(folder / "frames.txt"),
                    "-vf", "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "26",
                    "-tune", "stillimage", "-movflags", "+faststart", str(video)], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "4", "-i", str(video), "-frames:v", "1", "-q:v", "3",
                    str(folder / "poster.jpg")], check=True)
    return video


def record(lang, out, scenes):
    folder = out / lang
    zips = out / "zips"
    zips.mkdir(parents=True, exist_ok=True)
    source.source_zip(zips)  # the whole Rover once, cached for every language
    with tempfile.TemporaryDirectory() as tmp:
        port = source.free_port()
        proc = source.start(Path(tmp), port)
        try:
            cmd = ["node", str(BASE / "tools" / "guide_ia" / "record.js"), "--port", str(port), "--lang", lang, "--out", str(folder),
                   "--zips", str(zips)]
            if scenes:
                cmd += ["--scenes", scenes]
            done = subprocess.run(cmd, cwd=str(BASE))
        finally:
            proc.terminate()
            proc.wait(10)
    if done.returncode:
        raise SystemExit("record.js a échoué ({}) : voir {}".format(lang, folder / "problems.txt"))
    return folder


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("/tmp/guide_ia"))
    ap.add_argument("--lang", default="fr,en")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--no-video", action="store_true")
    args = ap.parse_args()
    if not shutil.which("ffmpeg") and not args.no_video:
        raise SystemExit("ffmpeg introuvable.")
    for lang in args.lang.split(","):
        folder = record(lang, args.out, args.scenes)
        if not args.no_video:
            video = encode(folder)
            print("{}: {} ({:.1f} Mo)".format(lang, video, video.stat().st_size / 1e6))
            shutil.rmtree(folder / "frames", ignore_errors=True)


if __name__ == "__main__":
    main()
