"""cinema_camera.py — 9:16 Cinema Camera Rig for S2-23 `how-bunker-buster-bomb-works` (<= 350 lines).

Pure-Python `camera_pose_at(f)` and `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_bunker_scene.py` share identical 9:16 framing, hard cuts,
and optical thin-lens macro DoF sharpness.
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

import bunker_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Tactile surface blast, concrete punch, rebar snap, floor punches & subterranean collapse shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("normal_roof_explode", C.EV["normal_roof_explode"], 32, 0.0220, 0.34),
    ("concrete_impact", C.EV["concrete_impact"], 36, 0.0145, 0.42),
    ("rebar_snap_crunch", C.EV["rebar_snap_crunch"], 28, 0.0110, 0.45),
    ("floor_1_ping", C.EV["floor_1_ping"] - 10, 22, 0.0120, 0.38),
    ("floor_2_ping", C.EV["floor_2_ping"] - 10, 24, 0.0135, 0.38),
    ("floor_3_ping", C.EV["floor_3_ping"] - 10, 24, 0.0140, 0.38),
    ("vault_detonation", C.EV["vault_detonation"], 72, 0.0850, 0.32),
    ("wall_shock_bounce", C.EV["wall_shock_bounce"], 54, 0.0520, 0.36),
    ("bunker_collapse", C.EV["bunker_collapse"], 120, 0.0640, 0.28),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["normal_roof_explode"] - 2, C.EV["normal_roof_explode"] + 34),
    (C.EV["concrete_impact"] - 2, C.EV["concrete_impact"] + 38),
    (C.EV["rebar_snap_crunch"] - 2, C.EV["rebar_snap_crunch"] + 30),
    (C.EV["floor_1_ping"] - 12, C.EV["floor_1_ping"] + 16),
    (C.EV["floor_2_ping"] - 12, C.EV["floor_2_ping"] + 16),
    (C.EV["floor_3_ping"] - 12, C.EV["floor_3_ping"] + 16),
    (C.EV["vault_detonation"] - 2, C.EV["vault_detonation"] + 74),
    (C.EV["wall_shock_bounce"] - 2, C.EV["wall_shock_bounce"] + 56),
    (C.EV["bunker_collapse"] - 2, min(C.TOTAL_FRAMES, C.EV["bunker_collapse"] + 120)),
)


def _lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def _lerp_aabb(a: tuple[Vec3, Vec3], b: tuple[Vec3, Vec3], t: float) -> tuple[Vec3, Vec3]:
    return (_lerp3(a[0], b[0], t), _lerp3(a[1], b[1], t))


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3]:
    """Active 3D hero focus AABB synced to `bunker_contract` kinematics for 8-corner 9:16 QA."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 210.0:
        return ((-4.30, -1.20, 0.00), (0.30, 1.20, 4.10))

    z_n = float(C.gbu28_penetrator_state(ff)["nose_pos"][2])
    z_fuze = z_n + float(C.TAIL_FUZE_LOCAL_Z)

    if ff <= 648.0:
        a_1b = ((-0.60, -0.32, z_n - 0.05), (0.60, 0.32, z_n + 3.88))
        a_2a = ((-0.74, -0.28, z_n - 0.28), (0.74, 0.28, z_n + 1.58))
        return _lerp_aabb(a_1b, a_2a, C.smoothstep(392.0, 442.0, ff))

    if ff <= 1649.0:
        a_tail = ((-0.26, -0.22, z_fuze - 0.40), (0.26, 0.22, z_fuze + 0.40))
        a_full = ((-1.45, -0.35, z_n - 0.25), (1.45, 0.35, z_n + 3.88))
        a_arm = ((-0.74, -0.28, z_n + 0.85), (0.74, 0.28, z_n + 3.88))
        if ff <= 1068.0:
            return _lerp_aabb(a_tail, a_full, C.smoothstep(846.0, 968.0, ff))
        if ff <= 1560.0:
            return a_full
        return _lerp_aabb(a_full, a_arm, C.smoothstep(1560.0, 1605.0, ff))

    return ((-5.50, -0.60, -18.50), (5.50, 1.60, -5.80))


