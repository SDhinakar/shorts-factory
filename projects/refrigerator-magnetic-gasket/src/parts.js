// Procedural Refrigerator Door + Rubber Bellows + Hidden Magnet Strip + Pressure Arrows
import * as THREE from 'three';

export function createMaterials() {
  return {
    fridgeSteel: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.30, metalness: 0.84 }),
    doorCutawayGlass: new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.22, metalness: 0.45, transparent: true, opacity: 0.26, depthWrite: false }),
    frameFlange: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.28, metalness: 0.90 }),
    cabinetDark: new THREE.MeshStandardMaterial({ color: 0x1e2530, roughness: 0.60, metalness: 0.35 }),
    rubberGasket: new THREE.MeshStandardMaterial({ color: 0x2b303a, roughness: 0.82, metalness: 0.06, transparent: true, opacity: 1.0 }),
    magnetStrip: new THREE.MeshStandardMaterial({ color: 0xff6b3d, roughness: 0.34, metalness: 0.45, emissive: new THREE.Color(0x000000), emissiveIntensity: 0.0 }),
    warmAir: new THREE.MeshStandardMaterial({ color: 0xff8c42, roughness: 0.30, metalness: 0.10, transparent: true, opacity: 0.88 }),
    coolAir: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.25, metalness: 0.10, transparent: true, opacity: 0.85 }),
    vectorPush: new THREE.MeshStandardMaterial({ color: 0xf6be45, emissive: 0x6b4800, emissiveIntensity: 0.55, roughness: 0.3, transparent: true, opacity: 0.0 }),
  };
}

function makeArrow(mat, len = 0.36) {
  const g = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, len, 14), mat);
  shaft.rotation.z = Math.PI / 2;
  shaft.position.x = len * 0.5;
  const tip = new THREE.Mesh(new THREE.ConeGeometry(0.050, 0.11, 16), mat);
  tip.rotation.z = -Math.PI / 2;
  tip.position.x = len + 0.055;
  g.add(shaft, tip);
  return g;
}

