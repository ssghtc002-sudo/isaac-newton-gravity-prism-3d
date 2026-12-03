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


def _sync_repo() -> str:
    import subprocess
    import sys

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root, shell=True, check=True,
    )
    for p in (f"{repo_root}/src", f"{repo_root}/{EPISODE_SUBDIR}/src"):
        if p not in sys.path:
            sys.path.insert(0, p)
    return repo_root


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
    import shutil
    import time

    del run_id
    t0 = time.time()
    studio_volume.reload()
    ep_dir = f"{_sync_repo()}/{EPISODE_SUBDIR}"
    import modal_helpers  # noqa: E402

    out_dir = Path(f"/tmp/frames_{frame_list[0]}_{frame_list[-1]}_{len(frame_list)}")
    modal_helpers.render_blender_frames(
        ep_dir, frame_list, samples, scale, use_8bit, out_dir, STUDIO_MOUNT_PATH, "qa",
    )
    out = [(f, (out_dir / f"frame_{f:04d}.png").read_bytes()) for f in frame_list]
    shutil.rmtree(out_dir, ignore_errors=True)
    print(
        f"[Modal GPU QA] Finished {len(frame_list)} PNGs ({frame_list[0]}..{frame_list[-1]}, scale={scale}%) "
        f"in {time.time() - t0:.1f}s!",
        flush=True,
    )
    return out


@app.function(
    image=studio_image,
    gpu=["L40S", "H100", "A100-40GB", "L4"],
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    max_containers=10,
    scaledown_window=300,
    timeout=5400,
    retries=2,
)
def render_video_segment(chunk: dict) -> tuple[int, bytes]:
    import os
    import shutil
    import time

    t0 = time.time()
    studio_volume.reload()
    repo_root = _sync_repo()
    import modal_helpers  # noqa: E402
    import studio_render_core  # noqa: E402

    chunk_idx = int(chunk["chunk_idx"])
    frame_list = [int(f) for f in chunk["frame_list"]]
    samples, scale = int(chunk["samples"]), int(chunk["scale"])
    use_8bit = bool(chunk.get("use_8bit", False))

    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"
    out_dir = Path(f"/tmp/seg_{chunk_idx}")
    seq_dir = Path(f"/tmp/seg_{chunk_idx}_seq")
    seg_mp4 = Path(f"/tmp/seg_{chunk_idx}.mp4")
    shutil.rmtree(seq_dir, ignore_errors=True)
    seg_mp4.unlink(missing_ok=True)
    seq_dir.mkdir(parents=True, exist_ok=True)

    modal_helpers.render_blender_frames(
        ep_dir, frame_list, samples, scale, use_8bit, out_dir, STUDIO_MOUNT_PATH, f"seg {chunk_idx}",
    )
    t_render = time.time() - t0
    for seq_i, f in enumerate(frame_list, start=1):
        os.symlink(out_dir / f"frame_{f:04d}.png", seq_dir / f"seq_{seq_i:04d}.png")

    t_enc0 = time.time()
    ep_path = Path(ep_dir)
    seg_path = studio_render_core.encode_worker_video_segment(
        seq_dir=seq_dir,
        start_time_s=float(chunk["start_time_s"]),
        out_fps=int(chunk["out_fps"]),
        upscale_4k=bool(chunk["upscale_4k"]),
        draft_preview=bool(chunk["draft_preview"]),
        fast_480p=bool(chunk["fast_480p"]),
        subtitles_ass=ep_path / "subtitles/subtitles.ass",
        fonts_dir=ep_path / "subtitles/fonts",
        out_mp4=seg_mp4,
        is_native_4k=(scale >= 200),
    )
    t_enc = time.time() - t_enc0
    seg_bytes = seg_path.read_bytes()
    shutil.rmtree(out_dir, ignore_errors=True)
    shutil.rmtree(seq_dir, ignore_errors=True)
    seg_path.unlink(missing_ok=True)
    seg_path.with_suffix(".ass").unlink(missing_ok=True)
    print(
        f"[Modal GPU Seg {chunk_idx}] {len(frame_list)}f ({frame_list[0]}..{frame_list[-1]}, "
        f"scale={scale}%, {samples}spp) render={t_render:.1f}s encode={t_enc:.1f}s "
        f"total={time.time() - t0:.1f}s ({len(seg_bytes) / 1e6:.2f} MB)",
        flush=True,
    )
    return chunk_idx, seg_bytes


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
    import time

    t0 = time.time()
    workers = max(1, min(10, workers))
    repo_root = _sync_repo()
    import modal_helpers  # noqa: E402
    import studio_render_core  # noqa: E402

    beat_weights = [(1, 294, 1.35), (295, 582, 0.78), (583, 1206, 1.65), (1207, 1590, 1.35)]
    all_target_frames, chunks, out_fps, out_label = studio_render_core.plan_weighted_contiguous_chunks(
        total_frames=TOTAL_FRAMES, fps=FPS, workers=workers, samples=samples, scale=scale,
        upscale_4k=upscale_4k, draft_preview=draft_preview, fast_480p=fast_480p, beat_weights=beat_weights,
    )
    print(
        f"[Modal Cloud Coordinator] Launching {len(chunks)} GPUs for {len(all_target_frames)} frames -> {out_label}...",
        flush=True,
    )
    modal_helpers.prewarm_v17_assets(repo_root, EPISODE_SUBDIR, STUDIO_MOUNT_PATH, studio_volume)

    segment_items = list(render_video_segment.map(chunks))
    if len(segment_items) != len(chunks):
        raise RuntimeError(f"Expected {len(chunks)} video segments, received {len(segment_items)}")

    t_mux = time.time()
    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"
    os.chdir(ep_dir)
    modal_helpers.check_or_rebuild_audio(ep_dir)
    suffix = "qa_480p" if fast_480p else ("draft_720p" if draft_preview else ("4k" if upscale_4k else "1080p"))
    final_mp4 = Path(f"/tmp/{SAFE_NAME}_{suffix}.mp4")
    final_mp4, probe = studio_render_core.concat_segments_and_mux_audio(
        segment_items, Path("audio/output/master_audio.wav"), final_mp4,
    )
    print(
        f"[Modal Cloud Coordinator] Rendered {len(chunks)} segments in {(t_mux - t0) / 60:.2f} min + "
        f"concat/mux ({out_fps}fps) in {time.time() - t_mux:.1f}s!",
        flush=True,
    )
    mp4_bytes = final_mp4.read_bytes()
    final_mp4.unlink(missing_ok=True)
    return mp4_bytes, probe


