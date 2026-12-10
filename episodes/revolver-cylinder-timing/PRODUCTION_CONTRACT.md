# PRODUCTION CONTRACT — `revolver-cylinder-timing` (V19 Native 4K)

- **Episode Slug:** `revolver-cylinder-timing`
- **Title:** How a Revolver Fires Without Ever Jamming
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_revolver_cylinder_timing_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.8–6.8`, `use_motion_blur = True`).
- **SSOT:** [`src/revolver_contract.py`](src/revolver_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sun-Baked Desert Stone Quarry** (`quarry_02` 4K 32-bit `.exr` HDRI driving crisp golden-hour canyon side-sun speculars on brushed stainless steel, brass rims, and dark walnut grip, with warm sandstone canyon ledges & wooden range bench bokeh at `Y = +1.8..+9.0 m`).
2. **Hero Signature Money-Shot:** Real 10-part Blendkit `.357 Magnum` Revolver (`afe58ec8-01fc-41bb-8c82-544abe48b441`, `7,672` verts, `0.329 m` aligned along `+X` bore axis `Z=0.0`, CNC sideplate facing camera `-Y`) enhanced with a **sapphire-crystal cutaway side-plate** exposing the Swiss-watch double-action clockwork (curved trigger, mainspring, rising **ratchet hand / pawl**, **6-tooth star extractor ratchet**, spring-loaded **cylinder stop bolt**, transfer bar, spur hammer, **6-chamber fluted steel cylinder** with 6 `.357` brass/copper cartridges, and the `0.15 mm` forcing-cone gap). Signature beat: ultra-slow-mo lockup as the stop bolt snaps sharply into the milled cylinder notch (`f = 555`) with a golden pulse just before the hammer breaks free (`f = 685`), followed by radial cylinder-gap flash (`f = 782`) and fiery muzzle crown (`f = 842`).
3. **Direct Word-1 Mechanism Script (`4 beats`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.10–3.95 s`):** *"Pull a revolver's trigger, and it does not just fire — it runs a tiny mechanical clock inside the frame."*
   - **B2 (`4.05–7.95 s`):** *"A steel arm called the hand pushes a star gear, spinning the six-shot cylinder exactly sixty degrees."*
   - **B3 (`8.05–12.25 s`):** *"Just before the hammer drops, a locking bolt snaps into a notch, aligning the chamber dead center with the barrel."*
   - **B4 (`12.55–15.88 s`):** *"No springs, no ejectors, no gas tubes — just pure steel timing that fires every single time."*
4. **Orchestral & Real-Foley Sonic Palette:** Taut horological pizzicato strings, French horns & desert-canyon low percussion (`FluidSynth` orchestral score) + crisp trigger sear click, steel pawl-on-star ratchet tick, precision cylinder-stop lockup *snick*, heavy hammer release thwack, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, primer pop, sharp cylinder-gap jet crack, and thunderous `.357 Magnum` canyon echo.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D plaques; mechanics explained purely via sapphire CNC cutaway, synchronized lever kinematics, and a golden metallic lockup pulse (`f = 555`). Official channel mark **`"GOYAL S MO .357"`** laser-etched along the right-side barrel rib at `(0.0880, -0.0115, 0.0115)` (zero 2D watermark).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_CLOCKWORK_REVEAL` | `1..240` | `0.00–4.00` | Golden-hour desert exterior (`36→42 mm, f/5.8–6.4`): sunlit `.357` revolver orbits as CNC side-plate dissolves to sapphire crystal (`f=110..215`), revealing golden-lit clockwork as trigger starts pulling | `trigger_start=180` |
| `B2_HAND_STAR_ROTATE` | `241..480` | `4.02–8.00` | **Watchmaker Clockwork Macro (`42→43 mm, f/6.4–6.8`)**: bottom stop bolt drops clear (`f=250`), rising steel ratchet hand hooks 6-tooth star gear (`f=285`), rotating cylinder cleanly `0° → 60°` | `stop_drop=250`, `hand_engage=285`, `cyl_rotate_start=300`, `cyl_rotate_end=475` |
| `B3_LOCKUP_HAMMER` | `481..740` | `8.02–12.33` | **Signature Money-Shot (`43→42 mm, f/6.8–6.6`)**: low-3/4 lockup view — stop bolt snaps sharply UP into cylinder notch (`f=555`) with golden pulse aligning chamber with barrel; hammer hits full cock (`42°`) and breaks free (`f=685`) | `bolt_snap_lock=555`, `hammer_release=685`, `bgm_silence_start=735` |
| `B4_GAP_MUZZLE_FIRE` | `741..960` | `12.35–16.00` | **Gap-Flash Sprint → Wide Canyon Payoff (`42→35 mm, f/6.4–5.8`)**: `333 ms` silence ends (`f=755`), primer ignites (`f=756`), side-plate seals (`f=764..812`), amber flash jets from `0.15 mm` gap (`f=782`), bullet blasts out muzzle (`f=842`) | `bgm_resume=755`, `primer_strike=756`, `gap_flash=782`, `muzzle_exit=842` |

---

## 3. Canonical World Coordinates & Blendkit Alignment

- **Blendkit Revolver (`afe58ec8-01fc-41bb-8c82-544abe48b441`):** 10 separate meshes (`Gun`, `Revolver`, `Gun Handle`, `Aiming Guide`, `Trigger`, `Revolver Releaser`, `Example Panels_004`, bolts/details; `7,672` verts).
- **Native Bounds:** `min = (-0.1646, -0.0932, -0.0232)`, `max = (+0.1646, +0.0932, +0.0232)`, `size = (0.3292, 0.1864, 0.0464) m`.
- **World Alignment Transform:** Rotate XYZ Euler `(+90°, 0°, +180°)` (`native -X → +X muzzle`, `native +Y → +Z up`, `native -Z → -Y camera-facing sideplate`) and shift `Z_shift = -0.0751 m` so top chamber & barrel bore sit on `(Y = 0, Z = 0)`.
- **Verified Landmarks:**
  - Grip butt: `X = -0.1646 m` | Muzzle: `X = +0.1646 m` (`0.3292 m` total length)
  - Cylinder: `X = -0.0442..+0.0110 m`, axis `Z = -0.0128 m`, `R_outer = 0.0229 m`, `R_pitch = 0.0128 m` (6 chambers @ `60°`)
  - Cylinder-to-forcing-cone gap (`0.15 mm`): `X = +0.0111 m` | Star ratchet: `X = -0.0455 m` | Stop bolt: `X = -0.0166 m, Z = -0.0352..-0.0408 m`
  - Barrel rib brand mark `"GOYAL S MO .357"`: `(0.0880, -0.0115, +0.0115)`

---

## 4. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **Hero Revolver:** Blendkit `afe58ec8-01fc-41bb-8c82-544abe48b441` (10-part `.357` revolver, `7,672` verts) + precision CNC internal clockwork & 6 `.357 Magnum` brass/copper cartridges.
- **32-bit `.exr` HDRI:** Poly Haven `quarry_02` (`quarry_02_4k.exr`, sun-baked desert stone quarry IBL).
- **2K Box-Projected PBR Materials:** `metal_plate` (brushed stainless steel frame & blued steel clockwork), `wood_plank_wall` (dark oiled walnut grip & range bench), `aerial_rocks_04` (warm desert sandstone quarry ledges).
- **QA Hero Frames (`8`):** `(24, 195, 290, 390, 558, 756, 788, 856)`.
