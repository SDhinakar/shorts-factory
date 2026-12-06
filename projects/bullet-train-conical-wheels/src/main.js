// Bullet Train Conical Wheels 3D Parametric Cutaway (26.18s @ 24fps, character-free hero wheelset)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { makePost } from '/core/three/post.js';
import { DUR } from './timeline.js';
import { buildTrainAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const renderer = new THREE.WebGLRenderer({
  canvas: glCanvas,
  antialias: false,
  alpha: false,
  powerPreference: 'high-performance',
});
renderer.setSize(W, H, false);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.18;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();

function makeRadialBackdrop() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 210, 20, 256, 256, 360);
  g.addColorStop(0, '#32363e');
  g.addColorStop(0.55, '#191c22');
  g.addColorStop(1, '#0c0d10');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}
scene.background = makeRadialBackdrop();

const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 40);

scene.add(new THREE.HemisphereLight(0xe4eefc, 0x262c36, 1.35));

const keyLight = new THREE.DirectionalLight(0xfff1e0, 2.8);
keyLight.position.set(2.2, 3.2, 3.4);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(1024, 1024);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0x9bd2f8, 1.15);
fillLight.position.set(-2.6, 0.9, 1.8);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xaad0ff, 2.5);
scene.add(rimLight);

const mats = createMaterials();
const assembly = buildTrainAssembly(mats);
scene.add(assembly.root);

const post = makePost(renderer, scene, camera, W, H, {
  ssaa: 1.25,
  ao: true,
  aoRadius: 0.20,
  aoAmt: 0.65,
});
post.bloom.strength = 0.28;
post.bloom.threshold = 1.15;
post.dof.aper = 1.8;
post.dof.maxCoc = 6;

// Monotone camera track with >=4.1m Z distance (38° FOV) so FULL 1.28m wheelset & arrows fit inside 1080px margins!
const camTrack = track([
  [0.00, [-1.55, 1.35, 4.10, 0.00, 0.08, 0.00, 38]],
  [4.25, [-1.30, 1.22, 3.95, 0.00, 0.08, 0.00, 38]],
  [5.40, [0.68, 0.36, 2.48, 0.36, 0.04, 0.05, 36]],  // Beat 2 clear close-up of flange gap well below top card
  [8.80, [0.56, 0.32, 2.42, 0.36, 0.04, 0.05, 36]],
  [9.80, [0.22, 0.62, 4.25, 0.00, 0.08, 0.00, 38]],  // Beat 3 straight-front dual cone cutaway uncropped!
  [14.95, [0.00, 0.58, 4.20, 0.00, 0.08, 0.00, 38]],
  [16.00, [0.00, 1.85, 4.05, 0.00, 0.08, -0.10, 38]], // Beat 4 high oblique view showing outer vs inner arrows + R+dR!
  [21.10, [0.00, 1.75, 4.00, 0.00, 0.08, -0.10, 38]],
  [26.18, [0.00, 1.45, 4.10, 0.00, 0.08, 0.00, 38]],
]);

let lastTexts = [];
window.DUR = DUR;

