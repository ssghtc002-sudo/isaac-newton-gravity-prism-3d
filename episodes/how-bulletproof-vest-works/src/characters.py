"""
characters.py — AAA V2 Photoreal Characters for `how-bulletproof-vest-works`
("How a Bulletproof Vest Works" — 36.0s, 2160 frames @ 60fps).

Cast (Zero Boxy `bmesh` Law):
  1. `Target_Officer` (AAA 4K Blendkit PKO Rigify SWAT/Police Officer in Black Vest):
       - Primary: Blendkit PKO Studio 4K Rigify Police/SWAT Officer (`b176584e-0412-4876-80b2-1143545e09b6`)
         with embedded sniper-rifle meshes & Rigify widgets permanently stripped, normalized to
         `1.80 m` height, grounded at `Z = 0.0`, rest-facing auto-detected, placed at
         `C.TARGET_POS` facing `C.TARGET_FWD_XY`, polished via
         `vest_materials.polish_pko_officer_materials(t_root)`, Rigify arms forced to FK, and
         roll-proof FK arm/finger acting across ALL V2 beats:
           * Beat 1B (`67..168`) & Beat 2A (`169..304`): Alert tactical guard stance — hands & arms
             low and to sides so the black bulletproof vest chest is 100% unobstructed, with subtle
             tense anticipation brace as the copper round approaches.
           * Beat 2B (`305..348`): Direct vest chest impact jolt (`C.target_body_recoil_at(f)` +
             torso/head/arm micro-recoil).
           * Beat 3..5 (`349..1500`): 100% hidden (`CONSTANT` keyframes) during 6-layer cutaway.
           * Beat 6A (`1501..1640`): Returns -> kinetic vest punch recoil (`EV["defender_punch"]=1515`),
             catches himself heroically, looks down at the flattened copper slug on his black vest.
           * Beat 6B (`1641..1850`): Gloved right hand rises (`1645..1735`), pinches & plucks the
             flattened copper slug right off his chest (`EV["slug_pluck"]=1735`), pulls it forward
             & slightly up in camera view, turning toward camera with a confident badass smirk.
           * Beat 6C (`1851..2160`): Brisk heroic wrist/forearm flick (`EV["slug_flick"]=1875`)
             opening fingers to toss the slug away, then lowers arm into a cool composed hero stance.
       - Automatic MPFB2 fallback with sculpted MakeHuman tactical vest, shirt, pants, gloves & boots
         if Blendkit download is offline.

  2. `Shooter_Hand` (Anatomically Locked Bare-Forearm Right-Hand Pistol Grip on 4K Tactical P320):
       - Clean bare muscular forearm & hand (no dress-shirt cuff!) with dark tactical pants & boots,
         rich natural warm skin (`Gamma 1.24, Sat 1.18, Val 0.78`), and lower-body-only
         `UnderClothes_Shrink (-0.011)` so bare forearm/wrist keep 100% full muscular volume.
       - Left arm tucked cleanly DOWN & BACK so it NEVER enters frame.
       - Right arm & wrist aligned parallel to the pistol (`+X` barrel, palm facing `+Y`, back of hand
         covering the camera-facing `-Y` side of the grip with ZERO diagonal slice-through!).
       - Middle/ring/pinky (`58/72/48` deg) tightly curled around the front of the grip onto `+Y`,
         thumb wrapped snugly over the top-backstrap onto `+Y` below the slide, and index finger
         extending straight forward along the `-Y` side of the frame and hooking inward directly onto
         the trigger blade with visible trigger pull across `EV["trigger_pull"]..EV["gunshot"]`.
       - Exact `0.000mm` auto-snap (`desired_palm_f1 = grip_center + (0.008, -0.024, 0.014)`) plus
         clamped `±1.5 cm` X/Z index-to-trigger refinement, tracking P320 recoil synchronously across
         `1..114` and CONSTANT-hidden from `f=115` onward.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

_THIS_DIR = Path(__file__).resolve().parent
_REPO_SRC_DIR = _THIS_DIR.parent.parent.parent / "src"
for _p in (str(_THIS_DIR), str(_REPO_SRC_DIR), "/opt/newton_repo/src"):
    if _p not in sys.path and os.path.isdir(_p):
        sys.path.insert(0, _p)

import cc0_assets as cc0  # noqa: E402
import mpfb_characters as mpfb  # noqa: E402
import vest_contract as C  # noqa: E402
import vest_materials  # noqa: E402

# ── Constants & Classification Tokens (Proven PKO Rigify Cleanup Standard) ──
TARGET_HEIGHT_M: float = float(getattr(C, "TARGET_HEIGHT_M", 1.80))
OFFICER_ASSET_ID: str = C.ASSET_IDS.get(
    "hero_officer_blendkit",
    "b176584e-0412-4876-80b2-1143545e09b6",
)

# Tokens identifying embedded sniper rifle meshes to strip permanently from PKO characters
_EMBEDDED_WEAPON_TOKENS: tuple[str, ...] = (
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
_PROTECTED_HUMAN_TOKENS: tuple[str, ...] = (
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

_WIDGET_PREFIXES: tuple[str, ...] = ("WGT-", "WGT_", "CS_", "WGTS_")


# ─────────────────────────────────────────────────────────────────────────────
# 1. Blender 5.3.0 Slotted-Action, Hierarchy, Cleanup & Normalization Utilities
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


def _keyframe_visibility_schedule(
    objs: list[bpy.types.Object],
    schedule: tuple[tuple[int, bool], ...],
) -> None:
    """Keyframe `hide_viewport` & `hide_render` with CONSTANT interpolation across `schedule`."""
    for obj in objs:
        for frame, is_hidden in schedule:
            obj.hide_viewport = is_hidden
            obj.hide_render = is_hidden
            obj.keyframe_insert("hide_viewport", frame=frame)
            obj.keyframe_insert("hide_render", frame=frame)
        _set_fcurve_constant(obj, "hide_viewport")
        _set_fcurve_constant(obj, "hide_render")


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


def _link_hierarchy_to_collection(root: bpy.types.Object, col: bpy.types.Collection) -> None:
    for obj in _collect_descendants(root):
        if col not in obj.users_collection:
            col.objects.link(obj)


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

    strong_weapon_tokens = ("tac_50", "tac50", "tac-50", "sniper", "rifle", "bipod", "silencer", "suppressor")
    if any(tok in tag for tag in all_tags for tok in strong_weapon_tokens):
        return True

    if any(tok in obj_low for tok in _PROTECTED_HUMAN_TOKENS):
        return False
    return any(tok in tag for tag in all_tags for tok in _EMBEDDED_WEAPON_TOKENS)


def _hide_embedded_weapons(root: bpy.types.Object) -> list[bpy.types.Object]:
    """Permanently hide embedded sniper rifle/scope/magazine meshes & Rigify widgets under `root`."""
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
    """Clear baked `T_pose` or stray imported animation actions and reset all pose bones cleanly."""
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
        o
        for o in _collect_descendants(root)
        if o.type == "MESH"
        and o.as_pointer() not in excluded
        and not _is_widget_object(o)
        and not o.hide_render
    ]


def _world_bounds_of_meshes(meshes: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m_obj in meshes:
        if m_obj.type != "MESH" or not m_obj.data or len(m_obj.data.vertices) == 0:
            continue
        for corner in m_obj.bound_box:
            w = m_obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, w.x)
            min_v.y = min(min_v.y, w.y)
            min_v.z = min(min_v.z, w.z)
            max_v.x = max(max_v.x, w.x)
            max_v.y = max(max_v.y, w.y)
            max_v.z = max(max_v.z, w.z)
    if min_v.x > 1e8:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    return min_v, max_v


def _renormalize_human_height_and_ground(
    root: bpy.types.Object,
    meshes: list[bpy.types.Object],
    target_height_m: float = TARGET_HEIGHT_M,
) -> float:
    """
    Re-normalize vertical height strictly from visible human meshes (after stripping rifles &
    clearing imported actions) so standing height equals `target_height_m` (1.80 m),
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
        f"(z=[{min_v2.z:.3f}, {max_v2.z:.3f}], cx={0.5 * (min_v2.x + max_v2.x):.3f}, cy={0.5 * (min_v2.y + max_v2.y):.3f})"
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

    eye_meshes = [
        m
        for m in meshes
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

    cardinals = ((0.0, -1.0), (0.0, 1.0), (1.0, 0.0), (-1.0, 0.0))
    best = max(cardinals, key=lambda c: avg.x * c[0] + avg.y * c[1])
    print(
        f"[Characters Facing] '{root.name}' detected rest forward={best} "
        f"(raw=({avg.x:+.2f}, {avg.y:+.2f}), votes={len(votes)})"
    )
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


def _yaw_deg_from_minus_y(target_fwd_xy: tuple[float, float]) -> float:
    """MPFB2 spawns facing -Y (0, -1). Return Z-rotation degrees to face `target_fwd_xy`."""
    return math.degrees(_yaw_rad_from_rest_to_target((0.0, -1.0), target_fwd_xy))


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
# 3. Target_Officer Rigify Animation Across ALL V2 Beats (Guard -> Hit -> Pluck -> Flick)
# ─────────────────────────────────────────────────────────────────────────────

def _animate_officer_rigify(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    world_fwd_xy: tuple[float, float],
    base_pos: tuple[float, float, float],
) -> None:
    """
    Keyframe `Target_Officer` across ALL V2 Director's Cut beats (2160 frames @ 60fps):
      - Beat 1 (`1..168`) & Beat 2A (`169..304`): Alert tactical guard stance — hands & arms held
        low and to the sides so the black bulletproof vest chest is 100% unobstructed, with subtle
        anticipation brace as the copper 9mm bullet rushes in.
      - Beat 2B (`305..348`): Direct chest vest impact jolt (`C.target_body_recoil_at(f)` + torso/
        chest/head/arm micro-recoil starting cleanly at `EV["vest_chest_hit"] = 305`).
      - Beat 3..5 (`349..1500`): Hidden (visibility handled separately; frame `1500` pre-matches
        `1501` with CONSTANT interpolation so Beat 6 entry has zero motion-blur jump).
      - Beat 6A (`1501..1640`): Returns -> kinetic vest punch recoil (`EV["defender_punch"]=1515`),
        catches himself heroically, looks down at the flattened copper slug resting on his vest.
      - Beat 6B (`1641..1850`, HEROIC PLUCK): Gloved right hand rises (`1645 -> 1735`) to chest
        center, pinches slug (`pinch_index=True`), pulls it forward & up in view of camera while
        turning head toward camera with a confident badass smirk!
      - Beat 6C (`1851..2160`, HEROIC FLICK/THROW): At `EV["slug_flick"]=1875`, brisk outward-forward
        wrist/forearm flick opening fingers cleanly to toss the slug away, then smoothly lowers arm
        into a cool composed hero stance (`1950..2160`).
    """
    b2_1 = C.BEATS["beat2_bullet_hit"][1]     # 348
    b5_1 = C.BEATS["beat5_net_stop"][1]       # 1500
    b6_0 = C.BEATS["beat6_hero_throw"][0]     # 1501
    b6_1 = C.TOTAL_FRAMES                     # 2160

    f_hit = C.EV["vest_chest_hit"]            # 305
    f_punch = C.EV["defender_punch"]          # 1515
    f_reach = C.EV["slug_reach_start"]        # 1645
    f_pluck = C.EV["slug_pluck"]              # 1735
    f_inspect = C.EV["slug_inspect_peak"]     # 1805
    f_flick = C.EV["slug_flick"]              # 1875
    f_throw_end = C.EV["slug_throw_end"]      # 1985

    frames_set: set[int] = {
        1, 66, 67, 114, 115, 155, 168, 169, 235, 245, 265, 282, 283, f_hit - 1, f_hit, 308, b2_1,
        b5_1, b6_0, f_punch - 1, f_punch, 1540, 1560, f_reach, 1680, 1722, 1724, 1726, f_pluck,
        1736, 1750, 1760, 1768, 1770, 1794, f_inspect, 1815, 1832, 1850, 1858, 1860, 1866,
        f_flick - 2, f_flick, 1885, 1894, 1895, 1910, 1922, 1935, 1950, f_throw_end, 2025, 2070, b6_1,
    }
    frames_set.update(range(1, b2_1 + 1, 8))
    frames_set.update(range(265, f_hit + 1, 4))               # Crisp escalating pre-impact brace & jaw open
    frames_set.update(range(f_hit - 2, b2_1 + 1, 2))          # Crisp 2f impact jolt on Beat 2B
    frames_set.update(range(b6_0, f_punch + 65, 2))           # Crisp 2f kinetic punch recoil on Beat 6A
    frames_set.update(range(f_punch + 65, 1960, 4))           # Smooth pluck, hold & flick acting
    frames_set.update(range(1720, f_pluck + 12, 2))           # Authentic open-then-pinch grab at f=1726..1735
    frames_set.update(range(1760, 1774, 2))                   # Crisp eye saccade from vest up to camera lens
    frames_set.update(range(1794, 1861, 3))                   # Silky subtle confident heroic nod (f=1815 -> f=1850)
    frames_set.update(range(1865, 1936, 2))                   # Crisp whip-flick wrist snap & follow-through
    frames_set.update(range(1960, b6_1 + 1, 8))               # Smooth composed hero finish
    frames = sorted(f for f in frames_set if 1 <= f <= b6_1)

    # 1. Animate root location recoil (`C.target_body_recoil_at(f)`)
    for f in frames:
        eff_f = float(b6_0) if f == b5_1 else float(f)
        off = C.target_body_recoil_at(eff_f)
        root.location = Vector((base_pos[0] + off[0], base_pos[1] + off[1], base_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)
    _set_fcurve_constant_at_frames(root, {b2_1, b5_1})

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

    # Alert tactical guard stance — hands & arms held LOW & WIDE so black POLICE vest chest plate is 100% CLEAR!
    guard_l_ua = (-0.08, -0.36, -0.93)
    guard_l_fa = (0.50, -0.22, -0.83)
    guard_l_ha = (0.62, -0.14, -0.77)

    guard_r_ua = (-0.06, 0.36, -0.93)
    guard_r_fa = (0.54, 0.22, -0.81)
    guard_r_ha = (0.66, 0.14, -0.74)

    # Escalating bullet-chase brace (Beat 1B + 2A: f=115..304) — arms stay LOW & WIDE of chest plate!
    brace_l_ua = (-0.12, -0.44, -0.89)
    brace_l_fa = (0.54, -0.30, -0.79)
    brace_l_ha = (0.64, -0.22, -0.74)

    brace_r_ua = (-0.10, 0.44, -0.89)
    brace_r_fa = (0.56, 0.30, -0.77)
    brace_r_ha = (0.66, 0.22, -0.72)

    # Kinetic chest-punch recoil flare
    recoil_l_ua = (-0.24, -0.48, -0.84)
    recoil_l_fa = (0.48, -0.26, -0.84)
    recoil_l_ha = (0.60, -0.16, -0.78)

    recoil_r_ua = (-0.22, 0.48, -0.85)
    recoil_r_fa = (0.50, 0.26, -0.83)
    recoil_r_ha = (0.62, 0.16, -0.77)

    # Beat 6B Exact Mid-Chest Bullet Grab (gloved fingertips right onto black POLICE vest center Z ≈ 1.32m!)
    pluck_r_ua = (0.36, 0.24, -0.90)
    pluck_r_fa = (0.64, -0.58, 0.16)
    pluck_r_ha = (0.46, -0.66, 0.12)

    # Beat 6B Heroic Centered Prominent Bullet Hold (f=1750..1860)
    hold_r_ua = (0.54, 0.12, -0.82)
    hold_r_fa = (0.78, -0.22, 0.46)
    hold_r_ha = (0.82, -0.14, 0.36)

    # Brief cock-back micro-anticipation right before EV["slug_flick"] (f=1866..1874)
    wind_r_ua = (0.52, 0.08, -0.85)
    wind_r_fa = (0.74, -0.28, 0.44)
    wind_r_ha = (0.76, -0.26, 0.40)

    # Beat 6C Heroic Flick / Throw (f=1875..1935: brisk outward wrist flick + follow-through!)
    flick_r_ua = (0.48, 0.42, -0.77)
    flick_r_fa = (0.74, 0.48, 0.42)
    flick_r_ha = (0.86, 0.62, 0.16)

    # Composed, relaxed badass hero stance facing camera (f=1935..2160)
    relax_l_ua = (-0.03, -0.22, -0.97)
    relax_l_fa = (0.28, -0.10, -0.95)
    relax_l_ha = (0.32, -0.06, -0.95)

    relax_r_ua = (-0.03, 0.22, -0.97)
    relax_r_fa = (0.28, 0.10, -0.95)
    relax_r_ha = (0.32, 0.06, -0.95)

    for f in frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        t_s = ef / float(C.FPS)

        if ef <= float(f_hit):
            breath = math.sin(t_s * 2.2)
        elif ef <= float(b2_1):
            breath = math.sin((float(f_hit) / float(C.FPS)) * 2.2)
        else:
            breath = math.sin((t_s - float(b6_0) / float(C.FPS)) * 2.4)

        # Default Beat 1B / 2A alert tactical guard posture looking intently onto incoming bullet
        chest_pitch = 2.0 - 1.1 * breath
        chest_yaw = -4.0
        chest_roll = 0.0
        torso_pitch = 1.5
        neck_pitch = -1.0
        neck_yaw = -5.0
        head_pitch = 0.5
        head_yaw = -11.0
        head_roll = 0.0
        jaw_deg = 0.8
        smirk = 0.0
        eye_df, eye_dr, eye_du = 0.0, 0.0, -0.006
        sh_brace = 0.0
        sh_protract = 0.0
        r_sh_elev = 0.0

        l_ua, l_fa, l_ha = guard_l_ua, guard_l_fa, guard_l_ha
        r_ua, r_fa, r_ha = guard_r_ua, guard_r_fa, guard_r_ha
        l_curl, r_curl = 32.0, 34.0
        r_pinch = False
        r_hand_twist = 0.0

        if ef < float(f_hit):
            # Escalating expressive bullet-chase reaction (f=115..304):
            # tense crouch/shoulder brace (chest_pitch 2° -> 5.5°), eyes locked straight on bullet
            # (eye_du=-0.006, eye_dr=0.0), jaw tense opening (0.8° -> 5.5° right before impact f=265..304),
            # arms held LOW & WIDE so black POLICE vest chest plate stays 100% unobstructed!
            brace = _smoothstep(115.0, float(f_hit - 1), ef)
            pre_hit_gasp = _smoothstep(265.0, float(f_hit - 1), ef)
            chest_pitch = 2.0 + 3.5 * brace - 1.1 * breath * (1.0 - brace)
            torso_pitch = 1.5 + 2.0 * brace
            neck_pitch = -1.0 + 1.5 * brace
            head_pitch = 0.5 + 2.5 * brace
            jaw_deg = 0.8 + 1.7 * brace + 3.0 * pre_hit_gasp
            eye_df, eye_dr, eye_du = 0.0, 0.0, -0.006
            sh_brace = 4.2 * brace
            sh_protract = 3.5 * brace
            l_ua = _lerp3(guard_l_ua, brace_l_ua, brace)
            l_fa = _lerp3(guard_l_fa, brace_l_fa, brace)
            l_ha = _lerp3(guard_l_ha, brace_l_ha, brace)
            r_ua = _lerp3(guard_r_ua, brace_r_ua, brace)
            r_fa = _lerp3(guard_r_fa, brace_r_fa, brace)
            r_ha = _lerp3(guard_r_ha, brace_r_ha, brace)
            l_curl = 32.0 + 12.0 * brace
            r_curl = 34.0 + 12.0 * brace

        elif ef <= float(b2_1):
            # Beat 2B (f=305..348): Direct vest chest impact jolt (smoothly continuing from f=304)!
            hit_u = _smoothstep(float(f_hit), float(f_hit + 30), ef)
            head_hit = _smoothstep(float(f_hit + 3), float(f_hit + 36), ef)
            chest_pitch = 5.5 - 12.5 * hit_u
            chest_yaw = -4.0 + 4.5 * hit_u
            chest_roll = 2.0 * hit_u
            torso_pitch = 3.5 - 5.8 * hit_u
            neck_pitch = 0.5 - 5.5 * head_hit
            head_pitch = 3.0 - 7.5 * head_hit
            head_yaw = -11.0 + 4.5 * head_hit
            head_roll = -2.0 * head_hit
            jaw_deg = 5.5 + 4.5 * head_hit
            eye_df, eye_dr, eye_du = 0.0, 0.0, -0.006 - 0.004 * head_hit
            sh_brace = 4.2 * (1.0 - hit_u)
            sh_protract = 3.5 * (1.0 - hit_u)
            l_ua = _lerp3(brace_l_ua, recoil_l_ua, 0.65 * hit_u)
            l_fa = _lerp3(brace_l_fa, recoil_l_fa, 0.65 * hit_u)
            l_ha = _lerp3(brace_l_ha, recoil_l_ha, 0.65 * hit_u)
            r_ua = _lerp3(brace_r_ua, recoil_r_ua, 0.65 * hit_u)
            r_fa = _lerp3(brace_r_fa, recoil_r_fa, 0.65 * hit_u)
            r_ha = _lerp3(brace_r_ha, recoil_r_ha, 0.65 * hit_u)
            l_curl = _lerp(44.0, 22.0, hit_u)
            r_curl = _lerp(46.0, 22.0, hit_u)

        elif ef >= float(b6_0):
            # Beat 6A/6B/6C (f=1501..2160): Punch recoil -> mid-chest grab -> centered hold + nod -> brisk flick -> hero finish!
            recoil_env = _smoothstep(float(f_punch - 1), float(f_punch + 14), ef) * (
                1.0 - _smoothstep(float(f_punch + 22), float(f_punch + 82), ef)
            )
            head_recoil = _smoothstep(float(f_punch + 2), float(f_punch + 18), ef) * (
                1.0 - _smoothstep(float(f_punch + 26), float(f_punch + 86), ef)
            )
            # Look down at flattened copper slug on black vest & grabbing hand (f=1560..1760)
            look_chest = _smoothstep(1555.0, 1615.0, ef) * (
                1.0 - _smoothstep(1752.0, 1790.0, ef)
            )
            # Confident badass smirk turning squarely toward camera (+yaw = toward camera!)
            smirk = _smoothstep(1755.0, 1794.0, ef)
            # Subtle confident heroic nod: dips head_pitch smoothly to -4.0° at f=1815 -> lifts cleanly to level -1.0° at f=1850!
            hero_nod = _smoothstep(1794.0, 1815.0, ef) * (1.0 - _smoothstep(1815.0, 1850.0, ef))
            # Subtle upper-body follow-through on brisk heroic flick!
            flick_body = _smoothstep(float(f_flick - 2), float(f_flick + 18), ef) * (
                1.0 - _smoothstep(float(f_flick + 55), float(f_throw_end + 35), ef)
            )
            finale_settle = _smoothstep(1935.0, 2025.0, ef)

            chest_pitch = -11.5 * recoil_env + 3.4 * look_chest - 0.9 * breath
            chest_yaw = -3.0 + 5.5 * recoil_env - 2.0 * look_chest + 4.5 * smirk + 2.5 * flick_body
            chest_roll = 2.5 * recoil_env - 1.2 * flick_body
            torso_pitch = -3.5 * recoil_env + 1.0 * look_chest

            # Right-hand rule on right = fwd x up: negative pitch tilts head DOWN toward chest!
            neck_pitch = 5.5 * head_recoil - 6.5 * look_chest - 1.2 * hero_nod
            neck_yaw = -2.0 + 3.0 * recoil_env + 5.5 * smirk
            head_pitch = 7.0 * head_recoil - 11.5 * look_chest - 1.0 * smirk - 3.0 * hero_nod
            head_yaw = -5.0 + 4.0 * head_recoil + 2.0 * look_chest + 12.5 * smirk - 2.2 * flick_body
            head_roll = -3.0 * head_recoil + 2.6 * smirk * (1.0 - 0.60 * finale_settle)

            jaw_deg = 9.2 * head_recoil + 0.5 * (1.0 - head_recoil)

            # Crisp direct eye contact straight into camera lens (ZERO upward roll under glasses!):
            #   - f=1560..1760: eye_du = -0.018 (clearly looking DOWN at bullet on vest & grabbing hand)
            #   - f=1770..2160: eye_du = -0.0145, eye_dr = -0.0035 (locked dead-center into camera lens Z≈1.44m!)
            eye_down = _smoothstep(1540.0, 1560.0, ef) * (1.0 - _smoothstep(1760.0, 1770.0, ef))
            eye_cam = _smoothstep(1760.0, 1770.0, ef)
            eye_du = _lerp(-0.008, -0.018, eye_down) * (1.0 - eye_cam) + (-0.0145) * eye_cam
            eye_dr = -0.0035 * eye_cam

            # Left arm smoothly relaxes from guard -> recoil -> cool composed side stance
            l_settle = _smoothstep(float(f_punch + 55), float(f_reach + 35), ef)
            l_base_ua = _lerp3(guard_l_ua, relax_l_ua, l_settle)
            l_base_fa = _lerp3(guard_l_fa, relax_l_fa, l_settle)
            l_base_ha = _lerp3(guard_l_ha, relax_l_ha, l_settle)
            l_ua = _lerp3(l_base_ua, recoil_l_ua, recoil_env)
            l_fa = _lerp3(l_base_fa, recoil_l_fa, recoil_env)
            l_ha = _lerp3(l_base_ha, recoil_l_ha, recoil_env)
            l_curl = _lerp(32.0, 26.0, l_settle) - 14.0 * recoil_env

            # Right arm choreography:
            #   recoil -> mid-chest approach (open fingers 1680..1722) -> exact pinch grab (1726..1735)
            #   -> centered prominent heroic hold + nod (1750..1860) -> brisk wrist flick + follow-through
            #   (1866..1935) -> smooth lower into composed relaxed badass hero stance (1935..2160)
            f_hold_ready = 1768.0
            f_hold_end = 1858.0
            f_wind_start = 1866.0
            f_flick_peak = 1895.0                   # Crisp peak right on Q12=1895, brisk follow-through to 1935!
            f_lower_start = 1935.0
            f_lower_end = 2025.0

            r_sh_elev = (
                2.0 * _smoothstep(float(f_reach), float(f_pluck), ef)
                + 2.4 * _smoothstep(float(f_pluck), f_hold_ready, ef)
            ) * (1.0 - _smoothstep(f_lower_start, f_lower_end, ef))

            if ef <= float(f_reach):
                r_settle = _smoothstep(float(f_punch + 65), float(f_reach), ef)
                r_base_ua = _lerp3(guard_r_ua, relax_r_ua, 0.35 * r_settle)
                r_base_fa = _lerp3(guard_r_fa, relax_r_fa, 0.35 * r_settle)
                r_base_ha = _lerp3(guard_r_ha, relax_r_ha, 0.35 * r_settle)
                r_ua = _lerp3(r_base_ua, recoil_r_ua, recoil_env)
                r_fa = _lerp3(r_base_fa, recoil_r_fa, recoil_env)
                r_ha = _lerp3(r_base_ha, recoil_r_ha, recoil_env)
                r_curl = 34.0 - 16.0 * recoil_env
                r_pinch = False
            elif ef <= float(f_pluck):
                # Smooth reach from low tactical stance directly onto mid-chest POLICE vest (Z ≈ 1.32m)
                u = _smoothstep(float(f_reach), float(f_pluck), ef)
                r_start_ua = _lerp3(guard_r_ua, relax_r_ua, 0.35)
                r_start_fa = _lerp3(guard_r_fa, relax_r_fa, 0.35)
                r_start_ha = _lerp3(guard_r_ha, relax_r_ha, 0.35)
                r_ua = _lerp3(r_start_ua, pluck_r_ua, u)
                r_fa = _lerp3(r_start_fa, pluck_r_fa, u)
                r_ha = _lerp3(r_start_ha, pluck_r_ha, u)
                # Authentic open-then-pinch finger grab right on the vest:
                #   - f=1645..1680: ease fingers open to 18°
                #   - f=1680..1722: approaching chest with fingers slightly open (18.0°, r_pinch=False)
                #   - f=1726..1735: close cleanly to 42.0° pinch (r_pinch=True) grabbing slug at EV["slug_pluck"]=1735!
                if ef <= 1680.0:
                    r_curl = _lerp(34.0, 18.0, _smoothstep(float(f_reach), 1680.0, ef))
                    r_pinch = False
                elif ef <= 1722.0:
                    r_curl = 18.0
                    r_pinch = False
                else:
                    u_grab = _smoothstep(1722.0, float(f_pluck), ef)
                    r_curl = _lerp(18.0, 42.0, u_grab)
                    r_pinch = ef >= 1726.0
            elif ef <= f_hold_ready:
                # Heroic pull forward & centered into prominent bullet hold (f=1736..1768)
                u = _smoothstep(float(f_pluck), f_hold_ready, ef)
                r_ua = _lerp3(pluck_r_ua, hold_r_ua, u)
                r_fa = _lerp3(pluck_r_fa, hold_r_fa, u)
                r_ha = _lerp3(pluck_r_ha, hold_r_ha, u)
                r_curl = 42.0
                r_pinch = True
            elif ef <= f_hold_end:
                # Prominent centered heroic bullet hold with subtle living micro-poise (f=1768..1858)
                sway = 0.008 * math.sin((ef - f_hold_ready) * 0.09)
                r_ua = (hold_r_ua[0], hold_r_ua[1], hold_r_ua[2] + sway)
                r_fa = (hold_r_fa[0], hold_r_fa[1], hold_r_fa[2] + sway)
                r_ha = hold_r_ha
                r_curl = 42.0
                r_pinch = True
            elif ef <= f_wind_start:
                # Smooth bridge from living hold sway into crisp wind-up start (f=1858..1866)
                sway_end = 0.008 * math.sin((f_hold_end - f_hold_ready) * 0.09)
                u = _smoothstep(f_hold_end, f_wind_start, ef)
                r_ua = (hold_r_ua[0], hold_r_ua[1], hold_r_ua[2] + sway_end * (1.0 - u))
                r_fa = (hold_r_fa[0], hold_r_fa[1], hold_r_fa[2] + sway_end * (1.0 - u))
                r_ha = hold_r_ha
                r_curl = 42.0
                r_pinch = True
            elif ef < float(f_flick):
                # Brief crisp cock-back anticipation right before EV["slug_flick"]=1875 (f=1866..1874)
                u = _smoothstep(f_wind_start, float(f_flick), ef)
                r_ua = _lerp3(hold_r_ua, wind_r_ua, u)
                r_fa = _lerp3(hold_r_fa, wind_r_fa, u)
                r_ha = _lerp3(hold_r_ha, wind_r_ha, u)
                r_curl = 42.0
                r_pinch = True
            elif ef <= f_flick_peak:
                # Brisk outward wrist flick at EV["slug_flick"]=1875 (f=1875..1895): fingers snap open 42° -> 6°!
                u = _smoothstep(float(f_flick), f_flick_peak, ef)
                r_ua = _lerp3(wind_r_ua, flick_r_ua, u)
                r_fa = _lerp3(wind_r_fa, flick_r_fa, u)
                r_ha = _lerp3(wind_r_ha, flick_r_ha, u)
                r_curl = _lerp(42.0, 6.0, u)
                r_hand_twist = -22.0 * u
                r_pinch = False
            elif ef <= f_lower_start:
                # Brisk wrist flick follow-through + subtle deceleration settle (f=1895..1935)
                u_ft = _smoothstep(f_flick_peak, f_lower_start, ef)
                r_ua = (flick_r_ua[0], flick_r_ua[1] + 0.02 * u_ft, flick_r_ua[2] - 0.03 * u_ft)
                r_fa = (flick_r_fa[0], flick_r_fa[1] + 0.03 * u_ft, flick_r_fa[2] - 0.06 * u_ft)
                r_ha = (flick_r_ha[0], flick_r_ha[1] + 0.02 * u_ft, flick_r_ha[2] - 0.08 * u_ft)
                r_curl = _lerp(6.0, 14.0, u_ft)
                r_hand_twist = _lerp(-22.0, -12.0, u_ft)
                r_pinch = False
            else:
                # Smoothly lower right arm into composed, relaxed badass hero stance (f=1935..2160)
                u = _smoothstep(f_lower_start, f_lower_end, ef)
                ft_ua = (flick_r_ua[0], flick_r_ua[1] + 0.02, flick_r_ua[2] - 0.03)
                ft_fa = (flick_r_fa[0], flick_r_fa[1] + 0.03, flick_r_fa[2] - 0.06)
                ft_ha = (flick_r_ha[0], flick_r_ha[1] + 0.02, flick_r_ha[2] - 0.08)
                r_ua = _lerp3(ft_ua, relax_r_ua, u)
                r_fa = _lerp3(ft_fa, relax_r_fa, u)
                r_ha = _lerp3(ft_ha, relax_r_ha, u)
                r_curl = _lerp(14.0, 28.0, u)
                r_hand_twist = _lerp(-12.0, 0.0, u)
                r_pinch = False

        _set_rig_bone_arm_euler(arm, torso_b, basis, pitch_deg=torso_pitch, yaw_deg=0.0, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, chest_b, basis, pitch_deg=chest_pitch, yaw_deg=chest_yaw, roll_deg=chest_roll, frame=f)
        _set_rig_bone_arm_euler(arm, neck_b, basis, pitch_deg=neck_pitch, yaw_deg=neck_yaw, roll_deg=0.0, frame=f)
        _set_rig_bone_arm_euler(arm, head_b, basis, pitch_deg=head_pitch, yaw_deg=head_yaw, roll_deg=head_roll, frame=f)

        _set_rig_bone_arm_euler(
            arm, sh_l, basis, pitch_deg=0.0, yaw_deg=-sh_protract, roll_deg=-2.0 + sh_brace, frame=f
        )
        _set_rig_bone_arm_euler(
            arm, sh_r, basis, pitch_deg=0.0, yaw_deg=sh_protract, roll_deg=2.0 - sh_brace - r_sh_elev, frame=f
        )

        _set_rig_bone_arm_euler(arm, jaw_b, basis, pitch_deg=max(0.0, min(12.0, jaw_deg)), frame=f)
        _set_rig_bone_arm_loc(arm, eyes_b, basis, df=eye_df, dr=eye_dr, du=eye_du, frame=f)
        if smirk > 0.0 or ef >= float(b6_0):
            _set_rig_bone_arm_loc(arm, lip_l, basis, df=-0.0028 * smirk, dr=-0.0032 * smirk, du=0.0056 * smirk, frame=f)
            _set_rig_bone_arm_loc(arm, lip_r, basis, df=-0.0014 * smirk, dr=0.0022 * smirk, du=0.0030 * smirk, frame=f)

        _pose_fk_arm_chain(arm, "L", basis, l_ua, l_fa, l_ha, frame=f)
        _pose_fk_arm_chain(arm, "R", basis, r_ua, r_fa, r_ha, hand_twist_deg=r_hand_twist, frame=f)
        _pose_rigify_fingers(arm, "L", curl_deg=l_curl, thumb_curl_deg=16.0, pinch_index=False, frame=f)
        _pose_rigify_fingers(arm, "R", curl_deg=r_curl, thumb_curl_deg=18.0, pinch_index=r_pinch, frame=f)

    _set_fcurve_constant_at_frames(arm, {b2_1, b5_1})


# ─────────────────────────────────────────────────────────────────────────────
# 4. MPFB2 Warm Skin Grading, Clothing Polish, Shrink & Officer Fallback
# ─────────────────────────────────────────────────────────────────────────────

def _warm_grade_mpfb_skin(
    body_obj: bpy.types.Object | None,
    *,
    gamma: float = 1.24,
    hue: float = 0.496,
    sat: float = 1.18,
    val: float = 0.78,
) -> None:
    """Apply rich natural AgX warm skin grading preserving 4K pores/lips/brows."""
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
                        gam.inputs["Gamma"].default_value = float(gamma)
                        hsv = nt.nodes.new("ShaderNodeHueSaturation")
                        hsv.name = "AgX_SkinWarm_HSV"
                        hsv.inputs["Hue"].default_value = float(hue)
                        hsv.inputs["Saturation"].default_value = float(sat)
                        hsv.inputs["Value"].default_value = float(val)
                        nt.links.new(src_sock, gam.inputs["Color"])
                        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                        nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs:
                    node.inputs["Subsurface Weight"].default_value = 0.26
                if "Subsurface Radius" in node.inputs:
                    node.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)

    for slot in body_obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


def _multiply_obj_base_color(
    obj: bpy.types.Object | None,
    mult_rgba: tuple[float, float, float, float],
    fac: float,
    *,
    roughness: float | None = None,
    sheen_weight: float | None = None,
    tag: str = "TacticalPolish_Mult",
) -> None:
    """Insert a Blender-5.3-safe ShaderNodeMix(RGBA, MULTIPLY) on every BSDF_PRINCIPLED Base Color."""
    if obj is None or not hasattr(obj, "material_slots"):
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
                if bc is not None:
                    already_tagged = bc.is_linked and getattr(bc.links[0].from_node, "name", "").startswith(tag)
                    if not already_tagged:
                        mix = nt.nodes.new("ShaderNodeMix")
                        mix.name = f"{tag}_{node.name}"
                        mix.data_type = "RGBA"
                        mix.blend_type = "MULTIPLY"
                        rgba_in = [s for s in mix.inputs if s.type == "RGBA"]
                        rgba_out = [s for s in mix.outputs if s.type == "RGBA"]
                        fac_in = mix.inputs[0]
                        col_a, col_b = rgba_in[0], rgba_in[1]
                        col_out = rgba_out[0]
                        fac_in.default_value = float(fac)
                        col_b.default_value = mult_rgba
                        if bc.is_linked:
                            src_link = bc.links[0]
                            src_sock = src_link.from_socket
                            nt.links.remove(src_link)
                            nt.links.new(src_sock, col_a)
                        else:
                            col_a.default_value = tuple(bc.default_value)
                        nt.links.new(col_out, bc)
                if roughness is not None and "Roughness" in node.inputs:
                    r_in = node.inputs["Roughness"]
                    for lk in list(r_in.links):
                        nt.links.remove(lk)
                    r_in.default_value = float(roughness)
                if sheen_weight is not None and "Sheen Weight" in node.inputs:
                    s_in = node.inputs["Sheen Weight"]
                    for lk in list(s_in.links):
                        nt.links.remove(lk)
                    s_in.default_value = float(sheen_weight)

    for slot in obj.material_slots:
        if slot.material is None:
            continue
        if slot.material.users > 1:
            slot.material = slot.material.copy()
        if slot.material.node_tree is not None:
            _walk(slot.material.node_tree)


def _apply_underclothes_shrink(
    body_obj: bpy.types.Object | None,
    *,
    include_upper_body: bool = True,
) -> None:
    """
    Add `UnderClothes_Shrink (-0.011)` Displace modifier BEFORE `ARMATURE` on clothed limbs/torso
    (stopping cleanly before `wrist`/`hand`/`metacarpal`/`neck`) so skin never pokes through
    sleeves, vest, or pants while bare forearms/hands keep 100% full anatomical volume.
    """
    if body_obj is None or body_obj.type != "MESH":
        return
    if include_upper_body:
        shrink_tokens: tuple[str, ...] = (
            "spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm",
            "upperleg", "lowerleg", "thigh", "shin", "hip",
        )
    else:
        shrink_tokens = (
            "pelvis", "upperleg", "lowerleg", "thigh", "shin", "hip",
        )
    exclude_tokens = (
        "wrist", "hand", "finger", "thumb", "metacarpal", "carpal",
        "neck", "head", "jaw", "eye", "foot", "toe",
    )

    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    selected_idx = {
        g.index
        for g in body_obj.vertex_groups
        if any(t in g.name.lower() for t in shrink_tokens)
        and not any(ex in g.name.lower() for ex in exclude_tokens)
    }
    if not selected_idx:
        return
    for v in body_obj.data.vertices:
        w = max((ge.weight for ge in v.groups if ge.group in selected_idx), default=0.0)
        if w > 0.08:
            vg.add([v.index], min(1.0, w), "REPLACE")

    mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.strength = -0.011
    mod.mid_level = 0.0
    mod.vertex_group = vg.name
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), -1)
    if arm_idx >= 0:
        try:
            body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_idx)
        except Exception:
            cur_idx = len(body_obj.modifiers) - 1
            while cur_idx > arm_idx:
                try:
                    bpy.context.view_layer.objects.active = body_obj
                    bpy.ops.object.modifier_move_up(modifier=mod.name)
                except Exception:
                    break
                cur_idx -= 1


