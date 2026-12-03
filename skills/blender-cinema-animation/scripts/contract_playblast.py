#!/usr/bin/env python3
"""
contract_playblast.py — Zero-bpy, <3s CPU 9:16 Wireframe Motion Playblast & Continuity Audit.

Usage:
    python3 skills/blender-cinema-animation/scripts/contract_playblast.py <contract.py> \
        [--out /tmp/playblast.mp4] [--fps 15] [--width 540] [--height 960]
"""
from __future__ import annotations

import argparse, importlib.util, inspect, math, shutil, subprocess, sys, time
from pathlib import Path
from typing import Any, Callable
from PIL import Image, ImageDraw, ImageFont

SENSOR_H_MM, SENSOR_W_MM, NEAR_Z = 36.0, 20.25, 0.02
CUBE_VERTS = (
    (-0.15, -0.15, -0.15), (0.15, -0.15, -0.15), (0.15, 0.15, -0.15), (-0.15, 0.15, -0.15),
    (-0.15, -0.15, 0.15), (0.15, -0.15, 0.15), (0.15, 0.15, 0.15), (-0.15, 0.15, 0.15),
)
CUBE_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))
TRIAD_AXES = (((0.20, 0.0, 0.0), (240, 75, 75)), ((0.0, 0.20, 0.0), (75, 230, 115)), ((0.0, 0.0, 0.20), (85, 155, 255)))


