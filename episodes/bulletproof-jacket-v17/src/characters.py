"""
characters.py — V17 Real-Asset Character Rigging, Cleanup & Somatic Acting Animator
for `bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet".

Primary Cast (Zero Boxy `bmesh` Law):
  - Hero Defender (`DEFENDER_POS = (1.35, 0.0, 0.0)`):
      Blendkit PKO Studio 4K Rigify SWAT/Police Officer (`b176584e-0412-4876-80b2-1143545e09b6`)
      with embedded sniper rifle meshes hidden, facing front-3/4 `(-0.78, -0.62, 0.0)`,
      Rigify FK arms posed into tense tactical guard (Beat 1B/1C), kinetic chest recoil (Beat 6A),
      smoking flat-slug pluck (`f=2115..2160`) & confident flick (`f=2190..2220`), plus live
      circular chest X-Ray Peephole wired to `Vest`/`Shirt` meshes for Beat 1C (`f=204..300`).
  - Shooter (`SHOOTER_POS = (-1.65, 0.0, 0.0)`):
      Blendkit PKO Studio 4K Rigify Tactical Soldier (`cd70a399-0cc5-4829-85f6-902239bd6bcb`)
      with built-in `TAC_50` sniper rifle hidden, facing `+X` toward Defender, Rigify FK arms
      posed in shoulder-aiming AK-47 stance with crisp recoil kickback on `f=28..36`.

Automatic Fallback:
  - Seamless fallback to MPFB2 + official MakeHuman `.mhclo` tactical garments
    (`mindfront_tactical_vest_male`, `elvs_male_shirt_untucked_bd1`,
    `elvs_emt_uniform_pants_male`, `toigo_gloves_short`, `mindfront_shoes_biker_boots_male`)
    with AgX warm skin grading, `UnderClothes_Shrink (-0.011)`, photoreal eyes, and full acting.

Stage 2 Speed Optimization:
  - Both Stage 1 characters are hidden (`hide_render = True`, `hide_viewport = True`,
    `CONSTANT` keyframes) throughout Stage 2 (`f=301..2040`).
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

# Ensure both episode `src/` and shared repo `src/` are importable under Blender/Modal
_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR)):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import bpj_contract as C  # noqa: E402
import bpj_materials  # noqa: E402
import cc0_assets as cc0  # noqa: E402

# ── Constants & Classification Tokens ──
TARGET_HEIGHT_M = 1.80
DEFENDER_TARGET_FWD_XY = (-0.78, -0.62)  # Front-3/4 toward -X & camera -Y
SHOOTER_TARGET_FWD_XY = (1.00, 0.00)     # Facing +X toward Defender

# Tokens identifying embedded sniper rifle meshes to strip permanently from PKO characters
_EMBEDDED_WEAPON_TOKENS = (
    "tac_50",
    "tac50",
    "tac-50",
    "rifle",
    "sniper",
    "scop",
    "scope",
    "magazine",
    "bipod",
    "silencer",
    "suppressor",
    "gun",
    "weapon",
    "muzzle",
    "rifle_barrel",
)
# Protective allowlist so tactical vest/body/gear are never misclassified as embedded rifle parts
_PROTECTED_HUMAN_TOKENS = (
    "vest",
    "shirt",
    "pant",
    "trouser",
    "boot",
    "shoe",
    "glove",
    "helmet",
    "head",
    "body",
    "face",
    "eye",
    "hair",
    "beard",
    "teeth",
    "tongue",
    "pouch",
    "holster",
    "belt",
    "armor",
    "plate",
    "carrier",
    "jacket",
    "uniform",
    "hand",
    "skin",
)
# Tokens identifying chest garments/torso eligible for Beat 1C circular X-Ray Peephole
_PEEPHOLE_TARGET_TOKENS = (
    "vest",
    "plate",
    "armor",
    "carrier",
    "kevlar",
    "shirt",
    "tshirt",
    "t_shirt",
    "top",
    "jacket",
    "uniform",
    "torso",
    "chest",
    "pouch",
    "rig",
    "body",
)
_PEEPHOLE_EXCLUDE_TOKENS = (
    "eye",
    "cornea",
    "lash",
    "brow",
    "hair",
    "helmet",
    "hat",
    "cap",
    "boot",
    "shoe",
    "glove",
    "hand",
    "pant",
    "trouser",
    "teeth",
    "tongue",
    "glass",
    "goggle",
)
_WIDGET_PREFIXES = ("WGT-", "WGT_", "CS_", "WGTS_")


# ─────────────────────────────────────────────────────────────────────────────
# 1. Blender 5.3.0 Slotted-Action, Hierarchy & Keyframe Utilities
# ─────────────────────────────────────────────────────────────────────────────

def iter_action_fcurves(action: Any) -> list[Any]:
    """Iterate F-curves cleanly across both Blender 5.3 Slotted Actions and legacy Actions."""
    if action is None:
        return []
    out: list[Any] = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    out.extend(list(getattr(bag, "fcurves", [])))
    if not out and hasattr(action, "fcurves"):
        try:
            out.extend(list(action.fcurves))
        except Exception:
            pass
    return out


def _set_fcurve_constant(obj: Any, data_path: str) -> None:
    """Force CONSTANT interpolation on all keyframes matching `data_path` (Blender 5.3 safe)."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        if fc.data_path == data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def _set_fcurve_constant_at_frames(obj: Any, frames: set[int]) -> None:
    """Set CONSTANT interpolation at exact hard-cut keyframes to prevent cross-cut motion-blur smear."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in frames:
                kp.interpolation = "CONSTANT"


def _collect_descendants(root: bpy.types.Object) -> list[bpy.types.Object]:
    """Collect `root` and all recursive children in deterministic breadth-first order."""
    out: list[bpy.types.Object] = []
    queue: list[bpy.types.Object] = [root]
    seen: set[int] = set()
    while queue:
        cur = queue.pop(0)
        ptr = cur.as_pointer()
        if ptr in seen:
            continue
        seen.add(ptr)
        out.append(cur)
        queue.extend(list(cur.children))
    return out


def _is_widget_object(obj: bpy.types.Object) -> bool:
    return obj.name.upper().startswith(_WIDGET_PREFIXES)


def _is_embedded_weapon_mesh(obj: bpy.types.Object) -> bool:
    """Detect embedded sniper rifle meshes (`TAC_50` / `Rifle` / `Scop` / `Magazine`) by object or material name."""
    if obj.type != "MESH":
        return False
    obj_low = obj.name.lower()
    mat_names = [
        slot.material.name.lower()
        for slot in getattr(obj, "material_slots", [])
        if slot.material is not None
    ]
    all_tags = [obj_low] + mat_names

    # Direct unequivocal rifle/sniper tokens override everything
    strong_weapon_tokens = ("tac_50", "tac50", "tac-50", "sniper", "rifle", "bipod", "silencer", "suppressor")
    if any(tok in tag for tag in all_tags for tok in strong_weapon_tokens):
        return True

    # Secondary weapon tokens (`scop`, `magazine`, `gun`, `weapon`, `muzzle`): guard against human/vest parts
    if any(tok in obj_low for tok in _PROTECTED_HUMAN_TOKENS):
        return False
    return any(tok in tag for tag in all_tags for tok in _EMBEDDED_WEAPON_TOKENS)


def _hide_embedded_weapons(root: bpy.types.Object) -> list[bpy.types.Object]:
    """Permanently hide any embedded sniper rifle/scope/magazine meshes under `root`."""
    hidden: list[bpy.types.Object] = []
    for obj in _collect_descendants(root):
        if _is_widget_object(obj):
            obj.hide_render = True
            obj.hide_viewport = True
            continue
        if _is_embedded_weapon_mesh(obj):
            obj.hide_render = True
            obj.hide_viewport = True
            hidden.append(obj)
            print(f"[Characters Cleanup] Permanently hid embedded weapon mesh: {obj.name}")
    return hidden


def _set_eye_and_lash_shadow_flags(root: bpy.types.Object, excluded: set[int]) -> None:
    """Apply V17 eye shadow-free rule on dedicated eye/cornea/eyelash meshes."""
    for obj in _collect_descendants(root):
        if obj.type != "MESH" or obj.as_pointer() in excluded or _is_widget_object(obj):
            continue
        low = obj.name.lower()
        if any(tok in low for tok in ("eye", "cornea", "lash", "sclera", "iris")) and "brow" not in low:
            if not any(tok in low for tok in ("body", "head", "face", "vest", "shirt")):
                try:
                    obj.visible_shadow = False
                except Exception:
                    pass


def _find_primary_armature(root: bpy.types.Object) -> bpy.types.Object | None:
    """Locate the main Armature object under `root` (most bones wins)."""
    arms = [o for o in _collect_descendants(root) if o.type == "ARMATURE"]
    if not arms:
        return None
    arms.sort(key=lambda a: len(getattr(a.data, "bones", [])), reverse=True)
    return arms[0]


def _clear_imported_actions_and_reset_pose(root: bpy.types.Object, arm: bpy.types.Object | None) -> None:
    """Clear any baked `T_pose` or stray animation actions and reset pose bones cleanly."""
    for obj in _collect_descendants(root):
        if getattr(obj, "animation_data", None) is not None:
            obj.animation_data_clear()
    if arm is not None and arm.pose is not None:
        for pb in arm.pose.bones:
            pb.location = Vector((0.0, 0.0, 0.0))
            pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
            pb.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
            pb.scale = Vector((1.0, 1.0, 1.0))


def _visible_human_meshes(root: bpy.types.Object, excluded: set[int]) -> list[bpy.types.Object]:
    return [
        o for o in _collect_descendants(root)
        if o.type == "MESH"
        and o.as_pointer() not in excluded
        and not _is_widget_object(o)
        and not o.hide_render
    ]


def _world_bounds_of_meshes(meshes: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m_obj in meshes:
        for corner in m_obj.bound_box:
            w = m_obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, w.x)
            min_v.y = min(min_v.y, w.y)
            min_v.z = min(min_v.z, w.z)
            max_v.x = max(max_v.x, w.x)
            max_v.y = max(max_v.y, w.y)
            max_v.z = max(max_v.z, w.z)
    return min_v, max_v


def _renormalize_human_height_and_ground(
    root: bpy.types.Object,
    meshes: list[bpy.types.Object],
    target_height_m: float = TARGET_HEIGHT_M,
) -> float:
    """
    Re-normalize vertical height strictly from visible human meshes (after hiding rifles &
    clearing T-pose actions!) so standing height equals `target_height_m` (1.80 m),
    feet rest cleanly at `Z = 0.0`, and torso XY centers on `(0, 0)` under `root`.
    """
    if not meshes:
        return target_height_m

    root.location = Vector((0.0, 0.0, 0.0))
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    min_v, max_v = _world_bounds_of_meshes(meshes)
    cur_h = max_v.z - min_v.z
    if 0.25 < cur_h < 6.0 and abs(cur_h - target_height_m) > 1e-4:
        mul = target_height_m / cur_h
        root.scale = Vector((root.scale.x * mul, root.scale.y * mul, root.scale.z * mul))
        bpy.context.view_layer.update()
        min_v, max_v = _world_bounds_of_meshes(meshes)

    cx = 0.5 * (min_v.x + max_v.x)
    cy = 0.5 * (min_v.y + max_v.y)
    cz = min_v.z
    sx = root.scale.x if abs(root.scale.x) > 1e-6 else 1.0
    sy = root.scale.y if abs(root.scale.y) > 1e-6 else 1.0
    sz = root.scale.z if abs(root.scale.z) > 1e-6 else 1.0

    for child in list(root.children):
        child.location.x -= cx / sx
        child.location.y -= cy / sy
        child.location.z -= cz / sz

    bpy.context.view_layer.update()
    min_v2, max_v2 = _world_bounds_of_meshes(meshes)
    final_h = max_v2.z - min_v2.z
    print(
        f"[Characters Scale] '{root.name}': height={final_h:.3f}m "
        f"(z=[{min_v2.z:.3f}, {max_v2.z:.3f}], cx={0.5*(min_v2.x+max_v2.x):.3f}, cy={0.5*(min_v2.y+max_v2.y):.3f})"
    )
    return final_h


def _find_bone_name(arm: bpy.types.Object | None, candidates: tuple[str, ...]) -> str | None:
    """Resolve a bone name by exact match first, then case-insensitive match."""
    if arm is None or arm.pose is None:
        return None
    pbones = arm.pose.bones
    for c in candidates:
        if c in pbones:
            return c
    lower_map = {b.name.lower(): b.name for b in pbones}
    for c in candidates:
        hit = lower_map.get(c.lower())
        if hit is not None:
            return hit
    return None


def _detect_rest_forward_xy(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    meshes: list[bpy.types.Object],
) -> tuple[float, float]:
    """
    Detect a freshly normalized character's rest facing direction in world XY before yaw rotation.
    Inspects face/eye/toe bones AND eye/head mesh bounds relative to torso center, snapping to
    the nearest canonical rest axis (`-Y`, `+Y`, `+X`, `-X`) so asymmetrical pouches never skew yaw.
    """
    votes: list[Vector] = []

    # 1. Armature bone geometric signals (eyes/jaw/nose relative to head; toes relative to heels)
    if arm is not None and arm.data is not None:
        mw = arm.matrix_world
        head_b = _find_bone_name(arm, ("head", "DEF-head", "DEF-spine.006", "spine.006", "Head", "mixamorig:Head"))
        face_candidates = (
            "eyes", "eye.L", "eye.R", "MCH-eye.L", "MCH-eye.R", "DEF-eye.L",
            "jaw_master", "jaw", "DEF-jaw", "nose", "DEF-nose", "nose_master",
        )
        if head_b is not None:
            hb = arm.data.bones[head_b]
            head_pos = mw @ (0.5 * (hb.head_local + hb.tail_local))
            for fc in face_candidates:
                fb_name = _find_bone_name(arm, (fc,))
                if fb_name is not None:
                    fb = arm.data.bones[fb_name]
                    fpos = mw @ fb.head_local
                    dv = Vector((fpos.x - head_pos.x, fpos.y - head_pos.y, 0.0))
                    if dv.length > 0.015:
                        votes.append(dv.normalized())
        # Toe bones point forward from ankles/feet
        for toe_c, foot_c in (
            (("toe.L", "DEF-toe.L", "toe_fk.L"), ("foot_fk.L", "DEF-foot.L", "foot.L")),
            (("toe.R", "DEF-toe.R", "toe_fk.R"), ("foot_fk.R", "DEF-foot.R", "foot.R")),
        ):
            tb_n = _find_bone_name(arm, toe_c)
            ft_n = _find_bone_name(arm, foot_c)
            if tb_n is not None and ft_n is not None:
                tp = mw @ arm.data.bones[tb_n].tail_local
                fp = mw @ arm.data.bones[ft_n].head_local
                dv = Vector((tp.x - fp.x, tp.y - fp.y, 0.0))
                if dv.length > 0.03:
                    votes.append(dv.normalized() * 1.5)

    # 2. Eye mesh centroid relative to head/torso center
    eye_meshes = [
        m for m in meshes
        if any(tok in m.name.lower() for tok in ("eye", "cornea", "iris", "lash", "goggle", "glass"))
        and "brow" not in m.name.lower()
    ]
    if eye_meshes and meshes:
        min_all, max_all = _world_bounds_of_meshes(meshes)
        torso_cx = 0.5 * (min_all.x + max_all.x)
        torso_cy = 0.5 * (min_all.y + max_all.y)
        emin, emax = _world_bounds_of_meshes(eye_meshes)
        ecx = 0.5 * (emin.x + emax.x)
        ecy = 0.5 * (emin.y + emax.y)
        dv = Vector((ecx - torso_cx, ecy - torso_cy, 0.0))
        if dv.length > 0.015:
            votes.append(dv.normalized() * 1.5)

    if not votes:
        return (0.0, -1.0)  # Canonical Blender Rigify & MPFB2 rest facing is -Y

    avg = Vector((0.0, 0.0, 0.0))
    for v in votes:
        avg += v
    if avg.length < 1e-4:
        return (0.0, -1.0)
    avg.normalize()

    # Snap cleanly to dominant cardinal rest axis (-Y, +Y, +X, -X)
    cardinals = ((0.0, -1.0), (0.0, 1.0), (1.0, 0.0), (-1.0, 0.0))
    best = max(cardinals, key=lambda c: avg.x * c[0] + avg.y * c[1])
    print(f"[Characters Facing] '{root.name}' detected rest forward={best} (raw=({avg.x:+.2f}, {avg.y:+.2f}), votes={len(votes)})")
    return best


def _yaw_rad_from_rest_to_target(rest_xy: tuple[float, float], target_xy: tuple[float, float]) -> float:
    """Compute world Z rotation (radians) rotating `rest_xy` onto `target_xy`."""
    a_rest = math.atan2(rest_xy[1], rest_xy[0])
    a_tgt = math.atan2(target_xy[1], target_xy[0])
    diff = a_tgt - a_rest
    while diff > math.pi:
        diff -= 2.0 * math.pi
    while diff < -math.pi:
        diff += 2.0 * math.pi
    return diff


# ─────────────────────────────────────────────────────────────────────────────
# 2. Roll-Proof Rigify FK Aiming & Expressive Bone Animation Engine
# ─────────────────────────────────────────────────────────────────────────────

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

    # Strip Rigify constraint-influence drivers on arm bones so manual influence overrides stick!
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

    # Directly switch COPY_TRANSFORMS / IK constraints on ORG/MCH/DEF arm bones to FK!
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


def _char_basis_in_armature(arm: bpy.types.Object, world_fwd_xy: tuple[float, float]) -> tuple[Vector, Vector, Vector]:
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
    """
    Apply roll-proof character-space Euler rotation to any Rigify/human bone:
      - `pitch_deg > 0`: lean/look FORWARD/DOWN (around anatomical right axis)
      - `pitch_deg < 0`: recoil/tilt BACKWARD/UP
      - `yaw_deg > 0`:   turn toward character's LEFT (`+up` CCW)
      - `yaw_deg < 0`:   turn toward character's RIGHT
      - `roll_deg > 0`:  tilt top toward character's RIGHT (around `fwd` axis)
    """
    if arm is None or bone_name is None or bone_name not in arm.pose.bones:
        return
    pb = arm.pose.bones[bone_name]
    bone = arm.data.bones[bone_name]
    pb.rotation_mode = "QUATERNION"

    fwd, right, up = basis
    # Pitch around anatomical right: +pitch tilts +up toward +fwd (nod/lean forward!)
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
    """
    Exact rest-pose-invariant FK arm chain solver (works identically for T-pose, A-pose,
    any bone roll, Rigify `upper_arm_fk.L/R`, or fallback `DEF-upper_arm.L/R`!).
    Computes exact local bone quaternions so the upper arm, forearm, and hand point along
    the requested `(forward, anatomical_right, up)` directions in character space!
    """
    if arm is None or arm.pose is None:
        return
    s = "L" if side.upper().startswith("L") else "R"

    ua_name = _find_bone_name(
        arm,
        (f"upper_arm_fk.{s}", f"DEF-upper_arm.{s}", f"upperarm01.{s}", f"UpperArm.{s}"),
    )
    fa_name = _find_bone_name(
        arm,
        (f"forearm_fk.{s}", f"DEF-forearm.{s}", f"lowerarm01.{s}", f"LowerArm.{s}"),
    )
    ha_name = _find_bone_name(
        arm,
        (f"hand_fk.{s}", f"DEF-hand.{s}", f"wrist.{s}", f"Hand.{s}"),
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

        rest_dir = (bone.tail_local - bone.head_local)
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

    # Rigify individual phalanx bones (`f_index.01.L`..`f_pinky.03.L`, `thumb.01.L`..`thumb.03.L`)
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


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


# ─────────────────────────────────────────────────────────────────────────────
# 3. Hero Defender Rigify Animation (Beat 1B/1C Guard + Beat 6A Recoil/Pluck/Flick)
# ─────────────────────────────────────────────────────────────────────────────

def _animate_defender_rigify(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    world_fwd_xy: tuple[float, float],
    base_pos: tuple[float, float, float],
) -> None:
    """
    Keyframe Hero Defender's complete acting performance across Stage 1:
      - Beat 1A–1B (`f=1..186`): Tense tactical guard stance (arms down/forward, chest 100% clear!),
        breathing, slight brace anticipation, eyes locked toward shooter.
      - Beat 1C (`f=187..300`): 10,000x slow-mo freeze as bullet kisses Cordura & chest X-Ray Peephole opens.
      - Beat 6A (`f=2041..2225`): Real-speed kinetic chest-impact recoil (`f=2041..2085`),
        gloved right hand reaches to chest vest & plucks smoking flat slug (`f=2115..2160`),
        confident smirk & casual flick away (`f=2190..2220`).
      - Beat 6B (`f=2226..2280`): Holds relaxed confident survivor stance as camera whip-pans away.
    """
    # Sample dense frames during active Stage 1 windows + impact peaks (zero wasted Stage 2 keys!)
    frames_set: set[int] = {1, 28, 84, 85, 186, 187, 204, 212, 236, 300, 2040, 2041, 2225, 2226, 2280}
    frames_set.update(range(1, 301, 10))
    frames_set.update(range(85, 187, 5))
    frames_set.update(range(2041, 2090, 2))   # 2f impact recoil window
    frames_set.update(range(2090, 2226, 4))   # Smooth pluck, inspection & flick acting
    frames_set.update(range(2226, 2281, 12))
    frames = sorted(frames_set)

    # 1. Animate root recoil offset (`C.defender_recoil_offset_at(f)`)
    for f in frames:
        eff_f = 2041 if f == 2040 else f  # Match f=2040 to f=2041 so Beat 6A entry has zero motion-blur jump
        off = C.defender_recoil_offset_at(eff_f)
        root.location = Vector((base_pos[0] + off[0], base_pos[1] + off[1], base_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)
    _set_fcurve_constant_at_frames(root, {300, 2040})

    if arm is None:
        return

    basis = _char_basis_in_armature(arm, world_fwd_xy)
    chest_b = _find_bone_name(arm, ("chest", "spine_fk.003", "spine_fk.002", "DEF-spine.003", "spine03"))
    torso_b = _find_bone_name(arm, ("torso", "spine_fk.001", "DEF-spine.001", "spine01"))
    neck_b = _find_bone_name(arm, ("neck", "DEF-spine.004", "spine.004", "neck01"))
    head_b = _find_bone_name(arm, ("head", "DEF-spine.006", "spine.006", "Head"))
    jaw_b = _find_bone_name(arm, ("jaw_master", "jaw", "DEF-jaw"))
    sh_l = _find_bone_name(arm, ("shoulder.L", "clavicle.L"))
    sh_r = _find_bone_name(arm, ("shoulder.R", "clavicle.R"))
    eyes_b = _find_bone_name(arm, ("eyes",))
    lip_l = _find_bone_name(arm, ("lip.L", "lips.L"))
    lip_r = _find_bone_name(arm, ("lip.R", "lips.R"))

    # Reusable arm target presets in `(forward, anatomical_right, up)` character-space coords:
    # Guard stance: both elbows bent naturally down & forward near lower waist/ribs (chest plate 100% clear!)
    guard_l_ua = (-0.08, -0.34, -0.94)
    guard_l_fa = (0.64, -0.10, -0.76)
    guard_l_ha = (0.76, 0.04, -0.64)

    guard_r_ua = (-0.06, 0.34, -0.94)
    guard_r_fa = (0.68, 0.12, -0.72)
    guard_r_ha = (0.80, -0.02, -0.60)

    # Impact recoil chest-brace flare (`f=2041..2085`)
    recoil_l_ua = (-0.24, -0.46, -0.85)
    recoil_l_fa = (0.52, -0.24, -0.82)
    recoil_l_ha = (0.64, -0.14, -0.75)

    recoil_r_ua = (-0.22, 0.46, -0.86)
    recoil_r_fa = (0.54, 0.24, -0.80)
    recoil_r_ha = (0.66, 0.14, -0.73)

    # Right hand reaching across chest to pluck smoking flat slug (`f=2115`)
    pluck_r_ua = (0.44, 0.28, -0.85)
    pluck_r_fa = (0.56, -0.58, 0.59)
    pluck_r_ha = (0.35, -0.68, 0.64)

    # Right hand pulling slug outward toward camera-left to inspect (`f=2158..2188`)
    hold_r_ua = (0.60, 0.22, -0.77)
    hold_r_fa = (0.76, -0.16, 0.63)
    hold_r_ha = (0.84, -0.12, 0.52)

    # Right hand casual flick outward (`f=2190..2210`)
    flick_r_ua = (0.50, 0.38, -0.78)
    flick_r_fa = (0.74, 0.42, 0.52)
    flick_r_ha = (0.80, 0.50, 0.32)

    # Relaxed confident aftermath (`f=2220..2280`)
    relax_l_ua = (-0.05, -0.26, -0.96)
    relax_l_fa = (0.34, -0.14, -0.93)
    relax_l_ha = (0.38, -0.10, -0.92)

    relax_r_ua = (-0.04, 0.28, -0.96)
    relax_r_fa = (0.40, 0.14, -0.90)
    relax_r_ha = (0.45, 0.10, -0.88)

    for f in frames:
        # Lock f=2040 to exact f=2041 start pose for clean hard cut into Beat 6A
        ef = 2041.0 if f == 2040 else float(f)
        t_s = ef / float(C.FPS)

        # Breathing slows 10,000x during Beat 1C peephole
        if ef <= 204.0:
            breath = math.sin(t_s * 2.2)
        elif ef <= 300.0:
            breath = math.sin((204.0 / float(C.FPS)) * 2.2) + 0.05 * math.sin((ef - 204.0) * 0.04)
        else:
            breath = math.sin((t_s - 34.0) * 2.6)

        # Default Beat 1 state
        chest_pitch = 2.0 - 1.2 * breath
        chest_yaw = -5.0
        chest_roll = 0.0
        torso_pitch = 1.5
        neck_pitch = -1.0
        neck_yaw = -4.0
        head_pitch = 0.5
        head_yaw = -8.0   # Looking slightly toward incoming shooter (-X)
        head_roll = 0.0
        jaw_deg = 0.8
        smirk = 0.0
        eye_df, eye_dr, eye_du = 0.0, -0.008, 0.0

        l_ua, l_fa, l_ha = guard_l_ua, guard_l_fa, guard_l_ha
        r_ua, r_fa, r_ha = guard_r_ua, guard_r_fa, guard_r_ha
        l_curl, r_curl = 34.0, 36.0
        r_pinch = False

        if 85.0 <= ef <= 204.0:
            # Beat 1B: subtle tension brace as 7.62mm bullet closes in
            brace = _smoothstep(115.0, 195.0, ef)
            chest_pitch += 2.5 * brace
            head_pitch += 2.0 * brace
            jaw_deg = 0.8 + 1.5 * brace
        elif 204.0 < ef <= 300.0:
            # Beat 1C: frozen slow-mo impact moment (micro-tremor only)
            trem = _smoothstep(204.0, 225.0, ef)
            chest_pitch = 4.2 - 1.6 * trem
            head_pitch = 2.5 - 1.0 * trem
            jaw_deg = 2.4 + 1.2 * trem
        elif ef >= 2041.0:
            # Beat 6A/6B: Kinetic recoil -> look down & pluck smoking slug -> inspect -> smirk & flick!
            recoil_env = _smoothstep(2041.0, 2058.0, ef) * (1.0 - _smoothstep(2062.0, 2102.0, ef))
            # Head lags chest recoil by ~4 frames (somatic kinetic chain!)
            head_recoil = _smoothstep(2045.0, 2063.0, ef) * (1.0 - _smoothstep(2066.0, 2105.0, ef))
            look_chest = _smoothstep(2092.0, 2116.0, ef) * (1.0 - _smoothstep(2148.0, 2178.0, ef))
            smirk = _smoothstep(2168.0, 2196.0, ef)

            chest_pitch = -11.5 * recoil_env + 3.5 * look_chest - 1.1 * breath
            chest_yaw = -4.0 + 5.5 * recoil_env - 4.0 * look_chest + 3.0 * smirk
            chest_roll = 2.5 * recoil_env
            torso_pitch = -3.5 * recoil_env + 1.0 * look_chest

            neck_pitch = -6.0 * head_recoil + 8.0 * look_chest - 1.5 * smirk
            neck_yaw = -2.0 + 3.0 * recoil_env + 4.0 * smirk
            head_pitch = -7.5 * head_recoil + 13.0 * look_chest - 2.5 * smirk
            head_yaw = -6.0 + 4.0 * head_recoil - 6.0 * look_chest + 9.0 * smirk
            head_roll = -3.0 * head_recoil + 4.5 * smirk

            # Impact exhale jaw open (<= 10 deg) then relaxed smirk close
            jaw_deg = 9.5 * head_recoil + 0.8 * (1.0 - head_recoil)
            # Eye saccades lead head turns by ~5 frames!
            eye_down = _smoothstep(2087.0, 2108.0, ef) * (1.0 - _smoothstep(2143.0, 2170.0, ef))
            eye_cam = _smoothstep(2162.0, 2186.0, ef)
            eye_du = -0.020 * eye_down + 0.004 * eye_cam
            eye_dr = -0.008 + 0.014 * eye_cam

            # Left arm: brace flare -> settle to relaxed hip guard
            l_settle = _smoothstep(2085.0, 2145.0, ef)
            l_base_ua = _lerp3(guard_l_ua, relax_l_ua, l_settle)
            l_base_fa = _lerp3(guard_l_fa, relax_l_fa, l_settle)
            l_base_ha = _lerp3(guard_l_ha, relax_l_ha, l_settle)
            l_ua = _lerp3(l_base_ua, recoil_l_ua, recoil_env)
            l_fa = _lerp3(l_base_fa, recoil_l_fa, recoil_env)
            l_ha = _lerp3(l_base_ha, recoil_l_ha, recoil_env)
            l_curl = _lerp(32.0, 20.0, l_settle) - 16.0 * recoil_env

            # Right arm: recoil -> reach chest & pluck (f=2115) -> pull out & inspect (f=2158) -> flick (f=2190..2210) -> relax
            if ef <= 2088.0:
                r_ua = _lerp3(guard_r_ua, recoil_r_ua, recoil_env)
                r_fa = _lerp3(guard_r_fa, recoil_r_fa, recoil_env)
                r_ha = _lerp3(guard_r_ha, recoil_r_ha, recoil_env)
                r_curl = 34.0 - 18.0 * recoil_env
            elif ef <= 2115.0:
                u = _smoothstep(2088.0, 2115.0, ef)
                r_ua = _lerp3(guard_r_ua, pluck_r_ua, u)
                r_fa = _lerp3(guard_r_fa, pluck_r_fa, u)
                r_ha = _lerp3(guard_r_ha, pluck_r_ha, u)
                r_curl = _lerp(28.0, 42.0, u)
                r_pinch = u > 0.55
            elif ef <= 2158.0:
                u = _smoothstep(2115.0, 2158.0, ef)
                r_ua = _lerp3(pluck_r_ua, hold_r_ua, u)
                r_fa = _lerp3(pluck_r_fa, hold_r_fa, u)
                r_ha = _lerp3(pluck_r_ha, hold_r_ha, u)
                r_curl = 42.0
                r_pinch = True
            elif ef <= 2190.0:
                r_ua, r_fa, r_ha = hold_r_ua, hold_r_fa, hold_r_ha
                r_curl = 40.0
                r_pinch = True
            elif ef <= 2208.0:
                u = _smoothstep(2190.0, 2208.0, ef)
                r_ua = _lerp3(hold_r_ua, flick_r_ua, u)
                r_fa = _lerp3(hold_r_fa, flick_r_fa, u)
                r_ha = _lerp3(hold_r_ha, flick_r_ha, u)
                r_curl = _lerp(40.0, 10.0, u)
                r_pinch = False
            else:
                u = _smoothstep(2208.0, 2248.0, ef)
                r_ua = _lerp3(flick_r_ua, relax_r_ua, u)
                r_fa = _lerp3(flick_r_fa, relax_r_fa, u)
                r_ha = _lerp3(flick_r_ha, relax_r_ha, u)
                r_curl = _lerp(10.0, 22.0, u)

        # Apply spine, head & shoulder acting
        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=torso_pitch, yaw_deg=0.0, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=chest_pitch, yaw_deg=chest_yaw, roll_deg=chest_roll, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=neck_pitch, yaw_deg=neck_yaw, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=head_pitch, yaw_deg=head_yaw, roll_deg=head_roll, frame=f)

        # Subtle clavicle elevation coupling when right arm raises for pluck/inspect
        r_sh_elev = 5.5 if (2100.0 <= ef <= 2212.0) else 0.0
        _set_rig_bone_arm_euler(arm, sh_l, basis, pitch_deg=0.0, yaw_deg=0.0, roll_deg=-2.0, frame=f)
        _set_rig_bone_arm_euler(arm, sh_r, basis, pitch_deg=0.0, yaw_deg=0.0, roll_deg=2.0 - r_sh_elev, frame=f)

        # Jaw, eyes & subtle smirk
        _set_rig_bone_arm_euler(arm, jaw_b, basis, pitch_deg=max(0.0, min(12.0, jaw_deg)), frame=f)
        _set_rig_bone_arm_loc(arm, eyes_b, basis, df=eye_df, dr=eye_dr, du=eye_du, frame=f)
        if smirk > 0.0 or ef >= 2041.0:
            _set_rig_bone_arm_loc(arm, lip_l, basis, df=-0.002 * smirk, dr=-0.002 * smirk, du=0.0035 * smirk, frame=f)
            _set_rig_bone_arm_loc(arm, lip_r, basis, df=-0.001 * smirk, dr=0.0015 * smirk, du=0.0020 * smirk, frame=f)

        # Exact roll-proof FK arms & curled hands (ZERO T-pose / ZERO A-pose!)
        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=l_curl, thumb_curl_deg=16.0, pinch_index=False, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=r_curl, thumb_curl_deg=18.0, pinch_index=r_pinch, frame=f)

    _set_fcurve_constant_at_frames(arm, {300, 2040})


# ─────────────────────────────────────────────────────────────────────────────
# 4. Shooter Rigify Animation (AK-47 Aiming Stance & Firing Kickback f=28..36)
# ─────────────────────────────────────────────────────────────────────────────

def _animate_shooter_rigify(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    world_fwd_xy: tuple[float, float],
    base_pos: tuple[float, float, float],
) -> None:
    """
    Keyframe Shooter facing `+X` in a tactical AK-47 shoulder-aiming stance with crisp
    recoil kickback on `f=28..36` (`EV["ak47_fire"] = 28`) and exact loop match `f=2280 == f=1`.
    """
    frames_set: set[int] = {1, 20, 26, 28, 30, 32, 34, 36, 42, 52, 70, 84, 300, 2040, 2041, 2226, 2280}
    frames_set.update(range(27, 41, 2))
    frames = sorted(frames_set)

    # Root firing kickback (-X backward nudge on f=28..36, identical at f=1 and f=2280)
    for f in frames:
        ef = 1.0 if f in (2040, 2280) else float(f)
        kick = _smoothstep(27.0, 32.0, ef) * (1.0 - _smoothstep(34.0, 52.0, ef))
        root.location = Vector((base_pos[0] - 0.024 * kick, base_pos[1], base_pos[2]))
        root.keyframe_insert("location", frame=f)
    _set_fcurve_constant_at_frames(root, {300, 2040})

    if arm is None:
        return

    basis = _char_basis_in_armature(arm, world_fwd_xy)
    chest_b = _find_bone_name(arm, ("chest", "spine_fk.003", "spine_fk.002", "DEF-spine.003", "spine03"))
    torso_b = _find_bone_name(arm, ("torso", "spine_fk.001", "DEF-spine.001", "spine01"))
    neck_b = _find_bone_name(arm, ("neck", "DEF-spine.004", "spine.004", "neck01"))
    head_b = _find_bone_name(arm, ("head", "DEF-spine.006", "spine.006", "Head"))
    sh_l = _find_bone_name(arm, ("shoulder.L", "clavicle.L"))
    sh_r = _find_bone_name(arm, ("shoulder.R", "clavicle.R"))

    # Rifle-shouldering arm vectors in `(forward, anatomical_right, up)` space
    # Right arm: tucked into pistol grip/trigger; Left arm: reaching forward to AK-47 handguard
    aim_r_ua = (0.72, 0.34, -0.60)
    aim_r_fa = (0.76, -0.44, 0.48)
    aim_r_ha = (0.86, -0.22, 0.46)

    aim_l_ua = (0.84, -0.14, -0.52)
    aim_l_fa = (0.88, 0.36, 0.31)
    aim_l_ha = (0.92, 0.24, 0.31)

    kick_r_ua = (0.68, 0.36, -0.54)
    kick_r_fa = (0.72, -0.42, 0.56)
    kick_r_ha = (0.82, -0.20, 0.54)

    kick_l_ua = (0.82, -0.14, -0.46)
    kick_l_fa = (0.84, 0.34, 0.42)
    kick_l_ha = (0.88, 0.22, 0.42)

    for f in frames:
        ef = 1.0 if f in (2040, 2280) else float(f)
        kick = _smoothstep(27.0, 32.0, ef) * (1.0 - _smoothstep(34.0, 52.0, ef))
        head_kick = _smoothstep(29.0, 34.0, ef) * (1.0 - _smoothstep(36.0, 54.0, ef))

        # Slight forward combat crouch + crisp recoil pitch back on fire
        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=4.5 - 2.0 * kick, yaw_deg=-10.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=5.0 - 6.5 * kick, yaw_deg=-12.0 + 3.5 * kick, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=4.0 - 3.5 * head_kick, yaw_deg=10.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=6.0 - 4.0 * head_kick, yaw_deg=12.0, roll_deg=7.0, frame=f)
        _set_rig_bone_arm_euler(arm, sh_l, basis, pitch_deg=0.0, yaw_deg=4.0, roll_deg=-3.0, frame=f)
        _set_rig_bone_arm_euler(arm, sh_r, basis, pitch_deg=0.0, yaw_deg=-5.0, roll_deg=4.0, frame=f)

        r_ua = _lerp3(aim_r_ua, kick_r_ua, kick)
        r_fa = _lerp3(aim_r_fa, kick_r_fa, kick)
        r_ha = _lerp3(aim_r_ha, kick_r_ha, kick)
        l_ua = _lerp3(aim_l_ua, kick_l_ua, kick)
        l_fa = _lerp3(aim_l_fa, kick_l_fa, kick)
        l_ha = _lerp3(aim_l_ha, kick_l_ha, kick)

        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, frame=f)
        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=48.0, thumb_curl_deg=26.0, pinch_index=True, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=44.0, thumb_curl_deg=22.0, pinch_index=False, frame=f)

    _set_fcurve_constant_at_frames(arm, {300, 2040})


# ─────────────────────────────────────────────────────────────────────────────
# 5. Live Chest X-Ray Peephole Wiring (Beat 1C) & Material Polishing
# ─────────────────────────────────────────────────────────────────────────────

def _is_peephole_mesh(obj: bpy.types.Object) -> bool:
    """Identify Defender `Vest`, `Shirt`, and chest/torso meshes for Beat 1C circular X-Ray Peephole."""
    if obj.type != "MESH":
        return False
    low = obj.name.lower()
    if any(ex in low for ex in _PEEPHOLE_EXCLUDE_TOKENS):
        return False
    mat_names = [
        slot.material.name.lower()
        for slot in getattr(obj, "material_slots", [])
        if slot.material is not None
    ]
    all_tags = [low] + mat_names
    return any(tok in tag for tag in all_tags for tok in _PEEPHOLE_TARGET_TOKENS)


def _wire_defender_materials_and_peephole(
    defender_root: bpy.types.Object,
    visible_meshes: list[bpy.types.Object],
    peephole_empty: bpy.types.Object | None,
) -> list[bpy.types.Object]:
    """Polish PKO materials and apply live circular chest X-Ray Peephole to Defender Vest & Shirt."""
    if hasattr(bpj_materials, "polish_pko_character_materials"):
        try:
            bpj_materials.polish_pko_character_materials(defender_root)
        except Exception as err:
            print(f"[Characters Warning] polish_pko_character_materials failed: {err}")

    peephole_meshes: list[bpy.types.Object] = []
    if peephole_empty is None or not hasattr(bpj_materials, "apply_peephole_xray_to_object"):
        return peephole_meshes

    for m_obj in visible_meshes:
        if _is_peephole_mesh(m_obj):
            try:
                bpj_materials.apply_peephole_xray_to_object(m_obj, peephole_empty)
                peephole_meshes.append(m_obj)
            except Exception as err:
                print(f"[Characters Warning] apply_peephole_xray_to_object({m_obj.name}) failed: {err}")

    # Safety net: if PKO mesh names were generic (e.g. `Mesh_001`) and none matched keywords,
    # apply peephole to meshes whose world bbox overlaps the chest hit height Z=1.37m.
    if not peephole_meshes:
        for m_obj in visible_meshes:
            low = m_obj.name.lower()
            if any(ex in low for ex in _PEEPHOLE_EXCLUDE_TOKENS):
                continue
            bmin, bmax = _world_bounds_of_meshes([m_obj])
            if bmin.z <= 1.37 <= bmax.z:
                try:
                    bpj_materials.apply_peephole_xray_to_object(m_obj, peephole_empty)
                    peephole_meshes.append(m_obj)
                except Exception as err:
                    print(f"[Characters Warning] fallback peephole on {m_obj.name} failed: {err}")

    print(
        f"[Characters Peephole] Wired live Beat-1C chest X-Ray Peephole on {len(peephole_meshes)} meshes: "
        f"{[m.name for m in peephole_meshes]}"
    )
    return peephole_meshes


# ─────────────────────────────────────────────────────────────────────────────
# 6. Automatic MPFB2 + Real MakeHuman `.mhclo` Tactical Soldier Fallback
# ─────────────────────────────────────────────────────────────────────────────

def _warm_grade_mpfb_skin_v17(body_obj: bpy.types.Object | None) -> None:
    """Apply V17 mandatory AgX warm skin grading (`Gamma 1.16 -> HSV(0.495, 1.16, 0.84)`)."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    visited: set[int] = set()

    def _walk(nt: Any) -> None:
        if nt is None:
            return
        ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
        if ptr in visited:
            return
        visited.add(ptr)
        for node in list(nt.nodes):
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src_link = bc.links[0]
                    src_sock = src_link.from_socket
                    if not getattr(src_sock.node, "name", "").startswith("AgX_SkinWarm_"):
                        nt.links.remove(src_link)
                        gam = nt.nodes.new("ShaderNodeGamma")
                        gam.name = "AgX_SkinWarm_Gamma"
                        gam.inputs["Gamma"].default_value = 1.16
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = 0.495
                        hsv.inputs["Saturation"].default_value = 1.16
                        hsv.inputs["Value"].default_value = 0.84
                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.28
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)

    for slot in body_obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


