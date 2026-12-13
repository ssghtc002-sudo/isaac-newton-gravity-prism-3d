# PRODUCTION CONTRACT — `how-navy-railgun-works` (S2-25, V19 Native 4K)

- **Episode Slug:** `how-navy-railgun-works`
- **Title:** How a Navy Railgun Fires With ZERO Gunpowder
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1920` frames (`32.00 s`)
- **Audio Version:** `v1_navy_railgun_32s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/railgun_contract.py`](src/railgun_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Coastal Navy Proving Ground / Destroyer Deck Turret Mount** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `1.0°` maritime sun glint over a sculpted coastal ocean bay, steel destroyer foredeck at `Z = 0.00 m`, armored below-deck pulsed-power capacitor bay at `Z = -2.40..0.00 m`, elevated naval turret cradle & `8.60 m` titanium railgun barrel at `Z = 2.10 m`, and downrange coastal steel armor test barge at `X = 33.60..34.70 m`). All internal current-loop & Lorentz cutaways happen **in-place inside the same continuous coastal 3D world** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **32-MJ Naval Electromagnetic Railgun (`8.60 m` faceted matte-titanium barrel shroud physically stenciled `"EMRG // GOYAL S MO"`)** firing a `10.4 kg` solid tungsten dart + conductive aluminum armature sled past **`Mach 7` (`> 2,500 m/s`)** with ZERO gunpowder:
   - **Beat 1 — Shipboard EMRG Macro Hook & CNC Cutaway:** Dramatic coastal deck shot along the blocky naval railgun barrel (`f=31`); CNC titanium shroud smoothly slices open (`f=128`) exposing twin parallel gleaming copper-alloy rails (`Rail 1` upper `Z=2.21 m`, `Rail 2` lower `Z=1.99 m`).
   - **Beat 2 — Below-Deck Capacitor Bank & Closed High-Current Loop:** Giant below-deck `32-MJ` capacitor racks charge (`f=259`), heavy pneumatic copper contactors slam shut (`f=332`), dumping `3–5 million amps` up copper busbars down `Rail 1` (`f=346`), arcing across the sliding conductive aluminum armature sled locked behind the heavy solid tungsten dart (`f=506`), and racing back along parallel `Rail 2` (`f=721`) to complete the circuit.
   - **Beat 3 — Cyan-Violet Magnetic Field Rings & Forward Lorentz Force (`F = I × B`):** The closed loop traps concentric glowing cyan-violet circular magnetic field rings wrapping both rails and reinforcing `+Y` inside the bore gap (`f=969`) -> **exact `300 ms` (`18f`) `0.00000` digital BGM silence (`f=1219..1237`, `20.317..20.617 s`)** -> glowing golden-cyan forward Lorentz force arrows (`F = I L × B = +X`) erupt behind the sled, slamming the tungsten dart down the barrel at `2,500 m/s` (`f=1237`); titanium shroud seals 100% cleanly (`f=1326`) before exterior blast!
   - **Beat 4 — Mach-7 Incandescent Plasma Trail & Stacked Multi-Plate Steel Armor Punch:** Screaming out past Mach 7 (`f=1338`), vaporized copper/aluminum rail arc + adiabatically shock-compressed air erupt in a jagged electric-violet and AgX amber-gold plasma plume (`f=1541`); tracking shot follows the glowing hypersonic dart over dark coastal waves punching effortlessly straight through **three stacked `100 mm` RHA steel armor plates** (`f=1669, 1705, 1740`) in a shower of white-hot sparks!
3. **Exact Director-Approved Verbatim Script (`94 words`, `32.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +8%`, `atempo = 1.000`):**
   - **B1 (`0.06–4.12 s`):** *"A Navy railgun launches solid metal past Mach seven with zero gunpowder."*
   - **B2 (`4.30–15.13 s`):** *"Giant capacitor banks dump millions of amps down one copper rail. That current jumps across a metal sled locked behind a heavy dart. Then electricity races back down a second parallel rail, completing the circuit."*
   - **B3 (`15.34–22.02 s`):** *"That loop traps a crushing magnetic field right between both rails. That magnetic push, the Lorentz force, rockets the dart down the barrel."*
   - **B4 (`22.28–30.04 s` + `1.96 s` roaring kinetic armor-punch payoff):** *"Screaming out past Mach seven, vaporized rail metal and crushed air flash into plasma. Pure kinetic speed punches clean through steel armor miles away."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **D-Minor / A-Phrygian naval electromagnetic orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_railgun.ogg`) featuring Contrabass, driving Cello ostinato, Electric-Harp/Glockenspiel high-voltage pulse, Tremolo Strings, French Horns, Low Trombones, Choir Aahs, Timpani, Taiko, and Military Snare with **exact `300 ms` `0.00000` digital BGM silence (`f=1219..1237`, `20.317..20.617 s`)** right before Lorentz force launch; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `pd_water_plunge.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) synced `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; electrodynamics shown purely via CNC cutaway rails, glowing electric-cyan current rivers, right-hand-rule concentric cyan-violet magnetic field rings, golden-cyan forward Lorentz vectors, and incandescent AgX plasma plumes. Official channel mark **`"EMRG // GOYAL S MO"`** physically stenciled in matte tactical white on the `-Y` face of the titanium barrel shroud (`BRAND_LOCAL_OFFSET = (-0.85, -0.44, 2.26)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `> 1.9 s` early on the armor-piercing finale.

---

## 2. 4-Beat Cinematic Architecture (`1..1920` @ `60 fps`, `32.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_RAILGUN_SHROUD_HOOK` | `1..252` | `0.00–4.20` | Mode C Destroyer Deck (`65→74→78 mm`): `1A (1..126)` macro Mute Test on naval EMRG barrel & `"EMRG // GOYAL S MO"` stencil; `1B (127..252)` CNC titanium shroud slices smoothly open exposing twin parallel copper rails | `barrel_lock_hum=31`, `cutaway_open=128` |
| `B2_CAPACITOR_CURRENT_LOOP` | `253..914` | `4.22–15.23` | Capacitor Bay & Closed Circuit (`36→85→72 mm`): `2A (253..474)` below-deck `32-MJ` capacitor bank whine (`259`), heavy contactor slam (`332`), `4.5-MA` surge down Rail 1 (`346`); `2B (475..664)` macro on sliding aluminum armature sled & tungsten dart (`506`); `2C (665..914)` return current races down Rail 2 (`721`) | `cap_charge_whine=259`, `contactor_slam=332`, `current_rail1_surge=346`, `armature_arc_jump=506`, `return_rail_complete=721` |
| `B3_MAGNETIC_LORENTZ_LAUNCH` | `915..1332` | `15.25–22.20` | B-Field Rings & Lorentz Acceleration (`68→56→52 mm`): `3A (915..1122)` cyan-violet circular B-field rings wrap both rails (`969`); `3B (1123..1332)` **exact `300 ms` `0.00000` BGM silence (`1219..1237`)** -> forward `F = I × B` Lorentz force slams dart down barrel at `2,500 m/s` (`1237`); shroud seals 100% (`1326`) | `magnetic_rings_ignite=969`, `bgm_silence_start=1219`, `bgm_resume=1237`, `lorentz_launch_slam=1237`, `cutaway_close=1326` |
| `B4_MACH7_PLASMA_ARMOR_PAYOFF` | `1333..1920` | `22.22–32.00` | **Hero Hypersonic Climax (`42→58→42 mm`)**: `4A (1333..1612)` Mach-7 muzzle plasma crack (`1338`) & vaporized copper/air plasma wake over waves (`1541`); `4B (1613..1920)` tungsten dart punches clean through 3 stacked steel armor plates (`1669, 1705, 1740`) in white-hot sparks | `mach7_plasma_crack=1338`, `plasma_flash_peak=1541`, `armor_plate1_punch=1669`, `armor_plate2_punch=1705`, `armor_plate3_punch=1740` |

---

## 3. Canonical World Coordinates & Verified Electrodynamics
- **Destroyer Deck & Coastal Proving Range:** Steel foredeck `Z = 0.00 m` (`X = -10..+9 m`), ocean bay surface `Z = -3.20 m`, below-deck pulsed-power capacitor bay `(-2.95, 0.0, -1.15)`, coastal steel armor test barge at `X = 31..38 m`; camera strictly on `-Y` looking `+Y` (180° axis).
- **32-MJ Naval Railgun (`Z = 2.10 m`, `X = -3.80..+4.80 m`, length `8.60 m`):** Upper `Rail 1` at `Z = 2.210 m` (`+X` current -> `B` along `+Y` inside bore), lower `Rail 2` at `Z = 1.990 m` (`-X` return current -> `B` reinforces `+Y` inside bore), conductive aluminum sled (`-Z` current) produces exact forward Lorentz thrust $\mathbf{F} = I\mathbf{L} \times \mathbf{B} = (+X)$ accelerating the `10.4 kg` solid tungsten penetrator past `Mach 7` (`2,500 m/s`).
- **Multi-Plate Steel Armor Target Rack:** Three stacked `100 mm` RHA steel plates (`2.20 × 2.20 m`) mounted at `X = 33.60, 34.15, 34.70 m`, centered at `Z = 2.10 m`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K coastal maritime daylight sky).
- **2K Box-Projected PBR Materials:** `Metal049A` / `MetalPlates013` (smooth naval turret steel & destroyer hull), `Asphalt033` / `anti_skid_tiles` (non-skid destroyer foredeck & below-deck capacitor bay floor), `Metal009` / `Metal038` (brushed matte-titanium barrel shroud & stacked 100 mm RHA steel armor plates), `Metal047A` / `Metal048A` (twin burnished CNC copper-alloy rails & busbars), `Metal032` / `Metal046B` (dense dark tungsten hypervelocity dart), `Metal051A` (conductive aluminum armature sled), `Concrete034` (proving-ground plinth), `aerial_rocks_04` (distant coastal proving-ground headland).
- **Audio Samples (`audio/samples/`):** `bgm_railgun.ogg`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`9`):** `(54, 186, 354, 540, 792, 1020, 1266, 1380, 1734)`.
