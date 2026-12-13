# PRODUCTION CONTRACT — `how-claymore-mine-works` (#13, V19 Native 4K)

- **Episode Slug:** `how-claymore-mine-works`
- **Title:** How a Claymore Mine Fires Forward Only
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`)
- **Audio Version:** `v1_claymore_mine_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/claymore_contract.py`](src/claymore_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Sun-Dappled Pine Proving Ground (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.9°` golden-afternoon sun filtering through tall pine trunks onto forest-floor needles, timber-and-sandbag cover berm, olive-drab Claymore housing, and downrange plywood silhouettes)**. Zero muddy grey volumetric fog blobs; crisp directional shadows and specular steel highlights.
2. **Hero Signature Money-Shot:** True-scale **M18A1 Claymore Directional Mine** (`216 × 83 × 35 mm`, convex `R = 360 mm` fiberglass-reinforced OD-green housing standing on folding steel scissor legs, front embossed **`"FRONT // GOYAL S MO"`**) linked via continuous firing wire to an **M57 handheld clacker**, delivering a **Continuous Single-World 4-Beat Sequence**:
   - **M57 Clacker Squeeze & Electric Wire Pulse:** Gloved fingers snap the M57 clacker double-click behind the sandbag berm, launching a bright cyan-gold electric pulse down the woodland firing wire straight into the canted top M4 blasting cap.
   - **Solid CNC Wall-Thickness Cutaway (Curved `680 g` C-4 + `700` Steel Balls):** Smooth cutaway exposes the copper M4 blasting cap triggering a supersonic detonation wave across the curved `680 g` C-4 slab packed directly behind `700` gleaming `3.2 mm` steel balls; surface-normal vector streaks prove why the outward convex curve launches every ball straight along its angle, before the front shell seals 100% shut.
   - **Supersonic `60°` Steel-Ball Fan Shredding Plywood Silhouettes:** Directional AgX amber-gold C-4 blast launches all `700` steel balls forward (`+X`) in a razor-sharp `60°` Mach-3.5 fan (`-30°..+30°`), ripping splinters through 5 tactical plywood silhouettes downrange.
   - **Rear Gas Backblast vs. Safe Covered Soldier:** Whip behind the blasted Claymore stakes as hot rear detonation gas & pine dust puff backward (`-X`) and dissipate well short of the timber-and-sandbag berm — **zero steel balls fly backward** toward the covered operator.
3. **Exact Director-Approved Verbatim Script (`74 words`, `26.00 s`, ZERO meta-intros, `en-US-BrianNeural`, `rate = +2%`, `atempo = 1.000`):**
   - **B1 (`0.08–7.66 s`):** *"Squeezing a handheld clacker sends an electric pulse down a long firing wire. It triggers a tiny blasting cap inside a curved Claymore mine."*
   - **B2 (`7.90–16.20 s`):** *"That shock detonates a curved slab of C-4 packed behind 700 steel balls. Because the front curves outward, every ball launches straight along its angle."*
   - **B3 (`16.46–20.14 s`):** *"They rip forward at supersonic speed in a wide 60-degree fan."*
   - **B4 (`20.68–25.03 s`):** *"Hot gas still blasts backward, yet zero steel balls fly toward the covered soldier."*
