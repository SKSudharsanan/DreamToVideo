#!/usr/bin/env python3
"""Measure a song for the lyric video: beat, loudness of the voice (for lip-sync), possible line starts.

Usage: python3 analyze_song.py PROJECT/song.mp3 PROJECT     (writes PROJECT/analysis.json)
Also prints lyrics saved inside the file: Suno stores the lyrics it was given there.
"""
import json, os, subprocess, sys
import numpy as np
from scipy.ndimage import percentile_filter, uniform_filter1d

SR, FPS = 22050, 24


def main(path, proj):
    tags = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", path],
                                     capture_output=True, text=True, check=True).stdout).get("format", {}).get("tags", {})
    for k, v in tags.items():
        if "lyric" in k.lower():
            print(f"--- lyrics saved in the file ({k}): compare with the person's lyrics ---\n{v}\n---")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    st = np.frombuffer(raw, np.float32).reshape(-1, 2)
    x = st.mean(1); dur = len(x) / SR
    # beat: strongest periodicity of the onsets, folded into 80-160 BPM
    hop = 512; n = (len(x) - 2048) // hop; win = np.hanning(2048)
    S = np.log1p(np.abs(np.array([np.fft.rfft(x[i * hop:i * hop + 2048] * win) for i in range(n)])))
    fl = np.maximum(np.diff(S, axis=0), 0).sum(1); fl -= fl.mean(); tt = np.arange(len(fl)) * hop / SR + .08  # an onset shows up before the middle of the window
    score = lambda b: abs(np.sum(fl * np.exp(-2j * np.pi * b / 60 * tt)))
    bpm = max(np.arange(80, 160, .05), key=score)
    c = np.sum(fl * np.exp(-2j * np.pi * bpm / 60 * tt)); beat0 = (-np.angle(c) / (2 * np.pi) * 60 / bpm) % (60 / bpm)
    # voice loudness: centre of the stereo picture, 350-3000 Hz, normalised to its surroundings
    f = np.fft.rfftfreq(1024, 1 / SR); w = np.hanning(1024); band = (f > 350) & (f < 3000); v, lo = [], []
    pad = np.pad(st, ((512, 1024), (0, 0)))
    for i in range(int(dur * FPS)):
        a = pad[int(i / FPS * SR):][:1024]; M = np.abs(np.fft.rfft(a.mean(1) * w)); D = np.abs(np.fft.rfft((a[:, 0] - a[:, 1]) / 2 * w))
        v.append(np.maximum(M - D, 0)[band].sum()); lo.append(M[f < 140].sum())
    v = np.array(v); lo = np.array(lo)
    a, b = percentile_filter(v, 15, 49), percentile_filter(v, 92, 49)
    vn = np.clip((v - a) / (b - a + 1e-6), 0, 1) * (b > .12 * np.percentile(v, 95)); bn = np.clip(lo / (np.percentile(lo, 96) + 1e-6), 0, 1)
    json.dump(dict(fps=FPS, duration=round(dur, 3), bpm=round(float(bpm), 2), beat0=round(float(beat0), 3),
                   v=[round(float(q), 2) for q in vn], b=[round(float(q), 2) for q in bn]), open(os.path.join(proj, "analysis.json"), "w"))
    s = uniform_filter1d(v, 5); thr = .25 * np.percentile(s, 90); on = s > thr
    starts = [i / FPS for i in range(8, len(on)) if on[i] and not on[i - 8:i].any()]
    print(f"length {dur:.1f} s, beat {bpm:.1f} BPM, first beat {beat0:.2f} s")
    print("sound restarts after a pause at (rough, instruments count too):", " ".join(f"{q:.1f}" for q in starts))


if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
