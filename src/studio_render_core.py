"""studio_render_core.py — Reusable Native-4K Weighted-Chunk Segment Encoder & Lossless Concat Engine.

Partitions frames into cost-balanced contiguous chunks so each Modal GPU worker encodes
its own frame-accurate, subtitle-burned H.264 segment locally on NVMe SSD, followed by
instant `-c:v copy` concat and 320 kbps AAC audio muxing.
"""
from __future__ import annotations

from bisect import bisect_left
from pathlib import Path
import shutil
import subprocess
from typing import Any


def _frame_weight(frame_num: int, beat_weights: list[tuple[int, int, float]] | None) -> float:
    """Return positive render-cost weight for `frame_num` from `(f0, f1, weight)` intervals."""
    if not beat_weights:
        return 1.0
    weight = 1.0
    for f0, f1, w in beat_weights:
        if f0 <= frame_num <= f1:
            weight = max(1e-6, float(w))
    return weight


def _partition_weighted_contiguous(
    frames: list[int],
    n_workers: int,
    beat_weights: list[tuple[int, int, float]] | None,
) -> list[tuple[int, list[int]]]:
    """Split `frames` into `n_workers` non-empty contiguous `(start_seq_idx, slice)` chunks."""
    n_total = len(frames)
    if n_total == 0:
        return []
    k_parts = max(1, min(n_workers, n_total))
    if k_parts == 1:
        return [(0, list(frames))]

    prefix: list[float] = [0.0] * (n_total + 1)
    for i, fnum in enumerate(frames):
        prefix[i + 1] = prefix[i] + _frame_weight(fnum, beat_weights)
    total_w = prefix[n_total]

    slices: list[tuple[int, list[int]]] = []
    prev_cut = 0
    for k in range(1, k_parts):
        lo = prev_cut + 1
        hi = n_total - (k_parts - k)
        target_w = total_w * (k / float(k_parts))
        pos = min(hi, bisect_left(prefix, target_w, lo, hi + 1))
        if pos > lo and abs(prefix[pos - 1] - target_w) < abs(prefix[pos] - target_w):
            pos -= 1
        slices.append((prev_cut, frames[prev_cut:pos]))
        prev_cut = pos
    slices.append((prev_cut, frames[prev_cut:n_total]))
    return slices


def plan_weighted_contiguous_chunks(
    total_frames: int,
    fps: int,
    workers: int,
    samples: int,
    scale: int,
    upscale_4k: bool,
    draft_preview: bool,
    fast_480p: bool,
    beat_weights: list[tuple[int, int, float]] | None = None,
) -> tuple[list[int], list[dict[str, Any]], int, str]:
    """Plan cost-balanced contiguous worker chunks with exact 0-based `start_time_s` offsets."""
    if total_frames < 1:
        raise ValueError(f"total_frames must be >= 1, got {total_frames}")

    if fast_480p:
        scale, samples, out_fps, use_8bit = 45, 8, 30, True
        all_target_frames = list(range(1, total_frames + 1, 2))
    elif draft_preview:
        scale, samples, out_fps, use_8bit = 67, 10, 24, True
        n_24 = max(1, int(round((total_frames / fps) * 24)))
        all_target_frames = [
            min(total_frames, max(1, int(round(1 + i * (fps / 24.0))))) for i in range(n_24)
        ]
    else:
        out_fps = fps
        use_8bit = bool(scale >= 200)
        all_target_frames = list(range(1, total_frames + 1))

    n_target = len(all_target_frames)
    n_workers = max(1, min(workers, n_target))
    partitioned = _partition_weighted_contiguous(all_target_frames, n_workers, beat_weights)

    chunks: list[dict[str, Any]] = [
        {
            "chunk_idx": idx,
            "frame_list": flist,
            "start_time_s": start_seq_idx / float(out_fps),
            "samples": samples,
            "scale": scale,
            "out_fps": out_fps,
            "upscale_4k": upscale_4k,
            "draft_preview": draft_preview,
            "fast_480p": fast_480p,
            "use_8bit": use_8bit,
        }
        for idx, (start_seq_idx, flist) in enumerate(partitioned)
    ]

    if fast_480p:
        out_label = f"Fast QA 480p ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    elif draft_preview:
        out_label = f"720p 24fps ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    elif upscale_4k and scale < 200:
        out_label = f"1080p->4K Upscale ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    elif upscale_4k:
        out_label = f"Direct Native 4K Turbo ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    else:
        out_label = f"Full HD 1080p ({scale}%, {out_fps}fps, {n_target} frames, {samples} spp)"
    return all_target_frames, chunks, out_fps, out_label


