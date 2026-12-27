---
name: studio-3d-qa-and-cloud-pipeline
description: Zero-defect 76-point 3D Shorts QA protocol, <2s local Blender headless probes (P1-P5 anatomy, shader/curve safety, focus, raycast), PNG-only parallel Vision Swarm, qa_log.json discipline, Blender 5.3 Cycles OptiX cloud rendering on AWS SageMaker L4 ml.g6 (KeepAlive=0, native 720p30 & 4K60, use_persistent_data), CloudFront CDN invalidation, and Git hygiene. Invoke before QA, cloud rendering, or final delivery.
---

# Studio 3D QA & Zero-Idle Cloud Pipeline Skill (V5 Standard)

Ensures **0 × P0 / 0 × P1** defects BEFORE spending cloud GPU minutes, fast `$0`-idle AWS SageMaker L4 rendering, and clean `HTTP 206` CloudFront delivery. Paired with [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) and [`AGENTS.md`](../../AGENTS.md).

---

## 1. Stage 0 — Zero-GPU Local Pre-Flight Gates (`< 5s` Total, 100% Mandatory)

**ZERO Local CPU Renders Law**: Local VM has 2 CPU cores & NO GPU — NEVER run local CPU Cycles OR local CPU EEVEE renders! Local `/home/antigravity/tools/blender-5.3.0-linux-x64/blender --background` is strictly for `< 2s` read-only scene inspection, math/BVH probes, and `.blend` packing.

Run ALL 4 gates before booting ANY cloud GPU:
1. **Code & File-Cap Lint**:
   - `python3 -m compileall -q src audio` (0 syntax errors).
   - `python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py <ep>/src` (`0 FAIL`, EVERY `.py`/`.md` strictly `<= 350` lines).
2. **Framing & Raycast Gate (`verify_framing.py` — `< 0.2s`, 100% PASS)**:
   - Hero/eyes inside `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown `NDC Y <= 0.88`.
   - All 8 hero AABB corners inside `|NDC X| <= 0.86`; `Goyal S Mo` branding unclipped inside `|NDC X| <= 0.82`.
   - Raycast camera-to-hero clearance `> 0` on every beat (zero camera-inside-wall or foreground obstruction).
3. **Local `< 2s` Blender Headless 3D & Shader Probes**:
   - **Anatomy (P1–P5)**: Wrist `|FE| <= 45°`, `lowerarm02` twist ratio `0.50–0.70`, IK reach `<= 0.995`, `0` quat flips `> 90°`, `BVHTree` hand-vs-prop `>= -0.8mm` (`>= 3` fingertips `<= 5mm`), cloth-over-skin `>= 0.8mm`, boots `±3mm`, anti-freeze `RMS >= 0.15°/2s`.
   - **Shader & Curve Safety**: `0` `CURVES` with `radius < 1.2e-5` (prevents CUDA/OptiX crash!); `0` unlinked `Tangent` when `Anisotropic > 0.1`; `0` solid mid-metals `0.15..0.80`; `0` matte `Env_*` with `Diffuse Roughness < 0.5`; `0` non-shaft lights with `visible_volume_scatter = True`; `0` fake `Emission > 0` on inner eyes or X-ray cavities; focus plane `|d_focus - d_hero| <= 12%`.
   - **Cycles 5.3 Lock**: `use_persistent_data = True`, `use_animated_seed = True`, `volume_biased = True`, `denoising_quality = 'HIGH'`, `denoising_use_gpu = True`, `BLACKMAN_HARRIS (1.30)`.
4. **Audio & Subtitle Dry-Run (`< 2s`)**:
   - `audit_sfx_script()` returns **`0` synth Foley violations**.
   - Integrated loudness **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBTP`**, **VO `>= +6 dB`** above SFX, exact `250–400ms` digital silence **`0.00000`** at climax, `0.25s` FFmpeg subtitle burn-in dry-run passes (`Y = 1470–1540` @ 1080p, Sentence Case, `1–4` words/line).

---

## 2. Stage 1 — Cloud GPU QA & Objective 76-Point Vision Swarm

