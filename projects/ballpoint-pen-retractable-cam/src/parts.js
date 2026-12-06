// Procedural Click Pen Cutaway: Clear Outer Barrel + Deep/Shallow Splines + Slanted Plunger & Rotating Cam + Ink Refill + Return Spring
import * as THREE from 'three';

export function createMaterials() {
  return {
    barrelGlass: new THREE.MeshPhysicalMaterial({ color: 0xb8c6e0, metalness: 0.12, roughness: 0.18, transparent: true, opacity: 0.22, depthWrite: false }),
    chromeCollar: new THREE.MeshStandardMaterial({ color: 0xdbe4f0, roughness: 0.22, metalness: 0.90 }),
    splineRib: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.34, metalness: 0.78 }),
    plungerBlue: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.28, metalness: 0.45, emissive: new THREE.Color(0x0284c7), emissiveIntensity: 0.22 }),
    camOrange: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.26, metalness: 0.45, emissive: new THREE.Color(0xff4d1a), emissiveIntensity: 0.42 }),
    brassNib: new THREE.MeshStandardMaterial({ color: 0xf6be45, roughness: 0.24, metalness: 0.88 }),
    vectorSpin: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, len = 0.22) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  shaft.rotation.z = Math.PI / 2;
  shaft.position.x = len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.040, 0.088, 14), mat);
  tip.rotation.z = -Math.PI / 2;
  tip.position.x = len + 0.044;
  g.add(shaft, tip);
  return g;
}

export function buildClickPenAssembly(mats) {
  const root = new THREE.Group();

  // Translucent outer pen barrel & metal tip cone
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 1.38, 28, 1, true), mats.barrelGlass);
  barrel.position.set(0.0, 0.05, 0.0);
  const topRing = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.020, 12, 28), mats.chromeCollar);
  topRing.rotation.x = Math.PI / 2;
  topRing.position.set(0.0, 0.74, 0.0);
  const noseCone = new THREE.Mesh(new THREE.ConeGeometry(0.28, 0.32, 24, 1, true), mats.chromeCollar);
  noseCone.rotation.x = Math.PI;
  noseCone.position.set(0.0, -0.80, 0.0);
  root.add(barrel, topRing, noseCone);

  // Inner wall alternating SHALLOW & DEEP vertical spline ribs (8 ribs around perimeter)
  const ribsGroup = new THREE.Group();
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const isDeep = i % 2 === 0;
    const ribLen = isDeep ? 0.44 : 0.28;
    const rib = new THREE.Mesh(new THREE.BoxGeometry(0.042, ribLen, 0.055), mats.splineRib);
    rib.position.set(Math.cos(a) * 0.23, 0.48 - ribLen * 0.5, Math.sin(a) * 0.23);
    rib.rotation.y = -a;
    ribsGroup.add(rib);
  }
  root.add(ribsGroup);

  // Top thumb clicker + slanted plunger sleeve (pushes straight down, does not spin)
  const plungerGroup = new THREE.Group();
  plungerGroup.position.set(0.0, 0.58, 0.0);
  const clickButton = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 0.34, 22), mats.plungerBlue);
  clickButton.position.set(0.0, 0.24, 0.0);
  const plungerBody = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.22, 20), mats.plungerBlue);
  plungerGroup.add(clickButton, plungerBody);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2;
    const tooth = new THREE.Mesh(new THREE.ConeGeometry(0.052, 0.12, 4), mats.plungerBlue);
    tooth.rotation.x = Math.PI;
    tooth.position.set(Math.cos(a) * 0.13, -0.15, Math.sin(a) * 0.13);
    plungerGroup.add(tooth);
  }
  root.add(plungerGroup);

  // Rotary indexing cam sleeve + ink cartridge + ballpoint nib (moves vertically AND rotates 45° per click!)
  const camGroup = new THREE.Group();
  camGroup.position.set(0.0, 0.22, 0.0);
  const camBody = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.26, 20), mats.camOrange);
  camGroup.add(camBody);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * Math.PI * 2;
    const lug = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.11, 0.065), mats.camOrange);
    lug.position.set(Math.cos(a) * 0.18, 0.08, Math.sin(a) * 0.18);
    lug.rotation.y = -a;
    camGroup.add(lug);
  }
  const inkTube = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 0.92, 18), mats.plungerBlue);
  inkTube.position.set(0.0, -0.56, 0.0);
  const nibCone = new THREE.Mesh(new THREE.ConeGeometry(0.062, 0.22, 18), mats.brassNib);
  nibCone.rotation.x = Math.PI;
  nibCone.position.set(0.0, -1.10, 0.0);
  camGroup.add(inkTube, nibCone);
  root.add(camGroup);

  // Bottom return coil spring around ink tube
  const springGroup = new THREE.Group();
  springGroup.position.set(0.0, -0.58, 0.0);
  for (let i = 0; i < 6; i++) {
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.10, 0.016, 10, 20), mats.chromeCollar);
    r.rotation.x = Math.PI / 2;
    r.position.y = 0.18 - i * 0.065;
    springGroup.add(r);
  }
  root.add(springGroup);

  // Indexing spin arrow beside cam
  const vectorGroup = new THREE.Group();
  const spinArrow = makeArrow(mats.vectorSpin, 0.22);
  spinArrow.position.set(0.06, 0.22, 0.24);
  vectorGroup.add(spinArrow);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  const anchors = {
    cam: new THREE.Object3D(),
    plunger: new THREE.Object3D(),
    ribs: new THREE.Object3D(),
    nib: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.cam.position.set(0.0, 0.22, 0.20);
  anchors.plunger.position.set(0.0, 0.65, 0.16);
  anchors.ribs.position.set(0.22, 0.34, 0.12);
  anchors.nib.position.set(0.0, -0.92, 0.12);
  anchors.plugLeft.position.set(-0.26, 0.28, 0.18);
  anchors.plugRight.position.set(0.26, 0.28, 0.18);
  root.add(anchors.cam, anchors.plunger, anchors.ribs, anchors.nib, anchors.plugLeft, anchors.plugRight);

  return {
    root,
    plungerGroup,
    camGroup,
    springGroup,
    vectorGroup,
    anchors,
  };
}
