# PRODUCTION CONTRACT — `how-grenade-launcher-works` (#19, V19 Native 4K)

- **Episode Slug:** `how-grenade-launcher-works`
- **Title:** How a Grenade Launcher Works
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1680` frames (`28.00 s`)
- **Audio Version:** `v1_grenade_launcher_28s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/grenade_contract.py`](src/grenade_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sunlit Hillside Firing Range** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.9°` high-sun directional shadows across sculpted `128×128` grassy/rocky hillside berms, weathered range concrete firing pad, 5-meter plywood close-range test barrier, and 22-meter sandbagged impact berm). All cutaway internals happen **in-place inside the same sunlit 3D firing range** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **M203 40×46mm Low-Velocity Grenade Launcher (`12 in / 305 mm` rifled barrel, `"GOYAL S MO 40MM"` stenciled on left anodized barrel shroud)** demonstrating the dual-chamber high-low propulsion physics & centrifugal spin-arming safety fuze in one continuous world:
   - **35,000 PSI Sealed Inner Copper Cup Ignition** (macro trigger pull & firing-pin strike -> solid CNC breech cutaway exposes high-pressure copper propellant cup erupting in AgX amber-gold plasma),
   - **6-Port Vent Bleed into Wide 3,000 PSI Low-Pressure Chamber** (instead of slamming the grenade base, high-pressure gas meters smoothly through 6 calibrated radial vent holes, dropping `>10×` to `3,000 PSI` -> cutaway seals 100% before the iconic hollow **"THOOMP"** gentle shoulder push),
   - **3,600 RPM Rifled Barrel Spin, 15m Centrifugal Safety Weights & 5m Close-Range Plywood BONK Dud** (6-groove rifling spins the 40mm projectile to `3,600 RPM` -> **exact `300 ms` `0.00000` BGM silence** -> spinning force flings internal brass safety weights outward with a razor-sharp **CLICK** past **15 meters** for a distant 22m armed sandbag puff, contrasted immediately with a comedic 5m close-range plywood **BONK** dud bounce that does NOT explode!).
3. **Exact Director-Approved Verbatim Script (`80 words`, `28.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +10%`, `atempo = 1.000`):**
   - **B1 (`0.06–6.85 s`):** *"Pulling a grenade launcher's trigger ignites powder inside a sealed high-pressure cup. Pressure spikes to 35,000 pounds per square inch."*
   - **B2 (`7.12–17.38 s`):** *"Instead of slamming the grenade, gas bleeds slowly through small vent holes. It fills a wide low-pressure chamber at just 3,000 PSI. That drop turns brutal recoil into a gentle shoulder push."*
   - **B3 (`17.60–27.00 s` + `1.00 s` dud-bounce payoff):** *"Rifled grooves spin the 40-millimeter grenade down the barrel. Spinning force flings safety weights outward, arming it past 15 meters. Hit anything closer, and it will not explode."*
