// Procedural Rice Cooker Cutaway: Translucent Pot + Boiling Water + Spring Plunger + Curie Ferrite Magnet + Lever Switch
import * as THREE from 'three';

export function createMaterials() {
  return {
    housingGlass: new THREE.MeshPhysicalMaterial({ color: 0xaab4c4, metalness: 0.20, roughness: 0.22, transparent: true, opacity: 0.26, depthWrite: false }),
    potWall: new THREE.MeshStandardMaterial({ color: 0xd1d8e0, roughness: 0.28, metalness: 0.85, transparent: true, opacity: 0.45, depthWrite: false }),
    potRim: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.24, metalness: 0.88 }),
    heaterPlate: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.35, metalness: 0.82, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.25 }),
    ferriteMagnet: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.32, metalness: 0.45, emissive: new THREE.Color(0xff551a), emissiveIntensity: 0.45 }),
    steelSpring: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.22, metalness: 0.92 }),
    switchLever: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.38, metalness: 0.25 }),
    waterDisc: new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, roughness: 0.14, metalness: 0.05, transparent: true, opacity: 0.55, depthWrite: false }),
    bubbleMat: new THREE.MeshStandardMaterial({ color: 0xe0f2fe, emissive: new THREE.Color(0x7dd3fc), emissiveIntensity: 0.4, roughness: 0.15 }),
    vectorPush: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, len = 0.26) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 14), mat);
  shaft.position.y = len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.095, 16), mat);
  tip.position.y = len + 0.047;
  g.add(shaft, tip);
  return g;
}

export function buildRiceCookerAssembly(mats) {
  const root = new THREE.Group();

  // Upper cutaway inner cooking pot (y = 0.05 .. 0.72)
  const potBody = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.42, 0.64, 28, 1, true), mats.potWall);
  potBody.position.set(0.0, 0.38, 0.0);
  const potTopRing = new THREE.Mesh(new THREE.TorusGeometry(0.47, 0.025, 14, 32), mats.potRim);
  potTopRing.rotation.x = Math.PI / 2;
  potTopRing.position.set(0.0, 0.70, 0.0);
  const heaterDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.06, 28), mats.heaterPlate);
  heaterDisc.position.set(0.0, 0.04, 0.0);
  root.add(potBody, potTopRing, heaterDisc);

  // Translucent outer lower skirt housing (y = -0.58 .. 0.04)
  const lowerShell = new THREE.Mesh(new THREE.CylinderGeometry(0.50, 0.52, 0.60, 28, 1, true), mats.housingGlass);
  lowerShell.position.set(0.0, -0.26, 0.0);
  const bottomRing = new THREE.Mesh(new THREE.TorusGeometry(0.52, 0.022, 12, 32), mats.potRim);
  bottomRing.rotation.x = Math.PI / 2;
  bottomRing.position.set(0.0, -0.56, 0.0);
  root.add(lowerShell, bottomRing);

  // Boiling water fill & animated rising steam bubbles inside pot
  const waterMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.41, 0.40, 0.24, 24), mats.waterDisc);
  waterMesh.position.set(0.0, 0.20, 0.0);
  root.add(waterMesh);

  const bubbles = [];
  const bx = [-0.20, -0.06, 0.08, 0.22, -0.14, 0.14];
  for (let i = 0; i < bx.length; i++) {
    const b = new THREE.Mesh(new THREE.SphereGeometry(0.032, 12, 12), mats.bubbleMat);
    root.add(b);
    bubbles.push({ mesh: b, x: bx[i], z: (i % 2 === 0 ? 0.12 : -0.12), phase: i / bx.length });
  }

  // Center thermal Curie-point magnet puck bonded directly under pot base (y = -0.04)
  const magnetPuck = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.07, 24), mats.ferriteMagnet);
  magnetPuck.position.set(0.0, -0.03, 0.0);
  root.add(magnetPuck);

  // Moving plunger + steel keeper disc + coil spring stack + lever pivot!
  const plungerGroup = new THREE.Group();
  plungerGroup.position.set(0.0, -0.11, 0.0);
  root.add(plungerGroup);

  const keeperDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.10, 0.045, 22), mats.potRim);
  keeperDisc.position.set(0.0, 0.02, 0.0);
  const plungerShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.034, 0.034, 0.34, 16), mats.steelSpring);
  plungerShaft.position.set(0.0, -0.17, 0.0);
  plungerGroup.add(keeperDisc, plungerShaft);

  // Coiled spring rings around shaft
  const springGroup = new THREE.Group();
  for (let i = 0; i < 6; i++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.062, 0.011, 10, 20), mats.steelSpring);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(0.0, -0.08 - i * 0.035, 0.0);
    springGroup.add(ring);
  }
  root.add(springGroup);

  // Exterior cook switch lever pivoted at (-0.12, -0.34, 0.06) extending right past shell
  const leverPivot = new THREE.Group();
  leverPivot.position.set(-0.08, -0.34, 0.08);
  const leverArm = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.048, 0.08), mats.switchLever);
  leverArm.position.set(0.32, 0.0, 0.0);
  const leverTab = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.075, 0.11), mats.potRim);
  leverTab.position.set(0.62, 0.0, 0.02);
  leverPivot.add(leverArm, leverTab);
  root.add(leverPivot);

  // Spring force vector pointing down cleanly when magnet drops
  const vectorGroup = new THREE.Group();
  const pushDown = makeArrow(mats.vectorPush, 0.24);
  pushDown.rotation.z = Math.PI;
  pushDown.position.set(0.22, -0.08, 0.10);
  vectorGroup.add(pushDown);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    magnet: new THREE.Object3D(),
    spring: new THREE.Object3D(),
    potBase: new THREE.Object3D(),
    lever: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.magnet.position.set(0.0, -0.03, 0.12);
  anchors.spring.position.set(0.0, -0.18, 0.10);
  anchors.potBase.position.set(0.0, 0.06, 0.24);
  anchors.lever.position.set(0.55, -0.34, 0.12);
  anchors.plugLeft.position.set(-0.36, -0.12, 0.12);
  anchors.plugRight.position.set(0.38, -0.12, 0.12);
  root.add(anchors.magnet, anchors.spring, anchors.potBase, anchors.lever, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    waterMesh,
    bubbles,
    magnetPuck,
    plungerGroup,
    springGroup,
    leverPivot,
    vectorGroup,
    anchors,
  };
}
