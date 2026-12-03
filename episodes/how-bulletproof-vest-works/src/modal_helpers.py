"""modal_helpers.py — Cloud & Local QA Helpers for `how-bulletproof-vest-works` (`26.0s`, `1560f @ 60fps`)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any


def prewarm_v17_assets(
    repo_root: str,
    episode_subdir: str = "episodes/how-bulletproof-vest-works",
    studio_mount_path: str = "/mnt/studio_cache",
    studio_volume: Any = None,
) -> None:
    """Pre-warm ONLY this episode's real 3D assets into studio-cc0-volume for 0.0s NVMe cache hits."""
    if f"{repo_root}/src" not in sys.path:
        sys.path.insert(0, f"{repo_root}/src")
    ep_src = f"{repo_root}/{episode_subdir}/src"
    if ep_src not in sys.path:
        sys.path.insert(0, ep_src)

    import cc0_assets as cc0  # noqa: E402
    import vest_contract as C  # noqa: E402

    cc0_root = Path(studio_mount_path) / "cc0"
    cc0_root.mkdir(parents=True, exist_ok=True)

    for h_key in ("hdri_studio", "hdri_fallback"):
        h_id = C.ASSET_IDS[h_key]
        try:
            p = cc0.fetch_polyhaven_hdri(h_id, res="2k", cache_dir=cc0_root)
            print(f"[Prewarm HDRI] {h_key} ({h_id}) -> {p.name}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm HDRI] {h_key} ({h_id}): {exc}", flush=True)

    for bk_key in (
        "p320_backup_blendkit",
        "bullet_9mm_blendkit",
        "hero_officer_blendkit",
    ):
        aid = C.ASSET_IDS[bk_key]
        try:
            p = cc0.fetch_blendkit_asset(aid, asset_type="model", cache_dir=cc0_root)
            print(f"[Prewarm Blendkit] {bk_key} ({aid[:8]}) -> {p.name} ({p.stat().st_size / 1e6:.1f} MB)", flush=True)
            if bk_key == "hero_officer_blendkit":
                try:
                    import cc0_clean_cache  # noqa: E402

                    clean_p = cc0_clean_cache.resolve_clean_blend_path(p, aid, cache_root=cc0_root)
                    print(
                        f"[Prewarm CleanCache] {bk_key} -> {clean_p.name} ({clean_p.stat().st_size / 1e6:.1f} MB)",
                        flush=True,
                    )
                except Exception as exc:  # noqa: BLE001
                    print(f"[Prewarm CleanCache] {bk_key}: {exc}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[Prewarm Blendkit] {bk_key}: {exc}", flush=True)

    try:
        p_mh = cc0.ensure_makehuman_packs(
            pack_names=(
                "equipment03",
                "shirts02",
                "gloves01",
                "pants01",
                "suits03",
                "shoes03",
                "bodyparts05",
                "bodyparts06",
            ),
            cache_dir=cc0_root,
        )
        print(f"[Prewarm MakeHuman] packs cached at {p_mh}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[Prewarm MakeHuman] {exc}", flush=True)

    if studio_volume is not None:
        studio_volume.commit()
    print("[Modal Cloud Coordinator] Pre-warmed episode HDRIs, MakeHuman packs & Blendkit 3D assets!", flush=True)


def check_or_rebuild_audio(ep_dir: str) -> None:
    """Verify master_audio.wav, subtitles.ass, and voice_manifest.json match SSOT, rebuilding on drift."""
    master_wav = Path("audio/output/master_audio.wav")
    need_audio_rebuild = (
        not master_wav.is_file()
        or master_wav.stat().st_size < 100_000
        or not Path("subtitles/subtitles.ass").is_file()
        or not Path("audio/output/voice_manifest.json").is_file()
    )
    if not need_audio_rebuild:
        try:
            vm = json.loads(Path("audio/output/voice_manifest.json").read_text(encoding="utf-8"))
            vm_texts = [ln["text"] for ln in vm.get("lines", [])]
            vm_aver = vm.get("audioVersion") or vm.get("audio_version", "")
            if f"{ep_dir}/src" not in sys.path:
                sys.path.insert(0, f"{ep_dir}/src")
            import vest_contract as _C  # noqa: E402

            ssot_texts = [seg["text"] for seg in _C.VOICE_SEGMENTS]
            if ssot_texts != vm_texts or (_C.AUDIO_VERSION and _C.AUDIO_VERSION != vm_aver):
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


