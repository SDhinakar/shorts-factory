# Engineering Facts — Elevator Safety Wedge Brakes (`elevator-wedge-brakes`)

## Physical Mechanism (Otis-Type Bi-Directional / Progressive Wedge Safety Gear)
- **Regulatory Standard:** ASME A17.1 / CSA B44 Safety Code for Elevators and Escalators requires an overspeed governor and car safety mechanism capable of arresting full rated load + car weight if suspension ropes slacken or overspeed occurs.
- **Typical Traction Passenger Car Reference Mass:** ~4,500 lb (empty car + mid-capacity passenger load range ~2,000 kg / ~4,500 lb in a standard 2,500–3,500 lb capacity commercial traction cab, suspended by 4–8 steel hoist ropes).
- **Actuation Trigger:** An independent governor rope monitors cab downward speed; on overspeed (~115–140% rated speed) or loss of rope tension, the governor jaw trips the safety plank linkage beneath the cab floor (`~0.02 s` mechanical slack-drop reaction time before wedge contact initiates).
- **Wedge Geometry & Self-Locking Taper:**
  - Vertical steel guide rail: T-section / I-profile machined steel rail bolted along shaft walls.
  - Guide shoe housing ("safety block"): surrounds rail web with tapered inclined planes (typically `8°–12°` taper angle) housing hardened, serrated/knurled steel wedge jaws.
  - Under normal travel, springs & lifting rods hold wedges clear of the rail (`~2–3 mm` running clearance).
  - When triggered, springs push the wedges upward into contact with the rail. Downward inertia of the falling cab wedged against the fixed rail pulls the tapered ramps further into the jaws, amplifying normal clamping force by `N = F / (sin θ + μ cos θ)`.
- **Clamping Load:** Total normal clamping forces across both rails routinely exceed `18,000+ lbf` (`> 4×` cab weight) to bring the car to a controlled stop without catastrophic bounce.

## Parametric Simplifications Stated On-Screen
- Visualized cross-section simplifies the dual-rail twin safety-plank linkage into one close-up cutaway shoe on a machined vertical T/I-beam rail with calibrated spring coils, serrated opposing tapered jaws, and glowing clamping-force vectors (`EXPLODED TEARDOWN · PARAMETRIC MODEL`).
