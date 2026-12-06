// Parametric 3D Chainsaw, Guide Bar, Orbiting Teeth, Spinning Clutch Drum, Inertia Weight Arm & Wrap-Around Brake Band
import * as THREE from 'three';

function makeArrow(mat, dirX, dirY, len = 0.26) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.038, 0.088, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.044;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, dirY, 0).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

export function createMaterials() {
  return {
    sawOrange: new THREE.MeshPhysicalMaterial({ color: 0xe85d1a, metalness: 0.18, roughness: 0.34, clearcoat: 0.5 }),
    housingDark: new THREE.MeshPhysicalMaterial({ color: 0x252a32, metalness: 0.45, roughness: 0.42 }),
    barSteel: new THREE.MeshPhysicalMaterial({ color: 0x8f9aa8, metalness: 0.85, roughness: 0.26 }),
    drumSteel: new THREE.MeshPhysicalMaterial({ color: 0xc2ccd8, metalness: 0.90, roughness: 0.20, emissive: 0x000000, emissiveIntensity: 0 }),
    bandSteel: new THREE.MeshPhysicalMaterial({ color: 0xff6b3d, metalness: 0.65, roughness: 0.28, emissive: 0x551805, emissiveIntensity: 0.45 }),
    weightBrass: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.82, roughness: 0.26 }),
    vectorKick: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.15, roughness: 0.28, emissive: 0xd98218, emissiveIntensity: 1.15, transparent: true, opacity: 0.94 }),
    vectorClamp: new THREE.MeshPhysicalMaterial({ color: 0xff7b4d, metalness: 0.1, roughness: 0.22, emissive: 0xff5522, emissiveIntensity: 1.5, transparent: true, opacity: 0.96 }),
  };
}

export function buildSawAssembly(mats) {
  const root = new THREE.Group();
  const sawGroup = new THREE.Group();
  root.add(sawGroup);

  // 1. Rear Chainsaw Powerhead Body & Handles (-X)
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.36, 0.32), mats.sawOrange);
  body.position.set(-0.38, 0.04, 0);
  sawGroup.add(body);

  const rearHandle = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.18, 0.10), mats.housingDark);
  rearHandle.position.set(-0.78, 0.0, 0);
  sawGroup.add(rearHandle);

  const topLoop = new THREE.Mesh(new THREE.TorusGeometry(0.20, 0.025, 10, 24, Math.PI), mats.housingDark);
  topLoop.position.set(-0.22, 0.20, 0);
  sawGroup.add(topLoop);

  // Side Clutch Cover Plate (slides open in Beat 3!)
  const clutchCover = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.32, 0.03), mats.sawOrange);
  clutchCover.position.set(-0.26, 0.03, 0.18);
  sawGroup.add(clutchCover);

  // 2. Guide Bar (+X) & Orbiting Chain Cutters
  const bar = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.15, 0.026), mats.barSteel);
  bar.position.set(0.36, 0.02, 0.02);
  sawGroup.add(bar);

  const noseTip = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.028, 20), mats.barSteel);
  noseTip.rotation.x = Math.PI / 2;
  noseTip.position.set(0.835, 0.02, 0.02);
  sawGroup.add(noseTip);

  const teeth = [];
  const toothGeo = new THREE.BoxGeometry(0.042, 0.030, 0.034);
  for (let i = 0; i < 20; i++) {
    const tm = new THREE.Mesh(toothGeo, mats.drumSteel);
    sawGroup.add(tm);
    teeth.push({ mesh: tm, phase: i / 20 });
  }

  // 3. Spinning Clutch Drum + Wrap-Around Brake Band + Inertia Guard/Weight Pivot
  const drumGroup = new THREE.Group();
  drumGroup.position.set(-0.24, 0.02, 0.08);
  const drumCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.09, 24), mats.drumSteel);
  drumCyl.rotation.x = Math.PI / 2;
  drumGroup.add(drumCyl);
  for (let k = 0; k < 6; k++) {
    const notch = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.255, 0.095), mats.housingDark);
    notch.rotation.z = (k / 6) * Math.PI;
    drumGroup.add(notch);
  }
  sawGroup.add(drumGroup);

  // Steel wrap band around clutch drum (loose radius 1.18 -> clamped radius 1.00!)
  const brakeBand = new THREE.Mesh(new THREE.TorusGeometry(0.145, 0.016, 10, 32, Math.PI * 1.75), mats.bandSteel);
  brakeBand.position.set(-0.24, 0.02, 0.08);
  brakeBand.rotation.z = 0.2;
  sawGroup.add(brakeBand);

  // Weighted Inertia Lever & Hand Guard Pivoting at (-0.10, 0.14, 0.10)
  const guardPivot = new THREE.Group();
  guardPivot.position.set(-0.10, 0.14, 0.10);
  const guardPaddle = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.26, 0.18), mats.housingDark);
  guardPaddle.position.set(0.02, 0.13, 0);
  const inertiaWeight = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.075, 16), mats.weightBrass);
  inertiaWeight.rotation.x = Math.PI / 2;
  inertiaWeight.position.set(-0.04, 0.22, 0.04);
  const tripLink = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.024, 0.03), mats.weightBrass);
  tripLink.position.set(-0.07, -0.04, 0);
  guardPivot.add(guardPaddle, inertiaWeight, tripLink);
  sawGroup.add(guardPivot);

  // 4. Force Vectors (Yellow upward kickback vs Orange forward inertia snap)
  const vectorGroup = new THREE.Group();
  const kickArrow = makeArrow(mats.vectorKick, 0, 1, 0.26);
  kickArrow.position.set(0.72, 0.16, 0.08);
  const snapArrow = makeArrow(mats.vectorClamp, 1, -0.25, 0.24);
  snapArrow.position.set(-0.14, 0.36, 0.14);
  vectorGroup.add(kickArrow, snapArrow);
  vectorGroup.visible = false;
  sawGroup.add(vectorGroup);

  // 5. Anchors
  const anchorBarTip = new THREE.Object3D();
  anchorBarTip.position.set(0.68, 0.06, 0.06);
  sawGroup.add(anchorBarTip);

  const anchorGuard = new THREE.Object3D();
  anchorGuard.position.set(-0.08, 0.28, 0.12);
  sawGroup.add(anchorGuard);

  const anchorWeight = new THREE.Object3D();
  anchorWeight.position.set(-0.04, 0.22, 0.06);
  guardPivot.add(anchorWeight);

  const anchorDrum = new THREE.Object3D();
  anchorDrum.position.set(-0.24, 0.02, 0.12);
  sawGroup.add(anchorDrum);

  const anchorBand = new THREE.Object3D();
  anchorBand.position.set(-0.34, 0.10, 0.12);
  sawGroup.add(anchorBand);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.38, 0.02, 0.14);
  sawGroup.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(-0.04, 0.02, 0.14);
  sawGroup.add(dimRight);

  return {
    root,
    sawGroup,
    clutchCover,
    teeth,
    drumGroup,
    brakeBand,
    guardPivot,
    vectorGroup,
    kickArrow,
    snapArrow,
    anchors: {
      barTip: anchorBarTip,
      guard: anchorGuard,
      weightArm: anchorWeight,
      drum: anchorDrum,
      band: anchorBand,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
