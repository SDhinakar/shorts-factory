// Parametric 3D Submarine Conical Hatch & Hull Coaming Half-Section Cutaway (meters)
import * as THREE from 'three';

function makeArrow(mat, dirX, dirY, len = 0.18) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.036, 0.082, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.040;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, dirY, 0).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

function makeSectionCap(profilePts, mat) {
  const g = new THREE.Group();
  for (const sx of [-1, 1]) {
    const sh = new THREE.Shape();
    sh.moveTo(sx * profilePts[0][0], profilePts[0][1]);
    for (let i = 1; i < profilePts.length; i++) {
      sh.lineTo(sx * profilePts[i][0], profilePts[i][1]);
    }
    sh.closePath();
    const cap = new THREE.Mesh(new THREE.ShapeGeometry(sh), mat);
    cap.position.z = 0.001;
    g.add(cap);
  }
  return g;
}

export function createMaterials() {
  return {
    titaniumHull: new THREE.MeshPhysicalMaterial({
      color: 0x5c6979,
      metalness: 0.78,
      roughness: 0.34,
      clearcoat: 0.15,
      side: THREE.DoubleSide,
    }),
    coamingCut: new THREE.MeshPhysicalMaterial({
      color: 0x7e8c9e,
      metalness: 0.74,
      roughness: 0.30,
      side: THREE.DoubleSide,
    }),
    hatchCone: new THREE.MeshPhysicalMaterial({
      color: 0xa2b0c2,
      metalness: 0.80,
      roughness: 0.32,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
      side: THREE.DoubleSide,
    }),
    hatchCutFace: new THREE.MeshPhysicalMaterial({
      color: 0xc2ccd8,
      metalness: 0.72,
      roughness: 0.36,
      side: THREE.DoubleSide,
    }),
    sealRubber: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.08,
      roughness: 0.52,
      emissive: 0x551805,
      emissiveIntensity: 0.45,
    }),
    boltSteel: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.80,
      roughness: 0.28,
      emissive: 0x3b2404,
      emissiveIntensity: 0.22,
    }),
    oceanVector: new THREE.MeshPhysicalMaterial({
      color: 0x4fd1f5,
      metalness: 0.1,
      roughness: 0.24,
      emissive: 0x0ea5e9,
      emissiveIntensity: 1.40,
      transparent: true,
      opacity: 0.95,
    }),
    seatVector: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.24,
      emissive: 0xff5522,
      emissiveIntensity: 1.50,
      transparent: true,
      opacity: 0.96,
    }),
  };
}

