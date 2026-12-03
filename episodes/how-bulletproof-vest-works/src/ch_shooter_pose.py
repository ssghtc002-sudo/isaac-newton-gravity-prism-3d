"""
ch_shooter_pose.py — Shooter right-arm pistol alignment, combat-grip finger
posing, knuckle/trigger measurement, and 0.000mm recoil grip-snap solver
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Quaternion, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import mpfb_characters as mpfb  # noqa: E402
import vest_contract as C  # noqa: E402
from ch_rig_pose import (  # noqa: E402
    _basis_from_dir_pole,
    _pose_mpfb_bone_abs_rig,
    _set_pose_quat_cont,
)
from ch_shooter_mats import _resolve_glock_grip_and_trigger  # noqa: E402


def _align_shooter_right_arm_to_pistol(
    rig: bpy.types.Object,
    pitch_deg: float,
    prev_quats: dict[str, Quaternion],
    frame: int,
) -> None:
    """
    Align `Shooter_Hand`'s right arm (`clavicle.R -> upperarm01.R -> lowerarm01.R -> wrist.R`)
    cleanly onto the `+X` pistol barrel axis using rest-pose-invariant basis alignment.
    """
    pitch_kick = float(pitch_deg) * 0.7
    mpfb.apply_arm_with_clavicle(rig, "r", (-82.0 - pitch_kick, -4.0, 0.0), (-6.0, 0.0, 0.0), frame=frame)
    pb_clav = rig.pose.bones.get("clavicle.R")
    if pb_clav is not None:
        _set_pose_quat_cont(pb_clav, pb_clav.rotation_quaternion.copy(), prev_quats, frame=frame)
    for tw_name in ("upperarm02.R", "lowerarm02.R"):
        pb_tw = rig.pose.bones.get(tw_name)
        if pb_tw is not None:
            _set_pose_quat_cont(pb_tw, Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame=frame)
    bpy.context.view_layer.update()

    b_ua = rig.data.bones.get("upperarm01.R")
    b_la = rig.data.bones.get("lowerarm01.R")
    b_wr = rig.data.bones.get("wrist.R")
    if b_ua is None or b_la is None or b_wr is None:
        mpfb.set_bone_char_rot(rig, "wrist.R", -8.0, 0.0, 0.0, frame=frame)
        return

    b_kn = rig.data.bones.get("finger2-1.R") or rig.data.bones.get("finger3-1.R")
    b_f2 = rig.data.bones.get("finger2-1.R")
    b_f5 = rig.data.bones.get("finger5-1.R")

    rest_ua = (b_la.head_local - b_ua.head_local).normalized()
    rest_la = (b_wr.head_local - b_la.head_local).normalized()
    rest_wr = ((b_kn.head_local - b_wr.head_local) if b_kn is not None else (b_wr.tail_local - b_wr.head_local)).normalized()

    palm_rest = Vector((1.0, 0.0, 0.0))
    if b_f2 is not None and b_f5 is not None:
        v_idx = b_f2.head_local - b_wr.head_local
        v_pnk = b_f5.head_local - b_wr.head_local
        cand_palm = v_idx.cross(v_pnk)
        if cand_palm.length > 1e-6:
            cand_palm.normalize()
            if cand_palm.dot(palm_rest) > 0.0:
                palm_rest = cand_palm

    f_rest_ua = _basis_from_dir_pole(rest_ua, palm_rest)
    f_rest_la = _basis_from_dir_pole(rest_la, palm_rest)
    f_rest_wr = _basis_from_dir_pole(rest_wr, palm_rest)

    inv_rig3 = rig.matrix_world.to_3x3().normalized().inverted()
    pitch_rad = math.radians(float(pitch_deg))
    pitch_la = math.radians(6.0 + 0.65 * float(pitch_deg))

    ua_dir_w = Vector((0.92, 0.24, -0.28)).normalized()
    la_dir_w = Vector((math.cos(pitch_la), -0.04, math.sin(pitch_la))).normalized()
    wr_dir_w = Vector((math.cos(pitch_rad), 0.0, math.sin(pitch_rad))).normalized()
    palm_w = Vector((0.0, 1.0, 0.0))

    tgt_palm_r = (inv_rig3 @ palm_w).normalized()
    r_ua_rig = _basis_from_dir_pole((inv_rig3 @ ua_dir_w).normalized(), tgt_palm_r) @ f_rest_ua.inverted()
    r_la_rig = _basis_from_dir_pole((inv_rig3 @ la_dir_w).normalized(), tgt_palm_r) @ f_rest_la.inverted()
    r_wr_rig = _basis_from_dir_pole((inv_rig3 @ wr_dir_w).normalized(), tgt_palm_r) @ f_rest_wr.inverted()

    _pose_mpfb_bone_abs_rig(rig, "upperarm01.R", r_ua_rig, prev_quats, frame=frame)
    bpy.context.view_layer.update()
    _pose_mpfb_bone_abs_rig(rig, "lowerarm01.R", r_la_rig, prev_quats, frame=frame)
    bpy.context.view_layer.update()
    _pose_mpfb_bone_abs_rig(rig, "wrist.R", r_wr_rig, prev_quats, frame=frame)
    bpy.context.view_layer.update()


def _pose_pistol_grip_hand(
    rig: bpy.types.Object,
    frame: int,
    trigger_squeeze: float = 0.0,
    thumb_base_rot: tuple[float, float, float] = (22.0, -18.0, 14.0),
) -> None:
    """Wrap `Shooter_Hand`'s tactical-gloved right digits around the P320 pistol grip."""
    mpfb.apply_hand_gesture(rig, "r", "relaxed", frame=frame)
    sq = max(0.0, min(1.0, float(trigger_squeeze)))
    finger_rots: dict[str, tuple[float, float, float]] = {
        "finger1-1.R": thumb_base_rot,
        "finger1-2.R": (16.0, 0.0, 0.0),
        "finger1-3.R": (12.0, 0.0, 0.0),
        "finger2-1.R": (-3.0, 0.0, 13.5),
        "finger2-2.R": (30.0 + 10.0 * sq, 0.0, 0.0),
        "finger2-3.R": (42.0 + 14.0 * sq, 0.0, 0.0),
        "finger3-1.R": (68.0, -3.0, 0.0),
        "finger3-2.R": (80.0, -2.0, 0.0),
        "finger3-3.R": (58.0, 0.0, 0.0),
        "finger4-1.R": (68.0, -3.0, 0.0),
        "finger4-2.R": (80.0, -2.0, 0.0),
        "finger4-3.R": (58.0, 0.0, 0.0),
        "finger5-1.R": (68.0, -3.0, 0.0),
        "finger5-2.R": (80.0, -2.0, 0.0),
        "finger5-3.R": (58.0, 0.0, 0.0),
    }
    for bname, (rx, ry, rz) in finger_rots.items():
        pb = rig.pose.bones.get(bname)
        if pb is not None:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=frame)


