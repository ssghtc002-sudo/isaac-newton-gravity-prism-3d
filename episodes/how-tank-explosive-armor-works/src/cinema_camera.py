"""cinema_camera.py — 9:16 Cinema Camera Rig for S2-24 `how-tank-explosive-armor-works` (<= 350 lines).

Pure-Python `camera_pose_at(f)` is zero-`bpy` importable so `verify_framing.py` and
`build_era_scene.py` share identical 9:16 framing, hard cuts, and thin-lens macro DoF sharpness.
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

import era_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Tactile piezo strike, copper spear ignition, RHA breach, ERA counter-detonation & splatter shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("rpg_nose_strike", C.EV["rpg_nose_strike"], 16, 0.0028, 0.44),
    ("copper_spear_fire", C.EV["copper_spear_fire"], 18, 0.0024, 0.40),
    ("ordinary_armor_pierce", C.EV["ordinary_armor_pierce"], 28, 0.0046, 0.36),
    ("outer_plate_pierce", C.EV["outer_plate_pierce"], 16, 0.0022, 0.46),
    ("era_detonate", C.EV["era_detonate"], 58, 0.0135, 0.34),
    ("flyer_plates_launch", C.EV["flyer_plates_launch"], 36, 0.0068, 0.38),
    ("copper_jet_chop", C.EV["copper_jet_chop"], 28, 0.0044, 0.42),
    ("hull_fragment_splatter", C.EV["hull_fragment_splatter"], 24, 0.0048, 0.40),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, C.EV["rpg_nose_strike"] + 18),
    (C.EV["copper_spear_fire"] - 2, C.EV["copper_spear_fire"] + 20),
    (C.EV["ordinary_armor_pierce"] - 2, C.EV["ordinary_armor_pierce"] + 30),
    (C.EV["outer_plate_pierce"] - 2, C.EV["outer_plate_pierce"] + 18),
    (C.EV["era_detonate"] - 2, C.EV["era_detonate"] + 58),
    (C.EV["flyer_plates_launch"] - 2, C.EV["flyer_plates_launch"] + 36),
    (C.EV["copper_jet_chop"] - 2, C.EV["copper_jet_chop"] + 28),
    (C.EV["hull_fragment_splatter"] - 2, C.EV["hull_fragment_splatter"] + 26),
)

# Calibrated 9:16 portrait camera knots sourced directly from SSOT (`era_contract._CAM_KNOTS`)
_CAM_KNOTS: tuple[tuple[float, Vec3, Vec3, float, float, float], ...] = C._CAM_KNOTS


def _catmull(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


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
    """Pure-Python 9:16 Cinema Camera pose synced to `era_contract` beats, hard cuts & macro DoF floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if ff <= 268.0:
        knots = tuple(k for k in _CAM_KNOTS if k[0] <= 268.0)
    elif ff <= 478.0:
        knots = tuple(k for k in _CAM_KNOTS if 269.0 <= k[0] <= 478.0)
    elif ff <= 688.0:
        knots = tuple(k for k in _CAM_KNOTS if 479.0 <= k[0] <= 688.0)
    elif ff <= 900.0:
        knots = tuple(k for k in _CAM_KNOTS if 689.0 <= k[0] <= 900.0)
    elif ff <= 1524.0:
        knots = tuple(k for k in _CAM_KNOTS if 901.0 <= k[0] <= 1524.0)
    else:
        knots = tuple(k for k in _CAM_KNOTS if k[0] >= 1525.0)

    seg = next((i for i in range(len(knots) - 1) if ff <= knots[i + 1][0]), len(knots) - 2)
    k0 = knots[max(0, seg - 1)]
    k1 = knots[seg]
    k2 = knots[seg + 1]
    k3 = knots[min(len(knots) - 1, seg + 2)]
    t = C.clamp((ff - k1[0]) / max(1e-6, k2[0] - k1[0]), 0.0, 1.0)

    loc: Vec3 = (
        _catmull(k0[1][0], k1[1][0], k2[1][0], k3[1][0], t),
        _catmull(k0[1][1], k1[1][1], k2[1][1], k3[1][1], t),
        _catmull(k0[1][2], k1[1][2], k2[1][2], k3[1][2], t),
    )
    tgt: Vec3 = (
        _catmull(k0[2][0], k1[2][0], k2[2][0], k3[2][0], t),
        _catmull(k0[2][1], k1[2][1], k2[2][1], k3[2][1], t),
        _catmull(k0[2][2], k1[2][2], k2[2][2], k3[2][2], t),
    )
    lens = _catmull(k0[3], k1[3], k2[3], k3[3], t)
    base_fstop = C.clamp(_catmull(k0[4], k1[4], k2[4], k3[4], t), 2.0, 16.0)
    roll = _catmull(k0[5], k1[5], k2[5], k3[5], t)

    a0, a1 = C.hero_aabb_at(ff)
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
    """Decaying 3-axis impact & counter-detonation camera shake (strictly 0 on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0120,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Adaptive camera keyframes (`step=3`, cut brackets & 1f impact windows)."""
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
    cam_data.clip_end = 500.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.8, fstop=5.6, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.30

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