export function buildHatchAssembly(mats) {
  const root = new THREE.Group();

  // 1. Conical Titanium Hull Coaming Ring (compact outer r=0.58 for generous 1080px horizontal margins)
  const coamingRing = [
    [0.24, -0.24],
    [0.58, -0.24],
    [0.58, -0.10],
    [0.48, -0.10],
    [0.48, 0.18],
    [0.36, 0.18],   // outer beveled throat (r = 0.36 -> 720mm)
    [0.295, -0.08], // inner beveled throat (r = 0.295 -> 600mm, 14 deg cone)
    [0.24, -0.08],
  ];
  const coamingVecs = coamingRing.map(([x, y]) => new THREE.Vector2(x, y));

  const coamingBack = new THREE.Group();
  const cBackMesh = new THREE.Mesh(
    new THREE.LatheGeometry(coamingVecs, 48, Math.PI * 0.5, Math.PI),
    mats.titaniumHull
  );
  cBackMesh.castShadow = true;
  cBackMesh.receiveShadow = true;
  coamingBack.add(cBackMesh);
  coamingBack.add(makeSectionCap(coamingRing, mats.coamingCut));

  // Flush orange bevel indicator strip on exact 14° cone throat wall
  const coneLen = Math.hypot(0.36 - 0.295, 0.18 - (-0.08));
  const coneAng = Math.atan2(0.36 - 0.295, 0.18 - (-0.08));
  for (const sx of [-1, 1]) {
    const bevelGuide = new THREE.Mesh(new THREE.BoxGeometry(0.008, coneLen, 0.012), mats.sealRubber);
    bevelGuide.position.set(sx * 0.3275, 0.05, 0.004);
    bevelGuide.rotation.z = -sx * coneAng;
    coamingBack.add(bevelGuide);
  }
  root.add(coamingBack);

  const coamingFront = new THREE.Group();
  const cFrontMesh = new THREE.Mesh(
    new THREE.LatheGeometry(coamingVecs, 48, -Math.PI * 0.5, Math.PI),
    mats.titaniumHull
  );
  cFrontMesh.castShadow = true;
  coamingFront.add(cFrontMesh);
  root.add(coamingFront);

  // 2. Beveled Titanium Hatch Lid (translates down along -Y under depth pressure!)
  const hatchGroup = new THREE.Group();
  root.add(hatchGroup);

  const lidProfile = [
    [0.001, 0.26],
    [0.39, 0.23],
    [0.39, 0.18],
    [0.352, 0.18],
    [0.288, -0.07],
    [0.24, -0.07],
    [0.24, 0.08],
    [0.001, 0.12],
  ];
  const lidVecs = lidProfile.map(([x, y]) => new THREE.Vector2(x, y));

  const lidBack = new THREE.Mesh(
    new THREE.LatheGeometry(lidVecs, 48, Math.PI * 0.5, Math.PI),
    mats.hatchCone
  );
  lidBack.castShadow = true;
  hatchGroup.add(lidBack);

  const fullLidShape = new THREE.Shape();
  fullLidShape.moveTo(-0.39, 0.18);
  fullLidShape.lineTo(-0.39, 0.23);
  fullLidShape.lineTo(0, 0.26);
  fullLidShape.lineTo(0.39, 0.23);
  fullLidShape.lineTo(0.39, 0.18);
  fullLidShape.lineTo(0.352, 0.18);
  fullLidShape.lineTo(0.288, -0.07);
  fullLidShape.lineTo(0.24, -0.07);
  fullLidShape.lineTo(0.24, 0.08);
  fullLidShape.lineTo(0, 0.12);
  fullLidShape.lineTo(-0.24, 0.08);
  fullLidShape.lineTo(-0.24, -0.07);
  fullLidShape.lineTo(-0.288, -0.07);
  fullLidShape.lineTo(-0.352, 0.18);
  fullLidShape.closePath();
  const fullLidCap = new THREE.Mesh(new THREE.ShapeGeometry(fullLidShape), mats.hatchCutFace);
  fullLidCap.position.z = 0.002;
  hatchGroup.add(fullLidCap);

  const lidFront = new THREE.Mesh(
    new THREE.LatheGeometry(lidVecs, 48, -Math.PI * 0.5, Math.PI),
    mats.hatchCone
  );
  lidFront.castShadow = true;
  hatchGroup.add(lidFront);

  // 3. Elastomeric Viton O-Ring Seal seated cleanly inside beveled cone gland
  const sealGroup = new THREE.Group();
  const sealCrossL = new THREE.Mesh(new THREE.SphereGeometry(0.025, 18, 16), mats.sealRubber);
  sealCrossL.position.set(-0.322, 0.055, 0.006);
  const sealCrossR = new THREE.Mesh(new THREE.SphereGeometry(0.025, 18, 16), mats.sealRubber);
  sealCrossR.position.set(0.322, 0.055, 0.006);
  const sealArc = new THREE.Mesh(
    new THREE.TorusGeometry(0.322, 0.021, 14, 48, Math.PI),
    mats.sealRubber
  );
  sealArc.rotation.x = Math.PI * 0.5;
  sealArc.rotation.z = Math.PI;
  sealArc.position.y = 0.055;
  sealGroup.add(sealCrossL, sealCrossR, sealArc);
  hatchGroup.add(sealGroup);

  // 4. Full 360° Perimeter Locking Bolts around Flange (visible whole-hatch ring in Beat 1-2!)
  const boltsGroup = new THREE.Group();
  const boltGeo = new THREE.CylinderGeometry(0.022, 0.022, 0.14, 6);
  const headGeo = new THREE.CylinderGeometry(0.036, 0.036, 0.032, 6);
  const bolts = [];
  const N_BOLTS = 10;
  for (let i = 0; i < N_BOLTS; i++) {
    const ang = (i / N_BOLTS) * Math.PI * 2;
    const bx = Math.cos(ang) * 0.42;
    const bz = Math.sin(ang) * 0.42;
    const bg = new THREE.Group();
    bg.position.set(bx, 0.21, bz);
    const shank = new THREE.Mesh(boltGeo, mats.boltSteel);
    const cap = new THREE.Mesh(headGeo, mats.boltSteel);
    cap.position.y = 0.075;
    bg.add(shank, cap);
    boltsGroup.add(bg);
    bolts.push(bg);
  }
  root.add(boltsGroup);

  // 5. Hydrostatic Ocean Pressure Arrows (compact height so NEVER hits colY=200..348 card!) + Inward Seat Vectors
  const vectorGroup = new THREE.Group();
  const seaArrows = [];
  for (const ax of [-0.26, -0.13, 0.0, 0.13, 0.26]) {
    const arr = makeArrow(mats.oceanVector, 0, -1, 0.16);
    arr.position.set(ax, 0.54, 0.05);
    vectorGroup.add(arr);
    seaArrows.push({ mesh: arr, baseY: 0.54, phase: Math.abs(ax) * 2.5 });
  }
  const seatArrows = [];
  for (const sx of [-1, 1]) {
    // Point INWARD & UP perpendicular to 14° cone seat wall (from x = ±0.56 pushing inward toward x = ±0.32!)
    const arr = makeArrow(mats.seatVector, -sx * 0.94, 0.28, 0.17);
    arr.position.set(sx * 0.56, 0.00, 0.08);
    vectorGroup.add(arr);
    seatArrows.push({ mesh: arr, sx });
  }
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 6. HUD Anchors
  const anchorTop = new THREE.Object3D();
  anchorTop.position.set(0.0, 0.25, 0.06);
  hatchGroup.add(anchorTop);

  const anchorBolts = new THREE.Object3D();
  anchorBolts.position.set(0.32, 0.26, 0.24);
  boltsGroup.add(anchorBolts);

  const anchorConeSeat = new THREE.Object3D();
  anchorConeSeat.position.set(0.32, 0.06, 0.02);
  coamingBack.add(anchorConeSeat);

  const anchorSeal = new THREE.Object3D();
  anchorSeal.position.set(0.32, 0.055, 0.02);
  sealGroup.add(anchorSeal);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.36, 0.18, 0.04);
  coamingBack.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.36, 0.18, 0.04);
  coamingBack.add(dimRight);

  return {
    root,
    coamingBack,
    coamingFront,
    hatchGroup,
    lidFront,
    sealCrossL,
    sealCrossR,
    sealArc,
    bolts,
    vectorGroup,
    seaArrows,
    seatArrows,
    anchors: {
      hatchTop: anchorTop,
      bolts: anchorBolts,
      coneSeat: anchorConeSeat,
      sealRing: anchorSeal,
      hatchCone: anchorTop,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
