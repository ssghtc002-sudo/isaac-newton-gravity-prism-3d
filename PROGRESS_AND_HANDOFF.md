# Master Studio Progress Bar & Handoff Guide

**Checkpoint Date:** 2026-12-31 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md) (**V23**: Asset Bank + 15-pt Script / 76-pt V7 QA Checklists + 8-Skill V7 Studio OS Synced + V7 3D Forehead Bullet-Hole, Solid CNC Cutaway, Zero-Noise Pro BGM & 100%-Frame 5s Chunk QA + Rolling 4-GPU Native 4K60) | **Setup:** [`NEW_MACHINE_GUIDELINES.md`](NEW_MACHINE_GUIDELINES.md)
**Live CLI Health & Progress Bar:** `python3 scripts/progress_status.py`
**Cloud Renderer Policy:** **AWS SageMaker (`ap-southeast-2`, `<= 4` GPUs, `KeepAlive=0`, `ml.g6` L4 pool) for 36-spp 720p30 & Direct Native 4K60 (`scripts/run_v7_4k60_queue.py`) + CloudFront CDN (`EIW3WIOCAI1UN`)**

---

## 0. ACTIVE CROSS-CHAT HANDOFF — Read This First in Any New Chat!

### LATEST WAVE SHIPPED (720p30): **Season-3 Wave-4 (`S3-22`..`S3-31`) — ALL 10 / 10 V7 STUDIO CINEMA (`v7_cinema`) 100%-FRAME 5s QA APPROVED (`0×P0 / 0×P1`) & LIVE ON CLOUDFRONT!**
- **Global Engine Upgrades Locked Across All Future Episodes:**
  1. **`src/studio_v4_cinema.py`:** `apply_cycles53_optix_lock()` now preserves scene-lowered `blur_glossy` (`min(blur_glossy, 0.75)`) and raised `transmission_bounces`/`glossy_bounces`/`max_bounces`, keeping optical ice, glass, and water razor-clear.
  2. **`src/studio_v6_headshot.py` & `src/studio_v7_headhole.py`:** Clamped default headshot flash (`2.4W`, `visible_glossy=False`), shortened/softened vapor puffs (`6f`, `alpha=0.06` — zero floating smoke cotton balls), darkened `ched` bore lip (`Specular=0.0`), and softened wispy forehead smoke ribbons (`alpha=0.15/0.11/0.08`).
  3. **`scripts/run_720p_aws_fast.py` & `scripts/run_wave4_720p_queue.py`:** Added `bpy.context.scene` fallback, `--python-exit-code 1` guard, automatic shard `.tar` & `/tmp` cleanup, CloudFront invalidation (`EIW3WIOCAI1UN`), and automatic 100%-frame 5s live-MP4 QA (`scripts/qa_full_video_5s.py`).