### Fast Cloud QA Renders (AWS SageMaker `ml.g6` L4 Pool — `<= 4 GPUs`, `KeepAlive=0`)
- Use `ap-southeast-2`, ECR `studio-blender53-gpu:latest`, bucket `sagemaker-ap-southeast-2-444127970371`, **pure `ml.g6` L4 pool** (`ml.g6.16xlarge, ml.g6.8xlarge, ml.g6.4xlarge, ml.g6.2xlarge` — `ml.g5.12xlarge`/`ml.g6.12xlarge` lack capacity in `ap-southeast-2`).
- **Stills QA**: Render 16–30 key hero/transition/subtitle frames at Full-HD `1080×1920` Cycles OptiX (`16–24 spp`, `use_persistent_data=True`, `~90s`).
- **Automated Telemetry (`< 15s`)**: Verify `0` black/NaN frames, temporal luma boil `< 2.5%` on static holds, active hero ROI sharpness, muzzle-flash-to-audio sync `±1f` (`16ms`), and exact loop seam `f=1 == f=TOTAL_FRAMES`.

### PNG-Only Parallel Vision Swarm Protocol
- Spawn parallel Vision agents (`3–4` PNGs/agent + **1 gold reference frame** + [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md)).
- Vision agents use **`view_file` ONLY** (zero shell/code reading!) and return strict rows:
  `FRAME | CHECKPOINT_ID | YES/NO | P0/P1/P2 | 1-LINE VISUAL FIX`
- **Probe-Before-Fix & `qa_log.json`**: Log every round's failures in `qa_log.json` (never repeat the same defect twice!). Before editing ANY failing frame, confirm root cause with a `< 1s` local Blender probe, edit ONLY failing frames (protect locked beats like `S3-18` `p18v4r5` grip!), and re-render strictly failing frames.
- **Approval Gate**: Issue **`VERDICT: APPROVED` ONLY at `0 × P0` and `0 × P1`** across all 76 checkpoints, with an honest 7-pillar scorecard (Script, Direction, Sound, Camera & Framing, Actions & Physics, Expressions & Acting, Visual Look-Dev & Lighting).

---

## 3. Stage 2 — Production Rendering (`720p30` Fast & Native `4K60`)

### Exact V5 Cycles 5.3 Production Flags (`scripts/run_720p_aws_fast.py` & `src/sm_turbo_4k.py`)
- **NEVER render `scale=67%` + FFmpeg rescale + `unsharp=0.35`** (causes double-filter haloing!).
- **720p30 Delivery (`~5–8 min`, 4 shards)**: Render **native `720×1280 @ 100%`**, `30 fps`, `24–36 spp` OptiX (`adaptive_threshold=0.015`, `adaptive_min_samples=max(8, spp//4)`), `BLACKMAN_HARRIS (1.30)`, **`1 worker per GPU` + `use_persistent_data = True`** (zero 24GB L4 OOM!), FFmpeg `libx264 -crf 17 -pix_fmt yuv420p` + `AAC 320k @ 48 kHz`.
- **Direct Native 4K60 (`~55–70 min`, 4 speed-weighted shards)**: Render **native `2160×3840 @ 100%`**, `60 fps`, `12–16 spp` OptiX (`adaptive_threshold=0.012`), `CRF 15 High@L5.2`, `AAC 320k @ 48 kHz`.
- **Quota & Cost Law**: Always `AWS <= 4 GPUs` total active across jobs, **`KeepAliveSeconds = 0`** (`$0` idle!). Verify `0` lingering SageMaker jobs after completion.

---

## 4. Stage 3 — CloudFront CDN Delivery, Verification & Git Hygiene

1. **Upload & Invalidate**: Upload final MP4 to `s3://sagemaker-ap-southeast-2-444127970371/renders/<slug>/<file>.mp4`; if overwriting an existing CDN path, immediately run CloudFront invalidation on Distribution **`EIW3WIOCAI1UN`** (`https://d3o5oj0m014z9c.cloudfront.net/<slug>/<file>.mp4`)!
2. **Live CDN Proof**: Verify `curl -sI -r 0-1023 <cdn_url>` returns **`HTTP/2 206`**, valid `Content-Length`, AND extract 1–2 sanity frames directly from the live CDN URL if re-deploying a hotfix!
3. **Delivery Card**: Create/update a `UserFacing: true` `.url.json` artifact for the final video.
4. **Git Hygiene**: Delete temporary `*_stem.wav`, `*.blend1`, `__pycache__`; NEVER commit MP4s or `> 20 MB` `.blend` dumps; keep `AGENTS.md < 23.5 KB`; update `PROGRESS_AND_HANDOFF.md` + `VIRAL_SHORTS_ROADMAP.md`; commit & push cleanly as `ssghtc002-sudo` / `ssghtc002@gmail.com`.
