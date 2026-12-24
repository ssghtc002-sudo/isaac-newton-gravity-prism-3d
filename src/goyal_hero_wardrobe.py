"""goyal_hero_wardrobe.py — 10/10 Goyal S Mo Signature Wardrobe (Blender 5.3.0)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy, numpy as np  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
for _p in (Path(__file__).resolve().parent, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets  # noqa: E402
_sstep = lambda e0, e1, x: (t := max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))) * t * (3.0 - 2.0 * t)
_set_in = lambda nd, nm, v: (setattr(s, "default_value", v) if (s := nd.inputs.get(nm)) is not None and not s.is_linked else None)
_bvh_from_me = lambda me, mf=None: BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons if mf is None or p.material_index == mf])
_lnk = lambda nt, *ps: [nt.links.new(a, b) for a, b in ps]
def _set_mesh_mats(me: Any, mats: list[Any]) -> None:
    while len(me.materials): me.materials.pop()
    for m in mats: me.materials.append(m)
def _mix(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True
    if dt == "RGBA": nd.blend_type = blend
    (setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0]))
    i0, i1, oi = (6, 7, 2) if dt == "RGBA" else (2, 3, 0)
    for idx, val in ((i0, a), (i1, b)): (nt.links.new(val, nd.inputs[idx]) if hasattr(val, "node") else setattr(nd.inputs[idx], "default_value", val if dt == "RGBA" else float(val)))
    return nd.outputs[oi]
_mix_rgba, _mix_float = (lambda nt, f, a, b, bl="MIX": _mix(nt, "RGBA", f, a, b, bl)), (lambda nt, f, a, b: _mix(nt, "FLOAT", f, a, b))
def _bvh_eval(obj: Any, only_mod: str | None = None, mf: int | None = None) -> BVHTree:
    saved = [(m, m.show_viewport) for m in obj.modifiers] if only_mod is not None else None
    if saved is not None:
        for m in obj.modifiers: m.show_viewport = (m.name == only_mod)
        bpy.context.view_layer.update()
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); bvh = _bvh_from_me(me, mf); ev.to_mesh_clear()
    if saved is not None: [setattr(m, "show_viewport", sv) for m, sv in saved]
    return bvh
def _fetch_fabric_maps(kind: str) -> tuple[dict[str, Path], str]:
    src = {"overshirt": (("Fabric030", lambda: cc0_assets.fetch_ambientcg_pbr("Fabric030", res="2K-JPG")), ("denim_fabric_05", lambda: cc0_assets.fetch_polyhaven_pbr("denim_fabric_05", res="2k"))), "jeans": (("denim_fabric_06", lambda: cc0_assets.fetch_polyhaven_pbr("denim_fabric_06", res="2k")), ("denim_fabric", lambda: cc0_assets.fetch_polyhaven_pbr("denim_fabric", res="2k"))), "boots": (("Leather027", lambda: cc0_assets.fetch_ambientcg_pbr("Leather027", res="2K-JPG")), ("leather_red_02", lambda: cc0_assets.fetch_polyhaven_pbr("leather_red_02", res="2k")))}
    for aid, fn in src.get(kind, ()):
        try:
            if (m := fn()): return m, aid
        except Exception: continue  # noqa: BLE001
    return {}, ""
def _build_fabric_pbr_mat(name: str, maps: dict[str, Path], tint: tuple[float, float, float], lr: Any, *, scale: float, rough: float, spec: float, sheen: float, sheen_tint: tuple[float, float, float], sheen_rough: float = 0.65, rough_range: tuple[float, float] | None = None, normal_str: float = 0.90, twill_scale: float = 0.0, twill_str: float = 0.0, twill_dist: float = 0.00034, wear_str: float = 0.0, wear_z: tuple[float, float] = (1.32, 1.47), wrinkle_str: float = 0.0, wrinkle_dist: float = 0.008, ao_dist: float = 0.06, ao_lo: float = 0.18, backfacing_rgb: tuple[float, float, float] | None = None, coat: float = 0.0, albedo_gamma: float = 1.25, bw_range: tuple[float, float] = (0.020, 0.180)) -> Any:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping"))
    if lr is not None: tc.object = lr
    mp.inputs["Scale"].default_value = (scale, scale, scale); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(fp: Path, nc: bool) -> Any:
        nd = nt.nodes.new("ShaderNodeTexImage"); im = bpy.data.images.load(str(fp), check_existing=True); im.colorspace_settings.name = "Non-Color" if nc else "sRGB"; nd.image = im; nt.links.new(mp.outputs["Vector"], nd.inputs["Vector"]); return nd
    if "albedo" in maps:
        gam, bw, mr = (nt.nodes.new(t) for t in ("ShaderNodeGamma", "ShaderNodeRGBToBW", "ShaderNodeMapRange"))
        gam.inputs["Gamma"].default_value, mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = albedo_gamma, True, bw_range[0], bw_range[1]
        _lnk(nt, (_img(maps["albedo"], False).outputs["Color"], gam.inputs["Color"]), (gam.outputs["Color"], bw.inputs["Color"]), (bw.outputs["Val"], mr.inputs["Value"]))
        col_s = _mix_rgba(nt, mr.outputs["Result"], (tint[0]*0.46, tint[1]*0.46, tint[2]*0.46, 1.0), (tint[0]*1.62, tint[1]*1.62, tint[2]*1.62, 1.0))
        if "ao" in maps: col_s = _mix_rgba(nt, 0.38, col_s, _mix_rgba(nt, 1.0, col_s, _img(maps["ao"], True).outputs["Color"], "MULTIPLY"))
    else:
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 24.0, 0.35; nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        col_s = _mix_rgba(nt, wv.outputs["Fac"], (tint[0]*0.62, tint[1]*0.62, tint[2]*0.62, 1.0), (tint[0]*1.38, tint[1]*1.38, tint[2]*1.38, 1.0))
    tw_h = wear_m = wr_f = None
    if twill_str > 1e-4 and twill_scale > 1e-3:
        mp_t, wv_t, ns_t = (nt.nodes.new(t) for t in ("ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise"))
        mp_t.inputs["Rotation"].default_value, wv_t.wave_type, wv_t.bands_direction, wv_t.wave_profile = (0.0, 0.0, 0.7854), "BANDS", "X", "SAW"
        wv_t.inputs["Scale"].default_value, wv_t.inputs["Distortion"].default_value, wv_t.inputs["Detail"].default_value, wv_t.inputs["Detail Scale"].default_value, ns_t.inputs["Scale"].default_value, ns_t.inputs["Detail"].default_value, ns_t.inputs["Roughness"].default_value = twill_scale, 0.32, 2.0, 2.0, twill_scale*3.6, 6.0, 0.68
        _lnk(nt, (mp.outputs["Vector"], mp_t.inputs["Vector"]), (mp_t.outputs["Vector"], wv_t.inputs["Vector"]), (mp.outputs["Vector"], ns_t.inputs["Vector"]))
        tw_h = _mix_float(nt, 0.32, wv_t.outputs["Fac"], ns_t.outputs["Fac"]); col_s = _mix_rgba(nt, tw_h, _mix_rgba(nt, 1.0, col_s, (0.91, 0.91, 0.91, 1.0), "MULTIPLY"), col_s)
    if wear_str > 1e-4:
        geo, mr_p, sep, mr_z, ns_w, mr_n, mul_a, mul_b, hsv = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeMapRange", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeHueSaturation"))
        mr_p.clamp, mr_p.inputs["From Min"].default_value, mr_p.inputs["From Max"].default_value, mr_z.clamp, mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value, mr_z.inputs["To Min"].default_value, mr_z.inputs["To Max"].default_value = True, 0.512, 0.585, True, wear_z[0], wear_z[1], 0.28, 1.0
        ns_w.inputs["Scale"].default_value, ns_w.inputs["Detail"].default_value, ns_w.inputs["Roughness"].default_value, mr_n.clamp, mr_n.inputs["From Min"].default_value, mr_n.inputs["From Max"].default_value, mr_n.inputs["To Max"].default_value, mul_a.operation, mul_b.operation, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 26.0, 8.0, 0.72, True, 0.36, 0.74, wear_str, "MULTIPLY", "MULTIPLY", 0.86, 1.24
        _lnk(nt, (geo.outputs["Pointiness"], mr_p.inputs["Value"]), (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["Z"], mr_z.inputs["Value"]), (tc.outputs["Object"], ns_w.inputs["Vector"]), (ns_w.outputs["Fac"], mr_n.inputs["Value"]), (mr_p.outputs["Result"], mul_a.inputs[0]), (mr_z.outputs["Result"], mul_a.inputs[1]), (mul_a.outputs["Value"], mul_b.inputs[0]), (mr_n.outputs["Result"], mul_b.inputs[1]), (col_s, hsv.inputs["Color"]))
        wear_m = mul_b.outputs["Value"]; col_s = _mix_rgba(nt, wear_m, col_s, hsv.outputs["Color"])
    if wrinkle_str > 1e-4:
        mp_w, w_f, n_f, mul = (nt.nodes.new(t) for t in ("ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMath"))
        mp_w.inputs["Rotation"].default_value, mp_w.inputs["Scale"].default_value, w_f.wave_type, w_f.bands_direction, mul.operation = (0.42, -0.34, 0.62), (1.0, 1.0, 0.44), "BANDS", "DIAGONAL", "MULTIPLY"
        w_f.inputs["Scale"].default_value, w_f.inputs["Distortion"].default_value, w_f.inputs["Detail"].default_value, w_f.inputs["Detail Scale"].default_value, n_f.inputs["Scale"].default_value, n_f.inputs["Detail"].default_value, n_f.inputs["Roughness"].default_value = 3.6, 5.2, 3.2, 1.6, 6.0, 4.2, 0.58
        _lnk(nt, (tc.outputs["Object"], mp_w.inputs["Vector"]), (mp_w.outputs["Vector"], w_f.inputs["Vector"]), (mp_w.outputs["Vector"], n_f.inputs["Vector"]), (w_f.outputs["Fac"], mul.inputs[0]), (n_f.outputs["Fac"], mul.inputs[1]))
        wr_f = mul.outputs["Value"]; col_s = _mix_rgba(nt, wr_f, _mix_rgba(nt, 1.0, col_s, (0.80, 0.80, 0.80, 1.0), "MULTIPLY"), col_s)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 8, ao_dist; col_s = _mix_rgba(nt, ao.outputs["AO"], _mix_rgba(nt, 1.0, col_s, (ao_lo, ao_lo, ao_lo, 1.0), "MULTIPLY"), col_s)
    if backfacing_rgb is not None: col_s = _mix_rgba(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], col_s, (*backfacing_rgb, 1.0))
    nt.links.new(col_s, bsdf.inputs["Base Color"]); r_lo, r_hi = rough_range if rough_range is not None else (max(0.20, rough - 0.05), min(0.95, rough + 0.05)); r_src = None
    if "roughness" in maps:
        mr_r = nt.nodes.new("ShaderNodeMapRange"); mr_r.clamp, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = True, r_lo, r_hi; nt.links.new(_img(maps["roughness"], True).outputs["Color"], mr_r.inputs["Value"]); r_src = mr_r.outputs["Result"]
    elif tw_h is not None: r_src = _mix_float(nt, tw_h, r_lo, r_hi)
    if r_src is not None:
        if tw_h is not None and "roughness" in maps: r_src = _mix_float(nt, 0.24, r_src, _mix_float(nt, tw_h, r_lo, r_hi))
        nt.links.new(_mix_float(nt, wear_m, r_src, min(0.94, r_hi)) if wear_m is not None else r_src, bsdf.inputs["Roughness"])
    else: _set_in(bsdf, "Roughness", rough)
    for k, v in (("Specular IOR Level", spec), ("Sheen Weight", sheen), ("Sheen Roughness", sheen_rough), ("Sheen Tint", (*sheen_tint, 1.0)), ("Coat Weight", coat), ("Coat Roughness", 0.26)): _set_in(bsdf, k, v)
    if "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", normal_str; nt.links.new(_img(maps["normal"], True).outputs["Color"], nm.inputs["Color"]); mn = nm.outputs["Normal"]
    else:
        wv_b, bmp0 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeBump"); wv_b.wave_type, wv_b.bands_direction, wv_b.inputs["Scale"].default_value, bmp0.inputs["Strength"].default_value, bmp0.inputs["Distance"].default_value = "BANDS", "DIAGONAL", 28.0, 0.20, 0.00045; _lnk(nt, (mp.outputs["Vector"], wv_b.inputs["Vector"]), (wv_b.outputs["Fac"], bmp0.inputs["Height"])); mn = bmp0.outputs["Normal"]
    for h_s, b_s, b_d in ((tw_h, twill_str, twill_dist), (wr_f, wrinkle_str, wrinkle_dist)):
        if h_s is not None: bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value, bn.inputs["Distance"].default_value = b_s, b_d; _lnk(nt, (h_s, bn.inputs["Height"]), (mn, bn.inputs["Normal"])); mn = bn.outputs["Normal"]
    _lnk(nt, (mn, bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])); return mat
def _build_detail_mats(lr: Any) -> tuple[Any, Any, Any, Any, Any]:
    def _new(nm: str) -> tuple[Any, Any, Any, Any]:
        m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bsdf, tc = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord"))
        if lr is not None: tc.object = lr
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return m, nt, bsdf, tc
    def _st(nm: str, lo: tuple[float, float, float], hi: tuple[float, float, float], sc: float, rgh: float, shn: float, shn_t: tuple[float, float, float]) -> Any:
        m, nt, bsdf, tc = _new(nm); wv, wy, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeBump"))
        wv.wave_type, wv.bands_direction, wv.wave_profile, wv.inputs["Scale"].default_value, wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "BANDS", "X", "SAW", sc, "BANDS", "Y", sc*2.2, 0.34, 0.00036
        _lnk(nt, (tc.outputs["UV"], wv.inputs["Vector"]), (tc.outputs["UV"], wy.inputs["Vector"]), (_mix_float(nt, 0.22, wv.outputs["Fac"], wy.outputs["Fac"]), bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (_mix_rgba(nt, wv.outputs["Fac"], (*lo, 1.0), (*hi, 1.0)), bsdf.inputs["Base Color"]))
        [_set_in(bsdf, k, v) for k, v in (("Roughness", rgh), ("Specular IOR Level", 0.12), ("Sheen Weight", shn), ("Sheen Roughness", 0.58), ("Sheen Tint", (*shn_t, 1.0)))]; return m
    m_st, m_gst = _st("Mat_Goyal_Cognac_TopStitch", (0.125, 0.064, 0.030), (0.225, 0.122, 0.058), 15.0, 0.80, 0.34, (0.58, 0.36, 0.20)), _st("Mat_Goyal_Denim_GoldStitch", (0.360, 0.230, 0.075), (0.680, 0.460, 0.160), 12.5, 0.72, 0.40, (0.96, 0.82, 0.50))
    m_btn, nt, bsdf, tc = _new("Mat_Goyal_Horn_Button"); mp_h, wv_h, ns_h, mr_r, bmp_h = (nt.nodes.new(t) for t in ("ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
    mp_h.inputs["Scale"].default_value, wv_h.wave_type, wv_h.bands_direction, wv_h.inputs["Scale"].default_value, wv_h.inputs["Distortion"].default_value, wv_h.inputs["Detail"].default_value, ns_h.inputs["Scale"].default_value, ns_h.inputs["Detail"].default_value, ns_h.inputs["Roughness"].default_value, mr_r.clamp, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value, bmp_h.inputs["Strength"].default_value, bmp_h.inputs["Distance"].default_value = (1.0, 1.0, 2.6), "BANDS", "DIAGONAL", 24.0, 4.5, 3.0, 220.0, 6.0, 0.65, True, 0.48, 0.62, 0.10, 0.00025
    _lnk(nt, (tc.outputs["Object"], mp_h.inputs["Vector"]), (mp_h.outputs["Vector"], wv_h.inputs["Vector"]), (tc.outputs["Object"], ns_h.inputs["Vector"])); hf = _mix_float(nt, 0.38, wv_h.outputs["Fac"], ns_h.outputs["Fac"])
    _lnk(nt, (_mix_rgba(nt, hf, (0.014, 0.009, 0.006, 1.0), (0.048, 0.028, 0.016, 1.0)), bsdf.inputs["Base Color"]), (hf, mr_r.inputs["Value"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]), (hf, bmp_h.inputs["Height"]), (bmp_h.outputs["Normal"], bsdf.inputs["Normal"]))
    [_set_in(bsdf, k, v) for k, v in (("Specular IOR Level", 0.34), ("Coat Weight", 0.06), ("Coat Roughness", 0.38))]
    m_tee, nt, bsdf, tc = _new("Mat_Goyal_WhiteCotton_Tee"); ao, wv, wy, ns_c, bmp = (nt.nodes.new(t) for t in ("ShaderNodeAmbientOcclusion", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeBump"))
    ao.samples, ao.inputs["Distance"].default_value, wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value, wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value, ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, ns_c.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 8, 0.045, "BANDS", "X", 185.0, 0.32, 2.0, "BANDS", "Z", 360.0, 420.0, 6.0, 0.70, 0.22, 0.00042
    _lnk(nt, (tc.outputs["Object"], wv.inputs["Vector"]), (tc.outputs["Object"], wy.inputs["Vector"]), (tc.outputs["Object"], ns_c.inputs["Vector"])); rib_h = _mix_float(nt, 0.28, _mix_float(nt, 0.24, wv.outputs["Fac"], wy.outputs["Fac"]), ns_c.outputs["Fac"]); tee_c = _mix_rgba(nt, ao.outputs["AO"], (0.33, 0.32, 0.30, 1.0), (0.64, 0.62, 0.59, 1.0))
    _lnk(nt, (_mix_rgba(nt, rib_h, _mix_rgba(nt, 1.0, tee_c, (0.92, 0.92, 0.92, 1.0), "MULTIPLY"), tee_c), bsdf.inputs["Base Color"]), (_mix_float(nt, rib_h, 0.84, 0.92), bsdf.inputs["Roughness"]), (rib_h, bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]))
    [_set_in(bsdf, k, v) for k, v in (("Specular IOR Level", 0.07), ("Sheen Weight", 0.44), ("Sheen Roughness", 0.66), ("Sheen Tint", (0.94, 0.92, 0.89, 1.0)))]
    m_br, nt, bsdf, tc = _new("Mat_Goyal_Antique_Brass"); ns, mr_r, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, mr_r.clamp, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 190.0, 6.0, 0.62, True, 0.22, 0.38, 0.08, 0.00025
    _lnk(nt, (tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], mr_r.inputs["Value"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (_mix_rgba(nt, ns.outputs["Fac"], (0.24, 0.14, 0.05, 1.0), (0.46, 0.30, 0.11, 1.0)), bsdf.inputs["Base Color"]), (mr_r.outputs["Result"], bsdf.inputs["Roughness"]))
    [_set_in(bsdf, k, v) for k, v in (("Metallic", 0.96), ("Anisotropic", 0.35), ("Specular IOR Level", 0.50))]; return m_st, m_btn, m_tee, m_gst, m_br
def _poly_bone_weights(me: Any, fidx: int, vg_map: dict[int, str], bones: set[str], cache: dict[int, list[tuple[str, float]]]) -> list[tuple[str, float]]:
    if fidx in cache: return cache[fidx]
    poly, acc = me.polygons[fidx], {}; inv_n = 1.0 / max(1, len(poly.vertices))
    for vi in poly.vertices:
        for g in me.vertices[vi].groups:
            if (gn := vg_map.get(g.group)) and gn in bones and g.weight > 0.004: acc[gn] = acc.get(gn, 0.0) + g.weight * inv_n
    cache[fidx] = sorted(((k, v) for k, v in acc.items() if v > 0.004), key=lambda x: x[1], reverse=True); return cache[fidx]
def _finalize_rigged_mesh(name: str, bm: Any, mats: list[Any], idx_ws: list[tuple[int, list[tuple[str, float]]]], ref: Any, rig: Any, col: Any) -> Any:
    if (old := bpy.data.objects.get(name)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)
    bm.to_mesh(me); bm.free()
    if me.polygons: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update(); obj = bpy.data.objects.new(name, me); obj.parent = rig; col.objects.link(obj); obj.matrix_parent_inverse, obj.matrix_local, dst_vgs = ref.matrix_parent_inverse.copy(), ref.matrix_local.copy(), {}
    for vi, ws in idx_ws:
        for gn, wt in ws: vg = dst_vgs.get(gn) or obj.vertex_groups.new(name=gn); dst_vgs[gn] = vg; vg.add([vi], min(1.0, wt), "REPLACE")
    obj.modifiers.new("Armature", "ARMATURE").object = rig; return obj
def _connected_comps(bm: Any) -> list[list[Any]]:
    vis: set[int] = set(); comps: list[list[Any]] = []
    for v in bm.verts:
        if v.index in vis: continue
        st, comp = [v], []; vis.add(v.index)
        while st:
            cur = st.pop(); comp.append(cur)
            for e in cur.link_edges:
                if (nb := e.other_vert(cur)).index not in vis: vis.add(nb.index); st.append(nb)
        comps.append(comp)
    comps.sort(key=len, reverse=True); return comps
def _apply_anatomical_cloth_folds(shirt: Any) -> None:
    """Vectorized multi-direction anatomical cloth tension folds (chest, placket pulls, collar, elbow/sleeve, waist)."""
    me = shirt.data; n = len(me.vertices); co, vn = np.empty(n * 3, dtype=np.float64), np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co); me.vertices.foreach_get("normal", vn); co, vn = co.reshape(n, 3), vn.reshape(n, 3); x, y, z, ax = co[:, 0], co[:, 1], co[:, 2], np.abs(co[:, 0])
    ss = lambda e0, e1, v: (t := np.clip((v - e0) / max(1e-6, e1 - e0), 0.0, 1.0)) * t * (3.0 - 2.0 * t); main_m = np.zeros(n, dtype=bool)
    for p in me.polygons:
        if p.material_index == 0: main_m[list(p.vertices)] = True
    rl, tl, rr, tr = np.hypot(x - 0.175, z - 1.375), np.arctan2(z - 1.375, -(x - 0.175)), np.hypot(-x - 0.175, z - 1.375), np.arctan2(z - 1.375, -(-x - 0.175))
    f_diag = 0.0021 * ss(0.05, -0.06, y)*ss(0.96, 1.06, z)*(1.0 - ss(1.40, 1.45, z))*(np.sin(5.2*tl + 0.35 + 14.0*rl)*np.exp(-((rl - 0.145)/0.115)**2)*ss(0.02, 0.08, x + 0.08) + np.sin(5.0*tr + 0.92 + 13.5*rr)*np.exp(-((rr - 0.145)/0.115)**2)*ss(0.02, 0.08, -x + 0.08))
    plk_env = ss(-0.075, -0.115, y)*np.exp(-((ax - 0.028)/0.026)**2)*ss(0.006, 0.015, ax)
    f_plk = sum(0.00105 * plk_env * np.exp(-((z - zb)/0.014)**2) * np.cos((z - zb)*210.0) for zb in (1.036, 1.100, 1.164, 1.228, 1.292, 1.356, 1.420))
    f_col = 0.0013 * ss(1.378, 1.400, z)*(1.0 - ss(1.442, 1.462, z))*ss(0.052, 0.074, ax)*(1.0 - ss(0.145, 0.175, ax))*ss(0.01, -0.05, y) * np.sin((z - 1.41)*95.0 - ax*42.0 + 0.4*np.sign(x))
    f_slv = 0.0021 * ss(0.195, 0.235, ax)*(1.0 - ss(0.475, 0.505, ax))*ss(1.00, 1.06, z)*(np.exp(-((ax - 0.345)/0.085)**2) + 0.55*np.exp(-((ax - 0.245)/0.055)**2))*(0.68*np.sin(ax*86.0 + z*24.0 + 0.5*np.sign(x)) + 0.32*np.sin(ax*142.0 - y*36.0))
    f_wst = 0.00185 * ss(0.90, 0.95, z)*(1.0 - ss(1.13, 1.20, z))*(1.0 - ss(0.175, 0.215, ax))*(0.65*np.sin(x*42.0 + z*16.0 + 0.4) + 0.35*np.sin(x*74.0 - z*22.0))
    f_bk = 0.0015 * ss(0.02, 0.07, y)*ss(1.00, 1.12, z)*(1.0 - ss(1.40, 1.46, z))*(1.0 - ss(0.18, 0.22, ax)) * np.sin(x*34.0 + z*28.0)
    keep = (1.0 - np.maximum((1.0 - ss(0.058, 0.076, ax))*ss(1.374, 1.394, z)*ss(-0.015, -0.055, y), ss(1.452, 1.468, z)))*(1.0 - 0.78*ss(0.026, 0.038, ax)*(1.0 - ss(0.114, 0.128, ax))*ss(1.254, 1.268, z)*(1.0 - ss(1.350, 1.364, z))*ss(-0.04, -0.09, y)) * main_m.astype(np.float64)
    co += vn * np.clip((f_diag + f_plk + f_col + f_slv + f_wst + f_bk) * keep, -0.0036, 0.0040)[:, None]; me.vertices.foreach_set("co", co.reshape(-1)); me.update()
def _tailor_overshirt_mesh(shirt: Any, shirt_mat: Any, btn_mat: Any) -> int:
    [shirt.modifiers.remove(m) for nm in ("Subsurf_QA", "V35_ChestSmooth", "V35_CollarSubsurf", "V35_ClothWrinkles", "V35_CollarSolidify", "Goyal_BaseSubsurf", "Goyal_CollarSubsurf", "Goyal_CollarSolidify") if (m := shirt.modifiers.get(nm)) is not None]
    _set_mesh_mats(shirt.data, [shirt_mat, btn_mat]); bm = bmesh.new(); bm.from_mesh(shirt.data); bm.verts.ensure_lookup_table(); comps = _connected_comps(bm); to_del, horn_vs, deleted_nubs = [], set(), 0
    for c in comps[1:]:
        if len({f for v in c for f in v.link_faces}) < 200: to_del.extend(c); deleted_nubs += 1
        else: horn_vs.update(c)
    for f in bm.faces: f.smooth = True; f.material_index = 1 if any(v in horn_vs for v in f.verts) else 0
    if to_del: bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(shirt.data); bm.free(); shirt.data.update()
    if len(shirt.data.vertices) < 5000:
        sub0 = shirt.modifiers.new("Goyal_BaseSubsurf", "SUBSURF"); sub0.subdivision_type, sub0.levels, sub0.render_levels, sub0.boundary_smooth = "CATMULL_CLARK", 1, 1, "ALL"; shirt.modifiers.move(len(shirt.modifiers) - 1, 0)
        with bpy.context.temp_override(object=shirt, active_object=shirt, selected_objects=[shirt]): bpy.ops.object.modifier_apply(modifier="Goyal_BaseSubsurf")
    _apply_anatomical_cloth_folds(shirt); vg_th = shirt.vertex_groups.get("Goyal_CollarThick") or shirt.vertex_groups.new(name="Goyal_CollarThick")
    [vg_th.add([v.index], 1.0, "REPLACE") for v in shirt.data.vertices if v.co.z >= 1.37 or abs(v.co.x) <= 0.024 or v.co.z <= 0.92]
    sub = shirt.modifiers.new("Goyal_CollarSubsurf", "SUBSURF"); sub.subdivision_type, sub.levels, sub.render_levels, sub.boundary_smooth = "CATMULL_CLARK", 1, 1, "ALL"
    sol = shirt.modifiers.new("Goyal_CollarSolidify", "SOLIDIFY"); sol.thickness, sol.offset, sol.use_even_offset, sol.use_rim, sol.use_rim_only, sol.bevel_convex, sol.vertex_group, sol.thickness_vertex_group = 0.0018, -1.0, True, True, True, 0.35, "Goyal_CollarThick", 0.0
    for mn in ("Goyal_CollarSubsurf", "Goyal_CollarSolidify"):
        ai, mi = next((i for i, m in enumerate(shirt.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(shirt.modifiers) if m.name == mn), None)
        if ai is not None and mi is not None and mi > ai: shirt.modifiers.move(mi, ai)
    return deleted_nubs
def _sample_front(bvh: BVHTree, x: float, z: float, y_ray: float = -0.45, y_near: float = -0.15) -> tuple[Vector, Vector, int]:
    hit = bvh.ray_cast(Vector((x, y_ray, z)), Vector((0.0, 1.0, 0.0))); hit = bvh.find_nearest(Vector((x, y_near, z))) if (hit[0] is None or hit[0].y > -0.015) else hit; return hit[0], (-hit[1] if hit[1].y > 0.0 else hit[1]).normalized(), hit[2]
def _add_curved_patch(bm: Any, uv_lay: Any, bvh: BVHTree, pts_xz: list[list[tuple[float, float]]], off_in: Any, off_out: Any, mat_idx: int, bevel_off: float = 0.00050) -> BVHTree:
    pre, nr, nc, gi, go, pe = set(bm.faces), len(pts_xz), len(pts_xz[0]), [], [], set()
    for r in range(nr):
        row_s = [_sample_front(bvh, pts_xz[r][c][0], pts_xz[r][c][1]) for c in range(nc)]
        gi.append([bm.verts.new(p + n * float(off_in(r, c, nr, nc))) for c, (p, n, _) in enumerate(row_s)]); go.append([bm.verts.new(p + n * float(off_out(r, c, nr, nc))) for c, (p, n, _) in enumerate(row_s)])
    def _mf(vs: tuple[Any, ...]) -> None: fc = bm.faces.new(vs); fc.material_index = mat_idx; pe.update(fc.edges)
    for r in range(nr - 1):
        for c in range(nc - 1): _mf((go[r][c], go[r][c+1], go[r+1][c+1], go[r+1][c])); _mf((gi[r][c], gi[r+1][c], gi[r+1][c+1], gi[r][c+1]))
    for c in range(nc - 1): _mf((gi[0][c], gi[0][c+1], go[0][c+1], go[0][c])); _mf((go[-1][c], go[-1][c+1], gi[-1][c+1], gi[-1][c]))
    for r in range(nr - 1): _mf((go[r][0], go[r+1][0], gi[r+1][0], gi[r][0])); _mf((gi[r][-1], gi[r+1][-1], go[r+1][-1], go[r][-1]))
    if bevel_off > 1e-5 and (rim := [e for e in pe if e.is_valid and e.calc_face_angle(0.0) > 0.7]): bmesh.ops.bevel(bm, geom=rim, offset=bevel_off, segments=2, affect="EDGES", clamp_overlap=True)
    vmap: dict[Any, int] = {}; verts: list[Vector] = []; polys: list[tuple[int, ...]] = []
    for fc in bm.faces:
        if fc.is_valid and fc not in pre and fc.material_index == mat_idx:
            for lp in fc.loops: lp[uv_lay].uv = (lp.vert.co.x * 0.71 + 0.5, lp.vert.co.z * 0.71)
            polys.append(tuple(vmap.setdefault(v, (verts.append(v.co.copy()) or len(verts) - 1)) for v in fc.verts))
    return BVHTree.FromPolygons(verts, polys)
def _add_flush_stitch_ribbon(bm: Any, uv_lay: Any, bvh_surf: BVHTree, pts_3d: list[tuple[Vector, Vector]], *, width: float, off_lo: float, off_hi: float, mat_idx: int) -> None:
    snapped: list[tuple[Vector, Vector]] = []
    for pe, ne in pts_3d:
        nd = ne.normalized(); hit = bvh_surf.ray_cast(pe + nd * 0.012, -nd)
        if hit[0] is None or (hit[0] - pe).length > 0.025: hit = bvh_surf.find_nearest(pe)
        if hit[0] is not None: nh = hit[1].normalized(); snapped.append((hit[0].copy(), nh if nh.dot(nd) >= 0.0 else -nh))
    if len(snapped) < 2: return
    hw, rings, s_acc = width * 0.5, [], 0.0
    for i, (p, n) in enumerate(snapped):
        if i > 0: s_acc += (p - snapped[i - 1][0]).length
        t = snapped[min(len(snapped) - 1, i + 1)][0] - snapped[max(0, i - 1)][0]; t = t - n * t.dot(n)
        if t.length < 1e-6: continue
        b = n.cross(t.normalized()).normalized()
        rings.append(((bm.verts.new(p - b*hw + n*off_lo), bm.verts.new(p - b*(hw*0.58) + n*off_hi), bm.verts.new(p + b*(hw*0.58) + n*off_hi), bm.verts.new(p + b*hw + n*off_lo)), s_acc))
    for i in range(len(rings) - 1):
        (a0, a1, a2, a3), sa = rings[i]; (b0, b1, b2, b3), sb = rings[i + 1]
        for q, u0, u1 in (((a0, b0, b1, a1), 0.0, 0.35), ((a1, b1, b2, a2), 0.35, 0.65), ((a2, b2, b3, a3), 0.65, 1.0)):
            fc = bm.faces.new(q); fc.material_index = mat_idx; fc.smooth = True
            for lp, uv in zip(fc.loops, ((sa*12.0, u0), (sb*12.0, u0), (sb*12.0, u1), (sa*12.0, u1))): lp[uv_lay].uv = uv
def _add_lathe_button(bm: Any, center: Vector, nrm: Vector, radius: float, segs: int, th: float, prof: tuple[tuple[float, float], ...], mat_idx: int) -> tuple[list[Any], Vector, Vector]:
    u = nrm.cross(Vector((0.0, 0.0, 1.0))).normalized(); v = nrm.cross(u).normalized()
    rings = [[bm.verts.new(center + (u*math.cos(2*math.pi*k/segs) + v*math.sin(2*math.pi*k/segs))*(radius*rf) + nrm*(th*hf)) for k in range(segs)] for rf, hf in prof]
    vc, vb = bm.verts.new(center + nrm*(th*prof[-1][1])), bm.verts.new(center); created = [vt for rg in rings for vt in rg] + [vc, vb]
    for k in range(segs):
        nk = (k + 1) % segs; [setattr(bm.faces.new((rings[ri][k], rings[ri][nk], rings[ri+1][nk], rings[ri+1][k])), "material_index", mat_idx) for ri in range(len(rings) - 1)]
        bm.faces.new((rings[-1][k], rings[-1][nk], vc)).material_index = mat_idx; bm.faces.new((rings[0][nk], rings[0][k], vb)).material_index = mat_idx
    return created, u, v
def _add_horn_button(bm: Any, center: Vector, nrm: Vector, radius: float, btn_mat: int, thread_mat: int) -> list[Any]:
    th = 0.0021; created, u, v = _add_lathe_button(bm, center, nrm, radius, 32, th, ((0.84, 0.0), (0.96, 0.22), (1.00, 0.58), (0.96, 0.94), (0.85, 1.00), (0.74, 0.88), (0.64, 0.60), (0.40, 0.48)), btn_mat)
    def _cone(segs: int, r1: float, r2: float, dp: float, x_a: Vector, y_a: Vector, z_a: Vector, loc: Vector, mi: int) -> None:
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=dp, matrix=Matrix(((x_a.x, y_a.x, z_a.x, loc.x), (x_a.y, y_a.y, z_a.y, loc.y), (x_a.z, y_a.z, z_a.z, loc.z), (0, 0, 0, 1)))); created.extend(res["verts"]); [setattr(fc, "material_index", mi) for fc in {f for vt in res["verts"] for f in vt.link_faces}]
    [_cone(10, radius*0.105, radius*0.085, th*0.14, u, v, nrm, center + (u*sx + v*sz)*(radius*0.23) + nrm*(th*0.50), btn_mat) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    [_cone(8, 0.00038, 0.00038, radius*0.64, nrm.cross(ax := (p1 - p0).normalized()).normalized(), nrm, ax, center + (p0 + p1)*0.5 + nrm*(th*0.68), thread_mat) for p0, p1 in ((u*(-radius*0.23) + v*(-radius*0.23), u*(radius*0.23) + v*(radius*0.23)), (u*(-radius*0.23) + v*(radius*0.23), u*(radius*0.23) + v*(-radius*0.23)))]
    return created
def _build_pockets_and_buttons(shirt: Any, bvh_cloth: BVHTree, bvh_base: BVHTree, bones: set[str], rig: Any, col: Any, shirt_mat: Any, stitch_mat: Any, btn_mat: Any) -> tuple[Any, int]:
    bm, rigid_btns, btn_count = bmesh.new(), [], 0; uv_lay = bm.loops.layers.uv.new("UVMap")
    _bag, _flp = (lambda s, u, v: (s*((0.036 + 0.008*(1.0 - _sstep(0.0, 0.24, v))) + (0.080 - 0.016*(1.0 - _sstep(0.0, 0.24, v)))*u), 1.265 + 0.086*v)), (lambda s, u, v: (s*(0.035 + 0.082*u), 1.324 + 0.031*v - 0.011*(1.0 - v)*(1.0 - abs(2.0*u - 1.0))))
    b_uv = [(0.06, 0.78 - 0.72*(i/18.0)) for i in range(19)] + [(0.06 + 0.88*(i/16.0), 0.06) for i in range(1, 17)] + [(0.94, 0.06 + 0.72*(i/18.0)) for i in range(1, 19)]
    f_uv = [(0.06, 0.86 - 0.70*(i/8.0)) for i in range(9)] + [(0.06 + 0.88*(i/22.0), 0.16) for i in range(1, 23)] + [(0.94, 0.16 + 0.70*(i/8.0)) for i in range(1, 9)]
    for side in (-1.0, 1.0):
        bg, fg = [[_bag(side, c/11.0, r/11.0) for c in range(12)] for r in range(12)], [[_flp(side, c/11.0, r/7.0) for c in range(12)] for r in range(8)]
        bvh_b = _add_curved_patch(bm, uv_lay, bvh_cloth, bg if side > 0 else [list(reversed(rw)) for rw in bg], lambda *_: -0.0007, lambda r, c, nr, nc: 0.0028 if r == nr - 1 else 0.0023, 0, 0.00048)
        bvh_f = _add_curved_patch(bm, uv_lay, bvh_cloth, fg if side > 0 else [list(reversed(rw)) for rw in fg], lambda r, c, nr, nc: -0.0005 if r == nr - 1 else 0.0017, lambda *_: 0.0041, 0, 0.00045)
        _add_flush_stitch_ribbon(bm, uv_lay, bvh_b, [(p + n*0.0024, n) for u, v in b_uv for p, n, _ in (_sample_front(bvh_cloth, *_bag(side, u, v)),)], width=0.00055, off_lo=0.00002, off_hi=0.00028, mat_idx=1)
        _add_flush_stitch_ribbon(bm, uv_lay, bvh_f, [(p + n*0.0042, n) for u, v in f_uv for p, n, _ in (_sample_front(bvh_cloth, *_flp(side, u, v)),)], width=0.00055, off_lo=0.00002, off_hi=0.00028, mat_idx=1)
        bp0, bn0, _ = _sample_front(bvh_cloth, side*0.076, 1.327); hb = bvh_f.ray_cast(bp0 + bn0*0.015, -bn0); bp, bn = (hb[0], (-hb[1] if hb[1].y > 0.0 else hb[1]).normalized()) if hb[0] is not None else (bp0 + bn0*0.0041, bn0)
        rigid_btns.append((_add_horn_button(bm, bp + bn*0.0001, bn, 0.0056, 2, 3), bvh_base.find_nearest(bp0)[2])); btn_count += 1
    for zb in (1.036, 1.100, 1.164, 1.228, 1.292, 1.356, 1.420): bp, bn, _ = _sample_front(bvh_cloth, -0.004, zb); rigid_btns.append((_add_horn_button(bm, bp + bn*0.0011, bn, 0.0056, 2, 3), bvh_base.find_nearest(bp)[2])); btn_count += 1
    bm.verts.index_update(); vg_map, wc, rmap = {vg.index: vg.name for vg in shirt.vertex_groups}, {}, {}
    for vb, fi in rigid_btns:
        ws = _poly_bone_weights(shirt.data, fi, vg_map, bones, wc); rmap.update({vt.index: ws for vt in vb if vt.is_valid})
    idx_ws = [(vt.index, rmap[vt.index]) if vt.index in rmap else (vt.index, _poly_bone_weights(shirt.data, hit[2], vg_map, bones, wc)) for vt in bm.verts if vt.index in rmap or (hit := bvh_base.find_nearest(vt.co))[0] is not None]
    return _finalize_rigged_mesh("Hero_Goyal_ShirtPockets", bm, [shirt_mat, stitch_mat, btn_mat, stitch_mat], idx_ws, shirt, rig, col), btn_count
def _build_white_undershirt(body: Any, body_me: Any, bvh_body: BVHTree, bvh_cloth: BVHTree, bones: set[str], rig: Any, col: Any, tee_mat: Any) -> Any:
    bm, nr, nc, gi, go = bmesh.new(), 18, 28, [], []; uv_lay = bm.loops.layers.uv.new("UVMap")
    for r in range(nr):
        v, ri, ro = r / float(nr - 1), [], []
        for c in range(nc):
            u = (c / float(nc - 1))*2.0 - 1.0; x, z = max(-0.066, min(0.066, u*(0.065 - 0.008*v))), max(1.386, min(1.468, 1.386 + ((1.466 + 0.002*u*u) - 1.386)*v))
            hb = bvh_body.ray_cast(Vector((x, -0.35, z)), Vector((0.0, 1.0, 0.0)))
            if hb[0] is None or hb[0].y > 0.008: hb = bvh_body.find_nearest(Vector((x, -0.075, z)))
            p, n = hb[0], (-hb[1] if hb[1].y > 0.0 else hb[1]).normalized(); p_in, p_out = p + n*0.0007, p + n*(0.0020 + (0.0013*math.sin(math.pi*_sstep(1.450, 1.468, z)) if z >= 1.452 else 0.0))
            if (hs := bvh_cloth.ray_cast(Vector((x, -0.45, z)), Vector((0.0, 1.0, 0.0))))[0] is not None and hs[0].y < -0.02 and p_out.y < (yl := hs[0].y + 0.0042): p_in.y, p_out.y = min(0.010, p_in.y + (yl - p_out.y)*0.8), yl
            for pt in (p_in, p_out): pt.x, pt.y, pt.z = max(-0.068, min(0.068, pt.x)), min(0.010, pt.y), max(1.3855, min(1.468, pt.z))
            ri.append(bm.verts.new(p_in)); ro.append(bm.verts.new(p_out))
        gi.append(ri); go.append(ro)
    for r in range(nr - 1):
        for c in range(nc - 1):
            for q in ((go[r][c], go[r][c+1], go[r+1][c+1], go[r+1][c]), (gi[r][c], gi[r+1][c], gi[r+1][c+1], gi[r][c+1])):
                for lp in bm.faces.new(q).loops: lp[uv_lay].uv = (lp.vert.co.x * 7.5 + 0.5, (lp.vert.co.z - 1.386) * 12.0)
    for c in range(nc - 1): bm.faces.new((go[-1][c], go[-1][c+1], gi[-1][c+1], gi[-1][c])); bm.faces.new((gi[0][c], gi[0][c+1], go[0][c+1], go[0][c]))
    bm.verts.index_update(); vg_map, wc = {vg.index: vg.name for vg in body.vertex_groups}, {}
    return _finalize_rigged_mesh("Hero_Goyal_WhiteUndershirt", bm, [tee_mat], [(vt.index, _poly_bone_weights(body_me, hit[2], vg_map, bones, wc)) for vt in bm.verts if (hit := bvh_body.find_nearest(vt.co))[0] is not None], body, rig, col)
def _upgrade_jeans_and_stitch(jeans: Any, jeans_mat: Any, gold_mat: Any, brass_mat: Any, leather_mat: Any, bones: set[str], rig: Any, col: Any) -> Any:
    if (os := jeans.modifiers.get("Goyal_JeansSubsurf")) is not None: jeans.modifiers.remove(os)
    _set_mesh_mats(jeans.data, [jeans_mat, brass_mat, leather_mat]); bm_j = bmesh.new(); bm_j.from_mesh(jeans.data); bm_j.verts.ensure_lookup_table(); comps = _connected_comps(bm_j); to_del, rvs, pvs = [], set(), set()
    for c in comps[1:]:
        cx, cy, cz, nf = sum(v.co.x for v in c)/len(c), sum(v.co.y for v in c)/len(c), sum(v.co.z for v in c)/len(c), len({f for v in c for f in v.link_faces})
        if 40 <= nf <= 56 and abs(cx - 0.009) < 0.025 and cy < -0.13 and 1.00 <= cz <= 1.035: to_del.extend(c)
        elif nf <= 30 and cy < -0.02 and 0.95 <= cz <= 1.01: rvs.update(c)
        elif 28 <= nf <= 36 and cy > 0.01 and cz > 1.02: pvs.update(c)
    for f in bm_j.faces: f.smooth = True; f.material_index = 1 if any(v in rvs for v in f.verts) else (2 if any(v in pvs for v in f.verts) else 0)
    if to_del: bmesh.ops.delete(bm_j, geom=to_del, context="VERTS")
    bm_j.to_mesh(jeans.data); bm_j.free(); jeans.data.update(); sub = jeans.modifiers.new("Goyal_JeansSubsurf", "SUBSURF"); sub.subdivision_type, sub.levels, sub.render_levels, sub.boundary_smooth = "CATMULL_CLARK", 1, 1, "ALL"
    if (ai := next((i for i, m in enumerate(jeans.modifiers) if m.type == "ARMATURE"), None)) is not None: jeans.modifiers.move(len(jeans.modifiers) - 1, ai)
    bvh_base, bvh_j = _bvh_from_me(jeans.data), _bvh_eval(jeans, "Goyal_JeansSubsurf", 0); bm = bmesh.new(); uv_lay = bm.loops.layers.uv.new("UVMap")
    def _cast(orig: Vector, d: Vector, fb: Vector) -> tuple[Vector, Vector]:
        hit = bvh_j.ray_cast(orig, -d); hit = bvh_j.find_nearest(fb) if hit[0] is None else hit; n = hit[1].normalized(); return hit[0], (n if n.dot(d) >= 0.0 else -n)
    _rad = lambda th_d, z: _cast(Vector((0.0, -0.02, z)) + (d := Vector((math.sin(math.radians(th_d)), -math.cos(math.radians(th_d)), 0.0)).normalized())*0.38, d, Vector((0.0, -0.02, z)) + d*0.16)
    _seam = lambda s, ys, z: _cast(Vector((s*0.45, ys, z)), Vector((s, 0.0, 0.0)), Vector((s*0.22, ys, z)))
    for side in (-1.0, 1.0):
        for off in (0.0, 0.0034): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [_rad(side*(29.5 + 48.5*(i/29.0)), 0.996 - 0.068*math.sin(math.pi*((i/29.0)**0.82)) - 0.024*(i/29.0) - off) for i in range(30)], width=0.00062, off_lo=0.00004, off_hi=0.00036, mat_idx=0)
        for dy in (-0.018, -0.0214): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [_seam(side, dy, 0.96 - 0.74*(i/31.0)) for i in range(32)], width=0.00058, off_lo=0.00004, off_hi=0.00035, mat_idx=0)
    for off in (0.0, 0.0032): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [_rad(-(49.0 + 20.0*(i/14.0)), 0.985 + 0.007*(i/14.0) - off) for i in range(15)], width=0.00058, off_lo=0.00004, off_hi=0.00035, mat_idx=0)
    for dx in (0.0, 0.0032): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [(_sample_front(bvh_j, (0.021+dx) if i/27.0 < 0.72 else (0.021+dx)*math.cos(((i/27.0-0.72)/0.28)*math.pi*0.5), 0.996 - 0.104*((i/27.0)/0.72) if i/27.0 < 0.72 else 0.892 - (0.024+dx*0.7)*math.sin(((i/27.0-0.72)/0.28)*math.pi*0.5), -0.35, -0.15)[:2]) for i in range(28)], width=0.00062, off_lo=0.00004, off_hi=0.00036, mat_idx=0)
    for zd in (0.006, 0.032): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [_rad(-82.0 + 164.0*(i/43.0), 1.036 + 0.030*((abs(-82.0 + 164.0*(i/43.0))/88.0)**1.75) - zd) for i in range(44)], width=0.00062, off_lo=0.00004, off_hi=0.00036, mat_idx=0)
    for xl in (-0.056, 0.064):
        for zb in (1.031, 0.996): _add_flush_stitch_ribbon(bm, uv_lay, bvh_j, [_sample_front(bvh_j, xl - 0.007 + 0.014*(i/6.0), zb, -0.35, -0.15)[:2] for i in range(7)], width=0.00080, off_lo=0.00005, off_hi=0.00040, mat_idx=0)
    bp, bn, _ = _sample_front(bvh_j, 0.008, 1.017, -0.35, -0.15); btn_vs = _add_lathe_button(bm, bp + bn*0.0006, bn, 0.0086, 28, 0.0024, ((0.94, 0.0), (1.0, 0.72), (0.86, 1.0), (0.68, 0.70), (0.36, 0.88), (0.20, 0.74)), 1)[0]
    bm.verts.index_update(); vg_map, wc = {vg.index: vg.name for vg in jeans.vertex_groups}, {}; bws, bset = _poly_bone_weights(jeans.data, bvh_base.find_nearest(bp)[2], vg_map, bones, wc), {v.index for v in btn_vs if v.is_valid}
    return _finalize_rigged_mesh("Hero_Goyal_JeansStitch", bm, [gold_mat, brass_mat], [(vt.index, bws) if vt.index in bset else (vt.index, _poly_bone_weights(jeans.data, hit[2], vg_map, bones, wc)) for vt in bm.verts if vt.index in bset or (hit := bvh_base.find_nearest(vt.co))[0] is not None], jeans, rig, col)
def _ensure_underclothes_shrink(body: Any, strength: float = -0.0135) -> Any:
    """Keep `UnderClothes_Shrink` DISPLACE active BEFORE `Armature` (zero seated/toilet skin poke-through, 0 head dent)."""
    if body is None or body.type != "MESH": return None
    inc, exc = ("spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm", "upperleg", "lowerleg", "thigh", "shin", "hip"), ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe", "oculi", "oris", "levator", "risorius", "tongue", "special")
    sel_i, sel_e = {g.index for g in body.vertex_groups if any(t in g.name.lower() for t in inc) and not any(e in g.name.lower() for e in exc)}, {g.index for g in body.vertex_groups if any(e in g.name.lower() for e in exc)}
    vg = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink")
    if sel_i:
        vg.remove([v.index for v in body.data.vertices])
        for v in body.data.vertices:
            if 0.075 <= v.co.z <= 1.465 and (wt := min(1.0, sum(g.weight for g in v.groups if g.group in sel_i)) * max(0.0, 1.0 - sum(g.weight for g in v.groups if g.group in sel_e) * 1.35)) > 0.08: vg.add([v.index], wt, "REPLACE")
    mod = body.modifiers.get("UnderClothes_Shrink") or body.modifiers.new("UnderClothes_Shrink", "DISPLACE")
    mod.vertex_group, mod.direction, mod.mid_level, mod.strength, mod.show_viewport, mod.show_render = vg.name, "NORMAL", 0.0, float(strength), True, True
    ai, mi = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None), next((i for i, m in enumerate(body.modifiers) if m == mod), None)
    if ai is not None and mi is not None and mi > ai: body.modifiers.move(mi, ai)
    return mod
def audit_wardrobe_quality(shirt: Any, pockets: Any, undershirt: Any) -> dict[str, float]:
    """Measure undershirt poke rays through shirt and max pocket topstitch gap (mm) in rest pose."""
    deps = bpy.context.evaluated_depsgraph_get(); bvh_sh, bvh_pkt = _bvh_eval(shirt, mf=0), _bvh_eval(pockets, mf=0); ev_p = pockets.evaluated_get(deps); me_p = ev_p.to_mesh()
    st_gaps = [(bvh_pkt.find_nearest(me_p.vertices[vi].co)[3] or 0.0)*1000.0 for vi in {vi for p in me_p.polygons if p.material_index == 1 for vi in p.vertices}]; ev_p.to_mesh_clear()
    ev_u = undershirt.evaluated_get(deps); me_u = ev_u.to_mesh(); poke = sum(1 for v in me_u.vertices if v.co.y < -0.02 and (hs := bvh_sh.ray_cast(Vector((v.co.x, -0.45, v.co.z)), Vector((0.0, 1.0, 0.0))))[0] is not None and hs[0].y < -0.02 and v.co.y < hs[0].y + 0.0005); ev_u.to_mesh_clear()
    return {"undershirt_poke_rays": poke, "stitch_verts": len(st_gaps), "max_stitch_gap_mm": max(st_gaps) if st_gaps else 0.0, "mean_stitch_gap_mm": (sum(st_gaps)/len(st_gaps)) if st_gaps else 0.0}
_find_garment = lambda rig, tok, excl=(): next((o for o in list(rig.children) + list(bpy.data.objects) if o.type == "MESH" and tok in o.name.lower() and not any(e in o.name.lower() for e in excl)), None)
def build_goyal_hero_wardrobe(body: Any, rig: Any, col: Any, local_root: Any = None) -> dict[str, Any]:
    """Build 10/10 draped cotton-twill overshirt, beveled horn buttons, ribbed tee, indigo-charcoal denim & boots."""
    lr, shirt, jeans, boots = (local_root if local_root is not None else rig), _find_garment(rig, "shirt", ("undershirt", "pocket")), _find_garment(rig, "jeans", ("stitch",)), _find_garment(rig, "boots")
    orig_pose, saved_b = rig.data.pose_position, [(m, m.show_viewport) for m in body.modifiers]; rig.data.pose_position = "REST"
    for m in body.modifiers:
        if m.name != "Hide helpers": m.show_viewport = False
    bpy.context.view_layer.update(); ev_b = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); body_me = ev_b.to_mesh(); bvh_body = _bvh_from_me(body_me)
    bones = {b.name for b in rig.data.bones}; st_m, btn_m, tee_m, gld_m, brs_m = _build_detail_mats(lr); pbr_used, pbr_ids, pkts, tee, jst, nbtn, ndel = {}, {}, None, None, None, 0, 0
    if shirt is not None:
        sm, sid = _fetch_fabric_maps("overshirt"); pbr_used["overshirt"], pbr_ids["overshirt"] = bool(sm), sid
        sh_mat = _build_fabric_pbr_mat("Mat_Goyal_Mahogany_Overshirt", sm, (0.036, 0.013, 0.008), lr, scale=5.5, rough=0.83, rough_range=(0.78, 0.88), spec=0.10, sheen=0.42, sheen_rough=0.65, sheen_tint=(0.44, 0.22, 0.14), normal_str=0.88, twill_scale=62.0, twill_str=0.30, twill_dist=0.00034, wear_str=0.34, wear_z=(1.32, 1.47), wrinkle_str=0.46, wrinkle_dist=0.0068, ao_dist=0.06, ao_lo=0.18, backfacing_rgb=(0.018, 0.006, 0.004), albedo_gamma=1.25, bw_range=(0.020, 0.180))
        ndel = _tailor_overshirt_mesh(shirt, sh_mat, btn_m); bvh_base, bvh_cloth = _bvh_from_me(shirt.data), _bvh_eval(shirt, "Goyal_CollarSubsurf", 0)
        pkts, nbtn = _build_pockets_and_buttons(shirt, bvh_cloth, bvh_base, bones, rig, col, sh_mat, st_m, btn_m); tee = _build_white_undershirt(body, body_me, bvh_body, bvh_cloth, bones, rig, col, tee_m)
    bm_maps, bid = _fetch_fabric_maps("boots"); pbr_used["boots"], pbr_ids["boots"] = bool(bm_maps), bid
    bt_mat = _build_fabric_pbr_mat("Mat_Goyal_Espresso_Boots", bm_maps, (0.055, 0.028, 0.015), lr, scale=6.0, rough=0.38, spec=0.42, sheen=0.0, sheen_tint=(0.55, 0.45, 0.38), normal_str=0.45, coat=0.14, ao_dist=0.058, ao_lo=0.24, bw_range=(0.0005, 0.0028))
    if boots is not None: _set_mesh_mats(boots.data, [bt_mat]); boots.data.polygons.foreach_set("use_smooth", [True] * len(boots.data.polygons)); boots.data.update()
    if jeans is not None:
        jm, jid = _fetch_fabric_maps("jeans"); pbr_used["jeans"], pbr_ids["jeans"] = bool(jm), jid
        jn_mat = _build_fabric_pbr_mat("Mat_Goyal_RawIndigo_Jeans", jm, (0.015, 0.019, 0.030), lr, scale=9.5, rough=0.84, rough_range=(0.80, 0.88), spec=0.10, sheen=0.35, sheen_rough=0.62, sheen_tint=(0.44, 0.50, 0.60), normal_str=0.68, twill_scale=78.0, twill_str=0.32, twill_dist=0.00032, wear_str=0.26, wear_z=(0.35, 0.98), wrinkle_str=0.28, wrinkle_dist=0.006, ao_dist=0.058, ao_lo=0.22, bw_range=(0.045, 0.185))
        jst = _upgrade_jeans_and_stitch(jeans, jn_mat, gld_m, brs_m, bt_mat, bones, rig, col)
    qa = audit_wardrobe_quality(shirt, pkts, tee) if (shirt and pkts and tee) else {}; ev_b.to_mesh_clear()
    [setattr(m, "show_viewport", sv) for m, sv in saved_b]; _ensure_underclothes_shrink(body); rig.data.pose_position = orig_pose; bpy.context.view_layer.update()
    return {"shirt": shirt, "pockets": pkts, "undershirt": tee, "jeans": jeans, "jeans_stitch": jst, "boots": boots, "button_count": nbtn, "disconnected_nubs_deleted": ndel, "pbr_used": pbr_used, "pbr_ids": pbr_ids, "qa": qa}
