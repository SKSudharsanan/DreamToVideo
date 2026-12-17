"""Extract a small 'mouth open' patch: diff a base image against an edited copy where
only the mouth changed, keep the biggest changed blob, feather it, save RGBA patch + box.

Usage: python3 mouth_patch.py base.png edited.png out_patch.png [hint_x hint_y]
Prints JSON {"x":..,"y":..,"w":..,"h":..} in base-image pixels (top-left).
hint_x/hint_y (0..1) pick the blob nearest that point when several regions changed.
"""
import json, sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

base = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.int16)
ed_img = Image.open(sys.argv[2]).convert("RGB")
if ed_img.size != (base.shape[1], base.shape[0]):
    ed_img = ed_img.resize((base.shape[1], base.shape[0]), Image.LANCZOS)
ed = np.asarray(ed_img).astype(np.int16)
diff = np.abs(base - ed).sum(2)
mask = diff > 60
mask = ndimage.binary_opening(mask, iterations=1)
mask = ndimage.binary_dilation(mask, iterations=6)
lab, n = ndimage.label(mask)
if n == 0:
    sys.exit("no change found")
sizes = ndimage.sum(mask, lab, range(1, n + 1))
if len(sys.argv) > 5:
    hx, hy = float(sys.argv[4]) * base.shape[1], float(sys.argv[5]) * base.shape[0]
    cents = ndimage.center_of_mass(mask, lab, range(1, n + 1))
    score = [s / (1 + ((c[1] - hx) ** 2 + (c[0] - hy) ** 2) ** 0.5 / 20) for s, c in zip(sizes, cents)]
    keep = int(np.argmax(score)) + 1
else:
    keep = int(np.argmax(sizes)) + 1
m = lab == keep
ys, xs = np.where(m)
pad = 12
y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, base.shape[0])
x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, base.shape[1])
alpha = Image.fromarray((m[y0:y1, x0:x1] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
patch = Image.fromarray(ed[y0:y1, x0:x1].astype(np.uint8)).convert("RGBA")
patch.putalpha(alpha)
patch.save(sys.argv[3])
print(json.dumps({"x": int(x0), "y": int(y0), "w": int(x1 - x0), "h": int(y1 - y0), "area_frac": float(m.mean())}))
