# S3-27 — Can a Giant Rubber Band Ball Stop a Bullet? — Design Blueprint (V7 Studio)

- **Slug / SSOT:** `can-rubber-band-ball-stop-bullet` · `src/p27_contract.py` (`60 fps`, `1416f` = `23.60s`, `1080×1920` / 4K60 `2160×3840`)
- **Pipeline:** Blender 5.3.0 Cycles OptiX + `AgX - Punchy` · `GOYAL S MO` in-world 3D branding only (zero 2D overlays, zero floating plaques)
- **Hero Masters:** `assets/goyal_zev_glock_master.blend` (`load_goyal_glock()`) · `assets/goyal_hero_master.blend` (197 bones, 20 FACS)

## 1. Verified Dimensions & Ballistic Physics
- **Small Rubber Band Ball (Act 1 Failure):** `90 mm` diameter (`R = 0.045 m`, `~0.53 lb` / `240 g`, `~250` stretched `#33/#64` natural rubber bands). Shallow `45 mm` radial wall cannot absorb `483 J`; `9×19mm 115gr FMJ` (`9.02×15.5 mm`, `360 m/s`, `~85,000 RPM` spin) slices through outer pre-stretched loops, releasing hoop tension that **violently splits the small ball clean open** as the slug blasts straight out the back.
- **Giant Compressed Rubber Band Ball (Act 3–5 Stop):** `300 mm` (`12 in`, `R = 0.150 m`) multi-color ball weighing **`~18 lbs` (`8.16 kg`)**, built from `~5,800` tightly wound vulcanized natural latex bands (`cis-1,4-polyisoprene`, `0.93 g/cm³`, tensile `20–30 MPa`, `600–800%` elongation, dry rubber-on-copper kinetic friction `mu = 1.0–1.5+`, Shore A `40`).
- **Trap Mechanism (Money-Shot Science):** As the spinning 9mm burrows inward, **thousands of pre-stretched concentric elastic layers snap in rapid cascade and whip violently backward** into curled ribbons (`40–60 m/s` recoil). Radial compression pinches the tunnel shut while the `85,000 RPM` rifled copper jacket snags broken elastic strands, **wrapping and choking/tangling the slug** under extreme rubber-on-copper friction + viscoelastic drag until it stops dead at **`205 mm` depth** (`95 mm` uncut rubber margin to back skin).

## 2. Exact World Coordinates & Collinear Act-1 Ray (`p20_v6_act1_ray.py`)
- **Ground & Bench Plane:** Studio floor `Z = 0.000 m`; matte birch workbench top `Z_BENCH = 0.880 m` (`X: -0.92..+0.92`, `Y: -1.52..+0.44`); room enclosure `X: ±2.40, Y: -2.50..+2.20, Z: 0.00..2.90 m`.
- **Ballistic Bore Axis (`<= 0.1 mm` radial error, `0` cut smear):** Strictly horizontal collinear ray along `X = 0.000, Z_LINE = 1.120 m`, direction `d = (0, +1, 0)`.
  - **Glock 9mm (`GOYAL S MO` slide):** `Y_MUZZLE = -1.180 m`, `GLOCK_ROOT_POS = (0.0, -1.257, 1.072)`, `GLOCK_ROOT_ROT_Z_DEG = 90.0`, Ransom-Rest cradle hinge `(-0.080, 0.0, -0.104)` local; `BRAND_POS = (0.0093, -1.251, 1.1195)`.
  - **Small 90 mm Ball (Act 1):** Center `P_SMALL = (0.0, 0.000, 1.120)` on steel cradle riser pin (`Z = 0.880..1.075`); entry `Y = -0.045`, exit `Y = +0.045`, top `Z = 1.165`.
  - **Giant 300 mm Ball (Act 3–5):** Center `P_GIANT = (0.0, 0.000, 1.120)` seated flush inside `90 mm`-tall steel V-clamp cradle (`Z = 0.880..0.970`); entry `Y = -0.150`, rear `Y = +0.150`, top `Z = 1.270`, **bullet dead-stop `Y_BULLET_STOP = +0.055 m`**.
  - **Hero Standing Landmark:** `HERO_ROOT_POS = (0.0, 0.760, 0.0)` facing `-Y` (`320 mm` behind bench rear edge); `HERO_EYES = (0.0, 0.680, 1.500)` (`+230 mm` clear above giant ball), `HERO_FOREHEAD = (0.0, 0.655, 1.535)`, `HERO_CROWN_Z = 1.635`.
- **Zero-Gap Bullet-Cam DNA (`studio_bullet_cinema.py`):** `f1..12` Glock fire + spring recoil `k1` + brass eject → `f12..22` (`10f` whip-blend) → `f22..168` locked rear-3/4 Bullet-Cam chase (`d(cam-bullet)/df == 0`, 144-seg 3-groove ribbed golden-copper hero bullet `1.38×` open flight / `1.00×` cutaway at `NDC X ~ -0.22`, `LayerWeight(Facing)^3.8` subtle trailing slipstream). Same `10f` whip-chase on Shot 2.

