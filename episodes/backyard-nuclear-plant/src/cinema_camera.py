"""
cinema_camera.py — 9:16 Portrait Cinema Camera & 6-Blade Bokeh Rig (Blender 5.3.0)
driven 100% by `nuclear_contract.camera_pose_at(frame)`.
"""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import nuclear_contract as C
import studio_compositor  # type: ignore[import-not-found]


def build_cinema_camera(col: Any) -> Any:
    """Create the animated 9:16 portrait camera + target Empty with exact DOF focus tracking."""
    cam_data = bpy.data.cameras.new("CinemaCam_Nuclear")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.08
    cam_data.clip_end = 400.0
    studio_compositor.configure_cinema_dof(
        cam_data,
        focus_distance=8.0,
        fstop=2.8,
        blades=6,
        ratio=1.05,
        rotation_rad=0.26,
    )

    cam_obj = bpy.data.objects.new("CinemaCam_Nuclear", cam_data)
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    tgt_empty = bpy.data.objects.new("CinemaCam_Target", None)
    tgt_empty.empty_display_type = "PLAIN_AXES"
    tgt_empty.empty_display_size = 0.3
    col.objects.link(tgt_empty)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = tgt_empty
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Sample keyframes densely on beat boundaries & dome slam impact, step=5 elsewhere
    beat_edges: set[int] = {1, C.TOTAL_FRAMES}
    for b_start, b_end in C.BEATS.values():
        beat_edges.add(b_start)
        beat_edges.add(b_end)
        if b_start > 1:
            beat_edges.add(b_start - 1)
    # Dense frames across dome-slam micro-shake
    for f in range(C.EV["dome_slam"] - 1, C.EV["dome_slam"] + 22):
        beat_edges.add(f)

    sample_frames = sorted(set(range(1, C.TOTAL_FRAMES + 1, 5)) | beat_edges)

    for f in sample_frames:
        pose = C.camera_pose_at(f)
        cam_obj.location = Vector(pose["loc"])
        cam_obj.keyframe_insert("location", frame=f)

        tgt_empty.location = Vector(pose["target"])
        tgt_empty.keyframe_insert("location", frame=f)

        cam_data.lens = float(pose["lens_mm"])
        cam_data.keyframe_insert("lens", frame=f)

        cam_data.dof.aperture_fstop = float(pose["fstop"])
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

        cam_data.dof.focus_distance = float(pose["focus_dist"])
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    # Set CONSTANT interpolation across hard beat cuts so cuts are razor-sharp (zero 1-frame smear!)
    hard_cut_frames = {
        C.BEATS["B1B_TWO_LOOPS"][0] - 1,
        C.BEATS["B1C_DOME_SEAL"][0] - 1,
        C.BEATS["B2_CHERENKOV"][0] - 1,
        C.BEATS["B3A_TOWER_STEAM"][0] - 1,
        C.BEATS["B3B_GNOME_PELLET"][0] - 1,
        C.BEATS["B4_TOWN_GRID"][0] - 1,
    }

    def _iter_fcurves(act: Any) -> list[Any]:
        if act is None:
            return []
        if hasattr(act, "fcurves") and len(act.fcurves) > 0:
            return list(act.fcurves)
        out = []
        for layer in getattr(act, "layers", []):
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    out.extend(list(getattr(bag, "fcurves", [])))
        return out

    for datablock in (cam_obj, tgt_empty, cam_data):
        ad = getattr(datablock, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        for fc in _iter_fcurves(ad.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in hard_cut_frames:
                    kp.interpolation = "CONSTANT"

    return cam_obj
