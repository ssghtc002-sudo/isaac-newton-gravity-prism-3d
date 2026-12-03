"""
camera_rig.py — Blender Camera Rig Builder & Keyframe Baker (`Vest_CinemaCam`)
Episode: `how-bulletproof-vest-works` V5 30s Cinema Master (30.0s, 1800 frames @ 60fps)

Separated from `cinema_camera.py` so pure-Python camera pose math stays lightweight and
zero-`bpy` at import time while `build_cinema_camera` builds the full 6-blade DoF rig in Blender.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import vest_contract as C  # noqa: E402


def _iter_action_fcurves(action: Any) -> list[Any]:
    if action is None:
        return []
    out: list[Any] = []
    for lyr in getattr(action, "layers", []) or []:
        for st in getattr(lyr, "strips", []) or []:
            for bag in getattr(st, "channelbags", []) or []:
                out.extend(list(getattr(bag, "fcurves", []) or []))
    if not out and hasattr(action, "fcurves"):
        out.extend(list(action.fcurves))
    return out


def _unwrap_euler(
    prev: tuple[float, float, float], cur: tuple[float, float, float]
) -> tuple[float, float, float]:
    res = []
    for p, c in zip(prev, cur):
        while c - p > math.pi:
            c -= 2.0 * math.pi
        while c - p < -math.pi:
            c += 2.0 * math.pi
        res.append(c)
    return (res[0], res[1], res[2])


def build_cinema_camera() -> Any:
    """Create & animate `Vest_CinemaCam` in Blender with 6-blade DoF, view-axis Dutch roll, and CONSTANT hard cuts."""
    import bpy  # noqa: PLC0415
    from mathutils import Euler, Quaternion, Vector  # noqa: PLC0415

    import cinema_camera as CAM  # noqa: PLC0415

    cam_data = bpy.data.cameras.new(CAM.CAMERA_NAME)
    cam_data.sensor_fit = CAM.SENSOR_FIT
    cam_data.sensor_width = CAM.SENSOR_WIDTH_MM
    cam_data.sensor_height = CAM.SENSOR_HEIGHT_MM
    cam_data.clip_start = CAM.CLIP_START_M
    cam_data.clip_end = CAM.CLIP_END_M
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_blades = 6
    cam_data.dof.aperture_ratio = 1.0

    cam_obj = bpy.data.objects.new(CAM.CAMERA_NAME, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.rotation_mode = "XYZ"

    # Build dense smooth keyframe schedule (step=4 base + step=2 chase/whip/gap-sweep + exact cuts + QA + shake windows)
    kf_set = set(range(1, C.TOTAL_FRAMES + 1, 4))
    kf_set.update({1, C.TOTAL_FRAMES})
    kf_set.update(C.QA_KEY_FRAMES)
    for fc in CAM.HARD_CUT_PRE_FRAMES:
        kf_set.update({fc - 1, fc, fc + 1})
    kf_set.update(range(30, 50))          # Gunshot recoil shake window
    kf_set.update(range(55, 239, 2))      # Whip-swoop & Bullet-Tail Chase Cam (tight 2f tracking!)
    kf_set.update(range(251, 282))        # Direct vest impact shake & roll-jolt window
    kf_set.update(range(625, 662, 2))     # Beat 4 curved-panel rim sweep
    kf_set.update(range(820, 855, 2))     # Beat 4B L4 pre-approach glide
    kf_set.update(range(855, 955, 3))     # Beat 4C 32-deg mushroom orbital push-in
    kf_set.update(range(1270, 1300))      # Beat 6 defender vest punch shake window
    kf_set.update(range(1445, 1622, 2))   # Beat 6B/6C grab push-in & flick widen-arc
    kf_set.update(range(1622, 1801, 3))   # Beat 6C heroic close-up push-in finale
    kf_set.update({1480, 1590, 1620, 1765, 1785})
    frames = sorted(f for f in kf_set if 1 <= f <= C.TOTAL_FRAMES)

    prev_eul: tuple[float, float, float] | None = None
    cut_pre_set = set(CAM.HARD_CUT_PRE_FRAMES)

    for f in frames:
        pose = CAM.camera_pose_at(float(f))
        p_vec = Vector(pose["pos"])
        t_vec = Vector(pose["target"])
        direction = (t_vec - p_vec).normalized()
        roll_rad = math.radians(float(pose.get("roll_deg", 0.0)))
        quat = direction.to_track_quat("-Z", "Y") @ Quaternion((0.0, 0.0, 1.0), roll_rad)
        eul = quat.to_euler("XYZ")
        cur_tuple = (eul.x, eul.y, eul.z)
        if prev_eul is not None and (f - 1) not in cut_pre_set:
            cur_tuple = _unwrap_euler(prev_eul, cur_tuple)
        prev_eul = cur_tuple

        cam_obj.location = p_vec
        cam_obj.rotation_euler = Euler(cur_tuple, "XYZ")
        cam_data.lens = float(pose["lens_mm"])
        cam_data.dof.aperture_fstop = float(pose["fstop"])
        cam_data.dof.focus_distance = float(pose["focus_dist"])

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_euler", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    # Set CONSTANT interpolation on every hard-cut pre-frame (zero motion-blur smearing!)
    for datablock in (cam_obj, cam_data):
        if datablock.animation_data and datablock.animation_data.action:
            for fc in _iter_action_fcurves(datablock.animation_data.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in cut_pre_set:
                        kp.interpolation = "CONSTANT"

    print(
        f"[Camera] Built '{CAM.CAMERA_NAME}' V5 "
        f"({len(frames)} keyframes, 6-blade DoF, Dutch roll, {len(cut_pre_set)} hard cuts)"
    )
    return cam_obj
