// Procedural Car Open Differential: Translucent Housing Dome + Pinion/Ring Gear + Carrier Cross + Spider Gears + Left/Right Spoked Wheels
import * as THREE from 'three';

export function createMaterials() {
  return {
    housingGlass: new THREE.MeshPhysicalMaterial({ color: 0x94a3b8, metalness: 0.18, roughness: 0.22, transparent: true, opacity: 0.22, depthWrite: false }),
    ringSteel: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.26, metalness: 0.88 }),
    carrierMetal: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.30, metalness: 0.82 }),
    sideGearSteel: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.26, metalness: 0.65, emissive: new THREE.Color(0x0284c7), emissiveIntensity: 0.20 }),
    spiderOrange: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.24, metalness: 0.55, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.35 }),
    tireRubber: new THREE.MeshStandardMaterial({ color: 0x2a2f38, roughness: 0.75, metalness: 0.12 }),
    spokeBright: new THREE.MeshStandardMaterial({ color: 0xf6be45, roughness: 0.26, metalness: 0.55, emissive: new THREE.Color(0x9a6500), emissiveIntensity: 0.35 }),
    vectorFast: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeGearMesh(radius, thickness, teeth, mat) {
  const g = new THREE.Group();
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.78, thickness, 20), mat);
  g.add(disc);
  for (let i = 0; i < teeth; i++) {
    const a = (i / teeth) * Math.PI * 2;
    const t = new THREE.Mesh(new THREE.BoxGeometry(radius * 0.28, thickness * 0.9, radius * 0.24), mat);
    t.position.set(Math.cos(a) * radius * 0.94, 0, Math.sin(a) * radius * 0.94);
    t.rotation.y = -a;
    g.add(t);
  }
  return g;
}

function makeWheel(mats) {
  const w = new THREE.Group();
  const tire = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.16, 28), mats.tireRubber);
  tire.rotation.z = Math.PI / 2;
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.18, 22), mats.ringSteel);
  hub.rotation.z = Math.PI / 2;
  w.add(tire, hub);
  for (let i = 0; i < 4; i++) {
    const sp = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.045, 0.38), mats.spokeBright);
    sp.rotation.x = (i / 4) * Math.PI;
    w.add(sp);
  }
  return w;
}

export function buildDifferentialAssembly(mats) {
  const root = new THREE.Group();

  // Translucent pumpkin shell surrounding differential gears
  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.48, 24, 18), mats.housingGlass);
  root.add(dome);

  // Input driveshaft + bevel pinion coming from back (-Z)
  const pinionGroup = new THREE.Group();
  const driveShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.56, 16), mats.ringSteel);
  driveShaft.rotation.x = Math.PI / 2;
  driveShaft.position.set(0.0, 0.0, -0.58);
  const pinionCone = makeGearMesh(0.11, 0.08, 8, mats.ringSteel);
  pinionCone.rotation.x = Math.PI / 2;
  pinionCone.position.set(0.0, 0.0, -0.28);
  pinionGroup.add(driveShaft, pinionCone);
  root.add(pinionGroup);

  // Rotating carrier + large crown ring gear around axle (rotates around X axis)
  const carrierGroup = new THREE.Group();
  root.add(carrierGroup);

  const ringGear = makeGearMesh(0.32, 0.06, 14, mats.ringSteel);
  ringGear.rotation.z = Math.PI / 2;
  ringGear.position.set(-0.22, 0.0, 0.0);
  carrierGroup.add(ringGear);

  // Open carrier bars + vertical spider cross pin
  const cageTop = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.035, 0.06), mats.carrierMetal);
  cageTop.position.set(0.0, 0.26, 0.0);
  const cageBot = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.035, 0.06), mats.carrierMetal);
  cageBot.position.set(0.0, -0.26, 0.0);
  const spiderPin = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.52, 12), mats.ringSteel);
  carrierGroup.add(cageTop, cageBot, spiderPin);

  // Top & Bottom Spider Gears spinning around their own Y axis inside the rotating carrier!
  const spiderTop = makeGearMesh(0.105, 0.065, 8, mats.spiderOrange);
  spiderTop.position.set(0.0, 0.165, 0.0);
  const spiderBot = makeGearMesh(0.105, 0.065, 8, mats.spiderOrange);
  spiderBot.position.set(0.0, -0.165, 0.0);
  spiderBot.rotation.z = Math.PI;
  carrierGroup.add(spiderTop, spiderBot);

  // Left & Right Half-Axles + Side Bevel Gears + Spoked Tires
  const leftAxleGroup = new THREE.Group();
  const sideLeft = makeGearMesh(0.12, 0.065, 8, mats.sideGearSteel);
  sideLeft.rotation.z = -Math.PI / 2;
  sideLeft.position.set(-0.165, 0.0, 0.0);
  const shaftL = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.68, 16), mats.ringSteel);
  shaftL.rotation.z = Math.PI / 2;
  shaftL.position.set(-0.50, 0.0, 0.0);
  const wheelL = makeWheel(mats);
  wheelL.position.set(-0.88, 0.0, 0.0);
  leftAxleGroup.add(sideLeft, shaftL, wheelL);
  root.add(leftAxleGroup);

  const rightAxleGroup = new THREE.Group();
  const sideRight = makeGearMesh(0.12, 0.065, 8, mats.sideGearSteel);
  sideRight.rotation.z = Math.PI / 2;
  sideRight.position.set(0.165, 0.0, 0.0);
  const shaftR = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.68, 16), mats.ringSteel);
  shaftR.rotation.z = Math.PI / 2;
  shaftR.position.set(0.50, 0.0, 0.0);
  const wheelR = makeWheel(mats);
  wheelR.position.set(0.88, 0.0, 0.0);
  rightAxleGroup.add(sideRight, shaftR, wheelR);
  root.add(rightAxleGroup);

  // Highlight speed arrow above outer right tire in curves
  const vectorGroup = new THREE.Group();
  const arrowShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.34, 14), mats.vectorFast);
  arrowShaft.position.y = 0.17;
  const arrowTip = new THREE.Mesh(new THREE.ConeGeometry(0.046, 0.10, 16), mats.vectorFast);
  arrowTip.position.y = 0.39;
  vectorGroup.add(arrowShaft, arrowTip);
  vectorGroup.position.set(0.88, 0.48, 0.10);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    wheelLeft: new THREE.Object3D(),
    wheelRight: new THREE.Object3D(),
    spiderTop: new THREE.Object3D(),
    carrier: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.wheelLeft.position.set(-0.88, 0.12, 0.20);
  anchors.wheelRight.position.set(0.88, 0.12, 0.20);
  anchors.spiderTop.position.set(0.0, 0.18, 0.12);
  anchors.carrier.position.set(-0.14, 0.0, 0.18);
  anchors.plugLeft.position.set(-0.34, 0.0, 0.18);
  anchors.plugRight.position.set(0.34, 0.0, 0.18);
  root.add(anchors.wheelLeft, anchors.wheelRight, anchors.spiderTop, anchors.carrier, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    pinionGroup,
    carrierGroup,
    spiderTop,
    spiderBot,
    leftAxleGroup,
    rightAxleGroup,
    vectorGroup,
    anchors,
  };
}
