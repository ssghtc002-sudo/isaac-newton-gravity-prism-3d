# Master Studio Progress Bar & New-Machine Handoff Guide

**Checkpoint Date:** 2026-12-13 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md) (V20) | **Full Setup & Guidelines:** [`NEW_MACHINE_GUIDELINES.md`](NEW_MACHINE_GUIDELINES.md)
**Live CLI Health & Progress Bar (run anytime):** `python3 scripts/progress_status.py`

---

## 1. Visual Progress Bars (100% Local Zero-GPU Work Complete!)

```text
Season-1 Native 4K (10 Guns)    [###################-----]  8/10 ( 80.0%)  +2 in AWS S3 (verify w/ fresh key)
Season-2 V1 Baseline (30 Eps)   [########################] 30/30 (100.0%)  All 30 built & V1 delivered
Season-2 Real-Foley SFX Engine  [########################] 30/30 (100.0%)  64 CC0 WAVs, 0 synth violations!
Season-2 Local 5-Gate Readiness [########################] 30/30 (100.0%)  PY=30/30 | <=350L=30/30 | VF=30/30 | AUD=30/30
Season-2 V2 Code & QA Reviews   [########################] 27/27 (100.0%)  0 pending local reviews or code fixes!
Season-2 V2 >=9.5/10 Shipped    [#-----------------------]  1/27 (  3.7%)  S2-02=9.6 delivered | S2-06=9.3 delivered
```

### What Is 100% Finished Right Now (Zero Local Work Left!)
- **ALL 7 previously pending QA reviews (`S2-08, 09, 13, 17, 22, 25, 28`)** were inspected by `zackd-qa-director` AND **100% of their surgical P0/P1/P2 fix tickets were implemented & verified locally**.
- **ALL 4 previously quota-stopped episodes (`S2-14, 16, 20, 26`)** were completed & verified (`0` BVH collisions, `0` ray occlusions).
- **ALL 3 remaining V1 episodes (`S2-03, 04, 05`)** were upgraded to the permanent Real-Foley Audio Engine (`-14.00 / -14.01 LUFS`, `0` synth violations) — **Season-2 is now 30/30 (100%) Real-Foley!**
- **ALL `> 350`-line files & framing failures (`S2-07, 12, 14, 24`)** were split & fixed — **30/30 episodes pass `compileall`, `<= 350L`, `verify_framing`, `audit_animation_scene`, and `audit_sfx_script`!**
- **ONLY AWS GPU QA (`1080×1920, 20 spp`) -> `zackd-qa-director` (`>= 9.5/10`) -> Final `720p @ 24fps` rendering remains on the new machine!**

---

## 2. Season-1 Native 4K (10 Gun Shorts) — S3 Inventory

> **AWS Key Note:** The previous VM's IAM key expired/rotated right after `08_KRISS_Vector_SuperV` finished, so older presigned URLs return `HTTP 403`. All rendered 4K MP4s remain safe in `s3://sagemaker-ap-southeast-2-444127970371` (`ap-southeast-2`). Jobs `09` and `10` ran inside AWS under the SageMaker Execution Role and should already be in S3. Run **`python3 scripts/presign_s3_renders.py`** with fresh AWS keys to get working 7-day links for all 10 in 2 seconds!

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
| 09 | Tracer Bullet Glow | 🟡 Check S3 (`t4k-tracer-...-1797094807`) | — | `renders/tracer-bullet-glow/tracer-bullet-glow_4k-tracer_4k_60fps.mp4` |
| 10 | Glock Switch Auto | 🟡 Check S3 (`t4k-glock-...-1797095601`) | — | `renders/glock-switch-auto/glock-switch-auto_4k-glock_4k_60fps.mp4` |

---

## 3. Season-2 (30 Explainer Shorts) — Complete Exact Status Matrix

*Every episode below is **100% locally verified** (`PY=OK`, `<=350L`, `Real-Foley=OK`, `VF=OK`, `AUD=0 FAIL`).*

