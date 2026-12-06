// Microwave Door Metal Mesh Window Animation & Immediate t=0.0s Wave/Light Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildMicrowaveAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, cavityGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildMicrowaveAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.3;
const tBeat3 = SECS[2]?.t ?? 6.2;
const tBeat4 = SECS[3]?.t ?? 9.8;
const tBeat5 = SECS[4]?.t ?? 13.8;

// Active front-3/4 sweep -> right-side cavity cutaway -> macro mesh bounce -> seamless loop
const camTrack = track([
  [0.00, [0.55, 0.36, 3.15, 0.00, 0.02, 0.15, 35]],
  [1.60, [0.15, 0.28, 2.85, 0.00, 0.04, 0.22, 35]],
  [tBeat2, [0.85, 0.22, 2.80, 0.02, 0.02, 0.15, 35]],
  [tBeat3, [1.45, 0.20, 2.35, 0.00, 0.02, 0.10, 35]],
  [tBeat4, [1.10, 0.16, 2.25, 0.00, 0.02, 0.24, 35]],
  [tBeat5, [0.42, 0.24, 2.65, 0.00, 0.04, 0.32, 35]],
  [DUR, [0.55, 0.36, 3.15, 0.00, 0.02, 0.15, 35]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'hum', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.45, type: 'bounce', pan: 0.0, gain: 0.94 },
  { t: tBeat5 + 0.20, type: 'bounce', pan: 0.0, gain: 0.86 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Active motion from t=0.0s: turntable rotates, giant wave pulses/bounces off door, cyan light beams stream out!
  assembly.turntable.rotation.y = t * 1.4;

  const waveBounce = Math.abs(Math.sin(t * 2.8));
  assembly.heatWave.position.z = lerp(-0.18, 0.04, waveBounce);
  assembly.heatWave.rotation.z = t * 2.2;
  cavityGlow.intensity = 1.2 + 0.45 * Math.sin(t * 5.0);

  assembly.beams.forEach((bm, idx) => {
    const flow = (t * 1.8 + idx * 0.25) % 1.0;
    bm.position.z = lerp(0.28, 0.88, flow);
  });

  // 2. Right side cutaway wall opens cleanly at Beat 3
  const cutOpen = eio(seg(t, tBeat3 - 0.2, tBeat3 + 0.55));
  assembly.rightCutaway.position.x = lerp(0.53, 1.35, cutOpen);
  assembly.rightCutaway.visible = cutOpen < 0.85;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, t >= tBeat3, t >= tBeat4);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
