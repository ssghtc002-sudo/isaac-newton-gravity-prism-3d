# S3-25 — "How Many Watermelons Stop a Bullet?" — Design Blueprint (V7 Standard)

- **Slug:** `how-many-watermelons-stop-bullet` · **SSOT:** `src/p25_contract.py` (`FPS=60`, `1440f` / `24.0s`)
- **Render:** `1080×1920` (QA) & Direct 4K `2160×3840 @ 60fps`, Cycles OptiX + **`AgX - Medium High Contrast`**
- **Master Assets:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` 9mm) · `assets/goyal_hero_master.blend` (`rugged_chestnut_3day`)

---

## 1. Verified Watermelon Dimensions & Ballistic Physics
- **Picnic Watermelon Geometry (`5×` row, oblong):** `L = 260 mm` (`0.260 m`) × `Ø = 210 mm` (`R = 0.105 m`), mass `~7.5 kg`, smooth `>= 48×64` subdivided shell with subtle longitudinal ribbing & stem nub.
- **3-Layer Internal Anatomy:** `12 mm` rind (`3 mm` waxy striped dark-green epicarp + `9 mm` matte pale-green/white mesocarp pith) enclosing `92%` water crimson flesh (`ρ ≈ 0.99 g/cm³`, `~800×` air density) + radially arranged solid beveled teardrop black seeds (`9×5×2 mm`).
- **Verified 9mm FMJ Ballistics (`115 gr`, `360 m/s`, `483 J`):** Incompressible `92%` water flesh converts bullet kinetic energy into violent radial **hydrostatic shockwave** pressure:
  - **Melon #1:** Instant hydraulic overpressure blasts rind apart into fractured green plates and a dense backlit **ruby mist & juice plume**.
  - **Melons #2–#4:** Bullet rips through 3–4 melons total, carving expanding transient cavitation bubbles as hydrodynamic drag bleeds velocity each hit.
  - **Melon #5:** Decelerated, mildly deformed 9mm FMJ stops **embedded dead inside Melon #5's crimson flesh** (`Y = 1.240 m`, `76 mm` short of rear rind exit).

---

## 2. Exact Collinear Act-1 Coordinates & Golden-Hour Range Set (Mode C)
- **Single-Scene Continuous Backyard Range:** Weathered cedar picnic range table (`2.65×0.90 m`, `Y = [-1.150, +1.500]`, tabletop `Z_TABLE_TOP = 0.860 m`, grounded `Z = 0.0`, Poly Haven `wood_planks_dirt` 2K PBR) + notched cedar cradle strip (`5 mm` saddle height) so all 5 melons sit firmly grounded (zero floating). Background: slatted weathered cedar backyard fence (`Y = 4.6 m`), sunlit lawn (`aerial_grass_rock`), and dappled deciduous trees (`Y = 6.5–14.0 m`).
- **Exact Collinear Ballistic Axis (`X = 0.000 m`, `Z_LINE = 0.970 m`, `<= 1 mm` bore error):**
  - **Glock (`+90° Z` → `+Y`):** `GLOCK_ROOT_POS = (0.000, -0.882, 0.922)`; barrel crown `P_muzzle = (0.000, -0.800, 0.970)` aiming straight along `d_dir = (0, +1, 0)` (`0.000 mm` bore-to-centerline error; `p20_v6_act1_ray.py` collinear pattern).
  - **5-Melon Row (`pitch = 0.264 m`, `4 mm` pole clearance):** M1 `Y=[0.000, 0.260]` (ctr `0.130`) · M2 `Y=[0.264, 0.524]` (`0.394`) · M3 `Y=[0.528, 0.788]` (`0.658`) · M4 `Y=[0.792, 1.052]` (`0.922`) · M5 `Y=[1.056, 1.316]` (`1.186`); **`Y_BULLET_STOP = 1.240 m`**.
  - **Hero Standing Pos:** Grounded `Z = 0.0`, torso `(0.000, 1.780, 0.0)`, facing `-Y`, eyes `(0.000, 1.670, 1.560)`, forehead `P_fh = (0.000, 1.665, 1.620)`, crown `Z = 1.710 m`.
- **Golden-Hour Lighting Rig:** Poly Haven `kloofendal_48d_partly_cloudy_puresky_4k.exr` (`apply_hdri_world`, golden azimuth); crisp **`3600K` low sun (`angle = 1.0°`, elev `14°`, azimuth `-118°` rear-3/4 backlight)** igniting ruby mist & rind speculars; **`6500K` sky fill** (`visible_glossy=False`, constant daylight key/rim so gun & hero stay cleanly modeled after muzzle flash dies); 3 light-linked glossy rims on 144-seg bullet + Glock `SpecStrip`.

---

## 3. Photoreal Shaders, Watermelon Anatomy & 8-Seg Ruby Spray VFX
- **Waxy Striped Rind (`TexCoord(Object)`):** Dark-forest `(0.012, 0.048, 0.014)` & mottled chartreuse `(0.095, 0.220, 0.032)` domain-warped longitudinal `TexWave` stripes; `Roughness = 0.34`, micro-dimple bump (`0.0004 m`), **`Coat Weight = 0.45`, `Coat Roughness = 0.12`**.
- **Inner Pith (`9 mm` band):** Crisp pale cream-green `(0.62, 0.70, 0.46)`, fibrous bump, `Roughness = 0.62`, `SSS = 0.25`.
- **Juicy Crimson Flesh:** Deep ruby `(0.42, 0.018, 0.022)` with fine cellular Voronoi/Noise moisture breakup, **`Subsurface Weight = 0.65`** (`Random Walk`, radius `(1.0, 0.18, 0.10)`), **`Coat Weight = 0.80`**, `Coat Roughness = 0.06`.
- **Teardrop Black Seeds:** Solid beveled teardrop meshes (`>= 16`-seg), obsidian-brown `(0.014, 0.010, 0.008)`, `Roughness = 0.16`, `Coat = 0.60`, embedded along 3 internal carpel arcs (zero floating seeds).
- **8-Seg Closed Ruby Juice Spray Tendrils (ZERO Flat Ribbons!):** Procedural 3D tapered fluid tubes (`8`-seg closed radial cross-section with spherical end caps + orbiting teardrop micro-droplets) using `Transmission = 0.92`, `IOR = 1.333`, `Roughness = 0.03`, crimson `VolumeAbsorption`, and `LightPath.Is Shadow Ray -> Transparent BSDF` + backlit volumetric mist wisps.

---

## 4. V7 100% Solid Half-Section Physical Cutaway & Calibrated Cavity Lights
- **100% Opaque Solid Cutaway (ZERO Translucent X-Ray Shell!):** Follows `p21_v7_teardown.py` binary local-space `+X > +0.002 m` physical half-section clip (`Mat_*_V7SolidCut`, keyed `CONSTANT` during cutaway beats only) across Melons #1–#5, capped with watertight 3D cross-section flesh, `12 mm` rind/pith rims, and embedded sliced seeds matching exterior shading 1:1.
- **Hydrostatic Cavitation & Final Stop:** Animated organic multi-lobe **transient cavitation bubbles** (wet gloss inner flesh walls + radially displaced pulp ridges + ruby vapor wisps) swell violently behind the `1.38× → 1.00×` 144-seg 3-groove golden-copper FMJ through Melons #1–#4, shrinking sequentially until the nose-flattened slug beds firmly into Melon #5's crimson flesh (`Y = 1.240 m`).
- **Calibrated Macro Cavity Lighting (ZERO `+4 EV` Wash!):** Strictly **`1.8W` (`3400K`)** soft cavity key (`0.22×0.16 m`, `spread = 76°`, `visible_glossy=False`) + **`1.6W` (`4600K`)** wet-flesh & cavitation specular rim (`0.06×0.26 m`, `spread = 64°`, `visible_glossy=True`) + **`2.4W` (`3100K`)** bullet-only light-linked rim; crisp `f/16` cutaway DoF.

---

## 5. Hero Character (`rugged_chestnut_3day`), Wardrobe & V7 Shock Climax
- **Actor:** Pre-baked `assets/goyal_hero_master.blend` upgraded via `studio_v5_character.apply_v5_character_master(archetype="rugged_chestnut_3day")` — Random-Walk skin SSS, 3-day stubble, HUANG chestnut hair, jet-black pupil bypass + off-axis 10:30 eyes-only catchlight (`95W`, `0.032 m`), `CheekSquint = 0`, `EyeWide = 0.22`, somatic blinks (`3f/5f`), `jaw <= 14°`.
- **Wardrobe:** **Olive Henley shirt** (`linear (0.042, 0.056, 0.028)`, 2K cotton knit normal/weave, `Roughness = 0.84–0.90`, `Sheen = 0.50`, relaxed folds + hybrid collar flush clearance, zero rear shark-fin) + dark denim jeans & work boots.
- **V7 Dead-Center 3D Forehead Bullet-Hole Shock Climax (`studio_v7_headhole.py`):** Direct-cut kinetic twist in final `~1.8 s` (hero smugly holds up a single melon / lowers Melon #5 right as a surprise follow-up shot lands):
  - `compute_forehead_raycast` + `create_hole_axis` rigidly bone-parented to `head` (`0.000 mm` slip) + 64-seg beveled see-through `V7_HeadHole_Tube` + noise-feathered bruised/charred cutout on skin/scalp/hair.
  - **Centered straight-back recoil** (spine/neck pitch-back keeping head dead-center; NEVER sideways off-frame slump), adaptive raycast-clamped `38..68 mm` front-3/4 close-up (`motion_blur_position='START'`, `f/5.6`, damped spring shake), `18W` non-whiteout impact flash + fine sparks + curling smoke while Melon #5 stays visible in lower frame.

---

## 6. 9:16 Shot Arc (`1440f`), Audio & Pre-QA Gates
| Beat | Frames (`60fps`) | Action & 9:16 Camera Choreography |
|---|---|---|
| `1A_GLOCK_FIRE_CHASE` | `1–96` | `0 ms` gunfire (`f2`, speech-free `0.00–0.46 s`), `f1..12` recoil+brass → `f12..22` `10f` whip → locked rear-3/4 Bullet-Cam (`1.38×` FMJ, `NDC X≈-0.22`) |
| `1B_MELON1_HYDRO_BLAST` | `97–270` | Front-3/4 stakes down 5 melons + hero; hydrostatic blast detonates Melon #1 into backlit ruby mist, 8-seg spray tendrils & rind chunks |
| `1C_ROW_PENETRATION` | `271–432` | Side-3/4 high-speed burst tearing through Melons #2–#4; orbital dolly (`0.32 m`) |
| `2_BANKED_REWIND` | `433–536` | `-4.5°` banked rewind snapping mist, seeds & rind back into 5 pristine melons |
| `3_SHOT2_BULLET_CAM` | `537–648` | Shot 2 fire → `10f` whip-chase locked onto spinning 9mm racing into Melon #1 |
| `4_SOLID_CUTAWAY_CAV` | `649–1038` | **Money-Shot:** `100%` solid half-section cutaway (`1.8W/1.6W` lights, `f/16`), expanding hydrostatic cavitation bubbles through M1–M4 → drag deceleration |
| `5_MELON5_DEAD_STOP` | `1039–1200` | `300 ms` digital silence (`0.00000`) as flattened 9mm beds dead in Melon #5 crimson flesh (`Y=1.240 m`) |
| `6_V7_SHOCK_CLIMAX` | `1201–1440` | Hero smugly inspects intact Melon #5 → direct-cut V7 dead-center 3D forehead bullet-hole shock climax + centered recoil (`<=1.5 s` silent hold, subs off) |

- **Audio & Subs:** 100% CC0 Foley (`assets/sfx_library/`, `0` synth violations) + Mixkit Pro BGM (`studio_pro_bgm.py`) + `en-US-BrianNeural` VO (`-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `0.00000` silence floor, `VO >= +6 dB`); single-line `1–4w` sentence-case subs at `Y = 1510 px`.
- **Mandatory Gates:** All files `<= 350L`, `verify_framing.py` 100% PASS, `<1s` P1–P5/raycast/cavity-light probe, Modal Dual QA (`71` Cycles stills + `720f` EEVEE 30fps) & `qa_full_video_5s.py` `0×P0/0×P1` before AWS SageMaker delivery.