| Ep | Slug | Builder Module | Prev Score -> Code | Locked Frames (`>=9.5`) | Exact Next GPU Action on New Machine |
|---|---|---|---|---|---|
| **S2-01** | `how-pistol-works` | `build_pistol_scene` | `9.1 -> V2.3` | Beats 1–3 (`9.8`) | **FAST WIN:** 1-frame GPU QA `f=1545` -> QA Director -> 720p24 |
| **S2-02** | `how-bullet-works` | `build_bullet_scene` | **`9.6 (V2.4)`** | **ALL LOCKED** | **✅ DONE!** Presign via `scripts/presign_s3_renders.py` |
| **S2-03** | `how-machine-gun-works` | `build_mg_scene` | `V1 + Real-Foley` | V1 done | Unflagged visually; Real-Foley `-14.00 LUFS` ready (optional 720p re-render) |
| **S2-04** | `how-rpg-destroys-tank` | `build_rpg_scene` | `V1 + Real-Foley` | V1 done | Unflagged visually; Real-Foley `-14.01 LUFS` ready (optional 720p re-render) |
| **S2-05** | `how-tank-fires-shell` | `build_tank_scene` | `V1 + Real-Foley` | V1 done | Unflagged visually; Real-Foley `-14.01 LUFS` ready (optional 720p re-render) |
| **S2-06** | `how-heat-seeking-missile-works` | `build_missile_scene` | `9.3 (V2)` | Delivered `9.3` | Delivered V2 (ask user if `9.5+` polish round wanted) |
| **S2-07** | `how-landmine-explodes` | `build_landmine_scene` | `7.4 -> V2.3` | `0060/0192/0363/0880/1115` | **FAST WIN:** 3-frame GPU QA `0651,1215,1465` -> QA Director -> 720p24 |
| **S2-08** | `how-torpedo-sinks-ship` | `build_torpedo_scene` | `7.1 -> V2.2` | — | Full GPU QA V2.2 (all 10 QA fixes applied) -> QA Director |
| **S2-09** | `how-flamethrower-works` | `build_flamethrower_scene` | `6.8 -> V2.2` | Subs + Brand | Full GPU QA V2.2 (all 6 QA fixes applied) -> QA Director |
| **S2-10** | `how-taser-freezes-body` | `build_taser_scene` | `5.8 -> V2.3` | — | Full GPU QA V2.3 -> QA Director |
| **S2-11** | `how-bulletproof-glass-works` | `build_glass_scene` | `6.8 -> V2.4` | — | Full GPU QA V2.4 -> QA Director |
| **S2-12** | `how-flashbang-works` | `build_flashbang_scene` | `5.4 -> V2.2` | — | Full GPU QA V2.2 (framing + splits fixed) -> QA Director |
| **S2-13** | `how-claymore-mine-works` | `build_claymore_scene` | `6.0 -> V2.2` | Subs | Full GPU QA V2.2 (all 7 QA fixes applied) -> QA Director |
| **S2-14** | `how-old-war-cannon-works` | `build_cannon_scene` | `7.6 -> V2.3` | `0110/0340/0545/0840/1485` | **FAST WIN:** 3-frame GPU QA `1028,1054,1236` -> QA Director -> 720p24 |
| **S2-15** | `how-submarine-dives-surfaces` | `build_submarine_scene` | `V2.2` | — | Full GPU QA V2.2 -> QA Director |
| **S2-16** | `how-fighter-jet-launches-ship` | `build_catapult_scene` | `6.2 -> V2.2` | — | Full GPU QA V2.2 (all 5 fixes + 0 collisions) -> QA Director |
| **S2-17** | `how-fighter-jet-lands-ship` | `build_arrestor_scene` | `7.6 -> V2.3` | X-ray + Brand | **NEAR LOCK:** Full GPU QA V2.3 (all 8 fixes applied) -> QA Director |
| **S2-18** | `how-bomb-disposal-suit-works` | `build_eod_scene` | `4.8 -> V2.2` | — | Full GPU QA V2.2 -> QA Director |
| **S2-19** | `how-grenade-launcher-works` | `build_grenade_scene` | `7.2 -> V2.2` | — | Full GPU QA V2.2 -> QA Director |
| **S2-20** | `how-crossbow-launches-bolt` | `build_crossbow_scene` | `5.0 -> V2.1` | — | Full GPU QA V2.1 (all 5 fixes + 0 collisions) -> QA Director |
| **S2-21** | `how-molotov-cocktail-explodes` | `build_molotov_scene` | `7.4 -> V2.2` | — | Full GPU QA V2.2 -> QA Director |
| **S2-22** | `how-c4-explosive-works` | `build_c4_scene` | `6.8 -> V2.2` | `0048/0168/0618/0834/1176` | **FAST WIN:** 3-frame GPU QA `0300,1398,1548` (+ `-14.00 LUFS` SFX) -> QA Director |
| **S2-23** | `how-bunker-buster-bomb-works` | `build_bunker_scene` | `V2.1` | — | Full GPU QA V2.1 -> QA Director |
| **S2-24** | `how-tank-explosive-armor-works` | `build_era_scene` | `5.8 -> V2.2` | — | Full GPU QA V2.2 (framing + splits fixed) -> QA Director |
| **S2-25** | `how-navy-railgun-works` | `build_railgun_scene` | `8.2 -> V2.3` | Subs + Brand | **NEAR LOCK:** Full GPU QA V2.3 (all 7 fixes applied) -> QA Director |
| **S2-26** | `how-parachute-opens-works` | `build_chute_scene` | `5.4 -> V2.2` | — | Full GPU QA V2.2 (all 4 fixes + `skydiver_mpfb.blend` 0 collisions) -> QA Director |
| **S2-27** | `how-car-airbag-works` | `build_airbag_scene` | `4.0 -> V2.2` | — | Full GPU QA V2.2 (uses pre-baked `driver_mpfb.blend`) -> QA Director |
| **S2-28** | `how-rocket-engine-works-space` | `build_rocket_scene` | `6.2 -> V2.2` | Brand + Subs | Full GPU QA V2.2 (all 8 QA fixes applied) -> QA Director |
| **S2-29** | `how-smoke-grenade-works` | `build_smoke_scene` | `5.8 -> V2.2` | — | Full GPU QA V2.2 -> QA Director |
| **S2-30** | `what-happens-plug-gun-barrel-mud` | `build_mudplug_scene` | `5.8 -> V2.1` | — | Full GPU QA V2.1 -> QA Director |

