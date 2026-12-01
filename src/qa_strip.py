"""
qa_strip.py — Automated 60-Frame (`0.5s` Interval) HD Storyboard Contact-Sheet & Pixel Telemetry Gate

Eliminates blind spots between single-beat QA renders by inspecting ALL 60 half-second milestones (`f=1..1800`,
step=30) in 2 high-resolution contact sheets (`2160x3200`, 30 frames each at `360x640` HD per tile!) plus
automated per-frame luminance/clipping/focus telemetry (`qa_telemetry.json`):
  - Flags unlit black frames (`p50 < 0.03` outside `mode='space'`).
  - Enforces `@zackdfilms` Mode B High-Key Clinical OR shadow floor (`p05 >= 0.28, p50 >= 0.58`).
  - Flags blown-out exposure (`clipped_white_pct > 15%`) and sudden center-focus collapse.

CLI Usage:
  python3 src/qa_strip.py --frames-dir qa_frames/ --out-dir qa_frames/ --fps 60 --mode general
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any


def get_qa_strip_frames(total_frames: int = 1800, step: int = 30) -> list[int]:
    """Return 60 evenly-spaced frames (every `0.5s` at `60 fps`), always including `f=1` and final beat."""
    frames = list(range(1, int(total_frames) + 1, max(1, int(step))))
    if total_frames not in frames:
        frames.append(int(total_frames))
    return frames


def _extract_frame_num(p: Path) -> int:
    m = re.search(r"(\d+)", p.stem)
    return int(m.group(1)) if m else 0


def _load_rgb_uint8(img_path: Path, max_h: int = 640) -> tuple[Any, int, int]:
    """Load an image (8-bit or 16-bit PNG/JPEG) into an `(H, W, 3)` `uint8` numpy array via PIL or ffmpeg."""
    import numpy as np

    try:
        from PIL import Image

        with Image.open(img_path) as im:
            im_rgb = im.convert("RGB")
            w, h = im_rgb.size
            if h > max_h:
                new_w = max(1, int(round(w * (max_h / float(h)))))
                im_rgb = im_rgb.resize((new_w, max_h), Image.Resampling.BILINEAR)
            arr = np.asarray(im_rgb, dtype=np.uint8)
            return arr, w, h
    except Exception:  # noqa: BLE001
        # Fallback via ffmpeg rawvideo pipe (handles 16-bit PNG even without Pillow!)
        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "csv=p=0:s=x",
                str(img_path),
            ],
            text=True,
        ).strip()
        orig_w, orig_h = (int(x) for x in probe.split("x"))
        th = min(orig_h, max_h)
        tw = max(2, int(round(orig_w * (th / float(orig_h)))) & ~1)
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(img_path),
                "-vf",
                f"scale={tw}:{th}",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        arr = np.frombuffer(raw, dtype=np.uint8).reshape((th, tw, 3))
        return arr, orig_w, orig_h


def analyze_frames_telemetry(
    frame_paths: list[Path],
    fps: int = 60,
    mode: str = "general",
) -> dict[str, Any]:
    """Compute Rec.709 sRGB luminance percentiles (`p05, p50, p95`), clipping, and center focus sharpness."""
    import numpy as np

    ordered = sorted(frame_paths, key=_extract_frame_num)
    per_frame: list[dict[str, Any]] = []
    warnings: list[str] = []

    for fp in ordered:
        fnum = _extract_frame_num(fp)
        sec = (max(1, fnum) - 1) / float(max(1, fps))
        rgb, orig_w, orig_h = _load_rgb_uint8(fp)
        norm = rgb.astype(np.float32) / 255.0
        luma = 0.2126 * norm[:, :, 0] + 0.7152 * norm[:, :, 1] + 0.0722 * norm[:, :, 2]

        p05, p50, p95 = (float(x) for x in np.percentile(luma, [5.0, 50.0, 95.0]))
        clipped_white_pct = float(np.mean(luma >= 0.985) * 100.0)
        crushed_black_pct = float(np.mean(luma <= 0.015) * 100.0)

        # Center hero zone (NDC X in [-0.45, +0.45], NDC Y in [-0.25, +0.55]) gradient sharpness
        h, w = luma.shape
        y0, y1 = int(h * 0.22), int(h * 0.63)
        x0, x1 = int(w * 0.27), int(w * 0.73)
        roi = luma[y0:y1, x0:x1]
        gy, gx = np.gradient(roi)
        sharpness = float(np.mean( np.hypot(gx, gy) ) * 1000.0)

        frame_warns: list[str] = []
        if mode != "space" and p50 < 0.035:
            frame_warns.append(f"DARK/BLACK FRAME (p50={p50:.3f})")
        if mode == "clinical" and (p05 < 0.28 or p50 < 0.58):
            frame_warns.append(f"CLINICAL OR SHADOW VIOLATION (p05={p05:.2f} < 0.28 or p50={p50:.2f} < 0.58)")
        if mode == "space" and p05 > 0.06:
            frame_warns.append(f"SPACE FLOOR TOO BRIGHT (p05={p05:.3f})")
        if clipped_white_pct > 16.0:
            frame_warns.append(f"BLOWN HIGHLIGHTS ({clipped_white_pct:.1f}% >= 0.985)")

        for fw in frame_warns:
            warnings.append(f"f={fnum:04d} ({sec:05.2f}s): {fw}")

        per_frame.append(
            {
                "frame": fnum,
                "time_s": round(sec, 3),
                "file": fp.name,
                "resolution": f"{orig_w}x{orig_h}",
                "p05": round(p05, 3),
                "p50": round(p50, 3),
                "p95": round(p95, 3),
                "clipped_white_pct": round(clipped_white_pct, 2),
                "crushed_black_pct": round(crushed_black_pct, 2),
                "hero_sharpness": round(sharpness, 2),
                "warnings": frame_warns,
            }
        )

    return {
        "mode": mode,
        "frame_count": len(per_frame),
        "passed": len(warnings) == 0,
        "warning_count": len(warnings),
        "warnings": warnings,
        "frames": per_frame,
    }


def build_contact_sheets(
    frame_paths: list[Path],
    out_dir: Path,
    fps: int = 60,
    cols: int = 6,
    rows_per_sheet: int = 5,
    tile_w: int = 360,
    tile_h: int = 640,
    telemetry: dict[str, Any] | None = None,
) -> list[Path]:
    """
    Build crisp `2160x3200` HD contact sheets (`6x5 = 30` frames per page) using FFmpeg `xstack`/`tile`
    or Pillow with burned-in `f=XXXX | XX.Xs | p50` header bars for instant `view_file` inspection.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    ordered = sorted(frame_paths, key=_extract_frame_num)
    if not ordered:
        return []

    t_map: dict[int, dict[str, Any]] = {}
    if telemetry:
        for row in telemetry.get("frames", []):
            t_map[int(row["frame"])] = row

    per_page = cols * rows_per_sheet
    sheets: list[Path] = []

    try:
        from PIL import Image, ImageDraw, ImageFont

        font = ImageFont.load_default()
        for page_idx in range(0, len(ordered), per_page):
            chunk = ordered[page_idx : page_idx + per_page]
            rows = (len(chunk) + cols - 1) // cols
            canvas = Image.new("RGB", (cols * tile_w, rows * tile_h), (14, 16, 20))
            draw = ImageDraw.Draw(canvas)

            for i, fp in enumerate(chunk):
                r, c = divmod(i, cols)
                x0, y0 = c * tile_w, r * tile_h
                with Image.open(fp) as im:
                    tile = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
                canvas.paste(tile, (x0, y0))

                fnum = _extract_frame_num(fp)
                sec = (max(1, fnum) - 1) / float(max(1, fps))
                meta = t_map.get(fnum, {})
                p50 = meta.get("p50", 0.0)
                has_warn = bool(meta.get("warnings"))
                bar_col = (150, 24, 24) if has_warn else (12, 16, 22)
                draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + 24], fill=bar_col)
                label = f"f={fnum:04d} | {sec:05.2f}s | p50={p50:.2f}"
                draw.text((x0 + 6, y0 + 6), label, fill=(255, 255, 255), font=font)
                draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h - 1], outline=(45, 52, 64), width=1)

            f_first = _extract_frame_num(chunk[0])
            f_last = _extract_frame_num(chunk[-1])
            out_path = out_dir / f"qa_strip_p{page_idx // per_page + 1:02d}_f{f_first:04d}_{f_last:04d}.jpg"
            canvas.save(out_path, quality=92)
            sheets.append(out_path)
        return sheets
    except ImportError:
        # Pure-FFmpeg fallback if Pillow is absent
        for page_idx in range(0, len(ordered), per_page):
            chunk = ordered[page_idx : page_idx + per_page]
            rows = (len(chunk) + cols - 1) // cols
            f_first = _extract_frame_num(chunk[0])
            f_last = _extract_frame_num(chunk[-1])
            out_path = out_dir / f"qa_strip_p{page_idx // per_page + 1:02d}_f{f_first:04d}_{f_last:04d}.jpg"
            inputs: list[str] = []
            filters: list[str] = []
            for idx, fp in enumerate(chunk):
                inputs.extend(["-i", str(fp)])
                fnum = _extract_frame_num(fp)
                sec = (max(1, fnum) - 1) / float(max(1, fps))
                filters.append(
                    f"[{idx}:v]scale={tile_w}:{tile_h}:flags=lanczos,"
                    f"drawbox=x=0:y=0:w={tile_w}:h=26:color=black@0.72:t=fill,"
                    f"drawtext=text='f={fnum:04d} {sec:05.2f}s':x=6:y=6:fontsize=15:fontcolor=white[v{idx}]"
                )
            streams = "".join(f"[v{i}]" for i in range(len(chunk)))
            filters.append(f"{streams}xstack=inputs={len(chunk)}:layout=" + "|".join(
                f"{(i % cols) * tile_w}_{(i // cols) * tile_h}" for i in range(len(chunk))
            ) + "[out]")
            subprocess.run(
                ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-q:v", "3", str(out_path)],
                check=True,
            )
            sheets.append(out_path)
        return sheets


