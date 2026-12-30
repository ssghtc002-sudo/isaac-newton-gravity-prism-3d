#!/usr/bin/env python3
"""Full-video 100%-frame 5-second chunk QA harness (`qa_full_video_5s.py`)."""
from __future__ import annotations

import argparse, json, math, re, shutil, subprocess, urllib.request
from pathlib import Path
from typing import Any
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def _parse_frac(s: str) -> float:
    a, _, b = s.partition("/")
    return (float(a) / float(b) if float(b) else 0.0) if b else (float(a) if a else 0.0)

def _f60(idx: int, n: int, total_60: int) -> int:
    return min(total_60, max(1, int(round(1 + idx * ((total_60 - 1.0) / max(1, n - 1))))))

def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try: return ImageFont.truetype(FONT_BOLD, size)
    except OSError: return ImageFont.load_default()


def fetch_source(src_arg: str, out_dir: Path) -> tuple[Path, bool]:
    if src_arg.startswith(("http://", "https://")):
        dst = out_dir / "_src_input.mp4"
        req = urllib.request.Request(src_arg, headers={"User-Agent": "StudioQA5s/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f)
        return dst, True
    p = Path(src_arg).expanduser().resolve()
    if not p.exists(): raise FileNotFoundError(f"Source MP4 not found: {p}")
    return p, False


def probe_video(src: Path) -> dict[str, Any]:
    info = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(src)], text=True))
    streams = info.get("streams", [])
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    as_ = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not vs: raise RuntimeError(f"No video stream found in {src}")
    fps = _parse_frac(vs.get("avg_frame_rate") or vs.get("r_frame_rate") or "30/1")
    dur = float(vs.get("duration") or info.get("format", {}).get("duration") or 0.0)
    nb = int(vs["nb_frames"]) if str(vs.get("nb_frames", "")).isdigit() else int(round(dur * fps))
    return {
        "width": int(vs["width"]), "height": int(vs["height"]), "fps": round(fps, 4),
        "duration_s": round(dur, 4), "nb_frames_probed": nb, "codec": vs.get("codec_name", ""),
        "size_mb": round(src.stat().st_size / (1024 * 1024), 2),
        "audio_stream": {
            "codec": as_.get("codec_name", ""), "sample_rate": int(as_.get("sample_rate", 0)),
            "channels": int(as_.get("channels", 0)), "bit_rate_kbps": round(int(as_.get("bit_rate", 0)) / 1000.0, 1),
        } if as_ else None,
    }


def extract_all_frames(src: Path, frames_dir: Path) -> list[Path]:
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-fps_mode", "passthrough",
                    "-compression_level", "1", str(frames_dir / "f_%04d.png")], check=True)
    frames = sorted(frames_dir.glob("f_*.png"))
    if not frames: raise RuntimeError(f"No frames extracted from {src}")
    return frames


