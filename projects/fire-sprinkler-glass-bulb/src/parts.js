// Parametric 3D Brass Fire Sprinkler Head, Glycerin Bulb + Shrinking Air Bubble, Pip Cap, Glass Shards & Water Jets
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
    pipeSteel: new THREE.MeshPhysicalMaterial({ color: 0x626c7a, metalness: 0.84, roughness: 0.28, side: THREE.DoubleSide }),
    brass: new THREE.MeshPhysicalMaterial({ color: 0xd9a24b, metalness: 0.88, roughness: 0.22, clearcoat: 0.2 }),
    glassTube: new THREE.MeshPhysicalMaterial({ color: 0xdcf0ff, metalness: 0.05, roughness: 0.08, transparent: true, opacity: 0.44 }),
    redFluid: new THREE.MeshPhysicalMaterial({ color: 0xff2a2a, metalness: 0.05, roughness: 0.20, emissive: 0xaa0808, emissiveIntensity: 0.75 }),
    airBubble: new THREE.MeshPhysicalMaterial({ color: 0xf4f8ff, metalness: 0.10, roughness: 0.10, emissive: 0x99bbff, emissiveIntensity: 0.5 }),
    waterBlue: new THREE.MeshPhysicalMaterial({ color: 0x38bdf8, metalness: 0.05, roughness: 0.15, emissive: 0x0284c7, emissiveIntensity: 0.55, transparent: true, opacity: 0.84 }),
    emberOrange: new THREE.MeshPhysicalMaterial({ color: 0xff6b3d, metalness: 0.0, roughness: 0.4, emissive: 0xff4500, emissiveIntensity: 1.4, transparent: true, opacity: 0.82 }),
    shardGlass: new THREE.MeshPhysicalMaterial({ color: 0xff8a8a, metalness: 0.1, roughness: 0.2, emissive: 0xff3333, emissiveIntensity: 0.4, transparent: true, opacity: 0.9 }),
    vectorHeat: new THREE.MeshPhysicalMaterial({ color: 0xf6be45, metalness: 0.15, roughness: 0.28, emissive: 0xd98218, emissiveIntensity: 1.15, transparent: true, opacity: 0.94 }),
    vectorBurst: new THREE.MeshPhysicalMaterial({ color: 0xff7b4d, metalness: 0.1, roughness: 0.22, emissive: 0xff5522, emissiveIntensity: 1.5, transparent: true, opacity: 0.96 }),
  };
}

