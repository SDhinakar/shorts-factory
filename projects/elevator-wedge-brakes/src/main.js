// Parametric Elevator Wedge Safety Brake Cutaway (Character-Free Hero Cross-Section, 27.75s @ 24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { makePost } from '/core/three/post.js';
import { DUR } from './timeline.js';
import { buildElevatorAssembly, createMaterials } from './parts.js';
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
  g.addColorStop(0, '#34363a');
  g.addColorStop(0.55, '#1b1d22');
  g.addColorStop(1, '#0d0e10');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
scene.background = makeRadialBackdrop();

const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 40);

// Studio 3-point + moving rim light rig
scene.add(new THREE.HemisphereLight(0xe4eefc, 0x2b313c, 1.3));

const keyLight = new THREE.DirectionalLight(0xfff1e0, 2.9);
keyLight.position.set(2.4, 3.2, 3.4);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xbcd2ee, 1.15);
fillLight.position.set(-2.8, 0.9, 1.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xaad0ff, 2.6);
scene.add(rimLight);

const coreGlowLight = new THREE.PointLight(0xff6b3d, 0.0, 3.6, 1.5);
coreGlowLight.position.set(0, 0.0, 0.90);
scene.add(coreGlowLight);

const mats = createMaterials();
const assembly = buildElevatorAssembly(mats);
scene.add(assembly.root);

// Subtle post-processing safe for older CPUs (SSAA 1.25 + GTAO + bloom)
const post = makePost(renderer, scene, camera, W, H, {
  ssaa: 1.25,
  ao: true,
  aoRadius: 0.20,
  aoAmt: 0.68,
});
post.bloom.strength = 0.28;
post.bloom.threshold = 1.15;
post.dof.aper = 1.8;
post.dof.maxCoc = 6;

// Monotone hero camera track pushing mechanism slightly up in frame so y=1248 karaoke stays clean
const camTrack = track([
  [0.00, [-1.62, 0.56, 3.90, 0.00, 0.12, 0.00, 35]],
  [3.60, [-1.42, 0.44, 3.65, 0.00, 0.08, 0.00, 35]],
  [10.00, [0.88, 0.16, 3.25, 0.00, -0.14, 0.00, 35]],
  [11.30, [0.68, 0.06, 2.75, 0.00, -0.16, 0.00, 35]],
  [17.20, [0.85, 0.04, 2.72, 0.00, -0.18, 0.00, 35]],
  [23.20, [0.40, -0.04, 2.65, 0.00, -0.22, 0.00, 35]],
  [27.75, [0.18, -0.06, 2.72, 0.00, -0.22, 0.00, 35]],
]);

let lastTexts = [];
window.DUR = DUR;

