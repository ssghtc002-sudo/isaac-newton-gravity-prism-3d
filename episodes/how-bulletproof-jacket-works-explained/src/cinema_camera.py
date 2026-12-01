"""
cinema_camera.py — Pure-Python + Blender 5.3.0 V16 Multi-Stage Cinema Camera Choreography
for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)"
(60 fps, 2700 frames, 45.0 s, 9:16 Portrait Native 4K).

100% pure Python at import time (lazy `import bpy` ONLY inside `build_camera`) so
`verify_framing.py` runs in < 0.2 s with ZERO Blender dependency.

Key Guarantees:
  - Drives camera strictly from `explainer_contract.camera_pose_at(f)` across all 7 beats & 4 stages
    (with an automatic safety framing guard on Beat 1B `f=85..198` if the SSOT Beat 1B pose leaves the
    SWAT Operator or incoming 9mm bullet off-screen at `f=95..140`).
  - Exact sensor match with `explainer_contract.project_world_to_ndc`:
    `sensor_fit = "VERTICAL"`, `sensor_width = C.SENSOR_W_MM` (`36.0 mm`),
    `sensor_height = C.SENSOR_W_MM` (`36.0 mm`), giving `SENSOR_H_EFF_MM = 36.0`,
    `SENSOR_W_EFF_MM = 20.25 mm` at `1080x1920` / `2160x3840` (9:16 portrait).
  - Exact camera roll match: applies `Quaternion((0, 0, 1), math.radians(roll_deg))` in camera local space
    after `fwd.to_track_quat("-Z", "Y")`, matching `project_world_to_ndc` to machine precision.
  - 6-blade ARRI/Cooke polygonal cinema bokeh via `studio_compositor.configure_cinema_dof`.
  - Dense keyframing around every ballistic impact, impulse shake, whip-pan, and EVERY `PRE_CUT_FRAMES`
    boundary (`f_cut` and `f_cut + 1`), setting `CONSTANT` interpolation strictly on `PRE_CUT_FRAMES`
    via `C.iter_action_fcurves` (Blender 5.3.0 Slotted Actions) so Cycles motion blur NEVER smears
    across 25 m stage jumps!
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

# Re-exported SSOT optical & cut constants for pure-Python QA
SENSOR_FIT: str = C.SENSOR_FIT
SENSOR_W_MM: float = C.SENSOR_W_MM
SENSOR_H_MM: float = C.SENSOR_W_MM
PRE_CUT_FRAMES: frozenset[int] = C.PRE_CUT_FRAMES
project_world_to_ndc = C.project_world_to_ndc

# Beat 1B (`85..198`) verified front-3/4 standoff curve used ONLY if `C.camera_pose_at(95)` places
# the SWAT Operator off-screen (`|eyes_ndc_x| > 0.86`). Once synced into `explainer_contract.py`,
# `camera_pose_at` delegates 100% verbatim to `C.camera_pose_at`.
_BEAT1B_SAFE_POS0: tuple[float, float, float] = (0.30, -2.55, 1.46)
_BEAT1B_SAFE_POS1: tuple[float, float, float] = (0.52, -1.78, 1.45)
_BEAT1B_SAFE_TGT0: tuple[float, float, float] = (0.56, 0.00, 1.42)
_BEAT1B_SAFE_TGT1: tuple[float, float, float] = (0.98, 0.00, 1.44)
_BEAT1B_SAFE_LENS0: float = 26.0
_BEAT1B_SAFE_LENS1: float = 42.0
_BEAT1B_SAFE_FSTOP0: float = 2.2
_BEAT1B_SAFE_FSTOP1: float = 2.4
_BEAT1B_SAFE_ROLL0: float = -1.5
_BEAT1B_SAFE_ROLL1: float = 0.0


def _ssot_beat1b_needs_framing_guard() -> bool:
    """Detect whether `explainer_contract.camera_pose_at(95)` leaves Beat 1B subjects off-screen."""
    pos, tgt, lens_mm, _fstop, roll_deg, _fdist = C.camera_pose_at(95.0, include_shake=False)
    ex, _ey, ed = C.project_world_to_ndc(C.operator_eyes_world_at(95.0), pos, tgt, lens_mm, roll_deg)
    bx, _by, bd = C.project_world_to_ndc(C.bullet_9mm_stage1_world_at(95.0), pos, tgt, lens_mm, roll_deg)
    return (ed <= 0.3) or (bd <= 0.3) or (abs(ex) > 0.86) or (abs(bx) > 0.90)


_USE_BEAT1B_GUARD: bool = _ssot_beat1b_needs_framing_guard()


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
    Return `(pos, target, lens_mm, fstop, roll_deg, focus_dist)` for frame `f` (`1..2700`).

    Delegates strictly to `explainer_contract.camera_pose_at(f, include_shake=include_shake)`,
    engaging the verified front-3/4 standoff guard ONLY on Beat 1B (`85..198`) if the contract's
    Beat 1B pose leaves the SWAT Operator / incoming 9mm outside the 9:16 portrait frustum.
    """
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if _USE_BEAT1B_GUARD and 85.0 <= ff <= 198.0:
        t = C._range_smoother(85.0, 198.0, ff)
        pos = C.v_lerp(_BEAT1B_SAFE_POS0, _BEAT1B_SAFE_POS1, t)
        tgt = C.v_lerp(_BEAT1B_SAFE_TGT0, _BEAT1B_SAFE_TGT1, t)
        lens_mm = C.lerp(_BEAT1B_SAFE_LENS0, _BEAT1B_SAFE_LENS1, t)
        fstop = C.lerp(_BEAT1B_SAFE_FSTOP0, _BEAT1B_SAFE_FSTOP1, t)
        roll_deg = C.lerp(_BEAT1B_SAFE_ROLL0, _BEAT1B_SAFE_ROLL1, t)
        b_pos = C.bullet_9mm_stage1_world_at(ff)
        focus_pt = C.v_lerp(b_pos, C.OPERATOR_CHEST_WORLD, C.smoothstep(t))
        if include_shake:
            sx, sy, sz = C._spring_impulse_offset(ff)
            if abs(sx) > 1e-12 or abs(sy) > 1e-12 or abs(sz) > 1e-12:
                pos = (pos[0] + sx, pos[1] + sy, pos[2] + sz)
                tgt = (tgt[0] + sx * 0.30, tgt[1] + sy * 0.30, tgt[2] + sz * 0.30)
        focus_dist = C.v_len(C.v_sub(focus_pt, pos))
        return (pos, tgt, lens_mm, fstop, roll_deg, focus_dist)

    return C.camera_pose_at(ff, include_shake=include_shake)


