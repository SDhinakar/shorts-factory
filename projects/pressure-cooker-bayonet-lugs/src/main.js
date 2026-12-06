// Pressure Cooker Bayonet Lugs Animation & Camera Track (24fps, audio-driven via timeline.js)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildCookerAssembly, createMaterials } from './parts.js';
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
const assembly = buildCookerAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 4.0;
const tBeat3 = SECS[2]?.t ?? 7.4;
const tBeat4 = SECS[3]?.t ?? 11.4;
const tBeat5 = SECS[4]?.t ?? 15.2;

// Wide-safe vertical camera framing keeping full cooker, twist handle, 12 lugs & force vectors uncropped
const camTrack = track([
  [0.00, [-0.15, 0.72, 3.25, 0.00, 0.14, 0.00, 36]],
  [tBeat2, [0.35, 0.65, 3.30, 0.12, 0.16, 0.00, 36]],
  [tBeat3, [0.05, 0.44, 2.95, 0.00, 0.22, 0.18, 36]],
  [tBeat3 + 1.2, [0.00, 0.40, 2.82, 0.00, 0.22, 0.20, 36]],
  [tBeat4, [0.00, 0.38, 2.80, 0.00, 0.20, 0.20, 36]],
  [tBeat4 + 1.2, [0.05, 0.40, 2.88, 0.00, 0.20, 0.18, 36]],
  [tBeat5, [0.00, 0.44, 2.95, 0.00, 0.18, 0.14, 36]],
  [DUR, [-0.15, 0.72, 3.25, 0.00, 0.14, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.55, type: 'steam', pan: -0.1, gain: 0.75 },
  { t: 2.20, type: 'steam', pan: 0.1, gain: 0.70 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: tBeat2 + 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: tBeat3 + 0.85, type: 'click', pan: -0.15, gain: 0.85 },
  { t: tBeat3 + 1.55, type: 'click', pan: 0.15, gain: 0.88 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.04, type: 'impact', pan: 0.0, gain: 0.85 },
  { t: tBeat4 + 1.05, type: 'anvil', pan: 0.0, gain: 0.98 },
  { t: tBeat5 + 0.04, type: 'impact', pan: 0.0, gain: 0.75 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Pressure gauge needle climbs into red zone during Beat 1-2, stays high under pressure
  const pressAmt = eo(seg(t, 0.15, 3.20));
  assembly.needlePivot.rotation.z = lerp(0.85, -1.25, pressAmt);

  // 2. Steam puffs rise rhythmically in Beats 1-2, fade away cleanly for cutaway
  const steamVis = 1 - seg(t, tBeat3 - 0.25, tBeat3 + 0.30);
  assembly.steamGroup.visible = steamVis > 0.03;
  mats.steamPuff.opacity = 0.55 * steamVis;
  assembly.puffs.forEach((p, idx) => {
    const cyc = ((t * 1.4 + idx * 0.18) % 1.0);
    p.position.y = 0.52 + cyc * 0.45;
    p.scale.setScalar(0.65 + cyc * 0.75);
  });

  // 3. Front cutaway shroud slides down & vanishes at Beat 3 exposing all 12 bayonet teeth & pot hooks!
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.85));
  assembly.wallFront.position.y = lerp(0.0, -0.75, cutOpen);
  assembly.wallFront.visible = cutOpen < 0.88;

  // 4. Bayonet twist rotation: Beat 3 shows teeth sliding +15 deg (0.262 rad) cleanly under pot hooks!
  const twistProg = eio(seg(t, tBeat3 + 0.45, tBeat3 + 1.85));
  // Before Beat 3 lid appears locked; during Beat 3 demonstrate drop + twist into interlock!
  const demoAngle = t < tBeat3 ? 0.262 : lerp(0.0, 0.262, twistProg);
  assembly.lidGroup.rotation.y = demoAngle;

  // 5. Upward steam lift (Beat 4): lid rises 0.018m until teeth slam hard against underside of pot hooks!
  const liftAmt = eio(seg(t, tBeat4 + 0.15, tBeat4 + 1.05));
  const jolt = Math.sin(seg(t, tBeat4 + 1.02, tBeat4 + 1.38) * Math.PI) * 0.008;
  assembly.lidGroup.position.y = liftAmt * 0.014 + jolt;
  assembly.gasket.scale.y = lerp(1.0, 0.72, liftAmt);

  // 6. Clamping stress glow & force vectors in Beat 4-5
  const lockAmt = eo(seg(t, tBeat4 + 0.85, tBeat4 + 1.50));
  mats.lidTooth.emissive.setHex(0xff4d1a);
  mats.lidTooth.emissiveIntensity = lockAmt * 0.38;
  mats.hookSteel.emissive.setHex(0xff4d1a);
  mats.hookSteel.emissiveIntensity = lockAmt * 0.28;
  lockGlow.intensity = lockAmt * 0.90;

  const vecVis = seg(t, tBeat4 + 0.10, tBeat4 + 0.90) * (1 - seg(t, tBeat5 + 0.8, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  if (assembly.vectorGroup.visible) {
    mats.vectorSteam.opacity = 0.94 * vecVis;
    mats.vectorClamp.opacity = 0.96 * vecVis;
    const pulse = Math.sin(t * 4.5 * Math.PI) * 0.022 * vecVis;
    assembly.steamArrowL.position.y = 0.06 + Math.abs(pulse);
    assembly.steamArrowR.position.y = 0.06 + Math.abs(pulse);
    assembly.clampArrowFront.position.y = 0.68 - Math.abs(pulse);
  }

  // 7. Camera & moving rim light
  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(
    hudCtx,
    t,
    camera,
    assembly.anchors,
    W,
    H,
    t >= tBeat3 + 1.2,
    t >= tBeat4 + 1.05
  );
}

window.TEXTS = t => {
  updateSceneAndHud(t);
  return lastTexts;
};

window.render = function render(t) {
  updateSceneAndHud(t);
  post.composer.render();
};

window.READY = true;
window.render(0);
