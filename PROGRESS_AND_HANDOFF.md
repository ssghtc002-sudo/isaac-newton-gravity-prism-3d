# Master Studio Progress Bar & Handoff Guide

**Checkpoint Date:** 2026-12-13 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md) (V20) | **Setup:** [`NEW_MACHINE_GUIDELINES.md`](NEW_MACHINE_GUIDELINES.md)
**Live CLI Health & Progress Bar:** `python3 scripts/progress_status.py`
**Live 720p24 Direct HTTPS Video Portal (`HTTP/2 206`, `$0` idle):** https://kismisseo--studio-s2-videos-web.us-east.modal.run/

---

## 1. Visual Progress Bars (25/25 Season-2 V2 QA 100% APPROVED!)

```text
Season-1 Native 4K (10 Guns)    [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 V1 Baseline (30 Eps)   [########################] 30/30 (100.0%)  All 30 built & V1 delivered
Season-2 Real-Foley SFX Engine  [########################] 30/30 (100.0%)  64 CC0 WAVs, 0 synth violations!
Season-2 Local 5-Gate Readiness [########################] 30/30 (100.0%)  PY=30/30 | <=350L=30/30 | VF=30/30 | AUD=30/30
Season-2 V2 >=9.5/10 QA Gate    [########################] 25/25 (100.0%)  ALL 25 Modal-QA eps APPROVED >=9.5/10!
Season-2 V2 720p24 Master MP4s  [########################] 25/25 (100.0%)  ALL 25 LIVE on Portal (HTTP/2 206, $0 idle)!
```

### Completed Milestones
- **25 / 25 (100%) Season-2 V2 Episodes Approved (`>= 9.5/10`)** by strict `zackd-qa-director` (0 P0, 0 P1, 0 distracting P2) and pushed to `origin/main`.
- **25 / 25 (100%) Master `720×1280 @ 24fps` MP4s Delivered & Verified (`HTTP/2 206`)**: `14 spp` OPTIX + OIDN GPU denoiser, burned `subtitles.ass`, `320k AAC` Real-Foley `-14.0 LUFS` audio — ALL 25 live on `studio-cc0-volume/renders_720p24/` with `0` running GPU containers (`$0` idle).
- **30 / 30 (100%) Season-2 Local 5-Gate & Real-Foley Ready**: `compileall`, `<= 350L/file`, `verify_framing`, `audit_animation_scene (0 FAIL)`, `audit_sfx_script (0 synth violations, -14.0 LUFS)`.
- **Zero-Idle Direct HTTPS MP4 Portal (`scripts/modal_mp4_server.py`)**: Deployed on Modal (`studio-s2-videos`), serving `studio-cc0-volume/renders_720p24/` with `HTTP/2 206` byte-range streaming (`scaledown_window=15`, `$0` idle).

---

## 2. Season-1 Native 4K (10 Gun Shorts) — S3 Inventory

> **AWS Key Note:** Older presigned URLs expired after IAM rotation. All 4K MP4s remain safe in `s3://sagemaker-ap-southeast-2-444127970371` (`ap-southeast-2`). Run `python3 scripts/presign_s3_renders.py` with fresh AWS keys for 7-day links.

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

