"""Guide Co-Intelligence: the voice-over of the video, from narration.json.

    python3 tools/guide_ia/narrate.py synth --lang en --out /tmp/guide_ia --models ~/kokoro
    python3 tools/guide_ia/narrate.py mix --lang en --out /tmp/guide_ia

synth: each beat of narration.json, sentence after sentence, in a synthetic voice (Kokoro, 82M parameters, on this computer: the
model files kokoro-v1.0.onnx and voices-v1.0.bin of github.com/thewh1teagle/kokoro-onnx, release « model-files-v1.0 »;
`pip install kokoro-onnx`). Writes `<out>/voice/<lang>/<beat>.wav` and `beats.json` (length of each beat, start and end of each
sentence), which record.js reads (--voice) to hold each beat on screen until its voice has finished. A beat whose text, voice and
speed have not changed is kept as it is. A voice in another language (fr: ff_siwis) says the words of `english` (Space, backlog…)
in English: each sentence goes to the voice as phonemes, the French parts read in French, those words in English.

mix: places each beat where record.js saw it start (`<out>/<lang>/marks.json`), levels the voice for the web (loudnorm) and writes it
into `<out>/<lang>/video.mp4`, with `narration.vtt` (one cue per sentence) beside it.
Development tool only: nothing of it runs in the platform.
"""
import argparse
import hashlib
import json
import re
import subprocess
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATE = 24000
GAP = 0.22  # silence between two sentences of a beat, in seconds


def load():
    return json.loads((HERE / "narration.json").read_text(encoding="utf-8"))


def spoken(text, say):
    """The text as the voice must read it: `say` rewrites whole words only (DFMEA → D F M E A)."""
    for word, voice in say.items():
        text = re.sub(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", voice, text)
    return text


CODES = {"en": "en-us", "fr": "fr-fr"}
MARK = re.compile(r"\([a-z]{2,3}(?:-[a-z]+)?\)")  # espeak's (en) … (fr) switches, never spoken


def phonemes(engine, text, lang, english):
    """The phonemes of a sentence: the words of `english` in English, the rest in the voice's language."""
    words = sorted(english, key=len, reverse=True)
    pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(w) for w in words) + r")(?![\w-])")
    chunks, pos = [], 0
    for m in pattern.finditer(text):
        chunks += [(text[pos:m.start()], CODES[lang]), (m.group(0), "en-us")]
        pos = m.end()
    chunks.append((text[pos:], CODES[lang]))
    out = []
    for chunk, code in chunks:
        if not re.search(r"\w", chunk):  # punctuation only: kept for the pause
            out.append(chunk.strip())
            continue
        out.append(MARK.sub("", engine.tokenizer.phonemize(chunk.strip(), code)).strip())
    return re.sub(r"\s+", " ", " ".join(x for x in out if x)).strip()


def say_one(engine, sentence, lang, voice, speed, english):
    if english:
        return engine.create(phonemes(engine, sentence, lang, english), voice=voice, speed=speed, lang=CODES[lang], is_phonemes=True)
    return engine.create(sentence, voice=voice, speed=speed, lang=CODES[lang])


def trim(samples, floor=0.004):
    """Silence cut at both ends of a sentence, 40 ms kept."""
    import numpy as np  # development tool only
    loud = np.flatnonzero(np.abs(samples) > floor)
    if not len(loud):
        return samples[:0]
    pad = int(0.04 * RATE)
    return samples[max(0, loud[0] - pad):loud[-1] + pad]


def write_wav(path, samples):
    import numpy as np
    pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())


def read_wav(path):
    import numpy as np
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32") / 32767


