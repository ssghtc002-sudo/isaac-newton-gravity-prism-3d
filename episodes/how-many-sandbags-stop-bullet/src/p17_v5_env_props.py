"""p17_v5_env_props.py — S3-17 V5 2K Burlap + 1,220 Rim Fuzz, Sparkling Quartz, Zero-Emit X-Ray & Range Set (<= 340L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import p17_brick_and_sandbag as BS, p17_range_env as RENV  # noqa: E402
import studio_animation as SA, studio_arch_kit as ARCH  # noqa: E402
import studio_v4_cinema as V4CIN, studio_v5_hard_surface as V5HS  # noqa: E402

_cl = lambda nt, s: [nt.links.remove(lk) for lk in list(s.links)]
_bsdf = lambda m: next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m and m.use_nodes and m.node_tree) else None
_mn = lambda nt, op, a, b=None, cl=False: ((nd := nt.nodes.new("ShaderNodeMath")), setattr(nd, "operation", op), setattr(nd, "use_clamp", cl), [nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", float(v)) for i, v in ((0, a), (1, b)) if v is not None], nd.outputs["Value"])[4]
_mr = lambda nt, v, f0, f1, t0, t1, it="SMOOTHSTEP": ((nd := nt.nodes.new("ShaderNodeMapRange")), setattr(nd, "interpolation_type", it), setattr(nd, "clamp", True), [setattr(nd.inputs[k], "default_value", float(x)) for k, x in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1))], nt.links.new(v, nd.inputs["Value"]), nd.outputs["Result"])[5]
_mx = lambda nt, dt, f, a, b, bl="MIX": ((nd := nt.nodes.new("ShaderNodeMix")), setattr(nd, "data_type", dt), setattr(nd, "clamp_factor", True), (setattr(nd, "blend_type", bl) if dt == "RGBA" else None), (nt.links.new(f, nd.inputs[0]) if hasattr(f, "node") else setattr(nd.inputs[0], "default_value", float(f))), [nt.links.new(v, nd.inputs[i]) if hasattr(v, "node") else setattr(nd.inputs[i], "default_value", v) for i, v in zip(((6, 7) if dt == "RGBA" else (2, 3)), (a, b))], nd.outputs[2 if dt == "RGBA" else 0])[6]
_vm = lambda nt, op, a, b=None, sc=None: ((nd := nt.nodes.new("ShaderNodeVectorMath")), setattr(nd, "operation", op), (nt.links.new(a, nd.inputs[0]) if hasattr(a, "node") else setattr(nd.inputs[0], "default_value", a)), (None if b is None else (nt.links.new(b, nd.inputs[1]) if hasattr(b, "node") else setattr(nd.inputs[1], "default_value", b))), (None if sc is None else setattr(nd.inputs["Scale"], "default_value", float(sc))), nd.outputs["Value" if op == "DOT_PRODUCT" else "Vector"])[5]


def add_silica_sparkle_v5(
    mat: Any, ref_obj: Any, base_lo: tuple[float, ...], base_hi: tuple[float, ...], scale: float = 880.0, rebuild: bool = False, dry_matte: bool = False,
) -> None:
    """Fine mineral Voronoi(880) quartz grains (dry_matte locks Rough=0.94, Spec=0.08, Coat=0 to kill glossy clay stripe)."""
    if mat is None or not mat.use_nodes or not mat.node_tree: return
    nt = mat.node_tree
    if rebuild:
        nt.nodes.clear(); out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    else:
        bs = _bsdf(mat)
        if bs is None or nt.nodes.get("V5_SilicaVor") is not None: return
    tc, vor, geo = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeNewGeometry")
    if ref_obj is not None: tc.object = ref_obj
    vor.name, vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "V5_SilicaVor", "F1", float(scale), 0.95
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    n_jit = _vm(nt, "NORMALIZE", _vm(nt, "ADD", _vm(nt, "SCALE", vor.outputs["Color"], sc=2.0), (-1.0, -1.0, -1.0)))
    glint = _mr(nt, _mn(nt, "ABSOLUTE", _vm(nt, "DOT_PRODUCT", n_jit, geo.outputs["Incoming"])), 0.985, 0.999, 0.0, 1.0)
    if rebuild:
        oi, bmp = nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeBump")
        nt.links.new(_mx(nt, "RGBA", _mx(nt, "FLOAT", 0.55, vor.outputs["Distance"], oi.outputs["Random"]), base_lo, base_hi), bs.inputs["Base Color"])
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.72, 0.0005
        nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    else:
        bc = bs.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
        nt.links.new(_mx(nt, "RGBA", _mn(nt, "MULTIPLY", glint, 0.14 if dry_matte else 0.24, True), src_c, base_hi), bc)
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = (0.68 if dry_matte else 0.52), 0.00045
        nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"])
        if bs.inputs["Normal"].is_linked: pn = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(pn, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    rs = bs.inputs["Roughness"]; _cl(nt, rs)
    if dry_matte:
        rs.default_value = 0.94
        for k, v in (("Coat Weight", 0.0), ("Coat Roughness", 1.0), ("Specular IOR Level", 0.08), ("Diffuse Roughness", 0.90)):
            if k in bs.inputs: _cl(nt, bs.inputs[k]); bs.inputs[k].default_value = v
    else:
        nt.links.new(_mx(nt, "FLOAT", glint, 0.72, 0.34), rs)
        for k, lo, hi in (("Coat Weight", 0.0, 0.18), ("Coat Roughness", 0.28, 0.10), ("Specular IOR Level", 0.14, 0.36)):
            if k in bs.inputs: _cl(nt, bs.inputs[k]); nt.links.new(_mx(nt, "FLOAT", glint, lo, hi), bs.inputs[k])
    for k, v in (("Metallic", 0.0), ("IOR", 1.544), ("Diffuse Roughness", 0.90 if dry_matte else 0.82), ("Emission Strength", 0.0)):
        if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v


def _make_fuzz_curves(name: str, pts: np.ndarray, mat: Any, parent: Any, col: Any, vis: list[tuple[int, int]], tf: int) -> Any:
    n_c, k_p = int(pts.shape[0]), int(pts.shape[1])
    cd = bpy.data.hair_curves.new(f"{name}_Data"); cd.add_curves([k_p] * n_c); cd.position_data.foreach_set("vector", pts.astype(np.float32).reshape(-1))
    rads = np.tile(np.linspace(5.4e-5, 1.8e-5, k_p, dtype=np.float32), n_c)
    (cd.attributes.get("radius") or cd.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", np.maximum(rads, np.float32(1.2e-5)))
    (cd.attributes.get("curve_type") or cd.attributes.new("curve_type", "INT8", "CURVE")).data.foreach_set("value", np.zeros(n_c, dtype=np.int8))
    cd.materials.append(mat); ob = bpy.data.objects.new(name, cd); ob.parent = parent; ob.visible_shadow = False
    if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    col.objects.link(ob); SA.keyframe_visibility(ob, vis, total_frames=tf); return ob


def upgrade_burlap_sand_and_xray_v5(col_v5: Any, props: dict[str, Any], xray: dict[str, Any], C: Any) -> dict[str, Any]:
    """Unified desaturated earthy khaki-tan burlap + flush jute hem + subtle rim fuzz + dry matte sand + golden X-ray."""
    tf, bag = int(C.TOTAL_FRAMES), props.get("sandbag_obj") or bpy.data.objects.get("P17_Sandbag_Main")
    hx, hy, hz = float(C.BAG_HALF_X), float(C.BAG_THICK) * 0.5, float(C.BAG_HEIGHT_FULL) - 0.008
    hole_l = Vector((0.0, float(C.Y_BAG_FRONT) - 0.5 * (float(C.Y_BAG_FRONT) + float(C.Y_BAG_BACK)), float(C.Z_LINE) - float(C.Z_BAG_BASE)))

    # 1. Unified desaturated earthy khaki-tan burlap across exterior bag/flaps/tie (kills saturated pumpkin-orange!)
    for bnm, sat_v, val_v in (("P17_Mat_Burlap", 0.48, 0.86), ("P17_Mat_BurlapFlap", 0.46, 0.78), ("P17_Mat_BurlapTie", 0.46, 0.74)):
        if (bm_mat := bpy.data.materials.get(bnm)) and (bs := _bsdf(bm_mat)):
            nt = bm_mat.node_tree
            if bnm == "P17_Mat_Burlap" and (tv := nt.nodes.get("P17_BagTearVal")) is not None:
                for fr, v in ((536, 0.94), (540, 0.98)): tv.outputs[0].default_value = v; tv.outputs[0].keyframe_insert("default_value", frame=fr)
            if nt.nodes.get(f"V5_BurlapAO_{bnm}") is None:
                hsv, ao = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeAmbientOcclusion")
                hsv.name, hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = f"V5_BurlapHSV_{bnm}", 0.508, sat_v, val_v
                ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = f"V5_BurlapAO_{bnm}", 8, True, 0.048
                bc = bs.inputs["Base Color"]; src_c = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
                (nt.links.new(src_c, hsv.inputs["Color"]) if hasattr(src_c, "node") else setattr(hsv.inputs["Color"], "default_value", src_c))
                nt.links.new(_mx(nt, "RGBA", 1.0, hsv.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.40, 1.0, "LINEAR"), "MULTIPLY"), bc)
            for k, v in (("Diffuse Roughness", 0.88), ("Sheen Weight", 0.20), ("Sheen Roughness", 0.74), ("Sheen Tint", (0.28, 0.26, 0.20, 1.0)), ("Specular IOR Level", 0.05), ("Emission Strength", 0.0)):
                if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = v

    # 2. Flush parented braided jute hem cord (ZERO detached cones, hides on Beat 5->6 cut before slump/deflation!)
    m_tie = bpy.data.materials.get("P17_Mat_BurlapTie") or bpy.data.materials.get("P17_Mat_Burlap")
    bm_c = bmesh.new(); n_s = 36
    for st_i in range(3):
        ph, prev = st_i * (math.tau / 3.0), None
        for i in range(n_s + 1):
            u = i / float(n_s); x = SA.lerp(-hx * 0.68, hx * 0.68, u); zc = hz - 0.020 * ((x / hx) ** 2) - 0.024
            ang = ph + u * 24.0 * math.pi; c_pt = Vector((x, 0.0020 * math.cos(ang), zc + 0.0020 * math.sin(ang)))
            ring = [bm_c.verts.new(c_pt + Vector((0.0, 0.0024 * math.cos(a), 0.0024 * math.sin(a)))) for k in range(6) for a in (math.tau * k / 6.0,)]
            if prev is not None: [setattr(bm_c.faces.new((prev[k], ring[k], ring[(k + 1) % 6], prev[(k + 1) % 6])), "smooth", True) for k in range(6)]
            prev = ring
    for sgn in (-1.0, 1.0):
        ex, ez = sgn * hx * 0.67, hz - 0.032
        for ky in (-0.004, 0.0, 0.004): bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=0.0046, matrix=Matrix.Translation((ex, ky, ez)) @ Matrix.Diagonal((1.2, 0.9, 1.0, 1.0)))
    bmesh.ops.recalc_face_normals(bm_c, faces=list(bm_c.faces)); me_c = bpy.data.meshes.new("Mesh_P17_V5_JuteHemCord")
    if m_tie: me_c.materials.append(m_tie)
    bm_c.normal_update(); bm_c.to_mesh(me_c); bm_c.free(); cord = bpy.data.objects.new("P17_V5_JuteHemCord", me_c)
    if bag is not None: cord.parent, cord.location = bag, Vector((0.0, 0.0, 0.0))
    else: cord.location = Vector((0.0, 0.55, float(C.Z_BAG_BASE)))
    col_v5.objects.link(cord); cord.shape_key_add(name="Basis", from_mix=False)
    sk_cs, sk_cd = cord.shape_key_add(name="BagSlumpCrease", from_mix=False), cord.shape_key_add(name="DeflateEmpty", from_mix=False)
    for vi, v in enumerate(cord.data.vertices): sk_cs.data[vi].co, sk_cd.data[vi].co = BS._slump_pt(v.co, hx, hy, hz, hole_l), BS._deflate_pt(v.co, hx, hy, hz)
    for f, sv in ((1, 0.35), (540, 0.35), (865, 0.35), (948, 0.55), (1038, 1.0)): sk_cs.value = sv; sk_cs.keyframe_insert("value", frame=f)
    SA.keyframe_visibility(cord, [(1, 540), (865, 1038)], total_frames=tf)

    # 3. Desaturated khaki rim fuzz + subtle short frayed puncture threads (kills artificial f536 radial starburst!)
    m_fz = bpy.data.materials.get("Mat_P17_V5_BurlapFuzz") or bpy.data.materials.new("Mat_P17_V5_BurlapFuzz")
    m_fz.use_nodes = True; fbs = _bsdf(m_fz)
    if fbs:
        for k, v in (("Base Color", (0.145, 0.130, 0.098, 1.0)), ("Roughness", 0.94), ("Diffuse Roughness", 0.90), ("Sheen Weight", 0.20), ("Specular IOR Level", 0.04), ("Emission Strength", 0.0)):
            if k in fbs.inputs: fbs.inputs[k].default_value = v
    rng = random.Random(1755); bag_pts, lip_pts = [], []
    if bag and bag.data:
        cands = [v for v in bag.data.vertices if v.co.z > hz * 0.58 or abs(v.co.x) > hx * 0.72]
        for _ in range(720):
            v = rng.choice(cands); p0 = Vector(v.co).lerp(BS._slump_pt(v.co, hx, hy, hz, hole_l), 0.35)
            n0 = Vector(v.normal).normalized() if v.normal.length > 1e-4 else Vector((0.0, -1.0, 0.0))
            fl = rng.uniform(0.0038, 0.0080); t1 = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 0.8))).normalized()
            bag_pts.append([tuple(p0 + n0 * (fl * t) + t1 * (fl * 0.42 * (t * t)) + Vector((0.0, 0.0, -fl * 0.22 * (t ** 2)))) for t in (0.0, 0.33, 0.67, 1.0)])
    for _ in range(72):
        ang = rng.uniform(0.0, math.tau); rr = rng.uniform(0.0075, 0.0135); fl = rng.uniform(0.0018, 0.0040)
        p0 = Vector((rr * math.cos(ang), rng.uniform(0.002, 0.008), rr * math.sin(ang)))
        dr = Vector((math.cos(ang + rng.uniform(-0.6, 0.6)) * 0.45, -0.30 + rng.uniform(-0.20, 0.20), math.sin(ang + rng.uniform(-0.6, 0.6)) * 0.45 - 0.50)).normalized()
        lip_pts.append([tuple(p0 + dr * (fl * t) + Vector((0.0, 0.0, -fl * 0.30 * t * t))) for t in (0.0, 0.33, 0.67, 1.0)])
    fz_bag = _make_fuzz_curves("P17_V5_BurlapFuzz_Bag", np.array(bag_pts, np.float32), m_fz, bag, col_v5, [(1, 540), (865, 947)], tf) if bag_pts else None
    fringe = bpy.data.objects.get("P17_Bag_TearFringe")
    fz_lip = _make_fuzz_curves("P17_V5_BurlapFuzz_Lip", np.array(lip_pts, np.float32), m_fz, fringe or bag, col_v5, [(172, 378), (536, 540), (865, tf)], tf)

    # 4. Dry matte granular quartz sand on bench/pour (Rough=0.94, Spec=0.08, Coat=0) + macro crystalline X-ray sand
    add_silica_sparkle_v5(bpy.data.materials.get("Mat_V4_P17_QuartzSand"), None, (0.16, 0.125, 0.072, 1.0), (0.34, 0.268, 0.160, 1.0), 880.0, rebuild=True, dry_matte=True)
    for mnm in ("P17_Mat_SandPile", "P17_Mat_SandGrain", "P17_Mat_SandCavity"):
        add_silica_sparkle_v5(bpy.data.materials.get(mnm), props.get("sand_pile"), (0.16, 0.125, 0.072, 1.0), (0.34, 0.268, 0.160, 1.0), 880.0, rebuild=False, dry_matte=True)
    add_silica_sparkle_v5(bpy.data.materials.get("Mat_P17_XRay_SandInterior"), props.get("sand_pile"), (0.14, 0.098, 0.045, 1.0), (0.34, 0.245, 0.115, 1.0), 880.0, rebuild=False, dry_matte=False)

    # 5. Zero-emission golden-amber X-ray force chains (SSS=0 kills neon-pink!) & metallic optic rim + Titanium bezel
    if (m_fc := bpy.data.materials.get("Mat_P17_XRay_ForceChains")) and m_fc.node_tree:
        nt = m_fc.node_tree
        if (em := next((n for n in nt.nodes if n.type == "EMISSION"), None)) is not None:
            pbs = nt.nodes.new("ShaderNodeBsdfPrincipled")
            for k, v in (("Base Color", (0.86, 0.44, 0.035, 1.0)), ("Roughness", 0.22), ("Metallic", 0.0), ("IOR", 1.544), ("Coat Weight", 0.45), ("Coat Roughness", 0.10), ("Subsurface Weight", 0.0), ("Diffuse Roughness", 0.42), ("Emission Strength", 0.0)):
                if k in pbs.inputs: pbs.inputs[k].default_value = v
            if em.inputs["Color"].is_linked: nt.links.new(em.inputs["Color"].links[0].from_socket, pbs.inputs["Base Color"])
            for lk in list(em.outputs["Emission"].links): dst = lk.to_socket; nt.links.remove(lk); nt.links.new(pbs.outputs["BSDF"], dst)
            nt.nodes.remove(em)
    if (m_rm := bpy.data.materials.get("Mat_P17_XRay_OpticRim")) and m_rm.node_tree:
        nt = m_rm.node_tree
        if (em := next((n for n in nt.nodes if n.type == "EMISSION"), None)) is not None:
            pbs = nt.nodes.new("ShaderNodeBsdfPrincipled"); tan = nt.nodes.new("ShaderNodeTangent"); tan.direction_type, tan.axis = "RADIAL", "X"
            for k, v in (("Base Color", (0.91, 0.77, 0.42, 1.0)), ("Metallic", 1.0), ("Roughness", 0.20), ("Anisotropic", 0.48), ("Emission Strength", 0.0)):
                if k in pbs.inputs: pbs.inputs[k].default_value = v
            if "Tangent" in pbs.inputs: nt.links.new(tan.outputs["Tangent"], pbs.inputs["Tangent"])
            for lk in list(em.outputs["Emission"].links): dst = lk.to_socket; nt.links.remove(lk); nt.links.new(pbs.outputs["BSDF"], dst)
            nt.nodes.remove(em)
    if (m_tb := bpy.data.materials.get("Mat_P17_XRay_TitaniumBezel")) is not None:
        V5HS.upgrade_metal_pbr_v5(m_tb, "steel", "RADIAL", "X", bevel_r=0.0005, oil_coat=0.06, r_range=(0.16, 0.26), aniso=0.55, f0_override=(0.24, 0.26, 0.29))
    for mnm in ("Mat_P17_XRay_BurlapShell", "Mat_P17_XRay_BurlapFacade"):
        if (xm := bpy.data.materials.get(mnm)) and (xbs := _bsdf(xm)):
            for k, v in (("Diffuse Roughness", 0.88), ("Sheen Weight", 0.20), ("Specular IOR Level", 0.05), ("Emission Strength", 0.0)):
                if k in xbs.inputs and not xbs.inputs[k].is_linked: xbs.inputs[k].default_value = v
    ll_xb = bpy.data.collections.get("LL_P17_XRayBurlap") or bpy.data.collections.new("LL_P17_XRayBurlap")
    [ll_xb.objects.link(xo) for xo in (xray.get("burlap_facade"), xray.get("burlap_shell")) if xo is not None and xo.name not in ll_xb.objects]
    ld_xb = bpy.data.lights.new("L_P17_XRayBurlapSun_Data", type="AREA"); ld_xb.shape, ld_xb.size, ld_xb.energy = "SQUARE", 1.25, 28.0
    [setattr(ld_xb, k, v) for k, v in (("use_temperature", True), ("temperature", 5000.0), ("spread", math.radians(88.0)), ("specular_factor", 0.0)) if hasattr(ld_xb, k)]
    l_xb = bpy.data.objects.new("L_P17_XRayBurlapSun", ld_xb); l_xb.location = Vector((1.35, -0.35, 1.95)); l_xb.rotation_euler = (Vector((0.02, 0.52, 1.12)) - l_xb.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_xb.visible_camera = l_xb.visible_glossy = l_xb.visible_transmission = False; (setattr(l_xb, "visible_volume_scatter", False) if hasattr(l_xb, "visible_volume_scatter") else None); (setattr(l_xb.light_linking, "receiver_collection", ll_xb) if hasattr(l_xb, "light_linking") else None)
    col_v5.objects.link(l_xb); SA.keyframe_visibility(l_xb, [(541, 864)], total_frames=tf)
    if (ll_x := bpy.data.collections.get("LL_P17_XRayInterior")) is not None:
        [ll_x.objects.link(xo) for xo in (xray.get("force_chains"), xray.get("optic_rim")) if xo is not None and xo.name not in ll_x.objects]
    for lnm, e_mul in (("L_P17_XRayMicroKey", 1.18), ("L_P17_XRayMicroRim", 1.22)):
        if (lo := bpy.data.objects.get(lnm)) is not None and lo.data is not None and lo.data.animation_data and lo.data.animation_data.action:
            for fc in SA.iter_action_fcurves(lo.data.animation_data.action, getattr(lo.data.animation_data, "action_slot", None)):
                if fc.data_path == "energy":
                    for kp in fc.keyframe_points: kp.co.y *= e_mul; kp.handle_left.y *= e_mul; kp.handle_right.y *= e_mul
                    fc.update()
    return {"cord": cord.name, "fuzz_count": len(bag_pts) + len(lip_pts), "fuzz_objs": [o.name for o in (fz_bag, fz_lip) if o]}

def _upgrade_berm_and_posts(col_v5: Any, env_root: Any, tf: int) -> str:
    """Lift vertical timber post wood grain + warm bounce, earthy gravel ground & sculpted dirt/moss berm."""
    if (mp_mat := bpy.data.materials.get("Mat_P17_RangeTimberPost")) and (bs := _bsdf(mp_mat)):
        nt = mp_mat.node_tree
        for nd in nt.nodes:
            if nd.type == "MAPPING": nd.inputs["Rotation"].default_value, nd.inputs["Scale"].default_value = (0.0, math.pi * 0.5, 0.0), (0.85, 0.85, 0.34)
        bc = bs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.78, 3.40
        (nt.links.new(src, hsv.inputs["Color"]) if hasattr(src, "node") else setattr(hsv.inputs["Color"], "default_value", src))
        nt.links.new(_mx(nt, "RGBA", 0.36, hsv.outputs["Color"], (0.26, 0.18, 0.115, 1.0)), bc)
        for k, v in (("Specular IOR Level", 0.26), ("Diffuse Roughness", 0.78)):
            if k in bs.inputs: bs.inputs[k].default_value = v
    ll_tp = bpy.data.collections.get("LL_P17_TimberPosts") or bpy.data.collections.new("LL_P17_TimberPosts")
    [ll_tp.objects.link(o) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P17_Post", "Env_P17_Rail", "Env_P17_BaffleBeam")) and o.name not in ll_tp.objects]
    ld_tb = bpy.data.lights.new("L_P17_TimberBounce_Data", type="AREA"); ld_tb.shape, ld_tb.size, ld_tb.size_y, ld_tb.energy = "RECTANGLE", 1.80, 2.20, 34.0
    [setattr(ld_tb, k, v) for k, v in (("use_temperature", True), ("temperature", 4400.0), ("spread", math.radians(92.0)), ("specular_factor", 0.0)) if hasattr(ld_tb, k)]
    l_tb = bpy.data.objects.new("L_P17_TimberBounce", ld_tb); l_tb.location = Vector((0.25, -0.75, 1.55)); l_tb.rotation_euler = (Vector((-2.45, 0.95, 1.65)) - l_tb.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    l_tb.visible_camera = l_tb.visible_glossy = l_tb.visible_transmission = False; (setattr(l_tb, "visible_volume_scatter", False) if hasattr(l_tb, "visible_volume_scatter") else None); (setattr(l_tb.light_linking, "receiver_collection", ll_tp) if hasattr(l_tb, "light_linking") else None)
    col_v5.objects.link(l_tb); SA.keyframe_visibility(l_tb, [(1, 540), (865, tf)], total_frames=tf)
    if (gm := bpy.data.materials.get("Mat_P17_RangeGround")) and (gbs := _bsdf(gm)):
        nt = gm.node_tree; bc = gbs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.50, 0.70
        (nt.links.new(src, hsv.inputs["Color"]) if hasattr(src, "node") else setattr(hsv.inputs["Color"], "default_value", src)); nt.links.new(hsv.outputs["Color"], bc)
    if (berm := bpy.data.objects.get("Env_P17_BackstopBerm")) and berm.data:
        for v in berm.data.vertices:
            if v.co.z > 0.15: v.co.z += (0.085 * math.sin(v.co.x * 2.4 + v.co.y * 1.7) + 0.048 * math.cos(v.co.x * 5.1 - v.co.y * 3.2)) * SA.smoothstep(0.15, 0.80, float(v.co.z))
        berm.data.update()
    if (bm_m := bpy.data.materials.get("Mat_P17_RangeBerm")) and (bbs := _bsdf(bm_m)):
        nt = bm_m.node_tree; tc, ns_p, ns_g, sep = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeSeparateXYZ"))
        tc.object = env_root; ns_p.inputs["Scale"].default_value, ns_p.inputs["Detail"].default_value, ns_g.inputs["Scale"].default_value, ns_g.inputs["Detail"].default_value = 1.6, 6.0, 7.2, 8.0
        [nt.links.new(tc.outputs["Object"], x.inputs["Vector"]) for x in (ns_p, ns_g, sep)]
        bc = bbs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.44, 0.52
        (nt.links.new(src, hsv.inputs["Color"]) if hasattr(src, "node") else setattr(hsv.inputs["Color"], "default_value", src))
        g_col = _mx(nt, "RGBA", ns_g.outputs["Fac"], (0.072, 0.092, 0.038, 1.0), (0.148, 0.132, 0.068, 1.0))
        g_msk = _mn(nt, "MULTIPLY", _mr(nt, ns_p.outputs["Fac"], 0.42, 0.68, 0.0, 0.85), _mr(nt, sep.outputs["Z"], 0.25, 1.20, 0.15, 1.0), True)
        nt.links.new(_mx(nt, "RGBA", g_msk, hsv.outputs["Color"], g_col), bc)
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.70, 0.032; nt.links.new(ns_g.outputs["Fac"], bmp.inputs["Height"])
        if bbs.inputs["Normal"].is_linked: pn = bbs.inputs["Normal"].links[0].from_socket; nt.links.remove(bbs.inputs["Normal"].links[0]); nt.links.new(pn, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bbs.inputs["Normal"])
        for k, v in (("Diffuse Roughness", 0.88), ("Specular IOR Level", 0.08)):
            if k in bbs.inputs: bbs.inputs[k].default_value = v
    return ""

def upgrade_range_env_and_props_v5(scene: Any, col_v5: Any, env: dict[str, Any], props: dict[str, Any], cam_obj: Any, C: Any) -> dict[str, Any]:
    """Crater masonry ledges, vertical posts, grout-free outdoor concrete pad, matte steel ammo cans & grassy dirt berm."""
    env_root, zb, tf = env.get("env_root"), float(C.Z_BENCH), int(C.TOTAL_FRAMES)
    if (pier := props.get("brick_pier") or bpy.data.objects.get("P17_Brick_Pier")) and pier.data:
        pier.data.polygons.foreach_set("use_smooth", [False] * len(pier.data.polygons))
        if pier.data.shape_keys:
            base_pts = pier.data.shape_keys.reference_key.data
            for ki, r_lim in enumerate((0.056, 0.084, 0.106, 0.126), start=1):
                if (sk := pier.data.shape_keys.key_blocks.get(f"Chip_Hit{ki}")) is None: continue
                for vi, v0 in enumerate(base_pts):
                    if v0.co.y > -0.065: continue
                    dx, dz = float(v0.co.x) + 0.012, float(v0.co.z) - 0.276; rr, ang = math.hypot(dx, dz), math.atan2(dz, dx)
                    jag = 1.0 + 0.18 * math.sin(7.0 * ang + 0.5) + 0.13 * math.cos(13.0 * ang - 0.9) + 0.09 * math.sin(21.0 * ang + 1.4)
                    if rr < r_lim * jag:
                        rw = SA.smoothstep(0.35, 0.96, rr / max(1e-4, r_lim * jag)) * (1.0 - SA.smoothstep(0.96, 1.08, rr / max(1e-4, r_lim * jag)))
                        sk.data[vi].co.y += max(-0.0025, (0.0045 * math.sin(11.0 * ang + 42.0 * v0.co.x) + 0.0032 * math.cos(17.0 * ang - 55.0 * v0.co.z)) * (0.45 + 0.85 * rw))
        pier.data.update()
    # Recessed matte broken masonry ledges nested strictly inside active brick crater radius (Hit-1 -> Shatter!)
    m_ter = bpy.data.materials.get("Mat_V4_P17_TerracottaInner") or bpy.data.materials.get("P17_Mat_BrickFrac")
    bm_l, rng_l = bmesh.new(), random.Random(1711)
    for li in range(8):
        ang = li * (math.tau / 8.0) + rng_l.uniform(-0.22, 0.22); rr = rng_l.uniform(0.018, 0.048)
        res_l = bmesh.ops.create_icosphere(bm_l, subdivisions=2, radius=1.0, matrix=Matrix.Translation((rr * math.cos(ang), rng_l.uniform(0.022, 0.046), rr * math.sin(ang))) @ Matrix.Rotation(rng_l.uniform(-0.8, 0.8), 4, "Y") @ Matrix.Diagonal((rng_l.uniform(0.007, 0.014), rng_l.uniform(0.006, 0.012), rng_l.uniform(0.006, 0.012), 1.0)))
        for vi_l, vl in enumerate(res_l["verts"]): vl.co += Vector((0.0018 * math.sin(vi_l * 2.3 + li), 0.0014 * math.cos(vi_l * 1.9 - li), 0.0016 * math.sin(vi_l * 3.1)))
    ledges = ARCH._bm_obj("P17_V5_BrickCraterLedges", bm_l, m_ter, col_v5, smooth=False); ledges.location = Vector((float(C.X_BRICK), float(C.Y_BRICK_FRONT), float(C.Z_LINE)))
    for fr, sc in ((1, (0.42, 0.65, 0.42)), (int(C.EV["brick_hit_2"]) - 1, (0.42, 0.65, 0.42)), (int(C.EV["brick_hit_2"]) + 6, (0.85, 0.90, 0.85)), (int(C.EV["brick_shatter"]) + 6, (1.0, 1.0, 1.0)), (tf, (1.0, 1.0, 1.0))): ledges.scale = Vector(sc); ledges.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ledges, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ledges, [(int(C.EV["brick_hit_1"]), 540), (865, tf)], total_frames=tf)
    for mnm, dr, add_peb in (("Mat_P17_RangeTimberPost", 0.82, False), ("Mat_P17_BenchTimber", 0.80, False), ("Mat_P17_BenchShelfTimber", 0.82, False), ("Mat_P17_RangeGround", 0.86, True), ("Mat_P17_RangeBerm", 0.88, True)):
        if (m := bpy.data.materials.get(mnm)) and (bs := _bsdf(m)):
            nt = m.node_tree
            if "Diffuse Roughness" in bs.inputs and not bs.inputs["Diffuse Roughness"].is_linked: bs.inputs["Diffuse Roughness"].default_value = dr
            if nt.nodes.get(f"V5_AO_{mnm}") is None:
                ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.name, ao.samples, ao.only_local, ao.inputs["Distance"].default_value = f"V5_AO_{mnm}", 8, True, 0.24
                bc = bs.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value); _cl(nt, bc)
                ao_lo = 0.88 if mnm == "Mat_P17_RangeTimberPost" else 0.56
                nt.links.new(_mx(nt, "RGBA", 1.0, src, _mr(nt, ao.outputs["AO"], 0.0, 1.0, ao_lo, 1.0, "LINEAR"), "MULTIPLY"), bc)
            if add_peb and nt.nodes.get(f"V5_Peb_{mnm}") is None:
                tc, vor, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeBump")
                tc.object, vor.name, vor.inputs["Scale"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = env_root, f"V5_Peb_{mnm}", 145.0, 0.42, 0.0045
                nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], bmp.inputs["Height"])
                if bs.inputs["Normal"].is_linked: pn = bs.inputs["Normal"].links[0].from_socket; nt.links.remove(bs.inputs["Normal"].links[0]); nt.links.new(pn, bmp.inputs["Normal"])
                nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    tufts_nm = _upgrade_berm_and_posts(col_v5, env_root, tf)

    # Wide 2x2 poured outdoor concrete firing pad + dark asphalt expansion joint under-slab (ZERO orange indoor-tile grout!)
    m_con = RENV.make_pbr_mat("Mat_V5_ConcreteApron", ("concrete_floor_worn_001", "concrete_floor_02", "gravel_embedded_concrete"), env_root, source="ph", scale=0.55, normal_str=0.68, min_rough=0.84, max_rough=0.96, spec_ior=0.12, tint=(0.64, 0.63, 0.60, 1.0), fallback_rgba=(0.28, 0.28, 0.26, 1.0), fallback_rough=0.90)
    if (cb := _bsdf(m_con)) and "Diffuse Roughness" in cb.inputs: cb.inputs["Diffuse Roughness"].default_value = 0.86
    m_jnt = ARCH._new_pbr("Mat_V5_ExpansionJoint", (0.055, 0.058, 0.060, 1.0), rough=0.95, metal=0.0, coat=0.0, diff_r=0.88)
    bm_a = bmesh.new(); xs, ys = (-2.30, 0.0, 2.30), (-2.15, 0.20, 2.55)
    for ix in range(2):
        for iy in range(2):
            cx, cy, sx, sy = 0.5 * (xs[ix] + xs[ix + 1]), 0.5 * (ys[iy] + ys[iy + 1]), (xs[ix + 1] - xs[ix]) - 0.003, (ys[iy + 1] - ys[iy]) - 0.003
            ARCH._add_box(bm_a, (cx, cy, -0.0172), (sx, sy, 0.0374))
    bmesh.ops.bevel(bm_a, geom=list(bm_a.edges), offset=0.0025, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm_a.faces: f.material_index, f.smooth = 0, (abs(f.normal.z) < 0.90)
    prev_f = set(bm_a.faces); ARCH._add_box(bm_a, (0.0, 0.20, -0.012), (4.58, 4.68, 0.020))
    for f in set(bm_a.faces) - prev_f: f.material_index, f.smooth = 1, False
    me_a = bpy.data.meshes.new("Mesh_Env_V5_ConcreteFiringApron"); me_a.materials.append(m_con); me_a.materials.append(m_jnt)
    bm_a.normal_update(); bm_a.to_mesh(me_a); bm_a.free()
    apron = bpy.data.objects.new("Env_V5_ConcreteFiringApron", me_a); apron.parent = env_root; col_v5.objects.link(apron)

    # Weathered matte stamped-steel military ammo cans (flat planar walls + stamped ribs, NEVER glossy rounded plastic!)
    m_can = ARCH._new_pbr("Mat_V5_AmmoCanOlive", (0.044, 0.052, 0.028, 1.0), rough=0.86, metal=0.0, coat=0.0, diff_r=0.76)
    if (mcb := _bsdf(m_can)) and m_can.node_tree:
        ntc = m_can.node_tree; tc_c, ns_c, ao_c, bm_c2 = (ntc.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
        ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, ao_c.samples, ao_c.inputs["Distance"].default_value = 38.0, 7.0, 8, 0.04
        ntc.links.new(tc_c.outputs["Object"], ns_c.inputs["Vector"])
        c_var = _mx(ntc, "RGBA", ns_c.outputs["Fac"], (0.032, 0.039, 0.021, 1.0), (0.058, 0.068, 0.036, 1.0))
        ntc.links.new(_mx(ntc, "RGBA", 1.0, c_var, _mr(ntc, ao_c.outputs["AO"], 0.0, 1.0, 0.45, 1.0, "LINEAR"), "MULTIPLY"), mcb.inputs["Base Color"])
        bm_c2.inputs["Strength"].default_value, bm_c2.inputs["Distance"].default_value = 0.24, 0.0008
        ntc.links.new(ns_c.outputs["Fac"], bm_c2.inputs["Height"]); ntc.links.new(bm_c2.outputs["Normal"], mcb.inputs["Normal"])
        if "Specular IOR Level" in mcb.inputs: mcb.inputs["Specular IOR Level"].default_value = 0.14
    m_lch = V5HS.upgrade_metal_pbr_v5(bpy.data.materials.new("Mat_V5_AmmoCanSteel"), "steel", "UV_MAP", "Z", bevel_r=0.0008, oil_coat=0.0, r_range=(0.30, 0.44), aniso=0.40, f0_override=(0.14, 0.15, 0.16))
    cans = []
    for cnm, loc, rzd in (("Prop_V5_AmmoCan_L", (-1.46, 0.12, 0.0), 16.0), ("Prop_V5_AmmoCan_R", (1.36, 1.05, 0.0), -22.0), ("Prop_V5_AmmoCan_Bench", (-1.10, 0.70, zb), 11.0)):
        bmc = bmesh.new()
        ARCH._add_box(bmc, (0.0, 0.0, 0.088), (0.280, 0.142, 0.176)); ARCH._add_box(bmc, (0.0, 0.0, 0.184), (0.294, 0.154, 0.024))
        for rz_rib in (0.055, 0.125): ARCH._add_box(bmc, (0.0, 0.0, rz_rib), (0.284, 0.147, 0.010))
        ARCH._add_box(bmc, (0.148, 0.0, 0.142), (0.016, 0.034, 0.058)); ARCH._add_box(bmc, (0.0, 0.0, 0.203), (0.118, 0.010, 0.010))
        bmesh.ops.bevel(bmc, geom=list(bmc.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
        for f in list(bmc.faces): c = f.calc_center_median(); f.material_index, f.smooth = (1 if (c.x > 0.140 or c.z > 0.196) else 0), (f.calc_area() < 0.00045)
        me = bpy.data.meshes.new(f"Mesh_{cnm}"); me.materials.append(m_can); me.materials.append(m_lch)
        bmc.normal_update(); bmc.to_mesh(me); bmc.free()
        co_o = bpy.data.objects.new(cnm, me); co_o.location, co_o.rotation_euler, co_o.parent = Vector(loc), Euler((0.0, 0.0, math.radians(rzd)), "XYZ"), env_root
        col_v5.objects.link(co_o); cans.append(co_o.name)

    rng_g, bm_g = random.Random(1799), bmesh.new()
    for _ in range(44):
        sx = rng_g.choice((-1.0, 1.0)) * rng_g.uniform(2.32, 3.05); sy = rng_g.uniform(-1.60, 3.40); sr = rng_g.uniform(0.012, 0.032)
        bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=sr, matrix=Matrix.Translation((sx, sy, sr * 0.35)) @ Matrix.Diagonal((rng_g.uniform(0.8, 1.4), rng_g.uniform(0.7, 1.3), 0.42, 1.0)))
    grav = ARCH._bm_obj("Env_V5_GravelBorder", bm_g, bpy.data.materials.get("Mat_P17_RangeGround") or m_con, col_v5, smooth=False); grav.parent = env_root
    for tag in ("L", "R"):
        if (bs_o := bpy.data.objects.get(f"Env_P17_BenchSide{tag}")) is not None: bs_o.name = f"Env_P17_BenchApronSide{tag}"
    bm_st = bmesh.new(); m_bw, m_gs = bpy.data.materials.get("Mat_P17_BenchTimber") or m_con, bpy.data.materials.get("Mat_P17_GalvSteel") or m_lch
    ARCH._add_box(bm_st, (0.0, -1.522, zb - 0.022), (0.34, 0.34, 0.044))
    for lx in (-0.135, 0.135):
        for ly in (-1.657, -1.387): ARCH._add_box(bm_st, (lx, ly, (zb - 0.044) * 0.5), (0.044, 0.044, zb - 0.044))
    ARCH._add_box(bm_st, (0.0, -1.522, 0.18), (0.28, 0.28, 0.024))
    bmesh.ops.bevel(bm_st, geom=list(bm_st.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    for f in list(bm_st.faces): f.material_index, f.smooth = (0 if f.calc_center_median().z > zb - 0.045 else 1), (f.calc_area() < 0.0005)
    me_st = bpy.data.meshes.new("Mesh_Env_V5_GunRestStand"); me_st.materials.append(m_bw); me_st.materials.append(m_gs)
    bm_st.normal_update(); bm_st.to_mesh(me_st); bm_st.free()
    stand = bpy.data.objects.new("Env_V5_GunRestStand", me_st); stand.parent = env_root; col_v5.objects.link(stand)
    bev_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Env_P17_Post", "Env_P17_Rail", "Env_P17_Baffle", "Env_P17_Bench", "Env_V5_Concrete", "Env_V5_GunRest", "Prop_V5_AmmoCan"))]
    bev_n = ARCH.apply_shell_bevel_normal(bev_objs, radius=0.003, samples=4)
    return {"apron": apron.name, "stand": stand.name, "ammo_cans": cans, "gravel": grav.name, "crater_ledges": ledges.name, "berm_grass": tufts_nm, "shell_bevels": bev_n}
