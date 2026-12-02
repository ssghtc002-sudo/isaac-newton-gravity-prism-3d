"""
cinema_camera.py — Clean @zackdfilms 9:16 Portrait Camera Choreography
Episode: `how-bulletproof-vest-works` (35.0s, 2100 frames @ 60fps)

Pure-Python at import time (lazy `import bpy` inside `build_cinema_camera`) so
`verify_framing.py` can run full mathematical projection checks in <0.1s!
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

CAMERA_NAME = "Vest_CinemaCam"
SENSOR_FIT = "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.015
CLIP_END_M = 200.0

# Hard-cut boundary pre-frames (set CONSTANT interpolation so Cycles motion blur never smears cuts!)
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (72, 192, 270, 510, 780, 1080, 1200, 1560)


def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _camera_shake_at(f: float) -> tuple[float, float, float]:
    """Subtle realistic recoil shake ONLY on gunshot (f=42..56) and Beat 6 vest punch (f=1572..1588)."""
    dx = dy = dz = 0.0
    for f0, dur, amp, freq in (
        (C.EV["gunshot"], 14, 0.0028, 0.31),
        (C.EV["defender_punch"], 16, 0.0032, 0.26),
    ):
        dt = f - f0
        if 0.0 <= dt <= dur:
            env = math.exp(-3.4 * dt / dur)
            dx += amp * env * math.sin(2.0 * math.pi * freq * dt)
            dz += amp * env * math.cos(2.0 * math.pi * (freq * 1.17) * dt)
    return (dx, dy, dz)


def camera_pose_at(f: float) -> dict[str, Any]:
    """
    Deterministic camera pose `(pos, target, lens_mm, fstop, focus_dist, shot_name)`
    for any frame `f in [1..2100]`.
    """
    sh = _camera_shake_at(f)

    # ── 1A (f=1..72): Foreground Hand + Brushed-Silver Glock Aiming & Firing (Screenshot 1) ──
    if f <= 72.0:
        u = C.smoothstep(1.0, 72.0, f)
        pos = (-0.42 + sh[0], -0.82 + 0.012 * u + sh[1], 1.30 + 0.004 * u + sh[2])
        tgt = (-0.42, -0.14, 1.30)
        lens = 50.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "1A_gun_aim_fire"

    # ── 1B (f=73..192): Front 3/4 Wide — Hand+Glock Left, Scared Guy in Vest Right (Screenshot 2) ──
    elif f <= 192.0:
        u = C.smoothstep(73.0, 192.0, f)
        pos = (
            C.lerp(-0.12, -0.06, u) + sh[0],
            C.lerp(-2.58, -2.50, u) + sh[1],
            C.lerp(1.34, 1.35, u) + sh[2],
        )
        tgt = (0.08, -0.04, 1.28)
        lens = 40.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        shot = "1B_wide_scared"

    # ── 1C (f=193..270): Scared Character Close-Up Flinching ──
    elif f <= 270.0:
        u = C.smoothstep(193.0, 270.0, f)
        pos = (C.lerp(0.10, 0.14, u), C.lerp(-1.14, -1.04, u), C.lerp(1.54, 1.56, u))
        tgt = (0.41, -0.06, 1.54)
        lens = 64.0
        fstop = 2.8
        focus_dist = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
        shot = "1C_scared_cu"

    # ── 2A (f=271..510): Clean Spinning Round-Nose 9mm Bullet Macro (Screenshot 3!) ──
    elif f <= 510.0:
        bx, by, bz, _ = C.stage1_bullet_world_at(f)
        u = C.smoothstep(271.0, 510.0, f)
        # Track smoothly beside & slightly rear-left of spinning copper bullet with blurred vest behind!
        pos = (bx - C.lerp(0.088, 0.078, u), by - C.lerp(0.135, 0.125, u), bz + 0.008)
        tgt = (bx - 0.008, by, bz)
        lens = 82.0
        fstop = 3.2
        focus_dist = _v_len(_v_sub((bx - 0.008, by, bz), pos))
        shot = "2A_bullet_spin"

    # ── 3A & 3B (f=511..780): Bulletproof Vest 6 Layers Opening Cleanly in 3D ──
    elif f <= 780.0:
        ox, oy, oz = C.STAGE2_ORIGIN
        if f <= 660.0:
            u = C.smoothstep(511.0, 660.0, f)
            pos = (ox - C.lerp(0.14, 0.11, u), oy - C.lerp(0.68, 0.62, u), oz + C.lerp(0.10, 0.08, u))
            tgt = (ox + 0.005, oy, oz)
            lens = 48.0
            fstop = 5.6
            shot = "3A_layers_split"
        else:
            u = C.smoothstep(661.0, 780.0, f)
            pos = (ox - C.lerp(0.11, 0.07, u), oy - C.lerp(0.62, 0.58, u), oz + C.lerp(0.08, 0.06, u))
            tgt = (ox + 0.005, oy, oz)
            lens = 48.0
            fstop = 4.8
            shot = "3B_layers_inspect"
        focus_dist = _v_len(_v_sub(tgt, pos))

    # ── 4A & 4B (f=781..1080): Bullet Tearing Line-Wise Through L1 -> L2 -> L3 ──
    elif f <= 1080.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        # f<=875 (L1 tear, F9): crisp front-3/4 (L1 is frontmost, 100% unobstructed).
        # f>875..1080 (L2 tear F10 & L3 tear F11): smoothly glide into the unobstructed
        # side-profile gap (accounting for +14mm curved panel edges) so camera looks cleanly
        # BETWEEN separated layers with ZERO front-panel occlusion!
        t_gap = C.smoothstep(875.0, 905.0, f)
        pos = (
            bx + C.lerp(-0.055, 0.038, t_gap),
            by - C.lerp(0.30, 0.28, t_gap),
            bz + C.lerp(0.028, 0.018, t_gap),
        )
        tgt = (bx + C.lerp(0.004, -0.004, t_gap), by, bz)
        lens = C.lerp(64.0, 68.0, t_gap)
        fstop = C.lerp(3.5, 4.0, t_gap)
        focus_dist = _v_len(_v_sub((bx - 0.004, by, bz), pos))
        shot = "4A_tear_l1_l2" if f <= 975.0 else "4B_tear_l3"

    # ── 4C (f=1081..1200): Hero Close-Up Mushroomed Copper Bullet on Layer 4 (Screenshot 4!) ──
    elif f <= 1200.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(1081.0, 1200.0, f)
        # With L1..L3 hidden during f=1081..1200, razor-sharp Screenshot-4 hero macro
        # of the mushroomed copper flower bullet pressed into Layer 4's golden Kevlar weave!
        pos = (bx - C.lerp(0.074, 0.070, u), by - C.lerp(0.118, 0.112, u), bz + C.lerp(0.033, 0.031, u))
        tgt = (bx - 0.006, by, bz)
        lens = 76.0
        fstop = 3.5
        focus_dist = _v_len(_v_sub((bx - 0.006, by, bz), pos))
        shot = "4C_mushroom_cu"

    # ── 5A & 5B (f=1201..1560): Kevlar Catch Net Cone Stretch -> Trauma Foam Dead Stop ──
    elif f <= 1560.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        # Seamless continuous side-profile gap dolly between Layer 5 (Kevlar Net) and Layer 6 (Foam),
        # tracking the curved panel gap cleanly so flattened bullet + net cone + foam bulge are 100% clear!
        u5 = C.smoothstep(1201.0, 1490.0, f)
        u_y = C.smoothstep(1201.0, 1560.0, f)
        pos = (
            bx + C.lerp(0.044, 0.016, u5),
            by - C.lerp(0.32, 0.34, u_y),
            bz + C.lerp(0.026, 0.030, u_y),
        )
        tgt = (bx + 0.008, by, bz)
        lens = 60.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub((bx + 0.004, by, bz), pos))
        shot = "5A_net_stretch" if f <= 1380.0 else "5B_foam_dead_stop"

    # ── 6A & 6B (f=1561..2100): Clean Relieved Ending in Bright Sky-Blue Studio ──
    else:
        u = C.smoothstep(1561.0, 2100.0, f)
        pos = (
            C.lerp(0.08, 0.14, u) + sh[0],
            C.lerp(-1.58, -1.48, u) + sh[1],
            C.lerp(1.44, 1.46, u) + sh[2],
        )
        tgt = (0.42, -0.04, C.lerp(1.42, 1.44, u))
        lens = C.lerp(46.0, 48.0, u)
        fstop = 3.5
        focus_dist = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
        shot = "6A_vest_punch" if f <= 1740.0 else "6B_relieved_end"

    return {
        "pos": pos,
        "target": tgt,
        "lens_mm": lens,
        "fstop": fstop,
        "focus_dist": max(0.05, focus_dist),
        "shot": shot,
    }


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


def _unwrap_euler(prev: tuple[float, float, float], cur: tuple[float, float, float]) -> tuple[float, float, float]:
    res = []
    for p, c in zip(prev, cur):
        while c - p > math.pi:
            c -= 2.0 * math.pi
        while c - p < -math.pi:
            c += 2.0 * math.pi
        res.append(c)
    return (res[0], res[1], res[2])


def build_cinema_camera() -> Any:
    """Create & animate `Vest_CinemaCam` in Blender with 6-blade DoF and CONSTANT hard cuts."""
    import bpy  # noqa: PLC0415
    from mathutils import Euler, Vector  # noqa: PLC0415

    cam_data = bpy.data.cameras.new(CAMERA_NAME)
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.sensor_height = SENSOR_HEIGHT_MM
    cam_data.clip_start = CLIP_START_M
    cam_data.clip_end = CLIP_END_M
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_blades = 6
    cam_data.dof.aperture_ratio = 1.0

    cam_obj = bpy.data.objects.new(CAMERA_NAME, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.rotation_mode = "XYZ"

    # Build keyframe schedule (step=4 + exact cut boundaries + all 15 QA frames)
    kf_set = set(range(1, C.TOTAL_FRAMES + 1, 4))
    kf_set.update({1, C.TOTAL_FRAMES})
    kf_set.update(C.QA_15_FRAMES)
    for fc in HARD_CUT_PRE_FRAMES:
        kf_set.update({fc - 1, fc, fc + 1})
    kf_set.update(range(40, 62))
    kf_set.update(range(1568, 1592))
    frames = sorted(f for f in kf_set if 1 <= f <= C.TOTAL_FRAMES)

    prev_eul: tuple[float, float, float] | None = None
    cut_pre_set = set(HARD_CUT_PRE_FRAMES)

    for f in frames:
        pose = camera_pose_at(float(f))
        p_vec = Vector(pose["pos"])
        t_vec = Vector(pose["target"])
        direction = (t_vec - p_vec).normalized()
        eul = direction.to_track_quat("-Z", "Y").to_euler("XYZ")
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

    print(f"[Camera] Built '{CAMERA_NAME}' ({len(frames)} keyframes, 6-blade DoF, {len(cut_pre_set)} hard cuts)")
    return cam_obj