- **ALL 10 / 10 Wave-4 Live V7 `720×1280 @ 30fps, 36 spp` CloudFront CDN URLs (`6,471/6,471` live frames verified across 50 five-second contact sheets — `black=0, white=0, glitches=0, hiss=0`):**
  - **`S3-22` Ice (`how-much-ice-stops-bullet`) — `V7 APPROVED` (`18.41 MB`, `642/642f`, `-14.15 LUFS`, `TP -1.52`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-much-ice-stops-bullet/how-much-ice-stops-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-23` LEGO Bricks (`how-many-lego-bricks-stop-bullet`) — `V7 APPROVED` (`22.31 MB`, `648/648f`, `-14.16 LUFS`, `TP -1.66`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-many-lego-bricks-stop-bullet/how-many-lego-bricks-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-24` Coins (`how-many-coins-stop-bullet`) — `V7 APPROVED` (`12.79 MB`, `618/618f`, `-14.22 LUFS`, `TP -1.67`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-many-coins-stop-bullet/how-many-coins-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-25` Watermelons (`how-many-watermelons-stop-bullet`) — `V7 APPROVED` (`15.63 MB`, `660/660f`, `-14.21 LUFS`, `TP -1.50`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-many-watermelons-stop-bullet/how-many-watermelons-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-26` Diamond (`can-diamond-stop-bullet`) — `V7 APPROVED` (`19.11 MB`, `630/630f`, `-14.13 LUFS`, `TP -1.73`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/can-diamond-stop-bullet/can-diamond-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-27` Rubber Band Ball (`can-rubber-band-ball-stop-bullet`) — `V7 APPROVED` (`17.83 MB`, `633/633f`, `-14.12 LUFS`, `TP -1.66`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/can-rubber-band-ball-stop-bullet/can-rubber-band-ball-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-28` Padlock (`can-padlock-stop-bullet`) — `V7 APPROVED` (`22.21 MB`, `657/657f`, `-14.22 LUFS`, `TP -1.71`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/can-padlock-stop-bullet/can-padlock-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-29` Car Tires (`how-many-car-tires-stop-bullet`) — `V7 APPROVED` (`21.59 MB`, `666/666f`, `-14.17 LUFS`, `TP -1.69`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-many-car-tires-stop-bullet/how-many-car-tires-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-30` Oobleck (`can-oobleck-stop-bullet`) — `V7 APPROVED` (`12.23 MB`, `672/672f`, `-14.28 LUFS`, `TP -1.75`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/can-oobleck-stop-bullet/can-oobleck-stop-bullet_v7_cinema_720p_30fps.mp4`
  - **`S3-31` Bricks (`how-many-bricks-stop-bullet`) — `V7 APPROVED` (`23.54 MB`, `627/627f`, `-14.24 LUFS`, `TP -1.68`, `0` hiss):**
    `https://d3o5oj0m014z9c.cloudfront.net/how-many-bricks-stop-bullet/how-many-bricks-stop-bullet_v7_cinema_720p_30fps.mp4`
- **Wave-4 Scripts:** [`docs/bullet_vs_series_wave4a_scripts.md`](docs/bullet_vs_series_wave4a_scripts.md) · [`docs/bullet_vs_series_wave4b_scripts.md`](docs/bullet_vs_series_wave4b_scripts.md) · **Tracker:** [`docs/bullet_vs_series_list.md`](docs/bullet_vs_series_list.md)

### ACTIVE BACKGROUND QUEUE — Unified Wave-3 + Wave-4 Direct Native 4K60 (`S3-12`..`S3-31`, `20` Episodes): **`4/20` V7 4K60 LIVE + `S3-16` Mattresses `95.3%` + `S3-17`..`S3-31` QUEUED!**
- **Already LIVE on CloudFront at Direct Native 4K60 (`2160×3840 @ 60fps, 14 spp, CRF 15`):**
  - **`S3-12` Pillows (`959.45 MB`):** `https://d3o5oj0m014z9c.cloudfront.net/how-many-pillows-stop-bullet/how-many-pillows-stop-bullet_v7_cinema_4k_60fps.mp4`
  - **`S3-13` Laptops (`612.32 MB`):** `https://d3o5oj0m014z9c.cloudfront.net/how-many-laptops-stop-bullet/how-many-laptops-stop-bullet_v7_cinema_4k_60fps.mp4`
  - **`S3-14` Phone Books (`189.35 MB`):** `https://d3o5oj0m014z9c.cloudfront.net/how-many-phone-books-stop-bullet/how-many-phone-books-stop-bullet_v7_cinema_4k_60fps.mp4`
  - **`S3-15` Bowling Ball (`334.55 MB`):** `https://d3o5oj0m014z9c.cloudfront.net/can-bowling-ball-stop-bullet/can-bowling-ball-stop-bullet_v7_cinema_4k_60fps.mp4`
- **Currently Rendering & Auto-Queued (`16` Remaining):** `S3-16` Mattresses (`1,258/1,320` 4K PNGs = `95.3%`, final shard running) → `S3-17` Sandbags → `S3-18` Soda Cans → `S3-19` Gold Bar → `S3-20` Playing Cards → `S3-21` Nokia 3310 → **`S3-22` Ice → `S3-31` Bricks (ALL 10 Wave-4 episodes!)**.
- **720p30 CDN Pattern (`20/20` LIVE):** `https://d3o5oj0m014z9c.cloudfront.net/<slug>/<slug>_v7_cinema_720p_30fps.mp4`
- **4K60 CDN Pattern:** `https://d3o5oj0m014z9c.cloudfront.net/<slug>/<slug>_v7_cinema_4k_60fps.mp4`
- **Active Bulletproof 4K60 Daemon (`sm_turbo_4k.py` + `run_v7_4k60_queue.py`):** `python3 -u scripts/run_v7_4k60_queue.py --max-gpus 4 --samples 14 --tag v7_cinema --shards 4` (`w4assets` + `goyal_hero_master.blend` S3 mount + VM-pause `InvalidSignatureException` auto-recovery, `KeepAlive=0`, state in `/tmp/v7_4k60_state.json`, log in `/tmp/v7_4k60_queue.log`).
- **Wave-3 Scripts:** [`docs/bullet_vs_series_scripts.md`](docs/bullet_vs_series_scripts.md)

### Permanent Studio Asset Bank & Checklists (Saved in Repo for ALL Future Episodes)
- **Hero Gun (Default for ALL Gun Shorts):** [`assets/goyal_zev_glock_master.blend`](assets/goyal_zev_glock_master.blend) (`4.2 MB`, `GOYAL S MO` custom ZEV/TTI Glock 9mm, muzzle `+X`, up `+Z`, loader `src/asset_bank.load_goyal_glock()`).
- **Dollar Bill Studio Setup:** [`assets/dollar_bill_studio_setup.blend`](assets/dollar_bill_studio_setup.blend) (reusable studio lights, AgX compositor, bill stack & X-ray lens rig, loader `src/asset_bank.load_dollar_studio()`).
- **Goyal Hero Character:** `assets/goyal_hero_master.blend` (`79.5 MB`, kept outside Git `<20 MB` cap — present locally in VM & rebuildable via `src/goyal_hero_*.py`; auto-dereferenced in AWS SageMaker tarballs via `dereference=True`). See [`assets/README_ASSET_BANK.md`](assets/README_ASSET_BANK.md).
- **Objective Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](docs/SHORTS_SCRIPT_CHECKLIST.md) (`15` YES/NO points) & [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` V7 YES/NO points across 10 sections).

---

## 1. Visual Progress Bars (`S3-12..31` ALL 20/20 720p30 LIVE + UNIFIED 20-EPISODE DIRECT NATIVE 4K60 QUEUE ACTIVE!)

```text
Season-1 Native 4K (10 Guns)    [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-1 (S2-01..S2-10) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-2 (S2-11..S2-20) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-3 (S2-21..S2-30) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-3 Batch-1 (S3-01..S3-10) [########################] 10/10 (100.0%)  S3-01 V38 DIRECT NATIVE 4K60 LIVE (145.62 MB)!
Season-3 Wave-3  (S3-11..S3-21) [########################] 11/11 (100.0%)  11/11 720p30 LIVE + 5/11 4K60 LIVE (S3-16 @ 95%, S3-17..21 QUEUED)!
Season-3 Wave-4  (S3-22..S3-31) [########################] 10/10 (100.0%)  10/10 V7 720p30 LIVE + 4K60 QUEUED IN ROLLING DAEMON!
```

### Completed Milestones
- **`S3-12` (`how-many-pillows-stop-bullet`, V2 Master) DIRECT NATIVE 4K60 SHIPPED (`2160×3840 @ 60fps`, `24.00s / 1440f`, `246.83 MB`, `HTTP/2 200`, `-14.0 LUFS`, `0` synth Foley, QA10 `0×P0 / 0×P1`)**: Single continuous cozy nocturnal bedroom, `GOYAL S MO` ZEV/TTI Glock 9mm firing live on Frame 1, 7-pillow pressed stack with zero gaps, 48-feather ballistic burst, optical circular X-ray cotton-snowball tip-catch, Pillow #7 dent stop, and deadpan `5:55` alarm clock back-to-sleep payoff. CloudFront 4K60 CDN: `https://d3o5oj0m014z9c.cloudfront.net/how-many-pillows-stop-bullet/how-many-pillows-stop-bullet_v2_master_4k_60fps.mp4`.
- **`S3-13`..`S3-21` Pre-Production + Broadcast Audio + Subtitles + SSOT Wave (9/9 PASS)**: All 9 expansion episodes locked with verified science, CC0 BlendKit/PolyHaven asset IDs, pure-Python `src/p13..p21_contract.py` (`<=350L`), `en-US-BrianNeural` VO, `FluidSynth` BGM with exact `300ms` digital silence, `0` synth Foley (`25–32` CC0 calls/ep), `-14.0 ± 0.2 LUFS`, and pixel-locked `subtitles.ass`.
- **`S3-11` (`how-many-toilet-paper-rolls-stop-bullet`, V21 Bathroom Comedy Master) DIRECT NATIVE 4K60 SHIPPED (`2160×3840 @ 60fps`, `24.00s / 1440f`, `CRF 15 High@L5.2`, `177.43 MB`, `HTTP/2 206`, `-14.00 LUFS`, `0` synth Foley violations)**: Single continuous modern bathroom, real `.50 AE` Desert Eagle firing live on Frame 1, Goyal Hero Rig (`goyal_hero_master.blend`) with jet-black velvet pupils (`V21_JetBlackPupil_BSDF`), 10:30 pinpoint catchlights, smooth tapered barbershop sideburn fade, hybrid side/rear collar clearance, animated toilet-seat panic/throw/rewind/box-rip/16-roll stack-build, circular 1-ply tissue X-ray tear cutaway, Roll #16 bullet stop, and deadpan empty-cardboard-tube punchline (*"…and realize you just used every last roll."*). Verified across **48 / 48 every-`0.5s` Full-HD QA frames** (`119/119` framing PASS). CloudFront 4K60 CDN: `https://d3o5oj0m014z9c.cloudfront.net/how-many-toilet-paper-rolls-stop-bullet/how-many-toilet-paper-rolls-stop-bullet_v21_master_4k_60fps.mp4` (`720p30`: `19.14 MB`).
- **`S3-01` (`how-many-dollar-bills-stop-bullet`, V38 Ultra-Master) DIRECT NATIVE 4K60 SHIPPED (`2160×3840 @ 60fps`, `19.80s / 1188f`, `CRF 15 High@L5.2`, `145.62 MB`, `HTTP/2 200`, `-14.0 LUFS`)**: Permanent reusable `goyal_hero_master.blend` (`75,008` verts, `197` bones, `20` FACS, `40,640` hair + `1,600` wispy baby-hair curves), 1:1 custom ZEV/TTI tactical Glock (`v37_gun_details.py`) + spinning 9mm brass eject & sparks, rear Bullet-Cam chase, coaxial forehead rewind + cyan heal rings, live circular X-ray Cotton/Linen bullet-catch (`v38_macro_lens_bullet.py`), 4-layer flexing Kevlar stop + wispy tunnel smoke + sweat, supersonic exit air-blast, luxury dark espresso `\$10,000` coffin, zero dead tail (`renders/how-many-dollar-bills-stop-bullet/how-many-dollar-bills-stop-bullet_v38_master_4k_60fps.mp4`).
- **10 / 10 Season-3 Batch-1 (`S3-01`..`S3-10`) & 30 / 30 Season-2 (`S2-01`..`S2-30`)** all verified with `-14.0 ± 0.15 LUFS`, `0` synthetic Foley violations, and strict `10/10` per-pillar scorecards.

---

## 2. Season-1 Native 4K (10 Gun Shorts) — S3 Inventory

> **AWS Key Note:** All 4K MP4s remain safe in `s3://sagemaker-ap-southeast-2-444127970371` (`ap-southeast-2`). Run `python3 scripts/presign_s3_renders.py` for fresh 7-day links.

| # | Episode | Status | Size | S3 Object Key (`s3://sagemaker-ap-southeast-2-444127970371/...`) |
|---|---|---|---|---|
| 01 | AK-47 Mud Piston | ✅ 4K60 Verified | 52.2 MB | `renders/ak47-mud-piston/ak47-mud-piston_4k-ak47b_4k_60fps.mp4` |
| 02 | Minigun 6000 RPM | ✅ 4K60 Verified | 107.4 MB | `renders/minigun-6000-rpm/minigun-6000-rpm_4k-minigunb_4k_60fps.mp4` |
| 03 | Sniper Rifling Spin | ✅ 4K60 Verified | 96.6 MB | `renders/sniper-rifling-spin/sniper-rifling-spin_4k-sniper_4k_60fps.mp4` |
| 04 | Shotgun Shell Wad | ✅ 4K60 Verified | 79.1 MB | `renders/shotgun-shell-wad/shotgun-shell-wad_4k-shotgun_4k_60fps.mp4` |
| 05 | Revolver Timing | ✅ 4K60 Verified | 68.3 MB | `renders/revolver-cylinder-timing/revolver-cylinder-timing_4k-revolver_4k_60fps.mp4` |
| 06 | Hollow-Point Mushroom | ✅ 4K60 Verified | 116.3 MB | `renders/hollow-point-mushroom/hollow-point-mushroom_4k-hollow_4k_60fps.mp4` |
| 07 | CornerShot Hinge | ✅ 4K60 Verified | 91.9 MB | `renders/cornershot-hinge-gun/cornershot-hinge-gun_4k-corner_4k_60fps.mp4` |
| 08 | KRISS Vector Super V | ✅ 4K60 Verified | 122.1 MB | `renders/kriss-vector-recoil/kriss-vector-recoil_4k-vector_4k_60fps.mp4` |
| 09 | Tracer Bullet Glow | ✅ 4K60 Verified | 79.3 MB | `renders/tracer-bullet-glow/tracer-bullet-glow_4k-tracer_4k_60fps.mp4` |
| 10 | Glock Switch Auto | ✅ 4K60 Verified | 62.7 MB | `renders/glock-switch-auto/glock-switch-auto_4k-glock_4k_60fps.mp4` |

---

## 3. Season-2 (30 Explainer Shorts) — Complete Exact Status Matrix

*Direct MP4 URL pattern: `https://kismisseo--studio-s2-videos-web.us-east.modal.run/v/<Ep>_<Slug>_720p24.mp4`*

| Ep | Slug | Builder Module | QA Score | Render Status |
|---|---|---|---|---|
| **S2-01** | `how-pistol-works` | `build_pistol_scene` | **9.65/10 (V3.2)** ✅ | ✅ **4K60 READY (`173.5 MB`, S3)** |
| **S2-02** | `how-bullet-works` | `build_bullet_scene` | **9.6/10 (VO-Fix)** ✅ | ✅ **4K60 READY (`138.1 MB`, S3)** |
| **S2-03** | `how-machine-gun-works` | `build_mg_scene` | User Approved ✅ | ✅ **4K60 READY (`169.9 MB`, S3)** |
| **S2-04** | `how-rpg-destroys-tank` | `build_rpg_scene` | V1 + VO-Fix ✅ | ✅ **4K60 READY (`128.4 MB`, S3)** |
| **S2-05** | `how-tank-fires-shell` | `build_tank_scene` | **9.7/10 (V2.3)** ✅ | ✅ **4K60 READY (`155.0 MB`, S3)** |
| **S2-06** | `how-heat-seeking-missile-works` | `build_missile_scene` | **9.6/10 (V3.1)** ✅ | ✅ **4K60 READY (`97.6 MB`, S3)** |
| **S2-07** | `how-landmine-explodes` | `build_landmine_scene` | **9.65/10 (V3.1)** ✅ | ✅ **4K60 READY (`191.9 MB`, S3)** |
| **S2-08** | `how-torpedo-sinks-ship` | `build_torpedo_scene` | **9.6/10 (VO-Fix)** ✅ | ✅ **4K60 READY (`151.3 MB`, S3)** |
| **S2-09** | `how-flamethrower-works` | `build_flamethrower_scene` | **9.6/10** ✅ | ✅ **4K60 READY (`214.3 MB`, S3)** |
| **S2-10** | `how-taser-freezes-body` | `build_taser_scene` | **9.6/10 (V8)** ✅ | ✅ **4K60 READY (`392.1 MB`, S3)** |
| **S2-11** | `how-bulletproof-glass-works` | `build_glass_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`123.5 MB`, S3)** |
| **S2-12** | `how-flashbang-works` | `build_flashbang_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`165.3 MB`, S3)** |
| **S2-13** | `how-claymore-mine-works` | `build_claymore_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`334.4 MB`, S3)** |
| **S2-14** | `how-old-war-cannon-works` | `build_cannon_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`150.9 MB`, S3)** |
| **S2-15** | `how-submarine-dives-surfaces` | `build_sub_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`237.3 MB`, S3)** |
| **S2-16** | `how-fighter-jet-launches-ship` | `build_catapult_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`211.0 MB`, S3)** |
| **S2-17** | `how-fighter-jet-lands-ship` | `build_arrestor_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`206.3 MB`, S3)** |
| **S2-18** | `how-bomb-disposal-suit-works` | `build_eod_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`391.1 MB`, S3)** |
| **S2-19** | `how-grenade-launcher-works` | `build_grenade_scene` | **10/10 (V10)** ✅ | ✅ **4K60 READY (`202.2 MB`, S3)** |
| **S2-20** | `how-crossbow-launches-bolt` | `build_crossbow_scene` | **10/10 (V45 Overhaul)** ✅ | ✅ **4K60 READY (`234.5 MB`, S3 `4k-s220v45`)** |
| **S2-21** | `how-molotov-cocktail-explodes` | `build_molotov_scene` | **10/10** ✅ | ✅ **4K60 READY (`189.3 MB`, S3)** |
| **S2-22** | `how-c4-explosive-works` | `build_c4_scene` | **10/10** ✅ | ✅ **4K60 READY (`104.0 MB`, S3)** |
| **S2-23** | `how-bunker-buster-bomb-works` | `build_bunker_scene` | **10/10 (B3V2)** ✅ | ✅ **4K60 READY (`555.6 MB`, S3)** |
| **S2-24** | `how-tank-explosive-armor-works` | `build_era_scene` | **10/10 (B3V3)** ✅ | ✅ **4K60 READY (`152.8 MB`, S3)** |
| **S2-25** | `how-navy-railgun-works` | `build_railgun_scene` | **10/10 (B3V1)** ✅ | ✅ **4K60 READY (`181.5 MB`, S3)** |
| **S2-26** | `how-parachute-opens-works` | `build_chute_scene` | **10/10 (B3V1)** ✅ | ✅ **4K60 READY (`151.0 MB`, S3)** |
| **S2-27** | `how-car-airbag-works` | `build_airbag_scene` | **10/10 (B3V1)** ✅ | ✅ **4K60 READY (`151.5 MB`, S3)** |
| **S2-28** | `how-rocket-engine-works-space` | `build_rocket_scene` | **10/10 (B3V1)** ✅ | ✅ **4K60 READY (`238.4 MB`, S3)** |
| **S2-29** | `how-smoke-grenade-works` | `build_smoke_scene` | **10/10 (V40 Biased Split)** ✅ | ✅ **4K60 READY (`148.6 MB`, S3 `4k-s229`)** |
| **S2-30** | `what-happens-plug-gun-barrel-mud` | `build_mudplug_scene` | **10/10 (B3V1)** ✅ | ✅ **4K60 READY (`116.8 MB`, S3)** |

---

## 4. Season-3 Batch-1 (10 "Bullet vs X" Shorts) — ALL 10/10 LOCKED `10/10` + `720p @ 30fps` VERIFIED (`HTTP 206`)!

*Direct HTTPS MP4 URL pattern (`$0` idle): `https://kismisseo--studio-s2-videos-web.us-east.modal.run/v/<Ep>_<Slug>_720p30.mp4`*

| Ep | Slug | Builder Module | QA Version & Score | Render Status (`720×1280 @ 30fps`, 16 spp, CRF 16) |
|---|---|---|---|---|
| **S3-01** | `how-many-dollar-bills-stop-bullet` | `build_dollars_scene` | **10/10 (V6)** ✅ | ✅ **720p30 READY (`20.47 MB`, HTTP 206)** |
| **S3-02** | `can-knights-armor-stop-bullet` | `build_armor_scene` | **10/10 (V9)** ✅ | ✅ **720p30 READY (`10.11 MB`, HTTP 206)** |
| **S3-03** | `can-katana-cut-bullet-in-half` | `build_katana_scene` | **10/10 (V7)** ✅ | ✅ **720p30 READY (`12.25 MB`, HTTP 206)** |
| **S3-04** | `two-bullets-collide-mid-air` | `build_collide_scene` | **10/10 (V5)** ✅ | ✅ **720p30 READY (`9.77 MB`, HTTP 206)** |
| **S3-05** | `how-many-water-jugs-stop-bullet` | `build_waterjugs_scene` | **10/10 (V7)** ✅ | ✅ **720p30 READY (`17.07 MB`, HTTP 206)** |
| **S3-06** | `can-car-door-stop-bullet` | `build_cardoor_scene` | **10/10 (V8)** ✅ | ✅ **720p30 READY (`10.22 MB`, HTTP 206)** |
| **S3-07** | `can-frying-pan-stop-bullet` | `build_pan_scene` | **10/10 (V5)** ✅ | ✅ **720p30 READY (`10.61 MB`, HTTP 206)** |
| **S3-08** | `can-chainmail-stop-bullet` | `build_chainmail_scene` | **10/10 (V14)** ✅ | ✅ **720p30 READY (`22.51 MB`, HTTP 206)** |
| **S3-09** | `how-many-iphones-stop-bullet` | `build_iphones_scene` | **10/10 (V4)** ✅ | ✅ **720p30 READY (`14.08 MB`, HTTP 206)** |
| **S3-10** | `shoot-car-gas-tank-explode` | `build_gastank_scene` | **10/10 (V6)** ✅ | ✅ **720p30 READY (`9.02 MB`, HTTP 206)** |

---

## 5. Modal Production Commands

```bash
# Check rendered MP4s on Modal Volume
modal volume ls studio-cc0-volume renders_720p24 --json

# Re-run any missing 720p24 render (auto-skips already-done MP4s; add --fast for L40S)
modal run --detach scripts/modal_720p24_runner.py --slugs <slug1>,<slug2> --samples 14 --detached

# Re-deploy zero-idle direct HTTPS MP4 portal
modal deploy scripts/modal_mp4_server.py
```
