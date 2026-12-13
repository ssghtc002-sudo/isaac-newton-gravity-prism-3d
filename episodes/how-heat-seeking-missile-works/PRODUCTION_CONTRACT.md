# PRODUCTION CONTRACT — `how-heat-seeking-missile-works` (#06, V19 Native 4K)

- **Episode Slug:** `how-heat-seeking-missile-works`
- **Title:** How a Heat-Seeking Missile Finds a Jet
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2040` frames (`34.00 s`)
- **Audio Version:** `v1_heat_seeking_missile_34s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/missile_contract.py`](src/missile_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C High-Altitude Sunlit Stratosphere Sky (`kloppenheim_06_puresky` 4K `.exr` HDRI + crisp `0.7°` high-altitude solar key + cobalt-indigo upper-sky bounce) paired with a Diegetic Infrared Vision focal-plane beat (`B2–B3`)** rendered inside the same continuous 3D world — transitioning smoothly from sunlit Mach-2.5 sapphire dome macro into high-contrast white-hot/amber-gold LWIR thermal sensor view and back to crisp Mode C sunlit pursuit for the 50-G thrust-vectoring intercept and proximity blast.
2. **Hero Signature Money-Shot:** True-scale **AIM-9X Block II Sidewinder** (`3.02 m` length, `127 mm` OD, clear synthetic sapphire `MgF2` nose dome, CNC solid wall-thickness nose cutaway on `-Y`, 2-axis gimbaled `128×128` imaging IR focal-plane eye, Stirling cryo-cooler at `77 K / -196 °C`, 4× electromechanical rear tail fins, 4× tungsten-copper Jet Vane Control exhaust vanes, 8-window active optical laser fuse ring) pursuing a supersonic **QF-15 Target Drone** across a 3-stage climax:
   - **Cryo-Chilled Imaging Seeker & Wing-Shape Thermal Lock** (maps full friction-heated leading-edge wings + twin-engine silhouette rather than a single hot dot),
   - **6-Flare MTV Decoy Rejection** (target dumps blinding amber-white magnesium flares; imaging seeker tags fake decelerating dots and holds rock-steady lock on the real jet),
   - **50-G Thrust-Vectoring Snap Turn & Laser Proximity Tail Burst** (fins + exhaust jet vanes deflect rocket plume `±25°`, active optical laser fan triggers annular blast-fragmentation warhead beside the drone's tail).
3. **Exact Director-Approved Verbatim Script (`95 words`, `34.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +0%`, `atempo <= 1.06`):**
   - **B1 (`0.08–8.13 s`):** *"Inside a heat-seeking missile's clear nose sits an ice-cold infrared eye. A tiny cryo-cooler chills that sensor so its own heat never blinds it."*
   - **B2 (`8.60–15.33 s`):** *"Scanning ahead, it sees more than just one hot exhaust plume. Its thermal camera maps the target jet's exact glowing wing shape."*
   - **B3 (`15.85–23.38 s`):** *"When the drone dumps blinding decoy flares, the missile spots the fake dots. It ignores every flare and stays locked onto the real aircraft."*
   - **B4 (`23.95–32.92 s`):** *"Its computer adjusts fins and exhaust vanes dozens of times each second. Pulling fifty-G turns no human could survive, its laser fuse blasts the tail."*
4. **Orchestral & Real-Foley Sonic Palette:** High-tension C-minor aerial dogfight orchestral strings, pulsing synth bass/arpeggio, French horns, aggressive brass stabs, and taiko/timpani percussion (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_heat_seeking_missile_works.ogg`) with **exact `300 ms` true digital BGM silence (`f = 1680..1698`, peak `0.00000`)** right before the 50-G snap turn; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `pd_gunshot_a/b/c.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `cc0_sub_braam.wav`) for supersonic wind rush, cryo-cooler nitrogen hiss, Sidewinder seeker growl-to-lock tone, 6× decoy flare pops, rapid servo fin clicks, 50-G rocket shriek, active laser ping, and proximity tail detonation.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC wall-thickness nose cutaway, frosted `77 K` Stirling cold finger, diegetic IR reticle brackets & fake-dot rejection rings, rapid servo fin flutter, vectored rocket plume, and glowing laser proximity fan. Official channel mark **`"GOYAL S MO AIM-9X"`** physically stenciled on the dark titanium nose collar band at missile-local `(+1.120, -0.064, +0.012)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..2040` @ `60 fps`, `34.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SEEKER_CRYO` | `1..510` | `0.00–8.50` | Mode C high-altitude macro (`65→82 mm, f/2.8`): clear sapphire nose dome & `"GOYAL S MO AIM-9X"` titanium band; CNC nose sleeve peels open (`f=95`), revealing gimbaled IR eye (`f=194`) and Stirling cryo-cooler frost pulse chilling cold finger to `77 K` (`f=290..332`) | `nose_cutaway_open=95`, `ir_eye_reveal=194`, `cryo_cooler_start=290`, `cryo_frost_chill=332` |
| `B2_IR_THERMAL_LOCK` | `511..942` | `8.52–15.70` | Gimbal slews scanning ahead (`f=518`), camera dives through sapphire dome into Diegetic IR Vision (`f=600`, `42→58 mm`): imaging sensor maps full glowing swept-wing silhouette of F-15 target drone (`f=773`) and locks target brackets (`f=887`) | `seeker_scan_start=518`, `ir_vision_enter=600`, `thermal_map_sweep=773`, `wing_shape_lock=887` |
| `B3_DECOY_FLARE_REJECT` | `943..1428` | `15.72–23.80` | High-speed sunlit-to-IR dual awareness (`44→60 mm`): target drone dumps 6 blinding MTV decoy flares (`f=992..1102`); imaging seeker tags fake circular dots (`f=1145`), rejects every flare (`f=1315`), and holds rock-steady wing lock on real aircraft | `flare_pop_1=992`..`flare_pop_6=1102`, `fake_dots_tagged=1145`, `flare_reject_lock=1315` |
| `B4_50G_LASER_BLAST` | `1429..2040` | `23.82–34.00` | Cutaway seals 100% flush (`f=1434`); aft-3/4 chase (`38→52 mm`) shows servo fins (`f=1482`) & exhaust JVC vanes (`f=1556`) fluttering rapidly → **exact `300 ms` BGM silence (`f=1680..1698`)** → violent 50-G banked snap turn (`f=1698..1740`), laser fuse fan pings (`f=1876`), annular warhead blasts drone tail (`f=1922`) with smoking debris outro (`f=1952..2040`) | `nose_cutaway_close=1434`, `servo_fins_start=1482`, `vanes_vector_surge=1556`, `bgm_silence_start=1680`, `bgm_resume=1698`, `turn_50g_snap=1698`, `laser_fuse_ping=1876`, `tail_blast=1922` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (AIM-9X & QF-15 Drone)
- **Flight Axis:** `+X` (high-altitude Mach-2.5 chase corridor; missile starts at `X = 0.0, Y = 0.0, Z = 0.0`, closing on target drone along `+X` with 50-G curved intercept into `+Y/+Z` bank); camera primarily views from `-Y` / aft-3/4 looking `+Y/+X`.
- **AIM-9X Sidewinder (`3.02 m × 0.127 m OD`):** Local `X = -1.510 m` (tail JVC nozzle) to `+1.510 m` (clear sapphire dome apex); gimbaled IR eye at `local X = +1.410 m`; Stirling cryo-cooler at `local X = +1.250 m`; laser fuse ring at `local X = +0.860 m`; rear servo fins at `local X = -1.280 m`; exhaust JVC vanes at `local X = -1.480 m`.
- **In-World Branding:** `"GOYAL S MO AIM-9X"` machined stencil on titanium seeker collar band at missile-local `(+1.120, -0.064, +0.012)`.
- **Target Drone (`QF-15`):** Staged `f15_target_jet.glb` ahead along pursuit path, banking right-upward (`X = 28.0..38.0 m`), dropping 6 MTV decoy flares downward-aft (`-Z/-X`).

---

## 4. Verified Asset Targets & QA Hero Frames
- **Staged Real 3D Assets (`assets/`):** `aim9x_sidewinder.glb`, `aim9_seeker_dome.glb`, `f15_target_jet.glb`, `f16_fighter_jet.glb`.
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (4K sunlit high-altitude sky) + `studio_small_09` specular highlight balance.
- **2K Box-Projected PBR Materials:** `metal_plate` (brushed titanium seeker housing & JVC vanes), `painted_metal_shutter` (tactical grey AIM-9X fuselage & QF-15 airframe), `rusty_metal_02` (heat-blued rocket nozzle & charred tail debris).
- **Audio Samples (`audio/samples/`):** `bgm_how_heat_seeking_missile_works.ogg`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(96, 340, 620, 880, 1080, 1300, 1560, 1944)`.
