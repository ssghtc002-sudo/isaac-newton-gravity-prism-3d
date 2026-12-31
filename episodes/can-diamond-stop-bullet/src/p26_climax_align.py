"""p26_climax_align.py — S3-26 Climax Straight-Back Whiplash, Camera-Aligned See-Through Forehead Hole, Offset Smoke & Horizontal Bullet (<= 175L)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_v7_headhole as V7HH  # type: ignore[import-not-found]
import studio_wave4_hero as W4H  # type: ignore[import-not-found]


def realign_climax_whiplash_hole_and_bullet(
    scene: Any, col_fx: Any, cam: Any, hero_res: dict[str, Any], C: Any,
) -> dict[str, Any]:
    """Crisp -20deg straight-back whiplash recoil, camera-aligned see-through hole, 4mm-offset 50% wispy smoke & horizontal climax bullet."""
    rig, body = hero_res.get("rig"), hero_res.get("body")
    f_shot, f_imp, tf = int(C.EV["headshot_fire"]), int(C.EV["headshot_impact"]), int(C.TOTAL_FRAMES)
    if rig is None or body is None or cam is None:
        return {}

    # 1. Crisp Centered Straight-Back Whiplash Recoil from LEVEL pre-impact pose (full -20deg head snap + shoulder jolt + settle!)
    rec_bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04", "jaw", "eye.L", "eye.R",
               "orbicularis03.L", "orbicularis03.R", "clavicle.L", "clavicle.R")
    scene.frame_set(f_imp - 1); bpy.context.view_layer.update()
    V7HH.clear_fcurves_from(rig, f_imp, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in rec_bns))
    pq: dict[str, Any] = {}
    for bn in rec_bns:
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode = "QUATERNION"; pq[bn] = pb.rotation_quaternion.copy().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=f_imp - 1)
    whip_keys: list[tuple[int, float, float, float, float, float, float, float, float]] = [
        (f_imp, -5.5, -2.0, -1.2, 8.8, 0.45, 2.0, 0.0, 0.0),
        (f_imp + 2, -13.5, -5.2, -3.4, 10.4, 0.85, 4.5, 0.0, 0.0),
        (f_imp + 5, -20.5, -7.6, -5.6, 11.6, 1.00, 7.0, 0.0, 0.0),
        (f_imp + 12, -10.8, -3.8, -2.6, 9.2, 0.48, 4.8, 0.0, 0.0),
        (f_imp + 20, -12.2, -4.4, -3.0, 9.6, 0.52, 5.2, 0.0, 0.0),
    ]
    for fr in sorted(set(range(f_imp + 26, tf + 1, 6)) | {tf}):
        u = (fr - (f_imp + 20)) / float(max(1, tf - (f_imp + 20)))
        dt = (fr - f_imp) / 60.0; env = math.exp(-1.2 * u)
        whip_keys.append((
            fr,
            -11.6 + 1.6 * u + (0.65 * math.sin(dt * 14.0) + 0.35 * math.cos(dt * 8.5)) * (0.4 + 0.6 * env),
            -4.1 + 0.7 * u + 0.25 * math.sin(dt * 11.0),
            -2.8 + 0.6 * u,
            9.2 - 0.8 * u + 0.45 * math.sin(dt * 12.0),
            0.42 - 0.14 * u,
            5.0 - 0.6 * u + 0.4 * math.sin(dt * 4.5),  # +eye_p looks DOWN in MPFB2 -> irises stay centered!
            0.42 * math.sin(dt * 9.5) * (0.4 + 0.6 * env),
            0.40 * math.cos(dt * 7.2) * (0.4 + 0.6 * env),
        ))
    for fr, h_rx, n_rx, s_rx, j_rx, cj, e_rx, h_ry, h_rz in whip_keys:
        if fr > tf:
            continue
        for bn, rx, ry, rz in (
            ("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.3, h_rz * 0.3), ("neck02", n_rx * 0.4, 0.0, 0.0),
            ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0),
            ("jaw", min(12.0, max(0.0, j_rx)), 0.0, 0.0), ("eye.L", e_rx, 0.0, -0.5), ("eye.R", e_rx, 0.0, 0.5),
            ("orbicularis03.L", -2.2, 0.0, 0.0), ("orbicularis03.R", -2.2, 0.0, 0.0),
            ("clavicle.L", 0.0, -0.5 - 2.6 * cj, 0.3 * cj), ("clavicle.R", 0.0, 0.5 + 2.6 * cj, -0.3 * cj),
        ):
            W4H._set_bone_q(rig, bn, rx, ry, rz, fr, pq)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp(rig, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))
    if body.data.shape_keys:
        V7HH.clear_fcurves_from(body.data.shape_keys, f_imp)
        shk_p = {"FACS_EyeWide_L": 0.36, "FACS_EyeWide_R": 0.36, "FACS_BrowUp_Inner": 0.30, "FACS_BrowUp_Outer": 0.38, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.42}
        shk_s = {"FACS_EyeWide_L": 0.34, "FACS_EyeWide_R": 0.34, "FACS_BrowUp_Inner": 0.28, "FACS_BrowUp_Outer": 0.34, "FACS_JawOpen_Gasp": 0.40, "FACS_NostrilFlare": 0.36}
        for fr, mp in ((min(tf, f_imp + 4), shk_p), (min(tf, f_imp + 18), shk_s), (tf, shk_s)):
            for kb in body.data.shape_keys.key_blocks:
                if kb.name != "Basis":
                    kb.value = float(mp.get(kb.name, 0.0)); kb.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(body.data.shape_keys, "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))

    # 2. Re-align V7_HeadHole_Axis & V7_HeadHole_Tube on settled f=1215 camera sightline so lit 2800K gallery wall shines THROUGH!
    f_cal = min(tf, 1215)
    scene.frame_set(f_cal); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get(); eb = body.evaluated_get(deps)
    hb = rig.pose.bones["head"]; fore_pt = rig.matrix_world @ hb.head.lerp(hb.tail, 0.56)
    face_fwd = ((rig.matrix_world @ hb.matrix).to_3x3() @ Vector((0, 0, 1))).normalized()
    if (eye_l := rig.pose.bones.get("eye.L")) is not None and face_fwd.dot((rig.matrix_world @ eye_l.head) - (rig.matrix_world @ hb.head)) < 0.0:
        face_fwd = -face_fwd
    ray_tgt = fore_pt + face_fwd * 0.105
    sight_dir = (ray_tgt - cam.matrix_world.translation).normalized()
    inv = eb.matrix_world.inverted()
    df, db = (inv.to_3x3() @ sight_dir).normalized(), (inv.to_3x3() @ (-sight_dir)).normalized()
    ok1, l1, n1, _ = eb.ray_cast(inv @ (ray_tgt - sight_dir * 0.45), df)
    ok2, l2, n2, _ = eb.ray_cast(inv @ (ray_tgt + sight_dir * 0.45), db)
    p_en = (eb.matrix_world @ l1) if ok1 else (fore_pt - sight_dir * 0.092)
    p_ex = (eb.matrix_world @ l2) if ok2 else (fore_pt + sight_dir * 0.092)
    n_en = (eb.matrix_world.to_3x3() @ n1).normalized() if ok1 else -sight_dir.copy()
    n_ex = (eb.matrix_world.to_3x3() @ n2).normalized() if ok2 else sight_dir.copy()
    mid = 0.5 * (p_en + p_ex)
    wmat = Matrix.Translation(mid) @ sight_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    iax = wmat.inverted(); z_en_c, z_ex_c = float((iax @ p_en).z), float((iax @ p_ex).z)
    nel, nxl = (iax.to_3x3() @ n_en).normalized(), (iax.to_3x3() @ n_ex).normalized()
    z_en_r, z_ex_r, segs = [], [], 64
    for i in range(segs):
        ca, sa = math.cos(math.tau * i / segs), math.sin(math.tau * i / segs)
        ze = z_en_c - ((nel.x * ca + nel.y * sa) * 0.0092) / (nel.z if abs(nel.z) > 0.25 else -1.0)
        zx = z_ex_c - ((nxl.x * ca + nxl.y * sa) * 0.0118) / (nxl.z if abs(nxl.z) > 0.25 else 1.0)
        if ok1:
            ok_e, le, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0092 * ca, 0.0092 * sa, z_en_c - 0.12))), df)
            if ok_e and abs((zr := float((iax @ (eb.matrix_world @ le)).z)) - z_en_c) < 0.016: ze = zr
        if ok2:
            ok_x, lx, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0118 * ca, 0.0118 * sa, z_ex_c + 0.12))), db)
            if ok_x and abs((zr2 := float((iax @ (eb.matrix_world @ lx)).z)) - z_ex_c) < 0.018: zx = zr2
        z_en_r.append(ze); z_ex_r.append(zx)
    al_info = {"world_mat": wmat, "z_entry": z_en_c, "z_exit": z_ex_c, "z_en_ring": z_en_r, "z_ex_ring": z_ex_r}
    ax = V7HH.create_hole_axis(col_fx, rig, al_info)
    for m in bpy.data.materials:
        if not (m.use_nodes and m.node_tree):
            continue
        if (tc := m.node_tree.nodes.get("V7HH_TexCoord")) is not None:
            tc.object = ax
        if (va := m.node_tree.nodes.get("V7_HeadHole_Active")) is not None:
            V7HH.clear_fcurves_from(m.node_tree, 1, ('nodes["V7_HeadHole_Active"].outputs[0].default_value',))
            for fr_a, vv in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 1.0), (tf, 1.0)):
                va.outputs[0].default_value = vv; va.outputs[0].keyframe_insert("default_value", frame=fr_a)
            V7HH.set_const_fcurves(m.node_tree)
    V7HH.build_headhole_tube(col_fx, ax, al_info, f_imp, tf + 5)

    # 3. Rebuild wispy smoke offset +4mm strictly ABOVE upper hole rim & cut base opacity 50%!
    wisps = V7HH.rebuild_anchored_hole_smoke(col_fx, ax, f_imp, tf)
    up_loc = (ax.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    rim_off = up_loc * (0.0092 + 0.0040)
    for idx_w, ob_w in enumerate(wisps):
        ob_w.location = ob_w.location + rim_off
        if (ad_w := getattr(ob_w, "animation_data", None)) and ad_w.action:
            for fc in V7HH._iter_fcs(ad_w.action, getattr(ad_w, "action_slot", None)):
                if fc.data_path == "location":
                    d_off = float(rim_off[fc.array_index])
                    for kp in fc.keyframe_points:
                        kp.co.y += d_off; kp.handle_left.y += d_off; kp.handle_right.y += d_off
                    fc.update()
                elif fc.data_path == "scale" and fc.array_index in (0, 1):
                    for kp in fc.keyframe_points:
                        kp.co.y *= 0.66; kp.handle_left.y *= 0.66; kp.handle_right.y *= 0.66
                    fc.update()
        if (mw := bpy.data.materials.get(f"Mat_V7_HoleRibbon_{idx_w}")) and mw.use_nodes:
            for nd in mw.node_tree.nodes:
                if nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and 0.10 <= float(nd.inputs[1].default_value) <= 0.30:
                    nd.inputs[1].default_value = float(nd.inputs[1].default_value) * 0.50
                elif nd.type == "BSDF_PRINCIPLED" and "Emission Strength" in nd.inputs:
                    nd.inputs["Emission Strength"].default_value = 0.04

    # 4. Horizontal nose-first collinear climax bullet (f=1185..1195) with motion blur straight into center forehead!
    scene.frame_set(f_shot); bpy.context.view_layer.update()
    p_en_shot = ax.matrix_world @ Vector((0.0, 0.0, z_en_c))
    b_dir = Vector(C.ACT1_MUZZLE_DIR).normalized()
    if (b6 := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        b6.animation_data_clear()
        if hasattr(b6, "cycles"):
            b6.cycles.use_motion_blur = True
        b6.rotation_mode, b6.scale = "QUATERNION", Vector((0.85, 0.85, 0.85))
        rot_q = Vector((0.0, 1.0, 0.0)).rotation_difference(b_dir)
        V7HH.key_vis_const(b6, f_shot, min(tf + 1, f_imp + 7))
        for k_i, (fr_b, dist_b) in enumerate(((f_shot, -0.24), (f_shot + 1, -0.155), (f_shot + 2, -0.072), (f_shot + 3, -0.012), (f_imp, 0.055), (f_imp + 2, 0.24), (f_imp + 5, 0.72))):
            b6.location = p_en_shot + b_dir * dist_b
            b6.rotation_quaternion = (rot_q @ Euler((0.0, k_i * 1.6, 0.0), "XYZ").to_quaternion()).normalized()
            b6.keyframe_insert("location", frame=min(tf, fr_b)); b6.keyframe_insert("rotation_quaternion", frame=min(tf, fr_b))
        SA.set_fcurve_interp(b6, "LINEAR"); V7HH.set_const_fcurves(b6, ("hide_render", "hide_viewport"))
    if (fl_o := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None:
        fl_o.location = p_en_shot - b_dir * 0.22 + Vector((0.0, 0.0, 0.02))
        fl_o.visible_glossy = False
        if fl_o.data:
            if hasattr(fl_o.data, "use_temperature"):
                fl_o.data.use_temperature, fl_o.data.temperature = True, 2600.0
            if fl_o.data.animation_data and fl_o.data.animation_data.action:
                for fc in V7HH._iter_fcs(fl_o.data.animation_data.action, getattr(fl_o.data.animation_data, "action_slot", None)):
                    if fc.data_path == "energy":
                        for kp in fc.keyframe_points:
                            kp.co.y = kp.handle_left.y = kp.handle_right.y = min(kp.co.y, 2.2)
                        fc.update()
    return {"p_en_shot": tuple(round(v, 4) for v in p_en_shot), "wisps_offset": len(wisps)}