def synth(lang, out, models):
    import numpy as np
    from kokoro_onnx import Kokoro  # development tool only (pip install kokoro-onnx)
    script = load()
    voice, speed, say = script["voice"][lang], script["speed"][lang], script["say"].get(lang, {})
    english = script.get("english", {}).get(lang, [])
    folder = out / "voice" / lang
    folder.mkdir(parents=True, exist_ok=True)
    index = folder / "beats.json"
    old = json.loads(index.read_text(encoding="utf-8"))["beats"] if index.exists() else {}
    engine = None
    beats = {}
    for key, texts in script["beats"].items():
        sentences = texts[lang]
        stamp = hashlib.sha256(json.dumps([voice, speed, say, english, sentences], ensure_ascii=False).encode()).hexdigest()[:16]
        wav = folder / (key + ".wav")
        if old.get(key, {}).get("stamp") == stamp and wav.exists():
            beats[key] = old[key]
            continue
        engine = engine or Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
        parts, chunks, at = [], [], 0.0
        for i, sentence in enumerate(sentences):
            samples, rate = say_one(engine, spoken(sentence, say), lang, voice, speed, english)
            assert rate == RATE, rate
            samples = trim(samples)
            if i:
                chunks.append(np.zeros(int(GAP * RATE), dtype="float32"))
                at += GAP
            chunks.append(samples)
            parts.append([round(at, 3), round(at + len(samples) / RATE, 3), sentence])
            at += len(samples) / RATE
        write_wav(wav, np.concatenate(chunks))
        beats[key] = {"dur": round(at, 3), "parts": parts, "stamp": stamp}
        print("{:10} {:5.1f} s  {}".format(key, at, " ".join(sentences)[:70]))
    index.write_text(json.dumps({"lang": lang, "voice": voice, "beats": beats}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("{} beats, {:.0f} s of voice → {}".format(len(beats), sum(b["dur"] for b in beats.values()), index))
    return index


def stamp_vtt(seconds):
    ms = int(round(seconds * 1000))
    return "{:02d}:{:02d}:{:02d}.{:03d}".format(ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def duration(video):
    got = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True)
    return float(got.stdout.strip())


def has_audio(video):
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True)
    return bool(got.stdout.strip())


def mix(lang, out):
    import numpy as np
    folder = out / lang
    video = folder / "video.mp4"
    beats = json.loads((out / "voice" / lang / "beats.json").read_text(encoding="utf-8"))["beats"]
    marks = json.loads((folder / "marks.json").read_text(encoding="utf-8"))
    length = duration(video)
    track = np.zeros(int((length + 1) * RATE), dtype="float32")
    cues, missing = [], set(beats) - {k for k, _ in marks}
    for key, start in marks:
        clip = read_wav(out / "voice" / lang / (key + ".wav"))
        at = int(start * RATE)
        if at + len(clip) > len(track):
            raise SystemExit("La voix de « {} » dépasse la fin de la vidéo ({:.1f} s).".format(key, length))
        track[at:at + len(clip)] += clip
        cues += [(start + a, start + b, text) for a, b, text in beats[key]["parts"]]
    raw = folder / "narration.wav"
    write_wav(raw, track[:int(length * RATE)])
    vtt = ["WEBVTT", ""]
    for i, (a, b, text) in enumerate(cues, 1):
        vtt += [str(i), "{} --> {}".format(stamp_vtt(a), stamp_vtt(b)), text, ""]
    (folder / "narration.vtt").write_text("\n".join(vtt), encoding="utf-8")
    silent = folder / "video_silent.mp4"  # the video as make.py encoded it; a second mix starts from it again
    if not has_audio(video):
        video.replace(silent)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(raw), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", str(video)], check=True)
    print("{}: {} beats placed, {} cues, {:.1f} s{}".format(video, len(marks), len(cues), length,
                                                          ", sans repère : " + ", ".join(sorted(missing)) if missing else ""))
    return video


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("step", choices=("synth", "mix"))
    ap.add_argument("--lang", default="en")
    ap.add_argument("--out", type=Path, default=Path("/tmp/guide_ia"))
    ap.add_argument("--models", type=Path, default=Path.home() / "kokoro", help="kokoro-v1.0.onnx and voices-v1.0.bin")
    args = ap.parse_args()
    if args.step == "synth":
        synth(args.lang, args.out, args.models)
    else:
        mix(args.lang, args.out)


if __name__ == "__main__":
    main()
