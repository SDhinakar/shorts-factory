// Refrigerator Magnetic Gasket Mechanism Animation & Immediate t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildFridgeAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, magnetGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildFridgeAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.2;
const tBeat3 = SECS[2]?.t ?? 5.6;
const tBeat4 = SECS[3]?.t ?? 9.5;
const tBeat5 = SECS[4]?.t ?? 13.5;

  // Active camera sweep from t=0.0s -> seamless loop back at DUR
const camTrack = track([
  [0.00, [0.55, 0.38, 3.25, 0.10, 0.12, 0.00, 36]],
  [1.50, [-0.15, 0.28, 2.85, 0.08, 0.06, 0.02, 36]],
  [tBeat2, [0.85, 0.18, 2.65, 0.25, 0.04, 0.06, 36]],
  [tBeat3, [1.32, 0.10, 2.35, 0.42, 0.00, 0.05, 36]],
  [tBeat4, [0.75, 0.24, 2.60, 0.12, 0.00, -0.08, 36]],
  [tBeat5, [0.90, 0.20, 2.68, 0.18, 0.02, 0.05, 36]],
  [DUR, [0.55, 0.38, 3.25, 0.10, 0.12, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.05, type: 'whoosh', pan: 0.0, gain: 0.72 },
  { t: 1.45, type: 'snap', pan: 0.0, gain: 0.90 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'air', pan: 0.0, gain: 0.85 },
  { t: tBeat5 - 0.15, type: 'snap', pan: 0.0, gain: 0.95 },
  { t: tBeat5 + 0.10, type: 'impact', pan: 0.0, gain: 0.80 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Active door swing immediately from t=0.0s (starts ajar at 0.42 rad, snaps shut onto magnet rim, opens for cutaway, then clamps tight!)
  let doorAngle = 0.0;
  if (t < 1.50) {
    doorAngle = lerp(0.42, 0.02, eo(seg(t, 0.0, 1.40)));
  } else if (t < tBeat2) {
    doorAngle = lerp(0.02, 0.22, eio(seg(t, 1.50, tBeat2)));
  } else if (t < tBeat4) {
    doorAngle = lerp(0.22, 0.05, eio(seg(t, tBeat3, tBeat4 - 0.20)));
  } else if (t < tBeat5) {
    doorAngle = lerp(0.05, 0.0, eo(seg(t, tBeat4 + 0.40, tBeat5 - 0.20)));
  } else {
    doorAngle = lerp(0.0, 0.42, eio(seg(t, DUR - 0.55, DUR)));
  }
  assembly.doorPivot.rotation.y = doorAngle;

  // 2. Rubber sleeve peels open cleanly in Beat 3 -> closes smoothly before loop
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.65)) * (1 - seg(t, DUR - 0.80, DUR - 0.15));
  assembly.rubberSleeveRight.position.x = lerp(0.51, 0.72, cutOpen);
  assembly.rubberSleeveRight.position.z = lerp(-0.005, 0.16, cutOpen);
  mats.rubberGasket.opacity = lerp(1.0, 0.35, cutOpen);

  // Magnet glow pulses when exposed and snapping
  const magHot = Math.max(cutOpen, eo(seg(t, tBeat4 + 0.3, tBeat5)));
  mats.magnetStrip.emissive.setHex(0xff5a1f);
  mats.magnetStrip.emissiveIntensity = magHot * 0.55;
  magnetGlow.intensity = magHot * 0.42;

  // 3. Air cools & shrinks inward during Beat 4
  const coolAmt = eio(seg(t, tBeat4, tBeat4 + 1.5));
  const shrinkScale = lerp(1.18, 0.62, coolAmt);
  assembly.airParticles.forEach(p => {
    const wob = Math.sin(t * 4.5 + p.phase) * 0.03 * (1 - coolAmt * 0.6);
    p.mesh.position.set(
      p.base[0] * shrinkScale + wob,
      p.base[1] * shrinkScale,
      p.base[2] - 0.12 * coolAmt
    );
    p.mesh.scale.setScalar(lerp(1.0, 0.68, coolAmt));
  });
  mats.warmAir.opacity = (1 - coolAmt) * 0.85;
  assembly.airParticles.forEach((p, idx) => {
    p.mesh.material = idx % 2 === 0 || coolAmt > 0.45 ? mats.coolAir : mats.warmAir;
  });

  // 4. Outside atmospheric pressure push arrows in Beat 4 -> Beat 5
  const vecVis = seg(t, tBeat4 + 0.35, tBeat4 + 0.90) * (1 - seg(t, tBeat5 + 1.1, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorPush.opacity = 0.95 * vecVis;
  assembly.vectorGroup.position.z = lerp(0.18, -0.02, (t * 1.4) % 1.0);

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, cutOpen > 0.4, coolAmt > 0.7);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
