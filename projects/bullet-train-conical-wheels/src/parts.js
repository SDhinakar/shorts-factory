// Parametric 3D Bullet Train Conical Wheelset & Dual Steel Rails Cutaway (meters)
import * as THREE from 'three';

function makeArrow(mat, dirX, dirZ, len = 0.28) {
  const g = new THREE.Group();
  const cyl = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, len, 12), mat);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.038, 0.088, 14), mat);
  cyl.position.y = len * 0.5;
  cone.position.y = len + 0.044;
  g.add(cyl, cone);
  const v = new THREE.Vector3(dirX, 0, dirZ).normalize();
  g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v);
  return g;
}

export function createMaterials() {
  return {
    railSteel: new THREE.MeshPhysicalMaterial({
      color: 0xaab5c2,
      metalness: 0.88,
      roughness: 0.24,
      clearcoat: 0.18,
    }),
    railWeb: new THREE.MeshPhysicalMaterial({
      color: 0x4b5563,
      metalness: 0.78,
      roughness: 0.36,
    }),
    sleeperConcrete: new THREE.MeshPhysicalMaterial({
      color: 0x2c323b,
      metalness: 0.06,
      roughness: 0.84,
    }),
    wheelSteel: new THREE.MeshPhysicalMaterial({
      color: 0x8d9aa8,
      metalness: 0.84,
      roughness: 0.28,
      side: THREE.DoubleSide,
    }),
    wheelCutFace: new THREE.MeshPhysicalMaterial({
      color: 0xc5d0dc,
      metalness: 0.72,
      roughness: 0.32,
      side: THREE.DoubleSide,
    }),
    axleSteel: new THREE.MeshPhysicalMaterial({
      color: 0x5c6776,
      metalness: 0.82,
      roughness: 0.30,
    }),
    accentOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.25,
      roughness: 0.32,
      emissive: 0x551805,
      emissiveIntensity: 0.55,
    }),
    vectorOuter: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.22,
      emissive: 0xff5522,
      emissiveIntensity: 1.50,
      transparent: true,
      opacity: 0.96,
    }),
    vectorInner: new THREE.MeshPhysicalMaterial({
      color: 0x38bdf8,
      metalness: 0.1,
      roughness: 0.22,
      emissive: 0x0ea5e9,
      emissiveIntensity: 1.40,
      transparent: true,
      opacity: 0.94,
    }),
  };
}

