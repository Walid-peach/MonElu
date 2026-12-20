"""Compose an upbeat track (A minor, 110 BPM) and mix in soft motion sounds from events.json."""

import json
import sys

import numpy as np
import synth
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = synth.SR
BPM = 110
BEAT = 60 / BPM
BAR = 4 * BEAT
rng = np.random.default_rng(11)

PROGRESSION = [
    ([57, 60, 64, 69], 45),
    ([53, 57, 60, 65], 41),
    ([55, 60, 64, 67], 48),
    ([55, 59, 62, 67], 43),
]


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    ph = (f * (1 + detune) * t) % 1.0
    return 2 * ph - 1


def lowpass(x, cutoff, order=2):
    return sosfilt(butter(order, cutoff, fs=SR, output="sos"), x)


def highpass(x, cutoff, order=2):
    return sosfilt(butter(order, cutoff, btype="high", fs=SR, output="sos"), x)


def place(buf, start, sig, gain=1.0):
    a = int(start * SR)
    if a >= len(buf):
        return
    b = min(a + len(sig), len(buf))
    buf[a:b] += sig[: b - a] * gain


def kick():
    t = np.arange(int(0.35 * SR)) / SR
    f = 50 + 110 * np.exp(-t / 0.03)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    return s + 0.12 * lowpass(rng.standard_normal(len(t)), 3000) * np.exp(-t / 0.003)


def clap():
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    s = sosfilt(butter(2, [900, 4000], btype="band", fs=SR, output="sos"), rng.standard_normal(n))
    e = np.exp(-t / 0.06)
    for d in (0.0, 0.012, 0.024):
        e[int(d * SR) :] += 0.5 * np.exp(-(t[: n - int(d * SR)]) / 0.01)
    return 0.6 * s * e


def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR)
    t = np.arange(n) / SR
    s = highpass(rng.standard_normal(n), 7000)
    return 0.35 * s * np.exp(-t / (0.06 if open_ else 0.015))


def pluck(f, dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = (
        np.sin(2 * np.pi * f * t)
        + 0.45 * np.sin(4 * np.pi * f * t)
        + 0.15 * np.sin(6 * np.pi * f * t)
    )
    return s * np.exp(-t / 0.16) * np.minimum(1, t / 0.003)


def compose(total):
    n = int(total * SR)
    pad_l, pad_r = np.zeros(n), np.zeros(n)
    bass, arp, drums = np.zeros(n), np.zeros(n), np.zeros(n)
    bars = int(np.ceil(total / BAR))
    last_full = bars - 2
    for b in range(bars):
        notes, root = PROGRESSION[b % 4]
        t0 = b * BAR
        final = b >= last_full
        if final:
            notes, root = PROGRESSION[0]
        length = (total - t0) if b == bars - 1 or final else BAR + 0.4
        m = int(length * SR)
        e = np.minimum(1, np.arange(m) / (0.25 * SR)) * np.minimum(
            1, (m - np.arange(m)) / (0.35 * SR)
        )
        for note in notes:
            f = hz(note)
            pad_l[int(t0 * SR) : int(t0 * SR) + m] += (
                (saw(f, m, -0.004) + saw(f, m, 0.003)) * e * 0.5
            )
            pad_r[int(t0 * SR) : int(t0 * SR) + m] += (
                (saw(f, m, 0.004) + saw(f, m, -0.002)) * e * 0.5
            )
        if final and b == last_full:
            continue
        if final:
            continue
        for step in range(8):
            ts = t0 + step * BEAT / 2
            if b >= 1:
                m8 = int(BEAT / 2 * SR * 0.9)
                bt = np.arange(m8) / SR
                note = root + (12 if step % 4 == 3 else 0)
                place(bass, ts, saw(hz(note), m8) * np.exp(-bt / 0.16) * np.minimum(1, bt / 0.004))
            tones = [notes[i % len(notes)] + 12 for i in (0, 2, 1, 3, 2, 0, 3, 1)]
            if b % 2 == 1 or step % 2 == 0:
                place(arp, ts, pluck(hz(tones[step])), 0.8 if step % 2 == 0 else 0.55)
        if b >= 1:
            for beat in range(4):
                place(drums, t0 + beat * BEAT, kick(), 1.0)
                place(drums, t0 + beat * BEAT + BEAT / 2, hat(open_=beat == 3), 0.9)
                if beat % 2 == 1:
                    place(drums, t0 + beat * BEAT, clap(), 0.8)
            if b >= 3:
                for beat in range(4):
                    place(drums, t0 + beat * BEAT + BEAT / 4, hat(), 0.35)
                    place(drums, t0 + beat * BEAT + 3 * BEAT / 4, hat(), 0.35)

    duck = np.ones(n)
    for b in range(1, last_full):
        for beat in range(4):
            a = int((b * BAR + beat * BEAT) * SR)
            m = min(int(0.3 * SR), n - a)
            if m > 0:
                duck[a : a + m] = np.minimum(
                    duck[a : a + m], 1 - 0.55 * np.exp(-np.arange(m) / (0.08 * SR))
                )

    pad_l, pad_r = lowpass(pad_l, 1500) * duck, lowpass(pad_r, 1500) * duck
    bass = lowpass(bass, 380, 4) * duck
    arp = lowpass(arp, 5000)
    left = 0.11 * pad_l + 0.30 * bass + 0.13 * arp + 0.38 * drums
    right = 0.11 * pad_r + 0.30 * bass + 0.13 * np.roll(arp, int(0.012 * SR)) + 0.38 * drums
    fade = np.minimum(1, (n - np.arange(n)) / (1.8 * SR))
    return np.tanh(1.2 * left) * fade, np.tanh(1.2 * right) * fade


def fx(data, n, gain):
    left, right = np.zeros(n), np.zeros(n)
    makers = {
        "pop": synth.pop,
        "whoosh": synth.whoosh,
        "sweep": synth.sweep,
        "thump": synth.thump,
        "buzz": synth.buzz,
        "chime": synth.chime,
    }
    level = {
        "tick": 0.5,
        "pop": 0.8,
        "whoosh": 1.0,
        "sweep": 0.6,
        "thump": 0.5,
        "buzz": 1.0,
        "chime": 0.8,
    }
    for i, e in enumerate(data["events"]):
        s = synth.tick(i) if e["kind"] == "tick" else makers[e["kind"]]()
        g = gain * level[e["kind"]]
        place(left, e["t"], s, g)
        place(right, e["t"], s, g)
    return left, right


def main(events_path, out_path, fx_gain="0.9"):
    data = json.load(open(events_path))
    total = data["total"] + 0.3
    ml, mr = compose(total)
    ml /= np.abs(np.stack([ml, mr])).max()
    mr /= np.abs(np.stack([ml, mr])).max()
    fl, fr = fx(data, len(ml), float(fx_gain))
    stereo = np.stack([0.8 * ml + fl, 0.8 * mr + fr], axis=1)
    stereo *= 0.89 / np.abs(stereo).max()
    wavfile.write(out_path, SR, (stereo * 32767).astype(np.int16))
    print(f"wrote {out_path}: {total:.1f}s")


if __name__ == "__main__":
    main(*sys.argv[1:])
