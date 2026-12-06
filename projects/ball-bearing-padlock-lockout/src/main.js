// Ball Bearing Padlock Deadlock Animation & Immediate t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildPadlockAssembly, createMaterials } from './parts.js';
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
const assembly = buildPadlockAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.2;
const tBeat3 = SECS[2]?.t ?? 5.6;
const tBeat4 = SECS[3]?.t ?? 9.5;
const tBeat5 = SECS[4]?.t ?? 13.5;

const camTrack = track([
  [0.00, [-0.48, 0.36, 3.05, 0.00, 0.05, 0.00, 36]],
  [1.40, [0.16, 0.24, 2.70, 0.00, 0.02, 0.00, 36]],
  [tBeat2, [-0.28, 0.14, 2.45, 0.00, 0.02, 0.00, 36]],
  [tBeat3, [0.18, 0.04, 2.05, 0.00, -0.02, 0.02, 36]],
  [tBeat4, [0.00, -0.04, 1.95, 0.00, -0.06, 0.02, 36]],
  [tBeat5, [-0.30, -0.22, 2.40, 0.00, -0.18, 0.00, 36]],
  [DUR, [-0.48, 0.36, 3.05, 0.00, 0.05, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'deadlock', pan: 0.0, gain: 0.90 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'scrape', pan: 0.0, gain: 0.78 },
  { t: tBeat4 + 0.35, type: 'deadlock', pan: 0.0, gain: 0.98 },
  { t: tBeat5 + 0.15, type: 'impact', pan: 0.0, gain: 0.76 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Immediate shackle drop & ball wedge motion at t=0.0s (starts slightly raised 0.24, slams shut by t=0.65!)
  const slamClose = eo(seg(t, 0.0, 0.65));
  const tugPulse = Math.sin(seg(t, 0.9, 1.8) * Math.PI) * 0.025 + Math.sin(seg(t, tBeat4 + 0.6, tBeat4 + 1.5) * Math.PI) * 0.025;
  const keyRelease = eio(seg(t, tBeat5 + 0.3, tBeat5 + 1.4)) * (1 - seg(t, DUR - 0.5, DUR));

  assembly.shackleGroup.position.y = lerp(0.24, 0.0, slamClose) + tugPulse + keyRelease * 0.18;

  // Dual steel balls push radially outward into shackle notches as center bar locks them
  const barDrop = eio(seg(t, tBeat4, tBeat4 + 0.75)) * (1 - keyRelease);
  const ballX = lerp(0.105, 0.178, slamClose) - keyRelease * 0.055;
  assembly.ballLeft.position.x = -ballX;
  assembly.ballRight.position.x = ballX;

  assembly.actuatorGroup.position.y = lerp(0.14, -0.05, Math.max(slamClose * 0.6, barDrop)) - keyRelease * 0.12;
  assembly.actuatorGroup.rotation.y = keyRelease * (Math.PI * 0.5);
  assembly.keyGroup.rotation.y = keyRelease * (Math.PI * 0.5);

  mats.actuatorSteel.emissive.setHex(0xff5a1f);
  mats.actuatorSteel.emissiveIntensity = barDrop * 0.42;
  lockGlow.intensity = barDrop * 0.65;

  const vecVis = seg(t, tBeat4 + 0.20, tBeat4 + 0.75) * (1 - seg(t, tBeat5 + 0.3, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorJam.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, barDrop > 0.5, keyRelease > 0.4);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