| Ep | Slug | Builder Module | QA Score | 720p24 Render Status |
|---|---|---|---|---|
| **S2-01** | `how-pistol-works` | `build_pistol_scene` | **9.65/10 (V3.2)** ✅ | ✅ Approved (`25.3s` fast head-pierce) |
| **S2-02** | `how-bullet-works` | `build_bullet_scene` | **9.6/10 (VO-Fix)** ✅ | ✅ 720p VO-Fixed (`18.0 MB`, S3) |
| **S2-03** | `how-machine-gun-works` | `build_mg_scene` | User Approved ✅ | ✅ **4K60 READY (`169.9 MB`, S3)** |
| **S2-04** | `how-rpg-destroys-tank` | `build_rpg_scene` | V1 + VO-Fix ✅ | ✅ 720p VO-Fixed (`16.3 MB`, S3) |
| **S2-05** | `how-tank-fires-shell` | `build_tank_scene` | **9.7/10 (V2.3)** ✅ | ✅ Approved (Cinema V2 + Real-Foley) |
| **S2-06** | `how-heat-seeking-missile-works` | `build_missile_scene` | **9.6/10 (V3.1)** ✅ | ✅ Approved (Volumetric V3.1 + Real-Foley) |
| **S2-07** | `how-landmine-explodes` | `build_landmine_scene` | **9.65/10 (V3.1)** ✅ | ✅ Approved (`24.1s` fast impact) |
| **S2-08** | `how-torpedo-sinks-ship` | `build_torpedo_scene` | **9.6/10 (VO-Fix)** ✅ | ✅ 720p VO-Fixed (`17.0 MB`, Portal) |
| **S2-09** | `how-flamethrower-works` | `build_flamethrower_scene` | **9.6/10** ✅ | 🔄 **4K60 Rendering (`ml.g5.8xlarge`)** |
| **S2-10** | `how-taser-freezes-body` | `build_taser_scene` | **9.6/10 (V8)** ✅ | 🔄 **4K60 Rendering (`ml.g6.4xlarge`)** |
| **S2-11** | `how-bulletproof-glass-works` | `build_glass_scene` | **9.7/10** ✅ | ✅ LIVE (`13.1 MB`) |
| **S2-12** | `how-flashbang-works` | `build_flashbang_scene` | **9.6/10 (V2.12)** ✅ | ✅ LIVE (`17.8 MB`) |
| **S2-13** | `how-claymore-mine-works` | `build_claymore_scene` | **9.6/10** ✅ | ✅ LIVE (`39.2 MB`) |
| **S2-14** | `how-old-war-cannon-works` | `build_cannon_scene` | **9.6/10** ✅ | ✅ LIVE (`14.5 MB`) |
| **S2-15** | `how-submarine-dives-surfaces` | `build_submarine_scene` | **9.6/10** ✅ | ✅ LIVE (`21.9 MB`) |
| **S2-16** | `how-fighter-jet-launches-ship` | `build_catapult_scene` | **9.55/10** ✅ | ✅ LIVE (`25.6 MB`) |
| **S2-17** | `how-fighter-jet-lands-ship` | `build_arrestor_scene` | **9.6/10** ✅ | ✅ LIVE (`19.7 MB`) |
| **S2-18** | `how-bomb-disposal-suit-works` | `build_eod_scene` | **9.6/10 (V2.11)** ✅ | ✅ LIVE (`30.8 MB`) |
| **S2-19** | `how-grenade-launcher-works` | `build_grenade_scene` | **9.55/10** ✅ | ✅ LIVE (`19.2 MB`) |
| **S2-20** | `how-crossbow-launches-bolt` | `build_crossbow_scene` | **9.6/10 (V2.17)** ✅ | ✅ LIVE (`22.8 MB`) |
| **S2-21** | `how-molotov-cocktail-explodes` | `build_molotov_scene` | **9.6/10** ✅ | ✅ LIVE (`21.0 MB`) |
| **S2-22** | `how-c4-explosive-works` | `build_c4_scene` | **9.7/10** ✅ | ✅ LIVE (`12.6 MB`) |
| **S2-23** | `how-bunker-buster-bomb-works` | `build_bunker_scene` | **9.6/10** ✅ | ✅ LIVE (`49.6 MB`) |
| **S2-24** | `how-tank-explosive-armor-works` | `build_era_scene` | **9.6/10** ✅ | ✅ LIVE (`16.9 MB`) |
| **S2-25** | `how-navy-railgun-works` | `build_railgun_scene` | **9.6/10** ✅ | ✅ LIVE (`20.3 MB`) |
| **S2-26** | `how-parachute-opens-works` | `build_chute_scene` | **9.6/10** ✅ | ✅ LIVE (`17.0 MB`) |
| **S2-27** | `how-car-airbag-works` | `build_airbag_scene` | **9.6/10** ✅ | ✅ LIVE (`15.0 MB`) |
| **S2-28** | `how-rocket-engine-works-space` | `build_rocket_scene` | **9.7/10** ✅ | ✅ LIVE (`25.2 MB`) |
| **S2-29** | `how-smoke-grenade-works` | `build_smoke_scene` | **9.6/10** ✅ | ✅ LIVE (`13.1 MB`) |
| **S2-30** | `what-happens-plug-gun-barrel-mud` | `build_mudplug_scene` | **9.6/10** ✅ | ✅ LIVE (`12.3 MB`) |

---

## 4. Modal Production Commands

```bash
# Check rendered MP4s on Modal Volume
modal volume ls studio-cc0-volume renders_720p24 --json

# Re-run any missing 720p24 render (auto-skips already-done MP4s; add --fast for L40S)
modal run --detach scripts/modal_720p24_runner.py --slugs <slug1>,<slug2> --samples 14 --detached

# Re-deploy zero-idle direct HTTPS MP4 portal
modal deploy scripts/modal_mp4_server.py
```
