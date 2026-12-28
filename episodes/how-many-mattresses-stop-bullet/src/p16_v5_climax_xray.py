"""p16_v5_climax_xray.py — S3-16 V5Q2 Clean 3-Step Ladder Climb + Full On-Mattress Supine Flop, Plush Duvet & X-Ray (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import goyal_hero_rig_facs as hero_facs, p16_hero_acting as ACT, p16_v4_upgrade as V4UP  # noqa: E402
import p16_xray_coils as XRAY, studio_animation as SA, studio_v5_hard_surface as V5HS  # noqa: E402

_LADDER_V5_POS, _LADDER_V5_ROT_Z = Vector((1.36, 0.80, 0.0)), 75.0
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))


def _set_euler_bone(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    ACT._set_q_local(rig, bn, q, f, pq)


def _key_climax_beat(rig: Any, body: Any, f: int, pq: dict[str, Quaternion], root_local: Vector, facs: dict[str, float], kw: dict[str, Any]) -> None:
    """Pose hero with full 3D root orientation (clean climb + full supine on-mattress flop) & safe outward arm IK."""
    rx_r, ry_r, rz_r = (math.radians(float(v)) for v in kw.get("rot_xyz", (0.0, 0.0, float(kw.get("yaw", 0.0)))))
    rot_e = Euler((rx_r, ry_r, rz_r), "XYZ")
    rig.location = Vector(kw["pelvis_w"]) - (rot_e.to_matrix() @ root_local)
    rig.rotation_mode, rig.rotation_euler = "XYZ", rot_e
    rig.keyframe_insert("location", frame=int(f)); rig.keyframe_insert("rotation_euler", frame=int(f))
    sx, sy, sz = kw.get("spine", (0.0, 0.0, 0.0))
    br, jaw = float(kw.get("breath", 0.0)), max(0.0, min(10.0, float(kw.get("jaw", 0.0))))
    ep, ey, ec, lid = float(kw.get("eye_p", 0.0)), float(kw.get("eye_yaw", 0.0)), float(kw.get("eye_conv", 0.8)), kw.get("lid", (-1.8, 0.0))
    for bn, rx, ry, rz in (
        ("spine05", sx * 0.28, sy * 0.25, sz * 0.25), ("spine04", sx * 0.28 + br * 0.25, sy * 0.25, sz * 0.25),
        ("spine03", sx * 0.26 + br * 0.85, sy * 0.30, sz * 0.30), ("spine02", sx * 0.18 + br * 0.40, sy * 0.20, sz * 0.20),
        ("neck01", *kw.get("neck", (0.0, 0.0, 0.0))), ("head", *kw.get("head", (0.0, 0.0, 0.0))), ("jaw", jaw, 0.0, 0.0),
        ("eye.L", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey - ec))),
        ("eye.R", max(-14.0, min(14.0, ep)), 0.0, max(-18.0, min(18.0, ey + ec))),
        ("orbicularis03.L", lid[0], 0.0, 0.0), ("orbicularis04.L", lid[1], 0.0, 0.0),
        ("orbicularis03.R", lid[0], 0.0, 0.0), ("orbicularis04.R", lid[1], 0.0, 0.0),
    ): _set_euler_bone(rig, bn, rx, ry, rz, f, pq)
    lmode = kw.get("leg_mode", "ik")
    if lmode in ("supine", "vault"):
        legs = (("L", (-52.0, -8.0, 12.0), (88.0, 0.0, 0.0), (14.0, 0.0, 0.0)), ("R", (-46.0, 8.0, -10.0), (82.0, 0.0, 0.0), (14.0, 0.0, 0.0))) if lmode == "vault" else (("L", (-60.0, -8.0, 14.0), (86.0, 0.0, 0.0), (22.0, 0.0, 0.0)), ("R", (-62.0, -6.0, 16.0), (86.0, 0.0, 0.0), (22.0, 0.0, 0.0)))
        for side, ul, ll, ft in legs:
            _set_euler_bone(rig, f"upperleg01.{side}", *ul, f, pq); ACT._set_q_local(rig, f"upperleg02.{side}", _Q_ID, f, pq)
            _set_euler_bone(rig, f"lowerleg01.{side}", *ll, f, pq); ACT._set_q_local(rig, f"lowerleg02.{side}", _Q_ID, f, pq)
            _set_euler_bone(rig, f"foot.{side}", *ft, f, pq)
    ACT._apply_hand(rig, "L", kw.get("hand_l", "soft"), f); ACT._apply_hand(rig, "R", kw.get("hand_r", "soft"), f)
    bpy.context.view_layer.update()
    if lmode == "ik":
        for side, lspec in (("L", kw["leg_l"]), ("R", kw["leg_r"])): ACT._solve_leg_ik(rig, side, lspec[0], lspec[1], lspec[2], f, pq, float(lspec[3]) if len(lspec) > 3 else 0.0)
    for side, aspec in (("L", kw["arm_l"]), ("R", kw["arm_r"])): ACT._solve_arm_ik(rig, side, aspec[0], aspec[1], f, pq, aspec[2], aspec[3])
    hero_facs.keyframe_facs_values(body, {k: float(facs.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _sculpt_plush_quilted_duvet(duv: Any) -> None:
    """Turn rigid grey duvet slab into a lofty 44mm box-quilted deep-navy comforter with organic draped folds."""
    if duv is None or duv.type != "MESH" or duv.get("_v5q2_plush"): return
    me, basis = duv.data, (duv.data.shape_keys.key_blocks.get("Basis") if duv.data.shape_keys else None)
    for idx, vt in enumerate(me.vertices):
        x, y, z = float(vt.co.x), float(vt.co.y), float(vt.co.z)
        it, isk = SA.smoothstep(-0.004, 0.008, z), SA.smoothstep(-0.010, -0.045, z)
        qu, qv = abs(math.sin(math.pi * x / 0.24)), abs(math.sin(math.pi * (y + 0.12) / 0.22))
        bfl = ((max(0.0, qu * qv) ** 0.55) * 0.028 - 0.005 * (1.0 - SA.smoothstep(0.0, 0.20, min(qu, qv))) + 0.0055 * math.sin(6.8 * x + 3.2 * y) * math.cos(5.4 * y - 2.6 * x) + 0.016) * it
        ry = (-0.020 * math.sin(9.5 * x + 0.7) - 0.011 * math.cos(17.5 * x - 0.4)) * isk * SA.smoothstep(-0.46, -0.58, y)
        rx = (0.016 * math.sin(10.5 * y + 0.5)) * isk * SA.smoothstep(0.76, 0.88, abs(x)) * (1.0 if x >= 0.0 else -1.0)
        nc = Vector((x + rx, y + ry, z + bfl + (0.018 * math.sin(7.2 * x + 0.3) + 0.010 * math.cos(14.0 * x)) * isk))
        vt.co = nc
        if basis is not None: basis.data[idx].co = nc
    me.update(); duv["_v5q2_plush"] = True
    if (md := bpy.data.materials.get("Mat_P16_TowerDuvet")) is not None and md.use_nodes:
        nt = md.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and not nd.inputs[6].is_linked: nd.inputs[6].default_value, nd.inputs[7].default_value = (0.012, 0.026, 0.056, 1.0), (0.026, 0.050, 0.098, 1.0)
        if bs is not None: [setattr(bs.inputs[k], "default_value", v) for k, v in (("Roughness", 0.94), ("Diffuse Roughness", 0.88), ("Sheen Weight", 0.30), ("Specular IOR Level", 0.06)) if k in bs.inputs and not bs.inputs[k].is_linked]

def _animate_flop_secondary_physics(props: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Sculpt plush quilted duvet + sync -48mm body-weight sag under supine hero (-0.04, 1.02) & pillow cushion."""
    f_fl, st, duv = int(C.EV["bed_top_flop"]), {"duvet_dep": False, "m3_sag": False, "pillows": 0}, (props.get("tower_duvet") or bpy.data.objects.get("P16_Tower_Duvet"))
    _sculpt_plush_quilted_duvet(duv)
    if duv is not None and duv.type == "MESH" and duv.data.shape_keys and (sk := duv.data.shape_keys.key_blocks.get("SeatedWeight")):
        hx_l, hy_l = -0.04 - float(C.TOWER_CENTER_XY[0]), 1.02 - float(C.TOWER_CENTER_XY[1])
        for idx, vt in enumerate(duv.data.vertices):
            d2 = ((vt.co.x - hx_l) / 0.56) ** 2 + ((vt.co.y - hy_l) / 0.30) ** 2
            sk.data[idx].co = Vector((vt.co.x, vt.co.y, vt.co.z - 0.048 * math.exp(-d2) * SA.smoothstep(-0.025, 0.008, vt.co.z) + math.exp(-((math.sqrt(d2) - 1.08) / 0.32) ** 2) * 0.015 * SA.smoothstep(-0.015, 0.008, vt.co.z)))
        duv.data.shape_keys.animation_data_clear()
        for fr, vl in ((1, 0.0), (f_fl - 6, 0.0), (f_fl - 1, 0.26), (f_fl + 2, 1.0), (f_fl + 7, 0.82), (f_fl + 13, 0.95), (f_fl + 22, 0.92), (tf, 0.92)): sk.value = vl; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(duv.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); st["duvet_dep"] = True
    if (m3 := bpy.data.objects.get("P16_Tower_M3")) is not None and m3.type == "MESH":
        if not m3.data.shape_keys: m3.shape_key_add(name="Basis", from_mix=False)
        sk_s, mw, inv = (m3.data.shape_keys.key_blocks.get("FlopCornerSag") or m3.shape_key_add(name="FlopCornerSag", from_mix=False)), m3.matrix_world, m3.matrix_world.inverted()
        for idx, vt in enumerate(m3.data.vertices):
            pw = mw @ vt.co; sk_s.data[idx].co = inv @ Vector((pw.x, pw.y, pw.z - 0.042 * math.exp(-(((pw.x + 0.04) / 0.60) ** 2 + ((pw.y - 1.02) / 0.36) ** 2)) * SA.smoothstep(float(C.Z_TOWER_TOP) - 0.16, float(C.Z_TOWER_TOP) - 0.02, pw.z)))
        for fr, vl in ((1, 0.0), (f_fl - 6, 0.0), (f_fl - 1, 0.24), (f_fl + 2, 1.0), (f_fl + 8, 0.78), (f_fl + 14, 0.92), (f_fl + 22, 0.88), (tf, 0.88)): sk_s.value = vl; sk_s.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(m3.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); st["m3_sag"] = True
    for nm, dz_pk, rx_pk, ry_pk, zh0 in (("P16_Tower_Pillow_L", -0.024, 5.0, -3.5, -0.018), ("P16_Tower_Pillow_R", 0.028, -5.5, 4.5, 0.0)):
        if (po := bpy.data.objects.get(nm)) is None: continue
        loc0, rot0 = po.location.copy(), po.rotation_euler.copy()
        for fr, k, zh in ((1, 0.0, 0.0), (f_fl - 2, 0.0, 0.0), (f_fl + 3, 1.0, zh0), (f_fl + 9, -0.15, zh0 * 0.7), (f_fl + 15, 0.30, zh0), (f_fl + 24, 0.0, zh0), (tf, 0.0, zh0)):
            po.location, po.rotation_euler = loc0 + Vector((0.0, 0.0, dz_pk * max(0.0, k) if dz_pk >= 0 else zh)), Euler((rot0.x + math.radians(rx_pk * k), rot0.y + math.radians(ry_pk * k), rot0.z), "XYZ")
            po.keyframe_insert("location", frame=fr); po.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(po, "BEZIER", handle_type="AUTO_CLAMPED"); st["pillows"] += 1
    return st


