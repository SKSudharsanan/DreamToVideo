"""Draw an 'open mouth' patch with code (no AI), to lay over a closed mouth in a cartoon image.

Usage: python3 mouth_draw.py image.png out.png cx cy width [angle_deg] [open_ratio]
  cx, cy   centre of the closed lip line in image pixels
  width    lip line length in pixels
  angle    tilt of the lip line in degrees (positive = right side higher)
  open     mouth height as a fraction of width (default 0.45)
Prints a JSON box {x, y, w, h} to use as the patch position in episode.json.
"""
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4  # supersample


def draw(img_path, out_path, cx, cy, w, angle=0.0, open_ratio=0.45):
    img = Image.open(img_path).convert("RGB")
    h = w * open_ratio
    pad = int(w * 0.35)
    bw, bh = int(w + 2 * pad), int(h + 2 * pad)
    x0, y0 = int(cx - bw / 2), int(cy - bh / 2 + h * 0.18)
    # skin tone sampled just below the mouth so the lower lip blends
    arr = np.asarray(img).astype(float)
    sy = int(min(cy + h * 0.9, img.height - 1)); sx0, sx1 = int(cx - w * 0.3), int(cx + w * 0.3)
    skin = tuple(int(v) for v in np.median(arr[sy - 2:sy + 3, sx0:sx1].reshape(-1, 3), axis=0))
    line = (40, 18, 12)
    W, H = bw * S, bh * S
    can = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(can)
    mx, my = W / 2, H / 2 - h * 0.18 * S
    mw, mh = w * S / 2, h * S / 2
    # mouth cavity: a flattened "D" shape, flatter on top (upper lip) and rounder below
    pts = []
    for k in range(41):
        a = np.pi * k / 40
        pts.append((mx - mw * np.cos(a), my + mh * 0.25 - mh * 0.35 * np.sin(a)))   # top edge, slight arch
    for k in range(41):
        a = np.pi * k / 40
        pts.append((mx + mw * 0.92 * np.cos(a), my + mh * 0.25 + mh * 1.0 * np.sin(a)))  # bottom bowl
    d.polygon(pts, fill=(70, 22, 22, 255))
    # tongue
    d.ellipse([mx - mw * 0.55, my + mh * 0.55, mx + mw * 0.55, my + mh * 1.35], fill=(196, 92, 92, 255))
    # upper teeth strip
    d.rectangle([mx - mw * 0.62, my - mh * 0.02, mx + mw * 0.62, my + mh * 0.32], fill=(250, 246, 236, 255))
    # re-clip teeth/tongue to the cavity
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon(pts, fill=255)
    inner = Image.new("RGBA", (W, H), (0, 0, 0, 0)); inner.paste(can, (0, 0), mask)
    can = inner; d = ImageDraw.Draw(can)
    # lower lip: skin coloured lip band under the cavity
    d.line(pts[41:], fill=line + (255,), width=int(2.2 * S))
    d.line(pts[:41], fill=line + (255,), width=int(2.6 * S))
    can = can.rotate(angle, resample=Image.BICUBIC, center=(mx, my))
    can = can.resize((bw, bh), Image.LANCZOS)
    a = np.asarray(can).copy()
    a[..., 3] = np.asarray(Image.fromarray(a[..., 3]).filter(ImageFilter.GaussianBlur(0.6)))
    Image.fromarray(a).save(out_path)
    box = {"x": x0, "y": y0, "w": bw, "h": bh, "skin": skin}
    print(json.dumps(box))
    return box


if __name__ == "__main__":
    a = sys.argv
    draw(a[1], a[2], float(a[3]), float(a[4]), float(a[5]),
         float(a[6]) if len(a) > 6 else 0.0, float(a[7]) if len(a) > 7 else 0.45)
