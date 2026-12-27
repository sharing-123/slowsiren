import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const $ = s => document.querySelector(s), E = await fetch('evidence.json').then(r => r.json()), n = x => x.toLocaleString('en'), f1 = x => Math.abs(x).toFixed(1), pc = x => (100 * x).toFixed(0) + '%';
const last = E.years.at(-1), span = v => `${v[1].toFixed(1)} to ${v[2].toFixed(1)}`.replace(/-/g, '−');
const CHAPTERS = [
  { id: 'hour', name: 'The minute', seconds: 9, html: `<h1>Slow <em>Siren</em></h1><p>When a heart stops, help is counted in minutes. In New York City the mean wait for an ambulance grew by ${Math.round(E.ny.added[0])} seconds between 2019 and 2026. We went looking for where that minute was lost.</p>` },
  { id: 'years', name: 'The years', seconds: 8, html: `<h2>It did not happen <em>overnight</em></h2><p>Each tube holds the mean response to a recognised cardiac arrest, from January to September. Blue is the time to assign a crew, white the time to leave, and sand the drive.</p>` },
  { id: 'cities', name: 'The cities', seconds: 9, html: `<h2>One grain for each added <em>second</em></h2><p>Los Angeles slowed as New York did. Cincinnati did not. The two comparison cities were sealed until our questions were registered, and then opened once.</p>` },
  { id: 'map', name: 'The map', seconds: 9, html: `<h2>Every neighbourhood got <em>worse</em></h2><p>Height is the share of arrests reached after more than 8 minutes. It rose in all ${E.zip.n} ZIP codes with enough calls.</p><form><input id="find" placeholder="Type a ZIP code, such as 11201" aria-label="Find a ZIP code" inputmode="numeric" autocomplete="off" maxlength="5"><output></output></form>` },
  { id: 'clock', name: 'The hours', seconds: 9, html: `<h2>Even when the streets are <em>empty</em></h2><p>Late arrivals rose by ${f1(E.afternoon[0])} points in the afternoon. After midnight, with little traffic to blame, they still rose by ${f1(E.night[0])}.</p>` },
  { id: 'road', name: 'The road', seconds: 9, html: `<h2>The minute was lost while <em>driving</em></h2><p>Crews were sent ${Math.round(E.stages.disp.added[0])} seconds later and left as fast as ever. The drive took ${Math.round(E.stages.drive.added[0])} seconds more. Slower streets or more distant ambulances could both explain it, and public data cannot tell them apart.</p>` },
  { id: 'chest', name: 'The patient', seconds: 8, html: `<h2>Somebody is <em>waiting</em></h2><p>In 2019 about one arrest in ten waited more than 8 minutes for an ambulance. In 2026 it was one in four. Fire crews may come sooner, and these records do not show them.</p>` },
  { id: 'heart', name: 'The odds', seconds: 9, html: `<h2>What a minute might <em>cost</em></h2><p>Picture 1,000 treated patients of whom 100 would live. If earlier studies hold here, the longer wait would take between ${Math.round(E.model.at10[0])} and ${Math.round(E.model.at10[1])} of them. We did not measure survival.</p>` },
  { id: 'atp', name: 'The molecule', seconds: 8, html: `<h2>A cell pays in <em>phosphate</em></h2><p>ATP gives up its last phosphate to power the cell. Once the blood stands still the heart spends ATP faster than it can be restored, and this is why a minute matters.</p>` },
  { id: 'next', name: 'The test ahead', seconds: 8, html: `<h2>Our next answer is already <em>written</em></h2><p>New York has not yet published the last three months of 2026. We registered a forecast that late arrivals will stay more than 5 points above 2019. Anyone can check it.</p><p class="links"><a href="https://github.com/sharing-123/slowsiren">Code and results</a> <a href="https://osf.io/hmsvr">Registration</a></p>` },
];
const capture = location.search.includes('capture');
const plain = () => { document.body.className = 'plain'; $('#panel').innerHTML = CHAPTERS.map(c => `<section>${c.html}</section>`).join(''); };
let renderer;
if (!document.createElement('canvas').getContext('webgl2')) plain(); else try { renderer = new THREE.WebGLRenderer({ canvas: $('#gl'), antialias: false, preserveDrawingBuffer: capture, powerPreference: 'high-performance' }); } catch { plain(); }
if (renderer) await start();
window.ready = true;