def load_contract(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(path.stem, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load contract module: {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(mod)
    return mod


def unpack_pose(raw: Any) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float, float]:
    """Normalize dict or 4/5/6-tuple pose into `(cam, tgt, lens_mm, fstop, focus_dist, roll_deg)`."""
    if isinstance(raw, dict):
        cam = tuple(float(v) for v in (raw.get("loc") or raw.get("cam") or raw.get("pos")))
        tgt = tuple(float(v) for v in (raw.get("target") or raw.get("tgt") or raw.get("look_target")))
        fdist = float(raw.get("focus_dist", math.hypot(*(a - b for a, b in zip(tgt, cam)))))
        return cam, tgt, float(raw.get("lens_mm", raw.get("lens", 50.0))), float(raw.get("fstop", 4.0)), fdist, float(raw.get("roll_deg", 0.0))  # type: ignore[return-value]
    cam, tgt = tuple(float(v) for v in raw[0]), tuple(float(v) for v in raw[1])
    dist = math.hypot(*(a - b for a, b in zip(tgt, cam)))
    return cam, tgt, float(raw[2]), (float(raw[3]) if len(raw) > 3 else 4.0), (float(raw[4]) if len(raw) > 4 else dist), (float(raw[5]) if len(raw) >= 6 else 0.0)  # type: ignore[return-value]


def builtin_project_ndc(
    pt: tuple[float, float, float], cam: tuple[float, float, float],
    tgt: tuple[float, float, float], lens_mm: float, roll_deg: float = 0.0,
) -> tuple[float, float, float]:
    """V17 vertical 36mm x 20.25mm world-to-NDC projector with optional Dutch roll."""
    fx, fy, fz = tgt[0] - cam[0], tgt[1] - cam[1], tgt[2] - cam[2]
    fl = math.hypot(fx, fy, fz) or 1e-9
    fwd = (fx / fl, fy / fl, fz / fl)
    rx, ry = fwd[1], -fwd[0]
    rl = math.hypot(rx, ry)
    r0 = (rx / rl, ry / rl, 0.0) if rl > 1e-9 else (1.0, 0.0, 0.0)
    u0 = (r0[1] * fwd[2], -r0[0] * fwd[2], r0[0] * fwd[1] - r0[1] * fwd[0])
    if abs(roll_deg) > 1e-6:
        c, s = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
        right = (r0[0] * c + u0[0] * s, r0[1] * c + u0[1] * s, r0[2] * c + u0[2] * s)
        up = (u0[0] * c - r0[0] * s, u0[1] * c - r0[1] * s, u0[2] * c - r0[2] * s)
    else:
        right, up = r0, u0
    vx, vy, vz = pt[0] - cam[0], pt[1] - cam[1], pt[2] - cam[2]
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-6:
        return (999.0, 999.0, depth)
    px, py = vx * right[0] + vy * right[1] + vz * right[2], vx * up[0] + vy * up[1] + vz * up[2]
    return (px / (depth * 0.5 * SENSOR_W_MM / lens_mm), py / (depth * 0.5 * SENSOR_H_MM / lens_mm), depth)


def make_projector(mod: Any) -> Callable[..., tuple[float, float, float]]:
    fn = getattr(mod, "project_world_to_ndc", None)
    if fn is None:
        return builtin_project_ndc
    n_params = len(inspect.signature(fn).parameters)
    return lambda pt, cam, tgt, lens, roll=0.0: (
        fn(pt, cam, tgt, lens, roll) if n_params >= 5
        else (builtin_project_ndc(pt, cam, tgt, lens, roll) if abs(roll) > 1e-6 else fn(pt, cam, tgt, lens))
    )


def _px(nx: float, ny: float, w: int, h: int) -> tuple[float, float]:
    return ((nx + 1.0) * 0.5 * w, (1.0 - ny) * 0.5 * h)


def _dashed(d: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, col: tuple[int, int, int]) -> None:
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1.0:
        return
    dx, dy, pos = (x1 - x0) / dist, (y1 - y0) / dist, 0.0
    while pos < dist:
        end = min(pos + 7.0, dist)
        d.line((x0 + dx * pos, y0 + dy * pos, x0 + dx * end, y0 + dy * end), fill=col, width=1)
        pos += 12.0


def _load_fonts() -> tuple[Any, Any]:
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).is_file():
            return ImageFont.truetype(p, 14), ImageFont.truetype(p, 11)
    f = ImageFont.load_default()
    return f, f


def build_safe_zone_canvas(w: int, h: int, font_sm: Any) -> Image.Image:
    """Pre-render static 9:16 safe-zone guides onto a dark slate canvas."""
    img = Image.new("RGB", (w, h), (11, 14, 21))
    d = ImageDraw.Draw(img)
    xl, xr = _px(-0.86, 0.0, w, h)[0], _px(0.86, 0.0, w, h)[0]
    y_h1, y_h0 = _px(0.0, 0.60, w, h)[1], _px(0.0, -0.24, w, h)[1]
    y_crown, y_sfloor = _px(0.0, 0.88, w, h)[1], _px(0.0, -0.52, w, h)[1]
    y_s1, y_s0 = _px(0.0, -0.560, w, h)[1], _px(0.0, -0.568, w, h)[1]
    y_sband_lo = max(y_s0, y_s1 + 4)

    d.rectangle((xl, y_h1, xr, y_h0), fill=(15, 24, 34), outline=(36, 86, 108), width=1)
    d.rectangle((0, y_s1, w, y_sband_lo), fill=(156, 104, 24))
    _dashed(d, 0, y_sfloor, w, y_sfloor, (218, 158, 48))
    _dashed(d, 0, y_crown, w, y_crown, (198, 76, 108))
    _dashed(d, xl, 0, xl, h, (56, 74, 96))
    _dashed(d, xr, 0, xr, h, (56, 74, 96))

    d.text((xl + 5, y_crown + 3), "CROWN +0.88", fill=(198, 76, 108), font=font_sm)
    d.text((xl + 5, y_h1 + 3), "HERO ZONE +0.60..-0.24", fill=(62, 146, 172), font=font_sm)
    d.text((xl + 5, y_sfloor - 14), "SUB FLOOR -0.52", fill=(218, 158, 48), font=font_sm)
    d.text((xl + 5, y_sband_lo + 3), "SUBTITLE -0.560..-0.568", fill=(238, 178, 62), font=font_sm)
    return img


def _seg3d(d, p0, p1, cam, tgt, fwd, lens, roll, proj, w, h, col, width=1) -> None:
    d0 = (p0[0] - cam[0]) * fwd[0] + (p0[1] - cam[1]) * fwd[1] + (p0[2] - cam[2]) * fwd[2]
    d1 = (p1[0] - cam[0]) * fwd[0] + (p1[1] - cam[1]) * fwd[1] + (p1[2] - cam[2]) * fwd[2]
    if d0 < NEAR_Z and d1 < NEAR_Z:
        return
    if d0 < NEAR_Z:
        t = (NEAR_Z - d0) / max(1e-9, d1 - d0)
        p0 = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, p0[2] + (p1[2] - p0[2]) * t)
    elif d1 < NEAR_Z:
        t = (NEAR_Z - d1) / max(1e-9, d0 - d1)
        p1 = (p1[0] + (p0[0] - p1[0]) * t, p1[1] + (p0[1] - p1[1]) * t, p1[2] + (p0[2] - p1[2]) * t)
    nx0, ny0, _ = proj(p0, cam, tgt, lens, roll)
    nx1, ny1, _ = proj(p1, cam, tgt, lens, roll)
    if max(abs(nx0), abs(ny0), abs(nx1), abs(ny1)) <= 20.0:
        d.line((*_px(nx0, ny0, w, h), *_px(nx1, ny1, w, h)), fill=col, width=width)


