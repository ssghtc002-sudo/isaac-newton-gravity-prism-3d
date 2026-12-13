# Studio Progress Bar & New-Machine Migration Handoff Guide

**Checkpoint Date:** 2026-12-13 (UTC) | **Branch:** `main` | **Playbook:** [`AGENTS.md`](AGENTS.md)
**Live CLI Status Check (run anytime):** `python3 scripts/progress_status.py`

---

## 1. Overall Progress Bars

```text
Season-1 Native 4K (10 Guns)   [####################----]  8/10 ( 80.0%)  +2 rendered in AWS S3 (verify w/ fresh key)
Season-2 V1 Baseline (30 Eps)  [########################] 30/30 (100.0%)  All 30 built & V1 delivered
Season-2 Real-Foley SFX Engine [######################--] 27/30 ( 90.0%)  64 CC0 WAVs locked (only S2-03/04/05 V1)
Season-2 Python Syntax Clean   [########################] 30/30 (100.0%)  0 syntax errors across all 30 episodes
Season-2 V2 >=9.5/10 Approved  [#-----------------------]  1/27 (  3.7%)  S2-02=9.6 delivered | S2-06=9.3 delivered
Season-2 V2 Active Pipeline    [###################-----] 21/27 ( 77.8%)  7 QA PNGs in S3 + 14 edited/ready for QA
```

### Non-Negotiable Production Laws (Locked by User)
1. **Strict `>= 9.5 / 10` QA Bar:** Every Season-2 V2 episode MUST get `VERDICT: APPROVED` with `SCORE >= 9.5/10` (0 P0, 0 P1, 0 distracting P2) from `.agents/agents/zackd-qa-director/agent.md` before final `720p @ 24fps` (`--samples 16`, `KeepAlive=0`) render & link delivery.
2. **Permanent Real-Foley Audio:** ZERO synthetic `np.sin`/`randn` SFX. Always use `src/studio_sfx_engine.py` + `assets/sfx_library/` (`64` CC0 WAVs), passing `audit_sfx_script()` with 0 violations, `-14.0 ± 0.15 LUFS`, TP `<= -1.5 dBFS`, exact `0.00000` climax BGM mute.
3. **Hard `<= 350` Lines/File Cap & Zero Local CPU Cycles Renders:** Run only fast local checks (`compileall`, `audit_animation_scene.py`, `verify_framing.py`, `--dry-run`). All Cycles renders run on AWS SageMaker GPU (`KeepAlive=0`, max 4 concurrent instances across distinct types).
4. **MPFB Pre-Bake Rule:** SageMaker Docker has no `mpfb` addon — pre-bake characters as `episodes/<slug>/assets/*.blend` (packed automatically by `src/sm_turbo_runner.py`).

---

## 2. Season-1 Native 4K (10 Gun Shorts) — S3 Status

> **Important AWS Note:** The old IAM access key on the previous VM expired/was rotated right after `08_KRISS_Vector_SuperV` finished, so older presigned URLs return `HTTP 403`. All MP4s stay safely in S3 bucket `sagemaker-ap-southeast-2-444127970371` (`ap-southeast-2`). Jobs `09` and `10` ran inside AWS using the SageMaker Execution Role and should already be uploaded in S3. Run **`python3 scripts/presign_s3_renders.py`** on the new machine with fresh AWS keys to verify all 10 and generate fresh 7-day download links in 2 seconds!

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

*(If 09 or 10 is missing in S3, `presign_s3_renders.py` prints the exact 1-line `src/sm_turbo_4k.py` relaunch command.)*

---

## 3. Season-2 (30 Explainer Shorts) — V2 Exact State Matrix

