"""cinema_camera.py — Continuous 9:16 Slotted-Action Cinema Camera Baker (lazy `import bpy`)."""
from __future__ import annotations

from typing import Any
import nuke_contract as C
from studio_animation import (
    bake_camera_track,
    collect_adaptive_keyframes,
    impact_shake_offset,
    iter_action_fcurves,
    set_fcurve_interp,
)
from studio_compositor import configure_cinema_dof


def build_cinema_camera(col: Any) -> Any:
    """Create & bake continuous 9:16 cinema camera with 6-blade bokeh and spring impact shake."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("CinemaCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = C.SENSOR_H_EFF_MM
    cam_data.sensor_width = C.SENSOR_W_EFF_MM
    cam_data.clip_start = 0.015
    cam_data.clip_end = 1500.0
    configure_cinema_dof(cam_data, focus_distance=5.6, fstop=5.6, blades=6, ratio=1.05)

    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    col.objects.link(cam_obj)

    dense = [(int(f0), int(f0 + dur)) for _, f0, dur, *_ in C.SHAKE_WINDOWS]
    dense.extend([(120, 175), (690, 775), (1440, 1580), (1950, C.TOTAL_FRAMES)])
    kfs = collect_adaptive_keyframes(
        C.TOTAL_FRAMES,
        C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=dense,
    )
    shake = lambda f: impact_shake_offset(f, C.SHAKE_WINDOWS, C.HARD_CUT_PRE_FRAMES, C.TOTAL_FRAMES)
    bake_camera_track(cam_obj, C.camera_pose_at, kfs, C.HARD_CUT_PRE_FRAMES, shake_fn=shake)
    if C.HARD_CUT_PRE_FRAMES:
        set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=C.HARD_CUT_PRE_FRAMES)

    n_fc = sum(
        len(iter_action_fcurves(b.animation_data.action, getattr(b.animation_data, "action_slot", None)))
        for b in (cam_obj, cam_data)
        if b.animation_data and b.animation_data.action
    )
    print(f"[CinemaCam] Baked {len(kfs)} keyframes across {n_fc} Slotted F-curves.", flush=True)
    return cam_obj
