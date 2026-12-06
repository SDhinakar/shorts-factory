// Revolving Door Centrifugal Governor Animation & Strong t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildRevolvingDoorAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, brakeGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildRevolvingDoorAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.1;
const tBeat3 = SECS[2]?.t ?? 5.4;
const tBeat4 = SECS[3]?.t ?? 9.2;
const tBeat5 = SECS[4]?.t ?? 13.0;

// Strong sweep between t=0.00 and t=0.85 for >=8.0 mean pixel diff & seamless 0.000 loop delta at DUR
const camTrack = track([
  [0.00, [0.80, 0.78, 3.25, 0.00, 0.14, 0.00, 36]],
  [0.85, [-0.35, 0.54, 2.85, 0.00, 0.08, 0.00, 36]],
  [tBeat2, [-0.42, 0.35, 2.75, 0.00, 0.02, 0.00, 36]],
  [tBeat3, [0.35, -0.02, 2.30, 0.00, -0.26, 0.02, 36]],
  [tBeat4, [-0.12, -0.08, 2.18, 0.00, -0.34, 0.02, 36]],
  [tBeat5, [0.55, 0.18, 2.65, 0.05, -0.22, 0.00, 36]],
  [DUR, [0.80, 0.78, 3.25, 0.00, 0.14, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'whirl', pan: 0.0, gain: 0.75 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whirl', pan: 0.0, gain: 0.86 },
  { t: tBeat5 + 0.06, type: 'drag', pan: 0.0, gain: 0.96 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // Smooth fast spin in Beats 1-4, clamped gracefully by brake drag in Beat 5
  const overspeed = eo(seg(t, tBeat4 - 0.2, tBeat5 - 0.3)) * (1 - seg(t, tBeat5, DUR));
  const spinPhase = t * 2.8 + overspeed * 1.4 - seg(t, tBeat5, DUR) * 0.6;
  assembly.rotorGroup.rotation.y = spinPhase;

  // Weighted shoes slide/fling radially outward under centrifugal force in Beat 4 & press drum wall in Beat 5
  const initPulse = Math.sin(seg(t, 0.0, 1.2) * Math.PI) * 0.45;
  const flingAmt = Math.max(initPulse, eio(seg(t, tBeat4 + 0.1, tBeat4 + 1.1))) * (1 - seg(t, DUR - 0.6, DUR));
  const spread = lerp(0.24, 0.47, flingAmt);
  assembly.shoeLeft.position.x = -spread;
  assembly.shoeRight.position.x = spread;
  assembly.tensionSpring.scale.y = spread / 0.24;

  const isGoverned = t >= tBeat5 && t < DUR - 0.5;
  mats.shoePad.emissiveIntensity = lerp(0.32, 0.85, flingAmt);
  brakeGlow.intensity = lerp(0.25, 0.95, flingAmt);

  const vecVis = seg(t, tBeat4 + 0.25, tBeat4 + 0.80) * (1 - seg(t, DUR - 0.5, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorDrag.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, flingAmt > 0.5, isGoverned);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
