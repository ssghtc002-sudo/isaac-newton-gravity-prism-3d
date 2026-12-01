"""
cinema_camera.py — Pure-Python + Blender 5.3.0 V16 Cinema Camera Choreography (v2.0)
for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Stops a Bullet (Step-by-Step All Layers)"
(60 fps, 2,100 frames, 35.0 s, 9:16 Portrait Native 4K).

100% pure Python at import time (lazy `import bpy` ONLY inside `build_camera`) so
`verify_framing.py` runs in < 0.2 s with ZERO Blender dependency.

Key Guarantees:
  - Drives camera strictly verbatim from `explainer_contract.camera_pose_at(f)` across all 7 beats
    and 2 stages (`f/1.9–2.0` on Beats 1, 2, 3, 7; `f/8.0` on Beats 4–6 so all 6 staggered 3D
    obsidian layer labels stay razor-sharp).
  - Exact sensor match with `explainer_contract.project_world_to_ndc`:
    `sensor_fit = "VERTICAL"`, `sensor_width = C.SENSOR_W_MM` (`36.0 mm`),
    `sensor_height = C.SENSOR_W_MM` (`36.0 mm`), giving `SENSOR_H_EFF_MM = 36.0`,
    `SENSOR_W_EFF_MM = 20.25 mm` at `1080x1920` / `2160x3840` (9:16 portrait).
  - Exact camera local `+Z` roll: applies `Quaternion((0, 0, 1), math.radians(roll_deg))` in
    camera local space after `fwd.to_track_quat("-Z", "Y")`, matching `project_world_to_ndc` to
    machine precision.
  - 6-blade ARRI/Cooke polygonal cinema bokeh via `studio_compositor.configure_cinema_dof`.
  - Dense keyframing around every ballistic impulse shake, Beat 7B whip-pan, and EVERY
    `C.PRE_CUT_FRAMES` boundary (`{270, 570, 810, 1860}` -> both `f_cut` and `f_cut + 1`),
    setting `CONSTANT` interpolation strictly on `C.PRE_CUT_FRAMES` via `C.iter_action_fcurves`
    (Blender 5.3.0 Slotted Actions) so Cycles motion blur NEVER smears across stage jumps!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import TYPE_CHECKING

_EPISODE_SRC = str(Path(__file__).resolve().parent)
if _EPISODE_SRC not in sys.path:
    sys.path.insert(0, _EPISODE_SRC)

import explainer_contract as C  # noqa: E402

if TYPE_CHECKING:
    import bpy  # type: ignore[import-not-found]

# Re-exported SSOT optical & cut constants for pure-Python framing QA
SENSOR_FIT: str = C.SENSOR_FIT
SENSOR_W_MM: float = C.SENSOR_W_MM
SENSOR_H_MM: float = C.SENSOR_W_MM
PRE_CUT_FRAMES: frozenset[int] = C.PRE_CUT_FRAMES
project_world_to_ndc = C.project_world_to_ndc


def camera_pose_at(
    f: float,
    include_shake: bool = True,
) -> tuple[
    tuple[float, float, float],
    tuple[float, float, float],
    float,
    float,
    float,
    float,
]:
    """
    Return `(pos, target, lens_mm, fstop, roll_deg, focus_dist)` verbatim from
    `explainer_contract.camera_pose_at(f, include_shake=include_shake)` across `1..2100`.
    """
    return C.camera_pose_at(float(f), include_shake=include_shake)


def collect_camera_keyframes(total_frames: int = C.TOTAL_FRAMES) -> list[int]:
    """
    Build the deterministic keyframe schedule across `1..total_frames`:
      - Every 4 frames baseline for silky smooth tracking, recoil & 6-layer cutaway glides
      - Every `C.PRE_CUT_FRAMES` boundary (`{270, 570, 810, 1860}`: both `f_cut` and `f_cut + 1`)
      - All `C.EV` milestone frames
      - Dense 1–2 frame windows around all 4 spring-damped impulse shakes (`gun_fire`,
        `vest_hit_9mm`, `layer3_kevlar_hit`, `layer4_uhmwpe_stop`)
      - Dense 2-frame whip-pan lock across Beat 7B (`EV["loop_whip_start"]=2045..2100`)
        for exact 0.0000 mm Frame-1 loop arrival
    """
    kfs: set[int] = set(range(1, total_frames + 1, 4))
    kfs.add(1)
    kfs.add(total_frames)

    # Hard-cut boundaries (both pre-cut frame and immediate post-cut frame)
    for fc_idx in C.PRE_CUT_FRAMES:
        kfs.add(fc_idx)
        kfs.add(fc_idx + 1)

    # All contract event milestones
    for ev_frame in C.EV.values():
        kfs.add(int(ev_frame))

    # Dense impulse-shake windows (strictly inside each shot, matching C._IMPULSE_SHAKES)
    kfs.update(range(C.EV["gun_fire"] - 1, min(270, C.EV["gun_fire"] + 28) + 1, 1))
    kfs.update(range(C.EV["vest_hit_9mm"] - 1, min(810, C.EV["vest_hit_9mm"] + 40) + 1, 1))
    kfs.update(range(C.EV["layer3_kevlar_hit"] - 1, min(1860, C.EV["layer3_kevlar_hit"] + 32) + 1, 2))
    kfs.update(range(C.EV["layer4_uhmwpe_stop"] - 1, min(1860, C.EV["layer4_uhmwpe_stop"] + 24) + 1, 2))

    # Dense Beat 7B whip-pan lock (`f=2045..2100`) for exact seamless Frame-1 loop arrival
    kfs.add(C.EV["loop_whip_start"] - 1)
    kfs.update(range(C.EV["loop_whip_start"], total_frames + 1, 2))

    return sorted(f for f in kfs if 1 <= f <= total_frames)


def build_camera(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> bpy.types.Object:
    """
    Create, configure, and animate the Cycles 9:16 portrait cinema camera strictly from
    `explainer_contract.camera_pose_at(f)`:
      - `sensor_fit = "VERTICAL"`, `sensor_width = C.SENSOR_W_MM`, `sensor_height = C.SENSOR_W_MM`
      - 6-blade ARRI/Cooke polygonal bokeh via `studio_compositor.configure_cinema_dof`
        (`f/1.9–2.0` on Beats 1/2/3/7; `f/8.0` on Beats 4–6 so all 6 3D layer labels stay razor-sharp)
      - Quaternion orientation + exact camera local `+Z` `roll_deg` matching `C.project_world_to_ndc`
      - `CONSTANT` interpolation strictly on `C.PRE_CUT_FRAMES` (`{270, 570, 810, 1860}`)
        via `C.iter_action_fcurves` (Blender 5.3.0 Slotted Actions)
    """
    import bpy  # type: ignore[import-not-found]
    from mathutils import Quaternion, Vector  # type: ignore[import-not-found]

    repo_src = str(Path(__file__).resolve().parents[3] / "src")
    if repo_src not in sys.path:
        sys.path.insert(0, repo_src)
    import studio_compositor  # noqa: E402

    cam_data = bpy.data.cameras.new("CinemaCam_Data")
    cam_data.sensor_fit = C.SENSOR_FIT
    cam_data.sensor_width = float(C.SENSOR_W_MM)
    cam_data.sensor_height = float(C.SENSOR_W_MM)
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1000.0

    _p1, _t1, lens1, fstop1, _r1, fdist1 = camera_pose_at(1.0, include_shake=True)
    cam_data.lens = float(lens1)
    studio_compositor.configure_cinema_dof(
        cam_data,
        focus_distance=float(fdist1),
        fstop=float(fstop1),
        blades=6,
        ratio=1.05,
    )

    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    kfs = collect_camera_keyframes(total_frames)
    prev_q = None

    for f in kfs:
        # Reset quaternion sign continuity cleanly across every hard-cut boundary
        if (f - 1) in C.PRE_CUT_FRAMES:
            prev_q = None

        pos, tgt, lens_mm, fstop, roll_deg, focus_dist = camera_pose_at(float(f), include_shake=True)
        cp = Vector(pos)
        tp = Vector(tgt)
        fwd = tp - cp
        if fwd.length < 1e-6:
            q = Quaternion((1.0, 0.0, 0.0, 0.0))
        else:
            q = fwd.normalized().to_track_quat("-Z", "Y")
            if abs(roll_deg) > 1e-9:
                # Exact local +Z roll matching `explainer_contract.project_world_to_ndc`:
                # local +X (right) rotates toward local +Y (up) by +roll_deg around local +Z (-fwd)
                q = q @ Quaternion((0.0, 0.0, 1.0), math.radians(float(roll_deg)))

        if prev_q is not None and prev_q.dot(q) < 0.0:
            q = -q
        prev_q = q

        cam_obj.location = cp
        cam_obj.rotation_quaternion = q
        cam_data.lens = float(lens_mm)
        cam_data.dof.focus_distance = float(focus_dist)
        cam_data.dof.aperture_fstop = float(fstop)

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_quaternion", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

    # Lock CONSTANT interpolation strictly on every `C.PRE_CUT_FRAMES` keyframe across
    # Blender 5.3.0 Slotted Actions so Cycles motion blur NEVER smears across cuts/stages!
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad is not None and ad.action is not None:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in C.PRE_CUT_FRAMES:
                        kp.interpolation = "CONSTANT"

    return cam_obj
