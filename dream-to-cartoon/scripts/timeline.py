"""Bake an episode.json into a per-frame timeline.json for Blender (camera, mouths, flashes),
and a mix.wav + subs.ass for the final mux. Reuses render.py's logic so both paths match.

Usage: python3 timeline.py episode.json out_dir
"""
import json, math, os, sys, wave
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

FPS = R.FPS


def mouth_track(sig, nframes, offset_frames):
    hop = R.SR // FPS
    n = len(sig) // hop
    rms = np.array([np.sqrt(np.mean(sig[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    if rms.max() == 0:
        return {}
    th = rms.max() * 0.22
    opened = rms > th
    out = {}
    run = 0
    for i, o in enumerate(opened):
        run = run + 1 if o else 0
        # chatter: close briefly every few frames of continuous sound so it reads as syllables
        val = 1 if (o and not (run > 3 and run % 4 == 0)) else 0
        f = offset_frames + i
        if 0 <= f < nframes:
            out[f] = val
    return out


def main(cfg_path, out_dir):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    R.set_format(cfg.get("format", "shorts"))
    base = os.path.dirname(os.path.abspath(cfg_path))
    os.makedirs(out_dir, exist_ok=True)
    shots_out, frame0 = [], 0
    mix_total = sum(s["dur"] for s in cfg["shots"])
    mix = np.zeros(int(R.SR * (mix_total + 1)), np.float32)
    vox = np.zeros_like(mix)  # voices only, used to duck the music
    subs, t0 = [], 0.0

    def add(sig, at, gain=1.0):
        i = int(at * R.SR); j = min(i + len(sig), len(mix)); mix[i:j] += sig[: j - i] * gain

    for si, shot in enumerate(cfg["shots"]):
        img = Image.open(os.path.join(base, shot["image"]))
        iw, ih = img.size
        nf = int(round(shot["dur"] * FPS))
        frames = []
        patches = {p["name"]: {**p, "frames": {}} for p in shot.get("patches", [])}
        for k in range(nf):
            t = k / FPS
            cx, cy, zoom = R.keyframes(shot["camera"], t)
            dx = math.sin(t * 1.3) * 0.004 + math.sin(t * 0.7) * 0.003
            dy = math.cos(t * 1.1) * 0.003
            for s in shot.get("shake", []):
                if s[0] <= t <= s[1]:
                    kk = s[2] * (1 - (t - s[0]) / (s[1] - s[0]) * 0.5)
                    dx += math.sin(t * 90) * kk; dy += math.cos(t * 77) * kk
            cw = iw / zoom; ch = cw * R.H / R.W
            if ch > ih / zoom * 1.0001:
                ch = ih / zoom; cw = ch * R.W / R.H
            x0 = min(max((cx + dx) * iw - cw / 2, 0), iw - cw)
            y0 = min(max((cy + dy) * ih - ch / 2, 0), ih - ch)
            flash = 0.0
            for fl in shot.get("flash", []):
                if fl[0] <= t <= fl[0] + fl[1]:
                    flash = max(flash, 1 - (t - fl[0]) / fl[1])
            fi, fo = shot.get("fade_in", cfg.get("fade", 0.25)), shot.get("fade_out", cfg.get("fade", 0.25))
            fade = 1 - max(min(1, t / fi if fi else 1, (shot["dur"] - t) / fo if fo else 1), 0)
            flick = 1.0
            if "flicker" in shot and R.rng.random() > 0.85:
                flick = 1 + shot["flicker"] * (math.sin(t * 23) * 0.5 + math.sin(t * 37) * 0.5)
            glow = [1 + 0.25 * math.sin(t * g.get("speed", 6)) for g in shot.get("glow", [])]
            frames.append({"cx": (x0 + cw / 2) / iw, "cy": (y0 + ch / 2) / ih, "ch": ch / ih,
                           "flash": round(flash, 3), "fade": round(fade, 3), "flick": round(flick, 3), "glow": glow})
        for line in shot.get("lines", []):
            voice = R.load_audio(os.path.join(base, line["audio"]))
            add(voice, t0 + line["at"], line.get("gain", 1.0))
            i = int((t0 + line["at"]) * R.SR); vox[i:i + len(voice)] += np.abs(voice[: len(vox) - i])
            end = t0 + line["at"] + len(voice) / R.SR
            subs.append({"start": t0 + line["at"], "end": end, "style": "Main", "text": line.get("text", line.get("ta", ""))})
            if line.get("en"):
                subs.append({"start": t0 + line["at"], "end": end, "style": "En", "text": line["en"]})
            if line.get("patch") in patches:
                patches[line["patch"]]["frames"].update(mouth_track(voice, nf, int(round(line["at"] * FPS))))
        for fx in shot.get("sfx", []):
            add(R.sfx(fx["kind"], fx.get("dur")), t0 + fx["at"], fx.get("gain", 1.0))
        if shot.get("ambience"):
            add(R.drone(shot["dur"], **shot["ambience"]), t0)
        for sub in shot.get("subs", []):   # subtitle-only lines, e.g. song lyrics over a sung clip
            subs.append({"start": t0 + sub["at"], "end": t0 + sub["at"] + sub["dur"], "style": "Main", "text": sub.get("text", "")})
            if sub.get("en"):
                subs.append({"start": t0 + sub["at"], "end": t0 + sub["at"] + sub["dur"], "style": "En", "text": sub["en"]})
        for title in shot.get("titles", []):
            subs.append({"start": t0 + title["at"], "end": t0 + title["at"] + title["dur"], "style": title.get("style", "Title"), "text": title["text"]})
        shots_out.append({"image": os.path.basename(shot["image"]), "iw": iw, "ih": ih, "frame_start": frame0,
                          "frames": frames, "glow": shot.get("glow", []),
                          "patches": [{"name": p["name"], "file": os.path.basename(p["file"]), "x": p["x"], "y": p["y"],
                                       "w": p["w"], "h": p["h"], "invert": p.get("invert", False),
                                       "open": {str(k): v for k, v in p["frames"].items()}} for p in patches.values()]})
        frame0 += nf
        t0 += shot["dur"]

    json.dump({"fps": FPS, "res": [R.W, R.H], "total_frames": frame0, "shots": shots_out},
              open(os.path.join(out_dir, "timeline.json"), "w"))
    bed = None
    if cfg.get("music_file"):  # a track they made or own (e.g. ElevenLabs Music): looped/trimmed, faded out
        trk = R.load_audio(os.path.join(base, cfg["music_file"]))
        need = int(mix_total * R.SR)
        if len(trk):
            trk = np.tile(trk, need // len(trk) + 1)[:need]
            fo = min(len(trk), int(2.0 * R.SR)); trk[-fo:] *= np.linspace(1, 0, fo)
            fi = min(len(trk), int(0.5 * R.SR)); trk[:fi] *= np.linspace(0, 1, fi)
            bed = trk / (np.abs(trk).max() or 1) * 0.6
    elif cfg.get("music"):  # free code-made score
        import music as M
        bed = M.music_bed(mix_total, cfg["music"], R.SR)[: len(mix)]
    if bed is not None:
        hop = R.SR // 20  # duck the music while someone is talking
        env = np.array([vox[k:k + hop].mean() for k in range(0, len(vox), hop)])
        env = np.repeat((env > 0.01).astype(np.float32), hop)[: len(mix)]
        env = np.convolve(env, np.ones(hop * 4) / (hop * 4), "same")
        gain = cfg.get("music_gain", 0.5)
        mix[: len(bed)] += bed * gain * (1 - 0.55 * env[: len(bed)])
    peak = np.abs(mix).max() or 1
    pcm = (mix / peak * 0.9 * 32767).astype(np.int16)
    with wave.open(os.path.join(out_dir, "mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R.SR); w.writeframes(pcm.tobytes())
    R.write_ass(subs, os.path.join(out_dir, "subs.ass"), cfg.get("font", "Noto Sans"), cfg.get("font2", "Noto Sans"), mix_total)
    print("frames", frame0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
