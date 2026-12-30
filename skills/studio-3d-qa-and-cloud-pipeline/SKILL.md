---
name: studio-3d-qa-and-cloud-pipeline
description: Zero-defect 76-point 3D Shorts QA protocol (V7 Standard), <2s local Blender headless probes (P1-P5 anatomy, shader/curve safety, focus, raycast), PNG-only parallel Vision Swarm, mandatory 100%-frame 5-second chunk live-MP4 QA (qa_full_video_5s.py), qa_log.json discipline, Blender 5.3 Cycles OptiX cloud rendering on AWS SageMaker L4 ml.g6 (KeepAlive=0, native 720p30 & rolling 4-GPU 4K60 queue, use_persistent_data, atomic .encode_lock), strict CloudFront CDN invalidation-wait, and Git hygiene. Invoke before QA, cloud rendering, or final delivery.
---

# Studio 3D QA & Zero-Idle Cloud Pipeline Skill (V7 Standard)

Ensures **0 × P0 / 0 × P1** defects BEFORE spending cloud GPU minutes, fast `$0`-idle AWS SageMaker L4 rendering, **100%-frame 5-second chunk QA** on every live MP4, and verified `HTTP 206` CloudFront delivery. Paired with [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) and [`AGENTS.md`](../../AGENTS.md).

---

## 1. Stage 0 — Zero-GPU Local Pre-Flight Gates (`< 5s` Total, 100% Mandatory)

**ZERO Local CPU Renders Law**: Local VM has 2 CPU cores & NO GPU — NEVER run local CPU Cycles OR local CPU EEVEE renders! Local `/home/antigravity/tools/blender-5.3.0-linux-x64/blender --background` is strictly for `< 2s` read-only scene inspection, math/BVH probes, and `.blend` packing.

Run ALL 4 gates before booting ANY cloud GPU:
1. **Code & File-Cap Lint**:
   - `python3 -m compileall -q src audio` (0 syntax errors).
   - `python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py <ep>/src` (`0 FAIL`, EVERY `.py`/`.md` strictly `<= 350` lines).
2. **Framing & Raycast Gate (`verify_framing.py` — `< 0.2s`, 100% PASS)**:
   - Hero/eyes inside `NDC Y = -0.24..+0.60`, clear of subtitles (`NDC Y >= -0.52`), crown `NDC Y <= 0.88`.
   - All 8 hero AABB corners inside `|NDC X| <= 0.86` (including recoil-shake peaks); `Goyal S Mo` branding unclipped inside `|NDC X| <= 0.82`.
   - Raycast camera-to-hero clearance `> 0` on every beat (zero camera-inside-wall or foreground obstruction).
3. **Local `< 2s` Blender Headless 3D & Shader Probes**:
   - **Anatomy (P1–P5)**: Wrist `|FE| <= 45°`, `lowerarm02` twist ratio `0.50–0.70`, IK reach `<= 0.995`, `0` quat flips `> 90°`, `BVHTree` hand-vs-prop `>= -0.8mm` (`>= 3` fingertips `<= 5mm`), cloth-over-skin `>= 0.8mm`, boots `±3mm`, anti-freeze `RMS >= 0.15°/2s`, `V7_HeadHole_Axis` slip `<= 0.001mm`.
   - **Shader, Visibility & Curve Safety**: `0` `CURVES` with `radius < 1.2e-5` (prevents CUDA/OptiX crash!); `0` unlinked `Tangent` when `Anisotropic > 0.1`; `0` solid mid-metals `0.15..0.80`; `0` matte `Env_*` with `Diffuse Roughness < 0.5`; `0` macro cavity `AREA` lights `> 2.4W` within `0.50m`; `0` non-shaft lights with `visible_volume_scatter = True`; `0` fake `Emission > 0` on inner eyes or cutaway cavities; focus plane `|d_focus - d_hero| <= 12%`; NO inclusive `f=TOTAL_FRAMES` hide keys (drop/hide keys strictly `> TOTAL_FRAMES + 5` or via `keyframe_visibility(..., total_frames=tf)`).
   - **Cycles 5.3 Lock**: `use_persistent_data = True`, `use_animated_seed = True`, `volume_biased = True`, `denoising_quality = 'HIGH'`, `denoising_use_gpu = True`, `BLACKMAN_HARRIS (1.30)`.