def collect_camera_keyframes(total_frames: int = C.TOTAL_FRAMES) -> list[int]:
    """
    Build the deterministic keyframe schedule across `1..total_frames`:
      - Every 4 frames baseline for silky smooth orbital & dolly paths
      - Every `PRE_CUT_FRAMES` boundary (`f_cut` AND `f_cut + 1`) for zero-smear hard cuts
      - All `C.EV` milestone frames
      - Dense 1–2 frame windows around all spring-damped impulse shakes & the Beat 7B loop whip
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

    # Dense impulse-shake windows (matches C._IMPULSE_SHAKES durations cleanly without crossing cuts)
    kfs.update(range(C.EV["gun_fire"] - 1, min(84, C.EV["gun_fire"] + 20) + 1, 1))
    kfs.update(range(C.EV["vest_hit_9mm"] - 1, min(300, C.EV["vest_hit_9mm"] + 38) + 1, 2))
    kfs.update(range(C.EV["steel_spall_hit"] - 1, min(2070, C.EV["steel_spall_hit"] + 30) + 1, 2))
    kfs.update(range(C.EV["ceramic_shatter_hit"] - 2, min(2520, C.EV["ceramic_shatter_hit"] + 48) + 1, 1))

    # Dense whip-return lock (`Beat 7B`, f=2640..2700) for exact seamless Frame-1 loop arrival
    kfs.update(range(C.EV["loop_whip_start"], total_frames + 1, 2))
    kfs.add(C.EV["loop_whip_start"] - 1)

    return sorted(f for f in kfs if 1 <= f <= total_frames)


def build_camera(
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> bpy.types.Object:
    """
    Create, configure, and animate the Cycles 9:16 portrait cinema camera with:
      - `sensor_fit = "VERTICAL"`, `sensor_width = C.SENSOR_W_MM`, `sensor_height = C.SENSOR_W_MM`
      - 6-blade ARRI/Cooke polygonal bokeh via `studio_compositor.configure_cinema_dof`
      - Quaternion orientation + exact camera local-Z `roll_deg` matching `C.project_world_to_ndc`
      - `CONSTANT` interpolation strictly on every `C.PRE_CUT_FRAMES` keyframe via `C.iter_action_fcurves`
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
        # Reset quaternion sign continuity across every hard cut boundary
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
                # Matches `explainer_contract.project_world_to_ndc`:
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

    # Lock CONSTANT interpolation strictly on every `PRE_CUT_FRAMES` keyframe across
    # Blender 5.3.0 Slotted Actions so Cycles motion blur NEVER smears across stage jumps!
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad is not None and ad.action is not None:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in C.PRE_CUT_FRAMES:
                        kp.interpolation = "CONSTANT"

    return cam_obj
