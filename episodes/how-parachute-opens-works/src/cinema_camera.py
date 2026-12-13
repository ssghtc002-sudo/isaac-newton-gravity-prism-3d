"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-parachute-opens-works` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_chute_scene.py` share exact framing, hard-cut, and
optical thin-lens macro DoF sharpness guarantees across all 8 subshots.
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

import parachute_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]
MOTION_BLUR_SHUTTER = 0.42

# Decaying 3-axis aerodynamic deployment buffet & 20-G opening-shock shake (zero on cuts & endpoints)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("ripcord_pull", C.EV["ripcord_pull"], 16, 0.008, 0.44),
    ("curved_pin_pop", C.EV["curved_pin_pop"] + 2, 16, 0.010, 0.48),
    ("pilot_chute_catch", C.EV["pilot_chute_catch"], 28, 0.016, 0.36),
    ("main_bag_yank", C.EV["main_bag_yank"], 30, 0.020, 0.34),
    ("twenty_g_shock_warn", C.EV["twenty_g_shock_warn"], 26, 0.020, 0.40),
    ("fabric_rip_snap", C.EV["fabric_rip_snap"], 24, 0.022, 0.42),
    ("slider_descent_start", C.EV["slider_descent_start"], 20, 0.011, 0.30),
    ("canopy_bloom_wide", C.EV["canopy_bloom_wide"], 32, 0.016, 0.26),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["ripcord_pull"] - 6, C.EV["ripcord_pull"] + 18),
    (C.EV["curved_pin_pop"] - 4, C.EV["pilot_chute_catch"] + 28),
    (C.EV["main_bag_yank"] - 4, C.EV["main_bag_yank"] + 28),
    (C.EV["twenty_g_shock_warn"] - 4, C.EV["fabric_rip_snap"] + 22),
    (C.EV["bgm_silence_start"] - 2, C.EV["slider_descent_start"] + 24),
    (C.EV["canopy_bloom_wide"] - 4, C.EV["canopy_bloom_wide"] + 30),
)

_SHOT_KNOTS = C.CAM_KNOTS


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` directly from `parachute_contract` SSOT."""
    a0, a1 = C.hero_aabb_at(f)
    ctr = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]), 0.5 * (a0[2] + a1[2]))
    return a0, a1, ctr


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
    """Authoritative 9:16 cinema camera pose from `parachute_contract` SSOT + thin-lens macro f-stop floor."""
    base = C.camera_pose_at(f)
    loc, tgt, lens, base_f, roll = base["loc"], base["tgt"], float(base["lens"]), float(base["fstop"]), float(base["roll_deg"])
    focus_dist = max(0.20, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(f)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_f, a0, a1, loc, tgt, roll)
    return {
        "subshot": base["subshot"], "loc": loc, "tgt": tgt, "lens": lens,
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": roll,
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis deployment/opening-shock shake (strictly zero on cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.022, decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`base_step=4` + 1f cut & deployment event windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4, dense_windows=DENSE_WINDOWS,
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
    cam_data.clip_start, cam_data.clip_end = 0.05, 12000.0
    SC.configure_cinema_dof(cam_data, focus_distance=3.0, fstop=3.5, blades=6, ratio=1.05, rotation_rad=0.26)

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
        cam_data.dof.focus_distance = max(0.20, math.dist(shaken, tgt))
        cam_data.dof.aperture_fstop = pose["fstop"]
        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