def _ensure_makehuman_packs() -> None:
    """Auto-install MakeHuman official tactical/clothing packs into MPFB2 cache if missing."""
    try:
        pack_dir = cc0.ensure_makehuman_packs(
            pack_names=(
                "equipment03",
                "shirts02",
                "pants01",
                "suits03",
                "gloves01",
                "shoes03",
                "bodyparts05",
                "bodyparts06",
            ),
        )
        os.environ["MPFB_PACKS_DIR"] = str(pack_dir)
        import install_mpfb_packs  # type: ignore[import-not-found]

        install_mpfb_packs.main()
    except Exception as exc:  # noqa: BLE001
        print(f"[Characters Notice] MakeHuman packs check: {exc}")


def _polish_mpfb_officer_look(target_actor: dict[str, Any]) -> None:
    """Polish fallback MPFB2 Officer eyes, hair/beard, matte black bulletproof vest & tactical uniform."""
    equipped: dict[str, Any] = target_actor.get("equipped", {}) or {}

    eye_obj = equipped.get("Eyes")
    if eye_obj is not None:
        eye_obj.visible_shadow = False
        if hasattr(eye_obj, "material_slots"):
            visited_eye: set[int] = set()

            def _walk_eye(nt: Any) -> None:
                if nt is None:
                    return
                ptr = nt.as_pointer() if hasattr(nt, "as_pointer") else id(nt)
                if ptr in visited_eye:
                    return
                visited_eye.add(ptr)
                for node in list(nt.nodes):
                    if "PupilSize" in node.inputs and not node.inputs["PupilSize"].is_linked:
                        node.inputs["PupilSize"].default_value = 0.28
                    if "IrisMajorColor" in node.inputs and not node.inputs["IrisMajorColor"].is_linked:
                        node.inputs["IrisMajorColor"].default_value = (0.04, 0.14, 0.24, 1.0)
                    if "IrisMinorColor" in node.inputs and not node.inputs["IrisMinorColor"].is_linked:
                        node.inputs["IrisMinorColor"].default_value = (0.015, 0.05, 0.09, 1.0)
                    for sclera_key in ("ScleraColor", "EyeWhiteColor"):
                        if sclera_key in node.inputs and not node.inputs[sclera_key].is_linked:
                            node.inputs[sclera_key].default_value = (0.86, 0.84, 0.82, 1.0)
                    if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                        if node.node_tree.users > 1:
                            node.node_tree = node.node_tree.copy()
                        _walk_eye(node.node_tree)

            for slot in eye_obj.material_slots:
                if slot.material is None:
                    continue
                if slot.material.users > 1:
                    slot.material = slot.material.copy()
                if slot.material.node_tree is not None:
                    _walk_eye(slot.material.node_tree)

    for key in ("Hair", "Beard"):
        if equipped.get(key) is not None:
            _multiply_obj_base_color(equipped[key], (0.045, 0.025, 0.014, 1.0), 0.88, tag=f"OfficerPolish_{key}")

    if equipped.get("Vest") is not None:
        _multiply_obj_base_color(
            equipped["Vest"],
            (0.09, 0.10, 0.12, 1.0),
            0.88,
            roughness=0.74,
            sheen_weight=0.05,
            tag="OfficerPolish_Vest",
        )
    if equipped.get("Shirt") is not None:
        _multiply_obj_base_color(
            equipped["Shirt"],
            (0.08, 0.10, 0.14, 1.0),
            0.82,
            roughness=0.78,
            sheen_weight=0.05,
            tag="OfficerPolish_Shirt",
        )
    if equipped.get("Pants") is not None:
        _multiply_obj_base_color(
            equipped["Pants"],
            (0.09, 0.10, 0.12, 1.0),
            0.82,
            roughness=0.78,
            sheen_weight=0.04,
            tag="OfficerPolish_Pants",
        )


