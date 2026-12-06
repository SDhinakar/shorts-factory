// Exploded Teardown 3D Scene (Character-Free Hero Door Cutaway): Why Airplane Doors Cannot Open Mid-Flight
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { makePost } from '/core/three/post.js';
import { DUR } from './timeline.js';
import { buildDoorAssembly, createMaterials } from './parts.js';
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
renderer.toneMappingExposure = 1.16;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();

// Studio dark graphite radial sweep background (#34363a -> #0d0e10)
function makeRadialBackdrop() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 220, 20, 256, 256, 360);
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

// Vertical 9:16 portrait camera centered on door assembly (leaves top ~20% for 2x callouts, 35% bottom clear for karaoke)
const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 40);

// Studio 3-point + moving rim light rig
const hemi = new THREE.HemisphereLight(0xe4eefc, 0x2b313c, 1.25);
scene.add(hemi);

const keyLight = new THREE.DirectionalLight(0xfff1e0, 2.9);
keyLight.position.set(2.4, 3.2, 3.2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xbcd2ee, 1.15);
fillLight.position.set(-2.8, 0.8, 1.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xaad0ff, 2.7);
scene.add(rimLight);

const interiorFill = new THREE.PointLight(0xffb48a, 0.0, 5.2, 1.5);
interiorFill.position.set(0.0, 0.2, -0.55);
scene.add(interiorFill);

// Soft floor contact shadow decal
const shadowGeo = new THREE.PlaneGeometry(3.2, 3.2);
shadowGeo.rotateX(-Math.PI / 2);
const shadowCanvas = document.createElement('canvas');
shadowCanvas.width = 256;
shadowCanvas.height = 256;
const sCtx = shadowCanvas.getContext('2d');
const sg = sCtx.createRadialGradient(128, 128, 12, 128, 128, 124);
sg.addColorStop(0, 'rgba(0, 0, 0, 0.55)');
sg.addColorStop(0.6, 'rgba(0, 0, 0, 0.20)');
sg.addColorStop(1, 'rgba(0, 0, 0, 0.0)');
sCtx.fillStyle = sg;
sCtx.fillRect(0, 0, 256, 256);
const shadowTex = new THREE.CanvasTexture(shadowCanvas);
const floorShadow = new THREE.Mesh(
  shadowGeo,
  new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false })
);
floorShadow.position.set(0, -1.22, 0);
scene.add(floorShadow);

const mats = createMaterials();
const assembly = buildDoorAssembly(mats);
scene.add(assembly.root);

// Post-processing (SSAA 1.5 + GTAO + physical DoF + subtle emitter bloom + vignette)
const post = makePost(renderer, scene, camera, W, H, {
  ssaa: 1.5,
  ao: true,
  aoRadius: 0.22,
  aoAmt: 0.72,
});
post.bloom.strength = 0.28;
post.bloom.threshold = 1.15;
post.dof.aper = 2.0;
post.dof.maxCoc = 7;

// Monotone camera track: [time, [camX, camY, camZ, tgtX, tgtY, tgtZ, fov]]
// Centered cleanly on hero 3D door assembly; tgtY ~ -0.18 pushes model slightly up so 35%-bottom karaoke stays open
const camTrack = track([
  [0.00, [-1.55, 0.05, -3.15, 0.05, -0.22, -0.05, 35]],
  [5.65, [-1.25, 0.08, -3.00, 0.05, -0.20, -0.04, 35]],
  [6.65, [2.75, 0.48, 5.20, 0.00, -0.20, 0.02, 35]],
  [11.40, [3.10, 0.54, 4.90, 0.00, -0.20, 0.00, 35]],
  [12.35, [2.15, 0.28, -4.45, 0.00, -0.22, -0.04, 35]],
  [17.75, [1.55, 0.24, -4.65, 0.00, -0.22, -0.04, 35]],
  [18.85, [2.10, 0.30, -4.60, 0.00, -0.22, -0.10, 35]],
  [23.25, [1.90, 0.28, -4.75, -0.02, -0.22, -0.22, 35]],
]);

let lastTexts = [];

window.DUR = DUR;

