import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

const W = 1920, H = 1080;
const DURATION = 36;
const params = new URLSearchParams(location.search);
const BARE = params.get('bare') === '1'; // sin HUD: para stills de documentación
const statusEl = document.getElementById('status');
const out = document.getElementById('out');
const octx = out.getContext('2d');

// ---------- renderer ----------
const glCanvas = document.getElementById('gl');
const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x05070a, 0.0016);

const camera = new THREE.PerspectiveCamera(28, W / H, 1, 4000);

// background sphere with a soft vertical gradient
{
  const c = document.createElement('canvas'); c.width = 8; c.height = 512;
  const g = c.getContext('2d').createLinearGradient(0, 0, 0, 512);
  g.addColorStop(0.0, '#0b1219');
  g.addColorStop(0.45, '#070b10');
  g.addColorStop(1.0, '#030507');
  const ctx = c.getContext('2d'); ctx.fillStyle = g; ctx.fillRect(0, 0, 8, 512);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2600, 32, 32), new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, fog: false }));
  scene.add(sky);
}

// floor grid
{
  const grid = new THREE.GridHelper(2400, 60, 0x1b2733, 0x121a22);
  grid.position.y = -95;
  grid.material.transparent = true; grid.material.opacity = 0.5;
  scene.add(grid);
}

// environment + lights
{
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.62;
}
const keyLight = new THREE.DirectionalLight(0xffffff, 1.55); keyLight.position.set(120, 190, 140); scene.add(keyLight);
const rimA = new THREE.DirectionalLight(0xff6a1a, 1.0); rimA.position.set(-160, 60, -120); scene.add(rimA);
const rimB = new THREE.DirectionalLight(0x6f9fc4, 0.8); rimB.position.set(60, -40, 190); scene.add(rimB);
scene.add(new THREE.HemisphereLight(0x2b3a4a, 0x05070a, 0.45));

// post
const composer = new EffectComposer(renderer);
composer.setSize(W, H);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.45, 0.35, 1.0);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ---------- model ----------
const device = new THREE.Group();
device.rotation.x = -Math.PI / 2;
device.position.y = -1;
scene.add(device);

const MAT = {
  base: new THREE.MeshStandardMaterial({ color: 0x3f4448, roughness: 0.5, metalness: 0.25 }),
  lid: new THREE.MeshStandardMaterial({ color: 0xa9aeb3, roughness: 0.56, metalness: 0.04 }),
  cradle: new THREE.MeshStandardMaterial({ color: 0xe8761c, roughness: 0.48, metalness: 0.1 }),
  cell: new THREE.MeshStandardMaterial({ color: 0x7fa6c6, roughness: 0.34, metalness: 0.55 }),
  steel: new THREE.MeshStandardMaterial({ color: 0xaeb6be, roughness: 0.34, metalness: 0.85 }),
  board: new THREE.MeshStandardMaterial({ color: 0x1d6b45, roughness: 0.55, metalness: 0.15 }),
  comp: new THREE.MeshStandardMaterial({ color: 0x767e86, roughness: 0.5, metalness: 0.35 }),
  battery: new THREE.MeshStandardMaterial({ color: 0x1b4276, roughness: 0.58, metalness: 0.1 }),
};


// ---------- app Android: móviles 3D con capturas reales ----------
const PHONE = { width: 76, height: 160, depth: 8, screenW: 67.5, screenH: 150 };
const phoneRoot = new THREE.Group();
phoneRoot.visible = false;
scene.add(phoneRoot);

const bleGroup = new THREE.Group();
bleGroup.visible = false;
scene.add(bleGroup);

let phoneA = null, phoneB = null, bleCurve = null;
const blePulses = [];
const PHONE_A_BASE = new THREE.Vector3(95, 50, 10);
const PHONE_B_BASE = new THREE.Vector3(16, 82, -52);
const PHONE_SCREEN_TARGET = new THREE.Vector3(95, 50, 18);
const APP_TARGET = new THREE.Vector3(52, 50, 4);

function roundedShape(w, h, r) {
  const s = new THREE.Shape();
  s.moveTo(-w / 2 + r, -h / 2);
  s.lineTo(w / 2 - r, -h / 2);
  s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r);
  s.lineTo(w / 2, h / 2 - r);
  s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2);
  s.lineTo(-w / 2 + r, h / 2);
  s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r);
  s.lineTo(-w / 2, -h / 2 + r);
  s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2);
  return s;
}

function roundedSlab(w, h, r, depth, bevel = 1.0) {
  const geo = new THREE.ExtrudeGeometry(roundedShape(w, h, r), {
    depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel,
    bevelSegments: 4, steps: 1, curveSegments: 18,
  });
  geo.center();
  return geo;
}

