"""
studio_rig_ik.py — Shared Character Rigging, Analytical 2-Bone IK, Wardrobe,
Calibrated Facial Presets & True-COM Ballistic Tumble (Blender 5.3 Standard).

Pure-Python importable with ZERO top-level `bpy` / `mathutils` imports (lazy
imports ONLY inside Blender-specific functions).
"""
from __future__ import annotations

import math
from typing import Any, Callable, Sequence

Vec3 = tuple[float, float, float]


def _clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def _unwrap_angle(angle: float, ref: float) -> float:
    return float(ref) + ((float(angle) - float(ref) + math.pi) % (2.0 * math.pi) - math.pi)


# ── 1. Pure-Python Gaze & Calibrated Facial Presets (Zero `bpy`) ────────────

CALIBRATED_FACE_PRESETS: dict[str, dict[str, float]] = {
    "shock_gasp": {"jaw_deg": 6.5, "lip_corner_out_m": 0.0072, "brow_lift_m": 0.0065, "lid_wide_deg": -8.5},
    "sneeze_scrunch": {"jaw_deg": 1.8, "squint": 0.92, "brow_pinch_m": -0.0055, "cheek_lift_m": 0.0050},
    "pain_wince": {"jaw_deg": 2.4, "squint": 0.75, "brow_pinch_m": -0.0045, "lip_corner_out_m": 0.0048},
    "smirk": {"jaw_deg": 0.8, "asym_brow_l_m": 0.0060, "asym_corner_l_m": 0.0068, "cheek_l_m": 0.0032},
    "wink": {"jaw_deg": 0.8, "wink_l_drop_m": -0.0115, "wink_l_lower_m": 0.0055, "cheek_l_m": 0.0032, "asym_brow_r_m": 0.0045},
}


def solve_world_gaze_angles(
    eye_world: Sequence[float], target_world: Sequence[float],
    head_fwd_xy: tuple[float, float] = (0.0, -1.0),
    max_yaw_deg: float = 18.0, max_pitch_deg: float = 14.0, converge_deg: float = 0.7,
) -> dict[str, float]:
    """Compute clamped MPFB2 gaze yaw/pitch + inward convergence (`0.7°` default)."""
    fx, fy = float(head_fwd_xy[0]), float(head_fwd_xy[1])
    flen = math.hypot(fx, fy)
    fx, fy = (fx / flen, fy / flen) if flen > 1e-9 else (0.0, -1.0)
    dx, dy, dz = (float(target_world[i]) - float(eye_world[i]) for i in range(3))
    if math.hypot(math.hypot(dx, dy), dz) < 1e-9:
        yaw = pitch = 0.0
    else:
        d_fwd, d_left = dx * fx + dy * fy, dx * (-fy) + dy * fx
        horiz = max(math.hypot(d_fwd, d_left), 1e-9)
        yaw = _clamp(math.degrees(math.atan2(d_left, d_fwd)), -abs(float(max_yaw_deg)), abs(float(max_yaw_deg)))
        pitch = _clamp(math.degrees(math.atan2(-dz, horiz)), -abs(float(max_pitch_deg)), abs(float(max_pitch_deg)))
    conv = float(converge_deg)
    return {"yaw_deg": yaw, "pitch_deg": pitch, "left_yaw_deg": yaw - conv, "right_yaw_deg": yaw + conv}


# ── 2. Blender 5.3 Headless Rigify & MPFB2 Wardrobe Fixes ───────────────────

def force_rigify_fk_arms(arm: Any) -> int:
    """Force Rigify arms to FK (`IK_FK=1.0`), strip arm drivers, mute `_ik`, enable `_fk`."""
    if arm is None or getattr(arm, "pose", None) is None:
        return 0
    fixed = 0
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if "IK_FK" in pb.keys() and ("arm" in low or "hand" in low):
            pb["IK_FK"] = 1.0
        if "FK_limb_follow" in pb.keys() and "arm" in low:
            pb["FK_limb_follow"] = 0.0
        if "IK_Stretch" in pb.keys() and "arm" in low:
            pb["IK_Stretch"] = 0.0
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in dp and any(t in dp for t in ("upper_arm", "forearm", "hand")):
                try:
                    ad.drivers.remove(drv)
                    fixed += 1
                except Exception:
                    pass
    for pb in arm.pose.bones:
        if not any(t in pb.name.lower() for t in ("upper_arm", "forearm", "hand")):
            continue
        for con in pb.constraints:
            sub, cname = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cname and "fk" not in cname):
                con.influence, con.mute = 0.0, True
                fixed += 1
            elif "_fk" in sub or "fk_" in sub or ("fk" in cname and "ik" not in cname):
                con.influence, con.mute = 1.0, False
                fixed += 1
    return fixed