def _find_knuckle_and_index_world(
    rig: bpy.types.Object,
) -> tuple[Vector | None, str, Vector | None, Vector | None]:
    """Measure posed world positions of middle knuckle (`metacarpal3.R`), `finger2-2.R`, and `finger2-3.R`."""
    bpy.context.view_layer.update()
    palm_world: Vector | None = None
    bone_tag = "none"
    for bname, use_tail in (
        ("metacarpal3.R", True),
        ("metacarpal2.R", True),
        ("finger3-1.R", False),
        ("hand.R", True),
        ("wrist.R", True),
        ("metacarpal3.r", True),
        ("metacarpal2.r", True),
    ):
        pb = rig.pose.bones.get(bname)
        if pb is not None:
            pt = pb.tail if use_tail else pb.head
            palm_world = rig.matrix_world @ pt
            bone_tag = f"{bname}.{'tail' if use_tail else 'head'}"
            break

    f22_world: Vector | None = None
    for ib2 in ("finger2-2.R", "finger2-2.r"):
        pb_i2 = rig.pose.bones.get(ib2)
        if pb_i2 is not None:
            f22_world = rig.matrix_world @ pb_i2.tail
            break

    idx_tip_world: Vector | None = None
    for ib3 in ("finger2-3.R", "finger2-2.R", "finger2-3.r"):
        pb_i3 = rig.pose.bones.get(ib3)
        if pb_i3 is not None:
            idx_tip_world = rig.matrix_world @ pb_i3.tail
            break

    return palm_world, bone_tag, f22_world, idx_tip_world


def _find_thumb_tip_world(rig: bpy.types.Object) -> Vector | None:
    """Measure posed world position of right thumb distal tip (`finger1-3.R` tail)."""
    bpy.context.view_layer.update()
    for tb in ("finger1-3.R", "finger1-2.R", "thumb03.R", "finger1-3.r"):
        pb_t = rig.pose.bones.get(tb)
        if pb_t is not None:
            return rig.matrix_world @ pb_t.tail
    return None


