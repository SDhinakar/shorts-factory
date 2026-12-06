// Procedural Revolving Door: 4 Brass-Framed Glass Wings + Translucent Floor Drum + Centrifugal Brake Shoes + Springs
import * as THREE from 'three';

export function createMaterials() {
  return {
    brassTrim: new THREE.MeshStandardMaterial({ color: 0xe6b655, roughness: 0.26, metalness: 0.86 }),
    glassWing: new THREE.MeshPhysicalMaterial({ color: 0x7dd3fc, metalness: 0.12, roughness: 0.18, transparent: true, opacity: 0.34, depthWrite: false }),
    drumGlass: new THREE.MeshPhysicalMaterial({ color: 0x94a3b8, metalness: 0.20, roughness: 0.24, transparent: true, opacity: 0.22, depthWrite: false }),
    steelShaft: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.24, metalness: 0.90 }),
    shoePad: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.30, metalness: 0.50, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.35 }),
    springSteel: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.22, metalness: 0.92 }),
    vectorDrag: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, dirX, len = 0.22) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  shaft.rotation.z = Math.PI / 2;
  shaft.position.x = dirX * len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.092, 14), mat);
  tip.rotation.z = dirX > 0 ? -Math.PI / 2 : Math.PI / 2;
  tip.position.x = dirX * (len + 0.046);
  g.add(shaft, tip);
  return g;
}

export function buildRevolvingDoorAssembly(mats) {
  const root = new THREE.Group();

  // Translucent under-floor governor housing drum (y = -0.62 .. -0.14)
  const drumWall = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.56, 0.44, 32, 1, true), mats.drumGlass);
  drumWall.position.set(0.0, -0.38, 0.0);
  const drumTopRing = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.025, 12, 32), mats.brassTrim);
  drumTopRing.rotation.x = Math.PI / 2;
  drumTopRing.position.set(0.0, -0.16, 0.0);
  const drumBotRing = new THREE.Mesh(new THREE.TorusGeometry(0.56, 0.025, 12, 32), mats.steelShaft);
  drumBotRing.rotation.x = Math.PI / 2;
  drumBotRing.position.set(0.0, -0.60, 0.0);
  root.add(drumWall, drumTopRing, drumBotRing);

  // Rotating door + shaft + governor carrier assembly
  const rotorGroup = new THREE.Group();
  root.add(rotorGroup);

  const centerShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 1.38, 20), mats.brassTrim);
  centerShaft.position.set(0.0, 0.10, 0.0);
  rotorGroup.add(centerShaft);

  // 4 big glass door wings with brass frames (y = -0.10 .. +0.76)
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2;
    const wg = new THREE.Group();
    wg.rotation.y = a;
    const glass = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.78, 0.024), mats.glassWing);
    glass.position.set(0.32, 0.34, 0.0);
    const outerBar = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.82, 0.045), mats.brassTrim);
    outerBar.position.set(0.58, 0.34, 0.0);
    const topBar = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.04, 0.045), mats.brassTrim);
    topBar.position.set(0.32, 0.74, 0.0);
    const botBar = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.04, 0.045), mats.brassTrim);
    botBar.position.set(0.32, -0.05, 0.0);
    wg.add(glass, outerBar, topBar, botBar);
    rotorGroup.add(wg);
  }

  // Under-floor cross carrier plate holding dual centrifugal brake shoes
  const carrierBar = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.045, 0.14), mats.steelShaft);
  carrierBar.position.set(0.0, -0.38, 0.0);
  rotorGroup.add(carrierBar);

  // Left & Right sliding/swinging brake shoe pads + inner coil spring connecting them
  const shoeLeft = new THREE.Group();
  shoeLeft.position.set(-0.26, -0.38, 0.0);
  const padL = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.22, 0.20), mats.shoePad);
  shoeLeft.add(padL);

  const shoeRight = new THREE.Group();
  shoeRight.position.set(0.26, -0.38, 0.0);
  const padR = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.22, 0.20), mats.shoePad);
  shoeRight.add(padR);

  const tensionSpring = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.42, 12), mats.springSteel);
  tensionSpring.rotation.z = Math.PI / 2;
  tensionSpring.position.set(0.0, -0.38, 0.0);

  rotorGroup.add(shoeLeft, shoeRight, tensionSpring);

  // Outward centrifugal / friction force arrows inside drum
  const vectorGroup = new THREE.Group();
  const arrowL = makeArrow(mats.vectorDrag, -1, 0.18);
  arrowL.position.set(-0.22, -0.38, 0.16);
  const arrowR = makeArrow(mats.vectorDrag, 1, 0.18);
  arrowR.position.set(0.22, -0.38, 0.16);
  vectorGroup.add(arrowL, arrowR);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    wings: new THREE.Object3D(),
    shoeL: new THREE.Object3D(),
    shoeR: new THREE.Object3D(),
    drumWall: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.wings.position.set(0.32, 0.45, 0.18);
  anchors.shoeL.position.set(-0.28, -0.38, 0.15);
  anchors.shoeR.position.set(0.32, -0.38, 0.15);
  anchors.drumWall.position.set(0.52, -0.38, 0.12);
  anchors.plugLeft.position.set(-0.46, -0.38, 0.16);
  anchors.plugRight.position.set(0.46, -0.38, 0.16);
  root.add(anchors.wings, anchors.shoeL, anchors.shoeR, anchors.drumWall, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    rotorGroup,
    shoeLeft,
    shoeRight,
    tensionSpring,
    vectorGroup,
    anchors,
  };
}
