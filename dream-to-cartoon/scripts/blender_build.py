"""Build a dream-story episode as a Blender scene from timeline.json (made by timeline.py).

Run inside Blender:  exec(open(path).read(), {"EP_DIR": "/path/to/episode_folder"})
EP_DIR must contain timeline.json, mix.wav and assets/ (scene images + mouth patches).
Creates a fresh scene in a NEW .blend saved as EP_DIR/episode.blend (never touches other files).

Layout: each shot is an image plane 16 units tall, placed 30 units apart on X.
An orthographic camera hops between them and is keyframed every frame.
Mouth patches sit just in front of the face and are shown/hidden per frame from the voice.
"""
import json, os, bpy

EP = globals().get("EP_DIR")
T = json.load(open(os.path.join(EP, "timeline.json")))
FPS = T["fps"]; RW, RH = T["res"]; PH = 16.0; GAP = 30.0

# ---- fresh file, keep user's current file untouched
SCN = "Dreams_" + os.path.basename(EP.rstrip("/"))
if SCN in bpy.data.scenes:
    bpy.data.scenes.remove(bpy.data.scenes[SCN])
ACTIONS_BEFORE = set(bpy.data.actions)
sc = bpy.data.scenes.new(SCN)
sc.render.fps = FPS
sc.render.resolution_x, sc.render.resolution_y = RW, RH
sc.frame_start, sc.frame_end = 0, T["total_frames"] - 1
sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.world = bpy.data.worlds.new("World"); sc.world.color = (0, 0, 0)


def img_mat(name, path, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(path); tex.interpolation = "Cubic"
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        try: m.surface_render_method = "BLENDED"
        except Exception: m.blend_method = "BLEND"
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m, em


def color_mat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.0
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "BLENDED"
    except Exception: m.blend_method = "BLEND"
    return m, mix


def glow_mat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord"); grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-0.0, -0.0, 0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], grad.inputs["Vector"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1)
    add = nt.nodes.new("ShaderNodeAddShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(grad.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(tr.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs["Surface"])
    try: m.surface_render_method = "BLENDED"
    except Exception: m.blend_method = "BLEND"
    return m, em


def plane(name, w, h, loc, mat, parent=None):
    me = bpy.data.meshes.new(SCN + "_" + name)
    me.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[i].uv = c
    me.update()
    o = bpy.data.objects.new(SCN + "_" + name, me); o.location = loc
    sc.collection.objects.link(o)
    o.data.materials.append(mat)
    if parent: o.parent = parent
    return o


# ---- camera
cam_data = bpy.data.cameras.new("Cam"); cam_data.type = "ORTHO"
cam = bpy.data.objects.new(SCN + "_Cam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, 0, 10)
# overlays in front of camera: flash (white), fade (black)
fl_m, fl_mix = color_mat("Flash", (1, 1, 1)); fd_m, fd_mix = color_mat("Fade", (0, 0, 0))
flash = plane("FlashCard", 100, 100, (0, 0, -1), fl_m, cam)
fade = plane("FadeCard", 100, 100, (0, 0, -0.9), fd_m, cam)
flash.location = (0, 0, -1); fade.location = (0, 0, -0.9)

for si, s in enumerate(T["shots"]):
    pw = PH * s["iw"] / s["ih"]; ox = si * GAP
    m, em = img_mat(f"Shot{si+1}", os.path.join(EP, "assets", s["image"]))
    bg = plane(f"Shot{si+1}", pw, PH, (ox, 0, 0), m)
    to_xy = lambda px, py: (ox + (px / s["iw"] - 0.5) * pw, (0.5 - py / s["ih"]) * PH)
    for gi, g in enumerate(s["glow"]):
        gm, gem = glow_mat(f"Glow{si+1}_{gi}", [c / 255 for c in g.get("color", [80, 255, 120])])
        gx, gy = to_xy(g["x"] * s["iw"], g["y"] * s["ih"])
        r = g.get("r", 120) / s["ih"] * PH * 2.5
        go = plane(f"Glow{si+1}_{gi}", r, r, (gx, gy, 0.02), gm)
        for k, fr in enumerate(s["frames"]):
            gem.inputs["Strength"].default_value = g.get("strength", 0.6) * 2 * fr["glow"][gi]
            gem.inputs["Strength"].keyframe_insert("default_value", frame=s["frame_start"] + k)
    for p in s["patches"]:
        pm, _ = img_mat(p["name"], os.path.join(EP, "assets", p["file"]), alpha=True)
        cx, cy = to_xy(p["x"] + p["w"] / 2, p["y"] + p["h"] / 2)
        po = plane(p["name"], p["w"] / s["iw"] * pw, p["h"] / s["ih"] * PH, (cx, cy, 0.01), pm)
        last = None
        for k in range(len(s["frames"])):
            v = p["open"].get(str(k), 0)
            show = (v == 0) if p["invert"] else (v == 1)
            if show != last:
                po.hide_render = not show; po.hide_viewport = not show
                po.keyframe_insert("hide_render", frame=s["frame_start"] + k)
                po.keyframe_insert("hide_viewport", frame=s["frame_start"] + k)
                last = show
    # per-frame camera + overlays + light flicker
    for k, fr in enumerate(s["frames"]):
        f = s["frame_start"] + k
        cam.location = (ox + (fr["cx"] - 0.5) * pw, (0.5 - fr["cy"]) * PH, 10)
        cam_data.ortho_scale = fr["ch"] * PH
        cam.keyframe_insert("location", frame=f); cam_data.keyframe_insert("ortho_scale", frame=f)
        fl_mix.inputs["Fac"].default_value = fr["flash"]; fl_mix.inputs["Fac"].keyframe_insert("default_value", frame=f)
        fd_mix.inputs["Fac"].default_value = fr["fade"]; fd_mix.inputs["Fac"].keyframe_insert("default_value", frame=f)
        em.inputs["Strength"].default_value = fr["flick"]; em.inputs["Strength"].keyframe_insert("default_value", frame=f)

# constant interpolation so cuts are hard and toggles are clean
for a in [a for a in bpy.data.actions if a not in ACTIONS_BEFORE]:
    try:
        for fc in a.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    except AttributeError:  # layered actions (Blender 4.4+)
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

# sound for previewing in Blender
sc.sequence_editor_create()
try:
    sc.sequence_editor.strips.new_sound("Mix", os.path.join(EP, "mix.wav"), 1, 0)
except AttributeError:
    sc.sequence_editor.sequences.new_sound("Mix", os.path.join(EP, "mix.wav"), 1, 0)

# render settings: video only; sound + subtitles are muxed afterwards
os.makedirs(os.path.join(EP, "render"), exist_ok=True)
sc.render.filepath = os.path.join(EP, "render", "frame_")
sc.render.image_settings.file_format = "PNG"
BLEND = os.path.join(EP, "episode.blend")
bpy.data.libraries.write(BLEND, {sc}, fake_user=True)
result = {"ok": True, "frames": T["total_frames"], "blend": BLEND, "scene": SCN}


def render_range(scene_name, start, end, out_dir):
    """Render frames start..end (inclusive) of the built scene to PNGs, without switching the UI scene."""
    s = bpy.data.scenes[scene_name]
    os.makedirs(out_dir, exist_ok=True)
    for f in range(start, end + 1):
        s.frame_set(f)
        s.render.filepath = os.path.join(out_dir, f"frame_{f:05d}.png")
        bpy.ops.render.render(write_still=True, scene=scene_name)
