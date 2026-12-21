# PRODUCTION CONTRACT — S3-01 `how-many-dollar-bills-stop-bullet`

## 1. Zero-Clone Visual & Sonic DNA Lock
- **Episode Slug**: `how-many-dollar-bills-stop-bullet` (`25.00 s`, `1500` frames @ `60 fps`, `1080×1920` 9:16 vertical, Cycles `AgX - Punchy`).
- **Lighting Mode**: **Mode A — Matte Teal Ballistics Studio** (`CYC_TEAL_LINEAR = (0.016, 0.210, 0.286)`) + 4K `studio_small_09.exr` HDRI IBL gated via `LightPath.Is Camera Ray` with smooth radial studio vignette. Warm `4800K` softbox key, warm copper bullet rim, cool studio fill; ALL `AREA`/`POINT` lights set `visible_camera=False, visible_glossy=False, visible_transmission=False`.
- **Hero Set & Real Assets**:
  - **Warm oiled American walnut ballistic test bench** (`wood_table_001` / `Wood051` 2K PBR) + heavy **brushed-steel compression clamp** (`Metal046B` / `Metal009` 2K PBR) with top/bottom CNC platens, 4 corner threaded steel tie-rods, dual knurled Acme compression screws, and clean **physical etched steel depth scale (`0..700` bills, 25/50/100 graduations) + live sliding CNC vernier caliper, progress bar & optical hairline (`hero_depth_caliper.py`)** on the lower front clamp rail (ZERO floating 3D text plaques).
  - **700+ US $1 Bill Brick**: Authentic muted sage-green/ivory cotton-linen bill texture (`dollar_bill_front.png` + `dollar_bill_edge.png` + 2K `rough_linen` normal/roughness weave + currency straps) — NOT plain white paper.
  - **9mm FMJ Bullet**: Extracted `"bullet"` sub-mesh ONLY from staged `assets/bullet_9mm_parabellum.glb` (NEVER brass casing; dull oxidized metallic lead base `(0.12, 0.125, 0.135), Metallic 0.86, Roughness 0.50`) + seamless transition at entry to 2-part **6-petal split copper jacket + gnarled oxidized lead core** (`Mushroom` shape key `0 -> 1`).
  - **Staged GLBs (`assets/`)**: `bullet_9mm_parabellum.glb`, `pistol_glock_9mm.glb`, `high_speed_camera.glb`, `optical_bench_tripod.glb`, `studio_flood_light.glb`.
- **In-World Branding**: Neutral matte-silver 3D **`GOYAL S MO`** stencil (`Emission=0`) bolted cleanly on the front steel clamp base (`|NDC X| <= 0.80`, `NDC Y >= -0.45`, ZERO 2D overlay).
- **Audio & Orchestral DNA**: FluidSynth (`FluidR3_GM.sf2`) tension marimba, pizzicato/cello ostinato, and orchestral percussion in E minor (`audio/samples/bgm_how_many_dollar_bills_stop_bullet.ogg`), exact **`300 ms` digital silence (`peak = 0.00000`)** at `f=1316..1334`, 100% real CC0 WAV Foley (`studio_sfx_engine`, `0` synth violations), mastered via `master_zackd_mix` (`-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO-over-SFX >= +6.5 dB`).

## 2. Locked Verbatim Voiceover (`en-US-BrianNeural`, `rate=+0%`)
> "A 9mm bullet slams straight into a stack of one-dollar bills. Dollar bills aren't paper—they're 75% cotton and 25% linen, just like fabric. Every single bill wraps tough fibers around the nose, draining energy as the bullet mushrooms wider. The front bills explode into confetti, then the stack grabs it tighter and tighter until it finally stops—at 600 dollar bills."

## 3. Single-Scene Continuous World Shot Plan (`1500` frames)
| Shot / Beat | Frames | Time (s) | Lens / f-stop | Action & Diegetic Storytelling | Key Events (`EV`) |
|---|---|---|---|---|---|
| **1A Macro Mute-Test** | `1..78` | `0.00–1.30` | `86→80 mm, f/3.2` | Spinning 9mm copper FMJ bullet (`bullet_9mm_parabellum.glb`) races toward crisp US $1 bill face with feathered Fresnel Mach slipstream (`alpha<=0.11`). | `pistol_fire=4`, `bullet_whiz=12` |
| **1B Front-3/4 Clamped Stack** | `79..258` | `1.32–4.30` | `50→54 mm, f/4.0` | Hard cut (`f=78`) to clamped 700-bill brick + bolted `GOYAL S MO` stencil; 9mm slams Bill #1, exploding fluttering green-ivory cotton confetti shreds. | `front_impact=84`, `front_confetti_1=90` |
| **2A Cutaway Cotton/Linen** | `259..625` | `4.32–10.42` | `54→60 mm, f/4.5` | Hard cut (`f=258`) to in-place CNC cutaway (`Y=-0.008m`): glowing Fresnel rim pulses trace **75% cotton** (`f=360..470`) and **25% linen** (`f=472..565`) layers. | `cutaway_open=259`, `hl_cotton=362`, `hl_linen=474` |
| **2B Fiber Wrap & Mushroom** | `626..964` | `10.43–16.07` | `60→66 mm, f/4.5` | Tight macro tracking dive: tough braided cotton-linen fibers physically wrap & drag around nose as 6-petal copper jacket splits & lead mushrooms wider. | `fiber_wrap_peak=720`, `mushroom_mid=860` |
| **3A Confetti Burst & Squeeze** | `965..1120` | `16.08–18.67` | `54→52 mm, f/4.2` | Dynamic front-3/4 cutaway pullback as front bills explode into dense confetti; compressed stack grips deformed bullet tighter toward 500–600 mark. | `confetti_burst_2=990`, `stack_grip=1095` |
| **3B Climax Stop (600 Bills)** | `1121..1500` | `18.68–25.00` | `56→62→50 mm` | Push-in on 600-bill etched steel mark; **exact `300 ms` digital BGM silence (`f=1316..1334`)** -> dead stop (`f=1326`) with 6-petal split copper + gnarled lead core wedged cleanly at 600 bills, 100 pristine bills behind -> heroic pullback. | `bgm_silence_start=1316`, `bullet_dead_stop=1326`, `bgm_resume=1334` |

## 4. QA Hero Frames & Subtitles
- **QA Hero Frames**: `(28, 66, 98, 175, 290, 415, 515, 740, 890, 1020, 1340, 1465)`
- **Subtitles**: `DejaVuSans-Bold.ttf`, `62 px`, `MarginV=390` (`Y=1530 px`, `NDC Y=-0.562`), natural sentence case, 1–3 word single-line zero-dangling chunks.
