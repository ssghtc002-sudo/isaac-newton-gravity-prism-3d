"""cinema_camera.py — Dynamic 3-Speed 9:16 Automotive Cinema Camera Rig for `how-car-airbag-works` (<= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_airbag_scene.py` share exact 9:16 framing, hard-cut,
and optical thin-lens macro DoF sharpness guarantees.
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

import airbag_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
MOTION_BLUR_SHUTTER = 0.40

SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("bumper_barrier_contact", 38, 44, 0.024, 0.34),
    ("bumper_barrier_impact", C.EV["bumper_barrier_impact"], 36, 0.018, 0.36),
    ("squib_igniter_spark", C.EV["squib_igniter_spark"], 14, 0.0025, 0.46),
    ("cover_seam_pop", C.EV["cover_seam_pop"], 18, 0.014, 0.42),
    ("bag_200mph_blast", C.EV["bag_200mph_blast"], 28, 0.016, 0.34),
    ("dummy_face_cushion", C.EV["dummy_face_cushion"], 22, 0.008, 0.30),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (34, C.EV["bumper_barrier_impact"] + 46),
    (C.EV["mems_sensor_trigger"] - 4, C.EV["mems_sensor_trigger"] + 16),
    (C.EV["squib_igniter_spark"] - 3, C.EV["nitrogen_surge_flash"] + 18),
    (C.EV["cover_seam_pop"] - 4, C.EV["bag_200mph_blast"] + 32),
    (C.EV["dummy_face_cushion"] - 4, C.EV["dummy_face_cushion"] + 24),
)

# Piecewise 9:16 dynamic automotive cinema knots (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg)
# Strictly on -Y looking +Y (180-deg crash-lab axis); 8-corner AABBs clear of subtitles.
_BEAT1_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # B1A (1..180): Dynamic front-3/4 impact showcase -> slow-mo hood/bumper crushing, glass shatter & sparks -> MEMS reveal
    (1.0,   (1.10, -2.44, 0.76), (1.20, 0.0, 0.54), 38.0, 2.4, -0.8),
    (54.0,  (1.02, -2.26, 0.80), (1.24, 0.0, 0.54), 40.0, 2.4,  0.6),
    (96.0,  (1.18, -2.18, 0.90), (1.30, 0.0, 0.56), 41.0, 2.4,  0.4),
    (180.0, (1.40, -1.94, 0.92), (1.36, 0.0, 0.58), 42.0, 2.4,  0.0),
    # B1B (181..396): Dynamic tracking push-through along crumple rail & Yellow SRS Harness -> ECU -> Steering Column!
    (258.0, (1.18, -1.58, 0.78), (1.16, 0.0, 0.60), 50.0, 2.4,  0.4),
    (325.0, (0.74, -1.50, 0.84), (0.72, 0.0, 0.70), 50.0, 2.4,  0.3),
    (396.0, (0.30, -1.36, 0.96), (0.28, 0.0, 0.88), 54.0, 2.4,  0.0),
)

_BEAT2_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # B2 (397..816): Razor-sharp macro cutaway (64-74mm) inside steering hub ('SRS // GOYAL S MO'), pellets, squib & N2 surge
    (397.0, (0.14, -1.04, 1.00), (0.16, 0.0, 0.96), 64.0, 2.4,  0.0),
    (504.0, (0.15, -1.00, 0.99), (0.16, 0.0, 0.96), 68.0, 2.4,  0.3),
    (636.0, (0.17, -0.96, 0.99), (0.17, 0.0, 0.96), 74.0, 2.4,  0.4),
    (714.0, (0.16, -0.98, 0.99), (0.17, 0.0, 0.96), 72.0, 2.4, -0.2),
    (816.0, (0.15, -1.02, 0.99), (0.16, 0.0, 0.96), 66.0, 2.4, -0.2),
)

_BEAT3_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # B3 (817..1230): Tight heroic cabin front-3/4 cutting ~40% dead concrete wall above roof (AABB_Y top ~+0.66, |X| <= 0.84!)
    (817.0,  ( 0.36, -1.84, 1.00), (-0.15, 0.0, 0.81), 37.5, 2.6, -0.5),
    (912.0,  ( 0.24, -1.82, 0.98), (-0.14, 0.0, 0.81), 37.5, 2.6,  0.3),
    (1060.0, ( 0.04, -1.80, 0.95), (-0.13, 0.0, 0.81), 38.0, 2.8,  0.2),
    (1230.0, (-0.08, -1.78, 0.93), (-0.13, 0.0, 0.81), 38.0, 2.8,  0.0),
)

_BEAT4_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # B4 (1231..1680): Tight side-3/4 cabin orbit cutting dead upper concrete wall & framing face cradle, vent jets & draped bag!
    (1231.0, ( 0.14, -1.74, 0.96), (-0.15, 0.0, 0.81), 38.5, 2.6,  0.0),
    (1344.0, (-0.05, -1.72, 0.94), (-0.14, 0.0, 0.81), 38.5, 2.6,  0.3),
    (1480.0, (-0.24, -1.74, 0.92), (-0.12, 0.0, 0.80), 38.5, 2.6,  0.2),
    (1680.0, (-0.34, -1.76, 0.91), (-0.11, 0.0, 0.80), 38.5, 2.6,  0.0),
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
    fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 1.8, 22.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)
    return loc, tgt, lens, fstop, roll


def _beat1_active_point(ff: float) -> Vec3:
    """Active focal hero point along Beat 1: fender/wheel/barrier impact -> exploded engine bay/MEMS -> SRS Harness."""
    st = C.crash_and_mems_state(ff)
    if ff <= 90.0:
        return (1.20 + 0.12 * st["sled_x_m"], 0.0, 0.50)
    if ff <= 180.0:
        u = C.smoothstep(90.0, 180.0, ff)
        return C.lerp3((1.30, 0.0, 0.56), C.MEMS_SENSOR_POS, u)
    return C.harness_point_at(st["pulse_u"])


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `airbag_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    b1_e, b2_e, b3_e = C.HARD_CUT_PRE_FRAMES
    if ff <= float(b1_e):
        if ff <= 180.0:
            cx, _, cz = _beat1_active_point(ff)
            return ((cx - 0.26, -0.22, 0.34), (cx + 0.24, 0.22, 0.84), (cx, 0.0, cz))
        px, _, pz = _beat1_active_point(ff)
        return ((px - 0.16, -0.14, pz - 0.14), (px + 0.16, 0.14, pz + 0.14), (px, 0.0, pz))
    if ff <= float(b2_e):
        return ((0.08, -0.10, 0.87), (0.25, 0.10, 1.07), C.INFLATOR_POS)
    if ff <= float(b3_e):
        return ((-0.46, -0.24, 0.80), (0.20, 0.24, 1.32), (-0.12, 0.0, 1.05))
    return ((-0.44, -0.22, 0.82), (0.16, 0.22, 1.30), (-0.15, 0.0, 1.05))


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    return float(base_fstop if dof["passed"] else max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro DoF floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    b1_e, b2_e, b3_e = C.HARD_CUT_PRE_FRAMES
    if ff <= float(b1_e):
        loc, tgt, lens, base_f, roll = _eval_knots(_BEAT1_KNOTS, ff)
        if ff > 180.0:
            ax, _, az = _beat1_active_point(ff)
            u_trk = C.smoothstep(180.0, 235.0, ff)
            tgt = (C.lerp(tgt[0], ax, u_trk), 0.0, C.lerp(tgt[2], az - 0.015, u_trk))
            loc = (C.lerp(loc[0], ax + 0.04, u_trk), loc[1], C.lerp(loc[2], az + 0.10, u_trk))
    elif ff <= float(b2_e):
        loc, tgt, lens, base_f, roll = _eval_knots(_BEAT2_KNOTS, ff)
    elif ff <= float(b3_e):
        loc, tgt, lens, base_f, roll = _eval_knots(_BEAT3_KNOTS, ff)
    else:
        loc, tgt, lens, base_f, roll = _eval_knots(_BEAT4_KNOTS, ff)

    focus_dist = max(0.15, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_f, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.020, decay_k=2.8,
    )


def collect_camera_keyframes() -> list[int]:
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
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
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True`, 6-blade bokeh, dynamic 3-speed orbit)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.03, 120.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.5, fstop=2.6, blades=6, ratio=1.05, rotation_rad=0.26)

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