function makeSheenTexture() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 1024;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0, 0, 512, 1024);
  g.addColorStop(0.0, 'rgba(255,255,255,0)');
  g.addColorStop(0.40, 'rgba(255,255,255,0)');
  g.addColorStop(0.49, 'rgba(255,255,255,0.17)');
  g.addColorStop(0.53, 'rgba(255,255,255,0.05)');
  g.addColorStop(0.58, 'rgba(255,255,255,0)');
  g.addColorStop(1.0, 'rgba(255,255,255,0)');
  x.fillStyle = g; x.fillRect(0, 0, 512, 1024);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function makeGlowTexture() {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(256, 256, 0, 256, 256, 250);
  g.addColorStop(0.0, 'rgba(255,120,40,0.55)');
  g.addColorStop(0.35, 'rgba(255,106,26,0.22)');
  g.addColorStop(0.72, 'rgba(255,80,10,0.06)');
  g.addColorStop(1.0, 'rgba(255,80,10,0)');
  x.fillStyle = g; x.fillRect(0, 0, 512, 512);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

async function loadScreenTexture(url) {
  const texture = await new THREE.TextureLoader().loadAsync(url);
  const img = texture.image;
  const c = document.createElement('canvas');
  c.width = img.width || 1080; c.height = img.height || 2400;
  const x = c.getContext('2d');
  const r = 44;
  x.clearRect(0, 0, c.width, c.height);
  x.save();
  x.beginPath();
  x.roundRect(0, 0, c.width, c.height, r);
  x.clip();
  x.drawImage(img, 0, 0, c.width, c.height);
  // cámara frontal
  x.fillStyle = '#000';
  x.beginPath(); x.arc(c.width / 2, 42, 13, 0, Math.PI * 2); x.fill();
  // brillo interior del cristal
  x.strokeStyle = 'rgba(255,255,255,0.18)'; x.lineWidth = 4;
  x.beginPath(); x.roundRect(2, 2, c.width - 4, c.height - 4, r - 2); x.stroke();
  x.restore();
  const out = new THREE.CanvasTexture(c);
  out.colorSpace = THREE.SRGBColorSpace;
  out.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return out;
}

function createPhone(screenTexture) {
  const g = new THREE.Group();

  const frame = new THREE.Mesh(
    roundedSlab(PHONE.width + 1.4, PHONE.height + 1.4, 12.1, 6.4, 1.0),
    new THREE.MeshStandardMaterial({
      color: 0xd9561f, emissive: 0xff5a10, emissiveIntensity: 0.25,
      metalness: 0.65, roughness: 0.3,
    }),
  );
  frame.position.z = -0.35;
  g.add(frame);

  const body = new THREE.Mesh(
    roundedSlab(PHONE.width, PHONE.height, 12, 6.2, 1.0),
    new THREE.MeshPhysicalMaterial({
      color: 0x0b0f14, metalness: 0.78, roughness: 0.24,
      clearcoat: 1.0, clearcoatRoughness: 0.16,
    }),
  );
  g.add(body);

  const bezel = new THREE.Mesh(
    new THREE.ShapeGeometry(roundedShape(PHONE.screenW + 4.6, PHONE.screenH + 4.6, 8), 16),
    new THREE.MeshStandardMaterial({ color: 0x030507, metalness: 0.2, roughness: 0.42 }),
  );
  bezel.position.z = 4.34;
  g.add(bezel);

  const screen = new THREE.Mesh(
    new THREE.PlaneGeometry(PHONE.screenW, PHONE.screenH),
    new THREE.MeshBasicMaterial({ map: screenTexture, transparent: true, toneMapped: false }),
  );
  screen.position.z = 4.36;
  g.add(screen);

  const sheen = new THREE.Mesh(
    new THREE.PlaneGeometry(PHONE.screenW, PHONE.screenH),
    new THREE.MeshBasicMaterial({
      map: makeSheenTexture(), transparent: true, opacity: 0.55,
      blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false,
    }),
  );
  sheen.position.z = 4.38;
  g.add(sheen);

  const buttonMat = new THREE.MeshStandardMaterial({ color: 0x2a3038, metalness: 0.85, roughness: 0.28 });
  const power = new THREE.Mesh(new THREE.BoxGeometry(0.9, 18, 2.2), buttonMat);
  power.position.set(PHONE.width / 2 + 0.35, 24, 0);
  g.add(power);
  const volume = new THREE.Mesh(new THREE.BoxGeometry(0.9, 26, 2.2), buttonMat);
  volume.position.set(-PHONE.width / 2 - 0.35, 36, 0);
  g.add(volume);

  const bump = new THREE.Mesh(
    new RoundedBoxGeometry(25, 27, 2.8, 4, 3.2),
    new THREE.MeshStandardMaterial({ color: 0x11161d, metalness: 0.5, roughness: 0.3 }),
  );
  bump.position.set(-PHONE.width / 2 + 19, PHONE.height / 2 - 23, -5.3);
  g.add(bump);
  const lens = new THREE.Mesh(
    new THREE.CircleGeometry(4.2, 32),
    new THREE.MeshStandardMaterial({ color: 0x05070a, metalness: 0.95, roughness: 0.08 }),
  );
  lens.position.set(-PHONE.width / 2 + 19, PHONE.height / 2 - 18, -6.8);
  lens.rotation.y = Math.PI;
  g.add(lens);

  const glow = new THREE.Sprite(new THREE.SpriteMaterial({
    map: makeGlowTexture(), transparent: true, opacity: 0.8,
    blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false,
  }));
  glow.scale.set(280, 280, 1);
  glow.position.set(0, 0, -34);
  g.add(glow);

  return g;
}

async function loadPhones() {
  statusEl.textContent = 'app…';
  const [measure, history] = await Promise.all([
    loadScreenTexture('/assets/app/measure.png'),
    loadScreenTexture('/assets/app/history.png'),
  ]);

  phoneA = createPhone(history);
  phoneA.position.copy(PHONE_A_BASE);
  phoneA.rotation.set(-0.04, 0.30, -0.03);

  phoneB = createPhone(measure);
  phoneB.position.copy(PHONE_B_BASE);
  phoneB.rotation.set(-0.06, 0.12, 0.04);
  phoneB.scale.setScalar(0.72);

  phoneRoot.add(phoneA, phoneB);
  phoneRoot.updateMatrixWorld(true);

  const start = new THREE.Vector3(0, 44, 2);
  const end = phoneA.localToWorld(new THREE.Vector3(-PHONE.width / 2 + 3, 18, 0));
  bleCurve = new THREE.CatmullRomCurve3([
    start,
    new THREE.Vector3(28, 86, 30),
    end,
  ]);
  const tube = new THREE.Mesh(
    new THREE.TubeGeometry(bleCurve, 72, 1.05, 8, false),
    new THREE.MeshBasicMaterial({
      color: new THREE.Color(0xff6a1a).multiplyScalar(2.2),
      transparent: true, opacity: 0.52, toneMapped: false,
      depthWrite: false,
    }),
  );
  bleGroup.add(tube);

  for (let i = 0; i < 4; i++) {
    const pulse = new THREE.Mesh(
      new THREE.SphereGeometry(1.8, 16, 16),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(0xff8a3a).multiplyScalar(3.0),
        transparent: true, opacity: 0.9, toneMapped: false,
      }),
    );
    blePulses.push(pulse);
    bleGroup.add(pulse);
  }
}

