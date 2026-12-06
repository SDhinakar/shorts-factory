// Parametric 3D Fighter Jet Cockpit, Bubble Canopy, Wavy MDC Detonation Cord, Ejection Seat & Shatter Shards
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
    fuselageDark: new THREE.MeshPhysicalMaterial({
      color: 0x3b434f,
      metalness: 0.78,
      roughness: 0.30,
      clearcoat: 0.25,
    }),
    cockpitTub: new THREE.MeshPhysicalMaterial({
      color: 0x22262e,
      metalness: 0.60,
      roughness: 0.45,
    }),
    seatFrame: new THREE.MeshPhysicalMaterial({
      color: 0x4f5866,
      metalness: 0.72,
      roughness: 0.34,
    }),
    helmetWhite: new THREE.MeshPhysicalMaterial({
      color: 0xe8edf5,
      metalness: 0.15,
      roughness: 0.22,
      clearcoat: 0.70,
    }),
    visorDark: new THREE.MeshPhysicalMaterial({
      color: 0x161a20,
      metalness: 0.85,
      roughness: 0.12,
    }),
    canopyGlass: new THREE.MeshPhysicalMaterial({
      color: 0x9ac8f5,
      metalness: 0.08,
      roughness: 0.10,
      transparent: true,
      opacity: 0.42,
      side: THREE.DoubleSide,
    }),
    canopyArch: new THREE.MeshPhysicalMaterial({
      color: 0x626c7a,
      metalness: 0.82,
      roughness: 0.28,
    }),
    detCord: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.30,
      roughness: 0.25,
      emissive: 0xff4d1a,
      emissiveIntensity: 0.65,
    }),
    shardMat: new THREE.MeshPhysicalMaterial({
      color: 0xcbe4fa,
      metalness: 0.15,
      roughness: 0.25,
      emissive: 0xff8c42,
      emissiveIntensity: 0.35,
      transparent: true,
      opacity: 0.88,
    }),
    plumeMat: new THREE.MeshPhysicalMaterial({
      color: 0xffb347,
      metalness: 0.0,
      roughness: 0.4,
      emissive: 0xff6b22,
      emissiveIntensity: 1.6,
      transparent: true,
      opacity: 0.92,
    }),
    vectorRocket: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.15,
      roughness: 0.28,
      emissive: 0xd98218,
      emissiveIntensity: 1.15,
      transparent: true,
      opacity: 0.94,
    }),
    vectorBlast: new THREE.MeshPhysicalMaterial({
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

export function buildCockpitAssembly(mats) {
  const root = new THREE.Group();

  // 1. Forward Fighter Fuselage Nose & Cutaway Cockpit Tub (+X = nose forward, -X = aft)
  const hullGroup = new THREE.Group();
  root.add(hullGroup);

  // Lower fuselage spine beam & cockpit floor
  const tubFloor = new THREE.Mesh(new THREE.BoxGeometry(1.45, 0.12, 0.56), mats.cockpitTub);
  tubFloor.position.set(0.0, -0.20, 0);
  hullGroup.add(tubFloor);

  // Tapered forward nose cone (+X)
  const noseGeo = new THREE.ConeGeometry(0.28, 0.85, 24);
  noseGeo.rotateZ(-Math.PI / 2);
  const nose = new THREE.Mesh(noseGeo, mats.fuselageDark);
  nose.position.set(1.05, -0.10, 0);
  hullGroup.add(nose);

  // Rear fuselage bulkhead (-X)
  const aftHull = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.38, 0.58), mats.fuselageDark);
  aftHull.position.set(-0.78, -0.05, 0);
  hullGroup.add(aftHull);

  // Back wall cockpit sill (-Z) & removable front cutaway wall (+Z)
  const backWall = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.28, 0.05), mats.fuselageDark);
  backWall.position.set(-0.02, -0.04, -0.27);
  hullGroup.add(backWall);

  const frontWall = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.28, 0.05), mats.fuselageDark);
  frontWall.position.set(-0.02, -0.04, 0.27);
  hullGroup.add(frontWall);

  // 2. Ejection Seat & Pilot Helmet Assembly (slides up Y in Beat 5!)
  const seatGroup = new THREE.Group();
  seatGroup.position.set(-0.10, -0.08, 0);
  root.add(seatGroup);

  const seatBack = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.50, 0.28), mats.seatFrame);
  seatBack.position.set(-0.10, 0.22, 0);
  seatBack.rotation.z = 0.14;
  const seatPan = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.08, 0.28), mats.seatFrame);
  seatPan.position.set(0.04, 0.02, 0);
  const headbox = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.14, 0.22), mats.detCord);
  headbox.position.set(-0.14, 0.50, 0);

  // Pilot torso & helmet with dark visor
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.12, 0.26, 14), mats.cockpitTub);
  torso.position.set(0.02, 0.18, 0);
  const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.105, 18, 14), mats.helmetWhite);
  helmet.position.set(0.01, 0.39, 0);
  const visor = new THREE.Mesh(new THREE.SphereGeometry(0.108, 16, 12, -0.7, 1.4, 0.9, 0.8), mats.visorDark);
  visor.position.set(0.02, 0.39, 0);
  visor.rotation.y = Math.PI / 2;

  // Twin rocket plumes under seat (hidden until Beat 5 launch!)
  const plumeL = new THREE.Mesh(new THREE.ConeGeometry(0.055, 0.38, 12), mats.plumeMat);
  plumeL.rotation.x = Math.PI;
  plumeL.position.set(-0.08, -0.22, -0.07);
  plumeL.visible = false;
  const plumeR = plumeL.clone();
  plumeR.position.z = 0.07;
  seatGroup.add(seatBack, seatPan, headbox, torso, helmet, visor, plumeL, plumeR);

  // 3. Curved Thick Bubble Canopy + Outer Sill Frame + Inner Wavy MDC Detonation Cord!
  const canopyGroup = new THREE.Group();
  root.add(canopyGroup);

  // Arched bubble canopy (elliptical half-cylinder/dome stretched along X)
  const canopyGeo = new THREE.SphereGeometry(0.54, 32, 18, 0, Math.PI * 2, 0, Math.PI * 0.52);
  canopyGeo.scale(1.18, 0.72, 0.52);
  const canopyMesh = new THREE.Mesh(canopyGeo, mats.canopyGlass);
  canopyMesh.position.set(-0.02, 0.10, 0);
  canopyGroup.add(canopyMesh);

  // Front & rear canopy sill rails
  const archBow = new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.022, 10, 28, Math.PI), mats.canopyArch);
  archBow.rotation.y = Math.PI / 2;
  archBow.position.set(0.32, 0.10, 0);
  canopyGroup.add(archBow);

  // Wavy sinusoidal MDC Detonation Cord hugging the inner roof of the canopy!
  const cordPts = [];
  for (let i = 0; i <= 40; i++) {
    const u = (i / 40) * 2 - 1; // -1..+1 along X
    const x = -0.02 + u * 0.48;
    const z = Math.sin(u * Math.PI * 3.5) * 0.16;
    const normR = Math.sqrt(Math.max(0.05, 1 - u * u * 0.78 - (z / 0.27) * (z / 0.27) * 0.55));
    const y = 0.10 + normR * 0.36;
    cordPts.push(new THREE.Vector3(x, y, z));
  }
  const cordCurve = new THREE.CatmullRomCurve3(cordPts);
  const cordGeo = new THREE.TubeGeometry(cordCurve, 64, 0.015, 10, false);
  const cordMesh = new THREE.Mesh(cordGeo, mats.detCord);
  root.add(cordMesh);

  // 4. Glass Powder / Fragment Shards (hidden until Beat 4 blast!)
  const shardGroup = new THREE.Group();
  const shards = [];
  const shardGeo = new THREE.OctahedronGeometry(0.028, 0);
  for (let i = 0; i < 36; i++) {
    const u = ((i % 9) - 4) / 4.2;
    const v = (Math.floor(i / 9) - 1.5) / 1.8;
    const sx = -0.02 + u * 0.44;
    const sz = v * 0.20;
    const sy = 0.38 - Math.abs(u) * 0.10;
    const sm = new THREE.Mesh(shardGeo, mats.shardMat);
    sm.position.set(sx, sy, sz);
    sm.rotation.set(i * 0.7, i * 1.1, i * 0.4);
    const dir = new THREE.Vector3(u * 0.65, 0.75 + (i % 3) * 0.22, v * 0.85).normalize();
    shardGroup.add(sm);
    shards.push({ mesh: sm, base: new THREE.Vector3(sx, sy, sz), dir });
  }
  shardGroup.visible = false;
  root.add(shardGroup);

  // 5. Force & Blast Vectors
  const vectorGroup = new THREE.Group();
  const seatArrow = makeArrow(mats.vectorRocket, 0, 1, 0.32);
  seatArrow.position.set(-0.24, -0.08, 0.36);
  const blastArrowL = makeArrow(mats.vectorBlast, -0.5, 0.9, 0.20);
  blastArrowL.position.set(-0.18, 0.48, 0.10);
  const blastArrowR = makeArrow(mats.vectorBlast, 0.5, 0.9, 0.20);
  blastArrowR.position.set(0.14, 0.48, 0.10);
  vectorGroup.add(seatArrow, blastArrowL, blastArrowR);
  root.add(vectorGroup);

  // 6. HUD World Anchors
  const anchorCanopy = new THREE.Object3D();
  anchorCanopy.position.set(0.10, 0.46, 0.08);
  root.add(anchorCanopy);

  const anchorSeat = new THREE.Object3D();
  anchorSeat.position.set(-0.08, 0.15, 0.10);
  seatGroup.add(anchorSeat);

  const anchorCord = new THREE.Object3D();
  anchorCord.position.set(0.02, 0.44, 0.08);
  root.add(anchorCord);

  const anchorShatter = new THREE.Object3D();
  anchorShatter.position.set(0.0, 0.45, 0.05);
  root.add(anchorShatter);

  const anchorHelmet = new THREE.Object3D();
  anchorHelmet.position.set(0.01, 0.42, 0.08);
  seatGroup.add(anchorHelmet);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.42, 0.36, 0.14);
  root.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.38, 0.36, 0.14);
  root.add(dimRight);

  return {
    root,
    frontWall,
    seatGroup,
    plumeL,
    plumeR,
    canopyGroup,
    cordMesh,
    shardGroup,
    shards,
    vectorGroup,
    seatArrow,
    blastArrowL,
    blastArrowR,
    anchors: {
      canopy: anchorCanopy,
      seat: anchorSeat,
      cord: anchorCord,
      shatterCenter: anchorShatter,
      helmet: anchorHelmet,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
