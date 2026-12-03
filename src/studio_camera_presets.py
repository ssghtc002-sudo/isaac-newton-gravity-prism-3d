"""
studio_camera_presets.py — Pure-Python 9:16 `@zackdfilms` Camera Shot Presets & Continuity QA.

100% ZERO-`bpy` module (`<= 320` lines) shared by pure-Python episode contracts,
framing verifiers, and Blender scene builders. Every preset returns a canonical 6-tuple:
    `(cam_pos, look_tgt, lens_mm, fstop, focus_dist, roll_deg)`
using C2 smootherstep easing and strict 180°-axis (`-Y` audience hemisphere) awareness.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Sequence

Vec3 = tuple[float, float, float]
CameraPose = tuple[Vec3, Vec3, float, float, float, float]


# ── Pure-Python Vector & Easing Helpers ─────────────────────────────────────

def _clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)

def _smootherstep(u: float) -> float:
    t = _clamp(float(u), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

def _lerp(a: float, b: float, t: float) -> float:
    return float(a) + (float(b) - float(a)) * float(t)

def _lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))

def _vec3(v: Sequence[float]) -> Vec3:
    return (float(v[0]), float(v[1]), float(v[2]))

def _vadd(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])

def _vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

def _vscale(v: Vec3, s: float) -> Vec3:
    return (v[0] * s, v[1] * s, v[2] * s)

def _vdot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def _vcross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

def _vlen(v: Vec3) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])

def _vnorm(v: Vec3, fallback: Vec3 = (0.0, 1.0, 0.0)) -> Vec3:
    n = _vlen(v)
    return (v[0] / n, v[1] / n, v[2] / n) if n > 1e-9 else fallback


def _spherical_offset(dist: float, az_deg: float, elev_deg: float) -> Vec3:
    """Audience-side (`-Y` at az=0) spherical camera offset in Blender Z-up space."""
    az, el = math.radians(float(az_deg)), math.radians(float(elev_deg))
    horiz = float(dist) * math.cos(el)
    return (horiz * math.sin(az), -horiz * math.cos(az), float(dist) * math.sin(el))


def _normalize_pose(pose: Sequence[Any]) -> CameraPose:
    """Normalize a 5-tuple or 6-tuple camera pose into a canonical 6-tuple."""
    if len(pose) not in (5, 6):
        raise ValueError(f"Expected 5- or 6-tuple camera pose, got length {len(pose)}")
    roll = float(pose[5]) if len(pose) == 6 else 0.0
    return (_vec3(pose[0]), _vec3(pose[1]), float(pose[2]), float(pose[3]), float(pose[4]), roll)


# ── 7 Production `@zackdfilms` 9:16 Camera Shot Presets ─────────────────────

def shot_macro_push_in(
    target: Sequence[float], start_dist: float = 0.45, end_dist: float = 0.28,
    az_deg: float = -15.0, elev_deg: float = 14.0, lens_mm: float = 85.0,
    fstop: float = 2.0, u: float = 0.0,
) -> CameraPose:
    """Beat-1A macro Mute-Test push-in on the `-Y` audience hemisphere."""
    tgt = _vec3(target)
    dist = max(1e-4, _lerp(start_dist, end_dist, _smootherstep(u)))
    cam = _vadd(tgt, _spherical_offset(dist, az_deg, elev_deg))
    return (cam, tgt, float(lens_mm), float(fstop), _vlen(_vsub(tgt, cam)), 0.0)


def shot_bullet_ride(
    proj_pos_at: Callable[[float], Sequence[float]], f: float,
    offset_side: float = 0.14, offset_back: float = 0.22, offset_z: float = 0.03,
    lead_ahead: float = 0.05, lens_mm: float = 52.0, fstop: float = 2.4,
    roll_deg: float = -6.0,
) -> CameraPose:
    """Projectile chase-cam tracking tangent velocity along an orthonormal triad."""
    dt = 0.25
    p = _vec3(proj_pos_at(f))
    fwd = _vnorm(_vsub(_vec3(proj_pos_at(f + dt)), _vec3(proj_pos_at(f - dt))), fallback=(1.0, 0.0, 0.0))
    up_ref: Vec3 = (0.0, 0.0, 1.0) if abs(fwd[2]) < 0.96 else (0.0, 1.0, 0.0)
    # For +X travel, fwd x +Z = -Y (audience side), preserving the 180° axis.
    right = _vnorm(_vcross(fwd, up_ref), fallback=(0.0, -1.0, 0.0))
    up = _vnorm(_vcross(right, fwd), fallback=(0.0, 0.0, 1.0))
    cam = _vadd(
        _vadd(p, _vscale(fwd, -float(offset_back))),
        _vadd(_vscale(right, float(offset_side)), _vscale(up, float(offset_z))),
    )
    tgt = _vadd(p, _vscale(fwd, float(lead_ahead)))
    return (cam, tgt, float(lens_mm), float(fstop), max(1e-4, _vlen(_vsub(p, cam))), float(roll_deg))


def shot_ots_55_occluded(
    shoulder_pt: Sequence[float], subject_pt: Sequence[float],
    side_sign: float = 1.0, dist_back: float = 0.58, height_off: float = 0.06,
    lens_mm: float = 75.0, fstop: float = 2.0, u: float = 0.0,
) -> CameraPose:
    """55%-occluded over-the-shoulder framing with soft foreground bokeh."""
    t = _smootherstep(u)
    sh, sub = _vec3(shoulder_pt), _vec3(subject_pt)
    axis = _vnorm(_vsub(sub, sh), fallback=(0.0, 1.0, 0.0))
    right = _vnorm(_vcross(axis, (0.0, 0.0, 1.0)), fallback=(1.0, 0.0, 0.0))
    sgn = 1.0 if float(side_sign) >= 0.0 else -1.0
    back = max(0.05, float(dist_back) * _lerp(1.0, 0.92, t))
    lat = sgn * _lerp(0.11, 0.09, t)
    z_off = float(height_off) + _lerp(0.0, 0.015, t)
    cam = (
        sh[0] - axis[0] * back + right[0] * lat,
        sh[1] - axis[1] * back + right[1] * lat,
        sh[2] - axis[2] * back + z_off,
    )
    return (cam, sub, float(lens_mm), float(fstop), max(1e-4, _vlen(_vsub(sub, cam))), 0.0)


def shot_worms_eye_rise(
    base_pt: Sequence[float], top_pt: Sequence[float], dist: float = 1.45,
    az_deg: float = 0.0, z_start: float = 0.14, z_end: float = 0.68,
    lens_mm: float = 22.0, fstop: float = 6.8, u: float = 0.0,
) -> CameraPose:
    """Low-angle worm's-eye rise looking up a tall subject without gimbal-pole tilt."""
    t = _smootherstep(u)
    base, top = _vec3(base_pt), _vec3(top_pt)
    az = math.radians(float(az_deg))
    d = max(0.10, float(dist) * _lerp(1.0, 0.94, t))
    cam: Vec3 = (base[0] + d * math.sin(az), base[1] - d * math.cos(az), base[2] + _lerp(z_start, z_end, t))
    tgt = _lerp3(base, top, _lerp(0.45, 0.78, t))
    return (cam, tgt, float(lens_mm), float(fstop), max(1e-4, _vlen(_vsub(tgt, cam))), 0.0)