// Scene-cut SFX & mechanical events for mix.py
window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.85, type: 'snap', pan: -0.22, gain: 0.90 },
  { t: 3.63, type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: 3.72, type: 'snap', pan: 0.20, gain: 0.95 },
  { t: 3.85, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: 6.25, type: 'springPing', pan: 0.0, gain: 0.82 },
  { t: 10.13, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 10.20, type: 'impact', pan: 0.0, gain: 0.75 },
  { t: 11.10, type: 'tick', pan: 0.15, gain: 0.65 },
  { t: 17.25, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 17.32, type: 'impact', pan: 0.0, gain: 0.80 },
  { t: 17.85, type: 'toothBite', pan: -0.18, gain: 0.85 },
  { t: 18.45, type: 'toothBite', pan: 0.18, gain: 0.85 },
  { t: 19.15, type: 'toothBite', pan: -0.12, gain: 0.85 },
  { t: 19.95, type: 'lockClunk', pan: 0.0, gain: 0.95 },
  { t: 23.33, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: 23.42, type: 'lockClunk', pan: 0.0, gain: 0.88 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Cable tension snap animations
  const snap1 = eo(seg(t, 0.85, 1.35));
  const snap2 = eo(seg(t, 3.70, 4.25));
  const cableLbs = 4500 * (1 - 0.45 * snap1 - 0.55 * snap2);

  assembly.cables.forEach((strand, idx) => {
    const fired = idx < 2 ? snap1 : snap2;
    const dir = idx % 2 === 0 ? -1 : 1;
    strand.rotation.z = fired * dir * (0.28 + 0.08 * idx);
    strand.rotation.x = fired * (idx % 2 === 0 ? 0.18 : -0.16);
    strand.position.y = 0.08 + fired * 0.24;
  });

  // 2. Cab downward slip on cable loss, then dead-stop arrest when wedges clamp
  const freeDrop = eio(seg(t, 3.85, 10.0)) * -0.12;
  const engageDrop = eio(seg(t, 17.25, 20.1)) * -0.10;
  assembly.cabGroup.position.y = freeDrop + engageDrop;

  // 3. Cutaway Front Housing Reveal (Beat 3 cutaway opens smoothly!)
  const cutaway = eio(seg(t, 10.13, 11.35));
  assembly.housingFront.position.z = lerp(0, 0.52, cutaway);
  assembly.housingFront.position.x = lerp(0, -1.15, cutaway);
  assembly.housingFront.visible = cutaway < 0.94;

  // 4. Governor trip + Springs push Flush-Matched Tapered Wedges UP & INWARD onto rail!
  // Exact flush contact equation: x_wedge = 0.030 + 0.22 * (0.072 - wedgeY) [wait: RAMP = 0.264 @ -0.34 -> 0.114 @ +0.34]
  // Linear check: wedge bottom outer = wedgeX + 0.194; ramp wall at (wedgeY - 0.15) = 0.264 - 0.22 * ((wedgeY - 0.15) + 0.34)
  // Solve wedgeX + 0.194 = 0.264 - 0.22 * (wedgeY + 0.19) => wedgeX = 0.0282 - 0.22 * wedgeY !!
  const springTrip = eo(seg(t, 6.20, 7.60));
  const clampEngage = eio(seg(t, 17.25, 20.15));

  // Open travel (wedgeY = -0.16 -> wedgeX = 0.0634, 3.3cm clear of 0.030 rail!) -> full rail bite (wedgeY = 0.0 -> wedgeX = 0.0282, biting rail!)
  const wedgeY = lerp(-0.16, -0.09, springTrip) + lerp(0.0, 0.09, clampEngage);
  const wedgeX = 0.0282 - 0.22 * wedgeY;
  assembly.wedgeL.position.set(-wedgeX, wedgeY, 0);
  assembly.wedgeR.position.set(wedgeX, wedgeY, 0);

  // Helical coils span strictly from govBar top (y = -0.374 -> -0.31) to wedge bottom (wedgeY - 0.15)
  const govY = lerp(-0.405, -0.325, springTrip);
  assembly.govBar.position.y = govY;
  const springBaseY = govY + 0.016;
  const springTopY = wedgeY - 0.15;
  const springHeight = Math.max(0.05, springTopY - springBaseY);
  assembly.springL.position.y = springBaseY;
  assembly.springR.position.y = springBaseY;
  assembly.springL.scale.set(1, springHeight, 1);
  assembly.springR.scale.set(1, springHeight, 1);

  // 5. Stress Gradient & Unobstructed Foreground Clamping Force Vectors
  const stressAmt = clampEngage;
  const clampLbf = 18400 * stressAmt;
  mats.wedgeJaw.emissive.setHex(0xff4d1a);
  mats.wedgeJaw.emissiveIntensity = stressAmt * 0.34;
  coreGlowLight.intensity = stressAmt * 0.95;

  const vecVisible = seg(t, 17.25, 18.0);
  assembly.vectorGroup.visible = vecVisible > 0.02;
  if (assembly.vectorGroup.visible) {
    mats.vectorClamp.opacity = 0.96 * vecVisible;
    mats.vectorGravity.opacity = 0.94 * vecVisible;
    for (const item of assembly.clampArrows) {
      const pulse = Math.sin((t * 4.2 + item.phase) * Math.PI) * 0.030 * vecVisible;
      item.mesh.position.x = item.sx * (0.44 - pulse);
      const sc = 0.78 + 0.26 * clampEngage;
      item.mesh.scale.set(sc, sc, sc);
    }
    assembly.gravArrow.position.y = 0.88 - Math.sin(t * 6.0) * 0.02;
  }

  // 6. Camera & moving rim light
  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.9, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, clampLbf, cableLbs);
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
