# PRODUCTION CONTRACT — `how-taser-freezes-body` (#10, V19 Native 4K)

- **Episode Slug:** `how-taser-freezes-body`
- **Title:** How a Taser Freezes Your Whole Body
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1812` frames (`30.20 s`)
- **Audio Version:** `v1_taser_freezes_body_30s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/taser_contract.py`](src/taser_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode B — Clean Clinical Ballistics Lab** lit by Poly Haven 4K `hospital_room_2.exr` HDRI (`p50 = 0.62–0.72, p05 >= 0.28`), overhead `6000 K` sterile softbox key panels, cool powder-blue tile bounce, `8000 K` rim fill, and high-contrast electric violet-cyan practical emission during the `50,000 V` clothing arc and `19 Hz` neuromuscular pulse waves (ZERO pitch-black void).
2. **Hero Signature Money-Shot:** True-scale 5-part modular **Safety-Yellow CEW (`taser_body_real.glb`, `"GOYAL S MO X26"`)** with solid cutaway nitrogen cartridge firing **twin barbed darts (`0°` upper / `8°` lower spread)** trailing hair-thin 36-AWG copper wires `2.17 m` into a denim-clad MPFB2 test dummy:
   - **50,000 V Open-Circuit Plasma Arc** jumping cleanly across the thick denim jacket weave (`f = 420..640`),
   - **In-Place 1,200 V @ 19 Hz Neuromuscular Incapacitation (NMI) X-Ray Dive** showing rhythmic `19 Hz` cyan motor-nerve impulses locking every skeletal muscle between the probes while the **real NIH HuBMAP male heart (`hra_human_heart.glb`)** keeps beating calmly at `72 BPM` (`~2.1 mA` ultra-tiny average current),
   - **Comedic Stiff-Plank Statue Tip-Over & 5-Second Unlock**: Exterior pullback (X-ray sealed to `0.0`) as the rigidly locked dummy tips backward like a wooden statue onto a royal-blue vinyl gym crash mat (`gym_crash_mat.glb`), then unlocks cleanly after the 5-second cycle ends.
3. **Exact Director-Approved Verbatim Script (`85 words`, `30.20 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +6%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.65 s`):** *"Pull a Taser's trigger, and a nitrogen capsule blasts two barbed darts forward. Both darts fly out trailing hair-thin copper wires."*
   - **B2 (`7.00–15.26 s`):** *"On contact, a fifty-thousand-volt spike jumps straight through thick clothing. Once connected, voltage drops to twelve hundred volts, pulsing nineteen times per second."*
   - **B3 (`15.40–23.20 s`):** *"Inside, those pulses mimic brain signals, locking every muscle between the darts. Because the current stays ultra-tiny, a healthy heart keeps beating steadily."*
   - **B4 (`23.36–29.53 s`):** *"Frozen solid outside, our test dummy tips over like a statue. Five seconds later, every muscle unlocks completely."*
4. **Orchestral & Real-Foley Sonic Palette:** Pulsing modern clinical tension strings, crisp pizzicato ostinato, marimba/harp forensic pulse, and dramatic brass swell (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_taser_freezes_body.ogg`) with **exact `300 ms` true digital BGM silence (`f = 402..420`, peak `0.00000`)** right before dart contact & the `50,000 V` arc crack. Layered real CC0/PD Foley (`pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`) for crisp polymer trigger click, pressurized nitrogen capsule POP, twin copper-wire unspool zip, crackling `50 kV` electric plasma arc, authentic `19 Hz` rapid-clicking Taser pulse train, soft deep `72 BPM` lub-dub heartbeat, comedic stiff-plank vinyl crash-mat THUD, and clean 5-second relay cutoff click.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid cutaway nitrogen canister, barbed probes + glowing copper wires, `50 kV` plasma filaments, `19 Hz` cyan motor-nerve pulses, and calm red beating NIH heart. Official channel mark **`"GOYAL S MO X26"`** physically recessed/stenciled on the `-X` side of the safety-yellow polymer housing at `(-0.023, 0.000, 1.352)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 4-Beat Cinematic Architecture (`1..1812` @ `60 fps`, `30.20 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TRIGGER_DARTS` | `1..420` | `0.00–7.00` | Mode B clinical lab macro from `-X` (`52→65→48 mm`): finger pulls Taser trigger (`f=46`), cutaway nitrogen capsule ruptures (`f=138`), blast doors pop and two barbed darts (`0°`/`8°`) streak `+Y` trailing 36-AWG copper wires (`f=144..420`) → **exact `300 ms` BGM silence (`f=402..420`)** | `trigger_pull=46`, `nitrogen_pop=138`, `darts_launch=144`, `wire_zip_start=246`, `bgm_silence_start=402`, `bgm_resume=420` |
| `B2_50KV_ARC_19HZ` | `421..924` | `7.02–15.40` | Tight chest macro (`72→58 mm`): darts contact denim jacket (`f=420`), blinding `50,000 V` violet-white arc jumps straight through thick denim (`f=476..670`), circuit closes dropping to `1,200 V` (`f=716`) and pulsing at exact `19 Hz` (`f=812`) | `dart_contact=420`, `arc_50kv_strike=476`, `voltage_drop_1200v=716`, `pulse_19hz_start=812` |
| `B3_XRAY_NMI_HEART` | `925..1401` | `15.42–23.35` | In-place X-ray torso dive (`64→85 mm`): denim & skin peel translucent (`f=924`), `19 Hz` electric-cyan action potentials hijack motor nerves (`f=996`) locking skeletal muscles between probes (`f=1062`); push into real NIH HuBMAP heart (`f=1180`) beating calmly at `72 BPM` | `xray_dive=924`, `nerve_hijack=996`, `muscle_lock=1062`, `heart_focus=1180`, `heartbeat_lub1=1214` |
| `B4_STATUE_FALL_UNLOCK` | `1402..1812` | `23.37–30.20` | Exterior 3/4 wide pullback (`42→36 mm`, X-ray sealed `0.0`): frozen stiff test dummy tips backward (`+Y`) like a rigid wooden statue (`f=1486`) and lands flat on the royal-blue vinyl gym crash mat (`f=1566`); 5-second cycle shuts off (`f=1608`) and every muscle relaxes cleanly (`f=1710`) | `exterior_pullback=1402`, `statue_tip_start=1486`, `mat_thud=1566`, `taser_cutoff=1608`, `muscle_unlock=1710` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions
- **Firing Line:** `+Y` axis (`X = 0.0`); camera stays strictly on `-X` side (`180°` axis locked) looking toward `+X` / target.
- **Taser CEW (`taser_body_real.glb`, `0.044 × 0.191 × 0.101 m`):** Grounded base at `(0.0, 0.0, 1.280)`, muzzle face at `(0.0, 0.095, 1.350)`; `"GOYAL S MO X26"` stencil on `-X` flank at `(-0.023, 0.000, 1.352)`.
- **Test Dummy (MPFB2 Male facing `-Y`):** Standing feet at `(0.0, 2.400, 0.000)`, chest impact surface at `Y = 2.265 m`; upper barb hits `(0.0, 2.265, 1.350)` (`0°`), lower barb hits `(0.0, 2.265, 1.045)` (`8°` downward, `0.305 m` vertical probe spread).
- **NIH HuBMAP Male Heart (`hra_human_heart.glb`, `0.124 × 0.105 × 0.105 m`):** Seated anatomically at `(-0.028, 2.380, 1.310)` inside the left-center ribcage.
- **Gym Crash Mat (`gym_crash_mat.glb`, `2.015 × 1.599 × 0.215 m`):** Centered behind dummy at `(0.0, 3.350, 0.000)` (`Y = 2.55..4.15 m`, top vinyl surface `Z = 0.215 m`).

---

## 4. Verified Staged Assets (`ASSET_MANIFEST.json`) & QA Hero Frames
- **4K `.exr` HDRI:** Poly Haven `hospital_room_2` (primary Mode B Clinical Lab) + `studio_small_09` (macro catchlight backup).
- **Staged 3D Models (`episodes/how-taser-freezes-body/assets/`):** `taser_body_real.glb` (Printables CC0 5-part CAD), `hra_human_heart.glb` (NIH HuBMAP v1.3), `gym_crash_mat.glb` (Blendkit padded crash mat), plus real `.mhclo` wardrobe (`jacket_denim`, `pants_jeans`, `boots_ankle`, `hair_short04`).
- **2K PBR Textures:** `Plastic013A` (safety-yellow Taser housing), `Plastic012A` (black polymer grip), `Metal057A`/`Metal047A` (36-AWG copper wires & barbs), `denim_fabric`/`denim_fabric_06`, `Tiles107`/`rubber_tiles`, `Leather034D` (blue crash mat vinyl).
- **Audio Samples (`audio/samples/`):** `bgm_how_taser_freezes_body.ogg`, `pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `cc0_sub_braam.wav`, `cc0_howling_wind.wav`, `pd_water_plunge.wav`.
- **QA Hero Frames (`8`):** `(45, 165, 315, 495, 835, 1060, 1265, 1595)`.
