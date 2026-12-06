// Procedural Padlock Cutaway: Brushed Brass Perimeter + Translucent Shell + Chrome U-Shackle + Dual Opposing Balls + Actuator Bar + Key Plug
import * as THREE from 'three';

export function createMaterials() {
  return {
    brassFrame: new THREE.MeshStandardMaterial({ color: 0xd9a84e, roughness: 0.26, metalness: 0.86 }),
    housingGlass: new THREE.MeshPhysicalMaterial({ color: 0xd4b475, metalness: 0.22, roughness: 0.22, transparent: true, opacity: 0.24, depthWrite: false }),
    chromeShackle: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.16, metalness: 0.94 }),
    steelBall: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.20, metalness: 0.72, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.28 }),
    actuatorSteel: new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.26, metalness: 0.88, emissive: new THREE.Color(0x000000), emissiveIntensity: 0.0 }),
    keyBrass: new THREE.MeshStandardMaterial({ color: 0xf6be45, roughness: 0.28, metalness: 0.82 }),
    vectorJam: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, dirX, len = 0.22) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  shaft.rotation.z = Math.PI / 2;
  shaft.position.x = dirX * len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.040, 0.088, 14), mat);
  tip.rotation.z = dirX > 0 ? -Math.PI / 2 : Math.PI / 2;
  tip.position.x = dirX * (len + 0.044);
  g.add(shaft, tip);
  return g;
}

export function buildPadlockAssembly(mats) {
  const root = new THREE.Group();

  // Outer brass body perimeter rails + translucent front inspection window
  const leftRail = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.86, 0.30), mats.brassFrame);
  leftRail.position.set(-0.46, -0.22, 0.0);
  const rightRail = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.86, 0.30), mats.brassFrame);
  rightRail.position.set(0.46, -0.22, 0.0);
  const botRail = new THREE.Mesh(new THREE.BoxGeometry(1.03, 0.12, 0.30), mats.brassFrame);
  botRail.position.set(0.0, -0.59, 0.0);
  const topLeftRail = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.10, 0.30), mats.brassFrame);
  topLeftRail.position.set(-0.43, 0.16, 0.0);
  const topMidRail = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.10, 0.30), mats.brassFrame);
  topMidRail.position.set(0.0, 0.16, 0.0);
  const topRightRail = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.10, 0.30), mats.brassFrame);
  topRightRail.position.set(0.43, 0.16, 0.0);

  const glassFace = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.72, 0.28), mats.housingGlass);
  glassFace.position.set(0.0, -0.20, 0.0);
  root.add(leftRail, rightRail, botRail, topLeftRail, topMidRail, topRightRail, glassFace);

  // Heavy chrome U-shackle group (moves vertically slightly to show snap/tug lock)
  const shackleGroup = new THREE.Group();
  root.add(shackleGroup);

  const arch = new THREE.Mesh(new THREE.TorusGeometry(0.27, 0.068, 18, 36, Math.PI), mats.chromeShackle);
  arch.position.set(0.0, 0.45, 0.0);
  const leftLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.62, 20), mats.chromeShackle);
  leftLeg.position.set(-0.27, 0.14, 0.0);
  const rightLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.56, 20), mats.chromeShackle);
  rightLeg.position.set(0.27, 0.17, 0.0);

  // Darkened semicircular locking notch rings on inner face of legs (visual cue for ball seat)
  const notchL = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.052, 0.14, 16), mats.actuatorSteel);
  notchL.position.set(-0.21, -0.02, 0.0);
  const notchR = new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.052, 0.14, 16), mats.actuatorSteel);
  notchR.position.set(0.21, -0.02, 0.0);
  shackleGroup.add(arch, leftLeg, rightLeg, notchL, notchR);

  // Dual opposing hardened steel ball bearings nestled between shackle grooves and center bar
  const ballLeft = new THREE.Mesh(new THREE.SphereGeometry(0.090, 24, 20), mats.steelBall);
  ballLeft.position.set(-0.175, -0.02, 0.0);
  const ballRight = new THREE.Mesh(new THREE.SphereGeometry(0.090, 24, 20), mats.steelBall);
  ballRight.position.set(0.175, -0.02, 0.0);
  root.add(ballLeft, ballRight);

  // Central steel actuator cylinder (slides vertically between the two balls / rotates notches for key release)
  const actuatorGroup = new THREE.Group();
  actuatorGroup.position.set(0.0, -0.06, 0.0);
  const coreBar = new THREE.Mesh(new THREE.CylinderGeometry(0.092, 0.092, 0.34, 22), mats.actuatorSteel);
  const topCollar = new THREE.Mesh(new THREE.BoxGeometry(0.175, 0.17, 0.16), mats.actuatorSteel);
  topCollar.position.set(0.0, 0.04, 0.0);
  actuatorGroup.add(coreBar, topCollar);
  root.add(actuatorGroup);

  // Bottom brass key cylinder & protruding key bow
  const keyGroup = new THREE.Group();
  keyGroup.position.set(0.0, -0.44, 0.0);
  const plugBody = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.10, 0.22, 22), mats.keyBrass);
  const keyShaft = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.32, 0.10), mats.keyBrass);
  keyShaft.position.set(0.0, -0.24, 0.0);
  const keyBow = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.035, 20), mats.keyBrass);
  keyBow.rotation.z = Math.PI / 2;
  keyBow.position.set(0.0, -0.44, 0.0);
  keyGroup.add(plugBody, keyShaft, keyBow);
  root.add(keyGroup);

  // Deadlock horizontal blocking vectors pressing outward onto both balls
  const vectorGroup = new THREE.Group();
  const arrowL = makeArrow(mats.vectorJam, -1, 0.18);
  arrowL.position.set(-0.04, -0.02, 0.16);
  const arrowR = makeArrow(mats.vectorJam, 1, 0.18);
  arrowR.position.set(0.04, -0.02, 0.16);
  vectorGroup.add(arrowL, arrowR);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    shackle: new THREE.Object3D(),
    ballLeft: new THREE.Object3D(),
    actuator: new THREE.Object3D(),
    keyPlug: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.shackle.position.set(0.0, 0.56, 0.08);
  anchors.ballLeft.position.set(-0.18, -0.02, 0.12);
  anchors.actuator.position.set(0.0, -0.02, 0.14);
  anchors.keyPlug.position.set(0.0, -0.46, 0.12);
  anchors.plugLeft.position.set(-0.28, -0.02, 0.15);
  anchors.plugRight.position.set(0.28, -0.02, 0.15);
  root.add(anchors.shackle, anchors.ballLeft, anchors.actuator, anchors.keyPlug, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    shackleGroup,
    ballLeft,
    ballRight,
    actuatorGroup,
    keyGroup,
    vectorGroup,
    anchors,
  };
}
