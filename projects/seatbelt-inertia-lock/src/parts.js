// Parametric 3D Seatbelt B-Pillar Retractor: Notched Spool, Moving Belt Webbing, Brass Cup, Weighted Steel Ball & Tilting Lock Bar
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
    pillarDark: new THREE.MeshPhysicalMaterial({ color: 0x525d70, metalness: 0.62, roughness: 0.36 }),
    coverAcrylic: new THREE.MeshPhysicalMaterial({ color: 0x8fa0b8, metalness: 0.15, roughness: 0.18, transparent: true, opacity: 0.26, depthWrite: false }),
    housingSteel: new THREE.MeshPhysicalMaterial({ color: 0x6c788a, metalness: 0.82, roughness: 0.28 }),
    spoolSteel: new THREE.MeshPhysicalMaterial({ color: 0xbac4d0, metalness: 0.88, roughness: 0.22, emissive: 0x000000, emissiveIntensity: 0 }),
    beltFabric: new THREE.MeshPhysicalMaterial({ color: 0xd9483b, metalness: 0.05, roughness: 0.72 }),
    stripeOrange: new THREE.MeshPhysicalMaterial({ color: 0xff6b3d, metalness: 0.10, roughness: 0.45, emissive: 0x551805, emissiveIntensity: 0.4 }),
    brassCup: new THREE.MeshPhysicalMaterial({ color: 0xd9a24b, metalness: 0.85, roughness: 0.24 }),
    heavyBall: new THREE.MeshPhysicalMaterial({ color: 0xe6edf5, metalness: 0.94, roughness: 0.14 }),
    vectorPull: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.15, roughness: 0.28, emissive: 0xd98218, emissiveIntensity: 1.15, transparent: true, opacity: 0.94 }),
    vectorJam: new THREE.MeshPhysicalMaterial({ color: 0xff7b4d, metalness: 0.1, roughness: 0.22, emissive: 0xff5522, emissiveIntensity: 1.5, transparent: true, opacity: 0.96 }),
  };
}

export function buildSeatbeltAssembly(mats) {
  const root = new THREE.Group();

  // 1. Car B-Pillar Bracket & Cutaway Front Cover
  const backPlate = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.96, 0.06), mats.pillarDark);
  backPlate.position.set(0, 0.02, -0.14);
  root.add(backPlate);

  const frontCover = new THREE.Mesh(new THREE.BoxGeometry(0.60, 0.88, 0.04), mats.coverAcrylic);
  frontCover.position.set(0, 0.00, 0.18);
  root.add(frontCover);

  // 2. Rotating Notched Spool Reel (upper hub y = 0.20)
  const spoolGroup = new THREE.Group();
  spoolGroup.position.set(0.0, 0.20, 0.02);
  const core = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.22, 24), mats.spoolSteel);
  core.rotation.x = Math.PI / 2;
  spoolGroup.add(core);
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2;
    const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.042, 0.055, 0.23), mats.spoolSteel);
    tooth.position.set(Math.cos(a) * 0.175, Math.sin(a) * 0.175, 0);
    tooth.rotation.z = a;
    spoolGroup.add(tooth);
  }
  root.add(spoolGroup);

  // 3. Moving Seatbelt Strap + Sliding Markers (gliding upward immediately from t=0.0!)
  const beltStrip = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.92, 0.18), mats.beltFabric);
  beltStrip.position.set(0.17, 0.45, 0.02);
  root.add(beltStrip);

  const markers = [];
  for (let i = 0; i < 6; i++) {
    const mk = new THREE.Mesh(new THREE.BoxGeometry(0.040, 0.032, 0.185), mats.stripeOrange);
    root.add(mk);
    markers.push({ mesh: mk, phase: i / 6 });
  }

  // 4. Lower Sensor Cup + Weighted Steel Ball + Tilting Steel Lock Bar
  const cupBase = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.10, 0.08, 20), mats.brassCup);
  cupBase.position.set(-0.04, -0.32, 0.04);
  root.add(cupBase);

  const ballGroup = new THREE.Group();
  ballGroup.position.set(-0.04, -0.22, 0.04);
  const steelBall = new THREE.Mesh(new THREE.SphereGeometry(0.072, 22, 16), mats.heavyBall);
  ballGroup.add(steelBall);
  root.add(ballGroup);

  // Tilting Lock Bar pivoted at (-0.18, -0.04, 0.04) -> tips upward into spool teeth at (+0.02, 0.04)!
  const lockPivot = new THREE.Group();
  lockPivot.position.set(-0.18, -0.04, 0.04);
  const lockArm = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.045, 0.16), mats.stripeOrange);
  lockArm.position.set(0.11, 0.0, 0);
  lockPivot.add(lockArm);
  root.add(lockPivot);

  // 5. Force Vectors
  const vectorGroup = new THREE.Group();
  const pullArrow = makeArrow(mats.vectorPull, 0, 1, 0.24);
  pullArrow.position.set(0.28, 0.35, 0.08);
  const jamArrow = makeArrow(mats.vectorJam, 0.9, 0.45, 0.22);
  jamArrow.position.set(-0.24, -0.22, 0.10);
  vectorGroup.add(pullArrow, jamArrow);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 6. Anchors
  const anchorBelt = new THREE.Object3D(); anchorBelt.position.set(0.18, 0.52, 0.08); root.add(anchorBelt);
  const anchorSpool = new THREE.Object3D(); anchorSpool.position.set(0.0, 0.20, 0.12); root.add(anchorSpool);
  const anchorBall = new THREE.Object3D(); anchorBall.position.set(0.0, 0.0, 0.08); ballGroup.add(anchorBall);
  const anchorLock = new THREE.Object3D(); anchorLock.position.set(0.16, 0.02, 0.08); lockPivot.add(anchorLock);
  const dimLeft = new THREE.Object3D(); dimLeft.position.set(-0.20, -0.10, 0.14); root.add(dimLeft);
  const dimRight = new THREE.Object3D(); dimRight.position.set(0.18, -0.10, 0.14); root.add(dimRight);

  return {
    root,
    frontCover,
    spoolGroup,
    markers,
    ballGroup,
    lockPivot,
    vectorGroup,
    anchors: {
      belt: anchorBelt,
      spool: anchorSpool,
      ball: anchorBall,
      lockBar: anchorLock,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
