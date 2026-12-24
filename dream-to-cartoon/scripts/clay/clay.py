"""Clay for Blender: sculpt soft shapes from simple solids, give them fingerprints, and pose puppets.

Units are metres in a puppet world where a grown-up is about 1.4 tall. x is right, y is away from
the camera, z is up, the floor is z 0. Puppets face -y, towards the camera.
Every solid is a pair (distance function, bounds); blending two of them melts the clay together.
"""
import math
import bpy
from mathutils import Matrix, Vector
try:
    import numpy as np
    import openvdb as vdb
except ImportError:
    bpy.utils.expose_bundled_modules()
    import numpy as np
    import openvdb as vdb

TAU = math.tau
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
mix = lambda a, b, k: a + (b - a) * k


def ease(a, b, t):
    """0 before a, 1 after b, soft in between."""
    k = clamp((t - a) / (b - a)) if b != a else float(t >= a)
    return k * k * (3 - 2 * k)


def pop(a, b, t, over=.25):
    """Like ease, but swings past the end once and settles. Good for clay that springs."""
    k = clamp((t - a) / (b - a))
    return 1 - (1 - k) ** 3 * math.cos(k * 7) * (1 + over) + over * (1 - k) ** 3 * (1 - k * 4) if 0 < k < 1 else k


def rnd(*seed):
    """A fixed random number from 0 to 1 for this seed."""
    n = 0
    for s in seed:
        n = (n * 1000003 ^ hash(round(s, 5) if isinstance(s, float) else s if isinstance(s, int) else sum(map(ord, str(s))))) & 0xFFFFFFFF
    n = (n ^ n >> 15) * 2246822519 & 0xFFFFFFFF
    n = (n ^ n >> 13) * 3266489917 & 0xFFFFFFFF
    return (n ^ n >> 16) / 4294967296


# ---------------------------------------------------------------- solids
def _v(p): return np.asarray(p, "f4")
def _norm(x, y, z): return np.sqrt(x * x + y * y + z * z)


def _local(P, c, rot):
    X, Y, Z = P[0] - c[0], P[1] - c[1], P[2] - c[2]
    if not rot:
        return X, Y, Z
    m = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
    return tuple(X * m[0][i] + Y * m[1][i] + Z * m[2][i] for i in range(3))


def egg(c, r, rot=None):
    """A ball or egg. r is one radius or three."""
    r = _v([r] * 3 if np.isscalar(r) else r)
    c = _v(c)
    def d(P):
        x, y, z = _local(P, c, rot)
        n = _norm(x / r[0], y / r[1], z / r[2])
        g = _norm(x / r[0] ** 2, y / r[1] ** 2, z / r[2] ** 2) + 1e-6
        return np.where(n < .3, (n - 1) * r.min(), n * (n - 1) / g)
    e = np.full(3, r.max()) if rot else r
    return d, (c - e, c + e)


def roll(a, b, ra, rb=None):
    """A rolled sausage of clay from a to b, with a radius at each end."""
    a, b, rb = _v(a), _v(b), ra if rb is None else rb
    ab = b - a
    L = float(ab @ ab) + 1e-9
    def d(P):
        x, y, z = P[0] - a[0], P[1] - a[1], P[2] - a[2]
        h = np.clip((x * ab[0] + y * ab[1] + z * ab[2]) / L, 0, 1)
        return _norm(x - ab[0] * h, y - ab[1] * h, z - ab[2] * h) - (ra + (rb - ra) * h)
    m = max(ra, rb)
    return d, (np.minimum(a, b) - m, np.maximum(a, b) + m)


def brick(c, size, soft=.03, rot=None):
    """A block with soft edges. size is the full width, depth and height."""
    c, h = _v(c), _v(size) / 2 - soft
    def d(P):
        x, y, z = (np.abs(q) - k for q, k in zip(_local(P, c, rot), h))
        return _norm(np.maximum(x, 0), np.maximum(y, 0), np.maximum(z, 0)) + np.minimum(np.maximum(x, np.maximum(y, z)), 0) - soft
    e = np.full(3, float(np.linalg.norm(h)) + soft) if rot else h + soft
    return d, (c - e, c + e)


def ring(c, R, r, rot=None):
    """A ring lying flat (its hole looks up) until you turn it."""
    c = _v(c)
    def d(P):
        x, y, z = _local(P, c, rot)
        return np.hypot(np.hypot(x, y) - R, z) - r
    return d, (c - R - r, c + R + r)


def disc(c, r, h, soft=.02, rot=None):
    """A coin, plate or drum, standing on its flat side."""
    c = _v(c)
    def d(P):
        x, y, z = _local(P, c, rot)
        a, b = np.hypot(x, y) - r + soft, np.abs(z) - h / 2 + soft
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - soft
    e = np.full(3, math.hypot(r, h / 2)) if rot else _v([r, r, h / 2])
    return d, (c - e, c + e)


def blend(*parts, k=.05):
    """Press parts together. k is how far the join is smoothed; 0 leaves a hard crease."""
    parts = [p for p in parts if p]
    def d(P):
        out = parts[0][0](P)
        for f, _ in parts[1:]:
            b = f(P)
            if k <= 0:
                out = np.minimum(out, b)
            else:
                h = np.maximum(k - np.abs(out - b), 0) / k
                out = np.minimum(out, b) - h * h * k / 4
        return out
    return d, (np.min([p[1][0] for p in parts], 0) - k / 4, np.max([p[1][1] for p in parts], 0) + k / 4)


def heap(parts, k=.006):
    """Many small parts laid on each other with a crease between them. Quick, because each part is only worked out near itself."""
    def d(P):
        if P[0].ndim != 3: return blend(*parts, k=k)[0](P)
        out = np.full(np.broadcast_shapes(*(p.shape for p in P)), .06, "f4")
        for f, (lo, hi) in parts:
            cut = []
            for i in range(3):
                line = P[i].ravel()
                cut.append(slice(int(np.searchsorted(line, lo[i] - .025)), int(np.searchsorted(line, hi[i] + .025))))
            if any(c.start >= c.stop for c in cut): continue
            b = f((P[0][cut[0]], P[1][:, cut[1]], P[2][:, :, cut[2]]))
            here = out[tuple(cut)]
            h = np.maximum(k - np.abs(here - b), 0) / max(k, 1e-6)
            out[tuple(cut)] = np.minimum(here, b) - h * h * k / 4
        return out
    return d, (np.min([p[1][0] for p in parts], 0) - k / 4, np.max([p[1][1] for p in parts], 0) + k / 4)


def lock(points, r0, r1, lines=7, deep=.0024, twist=9.0):
    """A thick strand of clay hair through these points, with grooves drawn along it."""
    p = [Vector(q) for q in points]
    n, seg, run = len(p) - 1, [], 0.0
    for i in range(n):
        a, b = p[i], p[i + 1]
        t = (b - a).normalized()
        u = t.cross(Vector((.31, .9, .3))).normalized()
        w = t.cross(u)
        ra, rb = (mix(r0, r1, abs(2 * j / n - .7) / 1.3 if 2 * j / n > .7 else 0) for j in (i, i + 1))
        seg.append((_v(a), _v(b), _v(u), _v(w), ra, rb, run)); run += (b - a).length
    def one(a, b, u, w, ra, rb, at):
        ab = b - a; L2 = float(ab @ ab) + 1e-9
        def d(P):
            x, y, z = P[0] - a[0], P[1] - a[1], P[2] - a[2]
            h = np.clip((x * ab[0] + y * ab[1] + z * ab[2]) / L2, 0, 1)
            x, y, z = x - ab[0] * h, y - ab[1] * h, z - ab[2] * h
            ang = np.arctan2(x * u[0] + y * u[1] + z * u[2], x * w[0] + y * w[1] + z * w[2])
            return _norm(x, y, z) - (ra + (rb - ra) * h) - deep * np.sin(ang * lines + (at + h * L2 ** .5) * twist)
        m = max(ra, rb) + deep
        return d, (np.minimum(a, b) - m, np.maximum(a, b) + m)
    return heap([one(*q) for q in seg], .004)


def carve(a, b, k=.02):
    """Cut b out of a."""
    def d(P):
        x, y = a[0](P), -b[0](P)
        h = np.maximum(k - np.abs(x - y), 0) / k
        return np.maximum(x, y) + h * h * k / 4
    return d, a[1]


