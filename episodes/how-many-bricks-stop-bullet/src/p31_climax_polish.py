"""p31_climax_polish.py — S3-31 Hero Elbow-Clearance Arms, Bullet-Cam Crown Margin, Rim Damping & Coaxial Sky Climax (<= 240L)."""
from __future__ import annotations

import math, random
from typing import Any


def p31_hero_arm_pose(rig: Any, fr: int, pq: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Anatomically natural relaxed bent-elbow stance clearing table_top_z by >=6cm + CMU shatter protective flinch."""
    del rig, pq
    t = (float(fr) - 1.0) / 60.0
    ph = math.tau * 0.28 * t
    br = 0.55 * math.sin(ph) - 0.14 * math.sin(2.0 * ph)
    br_r = 0.55 * math.sin(ph + 0.45) - 0.14 * math.sin(2.0 * (ph + 0.45))
    dr = math.sin(ph * 0.52 + 0.6)
    fl = max(0.0, min(1.0, (fr - 108.0) / 14.0 if fr <= 122 else 1.0 - (fr - 122.0) / 54.0)) if 108 <= fr <= 176 else 0.0
    shk = max(0.0, min(1.0, (fr - 1184.0) / 6.0)) if fr >= 1185 else 0.0
    lift_a = 1.4 + 4.5 * fl + 3.0 * shk if fr > 1 else 0.0
    return {
        "upperarm01.L": (8.0 + lift_a + 0.8 * br, 34.0 - 2.5 * fl + 1.0 * br, 3.0 + 0.8 * dr),
        "lowerarm01.L": (0.0 - 16.0 * fl - 10.0 * shk + 1.4 * math.sin(ph * 0.68 + 0.7), 2.0 * fl, -11.0 + 0.8 * dr),
        "lowerarm02.L": (0.0, 5.0 + 2.0 * fl, 0.0),
        "wrist.L": (-2.0, 0.0, 1.5),
        "upperarm01.R": (8.6 + lift_a + 0.75 * br_r, -34.5 + 2.5 * fl - 1.0 * br_r, -3.5 - 0.8 * dr),
        "lowerarm01.R": (2.0 - 15.0 * fl - 9.5 * shk + 1.4 * math.cos(ph * 0.62 + 1.4), -2.0 * fl, 11.5 - 0.8 * dr),
        "lowerarm02.R": (0.0, -5.0 - 2.0 * fl, 0.0),
        "wrist.R": (-2.0, 0.0, -1.5),
    }


def damp_rewind_and_cutaway_rims(C: Any) -> None:
    """Cut L_W4_HeroHairRim during Rewind (f=360..402) & Cutaway (f=560..1065) so zero stray wash hits CMU/bricks."""
    import bpy, studio_animation as SA  # type: ignore[import-not-found]
    hr = bpy.data.objects.get("L_W4_HeroHairRim")
    if hr is None or hr.data is None:
        return
    base_e = float(hr.data.energy)
    for fr, en in (
        (1, base_e), (359, base_e), (360, 7.5), (402, 7.5), (403, base_e),
        (559, base_e), (560, 9.0), (1065, 9.0), (1066, base_e), (int(C.TOTAL_FRAMES), base_e),
    ):
        hr.data.energy = float(en); hr.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(hr.data, "CONSTANT", data_paths=("energy",))


def polish_bullet_cam_crown_margin(scene: Any, cam: Any, C: Any) -> None:
    """Widen Bullet-Cam arrival pitch slightly (f=28..106 & f=536..559) so hero crown stays NDC Y <= 0.80."""
    import bpy, studio_animation as SA  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]
    if cam is None or cam.data is None:
        return
    for f0, f1, pitch_deg, lens_end in ((28, 106, 3.6, 27.2), (536, 559, 4.0, 27.0)):
        prev_q = None
        for fr in range(f0, f1 + 1):
            scene.frame_set(fr); bpy.context.view_layer.update()
            u = C._ss(float(f0), float(f0 + 18), float(fr))
            q0 = cam.rotation_quaternion.copy() if cam.rotation_mode == "QUATERNION" else cam.rotation_euler.to_quaternion()
            q = (Matrix.Rotation(math.radians(pitch_deg * u), 3, (q0 @ Vector((1.0, 0.0, 0.0))).normalized()).to_quaternion() @ q0).normalized()
            if prev_q is not None and q.dot(prev_q) < 0.0:
                q = -q
            prev_q = q.copy()
            if cam.rotation_mode == "QUATERNION":
                cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
            else:
                cam.rotation_euler = q.to_euler(cam.rotation_mode); cam.keyframe_insert("rotation_euler", frame=fr)
            cam.data.lens = C._lerp(float(cam.data.lens), lens_end, u); cam.data.keyframe_insert("lens", frame=fr)
    SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))


def _set_bone_q_local(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    from mathutils import Euler  # type: ignore[import-not-found]
    if bn not in rig.pose.bones or bn not in rig.data.bones:
        return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _refine_climax_recoil(scene: Any, rig: Any, f_imp: int, tf: int) -> None:
    """Keep crisp centered straight-back climax recoil while cutting excess pitch-back ~14 deg for coaxial sky-through-hole."""
    import bpy, studio_animation as SA, studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    scene.frame_set(max(1, f_imp - 1)); bpy.context.view_layer.update()
    rec_bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04", "jaw", "eye.L", "eye.R", "orbicularis03.L", "orbicularis03.R")
    V7HH.clear_fcurves_from(rig, f_imp, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in rec_bns))
    pq: dict[str, Any] = {}
    for bn in rec_bns:
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode = "QUATERNION"; pq[bn] = pb.rotation_quaternion.copy().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=max(1, f_imp - 1))
    f_set0 = min(tf, f_imp + 20); span_s = max(1, tf - f_set0)
    whip_pts = [
        (min(tf, f_imp + 2), -3.8, -1.6, -1.2, 8.6, 0.0, 0.0, 0.0), (min(tf, f_imp + 5), -6.2, -2.5, -2.0, 11.4, 0.0, 0.0, 0.0),
        (min(tf, f_imp + 11), -3.8, -1.6, -1.2, 9.8, 0.0, 0.0, 0.0), (min(tf, f_imp + 17), -4.4, -1.8, -1.4, 10.2, 0.0, 0.0, 0.0),
    ]
    for fr in sorted(set(range(f_set0, tf + 1, 6)) | {tf}):
        u, dt = (fr - f_set0) / float(span_s), (fr - f_imp) / 60.0; env = math.exp(-1.15 * u)
        whip_pts.append((
            fr, -4.2 + 1.0 * u + (0.45 * math.sin(dt * 15.0) + 0.25 * math.cos(dt * 9.0)) * (0.45 + 0.55 * env),
            -1.7 + 0.4 * u + 0.20 * math.sin(dt * 11.0), -1.3 + 0.3 * u + 0.20 * math.sin(dt * 4.5),
            9.6 - 0.8 * u + 0.55 * math.sin(dt * 13.0), 0.35 * math.sin(dt * 10.5 + 0.5) * (0.4 + 0.6 * env),
            0.35 * math.cos(dt * 7.5 + 0.3) * (0.4 + 0.6 * env), 1.8 * math.sin(dt * 5.0),
        ))
    seen: set[int] = set()
    for fr, h_rx, n_rx, s_rx, j_rx, h_ry, h_rz, ey_d in whip_pts:
        if fr in seen:
            continue
        seen.add(fr)
        for bn, rx, ry, rz in (
            ("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.3, h_rz * 0.3), ("neck02", n_rx * 0.4, 0.0, 0.0),
            ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0),
            ("jaw", min(12.0, max(0.0, j_rx)), 0.0, 0.0), ("eye.L", -1.2 + 0.5 * math.sin(fr * 0.25), 0.0, ey_d - 0.5),
            ("eye.R", -1.2 + 0.5 * math.sin(fr * 0.25), 0.0, ey_d + 0.5),
            ("orbicularis03.L", -3.4 + 0.6 * math.sin(fr * 0.32), 0.0, 0.0), ("orbicularis03.R", -3.4 + 0.6 * math.sin(fr * 0.32), 0.0, 0.0),
        ):
            _set_bone_q_local(rig, bn, rx, ry, rz, fr, pq)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")


def _tilt_axis_and_rebuild_tube_smoke(scene: Any, col: Any, rig: Any, body: Any, ax: Any, f_shot: int, f_imp: int, tf: int) -> None:
    """Pivot V7_HeadHole_Axis +13.5 deg upward around p_entry so sky shines dead-center through tunnel on f=1190 & f=1254."""
    import bpy, studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    from mathutils import Matrix, Vector  # type: ignore[import-not-found]
    if ax is None or rig is None or "head" not in rig.pose.bones:
        return
    scene.frame_set(f_shot); bpy.context.view_layer.update()
    mw = ax.matrix_world.copy(); t_old = (mw.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
    tube = bpy.data.objects.get("V7_HeadHole_Tube")
    zs = [float(v.co.z) for v in tube.data.vertices] if (tube and tube.data and len(tube.data.vertices)) else [-0.090, 0.090]
    p_en0 = mw @ Vector((0.0, 0.0, min(zs)))
    t_new = (Matrix.Rotation(math.radians(13.5), 4, t_old.cross(Vector((0.0, 0.0, 1.0))).normalized()).to_3x3() @ t_old).normalized()
    eb = body.evaluated_get(bpy.context.evaluated_depsgraph_get()) if body is not None else None
    p_en, p_ex, n_en, n_ex = p_en0.copy(), p_en0 + t_new * 0.185, -t_new.copy(), t_new.copy()
    if eb is not None:
        inv = eb.matrix_world.inverted()
        df, db = (inv.to_3x3() @ t_new).normalized(), (inv.to_3x3() @ (-t_new)).normalized()
        ok1, l1, n1, _ = eb.ray_cast(inv @ (p_en0 - t_new * 0.30), df)
        ok2, l2, n2, _ = eb.ray_cast(inv @ (p_en0 + t_new * 0.45), db)
        if ok1 and ok2 and 0.130 <= ((w2 := eb.matrix_world @ l2) - (w1 := eb.matrix_world @ l1)).length <= 0.240:
            p_en, p_ex, n_en, n_ex = w1, w2, (eb.matrix_world.to_3x3() @ n1).normalized(), (eb.matrix_world.to_3x3() @ n2).normalized()
    wmat = Matrix.Translation(0.5 * (p_en + p_ex)) @ t_new.to_track_quat("Z", "Y").to_matrix().to_4x4()
    hb = rig.pose.bones["head"]
    ax.matrix_parent_inverse = (rig.matrix_world @ hb.matrix @ Matrix.Translation((0.0, hb.length, 0.0))).inverted() @ wmat
    ax.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
    iax = wmat.inverted(); z_en_c, z_ex_c = float((iax @ p_en).z), float((iax @ p_ex).z)
    nel, nxl = (iax.to_3x3() @ n_en).normalized(), (iax.to_3x3() @ n_ex).normalized()
    z_en_r, z_ex_r, segs = [], [], 64
    for i in range(segs):
        ca, sa = math.cos(math.tau * i / segs), math.sin(math.tau * i / segs)
        ze = z_en_c - ((nel.x * ca + nel.y * sa) * 0.0092) / (nel.z if abs(nel.z) > 0.25 else -1.0)
        zx = z_ex_c - ((nxl.x * ca + nxl.y * sa) * 0.0118) / (nxl.z if abs(nxl.z) > 0.25 else 1.0)
        if eb is not None:
            ok_e, le, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0092 * ca, 0.0092 * sa, z_en_c - 0.12))), df)
            if ok_e and abs((zr := float((iax @ (eb.matrix_world @ le)).z)) - z_en_c) < 0.018:
                ze = zr
            ok_x, lx, _, _ = eb.ray_cast(inv @ (wmat @ Vector((0.0118 * ca, 0.0118 * sa, z_ex_c + 0.12))), db)
            if ok_x and abs((zr2 := float((iax @ (eb.matrix_world @ lx)).z)) - z_ex_c) < 0.020:
                zx = zr2
        z_en_r.append(ze); z_ex_r.append(zx)
    V7HH.build_headhole_tube(col, ax, {"z_entry": z_en_c, "z_exit": z_ex_c, "z_en_ring": z_en_r, "z_ex_ring": z_ex_r}, f_imp, tf + 5)
    V7HH.rebuild_anchored_hole_smoke(col, ax, f_imp, tf)


def _rebuild_molten_micro_sparks(col: Any, p_en: Any, p_ex: Any, t_dir: Any, f_imp: int, tf: int) -> None:
    """Restore 18 crisp glowing molten-amber micro-sparks (rad 1.0-2.2mm, Emission 18) radiating from forehead entry/exit."""
    import bmesh, bpy, studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
    sm = bpy.data.materials.get("Mat_V7_HeadImpactSpark") or bpy.data.materials.new("Mat_V7_HeadImpactSpark")
    sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
    out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.36, 0.015, 1.0), 18.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    rng = random.Random(31188)
    b1 = t_dir.cross(Vector((0.0, 0.0, 1.0)) if abs(t_dir.z) < 0.9 else Vector((1.0, 0.0, 0.0))).normalized()
    b2 = t_dir.cross(b1).normalized()
    for i in range(18):
        nm = f"V7_HeadSpark_{i:02d}"
        if (old := bpy.data.objects.get(nm)) is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.0010, 0.0022))
        for v in bm.verts:
            v.co.z *= 2.4
        me = bpy.data.meshes.new(f"Mesh_{nm}"); me.materials.append(sm); bm.to_mesh(me); bm.free()
        for p in me.polygons:
            p.use_smooth = True
        sp = bpy.data.objects.new(nm, me); sp.visible_shadow = False; sp.rotation_mode = "QUATERNION"; col.objects.link(sp)
        is_exit = (i >= 12)
        ang = (math.tau * (i % 12) / 12.0) + rng.uniform(-0.22, 0.22)
        cone = math.radians(rng.uniform(32.0, 68.0) if not is_exit else rng.uniform(36.0, 58.0))
        rad_v = (b1 * math.cos(ang) + b2 * math.sin(ang)).normalized()
        vel = ((-t_dir if not is_exit else t_dir) * math.cos(cone) + rad_v * math.sin(cone)).normalized() * (rng.uniform(0.45, 1.30) if not is_exit else rng.uniform(1.6, 2.8))
        orig = ((p_en - t_dir * 0.005) if not is_exit else (p_ex + t_dir * 0.012)) + rad_v * rng.uniform(0.002, 0.006)
        f0, life = min(tf, f_imp + (0 if not is_exit else 2)), (rng.randint(7, 10) if not is_exit else rng.randint(6, 9))
        f1 = min(tf + 1, f0 + life); V7HH.key_vis_const(sp, f0, f1)
        for fr in range(f0, min(tf, f1 - 1) + 1):
            dt = (fr - f0) / 60.0
            sp.location = orig + vel * (dt * (1.0 - 0.25 * min(1.0, dt * 4.0))) + Vector((0.0, 0.0, -3.5 * dt * dt))
            sp.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vel.normalized())
            sc = max(0.35, 1.0 - 0.55 * ((fr - f0) / float(life))); sp.scale = (sc, sc, sc)
            sp.keyframe_insert("location", frame=fr); sp.keyframe_insert("rotation_quaternion", frame=fr); sp.keyframe_insert("scale", frame=fr)


def polish_p31_climax(scene: Any, col: Any, cam: Any, hero: dict[str, Any], C: Any) -> dict[str, Any]:
    """Coaxial sky-through-hole climax camera, collinear f=1182 bullet, <=11W flash & 18 molten-amber sparks."""
    import bpy, studio_v7_headhole as V7HH  # type: ignore[import-not-found]
    from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
    f_shot, f_imp, tf = int(C.EV["headshot_fire"]), int(C.EV["headshot_fire"]) + 3, int(C.TOTAL_FRAMES)
    rig, body = hero.get("rig"), hero.get("body")
    _refine_climax_recoil(scene, rig, f_imp, tf)
    ax = bpy.data.objects.get("V7_HeadHole_Axis")
    _tilt_axis_and_rebuild_tube_smoke(scene, col, rig, body, ax, f_shot, f_imp, tf)

    def _eval_hole(fr: int) -> tuple[Vector, Vector, Vector, Vector]:
        scene.frame_set(fr); bpy.context.view_layer.update()
        mw = ax.matrix_world; td = (mw.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        tube = bpy.data.objects.get("V7_HeadHole_Tube")
        zs = [float(v.co.z) for v in tube.data.vertices] if (tube and tube.data and len(tube.data.vertices)) else [-0.090, 0.090]
        return mw @ Vector((0.0, 0.0, min(zs))), mw @ Vector((0.0, 0.0, max(zs))), mw.translation.copy(), td

    # 1. Coaxial sky-through-hole climax camera (0 deg sightline straight into blue sky + 3-brick stack in lower FG!)
    f_pre = f_shot - 1
    V7HH.clear_fcurves_from(cam, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
    V7HH.clear_fcurves_from(cam.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
    use_q, prev_q = (cam.rotation_mode == "QUATERNION"), None
    kfs = sorted(set(range(f_shot, min(tf, f_imp + 16) + 1)) | set(range(f_imp + 18, tf + 1, 4)) | {tf})
    for fr in kfs:
        p_e, _p_x, _mid, td = _eval_hole(fr)
        u = C._ss(float(f_shot), float(f_imp + 30), float(fr))
        loc = p_e - td * C._lerp(1.50, 1.42, u)
        tgt = Vector((0.0, 0.88, C._lerp(1.41, 1.43, u)))
        fwd = (tgt - loc).normalized(); q = fwd.to_track_quat("-Z", "Y")
        if f_imp <= fr <= f_imp + 12:
            dt = float(fr - f_imp); uu = dt / 12.0; env = math.exp(-3.1 * uu) * (1.0 - uu)
            sx, sy, sz = 0.006 * env * math.sin(dt * 1.95 + 0.4), 0.005 * env * math.sin(dt * 2.55 + 1.3), -0.005 * env * math.sin(dt * 1.45)
            loc = loc + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy + fwd * sz
            q = (Matrix.Rotation(0.008 * env * math.sin(dt * 2.2), 3, fwd).to_quaternion() @ q).normalized()
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q = q.copy(); cam.location = loc; cam.keyframe_insert("location", frame=fr)
        if use_q:
            cam.rotation_quaternion = q; cam.keyframe_insert("rotation_quaternion", frame=fr)
        else:
            cam.rotation_euler = q.to_euler(cam.rotation_mode); cam.keyframe_insert("rotation_euler", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = C._lerp(37.5, 41.0, u), 5.6, max(0.20, (loc - p_e).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"):
            cam.data.keyframe_insert(dp, frame=fr)
    V7HH.set_const_fcurves(cam, ("location", "rotation_euler", "rotation_quaternion"), {f_pre})
    V7HH.set_const_fcurves(cam.data, ("lens", "dof.aperture_fstop", "dof.focus_distance"), {f_pre})

    # 2. Collinear f=1182..1185 incoming bullet strictly along tilted forehead tunnel axis (zero hovering above crown!)
    p_en, p_ex, mid, t_dir = _eval_hole(f_imp)
    if (hbul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        V7HH.clear_fcurves_from(hbul, 1, ("location", "rotation_quaternion", "rotation_euler"))
        q_bul = Vector((0.0, 1.0, 0.0)).rotation_difference(t_dir); hbul.rotation_mode = "QUATERNION"
        for k_i, (fr, pos) in enumerate((
            (f_shot, p_en - t_dir * 0.22), (f_shot + 1, p_en - t_dir * 0.13), (f_shot + 2, p_en - t_dir * 0.045),
            (f_imp, p_en + t_dir * 0.012), (f_imp + 1, mid), (f_imp + 2, p_ex + t_dir * 0.032),
            (f_imp + 4, p_ex + t_dir * 0.24), (f_imp + 7, p_ex + t_dir * 0.68), (f_imp + 11, p_ex + t_dir * 1.65),
        )):
            hbul.location = pos; hbul.rotation_quaternion = q_bul @ Euler((0.0, k_i * 1.85, 0.0), "XYZ").to_quaternion()
            hbul.keyframe_insert("location", frame=min(tf, fr)); hbul.keyframe_insert("rotation_quaternion", frame=min(tf, fr))

    # 3. Preserve clamped <=11W flash, light-linked bullet rim & 18 molten-amber Emission-18 micro-sparks!
    if (fl_o := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and fl_o.data:
        fl_o.data.color = (1.0, 0.56, 0.16); V7HH.clear_fcurves_from(fl_o.data, 1, ("energy",))
        for fr_l, en_l in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 11.0), (f_imp + 1, 6.0), (f_imp + 3, 1.8), (f_imp + 5, 0.0)):
            fl_o.data.energy = en_l; fl_o.data.keyframe_insert("energy", frame=max(1, min(tf, fr_l)))
        V7HH.set_const_fcurves(fl_o.data, ("energy",), {1})
    if (br_o := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and br_o.data:
        br_o.data.energy = 1.2
        if (hbul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and hasattr(br_o, "light_linking"):
            ll_hb = bpy.data.collections.get("LL_P31_HeadBulletOnly") or bpy.data.collections.new("LL_P31_HeadBulletOnly")
            if hbul.name not in ll_hb.objects:
                ll_hb.objects.link(hbul)
            br_o.light_linking.receiver_collection = ll_hb
    _rebuild_molten_micro_sparks(col, p_en, p_ex, t_dir, f_imp, tf)
    return {"p_entry": tuple(round(v, 4) for v in p_en), "t_dir": tuple(round(v, 4) for v in t_dir)}
