"""
ch_rig_pose.py — Roll-Proof Rigify & MPFB2 FK/Quaternion Pose Solvers
for `how-bulletproof-vest-works`.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

from ch_rig_utils import _find_bone_name


def _switch_rigify_arms_to_fk(arm: bpy.types.Object | None) -> bool:
    """
    Switch Rigify arms cleanly to FK mode (`IK_FK = 1.0`) AND directly force
    `ORG-*` / `DEF-*` arm constraint influences (`_ik` -> muted/0.0, `_fk` -> active/1.0)
    so Rigify arms NEVER stay frozen in T-pose when Blender runs headless (`--background`)!
    """
    if arm is None or arm.pose is None:
        return False
    switched = False
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if "IK_FK" in pb.keys() and ("arm" in low or "hand" in low):
            pb["IK_FK"] = 1.0
            switched = True
        if "FK_limb_follow" in pb.keys() and "arm" in low:
            pb["FK_limb_follow"] = 0.0
        if "IK_Stretch" in pb.keys() and "arm" in low:
            pb["IK_Stretch"] = 0.0

    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "")
            low_dp = dp.lower()
            if "constraints[" in low_dp and any(tok in low_dp for tok in ("upper_arm", "forearm", "hand")):
                try:
                    ad.drivers.remove(drv)
                except Exception:
                    pass

    n_muted_ik = 0
    n_forced_fk = 0
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if not any(tok in low for tok in ("upper_arm", "forearm", "hand")):
            continue
        for con in pb.constraints:
            sub = getattr(con, "subtarget", "").lower()
            cname = con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cname and "fk" not in cname):
                con.influence = 0.0
                con.mute = True
                n_muted_ik += 1
                switched = True
            elif "_fk" in sub or "fk_" in sub or ("fk" in cname and "ik" not in cname):
                con.influence = 1.0
                con.mute = False
                n_forced_fk += 1
                switched = True

    print(
        f"[Characters Rigify] '{arm.name}' FK switch -> ok={switched} "
        f"(muted_ik={n_muted_ik}, forced_fk={n_forced_fk})",
        flush=True,
    )
    return switched


def _char_basis_in_armature(
    arm: bpy.types.Object,
    world_fwd_xy: tuple[float, float],
) -> tuple[Vector, Vector, Vector]:
    """
    Compute orthonormal `(fwd, right, up)` character axes in Armature-local space from the
    character's CURRENT world-space facing direction (`world_fwd_xy`, after `root` yaw is applied).
    Uses `right = fwd x up` (anatomical right of the character!).
    """
    rot_inv = arm.matrix_world.to_3x3().normalized().inverted()
    fwd = (rot_inv @ Vector((world_fwd_xy[0], world_fwd_xy[1], 0.0))).normalized()
    up = (rot_inv @ Vector((0.0, 0.0, 1.0))).normalized()
    right = fwd.cross(up).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


def _char_dir_to_arm(
    basis: tuple[Vector, Vector, Vector],
    f_comp: float,
    r_comp: float,
    u_comp: float,
) -> Vector:
    """Convert `(forward, anatomical_right, up)` components to a unit armature-space vector."""
    fwd, right, up = basis
    v = fwd * f_comp + right * r_comp + up * u_comp
    return v.normalized() if v.length > 1e-6 else -up


def _set_rig_bone_arm_euler(
    arm: bpy.types.Object,
    bone_name: str | None,
    basis: tuple[Vector, Vector, Vector],
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    roll_deg: float = 0.0,
    frame: int | None = None,
) -> None:
    """Apply roll-proof character-space Euler rotation to any Rigify/human bone."""
    if arm is None or bone_name is None or bone_name not in arm.pose.bones:
        return
    pb = arm.pose.bones[bone_name]
    bone = arm.data.bones[bone_name]
    pb.rotation_mode = "QUATERNION"

    fwd, right, up = basis
    q_pitch = Quaternion(right, math.radians(pitch_deg))
    q_yaw = Quaternion(up, math.radians(yaw_deg))
    q_roll = Quaternion(fwd, math.radians(roll_deg))
    r_arm = (q_yaw @ q_pitch @ q_roll).to_matrix()

    m_rest = bone.matrix_local.to_3x3()
    q_local = (m_rest.inverted() @ r_arm @ m_rest).to_quaternion()
    pb.rotation_quaternion = q_local
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _set_rig_bone_arm_loc(
    arm: bpy.types.Object,
    bone_name: str | None,
    basis: tuple[Vector, Vector, Vector],
    df: float = 0.0,
    dr: float = 0.0,
    du: float = 0.0,
    frame: int | None = None,
) -> None:
    """Apply character-space translation (meters in armature space) to facial/torso control bones."""
    if arm is None or bone_name is None or bone_name not in arm.pose.bones:
        return
    pb = arm.pose.bones[bone_name]
    bone = arm.data.bones[bone_name]
    fwd, right, up = basis
    delta_arm = fwd * df + right * dr + up * du
    m_rest = bone.matrix_local.to_3x3()
    pb.location = m_rest.inverted() @ delta_arm
    if frame is not None:
        pb.keyframe_insert("location", frame=frame)


def _pose_fk_arm_chain(
    arm: bpy.types.Object,
    side: str,
    basis: tuple[Vector, Vector, Vector],
    upper_dir_fru: tuple[float, float, float],
    forearm_dir_fru: tuple[float, float, float],
    hand_dir_fru: tuple[float, float, float] | None = None,
    upper_twist_deg: float = 0.0,
    forearm_twist_deg: float = 0.0,
    hand_twist_deg: float = 0.0,
    frame: int | None = None,
) -> None:
    """Exact rest-pose-invariant FK arm chain solver."""
    if arm is None or arm.pose is None:
        return
    s = "L" if side.upper().startswith("L") else "R"

    ua_name = _find_bone_name(
        arm, (f"upper_arm_fk.{s}", f"DEF-upper_arm.{s}", f"upperarm01.{s}", f"UpperArm.{s}")
    )
    fa_name = _find_bone_name(
        arm, (f"forearm_fk.{s}", f"DEF-forearm.{s}", f"lowerarm01.{s}", f"LowerArm.{s}")
    )
    ha_name = _find_bone_name(
        arm, (f"hand_fk.{s}", f"DEF-hand.{s}", f"wrist.{s}", f"Hand.{s}")
    )
    if ua_name is None:
        return

    r_parent = Matrix.Identity(3)
    chain = [
        (ua_name, upper_dir_fru, upper_twist_deg),
        (fa_name, forearm_dir_fru, forearm_twist_deg),
        (ha_name, hand_dir_fru, hand_twist_deg),
    ]
    for bname, target_fru, twist_deg in chain:
        if bname is None or target_fru is None or bname not in arm.pose.bones:
            continue
        pb = arm.pose.bones[bname]
        bone = arm.data.bones[bname]
        pb.rotation_mode = "QUATERNION"

        rest_dir = bone.tail_local - bone.head_local
        if rest_dir.length < 1e-6:
            continue
        rest_dir = rest_dir.normalized()

        tgt_arm = _char_dir_to_arm(basis, target_fru[0], target_fru[1], target_fru[2])
        wanted_in_parent = (r_parent.inverted() @ tgt_arm).normalized()
        q_align = rest_dir.rotation_difference(wanted_in_parent)
        if abs(twist_deg) > 1e-4:
            q_twist = Quaternion(wanted_in_parent, math.radians(twist_deg))
            r_rel = (q_twist @ q_align).to_matrix()
        else:
            r_rel = q_align.to_matrix()

        m_rest = bone.matrix_local.to_3x3()
        pb.rotation_quaternion = (m_rest.inverted() @ r_rel @ m_rest).to_quaternion()
        if frame is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame)

        r_parent = r_parent @ r_rel


def _pose_rigify_fingers(
    arm: bpy.types.Object,
    side: str,
    curl_deg: float = 24.0,
    thumb_curl_deg: float = 16.0,
    pinch_index: bool = False,
    frame: int | None = None,
) -> None:
    """Curl Rigify finger phalanges cleanly so hands never stay frozen in open T-pose planks."""
    if arm is None or arm.pose is None:
        return
    s = "L" if side.upper().startswith("L") else "R"

    finger_specs = (
        ("f_index", 0.85 if not pinch_index else 1.25),
        ("f_middle", 1.00),
        ("f_ring", 1.12),
        ("f_pinky", 1.22),
    )
    for prefix, mult in finger_specs:
        for seg, seg_w in (("01", 0.82), ("02", 1.05), ("03", 0.72)):
            bname = _find_bone_name(arm, (f"{prefix}.{seg}.{s}",))
            if bname is not None:
                pb = arm.pose.bones[bname]
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(curl_deg * mult * seg_w), 0.0, 0.0), "XYZ")
                if frame is not None:
                    pb.keyframe_insert("rotation_euler", frame=frame)

    for seg, seg_w in (("01", 0.45), ("02", 0.90), ("03", 0.85)):
        bname = _find_bone_name(arm, (f"thumb.{seg}.{s}",))
        if bname is not None:
            pb = arm.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            ang = thumb_curl_deg * (1.25 if pinch_index else 1.0) * seg_w
            pb.rotation_euler = Euler((math.radians(ang), 0.0, 0.0), "XYZ")
            if frame is not None:
                pb.keyframe_insert("rotation_euler", frame=frame)


def _basis_from_dir_pole(y_dir: Vector, pole_z: Vector) -> Matrix:
    """Build orthonormal right-handed 3x3 basis with column Y=`y_dir`, column Z aligned toward `pole_z`."""
    y_ax = y_dir.normalized()
    z_ax = pole_z - y_ax * pole_z.dot(y_ax)
    if z_ax.length < 1e-6:
        ref = Vector((0.0, 0.0, 1.0)) if abs(y_ax.z) < 0.85 else Vector((1.0, 0.0, 0.0))
        z_ax = ref - y_ax * ref.dot(y_ax)
    z_ax.normalize()
    x_ax = y_ax.cross(z_ax).normalized()
    return Matrix((x_ax, y_ax, z_ax)).transposed()


def _set_pose_quat_cont(
    pb: bpy.types.PoseBone,
    q_new: Quaternion,
    prev_quats: dict[str, Quaternion],
    frame: int | None = None,
) -> None:
    """Assign continuous-hemisphere quaternion to a pose bone so F-curve interpolation never flips 360°."""
    pb.rotation_mode = "QUATERNION"
    q_clean = q_new.normalized()
    prev = prev_quats.get(pb.name)
    if prev is not None and prev.dot(q_clean) < 0.0:
        q_clean = -q_clean
    prev_quats[pb.name] = q_clean.copy()
    pb.rotation_quaternion = q_clean
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)


def _pose_mpfb_bone_abs_rig(
    rig: bpy.types.Object,
    bone_name: str,
    r_target_rig: Matrix,
    prev_quats: dict[str, Quaternion],
    frame: int | None = None,
) -> None:
    """Set an MPFB2 pose bone to exact absolute rig-space rotation `r_target_rig`."""
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    m_rest = pb.bone.matrix_local.to_3x3()
    if pb.parent is not None:
        r_parent_rig = pb.parent.matrix.to_3x3().normalized() @ pb.parent.bone.matrix_local.to_3x3().inverted()
        r_rel = r_parent_rig.inverted() @ r_target_rig
    else:
        r_rel = r_target_rig
    q_local = (m_rest.inverted() @ r_rel @ m_rest).to_quaternion()
    _set_pose_quat_cont(pb, q_local, prev_quats, frame=frame)