@app.function(
    image=studio_image,
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=1800,
)
def prewarm_cache_only() -> None:
    repo_root = _sync_repo()
    import modal_helpers  # noqa: E402

    modal_helpers.prewarm_v17_assets(repo_root, EPISODE_SUBDIR, STUDIO_MOUNT_PATH, studio_volume)


@app.local_entrypoint()
def main(
    workers: int = 10,
    samples: int = 12,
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
    for p in (str(Path(__file__).resolve().parents[2] / "src"), str(Path(__file__).resolve().parent / "src")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import modal_helpers  # noqa: E402

    if qa_strip or qa_frames:
        modal_helpers.run_local_qa_pipeline(
            qa_frames=qa_frames, qa_strip=qa_strip, out_target=out_target,
            workers=workers, samples=samples, total_frames=TOTAL_FRAMES, fps=FPS,
            prewarm_fn=prewarm_cache_only.remote, render_starmap_fn=render_frame_list.starmap, t0=t0,
        )
        return

    mp4_bytes, probe = build_full_hd_short.remote(
        workers=workers, samples=samples, scale=scale,
        upscale_4k=upscale_4k, draft_preview=draft_preview, fast_480p=fast_480p,
    )
    if not out_target:
        suffix = "qa_480p" if fast_480p else ("draft_720p" if draft_preview else ("4k" if upscale_4k else "1080p"))
        out_target = f"{SAFE_NAME}_{suffix}.mp4"
    out_path = Path(out_target).resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"\nDONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / (1024 * 1024):.1f} MB -> {out_path}")
    print(f"ffprobe: {probe}")
