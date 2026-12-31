# S3-31 — How Many Bricks Stop a Bullet? — V7 Design Blueprint

- **Slug / Format:** `how-many-bricks-stop-bullet` | `9:16` (`1080×1920` QA / `2160×3840 @ 60 fps` 4K, `~22.0s / 1320f`)
- **Core Stack:** Blender `5.3.0` Cycles OptiX (`AgX - Medium High Contrast`), `GOYAL S MO` Glock 9mm (`assets/goyal_zev_glock_master.blend`), `assets/goyal_hero_master.blend` (`veteran_salt_pepper`), `studio_bullet_cinema.py`, `studio_v7_headhole.py`, Mixkit Pro BGM (`0.00000` noise floor) + 100% CC0 Foley.

## 1. Verified Dimensions & Ballistic Physics (Action-Movie Cover Myth)
- **Projectile:** `9×19mm` `115 gr` (`7.45 g`) FMJ copper-jacketed lead (`9.02 × 15.5 mm`, `355 m/s`, `~470 J`), 144-seg 3-groove ribbed hero bullet (`1.38×` open flight → `1.00×` inside masonry cutaway).
- **Hollow CMU Cinderblock (ASTM C90 Nominal 16×8×8"):** **`390 × 190 × 190 mm`** (`X × Y × Z`), twin hollow air cores (`~130 × 126 mm`) framed by **`32 mm`** thin porous concrete face shells & webs (`~14 MPa` compressive, brittle `~1.8 MPa` tensile).
  - **Failure Mechanism:** Action-movie cover myth fails instantly. The 9mm stress wave reflects off the hollow air cavity behind the front `32 mm` web, shattering the thin face shell violently, blasting sharp secondary concrete spall across the void, and punching/cracking through the rear `32 mm` web.
- **Solid Red Clay Brick (Fired Structural Standard):** **`215 × 102 × 65 mm`** (`X × Y × Z`, zero frog/cores, `~35 MPa` compressive). Stacked **2 bricks deep along `+Y` (`2 × 102 = 204 mm`, zero air gap)** × 3 courses high (`195 mm` tall) on steel range stand.
  - **Stop Mechanism:** Brick #1 (`0–102 mm`) absorbs supersonic shock via a widening `~38°` Hertzian shear-fracture cone, pulverizing kiln-fired clay into dense abrasive terracotta dust that blunts/mushrooms the copper nose and strips `~68%` energy. Continuous unvented Brick #2 (`102–204 mm`) grinds down the widened slug via internal crumb-energy & friction, trapping it **dead inside Brick #2 at `~168 mm` total depth (`66 mm` into Brick #2)**; rear face bulges/hairline-cracks unbreached.

## 2. Sunlit Masonry Test Yard Set & Lighting (Mode C)
- **HDRI & Color Management:** `kloppenheim_06_puresky_4k.exr` (`cc0_assets.apply_hdri_world`, strength `0.85`), **`AgX - Medium High Contrast`**, `exposure = 0.0`, `compositor_device = 'CPU'` (clamped Fog Glow + subtle 35mm Halation + 3D grain; zero grey volume haze blobs).
- **Key / Fill Rig:** **`3800K`** warm afternoon sun (`1.0°` angular size, `22°` elevation raking masonry pits & dust plumes) + **`6500K`** cool sky fill (`AREA`, `visible_glossy=False, visible_transmission=False`) + constant Glock glossy `SpecStrip` & 3 light-linked bullet rims (keeps polymer & brass legible post-flash).
- **Environment Dressing:** Compacted dusty gravel test pad (`Z = 0.000 m`, `sandy_gravel_02` / `gravel_concrete_03` 2K/4K PBR), heavy welded dark-steel range stand (`Z_STAND = 1.050 m`, threaded top clamp bars, grounded `±0 mm`), stacked wooden pallets of weathered red bricks & spare cinderblocks in deep bokeh (`Y = +1.9..+4.2 m, X = ±1.4..±2.6 m`), timber/corrugated range bays.

## 3. Photoreal Masonry & Hero Materials (`box_projection=True`, Local-Space Shaders)
- **Coarse Pitted Terracotta Red Clay Brick:** 2K/4K brick PBR (`red_brick_03` / `Bricks105`), **`Diffuse Roughness = 0.88`, `Roughness = 0.84`** (`0.80–0.90` map), multi-scale **`Voronoi(Scale=85, 240)` pitting pores + `Noise(Scale=18, 95)` grit → Bump (`0.0018m` / `0.0005m`)**, subtle grey-tan mortar dust (`Pointiness` masked by high-contrast noise). Fractured core: raw burnt-orange clay (`lin 0.38, 0.085, 0.032`, `Rough 0.92`).
- **Porous Gray Cinderblock Concrete:** Coarse cement aggregate (`lin 0.20, 0.20, 0.195`, `Diffuse Roughness = 0.90, Roughness = 0.89`), dual-scale porous `Voronoi(Scale=120, 320)` cavities + powdery pale-grey fractured spall edges.
- **Hero Gun & Slug:** Locked `goyal_zev_glock_master.blend` (`GOYAL S MO` slide, VDI-30 polymer `lin 0.012`), golden-copper FMJ with mushroomed/grooved stop-variant mesh inside Brick #2.

## 4. 100% Solid Physical Half-Section Masonry Cutaway (V7 Standard — 0% X-Ray)
- **Geometry & Clip (`p21_v7_teardown.py` pattern):** Zero translucent X-ray shells. Binary local-space CNC/masonry half-section (`+X > +0.002 m` removed ONLY during cutaway beat) capped with opaque beveled raw terracotta cross-section geometry (zero pitch-black interior voids).
- **Internal Mechanics Shown:** Branching radial `38°` shear-cone crack planes spanning Brick #1 into Brick #2, compacted crushed-brick plug ahead of the deformed copper slug locked dead at `Y = +0.588 m` (`168 mm` depth), and feathered volumetric terracotta dust plumes (`abs(dot(N,I))^2.1 * domain_warped_noise`, `shadow_bypass`).
- **Calibrated Cavity Lights:** Light-linked **`1.8W`** warm terracotta key (`3600K`) + **`1.6W`** specular copper/crack rim (`5800K`) — crisp micro-relief with zero `+4 EV` overexposure wash.

## 5. Hero Character (`veteran_salt_pepper`) & Acting Arc
- **Archetype (`studio_v5_character.py`):** Pre-baked `goyal_hero_master.blend` with `veteran_salt_pepper` (`mel 0.68..0.78, red 0.14, 22% silver strands`, GN cropped hair, `1.5–2.0 mm` salt-and-pepper stubble, skin follicle `0.38`, jet-black velvet pupil bypass + 10:30 pinpoint eyes-only catchlight, `warm_grade_mpfb_skin`).
- **Wardrobe:** Loose UV **dusty tan canvas shirt** (`lin 0.24, 0.175, 0.105`, `Rough 0.86..0.93, Sheen 0.42`, terracotta dust smudges on chest/cuffs, hybrid collar clearance) over dark tee, charcoal work pants & gravel-dusted boots (`P4` grounding `±0 mm`).
- **Performance:** Eye-led cascading reactions (no `>2s` freeze): skeptical squint crouched behind cinderblock → sharp flinch on concrete spall blast → confident smirk peeking over intact 2-brick stack → instant wide-eye shock on climax shot.

## 6. Exact Collinear Act-1 Coordinates & Beat Architecture (`<= 1 mm` Ray Alignment)
| Element | Exact World Coordinates (`m`) | Alignment / Constraints |
|---|---|---|
| Ground / Stand Top | `Z_GROUND = 0.000`, `Z_STAND = 1.050` | Steel stand + clamp grounded flush on gravel pad |
| Glock Root / Muzzle | Root `(0.000, -1.427, 1.097)` (`RotZ +90°`); **`P_muzzle (0.000, -1.350, 1.145)`** | Horizontal collinear bore `+Y (0, 1, 0)`, **`<= 0.1 mm` ray error** (`p20_v6_act1_ray.py`) |
| Cinderblock (Act 1) | `X ∈ [-0.195, +0.195]`, `Y ∈ [0.420, 0.610]`, `Z ∈ [1.050, 1.240]` | Front `32 mm` web `Y=0.420..0.452`; rear web `Y=0.578..0.610`; hit `(0, 0.420, 1.145)` |
| 2-Brick Stack (Act 2–3) | `X ∈ [-0.1075, +0.1075]`, `Y ∈ [0.420, 0.624]`, `Z ∈ [1.050, 1.245]` | Brick #1 `0.420..0.522`; Brick #2 `0.522..0.624`; **Dead Stop `(0.000, 0.588, 1.145)`** (`168 mm`) |
| Hero Stand/Peek | Pelvis `Y = 1.180`; Act-1 duck `(0, 1.040, 1.145)`; Act-4 peek **Eyes `(0, 1.030, 1.355)`**, **Forehead `(0, 1.015, 1.405)`** | Eyes peek `110 mm` above brick top (`Z=1.245`); crown `NDC Y <= 0.88` |

- **Act 1 (`0–5s`, 0ms Gunfire → Whip Bullet-Cam → Cinderblock Spall):** `f1..12` live Glock fire + spring kick + brass eject → `f12..22` `10f` whip-blend → `f22+` locked rear-3/4 Bullet-Cam (`d(cam-bullet)/df == 0`, `0` cut smear) → front `32 mm` web violently shatters spraying concrete spall through hollow core & rear web.
- **Act 2 (`5–11s`, Banked Rewind → 2-Brick Stack Shot):** `-4.5°` banked rewind swaps shattered CMU for 2 clamped solid red clay bricks (`204 mm`); Shot 2 `10f` whip Bullet-Cam drives 9mm into Brick #1 face.
- **Act 3 (`11–18s`, Solid Half-Section Cutaway):** 100% solid physical half-section reveal (`1.8W/1.6W` cavity lights) showing internal `38°` shear-cone fractures, terracotta dust plumes, and deformed copper slug stopping dead inside Brick #2 (`Y = 0.588 m`) after `300 ms` digital BGM silence pivot.
- **Act 4 (`18–22s`, Dead-Center V7 3D Forehead Bullet-Hole Shock Climax):** Hero pops up smugly *above* the `Z = 1.245 m` brick wall to inspect the intact back of Brick #2 → pitched surprise shot (`θ_climax = +6.25°` via Ransom-Rest solver) punches dead-center through exposed forehead (`src/studio_v7_headhole.py`: bone-locked `<= 0.001 mm` 64-seg 3D see-through tunnel `V7_HeadHole_Tube`, organic noise-feathered cutout, **centered straight-back recoil** with zero edge clip, raycast-clamped `38..68 mm` close-up, `motion_blur_position='START'`, `18W` flash, fine sparks & curling forehead smoke while intact Brick #2 stays clear above subtitles; exit/drop keys at `TOTAL_FRAMES + 5`).