def analyze_frames(frame_paths: list[Path], fps: float, total_60: int) -> dict[str, Any]:
    n, min_freeze_f = len(frame_paths), max(2, int(round(2.0 * fps)))
    black, white, jumps, glitches, freezes, lumas, mads = [], [], [], [], [], [], []
    prev_g: np.ndarray | None = None
    prev2_g: np.ndarray | None = None
    prev_m = prev_mad = prev_dl = 0.0
    freeze_start: int | None = None

    for i, fp in enumerate(frame_paths):
        t_s, f60 = round(i / fps, 3), _f60(i, n, total_60)
        with Image.open(fp) as im: g = np.asarray(im.convert("L"), dtype=np.uint8)
        ml, sl, pw = float(g.mean()), float(g.std()), float((g > 250).mean())
        lumas.append(ml)
        if ml < 6.0 or sl < 2.0:
            black.append({"frame": i + 1, "t_s": t_s, "f60": f60, "mean_luma": round(ml, 2), "std": round(sl, 2)})
        if pw > 0.45:
            white.append({"frame": i + 1, "t_s": t_s, "f60": f60, "pct_gt_250": round(pw, 4)})
        if prev_g is not None:
            dl, mad = abs(ml - prev_m), float(np.abs(g.astype(np.int16) - prev_g.astype(np.int16)).mean())
            mads.append(mad)
            if mad >= 24.0 or dl >= 20.0:
                jumps.append({"frame": i + 1, "t_s": t_s, "f60": f60, "dluma": round(dl, 2), "mad": round(mad, 2)})
            if prev2_g is not None:
                mskip = float(np.abs(g.astype(np.int16) - prev2_g.astype(np.int16)).mean())
                if prev_mad >= 20.0 and mad >= 20.0 and mskip < 0.55 * min(prev_mad, mad) and mskip < 16.0:
                    glitches.append({"frame": i, "t_s": round((i - 1) / fps, 3), "f60": _f60(i - 1, n, total_60),
                                     "mad_in": round(prev_mad, 2), "mad_out": round(mad, 2), "mad_skip": round(mskip, 2),
                                     "dluma_in": round(prev_dl, 2), "dluma_out": round(dl, 2)})
            if mad < 0.15: freeze_start = i if freeze_start is None else freeze_start
            else:
                if freeze_start is not None and (i - freeze_start) >= min_freeze_f:
                    freezes.append({"start_f": freeze_start, "end_f": i, "dur_s": round((i - freeze_start) / fps, 2)})
                freeze_start = None
            prev_mad, prev_dl = mad, dl
        prev2_g, prev_g, prev_m = prev_g, g, ml

    if freeze_start is not None and (n - freeze_start) >= min_freeze_f:
        freezes.append({"start_f": freeze_start, "end_f": n, "dur_s": round((n - freeze_start) / fps, 2)})
    return {
        "total_analyzed": n, "black_count": len(black), "black_frames": black, "whiteout_count": len(white),
        "whiteout_frames": white, "glitch_pop_count": len(glitches), "glitch_pop_candidates": glitches,
        "jump_count": len(jumps), "top_mad_jumps": sorted(jumps, key=lambda x: x["mad"], reverse=True)[:12],
        "static_freeze_runs": freezes, "luma_min": round(min(lumas), 2), "luma_max": round(max(lumas), 2),
        "luma_mean": round(float(np.mean(lumas)), 2), "mad_median": round(float(np.median(mads)), 2) if mads else 0.0,
        "mad_max": round(max(mads), 2) if mads else 0.0,
    }


