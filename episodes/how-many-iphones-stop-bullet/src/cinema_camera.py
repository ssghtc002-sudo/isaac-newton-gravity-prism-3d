"""cinema_camera.py — 4-Shot 9:16 Clinical Ballistic Macro Cinema Camera (`how-many-iphones-stop-bullet`, <= 165 lines)."""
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

import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Crisp micro-recoil impulses synced to bullet strikes, dead stop & thermal burst (strictly zero at cuts/endpoints)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("phone1_impact", C.EV["phone1_impact"], 18, 0.0038, 0.34),
    ("phone1_shatter", C.EV["phone1_shatter"], 16, 0.0024, 0.30),
    ("phone2_impact", C.EV["phone2_impact"], 14, 0.0022, 0.30),
    ("phone3_impact", C.EV["phone3_impact"], 14, 0.0018, 0.28),
    ("phone3_batt_punch", C.EV["phone3_batt_punch"], 14, 0.0018, 0.28),
    ("phone4_impact", C.EV["phone4_impact"], 14, 0.0018, 0.28),
    ("phone5_impact", C.EV["phone5_impact"], 16, 0.0022, 0.30),
    ("bullet_dead_stop", C.EV["bullet_dead_stop"], 20, 0.0034, 0.32),
    ("smoke_burst", C.EV["smoke_burst"], 18, 0.0022, 0.26),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1, 42),
    (74, 84),
    (C.EV["phone1_shatter"] - 2, C.EV["phone1_shatter"] + 16),
    (C.EV["phone2_impact"] - 2, C.EV["phone2_impact"] + 14),
    (242, 254),
    (C.EV["phone3_impact"] - 2, C.EV["phone3_impact"] + 14),
    (C.EV["phone4_impact"] - 2, C.EV["phone4_impact"] + 14),
    (C.EV["phone5_impact"] - 2, C.EV["bullet_dead_stop"] + 22),
    (860, 872),
    (C.EV["smoke_burst"] - 2, C.EV["smoke_burst"] + 18),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis impact micro-shake at frame `f` (strictly zero at endpoints and hard cuts)."""
    if float(f) <= 1.0 or float(f) >= float(C.TOTAL_FRAMES):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0042,
        decay_k=2.9,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=3` smooth motion + 1f impact & hard-cut windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Actions; `CONSTANT` on hard-cut pre-frames."""
    fcurve_count = 0
    bezier_keys = 0
    cut_keys = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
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
    """Create & bake 9:16 Ballistic Tech Lab `Cinema_Camera` (6-blade bokeh, motion blur, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 150.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=1.25,
        fstop=2.8,
        blades=6,
        ratio=1.04,
        rotation_rad=0.22,
    )

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.55

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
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
        focus_dist = max(0.05, math.dist(shaken_loc, tgt))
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
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys).",
        flush=True,
    )
    return cam_obj
