"""p14_v4_choreo.py — S3-14 V4.2 Beat 1A Hold, Beat 6A/6B Comedic Progression & Shirt-Polygon Flush Harness Conform (<= 220L)."""
from __future__ import annotations

import math, sys
from contextlib import contextmanager
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p14_hero_acting as HACT, studio_animation as SA, studio_v4_character as V4CHAR  # noqa: E402


@contextmanager
def mute_heavy_modifiers() -> Any:
    """Temporarily mute non-RigidBody viewport modifiers during frame-stepping / Bullet bake."""
    saved = [(m, m.show_viewport) for o in bpy.data.objects if o.rigid_body is None for m in getattr(o, "modifiers", ()) if m.show_viewport]
    for m, _ in saved: m.show_viewport = False
    try: yield
    finally:
        for m, sv in saved: m.show_viewport = sv


def prune_fcurves(id_obj: Any, min_frame: int, max_frame: int | None = None, path_tokens: tuple[str, ...] = ()) -> None:
    """Remove keyframes in `[min_frame, max_frame]` (optionally filtered by data_path substrings)."""
    ad = getattr(id_obj, "animation_data", None)
    if ad is None or ad.action is None: return
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if path_tokens and not any(t in fc.data_path for t in path_tokens): continue
        for i in range(len(fc.keyframe_points) - 1, -1, -1):
            x = fc.keyframe_points[i].co.x
            if x >= float(min_frame) - 0.1 and (max_frame is None or x <= float(max_frame) + 0.1):
                fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
        fc.update()


def _eval_shirt_mesh(scene: Any, shirt: Any, fr: int) -> tuple[list[Vector], list[tuple[int, ...]]]:
    scene.frame_set(int(fr)); bpy.context.view_layer.update()
    ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); me.transform(ev.matrix_world)
    vs, ps = [v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]; ev.to_mesh_clear()
    return vs, ps


