"""
1-Command Parallel 10-GPU Cloud V17 Renderer for Modal.com (Warm Studio Image Cache + Persistent Volume)
Episode: `bulletproof-jacket-v17` — "How 1 Inch of Armor Stops an AK-47 Bullet" (`38.0 s`, `2280` frames @ `60 fps`)

Supports:
  - Budget `--draft-preview` (`724x1286 @ 30fps`, `10 spp`, `1140` frames -> exact `38.000s` MP4 with audio & subs!)
  - HD Visual QA `--qa-frames "1,28,135,..."` (`724x1286`, `16 spp` + contact sheet + pixel telemetry)
  - Full `0.5s` Storyboard `--qa-strip` (`76` frames across 10 GPUs -> HD contact sheets + telemetry)
  - Direct Native 4K 16-Bit PNG -> 60fps MP4 (`scale=200`, `2160x3840`, `2280` frames, `10` GPUs, `16 spp`)
"""
from __future__ import annotations

from pathlib import Path
import modal

APP_NAME = "bulletproof-jacket-v17-render"
REPO_URL = "https://github.com/ssghtc002-sudo/isaac-newton-gravity-prism-3d.git"
ASSET_URL = (
    "https://raw.githubusercontent.com/ssghtc002-sudo/"
    "isaac-newton-gravity-prism-3d/assets-v8/mpfb_newton_v8_4k_assets.zip"
)
EPISODE_SUBDIR = "episodes/bulletproof-jacket-v17"
SAFE_NAME = "bulletproof_jacket_v17"
STUDIO_VOLUME_NAME = "studio-cc0-volume"
STUDIO_MOUNT_PATH = "/mnt/studio_cache"
TOTAL_FRAMES = 2340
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
    scale: int = 200,
    run_id: str = "",
    use_8bit: bool = False,
) -> list[tuple[int, bytes]]:
    import os
    import shutil
    import subprocess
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
        "--enable-autoexec",
        "--python-exit-code",
        "1",
        "--python",
        "src/build_bpj_scene.py",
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
    res = subprocess.run(cmd, cwd=ep_dir, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-50:] + res.stderr.splitlines()[-50:])
        raise RuntimeError(f"Blender failed on frames {frame_list[0]}..{frame_list[-1]}:\n{tail}")

    for f in frame_list:
        fp = Path(out_dir) / f"frame_{f:04d}.png"
        if not fp.is_file():
            raise FileNotFoundError(f"Missing rendered frame: {fp}")

    studio_volume.commit()
    print(
        f"[Modal GPU Worker] Finished {len(frame_list)} PNG frames ({frame_list[0]}..{frame_list[-1]}, scale={scale}%) "
        f"in {time.time() - t0:.1f}s!",
        flush=True,
    )

    if run_id:
        return [(f, b"") for f in frame_list]
    return [(f, (Path(out_dir) / f"frame_{f:04d}.png").read_bytes()) for f in frame_list]


