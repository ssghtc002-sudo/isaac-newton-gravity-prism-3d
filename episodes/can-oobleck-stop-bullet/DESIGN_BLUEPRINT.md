# `S3-30` Design Blueprint — Can Oobleck (Liquid Cornstarch) Stop a Bullet?

- **Slug / Module Prefix:** `can-oobleck-stop-bullet` (`p30_*`) | **Format:** 9:16 (`1080×1920` QA / `2160×3840` 4K60), `23.60s / 1416f @ 60fps`
- **Studio Masters:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` ZEV/TTI Glock 9mm) + `assets/goyal_hero_master.blend` (`clean_shaven_espresso`)
- **Production Standard:** `AGENTS.md` V23 / V7 Cinema (0% translucent X-ray shells, 100% solid CNC cutaway, `<= 1mm` Act-1 collinear ray, Mixkit Pro BGM + `0.00000` silence floor, V7 3D forehead bullet-hole shock climax).

---

## 1. Verified Non-Newtonian Physics & Ballistic Benchmarks
- **Mixture:** **2:1 cornstarch-to-water** (~56% solid volume fraction, `10–20 µm` maize starch granules suspended in water).
- **Low-Shear Regime (Finger Dip):** Slow motion (`< 0.1 m/s`) preserves lubricating interstitial water films between granules; finger parts smooth creamy ivory liquid effortlessly with glossy concentric ripples.
- **High-Shear Regime (9mm Ballistics):** `9×19mm` 115 gr FMJ (`355 m/s`, `470 J`) imposes instantaneous shear (`~10^5–10^6 s^-1`), squeezing water out from grain contacts (Discontinuous Shear Thickening). A **dynamic jamming front** races ahead of the nose in **microseconds**, locking grains into a brittle, dry-cracked concrete-like **crystalline force-cone**.
- **Stopping Distance:** Thin `65 mm` (`2.5"`) dish fractures and fails; full **`320 mm` (12.5-inch)** clear cast-acrylic lab tank stops 9mm dead in **`10–12 inches` (`280 mm / 11.0"`)** — **less than half plain water's `~24–36"`** stopping distance — before relaxing back to creamy liquid once shear vanishes.

---

## 2. Locked Script (`70w`, `15/15` Gate) & 12-Beat Timeline (`1416f @ 60fps`)
> *(0.48s gun lead)* Shoot liquid cornstarch, and a shallow dish won't save you. A 9mm rips straight through it. Rewind, and fill a twelve-inch tank two-to-one. Dip a finger slowly—creamy liquid parts effortlessly. Now fire. Extreme shear jams suspended starch solid like concrete in microseconds. A jammed crystal cone freezes the bullet dead inside eleven inches—half water's distance. Once stress drops, it melts back to liquid. Shame the next shot skips the tank.

