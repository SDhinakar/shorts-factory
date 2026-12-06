// Parametric 3D Microwave Oven Cavity, Spinning Turntable, Perforated Metal Door Mesh, Giant 12cm Waves & Light Beams
import * as THREE from 'three';

export function createMaterials() {
  return {
    shellDark: new THREE.MeshPhysicalMaterial({ color: 0x2b313a, metalness: 0.72, roughness: 0.34 }),
    cavityWarm: new THREE.MeshPhysicalMaterial({ color: 0x4a3d34, metalness: 0.45, roughness: 0.45, emissive: 0x331604, emissiveIntensity: 0.35 }),
    meshSteel: new THREE.MeshPhysicalMaterial({ color: 0x9aa6b5, metalness: 0.88, roughness: 0.22 }),
    bowlWhite: new THREE.MeshPhysicalMaterial({ color: 0xf1efe9, metalness: 0.08, roughness: 0.28 }),
    foodGold: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.05, roughness: 0.55 }),
    heatWave: new THREE.MeshPhysicalMaterial({ color: 0xff6b3d, metalness: 0.1, roughness: 0.22, emissive: 0xff4500, emissiveIntensity: 1.35 }),
    lightBeam: new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, metalness: 0.05, roughness: 0.12, emissive: 0x0ea5e9, emissiveIntensity: 1.5, transparent: true, opacity: 0.88 }),
    holeDot: new THREE.MeshPhysicalMaterial({ color: 0x0a0c10, metalness: 0.1, roughness: 0.8 }),
  };
}

export function buildMicrowaveAssembly(mats) {
  const root = new THREE.Group();

  // 1. Microwave Box Housing + Removable Side Cutaway Wall (+X)
  const backWall = new THREE.Mesh(new THREE.BoxGeometry(1.10, 0.72, 0.05), mats.shellDark);
  backWall.position.set(0, 0, -0.45);
  const bottomPlate = new THREE.Mesh(new THREE.BoxGeometry(1.10, 0.05, 0.82), mats.cavityWarm);
  bottomPlate.position.set(0, -0.34, -0.06);
  const topPlate = new THREE.Mesh(new THREE.BoxGeometry(1.10, 0.05, 0.82), mats.shellDark);
  topPlate.position.set(0, 0.34, -0.06);
  const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.70, 0.82), mats.shellDark);
  leftWall.position.set(-0.53, 0, -0.06);
  const rightCutaway = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.70, 0.82), mats.shellDark);
  rightCutaway.position.set(0.53, 0, -0.06);
  root.add(backWall, bottomPlate, topPlate, leftWall, rightCutaway);

  // 2. Spinning Turntable & Food Bowl inside cavity (-Z..+Z)
  const turntable = new THREE.Group();
  turntable.position.set(-0.08, -0.28, -0.08);
  const tray = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 0.025, 24), mats.bowlWhite);
  const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.11, 0.10, 20), mats.foodGold);
  bowl.position.y = 0.06;
  turntable.add(tray, bowl);
  root.add(turntable);

  // 3. Front Perforated Metal Door Screen (+Z = 0.35) with 6x4 Hole Grid!
  const doorGroup = new THREE.Group();
  doorGroup.position.set(0, 0, 0.35);
  root.add(doorGroup);

  const doorScreen = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.60, 0.03), mats.meshSteel);
  doorGroup.add(doorScreen);

  const holeGeo = new THREE.CylinderGeometry(0.024, 0.024, 0.036, 12);
  holeGeo.rotateX(Math.PI / 2);
  for (let ix = -3; ix <= 3; ix++) {
    for (let iy = -2; iy <= 2; iy++) {
      const h = new THREE.Mesh(holeGeo, mats.holeDot);
      h.position.set(ix * 0.11, iy * 0.10, 0);
      doorGroup.add(h);
    }
  }

  // 4. Giant 12cm Microwave Sinusoidal Balloon Wave (travels from back -> door -> bounces back!)
  const wavePts = [];
  for (let i = 0; i <= 32; i++) {
    const u = i / 32;
    wavePts.push(new THREE.Vector3(Math.sin(u * Math.PI * 2) * 0.12, Math.cos(u * Math.PI * 2) * 0.06, -0.35 + u * 0.62));
  }
  const waveCurve = new THREE.CatmullRomCurve3(wavePts);
  const heatWave = new THREE.Mesh(new THREE.TubeGeometry(waveCurve, 48, 0.038, 12, false), mats.heatWave);
  heatWave.position.set(-0.08, 0.06, 0);
  root.add(heatWave);

  // 5. Thin Cyan Light Beams passing STRAIGHT OUT through the perforated door holes!
  const lightGroup = new THREE.Group();
  const beams = [];
  for (let b = 0; b < 4; b++) {
    const bm = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.55, 10), mats.lightBeam);
    bm.rotation.x = Math.PI / 2;
    bm.position.set((b % 2 === 0 ? -0.11 : 0.11), (b < 2 ? 0.10 : -0.10), 0.45);
    lightGroup.add(bm);
    beams.push(bm);
  }
  root.add(lightGroup);

  // 6. Anchors
  const anchorMesh = new THREE.Object3D(); anchorMesh.position.set(0.11, 0.10, 0.36); root.add(anchorMesh);
  const anchorWave = new THREE.Object3D(); anchorWave.position.set(-0.08, 0.08, 0.12); root.add(anchorWave);
  const anchorLight = new THREE.Object3D(); anchorLight.position.set(0.11, 0.10, 0.62); root.add(anchorLight);
  const dimLeft = new THREE.Object3D(); dimLeft.position.set(-0.22, 0.00, 0.36); root.add(dimLeft);
  const dimRight = new THREE.Object3D(); dimRight.position.set(0.22, 0.00, 0.36); root.add(dimRight);

  return {
    root,
    rightCutaway,
    turntable,
    heatWave,
    beams,
    anchors: {
      mesh: anchorMesh,
      heatWave: anchorWave,
      lightBeam: anchorLight,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
