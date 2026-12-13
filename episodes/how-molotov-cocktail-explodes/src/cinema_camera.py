"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-molotov-cocktail-explodes` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_molotov_scene.py` share exact framing, hard-cut, and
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

import molotov_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Decaying 3-axis tactile toss kick, glass smash, flash pop & fireball rumble shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("bottle_toss", C.EV["bottle_toss"], 14, 0.0022, 0.36),
    ("glass_shatter", C.EV["glass_shatter"], 26, 0.0085, 0.34),
    ("wick_vapor_touch", C.EV["wick_vapor_touch"], 16, 0.0042, 0.42),
    ("fireball_ignite", C.EV["fireball_ignite"], 48, 0.0145, 0.28),
    ("wall_gel_burn", C.EV["wall_gel_burn"], 36, 0.0065, 0.24),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["cutaway_open"] - 4, C.EV["cutaway_open"] + 16),
    (C.EV["cutaway_close"] - 4, C.EV["bottle_toss"] + 46),
    (C.EV["glass_shatter"] - 2, C.EV["glass_shatter"] + 28),
    (C.EV["wick_vapor_touch"] - 2, C.EV["fireball_ignite"] + 48),
)

# Piecewise knots (frame, cam_loc, target_loc, lens_mm, base_fstop, roll_deg) — strictly -Y looking +Y
_SHOT_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = (
    # Beat 1 (1..828): Establishing (82mm) -> Full Cutaway (78mm @ f=300) -> Bottleneck/Wick Macro (92mm @ f=620) -> Pullback (72mm @ 828)
    (1.0,    ( 0.04, -1.66, 1.505), ( 0.00, 0.0, 1.495), 82.0, 2.8, -0.4),
    (120.0,  (-0.02, -1.66, 1.508), ( 0.00, 0.0, 1.496), 81.5, 3.0, -0.1),
    (194.0,  (-0.06, -1.72, 1.512), ( 0.00, 0.0, 1.498), 80.0, 3.2,  0.2),
    (300.0,  (-0.14, -1.84, 1.515), ( 0.00, 0.0, 1.500), 78.0, 3.6,  0.6),
    (540.0,  (-0.06, -1.82, 1.518), ( 0.00, 0.0, 1.502), 78.0, 3.6,  0.2),
    (595.0,  ( 0.11, -1.06, 1.648), ( 0.00, 0.0, 1.635), 88.0, 5.6, -0.6),
    (620.0,  ( 0.14, -1.02, 1.652), ( 0.00, 0.0, 1.638), 88.0, 5.6, -0.8),
    (725.0,  ( 0.12, -1.06, 1.646), ( 0.00, 0.0, 1.634), 86.0, 5.6, -0.5),
    (828.0,  ( 0.08, -1.86, 1.495), ( 0.04, 0.0, 1.478), 72.0, 3.4,  0.0),
    # Shot 2B–2C (874..1323): Closer 1/50x shatter (f=960) -> aerosol vapor cloud & tumbling wick (f=1215)
    (874.0,  ( 5.42, -3.55, 1.54), ( 5.88, 0.0, 1.48), 58.0, 3.4,  0.4),
    (960.0,  ( 5.46, -3.65, 1.52), ( 5.86, 0.0, 1.47), 60.0, 3.4,  0.6),
    (1157.0, ( 5.06, -5.05, 1.58), ( 5.62, 0.0, 1.58), 50.0, 3.4,  0.3),
    (1323.0, ( 4.86, -5.35, 1.58), ( 5.58, 0.0, 1.60), 46.0, 3.6,  0.0),
    # Shot 3A–3B (1324..1560): Incandescent vapor flash -> grounded roaring wall/asphalt inferno + unclipped stencil
    (1324.0, ( 4.78, -5.45, 1.54), ( 5.52, 0.0, 1.50), 46.0, 3.6,  0.2),
    (1409.0, ( 4.10, -6.25, 1.48), ( 5.42, 0.0, 1.42), 42.0, 3.8, -0.3),
    (1485.0, ( 3.45, -7.35, 1.44), ( 5.34, 0.0, 1.38), 38.0, 4.0, -0.2),
    (1560.0, ( 3.10, -7.95, 1.46), ( 5.26, 0.0, 1.40), 36.0, 4.2,  0.0),
)


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `molotov_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 194.0:
        return ((-0.055, -0.048, 1.35), (0.055, 0.048, 1.66), (0.00, 0.0, 1.50))
    if ff <= 540.0:
        return ((-0.052, -0.046, 1.32), (0.052, 0.046, 1.76), (0.00, 0.0, 1.54))
    if ff <= 760.0:
        return ((-0.032, -0.028, 1.56), (0.032, 0.028, 1.75), (0.00, 0.0, 1.65))
    if ff <= 828.0:
        return ((-0.052, -0.046, 1.34), (0.052, 0.046, 1.70), (0.00, 0.0, 1.51))
    if ff <= 873.0:
        p = C.bottle_center_at(ff)
        return (
            (p[0] - 0.18, -0.07, p[2] - 0.14),
            (p[0] + 0.11, 0.07, p[2] + 0.18),
            (p[0] - 0.035, 0.0, p[2] + 0.02),
        )
    if ff <= 1323.0:
        r = max(0.28, C.shatter_and_vapor_cloud_state(ff)["vapor_r_m"] * 0.58)
        a0 = (5.68 - r, -r * 0.55, 1.44 - r * 0.60)
        a1 = (6.20, r * 0.55, 1.44 + r * 0.66)
        return (a0, a1, (0.5 * (a0[0] + a1[0]), 0.0, 1.46))
    fb = C.fireball_and_wall_burn_state(ff)
    r = max(0.42, fb["fireball_r_m"] * 0.85)
    cz = 0.85 + fb["rise_z_m"] * 0.45
    a0 = (max(4.15, 5.88 - r), -r * 0.65, max(0.05, cz - r * 0.65))
    a1 = (6.20, r * 0.65, min(1.68, cz + r * 0.72))
    return (a0, a1, (0.5 * (a0[0] + a1[0]), 0.0, cz))


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee thin-lens DoF sharpness (`coverage >= 0.80`) on every shot & macro cutaway."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    if dof["passed"]:
        return float(base_fstop)
    return float(max(base_fstop, dof["recommended_fstop"]))


def _pose_toss_track(f: float) -> tuple[Vec3, Vec3, float, float, float]:
    """Shot 2A (829..873): Tighter 72mm 1:1 velocity-matched track (bottle+flame fills 36-42% height, centered cleanly!)."""
    u_seg = C.clamp((f - 829.0) / (874.0 - 829.0), 0.0, 1.0)
    p = C.bottle_center_at(f)
    u_end = C.smoothstep(866.0, 874.0, f)
    tgt_x = C.lerp(p[0] - 0.09, 5.90, u_end * 0.45)
    tgt_z = C.lerp(p[2] + 0.02, 1.48, u_end * 0.55)
    cam_x = C.lerp(p[0] - 0.12, 5.46, u_end * 0.70)
    cam_y = C.lerp(-2.06, -2.90, u_end)
    cam_z = C.lerp(p[2] + 0.04, 1.54, u_end * 0.55)
    lens = C.lerp(72.0, 60.0, u_end)
    fstop = 4.4
    roll = C.lerp(-0.8, 0.4, u_seg)
    return (cam_x, cam_y, cam_z), (tgt_x, 0.0, tgt_z), lens, fstop, roll


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if 829.0 <= ff <= 873.0:
        loc, tgt, lens, base_fstop, roll = _pose_toss_track(ff)
    else:
        if ff <= 828.0:
            knots = tuple(k for k in _SHOT_KNOTS if k[0] <= 828.0)
        elif ff <= 1323.0:
            knots = tuple(k for k in _SHOT_KNOTS if 874.0 <= k[0] <= 1323.0)
        else:
            knots = tuple(k for k in _SHOT_KNOTS if k[0] >= 1324.0)
        seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
        k0, k1 = knots[max(0, seg - 1)], knots[seg]
        k2, k3 = knots[seg + 1], knots[min(len(knots) - 1, seg + 2)]
        t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)
        loc = tuple(_catmull(k0[1][j], k1[1][j], k2[1][j], k3[1][j], t) for j in range(3))
        tgt = tuple(_catmull(k0[2][j], k1[2][j], k2[2][j], k3[2][j], t) for j in range(3))
        lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
        base_fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 11.0)
        roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    focus_dist = max(0.12, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_fstop, a0, a1, loc, tgt, roll)
    ss = next((name for name, f0, f1 in C.SUBSHOTS if f0 <= ff <= f1), C.SUBSHOTS[0][0])
    return {
        "subshot": ss, "loc": loc, "tgt": tgt, "lens": float(lens),
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": float(roll),
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis impact/tactile micro-shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.015, decay_k=2.5,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=3` + 1f cut & impact windows)."""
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
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.52`, 6-blade bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.005, 400.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.5, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.54
        for f_sh, sh_val in ((1, 0.54), (828, 0.54), (829, 0.38), (873, 0.38), (874, 0.54), (C.TOTAL_FRAMES, 0.54)):
            scene.render.motion_blur_shutter = sh_val
            scene.render.keyframe_insert("motion_blur_shutter", frame=f_sh)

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
        cam_data.dof.focus_distance = max(0.10, math.dist(shaken, tgt))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    if scene is not None:
        SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))
    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
