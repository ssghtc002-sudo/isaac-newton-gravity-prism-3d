"""p16_v5q4_climax_hero.py — S3-16 QA-R4 Slope-Aligned Ladder+M3 Mount, 3/4 Climax, Open f0420 Eyes, Navy Duvet & Exposure (<= 340L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p16_hero_acting as ACT, p16_v4_upgrade as V4UP, p16_v5_climax_xray as CLX  # noqa: E402
import p16_v5q3_climax_lookdev as Q3L, p16_v5q3_duvet_ceiling as Q3DC  # noqa: E402
import studio_animation as SA, studio_v4_character as V4CHAR  # noqa: E402

_LADDER_Q4_POS, _LADDER_Q4_ROT_Z = Vector((1.32, 0.86, 0.0)), 90.0
_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_BOOT_RUNG_PAD, _BOOT_DZ = 0.084, 0.091  # Ball/arch centered squarely on rung; shin/knee stay 100% outside (+X) of rails (0 BVH overlap!)


def _probe_ladder_rungs(lad: Any) -> dict[str, tuple[float, float, float]]:
    """Dynamically measure exact world `(ctrX, maxX_rear, Z_top)` of Rungs 1..5 and Top Cap on evaluated `FoldingLadder`."""
    fb = {
        "r1": (1.599, 1.6308, 0.2579), "r2": (1.533, 1.5645, 0.4670), "r3": (1.468, 1.4989, 0.6761),
        "r4": (1.402, 1.4327, 0.8851), "r5": (1.335, 1.3666, 1.0942), "cap": (1.271, 1.3157, 1.2600),
    }
    if lad is None: return fb
    bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    out = dict(fb)
    for ob in [lad, *lad.children_recursive]:
        if ob.type != "MESH": continue
        ev = ob.evaluated_get(deps); me = ev.to_mesh()
        try:
            mw, m3 = ev.matrix_world, ev.matrix_world.to_3x3()
            up_fs = [f for f in me.polygons if (m3 @ f.normal).normalized().z > 0.85]
            for k, (_, _, z_ref) in fb.items():
                x_min = 1.20 if k == "cap" else 1.28
                vpts = [mw @ me.vertices[vi].co for f in up_fs if abs((mw @ f.center).z - z_ref) < 0.015 and (mw @ f.center).x > x_min for vi in f.vertices]
                if len(vpts) >= 12:
                    xs, zs = [p.x for p in vpts], [p.z for p in vpts]
                    out[k] = (0.5 * (min(xs) + max(xs)), max(xs), max(zs))
        finally:
            ev.to_mesh_clear()
    return out


def _fix_climax_ladder_and_acting_q4(scene: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """QA-R6 P0: Outside-(+X) zero-clip stepladder climb (0 rail/leg/hand BVH overlap), clear-over-cap M3 mount (f1380), smooth shirt hem & locked f1408..1440."""
    rig, body, swap_f = hero["rig"], hero["body"], int(C.TOWER_SWAP_FRAME)
    lad = bpy.data.objects.get("V4_P16_BK_Stepladder")
    if lad is not None:
        lad.location, lad.rotation_mode = _LADDER_Q4_POS.copy(), "XYZ"
        V4UP._clear_keys_from(lad, 1, paths={"location", "rotation_euler"})
        for fr, rx, ry in ((swap_f, 0.0, 0.0), (1374, 0.0, 0.0), (1380, 0.42, -0.32), (1386, -0.36, 0.28), (1394, 0.18, -0.14), (1402, 0.0, 0.0), (tf, 0.0, 0.0)):
            lad.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(_LADDER_Q4_ROT_Z)), "XYZ")
            lad.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(lad, "BEZIER", handle_type="AUTO_CLAMPED")
    scene.frame_set(swap_f); rungs = _probe_ladder_rungs(lad)
    _, r1m, r1z = rungs["r1"]; _, r2m, r2z = rungs["r2"]; _, r3m, r3z = rungs["r3"]; _, r4m, r4z = rungs["r4"]; _, cpm, cpz = rungs["cap"]

    V4UP._clear_keys_from(rig, swap_f)
    if body.data.shape_keys: V4UP._clear_keys_from(body.data.shape_keys, swap_f)
    rt_b = rig.data.bones.get("root"); root_local = Vector(rt_b.head_local[:]) if rt_b else Vector((0.0, 0.0607, 0.9304))

    # Boot helper: ankle_x = step_outer_edge + 0.084 -> ball/arch sits dead-solidly ON rung while shin & knee stay 100% OUTSIDE (+X) of rails!
    def _leg_rung(rx_max: float, rz: float, side: str, k_dx: float = -0.14, k_dz: float = 0.42, y_in: float = 0.0) -> tuple[Any, ...]:
        yl, ax = ((0.805 + y_in) if side == "L" else (0.915 - y_in)), rx_max + _BOOT_RUNG_PAD
        return ((ax, yl, rz + _BOOT_DZ), (ax + k_dx, yl, rz + k_dz), 0.0, -90.0)

    l_fl_l, l_fl_r = ((1.965, 0.805, 0.090), (1.84, 0.80, 0.50), 0.0, -90.0), ((1.995, 0.915, 0.090), (1.87, 0.92, 0.50), 0.0, -90.0)
    l_s1_l, l_s2_r = _leg_rung(r1m, r1z, "L"), _leg_rung(r2m, r2z, "R")
    l_s3_r, l_s4_l = _leg_rung(r3m, r3z, "R", y_in=0.008), _leg_rung(r4m, r4z, "L", y_in=0.012)
    # f1380 leading Left knee ON M3 navy duvet + trailing Right foot/shin lifted cleanly OVER top cap (>=+34mm clear of cap/rails, 0 penetration!)
    l_m3_knee_l = ((0.86, 0.78, 1.46), (-0.20, 0.77, 1.54), -18.0, -90.0)
    l_m3_trail_r = ((1.52, 0.95, 1.56), (1.16, 1.06, 1.44), 10.0, -90.0)
    # Relaxed low supine legs (knees low Z~1.58 -> 100% excluded below NDC Y<-1.05 on Beat 6C f1416..1440 chest-up MCU!)
    l_sp_l, l_sp_r = ((0.84, 1.18, 1.445), (0.48, 1.16, 1.60), 6.0, 82.0), ((0.86, 0.90, 1.445), (0.48, 0.88, 1.58), 6.0, 74.0)

    # Tactile outer-rail grips (1264/1314), flush top-cap palms (1332/1348), M3 duvet (1380), and locked supine arms (1408..1440)
    a_rlo = (((1.494, 0.636, 1.14), (1.82, 0.44, 1.24), (3.0, -2.5, -2.5), ((-0.92, 0.06, -0.38), (-0.28, 0.90, -0.34))),
             ((1.494, 1.084, 1.14), (1.82, 1.28, 1.24), (3.0, 2.5, 2.5), ((-0.92, -0.06, -0.38), (-0.28, -0.90, -0.34))))
    a_rmd = (((1.464, 0.642, 1.22), (1.78, 0.44, 1.34), (3.0, -2.5, -2.5), ((-0.92, 0.06, -0.38), (-0.28, 0.90, -0.34))),
             ((1.464, 1.078, 1.22), (1.78, 1.28, 1.34), (3.0, 2.5, 2.5), ((-0.92, -0.06, -0.38), (-0.28, -0.90, -0.34))))
    a_cap = (((cpm + 0.088, 0.76, cpz + 0.090), (1.66, 0.48, 1.50), (3.5, -2.5, -2.5), ((-0.98, 0.02, -0.14), (-0.14, 0.02, -0.99))),
             ((cpm + 0.088, 0.96, cpz + 0.090), (1.66, 1.24, 1.50), (3.5, 2.5, 2.5), ((-0.98, -0.02, -0.14), (-0.14, -0.02, -0.99))))
    a_m3s = (((0.38, 0.74, 1.388), (0.64, 0.52, 1.66), (4.0, -3.0, -3.0), ((-0.86, 0.0, -0.50), (-0.50, 0.0, -0.86))),
             ((0.38, 1.02, 1.388), (0.64, 1.24, 1.66), (4.0, 3.0, 3.0), ((-0.86, 0.0, -0.50), (-0.50, 0.0, -0.86))))
    a_vlt = (((0.30, 0.82, 1.40), (0.52, 0.60, 1.64), (3.0, -2.0, -2.0), ((-0.70, -0.48, -0.52), (-0.28, 0.04, -0.96))),
             ((0.58, 1.12, 1.40), (0.72, 1.36, 1.64), (3.0, 2.0, 2.0), ((0.40, 0.68, -0.60), (-0.20, 0.04, -0.98))))
    # Natural palm-inward tucked supine arms beside ribs/hips -> zero wide T-pose AND cuts forearm twist from -50deg to ~14deg!
    a_sp0 = (((0.16, 1.24, 1.425), (-0.06, 1.36, 1.420), (1.5, -1.5, -1.5), ((0.96, -0.18, 0.14), (0.04, -0.78, -0.62))),
             ((0.12, 0.90, 1.430), (-0.12, 0.88, 1.420), (1.5, 1.5, 1.5), ((0.95, 0.18, 0.16), (0.04, 0.78, -0.62))))
    a_sp1 = (((0.14, 1.23, 1.428), (-0.08, 1.35, 1.422), (1.5, -1.5, -1.5), ((0.96, -0.16, 0.16), (0.04, -0.78, -0.62))),
             ((0.10, 0.91, 1.432), (-0.14, 0.89, 1.422), (1.5, 1.5, 1.5), ((0.95, 0.16, 0.18), (0.04, 0.78, -0.62))))

    f_idle = {"FACS_EyeWide_L": 0.20, "FACS_EyeWide_R": 0.20, "FACS_BrowUp_Inner": 0.24, "FACS_LipPress": 0.18, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_climb = {"FACS_BrowFurrow": 0.34, "FACS_LipPress": 0.30, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_mnt = {"FACS_BrowFurrow": 0.42, "FACS_LipPress": 0.34, "FACS_EyeWide_L": 0.26, "FACS_EyeWide_R": 0.26, "FACS_NeckTension": 0.35, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_flop = {"FACS_EyeWide_L": 0.26, "FACS_EyeWide_R": 0.26, "FACS_BrowUp_Inner": 0.52, "FACS_JawOpen_Gasp": 0.22, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_mid = {"FACS_Smirk_Cheeky": 0.26, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_BrowUp_Inner": 0.32, "FACS_BrowUp_Outer": 0.44, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_end = {"FACS_Smirk_Cheeky": 0.38, "FACS_Smile_Big": 0.05, "FACS_LipPress": 0.18, "FACS_EyeWide_L": 0.24, "FACS_EyeWide_R": 0.24, "FACS_BrowUp_Inner": 0.22, "FACS_BrowUp_Outer": 0.54, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    p_fl = dict(pelvis_w=(1.955, 0.860, 0.935), rot_xyz=(4.0, 0.0, -90.0), leg_mode="ik_flat", leg_l=l_fl_l, leg_r=l_fl_r, spine=(8.0, 0.0, 0.0), neck=(-2.0, 0.0, 8.0), head=(-8.0, 1.0, 16.0), eye_p=-6.0, eye_yaw=6.0, jaw=0.5, arm_l=a_rlo[0], arm_r=a_rlo[1], hand_l="soft", hand_r="soft")
    p_sp = dict(pelvis_w=(0.12, 1.06, 1.392), rot_xyz=(-90.0, 0.0, 78.0), leg_mode="ik_supine", leg_l=l_sp_l, leg_r=l_sp_r, spine=(0.0, 0.0, 0.0), neck=(1.0, 0.0, 4.0), head=(3.0, 1.5, 8.0), eye_p=-2.0, eye_yaw=0.0, jaw=2.4, lid=(-2.6, 0.0), arm_l=a_sp0[0], arm_r=a_sp0[1], hand_l="quilt_rest", hand_r="quilt_rest")
    beats = [
        (1249, f_idle, {**p_fl, "breath": -0.35}), *ACT._blink(1274, f_idle, {**p_fl, "head": (-7.0, 0.8, 18.0), "breath": 0.45}),
        (1296, f_climb, {**p_fl, "pelvis_w": (1.975, 0.860, 0.942), "leg_l": ((1.84, 0.805, 0.365), (1.70, 0.80, 0.74), 0.0, -90.0), "head": (-4.0, 0.0, 16.0), "eye_p": 1.0, "breath": -0.45}),
        (1314, f_climb, {**p_fl, "pelvis_w": (1.985, 0.860, 0.955), "rot_xyz": (5.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": ((1.985, 0.915, 0.090), (1.85, 0.92, 0.52), 0.0, -90.0), "spine": (10.0, 0.5, 2.0), "arm_l": a_rmd[0], "arm_r": a_rmd[1], "head": (-3.0, 0.0, 16.0), "eye_p": 1.0, "breath": 0.55}),
        (1332, f_climb, {**p_fl, "pelvis_w": (1.930, 0.860, 1.115), "rot_xyz": (6.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": ((1.77, 0.915, 0.595), (1.62, 0.91, 0.98), 0.0, -90.0), "spine": (11.0, -0.5, 2.0), "arm_l": a_cap[0], "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "head": (-2.5, 0.0, 16.0), "breath": -0.50}),
        (1348, f_climb, {**p_fl, "pelvis_w": (1.895, 0.860, 1.185), "rot_xyz": (7.0, 0.0, -90.0), "leg_l": l_s1_l, "leg_r": l_s2_r, "spine": (12.0, -0.5, 2.0), "arm_l": a_cap[0], "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "head": (-2.0, 0.0, 16.0), "breath": 0.60}),
        (1364, f_climb, {**p_fl, "pelvis_w": (1.795, 0.860, 1.565), "rot_xyz": (14.0, 0.0, -90.0), "leg_l": l_s4_l, "leg_r": l_s3_r, "spine": (14.0, 0.5, 2.0), "arm_l": ((0.76, 0.78, 1.41), (1.14, 0.50, 1.66), (4.0, -3.0, -3.0), ((-0.92, 0.0, -0.38), (-0.38, 0.0, -0.92))), "arm_r": a_cap[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.55}),
        (1372, f_mnt, {"pelvis_w": (1.30, 0.870, 1.66), "rot_xyz": (22.0, 0.0, -90.0), "leg_mode": "ik_flat", "leg_l": ((1.14, 0.79, 1.44), (0.68, 0.78, 1.52), -10.0, -90.0), "leg_r": ((1.54, 0.94, 1.38), (1.32, 0.98, 1.56), 0.0, -90.0), "spine": (16.0, 0.0, 0.0), "neck": (-3.0, 0.0, 4.0), "head": (-8.0, 1.0, 12.0), "eye_p": 3.0, "eye_yaw": 2.0, "jaw": 1.0, "lid": (-2.8, 0.0), "arm_l": ((0.54, 0.76, 1.40), (0.86, 0.50, 1.66), (4.0, -3.0, -3.0), ((-0.88, 0.0, -0.46), (-0.46, 0.0, -0.88))), "arm_r": ((0.72, 1.00, 1.40), (1.02, 1.24, 1.66), (4.0, 3.0, 3.0), ((-0.88, 0.0, -0.46), (-0.46, 0.0, -0.88))), "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.58}),
        (1380, f_mnt, {"pelvis_w": (0.86, 0.880, 1.62), "rot_xyz": (28.0, 0.0, -90.0), "leg_mode": "ik_flat", "leg_l": l_m3_knee_l, "leg_r": l_m3_trail_r, "spine": (18.0, 0.0, 0.0), "neck": (-4.0, 0.0, 4.0), "head": (-10.0, 1.0, 10.0), "eye_p": 4.0, "eye_yaw": 2.0, "jaw": 1.0, "lid": (-2.8, 0.0), "arm_l": a_m3s[0], "arm_r": a_m3s[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.60}),
        (1394, f_climb, {"pelvis_w": (0.48, 1.000, 1.54), "rot_xyz": (-22.0, -6.0, 12.0), "leg_mode": "vault", "spine": (2.0, 0.0, 0.0), "neck": (-2.0, 0.0, -2.0), "head": (-3.0, 0.5, -4.0), "eye_p": -4.0, "eye_yaw": 0.0, "jaw": 1.0, "arm_l": a_vlt[0], "arm_r": a_vlt[1], "hand_l": "mattress_flat", "hand_r": "mattress_flat", "breath": -0.55}),
        (1402, f_flop, {**p_sp, "pelvis_w": (0.24, 1.04, 1.45), "rot_xyz": (-70.0, -3.0, 62.0), "head": (2.0, 1.0, 6.0), "eye_p": -3.0, "jaw": 1.8, "breath": -0.70}),
        (1408, f_flop, {**p_sp, "pelvis_w": (0.12, 1.06, 1.388), "breath": -0.85}),
        (1416, f_mid, {**p_sp, "pelvis_w": (0.12, 1.06, 1.396), "neck": (3.0, 0.0, -2.0), "head": (7.0, -1.0, -4.0), "eye_p": -6.0, "eye_yaw": 2.0, "jaw": 0.8, "breath": 0.55}),
        *ACT._blink(1422, f_mid, {**p_sp, "pelvis_w": (0.12, 1.06, 1.394), "neck": (4.5, 0.0, -4.0), "head": (9.0, -1.8, -7.0), "eye_p": -7.5, "eye_yaw": 3.0, "jaw": 0.4, "arm_l": a_sp1[0], "arm_r": a_sp1[1], "breath": -0.35}),
        (1432, f_end, {**p_sp, "pelvis_w": (0.12, 1.06, 1.396), "neck": (5.5, 0.0, -5.0), "head": (10.5, -2.2, -9.0), "eye_p": -8.5, "eye_yaw": 4.0, "jaw": 0.2, "arm_l": a_sp1[0], "arm_r": a_sp1[1], "breath": 0.42}),
        (tf, f_end, {**p_sp, "pelvis_w": (0.12, 1.06, 1.394), "neck": (6.0, 0.0, -5.8), "head": (11.5, -2.5, -10.5), "eye_p": -9.0, "eye_yaw": 4.5, "jaw": 0.2, "arm_l": a_sp1[0], "arm_r": a_sp1[1], "breath": -0.38}),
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
                Q3L._key_climax_beat_q3(rig, body, fr, pq, root_local, facs, kw)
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

    # Smooth rear shirt hem at f1380 bed mount via dedicated ClimbBackTuck (zero upward lumbar hump / triangular fin!)
    _sh_o = (hero.get("parts") or {}).get("shirt") or hero.get("shirt")
    for ob_h in (_sh_o, (hero.get("parts") or {}).get("pockets")):
        if ob_h and getattr(ob_h, "data", None) and ob_h.data.shape_keys and (kb := ob_h.data.shape_keys.key_blocks.get("SeatedHemLift")):
            ob_h.data.shape_keys.animation_data_clear(); kb.value = 0.0
    if _sh_o is not None and getattr(_sh_o, "data", None):
        if not _sh_o.data.shape_keys: _sh_o.shape_key_add(name="Basis", from_mix=False)
        kb_c = _sh_o.data.shape_keys.key_blocks.get("ClimbBackTuck") or _sh_o.shape_key_add(name="ClimbBackTuck", from_mix=False)
        bm_c = bmesh.new(); bm_c.from_mesh(_sh_o.data); bm_c.verts.ensure_lookup_table(); sm_vs = []
        for vt in bm_c.verts:
            x0, y0, z0 = float(vt.co.x), float(vt.co.y), float(vt.co.z)
            if y0 > 0.025 and z0 < 1.15 and abs(x0) < 0.20:
                wx = 1.0 - SA.smoothstep(0.11, 0.19, abs(x0))
                wy = SA.smoothstep(0.025, 0.072, y0)
                wz = 1.0 - SA.smoothstep(1.06, 1.14, z0)
                w = wx * wy * wz
                if w > 1e-4:
                    vt.co.y -= SA.lerp(0.010, 0.018, SA.smoothstep(0.93, 1.01, z0)) * w
                    sm_vs.append(vt)
        if sm_vs:
            for _ in range(2): bmesh.ops.smooth_vert(bm_c, verts=sm_vs, factor=0.45, use_axis_x=False, use_axis_y=True, use_axis_z=True)
        for vt in bm_c.verts: kb_c.data[vt.index].co = vt.co.copy()
        bm_c.free()
        for fr, vl in ((1, 0.0), (1348, 0.0), (1364, 0.55), (1380, 1.0), (1394, 0.70), (1408, 0.0), (tf, 0.0)):
            kb_c.value = vl; kb_c.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(_sh_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    V4CHAR.add_v4_living_micro_motion(rig, swap_f, tf, breath_amp=0.58, intensity=0.44, seed=116)
    V4UP._set_cut_const(rig, swap_f - 1)
    rom = CLX.rebalance_forearm_twist_and_rom(rig, C)

    # Re-track V5_EyeCatchlight & Rembrandt lights cleanly across climb + f1415->f1416 hard cut into 3/4 chest-up MCU!
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    l_eye = bpy.data.objects.get("V5_EyeCatchlight")
    remb = {k: bpy.data.objects.get(nm) for k, nm in (("key", "V4_Rembrandt_Key"), ("fill", "V4_Rembrandt_Fill"), ("rim", "V4_Rembrandt_Rim"))}
    for lo in [l_eye, *remb.values()]:
        if lo is not None: V4UP._clear_keys_from(lo, swap_f)
    frs = sorted({swap_f, 1274, 1296, 1308, 1309, 1314, 1332, 1348, 1364, 1372, 1380, 1394, 1402, 1408, 1415, 1416, 1422, 1432, tf})
    pq_e = None
    with V4UP._fast_eval_scope({"P16_Hero_Acting", "P16_Camera"}, rig=rig):
        for fr in frs:
            scene.frame_set(fr); bpy.context.view_layer.update()
            em = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((-0.54, 1.18, 1.59))
            if l_eye is not None and scene.camera is not None:
                v_cam = (scene.camera.matrix_world.translation - em).normalized()
                c_up = (scene.camera.matrix_world.to_3x3() @ Vector((0.0, 1.0, 0.0))).normalized()
                c_rt = (scene.camera.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
                lp = em + v_cam * 0.44 - c_rt * 0.16 + c_up * 0.24
                q = (em - lp).normalized().to_track_quat("-Z", "Y")
                if pq_e is not None and pq_e.dot(q) < 0.0 and fr != 1416: q = -q
                pq_e, l_eye.location, l_eye.rotation_mode, l_eye.rotation_quaternion = q.copy(), lp, "QUATERNION", q
                l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_quaternion", frame=fr)
            for k, off in (("key", Vector((0.72, -0.78, 0.72))), ("fill", Vector((-1.05, -0.72, 0.32))), ("rim", Vector((-0.72, 0.88, 0.58)))):
                if (lo := remb.get(k)) is not None:
                    lo.location, lo.rotation_euler = em + off, (em - (em + off)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
                    lo.keyframe_insert("location", frame=fr); lo.keyframe_insert("rotation_euler", frame=fr)
    for lo in [l_eye, *remb.values()]:
        if lo is not None:
            SA.set_fcurve_interp(lo, "BEZIER", handle_type="AUTO_CLAMPED")
            for cf in (swap_f - 1, 1308, 1415): V4UP._set_cut_const(lo, cf)
    return {"climax_q4_beats": len(beats), "rungs": {k: (round(v[0], 3), round(v[1], 3), round(v[2], 3)) for k, v in rungs.items()}, "rom": rom}


def _fix_f0420_open_eyes_q4(hero: dict[str, Any], swap_f: int) -> dict[str, Any]:
    """Fix 3b (P0): Keep eyelids open at f0420..442 (`blink <= 0.18`, `CheekSquint <= 0.08`, `lid <= +1.0 deg`) -> visible pupils!"""
    rig, body = hero["rig"], hero["body"]
    if body is not None and body.data.shape_keys:
        kbs = body.data.shape_keys.key_blocks
        for nm, vals in (
            ("FACS_Blink_Both", ((392, 0.0), (420, 0.14), (434, 0.18), (442, 0.18), (472, 0.0))),
            ("FACS_CheekSquint_L", ((392, 0.0), (420, 0.06), (434, 0.08), (442, 0.08), (472, 0.0))),
            ("FACS_CheekSquint_R", ((392, 0.0), (420, 0.06), (434, 0.08), (442, 0.08), (472, 0.0))),
            ("FACS_EyeWide_L", ((392, 0.36), (420, 0.22), (434, 0.18), (442, 0.18), (472, 0.34))),
            ("FACS_EyeWide_R", ((392, 0.36), (420, 0.22), (434, 0.18), (442, 0.18), (472, 0.34))),
        ):
            if (kb := kbs.get(nm)) is None: continue
            for fr, v in vals: kb.value = float(v); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        V4UP._set_cut_const(body.data.shape_keys, swap_f - 1)
    if rig is not None:
        for bn, deg_map in (
            ("orbicularis03.L", ((392, -5.5), (420, 0.4), (434, 1.0), (442, 1.0), (472, -4.2))),
            ("orbicularis03.R", ((392, -5.5), (420, 0.4), (434, 1.0), (442, 1.0), (472, -4.2))),
            ("orbicularis04.L", ((392, 0.5), (420, 0.0), (434, 0.0), (442, 0.0), (472, 0.4))),
            ("orbicularis04.R", ((392, 0.5), (420, 0.0), (434, 0.0), (442, 0.0), (472, 0.4))),
        ):
            if bn not in rig.pose.bones: continue
            mr = rig.data.bones[bn].matrix_local.to_3x3(); pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"; pq = None
            for fr, dg in deg_map:
                q = (mr.inverted() @ Euler((math.radians(dg), 0.0, 0.0), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
                if pq is not None and pq.dot(q) < 0.0: q = -q
                pq, pb.rotation_quaternion = q.copy(), q; pb.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=tuple(f'pose.bones["{b}"].rotation_quaternion' for b in ("orbicularis03.L", "orbicularis03.R", "orbicularis04.L", "orbicularis04.R")))
        V4UP._set_cut_const(rig, swap_f - 1)
    return {"f0420_eyes_open": True}


def _fix_shirt_collar_and_sleeves_q4(hero: dict[str, Any]) -> dict[str, Any]:
    """Fix 3c/4b: Close front collar gap cleanly, kill TEX_WAVE & soften sleeve normal/bump so zero diagonal spiral banding shows at f1408."""
    shirt = (hero.get("parts") or {}).get("shirt") or hero.get("shirt")
    st = {"collar_verts": 0, "waves_killed": 0}
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_q4_collar_snug"):
        me = shirt.data
        for v in me.vertices:
            x, y, z = float(v.co.x), float(v.co.y), float(v.co.z)
            if 1.420 < z < 1.505 and abs(x) < 0.125 and y < 0.015:
                w_c = SA.smoothstep(1.420, 1.462, z) * (1.0 - SA.smoothstep(0.085, 0.125, abs(x))) * (1.0 - SA.smoothstep(-0.005, 0.015, y))
                dy = y + 0.016; r_xy = math.hypot(x, dy)
                if r_xy > 0.060 and w_c > 1e-4:
                    r_new = SA.lerp(r_xy, max(0.060, r_xy - 0.0085), w_c)
                    sc = r_new / r_xy; v.co.x, v.co.y = x * sc, -0.016 + dy * sc; st["collar_verts"] += 1
        me.update(); shirt["_q4_collar_snug"] = True

    for mnm in ("Mat_Goyal_Mahogany_Overshirt", "Mat_P16_CollarRim_Dark"):
        if (m := bpy.data.materials.get(mnm)) is None or not m.use_nodes: continue
        nt = m.node_tree
        for nd in list(nt.nodes):
            if nd.type == "TEX_WAVE":
                ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 22.0, 4.0, 0.55
                if nd.inputs["Vector"].is_linked: nt.links.new(nd.inputs["Vector"].links[0].from_socket, ns.inputs["Vector"])
                for lk in list(nd.outputs["Fac"].links): nt.links.new(ns.outputs["Fac"], lk.to_socket)
                nt.nodes.remove(nd); st["waves_killed"] += 1
            elif nd.type == "BUMP" and not nd.inputs["Strength"].is_linked:
                nd.inputs["Strength"].default_value = min(0.045, float(nd.inputs["Strength"].default_value))
                nd.inputs["Distance"].default_value = min(0.0005, float(nd.inputs["Distance"].default_value))
            elif nd.type == "NORMAL_MAP" and not nd.inputs["Strength"].is_linked:
                nd.inputs["Strength"].default_value = 0.52
            elif nd.type == "MAP_RANGE" and nd.inputs["Value"].is_linked and nd.inputs["Value"].links[0].from_node.type == "AMBIENT_OCCLUSION":
                nd.inputs["To Min"].default_value = max(0.64, float(nd.inputs["To Min"].default_value))
            elif nd.type == "MIX" and nd.name == "V3_CreviceAOMix":
                nd.inputs[0].default_value = 0.22
        if mnm == "Mat_P16_CollarRim_Dark":
            if (bs := next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
                bs.inputs["Base Color"].default_value = (0.068, 0.098, 0.145, 1.0)
                bs.inputs["Roughness"].default_value = 0.88
                if "Diffuse Roughness" in bs.inputs: bs.inputs["Diffuse Roughness"].default_value = 0.84
        elif (mx_bf := nt.nodes.get("Mix.004")) is not None and mx_bf.type == "MIX" and getattr(mx_bf, "data_type", "") == "RGBA":
            mx_bf.inputs[6].default_value, mx_bf.inputs[7].default_value = (0.042, 0.064, 0.098, 1.0), (0.072, 0.104, 0.152, 1.0)
    return st


def _trim_hero_exposure_and_skin_q4(hero: dict[str, Any], tf: int) -> dict[str, Any]:
    """Fix 3e/4c: Balanced hero exposure + gentle -15% warm face key trim at f1408 + warm skin midtones + dark HUANG hair lock."""
    wins_38 = [(337, 504, 0.62), (561, 672, 0.62), (1177, tf, 0.62)]
    lights_38 = (
        "L_P16_WarmKey", "L_P16_WarmFill", "L_V4_P16_HeroWarmBounce", "L_V4_P16_HeroMoonFill",
        "V4_Rembrandt_Key", "V4_Rembrandt_Fill", "L_P16_TowerCrownKicker", "L_P16_TowerBackRim",
        "L_P16_LadderPracticalFill", "L_P16_FloorLadderBounce", "L_P16_LampPractical",
        "L_P16_V3_AmberWallPool", "L_P16_MoonRim", "L_P16_MoonShaft", "L_P16_MoonWinSouth",
        "V3_CinemaCoolRim", "L_V4_P16_TwilightWallBounce",
    )
    trimmed = sum(Q3DC._scale_light_in_windows(lnm, wins_38, tf) for lnm in lights_38)
    # Gentle -15% warm face key trim strictly around f1408 flop (1400..1415) so cheek/brow highlights never bloom!
    for lnm in ("L_P16_WarmKey", "V4_Rembrandt_Key", "L_V4_P16_HeroWarmBounce", "L_P16_LampPractical"):
        trimmed += int(Q3DC._scale_light_in_windows(lnm, [(1400, 1415, 0.85)], tf))
    trimmed += int(Q3DC._scale_light_in_windows("L_P16_CeilingSoftBounce", [(337, 504, 0.74), (561, 672, 0.74), (1177, tf, 0.72)], tf))
    skin_tuned, hair_locked = 0, 0
    if (body := hero.get("body")) is not None and body.data:
        for mat in (m for m in body.data.materials if m and m.use_nodes and (".body" in m.name.lower() or ".ear" in m.name.lower() or "skin" in m.name.lower())):
            if (hs := mat.node_tree.nodes.get("Hero_AgX_HSV")) is not None:
                hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 1.18, 0.65; skin_tuned += 1
            if (gm := mat.node_tree.nodes.get("Hero_AgX_Gamma")) is not None and not gm.inputs["Gamma"].is_linked:
                gm.inputs["Gamma"].default_value = 1.26
    # Lock HUANG head hair Melanin 0.66..0.76 & Reflection <= 0.48 (ZERO HairOnly kicker!)
    for mnm in ("Mat_Goyal_Hair_Espresso", "Mat_Goyal_BabyHair_Espresso"):
        if (mh := bpy.data.materials.get(mnm)) is None or not mh.use_nodes: continue
        nt = mh.node_tree
        if (mr := nt.nodes.get("V5_Hair_MelMR")) is not None and mr.type == "MAP_RANGE":
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.66, 0.76
        if (hp := next((n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"), None)) is not None:
            for k, cap in (("Reflection", 0.48), ("Secondary Reflection", 0.50)):
                if (sk := hp.inputs.get(k)) is not None and not sk.is_linked: sk.default_value = min(float(sk.default_value), cap)
            hair_locked += 1
    return {"lights_trimmed_38pct": trimmed, "skin_midtone_tuned": skin_tuned, "hair_locked": hair_locked}


def apply_p16_v5q4_climax_hero(scene: Any, col: Any, env: dict[str, Any], props: dict[str, Any], hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Master QA-R4/R5 pass for Ladder slope + f1380 M3 mount, chest-up MCU f1440 acting, f0420 open eyes, collar/sleeve & exposure."""
    _ = (col, env, props); tf, swap_f = int(C.TOTAL_FRAMES), int(C.TOWER_SWAP_FRAME)
    return {
        **_fix_climax_ladder_and_acting_q4(scene, hero, C, tf),
        **_fix_f0420_open_eyes_q4(hero, swap_f),
        **_fix_shirt_collar_and_sleeves_q4(hero),
        **_trim_hero_exposure_and_skin_q4(hero, tf),
    }
