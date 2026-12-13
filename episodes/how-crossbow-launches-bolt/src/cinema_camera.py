"""cinema_camera.py — 9:16 Cinema Camera Rig for `how-crossbow-launches-bolt` (Blender 5.3, <= 350 lines).

Pure-Python `camera_pose_at(f)` & `hero_focus_aabb_at(f)` are zero-`bpy` importable so
`verify_framing.py` and `build_crossbow_scene.py` share exact framing, hard-cut, and
thin-lens macro DoF sharpness guarantees.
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

import crossbow_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import studio_framing_qa as QA  # noqa: E402

Vec3 = tuple[float, float, float]

# Tactile decaying 3-axis latch clack, <1 ms sear drop, limb snap & bullseye *THWACK* shake
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("latch_clack_lock", C.EV["latch_clack_lock"], 10, 0.0011, 0.48),
    ("trigger_sear_drop", C.EV["trigger_sear_drop"], 10, 0.0014, 0.52),
    ("limb_snap_start", C.EV["limb_snap_start"], 26, 0.0072, 0.34),
    ("bolt_muzzle_exit", C.EV["bolt_muzzle_exit"], 18, 0.0046, 0.38),
    ("bolt_doppler_pass", C.EV["bolt_doppler_pass"], 16, 0.0040, 0.36),
    ("target_bullseye_hit", C.EV["target_bullseye_hit"], 28, 0.0115, 0.32),
)

IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["latch_clack_lock"] - 2, C.EV["latch_clack_lock"] + 12),
    (C.EV["trigger_sear_drop"] - 2, C.EV["trigger_sear_drop"] + 14),
    (C.EV["limb_snap_start"] - 2, C.EV["bolt_muzzle_exit"] + 16),
    (C.EV["bolt_doppler_pass"] - 2, C.EV["bolt_doppler_pass"] + 14),
    (C.EV["target_bullseye_hit"] - 2, C.EV["target_bullseye_hit"] + 28),
)


def hero_focus_aabb_at(f: float) -> tuple[Vec3, Vec3, Vec3]:
    """Return active hero `(aabb_min, aabb_max, hero_center)` synced 100% to `crossbow_contract`."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    a0, a1 = C.hero_aabb_at(ff)
    ctr: Vec3 = (0.5 * (a0[0] + a1[0]), 0.5 * (a0[1] + a1[1]), 0.5 * (a0[2] + a1[2]))
    return a0, a1, ctr


def _enforce_macro_fstop(
    focus_dist: float, lens_mm: float, base_fstop: float,
    aabb_min: Vec3, aabb_max: Vec3, cam: Vec3, tgt: Vec3, roll_deg: float,
) -> float:
    """Guarantee optical thin-lens macro DoF sharpness (`coverage >= 0.80`) on every frame."""
    box = QA.check_aabb_8corners(aabb_min, aabb_max, cam, tgt, lens_mm, roll_deg)
    span_m = max(0.02, float(box["depth_span_m"]))
    dof = QA.audit_macro_dof_sharpness(focus_dist, lens_mm, base_fstop, span_m, min_coverage_ratio=0.80)
    if dof["passed"]:
        return float(base_fstop)
    return float(max(base_fstop, dof["recommended_fstop"]))


def camera_pose_at(f: float) -> dict[str, Any]:
    """Authoritative 9:16 cinema camera pose with hard cuts & thin-lens macro f-stop sharpness floor."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    raw = C.camera_pose_at(ff)
    loc: Vec3 = tuple(float(v) for v in raw["loc"])  # type: ignore[assignment]
    tgt: Vec3 = tuple(float(v) for v in raw["tgt"])  # type: ignore[assignment]
    lens = float(raw["lens"])
    base_fstop = float(raw["fstop"])
    roll = float(raw["roll_deg"])

    focus_dist = max(0.12, math.dist(loc, tgt))
    a0, a1, _ = hero_focus_aabb_at(ff)
    fstop = _enforce_macro_fstop(focus_dist, lens, base_fstop, a0, a1, loc, tgt, roll)
    return {
        "subshot": raw["subshot"], "loc": loc, "tgt": tgt, "lens": lens,
        "fstop": float(fstop), "focus_dist": float(focus_dist), "roll_deg": roll,
    }


def shake_offset_at(f: float) -> Vec3:
    """Return decaying 3-axis impact/tactile micro-shake (strictly zero on hard cuts & endpoints)."""
    return SA.impact_shake_offset(
        f, SHAKE_WINDOWS, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES, max_amp_m=0.0115, decay_k=2.6,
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
    """Create and bake 9:16 `Cinema_Camera` (`use_motion_blur=True, shutter=0.40`, 6-blade bokeh)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start, cam_data.clip_end = 0.005, 500.0
    SC.configure_cinema_dof(cam_data, focus_distance=1.50, fstop=4.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.40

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
    print(f"[Cinema_Camera] Baked {len(keyframes)} keys across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT on {sorted(cut_set)}).", flush=True)
    return cam_obj
