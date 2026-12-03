"""
cinema_camera.py — Clean @zackdfilms 9:16 Portrait Camera Choreography
Episode: `how-bulletproof-vest-works` V2 Director's Cut (36.0s, 2160 frames @ 60fps)

Pure-Python at import time (lazy `import bpy` inside `build_cinema_camera`) so
`verify_framing.py` can run full mathematical projection & ray-clearance checks in <0.1s!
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

# Hard-cut boundary pre-frames (set CONSTANT interpolation so Cycles motion blur never smears cuts!).
# Smooth continuous transitions (3A->3B @ 510, 4A->4B @ 885, 5A->5B @ 1320, 6A->6B->6C @ 1640/1850)
# are intentionally omitted so dolly/push-in motion remains silky smooth with zero velocity stutter.
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (66, 168, 282, 348, 660, 1005, 1140, 1500)


def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _camera_shake_at(f: float) -> tuple[float, float, float]:
    """Subtle realistic recoil/impact shake ONLY on gunshot (f=41), chest hit (f=305), and vest punch (f=1515)."""
    dx = dy = dz = 0.0
    for f0, dur, amp, freq in (
        (C.EV["gunshot"], 14, 0.0028, 0.31),
        (C.EV["vest_chest_hit"], 14, 0.0026, 0.29),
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
    across all 14 V2 Director's Cut sub-shots for any frame `f in [1..2160]`.
    """
    sh = _camera_shake_at(f)

    # ── 1A (f=1..66, Q1=24, Q2=46): Tight 4K Glock + Locked Hand Grip Aiming & Firing ──
    if f <= 66.0:
        u = C.smoothstep(1.0, 66.0, f)
        # Subtle right-pan track on firing so muzzle, ejecting brass shell & exiting 2.85x copper bullet stay 100% framed
        u_fire = C.smoothstep(38.0, 52.0, f)
        pos = (
            -0.42 + 0.015 * u_fire + sh[0],
            -0.80 + 0.010 * u + sh[1],
            1.30 + 0.004 * u + sh[2],
        )
        tgt = (-0.405 + 0.025 * u_fire, -0.14, 1.30)
        lens = 52.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "1A_gun_aim_fire"

    # ── 1B (f=67..168, Q3=115): Wide Shot — Glock Left, AAA Officer Right, BIG 2.85x Copper Bullet Flying ──
    elif f <= 168.0:
        u = C.smoothstep(67.0, 168.0, f)
        pos = (
            C.lerp(-0.12, -0.06, u) + sh[0],
            C.lerp(-2.58, -2.50, u) + sh[1],
            C.lerp(1.34, 1.35, u) + sh[2],
        )
        tgt = (0.08, -0.04, 1.28)
        lens = 40.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        shot = "1B_wide_officer"

    # ── 2A (f=169..282, Q4=235): Dead-Center Slow-Mo Macro of BIG 2.85x Spinning Copper Bullet ──
    elif f <= 282.0:
        bx, by, bz, _ = C.stage1_bullet_world_at(f)
        u = C.smoothstep(169.0, 282.0, f)
        # Framed symmetrically around the full 44.5mm (2.85x) bullet (nose to beveled base) with blurred black vest behind!
        pos = (
            bx - C.lerp(0.122, 0.114, u),
            by - C.lerp(0.194, 0.186, u),
            bz + 0.011,
        )
        tgt = (bx - 0.022, by, bz)
        lens = 76.0
        fstop = 3.2
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "2A_bullet_spin"

    # ── 2B (f=283..348, Q5=308): Direct Bullet Strike on Officer's Black Bulletproof Vest Chest (f=305) ──
    elif f <= 348.0:
        u = C.smoothstep(283.0, 348.0, f)
        pos = (
            C.lerp(0.06, 0.10, u) + sh[0],
            C.lerp(-0.72, -0.66, u) + sh[1],
            1.34 + sh[2],
        )
        tgt = (0.36, -0.12, 1.33)
        lens = 58.0
        fstop = 3.5
        focus_dist = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        shot = "2B_vest_impact"

    # ── 3A (f=349..510) & 3B (f=511..660, Q6=520): Character Gone -> 6 Separated Layers + All 4 Top 3D Labels ──
    elif f <= 660.0:
        ox, oy, oz = C.STAGE2_ORIGIN
        u = C.smoothstep(349.0, 660.0, f)
        # Slightly pulled back & elevated so ALL 6 panels AND ALL 4 top 3D callout plaques stay inside |nx|<=0.86, ny in [-0.42,+0.84]!
        pos = (
            ox - C.lerp(0.12, 0.08, u),
            oy - C.lerp(0.86, 0.80, u),
            oz + C.lerp(0.095, 0.085, u),
        )
        tgt = (ox + 0.005, oy, oz + 0.030)
        lens = 43.0
        fstop = 6.3
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "3A_layers_open" if f <= 510.0 else "3B_layers_labels"

    # ── 4A (f=661..885, Q7=760) & 4B (f=886..1005, Q8=935): Line-Wise Tearing Through L1 -> L2 -> L3 ──
    elif f <= 1005.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        # f<=715: crisp front-3/4 as bullet strikes L1 (frontmost panel, 100% clear).
        # f=715..748: smooth dolly around L1's curved rim into the exact curved-panel-clear gap (+46mm X at -300mm Y)
        # so Q7 (f=760, L1->L2 tear) & Q8 (f=935, L3 tear) both have 100% unobstructed curved-panel ray clearance!
        t_gap = C.smoothstep(715.0, 748.0, f)
        pos = (
            bx + C.lerp(-0.052, 0.046, t_gap),
            by - 0.30,
            bz + C.lerp(0.026, 0.020, t_gap),
        )
        tgt = (bx + C.lerp(0.002, -0.005, t_gap), by, bz)
        lens = C.lerp(62.0, 64.0, t_gap)
        fstop = 4.2
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4A_tear_l1_l2" if f <= 885.0 else "4B_tear_l3"

    # ── 4C (f=1006..1140, Q9=1075): Hero Macro — Flattened Copper Mushroom Flower on Layer 4 (L1..L3 Hidden!) ──
    elif f <= 1140.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(1006.0, 1140.0, f)
        pos = (
            bx - C.lerp(0.084, 0.078, u),
            by - C.lerp(0.134, 0.126, u),
            bz + C.lerp(0.037, 0.035, u),
        )
        tgt = (bx - 0.008, by, bz)
        lens = 74.0
        fstop = 3.5
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4C_mushroom_cu"

    # ── 5A (f=1141..1320) & 5B (f=1321..1500, Q10=1335): Front-3/4 Macro of Mushroom in L5 Kevlar Net + L6 Foam ──
    elif f <= 1500.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(1141.0, 1500.0, f)
        # With L1..L4 hidden during f=1141..1500, stay strictly in front (-X) of L5's stretched Kevlar cone shoulder
        # so BOTH the gleaming copper mushroom caught inside the braided catch cone AND charcoal L6 Trauma Foam are 100% clear!
        pos = (
            bx - C.lerp(0.112, 0.108, u),
            by - C.lerp(0.30, 0.32, u),
            bz + C.lerp(0.034, 0.038, u),
        )
        tgt = (bx + 0.012, by, bz)
        lens = 58.0
        fstop = 4.5
        focus_dist = _v_len(_v_sub((bx - 0.004, by, bz), pos))
        shot = "5A_net_stretch" if f <= 1320.0 else "5B_foam_dead_stop"

    # ── 6A (1501..1640), 6B (1641..1850, Q11=1770) & 6C (1851..2160, Q12=1910): Heroic Officer Pluck & Flick! ──
    else:
        # Smooth continuous choreography: punch absorb (6A) -> heroic pluck/inspect (6B @ f=1770)
        # -> wider frame on badass wrist flick (6C @ f=1910) so gloved hand & thrown copper slug stay 100% in frame!
        if f <= 1770.0:
            u = C.smoothstep(1501.0, 1770.0, f)
            pos = (
                C.lerp(0.02, -0.04, u) + sh[0],
                C.lerp(-1.58, -1.52, u) + sh[1],
                C.lerp(1.44, 1.45, u) + sh[2],
            )
            lens = C.lerp(43.0, 44.0, u)
        elif f <= 1920.0:
            u = C.smoothstep(1770.0, 1920.0, f)
            pos = (
                C.lerp(-0.04, -0.02, u) + sh[0],
                C.lerp(-1.52, -1.66, u) + sh[1],
                C.lerp(1.45, 1.44, u) + sh[2],
            )
            lens = C.lerp(44.0, 41.0, u)
        else:
            u = C.smoothstep(1920.0, 2160.0, f)
            pos = (
                C.lerp(-0.02, 0.04, u) + sh[0],
                C.lerp(-1.66, -1.56, u) + sh[1],
                C.lerp(1.44, 1.45, u) + sh[2],
            )
            lens = C.lerp(41.0, 43.0, u)
        tgt = (0.31, -0.06, 1.40)
        fstop = 3.5
        focus_dist = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
        if f <= 1640.0:
            shot = "6A_vest_punch"
        elif f <= 1850.0:
            shot = "6B_hero_pluck"
        else:
            shot = "6C_hero_flick"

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

    # Build keyframe schedule (step=4 + exact cut boundaries + all 12 V2 QA key frames + 3 impact shake windows)
    kf_set = set(range(1, C.TOTAL_FRAMES + 1, 4))
    kf_set.update({1, C.TOTAL_FRAMES})
    kf_set.update(C.QA_KEY_FRAMES)
    for fc in HARD_CUT_PRE_FRAMES:
        kf_set.update({fc - 1, fc, fc + 1})
    kf_set.update(range(38, 60))       # Gunshot recoil shake window
    kf_set.update(range(302, 324))     # Direct vest impact shake window
    kf_set.update(range(1512, 1536))   # Beat 6 defender vest punch shake window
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
