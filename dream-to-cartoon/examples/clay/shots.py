"""A tiny clay story: a girl wants to throw out a cracked pot, and something grows from the crack.
Do not reuse these people, this place or this plot: design new ones for every story (commands/clay.md)."""
import math


def build(v):
    at, ease, mix, pop = v.at, v.ease, v.mix, v.pop

    # ---- the place: a potter's bench in the evening
    s = v.Set("#51618c", .5)
    s.card(v.paper("#d9835a", "#4f6a9a", .4, 2.4), (0, 2.4, 1.5), (9, 6))
    s.piece("#8a5b3c", v.lumpy(v.brick((0, .7, -.1), (6, 4, .2), .03), .012, 3), .04)
    for i, (x, h, colour) in enumerate([(-.95, .34, "#5f8f7a"), (.98, .42, "#c7a24a"), (-.62, .22, "#a8553f")]):
        s.piece(colour, v.lumpy(v.carve(v.blend(v.egg((x, 1.25, h * .5), (h * .5, h * .5, h * .52)), v.disc((x, 1.25, h), h * .3, .07)), v.egg((x, 1.25, h * 1.1), h * .24)), .008, 9, i), .012)
    s.light("#ffd7a0", 200, (-2.2, -2.4, 3.2), size=1)
    s.light("#8fb0ff", 95, (2.5, 1.2, 2.6), size=.8)
    s.light("#ffd6bb", 42, (1.8, -3.2, 1.3), size=2.5)

    # ---- the people: "girl" and "potter" are the names used as "who" in script.json
    girl = s.person("girl", skin="#8d5a3b", hair="braids", hairColor="#1d1310", shirt="#e8b23a", skirt="#3f8f86", tall=.78, head=.92, eye=1.35, nose=.5, brows=.6, mouth=.75, cheeks="#a5604a", chubby=.8)
    potter = s.person("potter", skin="#d79a72", hair="bald", beard="moustache", beardColor="#d8d2c4", brow="#d8d2c4", shirt="#6f86b5", pants="#54443a", buttons="#f0e6d0", wide=1.15)

    # ---- the pot, its crack, and what grows out of it
    X, Y = 0, -.42
    body = v.blend(v.egg((X, Y, .2), (.2, .2, .2)), v.disc((X, Y, .37), .13, .06), k=.06)
    crack = [(X + .02, .34), (X - .03, .26), (X + .035, .19), (X - .005, .1)]
    cut = v.blend(*[v.roll((a[0], y, a[1]), (b[0], y, b[1]), .012) for a, b in zip(crack, crack[1:]) for y in (Y - .205, Y - .185, Y - .165, Y - .145)], k=0)
    s.piece("#b5603f", v.lumpy(v.carve(v.carve(body, v.egg((X, Y, .42), .1)), cut, .01), .005), .008)
    stem, leaf, bud = s.piece("#5d9e4a"), s.piece("#79b85a"), s.piece("#f07f9a")

    def plant(g):
        """g: 0 is nothing, 1 is in flower."""
        for p in (stem, leaf, bud): p.show(g > .02)
        if g <= .02: return
        path = [(X + .035 * math.sin(k * 2.6), Y - .2 - .1 * min(1, k * 2), .2 + .42 * k) for k in (i / 7 * g for i in range(8))]
        stem.sculpt(v.blend(*[v.roll(a, b, .017, .015) for a, b in zip(path, path[1:])], k=.01), .006)
        size = ease(.35, .8, g)
        x, y, z = path[4]
        leaf.show(size > .05)
        if size > .05: leaf.sculpt(v.blend(*[v.egg((x + d * .06 * size, y, z + .02), (.06 * size, .016, .026 * size), (0, -d * .5, 0)) for d in (-1, 1)], k=.01), .006)
        x, y, z = path[-1]
        f = max(0, pop(.7, 1, g))
        petals = [v.egg((x + math.cos(a) * .052 * f, y - .01, z + math.sin(a) * .052 * f), .012 + .03 * f) for a in (i * v.TAU / 6 for i in range(6))]
        bud.sculpt(v.blend(v.egg((x, y - .02, z), .03), *petals, k=.01), .006)

    # ---- the shots
    def ask(t, u):
        s.use(); plant(0)
        point = ease(at("ask:pot") - .25, at("ask:pot"), t)
        girl.play((-.36, 0, 0), turn=.35, look=(mix(.1, .35, u), -.2 * point), feel="worried", hands=(None, (mix(.25, .3, point), mix(-.05, -.3, point), mix(.3, .52, point))), aim=(None, (.4, -.6, -.4)))
        potter.play((.42, .1, 0), turn=-.3, look=(-.25, -.12), feel="calm")
        v.cam((0, mix(-4.7, -4.4, u), 1.15), (0, 0, .78), 29, focus=(0, -.1, .8))

    def wait(t, u):
        s.use(); plant(0)
        girl.show(False)
        potter.play((.1, 0, 0), turn=-.15, look=(-.2, -.05), feel="proud", hands=((-.22, -.32, mix(.7, .9, ease(0, .3, u))), None), aim=((-.1, -.2, 1), None), curl=((1, 0, 1), .25))
        v.cam((0, mix(-2.8, -2.6, u), 1.2), (.06, 0, .98), 28)

    def grow(t, u):
        s.use(); plant(ease(.05, .85, u))
        girl.show(False); potter.show(False)
        v.cam((mix(-.25, .2, u), -2.2, .55), (X, Y, .34), 24, focus=(X, Y - .2, .3))

    def wow(t, u):
        s.use(); plant(1)
        b = pop(at("wow"), at("wow", .45), t)
        girl.play((-.36, 0, 0), turn=.3, look=(.25, -.2), feel="joy", squash=mix(.85, 1, b), hands=((-.32, -.15, .95), (.3, -.15, .95)), aim=((-.3, 0, 1), (.3, 0, 1)), curl=(.05, .05))
        potter.play((.42, .1, 0), turn=-.3, look=(-.25, -.15), feel="happy")
        v.cam((0, mix(-4.2, -4.5, u), 1.1), (0, 0, .76), 29, focus=(0, -.2, .8))

    v.title("The crack was\nnever a mistake", 0, at("ask:end"))
    return [(0, ask), (at("wait", -.35), wait), (at("grow", -.2), grow), (at("wow", -.15), wow)]
