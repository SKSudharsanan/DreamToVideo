"""Dream-stories renderer: turns scene images + voice clips into an animated 9:16 video.

No paid video model. Everything (camera moves, shakes, flashes, glows, swinging light,
synthesised sound effects, ambience, subtitles) is done here with numpy + ffmpeg.

Usage:  python3 render.py episode.json
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image

W, H, FPS, SR = 720, 1280, 24, 44100


WATERMARK = "made with dream-to-cartoon \u00b7 @sudharsanan_kirubanandhan"


def set_format(fmt):
    """"shorts" (default) = 720x1280 vertical; "long" = 1280x720 landscape for YouTube long form."""
    global W, H
    W, H = (1280, 720) if str(fmt).lower().startswith("l") else (720, 1280)


# ---------------------------------------------------------------- helpers
def ease(t):  # smooth 0..1
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def keyframes(kfs, t):
    """kfs: list of [time, cx, cy, zoom]; returns interpolated (cx, cy, zoom)."""
    if t <= kfs[0][0]:
        return kfs[0][1:]
    for a, b in zip(kfs, kfs[1:]):
        if a[0] <= t <= b[0]:
            u = ease((t - a[0]) / max(b[0] - a[0], 1e-6))
            return [lerp(x, y, u) for x, y in zip(a[1:], b[1:])]
    return kfs[-1][1:]


def load_audio(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


# ------------------------------------------------------- synthesised SFX
rng = np.random.default_rng(7)


def sfx(kind, dur=None):
    if kind == "bang":
        n = int(SR * 0.6); t = np.arange(n) / SR
        return (rng.standard_normal(n) * np.exp(-t * 9) * 0.9 + np.sin(2 * np.pi * 55 * t) * np.exp(-t * 6)).astype(np.float32)
    if kind == "whoosh":
        n = int(SR * 0.5); t = np.arange(n) / SR
        noise = np.convolve(rng.standard_normal(n), np.ones(30) / 30, "same")
        return (noise * np.sin(np.pi * t / t[-1]) ** 2 * 1.5).astype(np.float32)
    if kind == "heartbeat":
        n = int(SR * (dur or 6)); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
        for beat in np.arange(0, t[-1], 0.75):
            for off, amp in ((0, 1.0), (0.18, 0.7)):
                i = int((beat + off) * SR); m = min(int(SR * 0.15), n - i)
                if m > 0:
                    tt = np.arange(m) / SR
                    out[i:i + m] += (np.sin(2 * np.pi * 50 * tt) * np.exp(-tt * 30) * amp).astype(np.float32)
        return out * 0.8
    if kind == "tick":
        n = int(SR * (dur or 4)); out = np.zeros(n, np.float32)
        for k in np.arange(0, n / SR, 0.5):
            i = int(k * SR); m = min(600, n - i)
            out[i:i + m] += rng.standard_normal(m).astype(np.float32) * np.exp(-np.arange(m) / 80) * 0.3
        return out
    if kind == "gasp":
        n = int(SR * 0.7); t = np.arange(n) / SR
        noise = np.convolve(rng.standard_normal(n), np.ones(8) / 8, "same")
        return (noise * np.sin(np.pi * np.minimum(t / 0.7, 1)) * 0.6).astype(np.float32)
    if kind == "birds":
        n = int(SR * (dur or 8)); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
        for start in rng.uniform(0, max(t[-1] - 0.4, 0.1), int(t[-1] * 1.5)):
            i = int(start * SR); m = min(int(SR * 0.12), n - i); tt = np.arange(m) / SR
            f = rng.uniform(2500, 4500)
            out[i:i + m] += (np.sin(2 * np.pi * (f + 3000 * tt) * tt) * np.sin(np.pi * tt / tt[-1]) * 0.08).astype(np.float32)
        return out
    raise ValueError(kind)


def drone(dur, base=55.0, mood="dark"):
    n = int(SR * dur); t = np.arange(n) / SR
    freqs = [base, base * 1.5, base * 2.01] if mood == "dark" else [base * 2, base * 2.5, base * 3]
    sig = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate(freqs)) / len(freqs)
    sig *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * t)
    fade = np.minimum(1, np.minimum(t / 1.0, (t[-1] - t) / 1.0))
    return (sig * fade * 0.07).astype(np.float32)


# ------------------------------------------------------- frame effects
def render_frame(img, shot, t, dur):
    ih, iw = img.shape[:2]
    cx, cy, zoom = keyframes(shot["camera"], t)
    # handheld drift + shakes
    dx = math.sin(t * 1.3) * 0.004 + math.sin(t * 0.7) * 0.003
    dy = math.cos(t * 1.1) * 0.003
    for s in shot.get("shake", []):
        if s[0] <= t <= s[1]:
            k = s[2] * (1 - (t - s[0]) / (s[1] - s[0]) * 0.5)
            dx += math.sin(t * 90) * k; dy += math.cos(t * 77) * k
    cw = iw / zoom; ch = cw * H / W
    if ch > ih / zoom * 1.0001:
        ch = ih / zoom; cw = ch * W / H
    x0 = min(max((cx + dx) * iw - cw / 2, 0), iw - cw)
    y0 = min(max((cy + dy) * ih - ch / 2, 0), ih - ch)
    crop = Image.fromarray(img).crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)
    f = np.asarray(crop).astype(np.float32)

    yy, xx = np.mgrid[0:H, 0:W]
    # glow pulse (e.g. the chip): position in image coords -> frame coords
    for g in shot.get("glow", []):
        gx = (g["x"] * iw - x0) / cw * W; gy = (g["y"] * ih - y0) / ch * H
        r = g.get("r", 120) * (1 + 0.25 * math.sin(t * g.get("speed", 6)))
        mask = np.exp(-((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * r * r))[..., None]
        f = f + mask * np.array(g.get("color", [80, 255, 120]), np.float32) * g.get("strength", 0.6)
    # flickering / swinging light
    if "flicker" in shot:
        f *= 1 + shot["flicker"] * (math.sin(t * 23) * 0.5 + math.sin(t * 37) * 0.5) * (rng.random() > 0.85)
    if "swing" in shot:
        s = shot["swing"]
        lx = (s["x"] * iw - x0) / cw * W + math.sin(t * s.get("speed", 2.2)) * W * s.get("amp", 0.25)
        light = np.exp(-((xx - lx) ** 2) / (2 * (W * 0.35) ** 2))[..., None]
        f *= 0.55 + 0.75 * light
    # flashes
    for fl in shot.get("flash", []):
        if fl[0] <= t <= fl[0] + fl[1]:
            a = 1 - (t - fl[0]) / fl[1]
            f = f * (1 - a) + 255 * a
    # vignette + fade in/out
    vig = 1 - 0.35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    f *= vig[..., None]
    fade = min(1, t / 0.25, (dur - t) / 0.25) if shot.get("fade", True) else 1
    f *= max(fade, 0)
    return np.clip(f, 0, 255).astype(np.uint8)


# ------------------------------------------------------- subtitles (ASS)
def ass_time(s):
    h = int(s // 3600); m = int(s % 3600 // 60); sec = s % 60
    return f"{h}:{m:02d}:{sec:05.2f}"


def write_ass(lines, path, font="Noto Sans", font2="Noto Sans", total=None):
    """font: main-language font, e.g. "Noto Sans Tamil" or "Noto Sans Devanagari"; font2: translation line."""
    mv = lambda v: int(v * H / 1280)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,4,2,2,40,40,{mv(210)},1
Style: En,{font2},28,&H0000E5FF,&H00FFFFFF,&H00000000,&H64000000,0,1,0,0,100,100,0,0,1,3,1,2,50,50,{mv(120)},1
Style: Title,{font},64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,3,5,40,40,0,1
Style: Top,{font},56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,3,8,40,40,{mv(150)},1
Style: Card,{font},84,&H0000E5FF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,7,4,5,30,30,0,1
Style: WM,Noto Sans,{18 if W > H else 20},&H60FFFFFF,&H00FFFFFF,&H90000000,&HA0000000,1,0,0,0,100,100,0,0,1,1.5,0,7,24,24,{mv(60)},1
Style: CardEn,{font2},46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,1,0,0,100,100,0,0,1,4,2,2,30,30,{mv(470)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(head)
        end = total or max([l["end"] for l in lines] + [1])
        fh.write(f"Dialogue: 1,0:00:00.00,{ass_time(end)},WM,,0,0,0,,{WATERMARK}\n")
        for l in lines:
            fh.write(f"Dialogue: 0,{ass_time(l['start'])},{ass_time(l['end'])},{l['style']},,0,0,0,,{{\\fad(150,150)}}{l['text']}\n")


# ------------------------------------------------------- main
def main(cfg_path):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    set_format(cfg.get("format", "shorts"))
    base = os.path.dirname(os.path.abspath(cfg_path))
    work = cfg.get("work_dir", "/tmp/dream_render"); os.makedirs(work, exist_ok=True)
    total = sum(s["dur"] for s in cfg["shots"])
    mix = np.zeros(int(SR * (total + 1)), np.float32)
    subs = []

    def add(sig, at, gain=1.0):
        i = int(at * SR); j = min(i + len(sig), len(mix)); mix[i:j] += sig[: j - i] * gain

    raw = os.path.join(work, "video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
    t0 = 0.0
    for shot in cfg["shots"]:
        img = np.asarray(Image.open(os.path.join(base, shot["image"])).convert("RGB"))
        dur = shot["dur"]
        for k in range(int(round(dur * FPS))):
            enc.stdin.write(render_frame(img, shot, k / FPS, dur).tobytes())
        for line in shot.get("lines", []):
            voice = load_audio(os.path.join(base, line["audio"]))
            add(voice, t0 + line["at"], line.get("gain", 1.0))
            end = t0 + line["at"] + len(voice) / SR
            subs.append({"start": t0 + line["at"], "end": end, "style": "Main", "text": line.get("text", line.get("ta", ""))})
            if line.get("en"):
                subs.append({"start": t0 + line["at"], "end": end, "style": "En", "text": line["en"]})
        for fx in shot.get("sfx", []):
            add(sfx(fx["kind"], fx.get("dur")), t0 + fx["at"], fx.get("gain", 1.0))
        if shot.get("ambience"):
            add(drone(dur, **shot["ambience"]), t0)
        for sub in shot.get("subs", []):
            subs.append({"start": t0 + sub["at"], "end": t0 + sub["at"] + sub["dur"], "style": "Main", "text": sub.get("text", "")})
            if sub.get("en"):
                subs.append({"start": t0 + sub["at"], "end": t0 + sub["at"] + sub["dur"], "style": "En", "text": sub["en"]})
        for title in shot.get("titles", []):
            subs.append({"start": t0 + title["at"], "end": t0 + title["at"] + title["dur"], "style": title.get("style", "Title"), "text": title["text"]})
        t0 += dur
    enc.stdin.close(); enc.wait()

    peak = np.abs(mix).max() or 1
    mix = (mix / peak * 0.9 * 32767).astype(np.int16)
    wav = os.path.join(work, "mix.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(mix.tobytes())
    ass = os.path.join(work, "subs.ass"); write_ass(subs, ass, cfg.get("font", "Noto Sans"), cfg.get("font2", "Noto Sans"), total)
    out = os.path.join(base, cfg["output"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", wav, "-vf", f"ass={ass}",
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-af", "loudnorm=I=-14:TP=-1.5", "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out, f"{total:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1])
