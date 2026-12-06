// Single source of truth for Airplane Plug Door Exploded Teardown (23.25s loop, 24 fps, 1080x1920 Shorts)
export const DUR = 23.25;
export const FPS = 24;
export const BPM = 124;

export const SECS = [
  { id: 'hook', t: 0.0, dur: 5.95, bpm: 124 },
  { id: 'explode', t: 5.95, dur: 5.75, bpm: 124 },
  { id: 'pressure', t: 11.70, dur: 6.30, bpm: 124 },
  { id: 'ground', t: 18.00, dur: 5.25, bpm: 124 },
];

export const VOICE_LINES = [
  {
    id: 'l1',
    t0: 0.10,
    t1: 5.83,
    text: "What happens if you try to open an airplane door at thirty-five thousand feet? You'd think you'd get sucked out, until you see how it's built.",
    caption: "What happens if you try to open an airplane door at 35,000 feet? You'd think you'd get sucked out, until you see how it's built.",
  },
  {
    id: 'l2',
    t0: 6.08,
    t1: 11.58,
    text: "Here's the secret: it's a giant tapered plug, wider than its own frame, just like a cork stuffed from the inside.",
    caption: "Here's the secret: it's a giant tapered plug, wider than its own frame, just like a cork stuffed from the inside.",
  },
  {
    id: 'l3',
    t0: 11.82,
    t1: 17.64,
    text: 'Up there, over twenty thousand pounds of cabin air pressure slams that plug door shut. Good luck out-muscling ten tons!',
    caption: 'Up there, over 20,000 pounds of cabin air pressure slams that plug door shut. Good luck out-muscling 10 tons!',
  },
  {
    id: 'l4',
    t0: 18.12,
    t1: 23.01,
    text: 'Only on the ground does the pressure drop to zero, and suddenly, one gentle pull swings the door right open.',
    caption: 'Only on the ground does the pressure drop to zero, and suddenly, one gentle pull swings the door right open.',
  },
];

// Hero Shorts callout cards with 2x oversized numeric metrics (60px) for mobile readability
export const CALLOUTS = [
  {
    id: 'c1',
    index: '01',
    metric: '35,000 FT',
    title: 'CRUISE LOCKED',
    spec: '8.2 PSI ΔP',
    t0: 0.10,
    t1: 5.70,
    anchor: 'handle',
    colX: 72,
    colY: 205,
  },
  {
    id: 'c2',
    index: '02',
    metric: '+90 MM WIDER',
    title: 'PLUG-TYPE WEDGE',
    spec: 'DOOR 954 MM > FRAME 864 MM',
    t0: 6.15,
    t1: 11.45,
    anchor: 'flange',
    colX: 72,
    colY: 205,
  },
  {
    id: 'c3',
    index: '03',
    metric: '20,500 LBS',
    title: 'CABIN AIR FORCE',
    spec: '8.2 PSI × 2,500 IN² AREA',
    t0: 11.95,
    t1: 17.75,
    anchor: 'vectorCenter',
    colX: 72,
    colY: 205,
  },
  {
    id: 'c4',
    index: '04',
    metric: '0.0 PSI',
    title: 'GROUND EQUALIZED',
    spec: 'UNLATCHED · OPENS EASY',
    t0: 18.25,
    t1: 23.05,
    anchor: 'handle',
    colX: 72,
    colY: 205,
  },
];

export const DIMENSION_CUES = [
  {
    id: 'd1',
    label: 'FRAME: 864 MM · DOOR: 954 MM (+90 MM)',
    t0: 6.50,
    t1: 11.35,
  },
  {
    id: 'd2',
    label: 'INWARD PULL: 90 MM CLEARANCE',
    t0: 19.60,
    t1: 22.90,
  },
];
