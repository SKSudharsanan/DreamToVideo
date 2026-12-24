#!/usr/bin/env python3
"""Mix voice, code-made sounds and optional music into PROJECT/build/mix.wav.

  python3 mix.py PROJECT        (run timing.py first)

Prints how loud the voice is against everything else on each line. Keep it at least 5 dB above.
"""
import json, os, subprocess, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

if len(sys.argv) != 2:
    sys.exit(__doc__)
proj, SR = sys.argv[1], 44100
script = json.load(open(os.path.join(proj, "script.json"), encoding="utf-8"))
timing = json.load(open(os.path.join(proj, "timing.json"), encoding="utf-8"))
END, N = timing["duration"], int(timing["duration"] * SR)
rng = np.random.default_rng(3)
db = lambda d: 10 ** (d / 20)
tt = lambda d: np.arange(int(d * SR)) / SR
noise = lambda d: rng.standard_normal(int(d * SR))


def load(path, channels, *filters):
    cmd = ["ffmpeg", "-v", "error", "-i", os.path.join(proj, path)] + (["-af", ",".join(filters)] if filters else [])
    r = subprocess.run(cmd + ["-ac", str(channels), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode:
        sys.exit(f"Cannot read {path}: {r.stderr.decode().strip()}")
    return np.frombuffer(r.stdout, "f4").astype("f8").reshape(-1, channels).T


def band(x, lo=None, hi=None):
    kind, f = ("band", [lo, hi]) if lo and hi else ("high", lo) if lo else ("low", hi)
    return sosfilt(butter(2, f, kind, fs=SR, output="sos"), x)


def put(bus, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    x = x[: max(0, N - i)]
    bus[0, i:i + len(x)] += x * gain * np.sqrt(1 - pan)
    bus[1, i:i + len(x)] += x * gain * np.sqrt(1 + pan)


def smooth(x, n):
    return np.convolve(x, np.ones(n) / n, "same")


# ---- sounds made in code: d is the length in seconds
def whoosh(d=.6): return band(noise(d), 250, 2600) * np.sin(np.pi * tt(d) / d) ** 2 * .5
def rumble(d=1.5): return band(noise(d), 45, 300) * np.sin(np.pi * tt(d) / d) * .6
def tick(d=.04): return band(noise(d), 1800, 6500) * np.exp(-tt(d) / .005)
def typing(d=1.2):
    out = np.zeros(int((d + .1) * SR))
    for s in np.arange(0, d, .06):
        k, i = tick() * .3, int((s + rng.uniform(0, .02)) * SR)
        out[i:i + len(k)] += k
    return out
def thud(d=.7):
    t = tt(d)
    return np.sin(2 * np.pi * np.cumsum(52 * (1 + 1.4 * np.exp(-t / .03))) / SR) * np.exp(-t / .14) * .5 + band(noise(d), None, 500) * np.exp(-t / .05) * .25
def bell(d=1.4):
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * 1174.7 * k * t) * np.exp(-t * k / .5) for k, a in ((1, 1), (2.01, .3), (3.02, .12))) * np.minimum(1, t / .004) * .1
def squish(d=.5):  # wet clay being pressed: noise through a narrow band that slides down in little steps
    t, out = tt(d), np.zeros(int(d * SR))
    for k in range(5):
        env = np.exp(-((t - d * (.1 + k * .18)) / (d * .09)) ** 2)
        out += band(noise(d), 900 * .8 ** k, 1500 * .8 ** k) * env * (1.4 - k * .12)
    return out * .8
def pop(d=.22):
    t = tt(d)
    return np.sin(2 * np.pi * np.cumsum(260 + 900 * np.minimum(1, t / .05)) / SR) * np.exp(-t / .035) * np.minimum(1, t / .002) * .45
SOUNDS = {f.__name__: f for f in (whoosh, rumble, tick, typing, thud, bell, squish, pop)}

voice, fx, music = np.zeros((2, N)), np.zeros((2, N)), np.zeros((2, N))
for line in timing["lines"].values():
    if not line["audio"]:
        continue
    x = band(load(line["audio"], 1, f"atempo={timing['speed']}")[0], 75)
    loud = x[np.abs(x) > .03 * np.abs(x).max()]
    if not len(loud):
        sys.exit(f"{line['audio']} is silent")
    x = x / np.sqrt((loud ** 2).mean()) * db(-18)          # same loudness for every line
    level = np.sqrt(smooth(x ** 2, 882)) + 1e-6
    x *= np.minimum(1, (level / db(-19)) ** -.4) * db(1.5)  # gentle compression
    x[:400] *= np.linspace(0, 1, 400)
    x[-400:] *= np.linspace(1, 0, 400)
    put(voice, x, line["at"])
for s in timing["sounds"]:
    if s["type"] not in SOUNDS:
        sys.exit(f"No sound named '{s['type']}'. Use: {', '.join(SOUNDS)}")
    x = SOUNDS[s["type"]](s["dur"]) if "dur" in s else SOUNDS[s["type"]]()
    put(fx, x, s["t"], s.get("gain", 1), s.get("pan", 0))
AMBIENCE = {"sea": (180, 1500, .045), "wind": (120, 700, .05), "city": (60, 400, .06)}
if script.get("ambience", "none") != "none":
    lo, hi, g = AMBIENCE[script["ambience"]]
    for i in range(2):
        fx[i] += band(rng.standard_normal(N), lo, hi) * (.6 + .4 * np.sin(2 * np.pi * (.13 + .04 * i) * np.arange(N) / SR + i)) * g
if script.get("music"):
    m, X, at = load(script["music"], 2), int(.8 * SR), 0
    if m.shape[1] < 4 * SR:
        sys.exit("The music file is too short")
    ramp = np.linspace(0, np.pi / 2, X)
    while at < N:  # repeat with a crossfade when the music is shorter than the video
        x = m.copy()
        x[:, -X:] *= np.cos(ramp)
        if at:
            x[:, :X] *= np.sin(ramp)
        n = min(x.shape[1], N - at)
        music[:, at:at + n] += x[:, :n]
        at += x.shape[1] - X
    music *= db(-20) / (np.sqrt((music ** 2).mean()) + 1e-9) * script.get("musicGain", 1)

duck = smooth(np.clip(np.sqrt(smooth(voice[0] ** 2, 8820)) / db(-27), 0, 1), 8820)
v = voice * 1.15
rest = fx * .8 * (1 - .45 * duck) + music * (1 - .6 * duck)
for lid, l in timing["lines"].items():
    if l["audio"]:
        a, b = int(l["at"] * SR), int(l["end"] * SR)
        rms = lambda x: 20 * np.log10(np.sqrt((x[:, a:b] ** 2).mean()) + 1e-6)
        gap = rms(v) - rms(rest)
        print(f"{lid}: voice {gap:.1f} dB above the rest" + ("   <- too close, lower the music or sounds" if gap < 5 else ""))
mix = (v + rest) * np.interp(np.arange(N) / SR, [0, END - .6, END - .02], [1, 1, 0])
mix = np.tanh(mix * 1.2) / 1.08
os.makedirs(os.path.join(proj, "build"), exist_ok=True)
with wave.open(os.path.join(proj, "build", "mix.wav"), "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((np.clip(mix.T, -1, 1) * 32767).astype("<i2").tobytes())
print("wrote build/mix.wav")