def encode_final_mp4(
    seq_dir: Path,
    safe_name: str,
    out_fps: int,
    upscale_4k: bool,
    draft_preview: bool,
    fast_480p: bool,
) -> tuple[Path, str]:
    """Encode rendered PNG sequence + master_audio.wav + ASS subtitles to final MP4 and return (path, ffprobe)."""
    if fast_480p:
        final_mp4 = Path(f"/tmp/{safe_name}_qa_480p.mp4")
        vf_graph = (
            "[0:v]scale=480:854:flags=lanczos,"
            "unsharp=3:3:0.30:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "18"
        level_args: list[str] = []
    elif draft_preview:
        final_mp4 = Path(f"/tmp/{safe_name}_draft_720p.mp4")
        vf_graph = (
            "[0:v]scale=720:1280:flags=lanczos,"
            "unsharp=3:3:0.30:3:3:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "18"
        level_args = []
    elif upscale_4k:
        final_mp4 = Path(f"/tmp/{safe_name}_4k.mp4")
        vf_graph = (
            "[0:v]scale=2160:3840:flags=lanczos,"
            "unsharp=5:5:0.45:5:5:0.0,format=yuv420p,"
            "ass=subtitles/subtitles.ass:fontsdir=subtitles/fonts[vout]"
        )
        crf_val = "15"
        level_args = ["-level:v", "5.2"]
    else:
        final_mp4 = Path(f"/tmp/{safe_name}_1080p.mp4")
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
            "fast",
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
    return final_mp4, probe


def run_local_qa_pipeline(
    qa_frames: str,
    qa_strip: bool,
    out_target: str,
    workers: int,
    samples: int,
    total_frames: int,
    fps: int,
    prewarm_fn: Any,
    render_starmap_fn: Any,
    t0: float,
) -> None:
    """Coordinate `--qa-strip` or `--qa-frames` renders across Modal GPUs and run contact-sheet telemetry."""
    repo_src = Path(__file__).resolve().parents[3] / "src"
    if str(repo_src) not in sys.path:
        sys.path.insert(0, str(repo_src))
    import qa_strip as qstrip  # noqa: E402

    qa_out = Path(out_target or "qa_frames").resolve()
    qa_out.mkdir(parents=True, exist_ok=True)
    if qa_strip:
        prewarm_fn()
        flist = qstrip.get_qa_strip_frames(total_frames=total_frames, step=30)
        qa_scale, qa_samples, qa_label = 67, max(12, samples), "720p HD Strip"
    else:
        flist = [int(x.strip()) for x in qa_frames.split(",") if x.strip()]
        if samples <= 8:
            qa_scale, qa_samples, qa_label = 50, max(4, samples), "Turbo QA 540x960"
        elif samples <= 12:
            qa_scale, qa_samples, qa_label = 67, samples, "Fast HD QA 724x1286"
        else:
            qa_scale, qa_samples, qa_label = 100, max(16, samples), "Full HD 1080x1920"

    # For <=6 Turbo QA frames, 1 warm L40S/A100 GPU builds scene ONCE and renders all frames in ~5s!
    n_w = 1 if (not qa_strip and samples <= 8 and len(flist) <= 6) else max(1, min(workers, len(flist)))
    per_w = (len(flist) + n_w - 1) // n_w
    chunks = [
        (flist[i * per_w : (i + 1) * per_w], qa_samples, qa_scale, "", True)
        for i in range(n_w)
        if flist[i * per_w : (i + 1) * per_w]
    ]
    saved = 0
    for batch in render_starmap_fn(chunks):
        for fnum, png_bytes in batch:
            (qa_out / f"frame_{fnum:04d}.png").write_bytes(png_bytes)
            saved += 1

    telemetry, sheets = qstrip.run_qa_strip_audit(qa_out, qa_out, fps=fps, mode="general")
    print(
        f"\nDONE {qa_label} QA in {time.time() - t0:.1f}s! Saved {saved} PNGs ({qa_scale}%, {qa_samples} spp) "
        f"+ {len(sheets)} contact sheet(s) -> {qa_out}\n"
        f"Telemetry: passed={telemetry['passed']} warnings={telemetry['warning_count']}"
    )
    for w in telemetry["warnings"]:
        print(f"  [WARN] {w}")


def render_blender_frames(
    ep_dir: str,
    frame_list: list[int],
    samples: int,
    scale: int,
    use_8bit: bool,
    out_dir: Path,
    studio_mount_path: str,
    label: str,
) -> None:
    """Render a frame list via Blender 5.3 Cycles OPTIX+OIDN to local NVMe `out_dir`."""
    import os
    import shutil

    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "/opt/blender/blender", "--background", "--enable-autoexec", "--python-exit-code", "1",
        "--python", "src/build_vest_scene.py", "--",
        "--preview-frames", ",".join(str(f) for f in frame_list),
        "--samples", str(samples), "--scale", str(scale), "--frames-dir", str(out_dir),
    ]
    if use_8bit:
        cmd.append("--use-8bit")

    env = os.environ.copy()
    env["STUDIO_CC0_CACHE"] = f"{studio_mount_path}/cc0"
    env["CYCLES_BACKEND"] = "OPTIX"
    env["OIDN_GPU"] = "1"
    env["BLENDER_FAST_TMP_PNG"] = "1"
    res = subprocess.run(cmd, cwd=ep_dir, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        tail = "\n".join(res.stdout.splitlines()[-50:] + res.stderr.splitlines()[-50:])
        raise RuntimeError(f"Blender failed on {label} ({frame_list[0]}..{frame_list[-1]}):\n{tail}")
    for f in frame_list:
        fp = out_dir / f"frame_{f:04d}.png"
        if not fp.is_file():
            raise FileNotFoundError(f"Missing rendered frame: {fp}")