def upgrade_climax_climb_and_flop_v5(scene: Any, col: Any, hero: dict[str, Any], props: dict[str, Any], C: Any) -> dict[str, Any]:
    """V5Q2 Climax: Clean floor stance -> Step1/2/3 (outward elbows, flat soles, cap clearance) -> Full Supine Flop + Ceiling Glance."""
    _ = col; rig, body, swap_f, tf = hero["rig"], hero["body"], int(C.TOWER_SWAP_FRAME), int(C.TOTAL_FRAMES)
    if (lad := bpy.data.objects.get("V4_P16_BK_Stepladder")) is not None:
        lad.location, lad.rotation_mode = _LADDER_V5_POS.copy(), "XYZ"
        V4UP._clear_keys_from(lad, 1, paths={"location", "rotation_euler"})
        for fr, rx, ry in ((swap_f, 0.0, 0.0), (1374, 0.0, 0.0), (1380, 1.15, -0.85), (1385, -1.05, 0.80), (1390, 0.72, -0.55), (1396, -0.35, 0.25), (1404, 0.0, 0.0), (tf, 0.0, 0.0)):
            lad.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(_LADDER_V5_ROT_Z)), "XYZ"); lad.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(lad, "BEZIER", handle_type="AUTO_CLAMPED")

    V4UP._clear_keys_from(rig, swap_f)
    if body.data.shape_keys: V4UP._clear_keys_from(body.data.shape_keys, swap_f)
    for ob_h in (hero.get("parts", {}).get("shirt"), hero.get("parts", {}).get("pockets")):
        if ob_h and ob_h.data.shape_keys and (kb := ob_h.data.shape_keys.key_blocks.get("SeatedHemLift")): ob_h.data.shape_keys.animation_data_clear(); kb.value = 0.0
    rt_b = rig.data.bones.get("root"); root_local = Vector(rt_b.head_local[:]) if rt_b else Vector((0.0, 0.0607, 0.9304))

    # Outward elbow poles (Left y~0.30, Right y~1.22) gripping ladder outer side rails -> ZERO forearm-inside-torso!
    a_rlo = (((1.46, 0.61, 1.06), (1.84, 0.28, 1.22), (3.0, -2.5, -2.5), ((-0.90, 0.14, -0.40), (-0.38, 0.08, -0.92))),
             ((1.48, 0.92, 1.06), (1.78, 1.22, 1.22), (3.0, 2.5, 2.5), ((-0.90, -0.14, -0.40), (-0.38, -0.08, -0.92))))
    a_rmd = (((1.40, 0.63, 1.19), (1.74, 0.30, 1.34), (3.0, -2.5, -2.5), ((-0.90, 0.14, -0.40), (-0.38, 0.08, -0.92))),
             ((1.42, 0.93, 1.19), (1.68, 1.24, 1.34), (3.0, 2.5, 2.5), ((-0.90, -0.14, -0.40), (-0.38, -0.08, -0.92))))
    a_rhi = (((1.31, 0.66, 1.28), (1.66, 0.32, 1.50), (3.5, -2.5, -2.5), ((-0.92, 0.10, -0.38), (-0.38, 0.08, -0.92))),
             ((1.33, 0.94, 1.28), (1.60, 1.26, 1.50), (3.5, 2.5, 2.5), ((-0.92, -0.10, -0.38), (-0.38, -0.08, -0.92))))
    a_edg = (((0.90, 0.60, 1.37), (1.28, 0.32, 1.62), (4.0, -3.0, -3.0), ((-0.94, -0.06, -0.34), (-0.34, 0.04, -0.94))),
             ((0.92, 0.96, 1.37), (1.26, 1.26, 1.62), (4.0, 3.0, 3.0), ((-0.94, 0.06, -0.34), (-0.34, -0.04, -0.94))))
    a_vlt = (((0.42, 0.72, 1.40), (0.64, 0.48, 1.68), (3.0, -2.0, -2.0), ((-0.70, -0.48, -0.52), (-0.28, 0.04, -0.96))),
             ((0.76, 1.06, 1.40), (0.82, 1.34, 1.68), (3.0, 2.0, 2.0), ((0.40, 0.68, -0.60), (-0.20, 0.04, -0.98))))
    a_sup = (((-0.02, 1.26, 1.45), (-0.20, 1.50, 1.56), (2.0, -2.0, -2.0), ((0.88, -0.18, -0.44), (0.20, 0.08, -0.96))),
             ((-0.02, 0.86, 1.44), (-0.26, 0.78, 1.46), (2.0, 2.0, 2.0), ((0.92, -0.26, -0.28), (0.14, 0.10, -0.98))))
    # Boot sole offset dz=0.088, toe +0.219m forward -> ankles cleanly behind ladder feet (f1264) & centered on Rungs 1/2/3!
    l_fl_l, l_fl_r = ((2.06, 0.64, 0.089), (1.76, 0.44, 0.46), 0.0, -68.0), ((2.09, 0.83, 0.089), (1.79, 0.72, 0.46), 0.0, -68.0)
    l_s1_l, l_s2_r = ((1.74, 0.65, 0.344), (1.40, 0.48, 0.72), 0.0, -68.0), ((1.68, 0.81, 0.549), (1.34, 0.70, 0.92), 0.0, -70.0)
    l_s3_l, l_s3_r = ((1.61, 0.69, 0.759), (1.26, 0.54, 1.12), 0.0, -72.0), ((1.62, 0.82, 0.759), (1.28, 0.78, 1.12), 0.0, -72.0)

    f_idle = {"FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_BrowUp_Inner": 0.24, "FACS_LipPress": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_climb = {"FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.32, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_vert = {"FACS_EyeWide_L": 0.32, "FACS_EyeWide_R": 0.32, "FACS_BrowUp_Inner": 0.84, "FACS_BrowUp_Outer": 0.50, "FACS_JawOpen_Gasp": 0.26, "FACS_NeckTension": 0.48, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_flop = {"FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_BrowUp_Inner": 0.48, "FACS_JawOpen_Gasp": 0.20, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_ceil = {"FACS_Smirk_Cheeky": 0.38, "FACS_Smile_Big": 0.10, "FACS_EyeWide_L": 0.26, "FACS_EyeWide_R": 0.26, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.42, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_fl = dict(pelvis_w=(1.90, 0.74, 0.93), rot_xyz=(4.0, 0.0, -68.0), leg_mode="ik", leg_l=l_fl_l, leg_r=l_fl_r, spine=(8.0, 0.0, 0.0), neck=(-2.5, 0.0, 6.0), head=(-10.0, 1.0, 14.0), eye_p=-7.0, eye_yaw=6.0, jaw=0.5, arm_l=a_rlo[0], arm_r=a_rlo[1], hand_l="rung_grip", hand_r="rung_grip")
    p_sp = dict(pelvis_w=(-0.04, 1.04, 1.445), rot_xyz=(-74.0, -18.0, 68.0), leg_mode="supine", spine=(-6.0, 0.0, 0.0), neck=(2.0, 0.0, -4.0), head=(3.0, 2.0, -10.0), eye_p=-14.0, eye_yaw=-2.0, jaw=0.7, lid=(-2.6, 0.0), arm_l=a_sup[0], arm_r=a_sup[1], hand_l="soft", hand_r="soft")
    beats = [
        (1249, f_idle, {**p_fl, "breath": -0.35}), *ACT._blink(1274, f_idle, {**p_fl, "head": (-9.0, 0.8, 16.0), "breath": 0.45}),
        (1296, f_climb, {**p_fl, "pelvis_w": (1.85, 0.74, 0.96), "rot_xyz": (5.0, 0.0, -68.0), "leg_l": ((1.82, 0.65, 0.26), (1.48, 0.46, 0.64), 0.0, -68.0), "head": (-4.0, 0.0, 14.0), "eye_p": 1.0, "breath": -0.45}),
        (1314, f_climb, {**p_fl, "pelvis_w": (1.78, 0.74, 1.02), "rot_xyz": (6.0, 0.0, -68.0), "leg_l": l_s1_l, "leg_r": ((1.92, 0.84, 0.095), (1.58, 0.74, 0.48), 0.0, -68.0), "spine": (10.0, 0.6, 2.0), "arm_l": a_rmd[0], "arm_r": a_rmd[1], "head": (-3.0, 0.0, 16.0), "eye_p": 1.0, "breath": 0.55}),
        (1332, f_climb, {**p_fl, "pelvis_w": (1.74, 0.75, 1.15), "rot_xyz": (8.0, 0.0, -69.0), "leg_l": l_s1_l, "leg_r": ((1.72, 0.82, 0.44), (1.38, 0.72, 0.84), 0.0, -69.0), "spine": (12.0, -0.6, 2.0), "arm_l": a_rhi[0], "arm_r": a_rhi[1], "head": (-2.5, 0.0, 16.0), "breath": -0.50}),
        (1348, f_climb, {**p_fl, "pelvis_w": (1.70, 0.75, 1.22), "rot_xyz": (9.0, 0.0, -70.0), "leg_l": l_s1_l, "leg_r": l_s2_r, "spine": (13.0, -0.6, 2.0), "arm_l": a_rhi[0], "arm_r": a_rhi[1], "head": (-2.0, 0.0, 16.0), "breath": 0.60}),
        (1366, f_climb, {**p_fl, "pelvis_w": (1.60, 0.76, 1.38), "rot_xyz": (16.0, 0.0, -71.0), "leg_l": ((1.65, 0.68, 0.64), (1.30, 0.52, 1.02), 0.0, -71.0), "leg_r": l_s2_r, "spine": (14.0, 0.6, 2.0), "arm_l": a_edg[0], "arm_r": a_rhi[1], "hand_l": "mattress_flat", "hand_r": "rung_grip", "breath": -0.55}),
        (1382, f_vert, {"pelvis_w": (1.50, 0.76, 1.50), "rot_xyz": (24.0, -1.5, -72.0), "leg_mode": "ik", "leg_l": l_s3_l, "leg_r": l_s3_r, "spine": (16.0, -1.2, 2.0), "neck": (3.0, 0.5, 6.0), "head": (12.0, 2.0, 16.0), "eye_p": 10.5, "eye_yaw": 5.0, "jaw": 2.4, "lid": (-3.8, 0.0), "arm_l": a_edg[0], "arm_r": a_edg[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.65}),
        (1388, f_vert, {"pelvis_w": (1.44, 0.78, 1.52), "rot_xyz": (26.0, 1.2, -72.0), "leg_mode": "ik", "leg_l": l_s3_l, "leg_r": l_s3_r, "spine": (14.0, 1.0, 2.0), "neck": (1.0, 0.0, 4.0), "head": (5.0, 1.0, 12.0), "eye_p": 4.0, "eye_yaw": 2.0, "jaw": 1.6, "lid": (-3.0, 0.0), "arm_l": a_edg[0], "arm_r": a_edg[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": 0.55}),
        (1396, f_climb, {"pelvis_w": (0.60, 0.92, 1.56), "rot_xyz": (-16.0, -10.0, 4.0), "leg_mode": "vault", "spine": (2.0, 0.0, 0.0), "neck": (-2.0, 0.0, -2.0), "head": (-4.0, 0.5, -4.0), "eye_p": -4.0, "eye_yaw": 0.0, "jaw": 1.2, "arm_l": a_vlt[0], "arm_r": a_vlt[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.60}),
        (1402, f_flop, {**p_sp, "pelvis_w": (0.14, 1.00, 1.50), "rot_xyz": (-48.0, -14.0, 42.0), "spine": (-4.0, 0.0, 0.0), "head": (10.0, 1.0, -4.0), "eye_p": -2.0, "jaw": 1.8, "breath": -0.70}),
        (1408, f_flop, {**p_sp, "pelvis_w": (-0.04, 1.04, 1.430), "spine": (-6.0, 0.0, 0.0), "head": (16.0, 1.0, -5.0), "eye_p": 2.0, "jaw": 2.0, "breath": -0.85}),
        (1415, f_ceil, {**p_sp, "pelvis_w": (-0.04, 1.04, 1.448), "head": (3.0, 2.5, -10.0), "eye_p": -14.0, "eye_yaw": -2.0, "jaw": 1.0, "breath": 0.55}),
        (1422, f_ceil, {**p_sp, "head": (1.5, 3.0, -12.0), "eye_p": -14.0, "eye_yaw": -3.0, "breath": -0.35}),
        *ACT._blink(1428, f_ceil, {**p_sp, "head": (2.0, 2.5, -11.0), "eye_p": -14.0, "eye_yaw": -2.5, "breath": 0.42}),
        (tf, f_ceil, {**p_sp, "pelvis_w": (-0.04, 1.04, 1.440), "head": (3.5, -1.5, -8.0), "eye_p": -14.0, "eye_yaw": -1.5, "breath": -0.40}),
    ]
    beats.sort(key=lambda x: x[0])

    ad = rig.animation_data; saved_act, saved_slot = (ad.action, getattr(ad, "action_slot", None)) if ad else (None, None)
    solved, tmp_acts = [], []
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Bedroom_Env"}, rig=rig):
        if ad: ad.action = None
        try:
            for pb in rig.pose.bones: pb.rotation_mode, pb.rotation_quaternion, pb.rotation_euler, pb.location = "QUATERNION", _Q_ID.copy(), Euler((0.0, 0.0, 0.0), "XYZ"), Vector()
            bpy.context.view_layer.update(); pq: dict[str, Quaternion] = {}
            for fr, facs, kw in beats:
                _key_climax_beat(rig, body, fr, pq, root_local, facs, kw)
                solved.append((fr, rig.location.copy(), rig.rotation_euler.copy(), {pb.name: (pb.rotation_mode, pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.copy()) for pb in rig.pose.bones}))
                if rig.animation_data and rig.animation_data.action not in (None, saved_act): tmp_acts.append(rig.animation_data.action); rig.animation_data.action = None
        finally:
            if ad:
                ad.action = saved_act
                if saved_slot is not None and hasattr(ad, "action_slot"): ad.action_slot = saved_slot
            for ta in set(tmp_acts): bpy.data.actions.remove(ta, do_unlink=True)
        for fr, loc, rot, bpose in solved:
            rig.location, rig.rotation_mode, rig.rotation_euler = loc, "XYZ", rot; rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
            for bn, (rm, val) in bpose.items():
                pb = rig.pose.bones[bn]; pb.rotation_mode = rm
                if rm == "QUATERNION": pb.rotation_quaternion = val; pb.keyframe_insert("rotation_quaternion", frame=fr)
                else: pb.rotation_euler = val; pb.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(rig, swap_f - 1)
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); V4UP._set_cut_const(body.data.shape_keys, swap_f - 1)
    for fr in (swap_f, 1308, 1309, tf): scene.render.motion_blur_shutter = 0.18; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))
    sec_st = _animate_flop_secondary_physics(props, C, tf)
    return {"climb_keyframes": len(beats), "step_events": (1314, 1348, 1382, 1408), "secondary": sec_st}


def rebalance_forearm_twist_and_rom(rig: Any, C: Any) -> dict[str, Any]:
    """Algebraically transfer 68% twist onto lowerarm02.{L/R}, clamp |wrist twist|<=18deg & |FE|<=38deg (0 quat flips)."""
    ad = getattr(rig, "animation_data", None)
    if ad is None or ad.action is None: return {"rebalanced": 0}
    fcs, cuts, tf, out = list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))), {int(x) for x in C.HARD_CUT_PRE_FRAMES}, int(C.TOTAL_FRAMES), {}
    for s in ("L", "R"):
        bw, bl2 = f"wrist.{s}", f"lowerarm02.{s}"
        pw, pl2 = rig.pose.bones.get(bw), rig.pose.bones.get(bl2)
        if pw is None or pl2 is None: continue
        fw, fl = {fc.array_index: fc for fc in fcs if fc.data_path == f'pose.bones["{bw}"].rotation_quaternion'}, {fc.array_index: fc for fc in fcs if fc.data_path == f'pose.bones["{bl2}"].rotation_quaternion'}
        if len(fw) != 4 or len(fl) != 4: continue
        frs = sorted({int(round(kp.co.x)) for d in (fw, fl) for fc in d.values() for kp in fc.keyframe_points} | {max(1, min(tf, int(f))) for f in C.QA_HERO_FRAMES} | cuts | {min(tf, c + 1) for c in cuts})
        new_w, new_l, prev_w, prev_l = [], [], None, None
        for fr in frs:
            ew, el = Quaternion([float(fw[i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ"), Quaternion([float(fl[i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ")
            tw_tot = float(el.y) + float(ew.y); l2_y = max(-math.radians(80.0), min(math.radians(80.0), 0.68 * tw_tot)); w_y = max(-math.radians(18.0), min(math.radians(18.0), tw_tot - l2_y))
            if abs(w_y) >= math.radians(10.0) and (l2_y * w_y <= 0.0 or abs(l2_y) < 1.55 * abs(w_y)): l2_y = math.copysign(max(abs(l2_y), 1.65 * abs(w_y)), w_y)
            qn_w, qn_l = Euler((max(-math.radians(38.0), min(math.radians(38.0), float(ew.x))), w_y, max(-math.radians(22.0), min(math.radians(22.0), float(ew.z)))), "YXZ").to_quaternion().normalized(), Euler((float(el.x), l2_y, float(el.z)), "YXZ").to_quaternion().normalized()
            if prev_w is not None and (fr - 1) not in cuts and prev_w.dot(qn_w) < 0.0: qn_w = -qn_w
            if prev_l is not None and (fr - 1) not in cuts and prev_l.dot(qn_l) < 0.0: qn_l = -qn_l
            prev_w, prev_l = qn_w.copy(), qn_l.copy(); new_w.append((fr, qn_w)); new_l.append((fr, qn_l))
        for d in (fw, fl):
            for fc in d.values(): [fc.keyframe_points.remove(kp, fast=True) for kp in reversed(list(fc.keyframe_points))]
        for fr, q in new_w: pw.rotation_mode, pw.rotation_quaternion = "QUATERNION", q; pw.keyframe_insert("rotation_quaternion", frame=fr)
        for fr, q in new_l: pl2.rotation_mode, pl2.rotation_quaternion = "QUATERNION", q; pl2.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=(f'pose.bones["{bw}"].rotation_quaternion', f'pose.bones["{bl2}"].rotation_quaternion'))
        for cf in cuts: V4UP._set_cut_const(rig, cf)
        out[s] = len(frs)
    return out

def _splice_translucent(mat: Any, fac: float, rgb: tuple[float, float, float, float]) -> bool:
    if mat is None or not mat.use_nodes or not mat.node_tree or (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None or mat.node_tree.nodes.get("V5_TranslucentMix") is not None: return False
    nt = mat.node_tree
    if "Emission Strength" in bs.inputs and not bs.inputs["Emission Strength"].is_linked: bs.inputs["Emission Strength"].default_value = 0.0
    if not (dsts := [lk.to_socket for lk in list(bs.outputs["BSDF"].links)]): return False
    for lk in list(bs.outputs["BSDF"].links): nt.links.remove(lk)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader")
    tr.name, mx.name, tr.inputs["Color"].default_value, mx.inputs["Fac"].default_value = "V5_Translucent", "V5_TranslucentMix", rgb, float(fac)
    nt.links.new(bs.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); [nt.links.new(mx.outputs["Shader"], ds) for ds in dsts]; return True

def _add_jacquard_and_oren_nayar(mat: Any, diff_r: float = 0.80, bump_str: float = 0.16, wave_sc: tuple[float, float] = (36.0, 42.0)) -> bool:
    """Organic low-freq linen weave + Oren-Nayar diffuse roughness (kills high-frequency pinstripe moire!)."""
    if mat is None or not mat.use_nodes or not mat.node_tree or (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: return False
    nt = mat.node_tree
    [setattr(bs.inputs[k], "default_value", v) for k, v in (("Diffuse Roughness", float(diff_r)), ("Emission Strength", 0.0)) if k in bs.inputs and not bs.inputs[k].is_linked]
    if nt.nodes.get("V5_JacquardBump") is not None: return True
    tc, wx, wy, mx, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeBump"))
    bmp.name, wx.wave_type, wy.wave_type, wx.bands_direction, wy.bands_direction = "V5_JacquardBump", "BANDS", "BANDS", "X", "Y"
    wx.inputs["Scale"].default_value, wy.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value, wy.inputs["Distortion"].default_value = float(wave_sc[0]), float(wave_sc[1]), 3.2, 3.2
    mx.data_type, mx.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "FLOAT", 0.5, float(bump_str), 0.00040
    for s, d in ((tc.outputs["Object"], wx.inputs["Vector"]), (tc.outputs["Object"], wy.inputs["Vector"]), (wx.outputs["Fac"], mx.inputs[2]), (wy.outputs["Fac"], mx.inputs[3]), (mx.outputs[0], bmp.inputs["Height"])): nt.links.new(s, d)
    if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); return True


def _build_spunbond_pocket_sleeves(col: Any, xray: dict[str, Any], C: Any, tf: int) -> bpy.types.Object | None:
    """Cylindrical oatmeal-taupe sheer spunbond fabric sleeves around M1/M2 coils (Fresnel edge shading, zero flat white card grid!)."""
    stack_root, lens_root = xray.get("stack_root"), xray.get("lens_root")
    if stack_root is None or lens_root is None: return None
    f0, f1 = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), 918
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [int(C.EV["coil_clip"]), int(C.EV["tumble_90"]), f1, min(tf, f1 + 1), tf]))
    ap_keys, r_clip = [(fr, XRAY._ap_scale(C, float(fr))) for fr in ap_frs], float(C.XRAY_LENS_RAD) + 0.0016
    mat, nt, out = XRAY._new_mat("Mat_V5_P16_SpunbondSleeve")
    bs, tr_a, ns, vor, lw, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeLayerWeight", "ShaderNodeBump"))
    tv = XRAY._tex_vec(nt, stack_root, (16.0, 16.0, 16.0)); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, vor.feature, vor.inputs["Scale"].default_value, lw.inputs["Blend"].default_value = 72.0, 6.0, "F1", 180.0, 0.42
    nt.links.new(tv, ns.inputs["Vector"]); nt.links.new(tv, vor.inputs["Vector"])
    web = XRAY._mn(nt, "ADD", XRAY._mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.62), XRAY._mn(nt, "MULTIPLY", vor.outputs["Distance"], 0.38), True)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.30, 0.00035
    nt.links.new(web, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(XRAY._mix_c(nt, web, (0.20, 0.175, 0.145, 1.0), (0.34, 0.30, 0.25, 1.0)), bs.inputs["Base Color"])
    XRAY._set_bsdf(bs, Metallic=0.0, Roughness=0.92, **{"Diffuse Roughness": 0.86, "Sheen Weight": 0.45, "Subsurface Weight": 0.06, "Specular IOR Level": 0.04, "Emission Strength": 0.0})
    # Cylindrical edge-weighted opacity: sheer down the center so shiny steel coil spirals show cleanly through fabric!
    edge_op = XRAY._mn(nt, "ADD", 0.14, XRAY._mn(nt, "MULTIPLY", XRAY._mn(nt, "POWER", lw.outputs["Facing"], 1.8, True), 0.54, True), True)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(edge_op, mx.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx.inputs[2])
    XRAY._wire_fade(nt, mx.outputs["Shader"], out, fac=XRAY._mr(nt, XRAY._radial_yz(nt, lens_root, ap_keys), r_clip, r_clip + 0.0020, 1.0, 0.0), cull_bf=True, shadow_bypass=True)
    bm, yf, yb_coil, zl = bmesh.new(), float(C.Y_STACK_FRONT), 0.720, float(C.Z_LINE)
    for cz_off, x_sh in ((-0.046, -0.0065), (-0.023, -0.0065), (0.023, -0.0065), (0.046, -0.0065)):
        rgs = [[bm.verts.new((x_sh + r * math.cos(a), SA.lerp(yf + 0.006, yb_coil, i / 28.0), zl + cz_off + r * math.sin(a))) for k in range(20) for a in (2.0 * math.pi * k / 20.0,) for r in (0.0114 * (0.94 + 0.06 * math.sin(14.0 * math.pi * i / 28.0)),)] for i in range(29)]
        for i in range(28): [setattr(bm.faces.new((rgs[i][k], rgs[i + 1][k], rgs[i + 1][(k + 1) % 20], rgs[i][(k + 1) % 20])), "smooth", True) for k in range(20)]
    slv = XRAY._finish_mesh("Hero_V5_P16_PocketSleeves", bm, [mat], col, stack_root, shadow=False, smooth=True)
    SA.keyframe_visibility(slv, [(f0, f1)], total_frames=tf); return slv


def upgrade_mattresses_and_xray_v5(col: Any, props: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Deepen mattress tufting & piping, fix X-ray washout/moire/sleeves & upgrade porous foam/coils."""
    tf, st = int(C.TOTAL_FRAMES), {"tufted": 0, "ticking": 0, "foam": 0, "cotton": 0, "coils": 0, "puffs_zeroed": 0}
    for ob in (o for o in [props.get("single_mattress"), *(props.get("stack_mattresses") or ()), *(props.get("tower_mattresses") or ())] if o is not None and o.type == "MESH" and not o.get("_v5_tuft")):
        me, half_t = ob.data, float(C.MATTRESS_THICK) * 0.5
        pip_i = np.fromiter({vi for p in me.polygons if p.material_index == 1 for vi in p.vertices}, dtype=np.int32)
        def _deform(co_arr: np.ndarray) -> np.ndarray:
            c = co_arr.copy(); fm = (np.abs(c[:, 1]) > half_t * 0.72) & (np.abs(c[:, 0]) < 0.86)
            su, sv = np.abs(np.sin(math.pi * (c[:, 0] + c[:, 2]) / 0.15)), np.abs(np.sin(math.pi * (c[:, 0] - c[:, 2]) / 0.15))
            c[:, 1] -= np.sign(c[:, 1]) * (0.0034 * np.exp(-((su * su + sv * sv) / 0.085)) * fm.astype(np.float32))
            if len(pip_i): c[pip_i, 1] = np.sign(c[pip_i, 1]) * np.minimum(half_t + 0.001, np.abs(c[pip_i, 1]) + 0.0008)
            return c
        nv = len(me.vertices); buf = np.empty(nv * 3, dtype=np.float32); me.vertices.foreach_get("co", buf); me.vertices.foreach_set("co", _deform(buf.reshape(nv, 3)).ravel())
        if me.shape_keys:
            for kb in me.shape_keys.key_blocks: kb.data.foreach_get("co", buf); kb.data.foreach_set("co", _deform(buf.reshape(nv, 3)).ravel())
        me.update(); ob["_v5_tuft"] = True; st["tufted"] += 1
    for mnm in ("Mat_P16_SingleTicking", "Mat_P16_StackTicking_M1", "Mat_P16_StackTicking_M2", "Mat_P16_StackTicking_M3", "Mat_P16_TowerTicking", "Mat_P16_NavyPiping", "Mat_P16_TowerDuvet", "Mat_P16_TowerPillow", "Mat_P16_SingleCutaway_Quilt", "Mat_P16_SingleCutaway_Piping", "Mat_P16_ExitTearTicking", "Mat_P16_XRay_OuterFacade"):
        b_s = 0.06 if mnm == "Mat_P16_XRay_OuterFacade" else 0.16
        if _add_jacquard_and_oren_nayar(bpy.data.materials.get(mnm), 0.82, b_s, (28.0, 32.0) if mnm == "Mat_P16_XRay_OuterFacade" else (38.0, 44.0)): st["ticking"] += 1
    for mnm in ("Mat_P16_XRay_MemoryFoam", "Mat_P16_SingleCutaway_ComfortFoam", "Mat_V4_P16_TornFoam"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes: continue
        nt = m.node_tree
        if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            if hasattr(bs, "subsurface_method"): bs.subsurface_method = "RANDOM_WALK"
            for k, v in (("Subsurface Weight", 0.22), ("Subsurface Scale", 0.0045), ("Subsurface Radius", (1.0, 0.56, 0.16)), ("Diffuse Roughness", 0.86), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
            if sum(1 for n in nt.nodes if n.type == "TEX_VORONOI") < 2 and nt.nodes.get("V5_FoamVor2") is None:
                tc_v, v1, v2, mx_v, bp_v = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeTexVoronoi", "ShaderNodeMix", "ShaderNodeBump"))
                v2.name, v1.feature, v2.feature, v1.inputs["Scale"].default_value, v2.inputs["Scale"].default_value = "V5_FoamVor2", "F1", "F1", 340.0, 780.0
                mx_v.data_type, mx_v.inputs[0].default_value, bp_v.inputs["Strength"].default_value, bp_v.inputs["Distance"].default_value = "FLOAT", 0.35, 0.65, 0.00060
                for s, d in ((tc_v.outputs["Object"], v1.inputs["Vector"]), (tc_v.outputs["Object"], v2.inputs["Vector"]), (v1.outputs["Distance"], mx_v.inputs[2]), (v2.outputs["Distance"], mx_v.inputs[3]), (mx_v.outputs[0], bp_v.inputs["Height"])): nt.links.new(s, d)
                if bs.inputs["Normal"].is_linked: prev = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(prev, bp_v.inputs["Normal"])
                nt.links.new(bp_v.outputs["Normal"], bs.inputs["Normal"])
        _splice_translucent(m, 0.08, (0.68, 0.34, 0.05, 1.0)); st["foam"] += 1
    # Never splice bright white translucent onto DarkQuiltBacking or CottonTuft (stops milky-white washout & hex glow!)
    for mnm in ("Mat_P16_SingleCutaway_Cotton", "Mat_P16_XRay_TornFibers", "Mat_P16_CottonBatting"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes: continue
        if (bs := next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
            for k, v in (("Diffuse Roughness", 0.88), ("Sheen Weight", 0.72), ("Subsurface Weight", 0.28), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v
        _splice_translucent(m, 0.14, (0.86, 0.80, 0.72, 1.0)); st["cotton"] += 1
    for mnm in ("Mat_P16_Single_EntryPuff", "Mat_P16_Single_ExitPuff_A", "Mat_P16_Single_ExitPuff_B", "Mat_P16_ExitSmokeTrail"):
        if (m := bpy.data.materials.get(mnm)) is not None and m.use_nodes:
            for nd in (n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs and not n.inputs["Emission Strength"].is_linked): nd.inputs["Emission Strength"].default_value = 0.0; st["puffs_zeroed"] += 1
    for mnm, pr, rng, an in (("Mat_P16_SingleCutaway_BonnellSteel", "steel", (0.14, 0.26), 0.56), ("Mat_P16_XRay_PocketCoilSteel", "steel", (0.14, 0.25), 0.58), ("Mat_P16_XRay_HeroClipCoilSteel", "steel", (0.12, 0.22), 0.60), ("Mat_P16_XRay_TitaniumBezel", "steel", (0.16, 0.28), 0.52)):
        if (m := bpy.data.materials.get(mnm)) is not None: V5HS.upgrade_metal_pbr_v5(m, pr, "RADIAL", "Y", bevel_r=0.0004, oil_coat=0.06, r_range=rng, aniso=an); st["coils"] += 1
    slv = _build_spunbond_pocket_sleeves(col, xray, C, tf); st["sleeves"] = slv.name if slv else None
    lens_root, f0, f1 = xray.get("lens_root"), int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1])
    if lens_root is not None:
        ld_b = bpy.data.lights.new("L_V5_P16_XRayBacklight_Data", type="AREA"); ld_b.shape, ld_b.size, ld_b.energy = "SQUARE", 0.11, 0.012
        for k, v in (("use_temperature", True), ("temperature", 3200.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(82.0))): (setattr(ld_b, k, v) if hasattr(ld_b, k) else None)
        lo_b = bpy.data.objects.new("L_V5_P16_XRayBacklight", ld_b); lo_b.parent, lo_b.location, lo_b.rotation_euler = lens_root, Vector((-0.095, 0.0, 0.0)), Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_euler("XYZ")
        lo_b.visible_camera = lo_b.visible_glossy = False; (setattr(lo_b, "visible_volume_scatter", False) if hasattr(lo_b, "visible_volume_scatter") else None); col.objects.link(lo_b); SA.keyframe_visibility(lo_b, [(f0, f1)], total_frames=tf)
        if (fac_ob := xray.get("outer_facade") or bpy.data.objects.get("Hero_P16_XRay_OuterFacade")) is not None:
            ll_f = bpy.data.collections.get("LL_V5_P16_FacadeOnly") or bpy.data.collections.new("LL_V5_P16_FacadeOnly")
            [ll_f.objects.unlink(o) for o in list(ll_f.objects)]; ll_f.objects.link(fac_ob)
            ld_f = bpy.data.lights.new("L_V5_P16_XRayFacadeKey_Data", type="AREA"); ld_f.shape, ld_f.size, ld_f.size_y, ld_f.energy = "RECTANGLE", 0.60, 0.60, 0.0
            for k, v in (("use_temperature", True), ("temperature", 3600.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(110.0))): (setattr(ld_f, k, v) if hasattr(ld_f, k) else None)
            lo_f = bpy.data.objects.new("L_V5_P16_XRayFacadeKey", ld_f); lo_f.parent, lo_f.location = lens_root, Vector((0.54, -0.20, 0.16))
            lo_f.rotation_euler = (Vector((0.02, 0.0, 0.0)) - lo_f.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
            lo_f.visible_camera = lo_f.visible_glossy = False; lo_f.visible_diffuse = True; (setattr(lo_f, "visible_volume_scatter", False) if hasattr(lo_f, "visible_volume_scatter") else None)
            if hasattr(lo_f, "light_linking"): lo_f.light_linking.receiver_collection = ll_f
            col.objects.link(lo_f); [setattr(ld_f, "energy", val) or ld_f.keyframe_insert("energy", frame=fr) for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.35), (f1, 1.35), (min(tf, f1 + 1), 0.0), (tf, 0.0))]
            SA.set_fcurve_interp(ld_f, "CONSTANT", data_paths=("energy",)); SA.keyframe_visibility(lo_f, [(f0, f1)], total_frames=tf)
    return st
