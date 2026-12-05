"""cinema_camera.py — 9:16 Vertical Cinema Camera + 6-Blade DoF + Impact Recoil Shake for `car-airbag`."""
from __future__ import annotations

import bpy  # type: ignore[import-not-found]
import car_airbag_contract as C
import studio_animation
import studio_compositor


def build_cinema_camera(col: bpy.types.Collection) -> bpy.types.Object:
    """Create & bake the 9:16 portrait camera with CONSTANT hard cuts, 6-blade DoF, and impact shake."""
    cam_data = bpy.data.cameras.new("Airbag_CinemaCam")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = C.SENSOR_H_EFF_MM
    cam_data.clip_start = 0.02
    cam_data.clip_end = 250.0
    studio_compositor.configure_cinema_dof(cam_data, fstop=5.6, blades=6)

    cam_obj = bpy.data.objects.new("Airbag_CinemaCam", cam_data)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    impact_frames = [
        C.EV["bumper_impact"],
        C.EV["pretensioner_fire"],
        C.EV["squib_spark"],
        C.EV["climax_peak"],
        C.EV["no_vent_hit"],
        C.EV["rewind_flash"],
    ]
    kfs = studio_animation.collect_adaptive_keyframes(
        C.TOTAL_FRAMES,
        C.HARD_CUT_PRE_FRAMES,
        base_step=5,
        dense_windows=[(max(1, f - 10), min(C.TOTAL_FRAMES, f + 14)) for f in impact_frames],
    )
    def _shake(f: float) -> tuple[float, float, float]:
        sx = sy = sz = 0.0
        for _, f0, dur, amp, freq in C.SHAKE_WINDOWS:
            dx, dy, dz = studio_animation.impact_shake_offset(f, f0, dur, amp, freq)
            sx += dx; sy += dy; sz += dz
        return (sx, sy, sz)

    studio_animation.bake_camera_track(
        cam_obj,
        C.camera_pose_at,
        kfs,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        shake_fn=_shake,
    )
    for owner in (cam_obj, cam_data):
        if owner.animation_data and owner.animation_data.action:
            for fc in studio_animation.iter_action_fcurves(owner.animation_data.action, owner.animation_data.action_slot):
                for kp in fc.keyframe_points:
                    if int(round(kp.co[0])) in C.HARD_CUT_PRE_FRAMES:
                        kp.interpolation = "CONSTANT"
    return cam_obj