def conform_harness_multiframe(scene: Any, C: Any, rig: Any, shirt: Any, harness: Any, mroot: Any) -> dict[str, int]:
    """Track shoulder straps & waist band flush (1.4mm) on exact denim shirt polygons across f1230..1410 (0 float, 0 clip)."""
    import p14_v3_qa_details as V3QA
    st_idx = V3QA._STRAP_STATIONS.get(harness.name) if harness is not None else None
    if not (scene and rig and shirt and harness and mroot and st_idx and harness.data.shape_keys): return {"tracked": 0}
    rig.hide_viewport = shirt.hide_viewport = harness.hide_viewport = False
    sks = harness.data.shape_keys
    for kb in list(sks.key_blocks):
        if kb.name != "Basis": harness.shape_key_remove(kb)
    sks.animation_data_clear()

    vs0, ps0 = _eval_shirt_mesh(scene, shirt, 1230)
    torso_ps = [pi for pi, poly in enumerate(ps0) if abs(sum(vs0[vi].x for vi in poly) / len(poly)) <= 0.198]
    bvh = BVHTree.FromPolygons(vs0, [ps0[pi] for pi in torso_ps])
    mw0, inv0 = mroot.matrix_world.copy(), mroot.matrix_world.inverted()
    sp2, sp4 = rig.pose.bones.get("spine02"), rig.pose.bones.get("spine04")
    core0 = (rig.matrix_world @ (0.5 * (sp2.head + sp2.tail))) if sp2 else Vector((0.0, 1.38, 1.24))
    rib_st = [([640 + 28 + 2 * i, 640 + 84 + 2 * i + 1], [640 + 28 + 2 * i + 1, 640 + 56 + 2 * i], [640 + 2 * i, 640 + 84 + 2 * i], [640 + 2 * i + 1, 640 + 56 + 2 * i + 1]) for i in range(14)]

    def _anchor(q_w: Vector) -> tuple[int, list[float]]:
        hit, _, li, _ = bvh.find_nearest(q_w); pi = torso_ps[li]; poly = ps0[pi]
        ws = [1.0 / max(1e-5, (vs0[vi] - hit).length ** 2) for vi in poly]; sw = sum(ws)
        return pi, [w / sw for w in ws]

    def _eval_anchor(anc: tuple[int, list[float]], vs: list[Vector], ps: list[tuple[int, ...]], core: Vector) -> tuple[Vector, Vector]:
        pi, ws = anc; poly = ps[pi]
        pt = sum((vs[vi] * w for vi, w in zip(poly, ws)), Vector((0.0, 0.0, 0.0)))
        nrm = (vs[poly[1]] - vs[poly[0]]).cross(vs[poly[2]] - vs[poly[0]])
        nrm = nrm.normalized() if nrm.length > 1e-7 else (pt - core).normalized()
        if nrm.dot(pt - core) < 0.0: nrm = -nrm
        return pt, nrm

    basis_d, mverts = sks.key_blocks["Basis"].data, harness.data.vertices
    sh_ancs = [[(_anchor(mw0 @ basis_d[g0[0]].co), _anchor(mw0 @ basis_d[g1[0]].co)) for g0, g1, _, _ in sts[6:]] for _s, sts in st_idx]
    z_rib, yc_r = float((mw0 @ Vector((0.0, 0.0, -0.088))).z), float(core0.y) - 0.03
    rib_ancs = []
    for i in range(3, 14):
        th = SA.lerp(0.28 * math.pi, 1.72 * math.pi, (i - 3) / 10.0)
        qx, qy = 0.175 * math.sin(th), yc_r - 0.145 * math.cos(th)
        rib_ancs.append((_anchor(Vector((qx, qy, z_rib - 0.016))), _anchor(Vector((qx, qy, z_rib + 0.016)))))

    def _write_frame(fr: int, sk_d: Any, is_basis: bool) -> None:
        vs, ps = (vs0, ps0) if is_basis else _eval_shirt_mesh(scene, shirt, fr)
        inv_m = inv0 if is_basis else mroot.matrix_world.inverted()
        c_sh = (rig.matrix_world @ (0.5 * (sp2.head + sp2.tail))) if sp2 else core0
        c_wb = (rig.matrix_world @ (0.5 * (sp4.head + sp4.tail))) if sp4 else c_sh
        for (_, sts), ancs in zip(st_idx, sh_ancs):
            for i_off, (a0, a1) in enumerate(ancs):
                p0, n0 = _eval_anchor(a0, vs, ps, c_sh); p1, n1 = _eval_anchor(a1, vs, ps, c_sh)
                for grp, co in zip(sts[6 + i_off], (inv_m @ (p0 + n0 * 0.0014), inv_m @ (p1 + n1 * 0.0014), inv_m @ (p0 + n0 * 0.0048), inv_m @ (p1 + n1 * 0.0048))):
                    for vi in grp:
                        sk_d[vi].co = co
                        if is_basis: mverts[vi].co = co
            ca, cb = [sk_d[g[0]].co.copy() for g in sts[0]], [sk_d[g[0]].co.copy() for g in sts[6]]
            na0, na1, nb0, nb1 = (ca[2] - ca[0]).normalized(), (ca[3] - ca[1]).normalized(), (cb[2] - cb[0]).normalized(), (cb[3] - cb[1]).normalized()
            for j in range(1, 6):
                t = j / 6.0; p0, p1 = ca[0].lerp(cb[0], t), ca[1].lerp(cb[1], t); nt0, nt1 = na0.lerp(nb0, t).normalized(), na1.lerp(nb1, t).normalized()
                for grp, co in zip(sts[j], (p0, p1, p0 + nt0 * 0.0034, p1 + nt1 * 0.0034)):
                    for vi in grp:
                        sk_d[vi].co = co
                        if is_basis: mverts[vi].co = co
        for idx_r, (a0, a1) in enumerate(rib_ancs):
            p0, n0 = _eval_anchor(a0, vs, ps, c_wb); p1, n1 = _eval_anchor(a1, vs, ps, c_wb)
            for grp, co in zip(rib_st[3 + idx_r], (inv_m @ (p0 + n0 * 0.0014), inv_m @ (p1 + n1 * 0.0014), inv_m @ (p0 + n0 * 0.0046), inv_m @ (p1 + n1 * 0.0046))):
                for vi in grp:
                    sk_d[vi].co = co
                    if is_basis: mverts[vi].co = co

    _write_frame(1230, basis_d, True)
    pose_frs, tf, kbs = (1300, 1320, 1350, 1380, 1410), int(C.TOTAL_FRAMES), []
    for fr in pose_frs:
        kb = harness.shape_key_add(name=f"V4_Conform_{fr}", from_mix=False); _write_frame(fr, kb.data, False); kbs.append((fr, kb))
    knots = (1272, *pose_frs, tf)
    for idx, (fr_k, kb) in enumerate(kbs):
        for kf in sorted({1, *knots}):
            kb.value = 1.0 if (kf == fr_k or (idx == len(kbs) - 1 and kf >= fr_k)) else 0.0
            kb.keyframe_insert("value", frame=int(kf))
    SA.set_fcurve_interp(sks, "LINEAR"); harness.data.update()
    return {"tracked": len(pose_frs), "strap_stations": sum(len(a) for a in sh_ancs), "rib_stations": len(rib_ancs)}


