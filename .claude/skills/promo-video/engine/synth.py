"""Synthesize the sound track from events.json: a soft pad plus one sound per animation event."""

import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(7)


def t_axis(seconds):
    return np.arange(int(seconds * SR)) / SR


def env(n, attack, release):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def glide(f0, f1, seconds):
    t = t_axis(seconds)
    f = np.geomspace(f0, f1, len(t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR), t


def pop():
    s, t = glide(950, 480, 0.12)
    return 0.32 * s * np.exp(-t / 0.035)


def tick(i=0):
    t = t_axis(0.05)
    f = 1900 * (1 + 0.06 * (i % 4))
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 1.5 * t)
    return 0.12 * s * np.exp(-t / 0.012)


def whoosh():
    n = int(0.55 * SR)
    noise = rng.standard_normal(n)
    sos = butter(2, [350, 2600], btype="band", fs=SR, output="sos")
    s = sosfilt(sos, noise)
    t = np.linspace(0, 1, n)
    shape = np.sin(np.pi * t**0.7) ** 2
    return 0.22 * s / np.abs(s).max() * shape


def sweep():
    s, t = glide(320, 760, 1.3)
    s = s + 0.3 * np.sin(2 * np.arcsin(np.clip(s, -1, 1)))
    return 0.05 * s * env(len(t), 0.25, 0.5)


def thump():
    s, t = glide(95, 50, 0.32)
    click = rng.standard_normal(len(t)) * np.exp(-t / 0.004) * 0.15
    return 0.55 * (s * np.exp(-t / 0.09) + click)


def buzz():
    out = []
    for _ in range(2):
        t = t_axis(0.09)
        s = np.sign(np.sin(2 * np.pi * 150 * t)) * np.exp(-t / 0.05)
        out += [s, np.zeros(int(0.05 * SR))]
    s = np.concatenate(out)
    s = sosfilt(butter(2, 1200, fs=SR, output="sos"), s)
    return 0.16 * s


def chime():
    t = t_axis(1.6)
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1046.5, 1), (1568, 0.6), (2093, 0.3)))
    return 0.11 * s * np.exp(-t / 0.45) * env(len(t), 0.004, 0.2)


def pad(total):
    t = t_axis(total)
    chords = [(174.6, 220.0, 261.6, 329.6), (220.0, 261.6, 329.6, 392.0)]
    left = np.zeros_like(t)
    right = np.zeros_like(t)
    seg = total / 4
    for k in range(4):
        notes = chords[k % 2]
        mask_env = np.clip(1 - np.abs((t - (k + 0.5) * seg) / (seg * 0.75)), 0, 1) ** 0.6
        for f in notes:
            left += mask_env * np.sin(2 * np.pi * f * 0.998 * t)
            right += mask_env * np.sin(2 * np.pi * f * 1.002 * t)
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t)
    e = env(len(t), 1.2, 2.0) * lfo
    return 0.022 * left * e, 0.022 * right * e


def main(events_path, out_path):
    data = json.load(open(events_path))
    total = data["total"] + 0.2
    left, right = pad(total)
    makers = {
        "pop": pop,
        "whoosh": whoosh,
        "sweep": sweep,
        "thump": thump,
        "buzz": buzz,
        "chime": chime,
    }
    for i, e in enumerate(data["events"]):
        s = tick(i) if e["kind"] == "tick" else makers[e["kind"]]()
        a = int(e["t"] * SR)
        b = min(a + len(s), len(left))
        pan = 0.5 + 0.15 * np.sin(i)
        left[a:b] += s[: b - a] * (1 - pan) * 2
        right[a:b] += s[: b - a] * pan * 2
    stereo = np.stack([left, right], axis=1)
    stereo *= 0.89 / np.abs(stereo).max()
    wavfile.write(out_path, SR, (stereo * 32767).astype(np.int16))
    print(f"wrote {out_path}: {total:.1f}s, {len(data['events'])} events")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