def _parse_ass_time(ts: str) -> float:
    """Parse ASS timestamp `H:MM:SS.cc` into seconds."""
    h_str, m_str, s_str = ts.strip().split(":")
    return int(h_str) * 3600.0 + int(m_str) * 60.0 + float(s_str)


def _fmt_ass_time(seconds: float) -> str:
    """Format non-negative seconds into ASS timestamp `H:MM:SS.cc` without rollover bugs."""
    cs_total = max(0, int(round(seconds * 100.0)))
    total_s, cs = divmod(cs_total, 100)
    total_m, s = divmod(total_s, 60)
    h, m = divmod(total_m, 60)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _esc_ffmpeg_filter_path(path: Path) -> str:
    """Escape filtergraph delimiter characters in paths passed to ffmpeg `ass=`."""
    s = str(path.resolve())
    for ch in ("\\", ":", "'", "[", "]", ",", ";"):
        s = s.replace(ch, f"\\{ch}")
    return s


def shift_ass_subtitles(
    src_ass: Path,
    dst_ass: Path,
    start_time_s: float,
    duration_s: float,
) -> Path:
    """Shift ASS `Dialogue:` timestamps by `-start_time_s` and clamp to `[0.0, duration_s]`."""
    src_ass, dst_ass = Path(src_ass), Path(dst_ass)
    lines = src_ass.read_text(encoding="utf-8").splitlines(keepends=True)

    in_events = False
    start_idx, end_idx, num_fields = 1, 2, 10
    out_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_events = stripped.lower() == "[events]"
            out_lines.append(line)
            continue

        if in_events and stripped.lower().startswith("format:"):
            cols = [c.strip().lower() for c in stripped[7:].split(",")]
            if "start" in cols and "end" in cols:
                start_idx, end_idx, num_fields = cols.index("start"), cols.index("end"), len(cols)
            out_lines.append(line)
            continue

        if in_events and line.startswith("Dialogue:"):
            eol = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
            body = line[len("Dialogue:") : len(line) - len(eol) if eol else len(line)]
            parts = body.split(",", num_fields - 1)
            if len(parts) > max(start_idx, end_idx):
                s_raw = _parse_ass_time(parts[start_idx]) - start_time_s
                e_raw = _parse_ass_time(parts[end_idx]) - start_time_s
                if e_raw <= 0.0 or s_raw >= duration_s + 0.05:
                    continue
                s_clamped = max(0.0, min(duration_s, s_raw))
                e_clamped = max(0.0, min(duration_s, e_raw))
                if int(round(e_clamped * 100.0)) <= int(round(s_clamped * 100.0)):
                    continue
                parts[start_idx] = _fmt_ass_time(s_clamped)
                parts[end_idx] = _fmt_ass_time(e_clamped)
                out_lines.append("Dialogue:" + ",".join(parts) + eol)
                continue

        out_lines.append(line)

    dst_ass.parent.mkdir(parents=True, exist_ok=True)
    dst_ass.write_text("".join(out_lines), encoding="utf-8")
    return dst_ass


