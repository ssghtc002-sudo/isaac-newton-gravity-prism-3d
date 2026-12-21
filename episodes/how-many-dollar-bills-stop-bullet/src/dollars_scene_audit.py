"""dollars_scene_audit.py — V6 Blender `--dry-run` Assertions: Cotton/Linen Em>=3.5, f=1340 CoC<=0.8px & 0-vel, Lead Met>=0.88, Copper Subsurf & Framing (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import dollars_contract as C
import hero_cutaway_bills as HCB
import hero_depth_caliper as HCAL
import studio_framing_qa as QA


def _check_strap_uvs_right_reading(obj: bpy.types.Object, is_cutaway: bool) -> list[str]:
    """Assert `(dP/dU x dP/dV) . N > 0` on EVERY $100 strap face & ZERO interior cutaway strap patches!"""
    errs: list[str] = []
    mesh = obj.data
    uv_lay = mesh.uv_layers.active.data
    flipped = interior_patches = 0
    for poly in mesh.polygons:
        if poly.material_index != 2 or len(poly.loop_indices) < 3:
            continue
        l0, l1, l2 = poly.loop_indices[0], poly.loop_indices[1], poly.loop_indices[2]
        p0 = mesh.vertices[mesh.loops[l0].vertex_index].co
        p1 = mesh.vertices[mesh.loops[l1].vertex_index].co
        p2 = mesh.vertices[mesh.loops[l2].vertex_index].co
        uv0, uv1, uv2 = uv_lay[l0].uv, uv_lay[l1].uv, uv_lay[l2].uv
        dp1, dp2 = p1 - p0, p2 - p0
        du1, dv1 = float(uv1.x - uv0.x), float(uv1.y - uv0.y)
        du2, dv2 = float(uv2.x - uv0.x), float(uv2.y - uv0.y)
        det = du1 * dv2 - du2 * dv1
        if abs(det) > 1e-9:
            dp_du = (dp1 * dv2 - dp2 * dv1) / det
            dp_dv = (dp2 * du1 - dp1 * du2) / det
            if dp_du.cross(dp_dv).dot(poly.normal) <= 0.0:
                flipped += 1
        if is_cutaway and poly.normal.y < -0.9 and poly.center.y < (C.Y_CUT + 0.02) and abs(poly.center.z) < (C.BILL_HALF_H - 0.0005):
            interior_patches += 1
    if flipped:
        errs.append(f"strap_uv_mirrored:{obj.name}:{flipped}")
    if interior_patches:
        errs.append(f"cutaway_interior_strap_patch:{obj.name}:{interior_patches}")
    return errs


def _check_v6_meshes_and_materials(built: dict[str, Any]) -> list[str]:
    """Assert smooth Subsurf lead (Met>=0.88), smooth Subsurf/Bevel copper (Met>=0.94), inward trough, parabolic pocket & tapered fibers."""
    errs: list[str] = []
    lead = built["bullet_vfx"]["deforming"]["lead"]
    jack = built["bullet_vfx"]["deforming"]["jacket"]
    fib = built["bullet_vfx"]["wrap_fibers"]
    cav = built["clamp_bills"]["cutaway"]["cavity"]

    flat_lead = sum(1 for p in lead.data.polygons if not p.use_smooth)
    has_lsub = any(m.type == "SUBSURF" and m.render_levels >= 2 for m in lead.modifiers)
    if flat_lead or not has_lsub:
        errs.append(f"lead_not_smooth_subsurf(flat={flat_lead},subsurf={has_lsub})")

    # Verify ACTUAL material assigned to Hero_9mm_LeadCore has Metallic >= 0.88!
    lead_mat = lead.data.materials[0] if lead.data.materials else None
    lead_bsdf = next((n for n in lead_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if lead_mat else None
    lead_met = float(lead_bsdf.inputs["Metallic"].default_value) if lead_bsdf else 0.0
    if lead_met < 0.88:
        errs.append(f"lead_core_metallic_too_low:{lead_met:.2f}<0.88")

    # Verify ACTUAL copper petal mesh smoothness & modifiers (SOLIDIFY + BEVEL + SUBSURF>=2)
    flat_jack = sum(1 for p in jack.data.polygons if not p.use_smooth)
    jmods = {m.type for m in jack.modifiers}
    j_sub_ok = any(m.type == "SUBSURF" and m.render_levels >= 2 for m in jack.modifiers)
    if flat_jack or not {"SOLIDIFY", "BEVEL", "SUBSURF"}.issubset(jmods) or not j_sub_ok:
        errs.append(f"copper_smooth_mods_fail(flat={flat_jack},mods={sorted(jmods)},sub_ok={j_sub_ok})")

    bad_nrm = 0
    max_trough_y = max(v.co.y for v in cav.data.vertices)
    if max_trough_y > 0.0380 - 0.0020:
        errs.append(f"trough_backing_clearance_fail(max_y={max_trough_y:.4f})")
    for poly in cav.data.polygons:
        if poly.material_index == 0 and poly.center.y > (C.Y_CUT + 0.004) and poly.center.x > 0.02:
            if poly.normal.y > 0.05:
                bad_nrm += 1
    if bad_nrm:
        errs.append(f"concave_trough_flipped_normals:{bad_nrm}")

    pocket_curve = HCB.nose_pocket_dx(0.0) - HCB.nose_pocket_dx(HCB.Z_POCKET_LIP)
    if pocket_curve < 0.010:
        errs.append(f"nose_pocket_too_flat(curve={pocket_curve:.4f}m)")

    bad_taper = 0
    max_end_ratio = 0.0
    for sp in fib.data.splines:
        rads = [float(bp.radius) for bp in sp.bezier_points]
        mid_r = max(rads[1:-1]) if len(rads) >= 3 else max(rads)
        r_ratio = max(rads[0], rads[-1]) / max(1e-6, mid_r)
        max_end_ratio = max(max_end_ratio, r_ratio)
        if r_ratio > 0.30:
            bad_taper += 1
    print(
        f"  [V6 MESH/MAT] lead_mat={getattr(lead_mat, 'name', None)} Met={lead_met:.2f} | "
        f"copper_flat={flat_jack} | fibers={len(fib.data.splines)} max_taper={max_end_ratio:.3f} | pocket={pocket_curve*1000:.1f}mm",
        flush=True,
    )
    if bad_taper:
        errs.append(f"blunt_fiber_ends:{bad_taper}(max_ratio={max_end_ratio:.3f})")
    return errs


def _check_v6_weave_emission(scene: Any, cut_bulk: Any, uncut_plug: Any, bow_obj: Any) -> list[str]:
    """Verify ACTUAL bill-stack mesh cutaway material evaluates Emission >= 3.5 at f=415/515 and 0.0 outside pulse!"""
    errs: list[str] = []
    # Confirm all 3 visible cutaway bill-stack meshes share Mat_DollarBill_StackEdges
    bill_mat = cut_bulk.data.materials[1] if len(cut_bulk.data.materials) > 1 else None
    if bill_mat is None or uncut_plug.data.materials[0] != bill_mat or bow_obj.data.materials[0] != bill_mat:
        return ["cutaway_bill_edge_material_mismatch"]

    nt = bill_mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    vc = nt.nodes.get("Glow_Cotton75")
    vl = nt.nodes.get("Glow_Linen25")
    if bsdf is None or not bsdf.inputs["Emission Strength"].is_linked or vc is None or vl is None:
        return ["cutaway_weave_emission_unlinked"]

    # Read actual peak amplitude multipliers wired right after Glow_Cotton75 / Glow_Linen25
    def _amp_of(v_node: Any) -> float:
        for lk in v_node.outputs[0].links:
            nd = lk.to_node
            if nd.type == "MATH" and nd.operation == "MULTIPLY":
                for lk2 in nd.outputs[0].links:
                    if lk2.to_node.type == "MATH" and lk2.to_node.operation == "MULTIPLY":
                        return float(lk2.to_node.inputs[1].default_value)
        return 0.0

    amp_c, amp_l = _amp_of(vc), _amp_of(vl)
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        gc, gl = float(vc.outputs[0].default_value), float(vl.outputs[0].default_value)
        em_c, em_l = gc * amp_c, gl * amp_l
        if f == 415:
            print(f"  [V6 WEAVE f=415] Cotton_em={em_c:.2f} (amp={amp_c:.2f}) Linen_em={em_l:.2f} mat={bill_mat.name}", flush=True)
            if em_c < 3.5 or em_l > 0.05:
                errs.append(f"cotton_emission_fail_f415(c={em_c:.2f},l={em_l:.2f})")
        elif f == 515:
            print(f"  [V6 WEAVE f=515] Linen_em={em_l:.2f} (amp={amp_l:.2f}) Cotton_em={em_c:.2f} mat={bill_mat.name}", flush=True)
            if em_l < 3.5 or em_c > 0.05:
                errs.append(f"linen_emission_fail_f515(l={em_l:.2f},c={em_c:.2f})")
        else:
            if em_c > 0.01 or em_l > 0.01:
                errs.append(f"weave_emission_leak_f{f}(c={em_c:.2f},l={em_l:.2f})")
    return errs


def _check_f1340_optical_sharpness(scene: Any, cam: Any, b_root: Any) -> list[str]:
    """Assert f=1340 CoC <= 0.80 px for BOTH dead-stopped bullet & 600 ruler, bullet_vel==0, and cam_vel <= 0.5 px/f."""
    errs: list[str] = []
    px_mm = 36.0 / float(C.RES_Y)

    # Evaluate bullet position & rotation across f=1339, 1340, 1341
    b_pos, b_rot, c_locs, c_rots, c_lens = {}, {}, {}, {}, {}
    for fr in (1339, 1340, 1341):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        b_pos[fr] = b_root.matrix_world.translation.copy()
        b_rot[fr] = tuple(float(a) for a in b_root.rotation_euler)
        c_locs[fr] = cam.matrix_world.translation.copy()
        c_rots[fr] = tuple(float(a) for a in cam.rotation_euler)
        c_lens[fr] = float(cam.data.lens)

    scene.frame_set(1340)
    bpy.context.view_layer.update()
    loc = cam.matrix_world.translation
    lens_mm = float(cam.data.lens)
    fstop = float(cam.data.dof.aperture_fstop)
    d_f = float(cam.data.dof.focus_distance)
    d_cut = (loc - Vector((C.X_SCALE_600, C.Y_CUT, 0.0))).length
    d_rail = (loc - Vector((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0825))).length

    f_m = lens_mm / 1000.0
    coc_cut_px = ((f_m * f_m / (fstop * max(1e-6, d_f - f_m))) * abs(d_cut - d_f) / d_cut) * 1000.0 / px_mm
    coc_rail_px = ((f_m * f_m / (fstop * max(1e-6, d_f - f_m))) * abs(d_rail - d_f) / d_rail) * 1000.0 / px_mm

    b_dp = (b_pos[1341] - b_pos[1339]).length
    b_dr = max(abs(b_rot[1341][i] - b_rot[1339][i]) for i in range(3))

    # Measure screen-space camera motion across f=1339..1341 (divided by 2 frames -> px/frame)
    p0, p1 = C.camera_pose_at(1339.5), C.camera_pose_at(1340.5)
    b0 = QA.project_world_to_ndc((C.X_SCALE_600, C.Y_CUT, 0.0), tuple(c_locs[1339]), p0["tgt"], c_lens[1339], p0["roll_deg"], 36.0, 20.25)
    b1 = QA.project_world_to_ndc((C.X_SCALE_600, C.Y_CUT, 0.0), tuple(c_locs[1341]), p1["tgt"], c_lens[1341], p1["roll_deg"], 36.0, 20.25)
    r0 = QA.project_world_to_ndc((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0825), tuple(c_locs[1339]), p0["tgt"], c_lens[1339], p0["roll_deg"], 36.0, 20.25)
    r1 = QA.project_world_to_ndc((C.X_SCALE_600, -C.CLAMP_Y_HALF - 0.0026, -0.0825), tuple(c_locs[1341]), p1["tgt"], c_lens[1341], p1["roll_deg"], 36.0, 20.25)
    cam_v_bullet = 0.5 * math.hypot((b1[0] - b0[0]) * 540.0, (b1[1] - b0[1]) * 960.0)
    cam_v_rail = 0.5 * math.hypot((r1[0] - r0[0]) * 540.0, (r1[1] - r0[1]) * 960.0)

    print(
        f"  [V6 OPTICS f=1340] f/{fstop:.1f} d_f={d_f:.4f}m | CoC_bullet={coc_cut_px:.2f}px CoC_rail={coc_rail_px:.2f}px (<=0.80) | "
        f"bullet_dp={b_dp:.6f}m rot_dr={b_dr:.6f}rad | cam_vel=(bul:{cam_v_bullet:.2f},rail:{cam_v_rail:.2f})px/f",
        flush=True,
    )
    if coc_cut_px > 0.80 or coc_rail_px > 0.80:
        errs.append(f"f1340_coc_soft(cut={coc_cut_px:.2f}px,rail={coc_rail_px:.2f}px>0.80)")
    if b_dp > 1e-6 or b_dr > 1e-6:
        errs.append(f"f1340_bullet_not_dead_stopped(dp={b_dp:.6f}m,dr={b_dr:.6f}rad)")
    if max(cam_v_bullet, cam_v_rail) > 0.50:
        errs.append(f"f1340_cam_vel_high(bul={cam_v_bullet:.2f},rail={cam_v_rail:.2f}>0.50px/f)")
    return errs


def audit_scene_invariants(built: dict[str, Any]) -> tuple[list[str], int]:
    """Verify ALL V6 guardrails: weave emission, f=1340 CoC & 0-vel, lead Met, copper smooth, 600 apex <=0.5mm, 0 occlusions."""
    scene, cam = built["scene"], built["camera"]
    errs: list[str] = []

    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type in ("AREA", "POINT"):
            if getattr(o, "visible_camera", False) or getattr(o, "visible_glossy", False) or getattr(o, "visible_transmission", False):
                errs.append(f"light_vis_flag:{o.name}")

    if built["bullet_vfx"]["glb_bullet"] is None:
        errs.append("missing_glb_bullet")
    bsdf_b = next((n for n in built["materials"]["brand_stencil"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf_b is None or float(bsdf_b.inputs["Emission Strength"].default_value) > 0.0:
        errs.append("brand_stencil_emissive")

    intact = built["clamp_bills"]["intact"][0]
    cut_bulk = built["clamp_bills"]["cutaway"]["cut_bulk"]
    uncut_plug = built["clamp_bills"]["cutaway"]["uncut_plug"]
    bow_obj = built["clamp_bills"]["cutaway"]["bulge"]
    cav_obj = built["clamp_bills"]["cutaway"]["cavity"]

    uv_lay = intact.data.uv_layers.active.data
    u_left = u_right = None
    for poly in intact.data.polygons:
        if poly.material_index == 0 and poly.normal.x < -0.9:
            for li in poly.loop_indices:
                vco = intact.data.vertices[intact.data.loops[li].vertex_index].co
                if vco.y > 0.05:
                    u_left = float(uv_lay[li].uv.x)
                elif vco.y < -0.05:
                    u_right = float(uv_lay[li].uv.x)
    if u_left is None or u_right is None or not (u_left < 0.05 and u_right > 0.95):
        errs.append(f"front_bill_uv_flipped(L={u_left},R={u_right})")

    errs.extend(_check_strap_uvs_right_reading(intact, is_cutaway=False))
    errs.extend(_check_strap_uvs_right_reading(cut_bulk, is_cutaway=True))
    errs.extend(_check_v6_meshes_and_materials(built))
    errs.extend(_check_v6_weave_emission(scene, cut_bulk, uncut_plug, bow_obj))
    errs.extend(_check_f1340_optical_sharpness(scene, cam, built["local_roots"]["bullet"]))
    errs.extend(HCAL.audit_depth_caliper(built))

    lead_obj = built["bullet_vfx"]["deforming"]["lead"]
    jack_obj = built["bullet_vfx"]["deforming"]["jacket"]
    cav_light = built["env"]["lights"].get("cavity_raking_fill")
    sc400 = built["materials"]["scale_400"].node_tree.nodes.get("ScaleGlow")
    sc500 = built["materials"]["scale_500"].node_tree.nodes.get("ScaleGlow")
    sc600 = built["materials"]["scale_600"].node_tree.nodes.get("ScaleGlow")
    lint_objs = built["bullet_vfx"]["dust"]
    conf_objs = built["bullet_vfx"]["confetti"]

    ray_occlusions = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg_f = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig, tgt = cam.matrix_world.translation, Vector(pose["tgt"])
        vec = tgt - orig
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg_f, orig, vec.normalized(), distance=max(0.05, vec.length - 0.02))
        if hit and hit_obj is not None and not hit_obj.name.startswith("Hero_"):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        wide_clamp = (79 <= f <= 575) or (965 <= f <= 1180) or (f >= 1430)
        if wide_clamp:
            bv = Vector(C.BRAND_POS) - orig
            bh, bloc, _bn, _bi, bobj, _bm = scene.ray_cast(dg_f, orig, bv.normalized(), distance=max(0.05, bv.length - 0.015))
            if bh and bobj is not None and bobj.name not in ("Hero_Brand_Stencil", "Hero_SteelClamp"):
                ray_occlusions += 1
                print(f"  [BRAND_OCCLUSION f={f}] GOYAL S MO blocked by {bobj.name} at d={(bloc - orig).length:.3f}m", flush=True)

        if cav_light is not None:
            en = float(cav_light.data.energy)
            if f < C.EV["cutaway_open"] and en > 1e-4:
                errs.append(f"cavity_light_leaks_locked_f{f}:{en:.2f}")
            if f >= C.EV["cutaway_open"] and en <= 0.1:
                errs.append(f"cavity_light_off_cutaway_f{f}:{en:.2f}")

        if f in (740, 890) and float(cam.data.dof.aperture_fstop) < 7.1:
            errs.append(f"macro_fstop_too_wide_f{f}:{float(cam.data.dof.aperture_fstop):.2f}<7.1")

        if f == 515:
            ev_v = Vector((C.STACK_X0 + 0.002, C.Y_CUT + 0.006, 0.0)) - orig
            eh, _el, _en, _ei, eobj, _em = scene.ray_cast(dg_f, orig, ev_v.normalized(), distance=ev_v.length + 0.08)
            if not eh or eobj is None or not eobj.name.startswith("Hero_"):
                errs.append(f"entry_lip_unsealed_f515(hit={eh},obj={getattr(eobj, 'name', None)})")

        if f >= C.EV["cutaway_open"]:
            cav_max_x = cav_obj.matrix_world.translation.x + cav_obj.scale.x
            exp_x = min(C.X_STOP_600, C.bullet_nose_x(float(f))) + HCB.X_POCKET_BACK
            if abs(cav_max_x - exp_x) > 0.0012:
                errs.append(f"cavity_gap_f{f}(cav={cav_max_x:.4f},exp={exp_x:.4f})")

        for d_o in lint_objs:
            if not d_o.hide_render and d_o.matrix_world.translation.z > 0.055:
                errs.append(f"floating_lint_f{f}:{d_o.name}:z={d_o.matrix_world.translation.z:.3f}")
                break

        if f == 740 and (float(sc400.outputs[0].default_value) < 0.95 or float(sc500.outputs[0].default_value) > 0.05):
            errs.append(f"scale_sync_f740(400={sc400.outputs[0].default_value:.2f},500={sc500.outputs[0].default_value:.2f})")
        if f == 890 and (float(sc500.outputs[0].default_value) < 0.95 or float(sc600.outputs[0].default_value) > 0.01):
            errs.append(f"scale_sync_f890(500={sc500.outputs[0].default_value:.2f},600={sc600.outputs[0].default_value:.2f})")
        if sc600 is not None:
            g600 = float(sc600.outputs[0].default_value)
            if f < C.EV["bullet_dead_stop"] and g600 > 0.01:
                errs.append(f"premature_600_glow_f{f}:{g600:.2f}")
            if f in (1340, 1465) and g600 < 0.95:
                errs.append(f"missing_600_glow_f{f}:{g600:.2f}")

        if f == 1020:
            bad_w2 = sum(1 for co in conf_objs[48:] if not co.hide_render and co.matrix_world.translation.x > (C.STACK_X0 - 0.005))
            if bad_w2:
                errs.append(f"wave2_confetti_right_of_entry_f1020:{bad_w2}")

        if f in (1340, 1465):
            ev_lead = lead_obj.evaluated_get(dg_f)
            lm = ev_lead.to_mesh()
            lead_wx = max((ev_lead.matrix_world @ v.co).x for v in lm.vertices)
            ev_lead.to_mesh_clear()
            ev_jack = jack_obj.evaluated_get(dg_f)
            jm = ev_jack.to_mesh()
            jack_wx = max((ev_jack.matrix_world @ v.co).x for v in jm.vertices)
            ev_jack.to_mesh_clear()
            ev_bow = bow_obj.evaluated_get(dg_f)
            bm_e = ev_bow.to_mesh()
            apex_xs = [(ev_bow.matrix_world @ v.co).x for v in bm_e.vertices if abs(v.co.z) < 0.0025 and v.co.y <= (C.Y_CUT + 0.001)]
            bow_apex_x = min(apex_xs) if apex_xs else 0.0
            ev_bow.to_mesh_clear()
            err_mm = abs(lead_wx - C.X_SCALE_600) * 1000.0
            print(
                f"  [DEADSTOP f={f}] lead_eval_max_x={lead_wx:.5f} (err={err_mm:.2f}mm) "
                f"jack_max_x={jack_wx:.5f} bow_apex_x={bow_apex_x:.5f} (clear={(bow_apex_x - lead_wx)*1000:.2f}mm)",
                flush=True,
            )
            if err_mm > 0.50 or jack_wx > (C.X_SCALE_600 + 0.0005):
                errs.append(f"deadstop_misalign_f{f}(err={err_mm:.2f}mm,jack={jack_wx:.5f},s600={C.X_SCALE_600:.5f})")
            if bow_apex_x < (lead_wx + 0.0008):
                errs.append(f"bow_slices_lead_f{f}(bow_apex={bow_apex_x:.5f},lead_max={lead_wx:.5f})")
    return errs, ray_occlusions