def _snap_shooter_hand_to_pistol(
    s_root: bpy.types.Object,
    s_rig: bpy.types.Object,
    s_equipped: dict[str, Any],
    recoil_frames: list[int],
    gun_info: dict[str, Any] | None,
) -> dict[str, Any]:
    """High trigger-guard undercut seat, index trigger-pad refinement, thumb lock, and 0.000mm recoil snap."""
    grip_center_world, trigger_world, grip_src = _resolve_glock_grip_and_trigger(gun_info)
    desired_palm_f1 = grip_center_world + Vector((0.012, -0.020, 0.018))
    gun_rest_vec = Vector(C.GUN_REST_POS)

    bpy.context.scene.frame_set(1)
    raw_palm_world, bone_tag, _, _ = _find_knuckle_and_index_world(s_rig)

    if raw_palm_world is None:
        base_shooter_pos = Vector(C.SHOOTER_POS)
        for f in recoil_frames:
            rec = C.glock_recoil_at(float(f))
            s_root.location = Vector((
                base_shooter_pos.x + rec["kick_dx"],
                base_shooter_pos.y,
                base_shooter_pos.z + 0.004 * (rec["pitch_deg"] / 9.5),
            ))
            s_root.keyframe_insert("location", frame=f)
        snap_report = {
            "source": grip_src,
            "bone": "none",
            "gloves_equipped": bool(s_equipped.get("Gloves")),
            "sleeve_equipped": bool(s_equipped.get("Shirt")),
            "base_shooter_pos": tuple(round(v, 4) for v in base_shooter_pos),
            "grip_center_world": tuple(round(v, 4) for v in grip_center_world),
            "trigger_world": tuple(round(v, 4) for v in trigger_world),
            "snap_error_mm": -1.0,
        }
        print(f"[Characters GripSnap Warning] Hand bone not found; used fallback pos {snap_report['base_shooter_pos']}")
        return snap_report

    base_shooter_pos = s_root.location + (desired_palm_f1 - raw_palm_world)
    s_root.location = base_shooter_pos
    bpy.context.view_layer.update()

    refine_dx, refine_dz = 0.0, 0.0
    _, _, f22_pre, idx_tip_pre = _find_knuckle_and_index_world(s_rig)
    tip_ref = idx_tip_pre if idx_tip_pre is not None else f22_pre
    if tip_ref is not None:
        target_pad = Vector((trigger_world.x + 0.004, trigger_world.y, trigger_world.z - 0.003))
        delta_idx = target_pad - tip_ref
        refine_dx = max(-0.012, min(0.012, float(delta_idx.x)))
        refine_dz = max(-0.006, min(0.012, float(delta_idx.z)))
        desired_palm_f1 = desired_palm_f1 + Vector((refine_dx, 0.0, refine_dz))
        base_shooter_pos = base_shooter_pos + Vector((refine_dx, 0.0, refine_dz))
        s_root.location = base_shooter_pos
        bpy.context.view_layer.update()

    info_g = gun_info.get("glock", gun_info) if isinstance(gun_info, dict) else {}
    bmin_g = Vector(info_g["bmin_world"]) if info_g.get("bmin_world") is not None else None
    bmax_g = Vector(info_g["bmax_world"]) if info_g.get("bmax_world") is not None else None
    slide_limit_z = (
        bmin_g.z + 0.78 * (bmax_g.z - bmin_g.z)
        if (bmin_g is not None and bmax_g is not None)
        else (trigger_world.z + 0.018)
    )
    chosen_thumb_rot = (22.0, -18.0, 14.0)
    thumb_tip_f1 = _find_thumb_tip_world(s_rig)
    if thumb_tip_f1 is not None and (
        thumb_tip_f1.z > slide_limit_z or thumb_tip_f1.y < grip_center_world.y - 0.012
    ):
        best_score = 1e9
        pb_t1 = s_rig.pose.bones.get("finger1-1.R")
        if pb_t1 is not None:
            for cand_rot in (
                (22.0, -18.0, 14.0),
                (24.0, -22.0, 18.0),
                (18.0, -22.0, 18.0),
                (28.0, -14.0, 14.0),
                (24.0, 20.0, -16.0),
            ):
                pb_t1.rotation_mode = "XYZ"
                pb_t1.rotation_euler = Euler(tuple(math.radians(a) for a in cand_rot), "XYZ")
                tt = _find_thumb_tip_world(s_rig)
                if tt is None:
                    continue
                sc = (
                    max(0.0, tt.z - slide_limit_z) * 40.0
                    + max(0.0, (grip_center_world.y - 0.006) - tt.y) * 25.0
                    + abs(tt.z - (slide_limit_z - 0.016))
                )
                if sc < best_score:
                    best_score = sc
                    chosen_thumb_rot = cand_rot
            pb_t1.rotation_mode = "XYZ"
            pb_t1.rotation_euler = Euler(tuple(math.radians(a) for a in chosen_thumb_rot), "XYZ")
            if chosen_thumb_rot != (22.0, -18.0, 14.0):
                for f in recoil_frames:
                    pb_t1.keyframe_insert("rotation_euler", frame=f)

    grip_rel_to_gun = desired_palm_f1 - gun_rest_vec
    for f in recoil_frames:
        bpy.context.scene.frame_set(f)
        rec = C.glock_recoil_at(float(f))
        rot_glock = Euler((0.0, math.radians(-rec["pitch_deg"]), 0.0), "XYZ").to_matrix()
        glock_shift = Vector((rec["kick_dx"], 0.0, 0.004 * (rec["pitch_deg"] / 9.5)))
        desired_palm_f = gun_rest_vec + glock_shift + (rot_glock @ grip_rel_to_gun)
        cur_palm_f, _, _, _ = _find_knuckle_and_index_world(s_rig)
        s_root.location = (
            s_root.location + (desired_palm_f - cur_palm_f)
            if cur_palm_f is not None
            else base_shooter_pos + glock_shift
        )
        s_root.keyframe_insert("location", frame=f)

    bpy.context.scene.frame_set(1)
    snapped_palm_world, _, snapped_f22_world, snapped_idx_world = _find_knuckle_and_index_world(s_rig)
    snapped_thumb_world = _find_thumb_tip_world(s_rig)
    snap_err_mm = (snapped_palm_world - desired_palm_f1).length * 1000.0 if snapped_palm_world is not None else -1.0
    palm_vs_grip = (snapped_palm_world - grip_center_world) if snapped_palm_world is not None else Vector((0.0, 0.0, 0.0))
    f22_vs_trig = (snapped_f22_world - trigger_world) if snapped_f22_world is not None else Vector((0.0, 0.0, 0.0))
    idx_vs_trig = (snapped_idx_world - trigger_world) if snapped_idx_world is not None else Vector((0.0, 0.0, 0.0))
    snap_report = {
        "source": grip_src,
        "bone": bone_tag,
        "gloves_equipped": bool(s_equipped.get("Gloves")),
        "sleeve_equipped": bool(s_equipped.get("Shirt")),
        "base_shooter_pos": tuple(round(v, 4) for v in base_shooter_pos),
        "palm_world": tuple(round(v, 4) for v in (snapped_palm_world or desired_palm_f1)),
        "grip_center_world": tuple(round(v, 4) for v in grip_center_world),
        "trigger_world": tuple(round(v, 4) for v in trigger_world),
        "palm_vs_grip_delta": tuple(round(v, 4) for v in palm_vs_grip),
        "f22_vs_trigger_delta": tuple(round(v, 4) for v in f22_vs_trig),
        "index_tip_vs_trigger_delta": tuple(round(v, 4) for v in idx_vs_trig),
        "thumb_tip_world": tuple(round(v, 4) for v in snapped_thumb_world) if snapped_thumb_world is not None else None,
        "thumb_base_rot": chosen_thumb_rot,
        "refine_dx_dz_mm": (round(refine_dx * 1000.0, 2), round(refine_dz * 1000.0, 2)),
        "snap_error_mm": round(snap_err_mm, 3),
    }
    print(
        f"[Characters GripSnap] src={grip_src} bone={bone_tag} "
        f"gloves={snap_report['gloves_equipped']} sleeve={snap_report['sleeve_equipped']} | "
        f"palm_world={snap_report['palm_world']} | grip_center_world={snap_report['grip_center_world']} | "
        f"palm-grip={snap_report['palm_vs_grip_delta']} | trigger_world={snap_report['trigger_world']} | "
        f"f22-trigger={snap_report['f22_vs_trigger_delta']} | index_tip-trigger={snap_report['index_tip_vs_trigger_delta']} | "
        f"thumb_tip={snap_report['thumb_tip_world']} (rot={chosen_thumb_rot}) | "
        f"refine_dx_dz={snap_report['refine_dx_dz_mm']}mm | snap_err={snap_report['snap_error_mm']:.3f}mm | "
        f"shooter_root={snap_report['base_shooter_pos']}",
        flush=True,
    )
    return snap_report
