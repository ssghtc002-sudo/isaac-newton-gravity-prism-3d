# PRODUCTION CONTRACT — `how-fighter-jet-lands-ship` (#17, V19 Native 4K)

- **Episode Slug:** `how-fighter-jet-lands-ship`
- **Title:** How a Fighter Jet Lands on a Ship
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2040` frames (`34.00 s`)
- **Audio Version:** `v1_fighter_jet_lands_ship_34s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/arrestor_contract.py`](src/arrestor_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C → Mode D → Mode C Hybrid — Late-Afternoon Sunlit Carrier Stern (`kloppenheim_06_puresky` 4K `.exr` HDRI + warm `1.0°` low golden sun across dark nonskid steel flight deck & sunlit ocean wake)** diving directly beneath the deck-edge fairlead into the **Mode D Below-Deck Mk 7 Arresting Machinery Room (`2800–3100 K` industrial tungsten bulkhead cage lamps + deep gunmetal shadows + crimson-amber pressurized hydraulic oil cutaway)**, then rising cleanly back into golden late-afternoon deck sunlight for the 320-foot dead stop.
2. **Hero Signature Money-Shot:** True-scale **F/A-18E Carrier Fighter + Forged Alloy-Steel Tailhook (`"GOYAL S MO HOOK-3"`) + Nimitz Mk 7 Mod 3 Arresting Gear** delivering a **3-Stage Mechanical Climax**:
   - **150 mph No-Flare Deck Slam & Full-Throttle Bolter Safety** (heavy trailing-link landing tires crush `-0.36 m` onto steel deck while pilot jams twin throttles straight to full afterburner shock diamonds),
   - **Forged Alloy-Steel Tailhook Snagging Wire #3 in Incandescent Sparks** (skipping risky stern-edge Wire #1 to lock onto the 35 mm braided steel cross-deck pendant in a violent spark shower),
   - **Below-Deck 18:1 Spinning Sheave Pulleys & Mk 7 Hydraulic Brake Cylinder** (continuous-world cutaway dive beneath the deck as 9+9 reaved sheaves yank a massive chrome piston `-5.49 m` into 4,000 PSI hydraulic oil, halting the jet dead in 320 ft in 2 seconds).
3. **Exact Director-Approved Verbatim Script (`97 words`, `34.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.08–7.79 s`):** *"Screaming down at 150 miles per hour, a fighter slams onto a ship. Heavy landing tires crush straight down onto the steel flight deck."*
   - **B2 (`8.05–19.35 s`):** *"Instantly, the pilot jams both throttles to full power instead of idle. If the tailhook misses every cable, the jet can rocket right back skyward. Pilots aim past the risky first wire right at the stern edge."*
   - **B3 (`19.84–28.43 s`):** *"Instead, the forged steel hook snags Wire Three in a shower of sparks. Spinning pulleys below deck yank massive pistons inside hydraulic brake cylinders."*
   - **B4 (`28.88–32.54 s`):** *"In two seconds, they halt the roaring jet in just 320 feet."*
4. **Orchestral & Real-Foley Sonic Palette:** Heroic intense naval aviation score in **F-minor / C-Phrygian** (driving string ostinatos, soaring French horns, orchestral brass stabs, military snare, timpani, and war taiko via `FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_fighter_jet_lands_ship.ogg`) with **exact `300 ms` true digital BGM silence (`f = 1170..1188`, peak `0.00000`)** immediately before the Wire #3 snag; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`, `cc0_sub_braam.wav`, `cc0_glass_tap.wav`, `pd_water_plunge.wav`) for screaming jet approach, heavy rubber tire deck slam, dual-throttle afterburner surge roar, forged-steel hook deck scrape, violent Wire #3 snag twang + spark shower, below-deck 18:1 sheave pulley whir, pressurized hydraulic brake groan, and jet nose dip settling to idle.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC cutaway hydraulic cylinder, pressurized fluid flow, taut 35 mm braided wire V-deflection, and AgX amber-gold spark/afterburner plumes. Official channel mark **`"GOYAL S MO HOOK-3"`** physically stenciled/forged on the `-Y` flank of the alloy-steel tailhook shank (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..2040` @ `60 fps`, `34.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_DECK_SLAM` | `1..480` | `0.00–8.00` | Mode C Sunlit Carrier Stern (`38→62 mm`): F/A-18E plunges at 150 mph (`3.5°` glideslope, `8.1°` AoA) onto steel flight deck (`f=196`), heavy landing tires crush straight down compressing oleo struts `-0.36 m` (`f=339`), forged tailhook strikes deck in first sparks (`f=432`) | `jet_approach_start=1`, `tire_touchdown_slam=196`, `strut_compress_peak=339`, `hook_deck_scrape=432` |
| `B2_FULL_THROTTLE_BOLTER` | `481..1188` | `8.02–19.80` | Mode C Deck & Tail-Nozzle (`48→68 mm`): pilot jams dual throttles forward (`f=546`), twin F414 afterburner shock diamonds erupt to full power for bolter escape (`f=616..870`), tailhook rockets past risky stern-edge Wire #1 (`f=1053`) & Wire #2 (`f=1122`) → **exact `300 ms` BGM silence (`f=1170..1188`)** | `throttle_slam_fwd=546`, `afterburner_surge=616`, `bolter_tension_surge=870`, `wire1_pass=1053`, `wire2_pass=1122`, `bgm_silence_start=1170`, `bgm_resume=1188` |
| `B3_WIRE3_SNAG_MK7_DIVE` | `1189..1728` | `19.82–28.80` | **Mode C→D Continuous-World Climax (`68→44 mm`)**: `3A (1189..1440)` forged alloy-steel `"GOYAL S MO HOOK-3"` violently snags Wire #3 (`f=1188`) erupting in sparks (`f=1285`) as 35 mm braided wire whips taut through deck-edge sheaves (`f=1389`); `3B (1441..1728)` dive below deck into Mk 7 Machinery Room as 18:1 sheaves spin wildly (`f=1446`) yanking the massive chrome piston `-5.49 m` into the cutaway 4,000 PSI hydraulic brake cylinder (`f=1567`) | `wire3_snag=1188`, `spark_shower_burst=1285`, `cable_payout_peak=1389`, `below_deck_dive=1441`, `sheave_spin_whir=1446`, `hydraulic_piston_groan=1567` |
| `B4_320FT_DEAD_STOP` | `1729..2040` | `28.82–34.00` | **Mode C Sunlit Deck Payoff (`40→44 mm`)**: rise back onto sunlit flight deck (`f=1729`) as roaring jet halts dead in exact `320 ft` (`97.54 m`, `f=1836`), nose strut dips hard under final deceleration (`f=1878`), twin afterburners spool down to idle (`f=1920`) with `"GOYAL S MO HOOK-3"` taut on Wire #3 | `deck_return_cut=1729`, `jet_dead_stop=1836`, `nose_dip_settle=1878`, `engines_to_idle=1920` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (Nimitz Mk 7 Mod 3 + F/A-18E)
- **Flight Deck Axis:** `+X` forward down the angled landing area, `Y = 0.0` centerline, `Z = 0.0` nonskid armored steel deck surface; carrier stern ramp lip at `X = -32.0 m`, ocean waterplane at `Z = -18.5 m`. Camera views primarily from `-Y` looking `+Y` (left-to-right 180° Axis).
- **4 Cross-Deck Arresting Wires (`Z = +0.045 m`, `Y = -12.2..+12.2 m`, real `40 ft = 12.19 m` spacing):** `Wire #1 = 0.0 m` (risky stern edge), `Wire #2 = 12.2 m`, **`Wire #3 = 24.4 m` (Hero Target)**, `Wire #4 = 36.6 m`; deck-edge fairlead sheaves at `(24.4, ±12.2, -0.15)`.
- **Below-Deck Mk 7 Arresting Machinery Room (Directly beneath Wire #3):** `X = 11.5..39.0 m, Y = -6.20..+5.80 m, Z = -6.2..-2.1 m`, engine centerline `Z = -4.20 m, Y = 0.0`. Cutaway Mk 7 Hydraulic Brake Cylinder at `X = 17.50..25.00 m` (`OD = 0.88 m`, `-115°..+115°` solid shell leaving `130°` `-Y` camera-facing CNC-beveled cutaway window, annular front gland collar `r_in = 0.125 m`, dual barrel saddle cradles down to plinth `Z = -5.05 m`), internal chrome piston stroke `X = 24.30 → 18.81 m` (`-5.49 m = 18.0 ft`, exact `18:1` reaving over `320 ft = 97.54 m` runout); split twin-bank sheaves (`Y = ±0.28, ±0.48, ±0.68, ±0.88 m`, central `±0.16 m` ram-rod slot) at stationary anchor `X = 25.45 m` and moving crosshead `X = 31.80 → 26.31 m`.
- **Tailhook Brand Stencil:** **`"GOYAL S MO HOOK-3"`** forged/stenciled on the `-Y` side of the alloy-steel tailhook shank (`local offset (1.06, -0.062, 0.045)` at mid-shank).

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (4K late-afternoon golden sky exterior) + `studio_small_09` warm tungsten machinery-room reflection bounce.
- **2K Box-Projected PBR Materials:** `Metal027` / `Metal048A` (forged alloy-steel tailhook, brass orifice valve & cast-iron Mk 7 sheaves), `MetalPlates013` / `MetalPlates003` (F/A-18E tactical grey fuselage & struts), `Metal009` (mirror chrome oleos & piston ram), `PaintedMetal006` / `metal_plate_02` (Mk 7 Navy machinery, CNC cutaway bevel & armored bulkheads), `asphalt_pit_lane` / `asphalt_02` (gritty dark nonskid steel flight deck with tire skid marks), `blue_metal_plate` (carrier hull), `Rope001` (weathered braided 35 mm steel arresting wire), `Rubber004` (landing tires), and `DiamondPlate009` (catwalk floor ONLY).
- **Audio Samples (`audio/samples/`):** `bgm_how_fighter_jet_lands_ship.ogg`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `cc0_glass_tap.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `pd_water_plunge.wav`.
- **QA Hero Frames (`8`):** `(120, 336, 624, 1038, 1212, 1320, 1584, 1872)`.
