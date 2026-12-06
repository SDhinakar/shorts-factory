// Parametric 3D Pressure Cooker: 12 Pot Rim Hooks, 12 Rotating Bayonet Lid Teeth, Silicone Gasket, & Steam Vectors
import * as THREE from 'three';

function makeArrow(mat, dirX, dirY, len = 0.28) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.017, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.040, 0.092, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.046;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, dirY, 0).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

export function createMaterials() {
  return {
    potSteel: new THREE.MeshPhysicalMaterial({
      color: 0xaab5c2,
      metalness: 0.88,
      roughness: 0.24,
      clearcoat: 0.16,
      side: THREE.DoubleSide,
    }),
    cladDark: new THREE.MeshPhysicalMaterial({
      color: 0x2d333d,
      metalness: 0.76,
      roughness: 0.36,
    }),
    handlePhenolic: new THREE.MeshPhysicalMaterial({
      color: 0x1b1e24,
      metalness: 0.12,
      roughness: 0.45,
      clearcoat: 0.35,
    }),
    hookSteel: new THREE.MeshPhysicalMaterial({
      color: 0x707d8e,
      metalness: 0.84,
      roughness: 0.28,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
    }),
    lidTooth: new THREE.MeshPhysicalMaterial({
      color: 0xd0dae6,
      metalness: 0.88,
      roughness: 0.22,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
    }),
    dialFace: new THREE.MeshPhysicalMaterial({
      color: 0xe6ebf2,
      metalness: 0.12,
      roughness: 0.45,
    }),
    gasketOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.08,
      roughness: 0.42,
      emissive: 0x551805,
      emissiveIntensity: 0.45,
    }),
    steamPuff: new THREE.MeshPhysicalMaterial({
      color: 0xe8f1fc,
      metalness: 0.0,
      roughness: 0.9,
      transparent: true,
      opacity: 0.55,
    }),
    vectorSteam: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.15,
      roughness: 0.28,
      emissive: 0xd98218,
      emissiveIntensity: 1.15,
      transparent: true,
      opacity: 0.94,
    }),
    vectorClamp: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.22,
      emissive: 0xff5522,
      emissiveIntensity: 1.5,
      transparent: true,
      opacity: 0.96,
    }),
  };
}