def encode_worker_video_segment(
    seq_dir: Path,
    start_time_s: float,
    out_fps: int,
    upscale_4k: bool,
    draft_preview: bool,
    fast_480p: bool,
    subtitles_ass: Path,
    fonts_dir: Path,
    out_mp4: Path,
    is_native_4k: bool = False,
) -> Path:
    """Encode a worker's `seq_%04d.png` frames + shifted ASS subtitles into a concat-ready MP4."""
    seq_dir, out_mp4 = Path(seq_dir), Path(out_mp4)
    n_frames = len(list(seq_dir.glob("seq_*.png")))
    if n_frames <= 0:
        raise FileNotFoundError(f"No seq_*.png frames found in {seq_dir}")

    seg_dur_s = n_frames / float(out_fps)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    shifted_ass = shift_ass_subtitles(
        Path(subtitles_ass), out_mp4.with_suffix(".ass"), start_time_s, seg_dur_s
    )
    ass_f = (
        f"ass={_esc_ffmpeg_filter_path(shifted_ass)}"
        f":fontsdir={_esc_ffmpeg_filter_path(Path(fonts_dir))}"
    )

    if fast_480p:
        vf_graph = f"scale=480:854:flags=lanczos,unsharp=3:3:0.30:3:3:0.0,format=yuv420p,{ass_f}"
        crf, level_args = "18", []
    elif draft_preview:
        vf_graph = f"scale=720:1280:flags=lanczos,unsharp=3:3:0.30:3:3:0.0,format=yuv420p,{ass_f}"
        crf, level_args = "18", []
    elif upscale_4k and is_native_4k:
        vf_graph = f"unsharp=5:5:0.30:5:5:0.0,format=yuv420p,{ass_f}"
        crf, level_args = "15", ["-level:v", "5.2"]
    elif upscale_4k:
        vf_graph = f"scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,format=yuv420p,{ass_f}"
        crf, level_args = "15", ["-level:v", "5.2"]
    else:
        vf_graph = f"scale=1080:1920:flags=lanczos,unsharp=3:3:0.35:3:3:0.0,format=yuv420p,{ass_f}"
        crf, level_args = "15", []

    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(out_fps),
        "-i", str(seq_dir / "seq_%04d.png"),
        "-vf", vf_graph,
        "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", *level_args,
        "-crf", crf,
        "-g", str(out_fps), "-keyint_min", str(out_fps), "-sc_threshold", "0",
        "-pix_fmt", "yuv420p", "-video_track_timescale", "60000",
        "-an", str(out_mp4),
        "-loglevel", "warning",
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def concat_segments_and_mux_audio(
    segment_items: list[tuple[int, bytes]],
    master_audio_wav: Path,
    final_mp4: Path,
) -> tuple[Path, str]:
    """Losslessly `-c:v copy` concat ordered H.264 worker segments and mux 320k AAC master audio."""
    if not segment_items:
        raise ValueError("segment_items must contain at least one (chunk_idx, mp4_bytes) entry")

    final_mp4, master_audio_wav = Path(final_mp4), Path(master_audio_wav)
    final_mp4.parent.mkdir(parents=True, exist_ok=True)

    concat_dir = Path("/tmp/concat_segs")
    shutil.rmtree(concat_dir, ignore_errors=True)
    concat_dir.mkdir(parents=True, exist_ok=True)

    try:
        list_lines: list[str] = []
        for chunk_idx, mp4_bytes in sorted(segment_items, key=lambda item: item[0]):
            seg_path = concat_dir / f"seg_{chunk_idx:02d}.mp4"
            seg_path.write_bytes(mp4_bytes)
            escaped = str(seg_path).replace("'", "'\\''")
            list_lines.append(f"file '{escaped}'\n")

        concat_list = concat_dir / "concat_list.txt"
        concat_list.write_text("".join(list_lines), encoding="utf-8")

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_list),
                "-i", str(master_audio_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart",
                str(final_mp4),
                "-loglevel", "warning",
            ],
            check=True,
        )
    finally:
        shutil.rmtree(concat_dir, ignore_errors=True)

    probe = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,r_frame_rate,nb_frames,duration",
            "-of", "compact", str(final_mp4),
        ]
    ).decode("utf-8").strip()
    return final_mp4, probe
