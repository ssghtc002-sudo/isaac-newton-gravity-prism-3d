"""Parallel 10-GPU Cloud V17 Renderer for Modal.com (`how-bulletproof-vest-works`, 30.0s / 1800f @ 60fps)."""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "how-bulletproof-vest-works-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
EPISODE_SUBDIR = "episodes/how-bulletproof-vest-works"
SAFE_NAME = "how_bulletproof_vest_works"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
TOTAL_FRAMES = 1590
FPS = 60

app = modal.App(APP_NAME)
studio_volume = modal.Volume.from_name(STUDIO_VOLUME_NAME, create_if_missing=True)

# Exact byte-for-byte match with cached studio image (instant warm boot on Modal!)
studio_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install(
        "ca-certificates",
        "curl",
        "ffmpeg",
        "fontconfig",
        "git",
        "libass9",
        "libegl1",
        "libgl1",
        "libgomp1",
        "libsm6",
        "libxfixes3",
        "libxi6",
        "libxkbcommon0",
        "libxrender1",
        "libxxf86vm1",
        "unzip",
        "xorg",
        "xz-utils",
        "zip",
    )
    .env(
        {
            "HOME": "/root",
            "CYCLES_BACKEND": "CUDA",
            "OIDN_GPU": "0",
            "BLENDER_THREADS": "4",
            "OMP_NUM_THREADS": "4",
        }
    )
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


@app.function(
    image=studio_image,
    gpu=["L40S", "A100-40GB", "L4"],
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    max_containers=10,
    scaledown_window=300,
    timeout=5400,
    retries=2,
)
def render_frame_list(
    frame_list: list[int],
    samples: int = 16,
    scale: int = 200,
    run_id: str = "",
    use_8bit: bool = False,
) -> list[tuple[int, bytes]]:
    import os
    import shutil
    import subprocess
    import tarfile
    import time

    t0 = time.time()
    studio_volume.reload()
    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"

    # Always render to local NVMe SSD (zero slow network FUSE writes per frame!)
    out_dir = f"/tmp/frames_{frame_list[0]}_{frame_list[-1]}_{len(frame_list)}"
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir, exist_ok=True)

    frames_csv = ",".join(str(f) for f in frame_list)
    cmd = [
        "/opt/blender/blender",
        "--background",
        "--enable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        "src/build_vest_scene.py",
        "--",
        "--preview-frames",
        frames_csv,
        "--samples",
        str(samples),
        "--scale",
        str(scale),
        "--frames-dir",
        out_dir,
    ]
    if use_8bit:
        cmd.append("--use-8bit")

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = f"{STUDIO_MOUNT_PATH}/cc0"
    env["CYCLES_BACKEND"] = "OPTIX"
    env["OIDN_GPU"] = "1"
    res = subprocess.run(cmd, cwd=ep_dir, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-50:] + res.stderr.splitlines()[-50:])
        raise RuntimeError(f"Blender failed on frames {frame_list[0]}..{frame_list[-1]}:\n{tail}")

    for f in frame_list:
        fp = Path(out_dir) / f"frame_{f:04d}.png"
        if not fp.is_file():
            raise FileNotFoundError(f"Missing rendered frame: {fp}")

    if run_id:
        vol_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
        vol_dir.mkdir(parents=True, exist_ok=True)
        tar_path = vol_dir / f"chunk_{frame_list[0]:04d}_{frame_list[-1]:04d}_{len(frame_list):04d}.tar"
        with tarfile.open(tar_path, "w") as tf:
            for f in frame_list:
                fp = Path(out_dir) / f"frame_{f:04d}.png"
                tf.add(fp, arcname=fp.name)
        shutil.rmtree(out_dir, ignore_errors=True)
        studio_volume.commit()
        print(
            f"[Modal GPU Worker] Finished {len(frame_list)} PNG frames ({frame_list[0]}..{frame_list[-1]}, "
            f"scale={scale}%) -> {tar_path.name} in {time.time() - t0:.1f}s!",
            flush=True,
        )
        return [(f, b"") for f in frame_list]

    print(
        f"[Modal GPU Worker] Finished {len(frame_list)} PNG frames ({frame_list[0]}..{frame_list[-1]}, scale={scale}%) "
        f"in {time.time() - t0:.1f}s!",
        flush=True,
    )
    return [(f, (Path(out_dir) / f"frame_{f:04d}.png").read_bytes()) for f in frame_list]