def morph(a, b, amount):
    """Turn solid a into solid b. 0 is a, 1 is b."""
    if amount <= 0: return a
    if amount >= 1: return b
    return (lambda P: a[0](P) * (1 - amount) + b[0](P) * amount), (np.minimum(a[1][0], b[1][0]), np.maximum(a[1][1], b[1][1]))


def skin_patch(body, shape, thick, box):
    """A flat piece stuck on a body: shape(x, z) is negative inside. Follows the body's surface."""
    def d(P):
        return np.maximum(np.maximum(np.abs(body[0](P)) - thick, shape(P[0], P[2])), P[1])
    return d, (_v(box[0]), _v(box[1]))


def lumpy(s, size=.006, freq=9, seed=0.0):
    """Uneven, hand-made surface."""
    def d(P):
        x, y, z = P
        return s[0](P) + size * (np.sin(x * freq * 1.3 + seed + np.sin(y * freq)) * np.sin(z * freq + seed * 1.7 + np.sin(x * freq * .8)) + .5 * np.sin(y * freq * 2.1 + z * freq * 1.6 + seed * 2.3))
    return d, (s[1][0] - size * 1.5, s[1][1] + size * 1.5)


def surface(s, origin, direction, far=1.5):
    """Where a line from inside the solid comes out."""
    o, v = Vector(origin), Vector(direction).normalized()
    at = lambda h: float(s[0](tuple(np.array([q], "f4") for q in o + v * h))[0])
    a, b = 0.0, far
    for i in range(1, 41):
        if at(far * i / 40) > 0:
            a, b = far * (i - 1) / 40, far * i / 40
            break
    for _ in range(9):
        m = (a + b) / 2
        a, b = (m, b) if at(m) < 0 else (a, m)
    return o + v * a


_meshes = {}


def mesh(solid, cell=.012, key=None):
    """Sculpt a solid into a mesh. key: reuse the mesh when the same key comes again."""
    if key is not None and key in _meshes:
        return _meshes[key]
    lo, hi = solid[1][0] - cell * 3, solid[1][1] + cell * 3
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    if n.prod() > 3e7:
        raise ValueError(f"Too fine: {n} cells. Use a larger cell for this piece")
    ax = [(lo[i] + np.arange(n[i]) * cell).astype("f4") for i in range(3)]
    d = np.broadcast_to(solid[0]((ax[0][:, None, None], ax[1][None, :, None], ax[2][None, None, :])), tuple(n))
    g = vdb.FloatGrid(3.0)
    g.copyFromArray(np.clip(d / cell, -3, 3).astype("f4"))
    p, q = g.convertToQuads(0.0)
    me = bpy.data.meshes.new("clay")
    if len(q):
        me.vertices.add(len(p)); me.loops.add(len(q) * 4); me.polygons.add(len(q))
        me.vertices.foreach_set("co", (p * cell + lo).astype("f4").ravel())
        me.loops.foreach_set("vertex_index", q[:, ::-1].astype("i4").ravel())
        me.polygons.foreach_set("loop_start", np.arange(0, len(q) * 4, 4, dtype="i4"))
        me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
        me.update(calc_edges=True)
    if key is not None:
        _meshes[key] = me
    return me


# ---------------------------------------------------------------- materials
def rgb(h):
    h = h.lstrip("#")
    return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)


def tint(a, b, k):
    """A colour between two others, in ten steps (each step is one more lump of clay to keep)."""
    k = round(clamp(k) * 10) / 10
    return "#" + "".join(f"{round(mix(int(a[i:i + 2], 16), int(b[i:i + 2], 16), k)):02x}" for i in (1, 3, 5))


class _Nodes:
    def __init__(s, mat):
        mat.use_nodes = True
        s.t = mat.node_tree
        s.t.nodes.clear()
    def __call__(s, kind, *inputs, out=0, **props):
        n = s.t.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            if k[0] != "_": setattr(n, k, v)
        named = props.get("_in", {}) if "_in" in props else {}
        for i, v in list(enumerate(inputs)) + list(named.items()):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[out] if out is not None else n
    def math(s, op, *a): return s("Math", *a, operation=op)
    def vec(s, op, *a, out=0): return s("VectorMath", *a, operation=op, out=out)


def _finish(N, full, colour):
    """Light that has already bounced sees a plain version of the material: same look, half the time."""
    plain = N("BsdfDiffuse", _in={"Color": colour})
    seen = N("LightPath", out="Is Camera Ray")
    N("OutputMaterial", N("MixShader", seen, plain, full), out=None)


PRINTS, CREASES = 1.0, 0.0   # how strong the fingerprints and the wrinkles are (look.json)
_mats, BOIL = {}, []   # BOIL: (socket, speed) that move a little on every new pose


def clay(colour, prints=1.0, rough=.52, lumps=1.0, shine=.35, deep=0):
    """Plasticine: uneven colour, small dents and fingerprints that change as the puppet is handled."""
    key = ("clay", colour, prints, rough, lumps, shine, deep)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new("clay"); N = _Nodes(m)
    boil = N("CombineXYZ", 0.0, 0.0, 0.0, out=None)
    co = N.vec("ADD", N("TexCoord", out="Object"), boil.outputs[0])
    BOIL.append((boil.inputs, rnd(colour) * 9))
    big = N("TexNoise", _in={"Vector": co, "Scale": 5.0, "Detail": 1.0})
    fine = N("TexNoise", _in={"Vector": co, "Scale": 52.0, "Detail": 1.0, "Roughness": .6})
    # fingerprints: each cell of a voronoi pattern is one touch, with rings around its middle
    cell = N("TexVoronoi", _in={"Vector": co, "Scale": 4.6, "Randomness": 1.0}, out=None)
    off = N.vec("SUBTRACT", co, cell.outputs["Position"])
    wob = N.vec("SCALE", N("TexNoise", _in={"Vector": co, "Scale": 13.0, "Detail": 0.0}, out="Color"))
    wob.node.inputs["Scale"].default_value = .035
    dist = N.vec("LENGTH", N.vec("MULTIPLY", N.vec("ADD", off, wob), (1.0, 1.0, .62)), out="Value")
    ridges = N.math("SINE", N.math("MULTIPLY", dist, TAU / .0085))
    edge = N("MapRange", dist, .062, .03, 0.0, 1.0, interpolation_type="SMOOTHSTEP")
    some = N.math("GREATER_THAN", N("SeparateColor", cell.outputs["Color"]), .3)
    mask = N.math("MULTIPLY", edge, some)
    h = N.math("ADD", N.math("MULTIPLY", big, .034 * lumps), N.math("MULTIPLY", fine, .0052 * lumps))
    h = N.math("ADD", h, N.math("MULTIPLY", N.math("MULTIPLY", ridges, mask), .0021 * prints * PRINTS))
    h = N.math("ADD", h, N.math("MULTIPLY", mask, -.007 * prints * PRINTS))
    if CREASES:              # thin wrinkles, as in clay that has been pressed and smoothed many times
        for scale, stretch in ((15.0, (1, 1, 2.6)), (24.0, (2.4, 1, 1))):
            v = N("TexNoise", _in={"Vector": N.vec("MULTIPLY", co, stretch), "Scale": scale, "Detail": 2.0, "Distortion": .9})
            line = N("MapRange", N.math("ABSOLUTE", N.math("SUBTRACT", v, .5)), 0.0, .035, 1.0, 0.0, interpolation_type="SMOOTHSTEP")
            h = N.math("ADD", h, N.math("MULTIPLY", line, -.0021 * CREASES * lumps))
    bump = N("Bump", _in={"Height": h, "Strength": .8, "Distance": 1.0})
    c = rgb(colour)
    shade = N("MixRGB", N("MapRange", big, .3, .7, 0.0, 1.0), tuple(x * .8 for x in c[:3]) + (1,), tuple(min(1, x * 1.12 + .004) for x in c[:3]) + (1,))
    if deep:                 # darker between strands, lighter on top of them
        point = N("NewGeometry", out="Pointiness")
        shade = N("MixRGB", N("MapRange", point, .44, .56, 0.0, 1.0), tuple(x * (1 - deep) for x in c[:3]) + (1,), tuple(min(1, x * (1 + deep)) for x in c[:3]) + (1,))
    r = N.math("ADD", N.math("MULTIPLY", fine, .22), rough - .11)
    b = N("BsdfPrincipled", _in={"Base Color": shade, "Roughness": r, "Normal": bump, "Specular IOR Level": shine, "Sheen Weight": .12, "Sheen Roughness": .5})
    _finish(N, b, c)
    _mats[key] = m
    return m