async function start() {
  const build = await import('./scenes.js'), { ease } = build;
  await Promise.all(['500 40px "Bodoni Moda"', 'italic 500 40px "Bodoni Moda"', '500 20px Figtree'].map(f => document.fonts.load(f)));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(31, 1, 0.5, 200), day = { value: 0 };
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.03).texture; scene.environmentIntensity = 0.5;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(90, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { day }, vertexShader: 'varying vec3 p; void main(){ p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `uniform float day; varying vec3 p; float n(vec2 q){ return fract(sin(dot(q, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){ float h = p.y + 0.04, a = p.x; vec3 c = vec3(0.0030, 0.0036, 0.0046) + vec3(0.020, 0.034, 0.050) * exp(-h * h * 22.0) * (0.35 + 0.65 * exp(-a * a * 5.0)) + vec3(0.050, 0.030, 0.011) * exp(-h * h * 220.0) * exp(-a * a * 14.0); c = mix(c, vec3(0.80, 0.77, 0.70) - 0.10 * h, day);
        gl_FragColor = vec4(c + (n(gl_FragCoord.xy) - 0.5) * 0.004, 1.0); }` })); scene.add(sky);
  const key = new THREE.SpotLight(0xffe4bd, 620, 40, 0.6, 0.85), rim = new THREE.SpotLight(0x7fb0dd, 460, 40, 0.9, 1), fill = new THREE.PointLight(0xc9d8e6, 26, 30); key.position.set(5.5, 10, 7.5); rim.position.set(-8, 4.5, -7); fill.position.set(-6, 2, 8); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 9; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02; key.shadow.camera.near = 4; key.shadow.camera.far = 26; scene.add(key, rim, fill, key.target, rim.target);

  // A polished floor. The mirror is softened and dimmed, and a second sheet carries the soft shadows.
  const mirror = new Reflector(new THREE.PlaneGeometry(200, 90), { textureWidth: 1280, textureHeight: 640, clipBias: 0.002, multisample: 4 });
  mirror.material.uniforms.day = day; mirror.material.vertexShader = 'uniform mat4 textureMatrix; varying vec4 q; void main(){ q = textureMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
  mirror.material.fragmentShader = `uniform vec3 color; uniform float day; uniform sampler2D tDiffuse; varying vec4 q; void main(){ vec2 a = q.xy / q.w; vec3 c = vec3(0.0); float w = 0.0; for (int i = -3; i <= 3; i++) for (int j = -1; j <= 1; j++) { float k = exp(-float(i * i) * 0.18); c += texture2D(tDiffuse, a + vec2(float(j) * 0.0012, float(i) * 0.003)).rgb * k; w += k; } gl_FragColor = vec4(mix(c / w * 0.36 + vec3(0.0028, 0.0034, 0.0044), c / w * 0.55 + vec3(0.30, 0.285, 0.26), day), 1.0 - smoothstep(14.0, 40.0, q.w)); }`;
  mirror.material.transparent = true; mirror.rotation.x = -Math.PI / 2; mirror.position.y = -3.01; scene.add(mirror);
  // Reflector assumes a centred picture. Ours is shifted beside the text, and a mirror image has to shift the other way.
  const reflect = mirror.onBeforeRender; mirror.onBeforeRender = (r, s, c) => { c.projectionMatrix.elements[8] *= -1; reflect(r, s, c); c.projectionMatrix.elements[8] *= -1; };
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(200, 90), new THREE.ShadowMaterial({ opacity: 0.5 })); shade.rotation.x = -Math.PI / 2; shade.position.y = -3; shade.receiveShadow = true; scene.add(shade);
  const glow = (() => { const c = Object.assign(document.createElement('canvas'), { width: 128, height: 128 }), x = c.getContext('2d'), r = x.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, '#ffffffb0'); r.addColorStop(0.78, '#ffffff70'); r.addColorStop(0.9, '#ffffff30'); r.addColorStop(1, '#ffffff00'); x.fillStyle = r; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })(), random = i => { const x = Math.sin(i * 91.7) * 43758.5; return x - Math.floor(x); }, lamps = new THREE.Group(); scene.add(lamps);
  for (let i = 0; i < 70; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: [0xb98a45, 0x4d7ba3, 0x8d9aa8][i % 3], transparent: true, opacity: 0.05 + 0.11 * random(i + 9), depthWrite: false, blending: THREE.AdditiveBlending })); s.position.set(-22 + random(i) * 44, -1.6 + random(i + 3) * 10, -15 - random(i + 5) * 9); s.scale.setScalar(0.5 + random(i + 7) * 1.7); lamps.add(s); }

  // The lens. Depth of field from the depth buffer, a trace of dispersion at the rim, and a vignette.
  class Lens extends Pass {
    constructor() { super(); this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
      this.material = new THREE.ShaderMaterial({ uniforms: { t: { value: this.rt.texture }, d: { value: this.rt.depthTexture }, px: { value: new THREE.Vector2() }, focus: { value: 13 }, open: { value: 1 }, near: { value: 0.5 }, far: { value: 200 }, day }, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
        fragmentShader: `uniform sampler2D t, d; uniform vec2 px; uniform float focus, open, near, far, day; varying vec2 v; float z(vec2 p){ float n = texture2D(d, p).x * 2.0 - 1.0; return 2.0 * near * far / (far + near - n * (far - near)); }
          float blur(float a){ return min(1.0, max(0.0, abs(a - focus) - 2.4) / a * open * 1.5); }
          void main(){ float me = z(v), b = blur(me); vec3 s = texture2D(t, v).rgb; float w = 1.0; for (int i = 1; i < 34; i++) { float r = sqrt(float(i) / 34.0), a = float(i) * 2.399963; vec2 p = v + vec2(cos(a), sin(a)) * r * px * 15.0; float o = blur(z(p)), k = smoothstep(r - 0.12, r + 0.12, z(p) < me ? o : min(o, b)); s += min(texture2D(t, p).rgb, vec3(6.0)) * k; w += k; } s /= w;
            vec2 c = v - 0.5; float e = dot(c, c); vec2 off = c * e * 0.007; s.r = mix(s.r, texture2D(t, v + off).r, 1.0 - b); s.b = mix(s.b, texture2D(t, v - off).b, 1.0 - b); gl_FragColor = vec4(s * (1.0 - e * mix(0.75, 0.22, day)), 1.0); }` }); this.quad = new FullScreenQuad(this.material); }
    setSize(w, h) { this.rt.setSize(w, h); const k = h / 900; this.material.uniforms.px.value.set(k / w, k / h); }
    render(r, write) { r.setRenderTarget(this.rt); r.render(scene, camera); r.setRenderTarget(this.renderToScreen ? null : write); this.quad.render(r); }
  }
  const lens = new Lens(), composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType })), bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.2, 0.6, 0.95); composer.addPass(lens); composer.addPass(bloom); composer.addPass(new OutputPass());
  const small = () => innerWidth <= 820; function size() { const r = Math.min(devicePixelRatio, small() ? 1.5 : 2); renderer.setPixelRatio(r); composer.setPixelRatio(r); renderer.setSize(innerWidth, innerHeight, false); composer.setSize(innerWidth, innerHeight); } addEventListener('resize', size); size();

  const stands = CHAPTERS.map(c => { const fade = build.begin(), s = build[c.id]({ evidence: E }); s.fade = fade; s.cast = []; s.group.traverse(o => o.castShadow && s.cast.push(o)); scene.add(s.group); return s; }), box = $('#tags'), v = new THREE.Vector3(), eye = new THREE.Vector3(), goal = new THREE.Vector3(), pointer = { x: 0, y: 0 };
  stands.forEach(s => { s.nodes = s.tags.map(t => { const d = document.createElement('div'); d.textContent = t.text; d.className = 't ' + (t.cls || ''); return box.appendChild(d); }); });
  const pose = i => { const s = stands[i], far = small() ? 1.72 : Math.max(1, 1.9 / (innerWidth / innerHeight)); return { eye: new THREE.Vector3(0, (s.lift || 0) * (small() ? 1.7 : 1) + 0.5, s.z * 1.14 * far * (small() ? s.small : 1)), goal: new THREE.Vector3(0, s.mid || 0, 0), side: i % 2 ? -0.215 : 0.215 }; };
  const place = (s, show, scale, pos) => { s.group.visible = show > 0.002; s.fade.value = show; s.group.scale.setScalar(scale); s.group.position.copy(pos); const cast = show > 0.6; if (s.casts !== cast) { s.casts = cast; s.cast.forEach(o => { o.castShadow = cast; }); } };
  // `s` is the depth of the dive. At a whole number a scene fills the view. In between, one point of it opens into the next.
  function draw(s, us, label = 1, side) {
    const i = Math.min(stands.length - 1, Math.floor(s)), k = Math.min(stands.length - 1, i + 1), f = s - i, e = ease(f, 0, 0.9), a = pose(i), b = pose(k), w = innerWidth, h = innerHeight;
    stands.forEach((q, j) => { if (j !== i && j !== k) q.group.visible = false; });
    const p = stands[i].portal, grow = 7 ** f; place(stands[i], 1 - ease(f, 0.3, 0.66), grow, v.copy(p).multiplyScalar(1 - e - grow)); if (f === 0) stands[i].group.position.set(0, 0, 0); if (k !== i) place(stands[k], ease(f, 0.36, 0.74), 7 ** (f - 1), v.copy(p).multiplyScalar(1 - e)); if (f > 0) stands[i].group.position.copy(p).multiplyScalar(1 - e).addScaledVector(p, -grow).addScaledVector(p, e * 0);
    [i, k].forEach(j => stands[j].group.visible && stands[j].update(us[j]));
    eye.lerpVectors(a.eye, b.eye, e); goal.lerpVectors(a.goal, b.goal, e); const u = us[f > 0.5 ? k : i]; eye.x += Math.sin(u * 6.2832) * 0.3 + pointer.x * 0.9; eye.y += pointer.y * 0.45;
    const shift = small() ? 0 : side ?? THREE.MathUtils.lerp(a.side, b.side, e); camera.aspect = w / h; camera.position.copy(eye); camera.lookAt(goal); camera.setViewOffset(w, h, -shift * w, small() ? h * 0.19 : 0, w, h); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    lens.material.uniforms.focus.value = eye.distanceTo(goal); lens.material.uniforms.open.value = 1 + 2.2 * Math.sin(Math.min(1, f) * Math.PI);
    stands.forEach((stand, j) => { const near = label * (1 - ease(Math.abs(j - s), 0.02, 0.14)); stand.group.updateWorldMatrix(true, false); stand.tags.forEach((t, m) => { const o = near * t.show(us[j]), node = stand.nodes[m]; node.style.opacity = o; if (o > 0) { v.copy(t.at).applyMatrix4(stand.group.matrixWorld).project(camera); const half = node.offsetWidth / 2 + 16; node.style.transform = `translate(${Math.min(w - half, Math.max(half, (v.x + 1) / 2 * w)).toFixed(1)}px, ${Math.min(h - 30, Math.max(60, (1 - v.y) / 2 * h)).toFixed(1)}px) translate(-50%, -50%)`; } }); });
    composer.render();
  }
  const panel = $('#panel'); let shown = '';
  const write = (html, cls, opacity = 1) => { if (html !== shown) { panel.innerHTML = html; shown = html; } panel.className = cls; panel.style.opacity = opacity; panel.inert = opacity < 0.3; $('footer').hidden = !/waiting|cost/.test(html); $('footer').className = cls; };
  const travel = (s, us) => { const i = Math.round(s); draw(s, us); write(CHAPTERS[i].html, i % 2 ? 'right' : 'left', 1 - ease(Math.abs(s - i), 0.04, 0.26)); };
  // Linger at each scene, then dive on.
  const pace = t => { const x = t * (CHAPTERS.length - 1), i = Math.floor(x); return i + ease(x - i, 0.34, 1); }, wide = ids => { const at = Object.fromEntries(ids.map(([id, x, y, k]) => [id, { x, y, k }])); return u => stands.forEach((s, i) => { const q = at[CHAPTERS[i].id]; if (!q) return place(s, 0, 1, v.set(0, 0, 0)); place(s, 1, q.k, v.set(q.x, -3 + 3 * q.k, q.y)); s.update(u[i]); }); };
  const reader = stands[3];
  window.shot = {
    chapters: CHAPTERS.map(({ id, seconds }) => ({ id, seconds })),
    clip(id, u) { travel(CHAPTERS.findIndex(c => c.id === id), CHAPTERS.map(() => u)); },
    // A hand on the page, for the recording. The pointer walks over the map and the page answers as it does for a reader.
    touch(u) { const x = innerWidth * (0.3 + 0.13 * Math.sin(u * 6.2832)), y = innerHeight * (0.61 + 0.07 * Math.sin(u * 12.566)); travel(3, CHAPTERS.map(() => 0.8 + 0.08 * Math.sin(u * 6.2832))); point(x, y); travel(3, CHAPTERS.map(() => 0.8 + 0.08 * Math.sin(u * 6.2832))); const c = $('#hand'); c.hidden = false; c.style.transform = `translate(${x}px, ${y}px)`; },
    journey(t) { const x = t * (CHAPTERS.length - 1) * 1.04; travel(pace(Math.min(1, t * 1.04)), CHAPTERS.map((_, i) => Math.min(0.9, Math.max(0.02, 0.7 + (x - i) * 0.42)))); },
    banner(u, light = 0) {
      document.body.className = light ? 'banner day' : 'banner'; day.value = light; scene.environmentIntensity = light ? 0.95 : 0.5; shade.material.opacity = light ? 0.28 : 0.5; lamps.visible = !light; bloom.strength = light ? 0 : 0.2;
      const show = wide([['years', -7.6, -1.5, 0.95], ['hour', 0, 0, 1], ['road', 7.35, -1.4, 0.86]]), w = innerWidth, h = innerHeight; show(CHAPTERS.map(c => c.id === 'hour' ? u : c.id === 'road' ? 0.1 + 0.8 * (0.5 - 0.5 * Math.cos(u * 6.2832)) : 0.7)); camera.fov = 25; camera.aspect = w / h; camera.position.set(Math.sin(u * 6.2832) * 0.6, 2.2, 20.5); camera.lookAt(0, -1.35, 0); camera.clearViewOffset(); camera.updateProjectionMatrix(); lens.material.uniforms.focus.value = 19.5; lens.material.uniforms.open.value = 1.2; stands.forEach(s => s.nodes.forEach(d => { d.style.opacity = 0; })); composer.render();
      write('<h1>Slow <em>Siren</em></h1><p>Where the ambulance lost its minute</p>', '');
    },
  };
  const tip = $('#tip'), ray = new THREE.Raycaster(), spot = new THREE.Vector2(), describe = z => `<b>${z.z}</b> <span class="steel">${pc(z.a)} late in 2019</span> <span class="brass">${pc(z.b)} in 2026</span>`;
  function point(x, y) { spot.set(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2); ray.setFromCamera(spot, camera); const hit = ray.intersectObjects(reader.pick)[0]; tip.hidden = !hit; reader.chosen = hit ? hit.object.owner[hit.faceIndex] : -1; if (hit) { tip.innerHTML = describe(reader.list[reader.chosen]); tip.style.transform = `translate(${Math.min(x + 20, innerWidth - tip.offsetWidth - 14)}px, ${Math.min(y + 20, innerHeight - 60)}px)`; } }
  if (capture) return;
  $('#scroll').style.height = CHAPTERS.length * 170 + 'vh';
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches, want = { x: 0, y: 0 }; let at = 0, over = 0;
  addEventListener('pointermove', e => { if (!still) { want.x = e.clientX / innerWidth * 2 - 1; want.y = 1 - e.clientY / innerHeight * 2; } if (Math.round(at) !== 3) { tip.hidden = true; return; } if (e.timeStamp - over < 60 || panel.contains(e.target)) return; over = e.timeStamp; point(e.clientX, e.clientY); });
  panel.addEventListener('input', e => { const i = reader.list.findIndex(z => z.z === e.target.value.trim()); reader.chosen = i; panel.querySelector('output').innerHTML = i >= 0 ? describe(reader.list[i]) : e.target.value.trim().length === 5 ? 'This ZIP code had fewer than 20 calls in one of the years.' : ''; }); panel.addEventListener('submit', e => e.preventDefault());
  const depth = () => document.documentElement.scrollHeight - innerHeight, rail = $('#rail'), stops = CHAPTERS.map((c, i) => { const b = document.createElement('button'); b.innerHTML = `<i></i><span>${c.name}</span>`; b.onclick = () => scrollTo({ top: Math.min(1, (i + 0.1) / (CHAPTERS.length - 1)) * depth(), behavior: still ? 'auto' : 'smooth' }); return rail.appendChild(b); });
  setInterval(() => stops.forEach((b, i) => b.classList.toggle('on', i === Math.round(at))), 150); let drawn = '';
  const tick = now => {
    const to = pace(scrollY / Math.max(1, depth())); at += (to - at) * (still ? 1 : 0.09); if (Math.abs(to - at) < 1e-4) at = to; pointer.x += (want.x - pointer.x) * 0.05; pointer.y += (want.y - pointer.y) * 0.05;
    if (still) { const i = Math.round(at), k = `${i} ${reader.chosen} ${innerWidth} ${innerHeight}`; if (k !== drawn) { drawn = k; travel(i, CHAPTERS.map(() => 0.78)); } } else travel(at, CHAPTERS.map((c, j) => j === 3 && (reader.chosen >= 0 || document.activeElement?.id === 'find') ? 0.8 : now / 1000 / c.seconds / 1.25 % 1)); requestAnimationFrame(tick);
  }; requestAnimationFrame(tick);
}
