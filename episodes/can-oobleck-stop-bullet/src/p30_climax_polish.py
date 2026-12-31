"""p30_climax_polish.py — Hair Opacity/Flash Exclusion, Coaxial See-Through `ched` & Protruding Bronze Bullet (<= 195L)."""
from __future__ import annotations

import math
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA  # type: ignore[import-not-found]
import studio_v7_headhole as V7HH  # type: ignore[import-not-found]


def _set_bone_xyz(rig: Any, bn: str, rx: float, ry: float, rz: float, fr: int, pq: dict[str, Any]) -> None:
    if bn not in rig.pose.bones or bn not in rig.data.bones:
        return
    pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0:
        q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def refine_copper_bullet_and_embedded_reveal(col: Any, gun: dict[str, Any], C: Any) -> None:
    """Enrich copper bronze depth for cutaway + tilt protruding embedded bullet (+18deg) with dedicated glint on f1143..1344."""
    bullet = gun.get("bullet")
    if bullet is None:
        return
    for sl in getattr(bullet, "material_slots", ()):
        if (m := sl.material) and m.use_nodes and "bulletcopper" in m.name.lower():
            for n in m.node_tree.nodes:
                if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and n.blend_type == "MIX":
                    n.inputs[6].default_value = (0.92, 0.45, 0.12, 1.0)
                    n.inputs[7].default_value = (0.46, 0.20, 0.055, 1.0)
                elif n.type == "BSDF_PRINCIPLED":
                    if "Roughness" in n.inputs and not n.inputs["Roughness"].is_linked:
                        n.inputs["Roughness"].default_value = 0.15
                    if "Anisotropic" in n.inputs:
                        n.inputs["Anisotropic"].default_value = 0.56

    # Keep stopped mushroomed slug HORIZONTAL along +Y (exact axis match to f=1142 cutaway!) protruding from front -Y face!
    tf = int(C.TOTAL_FRAMES)
    q_rest = Euler((0.0, 0.0, 0.0), "XYZ").to_quaternion().normalized()
    V7HH.clear_fcurves_from(bullet, 1143, ("rotation_quaternion",))
    for fr in (1143, 1271, 1272, tf):
        bullet.rotation_quaternion = q_rest
        bullet.keyframe_insert("rotation_quaternion", frame=fr)
    V7HH.set_const_fcurves(bullet, ("location", "rotation_quaternion", "scale"), {1142})

    # Dedicated bullet-only warm specular highlight illuminating horizontal protruding copper slug on f=1143..1344!
    if (old := bpy.data.objects.get("L_P30_EmbeddedBulletGlint")) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new("L_P30_EmbeddedBulletGlint_Data", type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.16, 0.09, 0.0
    for k, v in (("use_temperature", True), ("temperature", 3200.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(48.0)), ("diffuse_factor", 0.40), ("specular_factor", 2.00)):
        if hasattr(ld, k):
            setattr(ld, k, v)
    lo = bpy.data.objects.new("L_P30_EmbeddedBulletGlint", ld)
    eb = Vector(C.EMBEDDED_BULLET_POS)
    lo.location = eb + Vector((-0.12, -0.18, 0.16))
    lo.rotation_euler = (eb - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = True
    if hasattr(lo, "visible_volume_scatter"):
        lo.visible_volume_scatter = False
    ll_b = next((c for c in bpy.data.collections if "bulletonly" in c.name.lower()), None)
    if ll_b is not None and hasattr(lo, "light_linking"):
        lo.light_linking.receiver_collection = ll_b
    col.objects.link(lo)
    for fr, en in ((1, 0.0), (1142, 0.0), (1143, 4.2), (tf, 4.2)):
        ld.energy = en; ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    SA.keyframe_visibility(lo, [(1143, tf)], total_frames=tf)


def refine_hair_and_headshot_flash(hero: dict[str, Any], C: Any) -> None:
    """Restore rich espresso hair crown sheen + 10:30 EyeCatchlight + balanced hero key & exclude hair from impact flash."""
    for hk, tip_max in (("hair", 0.28), ("babyhair", 0.52)):
        if (hob := hero.get(hk)) is None or not getattr(hob, "data", None):
            continue
        for hmat in {m for m in (hob.data.materials or ()) if m and m.use_nodes and m.node_tree}:
            for nd in hmat.node_tree.nodes:
                if nd.type == "BSDF_HAIR_PRINCIPLED":
                    for k, v in (("Radial Roughness", 0.38), ("Reflection", 0.88), ("Secondary Reflection", 0.82), ("Transmission", 0.24), ("Random Roughness", 0.38), ("Random Color", 0.24), ("Coat", 0.0)):
                        if (sk := nd.inputs.get(k)) is not None and not sk.is_linked:
                            sk.default_value = v
                elif nd.name == "V5_Hair_MelMR":
                    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.72, 0.80
                elif nd.name == "V5_Hair_RghMR":
                    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = 0.30, 0.38
                elif nd.name == "V5_Hair_TipF":
                    nd.inputs["To Max"].default_value = float(tip_max)
                elif nd.name == "V5_Hair_DiffMix":
                    nd.inputs[0].default_value = 0.04
                elif nd.name == "V5_Hair_Diff":
                    nd.inputs["Color"].default_value = (0.018, 0.011, 0.007, 1.0)

    # Espresso crown rim sheen separating hair clearly from back lab wall (zero pitch-black hair silhouette!)
    if (hr := bpy.data.objects.get("L_W4_HeroHairRim")) is not None and hr.data:
        hr.data.energy = 24.0
        if hasattr(hr.data, "specular_factor"):
            hr.data.specular_factor = 1.10
        if hasattr(hr.data, "diffuse_factor"):
            hr.data.diffuse_factor = 0.35

    # Tone down overexposed frontal hero key on Beat 2 & Beat 6 (keep Act-1 & Rewind 100% untouched!)
    tf = int(C.TOTAL_FRAMES)
    if (hbk := bpy.data.objects.get("L_W4_HeroBaseKey")) is not None and hbk.data:
        base_e = float(hbk.data.energy)
        for fr_k, mult in ((1, 1.0), (182, 1.0), (183, 0.52), (376, 0.52), (377, 1.0), (1142, 1.0), (1143, 0.72), (tf, 0.72)):
            hbk.data.energy = base_e * mult; hbk.data.keyframe_insert("energy", frame=fr_k)
        SA.set_fcurve_interp(hbk.data, "CONSTANT", data_paths=("energy",))

    # Tune 10:30 Eyes-Only catchlight height & intensity so iris glint reads crisply even when looking slightly down
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None and cl.data:
        cl.location = Vector((-0.09, -0.02, 1.78))
        cl.rotation_euler = (Vector(C.HERO_EYES_WORLD) - cl.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        cl.data.size, cl.data.energy = 0.032, 140.0
        cl.visible_glossy = True

    f_imp = min(tf, int(C.EV["headshot_fire"]) + 3)
    if (fl := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and fl.data:
        fl.data.color = (1.0, 0.62, 0.20)
        fl.data.shadow_soft_size = 0.028
        V7HH.clear_fcurves_from(fl.data, 1, ("energy",))
        for fr_l, e_l in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 4.5), (f_imp + 1, 2.4), (f_imp + 3, 0.8), (f_imp + 5, 0.0)):
            fl.data.energy = e_l; fl.data.keyframe_insert("energy", frame=max(1, min(tf, fr_l)))
        V7HH.set_const_fcurves(fl.data, ("energy",), {1})
        ll_f = bpy.data.collections.get("LL_P30_HeadFlashNoHair") or bpy.data.collections.new("LL_P30_HeadFlashNoHair")
        for o in list(ll_f.objects):
            ll_f.objects.unlink(o)
        for nm in ("Hero_Driver_Body", "V6_Headshot_Bullet", "V7_HeadHole_Tube"):
            if (ob := bpy.data.objects.get(nm)) is not None and ob.name not in ll_f.objects:
                ll_f.objects.link(ob)
        if hasattr(fl, "light_linking"):
            fl.light_linking.receiver_collection = ll_f


def refine_coaxial_ched_and_recoil(scene: Any, col: Any, hero: dict[str, Any], cam_obj: Any, C: Any) -> dict[str, Any]:
    """Align `ched` bore & incoming `V6_Headshot_Bullet` strictly collinear (<0.1mm) to dead-center forehead with motion blur!"""
    rig, body = hero.get("rig"), hero.get("body")
    f_shot, tf = int(C.EV["headshot_fire"]), int(C.TOTAL_FRAMES)
    f_imp = min(tf, f_shot + 3)
    if rig is None or cam_obj is None:
        return {}

    rec_bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04", "jaw", "eye.L", "eye.R", "orbicularis03.L", "orbicularis03.R")
    V7HH.clear_fcurves_from(rig, f_imp, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in rec_bns))
    scene.frame_set(max(1, f_imp - 1)); bpy.context.view_layer.update()
    pq: dict[str, Any] = {}
    for bn in rec_bns:
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode = "QUATERNION"; pq[bn] = pb.rotation_quaternion.copy().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=max(1, f_imp - 1))

    fps, f_set0 = float(C.FPS), min(tf, f_imp + 18); span_s = max(1, tf - f_set0)
    whip_pts = [
        (min(tf, f_imp + 2), -6.5, -2.2, -1.4, 8.2, 0.0, 0.0, 0.0),
        (min(tf, f_imp + 5), -11.2, -3.5, -2.3, 11.4, 0.0, 0.0, 0.0),
        (min(tf, f_imp + 11), -5.2, -1.8, -1.3, 9.4, 0.0, 0.0, 0.0),
    ]
    for fr in sorted(set(range(f_set0, tf + 1, 6)) | {tf}):
        u, dt = (fr - f_set0) / float(span_s), (fr - f_imp) / fps; env = math.exp(-1.2 * u)
        whip_pts.append((
            fr,
            -4.6 + 0.8 * u + (0.45 * math.sin(dt * 15.0) + 0.25 * math.cos(dt * 9.0)) * (0.35 + 0.65 * env),
            -1.7 + 0.3 * u + 0.18 * math.sin(dt * 11.5), -1.2 + 0.2 * u + 0.15 * math.sin(dt * 4.5),
            9.5 - 0.8 * u + 0.55 * math.sin(dt * 13.0),
            0.35 * math.sin(dt * 10.5 + 0.6) * (0.35 + 0.65 * env),
            0.32 * math.cos(dt * 7.5 + 0.3) * (0.40 + 0.60 * env), 1.6 * math.sin(dt * 5.0),
        ))
    seen: set[int] = set()
    for fr, h_rx, n_rx, s_rx, j_rx, h_ry, h_rz, ey_d in whip_pts:
        if fr in seen:
            continue
        seen.add(fr)
        for bn, rx, ry, rz in (
            ("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.3, h_rz * 0.3), ("neck02", n_rx * 0.4, 0.0, 0.0),
            ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0),
            ("jaw", min(12.0, max(0.0, j_rx)), 0.0, 0.0),
            ("eye.L", -1.2 + 0.5 * math.sin(fr * 0.24), 0.0, ey_d - 0.5), ("eye.R", -1.2 + 0.5 * math.sin(fr * 0.24), 0.0, ey_d + 0.5),
            ("orbicularis03.L", -3.4 + 0.6 * math.sin(fr * 0.30), 0.0, 0.0), ("orbicularis03.R", -3.4 + 0.6 * math.sin(fr * 0.30), 0.0, 0.0),
        ):
            _set_bone_xyz(rig, bn, rx, ry, rz, fr, pq)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")

    # 2. Align V7_HeadHole_Axis coaxially at f_shot (1272) so incoming bullet flies straight at DEAD-CENTER forehead (NEVER over left eye!)
    ax = bpy.data.objects.get("V7_HeadHole_Axis")
    hb = rig.pose.bones.get("head")
    if ax is None or hb is None or body is None:
        return {}
    scene.frame_set(f_shot); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    cam_pos = cam_obj.matrix_world.translation.copy()
    cam_right = (cam_obj.matrix_world.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    mw = rig.matrix_world
    fore_pt = mw @ hb.head.lerp(hb.tail, 0.56)
    hm = (mw @ hb.matrix).to_3x3()
    face_fwd = (hm @ Vector((0, 0, 1))).normalized()
    if (el := rig.pose.bones.get("eye.L")) is not None and face_fwd.dot((mw @ el.head) - (mw @ hb.head)) < 0.0:
        face_fwd = -face_fwd
    ray_tgt = fore_pt + face_fwd * 0.072
    # +0.052 Z pre-compensation cancels ~5deg backward recoil pitch at f=1310 while keeping f=1272 bullet dead-center forehead!
    t_dir = ((ray_tgt - cam_pos).normalized() + cam_right * 0.016 + Vector((0.0, 0.0, +0.052))).normalized()
    eb = body.evaluated_get(deps)
    inv = eb.matrix_world.inverted()
    df, db = (inv.to_3x3() @ t_dir).normalized(), (inv.to_3x3() @ (-t_dir)).normalized()
    ok1, l1, n1, _ = eb.ray_cast(inv @ (ray_tgt - t_dir * 0.45), df)
    ok2, l2, n2, _ = eb.ray_cast(inv @ (ray_tgt + t_dir * 0.45), db)
    if not (ok1 and ok2):
        return {}
    p_en, p_ex = eb.matrix_world @ l1, eb.matrix_world @ l2
    n_en, n_ex = (eb.matrix_world.to_3x3() @ n1).normalized(), (eb.matrix_world.to_3x3() @ n2).normalized()
    mid = 0.5 * (p_en + p_ex)
    wmat = Matrix.Translation(mid) @ t_dir.to_track_quat("Z", "Y").to_matrix().to_4x4()
    ax.matrix_parent_inverse = (mw @ hb.matrix @ Matrix.Translation((0.0, hb.length, 0.0))).inverted() @ wmat
    ax.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()

    iax = wmat.inverted(); z_en_c, z_ex_c = float((iax @ p_en).z), float((iax @ p_ex).z)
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
    info_c = {"z_entry": z_en_c, "z_exit": z_ex_c, "z_en_ring": z_en_r, "z_ex_ring": z_ex_r}
    tb = V7HH.build_headhole_tube(col, ax, info_c, f_imp, tf)
    V7HH.clear_fcurves_from(tb, 1, ("hide_render", "hide_viewport")); V7HH.key_vis_const(tb, f_imp, tf + 5)

    ribbons = V7HH.rebuild_anchored_hole_smoke(col, ax, f_imp, tf)
    up_loc = (ax.matrix_world.to_3x3().inverted() @ Vector((0.0, 0.0, 1.0))).normalized()
    for rb in ribbons:
        ad_r = getattr(rb, "animation_data", None)
        if ad_r and ad_r.action:
            for fc in SA.iter_action_fcurves(ad_r.action, getattr(ad_r, "action_slot", None)):
                if fc.data_path == "location":
                    shift = float(up_loc[fc.array_index]) * 0.0058 + (0.0 if fc.array_index != 2 else -0.0020)
                    for kp in fc.keyframe_points:
                        kp.co.y += shift; kp.handle_left.y += shift; kp.handle_right.y += shift
                    fc.update()

    # Keep V6_Headshot_Bullet strictly collinear (<0.1mm) to V7_HeadHole_Axis + ENABLE natural ballistic motion blur!
    if (hbul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        if hasattr(hbul, "cycles"):
            hbul.cycles.use_motion_blur = True
        scene.frame_set(f_shot); bpy.context.view_layer.update()
        p_en_s = ax.matrix_world @ Vector((0.0, 0.0, z_en_c))
        p_ex_s = ax.matrix_world @ Vector((0.0, 0.0, z_ex_c))
        t_s = (p_ex_s - p_en_s).normalized()
        rot_q = Vector((0.0, 1.0, 0.0)).rotation_difference(t_s)
        V7HH.clear_fcurves_from(hbul, 1, ("location", "rotation_quaternion"))
        for k_i, (fr, pos) in enumerate((
            (f_shot - 1, p_en_s - t_s * 0.86), (f_shot, p_en_s - t_s * 0.48), (f_shot + 1, p_en_s - t_s * 0.14), (f_shot + 2, p_en_s - t_s * 0.025),
            (f_imp, p_en_s + t_s * 0.035), (f_imp + 1, 0.5 * (p_en_s + p_ex_s)), (f_imp + 2, p_ex_s + t_s * 0.030),
            (f_imp + 3, p_ex_s + t_s * 0.16), (f_imp + 5, p_ex_s + t_s * 0.42), (f_imp + 8, p_ex_s + t_s * 0.95), (f_imp + 12, p_ex_s + t_s * 2.10),
        )):
            hbul.location = pos; hbul.rotation_quaternion = rot_q @ Euler((0.0, k_i * 1.85, 0.0), "XYZ").to_quaternion()
            hbul.keyframe_insert("location", frame=int(fr)); hbul.keyframe_insert("rotation_quaternion", frame=int(fr))
        SA.set_fcurve_interp(hbul, "LINEAR", data_paths=("location",))
    return {"coax_thickness_mm": round((p_ex - p_en).length * 1000.0, 2), "ribbons": len(ribbons)}