def _find_runs(mask: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    out, s = [], None
    for i, flag in enumerate(mask):
        if flag and s is None: s = i
        elif not flag and s is not None:
            if i - s >= min_len: out.append((s, i))
            s = None
    if s is not None and len(mask) - s >= min_len: out.append((s, len(mask)))
    return out


def audit_audio(src: Path, t_hs: float | None) -> dict[str, Any]:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af",
                           "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, check=True)
    m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', proc.stderr, re.S)
    if not m: raise RuntimeError("Failed to parse ffmpeg loudnorm JSON")
    ln = json.loads(m.group(0))
    lufs, tp, lra = float(ln["input_i"]), float(ln["input_tp"]), float(ln["input_lra"])
    lufs_pass, tp_pass = abs(lufs - (-14.0)) <= 0.25, tp <= -1.4

    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"])
    sr, hop = 48000, 2400  # 50ms windows
    st = np.frombuffer(pcm, dtype=np.float32).reshape(-1, 2)
    n_win = len(st) // hop
    win = st[: n_win * hop].reshape(n_win, hop, 2)
    rms_v = np.sqrt(np.mean(win * win, axis=(1, 2)))
    rms_db = 20.0 * np.log10(np.maximum(rms_v, 1e-9))
    pk_db = 20.0 * np.log10(np.maximum(np.max(np.abs(win), axis=(1, 2)), 1e-9))
    spec2 = np.abs(np.fft.rfft(win.mean(axis=2), axis=1)) ** 2
    hf_ratio = spec2[:, int(4000 * hop / sr) :].sum(axis=1) / (spec2.sum(axis=1) + 1e-18)
    hf_db = rms_db + 10.0 * np.log10(np.maximum(hf_ratio, 1e-9))

    sil_wins = [{"t0_s": round(a * 0.05, 2), "t1_s": round(b * 0.05, 2), "dur_ms": (b - a) * 50,
                 "mean_rms_db": round(float(rms_db[a:b].mean()), 2), "max_pk_db": round(float(pk_db[a:b].max()), 2)}
                for a, b in _find_runs(rms_db < -55.0, 3)]
    hiss = []
    for a, b in _find_runs((rms_db < -34.0) & (rms_db > -58.0), 4):
        sr_, sh_, shr_ = rms_db[a:b], hf_db[a:b], hf_ratio[a:b]
        if float(sr_.std()) < 3.5 and (float(sh_.mean()) > -62.0 or float(shr_.mean()) > 0.18):
            hiss.append({"t0_s": round(a * 0.05, 2), "t1_s": round(b * 0.05, 2), "dur_ms": (b - a) * 50,
                         "mean_rms_db": round(float(sr_.mean()), 2), "hf_rms_db": round(float(sh_.mean()), 2),
                         "hf_ratio": round(float(shr_.mean()), 3)})

    p250 = np.convolve(rms_v * rms_v, np.ones(5) / 5.0, mode="valid") if n_win >= 5 else (rms_v * rms_v)
    qi = int(np.argmin(p250))
    quiet250 = {"t0_s": round(qi * 0.05, 2), "t1_s": round((qi + 5) * 0.05, 2),
                "rms_db": round(float(10.0 * np.log10(max(float(p250[qi]), 1e-18))), 2),
                "max_pk_db": round(float(pk_db[qi : qi + 5].max()), 2)}
    hs_sil = None
    if t_hs is not None and n_win >= 5:
        w0, w1 = max(0, int((t_hs - 0.80) / 0.05)), min(len(p250), int((t_hs + 0.10) / 0.05))
        if w1 > w0:
            hi = w0 + int(np.argmin(p250[w0:w1]))
            hs_sil = {"t0_s": round(hi * 0.05, 2), "t1_s": round((hi + 5) * 0.05, 2),
                      "rms_db": round(float(10.0 * np.log10(max(float(p250[hi]), 1e-18))), 2)}
    return {
        "lufs": round(lufs, 2), "lufs_pass": lufs_pass, "true_peak_dbtp": round(tp, 2), "tp_pass": tp_pass,
        "lra": round(lra, 2), "silence_windows": sil_wins, "quietest_250ms": quiet250, "headshot_silence_window": hs_sil,
        "hiss_suspects": hiss, "hiss_pass": len(hiss) == 0, "audio_pass": bool(lufs_pass and tp_pass and len(hiss) == 0),
    }


def build_chunk_sheets(frame_paths: list[Path], out_dir: Path, slug: str, fps: float, w: int, h: int, total_60: int) -> list[dict[str, Any]]:
    n, chunk_f, cols, sheet_w, hdr_h = len(frame_paths), max(1, int(round(5.0 * fps))), 5, 1800, 44
    tile_w, tile_h = sheet_w // cols, int(round((sheet_w // cols) * h / max(1, w)))
    f_hdr, f_tile, chunks = _font(22), _font(16), []
    for start in range(0, n, chunk_f):
        end = min(n, start + chunk_f)
        count, s0, partial = end - start, int(round(start / fps)), (end == n) and ((end - start) < chunk_f)
        cname = f"chunk_{s0:02d}_end" if partial else f"chunk_{s0:02d}_{s0 + 5:02d}s"
        if not partial and count >= 30:
            step = max(1, count // 30)
            tile_idxs = [start + k * step for k in range(30) if start + k * step < end]
        else:
            tile_idxs = list(dict.fromkeys(int(round(x)) for x in np.linspace(start, end - 1, min(30, count))))
        rows = max(1, math.ceil(len(tile_idxs) / cols))
        canvas = Image.new("RGB", (sheet_w, hdr_h + rows * tile_h), (14, 16, 20))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([0, 0, sheet_w, hdr_h], fill=(18, 22, 28))
        draw.text((14, 10), f"{slug} | {cname} | t={start/fps:.2f}s..{end/fps:.2f}s | {len(tile_idxs)}/{count}f ({fps:.0f}fps)",
                  fill=(240, 244, 250), font=f_hdr)
        for k, idx in enumerate(tile_idxs):
            x0, y0 = (k % cols) * tile_w, hdr_h + (k // cols) * tile_h
            with Image.open(frame_paths[idx]) as im:
                canvas.paste(im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS), (x0, y0))
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + 26], fill=(0, 0, 0))
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h - 1], outline=(40, 44, 52), width=1)
            draw.text((x0 + 8, y0 + 4), f"t={idx/fps:05.2f}s | f={_f60(idx, n, total_60):04d} (60fps)", fill=(255, 255, 255), font=f_tile)
        out_jpg = out_dir / f"{cname}.jpg"
        canvas.save(out_jpg, "JPEG", quality=90, optimize=True)
        chunks.append({"name": cname, "path": str(out_jpg), "t_start_s": round(start / fps, 2), "t_end_s": round(end / fps, 2),
                       "frame_start": start + 1, "frame_end": end, "frames_in_chunk": count, "tiles": len(tile_idxs),
                       "sheet_px": [canvas.width, canvas.height]})
    return chunks


