# New-Machine Setup, Architecture & Studio Guidelines

Companion to [`AGENTS.md`](AGENTS.md) (V20 Playbook) and [`PROGRESS_AND_HANDOFF.md`](PROGRESS_AND_HANDOFF.md). Follow this exact guide when importing the repository onto a fresh machine so GPU QA, 720p24 shipping, and Native 4K60 rendering work on Attempt #1.

---

## 1. Fresh Machine Import & Environment Setup (5 Minutes)

### Step 1 — Clone Repo & Run Instant Offline Health Check
```bash
git clone https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git
cd isaac-newton-gravity-prism-3d
git checkout main
python3 scripts/progress_status.py
```
Expected baseline output: `30/30` Real-Foley, `30/30` Python syntax, `30/30` `<= 350` lines/file, `30/30` framing QA, `30/30` animation audit.

### Step 2 — Install System & Python Dependencies (Ubuntu 24.04 / Linux)
```bash
pip install boto3 edge-tts numpy scipy soundfile pillow
sudo apt-get update && sudo apt-get install -y ffmpeg fluidsynth fluid-soundfont-gm jq curl
```
- **Blender 5.3.0 (Optional locally):** Only needed if you want to run local `--dry-run` checks or pre-bake new MPFB `.blend` characters. All Cycles QA & final renders run inside AWS ECR Docker (`studio-blender53-gpu:latest`), which already bundles Blender 5.3.0 + OptiX + OIDN GPU + FFmpeg.

### Step 3 — Configure Fresh AWS Credentials (`ap-southeast-2`)
```bash
export AWS_ACCESS_KEY_ID="<YOUR_NEW_IAM_KEY>"
export AWS_SECRET_ACCESS_KEY="<YOUR_NEW_IAM_SECRET>"
export AWS_DEFAULT_REGION="ap-southeast-2"
# Verify auth works:
python3 -c 'import boto3; print(boto3.client("sts", region_name="ap-southeast-2").get_caller_identity())'
```

### Step 4 — Existing Live AWS Infrastructure (Already Provisioned — Do NOT Recreate!)
| Resource | Exact Value |
|---|---|
| AWS Region | `ap-southeast-2` (Sydney) |
| S3 Bucket | `sagemaker-ap-southeast-2-444127970371` |
| Permanent Static Assets Tar | `s3://sagemaker-ap-southeast-2-444127970371/bundles/static_assets_v1.tar.gz` |
| SageMaker GPU Docker Image | `444127970371.dkr.ecr.ap-southeast-2.amazonaws.com/studio-blender53-gpu:latest` |
| SageMaker Execution Role | `arn:aws:iam::444127970371:role/service-role/AmazonSageMaker-ExecutionRole-20261209T184857` |
| Concurrent Instance Quota | **Max 4 instances total** across distinct instance types (`1` per type) |

---

## 2. Exact Production Commands Reference

### A. Verify & Presign All Season-1 4K + Delivered Season-2 Renders (Run First!)
```bash
python3 scripts/presign_s3_renders.py
```
- Checks S3 `HeadObject` + generates 7-day presigned URLs + verifies `HTTP 206` byte-range download.
- If `09 Tracer` or `10 Glock` is missing in S3, the script prints the exact 1-line relaunch command.

### B. Full-HD GPU QA (`1080×1920, 20 spp`, 2 Episodes per Job, `KeepAlive=0`)
```bash
INST=ml.g5.8xlarge python3 scripts/run_qa_generic.py qa-25v23-17v23 \
  how-navy-railgun-works:v23 how-fighter-jet-lands-ship:v23
```
- Packs code + audio + `episodes/*/assets/*.blend` (~3–6 MB, `< 4s`), renders all `QA_HERO_FRAMES` + 2 subtitle-burned frames (`sub_frame_*.png`), uploads to `s3://.../qa/<slug>/<tag>/`, and downloads locally to `/tmp/qa_s2_<round>/<slug>/`.
- **Distinct 4-Slot Instance Pool:** `ml.g5.8xlarge`, `ml.g5.4xlarge`, `ml.g6.4xlarge`, `ml.g5.2xlarge` (also `ml.g6.8xlarge`, `ml.g6.16xlarge`). Avoid `ml.g6.12xlarge`/`ml.g5.12xlarge` when AWS Sydney capacity is tight.

### C. Targeted 1–3 Frame Re-QA (Lock Passing Frames `>= 9.5`!)
When an episode already has locked frames (`S2-01` `f=1545`, `S2-07` `0651,1215,1465`, `S2-14` `1028,1054,1236`, `S2-22` `0300,1398,1548`), pass a custom `--specs-json` directly to `src/sm_turbo_runner.py` with ONLY the failing frame numbers:
```bash
python3 src/sm_turbo_runner.py --pack-code qa-fast4 \
  --slugs how-pistol-works,how-landmine-explodes,how-old-war-cannon-works,how-c4-explosive-works

python3 src/sm_turbo_runner.py --launch-qa qa-fast4 \
  --tag qa-fast4 --instance ml.g5.8xlarge --samples 20 --scale 100 --keep-alive 0 \
  --specs-json '[
    {"slug":"how-pistol-works","builder":"build_pistol_scene","frames":[1545],"sub_frames":[]},
    {"slug":"how-landmine-explodes","builder":"build_landmine_scene","frames":[651,1215,1465],"sub_frames":[]},
    {"slug":"how-old-war-cannon-works","builder":"build_cannon_scene","frames":[1028,1054,1236],"sub_frames":[]},
    {"slug":"how-c4-explosive-works","builder":"build_c4_scene","frames":[300,1398,1548],"sub_frames":[]}
  ]'
```

