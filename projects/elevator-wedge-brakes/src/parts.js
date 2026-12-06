// Parametric 3D industrial cross-section: ASME A17.1 Elevator Wedge Safety Gear on T-section Guide Rail
import * as THREE from 'three';

function makeHelixSpring(radius, height, turns, tubeR, mat) {
  const pts = [];
  const steps = turns * 18;
  for (let i = 0; i <= steps; i++) {
    const f = i / steps;
    const ang = f * turns * Math.PI * 2;
    pts.push(new THREE.Vector3(Math.cos(ang) * radius, f * height, Math.sin(ang) * radius));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  return new THREE.Mesh(new THREE.TubeGeometry(curve, steps, tubeR, 8, false), mat);
}

function makeForceArrow(mat, dirX, dirY, len = 0.24) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.017, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.095, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.046;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, dirY, 0).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

export function createMaterials() {
  return {
    railSteel: new THREE.MeshPhysicalMaterial({
      color: 0xb2bcc9,
      metalness: 0.85,
      roughness: 0.28,
      clearcoat: 0.12,
    }),
    housingDark: new THREE.MeshPhysicalMaterial({
      color: 0x353c47,
      metalness: 0.72,
      roughness: 0.40,
    }),
    housingCut: new THREE.MeshPhysicalMaterial({
      color: 0x525c6c,
      metalness: 0.68,
      roughness: 0.36,
      clearcoat: 0.15,
    }),
    springWire: new THREE.MeshPhysicalMaterial({
      color: 0xe3a444,
      metalness: 0.80,
      roughness: 0.28,
    }),
    wedgeJaw: new THREE.MeshPhysicalMaterial({
      color: 0x6f7b8d,
      metalness: 0.76,
      roughness: 0.42,
      emissive: 0x000000,
      emissiveIntensity: 0.0,
    }),
    cableSteel: new THREE.MeshPhysicalMaterial({
      color: 0xc2cbd6,
      metalness: 0.82,
      roughness: 0.30,
    }),
    accentOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.25,
      roughness: 0.34,
      clearcoat: 0.30,
      emissive: 0x551905,
      emissiveIntensity: 0.55,
    }),
    vectorClamp: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.25,
      emissive: 0xff5522,
      emissiveIntensity: 1.55,
      transparent: true,
      opacity: 0.96,
    }),
    vectorGravity: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      metalness: 0.15,
      roughness: 0.28,
      emissive: 0xd98218,
      emissiveIntensity: 1.10,
      transparent: true,
      opacity: 0.94,
    }),
    hazardStripe: new THREE.MeshPhysicalMaterial({
      color: 0xe69f35,
      metalness: 0.35,
      roughness: 0.42,
    }),
  };
}