def _lookup(table: dict[str, Any], f: int) -> str:
    for name, span in table.items():
        if isinstance(span, (tuple, list)) and len(span) >= 2 and int(span[0]) <= f <= int(span[1]):
            return str(name)
    return "-"


def run_continuity_audit(mod: Any, repo_root: Path) -> None:
    """Import `src/studio_camera_presets.py` if present and print motion continuity audit."""
    src_dir = repo_root / "src"
    if not (src_dir / "studio_camera_presets.py").is_file():
        print("[playblast] src/studio_camera_presets.py not found; skipping continuity audit.")
        return
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))
    from studio_camera_presets import audit_camera_motion_continuity  # type: ignore[import-not-found]

    cuts = frozenset(int(c) for c in getattr(mod, "HARD_CUT_PRE_FRAMES", getattr(mod, "PRE_CUT_FRAMES", ())))
    res = audit_camera_motion_continuity(
        lambda f: unpack_pose(mod.camera_pose_at(f)),
        total_frames=int(getattr(mod, "TOTAL_FRAMES", 1800)),
        fps=int(getattr(mod, "FPS", 60)),
        hard_cut_pre_frames=cuts,
    )
    st = res["stats"]
    print(f"\n=== Camera Motion Continuity Audit: {'PASSED' if res['passed'] else 'FAILED'} ===")
    print(
        f"  max_pos_step={st['max_pos_step_m']:.4f}m | max_rot_step={st['max_rot_step_deg']:.2f}deg | "
        f"max_lens_step={st['max_lens_step_mm']:.3f}mm | longest_static={st['longest_static_sec']:.2f}s | "
        f"loop_err={st['loop_err']:.2e}"
    )
    for item in res["hard_issues"]:
        print(f"  [FAIL] {item}")
    for item in res["warnings"]:
        print(f"  [WARN] {item}")


