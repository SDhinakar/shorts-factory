# Engineering Facts & Parametric Model Basis — Airplane Plug Door

> **Model Disclosure (per `teardown/STYLE.md` §2):** Built as a **parametric 3D engineering model** from published aerospace dimensions and FAA pressurization physics (not OEM STEP CAD files). All measurements shown on screen and in narration come from the sourced calculations below.

## 1. Parametric Door Geometry
- **Reference Door Class:** Narrow-body commercial forward main entry plug-type door (modeled on published typical 737-class entry opening dimensions: ~72 in high × 34 in wide = `1829 mm × 864 mm`, with tapered wedge perimeter stops overhanging the fuselage cutout).
- **Clear Cutout Opening (Model):** `1829 mm × 864 mm` (`72 in × 34 in`) -> `2,448 sq in` (`1.58 m²`).
- **Plug Wedge Flange Overlap (Model):** `+45 mm` tapered perimeter frame overlap (`1919 mm × 954 mm` outer plug face = `~2,835 sq in` / `~1.83 m²` pressurized face; effective load-bearing area across opening + seal interface modeled conservatively at `2,500–2,700 sq in`).
- **Mechanism:** Inward-translating plug geometry — the door must pull **inward** (`~90 mm`) and rotate before clearing the smaller outer fuselage frame stops and swinging outward on its hinge arm.

## 2. Pressurization & Force Physics (35,000 ft vs. Ground)
- **Cruise Altitude:** `35,000 ft` (`10,668 m`).
  - **Outside Ambient Pressure at 35,000 ft:** `~3.46 psi` (`23.8 kPa`).
  - **Cabin Altitude Target (FAA 14 CFR § 25.841):** Up to `8,000 ft` equivalent -> `~10.92 psi` (`75.3 kPa`).
  - **Cruise Differential Pressure ($\Delta P$):** `7.46–8.2 psi` (`10.92 - 3.46 = 7.46 psi` standard 8,000 ft cabin; typical max cruise differential up to `~8.2 psi` on modern narrow-bodies).
  - **Outward Locking Force ($F = \Delta P \times A$):**
    - At `8.2 psi` across `2,500 sq in`: `8.2 × 2,500 = 20,500 lbf` (**20,500 lbs / ~91.2 kN**, or **>10 tons** pushing the door outward against the fuselage frame stops).
    - Even at `7.46 psi` across `2,700 sq in`: `7.46 × 2,700 = 20,142 lbf` (**20,000+ lbs**).
- **FAA Safety Threshold (14 CFR § 25.783 / AC 25.783-1A):** Doors must prevent inadvertent opening above `2 psi` differential; operating forces above `300 lbf` on a handle exceed human capability, and at `20,000+ lbf` across the plug stops it is physically immovable by human muscle.
- **On the Ground (`0 ft`):**
  - Cabin pressure equalizes with outside ambient (`14.7 psi` inside = `14.7 psi` outside -> **$\Delta P = 0.0\text{ psi}$**, net locking force = **0 lbf**), allowing the latch to lift and the door to pull inward effortlessly.

## 3. Sources
- **FAA 14 CFR § 25.841** (Pressurized Cabins — 8,000 ft maximum normal cabin pressure altitude): `https://www.ecfr.gov/current/title-14/chapter-I/subchapter-C/part-25/subpart-D/subject-group-ECFRc2f0c8b025926df/section-25.841`
- **FAA AC 25.783-1A / 14 CFR § 25.783** (Fuselage Doors — plug-type non-inadvertent opening & differential thresholds): `https://www.faa.gov/regulations_policies/advisory_circulars/`
- **Standard Atmosphere Pressure Reference (35,000 ft ≈ 3.46 psi; 8,000 ft ≈ 10.92 psi):** U.S. Standard Atmosphere, 1976 (NASA/NOAA).