---

## 4. Recommended GPU QA Wave Schedule (New Machine — 4 GPU Slots Max)

Batch 2 episodes per GPU job (`KeepAlive=0`, 4 distinct instance types: `ml.g5.8xlarge`, `ml.g5.4xlarge`, `ml.g6.4xlarge`, `ml.g5.2xlarge`):

1. **Wave 1 (Fastest Approvals — 1–3 frames & highest scores):**
   - Slot 1 (`ml.g5.8xlarge`): Targeted frames for `S2-01` (`f=1545`), `S2-07` (`0651,1215,1465`), `S2-14` (`1028,1054,1236`), `S2-22` (`0300,1398,1548`) -> 4 quick approvals!
   - Slot 2 (`ml.g5.4xlarge`): `S2-25` (`V2.3`, was `8.2`) + `S2-17` (`V2.3`, was `7.6`)
   - Slot 3 (`ml.g6.4xlarge`): `S2-08` (`V2.2`, was `7.1`) + `S2-09` (`V2.2`, was `6.8`)
   - Slot 4 (`ml.g5.2xlarge`): `S2-19` (`V2.2`, was `7.2`) + `S2-21` (`V2.2`, was `7.4`)
2. **Wave 2:** `S2-11` + `S2-13` | `S2-15` + `S2-23` | `S2-16` + `S2-28` | `S2-10` + `S2-24`
3. **Wave 3:** `S2-12` + `S2-18` | `S2-20` + `S2-26` | `S2-27` + `S2-29` | `S2-30`
4. **Ship Each `>= 9.5` Approved Episode Immediately:**
   ```bash
   python3 scripts/run_720p_generic.py <slug> <builder_module> <tag> ml.g5.4xlarge
   ```

---

## 5. Copy-Paste AI Resume Prompt (Paste on New Machine!)

```text
Read AGENTS.md, PROGRESS_AND_HANDOFF.md, and NEW_MACHINE_GUIDELINES.md, then run `python3 scripts/progress_status.py`.
All 30 Season-2 episodes are 100% locally verified (30/30 syntax, <=350L, Real-Foley, framing, audit) and ZERO local fixes remain.
1. First run `python3 scripts/presign_s3_renders.py` with the configured AWS credentials (ap-southeast-2) to deliver fresh verified HTTP 206 7-day Native 4K links for all 10 Season-1 gun episodes (and run `src/sm_turbo_4k.py` ONLY if 09 Tracer or 10 Glock is missing from S3).
2. Then run the AWS SageMaker GPU QA -> zackd-qa-director (STRICT >= 9.5/10 ONLY) -> 720p24 render & HTTP 206 link delivery loop following Section 4 (Wave 1 -> Wave 2 -> Wave 3) of PROGRESS_AND_HANDOFF.md.
   - Use max 4 concurrent SageMaker instances across distinct types (ml.g5.8xlarge, ml.g5.4xlarge, ml.g6.4xlarge, ml.g5.2xlarge), ALWAYS KeepAlive=0.
   - Keep already-locked (>=9.5) frames untouched on re-QA.
   - Follow every AGENTS.md V20 rule (<=350L/file, Real-Foley only, 0 local CPU Cycles renders, concise Hinglish updates).
```
