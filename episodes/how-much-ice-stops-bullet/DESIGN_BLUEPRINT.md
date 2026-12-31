# S3-22 — "How Thick Does Ice Need to Be to Stop a Bullet?" — Design Blueprint

- **Slug:** `how-much-ice-stops-bullet` · **Format:** `9:16` (`1080×1920` QA / `2160×3840 @ 60 fps` 4K60), `Blender 5.3.0` Cycles OptiX + `AgX - Punchy`
- **Studio Masters:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` 9mm) · `assets/goyal_hero_master.blend` · `src/studio_v7_headhole.py`

## 1. Verified Ballistic & Cryo-Ice Physics
- **Projectile:** `9×19mm Parabellum 115 gr FMJ` (`7.45 g`, `9.02 mm` dia., `360 m/s` / `1,180 fps`, `483 J`) from `GOYAL S MO` ZEV/TTI Glock 9mm (144-seg 3-groove ribbed copper-gold FMJ, `1.38×` open flight, `1.00×` cutaway).
- **Clear Freshwater Ice (`-10 °C`, slow-frozen):** Density `ρ = 917 kg/m³`, `IOR = 1.309` (`589 nm`), Young's modulus `E = 9.1 GPa`, P-wave speed `c_p ≈ 3,840 m/s` (`10.6×` bullet speed — stress waves outrun the slug).
- **Brittle Failure vs. Pressure-Melt Arrest:** Compressive strength `σ_c ≈ 6.0 MPa`, tensile strength `σ_u ≈ 1.0 MPa`, fracture toughness `K_Ic = 0.12 MPa·m^0.5` (`~6×` more brittle than glass). Nose impact (`100–300 MPa`) depresses melting point (`-0.0074 °C/atm`, regelation), crushing contact ice into a high-drag pulverized wet-snow/ice-flour plug ahead of the nose while radial tensile cracks bleed energy laterally.
- **Verified Penetration Benchmarks (Live-Range 9mm FMJ Tests & US Army `FM 5-15` Ice Cover Ratios):**
  - **`6 in` (`152.4 mm`) clear slab:** **FAILS.** Bullet shatters entry crater, blows out a rear tensile spall cone, and exits lethal (`~250 m/s` retained).
  - **`12 in` (`304.8 mm`) slab:** **FAILS / splits** via deep radial cleavage and back-face spall blowout.
  - **`24 in` (`609.6 mm`) solid clear block:** **STOPS 9mm FMJ DEAD** at **`17.5 in` (`445 mm`)** (range `15–19 in`), leaving `6.5 in` (`165 mm`) intact rear ice. *(Rifle 5.56/7.62 requires `>= 36–40 in` per `FM 5-15`.)*

## 2. Geometry Dimensions & Exact Collinear Act-1 Coordinates
- **Stainless Cryo-Test Table:** Brushed 304 steel bench `0.850 m (X) × 2.000 m (Y: -1.450..+0.550) × 0.880 m (Z_BENCH)`, `3 mm` frost-rimmed bevels, condensate drip tray (`4 mm` lip), bolted steel twin-rail clamping vise seated flush at `Z = 0.880 m` (zero floating gaps).
- **Act 1 Target — `6-inch` Clear Ice Slab:** `0.260 m (W, X) × 0.1524 m (D, Y = 6.0 in) × 0.260 m (H, Z)`, `2 mm` melted-edge bevels; held two-handed by hero on the Act-1 bore ray (`Y ∈ [+0.2738, +0.4262]`).
- **Act 2/3 Target — `24-inch` Solid Clear Ice Block:** `0.300 m (W, X) × 0.6096 m (D, Y = 24.0 in) × 0.300 m (H, Z)` clamped horizontally along `+Y` (`Y ∈ [-0.1500, +0.4596]`, center `(0.000, +0.1548, 1.125)`, bottom at `Z = 0.975 m` seated in `95 mm` neoprene-lined steel cryo-cradle bolted to `Z_BENCH = 0.880 m`; bullet dead-stop at `Y_STOP = +0.2950 m`, `445 mm` depth).
- **Exact Act-1 Collinear Ray (`<= 0.5 mm` error, `p20_v6_act1_ray.py` hinge pitch `+11.31°`, slope `dz/dy = +0.2000`, `X = 0.000`):**
  | Anchor Point | World `(X, Y, Z)` (m) | Verification & Role |
  | :--- | :---: | :--- |
  | **Glock Muzzle (`P_muzzle_act1`)** | `(0.000, -1.2500, 1.1750)` | Ransom-Rest hinge `_HINGE_LOC=(-0.080,0,-0.104)` pitched `+11.31°` |
  | **6" Slab Entry (`P_ice6_front`)** | `(0.000, +0.2738, 1.4798)` | `1.554 m` open flight (`f1..12` fire → `f12..22` whip → Bullet-Cam) |
  | **6" Slab Center (`P_ice6_ctr`)** | `(0.000, +0.3500, 1.4950)` | Exact geometric center (`Z = 1.175 + 0.2*(0.350+1.250) = 1.4950`) |
  | **6" Slab Exit (`P_ice6_exit`)** | `(0.000, +0.4262, 1.5102)` | Rear spall blowout cone (`330 mm` air gap to hero glabella) |
  | **Hero Forehead (`P_forehead`)** | `(0.000, +0.7500, 1.5750)` | Exact collinear glabella target (`HERO_ROOT=(0.000, +0.860, 0.000)`) |
- **Act 2/3 Horizontal Reset (`CONSTANT` keyframe):** Glock snaps horizontal to `GLOCK_ROOT_POS = (0.000, -1.327, 1.077)`, `Y_MUZZLE = -1.250 m`, `Z_LINE = 1.125 m` aligned collinearly through the clamped `24-inch` ice block axis.

## 3. Arctic Cryo-Lab Architectural Set & Lighting
- **4K `.exr` HDRI IBL:** `hospital_room_2_4k.exr` (`cc0_assets.apply_hdri_world`, `LightPath.Is Camera Ray` gated) driving razor-sharp speculars on ice facets, Glock slide, and brushed stainless cryo hardware.
- **Motivated Contrast Lighting (`3.5:1`–`5:1`):** Cool **`6500K`** overhead cryo-lab softboxes + icy rim key vs. warm **`3200K`** articulated workbench task spot (separates warm hero skin & copper bullet from glacial cyan-steel backdrop); constant Glock `SpecStrip` glossy light-link so post-flash frames never black out; Eyes-Only 10:30 pinpoint catchlight (`95W`, `0.032 m`, `LL_V5_EyesOnly`).
- **Architectural Set Dressing (`studio_arch_kit.py`, 2K/4K CC0 PBR, `box_projection=True`):**
  - **Rear Wall (`Y = +2.35 m`):** Walk-in insulated stainless cryo-freezer door (`-20 °C` panel bevels, magnetic rubber gasket, chrome cam-latch, frosted porthole) + wall-mounted cryo temperature/pressure dial gauge (`-10 °C` needle, stainless capillary tubing).
  - **Side/Perimeter Walls:** Brushed insulated lab wall panels (`metal_plate` / painted architectural sheet), recessed duplex electrical outlets (`Z = 0.35 m` & bench-splash `Z = 1.05 m`), stainless kickplate baseboards (`0.12 m` H), overhead insulated coolant conduit, epoxy lab floor tiles (`large_floor_tiles_02`), subtle frost condensation rime along bench edges & vise jaws.

## 4. Blender 5.3 PBR Ice Shader & Solid Fracture-Cone Cutaway
- **Clear Optical Ice Shader (`cycles.transparent_max_bounces = 24`, `transmission_bounces = 16`):**
  - `Principled BSDF`: `IOR = 1.309`, `Transmission Weight = 0.96`, `Roughness = 0.04` (subtle frost noise modulation `0.03..0.08`), `Coat Weight = 0.25`, `Coat Roughness = 0.02` (cold melt sheen), `LightPath.Is Shadow Ray -> Transparent BSDF` bypass (prevents dark TIR shadow crush).
  - **Beer-Lambert Volume Absorption:** `ShaderNodeVolumeAbsorption`, arctic-blue linear `(0.84, 0.95, 1.00)`, `Density = 0.95` (6-inch slab stays glass-clear; 24-inch block deepens naturally into glacier cyan-blue).
  - **Internal Inclusions (`TexCoord.Object` local-space):** Vertical elongated micro-bubble columns (`Voronoi` stretched `Z=0.18`) + thin internal crystal cleavage planes catching specular glints.
- **100% Opaque/Solid Fracture-Cone Physical Cutaway (V7 Solid CNC Rule — ZERO translucent X-ray shell):**
  - Binary local-space CNC half-section (`+X > +0.002 m` removed ONLY during macro cutaway beats, `p21_v7_teardown.py` pattern) with beveled `1.5 mm` cut edges and 100% physically filled internals:
  - **Pressure-Melt Snow Plug:** Dense compacted granular snow cone encapsulating the mushrooming 9mm nose (`BaseColor (0.90, 0.95, 0.99)`, `Roughness = 0.78`, `SSS = 0.45`, high-freq Voronoi micro-bump — zero black interior void).
  - **Radial Crystal Spiderweb Cracks:** Multi-tier faceted wedge stress fins fanning 360° from the crushed tunnel wall (`IOR = 1.309`, bright Fresnel edge glint).
  - **Flying Crystal Shards & Frost Plume:** Rigid/Voronoi faceted angular ice prisms (zero smooth spheres/paper strips) erupting from entry/exit spall cones + feathered local-space frost-mist spray (`abs(dot(N,I))^2.1`, `shadow_bypass`).
  - **Calibrated Macro Cavity Lights:** **`1.8W`** cool key (`6200K`) + **`1.6W`** glacier-blue rim (`7500K`) light-linked strictly to cutaway cavity & 3 bullet glossy rims (kills `+4 EV` overexposure wash).

## 5. Hero Character (`clean_espresso`), Acting & V7 Shock Climax
- **Casting (`studio_v5_character.py` on `assets/goyal_hero_master.blend`):** Archetype **`clean_shaven_espresso`** (`Mel 0.78–0.85`, `Red 0.22`, `Rough 0.34–0.44`, BabyHair ON, Stubble OFF, pure jet-black pupil bypass, warm `Random Walk (Skin)` SSS).
- **Wardrobe:** **Navy thermal henley** (`sleep_henley` thermal waffle-knit shader, linear `(0.028, 0.044, 0.072)`, `Rough 0.84–0.92`, `Sheen 0.52`, hybrid collar `r=72mm -> 58mm`, lifted inner-shirt `Backfacing`) + dark indigo work jeans & espresso leather boots.
- **Performance & Grips:** Two-handed SDF zero-penetration grip cradling the cold 6-inch slab (`lowerarm02` forearm twist sharing, zero broken wrists), eye-led flinch/startle cascade (`CheekSquint=0`, `EyeWide=0.22`), somatic blinks (`3f/5f`), jaw `<= 14°`, crown `NDC Y <= 0.88`, deadpan smirk holding the arrested `24-inch` block / thawed slab before climax.
- **Dead-Center V7 3D Forehead Bullet-Hole Shock Climax (`src/studio_v7_headhole.py`):**
  - Zero-filler direct-cut finale (`1.5–1.8s` straight to kinetic shock payoff; zero 4s dead air).
  - 64-seg bone-locked 3D see-through forehead tunnel (`V7_HeadHole_Axis` / `ched`, `parent_bone = "head"`, `<= 0.001 mm` rigid slip, organic noise-feathered skin/hair cutout).
  - **Centered straight-back head/torso recoil** (zero sideways slump off frame), adaptive `38–68 mm` raycast-clamped close-up (`motion_blur_position = 'START'`), calibrated `18W` muzzle/impact flash (zero face whiteout), fine sparks + curling smoke, payoff ice block preserved inside safe NDC (`|NDC X| <= 0.82`, `NDC Y >= -0.50`).

## 6. Camera Choreography, Audio & QA Locks
- **Zero-Gap Bullet-Cam (`studio_bullet_cinema.py`):** Both shots follow `f+0..12` (`0.20s`) punchy Glock recoil + brass eject → `f+12..22` (`0.17s`) whip-blend → locked rear-3/4 Bullet-Cam chase (`d(cam-bullet)/df == 0`, bullet crisp at `NDC X ≈ -0.22`); `-4.5°` banked roll on coaxial rewind; damped-spring impact shakes; `use_motion_blur = True` (`shutter 0.40–0.60`), `Lens Distortion = 0.0`.
- **Broadcast Audio & Subs:** `0.00..0.48s` speech-free 0ms gunfire crack, 100% real CC0 Foley (`glass_shatter`/`ice_crunch` + 9mm layers, `0` synth), Mixkit Pro BGM (`src/studio_pro_bgm.py`), exact `300 ms` `0.00000` silence at `445 mm` dead-stop, `-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `VO >= +6 dB`; sentence-case subs at `Y = 1510 px` (`1–4` words/line), dropped `>= 1.0s` early on shock finale.
- **Hard QA Locks:** `STACK_DROP_FRAME = TOTAL_FRAMES + 5` (zero last-frame pop), `verify_framing.py` `100% PASS`, P1–P5 anatomy/collinear probes, Modal Dual QA + 100%-frame 5s chunk QA (`qa_full_video_5s.py`), CloudFront invalidation-wait.
