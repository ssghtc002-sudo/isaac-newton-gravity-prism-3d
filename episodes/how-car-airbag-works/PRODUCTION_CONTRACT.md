# PRODUCTION CONTRACT — `how-car-airbag-works` (S2-27, V19 Native 4K)

- **Episode Slug:** `how-car-airbag-works`
- **Title:** How a Car Airbag Saves You in 30 Milliseconds
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1680` frames (`28.00 s`)
- **Audio Version:** `v1_car_airbag_28s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/airbag_contract.py`](src/airbag_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode B — Bright Clinical Crash-Test Barrier Lab** (`hospital_room_2` + `studio_small_09` 4K `.exr` HDRIs, `p50 = 0.62–0.72, p05 >= 0.28`, `6000K` high-speed overhead softbox flood banks + clean powder-blue/white bounce + laboratory cavity AO, yellow/black diagonal barrier chevrons & circular high-speed crash-test fiducials). Every cutaway happens **in-place inside the same bright 3D crash lab** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **35 mph frontal crash-test sedan sled & SRS steering-wheel pyrotechnic inflator cutaway** (`"SRS // GOYAL S MO"` physically embossed on the steering-wheel horn hub & stenciled along the crash-sled frame rail):
   - **Beat 1 (`1..396`) — 35 mph Barrier Impact & MEMS Crash Sensor:** Sedan front bumper slams the striped rigid concrete crash barrier (`f=51`); in-place crumple-rail cutaway reveals the silicon MEMS accelerometer chip snapping forward in `< 3 ms` (`f=101`) and firing a blazing electric-cyan pulse (`f=258`) racing up the steering column.
   - **Beat 2 (`397..816`) — Pyrotechnic Inflator Cutaway (Solid Propellant, NOT Compressed Air):** Camera tracks into the steering-wheel hub (`"SRS // GOYAL S MO"`); CNC-machined steel cutaway opens (`f=404`) exposing the steel gas generator packed with white solid chemical propellant pellets (`f=521`, guanidine nitrate / legacy sodium azide — NOT compressed air). Central electric squib sparks (`f=636`), flashing solid pellets into roaring filtered clouds of harmless nitrogen (`N₂`) gas (`f=700`) through stainless-steel mesh cooling screens.
   - **Beat 3 (`817..1230`) — 200 mph Bag Explosion in 30 Milliseconds:** **Exact `300.0 ms` (`18f`) `0.00000` digital BGM silence (`f=820..838`, `13.667..13.967 s`)** drops right before pyrotechnic pressure blasts the scored hub H-seams apart (`f=838`), rocketing the accordion-folded woven Nylon 6,6 bag outward at **`200 mph`** (`f=856`) to full `~60 L` volume in **`30 milliseconds`** (`f=1201`, faster than a `100–400 ms` eye blink) BEFORE the Hybrid-III dummy's head moves `2 inches`; cutaway seals 100% cleanly (`f=1224`).
   - **Beat 4 (`1231..1680`) — Rear Vent Holes & Zero-Bounce Soft Cushion Payoff:** Side-profile macro — as the dummy's fiducial-marked head lands into the taut white nylon pillow (`f=1365`), twin glowing-rimmed rear vent ports (`35 mm`) IMMEDIATELY puff steady white nitrogen jets outward (`f=1304`), letting the head sink smoothly and softly (`f=1539`) to a zero-bounce stop instead of bouncing off a rock-hard balloon.
3. **Exact Director-Approved Verbatim Script (`88 words`, `28.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +8%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.49 s`):** *"The instant your car crashes, a front sensor detects the sudden stop. In milliseconds, it fires an electric pulse into your steering wheel."*
   - **B2 (`6.72–13.37 s`):** *"Inside sits a metal canister packed with solid chemical pellets. An igniter sparks them, unleashing a surge of harmless nitrogen gas."*
   - **B3 (`13.74–20.37 s`):** *"That blast rockets the folded bag out at two hundred miles per hour. In thirty milliseconds, faster than a blink, it's completely full."*
   - **B4 (`20.62–26.27 s` + `1.73 s` soft-cushion payoff):** *"Immediately, rear vents bleed gas out under your weight. Instead of bouncing off a hard balloon, your head sinks softly in."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **D-Minor / A-Phrygian high-speed crash-lab precision orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_airbag.ogg`) featuring Contrabass, driving Cello ostinato, Marimba/Celesta millisecond telemetry pulses, Tremolo Strings, French Horns, Low Brass, Choir Aahs, Timpani, Taiko, and Military Snare with **exact `300.0 ms` `0.00000` digital BGM silence (`f=820..838`, `13.667..13.967 s`)** before resolving into a warm D-Major/Dsus2 rescue cushion chord; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) synced `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely via solid CNC-machined cutaways, glowing MEMS electric-cyan column pulse, solid white propellant pellets flashing through braided steel mesh filters, and twin rear nitrogen vent plumes. Official channel mark **`"SRS // GOYAL S MO"`** physically embossed on the steering-wheel top hub bezel (`BRAND_HUB_OFFSET = (0.177, -0.0565, 1.024)`) and stenciled flush on the solid lower sedan rocker sill (`BRAND_SLED_OFFSET = (-0.100, -0.815, 0.305)`), ZERO 2D overlay.
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `1.73 s` early on the soft-cushion finale.

---

## 2. 4-Beat Cinematic Architecture (`1..1680` @ `60 fps`, `28.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_CRASH_BARRIER_MEMS_SENSOR` | `1..396` | `0.00–6.60` | Mode B Crash-Test Lab (`44→46→54→52→56 mm`): `1A (1..90)` high-speed macro Mute Test as sedan bumper slams striped barrier (`f=42` contact, `f=51` audio peak); `1B (91..396)` crumple-rail cutaway shows MEMS accelerometer chip triggering (`f=101`) & firing cyan electric pulse up column (`f=258`) | `sled_rail_approach=1`, `bumper_barrier_impact=51`, `mems_sensor_trigger=101`, `electric_pulse_fire=258` |
| `B2_PYROTECHNIC_INFLATOR_CUTAWAY` | `397..816` | `6.62–13.60` | Steering Hub & Solid Propellant (`54→58→62→60→56 mm`): `2A (397..600)` CNC hub cutaway (`"SRS // GOYAL S MO"`) opens steel canister (`f=404`) packed with solid pellets (`f=521`); `2B (601..816)` electric squib sparks (`f=636`), flashing pellets into filtered N₂ gas surge (`f=700`) | `hub_cutaway_open=404`, `pellet_chamber_reveal=521`, `squib_igniter_spark=636`, `nitrogen_surge_flash=700` |
| `B3_200MPH_BAG_EXPLOSION_30MS` | `817..1230` | `13.62–20.50` | **200 mph Deployment Climax (`38→37→36 mm`)**: `3A (817..1030)` **exact `300 ms` `0.00000` BGM silence (`f=820..838`)** -> hub H-seams blow open (`f=838`), nylon bag rockets out at `200 mph` (`f=856`); `3B (1031..1230)` snaps 100% full in `30 ms` (`f=1201`) before dummy head moves `2 in`; cutaway seals (`f=1224`) | `bgm_silence_start=820`, `bgm_resume=838`, `cover_seam_pop=838`, `bag_200mph_blast=856`, `bag_full_30ms=1201`, `cutaway_close=1224` |
| `B4_REAR_VENT_SOFT_CUSHION_PAYOFF` | `1231..1680` | `20.52–28.00` | Side-Profile Cushion Macro (`40→41→40 mm`): `4A (1231..1440)` twin glowing rear vent holes puff white N₂ jets (`f=1304`) under dummy head weight (`f=1365`); `4B (1441..1680)` head sinks softly (`f=1539`) to zero-bounce cushioned stop | `rear_vents_bleed=1304`, `dummy_face_cushion=1365`, `soft_sink_stop=1539` |

---

## 3. Canonical World Coordinates & Verified Crash Physics
- **Clinical Crash-Test Barrier Lab:** Epoxy test floor `Z = 0.00 m`, striped concrete barrier impact face at `X = +1.65 m` (`BARRIER_POS = (2.15, 0.0, 1.00)`), camera strictly on `-Y` looking `+Y` (180° axis); sedan/sled travels `+X` at `35 mph` (`15.65 m/s`) into the barrier.
- **MEMS Sensor & Steering Inflator:** Front crumple-rail MEMS chip `(1.38, 0.0, 0.58)` triggers in `< 3 ms`; steering hub `(0.14, 0.0, 0.98)` embossed `"SRS // GOYAL S MO"` houses `76 × 36 mm` machined steel pyrotechnic canister `(0.175, 0.0, 0.968)` with white solid propellant pellets & braided stainless mesh filter.
- **Woven Nylon Bag & Hybrid-III Dummy:** Accordion-folded Nylon 6,6 cushion expands to `0.58 m` diameter (`BAG_CENTER_POS = (-0.04, 0.0, 1.08)`) at `200 mph` in `30 ms`; twin `35 mm` rear vent ports at `(0.079, -0.160, 1.146)` and `(0.079, -0.160, 1.004)` bleed nitrogen as Hybrid-III head glides from `(-0.36, 0.0, 1.18)` to soft stop `(-0.15, 0.0, 1.11)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRIs:** Poly Haven `hospital_room_2` (primary bright clinical lab) + `studio_small_09` (specular studio rim).
- **2K Box-Projected PBR Materials:** `concrete_floor_worn_001` (crash-lab floor), `concrete_wall_006` (striped barrier block), `Concrete034` (bright clinical hall walls), `Metal038` / `Metal049A` / `Metal046B` (brushed stainless inflator canister, wire cooling mesh, CNC bevels, forged sled rail), `Fabric080` / `fabric_pattern_07` / `Fabric018` (woven uncoated Nylon 6,6 airbag & tethers), `PaintedMetal004` (metallic sedan bodywork), `Plastic017A` / `Plastic012A` / `Plastic006` / `Plastic013A` (VDI-30 steering hub polymer, matte trim, NaN3 pellets), `Rubber001` (tires & steering grip).
- **Audio Samples (`audio/samples/`):** `bgm_airbag.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(54, 276, 504, 714, 912, 1188, 1344, 1548)`.