| Beat | Frames (`s`) | Optics / Camera Grammar | Core Visual Action & `EV` Anchors |
|---|---|---|---|
| `1A_GLOCK_MACRO` | `1–72` (`0.0–1.2s`) | `85mm f/2.0` → `10f` whip (`f12–22`) → Bullet-Cam | `f1` live 0ms Glock fire (`k1` recoil, brass `f16`) → locked rear-3/4 chase (`NDC X ~ -0.22`) |
| `1B_SHALLOW_SHATTER` | `73–192` (`1.2–3.2s`) | `70mm f/2.2` front-3/4 + impact spring shake | `f126` 9mm punches `65mm` shallow acrylic cell, blasting brittle chalky spall + exit puff (`f148`) |
| `1C_REWIND_TANK_SWAP` | `193–300` (`3.2–5.0s`) | `55mm f/2.4` `-4.5°` banked rewind track | Coaxial rewind (`f200–254`); `320mm` (12.5") acrylic tank slides & clamps onto bench (`f260–298`) |
| `2_FINGER_DIP_DEMO` | `301–492` (`5.0–8.2s`) | `65mm f/2.0` front-3/4 hero + tank top | `clean_espresso` hero dips right index finger (`f340–455`); smooth creamy liquid ripples & coats tip |
| `3_SHOT2_BULLET_CAM` | `493–618` (`8.2–10.3s`) | `85mm f/2.0` → `10f` whip (`f508–518`) → chase | `f498` Shot 2 live fire (brass `f512`) → locked rear-3/4 chase toward `320mm` tank, glassware bokeh BG |
| `4A_IMPACT_LOCK` | `619–732` (`10.3–12.2s`) | `90mm f/2.2` exterior macro 3/4 + shock shake | `f626` entry: glossy liquid ripples flash-lock into jagged dry-cracked chalky concrete ridges (`<1ms`) |
| `4B_SOLID_CUTAWAY_IN` | `733–864` (`12.2–14.4s`) | `80mm f/2.8` orthogonal side-3/4 dolly (`0.26m`) | Binary `+X` solid half-section cutaway reveals beveled acrylic wall & advancing jammed starch plug |
| `4C_FORCE_CONE_MACRO` | `865–1014` (`14.4–16.9s`) | `100mm f/2.8` slow orbital macro (`0.22m`) | Branching crystalline starch force-cone & dry-chalk ridges choke spinning 9mm nose (`1.00×` scale) |
| `5_DEAD_STOP_SILENCE` | `1015–1140` (`16.9–19.0s`) | `85mm f/2.4` macro push-in; **300ms silence** | `f1062–1080` (`18f`) `0.00000` silence as bullet freezes dead at **`280mm` (`11.0"`)** (`f1074`); rear pane intact |
| `6A_SHEAR_RELAX_MELT` | `1141–1254` (`19.0–20.9s`) | `55mm f/2.2` pull-back to hero + tank | Cutaway closes; jagged concrete ridges sag & melt back into smooth creamy fluid; hero smirks |
| `6B_RELAX_GUARD_SETUP` | `1255–1338` (`20.9–22.3s`) | `60mm f/2.0` front-3/4 hero close-medium | Hero lifts wet creamy fingertip beside intact tank (`f1280`), relaxing guard (`CheekSquint=0, EyeWide=0.22`) |
| `6C_SHOCK_HEADSHOT` | `1339–1416` (`22.3–23.6s`) | `38–68mm` adaptive close-up (`MB='START'`) | `f1344` shock shot → V7 dead-center 3D forehead bullet hole (`f1348`), straight-back `+Y` recoil, tank in frame |

---

## 3. Exact Collinear Act-1/Act-2 Coordinates & Geometry (`src/p30_contract.py` SSOT)
- **Ballistic Bore Line (`<= 0.05 mm` error, `p20_v6_act1_ray.py` collinearity verified):** `X = 0.000 m`, `Z_LINE = 1.025 m`, firing along **`+Y`** (`Y_MUZZLE = -1.250 m`).
- **Bench & Glock (`goyal_zev_glock_master.blend`):** `Z_BENCH = 0.880 m`, `GLOCK_ROOT_POS = (0.000, -1.327, 0.977)`, `GLOCK_ROOT_ROT_Z_DEG = 90.0` (barrel bottom at `Z = 0.906 m`, `26 mm` above bench in steel Ransom-Rest cradle; `GOYAL S MO` gold emboss unclipped in `|NDC X| <= 0.82`).
- **Hero Bullet (`src/studio_bullet_cinema.py`):** 144-seg 3-groove ribbed golden-copper FMJ (`L=15.5mm, D=9.02mm`), `1.38×` in open-air chase (`f1–125`, `f498–625`), `1.00×` inside solid cutaway (`f733–1140`), subtle `LayerWeight(Facing)^3.8` trailing slipstream (`0.0` veil over bullet), zero cut-smear at `f22`/`f518`.
- **Act-1 Shallow Test Cell:** Clear cast-acrylic dish (`W=140mm, D_inner=65mm, H=190mm`, `6mm` walls) centered at `(0.000, 0.000, 1.025)` (`Y = -0.0325..+0.0325 m`).
- **Act-2 Hero Lab Tank (`320 mm` / 12.5-inch):** Clear cast-acrylic tank (`W_out=220mm, D_out=344mm, H_out=280mm`, `12mm` beveled walls, bolted stainless steel corner rails, diegetic laser-etched `0–320 mm` / `0–12"` ruler along lower frame — **zero floating 3D text plaques**). Base on `Z_BENCH = 0.880 m`, inner floor `Z = 0.896 m`, oobleck fill `Z_LIQUID_TOP = 1.135 m` (`239 mm` depth), `Y_OOBLECK = -0.160..+0.160 m`, **`Y_BULLET_STOP = +0.120 m`** (`280 mm` / `11.02"` penetration; `40 mm` rear margin).
- **Hero Placement:** `HERO_ROOT_POS = (-0.26, 0.54, 0.00)` (facing `-Y`), `HERO_HEAD_CENTER = (-0.24, 0.50, 1.48)`, `HERO_EYES_WORLD = (-0.24, 0.43, 1.47)`, `HERO_CROWN_Z = 1.61` (right index finger reaches tank center `(0.00, -0.02, 1.120)` cleanly in Beat 2).

---

## 4. Clean Modern Science Lab Set, Lighting & Photoreal Shaders
- **Lab Set (`cc0_assets.py` + 2K/4K PBR `box_projection=True`):** Brushed stainless steel & dark honed-slate lab bench (`Z=0.880 m`), matte ceramic tiled rear wall (`Y=+1.95 m`), bokeh BG lab props (borosilicate Erlenmeyer flasks, stir-beakers, graduated cylinders, magnetic stirrer, cornstarch tub/scoop on rear shelf) — zero flat untextured colors or boxy `bmesh` props.
- **Lighting & AgX (`hospital_room_2_4k.exr`, `strength=0.85`, `AgX - Punchy`, `p50=0.62–0.72, p05>=0.28`, zero vignette):**
  - Overhead **`5600K`** flagged lab softbox key + **`3400K`** warm bench practical accent + **`7000K`** cool-blue architectural rim (`visible_glossy=False, visible_transmission=False` on large area lights facing tank).
  - 3 light-linked glossy bullet rims + Glock `SpecStrip`; constant post-flash hero key; off-axis 10:30 `95W` (`size=0.032m`) `LL_V5_EyesOnly` pinpoint catchlight. `cycles.transparent_max_bounces = 24`.
- **Dual-State Creamy Ivory Oobleck Shader (`TexCoord(object=Tank_Root).Object`):**
  - **Smooth Liquid State (Beats 2, 6A–6B):** Warm creamy ivory `lin (0.86, 0.83, 0.74)`, **`Subsurface Weight = 0.75`** (`Random Walk`, radius `(0.85, 0.78, 0.62)`), **`Coat Weight = 0.65, Coat Roughness = 0.08`**, `Base Roughness = 0.14`, animated radial meniscus ripple displacement around dipping finger.
  - **Impacted Concrete-Ridge State (Beats 1B, 4A–5):** Keyframed `ShearLock` mask around impact cavity drives `Roughness 0.14 → 0.78`, `Coat Weight 0.65 → 0.06`, `SSS 0.75 → 0.22`, crisp Voronoi+Noise micro-fissure bump + jagged displaced dry-cracked chalky ridges (`lin (0.91, 0.89, 0.83)`) + rigid-body brittle chalk spall chunks.
- **TIR-Proof Clear Acrylic Tank Shader:** `Transparent BSDF` + `Fresnel (IOR 1.49)` glass mix (`Roughness = 0.02`, subtle cyan-clear edge tint `lin (0.94, 0.99, 0.99)`) gated by **`LightPath.Is Shadow Ray -> Transparent BSDF`** (zero black internal refraction walls or dark shadows inside oobleck).

---

## 5. 100% Solid Physical Cross-Section Cutaway (`0%` X-Ray Shell, Beats `4B–5`)
- **Solid CNC Half-Section (`p21_v7_teardown.py` pattern):** Binary local-space plane clip (`+X > +0.002 m` during `f733–1140`) cleanly slices front-side acrylic wall & oobleck mass, capped by a 100% opaque beveled acrylic wall section + matte-creamy starch cross-section slab (zero translucent X-ray shells or hollow black voids).
- **Jammed Crystalline Starch Force-Cone:** Solid sculpted & faceted granular force-cone (`18°` half-angle ahead of nose, high-contrast branching pale-amber/ivory stress veins + compacted dry-chalk plug + sheared brass/copper nose mushrooming) physically wrapping and halting the 9mm dead at `Y = +0.120 m`.
- **Calibrated Macro Cavity Lights:** **`1.8W`** warm-neutral cavity key (`4800K`) + **`1.6W`** cool specular rim (`6800K`) light-linked to the cutaway core (strictly preventing `16–24W` `+4 EV` overexposure wash).

---

## 6. Hero Character (`clean_espresso`), Acting & V7 Forehead Bullet-Hole Climax
- **Look & Wardrobe (`studio_v5_character.py`):** `clean_shaven_espresso` archetype (warm graded skin `SSS 0.28`, HUANG espresso hair breakup, `V21_JetBlackPupil_BSDF` pure-black pupil bypass, `eye/lash visible_shadow=False`) dressed in a **crisp white-and-slate lab henley** (off-white woven body `lin (0.64, 0.65, 0.67)` + slate raglan collar/cuffs `lin (0.11, 0.14, 0.18)`, `Rough 0.82–0.90, Sheen 0.48`, hybrid side/rear collar clearance, loose natural folds).
- **Acting & SDF Contact:** Beat 2 slow right-index finger dip with `lowerarm02` forearm twist sharing, 3D SDF tank-rim clearance (zero hand clipping), somatic `3f/5f` blinks, eye-led cascade reacting to Shot 1 flinch, Beat 5 stunned brow-raise, and Beat 6B smug fingertip wipe.
- **V7 Shock Climax (`6C_SHOCK_HEADSHOT`, `src/studio_v7_headhole.py`):** Direct cut at `f1344`, dead-center bone-locked (`<= 0.001 mm` slip) 64-seg 3D see-through forehead tunnel (`V7_HeadHole_Tube`, `ched`) + organic noise-feathered cutout + charred/bruised rim, **centered straight-back `+Y` recoil** (zero edge clipping), adaptive `38..68 mm` close-up raycast clamp (`motion_blur_position='START'`), `18W` flash (zero face whiteout), fine sparks & curling forehead smoke while keeping the clear oobleck tank visible in lower foreground (`VIS_END = TOTAL_FRAMES + 5` anti-pop safety).

---

## 7. Broadcast Audio, Subtitles & V7 QA / Delivery Gates
- **Audio (`audio/`):** `en-US-BrianNeural` VO (`0.48s` lead), **100% real CC0 Foley** (`0` synth violations: 4-layer 9mm crack, lab-bench brass bounce, wet creamy finger-dip/splash, crisp ceramic-concrete micro-jam crack, acrylic creak, slow liquid relax, climax headshot), **Mixkit Free License commercial Pro BGM** (`src/studio_pro_bgm.py`), exact `300 ms` (`18f`) `0.00000` digital silence at `f1062–1080`, zero room-tone hiss (`0.00000` floor), `-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `VO >= +6 dB` over SFX.
- **Subtitles & QA:** `DejaVuSans-Bold` `62 px`, sentence-case `1–4` word single lines at `Y=1470–1540 px` (`subtitles.ass`, drop `1.0s` early at finale); all scripts `<= 350L`; pass `verify_framing.py`, local `<1s` P1–P5 probes, Dual Modal QA, `scripts/qa_full_video_5s.py` (`0×P0 / 0×P1` across 76 pts), AWS SageMaker L4 (`KeepAlive=0`) 720p30 + Direct Native 4K60, and CloudFront (`EIW3WIOCAI1UN`) invalidation.