def export_peak_pngs(frame_paths: list[Path], out_dir: Path, fps: float, dur: float, total_60: int,
                     t_hs: float | None, extra_s: list[float]) -> list[dict[str, Any]]:
    n, pdir = len(frame_paths), out_dir / "peaks"
    shutil.rmtree(pdir, ignore_errors=True); pdir.mkdir(parents=True, exist_ok=True)
    saved, seen = [], set()

    def _save(idx: int, kind: str) -> None:
        idx = max(0, min(n - 1, idx))
        if (kind, idx) in seen: return
        seen.add((kind, idx))
        t_s, f60 = idx / fps, _f60(idx, n, total_60)
        dst = pdir / f"{kind}_t{t_s:05.2f}s_f{f60:04d}.png"
        shutil.copy2(frame_paths[idx], dst)
        saved.append({"kind": kind, "t_s": round(t_s, 3), "frame_src": idx + 1, "frame_60fps": f60, "path": str(dst)})

    if t_hs is not None:
        i0, i1 = max(0, int(math.floor((t_hs - 0.10) * fps))), min(n - 1, int(math.ceil((t_hs + 0.50) * fps)))
        for idx in sorted(set(range(i0, i1 + 1, 2)) | {max(0, min(n - 1, int(round(t_hs * fps))))}): _save(idx, "headshot")
    _save(int(round(max(0.0, dur - 0.15) * fps)), "final_hold")
    for ts in extra_s: _save(int(round(ts * fps)), "extra")
    return saved


def main() -> None:
    ap = argparse.ArgumentParser(description="100%-frame 5-second chunk QA harness for 9:16 3D Shorts")
    ap.add_argument("src"); ap.add_argument("--slug", required=True); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--f-headshot-s", type=float, default=None); ap.add_argument("--extra-s", type=str, default="")
    ap.add_argument("--keep-all-frames", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir).expanduser().resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    extra_ts = [float(x.strip()) for x in args.extra_s.split(",") if x.strip()]
    local_src, is_temp = fetch_source(args.src, out_dir)
    frames_dir = out_dir / "all_frames"
    try:
        vmeta = probe_video(local_src)
        frame_paths = extract_all_frames(local_src, frames_dir)
        n_ext, fps = len(frame_paths), float(vmeta["fps"])
        total_60 = int(round(n_ext * (60.0 / max(1.0, fps))))
        vmeta.update({"extracted_frames": n_ext, "total_frames_60fps": total_60})
        ftel = analyze_frames(frame_paths, fps, total_60)
        aud = audit_audio(local_src, args.f_headshot_s) if vmeta["audio_stream"] else {
            "audio_pass": False, "error": "no_audio_stream", "lufs": 0.0, "true_peak_dbtp": 0.0, "hiss_suspects": []}
        chunks = build_chunk_sheets(frame_paths, out_dir, args.slug, fps, vmeta["width"], vmeta["height"], total_60)
        peaks = export_peak_pngs(frame_paths, out_dir, fps, vmeta["duration_s"], total_60, args.f_headshot_s, extra_ts)
        overall = bool(ftel["black_count"] == 0 and ftel["whiteout_count"] == 0 and n_ext >= vmeta["nb_frames_probed"] and aud["audio_pass"])
        rep_path = out_dir / "qa_5s_report.json"
        rep_path.write_text(json.dumps({
            "slug": args.slug, "source": args.src, "video": vmeta, "frame_telemetry": ftel, "audio_audit": aud,
            "chunks": chunks, "peak_pngs": peaks, "all_frames_kept": bool(args.keep_all_frames), "overall_pass": overall,
        }, indent=2), encoding="utf-8")
        print(f"[QA-5S {'PASS' if overall else 'FAIL'}] {args.slug} | {vmeta['width']}x{vmeta['height']}@{fps:.0f}fps "
              f"{n_ext}/{vmeta['nb_frames_probed']}f ({vmeta['duration_s']:.2f}s) | chunks={len(chunks)} peaks={len(peaks)} | "
              f"black={ftel['black_count']} white={ftel['whiteout_count']} glitches={ftel['glitch_pop_count']} | "
              f"audio={aud['lufs']:.2f}LUFS TP={aud['true_peak_dbtp']:.2f}dBTP hiss={len(aud['hiss_suspects'])} | {rep_path}")
    finally:
        if not args.keep_all_frames: shutil.rmtree(frames_dir, ignore_errors=True)
        if is_temp and local_src.exists(): local_src.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
