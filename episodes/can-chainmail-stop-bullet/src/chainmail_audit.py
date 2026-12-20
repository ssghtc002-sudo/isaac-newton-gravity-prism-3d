"""chainmail_audit.py — Dry-run telemetry & V13 material/lighting/bubble QA invariants for S3-08 (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import chainmail_contract as C


def _eval_lp(sock: Any, env: dict[str, float]) -> float:
    nd = sock.node
    if nd.type == "LIGHT_PATH":
        return env.get(sock.name, 0.0)
    if nd.type == "MATH":
        a = _eval_lp(nd.inputs[0].links[0].from_socket, env) if nd.inputs[0].is_linked else float(nd.inputs[0].default_value)
        b = _eval_lp(nd.inputs[1].links[0].from_socket, env) if nd.inputs[1].is_linked else float(nd.inputs[1].default_value)
        v = a * b if nd.operation == "MULTIPLY" else (a - b if nd.operation == "SUBTRACT" else (max(a, b) if nd.operation == "MAXIMUM" else (1.0 if a > b else 0.0)))
        return max(0.0, min(1.0, v)) if nd.use_clamp else v
    return 0.0


def _eval_bubble_em(sock: Any, fresnel: float, dot_key: float) -> float:
    nd = sock.node
    if nd.type == "LAYER_WEIGHT":
        return fresnel
    if nd.type == "VECT_MATH" and nd.operation == "DOT_PRODUCT":
        return dot_key
    if nd.type == "NEW_GEOMETRY":
        return 0.0  # Frontfacing (Backfacing=0)
    if nd.type == "MAP_RANGE":
        v = _eval_bubble_em(nd.inputs["Value"].links[0].from_socket, fresnel, dot_key)
        lo, hi = float(nd.inputs["From Min"].default_value), float(nd.inputs["From Max"].default_value)
        t = max(0.0, min(1.0, (v - lo) / max(1e-6, hi - lo)))
        if nd.interpolation_type == "SMOOTHSTEP":
            t = t * t * (3.0 - 2.0 * t)
        return float(nd.inputs["To Min"].default_value) + t * (float(nd.inputs["To Max"].default_value) - float(nd.inputs["To Min"].default_value))
    if nd.type == "MIX":
        return float(nd.inputs[2].default_value)
    if nd.type == "MATH":
        a = _eval_bubble_em(nd.inputs[0].links[0].from_socket, fresnel, dot_key) if nd.inputs[0].is_linked else float(nd.inputs[0].default_value)
        b = _eval_bubble_em(nd.inputs[1].links[0].from_socket, fresnel, dot_key) if nd.inputs[1].is_linked else float(nd.inputs[1].default_value)
        if nd.operation == "MULTIPLY":
            v = a * b
        elif nd.operation == "SUBTRACT":
            v = a - b
        elif nd.operation == "POWER":
            v = max(0.0, a) ** b
        else:
            v = a + b
        return max(0.0, min(1.0, v)) if nd.use_clamp else v
    return 0.0


def audit_scene_materials(scene: Any) -> list[str]:
    """Verify ALL V8..V13 P0/P1/P2 invariants: Glock hierarchy & scoped lights, 0995 bubbles, gel, hero rings, HDRI."""
    errs: list[str] = []
    pistol_meshes = [o for o in bpy.data.objects if o.type == "MESH" and "pistol" in o.name.lower()]
    if not pistol_meshes:
        return ["missing Hero_Pistol_Glock9mm"]
    for pm in pistol_meshes:
        slots = [m.name if m else "" for m in pm.data.materials]
        print(f"  [V8 Glock Audit] {pm.name}: polys={len(pm.data.polygons)} slots={slots}", flush=True)
        if slots != ["Mat_CM_Pistol_Slide", "Mat_CM_Pistol_Poly"]:
            errs.append(f"{pm.name}_slots={slots}")
        if sum(1 for poly in pm.data.polygons if poly.material_index not in (0, 1)):
            errs.append(f"{pm.name}_bad_mat_idx")
    if [m.name for m in bpy.data.materials if m.name in ("Glock", "Material")]:
        errs.append("stray_glb_mats")

    # 2. Hero_Ring_A & Hero_Ring_B volcanic stress: peak at f=695 in [4.6, 5.2], limb in [0.25, 0.55], 0.0 at f=36
    m_h2 = bpy.data.materials.get("Mat_CM_Hero_TwoRings")
    for r_nm in ("Hero_Ring_A", "Hero_Ring_B"):
        ro = bpy.data.objects.get(r_nm)
        if not ro or [m.name for m in ro.data.materials] != ["Mat_CM_Hero_TwoRings"]:
            errs.append(f"{r_nm}_bad_mat")
    if m_h2:
        v_st = next((n for n in m_h2.node_tree.nodes if n.name == "TwoRingStress"), None)
        mr_st = next((n for n in m_h2.node_tree.nodes if n.type == "MAP_RANGE" and 4.5 <= n.inputs["To Max"].default_value <= 5.6), None)
        scene.frame_set(695)
        st_695 = float(v_st.outputs[0].default_value) if v_st else 0.0
        peak_em_695 = st_695 * (float(mr_st.inputs["To Max"].default_value) if mr_st else 0.0)
        limb_em_695 = st_695 * (float(mr_st.inputs["To Min"].default_value) if mr_st else 0.0)
        scene.frame_set(36)
        st_36 = float(v_st.outputs[0].default_value) if v_st else 1.0
        print(f"  [V9 HeroRings Audit] f=695 stress={st_695:.3f} peak={peak_em_695:.2f} limb={limb_em_695:.2f} | f=36={st_36:.3f}", flush=True)
        if not (4.6 <= peak_em_695 <= 5.2 and 0.25 <= limb_em_695 <= 0.55) or st_36 > 1e-4:
            errs.append(f"hero_rings_em695=({limb_em_695:.2f}..{peak_em_695:.2f}),st36={st_36:.3f}")

    # 3. Crystal-clear golden honey gel: Transmission>=0.99, VolumeAbsorption in [3.0, 4.8], VolumeScatter==0
    m_gel = bpy.data.materials.get("Mat_CM_Ballistic_Gel")
    if m_gel:
        bsdf_g = next((n for n in m_gel.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        va = next((n for n in m_gel.node_tree.nodes if n.type == "VOLUME_ABSORPTION"), None)
        vs_cnt = sum(1 for n in m_gel.node_tree.nodes if n.type == "VOLUME_SCATTER")
        tr_w = float(bsdf_g.inputs["Transmission Weight"].default_value) if bsdf_g else 0.0
        va_d = float(va.inputs["Density"].default_value) if va else 0.0
        print(f"  [V8 Gel Audit] Trans={tr_w:.2f} VolAbs_Density={va_d:.2f} VolScatter_nodes={vs_cnt}", flush=True)
        if not (tr_w >= 0.99 and 3.0 <= va_d <= 4.8 and vs_cnt == 0):
            errs.append(f"gel_spec(tr={tr_w:.2f},abs={va_d:.2f},sct={vs_cnt})")

    # 4. V13 GelCavity/GelBubble bypass + 0995 bubble radii/bounds/em + 0588 Glock value hierarchy & scoped lights
    m_br = bpy.data.materials.get("Mat_CM_Brand_Engrave")
    b_br = next((n for n in m_br.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m_br else None
    if b_br and b_br.inputs["Emission Strength"].default_value > 1e-4:
        errs.append(f"brand_emission={b_br.inputs['Emission Strength'].default_value:.3f}")
    for mn in ("Mat_CM_Gel_Cavity", "Mat_CM_Gel_Bubble"):
        mm = bpy.data.materials.get(mn)
        has_pr = any(n.type == "BSDF_PRINCIPLED" for n in mm.node_tree.nodes) if mm else True
        gl_n = next((n for n in mm.node_tree.nodes if n.type == "BSDF_GLOSSY"), None) if mm else None
        mx_b = mm.node_tree.nodes.get("GelInteriorBypassMix") if mm else None
        f_sock = mx_b.inputs["Fac"].links[0].from_socket if (mx_b and mx_b.inputs["Fac"].is_linked) else None
        b_dr = _eval_lp(f_sock, {"Is Transmission Ray": 1.0, "Is Glossy Ray": 1.0, "Ray Depth": 1.0, "Transmission Depth": 1.0}) if f_sock else 1.0
        b_ds = _eval_lp(f_sock, {"Is Transmission Ray": 1.0, "Is Glossy Ray": 0.0, "Ray Depth": 1.0, "Transmission Depth": 1.0}) if f_sock else 1.0
        b_tir = _eval_lp(f_sock, {"Is Transmission Ray": 0.0, "Is Glossy Ray": 1.0, "Ray Depth": 2.0, "Transmission Depth": 1.0}) if f_sock else 0.0
        gl_r = float(gl_n.inputs["Roughness"].default_value) if gl_n else 1.0
        print(f"  [V13 {mn}] diffuse_principled={has_pr} glossy_rough={gl_r:.3f} bypass(rough={b_dr:.1f}, smooth={b_ds:.1f}, TIR={b_tir:.1f})", flush=True)
        if not ((not has_pr) and gl_r <= 0.14 and b_dr == 0.0 and b_ds == 0.0 and b_tir == 1.0):
            errs.append(f"{mn}_v13(pr={has_pr},glr={gl_r:.3f},dr={b_dr},ds={b_ds},tir={b_tir})")

    scene.frame_set(995)
    bpy.context.view_layer.update()
    dg_995 = bpy.context.evaluated_depsgraph_get()
    cav = bpy.data.objects.get("Hero_Gel_Cavitation_Tunnel")
    bubs = sorted((o for o in bpy.data.objects if o.name.startswith("Hero_Gel_Bubble_")), key=lambda o: o.name)
    vis_bubs = sum(1 for b in bubs if (not b.hide_render) and b.scale.x >= 0.99)
    b_rz_mm, b_asp, b_ok = [], [], True
    bx_995 = C.bullet_nose_x(995.0)
    for b in bubs:
        be = b.evaluated_get(dg_995)
        wpts = [be.matrix_world @ Vector(c) for c in be.bound_box]
        xs, ys, zs = [p.x for p in wpts], [p.y for p in wpts], [p.z for p in wpts]
        dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
        b_rz_mm.append(0.5 * dz * 1000.0)
        b_asp.append(dx / max(1e-9, dz))
        if not (C.GEL_X0 < min(xs) and max(xs) < bx_995 and max(abs(min(ys)), abs(max(ys))) < C.GEL_HALF_Y and C.GEL_Z0 < min(zs) and max(zs) < C.GEL_Z1):
            b_ok = False
    m_bb = bpy.data.materials.get("Mat_CM_Gel_Bubble")
    em_n = next((n for n in m_bb.node_tree.nodes if n.type == "EMISSION"), None) if m_bb else None
    dk_n = m_bb.node_tree.nodes.get("BubbleKeyDot") if m_bb else None
    es = em_n.inputs["Strength"].links[0].from_socket if (em_n and em_n.inputs["Strength"].is_linked) else None
    bb_em_key = _eval_bubble_em(es, 0.85, 1.0) if es else -1.0
    bb_em_arc = _eval_bubble_em(es, 0.90, 0.75) if es else -1.0
    bb_em_shd = _eval_bubble_em(es, 1.0, -1.0) if es else -1.0
    bb_em_ctr = _eval_bubble_em(es, 0.015, 0.50) if es else -1.0
    print(f"  [V14 f=995 Bubbles] cav_vis={bool(cav and not cav.hide_render)} vis={vis_bubs}/{len(bubs)} r_z_mm=[{min(b_rz_mm):.2f},{max(b_rz_mm):.2f}] dx/dz=[{min(b_asp):.3f},{max(b_asp):.3f}] in_gel_behind_bullet={b_ok} em(key={bb_em_key:.3f},arc={bb_em_arc:.3f},shd={bb_em_shd:.3f},ctr={bb_em_ctr:.4f})", flush=True)
    if not (cav and not cav.hide_render and cav.scale.x > 0.70 and len(bubs) == 28 and vis_bubs == 28 and b_ok and 0.75 <= min(b_rz_mm) and max(b_rz_mm) <= 2.35 and 0.70 <= min(b_asp) and max(b_asp) <= 0.82 and dk_n and bb_em_key > 1.5 and bb_em_arc > 0.5 and abs(bb_em_shd) < 1e-6 and bb_em_ctr < 1e-3):
        errs.append(f"f995_bub(n={len(bubs)},vis={vis_bubs},r={min(b_rz_mm):.2f}..{max(b_rz_mm):.2f},asp={min(b_asp):.3f}..{max(b_asp):.3f},ok={b_ok},em={bb_em_key:.2f}/{bb_em_arc:.2f}/{bb_em_shd:.3f})")

    m_pl, m_sl = bpy.data.materials.get("Mat_CM_Pistol_Poly"), bpy.data.materials.get("Mat_CM_Pistol_Slide")
    b_pl = next((n for n in m_pl.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m_pl else None
    b_sl = next((n for n in m_sl.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m_sl else None
    pl_c = tuple(m_pl.node_tree.nodes["PolyBaseColorAO"].inputs[6].default_value)[:3] if (m_pl and "PolyBaseColorAO" in m_pl.node_tree.nodes) else (0.0, 0.0, 0.0)
    sl_c = tuple(m_sl.node_tree.nodes["SlideBaseColorMix"].inputs[6].default_value)[:3] if (m_sl and "SlideBaseColorMix" in m_sl.node_tree.nodes) else (0.0, 0.0, 0.0)
    pl_spec = float(b_pl.inputs["Specular IOR Level"].default_value) if b_pl else 0.0
    pl_coat = float(b_pl.inputs["Coat Weight"].default_value) if b_pl else 0.0
    pl_em = float(b_pl.inputs["Emission Strength"].default_value) if b_pl else 1.0
    sl_met = float(b_sl.inputs["Metallic"].default_value) if b_sl else 0.0
    gf, gs = bpy.data.objects.get("Glock_Soft_Fill"), bpy.data.objects.get("Glock_Grip_SpecSpot")
    scene.frame_set(588)
    bpy.context.view_layer.update()
    gp = Vector((-0.265, -0.011, -0.055))
    gv = (gf.matrix_world.translation - gp) if gf else Vector((0.0, -1.0, 0.0))
    gf_fwd = (gf.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized() if gf else Vector((0.0, 1.0, 0.0))
    gf_norm = math.pi * (math.sin(0.5 * getattr(gf.data, "spread", math.pi)) ** 2) if gf else math.pi
    gf_irr = (float(gf.data.energy) * gf_fwd.dot(-gv.normalized()) * Vector((0.0, -1.0, 0.0)).dot(gv.normalized()) / (max(0.05, gf_norm) * gv.length_squared)) if gf else 0.0
    pl_alb, sl_alb = sum(pl_c) / 3.0, sum(sl_c) / 3.0
    pl_lum = pl_alb * gf_irr / math.pi
    print(f"  [V13 Glock Audit] Poly={tuple(round(x, 4) for x in pl_c)} Spec={pl_spec:.2f} Coat={pl_coat:.2f} Em={pl_em:.2f} | Slide={tuple(round(x, 3) for x in sl_c)} Met={sl_met:.2f} | gf_irr={gf_irr:.2f}W/m2 poly_lum={pl_lum:.4f} gs_vDiff={gs.visible_diffuse if gs else None}", flush=True)
    if not (all(0.012 <= c <= 0.020 for c in pl_c) and all(0.14 <= c <= 0.17 for c in sl_c) and sl_alb > pl_alb * 8.0 and 0.55 <= pl_spec <= 0.62 and 0.04 <= pl_coat <= 0.08 and pl_em == 0.0 and sl_met >= 0.90 and 1.8 <= gf_irr <= 2.8 and 0.010 <= pl_lum <= 0.016 and gs and not gs.visible_diffuse and gs.visible_glossy):
        errs.append(f"glock_v13(pl={pl_c},sl={sl_c},irr={gf_irr:.2f},lum={pl_lum:.4f})")
    for l_nm in ("Glock_Soft_Fill", "Glock_Grip_SpecSpot", "Muzzle_Grip_Bounce_2800K"):
        lo = bpy.data.objects.get(l_nm)
        scene.frame_set(588)
        e588 = float(lo.data.energy) if lo else -1.0
        e_lock = max((scene.frame_set(fl) or float(lo.data.energy) for fl in (36, 135, 265, 435, 695, 772, 995)), default=-1.0) if lo else -1.0
        print(f"  [V13 GlockLight Audit] {l_nm}: f=588={e588:.2f}W | max(locked)={e_lock:.4f}W", flush=True)
        if not (0.0 < e588 <= 2.5 and abs(e_lock) < 1e-4):
            errs.append(f"{l_nm}(f588={e588:.2f},lock={e_lock:.4f})")

    # 5. Blade sparks Z, tip_heat on C-halves, bullet_x772 < GEL_X0, shock vis, gorget rough & HDRI
    scene.frame_set(265)
    bpy.context.view_layer.update()
    sparks_z = [o.matrix_world.translation.z for o in bpy.data.objects if o.name.startswith("Hero_Blade_Spark_")]
    if sparks_z and (min(sparks_z) < -0.045 or max(sparks_z) > 0.096):
        errs.append(f"blade_sparks_z=[{min(sparks_z):+.3f},{max(sparks_z):+.3f}]")
    c_halves = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith("Hero_Ring_Snap_") or o.name.startswith("Hero_Breach_Rim_Torn_"))]
    missing_th = [o.name for o in c_halves if "tip_heat" not in o.data.attributes]
    bx_772, shock = C.bullet_nose_x(772.0), bpy.data.objects.get("Hero_Bullet_ShockCone")
    scene.frame_set(588)
    s588 = (not shock.hide_render) if shock else False
    scene.frame_set(36)
    s36 = (not shock.hide_render) if shock else False
    if len(c_halves) < 8 or missing_th:
        errs.append(f"tip_heat_missing={missing_th}")
    if bx_772 >= C.GEL_X0 or s588 or not s36:
        errs.append(f"breach_shock(x772={bx_772:+.4f},s36={s36},s588={s588})")
    m_gor = bpy.data.materials.get("Mat_CM_Gorget_Steel")
    bg = next((n for n in m_gor.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m_gor else None
    if bg and not (0.30 <= bg.inputs["Roughness"].default_value <= 0.36):
        errs.append(f"gorget_rough={bg.inputs['Roughness'].default_value:.2f}")
    if not any("studio_small_09" in n.image.name for n in scene.world.node_tree.nodes if n.type == "TEX_ENVIRONMENT" and n.image):
        errs.append("hdri_not_studio_small_09")
    return errs


def print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    bullet = built["weapons"]["bullet"]
    ring_a = built["mail"]["hero_rings"][0]
    pry_kb = ring_a.data.shape_keys.key_blocks["PryOpen"]
    tent_kb = built["mail"]["macro_patch"].data.shape_keys.key_blocks["BulletTent"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    b_dims = bullet.dimensions
    area_bad = [
        o.name for o in bpy.data.objects
        if o.type == "LIGHT" and o.data.type == "AREA" and (o.visible_camera or o.visible_glossy or o.visible_transmission)
    ]
    mat_errs = audit_scene_materials(scene)
    pistol = bpy.data.objects["Hero_Pistol_Glock9mm"]
    n_sl = sum(1 for p in pistol.data.polygons if p.material_index == 0)
    n_pl = sum(1 for p in pistol.data.polygons if p.material_index == 1)
    brand_obj = bpy.data.objects.get("Hero_Gorget_Brand_GOYAL_S_MO")
    brand_bb = [brand_obj.matrix_world @ Vector(c) for c in brand_obj.bound_box] if brand_obj else []
    bx_rng = (min(p.x for p in brand_bb), max(p.x for p in brand_bb)) if brand_bb else (0.0, 0.0)
    by_min = min(p.y for p in brand_bb) if brand_bb else 0.0
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | {len(built['materials'])} mats | "
        f"glock(slide={n_sl},poly={n_pl}) | bullet_mm=({b_dims.x*1000:.1f}x{b_dims.y*1000:.1f}x{b_dims.z*1000:.1f}) | "
        f"brand_X=[{bx_rng[0]:.3f},{bx_rng[1]:.3f}] Y_min={by_min:.3f} | bad_area={len(area_bad)} | mat_errs={mat_errs} ===",
        flush=True,
    )
    ray_occlusions, brand_occlusions = 0, 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, vec.length - 0.02))
        if hit and hit_obj is not None and not hit_obj.name.startswith("Hero_"):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        if f in (135, 265, 435, 588, 995):
            for dx in (-0.044, -0.022, 0.0, 0.022, 0.044):
                bpt = Vector((C.BRAND_POS[0] + dx, C.BRAND_POS[1] - 0.004, C.BRAND_POS[2]))
                bvec = bpt - orig
                bhit, _bloc, _bn, _bi, bobj, _bm = scene.ray_cast(dg, orig, bvec.normalized(), distance=max(0.05, bvec.length - 0.008))
                if bhit and bobj is not None and bobj.name not in ("Hero_Gorget_Brand_GOYAL_S_MO", "Hero_Steel_Gorget"):
                    brand_occlusions += 1
                    print(f"  [BRAND_OCCLUDED f={f} dx={dx:+.3f}] blocked by {bobj.name}", flush=True)
        print(
            f"  [f={f:4d}] bullet_x={bullet.location.x:+.4f} vis={not bullet.hide_render!s:5s} "
            f"wave={C.blade_wave_progress(f):.2f} stress={C.two_ring_stress(f):.2f} "
            f"rivet={C.rivet_snap_progress(f):.2f} pry={pry_kb.value:.2f} tent={tent_kb.value:.2f} gel={C.gel_tunnel_progress(f):.2f} "
            f"cam=({orig.x:+.3f},{orig.y:+.3f},{orig.z:+.3f})",
            flush=True,
        )
    print(
        f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} | brand_occlusions={brand_occlusions} | "
        f"bad_area_lights={len(area_bad)} | mat_errs={len(mat_errs)} ===",
        flush=True,
    )
    return 0 if (ray_occlusions == 0 and brand_occlusions == 0 and not area_bad and not mat_errs) else 1
