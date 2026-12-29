"""p21_v6_upgrade.py — S3-21 Nokia 3310 V6 Cinema Overhaul (Head-Shielded Nokias, Full-Shell X-Ray, 0 Blue, f/7.1 Bullet-Cam & Shock Headshot; <= 340L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p21_hero_acting as ACT, p21_v5_q2_fixes as P21Q2, studio_animation as SA, studio_v6_cinema as V6CIN  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_PERM_HIDE = ("short04", "eyebrow002", "eyelashes01", "undershirt")
_XRAY_EXTRA_KEYS = ("steelbezel", "opticrim", "opticalglass", "xray_backplate", "xray_frontshell", "xray_rearshell")


def _clear_kfs(id_block: Any, f_min: int, f_max: int, paths: tuple[str, ...] | None = None, substrs: tuple[str, ...] | None = None, array_idx: int | None = None) -> int:
    """Slot-safe Blender 5.3 keyframe removal inside `[f_min, f_max]` (never wipes unrelated frames)."""
    ad = getattr(id_block, "animation_data", None)
    if not (ad and ad.action): return 0
    removed = 0
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if (paths is not None and dp not in paths) or (array_idx is not None and int(fc.array_index) != array_idx): continue
        if substrs is not None and not any(s in dp for s in substrs): continue
        for kp in reversed(list(fc.keyframe_points)):
            if float(f_min) - 0.1 <= float(kp.co.x) <= float(f_max) + 0.1: fc.keyframe_points.remove(kp); removed += 1
        fc.update()
    return removed


def _rekey_vis(obj: Any, wins: list[tuple[int, int]], tf: int) -> None:
    if obj is None: return
    _clear_kfs(obj, 0, max(tf, 1500), paths=("hide_render", "hide_viewport"))
    SA.keyframe_visibility(obj, wins, total_frames=tf)


def _rebalance_wrist_range(rig: Any, f_min: int, f_max: int, cuts: list[int]) -> int:
    """70/30 lowerarm02/wrist twist split strictly inside `[f_min, f_max]` (preserves Beat 6 grip!)."""
    ad = getattr(rig, "animation_data", None)
    if rig is None or not (ad and ad.action): return 0
    qmap: dict[str, dict[int, Any]] = {}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        dp = getattr(fc, "data_path", "")
        if dp.startswith('pose.bones["') and dp.endswith('"].rotation_quaternion'): qmap.setdefault(dp.split('"', 2)[1], {})[int(fc.array_index)] = fc
    fixed = 0
    for s in ("L", "R"):
        bl, bw = f"lowerarm02.{s}", f"wrist.{s}"
        if bl not in qmap or bw not in qmap or len(qmap[bl]) < 4 or len(qmap[bw]) < 4: continue
        frs = sorted({int(round(kp.co.x)) for bn in (bl, bw) for fc in qmap[bn].values() for kp in fc.keyframe_points if f_min <= round(kp.co.x) <= f_max})
        pbl, pbw = rig.pose.bones.get(bl), rig.pose.bones.get(bw)
        if pbl is None or pbw is None or not frs: continue
        evals: list[tuple[int, Quaternion, Quaternion]] = []
        for fr in frs:
            el = Quaternion([float(qmap[bl][i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ")
            ew = Quaternion([float(qmap[bw][i].evaluate(float(fr))) for i in range(4)]).normalized().to_euler("YXZ")
            tw = math.degrees(el.y) + math.degrees(ew.y)
            tw_w = math.copysign(min(18.0, abs(tw) * 0.30), tw) if abs(tw) > 1e-4 else 0.0
            tw_l, fe_n = max(-84.0, min(84.0, tw - tw_w)), max(-36.0, min(36.0, math.degrees(ew.x)))
            evals.append((fr, Euler((el.x, math.radians(tw_l), el.z), "YXZ").to_quaternion().normalized(), Euler((math.radians(fe_n), math.radians(tw_w), ew.z), "YXZ").to_quaternion().normalized()))
        _clear_kfs(rig, f_min, f_max, substrs=(f'pose.bones["{bl}"]', f'pose.bones["{bw}"]'))
        pl = pw = None
        for fr, qln, qwn in evals:
            if pl is not None and pl.dot(qln) < 0.0: qln = -qln
            if pw is not None and pw.dot(qwn) < 0.0: qwn = -qwn
            pl, pw = qln.copy(), qwn.copy(); pbl.rotation_mode = pbw.rotation_mode = "QUATERNION"
            pbl.rotation_quaternion, pbw.rotation_quaternion = qln, qwn
            pbl.keyframe_insert("rotation_quaternion", frame=fr); pbw.keyframe_insert("rotation_quaternion", frame=fr); fixed += 1
        dps = (f'pose.bones["{bl}"].rotation_quaternion', f'pose.bones["{bw}"].rotation_quaternion')
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=dps)
    return fixed


def _reposition_hero_behind_nokias_v6(scene: Any, col: Any, C: Any, hero: dict[str, Any]) -> dict[str, Any]:
    """Place Goyal directly behind Single Nokia (Act 1) & 4-Nokia Stack (Act 2) at head height (0 bench/vise/Nokia clip!)."""
    rig, body, tf, zb = hero["rig"], hero["body"], int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    arig, cuts = ACT._AnalyticalRig(rig), [int(x) for x in C.HARD_CUT_PRE_FRAMES]
    _clear_kfs(rig, 1, 1146)
    if body.data.shape_keys: _clear_kfs(body.data.shape_keys, 1, 1146)

    f_foc = {"FACS_BrowFurrow": 0.22, "FACS_LipPress": 0.14, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_ant = {"FACS_BrowFurrow": 0.56, "FACS_LipPress": 0.34, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
    f_fln = {"FACS_BrowFurrow": 0.78, "FACS_LipPress": 0.48, "FACS_EyeWide_L": 0.00, "FACS_EyeWide_R": 0.00}
    f_dge = {"FACS_BrowUp_Outer": 0.52, "FACS_BrowUp_Inner": 0.44, "FACS_LipPart_Teeth": 0.28, "FACS_EyeWide_L": 0.12, "FACS_EyeWide_R": 0.12}
    f_stk = {"FACS_BrowFurrow": 0.28, "FACS_LipPress": 0.18, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    f_cnf = {"FACS_BrowFurrow": 0.18, "FACS_Smirk_Cheeky": 0.24, "FACS_EyeWide_L": 0.04, "FACS_EyeWide_R": 0.04}
    _blk = lambda f0, fp, f1, fc, kw: [(f0, fc, kw), (fp, {**fc, "FACS_Blink_Both": 0.95}, {**kw, "lid": 14.5}), (f1, fc, kw)]

    # Eyes directly behind Single Nokia (0,0.250,1.150) & 4-Nokia Stack (0,0.255,1.150); chest strictly Y>=0.324 > BENCH_Y1=0.320!
    p_s1 = dict(eye=(0.0, 0.250, 1.150), yaw=2.0, sp=22.0, nk=12.0, hd=(1.0, 0.0, 1.5), ep=1.0, ey=1.5, lid=3.6, jaw=0.0, dx=0.0)
    p_1b = dict(eye=(0.0, 0.250, 1.150), yaw=4.0, sp=22.0, nk=12.0, hd=(1.5, -0.5, 3.0), ep=1.2, ey=2.5, lid=3.8, jaw=0.0, dx=0.0)
    p_br = dict(eye=(0.0, 0.264, 1.148), yaw=5.0, sp=20.0, nk=11.0, hd=(-1.0, -1.5, 4.5), ep=0.5, ey=1.0, lid=6.8, jaw=0.0, dx=0.0)
    p_dg = dict(eye=(-0.19, 0.340, 1.055), yaw=-10.0, sp=26.0, nk=10.0, hd=(-4.0, -12.0, 10.0), ep=-2.0, ey=-8.0, lid=7.5, jaw=5.5, dx=-0.16)
    p_st = dict(eye=(0.0, 0.258, 1.150), yaw=4.0, sp=18.0, nk=10.0, hd=(1.2, -0.4, 2.5), ep=1.0, ey=2.0, lid=3.6, jaw=0.0, dx=0.0)
    p_s2 = dict(eye=(0.0, 0.258, 1.150), yaw=2.0, sp=18.0, nk=10.0, hd=(0.8, 0.0, 1.5), ep=0.8, ey=1.0, lid=4.2, jaw=0.0, dx=0.0)
    timeline: list[tuple[int, dict[str, float], dict[str, Any]]] = [
        (1, f_foc, p_s1), (22, f_foc, p_s1), (78, f_foc, {**p_s1, "hd": (1.4, 0.0, 2.0)}),
        (79, f_foc, p_1b), (112, f_foc, {**p_1b, "hd": (1.8, -0.3, 3.4)}),
        *_blk(125, 128, 133, f_ant, p_1b), (160, f_ant, {**p_1b, "hd": (0.4, -1.0, 3.8), "lid": 5.0}),
        (180, f_fln, p_br), (192, f_fln, p_br), (193, f_fln, p_br), (214, f_fln, p_br),
        (224, f_dge, {**p_dg, "eye": (-0.12, 0.305, 1.090), "dx": -0.10}), (245, f_dge, p_dg), (348, f_dge, p_dg),
        (489, f_dge, p_dg), (510, f_ant, p_dg), (526, f_foc, {**p_s1, "eye": (-0.05, 0.275, 1.132), "dx": -0.04}), (542, f_foc, p_s1),
        (543, f_stk, p_st), (580, f_stk, {**p_st, "hd": (1.6, -0.2, 2.8)}),
        *_blk(596, 599, 604, f_stk, p_st), (620, f_cnf, {**p_st, "hd": (0.6, -0.8, 2.2)}), (642, f_cnf, p_st),
        (643, f_cnf, p_s2), (664, f_ant, p_s2), (708, f_fln, {**p_s2, "lid": 5.8}), (1146, f_ant, p_s2),
    ]
    pq, eye_tracks, (leg_l, leg_r) = {}, [], ACT._leg_stance(-0.42)
    for fr, facs, kw in sorted(timeline, key=lambda x: x[0]):
        qm: dict[str, Quaternion] = {}
        for side, leg in (("L", leg_l), ("R", leg_r)):
            qm[f"upperleg01.{side}"], qm[f"lowerleg01.{side}"], qm[f"foot.{side}"] = arig.char_q(f"upperleg01.{side}", leg[0], leg[1], leg[2]), arig.char_q(f"lowerleg01.{side}", leg[3], 0.0, 0.0), arig.char_q(f"foot.{side}", leg[4], 0.0, 0.0)
        sp, nk, (hx, hy, hz) = float(kw["sp"]), float(kw["nk"]), kw["hd"]
        for bn, rx, ry, rz in (("spine01", 0.0, 0.0, 0.0), ("spine05", sp * 0.24, 0.0, 0.0), ("spine04", sp * 0.28, 0.0, 0.0), ("spine03", sp * 0.26, 0.0, 0.0), ("spine02", sp * 0.22, 0.0, 0.0), ("neck01", nk * 0.55, 0.0, 0.0), ("neck02", nk * 0.45, 0.0, 0.0), ("head", -(sp + nk) + hx, hy, hz), ("jaw", float(kw["jaw"]), 0.0, 0.0), ("eye.L", float(kw["ep"]), 0.0, float(kw["ey"]) - 0.7), ("eye.R", float(kw["ep"]), 0.0, float(kw["ey"]) + 0.7), ("orbicularis03.L", float(kw["lid"]), 0.0, 0.0), ("orbicularis03.R", float(kw["lid"]), 0.0, 0.0), ("orbicularis04.L", 0.0, 0.0, 0.0), ("orbicularis04.R", 0.0, 0.0, 0.0)):
            if bn in arig.rest_m: qm[bn] = arig.char_q(bn, rx, ry, rz)
        cc: dict[str, Matrix] = {}
        eye_loc = 0.5 * (arig.fk_mat("eye.L", qm, cc).translation + arig.fk_mat("eye.R", qm, cc).translation)
        yaw_r = math.radians(float(kw["yaw"]))
        r_loc = Vector(kw["eye"]) - (Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix() @ eye_loc)
        rig.location, rig.rotation_mode, rig.rotation_euler = r_loc, "XYZ", Euler((0.0, 0.0, yaw_r), "XYZ")
        rig.keyframe_insert("location", frame=fr); rig.keyframe_insert("rotation_euler", frame=fr)
        rig_mw, dx = Matrix.Translation(r_loc) @ Euler((0.0, 0.0, yaw_r), "XYZ").to_matrix().to_4x4(), float(kw["dx"])
        P21Q2._key_fingers_euler(rig, "L", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        P21Q2._key_fingers_euler(rig, "R", fr, P21Q2._Q2_BENCH_F, P21Q2._Q2_BENCH_T, qm)
        pz, cl_x, cl_y = (zb + 0.09, 0.5, 8.5) if fr >= 543 else (zb + 0.14, 1.5, 6.5)
        arig.solve_arm_ik("L", rig_mw, Vector((0.34 + dx, 0.21, zb + 0.028)), Vector((0.40 + dx, 0.42, pz)), (cl_x, cl_y, -1.5), ((-0.14, -0.988, -0.04), (0.0, -0.04, -0.999)), qm)
        arig.solve_arm_ik("R", rig_mw, Vector((-0.24 + dx, 0.16, zb + 0.028)), Vector((-0.34 + dx, 0.38, pz)), (cl_x, -cl_y, 1.5), ((0.14, -0.988, -0.04), (0.0, -0.04, -0.999)), qm)
        for bn, q in qm.items():
            if not bn.startswith("finger"): ACT._set_q_local(rig, bn, q, fr, pq)
        if (sk := getattr(body.data, "shape_keys", None)) is not None:
            for kb in sk.key_blocks:
                if kb.name != "Basis":
                    v = float(facs.get(kb.name, 0.0))
                    kb.value = 0.0 if "CheekSquint" in kb.name else (min(0.14, v) if "EyeWide" in kb.name else v); kb.keyframe_insert("value", frame=fr)
        eye_tracks.append((fr, Vector(kw["eye"])))

    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts)
    if body.data.shape_keys:
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=cuts)
    rom_n = _rebalance_wrist_range(rig, 1, 1146, cuts)

    v6_hero_wins, parts = [(1, 348), (489, 708), (1147, tf)], dict(hero.get("parts") or {})
    _ss = lambda a, b, x: (t := max(0.0, min(1.0, (x - a) / max(1e-6, b - a)))) * t * (3.0 - 2.0 * t)
    if body is not None and body.modifiers.get("V6_Crouch_Trap_Shrink") is None:
        cvg = body.vertex_groups.get("V6_Crouch_Trap_Shrink") or body.vertex_groups.new(name="V6_Crouch_Trap_Shrink")
        [cvg.add([v.index], w, "REPLACE") for v in body.data.vertices if 1.385 < (z := float(v.co.z)) < 1.535 and (w := max(_ss(0.062, 0.090, abs(float(v.co.x))), _ss(-0.015, 0.018, float(v.co.y)) * _ss(0.046, 0.072, abs(float(v.co.x)))) * (1.0 - _ss(0.180, 0.215, abs(float(v.co.x)))) * _ss(1.385, 1.425, z) * (1.0 - _ss(1.512, 1.535, z))) > 0.02]
        cm = body.modifiers.new(name="V6_Crouch_Trap_Shrink", type="DISPLACE"); cm.vertex_group, cm.mid_level = cvg.name, 0.0
        if (ai := next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)) is not None: body.modifiers.move(len(body.modifiers) - 1, ai)
        [setattr(cm, "strength", st) or cm.keyframe_insert("strength", frame=fr_s) for fr_s, st in ((1, -0.018), (1146, -0.018), (1147, 0.0), (tf, 0.0))]; SA.set_fcurve_interp(body, "CONSTANT", frames=[1146], data_paths=('modifiers["V6_Crouch_Trap_Shrink"].strength',))
    if (shirt := parts.get("shirt")) is not None and shirt.type == "MESH" and (shirt.data.shape_keys is None or "V6_Crouch_CollarLift" not in shirt.data.shape_keys.key_blocks):
        if shirt.data.shape_keys is None: shirt.shape_key_add(name="Basis", from_mix=False)
        csk = shirt.shape_key_add(name="V6_Crouch_CollarLift", from_mix=False)
        for i, v in enumerate(shirt.data.vertices):
            if (z := float(v.co.z)) > 1.430 and (y := float(v.co.y)) > -0.045 and (w := _ss(1.430, 1.475, z) * _ss(-0.045, 0.010, y) * _ss(0.045, 0.085, abs(float(v.co.x))) * (1.0 - _ss(0.175, 0.210, abs(float(v.co.x))))) > 0.01: csk.data[i].co.z += 0.008 * w; csk.data[i].co.y += 0.004 * w
        [setattr(csk, "value", vl) or csk.keyframe_insert("value", frame=fr_s) for fr_s, vl in ((1, 1.0), (1146, 1.0), (1147, 0.0), (tf, 0.0))]; SA.set_fcurve_interp(shirt.data.shape_keys, "CONSTANT", frames=[1146])
    vis_set = {o for o in ([rig, body, hero.get("eyes")] + list(rig.children_recursive) + [v for v in parts.values() if isinstance(v, bpy.types.Object)] + list(parts.get("tear_meniscus") or ())) if o is not None}
    vis_set.update(o for o in bpy.data.objects if o.parent == rig or (o.parent in vis_set and o.type in ("MESH", "CURVES")))
    for o in vis_set:
        if any(t in o.name.lower() for t in _PERM_HIDE): o.animation_data_clear(); o.hide_render = o.hide_viewport = True
        else: _rekey_vis(o, v6_hero_wins, tf)
    [_rekey_vis(lo, v6_hero_wins, tf) for lnm in ("L_P21_R3_HeroBackSep", "L_P21_HeroHairSheen") if (lo := bpy.data.objects.get(lnm)) is not None]
    l_eye = bpy.data.objects.get("V5_EyeCatchlight") or hero.get("eye_catchlight")
    if l_eye is not None:
        _clear_kfs(l_eye, 1, 708, paths=("location", "rotation_euler"))
        for fr, em in eye_tracks:
            if fr > 708: continue
            v_cam = (Vector(C.camera_pose_tuple(float(fr))[0]) - em).normalized()
            cr = (-v_cam).cross(Vector((0.0, 0.0, 1.0))); cr = cr.normalized() if cr.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            n10 = (v_cam + 0.24 * cr.cross(-v_cam).normalized() - 0.18 * cr).normalized(); ldir = (2.0 * n10.dot(v_cam) * n10 - v_cam).normalized()
            l_eye.location, l_eye.rotation_euler = em + ldir * 0.54, (-ldir).to_track_quat("-Z", "Y").to_euler("XYZ")
            l_eye.keyframe_insert("location", frame=fr); l_eye.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(l_eye, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(l_eye, "CONSTANT", frames=cuts)
    if (old_k := bpy.data.objects.get("L_P21_V6_CrouchFaceKey")) is not None: bpy.data.objects.remove(old_k, do_unlink=True)
    ld = bpy.data.lights.new("L_P21_V6_CrouchFaceKey", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.58, 0.42, 24.0
    for k, v in (("use_temperature", True), ("temperature", 3400.0), ("spread", math.radians(74.0)), ("specular_factor", 0.15)):
        if hasattr(ld, k): setattr(ld, k, v)
    lo = bpy.data.objects.new("L_P21_V6_CrouchFaceKey", ld); lo.location = Vector((0.64, -0.58, 1.56)); lo.visible_camera = lo.visible_glossy = False
    lo.rotation_euler = (Vector((0.0, 0.25, 1.15)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    if hasattr(lo, "visible_volume_scatter"): lo.visible_volume_scatter = False
    col.objects.link(lo); _rekey_vis(lo, [(1, 348), (489, 708)], tf)
    return {"hero_keys": len(timeline), "rom_fixed": rom_n, "vis_objs": len(vis_set), "face_key": lo.name}


def _splice_full_shell_xray(mat: bpy.types.Material, f0: int, f1: int, tf: int) -> bool:
    """Turn outer Nokia shell cleanly translucent architectural X-ray during `[f0, f1]` (zero circular hole, zero blue!)."""
    if not (mat and mat.use_nodes and mat.node_tree) or mat.node_tree.nodes.get("V6_FullShellXRay_Weight") is not None: return False
    nt = mat.node_tree
    out_n = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_n is None or not out_n.inputs["Surface"].is_linked: return False
    top = out_n.inputs["Surface"].links[0].from_node
    orig_sock = top.inputs[1].links[0].from_socket if (top.type == "MIX_SHADER" and top.inputs[1].is_linked and "_P21XRayCut" in mat.name) else out_n.inputs["Surface"].links[0].from_socket
    n = nt.nodes.new; v6_xw = n("ShaderNodeValue"); v6_xw.name = "V6_FullShellXRay_Weight"
    for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.0), (f1, 1.0), (f1 + 1, 0.0), (tf, 0.0)):
        v6_xw.outputs[0].default_value = float(val); v6_xw.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT", data_paths=('nodes["V6_FullShellXRay_Weight"].outputs[0].default_value',))
    tr_s, lp, lw, mp, bs, mx_v, mx_s, mx_fin = (n(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeMapRange", "ShaderNodeBsdfPrincipled", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeMixShader"))
    lw.inputs["Blend"].default_value, mp.clamp, mp.inputs["To Min"].default_value, mp.inputs["To Max"].default_value = 0.28, True, 0.05, 0.26
    bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (0.84, 0.85, 0.88, 1.0), 0.35
    if "Specular IOR Level" in bs.inputs: bs.inputs["Specular IOR Level"].default_value = 0.35
    for a, b in ((lw.outputs["Facing"], mp.inputs["Value"]), (mp.outputs["Result"], mx_v.inputs["Fac"]), (tr_s.outputs["BSDF"], mx_v.inputs[1]), (bs.outputs["BSDF"], mx_v.inputs[2]), (lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]), (mx_v.outputs["Shader"], mx_s.inputs[1]), (tr_s.outputs["BSDF"], mx_s.inputs[2]), (v6_xw.outputs[0], mx_fin.inputs["Fac"]), (orig_sock, mx_fin.inputs[1]), (mx_s.outputs["Shader"], mx_fin.inputs[2]), (mx_fin.outputs["Shader"], out_n.inputs["Surface"])):
        nt.links.new(a, b)
    return True


def _upgrade_full_frame_nokia_xray_v6(scene: Any, col: Any, C: Any, nokia: dict[str, Any], gun: dict[str, Any]) -> dict[str, Any]:
    """Kill circular X-ray lens -> Full-frame translucent architectural Nokia teardown + prominent 1.6x copper Hero Bullet."""
    tf, f_st0 = int(C.TOTAL_FRAMES), int(C.BEATS["3B_FOUR_NOKIA_STACK"][0])
    f_x0, f_x1 = int(C.BEATS["4B_XRAY_SHELLS_BATT"][0]), int(C.BEATS["4C_XRAY_STEEL_FRAMES"][1])
    killed = V6CIN.kill_circular_xray_lens(scene, extra_keys=_XRAY_EXTRA_KEYS)
    V6CIN.make_full_shell_xray_material("Mat_P21_V6_FullShellXRay", tint_rgb=(0.84, 0.85, 0.88), edge_alpha=0.26, core_alpha=0.05)

    shells_patched, ll_int = 0, bpy.data.collections.get("LL_P21_XRayInterior")
    for ph in nokia.get("stack_nokias") or ():
        if (sh := ph.get("shell")) is None or not sh.data: continue
        if ll_int is not None and sh.name not in ll_int.objects: ll_int.objects.link(sh)
        for slot in sh.material_slots:
            if _splice_full_shell_xray(slot.material, f_x0, f_x1, tf): shells_patched += 1
    non_xr_stack = [(f_st0, f_x0 - 1), (f_x1 + 1, tf)]
    for i, ph in enumerate(nokia.get("stack_nokias") or (), start=1):
        for k in ("steel", "pcb", "battery", "lcd", "lens"):
            if (ob := ph.get(k)) is not None: _rekey_vis(ob, non_xr_stack, tf)
        for suf in ("V4_Keypad2K", "V4_BezelEarpiece", "TopPowerBtn", "V5_AcrylicLens"):
            if (ob := bpy.data.objects.get(f"P21_Stack_Nokia_{i}_{suf}")) is not None: _rekey_vis(ob, non_xr_stack, tf)

    unclipped = 0
    for m in bpy.data.materials:
        if not (m and m.use_nodes and m.node_tree and m.name.startswith("Mat_P21_XRay_")): continue
        for nd in m.node_tree.nodes:
            if nd.type == "MAP_RANGE" and 0.020 <= float(nd.inputs["From Min"].default_value) <= 0.036 and float(nd.inputs["To Min"].default_value) > 0.9 and float(nd.inputs["To Max"].default_value) < 0.1:
                nd.inputs["To Max"].default_value = 1.0; unclipped += 1
            elif m.name in ("Mat_P21_XRay_NiMHBattery", "Mat_P21_XRay_SteelMidframe") and nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and nd.blend_type == "MIX":
                c6, c7 = ((0.42, 0.43, 0.44, 1.0), (0.64, 0.65, 0.66, 1.0)) if "Battery" in m.name else ((0.76, 0.77, 0.79, 1.0), (0.90, 0.91, 0.92, 1.0))
                if not nd.inputs[6].is_linked: nd.inputs[6].default_value = c6
                if not nd.inputs[7].is_linked: nd.inputs[7].default_value = c7
    for onm, sz in (("Hero_P21_XRay_SteelMidframe", 1.24), ("Hero_P21_XRay_GreenPCB", 1.24), ("Hero_P21_XRay_PCB_SMDs", 1.24), ("Hero_P21_XRay_NiMHBattery", 1.08)):
        if (xo := bpy.data.objects.get(onm)) is not None: xo.scale = Vector((1.0, 1.0, sz))

    if (bul := gun.get("bullet") or bpy.data.objects.get("Hero_P21_Bullet")) is not None:
        _clear_kfs(bul, f_x0, f_x1, paths=("scale",)); _clear_kfs(bul, f_x0, f_x1, paths=("location",), array_idx=0)
        for fr, sc, bx in ((f_x0 - 1, 1.38, 0.0), (f_x0, 1.60, 0.0045), (f_x1, 1.60, 0.0045), (f_x1 + 1, 1.0, 0.0)):
            bul.scale = Vector((sc, sc, sc)); bul.keyframe_insert("scale", frame=fr); bul.location.x = bx; bul.keyframe_insert("location", index=0, frame=fr)
        SA.set_fcurve_interp(bul, "CONSTANT", frames=[f_x0 - 1, f_x1], data_paths=("scale",))
        if (ad := getattr(bul, "animation_data", None)) and ad.action:
            for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
                if fc.data_path == "location" and int(fc.array_index) == 0:
                    for kp in fc.keyframe_points:
                        if int(round(kp.co.x)) in (f_x0 - 1, f_x1): kp.interpolation = "CONSTANT"
    for lnm, sz, mul in (("L_P21_XRayMicroKey", 0.14, 1.40), ("L_P21_XRaySteelFill", 0.13, 1.35), ("L_P21_XRayBulletRim", 0.06, 1.35)):
        if (lx := bpy.data.objects.get(lnm)) is not None and lx.data:
            if lx.data.type == "AREA": lx.data.size = sz
            if lx.data.animation_data and lx.data.animation_data.action:
                for fc in SA.iter_action_fcurves(lx.data.animation_data.action, getattr(lx.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points: kp.co.y *= mul; kp.handle_left.y *= mul; kp.handle_right.y *= mul
    return {"killed_lens": len(killed), "shells_xray": shells_patched, "unclipped_mats": unclipped, "bullet_xray_scale": 1.60}


def _purge_all_blue_v6(scene: Any) -> dict[str, Any]:
    """Zero blue/cyan VFX, rewind rings, trails, cyan LED bars & cool blue rim washes."""
    st, warmed = V6CIN.purge_all_blue_effects(scene), 0
    for mnm, rgb, em_s in (("Mat_V3_P21_UnderShelfLED_Back", (1.0, 0.84, 0.62, 1.0), 2.6), ("Mat_V3_P21_UnderShelfLED_Left", (1.0, 0.84, 0.62, 1.0), 2.6), ("Mat_P21_MachCone", (0.98, 0.95, 0.90, 1.0), None), ("Mat_P21_RiflingWake", (0.98, 0.95, 0.90, 1.0), None), ("Mat_P21_SkylightTroffer", (0.98, 0.96, 0.92, 1.0), None)):
        if (m := bpy.data.materials.get(mnm)) is not None and m.use_nodes and m.node_tree:
            for nd in m.node_tree.nodes:
                if nd.type == "EMISSION":
                    nd.inputs["Color"].default_value = rgb; warmed += 1
                    if em_s is not None: nd.inputs["Strength"].default_value = em_s
                elif nd.type == "BSDF_PRINCIPLED" and "Emission Color" in nd.inputs:
                    nd.inputs["Emission Color"].default_value = rgb; warmed += 1
                    if em_s is not None and "Emission Strength" in nd.inputs: nd.inputs["Emission Strength"].default_value = em_s
    for o in bpy.data.objects:
        if o.type != "LIGHT" or not o.data: continue
        if "biaswash" in o.name.lower() and hasattr(o.data, "use_temperature"):
            o.data.use_temperature, o.data.temperature, o.data.color = True, 3400.0, (1.0, 0.92, 0.82); warmed += 1
        elif getattr(o.data, "use_temperature", False) and float(getattr(o.data, "temperature", 5000.0)) > 5300.0:
            o.data.temperature = 5200.0; warmed += 1
    return {**st, "warmed_s321": warmed}


def _lock_bulletcam_dof_v6(cam: Any, C: Any) -> int:
    """Lock f/32.0 + forward-shifted focus (+0.25m, >=0.38m) on Shot-1 (22..78) & Shot-2 (662..708) Bullet-Cam for sharp Nokia+eyes."""
    if not (cam and cam.data): return 0
    wins, dps = [(22, int(C.BEATS["1A_GLOCK_MACRO"][1])), (662, int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]))], ("dof.aperture_fstop", "dof.focus_distance")
    for f0, f1 in wins: _clear_kfs(cam.data, f0, f1, paths=dps)
    n = V6CIN.enforce_bulletcam_target_visibility(cam, wins, fstop=32.0, restore_fstop=4.5)
    for f0, f1 in wins:
        for fr in (f0, (f0 + f1) // 2, f1): cam.data.dof.focus_distance = max(float(C.dof_dist_at(float(fr))) + 0.25, 0.38); cam.data.dof.keyframe_insert("focus_distance", frame=fr)
    for fr in (20, 79, 80, 660, 709, 710): cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = float(C.dof_fstop_at(float(fr))), float(C.dof_dist_at(float(fr))); cam.data.dof.keyframe_insert("aperture_fstop", frame=fr); cam.data.dof.keyframe_insert("focus_distance", frame=fr)
    SA.set_fcurve_interp(cam.data, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=dps); SA.set_fcurve_interp(cam.data, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES], data_paths=dps)
    return n


def _build_shocking_headshot_finale_v6(scene: Any, col: Any, C: Any, hero: dict[str, Any], cam: Any) -> dict[str, Any]:
    """Preserve V5 Phone #4 boot/Snake-II (1230..1343) + trigger supersonic aar-paar headshot twist at f1344..1416!"""
    rig, body, tf = hero["rig"], hero["body"], int(C.TOTAL_FRAMES)
    f_shot, pb_h = int(C.EV["headshot_fire"]), (rig.pose.bones.get("head") if rig else None)
    scene.frame_set(f_shot); bpy.context.view_layer.update()
    _q = lambda bn: (rig.pose.bones[bn].rotation_quaternion.copy().normalized() if (rig and bn in rig.pose.bones and rig.pose.bones[bn].rotation_mode == "QUATERNION") else _Q_ID.copy())
    q_h0, q_nk1, q_nk2 = _q("head"), _q("neck01"), _q("neck02")
    hs = V6CIN.build_shocking_headshot_twist(scene, col, rig, C.HERO_HEAD_CENTER, f_shot=f_shot, f_end=tf, cam=cam)

    # Restore QUATERNION mode on `head` (protects ALL f1..1345 acting!) and apply clean shock whiplash + FACS in 1344..1416
    if rig is not None and pb_h is not None:
        _clear_kfs(rig, 0, max(tf, 1500), paths=('pose.bones["head"].rotation_euler',)); pb_h.rotation_mode = "QUATERNION"
        _clear_kfs(rig, f_shot + 1, max(tf, 1500), substrs=('pose.bones["head"]', 'pose.bones["neck01"]', 'pose.bones["neck02"]', 'pose.bones["jaw"]', 'pose.bones["eye.L"]', 'pose.bones["eye.R"]', 'pose.bones["orbicularis'))
        q_snap, q_set, pq = (q_h0 @ Euler((-0.34, +0.24, -0.18), "XYZ").to_quaternion()).normalized(), (q_h0 @ Euler((-0.22, +0.18, -0.12), "XYZ").to_quaternion()).normalized(), {}
        for fr, qh, nk_x, jaw_d, lid_d in ((f_shot, q_h0, 0.0, 0.0, 1.6), (f_shot + 2, q_h0, 0.0, 0.0, 1.6), (f_shot + 9, q_snap, -10.0, 11.0, -3.2), (min(tf, f_shot + 24), q_set, -6.5, 8.5, -2.4), (tf, q_set, -6.0, 8.0, -2.4)):
            ACT._set_q_local(rig, "head", qh, fr, pq); dq = Euler((math.radians(nk_x * 0.5), 0.0, 0.0), "XYZ").to_quaternion()
            for bn, qb in (("neck01", q_nk1), ("neck02", q_nk2)):
                if bn in rig.pose.bones: ACT._set_q_local(rig, bn, (qb @ dq).normalized(), fr, pq)
            for bn, ang in (("jaw", jaw_d), ("orbicularis03.L", lid_d), ("orbicularis03.R", lid_d)):
                if bn in rig.pose.bones: ACT._set_q_local(rig, bn, Euler((math.radians(ang), 0.0, 0.0), "XYZ").to_quaternion(), fr, pq)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(rig, "CONSTANT", frames=[int(x) for x in C.HARD_CUT_PRE_FRAMES])
    if body and body.data.shape_keys:
        _clear_kfs(body.data.shape_keys, f_shot + 1, max(tf, 1500))
        f_smk = {"FACS_Smirk_Cheeky": 0.88, "FACS_Smile_Big": 0.22, "FACS_BrowUp_Outer": 0.26, "FACS_EyeWide_L": 0.02, "FACS_EyeWide_R": 0.02}
        f_shk = {"FACS_BrowUp_Outer": 0.72, "FACS_BrowUp_Inner": 0.62, "FACS_EyeWide_L": 0.30, "FACS_EyeWide_R": 0.30, "FACS_LipPart_Teeth": 0.45}
        for fr, fc in ((f_shot, f_smk), (f_shot + 2, f_smk), (f_shot + 8, f_shk), (min(tf, f_shot + 24), f_shk), (tf, f_shk)):
            for kb in body.data.shape_keys.key_blocks:
                if kb.name != "Basis": kb.value = float(fc.get(kb.name, 0.0)); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    if (hb := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and (ll_b := bpy.data.collections.get("LL_P21_BulletOnly")) is not None and hb.name not in ll_b.objects:
        ll_b.objects.link(hb)
    return hs


def apply_p21_v6_upgrade(scene: Any, col: Any, C: Any, ctx: dict[str, Any], cam: Any = None) -> dict[str, Any]:
    """Master S3-21 V6 Cinema Overhaul: head-shielded Nokias, full-shell X-ray, 0 blue, f/7.1 Bullet-Cam & shock headshot."""
    cam = cam or scene.camera; scene.frame_end = int(C.TOTAL_FRAMES)
    col_v6 = bpy.data.collections.get("P21_V6_Upgrade") or bpy.data.collections.new("P21_V6_Upgrade")
    if col_v6.name not in scene.collection.children: scene.collection.children.link(col_v6)
    h_st = _reposition_hero_behind_nokias_v6(scene, col_v6, C, ctx["hero"])
    x_st = _upgrade_full_frame_nokia_xray_v6(scene, col_v6, C, ctx["nokia"], ctx["gun"])
    d_n = _lock_bulletcam_dof_v6(cam, C)
    hs_st = _build_shocking_headshot_finale_v6(scene, col_v6, C, ctx["hero"], cam)
    b_st = _purge_all_blue_v6(scene)
    aud = V6CIN.audit_v6_scene(scene, f_bulletcam=676, f_xray=842, f_headshot=int(C.EV["headshot_fire"]))
    scene.frame_end = int(C.TOTAL_FRAMES); scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[V6 S3-21 PASS={aud['passed']}] hero={h_st} | xray={x_st} | blue={b_st} | bcam_dof={d_n} | headshot={hs_st['bullet']} | audit={aud}", flush=True)
    return {"hero": h_st, "xray": x_st, "blue": b_st, "bcam_dof_windows": d_n, "headshot": hs_st, "audit": aud}