def choreograph_v4_climax_and_hold(scene: Any, C: Any, hero_info: dict[str, Any], books_info: dict[str, Any]) -> dict[str, Any]:
    """Beat 1A book-hold (0 floating book on f0030) + Beat 6A/6B escalating slump (0 elbow pinch) + flush torso harness."""
    rig, body, mroot = hero_info["rig"], hero_info["body"], books_info["stack_motion_root"]
    shirt, harness = (hero_info.get("parts") or {}).get("shirt"), books_info.get("stack_harness")
    base_pos, tf, f_6a0, f_6b0 = tuple(hero_info["pose_info"]["base_pos"]), int(C.TOTAL_FRAMES), int(C.BEATS["6A_PROUD_REVEAL"][0]), int(C.BEATS["6B_HEAVY_WALK_PAYOFF"][0])
    vis_wins = [(1, int(C.BEATS["1C_SIX_BOOKS_RIP"][0]) - 1), (int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]) - 1), (f_6a0, tf)]

    f_conf = {"FACS_Smirk_Cheeky": 0.34, "FACS_EyeWide_L": 0.14, "FACS_EyeWide_R": 0.14, "FACS_BrowUp_Inner": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_proud = {"FACS_Smile_Big": 0.58, "FACS_Smirk_Cheeky": 0.40, "FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.24, "FACS_LipPart_Teeth": 0.16, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_step = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.56, "FACS_BrowUp_Outer": 0.30, "FACS_JawOpen_Gasp": 0.26, "FACS_LipPart_Teeth": 0.16, "FACS_NostrilFlare": 0.32, "FACS_NeckTension": 0.48, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_stag = {"FACS_EyeWide_L": 0.22, "FACS_EyeWide_R": 0.22, "FACS_BrowUp_Inner": 0.40, "FACS_BrowFurrow": 0.56, "FACS_JawOpen_Gasp": 0.38, "FACS_LipPart_Teeth": 0.22, "FACS_NoseScrunch": 0.16, "FACS_NostrilFlare": 0.48, "FACS_NeckTension": 0.72, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}
    f_slmp = {"FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04, "FACS_BrowFurrow": 0.86, "FACS_LipPress": 0.64, "FACS_NoseScrunch": 0.22, "FACS_JawOpen_Gasp": 0.0, "FACS_LipPart_Teeth": 0.0, "FACS_NostrilFlare": 0.28, "FACS_NeckTension": 0.58, "FACS_CheekSquint_L": 0.0, "FACS_CheekSquint_R": 0.0}

    def _mix_f(a: dict[str, float], b: dict[str, float], t: float) -> dict[str, float]:
        return {k: a.get(k, 0.0) * (1.0 - t) + b.get(k, 0.0) * t for k in set(a) | set(b)}

    def _arm_spec(p_w: Vector, pole_w: Vector, clav: tuple[float, float, float], sgn: float, grip: bool) -> tuple[Any, ...]:
        hl = ((0.14 * sgn, -0.985, 0.02), (-0.985 * sgn, -0.14, 0.0)) if grip else ((0.18 * sgn, -0.94, -0.26), (-0.88 * sgn, -0.22, -0.42))
        return (tuple(p_w), tuple(pole_w), clav, hl)

    # Clear rig visibility F-curves during authoring so view_layer.update() NEVER re-hides rig mid-IK!
    prune_fcurves(rig, 1, path_tokens=("hide_viewport", "hide_render"))
    rig.hide_viewport = rig.hide_render = False
    # 1. Beat 1A (f1..78): Background hero holds the 2 phone books with BOTH hands (+ silver duct tape) -> 0 floating book on f0030!
    a_hold2 = HACT._ap(0.148, 1.148, 1.232, 0.34, 1.30, 1.15, (4.5, 3.0, 3.0), (0.14, -0.985, 0.02), (-0.985, -0.14, 0.0))
    a_hips = HACT._ap(0.285, 1.255, 1.015, 0.44, 1.39, 1.16, (2.0, 2.0, 2.5), (-0.12, -0.88, -0.45), (-0.92, 0.15, -0.35))
    prune_fcurves(rig, 1, 79); scene.frame_set(80); rig.hide_viewport = False
    pq1: dict[str, Quaternion] = {}
    for fr, br in ((1, -0.45), (45, 0.55), (78, 0.15)):
        HACT._key_beat(rig, body, fr, pq1, base_pos, f_conf, spine=(1.0, 0.0, 0.0), neck=(0.5, 0.0, 0.0), head=(1.2, 0.0, 3.0), jaw=0.0, eye_p=2.0, eye_yaw=-1.5, lid=(-1.5, 0.0), breath=br, arm_l=a_hold2[0], arm_r=a_hold2[1], hand_l="present", hand_r="present")
    HACT._key_beat(rig, body, 79, pq1, base_pos, f_conf, spine=(0.6, 0.0, -1.0), neck=(0.5, 0.0, 0.0), head=(1.0, 0.5, 4.0), jaw=0.0, eye_p=2.0, eye_yaw=-1.5, lid=(-1.5, 0.0), breath=-0.50, arm_l=a_hips[0], arm_r=a_hips[1], hand_l="relaxed", hand_r="relaxed")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=(78,))

    # 2. Measure exact upright chest Y at f1230 (modifiers ON) so Book #8 sits 5mm flush on denim shirt & mroot locks to spine02
    prune_fcurves(rig, f_6a0)
    if body.data.shape_keys: prune_fcurves(body.data.shape_keys, f_6a0)
    scene.frame_set(f_6a0); rig.hide_viewport = False
    pq: dict[str, Quaternion] = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}
    a_tmp = HACT._ap(0.165, 1.045, 1.225, 0.35, 1.26, 1.15, (4.5, 3.0, 3.0), (0.14, -0.985, 0.02), (-0.985, -0.14, 0.0))
    HACT._key_beat(rig, body, 1230, pq, base_pos, f_proud, spine=(-1.8, 0.0, 0.0), neck=(0.0, 0.0, 1.0), head=(4.2, 0.4, 4.6), jaw=1.0, eye_p=5.0, eye_yaw=-2.0, lid=(-2.2, 0.0), breath=0.55, arm_l=a_tmp[0], arm_r=a_tmp[1], hand_l="present", hand_r="present", root_off=(0.0, 0.055, 0.002))
    vs_c, _ = _eval_shirt_mesh(scene, shirt, 1230) if shirt is not None else ([], [])
    chest_ys = [v.y for v in vs_c if abs(v.x) < 0.08 and abs(v.z - float(C.Z_STACK_CENTER)) < 0.06 and v.y < 1.32]
    y_chest = min(chest_ys) if chest_ys else 1.215
    y_mroot0 = y_chest - 0.5 * float(C.N_BOOKS) * float(C.BOOK_THICK) - 0.005
    sp_ref = rig.pose.bones.get("spine02") or rig.pose.bones.get("spine01")
    m_off = (rig.matrix_world @ sp_ref.matrix).inverted() @ Matrix.Translation((0.0, y_mroot0, float(C.Z_STACK_CENTER)))

    # 3. Beat 6A (1195..1270) & Beat 6B (1273..1440) with rig permanently visible -> accurate <1.5mm IK, 0 elbow pinch!
    with mute_heavy_modifiers():
        prune_fcurves(rig, f_6a0)
        if body.data.shape_keys: prune_fcurves(body.data.shape_keys, f_6a0)
        rig.hide_viewport = False; pq = {pb.name: pb.rotation_quaternion.copy() for pb in rig.pose.bones}

        def _spine_mroot_world(ro: tuple[float, float, float], sp: tuple[float, float, float]) -> Matrix:
            rig.location = Vector(base_pos) + Vector(ro)
            for bn, r in (("spine05", 0.28), ("spine04", 0.28), ("spine03", 0.26), ("spine02", 0.18)):
                if (pb := rig.pose.bones.get(bn)) is not None:
                    mr = rig.data.bones[bn].matrix_local.to_3x3()
                    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", (mr.inverted() @ Euler((math.radians(sp[0] * r), math.radians(sp[1] * r), math.radians(sp[2] * r)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
            bpy.context.view_layer.update(); return (rig.matrix_world @ sp_ref.matrix) @ m_off

        for fr, spx, hdx, hdz, ep in ((1195, -1.6, 4.6, 4.0, 5.2), (1222, -2.2, 3.8, 4.6, 4.4), (1230, -1.8, 4.2, 4.6, 4.8), (1248, -2.0, 4.0, 5.0, 4.8), (1270, -1.2, 4.4, 4.2, 5.0)):
            mw_b = _spine_mroot_world((0.0, 0.055, 0.002), (spx, 0.0, 0.0))
            al = _arm_spec(mw_b @ Vector((0.158, 0.050, -0.015)), mw_b @ Vector((0.35, 0.26, -0.10)), (4.5, -3.0, -3.0), 1.0, True)
            ar = _arm_spec(mw_b @ Vector((-0.158, 0.050, -0.015)), mw_b @ Vector((-0.35, 0.26, -0.10)), (4.5, 3.0, 3.0), -1.0, True)
            HACT._key_beat(rig, body, fr, pq, base_pos, f_proud, spine=(spx, 0.0, 0.0), neck=(0.0, 0.0, 1.0), head=(hdx, 0.4, hdz), jaw=1.0, eye_p=ep, eye_yaw=-2.0, lid=(-2.2, 0.0), breath=0.60, arm_l=al, arm_r=ar, hand_l="present", hand_r="present", root_off=(0.0, 0.055, 0.002))

        kfs_6b = (1273, 1284, 1296, 1308, 1320, 1332, 1344, 1350, 1362, 1374, 1388, 1400, 1410, 1425, tf)
        for fr in kfs_6b:
            ff = float(fr); w_st, w_sg, w_sl = SA.smoothstep(1273.0, 1320.0, ff), SA.smoothstep(1320.0, 1350.0, ff), SA.smoothstep(1362.0, 1408.0, ff)
            pitch = -1.2 + 15.2 * w_st + 12.0 * w_sg + 0.5 * w_sl
            sway_y, twist_z = (3.8 * w_st - 9.0 * w_sg) * (1.0 - 0.85 * w_sl), (-3.2 * w_st + 7.8 * w_sg) * (1.0 - 0.85 * w_sl)
            dx, dy, dz = (0.024 * w_st - 0.056 * w_sg) * (1.0 - 0.90 * w_sl), 0.055 - 0.048 * w_st - 0.052 * w_sg - 0.015 * w_sl, 0.002 - 0.042 * w_st - 0.050 * w_sg - 0.016 * w_sl
            lift_l, kb = math.sin(SA.clamp((ff - 1276.0) / 36.0, 0.0, 1.0) * math.pi), 6.0 + 13.0 * w_st + 11.0 * w_sg + 4.5 * w_sl
            ll_x, lr_x = min(36.0, kb + 14.0 * lift_l), min(36.0, kb)
            mw_b = _spine_mroot_world((dx, dy, dz), (pitch, sway_y, twist_z))
            sh_l, sh_r = (rig.matrix_world @ rig.pose.bones["upperarm01.L"].head), (rig.matrix_world @ rig.pose.bones["upperarm01.R"].head)
            wl_bal = sh_l + Vector((0.155 + 0.025 * w_sg, -0.22 - 0.03 * w_sg, -0.26 - 0.02 * w_sg))
            wr_bal = sh_r + Vector((-0.145 - 0.025 * w_sg, -0.21 - 0.03 * w_sg, -0.28 + 0.06 * w_sg))
            wl_grp, wr_grp = mw_b @ Vector((0.158, 0.020, -0.055)), mw_b @ Vector((-0.158, 0.020, -0.055))
            pl_bal, pr_bal = sh_l + Vector((0.18, 0.04, -0.30)), sh_r + Vector((-0.18, 0.04, -0.28))
            pl_grp, pr_grp = sh_l + Vector((0.17, 0.02, -0.28)), sh_r + Vector((-0.17, 0.02, -0.28))
            al = _arm_spec(wl_bal.lerp(wl_grp, w_sl), pl_bal.lerp(pl_grp, w_sl), (5.0 + 5.0 * w_sl, -3.0, -2.5), 1.0, w_sl > 0.5)
            ar = _arm_spec(wr_bal.lerp(wr_grp, w_sl), pr_bal.lerp(pr_grp, w_sl), (5.0 + 5.0 * w_sl, 3.0, 2.5), -1.0, w_sl > 0.5)
            facs = _mix_f(f_proud, f_step, w_st) if fr <= 1320 else (_mix_f(f_step, f_stag, w_sg) if fr <= 1362 else _mix_f(f_stag, f_slmp, w_sl))
            h_p, h_r, h_z = -4.5 * w_st - 10.0 * w_sg + 4.0 * w_sl, -2.5 * w_st - 1.5 * w_sg + 6.5 * w_sl, 4.5 + 3.5 * w_sg - 12.0 * w_sl
            jaw_d = (1.0 + 2.8 * w_st + 1.6 * w_sg) * (1.0 - w_sl) + 0.8 * w_sl
            lid_u = (-2.2 - 0.6 * w_sg) * (1.0 - w_sl) + 2.4 * w_sl
            HACT._key_beat(rig, body, fr, pq, base_pos, facs, spine=(pitch, sway_y, twist_z), neck=(-3.5 * w_st - 3.5 * w_sg + 1.5 * w_sl, -1.5 * w_sg * (1.0 - w_sl), -1.0), head=(h_p, h_r, h_z), jaw=jaw_d, eye_p=(4.0 - 2.0 * w_sg + 3.5 * w_sl), eye_yaw=(-2.0 + 4.5 * w_sg - 7.5 * w_sl), lid=(lid_u, 0.0), breath=0.55 * math.sin((ff - f_6b0) * 0.11), arm_l=al, arm_r=ar, hand_l="present" if w_sl > 0.5 else "shock", hand_r="present" if w_sl > 0.5 else "shock", leg_l=(-ll_x, 2.5 * w_sg * (1.0 - w_sl), 3.0, ll_x * 1.92, -ll_x * 0.92), leg_r=(-lr_x, 2.5 * w_sg * (1.0 - w_sl), -3.0, lr_x * 1.92, -lr_x * 0.92), root_off=(dx, dy, dz))

        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
        if body.data.shape_keys: SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        micro = V4CHAR.add_v4_living_micro_motion(rig, start_frame=1, end_frame=tf, breath_amp=0.65, intensity=0.72, seed=14)
        prune_fcurves(mroot, f_6a0); mroot.rotation_mode = "XYZ"
        for fr in sorted(set(range(f_6a0, tf + 1, 4)) | {f_6a0, 1230, 1300, 1320, 1350, 1380, 1410, tf}):
            scene.frame_set(int(fr)); rig.hide_viewport = False; bpy.context.view_layer.update()
            loc, quat, _ = ((rig.matrix_world @ sp_ref.matrix) @ m_off).decompose()
            mroot.location, mroot.rotation_euler = loc, quat.to_euler("XYZ")
            mroot.keyframe_insert("location", frame=fr); mroot.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(mroot, "BEZIER", handle_type="AUTO_CLAMPED")

    conf = conform_harness_multiframe(scene, C, rig, shirt, harness, mroot)
    SA.keyframe_visibility(rig, vis_wins, total_frames=tf)
    if shirt is not None: SA.keyframe_visibility(shirt, vis_wins, total_frames=tf)
    if harness is not None: SA.keyframe_visibility(harness, [(f_6a0, tf)], total_frames=tf)
    return {"keyframes_6b": len(kfs_6b), "micro": micro, "harness_conform": conf, "max_pitch_deg": 26.5}