// Scene-cut whooshes, flange-clearance pings & rail cadence SFX
window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 4.30, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 4.38, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 8.98, type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: 9.06, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: 9.80, type: 'ping', pan: 0.15, gain: 0.68 },
  { t: 15.04, type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: 15.12, type: 'impact', pan: 0.0, gain: 0.80 },
  { t: 16.50, type: 'curveWhoosh', pan: 0.25, gain: 0.78 },
  { t: 19.00, type: 'curveWhoosh', pan: -0.25, gain: 0.75 },
  { t: 21.19, type: 'impact', pan: 0.0, gain: 0.75 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  // 1. 200 MPH wheel spin + fast sleeper tie glide along Z in rolling phase (slower smooth inspect in Beat 3 cutaway)
  const spinSpeed = t >= 8.98 && t < 15.04 ? 1.8 : 14.0;
  const spinAngle = t * spinSpeed;
  // Scroll concrete ties smoothly toward +Z/-Z seamlessly every 0.40m
  const tieOffset = (t * (t >= 8.98 && t < 15.04 ? 0.6 : 4.4)) % 0.40;
  assembly.sleepers.forEach((sg, idx) => {
    const baseZ = (idx - 5) * 0.40;
    sg.position.z = ((baseZ - tieOffset + 2.2) % 4.4) - 2.2;
  });

  // 2. Beat 3 Cutaway Switch (solid spinning cones in Beats 1-2 -> razor cutaway front profile in Beats 3-5!)
  const isCutaway = t >= 8.98;
  assembly.wheelL.solidGroup.visible = !isCutaway;
  assembly.wheelR.solidGroup.visible = !isCutaway;
  assembly.wheelL.cutGroup.visible = isCutaway;
  assembly.wheelR.cutGroup.visible = isCutaway;

  if (!isCutaway) {
    // Rotate rolling solid wheels cleanly around local Y axis (which maps to world X axis!)
    assembly.wheelL.solidGroup.rotation.y = spinAngle;
    assembly.wheelR.solidGroup.rotation.y = -spinAngle;
  }

  // 3. Beat 4 Lateral Curve Shift + Circumference Differential + Self-Steering Yaw Back to Center!
  // Shift right (+0.070m) cleanly keeping flange ~6mm clear of right rail, then auto-center back to 0.00!
  const shiftOut = eio(seg(t, 15.04, 17.60));
  const steerBack = eio(seg(t, 18.40, 21.50));
  const loopWiggle = Math.sin(seg(t, 21.80, 25.60) * Math.PI) * 0.025;
  const latX = 0.072 * (shiftOut * (1 - steerBack)) + loopWiggle;
  const latOffsetMm = (latX / 0.072) * 14.0; // +/-14mm flange shift demo within 10mm gauge play
  const tiltRoll = -latX * 0.55; // Right climbs wider cone (+dY), Left drops onto narrower cone (-dY)
  const steerYaw = -0.095 * Math.sin(seg(t, 17.60, 21.30) * Math.PI);

  assembly.wheelsetPivot.position.set(latX, 0.165, 0);
  assembly.wheelsetPivot.rotation.set(0, steerYaw, tiltRoll);

  // 4. Rolling Circumference Highlight Rings & Speed Differential Arrows (Beat 4-5)
  const vecVis = seg(t, 15.30, 16.20);
  assembly.ringR.visible = vecVis > 0.02;
  assembly.ringL.visible = vecVis > 0.02;
  assembly.vectorGroup.visible = vecVis > 0.02;
  if (vecVis > 0.02) {
    // Dynamically resize glowing rolling circles at exact rail x = +/- 0.52m!
    const rScaleR = 1.0 + (latX / 0.072) * 0.16;
    const rScaleL = 1.0 - (latX / 0.072) * 0.16;
    assembly.ringR.scale.setScalar(rScaleR);
    assembly.ringL.scale.setScalar(rScaleL);
    assembly.ringR.position.y = 0.165 + (rScaleR - 1.0) * 0.245;
    assembly.ringL.position.y = 0.165 + (rScaleL - 1.0) * 0.245;

    mats.vectorOuter.opacity = 0.96 * vecVis;
    mats.vectorInner.opacity = 0.94 * vecVis;
    // Scale outer velocity arrow vs inner velocity arrow dynamically to match radius difference!
    assembly.arrowOuter.scale.set(1, 1, 0.85 + 0.50 * (latX / 0.072 + 0.35));
    assembly.arrowInner.scale.set(1, 1, 0.85 - 0.30 * (latX / 0.072));
    assembly.arrowSteer.position.x = 0.16 - Math.sin(t * 4.5) * 0.025;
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

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, 200, latOffsetMm);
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
