# Master Studio Progress Bar & Handoff Guide

**Checkpoint Date:** 2026-12-16 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md) (V20, Strict `10/10` Standard) | **Setup:** [`NEW_MACHINE_GUIDELINES.md`](NEW_MACHINE_GUIDELINES.md)
**Live CLI Health & Progress Bar:** `python3 scripts/progress_status.py`
**Live 720p24 Direct HTTPS Video Portal (`HTTP/2 206`, `$0` idle):** https://kismisseo--studio-s2-videos-web.us-east.modal.run/

---

## 1. Visual Progress Bars (S2-11..S2-20 Upgraded to Strict `10/10` + Voiceover-First Audio!)

```text
Season-1 Native 4K (10 Guns)    [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-1 (S2-01..S2-10) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Batch-2 (S2-11..S2-20) [########################] 10/10 (100.0%)  ALL 10 Native 4K60 Verified in AWS S3!
Season-2 Real-Foley SFX Engine  [########################] 30/30 (100.0%)  64 CC0 WAVs, 0 synth violations, -14.0 LUFS!
Season-2 Local 5-Gate Readiness [########################] 30/30 (100.0%)  PY=30/30 | <=350L=30/30 | VF=30/30 | AUD=30/30
```

### Completed Milestones
- **10 / 10 Season-2 Batch-2 (`S2-11`..`S2-20`) Upgraded to Strict `10/10` FHD GPU QA (`1080×1920, 20 spp`)**: Every director note resolved — distinct sapphire-blue vs amber-gold glass layers (`S2-11`), photoreal eye/ear cutaway (`S2-12`), sunlit firing-wire pulse + tightened final line + tactical character action (`S2-13`), dynamic bronze/oak cannon + organic blast (`S2-14`), illuminated turquoise ocean + translucent bubbles (`S2-15`), sleek US Navy grey F/A-18 + high-speed steam catapult (`S2-16`) & MK-7 hydraulic arrestor bay (`S2-17`), Med-Eng EOD-9 suit + X-ray skeleton/lungs (`S2-18`), smooth non-stop M203 high-low motion (`S2-19`), and brand-new Caucasian Girl volunteer with AAA strand ponytail/bangs + Caucasian American marksman shooter + sunlit apple-on-head aar-paar pierce (`S2-20`, V21). **Awaiting user sign-off on 720p24 vs Native 4K60 render!**
- **Global Voiceover-First Broadcast Mix (`src/studio_sfx_engine.py`)**: Upgraded `master_zackd_mix` to `-7.5..-8.0 dB` speech sidechain SFX ducking + dynamic `280–3400 Hz` speech vocal-pocket carve + automatic `+6.5 dB` VO-over-SFX SNR protection (`-14.00 / -13.99 LUFS`, `TP <= -2.67 dBFS`, `0` synth violations across all 10 episodes).
- **Strict `10/10` Studio Standard & Fast SageMaker Warm-Pool QA Locked**: Updated `AGENTS.md` and `.agents/agents/zackd-qa-director/agent.md` to strict **`10/10`**, and added `KEEP_ALIVE`, `QA_FRAMES`, `QA_SCALE`, `QA_SKIP_SUBS` overrides to `scripts/run_qa_generic.py` (54s warm-pool turnaround).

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
| **S2-20** | `how-crossbow-launches-bolt` | `build_crossbow_scene` | **10/10 (V30 Overhaul)** ✅ | ⏸️ **V30 10/10 QA Locked (V21 4K60 in S3; ready for V30 4K60 re-render)** |
| **S2-21** | `how-molotov-cocktail-explodes` | `build_molotov_scene` | **9.6/10** ✅ | ✅ LIVE (`21.0 MB`) |
| **S2-22** | `how-c4-explosive-works` | `build_c4_scene` | **9.7/10** ✅ | ✅ LIVE (`12.6 MB`) |
| **S2-23** | `how-bunker-buster-bomb-works` | `build_bunker_scene` | **10/10 (B3V2)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-24** | `how-tank-explosive-armor-works` | `build_era_scene` | **10/10 (B3V3)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-25** | `how-navy-railgun-works` | `build_railgun_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-26** | `how-parachute-opens-works` | `build_chute_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-27** | `how-car-airbag-works` | `build_airbag_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-28** | `how-rocket-engine-works-space` | `build_rocket_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-29** | `how-smoke-grenade-works` | `build_smoke_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |
| **S2-30** | `what-happens-plug-gun-barrel-mud` | `build_mudplug_scene` | **10/10 (B3V1)** ✅ | ⏸️ **10/10 QA Locked (Awaiting 4K60/720p choice)** |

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
