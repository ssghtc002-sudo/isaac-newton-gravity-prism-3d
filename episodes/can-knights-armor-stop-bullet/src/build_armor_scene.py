"""build_armor_scene.py — Blender 5.3.0 Master Scene Assembler & V4 Automated QA Gate for S3-02 (<= 340 lines)."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import armor_contract as C  # noqa: E402
import armor_env  # noqa: E402
import armor_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_anatomy_torso  # noqa: E402
import hero_armor_rigging as RIG  # noqa: E402
import hero_breastplate  # noqa: E402
import hero_bullet_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.025
    obj.location, obj.hide_render, obj.hide_viewport = loc, True, True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_Armory_Vault", (0.0, 0.0, 0.0), col),
        "stand": _make_empty("Root_Forged_Stand", (0.0, 0.0, 0.0), col),
        "plate": _make_empty("Root_Gothic_Breastplate", (0.0, 0.0, 0.0), col),
        "torso": _make_empty("Root_Anatomy_Torso", (0.0, 0.0, 0.0), col),
        "bullet": _make_empty("Root_Bullet_9mm", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-02 V4 `can-knights-armor-stop-bullet` Blender 5.3 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.50, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    cy = scene.cycles
    cy.transparent_max_bounces, cy.transmission_bounces, cy.max_bounces = 24, 16, 24
    cy.diffuse_bounces, cy.glossy_bounces, cy.volume_bounces = 4, 8, 2
    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.95, glare_size=0.44, glare_strength=0.14, dispersion=0.0, vignette_factor=0.14)
    col = scene.collection
    roots = _create_local_roots(col)
    mats = armor_materials.build_materials(roots)
    env_info, plate_info = armor_env.build_environment(col, mats, roots), hero_breastplate.build_hero_breastplate(col, mats, roots)
    torso_info, bullet_info = hero_anatomy_torso.build_hero_anatomy_torso(col, mats, roots), hero_bullet_vfx.build_hero_bullet_and_vfx(col, mats, roots)
    scene.camera = (cam_obj := cinema_camera.build_cinema_camera(col))
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` V9 assembled in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "roots": roots, "materials": mats, "env": env_info, "plate": plate_info, "torso": torso_info, "bullet": bullet_info, "camera": cam_obj}


def _eval_world_verts(obj: Any, dg: Any) -> list[Vector]:
    eo = obj.evaluated_get(dg)
    me = eo.to_mesh()
    pts = [eo.matrix_world @ v.co for v in me.vertices]
    eo.to_mesh_clear()
    return pts


def _check_dark_mul_nodes(errs: list[str]) -> None:
    """Assert explicit `Mix(RGBA, MULTIPLY, fac=1.0)` dark albedo grading on gambeson, leather & charred oak bench."""
    for mname, nname, max_ch in (("Mat_AR_Gambeson", "GambesonDarkMul", 0.025), ("Mat_AR_Leather_Strap", "LeatherDarkMul", 0.040), ("Mat_AR_Armory_Bench", "IronwoodDarkMul", 0.060)):
        mat = bpy.data.materials.get(mname)
        node = mat.node_tree.nodes.get(nname) if mat else None
        if node is None or node.type != "MIX" or node.data_type != "RGBA" or node.blend_type != "MULTIPLY":
            errs.append(f"missing_dark_mul_{mname}")
            continue
        col = tuple(node.inputs[7].default_value)[:3]
        if abs(node.inputs[0].default_value - 1.0) > 1e-4 or max(col) > max_ch:
            errs.append(f"dark_mul_too_bright_{mname}={col}")
        print(f"  [DARK_MUL_OK] {mname}.{nname}: fac={node.inputs[0].default_value:.2f} mul={tuple(round(c, 4) for c in col)}", flush=True)


def _eval_caps_at(scene: Any, rib: Any, frame: int) -> list[Vector]:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    eo = rib.evaluated_get(dg)
    me = eo.to_mesh()
    caps = [eo.matrix_world @ p.center for p in me.polygons if p.material_index == 1]
    eo.to_mesh_clear()
    return caps


def _check_rib_fractures(scene: Any, rib: Any, errs: list[str]) -> None:
    """Assert Basis marrow caps recessed inside ribs at f=916 + clean >=6.5mm X-Z physical rib breaks at f=986."""
    caps916, recess_mm = _eval_caps_at(scene, rib, 916), []
    for xr, _yr, zr in hero_anatomy_torso.FRACTURE_RIBS:
        pts = [c for c in caps916 if abs(c.z - zr) < 0.016]
        lt, rt = [p for p in pts if p.x < xr], [p for p in pts if p.x >= xr]
        if not lt or not rt:
            errs.append(f"f916_marrow_cap_missing_z{zr:+.3f}")
            continue
        sep_x = (sum(p.x for p in rt) / len(rt)) - (sum(p.x for p in lt) / len(lt))
        recess_mm.append(round(sep_x * 500.0, 2))
        if sep_x < 0.0028:
            errs.append(f"f916_marrow_not_recessed_z{zr:+.3f}({sep_x*500:.2f}mm)")
    print(f"  [BASIS_MARROW_RECESS f=916] caps={len(caps916)} per_side_recess_mm={recess_mm}", flush=True)

    caps, gaps = _eval_caps_at(scene, rib, 986), []
    for _xr, _yr, zr in hero_anatomy_torso.FRACTURE_RIBS:
        pts = [c for c in caps if abs(c.z - zr) < 0.018]
        xm = (sum(p.x for p in pts) / float(len(pts))) if pts else 0.0
        left, right = [p for p in pts if p.x < xm], [p for p in pts if p.x >= xm]
        if not left or not right:
            errs.append(f"rib_split_missing_z{zr:+.3f}")
            continue
        cl, cr = sum(left, Vector()) / float(len(left)), sum(right, Vector()) / float(len(right))
        gap_xz = math.hypot(cr.x - cl.x, cr.z - cl.z)
        gaps.append(gap_xz * 1000.0)
        if gap_xz < 0.0065:
            errs.append(f"rib_gap_too_small_z{zr:+.3f}({gap_xz*1000:.2f}mm)")
    print(f"  [RIB_FRACTURE_XZ_GAPS f=986] caps={len(caps)} gaps_mm={[round(g, 2) for g in gaps]}", flush=True)


def _audit_scene_invariants(scene: Any, built: dict[str, Any]) -> list[str]:
    """Verify V6 strict invariants: recessed f=916 marrow, non-spinning embers, Beat 3 portal cy<=-0.025, 0 clavicle poke."""
    errs: list[str] = []
    banned = ("Brazier_Flame", "Hero_Rib_Stress_Cracks", "Hero_Rib_Fracture_Clefts", "Hero_Plate_Shock_Ripple", "Hero_Rib_Marrow_Cores")
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type in ("AREA", "POINT") and (o.visible_camera or o.visible_transmission):
            errs.append(f"light_visibility_bad={o.name}")
        if o.type == "LIGHT" and o.data.type == "AREA" and o.data.size >= 0.20 and o.visible_glossy:
            errs.append(f"broad_area_light_glossy_on={o.name}(size={o.data.size:.2f})")
        if any(b in o.name for b in banned):
            errs.append(f"banned_object_present={o.name}")

    _check_dark_mul_nodes(errs)
    scene.frame_set(36)
    bpy.context.view_layer.update()
    emb = bpy.data.objects.get("Hero_Bullet_Trail_Embers")
    if emb is None or emb.parent is None or emb.parent.name == "Hero_Bullet_9mm" or abs(emb.parent.rotation_euler.x) > 1e-4:
        errs.append("embers_parent_spinning")
    else:
        print(f"  [EMBER_PARENT_OK f=36] parent={emb.parent.name} rot_x={emb.parent.rotation_euler.x:.4f}", flush=True)

    xr_rad: dict[str, tuple[float, float]] = {}
    for mnm in ("Mat_AR_Breastplate_Steel", "Mat_AR_Gambeson"):
        m_xr = bpy.data.materials.get(mnm)
        ct, rt = (m_xr.node_tree.nodes.get("XRayPortalCenter"), m_xr.node_tree.nodes.get("XRayPortalRadii")) if m_xr else (None, None)
        if ct is None or ct.inputs["Y"].default_value > -0.025 or rt is None:
            errs.append(f"xray_portal_bad_{mnm}")
        else:
            xr_rad[mnm] = (rt.inputs["X"].default_value, rt.inputs["Y"].default_value)
            print(f"  [XRAY_PORTAL_OK] {mnm} cy={ct.inputs['Y'].default_value:+.4f} r={xr_rad[mnm][0]:.3f}/{xr_rad[mnm][1]:.3f}", flush=True)
    if len(xr_rad) == 2 and (xr_rad["Mat_AR_Gambeson"][0] < xr_rad["Mat_AR_Breastplate_Steel"][0] * 1.12 or xr_rad["Mat_AR_Gambeson"][1] < xr_rad["Mat_AR_Breastplate_Steel"][1] * 1.12):
        errs.append(f"gambeson_portal_not_wider({xr_rad})")
    m_st, m_rb, m_mw = (bpy.data.materials.get(n) for n in ("Mat_AR_Breastplate_Steel", "Mat_AR_Rib_Ivory", "Mat_AR_Bone_Marrow"))
    n_ann, n_lop, n_cop, n_cu = (m_st.node_tree.nodes.get(k) for k in ("DentLipAnnulus", "DentLipBaseOp", "DentCopperScuffOp", "DentCopperCol")) if m_st else (None, None, None, None)
    cu_rgb = tuple(round(c, 4) for c in tuple(n_cu.outputs[0].default_value)[:3]) if n_cu else ()
    if not (n_ann and n_lop and n_cop and n_cu) or n_ann.inputs["From Max"].default_value > 0.031 or abs(n_lop.outputs[0].default_value - 0.80) > 0.02 or abs(n_cop.outputs[0].default_value - 0.72) > 0.02 or cu_rgb != (0.38, 0.12, 0.035):
        errs.append(f"v9_dent_bad(cut={n_ann.inputs['From Max'].default_value if n_ann else -1:.4f},cu={cu_rgb})")
    else:
        print(f"  [V9_DENT_OK] cutoff={n_ann.inputs['From Max'].default_value:.3f} lip_op={n_lop.outputs[0].default_value:.2f} copper_op={n_cop.outputs[0].default_value:.2f} copper={cu_rgb}", flush=True)
    c_b3, bc_b3, pk_b3 = (m_rb.node_tree.nodes.get(k) for k in ("Beat3EmCol", "Beat3BaseCol", "Beat3PeakStr")) if m_rb else (None, None, None)
    mw_b2, mw_b3, mw_bc, mw_bs = (m_mw.node_tree.nodes.get(k) for k in ("MarrowEmB2", "MarrowEmB3", "MarrowBaseMix", "Principled BSDF")) if m_mw else (None, None, None, None)
    if not (c_b3 and bc_b3 and pk_b3 and mw_b2 and mw_b3 and mw_bc and mw_bs):
        errs.append("missing_v9_shader_nodes")
    else:
        em_rgb = tuple(round(c, 4) for c in tuple(c_b3.outputs[0].default_value)[:3])
        bc_rgb = tuple(round(c, 4) for c in tuple(bc_b3.outputs[0].default_value)[:3])
        pk, m_em, m_b3, m_sss, m_ct, m_hi = pk_b3.outputs[0].default_value, mw_b2.outputs[0].default_value, mw_b3.outputs[0].default_value, mw_bs.inputs["Subsurface Weight"].default_value, mw_bs.inputs["Coat Weight"].default_value, max(tuple(mw_bc.inputs[7].default_value)[:3])
        if em_rgb != (0.88, 0.004, 0.006) or max(bc_rgb) > 0.045 or abs(pk - 1.55) > 1e-4 or abs(m_b3 - 1.55) > 1e-4 or m_em > 1e-4 or m_sss > 1e-4 or m_hi > 0.0551 or m_ct < 0.99:
            errs.append(f"v9_shader_bad(em={em_rgb},bc={bc_rgb},pk={pk:.2f},m_b2={m_em:.2f},m_b3={m_b3:.2f},sss={m_sss:.2f},hi={m_hi:.4f},ct={m_ct:.2f})")
        print(f"  [V9_SHADER_OK] b3_em={em_rgb} b3_bc={bc_rgb} pk={pk:.2f} marrow_b3={m_b3:.2f} | marrow_b2={m_em:.2f} marrow_sss={m_sss:.2f} oxblood_hi={m_hi:.4f} coat={m_ct:.2f}", flush=True)
    snap_l, rkey_l = bpy.data.objects.get("Accent_Rib_Snap_Marrow"), bpy.data.objects.get("Key_Rib_Cutaway")
    if snap_l is None or snap_l.visible_diffuse or (not snap_l.visible_glossy):
        errs.append("v9_snap_light_vis_bad")
    for f_ck, want_snap, want_rkey, want_b3 in ((916, 0.0, 5.5, 0.0), (986, 1.8, 5.5, 0.0), (1110, 0.0, 2.2, 1.0)):
        scene.frame_set(f_ck)
        en, rk = (snap_l.data.energy if snap_l else -1.0), (rkey_l.data.energy if rkey_l else -1.0)
        b3v = m_rb.node_tree.nodes["Beat3CrimsonFac"].outputs[0].default_value if m_rb else -1.0
        if abs(en - want_snap) > 0.05 or abs(rk - want_rkey) > 0.05 or abs(b3v - want_b3) > 0.02:
            errs.append(f"v9_state_bad_f{f_ck}(snap={en:.2f}W,rkey={rk:.2f}W,b3={b3v:.2f})")
        print(f"  [V9_STATE f={f_ck}] snap_light={en:.2f}W(diff={snap_l.visible_diffuse if snap_l else None}) key_rib={rk:.2f}W b3_crimson={b3v:.2f}", flush=True)
    bench, m_brand = bpy.data.objects.get("Armory_Ironwood_Bench"), bpy.data.materials.get("Mat_AR_Brand_Silver")
    if bench is None or len(bench.data.materials) != 1 or bench.data.materials[0].name != "Mat_AR_Armory_Bench":
        errs.append("bench_has_chrome_rail_or_bolts")
    bsdf_b = next((n for n in m_brand.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m_brand else None
    if bsdf_b is None or bsdf_b.inputs["Emission Strength"].default_value > 1e-4:
        errs.append("brand_silver_invalid_or_emissive")
    w_imgs = [n.image.name for n in scene.world.node_tree.nodes if n.type == "TEX_ENVIRONMENT" and n.image]
    if not any("studio_small_09" in nm for nm in w_imgs):
        errs.append(f"hdri_not_studio_small_09={w_imgs}")

    scene.frame_set(138)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    yaw = math.radians(C.BRAND_NORMAL_YAW_DEG)
    n_vec, b0 = Vector((math.sin(yaw), -math.cos(yaw), 0.0)), Vector(C.BRAND_POS)
    plaque, btext = bpy.data.objects.get("Hero_Stand_Brand_Plaque"), bpy.data.objects.get("Hero_Stand_Brand_GOYAL_S_MO")
    if plaque and btext:
        p_front = max((p - b0).dot(n_vec) for p in _eval_world_verts(plaque, dg) if abs((p - b0).z) < 0.014)
        t_proj = [(p - b0).dot(n_vec) for p in _eval_world_verts(btext, dg)]
        if min(t_proj) <= p_front + 0.0001 or (max(t_proj) - p_front) < 0.0020:
            errs.append(f"brand_clearance_bad({min(t_proj)*1000:.2f}..{max(t_proj)*1000:.2f}mm)")

    for f_chk, p_nm, g_nm in ((138, "Hero_Breastplate_Intact", "Hero_Gambeson_Intact"), (336, "Hero_Breastplate_Intact", "Hero_Gambeson_Intact"), (916, "Hero_Breastplate_Cutaway", "Hero_Gambeson_Cutaway")):
        scene.frame_set(f_chk)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        p_vs = [p.x for p in _eval_world_verts(bpy.data.objects[p_nm], dg) if abs(p.y) < 0.018 and abs(p.z) < 0.018]
        g_vs = [p.x for p in _eval_world_verts(bpy.data.objects[g_nm], dg) if abs(p.y) < 0.018 and abs(p.z) < 0.018]
        if min(g_vs) - max(p_vs) < 0.0020:
            errs.append(f"gambeson_bleed_f{f_chk}")

    rib, cart, tunic = built["torso"]["ribcage"], built["torso"]["cartilage"], built["plate"]["tunic"]
    _check_rib_fractures(scene, rib, errs)

    scene.frame_set(1110)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    outside_n = sum(
        1 for obj_chk in (rib, cart) for p in _eval_world_verts(obj_chk, dg)
        if ((p.x - RIG.tunic_ellipse_at_z(p.z)[0]) / RIG.tunic_ellipse_at_z(p.z)[1]) ** 2
        + (p.y / RIG.tunic_ellipse_at_z(p.z)[2]) ** 2 > 1.0 or p.z > (C.TORSO_Z1 - 0.014) or p.z < C.TORSO_Z0
    )
    print(f"  [CLAVICLE_CONTAINMENT f=1110] rib_cart_verts_outside_gambeson={outside_n}", flush=True)
    if outside_n > 0 or tunic.hide_render:
        errs.append(f"clavicle_or_tunic_bad(outside={outside_n})")
    for f_h in (36, 138, 336, 620, 780, 840):
        scene.frame_set(f_h)
        if (not rib.hide_render) or (not cart.hide_render):
            errs.append(f"ribs_visible_before_841_at_f{f_h}")
    for f_v in (841, 916, 986, 1110):
        scene.frame_set(f_v)
        if rib.hide_render or cart.hide_render:
            errs.append(f"ribs_hidden_at_f{f_v}")
    return errs


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    bullet, plate_i, rib = built["bullet"]["bullet"], built["plate"]["plate_intact"], built["torso"]["ribcage"]
    dent_kb, pan_kb, rib_kb = plate_i.data.shape_keys.key_blocks["ProofDent"], bullet.data.shape_keys.key_blocks["PancakeFlatten"], rib.data.shape_keys.key_blocks["RibFlexCrack"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    inv_errs = _audit_scene_invariants(scene, built)
    print(f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} polys | rib_polys={len(rib.data.polygons):,} | inv_errs={inv_errs} ===", flush=True)

    ray_occlusions, brand_occlusions = 0, 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        orig, tgt = cam.matrix_world.translation, Vector(C.camera_pose_at(float(f))["tgt"])
        vec = tgt - orig
        hit, hit_loc, _n, _i, hit_obj, _m = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, vec.length - 0.02))
        if hit and hit_obj is not None and not hit_obj.name.startswith("Hero_"):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        if f in (138, 196, 620, 780, 1110):
            bvec = Vector(C.BRAND_POS) - orig
            bhit, _bl, _bn, _bi, bobj, _bm = scene.ray_cast(dg, orig, bvec.normalized(), distance=max(0.05, bvec.length - 0.012))
            if bhit and bobj is not None and not bobj.name.startswith("Hero_Stand_Brand"):
                brand_occlusions += 1
                print(f"  [BRAND_OCCLUDED f={f}] blocked by {bobj.name}", flush=True)
        print(f"  [f={f:4d}] b=({bullet.location.x:+.3f},{bullet.location.z:+.3f}) pan={pan_kb.value:.2f} dent={dent_kb.value:.2f} rib={rib_kb.value:.2f} rvis={not rib.hide_render}", flush=True)

    print(f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} | brand_occlusions={brand_occlusions} | inv_errs={len(inv_errs)} ===", flush=True)
    return 0 if (ray_occlusions == 0 and brand_occlusions == 0 and not inv_errs) else 1


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        out.extend(range(int(tok.split("-")[0]), int(tok.split("-")[1]) + 1) if "-" in tok else [int(tok)])
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/armor_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
    if args.dry_run:
        return _print_dry_run_telemetry(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = _parse_frames_csv(args.preview_frames, max_out_f) if args.preview_frames else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
            scene.frame_set(int(src_f), subframe=src_f - int(src_f))
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