export function buildTrainAssembly(mats) {
  const root = new THREE.Group();

  // 1. Dual Parallel Steel Rails at x = +/- 0.52m, Rail Top at y = -0.08m
  const trackGroup = new THREE.Group();
  for (const sx of [-1, 1]) {
    const rx = sx * 0.52;
    // Steel rail head (contact surface at y = -0.08m)
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.068, 0.045, 4.4), mats.railSteel);
    head.position.set(rx, -0.1025, 0);
    head.receiveShadow = true;
    trackGroup.add(head);

    const web = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.075, 4.4), mats.railWeb);
    web.position.set(rx, -0.16, 0);
    trackGroup.add(web);

    const foot = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.025, 4.4), mats.railWeb);
    foot.position.set(rx, -0.21, 0);
    trackGroup.add(foot);
  }

  // Animated sliding concrete sleepers along Z for visual 200 MPH rail motion
  const sleepers = [];
  const sleeperGeo = new THREE.BoxGeometry(1.56, 0.065, 0.14);
  const clipGeo = new THREE.BoxGeometry(0.14, 0.035, 0.11);
  for (let i = -5; i <= 5; i++) {
    const sg = new THREE.Group();
    sg.position.set(0, -0.255, i * 0.40);
    sg.add(new THREE.Mesh(sleeperGeo, mats.sleeperConcrete));
    for (const sx of [-1, 1]) {
      const pad = new THREE.Mesh(clipGeo, mats.railWeb);
      pad.position.set(sx * 0.52, 0.04, 0);
      sg.add(pad);
    }
    trackGroup.add(sg);
    sleepers.push(sg);
  }
  root.add(trackGroup);

  // 2. Solid Rigid Forged Steel Wheelset (x_center = 0, y_axle = +0.165 so mid-cone r=0.245 sits flush on y=-0.08 rail)
  const wheelsetPivot = new THREE.Group();
  wheelsetPivot.position.set(0, 0.165, 0);
  root.add(wheelsetPivot);

  // Solid center forged shaft linking both wheels rigidly
  const axleGeo = new THREE.CylinderGeometry(0.055, 0.055, 1.34, 24);
  axleGeo.rotateZ(Math.PI / 2);
  const axleShaft = new THREE.Mesh(axleGeo, mats.axleSteel);
  axleShaft.castShadow = true;
  wheelsetPivot.add(axleShaft);

  // Wheel cross-section profile (revolution around local Y; local -Y = inner side toward x=0, +Y = outer rim)
  // Exaggerated clear taper for mobile readability: inner r_cone = 0.292 -> outer r_cone = 0.204
  const wheelProfile = [
    [0.055, -0.125],
    [0.352, -0.125], // inner flange back
    [0.352, -0.092], // flange crest
    [0.292, -0.082], // flange throat -> inner wide tread
    [0.204, 0.095],  // outer narrower tread
    [0.055, 0.095],  // outer hub face
  ];
  const wheelVecs = wheelProfile.map(([r, y]) => new THREE.Vector2(r, y));

  function makeWheel(side) {
    const wg = new THREE.Group();
    wg.position.set(side * 0.52, 0, 0);
    // Rotate so local -Y points INWARD toward x=0: for +1 right wheel rot.z=-pi/2; for -1 left wheel rot.z=+pi/2
    wg.rotation.z = side * (-Math.PI / 2);

    // 2a. Rolling Full 360° Wheel Mesh (with visible hub bolt ring so spinning reads fast at 200 MPH!)
    const solidGroup = new THREE.Group();
    const solidMesh = new THREE.Mesh(
      new THREE.LatheGeometry(wheelVecs, 48, 0, Math.PI * 2),
      mats.wheelSteel
    );
    solidMesh.castShadow = true;
    solidGroup.add(solidMesh);

    // Orange flange ring trim + 6 rotating hub marker lugs
    const flangeTrim = new THREE.Mesh(new THREE.TorusGeometry(0.340, 0.008, 10, 48), mats.accentOrange);
    flangeTrim.rotation.x = Math.PI / 2;
    flangeTrim.position.y = -0.107;
    solidGroup.add(flangeTrim);

    const lugGeo = new THREE.CylinderGeometry(0.018, 0.018, 0.025, 10);
    for (let k = 0; k < 6; k++) {
      const a = (k / 6) * Math.PI * 2;
      const lug = new THREE.Mesh(lugGeo, mats.accentOrange);
      lug.position.set(Math.cos(a) * 0.13, 0.095, Math.sin(a) * 0.13);
      solidGroup.add(lug);
    }
    wg.add(solidGroup);

    // 2b. Exposed Front Half Cutaway Mesh (reveals flat radial wedge cross-section & highlighted taper slope!)
    const cutGroup = new THREE.Group();
    // Back half curved surface (-Z side when world facing +Z: phiStart = +pi*0.5, length = pi in wheel local?)
    // Wait: wheel rotated around Z only preserves Z axis cleanly! cos(phi)=Z, so back half (-Z) is phi in [pi/2, 3pi/2]!
    const cutMesh = new THREE.Mesh(
      new THREE.LatheGeometry(wheelVecs, 44, Math.PI * 0.5, Math.PI),
      mats.wheelSteel
    );
    cutMesh.castShadow = true;
    cutGroup.add(cutMesh);

    // Mirror-paired solid planar cross-section caps at z = 0 (+X_local and -X_local -> top and bottom in world)
    const capShape = new THREE.Shape();
    capShape.moveTo(wheelProfile[0][0], wheelProfile[0][1]);
    for (let i = 1; i < wheelProfile.length; i++) capShape.lineTo(wheelProfile[i][0], wheelProfile[i][1]);
    capShape.closePath();

    const capTop = new THREE.Mesh(new THREE.ShapeGeometry(capShape), mats.wheelCutFace);
    capTop.position.z = 0.002;
    const capBot = new THREE.Mesh(new THREE.ShapeGeometry(capShape), mats.wheelCutFace);
    capBot.scale.x = -1;
    capBot.position.z = 0.002;
    cutGroup.add(capTop, capBot);

    // Vivid orange cone-slope highlight bar right along the tapered contact edge (-0.082 -> +0.095)
    const treadLen = Math.hypot(0.292 - 0.204, 0.095 - (-0.082));
    const treadAng = Math.atan2(0.292 - 0.204, 0.095 - (-0.082));
    for (const sx of [-1, 1]) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(0.013, treadLen, 0.016), mats.accentOrange);
      strip.position.set(sx * 0.248, 0.006, 0.004);
      strip.rotation.z = sx * treadAng;
      cutGroup.add(strip);
    }
    cutGroup.visible = false;
    wg.add(cutGroup);

    return { wg, solidGroup, cutGroup };
  }

  const wheelL = makeWheel(-1);
  const wheelR = makeWheel(1);
  wheelsetPivot.add(wheelL.wg, wheelR.wg);

  // 3. Dynamic Rolling Circumference Glow Rings & Speed Differential Vectors (Beat 4!)
  const ringL = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.010, 12, 40), mats.vectorInner);
  ringL.rotation.y = Math.PI / 2;
  ringL.position.set(-0.52, 0.165, 0);
  ringL.visible = false;
  root.add(ringL);

  const ringR = new THREE.Mesh(new THREE.TorusGeometry(0.245, 0.010, 12, 40), mats.vectorOuter);
  ringR.rotation.y = Math.PI / 2;
  ringR.position.set(0.52, 0.165, 0);
  ringR.visible = false;
  root.add(ringR);

  // Forward velocity arrows (-Z along rail travel direction!) clearly visible from high 3/4 oblique camera
  const vectorGroup = new THREE.Group();
  const arrowOuter = makeArrow(mats.vectorOuter, 0, -1, 0.42); // long fast outer vector along -Z track!
  arrowOuter.position.set(0.52, 0.56, 0.14);
  const arrowInner = makeArrow(mats.vectorInner, 0, -1, 0.20); // shorter slower inner vector along -Z track!
  arrowInner.position.set(-0.52, 0.56, 0.14);
  const arrowSteer = makeArrow(mats.vectorOuter, -1, 0, 0.28); // horizontal centering yaw back left (-X)
  arrowSteer.position.set(0.16, 0.42, 0.08);
  vectorGroup.add(arrowOuter, arrowInner, arrowSteer);
  vectorGroup.visible = false;
  root.add(vectorGroup);

  // 4. HUD Anchors
  const anchorHubR = new THREE.Object3D();
  anchorHubR.position.set(0.54, 0.02, 0.16);
  wheelsetPivot.add(anchorHubR);

  const anchorFlangeR = new THREE.Object3D();
  anchorFlangeR.position.set(0.415, -0.18, 0.12);
  wheelsetPivot.add(anchorFlangeR);

  const anchorTreadR = new THREE.Object3D();
  anchorTreadR.position.set(0.52, -0.22, 0.04);
  wheelsetPivot.add(anchorTreadR);

  const anchorPatchR = new THREE.Object3D();
  anchorPatchR.position.set(0.52, -0.07, 0.05);
  root.add(anchorPatchR);

  const anchorAxle = new THREE.Object3D();
  anchorAxle.position.set(0.0, 0.0, 0.04);
  wheelsetPivot.add(anchorAxle);

  const dimLeft = new THREE.Object3D();
  dimLeft.position.set(-0.52, 0.34, 0.04);
  root.add(dimLeft);

  const dimRight = new THREE.Object3D();
  dimRight.position.set(0.52, 0.34, 0.04);
  root.add(dimRight);

  return {
    root,
    sleepers,
    wheelsetPivot,
    wheelL,
    wheelR,
    ringL,
    ringR,
    vectorGroup,
    arrowOuter,
    arrowInner,
    arrowSteer,
    anchors: {
      hubR: anchorHubR,
      flangeR: anchorFlangeR,
      treadR: anchorTreadR,
      patchR: anchorPatchR,
      axleCenter: anchorAxle,
      plugLeft: dimLeft,
      plugRight: dimRight,
    },
  };
}
