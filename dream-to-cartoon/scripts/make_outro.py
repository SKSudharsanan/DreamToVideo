"""Animated profile-card outro (Instagram or YouTube style) for the end of an episode.

Usage: python3 make_outro.py channel.json out.mp4 [voice.mp3]

channel.json (answers from the creator, see SKILL.md step 0):
{
  "platform": "instagram",          // "instagram" or "youtube"
  "format": "shorts",               // "shorts" (9:16) or "long" (16:9)
  "name": "Your Name",
  "handle": "@yourhandle",
  "avatar": "assets/avatar.png",    // their profile picture (square-ish)
  "followers": 2146,                // followers (Instagram) or subscribers (YouTube)
  "posts": 195,                     // posts (Instagram) or videos (YouTube)
  "following": 300,                 // Instagram only, optional
  "bio": "One short line",          // optional
  "verified": false,
  "headline": "FOLLOW FOR MORE",    // optional; default depends on platform
  "caption": "For more dream stories",   // optional line above the card, any language
  "caption_font": "Noto Sans"       // font that covers the caption's language
}
The follower count ticks up, a tap presses Follow/Subscribe, the count goes +1, hearts float up.
"""
import json, math, os, random, subprocess, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import WATERMARK  # noqa: E402
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cfg_path, OUT = sys.argv[1], sys.argv[2]
VOICE = sys.argv[3] if len(sys.argv) > 3 else None
P = json.load(open(cfg_path, encoding="utf-8"))
base = os.path.dirname(os.path.abspath(cfg_path))
YT = P.get("platform", "instagram").lower().startswith("y")
LONG = P.get("format", "shorts").lower().startswith("l")
W, H = (1280, 720) if LONG else (720, 1280)
FPS, DUR, T_TAP = 24, 5.0, 2.6
if VOICE:  # stretch to fit the voice line
    vlen = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VOICE],
                                capture_output=True, text=True).stdout.strip() or 0)
    DUR = max(DUR, round(vlen + 0.6, 2))


def fontfile(bold):
    try:
        f = subprocess.run(["fc-match", "-f", "%{file}", "Noto Sans:" + ("bold" if bold else "regular")],
                           capture_output=True, text=True).stdout.strip()
        if f and os.path.exists(f):
            return f
    except FileNotFoundError:
        pass
    return None


FB, FR = fontfile(True), fontfile(False)
def font(s, b=True):
    f = FB if b else FR
    return ImageFont.truetype(f, s) if f else ImageFont.load_default(s)


def fmt(n):
    if YT and n >= 1000:
        return f"{n/1000:.1f}K".replace(".0K", "K") if n < 1_000_000 else f"{n/1_000_000:.1f}M"
    return f"{n:,}"


bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
top, bot = ((20, 20, 20), (90, 10, 10)) if YT else ((40, 20, 80), (190, 70, 40))
for y in range(H):
    t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))


def circle_avatar(path, S):
    im = Image.open(path).convert("RGB"); w, h = im.size; s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((S, S), Image.LANCZOS)
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).ellipse([0, 0, S - 1, S - 1], fill=255)
    im = im.convert("RGBA"); im.putalpha(m); return im


def ring(S):
    stops = [(254, 218, 117), (250, 126, 30), (214, 41, 118), (150, 47, 191), (79, 91, 213)]
    g = Image.new("RGBA", (S, S)); gp = g.load()
    for y in range(S):
        for x in range(S):
            t = 1 - min(1, max(0, ((S - y) + x) / (2 * S))); k = t * (len(stops) - 1)
            i = min(int(k), len(stops) - 2); f = k - i
            gp[x, y] = tuple(int(stops[i][j] * (1 - f) + stops[i + 1][j] * f) for j in range(3)) + (255,)
    m = Image.new("L", (S, S), 0); md = ImageDraw.Draw(m)
    md.ellipse([0, 0, S - 1, S - 1], fill=255); md.ellipse([9, 9, S - 10, S - 10], fill=0)
    g.putalpha(m); return g


