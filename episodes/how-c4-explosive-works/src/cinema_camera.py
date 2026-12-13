"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-c4-explosive-works` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_c4_scene.py` share exact framing, hard-cut, and
optical thin-lens macro DoF sharpness guarantees across all 4 demolition beats.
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

import c4_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Decaying 3-axis tactile hammer thud, blasting-cap pop, 8,092 m/s shock, detonation & I-beam shear shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("hammer_impact", C.EV["hammer_impact"], 26, 0.0110, 0.42),
    ("cap_insert_click", C.EV["cap_insert_click"], 10, 0.0014, 0.42),
    ("blasting_cap_spark", C.EV["blasting_cap_spark"], 14, 0.0024, 0.45),
    ("shockwave_launch", C.EV["shockwave_launch"], 26, 0.0046, 0.38),
    ("shockwave_8092_rip", C.EV["shockwave_8092_rip"], 24, 0.0040, 0.35),
    ("c4_detonation_boom", C.EV["c4_detonation_boom"], 78, 0.0360, 0.28),
    ("steel_beam_shear", C.EV["steel_beam_shear"], 66, 0.0220, 0.24),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["torch_ignite"] - 4, C.EV["torch_ignite"] + 12),
    (C.EV["hammer_impact"] - 4, C.EV["hammer_impact"] + 24),
    (C.EV["cutaway_open"] - 2, C.EV["cutaway_open"] + 26),
    (C.EV["cap_insert_click"] - 4, C.EV["cap_insert_click"] + 12),
    (C.EV["blasting_cap_spark"] - 2, C.EV["shockwave_launch"] + 28),
    (C.EV["cutaway_close"] - 6, C.EV["c4_detonation_boom"] + 54),
    (C.EV["steel_beam_shear"] - 4, C.EV["steel_beam_shear"] + 36),
)

# Piecewise 9:16 knots sourced directly from c4_contract._CAM_KNOTS (100% SSOT)
_SHOT_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = C._CAM_KNOTS


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `c4_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    a0, a1 = C.hero_aabb_at(ff)
    if ff <= 222.0:
        ctr: Vec3 = (0.008, 0.0, 0.965)
    elif ff <= 440.0:
        ctr = (0.035, 0.0, 1.020)
    elif ff <= 688.0:
        ctr = (0.064, 0.0, 0.945)
    elif ff <= 1344.0:
        ctr = (0.072, 0.0, 0.945)
    else:
        ctr = (0.0, 0.20, 0.5 * (a0[2] + a1[2]))
    return (a0, a1, ctr)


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


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 222.0:
        knots = tuple(k for k in _SHOT_KNOTS if k[0] <= 222.0)
    elif ff <= 440.0:
        knots = tuple(k for k in _SHOT_KNOTS if 223.0 <= k[0] <= 440.0)
    elif ff <= 688.0:
        knots = tuple(k for k in _SHOT_KNOTS if 441.0 <= k[0] <= 688.0)
    elif ff <= 1344.0:
        knots = tuple(k for k in _SHOT_KNOTS if 689.0 <= k[0] <= 1344.0)
    else:
        knots = tuple(k for k in _SHOT_KNOTS if k[0] >= 1345.0)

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
    """Return decaying 3-axis impact/blast micro-shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.018, decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=4` + 1f cut & impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=IMPACT_DENSE_WINDOWS,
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
    cam_data.clip_start, cam_data.clip_end = 0.005, 450.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.3, fstop=3.2, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.60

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

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