| Ep | Slug | Real Foley | Latest Score / Round | Current State | Exact Next Action on New Machine |
|---|---|---|---|---|---|
| S2-01 | `how-pistol-works` | ✅ | `9.1` (V2.2 -> V2.3 edited) | 🟠 Edited | Verify `--dry-run` -> 1-frame GPU QA `f=1545` (Beats 1–3 locked `9.8`) -> QA Director |
| S2-02 | `how-bullet-works` | ✅ | **`9.6` (V2.4)** | **✅ DELIVERED** | Done! Presign `renders/how-bullet-works/how-bullet-works_s2-02-v24-720p_720p_24fps.mp4` |
| S2-03 | `how-machine-gun-works` | ⬜ V1 | V1 | ⚪ Unflagged | Ask user if Real-Foley audio upgrade wanted |
| S2-04 | `how-rpg-destroys-tank` | ⬜ V1 | V1 | ⚪ Unflagged | Ask user if Real-Foley audio upgrade wanted |
| S2-05 | `how-tank-fires-shell` | ⬜ V1 | V1 | ⚪ Unflagged | Ask user if Real-Foley audio upgrade wanted |
| S2-06 | `how-heat-seeking-missile-works` | ✅ | `9.3` (V2) | 🟢 Delivered `9.3` | Ask user if bump to `9.5+` needed |
| S2-07 | `how-landmine-explodes` | ✅ | `7.4` (V2.2 -> V2.3 edited) | 🟠 Edited | **Trim `landmine_mat_vfx.py` (365L -> <=350L)** -> QA `0651/1215/1465` (others locked `9.5+`) |
| S2-08 | `how-torpedo-sinks-ship` | ✅ | V2.1 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-torpedo-sinks-ship/qa-08v21-09v21/` -> run `zackd-qa-director` |
| S2-09 | `how-flamethrower-works` | ✅ | V2.1 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-flamethrower-works/qa-08v21-09v21/` -> run `zackd-qa-director` |
| S2-10 | `how-taser-freezes-body` | ✅ | `5.8` (V2.2 -> V2.3 edited) | 🟠 Edited | Verify `--dry-run` + `verify_framing.py` -> launch GPU QA V2.3 -> QA Director |
| S2-11 | `how-bulletproof-glass-works` | ✅ | `6.8` (V2.3 -> V2.4 edited) | 🟠 Edited | Verify `--dry-run` + `verify_framing.py` -> launch GPU QA V2.4 -> QA Director |
| S2-12 | `how-flashbang-works` | ✅ | `5.4` (V2.1 -> V2.2 edited) | 🟠 Edited | **Trim `hero_flashbang_anatomy.py` (386L) & `build_flashbang_scene.py` (355L)** -> GPU QA V2.2 |
| S2-13 | `how-claymore-mine-works` | ✅ | V2.1 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-claymore-mine-works/qa-13v21-28v21/` -> run `zackd-qa-director` |
| S2-14 | `how-old-war-cannon-works` | ✅ | `7.6` (V2.2 -> V2.3 partial) | 🔴 **Re-dispatch** | Finish 3-frame polish (`1028/1054/1236`) + **trim `hero_target_soldier.py` (423L)** -> GPU QA |
| S2-15 | `how-submarine-dives-surfaces` | ✅ | V2.2 verified | 🟡 **Ready for QA** | Launch GPU QA V2.2 immediately (`scripts/run_qa_generic.py`) |
| S2-16 | `how-fighter-jet-launches-ship` | ✅ | `6.2` (V2.1) | 🔴 **Re-dispatch** | Re-dispatch V2.2 Fix Engineer (quota-stopped; ticket below) -> GPU QA |
| S2-17 | `how-fighter-jet-lands-ship` | ✅ | V2.2 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-fighter-jet-lands-ship/qa-17-v22/` -> run `zackd-qa-director` |
| S2-18 | `how-bomb-disposal-suit-works` | ✅ | `4.8` (V2.1 -> V2.2 edited) | 🟠 Edited | Verify `--dry-run` -> launch GPU QA V2.2 -> QA Director |
| S2-19 | `how-grenade-launcher-works` | ✅ | `7.2` (V2.1 -> V2.2 edited) | 🟠 Edited | Verify `--dry-run` -> launch GPU QA V2.2 -> QA Director |
| S2-20 | `how-crossbow-launches-bolt` | ✅ | `5.0` (V2) | 🔴 **Re-dispatch** | Re-dispatch V2.1 Fix Engineer (quota-stopped; ticket below) -> GPU QA |
| S2-21 | `how-molotov-cocktail-explodes` | ✅ | `7.4` (V2.1 -> V2.2 edited) | 🟠 Edited | Verify `--dry-run` -> launch GPU QA V2.2 -> QA Director |
| S2-22 | `how-c4-explosive-works` | ✅ | V2.1 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-c4-explosive-works/qa-25v22-22v21/` -> run `zackd-qa-director` |
| S2-23 | `how-bunker-buster-bomb-works` | ✅ | V2.1 verified | 🟡 **Ready for QA** | Launch GPU QA V2.1 immediately (`scripts/run_qa_generic.py`) |
| S2-24 | `how-tank-explosive-armor-works` | ✅ | `5.8` (V2.1 -> V2.2 edited) | 🟠 Edited | **Trim `era_mat_vfx.py` (365L) & `hero_era_brick.py` (366L)** -> GPU QA V2.2 |
| S2-25 | `how-navy-railgun-works` | ✅ | V2.2 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-navy-railgun-works/qa-25v22-22v21/` -> run `zackd-qa-director` |
| S2-26 | `how-parachute-opens-works` | ✅ | `5.4` (V2.1) | 🔴 **Re-dispatch** | Re-dispatch V2.2 Fix Engineer (quota-stopped; ticket below) -> GPU QA |
| S2-27 | `how-car-airbag-works` | ✅ | `4.0` (V2.1 -> V2.2 edited) | 🟠 Edited | Verify `--dry-run` (uses pre-baked `driver_mpfb.blend`) -> GPU QA V2.2 |
| S2-28 | `how-rocket-engine-works-space` | ✅ | V2.1 QA in S3 | 🔵 **QA PNGs Ready** | Download S3 `qa/how-rocket-engine-works-space/qa-13v21-28v21/` -> run `zackd-qa-director` |
| S2-29 | `how-smoke-grenade-works` | ✅ | `5.8` (V2.1 -> V2.2 edited) | 🟠 Edited | Verify `--dry-run` -> launch GPU QA V2.2 -> QA Director |
| S2-30 | `what-happens-plug-gun-barrel-mud` | ✅ | `5.8` (V2 -> V2.1 edited) | 🟠 Edited | Verify `--dry-run` -> launch GPU QA V2.1 -> QA Director |