def _apply_underclothes_shrink_v17(body_obj: bpy.types.Object) -> None:
    """
    Add `UnderClothes_Shrink (-0.011)` Displace modifier BEFORE `ARMATURE` on torso, legs,
    and `upperarm`/`lowerarm` (stopping cleanly before `wrist`/`hand`/`neck`) so clothes never clip.
    """
    if body_obj is None or body_obj.type != "MESH":
        return
    shrink_tokens = (
        "spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm",
        "upperleg", "lowerleg", "thigh", "shin", "hip",
    )
    exclude_tokens = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")

    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    selected_vg_indices = {
        g.index for g in body_obj.vertex_groups
        if any(t in g.name.lower() for t in shrink_tokens)
        and not any(ex in g.name.lower() for ex in exclude_tokens)
    }
    if not selected_vg_indices:
        return
    for v in body_obj.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in selected_vg_indices)
        if w > 0.15:
            vg.add([v.index], min(1.0, w), "REPLACE")

    mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.vertex_group = vg.name
    mod.strength = -0.011
    mod.mid_level = 0.0
    # Move Displace BEFORE Armature modifier
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        try:
            body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_idx)
        except Exception:
            pass


def _ensure_mpfb_packs_installed() -> None:
    """Ensure official MakeHuman tactical packs are cached & installed into MPFB2."""
    try:
        pack_dir = cc0.ensure_makehuman_packs(
            ("equipment03", "shirts02", "suits03", "gloves01", "shoes03", "bodyparts05")
        )
        os.environ["MPFB_PACKS_DIR"] = str(pack_dir)
        import install_mpfb_packs  # type: ignore

        install_mpfb_packs.main()
    except Exception as err:
        print(f"[Characters MPFB2 Notice] Pack auto-install notice: {err}")


