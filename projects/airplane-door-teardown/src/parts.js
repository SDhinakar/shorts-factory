// Parametric 3D engineering parts for a narrow-body commercial plug-type cabin door (meters)
import * as THREE from 'three';

function roundedRectShape(w, h, r) {
  const s = new THREE.Shape();
  const hw = w / 2, hh = h / 2;
  const cr = Math.min(r, hw * 0.45, hh * 0.45);
  s.moveTo(-hw + cr, -hh);
  s.lineTo(hw - cr, -hh);
  s.quadraticCurveTo(hw, -hh, hw, -hh + cr);
  s.lineTo(hw, hh - cr);
  s.quadraticCurveTo(hw, hh, hw - cr, hh);
  s.lineTo(-hw + cr, hh);
  s.quadraticCurveTo(-hw, hh, -hw, hh - cr);
  s.lineTo(-hw, -hh + cr);
  s.quadraticCurveTo(-hw, -hh, -hw + cr, -hh);
  return s;
}

function roundedRectPath(w, h, r) {
  const p = new THREE.Path();
  const hw = w / 2, hh = h / 2;
  const cr = Math.min(r, hw * 0.45, hh * 0.45);
  p.moveTo(-hw + cr, -hh);
  p.lineTo(hw - cr, -hh);
  p.quadraticCurveTo(hw, -hh, hw, -hh + cr);
  p.lineTo(hw, hh - cr);
  p.quadraticCurveTo(hw, hh, hw - cr, hh);
  p.lineTo(-hw + cr, hh);
  p.quadraticCurveTo(-hw, hh, -hw, hh - cr);
  p.lineTo(-hw, -hh + cr);
  p.quadraticCurveTo(-hw, -hh, -hw + cr, -hh);
  return p;
}

export function createMaterials() {
  return {
    skinAlum: new THREE.MeshPhysicalMaterial({
      color: 0xc5cdd6,
      metalness: 0.76,
      roughness: 0.30,
      clearcoat: 0.25,
      clearcoatRoughness: 0.25,
    }),
    frameDark: new THREE.MeshPhysicalMaterial({
      color: 0x4b5563,
      metalness: 0.82,
      roughness: 0.30,
    }),
    machinedSteel: new THREE.MeshPhysicalMaterial({
      color: 0xaab6c4,
      metalness: 0.88,
      roughness: 0.24,
    }),
    rubberSeal: new THREE.MeshPhysicalMaterial({
      color: 0x2c313a,
      metalness: 0.06,
      roughness: 0.82,
      sheen: 0.25,
    }),
    cabinLiner: new THREE.MeshPhysicalMaterial({
      color: 0x626b77,
      metalness: 0.08,
      roughness: 0.62,
      sheen: 0.35,
      clearcoat: 0.1,
    }),
    accentOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      metalness: 0.25,
      roughness: 0.35,
      clearcoat: 0.4,
      emissive: 0x551806,
      emissiveIntensity: 0.45,
    }),
    vectorGlow: new THREE.MeshPhysicalMaterial({
      color: 0xff7b4d,
      metalness: 0.1,
      roughness: 0.25,
      emissive: 0xff5a28,
      emissiveIntensity: 1.45,
      transparent: true,
      opacity: 0.92,
    }),
    windowGlass: new THREE.MeshPhysicalMaterial({
      color: 0x89b4d8,
      metalness: 0.05,
      roughness: 0.08,
      transmission: 0.55,
      transparent: true,
      opacity: 0.72,
      clearcoat: 1.0,
    }),
  };
}