### Saved Fix Tickets for the 4 Quota-Interrupted Engineers
- **`S2-14` (Cannon V2.3 — frames `1028/1054/1236` only; `0110/0340/0545/0840/1485` locked `9.4–9.6`):** Fix soldier boots, cross-belts, muzzle flame, trunnion X-ray; split `hero_target_soldier.py` (`423` lines -> `<=350`).
- **`S2-16` (Jet Launch V2.2):** Water-brake rebuild, flush nose-well, blown canopy, restored low steam, haze-grey carrier island, 3/4 twin afterburners.
- **`S2-20` (Crossbow V2.1):** Obsidian trigger cavity, rolling-nut/string engagement, jacket/gloves/skin, compound cams, glowing limbs, target bullseye, pine treeline, subtitle chunk.
- **`S2-26` (Parachute V2.2):** Fix skin poke-through (mask body verts in `skydiver_mpfb.blend`), flush patch, subdivided pilot chute + bridle, slider grommets, Cessna livery, pillowed canopy, tension glow, terrain/clouds, poses.

---

## 4. New-Machine Import & Setup Guide

### Step 1: Clone Repository & Check Health
```bash
git clone https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git
cd isaac-newton-gravity-prism-3d
git checkout main
python3 scripts/progress_status.py
```

### Step 2: Install Dependencies (Linux / Ubuntu 24.04)
```bash
pip install boto3 edge-tts numpy scipy soundfile pillow
sudo apt-get update && sudo apt-get install -y ffmpeg fluidsynth fluid-soundfont-gm
# Install Blender 5.3.0 (needed only for 3-second local --dry-run checks; GPU renders run in ECR Docker)
```

