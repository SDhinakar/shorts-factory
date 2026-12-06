// Car Differential Spider Gears Animation & Immediate t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildDifferentialAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, gearGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildDifferentialAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.2;
const tBeat3 = SECS[2]?.t ?? 5.6;
const tBeat4 = SECS[3]?.t ?? 9.5;
const tBeat5 = SECS[4]?.t ?? 13.5;

const camTrack = track([
  [0.00, [0.45, 0.52, 3.35, 0.00, 0.02, 0.00, 36]],
  [1.40, [-0.22, 0.42, 3.05, 0.00, 0.00, 0.00, 36]],
  [tBeat2, [-0.35, 0.35, 2.85, -0.10, 0.00, 0.00, 36]],
  [tBeat3, [0.22, 0.25, 1.95, 0.00, 0.02, 0.00, 36]],
  [tBeat4, [-0.15, 0.20, 2.40, 0.00, 0.00, 0.00, 36]],
  [tBeat5, [0.48, 0.36, 2.75, 0.20, 0.02, 0.00, 36]],
  [DUR, [0.45, 0.52, 3.35, 0.00, 0.02, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'whir', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'shift', pan: 0.0, gain: 0.88 },
  { t: tBeat5 + 0.05, type: 'whir', pan: 0.0, gain: 0.85 },
];

// Integrate differential wheel phase cleanly so open-loop speed transitions never snap angles!
function wheelAngleDiff(t) {
  // Phase integral of split rate delta(t): active split in Beat 1 (0..2.2s) & Beat 5 (tBeat5..DUR), 0 in Beat 4 (straight)
  const s1 = t < tBeat3 ? 2.4 * Math.sin(Math.PI * clamp(t / tBeat3, 0, 1)) : 0.0;
  const s2 = t > tBeat5 - 0.2 ? 3.2 * eio(seg(t, tBeat5 - 0.2, tBeat5 + 0.8)) : 0.0;
  return (t < tBeat3 ? t * 1.3 : tBeat3 * 1.3) + (t > tBeat5 ? (t - tBeat5) * 2.6 : 0.0) + 0.1 * s1 + 0.1 * s2;
}

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  const carrierRot = t * 2.4;
  assembly.carrierGroup.rotation.x = carrierRot;
  assembly.pinionGroup.children[0].rotation.y = t * 5.2;

  const diffPhase = wheelAngleDiff(t);
  assembly.leftAxleGroup.rotation.x = carrierRot - diffPhase * 0.45;
  assembly.rightAxleGroup.rotation.x = carrierRot + diffPhase * 0.65;

  // Spider gears only spin about their own Y cross-pin when differential speed differs!
  assembly.spiderTop.rotation.y = diffPhase * 1.8;
  assembly.spiderBot.rotation.y = -diffPhase * 1.8;

  const isStraight = t >= tBeat4 - 0.1 && t < tBeat5 - 0.2;
  const isCorner = t >= tBeat5 - 0.2;

  mats.spiderOrange.emissiveIntensity = isCorner ? 0.68 : 0.35;
  gearGlow.intensity = isCorner ? 0.75 : 0.35;

  const vecVis = seg(t, tBeat5, tBeat5 + 0.55) * (1 - seg(t, DUR - 0.5, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorFast.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, isStraight, isCorner);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
