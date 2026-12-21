# PRODUCTION CONTRACT — S3-11 `how-many-toilet-paper-rolls-stop-bullet`

## 1. Zero-Clone Visual & Sonic DNA Lock
- **Episode Slug**: `how-many-toilet-paper-rolls-stop-bullet` (`24.00 s`, `1440` frames @ `60 fps`, `1080×1920` 9:16 vertical, Blender 5.3.0 Cycles `AgX - Punchy`, `AUDIO_VERSION = "v1_tp_rolls_deagle"`).
- **Surprising Scientific Insight (Core Hook & Mid-Video Twist)**:
  - Cheap **1-Ply** toilet paper beats plush **2-Ply** against a **`.50 AE` Desert Eagle**! A dense 1-ply roll packs `~1,000` tightly wound sheets with zero gaps (`~35–45%` more cellulose mass per roll), draining the spinning `12.7 mm` JHP's speed and stopping it dead at **Roll #16**. Softer quilted **2-Ply** feels thicker, but traps more air and less paper—so the bullet **punches straight past the Gold `16` line** until **Roll #26**.
- **Lighting Mode**: **Mode C — Outdoor Golden-Hour Ballistic Range** (`kloofendal_48d_partly_cloudy_puresky_4k.exr` IBL + crisp `0.85°` golden side-sun at **~25° azimuth / 18° elevation**). Low-angle warm sun (`4300K`) carves micro-relief across white embossed paper, kraft cardboard cores, backlit tissue snow clouds, and brushed stainless steel; cool open-sky fill (`7800K`) separates shadows on the **dark charcoal gunmetal twin-lane ballistic bench**. ALL fill/rim/flash `AREA` & `POINT` lights enforce `visible_camera=False, visible_glossy=False, visible_transmission=False` (zero mirror bars).
- **Hero Set & Real Staged Assets (`ASSET_MANIFEST.json`, 100% AWS SageMaker Offline)**:
  - **Hero Weapons**: Dual real sculpted **`.50 AE` Desert Eagle Mark XIXs** (`assets/desert_eagle.blend`, `198,127` verts / `196,735` faces, 4 animation pivots: `DE_Root`, `DE_Slide_Pivot`, `DE_Hammer_Pivot`, `DE_Trigger_Pivot`, normalized `273.1 mm` OAL) clamped in dark gunmetal Ransom ballistic test vises on reciprocating recoil sleds. Live trigger pull (`+16°`), hammer drop (`-52° → 0°`), open-top rear slide kick (`-48 mm` while triangular barrel stays FIXED), and spinning rebated-rim `.50 AE` brass case ejection.
  - **Parallel Twin-Lane "Pass-16" Gunmetal Ballistic Bench**: Heavy charcoal gunmetal (`Metal048B` + `Metal009` 2K PBR) dual-lane bench on weathered range concrete pad (`concrete_floor_worn_001`) facing a sculpted `128×128` sunlit earthen berm (`dirt_floor`).
    - **Lane 1 (Front — Dense 1-Ply, `Y = 0.000 m`)**: `18` tight 1-ply rolls (`112 mm OD × 102 mm H`, `Paper001` 2K PBR + `Cardboard002` `44 mm` kraft core, 18-ring zero-gap cutaway). Stops dead at **Roll #16** (`X = 1.745 m`).
    - **Lane 2 (Parallel Back — Fluffy 2-Ply, `Y = +0.260 m`)**: `28` plush quilted 2-ply rolls (`116 mm OD × 102 mm H`, `Paper003` + `terry_cloth` 2K PBR + `Cardboard002` core, 8-ring dimpled air-pocket cutaway). Blasts straight past the **Gold `16` gate** and stops dead at **Roll #26** (`X = 2.965 m`).
  - **Physical Zero-Parallax Vernier Caliper Rails & Stop Gates (ZERO Floating Text Plaques)**: Machined stainless graduated rails (`5, 10, 16, 20, 26`) with live cyan→gold tracking sliders, flush deck-trace L-guides, an anodized **Gold `16` transverse gate bar** bridging both lanes, and a machined **Gold/Crimson `26` stop gate** on Lane 2.
  - **In-World Branding**: Neutral matte-silver bolted **`GOYAL S MO`** plates (`Emission = 0.0`, `Brand_GoyalSMo` at `X = 0.250 m` for front-3/4 + Gun 2 shots and `Brand_GoyalSMo_Payoff` at `X = 2.355 m` for the 16-vs-26 payoff; verified `|NDC X| <= 0.82, NDC Y >= -0.44`, ZERO 2D watermark overlay).
