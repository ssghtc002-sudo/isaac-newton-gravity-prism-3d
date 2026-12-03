"""
studio_framing_qa.py — Pure-Python Universal 9:16 Framing, 8-Corner AABB,
3D Ray-Clearance & Optical Thin-Lens Macro-DoF Auditor (ZERO `bpy`, <= 300 lines).
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

Vec3 = tuple[float, float, float]

STANDARD_FSTOPS: tuple[float, ...] = (
    1.0, 1.1, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.5, 2.8, 3.2, 3.5, 4.0,
    4.5, 5.0, 5.6, 6.3, 7.1, 8.0, 9.0, 10.0, 11.0, 13.0, 14.0, 16.0,
    18.0, 20.0, 22.0, 25.0, 29.0, 32.0, 36.0, 40.0, 45.0, 51.0, 57.0, 64.0,
)


def project_world_to_ndc(
    pt: Sequence[float],
    cam: Sequence[float],
    tgt: Sequence[float],
    lens_mm: float,
    roll_deg: float = 0.0,
    sensor_h_mm: float = 36.0,
    sensor_w_mm: float = 20.25,
) -> tuple[float, float, float]:
    """Project a 3D world point into 9:16 VERTICAL-fit NDC `(-1..+1)` plus depth (m)."""
    fx, fy, fz = float(tgt[0]) - float(cam[0]), float(tgt[1]) - float(cam[1]), float(tgt[2]) - float(cam[2])
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1e-9
    fwd = (fx / fl, fy / fl, fz / fl)

    rx, ry = fwd[1], -fwd[0]
    rl = math.sqrt(rx * rx + ry * ry)
    r0 = (rx / rl, ry / rl, 0.0) if rl > 1e-9 else (1.0, 0.0, 0.0)
    u0 = (
        r0[1] * fwd[2] - r0[2] * fwd[1],
        r0[2] * fwd[0] - r0[0] * fwd[2],
        r0[0] * fwd[1] - r0[1] * fwd[0],
    )
    if abs(roll_deg) > 1e-9:
        cr, sr = math.cos(math.radians(float(roll_deg))), math.sin(math.radians(float(roll_deg)))
        right = (cr * r0[0] + sr * u0[0], cr * r0[1] + sr * u0[1], cr * r0[2] + sr * u0[2])
        up = (-sr * r0[0] + cr * u0[0], -sr * r0[1] + cr * u0[1], -sr * r0[2] + cr * u0[2])
    else:
        right, up = r0, u0

    vx, vy, vz = float(pt[0]) - float(cam[0]), float(pt[1]) - float(cam[1]), float(pt[2]) - float(cam[2])
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-6:
        return (999.0, 999.0, depth)
    cx = vx * right[0] + vy * right[1] + vz * right[2]
    cy = vx * up[0] + vy * up[1] + vz * up[2]
    half_h = (float(sensor_h_mm) * 0.5) / float(lens_mm)
    half_w = (float(sensor_w_mm) * 0.5) / float(lens_mm)
    return ((cx / depth) / half_w, (cy / depth) / half_h, depth)


def compute_dof_slab_m(
    focus_dist_m: float, lens_mm: float, fstop: float, coc_mm: float = 0.030,
) -> tuple[float, float, float]:
    """Exact thin-lens hyperfocal DoF slab -> `(near_m, far_m, total_dof_m)`."""
    s_mm = max(1e-3, float(focus_dist_m) * 1000.0)
    f_mm, n_stop, c_mm = max(1e-3, float(lens_mm)), max(1e-3, float(fstop)), max(1e-6, float(coc_mm))
    h_mm = (f_mm * f_mm) / (n_stop * c_mm) + f_mm
    near_denom = h_mm + s_mm - f_mm
    near_m = ((h_mm * s_mm) / near_denom) / 1000.0 if near_denom > 1e-9 else 0.0
    far_denom = h_mm - s_mm + f_mm
    if s_mm >= h_mm or far_denom <= 1e-9:
        return (near_m, float("inf"), float("inf"))
    far_m = ((h_mm * s_mm) / far_denom) / 1000.0
    return (near_m, far_m, max(0.0, far_m - near_m))


def audit_macro_dof_sharpness(
    focus_dist_m: float,
    lens_mm: float,
    fstop: float,
    hero_depth_span_m: float,
    min_coverage_ratio: float = 0.75,
    coc_mm: float = 0.030,
) -> dict[str, Any]:
    """Check whether the DoF slab covers `hero_depth_span_m * min_coverage_ratio`."""
    near_m, far_m, dof_m = compute_dof_slab_m(focus_dist_m, lens_mm, fstop, coc_mm=coc_mm)
    span = max(0.0, float(hero_depth_span_m))
    req_dof = span * float(min_coverage_ratio)
    if span <= 1e-9 or math.isinf(dof_m):
        return {
            "passed": True, "dof_m": dof_m, "near_m": near_m, "far_m": far_m,
            "coverage": float("inf") if math.isinf(dof_m) else 1.0,
            "recommended_fstop": float(fstop),
        }

    coverage = dof_m / span
    passed = coverage >= float(min_coverage_ratio) - 1e-9
    rec_fstop = float(fstop)
    if not passed:
        for cand in STANDARD_FSTOPS:
            if cand >= float(fstop) - 1e-9 and compute_dof_slab_m(focus_dist_m, lens_mm, cand, coc_mm)[2] >= req_dof:
                rec_fstop = cand
                break
        else:
            cand, step = max(float(fstop), STANDARD_FSTOPS[-1]), 2.0 ** (1.0 / 6.0)
            while cand < 512.0 and compute_dof_slab_m(focus_dist_m, lens_mm, cand, coc_mm)[2] < req_dof:
                cand *= step
            rec_fstop = round(cand, 1)

    return {
        "passed": passed, "dof_m": dof_m, "near_m": near_m, "far_m": far_m,
        "coverage": coverage, "recommended_fstop": rec_fstop,
    }


def check_aabb_8corners(
    aabb_min: Sequence[float],
    aabb_max: Sequence[float],
    cam: Sequence[float],
    tgt: Sequence[float],
    lens_mm: float,
    roll_deg: float = 0.0,
    max_abs_x: float = 0.86,
    min_y: float = -0.52,
    max_y: float = 0.72,
    min_depth: float = 0.12,
    sensor_h_mm: float = 36.0,
    sensor_w_mm: float = 20.25,
) -> dict[str, Any]:
    """Verify all 8 AABB corners stay inside safe 9:16 NDC bounds and in front of camera."""
    worst_x, lo_y, hi_y, min_d, max_d = 0.0, 999.0, -999.0, 999.0, -999.0
    for x in (float(aabb_min[0]), float(aabb_max[0])):
        for y in (float(aabb_min[1]), float(aabb_max[1])):
            for z in (float(aabb_min[2]), float(aabb_max[2])):
                nx, ny, d = project_world_to_ndc(
                    (x, y, z), cam, tgt, lens_mm, roll_deg, sensor_h_mm, sensor_w_mm,
                )
                worst_x = max(worst_x, abs(nx))
                lo_y, hi_y = min(lo_y, ny), max(hi_y, ny)
                min_d, max_d = min(min_d, d), max(max_d, d)

    violations: list[str] = []
    if min_d < min_depth:
        violations.append(f"min_depth={min_d:.3f}m < {min_depth:.3f}m")
    if worst_x > max_abs_x:
        violations.append(f"|NDC X|={worst_x:.3f} > {max_abs_x:.3f}")
    if lo_y < min_y:
        violations.append(f"min NDC Y={lo_y:+.3f} < {min_y:+.3f}")
    if hi_y > max_y:
        violations.append(f"max NDC Y={hi_y:+.3f} > {max_y:+.3f}")
    return {
        "passed": not violations, "max_abs_x": worst_x, "min_y": lo_y, "max_y": hi_y,
        "min_depth": min_d, "max_depth": max_d,
        "depth_span_m": max(0.0, max_d - min_d) if max_d > min_d else 0.0,
        "violations": violations,
    }


def ray_y_at_x(cam: Sequence[float], pt: Sequence[float], x_plane: float) -> float:
    """Return Y coordinate where the 3D camera-to-point ray intersects `X = x_plane`."""
    dx = float(pt[0]) - float(cam[0])
    if abs(dx) < 1e-6:
        return max(float(cam[1]), float(pt[1]))
    t = max(0.0, min(1.0, (float(x_plane) - float(cam[0])) / dx))
    return float(cam[1]) + t * (float(pt[1]) - float(cam[1]))


def check_ray_clearance_y(
    cam: Sequence[float], pt: Sequence[float], max_allowed_y: float, x_planes: Sequence[float] = (),
) -> dict[str, Any]:
    """Check whether the camera-to-hero ray stays at `Y <= max_allowed_y`."""
    if x_planes:
        samples = {float(xp): ray_y_at_x(cam, pt, float(xp)) for xp in x_planes}
    else:
        x0, x1 = float(cam[0]), float(pt[0])
        samples = {x0 + (x1 - x0) * u: ray_y_at_x(cam, pt, x0 + (x1 - x0) * u) for u in (0.0, 0.25, 0.5, 0.75, 1.0)}
    worst_y = max(samples.values())
    clearance_m = float(max_allowed_y) - worst_y
    return {
        "passed": clearance_m >= 0.0, "worst_y": worst_y,
        "clearance_m": clearance_m, "max_allowed_y": float(max_allowed_y), "samples": samples,
    }


def _unpack_pose(raw: Sequence[Any]) -> tuple[Vec3, Vec3, float, float, float, float]:
    cam = (float(raw[0][0]), float(raw[0][1]), float(raw[0][2]))
    tgt = (float(raw[1][0]), float(raw[1][1]), float(raw[1][2]))
    dist = float(raw[4]) if len(raw) >= 5 and raw[4] is not None else math.dist(cam, tgt)
    roll = float(raw[5]) if len(raw) >= 6 else 0.0
    return cam, tgt, float(raw[2]), float(raw[3]), dist, roll


def run_contract_framing_qa(
    contract_mod: Any,
    subshot_aabbs: Mapping[str, Any] | None = None,
    max_cam_y: float | None = None,
    step: int = 5,
) -> dict[str, Any]:
    """Sweep contract SUBSHOTS/BEATS for framing, subtitle safety, 180° axis, DoF & loop."""
    total_frames = int(getattr(contract_mod, "TOTAL_FRAMES", 1800))
    sensor_h = float(getattr(contract_mod, "SENSOR_H_EFF_MM", 36.0))
    sensor_w = float(getattr(contract_mod, "SENSOR_W_EFF_MM", 20.25))
    pose_fn = getattr(contract_mod, "camera_pose_at")
    shots = getattr(contract_mod, "SUBSHOTS", None) or getattr(contract_mod, "BEATS", None) or {"all": (1, total_frames)}

    hard_issues: list[str] = []
    warnings: list[str] = []
    dof_warnings: list[str] = []
    checked: set[int] = set()

    p1, pe = _unpack_pose(pose_fn(1)), _unpack_pose(pose_fn(total_frames))
    loop_err = max(
        max(abs(a - b) for a, b in zip(p1[0], pe[0])),
        max(abs(a - b) for a, b in zip(p1[1], pe[1])),
        abs(p1[2] - pe[2]), abs(p1[3] - pe[3]), abs(p1[5] - pe[5]),
    )
    if loop_err >= 1e-6:
        hard_issues.append(f"Loop closure error {loop_err:.2e} >= 1e-6 (f=1 vs f={total_frames})")

    step_i = max(1, int(step))
    for sub, (f0, f1) in shots.items():
        frames = sorted(set([int(f0), (int(f0) + int(f1)) // 2, int(f1)] + list(range(int(f0), int(f1) + 1, step_i))))
        worst_dof: tuple[float, str] | None = None
        for f in frames:
            checked.add(f)
            cam, tgt, lens, fstop, focus_dist, roll = _unpack_pose(pose_fn(f))
            if max_cam_y is not None and cam[1] > float(max_cam_y):
                hard_issues.append(f"{sub} f={f}: 180° axis violated (cam_y={cam[1]:.3f}m > {max_cam_y:.3f}m)")

            hero_pt, aabb_pair, span_m = tgt, None, None
            if subshot_aabbs and sub in subshot_aabbs:
                spec = subshot_aabbs[sub](f) if callable(subshot_aabbs[sub]) else subshot_aabbs[sub]
                if isinstance(spec, Mapping):
                    if "min" in spec and "max" in spec:
                        aabb_pair = (spec["min"], spec["max"])
                    if "hero_pt" in spec:
                        hero_pt = tuple(spec["hero_pt"])
                    if "depth_span_m" in spec:
                        span_m = float(spec["depth_span_m"])
                elif isinstance(spec, Sequence) and len(spec) == 2:
                    aabb_pair = (spec[0], spec[1])

            _, ny, depth = project_world_to_ndc(hero_pt, cam, tgt, lens, roll, sensor_h, sensor_w)
            if depth < 0.12:
                hard_issues.append(f"{sub} f={f}: hero depth {depth:.3f}m < 0.12m")
            elif ny < -0.52:
                hard_issues.append(f"{sub} f={f}: hero NDC Y={ny:+.3f} intrudes subtitle zone (< -0.52)")
            elif not (-0.24 <= ny <= 0.60):
                hard_issues.append(f"{sub} f={f}: hero NDC Y={ny:+.3f} outside [-0.24, +0.60]")

            if aabb_pair is not None:
                box = check_aabb_8corners(
                    aabb_pair[0], aabb_pair[1], cam, tgt, lens, roll, sensor_h_mm=sensor_h, sensor_w_mm=sensor_w,
                )
                if not box["passed"]:
                    hard_issues.append(f"{sub} f={f}: 8-corner AABB fail ({'; '.join(box['violations'])})")
                if span_m is None and box["depth_span_m"] > 1e-6:
                    span_m = box["depth_span_m"]

            if focus_dist < 0.85:
                audit_span = span_m if span_m is not None else 0.015
                dof = audit_macro_dof_sharpness(focus_dist, lens, fstop, audit_span)
                if not dof["passed"]:
                    msg = (
                        f"{sub} f={f}: soft macro DoF ({dof['dof_m']*1000:.1f}mm vs {audit_span*1000:.1f}mm, "
                        f"cov={dof['coverage']:.2f} @ {lens:.0f}mm f/{fstop:.1f} d={focus_dist:.2f}m -> rec f/{dof['recommended_fstop']:.1f})"
                    )
                    if worst_dof is None or dof["coverage"] < worst_dof[0]:
                        worst_dof = (dof["coverage"], msg)
        if worst_dof is not None:
            dof_warnings.append(worst_dof[1])

    return {
        "passed": not hard_issues, "hard_issues": hard_issues, "warnings": warnings,
        "dof_warnings": dof_warnings, "checked_frames": len(checked),
    }
