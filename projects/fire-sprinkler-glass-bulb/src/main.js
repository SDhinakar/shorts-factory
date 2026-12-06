// Fire Sprinkler Glycerin Glass Bulb Animation & Vertical Macro Camera Track (24fps)
import * as THREE from 'three';
import { clamp, lerp, seg, eio, eo, track } from '/core/lib.js';
import { DUR, SECS } from './timeline.js';
import { createStudioScene } from './scene.js';
import { buildSprinklerAssembly, createMaterials } from './parts.js';
import { drawOverlay } from './overlay.js';

const glCanvas = document.getElementById('gl');
const hudCanvas = document.getElementById('hud');
const W = window.innerWidth || 1080;
const H = window.innerHeight || 1920;

hudCanvas.width = W;
hudCanvas.height = H;
const hudCtx = hudCanvas.getContext('2d');

const { scene, camera, rimLight, thermalGlow, post } = createStudioScene(glCanvas, W, H);
const mats = createMaterials();
const assembly = buildSprinklerAssembly(mats);
scene.add(assembly.root);

const tBeat2 = SECS[1]?.t ?? 4.2;
const tBeat3 = SECS[2]?.t ?? 7.6;
const tBeat4 = SECS[3]?.t ?? 11.8;
const tBeat5 = SECS[4]?.t ?? 15.8;

// Inverted vertical ceiling macro camera: low upward tilt -> pipe/bulb cutaway -> tight bubble crush -> spray pull-back
const camTrack = track([
  [0.00, [0.18, -0.35, 2.75, 0.00, 0.08, 0.00, 34]],
  [tBeat2, [-0.22, 0.25, 2.75, 0.00, 0.22, 0.00, 34]],
  [tBeat3, [0.00, 0.04, 2.05, 0.00, 0.06, 0.00, 34]],
  [tBeat4, [0.05, 0.02, 1.98, 0.00, 0.04, 0.00, 34]],
  [tBeat5, [0.00, -0.18, 2.85, 0.00, 0.00, 0.00, 34]],
  [DUR, [0.18, -0.35, 2.75, 0.00, 0.08, 0.00, 34]],
]);

let lastTexts = [];
window.DUR = DUR;

window.EV = [
  { t: 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: 0.45, type: 'fire', pan: 0.0, gain: 0.68 },
  { t: Math.max(0.1, tBeat2 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.80 },
  { t: tBeat2 + 0.04, type: 'impact', pan: 0.0, gain: 0.72 },
  { t: Math.max(0.1, tBeat3 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.85 },
  { t: tBeat3 + 0.04, type: 'impact', pan: 0.0, gain: 0.78 },
  { t: Math.max(0.1, tBeat4 - 0.06), type: 'whoosh', pan: 0.0, gain: 0.82 },
  { t: tBeat4 + 1.45, type: 'pop', pan: 0.0, gain: 0.98 },
  { t: tBeat5 + 0.05, type: 'spray', pan: 0.0, gain: 0.85 },
];

function updateSceneAndHud(t) {
  t = clamp(t, 0, DUR);

  const tPop = tBeat4 + 1.45;

  // 1. Rising heat embers below sprinkler before pop
  const emberVis = 1 - seg(t, tPop, tPop + 0.35);
  assembly.emberGroup.visible = emberVis > 0.03;
  mats.emberOrange.opacity = 0.82 * emberVis;
  assembly.embers.forEach((em, idx) => {
    const cyc = ((t * 1.5 + idx * 0.17) % 1.0);
    em.position.y = -0.68 + cyc * 0.48;
  });

  // 2. Pipe front cover opens at Beat 2-3 showing pressurized blue water column
  const pipeOpen = eio(seg(t, tBeat2 + 0.2, tBeat2 + 1.0));
  assembly.pipeFrontCover.position.z = lerp(0, 0.55, pipeOpen);
  assembly.pipeFrontCover.visible = pipeOpen < 0.85;

  // 3. Trapped air bubble shrinks from 1.0 -> 0.05 as heat swells red glycerin liquid in Beat 3-4!
  const heatAmt = eo(seg(t, tBeat3 + 0.3, tPop - 0.05));
  const bubbleScale = lerp(1.0, 0.08, heatAmt);
  assembly.airBubble.scale.setScalar(bubbleScale);
  mats.redFluid.emissiveIntensity = 0.75 + heatAmt * 1.35;
  thermalGlow.intensity = (0.3 + heatAmt * 1.2) * (1 - seg(t, tPop + 0.6, DUR));

  // 4. Glass bulb shatters outward at tPop!
  const shatterAmt = eo(seg(t, tPop, tPop + 1.0));
  assembly.bulbGroup.visible = t < tPop;
  assembly.shardGroup.visible = shatterAmt > 0.01 && shatterAmt < 0.96;
  if (assembly.shardGroup.visible) {
    mats.shardGlass.opacity = 0.92 * (1 - seg(t, tPop + 0.5, tPop + 1.0));
    assembly.shards.forEach((s, idx) => {
      s.mesh.position.set(0, -0.02, 0).addScaledVector(s.dir, shatterAmt * (0.45 + (idx % 3) * 0.14));
      s.mesh.rotation.x += 0.15;
    });
  }

  // 5. Pip cap drops out & water spray cone fans off brass star in Beat 5!
  const sprayOn = seg(t, tPop + 0.05, tPop + 0.40);
  assembly.pipCap.position.y = lerp(0.20, -0.55, sprayOn);
  assembly.pipCap.visible = sprayOn < 0.85;

  assembly.sprayGroup.visible = sprayOn > 0.04;
  if (assembly.sprayGroup.visible) {
    mats.waterBlue.opacity = 0.84 * sprayOn * (1 - seg(t, DUR - 0.35, DUR));
    const pulse = 0.95 + 0.07 * Math.sin(t * 24.0);
    assembly.sprayGroup.scale.set(pulse, 1.0, pulse);
  }

  const vecVis = seg(t, tBeat4 + 0.15, tBeat4 + 0.8) * (1 - seg(t, tBeat5 + 0.8, DUR));
  assembly.vectorGroup.visible = vecVis > 0.02;
  mats.vectorHeat.opacity = 0.94 * vecVis;
  mats.vectorBurst.opacity = 0.96 * vecVis;

  const [cx, cy, cz, tx, ty, tz, fov] = camTrack(t);
  camera.fov = fov;
  camera.position.set(cx, cy, cz);
  camera.lookAt(tx, ty, tz);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  assembly.root.updateMatrixWorld(true);

  rimLight.position.set(-cx * 0.85, cy + 1.6, -cz * 0.8);
  post.dof.focus = camera.position.distanceTo(new THREE.Vector3(tx, ty, tz));

  lastTexts = drawOverlay(hudCtx, t, camera, assembly.anchors, W, H, heatAmt > 0.35, t >= tPop);
}

window.TEXTS = t => { updateSceneAndHud(t); return lastTexts; };
window.render = function render(t) { updateSceneAndHud(t); post.composer.render(); };
window.READY = true;
window.render(0);
