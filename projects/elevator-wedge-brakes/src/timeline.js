// Auto-generated from voices/dur.json (27.75s, 24 fps, 1080x1920)
export const DUR = 27.75;
export const FPS = 24;
export const BPM = 124;

export const SECS = [
  {
    "id": "catastrophe",
    "t": 0.0,
    "beat": "l1",
    "dur": 3.629
  },
  {
    "id": "assumption",
    "t": 3.629,
    "beat": "l2",
    "dur": 6.501
  },
  {
    "id": "cutaway",
    "t": 10.13,
    "beat": "l3",
    "dur": 7.119
  },
  {
    "id": "resolution",
    "t": 17.249,
    "beat": "l4",
    "dur": 6.08
  },
  {
    "id": "loop",
    "t": 23.329,
    "beat": "l5",
    "dur": 4.421
  }
];

export const VOICE_LINES = [
  {
    "id": "l1",
    "t0": 0.08,
    "t1": 3.529,
    "dur": 3.449,
    "text": "If every cable snaps, this elevator still cannot fall."
  },
  {
    "id": "l2",
    "t0": 3.729,
    "t1": 10.03,
    "dur": 6.301,
    "text": "You'd expect it to plummet. Instead, zero cable tension triggers an unstoppable mechanical trap."
  },
  {
    "id": "l3",
    "t0": 10.23,
    "t1": 17.149,
    "dur": 6.919,
    "text": "Look inside this brake housing. Spring-loaded steel wedges with hardened teeth sit beside the vertical rail."
  },
  {
    "id": "l4",
    "t0": 17.349,
    "t1": 23.229,
    "dur": 5.88,
    "text": "As the cab drops, tapered ramps drive the teeth into steel. Heavier load means tighter grip."
  },
  {
    "id": "l5",
    "t0": 23.429,
    "t1": 27.552,
    "dur": 4.123,
    "text": "Stopping thousands of pounds cold, even if every cable snaps."
  }
];

export const CALLOUTS = [
  {
    "id": "c1",
    "index": "01",
    "metric": "4,500 LBS",
    "title": "0.02 SEC FAILSAFE",
    "spec": "TRACTION CAB \u00b7 6 HOIST CABLES",
    "t0": 0.08,
    "t1": 3.579,
    "anchor": "cables",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c2",
    "index": "02",
    "metric": "0 LBS TENSION",
    "title": "SPEED GOVERNOR ARMED",
    "spec": "SNAP DETECTED -> SPRING RELEASE",
    "t0": 3.629,
    "t1": 10.08,
    "anchor": "spring",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c3",
    "index": "03",
    "metric": "18,000+ LBS",
    "title": "TAPERED STEEL JAWS",
    "spec": "10\u00b0 WEDGE RAMP \u00b7 KNURLED TEETH",
    "t0": 10.13,
    "t1": 17.199,
    "anchor": "wedge",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c4",
    "index": "04",
    "metric": "SELF-LOCKED",
    "title": "SELF-ENERGIZING BITE",
    "spec": "HEAVIER LOAD -> DEEPER CLAMP",
    "t0": 17.249,
    "t1": 23.279,
    "anchor": "vector",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c5",
    "index": "05",
    "metric": "FULL LOCK",
    "title": "ZERO FREEFALL",
    "spec": "ASME A17.1 SAFETY ARREST",
    "t0": 23.329,
    "t1": 27.65,
    "anchor": "rail",
    "colX": 72,
    "colY": 200
  }
];

export const DIMENSION_CUES = [
  {
    "id": "d1",
    "label": "WEDGE TAPER: 10\u00b0 RAMP -> SELF-LOCKING BITE",
    "t0": 10.58,
    "t1": 17.099
  },
  {
    "id": "d2",
    "label": "NORMAL CLAMP: 18,000+ LBF INTO STEEL RAIL",
    "t0": 17.599,
    "t1": 23.179
  }
];