## 3. Bright Colorful Maker Studio Set, Lighting & CC0 Assets
- **Lighting Mode (Mode C Bright Maker Studio):** 4K `.exr` HDRI **`brown_photostudio_02_4k.exr`** (`cc0_assets.apply_hdri_world`, bright sky gated off direct background); **`3200K` warm softbox key** (front-left `42°`, flagged `AREA`, `visible_glossy=False` on matte wood) vs **`6400K` cool edge rim** (rear-right); constant Glock glossy `SpecStrip` + 3 light-linked bullet rims; off-axis **10:30 Eyes-Only pinpoint catchlight** (`95W, 0.032 m`). Hero & Glock stay crisply lit post-flash.
- **Set Props (Real CC0 / Master Only — ZERO Boxy `bmesh`):**
  - Matte birch workbench (`Poly Haven` `wooden_table_02` + 2K/4K birch wood PBR `box_projection=True, box_blend=0.25`, `Rough 0.58`).
  - Heavy steel clamp cradle (`Poly Haven` `bench_vice_01` chassis + machined beveled steel V-jaws with rubber grip pads, bolted flush at `Z = 0.880 m`, zero float).
  - Maker bench dressing: scattered colorful loose rubber bands (`tan/red/blue/yellow/green`, `>= 32`-seg flat-loop splines lying flat on `Z = 0.881 m`), pegboard wall, storage bins & studio task lamp (`desk_lamp_arm_01`) softly defocused in `f/2.0` 6-blade bokeh.

## 4. Photoreal Stretched Latex-Rubber PBR & Braided Torus-Band Shell
- **Outer Shell Geometry (ZERO Smooth Painted Sphere):** Dense core sphere wrapped with `>= 180` overlapping, randomly tilted **64-seg beveled flat-ribbon torus bands** (`3.5–6.5 mm` wide × `1.2 mm` thick, `Solidify + Bevel`, subtle radial overlap & tension pinching so silhouette reads unmistakably as real stretched rubber bands).
- **Matte Stretched Latex-Rubber Shader (Local-Space `TexCoord.Object`):**
  - `Principled BSDF`: **`Diffuse Roughness = 0.72`**, **`Roughness = 0.68`** (±`0.07` multi-scale Noise/Voronoi chalky micro-dust), **`Sheen Weight = 0.18`** (`Sheen Roughness = 0.62`, soft powdered-latex rim), `IOR = 1.52`, `Subsurface Weight = 0.08` (`Radius = (0.8, 0.5, 0.3)`), micro-stretch anisotropy & vulcanized molding seam `Bump(distance=0.00035 m)`.
  - **5-Color Band Palette (sRGB → Linear):** Natural Crepe Tan (`#C8A878`), Crimson Red (`#C9332B`), Cobalt Blue (`#2668B8`), Golden Yellow (`#E0B424`), Kelly Green (`#2E8A4E`), slightly pale-desaturated along stretched apex edges via `LayerWeight` + `Noise`.

## 5. 100% Solid Physical Half-Section Cutaway (`p21_v7_teardown.py` V7 Standard)
- **Zero Translucent X-Ray:** On cutaway beats (`f715..1068`), apply a crisp binary local-space **`+X > +0.002 m` physical half-section plane cut** cleanly slicing the giant `300 mm` ball into a solid dense cross-section (matching exterior latex PBR 1:1 on beveled cut strata, zero empty dark voids or ghost slivers).
- **Layered Elastic Mechanics Inside Cutaway:** `24` tightly packed concentric multi-color cross-section rings + `120+` animated **snapping curled elastic ribbons** (`Bezier` spline-ribbons with `1.0×` cross-section thickness) that progressively sever at the bullet nose, **whip violently backward into tight spiral curls**, and physically wrap/tangle around the spinning ribbed 9mm copper jacket as it decelerates to a dead stop at `Y = +0.055 m`.
- **Calibrated Macro Cavity Lighting:** Strictly **`1.8W` warm cavity key** + **`1.6W` cool rim fill** light-linked to cutaway strata & hero bullet (eliminates `+4 EV` macro wash while keeping rubber ridges and copper grooves razor-crisp).

