// Ballpoint Pen Retractable Cam Animation & Strong t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildClickPenAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, camGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildClickPenAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.1;
const tBeat3 = SECS[2]?.t ?? 5.4;
const tBeat4 = SECS[3]?.t ?? 9.2;
const tBeat5 = SECS[4]?.t ?? 13.0;

// Strong opening sweep + exact start/end loop coordinates (max delta == 0.000)
const camTrack = track([
  [0.00, [0.72, 0.25, 3.05, 0.00, -0.05, 0.00, 36]],
  [0.85, [-0.25, 0.16, 2.75, 0.00, -0.05, 0.00, 36]],
  [tBeat2, [-0.40, 0.30, 2.50, 0.00, 0.20, 0.00, 36]],
  [tBeat3, [0.35, 0.28, 2.05, 0.00, 0.24, 0.02, 36]],
  [tBeat4, [-0.18, 0.22, 1.96, 0.00, 0.20, 0.02, 36]],
  [tBeat5, [0.40, -0.32, 2.65, 0.00, -0.25, 0.00, 36]],
  [DUR, [0.72, 0.25, 3.05, 0.00, -0.05, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'click', pan: 0.0, gain: 0.85 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'slide', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.45, type: 'click', pan: 0.0, gain: 0.96 },
  { t: tBeat5 + 0.35, type: 'click', pan: 0.0, gain: 0.94 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // Two full click cycles:
  // Beat 1 (0..1.4s): immediate plunge down & cam spins 45° into shallow extended stop!
  // Beat 4 (tBeat4..tBeat5): second push drives slanted teeth & rotates another 45°
  // Beat 5: snaps into deep groove (retracted) cleanly before DUR!
  const click1 = Math.sin(seg(t, 0.0, 0.95) * Math.PI);
  const latch1 = eo(seg(t, 0.35, 0.95)) * (1 - seg(t, tBeat5 - 0.1, tBeat5 + 0.3));
  const click2 = Math.sin(seg(t, tBeat4, tBeat4 + 1.1) * Math.PI);
  const loopBack = seg(t, DUR - 0.5, DUR);

  const plungerPush = Math.max(click1 * 0.22, click2 * 0.24);
  assembly.plungerGroup.position.y = 0.58 - plungerPush;

  const camDrop = latch1 * 0.18 + click2 * 0.10;
  assembly.camGroup.position.y = 0.22 - camDrop;
  assembly.camGroup.rotation.y = (eo(seg(t, 0.30, 0.95)) * Math.PI * 0.25 + eo(seg(t, tBeat4 + 0.2, tBeat4 + 0.95)) * Math.PI * 0.25) * (1 - loopBack);

  assembly.springGroup.scale.y = lerp(1.0, 0.62, Math.max(latch1 * 0.8, click2));

  const isIndexing = click2 > 0.2 || click1 > 0.3;
  const isExtended = latch1 > 0.5 && click2 < 0.3;

  mats.camOrange.emissiveIntensity = isIndexing ? 0.68 : 0.36;
  camGlow.intensity = isIndexing ? 0.72 : 0.32;

  const vecVis = seg(t, tBeat4 + 0.15, tBeat4 + 0.65) * (1 - seg(t, tBeat5 + 0.4, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorSpin.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, isIndexing, isExtended);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