const ASSETS = [
  ['base', 'base.stl', 'base'],
  ['lid', 'lid.stl', 'lid'],
  ['cradle', 'cradle.stl', 'cradle'],
  ['slider', 'slider.stl', 'cradle'],
  ['clip', 'clip.stl', 'base'],
  ['cellbody', 'cellbody.stl', 'cell'],
  ['eyebolts', 'eyebolts.stl', 'steel'],
  ['board', 'board.stl', 'board'],
  ['components', 'components.stl', 'comp'],
  ['screwsM25', 'screws_m25.stl', 'steel'],
  ['screwsM3', 'screws_m3.stl', 'steel'],
];

const P = {}; // name -> { holder, center }
const loader = new STLLoader();

async function loadAssets() {
  let done = 0;
  await Promise.all(ASSETS.map(async ([name, file, mat]) => {
    const buf = await (await fetch('/assets/' + file)).arrayBuffer();
    const geo = loader.parse(buf);
    const mesh = new THREE.Mesh(geo, MAT[mat]);
    const holder = new THREE.Group();
    holder.name = name;
    holder.add(mesh);
    device.add(holder);
    geo.computeBoundingBox();
    const c = new THREE.Vector3();
    geo.boundingBox.getCenter(c);
    P[name] = { holder, center: c };
    done++;
    statusEl.textContent = `loading ${done}/${ASSETS.length}`;
  }));

  // battery reference (model coords)
  const b = new THREE.Mesh(new THREE.BoxGeometry(30, 20, 6), MAT.battery);
  b.position.set(0, 0, 8);
  const bh = new THREE.Group(); bh.add(b); device.add(bh);
  P.battery = { holder: bh, center: new THREE.Vector3(0, 0, 8) };

  // LEDs reales (0805): azul = cargando (CHRG), rojo = completa (STDBY), ámbar = power
  const LEDS = [
    { key: 'amber', file: 'led_amber.stl', emissive: 0xff8c10, light: 0xff8c10, power: 1.0 },
    { key: 'blue', file: 'led_blue.stl', emissive: 0x1f4dff, light: 0x2f5cff, power: 1.0 },
    { key: 'red', file: 'led_red.stl', emissive: 0xd81400, light: 0xff2010, power: 0.95 },
  ];
  P.leds = {};
  for (const spec of LEDS) {
    const geo = loader.parse(await (await fetch('/assets/' + spec.file)).arrayBuffer());
    const mat = new THREE.MeshStandardMaterial({
      color: 0x262b31, roughness: 0.42, metalness: 0.0,
      emissive: new THREE.Color(spec.emissive), emissiveIntensity: 0,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'led_' + spec.key;
    P.board.holder.add(mesh); // viaja con la PCB

    geo.computeBoundingBox();
    const c = new THREE.Vector3(); geo.boundingBox.getCenter(c);
    const light = new THREE.PointLight(spec.light, 0, 34, 2);
    light.position.copy(c).add(new THREE.Vector3(0, 0, 1.6));
    P.board.holder.add(light);

    P.leds[spec.key] = { mesh, mat, light, color: new THREE.Color(spec.emissive), power: spec.power };
  }

  await loadPhones();
}

// ---------- helpers ----------
const D2R = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
const easeOutBack = (x) => { x = clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
const easeInOut = (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
const lerp = (a, b, t) => a + (b - a) * t;
const lerpV = (a, b, t) => a.clone().lerp(b, t);

// model -> world (device rotation + offset)
const wpos = (x, y, z) => new THREE.Vector3(x, z - 1, -y);

function screenOffset(azDeg, k) {
  const az = azDeg * D2R;
  return new THREE.Vector3(-Math.cos(az) * k, 0, Math.sin(az) * k);
}

function setCam(azDeg, elDeg, dist, target, fov = 28) {
  const az = azDeg * D2R, el = elDeg * D2R;
  const p = new THREE.Vector3(
    target.x + dist * Math.cos(el) * Math.sin(az),
    target.y + dist * Math.sin(el),
    target.z + dist * Math.cos(el) * Math.cos(az)
  );
  camera.position.copy(p);
  camera.lookAt(target);
  camera.fov = fov;
  camera.updateProjectionMatrix();
}

// explosion: 0 assembled .. 1 exploded
const EXPLODE = {
  base: 0, cradle: -26, cellbody: -55, eyebolts: -55,
  battery: 16, board: 28, components: 28,
  lid: 46, slider: 52, clip: 43, screwsM25: 60, screwsM3: -36,
};

function explodeAmount(t) {
  if (t < 6.2) return 0;
  if (t < 7.6) return easeOutBack((t - 6.2) / 1.4);
  if (t < 14.25) return 1;
  if (t < 15.1) return 1 - easeInOut((t - 14.25) / 0.85);
  return 0;
}

function sliderAmount(t) {
  // button travel in the lid, exaggerated a touch
  if (t < 15.55 || t > 18.35) return 0;
  const u = (t - 15.55) / 2.8;
  return Math.sin(u * Math.PI * 2) * 1.9;
}

function updateParts(t) {
  const e = explodeAmount(t);
  for (const [name, off] of Object.entries(EXPLODE)) {
    if (P[name]) P[name].holder.position.z = off * e;
  }
  const s = sliderAmount(t);
  if (P.slider) P.slider.holder.position.x = s;
  // LEDs
  const lv = ledLevels(t);
  for (const key of Object.keys(P.leds)) {
    const led = P.leds[key];
    const v = lv[key] ?? 0;
    led.mat.emissiveIntensity = v * (key === 'red' ? 1.45 : key === 'amber' ? 1.7 : 2.1);
    led.mat.emissive.copy(led.color);
    led.light.intensity = v * 115 * led.power;
  }

  // escena de la app Android
  const appVisible = t >= 25.3 && t <= 31.1;
  phoneRoot.visible = appVisible;
  bleGroup.visible = appVisible;
  if (appVisible && phoneA) {
    const u = t - 25.3;
    phoneA.position.y = PHONE_A_BASE.y + Math.sin(u * 1.35) * 1.6;
    phoneA.rotation.y = 0.30 + Math.sin(u * 0.72) * 0.025;
    phoneA.rotation.z = -0.03 + Math.sin(u * 1.05) * 0.007;

    phoneB.position.y = PHONE_B_BASE.y + Math.sin(u * 1.05 + 1.2) * 2.2;
    phoneB.rotation.y = 0.12 + Math.sin(u * 0.58 + 0.3) * 0.02;

    phoneRoot.updateMatrixWorld(true);

    for (let i = 0; i < blePulses.length; i++) {
      const ph = (u * 0.17 + i / blePulses.length) % 1;
      const pulse = blePulses[i];
      pulse.position.copy(bleCurve.getPointAt(ph));
      const k = Math.sin(ph * Math.PI);
      pulse.scale.setScalar(0.45 + 1.5 * k);
      pulse.material.opacity = 0.08 + 0.9 * k;
    }
  }
}

// estado de cada LED en el tiempo (0..1)
function ledLevels(t) {
  const out = { amber: 0, blue: 0, red: 0 };

  // plano de la PCB: power, luego carga parpadeando, luego carga completa
  if (t > 11.45 && t < 14.55) {
    out.amber = smooth((t - 11.5) / 0.4);
    if (t > 12.0 && t < 13.55) out.blue = Math.sin((t - 12.0) * Math.PI * 2 / 0.85) > 0.1 ? 1 : 0.06;
    if (t > 13.45) {
      out.red = smooth((t - 13.45) / 0.35);
      out.amber *= 1 - 0.25 * out.red;
    }
  }

  // caja cerrada: se ve el brillo por la persiana
  if (t > 15.3 && t < 18.45) {
    const pulse = 0.55 + 0.45 * Math.sin((t - 15.3) * 4.2);
    out.amber = Math.max(out.amber, 0.9);
    out.blue = Math.max(out.blue, 0.35 * pulse);
  }

  // cierre
  if (t > 26.2 && t < 29.4) {
    const pulse = 0.6 + 0.4 * Math.sin((t - 26.2) * 3.4);
    out.amber = Math.max(out.amber, 0.95);
    out.blue = Math.max(out.blue, 0.55 * pulse);
  }
  return out;
}

// camera keyframes
const K = [];
function key(t, az, el, dist, target, fov = 28) { K.push({ t, az, el, dist, target: target.clone(), fov }); }

const WHITE_LED = new THREE.Color(0xffffff);
const C0 = wpos(0, 0, 1); // device center
key(0.0, 96, 20, 380, C0, 22);
key(1.4, 104, 18, 370, C0, 22);
key(2.6, 114, 15, 355, C0, 22);
key(4.0, 126, 12, 345, C0, 22);
key(6.2, 138, 16, 360, C0, 23);
key(7.6, 62, 24, 560, wpos(0, 0, 4), 26);
key(10.8, 44, 26, 540, wpos(0, 0, 4), 26);
key(11.05, 24, 30, 118, wpos(0, 3, 14.3 + 28), 26); // PCB dive
key(11.95, 16, 33, 96, wpos(4, 2, 14.3 + 28), 26);
key(12.75, 163, 17, 48, wpos(1.75, 17.4, 13.7 + 28), 26); // LED power
key(13.3, 118, 14, 42, wpos(10.2, -11, 13.7 + 28), 26); // LEDs carga
key(14.4, 104, 17, 39, wpos(10.2, -11, 13.7 + 28), 26);
key(14.4, -8, 26, 105, wpos(4, 3, 12.4 + 28), 26);
key(14.42, 70, 20, 470, C0, 22); // assembled snap
key(15.35, 78, 19, 462, C0, 22);
key(15.4, 146, 25, 258, wpos(0, 4, 16.5), 26); // button close-up
key(16.0, 150, 23, 250, wpos(0, 4, 16.5), 26);
key(18.35, 154, 21, 256, wpos(0, 4, 16.5), 26);
key(18.4, 100, 16, 380, C0, 22);
key(19.9, 100, 16, 360, C0, 22);
key(21.4, 112, 13, 470, C0.clone().add(screenOffset(112, 62)).setY(8), 22);
key(25.2, 122, 13, 455, C0.clone().add(screenOffset(122, 62)), 22);
// app Android
key(25.3, 0, 4, 360, PHONE_SCREEN_TARGET, 30);
key(26.15, 3, 5, 348, PHONE_SCREEN_TARGET, 30);
key(26.85, 8, 8, 540, APP_TARGET, 30);
key(28.2, 16, 10, 485, APP_TARGET, 29);
key(30.2, 24, 10, 455, APP_TARGET, 28);
key(31.0, 28, 9, 445, APP_TARGET, 28);
// final
key(31.12, 146, 16, 430, C0.clone().add(screenOffset(146, 58)), 22);
key(33.6, 152, 17, 424, C0.clone().add(screenOffset(152, 58)), 22);
key(36.0, 156, 18, 420, C0.clone().add(screenOffset(156, 58)), 22);

function cameraAt(t) {
  if (t <= K[0].t) { const k = K[0]; setCam(k.az, k.el, k.dist, k.target, k.fov); return; }
  for (let i = 0; i < K.length - 1; i++) {
    const a = K[i], b = K[i + 1];
    if (t >= a.t && t <= b.t) {
      // hard cut if the gap before b is tiny (scene jump)
      const u = smooth((t - a.t) / Math.max(1e-3, b.t - a.t));
      setCam(lerp(a.az, b.az, u), lerp(a.el, b.el, u), lerp(a.dist, b.dist, u),
        lerpV(a.target, b.target, u), lerp(a.fov, b.fov, u));
      return;
    }
  }
  const k = K[K.length - 1]; setCam(k.az, k.el, k.dist, k.target, k.fov);
}

// ---------- overlay ----------
const ACCENT = '#ff6a1a';
const WHITE = '#f2f6f8';
const DIM = '#7d8b97';

function fText(ctx, str, x, y, opt = {}) {
  const { size = 40, font = 'Anton', weight = 400, color = WHITE, align = 'left', spacing = 0, alpha = 1 } = opt;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.font = `${weight} ${size}px ${font}`;
  ctx.fillStyle = color;
  ctx.textAlign = align;
  ctx.textBaseline = 'alphabetic';
  if ('letterSpacing' in ctx) ctx.letterSpacing = spacing + 'px';
  ctx.fillText(str, x, y);
  ctx.restore();
}

function fMono(ctx, str, x, y, opt = {}) { fText(ctx, str, x, y, { font: '"JetBrains Mono"', weight: 400, size: 22, color: DIM, spacing: 2, ...opt }); }

function line(ctx, x1, y1, x2, y2, color = 'rgba(255,255,255,0.18)', w = 1) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = w;
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.restore();
}

function scrim(ctx, a, x1 = 980) {
  if (a <= 0) return;
  const g = ctx.createLinearGradient(0, 0, x1, 0);
  g.addColorStop(0, `rgba(3,5,7,${0.88 * a})`);
  g.addColorStop(0.55, `rgba(3,5,7,${0.62 * a})`);
  g.addColorStop(1, 'rgba(3,5,7,0)');
  ctx.save(); ctx.fillStyle = g; ctx.fillRect(0, 0, x1, H); ctx.restore();
}

function frameCorners(ctx, alpha) {
  const m = 54, L = 34;
  ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = 2;
  [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m, 1, -1], [W - m, H - m, -1, -1]].forEach(([x, y, sx, sy]) => {
    ctx.beginPath(); ctx.moveTo(x, y + sy * L); ctx.lineTo(x, y); ctx.lineTo(x + sx * L, y); ctx.stroke();
  });
  ctx.restore();
}

function labelAt(ctx, worldVec, text, t0, t, opt = {}) {
  const v = worldVec.clone().project(camera);
  if (v.z > 1) return;
  const x = (v.x * 0.5 + 0.5) * W, y = (-v.y * 0.5 + 0.5) * H;
  const a = clamp((t - t0) / 0.28);
  if (a <= 0) return;
  ctx.save(); ctx.globalAlpha = a;
  const dx = opt.dx ?? 46, dy = opt.dy ?? -40;
  ctx.fillStyle = ACCENT;
  ctx.beginPath(); ctx.arc(x, y, 3.2, 0, Math.PI * 2); ctx.fill();
  line(ctx, x, y, x + dx, y + dy, 'rgba(255,106,26,0.7)', 1.5);
  fMono(ctx, text, x + dx + (dx < 0 ? -12 : 10), y + dy + 7, { align: dx < 0 ? 'right' : 'left', color: WHITE, size: 20, spacing: 3 });
  ctx.restore();
}

function partCenter(name) {
  const p = P[name];
  return wpos(p.center.x, p.center.y, p.center.z + p.holder.position.z);
}

// draw the whole overlay for time t
function drawOverlay(ctx, t) {
  ctx.save();
  // subtle vignette
  const g = ctx.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.95);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,0.55)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.restore();

  const hudAlpha = BARE ? 0 : smooth((t - 1.5) / 0.5) * (1 - smooth((t - (DURATION - 0.7)) / 0.7));
  if (hudAlpha > 0) {
    ctx.save(); ctx.globalAlpha = hudAlpha;
    frameCorners(ctx, 1);
    fMono(ctx, 'CHALKIN SENSE', 92, 82, { color: WHITE, size: 19, spacing: 4 });
    fMono(ctx, (t > 25.3 && t < 31.2) ? 'APP ANDROID v0.1.0' : 'HW v3 · 2026', W - 92, 82, { align: 'right', size: 19, spacing: 3 });
    line(ctx, 92, 100, 92 + 210, 100, 'rgba(255,106,26,0.9)', 2);
    ctx.restore();
  }

  // progress bar
  const pa = BARE ? 0 : 1 - smooth((t - (DURATION - 0.8)) / 0.7);
  if (pa > 0) {
    ctx.save(); ctx.globalAlpha = 0.9 * pa;
    ctx.fillStyle = 'rgba(255,255,255,0.12)'; ctx.fillRect(92, H - 74, W - 184, 2);
    ctx.fillStyle = ACCENT; ctx.fillRect(92, H - 74, (W - 184) * clamp(t / DURATION), 2);
    ctx.restore();
  }

  // phase label bottom-left
  const phaseName = t < 1.5 ? '' : t < 6.2 ? '01 / HARDWARE' : t < 11.0 ? '02 / DESPIECE' : t < 14.6 ? '03 / SENSOR' : t < 15.5 ? '04 / MONTAJE' : t < 21.6 ? '05 / CONTROL' : t < 25.3 ? '06 / DATOS' : t < 31.2 ? '07 / APP ANDROID' : '08 / OPEN SOURCE';
  if (phaseName) fMono(ctx, phaseName, 92, H - 92, { color: WHITE, size: 18, spacing: 3, alpha: pa });

  // ---------- intro ----------
  if (t < 1.9) {
    const u = clamp(t / 0.5);
    // glitch bars
    if (t < 0.55) {
      for (let i = 0; i < 9; i++) {
        const y = (Math.sin(i * 12.9898 + t * 40) * 0.5 + 0.5) * H;
        const h = 2 + (Math.sin(i * 7.13 + t * 60) * 0.5 + 0.5) * 18;
        ctx.fillStyle = i % 3 === 0 ? 'rgba(255,106,26,0.55)' : 'rgba(255,255,255,0.20)';
        ctx.fillRect(0, y, W * (0.2 + 0.8 * (Math.sin(i + t * 20) * 0.5 + 0.5)), h);
      }
    }
    const a1 = smooth((t - 0.25) / 0.35) * (1 - smooth((t - 1.55) / 0.35));
    if (a1 > 0) {
      const s = lerp(1.22, 1, smooth((t - 0.25) / 0.5));
      ctx.save(); ctx.fillStyle = `rgba(3,5,7,${0.62 * a1})`; ctx.fillRect(0, 0, W, H);
      ctx.restore();
      ctx.save();
      ctx.translate(W / 2, H / 2 - 40);
      ctx.scale(s, s);
      fText(ctx, 'CHALKIN', 0, 0, { size: 260, align: 'center', color: WHITE, alpha: a1, spacing: -2 });
      fText(ctx, 'SENSE', 0, 250, { size: 260, align: 'center', color: ACCENT, alpha: a1, spacing: 8 });
      ctx.restore();
      fMono(ctx, 'DINAMÓMETRO BLE DE ESCALADA', W / 2, H / 2 + 330, { align: 'center', color: WHITE, size: 24, spacing: 10, alpha: a1 * 0.9 });
    }
  }

  // ---------- hero stamps ----------
  if (t > 2.2 && t < 6.2) {
    const stamps = [[2.45, '200 KG'], [3.45, 'ADS1220 · 24 BIT'], [4.45, '175–330 SPS']];
    stamps.forEach(([st, str], i) => {
      const a = smooth((t - st) / 0.12) * (1 - smooth((t - st - 0.75) / 0.2));
      if (a <= 0) return;
      const s = lerp(1.12, 1, smooth((t - st) / 0.25));
      ctx.save(); ctx.translate(140, 300 + i * 120); ctx.scale(s, s);
      fText(ctx, str, 0, 0, { size: 92, color: i === 0 ? WHITE : ACCENT, alpha: a, spacing: 1 });
      ctx.restore();
      line(ctx, 140, 300 + i * 120 + 24, 140 + 420, 300 + i * 120 + 24, 'rgba(255,255,255,0.22)', 1);
    });
  }

  // ---------- explosion labels ----------
  if (t > 6.6 && t < 11.2) {
    const a = smooth((t - 6.6) / 0.4) * (1 - smooth((t - 10.6) / 0.5));
    if (a > 0) {
      fText(ctx, '5 PIEZAS', 140, 230, { size: 120, color: WHITE, alpha: a, spacing: 2 });
      fText(ctx, 'IMPRESAS', 140, 340, { size: 120, color: ACCENT, alpha: a, spacing: 2 });
      ctx.save(); ctx.globalAlpha = a;
      labelAt(ctx, partCenter('lid'), 'TAPA', 7.5, t, { dx: -120, dy: 60 });
      labelAt(ctx, partCenter('board'), 'PCB', 7.8, t, { dx: 130, dy: 30 });
      labelAt(ctx, partCenter('base'), 'BASE', 8.1, t, { dx: -135, dy: -20 });
      labelAt(ctx, partCenter('cradle'), 'CUNA', 8.4, t, { dx: -125, dy: 45 });
      labelAt(ctx, partCenter('cellbody'), 'CÉLULA', 8.7, t, { dx: 135, dy: 55 });
      labelAt(ctx, partCenter('slider'), 'BOTÓN', 9.0, t, { dx: 110, dy: -55 });
      ctx.restore();
    }
  }

  // ---------- PCB ----------
  if (t > 11.0 && t < 14.6) {
    const a = smooth((t - 11.0) / 0.35) * (1 - smooth((t - 14.0) / 0.5));
    scrim(ctx, a * 0.92, 860);
    if (a > 0) {
      const s = lerp(1.15, 1, smooth((t - 11.0) / 0.4));
      ctx.save(); ctx.globalAlpha = a; ctx.translate(140, 260); ctx.scale(s, s);
      fText(ctx, '24 BIT', 0, 0, { size: 160, color: WHITE, spacing: 1 });
      fText(ctx, 'ADS1220', 0, 90, { size: 90, color: ACCENT, spacing: 4 });
      ctx.restore();
      fMono(ctx, '175–330 SPS · BLE 5.0', 140, 470, { color: WHITE, size: 24, spacing: 4, alpha: a });
    }
  }

  // ---------- button ----------
  if (t > 15.55 && t < 18.4) {
    const a = smooth((t - 15.55) / 0.3) * (1 - smooth((t - 17.95) / 0.4));
    scrim(ctx, a, 760);
    if (a > 0) {
      fText(ctx, 'ON', 140, 250, { size: 130, color: WHITE, alpha: a });
      fText(ctx, 'OFF', 140, 370, { size: 130, color: ACCENT, alpha: a });
      fMono(ctx, 'INTERRUPTOR DESLIZANTE · 1,6 mm', 140, 430, { color: WHITE, size: 22, spacing: 3, alpha: a });
      // arrows
      const ph = Math.sin((t - 15.55) * 5) * 0.5 + 0.5;
      fText(ctx, '◀', 470, 300 + ph * 8, { size: 46, color: WHITE, alpha: a * 0.8 });
      fText(ctx, '▶', 540, 300 - ph * 8, { size: 46, color: WHITE, alpha: a * 0.8 });
    }
  }

  // ---------- reassemble ----------
  // ---------- specs ----------
  if (t > 21.6 && t < 25.3) {
    const sa = smooth((t - 21.6) / 0.5) * (1 - smooth((t - 24.8) / 0.5));
    scrim(ctx, sa * 0.95, 1080);
    const rows = [
      ['CAJA', '68 × 58 × 22 mm'],
      ['MATERIAL', 'PETG / PLA'],
      ['PESO MÁX', '200 kg'],
      ['BATERÍA', '500 mAh · USB-C'],
      ['FIRMWARE', 'OPEN SOURCE'],
    ];
    rows.forEach(([k, v], i) => {
      const a = smooth((t - 21.7 - i * 0.16) / 0.22) * (1 - smooth((t - 24.7) / 0.5));
      if (a <= 0) return;
      const y = 250 + i * 96;
      ctx.save(); ctx.globalAlpha = a;
      fMono(ctx, k, 150, y, { color: ACCENT, size: 20, spacing: 4 });
      fText(ctx, v, 430, y + 8, { size: 46, color: WHITE, spacing: 1 });
      line(ctx, 150, y + 26, W - 150, y + 26, 'rgba(255,255,255,0.12)', 1);
      ctx.restore();
    });
  }


  // ---------- app Android ----------
  if (t > 25.25 && t < 31.2) {
    const a = smooth((t - 25.25) / 0.35) * (1 - smooth((t - 30.75) / 0.4));
    scrim(ctx, a * 0.9, 1040);
    if (a > 0) {
      const s = lerp(1.14, 1, smooth((t - 25.3) / 0.45));
      ctx.save(); ctx.globalAlpha = a; ctx.translate(132, 300); ctx.scale(s, s);
      fText(ctx, 'APP', 0, 0, { size: 150, color: WHITE, spacing: 2 });
      fText(ctx, 'ANDROID', 0, 124, { size: 112, color: ACCENT, spacing: 8 });
      ctx.restore();
      fMono(ctx, 'BLE DIRECTO · MÉTRICAS EN VIVO', 136, 486,
        { color: WHITE, size: 21, spacing: 3, alpha: a });
      fMono(ctx, 'HISTORIAL LOCAL · CALIBRACIÓN', 136, 520,
        { color: WHITE, size: 21, spacing: 3, alpha: a });
      fMono(ctx, 'CHALKIN SENSE · v0.1.0', 136, 558,
        { color: ACCENT, size: 18, spacing: 5, alpha: a });

      if (phoneA) {
        const p1 = phoneA.localToWorld(new THREE.Vector3(0, 20, 5));
        labelAt(ctx, p1, 'HISTORIAL LOCAL', 26.5, t, { dx: -200, dy: -74 });
      }

      const ca = smooth((t - 28.2) / 0.4) * (1 - smooth((t - 30.7) / 0.4));
      if (ca > 0) {
        const text = 'APK v0.1.0 · ANDROID 10+';
        ctx.save(); ctx.globalAlpha = ca;
        ctx.font = '400 17px "JetBrains Mono"';
        const tw = ctx.measureText(text).width;
        const x = W - 92 - tw - 42, y = H - 158;
        ctx.fillStyle = 'rgba(255,106,26,0.14)';
        ctx.strokeStyle = 'rgba(255,106,26,0.85)';
        ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.roundRect(x, y, tw + 42, 46, 23); ctx.fill(); ctx.stroke();
        ctx.restore();
        fMono(ctx, text, x + 21, y + 30, { color: WHITE, size: 17, spacing: 2, alpha: ca });
      }
    }
  }

  // ---------- final ----------
  if (t > 31.2) {
    const a = smooth((t - 31.4) / 0.5) * (1 - smooth((t - 35.2) / 0.6));
    if (a > 0) {
      scrim(ctx, a, 900);
      const s2 = lerp(1.14, 1, smooth((t - 25.6) / 0.5));
      ctx.save(); ctx.translate(132, 300); ctx.scale(s2, s2);
      fText(ctx, 'CHALKIN', 0, 0, { size: 136, color: WHITE, alpha: a, spacing: 0 });
      fText(ctx, 'SENSE', 0, 148, { size: 136, color: ACCENT, alpha: a, spacing: 10 });
      ctx.restore();
      fMono(ctx, 'github.com/mariorht/chalkin_sense', 136, 540, { color: WHITE, size: 22, spacing: 4, alpha: a * 0.85 });
      fMono(ctx, 'DINAMÓMETRO BLE', 136, 580, { color: ACCENT, size: 18, spacing: 6, alpha: a * 0.85 });
      fMono(ctx, 'APP ANDROID v0.1.0', 136, 620, { color: WHITE, size: 17, spacing: 4, alpha: a * 0.8 });
    }
  }

  // fades
  if (t < 0.25) { ctx.fillStyle = `rgba(0,0,0,${1 - t / 0.25})`; ctx.fillRect(0, 0, W, H); }
  if (t > DURATION - 0.6) { ctx.fillStyle = `rgba(0,0,0,${clamp((t - (DURATION - 0.6)) / 0.6)})`; ctx.fillRect(0, 0, W, H); }

  // scanlines
  if (BARE) return;
  ctx.save(); ctx.globalAlpha = 0.05;
  for (let y = 0; y < H; y += 4) { ctx.fillStyle = '#000'; ctx.fillRect(0, y, W, 1); }
  ctx.restore();
}

