"""Render a FINAL episode without Blender: same result as the Blender path (mouth flaps, camera,
flashes, fades, glows, flicker, music, subtitles, watermark), done with Python + ffmpeg only.

Usage: python3 render_full.py episode.json [out.mp4]
Writes timeline.json, mix.wav and subs.ass next to episode.json (in ./build), then the MP4.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402
import timeline as TL  # noqa: E402


def main(cfg_path, out=None):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(cfg_path))
    build = os.path.join(base, "build")
    TL.main(cfg_path, build)                      # bakes timeline.json + mix.wav + subs.ass
    T = json.load(open(os.path.join(build, "timeline.json")))
    W, H = T["res"]; fps = T["fps"]
    out = out or os.path.join(base, cfg.get("output", "episode.mp4"))
    raw = os.path.join(build, "video.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", raw], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = (1 - 0.35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2)[..., None].astype(np.float32)
    for si, s in enumerate(T["shots"]):
        img = Image.open(os.path.join(base, "assets", s["image"])).convert("RGBA")
        iw, ih = s["iw"], s["ih"]
        patches = [(p, Image.open(os.path.join(base, "assets", p["file"])).convert("RGBA")) for p in s["patches"]]
        cache = {}
        for k, fr in enumerate(s["frames"]):
            # which mouth patches are visible this frame
            state = tuple((p["open"].get(str(k), 0) == 0) if p["invert"] else (p["open"].get(str(k), 0) == 1) for p, _ in patches)
            if state not in cache:
                im = img.copy()
                for (p, pim), on in zip(patches, state):
                    if on:
                        im.alpha_composite(pim.resize((p["w"], p["h"])), (p["x"], p["y"]))
                cache[state] = im.convert("RGB")
            ch = fr["ch"] * ih; cw = ch * W / H
            x0 = fr["cx"] * iw - cw / 2; y0 = fr["cy"] * ih - ch / 2
            f = np.asarray(cache[state].crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BICUBIC)).astype(np.float32)
            for gi, g in enumerate(s["glow"]):
                gx = (g["x"] * iw - x0) / cw * W; gy = (g["y"] * ih - y0) / ch * H
                r = g.get("r", 120) * fr["glow"][gi]
                m = np.exp(-((xx - gx) ** 2 + (yy - gy) ** 2) / (2 * r * r))[..., None]
                f += m * np.array(g.get("color", [80, 255, 120]), np.float32) * g.get("strength", 0.6)
            f *= fr["flick"]
            if fr["flash"]:
                f = f * (1 - fr["flash"]) + 255 * fr["flash"]
            f *= vig * (1 - fr["fade"])
            enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        print(f"shot {si + 1}/{len(T['shots'])} done", flush=True)
    enc.stdin.close(); enc.wait()
    ass = os.path.join(build, "subs.ass")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", os.path.join(build, "mix.wav"), "-vf", f"ass={ass}",
                    "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-af", "loudnorm=I=-14:TP=-1.5", "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
