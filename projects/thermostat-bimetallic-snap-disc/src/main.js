// Thermostat Bimetallic Snap Disc Animation & Strong t=0.0s Motion (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildThermostatAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, arcGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildThermostatAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 2.1;
const tBeat3 = SECS[2]?.t ?? 5.4;
const tBeat4 = SECS[3]?.t ?? 9.2;
const tBeat5 = SECS[4]?.t ?? 13.0;

// Wide opening sweep + exact start/end loop coordinates (max delta == 0.000)
const camTrack = track([
  [0.00, [-0.62, 0.44, 2.85, 0.00, 0.02, 0.00, 36]],
  [0.85, [0.30, 0.25, 2.55, 0.04, 0.00, 0.00, 36]],
  [tBeat2, [0.42, 0.14, 2.35, 0.10, -0.02, 0.00, 36]],
  [tBeat3, [-0.25, 0.06, 1.98, 0.02, 0.00, 0.02, 36]],
  [tBeat4, [0.18, 0.04, 1.92, 0.14, -0.02, 0.02, 36]],
  [tBeat5, [0.45, -0.05, 2.15, 0.24, -0.04, 0.00, 36]],
  [DUR, [-0.62, 0.44, 2.85, 0.00, 0.02, 0.00, 36]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'snap', pan: 0.0, gain: 0.85 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.84 },
  { t: tBeat3 + 0.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'hum', pan: 0.0, gain: 0.82 },
  { t: tBeat5 + 0.05, type: 'snap', pan: 0.0, gain: 0.98 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // Opening demo snap + Beat 4 thermal bow + Beat 5 full upward snap break!
  const initSnap = Math.sin(seg(t, 0.0, 1.1) * Math.PI);
  const heatBow = eio(seg(t, tBeat4, tBeat5 - 0.1)) * (1 - seg(t, DUR - 0.6, DUR));
  const snapOpen = eo(seg(t, tBeat5 - 0.08, tBeat5 + 0.25)) * (1 - seg(t, DUR - 0.55, DUR));

  // Position articulated 10-segment bimetallic blade cleanly from left anchor (-0.42, 0.0)
  const archDip = lerp(-0.08, 0.16, Math.max(initSnap * 0.75, snapOpen));
  const endTipY = lerp(-0.08, 0.26, Math.max(initSnap * 0.85, snapOpen)) + heatBow * 0.04;
  let lastX = -0.42;
  let lastY = 0.0;
  for (let i = 0; i < assembly.segments.length; i++) {
    const u = (i + 0.5) / assembly.segments.length;
    const x = lerp(-0.42, 0.42, u);
    const bowCurve = Math.sin(u * Math.PI) * archDip * 0.65;
    const y = lerp(0.0, endTipY, u * u) + bowCurve;
    const dx = x - lastX;
    const dy = y - lastY;
    const sg = assembly.segments[i];
    sg.position.set(x, y, 0.0);
    sg.rotation.z = Math.atan2(dy, dx);
    lastX = x;
    lastY = y;
  }
  assembly.tipContact.position.set(0.42, endTipY, 0.0);

  // Contact spark glow drops to zero cleanly the instant air gap opens!
  const closed = snapOpen < 0.25 && initSnap < 0.35;
  mats.contactSilver.emissiveIntensity = closed ? 0.55 : 0.04;
  arcGlow.intensity = closed ? 0.55 : 0.08;
  mats.brassStrip.emissiveIntensity = lerp(0.22, 0.62, heatBow);

  // Rising warm air beads
  assembly.heatBeads.forEach(b => {
    const p = (t * 0.85 + b.phase) % 1.0;
    b.mesh.position.set(b.x, lerp(-0.48, 0.42, p), -0.06);
    b.mesh.scale.setScalar(lerp(0.6, 1.25, heatBow));
  });

  const vecVis = seg(t, tBeat5 - 0.1, tBeat5 + 0.4) * (1 - seg(t, DUR - 0.5, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorFlip.opacity = 0.95 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, heatBow > 0.45, snapOpen > 0.5);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
