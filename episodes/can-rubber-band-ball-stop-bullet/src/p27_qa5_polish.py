"""p27_qa5_polish.py — S3-27 Final QA5 Surgical Polish & Unified QA4+QA5 Dry-Run Probes (<= 280L)."""
from __future__ import annotations

import math
from typing import Any

import bpy, numpy as np  # type: ignore[import-not-found]
from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import studio_animation as SA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402


def _mm(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
    nt.links.new(a, nd.inputs[0]) if hasattr(a, "node") else setattr(nd.inputs[0], "default_value", float(a))
    if b is not None:
        nt.links.new(b, nd.inputs[1]) if hasattr(b, "node") else setattr(nd.inputs[1], "default_value", float(b))
    return nd.outputs["Value"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)):
        nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]


def _rebuild_fresnel_rewind_mat(mat: Any, trk: Any, c0: tuple[float, ...], c1: tuple[float, ...], max_a: float, is_ring: bool, rw0: int, rw_off: int, tf: int) -> None:
    """Delicate LayerWeight Fresnel rewind shimmer (alpha <= 0.14, fades to 0 by f=391, zero opaque ribbon bars)."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, sp, ns, lw, mxc, em, tr, mxa, lp, mxs, fd = (
        n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise",
                       "ShaderNodeLayerWeight", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                       "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue")
    )
    tc.object = trk
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 18.0, 4.0
    lw.inputs["Blend"].default_value = 0.28
    mxc.data_type, mxc.clamp_factor, mxc.inputs[6].default_value, mxc.inputs[7].default_value = "RGBA", True, c0, c1
    em.inputs["Strength"].default_value = 1.25
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
    for fr, vl in ((1, 0.0), (max(1, rw0 - 1), 0.0), (rw0 + 4, 1.0), (max(rw0 + 5, rw_off - 5), 1.0), (rw_off, 0.0), (tf, 0.0)):
        fd.outputs[0].default_value = float(vl); fd.outputs[0].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    fres = _mm(nt, "POWER", _mm(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.4, cl=True)
    if is_ring:
        env = fres; nt.links.new(lw.outputs["Facing"], mxc.inputs[0])
    else:
        ev = _mm(nt, "SUBTRACT", 1.0, _mm(nt, "MULTIPLY", _mm(nt, "ABSOLUTE", _mm(nt, "SUBTRACT", sp.outputs["Y"], 0.5)), 2.0), cl=True)
        env = _mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", _mr(nt, sp.outputs["X"], 0.0, 1.0, 1.0, 0.0), _mm(nt, "POWER", _mm(nt, "MAXIMUM", ev, 1e-4), 1.35, cl=True), cl=True), fres, cl=True)
        nt.links.new(sp.outputs["X"], mxc.inputs[0])
    al_cap = min(0.12, float(max_a))
    al_n = nt.nodes.new("ShaderNodeMath"); al_n.name = "QA5_RewAlphaCap"; al_n.operation = "MULTIPLY"; al_n.use_clamp = True
    al_n.inputs[1].default_value = al_cap
    nt.links.new(_mm(nt, "MULTIPLY", _mm(nt, "MULTIPLY", env, _mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.45, 1.0), cl=True), fd.outputs[0], cl=True), al_n.inputs[0])
    for a, b in (
        (mxc.outputs[2], em.inputs["Color"]), (al_n.outputs["Value"], mxa.inputs["Fac"]),
        (tr.outputs["BSDF"], mxa.inputs[1]), (em.outputs["Emission"], mxa.inputs[2]),
        (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mxa.outputs["Shader"], mxs.inputs[1]),
        (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)


def polish_rewind_shimmer_and_fireball(gun: dict[str, Any], C_mod: Any) -> None:
    """Soften rewind trails to LayerWeight Fresnel (alpha<=0.12), hide all rewind rings by f=392 & enrich amber-gold fireball."""
    tf, rw0, rw_hide = int(C_mod.STACK_DROP_FRAME), int(C_mod.EV["rewind_start"]), 391
    trk = bpy.data.objects.get("VFX_P27_RewindTrack")
    for nm, c0, c1, ma, is_r in (
        ("Mat_P27_RewGold", (1.0, 0.68, 0.18, 1.0), (1.0, 0.36, 0.04, 1.0), 0.11, False),
        ("Mat_P27_RewCyan", (0.50, 0.88, 1.0, 1.0), (0.20, 0.60, 0.96, 1.0), 0.10, False),
        ("Mat_P27_RewRing", (1.0, 0.72, 0.26, 1.0), (0.42, 0.86, 1.0, 1.0), 0.11, True),
    ):
        if (mat := bpy.data.materials.get(nm)) is not None:
            _rebuild_fresnel_rewind_mat(mat, trk, c0, c1, ma, is_r, rw0, rw_hide, int(C_mod.TOTAL_FRAMES))
    for ob in list(gun.get("rewind_rings") or ()):
        low = ob.name.lower()
        if "shimmerring" in low or "rewribbon" in low:
            V7HH.clear_fcurves_from(ob, 1, ("hide_render", "hide_viewport"))
            if "rewribbon" in low:
                ob.scale = Vector((0.68, 1.0, 0.68))
            SA.keyframe_visibility(ob, [(rw0, rw_hide)], total_frames=tf)

    # Restore pristine tapered 9mm FMJ ogive nose across flight & rewind (f=350..405 == 0.0); preserve 10/10 cutaway f=564..1056
    if (bul := gun.get("bullet")) is not None and getattr(bul.data, "shape_keys", None):
        sk, f_cut0 = bul.data.shape_keys, int(C_mod.BEATS["4B_SOLID_CUTAWAY_SNAP"][0])
        for kb in sk.key_blocks:
            if kb.name == "Basis":
                continue
            V7HH.clear_fcurves_from(sk, 1, (f'key_blocks["{kb.name}"].value',))
            for fr_k, vl_k in ((1, 0.0), (350, 0.0), (360, 0.0), (396, 0.0), (405, 0.0), (f_cut0 - 1, 0.0), (f_cut0, 1.0), (tf, 1.0)):
                kb.value = vl_k; kb.keyframe_insert("value", frame=fr_k)
        SA.set_fcurve_interp(sk, "CONSTANT")

    # Enrich AgX amber-gold muzzle fireball ramp (ultra-low blue prevents AgX cream-white desaturation!)
    fire_specs = {
        "Mat_P27_MuzzleCore": (11.5, 16.0), "Mat_P27_MuzzleMidJet": (8.0, 12.0),
        "Mat_P27_MuzzleSideCollar": (7.0, 10.5), "Mat_P27_MuzzleOuterFlare": (4.2, 7.2),
    }
    for mnm, (s0, s1) in fire_specs.items():
        if (mat := bpy.data.materials.get(mnm)) is None or not mat.use_nodes or not mat.node_tree:
            continue
        for nd in mat.node_tree.nodes:
            if nd.type == "VALTORGB" and len(nd.color_ramp.elements) >= 3:
                els = nd.color_ramp.elements
                els[0].color = (1.0, 0.13, 0.001, 1.0)
                els[1].color = (1.0, 0.36, 0.004, 1.0)
                els[-1].color = (1.0, 0.62, 0.014, 1.0)
            elif nd.type == "MAP_RANGE" and float(nd.inputs["To Max"].default_value) >= 8.0:
                nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = s0, s1


def polish_climax_flash_and_pupils(scene: Any, cam: Any, hero: dict[str, Any], C_mod: Any) -> None:
    """Balance climax flash (<=0.55W, no glossy), wire LayerWeight(0.035) cornea + pure-black pupil & track 10:30 catchlight."""
    tf = int(C_mod.TOTAL_FRAMES)
    f_hs = int(C_mod.EV["headshot_fire"])
    f_imp = int((hero.get("headshot") or {}).get("f_impact", f_hs + 3))
    if (fl := bpy.data.objects.get("L_V6_HeadshotFlash")) is not None and fl.data is not None:
        ld = fl.data
        V7HH.clear_fcurves_from(ld, 1, ("energy",))
        if hasattr(ld, "use_temperature"):
            ld.use_temperature, ld.temperature, ld.color = True, 2600.0, (1.0, 1.0, 1.0)
        else:
            ld.color = (1.0, 0.56, 0.22)
        fl.visible_glossy = False
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = 0.0
        for fr_l, e_l in ((1, 0.0), (f_imp - 1, 0.0), (f_imp, 0.55), (f_imp + 1, 0.35), (f_imp + 3, 0.15), (f_imp + 5, 0.0), (tf, 0.0)):
            ld.energy = e_l; ld.keyframe_insert("energy", frame=max(1, min(tf, fr_l)))
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED")
        V7HH.set_const_fcurves(ld, ("energy",), {1, max(1, f_imp - 1)})

    # Isolate L_V6_HeadBulletRim strictly to V6_Headshot_Bullet so it never blows out face/eyes at f=1194..1198
    if (br := bpy.data.objects.get("L_V6_HeadBulletRim")) is not None and br.data is not None:
        br.data.energy = 2.4
        if (bul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None and hasattr(br, "light_linking"):
            ll_cb = bpy.data.collections.get("LL_P27_ClimaxBulletOnly") or bpy.data.collections.new("LL_P27_ClimaxBulletOnly")
            if bul.name not in ll_cb.objects:
                ll_cb.objects.link(bul)
            br.light_linking.receiver_collection = ll_cb

    # Pure Jet-Black Diffuse(0,0,0) Pupil Bypass + Active Cornea LayerWeight(Blend=0.035 <= 0.04) + inner Specular <= 0.02
    eyes = hero.get("eyes")
    if eyes is not None and eyes.data:
        eyes.visible_shadow = False
        for mat in {m for m in eyes.data.materials if m and m.use_nodes and m.node_tree}:
            for nd in mat.node_tree.nodes:
                if nd.type != "GROUP" or nd.node_tree is None:
                    continue
                gnt = nd.node_tree
                for k, v in (("PupilColor", (0.0, 0.0, 0.0, 1.0)), ("PupilSize", 0.48), ("OuterLayerRoughness", 0.005), ("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0))):
                    if (sk := nd.inputs.get(k)) is not None and not sk.is_linked:
                        sk.default_value = v
                lw_act = gnt.nodes.get("V5_Eye_CorneaLW") or gnt.nodes.new("ShaderNodeLayerWeight")
                lw_act.name, lw_act.inputs["Blend"].default_value = "V5_Eye_CorneaLW", 0.035
                if (frs := gnt.nodes.get("V5_Eye_FrScale")) is not None:
                    for lk in list(frs.inputs[0].links):
                        gnt.links.remove(lk)
                    gnt.links.new(lw_act.outputs["Facing"], frs.inputs[0])
                    frs.inputs[1].default_value = 0.45
                if (plt := gnt.nodes.get("V5_Eye_PupilLT")) is not None:
                    plt.inputs[1].default_value = 0.48
                for gn in gnt.nodes:
                    if gn.type == "LAYER_WEIGHT":
                        gn.inputs["Blend"].default_value = 0.035
                    elif gn.type == "BSDF_DIFFUSE" and "pupil" in gn.name.lower():
                        gn.inputs["Color"].default_value, gn.inputs["Roughness"].default_value = (0.0, 0.0, 0.0, 1.0), 1.0
                    elif gn.type == "BSDF_PRINCIPLED":
                        for k_p, v_p in (("Specular IOR Level", 0.01), ("Coat Weight", 0.0)):
                            if (sp_i := gn.inputs.get(k_p)) is not None and not sp_i.is_linked:
                                sp_i.default_value = v_p

    # Analytically track off-axis 10:30 pinpoint Eyes-Only catchlight (25deg off pupil center across f=1057..1266!)
    rig = hero.get("rig")
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None and cl.data is not None and rig is not None:
        cl.data.shape, cl.data.size, cl.data.energy = "DISK", 0.028, 65.0
        cl.visible_camera = cl.visible_diffuse = False
        cl.visible_glossy = True
        if hasattr(cl.data, "diffuse_factor"):
            cl.data.diffuse_factor, cl.data.specular_factor = 0.0, 1.0
        ll_e = bpy.data.collections.get("LL_EyesOnly") or bpy.data.collections.new("LL_EyesOnly")
        for ob_e in [eyes] + list(hero.get("tear_meniscus") or ()):
            if ob_e is not None and ob_e.name not in ll_e.objects:
                ll_e.objects.link(ob_e)
        if hasattr(cl, "light_linking"):
            cl.light_linking.receiver_collection = ll_e
        f_a6 = int(C_mod.BEATS["6A_SMUG_REVEAL"][0])
        V7HH.clear_fcurves_from(cl, f_a6, ("location", "rotation_euler", "rotation_quaternion"))
        cl.rotation_mode = "QUATERNION"
        c25, s25, prev_q = math.cos(math.radians(25.0)), math.sin(math.radians(25.0)), None
        kfs_cl = sorted(set(range(f_a6, f_hs + 16, 4)) | set(range(f_hs - 1, min(tf, f_hs + 12) + 1)) | set(range(f_hs + 16, tf + 1, 8)) | {f_a6, tf})
        for fr in kfs_cl:
            scene.frame_set(fr); bpy.context.view_layer.update()
            eL, eR = rig.pose.bones["eye.L"], rig.pose.bones["eye.R"]
            hL, hR = rig.matrix_world @ eL.head, rig.matrix_world @ eR.head
            gaze = (((rig.matrix_world @ eL.tail) - hL).normalized() + ((rig.matrix_world @ eR.tail) - hR).normalized()).normalized()
            em = 0.5 * (hL + hR) + gaze * 0.012
            v_cam = (cam.matrix_world.translation - em).normalized()
            left_v = gaze.cross(Vector((0.0, 0.0, 1.0))).normalized()
            up_v = left_v.cross(gaze).normalized()
            n_1030 = (gaze * c25 + (left_v * 0.7071 + up_v * 0.7071).normalized() * s25).normalized()
            to_l = (2.0 * n_1030.dot(v_cam) * n_1030 - v_cam).normalized()
            p_cl = em + to_l * 0.72
            q_cl = (em - p_cl).normalized().to_track_quat("-Z", "Y")
            if prev_q is not None and q_cl.dot(prev_q) < 0.0:
                q_cl = -q_cl
            prev_q, cl.location, cl.rotation_quaternion = q_cl.copy(), p_cl, q_cl
            cl.keyframe_insert("location", frame=fr); cl.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(cl, "BEZIER", frames=kfs_cl, handle_type="AUTO_CLAMPED")
        V7HH.set_const_fcurves(cl, ("location", "rotation_quaternion"), set(int(c) for c in C_mod.HARD_CUT_PRE_FRAMES))


def run_qa5_dry_run_probes(res: dict[str, Any], C_mod: Any) -> int:
    """Unified <1s local Blender QA4 + QA5 + QA6 probe verifying rewind ogive, climax pupils/key & zero regressions."""
    sc, cam, hero, gun = res["scene"], res["camera"], res["hero"], res["gun"]
    rig, body, shirt, hair = hero["rig"], hero["body"], hero["shirt"], hero.get("hair")
    g_obj, bul_main = res["props"]["giant_intact"], gun["bullet"]

    # 0. Cut-smear probe (subframe 0.0 vs 0.45 across ALL 10 hard-cut frames) + START motion blur
    max_dloc, max_drot, smear_fails = 0.0, 0.0, []
    for f in C_mod.HARD_CUT_PRE_FRAMES:
        sc.frame_set(f, subframe=0.0); bpy.context.view_layer.update()
        p0, q0 = cam.matrix_world.translation.copy(), cam.matrix_world.to_quaternion().copy()
        sc.frame_set(f, subframe=0.45); bpy.context.view_layer.update()
        p1, q1 = cam.matrix_world.translation.copy(), cam.matrix_world.to_quaternion().copy()
        dl, dr = (p1 - p0).length, math.degrees(q0.rotation_difference(q1).angle)
        max_dloc, max_drot = max(max_dloc, dl), max(max_drot, dr)
        if dl >= 0.02 or dr >= 1.5:
            smear_fails.append(f"f={f}:dl={dl:.3f}m")
    mb_pos = getattr(sc.render, "motion_blur_position", "START")

    # 1. QA5-1: f=84->85 bullet Y monotonic, f=85 visible in-frame, f=195 exited, 0 riser-debris overlap f=135..150
    sc.frame_set(84); bpy.context.view_layer.update(); y84 = float(bul_main.matrix_world.translation.y)
    sc.frame_set(85); bpy.context.view_layer.update(); y85 = float(bul_main.matrix_world.translation.y)
    x85_ndc = 2.0 * world_to_camera_view(sc, cam, bul_main.matrix_world.translation)[0] - 1.0
    sc.frame_set(195); bpy.context.view_layer.update()
    x195_ndc = 2.0 * world_to_camera_view(sc, cam, bul_main.matrix_world.translation)[0] - 1.0
    riser, riser_hits = bpy.data.objects.get("P27_SmallBall_Riser"), []
    if riser is not None:
        for fr in (135, 138, 145, 150):
            sc.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
            bvh_r = BVHTree.FromObject(riser, deps)
            for ob in bpy.data.objects:
                if ob.name.startswith(("P27_SmallSnapStrip_", "P27_SmallBandDebris_")) and not ob.hide_render:
                    ev_o = ob.evaluated_get(deps); me = ev_o.to_mesh()
                    m_rel = riser.matrix_world.inverted() @ ev_o.matrix_world
                    bvh_o = BVHTree.FromPolygons([m_rel @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
                    ev_o.to_mesh_clear()
                    if bvh_r.overlap(bvh_o):
                        riser_hits.append(f"f{fr}:{ob.name}")

    # 2. QA5-2 + QA6-1: Rewind rings hidden by f=392..396, rewind alpha <= 0.14 & bullet Mushroom SK == 0.0 on f=350..405
    rw_vis_392, rw_mush_max, rw_rfront = False, 0.0, 0.0
    for fr in (350, 360, 392, 396, 405):
        sc.frame_set(fr); bpy.context.view_layer.update()
        if fr in (392, 396) and any(not ob.hide_render for ob in bpy.data.objects if "shimmerring" in ob.name.lower() or "rewribbon" in ob.name.lower()):
            rw_vis_392 = True
        if getattr(bul_main.data, "shape_keys", None):
            rw_mush_max = max(rw_mush_max, max((float(kb.value) for kb in bul_main.data.shape_keys.key_blocks if kb.name != "Basis"), default=0.0))
        if fr in (360, 396):
            ev_b = bul_main.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_b = ev_b.to_mesh()
            rw_rfront = max(rw_rfront, max((math.hypot(v.co.x, v.co.z) * 1000.0 for v in me_b.vertices if v.co.y > 0.002), default=0.0))
            ev_b.to_mesh_clear()
    rw_max_a = max((float(nd.inputs[1].default_value) for m in bpy.data.materials if "rew" in m.name.lower() and m.use_nodes for nd in m.node_tree.nodes if nd.name == "QA5_RewAlphaCap"), default=1.0)

    # 3. QA5-3: f=960 giant ball |NDC X| <= 0.84 AND cutaway bullet 100% unoccluded across f=840, 912, 960, 1014, 1056
    sc.frame_set(960); bpy.context.view_layer.update()
    ball_x960 = max(abs(2.0 * world_to_camera_view(sc, cam, Vector((x, y, z)))[0] - 1.0)
                    for x in (-0.01, 0.01) for y in (-0.153, 0.153) for z in (C_mod.Z_LINE - 0.153, C_mod.Z_LINE + 0.153))
    bul_occl: list[str] = []
    for fr in (840, 912, 960, 1014, 1056):
        sc.frame_set(fr); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        cp, bp = cam.matrix_world.translation.copy(), bul_main.matrix_world.translation.copy()
        for dy_b in (-0.004, 0.0, 0.004):
            tgt_b = bp + Vector((0.0045, dy_b, 0.0)); dv = tgt_b - cp
            hit, _, _, _, hobj, _ = sc.ray_cast(deps, cp + dv.normalized() * 0.01, dv.normalized(), distance=dv.length + 0.01)
            if not hit or hobj is None or hobj.name != bul_main.name:
                bul_occl.append(f"f{fr}:{hobj.name if hobj else 'MISS'}")

    # 4. QA5-4: f=1193->1194 right-hand delta < 2cm + f=1095 flush palm
    sc.frame_set(1193); bpy.context.view_layer.update()
    w1193, p1193 = (rig.matrix_world @ rig.pose.bones["wrist.R"].head).copy(), (rig.matrix_world @ rig.pose.bones["metacarpal3.R"].tail).copy()
    sc.frame_set(1194); bpy.context.view_layer.update()
    rh_dw, rh_dp = ((rig.matrix_world @ rig.pose.bones["wrist.R"].head) - w1193).length, ((rig.matrix_world @ rig.pose.bones["metacarpal3.R"].tail) - p1193).length
    sc.frame_set(1095); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    g_ctr, rxy, rz = g_obj.matrix_world.translation.copy(), C_mod.R_GIANT * float(g_obj.scale.x), C_mod.R_GIANT * float(g_obj.scale.z)
    m3 = rig.matrix_world @ rig.pose.bones["metacarpal3.R"].tail
    eb = body.evaluated_get(deps); me = eb.to_mesh()
    wv = np.array([eb.matrix_world @ v.co for v in me.vertices], dtype=np.float32); eb.to_mesh_clear()
    hv = wv[np.linalg.norm(wv - np.array(m3), axis=1) < 0.028]
    palm_g = float(np.min((np.sqrt(((hv[:, 0] - g_ctr.x) / rxy) ** 2 + ((hv[:, 1] - g_ctr.y) / rxy) ** 2 + ((hv[:, 2] - g_ctr.z) / rz) ** 2) - 1.0) * rz * 1000.0)) if len(hv) else 999.0

    # 5. QA5-5 + QA6-2: Climax flash <= 0.65W, balanced key <= 52W, 0 frontal glossy, LayerWeight<=0.04, Spec<=0.02, 10:30 catchlight >=20deg
    fl = bpy.data.objects.get("L_V6_HeadshotFlash")
    fl_max = max((float(fl.data.energy) for fr in range(1194, 1201) if not sc.frame_set(fr) and not bpy.context.view_layer.update()), default=0.0) if (fl and fl.data) else 0.0
    sc.frame_set(1198); bpy.context.view_layer.update()
    key_1198 = float(bpy.data.objects["L_W4_KeySoftbox"].data.energy) if "L_W4_KeySoftbox" in bpy.data.objects else 999.0
    front_gl = any(bool(bpy.data.objects[nm].visible_glossy) for nm in ("L_W4_KeySoftbox", "L_W4_HeroBaseKey", "L_W4_WideFill", "L_V6_HeadshotFlash") if nm in bpy.data.objects)
    eye_mats = [m for m in (hero["eyes"].data.materials if hero.get("eyes") else ()) if m and m.use_nodes]
    eye_gns = [gn for m in eye_mats for nd in m.node_tree.nodes if nd.type == "GROUP" and nd.node_tree for gn in nd.node_tree.nodes]
    eye_lw = max((float(gn.inputs["Blend"].default_value) for gn in eye_gns if gn.type == "LAYER_WEIGHT"), default=1.0)
    eye_sp = max((float(gn.inputs["Specular IOR Level"].default_value) for gn in eye_gns if gn.type == "BSDF_PRINCIPLED"), default=1.0)
    pupil_max = max((max(gn.inputs["Color"].default_value[:3]) for gn in eye_gns if gn.type == "BSDF_DIFFUSE" and "pupil" in gn.name.lower()), default=1.0)
    cl_ang1198 = 0.0
    if (cl := bpy.data.objects.get("V5_EyeCatchlight")) is not None:
        angs = []
        for sd in ("eye.L", "eye.R"):
            eh, et = rig.matrix_world @ rig.pose.bones[sd].head, rig.matrix_world @ rig.pose.bones[sd].tail
            g_v = (et - eh).normalized(); p_c = eh + g_v * 0.012
            hv = ((cam.matrix_world.translation - p_c).normalized() + (cl.matrix_world.translation - p_c).normalized()).normalized()
            angs.append(math.degrees(math.acos(max(-1.0, min(1.0, float(g_v.dot(hv)))))))
        cl_ang1198 = min(angs)
    max_crown_y = -9.0
    for f in (45, 60, 75, 83, 548, 555, 562):
        sc.frame_set(f); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        h_pt = Vector(C_mod.HERO_CROWN_ACT1) + Vector((0.0, 0.0, 0.05))
        if hair is not None and hasattr(hair.evaluated_get(deps).data, "attributes") and "position" in hair.evaluated_get(deps).data.attributes:
            eh = hair.evaluated_get(deps); pa = eh.data.attributes["position"]
            arr = np.empty(len(pa.data) * 3, np.float32); pa.data.foreach_get("vector", arr); arr = arr.reshape(-1, 3)
            h_pt = eh.matrix_world @ Vector(arr[int(np.argmax(arr[:, 2]))]) + Vector((0.0, 0.0, 0.045))
        max_crown_y = max(max_crown_y, 2.0 * world_to_camera_view(sc, cam, h_pt)[1] - 1.0)
    verts_1b = 0
    for f in (85, 114, 145, 177):
        sc.frame_set(f); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        for ob in (body, shirt):
            eb = ob.evaluated_get(deps); m = eb.to_mesh()
            verts_1b += sum(1 for v in m.vertices for ux, vy, dz in (world_to_camera_view(sc, cam, eb.matrix_world @ v.co),) if dz > 0 and -1.0 <= 2 * ux - 1 <= 1.0 and -1.0 <= 2 * vy - 1 <= 1.0)
            eb.to_mesh_clear()
    sc.frame_set(492); bpy.context.view_layer.update(); vc = bpy.data.objects.get("P27_Giant_VCradle")
    vc_gap = (float(BVHTree.FromObject(vc, bpy.context.evaluated_depsgraph_get()).find_nearest(vc.matrix_world.inverted() @ g_obj.matrix_world.translation)[3]) - C_mod.R_GIANT) * 1000.0 if vc else 0.0
    sc.frame_set(C_mod.TOTAL_FRAMES); bpy.context.view_layer.update()
    ok = (
        not smear_fails and mb_pos == "START" and (y85 > y84) and abs(x85_ndc) <= 0.90 and x195_ndc > 1.05
        and not riser_hits and not rw_vis_392 and rw_max_a <= 0.14 and rw_mush_max == 0.0 and rw_rfront <= 4.65
        and ball_x960 <= 0.84 and not bul_occl and max(rh_dw, rh_dp) < 0.020 and -2.5 <= palm_g <= 4.0
        and fl_max <= 0.65 and key_1198 <= 52.0 and not front_gl and eye_lw <= 0.04 and eye_sp <= 0.02 and pupil_max == 0.0 and cl_ang1198 >= 20.0
        and max_crown_y <= 0.84 and verts_1b == 0 and vc_gap >= -0.5
    )
    print(f"[S3-27 QA6 PROBE {'PASS' if ok else 'FAIL'}] smear=({max_dloc:.4f}m,{max_drot:.2f}deg,mb={mb_pos}) | rw=(vis392={rw_vis_392},a={rw_max_a:.2f},mush={rw_mush_max:.3f},rF={rw_rfront:.2f}mm) | cut=(ballX960={ball_x960:.3f},bul_occl={len(bul_occl)}) | rh93->94=({rh_dw*100:.2f}cm,{rh_dp*100:.2f}cm,palm={palm_g:+.1f}mm) | climax=(key1198={key_1198:.1f}W,fl={fl_max:.2f}W,fGl={front_gl},eyeLW={eye_lw:.3f},sp={eye_sp:.2f},pup={pupil_max:.2f},clH={cl_ang1198:.1f}deg) | crown={max_crown_y:+.3f} 1B={verts_1b} vc={vc_gap:+.1f}mm", flush=True)
    return 0 if ok else 1
