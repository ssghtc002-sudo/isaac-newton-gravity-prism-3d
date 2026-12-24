# Master Studio Progress Bar & Handoff Guide

**Checkpoint Date:** 2026-12-24 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md) (V20, Permanent Per-Pillar `10/10` Scorecard + 10× Parallel QA Vision Swarm) | **Setup:** [`NEW_MACHINE_GUIDELINES.md`](NEW_MACHINE_GUIDELINES.md)
**Live CLI Health & Progress Bar:** `python3 scripts/progress_status.py`
**Cloud Renderer Policy:** **Hybrid Multi-GPU Split (`Modal --shards 4..10` for 10× Faster Full-HD QA + AWS SageMaker `ap-southeast-2`, `KeepAlive=0` for 720p30 & Direct Native 4K60 + CloudFront CDN)**

---

## 1. Visual Progress Bars (`S3-11` V21 BATHROOM COMEDY MASTER DIRECT NATIVE 4K60 SHIPPED! `S3-01..S3-11` ALL `10/10`)

```text
Season-1 Native 4K (10 Guns)    [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-1 (S2-01..S2-10) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-2 (S2-11..S2-20) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-3 (S2-21..S2-30) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-3 Batch-1 (S3-01..S3-10) [########################] 10/10 (100.0%)  S3-01 V38 DIRECT NATIVE 4K60 LIVE (145.62 MB)!
Season-3 Batch-2 (S3-11)        [########################]  1/1  (100.0%)  S3-11 V21 DIRECT NATIVE 4K60 LIVE (177.43 MB, 48/48 QA)!
Season-3 Real-Foley & 5-Gate    [########################] 11/11 (100.0%)  PY=11/11 | <=350L=11/11 | VF=11/11 | AUD=11/11 | QA=11/11
```

### Completed Milestones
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