4. **Orchestral & Real-Foley Sonic Palette:** Original punchy **D-Minor / A-Phrygian tactical orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_grenade_launcher_works.ogg`) featuring Contrabass, driving Cello ostinato, Tremolo Strings, French Horns, Low Brass/Trombones, Timpani, Tactical Taiko, and Military Snare with **exact `300 ms` true digital BGM silence (`f = 1242..1260`, `20.700..21.000 s`, peak `0.00000`)** right before the 15-meter spin-arming click / close-range dud reveal; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`) synced `±1f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely through solid CNC machined barrel/cartridge cutaways, glowing 6-port gas bleed jets, rifled rotating band engagement, and brass centrifugal safety weights. Official channel mark **`"GOYAL S MO 40MM"`** physically stenciled in matte tactical white along the left anodized barrel heatshield (`local (0.165, -0.029, 1.445)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`).

---

## 2. 3-Beat Cinematic Architecture (`1..1680` @ `60 fps`, `28.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TRIGGER_HIGH_PRESSURE_CUP` | `1..420` | `0.00–7.00` | Mode C Hillside Range (`82→98 mm`): `1A (1..110)` macro Mute Test on M203 trigger pull (`f=73`), firing pin strike (`f=91`) & `"GOYAL S MO 40MM"` barrel stencil; `1B (111..240)` solid CNC breech cutaway opens (`f=111`) revealing inner copper propellant cup ignition; `1C (241..420)` pressure spikes to `35,000 PSI` (`f=286`) | `trigger_pull_click=73`, `firing_pin_ignite=91`, `cutaway_open=111`, `high_pressure_spike=286` |
| `B2_HIGH_LOW_VENT_CHAMBER_LAUNCH` | `421..1050` | `7.02–17.50` | High-Low Propulsion (`95→48 mm`): `2A (421..650)` gas bleeds slowly through 6 small radial vent holes (`f=526`); `2B (651..868)` fills wide outer low-pressure chamber (`f=664`) at `3,000 PSI` (`f=776`) before cutaway seals 100% (`f=864`); `2C (869..1050)` exterior sunlit hillside hollow **"THOOMP"** launch (`f=935`) & gentle `32 mm` shoulder push (`f=983`) | `vent_gas_bleed=526`, `low_chamber_fill=664`, `low_pressure_3000=776`, `cutaway_close=864`, `thoomp_launch=935`, `gentle_shoulder_push=983` |
| `B3_RIFLED_SPIN_ARMING_DUD_PAYOFF` | `1051..1680` | `17.52–28.00` | **Hero Climax & Comedic Dud Payoff (`82→42→52 mm`)**: `3A (1051..1260)` rifled 6-groove barrel cutaway spins 40mm grenade to `3,600 RPM` (`f=1057`), building into **exact `300 ms` `0.00000` BGM silence (`f=1242..1260`)**; `3B (1261..1494)` tracking flight (`f=1261`), centrifugal brass safety weights fling outward (`f=1304`) with crisp **CLICK** at `15 m` (`f=1389`) -> distant `22 m` armed sandbag puff (`f=1468`); `3C (1495..1680)` close-range `5 m` plywood test strikes with comedic hollow wooden **BONK** (`f=1533`) & harmless grass bounce | `rifled_barrel_spin=1057`, `bgm_silence_start=1242`, `bgm_resume=1260`, `spin_flight_start=1261`, `safety_weights_fling=1304`, `arming_click_15m=1389`, `distant_sandbag_puff=1468`, `close_range_dud_cut=1495`, `plywood_bonk_dud=1533` |

---

## 3. Canonical World Coordinates & Verified M203 `40×46mm` Engineering Specs
- **Sunlit Hillside Firing Range:** Weathered concrete pad at `Z = 0.00 m`, sculpted `128×128` grassy/rocky hillside backdrop rising cleanly behind `Y = +12..+45 m` and downrange backstop berm at `X = +22.0..+32.0 m`; camera strictly on `-Y` looking `+Y` (180° axis).
- **M203 Grenade Launcher (`BREECH_POS = (0.0, 0.0, 1.42)`, barrel along `+X`):** `12 in (305 mm)` rifled aluminum barrel (`40 mm` bore, 6 right-hand grooves, `1:48 in` twist), shoulder stock butt at `(-0.34, 0.0, 1.42)`, trigger guard at `(-0.08, 0.0, 1.33)`, **`"GOYAL S MO 40MM"`** stenciled cleanly on left barrel heatshield at `(0.165, -0.029, 1.445)`.
- **M406/M433 `40×46mm LV` High-Low Cartridge & M551 Spin-Arming Fuze:**
  - High-pressure inner copper propellant cup (`X = 0.004..0.028 m`): peak **`35,000 PSI` (`241 MPa`)**.
  - **6 calibrated radial vent ports** (`X = 0.026 m`, `60°` spacing) meter expanding gas into wide outer low-pressure chamber (`X = 0.026..0.056 m`): **`3,000 PSI` (`20.7 MPa`)**, launching projectile at `~76 m/s (250 fps)` with gentle `<= 32 mm` shoulder recoil.
  - Rifled 6-groove barrel imparts **`~3,600 RPM`** (`60 rev/s`) spin -> centrifugal force flings internal brass **safety weights** outward `6.5 mm`, rotating the detonator rotor `90°` into armed alignment past **`15 meters`** (nominal `14–27 m` minimum arming window).
- **Downrange Targets:** `5.0 m` close-range plywood barrier at `(5.0, 0.0, 1.28)` (unarmed **BONK** dud bounce) and `22.0 m` sandbagged range berm at `(22.0, 0.0, 0.95)` (armed explosive dirt/smoke puff).

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sunlit hillside sky).
- **2K Box-Projected PBR Materials:** `aerial_rocks_04` (sunlit hillside firing range berm), `concrete_floor_worn_001` (firing pad), `Metal009`/`Metal046B`/`Metal038` (parkerized/anodized M203 receiver, rifled barrel, CNC cutaway & 40mm casing), `Metal048A`/`Metal017` (high-pressure copper cup, gold ogive & brass safety weights), `hessian_230` (22m sandbag berm), `plywood` (5m close-range dud test barrier).
- **Audio Samples (`audio/samples/`):** `bgm_how_grenade_launcher_works.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(54, 324, 540, 792, 954, 1152, 1398, 1560)`.
