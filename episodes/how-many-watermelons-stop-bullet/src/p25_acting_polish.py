"""p25_acting_polish.py — S3-25 Binocular Eyes, Anti-Waxy Skin, Coaxial Sky-Through-Headhole & Offset Smoke (<= 330L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402


def _clamp_vec_to_cone(d_tgt: Vector, fwd: Vector, left: Vector, up: Vector, max_yaw_deg: float = 16.5, max_pitch_deg: float = 13.0) -> Vector:
    df, dl, du = max(0.15, float(d_tgt.dot(fwd))), float(d_tgt.dot(left)), float(d_tgt.dot(up))
    yaw = SA.clamp(math.atan2(dl, df), -math.radians(max_yaw_deg), math.radians(max_yaw_deg))
    pitch = SA.clamp(math.atan2(du, math.hypot(df, dl)), -math.radians(max_pitch_deg), math.radians(max_pitch_deg))
    return (fwd * math.cos(yaw) * math.cos(pitch) + left * math.sin(yaw) * math.cos(pitch) + up * math.sin(pitch)).normalized()


def _set_bone_q(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    if bn not in rig.pose.bones or bn not in rig.data.bones:
        return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _polish_skin_anti_waxy(body: Any) -> None:
    """Soften sunlit skin coat/specular so hero forehead looks warm & matte-organic (ZERO waxy shine!)."""
    if body is None or not getattr(body, "data", None):
        return
    for mat in {m for m in body.data.materials if m and m.use_nodes and m.node_tree}:
        low = mat.name.lower()
        if not any(t in low for t in (".body", ".ear", "skin")) or any(x in low for x in ("lip", "nail", "eye")):
            continue
        nt = mat.node_tree
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None:
            rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.47, 0.56
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None:
            cmr.inputs["To Max"].default_value = min(float(cmr.inputs["To Max"].default_value), 0.05)
        if (smr := nt.nodes.get("V5_Skin_SpecCav")) is not None:
            smr.inputs["To Min"].default_value, smr.inputs["To Max"].default_value = 0.20, 0.26


def _polish_recoil_pitch_for_sky_hole(scene: Any, rig: Any, C: Any, hs_f: int) -> None:
    """Reduce post-impact backward head settle pitch (~12 deg less tilt) so forehead hole stays open to blue sky!"""
    tf, f_imp = int(C.TOTAL_FRAMES), min(int(C.TOTAL_FRAMES), int(hs_f) + 3)
    bns = ("head", "neck01", "neck02", "spine04", "spine03", "spine02")
    V7HH.clear_fcurves_from(rig, f_imp, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in bns))
    scene.frame_set(max(1, f_imp - 1)); bpy.context.view_layer.update()
    pq: dict[str, Any] = {}
    for bn in bns:
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode = "QUATERNION"; pq[bn] = pb.rotation_quaternion.copy().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=max(1, f_imp - 1))

    pts: list[tuple[int, float, float, float, float, float]] = [
        (min(tf, f_imp + 1), -5.5, -1.8, -1.0, 0.0, 0.0), (min(tf, f_imp + 3), -9.2, -3.0, -1.8, 0.0, 0.0),
        (min(tf, f_imp + 5), -4.2, -1.4, -0.9, 0.0, 0.0), (min(tf, f_imp + 10), -3.8, -1.2, -0.8, 0.0, 0.0),
    ]
    f_set0 = min(tf, f_imp + 14); span_s = max(1, tf - f_set0)
    for fr in sorted(set(range(f_set0, tf + 1, 6)) | {tf}):
        u, dt = (fr - f_set0) / float(span_s), (fr - f_imp) / float(C.FPS)
        env = math.exp(-1.2 * u)
        pts.append((
            fr, -3.4 + 0.9 * u + (0.45 * math.sin(dt * 14.0) + 0.25 * math.cos(dt * 8.5)) * (0.35 + 0.65 * env),
            -1.1 + 0.3 * u + 0.18 * math.sin(dt * 11.0), -0.7 + 0.2 * u,
            0.35 * math.sin(dt * 10.5 + 0.5) * (0.35 + 0.65 * env), 0.30 * math.cos(dt * 7.5 + 0.3) * (0.40 + 0.60 * env),
        ))
    seen: set[int] = set()
    for fr, h_rx, n_rx, s_rx, h_ry, h_rz in pts:
        if fr in seen: continue
        seen.add(fr)
        for bn, rx, ry, rz in (("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.25, h_rz * 0.25), ("neck02", n_rx * 0.4, 0.0, 0.0), ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0)):
            _set_bone_q(rig, bn, rx, ry, rz, fr, pq)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")


def _realign_headhole_steeper_for_sky(scene: Any, rig: Any, body: Any, C: Any, hs_f: int) -> dict[str, Any]:
    """Steepen V7_HeadHole_Axis upward (+13.5 deg) & rebuild V7_HeadHole_Tube flush so open sky shines straight through!"""
    tf, f_shot, f_imp = int(C.TOTAL_FRAMES), max(2, int(hs_f)), min(int(C.TOTAL_FRAMES), int(hs_f) + 3)
    ax = bpy.data.objects.get("V7_HeadHole_Axis")
    if ax is None or rig is None or body is None or "head" not in rig.pose.bones:
        return {"realigned": False}

    scene.frame_set(f_shot); bpy.context.view_layer.update()
    deps, hb, mw = bpy.context.evaluated_depsgraph_get(), rig.pose.bones["head"], rig.matrix_world
    fore_pt, hm = mw @ hb.head.lerp(hb.tail, 0.56), (mw @ hb.matrix).to_3x3()
    head_left, head_up, face_fwd = (hm @ Vector((1, 0, 0))).normalized(), (hm @ Vector((0, 1, 0))).normalized(), (hm @ Vector((0, 0, 1))).normalized()
    if (eye_l := rig.pose.bones.get("eye.L")) is not None and face_fwd.dot((mw @ eye_l.head) - (mw @ hb.head)) < 0.0:
        face_fwd, head_left = -face_fwd, -head_left

    ty, tp = math.radians(11.0), math.radians(13.5)
    t_dir = (-face_fwd * math.cos(ty) * math.cos(tp) - head_left * math.sin(ty) * math.cos(tp) + head_up * math.sin(tp)).normalized()
    ray_tgt, eb = fore_pt + face_fwd * 0.105, body.evaluated_get(deps)
    inv = eb.matrix_world.inverted()
    df, db = (inv.to_3x3() @ t_dir).normalized(), (inv.to_3x3() @ (-t_dir)).normalized()
    ok1, l1, n1, _ = eb.ray_cast(inv @ (ray_tgt - t_dir * 0.45), df)
    ok2, l2, n2, _ = eb.ray_cast(inv @ (ray_tgt + t_dir * 0.45), db)
    if not (ok1 and ok2):
        return {"realigned": False}
    p_en, p_ex = eb.matrix_world @ l1, eb.matrix_world @ l2
    n_en, n_ex = (eb.matrix_world.to_3x3() @ n1).normalized(), (eb.matrix_world.to_3x3() @ n2).normalized()
    wmat = Matrix.Translation(0.5 * (p_en + p_ex)) @ t_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    iax = wmat.inverted()
    z_en_c, z_ex_c = float((iax @ p_en).z), float((iax @ p_ex).z)
    nel, nxl = (iax.to_3x3() @ n_en).normalized(), (iax.to_3x3() @ n_ex).normalized()

    z_en_r, z_ex_r, segs = [], [], 64
    for i in range(segs):
        ca, sa = math.cos(math.tau * i / segs), math.sin(math.tau * i / segs)
        ze = z_en_c - ((nel.x * ca + nel.y * sa) * 0.0092) / (nel.z if abs(nel.z) > 0.25 else -1.0)
        zx = z_ex_c - ((nxl.x * ca + nxl.y * sa) * 0.0118) / (nxl.z if abs(nxl.z) > 0.25 else 1.0)
        ok_e, le, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0092 * ca, 0.0092 * sa, z_en_c - 0.12))), df)
        if ok_e and abs((zr := float((iax @ (eb.matrix_world @ le)).z)) - z_en_c) < 0.016: ze = zr
        ok_x, lx, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0118 * ca, 0.0118 * sa, z_ex_c + 0.12))), db)
        if ok_x and abs((zr2 := float((iax @ (eb.matrix_world @ lx)).z)) - z_ex_c) < 0.018: zx = zr2
        z_en_r.append(ze); z_ex_r.append(zx)

    ax.matrix_parent_inverse = (mw @ hb.matrix @ Matrix.Translation((0.0, hb.length, 0.0))).inverted() @ wmat
    ax.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
    hero_col = ax.users_collection[0] if ax.users_collection else scene.collection
    V7HH.build_headhole_tube(hero_col, ax, {"z_entry": z_en_c, "z_exit": z_ex_c, "z_en_ring": z_en_r, "z_ex_ring": z_ex_r}, f_imp, tf + 5)
    return {"realigned": True, "thick_mm": round((p_ex - p_en).length * 1000.0, 1)}


def _polish_forehead_smoke_clear_sky(scene: Any, ax: Any, hs_f: int) -> None:
    """Offset forehead smoke ribbons +5mm upward off hole center & cut base opacity 45% so blue sky shines unobstructed!"""
    if ax is None:
        return
    scene.frame_set(max(2, int(hs_f))); bpy.context.view_layer.update()
    up_loc = (ax.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    tube = bpy.data.objects.get("V7_HeadHole_Tube")
    z_en = min((float(v.co.z) for v in tube.data.vertices), default=-0.090) if (tube and tube.data and len(tube.data.vertices)) else -0.090
    off_vec = Vector((0.0, 0.0, z_en + 0.002)) + up_loc * 0.0052
    for i in range(3):
        if (ob := bpy.data.objects.get(f"V7_HoleSmoke_{i}")) is not None:
            ad = getattr(ob, "animation_data", None)
            if ad and ad.action:
                for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
                    if fc.data_path == "location":
                        val = float(off_vec[fc.array_index])
                        for kp in fc.keyframe_points: kp.co.y = kp.handle_left.y = kp.handle_right.y = val
                        fc.update()
            ob.location = off_vec.copy()
        if (mat := bpy.data.materials.get(f"Mat_V7_HoleRibbon_{i}")) is not None and mat.use_nodes:
            for nd in mat.node_tree.nodes:
                if nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and 0.10 <= float(nd.inputs[1].default_value) <= 0.30:
                    nd.inputs[1].default_value = float(nd.inputs[1].default_value) * 0.55
                elif nd.type == "MAP_RANGE" and abs(float(nd.inputs["From Max"].default_value) - 0.07) < 0.01:
                    nd.inputs["To Min"].default_value = 0.15
                elif nd.type == "BSDF_PRINCIPLED" and "Emission Strength" in nd.inputs:
                    nd.inputs["Emission Strength"].default_value = float(nd.inputs["Emission Strength"].default_value) * 0.55


def _polish_binocular_eyes(scene: Any, rig: Any, C: Any, hs_f: int) -> dict[str, int]:
    """Solve exact world-space binocular eye.L/eye.R convergence directly from posed head bone (ZERO walleyed divergence!)."""
    tf, cuts = int(C.TOTAL_FRAMES), [int(x) for x in getattr(C, "HARD_CUT_PRE_FRAMES", ())]
    eye_dps = ('pose.bones["eye.L"].rotation_quaternion', 'pose.bones["eye.R"].rotation_quaternion')
    V7HH.clear_fcurves_from(rig, 1, eye_dps)
    pb_l, pb_r, pb_h = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R"), rig.pose.bones.get("head")
    if pb_l is None or pb_r is None or pb_h is None:
        return {"eye_keys": 0}
    pb_l.rotation_mode = pb_r.rotation_mode = "QUATERNION"
    hero_ks = set(range(125, 241, 12)) | set(range(435, 535, 10)) | set(range(1155, tf + 1, 12))
    cut_ks = {f for c in cuts for f in (max(1, c - 1), c, min(tf, c + 1))}
    kfs = sorted(set(range(1, tf + 1, 60)) | hero_ks | cut_ks | {1, 134, 193, 240, 518, hs_f, min(tf, hs_f + 4), tf})
    prev_q, id_q, solved = {}, Quaternion((1.0, 0.0, 0.0, 0.0)), []
    for fr in kfs:
        pb_l.rotation_quaternion, pb_r.rotation_quaternion = id_q.copy(), id_q.copy()
        scene.frame_set(int(fr)); bpy.context.view_layer.update()
        mw, hm = rig.matrix_world, (rig.matrix_world @ pb_h.matrix).to_3x3()
        head_left, head_up, head_fwd = (hm @ Vector((1, 0, 0))).normalized(), (hm @ Vector((0, 1, 0))).normalized(), (hm @ Vector((0, 0, 1))).normalized()
        if head_fwd.dot((mw @ pb_l.head) - (mw @ pb_h.head)) < 0.0:
            head_fwd, head_left = -head_fwd, -head_left
        tgt_w = ((mw @ pb_h.head) + head_fwd * 1.45 + head_up * 0.05) if fr >= hs_f + 4 else Vector(C.hero_gaze_target_at(float(fr)))
        q_pair = []
        for bn, pb in (("eye.L", pb_l), ("eye.R", pb_r)):
            w_e, m_e = mw @ pb.head, (mw @ pb.matrix).to_3x3()
            d_rest = (m_e @ Vector((0.0, 1.0, 0.0))).normalized()
            d_tgt = _clamp_vec_to_cone((tgt_w - w_e).normalized() if (tgt_w - w_e).length > 1e-4 else head_fwd, head_fwd, head_left, head_up)
            q_loc = (m_e.inverted() @ d_rest.rotation_difference(d_tgt).to_matrix() @ m_e).to_quaternion().normalized()
            if bn in prev_q and prev_q[bn].dot(q_loc) < 0.0: q_loc = -q_loc
            prev_q[bn] = q_loc.copy(); q_pair.append(q_loc)
        solved.append((int(fr), q_pair[0], q_pair[1]))
    for fr, ql, qr in solved:
        pb_l.rotation_quaternion, pb_r.rotation_quaternion = ql, qr
        pb_l.keyframe_insert("rotation_quaternion", frame=fr); pb_r.keyframe_insert("rotation_quaternion", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=eye_dps)
    if cuts: SA.set_fcurve_interp(rig, "CONSTANT", frames=cuts, data_paths=eye_dps)
    return {"eye_keys": len(solved)}


def _polish_jaw_lids_and_blinks(rig: Any, body: Any, C: Any, hs_f: int) -> None:
    """Clamp cartoon jaw openings (<=8.2 deg), relax lids & add crisp synced 3f/5f blinks."""
    tf, f_imp = int(C.TOTAL_FRAMES), min(int(C.TOTAL_FRAMES), int(hs_f) + 3)
    pb_j, bd_j = rig.pose.bones.get("jaw"), rig.data.bones.get("jaw")
    if pb_j is not None and bd_j is not None:
        V7HH.clear_fcurves_from(rig, f_imp, ('pose.bones["jaw"].rotation_quaternion', 'pose.bones["jaw"].rotation_euler'))
        mr_j, pb_j.rotation_mode = bd_j.matrix_local.to_3x3(), "QUATERNION"
        for fr_j, deg in ((max(1, f_imp - 1), 0.0), (min(tf, f_imp + 5), 8.2), (min(tf, f_imp + 20), 6.2), (tf, 5.8)):
            pb_j.rotation_quaternion = (mr_j.inverted() @ Euler((math.radians(deg), 0.0, 0.0), "XYZ").to_matrix() @ mr_j).to_quaternion().normalized()
            pb_j.keyframe_insert("rotation_quaternion", frame=fr_j)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED", data_paths=('pose.bones["jaw"].rotation_quaternion',))
    if body and body.data and body.data.shape_keys:
        kbs = body.data.shape_keys.key_blocks
        for name, val in (("FACS_JawOpen_Gasp", 0.24), ("FACS_EyeWide_L", 0.28), ("FACS_EyeWide_R", 0.28), ("FACS_BrowUp_Inner", 0.62), ("FACS_BrowUp_Outer", 0.48)):
            if (kb := kbs.get(name)) is not None:
                V7HH.clear_fcurves_from(body.data.shape_keys, f_imp, (f'key_blocks["{name}"].value',))
                for fr_s, vv in ((min(tf, f_imp + 4), val), (tf, val * 0.88)):
                    kb.value = float(vv); kb.keyframe_insert("value", frame=fr_s)
        if (kb_blk := kbs.get("FACS_Blink_Both")) is not None:
            for bf in (134, 216, 464, 515, 1174):
                for df, bv in ((-1, 0.0), (0, 0.0), (3, 0.96), (8, 0.0)):
                    kb_blk.value = float(bv); kb_blk.keyframe_insert("value", frame=max(1, min(tf, bf + df)))
        SA.set_fcurve_interp(body.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")


def _polish_headshot_sky_camera(scene: Any, cam: Any, C: Any, hs_f: int) -> dict[str, Any]:
    """Align f1244..1320 camera COAXIALLY with live V7_HeadHole_Axis (ang<=1 deg!) so pure blue sky shines straight through!"""
    tf, f_shot, f_imp = int(C.TOTAL_FRAMES), max(2, int(hs_f)), min(int(C.TOTAL_FRAMES), int(hs_f) + 3)
    ax = bpy.data.objects.get("V7_HeadHole_Axis")
    if cam is None or ax is None:
        return {"polished": False}
    f_pre, use_q = f_shot - 1, (cam.rotation_mode == "QUATERNION")
    scene.frame_set(f_pre); bpy.context.view_layer.update()
    cam.keyframe_insert("location", frame=f_pre); cam.keyframe_insert("rotation_quaternion" if use_q else "rotation_euler", frame=f_pre)
    for dp in ("lens", "dof.focus_distance", "dof.aperture_fstop"): cam.data.keyframe_insert(dp, frame=f_pre)
    V7HH.clear_fcurves_from(cam, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
    V7HH.clear_fcurves_from(cam.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))

    frames = sorted(set(range(f_shot, min(tf, f_imp + 16) + 1)) | set(range(min(tf, f_imp + 18), tf + 1, 6)) | {tf})
    poses = []
    for fr in frames:
        scene.frame_set(fr); bpy.context.view_layer.update()
        poses.append((fr, ax.matrix_world.translation.copy(), (ax.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(), ax.matrix_world @ Vector((0, 0, -0.088))))

    def _shk(fr: int) -> tuple[float, float, float]:
        if fr < f_imp or fr > f_imp + 10 or fr == f_imp + 5: return (0.0, 0.0, 0.0)
        dt = float(fr - f_imp); env = math.exp(-3.4 * (dt / 10.0)) * (1.0 - dt / 10.0)
        return (0.008 * env * math.sin(dt * 2.1 + 0.4), 0.006 * env * math.sin(dt * 2.6 + 1.2), 0.009 * env * math.sin(dt * 2.2))

    dist0, lens_cu, prev_q, prev_e = 0.94, 48.0, None, None
    for fr, p_mid, ax_dir, p_en in poses:
        u = SA.smootherstep(float(f_imp + 4), float(tf), float(fr))
        base_loc = p_mid - ax_dir * (dist0 * (1.0 - 0.05 * u))
        fwd = ((p_mid - Vector((0.0, 0.0, 0.072))) - base_loc).normalized()
        q = fwd.to_track_quat("-Z", "Y")
        sx, sy, sr = _shk(fr)
        loc = base_loc + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy
        if abs(sr) > 1e-6: q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q, cam.location = q.copy(), loc; cam.keyframe_insert("location", frame=fr)
        if use_q:
            cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            eu = q.to_euler(cam.rotation_mode, prev_e) if prev_e is not None else q.to_euler(cam.rotation_mode)
            prev_e, cam.rotation_euler = eu.copy(), eu; cam.keyframe_insert("rotation_euler", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens_cu, 5.6, max(0.25, (loc - p_en).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)

    V7HH.set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), {f_pre})
    V7HH.set_const_fcurves(cam.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), {f_pre})
    if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
    return {"polished": True, "dist_cu": dist0, "lens_cu": lens_cu}


def polish_p25_hero_and_headshot(scene: Any, hero: dict[str, Any], cam: Any, C: Any, hs_f: int) -> dict[str, Any]:
    """Run all S3-25 hero skin, recoil pitch, steeper sky-through-headhole, offset smoke, eye & jaw polishes."""
    rig, body = hero.get("rig"), hero.get("body")
    _polish_skin_anti_waxy(body)
    _polish_recoil_pitch_for_sky_hole(scene, rig, C, hs_f)
    hole_pol = _realign_headhole_steeper_for_sky(scene, rig, body, C, hs_f)
    _polish_forehead_smoke_clear_sky(scene, bpy.data.objects.get("V7_HeadHole_Axis"), hs_f)
    cam_pol = _polish_headshot_sky_camera(scene, cam, C, hs_f)
    _polish_jaw_lids_and_blinks(rig, body, C, hs_f)
    eye_pol = _polish_binocular_eyes(scene, rig, C, hs_f)
    scene.frame_set(1); bpy.context.view_layer.update()
    return {**hole_pol, **cam_pol, **eye_pol}
