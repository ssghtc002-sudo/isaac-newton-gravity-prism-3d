"""
cinema_camera.py — Direct-Baked 9:16 Cinema Camera Rig for `tattoo-macrophage-war`.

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

import tmw_contract as C  # noqa: E402
import studio_animation  # noqa: E402

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

CAMERA_NAME = "TMW_CinemaCam"
SENSOR_FIT = "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.015
CLIP_END_M = 150.0
MAX_SHAKE_AMP_M = 0.0024
SHAKE_DECAY_K = 2.7

EXTRA_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["needle_deep_peak"] - 8, C.EV["needle_deep_peak"] + 26),  # Needle punch peak
    (C.EV["m1_burst_release"] - 6, C.EV["m1_burst_release"] + 24),  # M1 burst & M2 lunge
    (C.EV["laser_fire"] - 8, C.EV["ink_shatter"] + 46),             # Picosecond laser & shatter
    (C.EV["loop_whip_start"], C.TOTAL_FRAMES),                      # Seamless loop tail
)


# ── V3 framing overrides (bounded by hard cuts 450|600 and 1530|1716 → zero continuity impact) ──
_BASE_POSE_AT = getattr(C, "_TMW_BASE_POSE_AT", C.camera_pose_at)
C._TMW_BASE_POSE_AT = _BASE_POSE_AT

# 2B: tighter (0.76 → 0.56 m), lower (8.5° → 5.0°), aim raised 3 cm and swing trimmed (16/-14 → 11/-11), f/8 → f/10 for macro DoF
# so the 4-layer slab's bottom edge + grey pedestal + teal backdrop fall outside the 9:16 frame.
SHOT_2B = {"center": (0.0, -0.11, 0.165), "radius": 0.56, "az0": 11.0, "az1": -11.0, "elev": 5.0, "lens": 44.0, "fstop": 10.0}
FINALE_PUSH = 0.80  # 6A lymphatic finale: camera 20% closer to its tracking target (same lens/target).


def camera_pose_at(f: float) -> tuple[Any, ...]:
    """Contract pose with V3 2B / 6A framing overrides (identical elsewhere, loop untouched)."""
    fi = min(max(float(f), 1.0), float(C.TOTAL_FRAMES))
    lo2b, hi2b = C.SUBSHOTS["2B"]
    if lo2b <= fi <= hi2b:
        s = SHOT_2B
        return C.shot_cutaway_orbit(
            s["center"], s["radius"], s["az0"], s["az1"], s["elev"], s["lens"], s["fstop"], (fi - lo2b) / float(hi2b - lo2b),
        )
    pose = _BASE_POSE_AT(fi)
    lo6a, hi6a = C.SUBSHOTS["6A"]
    if lo6a <= fi <= hi6a:
        cam, tgt, lens, fstop, _fd, roll = pose
        cam = tuple(t + (c - t) * FINALE_PUSH for c, t in zip(cam, tgt))
        dist = sum((c - t) ** 2 for c, t in zip(cam, tgt)) ** 0.5
        return (cam, tuple(tgt), lens, fstop, dist, roll)
    return pose


C.camera_pose_at = camera_pose_at  # single source for verify_framing / bake / QA tools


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
    """Adaptive keyframe list: `step=4` + cut triplets + impact/climax/loop dense windows."""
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
    """Guarantee `CONSTANT` interpolation ONLY on `cuts` via Blender 5.3 Slotted Actions."""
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
    """Create `TMW_CinemaCam`, apply 6-blade DoF, and bake direct 9:16 track (lazy `bpy`)."""
    import bpy  # type: ignore[import-not-found]
    import studio_compositor  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new(CAMERA_NAME)
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_height = SENSOR_HEIGHT_MM
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.clip_start = CLIP_START_M
    cam_data.clip_end = CLIP_END_M

    pose1 = C.camera_pose_at(1.0)
    studio_compositor.configure_cinema_dof(
        cam_data,
        focus_distance=float(pose1[4]),
        fstop=float(pose1[3]),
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
        camera_pose_at,
        keyframes,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        shake_fn=camera_shake_offset_at,
    )
    _lock_hard_cut_constant(
        (cam_obj, cam_data, getattr(cam_data, "dof", None)),
        C.HARD_CUT_PRE_FRAMES,
    )
    return cam_obj
