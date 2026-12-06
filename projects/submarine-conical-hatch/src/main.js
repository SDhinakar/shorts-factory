// Submarine Conical Hatch 3D Parametric Cutaway (28.53s @ 24fps, character-free hero cross-section)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { makePost } from '/core/three/post.js';
import { DUR } from './timeline.js';
import { buildHatchAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const renderer = new THREE.WebGLRenderer({
  canvas: glCanvas,
  antialias: false,
  alpha: false,
  powerPreference: 'high-performance',
});
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.18;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();

function makeRadialBackdrop() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 210, 20, 256, 256, 360);
  g.addColorStop(0, '#2a3442');
  g.addColorStop(0.55, '#151b24');
  g.addColorStop(1, '#090b0f');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
scene.background = makeRadialBackdrop();

const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 40);

// Studio 3-point + deep-water rim light rig
scene.add(new THREE.HemisphereLight(0xd8eefc, 0x1e293b, 1.35));

const keyLight = new THREE.DirectionalLight(0xfff1e0, 2.8);
keyLight.position.set(2.2, 3.0, 3.2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0x7dd3fc, 1.10);
fillLight.position.set(-2.6, 0.9, 1.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0x38bdf8, 2.4);
scene.add(rimLight);

const sealGlow = new THREE.PointLight(0xff6b3d, 0.0, 2.8, 1.5);
sealGlow.position.set(0.0, 0.06, 0.90);
scene.add(sealGlow);

const mats = createMaterials();
const assembly = buildHatchAssembly(mats);
scene.add(assembly.root);

// Subtle SSAA 1.25 + GTAO + bloom (CPU-safe)
const post = makePost(renderer, scene, camera, W, H, {
  ssaa: 1.25,
  ao: true,
  aoRadius: 0.20,
  aoAmt: 0.65,
});
post.bloom.strength = 0.28;
post.bloom.threshold = 1.15;
post.dof.aper = 1.8;
post.dof.maxCoc = 6;

// Monotone camera track keeping conical cross-section centered cleanly BELOW top callout cards & ABOVE y=1248 karaoke
const camTrack = track([
  [0.00, [-1.20, 1.05, 2.55, 0.00, 0.06, 0.00, 35]],
  [4.75, [-1.00, 0.96, 2.45, 0.00, 0.06, 0.00, 35]],
  [10.50, [0.36, 0.56, 2.58, 0.00, 0.05, 0.00, 35]],
  [11.80, [0.18, 0.36, 2.42, 0.00, 0.06, 0.00, 35]],
  [17.85, [0.30, 0.44, 2.50, 0.00, 0.08, 0.00, 35]],
  [23.50, [0.14, 0.42, 2.48, 0.00, 0.08, 0.00, 35]],
  [28.53, [0.00, 0.40, 2.54, 0.00, 0.08, 0.00, 35]],
]);

let lastTexts = [];
window.DUR = DUR;

// Scene-cut SFX & pressure cues for mix.py
window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.75 },
  { t: 4.79, type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: 4.86, type: 'boltTick', pan: -0.20, gain: 0.72 },
  { t: 5.30, type: 'boltTick', pan: 0.20, gain: 0.72 },
  { t: 10.54, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 10.62, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: 11.40, type: 'ping', pan: 0.15, gain: 0.65 },
  { t: 17.87, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 17.95, type: 'impact', pan: 0.0, gain: 0.85 },
  { t: 18.80, type: 'sealThud', pan: 0.0, gain: 0.90 },
  { t: 20.40, type: 'sealThud', pan: 0.0, gain: 0.92 },
  { t: 23.64, type: 'impact', pan: 0.0, gain: 0.78 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Sea depth & pressure ramp (1,300 ft -> 600 PSI)
  const depthRamp = eio(seg(t, 0.20, 4.40));
  const surgeExtra = eio(seg(t, 17.87, 21.50));
  const seaPsi = 600 * (0.65 * depthRamp + 0.35 * surgeExtra);
  const depthFt = 1300 * (0.65 * depthRamp + 0.35 * surgeExtra);

  // 2. Beat 2: Unloaded bolts visibly back out upward showing ZERO bolt tension!
  const boltUnscrew = eio(seg(t, 5.20, 8.20));
  assembly.bolts.forEach((b, idx) => {
    const phase = idx * 0.08;
    const lift = clamp((boltUnscrew - phase) * 1.4, 0, 1);
    b.position.y = 0.21 + lift * 0.075;
    b.rotation.y = lift * Math.PI * 1.5;
  });

  // 3. Beat 3: Half-Section Cutaway reveals 14-degree Titanium Cone & O-Ring!
  const cutOpen = eio(seg(t, 10.54, 11.65));
  assembly.coamingFront.position.z = lerp(0, 0.65, cutOpen);
  assembly.coamingFront.visible = cutOpen < 0.94;
  assembly.lidFront.position.z = lerp(0, 0.65, cutOpen);
  assembly.lidFront.visible = cutOpen < 0.94;
  // Hide front bolts on cutaway side so cross-section is unobstructed
  assembly.bolts.forEach(b => {
    b.visible = cutOpen < 0.88;
  });

  // 4. Beat 4: Hydrostatic Sea Pressure rams hatch lid down -2.4cm & compresses O-ring seal!
  const crushSeat = eio(seg(t, 17.87, 21.50));
  assembly.hatchGroup.position.y = lerp(0.015, -0.024, crushSeat);

  // O-ring radially squeezes & flattens visibly under 600 PSI depth load
  const sx = 1.0 + crushSeat * 0.34;
  const sy = 1.0 - crushSeat * 0.36;
  assembly.sealCrossL.scale.set(sx, sy, 1.0);
  assembly.sealCrossR.scale.set(sx, sy, 1.0);
  assembly.sealArc.scale.set(1.0, sy, 1.0);
  mats.sealRubber.emissiveIntensity = 0.40 + crushSeat * 0.55;
  sealGlow.intensity = crushSeat * 0.55;

  // 5. Cyan hydrostatic arrows down + Orange inward cone reaction vectors
  const vecVis = seg(t, 17.87, 18.60);
  assembly.vectorGroup.visible = vecVis > 0.02;
  if (assembly.vectorGroup.visible) {
    mats.oceanVector.opacity = 0.95 * vecVis;
    mats.seatVector.opacity = 0.96 * vecVis;
    for (const a of assembly.seaArrows) {
      const pulse = Math.sin((t * 4.0 + a.phase) * Math.PI) * 0.028 * vecVis;
      a.mesh.position.y = a.baseY - Math.abs(pulse);
    }
    for (const a of assembly.seatArrows) {
      const pulse = Math.sin(t * 4.2 * Math.PI) * 0.022 * vecVis;
      a.mesh.position.x = a.sx * (0.56 - Math.abs(pulse));
    }
  }

  // 6. Camera & moving rim light
  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.4, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, seaPsi, depthFt);
}

window.TEXTS = t => {
  updateSceneAndHud(t);
  return lastTexts;
};

window.render = function render(t) {
  updateSceneAndHud(t);
  post.composer.render();
};

window.READY = true;
window.render(0);
