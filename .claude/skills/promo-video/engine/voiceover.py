"""Voiceover with ElevenLabs or Gemini TTS, one clip per phrase so each scene syncs to its phrases.

    python voiceover.py DIR generate        # DIR/vo/<hash>.mp3 for every phrase of DIR/script.json
    python voiceover.py DIR status          # how many clips exist; exit 1 when some are missing
    python voiceover.py DIR timing          # DIR/build/timing.json: scene durations and phrase cues
    python voiceover.py DIR mix MUSIC OUT   # voice over ducked music

A clip is named after a hash of its provider, voice, model, tag and text, so editing a phrase
regenerates only that phrase and an unchanged phrase is never paid for twice.
The API key comes from the environment, then DIR/.env, then the macOS Keychain entry of that name.
"""

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from scipy.io import wavfile

SR = 48000
LEAD, TAIL = 0.45, 0.8
DEFAULT_MIN_DUR = 4.0
TRIM = (
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
    "silenceremove=start_periods=1:start_threshold=-45dB,areverse"
)
KEY_NAMES = {"elevenlabs": "ELEVENLABS_API_KEY", "gemini": "GEMINI_API_KEY"}


class Video:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.script = json.loads((self.root / "script.json").read_text())
        self.slides = json.loads((self.root / "slides.json").read_text())
        self.vo = self.root / "vo"
        self.build = self.root / "build"
        self.scenes = self.script["scenes"]
        if len(self.scenes) != len(self.slides["scenes"]):
            sys.exit(
                f"script.json has {len(self.scenes)} scenes, slides.json has "
                f"{len(self.slides['scenes'])}; they must match one to one"
            )
        for s, phrases in enumerate(self.scenes):
            if not phrases:
                sys.exit(f"scene {s + 1} of script.json has no phrase")

    @property
    def provider(self):
        return self.script.get("provider", "elevenlabs")

    def clip(self, phrase):
        p = self.provider
        cfg = self.script.get(p, {})
        voice = cfg.get("voice_id") or cfg.get("voice")
        extra = phrase.get("style", "") if p == "gemini" else ""
        key = json.dumps([p, voice, cfg.get("model"), phrase.get("tag"), phrase["text"], extra])
        return self.vo / f"{hashlib.sha1(key.encode()).hexdigest()[:16]}.mp3"

    def phrases(self):
        for s, phrases in enumerate(self.scenes):
            for p, phrase in enumerate(phrases):
                yield s, p, phrase

    def missing(self):
        return [(s, p) for s, p, phrase in self.phrases() if not self.clip(phrase).exists()]

    def secret(self, name):
        if os.environ.get(name):
            return os.environ[name]
        env = self.root / ".env"
        if env.exists():
            for line in env.read_text().splitlines():
                k, sep, v = line.partition("=")
                if sep and k.strip().removeprefix("export ") == name:
                    return v.strip().strip("'\"")
        found = subprocess.run(
            ["security", "find-generic-password", "-s", name, "-w"],
            capture_output=True,
            text=True,
        )
        return found.stdout.strip() if found.returncode == 0 else None


def trim_to(raw, out):
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw)]
        + ["-af", TRIM, "-b:a", "192k", str(out)],
        check=True,
    )
    raw.unlink()


def gemini_clip(video, key, phrase, out):
    g = video.script["gemini"]
    base = g.get("base_style", "")
    style = f"{base}; {phrase['style']}" if phrase.get("style") else base
    text = phrase["text"]
    body = json.dumps(
        {
            "contents": [
                {"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}
            ],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"voice": g["voice"]}},
            },
        }
    ).encode()
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{g['model']}:generateContent",
        data=body,
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    for _ in range(8):
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as err:
            detail = err.read().decode(errors="replace")
            wait = re.search(r"retry in ([0-9.]+)s", detail)
            if err.code == 429 and wait and "per minute" in detail:
                print(f"  rate limited, waiting {float(wait.group(1)):.0f}s", flush=True)
                time.sleep(float(wait.group(1)) + 2)
                continue
            sys.exit(f"Gemini returned HTTP {err.code}: {detail[:800]}")
    else:
        sys.exit("Gemini kept rate limiting; try again later.")
    raw = out.with_suffix(".raw.wav")
    audio = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    raw.write_bytes(base64.b64decode(audio))
    trim_to(raw, out)


