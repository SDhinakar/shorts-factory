// Procedural Thermostat Cutaway: Translucent Wall Housing + Dual-Layer Brass/Steel Flex Strip + Contact Pads + Heat Beads
import * as THREE from 'three';

export function createMaterials() {
  return {
    dialGlass: new THREE.MeshPhysicalMaterial({ color: 0xcbd5e1, metalness: 0.16, roughness: 0.22, transparent: true, opacity: 0.24, depthWrite: false }),
    dialBezel: new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.28, metalness: 0.86 }),
    brassStrip: new THREE.MeshStandardMaterial({ color: 0xf6be45, roughness: 0.26, metalness: 0.78, emissive: new THREE.Color(0xb45309), emissiveIntensity: 0.22 }),
    steelStrip: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.26, metalness: 0.76, emissive: new THREE.Color(0x0369a1), emissiveIntensity: 0.18 }),
    contactSilver: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.18, metalness: 0.94, emissive: new THREE.Color(0xff6b3d), emissiveIntensity: 0.35 }),
    heatBead: new THREE.MeshStandardMaterial({ color: 0xff6b3d, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.6, roughness: 0.25 }),
    vectorFlip: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, len = 0.24) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  shaft.position.y = len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.095, 14), mat);
  tip.position.y = len + 0.047;
  g.add(shaft, tip);
  return g;
}

export function buildThermostatAssembly(mats) {
  const root = new THREE.Group();

  // Translucent cylindrical wall thermostat ring & glass shell
  const bezelRing = new THREE.Mesh(new THREE.TorusGeometry(0.66, 0.048, 16, 40), mats.dialBezel);
  const backDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.65, 0.06, 36), mats.dialGlass);
  backDisc.rotation.x = Math.PI / 2;
  backDisc.position.set(0.0, 0.0, -0.18);
  const frontDome = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.65, 0.18, 36, 1, true), mats.dialGlass);
  frontDome.rotation.x = Math.PI / 2;
  frontDome.position.set(0.0, 0.0, 0.02);
  root.add(bezelRing, backDisc, frontDome);

  // Left fixed terminal clamp anchoring left end of bimetallic strip at x = -0.44
  const anchorClamp = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.22, 0.22), mats.dialBezel);
  anchorClamp.position.set(-0.46, 0.0, 0.0);
  root.add(anchorClamp);

  // Fixed lower power contact terminal at right side (x = +0.42, y = -0.12)
  const lowerContact = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.085, 0.12, 20), mats.contactSilver);
  lowerContact.position.set(0.42, -0.14, 0.0);
  const terminalWire = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.045, 0.06), mats.brassStrip);
  terminalWire.position.set(0.54, -0.18, 0.0);
  root.add(lowerContact, terminalWire);

  // Articulated 10-segment bimetallic blade: top layer = gold brass (high thermal expansion), bottom = cool blue steel (low expansion)
  const NSEG = 10;
  const segLen = 0.092;
  const segments = [];
  for (let i = 0; i < NSEG; i++) {
    const sg = new THREE.Group();
    const brassTop = new THREE.Mesh(new THREE.BoxGeometry(segLen * 0.96, 0.036, 0.18), mats.brassStrip);
    brassTop.position.set(0.0, 0.019, 0.0);
    const steelBot = new THREE.Mesh(new THREE.BoxGeometry(segLen * 0.96, 0.034, 0.18), mats.steelStrip);
    steelBot.position.set(0.0, -0.018, 0.0);
    sg.add(brassTop, steelBot);
    root.add(sg);
    segments.push(sg);
  }

  // Moving contact tip on far right end of bimetallic blade
  const tipContact = new THREE.Mesh(new THREE.SphereGeometry(0.058, 18, 16), mats.contactSilver);
  root.add(tipContact);

  // Rising ambient thermal heat particles warming the strip
  const heatBeads = [];
  for (let i = 0; i < 6; i++) {
    const hb = new THREE.Mesh(new THREE.SphereGeometry(0.032, 12, 12), mats.heatBead);
    root.add(hb);
    heatBeads.push({ mesh: hb, x: -0.28 + i * 0.11, phase: i / 6 });
  }

  // Snap flip arrow above right contact tip
  const vectorGroup = new THREE.Group();
  const snapUp = makeArrow(mats.vectorFlip, 0.24);
  snapUp.position.set(0.42, 0.08, 0.14);
  vectorGroup.add(snapUp);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    bimetal: new THREE.Object3D(),
    brassLayer: new THREE.Object3D(),
    steelLayer: new THREE.Object3D(),
    contact: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.bimetal.position.set(0.0, 0.04, 0.12);
  anchors.brassLayer.position.set(-0.08, 0.06, 0.12);
  anchors.steelLayer.position.set(-0.08, -0.04, 0.12);
  anchors.contact.position.set(0.42, -0.06, 0.12);
  anchors.plugLeft.position.set(-0.42, 0.0, 0.14);
  anchors.plugRight.position.set(0.44, 0.0, 0.14);
  root.add(anchors.bimetal, anchors.brassLayer, anchors.steelLayer, anchors.contact, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    segments,
    segLen,
    tipContact,
    heatBeads,
    vectorGroup,
    anchors,
  };
}