export function buildElevatorAssembly(mats) {
  const root = new THREE.Group();

  // 1. Fixed Vertical Steel T-Section Guide Rail (rail blade half-width = 0.030m)
  const railGroup = new THREE.Group();
  const wallBase = new THREE.Mesh(new THREE.BoxGeometry(0.34, 3.8, 0.036), mats.housingDark);
  wallBase.position.set(0, 0, -0.22);
  railGroup.add(wallBase);

  const railBlade = new THREE.Mesh(new THREE.BoxGeometry(0.060, 3.8, 0.22), mats.railSteel);
  railBlade.position.set(0, 0, -0.09);
  railBlade.castShadow = true;
  railBlade.receiveShadow = true;
  railGroup.add(railBlade);

  const clipGeo = new THREE.BoxGeometry(0.42, 0.065, 0.05);
  for (let i = -3; i <= 3; i++) {
    const clip = new THREE.Mesh(clipGeo, mats.housingCut);
    clip.position.set(0, i * 0.48, -0.20);
    railGroup.add(clip);
  }
  root.add(railGroup);

  // 2. Elevator Car Safety Plank Assembly
  const cabGroup = new THREE.Group();
  root.add(cabGroup);

  const upperBeam = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.11, 0.40), mats.housingDark);
  upperBeam.position.set(0, 0.50, -0.03);
  upperBeam.castShadow = true;
  cabGroup.add(upperBeam);

  const lowerBeam = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.095, 0.36), mats.housingDark);
  lowerBeam.position.set(0, -0.46, -0.03);
  lowerBeam.castShadow = true;
  cabGroup.add(lowerBeam);

  for (const sx of [-1, 1]) {
    const cheek = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.90, 0.34), mats.housingDark);
    cheek.position.set(sx * 0.44, 0.02, -0.03);
    cheek.castShadow = true;
    cabGroup.add(cheek);
  }

  // Exact Matched 12.4° Tapered Ramp Chocks (slope dx/dy = 0.22 so outer wedge sits FLUSH at every height!)
  // At y = -0.34 (local to block), inner wall sits at x = ±0.264; at y = +0.34, inner wall narrows to x = ±0.114
  const RAMP_SLOPE = 0.22;
  function buildRampChock(side) {
    const sh = new THREE.Shape();
    sh.moveTo(side * 0.398, -0.34);
    sh.lineTo(side * 0.264, -0.34);
    sh.lineTo(side * 0.114, 0.34);
    sh.lineTo(side * 0.398, 0.34);
    sh.closePath();
    const g = new THREE.ExtrudeGeometry(sh, {
      depth: 0.22,
      bevelEnabled: true,
      bevelSize: 0.004,
      bevelThickness: 0.004,
    });
    g.translate(0, 0, -0.15);
    return new THREE.Mesh(g, mats.housingCut);
  }
  cabGroup.add(buildRampChock(-1), buildRampChock(1));

  // Flush orange slope guide strips running cleanly along the exact 12.4° ramp line
  const slopeLen = Math.hypot(0.15, 0.68);
  const slopeAngle = Math.atan2(0.15, 0.68);
  for (const sx of [-1, 1]) {
    const rampTrim = new THREE.Mesh(new THREE.BoxGeometry(0.012, slopeLen, 0.226), mats.accentOrange);
    rampTrim.position.set(sx * 0.189, 0.0, -0.04);
    rampTrim.rotation.z = sx * slopeAngle;
    cabGroup.add(rampTrim);
  }

  // Removable / Explodable Front Cutaway Cover Shell
  const housingFront = new THREE.Group();
  const coverPlate = new THREE.Mesh(new THREE.BoxGeometry(0.86, 0.88, 0.045), mats.housingDark);
  coverPlate.position.set(0, 0.02, 0.17);
  coverPlate.castShadow = true;
  housingFront.add(coverPlate);

  const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.09, 0.052), mats.hazardStripe);
  stripe.position.set(0, 0.28, 0.172);
  housingFront.add(stripe);

  const slot = new THREE.Mesh(new THREE.BoxGeometry(0.30, 0.32, 0.050), mats.housingCut);
  slot.position.set(0, -0.04, 0.172);
  housingFront.add(slot);
  cabGroup.add(housingFront);

  // 3. Flush-Matched Opposing Tapered Hardened Steel Wedges with 7 Serrated Teeth
  // Wedge local y in [-0.15, +0.15]; outer hypotenuse has EXACT matching slope RAMP_SLOPE = 0.22
  function makeWedge(side) {
    const g = new THREE.Group();
    const wBottom = 0.194;
    const wTop = wBottom - RAMP_SLOPE * 0.30; // = 0.128
    const wShape = new THREE.Shape();
    wShape.moveTo(0, -0.15);
    wShape.lineTo(side * wBottom, -0.15);
    wShape.lineTo(side * wTop, 0.15);
    wShape.lineTo(0, 0.15);
    wShape.closePath();

    const wGeo = new THREE.ExtrudeGeometry(wShape, {
      depth: 0.19,
      bevelEnabled: true,
      bevelSize: 0.004,
      bevelThickness: 0.004,
    });
    wGeo.translate(0, 0, -0.135);
    const body = new THREE.Mesh(wGeo, mats.wedgeJaw);
    body.castShadow = true;
    g.add(body);

    const toothGeo = new THREE.BoxGeometry(0.024, 0.022, 0.19);
    for (let t = 0; t < 7; t++) {
      const ty = -0.12 + t * 0.040;
      const tooth = new THREE.Mesh(toothGeo, mats.accentOrange);
      tooth.position.set(-side * 0.004, ty, -0.04);
      tooth.rotation.z = side * 0.42;
      g.add(tooth);
    }
    return g;
  }

  const wedgeL = makeWedge(-1);
  wedgeL.position.set(-0.072, -0.12, 0);
  cabGroup.add(wedgeL);

  const wedgeR = makeWedge(1);
  wedgeR.position.set(0.072, -0.12, 0);
  cabGroup.add(wedgeR);

  // 4. Actuation Coil Springs + Governor Cross-Bar seated cleanly INSIDE lower housing (above lowerBeam y=-0.46)
  // Unit-height springs (height = 1.0 scaled smoothly between govBar and wedge bottom!)
  const springL = makeHelixSpring(0.034, 1.0, 7, 0.0085, mats.springWire);
  springL.position.set(-0.145, -0.375, -0.04);
  cabGroup.add(springL);

  const springR = makeHelixSpring(0.034, 1.0, 7, 0.0085, mats.springWire);
  springR.position.set(0.145, -0.375, -0.04);
  cabGroup.add(springR);

  const govBar = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.032, 0.14), mats.accentOrange);
  govBar.position.set(0, -0.39, -0.04);
  cabGroup.add(govBar);

  // 5. Steel Hoist Cables + Crosshead Shackle clearly visible above beam
  const cableGroup = new THREE.Group();
  cableGroup.position.set(0, 0.56, -0.03);
  const shackle = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.08, 0.14), mats.railSteel);
  shackle.position.y = 0.04;
  cableGroup.add(shackle);

  const cables = [];
  for (let i = 0; i < 4; i++) {
    const cx = -0.15 + i * 0.10;
    const strandGroup = new THREE.Group();
    strandGroup.position.set(cx, 0.08, 0.02);
    const strand = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 1.45, 12), mats.cableSteel);
    strand.position.y = 0.725;
    strandGroup.add(strand);
    cableGroup.add(strandGroup);
    cables.push(strandGroup);
  }
  cabGroup.add(cableGroup);

  // 6. Clamping & Gravity Force Vectors (placed in cutaway foreground z = +0.14 so 100% unobstructed!)
  const vectorGroup = new THREE.Group();
  const clampArrows = [];
  for (const sy of [-0.10, 0.03, 0.16]) {
    for (const sx of [-1, 1]) {
      const arr = makeForceArrow(mats.vectorClamp, -sx, 0, 0.24);
      arr.position.set(sx * 0.44, sy, 0.14);
      vectorGroup.add(arr);
      clampArrows.push({ mesh: arr, sx, phase: (sy + 0.2) * 2.1 });
    }
  }
  const gravArrow = makeForceArrow(mats.vectorGravity, 0, -1, 0.34);
  gravArrow.position.set(0, 0.88, 0.16);
  vectorGroup.add(gravArrow);
  vectorGroup.visible = false;
  cabGroup.add(vectorGroup);

  // HUD 3D World Anchors
  const anchorCables = new THREE.Object3D();
  anchorCables.position.set(0.15, 0.72, 0.04);
  cabGroup.add(anchorCables);

  const anchorSpring = new THREE.Object3D();
  anchorSpring.position.set(0.15, -0.30, 0.04);
  cabGroup.add(anchorSpring);

  const anchorWedge = new THREE.Object3D();
  anchorWedge.position.set(0.10, 0.02, 0.08);
  cabGroup.add(anchorWedge);

  const anchorVector = new THREE.Object3D();
  anchorVector.position.set(0.28, 0.03, 0.14);
  cabGroup.add(anchorVector);

  const anchorRail = new THREE.Object3D();
  anchorRail.position.set(0.03, 0.22, 0.04);
  railGroup.add(anchorRail);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.34, -0.45, 0.14);
  cabGroup.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.34, -0.45, 0.14);
  cabGroup.add(dimRight);

  return {
    root,
    railGroup,
    cabGroup,
    housingFront,
    wedgeL,
    wedgeR,
    springL,
    springR,
    govBar,
    cables,
    vectorGroup,
    clampArrows,
    gravArrow,
    anchors: {
      cables: anchorCables,
      spring: anchorSpring,
      wedge: anchorWedge,
      vector: anchorVector,
      rail: anchorRail,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
