# S3-23 — "How Many LEGO Bricks Stop a Bullet?" — Design Blueprint (V7 Studio Standard)

- **Slug:** `how-many-lego-bricks-stop-bullet` · **Format:** 9:16 (`1080×1920` QA / `2160×3840 @ 60 fps` 4K60, `AgX - Punchy`)
- **Hero Gun:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` embossed ZEV/TTI Glock 9mm via `load_goyal_glock()`)
- **Hero Actor:** `assets/goyal_hero_master.blend` (197-bone MPFB2 master, `tousled_blonde` override + heather-grey tee)
- **Single-Scene World:** Sunlit modern toy/maker workshop — live fire → single-wall burst → rewind → staggered wall → CNC half-section cutaway → V7 forehead shock climax (zero void teleports, zero 2D overlays).

---

## 1. Verified LEGO Dimensions & Ballistic Range Physics
- **Standard 2×4 LEGO Brick (`Part 3001`, 1:1 metric):**
  - Body: **`31.8 mm (L, 4 studs) × 15.8 mm (W, 2 studs) × 9.6 mm (H)`** (`8.0 mm` stud pitch, `0.1 mm/side` play tolerance, `11.3 mm` total height with studs; `1.5 mm` outer ABS walls, `1.0 mm` top deck, `0.6 mm` inner clutch ribs).
  - Top Studs (8×): **`4.8 mm` diameter × `1.7 mm` tall** (`24`-seg smooth cylinders, `0.15 mm` top bevel chamfer).
  - Hollow Underside Clutch Tubes (3× central midline): **`6.51 mm` OD / `4.8 mm` ID × `8.6 mm` tall** (`0.855 mm` tube wall, `24`-seg hollow cylinders) gripping mating studs below.
- **9×19mm 115gr FMJ Ballistics (`9.02 × 15.5 mm`, `~355 m/s`, `~470 J`):**
  - **Thin Single Wall (`1–2` studs deep, `7.8–15.8 mm`):** Hollow thin-walled ABS lacks areal mass; supersonic stress waves induce brittle fracture before plastic flow, **exploding the wall into a rainbow shower of glossy ABS shrapnel** with >90% retained bullet velocity.
  - **Thick Staggered Solid Wall (`~14`-stud-deep staggered solid wall, `~7 in` / `176 mm` bench-clamped running-bond block):** Interlocked staggered bricks force the spinning copper FMJ through dozens of offset `1.5 mm` walls and `6.51 mm` hollow underside tubes. High-speed compressive shear heats ABS past `Tg (~105 °C)` and melt point (`~210 °C`), **melting and fusing scorched ABS friction ribs** around the blunted slug until rotational and linear kinetic energy drop to **0 m/s** inside the rear courses (`~2 mm` unbroken back-face bulge).

---

## 2. Sunlit Modern Toy/Maker Workshop Set & Lighting (Mode C/D)
- **4K `.exr` HDRI IBL:** Poly Haven `empty_workshop_4k.exr` (`apply_hdri_world("empty_workshop")`, fallback `studio_small_09`) driving authentic sunlit speculars across glossy ABS, Glock nitridation, and vice iron.
- **Grounded Workshop Architecture (`Z_FLOOR = 0.000 m`, `Z_BENCH = 0.880 m`, room `X ∈ [-2.4, 2.4]`, `Y ∈ [-2.6, 2.2]`, `Z ∈ [0, 2.9]`):**
  - **Warm Oak Workbench:** Heavy butcher-block oak top seated at `Z_BENCH = 0.880 m` (`wooden_table_02` / `wood_table_worn` + `Wood097` 2K/4K box-projected PBR), bolted `bench_vice_01` steel machinist vice / aluminum baseplate clamp holding LEGO walls flush on `Z = 0.880 m`, plus scattered spare 2×4 bricks & green baseplate clear of bore ray.
  - **Maker Pegboard Back Wall (`Y = +1.35 m`):** Perforated birch/warm-grey pegboard fitted with **color-sorted LEGO storage bins** (red, yellow, blue, white, green), steel vernier caliper, and hobby organizer trays (soft shallow-DoF background color depth).
- **2-Temperature Motivated Lighting:**
  - **Cool `6200K` Skylight:** Overhead/rear-right daylight softbox (`visible_glossy=False` facing specular faces) for bright clean modern workshop ambience and crisp rim separation.
  - **Warm `3000K` Articulated Desk Lamp:** Poly Haven `desk_lamp_arm_01` at `(-0.66, -0.16, 0.880)` throwing a warm `3000K` practical key pool onto the oak workbench, colorful LEGO studs, and Glock slide.
  - **Constant Hero Glock Key + `SpecStrip`:** Permanent post-flash illumination so embossed `GOYAL S MO` steel never drops into blackout after muzzle flash decay.

---

## 3. Photoreal Injection-Molded ABS Shader & 100% Solid CNC Cutaway
- **Glossy Injection-Molded ABS (`Principled BSDF`, 100% Local Object Coords):**
  - **`IOR = 1.54`**, **`Roughness = 0.14`** (subtle fingerprint smudge noise variation `0.11–0.18`), `Specular IOR Level = 0.55`, `Coat Weight = 0.18` (`Coat Roughness = 0.08`), `Subsurface Weight = 0.06` (`Scale = 0.0012 m`, `Random Walk` for subtle ABS corner glow).
  - **Micro-Bump Stack:** Subtle fingerprint oil blotch + fine mold parting-line seam & stud gate-mark bump (`Strength = 0.05`, `Distance = 0.00018 m`).
  - **5-Color Linear Palette:** Red `(0.58, 0.022, 0.018)` · Yellow `(0.82, 0.56, 0.012)` · Blue `(0.014, 0.115, 0.54)` · White `(0.76, 0.75, 0.72)` · Green `(0.022, 0.30, 0.055)`.
- **100% Solid Physical Half-Section CNC Cutaway (`p21_v7_teardown.py` V7 Standard — ZERO Translucent X-Ray):**
  - Binary local-space CNC half-section clip (`+X > +0.0020 m` removed ONLY during cutaway beats) with **100% opaque milled ABS section walls** matching exterior brick colors 1:1 (zero ghost shells, zero black interior voids).
  - **Internal Mechanics:** Exposed staggered courses of **snapped hollow underside tubes (`6.51 mm` OD)**, fractured clutch ribs, bright rainbow ABS shavings, and **scorched, melted & fused ABS friction ribs** (`Roughness = 0.08`, smeared `+Y` melt ridges, charred `(0.015, 0.010, 0.008)` inner bore + subtle molten contact edge) visibly clamping the spinning 144-seg ribbed golden-copper 9mm FMJ (`1.60×` macro cutaway scale, `f/16` deep macro DoF).
  - **Calibrated Macro Cavity Lights (Anti-`+4 EV` Wash):**
    - `L_P23_V7_CutawayKey`: **`1.8 W`**, `3400K` at `(0.34, -0.22, 1.345)` (`visible_glossy=False`, `diff=0.55, spec=0.65`).
    - `L_P23_V7_CutawayRim`: **`1.6 W`**, `4800K` at `(0.26, 0.20, 1.245)` (`visible_glossy=True`, `diff=0.05, spec=1.60`).
    - `L_P23_V7_BulletRim`: **`2.2 W`**, `3100K` Light-Linked `LL_P23_BulletOnly` parented to `bullet_tracker`.

---

## 4. Hero Actor Casting (`tousled_blonde` + Heather-Grey Tee)
- **Hair & Groom (`studio_v5_character.py` `sun_bleached_blonde` / `tousled_blonde` override):** Non-destructive HUANG CUDA-safe curves (`Melanin 0.26–0.38`, `Redness 0.22`, `Roughness 0.26–0.36`, light relaxed tousled crown volume, BabyHair ON, faint stubble `stub_skin = 0.08`, pure jet-black pupil bypass + off-axis 10:30 `Eyes-Only` pinpoint catchlight, `eye/lash visible_shadow=False`).
- **Wardrobe:** Loose UV-mapped **heather-grey casual crewneck tee** (`linear (0.140, 0.145, 0.152)` marled knit noise + 2K fabric micro-weave bump, `Roughness = 0.88`, `Sheen = 0.48`, hybrid collar clearance `r >= 72 mm` sides / `58 mm` rear neck) + dark slate jeans.
- **Staging:** Behind/beside oak bench facing `-Y` — `HERO_ROOT_POS = (-0.34, 0.56, 0.00)`, `HERO_EYES_WORLD = (-0.28, 0.48, 1.48)`, `HERO_HEAD_CENTER = (-0.28, 0.54, 1.49)`, `HERO_CROWN_Z = 1.62 m` (strictly `NDC Y <= 0.88`).

---

## 5. Exact Collinear Act-1 Coordinates & Zero-Gap Bullet-Cam DNA
- **Shared Bore-Axis Constants (`<= 1 mm` ray error, `0` cut smear):**
  - `Z_BENCH = 0.880 m` · `Z_LINE = 1.125 m` · `Y_MUZZLE = -1.250 m` · `Y_GUN_REAR = -1.433 m` · `Y_BULLET_CHAMBER = -1.275 m`
  - `GLOCK_ROOT_POS = (0.000, -1.327, 1.077)` · `GLOCK_ROOT_ROT_Z_DEG = +90.0°` · `BRAND_POS = (0.0093, -1.321, 1.1245)` (`|NDC X| <= 0.82`)
  - **Act-1 Ray (`P_muzzle → P_wall → P_exit`):** `(0.000, -1.250, 1.125)` → Single 2-stud wall front `(0.000, -0.008, 1.125)` → back `(0.000, +0.008, 1.125)` → exit `(0.000, +0.340, 1.125)` (strictly collinear `d = (0, +1, 0)`; if Beat 1B pitches onto an offset prop, solve via `p20_v6_act1_ray._solve_pitched_glock_ray()` + `CONSTANT` horizontal reset before Shot 2).
  - **Act-3/5 Thick Wall Coordinates:** `Y_WALL_FRONT = -0.088 m` · `Y_WALL_BACK = +0.088 m` (`176 mm` / `~7 in`) · `Y_BULLET_STOP = +0.068 m` (`156 mm` penetration, `20 mm` unbroken rear bricks).
- **Zero-Gap Bullet-Cam (`S3-01` V38 DNA):** `f1..12` (`0.20s`, speech-free `0.00..0.48s`) 0ms Glock fire + spring recoil + brass eject → `f12..22` (`10f` whip-blend) → `f22..impact` locked rear-3/4 Hero Bullet-Cam (`d(cam-bullet)/df == 0`, 144-seg 3-groove copper FMJ at `1.38×`, `NDC X ≈ -0.22`, target LEGO wall looming in bokeh); identical `10f` whip-chase on Shot 2.

---

## 6. Dead-Center V7 3D Forehead Bullet-Hole Shock Climax & QA Locks
- **Zero-Filler Direct-Cut Shock Climax (`1.4–2.0s` kinetic payoff):** Immediately after the `~14`-stud wall stops the 9mm dead (`300 ms` `0.00000` digital BGM silence), hero cheekily holds up **one loose 2×4 red LEGO brick** in front of his face as a "pocket shield" — direct shock cut as a 9mm shatters the lone brick and punches dead-center through his forehead.
- **V7 Technical Spec (`src/studio_v7_headhole.py`):**
  - `compute_forehead_raycast()` anchors a **64-seg 3D see-through forehead tunnel (`ched`)** + organic noise-feathered skin/scalp/hair cutout (`hole_radius_m = 0.0092 m`) rigidly to the posed `head` bone.
  - **Centered Straight-Back Recoil** (zero sideways slump off frame edge), adaptive `38..68 mm` close-up raycast clamp (`motion_blur_position = 'START'`), capped `18 W` impact flash (zero face whiteout), fine red-ABS + brass micro-sparks & curling smoke while keeping the intact thick wall / shattered red brick visible in frame.
  - **End-Frame Safety:** All payoff props & climax tunnel remain visible through `TOTAL_FRAMES + 5` (zero inclusive-last-frame pop).