def gloss(colour, rough=.12):
    """Varnished or glass: eyes, wet things."""
    key = ("gloss", colour, rough)
    if key not in _mats:
        m = _mats[key] = bpy.data.materials.new("gloss"); N = _Nodes(m)
        N("OutputMaterial", N("BsdfPrincipled", _in={"Base Color": rgb(colour), "Roughness": rough, "Specular IOR Level": .6}), out=None)
    return _mats[key]


def paper(colour, colour2=None, low=0.0, high=3.0):
    """Painted card for skies and walls. With two colours it fades from low to high."""
    key = ("paper", colour, colour2, low, high)
    if key not in _mats:
        m = _mats[key] = bpy.data.materials.new("paper"); N = _Nodes(m)
        pos = N("NewGeometry", out="Position")
        n = N("TexNoise", _in={"Vector": pos, "Scale": 2.2, "Detail": 3.0})
        z = N.math("ADD", N("SeparateXYZ", pos, out=2), N.math("MULTIPLY", n, .5))
        col = N("MixRGB", N("MapRange", z, low, high, 0.0, 1.0), rgb(colour), rgb(colour2 or colour))
        col = N("MixRGB", N("MapRange", n, .3, .7, 0.0, .12), col, (.02, .02, .03, 1))
        _finish(N, N("BsdfDiffuse", _in={"Color": col}), rgb(colour))
    return _mats[key]


def glow(colour, power=5.0):
    """Something that gives light: a window, a bulb, a star."""
    key = ("glow", colour, power)
    if key not in _mats:
        m = _mats[key] = bpy.data.materials.new("glow"); N = _Nodes(m)
        N("OutputMaterial", N("Emission", rgb(colour), power), out=None)
    return _mats[key]


# ---------------------------------------------------------------- things in the scene
class Piece:
    """One lump of one colour. Change its shape with sculpt(), its place with at()."""
    def __init__(s, coll, mat, parent=None):
        s.o = bpy.data.objects.new("piece", bpy.data.meshes.new("empty"))
        s.mat, s.cached = mat, True
        coll.objects.link(s.o)
        s.o.parent = parent
    def _set(s, me, keep):
        old = s.o.data
        if not me.materials: me.materials.append(s.mat)
        elif me.materials[0] != s.mat: me.materials[0] = s.mat
        s.o.data = me
        if not s.cached and old.users == 0: bpy.data.meshes.remove(old)
        s.cached = keep
    def sculpt(s, solid, cell=.012, key=None):
        if s.mat is None: raise ValueError("This piece has no material")
        s._set(mesh(solid, cell, None if key is None else (key, s.mat.name)), key is not None)
        s.o.hide_render = False
        return s
    def at(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=1):
        s.o.location, s.o.rotation_euler = loc, rot
        s.o.scale = (scale,) * 3 if np.isscalar(scale) else scale
        return s
    def show(s, on=True):
        s.o.hide_render = not on
        return s