@app.function(
    image=studio_image,
    cpu=8.0,
    memory=16384,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=7200,
)
def build_full_hd_short(
    workers: int = 10,
    samples: int = 12,
    scale: int = 200,
    upscale_4k: bool = True,
    draft_preview: bool = False,
    fast_480p: bool = False,
) -> tuple[bytes, str]:
    import os
    import shutil
    import subprocess
    import sys
    import time
    import uuid

    t0 = time.time()
    workers = max(1, min(10, workers))
    run_id = f"vest_{int(t0)}_{uuid.uuid4().hex[:6]}"

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    ep_src = f"{repo_root}/{EPISODE_SUBDIR}/src"
    if ep_src not in sys.path:
        sys.path.insert(0, ep_src)
    import modal_helpers  # noqa: E402

    all_target_frames, chunks, out_fps, out_label = modal_helpers.plan_render_chunks(
        workers, samples, scale, upscale_4k, draft_preview, fast_480p, TOTAL_FRAMES, FPS, run_id,
    )
    n_target = len(all_target_frames)
    print(f"[Modal Cloud Coordinator] Launching {len(chunks)} GPUs for {n_target} frames -> {out_label}...", flush=True)

    modal_helpers.prewarm_v17_assets(repo_root, EPISODE_SUBDIR, STUDIO_MOUNT_PATH, studio_volume)

    count_done = sum(len(chunk_out) for chunk_out in render_frame_list.starmap(chunks))
    if count_done != n_target:
        raise RuntimeError(f"Expected {n_target} frames, received {count_done}")

    t_enc = time.time()
    studio_volume.reload()
    vol_render_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
    seq_dir = Path("/tmp/seq_links")
    modal_helpers.link_volume_sequence(vol_render_dir, all_target_frames, seq_dir)

    print(
        f"[Modal Cloud Coordinator] All {n_target} frames rendered in {(t_enc - t0) / 60:.2f} min "
        f"(unpacked to NVMe in {time.time() - t_enc:.1f}s)! Encoding {out_label} MP4...",
        flush=True,
    )

    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"
    os.chdir(ep_dir)
    modal_helpers.check_or_rebuild_audio(ep_dir)
    final_mp4, probe = modal_helpers.encode_final_mp4(
        seq_dir=seq_dir,
        safe_name=SAFE_NAME,
        out_fps=out_fps,
        upscale_4k=upscale_4k,
        draft_preview=draft_preview,
        fast_480p=fast_480p,
    )

    mp4_bytes = final_mp4.read_bytes()
    shutil.rmtree(vol_render_dir, ignore_errors=True)
    studio_volume.commit()
    return mp4_bytes, probe


@app.function(
    image=studio_image,
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=1800,
)
def prewarm_cache_only() -> None:
    import subprocess
    import sys

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    ep_src = f"{repo_root}/{EPISODE_SUBDIR}/src"
    if ep_src not in sys.path:
        sys.path.insert(0, ep_src)
    import modal_helpers  # noqa: E402

    modal_helpers.prewarm_v17_assets(repo_root, EPISODE_SUBDIR, STUDIO_MOUNT_PATH, studio_volume)


@app.local_entrypoint()
def main(
    workers: int = 10,
    samples: int = 16,
    scale: int = 200,
    upscale_4k: bool = True,
    draft_preview: bool = False,
    fast_480p: bool = False,
    qa_frames: str = "",
    qa_strip: bool = False,
    out: str = "",
    output: str = "",
) -> None:
    import sys
    import time

    t0 = time.time()
    out_target = out or output
    repo_src = Path(__file__).resolve().parents[2] / "src"
    if str(repo_src) not in sys.path:
        sys.path.insert(0, str(repo_src))
    ep_src = str(Path(__file__).resolve().parent / "src")
    if ep_src not in sys.path:
        sys.path.insert(0, ep_src)
    import modal_helpers  # noqa: E402

    if qa_strip or qa_frames:
        modal_helpers.run_local_qa_pipeline(
            qa_frames=qa_frames,
            qa_strip=qa_strip,
            out_target=out_target,
            workers=workers,
            samples=samples,
            total_frames=TOTAL_FRAMES,
            fps=FPS,
            prewarm_fn=prewarm_cache_only.remote,
            render_starmap_fn=render_frame_list.starmap,
            t0=t0,
        )
        return

    mp4_bytes, probe = build_full_hd_short.remote(
        workers=workers,
        samples=samples,
        scale=scale,
        upscale_4k=upscale_4k,
        draft_preview=draft_preview,
        fast_480p=fast_480p,
    )
    if not out_target:
        suffix = "qa_480p" if fast_480p else ("draft_720p" if draft_preview else ("4k" if upscale_4k else "1080p"))
        out_target = f"{SAFE_NAME}_{suffix}.mp4"
    out_path = Path(out_target).resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"\nDONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / (1024 * 1024):.1f} MB -> {out_path}")
    print(f"ffprobe: {probe}")