- **Audio & Orchestral DNA (`audio/`)**:
  - **Orchestral BGM (`gen_bgm.py`)**: Real FluidSynth (`FluidR3_GM.sf2`) in **D minor** (`audio/samples/bgm_tp_rolls.ogg`), enforcing exact **`300 ms` digital silence (`peak = 0.00000`)** across `EV["bgm_silence_start"]=1266 .. EV["bgm_resume"]=1284` (`21.100–21.400 s`) right before `"26."`.
  - **100% Real CC0 Foley (`gen_sfx.py`)**: Exclusively via `studio_sfx_engine` (`audit_sfx_script()` = `0` synth violations) locked `±1f` to `EV`.
  - **Broadcast Mix (`master_zackd_mix`)**: `en-US-BrianNeural`, `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO-over-SFX >= +6.5 dB` during speech.

## 2. Verified Physics & Ballistics Constants (SSOT: `src/tp_contract.py`)
| Parameter | Verified Real Value |
|---|---|
| Firearm | IMI / Magnum Research **Desert Eagle Mark XIX .50 AE** (6" / `152.4 mm` fixed polygonal barrel, `273.1 mm` OAL, `1.996 kg`) |
| Cartridge / Projectile | **`.50 AE` 300-grain (`19.44 g`) Jacketed Hollow Point (JHP)**, `12.7 mm` (`0.500 in`) OD, `32.6 mm` rebated-rim brass case |
| Muzzle Velocity / Energy | **`~440 m/s`** (`1,445 fps`), **`~1,900 J`** (`1,400 ft·lb`), SAAMI max `36,000 psi`, `1:19"` RH rifling spin |
| Roll Geometry | `102 mm` height × `112 mm` (1-ply) / `116 mm` (2-ply) OD, `44 mm` OD (`1.2 mm` wall) kraft cardboard inner core |
| Lane 1 — Dense 1-Ply | `~1,000` tightly wound sheets/roll, zero air gaps → **Dead stop at Roll #16** (`X = 1.745 m`) |
| Lane 2 — Fluffy 2-Ply | `~300` quilted embossed sheets/roll, wide dimpled air pockets → **Punches past 16, dead stop at Roll #26** (`X = 2.965 m`) |
| Stopping Mechanism | Spinning `12.7 mm` JHP scoops shredded tissue into a **rotating cellulose brake plug** ahead of its nose, multiplying drag (`F_drag ∝ ρ·A_eff·v²`) until velocity drops to zero. |

## 3. Verbatim User-Locked Voiceover Script (`24.00 s` = `1440` frames, `en-US-BrianNeural`)
> **Locked Verbatim Script (`voice_manifest.json`, `AUDIO_VERSION = v1_tp_rolls_deagle`, exact `300 ms` silence `21.10–21.40 s` before `"26."`)**:
> 1. `b1_hook` (`0.06–4.50 s`, `+3%`): *"A .50-caliber Desert Eagle fires straight into a row of toilet paper rolls."*
> 2. `b2_explode` (`4.58–9.78 s`, `+3%`): *"The first rolls explode into snow, while hundreds of tight paper layers drag against the spinning bullet."*
> 3. `b3_single_ply` (`9.88–14.78 s`, `+3%`): *"Packed with zero gaps, dense single-ply rolls drain its speed and stop it dead at 16."*
> 4. `b4_two_ply` (`14.90–18.83 s`, `+3%`): *"Softer two-ply rolls feel thicker, but trap more air and less paper—"*
> 5. `b5_punch` (`18.89–21.10 s`, `+3%`): *"so the bullet punches straight through until roll"*
> 6. `b6_climax_26` (`21.40–22.16 s`, `+0%`): *"26."*

## 4. Single-Scene Continuous World Shot Plan (`1440` frames @ `60 fps`)
- **Hard-Cut Pre-Frames (`CONSTANT` interpolation, ZERO swoops)**: `HARD_CUT_PRE_FRAMES = (84, 274, 398, 710, 894, 1137, 1227)`

| Shot / Subshot | Frames | Time (s) | Lens / f-stop | Action & Diegetic Storytelling (Zero Void Teleports) | Key Events (`EV`) |
|---|---|---|---|---|---|
| **S1 Macro Deagle Fire** | `1..84` | `0.00–1.40` | `46→44 mm, f/5.0` | Full chrome `.50 AE` Desert Eagle in Ransom vise: trigger pulls, hammer drops, molten amber fireball erupts while fixed barrel holds steady, slide kicks `-48 mm`, spinning brass casing ejects, and `12.7 mm` JHP streaks toward Roll #1. | `shot1_hammer=10`, `shot1_fire=18`, `shot1_casing=32` |
| **S2 Front-3/4 Roll Impact** | `85..274` | `1.42–4.57` | `46→50 mm, f/5.6` | Front-3/4 gunmetal twin-lane bench reveal with bolted `GOYAL S MO` plate (`X = 0.250 m`) & both lanes. Bullet slams into Roll #1 (`f=96`) and tears through Rolls #1–#4, throwing backlit shredded tissue. | `shot1_impact=96` |
| **S3 Snow Explosion** | `275..398` | `4.58–6.63` | `52→56 mm, f/5.6` | High-speed sunlit snow burst as the first rolls explode into swirling golden-backlit tissue ribbons & flakes along Rolls #2–#8. | `roll_explode_snow=323` |
| **S4 X-Ray Layer Drag** | `399..710` | `6.65–11.83` | `66→70 mm, f/22` | Orthogonal **zero-parallax** in-place 18-ring spiral cutaway (**Money-Shot #1**): rotating cellulose brake plug builds ahead of the spinning JHP as tight single-ply layers (`HL_1Ply` warm amber pulse) grip with zero gaps; live Vernier caliper tracks abreast. | `xray_cutaway_open=399`, `paper_drag_peak=496`, `hl_single_ply=622` |
| **S5 Lane 1 Gold 16 Stop** | `711..894` | `11.85–14.90` | `64→62 mm, f/36` | Orthogonal **zero-parallax** deceleration & dead-stop lock inside Roll #16 (`X = 1.745 m`) directly aligned with the **Gold `16` transverse gate** (`f=849`), Vernier gauge cleanly above subtitles (`NDC Y >= -0.24`). | `lane1_decel_grip=745`, `lane1_stop_16=849` |
| **S6A 1-Ply vs 2-Ply Compare** | `895..1137` | `14.92–18.95` | `42→44 mm, f/8.0` | Elevated twin-lane cutaway (**Money-Shot #2**): dense 18-ring 1-ply (warm amber) directly in front of lofty quilted 8-ring 2-ply with glowing ice-cyan dimpled air pockets (`HL_2Ply_Air`). | `hl_two_ply_air=1031` |
| **S6B Gun 2 Blast Past 16** | `1138..1227` | `18.97–20.45` | `40→44 mm, f/8.0` | Hard cut (`1137→1138`) to Gun 2 firing `.50 AE` down Lane 2 (`f=1138`), slamming 2-ply Roll #1 (`f=1175`), and **blasting straight past the Gold `16` transverse gate (`f=1214`)** while Lane 1 sits stopped at `16`. | `shot2_fire=1138`, `shot2_casing=1150`, `shot2_impact=1175`, `shot2_pass_16=1214` |
| **S7 Gold 26 Climax & Payoff** | `1228..1440` | `20.47–24.00` | `64→60→27 mm` | Orthogonal **zero-parallax** Roll #26 chase (Lane 1 ended at `X=2.05 m`, zero occlusion) → **exact `300 ms` digital BGM silence (`f=1266..1284`)** → Gold `26` dead-stop lock (`f=1284`, `X=2.965 m`) → rising crane pullback to full 16-vs-26 twin-lane payoff (`f=1392..1440`) showcasing centered `GOYAL S MO` plate (`X=2.355 m`). | `bgm_silence_start=1266`, `lane2_stop_26=1284`, `bgm_resume=1284`, `payoff_settle=1392` |

## 5. Framing QA, Hero Frames & Pixel-Locked Subtitles
- **QA Hero Frames (12 frames)**: `(22, 68, 128, 336, 510, 660, 862, 1050, 1146, 1214, 1296, 1416)`
- **Framing Guarantees (`src/verify_framing.py` & `src/build_tp_scene.py --dry-run`)**:
  - Active hero 8-corner AABB strictly inside `|NDC X| <= 0.86, -0.52 <= NDC Y <= 0.72`; Gun 1 & Gun 2 muzzle alignment `<= 2.0 mm`; zero camera-to-hero or caliper raycast occlusions (`ray_occlusions == 0`).
  - Zero-parallax caliper alignment (`|dx| <= 0.015`) on orthogonal frames `(510, 660, 862, 1296)` with caliper rail bottom strictly `NDC Y >= -0.44` (clear of subtitles at `-0.562`).
  - `GOYAL S MO` front (`X=0.250 m`) & payoff (`X=2.355 m`) plates neutral matte metal (`Emission = 0.0`), 100% unclipped inside `|NDC X| <= 0.82, NDC Y >= -0.44` with zero half-clipped letters on any frame.
- **Pixel-Locked Subtitles (`subtitles/subtitles.ass`)**: `1080×1920`, `DejaVuSans-Bold.ttf`, `62 px`, `margin_v = 390` (`NDC Y = -0.562`), natural sentence case, 1–4 word single-line chunks, `#FFFFFF` fill + `4 px` `#000000` outline, zero boxes, clear during silent payoff hold (`22.16–24.00 s`).
- **Modularity & Cloud GPU Law**: ALL episode files strictly `<= 350` lines. ZERO local CPU Cycles renders; ALL visual QA & final renders run on AWS SageMaker GPU (`scripts/run_qa_generic.py`, `scripts/run_720p_generic.py`, `src/sm_turbo_4k.py`).