def bend(a, b, l1, l2, out):
    """Elbow or knee between a and b; out is the side it bends to."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = clamp(d.length, abs(l1 - l2) + .01, (l1 + l2) * .995)
    d = d.normalized() if d.length > 1e-6 else Vector((0, 0, -1))
    b = a + d * L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    s = Vector(out) - d * Vector(out).dot(d)
    s = s.normalized() if s.length > 1e-4 else Vector((0, 1, 0))
    return a + d * x + s * math.sqrt(max(0, l1 * l1 - x * x)), b


def hand(palm, aim, side, r=.05, curl=.25, spread=.5, fat=False):
    """A clay hand: palm, three fingers and a thumb. aim: where the fingers point. side: -1 or 1.
    curl: 0 is a flat hand, 1 a fist; three numbers curl each finger by itself."""
    each = [curl] * 3 if np.isscalar(curl) else list(curl)
    if fat: each = [each[0], each[1], each[2], each[2]]
    at_, fr, l1, l2 = ((-1.2, -.42, .4, 1.15), .37, .72, .45) if fat else ((-1, 0, 1), .4, .95, .7)
    p, f = Vector(palm), Vector(aim).normalized()
    ref = Vector((0, -1, 0)) if abs(f.y) < .8 else Vector((0, 0, 1))
    w = f.cross(ref).normalized()                # across the palm
    n = w.cross(f).normalized()                  # the way the fingers close
    out = [egg(p, r)]
    for i, curl in zip(at_, each):
        q = p + w * i * r * .62 + f * r * (.6 if fat else .5)
        d1 = (f + w * i * spread * .45 + n * curl * .6).normalized()
        d2 = (f * (1 - curl * 1.5) + w * i * spread * .3 + n * curl * 2).normalized()
        k = q + d1 * r * l1
        out += [roll(q, k, r * fr, r * (fr - .02)), roll(k, k + d2 * r * l2, r * (fr - .02), r * (fr - .07))]
    th = p - w * side * r * .7
    out.append(roll(th, th + (f * .7 - w * side + n * each[0]).normalized() * r * 1.15, r * .42, r * .36))
    return blend(*out, k=r * (.2 if fat else .32))


# mouth shapes: half width, half height, curve (+ smiles), teeth, tongue
MOUTHS = {"M": (.066, .0, .5, 0, 0), "smile": (.1, .0, 2.6, 0, 0), "sad": (.075, .0, -2.6, 0, 0), "A": (.075, .058, .8, 1, 1), "E": (.09, .034, 1.2, 1, 1),
          "I": (.1, .024, 1.4, 1, 0), "O": (.05, .054, 0, 0, 1), "U": (.034, .034, 0, 0, 0), "S": (.08, .02, .8, 1, 0), "gasp": (.055, .075, -.6, 0, 1), "fake": (.135, .036, 2.3, 2, 0), "wail": (.085, .06, -2.2, 1, 1), "grin": (.115, .05, 2.4, 1, 1),
          "grit": (.095, .03, -.8, 2, 0)}
FEEL = {"calm": {}, "happy": dict(m="smile", brow=.35, open=.95), "joy": dict(m="grin", brow=.7), "sad": dict(m="sad", brow=.35, tilt=.8, open=.75), "angry": dict(m="grit", brow=-.45, tilt=-.9, open=.78),
        "shocked": dict(m="gasp", brow=1.1, open=1.15), "worried": dict(m="sad", brow=.6, tilt=.8), "proud": dict(m="smile", brow=.4, open=.7), "fake": dict(m="fake", brow=.7, open=1.1), "cry": dict(m="wail", brow=.5, tilt=1, open=.45), "tired": dict(brow=-.1, tilt=.4, open=.5), "strain": dict(m="grit", brow=-.3, tilt=.7, open=.4)}


class Puppet:
    """A clay person. play() poses the whole body; hands, gaze and squeezing are its options."""
    LOOKS = dict(skin="#d98e62", shirt="#3f7fb5", pants="#4b4a5e", shoe="#5b3524", hair="short", hairColor="#2b1b14", tall=1.0, wide=1.0, nose=1.0, noseColor=None, iris="#2a1a12",
                 brow=None, sleeve=1.0, beard=None, beardColor=None, glasses=None, skirt=None, buttons=None, tie=None, head=1.0, mark="#ffc53a",
                 eye=1.0, brows=1.0, lips=None, cheeks=None, ribbon="#e2574c", chubby=0, mouth=1.0,
                 ears=1.0, lashes=False, bindi=None, flower=None, dress=None, collar=False, socks=None, sandals=False, limb=1.0)

    def __init__(s, coll, name, looks, now, speaking):
        bad = set(looks) - set(s.LOOKS)
        if bad: raise ValueError(f"Unknown looks for {name}: {', '.join(bad)}. Use: {', '.join(s.LOOKS)}")
        s.name, s.now, s.speaking, s.k = name, now, speaking, {**s.LOOKS, **looks}
        k = s.k
        s.seed = rnd(name) * 20
        s.root, s.neck = bpy.data.objects.new(name, None), bpy.data.objects.new(name + " head", None)
        for o in (s.root, s.neck): coll.objects.link(o)
        s.neck.parent = s.root
        s.body = {n: Piece(coll, None, s.root) for n in ("shirt", "pants", "shoes", "hands", "extra", "skirt", "mark", "petal", "pollen", "leaf", "knob", "socks")}
        s.face = {n: Piece(coll, None, s.neck) for n in ("head", "nose", "hair", "beard", "brows", "lids", "white", "iris", "lip", "gap", "teeth", "tongue", "glasses", "tears", "cheeks", "spark", "lash", "ribbon", "petal", "pollen", "bindi")}
        s._dress(k)
        s.show(False)

    def _dress(s, k):
        """Give every piece the clay for these looks."""
        skin = clay(k["skin"])
        lip = "#" + "".join(f"{int(int(k['skin'][i:i + 2], 16) * f):02x}" for i, f in ((1, .78), (3, .55), (5, .55)))
        for part, m in {"shirt": clay(k["shirt"]), "pants": clay(k["pants"]), "shoes": clay(k["shoe"], .6), "hands": skin, "extra": clay(k["tie"] or k["buttons"] or "#f0e6d0", .3), "skirt": clay(k["dress"] or k["skirt"] or k["pants"]), "petal": clay(k["flower"] or "#f7efe0", .2), "pollen": clay("#f2b01e", .2), "leaf": clay("#4f9a3f", .2), "knob": clay("#7a4a30", .2), "socks": clay(k["socks"] or "#f3eadb", .4), "mark": clay(k["mark"], 0, .45, .4)}.items():
            s.body[part].mat = m
        for part, m in {"head": skin, "nose": clay(k["noseColor"] or k["skin"], .5), "hair": clay(k["hairColor"], .1, .5, .5, .4, .75 if k["hair"] in ("waves", "pigtails") else 0), "beard": clay(k["beardColor"] or k["hairColor"], .1, .5, .5, .4, .6 if k["beard"] == "trim" else 0), "brows": clay(k["brow"] or k["hairColor"], .1), "lids": skin,
                        "white": gloss("#f4efe4", .22), "iris": gloss(k["iris"], .1), "lip": clay(k["lips"] or lip, .1), "gap": clay("#3a0d10", 0, .6), "teeth": clay("#f3ecd9", 0, .35), "tongue": clay("#c9525a", 0, .4), "glasses": gloss(k["glasses"] or "#222222", .3), "tears": gloss("#8fd0f5", .05),
                        "cheeks": clay(k["cheeks"] or k["skin"], 0, .6), "spark": glow("#ffffff", 1.1), "lash": clay(k["hairColor"], 0), "ribbon": clay(k["ribbon"], .4), "petal": clay(k["flower"] or "#f7efe0", .2), "pollen": clay("#f2b01e", .2), "bindi": clay(k["bindi"] or "#2a1512", 0)}.items():
            s.face[part].mat = m

    def show(s, on=True):
        for p in [*s.body.values(), *s.face.values()]: p.show(on)

    # ---- pressing the puppet into a mould
    @staticmethod
    def _mould(solid, mould, c, r):
        for shape, amount in (mould.items() if mould else ()):
            if amount <= 0: continue
            v = float(np.prod(r)) ** (1 / 3)
            to = {"block": lambda: brick(c, (v * 1.78,) * 3, .035), "ball": lambda: egg(c, v * 1.04), "cone": lambda: blend(roll((c[0], c[1], c[2] - v * .75), (c[0], c[1], c[2] + v * 1.25), v * 1.05, v * .16), k=.01),
                  "coin": lambda: disc(c, v * 1.5, v * .85, .05), "pole": lambda: roll((c[0], c[1], c[2] - v * 1.0), (c[0], c[1], c[2] + v * 1.0), v * .62)}
            if shape not in to: raise ValueError(f"No mould named {shape}. Use: {', '.join(to)}")
            solid = morph(solid, to[shape](), clamp(amount))
        return solid

    def play(s, at=(0, 0, 0), turn=0, look=(0, 0), eyes=None, feel="calm", mouth=None, blink=None, roll_=0, lean=(0, 0), hands=(None, None), curl=(.25, .25), aim=(None, None),
             walk=None, sit=0, squash=1, mould=None, bodyMould=None, dents=(), hop=0, change=None, tears=0, mark=0, kneel=0):
        """at, turn: place and direction. look, eyes: [side, up]. hands: a place for each hand, from the feet (0 is on the left).
        squash: under 1 presses flat, over 1 pulls long. mould: {'block': 0 to 1}. dents: solids pressed into the head.
        change: other looks for this photo, such as {'hairColor': tint('#2b1b14', '#cccccc', .4)}. feel and mouth: one name, or two for the two
        halves of the face. tears: 0 to 1, how far they have run down. mark: 0 to 1, a small thumbprint on the chest.
        kneel: 0 to 1, down on both knees."""
        if change and set(change) - set(s.LOOKS): raise ValueError(f"Unknown looks: {set(change) - set(s.LOOKS)}")
        k, now, seed = {**s.k, **(change or {})}, s.now, s.seed
        s.looks = k
        s._dress(k)
        t, pose = now["t"], now["pose"]
        s.show(True)
        jig = lambda i, a=.004: (rnd(seed, pose, i) - .5) * 2 * a
        T, W = k["tall"], k["wide"]
        wide = 1 / math.sqrt(max(.05, squash))
        s.root.location = (at[0], at[1], at[2] + hop)
        s.root.rotation_euler, s.root.scale = (0, 0, turn + jig(1)), (wide, wide, squash)

        # ---- body
        leg, trunk, arm = .36 * T, .34 * T, .215 * T
        hipz = mix(mix(leg + .06, .16, sit), leg * .5 + .09, kneel)
        bob = abs(math.sin(walk * TAU)) * .025 if walk is not None else math.sin(t * 2 + seed) * .003
        hip = Vector((0, 0, hipz + bob))
        chest = hip + Vector((lean[0] * trunk, -lean[1] * trunk, trunk * (1 - .12 * (abs(lean[0]) + abs(lean[1])))))
        w = .135 * W
        torso = blend(egg(hip + Vector((0, 0, .05)), (w * 1.12, w * .95, .12 * T)), roll(hip + Vector((0, 0, .08)), chest, w * 1.03, w * .82), k=.08)
        torso = s._mould(torso, bodyMould, tuple((hip + chest) / 2 + Vector((0, 0, .03))), (w * 1.1, w * 1.1, trunk * .62))
        sleeves, fists = [torso], []
        for i, side in enumerate((-1, 1)):
            sh = chest + Vector((side * w * .92, 0, -.035))
            goal = hands[i] if hands[i] is not None else (side * (w + .1 * T), -.04, hip.z + .0)
            if walk is not None and hands[i] is None:
                goal = (side * (w + .07), side * math.sin(walk * TAU) * .16, hip.z + .05)
            g = Vector(goal) + Vector((jig(3 + i), jig(5 + i), jig(7 + i)))
            el, wr = bend(sh, g, arm, arm, (side * .8, .7, -.35))
            r = .05 * (W + 1) / 2 * k["limb"]
            cuff = el.lerp(wr, k["sleeve"] * 1.6 - .8) if k["sleeve"] > .5 else sh.lerp(el, k["sleeve"] * 2)
            if k["sleeve"] > .5: sleeves += [roll(sh, el, r * 1.12, r), roll(el, cuff, r, r * 1.12)]
            else: sleeves += [roll(sh, cuff, r * 1.12, r * (1.15 if not k["dress"] else 1.5))]
            if k["dress"]: sleeves += [egg(sh.lerp(cuff, .55), r * 1.72), roll(cuff - (el - sh).normalized() * .012, cuff + (el - sh).normalized() * .008, r * 1.55)]
            if k["collar"] and k["sleeve"] < 1:                  # a rolled-up cuff
                way = ((wr - el) if k["sleeve"] > .5 else (el - sh)).normalized()
                sleeves += [roll(cuff - way * .018, cuff + way * .012, r * 1.36)]
            f = Vector(aim[i]) if aim[i] is not None else (wr - el)
            fists += [hand(wr + f.normalized() * .035, f, side, .052 * (1 + (k["limb"] - 1) * .5), curl[i], spread=.42 if k["limb"] > 1 else .5, fat=k["limb"] > 1)]
            fists += [roll(el if k["sleeve"] > .5 else sh.lerp(el, .3), wr, r * (.72 if k["limb"] <= 1 else .84))] + ([roll(el, wr, r * (.72 if k["limb"] <= 1 else .84))] if k["sleeve"] <= .5 else [])
        neck = chest + Vector((0, -.012, .05))
        if k["collar"]:
            hem = roll(hip + Vector((0, 0, .07)), hip + Vector((0, 0, -.055)), w * 1.08, w * 1.2)
            sleeves += [carve(hem, brick((hip.x, hip.y, hip.z - .055 - .3), (2, 2, .6), .01)), ring(neck, .068, .02),
                        *[blend(*[roll(neck + Vector((sd * .012, -.085, -.012)), neck + Vector((sd * (.03 + .032 * j), -.098 + .012 * j, -.052 + .012 * j)), .012) for j in range(3)], k=.02) for sd in (-1, 1)]]
        s.body["shirt"].sculpt(lumpy(blend(*sleeves, k=.03 if k["collar"] else .045), .004, 11, seed + pose * .05), .0125)
        ankles, feet, legs = [], [], [egg(hip + Vector((0, 0, -.005)), (w * 1.08, w * .96, .075))]
        for i, side in enumerate((-1, 1)):
            ph = (walk + i * .5) * TAU if walk is not None else 0
            y = -math.cos(ph) * .13 if walk is not None else -.32 * T * sit
            up = max(0, math.sin(ph)) * .08 if walk is not None else 0
            fo = Vector((side * w * .62, y, .055 + up))
            hj = hip + Vector((side * w * .55, 0, -.02))
            kn, an = bend(hj, fo, leg * .53, leg * .53, (0, -1, .3))
            if kneel > 0:
                kn = kn.lerp(Vector((side * w * .7, -.42 * leg, .07)), kneel)
                fo = fo.lerp(Vector((side * w * .6, .34 * leg + .06, .06)), kneel)
                an = Vector(fo)
            legs += [roll(hj, kn, .066 * W * k["limb"], .06 * k["limb"]), roll(kn, an, .06 * k["limb"], .056 * k["limb"])]
            foot = blend(egg(fo + Vector((side * .012, -.05, -.012)), (.068, .105, .052)), egg(fo + Vector((0, .02, .0)), .058), k=.05)
            if k["sandals"]:
                toes = [egg(fo + Vector((side * .012 + (j - 1.5) * .031, -.135 + abs(j - 1.2) * .006, -.026)), (.018, .026, .02)) for j in range(4)]
                bare = blend(egg(fo + Vector((side * .012, -.045, -.018)), (.062, .1, .04)), egg(fo + Vector((0, .02, .0)), .05), *toes, k=.012)
                fists.append(bare)
                band = lambda y0, wide, f=bare: (lambda P: np.maximum(f[0](P) - .013, np.abs(P[1] - y0) - wide), (f[1][0] - .02, f[1][1] + .02))
                feet += [egg(fo + Vector((side * .012, -.05, -.05)), (.08, .132, .024)), band(fo.y - .07, .024), band(fo.y + .02, .02)]
            else:
                feet.append(foot)
                if k["socks"]: feet.append(ring(fo + Vector((0, -.03, .034)), .05, .013, (.5, 0, 0)))
            ankles.append((kn, an))
        s.body["pants"].sculpt(lumpy(blend(*legs, k=.035), .003, 12, seed + pose * .05), .0125)
        s.body["hands"].sculpt(blend(*fists, roll(chest, chest + Vector((0, -.01, .12)), .055), k=.01), .0095)
        if k["socks"]: s.body["socks"].sculpt(lumpy(blend(*[roll(an, an.lerp(kn, .42), .064, .066) for kn, an in ankles], k=0), .003, 30, seed), .01)
        else: s.body["socks"].show(False)
        flat = lambda q: (lambda P: np.maximum(q[0](P), -P[2]), q[1])
        s.body["shoes"].sculpt(flat(blend(*feet, k=0)), .011)
        for n in ("petal", "pollen", "leaf", "knob"): s.body[n].show(False)
        if k["dress"]:
            c = hip + Vector((0, 0, .07))
            low = hip.z - .2 * T
            def worn(P):
                x, y, z = np.abs(P[0] - chest.x * .6), P[1], P[2]
                bib = np.minimum(z - (chest.z - .135), np.maximum(np.maximum(x - w * .62, z - (chest.z - .035)), y))
                strap = np.maximum(np.abs(x - w * .56) - .023, chest.z - .16 - z)
                return np.maximum(torso[0](P) - .015, np.minimum(bib, strap))
            shell = (worn, (torso[1][0] - .03, torso[1][1] + .03))
            skirt = carve(roll(c, Vector((hip.x, hip.y, low)), w * 1.12, w * 1.75), brick((hip.x, hip.y, low - .3), (2, 2, .6), .01), .03)
            dress = lumpy(blend(shell, skirt, k=.03), .004, 20, seed)
            z0 = hip.z + .0
            pocket = lambda P: np.maximum(np.maximum(np.abs(dress[0](P)) - .014, P[1]), np.hypot(np.maximum(np.abs(P[0] - hip.x) - .046, 0), np.maximum(np.abs(P[2] - z0) - .038, 0)) - .026)
            s.body["skirt"].sculpt(blend(dress, (pocket, (_v((hip.x - .09, -.6, z0 - .08)), _v((hip.x + .09, 0, z0 + .08)))), k=.004), .0095)
            f = surface(dress, (hip.x, hip.y, z0 + .02), (0, -1, 0)) + Vector((0, -.016, 0))
            s.body["petal"].sculpt(blend(*[egg(f + Vector((math.sin(a) * .026, 0, math.cos(a) * .026)), (.0165, .01, .0165)) for a in (0, 1.257, 2.513, 3.77, 5.027)], k=0), .0045)
            s.body["pollen"].sculpt(egg(f + Vector((0, -.006, 0)), .0145), .0045)
            s.body["leaf"].sculpt(blend(roll(f + Vector((0, 0, -.03)), f + Vector((0, -.002, -.062)), .006), *[egg(f + Vector((sd * .021, -.002, -.05)), (.021, .008, .011), (0, sd * .6, 0)) for sd in (-1, 1)], k=.002), .004)
            s.body["knob"].sculpt(blend(*[disc(surface(torso, (chest.x * .6 + sd * w * .56, 0, chest.z - .062), (0, -1, 0)) + Vector((0, -.022, 0)), .026, .018, .007, (math.pi / 2, 0, 0)) for sd in (-1, 1)], k=0), .005)
        elif k["skirt"]:
            c = hip + Vector((0, 0, .05))
            s.body["skirt"].sculpt(lumpy(carve(roll(c, c + Vector((0, 0, -.27 * T)), w * .94, w * 1.62), brick((0, 0, c.z - .27 * T - .3), (2, 2, .6), .01)), .008, 26, seed), .0125)
        else: s.body["skirt"].show(False)
        front = lambda z: surface(torso, (chest.x * .5, 0, z), (0, -1, 0))
        if k["tie"]:
            a, b, c = front(chest.z - .02), front(chest.z - .09), front(hip.z + .11)
            s.body["extra"].sculpt(blend(egg(a, .026), roll(a, b, .016, .024), roll(b, c, .024, .036), k=.01), .008)
        elif k["buttons"]:
            s.body["extra"].sculpt(blend(*[egg(front(mix(hip.z + .06, chest.z - .06, i / 2)), (.019, .012, .019)) for i in range(3)], k=0), .006)
        else: s.body["extra"].show(False)
        if mark > 0:
            c = surface(torso, (chest.x * .7 + w * .42, 0, mix(hip.z, chest.z, .72)), (0, -1, 0))
            def printed(P):
                x, z = (P[0] - c.x) / .036, (P[2] - c.z) / .048
                q = np.hypot(x, z)
                return np.maximum(np.maximum(np.abs(torso[0](P)) - (.0165 if k["collar"] else .009) - .005 * np.sin(q * TAU * 3.2), (q - mark) * .036), P[1])
            s.body["mark"].sculpt((printed, (_v((c.x - .045, c.y - .05, c.z - .06)), _v((c.x + .045, c.y + .05, c.z + .06)))), .004)
        else: s.body["mark"].show(False)

        # ---- head
        hd = k["head"]
        R = (.215 * hd, .2 * hd, .235 * hd)
        s.neck.location = chest + Vector((0, -.015, .06))
        s.neck.rotation_euler = (-look[1] + jig(12, .008), roll_ + jig(13, .006), look[0] + jig(11, .008))
        R = (R[0] * (1 + .07 * k["chubby"]), R[1], R[2] * (1 - .04 * k["chubby"]))
        c = (0, 0, R[2] * .92)
        skull = blend(egg(c, R), egg((0, -.03, c[2] - R[2] * .42), (R[0] * (.8 + .2 * k["chubby"]), R[1] * (.8 + .06 * k["chubby"]), R[2] * (.5 + .06 * k["chubby"]))), k=.08)
        big = k["eye"] > 1.15     # big round eyes: lower on the face, wide open, with a light in them
        skull = s._mould(skull, mould, c, R)
        ears = [egg(surface(skull, c, (sd, .12 if k["ears"] == 1 else -.02, -.05 if k["ears"] == 1 else -.28)), tuple(q * k["ears"] for q in ((.03, .038, .055) if k["ears"] == 1 else (.036, .03, .042)))) for sd in (-1, 1)]
        for d in dents: skull = carve(skull, d, .05)
        mk = tuple(sorted((a, round(b, 2)) for a, b in mould.items())) if mould else ()
        still = (s.name, mk, k["head"], k["nose"], k["hair"], k["beard"], bool(k["glasses"]), k["eye"], k["brows"], k["chubby"], k["mouth"], k["ears"], k["lashes"], bool(k["bindi"])) if not dents else None
        K = lambda part, *a: None if still is None else (part, still, a)
        F = s.face
        F["head"].sculpt(lumpy(blend(skull, *ears, k=.025), .004, 9, seed), .0105, K("head"))
        m = s.speaking(s.name, t)
        pair = lambda v: v if isinstance(v, (tuple, list)) else (v, v)
        bad = set(pair(feel)) - set(FEEL)
        if bad: raise ValueError(f"No feeling named {', '.join(map(str, bad))}. Use: {', '.join(FEEL)}")
        f = [FEEL[n] for n in pair(feel)]
        ez = c[2] + R[2] * (0 if big else .12)
        er = .058 * hd * k["eye"]
        sockets = [surface(skull, (0, 0, ez), (sd * (.46 if big else .4), -1, 0)) + Vector((0, er * (.5 if big else .42), 0)) for sd in (-1, 1)]
        F["white"].sculpt(blend(*[egg(p, er) for p in sockets], k=0), .0065, K("white"))
        gaze = eyes if eyes is not None else (look[0] * .5, look[1] * .5)
        gz = (round(clamp(gaze[0], -.75, .75), 2), round(clamp(gaze[1], -.6, .6), 2))
        if big: gz = (round(clamp(gz[0], -.5, .5), 2), round(clamp(gz[1], -.36, .42), 2))
        g = Vector((math.sin(gz[0]), -math.cos(gz[0]) * math.cos(gz[1]), math.sin(gz[1]))).normalized()
        F["iris"].sculpt(blend(*[egg(p + g * er * ((.48 if k["lashes"] else .61) if big else .66), er * ((.6 if k["lashes"] else .47) if big else .42)) for p in sockets], k=0), .0045, K("iris", gz))
        beat = (t * .29 + seed * .37) % 1
        awake = 0 if (beat < .03 if blink is None else blink) else 1
        if big and awake and squash > .6 and min(q.get("open", 1) for q in f) > .72: F["spark"].sculpt(blend(*[egg(p + (g * 1.02 + Vector((-.2, 0, .3))).normalized() * er * 1.06, er * .17) for p in sockets], *[egg(p + (g + Vector((.22, 0, -.24))).normalized() * er * 1.07, er * .08) for p in sockets], k=0), .0035, K("spark", gz))
        else: F["spark"].show(False)
        cut = [round(mix(-1.02, .95, clamp((q.get("open", 1) + (.3 if big and q.get("open", 1) > .72 else 0)) * awake / 1.15)), 2) for q in f]
        tilt = [round(q.get("tilt", 0) * (.1 if big else .22), 2) for q in f]
        def lid(p, sd, cut, tilt):
            ball = egg(p, er * 1.12) if awake or not big else egg(p + Vector((0, er * .42, 0)), er * 1.04)
            return (lambda P: np.maximum(ball[0](P), -(P[2] - p.z - cut * er + sd * tilt * (P[0] - p.x)))), ball[1]
        F["lids"].sculpt(blend(*[lid(p, sd, a, b) for p, sd, a, b in zip(sockets, (-1, 1), cut, tilt)], k=0), .0065, K("lids", *cut, *tilt))
        if big: F["lids"].show(bool(awake) and min(cut) < .8)
        if big and not awake:     # closed: a smiling line, or a hanging one when the feeling is a sad one
            F["white"].show(False); F["iris"].show(False)
            up = -1 if any(q.get("m") in ("sad", "wail", "grit") for q in f) else 1
            def closed(x, z):
                out = 9.0
                for p, sd in zip(sockets, (-1, 1)):
                    q = (x - p.x) / (er * .82)
                    out = np.minimum(out, np.maximum(np.abs(z - p.z - up * er * (.18 - .5 * q * q)) / np.sqrt(1 + 1.1 * q * q) - .0092 * hd + .004 * q * q, (np.abs(q) - 1) * er * .82))
                    if k["lashes"]:
                        for j in (0, 1): out = np.minimum(out, np.maximum(np.abs(z - p.z + up * er * (.12 + .28 * j) - (sd * (x - p.x) - er * .75) * .35 * up) - .0055, np.abs(sd * (x - p.x) - er * 1.05) - er * .2))
                return out
            F["lash"].sculpt(skin_patch(skull, closed, .013, ((-R[0], -.45, ez - er * 1.2), (R[0], 0, ez + er * 1.2))), .0045, K("closed", up))
        elif big and k["lashes"]: # lashes, on the edge of the upper lid
            F["lash"].sculpt(blend(*[roll(p + Vector((sd * er * 1.03 * math.cos(a), -er * .3, er * math.sin(a) * (cut[0] if awake else -.6))), p + Vector((sd * er * 1.4 * math.cos(a - .1), -er * .34, er * (math.sin(a) * (cut[0] if awake else -.6) + .22 * (1 if awake else -1)))), .0075, .003) for p, sd in zip(sockets, (-1, 1)) for a in (.25, .62)], k=0), .0045, K("lash", *cut))
        else: F["lash"].show(False)
        if k["cheeks"]: F["cheeks"].sculpt(blend(*[egg(surface(skull, (0, 0, c[2] - R[2] * .4), (sd * .74, -1, 0)), (.047 * hd, .017 * hd, .037 * hd), (0, 0, sd * .62)) for sd in (-1, 1)], k=0), .006, K("cheeks"))
        else: F["cheeks"].show(False)
        if k["bindi"]: F["bindi"].sculpt(egg(surface(skull, c, (0, -1, .52)), .011), .004, K("bindi"))
        else: F["bindi"].show(False)
        nr = .05 * hd * k["nose"]
        np_ = surface(skull, (0, 0, c[2] - R[2] * (.24 if big else .16)), (0, -1, 0))
        F["nose"].sculpt(egg(np_ + Vector((0, -nr * .35, 0)), (nr, nr * .95, nr * 1.05)), .0085, K("nose"))
        brow = [(round(q.get("brow", 0) + (.15 if m != "M" else 0), 2), q.get("tilt", 0) + .22) for q in f]
        rolls = []
        for p, sd, (br, bt) in zip(sockets, (-1, 1), brow):
            z = p.z + er * ((1.24 + br * .3) if big else (1.42 + br * .5))
            ends = [surface(skull, (0, 0, z + dz), (p.x + dx, -(R[1] ** 2 * .8) ** .5, 0)) + Vector((0, -.006, 0)) for dx, dz in ((-sd * er * .85, bt * .022), (0, .012 - abs(bt) * .004), (sd * er * .95, -bt * .022))]
            th = k["brows"]
            if big:              # a short arch, thick in the middle
                arch = [surface(skull, (0, 0, z + .014 + .02 * hd * (1 - u * u) + bt * .026 * -u), (p.x + sd * u * er * .62, -(R[1] ** 2 * .8) ** .5, 0)) + Vector((0, -.003, 0)) for u in (-1, -.55, 0, .55, 1)]
                rolls += [roll(a, b, .0135 * th * q0, .0135 * th * q1) for a, b, q0, q1 in zip(arch, arch[1:], (.62, .9, 1, .85), (.9, 1, .85, .5))]
                continue
            rolls += [roll(ends[0], ends[1], .0145 * th, .0165 * th), roll(ends[1], ends[2], .0165 * th, .011 * th)]
        F["brows"].sculpt(blend(*rolls, k=.008), .007, K("brows", *brow))
        shape = pair(mouth) if mouth else (m, m) if m != "M" else tuple("grin" if q.get("m") == "smile" and k["beard"] == "trim" and awake else q.get("m", "M") for q in f)
        bad = set(shape) - set(MOUTHS)
        if bad: raise ValueError(f"No mouth named {', '.join(bad)}. Use: {', '.join(MOUTHS)}")
        s.cheer = int(big and all(q.get("m") in ("smile", "grin") for q in f))
        s._mouth(skull, (c[2] - R[2] * (.52 + .06 * big)), shape, hd * k["mouth"], K)
        s._hair(skull, c, R, K, mk, shape)
        if tears > 0:
            drops = []
            for i, (p, sd) in enumerate(zip(sockets, (-1, 1))):
                for j in range(2):
                    u = (tears * 1.6 - j * .5 - i * .15)
                    if u <= 0: continue
                    u = u % 1 if tears < 1 else min(u, 1)
                    q = surface(skull, (0, 0, p.z - er * .9 - u * R[2] * .62), (p.x + sd * .015, -.16, 0))
                    drops.append(blend(egg(q, .017), roll(q, q + Vector((0, .004, .03)), .012, .003), k=.008))
            F["tears"].sculpt(blend(*drops, k=0), .0045) if drops else F["tears"].show(False)
        else: F["tears"].show(False)

    def _mouth(s, skull, z0, shape, hd, K):
        l, r_ = s._smiling(shape)
        shape = (shape, s.cheer)
        side = lambda x: np.clip(x / .024 + .5, 0, 1)     # 0 on the left half, 1 on the right
        at = lambda i, k=1: (lambda x: l[i] * k) if l == r_ else (lambda x: (l[i] + (r_[i] - l[i]) * side(x)) * k)
        W, H, curve, F = at(0, hd), at(1, hd), at(2), s.face
        w, h, teeth, tongue = max(l[0], r_[0]) * hd, max(l[1], r_[1]) * hd, max(l[3], r_[3]), min(l[4], r_[4])
        mid = lambda x, z: z - z0 - curve(x) * (x * x - W(x) ** 2 * .5)
        def e(grow):
            def d(x, z):
                a, b = W(x) + grow, np.maximum(H(x), .0045) + grow
                return (np.hypot(x / a, mid(x, z) / b) - 1) * b
            return d
        box = ((-w - .04, -.45, z0 - h - .09), (w + .04, 0, z0 + h + .09))
        F["gap"].sculpt(skin_patch(skull, e(0), .009, box), .005, K("gap", shape))
        for n in ("lip", "teeth", "tongue"): F[n].show(False)
        if h <= 0: return
        inner, outer = e(0), e(.013 * min(1, hd) if s.looks["eye"] <= 1.15 else .0065)
        F["lip"].sculpt(skin_patch(skull, lambda x, z: np.maximum(outer(x, z), -inner(x, z)), .015, box), .005, K("lip", shape))
        if teeth:
            F["teeth"].sculpt(skin_patch(skull, lambda x, z: np.maximum(inner(x, z) + .003, (h * .3 - mid(x, z)) if teeth == 1 else .003 - np.abs(mid(x, z))), .0125, box), .0045, K("teeth", shape))
        if tongue:
            F["tongue"].sculpt(skin_patch(skull, lambda x, z: np.maximum(inner(x, z) + .004, (np.hypot(x / (w * .7), (z - z0 + h * .95) / (h * .75)) - 1) * h * .7), .0135, box), .005, K("tongue", shape))

    def _smiling(s, shape):
        """The two halves of the mouth. A happy person also smiles while talking."""
        return [(w * (1 + .28 * s.cheer), h, c + 2.0 * s.cheer, a, b) if n not in ("smile", "grin", "fake") else (w, h, c, a, b) for n in shape for w, h, c, a, b in [MOUTHS[n]]]

    def _hair(s, skull, c, R, K, mk, shape=None):
        k, F, style = s.looks, s.face, s.looks["hair"]
        styles = ("short", "messy", "curly", "long", "bun", "braids", "pigtails", "waves", "bald", "beanie")
        if style not in styles: raise ValueError(f"No hair named {style}. Use: {', '.join(styles)}")
        def cap(thick, line, back=.75, comb=.006, freq=26):
            def d(P):
                x, y, z = P
                n = skull[0](P)
                a = np.arctan2(x, z - c[2] + .25)
                n = n - thick - comb * np.sin(a * freq + np.sin(y * 14) * 1.2)
                return np.maximum(n, -(z - c[2] - line + back * y) * .8)
            return d, (skull[1][0] - thick - .02, skull[1][1] + thick + .02)
        if style == "bald":
            for n in ("hair", "ribbon", "petal", "pollen"): F[n].show(False)
        else:
            top = skull[1][1][2]
            side = lambda sd, z, y=.0: surface(skull, (0, 0, z), (sd, y, 0))
            if style == "beanie":
                z = c[2] + R[2] * .42
                rim = [side(math.sin(i / 16 * TAU), z + .03, math.cos(i / 16 * TAU)) for i in range(17)]
                parts = [cap(.022, R[2] * .42, .12, .003, 34)] + [roll(a, b, .03) for a, b in zip(rim, rim[1:])] + [egg((0, 0, top + .05), .045)]
            elif style == "curly":
                parts = [cap(.02, R[2] * .5)]
                for i in range(70):
                    a, u = i * 2.39996, 1 - i / 70 * 1.25
                    v = Vector((math.cos(a) * math.sqrt(max(0, 1 - u * u)), math.sin(a) * math.sqrt(max(0, 1 - u * u)), u))
                    if v.z - .45 + .8 * v.y < 0: continue
                    parts.append(egg(surface(skull, c, v) + v * .012, .042 + rnd(i) * .014))
            else:
                parts = [cap(.026, R[2] * .5)]
                if style in ("short", "messy"):
                    n = 7
                    for i in range(n):
                        x = (i / (n - 1) - .5) * 1.5
                        a = surface(skull, c, (x, -.32, 1))
                        lift = (.05 + rnd(i, 4) * .05) if style == "messy" else .018
                        parts.append(roll(a + Vector((0, .05, .0)), a + Vector((x * .04 + .03, -.04, lift)), .034, .013))
                if style in ("bun",): parts += [egg((0, .07, top + .045), (.085, .085, .075)), ring((0, .06, top + .0), .05, .014)]
                if style == "long": parts += [roll(side(sd, c[2] + .05, .5), Vector((sd * R[0] * .95, .07, -.16)), .06, .035) for sd in (-1, 1)] + [egg((0, R[1] * .75, .02), (R[0] * .95, .075, .24))]
                if style == "braids":
                    for sd in (-1, 1):
                        q = side(sd, c[2] - .03, .35) + Vector((sd * .02, 0, 0))
                        parts += [egg(q + Vector((sd * .02 * math.sin(i * .5), -.012 * i, -.05 * i)), (.042 - i * .003, .036 - i * .002, .036)) for i in range(6)]
                # thick rolled strands laid over the skull: side to side by a, from the forehead (0) over the top to the back (180) by f
                lay = lambda a, f: Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)) * math.cos(math.radians(f)), math.cos(math.radians(a)) * math.sin(math.radians(f))))
                def strand(path, r0, r1, off=.02, n=12):
                    p = []
                    for i in range(n + 1):
                        v = lay(*path(i / n)); p.append(surface(skull, c, v) + v * (off(i / n) if callable(off) else off))
                    return lock(p, r0, r1)
                sine = lambda u, f, h=0: math.sin(u * f + h)
                def curl(a, f, size, thick, way, off, base=None, up=None):
                    """One curl: it comes out of the head, rolls over once and tucks its end in."""
                    if base is None:
                        up = lay(a, f).normalized()
                        base = surface(skull, c, up)
                    e1 = up.cross(Vector((0, 0, 1)) if abs(up.z) < .85 else Vector((0, 1, 0))).normalized()
                    e2 = up.cross(e1)
                    path = []
                    for i in range(15):
                        u = i / 14
                        h = way * (u * TAU * 1.22) + a * .05 + f * .031
                        rr = size * (1.15 - .85 * u)
                        path.append(base + up * (off + .035 * u) + (e1 * math.cos(h) + e2 * math.sin(h)) * rr)
                    return lock(path, thick, thick * .8, 6, .002)
                if style == "waves":        # separate thick curls over the whole head
                    parts = [cap(.012, R[2] * .52, .85, 0)]
                    n_ = 0
                    for f, count, wide_, off in ((52, 4, 36, .03), (68, 5, 60, .036), (88, 6, 66, .038), (114, 6, 72, .034), (140, 6, 74, .024), (166, 5, 70, .016), (190, 4, 58, .01)):
                        for j in range(count):
                            n_ += 1
                            a_ = (j / (count - 1) - .5) * 2 * wide_ + (rnd(n_) - .5) * 9
                            parts.append(curl(a_, f + (rnd(n_, 2) - .5) * 12, .046 + rnd(n_, 3) * .012, .0265, 1 if (n_ + j) % 2 else -1, off))
                    for sd in (-1, 1):
                        for f in (34, 58, 92, 128, 158):
                            n_ += 1
                            parts.append(curl(sd * (80 - abs(f - 90) * .06), f, .046, .0255, sd if n_ % 2 else -sd, .012))
                if style == "pigtails":     # parted in the middle, two curly bunches
                    parts = [cap(.018, R[2] * .42, .85, 0)]
                    tie = []
                    for sd in (-1, 1):
                        for f0, f1, a1, off in ((66, 14, 79, .02), (84, 44, 86, .026), (108, 82, 86, .024), (134, 124, 84, .022), (160, 165, 80, .02)):
                            parts.append(strand(lambda u: (sd * mix(2.5, a1, u), mix(f0, f1, u ** 1.6) + 5 * sine(u, 8, f0)), .032, .028, lambda u: off * min(1, .45 + u * 2) + .008 * sine(u, 14, f1)))
                        q = side(sd, c[2] + R[2] * .36, .2)
                        o = Vector((sd, .06, .04)).normalized()
                        m_ = q + o * .13 + Vector((0, .01, -.06))
                        parts += [roll(q, q + o * .07, .045, .05), egg(m_, (.075, .08, .115))]
                        for i in range(15):         # curls all around a bunch, smaller towards its end
                            z = 1 - 2 * (i + .5) / 15
                            h = i * 2.39996
                            w_ = Vector((math.cos(h) * math.sqrt(1 - z * z), math.sin(h) * math.sqrt(1 - z * z), z))
                            parts.append(curl(h * 60, 0, .044 + .008 * z, .027, 1 if i % 2 else -1, -.004, m_ + Vector((w_.x * .078, w_.y * .082, w_.z * .12)), w_))
                        tie.append((q + Vector((sd * .045, -.088, .04)), sd))
            if style == "pigtails" and k["flower"]:
                F["ribbon"].show(False)
                turn_ = lambda sd, a, r_: Vector((math.sin(a) * r_ * .93, sd * math.sin(a) * r_ * .2, math.cos(a) * r_))
                F["petal"].sculpt(blend(*[egg(q + turn_(sd, a, .036), (.022, .014, .022)) for q, sd in tie for a in (0, 1.257, 2.513, 3.77, 5.027)], k=.001), .0055, K("petal"))
                F["pollen"].sculpt(blend(*[egg(q + Vector((sd * .004, -.01, 0)), .018) for q, sd in tie], k=0), .005, K("pollen"))
            else:
                F["petal"].show(False); F["pollen"].show(False)
                if style == "pigtails": F["ribbon"].sculpt(blend(*[egg(q + Vector((x, 0, .01)), (.034, .016, .026), (0, x * 9, 0)) for q, sd in tie for x in (-.034, .034)], *[egg(q, .018) for q, sd in tie], k=.004), .0065, K("ribbon"))
                else: F["ribbon"].show(False)
            if style in ("waves", "pigtails"): F["hair"].sculpt(heap(parts, .005), .0068, K("hair"))
            else: F["hair"].sculpt(blend(*parts, k=.012), .0105, K("hair"))
        if k["beard"] == "full":
            F["beard"].sculpt(carve(cap(.028, -9, 0, .005, 30), blend(egg((0, -R[1], c[2] - R[2] * .5), (.1, .2, .062)), brick((0, 0, c[2] + .28 - R[2] * .18), (1, 1, .56), .01), brick((0, .36, 0), (1, .6, 2), .01), k=.02)), .0105, K("beard"))
        elif k["beard"] == "trim":   # a short beard and moustache that leave room for the mouth
            hd = k["head"]; z0 = c[2] - R[2] * (.52 + .06 * (k["eye"] > 1.15))
            l, r_ = s._smiling(shape)
            mw, mh, cu = max(l[0], r_[0]) * hd * k["mouth"], max(l[1], r_[1], .004) * hd * k["mouth"], (l[2] + r_[2]) / 2
            def trim(P):
                x, y, z = np.abs(P[0]), P[1], P[2]
                u = np.clip((x - .125 * hd) / (.09 * hd), 0, 1); u = u * u
                strokes = np.sin(np.arctan2(P[0], c[2] + .1 - z) * 58 + 1.5 * np.sin(z * 45))
                top = z0 + .012 * hd - .03 * hd * np.exp(-(x / (.07 * hd)) ** 2) + u * (c[2] + R[2] * .22 - z0) + .005 * strokes
                gap = (np.hypot(x / (mw + .016), (z - z0 - cu * (x * x - mw * mw * .5)) / (mh + .016)) - 1) * (mh + .016)
                body = skull[0](P) - .017 - .0032 * strokes
                return np.maximum(np.maximum(np.maximum(body, (z - top) * .8), y - .03), np.where(y < 0, -gap, -1))
            over = z0 + mh + cu * mw * mw * -.5 + .02 * hd        # the moustache sits on the upper lip and turns up with the smile
            half = lambda sd, dz: lock([surface(skull, (0, 0, z), (sd * x, -1, 0)) + Vector((0, -.006, 0)) for x, z in ((.03, over + .012 + dz), (.16, over + .014 + dz), (.3, over + .002 + dz * .7), (.42, over - .014 + dz * .3 + .008 * s.cheer), (.52, over - .022 + .022 * s.cheer))], .021 * hd, .007, 5, .0025, 20)
            F["beard"].sculpt(heap([(trim, (skull[1][0] - .04, skull[1][1] + .04)), half(-1, 0), half(1, 0), half(-1, -.016), half(1, -.016)], .003), .0055, K("beard", shape, s.cheer))
        elif k["beard"] == "moustache":
            z = c[2] - R[2] * .34
            F["beard"].sculpt(blend(*[roll(surface(skull, (0, 0, z), (sd * .06, -1, 0)), surface(skull, (0, 0, z - .03), (sd * .62, -1, 0)), .024, .008) for sd in (-1, 1)], k=.006), .007, K("beard"))
        elif k["beard"] is None: F["beard"].show(False)
        else: raise ValueError("beard is 'full', 'trim', 'moustache' or nothing")
        if k["glasses"]:
            big = k["eye"] > 1.15
            z = c[2] + R[2] * (0 if big else .12)
            e = [surface(skull, (0, 0, z), (sd * (.46 if big else .4), -1, 0)) + Vector((0, -.045, 0)) for sd in (-1, 1)]
            F["glasses"].sculpt(blend(*[ring(p, .078, .008, (math.pi / 2, 0, 0)) for p in e], roll(e[0] + Vector((.075, 0, 0)), e[1] - Vector((.075, 0, 0)), .007), *[roll(p + Vector((sd * .078, 0, 0)), (sd * (R[0] + .01), 0, z), .007) for p, sd in zip(e, (-1, 1))], k=0), .005, K("glasses"))
        else: F["glasses"].show(False)
