# PRODUCTION CONTRACT — `how-fighter-jet-launches-ship` (#16, V19 Native 4K)

- **Episode Slug:** `how-fighter-jet-launches-ship`
- **Title:** How a Fighter Jet Launches Off a Ship
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `2040` frames (`34.00 s`)
- **Audio Version:** `v1_fighter_jet_catapult_34s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/catapult_contract.py`](src/catapult_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Bright Wind-Whipped Carrier Flight Deck** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` maritime sky HDRI + crisp `0.7°` ocean sun key + cool sea-horizon bounce) diving seamlessly in-place through a solid CNC-machined steel deck cutaway into the **below-deck steam catapult trough** (`2900–3400 K` industrial caged deck-trough worklamps + shimmering superheated steam condensation), then erupting back onto the sunlit flight deck for the 300-foot bow launch and skyward climb.
2. **Hero Signature Money-Shot:** True-scale **Nimitz-Class C-13 Mod 1 Steam Catapult & 30-Ton Twin-Engine Carrier Strike Fighter** (`91.44 m / 300 ft` slotted track along `+X`, forged steel deck shuttle, repeatable tension-calibrated steel holdback bar, hydraulic Jet Blast Deflector, and below-deck twin `18-inch` slotted steam cylinders + bow water brakes) delivering a **4-Stage Mechanical Climax**:
   - **Nose-Gear Shuttle Lock, Repeatable Steel Holdback Pin & 48° Hydraulic JBD Rise**,
   - **Full Twin-Afterburner Deck Shake → In-Place Deck Cutaway Dive into Nuclear-Heated 300-ft Steam Cylinders**,
   - **Calibrated Holdback Bar Pop-Release (`300 ms` silence → explosive release) & Twin Pistons Rocketing Through Slotted Tubes (`0 → 165 mph` in `2.0 s`)**,
   - **Bow Water-Brake Lance Arrest Stopping the Shuttle Dead in `5 ft` as the 30-Ton Jet Leaps Skyward**.
3. **Exact Director-Approved Verbatim Script (`95 words`, `34.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.08–9.36 s`):** *"A fighter jet rolls forward, locking its nose gear onto a deck shuttle. A steel holdback bar pins the jet dead still. Behind it, a blast shield rises to block scorching exhaust."*
   - **B2 (`9.75–19.60 s`):** *"The pilot slams full afterburner, shaking the steel runway. Below deck, nuclear-heated steam floods two 300-foot catapult cylinders. Pressure spikes until the holdback bar..."*
   - **B3 (`19.60–29.89 s`):** *"...pops free cleanly. Twin pistons rocket through slotted tubes, flinging the 30-ton jet forward. It blasts from zero to 165 miles per hour in two seconds."*
   - **B4 (`30.25–33.36 s`):** *"At the bow, water brakes stop the shuttle as the jet leaps skyward."*
4. **Orchestral & Real-Foley Sonic Palette:** High-octane `132 BPM` naval-aviation orchestral brass, soaring French horns, driving spiccato strings, timpani, and taiko score (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_fighter_jet_launches_ship.ogg`) with **exact `300 ms` true digital BGM silence (`f = 1159..1177`, peak `0.00000`)** immediately before the calibrated steel holdback bar pops free; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`) for carrier sea wind, heavy nose-bar metal lock, hydraulic JBD whine, deafening afterburner roar, pressurized below-deck steam flood hiss, sharp steel holdback pop-release, roaring steam-piston catapult shriek, hydraulic water-brake splash arrest, and soaring Doppler skyward flyby.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely via machined steel deck cutaways, glowing shock-diamond afterburners, AgX superheated steam jets, tension-calibrated holdback release, and pressurized water-brake spray. Official channel mark **`"CAT-1 // GOYAL S MO"`** physically stenciled onto the weathered non-skid flight deck beside the catapult track at `(1.35, -1.45, 0.004)` and echoed on a bolted steel nameplate flush on the below-deck C-13 cutaway bevel beam at `(0.55, 1.015, -0.130)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..2040` @ `60 fps`, `34.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_DECK_LOCK_JBD` | `1..585` | `0.00–9.75` | Mode C sunlit flight deck (`42→56 mm`): 30-ton fighter jet rolls forward (`f=12..189`), nose launch bar locks onto deck shuttle (`f=189`) beside `"CAT-1 // GOYAL S MO"`, repeatable steel holdback bar pins nose strut dead still (`f=297`), hydraulic JBD blast shield rises `0°→48°` behind twin nozzles (`f=432..528`) | `jet_roll_start=12`, `shuttle_lock=189`, `holdback_engage=246`, `holdback_pin=297`, `jbd_rise_start=432`, `jbd_locked=528` |
| `B2_AFTERBURNER_STEAM` | `586..1177` | `9.77–19.62` | Full afterburner flames slam against JBD shaking the steel runway (`f=618..785`); camera dives in-place through solid deck cutaway (`f=786`) into below-deck twin 300-ft C-13 slotted steam cylinders; nuclear-heated steam floods cylinders (`f=870..1074`), pressure spikes (`f=1074..1159`) → **exact `300 ms` BGM silence (`f=1159..1177`)** | `throttle_slam=618`, `afterburner_ignite=656`, `deck_shake_peak=702`, `cutaway_dive=786`, `steam_valve_open=870`, `steam_flood_peak=996`, `pressure_spike=1074`, `bgm_silence_start=1159`, `bgm_resume=1177` |
| `B3_HOLDBACK_POP_LAUNCH` | `1178..1810` | `19.63–30.17` | **CLIMAX (`52→32 mm`)**: calibrated holdback bar pops free cleanly (`f=1177`), twin pistons rocket down slotted steam tubes (`f=1260`), camera bursts back onto steaming flight deck (`f=1392`) chasing the 30-ton jet blasting `0 → 165 mph` in `2.0 s` (`f=1536..1756`) | `holdback_pop=1177`, `piston_rocket=1260`, `deck_emerge=1392`, `catapult_blast=1536`, `peak_165mph=1662` |
| `B4_BOW_WATER_BRAKE_LEAP` | `1811..2040` | `30.18–34.00` | **BOW PAYOFF (`44→35 mm`)**: at the carrier bow (`X = 88.2..91.44 m`), twin tapered piston spears slam into bow water brakes (`f=1852`), arresting the shuttle dead in `5 ft` (`f=1883`) as the fighter jet decouples, pitches `+14°` nose-up (`f=1959`), and leaps skyward over sunlit ocean | `water_brake_hit=1852`, `shuttle_stop=1883`, `jet_liftoff=1959` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (Nimitz C-13 Mod 1)
- **Catapult Track Axis:** `+X` (`Y = 0.0`, Flight Deck Surface `Z = 0.0`); bow edge at `X = +91.44 m` (`300 ft` power stroke).
- **Shuttle Launch Start & Holdback:** Shuttle start `X = 0.00 m`; repeatable steel holdback bar `X = -0.58..0.00 m, Z = 0.00..0.48 m`.
- **Fighter Jet (F/A-18E/F Class):** `18.30 m` length, `13.60 m` wingspan, nose gear offset `+4.90 m` ahead of jet origin, twin exhaust nozzles at `-9.20 m` (`X = -14.10 m, Z = +1.72 m` when pinned).
- **Jet Blast Deflector (JBD):** Hinged at `X = -16.80 m`, span `Y = -5.40..+5.40 m`, chord `4.20 m`, tilt `0.0° → 48.0°`.
- **Below-Deck Twin C-13 Slotted Cylinders:** `Z = -0.82 m`, `Y = ±0.42 m`, `0.457 m` (`18 in`) ID, `X = -1.50..+91.44 m`; bow water-brake arrest zone `X = +88.20..+91.44 m`.
- **In-World Branding:** Deck stencil `"CAT-1 // GOYAL S MO"` at `(1.35, -1.45, 0.004)` + bolted cutaway-beam stencil at `(0.55, 1.015, -0.130)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit ocean sky) + `studio_small_09` (below-deck trough fill).
- **2K Smooth Machined PBR Materials:** `Metal009` / `Metal049A` / `MetalPlates013` (smooth 2K machined steel for C-13 slotted cylinders, forged shuttle, cutaway faces & airframe), `Asphalt033` (non-skid carrier flight deck), `blue_metal_plate` (JBD baffles & trough bulkheads), `rusty_metal_02` (heat-blued steam manifolds & water-brake lances).
- **Audio Samples (`audio/samples/`):** `bgm_how_fighter_jet_launches_ship.ogg`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`, `pd_water_plunge.wav`, `pd_water_bubbles.wav`.
- **QA Hero Frames (`8`):** `(120, 297, 520, 680, 960, 1178, 1620, 1940)`.
