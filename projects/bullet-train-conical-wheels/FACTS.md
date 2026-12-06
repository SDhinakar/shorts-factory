# Engineering Facts — Bullet Train Conical Wheels (`bullet-train-conical-wheels`)

## Conical Wheelset Physics (Klingel Self-Steering Mechanics)
- **Operating Speed & Track Gauge:** High-speed rail (`200 mph` / `~320 km/h`) runs on standard `1,435 mm` steel rails with forged steel wheels press-fitted onto a **solid rigid axle** (`ω_left === ω_right`).
- **Tread Conicity (`1:20` Taper):**
  - Instead of flat cylinders, railway wheel treads slope smoothly at **`1:20`** (`~2.86°` nominal taper, visually exaggerated slightly in our cutaway for phone clarity), growing **wider toward the inner safety flange** (`D_inner > D_outer`).
  - Under normal alignment, the inner safety flange maintains a clear air gap (`5–10 mm`) inside the gauge face of the rail head — resulting in **0 mm flange contact** during stable curved and straight running.
- **Rolling Circumference Differential:**
  - When a curve or lateral force shifts the rigid axle outward (`Δx`), the outer wheel climbs onto its **wider cone radius (`R + ΔR`)** while the inner wheel moves onto a **narrower cone radius (`R - ΔR`)**.
  - Because both wheels share the exact same shaft speed `ω`, linear surface velocity `v = ω · R` differs cleanly (`v_outer > v_inner`), yawing and **auto-steering the rigid wheelset around curves and back toward center** without flanges ever hammering the rails.

## Parametric Simplifications Stated On-Screen
- Tread taper angle is exaggerated slightly (`~9°–10°` visual cone vs `2.86°` nominal `1:20` steel tread) so the diameter shift (`R + ΔR` vs `R - ΔR`) and rolling-contact patch shift remain unmistakable on a `1080×1920` phone screen (`EXPLODED TEARDOWN · PARAMETRIC MODEL`).
