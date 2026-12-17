"""cinema_camera.py — 9:16 Heroic 3/4 Cinema Camera Rig for `how-navy-railgun-works` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_railgun_scene.py` share exact framing, hard-cut, and
optical thin-lens macro DoF sharpness guarantees.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import railgun_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
MOTION_BLUR_SHUTTER = 0.58

# Decaying 3-axis tactile contactor slam, armature arc, Lorentz launch, Mach-7 blast & supersonic armor punch shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("contactor_slam", C.EV["contactor_slam"], 14, 0.008, 0.44),
    ("armature_arc_jump", C.EV["armature_arc_jump"], 12, 0.003, 0.48),
    ("lorentz_launch_slam", C.EV["lorentz_launch_slam"], 28, 0.015, 0.34),
    ("mach7_plasma_crack", C.EV["mach7_plasma_crack"], 32, 0.024, 0.32),
    ("armor_plate1_punch", C.EV["armor_plate1_punch"], 16, 0.020, 0.42),
    ("armor_plate2_punch", C.EV["armor_plate2_punch"], 16, 0.024, 0.42),
    ("armor_plate3_punch", C.EV["armor_plate3_punch"], 26, 0.032, 0.38),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 28),
    (C.EV["contactor_slam"] - 2, C.EV["contactor_slam"] + 16),
    (C.EV["lorentz_launch_slam"] - 4, C.EV["mach7_plasma_crack"] + 42),
    (C.EV["armor_plate1_punch"] - 6, C.TOTAL_FRAMES),
)

# Piecewise knots (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg) — strictly -Y looking +Y
_SHOT_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 1A (1..126): Tighter (~20%) heroic low-angle front-3/4 establishing shot (unclipped breech/busbar + bolted muzzle + EMRG // GOYAL S MO!)
    (1.0,   (10.35, -5.05, 1.46), ( 2.68, 0.0, 1.96), 33.0, 3.2, -0.7),
    (54.0,  ( 9.75, -4.90, 1.54), ( 2.60, 0.0, 1.96), 33.5, 3.2, -0.6),
    (126.0, ( 9.10, -4.75, 1.62), ( 2.42, 0.0, 1.98), 34.0, 3.2, -0.3),
    # Beat 1B (127..252) [Angle 1/5]: Elevated front-3/4 breech CNC cutaway reveal
    (127.0, (-0.35, -3.65, 2.52), (-2.65, 0.0, 2.08), 35.0, 3.0,  0.3),
    (186.0, (-0.62, -3.45, 2.48), (-2.72, 0.0, 2.08), 36.0, 3.0,  0.4),
    (252.0, (-0.90, -3.25, 2.44), (-2.78, 0.0, 2.08), 37.0, 3.0,  0.2),
    # Beat 2A (253..474): Below-deck 32-MJ capacitor bank -> pneumatic contactor slam -> floor-clamped busbar surge
    (253.0, (-2.15, -6.75, 0.28), (-3.15, 0.0, -0.10), 29.0, 3.2,  0.0),
    (360.0, (-2.05, -6.55, 0.34), (-3.15, 0.0, -0.08), 29.0, 3.2, -0.2),
    (474.0, (-1.95, -6.45, 0.38), (-3.15, 0.0, -0.06), 29.0, 3.2,  0.0),
    # Beat 2B (475..664) [Angle 2/5]: Tight elevated 46mm macro on top copper rail, armature arc, sabot & dark tungsten dart
    (475.0, (-1.82, -2.48, 2.66), (-2.82, 0.0, 2.11), 46.0, 3.2, -0.8),
    (540.0, (-1.92, -2.44, 2.62), (-2.82, 0.0, 2.11), 47.0, 3.2, -0.6),
    (664.0, (-2.04, -2.42, 2.58), (-2.82, 0.0, 2.11), 46.0, 3.2, -0.3),
    # Beat 2C (665..914) [Angle 3/5]: Dramatic low-3/4 upward U-circuit angle (deck busbar flange -> lower return rail)
    (665.0, (-0.95, -3.20, 1.32), (-2.90, 0.0, 2.02), 35.0, 3.2,  1.5),
    (792.0, (-1.12, -3.12, 1.36), (-2.92, 0.0, 2.02), 36.0, 3.2,  1.4),
    (914.0, (-1.28, -3.08, 1.42), (-2.94, 0.0, 2.04), 37.0, 3.2,  1.0),
    # Beat 3A (915..1122) [Angle 4/5]: Dynamic aft-left 3/4 orbit looking FORWARD through concentric electric-cyan B-field loops!
    (915.0,  (-4.45, -2.92, 2.38), (-2.88, 0.0, 2.10), 41.0, 3.4, -1.2),
    (1020.0, (-4.22, -2.85, 2.42), (-2.86, 0.0, 2.10), 42.0, 3.4, -1.0),
    (1122.0, (-3.98, -2.82, 2.46), (-2.86, 0.0, 2.10), 41.0, 3.4, -0.6),
)

_BEAT4B_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 4B (1747..1830): Rapid supersonic push-in onto A-1/A-2/A-3 plates peaking at f=1800 shockwave punch & crisp 30.50s cut!
    (1747.0, (34.80, -8.25, 2.40), (34.60, 0.0, 2.08), 34.0, 3.5, -0.4),
    (1800.0, (34.95, -7.85, 2.38), (34.65, 0.0, 2.08), 35.5, 3.5,  0.3),
    (1830.0, (35.12, -7.65, 2.36), (34.72, 0.0, 2.08), 36.0, 3.6,  0.6),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _eval_knots(knots: tuple[tuple[float, Vec3, Vec3, float, float, float], ...], ff: float) -> tuple[Vec3, Vec3, float, float, float]:
    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0, k1, k2, k3 = knots[max(0, seg - 1)], knots[seg], knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
    loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
    tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 16.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    return loc, tgt, lens, fstop, roll


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `railgun_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 126.0:
        cx = C.lerp(2.45, 2.10, C.smoothstep(1.0, 126.0, ff))
        return ((cx - 1.25, -0.44, 1.65), (cx + 1.25, 0.44, 2.45), (cx, 0.0, 2.05))
    if ff <= 252.0:
        cx = C.lerp(-2.65, -2.78, C.smoothstep(127.0, 252.0, ff))
        return ((cx - 0.56, -0.22, 1.84), (cx + 0.56, 0.22, 2.34), (cx, 0.0, 2.09))
    if ff <= 474.0:
        return ((-3.95, -0.40, -1.85), (-2.35, 0.40, 2.24), (-3.15, 0.0, 0.20))
    if ff <= 664.0:
        return ((-3.22, -0.14, 1.94), (-2.42, 0.14, 2.28), (-2.82, 0.0, 2.11))
    if ff <= 914.0:
        return ((-3.42, -0.18, 1.84), (-2.40, 0.18, 2.28), (-2.91, 0.0, 2.06))
    if ff <= 1122.0:
        return ((-3.36, -0.16, 1.90), (-2.36, 0.16, 2.30), (-2.86, 0.0, 2.10))
    if ff <= 1332.0:
        dx = C.projectile_kinematics(ff)["dart_x"]
        return ((dx - 0.52, -0.18, 1.86), (dx + 0.58, 0.18, 2.34), (dx + 0.03, 0.0, 2.10))
    if ff <= 1746.0:
        dx = C.projectile_kinematics(ff)["dart_x"]
        w = C.smoothstep(1405.0, 1490.0, ff)
        cx = C.lerp(6.20, dx, w)
        return ((cx - 0.90, -0.38, 1.72), (cx + 0.90, 0.38, 2.48), (cx, 0.0, 2.10))
    return ((33.35, -0.85, 1.00), (35.98, 0.85, 3.20), (34.65, 0.0, 2.08))


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    return float(base_fstop if dof["passed"] else max(base_fstop, dof["recommended_fstop"]))


def _pose_beat3b(ff: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Beat 3B (1123..1332) [Angle 5/5]: Low-forward high-speed tracking pan chasing the accelerating dart & amber Lorentz arrows!"""
    dx = C.projectile_kinematics(ff)["dart_x"]
    u = C.smoothstep(1123.0, 1332.0, ff)
    cx = dx - 0.06
    cam_loc: Vec3 = (cx + C.lerp(2.20, 2.05, u), C.lerp(-3.15, -3.30, u), C.lerp(1.88, 1.94, u))
    tgt_loc: Vec3 = (cx, 0.0, 2.10)
    lens = C.lerp(40.0, 37.0, u)
    fstop = C.lerp(3.4, 3.6, u)
    roll = 1.60 - 0.40 * u
    return cam_loc, tgt_loc, lens, fstop, roll


