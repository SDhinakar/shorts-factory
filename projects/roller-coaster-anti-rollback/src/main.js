// Roller Coaster Anti-Rollback Shark Fins Animation & Camera Track (22.24s @ 24fps, audio-driven)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildCoasterAssembly, createMaterials } from './parts.js';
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
const assembly = buildCoasterAssembly(mats);
scene.add(assembly.root);

// Wide-safe camera framing (cz >= 3.55 @ 36° FOV) keeping full rotated car, chain, shark fins & vectors uncropped
const camTrack = track([
  [0.00, [-0.55, 0.62, 3.95, 0.00, 0.14, 0.00, 36]],
  [4.40, [-0.45, 0.56, 3.85, 0.00, 0.14, 0.00, 36]],
  [8.10, [0.05, 0.38, 3.70, 0.02, 0.12, 0.00, 36]],
  [9.20, [0.10, 0.28, 3.48, 0.04, 0.12, 0.00, 36]],  // Beat 3 crystal-clear unobstructed shark fins + sawtooth steps!
  [12.90, [0.05, 0.26, 3.45, 0.04, 0.12, 0.00, 36]],
  [14.00, [0.15, 0.34, 3.60, 0.02, 0.14, 0.00, 36]], // Beat 4 lock + gravity vs tooth wall vectors cleanly inside margins!
  [17.30, [0.10, 0.32, 3.55, 0.02, 0.14, 0.00, 36]],
  [22.24, [0.00, 0.34, 3.75, 0.00, 0.14, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

// Deterministic chain snap, tooth click-clacks, and cut-synced impacts for mix.py
window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.65, type: 'click', pan: -0.1, gain: 0.65 },
  { t: 1.25, type: 'click', pan: 0.1, gain: 0.65 },
  { t: 1.65, type: 'snap', pan: 0.0, gain: 0.95 }, // Haul chain snap!
  { t: 4.46, type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: 4.54, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 8.13, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 8.22, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: 8.80, type: 'click', pan: -0.15, gain: 0.80 },
  { t: 9.45, type: 'click', pan: 0.15, gain: 0.80 },
  { t: 10.10, type: 'click', pan: -0.15, gain: 0.80 },
  { t: 10.75, type: 'click', pan: 0.15, gain: 0.80 },
  { t: 11.40, type: 'click', pan: -0.15, gain: 0.80 },
  { t: 12.05, type: 'click', pan: 0.15, gain: 0.80 },
  { t: 12.94, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 13.02, type: 'impact', pan: 0.0, gain: 0.85 },
  { t: 14.05, type: 'anvil', pan: 0.0, gain: 0.98 }, // Hard steel bite dead stop!
  { t: 17.31, type: 'impact', pan: 0.0, gain: 0.75 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. Haul chain snap at t = 1.65s!
  const snapAmt = eo(seg(t, 1.60, 2.25));
  assembly.chainLeft.position.x = -snapAmt * 0.42;
  assembly.chainLeft.rotation.z = snapAmt * 0.25;
  assembly.chainRight.position.x = snapAmt * 0.45;
  assembly.chainRight.rotation.z = -snapAmt * 0.18;
  assembly.chainLeft.visible = snapAmt < 0.92;

  // 2. Track sawtooth rack climbs steadily up until 12.6s, then slips backward 4cm & LOCKS dead still at 14.05s!
  let rackScroll = 0;
  if (t < 12.60) {
    // Climbing uphill: rack slides left (-X) smoothly at 0.34 m/s (~1.54 teeth/sec!)
    rackScroll = Math.min(t, 12.60) * 0.34;
  } else {
    // Backward slip: rack shifts forward (+X relative to car!) ~0.07m until shark fin tip slams tooth step wall at 14.05s!
    const slipBack = eio(seg(t, 12.94, 14.05)) * 0.075;
    rackScroll = 12.60 * 0.34 - slipBack;
  }
  const modScroll = ((rackScroll % assembly.PITCH) + assembly.PITCH) % assembly.PITCH;
  assembly.rackGroup.position.x = -modScroll;

  // 3. Wheels rotate matching track scroll cleanly
  const wheelSpin = -rackScroll / 0.075;
  assembly.wheels.forEach(w => {
    w.rotation.y = wheelSpin;
  });

  // 4. Cutaway side skirt + front rail + front wheels open cleanly at Beat 3 exposing shark fins & sawtooth rack!
  const cutOpen = eio(seg(t, 8.13, 9.05));
  assembly.sideSkirt.position.z = lerp(0.27, 0.72, cutOpen);
  assembly.sideSkirt.visible = cutOpen < 0.85;
  assembly.railFront.visible = cutOpen < 0.85;
  assembly.frontWheels.forEach(w => {
    w.visible = cutOpen < 0.85;
  });

  // 5. Shark-Fin Pivot Angles: rhythmically climb ramps (-0.34 rad up) while climbing, then SLAM straight (0.0 rad) into step wall!
  const climbPhase = (modScroll / assembly.PITCH); // 0..1 tooth phase
  const climbLift = t < 12.60 ? Math.max(0, Math.sin(climbPhase * Math.PI)) * -0.34 : 0.0;
  const phase2 = ((modScroll + 0.11) % assembly.PITCH) / assembly.PITCH;
  const climbLift2 = t < 12.60 ? Math.max(0, Math.sin(phase2 * Math.PI)) * -0.34 : 0.0;
  const lockSettle = eio(seg(t, 12.94, 14.05));

  assembly.fin1.rotation.z = lerp(climbLift, 0.02, lockSettle);
  assembly.fin2.rotation.z = lerp(climbLift2, 0.02, lockSettle);

  // Car chassis micro-jolt when fin slams into solid steel step wall at t=14.05s!
  const catchImpact = Math.sin(seg(t, 14.02, 14.40) * Math.PI) * -0.025;
  assembly.carGroup.position.x = catchImpact;

  // 6. Stress Glow & Threat Inversion Vectors (Beat 4 & Beat 5)
  const lockAmt = eo(seg(t, 13.85, 14.50));
  mats.sharkFin.emissive.setHex(0xff4d1a);
  mats.sharkFin.emissiveIntensity = lockAmt * 0.42;
  lockGlow.intensity = lockAmt * 0.85;

  const vecVis = seg(t, 13.05, 13.85);
  assembly.vectorGroup.visible = vecVis > 0.02;
  if (assembly.vectorGroup.visible) {
    mats.vectorGrav.opacity = 0.94 * vecVis;
    mats.vectorLock.opacity = 0.96 * vecVis;
    const pulse = Math.sin(t * 4.5 * Math.PI) * 0.026 * vecVis;
    assembly.gravArrow.position.x = 0.28 - Math.abs(pulse);
    assembly.lockArrow.position.x = -0.34 + Math.abs(pulse);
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

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, t < 1.65, t >= 14.05);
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
