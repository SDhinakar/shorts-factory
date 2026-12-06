// Chainsaw Inertia Chain Brake Animation & Distinct Camera Sweep (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildSawAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, lockGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildSawAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 4.0;
const tBeat3 = SECS[2]?.t ?? 7.4;
const tBeat4 = SECS[3]?.t ?? 11.4;
const tBeat5 = SECS[4]?.t ?? 15.2;

// Distinct 3/4 bar-tip -> overhead/side clutch cutaway -> macro drum band lock camera track
const camTrack = track([
  [0.00, [0.95, 0.55, 3.65, 0.12, 0.05, 0.00, 38]],
  [tBeat2, [0.15, 0.45, 3.35, -0.05, 0.12, 0.00, 38]],
  [tBeat3, [-0.25, 0.52, 2.75, -0.18, 0.08, 0.08, 38]],
  [tBeat3 + 1.4, [-0.22, 0.44, 2.45, -0.18, 0.08, 0.08, 38]],
  [tBeat4, [-0.18, 0.40, 2.50, -0.18, 0.10, 0.08, 38]],
  [tBeat5, [-0.24, 0.34, 2.40, -0.22, 0.06, 0.08, 38]],
  [DUR, [0.95, 0.55, 3.65, 0.12, 0.05, 0.00, 38]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.45, type: 'saw', pan: 0.1, gain: 0.72 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: tBeat2 + 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.75, type: 'snap', pan: 0.0, gain: 0.94 },
  { t: tBeat5 + 0.15, type: 'clamp', pan: 0.0, gain: 0.98 },
];

function placeChainTooth(mesh, u) {
  const s = ((u % 1) + 1) % 1;
  // Oval track around bar: [-0.22 .. +0.835], y +-0.088
  if (s < 0.45) {
    const k = s / 0.45;
    mesh.position.set(lerp(-0.22, 0.835, k), 0.105, 0.02);
    mesh.rotation.z = 0;
  } else if (s < 0.50) {
    const a = ((s - 0.45) / 0.05) * Math.PI;
    mesh.position.set(0.835 + Math.sin(a) * 0.085, 0.02 + Math.cos(a) * 0.085, 0.02);
    mesh.rotation.z = -a;
  } else if (s < 0.95) {
    const k = (s - 0.50) / 0.45;
    mesh.position.set(lerp(0.835, -0.22, k), -0.065, 0.02);
    mesh.rotation.z = Math.PI;
  } else {
    const a = ((s - 0.95) / 0.05) * Math.PI;
    mesh.position.set(-0.22 - Math.sin(a) * 0.085, 0.02 - Math.cos(a) * 0.085, 0.02);
    mesh.rotation.z = Math.PI - a;
  }
}

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  const tLock = tBeat5 + 0.15;
  // Chain & clutch drum spin continuously up until Beat 5 lock, then freeze dead!
  const spinT = Math.min(t, tLock);
  const decel = t > tBeat4 + 0.75 ? (1 - 0.65 * seg(t, tBeat4 + 0.75, tLock)) : 1.0;
  const spinAngle = spinT * 11.5 * decel;
  assembly.drumGroup.rotation.z = -spinAngle;

  const chainOffset = spinT * 0.62;
  assembly.teeth.forEach(item => placeChainTooth(item.mesh, item.phase + chainOffset));

  // Kickback upward tilt in Beat 1 (hook) & Beat 4 (trigger)!
  const kick1 = Math.sin(seg(t, 0.9, 2.3) * Math.PI) * 0.28;
  const kick4 = eo(seg(t, tBeat4 + 0.15, tBeat4 + 0.85)) * 0.30 * (1 - seg(t, DUR - 0.6, DUR));
  assembly.sawGroup.rotation.z = kick1 + kick4;

  // Clutch cover slides off cleanly at Beat 3
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.75));
  assembly.clutchCover.position.z = lerp(0.18, 0.75, cutOpen);
  assembly.clutchCover.visible = cutOpen < 0.85;

  // Inertia guard weight snaps forward at tBeat4 + 0.75
  const tripAmt = eo(seg(t, tBeat4 + 0.70, tBeat4 + 1.15));
  assembly.guardPivot.rotation.z = lerp(0.18, -0.45, tripAmt);

  // Steel wrap band tightens cleanly around clutch drum!
  const clampAmt = eo(seg(t, tBeat4 + 0.95, tLock + 0.35));
  const bandScale = lerp(1.16, 0.95, clampAmt);
  assembly.brakeBand.scale.set(bandScale, bandScale, 1.0);

  mats.drumSteel.emissive.setHex(0xff4d1a);
  mats.drumSteel.emissiveIntensity = clampAmt * 0.42;
  lockGlow.intensity = clampAmt * 0.90;

  const vecVis = seg(t, tBeat4 + 0.15, tBeat4 + 0.85) * (1 - seg(t, tBeat5 + 0.9, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorKick.opacity = 0.94 * vecVis;
  mats.vectorClamp.opacity = 0.96 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, tripAmt > 0.5, clampAmt > 0.8);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
