"""
cinema_camera.py — V17 9:16 Portrait Cinema Camera & 6-Blade Bokeh Rig (Blender 5.3.0)
for `bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet"
(60 fps, 2,280 frames, 38.0 s, 9:16 Portrait Native 4K).

Pure-Python at import time (lazy `import bpy` ONLY inside `build_cinema_camera`) so
`verify_framing.py` can inspect keyframe schedules & impact shake with zero Blender dependency.

Key Guarantees:
  - Camera `BPJ_CinemaCam`: `sensor_fit = "VERTICAL"`, `sensor_width = 36.0`,
    `sensor_height = 36.0`, `clip_start = 0.02`, `clip_end = 250.0`.
  - 6-blade ARRI/Cooke polygonal cinema bokeh via `studio_compositor.configure_cinema_dof`
    (with safe fallback if `studio_compositor` is unavailable).
  - Keyframes `location`, `rotation_euler` (with continuous Euler unwrapping so whip-pans
    never flip `±360°`), `data.lens`, `data.dof.aperture_fstop`, and `data.dof.focus_distance`
    strictly from `bpj_contract.camera_pose_at(f)` at `step=4` + exact `1f` cut boundaries
    around every `f_cut in C.HARD_CUT_PRE_FRAMES` and `f_cut + 1`, plus `1, TOTAL_FRAMES`.
  - Sets `CONSTANT` interpolation on keyframes at `f in C.HARD_CUT_PRE_FRAMES` using
    Blender 5.3 Slotted-Action-safe `iter_action_fcurves()` so Cycles motion blur NEVER
    smears across hard cuts.
  - Adds subtle micro-handheld impact camera shake (`±2.5 mm` decaying sinusoid) right on:
      * `EV["ak47_fire"]..+14`
      * `EV["ceramic_shatter"]..+14`
      * `EV["backface_punch"]..+16`
      * `EV["payoff_cut"]..+18`
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, TYPE_CHECKING

_EPISODE_SRC = str(Path(__file__).resolve().parent)
if _EPISODE_SRC not in sys.path:
    sys.path.insert(0, _EPISODE_SRC)

import bpj_contract as C  # noqa: E402

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

# ── Camera Constants ──
CAMERA_NAME = "BPJ_CinemaCam"
SENSOR_FIT = C.SENSOR_FIT  # "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.02
CLIP_END_M = 250.0

# Subtle micro-handheld impact camera shake windows (`±2.5 mm` decaying sinusoid):
# (label, start_frame, duration_frames, amplitude_m, cycles_per_frame)
IMPACT_SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("ak47_fire", C.EV["ak47_fire"], 14, 0.0025, 0.29),
    ("ceramic_shatter", C.EV["ceramic_shatter"], 14, 0.0023, 0.31),
    ("backface_punch", C.EV["backface_punch"], 16, 0.0025, 0.25),
    ("payoff_cut", C.EV["payoff_cut"], 18, 0.0024, 0.24),
)


def iter_action_fcurves(action: Any) -> list[Any]:
    """Return all F-curves from a Blender 5.3 Slotted Action or legacy Blender 4.x Action."""
    if action is None:
        return []
    fcurves: list[Any] = []
    seen: set[int] = set()

    # Blender 5.x Slotted Actions: action.layers -> strip.channelbags -> bag.fcurves
    for layer in getattr(action, "layers", []) or []:
        for strip in getattr(layer, "strips", []) or []:
            for bag in getattr(strip, "channelbags", []) or []:
                for fc in getattr(bag, "fcurves", []) or []:
                    fid = id(fc)
                    if fid not in seen:
                        seen.add(fid)
                        fcurves.append(fc)

    # Legacy fallback (Blender <= 4.x or unslotted Action)
    if not fcurves and hasattr(action, "fcurves"):
        for fc in action.fcurves:
            fid = id(fc)
            if fid not in seen:
                seen.add(fid)
                fcurves.append(fc)

    return fcurves


def camera_shake_offset_at(f: float) -> tuple[float, float, float]:
    """
    Compute subtle micro-handheld impact camera shake offset `(dx, dy, dz)` in meters
    (bounded within `±2.5 mm` decaying sinusoid) on the 4 ballistic/trauma impact windows.
    Always returns exact `(0.0, 0.0, 0.0)` at `f=1`, `f=TOTAL_FRAMES`, and every
    `f in C.HARD_CUT_PRE_FRAMES`.
    """
    fi = int(round(f))
    if fi <= 1 or fi >= C.TOTAL_FRAMES or fi in C.HARD_CUT_PRE_FRAMES:
        return (0.0, 0.0, 0.0)

    sx = 0.0
    sy = 0.0
    sz = 0.0
    for _label, f0, dur, amp_m, freq_cpf in IMPACT_SHAKE_WINDOWS:
        if f0 <= f <= (f0 + dur):
            dt = float(f) - float(f0)
            u = dt / float(dur)
            # Smooth exponential decay tapered cleanly to exact 0.0 at window end
            env = math.exp(-2.8 * u) * (1.0 - u)
            sx += amp_m * env * math.sin(2.0 * math.pi * freq_cpf * dt + 0.65)
            sz += amp_m * env * math.sin(2.0 * math.pi * (freq_cpf * 1.29) * dt + 1.95)
            sy += (0.32 * amp_m) * env * math.sin(2.0 * math.pi * (freq_cpf * 0.87) * dt + 2.55)

    # Hard safety clamp to ±2.5 mm per axis
    limit = 0.0025
    sx = max(-limit, min(limit, sx))
    sy = max(-limit, min(limit, sy))
    sz = max(-limit, min(limit, sz))
    return (sx, sy, sz)


def _unwrap_angle(angle: float, ref: float) -> float:
    """Wrap `angle` into the nearest `2π` branch of `ref` to prevent `±360°` Euler flips."""
    diff = (angle - ref + math.pi) % (2.0 * math.pi) - math.pi
    return ref + diff


def _unwrap_euler_xyz(
    euler_xyz: tuple[float, float, float],
    prev_xyz: tuple[float, float, float] | None,
) -> tuple[float, float, float]:
    """Continuously unwrap `(rx, ry, rz)` Euler radians against `prev_xyz`."""
    if prev_xyz is None:
        return euler_xyz
    return (
        _unwrap_angle(euler_xyz[0], prev_xyz[0]),
        _unwrap_angle(euler_xyz[1], prev_xyz[1]),
        _unwrap_angle(euler_xyz[2], prev_xyz[2]),
    )


def collect_camera_keyframes(total_frames: int = C.TOTAL_FRAMES) -> list[int]:
    """
    Build deterministic keyframe list across `1..total_frames`:
      - Baseline `step=4`
      - Exact `1f` boundaries around every `f_cut in C.HARD_CUT_PRE_FRAMES` (`f_cut` and `f_cut + 1`)
      - Endpoints `1` and `total_frames`
      - Dense `1f` sampling across all 4 impact camera shake windows
      - Dense `2f` sampling across Beat 6B whip-pan (`loop_whip_start..total_frames`)
    """
    kfs: set[int] = set(range(1, total_frames + 1, 4))
    kfs.add(1)
    kfs.add(total_frames)

    # Exact 1-frame boundaries around every hard cut
    for f_cut in C.HARD_CUT_PRE_FRAMES:
        if f_cut > 1:
            kfs.add(f_cut - 1)
        kfs.add(f_cut)
        if f_cut + 1 <= total_frames:
            kfs.add(f_cut + 1)

    # Dense 1-frame sampling across every impact micro-shake window
    for _label, f0, dur, _amp, _freq in IMPACT_SHAKE_WINDOWS:
        for f in range(max(1, f0 - 1), min(total_frames, f0 + dur + 1) + 1):
            kfs.add(f)

    # Dense 2-frame sampling across Beat 6B whip-pan for smooth loop lock
    whip_start = C.EV["loop_whip_start"]
    if whip_start > 1:
        kfs.add(whip_start - 1)
    kfs.update(range(whip_start, total_frames + 1, 2))

    return sorted(f for f in kfs if 1 <= f <= total_frames)


def build_cinema_camera(col: bpy.types.Collection) -> bpy.types.Object:
    """
    Create, configure, and animate `BPJ_CinemaCam` strictly from `bpj_contract.camera_pose_at(f)`
    with 6-blade cinema DOF, continuous Euler unwrapping, impact micro-shake, and `CONSTANT`
    hard-cut interpolation via Blender 5.3 Slotted-Action-safe `iter_action_fcurves()`.
    """
    import bpy  # type: ignore[import-not-found]
    from mathutils import Euler, Vector  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new(CAMERA_NAME)
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_width = float(SENSOR_WIDTH_MM)
    cam_data.sensor_height = float(SENSOR_HEIGHT_MM)
    cam_data.clip_start = float(CLIP_START_M)
    cam_data.clip_end = float(CLIP_END_M)

    # Configure 6-blade polygonal cinema bokeh via studio_compositor (with safe fallback)
    try:
        repo_src = str(Path(__file__).resolve().parents[3] / "src")
        if repo_src not in sys.path:
            sys.path.insert(0, repo_src)
        import studio_compositor  # type: ignore[import-not-found]

        studio_compositor.configure_cinema_dof(cam_data, fstop=2.0, blades=6)
    except Exception:  # noqa: BLE001
        cam_data.dof.use_dof = True
        cam_data.dof.aperture_fstop = 2.0
        cam_data.dof.aperture_blades = 6
        cam_data.dof.aperture_ratio = 1.05
        cam_data.dof.aperture_rotation = 0.26

    cam_obj = bpy.data.objects.new(CAMERA_NAME, cam_data)
    cam_obj.rotation_mode = "XYZ"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    keyframes = collect_camera_keyframes(C.TOTAL_FRAMES)
    prev_euler: tuple[float, float, float] | None = None

    for f in keyframes:
        # Reset Euler unwrap cleanly across hard cuts so post-cut shots start on canonical branch
        if (f - 1) in C.HARD_CUT_PRE_FRAMES:
            prev_euler = None

        cam_pos, look_tgt, lens_mm, fstop, focus_dist = C.camera_pose_at(float(f))
        sx, sy, sz = camera_shake_offset_at(float(f))

        cam_vec = Vector((cam_pos[0] + sx, cam_pos[1] + sy, cam_pos[2] + sz))
        tgt_vec = Vector(look_tgt)
        direction = tgt_vec - cam_vec

        if direction.length > 1e-6:
            raw_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")
            raw_tuple = (float(raw_euler.x), float(raw_euler.y), float(raw_euler.z))
        else:
            raw_tuple = (math.pi * 0.5, 0.0, 0.0)

        unwrapped = _unwrap_euler_xyz(raw_tuple, prev_euler)
        prev_euler = unwrapped

        cam_obj.location = cam_vec
        cam_obj.rotation_euler = Euler(unwrapped, "XYZ")
        cam_data.lens = float(lens_mm)
        cam_data.dof.aperture_fstop = float(fstop)
        cam_data.dof.focus_distance = float(focus_dist)

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_euler", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    # Set CONSTANT interpolation strictly on hard-cut pre-frames so Cycles motion blur
    # NEVER smears across stage or camera cuts!
    for anim_owner in (cam_obj, cam_data):
        ad = getattr(anim_owner, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        for fc in iter_action_fcurves(ad.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in C.HARD_CUT_PRE_FRAMES:
                    kp.interpolation = "CONSTANT"

    return cam_obj