export function buildFridgeAssembly(mats) {
  const root = new THREE.Group();

  // Refrigerator cabinet body with steel front contact flange
  const cabinet = new THREE.Group();
  root.add(cabinet);

  const cabLeft = new THREE.Mesh(new THREE.BoxGeometry(0.08, 1.56, 0.90), mats.cabinetDark);
  cabLeft.position.set(-0.56, 0.0, -0.35);
  const cabTop = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.08, 0.90), mats.cabinetDark);
  cabTop.position.set(0.0, 0.74, -0.35);
  const cabBot = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.08, 0.90), mats.cabinetDark);
  cabBot.position.set(0.0, -0.74, -0.35);
  const cabBack = new THREE.Mesh(new THREE.BoxGeometry(1.18, 1.56, 0.08), mats.cabinetDark);
  cabBack.position.set(0.0, 0.0, -0.78);
  cabinet.add(cabLeft, cabTop, cabBot, cabBack);

  // Polished steel contact flange around opening
  const flangeRight = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.56, 0.08), mats.frameFlange);
  flangeRight.position.set(0.54, 0.0, 0.10);
  const flangeTop = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.09, 0.08), mats.frameFlange);
  flangeTop.position.set(0.0, 0.735, 0.10);
  const flangeBot = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.09, 0.08), mats.frameFlange);
  flangeBot.position.set(0.0, -0.735, 0.10);
  cabinet.add(flangeRight, flangeTop, flangeBot);

  // Hinged door pivoted along left edge (-0.54, 0, 0.16)
  const doorPivot = new THREE.Group();
  doorPivot.position.set(-0.54, 0.0, 0.16);
  root.add(doorPivot);

  // Cutaway door frame + translucent inspection panel so gasket, magnet & interior air remain visible even when closed!
  const doorSlab = new THREE.Mesh(new THREE.BoxGeometry(0.98, 1.36, 0.06), mats.doorCutawayGlass);
  doorSlab.position.set(0.58, 0.0, 0.11);
  doorPivot.add(doorSlab);

  const railTop = new THREE.Mesh(new THREE.BoxGeometry(1.16, 0.09, 0.10), mats.fridgeSteel);
  railTop.position.set(0.58, 0.725, 0.11);
  const railBot = new THREE.Mesh(new THREE.BoxGeometry(1.16, 0.09, 0.10), mats.fridgeSteel);
  railBot.position.set(0.58, -0.725, 0.11);
  const railLeft = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.54, 0.10), mats.fridgeSteel);
  railLeft.position.set(0.045, 0.0, 0.11);
  const railRight = new THREE.Mesh(new THREE.BoxGeometry(0.09, 1.54, 0.10), mats.fridgeSteel);
  railRight.position.set(1.115, 0.0, 0.11);
  doorPivot.add(railTop, railBot, railLeft, railRight);

  // Brushed handle on right edge of door
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.72, 18), mats.frameFlange);
  handle.position.set(1.06, 0.05, 0.22);
  doorPivot.add(handle);

  // Accordion rubber gasket frame mounted on inner face of door
  const gasketGroup = new THREE.Group();
  gasketGroup.position.set(0.58, 0.0, 0.03);
  doorPivot.add(gasketGroup);

  const gTop = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.075, 0.07), mats.rubberGasket);
  gTop.position.set(0.0, 0.70, 0.0);
  const gBot = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.075, 0.07), mats.rubberGasket);
  gBot.position.set(0.0, -0.70, 0.0);
  const gLeft = new THREE.Mesh(new THREE.BoxGeometry(0.075, 1.44, 0.07), mats.rubberGasket);
  gLeft.position.set(-0.51, 0.0, 0.0);
  gasketGroup.add(gTop, gBot, gLeft);

  // Right gasket rubber sleeve (peels/cuts open in Beat 3 to reveal magnet!)
  const rubberSleeveRight = new THREE.Mesh(new THREE.BoxGeometry(0.082, 1.44, 0.078), mats.rubberGasket);
  rubberSleeveRight.position.set(0.51, 0.0, -0.005);
  gasketGroup.add(rubberSleeveRight);

  // Glowing flexible magnet core strip nestled inside the right gasket channel
  const magnetStrip = new THREE.Mesh(new THREE.BoxGeometry(0.044, 1.38, 0.042), mats.magnetStrip);
  magnetStrip.position.set(0.51, 0.0, -0.025);
  gasketGroup.add(magnetStrip);

  // Warm -> Cool air pocket particles inside cabinet
  const airGroup = new THREE.Group();
  cabinet.add(airGroup);
  const airSpecs = [
    [-0.20, 0.36, -0.20], [0.10, 0.42, -0.25], [0.28, 0.14, -0.18],
    [-0.12, -0.08, -0.22], [0.18, -0.28, -0.26], [-0.26, -0.44, -0.18],
  ];
  const airParticles = airSpecs.map((p, idx) => {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.055, 16, 16), mats.warmAir);
    m.position.set(p[0], p[1], p[2]);
    airGroup.add(m);
    return { mesh: m, base: p, phase: idx * 0.9 };
  });

  // Outside atmospheric push arrows pressing door shut from the right-front
  const vectorGroup = new THREE.Group();
  root.add(vectorGroup);
  for (let i = 0; i < 3; i++) {
    const a = makeArrow(mats.vectorPush, 0.34);
    a.rotation.y = Math.PI * 0.48;
    a.position.set(0.18 + (i - 1) * 0.24, (i - 1) * 0.28, 0.72);
    vectorGroup.add(a);
  }
  vectorGroup.visible = false;

  // Anchors
  const anchors = {
    door: new THREE.Object3D(),
    rubber: new THREE.Object3D(),
    magnet: new THREE.Object3D(),
    airInside: new THREE.Object3D(),
    sealFrame: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.door.position.set(0.28, 0.12, 0.25);
  anchors.rubber.position.set(1.08, 0.15, 0.04);
  anchors.magnet.position.set(1.09, -0.05, 0.01);
  anchors.airInside.position.set(0.05, 0.08, -0.20);
  anchors.sealFrame.position.set(0.54, 0.02, 0.14);
  anchors.plugLeft.position.set(-0.34, 0.0, 0.14);
  anchors.plugRight.position.set(0.56, 0.0, 0.14);

  root.add(anchors.airInside, anchors.sealFrame, anchors.plugLeft, anchors.plugRight);
  doorPivot.add(anchors.door);
  gasketGroup.add(anchors.rubber, anchors.magnet);

  return {
    root,
    doorPivot,
    rubberSleeveRight,
    magnetStrip,
    airParticles,
    vectorGroup,
    anchors,
  };
}
