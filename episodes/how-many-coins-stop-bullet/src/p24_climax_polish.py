"""p24_climax_polish.py — S3-24 Surgical Polish: Rear-3/4 Bullet-Cam, Actor Hide, Dark-Slate Shirt/Cuff, Climax Light & See-Through Ched (<= 280L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

if str(_SRC := Path(__file__).resolve().parents[3] / "src") not in sys.path:
    sys.path.insert(0, str(_SRC))

import bmesh, bpy  # type: ignore[import-not-found]
import numpy as np  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import p24_coins_geometry as GEO  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_bullet_cinema as SBC  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402


def _clear_fcs_range(id_block: Any, f0: int, f1: int, data_paths: tuple[str, ...] | None = None) -> None:
    ad = getattr(id_block, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in V7HH._iter_fcs(ad.action, getattr(ad, "action_slot", None)):
        if data_paths is None or fc.data_path in data_paths:
            for kp in reversed(list(fc.keyframe_points)):
                if float(f0) - 0.1 <= kp.co.x <= float(f1) + 0.1:
                    fc.keyframe_points.remove(kp)
            fc.update()


def polish_hero_shirt_cuff_skin_and_eyes(hero: dict[str, Any], rig: Any) -> None:
    """Dark-slate woven shirt (0.055,0.068,0.088), snug wrist cuff, smooth skin (R=0.48) & velvet black pupils!"""
    body, shirt, eyes = hero.get("body"), hero.get("shirt"), hero.get("eyes")

    # 1. Dark-slate woven cotton shirt (Rough=0.85, Sheen=0.42, rich dark slate albedo & inner backfacing)
    if shirt and shirt.data and len(shirt.data.materials) and (smat := shirt.data.materials[0]) and smat.use_nodes:
        nt = smat.node_tree
        for nd in nt.nodes:
            if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA":
                if nd.name == "V5_Cloth_SheenTint":
                    nd.inputs[6].default_value = (0.14, 0.17, 0.22, 1.0)
                elif nd.blend_type == "MIX" and nd.inputs[0].is_linked and nd.inputs[0].links[0].from_socket.name == "Backfacing":
                    nd.inputs[7].default_value = (0.028, 0.035, 0.046, 1.0)
                elif nd.blend_type == "MIX" and not nd.inputs[6].is_linked and not nd.inputs[7].is_linked:
                    if max(nd.inputs[7].default_value[:3]) > 0.12:
                        nd.inputs[6].default_value = (0.036, 0.045, 0.060, 1.0)
                        nd.inputs[7].default_value = (0.072, 0.088, 0.114, 1.0)
            elif nd.type == "MIX" and getattr(nd, "data_type", "") == "FLOAT" and not nd.inputs[2].is_linked and not nd.inputs[3].is_linked:
                if 0.70 <= float(nd.inputs[2].default_value) <= 0.90:
                    nd.inputs[2].default_value, nd.inputs[3].default_value = 0.83, 0.88
            elif nd.type == "BSDF_PRINCIPLED":
                for k, v in (("Sheen Weight", 0.42), ("Sheen Roughness", 0.62), ("Specular IOR Level", 0.05), ("Diffuse Roughness", 0.85)):
                    if (sk := nd.inputs.get(k)) is not None and not sk.is_linked:
                        sk.default_value = v

    # 2. Snug tapered right sleeve cuff matching exact oval wrist cross-section (+2.4mm clearance, ZERO gaping pipe!)
    if shirt and body and rig and "lowerarm02.R" in rig.data.bones and "wrist.R" in rig.data.bones:
        b0, b1 = rig.data.bones["lowerarm02.R"], rig.data.bones["wrist.R"]
        p0, p1 = np.array(b0.head_local, np.float32), np.array(b1.head_local, np.float32)
        ax_v = (p1 - p0) / max(1e-4, float(np.linalg.norm(p1 - p0)))
        u_b = np.cross(ax_v, np.array([0.0, 0.0, 1.0], np.float32))
        u_b /= max(1e-4, float(np.linalg.norm(u_b)))
        v_b = np.cross(ax_v, u_b)
        bme = body.data; nb = len(bme.vertices); bco = np.empty(nb * 3, np.float32); bme.vertices.foreach_get("co", bco); bco = bco.reshape(nb, 3)
        bd = bco - p0; bt = bd @ ax_v; brv = bd - bt[:, None] * ax_v; brr = np.linalg.norm(brv, axis=1)
        bm_w = (bco[:, 0] < -0.34) & (bt >= 0.075) & (bt <= 0.128) & (brr < 0.075)
        n_sec = 24
        sec_r = np.full(n_sec, 0.025, dtype=np.float32)
        if np.any(bm_w):
            ang_b = np.arctan2(brv[bm_w] @ v_b, brv[bm_w] @ u_b)
            bins = np.floor(((ang_b + np.pi) / (2.0 * np.pi)) * n_sec).astype(np.int32) % n_sec
            for bi in range(n_sec):
                vals = brr[bm_w][bins == bi]
                if len(vals):
                    sec_r[bi] = float(np.percentile(vals, 86))
            # Smooth circularly so tailored oval cuff transitions seamlessly
            sec_r = 0.25 * np.roll(sec_r, -1) + 0.50 * sec_r + 0.25 * np.roll(sec_r, 1)

        sme = shirt.data; ns = len(sme.vertices); sco = np.empty(ns * 3, np.float32); sme.vertices.foreach_get("co", sco); sco = sco.reshape(ns, 3)
        sd = sco - p0; st = sd @ ax_v; srv = sd - st[:, None] * ax_v; srr = np.linalg.norm(srv, axis=1)
        sm_c = (sco[:, 0] < -0.36) & (st > 0.055) & (srr < 0.085)
        if np.any(sm_c):
            stm, srm, srvm = st[sm_c], srr[sm_c], srv[sm_c]
            ang_s = np.arctan2(srvm @ v_b, srvm @ u_b)
            sbins = np.floor(((ang_s + np.pi) / (2.0 * np.pi)) * n_sec).astype(np.int32) % n_sec
            w_c = np.clip((stm - 0.058) / 0.048, 0.0, 1.0); w_c = w_c * w_c * (3.0 - 2.0 * w_c)
            r_snug = sec_r[sbins] + np.float32(0.0018)
            r_new = srm * (1.0 - w_c) + r_snug * w_c
            sco[sm_c] = p0 + stm[:, None] * ax_v + srvm * (r_new / np.maximum(srm, np.float32(1e-6)))[:, None]
            sme.vertices.foreach_set("co", sco.reshape(-1)); sme.update()
        if (sol := next((m for m in shirt.modifiers if m.type == "SOLIDIFY"), None)) is not None:
            sol.thickness = 0.0016

    # 3. Smooth non-waxy skin roughness (0.48..0.56) & controlled specular/coat
    for mat in ({m for m in body.data.materials if m and m.use_nodes and m.node_tree} if (body and body.data) else ()):
        low = mat.name.lower()
        if not any(t in low for t in (".body", ".ear", "skin")) or any(x in low for x in ("lip", "nail", "eye")):
            continue
        nt = mat.node_tree
        if (tzr := nt.nodes.get("V5_Skin_TZR")) is not None and not tzr.inputs[3].is_linked:
            tzr.inputs[3].default_value = 0.48
        if (rmr := nt.nodes.get("V5_Skin_RghMR")) is not None:
            rmr.inputs["To Min"].default_value, rmr.inputs["To Max"].default_value = 0.48, 0.56
        if (cmr := nt.nodes.get("V5_Skin_CoatMR")) is not None:
            cmr.inputs["To Max"].default_value = 0.04
        if (smr := nt.nodes.get("V5_Skin_SpecCav")) is not None:
            smr.inputs["To Min"].default_value, smr.inputs["To Max"].default_value = 0.18, 0.24

    # 4. Jet-black velvet pupils (Cornea LW Blend <= 0.055, Rough 0.005, inner Spec 0.02, PupilSize 0.33) + 10:30 catchlight!
    if eyes and eyes.data:
        eyes.visible_shadow = False
        for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
            for nd in mat.node_tree.nodes:
                if nd.type == "GROUP" and nd.node_tree is not None and nd.inputs.get("PupilColor") is not None:
                    nd.inputs["PupilColor"].default_value = (0.0, 0.0, 0.0, 1.0)
                    if nd.inputs.get("PupilSize") is not None: nd.inputs["PupilSize"].default_value = 0.33
                    if nd.inputs.get("IrisMajorColor") is not None: nd.inputs["IrisMajorColor"].default_value = (0.11, 0.058, 0.016, 1.0)
                    if nd.inputs.get("IrisMinorColor") is not None: nd.inputs["IrisMinorColor"].default_value = (0.032, 0.016, 0.005, 1.0)
                    gnt = nd.node_tree
                    if (lw := gnt.nodes.get("Hero_Cornea_LW")) is not None: lw.inputs["Blend"].default_value = 0.055
                    if (gl := gnt.nodes.get("Hero_Cornea_Gl")) is not None: gl.inputs["Roughness"].default_value = 0.005
                    if (bs := gnt.nodes.get("Principled BSDF")) is not None and "Specular IOR Level" in bs.inputs:
                        bs.inputs["Specular IOR Level"].default_value = 0.02
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None and cl.data and rig is not None:
        cl.data.shape, cl.data.size, cl.data.energy = "DISK", 0.032, 95.0
        cl.location = rig.matrix_world @ Vector((-0.18, -0.68, 1.88))
        cl.rotation_euler = ((rig.matrix_world @ Vector((0.0, -0.12, 1.64))) - cl.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")


def _key_light_split(lo: Any, e_act14: float, e_act5: float, tf: int) -> None:
    if lo is None or lo.type != "LIGHT" or lo.data is None:
        return
    ld = lo.data
    ld.animation_data_clear()
    for fr, ev in ((1, e_act14), (1054, e_act14), (1055, e_act5), (tf, e_act5)):
        ld.energy = float(ev); ld.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))


def balance_climax_lighting_and_ched_sightline(
    scene: Any, col_cam: Any, col_env: Any, rig: Any, cam: Any, env: dict[str, Any], C: Any,
) -> dict[str, Any]:
    """Fix climax ched white crescent, remove floating smoke sphere, clamp flash<=2.2W, re-anchor sparks & match f=1163->1164."""
    import random
    from mathutils import Euler  # type: ignore[import-not-found]
    tf = int(C.TOTAL_FRAMES)
    f_shot, f_imp = int(C.EV["headshot_fire"]), int(C.EV["headshot_fire"]) + 3  # 1164, 1167

    # 1. Preserve Acts 1-4 lights identically; balanced 4:1 Rembrandt climax key/rim at f=1055..1236!
    for nm, e5 in (
        ("L_W4_KeySoftbox", 56.0), ("L_W4_CoolRim", 18.0), ("L_W4_HeroBaseKey", 12.0),
        ("L_W4_WideFill", 5.5), ("L_W4_HeroHairRim", 24.0), ("L_W4_GlockKey", 0.0), ("L_W4_GlockRim", 0.0),
    ):
        if (lo := bpy.data.objects.get(nm)) is not None and lo.data is not None:
            _key_light_split(lo, float(lo.data.energy), e5, tf)

    # Strictly clamp L_V6_HeadshotFlash <= 2.2W (2.0W peak, 2600K, visible_glossy=False) + bullet-only rim!
    if (fl := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and fl.data is not None:
        fl.data.animation_data_clear()
        fl.visible_glossy = fl.visible_camera = False
        if hasattr(fl.data, "use_temperature"):
            fl.data.use_temperature, fl.data.temperature, fl.data.color = True, 2600.0, (1.0, 1.0, 1.0)
        for fr_l, e_l in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 2.0), (f_imp + 1, 2.0), (f_imp + 2, 1.1), (f_imp + 3, 0.5), (f_imp + 5, 0.0), (tf, 0.0)):
            fl.data.energy = float(e_l); fl.data.keyframe_insert("energy", frame=max(1, min(tf, fr_l)))
        V7HH.set_const_fcurves(fl.data, ("energy",), {1})
    if (br := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and br.data is not None:
        br.data.energy = 3.2
        if (hbul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and hasattr(br, "light_linking"):
            ll_hb = bpy.data.collections.get("LL_P24_HeadBulletOnly") or bpy.data.collections.new("LL_P24_HeadBulletOnly")
            if hbul.name not in ll_hb.objects: ll_hb.objects.link(hbul)
            br.light_linking.receiver_collection = ll_hb

    # Cone-only glossy rim light for held silver cone trophy in f=1055..1236
    if (pay_m := env.get("payoff_mesh")) is not None:
        ll_c = bpy.data.collections.get("LL_P24_PayoffConeOnly") or bpy.data.collections.new("LL_P24_PayoffConeOnly")
        if pay_m.name not in ll_c.objects: ll_c.objects.link(pay_m)
        if (old := bpy.data.objects.get("L_P24_ConeGlossRim")) is not None: bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new("L_P24_ConeGlossRim_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.24, 0.14, 2.8
        for k, v in (("use_temperature", True), ("temperature", 4400.0), ("spread", math.radians(52.0)), ("diffuse_factor", 0.45), ("specular_factor", 1.5)):
            if hasattr(ld, k): setattr(ld, k, v)
        lo = bpy.data.objects.new("L_P24_ConeGlossRim", ld); lo.location = Vector((0.36, 0.12, 1.66))
        lo.rotation_euler = (Vector(C.PAYOFF_CONE_POS) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = True
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_c
        col_cam.objects.link(lo); SA.keyframe_visibility(lo, [(1055, tf)], total_frames=tf)

    # 2. REMOVE detached opaque white floating smoke spheres (V6_HeadVaporPuff_*) & glowing white googly-eye bay!
    for ob in list(bpy.data.objects):
        if ob.name.startswith(("V6_HeadVaporPuff", "Env_P24_VaultChedGlowBay")):
            bpy.data.objects.remove(ob, do_unlink=True)
    # Ultra-matte non-reflective ched tunnel liner (Roughness=0.96, Specular=0.0, Coat=0.0 -> ZERO white crescent!)
    if (tmat := bpy.data.materials.get("Mat_V7_HeadHole_InnerBore")) is not None and tmat.use_nodes:
        nt = tmat.node_tree; nt.nodes.clear()
        out, bs, ao, mx = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
        ao.samples, ao.inputs["Distance"].default_value, ao.inputs["Color"].default_value = 16, 0.08, (0.014, 0.007, 0.006, 1.0)
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.90
        bs.inputs["Roughness"].default_value = 0.96
        for k, v in (("Specular IOR Level", 0.0), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)):
            if k in bs.inputs: bs.inputs[k].default_value = v
        for a, b in ((ao.outputs["Color"], mx.inputs[6]), (ao.outputs["AO"], mx.inputs[7]), (mx.outputs[2], bs.inputs["Base Color"]), (bs.outputs["BSDF"], out.inputs["Surface"])):
            nt.links.new(a, b)
    if (tube := bpy.data.objects.get("V7_HeadHole_Tube")) is not None:
        tube.visible_glossy = False

    # 3. Refine post-impact head settle (-6.2 deg instead of -12.6 deg) so ched stays level & eye-level camera matches f=1163->1164!
    if rig is not None and rig.pose:
        def _skq(bn: str, rx: float, ry: float, rz: float, fr: int, pq_d: dict[str, Any]) -> None:
            if bn not in rig.pose.bones or bn not in rig.data.bones: return
            pb, mr = rig.pose.bones[bn], rig.data.bones[bn].matrix_local.to_3x3()
            q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion().normalized()
            if (pr := pq_d.get(bn)) is not None and pr.dot(q) < 0.0: q = -q
            pq_d[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
            pb.keyframe_insert("rotation_quaternion", frame=int(fr))
        settle_bns = ("head", "neck01", "neck02", "spine02", "spine03", "spine04")
        V7HH.clear_fcurves_from(rig, f_imp + 8, tuple(f'pose.bones["{b}"].rotation_quaternion' for b in settle_bns))
        pq_s: dict[str, Any] = {}
        scene.frame_set(f_imp + 5); bpy.context.view_layer.update()
        for bn in settle_bns:
            if (pb := rig.pose.bones.get(bn)) is not None: pq_s[bn] = pb.rotation_quaternion.copy()
        for fr in sorted(set(range(f_imp + 10, tf + 1, 6)) | {f_imp + 11, f_imp + 18, tf}):
            u = max(0.0, min(1.0, (fr - (f_imp + 10)) / float(max(1, tf - (f_imp + 10)))))
            dt = (fr - f_imp) / float(C.FPS); env_d = math.exp(-1.4 * u)
            h_rx = -6.2 + 1.4 * u + (0.65 * math.sin(dt * 14.0) + 0.35 * math.cos(dt * 8.5)) * (0.35 + 0.65 * env_d)
            n_rx, s_rx = -2.2 + 0.5 * u, -1.5 + 0.4 * u
            h_ry, h_rz = 0.45 * math.sin(dt * 10.5) * env_d, 0.40 * math.cos(dt * 7.2) * env_d
            for bn, rx, ry, rz in (("head", h_rx, h_ry, h_rz), ("neck01", n_rx * 0.6, h_ry * 0.3, h_rz * 0.3), ("neck02", n_rx * 0.4, 0.0, 0.0), ("spine04", s_rx * 0.25, 0.0, 0.0), ("spine03", s_rx * 0.42, 0.0, 0.0), ("spine02", s_rx * 0.33, 0.0, 0.0)):
                _skq(bn, rx, ry, rz, fr, pq_s)
        SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")

    # 4. Smooth f=1163->1164 continuity + f/8.5 cone+forehead co-focus (CoC_cone<=1.5px -> crisp stacked coin ridges f=1163..1236!)
    ax_h = bpy.data.objects.get("V7_HeadHole_Axis")
    if (pay_m := env.get("payoff_mesh")) is not None and hasattr(pay_m, "cycles"):
        pay_m.cycles.use_motion_blur = False
    if ax_h is not None and cam is not None:
        pay_c = env.get("payoff_cone")
        z_en0 = min((float(v.co.z) for v in tube.data.vertices), default=-0.092) if (tube and tube.data) else -0.092
        scene.frame_set(f_shot - 1); bpy.context.view_layer.update()  # f=1163 exact framing baseline!
        loc_63, q_63, lens_63 = cam.location.copy(), cam.rotation_quaternion.copy().normalized(), float(cam.data.lens)
        tgt_63 = loc_63 + (q_63 @ Vector((0.0, 0.0, -1.0))) * 1.12
        cone_63 = pay_c.matrix_world.translation.copy() if pay_c else Vector(C.PAYOFF_CONE_POS)
        scene.frame_set(1200); bpy.context.view_layer.update()
        h_mid = ax_h.matrix_world.translation.copy()
        p_en_cu = ax_h.matrix_world @ Vector((0.0, 0.0, z_en0))
        cone_cu = pay_c.matrix_world.translation.copy() if pay_c else Vector(C.PAYOFF_CONE_POS)
        h_dir = (ax_h.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        # Seamless f=1163->1164 continuity (zero 15cm drop!) gliding smoothly into settled ched sightline over f=1167..1182!
        loc_64 = Vector((loc_63.x - 0.012, loc_63.y + 0.065, loc_63.z + 0.004))
        tgt_64 = tgt_63 + Vector((0.0, 0.0, -0.008))
        loc_cu = h_mid - h_dir * 0.96
        loc_cu.z = min(loc_cu.z, loc_63.z + 0.21)  # Cap vertical rise so hand & cone stay comfortably framed!
        tgt_cu = h_mid - Vector((0.015, 0.0, 0.165))
        _clear_fcs_range(cam, f_shot, tf, ("location", "rotation_quaternion"))
        _clear_fcs_range(cam.data, f_shot, tf, ("lens", "dof.aperture_fstop", "dof.focus_distance"))
        prev_q = q_63.copy()
        for fr in sorted(set(range(f_shot, min(tf, f_imp + 18) + 1)) | {min(tf, f_imp + 24), 1200, tf}):
            u_g = C.smoothstep(float(f_imp), float(f_imp + 14), float(fr))
            b_loc = loc_64.lerp(loc_cu, u_g)
            b_tgt = tgt_64.lerp(tgt_cu, u_g)
            fwd = (b_tgt - b_loc).normalized()
            q = fwd.to_track_quat("-Z", "Y")
            if f_imp <= fr <= f_imp + 12:
                dt = float(fr - f_imp); uu = dt / 12.0; env_s = math.exp(-3.1 * uu) * (1.0 - uu)
                b_loc = b_loc + (q @ Vector((1, 0, 0))) * (0.007 * env_s * math.sin(dt * 1.95 + 0.4)) + (q @ Vector((0, 1, 0))) * (0.006 * env_s * math.sin(dt * 2.55 + 1.3))
                sr = 0.007 * env_s * math.sin(dt * 2.2)
                if abs(sr) > 1e-6: q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
            if q.dot(prev_q) < 0.0: q = -q
            prev_q = q.copy()
            cam.location, cam.rotation_quaternion = b_loc, q
            cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
            d_cn, d_hd = (b_loc - cone_63.lerp(cone_cu, u_g)).length, (b_loc - p_en_cu).length
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = lens_63 + (41.5 - lens_63) * u_g, 8.5, max(0.25, 0.44 * d_cn + 0.56 * d_hd)
            for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
        SA.set_fcurve_interp([cam, cam.data], "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))

        # 5. Re-anchor ALL V7_HeadSpark_* UP to exact live forehead `ched` world coords at f=1168 (ZERO chin/collar sparks!)
        scene.frame_set(1168); bpy.context.view_layer.update()
        z_en = min((float(v.co.z) for v in tube.data.vertices), default=-0.092) if (tube and tube.data) else -0.092
        z_ex = max((float(v.co.z) for v in tube.data.vertices), default=+0.092) if (tube and tube.data) else +0.092
        p_en_68 = ax_h.matrix_world @ Vector((0.0, 0.0, z_en))
        p_ex_68 = ax_h.matrix_world @ Vector((0.0, 0.0, z_ex))
        hd_68 = (ax_h.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
        u_sp = hd_68.cross(Vector((0.0, 0.0, 1.0))).normalized(); v_sp = u_sp.cross(hd_68).normalized()
        rng_s = random.Random(241168)
        for i in range(18):
            sp = bpy.data.objects.get(f"V7_HeadSpark_{i:02d}")
            if sp is None: continue
            sp.animation_data_clear()
            is_ex = i >= 10
            # Spray strictly sideways/UPWARD from exact forehead orifice (ang in [-0.25..pi+0.25] -> never hits chin/collar!)
            ang = rng_s.uniform(-0.18, math.pi + 0.18)
            rad_v = (u_sp * math.cos(ang) + v_sp * abs(math.sin(ang)) + Vector((0.0, 0.0, 0.28))).normalized()
            ax_d = hd_68 if is_ex else -hd_68
            vel = (rad_v * rng_s.uniform(0.65, 1.0) + ax_d * rng_s.uniform(0.25, 0.65)).normalized() * rng_s.uniform(0.55, 1.35)
            orig = (p_ex_68 + hd_68 * 0.008 if is_ex else p_en_68 - hd_68 * 0.004) + rad_v * rng_s.uniform(0.002, 0.006)
            fa = (f_imp + 2) if is_ex else (f_imp + (0 if i < 6 else 1))
            life = rng_s.randint(5, 8) if is_ex else rng_s.randint(3, 5)
            fb = min(tf + 1, fa + life)
            V7HH.key_vis_const(sp, fa, fb); sp.rotation_mode = "QUATERNION"
            for fr_s in range(fa, min(tf, fb - 1) + 1):
                dt = (fr_s - fa) / float(C.FPS)
                p_cur = orig + vel * dt + Vector((0.0, 0.0, -1.8 * dt * dt))
                p_cur.z = max(p_en_68.z - 0.014, p_cur.z)  # Hard Z floor keeps sparks strictly at forehead level!
                sp.location = p_cur
                sp.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vel.normalized())
                sc = max(0.18, 0.72 * (1.0 - (fr_s - fa) / float(max(1, life))))
                sp.scale = (sc, sc, sc * 1.15)
                sp.keyframe_insert("location", frame=fr_s); sp.keyframe_insert("rotation_quaternion", frame=fr_s); sp.keyframe_insert("scale", frame=fr_s)

        # Soft 12W warm bronze vault-door bounce behind head (legible dark armor, ZERO blinding white googly-eye!)
        if (old_sp := bpy.data.objects.get("L_P24_VaultChedBounce")) is not None: bpy.data.objects.remove(old_sp, do_unlink=True)
        sp_d = bpy.data.lights.new("L_P24_VaultChedBounce_Data", type="SPOT"); sp_d.energy, sp_d.spot_size, sp_d.spot_blend = 12.0, math.radians(48.0), 0.75
        if hasattr(sp_d, "use_temperature"): sp_d.use_temperature, sp_d.temperature, sp_d.color = True, 3000.0, (1.0, 1.0, 1.0)
        sp_o = bpy.data.objects.new("L_P24_VaultChedBounce", sp_d); sp_o.location = Vector((0.32, 1.42, 1.62))
        sp_o.rotation_euler = (Vector((0.28, 2.20, 1.48)) - sp_o.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        sp_o.visible_camera = sp_o.visible_glossy = False; col_cam.objects.link(sp_o)
        SA.keyframe_visibility(sp_o, [(1055, int(C.STACK_DROP_FRAME))], total_frames=int(C.STACK_DROP_FRAME))

    # 6. Keep ONLY hole-anchored wispy ribbons (V7_HoleSmoke_0..2) subtle & clear of aperture center
    for i, new_a in enumerate((0.10, 0.08, 0.06)):
        if (sm := bpy.data.materials.get(f"Mat_V7_HoleRibbon_{i}")) is not None and sm.use_nodes:
            for nd in sm.node_tree.nodes:
                if nd.type == "MATH" and nd.operation == "MULTIPLY" and not nd.inputs[1].is_linked and 0.10 <= float(nd.inputs[1].default_value) <= 0.30:
                    nd.inputs[1].default_value = float(new_a)
                elif nd.type == "BSDF_PRINCIPLED":
                    nd.inputs["Base Color"].default_value = (0.74, 0.72, 0.70, 1.0)
                    if "Emission Strength" in nd.inputs: nd.inputs["Emission Strength"].default_value = 0.02
        if (sob := bpy.data.objects.get(f"V7_HoleSmoke_{i}")) is not None and sob.animation_data and sob.animation_data.action:
            for fc in V7HH._iter_fcs(sob.animation_data.action, getattr(sob.animation_data, "action_slot", None)):
                if fc.data_path == "location" and fc.array_index == 1:
                    for kp in fc.keyframe_points: kp.co.y += 0.0055; kp.handle_left.y += 0.0055; kp.handle_right.y += 0.0055
                    fc.update()

    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    return {"flash_peak_w": 2.0, "vapor_puffs_removed": True, "glow_bay_removed": True}
