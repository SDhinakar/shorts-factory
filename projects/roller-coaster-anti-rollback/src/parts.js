// Parametric 3D Roller Coaster Lift Hill, Sawtooth Spine, Haul Chain, & Anti-Rollback Shark Fins
import * as THREE from 'three';

function makeArrow(mat, dirX, dirY, len = 0.28) {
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
    railSteel: new THREE.MeshPhysicalMaterial({
      color: 0xaab5c2,
      metalness: 0.88,
      roughness: 0.24,
      clearcoat: 0.16,
    }),
    spineSteel: new THREE.MeshPhysicalMaterial({
      color: 0x5c6674,
      metalness: 0.80,
      roughness: 0.34,
    }),
    carShell: new THREE.MeshPhysicalMaterial({
      color: 0xd9483b, // Iconic theme-park coaster car crimson-red
      metalness: 0.25,
      roughness: 0.30,
      clearcoat: 0.65,
    }),
    chassisDark: new THREE.MeshPhysicalMaterial({
      color: 0x2d333d,
      metalness: 0.78,
      roughness: 0.38,
    }),
    sharkFin: new THREE.MeshPhysicalMaterial({
      color: 0x9aa6b5,
      metalness: 0.84,
      roughness: 0.28,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
    }),
    accentOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.25,
      roughness: 0.32,
      emissive: 0x551805,
      emissiveIntensity: 0.50,
    }),
    chainSteel: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.80,
      roughness: 0.28,
    }),
    vectorLock: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.22,
      emissive: 0xff5522,
      emissiveIntensity: 1.50,
      transparent: true,
      opacity: 0.96,
    }),
    vectorGrav: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.15,
      roughness: 0.28,
      emissive: 0xd98218,
      emissiveIntensity: 1.15,
      transparent: true,
      opacity: 0.94,
    }),
  };
}