def shot_cutaway_orbit(
    center: Sequence[float], radius: float = 0.85,
    az_start_deg: float = -32.0, az_end_deg: float = 26.0, elev_deg: float = 18.0,
    lens_mm: float = 56.0, fstop: float = 6.3, u: float = 0.0,
) -> CameraPose:
    """180°-axis-compliant smooth cutaway orbit around `center`."""
    ctr = _vec3(center)
    az = _lerp(az_start_deg, az_end_deg, _smootherstep(u))
    cam = _vadd(ctr, _spherical_offset(max(1e-4, float(radius)), az, elev_deg))
    return (cam, ctr, float(lens_mm), float(fstop), _vlen(_vsub(ctr, cam)), 0.0)


def shot_fpv_three_tier(
    eye_pos: Sequence[float], look_dir: Sequence[float] = (0.0, 1.0, -0.18),
    dutch_start_deg: float = 18.0, dutch_end_deg: float = 32.0,
    lens_mm: float = 20.0, fstop: float = 4.0, u: float = 0.0,
) -> CameraPose:
    """First-person 3-tier cockpit/POV shot with progressive Dutch roll."""
    eye = _vec3(eye_pos)
    fwd = _vnorm(_vec3(look_dir), fallback=(0.0, 1.0, -0.18))
    focus = 1.25
    tgt = _vadd(eye, _vscale(fwd, focus))
    roll = _lerp(dutch_start_deg, dutch_end_deg, _smootherstep(u))
    return (eye, tgt, float(lens_mm), float(fstop), focus, roll)


def shot_whip_pan_loop(
    pose_start: Sequence[Any], pose_frame1: Sequence[Any], u: float,
) -> CameraPose:
    """Seamless C2 whip-pan back to Frame 1 with exact `< 1e-9` closure at `u=1.0`."""
    p0, p1 = _normalize_pose(pose_start), _normalize_pose(pose_frame1)
    if float(u) <= 0.0:
        return p0
    if float(u) >= 1.0:
        return p1
    t = _smootherstep(u)
    return (
        _lerp3(p0[0], p1[0], t), _lerp3(p0[1], p1[1], t),
        _lerp(p0[2], p1[2], t), _lerp(p0[3], p1[3], t),
        _lerp(p0[4], p1[4], t), _lerp(p0[5], p1[5], t),
    )


