"""
cinema_camera.py — Direct-Baked 9:16 Cinema Camera Rig for `prince-ruperts-drop`.

Zero-`bpy` importable at module load (lazy `import bpy` inside `build_cinema_camera`)
so `verify_framing.py` and pure-Python tools share shake and adaptive keyframe math.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

_EPISODE_SRC = str(Path(__file__).resolve().parent)
if _EPISODE_SRC not in sys.path:
    sys.path.insert(0, _EPISODE_SRC)

import prd_contract as C  # noqa: E402
import studio_animation  # noqa: E402

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

CAMERA_NAME = "PRD_CinemaCam"
SENSOR_FIT = "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.015
CLIP_END_M = 150.0
MAX_SHAKE_AMP_M = 0.0022
SHAKE_DECAY_K = 2.8

EXTRA_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (1140, 1160),  # Pliers snap
    (1340, 1385),  # Head explode climax
    (1715, 1800),  # Seamless whip-pan loop
)


def camera_shake_offset_at(f: float) -> tuple[float, float, float]:
    """Decaying 3-axis micro-shake; exact `(0, 0, 0)` on `f=1`, `f=1800`, and hard cuts."""
    return studio_animation.impact_shake_offset(
        f,
        C.SHAKE_WINDOWS,
        C.HARD_CUT_PRE_FRAMES,
        C.TOTAL_FRAMES,
        max_amp_m=MAX_SHAKE_AMP_M,
        decay_k=SHAKE_DECAY_K,
    )


def collect_camera_keyframes(total_frames: int = C.TOTAL_FRAMES) -> list[int]:
    """Adaptive keyframe list: `step=4` + cut triplets + impact/climax/whip dense windows."""
    dense_windows: list[tuple[int, int]] = [
        (int(f0) - 1, int(f0) + int(dur) + 1)
        for _label, f0, dur, _amp, _freq in C.SHAKE_WINDOWS
    ]
    dense_windows.extend(EXTRA_DENSE_WINDOWS)
    return studio_animation.collect_adaptive_keyframes(
        total_frames=int(total_frames),
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=dense_windows,
    )


def _lock_hard_cut_constant(id_blocks: tuple[Any, ...], cuts: frozenset[int]) -> int:
    """Guarantee `CONSTANT` interpolation on `cuts` via Blender 5.3 Slotted Actions."""
    locked = 0
    for block in id_blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        slot = getattr(ad, "action_slot", None)
        for fc in studio_animation.iter_action_fcurves(ad.action, slot):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cuts:
                    kp.interpolation = "CONSTANT"
                    locked += 1
    return locked


def build_cinema_camera(col: bpy.types.Collection) -> bpy.types.Object:
    """Create `PRD_CinemaCam`, apply 6-blade DoF, and bake direct 9:16 track (lazy `bpy`)."""
    import bpy  # type: ignore[import-not-found]
    import studio_compositor  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new(CAMERA_NAME)
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_height = SENSOR_HEIGHT_MM
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.clip_start = CLIP_START_M
    cam_data.clip_end = CLIP_END_M

    studio_compositor.configure_cinema_dof(
        cam_data,
        focus_distance=0.55,
        fstop=6.3,
        blades=6,
        ratio=1.05,
        rotation_rad=0.26,
    )

    cam_obj = bpy.data.objects.new(CAMERA_NAME, cam_data)
    cam_obj.rotation_mode = "XYZ"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    keyframes = collect_camera_keyframes(C.TOTAL_FRAMES)
    studio_animation.bake_camera_track(
        cam_obj,
        C.camera_pose_at,
        keyframes,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        shake_fn=camera_shake_offset_at,
    )
    _lock_hard_cut_constant(
        (cam_obj, cam_data, getattr(cam_data, "dof", None)),
        C.HARD_CUT_PRE_FRAMES,
    )
    return cam_obj
