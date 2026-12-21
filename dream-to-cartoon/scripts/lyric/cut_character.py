#!/usr/bin/env python3
"""Cut a head out of a character sheet and wipe its eyes, brows and mouth, so the rig can draw living ones.

Usage: python3 cut_character.py hero.json OUT.png [--upscale]
All coordinates are pixels in the character sheet. hero.json:
{ "image": "assets/sheet.png",
  "head":  [[x,y],...],          outline to keep, following the outer edge of the jaw line, loose around the hair
  "joint": [x,y],                bottom of the chin, in the middle
  "eyes":  [[x,y],[x,y]],        centres, the one on the left of the picture first
  "brows": [[x,y],[x,y]],
  "mouth": [x,y,half_width],
  "ears":  [[x,y],[x,y]],        lower edge of each ear (for earphones)
  "erase": [[[x,y],...], ...]    one polygon around each eye with its brow, and one around the mouth
}
Prints the "cast" entry for song.json. --upscale uses Real-ESRGAN (pip install ncnn), sharper for small sheets.
"""
import json, os, sys, urllib.request, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as N

URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip"
HEAD_W = 400  # rig units


def upscale4(im):
    import ncnn
    d = os.path.expanduser("~/.cache/dream-to-cartoon"); m = os.path.join(d, "models/realesrgan-x4plus-anime")
    if not os.path.exists(m + ".bin"):
        os.makedirs(d, exist_ok=True); z = os.path.join(d, "m.zip"); urllib.request.urlretrieve(URL, z)
        with zipfile.ZipFile(z) as f: f.extractall(d, [q for q in f.namelist() if "x4plus-anime" in q])
        os.remove(z)
    net = ncnn.Net(); net.load_param(m + ".param"); net.load_model(m + ".bin")
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; T, P = 192, 12
    b = np.pad(a, ((P, P + T), (P, P + T), (0, 0)), "edge"); out = np.zeros((h * 4, w * 4, 3), np.uint8)
    for y in range(0, h, T):
        for x in range(0, w, T):
            tile = b[y:y + T + 2 * P, x:x + T + 2 * P].transpose(2, 0, 1).copy(order="C")  # keep alive: ncnn does not copy it
            ex = net.create_extractor(); ex.input("data", ncnn.Mat(tile)); _, o = ex.extract("output")
            o = np.array(o).transpose(1, 2, 0)[P * 4:-P * 4, P * 4:-P * 4]; hh, ww = min(T, h - y) * 4, min(T, w - x) * 4
            out[y * 4:y * 4 + hh, x * 4:x * 4 + ww] = (np.clip(o[:hh, :ww], 0, 1) * 255 + .5).astype(np.uint8)
    return Image.fromarray(out)


def mask(size, p):
    m = Image.new("L", size); ImageDraw.Draw(m).polygon([tuple(q) for q in p], fill=255); return np.asarray(m) > 0


def wipe(a, m):
    """Fill the masked area smoothly from the skin around it, ignoring dark lines and hair."""
    ys, xs = np.where(N.binary_dilation(m, iterations=3)); p = 6
    sl = (slice(max(ys.min() - p, 0), ys.max() + p), slice(max(xs.min() - p, 0), xs.max() + p))
    s = a[sl].astype(np.float32); real = N.binary_dilation(m, iterations=3)[sl]; keep = s.copy()
    lum = s.max(2); skin = np.median(lum[~real]); hole = real | N.binary_dilation((lum < skin * .62) & ~real, iterations=4)
    if hole.all(): hole = real
    i = N.distance_transform_edt(hole, return_distances=False, return_indices=True); s = s[i[0], i[1]]
    for _ in range(600):
        g = (np.roll(s, 1, 0) + np.roll(s, -1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 1)) / 4; s[hole] = g[hole]
    keep[real] = s[real]; a[sl] = keep.clip(0, 255).astype(np.uint8)


def main(cfg, out, up):
    c = json.load(open(cfg)); im = Image.open(c["image"]).convert("RGB"); H = np.array(c["head"], float); pad = 12
    x0, y0 = np.maximum(H.min(0) - pad, 0).astype(int); x1, y1 = np.minimum(H.max(0) + pad, im.size).astype(int)
    im = im.crop((x0, y0, x1, y1)); k = 4 if up else 1
    if up: im = upscale4(im)
    T = lambda p: [(float(q[0] - x0) * k, float(q[1] - y0) * k) for q in p]
    a = np.asarray(im).copy()
    # background: connected to the border of the crop and close to its colour
    b = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]]).astype(int); bgc = np.median(b, 0)
    l, _ = N.label(np.abs(a.astype(int) - bgc).max(2) < 38); edge = set(np.r_[l[0], l[-1], l[:, 0], l[:, -1]]) - {0}
    fg = ~np.isin(l, list(edge)) & mask(im.size, T(c["head"])); l, n = N.label(fg); fg = l == 1 + np.argmax(N.sum(fg, l, range(1, n + 1)))
    for p in c["erase"]: wipe(a, mask(im.size, T(p)))
    al = Image.fromarray((N.binary_erosion(fg, iterations=max(1, k // 2)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.4 * k ** .8))
    r = Image.fromarray(a).convert("RGBA"); r.putalpha(al); xs = np.where(fg.any(0))[0]; z = HEAD_W / (xs.max() - xs.min())
    r = r.resize((round(r.width * z), round(r.height * z)), Image.LANCZOS); r.save(out)
    P = lambda q: [round((q[0] - x0) * k * z), round((q[1] - y0) * k * z)]
    print(json.dumps({"head": "<name in song.json images>", "joint": P(c["joint"]), "eyes": [P(q) for q in c["eyes"]], "brows": [P(q) for q in c["brows"]],
                      "mouth": P(c["mouth"]) + [round(c["mouth"][2] * k * z)], "ears": [P(q) for q in c["ears"]]}))


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if q != "--upscale"]
    if len(a) != 2: sys.exit(__doc__)
    main(a[0], a[1], "--upscale" in sys.argv)