export function buildCoasterAssembly(mats) {
  const root = new THREE.Group();

  // Tilted 26° uphill lift hill group (+X = uphill right, -X = downhill left, +Y = up from track)
  const hillGroup = new THREE.Group();
  hillGroup.rotation.z = 0.45; // ~25.8 deg lift slope
  root.add(hillGroup);

  // 1. Twin Cylindrical Steel Coaster Rails (separate railFront for cutaway clarity!) + Center Sawtooth Spine Rack
  const railGeo = new THREE.CylinderGeometry(0.024, 0.024, 3.6, 14);
  railGeo.rotateZ(Math.PI / 2);
  const railBack = new THREE.Mesh(railGeo, mats.railSteel);
  railBack.position.set(0, -0.024, -0.24);
  const railFront = new THREE.Mesh(railGeo, mats.railSteel);
  railFront.position.set(0, -0.024, 0.24);
  hillGroup.add(railBack, railFront);

  // Spine channel base beam
  const spineBeam = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.055, 0.10), mats.chassisDark);
  spineBeam.position.set(0, -0.03, 0);
  hillGroup.add(spineBeam);

  // Scrolling Sawtooth Rack Teeth along center spine (pitch = 0.22m, -1.76..+1.76)
  // Smooth ramp up from left (-X) -> right (+X), steep vertical wall facing right (+X) to catch fins!
  const toothShape = new THREE.Shape();
  toothShape.moveTo(0.0, 0.0);
  toothShape.lineTo(0.185, 0.095);
  toothShape.lineTo(0.172, 0.0);
  toothShape.closePath();
  const toothGeo = new THREE.ExtrudeGeometry(toothShape, {
    depth: 0.085,
    bevelEnabled: true,
    bevelSize: 0.003,
    bevelThickness: 0.003,
  });
  toothGeo.translate(0, 0, -0.0425);

  const PITCH = 0.22;
  const rackGroup = new THREE.Group();
  const teeth = [];
  for (let i = -8; i <= 8; i++) {
    const tm = new THREE.Mesh(toothGeo, mats.spineSteel);
    tm.position.set(i * PITCH, -0.005, 0);
    // Highlight catching wall tip in bright orange on central teeth
    const lip = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.092, 0.088), mats.accentOrange);
    lip.position.set(0.180, 0.046, 0);
    tm.add(lip);
    rackGroup.add(tm);
    teeth.push(tm);
  }
  hillGroup.add(rackGroup);

  // Track cross-ties connecting rails beneath spine
  const tieGeo = new THREE.BoxGeometry(0.06, 0.04, 0.56);
  const ties = [];
  for (let i = -8; i <= 8; i++) {
    const tie = new THREE.Mesh(tieGeo, mats.chassisDark);
    tie.position.set(i * PITCH, -0.06, 0);
    rackGroup.add(tie);
    ties.push(tie);
  }

  // 2. Lift Haul Chain Links (snaps violently apart in Beat 1/2!)
  const chainLeft = new THREE.Group();
  const chainRight = new THREE.Group();
  const linkGeo = new THREE.TorusGeometry(0.022, 0.007, 8, 14);
  for (let i = 0; i < 14; i++) {
    const lk = new THREE.Mesh(linkGeo, mats.chainSteel);
    lk.position.set(-0.08 - i * 0.045, 0.04, 0);
    lk.rotation.x = i % 2 === 0 ? 0 : Math.PI / 2;
    chainLeft.add(lk);
  }
  for (let i = 0; i < 18; i++) {
    const rk = new THREE.Mesh(linkGeo, mats.chainSteel);
    rk.position.set(0.08 + i * 0.045, 0.04, 0);
    rk.rotation.x = i % 2 === 0 ? 0 : Math.PI / 2;
    chainRight.add(rk);
  }
  chainLeft.position.set(0, 0.04, 0.07);
  chainRight.position.set(0, 0.04, 0.07);
  hillGroup.add(chainLeft, chainRight);

  // 3. Roller Coaster Car Cutaway Frame (wheels sit cleanly on y=0 rails!)
  const carGroup = new THREE.Group();
  hillGroup.add(carGroup);

  // 4 Track Wheels (separate frontWheels so cutaway cleanly exposes center sawtooth teeth & shark fins!)
  const wheelGeo = new THREE.CylinderGeometry(0.075, 0.075, 0.045, 20);
  wheelGeo.rotateX(Math.PI / 2);
  const wheels = [];
  const frontWheels = [];
  for (const wx of [-0.30, 0.30]) {
    for (const wz of [-0.24, 0.24]) {
      const wh = new THREE.Mesh(wheelGeo, mats.railSteel);
      wh.position.set(wx, 0.075, wz);
      const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 0.052, 10), mats.accentOrange);
      hub.rotation.x = Math.PI / 2;
      wh.add(hub);
      carGroup.add(wh);
      wheels.push(wh);
      if (wz > 0) frontWheels.push(wh);
    }
  }

  // Open under-chassis truss + upper contoured red coaster car body
  const chassisTop = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.06, 0.56), mats.chassisDark);
  chassisTop.position.set(0, 0.19, 0);
  chassisTop.castShadow = true;
  carGroup.add(chassisTop);

  const carNose = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.22, 0.54), mats.carShell);
  carNose.position.set(0, 0.33, 0);
  carNose.castShadow = true;
  carGroup.add(carNose);

  // Curved nose cowl on +X uphill front + padded restraint bar hint
  const cowl = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.54, 16), mats.carShell);
  cowl.rotation.x = Math.PI / 2;
  cowl.position.set(0.41, 0.33, 0);
  carGroup.add(cowl);

  // Side cutaway cover plate (covers underside fins in Beat 1-2, slides off cleanly in Beat 3!)
  const sideSkirt = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.20, 0.025), mats.carShell);
  sideSkirt.position.set(0, 0.12, 0.27);
  carGroup.add(sideSkirt);

  // 4. Two Heavy Pivoting Steel "Shark-Fin" Dogs mounted under chassis on orange pivot pins!
  function makeSharkFin() {
    const pivot = new THREE.Group();
    const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.14, 14), mats.accentOrange);
    pin.rotation.x = Math.PI / 2;
    pivot.add(pin);

    // Fin arm extends downhill (-X) and down (-Y) so rotation.z < 0 lifts blunt catching tip cleanly OVER teeth!
    const sh = new THREE.Shape();
    sh.moveTo(0.03, 0.025);
    sh.lineTo(-0.205, -0.105); // catching blunt tip!
    sh.lineTo(-0.205, -0.142); // vertical catching face!
    sh.lineTo(-0.04, -0.055);  // curved belly sliding cleanly up sawtooth ramps
    sh.lineTo(0.03, -0.025);
    sh.closePath();

    const geo = new THREE.ExtrudeGeometry(sh, {
      depth: 0.068,
      bevelEnabled: true,
      bevelSize: 0.004,
      bevelThickness: 0.004,
    });
    geo.translate(0, 0, -0.034);
    const mesh = new THREE.Mesh(geo, mats.sharkFin);
    mesh.castShadow = true;
    pivot.add(mesh);

    // Bright orange catching nose plate on the blunt tip
    const tip = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.040, 0.072), mats.accentOrange);
    tip.position.set(-0.205, -0.123, 0);
    pivot.add(tip);

    return pivot;
  }

  const fin1 = makeSharkFin();
  fin1.position.set(0.20, 0.155, 0);
  carGroup.add(fin1);

  const fin2 = makeSharkFin();
  fin2.position.set(-0.02, 0.155, 0);
  carGroup.add(fin2);

  // 5. Threat Inversion Force Vectors (Gravity pulls car back -X; Tooth wall pushes +X locking fin!)
  const vectorGroup = new THREE.Group();
  const gravArrow = makeArrow(mats.vectorGrav, -1, 0, 0.34); // downhill gravity pull (-X along slope!)
  gravArrow.position.set(0.28, 0.56, 0.04);
  const lockArrow = makeArrow(mats.vectorLock, 1, 0, 0.28);  // steel tooth wall reaction pushing back uphill (+X)!
  lockArrow.position.set(-0.34, 0.04, 0.16);
  vectorGroup.add(gravArrow, lockArrow);
  vectorGroup.visible = false;
  carGroup.add(vectorGroup);

  // 6. HUD Anchors
  const anchorChain = new THREE.Object3D();
  anchorChain.position.set(0.0, 0.05, 0.07);
  hillGroup.add(anchorChain);

  const anchorCar = new THREE.Object3D();
  anchorCar.position.set(0.15, 0.36, 0.12);
  carGroup.add(anchorCar);

  const anchorFin1 = new THREE.Object3D();
  anchorFin1.position.set(-0.10, -0.06, 0.05);
  fin1.add(anchorFin1);

  const anchorFin2 = new THREE.Object3D();
  anchorFin2.position.set(-0.12, -0.07, 0.05);
  fin2.add(anchorFin2);

  const anchorBite = new THREE.Object3D();
  anchorBite.position.set(-0.205, -0.12, 0.05);
  fin1.add(anchorBite);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.28, 0.16, 0.12);
  carGroup.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.24, 0.16, 0.12);
  carGroup.add(dimRight);

  return {
    root,
    hillGroup,
    railFront,
    rackGroup,
    chainLeft,
    chainRight,
    carGroup,
    wheels,
    frontWheels,
    sideSkirt,
    fin1,
    fin2,
    vectorGroup,
    gravArrow,
    lockArrow,
    PITCH,
    anchors: {
      chain: anchorChain,
      carBody: anchorCar,
      fin1: anchorFin1,
      fin2: anchorFin2,
      bitePocket: anchorBite,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