def _prewarm_v17_assets(repo_root: str) -> None:
    """Pre-warm all V17.2 real 3D assets once into studio-cc0-volume so all 10 GPU workers hit 0.0s NVMe cache!"""
    import sys

    if f"{repo_root}/src" not in sys.path:
        sys.path.insert(0, f"{repo_root}/src")
    ep_src = f"{repo_root}/{EPISODE_SUBDIR}/src"
    if ep_src not in sys.path:
        sys.path.insert(0, ep_src)

    import cc0_assets as cc0  # noqa: E402
    import bpj_contract as C  # noqa: E402

    cc0_root = Path(STUDIO_MOUNT_PATH) / "cc0"
    cc0_root.mkdir(parents=True, exist_ok=True)

    for h_id in (C.ASSET_IDS["hdri_stage1"], C.ASSET_IDS["hdri_stage1_fallback"], C.ASSET_IDS["hdri_stage2"]):
        try:
            cc0.fetch_polyhaven_hdri(h_id, res="2k", cache_dir=cc0_root)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm HDRI] {h_id}: {exc}", flush=True)

    try:
        cc0.fetch_polyhaven_pbr(C.ASSET_IDS["ground_pbr"], res="2k", cache_dir=cc0_root)
    except Exception as exc:  # noqa: BLE001
        print(f"[Prewarm PBR] {exc}", flush=True)

    for m_id in ("old_military_crate", "wooden_military_crate", "ammo_box", "metal_jerrycan_green"):
        try:
            cc0.fetch_polyhaven_model(m_id, res="2k", cache_dir=cc0_root)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm PH Model] {m_id}: {exc}", flush=True)

    for bk_key in (
        "hero_defender_blendkit",
        "shooter_soldier_blendkit",
        "ak47_blendkit",
        "pistol_9mm_blendkit",
        "chef_knife_blendkit",
        "heart_blendkit",
    ):
        aid = C.ASSET_IDS[bk_key]
        try:
            p = cc0.fetch_blendkit_asset(aid, asset_type="model", cache_dir=cc0_root)
            print(f"[Prewarm Blendkit] {bk_key} ({aid[:8]}) -> {p.name} ({p.stat().st_size / 1e6:.1f} MB)", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm Blendkit] {bk_key}: {exc}", flush=True)

    try:
        p_h = cc0.fetch_hra_organ("heart", cache_dir=cc0_root)
        print(f"[Prewarm HRA] heart -> {p_h.name}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[Prewarm HRA] heart: {exc}", flush=True)

    try:
        p_z = cc0.fetch_zanatomy_blend(cache_dir=cc0_root)
        print(f"[Prewarm Z-Anatomy] -> {p_z.name} ({p_z.stat().st_size / 1e6:.1f} MB)", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[Prewarm Z-Anatomy] {exc}", flush=True)

    studio_volume.commit()
    print("[Modal Cloud Coordinator] Pre-warmed all V17.2 Blendkit/HRA/Z-Anatomy/PolyHaven assets!", flush=True)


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
    scale: int = 200,
    upscale_4k: bool = True,
    draft_preview: bool = False,
    fast_480p: bool = False,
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
    run_id = f"bpjv17_{int(t0)}_{uuid.uuid4().hex[:6]}"

    if fast_480p:
        scale = 45
        samples = 8
        out_fps = 30
        all_target_frames = list(range(1, TOTAL_FRAMES + 1, 2))  # 1170 frames -> exact 39.000s @ 30fps!
        use_8bit = True
    elif draft_preview:
        scale = 67
        samples = 10
        out_fps = 30
        all_target_frames = list(range(1, TOTAL_FRAMES + 1, 2))  # 1170 frames -> exact 39.000s @ 30fps!
        use_8bit = True
    else:
        out_fps = FPS
        if upscale_4k:
            scale = 200  # Direct Native 4K 16-bit Cycles (2160x3840 @ 60fps)
        all_target_frames = list(range(1, TOTAL_FRAMES + 1))
        use_8bit = False

    n_target = len(all_target_frames)
    per_worker = (n_target + workers - 1) // workers
    chunks: list[tuple[list[int], int, int, str, bool]] = []
    for i in range(workers):
        sub = all_target_frames[i * per_worker : (i + 1) * per_worker]
        if sub:
            chunks.append((sub, samples, scale, run_id, use_8bit))

    out_label = (
        f"Fast QA 480p ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
        if fast_480p
        else (
            f"Draft 720p ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
            if draft_preview
            else (f"Direct Native 4K 16-bit ({scale}%, {out_fps}fps)" if upscale_4k else f"Full HD 16-bit ({scale}%, {out_fps}fps)")
        )
    )
    print(f"[Modal Cloud Coordinator] Launching {len(chunks)} GPUs for {n_target} frames -> {out_label}...", flush=True)

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    _prewarm_v17_assets(repo_root)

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

    _master_wav = Path("audio/output/master_audio.wav")
    need_audio_rebuild = (
        not _master_wav.is_file()
        or _master_wav.stat().st_size < 100_000
        or not Path("subtitles/subtitles.ass").is_file()
        or not Path("audio/output/voice_manifest.json").is_file()
    )
    if not need_audio_rebuild:
        try:
            _vm = _json.loads(Path("audio/output/voice_manifest.json").read_text(encoding="utf-8"))
            _vm_texts = [ln["text"] for ln in _vm.get("lines", [])]
            _vm_aver = _vm.get("audioVersion") or _vm.get("audio_version", "")
            if f"{ep_dir}/src" not in sys.path:
                sys.path.insert(0, f"{ep_dir}/src")
            import bpj_contract as _C  # noqa: E402

            _ssot_texts = [seg["text"] for seg in _C.VOICE_SEGMENTS]
            if _ssot_texts != _vm_texts or (_C.AUDIO_VERSION and _C.AUDIO_VERSION != _vm_aver):
                need_audio_rebuild = True
        except Exception:  # noqa: BLE001
            need_audio_rebuild = True

    if need_audio_rebuild:
        print("[Modal Cloud Coordinator] Rebuilding master_audio.wav & synced subtitles.ass...", flush=True)
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "numpy", "scipy", "soundfile", "edge-tts"],
            check=True,
        )
        subprocess.run([sys.executable, "audio/generate_audio.py", "--rebuild-all"], check=True)

    if fast_480p:
        final_mp4 = Path(f"/tmp/{SAFE_NAME}_qa_480p.mp4")
        vf_graph = (
            "[0:v]scale=480:854:flags=lanczos,"
            "unsharp=3:3:0.30:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "18"
        level_args: list[str] = []
    elif draft_preview:
        final_mp4 = Path(f"/tmp/{SAFE_NAME}_draft_720p.mp4")
        vf_graph = (
            "[0:v]scale=724:1286:flags=lanczos,"
            "unsharp=3:3:0.30:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "18"
        level_args = []
    elif upscale_4k:
        final_mp4 = Path(f"/tmp/{SAFE_NAME}_4k.mp4")
        vf_graph = (
            "[0:v]scale=2160:3840:flags=lanczos,"
            "unsharp=5:5:0.45:5:5:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "15"
        level_args = ["-level:v", "5.2"]
    else:
        final_mp4 = Path(f"/tmp/{SAFE_NAME}_1080p.mp4")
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


@app.function(
    image=studio_image,
    cpu=4.0,
    memory=8192,
    volumes={STUDIO_MOUNT_PATH: studio_volume},
    timeout=1800,
)
def prewarm_cache_only() -> None:
    import subprocess

    repo_root = "/opt/newton_repo"
    subprocess.run(
        "git fetch --depth 1 -q origin main && git reset --hard -q origin/main",
        cwd=repo_root,
        shell=True,
        check=True,
    )
    _prewarm_v17_assets(repo_root)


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

    if qa_strip or qa_frames:
        import qa_strip as qstrip  # noqa: E402

        prewarm_cache_only.remote()
        qa_out = Path(out_target or "qa_frames").resolve()
        qa_out.mkdir(parents=True, exist_ok=True)
        if qa_strip:
            flist = qstrip.get_qa_strip_frames(total_frames=TOTAL_FRAMES, step=30)
        else:
            flist = [int(x.strip()) for x in qa_frames.split(",") if x.strip()]

        n_w = max(1, min(workers, len(flist)))
        per_w = (len(flist) + n_w - 1) // n_w
        chunks = [
            (flist[i * per_w : (i + 1) * per_w], max(16, samples), 67, "", True)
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
            f"\nDONE QA in {time.time() - t0:.1f}s! Saved {saved} HD PNGs + {len(sheets)} contact sheet(s) -> {qa_out}\n"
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
        fast_480p=fast_480p,
    )
    if not out_target:
        if fast_480p:
            out_target = f"{SAFE_NAME}_qa_480p.mp4"
        elif draft_preview:
            out_target = f"{SAFE_NAME}_draft_720p.mp4"
        elif upscale_4k:
            out_target = f"{SAFE_NAME}_4k.mp4"
        else:
            out_target = f"{SAFE_NAME}_1080p.mp4"
    out_path = Path(out_target).resolve()
    out_path.write_bytes(mp4_bytes)
    print(f"\nDONE in {(time.time() - t0) / 60:.2f} min! Saved {len(mp4_bytes) / (1024 * 1024):.1f} MB -> {out_path}")
    print(f"ffprobe: {probe}")