def _pose_beat4a(ff: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Beat 4A (1333..1746): Tight 70mm telephoto muzzle blast -> dynamic hypersonic Mach-7 dart chase across ocean bay!"""
    dx = C.projectile_kinematics(ff)["dart_x"]
    w = C.smoothstep(1405.0, 1490.0, ff)
    u = C.smoothstep(1333.0, 1746.0, ff)
    # 70mm telephoto at f=1380 framing dark bolted muzzle + plasma jet + 4 X-pattern sabot petals + exiting dart, then sleek supersonic chase!
    cam_loc: Vec3 = C.lerp3((9.15, -13.40, 2.26), (dx + C.lerp(2.65, 1.85, u), C.lerp(-9.20, -7.40, u), C.lerp(2.38, 2.24, u)), w)
    tgt_loc: Vec3 = C.lerp3((6.20, 0.0, 2.10), (dx, 0.0, 2.10), w)
    lens = C.lerp(70.0, C.lerp(48.0, 44.0, u), w)
    fstop = 3.8
    roll = -0.55 * math.cos(math.pi * u)
    return cam_loc, tgt_loc, lens, fstop, roll


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 126.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if k[0] <= 126.0), ff)
    elif ff <= 252.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if 127.0 <= k[0] <= 252.0), ff)
    elif ff <= 474.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if 253.0 <= k[0] <= 474.0), ff)
    elif ff <= 664.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if 475.0 <= k[0] <= 664.0), ff)
    elif ff <= 914.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if 665.0 <= k[0] <= 914.0), ff)
    elif ff <= 1122.0:
        loc, tgt, lens, base_f, roll = _eval_knots(tuple(k for k in _SHOT_KNOTS if 915.0 <= k[0] <= 1122.0), ff)
    elif ff <= 1332.0:
        loc, tgt, lens, base_f, roll = _pose_beat3b(ff)
    elif ff <= 1746.0:
        loc, tgt, lens, base_f, roll = _pose_beat4a(ff)
    else:
        loc, tgt, lens, base_f, roll = _eval_knots(_BEAT4B_KNOTS, ff)

    focus_dist = max(0.15, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_f, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis firing/impact shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.028, decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f cut & launch/impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3, dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions and `CONSTANT` on hard cuts."""
    n_fc = n_bez = n_cuts = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        n_fc += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    n_cuts += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    n_bez += 1
            if hasattr(fc, "update"):
                fc.update()
    return n_fc, n_bez, n_cuts


def build_cinema_camera(col: Any) -> Any:
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.38`, 6-blade bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.05, 800.0
    SC.configure_cinema_dof(cam_data, focus_distance=4.0, fstop=3.5, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = MOTION_BLUR_SHUTTER

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: Vec3 | None = None
    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken = (loc[0] + sx, loc[1] + sy, loc[2] + sz)
        prev_euler = SA.orient_camera_look_at(cam_obj, shaken, tgt, roll_deg=pose["roll_deg"], prev_euler=prev_euler)
        cam_data.lens = pose["lens"]
        cam_data.dof.focus_distance = max(0.15, math.dist(shaken, tgt))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
