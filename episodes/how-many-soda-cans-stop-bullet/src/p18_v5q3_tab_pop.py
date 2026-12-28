"""p18_v5q3_tab_pop.py — S3-18 V5Q4 Low Chest-Height Left-Hand Tab-Pop (0 Face Occlusion, 0mm Right-Hand Delta), Cuff Clearance & Hair Polish (<=315L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_ROOT = _EP_SRC.parents[2]
for _p in (_EP_SRC, _REPO_ROOT / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p18_hero_acting as ACT, studio_animation as SA  # noqa: E402
import studio_rig_ik as rig_ik  # noqa: E402

_Q_ID = Quaternion((1.0, 0.0, 0.0, 0.0))
_L_ARM_BONES = ("clavicle.L", "upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L")
_L_FIN_BONES = tuple(f"finger{i}-{s}.L" for i in range(1, 6) for s in (1, 2, 3))


def _clear_bone_range(rig: Any, bnames: tuple[str, ...], f0: int, f1: int) -> None:
    ad = getattr(rig, "animation_data", None)
    if not (ad and ad.action): return
    dps = {f'pose.bones["{bn}"].{p}' for bn in bnames for p in ("rotation_quaternion", "rotation_euler")}
    for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
        if getattr(fc, "data_path", "") in dps:
            for i in range(len(fc.keyframe_points) - 1, -1, -1):
                if float(f0) - 0.1 <= float(fc.keyframe_points[i].co.x) <= float(f1) + 0.1:
                    fc.keyframe_points.remove(fc.keyframe_points[i], fast=True)
            fc.update()


def _fix_quat_continuity(rig: Any, bnames: tuple[str, ...], cuts: tuple[int, ...]) -> None:
    ad = getattr(rig, "animation_data", None)
    if not (ad and ad.action): return
    act, slot = ad.action, getattr(ad, "action_slot", None)
    for bn in bnames:
        dp = f'pose.bones["{bn}"].rotation_quaternion'
        fcs = sorted([fc for fc in SA.iter_action_fcurves(act, slot) if fc.data_path == dp], key=lambda x: x.array_index)
        if len(fcs) != 4: continue
        xs = sorted({int(round(kp.co.x)) for kp in fcs[0].keyframe_points})
        prev = None
        for x in xs:
            q = Quaternion([float(f.evaluate(float(x))) for f in fcs]).normalized()
            if prev is not None and (x - 1) not in cuts and prev.dot(q) < 0.0:
                q = -q
                for idx_i, fc in enumerate(fcs):
                    for kp in fc.keyframe_points:
                        if abs(float(kp.co.x) - float(x)) < 0.25: kp.co.y = float(q[idx_i])
            prev = q
        for fc in fcs: fc.update()
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=(dp,))
        SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=(dp,))


def _set_l_fingers(rig: Any, mode: str, fr: int | None = None) -> None:
    """Natural relaxed left-hand fingers (ZERO awkward spider-claw droop!) for low reach-in, tab hook, low retract & side hang."""
    presets = {
        "approach": ((1, 14.0, -10.0), (2, 18.0, 3.0), (3, 36.0, 0.0), (4, 46.0, -2.0), (5, 54.0, -4.0)),
        "tab_hook": ((1, 22.0, -8.0),  (2, 28.0, 2.0), (3, 72.0, 0.0), (4, 84.0, -2.0), (5, 92.0, -4.0)),
        "release":  ((1, 12.0, -10.0), (2, 20.0, 3.0), (3, 38.0, 0.0), (4, 48.0, -2.0), (5, 56.0, -4.0)),
        "side":     ((1, 8.0, -8.0),   (2, 11.0, 2.0), (3, 14.0, 0.5), (4, 17.0, -1.0), (5, 20.0, -2.5)),
    }
    for idx, tot, sp in presets[mode]:
        for seg, rat in ((1, 0.34), (2, 0.38), (3, 0.28)):
            if (pb := rig.pose.bones.get(f"finger{idx}-{seg}.L")) is not None:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = Euler((math.radians(tot * rat), 0.0, math.radians(sp if seg == 1 else 0.0)), "XYZ")
                if fr is not None: pb.keyframe_insert("rotation_euler", frame=int(fr))


def _solve_left_arm_only(rig: Any, w_tgt: Vector, pole: Vector, clav_d: tuple[float, float, float], fwd: Vector, palm: Vector) -> None:
    """Solve ONLY left arm IK + wrist frame on current evaluated frame (ZERO touch to right arm or Can #12!)."""
    if (pb_c := rig.pose.bones.get("clavicle.L")) is not None:
        mr = rig.data.bones["clavicle.L"].matrix_local.to_3x3()
        pb_c.rotation_mode = "QUATERNION"
        pb_c.rotation_quaternion = (mr.inverted() @ Euler(tuple(math.radians(a) for a in clav_d), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    for bn in ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L"):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", _Q_ID.copy()
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", w_tgt, pole, twist_names=("upperarm02.L", "lowerarm02.L"), prev_quats=None, frame=None)
    bpy.context.view_layer.update()
    ACT._orient_wrist_frame(rig, "L", fwd, palm)


def _mute_heavy_viewport(keep: set[Any] | None = None) -> tuple[list[tuple[Any, bool]], list[tuple[Any, bool]]]:
    excl = set(keep or ())
    for ob in list(excl):
        cur = getattr(ob, "parent", None)
        while cur is not None:
            excl.add(cur); cur = getattr(cur, "parent", None)
    keep_cols = {c.name for o in excl for c in getattr(o, "users_collection", ())} | {"P18_Hero_Acting", "P18_V4_Upgrade"}
    saved_lc: list[tuple[Any, bool]] = []
    for lc in bpy.context.view_layer.layer_collection.children:
        if lc.name not in keep_cols and not lc.exclude:
            saved_lc.append((lc, lc.exclude)); lc.exclude = True
    saved_hv = [(o, o.hide_viewport) for o in bpy.data.objects if o.type in ("MESH", "CURVES") and not o.hide_viewport and o not in excl]
    for o, _ in saved_hv: o.hide_viewport = True
    return saved_hv, saved_lc


def _restore_viewport(saved: tuple[list[tuple[Any, bool]], list[tuple[Any, bool]]]) -> None:
    saved_hv, saved_lc = saved
    for o, hv in saved_hv: o.hide_viewport = hv
    for lc, ex in saved_lc: lc.exclude = ex


def _animate_left_hand_tab_pop(scene: Any, rig: Any, C: Any) -> dict[str, Any]:
    """Low chest-height left-hand tab-pop (`Z <= 1.38m`, strictly BELOW chin at f1260/1290 -> 0% face occlusion, 0mm right-hand delta!)."""
    tab = bpy.data.objects.get("V4_P18_Can12_PullTab")
    if rig is None or tab is None: return {"tab_pop_ok": False}
    f_6b = int(C.BEATS["6B_DRENCHED_HERO_PAYOFF"][0])
    cuts = tuple(int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", (84, 288, 432, 1254)))
    saved_vp = _mute_heavy_viewport(keep={tab, rig})
    try:
        tab_pts: dict[int, Vector] = {}
        for fr in (1274, 1278, 1282):
            scene.frame_set(fr); bpy.context.view_layer.update()
            pts = [tab.matrix_world @ v.co for v in tab.data.vertices]
            ctr = sum(pts, Vector()) / max(1, len(pts))
            edge_pt = max(pts, key=lambda p: p.x + 0.35 * p.z)
            tab_pts[fr] = ctr.lerp(edge_pt, 0.65)
        t78 = tab_pts[1278]
        _clear_bone_range(rig, _L_ARM_BONES + _L_FIN_BONES, f_6b, 1318)
        # Hand approaches from BELOW-RIGHT pointing slightly UPWARD (+Z) toward pull-tab so wrist/elbow stay strictly <= 1.37m (BELOW chin!)
        fwd_app,  palm_app  = Vector((-0.84, -0.22,  0.49)).normalized(), Vector((0.26, 0.78, -0.56)).normalized()
        fwd_hook, palm_hook = Vector((-0.86, -0.18,  0.47)).normalized(), Vector((0.18, 0.80, -0.57)).normalized()
        fwd_ret,  palm_ret  = Vector((-0.82, -0.24,  0.52)).normalized(), Vector((0.30, 0.76, -0.58)).normalized()
        fwd_side, palm_side = Vector((0.06, -0.15, -0.985)).normalized(), Vector((-0.97, -0.20, -0.10)).normalized()
        pole_low = Vector((0.355, 1.240, 1.135))
        pole_pop = Vector((0.335, 1.195, 1.165))
        pole_sd  = Vector((0.255, 1.395, 1.065))

        schedule = (
            (1255, Vector((0.225, 1.175, 1.135)),         pole_low, (1.2, 5.4, -1.6), fwd_app,  palm_app,  "approach", None),
            (1260, Vector((0.188, 1.088, 1.255)),         pole_low, (1.4, 4.8, -1.8), fwd_app,  palm_app,  "approach", None),
            (1268, Vector((0.132, 1.052, 1.320)),         pole_pop, (1.8, 4.2, -1.8), fwd_hook, palm_hook, "approach", None),
            (1274, t78 + Vector((0.155, 0.018, -0.072)),  pole_pop, (2.0, 3.8, -2.0), fwd_hook, palm_hook, "tab_hook", tab_pts[1274]),
            (1278, t78 + Vector((0.155, 0.018, -0.068)),  pole_pop, (2.0, 3.8, -2.0), fwd_hook, palm_hook, "tab_hook", tab_pts[1278]),
            (1282, t78 + Vector((0.158, 0.020, -0.064)),  pole_pop, (2.0, 3.8, -2.0), fwd_hook, palm_hook, "tab_hook", tab_pts[1282] + Vector((0.002, 0.0, 0.004))),
            (1290, Vector((0.195, 1.095, 1.248)),         pole_low, (1.4, 4.8, -1.8), fwd_ret,  palm_ret,  "release",  None),
            (1302, Vector((0.230, 1.190, 1.085)),         pole_low, (1.2, 5.8, -1.6), fwd_ret,  palm_ret,  "release",  None),
            (1316, Vector((0.242, 1.285, 0.855)),         pole_sd,  (1.0, 7.2, -1.5), fwd_side, palm_side, "side",     None),
        )
        f1278_err_mm = 999.0
        for fr, w_init, pole, clav, fwd, palm, fmode, lock_pt in schedule:
            scene.frame_set(fr); bpy.context.view_layer.update()
            w_cur = w_init.copy()
            n_it = 6 if lock_pt is not None else 1
            for _ in range(n_it):
                _solve_left_arm_only(rig, w_cur, pole, clav, fwd, palm)
                _set_l_fingers(rig, fmode, fr=None)
                bpy.context.view_layer.update()
                if lock_pt is not None:
                    tip2 = rig.matrix_world @ rig.pose.bones["finger2-3.L"].tail
                    err = lock_pt - tip2
                    if err.length < 0.0004: break
                    w_cur = w_cur + err * 0.90
                    w_cur.z = min(w_cur.z, 1.375)  # Hard ceiling: wrist strictly BELOW chin!
            if fr == 1278 and lock_pt is not None:
                tip2 = rig.matrix_world @ rig.pose.bones["finger2-3.L"].tail
                f1278_err_mm = (lock_pt - tip2).length * 1000.0
            for bn in _L_ARM_BONES:
                if (pb := rig.pose.bones.get(bn)) is not None:
                    pb.rotation_mode = "QUATERNION"; pb.keyframe_insert("rotation_quaternion", frame=int(fr))
            _set_l_fingers(rig, fmode, fr=fr)
        _fix_quat_continuity(rig, _L_ARM_BONES, cuts)
        for bn in _L_FIN_BONES:
            dp = f'pose.bones["{bn}"].rotation_euler'
            SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=(dp,))
            SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=(dp,))
        return {"tab_pop_ok": True, "f1278_tip2_err_mm": round(f1278_err_mm, 2)}
    finally:
        _restore_viewport(saved_vp)


def _expand_left_wrist_cuff_clearance(rig: Any, shirt: Any) -> int:
    """Expand & smooth left sleeve cuff +5.5mm around `wrist.L` (min rad 34mm) so ZERO wrist skin dot pokes through black cuff."""
    if rig is None or shirt is None or shirt.type != "MESH" or not shirt.data: return 0
    b_w, b_l2 = rig.data.bones.get("wrist.L"), rig.data.bones.get("lowerarm02.L")
    if b_w is None or b_l2 is None: return 0
    wl, ax = b_w.head_local.copy(), (b_w.head_local - b_l2.head_local).normalized()
    def _expand_verts(verts: Any) -> int:
        cnt = 0
        for v in verts:
            dv = v.co - wl
            d_al = float(dv.dot(ax))
            perp = dv - ax * d_al
            r = float(perp.length)
            if -0.125 < d_al < 0.040 and 0.005 < r < 0.068:
                w = SA.smoothstep(-0.125, -0.028, d_al)
                r_tgt = max(r + 0.0052 * w, SA.lerp(r, 0.0345, w))
                if r_tgt > r:
                    v.co = wl + ax * d_al + perp * (r_tgt / r)
                    cnt += 1
        return cnt
    moved = 0
    if shirt.data.shape_keys and shirt.data.shape_keys.key_blocks:
        for kb in shirt.data.shape_keys.key_blocks: moved = max(moved, _expand_verts(kb.data))
    else:
        moved = _expand_verts(shirt.data.vertices)
    shirt.data.update()
    return moved


def _smooth_left_ear_hairline_step(hair: Any) -> int:
    """Gently feather left-ear temple hairline transition (x > 0.055, z in [1.595..1.630]) eliminating f0150 sharp horizontal step."""
    if hair is None or hair.type != "CURVES" or not hair.data: return 0
    n_pts = len(hair.data.points)
    if n_pts == 0: return 0
    pts = np.empty(n_pts * 3, np.float32)
    hair.data.points.foreach_get("position", pts)
    p = pts.reshape(-1, 3)
    mask = (p[:, 0] > 0.054) & (p[:, 1] > -0.055) & (p[:, 1] < 0.055) & (p[:, 2] > 1.594) & (p[:, 2] < 1.628)
    cnt = int(np.sum(mask))
    if cnt > 0:
        w = np.clip((1.628 - p[mask, 2]) / 0.034, 0.0, 1.0)
        # Organic fine vertical feather (-4mm..+2mm) breaking the straight horizontal undercut line above left ear
        jit = -0.0038 * (w ** 1.3) * (0.55 + 0.45 * np.sin(p[mask, 1] * 210.0 + p[mask, 0] * 170.0))
        p[mask, 2] += jit.astype(np.float32)
        hair.data.points.foreach_set("position", p.ravel())
        hair.data.update_tag()
    return cnt


def _add_post_sip_head_life(scene: Any, rig: Any, C: Any, tf: int) -> dict[str, int]:
    """Post-sip ONLY (`f1376..1440`) satisfied chin-nod & 4.5deg confident head tilt (0.000mm sip/right-hand/Can12 delta!)."""
    if rig is None or not (rig.animation_data and rig.animation_data.action): return {"head_keys": 0}
    cuts = tuple(int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", (84, 288, 432, 1254)))
    saved_vp = _mute_heavy_viewport(keep={rig})
    try:
        scene.frame_set(1372); bpy.context.view_layer.update()
        anc = {bn: rig.pose.bones[bn].rotation_quaternion.copy() for bn in ("head", "neck01") if bn in rig.pose.bones}
        _clear_bone_range(rig, ("head", "neck01"), 1375, tf)
        for bn, q in anc.items():
            pb = rig.pose.bones[bn]; pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q
            pb.keyframe_insert("rotation_quaternion", frame=1372)
        keys_map = {
            "neck01": ((1382, 1.4, 0.2, 1.8), (1398, 0.2, -0.6, 2.8), (1414, -0.4, -1.2, 3.6), (tf, 0.2, -0.7, 2.6)),
            "head":   ((1382, 4.8, 1.0, 2.4), (1398, 0.2, -2.0, 5.4), (1414, -1.4, -4.0, 7.2), (tf, 0.6, -2.5, 5.6)),
        }
        cnt = 0
        for bn, kvs in keys_map.items():
            pb, b = rig.pose.bones.get(bn), rig.data.bones.get(bn)
            if pb is None or b is None: continue
            mr = b.matrix_local.to_3x3(); pb.rotation_mode = "QUATERNION"
            for fr, rx, ry, rz in kvs:
                qn = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
                pb.rotation_quaternion = qn; pb.keyframe_insert("rotation_quaternion", frame=int(fr)); cnt += 1
        _fix_quat_continuity(rig, ("head", "neck01"), cuts)
        return {"head_keys": cnt}
    finally:
        _restore_viewport(saved_vp)


def _apply_character_micro_polish(col: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Kill stiff white collar piping, raise forehead roughness to ~0.48, expand left cuff & feather left-ear hairline."""
    parts, body, rig = dict(hero.get("parts") or {}), hero.get("body"), hero.get("rig")
    rim_fixed = False
    if (mc := bpy.data.materials.get("Mat_P18_CollarRim_Dark")) is not None:
        mc.use_nodes = True; nt = mc.node_tree; nt.nodes.clear()
        om, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        for k, v in (("Base Color", (0.022, 0.032, 0.024, 1.0)), ("Metallic", 0.0), ("Roughness", 0.88), ("Diffuse Roughness", 0.84), ("Specular IOR Level", 0.03), ("Sheen Weight", 0.0), ("Coat Weight", 0.0), ("Emission Strength", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        nt.links.new(bs.outputs["BSDF"], om.inputs["Surface"]); rim_fixed = True
    skin_r = 0
    for mat in ({m for m in body.data.materials if m and m.use_nodes and m.node_tree} if (body and body.data) else ()):
        if not any(t in mat.name.lower() for t in (".body", "skin")): continue
        nt = mat.node_tree; bs = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bs is None or nt.nodes.get("V5Q3_ForeheadRoughFloor") is not None: continue
        rs = bs.inputs.get("Roughness")
        if rs is not None and rs.is_linked:
            src = rs.links[0].from_socket; nt.links.remove(rs.links[0])
            mx = nt.nodes.new("ShaderNodeMath"); mx.name, mx.operation, mx.use_clamp = "V5Q3_ForeheadRoughFloor", "MAXIMUM", True
            mx.inputs[1].default_value = 0.48
            nt.links.new(src, mx.inputs[0]); nt.links.new(mx.outputs["Value"], rs); skin_r += 1
        elif rs is not None:
            rs.default_value = max(0.48, float(rs.default_value)); skin_r += 1
    cuff_v = _expand_left_wrist_cuff_clearance(rig, parts.get("shirt"))
    ear_pts = _smooth_left_ear_hairline_step(parts.get("hair"))
    hair_rim_nm = "L_P18_V5Q3_HairRim"
    if (old := bpy.data.objects.get(hair_rim_nm)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    hair_objs = [o for o in (parts.get("hair"), parts.get("babyhair")) if o is not None]
    if hair_objs:
        ld = bpy.data.lights.new(f"{hair_rim_nm}_Data", type="AREA")
        ld.shape, ld.size, ld.energy, ld.use_temperature, ld.temperature, ld.color = "DISK", 0.55, 4.2, True, 3400.0, (1.0, 1.0, 1.0)
        if hasattr(ld, "spread"): ld.spread = math.radians(85.0)
        lo = bpy.data.objects.new(hair_rim_nm, ld); lo.location = Vector((-0.38, 2.40, 2.54))
        lo.rotation_euler = (Vector((0.0, 1.28, 1.68)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_volume_scatter = lo.visible_transmission = False; lo.visible_glossy = True
        col.objects.link(lo)
        ll = bpy.data.collections.get("LL_P18_V5Q3_HairRim") or bpy.data.collections.new("LL_P18_V5Q3_HairRim")
        for o in list(ll.objects): ll.objects.unlink(o)
        for o in hair_objs: ll.objects.link(o)
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll
        SA.keyframe_visibility(lo, [C.BEATS["1B_TWELVE_CANS_LINEUP"], C.BEATS["6B_DRENCHED_HERO_PAYOFF"]], total_frames=tf)
    return {"collar_rim_fixed": rim_fixed, "skin_rough_floor": skin_r, "cuff_verts": cuff_v, "ear_hair_pts": ear_pts, "hair_rim": bool(hair_objs)}


def apply_p18_v5q3_tab_pop_and_polish(scene: Any, col: Any, hero: dict[str, Any], C: Any, tf: int) -> dict[str, Any]:
    """Run V5Q4 low-chest left-hand tab-pop, cuff clearance, post-sip head tilt life & collar/skin/hair micro-polish."""
    st_tab = _animate_left_hand_tab_pop(scene, hero.get("rig"), C)
    st_head = _add_post_sip_head_life(scene, hero.get("rig"), C, tf)
    st_mic = _apply_character_micro_polish(col, hero, C, tf)
    return {"tab_pop": st_tab, "head_life": st_head, "micro_polish": st_mic}
