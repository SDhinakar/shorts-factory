// Escalator Comb-Plate Trip Switch Animation & Low-Angle Diagonal Pit Camera Track (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildEscalatorAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, tripGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildEscalatorAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 4.2;
const tBeat3 = SECS[2]?.t ?? 7.6;
const tBeat4 = SECS[3]?.t ?? 11.8;
const tBeat5 = SECS[4]?.t ?? 15.8;

// Low-angle diagonal escalator view -> below-floor pit cutaway -> brake caliper zoom
const camTrack = track([
  [0.00, [-0.55, 0.42, 3.25, 0.12, 0.04, 0.00, 35]],
  [tBeat2, [0.45, 0.12, 3.15, 0.25, -0.02, 0.00, 35]],
  [tBeat3, [0.22, 0.08, 2.75, 0.28, 0.02, 0.06, 35]],
  [tBeat4, [0.18, 0.12, 2.65, 0.25, 0.04, 0.06, 35]],
  [tBeat5, [0.55, -0.04, 2.58, 0.45, -0.08, 0.06, 35]],
  [DUR, [-0.55, 0.42, 3.25, 0.12, 0.04, 0.00, 35]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.40, type: 'hum', pan: 0.0, gain: 0.65 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: tBeat2 + 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.85, type: 'switch', pan: 0.0, gain: 0.94 },
  { t: tBeat5 + 0.15, type: 'brake', pan: 0.0, gain: 0.98 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  const tTrip = tBeat4 + 0.85;
  const tBrake = tBeat5 + 0.15;

  // Escalator steps & drive disc climb steadily until microswitch trips at tTrip!
  const moveT = Math.min(t, tTrip + 0.25);
  const stepPhase = (moveT * 0.45) % 1.0;
  assembly.steps.forEach((s, idx) => {
    const p = ((idx / 6) + stepPhase) % 1.0; // 0..1 diagonal -> flat
    const x = lerp(-0.95, 0.20, p);
    const y = x < -0.15 ? lerp(-0.34, 0.14, (x + 0.95) / 0.80) : 0.14;
    s.group.position.set(x, y, 0);
  });

  // Drive disc spins until brake clamps dead!
  assembly.driveDisc.rotation.z = -moveT * 8.5;

  // Sneaker glides toward comb plate, nudges teeth in Beat 4
  const shoeX = lerp(-0.32, 0.02, eo(seg(t, 0.2, tTrip)));
  const liftAmt = eo(seg(t, tBeat4 + 0.35, tTrip + 0.1));
  assembly.shoeGroup.position.set(shoeX, 0.25 + liftAmt * 0.04, 0.04);

  // Floor cover opens cleanly at Beat 3
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.75));
  assembly.floorCover.position.y = lerp(0.14, 0.65, cutOpen);
  assembly.floorCover.visible = cutOpen < 0.85;

  // Comb plate tilts up slightly (3mm exaggerated for visibility) & switch pin drops!
  assembly.combPivot.rotation.z = -liftAmt * 0.14;
  assembly.switchPin.position.y = lerp(0.09, 0.055, liftAmt);

  mats.switchOrange.emissiveIntensity = 0.45 + liftAmt * 1.4;
  tripGlow.intensity = liftAmt * 0.95;

  // Caliper pads clamp drive disc in Beat 5!
  const clampAmt = eo(seg(t, tBeat5, tBrake + 0.35));
  assembly.caliperTop.position.y = lerp(0.06, -0.04, clampAmt);
  assembly.caliperBot.position.y = lerp(-0.30, -0.22, clampAmt);
  mats.discSteel.emissive.setHex(0xff4d1a);
  mats.discSteel.emissiveIntensity = clampAmt * 0.38;

  const vecVis = seg(t, tBeat4 + 0.2, tBeat4 + 0.8) * (1 - seg(t, tBeat5 + 0.9, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorLift.opacity = 0.94 * vecVis;
  mats.vectorBrake.opacity = 0.96 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, liftAmt > 0.5, clampAmt > 0.8);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