def badge(s):
    b = Image.new("RGBA", (s, s), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    pts = [(s / 2 + s / 2 * (1 if i % 2 == 0 else 0.84) * math.cos(math.pi * i / 16),
            s / 2 + s / 2 * (1 if i % 2 == 0 else 0.84) * math.sin(math.pi * i / 16)) for i in range(32)]
    bd.polygon(pts, fill=(120, 120, 120) if YT else (0, 149, 246))
    bd.line([(s * .28, s * .52), (s * .44, s * .67), (s * .73, s * .36)], fill="white", width=max(2, s // 9))
    return b


def heart(s, col):
    h = Image.new("RGBA", (s, s), (0, 0, 0, 0)); hd = ImageDraw.Draw(h); r = s * .27
    hd.ellipse([s * .5 - 2 * r, s * .2, s * .5, s * .2 + 2 * r], fill=col)
    hd.ellipse([s * .5, s * .2, s * .5 + 2 * r, s * .2 + 2 * r], fill=col)
    hd.polygon([(s * .5 - 2 * r + 1, s * .2 + r + 4), (s * .5 + 2 * r - 1, s * .2 + r + 4), (s * .5, s * .92)], fill=col)
    return h


CW, CH, AV = 620, 640, 200
AVATAR = circle_avatar(os.path.join(base, P["avatar"]), AV)
RING = ring(AV + 28)
HEART = heart(200, (255, 0, 0) if YT else (237, 73, 86))
ACCENT = (204, 0, 0) if YT else (0, 149, 246)
BTN, BTN_DONE = ("Subscribe", "Subscribed") if YT else ("Follow", "Following")
STATS = ([(P.get("followers", 0), "subscribers"), (P.get("posts", 0), "videos")] if YT else
         [(P.get("posts", 0), "posts"), (P.get("followers", 0), "followers")] +
         ([(P["following"], "following")] if "following" in P else []))
FI = 0 if YT else 1  # which stat is the follower count


def card(t):
    c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
    cd.rounded_rectangle([0, 0, CW - 1, CH - 1], radius=40, fill=(255, 255, 255, 255))
    cx, ay = CW // 2, 36
    if not YT:
        r = RING.rotate(max(0, 1 - t / 0.8) * 180, resample=Image.BICUBIC)
        c.alpha_composite(r, (cx - r.width // 2, ay))
    c.alpha_composite(AVATAR, (cx - AV // 2, ay + 14))
    y = ay + AV + 44
    fn = font(38); nw = cd.textlength(P["name"], font=fn); bw = 34 if P.get("verified") else 0
    x0 = cx - (nw + bw + 8) / 2
    cd.text((x0, y), P["name"], font=fn, fill=(15, 15, 15))
    if bw:
        c.alpha_composite(badge(bw), (int(x0 + nw + 8), y + 9))
    y += 54
    cd.text((cx, y), P.get("handle", ""), font=font(26, False), fill=(115, 115, 115), anchor="ma")
    y += 52
    k = min(1, max(0, (t - 0.35) / 1.3)); k = 1 - (1 - k) ** 3
    done = t >= T_TAP + 0.15
    for i, (val, lab) in enumerate(STATS):
        sx = CW * (i + 0.5) / len(STATS)
        if i == FI:
            val = int(round(val * k)) + (1 if done else 0)
        sc = 1 + 0.25 * math.sin(math.pi * (t - T_TAP - 0.15) / 0.3) if (i == FI and 0 <= t - T_TAP - 0.15 < 0.3) else 1
        cd.text((sx, y + 18), fmt(val), font=font(int(36 * sc)), fill=ACCENT if (i == FI and done) else (15, 15, 15), anchor="mm")
        cd.text((sx, y + 58), lab, font=font(22, False), fill=(90, 90, 90), anchor="mm")
    y += 100
    if P.get("bio"):
        cd.text((cx, y), P["bio"], font=font(22, False), fill=(60, 60, 60), anchor="ma")
    y += 50
    bx0, bx1, by0, by1 = 70, CW - 70, y, y + 76
    if T_TAP <= t < T_TAP + 0.18:
        bx0 += 8; bx1 -= 8; by0 += 4; by1 -= 4
    pressed = t >= T_TAP + 0.1
    cd.rounded_rectangle([bx0, by0, bx1, by1], radius=38 if YT else 18,
                         fill=(239, 239, 239) if pressed else ((15, 15, 15) if YT else ACCENT))
    cd.text((cx, (by0 + by1) / 2), BTN_DONE if pressed else BTN, font=font(32),
            fill=(20, 20, 20) if pressed else "white", anchor="mm")
    return c, (cx, (by0 + by1) // 2)


random.seed(3)
HEARTS = [(random.choice([-1, 1]) * random.uniform(120, 250), random.uniform(0, .35), random.uniform(.6, 1.2), random.uniform(-25, 25)) for _ in range(9)]
DOT = Image.new("RGBA", (70, 70), (0, 0, 0, 0))
ImageDraw.Draw(DOT).ellipse([0, 0, 69, 69], fill=(255, 255, 255, 200), outline=(30, 30, 30, 255), width=4)
SCALE = 0.85 if LONG else 1.0
CY = (H - CH * SCALE) / 2 + (60 if LONG else 120)

tmp = tempfile.mkdtemp()
for f in range(int(DUR * FPS)):
    t = f / FPS
    fr = bg.copy().convert("RGBA")
    ci, (bx, by) = card(t)
    s = SCALE * (0.55 + 0.45 * (1 + 2.70158 * (min(1, t / 0.4) - 1) ** 3 + 1.70158 * (min(1, t / 0.4) - 1) ** 2))
    cw, ch = int(CW * s), int(CH * s)
    left, topy = W // 2 - cw // 2, int(CY + CH * SCALE / 2 - ch / 2)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([left + 6, topy + 14, left + cw + 6, topy + ch + 14], radius=40, fill=(0, 0, 0, 110))
    fr.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    fr.alpha_composite(ci.resize((cw, ch), Image.LANCZOS), (left, topy))
    bx, by = left + int(bx * s) + 110, topy + int(by * s)
    if T_TAP - 0.6 <= t < T_TAP + 0.35:
        if t < T_TAP:
            q = 1 - (1 - (t - (T_TAP - 0.6)) / 0.6) ** 2
            fr.alpha_composite(DOT, (int(bx + (1 - q) * 160 - 35), int(by + (1 - q) * 220 - 35)))
        else:
            q = (t - T_TAP) / 0.35; rs = int(70 + 90 * q)
            rip = Image.new("RGBA", (rs, rs), (0, 0, 0, 0))
            ImageDraw.Draw(rip).ellipse([0, 0, rs - 1, rs - 1], outline=(255, 255, 255, int(255 * (1 - q))), width=6)
            fr.alpha_composite(rip, (bx - rs // 2, by - rs // 2))
            fr.alpha_composite(DOT.resize((60, 60)), (bx - 30, by - 30))
    for hx, dl, sp, rot in HEARTS:
        ht = t - T_TAP - 0.1 - dl
        if 0 <= ht < 1.2:
            hs = int(40 + 30 * min(1, ht * 4))
            hi = HEART.resize((hs, hs), Image.LANCZOS).rotate(rot, expand=True)
            a = 1 - max(0, (ht - 0.7) / 0.5)
            hi.putalpha(hi.getchannel("A").point(lambda v: int(v * a)))
            fr.alpha_composite(hi, (int(W / 2 + hx), int(by - 60 - ht * 380 * sp)))
    fr.convert("RGB").save(f"{tmp}/f_{f:04d}.png")

# headline + caption as ASS so any script (Tamil, Hindi, ...) is shaped correctly
head = P.get("headline", "SUBSCRIBE FOR MORE" if YT else "FOLLOW FOR MORE")
cap = P.get("caption", "")
cf = P.get("caption_font", "Noto Sans")
hy = int(CY * 0.35); cy2 = int(CY * 0.72)
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Head,Noto Sans,{48 if LONG else 58},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,2,0,1,4,2,5,20,20,0,1
Style: WM,Noto Sans,{18 if LONG else 20},&H60FFFFFF,&H00FFFFFF,&H90000000,&HA0000000,1,0,0,0,100,100,0,0,1,1.5,0,1,24,24,{int(40*H/1280)},1
Style: Cap,{cf},{30 if LONG else 38},&H0000E5FF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,3,1,5,20,20,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:00:{DUR:05.2f},Head,,0,0,0,,{{\\pos({W//2},{hy})\\fad(200,300)\\fscx60\\fscy60\\t(0,250,\\fscx100\\fscy100)}}{head}
"""
ass += f"Dialogue: 1,0:00:00.00,0:00:{DUR:05.2f},WM,,0,0,0,,{WATERMARK}\n"
if cap:
    ass += f"Dialogue: 0,0:00:00.20,0:00:{DUR:05.2f},Cap,,0,0,0,,{{\\pos({W//2},{cy2})\\fad(250,300)}}{cap}\n"
open(f"{tmp}/o.ass", "w", encoding="utf-8").write(ass)
cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{tmp}/f_%04d.png"]
if VOICE:
    cmd += ["-i", VOICE, "-af", "apad", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2"]
else:
    cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:a", "aac"]
cmd += ["-vf", f"ass={tmp}/o.ass", "-t", str(DUR), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", OUT]
subprocess.run(cmd, check=True)
shutil.rmtree(tmp)
print("wrote", OUT)
