"""crossbow_shooter_pose.py — V40 Marksman Acting: Beat-1 Side-Crank Cocking + Calm Aim + Trigger Squeeze (<= 350 lines).

Split out of `crossbow_shooter.py`. Beat 1 (1..444): marksman steps back off the cheek weld, right fist winds the
side-mount crank knob (dense 3f IK keys locked to `crank_knob_center`), support hand on the forestock, head down on
the crank with a glance downrange at the bending limbs. Everything snaps (hidden by the 2A cutaway cut) to the
original locked aim pose at f=445.
"""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

import crossbow_contract as C
import studio_rig_ik as RIK

ROOT_AIM_LOC: tuple[float, float, float] = (-0.512, 0.072, 0.0204)
ROOT_AIM_YAW_DEG = 62.0
B1_ROOT_BACK_M, B1_ROOT_SIDE_M, B1_ROOT_YAW_DEG = 0.085, -0.010, 58.0
B1_END = int(C.HOOKS_DETACH_F) - 1  # 444: last cranking frame (CONSTANT-stepped into the 2A cutaway cut)
# Right fist on the crank knob: wrist sits behind/above the knob, knuckles forward, palm down over the knob
CRANK_WRIST_OFS: tuple[float, float, float] = (-0.053, -0.006, 0.043)
CRANK_HAND_DIR: tuple[float, float, float] = (0.93, 0.10, -0.34)
CRANK_HAND_ROLL_DEG = -24.0
CRANK_POLE_R: tuple[float, float, float] = (-0.52, -0.52, 1.02)
B1_LEFT_WRIST: tuple[float, float, float] = (0.052, 0.046, 1.268)


def _bn(arm: Any, *cands: str) -> str | None:
    for c in cands:
        if c in arm.pose.bones:
            return c
    return None


def rot_bone(arm: Any, bname: str | None, rx: float, ry: float, rz: float, f: int) -> None:
    pb = arm.pose.bones.get(bname) if bname else None
    if pb is None: return
    eul = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
    if pb.rotation_mode == "QUATERNION":
        pb.rotation_quaternion = eul.to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
    else:
        pb.rotation_euler = eul; pb.keyframe_insert("rotation_euler", frame=f)


def aim_hand_bone(arm: Any, bname: str | None, tgt_dir_w: Vector, roll_deg: float, prev_q: dict[str, Quaternion], f: int) -> None:
    pb = arm.pose.bones.get(bname) if bname else None
    if pb is None: return
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    bpy.context.view_layer.update()
    cur_dir = (arm.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()
    if cur_dir.length < 1e-6: return
    r_w, m_w, m_cur = cur_dir.rotation_difference(tgt_dir_w.normalized()).to_matrix(), arm.matrix_world.to_3x3().normalized(), pb.matrix.to_3x3()
    q_align = (m_cur.inverted() @ (m_w.inverted() @ r_w @ m_w) @ m_cur).to_quaternion().normalized()
    q_new = (q_align @ Quaternion((0.0, 1.0, 0.0), math.radians(roll_deg))).normalized()
    prev = prev_q.get(bname)
    if prev is not None and prev.dot(q_new) < 0.0: q_new = -q_new
    prev_q[bname] = q_new.copy(); pb.rotation_quaternion = q_new; pb.keyframe_insert("rotation_quaternion", frame=f)


def crank_wrist_target(f: float) -> tuple[float, float, float]:
    kx, ky, kz = C.crank_knob_center(f)
    return (kx + CRANK_WRIST_OFS[0], ky + CRANK_WRIST_OFS[1], kz + CRANK_WRIST_OFS[2])


def _key_root(root: Any, f: int, cranking: bool) -> None:
    if cranking:
        yaw = math.radians(B1_ROOT_YAW_DEG)
        root.location = Vector((ROOT_AIM_LOC[0] - B1_ROOT_BACK_M, ROOT_AIM_LOC[1] + B1_ROOT_SIDE_M, ROOT_AIM_LOC[2]))
    else:
        yaw = math.radians(ROOT_AIM_YAW_DEG)
        root.location = Vector(ROOT_AIM_LOC)
    root.rotation_euler = Euler((0.0, 0.0, yaw), "XYZ")
    root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)