### Step 3: Configure Fresh AWS Credentials (`ap-southeast-2`)
```bash
export AWS_ACCESS_KEY_ID="<YOUR_NEW_KEY_ID>"
export AWS_SECRET_ACCESS_KEY="<YOUR_NEW_SECRET>"
export AWS_DEFAULT_REGION="ap-southeast-2"
# Infrastructure already live in AWS (no recreation needed):
#   S3 Bucket : sagemaker-ap-southeast-2-444127970371
#   Static Tar: s3://sagemaker-ap-southeast-2-444127970371/bundles/static_assets_v1.tar.gz
#   ECR Image : 444127970371.dkr.ecr.ap-southeast-2.amazonaws.com/studio-blender53-gpu:latest
#   Role ARN  : arn:aws:iam::444127970371:role/service-role/AmazonSageMaker-ExecutionRole-20261209T184857
#   Account limit: max 4 concurrent training instances across distinct types
#                  (ml.g5.8xlarge, ml.g5.4xlarge, ml.g6.4xlarge, ml.g5.2xlarge, ml.g6.8xlarge)
```

### Step 4: Instant Verification of All 10 Season-1 4K Links
```bash
python3 scripts/presign_s3_renders.py
```
- Instantly prints verified `HTTP 206` 7-day download URLs for all finished Season-1 4K60 MP4s (`01..10`) and Season-2 delivered V2 MP4s (`S2-02`, `S2-06`).
- If `09_Tracer` or `10_Glock` wasn't uploaded before key rotation, run the printed `src/sm_turbo_4k.py` command.

### Step 5: Resume Season-2 `>= 9.5/10` Loop in Exact Order
1. **Wave A (0 GPU cost — QA PNGs ALREADY in S3!):** Download QA PNGs for `S2-08, S2-09, S2-13, S2-17, S2-22, S2-25, S2-28` from `s3://sagemaker-ap-southeast-2-444127970371/qa/<slug>/<tag>/` and run `zackd-qa-director` (`.agents/agents/zackd-qa-director/agent.md`, strict `>= 9.5/10`).
2. **Wave B (Ready for GPU QA):**
   ```bash
   INST=ml.g5.8xlarge python3 scripts/run_qa_generic.py qa-15v22-23v21 how-submarine-dives-surfaces:v22 how-bunker-buster-bomb-works:v21
   ```
   Then run fast local `--dry-run` + line-count trim (`S2-07`, `S2-12`, `S2-24`) on the 12 edited episodes (`S2-01,07,10,11,12,18,19,21,24,27,29,30`) and batch-QA 2 episodes per GPU slot.
3. **Wave C (Re-dispatch 4 Quota-Stopped Fix Engineers):** `S2-14`, `S2-16`, `S2-20`, `S2-26` (keep concurrency <= 4–6 agents to avoid LLM quota spikes).
4. **Ship Each `>= 9.5` Approved Episode Immediately:**
   ```bash
   python3 scripts/run_720p_generic.py <slug> <builder_module> <tag> ml.g5.4xlarge
   ```

---

## 5. Copy-Paste Resume Prompt (For New Machine AI Session)

```text
Read AGENTS.md and PROGRESS_AND_HANDOFF.md, then run `python3 scripts/progress_status.py`.
1. First run `python3 scripts/presign_s3_renders.py` to deliver fresh verified 7-day Native 4K download links for all 10 Season-1 gun episodes (and finish 09 Tracer / 10 Glock only if missing from S3).
2. Then resume the Season-2 V2 strict >= 9.5/10 QA & 720p24 delivery loop from Section 3 of PROGRESS_AND_HANDOFF.md:
   - Wave A: Download existing S3 QA PNGs for S2-08, S2-09, S2-13, S2-17, S2-22, S2-25, S2-28 and audit with zackd-qa-director (strict >=9.5/10).
   - Wave B: Launch GPU QA for S2-15 & S2-23, trim >350L files on S2-07/12/24, verify & QA the 12 edited episodes.
   - Wave C: Re-dispatch the 4 quota-stopped Fix Engineers (S2-14, S2-16, S2-20, S2-26) in small waves.
   - Ship each approved (>=9.5) episode via `scripts/run_720p_generic.py` with HTTP 206 verification.
Keep updates concise in Hinglish and follow all AGENTS.md laws (<=350L/file, Real-Foley only, KeepAlive=0, 0 local CPU Cycles renders).
```
