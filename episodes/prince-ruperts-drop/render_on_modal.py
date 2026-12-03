"""
render_on_modal.py — V7.5 Turbo 10-GPU Modal Cloud Pipeline for `prince-ruperts-drop` (`<= 285` lines).
L40S/A100-40GB/L4 pool, runtime OPTIX + GPU OIDN, interleaved frame striping, local NVMe render ->
1 uncompressed .tar/worker unpacked via ThreadPoolExecutor, 8-bit post-AgX PNG at `scale >= 200`,
`--qa-frames`, `--qa-strip`, `--draft-preview`, and Direct Native 4K (`2160x3840 @ 60fps`).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import time
import uuid
import modal

APP_NAME = "prince-ruperts-drop-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = "https://raw.githubusercontent.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
EPISODE_SUBDIR, SAFE_NAME = "episodes/prince-ruperts-drop", "prince_ruperts_drop"
STUDIO_VOLUME_NAME, STUDIO_MOUNT_PATH = "studio-cc0-volume", "/mnt/studio_cache"
TURBO_GPU_POOL, QA_GPU_POOL, BATCH_SCALEDOWN_S = ["RTX-PRO-6000", "L40S"], ["L40S", "L4"], 15
TOTAL_FRAMES, FPS = 1800, 60

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Exact byte-for-byte match with warm-cached studio image on Modal
studio_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ca-certificates", "curl", "ffmpeg", "fontconfig", "git", "libass9",
        "libegl1", "libgl1", "libgomp1", "libsm6", "libxfixes3", "libxi6",
        "libxkbcommon0", "libxrender1", "libxxf86vm1", "unzip", "xorg", "xz-utils", "zip",
    )
    .env({"HOME": "/root", "CYCLES_BACKEND": "CUDA", "OIDN_GPU": "0", "BLENDER_THREADS": "4", "OMP_NUM_THREADS": "4"})
    .run_commands(
        "curl -fSL --retry 3 https://download.blender.org/release/Blender5.3/blender-5.3.0-linux-x64.tar.xz -o /tmp/blender.tar.xz "
        "&& mkdir -p /opt/blender && tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 && rm -f /tmp/blender.tar.xz",
        "git clone --depth 1 -q https://github.com/makehumancommunity/mpfb2.git /tmp/mpfb2 "
        "&& (cd /tmp/mpfb2/src && zip -qr /tmp/mpfb.zip mpfb) "
        "&& /opt/blender/blender -b --command extension install-file -r user_default -e /tmp/mpfb.zip && rm -rf /tmp/mpfb2 /tmp/mpfb.zip",
    )
    .run_commands(
        f"git clone --depth 1 {REPO_URL} /opt/newton_repo && mkdir -p /tmp/mpfb_packs "
        f"&& curl -fSL --retry 3 '{ASSET_URL}' -o /tmp/mpfb_packs/mpfb_newton_v8_4k_assets.zip "
        "&& MPFB_PACKS_DIR=/tmp/mpfb_packs /opt/blender/blender --background --python-exit-code 1 "
        "--python /opt/newton_repo/src/install_mpfb_packs.py && rm -rf /tmp/mpfb_packs",
    )
)


def _sync_repo(repo_root: str = "/opt/newton_repo") -> str:
    subprocess.run("git fetch --depth 1 -q origin main && git reset --hard -q origin/main", cwd=repo_root, shell=True, check=True)
    for p in (f"{repo_root}/src", f"{repo_root}/{EPISODE_SUBDIR}/src"):
        if p not in sys.path:
            sys.path.insert(0, p)
    return repo_root


def _prewarm_prd_assets() -> None:
    import cc0_assets as cc0  # noqa: E402
    import prd_contract as C  # noqa: E402

    cc0_root = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_root.mkdir(parents=True, exist_ok=True)
    for fn, key, kw in (
        (cc0.fetch_polyhaven_hdri, "hdri_studio", {"res": "2k"}),
        (cc0.fetch_polyhaven_pbr, "pbr_bench_slate", {"res": "2k"}),
        (cc0.fetch_polyhaven_pbr, "pbr_clamp_steel", {"res": "2k"}),
        (cc0.fetch_blendkit_asset, "blendkit_blowtorch", {"asset_type": "model"}),
        (cc0.fetch_blendkit_asset, "blendkit_beaker", {"asset_type": "model"}),
        (cc0.fetch_blendkit_asset, "blendkit_pliers", {"asset_type": "model"}),
    ):
        try:
            print(f"[Prewarm] {key} -> {fn(C.ASSET_IDS[key], cache_dir=cc0_root, **kw)}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm WARN] {key}: {exc}", flush=True)
    studio_volume.commit()


def _run_tar_worker(
    worker_idx: int, frame_list: list[int], samples: int, scale: int, use_8bit: bool, run_id: str,
) -> tuple[int, str, bytes]:
    t0 = time.time()
    studio_volume.reload()
    repo_root = _sync_repo()
    import studio_modal  # noqa: E402

    out_dir = Path(f"/tmp/prd_w{worker_idx}_{frame_list[0]}_{frame_list[-1]}")
    tar_local = Path(f"/tmp/prd_w{worker_idx:02d}.tar")
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    tar_local.unlink(missing_ok=True)

    cmd = [
        "/opt/blender/blender", "--background", "--enable-autoexec", "--python-exit-code", "1",
        "--python", "src/build_prd_scene.py", "--", "--preview-frames", ",".join(str(f) for f in frame_list),
        "--samples", str(samples), "--scale", str(scale), "--frames-dir", str(out_dir),
    ] + (["--use-8bit"] if use_8bit else [])
    env = studio_modal.get_optix_worker_env(f"{STUDIO_MOUNT_PATH}/cc0")
    env["BLENDER_FAST_TMP_PNG"] = "1"
    res = subprocess.run(cmd, cwd=f"{repo_root}/{EPISODE_SUBDIR}", env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-50:] + res.stderr.splitlines()[-50:])
        raise RuntimeError(f"Blender failed on worker {worker_idx} ({frame_list[0]}..{frame_list[-1]}):\n{tail}")

    with tarfile.open(tar_local, "w") as tf:
        for f in frame_list:
            fp = out_dir / f"frame_{f:04d}.png"
            if not fp.is_file():
                raise FileNotFoundError(f"Missing rendered frame: {fp}")
            tf.add(fp, arcname=fp.name)
    shutil.rmtree(out_dir, ignore_errors=True)

    print(f"[Worker {worker_idx:02d}] {len(frame_list)}f ({scale}%, {samples}spp) -> {tar_local.stat().st_size / 1e6:.1f} MB tar in {time.time() - t0:.1f}s", flush=True)
    if run_id:
        vol_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
        vol_dir.mkdir(parents=True, exist_ok=True)
        vol_tar = vol_dir / f"worker_{worker_idx:02d}.tar"
        shutil.copyfile(tar_local, vol_tar)
        tar_local.unlink(missing_ok=True)
        studio_volume.commit()
        return worker_idx, str(vol_tar), b""

    payload = tar_local.read_bytes()
    tar_local.unlink(missing_ok=True)
    return worker_idx, "", payload


@app.function(
    image=studio_image, gpu=TURBO_GPU_POOL, cpu=4.0, memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, max_containers=10, scaledown_window=BATCH_SCALEDOWN_S, timeout=5400, retries=2,
)
def render_frame_tar_worker(
    worker_idx: int, frame_list: list[int], samples: int = 12, scale: int = 200, use_8bit: bool = True, run_id: str = "",
) -> tuple[int, str, bytes]:
    return _run_tar_worker(worker_idx, frame_list, samples, scale, use_8bit, run_id)


@app.function(
    image=studio_image, gpu=QA_GPU_POOL, cpu=4.0, memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, max_containers=10, scaledown_window=BATCH_SCALEDOWN_S, timeout=3600, retries=2,
)
def render_qa_tar_worker(
    worker_idx: int, frame_list: list[int], samples: int = 12, scale: int = 67, use_8bit: bool = True, run_id: str = "",
) -> tuple[int, str, bytes]:
    return _run_tar_worker(worker_idx, frame_list, samples, scale, use_8bit, run_id)


@app.function(image=studio_image, cpu=4.0, memory=8192, volumes={STUDIO_MOUNT_PATH: studio_volume}, timeout=1800)
def prewarm_cache_only() -> None:
    _sync_repo()
    _prewarm_prd_assets()


def _check_or_rebuild_audio(ep_dir: Path) -> None:
    import prd_contract as C  # noqa: E402

    wav, ass, man = ep_dir / "audio/output/master_audio.wav", ep_dir / "subtitles/subtitles.ass", ep_dir / "audio/output/voice_manifest.json"
    need = not (wav.is_file() and wav.stat().st_size > 100_000 and ass.is_file() and man.is_file())
    if not need:
        try:
            vm = json.loads(man.read_text(encoding="utf-8"))
            segs = vm.get("segments") or vm.get("lines") or []
            ver = vm.get("audio_version") or vm.get("audioVersion", "")
            need = [s["text"] for s in segs] != [s["text"] for s in C.VOICE_SEGMENTS] or (C.AUDIO_VERSION and ver != C.AUDIO_VERSION)
        except Exception:  # noqa: BLE001
            need = True
    if need:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "scipy", "soundfile", "edge-tts"], check=True)
        subprocess.run([sys.executable, "audio/generate_audio.py", "--rebuild-all"], cwd=str(ep_dir), check=True)


@app.function(image=studio_image, cpu=8.0, memory=16384, volumes={STUDIO_MOUNT_PATH: studio_volume}, timeout=7200)
def build_full_hd_short(
    workers: int = 10, samples: int = 12, scale: int = 200,
    upscale_4k: bool = True, draft_preview: bool = False, fast_480p: bool = False,
) -> tuple[bytes, str]:
    t0, workers = time.time(), max(1, min(10, workers))
    run_id = f"prdv75_{int(t0)}_{uuid.uuid4().hex[:6]}"
    if fast_480p:
        scale, samples, out_fps, step, use_8bit = 45, 8, 30, 2, True
    elif draft_preview:
        scale, samples, out_fps, step, use_8bit = 67, 10, 30, 2, True
    else:
        scale, out_fps, step = (200 if upscale_4k else scale), FPS, 1
        use_8bit = scale >= 200

    repo_root = _sync_repo()
    import studio_modal  # noqa: E402

    _prewarm_prd_assets()
    frames = list(range(1, TOTAL_FRAMES + 1, step))
    jobs = [(i, ch, samples, scale, use_8bit, run_id) for i, ch in enumerate(studio_modal.interleave_frames(frames, workers))]
    print(f"[Coordinator] {len(jobs)} GPUs (interleaved) | {len(frames)}f @ {scale}%, {samples}spp, 8bit={use_8bit}", flush=True)

    worker_fn = render_qa_tar_worker if (fast_480p or draft_preview) else render_frame_tar_worker
    results = list(worker_fn.starmap(jobs))
    if len(results) != len(jobs):
        raise RuntimeError(f"Expected {len(jobs)} worker tarballs, got {len(results)}")

    studio_volume.reload()
    frames_dir, seq_dir = Path("/tmp/prd_unpacked"), Path("/tmp/prd_seq")
    for d in (frames_dir, seq_dir):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True, exist_ok=True)

    def _unpack(tar_path: str) -> None:
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(frames_dir)

    with ThreadPoolExecutor(max_workers=len(results)) as pool:
        list(pool.map(_unpack, [r[1] for r in results]))
    for idx, fn in enumerate(frames, start=1):
        os.symlink(frames_dir / f"frame_{fn:04d}.png", seq_dir / f"seq_{idx:04d}.png")

    ep_dir = Path(repo_root) / EPISODE_SUBDIR
    _check_or_rebuild_audio(ep_dir)
    tag, wh, crf, lvl, sharp = (
        ("qa_480p", "480:854", "18", [], "3:3:0.30:3:3:0.0") if fast_480p else
        ("draft_720p", "724:1286", "18", [], "3:3:0.30:3:3:0.0") if draft_preview else
        ("4k", "2160:3840", "15", ["-level:v", "5.2"], "5:5:0.45:5:5:0.0") if upscale_4k else
        ("1080p", "1080:1920", "15", [], "3:3:0.35:3:3:0.0")
    )
    final_mp4 = Path(f"/tmp/{SAFE_NAME}_{tag}.mp4")
    vf = f"[0:v]scale={wh}:flags=lanczos,unsharp={sharp},format=yuv420p,ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(out_fps), "-i", str(seq_dir / "seq_%04d.png"),
        "-i", "audio/output/master_audio.wav", "-filter_complex", vf, "-map", "[vout]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", *lvl, "-crf", crf, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(final_mp4), "-loglevel", "warning",
    ], cwd=str(ep_dir), check=True)
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration", "-of", "compact", str(final_mp4),
    ]).decode().strip()

    mp4_bytes = final_mp4.read_bytes()
    shutil.rmtree(Path(STUDIO_MOUNT_PATH) / "renders" / run_id, ignore_errors=True)
    studio_volume.commit()
    print(f"[Coordinator DONE] {tag} in {(time.time() - t0) / 60:.2f} min ({len(mp4_bytes) / 1e6:.1f} MB)", flush=True)
    return mp4_bytes, probe


@app.local_entrypoint()
def main(
    workers: int = 10, samples: int = 12, scale: int = 200, upscale_4k: bool = True,
    draft_preview: bool = False, fast_480p: bool = False, qa_frames: str = "", qa_strip: bool = False,
    out: str = "", output: str = "",
) -> None:
    t0, out_target = time.time(), out or output
    repo_src = Path(__file__).resolve().parents[2] / "src"
    if str(repo_src) not in sys.path:
        sys.path.insert(0, str(repo_src))
    import studio_modal  # noqa: E402

    if qa_strip or qa_frames:
        import qa_strip as qstrip  # noqa: E402

        qa_out = Path(out_target or "qa_frames").resolve()
        qa_out.mkdir(parents=True, exist_ok=True)
        if qa_strip:
            prewarm_cache_only.remote()
            flist, qa_scale, qa_samples = qstrip.get_qa_strip_frames(total_frames=TOTAL_FRAMES, step=30), 67, max(16, samples)
        else:
            flist = [int(x.strip()) for x in qa_frames.split(",") if x.strip()]
            qa_scale = 50 if samples <= 8 else (67 if samples <= 12 else 100)
            qa_samples = max(4, samples) if samples <= 8 else (samples if samples <= 12 else max(16, samples))
        n_w = 1 if (not qa_strip and samples <= 8 and len(flist) <= 6) else max(1, min(workers, len(flist)))
        jobs = [(i, ch, qa_samples, qa_scale, True, "") for i, ch in enumerate(studio_modal.interleave_frames(flist, n_w))]
        batches = list(render_qa_tar_worker.starmap(jobs))

        def _unpack_bytes(payload: bytes) -> int:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r") as tf:
                members = tf.getmembers()
                tf.extractall(qa_out)
                return len(members)

        with ThreadPoolExecutor(max_workers=len(batches)) as pool:
            saved = sum(pool.map(_unpack_bytes, [b[2] for b in batches]))
        telemetry, sheets = qstrip.run_qa_strip_audit(qa_out, qa_out, fps=FPS, mode="general")
        print(f"DONE QA in {time.time() - t0:.1f}s! {saved} PNGs ({qa_scale}%, {qa_samples}spp) + {len(sheets)} sheet(s) -> {qa_out} | passed={telemetry['passed']} warnings={telemetry['warning_count']}")
        for w in telemetry["warnings"]:
            print(f"  [WARN] {w}")
        return

    mp4_bytes, probe = build_full_hd_short.remote(
        workers=workers, samples=samples, scale=scale, upscale_4k=upscale_4k, draft_preview=draft_preview, fast_480p=fast_480p,
    )
    suffix = "qa_480p" if fast_480p else ("draft_720p" if draft_preview else ("4k" if upscale_4k else "1080p"))
    out_path = Path(out_target or f"{SAFE_NAME}_{suffix}.mp4").resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"DONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / 1e6:.1f} MB -> {out_path}\nffprobe: {probe}")