export function buildSprinklerAssembly(mats) {
  const root = new THREE.Group();

  // 1. Overhead Ceiling Water Pipe (cutaway front slot showing pressurized blue water column!)
  const pipeShell = new THREE.Mesh(
    new THREE.CylinderGeometry(0.18, 0.18, 0.45, 28, 1, true, Math.PI * 0.35, Math.PI * 1.3),
    mats.pipeSteel
  );
  pipeShell.position.y = 0.58;
  const pipeFrontCover = new THREE.Mesh(
    new THREE.CylinderGeometry(0.18, 0.18, 0.45, 20, 1, true, -Math.PI * 0.35, Math.PI * 0.7),
    mats.pipeSteel
  );
  pipeFrontCover.position.y = 0.58;

  const waterColumn = new THREE.Mesh(new THREE.CylinderGeometry(0.145, 0.145, 0.42, 24), mats.waterBlue);
  waterColumn.position.y = 0.58;

  const brassNozzle = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.12, 0.16, 24), mats.brass);
  brassNozzle.position.y = 0.30;
  root.add(pipeShell, pipeFrontCover, waterColumn, brassNozzle);

  // 2. Twin Brass Frame Yoke Arms + Lower Star Deflector Wheel
  const yokeL = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.52, 0.055), mats.brass);
  yokeL.position.set(-0.20, 0.00, 0);
  yokeL.rotation.z = -0.14;
  const yokeR = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.52, 0.055), mats.brass);
  yokeR.position.set(0.20, 0.00, 0);
  yokeR.rotation.z = 0.14;
  const yokeBoss = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.11, 0.09, 20), mats.brass);
  yokeBoss.position.y = -0.25;

  // Star Deflector Plate (8 radial brass teeth!)
  const deflectorGroup = new THREE.Group();
  deflectorGroup.position.y = -0.31;
  const defDisc = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.025, 24), mats.brass);
  deflectorGroup.add(defDisc);
  for (let i = 0; i < 8; i++) {
    const t = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.03, 0.10), mats.brass);
    const a = (i / 8) * Math.PI * 2;
    t.position.set(Math.cos(a) * 0.25, 0, Math.sin(a) * 0.25);
    t.rotation.y = -a;
    deflectorGroup.add(t);
  }
  root.add(yokeL, yokeR, yokeBoss, deflectorGroup);

  // 3. Brass Pip Cap + Frangible Glycerin Glass Bulb + Internal Air Bubble!
  const pipCap = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.065, 0.07, 18), mats.brass);
  pipCap.position.y = 0.20;
  root.add(pipCap);

  const bulbGroup = new THREE.Group();
  bulbGroup.position.y = -0.02;
  const glassWall = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.36, 20), mats.glassTube);
  const liquidCore = new THREE.Mesh(new THREE.CylinderGeometry(0.054, 0.054, 0.33, 18), mats.redFluid);
  const airBubble = new THREE.Mesh(new THREE.SphereGeometry(0.038, 16, 12), mats.airBubble);
  airBubble.position.set(0, 0.09, 0.015);
  bulbGroup.add(glassWall, liquidCore, airBubble);
  root.add(bulbGroup);

  // 4. Rising Heat Embers (below nozzle in Beats 1-3)
  const emberGroup = new THREE.Group();
  const embers = [];
  for (let i = 0; i < 6; i++) {
    const em = new THREE.Mesh(new THREE.SphereGeometry(0.032, 10, 8), mats.emberOrange);
    em.position.set((i - 2.5) * 0.10, -0.65 + (i % 3) * 0.12, 0.08);
    emberGroup.add(em);
    embers.push(em);
  }
  root.add(emberGroup);

  // 5. Shattered Glass Shards + Downward Fanning Blue Water Spray Jets!
  const shardGroup = new THREE.Group();
  const shards = [];
  const shardGeo = new THREE.OctahedronGeometry(0.024, 0);
  for (let i = 0; i < 20; i++) {
    const sm = new THREE.Mesh(shardGeo, mats.shardGlass);
    const a = (i / 20) * Math.PI * 2;
    const dir = new THREE.Vector3(Math.cos(a), ((i % 3) - 1) * 0.35, Math.sin(a)).normalize();
    shardGroup.add(sm);
    shards.push({ mesh: sm, dir });
  }
  shardGroup.visible = false;
  root.add(shardGroup);

  const sprayGroup = new THREE.Group();
  const sprayJets = [];
  // Central vertical jet hitting deflector + 8 radial umbrella spray cones
  const mainJet = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.095, 0.56, 18), mats.waterBlue);
  mainJet.position.y = -0.02;
  sprayGroup.add(mainJet);
  for (let i = 0; i < 8; i++) {
    const jet = new THREE.Mesh(new THREE.ConeGeometry(0.085, 0.65, 12), mats.waterBlue);
    const a = (i / 8) * Math.PI * 2;
    jet.position.set(Math.cos(a) * 0.32, -0.46, Math.sin(a) * 0.32);
    jet.rotation.z = -Math.cos(a) * 0.72;
    jet.rotation.x = Math.sin(a) * 0.72;
    sprayGroup.add(jet);
    sprayJets.push(jet);
  }
  sprayGroup.visible = false;
  root.add(sprayGroup);

  // 6. Force Vectors (Yellow rising heat + Orange outward shatter)
  const vectorGroup = new THREE.Group();
  const heatArrow = makeArrow(mats.vectorHeat, 0, 1, 0.24);
  heatArrow.position.set(-0.34, -0.35, 0.14);
  const burstL = makeArrow(mats.vectorBurst, -1, 0.15, 0.20);
  burstL.position.set(-0.08, -0.02, 0.12);
  const burstR = makeArrow(mats.vectorBurst, 1, 0.15, 0.20);
  burstR.position.set(0.08, -0.02, 0.12);
  vectorGroup.add(heatArrow, burstL, burstR);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 7. HUD Anchors
  const anchorYoke = new THREE.Object3D();
  anchorYoke.position.set(0.20, 0.08, 0.06);
  root.add(anchorYoke);

  const anchorPipe = new THREE.Object3D();
  anchorPipe.position.set(0.0, 0.54, 0.16);
  root.add(anchorPipe);

  const anchorBulb = new THREE.Object3D();
  anchorBulb.position.set(0.0, -0.02, 0.08);
  root.add(anchorBulb);

  const anchorBubble = new THREE.Object3D();
  anchorBubble.position.set(0.0, 0.07, 0.08);
  root.add(anchorBubble);

  const anchorDeflector = new THREE.Object3D();
  anchorDeflector.position.set(0.0, -0.31, 0.20);
  root.add(anchorDeflector);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.22, -0.02, 0.12);
  root.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.22, -0.02, 0.12);
  root.add(dimRight);

  return {
    root,
    pipeFrontCover,
    pipCap,
    bulbGroup,
    airBubble,
    emberGroup,
    embers,
    shardGroup,
    shards,
    sprayGroup,
    vectorGroup,
    anchors: {
      yoke: anchorYoke,
      pipe: anchorPipe,
      bulb: anchorBulb,
      bubble: anchorBubble,
      deflector: anchorDeflector,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