def apply_underclothes_shrink(
    body_obj: Any, strength: float = -0.011, mod_name: str = "UnderClothes_Shrink"
) -> Any:
    """Add bind-space `DISPLACE` shrink BEFORE `ARMATURE`, excluding wrist/hand/neck/foot."""
    if body_obj is None or getattr(body_obj, "type", None) != "MESH":
        return None
    inc = ("spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip")
    exc = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")
    sel = {g.index for g in body_obj.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}
    if not sel:
        return None
    vg = body_obj.vertex_groups.get(mod_name) or body_obj.vertex_groups.new(name=mod_name)
    for v in body_obj.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in sel)
        if w > 0.15:
            vg.add([v.index], min(1.0, w), "REPLACE")
    mod = body_obj.modifiers.get(mod_name) or body_obj.modifiers.new(name=mod_name, type="DISPLACE")
    mod.vertex_group, mod.strength, mod.mid_level = vg.name, float(strength), 0.0
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    cur_idx = next((i for i, m in enumerate(body_obj.modifiers) if m == mod), None)
    if arm_idx is not None and cur_idx is not None and cur_idx > arm_idx:
        body_obj.modifiers.move(cur_idx, arm_idx)
    return mod


def cinch_shirt_cuffs(
    shirt_obj: Any, wrist_world_pts: Sequence[Sequence[float]], radius_m: float = 0.075, cinch_factor: float = 0.76
) -> int:
    """Smoothly taper flared sleeve vertices within `radius_m` of each wrist center radially inward."""
    from mathutils import Vector  # type: ignore[import-not-found]
    if shirt_obj is None or getattr(shirt_obj, "type", None) != "MESH":
        return 0
    rad_lim, cf = max(1e-5, float(radius_m)), _clamp(float(cinch_factor), 0.25, 1.0)
    m_w, m_inv = shirt_obj.matrix_world, shirt_obj.matrix_world.inverted()
    wrists = [Vector((float(p[0]), float(p[1]), float(p[2]))) for p in wrist_world_pts]
    moved = 0
    for v in shirt_obj.data.vertices:
        pw = m_w @ v.co
        for wpt in wrists:
            rel = pw - wpt
            dist = rel.length
            if 1e-6 < dist < rad_lim:
                u = 1.0 - (dist / rad_lim)
                v.co = m_inv @ (wpt + rel * (1.0 - (1.0 - cf) * (u * u * (3.0 - 2.0 * u))))
                moved += 1
                break
    if moved:
        shirt_obj.data.update()
    return moved


# ── 3. Closed-Loop Analytical 2-Bone IK (Zero IK Constraints, Headless) ─────

def _set_pb_quat(pb: Any, q_new: Any, prev_quats: dict[str, Any] | None, frame: int | None) -> None:
    q = q_new.normalized()
    if prev_quats is not None:
        prev = prev_quats.get(pb.name)
        if prev is not None and prev.dot(q) < 0.0:
            q = -q
        prev_quats[pb.name] = q.copy()
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=int(frame))


def _aim_segment(pb: Any, cur_dir: Any, tgt_dir: Any, prev_quats: dict[str, Any] | None, frame: int | None) -> None:
    if cur_dir.length < 1e-6 or tgt_dir.length < 1e-6:
        return
    r_delta = cur_dir.normalized().rotation_difference(tgt_dir.normalized()).to_matrix()
    m_cur = pb.matrix.to_3x3()
    q_local_delta = (m_cur.inverted() @ r_delta @ m_cur).to_quaternion()
    _set_pb_quat(pb, pb.matrix_basis.to_quaternion() @ q_local_delta, prev_quats, frame)