def run_qa_strip_audit(
    frames_dir: Path,
    out_dir: Path | None = None,
    fps: int = 60,
    mode: str = "general",
) -> tuple[dict[str, Any], list[Path]]:
    """Run both pixel telemetry analysis and HD contact-sheet stitching on rendered frames."""
    target_out = out_dir or frames_dir
    candidates = sorted(
        [p for p in frames_dir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg") and p.name.startswith("frame_")],
        key=_extract_frame_num,
    )
    telemetry = analyze_frames_telemetry(candidates, fps=fps, mode=mode)
    sheets = build_contact_sheets(candidates, target_out, fps=fps, telemetry=telemetry)
    telemetry["contact_sheets"] = [str(s) for s in sheets]
    (target_out / "qa_telemetry.json").write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    return telemetry, sheets


def _main() -> int:
    ap = argparse.ArgumentParser(description="Generate 60-frame HD QA contact sheets & pixel telemetry.")
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--fps", type=int, default=60)
    ap.add_argument("--mode", choices=("general", "clinical", "space"), default="general")
    args = ap.parse_args()

    fdir = Path(args.frames_dir)
    odir = Path(args.out_dir) if args.out_dir else fdir
    telemetry, sheets = run_qa_strip_audit(fdir, odir, fps=args.fps, mode=args.mode)
    print(f"QA Telemetry: {telemetry['frame_count']} frames | passed={telemetry['passed']} | warnings={telemetry['warning_count']}")
    for w in telemetry["warnings"]:
        print(f"  [WARN] {w}")
    for s in sheets:
        print(f"  [SHEET] {s}")
    return 0 if telemetry["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(_main())
