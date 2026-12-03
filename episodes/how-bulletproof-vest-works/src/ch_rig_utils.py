"""
ch_rig_utils.py — Blender 5.3.0 Slotted-Action, Rigify Cleanup, Facing & Math Helpers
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

import vest_contract as C  # noqa: E402

TARGET_HEIGHT_M: float = float(getattr(C, "TARGET_HEIGHT_M", 1.80))
OFFICER_ASSET_ID: str = C.ASSET_IDS.get(
    "hero_officer_blendkit", "b176584e-0412-4876-80b2-1143545e09b6"
)

_EMBEDDED_WEAPON_TOKENS: tuple[str, ...] = (
    "tac_50", "tac50", "tac-50", "rifle", "sniper", "scop", "scope",
    "magazine", "bipod", "silencer", "suppressor", "gun", "weapon", "muzzle", "rifle_barrel",
)
_PROTECTED_HUMAN_TOKENS: tuple[str, ...] = (
    "vest", "shirt", "pant", "trouser", "boot", "shoe", "glove", "helmet",
    "head", "body", "face", "eye", "hair", "beard", "teeth", "tongue",
    "pouch", "holster", "belt", "armor", "plate", "carrier", "jacket", "uniform", "hand", "skin",
)
_WIDGET_PREFIXES: tuple[str, ...] = ("WGT-", "WGT_", "CS_", "WGTS_")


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
    """Detect embedded sniper rifle meshes (`TAC_50` / `Rifle` / `Scop` / `Magazine`)."""
    if obj.type != "MESH":
        return False
    obj_low = obj.name.lower()
    mat_names = [
        s.material.name.lower() for s in getattr(obj, "material_slots", []) if s.material is not None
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
        elif _is_embedded_weapon_mesh(obj):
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
        o for o in _collect_descendants(root)
        if o.type == "MESH" and o.as_pointer() not in excluded and not _is_widget_object(o) and not o.hide_render
    ]


def _world_bounds_of_meshes(meshes: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for m_obj in meshes:
        if m_obj.type != "MESH" or not m_obj.data or len(m_obj.data.vertices) == 0:
            continue
        for corner in m_obj.bound_box:
            w = m_obj.matrix_world @ Vector(corner)
            min_v.x, min_v.y, min_v.z = min(min_v.x, w.x), min(min_v.y, w.y), min(min_v.z, w.z)
            max_v.x, max_v.y, max_v.z = max(max_v.x, w.x), max(max_v.y, w.y), max(max_v.z, w.z)
    if min_v.x > 1e8:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    return min_v, max_v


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
        if c.lower() in lower_map:
            return lower_map[c.lower()]
    return None


def _detect_rest_forward_xy(
    root: bpy.types.Object,
    arm: bpy.types.Object | None,
    meshes: list[bpy.types.Object],
) -> tuple[float, float]:
    """Detect a freshly normalized character's rest facing direction in world XY before yaw rotation."""
    votes: list[Vector] = []
    if arm is not None and arm.data is not None:
        mw = arm.matrix_world
        head_b = _find_bone_name(arm, ("head", "DEF-head", "DEF-spine.006", "spine.006", "Head", "mixamorig:Head"))
        face_cands = (
            "eyes", "eye.L", "eye.R", "MCH-eye.L", "MCH-eye.R", "DEF-eye.L",
            "jaw_master", "jaw", "DEF-jaw", "nose", "DEF-nose", "nose_master",
        )
        if head_b is not None:
            hb = arm.data.bones[head_b]
            head_pos = mw @ (0.5 * (hb.head_local + hb.tail_local))
            for fc in face_cands:
                fb_name = _find_bone_name(arm, (fc,))
                if fb_name is not None:
                    fpos = mw @ arm.data.bones[fb_name].head_local
                    dv = Vector((fpos.x - head_pos.x, fpos.y - head_pos.y, 0.0))
                    if dv.length > 0.015:
                        votes.append(dv.normalized())
        for toe_c, foot_c in (
            (("toe.L", "DEF-toe.L", "toe_fk.L"), ("foot_fk.L", "DEF-foot.L", "foot.L")),
            (("toe.R", "DEF-toe.R", "toe_fk.R"), ("foot_fk.R", "DEF-foot.R", "foot.R")),
        ):
            tb_n, ft_n = _find_bone_name(arm, toe_c), _find_bone_name(arm, foot_c)
            if tb_n is not None and ft_n is not None:
                tp, fp = mw @ arm.data.bones[tb_n].tail_local, mw @ arm.data.bones[ft_n].head_local
                dv = Vector((tp.x - fp.x, tp.y - fp.y, 0.0))
                if dv.length > 0.03:
                    votes.append(dv.normalized() * 1.5)

    eye_meshes = [
        m for m in meshes
        if any(tok in m.name.lower() for tok in ("eye", "cornea", "iris", "lash", "goggle", "glass"))
        and "brow" not in m.name.lower()
    ]
    if eye_meshes and meshes:
        min_all, max_all = _world_bounds_of_meshes(meshes)
        emin, emax = _world_bounds_of_meshes(eye_meshes)
        dv = Vector((0.5 * (emin.x + emax.x - min_all.x - max_all.x), 0.5 * (emin.y + emax.y - min_all.y - max_all.y), 0.0))
        if dv.length > 0.015:
            votes.append(dv.normalized() * 1.5)

    if not votes:
        return (0.0, -1.0)
    avg = sum(votes, Vector((0.0, 0.0, 0.0)))
    if avg.length < 1e-4:
        return (0.0, -1.0)
    avg.normalize()
    cardinals = ((0.0, -1.0), (0.0, 1.0), (1.0, 0.0), (-1.0, 0.0))
    best = max(cardinals, key=lambda c: avg.x * c[0] + avg.y * c[1])
    print(f"[Characters Facing] '{root.name}' detected rest forward={best} (raw=({avg.x:+.2f}, {avg.y:+.2f}), votes={len(votes)})")
    return best


def _yaw_rad_from_rest_to_target(rest_xy: tuple[float, float], target_xy: tuple[float, float]) -> float:
    """Compute world Z rotation (radians) rotating `rest_xy` onto `target_xy`."""
    diff = math.atan2(target_xy[1], target_xy[0]) - math.atan2(rest_xy[1], rest_xy[0])
    while diff > math.pi:
        diff -= 2.0 * math.pi
    while diff < -math.pi:
        diff += 2.0 * math.pi
    return diff


def _yaw_deg_from_minus_y(target_fwd_xy: tuple[float, float]) -> float:
    """MPFB2 spawns facing -Y (0, -1). Return Z-rotation degrees to face `target_fwd_xy`."""
    return math.degrees(_yaw_rad_from_rest_to_target((0.0, -1.0), target_fwd_xy))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)