def solve_two_bone_ik_world(
    rig: Any, upper_name: str, lower_name: str, end_name: str,
    target_world: Sequence[float], pole_world: Sequence[float],
    twist_names: Sequence[str] = (), prev_quats: dict[str, Any] | None = None, frame: int | None = None,
) -> float:
    """Analytical law-of-cosines 2-bone IK in armature space; returns world residual error (m)."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Quaternion, Vector  # type: ignore[import-not-found]
    pb_up, pb_lo, pb_end = rig.pose.bones[upper_name], rig.pose.bones[lower_name], rig.pose.bones.get(end_name)
    for tw in twist_names:
        if tw in rig.pose.bones:
            _set_pb_quat(rig.pose.bones[tw], Quaternion((1.0, 0.0, 0.0, 0.0)), prev_quats, frame)
    bpy.context.view_layer.update()

    inv_rig = rig.matrix_world.inverted()
    tgt_w = Vector((float(target_world[0]), float(target_world[1]), float(target_world[2])))
    tgt_r, pole_r = inv_rig @ tgt_w, inv_rig @ Vector((float(pole_world[0]), float(pole_world[1]), float(pole_world[2])))
    b_up, b_lo, b_end = rig.data.bones[upper_name], rig.data.bones[lower_name], rig.data.bones.get(end_name)
    l1 = max(1e-4, (b_lo.head_local - b_up.head_local).length)
    l2 = max(1e-4, (b_end.head_local - b_lo.head_local).length if b_end else (b_lo.tail_local - b_lo.head_local).length)

    s_pt = pb_up.head.copy()
    d_vec = tgt_r - s_pt
    d = _clamp(d_vec.length, abs(l1 - l2) + 1e-4, l1 + l2 - 1e-4)
    u_dir = d_vec.normalized() if d_vec.length > 1e-6 else Vector((0.0, -1.0, 0.0))
    p_vec = pole_r - s_pt
    p_perp = p_vec - u_dir * p_vec.dot(u_dir)
    if p_perp.length < 1e-6:
        p_perp = u_dir.cross(Vector((0.0, 0.0, 1.0)) if abs(u_dir.z) < 0.9 else Vector((1.0, 0.0, 0.0)))
    p_perp.normalize()

    cos_a = _clamp((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -0.9999, 0.9999)
    e_pt = s_pt + u_dir * (l1 * cos_a) + p_perp * (l1 * math.sqrt(max(0.0, 1.0 - cos_a * cos_a)))
    w_pt = s_pt + u_dir * d
    _aim_segment(pb_up, pb_lo.head - pb_up.head, e_pt - s_pt, prev_quats, frame)
    bpy.context.view_layer.update()
    end_cur = pb_end.head if pb_end is not None else pb_lo.tail
    _aim_segment(pb_lo, end_cur - pb_lo.head, w_pt - pb_lo.head, prev_quats, frame)
    bpy.context.view_layer.update()
    return float((rig.matrix_world @ (pb_end.head if pb_end is not None else pb_lo.tail) - tgt_w).length)


# ── 4. Calibrated Facial Preset Driver & True-COM Ballistic Tumble ──────────

def _set_char_rot(rig: Any, bname: str, rx: float, ry: float, rz: float, frame: int | None) -> bool:
    from mathutils import Euler  # type: ignore[import-not-found]
    if bname not in rig.pose.bones:
        return False
    pb, m_rest = rig.pose.bones[bname], rig.data.bones[bname].matrix_local.to_3x3()
    r_ch = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix()
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", (m_rest.inverted() @ r_ch @ m_rest).to_quaternion()
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=int(frame))
    return True


def _set_char_loc(rig: Any, bname: str, dx: float, dy: float, dz: float, frame: int | None) -> bool:
    from mathutils import Vector  # type: ignore[import-not-found]
    if bname not in rig.pose.bones:
        return False
    pb = rig.pose.bones[bname]
    pb.location = rig.data.bones[bname].matrix_local.to_3x3().inverted() @ Vector((dx, dy, dz))
    if frame is not None:
        pb.keyframe_insert("location", frame=int(frame))
    return True


def apply_calibrated_face_preset(
    rig: Any, preset_name: str, intensity: float = 1.0, frame: int | None = None, rig_type: str = "mpfb2"
) -> bool:
    """Apply an anatomically clamped `CALIBRATED_FACE_PRESETS` pose with `jaw_calm` safety."""
    p = CALIBRATED_FACE_PRESETS.get(preset_name)
    if p is None or rig is None or getattr(rig, "pose", None) is None:
        return False
    k = _clamp(float(intensity), 0.0, 1.5)
    jaw = _clamp(p.get("jaw_deg", 0.0) * k, 0.0, 14.0)
    jaw_calm = max(0.35, 1.0 - jaw / 12.0)
    out_m, ac_l = p.get("lip_corner_out_m", 0.0) * k * jaw_calm, p.get("asym_corner_l_m", 0.0) * k * jaw_calm
    brow_up, brow_pin = p.get("brow_lift_m", 0.0) * k, p.get("brow_pinch_m", 0.0) * k
    lid_w, sq = p.get("lid_wide_deg", 0.0) * k, _clamp(p.get("squint", 0.0) * k, 0.0, 1.0)
    chk, chk_l = p.get("cheek_lift_m", 0.0) * k, p.get("cheek_l_m", 0.0) * k
    ab_l, ab_r = p.get("asym_brow_l_m", 0.0) * k, p.get("asym_brow_r_m", 0.0) * k
    wk_drop, wk_low = p.get("wink_l_drop_m", 0.0) * k, p.get("wink_l_lower_m", 0.0) * k
    hit = False

    if rig_type.lower() == "rigify":
        if "jaw_master" in rig.pose.bones:
            pb_j = rig.pose.bones["jaw_master"]
            pb_j.rotation_mode, pb_j.rotation_euler = "XYZ", (math.radians(jaw), 0.0, 0.0)
            if frame is not None:
                pb_j.keyframe_insert("rotation_euler", frame=int(frame))
            hit = True
        lid_du = (-lid_w / 8.5) * 0.0018 - sq * 0.0045
        rigify_locs = [
            ("lip.L", out_m + 0.5 * ac_l, 0.5 * out_m + 0.4 * ac_l, ac_l - 0.3 * out_m),
            ("lip.R", -out_m, 0.5 * out_m, -0.3 * out_m),
            ("lid.T.L.002", 0.0, 0.0, lid_du + wk_drop),
            ("lid.T.R.002", 0.0, 0.0, lid_du + (0.0012 * k if wk_drop < 0.0 else 0.0)),
            ("lid.B.L.002", 0.0, 0.0, sq * 0.0032 + wk_low), ("lid.B.R.002", 0.0, 0.0, sq * 0.0032),
            ("cheek.T.L.001", 0.0, 0.0, chk + chk_l), ("cheek.T.R.001", 0.0, 0.0, chk),
        ] + [(f"brow.T.{s}.{i}", (1.0 if s == "L" else -1.0) * brow_pin * 0.4, 0.0, brow_up + brow_pin + (ab_l if s == "L" else ab_r))
             for s in ("L", "R") for i in ("001", "002", "003")]
        for bname, dx, dy, dz in rigify_locs:
            hit |= _set_char_loc(rig, bname, dx, dy, dz, frame)
        return hit

    lid_base = -5.0 + lid_w + sq * 19.0
    lid_l = 27.5 * _clamp(-wk_drop / 0.0115, 0.0, 1.0) if wk_drop < -1e-5 else lid_base
    lid_r = -6.5 if wk_drop < -1e-5 else lid_base
    for bname, rx in (("jaw", jaw), ("orbicularis03.L", _clamp(lid_l, -11.5, 29.0)), ("orbicularis03.R", _clamp(lid_r, -11.5, 29.0))):
        hit |= _set_char_rot(rig, bname, rx, 0.0, 0.0, frame)
    for bname, dx, dy, dz in (
        ("orbicularis04.L", 0.0, 0.0, sq * 0.0020 + wk_low * 0.35), ("orbicularis04.R", 0.0, 0.0, sq * 0.0020),
        ("oculi01.L", brow_pin * 0.45, 0.0, brow_up + brow_pin + ab_l), ("oculi01.R", -brow_pin * 0.45, 0.0, brow_up + brow_pin + ab_r),
        ("risorius03.L", out_m + 0.55 * ac_l, 0.35 * out_m + 0.45 * ac_l, ac_l - 0.25 * out_m),
        ("risorius03.R", -out_m, 0.35 * out_m, -0.25 * out_m),
        ("levator05.L", 0.3 * (chk + chk_l), -0.35 * (chk + chk_l), chk + chk_l),
        ("levator05.R", -0.3 * chk, -0.35 * chk, chk),
    ):
        hit |= _set_char_loc(rig, bname, dx, dy, dz, frame)
    return hit


def _iter_fcurves_safe(action: Any) -> list[Any]:
    if action is None:
        return []
    out = [fc for ly in getattr(action, "layers", []) or [] for st in getattr(ly, "strips", []) or []
           for bag in getattr(st, "channelbags", []) or [] for fc in getattr(bag, "fcurves", []) or []]
    return out if out else (list(action.fcurves) if hasattr(action, "fcurves") else [])


def animate_com_ballistic_tumble(
    obj: Any, com_local: Sequence[float], pos_fn: Callable[[float], Sequence[float]],
    rot_euler_fn: Callable[[float], Sequence[float]], frames: Sequence[int], interp: str = "LINEAR",
) -> Any:
    """Keyframe `loc = p_com - R @ com_local` so asymmetric props spin cleanly around true COM."""
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    com_v = Vector((float(com_local[0]), float(com_local[1]), float(com_local[2])))
    prev_e: Vec3 | None = None
    fset: set[int] = set()
    for f in frames:
        fi = int(f)
        fset.add(fi)
        p_com = Vector([float(c) for c in pos_fn(float(fi))[:3]])
        raw = rot_euler_fn(float(fi))
        cur = (float(raw[0]), float(raw[1]), float(raw[2]))
        if prev_e is not None:
            cur = tuple(_unwrap_angle(cur[i], prev_e[i]) for i in range(3))  # type: ignore[assignment]
        prev_e = cur
        eul = Euler(cur, "XYZ")
        obj.rotation_mode, obj.rotation_euler = "XYZ", eul
        obj.location = p_com - (eul.to_matrix() @ com_v)
        obj.keyframe_insert("location", frame=fi)
        obj.keyframe_insert("rotation_euler", frame=fi)
    ad = getattr(obj, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in _iter_fcurves_safe(ad.action):
            if getattr(fc, "data_path", "") in ("location", "rotation_euler"):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in fset:
                        kp.interpolation = interp
    return obj
