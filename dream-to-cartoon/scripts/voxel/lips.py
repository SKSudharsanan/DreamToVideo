#!/usr/bin/env python3
"""Mouth shapes for every line, 24 per second. Writes PROJECT/lips.json.

  python3 lips.py PROJECT        (run timing.py first)

Listens to the vowel in each recording, so it works in any language. A line without a
recording gets shapes guessed from its letters, which is only good enough for a test.
"""
import json, os, subprocess, sys
import numpy as np

if len(sys.argv) != 2:
    sys.exit(__doc__)
proj, SR, HOP, ORDER = sys.argv[1], 12000, 500, 13
timing = json.load(open(os.path.join(proj, "timing.json"), encoding="utf-8"))


def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(proj, path), "-af", f"atempo={timing['speed']}",
                        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"Cannot read {path}: {r.stderr.decode().strip()}")
    return np.frombuffer(r.stdout, "f4").astype(float)


def formants(s):
    """The two lowest resonances of the mouth, in Hz: together they tell the vowel."""
    y = np.append(s[0], s[1:] - .95 * s[:-1]) * np.hamming(len(s))
    r = np.correlate(y, y, "full")[len(y) - 1:len(y) + ORDER]
    R = np.array([[r[abs(i - j)] for j in range(ORDER)] for i in range(ORDER)])
    roots = np.roots(np.r_[1, -np.linalg.solve(R + np.eye(ORDER) * (r[0] * 1e-4 + 1e-12), r[1:])])
    roots = roots[roots.imag > 0]
    f, width = np.angle(roots) * SR / 2 / np.pi, -np.log(np.abs(roots)) * SR / np.pi
    f = sorted(f[(f > 200) & (width < 500)])
    return (f + [500, 1500][len(f):])[:2] if len(f) < 2 else f[:2]


def from_sound(x):
    level = [np.sqrt((x[i:i + HOP] ** 2).mean()) for i in range(0, len(x), HOP)]
    peak, out = np.percentile(level, 95) + 1e-9, []
    for n, i in enumerate(range(0, len(x), HOP)):
        s, loud = x[max(0, i - 150):i + HOP + 150], level[n] / peak
        if len(s) < 300 or loud < .13:
            out.append("M")
            continue
        f1, f2 = formants(s)
        if np.mean(np.diff(np.sign(s)) != 0) > .38:
            out.append("S")
        elif f1 > 560 and loud > .35:
            out.append("A")
        elif f2 > 1750:
            out.append("I" if f1 < 420 else "E")
        elif f2 < 1150:
            out.append("U" if f1 < 420 else "O")
        else:
            out.append("E" if loud < .6 else "A")
    return out


def from_letters(line):
    n = int(np.ceil((line["end"] - line["at"]) * 24))
    out, words = ["M"] * n, line["words"]
    for k, (w, t) in enumerate(words):
        end = words[k + 1][1] if k + 1 < len(words) else line["end"]
        shapes = [c.upper() if c in "aeiou" else "S" if c in "sz" else "M" if c in "mbp" else "E" for c in w.lower() if c.isalpha()]
        a, b = int((t - line["at"]) * 24), int((end - line["at"]) * 24)
        for i in range(a, min(b, n)):
            out[i] = shapes[(i - a) * len(shapes) // max(1, b - a)] if shapes else "M"
    return out


lips = {}
for lid, line in timing["lines"].items():
    s = from_sound(load(line["audio"])) if line["audio"] else from_letters(line)
    for j in range(1, len(s) - 1):  # no single-frame flicker
        if s[j - 1] == s[j + 1] != s[j] != "M":
            s[j] = s[j - 1]
    lips[lid] = "".join(s)
    print(f"{lid}: {lips[lid]}")
json.dump(lips, open(os.path.join(proj, "lips.json"), "w"))
