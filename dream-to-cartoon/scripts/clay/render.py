#!/usr/bin/env python3
"""Clay renderer: poses the puppets 12 times a second, like real stop motion, and films them in Blender's Cycles.

  python3 render.py PROJECT stills 0.5,3,6.2 check.jpg      contact sheet, use it to check shots
  python3 render.py PROJECT video out.mp4 [from to]         full video, or only a part in seconds

Needs `pip install bpy numpy` (Blender as a Python module), or an installed Blender:
  blender -b --factory-startup --python-exit-code 1 --python render.py -- PROJECT stills 0.5,3 check.jpg

PROJECT holds script.json, shots.py, timing.json (voxel/timing.py), lips.json (voxel/lips.py) and
build/mix.wav (voxel/mix.py). A stopped render carries on where it was when you run it again.
"""
import hashlib, importlib.util, json, math, os, re, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CREDIT = "made with dream-to-cartoon · @sudharsanan_kirubanandhan"  # required by the LICENSE: keep it visible
POSES = 12
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
if len(args) < 3 or args[1] not in ("stills", "video"):
    sys.exit(__doc__)
proj, mode = os.path.abspath(args[0]), args[1]


def read(name, hint=""):
    try:
        return json.load(open(os.path.join(proj, name), encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"{name} is missing{hint}")


script, timing, lips = read("script.json"), read("timing.json", ", run voxel/timing.py first"), read("lips.json", ", run voxel/lips.py first")
style = script.get("style", "clay")
if not re.fullmatch(r"[\w-]+", style): sys.exit("Bad style name in script.json")
look_file = next((f for d in (proj, os.path.join(HERE, "../..")) if os.path.exists(f := os.path.join(d, "styles", style, "look.json"))), None)
if not look_file: sys.exit(f"No style named {style}")
LOOK = {**json.load(open(look_file, encoding="utf-8")), **script.get("look", {})}
if LOOK.get("engine") != "clay": sys.exit(f"The style {style} is not a clay style.")
font = os.path.join(proj, script.get("font", ""))
if not os.path.isfile(font): sys.exit("The font in script.json is missing")
WIDE = script.get("format") == "wide"
OUT = (1920, 1080) if WIDE else (1080, 1920)
DRAFT = mode == "stills"
END = timing["duration"]

import bpy
from mathutils import Vector
import clay as C

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
C.PRINTS, C.CREASES = float(LOOK.get("prints", 1)), float(LOOK.get("creases", 0))
now = {"t": 0.0, "pose": 0}

# ---------------------------------------------------------------- the camera and Cycles
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples, cy.use_adaptive_sampling, cy.use_denoising = (8 if DRAFT else int(LOOK["samples"])), False, True
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 4, 3, 2
cy.sample_clamp_indirect, cy.caustics_reflective, cy.caustics_refractive = 4, False, False
cy.denoising_prefilter = "FAST"
scene.render.use_persistent_data = True
short = 432 if DRAFT else int(LOOK["size"])
scene.render.resolution_x, scene.render.resolution_y = [round(v * short / 1080 / 2) * 2 for v in OUT]
scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 96
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = LOOK.get("contrast", "AgX - Medium High Contrast")
prefs = bpy.context.preferences.addons.get("cycles")
if prefs:  # a graphics card makes this many times faster
    for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
        try:
            prefs.preferences.compute_device_type = kind
            prefs.preferences.get_devices()
            cards = [d for d in prefs.preferences.devices if d.type == kind]
        except TypeError:
            continue
        if cards:
            for d in prefs.preferences.devices: d.use = d.type == kind
            cy.device = "GPU"
            break
print("drawing with", cy.device)
lens = bpy.data.cameras.new("camera")
eye = bpy.data.objects.new("camera", lens)
scene.collection.objects.link(eye)
scene.camera, lens.sensor_fit, lens.dof.use_dof = eye, "VERTICAL", True


# ---------------------------------------------------------------- what shots.py can use
def key(w): return re.sub(r"[^\w.%]+", "", w.casefold()).strip(".")


def at(q, shift=0.0):
    """at('line'), at('line:word'), at('line:word#2'), at('line:end')"""
    lid, _, w = q.partition(":")
    line = timing["lines"].get(lid)
    if not line: raise ValueError(f'There is no line "{lid}" in script.json')
    if not w: return line["at"] + shift
    if w == "end": return line["end"] + shift
    n, _, nth = w.partition("#")
    hit = [x[1] for x in line["words"] if key(x[0]).startswith(key(n))]
    if len(hit) < int(nth or 1): raise ValueError(f'The word "{w}" is not in line "{lid}"')
    return hit[int(nth or 1) - 1] + shift


def speaking(who, t):
    for l in script["lines"]:
        k = timing["lines"][l["id"]]
        if l.get("who") == who and k["at"] <= t < k["end"] + .1:
            i = int((t - k["at"]) * 24 + .5)
            return lips[l["id"]][i] if i < len(lips[l["id"]]) else "M"
    return "M"


class Set:
    """One place. Everything made through it is only seen in shots that call use()."""
    def __init__(s, sky="#101826", glow=.3):
        s.coll = bpy.data.collections.new("set")
        scene.collection.children.link(s.coll)
        s.lights, s.people = [], []
        s.world = bpy.data.worlds.new("sky")
        s.world.use_nodes = True
        bg = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs[0].default_value, bg.inputs[1].default_value = C.rgb(sky), glow
        sets.append(s)
    def person(s, name, **looks):
        p = C.Puppet(s.coll, name, looks, now, speaking)
        s.people.append(p)
        return p
    def piece(s, material, solid=None, cell=.015):
        """A lump of clay (or any material). Without a solid, sculpt it in the shots."""
        p = C.Piece(s.coll, C.clay(material) if isinstance(material, str) else material)
        return p.sculpt(solid, cell) if solid else p
    def card(s, material, at_, size, rot=(math.pi / 2, 0, 0)):
        """A flat sheet, standing up unless you turn it."""
        me = bpy.data.meshes.new("card")
        w, h = size[0] / 2, size[1] / 2
        me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
        p = C.Piece(s.coll, material)
        p._set(me, True)
        return p.at(at_, rot)
    def light(s, colour, power, pos, to=(0, 0, .7), size=1.0):
        """A lamp with a soft edge. Bigger size, softer shadow."""
        d = bpy.data.lights.new("lamp", "AREA")
        d.shape, d.size, d.color, d.energy = "DISK", size, C.rgb(colour)[:3], power
        o = bpy.data.objects.new("lamp", d)
        o.location = pos
        o.rotation_euler = (Vector(to) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        s.coll.objects.link(o)
        lamp = {"o": o, "power": power, "k": 1.0}
        s.lights.append(lamp)
        return lamp
    def use(s): now["set"] = s


def cam(frm, to, fov=33, focus=None, blur=1.0, shake=.0):
    """From, to, vertical angle in degrees, the point that is sharp, how blurred the rest is."""
    j = lambda i: (C.rnd(now["pose"], i, 77) - .5) * 2 * (shake + .0012)
    eye.location = Vector(frm) + Vector((j(1), 0, j(2)))
    d = Vector(to) + Vector((j(3), 0, j(4))) - eye.location
    eye.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    lens.angle_y = math.radians(fov)
    ahead = eye.rotation_euler.to_matrix() @ Vector((0, 0, -1))
    lens.dof.focus_distance = max(.1, (Vector(focus or to) - eye.location).dot(ahead))
    lens.dof.aperture_fstop = 1.1 / max(.02, blur) * lens.lens / 50
    now["cam"] = True


sets, titles = [], []
def title(text, start=0.0, end=2.5):
    """Words at the top of the picture. The second line gets the accent colour."""
    titles.append((start, end, text))


api = type("Clay", (), {**{k: staticmethod(v) if callable(v) and not isinstance(v, type) else v for k, v in vars(C).items() if k[0] != "_"},
                        "Set": Set, "at": staticmethod(at), "cam": staticmethod(cam), "title": staticmethod(title), "WIDE": WIDE, "END": END, "script": script})
spec = importlib.util.spec_from_file_location("shots", os.path.join(proj, "shots.py"))
module = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(module)
shots = module.build(api)
if any(b[0] <= a[0] for a, b in zip(shots, shots[1:])): sys.exit("shots.py: a shot starts before the one in front of it")


def film(pose, path):
    t = pose / POSES
    i = max([k for k, s in enumerate(shots) if s[0] <= t + 1e-4] or [0])
    a, b = shots[i][0], shots[i + 1][0] if i + 1 < len(shots) else END
    now.update(t=t, pose=pose, set=None, cam=False)
    for s in sets:
        for p in s.people: p.show(False)
    shots[i][1](t, C.clamp((t - a) / (b - a)))
    here = now["set"]
    if not here or not now["cam"]: sys.exit(f"shots.py: shot {i + 1} has to call use() on its set, and cam()")
    for s in sets: s.coll.hide_render = s is not here
    scene.world = here.world
    for n, l in enumerate(here.lights):  # lamps are never quite steady between two photos
        l["o"].data.energy = l["power"] * l["k"] * (1 + (C.rnd(pose, n, 5) - .5) * .05 * LOOK["flicker"])
    for sockets, seed in C.BOIL:         # the clay is touched again before every few photos
        touch = (pose + int(seed)) // 3
        for q in range(3): sockets[q].default_value = seed + (C.rnd(touch, q) - .5) * .05 * LOOK["boil"]
    scene.view_settings.exposure = math.log2(LOOK["light"])
    scene.render.filepath = path
    # Blender prints a line for every picture; keep the log readable
    sys.stdout.flush()
    keep, null = os.dup(1), os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(keep, 1); os.close(keep); os.close(null)


# ---------------------------------------------------------------- words on the picture (libass shapes every script)
def family(path):
    d = open(path, "rb").read()
    n = struct.unpack(">H", d[4:6])[0]
    at_ = next(struct.unpack(">I", d[12 + i * 16 + 8:12 + i * 16 + 12])[0] for i in range(n) if d[12 + i * 16:16 + i * 16] == b"name")
    count, text = struct.unpack(">HH", d[at_ + 2:at_ + 6])
    names = {}
    for i in range(count):
        pid, _, _, nid, size, off = struct.unpack(">6H", d[at_ + 6 + i * 12:at_ + 18 + i * 12])
        raw = d[at_ + text + off:at_ + text + off + size]
        names.setdefault(nid, raw.decode("utf-16-be" if pid != 1 else "latin-1"))
    return names[1]


def words(path, start=0.0):
    W, H = OUT
    ass = lambda c: "&H00{4}{5}{2}{3}{0}{1}".format(*c.lstrip("#"))
    clock = lambda t: "{}:{:02d}:{:05.2f}".format(int(t // 3600), int(t // 60 % 60), t % 60)
    safe = lambda s: s.replace("\\", "").replace("{", "(").replace("}", ")")
    fam, small, big, base = family(font), 26 if WIDE else 28, 80 if WIDE else 80, 50 if WIDE else 58
    st = lambda n, size, col, al, mv, bold=1, edge=4: f"Style: {n},{fam},{size},{col},{col},&H00140E0A,&H80000000,{-bold},0,0,0,100,100,0,0,1,{edge},0,{al},{int(W * .06)},{int(W * .06)},{mv},1"
    L = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "[V4+ Styles]",
         "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
         st("Cap", base, ass(LOOK["ink"]), 2, 70 if WIDE else 300), st("Title", big, ass(LOOK["ink"]), 8, 90 if WIDE else 220, 1, 6), f"Style: Small,{fam},{small},&H28FFFFFF,&H28FFFFFF,&H60140E0A,&H0,0,0,0,0,100,100,0,0,1,2,0,7,28,28,24,1",
         "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    def add(a, b, style_, text):
        a, b = max(0, a - start), b - start
        if b > a: L.append(f"Dialogue: 0,{clock(a)},{clock(b)},{style_},,0,0,0,,{text}")
    add(0, END + 1, "Small", CREDIT)
    if script.get("handle"): add(0, END + 1, "Small", "{\\an3}" + safe(script["handle"]))
    for a, b, text in titles:
        rows = safe(text).split("\n")
        add(a, b, "Title", "\\N".join([rows[0]] + [f"{{\\c{ass(LOOK['accent'])}}}{r}" for r in rows[1:]]))
    for a, b, text, sub in timing["captions"]:
        who = next((l.get("who") for l in script["lines"] if timing["lines"][l["id"]]["at"] - .001 <= a < timing["lines"][l["id"]]["end"]), None)
        col = script.get("cast", {}).get(who, {}).get("color", LOOK["ink"])
        add(a, b, "Cap", f"{{\\c{ass(col)}}}{safe(text)}" + (f"\\N{{\\fs{int(base * .72)}\\b0\\c{ass(LOOK['sub'])}}}{safe(sub)}" if sub else ""))
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")


def ffmpeg(*a, cwd=None):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], cwd=cwd, capture_output=True, text=True)
    if r.returncode: sys.exit("ffmpeg failed: " + r.stderr.strip()[-800:])


build = os.path.join(proj, "build")
os.makedirs(os.path.join(build, "font"), exist_ok=True)
with open(font, "rb") as f, open(os.path.join(build, "font", "font.ttf"), "wb") as g: g.write(f.read())
overlay = "ass=words.ass:fontsdir=font"

if DRAFT:
    times = [float(x) for x in args[2].split(",")]
    out = os.path.abspath(args[3] if len(args) > 3 else "check.jpg")
    for i, t in enumerate(times):
        t0 = time.time()
        film(int(t * POSES + 1e-6), os.path.join(build, f"still{i:03d}.jpg"))
        words(os.path.join(build, "words.ass"), t)
        ffmpeg("-i", f"still{i:03d}.jpg", "-vf", f"scale={OUT[0]}:{OUT[1]},{overlay},scale={640 if WIDE else 432}:-2", "-frames:v", 1, f"sheet{i:03d}.jpg", cwd=build)
        print(f"{t} s: {time.time() - t0:.1f} s to draw", flush=True)
    cols = min(3 if WIDE else 5, len(times))
    ffmpeg("-start_number", 0, "-i", "sheet%03d.jpg", "-frames:v", 1, "-q:v", 3, "-vf", f"trim=end_frame={len(times)},tile={cols}x{math.ceil(len(times) / cols)}", out, cwd=build)
    print("wrote", out)
else:
    sound = os.path.join(build, "mix.wav")
    if not os.path.exists(sound): sys.exit("build/mix.wav is missing, run voxel/mix.py first")
    out = os.path.abspath(args[2])
    a = float(args[3]) if len(args) > 3 else 0.0
    b = min(END, float(args[4])) if len(args) > 4 else END
    first, last = round(a * POSES), math.ceil(b * POSES)
    # frames belong to exactly this script and this code: any change starts a new folder
    h = hashlib.sha256()
    for f in (os.path.join(HERE, "clay.py"), os.path.abspath(__file__), os.path.join(proj, "shots.py"), os.path.join(proj, "timing.json"), os.path.join(proj, "lips.json")): h.update(open(f, "rb").read())
    h.update(json.dumps([LOOK, WIDE], sort_keys=True).encode())
    frames = os.path.join(build, "frames-" + h.hexdigest()[:10])
    os.makedirs(frames, exist_ok=True)
    todo = [p for p in range(first, last) if not os.path.exists(os.path.join(frames, f"{p:05d}.jpg"))]
    # two renders can share the work: PART=0/2 and PART=1/2 on two machines or two graphics cards
    part, parts = map(int, os.environ.get("PART", "0/1").split("/"))
    mine, t0 = todo[part::parts], time.time()
    for n, p in enumerate(mine, 1):
        half = os.path.join(frames, f"part{p:05d}.jpg")
        film(p, half)
        os.replace(half, os.path.join(frames, f"{p:05d}.jpg"))
        if n % 12 == 0 or n == len(mine):
            s = (time.time() - t0) / n
            print(f"{n}/{len(mine)} photos, {s:.1f} s each, {s * (len(mine) - n) / 60:.0f} min left", flush=True)
    missing = [p for p in range(first, last) if not os.path.exists(os.path.join(frames, f"{p:05d}.jpg"))]
    if missing:
        print(f"{len(missing)} photos belong to the other parts; run again when they are done")
        sys.exit(0)
    words(os.path.join(build, "words.ass"), a)
    fade = f",fade=t=out:st={b - a - .4:.2f}:d=0.4" if b >= END - .01 else ""
    ffmpeg("-framerate", POSES, "-start_number", first, "-i", os.path.join(frames, "%05d.jpg"), "-ss", a, "-i", sound, "-map", "0:v", "-map", "1:a",
           "-vf", f"fps=24,scale={OUT[0]}:{OUT[1]}:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,{overlay}{fade}",
           "-c:v", "libx264", "-preset", "medium", "-crf", 18, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
           "-af", "loudnorm=I=-14:TP=-1.2:LRA=9,aresample=44100", "-c:a", "aac", "-b:a", "192k", "-t", f"{b - a:.3f}", "-movflags", "+faststart", out, cwd=build)
    print("wrote", out)
