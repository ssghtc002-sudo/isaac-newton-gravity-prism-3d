"""goyal_hero_hair.py — Goyal S Mo Signature 32k silky layered side-parted hair, 2.2k feathered 3D brows, 340 lashes & 4.5k stubble (Blender 5.3)."""
from __future__ import annotations
import math; from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
_HEAD_C, _X_PART, _DEFAULT_EXIT_R = Vector((0.0, -0.055, 1.655)), -0.036, 0.0105
_EAR_C, _EAR_RAD = np.array((0.0774, -0.0496, 1.6228), np.float32), np.array((0.0168, 0.0218, 0.0312), np.float32)
_ss_np = lambda e0, e1, x: (t := np.clip((x - e0) / (e1 - e0), 0.0, 1.0)) * t * (3.0 - 2.0 * t)
_cos_np = lambda e0, e1, x: 0.5 - 0.5 * np.cos(np.pi * np.clip((x - e0) / (e1 - e0), 0.0, 1.0))
_set_in = lambda node, name, val: (setattr(s, "default_value", val) if (s := node.inputs.get(name)) is not None and not s.is_linked else None)
def _mix_nd(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX", clamp_res: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True
    if dt == "RGBA": nd.blend_type, nd.clamp_result = blend, clamp_res
    nt.links.new(fac, nd.inputs[0]) if hasattr(fac, "node") else setattr(nd.inputs[0], "default_value", float(fac))
    ia, ib, io = (6, 7, 2) if dt == "RGBA" else (2, 3, 0)
    for idx, val in ((ia, a), (ib, b)): nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", val)
    return nd.outputs[io]
def _configure_cycles_curves(scene: Any) -> None:
    if (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "RIBBONS"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"
def _bone_parent_to_head(obj: Any, rig: Any) -> None:
    if (bone := next((b for b in ("head", "DEF-head", "DEF-spine.006", "Head") if b in rig.data.bones), None)) is None: return
    bd = rig.data.bones[bone]; obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone
    obj.matrix_parent_inverse, obj.matrix_basis = (Matrix.Translation(bd.tail_local) @ bd.matrix_local.to_3x3().to_4x4()).inverted(), Matrix.Identity(4)
def _make_curves_obj(name: str, pts: np.ndarray, radii: np.ndarray, mat: Any, rig: Any, col: Any) -> tuple[Any, Any]:
    n_c, k_p = int(pts.shape[0]), int(pts.shape[1]); cd = bpy.data.hair_curves.new(f"{name}_Data"); cd.add_curves([k_p] * n_c); cd.position_data.foreach_set("vector", pts.astype(np.float32).reshape(-1))
    (cd.attributes.get("radius") or cd.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", radii.astype(np.float32).reshape(-1))
    (cd.attributes.get("curve_type") or cd.attributes.new("curve_type", "INT8", "CURVE")).data.foreach_set("value", np.zeros(n_c, dtype=np.int8))
    cd.materials.append(mat); obj = bpy.data.objects.new(name, cd); col.objects.link(obj); _bone_parent_to_head(obj, rig)
    if hasattr(obj, "cycles"): obj.cycles.use_motion_blur = False
    return obj, cd
def _build_espresso_hair_mat(local_root: Any, name: str = "Mat_Goyal_Hair_Espresso", is_facial: bool = False) -> Any:
    """Rich dimensional matte-satin dark-espresso hair (AgX cinema grooming)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, info, oi, tc, ns = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeHairInfo", "ShaderNodeObjectInfo", "ShaderNodeTexCoord", "ShaderNodeTexNoise"))
    if local_root is not None: tc.object = local_root
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 340.0, 4.0, 0.56; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    mr_i, mr_h = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange"); mr_i.clamp, mr_h.clamp = True, True
    mr_i.inputs["From Min"].default_value, mr_i.inputs["From Max"].default_value = 0.06, 0.78; mr_h.inputs["From Min"].default_value, mr_h.inputs["From Max"].default_value = 0.42, 0.94
    nt.links.new(info.outputs["Intercept"], mr_i.inputs["Value"]); nt.links.new(_mix_nd(nt, "FLOAT", 0.34, _mix_nd(nt, "FLOAT", 0.08, info.outputs["Random"], oi.outputs["Random"]), mr_i.outputs["Result"]), mr_h.inputs["Value"])
    c_root, c_body, c_sheen = ((0.0018, 0.0011, 0.0007, 1.0), (0.0056, 0.0033, 0.0019, 1.0), (0.0110, 0.0062, 0.0033, 1.0)) if is_facial else ((0.0022, 0.0013, 0.0008, 1.0), (0.0095, 0.0055, 0.0030, 1.0), (0.0160, 0.0105, 0.0070, 1.0))
    col_str = _mix_nd(nt, "RGBA", _mix_nd(nt, "FLOAT", 0.28 if is_facial else 0.74, 0.0, mr_h.outputs["Result"]), _mix_nd(nt, "RGBA", mr_i.outputs["Result"], c_root, c_body, clamp_res=True), c_sheen, clamp_res=True)
    nt.links.new(_mix_nd(nt, "RGBA", info.outputs["Is Strand"], _mix_nd(nt, "RGBA", ns.outputs["Fac"], c_root, c_body, clamp_res=True), col_str, clamp_res=True), bsdf.inputs["Base Color"])
    for k, v in ((("Roughness", 0.48), ("Specular IOR Level", 0.08), ("Anisotropic", 0.45), ("Coat Weight", 0.02), ("Coat Roughness", 0.36), ("Sheen Weight", 0.02)) if is_facial else (("Roughness", 0.44), ("Specular IOR Level", 0.10), ("Anisotropic", 0.72), ("Coat Weight", 0.03), ("Coat Roughness", 0.32), ("Sheen Weight", 0.02))): _set_in(bsdf, k, v)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _build_surface_tbn_gn(body: Any) -> Any:
    """Blender 5.3 GN: deforms facial Curves via body UVMap orthonormal T/B/N frame (Armature + 20 FACS shape keys)."""
    name = f"GN_Goyal_SurfaceTBN_{body.name}"
    if (ng := bpy.data.node_groups.get(name)) is not None: return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no, oi = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput"), ng.nodes.new("GeometryNodeObjectInfo"); oi.transform_space, oi.inputs["Object"].default_value = "RELATIVE", body
    _na = lambda nm: (nd := ng.nodes.new("GeometryNodeInputNamedAttribute"), setattr(nd, "data_type", "FLOAT_VECTOR"), setattr(nd.inputs["Name"], "default_value", nm), nd.outputs["Attribute"])[3]
    uv_m, su, st, lc = _na("UVMap"), _na("surf_uv"), _na("surf_uv_t"), _na("loc_tbn")
    pos_i, nrm_i = ng.nodes.new("GeometryNodeInputPosition"), ng.nodes.new("GeometryNodeInputNormal")
    def _suv(vo: Any, uo: Any) -> Any:
        nd = ng.nodes.new("GeometryNodeSampleUVSurface"); nd.data_type = "FLOAT_VECTOR"
        for src, dst in ((oi.outputs["Geometry"], "Mesh"), (vo, "Value"), (uv_m, "UV Map"), (uo, "Sample UV")): ng.links.new(src, nd.inputs[dst])
        return nd.outputs["Value"]
    def _vm(op: str, a: Any, b: Any = None, sc: Any = None) -> Any:
        nd = ng.nodes.new("ShaderNodeVectorMath"); nd.operation = op; ng.links.new(a, nd.inputs[0])
        if b is not None: ng.links.new(b, nd.inputs[1])
        if sc is not None: ng.links.new(sc, nd.inputs["Scale"])
        return nd.outputs["Value"] if op == "DOT_PRODUCT" else nd.outputs["Vector"]
    p0, pt, n0 = _suv(pos_i.outputs["Position"], su), _suv(pos_i.outputs["Position"], st), _suv(nrm_i.outputs["Normal"], su)
    N = _vm("NORMALIZE", n0); rt = _vm("SUBTRACT", pt, p0); T = _vm("NORMALIZE", _vm("SUBTRACT", rt, _vm("SCALE", N, sc=_vm("DOT_PRODUCT", rt, N)))); B = _vm("NORMALIZE", _vm("CROSS_PRODUCT", N, T))
    sep = ng.nodes.new("ShaderNodeSeparateXYZ"); ng.links.new(lc, sep.inputs["Vector"])
    off = _vm("ADD", _vm("ADD", _vm("SCALE", T, sc=sep.outputs["X"]), _vm("SCALE", B, sc=sep.outputs["Y"])), _vm("SCALE", N, sc=sep.outputs["Z"]))
    sp = ng.nodes.new("GeometryNodeSetPosition"); ng.links.new(ni.outputs[0], sp.inputs["Geometry"]); ng.links.new(_vm("ADD", p0, off), sp.inputs["Position"]); ng.links.new(sp.outputs["Geometry"], no.inputs[0]); return ng
def _attach_surface_tbn(obj: Any, cd: Any, body: Any, uv0: np.ndarray, uvt: np.ndarray, loc_tbn: np.ndarray) -> None:
    if "UVMap" not in body.data.uv_layers: return
    for nm, tp, dm, arr in (("surf_uv", "FLOAT2", "CURVE", uv0), ("surf_uv_t", "FLOAT2", "CURVE", uvt), ("loc_tbn", "FLOAT_VECTOR", "POINT", loc_tbn)):
        cd.attributes.new(nm, tp, dm).data.foreach_set("vector", arr.astype(np.float32).reshape(-1))
    obj.modifiers.new("SurfaceTBNFollow", "NODES").node_group = _build_surface_tbn_gn(body)
_hairline_z_np = lambda x, y: 1.701 + 0.011 * _ss_np(0.020, 0.044, np.abs(x)) - 0.038 * _ss_np(0.049, 0.068, np.abs(x)) + 0.0011 * (0.60 * np.sin(x * 78.0 + 0.6) + 0.40 * np.cos(x * 165.0 - y * 55.0))
_ear_dist_np = lambda P, pad=0.0: np.sqrt(((np.abs(P[:, 0]) - _EAR_C[0]) / (_EAR_RAD[0] + pad)) ** 2 + ((P[:, 1] - _EAR_C[1]) / (_EAR_RAD[1] + pad)) ** 2 + ((P[:, 2] - _EAR_C[2]) / (_EAR_RAD[2] + pad)) ** 2)
_ear_keepout_np = lambda P: _ear_dist_np(P, 0.0) < 1.0
def _scalp_mask_np(P: np.ndarray, exit_hole: tuple[np.ndarray, float] | None, cap_inset: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax, z_hl = np.abs(x), _hairline_z_np(x, y)
    y_tf, z_np = -0.100 + 0.016 * (1.0 - _ss_np(1.655, 1.704, z)), 1.588 + 0.020 * _ss_np(0.028, 0.068, ax) + 0.008 * (1.0 - _ss_np(-0.030, 0.015, y))
    if cap_inset > 0.0:
        d_hl, d_tf, d_np, d_sd, ed = np.where(y < -0.046, z - (z_hl + cap_inset), 0.04), np.where((y < -0.046) & (z < 1.716), y - (y_tf + cap_inset), 0.04), z - (z_np + cap_inset + 0.005), z - (1.652 - 0.036 * _cos_np(-0.055, 0.045, y)), _ear_dist_np(P, cap_inset + 0.002)
        ok, ew = (d_hl >= 0.0) & (d_tf >= 0.0) & (d_np >= 0.0) & (d_sd >= 0.0) & (ed >= 1.0), np.minimum(np.minimum(_ss_np(0.0, 0.011, d_hl), _ss_np(0.0, 0.011, d_tf)), np.minimum(_ss_np(0.0, 0.011, d_np), np.minimum(_ss_np(0.0, 0.011, d_sd), _ss_np(1.0, 1.18, ed))))
    else:
        y_sb = -0.084 + 0.008 * (1.0 - _ss_np(1.605, 1.655, z)) - 0.006 * _ss_np(1.662, 1.690, z); front = y < -0.046
        is_sb = (ax > 0.055) & front & (y >= y_sb) & (z >= 1.605) & (z < 1.694)
        ok = (z >= 1.588) & ~_ear_keepout_np(P) & np.where(front, ((z >= z_hl) & ~((z < 1.696) & (y < y_tf))) | is_sb, z >= z_np)
        ew = np.where(front, np.where(is_sb, np.minimum(_ss_np(1.605, 1.622, z), _ss_np(0.0, 0.006, y - y_sb)), np.minimum(_ss_np(0.0, 0.016, z - z_hl), _ss_np(0.0, 0.012, np.where(z < 1.696, y - y_tf, 0.025)))), _ss_np(0.0, 0.014, z - z_np))
    if exit_hole is not None:
        ec, er = exit_hole; d_ex = np.linalg.norm(P - ec, axis=1)
        ok &= (d_ex >= er + cap_inset) & ((cap_inset > 0.0) | ~((y > 0.005) & (np.hypot(x - ec[0], z - ec[2]) < er)))
        ew = np.minimum(ew, _ss_np(0.0, 0.012 if cap_inset > 0.0 else 0.008, d_ex - (er + cap_inset)))
    return ok, np.clip(ew, 0.0 if cap_inset > 0.0 else 0.05, 1.0)
def _build_skull_hf(body_me: Any, ear_slots: set[int]) -> tuple[np.ndarray, np.ndarray]:
    bm_s, vmap = bmesh.new(), {}
    for poly in body_me.polygons:
        if poly.material_index in ear_slots or poly.center.z < 1.545: continue
        try: bm_s.faces.new([vmap.setdefault(vi, bm_s.verts.new(body_me.vertices[vi].co)) for vi in poly.vertices])
        except ValueError: pass
    bvh_s = BVHTree.FromBMesh(bm_s); bm_s.free(); na, ne = 128, 64; rad_g, nrm_g, hit = np.zeros((ne, na), np.float32), np.zeros((ne, na, 3), np.float32), np.zeros((ne, na), bool)
    for ie in range(ne):
        el = -0.45 * math.pi + 0.95 * math.pi * ie / (ne - 1); ce, se = math.cos(el), math.sin(el)
        for ia in range(na):
            az = -math.pi + math.tau * ia / na; d = Vector((ce * math.cos(az), ce * math.sin(az), se)); loc, nrm, _, dist = bvh_s.ray_cast(_HEAD_C, d, 0.25)
            if loc is not None: nn = (nrm if nrm.dot(d) >= 0.0 else -nrm).normalized(); rad_g[ie, ia], nrm_g[ie, ia], hit[ie, ia] = dist, (nn.x, nn.y, nn.z), True
            else: nrm_g[ie, ia] = (d.x, d.y, d.z)
    for _ in range(18):
        if np.all(hit): break
        h = hit.astype(np.float32); rh = rad_g * h; wt = np.roll(h, 1, 1) + np.roll(h, -1, 1) + np.pad(h[:-1], ((1, 0), (0, 0))) + np.pad(h[1:], ((0, 1), (0, 0)))
        sm = np.roll(rh, 1, 1) + np.roll(rh, -1, 1) + np.pad(rh[:-1], ((1, 0), (0, 0))) + np.pad(rh[1:], ((0, 1), (0, 0)))
        upd = (~hit) & (wt > 0.0); rad_g[upd], hit[upd] = sm[upd] / wt[upd], True
    rad_g[~hit] = 0.074; return rad_g, nrm_g
def _sample_hf_np(P: np.ndarray, rad_g: np.ndarray, nrm_g: np.ndarray, hc: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    ne, na = rad_g.shape; dv = P - hc; r = np.maximum(np.linalg.norm(dv, axis=1), 1e-6); u = dv / r[:, None]
    fa, fe = ((np.arctan2(u[:, 1], u[:, 0]) + np.pi) / (2.0 * np.pi)) * na, ((np.arcsin(np.clip(u[:, 2], -1.0, 1.0)) + 0.45 * np.pi) / (0.95 * np.pi)) * (ne - 1)
    ia0, ie0 = np.floor(fa).astype(np.int32) % na, np.clip(np.floor(fe).astype(np.int32), 0, ne - 2); ia1, ie1 = (ia0 + 1) % na, ie0 + 1
    ta, te = (fa - np.floor(fa)).astype(np.float32), np.clip(fe - ie0, 0.0, 1.0).astype(np.float32); w00, w01, w10, w11 = (1 - ta) * (1 - te), ta * (1 - te), (1 - ta) * te, ta * te
    rs = rad_g[ie0, ia0] * w00 + rad_g[ie0, ia1] * w01 + rad_g[ie1, ia0] * w10 + rad_g[ie1, ia1] * w11
    ns = nrm_g[ie0, ia0] * w00[:, None] + nrm_g[ie0, ia1] * w01[:, None] + nrm_g[ie1, ia0] * w10[:, None] + nrm_g[ie1, ia1] * w11[:, None]
    return rs, ns / np.maximum(np.linalg.norm(ns, axis=1, keepdims=True), 1e-6), u, r
def _build_scalp_cap(body_me: Any, ear_slots: set[int], exit_hole: tuple[np.ndarray, float] | None, rig: Any, col: Any) -> Any:
    """Wide matte dark-espresso crown/occiput under-cap inset 7mm from hairline & ears (ZERO pink scalp gleam under 16spp OIDN)."""
    v_ok, v_al = _scalp_mask_np(np.array([v.co for v in body_me.vertices], np.float32), exit_hole, cap_inset=0.007); p_ok, _ = _scalp_mask_np(np.array([p.center for p in body_me.polygons], np.float32), exit_hole, cap_inset=0.007); bm, v_map, v_a = bmesh.new(), {}, {}
    for pi, poly in enumerate(body_me.polygons):
        if poly.material_index in ear_slots or not p_ok[pi] or not all(v_ok[vi] for vi in poly.vertices): continue
        fvs = []
        for vi in poly.vertices:
            if (bv := v_map.get(vi)) is None:
                v = body_me.vertices[vi]; nrm = v.normal if v.normal.dot(v.co - _HEAD_C) >= 0.0 else -v.normal; bv = bm.verts.new(v.co + nrm.normalized() * 0.00025); v_map[vi], v_a[vi] = bv, float(v_al[vi])
            fvs.append(bv)
        try: bm.faces.new(fvs)
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new("Hero_Goyal_ScalpCap_Mesh"); mat = bpy.data.materials.get("Mat_Goyal_ScalpCap") or bpy.data.materials.new("Mat_Goyal_ScalpCap"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, mx, bsdf, tr, lp, attr = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeLightPath", "ShaderNodeAttribute")); attr.attribute_name, bsdf.inputs["Base Color"].default_value = "scalp_alpha", (0.012, 0.009, 0.007, 1.0)
    for k, v in (("Roughness", 0.92), ("Specular IOR Level", 0.04), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)): _set_in(bsdf, k, v)
    for src, dst in ((attr.outputs["Fac"], bsdf.inputs["Alpha"]), (lp.outputs["Is Shadow Ray"], mx.inputs[0]), (bsdf.outputs["BSDF"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs[0], out.inputs["Surface"])): nt.links.new(src, dst)
    me.materials.append(mat); bm.verts.index_update(); idx_a = {bv.index: v_a[vi] for vi, bv in v_map.items()}; bm.to_mesh(me); bm.free()
    if me.polygons: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.attributes.new("scalp_alpha", "FLOAT", "POINT").data.foreach_set("value", [idx_a.get(i, 0.0) for i in range(len(me.vertices))]); me.update(); obj = bpy.data.objects.new("Hero_Goyal_ScalpCap", me); col.objects.link(obj); obj.visible_shadow = False; _bone_parent_to_head(obj, rig)
    if hasattr(obj, "cycles"): obj.cycles.use_motion_blur = False
    return obj
def _build_scalp_hair(body_me: Any, ear_slots: set[int], exit_hole: tuple[np.ndarray, float] | None, rig: Any, col: Any, mat_hair: Any, n_strands: int = 32000) -> tuple[Any, dict[str, Any]]:
    """32k-strand open-forehead swept-up arching quiff with 5 soft wave crests, seamless temples & strictly downward rear flow."""
    verts = np.array([v.co for v in body_me.vertices], dtype=np.float32); hc = np.array(_HEAD_C, dtype=np.float32); ta, tb, tc, tn, tar = [], [], [], [], []
    for lt in body_me.loop_triangles:
        if body_me.polygons[lt.polygon_index].material_index in ear_slots: continue
        a, b, c = verts[lt.vertices[0]], verts[lt.vertices[1]], verts[lt.vertices[2]]; cen = (a + b + c) / 3.0
        if cen[2] < 1.584 or (ln := float(np.linalg.norm(cr := np.cross(b - a, c - a)))) < 2e-9: continue
        nm = cr / ln; ta.append(a); tb.append(b); tc.append(c); tn.append(nm if float(np.dot(nm, cen - hc)) >= 0.0 else -nm); tar.append(ln * 0.5)
    A, B, C, TN = np.array(ta, np.float32), np.array(tb, np.float32), np.array(tc, np.float32), np.array(tn, np.float32)
    cdf = np.cumsum(np.array(tar, np.float64)); cdf /= cdf[-1]; rad_g, nrm_g = _build_skull_hf(body_me, ear_slots); rng, n_cl, k_pts = np.random.default_rng(7704), 136, 9
    def _sample_roots(n_need: int, feather: bool = True) -> tuple[np.ndarray, np.ndarray]:
        pl, nl, tot = [], [], 0
        while tot < n_need:
            m = max(4096, int((n_need - tot) * 2.8)); ti = np.clip(np.searchsorted(cdf, rng.random(m)), 0, len(A) - 1)
            u, v = rng.random(m).astype(np.float32), rng.random(m).astype(np.float32); fl = (u + v) > 1.0; u, v = np.where(fl, 1.0 - u, u), np.where(fl, 1.0 - v, v)
            P = A[ti] + (B[ti] - A[ti]) * u[:, None] + (C[ti] - A[ti]) * v[:, None]; ok, ew = _scalp_mask_np(P, exit_hole)
            if feather:
                d_hl = P[:, 2] - _hairline_z_np(P[:, 0], P[:, 1]); in_f = (P[:, 1] < -0.055) & (np.abs(P[:, 0]) < 0.062) & (P[:, 2] >= 1.672) & (d_hl < 0.016)
                ok &= rng.random(m) < np.where(in_f, 0.18 + 0.82 * np.clip((d_hl + rng.uniform(-0.0028, 0.0028, m)) / 0.014, 0.0, 1.0), np.where(ew < 0.75, 0.35 + 0.65 * ew, 1.0))
            if np.any(ok): pl.append(P[ok]); nl.append(TN[ti][ok]); tot += int(np.sum(ok))
        return np.concatenate(pl)[:n_need], np.concatenate(nl)[:n_need]
    def _zones(P: np.ndarray) -> tuple[np.ndarray, ...]:
        ax, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; is_r, rear = _ss_np(_X_PART - 0.005, _X_PART + 0.005, P[:, 0]), _cos_np(-0.055, 0.045, y); top_z = _ss_np(1.662, 1.702, z) * (1.0 - rear)
        quiff, fade = _ss_np(1.668, 1.702, z) * _ss_np(_X_PART - 0.014, _X_PART + 0.018, P[:, 0]) * (1.0 - _ss_np(0.046, 0.068, P[:, 0])) * (1.0 - _cos_np(-0.075, 0.035, y)), 1.0 - _ss_np(1.652, 1.682, z)
        sb, hl = _ss_np(0.054, 0.062, ax) * _ss_np(-0.008, -0.026, y) * (1.0 - _ss_np(1.664, 1.682, z)), (1.0 - _ss_np(0.0, 0.024, z - _hairline_z_np(P[:, 0], y))) * _ss_np(-0.048, -0.088, y) * _ss_np(1.672, 1.688, z)
        return tuple(a.astype(np.float32) for a in (is_r, rear, top_z, quiff, fade, sb, hl * (1.0 - sb)))
    def _flow(P: np.ndarray, N: np.ndarray) -> np.ndarray:
        is_r, rear, top_z, quiff, fade, sb, hl = _zones(P); front, near_p = _ss_np(-0.048, -0.088, P[:, 1])[:, None], np.exp(-((P[:, 0] - _X_PART) / 0.015) ** 2) * top_z
        v_tr, v_tl = np.array((0.56, 0.62, 0.55), np.float32)[None, :] + np.array((0.18, 0.16, 0.28), np.float32)[None, :] * near_p[:, None], np.array((-0.24, 0.68, 0.69), np.float32) * front + np.array((-0.28, 0.86, -0.42), np.float32) * (1.0 - front)
        tmpl = (_ss_np(0.048, 0.062, np.abs(P[:, 0])) * _ss_np(-0.010, -0.040, P[:, 1]) * _ss_np(1.646, 1.664, P[:, 2]) * (1.0 - _ss_np(1.684, 1.704, P[:, 2])))[:, None]
        w_f = ((v_tr * is_r[:, None] + v_tl * (1.0 - is_r[:, None])) * (1.0 - fade[:, None]) + np.array((0.0, 0.44, -0.90), np.float32)[None, :] * fade[:, None] + np.array((0.44, 0.48, 0.76), np.float32)[None, :] * (0.72 * quiff[:, None])) * (1.0 - 0.68 * tmpl) + np.array((0.0, 0.90, -0.26), np.float32)[None, :] * (0.68 * tmpl)
        rx, ry = P[:, 0] - 0.015, P[:, 1] - 0.015; rl, ww = np.maximum(np.hypot(rx, ry), 1e-4), _ss_np(1.675, 1.735, P[:, 2])
        v_rear = np.stack(((rx / rl) * 0.16 * ww, 0.36 + 0.30 * ww + 0.14 * ww * np.clip(ry / rl, 0.0, 1.0), -0.93 + 0.42 * ww), axis=1)
        abv_e = (_ss_np(-0.082, -0.052, P[:, 1]) * _ss_np(1.644, 1.662, P[:, 2]))[:, None]; v_sb = np.array((0.0, 0.24, -0.97), np.float32)[None, :] * (1.0 - abv_e) + np.array((0.0, 0.68, -0.73), np.float32)[None, :] * abv_e
        v_hl = np.stack((0.52 * (2.0 * is_r - 0.24), np.full(len(P), 0.58, np.float32), np.full(len(P), 0.74, np.float32)), axis=1)
        w = ((w_f * (1.0 - rear[:, None]) + v_rear * rear[:, None]) * (1.0 - sb[:, None]) + v_sb * sb[:, None]) * (1.0 - 0.88 * hl[:, None]) + v_hl * (0.88 * hl[:, None])
        if exit_hole is not None:
            ec, er = exit_hole; dv = P - ec; dl = np.linalg.norm(dv, axis=1); near = (dl < er + 0.015) & (P[:, 1] > -0.01)
            if np.any(near): w[near] += (dv[near] / np.maximum(dl[near], 1e-5)[:, None]) * (1.8 * (1.0 - _ss_np(er, er + 0.015, dl[near]))[:, None])
        dot_n = np.sum(w * N, axis=1, keepdims=True); lift_m = np.clip(np.maximum(hl, quiff * front[:, 0]), 0.0, 1.0)[:, None]
        tg = w - N * (dot_n * (1.0 - 0.85 * lift_m) + np.minimum(0.0, dot_n) * (0.85 * lift_m)); return tg / np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
    def _trace(P0: np.ndarray, N0: np.ndarray, jit: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        n = len(P0); is_r, rear, top_z, quiff, fade, sb, hl = _zones(P0); m_qh = np.maximum(quiff, hl * 0.92)
        lr, ll, lf, lsb, lre = (rng.uniform(0.064, 0.088, n), rng.uniform(0.034, 0.052, n), rng.uniform(0.009, 0.018, n), rng.uniform(0.009, 0.016, n), rng.uniform(0.036, 0.050, n)) if jit else (np.full(n, 0.076), np.full(n, 0.043), np.full(n, 0.013), np.full(n, 0.012), np.full(n, 0.043))
        lhl = (lr * is_r + ll * (1.0 - is_r)) * (0.94 + (rng.uniform(-0.08, 0.08, n) if jit else 0.0))
        if jit: lhl = np.where((P0[:, 1] < -0.055) & (P0[:, 2] - _hairline_z_np(P0[:, 0], P0[:, 1]) < 0.006) & (rng.random(n) < 0.08) & (sb < 0.25), rng.uniform(0.016, 0.026, n), lhl)
        lf, lsb, lre = lf * (0.55 + 0.45 * _ss_np(1.592, 1.656, P0[:, 2])), lsb * (0.62 + 0.38 * _ss_np(1.605, 1.655, P0[:, 2])), lre * (0.34 + 0.66 * _ss_np(1.596, 1.656, P0[:, 2]))
        step = (((((((lr * is_r + ll * (1.0 - is_r)) * (1.0 - fade) + lf * fade) * (1.0 - rear) + lre * rear) * (1.0 - sb) + lsb * sb) * (1.0 - hl) + lhl * hl) * (0.76 + 0.24 * _ss_np(1.0, 1.38, _ear_dist_np(P0, 0.0)))) / float(k_pts - 1)).astype(np.float32)
        w5_ph, r_taper, base_l = ((P0[:, 0] * 0.84 - P0[:, 1] * 0.54) * (5.0 * math.tau / 0.125) + 0.35 * np.sin(P0[:, 1] * 42.0)).astype(np.float32), 1.0 - 0.35 * rear, 0.0026 + 0.0062 * _ss_np(1.635, 1.725, P0[:, 2])
        loft = ((base_l * (1.0 - top_z) + 0.0130 * top_z * (0.48 + 0.52 * is_r) + 0.0155 * m_qh * (0.82 + 0.32 * (0.5 + 0.5 * np.sin(w5_ph)))) * (1.0 - 0.55 * sb) * r_taper).astype(np.float32)
        ph, wamp = (w5_ph * 0.55 + P0[:, 1] * 28.0 + (rng.uniform(-0.30, 0.30, n) if jit else 0.0)).astype(np.float32), ((0.0002 + 0.0058 * top_z * (0.35 + 0.65 * is_r) + 0.0018 * quiff) * (1.0 - 0.85 * sb) * (1.0 - 0.85 * rear)).astype(np.float32)
        pts = np.empty((n, k_pts, 3), dtype=np.float32); pts[:, 0, :] = P0 + N0 * 0.00035; d = _flow(P0, N0); up_m = (1.0 - rear) * (1.0 - sb); lu_f = np.stack((0.36 * (2.0 * is_r - 0.22), np.full(n, 0.46, np.float32), np.full(n, 0.82, np.float32)), axis=1)
        for i in range(1, k_pts):
            t = i / float(k_pts - 1); arch = (math.sin(math.pi * (t ** 0.88)) * 0.90 + 0.14 * t * (1.0 - rear)) * loft; bt = min(0.82, 0.42 + 0.20 * i)
            dd = d * (0.64 + 0.36 * t) + np.stack((0.44 * (2.0 * is_r - 0.22) * m_qh, 0.48 * m_qh, np.full(n, 0.78, np.float32)), axis=1) * (((0.56 * ((1.0 - t) ** 0.85) * m_qh + 0.12 * top_z) * up_m)[:, None])
            dd /= np.maximum(np.linalg.norm(dd, axis=1, keepdims=True), 1e-6); q = pts[:, i - 1, :] + dd * step[:, None]; rs, nq, u, r = _sample_hf_np(q, rad_g, nrm_g, hc)
            fq = (m_qh * _ss_np(-0.025, -0.095, q[:, 1]) * up_m)[:, None]; lu = u * (1.0 - 0.80 * fq) + lu_f * (0.80 * fq); lu /= np.maximum(np.linalg.norm(lu, axis=1, keepdims=True), 1e-6)
            q = q * (1.0 - bt) + (hc + u * (rs + 0.00075)[:, None] + lu * arch[:, None]) * bt; rs2, nq, u2, r2 = _sample_hf_np(q, rad_g, nrm_g, hc)
            q = np.where((r2 < rs2 + 0.00060)[:, None], hc + u2 * (rs2 + 0.00060)[:, None], q); sax = np.cross(d, nq); sln = np.linalg.norm(sax, axis=1, keepdims=True)
            pts[:, i, :] = q + np.where(sln > 1e-5, sax / np.maximum(sln, 1e-5), 0.0) * (np.sin(t * 1.48 * math.pi + ph) * wamp * (t ** 0.85))[:, None]
            d = d * 0.56 + _flow(pts[:, i, :], nq) * 0.44; d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        return pts, top_z, sb, quiff
    C0, CN = _sample_roots(n_cl, False); C_pts, _, _, _ = _trace(C0, CN, False); P0, N0 = _sample_roots(n_strands, True); S_pts, top_z, sb_w, q_w = _trace(P0, N0, True)
    c_side, p_side, p_rear_w, t_arr = (C0[:, 0] > _X_PART), (P0[:, 0] > _X_PART), _cos_np(-0.055, 0.045, P0[:, 1]).astype(np.float32), np.linspace(0.0, 1.0, k_pts, dtype=np.float32)
    pull_t = (t_arr ** 1.60) * (1.0 - 0.16 * np.maximum(0.0, (t_arr - 0.72) / 0.28))
    for s0 in range(0, n_strands, 4000):
        s1 = min(n_strands, s0 + 4000); d2 = np.sum((P0[s0:s1, None, :] - C0[None, :, :]) ** 2, axis=2) + (p_side[s0:s1, None] != c_side[None, :]) * (0.04 * (1.0 - p_rear_w[s0:s1, None])) + (np.abs(P0[s0:s1, None, 2] - C0[None, :, 2]) > 0.025) * 0.015
        top4 = np.argpartition(d2, 4, axis=1)[:, :4]; w4 = 1.0 / (np.take_along_axis(d2, top4, axis=1) + 2.2e-4); w4 /= np.sum(w4, axis=1, keepdims=True)
        S_pts[s0:s1] += (np.sum(C_pts[top4] * w4[:, :, None, None], axis=1) - S_pts[s0:s1]) * (pull_t[None, :, None] * ((0.26 + 0.08 * np.maximum(top_z[s0:s1], q_w[s0:s1])) * (1.0 - 0.55 * sb_w[s0:s1]))[:, None, None])
    fly = (rng.random(n_strands) < 0.055) & (top_z > 0.45) & (sb_w < 0.1); S_pts[fly, 1:, 2] += ((rng.uniform(0.0010, 0.0025, int(np.sum(fly))) * (1.0 - p_rear_w[fly]))[:, None] * t_arr[1:][None, :]).astype(np.float32)
    front_m, sb_hug, F = ((P0[:, 1] < -0.055) & (np.abs(P0[:, 0]) < 0.062) & (P0[:, 2] >= 1.672) & (sb_w < 0.35)), np.repeat((np.abs(P0[:, 0]) > 0.055) & (P0[:, 1] >= -0.088) & (P0[:, 1] <= -0.010) & (P0[:, 2] <= 1.678), k_pts), S_pts.reshape(-1, 3).copy()
    for _ in range(3):
        rs, _, u, r = _sample_hf_np(F, rad_g, nrm_g, hc); low, hi_sb = r < (rs + 0.00060), sb_hug & (r > (rs + 0.0052))
        if np.any(low): F[low] = hc + u[low] * (rs[low] + 0.00060)[:, None]
        if np.any(hi_sb): F[hi_sb] = hc + u[hi_sb] * (rs[hi_sb] + 0.0052)[:, None]
        ax, sx = np.abs(F[:, 0]), np.where(F[:, 0] >= 0.0, 1.0, -1.0); ex, ey, ez = (ax - _EAR_C[0]) / _EAR_RAD[0], (F[:, 1] - _EAR_C[1]) / _EAR_RAD[1], (F[:, 2] - _EAR_C[2]) / _EAR_RAD[2]; me = (ex * ex + ey * ey + ez * ez) < 1.0404
        if np.any(me):
            ex_m, ey_m, ez_m = np.clip(ex[me], -0.90, -0.22), ey[me], np.where(ez[me] >= -0.1, np.maximum(ez[me], 0.15), ez[me])
            yz_l, tgt_yz = np.maximum(np.hypot(ey_m, ez_m), 1e-5), np.sqrt(np.maximum(0.06, 1.038 ** 2 - ex_m * ex_m))
            F[me, 0], F[me, 1], F[me, 2] = sx[me] * (_EAR_C[0] + ex_m * _EAR_RAD[0]), _EAR_C[1] + (ey_m / yz_l) * tgt_yz * _EAR_RAD[1], _EAR_C[2] + (ez_m / yz_l) * tgt_yz * _EAR_RAD[2]
        z_hl_f = _hairline_z_np(F[:, 0], F[:, 1]); mf = (F[:, 1] < -0.094) & (np.abs(F[:, 0]) < 0.060) & (F[:, 2] < z_hl_f)
        if np.any(mf): F[mf, 2] = z_hl_f[mf] + 0.0010
        if exit_hole is not None:
            ec, er = exit_hole; dv = F - ec; dl = np.linalg.norm(dv, axis=1); mx = dl < er + 0.0004
            if np.any(mx): F[mx] = ec + (dv[mx] / np.maximum(dl[mx], 1e-5)[:, None]) * (er + 0.0005)
    S_pts = F.reshape(n_strands, k_pts, 3); S_pts[front_m, 1:, 2] = np.maximum(S_pts[front_m, 1:, 2], P0[front_m, 2:3] + 0.0014); S_pts[front_m, 1:, 1] = np.maximum(S_pts[front_m, 1:, 1], P0[front_m, 1:2] - 0.0014)
    d01 = S_pts[front_m, 1] - S_pts[front_m, 0]; dl01 = np.maximum(np.linalg.norm(d01, axis=1), 1e-5)
    if np.any(fix_u := (d01[:, 2] / dl01) < 0.52): idx_f = np.flatnonzero(front_m)[fix_u]; S_pts[idx_f, 1, 2] = S_pts[idx_f, 0, 2] + np.maximum(d01[fix_u, 2], dl01[fix_u] * 0.55)
    r0, r1 = np.where(fly, 0.000280, 0.000305).astype(np.float32), np.where(fly, 0.000085, 0.000095).astype(np.float32)
    obj, _ = _make_curves_obj("Hero_Goyal_Hair_Curves", S_pts, (r0[:, None] + (r1 - r0)[:, None] * (t_arr ** 2.3)[None, :]).astype(np.float32), mat_hair, rig, col); fp = S_pts.reshape(-1, 3)
    f_viols = int(np.sum((S_pts[front_m, 1:, 2] < P0[front_m, 2:3] + 0.0009) | (S_pts[front_m, 1:, 1] < P0[front_m, 1:2] - 0.0031))) + int(np.sum((fp[:, 1] < -0.095) & (np.abs(fp[:, 0]) < 0.060) & (fp[:, 2] < _hairline_z_np(fp[:, 0], fp[:, 1]) - 0.0005)))
    return obj, {"hair_strands": n_strands, "hair_points": n_strands * k_pts, "forehead_droop_violations": f_viols, "ear_poke_violations": int(np.sum(_ear_keepout_np(fp))), "min_exit_hole_dist_mm": round(float(np.min(np.linalg.norm(fp - exit_hole[0], axis=1))) * 1000.0, 2) if exit_hole is not None else None}
def _tri_uv_tbn(me: Any, uv_lay: Any, lt_idx: int, pt: Vector) -> tuple[tuple[float, float], tuple[float, float], Vector, Vector, Vector, Vector]:
    lt = me.loop_triangles[lt_idx]; v0, v1, v2 = (me.vertices[vi].co for vi in lt.vertices); n0, n1, n2 = (me.vertices[vi].normal for vi in lt.vertices); u0, u1, u2 = (uv_lay[li].uv for li in lt.loops)
    e0, e1, ep = v1 - v0, v2 - v0, pt - v0; d00, d01, d11, d20, d21 = e0.dot(e0), e0.dot(e1), e1.dot(e1), ep.dot(e0), ep.dot(e1)
    den = max(1e-12, d00 * d11 - d01 * d01); w1 = max(0.03, min(0.94, (d11 * d20 - d01 * d21) / den)); w2 = max(0.03, min(0.94 - w1, (d00 * d21 - d01 * d20) / den)); w0 = max(0.03, 1.0 - w1 - w2); inv_s = 1.0 / (w0 + w1 + w2); w0, w1, w2 = w0 * inv_s, w1 * inv_s, w2 * inv_s
    p_s, uv_s, tgt = v0 * w0 + v1 * w1 + v2 * w2, u0 * w0 + u1 * w1 + u2 * w2, ((1.0, 0.0, 0.0) if w0 <= min(w1, w2) else ((0.0, 1.0, 0.0) if w1 <= w2 else (0.0, 0.0, 1.0)))
    wt0, wt1, wt2 = w0 * 0.72 + tgt[0] * 0.28, w1 * 0.72 + tgt[1] * 0.28, w2 * 0.72 + tgt[2] * 0.28; p_t, uv_t, N = v0 * wt0 + v1 * wt1 + v2 * wt2, u0 * wt0 + u1 * wt1 + u2 * wt2, (n0 * w0 + n1 * w1 + n2 * w2).normalized()
    raw_t = p_t - p_s; T = raw_t - N * raw_t.dot(N); T = T.normalized() if T.length > 1e-7 else (Vector((1.0, 0.0, 0.0)) if abs(N.x) < 0.8 else Vector((0.0, 1.0, 0.0))).cross(N).normalized()
    return (uv_s.x, uv_s.y), (uv_t.x, uv_t.y), p_s, T, N.cross(T).normalized(), N
def _build_brows_and_lashes(body: Any, body_me: Any, bvh_tris: BVHTree, uv_lay: Any, brow_src: Any, lash_src: Any, rig: Any, col: Any, mat_f: Any) -> tuple[Any, int, Any, int]:
    """2,200 lush feathered masculine 3D brow hairs (10.5mm head -> 4.5mm tail, 0.13->0.035mm) + 340 lashes with SurfaceTBN FACS."""
    rng, n_brows, kb = np.random.default_rng(7711), 2200, 5; tb = np.linspace(0.0, 1.0, kb, dtype=np.float32)
    b_pts, b_uv0, b_uvt, b_loc, b_rad, brow_obj, lash_obj = [], [], [], [], [], None, None
    if brow_src is not None:
        for side in (-1.0, 1.0):
            if not (sp := [p.center for p in brow_src.data.polygons if (p.center.x * side) > 0.004]): continue
            pts_s = np.array([(c.x * side, c.y, c.z) for c in sp], dtype=np.float32); x0, x1 = float(pts_s[:, 0].min()), float(pts_s[:, 0].max())
            sts = [sub.mean(axis=0) for bi in range(8) if len(sub := pts_s[(pts_s[:, 0] >= x0 + (x1 - x0) * bi / 8.0 - 1e-5) & (pts_s[:, 0] <= x0 + (x1 - x0) * (bi + 1) / 8.0 + 1e-5)])]
            if len(sts) < 2: continue
            st_a = np.array(sts, np.float32); u_st = (st_a[:, 0] - st_a[0, 0]) / max(1e-5, float(st_a[-1, 0] - st_a[0, 0])); made_s, tries = 0, 0
            while made_s < n_brows // 2 and tries < 30000:
                tries += 1; u = float(rng.random())
                if rng.random() > (0.58 + 0.42 * math.sin(math.pi * (0.06 + 0.88 * u))): continue
                xu, yu, zu = (float(np.interp(u, u_st, st_a[:, ci])) for ci in range(3))
                hu, is_edge = 0.0112 * (1.0 - 0.598 * (u ** 1.15)), rng.random() < 0.22
                vn = ((1.0 if rng.random() < 0.5 else -1.0) * float(rng.uniform(0.42, 0.60))) if is_edge else float(rng.uniform(-0.48, 0.48))
                if (hit := bvh_tris.find_nearest(Vector((side * xu, yu - 0.003, zu + 0.0015 + vn * hu))))[0] is None: continue
                uv0, uvt, ps, T, B, N = _tri_uv_tbn(body_me, uv_lay, hit[2], hit[0]); out_n = (-N if N.y > 0.0 else N).normalized()
                ang = 0.92 * ((1.0 - u) ** 1.85) - 0.38 * max(0.0, u - 0.54) + (0.26 - 0.52 * max(0.0, min(1.0, vn + 0.50))) + float(rng.uniform(-0.11, 0.11))
                rt = Vector((side * math.cos(ang), 0.16 * u, math.sin(ang))); tang = (rt - out_n * rt.dot(out_n)).normalized()
                ln = (float(rng.uniform(0.0048, 0.0072)) if is_edge else float(rng.uniform(0.0066, 0.0098))) * (0.64 + 0.40 * math.sin(math.pi * max(0.08, min(0.92, u))))
                pts_h = [ps + tang * (ln * pt) + out_n * pn for pt, pn in zip((0.0, 0.22, 0.52, 0.80, 1.0), (-0.00022, 0.00020, 0.00056, 0.00046, 0.00018))]
                r0_b, r1_b = (0.000105, 0.000028) if is_edge else (0.000130, 0.000035)
                b_pts.append(pts_h); b_uv0.append(uv0); b_uvt.append(uvt); b_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_h]); b_rad.append(r0_b + (r1_b - r0_b) * tb); made_s += 1
        if b_pts:
            brow_obj, brow_cd = _make_curves_obj("Hero_Goyal_Brows_Curves", np.array(b_pts, np.float32), np.array(b_rad, np.float32), mat_f, rig, col)
            _attach_surface_tbn(brow_obj, brow_cd, body, np.array(b_uv0, np.float32), np.array(b_uvt, np.float32), np.array(b_loc, np.float32))
    l_pts, l_uv0, l_uvt, l_loc, l_rad = [], [], [], [], []
    if lash_src is not None:
        bm_l = bmesh.new(); bm_l.from_mesh(lash_src.data); bm_l.verts.ensure_lookup_table(); vis, comps = set(), []
        for v in bm_l.verts:
            if v.index in vis: continue
            st, comp = [v], []; vis.add(v.index)
            while st:
                cur = st.pop(); comp.append(cur.co.copy())
                for e in cur.link_edges:
                    if (nb := e.other_vert(cur)).index not in vis: vis.add(nb.index); st.append(nb)
            if len(comp) >= 8: comps.append(comp)
        bm_l.free(); z_mid = sum(sum(p.z for p in c) / len(c) for c in comps) / max(1, len(comps))
        for comp in comps:
            cx, cz = sum(p.x for p in comp) / len(comp), sum(p.z for p in comp) / len(comp); side, is_up, xs = (1.0 if cx > 0.0 else -1.0), (cz > z_mid), [p.x for p in comp]
            x0, x1, nb = min(xs), max(xs), (18 if is_up else 12)
            roots = [sum(sorted(cand, key=lambda p: p.y, reverse=True)[:2], Vector()) / float(min(2, len(cand))) for bi in range(nb) if (cand := [p for p in comp if x0 + (x1 - x0) * bi / nb <= p.x <= x0 + (x1 - x0) * (bi + 1) / nb + 1e-6])]
            if len(roots) < 2: continue
            for i_s in range(n_st := (115 if is_up else 55)):
                u = (i_s + 0.25 + 0.5 * float(rng.random())) / n_st; pf = u * (len(roots) - 1); i0 = min(len(roots) - 2, int(pf))
                if (hit := bvh_tris.find_nearest(roots[i0].lerp(roots[i0 + 1], pf - i0)))[0] is None: continue
                uv0, uvt, ps, T, B, N = _tri_uv_tbn(body_me, uv_lay, hit[2], hit[0]); out_n, lat = (-N if N.y > 0.0 else N).normalized(), (u if side > 0.0 else 1.0 - u)
                env, fx = (0.55 + 0.55 * math.sin(math.pi * (0.08 + 0.82 * lat))) * (0.80 + 0.35 * lat), side * (0.14 + 0.65 * lat) + float(rng.uniform(-0.08, 0.08))
                ln, r0, r1, dirs = (float(rng.uniform(0.0048, 0.0066)) * env, 0.000072, 0.000015, (Vector((fx * 0.6, -0.96, -0.08)).normalized(), Vector((fx * 1.0, -0.80, 0.36)).normalized(), Vector((fx * 1.15, -0.52, 0.68)).normalized())) if is_up else (float(rng.uniform(0.0024, 0.0036)) * env, 0.000050, 0.000012, (Vector((fx * 0.5, -0.94, -0.22)).normalized(), Vector((fx * 0.8, -0.78, -0.46)).normalized(), Vector((fx * 1.0, -0.60, -0.60)).normalized()))
                cur = ps - out_n * 0.00012; pts_l = [cur.copy()]
                for k in range(1, kb):
                    st = k / float(kb - 1); cur = cur + (dirs[0].lerp(dirs[1], st * 2.0) if st <= 0.5 else dirs[1].lerp(dirs[2], (st - 0.5) * 2.0)).normalized() * (ln / float(kb - 1)); pts_l.append(cur.copy())
                l_pts.append(pts_l); l_uv0.append(uv0); l_uvt.append(uvt); l_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_l]); l_rad.append(r0 + (r1 - r0) * tb)
        if l_pts:
            lash_obj, lash_cd = _make_curves_obj("Hero_Goyal_Lashes_Curves", np.array(l_pts, np.float32), np.array(l_rad, np.float32), mat_f, rig, col)
            _attach_surface_tbn(lash_obj, lash_cd, body, np.array(l_uv0, np.float32), np.array(l_uvt, np.float32), np.array(l_loc, np.float32))
    return brow_obj, len(b_pts), lash_obj, len(l_pts)
def _build_stubble_curves(body: Any, body_me: Any, uv_lay: Any, rig: Any, col: Any, mat_f: Any, n_hairs: int = 4500) -> tuple[Any, int]:
    """4,500 short (1.3mm) tapered 3-day designer stubble hairs bound to body UVMap TBN (follows jaw + FACS)."""
    lip_slots = {i for i, sl in enumerate(body.material_slots) if sl.material and "lip" in sl.material.name.lower()}; tris, areas = [], []
    for lt_idx, lt in enumerate(body_me.loop_triangles):
        if body_me.polygons[lt.polygon_index].material_index in lip_slots: continue
        v0, v1, v2 = (body_me.vertices[vi].co for vi in lt.vertices); cen = (v0 + v1 + v2) / 3.0
        if (1.518 <= cen.z <= 1.604 and cen.y < -0.068 and abs(cen.x) < 0.068) and (ar := ((v1 - v0).cross(v2 - v0)).length * 0.5) > 1e-9: tris.append((lt_idx, v0, v1, v2)); areas.append(ar)
    cdf = np.cumsum(np.array(areas, np.float64)); cdf /= cdf[-1]; rng = np.random.default_rng(7733); s_pts, s_uv0, s_uvt, s_loc, tries = [], [], [], [], 0
    while len(s_pts) < n_hairs and tries < n_hairs * 18 and tris:
        tries += 1; lt_idx, v0, v1, v2 = tris[int(np.searchsorted(cdf, float(rng.random())))]; a, b = float(rng.random()), float(rng.random())
        if a + b > 1.0: a, b = 1.0 - a, 1.0 - b
        p = v0 + (v1 - v0) * a + (v2 - v0) * b; ax = abs(p.x)
        if (p.y < -0.118 and ((p.x / 0.032) ** 2 + ((p.z - 1.570) / 0.0142) ** 2) < 1.0) or (ax < 0.021 and p.z > 1.589): continue
        is_st, is_ch = (ax < 0.030 and 1.580 <= p.z <= 1.589 and p.y < -0.126), (ax < 0.038 and 1.520 <= p.z <= 1.557 and p.y < -0.098)
        t_ch = max(0.0, min(1.0, (ax - 0.026) / 0.036)); z_top = 1.572 + 0.026 * (t_ch * t_ch * (3.0 - 2.0 * t_ch))
        is_jw = (1.522 <= p.z <= z_top) and (p.y < -0.074 - 0.024 * max(0.0, min(1.0, (1.548 - p.z) / 0.028)))
        if not (is_st or is_ch or is_jw) or (is_jw and not is_ch and p.z > z_top - 0.010 and rng.random() > (z_top - p.z) / 0.010): continue
        uv0, uvt, ps, T, B, N = _tri_uv_tbn(body_me, uv_lay, lt_idx, p); out_n = (N if N.dot(ps - _HEAD_C) >= 0.0 else -N).normalized()
        ln, down = float(rng.uniform(0.0011, 0.00155)), Vector((math.copysign(0.30, ps.x) if is_st else math.copysign(0.10, ps.x), 0.16, -0.92)).normalized()
        tang = down - out_n * down.dot(out_n); tang = tang.normalized() if tang.length > 1e-5 else Vector((0.0, 0.0, -1.0))
        dg = (tang * 0.72 + out_n * 0.28 + Vector((float(rng.uniform(-0.10, 0.10)), float(rng.uniform(-0.08, 0.08)), float(rng.uniform(-0.08, 0.08))))).normalized()
        pts_s = [ps - out_n * 0.00025, ps + dg * (ln * 0.50) + out_n * 0.00022, ps + dg * ln + out_n * 0.00010]
        s_pts.append(pts_s); s_uv0.append(uv0); s_uvt.append(uvt); s_loc.append([((q - ps).dot(T), (q - ps).dot(B), (q - ps).dot(N)) for q in pts_s])
    obj, cd = _make_curves_obj("Hero_Goyal_Stubble_Curves", np.array(s_pts, np.float32), np.broadcast_to(np.array((0.000095, 0.000060, 0.000025), np.float32)[None, :], (len(s_pts), 3)).copy(), mat_f, rig, col)
    _attach_surface_tbn(obj, cd, body, np.array(s_uv0, np.float32), np.array(s_uvt, np.float32), np.array(s_loc, np.float32)); return obj, len(s_pts)
def build_goyal_hero_hair(body: Any, rig: Any, col: Any, local_root: Any = None, skull_exit_hole: tuple[float, ...] | None = None) -> dict[str, Any]:
    """Build Goyal S Mo signature 32k silky layered side-parted hair, 2.2k feathered 3D brows, 340 lashes & 4.5k stubble."""
    _configure_cycles_curves(bpy.context.scene); lr, brow_src, lash_src = (local_root if local_root is not None else rig), None, None
    exit_hole = (np.array(skull_exit_hole[:3], np.float32), float(skull_exit_hole[3]) if len(skull_exit_hole) >= 4 and skull_exit_hole[3] is not None else _DEFAULT_EXIT_R) if skull_exit_hole is not None else None
    for ch in list(rig.children) + list(bpy.data.objects):
        nl = ch.name.lower()
        if "short04" in nl: ch.hide_render, ch.hide_viewport = True, True
        elif "eyebrow002" in nl and brow_src is None: brow_src = ch; ch.hide_render, ch.hide_viewport = True, True
        elif "eyelashes01" in nl and lash_src is None: lash_src = ch; ch.hide_render, ch.hide_viewport = True, True
    orig_pose, saved_mods = rig.data.pose_position, [(m, m.show_viewport) for m in body.modifiers]; rig.data.pose_position = "REST"
    for m in body.modifiers: m.show_viewport = (m.name == "Hide helpers") and m.show_viewport
    bpy.context.view_layer.update(); ev_b = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); body_me = ev_b.to_mesh()
    try:
        body_me.calc_loop_triangles(); uv_lay = body_me.uv_layers["UVMap"].data; ear_slots = {i for i, sl in enumerate(body.material_slots) if sl.material and "ear" in sl.material.name.lower()}
        bvh_tris = BVHTree.FromPolygons([v.co for v in body_me.vertices], [tuple(lt.vertices) for lt in body_me.loop_triangles]); mat_hair, mat_face = _build_espresso_hair_mat(lr, "Mat_Goyal_Hair_Espresso", False), _build_espresso_hair_mat(lr, "Mat_Goyal_FacialHair_Espresso", True)
        cap_obj = _build_scalp_cap(body_me, ear_slots, exit_hole, rig, col); hair_obj, h_stats = _build_scalp_hair(body_me, ear_slots, exit_hole, rig, col, mat_hair, n_strands=32000)
        brow_obj, brow_cnt, lash_obj, lash_cnt = _build_brows_and_lashes(body, body_me, bvh_tris, uv_lay, brow_src, lash_src, rig, col, mat_face); stub_obj, stub_cnt = _build_stubble_curves(body, body_me, uv_lay, rig, col, mat_face, n_hairs=4500)
    finally:
        ev_b.to_mesh_clear(); rig.data.pose_position = orig_pose
        for m, sv in saved_mods: m.show_viewport = sv
        bpy.context.view_layer.update()
    return {"hair": hair_obj, "scalp_cap": cap_obj, "brows": brow_obj, "lashes": lash_obj, "stubble": stub_obj, "brow_count": brow_cnt, "lash_count": lash_cnt, "stubble_count": stub_cnt, "material_hair": mat_hair, "material_facial": mat_face, **h_stats}
