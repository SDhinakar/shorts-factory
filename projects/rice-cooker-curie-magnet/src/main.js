// Rice Cooker Curie Magnet Animation & Immediate t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildRiceCookerAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, heatGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildRiceCookerAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.2;
const tBeat3 = SECS[2]?.t ?? 5.6;
const tBeat4 = SECS[3]?.t ?? 9.5;
const tBeat5 = SECS[4]?.t ?? 13.5;

const camTrack = track([
  [0.00, [0.42, 0.56, 3.05, 0.04, 0.14, 0.00, 36]],
  [1.40, [-0.18, 0.34, 2.75, 0.04, 0.05, 0.02, 36]],
  [tBeat2, [0.55, 0.02, 2.55, 0.10, -0.05, 0.02, 36]],
  [tBeat3, [0.15, -0.22, 2.18, 0.05, -0.14, 0.04, 36]],
  [tBeat4, [-0.25, -0.10, 2.25, 0.02, -0.08, 0.02, 36]],
  [tBeat5, [0.40, -0.24, 2.38, 0.16, -0.18, 0.04, 36]],
  [DUR, [0.42, 0.56, 3.05, 0.04, 0.14, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.05, type: 'simmer', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.05, type: 'impact', pan: 0.0, gain: 0.76 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'simmer', pan: 0.0, gain: 0.78 },
  { t: tBeat5 + 0.05, type: 'snap', pan: 0.0, gain: 0.98 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Immediate active bubbling + cook switch lever engagement at t=0.0s!
  const waterLeft = 1 - eo(seg(t, tBeat4 - 0.4, tBeat4 + 2.2));
  assembly.waterMesh.scale.y = Math.max(0.05, waterLeft);
  assembly.waterMesh.position.y = lerp(0.08, 0.20, waterLeft);
  mats.waterDisc.opacity = waterLeft * 0.56;

  assembly.bubbles.forEach((b, idx) => {
    const p = (t * 1.45 + b.phase) % 1.0;
    b.mesh.visible = waterLeft > 0.15;
    b.mesh.position.set(b.x, lerp(0.09, 0.52, p), b.z);
    b.mesh.scale.setScalar(lerp(0.65, 1.35, p) * Math.min(1, waterLeft * 2));
  });

  // 2. Heater base warms past 103°C in Beat 4 -> magnet loses orange glow!
  const overHeat = eio(seg(t, tBeat4, tBeat4 + 1.8)) * (1 - seg(t, DUR - 0.7, DUR));
  mats.heaterPlate.emissiveIntensity = lerp(0.25, 1.25, overHeat);
  mats.ferriteMagnet.emissiveIntensity = lerp(0.55, 0.04, overHeat);
  heatGlow.intensity = lerp(0.45, 1.45, overHeat);

  // 3. Spring-loaded plunger snaps down and flips switch lever up at Beat 5 -> loops smoothly cleanly before DUR!
  const engage = seg(t, 0.0, 0.70);
  const snapAmt = eo(seg(t, tBeat5 - 0.15, tBeat5 + 0.45)) * (1 - seg(t, DUR - 0.55, DUR));
  const dropY = lerp(0.02, -0.16, snapAmt) + (1 - engage) * -0.08;
  assembly.plungerGroup.position.y = -0.11 + dropY;
  assembly.springGroup.scale.y = lerp(0.68, 1.25, snapAmt);
  assembly.leverPivot.rotation.z = lerp(-0.22, 0.26, snapAmt) + (1 - engage) * 0.15;

  const vecVis = seg(t, tBeat4 + 0.35, tBeat5 + 0.20) * (1 - seg(t, tBeat5 + 1.4, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorPush.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, overHeat > 0.5, snapAmt > 0.7);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