// Deterministic sound & scene-cut SFX cues for mix.py
window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.78, type: 'clank', pan: 0.10, gain: 0.85 },
  { t: 3.32, type: 'clank', pan: 0.10, gain: 0.75 },
  { t: 5.95, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 6.02, type: 'impact', pan: 0.0, gain: 0.75 },
  { t: 6.35, type: 'tick', pan: 0.25, gain: 0.55 },
  { t: 6.55, type: 'tick', pan: 0.05, gain: 0.55 },
  { t: 6.75, type: 'tick', pan: -0.15, gain: 0.55 },
  { t: 6.95, type: 'tick', pan: -0.30, gain: 0.55 },
  { t: 11.70, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 11.78, type: 'impact', pan: 0.0, gain: 0.80 },
  { t: 12.20, type: 'ping', pan: -0.15, gain: 0.65 },
  { t: 12.60, type: 'ping', pan: 0.15, gain: 0.65 },
  { t: 18.00, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 18.08, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 18.65, type: 'snap', pan: 0.15, gain: 0.70 },
  { t: 19.05, type: 'snap', pan: -0.10, gain: 0.75 },
  { t: 19.45, type: 'thud', pan: 0.0, gain: 0.80 },
  { t: 19.90, type: 'latch', pan: 0.12, gain: 0.85 },
  { t: 20.80, type: 'glide', pan: -0.15, gain: 0.70 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Axial separation along Z (+Z = exterior sky, -Z = cabin interior)
  const openAmt = eio(seg(t, 5.95, 7.25));
  const closeAmt = eio(seg(t, 17.95, 19.45));
  const sep = openAmt * (1 - closeAmt);

  assembly.outerSkin.position.z = lerp(0, 0.56, sep);
  assembly.frameStops.position.z = lerp(0, 0.26, sep);
  assembly.sealGroup.position.z = lerp(0, 0.08, sep);
  assembly.innerLiner.position.z = lerp(0, -0.78, sep);

  const doorExplodeZ = lerp(0, -0.22, sep);

  // 2. Handle & door mechanical actuation: stubborn rattle in hook -> unlatch & swing at ground open
  const rattle1 = Math.sin(seg(t, 0.72, 1.48) * Math.PI) * 0.15;
  const rattle2 = Math.sin(seg(t, 3.25, 3.95) * Math.PI) * 0.12;
  const handleTurnGround = eio(seg(t, 19.80, 20.55)) * 1.15;
  assembly.handleArm.rotation.z = rattle1 + rattle2 + handleTurnGround;

  const inwardPull = eio(seg(t, 20.35, 21.25)) * -0.18;
  const swingAngle = eio(seg(t, 21.05, 22.85)) * 0.78;
  assembly.doorPivot.position.z = doorExplodeZ + inwardPull;
  assembly.doorPivot.rotation.y = -swingAngle;

  // Hide interior cabin liner when camera is inside cabin inspecting vectors
  const linerFade = seg(t, 11.65, 12.40) * (1 - seg(t, 17.95, 19.10));
  assembly.innerLiner.visible = linerFade < 0.85;
  interiorFill.intensity = lerp(2.2, 3.2, sep + linerFade * 0.6);

  // 3. Pressure differential & 3D force vector animation (unobstructed hero view!)
  const psiCruise = 8.2;
  const psiDrop = eio(seg(t, 17.95, 19.65));
  const pressurePsi = psiCruise * (1 - psiDrop);

  const vecAppear = eo(seg(t, 11.75, 12.60)) * (1 - seg(t, 17.80, 18.70));
  assembly.vectorGroup.visible = vecAppear > 0.02;
  if (assembly.vectorGroup.visible) {
    assembly.vectorGroup.position.z = doorExplodeZ - 0.06;
    mats.vectorGlow.opacity = 0.94 * vecAppear;
    for (const arr of assembly.arrows) {
      const pulse = Math.sin((t * 4.5 + arr.phase) * Math.PI) * 0.035;
      arr.mesh.position.z = -0.12 + pulse;
      const sc = 0.78 + 0.24 * vecAppear;
      arr.mesh.scale.set(sc, sc, sc);
    }
  }

  // 4. Camera & moving rim light
  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.8, cy + 1.8, -cz * 0.9);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, pressurePsi);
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