def _glance(f: float) -> float:
    """0 = eyes on the crank, 1 = glance downrange at the bending limbs (two acting beats inside Beat 1)."""
    g1 = C.smoothstep(150.0, 168.0, f) * (1.0 - C.smoothstep(200.0, 220.0, f))
    g2 = C.smoothstep(352.0, 372.0, f) * (1.0 - C.smoothstep(414.0, 436.0, f))
    return max(g1, g2)


def _pose_b1_frame(arm: Any, bones: dict[str, str | None], prev_q: dict[str, Quaternion], f: int) -> None:
    ff = float(f)
    ang = math.radians(C.crank_angle_deg(ff))
    effort = C.draw_progress(ff)  # draw weight builds -> heavier shoulder drive per turn
    breath = math.sin(2.0 * math.pi * 0.42 * (ff / float(C.FPS)))
    drive = math.sin(ang) * (0.6 + 1.6 * effort)
    gl = _glance(ff)
    for bn, rx, ry, rz in (
        ("torso", 7.5 + 0.9 * breath + 0.5 * drive, 0.0, 3.0 + 0.8 * drive),
        ("chest", 8.0 + 1.1 * breath + 0.9 * drive, 4.0 - 1.2 * drive, 3.0),
        ("neck", 15.0 - 12.0 * gl, 6.0 - 4.0 * gl, -6.0 + 2.0 * gl),
        ("head", 26.0 - 22.0 * gl - 0.5 * drive, 12.0 - 14.0 * gl, -4.0 - 2.0 * gl),
        (bones["sh_r"], 6.0 + 1.6 * drive, 0.0, -9.0 - 2.0 * drive), (bones["sh_l"], 8.0, 0.0, 12.0),
        (bones["th_l"], -9.0, 0.0, -1.5), (bones["th_r"], -3.0, -3.0, 1.5),
        (bones["cf_l"], 11.0, 0.0, 0.0), (bones["cf_r"], 6.0, 0.0, 0.0),
        (bones["ft_l"], -2.5, 0.0, 0.0), (bones["ft_r"], -2.5, -4.0, 0.0),
    ):
        rot_bone(arm, bn, rx, ry, rz, f)
    if bones["ua_r"] and bones["la_r"] and bones["hd_r"]:
        RIK.solve_two_bone_ik_world(arm, bones["ua_r"], bones["la_r"], bones["hd_r"], crank_wrist_target(ff), CRANK_POLE_R, prev_quats=prev_q, frame=f)
    if bones["ua_l"] and bones["la_l"] and bones["hd_l"]:
        lw = (B1_LEFT_WRIST[0], B1_LEFT_WRIST[1], B1_LEFT_WRIST[2] + 0.002 * breath)
        RIK.solve_two_bone_ik_world(arm, bones["ua_l"], bones["la_l"], bones["hd_l"], lw, (-0.10, 0.46, 0.92), prev_quats=prev_q, frame=f)
    aim_hand_bone(arm, bones["hd_r"], Vector(CRANK_HAND_DIR), CRANK_HAND_ROLL_DEG + 6.0 * math.cos(ang), prev_q, f)
    aim_hand_bone(arm, bones["hd_l"], Vector((0.94, -0.18, -0.10)), -52.0, prev_q, f)
    # Right fist wraps the knob; support hand cups the forestock
    for grp, cur_r, cur_l in (("middle", 104.0, 96.0), ("ring", 108.0, 100.0), ("pinky", 112.0, 104.0), ("index", 98.0, 92.0)):
        rot_bone(arm, _bn(arm, f"{grp}_01_master_r", f"f_{grp}.01_master.R"), cur_r, 0.0, 4.0, f)
        rot_bone(arm, _bn(arm, f"{grp}_01_master_l", f"f_{grp}.01_master.L"), cur_l, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "index_01_r", "f_index.01.R"), 0.0, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "index_02_r", "f_index.02.R"), 0.0, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "index_03_r", "f_index.03.R"), 0.0, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "thumb_01_master_r", "thumb.01_master.R"), 38.0, -8.0, 42.0, f)
    rot_bone(arm, _bn(arm, "thumb_01_master_l", "thumb.01_master.L"), 32.0, 15.0, -15.0, f)


