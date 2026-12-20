"""cinema_camera.py — 9:16 Cinema Camera with 1A->1B Hard Cut (`CONSTANT`), 6-Blade Bokeh & Motion Blur (<= 145 lines)."""
from __future__ import annotations

import math
from pathlib import Path
import sys
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import collide_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp micro-recoil ONLY on dead-center head-on slam & steel tray clank (strictly zero during 300ms silence!)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("impact_slam", C.EV["impact_slam"], 22, 0.0044, 0.36),
    ("tray_impact", C.EV["tray_impact"], 12, 0.0022, 0.34),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 20),
    (74, 86),
    (C.EV["impact_slam"] - 4, C.EV["impact_slam"] + 26),
    (C.EV["cutaway_open_start"], C.EV["cutaway_open_end"] + 4),
    (C.EV["bgm_silence_start"] - 2, C.EV["weld_lock"] + 16),
    (C.EV["cutaway_close_start"], C.EV["cutaway_close_end"] + 4),
    (C.EV["drop_release"] - 2, C.EV["tray_settle"] + 8),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis impact micro-shake at frame `f` (strictly zero at endpoints/cuts/silence)."""
    ff = float(f)
    if ff <= 1.0 or ff >= float(C.TOTAL_FRAMES) or (C.EV["bgm_silence_start"] <= ff <= C.EV["bgm_resume"]):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        ff,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0048,
        decay_k=3.0,
    )


def collect_camera_keyframes() -> list[int]:
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES or (),
        base_step=4,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions and `CONSTANT` strictly on `HARD_CUT_PRE_FRAMES`."""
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
    """Create & bake 9:16 `Cinema_Camera` (6-blade bokeh, real motion blur, clean 1A->1B hard cut)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 120.0
    SC.configure_cinema_dof(cam_data, focus_distance=0.55, fstop=8.0, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.32

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in (C.HARD_CUT_PRE_FRAMES or ())}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if cut_set and (fi - 1) in cut_set:
            prev_euler = None
        pose = C.camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (float(loc[0]) + sx, float(loc[1]) + sy, float(loc[2]) + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj,
            shaken_loc,
            tgt,
            roll_deg=float(pose["roll_deg"]),
            prev_euler=prev_euler,
        )
        cam_data.lens = float(pose["lens"])
        cam_data.dof.focus_distance = max(0.08, math.dist(shaken_loc, tgt))
        cam_data.dof.aperture_fstop = float(pose["fstop"])

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves ({n_bez} BEZIER, {n_cuts} CONSTANT).", flush=True)
    return cam_obj
