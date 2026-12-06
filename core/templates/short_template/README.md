# Short Production Quality Template (`core/templates/short_template/`)

Defaults tuned for crisp 18–24s vertical 9:16 everyday mechanical teardown Shorts:

- **Topic Rule ("Familiar object, counter-intuitive mechanism"):**
  - Prioritize everyday mechanical paradoxes and consumer engineering (trains, cars, doors, locks, appliances) over military or heavy industrial trivia.
- **Script Pacing:** 5 beats, `50–60` total words, `0%` academic jargon.
  - **Beat 1 (`l1` hook):** Strict **max `8` words**, **max `2.3s` spoken**, opening with an immediate visual & verbal paradox.
  - **Beats 2–5 (`l2`–`l5`):** Tight mechanism contrast + payoff ending cleanly (`LEAD_IN = 0.06s`, `GAP = 0.18s`, `TAIL = 0.18s`, zero trailing dead air).
- **3D Camera & Active Opening Motion:**
  - Opening visual **must begin with active part & camera motion at `t = 0.0s`** (no static setup frames; verified via `t=0.0s` vs `t=0.4s` pixel-diff check).
  - `camTrack` must have `>= 5` keyframes, `>= 4` unique poses, `>= 0.50` total camera displacement across beats, and matching start/end keyframes (`camTrack(0) == camTrack(DUR)`) for seamless looping.
- **Safe-Zone HUD:**
  - Karaoke captions strictly at `y = 1248 px` (`#ff6b3d` active word).
  - Callout leader anchors and dimension bars clamped `<= 1110 px`.
  - Hero metrics rendered at `800 58px`.
- **Metadata (`METADATA.json`):**
  - `title`: `< 70` chars with `1–2` relevant emojis.
  - `tags`: `8–12` high-relevance tags including `#Shorts`.
  - `description`: 2–3 sentences + hashtags.