// ---------- frame ----------
function renderAt(t) {
  updateParts(t);
  cameraAt(t);
  composer.render();
  octx.clearRect(0, 0, W, H);
  octx.drawImage(glCanvas, 0, 0);
  drawOverlay(octx, t);
}

window.__renderAt = renderAt;

// ---------- boot ----------
statusEl.textContent = 'fonts…';
await Promise.all([
  document.fonts.load('400 100px Anton'),
  document.fonts.load('400 40px "JetBrains Mono"'),
  document.fonts.load('700 40px "JetBrains Mono"'),
]).catch(() => {});
await document.fonts.ready;

await loadAssets();
statusEl.textContent = 'ready';
if (params.has('t') || params.get('record') === '1') statusEl.style.display = 'none';

const freeze = params.get('t');
if (freeze !== null) {
  renderAt(parseFloat(freeze));
  window.__ready = true;
} else if (params.get('record') === '1') {
  await record();
} else {
  const t0 = performance.now();
  const loop = () => {
    const t = ((performance.now() - t0) / 1000) % DURATION;
    renderAt(t);
    requestAnimationFrame(loop);
  };
  loop();
  window.__ready = true;
}

async function record() {
  statusEl.textContent = 'recording…';
  const stream = out.captureStream(60);
  const types = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'];
  const mimeType = types.find((m) => MediaRecorder.isTypeSupported(m)) || '';
  const rec = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 22_000_000 });
  const chunks = [];
  rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
  const done = new Promise((res) => { rec.onstop = res; });
  rec.start(1000);
  const t0 = performance.now();
  await new Promise((res) => {
    const step = () => {
      const t = (performance.now() - t0) / 1000;
      renderAt(Math.min(t, DURATION));
      if (t < DURATION + 0.25) requestAnimationFrame(step); else res();
    };
    step();
  });
  rec.stop();
  await done;
  const blob = new Blob(chunks, { type: mimeType || 'video/webm' });
  statusEl.textContent = `uploading ${(blob.size / 1e6).toFixed(1)} MB…`;
  const r = await fetch('/upload?name=chalkin_promo.webm', { method: 'POST', body: blob });
  statusEl.textContent = 'done: ' + (await r.text());
  window.__done = true;
}