# ── Motion Continuity, Velocity Spike & Dead-Frame QA ───────────────────────

def audit_camera_motion_continuity(
    pose_fn: Callable[[int], Sequence[Any]], total_frames: int = 1800, fps: int = 60,
    hard_cut_pre_frames: Iterable[int] = frozenset(),
    max_pos_step_m: float = 0.35, max_rot_step_deg: float = 22.0,
    max_lens_step_mm: float = 2.5, max_static_sec: float = 2.2,
    check_loop_closure: bool = True,
) -> dict[str, Any]:
    """Audit camera trajectory for velocity spikes, gimbal poles, dead frames, and loop closure."""
    n_frames, fps_val = max(1, int(total_frames)), max(1, int(fps))
    cuts = frozenset(int(c) for c in hard_cut_pre_frames)
    poses = [_normalize_pose(pose_fn(f)) for f in range(1, n_frames + 1)]
    fwds = [_vnorm(_vsub(p[1], p[0]), fallback=(0.0, 1.0, 0.0)) for p in poses]

    hard_issues: list[str] = []
    warnings: list[str] = []
    max_pos_seen = max_rot_seen = max_lens_seen = 0.0
    max_static_frames = float(max_static_sec) * fps_val
    static_run = longest_static_frames = 0
    static_start = 1

    def _flush_static(end_f: int) -> None:
        if static_run > max_static_frames:
            warnings.append(
                f"f={static_start}..{end_f}: dead static hold {static_run / fps_val:.2f}s > {max_static_sec:.2f}s"
            )

    gimbal_start: int | None = None
    gimbal_peak = 0.0
    for idx, fwd in enumerate(fwds):
        az_z = abs(fwd[2])
        if az_z > 0.92:
            if gimbal_start is None:
                gimbal_start, gimbal_peak = idx + 1, az_z
            elif az_z > gimbal_peak:
                gimbal_peak = az_z
        elif gimbal_start is not None:
            warnings.append(f"f={gimbal_start}..{idx}: gimbal-pole risk |fwd.z|={gimbal_peak:.3f} > 0.92")
            gimbal_start = None
    if gimbal_start is not None:
        warnings.append(f"f={gimbal_start}..{n_frames}: gimbal-pole risk |fwd.z|={gimbal_peak:.3f} > 0.92")

    for idx in range(n_frames - 1):
        f_num = idx + 1
        if f_num in cuts:
            _flush_static(f_num)
            static_run = 0
            continue
        p0, p1 = poses[idx], poses[idx + 1]
        d_cam = _vlen(_vsub(p1[0], p0[0]))
        d_tgt = _vlen(_vsub(p1[1], p0[1]))
        d_angle = math.degrees(math.acos(_clamp(_vdot(fwds[idx], fwds[idx + 1]), -1.0, 1.0)))
        d_lens = abs(p1[2] - p0[2])
        max_pos_seen = max(max_pos_seen, d_cam)
        max_rot_seen = max(max_rot_seen, d_angle)
        max_lens_seen = max(max_lens_seen, d_lens)

        if d_cam > max_pos_step_m:
            hard_issues.append(f"f={f_num}->{f_num + 1}: pos jump {d_cam:.4f}m > {max_pos_step_m:.4f}m")
        if d_angle > max_rot_step_deg:
            hard_issues.append(f"f={f_num}->{f_num + 1}: rot jump {d_angle:.2f}deg > {max_rot_step_deg:.2f}deg")
        if d_lens > max_lens_step_mm:
            hard_issues.append(f"f={f_num}->{f_num + 1}: lens jump {d_lens:.3f}mm > {max_lens_step_mm:.3f}mm")

        if d_cam < 1e-4 and d_tgt < 1e-4 and d_lens < 1e-3:
            if static_run == 0:
                static_start = f_num
            static_run += 1
            longest_static_frames = max(longest_static_frames, static_run)
        else:
            _flush_static(f_num)
            static_run = 0
    _flush_static(n_frames)

    p_first, p_last = poses[0], poses[-1]
    loop_err = max(
        _vlen(_vsub(p_first[0], p_last[0])),
        _vlen(_vsub(p_first[1], p_last[1])),
        abs(p_first[2] - p_last[2]),
        abs(p_first[5] - p_last[5]),
    )
    if check_loop_closure and loop_err >= 1e-5:
        hard_issues.append(f"loop closure error {loop_err:.2e} >= 1e-5 between f=1 and f={n_frames}")

    return {
        "passed": len(hard_issues) == 0,
        "hard_issues": hard_issues,
        "warnings": warnings,
        "stats": {
            "max_pos_step_m": round(max_pos_seen, 6),
            "max_rot_step_deg": round(max_rot_seen, 6),
            "max_lens_step_mm": round(max_lens_seen, 6),
            "longest_static_sec": round(longest_static_frames / fps_val, 4),
            "loop_err": loop_err,
        },
    }