export function buildDoorAssembly(mats) {
  // Parametric proportions (1 unit = 1 meter):
  // Frame cutout = 0.864m x 1.829m; Plug door outer flange = 0.954m x 1.919m (+45mm overlap per side)
  const cutW = 0.864, cutH = 1.829, cutR = 0.18;
  const plugW = 0.954, plugH = 1.919, plugR = 0.21;

  const root = new THREE.Group();

  // 1. Outer fuselage skin surround (+Z side)
  const outerSkin = new THREE.Group();
  const panelShape = roundedRectShape(1.52, 2.38, 0.08);
  panelShape.holes.push(roundedRectPath(cutW, cutH, cutR));
  const skinGeo = new THREE.ExtrudeGeometry(panelShape, {
    depth: 0.022,
    bevelEnabled: true,
    bevelThickness: 0.004,
    bevelSize: 0.004,
    bevelSegments: 2,
    curveSegments: 28,
  });
  skinGeo.translate(0, 0, -0.011);
  outerSkin.add(new THREE.Mesh(skinGeo, mats.skinAlum));

  // Rivet dots around frame perimeter
  const rivetGeo = new THREE.CylinderGeometry(0.006, 0.006, 0.028, 8);
  rivetGeo.rotateX(Math.PI / 2);
  const rivetCount = 36;
  const rivets = new THREE.InstancedMesh(rivetGeo, mats.machinedSteel, rivetCount);
  const dummy = new THREE.Object3D();
  let rIdx = 0;
  for (let i = 0; i < 10; i++) {
    const y = -0.82 + (i / 9) * 1.64;
    for (const x of [-0.52, 0.52]) {
      dummy.position.set(x, y, 0.004);
      dummy.updateMatrix();
      rivets.setMatrixAt(rIdx++, dummy.matrix);
    }
  }
  for (let i = 0; i < 8; i++) {
    const x = -0.35 + (i / 7) * 0.70;
    for (const y of [-1.00, 1.00]) {
      dummy.position.set(x, y, 0.004);
      dummy.updateMatrix();
      rivets.setMatrixAt(rIdx++, dummy.matrix);
    }
  }
  outerSkin.add(rivets);
  root.add(outerSkin);

  // 2. Structural fuselage frame stops (smaller aperture that traps plug door from moving +Z)
  const frameStops = new THREE.Group();
  const stopOuter = roundedRectShape(1.06, 2.02, 0.24);
  stopOuter.holes.push(roundedRectPath(cutW, cutH, cutR));
  const stopGeo = new THREE.ExtrudeGeometry(stopOuter, {
    depth: 0.055,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.005,
    bevelSegments: 2,
    curveSegments: 28,
  });
  stopGeo.translate(0, 0, -0.027);
  frameStops.add(new THREE.Mesh(stopGeo, mats.frameDark));

  // Tapered titanium wedge stop blocks (left & right rails highlighted)
  const stopBlockGeo = new THREE.BoxGeometry(0.036, 0.14, 0.068);
  for (const sy of [-0.55, 0.0, 0.55]) {
    for (const sx of [-0.455, 0.455]) {
      const blk = new THREE.Mesh(stopBlockGeo, mats.machinedSteel);
      blk.position.set(sx, sy, 0.0);
      frameStops.add(blk);
    }
  }
  root.add(frameStops);

  // 3. Perimeter EPDM pressure seal gasket
  const sealGroup = new THREE.Group();
  const sealOuter = roundedRectShape(plugW - 0.015, plugH - 0.015, plugR);
  sealOuter.holes.push(roundedRectPath(cutW + 0.012, cutH + 0.012, cutR));
  const sealGeo = new THREE.ExtrudeGeometry(sealOuter, {
    depth: 0.024,
    bevelEnabled: true,
    bevelThickness: 0.004,
    bevelSize: 0.004,
    bevelSegments: 2,
    curveSegments: 28,
  });
  sealGeo.translate(0, 0, -0.012);
  sealGroup.add(new THREE.Mesh(sealGeo, mats.rubberSeal));
  root.add(sealGroup);

  // 4. Tapered Plug Door Core + Ribs + Window + Hinge Arm + Hero Handle
  const doorPivot = new THREE.Group();
  // Hinge pivot sits on left side so door translates inward (-Z) then swings
  doorPivot.position.set(-0.48, 0, 0);

  const doorGroup = new THREE.Group();
  doorGroup.position.set(0.48, 0, 0);
  doorPivot.add(doorGroup);

  // Inner oversized plug flange (wider than cutout!)
  const plugShape = roundedRectShape(plugW, plugH, plugR);
  plugShape.holes.push(roundedRectPath(0.28, 0.38, 0.11));
  // Offset window slightly above center
  const plugBackGeo = new THREE.ExtrudeGeometry(roundedRectShape(plugW, plugH, plugR), {
    depth: 0.042,
    bevelEnabled: true,
    bevelThickness: 0.008,
    bevelSize: 0.008,
    bevelSegments: 2,
    curveSegments: 28,
  });
  plugBackGeo.translate(0, 0, -0.036);
  doorGroup.add(new THREE.Mesh(plugBackGeo, mats.frameDark));

  // Outer flush plug face (fits inside cutout, slightly stepped so wedge profile reads clearly!)
  const plugFaceShape = roundedRectShape(cutW - 0.012, cutH - 0.012, cutR);
  const plugFaceGeo = new THREE.ExtrudeGeometry(plugFaceShape, {
    depth: 0.046,
    bevelEnabled: true,
    bevelThickness: 0.005,
    bevelSize: 0.005,
    bevelSegments: 2,
    curveSegments: 28,
  });
  plugFaceGeo.translate(0, 0, 0.006);
  doorGroup.add(new THREE.Mesh(plugFaceGeo, mats.skinAlum));

  // Accent orange wedge perimeter trim showing the +45mm overhang
  const trimShape = roundedRectShape(plugW + 0.006, plugH + 0.006, plugR);
  trimShape.holes.push(roundedRectPath(cutW + 0.004, cutH + 0.004, cutR));
  const trimGeo = new THREE.ExtrudeGeometry(trimShape, {
    depth: 0.012,
    bevelEnabled: false,
    curveSegments: 28,
  });
  trimGeo.translate(0, 0, 0.004);
  doorGroup.add(new THREE.Mesh(trimGeo, mats.accentOrange));

  // Horizontal structural ribs inside door core
  const ribGeo = new THREE.BoxGeometry(0.76, 0.034, 0.048);
  for (const ry of [-0.62, -0.26, 0.10, 0.66]) {
    const rib = new THREE.Mesh(ribGeo, mats.machinedSteel);
    rib.position.set(0, ry, -0.012);
    doorGroup.add(rib);
  }

  // Passenger window bezel & acrylic glass
  const winBezelShape = roundedRectShape(0.32, 0.42, 0.12);
  winBezelShape.holes.push(roundedRectPath(0.25, 0.35, 0.09));
  const winBezelGeo = new THREE.ExtrudeGeometry(winBezelShape, { depth: 0.068, curveSegments: 20 });
  winBezelGeo.translate(0, 0.38, -0.012);
  doorGroup.add(new THREE.Mesh(winBezelGeo, mats.frameDark));

  const winPaneGeo = new THREE.ExtrudeGeometry(roundedRectShape(0.25, 0.35, 0.09), { depth: 0.016, curveSegments: 20 });
  winPaneGeo.translate(0, 0.38, 0.022);
  doorGroup.add(new THREE.Mesh(winPaneGeo, mats.windowGlass));

  // Hero Rotating Latch Handle (on cabin-facing + outer-visible side)
  const handleMount = new THREE.Group();
  handleMount.position.set(0.26, -0.06, -0.055);
  const escutcheon = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.072, 0.024, 24), mats.machinedSteel);
  escutcheon.rotation.x = Math.PI / 2;
  handleMount.add(escutcheon);

  const handleArm = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.055, 16), mats.machinedSteel);
  shaft.rotation.x = Math.PI / 2;
  shaft.position.z = -0.028;
  handleArm.add(shaft);

  const lever = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.044, 0.028), mats.accentOrange);
  lever.position.set(-0.09, 0, -0.056);
  handleArm.add(lever);

  const gripTip = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.030, 14), mats.frameDark);
  gripTip.rotation.x = Math.PI / 2;
  gripTip.position.set(-0.19, 0, -0.056);
  handleArm.add(gripTip);

  handleMount.add(handleArm);
  doorGroup.add(handleMount);

  // Outer flush exterior handle pocket (for external visibility on skin side)
  const extHandle = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.045, 0.016), mats.frameDark);
  extHandle.position.set(0.26, -0.06, 0.052);
  doorGroup.add(extHandle);

  root.add(doorPivot);

  // 5. Cabin Interior Trim Liner (-Z side)
  const innerLiner = new THREE.Group();
  const linerShape = roundedRectShape(0.88, 1.84, 0.18);
  linerShape.holes.push(roundedRectPath(0.26, 0.36, 0.09));
  // Note: cut window centered at y = +0.38 by building clean surround or placing liner panel
  const linerGeo = new THREE.ExtrudeGeometry(roundedRectShape(0.88, 1.84, 0.18), {
    depth: 0.020,
    bevelEnabled: true,
    bevelThickness: 0.004,
    bevelSize: 0.004,
    bevelSegments: 2,
    curveSegments: 24,
  });
  linerGeo.translate(0, 0, -0.010);
  innerLiner.add(new THREE.Mesh(linerGeo, mats.cabinLiner));
  root.add(innerLiner);

  // 6. 3D Cabin Air Pressure Force Vectors (3x5 grid pushing -Z -> +Z onto door face)
  const vectorGroup = new THREE.Group();
  const arrows = [];
  const arrowShaftGeo = new THREE.CylinderGeometry(0.012, 0.012, 0.24, 10);
  arrowShaftGeo.rotateX(Math.PI / 2);
  const arrowHeadGeo = new THREE.ConeGeometry(0.032, 0.075, 12);
  arrowHeadGeo.rotateX(Math.PI / 2);

  for (let row = 0; row < 5; row++) {
    for (let col = 0; col < 3; col++) {
      const a = new THREE.Group();
      const x = -0.25 + col * 0.25;
      const y = -0.64 + row * 0.32;
      const sh = new THREE.Mesh(arrowShaftGeo, mats.vectorGlow);
      sh.position.z = -0.14;
      const hd = new THREE.Mesh(arrowHeadGeo, mats.vectorGlow);
      hd.position.z = 0.01;
      a.add(sh, hd);
      a.position.set(x, y, -0.08);
      vectorGroup.add(a);
      arrows.push({ mesh: a, baseX: x, baseY: y, phase: (row * 3 + col) * 0.18 });
    }
  }
  root.add(vectorGroup);

  // Anchor markers for 3D-to-2D callout projection
  const anchors = {
    handle: new THREE.Object3D(),
    flange: new THREE.Object3D(),
    vectorCenter: new THREE.Object3D(),
    frameLeft: new THREE.Object3D(),
    frameRight: new THREE.Object3D(),
    plugLeft: new THREE.Object3D(),
    plugRight: new THREE.Object3D(),
  };
  anchors.handle.position.set(0.18, -0.06, -0.08);
  doorGroup.add(anchors.handle);

  anchors.flange.position.set(0.46, 0.56, 0.01);
  doorGroup.add(anchors.flange);

  anchors.vectorCenter.position.set(0.0, 0.15, 0.02);
  vectorGroup.add(anchors.vectorCenter);

  anchors.frameLeft.position.set(-cutW / 2, -0.96, 0.02);
  anchors.frameRight.position.set(cutW / 2, -0.96, 0.02);
  frameStops.add(anchors.frameLeft, anchors.frameRight);

  anchors.plugLeft.position.set(-plugW / 2, -1.04, -0.02);
  anchors.plugRight.position.set(plugW / 2, -1.04, -0.02);
  doorGroup.add(anchors.plugLeft, anchors.plugRight);

  return {
    root,
    outerSkin,
    frameStops,
    sealGroup,
    doorPivot,
    doorGroup,
    handleArm,
    innerLiner,
    vectorGroup,
    arrows,
    anchors,
  };
}
