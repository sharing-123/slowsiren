// Each scene is a pure function of u in [0, 1), so every loop can be recorded frame by frame.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { Font } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const TAU = Math.PI * 2, FLOOR = -3;
const V = (x, y, z = 0) => new THREE.Vector3(x, y, z), clamp = x => Math.min(1, Math.max(0, x)), mix = THREE.MathUtils.lerp;
export const ease = (u, a, b) => { const x = clamp((u - a) / (b - a)); return x * x * x * (x * (6 * x - 15) + 10); };
const hash = (i, k = 0) => { const x = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return x - Math.floor(x); };
const wrap = (u, a = 0.42) => ease(u, 0.02, a) * (1 - ease(u, 0.93, 1)), on = (a, b = 0.93) => u => ease(u, a, a + 0.07) * (1 - ease(u, b - 0.04, b));
const json = n => fetch(n).then(r => r.json()), load = n => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(n).then(m => (m.scene.updateMatrixWorld(true), m.scene));
const [type, zips, skin, heartModel] = await Promise.all([json('type.json').then(t => new Font(t)), json('zips.json'), load('models/skin.glb'), load('models/heart.glb')]);

// A scene leaves by falling apart into grains. Every material reads the same fade as its scene.
let fade = { value: 1 };
export const begin = () => (fade = { value: 1 });
const BRASS = 0xb48a45, STEEL = 0x5b86ad, BONE = 0xe6dfd0, INK = 0x0b0d11, GRAIN = 'fract(sin(dot(floor(gl_FragCoord.xy * 0.5), vec2(12.9898, 78.233))) * 43758.5453)';
function phys(o) {
  const m = new THREE.MeshPhysicalMaterial(o), f = fade;
  m.onBeforeCompile = s => { s.uniforms.fade = f; s.fragmentShader = 'uniform float fade;\n' + s.fragmentShader.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n if (fade < 0.999 && ${GRAIN} > fade) discard;`); };
  m.customProgramCacheKey = () => 'grain'; return m;
}
const brass = o => phys({ color: BRASS, metalness: 1, roughness: 0.27, clearcoat: 0.35, clearcoatRoughness: 0.3, ...o }), steel = o => phys({ color: STEEL, metalness: 0.75, roughness: 0.3, clearcoat: 0.6, ...o });
const bone = o => phys({ color: BONE, roughness: 0.42, clearcoat: 0.5, ...o }), ink = o => phys({ color: INK, metalness: 0.45, roughness: 0.26, clearcoat: 0.7, envMapIntensity: 0.55, ...o });
const sand = o => phys({ color: 0xcf9c4c, roughness: 0.72, metalness: 0.15, emissive: 0x4a2b06, emissiveIntensity: 0.5, side: THREE.DoubleSide, ...o });
// Real refraction. Whatever stands behind the glass is bent by it, and dispersion splits the light.
const glass = o => phys({ color: 0xffffff, transmission: 1, roughness: 0.02, ior: 1.42, thickness: 0.34, dispersion: 6, attenuationColor: 0xd5e2ee, attenuationDistance: 7, specularIntensity: 1, ...o });

function mesh(geometry, material, at, shadow = true) { const m = new THREE.Mesh(geometry, material); if (at) m.position.copy(at); m.castShadow = shadow; m.receiveShadow = shadow; return m; }
const ring = (r, w, m) => mesh(new THREE.TorusGeometry(r, w, 16, 200), m), flat = (r, w, y, m) => { const x = ring(r, w, m); x.rotation.x = Math.PI / 2; x.position.y = y; return x; };
const rod = (r, h, m, at) => mesh(new THREE.CylinderGeometry(r, r, h, 36), m, at), ball = (r, m, at) => mesh(new THREE.SphereGeometry(r, 40, 30), m, at);
const turned = (points, m, at) => mesh(new THREE.LatheGeometry(points.map(([a, b]) => new THREE.Vector2(a, b)), 120), m, at);
const disc = (r, h, y, m) => turned([[0, 0], [r - 0.05, 0], [r, 0.03], [r, h - 0.05], [r - 0.05, h], [0, h]], m, V(0, y));
function many(count, geometry, material) {
  const it = new THREE.InstancedMesh(geometry, material, count), o = new THREE.Object3D(), white = new THREE.Color(1, 1, 1); it.frustumCulled = false; it.castShadow = it.receiveShadow = true;
  for (let i = 0; i < count; i++) it.setColorAt(i, white);
  it.put = (i, x, y, z, s = 1, c, r) => { o.position.set(x, y, z); typeof s === 'number' ? o.scale.setScalar(Math.max(s, 1e-4)) : o.scale.set(...s); r ? o.rotation.set(...r) : o.rotation.set(0, 0, 0); o.updateMatrix(); it.setMatrixAt(i, o.matrix); if (c) it.setColorAt(i, c); };
  it.done = () => { it.instanceMatrix.needsUpdate = true; it.instanceColor.needsUpdate = true; }; return it;
}
function word(text, size, material, at) {
  const g = new TextGeometry(text, { font: type, size, depth: size * 0.22, curveSegments: 10, bevelEnabled: true, bevelThickness: size * 0.03, bevelSize: size * 0.018, bevelSegments: 4 }); g.computeBoundingBox(); g.translate(-(g.boundingBox.max.x + g.boundingBox.min.x) / 2, 0, 0);
  return mesh(g, material, at);
}

// ------------------------------------------------ an hourglass whose sand has a real volume
const BULB = new THREE.CatmullRomCurve3([[0.075, 0], [0.12, 0.16], [0.42, 0.45], [0.95, 0.85], [1.3, 1.3], [1.4, 1.7], [1.24, 2.05], [0.9, 2.24]].map(([r, y]) => V(r, y))).getPoints(90);
const radius = y => { y = Math.abs(y); let i = 1; while (i < 90 && BULB[i].y < y) i++; const a = BULB[i - 1], b = BULB[i]; return mix(a.x, b.x, clamp((y - a.y) / (b.y - a.y))); };
const STEP = 200, volume = [0]; for (let i = 1; i <= STEP; i++) volume.push(volume[i - 1] + radius(i / STEP * 2.2) ** 2); const level = v => { const t = clamp(v) * volume[STEP]; let i = 0; while (i < STEP && volume[i] < t) i++; return i / STEP * 2.2; };
function hourglass(count = 260) {
  const g = new THREE.Group(), out = BULB.map(p => [p.x, p.y]), wall = [...out.map(([r, y]) => [r, -y]).reverse(), ...out.slice(1)];
  g.add(turned(wall, glass({ side: THREE.DoubleSide }), null)); g.children[0].castShadow = false;
  for (const s of [-1, 1]) { const d = disc(1.72, 0.2, s > 0 ? 2.24 : -2.44, brass()); g.add(d, flat(1.74, 0.035, s * 2.34, brass({ roughness: 0.15 })), flat(0.95, 0.05, s * 2.22, brass())); }
  for (let i = 0; i < 4; i++) { const a = (i + 0.5) / 4 * TAU; const x = Math.cos(a) * 1.55, z = Math.sin(a) * 1.55; g.add(rod(0.05, 4.5, brass(), V(x, 0, z)), ball(0.1, brass(), V(x, 0, z)), ball(0.085, brass(), V(x, 1.9, z)), ball(0.085, brass(), V(x, -1.9, z))); }
  g.add(flat(0.16, 0.045, 0, brass()));
  const N = 34, blank = () => new THREE.LatheGeometry(Array.from({ length: N }, (_, i) => new THREE.Vector2(0.01, i / N)), 64), upper = mesh(blank(), sand()), lower = mesh(blank(), sand()), stream = mesh(new THREE.CylinderGeometry(0.028, 0.04, 1, 14), sand(), null, false), grains = many(count, new THREE.IcosahedronGeometry(0.026, 1), sand({ side: THREE.FrontSide })); g.add(upper, lower, stream, grains);
  const shape = (m, f) => { const p = m.geometry.attributes.position; for (let i = 0; i <= 64; i++) for (let j = 0; j < N; j++) { const [r, y] = f(j / (N - 1)), a = i / 64 * TAU, k = i * N + j; p.setXYZ(k, Math.sin(a) * r, y, Math.cos(a) * r); } p.needsUpdate = true; m.geometry.computeVertexNormals(); };
  // f is the share of the sand that is still above the neck.
  g.pour = (f, t, running = 1) => {
    const top = level(f * 0.62), rt = Math.max(0.02, radius(top) - 0.05), dip = Math.min(0.3, rt * 0.3) * running * clamp(f * 6), base = -2.2, up = 2.2 - level(1 - 0.62 * (1 - f) * 0.999), rb = Math.max(0.05, radius(base + up) - 0.05), cone = Math.min(0.42, rb * 0.36) * clamp((1 - f) * 8);
    upper.visible = f > 0.004; shape(upper, q => q < 0.6 ? [Math.max(0.015, radius(q / 0.6 * top) - 0.05), q / 0.6 * top] : [rt * (1 - (q - 0.6) / 0.4), top - dip * ease(q, 0.6, 1)]);
    lower.visible = f < 0.998; shape(lower, q => q < 0.55 ? [radius(base + q / 0.55 * up) - 0.05, base + q / 0.55 * up] : [rb * (1 - (q - 0.55) / 0.45), base + up + cone * ((q - 0.55) / 0.45) ** 1.2]);
    const land = base + up + cone, live = running && f > 0.004 && f < 0.999; stream.visible = !!live; stream.scale.y = Math.max(0.01, -land); stream.position.y = land / 2;
    for (let i = 0; i < count; i++) { const q = (hash(i) + t * 9) % 1, fall = i % 3; const a = hash(i, 2) * TAU; if (!live) { grains.put(i, 0, -50, 0); continue; } if (fall) { const s = 0.05 + 0.03 * hash(i, 3); grains.put(i, Math.cos(a) * s, mix(0, land, q * q), Math.sin(a) * s, 0.55 + 0.5 * hash(i, 4)); } else { const d = q * rb * 0.95; grains.put(i, Math.cos(a) * d, land - cone * (d / rb) ** 0.9 + 0.02 + 0.09 * Math.max(0, Math.sin(q * 16)) * (1 - q), Math.sin(a) * d, 0.9); } }
    grains.done();
  };
  return g;
}
// The city as a thin engraved plate or as solid blocks. lo and hi give the height of each ZIP code.
function city(list, material, lo, hi, k) {
  const parts = [], owner = [];
  list.forEach((z, i) => z.p.forEach(r => { const g = new THREE.ExtrudeGeometry(new THREE.Shape(r.map(([x, y]) => new THREE.Vector2(x * 0.996, y * 0.996))), { depth: 1, bevelEnabled: false }).toNonIndexed(); g.deleteAttribute('uv'); const n = g.attributes.position.count; for (let j = 0; j < n / 3; j++) owner.push(i); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3)); parts.push(g); }));
  const geometry = mergeGeometries(parts), p = geometry.attributes.position, flag = Float32Array.from({ length: p.count }, (_, i) => p.getZ(i)); material.vertexColors = true; const m = mesh(geometry, material); m.rotation.x = -Math.PI / 2; m.scale.setScalar(k); m.frustumCulled = false; m.owner = owner;
  m.raise = t => { for (let i = 0; i < p.count; i++) { const z = list[owner[(i / 3) | 0]]; p.setZ(i, flag[i] ? hi(z, t) : lo(z, t)); } p.needsUpdate = true; geometry.boundingSphere = null; };
  const c = geometry.attributes.color; m.mark = i => { if (m.marked === i) return; m.marked = i; for (let j = 0; j < c.count; j++) { const h = owner[(j / 3) | 0] === i ? 3 : i < 0 ? 1 : 0.62; c.setXYZ(j, h, h, h); } c.needsUpdate = true; };
  return m;
}

export function hour() {
  const g = new THREE.Group(), h = hourglass(); h.position.y = 0.05; g.add(h);
  g.add(disc(3.7, 0.12, FLOOR, ink()), flat(3.7, 0.03, FLOOR + 0.12, brass()));
  const plan = city(zips, steel({ emissive: 0x16324a, emissiveIntensity: 0.6 }), () => 0, () => 0.1, 0.53); plan.raise(1); plan.position.set(0.25, FLOOR + 0.12, -0.2); g.add(plan);
  // The glass turns over at the end of the loop, so the sand never jumps.
  return { group: g, z: 14.4, lift: 1.5, mid: -0.35, small: 1.05, portal: V(0, -1.6), tags: [], update(u) { const turn = ease(u, 0.86, 1), f = clamp(1 - u / 0.84); if (turn > 0.5) { h.rotation.z = (turn - 1) * Math.PI; h.pour(1, u, 0); } else { h.rotation.z = turn * Math.PI; h.pour(f, u); } h.position.y = 0.05 + Math.sin(turn * Math.PI) * 0.55; g.rotation.y = Math.sin(u * TAU) * 0.16; } };
}

export function years({ evidence }) {
  const g = new THREE.Group(), Y = evidence.years, X = i => (i - (Y.length - 1) / 2) * 0.66, mats = [steel(), bone(), sand()], tubes = [], at = V(0, 0);
  g.add(mesh(new RoundedBoxGeometry(8.5, 0.24, 1.5, 4, 0.06), ink(), V(0, FLOOR + 0.12)));
  Y.forEach((y, i) => { const t = mesh(new THREE.CylinderGeometry(0.285, 0.285, 4.5, 40, 1, true), glass({ side: THREE.DoubleSide, thickness: 0.12 }), V(X(i), FLOOR + 2.49), false); g.add(t, flat(0.29, 0.02, FLOOR + 4.74, brass()).translateX(X(i)), flat(0.3, 0.035, FLOOR + 0.27, brass()).translateX(X(i))); tubes.push([1, 2, 3].map(k => { const m = mesh(new THREE.CylinderGeometry(0.235, 0.235, 1, 36), mats[k - 1]); m.position.x = X(i); g.add(m); return m; })); });
  const find = y => Y.findIndex(r => r[0] === y), sum = r => r[1] + r[2] + r[3], tag = (y, cls) => { const i = find(y); return [{ text: y, cls: 'small', at: V(X(i), FLOOR - 0.12, 1), show: () => 0.9 }, { text: Math.round(sum(Y[i])) + ' s', cls, at: V(X(i), FLOOR + 5.05), show: on(0.5) }]; };
  return { group: g, z: 13.6, lift: 0.7, mid: -0.55, small: 1.34, portal: V(X(Y.length - 1), -0.6), tags: [...tag(2015, 'steel'), ...tag(2019, 'steel'), ...tag(2026, 'brass big')], update(u) {
    tubes.forEach((t, i) => { const f = ease(u, 0.02 + i * 0.022, 0.24 + i * 0.022) * (1 - ease(u, 0.93, 1)); let y = FLOOR + 0.25; t.forEach((m, k) => { const h = Math.max(1e-3, Y[i][k + 1] / 100 * f * 1.08); m.scale.y = h; m.position.y = y + h / 2; y += h; }); }); g.rotation.y = -0.2 + Math.sin(u * TAU) * 0.1;
  } };
}

export function cities({ evidence }) {
  const g = new THREE.Group(), C = [['ny', 'New York', -2.65], ['la', 'Los Angeles', 0], ['cincinnati', 'Cincinnati', 2.65]], R = 0.21, spots = [], lids = [], tags = [];
  C.forEach(([k, name, x], c) => {
    const v = evidence[k].added[0], n = Math.max(0, Math.round(v)); g.add(disc(1.0, 0.26, FLOOR, ink()).translateX(x), flat(1.0, 0.028, FLOOR + 0.24, brass()).translateX(x));
    const t = turned([[0, 0.02], [0.6, 0.02], [0.7, 0.1], [0.72, 0.3], [0.72, 4.5], [0.76, 4.56]], glass({ side: THREE.DoubleSide, thickness: 0.2 }), V(x, FLOOR + 0.27)); t.castShadow = false; g.add(t);
    for (let i = 0; i < n; i++) { const l = Math.floor(i / 7), j = i % 7, a = j / 6 * TAU + l * 0.52; spots.push([x + (j === 6 ? 0 : Math.cos(a) * 0.45), FLOOR + 0.52 + l * 0.345 + (j === 6 ? 0.03 : 0), j === 6 ? 0 : Math.sin(a) * 0.45, i / 79]); }
    const s = (v > 0 ? '+' : '−') + Math.abs(v).toFixed(1), w = word(s, 0.62, c < 2 ? brass({ emissive: 0x4a3008 }) : steel({ emissive: 0x16324a }), V(x, 2.0, 0.1)); w.userData.x = x; lids.push([w, c]); g.add(w);
    if (c) { const lid = new THREE.Group(); lid.add(disc(0.8, 0.12, 0, brass()), ball(0.13, brass(), V(0, 0.2))); lid.position.set(x, FLOOR + 4.86, 0); g.add(lid); lids.push([lid, 9]); }
    tags.push({ text: name, cls: c < 2 ? 'brass' : 'steel', at: V(x, FLOOR - 0.12, 1.2), show: () => 1 });
  });
  tags.push({ text: 'sealed until registration', cls: 'small', at: V(1.32, 2.62), show: u => ease(u, 0, 0.03) * (1 - ease(u, 0.12, 0.17)) });
  const grains = many(spots.length, new THREE.SphereGeometry(R, 28, 20), brass({ color: 0xc89a4e, roughness: 0.2 })); g.add(grains);
  return { group: g, z: 13.6, lift: 0.6, mid: -0.3, small: 1.22, portal: V(-2.65, -1.4), tags, update(u) {
    const away = ease(u, 0.94, 1), open = ease(u, 0.12, 0.24);
    lids.forEach(([m, c]) => { if (c === 9) { m.position.y = FLOOR + 4.86 + open * 1.0; m.position.z = -open * 1.2; m.rotation.x = -open * 0.5; m.scale.setScalar(1 - 0.999 * ease(u, 0.22, 0.32) + 0.999 * away); } else { const s = ease(u, 0.6, 0.72) * (1 - away); m.scale.setScalar(Math.max(1e-3, s)); m.rotation.y = (1 - s) * 1.2; } });
    spots.forEach(([x, y, z, o], i) => { const q = clamp((u - 0.24 - o * 0.36) / 0.055), h = y + (1 - q * q) * 5.4; grains.put(i, x, h, z, q > 0 ? 1 - away : 0); }); grains.done(); g.rotation.y = Math.sin(u * TAU) * 0.12;
  } };
}

export function map() {
  const g = new THREE.Group(), list = zips.filter(z => z.a !== undefined), rest = zips.filter(z => z.a === undefined), K = 0.64, H = 5.4;
  g.add(disc(4.35, 0.12, FLOOR, ink()), flat(4.35, 0.03, FLOOR + 0.12, brass()));
  const none = city(rest, ink({ color: 0x1b222b }), () => 0, () => 0.05, K), old = city(list, steel(), () => 0, (z, t) => 0.04 + z.a * H * t, K), now = city(list, brass(), (z, t) => 0.04 + z.a * H * t, (z, t) => 0.041 + z.a * H * t + (z.b - z.a) * H * Math.max(0, t * 2 - 1), K);
  none.raise(1); [none, old, now].forEach(m => { m.position.y = FLOOR + 0.12; m.position.x = 0.3; m.position.z = -0.25; g.add(m); }); let last = -1;
  const s = { group: g, z: 13.4, lift: 5.4, mid: -1.35, small: 1.3, portal: V(1.2, -2.2, 0.4), pick: [now, old], list, chosen: -1, tags: [{ text: 'late in 2019', cls: 'steel', at: V(-0.9, -2.75, 3.4), show: on(0.2) }, { text: 'added by 2026', cls: 'brass', at: V(1.5, 0.95, -0.6), show: on(0.5) }], update(u) { const t = clamp(ease(u, 0.02, 0.3) * 0.5 + ease(u, 0.32, 0.6) * 0.5) * (1 - ease(u, 0.94, 1)); if (Math.abs(t - last) > 1e-4) { old.raise(Math.min(1, t * 2)); now.raise(t); now.visible = t > 0.5; last = t; } now.mark(s.chosen); old.mark(s.chosen); g.rotation.y = -0.25 + Math.sin(u * TAU) * 0.22; } };
  s.raise = t => { old.raise(1); now.raise(t); }; return s;
}

export function clock({ evidence }) {
  const g = new THREE.Group(), face = new THREE.Group(), [A, B] = evidence.hours, R = 1.55, S = 0.052, bars = many(48, new RoundedBoxGeometry(0.15, 1, 0.16, 3, 0.05), phys({ color: 0xffffff, metalness: 0.85, roughness: 0.28, clearcoat: 0.4 })), b = new THREE.Color(BRASS), s = new THREE.Color(STEEL);
  face.add(disc(3.55, 0.12, 0, ink()).rotateX(Math.PI / 2).translateY(-0.35), ring(3.55, 0.05, brass()), ring(R - 0.06, 0.025, brass()), ring(R + 10 * S, 0.006, steel()), ring(R + 20 * S, 0.006, steel()), ring(R + 30 * S, 0.006, steel()), bars);
  [[0, 0], [6, 6], [12, 12], [18, 18]].forEach(([h, t]) => { const a = Math.PI / 2 - (h + 0.5) / 24 * TAU; face.add(word(String(t), 0.42, bone(), V(Math.cos(a) * 1.08, Math.sin(a) * 1.08 - 0.15, 0))); });
  const hand = new THREE.Group(), lens = ball(0.46, glass({ thickness: 1.0, ior: 1.36 }), V(0, 2.35, 0.55)); lens.castShadow = false; hand.add(rod(0.03, 1.95, brass(), V(0, 0.93, 0.5)), lens); const hold = ring(0.48, 0.035, brass()); hold.position.set(0, 2.35, 0.55); hand.add(hold); face.add(hand, ball(0.13, brass(), V(0, 0, 0.45))); face.position.y = 0.55; g.add(face, disc(1.5, 0.2, FLOOR, ink()), flat(1.5, 0.025, FLOOR + 0.2, brass()));
  const spot = (h, r) => { const a = Math.PI / 2 - (h + 0.5) / 24 * TAU; return V(Math.cos(a) * r, 0.55 + Math.sin(a) * r, 0.3); };
  return { group: g, z: 13.6, lift: 0.4, mid: 0.25, small: 1.2, portal: V(0, 0.55, 0.4), tags: [{ text: 'midnight', cls: 'small', at: spot(0, 3.86), show: () => 0.9 }, { text: 'noon', cls: 'small', at: spot(12, 3.86), show: () => 0.9 }], update(u) {
    const f = wrap(u, 0.3); for (let h = 0; h < 24; h++) for (const k of [0, 1]) { const a = Math.PI / 2 - (h + 0.5 + (k ? 0.17 : -0.17)) / 24 * TAU, l = Math.max(0.02, (k ? B : A)[h] * S * f); bars.put(h * 2 + k, Math.cos(a) * (R + l / 2), Math.sin(a) * (R + l / 2), k * 0.05, [1, l, 1], k ? b : s, [0, 0, a - Math.PI / 2]); } bars.done(); hand.rotation.z = -u * TAU - 0.13; g.rotation.y = Math.sin(u * TAU) * 0.2;
  } };
}

function ambulance() {
  const g = new THREE.Group(), w = 1.02, side = [[-1.6, 0.3], [1.42, 0.3], [1.62, 0.42], [1.64, 0.78], [1.5, 0.93], [1.02, 1.03], [0.66, 1.6], [0.56, 1.66], [0.5, 1.9], [0.42, 1.96], [-1.54, 1.96], [-1.62, 1.88]], s = new THREE.Shape(side.map(([x, y]) => new THREE.Vector2(x, y)));
  const body = new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: true, bevelSize: 0.035, bevelThickness: 0.05, bevelSegments: 4 }); body.translate(0, 0, -w / 2); g.add(mesh(body, bone({ roughness: 0.25, clearcoat: 1 })));
  const pane = phys({ color: 0x0c1722, roughness: 0.06, metalness: 0.4, clearcoat: 1 }), poly = (pts, z, m, d = 0.02) => { const e = new THREE.ExtrudeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y))), { depth: d, bevelEnabled: false }); e.translate(0, 0, z); return mesh(e, m); };
  for (const z of [w / 2 + 0.045, -w / 2 - 0.065]) { g.add(poly([[0.42, 1.05], [0.95, 1.05], [0.62, 1.55], [0.42, 1.55]], z, pane), poly([[-1.35, 1.25], [-0.55, 1.25], [-0.55, 1.66], [-1.35, 1.66]], z, pane), poly([[-1.62, 0.78], [1.6, 0.78], [1.55, 0.92], [-1.62, 0.92]], z, brass()), poly([[-1.62, 0.7], [1.62, 0.7], [1.62, 0.74], [-1.62, 0.74]], z, steel())); for (const x of [0.36, -0.28]) g.add(poly([[x, 0.42], [x + 0.012, 0.42], [x + 0.012, 1.8], [x, 1.8]], z, ink())); }
  const shield = mesh(new THREE.BoxGeometry(0.02, 0.62, w - 0.12), pane, V(0.875, 1.31)); shield.rotation.z = 0.56; g.add(shield);
  for (const x of [-1.0, 1.02]) for (const z of [-0.47, 0.47]) { const t = mesh(new THREE.CylinderGeometry(0.31, 0.31, 0.2, 40), phys({ color: 0x0a0b0d, roughness: 0.7 }), V(x, 0.31, z)); t.rotation.x = Math.PI / 2; const h = mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.215, 30), steel({ color: 0x9fb0bf }), V(x, 0.31, z)); h.rotation.x = Math.PI / 2; g.add(t, h); }
  g.add(mesh(new RoundedBoxGeometry(0.22, 0.1, 0.82, 3, 0.04), phys({ color: 0x8fb3cf, roughness: 0.15, clearcoat: 1, transparent: false }), V(0.3, 2.03))); for (const z of [-0.36, 0.36]) g.add(mesh(new RoundedBoxGeometry(0.06, 0.14, 0.2, 3, 0.03), phys({ color: 0xfff1d2, emissive: 0xffd896, emissiveIntensity: 2.2 }), V(1.64, 0.62, z), false));
  return g;
}
export function road({ evidence }) {
  const g = new THREE.Group(), T = evidence.stages, keys = ['disp', 'chute', 'drive'], mats = [steel(), bone(), sand()], L = 8.6, lanes = [0, 1].map(k => {
    const z = k ? 1.05 : -1.55, slab = mesh(new RoundedBoxGeometry(L, 0.16, 1.7, 4, 0.05), ink({ roughness: 0.4 }), V(0, FLOOR + 0.08, z)), dash = many(14, new THREE.BoxGeometry(0.34, 0.012, 0.05), bone()); for (let i = 0; i < 14; i++) dash.put(i, -4 + i * 0.615, FLOOR + 0.17, z - 0.62); dash.done();
    const v = ambulance(); v.scale.setScalar(0.92); v.position.set(-2.55, FLOOR + 0.16, z - 0.02); g.add(slab, dash, v);
    const bars = keys.map((n, i) => { const m = mesh(new RoundedBoxGeometry(1, 0.11, 0.16, 2, 0.03), mats[i], V(0, FLOOR + 0.2, z + 0.72)); g.add(m); return [m, keys.slice(0, i).reduce((a, q) => a + T[q].mean[k], 0), T[n].mean[k]]; });
    const total = keys.reduce((a, q) => a + T[q].mean[k], 0), sign = word(Math.round(evidence.years.find(r => r[0] === [2019, 2026][k]).slice(1, 4).reduce((a, b) => a + b)) + ' s', 0.74, k ? brass({ emissive: 0x4a3008 }) : steel({ emissive: 0x16324a }), V(k ? -0.75 : -2.75, FLOOR + 0.3, z - 0.15)); g.add(sign); return { v, bars, total, wait: T.disp.mean[k] + T.chute.mean[k], sign, z };
  });
  for (const x of [3.98]) g.add(rod(0.05, 2.9, brass(), V(x, FLOOR + 1.45, -2.5)), rod(0.05, 2.9, brass(), V(x, FLOOR + 1.45, 2.05)), (() => { const m = rod(0.05, 4.55, brass(), V(x, FLOOR + 2.9, -0.22)); m.rotation.x = Math.PI / 2; return m; })());
  return { group: g, z: 13.6, lift: 2.5, mid: -1.0, small: 1.32, portal: V(2.4, -1.9, 1.05), tags: [{ text: '2019', cls: 'steel', at: V(-3.0, -0.55, -1.6), show: () => 1 }, { text: '2026', cls: 'brass', at: V(-3.5, -3.28, 2.0), show: () => 1 }], update(u) {
    const now = clamp((u - 0.05) / 0.66) * 425; lanes.forEach(l => { const q = clamp((now - l.wait) / (l.total - l.wait)), e = q * (1.12 - 0.12 * q * q); l.v.position.x = -2.55 + Math.min(1, e) * 4.95; l.bars.forEach(([m, a, w]) => { const d = clamp((now - a) / w) * w / 400 * (L - 0.4); m.scale.x = Math.max(1e-3, d); m.position.x = -L / 2 + 0.2 + a / 400 * (L - 0.4) + d / 2; m.visible = d > 0.01; }); const s = ease(now, l.total, l.total + 26) * (1 - ease(u, 0.94, 1)); l.sign.scale.setScalar(Math.max(1e-3, s)); l.sign.visible = s > 0.02; l.sign.rotation.y = (1 - s) * -1; }); g.rotation.y = 0.2 + Math.sin(u * TAU) * 0.07;
  } };
}

const holo = (colour, base, rim) => { const f = fade; return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { colour: { value: new THREE.Color(colour) }, base: { value: base }, rim: { value: rim }, u: { value: 0 }, fade: f },
  vertexShader: 'varying vec3 n, e, w; void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.0); n = normalize(normalMatrix * normal); e = -mv.xyz; w = (modelMatrix * vec4(position, 1.0)).xyz; gl_Position = projectionMatrix * mv; }',
  fragmentShader: `uniform vec3 colour; uniform float base, rim, u, fade; varying vec3 n, e, w; void main(){ if (w.y < -2.99) discard; float f = pow(1.0 - abs(dot(normalize(n), normalize(e))), 2.1), line = smoothstep(0.86, 1.0, sin(w.y * 34.0)) * 0.10, scan = exp(-pow((w.y + 3.2 - u * 7.0) * 2.2, 2.0)); gl_FragColor = vec4(colour * (base + rim * f + line + scan * 0.28 * (f + 0.15)) * fade * smoothstep(-3.0, -2.2, w.y), 1.0); }` }); };
function organ(height, look) {
  const m = heartModel.clone(true), h = new THREE.Group(), box = new THREE.Box3().setFromObject(m), size = box.getSize(V(0, 0)), mid = box.getCenter(V(0, 0));
  m.traverse(o => { if (o.isMesh) { const n = o.name + ' ' + (o.parent?.name || ''); o.material = look(n); o.castShadow = o.receiveShadow = true; } }); m.position.sub(mid); h.add(m); h.scale.setScalar(height / size.y); return h;
}
const flesh = () => { const a = phys({ color: 0x5a2420, roughness: 0.46, clearcoat: 0.6, clearcoatRoughness: 0.3, emissive: 0x140504, emissiveIntensity: 0.8 }), b = phys({ color: 0x7a4438, roughness: 0.5, clearcoat: 0.5 }), c = brass(), d = steel({ metalness: 0.25, color: 0x7d9db8 }); return n => /ventricle|chamber/i.test(n) ? a : /atrium/i.test(n) ? b : /valve/i.test(n) ? c : /vein|cava|pulmonary/i.test(n) ? d : b; };
export function chest() {
  const g = new THREE.Group(), look = holo(0x6f9fca, 0.02, 0.62), box = new THREE.Box3().setFromObject(skin), size = box.getSize(V(0, 0)), k = 15.5 / size.y, body = new THREE.Group(), mid = box.getCenter(V(0, 0)); skin.traverse(o => { if (o.isMesh) o.material = look; }); body.add(skin); body.scale.setScalar(k); body.position.set(-mid.x * k, -(box.max.y - size.y * 0.262) * k + 0.1, -mid.z * k); g.add(body);
  const h = organ(1.25, flesh()); h.position.set(0.22, 0.1, 0.25); g.add(h); const halo = [ring(1.15, 0.016, brass()), ring(1.3, 0.006, steel())]; halo.forEach(r => { r.position.copy(h.position); g.add(r); });
  const t = many(60, new THREE.BoxGeometry(0.012, 0.1, 0.012), brass()); for (let i = 0; i < 60; i++) { const a = i / 60 * TAU; t.put(i, Math.cos(a) * 1.22, Math.sin(a) * 1.22, 0, i % 5 ? 0.6 : 1.3, null, [0, 0, a - Math.PI / 2]); } t.done(); t.position.copy(h.position); g.add(t);
  return { group: g, z: 13, lift: 0.2, mid: 0, small: 1.1, portal: h.position.clone(), tags: [], update(u) { look.uniforms.u.value = u; h.rotation.y = -0.3 + Math.sin(u * TAU) * 0.3; body.rotation.y = 0; g.rotation.y = Math.sin(u * TAU) * 0.22; t.rotation.z = -u * TAU / 5; } };
}
export function heart({ evidence }) {
  const g = new THREE.Group(), h = organ(3.5, flesh()), beads = many(1000, new THREE.SphereGeometry(0.052, 14, 10), phys({ color: 0xffffff, roughness: 0.3, metalness: 0.5, clearcoat: 0.6, emissive: 0x15100a })), dim = new THREE.Color(0x4a5f73), lit = new THREE.Color(0xf2bd62), cold = new THREE.Color(0x6fa6d6), c = new THREE.Color(), [lo, hi] = evidence.model.at10.map(Math.round); h.position.y = 0.65; g.add(h, beads, disc(4.0, 0.1, FLOOR, ink()), flat(4.0, 0.025, FLOOR + 0.1, brass()));
  // Ten rings of one hundred. The hundred who would live sit in the front, where the camera can count them.
  const cell = Array.from({ length: 1000 }, (_, i) => { const r = Math.floor(i / 100), a = (i % 100 + (r % 2) / 2) / 100 * TAU; return [Math.sin(a) * (2.05 + r * 0.195), Math.cos(a) * (2.05 + r * 0.195)]; }), front = [...cell.keys()].sort((a, b) => Math.hypot(cell[a][0] / 1.55, cell[a][1] - 3.35) - Math.hypot(cell[b][0] / 1.55, cell[b][1] - 3.35)).slice(0, 100), rank = new Map(front.map((i, k) => [i, 99 - k]));
  return { group: g, z: 14, lift: 2.8, mid: -1.0, small: 1.18, portal: V(0, 0.6, 0.6), tags: [{ text: 'a model, not an observation', cls: 'small', at: V(0, FLOOR + 0.35, 0.9), show: on(0.3) }], update(u) {
    h.rotation.y = -0.4 + Math.sin(u * TAU) * 0.35; const a = ease(u, 0.06, 0.3), b = ease(u, 0.42, 0.56), d = ease(u, 0.6, 0.76), out = 1 - ease(u, 0.94, 1);
    for (let i = 0; i < 1000; i++) { const k = rank.get(i); c.copy(dim); let up = 0; if (k !== undefined) { c.lerp(lit, a * out); const gone = k < lo ? b : k < hi ? d : 0; c.lerp(cold, gone * out); up = a * out * 0.14 * (1 - gone); } beads.put(i, cell[i][0], FLOOR + 0.16 + up, cell[i][1], k === undefined ? 0.8 : 1 + 0.35 * a * out, c); } beads.done();
  } };
}
export function atp({ evidence }) {
  const g = new THREE.Group(), m = new THREE.Group(), { atoms, bonds } = evidence.atp, use = atoms.map((a, i) => ({ i, e: a[3], p: V(a[2], a[0], a[1]).multiplyScalar(0.41) })).filter(a => a.e !== 'H'), mid = use.reduce((s, a) => s.add(a.p), V(0, 0)).divideScalar(use.length), look = { P: brass({ roughness: 0.18 }), O: steel({ metalness: 0.3 }), N: phys({ color: 0x27455f, roughness: 0.25, clearcoat: 1 }), C: bone() }, size = { P: 0.4, O: 0.27, N: 0.28, C: 0.29 }, node = new Map(), free = [];
  use.forEach(a => { a.p.sub(mid); a.home = a.p.clone(); const b = ball(size[a.e], look[a.e], a.p); m.add(b); node.set(a.i, a); a.mesh = b; if (a.i < 4) free.push(a); }); const away = node.get(0).home.clone().sub(node.get(7).home).normalize(), up = V(0, 1, 0), links = bonds.filter(([a, b]) => node.has(a) && node.has(b)).map(([a, b]) => { const r = rod(0.075, 1, bone({ color: 0x9aa3ab, metalness: 0.4 })); m.add(r); return [r, node.get(a), node.get(b), (a < 4) !== (b < 4)]; }); m.position.set(0.55, 0.35, 0); m.rotation.z = 0.12; g.add(m, disc(2.6, 0.14, FLOOR, ink()), flat(2.6, 0.025, FLOOR + 0.14, brass()));
  const lens = ball(0.62, glass({ thickness: 0.8, ior: 1.2 }), null, false); m.add(lens);
  return { group: g, z: 13.2, lift: 0.4, mid: -0.1, small: 1.42, portal: V(0, 0.4), tags: [{ text: 'a drawing, not data', cls: 'small', at: V(0, FLOOR - 0.15, 2.8), show: () => 0.85 }], update(u) {
    const s = ease(u, 0.3, 0.62) * (1 - ease(u, 0.9, 1)); free.forEach(a => { a.mesh.position.copy(a.home).addScaledVector(away, s * 0.95); }); lens.position.copy(node.get(0).mesh.position); lens.scale.setScalar(0.8 + 0.55 * s);
    links.forEach(([r, a, b, cut]) => { const p = a.mesh.position, q = b.mesh.position, l = p.distanceTo(q); r.position.copy(p).add(q).multiplyScalar(0.5); r.quaternion.setFromUnitVectors(up, q.clone().sub(p).normalize()); r.scale.set(cut ? 1 - 0.999 * clamp(s * 3) : 1, l, cut ? 1 - 0.999 * clamp(s * 3) : 1); }); m.rotation.y = Math.sin(u * TAU) * 0.35; m.rotation.x = u * TAU;
  } };
}
export function next() {
  const g = new THREE.Group(), glassy = ['Oct', 'Nov', 'Dec'].map((n, i) => { const h = hourglass(40), x = (i - 1) * 2.65; h.scale.setScalar(0.76); h.position.set(x, -0.9, 0); const w = word(n, 0.42, brass({ emissive: 0x5a3a0c }), V(x, FLOOR + 0.1, 1.55)), stop = rod(0.055, 1.5, steel(), V(x, -0.9, 0.3)); stop.rotation.x = Math.PI / 2; g.add(h, w, stop, disc(1.32, 0.24, FLOOR, ink()).translateX(x), flat(1.32, 0.025, FLOOR + 0.22, brass()).translateX(x)); h.pour(1, 0, 0); return h; });
  return { group: g, z: 13.8, lift: 0.8, mid: -0.7, small: 1.28, portal: V(0, 0), tags: [], update(u) { glassy.forEach((h, i) => { h.rotation.y = u * TAU / 4; }); g.rotation.y = Math.sin(u * TAU) * 0.13; } };
}