### D. Ship Approved (`>= 9.5/10`) Episode at `720p @ 24fps` (`--samples 16`, `KeepAlive=0`)
```bash
python3 scripts/run_720p_generic.py <slug> <builder_module> <tag> ml.g5.4xlarge
# Example:
python3 scripts/run_720p_generic.py how-pistol-works build_pistol_scene s2-01-v23-720p ml.g5.4xlarge
```
- Automatically reads `TOTAL_FRAMES` & `FPS` from `*_contract.py`, renders, burns vector `.ass` subtitles + `master_audio.wav`, uploads to S3, verifies `HTTP 206`, and prints the 7-day presigned download URL.

### E. Ship Native 4K @ 60fps (`2160×3840`, `scale=200%`, `12 spp`, On-Instance `CRF 15 High@L5.2`)
```bash
python3 src/sm_turbo_4k.py <slug> <builder_module> <tag> ml.g6.4xlarge 12
```
- Runs ~7–12 s/frame on single GPU (~2–3.5 hours per 960-frame episode), encodes on-instance, uploads directly to `s3://.../renders/<slug>/<slug>_<tag>_4k_60fps.mp4`.

---

## 3. Non-Negotiable Studio Laws & Pitfalls Avoided

1. **Strict `>= 9.5 / 10` QA Gate (`zackd-qa-director`):**
   - Agent definition is committed in [`.agents/agents/zackd-qa-director/agent.md`](.agents/agents/zackd-qa-director/agent.md) (all 7 director prompts are in `.agents/agents/`).
   - NEVER render final `720p24` or `4K60` below `9.5/10` or with ANY P0, P1, or distracting P2 defect.
   - Loop: `GPU QA` -> `zackd-qa-director` -> surgical Fix Engineer (only failing frames) -> targeted GPU re-QA -> repeat until `>= 9.5/10`.
2. **Permanent Real-Foley Audio (`src/studio_sfx_engine.py` + `assets/sfx_library/`):**
   - 64 genuine CC0 WAVs live in `assets/sfx_library/`. ZERO `np.sin`/`np.cos`/`randn`/`standard_normal` SFX allowed.
   - Always run `--sfx-only` when upgrading SFX so approved `en-US-BrianNeural` voiceovers & `voice_manifest.json` stay untouched.
   - Verify: `audit_sfx_script() == passed`, `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, exact `0.00000` climax BGM mute, and **delete `*_stem.wav`** after mastering.
3. **Hard `<= 350` Lines/File & Zero Local CPU Cycles Renders:**
   - Every `src/*.py`, `audio/*.py`, and `*.md` file MUST stay `<= 350` lines.
   - NEVER run Blender Cycles renders on local CPU! Local checks are pure-Python only (`compileall`, `wc -l`, `audit_animation_scene.py`, `verify_framing.py`).
4. **MPFB Pre-Baked `.blend` Law:**
   - SageMaker Docker has NO `mpfb` addon. Pre-baked human rigs (`episodes/how-car-airbag-works/assets/driver_mpfb.blend`, `episodes/how-parachute-opens-works/assets/skydiver_mpfb.blend`, `episodes/how-old-war-cannon-works/assets/redcoat_soldier_rig.blend`) MUST remain native `.blend` (NEVER `.glb`). `src/sm_turbo_runner.py` packs `episodes/*/assets/*.blend` automatically.
5. **Cycles / AgX Look-Dev Guardrails:**
   - Never set `visible_glossy=True` / `visible_transmission=True` on large `AREA` lights facing glass, water, or matte hulls.
   - Never stack pure `Transmission=1.0 + VolumeAbsorption` across multi-ply glass (use TIR-proof `Transparent + Fresnel Glass` + `LightPath.Is Shadow Ray -> Transparent BSDF`).
   - Route `Backfacing -> Transparent` on single-sided deck/hull X-ray shells; constrain X-ray windows inside interior bay walls.
   - Never use 100% opaque fireballs/smoke boulders — always use multi-shell Fresnel + domain-warped noise feathered transparency (`abs(dot(N,I))^2.1 * noise`) with AgX molten amber-gold emission `6–14`.
   - Never use `ShaderNodeTexBrick` masonry grids on aircraft/naval hulls, `clip_pred` open-mesh GLB slicing, or `subdiv=1, smooth=False` coal-chunk rocks.
6. **Multi-Agent & Git Hygiene:**
   - Keep active subagents `<= 20` (prefer waves of 6–12 to avoid LLM quota spikes); kill finished agents ONLY after reading their result.
   - NEVER commit `.mp4`, `*_stem.wav`, `*.blend1`, `__pycache__`, or AWS secrets to Git. Always deliver videos via S3 presigned URLs (`HTTP 206` verified) + `UserFacing: true` `.url.json` cards.