## 6. Hero Character (`tousled_blonde`), Acting & V7 3D Forehead Hole Shock Climax
- **Archetype #4 (`tousled_blonde` on `assets/goyal_hero_master.blend`):** Non-destructive GN tousled wave (`Scale=16, Amp=4.2 mm * Intercept`), `Melanin 0.26–0.38` (sunlit tips `-0.08`), light `0.65×` stubble, `warm_grade_mpfb_skin` (`Gamma 1.16 -> HueSat 0.495/1.16/0.84`), pure jet-black pupil bypass (`Diffuse 0,0,0`, inner `Spec 0.02`, outer cornea `Blend <= 0.06`).
- **Wardrobe & Rig Hygiene:** **Burnt-orange casual cotton shirt** (`linear (0.48, 0.14, 0.025)`, 2K fabric weave PBR `Rough 0.84, Sheen 0.42`, hybrid collar clearance + `Solidify(+0.85)` after `ARMATURE`, natural rolled-forearm folds); `force_rigify_fk_arms()`, `55–65%` `lowerarm02` twist sharing, 3D SDF finger wrap (`>= 3` fingertips within `5 mm`), `CheekSquint = 0.0, EyeWide = 0.22` on grins, `jaw <= 14°`, continuous somatic breathing/blinks (zero `> 2.0s` statue freeze).
- **V7 Dead-Center 3D Forehead Bullet-Hole Shock Climax (`studio_v7_headhole.py`):**
  - Zero-filler direct cut (`f1242..1416`, `2.9s` relief-to-shock): hero smugly holds up the rubber-tangled stopped 9mm beside the intact giant ball (both preserved inside safe NDC `|X| <= 0.82, Y >= -0.50`) → `f1344` surprise off-axis follow-up/ricochet strikes dead-center forehead!
  - `V7_HeadHole_Axis` rigidly bone-parented to `head` (`<= 0.001 mm` slip), 64-seg 3D see-through forehead tunnel + organic noise-feathered entry/exit cutout, **centered straight-back recoil** (NEVER sideways slump off frame edge), raycast-clamped `42..64 mm` close-up (`motion_blur_position = 'START'`), `18W` muzzle flash (zero face whiteout), fine sparks + curling smoke, and inclusive `TOTAL_FRAMES + 5` visibility keys (`0` last-frame pop).

## 7. 10-Beat 9:16 Shot Sheet (`60 fps`, `1416f = 23.60s`), Audio & QA Gates
| Beat | Frames | Action & Camera (`sensor_fit=VERTICAL`, `f/1.8–2.4`, `shutter=0.45`) |
|---|---|---|
| `1A_GLOCK_WHIP` | `1–78` | `0.00–0.46s` speech-free 0ms Glock fire (`f2`) → `f12..22` whip → rear-3/4 Bullet-Cam (`85mm`) |
| `1B_SMALL_BALL_SPLIT` | `79–246` | Collinear `90 mm` ball hit (`f138`): bands snap & violently split small ball open; slug blasts out |
| `2_SNAP_WHIP_MACRO` | `247–396` | `0.28 m` orbital macro across split halves & violently recoiling curled elastic bands (`100mm`) |
| `3A_REWIND_BANK` | `397–474` | Coaxial time-rewind with `-4.5°` banked camera roll snapping rubber bands & bullet back to muzzle |
| `3B_GIANT_BALL_DROP` | `475–636` | Hero drops massive `300 mm / 18 lb` multi-color ball into steel cradle (`f548` damped spring thud) |
| `4A_SHOT2_BULLET_CAM` | `637–714` | `shot2_fire = f644` → `10f` whip-blend → locked rear-3/4 Bullet-Cam toward looming giant ball |
| `4B_SOLID_CUTAWAY_SNAP` | `715–912` | **100% solid half-section cutaway (`1.8W/1.6W`)**: concentric layers snap & whip violently backward |
| `5_CHOKE_DEAD_STOP` | `913–1140` | Curled elastic ribbons tangle/choke spinning slug via rubber-copper friction → **`300ms` silence** → stop (`f1098`) |
| `6A_SMUG_REVEAL` | `1141–1343` | Hero pulls tangled slug from intact giant ball & smirks at camera (payoff prop locked in safe NDC) |
| `6B_V7_HEADSHOT_SHOCK` | `1344–1416` | Dead-center V7 3D forehead bullet hole (`f1344..1348`), straight-back recoil, curling smoke (`TOTAL_FRAMES+5` safe) |

- **Audio & Subs:** `en-US-BrianNeural` VO (`55–80w`, `15/15` script gate) + 100% real CC0 Foley (`0` synth violations; snapped elastic whips + thuds) + Mixkit Pro BGM (`studio_pro_bgm.py`, `0.00000` silence floor + `300 ms` silence `f1086..1104`) → `-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `VO >= +6 dB`; `1–4w` sentence-case subs at `Y = 1510 px` (dropped `1.0s` early on shock finale).
- **Pre-Render & QA Gates:** `compileall` + `<= 350L/file` + `verify_framing.py` (`100% PASS`) + `<1s` P1–P5 probes (collinear `<= 1 mm`, wrist ROM, SDF grip, pupil bypass, post-flash key) → Dual Modal QA + AWS 720p30/4K60 + `qa_full_video_5s.py` (`0×P0 / 0×P1`) + CloudFront `EIW3WIOCAI1UN` invalidation wait.
