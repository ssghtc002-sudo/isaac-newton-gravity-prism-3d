"""
1-Command Parallel 10-GPU Cloud Renderer for Modal.com (Warm Studio Image Cache + Persistent Volume Edition!)
Episode: `backyard-nuclear-plant` — "How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0s @ 60fps, 900 frames)

Supports:
  - Direct Native 4K 16-Bit PNG -> 60fps MP4 (`--upscale-4k`, forced `scale=200`, `2160x3840`, 900 frames, 16 spp)
  - Direct Full HD 16-Bit PNG -> 60fps MP4 (`--no-upscale-4k`, `scale=100`, `1080x1920`, 900 frames, 16 spp)
  - Budget `--draft-preview` (`724x1286 @ 30fps`, `8 spp`, `frame_step=2`, 450 frames -> exact 15.000s MP4)
  - HD Visual QA `--qa-frames "1,78,278,465,665,860"` (`724x1286`, `16 spp` -> PNGs + `qa_telemetry.json`)
  - Full `0.5s` Storyboard `--qa-strip` (`range(1, 901, 30)` + `900`, parallel GPUs -> HD contact sheet + `qa_telemetry.json`)
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "backyard-nuclear-plant-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
EPISODE_SUBDIR = "episodes/backyard-nuclear-plant"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
TOTAL_FRAMES = 900
FPS = 60

EPISODE_CC0_HDRIS: tuple[str, ...] = ("autumn_field_puresky",)
EPISODE_CC0_TEXTURES: tuple[str, ...] = (
    "leafy_grass",
    "brown_mud_03",
    "concrete_floor_worn_001",
    "concrete_layers_02",
    "metal_plate",
    "roof_09",
    "wood_table_worn",
)
EPISODE_CC0_MODELS: tuple[str, ...] = (
    "garden_gnome",
    "tree_small_02",
    "Barrel_01",
)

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


def _sync_repo(repo_root: str = "/opt/newton_repo") -> None:
    import subprocess

    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )


def _warm_episode_cc0(repo_root: str = "/opt/newton_repo") -> None:
    """Pre-warm episode CC0 HDRI, 2K PBR maps, and `.gltf` 3D models into the persistent Volume."""
    import sys

    studio_volume.reload()
    if f"{repo_root}/src" not in sys.path:
        sys.path.insert(0, f"{repo_root}/src")
    try:
        import cc0_assets  # noqa: E402

        cc0_root = Path(STUDIO_MOUNT_PATH) / "cc0"
        cc0_root.mkdir(parents=True, exist_ok=True)
        for h_id in EPISODE_CC0_HDRIS:
            cc0_assets.fetch_polyhaven_hdri(h_id, res="2k", cache_dir=cc0_root)
        for t_id in EPISODE_CC0_TEXTURES:
            cc0_assets.fetch_polyhaven_pbr(t_id, res="2k", cache_dir=cc0_root)
        for m_id in EPISODE_CC0_MODELS:
            cc0_assets.fetch_polyhaven_model(m_id, res="2k", cache_dir=cc0_root)
        studio_volume.commit()
        print(
            "[Modal Cloud] Pre-warmed & committed CC0 HDRIs, 2K PBRs, and models "
            f"({', '.join(EPISODE_CC0_MODELS)}) in {STUDIO_VOLUME_NAME}!",
            flush=True,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[Modal Cloud] CC0 pre-warm note (workers will fallback safely): {exc}", flush=True)


@app.function(
    image=studio_image,
    cpu=2.0,
    memory=4096,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=900,
)
def prewarm_cc0_assets() -> None:
    """Warm shared CC0 assets once before parallel QA workers fan out."""
    repo_root = "/opt/newton_repo"
    _sync_repo(repo_root)
    _warm_episode_cc0(repo_root)


@app.function(
    image=studio_image,
    gpu=["L4", "A10G", "T4"],
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    max_containers=10,
    timeout=5400,
    retries=2,
)
def render_frame_list(
    frame_list: list[int],
    samples: int = 16,
    scale: int = 100,
    run_id: str = "",
) -> list[tuple[int, bytes]]:
    """
    Render an exact list of 16-bit PNG frames on a dedicated Modal GPU.
    When `run_id` is supplied, writes `frame_{f:04d}.png` straight to
    `/mnt/studio_cache/renders/<run_id>/` and commits the persistent Volume
    (zero gRPC payload limit!). Otherwise returns `(frame_num, png_bytes)` for QA.
    """
    import os
    import shutil
    import subprocess
    import time

    t0 = time.time()
    studio_volume.reload()
    repo_root = "/opt/newton_repo"
    _sync_repo(repo_root)
    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"

    if run_id:
        out_dir = f"{STUDIO_MOUNT_PATH}/renders/{run_id}"
        os.makedirs(out_dir, exist_ok=True)
    else:
        out_dir = f"/tmp/frames_{frame_list[0]}_{frame_list[-1]}_{len(frame_list)}"
        shutil.rmtree(out_dir, ignore_errors=True)
        os.makedirs(out_dir, exist_ok=True)

    frames_csv = ",".join(str(f) for f in frame_list)
    cmd = [
        "/opt/blender/blender",
        "--background",
        "--python-exit-code",
        "1",
        "--python",
        "src/build_nuclear_scene.py",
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

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = f"{STUDIO_MOUNT_PATH}/cc0"
    res = subprocess.run(cmd, cwd=ep_dir, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-45:] + res.stderr.splitlines()[-45:])
        raise RuntimeError(f"Blender failed on frames {frame_list[0]}..{frame_list[-1]}:\n{tail}")

    for f in frame_list:
        fp = Path(out_dir) / f"frame_{f:04d}.png"
        if not fp.is_file():
            raise FileNotFoundError(f"Missing rendered frame: {fp}")

    studio_volume.commit()
    print(
        f"[Modal GPU Worker] Finished {len(frame_list)} 16-bit PNG frames "
        f"({frame_list[0]}..{frame_list[-1]}, scale={scale}%, {samples} spp) in {time.time() - t0:.1f}s!",
        flush=True,
    )

    if run_id:
        return [(f, b"") for f in frame_list]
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
    samples: int = 16,
    scale: int = 100,
    upscale_4k: bool = True,
    draft_preview: bool = False,
) -> tuple[bytes, str]:
    import json as _json
    import os
    import shutil
    import subprocess
    import sys
    import time
    import uuid

    t0 = time.time()
    workers = max(1, min(10, workers))
    run_id = f"bnp_{int(t0)}_{uuid.uuid4().hex[:6]}"

    if draft_preview:
        scale = 67
        samples = 8
        frame_step = 2
        out_fps = FPS // frame_step  # 30 fps (450 frames -> exact 15.000s)
    else:
        frame_step = 1
        out_fps = FPS  # 60 fps (900 frames -> exact 15.000s)
        scale = 200 if upscale_4k else 100  # Native 4K (2160x3840) vs Direct Full HD (1080x1920)

    all_target_frames = list(range(1, TOTAL_FRAMES + 1, frame_step))
    n_target = len(all_target_frames)
    per_worker = (n_target + workers - 1) // workers
    chunks: list[tuple[list[int], int, int, str]] = []
    for i in range(workers):
        sub = all_target_frames[i * per_worker : (i + 1) * per_worker]
        if sub:
            chunks.append((sub, samples, scale, run_id))

    if draft_preview:
        out_label = f"Draft 720p ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    elif upscale_4k:
        out_label = f"Direct Native 4K 16-bit (scale={scale}%, 2160x3840 @ {out_fps}fps, {samples} spp)"
    else:
        out_label = f"Direct Full HD 16-bit (scale={scale}%, 1080x1920 @ {out_fps}fps, {samples} spp)"

    print(
        f"[Modal Cloud Coordinator] Launching {len(chunks)} parallel GPUs for {n_target} frames -> {out_label}...",
        flush=True,
    )

    repo_root = "/opt/newton_repo"
    _sync_repo(repo_root)
    _warm_episode_cc0(repo_root)

    count_done = 0
    for chunk_out in render_frame_list.starmap(chunks):
        count_done += len(chunk_out)

    if count_done != n_target:
        raise RuntimeError(f"Expected {n_target} frames, received {count_done}")

    studio_volume.reload()
    vol_render_dir = Path(STUDIO_MOUNT_PATH) / "renders" / run_id
    seq_dir = Path("/tmp/seq_links")
    shutil.rmtree(seq_dir, ignore_errors=True)
    seq_dir.mkdir(parents=True, exist_ok=True)
    for seq_idx, frame_num in enumerate(all_target_frames, start=1):
        src_png = vol_render_dir / f"frame_{frame_num:04d}.png"
        if not src_png.is_file():
            raise FileNotFoundError(f"Missing Volume frame: {src_png}")
        os.symlink(src_png, seq_dir / f"seq_{seq_idx:04d}.png")

    print(
        f"[Modal Cloud Coordinator] All {n_target} frames rendered in {(time.time() - t0) / 60:.2f} min! "
        f"Encoding {out_label} MP4...",
        flush=True,
    )

    ep_dir = f"{repo_root}/{EPISODE_SUBDIR}"
    os.chdir(ep_dir)

    # Auto drift guard: rebuild audio & subtitles if missing or if timeline.json drifted from voice_manifest.json
    master_wav = Path("audio/output/master_audio.wav")
    need_audio_rebuild = (
        not master_wav.is_file()
        or master_wav.stat().st_size < 50_000
        or not Path("subtitles/subtitles.ass").is_file()
        or not Path("audio/output/voice_manifest.json").is_file()
    )
    if not need_audio_rebuild:
        try:
            vm = _json.loads(Path("audio/output/voice_manifest.json").read_text(encoding="utf-8"))
            vm_texts = [ln["text"] for ln in vm.get("lines", [])]
            vm_aver = vm.get("audioVersion") or vm.get("audio_version", "")

            tl_path = Path("config/timeline.json")
            if tl_path.is_file():
                tl = _json.loads(tl_path.read_text(encoding="utf-8"))
                tl_texts = [ln["text"] for ln in tl.get("narration_lines", [])]
                tl_aver = tl.get("audio", {}).get("audioVersion", "") or tl.get("audio_version", "")
                if tl_texts != vm_texts or (tl_aver and tl_aver != vm_aver):
                    need_audio_rebuild = True
                    print(
                        "[Modal Cloud Coordinator] Detected narration/version drift in timeline.json -> rebuilding audio & subtitles...",
                        flush=True,
                    )
            else:
                if f"{ep_dir}/src" not in sys.path:
                    sys.path.insert(0, f"{ep_dir}/src")
                import nuclear_contract as _C  # noqa: E402

                ssot_texts = [ln["text"] for ln in _C.NARRATION_LINES]
                if ssot_texts != vm_texts or (_C.AUDIO_VERSION and vm_aver and _C.AUDIO_VERSION != vm_aver):
                    need_audio_rebuild = True
        except Exception:  # noqa: BLE001
            need_audio_rebuild = True

    if need_audio_rebuild:
        print("[Modal Cloud Coordinator] Generating master_audio.wav & synced subtitles.ass on the fly...", flush=True)
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "numpy", "scipy", "soundfile", "edge-tts"],
            check=True,
        )
        subprocess.run([sys.executable, "audio/generate_audio.py", "--rebuild-all"], check=True)

    # Note: build_nuclear_scene.py outputs 16-bit PNGs with Blender AgX Fog Glow halation already applied!
    # Keep FFmpeg finishing clean: Lanczos + subtle unsharp + ASS subtitles (NO duplicate FFmpeg bloom).
    if draft_preview:
        final_mp4 = Path("/tmp/backyard_nuclear_plant_draft_720p.mp4")
        vf_graph = (
            "[0:v]scale=724:1286:flags=lanczos,"
            "unsharp=3:3:0.30:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "18"
        level_args: list[str] = []
    elif upscale_4k:
        final_mp4 = Path("/tmp/backyard_nuclear_plant_4k.mp4")
        vf_graph = (
            "[0:v]scale=2160:3840:flags=lanczos,"
            "unsharp=5:5:0.45:5:5:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "15"
        level_args = ["-level:v", "5.2"]
    else:
        final_mp4 = Path("/tmp/backyard_nuclear_plant_1080p.mp4")
        vf_graph = (
            "[0:v]scale=1080:1920:flags=lanczos,"
            "unsharp=3:3:0.35:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "15"
        level_args = []

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-framerate",
            str(out_fps),
            "-i",
            str(seq_dir / "seq_%04d.png"),
            "-i",
            "audio/output/master_audio.wav",
            "-filter_complex",
            vf_graph,
            "-map",
            "[vout]",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-profile:v",
            "high",
            *level_args,
            "-crf",
            crf_val,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-ar",
            "48000",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final_mp4),
            "-loglevel",
            "warning",
        ],
        check=True,
    )

    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames,duration",
            "-of",
            "compact",
            str(final_mp4),
        ]
    ).decode().strip()

    mp4_bytes = final_mp4.read_bytes()
    shutil.rmtree(vol_render_dir, ignore_errors=True)
    studio_volume.commit()
    return mp4_bytes, probe


@app.local_entrypoint()
def main(
    workers: int = 10,
    samples: int = 16,
    scale: int = 100,
    upscale_4k: bool = True,
    draft_preview: bool = False,
    qa_frames: str = "",
    qa_strip: bool = False,
    out: str = "",
) -> None:
    import sys
    import time

    t0 = time.time()
    repo_src = Path(__file__).resolve().parents[2] / "src"
    if str(repo_src) not in sys.path:
        sys.path.insert(0, str(repo_src))

    if qa_strip or qa_frames:
        import qa_strip as qstrip  # noqa: E402

        qa_out = Path(out or "qa_frames").resolve()
        qa_out.mkdir(parents=True, exist_ok=True)
        if qa_strip:
            # 30 half-second intervals (range(1, 901, 30)) + final frame 900
            flist = qstrip.get_qa_strip_frames(total_frames=TOTAL_FRAMES, step=30)
        else:
            flist = [int(x.strip()) for x in qa_frames.split(",") if x.strip()]

        if not flist:
            raise ValueError("No valid frame numbers provided for QA render.")

        # Pre-warm CC0 assets once into studio-cc0-volume before fanning out across parallel GPUs
        prewarm_cc0_assets.remote()

        qa_samples = max(16, samples)
        qa_scale = 67  # 724x1286 HD QA standard
        n_w = max(1, min(workers, len(flist)))
        per_w = (len(flist) + n_w - 1) // n_w
        chunks = [
            (flist[i * per_w : (i + 1) * per_w], qa_samples, qa_scale, "")
            for i in range(n_w)
            if flist[i * per_w : (i + 1) * per_w]
        ]

        saved = 0
        for batch in render_frame_list.starmap(chunks):
            for fnum, png_bytes in batch:
                (qa_out / f"frame_{fnum:04d}.png").write_bytes(png_bytes)
                saved += 1

        telemetry, sheets = qstrip.run_qa_strip_audit(qa_out, qa_out, fps=FPS, mode="general")
        print(
            f"\nDONE QA in {time.time() - t0:.1f}s! Saved {saved} HD PNGs + {len(sheets)} contact sheet(s) "
            f"+ qa_telemetry.json -> {qa_out}\n"
            f"Telemetry: passed={telemetry['passed']} warnings={telemetry['warning_count']}"
        )
        for w in telemetry["warnings"]:
            print(f"  [WARN] {w}")
        return

    mp4_bytes, probe = build_full_hd_short.remote(
        workers=workers,
        samples=samples,
        scale=scale,
        upscale_4k=upscale_4k,
        draft_preview=draft_preview,
    )
    if not out:
        if draft_preview:
            out = "backyard_nuclear_plant_draft_720p.mp4"
        elif upscale_4k:
            out = "backyard_nuclear_plant_4k.mp4"
        else:
            out = "backyard_nuclear_plant_1080p.mp4"
    out_path = Path(out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(mp4_bytes)
    print(f"\nDONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / (1024 * 1024):.1f} MB -> {out_path}")
    print(f"ffprobe: {probe}")