def elevenlabs_clip(video, key, phrase, out):
    e = video.script["elevenlabs"]
    spoken = phrase["text"].replace("<short pause>", "...")
    if phrase.get("tag"):
        spoken = f"[{phrase['tag']}] {spoken}"
    body = json.dumps({"text": spoken, "model_id": e["model"]}).encode()
    fmt = e.get("output_format", "mp3_44100_128")
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{e['voice_id']}?output_format={fmt}",
        data=body,
        headers={"xi-api-key": key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = out.with_suffix(".raw.mp3")
            raw.write_bytes(resp.read())
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:800]
        sys.exit(f"ElevenLabs returned HTTP {err.code}: {detail}")
    trim_to(raw, out)


def generate(video):
    provider = video.provider
    name = KEY_NAMES[provider]
    todo = video.missing()
    if not todo:
        print("every phrase already has a clip")
        return
    key = video.secret(name)
    if not key:
        sys.exit(f"No {name} in the environment, {video.root / '.env'} or the Keychain.")
    make = elevenlabs_clip if provider == "elevenlabs" else gemini_clip
    video.vo.mkdir(exist_ok=True)
    for s, p in todo:
        phrase = video.scenes[s][p]
        out = video.clip(phrase)
        make(video, key, phrase, out)
        print(f"wrote scene {s + 1} phrase {p + 1} ({provider}): {out.name}", flush=True)


def status(video):
    total = sum(1 for _ in video.phrases())
    gone = video.missing()
    print(f"voice clips: {total - len(gone)} of {total}")
    for s, p in gone:
        print(f"  missing scene {s + 1} phrase {p + 1}: {video.scenes[s][p]['text']}")
    sys.exit(1 if gone else 0)


def load(path):
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR)]
        + ["-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32)


def min_dur(video, s):
    return video.slides["scenes"][s].get("min_dur", DEFAULT_MIN_DUR)


def timing(video):
    gap = video.script.get("gap", 0.22)
    voiced = not video.missing()
    dur, cues = [], []
    for s, phrases in enumerate(video.scenes):
        t, starts = LEAD, []
        if voiced:
            for phrase in phrases:
                starts.append(round(t, 3))
                t += len(load(video.clip(phrase))) / SR + gap
            end = t - gap + TAIL
        else:
            span = (min_dur(video, s) - LEAD - TAIL) / len(phrases)
            starts = [round(LEAD + k * span, 3) for k in range(len(phrases))]
            end = 0
        cues.append(starts)
        dur.append(round(max(min_dur(video, s), end), 2))
    video.build.mkdir(exist_ok=True)
    data = {"voiced": voiced, "dur": dur, "cues": cues}
    (video.build / "timing.json").write_text(json.dumps(data, indent=1))
    mode = "synced to the voice" if voiced else "placeholder cues, no voice"
    print(f"timing: {len(dur)} scenes, {sum(dur):.1f}s, {mode}")


def mix(video, music_path, out_path):
    t = json.loads((video.build / "timing.json").read_text())
    starts = [sum(t["dur"][:i]) for i in range(len(t["dur"]))]
    _, music = wavfile.read(music_path)
    music = music.astype(np.float32) / 32768
    voice = np.zeros(len(music), dtype=np.float32)
    for s, p, phrase in video.phrases():
        clip = load(video.clip(phrase))
        a = int((starts[s] + t["cues"][s][p]) * SR)
        b = min(a + len(clip), len(voice))
        voice[a:b] += clip[: b - a]
    level = np.convolve(np.abs(voice), np.ones(int(0.25 * SR)) / (0.25 * SR), mode="same")
    duck = 1 - 0.72 * np.clip(level / (level.max() * 0.15 + 1e-9), 0, 1)
    duck = np.convolve(duck, np.ones(int(0.3 * SR)) / (0.3 * SR), mode="same")
    voice *= 0.9 / (np.abs(voice).max() + 1e-9)
    out = music * duck[:, None] * 0.55 + voice[:, None]
    out *= 0.89 / np.abs(out).max()
    wavfile.write(out_path, SR, (out * 32767).astype(np.int16))
    print("wrote", out_path)


def main(argv):
    if len(argv) < 3 or argv[2] not in {"generate", "status", "timing", "mix"}:
        sys.exit(__doc__)
    video = Video(argv[1])
    cmd = argv[2]
    if cmd == "mix":
        mix(video, argv[3], argv[4])
    else:
        {"generate": generate, "status": status, "timing": timing}[cmd](video)


if __name__ == "__main__":
    main(sys.argv)
