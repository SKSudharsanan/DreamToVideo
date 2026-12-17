"""Code-made background music for the dream episodes (no samples, no AI).

music_bed(total_s, sections, sr) -> float32 mono
sections: [[start_s, end_s, mood], ...]  moods: lazy, night, desert, comic, work, triumph
Sections crossfade over 0.6 s so the episode has one continuous score.
"""
import numpy as np

rng = np.random.default_rng(11)
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


def tone(f, dur, sr, decay=3.0, harm=(1, 0.4, 0.15), attack=0.01):
    t = np.arange(int(dur * sr)) / sr
    s = sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harm))
    env = np.minimum(1, t / attack) * np.exp(-t * decay)
    return (s * env).astype(np.float32)


def pad(freqs, dur, sr):
    t = np.arange(int(dur * sr)) / sr
    s = sum(np.sin(2 * np.pi * f * t + i) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t) for i, f in enumerate(freqs))
    env = np.minimum(1, np.minimum(t / 0.4, (dur - t) / 0.4).clip(0))
    return (s / len(freqs) * env).astype(np.float32)


def kick(sr, amp=1.0):
    t = np.arange(int(0.25 * sr)) / sr
    f = 110 * np.exp(-t * 18) + 45
    return (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 14) * amp).astype(np.float32)


def shaker(sr, amp=0.2):
    n = int(0.06 * sr)
    return (rng.standard_normal(n) * np.exp(-np.arange(n) / (0.012 * sr)) * amp).astype(np.float32)


def put(buf, sig, at, sr, gain=1.0):
    i = int(at * sr)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


CHORDS = {
    "lazy": [["C", "E", "G", "B"], ["A", "C", "E", "G"], ["D", "F", "A", "C"], ["G", "B", "D", "F"]],
    "night": [["A", "C", "E", "B"], ["F", "A", "C", "E"]],
    "desert": [["D", "A", "D#"], ["D", "A", "C"]],
    "work": [["D", "F", "A"], ["A#", "D", "F"], ["C", "E", "G"], ["A", "C#", "E"]],
    "triumph": [["C", "E", "G"], ["G", "B", "D"], ["A", "C", "E"], ["F", "A", "C"]],
}


def section(mood, dur, sr):
    out = np.zeros(int(dur * sr) + sr, np.float32)
    if mood == "comic":  # three falling 'dun dun duuun' hits
        for k, (n, o, d) in enumerate([("D", 3, 0.25), ("C#", 3, 0.25), ("C", 3, 1.2)]):
            sig = tone(hz(n, o), d + 0.3, sr, decay=1.2 if k == 2 else 5, harm=(1, 0.7, 0.5, 0.35, 0.2))
            put(out, sig, 0.05 + k * 0.32, sr, 0.5)
            put(out, kick(sr, 0.6), 0.05 + k * 0.32, sr)
        return out[: int(dur * sr)]
    chords = CHORDS[mood]
    bar = {"lazy": 2.4, "night": 4.0, "desert": 3.2, "work": 2.0, "triumph": 2.4}[mood]
    t, ci = 0.0, 0
    while t < dur:
        ch = chords[ci % len(chords)]
        octv = 3 if mood in ("desert", "work") else 4
        put(out, pad([hz(n, octv) for n in ch], bar + 0.4, sr), t, sr, 0.35 if mood != "night" else 0.3)
        put(out, tone(hz(ch[0], 2), bar, sr, decay=1.0, harm=(1, 0.3)), t, sr, 0.35)  # bass
        if mood == "lazy":  # lazy electric-piano stabs, swung
            for b in (0.0, 0.9, 1.5):
                for n in ch[1:]:
                    put(out, tone(hz(n, 4), 0.6, sr, decay=6, harm=(1, 0.5, 0.1)), t + b, sr, 0.12)
        if mood == "night":  # sparse bell plinks
            for b in (0.5, 2.2):
                put(out, tone(hz(ch[rng.integers(len(ch))], 5), 1.5, sr, decay=2.5, harm=(1, 0.2, 0.3)), t + b, sr, 0.1)
        if mood == "desert":  # hand-drum pulse
            for b in (0.0, 0.8, 1.2, 2.0, 2.4):
                put(out, kick(sr, 0.35), t + b, sr)
        if mood == "work":  # driving beat
            for b in np.arange(0, bar, 0.5):
                put(out, kick(sr, 0.7), t + b, sr)
                put(out, shaker(sr, 0.25), t + b + 0.25, sr)
        if mood == "triumph":
            for k, n in enumerate(ch + [ch[0]]):
                put(out, tone(hz(n, 5), 0.8, sr, decay=3, harm=(1, 0.3)), t + k * 0.3, sr, 0.1)
        t += bar
        ci += 1
    return out[: int(dur * sr)]


def music_bed(total, sections, sr, xfade=0.6):
    bed = np.zeros(int((total + 1) * sr), np.float32)
    for s0, s1, mood in sections:
        a, b = max(0, s0 - xfade / 2), s1 + xfade / 2
        sig = section(mood, b - a, sr)
        n = len(sig); t = np.arange(n) / sr
        env = np.minimum(1, np.minimum(t / xfade, (t[-1] - t) / xfade)).clip(0) if mood != "comic" else np.minimum(1, (t[-1] - t) / 0.2).clip(0)
        put(bed, sig * env, a, sr)
    return bed