export function buildCookerAssembly(mats) {
  const root = new THREE.Group();

  // 1. Pot Body (Open cutaway front arc so interior + rim teeth stay crisp!)
  const potGroup = new THREE.Group();
  root.add(potGroup);

  const potRadius = 0.54;
  const potHeight = 0.52;
  // Back 240° steel wall (cuts open the front 120° cleanly in cutaway!)
  const wallBackGeo = new THREE.CylinderGeometry(
    potRadius, potRadius, potHeight, 48, 1, true,
    Math.PI * 0.34, Math.PI * 1.32
  );
  const wallBack = new THREE.Mesh(wallBackGeo, mats.potSteel);
  wallBack.position.y = 0.0;
  potGroup.add(wallBack);

  // Front removable cutaway wall panel (visible Beats 1-2, slides down/away in Beat 3!)
  const wallFrontGeo = new THREE.CylinderGeometry(
    potRadius, potRadius, potHeight, 24, 1, true,
    -Math.PI * 0.34, Math.PI * 0.68
  );
  const wallFront = new THREE.Mesh(wallFrontGeo, mats.potSteel);
  potGroup.add(wallFront);

  // Heavy induction base disc + bottom floor
  const basePlate = new THREE.Mesh(
    new THREE.CylinderGeometry(potRadius + 0.012, potRadius + 0.012, 0.065, 48),
    mats.cladDark
  );
  basePlate.position.y = -potHeight * 0.5 - 0.032;
  potGroup.add(basePlate);

  // Twin side pot phenolic grip handles
  for (const side of [-1, 1]) {
    const grip = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.05, 0.12), mats.handlePhenolic);
    grip.position.set(side * (potRadius + 0.09), 0.12, 0);
    potGroup.add(grip);
  }

  // 2. 12 Inward Pot Rim Hooks spaced every 30° around top mouth (y = potHeight/2 = 0.26)
  const hooks = [];
  const LUG_COUNT = 12;
  const rimY = potHeight * 0.5;
  for (let i = 0; i < LUG_COUNT; i++) {
    const ang = (i / LUG_COUNT) * Math.PI * 2;
    const hookPivot = new THREE.Group();
    hookPivot.rotation.y = ang;

    // Vertical collar riser + inward overhanging thick steel hook lip
    const riser = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.085, 0.028), mats.hookSteel);
    riser.position.set(0, rimY + 0.042, potRadius + 0.008);
    const lip = new THREE.Mesh(new THREE.BoxGeometry(0.088, 0.026, 0.078), mats.hookSteel);
    lip.position.set(0, rimY + 0.072, potRadius - 0.025);
    const orangeEdge = new THREE.Mesh(new THREE.BoxGeometry(0.090, 0.010, 0.024), mats.gasketOrange);
    orangeEdge.position.set(0, rimY + 0.060, potRadius - 0.025);
    hookPivot.add(riser, lip, orangeEdge);
    potGroup.add(hookPivot);
    hooks.push(hookPivot);
  }

  // 3. Lid Assembly + 12 Outward Bayonet Teeth + Gasket + Twist Handle + Pressure Gauge
  const lidGroup = new THREE.Group();
  root.add(lidGroup);

  // Lid skirt & domed top plate (open cutaway front arc matching pot!)
  const lidCap = new THREE.Mesh(
    new THREE.CylinderGeometry(potRadius - 0.05, potRadius - 0.01, 0.065, 48),
    mats.potSteel
  );
  lidCap.position.y = rimY + 0.115;
  lidGroup.add(lidCap);

  // Silicone sealing gasket ring squeezed at rim interface
  const gasket = new THREE.Mesh(
    new THREE.TorusGeometry(potRadius - 0.028, 0.015, 12, 56),
    mats.gasketOrange
  );
  gasket.rotation.x = Math.PI / 2;
  gasket.position.y = rimY + 0.078;
  lidGroup.add(gasket);

  // 12 Lid Bayonet Teeth offset 15° initially (between pot hooks) then rotating +15° directly UNDER pot hooks!
  const lidTeeth = [];
  for (let i = 0; i < LUG_COUNT; i++) {
    const ang = (i / LUG_COUNT) * Math.PI * 2;
    const tPivot = new THREE.Group();
    tPivot.rotation.y = ang;
    const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.082, 0.024, 0.075), mats.lidTooth);
    tooth.position.set(0, rimY + 0.036, potRadius - 0.026);
    tPivot.add(tooth);
    lidGroup.add(tPivot);
    lidTeeth.push(tPivot);
  }

  // Long twist handle on right side + pressure regulator weight + dial gauge on top!
  const twistHandle = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.045, 0.085), mats.handlePhenolic);
  twistHandle.position.set(potRadius + 0.14, rimY + 0.11, 0);
  lidGroup.add(twistHandle);

  const valveBody = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.044, 0.09, 16), mats.cladDark);
  valveBody.position.set(-0.14, rimY + 0.19, 0.06);
  lidGroup.add(valveBody);

  // Analog Pressure Gauge facing camera
  const gaugeGroup = new THREE.Group();
  gaugeGroup.position.set(0.14, rimY + 0.21, 0.16);
  const dialCase = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.035, 24), mats.cladDark);
  dialCase.rotation.x = Math.PI / 2;
  const dialFace = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.038, 24), mats.dialFace);
  dialFace.rotation.x = Math.PI / 2;
  const needlePivot = new THREE.Group();
  needlePivot.position.z = 0.022;
  const needle = new THREE.Mesh(new THREE.BoxGeometry(0.010, 0.056, 0.008), mats.gasketOrange);
  needle.position.y = 0.022;
  needlePivot.add(needle);
  gaugeGroup.add(dialCase, dialFace, needlePivot);
  lidGroup.add(gaugeGroup);

  // 4. Steam Puffs above regulator valve (active Beats 1-2)
  const steamGroup = new THREE.Group();
  const puffs = [];
  for (let i = 0; i < 6; i++) {
    const p = new THREE.Mesh(new THREE.SphereGeometry(0.038 + i * 0.007, 12, 10), mats.steamPuff);
    p.position.set(-0.14 + Math.sin(i * 1.4) * 0.03, rimY + 0.28 + i * 0.09, 0.06);
    steamGroup.add(p);
    puffs.push(p);
  }
  root.add(steamGroup);

  // 5. Threat Inversion Force Vectors (Yellow upward steam vs Orange downward hook clamp!)
  const vectorGroup = new THREE.Group();
  const steamArrowL = makeArrow(mats.vectorSteam, 0, 1, 0.22);
  steamArrowL.position.set(-0.22, 0.06, 0.18);
  const steamArrowR = makeArrow(mats.vectorSteam, 0, 1, 0.22);
  steamArrowR.position.set(0.22, 0.06, 0.18);
  const clampArrowFront = makeArrow(mats.vectorClamp, 0, -1, 0.20);
  clampArrowFront.position.set(0.0, rimY + 0.42, potRadius - 0.02);
  vectorGroup.add(steamArrowL, steamArrowR, clampArrowFront);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 6. HUD World Anchors
  const anchorGauge = new THREE.Object3D();
  anchorGauge.position.set(0.14, rimY + 0.21, 0.18);
  lidGroup.add(anchorGauge);

  const anchorHandle = new THREE.Object3D();
  anchorHandle.position.set(potRadius + 0.16, rimY + 0.12, 0.02);
  lidGroup.add(anchorHandle);

  const anchorToothFront = new THREE.Object3D();
  anchorToothFront.position.set(0.0, rimY + 0.05, potRadius - 0.01);
  root.add(anchorToothFront);

  const anchorBite = new THREE.Object3D();
  anchorBite.position.set(0.0, rimY + 0.06, potRadius - 0.01);
  root.add(anchorBite);

  const anchorGasket = new THREE.Object3D();
  anchorGasket.position.set(-0.26, rimY + 0.08, potRadius - 0.10);
  lidGroup.add(anchorGasket);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.34, rimY + 0.05, potRadius * 0.82);
  root.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.34, rimY + 0.05, potRadius * 0.82);
  root.add(dimRight);

  return {
    root,
    wallFront,
    lidGroup,
    gasket,
    needlePivot,
    steamGroup,
    puffs,
    vectorGroup,
    steamArrowL,
    steamArrowR,
    clampArrowFront,
    anchors: {
      gauge: anchorGauge,
      handle: anchorHandle,
      toothFront: anchorToothFront,
      biteContact: anchorBite,
      gasket: anchorGasket,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
