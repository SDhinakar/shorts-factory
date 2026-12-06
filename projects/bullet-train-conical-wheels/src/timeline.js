// Auto-generated from voices/dur.json (26.18s, 24 fps, 1080x1920)
export const DUR = 26.18;
export const FPS = 24;
export const BPM = 124;

export const SECS = [
  {
    "id": "threat",
    "t": 0.0,
    "beat": "l1",
    "dur": 4.299
  },
  {
    "id": "assumption",
    "t": 4.299,
    "beat": "l2",
    "dur": 4.686
  },
  {
    "id": "cutaway",
    "t": 8.985,
    "beat": "l3",
    "dur": 6.054
  },
  {
    "id": "steering",
    "t": 15.039,
    "beat": "l4",
    "dur": 6.15
  },
  {
    "id": "loop",
    "t": 21.189,
    "beat": "l5",
    "dur": 4.991
  }
];

export const VOICE_LINES = [
  {
    "id": "l1",
    "t0": 0.08,
    "t1": 4.219,
    "dur": 4.139,
    "text": "At 200 miles per hour, bullet trains have zero steering wheel."
  },
  {
    "id": "l2",
    "t0": 4.379,
    "t1": 8.905,
    "dur": 4.526,
    "text": "You'd expect those inner flanges to scrape hard against the rails on every turn."
  },
  {
    "id": "l3",
    "t0": 9.065,
    "t1": 14.959,
    "dur": 5.894,
    "text": "Look at the cutaway. Two cones lock onto one rigid axle, wider inside than outside."
  },
  {
    "id": "l4",
    "t0": 15.119,
    "t1": 21.109,
    "dur": 5.99,
    "text": "Shift sideways, and the outer wheel climbs a wider diameter, smoothly steering the axle back."
  },
  {
    "id": "l5",
    "t0": 21.269,
    "t1": 26.002,
    "dur": 4.733,
    "text": "No flange contact needed, steering smoothly at 200 miles per hour."
  }
];

export const CALLOUTS = [
  {
    "id": "c1",
    "index": "01",
    "metric": "200 MPH",
    "title": "ZERO STEERING WHEEL",
    "spec": "1:20 TAPER \u00b7 0 MM FLANGE HIT",
    "t0": 0.08,
    "t1": 4.249,
    "anchor": "hubR",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c2",
    "index": "02",
    "metric": "0 MM CONTACT",
    "title": "FLANGE AIR CLEARANCE",
    "spec": "INNER LIPS NEVER TOUCH RAILS",
    "t0": 4.299,
    "t1": 8.935,
    "anchor": "flangeR",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c3",
    "index": "03",
    "metric": "1:20 TAPER",
    "title": "RIGID CONICAL AXLE",
    "spec": "WIDER INSIDE > NARROWER OUTSIDE",
    "t0": 8.985,
    "t1": 14.989,
    "anchor": "treadR",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c4",
    "index": "04",
    "metric": "AUTO-CENTRING",
    "title": "CIRCUMFERENCE SHIFT",
    "spec": "OUTER R+\u0394R > INNER R-\u0394R",
    "t0": 15.039,
    "t1": 21.139,
    "anchor": "patchR",
    "colX": 72,
    "colY": 200
  },
  {
    "id": "c5",
    "index": "05",
    "metric": "200 MPH LOCK",
    "title": "PURE CONE GEOMETRY",
    "spec": "SELF-STEERING RAIL BALANCE",
    "t0": 21.189,
    "t1": 26.08,
    "anchor": "axleCenter",
    "colX": 72,
    "colY": 200
  }
];

export const DIMENSION_CUES = [
  {
    "id": "d1",
    "label": "GAUGE: 1,435 MM \u00b7 TREAD CONICITY 1:20",
    "t0": 9.385,
    "t1": 14.889
  },
  {
    "id": "d2",
    "label": "OUTER R+\u0394R > INNER R-\u0394R -> SELF-CENTRES",
    "t0": 15.389,
    "t1": 21.039
  }
];