4. **Audio & Subtitle Dry-Run (`< 2s`)**:
   - `audit_sfx_script()` returns **`0` synth Foley violations**.
   - Integrated loudness **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBTP`**, **VO `>= +6 dB`** above SFX, exact `250–400ms` digital silence **`0.00000`** at climax, `0.25s` FFmpeg subtitle burn-in dry-run passes (`Y = 1470–1540` @ 1080p, Sentence Case, `1–4` words/line).

---

## 2. Stage 1 — Cloud GPU QA, Vision Swarm & Mandatory 100%-Frame 5-Second Chunk QA

### Fast Cloud QA Renders (AWS SageMaker `ml.g6` L4 Pool — `<= 4 GPUs`, `KeepAlive=0`)
- Use `ap-southeast-2`, ECR `studio-blender53-gpu:latest`, bucket `sagemaker-ap-southeast-2-444127970371`, **pure `ml.g6` L4 pool** (`ml.g6.16xlarge, ml.g6.8xlarge, ml.g6.4xlarge, ml.g6.2xlarge` — `ml.g5.12xlarge`/`ml.g6.12xlarge` lack capacity in `ap-southeast-2`).
- **Stills QA**: Render 16–30 key hero/transition/subtitle frames at Full-HD `1080×1920` Cycles OptiX (`16–24 spp`, `use_persistent_data=True`, `~90s`).
- **Automated Telemetry (`< 15s`)**: Verify `0` black/NaN frames, temporal luma boil `< 2.5%` on static holds, active hero ROI sharpness, muzzle-flash-to-audio sync `±1f` (`16ms`), and exact loop seam `f=1 == f=TOTAL_FRAMES`.

### Mandatory 100%-Frame 5-Second Chunk Live-MP4 QA (`scripts/qa_full_video_5s.py`)
- **NEVER sign off on stills alone!** On EVERY rendered MP4 (both 720p30 gate and final 4K60 CDN MP4), run:
  `python3 scripts/qa_full_video_5s.py <local_or_cdn_mp4> --slug <slug> --out-dir <dir> [--f-headshot-s <t>]`
- Extracts and audits **100% of frames** of the live MP4 into 5-second contact sheets (`chunk_00_05s.jpg`..`chunk_20_end.jpg`), full-res peak PNGs (`peaks/`), and audio silence-floor/hiss/LUFS telemetry (`qa_5s_report.json`).
- **Visually inspect EVERY single 5-second contact sheet** + all `peaks/*.png` with Vision (`view_file`).
- **Exact V7 Defect Classes Caught ONLY by 100%-Frame 5s QA**:
  1. **Inclusive `f=TOTAL_FRAMES` Visibility Pops**: Props/SFX hiding on the final rendered frame (`f == TOTAL_FRAMES`). Fix: ALWAYS place off/hide keyframes strictly past **`TOTAL_FRAMES + 5`** or use `SA.keyframe_visibility(obj, wins, total_frames=tf)`.
  2. **Macro `+4 EV` Cavity Wash**: Overdriven `16–24W` tight-spread cavity `AREA` lamps at `0.35–0.46m` blowing cutaway internals to chalk-white (calibrate strictly to `1.6–2.4W`, `spread=64–76°`, deep albedos `(0.016..0.095)`).
  3. **Close-Up Recoil Edge Clipping**: Impact camera shake pushing hero chin, forehead, or gun barrel past the 9:16 portrait edges during peak recoil frames.

### PNG-Only Parallel Vision Swarm Protocol
- Spawn parallel Vision agents (`3–4` PNGs or 5s chunk sheets/agent + **1 gold reference frame** + [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md)).
- Vision agents use **`view_file` ONLY** (zero shell/code reading!) and return strict rows:
  `FRAME | CHECKPOINT_ID | YES/NO | P0/P1/P2 | 1-LINE VISUAL FIX`
- **Probe-Before-Fix & `qa_log.json`**: Log every round's failures in `qa_log.json` (never repeat the same defect twice!). Before editing ANY failing frame, confirm root cause with a `< 1s` local Blender probe, edit ONLY failing frames (protect locked beats!), and re-render strictly failing frames.
- **Approval Gate**: Issue **`VERDICT: APPROVED` ONLY at `0 × P0` and `0 × P1`** across all 76 checkpoints + `qa_full_video_5s.py` `PASS`, with an honest 7-pillar scorecard (Script, Direction, Sound, Camera & Framing, Actions & Physics, Expressions & Acting, Visual Look-Dev & Lighting).

---

## 3. Stage 2 — Production Rendering (`720p30` Fast & V7 Native `4K60` Rolling Queue)

### Exact V7 Cycles 5.3 Production Flags (`scripts/run_720p_aws_fast.py`, `scripts/run_v7_4k60_queue.py`, `src/sm_turbo_4k.py`)
- **NEVER render `scale=67%` or apply FFmpeg `scale`/`unsharp` halos** on either 720p30 or 4K60 encodes!
- **720p30 Fast QA/Delivery (`~5–8 min`, 4 shards)**: Render **native `720×1280 @ 100%`**, `30 fps`, `24–36 spp` OptiX (`adaptive_threshold=0.015`, `adaptive_min_samples=max(8, spp//4)`), `BLACKMAN_HARRIS (1.30)`, **`1 worker per GPU` + `use_persistent_data = True`** (zero 24GB L4 OOM!), FFmpeg `libx264 -crf 17 -pix_fmt yuv420p` + `AAC 320k @ 48 kHz`.
- **V7 Direct Native 4K60 Pipeline (`scripts/run_v7_4k60_queue.py` + `src/sm_turbo_4k.py`)**:
  - Rolling **4-GPU interleaved shards** (`<= 4` AWS L4 GPUs active across the entire queue, **`KeepAliveSeconds = 0`** = `$0` idle!).
  - Native **`2160×3840 @ 100%`** (`scale_pct=200`), **`60 fps`**, **`14 spp`** OptiX, **`use_persistent_data = True`**, **`518px` 4K compositor vignette blur**, **`BLACKMAN_HARRIS (1.30)`**.
  - **Clean 4K60 Encode**: **ZERO FFmpeg `scale`/`unsharp`** (only direct `ass=...` subtitle burn-in), `libx264 -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p` + `AAC 320k @ 48 kHz`.
  - **Atomic `.encode_lock`**: S3 lockfile guarantees only one shard encodes & uploads the final MP4 when 100% of frames exist in S3 (zero race-condition clobbering!).
- **Quota & Cost Law**: Always `AWS <= 4 GPUs` total active across all jobs, `KeepAliveSeconds = 0`, and verify `0` lingering SageMaker jobs after completion.

---

## 4. Stage 3 — CloudFront CDN Delivery, Mandatory Invalidation Wait & Git Hygiene

1. **Upload & Mandatory CloudFront Invalidation Wait (`EIW3WIOCAI1UN`)**:
   - Upload final MP4 to `s3://sagemaker-ap-southeast-2-444127970371/renders/<slug>/<file>.mp4` (sets `Cache-Control: public, max-age=604800`).
   - **CRITICAL CACHE LAW**: Because of `max-age=604800`, **EVERY overwrite MUST trigger CloudFront invalidation on Distribution `EIW3WIOCAI1UN` AND wait until status reaches `Completed`** (`aws cloudfront wait invalidation-completed --distribution-id EIW3WIOCAI1UN --id <inv_id>`) **BEFORE** running `scripts/qa_full_video_5s.py` against `https://d3o5oj0m014z9c.cloudfront.net/<slug>/<file>.mp4`!
2. **Live CDN Proof**: Verify `curl -sI -r 0-1023 <cdn_url>` returns **`HTTP/2 206`**, expected `Content-Length`, and `qa_full_video_5s.py` passes against the live CDN URL (confirming zero stale cache).
3. **Delivery Card**: Create/update a `UserFacing: true` `.url.json` artifact for the final video.
4. **Git Hygiene**: Delete temporary `*_stem.wav`, `*.blend1`, `__pycache__`; NEVER commit MP4s or `> 20 MB` `.blend` dumps; keep `AGENTS.md < 23.5 KB`; update `PROGRESS_AND_HANDOFF.md` + `VIRAL_SHORTS_ROADMAP.md`; commit & push cleanly as `ssghtc002-sudo` / `ssghtc002@gmail.com`.

