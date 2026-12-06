// Parametric 3D Escalator Steps, Hinged Comb Plate, Hair-Trigger Springs, Microswitch, & Drive Disc Brake Calipers
import * as THREE from 'three';

function makeArrow(mat, dirX, dirY, len = 0.24) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.084, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.042;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, dirY, 0).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

export function createMaterials() {
  return {
    stepSilver: new THREE.MeshPhysicalMaterial({ color: 0xa2adb8, metalness: 0.85, roughness: 0.28 }),
    hazardYellow: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.15, roughness: 0.35 }),
    pitSteel: new THREE.MeshPhysicalMaterial({ color: 0x2c3340, metalness: 0.72, roughness: 0.38 }),
    shoeRed: new THREE.MeshPhysicalMaterial({ color: 0xd9483b, metalness: 0.10, roughness: 0.42, clearcoat: 0.35 }),
    combAluminum: new THREE.MeshPhysicalMaterial({ color: 0xc8d2de, metalness: 0.88, roughness: 0.22 }),
    switchOrange: new THREE.MeshPhysicalMaterial({ color: 0xff6b3d, metalness: 0.25, roughness: 0.30, emissive: 0x551805, emissiveIntensity: 0.45 }),
    discSteel: new THREE.MeshPhysicalMaterial({ color: 0x9aa6b5, metalness: 0.88, roughness: 0.22, emissive: 0x000000, emissiveIntensity: 0 }),
    vectorLift: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.15, roughness: 0.28, emissive: 0xd98218, emissiveIntensity: 1.15, transparent: true, opacity: 0.94 }),
    vectorBrake: new THREE.MeshPhysicalMaterial({ color: 0xff7b4d, metalness: 0.1, roughness: 0.22, emissive: 0xff5522, emissiveIntensity: 1.5, transparent: true, opacity: 0.96 }),
  };
}

export function buildEscalatorAssembly(mats) {
  const root = new THREE.Group();

  // 1. Diagonal Moving Escalator Steps (-X low -> 0 landing)
  const steps = [];
  for (let i = 0; i < 6; i++) {
    const st = new THREE.Group();
    const tread = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.08, 0.54), mats.stepSilver);
    const edge = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.085, 0.545), mats.hazardYellow);
    edge.position.x = 0.13;
    st.add(tread, edge);
    root.add(st);
    steps.push({ group: st, idx: i });
  }

  // 2. Under-Floor Pit Frame & Removable Floor Shroud (+X landing)
  const pitBase = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.06, 0.60), mats.pitSteel);
  pitBase.position.set(0.45, -0.34, 0);
  root.add(pitBase);

  const floorCover = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.08, 0.62), mats.pitSteel);
  floorCover.position.set(0.62, 0.14, 0.04);
  root.add(floorCover);

  // 3. Hinged Floating Comb Plate + 8 Interlocking Comb Teeth + Coil Springs + Microswitch
  const combPivot = new THREE.Group();
  combPivot.position.set(0.55, 0.18, 0);
  root.add(combPivot);

  const combBase = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.045, 0.52), mats.combAluminum);
  combBase.position.set(-0.21, 0, 0);
  combPivot.add(combBase);

  for (let k = -3; k <= 3; k++) {
    const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.022, 0.032), mats.combAluminum);
    tooth.position.set(-0.46, -0.008, k * 0.068);
    combPivot.add(tooth);
  }

  // Coil Springs & Microswitch directly under the comb plate!
  const springL = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.036, 0.14, 12), mats.hazardYellow);
  springL.position.set(0.24, 0.08, 0.14);
  const springR = springL.clone();
  springR.position.z = -0.14;
  root.add(springL, springR);

  const switchBox = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.09, 0.14), mats.pitSteel);
  switchBox.position.set(0.36, 0.02, 0.16);
  const switchPin = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.08, 12), mats.switchOrange);
  switchPin.position.set(0.36, 0.09, 0.16);
  root.add(switchBox, switchPin);

  // 4. Red Sneaker Sole pushing into comb teeth
  const shoeGroup = new THREE.Group();
  const sole = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.05, 0.14), mats.stepSilver);
  const upper = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.11, 0.13), mats.shoeRed);
  upper.position.set(-0.02, 0.075, 0);
  shoeGroup.add(sole, upper);
  shoeGroup.position.set(-0.25, 0.25, 0.04);
  root.add(shoeGroup);

  // 5. Main Drive Disc & Twin Electromagnetic Brake Calipers inside Pit
  const driveDisc = new THREE.Group();
  driveDisc.position.set(0.62, -0.14, 0.06);
  const discCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.05, 24), mats.discSteel);
  discCyl.rotation.x = Math.PI / 2;
  driveDisc.add(discCyl);
  for (let s = 0; s < 4; s++) {
    const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.31, 0.055), mats.pitSteel);
    spoke.rotation.z = (s / 4) * Math.PI;
    driveDisc.add(spoke);
  }
  root.add(driveDisc);

  const caliperTop = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.06, 0.12), mats.switchOrange);
  caliperTop.position.set(0.62, 0.06, 0.06);
  const caliperBot = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.06, 0.12), mats.switchOrange);
  caliperBot.position.set(0.62, -0.30, 0.06);
  root.add(caliperTop, caliperBot);

  // 6. Force Vectors
  const vectorGroup = new THREE.Group();
  const liftArrow = makeArrow(mats.vectorLift, 0, 1, 0.22);
  liftArrow.position.set(0.12, 0.22, 0.18);
  const clampTopArrow = makeArrow(mats.vectorBrake, 0, -1, 0.18);
  clampTopArrow.position.set(0.62, 0.24, 0.14);
  vectorGroup.add(liftArrow, clampTopArrow);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 7. HUD Anchors
  const anchorShoe = new THREE.Object3D();
  anchorShoe.position.set(0.0, 0.06, 0.04);
  shoeGroup.add(anchorShoe);

  const anchorDisc = new THREE.Object3D();
  anchorDisc.position.set(0.62, -0.14, 0.08);
  root.add(anchorDisc);

  const anchorComb = new THREE.Object3D();
  anchorComb.position.set(-0.32, 0.02, 0.06);
  combPivot.add(anchorComb);

  const anchorSwitch = new THREE.Object3D();
  anchorSwitch.position.set(0.36, 0.10, 0.16);
  root.add(anchorSwitch);

  const anchorCaliper = new THREE.Object3D();
  anchorCaliper.position.set(0.62, -0.04, 0.10);
  root.add(anchorCaliper);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(0.08, 0.18, 0.16);
  root.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.56, 0.18, 0.16);
  root.add(dimRight);

  return {
    root,
    steps,
    floorCover,
    combPivot,
    switchPin,
    shoeGroup,
    driveDisc,
    caliperTop,
    caliperBot,
    vectorGroup,
    liftArrow,
    clampTopArrow,
    anchors: {
      shoe: anchorShoe,
      disc: anchorDisc,
      comb: anchorComb,
      switchPin: anchorSwitch,
      caliper: anchorCaliper,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