def _build_mpfb_officer_fallback(
    col: bpy.types.Collection,
    world_pos: tuple[float, float, float],
    target_fwd_xy: tuple[float, float],
) -> dict[str, Any]:
    """Automatic MPFB2 tactical SWAT/Police Officer fallback dressed in real MakeHuman `.mhclo` gear."""
    target_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.56,
        "muscle": 0.62,
        "weight": 0.50,
        "height": 0.60,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo", "short02.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        "beard_assets": ["goatee01.mhclo", "beard01.mhclo"],
        "beard_tint_fac": 0.72,
        "iris_major_rgb": (0.28, 0.52, 0.62),
        "iris_minor_rgb": (0.12, 0.24, 0.32),
        "vest_assets": ["mindfront_tactical_vest_male.mhclo", "mindfront_tactical_vest.mhclo"],
        "vest_tint_rgb": (0.09, 0.10, 0.12),
        "vest_tint_fac": 0.72,
        "vest_roughness": 0.74,
        "shirt_assets": ["elvs_male_shirt_untucked_bd1.mhclo", "mindfront_lusekofta.mhclo"],
        "shirt_tint_rgb": (0.09, 0.11, 0.14),
        "shirt_tint_fac": 0.72,
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.09, 0.10, 0.12),
        "pants_tint_fac": 0.68,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
    }

    actor = mpfb.create_realistic_scientist(
        name="Target_Officer_MPFB",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=target_cfg,
    )
    rig = actor["rig"]
    body = actor["body"]
    equipped = actor["equipped"]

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
            mpfb._tint_asset_material(glove_obj, tint_rgb=(0.08, 0.08, 0.09), mix_fac=0.75, roughness_override=0.68)
    except Exception as gerr:
        print(f"[Characters MPFB2 Warning] Officer gloves skipped: {gerr}")

    _warm_grade_mpfb_skin(body, gamma=1.22, hue=0.496, sat=1.16, val=0.80)
    _apply_underclothes_shrink(body)
    _polish_mpfb_officer_look(actor)

    root = bpy.data.objects.new("Target_Officer_Root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.15
    col.objects.link(root)
    rig.parent = root
    _link_hierarchy_to_collection(root, col)

    t_yaw = _yaw_deg_from_minus_y(target_fwd_xy)
    root.rotation_mode = "XYZ"
    root.rotation_euler = Euler((0.0, 0.0, math.radians(t_yaw)), "XYZ")
    root.location = Vector(world_pos)
    bpy.context.view_layer.update()

    b2_1 = C.BEATS["beat2_bullet_hit"][1]
    b5_1 = C.BEATS["beat5_net_stop"][1]
    b6_0 = C.BEATS["beat6_hero_throw"][0]
    b6_1 = C.TOTAL_FRAMES
    f_hit = C.EV["vest_chest_hit"]
    f_punch = C.EV["defender_punch"]
    f_reach = C.EV["slug_reach_start"]
    f_pluck = C.EV["slug_pluck"]
    f_flick = C.EV["slug_flick"]

    mpfb_frames = sorted({
        1, 67, 115, 155, 168, 235, 245, 265, f_hit - 1, f_hit, 308, 336, b2_1,
        b5_1, b6_0, f_punch, f_punch + 16, f_punch + 40, 1560, f_punch + 80,
        f_reach, 1680, 1722, 1726, f_pluck, 1760, 1770, 1805, 1855, 1865,
        f_flick, 1895, 1910, 1945, 2045, b6_1,
    })
    for f in mpfb_frames:
        ef = float(b6_0) if f == b5_1 else float(f)
        off = C.target_body_recoil_at(ef)
        root.location = Vector((world_pos[0] + off[0], world_pos[1] + off[1], world_pos[2] + off[2]))
        root.keyframe_insert("location", frame=f)

        brace_u = _smoothstep(115.0, float(f_hit - 1), ef) if ef < float(f_hit) else 0.0
        gasp_u = _smoothstep(265.0, float(f_hit - 1), ef) if ef < float(f_hit) else 0.0
        hit_u = _smoothstep(float(f_hit), float(f_hit + 30), ef) if float(f_hit) <= ef <= float(b2_1) else 0.0
        recoil_env = (
            _smoothstep(float(f_punch - 1), float(f_punch + 15), ef)
            * (1.0 - _smoothstep(float(f_punch + 22), float(f_punch + 82), ef))
            if ef >= float(b6_0)
            else hit_u * 0.65
        )
        look_chest = (
            _smoothstep(1555.0, 1615.0, ef) * (1.0 - _smoothstep(1752.0, 1792.0, ef))
            if ef >= float(b6_0)
            else 0.0
        )
        pluck_u = _smoothstep(float(f_reach), float(f_pluck), ef) if ef >= float(b6_0) else 0.0
        hold_u = _smoothstep(float(f_pluck), float(f_pluck + 45), ef) if ef >= float(b6_0) else 0.0
        flick_u = _smoothstep(float(f_flick), 1895.0, ef) if ef >= float(b6_0) else 0.0
        lower_u = _smoothstep(1945.0, 2045.0, ef) if ef >= float(b6_0) else 0.0
        smirk = _smoothstep(1755.0, 1795.0, ef) if ef >= float(b6_0) else 0.0
        jaw_open = (
            0.8 + 1.7 * brace_u + 3.0 * gasp_u
            if ef < float(f_hit)
            else (5.5 + 4.5 * hit_u if ef <= float(b2_1) else 8.5 * recoil_env)
        )

        mpfb.apply_natural_stance(rig, frame=f, weight_shift=0.18, breath_phase=(ef / float(C.FPS)) * 2.2, knee_bend=0.06)
        mpfb.set_bone_char_rot(rig, "spine02", 3.5 * brace_u - 10.0 * recoil_env, 0.0, 0.0, frame=f)
        mpfb.set_bone_char_rot(
            rig,
            "head",
            2.5 * brace_u - 6.5 * recoil_env + 12.0 * look_chest,
            0.0,
            -9.0 * (1.0 - smirk) + 10.0 * smirk,
            frame=f,
        )
        mpfb.apply_facial_acting(
            rig,
            t=ef / float(C.FPS),
            frame=f,
            jaw_open_deg=jaw_open,
            brow_lift=-0.25 * (1.0 - smirk) + 0.15 * smirk,
            smile=0.48 * smirk,
            eye_yaw_deg=0.0 if ef <= float(b2_1) else 6.0 * smirk,
            eye_pitch_deg=9.0 * look_chest + 3.0 * (1.0 - look_chest),
        )
        # Left arm low & wide of chest (unobstructed black POLICE vest!)
        mpfb.apply_arm_with_clavicle(
            rig, "l", (-10.0, -32.0 - 6.0 * brace_u + 10.0 * recoil_env, 6.0), (-26.0, 0.0, 12.0), frame=f
        )

        # Right arm: low guard -> mid-chest open-then-pinch grab -> forward hold -> outward flick -> relaxed hero
        if ef < float(f_reach):
            r_ua = (-10.0, 32.0 + 6.0 * brace_u - 10.0 * recoil_env, -6.0)
            r_la = (-26.0, 0.0, -12.0)
            r_pose = "shock" if recoil_env > 0.5 else "relaxed"
        elif ef <= float(f_pluck):
            r_ua = (_lerp(-10.0, -38.0, pluck_u), _lerp(32.0, 22.0, pluck_u), _lerp(-6.0, 14.0, pluck_u))
            r_la = (_lerp(-26.0, -68.0, pluck_u), 0.0, _lerp(-12.0, -32.0, pluck_u))
            r_pose = "point" if ef >= 1726.0 else "relaxed"
        elif ef < float(f_flick):
            r_ua = (_lerp(-38.0, -60.0, hold_u), _lerp(22.0, 16.0, hold_u), _lerp(14.0, 6.0, hold_u))
            r_la = (_lerp(-68.0, -52.0, hold_u), 0.0, _lerp(-32.0, -10.0, hold_u))
            r_pose = "point"
        elif ef <= 1945.0:
            r_ua = (_lerp(-60.0, -56.0, flick_u), _lerp(16.0, 38.0, flick_u), _lerp(6.0, -18.0, flick_u))
            r_la = (_lerp(-52.0, -28.0, flick_u), 0.0, _lerp(-10.0, 22.0, flick_u))
            r_pose = "present"
        else:
            r_ua = (_lerp(-56.0, -8.0, lower_u), _lerp(38.0, 26.0, lower_u), _lerp(-18.0, -4.0, lower_u))
            r_la = (_lerp(-28.0, -18.0, lower_u), 0.0, _lerp(22.0, -8.0, lower_u))
            r_pose = "relaxed"

        mpfb.apply_arm_with_clavicle(rig, "r", r_ua, r_la, frame=f)
        mpfb.apply_hand_gesture(rig, "l", "shock" if recoil_env > 0.5 else "relaxed", frame=f)
        mpfb.apply_hand_gesture(rig, "r", r_pose, frame=f)

    _set_fcurve_constant_at_frames(root, {b2_1, b5_1})
    _set_fcurve_constant_at_frames(rig, {b2_1, b5_1})

    visible_meshes = _visible_human_meshes(root, set())
    return {
        "root": root,
        "armature": rig,
        "meshes": visible_meshes,
        "hidden_weapons": [],
        "backend": "mpfb2_fallback",
    }


def _build_target_officer(col: bpy.types.Collection) -> dict[str, Any]:
    """
    Build `Target_Officer` using Blendkit PKO Studio 4K Rigify Police/SWAT Officer
    (`b176584e-0412-4876-80b2-1143545e09b6`), polished via
    `vest_materials.polish_pko_officer_materials(t_root)`, with automatic MPFB2 fallback.
    """
    world_pos = C.TARGET_POS
    target_fwd_xy = C.TARGET_FWD_XY

    loaded_ok = False
    t_root: bpy.types.Object | None = None
    try:
        t_root = cc0.load_blendkit_model(
            OFFICER_ASSET_ID,
            root_name="Target_Officer_Root",
            collection=col,
            target_max_dim_m=TARGET_HEIGHT_M,
            ground_z0=True,
        )
        loaded_ok = t_root is not None
    except Exception as err:
        print(f"[Characters Fallback] Blendkit PKO Officer '{OFFICER_ASSET_ID}' failed ({err}); switching to MPFB2!")

    if not loaded_ok or t_root is None:
        officer = _build_mpfb_officer_fallback(col, world_pos, target_fwd_xy)
    else:
        # 1. Strip embedded sniper rifles (`TAC_50` / `Rifle` / `Scop` / `Magazine`) & Rigify widgets
        hidden_weapons = _hide_embedded_weapons(t_root)
        excluded_ptrs = {o.as_pointer() for o in hidden_weapons}

        # 2. Clear imported T-pose/stray actions and reset pose bones
        arm = _find_primary_armature(t_root)
        _clear_imported_actions_and_reset_pose(t_root, arm)
        bpy.context.view_layer.update()

        # 3. Re-normalize standing height (1.80 m) & ground feet at Z=0 strictly from visible human meshes
        visible_meshes = _visible_human_meshes(t_root, excluded_ptrs)
        if not visible_meshes:
            print(f"[Characters Fallback] Blendkit '{OFFICER_ASSET_ID}' yielded 0 visible human meshes; switching to MPFB2!")
            officer = _build_mpfb_officer_fallback(col, world_pos, target_fwd_xy)
        else:
            _renormalize_human_height_and_ground(t_root, visible_meshes, target_height_m=TARGET_HEIGHT_M)
            _set_eye_and_lash_shadow_flags(t_root, excluded_ptrs)

            # 4. Detect rest facing direction & orient root cleanly toward `C.TARGET_FWD_XY` at `C.TARGET_POS`
            rest_fwd_xy = _detect_rest_forward_xy(t_root, arm, visible_meshes)
            yaw_rad = _yaw_rad_from_rest_to_target(rest_fwd_xy, target_fwd_xy)
            t_root.rotation_mode = "XYZ"
            t_root.rotation_euler = Euler((0.0, 0.0, yaw_rad), "XYZ")
            t_root.location = Vector(world_pos)
            bpy.context.view_layer.update()

            # 5. Polish AAA 4K PKO officer materials (matte tactical black vest, skin warmth, eye depth)
            if hasattr(vest_materials, "polish_pko_officer_materials"):
                try:
                    vest_materials.polish_pko_officer_materials(t_root)
                except Exception as err:
                    print(f"[Characters Warning] vest_materials.polish_pko_officer_materials failed: {err}")

            # 6. Switch Rigify arms cleanly to FK (`IK_FK = 1.0`) & animate across ALL V2 beats!
            _switch_rigify_arms_to_fk(arm)
            _animate_officer_rigify(t_root, arm, target_fwd_xy, world_pos)

            officer = {
                "root": t_root,
                "armature": arm,
                "meshes": visible_meshes,
                "hidden_weapons": hidden_weapons,
                "backend": "blendkit_pko",
            }

    # Hide `Target_Officer` 100% during Beat 3..5 (`f=349..1500`) using CONSTANT keyframes!
    # Exclude permanently hidden embedded weapons & Rigify widgets so they NEVER unhide!
    b2_1 = C.BEATS["beat2_bullet_hit"][1]     # 348
    b3_0 = C.BEATS["beat3_layers_labels"][0]  # 349
    b5_1 = C.BEATS["beat5_net_stop"][1]       # 1500
    b6_0 = C.BEATS["beat6_hero_throw"][0]     # 1501

    officer_vis_objs: list[bpy.types.Object] = list(officer["meshes"])
    if officer["armature"] is not None:
        officer_vis_objs.append(officer["armature"])
    officer_vis_objs.append(officer["root"])

    _keyframe_visibility_schedule(
        officer_vis_objs,
        (
            (1, False),
            (b2_1, False),
            (b3_0, True),
            (b5_1, True),
            (b6_0, False),
            (C.TOTAL_FRAMES, False),
        ),
    )

    arm_ref = officer["armature"]
    officer["right_hand_bone"] = _find_bone_name(
        arm_ref, ("hand_fk.R", "DEF-hand.R", "wrist.R", "hand.R")
    )
    officer["pinch_bone"] = _find_bone_name(
        arm_ref, ("f_index.03.R", "f_index.02.R", "finger2-3.R", "hand_fk.R", "wrist.R")
    )

    print(
        f"[Characters Officer] backend={officer['backend']} | visible_meshes={len(officer['meshes'])} | "
        f"stripped_weapons={len(officer['hidden_weapons'])} | hidden f={b3_0}..{b5_1} | "
        f"hand_bone={officer['right_hand_bone']} pinch_bone={officer['pinch_bone']}",
        flush=True,
    )
    return officer


# ─────────────────────────────────────────────────────────────────────────────
# 5. Shooter_Hand: Bare-Forearm Anatomical Right-Hand Pistol Grip (f=1..114)
# ─────────────────────────────────────────────────────────────────────────────

def _resolve_glock_grip_and_trigger(gun_info: dict[str, Any] | None) -> tuple[Vector, Vector, str]:
    """
    Resolve the tactical P320 / Glock 9mm's REAL world-space `grip_center_world` and
    `trigger_world` at frame 1:
      1. Prefer explicit `grip_center_world` from `gun_info` (auto-unwrapping `gun_info["glock"]`),
         falling back to lower-grip vertex bbox measurement or `C.GUN_REST_POS`.
      2. For `trigger_world`, locate the TRUE trigger blade inside the trigger guard:
         - First inspect any dedicated `"trigger"` mesh (excluding `"guard"`) under `anchor`.
         - Otherwise compute aspect-ratio-compensated trigger blade coordinates from `bmin_world`
           & `bmax_world` (handling extended-magazine P320 `H/L > 0.75` where the trigger blade
           sits at `x_frac=0.442, z_frac=0.670` instead of below the trigger guard at `0.55*H`).
         - Fallback cleanly to `gun_info["trigger_world"]` or contract fallback.
    """
    info = gun_info or {}
    if "glock" in info and isinstance(info["glock"], dict):
        info = info["glock"]

    grip_val = info.get("grip_center_world") or info.get("grip_world") or info.get("grip_center")
    trig_val = info.get("trigger_world") or info.get("trigger_pos_world") or info.get("trigger_pos")
    bmin_val = info.get("bmin_world")
    bmax_val = info.get("bmax_world")

    anchor = info.get("anchor") or bpy.data.objects.get("Hero_Glock_Anchor")
    measured_grip: Vector | None = None
    measured_trig: Vector | None = None
    trig_src = ""
    bmin_w: Vector | None = Vector(bmin_val) if bmin_val is not None else None
    bmax_w: Vector | None = Vector(bmax_val) if bmax_val is not None else None

    if anchor is not None:
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        meshes = [
            o
            for o in _collect_descendants(anchor)
            if o.type == "MESH" and o.data and len(o.data.vertices) > 0 and not o.hide_render
        ]
        if meshes:
            if bmin_w is None or bmax_w is None:
                bmin_w, bmax_w = _world_bounds_of_meshes(meshes)

            # Priority 1 for trigger: dedicated trigger blade mesh under Hero_Glock_Anchor
            trig_meshes = [
                m for m in meshes if "trigger" in m.name.lower() and "guard" not in m.name.lower()
            ]
            if trig_meshes:
                tmin, tmax = _world_bounds_of_meshes(trig_meshes)
                if (tmax - tmin).length > 0.004:
                    measured_trig = 0.5 * (tmin + tmax)
                    trig_src = "trigger_mesh_exact"

            if grip_val is None:
                h = max(1e-4, bmax_w.z - bmin_w.z)
                mid_x = 0.5 * (bmin_w.x + bmax_w.x)
                z_grip_max = bmin_w.z + 0.42 * h
                gxs: list[float] = []
                gys: list[float] = []
                gzs: list[float] = []
                for m in meshes:
                    mw = m.matrix_world
                    n_v = len(m.data.vertices)
                    step = max(1, n_v // 5000)
                    for iv in range(0, n_v, step):
                        p = mw @ m.data.vertices[iv].co
                        if p.z < z_grip_max and p.x < mid_x + 0.015:
                            gxs.append(p.x)
                            gys.append(p.y)
                            gzs.append(p.z)
                if gxs:
                    measured_grip = Vector((
                        0.5 * (min(gxs) + max(gxs)),
                        0.5 * (min(gys) + max(gys)),
                        0.5 * (min(gzs) + max(gzs)),
                    ))

    # Priority 2 for trigger: aspect-ratio-aware P320/Glock trigger blade center inside trigger guard
    if measured_trig is None and bmin_w is not None and bmax_w is not None:
        len_x = max(1e-4, bmax_w.x - bmin_w.x)
        h_z = max(1e-4, bmax_w.z - bmin_w.z)
        mid_y = 0.5 * (bmin_w.y + bmax_w.y)
        if (h_z / len_x) > 0.75:
            # Extended-mag tactical P320 (verified exact on QA render: x_frac=0.442, z_frac=0.670)
            measured_trig = Vector((bmin_w.x + 0.442 * len_x, mid_y, bmin_w.z + 0.670 * h_z))
            trig_src = "p320_bbox_calibrated"
        else:
            measured_trig = Vector((bmin_w.x + 0.455 * len_x, mid_y, bmin_w.z + 0.615 * h_z))
            trig_src = "compact_bbox_calibrated"

    fallback_grip = Vector((C.GUN_REST_POS[0] - 0.056, C.GUN_REST_POS[1], C.GUN_REST_POS[2] - 0.044))
    fallback_trig = Vector((C.GUN_REST_POS[0] - 0.012, C.GUN_REST_POS[1], C.GUN_REST_POS[2] + 0.025))

    grip_world = Vector(grip_val) if grip_val is not None else (measured_grip or fallback_grip)
    trig_world = measured_trig if measured_trig is not None else (Vector(trig_val) if trig_val is not None else fallback_trig)
    source = (
        f"gun_info+{trig_src}"
        if (grip_val is not None and trig_src)
        else (
            "gun_info_exact"
            if (grip_val is not None and trig_val is not None)
            else ("glock_mesh_bbox" if (measured_grip is not None or measured_trig is not None) else "contract_fallback")
        )
    )
    return grip_world, trig_world, source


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
    """
    Set an MPFB2 pose bone to exact absolute rig-space rotation `r_target_rig` (compensating for
    any parent chain rotations and bone rest roll). Call `view_layer.update()` after each link.
    """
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


def _align_shooter_right_arm_to_pistol(
    rig: bpy.types.Object,
    pitch_deg: float,
    prev_quats: dict[str, Quaternion],
    frame: int,
) -> None:
    """
    Align `Shooter_Hand`'s right arm (`clavicle.R -> upperarm01.R -> lowerarm01.R -> wrist.R`)
    cleanly onto the `+X` pistol barrel axis using rest-pose-invariant basis alignment so:
      - Bare muscular forearm enters cleanly from screen-left (`+X`, gentle `+6°` athletic angle)
        with ZERO awkward 65° vertical elbow tilt and ZERO wrist twist.
      - Back of hand faces straight `-Y` (toward camera) and palm faces straight `+Y` (pressing
        flush onto the entire camera-facing `-Y` side of the P320 grip with ZERO diagonal
        slice-through of the grip!).
      - Hand pitches synchronously with `pitch_deg` during recoil muzzle flip.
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

    # Exact anatomical inner-palm / flexor normal in rest pose (pointing inward +X on right arm)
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

    # Transform exact world shooting vectors into rig space (`Shooter_Hand_Root` faces +X)
    inv_rig3 = rig.matrix_world.to_3x3().normalized().inverted()
    pitch_rad = math.radians(float(pitch_deg))
    pitch_la = math.radians(6.0 + 0.65 * float(pitch_deg))

    ua_dir_w = Vector((0.92, 0.24, -0.28)).normalized()
    la_dir_w = Vector((math.cos(pitch_la), -0.04, math.sin(pitch_la))).normalized()
    wr_dir_w = Vector((math.cos(pitch_rad), 0.0, math.sin(pitch_rad))).normalized()
    palm_w = Vector((0.0, 1.0, 0.0))  # Palm dead-straight +Y onto grip; dorsum dead-straight -Y to camera!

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
    thumb_base_rot: tuple[float, float, float] = (18.0, -22.0, 18.0),
) -> None:
    """
    Wrap `Shooter_Hand`'s right digits anatomically around the P320 pistol grip with the
    back of the hand covering the camera-facing `-Y` side and the index finger visibly ON the trigger:
      - `finger3-1..3.R`, `finger4-1..3.R`, `finger5-1..3.R`: curled tightly (`(58, 72, 48)` deg X)
        wrapping cleanly around the FRONT of the grip onto the far `+Y` side.
      - `finger2-1..3.R` (Index): extends straight forward along the camera-facing `-Y` side of
        the frame (`(8, 0, -14)`) and hooks directly inward (`(34 + 12*sq, 0, 0)`,
        `(28 + 10*sq, 0, 0)`) right onto the trigger blade (`EV["trigger_pull"]..EV["gunshot"]`).
      - `finger1-1..3.R` (Thumb): wraps snugly over the top-backstrap onto the far `+Y` side
        (`(18, -22, 18)`, `(14, 0, 0)`, `(10, 0, 0)`) — NEVER floating above the slide!
    """
    mpfb.apply_hand_gesture(rig, "r", "relaxed", frame=frame)
    sq = max(0.0, min(1.0, float(trigger_squeeze)))
    finger_rots: dict[str, tuple[float, float, float]] = {
        # Thumb: wraps snugly over top-backstrap onto far +Y side (below slide!)
        "finger1-1.R": thumb_base_rot,
        "finger1-2.R": (14.0, 0.0, 0.0),
        "finger1-3.R": (10.0, 0.0, 0.0),
        # Index finger: extends straight forward along -Y side of frame & hooks inward onto trigger!
        "finger2-1.R": (8.0, 0.0, -14.0),
        "finger2-2.R": (34.0 + 12.0 * sq, 0.0, 0.0),
        "finger2-3.R": (28.0 + 10.0 * sq, 0.0, 0.0),
        # Lower 3 fingers (middle, ring, pinky): curled tightly around FRONT of grip onto far +Y side
        "finger3-1.R": (58.0, -4.0, 0.0),
        "finger3-2.R": (72.0, -2.0, 0.0),
        "finger3-3.R": (48.0, 0.0, 0.0),
        "finger4-1.R": (58.0, -5.0, 0.0),
        "finger4-2.R": (72.0, -2.5, 0.0),
        "finger4-3.R": (48.0, 0.0, 0.0),
        "finger5-1.R": (58.0, -6.0, 0.0),
        "finger5-2.R": (72.0, -3.0, 0.0),
        "finger5-3.R": (48.0, 0.0, 0.0),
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
    """
    Measure posed world positions of:
      1. `metacarpal3.R` distal tail (middle knuckle on the camera-facing `-Y` side of the grip),
      2. `finger2-2.R` distal tail (middle phalanx / DIP joint hooking directly onto the trigger),
      3. `finger2-3.R` distal tail (index fingertip).
    """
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


def _build_shooter_hand(
    col: bpy.types.Collection,
    gun_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build bare-forearm `Shooter_Hand` gripping the 4K tactical P320 with true anatomical right-hand
    wrapping:
      - Clean bare muscular forearm & hand (NO buttoned dress-shirt cuff!), dark pants & boots.
      - Back of hand & wrist cover the camera-facing `-Y` side of the P320 grip (`y = -0.024`) with
        palm flush against the `-Y` grip face (ZERO grip poking through palm!).
      - Lower 3 fingers curled tightly around the front of the grip onto `+Y`; thumb tucked snugly
        over the top-backstrap onto `+Y` below the slide; index finger visibly extending along the
        `-Y` side of the frame and hooking directly onto the trigger blade (`EV["trigger_pull"]`!).
      - Explicit index-to-trigger refinement (`finger2-2.R` vs `trigger_world`, clamped `±1.5 cm`
        in X/Z with Y locked) + exact `0.000mm` recoil tracking across `f=1..114`.
    """
    shooter_cfg: dict[str, Any] = {
        "gender": 1.0,
        "age": 0.55,
        "muscle": 0.64,
        "weight": 0.48,
        "height": 0.58,
        "target_height_m": TARGET_HEIGHT_M,
        "skin_assets": ["young_caucasian_male.mhmat", "middleage_caucasian_male.mhmat"],
        "hair_assets": ["short04.mhclo"],
        "hair_tint_rgb": (0.05, 0.03, 0.018),
        "hair_tint_fac": 0.82,
        # Bare muscular upper body & forearm (NO shirt cuff!) + dark tactical pants & boots
        "pants_assets": ["elvs_emt_uniform_pants_male.mhclo", "elvs_cargo_pants.mhclo"],
        "pants_tint_rgb": (0.08, 0.09, 0.11),
        "pants_tint_fac": 0.74,
        "shoe_assets": ["mindfront_shoes_biker_boots_male.mhclo", "toigo_ankle_boots_male.mhclo"],
        "shoe_tint_rgb": (0.07, 0.07, 0.08),
        "shoe_tint_fac": 0.68,
    }
    shooter_actor = mpfb.create_realistic_scientist(
        name="Shooter_Hand",
        floor_z=0.0,
        start_xy=(0.0, 0.0),
        yaw_deg=0.0,
        cfg=shooter_cfg,
    )
    s_rig = shooter_actor["rig"]
    s_body = shooter_actor["body"]
    s_equipped = shooter_actor.get("equipped", {}) or {}

    # Rich natural warm skin (`Gamma 1.24, Sat 1.18, Val 0.78`) + lower-body-only shrink (bare arm untouched!)
    _warm_grade_mpfb_skin(s_body, gamma=1.24, hue=0.496, sat=1.18, val=0.78)
    _apply_underclothes_shrink(s_body, include_upper_body=False)

    if s_equipped.get("Pants") is not None:
        _multiply_obj_base_color(
            s_equipped["Pants"],
            (0.08, 0.09, 0.11, 1.0),
            0.78,
            roughness=0.78,
            sheen_weight=0.04,
            tag="ShooterPolish_Pants",
        )

    s_root = bpy.data.objects.new("Shooter_Hand_Root", None)
    s_root.empty_display_type = "PLAIN_AXES"
    s_root.empty_display_size = 0.15
    col.objects.link(s_root)
    s_rig.parent = s_root
    _link_hierarchy_to_collection(s_root, col)

    # Face +X cleanly toward Target_Officer (`view_layer.update()` BEFORE bone alignment!)
    s_yaw = _yaw_deg_from_minus_y(C.SHOOTER_FWD_XY)
    s_root.rotation_mode = "XYZ"
    s_root.rotation_euler = Euler((0.0, 0.0, math.radians(s_yaw)), "XYZ")
    s_root.location = Vector(C.SHOOTER_POS)
    bpy.context.view_layer.update()

    b1_1 = C.BEATS["beat1_shoot_wide"][1]  # 168
    f_trig = C.EV["trigger_pull"]          # 38
    f_shot = C.EV["gunshot"]               # 41
    f_sback = C.EV["slide_max_back"]       # 46
    f_sret = C.EV["slide_return"]          # 54

    recoil_frames = sorted(
        f
        for f in (
            {1, 24, f_trig - 2, f_trig, f_shot - 1, f_shot, f_shot + 1, f_shot + 2, f_shot + 3, f_shot + 4}
            | {f_sback, f_sback + 2, f_sback + 4, f_sret - 2, f_sret, f_sret + 4, f_sret + 10, f_sret + 16}
            | {66, 67, 114, 115, b1_1}
        )
        if 1 <= f <= b1_1
    )

    # Pose right arm aligned cleanly along +X pistol axis & left arm tucked DOWN & BACK (never in frame!)
    prev_quats: dict[str, Quaternion] = {}
    for f in recoil_frames:
        bpy.context.scene.frame_set(f)
        mpfb.apply_natural_stance(s_rig, frame=f, weight_shift=0.0, breath_phase=0.0, knee_bend=0.05)
        rec = C.glock_recoil_at(float(f))
        _align_shooter_right_arm_to_pistol(s_rig, float(rec["pitch_deg"]), prev_quats, frame=f)
        # Left arm tucked cleanly DOWN & BACK so it NEVER appears in frame
        mpfb.apply_arm_with_clavicle(s_rig, "l", (48.0, 26.0, -22.0), (24.0, 0.0, 0.0), frame=f)
        mpfb.apply_hand_gesture(s_rig, "l", "relaxed", frame=f)
        # Visible realistic trigger pull right across EV["trigger_pull"]..EV["gunshot"]..EV["slide_max_back"]
        trig_sq = (
            _smoothstep(float(f_trig - 2), float(f_shot), float(f))
            * (1.0 - _smoothstep(float(f_sback + 2), float(f_sret), float(f)))
        )
        _pose_pistol_grip_hand(s_rig, frame=f, trigger_squeeze=trig_sq)

    # ── Exact Anatomical Right-Hand Auto-Snap (-Y Camera Side Covering Grip!) + Index-to-Trigger Refinement ──
    grip_center_world, trigger_world, grip_src = _resolve_glock_grip_and_trigger(gun_info)
    # Camera sits at -Y (Shooter's right side): back of right hand & knuckles sit on the CAMERA SIDE (-Y)
    # covering the right face of the P320 grip while inner palm presses flush onto the -Y grip face!
    desired_palm_f1 = grip_center_world + Vector((0.008, -0.024, 0.014))
    gun_rest_vec = Vector(C.GUN_REST_POS)

    bpy.context.scene.frame_set(1)
    raw_palm_world, bone_tag, _, _ = _find_knuckle_and_index_world(s_rig)

    if raw_palm_world is not None:
        base_shooter_pos = s_root.location + (desired_palm_f1 - raw_palm_world)
        s_root.location = base_shooter_pos
        bpy.context.view_layer.update()

        # Explicit index-to-trigger refinement: inspect `finger2-2.R` (middle phalanx distal joint)
        # vs `trigger_world` and adjust X/Z (clamped ±1.5 cm, Y locked at -0.024!) so the index
        # finger physically rests on the trigger blade inside the trigger guard!
        refine_dx = 0.0
        refine_dz = 0.0
        _, _, f22_pre, _ = _find_knuckle_and_index_world(s_rig)
        if f22_pre is not None:
            # Palmar finger skin sits ~6mm behind bone centerline (-X): place bone +6mm ahead of trigger center
            target_f22 = Vector((trigger_world.x + 0.006, trigger_world.y, trigger_world.z))
            delta_idx = target_f22 - f22_pre
            refine_dx = max(-0.015, min(0.015, float(delta_idx.x)))
            refine_dz = max(-0.015, min(0.015, float(delta_idx.z)))
            desired_palm_f1 = desired_palm_f1 + Vector((refine_dx, 0.0, refine_dz))
            base_shooter_pos = base_shooter_pos + Vector((refine_dx, 0.0, refine_dz))
            s_root.location = base_shooter_pos
            bpy.context.view_layer.update()

        # Verify thumb stays snugly below slide & wrapped onto far +Y side (never floating above slide!)
        info_g = gun_info.get("glock", gun_info) if isinstance(gun_info, dict) else {}
        bmin_g = Vector(info_g["bmin_world"]) if info_g.get("bmin_world") is not None else None
        bmax_g = Vector(info_g["bmax_world"]) if info_g.get("bmax_world") is not None else None
        slide_limit_z = (
            bmin_g.z + 0.78 * (bmax_g.z - bmin_g.z)
            if (bmin_g is not None and bmax_g is not None)
            else (trigger_world.z + 0.018)
        )
        chosen_thumb_rot = (18.0, -22.0, 18.0)
        thumb_tip_f1 = _find_thumb_tip_world(s_rig)
        if thumb_tip_f1 is not None and (
            thumb_tip_f1.z > slide_limit_z or thumb_tip_f1.y < grip_center_world.y - 0.010
        ):
            best_score = 1e9
            pb_t1 = s_rig.pose.bones.get("finger1-1.R")
            if pb_t1 is not None:
                for cand_rot in (
                    (18.0, -22.0, 18.0),
                    (24.0, -24.0, 24.0),
                    (24.0, 24.0, -18.0),
                    (28.0, 14.0, -14.0),
                    (30.0, -12.0, 12.0),
                ):
                    pb_t1.rotation_mode = "XYZ"
                    pb_t1.rotation_euler = Euler(
                        (math.radians(cand_rot[0]), math.radians(cand_rot[1]), math.radians(cand_rot[2])),
                        "XYZ",
                    )
                    tt = _find_thumb_tip_world(s_rig)
                    if tt is None:
                        continue
                    above_pen = max(0.0, tt.z - slide_limit_z) * 40.0
                    cam_pen = max(0.0, (grip_center_world.y - 0.004) - tt.y) * 25.0
                    height_err = abs(tt.z - (slide_limit_z - 0.018))
                    sc = above_pen + cam_pen + height_err
                    if sc < best_score:
                        best_score = sc
                        chosen_thumb_rot = cand_rot
                pb_t1.rotation_mode = "XYZ"
                pb_t1.rotation_euler = Euler(
                    (
                        math.radians(chosen_thumb_rot[0]),
                        math.radians(chosen_thumb_rot[1]),
                        math.radians(chosen_thumb_rot[2]),
                    ),
                    "XYZ",
                )
                if chosen_thumb_rot != (18.0, -22.0, 18.0):
                    for f in recoil_frames:
                        pb_t1.keyframe_insert("rotation_euler", frame=f)

        grip_rel_to_gun = desired_palm_f1 - gun_rest_vec

        # Lock 0.000mm at EVERY recoil frame so wrist/palm/index stay locked on P320 through recoil!
        for f in recoil_frames:
            bpy.context.scene.frame_set(f)
            rec = C.glock_recoil_at(float(f))
            rot_glock = Euler((0.0, math.radians(-rec["pitch_deg"]), 0.0), "XYZ").to_matrix()
            glock_shift = Vector((rec["kick_dx"], 0.0, 0.004 * (rec["pitch_deg"] / 9.5)))
            desired_palm_f = gun_rest_vec + glock_shift + (rot_glock @ grip_rel_to_gun)

            cur_palm_f, _, _, _ = _find_knuckle_and_index_world(s_rig)
            if cur_palm_f is not None:
                s_root.location = s_root.location + (desired_palm_f - cur_palm_f)
            else:
                s_root.location = base_shooter_pos + glock_shift
            s_root.keyframe_insert("location", frame=f)

        # Verify exact post-snap deltas at frame 1 and print detailed diagnostics!
        bpy.context.scene.frame_set(1)
        snapped_palm_world, _, snapped_f22_world, snapped_idx_world = _find_knuckle_and_index_world(s_rig)
        snapped_thumb_world = _find_thumb_tip_world(s_rig)
        snap_err_mm = (
            (snapped_palm_world - desired_palm_f1).length * 1000.0
            if snapped_palm_world is not None
            else -1.0
        )
        palm_vs_grip = (
            (snapped_palm_world - grip_center_world)
            if snapped_palm_world is not None
            else Vector((0.0, 0.0, 0.0))
        )
        f22_vs_trig = (
            (snapped_f22_world - trigger_world)
            if snapped_f22_world is not None
            else Vector((0.0, 0.0, 0.0))
        )
        idx_vs_trig = (
            (snapped_idx_world - trigger_world)
            if snapped_idx_world is not None
            else Vector((0.0, 0.0, 0.0))
        )
        snap_report: dict[str, Any] = {
            "source": grip_src,
            "bone": bone_tag,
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
            f"[Characters GripSnap] src={grip_src} bone={bone_tag} | "
            f"palm_world={snap_report['palm_world']} | "
            f"grip_center_world={snap_report['grip_center_world']} | "
            f"palm-grip={snap_report['palm_vs_grip_delta']} | "
            f"trigger_world={snap_report['trigger_world']} | "
            f"f22-trigger={snap_report['f22_vs_trigger_delta']} | "
            f"index_tip-trigger={snap_report['index_tip_vs_trigger_delta']} | "
            f"thumb_tip={snap_report['thumb_tip_world']} (rot={chosen_thumb_rot}) | "
            f"refine_dx_dz={snap_report['refine_dx_dz_mm']}mm | "
            f"snap_err={snap_report['snap_error_mm']:.3f}mm | "
            f"shooter_root={snap_report['base_shooter_pos']}",
            flush=True,
        )
    else:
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
            "base_shooter_pos": tuple(round(v, 4) for v in base_shooter_pos),
            "grip_center_world": tuple(round(v, 4) for v in grip_center_world),
            "trigger_world": tuple(round(v, 4) for v in trigger_world),
            "snap_error_mm": -1.0,
        }
        print(f"[Characters GripSnap Warning] Hand bone not found; used fallback pos {snap_report['base_shooter_pos']}")

    # Show `Shooter_Hand` through f=114, CONSTANT-hidden from f=115 onward so Beat 1B chase camera never clips it!
    shooter_hide_frame = 115
    shooter_all = _collect_descendants(s_root)
    _keyframe_visibility_schedule(
        shooter_all,
        (
            (1, False),
            (shooter_hide_frame - 1, False),
            (shooter_hide_frame, True),
            (C.TOTAL_FRAMES, True),
        ),
    )

    s_meshes = [o for o in shooter_all if o.type == "MESH"]
    return {
        "root": s_root,
        "armature": s_rig,
        "meshes": s_meshes,
        "snap_report": snap_report,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. Public Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def build_characters(gun_info: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Build the complete V2 cast:
      1. `Target_Officer` (AAA 4K Blendkit PKO Rigify SWAT/Police Officer in black vest with
         automatic MPFB2 fallback) animated across Beats 1B, 2A, 2B, hidden on Beats 3..5,
         returning on Beat 6A/6B/6C for kinetic recoil, heroic mid-chest slug grab & flick!
      2. `Shooter_Hand` (tight anatomically locked zero-clip pistol grip snapped 0.000mm onto
         the pistol's real grip bbox, visible on `f=1..114` and CONSTANT-hidden from `f=115`).
    """
    col = bpy.data.collections.get("Characters") or bpy.data.collections.new("Characters")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    _ensure_makehuman_packs()

    officer = _build_target_officer(col)
    shooter = _build_shooter_hand(col, gun_info=gun_info)

    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    return {
        "target_root": officer["root"],
        "target_rig": officer["armature"],
        "target_armature": officer["armature"],
        "target_meshes": officer["meshes"],
        "target_backend": officer["backend"],
        "target_right_hand_bone": officer["right_hand_bone"],
        "target_pinch_bone": officer["pinch_bone"],
        "shooter_root": shooter["root"],
        "shooter_rig": shooter["armature"],
        "shooter_armature": shooter["armature"],
        "shooter_meshes": shooter["meshes"],
        "grip_snap_report": shooter["snap_report"],
    }
