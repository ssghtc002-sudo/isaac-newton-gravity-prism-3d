# PRODUCTION CONTRACT — `how-c4-explosive-works` (S2-22, V19 Native 4K)

- **Episode Slug:** `how-c4-explosive-works`
- **Title:** How C-4 Explosive Works (Fire vs Shockwave)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1680` frames (`28.00 s`)
- **Audio Version:** `v1_c4_explosive_28s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/c4_contract.py`](src/c4_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).
- **Educational Safety Boundary:** Strictly high-level chemistry & detonation physics (thermal vs supersonic shockwave activation energy). ZERO DIY synthesis, ZERO chemical precursor recipes, ZERO fabrication instructions.

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Open Concrete Demolition Test Range** (`kloppenheim_06_puresky` 4K `.exr` HDRI + crisp `0.9°` high-sun desert shadows across sculpted `128×128` rocky desert proving-pad terrain, reinforced concrete test bench, blast bunker wall, and heavy steel W12×65 I-beam demolition target). All molecular cutaways occur **in-place inside the same sunlit 3D demolition range** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **M112 Composition C-4 Block (`280 × 51 × 38 mm`, `1.25 lb / 570 g`, olive-drab wrapper stenciled `"M112 // GOYAL S MO"` half-peeled to expose matte-white putty)** demonstrating why slow fire/impact fails while a supersonic blasting-cap shockwave succeeds:
   - **Beat 1 — Blowtorch Flame vs Calm Candle-Wax Burn:** Roaring blue propane flame kisses the exposed white putty (`f=24`), which merely flickers calmly like candle wax (`f=137`) with zero detonation.
   - **Beat 2 — Heavy Sledgehammer Smash & RDX Crystal Lattice Cutaway:** Forged steel robotic test sledgehammer smashes and dents the white putty by `7 mm` (`f=297`, `5f` dead-blow dwell `f=297..302`) with zero blast; camera dives in-place inside a smooth beveled cutaway (`f=445`) showing tightly interlocked RDX (`91%`) crystal rings vibrating calmly under slow energy (`f=603`) without breaking.
   - **Beat 3 — Brass Blasting Cap & `8,092 m/s` Supersonic Shockwave Chain Reaction:** Machined brass/aluminum blasting cap seats inside the putty (`f=824`); electric spark bridges the filament (`f=919`) into **exact `300 ms` (`18f`) `0.00000` digital BGM silence (`f=949..967`, `15.817..16.117 s`)**; cap fires a blazing electric-white supersonic shockwave (`f=967`) ripping past **`8,092 m/s`** (`f=1128`), snapping every glowing RDX molecular bond simultaneously (`f=1262`).
   - **Beat 4 — Crushing Gas Wall & Steel I-Beam Shear Payoff:** Cutaway seals 100% (`f=1339`); wide concrete proving-pad pull-back shows the solid brick flashing instantaneously (`f=1363`) into an AgX molten amber-gold detonation wave ringed by a thin feathered open-lathe supersonic condensation ring, cleanly shearing the heavy steel I-beam (`f=1495`) across sunlit desert dust.
3. **Exact Director-Approved Verbatim Script (`83 words`, `28.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +8%`, `atempo = 1.000`):**
   - **B1 (`0.06–3.49 s`):** *"Hold a blowtorch to C-4, and it calmly burns like candle wax."*
   - **B2 (`3.74–11.36 s`):** *"Even a heavy sledgehammer blow won't make this plastic explosive detonate. Fire and impact move too slowly to snap its tightly locked molecules."*
   - **B3 (`11.56–22.35 s`):** *"Instead, a tiny metal blasting cap sits pressed inside the putty. When sparked, that cap fires a supersonic shockwave straight through the brick. Ripping past eight thousand meters per second, it breaks every bond at once."*
   - **B4 (`22.54–26.20 s` + `1.80 s` roaring I-beam shear payoff):** *"In microseconds, the solid brick turns into a crushing wall of gas."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **E-Minor / B-Phrygian industrial demolition orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_c4.ogg`) featuring Contrabass, driving Cello ostinato, Pizzicato/Vibraphone molecular lattice pulse, Tremolo Strings, French Horns, Low Trombones, Choir Aahs, Timpani, Taiko, and Military Snare with **exact `300 ms` `0.00000` digital BGM silence (`f=949..967`, `15.817..16.117 s`)** right before blasting-cap detonation; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a/b/c.wav`) synced `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; mechanics shown purely via solid beveled cutaways, vibrating vs shattering RDX crystal lattice rings, electric-white supersonic shock plane, and feathered open-lathe condensation ring. Official channel mark **`"M112 // GOYAL S MO"`** physically stenciled in matte tactical white along the olive-drab C-4 wrapper sleeve (`BRAND_LOCAL_OFFSET = (-0.078, -0.026, 0.946)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `> 1.5 s` early on the detonation finale.

---

## 2. 4-Beat Cinematic Architecture (`1..1680` @ `60 fps`, `28.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_TORCH_FLAME_TEST` | `1..222` | `0.00–3.70` | Mode C Sunlit Concrete Table (`68→70→68 mm`): `1A (1..108)` macro Mute Test on blue blowtorch flame kissing white C-4 beside `"M112 // GOYAL S MO"` sleeve; `1B (109..222)` calm orange candle-wax burn with zero explosion | `torch_ignite=24`, `wax_burn_calm=137` |
| `B2_HAMMER_IMPACT_AND_MOLECULES` | `223..688` | `3.72–11.47` | Sledgehammer & RDX Cutaway (`54→58→60→88 mm`): `2A (223..440)` robotic steel sledgehammer swings down (`f=245`) and dents putty flat (`f=297`, `7 mm` dead-blow dwell `f=297..302`); `2B (441..688)` in-place cutaway opens (`f=445`) showing tightly locked RDX crystal chains vibrating safely (`f=603`) | `hammer_swing_start=245`, `hammer_impact=297`, `cutaway_open=445`, `molecules_vibrate=603` |
| `B3_BLASTING_CAP_SHOCKWAVE` | `689..1344` | `11.48–22.40` | Blasting Cap & `8,092 m/s` Shock Front (`80→84→76 mm`): `3A (689..906)` brass blasting cap seats inside putty (`f=824`); `3B (907..1344)` electric spark (`f=919`) -> **exact `300 ms` `0.00000` BGM silence (`f=949..967`)** -> supersonic shockwave launches (`f=967`), rips brick at `8,092 m/s` (`f=1128`), snaps every bond (`f=1262`), cutaway seals 100% (`f=1339`) | `cap_insert_click=824`, `blasting_cap_spark=919`, `bgm_silence_start=949`, `bgm_resume=967`, `shockwave_launch=967`, `shockwave_8092_rip=1128`, `bonds_snap_cascade=1262`, `cutaway_close=1339` |
| `B4_STEEL_BEAM_DETONATION_PAYOFF` | `1345..1680` | `22.42–28.00` | **Hero Demolition Climax (`42→32 mm`)**: `4A (1345..1524)` wide concrete proving-pad pull-back — C-4 flashes instantaneously (`f=1363`) into AgX amber-gold detonation wave + feathered supersonic condensation ring (fades to `0.0` before lens pass by `f=1460`); `4B (1525..1680)` massive steel I-beam shears cleanly (`f=1495`) across sunlit desert dust | `c4_detonation_boom=1363`, `steel_beam_shear=1495` |

---

## 3. Canonical World Coordinates & Verified Demolition Physics
- **Open Concrete Demolition Test Range:** Concrete pad `Z = 0.00 m`, sculpted `128×128` rocky desert berm rising behind `Y = +8..+45 m`, blast bunker retaining wall at `Y = +3.80 m`; camera strictly on `-Y` looking `+Y` (180° axis).
- **M112 C-4 Block (`C4_POS = (0.0, 0.0, 0.945)` on Concrete Bench `Z = 0.92 m`):** `280 × 51 × 38 mm` (`1.25 lb / 570 g`), `91%` RDX + `9%` polyisobutylene plasticizer, detonation velocity **`8,092 m/s` (`~18,100 mph`)**, olive-drab wrapper stencil **`"M112 // GOYAL S MO"`** at `(-0.078, -0.026, 0.946)`.
- **Test Apparatus & Target:** Propane blowtorch nozzle `(0.148, 0.0, 1.018)`, robotic sledgehammer pivot `(1.012, 0.0, 1.072)`, brass/aluminum blasting cap `(0.008, 0.0, 0.964)`, heavy steel W12×65 I-beam column at `(0.0, 0.240, 1.180)`.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloppenheim_06_puresky` (4K bright open-sky daylight).
- **2K Box-Projected PBR Materials:** `aerial_rocks_04` (desert range terrain), `concrete_floor_worn_001` (concrete demolition pad & bench), `Metal009` / `Metal049A` / `Metal017` / `Metal038` (blowtorch, robotic hammer, brass & aluminum blasting cap), `Fabric018` (olive-drab M112 wrapper sleeve), `rusty_metal_02` (weathered steel I-beam demolition target).
- **Audio Samples (`audio/samples/`):** `bgm_c4.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(48, 168, 300, 618, 834, 1176, 1398, 1548)`.