def _pose_aim_frame(arm: Any, bones: dict[str, str | None], prev_q: dict[str, Quaternion], f: int) -> None:
    """Original locked (V30 10/10) calm aim / trigger-squeeze pose (unchanged numbers, B1 camera-look removed)."""
    ff = float(f)
    pull = C.trigger_and_latch_state(ff)["trigger_pull"]
    aim_t = C.smoothstep(670.0, 720.0, ff) * (1.0 - C.smoothstep(890.0, 910.0, ff))
    breath_amp = 1.0 - 0.78 * C.smoothstep(700.0, 760.0, ff) * (1.0 - C.smoothstep(970.0, 1050.0, ff))
    breath = math.sin(2.0 * math.pi * 0.28 * (ff / float(C.FPS))) * breath_amp
    dt_snap = (ff - float(C.EV["limb_snap_start"])) / float(C.FPS)
    recoil = math.exp(-dt_snap * 11.0) * math.sin(dt_snap * 34.0) if 0.0 <= dt_snap <= 0.65 else 0.0
    weld = C.smoothstep(683.0, 730.0, ff)  # V40: tighter cheek weld onto the stock/scope line in 2B
    for bn, rx, ry, rz in (
        ("torso", 5.0 + 5.5 * aim_t + 0.6 * breath - 1.4 * recoil, 0.0, 0.0),
        ("chest", 6.5 + 7.0 * aim_t + 0.8 * breath - 1.8 * recoil, 0.0, 5.0),
        ("neck", 9.0 + 8.0 * aim_t + 2.0 * weld, 5.0 - 4.0 * aim_t, -14.0 - 2.0 * weld),
        ("head", 11.5 + 3.5 * aim_t - 0.8 * recoil + 1.5 * weld, -11.0 - 5.0 * aim_t, -13.0 - 3.0 * weld),
        (bones["sh_r"], 4.0, 0.0, -6.0), (bones["sh_l"], 9.5, 0.0, 15.0),
        (bones["th_l"], -6.0, 0.0, -0.8), (bones["th_r"], -5.0, -2.5, 0.8),
        (bones["cf_l"], 8.5, 0.0, 0.0), (bones["cf_r"], 8.0, 0.0, 0.0),
        (bones["ft_l"], -2.5, 0.0, 0.0), (bones["ft_r"], -3.5, -3.0, 0.0),
    ):
        rot_bone(arm, bn, rx, ry, rz, f)
    if bones["ua_r"] and bones["la_r"] and bones["hd_r"]:
        RIK.solve_two_bone_ik_world(arm, bones["ua_r"], bones["la_r"], bones["hd_r"], (AIM_WRIST_R[0] - 0.006 * pull - 0.005 * recoil, AIM_WRIST_R[1], AIM_WRIST_R[2] + 0.0015 * breath), (-0.38, -0.38, 0.96), prev_quats=prev_q, frame=f)
    if bones["ua_l"] and bones["la_l"] and bones["hd_l"]:
        RIK.solve_two_bone_ik_world(arm, bones["ua_l"], bones["la_l"], bones["hd_l"], (0.158 - 0.004 * recoil, 0.034, 1.242 + 0.0015 * breath), (-0.08, 0.42, 0.78), prev_quats=prev_q, frame=f)
    aim_hand_bone(arm, bones["hd_r"], Vector((0.90, 0.14, 0.28)), -22.0, prev_q, f)
    aim_hand_bone(arm, bones["hd_l"], Vector((0.92, -0.24, 0.14)), -46.0, prev_q, f)
    for grp, cur_r, cur_l in (("middle", 96.0, 98.0), ("ring", 100.0, 102.0), ("pinky", 104.0, 106.0)):
        rot_bone(arm, _bn(arm, f"{grp}_01_master_r", f"f_{grp}.01_master.R"), cur_r, 0.0, 6.0, f)
        rot_bone(arm, _bn(arm, f"{grp}_01_master_l", f"f_{grp}.01_master.L"), cur_l, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "index_01_master_l", "f_index.01_master.L"), 94.0, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "thumb_01_master_r", "thumb.01_master.R"), 42.0, -18.0, 20.0, f)
    rot_bone(arm, _bn(arm, "thumb_01_master_l", "thumb.01_master.L"), 32.0, 15.0, -15.0, f)
    rot_bone(arm, _bn(arm, "index_01_master_r", "f_index.01_master.R"), TRIG_IDX[0] + 7.0 * pull, 0.0, TRIG_IDX[1], f)
    rot_bone(arm, _bn(arm, "index_01_r", "f_index.01.R"), TRIG_IDX[2] + 4.0 * pull, 0.0, -5.0, f)
    rot_bone(arm, _bn(arm, "index_02_r", "f_index.02.R"), TRIG_IDX[3] + 8.0 * pull, 0.0, 0.0, f)
    rot_bone(arm, _bn(arm, "index_03_r", "f_index.03.R"), TRIG_IDX[4] + 8.0 * pull, 0.0, 0.0, f)