def _link_hierarchy_to_collection(root: bpy.types.Object, col: bpy.types.Collection) -> None:
    for obj in _collect_descendants(root):
        if col not in obj.users_collection:
            col.objects.link(obj)


def _build_mpfb_soldier_fallback(
    role: str,
    root_name: str,
    col: bpy.types.Collection,
    world_pos: tuple[float, float, float],
    target_fwd_xy: tuple[float, float],
    peephole_empty: bpy.types.Object | None,
) -> dict[str, Any]:
    """
    Seamless V17 MPFB2 fallback dressed in 100% real sculpted MakeHuman `.mhclo` tactical
    garments (`mindfront_tactical_vest_male`, `elvs_male_shirt_untucked_bd1`,
    `elvs_emt_uniform_pants_male`, `toigo_gloves_short`, `mindfront_shoes_biker_boots_male`).
    """
    import mpfb_characters as mpfb  # noqa: E402

    _ensure_mpfb_packs_installed()
    yaw_deg = math.degrees(_yaw_rad_from_rest_to_target((0.0, -1.0), target_fwd_xy))
    is_defender = role == "defender"

    cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.56 if is_defender else 0.58,
        "muscle": 0.62,
        "weight": 0.50,
        "height": 0.60,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.14, 0.10, 0.07),
        "hair_tint_fac": 0.45,
        "vest_assets": ["mindfront_tactical_vest_male.mhclo", "mindfront_tactical_vest.mhclo"],
        "vest_tint_rgb": (0.12, 0.14, 0.16) if is_defender else (0.18, 0.20, 0.14),
        "vest_tint_fac": 0.45,
        "vest_roughness": 0.78,
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.18, 0.22, 0.26) if is_defender else (0.24, 0.24, 0.18),
        "shirt_tint_fac": 0.50,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.16, 0.18, 0.20) if is_defender else (0.24, 0.22, 0.17),
        "pants_tint_fac": 0.45,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
    }

    actor = mpfb.create_realistic_scientist(
        name=f"{role.capitalize()}_MPFB",
        floor_z=world_pos[2],
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

    # Equip real sculpted tactical gloves (`toigo_gloves_short`)
    try:
        HumanService, _TargetService, AssetService, _HOP = mpfb.enable_mpfb2()
        glove_path, _ = mpfb._find_best_asset(
            AssetService, ("clothes",), ["toigo_gloves_short.mhclo", "toigo_gloves_short"]
        )
        if glove_path:
            glove_obj = HumanService.add_mhclo_asset(
                glove_path,
                body,
                asset_type="Clothes",
                subdiv_levels=0,
                material_type="MAKESKIN",
                set_up_rigging=True,
                interpolate_weights=True,
            )
            equipped["Gloves"] = glove_obj
            mpfb._tint_asset_material(glove_obj, tint_rgb=(0.12, 0.12, 0.13), mix_fac=0.65, roughness_override=0.68)
    except Exception as gerr:
        print(f"[Characters MPFB2 Warning] Glove equip skipped: {gerr}")

    # Mandatory V17 AgX warm skin grading & UnderClothes_Shrink before Armature
    _warm_grade_mpfb_skin_v17(body)
    _apply_underclothes_shrink_v17(body)

    # Parent MPFB rig under uniform root Empty placed at world_pos with target yaw
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    col.objects.link(root)
    rig.parent = root
    _link_hierarchy_to_collection(root, col)

    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ")
    root.location = Vector(world_pos)
    bpy.context.view_layer.update()

    # Animate MPFB2 rig (zero A-pose!)
    if is_defender:
        frames = sorted(
            {1, 85, 140, 186, 204, 240, 300, 2040, 2041, 2058, 2085, 2115, 2158, 2190, 2208, 2225, 2280}
        )
        for f in frames:
            ef = 2041.0 if f == 2040 else float(f)
            off = C.defender_recoil_offset_at(ef)
            root.location = Vector((world_pos[0] + off[0], world_pos[1] + off[1], world_pos[2] + off[2]))
            root.keyframe_insert("location", frame=f)

            recoil_env = _smoothstep(2041.0, 2058.0, ef) * (1.0 - _smoothstep(2062.0, 2102.0, ef))
            pluck_env = _smoothstep(2088.0, 2115.0, ef) * (1.0 - _smoothstep(2190.0, 2218.0, ef))
            smirk = _smoothstep(2168.0, 2196.0, ef)

            mpfb.apply_natural_stance(rig, frame=f, weight_shift=0.25, breath_phase=(ef / 60.0) * 2.2, knee_bend=0.08)
            mpfb.set_bone_char_rot(rig, "spine02", -10.0 * recoil_env, 0.0, 0.0, frame=f)
            mpfb.set_bone_char_rot(rig, "head", -6.0 * recoil_env + 9.0 * pluck_env, 0.0, -8.0 + 10.0 * smirk, frame=f)
            mpfb.apply_facial_acting(
                rig,
                t=ef / float(C.FPS),
                frame=f,
                jaw_open_deg=9.0 * recoil_env,
                brow_lift=-0.35 * (1.0 - smirk) + 0.15 * smirk,
                smile=0.45 * smirk,
                eye_yaw_deg=-6.0 + 8.0 * smirk,
                eye_pitch_deg=8.0 * pluck_env,
            )
            # Clavicle-coupled arms (guard stance -> recoil -> right hand chest pluck)
            mpfb.apply_arm_with_clavicle(rig, "L", (-14.0, -44.0 + 12.0 * recoil_env, 8.0), (-34.0, 0.0, 14.0), frame=f)
            r_ua = (
                _lerp(-16.0, -52.0, pluck_env),
                _lerp(44.0 - 12.0 * recoil_env, 24.0, pluck_env),
                _lerp(-8.0, 18.0, pluck_env),
            )
            r_la = (_lerp(-36.0, -86.0, pluck_env), 0.0, _lerp(-14.0, -34.0, pluck_env))
            mpfb.apply_arm_with_clavicle(rig, "R", r_ua, r_la, frame=f)
            mpfb.apply_hand_gesture(rig, "l", "shock" if recoil_env > 0.5 else "relaxed", frame=f)
            mpfb.apply_hand_gesture(rig, "r", "point" if pluck_env > 0.5 else "relaxed", frame=f)
        _set_fcurve_constant_at_frames(root, {300, 2040})
        _set_fcurve_constant_at_frames(rig, {300, 2040})
    else:
        for f in (1, 27, 32, 36, 52, 84, 300, 2040, 2041, 2280):
            ef = 1.0 if f in (2040, 2280) else float(f)
            kick = _smoothstep(27.0, 32.0, ef) * (1.0 - _smoothstep(34.0, 52.0, ef))
            root.location = Vector((world_pos[0] - 0.024 * kick, world_pos[1], world_pos[2]))
            root.keyframe_insert("location", frame=f)
            mpfb.apply_natural_stance(rig, frame=f, weight_shift=-0.3, breath_phase=0.4, knee_bend=0.14)
            mpfb.set_bone_char_rot(rig, "spine02", 4.0 - 6.0 * kick, 0.0, -10.0, frame=f)
            mpfb.set_bone_char_rot(rig, "head", 5.0 - 3.5 * kick, 6.0, 12.0, frame=f)
            mpfb.apply_arm_with_clavicle(rig, "R", (-56.0 - 5.0 * kick, 26.0, -14.0), (-82.0, 0.0, -28.0), frame=f)
            mpfb.apply_arm_with_clavicle(rig, "L", (-68.0 - 5.0 * kick, -24.0, 20.0), (-58.0, 0.0, 36.0), frame=f)
            mpfb.apply_hand_gesture(rig, "r", "point", frame=f)
            mpfb.apply_hand_gesture(rig, "l", "relaxed", frame=f)
        _set_fcurve_constant_at_frames(root, {300, 2040})
        _set_fcurve_constant_at_frames(rig, {300, 2040})

    visible_meshes = _visible_human_meshes(root, set())
    peephole_meshes: list[bpy.types.Object] = []
    if is_defender and peephole_empty is not None and hasattr(bpj_materials, "apply_peephole_xray_to_object"):
        for slot_key in ("Vest", "Shirt"):
            obj_g = equipped.get(slot_key)
            if obj_g is not None:
                try:
                    bpj_materials.apply_peephole_xray_to_object(obj_g, peephole_empty)
                    peephole_meshes.append(obj_g)
                except Exception as err:
                    print(f"[Characters MPFB2 Warning] peephole on {obj_g.name}: {err}")
        if body is not None:
            try:
                bpj_materials.apply_peephole_xray_to_object(body, peephole_empty)
                peephole_meshes.append(body)
            except Exception as err:
                print(f"[Characters MPFB2 Warning] peephole on {body.name}: {err}")

    return {
        "root": root,
        "armature": rig,
        "meshes": visible_meshes,
        "peephole_meshes": peephole_meshes,
        "hidden_weapons": [],
        "backend": "mpfb2_fallback",
    }


# ─────────────────────────────────────────────────────────────────────────────
# 7. Primary Blendkit PKO Rigify Loader + Stage 2 Visibility Optimization
# ─────────────────────────────────────────────────────────────────────────────

def _build_pko_character(
    role: str,
    asset_id: str,
    root_name: str,
    col: bpy.types.Collection,
    world_pos: tuple[float, float, float],
    target_fwd_xy: tuple[float, float],
    peephole_empty: bpy.types.Object | None = None,
) -> dict[str, Any]:
    """Load, clean, orient, polish, and animate a real Blendkit PKO Studio 4K Rigify character."""
    try:
        root = cc0.load_blendkit_model(
            asset_id,
            root_name=root_name,
            collection=col,
            target_max_dim_m=TARGET_HEIGHT_M,
            ground_z0=True,
        )
    except Exception as err:
        print(f"[Characters Fallback] Blendkit '{asset_id}' failed ({err}); switching to MPFB2 tactical soldier!")
        return _build_mpfb_soldier_fallback(role, root_name, col, world_pos, target_fwd_xy, peephole_empty)

    # 1. Strip embedded sniper rifles (`TAC_50` / `Rifle` / `Scop` / `Magazine`) & Rigify widgets
    hidden_weapons = _hide_embedded_weapons(root)
    excluded_ptrs = {o.as_pointer() for o in hidden_weapons}

    # 2. Clear imported T-pose/stray actions and reset pose bones
    arm = _find_primary_armature(root)
    _clear_imported_actions_and_reset_pose(root, arm)
    bpy.context.view_layer.update()

    # 3. Re-normalize vertical standing height (1.80 m) & ground feet at Z=0 strictly from visible human meshes
    visible_meshes = _visible_human_meshes(root, excluded_ptrs)
    if not visible_meshes:
        print(f"[Characters Fallback] Blendkit '{asset_id}' yielded 0 visible human meshes; switching to MPFB2!")
        return _build_mpfb_soldier_fallback(role, root_name, col, world_pos, target_fwd_xy, peephole_empty)

    _renormalize_human_height_and_ground(root, visible_meshes, target_height_m=TARGET_HEIGHT_M)
    _set_eye_and_lash_shadow_flags(root, excluded_ptrs)

    # 4. Detect rest facing direction & orient root cleanly toward target world vector
    rest_fwd_xy = _detect_rest_forward_xy(root, arm, visible_meshes)
    yaw_rad = _yaw_rad_from_rest_to_target(rest_fwd_xy, target_fwd_xy)
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
    root.location = Vector(world_pos)
    bpy.context.view_layer.update()

    # 5. Switch Rigify arms cleanly to FK (`IK_FK = 1.0`) and animate full role performance
    _switch_rigify_arms_to_fk(arm)
    if role == "defender":
        _animate_defender_rigify(root, arm, target_fwd_xy, world_pos)
        peephole_meshes = _wire_defender_materials_and_peephole(root, visible_meshes, peephole_empty)
    else:
        _animate_shooter_rigify(root, arm, target_fwd_xy, world_pos)
        if hasattr(bpj_materials, "polish_pko_character_materials"):
            try:
                bpj_materials.polish_pko_character_materials(root)
            except Exception as err:
                print(f"[Characters Warning] polish_pko_character_materials(shooter) failed: {err}")
        peephole_meshes = []

    return {
        "root": root,
        "armature": arm,
        "meshes": visible_meshes,
        "peephole_meshes": peephole_meshes,
        "hidden_weapons": hidden_weapons,
        "backend": "blendkit_pko",
    }


def _keyframe_stage1_visibility(objs: list[bpy.types.Object]) -> None:
    """
    Hide Stage 1 characters during Stage 2 (`f=301..2040`, `CONSTANT` keyframes)
    for maximum Cycles render speed while keeping Beats 1 (`f=1..300`) & 6 (`f=2041..2280`) visible.
    """
    schedule = (
        (1, False),
        (300, False),
        (301, True),
        (2040, True),
        (2041, False),
        (C.TOTAL_FRAMES, False),
    )
    for obj in objs:
        for frame, is_hidden in schedule:
            obj.hide_render = is_hidden
            obj.hide_viewport = is_hidden
            obj.keyframe_insert("hide_render", frame=frame)
            obj.keyframe_insert("hide_viewport", frame=frame)
        _set_fcurve_constant(obj, "hide_render")
        _set_fcurve_constant(obj, "hide_viewport")


# ─────────────────────────────────────────────────────────────────────────────
# 8. Public Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def build_characters(col: bpy.types.Collection, peephole_empty: bpy.types.Object) -> dict[str, Any]:
    """
    Build, clean, orient, shade, and animate both Stage 1 tactical characters:
      1. Hero Defender at `C.DEFENDER_POS = (1.35, 0.0, 0.0)` facing `(-0.78, -0.62, 0.0)`
         with Beat-1C live chest X-Ray Peephole on `Vest`/`Shirt` and Beat-6A recoil + slug pluck/flick.
      2. Shooter at `C.SHOOTER_POS = (-1.65, 0.0, 0.0)` facing `+X` aiming the hero AK-47 with
         firing kickback on `f=28..36`.
      3. Both Stage 1 characters hidden during Stage 2 (`f=301..2040`, `CONSTANT` keyframes).
    """
    defender = _build_pko_character(
        role="defender",
        asset_id=C.ASSET_IDS["hero_defender_blendkit"],
        root_name="Hero_Defender_Root",
        col=col,
        world_pos=C.DEFENDER_POS,
        target_fwd_xy=DEFENDER_TARGET_FWD_XY,
        peephole_empty=peephole_empty,
    )

    shooter = _build_pko_character(
        role="shooter",
        asset_id=C.ASSET_IDS["shooter_soldier_blendkit"],
        root_name="Shooter_Soldier_Root",
        col=col,
        world_pos=C.SHOOTER_POS,
        target_fwd_xy=SHOOTER_TARGET_FWD_XY,
        peephole_empty=None,
    )

    # Hide all visible Stage 1 character meshes & armatures during Stage 2 (`f=301..2040`)
    # (Permanently hidden embedded weapon meshes are excluded so they NEVER unhide!)
    stage1_visible: list[bpy.types.Object] = []
    for actor in (defender, shooter):
        stage1_visible.extend(actor["meshes"])
        if actor["armature"] is not None:
            stage1_visible.append(actor["armature"])
        stage1_visible.append(actor["root"])
    _keyframe_stage1_visibility(stage1_visible)

    print(
        f"[Characters READY] Defender={defender['backend']} ({len(defender['meshes'])} meshes, "
        f"{len(defender['peephole_meshes'])} peephole, {len(defender['hidden_weapons'])} weapons stripped) | "
        f"Shooter={shooter['backend']} ({len(shooter['meshes'])} meshes, "
        f"{len(shooter['hidden_weapons'])} weapons stripped) | Stage-2 hide active f=301..2040."
    )

    return {
        "defender_root": defender["root"],
        "defender_armature": defender["armature"],
        "defender_meshes": defender["meshes"],
        "defender_peephole_meshes": defender["peephole_meshes"],
        "defender_backend": defender["backend"],
        "shooter_root": shooter["root"],
        "shooter_armature": shooter["armature"],
        "shooter_meshes": shooter["meshes"],
        "shooter_backend": shooter["backend"],
        "hidden_weapon_meshes": defender["hidden_weapons"] + shooter["hidden_weapons"],
        "stage1_objects": stage1_visible,
    }