def render_playblast(contract_path: Path, out_path: Path, out_fps: int, w: int, h: int) -> None:
    t0 = time.perf_counter()
    mod = load_contract(contract_path)
    proj = make_projector(mod)
    total_f, src_fps = int(getattr(mod, "TOTAL_FRAMES", 1800)), int(getattr(mod, "FPS", 60))
    beats, subshots = dict(getattr(mod, "BEATS", {})), dict(getattr(mod, "SUBSHOTS", {}))
    cuts = {int(c) for c in getattr(mod, "HARD_CUT_PRE_FRAMES", getattr(mod, "PRE_CUT_FRAMES", ()))}
    events = [(str(k), int(v)) for k, v in dict(getattr(mod, "EV", {})).items()]

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary not found in PATH")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(out_fps),
         "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_path)],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None
    font_md, font_sm = _load_fonts()
    base = build_safe_zone_canvas(w, h, font_sm)
    frames = list(range(1, total_f + 1, max(1, round(src_fps / out_fps))))
    prev_cam, prev_f = None, 1

    for f in frames:
        cam, tgt, lens, fstop, _, roll = unpack_pose(mod.camera_pose_at(f))
        is_cut = (f in cuts) or any(prev_f <= c < f for c in cuts)
        dt_s = max(1e-6, (f - prev_f) / float(src_fps))
        speed = 0.0 if (prev_cam is None or is_cut) else math.hypot(*(a - b for a, b in zip(cam, prev_cam))) / dt_s
        prev_cam, prev_f = cam, f

        img = base.copy()
        d = ImageDraw.Draw(img)
        fx, fy, fz = tgt[0] - cam[0], tgt[1] - cam[1], tgt[2] - cam[2]
        cam_dist = math.hypot(fx, fy, fz) or 1e-9
        fwd = (fx / cam_dist, fy / cam_dist, fz / cam_dist)

        gstep = 0.25 if cam_dist < 2.2 else 1.0
        gx0, gy0 = round(tgt[0] / gstep) * gstep, round(tgt[1] / gstep) * gstep
        for i in range(-5, 6):
            off, col = i * gstep, (44, 58, 76) if i == 0 else (26, 36, 48)
            _seg3d(d, (gx0 - 5 * gstep, gy0 + off, 0.0), (gx0 + 5 * gstep, gy0 + off, 0.0), cam, tgt, fwd, lens, roll, proj, w, h, col)
            _seg3d(d, (gx0 + off, gy0 - 5 * gstep, 0.0), (gx0 + off, gy0 + 5 * gstep, 0.0), cam, tgt, fwd, lens, roll, proj, w, h, col)
        _seg3d(d, (tgt[0], tgt[1], 0.0), tgt, cam, tgt, fwd, lens, roll, proj, w, h, (62, 74, 92), 1)

        verts = [(tgt[0] + ox, tgt[1] + oy, tgt[2] + oz) for ox, oy, oz in CUBE_VERTS]
        for i0, i1 in CUBE_EDGES:
            _seg3d(d, verts[i0], verts[i1], cam, tgt, fwd, lens, roll, proj, w, h, (88, 224, 245), 2)
        for ax, col in TRIAD_AXES:
            _seg3d(d, tgt, (tgt[0] + ax[0], tgt[1] + ax[1], tgt[2] + ax[2]), cam, tgt, fwd, lens, roll, proj, w, h, col, 2)

        tx, ty, td = proj(tgt, cam, tgt, lens, roll)
        if td > NEAR_Z and max(abs(tx), abs(ty)) <= 4.0:
            cx, cy = _px(tx, ty, w, h)
            d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), outline=(255, 235, 120), width=1)
            d.line((cx - 14, cy, cx + 14, cy), fill=(255, 235, 120), width=1)
            d.line((cx, cy - 14, cx, cy + 14), fill=(255, 235, 120), width=1)

        d.rectangle((0, 0, w, 54), fill=(8, 10, 16))
        d.text((10, 7), f"{_lookup(beats, f)} / {_lookup(subshots, f)}   f={f:04d} ({f / src_fps:05.2f}s)", fill=(235, 242, 252), font=font_md)
        d.text((10, 29), f"{lens:5.1f}mm  f/{fstop:.1f}  spd={speed:4.2f}m/s  d={cam_dist:4.2f}m", fill=(142, 198, 224), font=font_sm)
        if is_cut:
            d.rectangle((w - 64, 8, w - 10, 30), fill=(215, 42, 52))
            d.text((w - 53, 12), "CUT", fill=(255, 255, 255), font=font_md)
        ev_hits = [name for name, ef in events if abs(f - ef) <= 3]
        if ev_hits:
            txt = f"EV: {', '.join(ev_hits[:2])}"
            d.rectangle((10, 60, min(w - 10, 24 + len(txt) * 7), 82), fill=(24, 138, 68))
            d.text((16, 64), txt, fill=(245, 255, 248), font=font_sm)
        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg exited with code {proc.returncode}")
    print(f"[playblast] Rendered {len(frames)}f ({w}x{h} @ {out_fps}fps) -> {out_path} in {time.perf_counter() - t0:.2f}s")
    run_continuity_audit(mod, Path(__file__).resolve().parents[3])


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-bpy 9:16 wireframe motion playblast from *_contract.py")
    ap.add_argument("contract", type=Path)
    ap.add_argument("--out", type=Path, default=Path("/tmp/playblast.mp4"))
    ap.add_argument("--fps", type=int, default=15)
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    args = ap.parse_args()
    render_playblast(args.contract.resolve(), args.out.resolve(), args.fps, args.width, args.height)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