4. **Orchestral & Real-Foley Sonic Palette:** Crisp tactical woodland strings (contrabass, pizzicato/staccato cello pulse, tremolo strings), tight military percussion (timpani, taiko, snare/woodblock tactical ticks), and surging French horns + brass swell in **E minor / Dorian** (`FluidSynth` + `FluidR3_GM.sf2`, cached to `audio/samples/bgm_how_claymore_mine_works.ogg`) with **exact `300 ms` true digital BGM silence (`f = 966..984`, peak `0.00000`)** right before C-4 detonation; layered real CC0/PD Foley (`cc0_glass_tap.wav`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a/b/c.wav`) for crisp M57 mechanical clacker double-click, electric wire zip, sharp blasting-cap snap, seismic directional C-4 detonation, roaring 700-steel-ball supersonic swarm ripping through plywood silhouettes, and low rear backblast wind puff.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown exclusively through electric wire pulse glow, solid CNC wall-thickness casing cutaway, C-4 detonation front, diegetic surface-normal launch rays, supersonic Mach cones, and splintering plywood targets. Official channel branding **`"FRONT // GOYAL S MO"`** physically embossed on the convex OD-green front plate at `(0.018, 0.000, 0.205)` (zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping cleanly `0.97 s` before video end.

---

## 2. 4-Beat Cinematic Architecture (`1..1560` @ `60 fps`, `26.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_CLACKER_WIRE_CAP` | `1..470` | `0.00–7.83` | Mode C macro (`68→46→72 mm`): gloved hand squeezes M57 clacker behind sandbag berm (`f=18..84`), double-click fires cyan-gold electric pulse (`f=102`) racing down woodland firing wire (`X = -3.60→0.00 m`) into curved OD-green Claymore (`"FRONT // GOYAL S MO"`) and triggering canted M4 blasting cap (`f=324`) | `clacker_squeeze_start=18`, `clacker_click_1=74`, `clacker_click_2=84`, `wire_pulse_start=102`, `wire_pulse_arrive=276`, `blasting_cap_snap=324` |
| `B2_CUTAWAY_C4_CURVE` | `471..984` | `7.85–16.40` | Solid CNC wall-thickness cutaway macro (`68→52 mm`): front/side panel opens (`f=474`), blasting-cap shockwave sweeps curved `680 g` C-4 slab (`f=528`) behind `700` gleaming `3.2 mm` steel balls; outward convex normal launch rays pulse (`f=786`), cutaway seals 100% shut (`f=930`) → **exact `300 ms` BGM silence (`f=966..984`)** | `cutaway_open=474`, `c4_shock_wave=528`, `normal_vectors_show=786`, `cutaway_seal=930`, `bgm_silence_start=966`, `bgm_resume=984` |
| `B3_DIRECTIONAL_DETONATION_FAN` | `985..1244` | `16.42–20.73` | **Climax (`38→36 mm`)**: seismic directional C-4 detonation erupts forward (`f=984`), `700` steel balls rip forward in supersonic `60°` fan (`f=996`) with Mach shock streaks, tearing splinters through 5 tactical plywood silhouettes arrayed across the `60°` proving-ground arc (`f=1098..1158`) | `claymore_detonate=984`, `balls_fan_launch=996`, `plywood_rip_start=1098`, `plywood_rip_peak=1158` |
| `B4_BACKBLAST_SAFE_SOLDIER` | `1245..1560` | `20.75–26.00` | **Payoff (`36→48 mm`)**: camera sweeps smoothly behind smoking Claymore leg-stakes showing hot rear gas & pine dust blasting backward (`-X`, `f=1248`) and dissipating safely (`f=1368`) with zero steel balls flying toward the covered operator peeking calmly over the sandbag berm with the M57 clacker (`f=1446..1560`) | `backblast_plume=1248`, `backblast_dissipate=1368`, `soldier_safe_payoff=1446` |

---

## 3. Canonical World Coordinates & Real Engineering Dimensions (M18A1 Claymore + M57 Clacker)
- **Firing Axis:** `+X` downrange toward targets (`Y = 0.0`, ground plane `Z = 0.0`); rear/safe cover zone is `-X`.
- **M18A1 Claymore Mine:** Center at `(0.000, 0.000, 0.200)` on folded steel scissor legs (`Z = 0.000..0.158`); body `216 mm` wide (`Y`), `83 mm` tall (`Z`), `35 mm` thick (`X`), convex curvature radius `R = 360 mm` facing `+X`; front embossed `"FRONT // GOYAL S MO"` at `(0.018, 0.000, 0.205)`.
- **Internal Payload:** `680 g` curved C-4 slab (`18 mm` thick, rear cavity) + `700` steel ball bearings (`3.2 mm` diameter, `20 × 35` convex matrix facing `+X`) + canted top-right M4 blasting cap at `(-0.002, -0.056, 0.244)`.
- **M57 Firing Device & Covered Berm:** Timber-and-sandbag cover berm at `X = -3.20 m` (`Z = 0.0..0.95 m`); operator behind cover at `(-3.72, 0.00, 0.00)` holding M57 clacker (`105 × 65 × 38 mm`) at `(-3.60, -0.18, 0.72)`; twin-conductor firing wire runs continuously along woodland ground (`Z = 0.015 m`) from berm to Claymore cap.
- **Forward `60°` Target Arc:** 5 plywood tactical silhouettes (`0.50 m × 1.35 m × 0.018 m`) placed at radius `4.60 m` across angles `(-26°, -13°, 0°, +13°, +26°)` (`X = +4.13..+4.60 m`, `Y = -2.02..+2.02 m`).

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K sun-dappled daylight sky).
- **2K Box-Projected PBR Materials:** `painted_metal_shutter` / olive-drab fiberglass casing (`pbr_od_fiberglass`), `Metal009` (steel balls, scissor legs, M57 lever), `brown_mud_leaves_01` / `aerial_rocks_04` (pine-needle woodland proving ground), `plywood` (downrange tactical silhouettes), `fabric_pattern_07` (burlap sandbags).
- **Audio Samples (`audio/samples/`):** `bgm_how_claymore_mine_works.ogg`, `cc0_glass_tap.wav`, `cc0_howling_wind.wav`, `cc0_sub_braam.wav`, `pd_explosion_heavy.wav`, `pd_explosion_blast.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(78, 210, 330, 590, 820, 1005, 1135, 1460)`.
