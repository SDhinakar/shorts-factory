// Car Seatbelt Locking Mechanism Animation & Immediate t=0.0s Active Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildSeatbeltAssembly, createMaterials } from './parts.js';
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
const assembly = buildSeatbeltAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.2;
const tBeat3 = SECS[2]?.t ?? 5.8;
const tBeat4 = SECS[3]?.t ?? 9.8;
const tBeat5 = SECS[4]?.t ?? 13.8;

// Active camera sweep starting immediately at t=0.0s -> seamless loop back at DUR
const camTrack = track([
  [0.00, [0.45, 0.48, 3.25, 0.08, 0.25, 0.02, 36]],
  [1.60, [-0.15, 0.36, 2.95, 0.04, 0.16, 0.02, 36]],
  [tBeat2, [-0.30, 0.24, 2.85, 0.00, 0.12, 0.02, 36]],
  [tBeat3, [0.10, -0.02, 2.48, -0.02, -0.06, 0.04, 36]],
  [tBeat4, [0.18, -0.08, 2.38, -0.04, -0.08, 0.04, 36]],
  [tBeat5, [-0.12, 0.14, 2.45, -0.02, 0.10, 0.02, 36]],
  [DUR, [0.45, 0.48, 3.25, 0.08, 0.25, 0.02, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'glide', pan: 0.0, gain: 0.72 },
  { t: 1.55, type: 'lock', pan: 0.0, gain: 0.85 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.85, type: 'lock', pan: 0.0, gain: 0.98 },
  { t: tBeat5 + 0.05, type: 'impact', pan: 0.0, gain: 0.78 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  const tLock = tBeat4 + 0.85;
  // 1. Active motion right at t=0.0s: spool spins & webbing glides upward cleanly!
  // Brief yank lock demo at t=1.55..2.05, then glides again until main Beat 4 crash lock!
  let spinTime = t;
  if (t > 1.55 && t < 2.10) {
    spinTime = 1.55;
  } else if (t >= 2.10) {
    spinTime = Math.min(t - 0.55, tLock - 0.55);
  }
  assembly.spoolGroup.rotation.z = spinTime * 3.8;

  const strapSlide = (spinTime * 0.45) % 1.0;
  assembly.markers.forEach(m => {
    const p = (m.phase + strapSlide) % 1.0;
    m.mesh.position.set(0.17, lerp(0.02, 0.88, p), 0.02);
  });

  // 2. Front cover opens cleanly at Beat 3
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.65));
  assembly.frontCover.position.z = lerp(0.18, 0.75, cutOpen);
  assembly.frontCover.visible = cutOpen < 0.85;

  // 3. Weighted steel ball swings forward/up cup ramp & tilts lock bar into spool teeth!
  const yankBrief = Math.sin(seg(t, 1.45, 2.05) * Math.PI) * 0.8;
  const crashAmt = eo(seg(t, tBeat4 + 0.20, tLock));
  const trip = Math.max(yankBrief, crashAmt);

  assembly.ballGroup.position.set(lerp(-0.04, 0.08, trip), lerp(-0.22, -0.11, trip), 0.04);
  assembly.lockPivot.rotation.z = lerp(-0.18, 0.34, trip);

  mats.spoolSteel.emissive.setHex(0xff4d1a);
  mats.spoolSteel.emissiveIntensity = crashAmt * 0.42;
  lockGlow.intensity = crashAmt * 0.90;

  const vecVis = seg(t, tBeat4 + 0.15, tBeat4 + 0.70) * (1 - seg(t, tBeat5 + 0.9, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorPull.opacity = 0.94 * vecVis;
  mats.vectorJam.opacity = 0.96 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, trip > 0.4, crashAmt > 0.8);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
