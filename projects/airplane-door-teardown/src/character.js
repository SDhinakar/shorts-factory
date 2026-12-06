// Funky stylized 3D aerospace presenter mascot (lip-synced 3D mouth + 2-segment ball-joint limbs)
import * as THREE from 'three';
import { clamp, lerp } from '/core/lib.js';

export function buildFunkyCharacter() {
  const root = new THREE.Group();

  const mats = {
    suit: new THREE.MeshPhysicalMaterial({
      color: 0x2ec4b6, // Funky electric teal jumpsuit
      roughness: 0.78,
      metalness: 0.04,
      sheen: 0.85,
      sheenRoughness: 0.35,
      sheenColor: new THREE.Color(0x9bf6ee),
    }),
    suitDark: new THREE.MeshPhysicalMaterial({
      color: 0x1b7a72,
      roughness: 0.75,
      metalness: 0.06,
    }),
    skin: new THREE.MeshPhysicalMaterial({
      color: 0xf7d1b0,
      roughness: 0.65,
      metalness: 0.02,
      sheen: 0.4,
    }),
    glove: new THREE.MeshPhysicalMaterial({
      color: 0xf1efe9,
      roughness: 0.55,
      metalness: 0.05,
    }),
    boot: new THREE.MeshPhysicalMaterial({
      color: 0x252b34,
      roughness: 0.5,
      metalness: 0.25,
    }),
    accentOrange: new THREE.MeshPhysicalMaterial({
      color: 0xff6b3d,
      roughness: 0.32,
      metalness: 0.2,
      clearcoat: 0.4,
    }),
    goldPhone: new THREE.MeshPhysicalMaterial({
      color: 0xf6be45,
      roughness: 0.28,
      metalness: 0.35,
      clearcoat: 0.5,
    }),
    ink: new THREE.MeshBasicMaterial({ color: 0x14171d }),
    mouthInner: new THREE.MeshBasicMaterial({ color: 0x230b11 }),
    tongue: new THREE.MeshBasicMaterial({ color: 0xff7c88 }),
    eyeGloss: new THREE.MeshPhysicalMaterial({
      color: 0x0d1016,
      roughness: 0.05,
      metalness: 0.1,
      clearcoat: 1.0,
    }),
    eyeWhite: new THREE.MeshBasicMaterial({ color: 0xffffff }),
    goggleLens: new THREE.MeshPhysicalMaterial({
      color: 0xff8a5c,
      roughness: 0.1,
      metalness: 0.1,
      transmission: 0.45,
      transparent: true,
      opacity: 0.78,
      clearcoat: 1.0,
    }),
    blush: new THREE.MeshBasicMaterial({
      color: 0xff8f85,
      transparent: true,
      opacity: 0.52,
    }),
  };

  // Origin at feet y = 0
  const squashPivot = new THREE.Group();
  root.add(squashPivot);

  // Torso (chunky rounded capsule-pear)
  const torso = new THREE.Group();
  torso.position.y = 0.44;
  squashPivot.add(torso);

  const bellyGeo = new THREE.SphereGeometry(0.195, 24, 20);
  bellyGeo.scale(1.0, 1.16, 0.90);
  const belly = new THREE.Mesh(bellyGeo, mats.suit);
  belly.castShadow = true;
  torso.add(belly);

  // Belt + orange buckle
  const belt = new THREE.Mesh(new THREE.CylinderGeometry(0.192, 0.200, 0.055, 24), mats.suitDark);
  belt.position.y = -0.07;
  torso.add(belt);
  const buckle = new THREE.Mesh(new THREE.BoxGeometry(0.088, 0.068, 0.04), mats.accentOrange);
  buckle.position.set(0, -0.07, 0.18);
  torso.add(buckle);

  // Small backpack oxygen pack detail on back (-Z)
  const pack = new THREE.Mesh(new THREE.BoxGeometry(0.21, 0.23, 0.10), mats.suitDark);
  pack.position.set(0, 0.03, -0.165);
  torso.add(pack);
  const packCap = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.038, 0.04, 14), mats.accentOrange);
  packCap.position.set(0, 0.155, -0.165);
  torso.add(packCap);

  // Head group (expressive presenter head)
  const head = new THREE.Group();
  head.position.set(0, 0.34, 0.01);
  torso.add(head);

  const headMesh = new THREE.Mesh(new THREE.SphereGeometry(0.215, 28, 24), mats.skin);
  headMesh.scale.set(1.06, 0.96, 1.0);
  headMesh.castShadow = true;
  head.add(headMesh);

  // Chunky retro headphones + headband
  const band = new THREE.Mesh(new THREE.TorusGeometry(0.23, 0.022, 12, 28, Math.PI), mats.boot);
  band.position.y = 0.02;
  head.add(band);
  for (const sx of [-1, 1]) {
    const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.048, 20), mats.goldPhone);
    cup.rotation.z = Math.PI / 2;
    cup.position.set(sx * 0.225, 0.0, 0.0);
    head.add(cup);
    const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.062, 0.025, 18), mats.boot);
    pad.rotation.z = Math.PI / 2;
    pad.position.set(sx * 0.20, 0.0, 0.0);
    head.add(pad);
  }

  // Funky aviator goggles perched on forehead
  const goggles = new THREE.Group();
  goggles.position.set(0, 0.145, 0.135);
  goggles.rotation.x = -0.48;
  for (const sx of [-1, 1]) {
    const rim = new THREE.Mesh(new THREE.TorusGeometry(0.056, 0.014, 12, 22), mats.boot);
    rim.position.x = sx * 0.066;
    goggles.add(rim);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(0.048, 20), mats.goggleLens);
    lens.position.set(sx * 0.066, 0, 0.004);
    goggles.add(lens);
  }
  const bridge = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.018, 0.02), mats.accentOrange);
  goggles.add(bridge);
  head.add(goggles);

  // Face: glossy eyes with white glints, blush, articulated brows
  const eyeGroups = [];
  const browMeshes = [];
  for (const sx of [-1, 1]) {
    const eg = new THREE.Group();
    eg.position.set(sx * 0.072, 0.002, 0.198);
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.034, 16, 16), mats.eyeGloss);
    orb.scale.set(0.9, 1.15, 0.55);
    eg.add(orb);

    const g1 = new THREE.Mesh(new THREE.SphereGeometry(0.011, 10, 10), mats.eyeWhite);
    g1.position.set(-0.010, 0.012, 0.016);
    eg.add(g1);

    const g2 = new THREE.Mesh(new THREE.SphereGeometry(0.0055, 8, 8), mats.eyeWhite);
    g2.position.set(0.010, -0.010, 0.016);
    eg.add(g2);

    head.add(eg);
    eyeGroups.push(eg);

    const brow = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.015, 0.014), mats.ink);
    brow.position.set(sx * 0.072, 0.054, 0.202);
    head.add(brow);
    browMeshes.push(brow);

    const blush = new THREE.Mesh(new THREE.CircleGeometry(0.025, 14), mats.blush);
    blush.position.set(sx * 0.115, -0.040, 0.192);
    blush.rotation.y = sx * 0.35;
    head.add(blush);
  }

  // Real 3D lip-synced mouth rig (closed curve + open oral cavity with teeth & tongue)
  const mouthGroup = new THREE.Group();
  mouthGroup.position.set(0, -0.072, 0.196);

  const mouthSmile = new THREE.Mesh(
    new THREE.TorusGeometry(0.034, 0.0085, 10, 18, Math.PI),
    mats.ink
  );
  mouthSmile.position.z = 0.008;
  mouthSmile.rotation.z = Math.PI;
  mouthGroup.add(mouthSmile);

  const mouthCavity = new THREE.Group();
  mouthCavity.visible = false;

  const lipBorder = new THREE.Mesh(new THREE.CircleGeometry(0.048, 22), mats.ink);
  lipBorder.scale.set(1.05, 0.92, 1.0);
  lipBorder.position.z = 0.002;
  mouthCavity.add(lipBorder);

  const innerWall = new THREE.Mesh(new THREE.CircleGeometry(0.040, 22), mats.mouthInner);
  innerWall.scale.set(1.0, 0.88, 1.0);
  innerWall.position.z = 0.006;
  mouthCavity.add(innerWall);

  const teeth = new THREE.Mesh(new THREE.BoxGeometry(0.052, 0.015, 0.006), mats.eyeWhite);
  teeth.position.set(0, 0.020, 0.009);
  mouthCavity.add(teeth);

  const tongue = new THREE.Mesh(new THREE.CircleGeometry(0.022, 16), mats.tongue);
  tongue.scale.set(1.15, 0.68, 1.0);
  tongue.position.set(0, -0.018, 0.009);
  mouthCavity.add(tongue);

  mouthGroup.add(mouthCavity);
  head.add(mouthGroup);

  // 2-Segment Capsule + Ball-Jointed Arms (zero flat-cylinder steps at any bend angle)
  // Sign convention (local +Z face forward, +X left side, -X right side):
  //   armL (side = -1, x = -0.22): outward is rotation.z < 0; forward is rotation.x < 0
  //   armR (side = +1, x = +0.22): outward is rotation.z > 0; forward is rotation.x < 0
  function makeArm(side) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.215, 0.112, 0.0);

    const shoulderBall = new THREE.Mesh(new THREE.SphereGeometry(0.050, 16, 14), mats.suit);
    shoulderBall.castShadow = true;
    shoulder.add(shoulderBall);

    const upperSleeve = new THREE.Mesh(new THREE.CapsuleGeometry(0.043, 0.075, 8, 14), mats.suit);
    upperSleeve.position.y = -0.065;
    upperSleeve.castShadow = true;
    shoulder.add(upperSleeve);

    // Articulated elbow joint at y = -0.13
    const elbow = new THREE.Group();
    elbow.position.y = -0.13;

    const elbowBall = new THREE.Mesh(new THREE.SphereGeometry(0.044, 14, 12), mats.suit);
    elbow.add(elbowBall);

    const forearm = new THREE.Mesh(new THREE.CapsuleGeometry(0.039, 0.065, 8, 14), mats.suit);
    forearm.position.y = -0.052;
    forearm.castShadow = true;
    elbow.add(forearm);

    const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.044, 0.026, 14), mats.accentOrange);
    cuff.position.y = -0.098;
    elbow.add(cuff);

    const handGroup = new THREE.Group();
    handGroup.position.y = -0.132;
    const palm = new THREE.Mesh(new THREE.SphereGeometry(0.048, 16, 14), mats.glove);
    palm.scale.set(0.95, 1.05, 0.85);
    palm.castShadow = true;
    handGroup.add(palm);

    // Subtle thumb so hands read as purposeful explainer gestures
    const thumb = new THREE.Mesh(new THREE.CapsuleGeometry(0.014, 0.022, 6, 8), mats.glove);
    thumb.position.set(-side * 0.038, 0.012, 0.020);
    thumb.rotation.z = side * 0.65;
    handGroup.add(thumb);

    // Optional pointing finger tip shown only during pointer poses
    const pointerFinger = new THREE.Mesh(new THREE.CapsuleGeometry(0.013, 0.042, 6, 8), mats.glove);
    pointerFinger.position.set(0, -0.052, 0.008);
    pointerFinger.visible = false;
    handGroup.add(pointerFinger);

    elbow.add(handGroup);
    shoulder.add(elbow);
    return { shoulder, elbow, pointerFinger };
  }
  const armL = makeArm(-1);
  const armR = makeArm(1);
  torso.add(armL.shoulder, armR.shoulder);

  // Articulated legs + chunky boots (planted cleanly on floor)
  function makeLeg(side) {
    const hip = new THREE.Group();
    hip.position.set(side * 0.098, 0.24, 0);
    const hipBall = new THREE.Mesh(new THREE.SphereGeometry(0.050, 12, 10), mats.suitDark);
    hip.add(hipBall);

    const legMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.042, 0.175, 14), mats.suitDark);
    legMesh.position.y = -0.088;
    hip.add(legMesh);

    const boot = new THREE.Mesh(new THREE.BoxGeometry(0.098, 0.075, 0.148), mats.boot);
    boot.position.set(0, -0.188, 0.025);
    boot.castShadow = true;
    hip.add(boot);

    const sole = new THREE.Mesh(new THREE.BoxGeometry(0.104, 0.022, 0.155), mats.accentOrange);
    sole.position.set(0, -0.226, 0.025);
    hip.add(sole);
    return hip;
  }
  const legL = makeLeg(-1);
  const legR = makeLeg(1);
  squashPivot.add(legL, legR);

  // Ground contact shadow blob
  const shadowGeo = new THREE.CircleGeometry(0.30, 24);
  shadowGeo.rotateX(-Math.PI / 2);
  const contactShadow = new THREE.Mesh(
    shadowGeo,
    new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.42, depthWrite: false })
  );
  contactShadow.position.y = 0.005;
  root.add(contactShadow);

  function setPose(
    t,
    {
      leanX = 0,
      leanZ = 0,
      armPose = 'present',
      expr = 'happy',
      headYaw = 0,
      headPitch = 0,
      lip = { open: 0, wide: 0.5 },
    } = {}
  ) {
    const speechAmp = clamp(lip?.open ?? 0, 0, 1);
    const vowelWide = clamp(lip?.wide ?? 0.5, 0, 1);

    // Subtle grounded breathing + vocal emphasis chest lift (zero jumping/dancing)
    const breathe = Math.sin(t * 2.4) * 0.012 + speechAmp * 0.012;
    squashPivot.scale.set(1 - breathe * 0.3, 1 + breathe, 1 - breathe * 0.3);
    squashPivot.position.y = 0;

    torso.rotation.x = leanX;
    torso.rotation.z = leanZ;

    // Periodic 0.14s natural blink every 3.4s
    const blinkCycle = t % 3.4;
    const blinkScale = blinkCycle > 3.26 ? 0.12 : 1.0;
    for (const eg of eyeGroups) eg.scale.y = blinkScale;

    // Facial expressions + Brow accents synced to stressed speech peaks
    const browAccent = speechAmp > 0.55 ? (speechAmp - 0.55) * 0.015 : 0;
    if (expr === 'strain') {
      browMeshes[0].rotation.z = -0.32;
      browMeshes[1].rotation.z = 0.32;
      browMeshes[0].position.y = 0.036;
      browMeshes[1].position.y = 0.036;
    } else if (expr === 'shocked' || expr === 'amazed') {
      browMeshes[0].rotation.z = 0.24;
      browMeshes[1].rotation.z = -0.24;
      browMeshes[0].position.y = 0.064 + browAccent;
      browMeshes[1].position.y = 0.064 + browAccent;
    } else if (expr === 'skeptic') {
      // Asymmetrical raised left brow for conversational punchline
      browMeshes[0].rotation.z = -0.10;
      browMeshes[1].rotation.z = -0.22;
      browMeshes[0].position.y = 0.044;
      browMeshes[1].position.y = 0.066 + browAccent;
    } else {
      browMeshes[0].rotation.z = 0.12;
      browMeshes[1].rotation.z = -0.12;
      browMeshes[0].position.y = 0.056 + browAccent;
      browMeshes[1].position.y = 0.056 + browAccent;
    }

    // Real audio-driven 3D Lip Sync when speaking; clean resting expression in pauses
    if (speechAmp >= 0.05) {
      mouthSmile.visible = false;
      mouthCavity.visible = true;
      const wScale = lerp(0.56, 1.32, vowelWide) * (0.76 + 0.30 * speechAmp);
      const hScale = lerp(0.28, 1.24, speechAmp);
      mouthCavity.scale.set(wScale, hScale, 1.0);
      teeth.visible = speechAmp > 0.18;
      tongue.visible = speechAmp > 0.30;
    } else {
      mouthCavity.visible = false;
      mouthSmile.visible = true;
      if (expr === 'strain') {
        mouthSmile.rotation.z = 0; // tense downturn
        mouthSmile.scale.set(1.10, 0.55, 1);
      } else if (expr === 'skeptic') {
        mouthSmile.rotation.z = Math.PI + 0.18;
        mouthSmile.scale.set(0.95, 0.55, 1);
      } else {
        mouthSmile.rotation.z = Math.PI;
        mouthSmile.scale.set(1.10, 0.95, 1);
      }
    }

    // Conversational head micro-nod driven by speech cadence
    const vocalNod = speechAmp > 0.5 ? Math.sin(t * 14.0) * 0.035 * speechAmp : 0;
    head.rotation.set(headPitch + vocalNod, headYaw, Math.sin(t * 1.9) * 0.03);
    head.position.y = 0.34 - speechAmp * 0.006;

    // Reset finger pointers by default
    armL.pointerFinger.visible = false;
    armR.pointerFinger.visible = false;

    // Expressive explainer arm & planted stance poses
    // NOTE on Z signs: armL outward < 0 (-Z angle), armR outward > 0 (+Z angle).
    const gest = speechAmp * 0.12 * Math.sin(t * 6.5);

    if (armPose === 'tug') {
      const pullPulse = Math.sin(t * 20.0) * 0.05;
      armL.shoulder.rotation.set(-1.18 + pullPulse, 0, -0.18);
      armL.elbow.rotation.set(-0.45, 0, 0);
      armR.shoulder.rotation.set(-1.18 - pullPulse, 0, 0.18);
      armR.elbow.rotation.set(-0.45, 0, 0);
      legL.rotation.set(-0.22, 0, -0.06);
      legR.rotation.set(0.22, 0, 0.06);
    } else if (armPose === 'shrug') {
      // Classic "Spoiler - it won't budge!" open palms shrug
      armL.shoulder.rotation.set(-0.55 - gest * 0.4, 0, -0.45);
      armL.elbow.rotation.set(-1.10, 0, -0.35);
      armR.shoulder.rotation.set(-0.55 + gest * 0.4, 0, 0.45);
      armR.elbow.rotation.set(-1.10, 0, 0.35);
      legL.rotation.set(0, 0, -0.05);
      legR.rotation.set(0, 0, 0.05);
    } else if (armPose === 'explainPointR') {
      // Left arm (armR, +X side) points up-right at wedge overhang; right arm (armL) gestures toward camera
      armR.shoulder.rotation.set(-1.35 + gest * 0.3, 0, 0.68);
      armR.elbow.rotation.set(-0.22, 0, 0);
      armR.pointerFinger.visible = true;

      armL.shoulder.rotation.set(-0.48 - gest * 0.8, 0, -0.32);
      armL.elbow.rotation.set(-0.95, 0, -0.15);
      legL.rotation.set(0, 0, -0.05);
      legR.rotation.set(0, 0, 0.05);
    } else if (armPose === 'corkGesture') {
      // Both forearms held clearly forward framing the "cork" gap without intersecting chest
      armL.shoulder.rotation.set(-0.62 + gest * 0.6, 0, -0.28);
      armL.elbow.rotation.set(-0.98, 0, 0.18);
      armR.shoulder.rotation.set(-0.62 - gest * 0.6, 0, 0.28);
      armR.elbow.rotation.set(-0.98, 0, -0.18);
      legL.rotation.set(0, 0, -0.05);
      legR.rotation.set(0, 0, 0.05);
    } else if (armPose === 'pointBack') {
      // Points clearly back toward surging pressure arrows (armR reaches +X/+Z toward door frame)
      armR.shoulder.rotation.set(-0.75 + gest * 0.4, -0.25, 0.92);
      armR.elbow.rotation.set(-0.25, 0, 0);
      armR.pointerFinger.visible = true;

      armL.shoulder.rotation.set(-0.42 - gest * 0.6, 0, -0.32);
      armL.elbow.rotation.set(-0.85, 0, 0);
      legL.rotation.set(0.08, 0, -0.06);
      legR.rotation.set(-0.08, 0, 0.06);
    } else if (armPose === 'skeptic') {
      // One forearm resting on belt/hip, other open palm explaining "10 tons!"
      armL.shoulder.rotation.set(-0.25, 0, -0.45);
      armL.elbow.rotation.set(-0.85, 0, 0.30);
      armR.shoulder.rotation.set(-0.72 + gest, 0, 0.42);
      armR.elbow.rotation.set(-0.92, 0, 0.15);
      legL.rotation.set(0, 0, -0.05);
      legR.rotation.set(0, 0, 0.05);
    } else if (armPose === 'pullHandle') {
      // Reaches calmly with right hand (-X side armL toward doorway handle)
      armL.shoulder.rotation.set(-1.12, 0.12, -0.26);
      armL.elbow.rotation.set(-0.32, 0, 0);
      armR.shoulder.rotation.set(0.08, 0, 0.28);
      armR.elbow.rotation.set(-0.35, 0, 0);
      legL.rotation.set(-0.10, 0, -0.05);
      legR.rotation.set(0.10, 0, 0.05);
    } else {
      // Calm, confident presenter finish gesturing open toward swung-open doorway
      armL.shoulder.rotation.set(-0.52 + gest * 0.5, 0, -0.52);
      armL.elbow.rotation.set(-0.65, 0, -0.15);
      armR.shoulder.rotation.set(-0.20, 0, 0.30);
      armR.elbow.rotation.set(-0.55, 0, 0);
      legL.rotation.set(0, 0, -0.05);
      legR.rotation.set(0, 0, 0.05);
    }
  }

  return { root, setPose };
}