def _raw_pose_at(ff: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Compute `(cam_loc, tgt_loc, lens_mm, base_fstop, roll_deg)` strictly -Y looking +Y."""
    # Shot 1A (1..210): Sunlit desert bunker roof apron — Mk-82 drops & explodes harmlessly on surface
    if ff <= 210.0:
        if ff <= 148.0:
            u = C.smoothstep(1.0, 148.0, ff)
            loc = _lerp3((-1.90, -16.40, 4.70), (-1.95, -14.80, 4.10), u)
            tgt = _lerp3((-2.00, 0.00, 1.85), (-2.05, 0.00, 1.78), u)
            return loc, tgt, C.lerp(48.0, 50.0, u), C.lerp(3.2, 2.8, u), C.lerp(0.0, -0.6, u)
        u = C.smoothstep(148.0, 210.0, ff)
        loc = _lerp3((-1.95, -14.80, 4.10), (-1.75, -15.40, 4.30), u)
        tgt = _lerp3((-2.05, 0.00, 1.78), (-2.00, 0.00, 1.82), u)
        return loc, tgt, C.lerp(50.0, 49.0, u), C.lerp(2.8, 3.0, u), C.lerp(-0.6, 0.0, u)

    z_n = float(C.gbu28_penetrator_state(ff)["nose_pos"][2])
    z_fuze = z_n + float(C.TAIL_FUZE_LOCAL_Z)

    # Shot 1B-2A (211..648): Off-axis 3/4 GBU-28 dive (full tail fins inside NDC Y<=0.72) -> concrete/rebar punch
    if ff <= 648.0:
        u_dive = C.smoothstep(211.0, 318.0, ff)
        u_punch = C.smoothstep(392.0, 465.0, ff)
        u_deep = C.smoothstep(465.0, 648.0, ff)
        cam_x = C.lerp(C.lerp(-0.92, -0.82, u_dive), 0.18 + 0.04 * math.sin(u_deep * math.pi), u_punch)
        cam_y = C.lerp(C.lerp(-9.40, -9.15, u_dive), C.lerp(-5.45, -5.35, u_deep), u_punch)
        tgt_dz = C.lerp(1.62, 0.48, u_punch)
        cam_dz = tgt_dz + C.lerp(0.24, 0.16, u_punch)
        lens = C.lerp(C.lerp(42.0, 43.0, u_dive), C.lerp(54.0, 56.0, u_deep), u_punch)
        fstop = C.lerp(3.0, 2.8, u_punch)
        roll = C.lerp(1.0, 0.35, u_dive) * (1.0 - u_punch) + C.lerp(-0.6, 0.0, u_deep) * u_punch
        return (cam_x, cam_y, z_n + cam_dz), (0.0, 0.0, z_n + tgt_dz), lens, fstop, roll

    # Shot 3A-4A (649..1649): Continuous macro HTVSF tail bay -> Floor 1/2/3 void count -> deep vault amber trigger
    if ff <= 1649.0:
        u_3a = C.smoothstep(649.0, 846.0, ff)
        u_3b = C.smoothstep(846.0, 968.0, ff)
        u_3c = C.smoothstep(1068.0, 1560.0, ff)
        u_4a = C.smoothstep(1560.0, 1605.0, ff)
        u_seal = C.smoothstep(1605.0, 1649.0, ff)

        if ff <= 1068.0:
            cam_x = C.lerp(0.14, 0.22, u_3b)
            cam_y = C.lerp(C.lerp(-2.82, -2.86, u_3a), -10.80, u_3b)
            tgt_z = C.lerp(z_fuze - 0.07, z_n + 1.52, u_3b)
            cam_z = tgt_z + C.lerp(0.06, 0.24, u_3b)
            lens = C.lerp(C.lerp(60.0, 58.0, u_3a), 45.0, u_3b)
            fstop = C.lerp(2.8, 3.4, u_3b)
            roll = C.lerp(0.5, -0.2, u_3b)
            return (cam_x, cam_y, cam_z), (0.0, 0.0, tgt_z), lens, fstop, roll

        if ff <= 1560.0:
            cam_x = C.lerp(0.22, 0.18, u_3c)
            cam_y = C.lerp(-10.80, -11.40, u_3c)
            tgt_z = z_n + 1.52
            cam_z = tgt_z + 0.22
            lens = C.lerp(45.0, 44.0, u_3c)
            fstop = C.lerp(3.4, 3.6, u_3c)
            roll = C.lerp(-0.2, 0.3, u_3c)
            return (cam_x, cam_y, cam_z), (0.0, 0.0, tgt_z), lens, fstop, roll

        cam_x = C.lerp(0.18, 0.14, u_4a) * (1.0 - 0.35 * u_seal)
        cam_y = C.lerp(-11.40, C.lerp(-8.40, -8.00, u_seal), u_4a)
        tgt_z = C.lerp(z_n + 1.52, z_n + 2.12, u_4a)
        cam_z = tgt_z + C.lerp(0.22, 0.14, u_4a)
        lens = C.lerp(44.0, C.lerp(46.0, 47.0, u_seal), u_4a)
        fstop = C.lerp(3.6, 3.2, u_4a)
        roll = C.lerp(0.3, 0.0, u_4a)
        return (cam_x, cam_y, cam_z), (0.0, 0.0, tgt_z), lens, fstop, roll

    # Shot 4B (1650..2040): Tighter wide cutaway aimed 1.6-1.7m higher (crops dead bottom bedrock, frames full collapse)
    if ff <= 1850.0:
        u = C.smoothstep(1650.0, 1850.0, ff)
        loc = _lerp3((0.0, -25.80, -10.80), (0.0, -26.80, -9.80), u)
        tgt = _lerp3((0.0, 0.00, -11.50), (0.0, 0.00, -11.00), u)
        return loc, tgt, C.lerp(32.5, 31.5, u), C.lerp(4.0, 4.4, u), C.lerp(0.0, -0.7, u)
    u = C.smoothstep(1850.0, 2040.0, ff)
    loc = _lerp3((0.0, -26.80, -9.80), (0.0, -27.40, -9.10), u)
    tgt = _lerp3((0.0, 0.00, -11.00), (0.0, 0.00, -10.60), u)
    return loc, tgt, C.lerp(31.5, 31.0, u), C.lerp(4.4, 4.8, u), C.lerp(-0.7, 0.0, u)


def _enforce_macro_fstop(
    focus_dist: float,
    lens_mm: float,
    base_fstop: float,
    aabb_min: Vec3,
    aabb_max: Vec3,
    cam: Vec3,
    tgt: Vec3,
    roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    if dof["passed"]:
        return float(base_fstop)
    return float(max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Pure-Python 9:16 Cinema Camera pose synced to `bunker_contract` beats, cuts & macro DoF floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    loc, tgt, lens, base_fstop, roll = _raw_pose_at(ff)
    a0, a1 = hero_focus_aabb_at(ff)
    focus_dist = max(0.15, math.dist(loc, tgt))
    fstop = _enforce_macro_fstop(focus_dist, lens, base_fstop, a0, a1, loc, tgt, roll)
    subshot = next((nm for nm, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": subshot,
        "loc": loc,
        "tgt": tgt,
        "lens": lens,
        "fstop": fstop,
        "focus_dist": focus_dist,
        "roll_deg": roll,
    }


def shake_offset_at(f: float) -> Vec3:
    """Decaying 3-axis impact & vault-detonation shake (strictly 0 on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0880,
        decay_k=2.4,
    )


def collect_camera_keyframes() -> list[int]:
    """Adaptive camera keyframes (`step=3`, cut brackets & 1f impact/detonation windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Set `BEZIER` (`AUTO_CLAMPED`) on Blender 5.3 Slotted F-curves and `CONSTANT` strictly on cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if cut_frames and int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    cut_keys += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 `Cinema_Camera` driven by `camera_pose_at` + 6-blade DoF + `shutter=0.38`."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.02
    cam_data.clip_end = 600.0
    SC.configure_cinema_dof(cam_data, focus_distance=5.0, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.38

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: Vec3 | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=float(pose["roll_deg"]), prev_euler=prev_euler,
        )
        focus_dist = max(0.15, math.dist(shaken_loc, tgt))
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = focus_dist
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
