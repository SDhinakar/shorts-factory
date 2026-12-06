// Fighter Jet Canopy Detonation Cord Animation & Camera Track (24fps, audio-driven via timeline.js)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildCockpitAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, blastGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildCockpitAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 4.2;
const tBeat3 = SECS[2]?.t ?? 7.4;
const tBeat4 = SECS[3]?.t ?? 11.4;
const tBeat5 = SECS[4]?.t ?? 15.2;

// Wide-safe vertical camera framing keeping full jet nose, canopy arch, cord & ejection arc clear above y=1248 captions
const camTrack = track([
  [0.00, [0.35, 0.56, 3.65, 0.12, 0.10, 0.00, 36]],
  [tBeat2, [-0.15, 0.44, 3.45, -0.05, 0.10, 0.00, 36]],
  [tBeat3, [0.00, 0.52, 3.15, 0.00, 0.22, 0.00, 36]],
  [tBeat3 + 1.4, [0.05, 0.55, 3.05, 0.00, 0.24, 0.00, 36]],
  [tBeat4, [0.00, 0.50, 3.10, 0.00, 0.22, 0.00, 36]],
  [tBeat4 + 1.2, [0.08, 0.52, 3.20, 0.00, 0.20, 0.00, 36]],
  [tBeat5, [0.15, 0.62, 3.55, 0.00, 0.22, 0.00, 36]],
  [DUR, [0.35, 0.56, 3.65, 0.12, 0.10, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.45, type: 'jet', pan: -0.1, gain: 0.72 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: tBeat2 + 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 0.35, type: 'shatter', pan: 0.0, gain: 0.98 },
  { t: tBeat5 + 0.15, type: 'rocket', pan: 0.0, gain: 0.94 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Cutaway front cockpit panel slides down cleanly at Beat 3
  const cutOpen = eio(seg(t, tBeat3, tBeat3 + 0.75));
  assembly.frontWall.position.y = lerp(-0.04, -0.65, cutOpen);
  assembly.frontWall.visible = cutOpen < 0.85;

  // 2. Seat rocket arrow visible in Beat 2 (showing blocked upward path)
  const seatVecVis = seg(t, tBeat2, tBeat2 + 0.4) * (1 - seg(t, tBeat3 - 0.1, tBeat3 + 0.25));
  assembly.seatArrow.visible = seatVecVis > 0.02;
  mats.vectorRocket.opacity = 0.94 * seatVecVis;

  // 3. Detonation cord pulse + canopy shatter in Beat 4!
  const blastStart = tBeat4 + 0.35;
  const flash = Math.sin(seg(t, blastStart - 0.05, blastStart + 0.45) * Math.PI);
  const pulseIdle = 0.5 + 0.25 * Math.sin(t * 5.0);
  mats.detCord.emissiveIntensity = t >= blastStart
    ? Math.max(0.15, flash * 3.8)
    : (t >= tBeat3 ? 0.95 + pulseIdle : 0.45);
  blastGlow.intensity = Math.max(0.0, flash * 2.4);

  const shatterAmt = eo(seg(t, blastStart, blastStart + 1.25));
  assembly.canopyGroup.visible = shatterAmt < 0.18;
  mats.canopyGlass.opacity = lerp(0.42, 0.0, seg(t, blastStart, blastStart + 0.18));
  assembly.cordMesh.visible = shatterAmt < 0.65;

  // Shards burst outward and fade as powder
  assembly.shardGroup.visible = shatterAmt > 0.01 && shatterAmt < 0.98;
  if (assembly.shardGroup.visible) {
    mats.shardMat.opacity = 0.92 * (1 - seg(t, blastStart + 0.65, blastStart + 1.25));
    assembly.shards.forEach((s, idx) => {
      const dist = shatterAmt * (0.65 + (idx % 4) * 0.18);
      s.mesh.position.copy(s.base).addScaledVector(s.dir, dist);
      s.mesh.rotation.x += 0.12;
      s.mesh.scale.setScalar(Math.max(0.25, 1.0 - shatterAmt * 0.65));
    });
  }

  // Outward blast vectors appear during Beat 4
  const blastVecVis = seg(t, tBeat4 + 0.15, tBeat4 + 0.55) * (1 - seg(t, tBeat5, tBeat5 + 0.35));
  assembly.blastArrowL.visible = blastVecVis > 0.02;
  assembly.blastArrowR.visible = blastVecVis > 0.02;
  mats.vectorBlast.opacity = 0.96 * blastVecVis;
  assembly.vectorGroup.visible = assembly.seatArrow.visible || assembly.blastArrowL.visible;

  // 4. Pilot Ejection Seat rockets cleanly up in Beat 5, resetting subtly at end for loop
  const ejectProg = eio(seg(t, tBeat5 + 0.15, DUR - 0.55));
  const resetDrop = seg(t, DUR - 0.45, DUR);
  const seatLift = ejectProg * (1 - resetDrop) * 0.95;
  assembly.seatGroup.position.y = -0.08 + seatLift;
  const plumesOn = ejectProg > 0.02 && resetDrop < 0.6;
  assembly.plumeL.visible = plumesOn;
  assembly.plumeR.visible = plumesOn;
  if (plumesOn) {
    const flick = 0.85 + 0.25 * Math.sin(t * 28.0);
    assembly.plumeL.scale.y = flick;
    assembly.plumeR.scale.y = flick;
  }

  // 5. Camera & moving rim light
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
    t >= tBeat3,
    t >= blastStart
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
