// A tiny acted story: a girl asks an old lighthouse keeper why he still lights the lamp.
// Do not reuse these people, this place or this plot: design new ones for every story (commands/voxel.md, step 3).
export default v => {
  const { T, Vox, world, use, light, cam, person, at, title, mix, ss, kf, rnd, glow, cube } = v;

  // ---- the people: "keeper" and "girl" are the names used as "who" in script.json
  const keeper = person('keeper', { skin: '#c98f6b', hair: 'bald', hairColor: '#d8d4c8', beard: 'full', beardColor: '#e4e0d4', shirt: '#2f4a63', jacket: 1, sleeve: 20, pants: '#4a4238', hat: 'beanie', hatColor: '#a5402f' });
  const girl = person('girl', { fem: 1, tall: .78, skin: '#8d5a3b', hair: 'braids', hairColor: '#20140f', shirt: '#e3b23c', sleeve: 20, skirt: '#3d7d78', iris: '#3b2412' });

  // ---- the place: a balcony around the lamp, high above a night sea
  const s = world('#0b1730', .02);
  light(s, 'sky', '#7f9ad0', 1.1, [0, 0, 0], [0, 0, 0], { ground: '#4a3b30' });
  light(s, 'spot', '#ffd49a', 26, [1.6, 2.6, 2.6], [0, 1, 0], { shadow: 1 });
  light(s, 'spot', '#6fa0ff', 18, [-2, 2.4, -2], [0, 1, 0]);
  const deck = new Vox().box(0, 0, 0, 90, 2, 44, (x, y, z) => x % 9 === 0 ? '#4a3626' : rnd(x / 9 | 0, z >> 4, 1) > .5 ? '#8a6a4a' : '#7c5d40').mesh(.05, 45, 2, 22);
  const rail = new Vox();
  for (let x = 0; x < 90; x += 9) rail.box(x, 0, 0, 1, 16, 1, '#d8dde2');
  rail.box(0, 15, 0, 90, 2, 2, '#e9edf0').box(0, 8, 0, 90, 1, 1, '#d8dde2');
  const rm = rail.mesh(.05, 45, 0, 0); rm.position.z = -1; s.add(deck, rm);
  const sea = new T.InstancedMesh(new T.BoxGeometry(.6, .5, .6), new T.MeshStandardMaterial({ color: '#1d4a72', roughness: .35 }), 3000), M = new T.Matrix4();
  sea.frustumCulled = false; s.add(sea);
  for (let i = 0; i < 90; i++) { const c = cube(.09, .09, .09, glow('#dfe9ff', 1.2 + rnd(i, 5, 0) * 2)); c.position.set((rnd(i, 1, 0) - .5) * 46, 4 + rnd(i, 2, 0) * 16, -34); s.add(c); }
  const ship = new T.Group(); s.add(ship);
  const hull = new Vox().box(0, 0, 0, 40, 6, 10, (x, y) => x < 6 - y || x > 33 + y ? undefined : y > 4 ? '#f0e6d0' : '#8c2f2a').box(12, 6, 2, 14, 6, 6, '#e8e2d2').box(16, 12, 3, 4, 7, 4, '#c9502f').mesh(.09, 20, 0, 5); ship.add(hull);
  for (let i = 0; i < 4; i++) { const w = cube(.14, .14, .05, glow('#ffd27a', 4)); w.position.set(-.55 + i * .32, .85, .3); ship.add(w); }

  // everything that moves is worked out from t, never counted from frame to frame
  const place = (t, near = 0) => {
    use(s);
    for (let i = 0; i < 3000; i++) { const x = (i % 75 - 37) * .62, z = -3 - Math.floor(i / 75) * .75; M.setPosition(x, -1.0 + Math.sin(t * 1.1 + x * .7 + z * .5) * .16 + Math.sin(t * .8 - z) * .1, z); sea.setMatrixAt(i, M); }
    sea.instanceMatrix.needsUpdate = true;
    ship.visible = near > 0; ship.scale.setScalar(1.5); ship.position.set(mix(3, -1.6, near), -.5 + Math.sin(t * 1.2) * .08, -13); ship.rotation.z = Math.sin(t) * .03;
  };

  // ---- the shots: [start, draw(t, u) which may return what to write on top]
  return [
    [0, (t, u) => {
      place(t);
      keeper.play(s, { at: [.36, 0, 0], turn: -.35, look: [-.3, -.15], feel: 'tired' });
      girl.play(s, { at: [-.36, 0, .1], turn: .4, look: [.25, .3], feel: 'worried' });
      girl.arm(1, mix(.2, 1.15, ss(at('ask:why') - .3, at('ask:why'), t)), .25, .5);
      cam([0, 1.4, mix(4.6, 4.1, u)], [0, 1.12, 0], 33, { focus: [0, 1.2, .1] });
      return () => title('No ship came for\n40 years');
    }],
    [at('answer', -.35), (t, u) => {
      place(t);
      keeper.play(s, { at: [.2, 0, 0], turn: -.2, look: [mix(.1, -.3, ss(.1, .4, u)), -.08], feel: t > at('answer:you') ? 'happy' : 'calm' });
      keeper.arm(0, .55, -.2, 1.7);
      cam([.1, 1.42, mix(2.3, 2.05, u)], [.2, 1.4, 0], 29);
    }],
    [at('wow', -.4), (t, u) => {
      place(t, ss(0, 1, u) * .8 + .2);
      girl.play(s, { at: [-.45, 0, .1], turn: .5, look: [.4, .1], feel: 'shocked' });
      girl.arm(1, 1.35, .5, .1);
      keeper.play(s, { at: [.55, 0, 0], turn: -.2, look: [-.2, 0], feel: 'happy' });
      cam([-.1, 1.5, mix(4.4, 4.9, u)], [.05, 1.15, 0], 34, { blur: .35 });
    }],
  ];
};