# Trigger index finger (master_rx, master_rz, idx01, idx02, idx03): pad cleanly on trigger blade INSIDE guard
TRIG_IDX: tuple[float, float, float, float, float] = (-22.0, 4.0, 4.0, 18.0, 20.0)  # V42: stays inside guard even at pull=1.0
AIM_WRIST_R: tuple[float, float, float] = (-0.254, -0.036, 1.262)  # V42: +5mm clearance above lower guard bar


def shooter_bones(arm: Any) -> dict[str, str | None]:
    return {
        "ua_r": _bn(arm, "upperarm_fk_r", "upper_arm_fk.R"), "la_r": _bn(arm, "lowerarm_fk_r", "forearm_fk.R"), "hd_r": _bn(arm, "hand_fk_r", "hand_fk.R"),
        "ua_l": _bn(arm, "upperarm_fk_l", "upper_arm_fk.L"), "la_l": _bn(arm, "lowerarm_fk_l", "forearm_fk.L"), "hd_l": _bn(arm, "hand_fk_l", "hand_fk.L"),
        "sh_r": _bn(arm, "clavicle_r", "shoulder.R"), "sh_l": _bn(arm, "clavicle_l", "shoulder.L"),
        "th_l": _bn(arm, "thigh_fk_l", "thigh_fk.L"), "th_r": _bn(arm, "thigh_fk_r", "thigh_fk.R"),
        "cf_l": _bn(arm, "calf_fk_l", "shin_fk.L"), "cf_r": _bn(arm, "calf_fk_r", "shin_fk.R"),
        "ft_l": _bn(arm, "foot_fk_l", "foot_fk.L"), "ft_r": _bn(arm, "foot_fk_r", "foot_fk.R"),
    }


def _set_constant_at(obj: Any, frames: set[int]) -> None:
    import studio_animation as SA
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in frames: kp.interpolation = "CONSTANT"


def animate_shooter_pose(arm: Any, shooter_root: Any) -> None:
    """Bake B1 crank-cocking acting (3f keys) + locked aim/trigger pose; step-cut at the 2A cutaway (f=444|445)."""
    bones = shooter_bones(arm)
    pb_eyes = arm.pose.bones.get("eyes")
    prev_q: dict[str, Quaternion] = {}
    b1_frames = sorted(set(list(range(1, B1_END, 3)) + [B1_END]))
    aim_frames = (B1_END + 1, 510, 683, 730, 780, 891, 896, 932, 950, 960, 1084, 1134, 1146, 1185, 1302, C.TOTAL_FRAMES)
    for f in (*b1_frames, *aim_frames):
        cranking = f <= B1_END
        _key_root(shooter_root, f, cranking)
        bpy.context.view_layer.update()
        if cranking:
            _pose_b1_frame(arm, bones, prev_q, f)
        else:
            _pose_aim_frame(arm, bones, prev_q, f)
        if pb_eyes is not None:  # eyes on crank knob -> level intense gaze downrange (zero upward eye-roll in f372)
            gl_e = _glance(float(f) + 5.0)
            dw = (Vector((0.012, -0.012, -0.030)) * (1.0 - gl_e) + Vector((0.024, 0.004, -0.034)) * gl_e) if cranking else Vector((0.0, 0.0, -0.018))
            pb_eyes.location = pb_eyes.bone.matrix_local.to_3x3().inverted() @ (arm.matrix_world.to_3x3().inverted() @ dw)
            pb_eyes.keyframe_insert("location", frame=f)
    _set_constant_at(arm, {B1_END}); _set_constant_at(shooter_root, {B1_END})
    print(f"[Shooter Pose] B1 crank acting baked on {len(b1_frames)} keys + {len(aim_frames)} aim keys (step-cut @ {B1_END}|{B1_END + 1})", flush=True)
