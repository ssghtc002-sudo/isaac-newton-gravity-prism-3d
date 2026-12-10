"""
Modal 10-GPU Cloud V18 Turbo Renderer for `how-silencer-works` (<= 295 lines).
Supports `--qa-frames`, `--qa-strip`, `--draft-preview`, `--fast-480p`, and Direct Native 4K (`2160x3840 @ 60fps`).
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "how-silencer-works-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
EPISODE_SUBDIR = "episodes/how-silencer-works"
SAFE_NAME = "how_silencer_works"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
TOTAL_FRAMES = 1800
FPS = 60

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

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
        "&& mkdir -p /opt/blender "
        "&& tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 "
        "&& rm -f /tmp/blender.tar.xz",
        "git clone --depth 1 -q https://github.com/makehumancommunity/mpfb2.git /tmp/mpfb2 "
        "&& (cd /tmp/mpfb2/src && zip -qr /tmp/mpfb.zip mpfb) "
        "&& /opt/blender/blender -b --command extension install-file -r user_default -e /tmp/mpfb.zip "
        "&& rm -rf /tmp/mpfb2 /tmp/mpfb.zip",
    )
    .run_commands(
        f"git clone --depth 1 {REPO_URL} /opt/newton_repo "
        f"&& mkdir -p /tmp/mpfb_packs "
        f"&& curl -fSL --retry 3 '{ASSET_URL}' -o /tmp/mpfb_packs/mpfb_newton_v8_4k_assets.zip "
        "&& MPFB_PACKS_DIR=/tmp/mpfb_packs /opt/blender/blender --background --python-exit-code 1 "
        "--python /opt/newton_repo/src/install_mpfb_packs.py "
        "&& rm -rf /tmp/mpfb_packs",
    )
)


def _sync_repo(repo_root: str = "/opt/newton_repo") -> None:
    import subprocess
    subprocess.run("git fetch --depth 1 -q origin main && git reset --hard -q origin/main", cwd=repo_root, shell=True, check=True)


def _prewarm_cc0(repo_root: str) -> None:
    import sys
    for p in (f"{repo_root}/src", f"{repo_root}/{EPISODE_SUBDIR}/src"):
        if p not in sys.path:
            sys.path.insert(0, p)
    import cc0_assets as cc0  # noqa: E402
    import silencer_contract as C  # noqa: E402

    cc0_root = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_root.mkdir(parents=True, exist_ok=True)
    for fn, args, kw in (
        (cc0.fetch_polyhaven_hdri, (C.ASSET_IDS["hdri_sky"],), {"res": "2k", "cache_dir": cc0_root}),
        (cc0.fetch_polyhaven_pbr, (C.ASSET_IDS["pbr_metal"],), {"res": "2k", "cache_dir": cc0_root}),
        (cc0.fetch_blendkit_asset, (C.ASSET_IDS["pistol_blendkit_query"],), {"asset_type": "model", "cache_dir": cc0_root}),
        (cc0.fetch_blendkit_asset, (C.ASSET_IDS["ammo_blendkit_query"],), {"asset_type": "model", "cache_dir": cc0_root}),
    ):
        try:
            fn(*args, **kw)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm] {args}: {exc}", flush=True)
    studio_volume.commit()


def _interleave(frames: list[int], n_workers: int) -> list[list[int]]:
    n = max(1, int(n_workers))
    return [c for i in range(n) if (c := list(frames[i::n]))]


@app.function(
    image=studio_image, gpu=["RTX-PRO-6000", "L40S", "L4"], cpu=4.0, memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume}, max_containers=10,
    scaledown_window=15, timeout=5400, retries=2,
)
def render_frame_list(
    frame_list: list[int], samples: int = 16, scale: int = 200,
    run_id: str = "", worker_idx: int = 0, use_8bit: bool = False,
) -> list[tuple[int, bytes]]:
    import os
    import shutil
    import subprocess
    import tarfile
    import time

    t0 = time.time()
    studio_volume.reload()
    repo_root = "/opt/newton_repo"
    _sync_repo(repo_root)

    local_dir = Path(f"/tmp/frames_w{worker_idx}_{frame_list[0]}_{len(frame_list)}")
    shutil.rmtree(local_dir, ignore_errors=True)
    local_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "/opt/blender/blender", "--background", "--enable-autoexec", "--python-exit-code", "1",
        "--python", "src/build_silencer_scene.py", "--",
        "--preview-frames", ",".join(str(f) for f in frame_list),
        "--samples", str(samples), "--scale", str(scale), "--frames-dir", str(local_dir),
    ]
    if use_8bit:
        cmd.append("--use-8bit")

    env = os.environ.copy()
    env["CYCLES_BACKEND"] = "OPTIX"
    env["OIDN_GPU"] = "1"
    env["STUDIO_CC0_CACHE"] = f"{STUDIO_MOUNT_PATH}/cc0"
    res = subprocess.run(cmd, cwd=f"{repo_root}/{EPISODE_SUBDIR}", env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-40:] + res.stderr.splitlines()[-40:])
        raise RuntimeError(f"Blender failed on {frame_list[:3]}..{frame_list[-1]}:\n{tail}")

    print(f"[Worker {worker_idx}] Rendered {len(frame_list)}f ({scale}%, {samples}spp OPTIX) in {time.time() - t0:.1f}s", flush=True)
    if run_id:
        vol_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
        vol_dir.mkdir(parents=True, exist_ok=True)
        tar_path = vol_dir / f"worker_{worker_idx:02d}.tar"
        with tarfile.open(tar_path, "w") as tf:
            for f in frame_list:
                fp = local_dir / f"frame_{f:04d}.png"
                tf.add(fp, arcname=fp.name)
        studio_volume.commit()
        return [(f, b"") for f in frame_list]
    return [(f, (local_dir / f"frame_{f:04d}.png").read_bytes()) for f in frame_list]


@app.function(image=studio_image, cpu=4.0, memory=4096, volumes={STUDIO_MOUNT_PATH: studio_volume}, timeout=900)
def prewarm_cache_only() -> None:
    _sync_repo("/opt/newton_repo")
    _prewarm_cc0("/opt/newton_repo")


@app.function(image=studio_image, cpu=8.0, memory=16384, volumes={STUDIO_MOUNT_PATH: studio_volume}, timeout=7200)
def build_full_hd_short(
    workers: int = 10, samples: int = 12, scale: int = 200,
    upscale_4k: bool = True, draft_preview: bool = False, fast_480p: bool = False,
) -> tuple[bytes, str]:
    import concurrent.futures
    import json
    import os
    import shutil
    import subprocess
    import sys
    import tarfile
    import time
    import uuid

    t0 = time.time()
    workers = max(1, min(10, workers))
    run_id = f"silencer_{int(t0)}_{uuid.uuid4().hex[:6]}"
    if fast_480p:
        scale, samples, out_fps, step, use_8bit = 45, 8, 30, 2, True
    elif draft_preview:
        scale, samples, out_fps, step, use_8bit = 67, 10, 30, 2, True
    else:
        scale = 200 if upscale_4k else scale
        out_fps, step, use_8bit = FPS, 1, (scale >= 200)

    frames = list(range(1, TOTAL_FRAMES + 1, step))
    stripes = _interleave(frames, workers)
    chunks = [(s, samples, scale, run_id, idx, use_8bit) for idx, s in enumerate(stripes)]

    repo_root = "/opt/newton_repo"
    _sync_repo(repo_root)
    _prewarm_cc0(repo_root)
    done = sum(len(b) for b in render_frame_list.starmap(chunks))
    if done != len(frames):
        raise RuntimeError(f"Expected {len(frames)} frames, got {done}")

    studio_volume.reload()
    vol_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
    raw_dir = Path("/tmp/unpacked_frames")
    shutil.rmtree(raw_dir, ignore_errors=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    def _unpack(tp: Path) -> None:
        with tarfile.open(tp, "r") as tf:
            tf.extractall(raw_dir)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        list(ex.map(_unpack, sorted(vol_dir.glob("worker_*.tar"))))

    seq_dir = Path("/tmp/seq_links")
    shutil.rmtree(seq_dir, ignore_errors=True)
    seq_dir.mkdir(parents=True, exist_ok=True)
    for idx, fn in enumerate(frames, start=1):
        os.symlink(raw_dir / f"frame_{fn:04d}.png", seq_dir / f"seq_{idx:04d}.png")

    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"
    os.chdir(ep_dir)
    if Path("audio/generate_audio.py").is_file():
        need = not Path("audio/output/master_audio.wav").is_file() or not Path("subtitles/subtitles.ass").is_file()
        if not need:
            try:
                vm = json.loads(Path("audio/output/voice_manifest.json").read_text(encoding="utf-8"))
                sys.path.insert(0, f"{ep_dir}/src")
                import silencer_contract as _C  # noqa: E402
                need = [ln["text"] for ln in vm.get("lines", [])] != [s["text"] for s in _C.VOICE_SEGMENTS]
            except Exception:  # noqa: BLE001
                need = True
        if need:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy", "scipy", "edge-tts"], check=True)
            subprocess.run([sys.executable, "audio/generate_audio.py", "--rebuild-all"], check=True)

    res_tag, wh, crf, lvl = (
        ("qa_480p", "480:854", "18", []) if fast_480p else
        ("draft_720p", "724:1286", "18", []) if draft_preview else
        ("4k", "2160:3840", "15", ["-level:v", "5.2"]) if upscale_4k else
        ("1080p", "1080:1920", "15", [])
    )
    final_mp4 = Path(f"/tmp/{SAFE_NAME}_{res_tag}.mp4")
    sharp = "5:5:0.45:5:5:0.0" if upscale_4k and not (draft_preview or fast_480p) else "3:3:0.30:3:3:0.0"
    vf = f"[0:v]scale={wh}:flags=lanczos,unsharp={sharp},format=yuv420p,ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
    subprocess.run([
        "ffmpeg", "-y", "-framerate", str(out_fps), "-i", str(seq_dir / "seq_%04d.png"),
        "-i", "audio/output/master_audio.wav", "-filter_complex", vf, "-map", "[vout]", "-map", "1:a",
        "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", *lvl, "-crf", crf,
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
        str(final_mp4), "-loglevel", "warning",
    ], check=True)
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration", "-of", "compact", str(final_mp4),
    ]).decode().strip()
    mp4_bytes = final_mp4.read_bytes()
    shutil.rmtree(vol_dir, ignore_errors=True)
    studio_volume.commit()
    return mp4_bytes, probe


@app.local_entrypoint()
def main(
    workers: int = 10, samples: int = 12, scale: int = 200, upscale_4k: bool = True,
    draft_preview: bool = False, fast_480p: bool = False, qa_frames: str = "", qa_strip: bool = False,
    out: str = "", output: str = "",
) -> None:
    import sys
    import time

    t0 = time.time()
    out_target = out or output
    repo_src = Path(__file__).resolve().parents[2] / "src"
    if str(repo_src) not in sys.path:
        sys.path.insert(0, str(repo_src))

    if qa_strip or qa_frames:
        import qa_strip as qstrip  # noqa: E402
        prewarm_cache_only.remote()
        qa_out = Path(out_target or "qa_frames").resolve()
        qa_out.mkdir(parents=True, exist_ok=True)
        flist = qstrip.get_qa_strip_frames(total_frames=TOTAL_FRAMES, step=30) if qa_strip else [int(x.strip()) for x in qa_frames.split(",") if x.strip()]
        stripes = _interleave(flist, min(workers, len(flist)))
        chunks = [(s, max(16, samples), 80, "", idx, True) for idx, s in enumerate(stripes)]
        saved = 0
        for batch in render_frame_list.starmap(chunks):
            for fnum, png_bytes in batch:
                (qa_out / f"frame_{fnum:04d}.png").write_bytes(png_bytes)
                saved += 1
        telemetry, sheets = qstrip.run_qa_strip_audit(qa_out, qa_out, fps=FPS, mode="general")
        print(f"DONE QA in {time.time() - t0:.1f}s! Saved {saved} PNGs + {len(sheets)} sheet(s) -> {qa_out} | passed={telemetry['passed']} warnings={telemetry['warning_count']}")
        return

    mp4_bytes, probe = build_full_hd_short.remote(workers=workers, samples=samples, scale=scale, upscale_4k=upscale_4k, draft_preview=draft_preview, fast_480p=fast_480p)
    suffix = "qa_480p" if fast_480p else ("draft_720p" if draft_preview else ("4k" if upscale_4k else "1080p"))
    out_path = Path(out_target or f"{SAFE_NAME}_{suffix}.mp4").resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"DONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / 1e6:.1f} MB -> {out_path}\nffprobe: {probe}")
