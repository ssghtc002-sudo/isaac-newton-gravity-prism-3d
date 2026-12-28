"""p17_xray_sand.py — Beats 3 & 4 (f541..864) High-Contrast Quartz Cutaway, Fiery Force Chains & Strict <=41mm X-Ray Lens."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p17_contract as _C_DEFAULT  # noqa: E402
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    [(setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i])) for i, v in ((0, fac), (6, a), (7, b))]
    return nd.outputs[2]
def _ao_mul(nt: Any, col: Any, dist: float, dark: tuple[float, float, float], p0: float, p1: float) -> Any:
    ao, cr = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeValToRGB"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 16, False, float(dist)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = float(p0), (*dark, 1.0), float(p1), (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], cr.inputs["Fac"]); return _mix_c(nt, 1.0, col, cr.outputs["Color"], blend="MULTIPLY")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    [setattr(bs.inputs[k], "default_value", v) for k, v in kw.items() if k in bs.inputs]
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    [(setattr(sock, "default_value", float(v)), sock.keyframe_insert("default_value", frame=int(fr))) for fr, v in keys]; SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED")
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any = None, cull_bf: bool = False) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if cull_bf:
        geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh"); [me.materials.append(m) for m in mats]; bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    [setattr(f, "smooth", smooth) for f in bm.faces]; bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); me.polygons.foreach_set("use_smooth", [smooth] * len(me.polygons))
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _walk(x: Any) -> None:
        if isinstance(x, bpy.types.Object): [seen.add(id(o)) or found.append(o) for o in (x, *getattr(x, "children_recursive", ())) if id(o) not in seen]
        elif isinstance(x, dict): [_walk(v) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [_walk(v) for v in x]
    _walk(item); return found
def _ap_scale(C: Any, fr: float) -> float: return 0.42 + 0.58 * float(C.xray_weight_at(float(fr)))
def _radial_yz(nt: Any, lens_root: Any, ap_keys: list[tuple[int, float]]) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def _fetch_pbr(asset_id: str) -> dict[str, Path]:
    try:
        import cc0_assets as CA  # type: ignore[import-not-found]
        return CA.fetch_polyhaven_pbr(asset_id, res="2k")
    except Exception: return {}
def _img_box(nt: Any, path: Path, vec: Any, non_color: bool = False) -> Any:
    ti, img = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(path), check_existing=True)
    if non_color and hasattr(img, "colorspace_settings"): img.colorspace_settings.name = "Non-Color"
    ti.image, ti.projection, ti.projection_blend = img, "BOX", 0.25; nt.links.new(vec, ti.inputs["Vector"]); return ti.outputs["Color"]
def _link_receivers(col_name: str, objs: list[Any], lights: list[Any]) -> Any:
    ll_col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
    [ll_col.objects.link(o) for o in objs if o is not None and o.name not in ll_col.objects]
    [setattr(lo.light_linking, "receiver_collection", ll_col) for lo in lights if lo is not None and hasattr(lo, "light_linking")]
    return ll_col

def _mat_burlap(name: str, ref_obj: Any, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, hole_r: float = 0.0) -> bpy.types.Material:
    """Coarse desaturated earthy khaki-tan burlap matching exterior sandbag 1:1 (kills smooth grey-taupe mismatch!)."""
    m, nt, out = _new_mat(name)
    bs, maps, vec = nt.nodes.new("ShaderNodeBsdfPrincipled"), _fetch_pbr("hessian_380"), _tex_vec(nt, ref_obj, (2.6, 2.6, 2.6))
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 48.0, 7.0, 0.72
    nt.links.new(vec, ns.inputs["Vector"]); col_b: Any = _mix_c(nt, ns.outputs["Fac"], (0.155, 0.112, 0.056, 1.0), (0.245, 0.180, 0.094, 1.0))
    if "albedo" in maps:
        hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.504, 0.72, 1.08
        nt.links.new(_img_box(nt, maps["albedo"], vec), hsv.inputs["Color"])
        col_b = _mix_c(nt, 0.88, col_b, _mix_c(nt, 1.0, hsv.outputs["Color"], (0.34, 0.30, 0.22, 1.0), blend="MULTIPLY"))
    col_b = _ao_mul(nt, col_b, 0.036, (0.40, 0.34, 0.24), 0.10, 0.88)
    if "roughness" in maps: nt.links.new(_mr(nt, _img_box(nt, maps["roughness"], vec, True), 0.0, 1.0, 0.90, 0.98), bs.inputs["Roughness"])
    else: bs.inputs["Roughness"].default_value = 0.94
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.65, 0.0024
    nt.links.new(_img_box(nt, maps["displacement"], vec, True) if "displacement" in maps else ns.outputs["Fac"], bmp.inputs["Height"])
    if "normal" in maps: nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.95; nt.links.new(_img_box(nt, maps["normal"], vec, True), nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); nt.links.new(col_b, bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.0, **{"Specular IOR Level": 0.05, "Sheen Weight": 0.20, "Sheen Roughness": 0.74, "Sheen Tint": (0.36, 0.28, 0.16, 1.0), "Subsurface Weight": 0.0})
    fac = None
    if lens_root is not None and ap_keys is not None and hole_r > 0.0:
        sep_x = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, ref_obj), sep_x.inputs["Vector"])
        r_ok = _mr(nt, _radial_yz(nt, lens_root, ap_keys), hole_r - 0.0005, hole_r + 0.0005, 0.0, 1.0)
        fac = _mn(nt, "MAXIMUM", r_ok, _mr(nt, sep_x.outputs["X"], 0.002, 0.008, 1.0, 0.0), True)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, cull_bf=(hole_r > 0.0)); return m

def _mat_sand_interior(name: str, ref_obj: Any, lens_root: Any, ap_keys: list[tuple[int, float]], clip_r: float, by_keys: list[tuple[int, float]], zl: float) -> bpy.types.Material:
    """Rich dark golden-ochre packed quartz bed strictly clamped inside bezel radius (ZERO left-rim leak!)."""
    m, nt, out = _new_mat(name)
    bs, maps, v_pbr, v_hi = nt.nodes.new("ShaderNodeBsdfPrincipled"), _fetch_pbr("sand_01"), _tex_vec(nt, ref_obj, (8.5, 8.5, 8.5)), _tex_vec(nt, ref_obj)
    vor, ns, sep = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeSeparateXYZ")
    vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = "F1", 520.0, 260.0, 9.0, 0.74
    nt.links.new(v_hi, vor.inputs["Vector"]); nt.links.new(v_hi, ns.inputs["Vector"]); nt.links.new(v_hi, sep.inputs["Vector"])
    speck = _mr(nt, vor.outputs["Distance"], 0.06, 0.74, 1.0, 0.0)
    col_s: Any = _mix_c(nt, speck, (0.095, 0.060, 0.020, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.18, 0.118, 0.044, 1.0), (0.29, 0.195, 0.078, 1.0)))
    if "albedo" in maps: col_s = _mix_c(nt, 0.56, col_s, _mix_c(nt, 1.0, _img_box(nt, maps["albedo"], v_pbr), (0.30, 0.205, 0.085, 1.0), blend="MULTIPLY"))
    by_v = nt.nodes.new("ShaderNodeValue"); _kf_sock(by_v.outputs[0], by_keys, nt)
    wake = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "SUBTRACT", by_v.outputs[0], sep.outputs["Y"]), -0.002, 0.015, 0.0, 1.0), _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SUBTRACT", sep.outputs["Z"], zl)), 0.0, 0.0085, 0.64, 0.0), True)
    nt.links.new(_ao_mul(nt, _mix_c(nt, wake, col_s, (0.058, 0.034, 0.011, 1.0)), 0.016, (0.14, 0.09, 0.045), 0.16, 0.88), bs.inputs["Base Color"])
    r_base: Any = _mr(nt, speck, 0.0, 1.0, 0.76, 0.52)
    if "roughness" in maps: r_base = _mn(nt, "MULTIPLY", r_base, _mr(nt, _img_box(nt, maps["roughness"], v_pbr, True), 0.0, 1.0, 0.84, 1.12), True)
    nt.links.new(r_base, bs.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.88, 0.00085
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", speck, 0.68), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.32)), bmp.inputs["Height"])
    if "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.00
        nt.links.new(_img_box(nt, maps["normal"], v_pbr, True), nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, Metallic=0.0, **{"Specular IOR Level": 0.36, "Subsurface Weight": 0.0, "Coat Weight": 0.08, "Coat Roughness": 0.24})
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r - 0.0006, clip_r + 0.0004, 1.0, 0.0)); return m

def _mat_quartz_grains(name: str, bag_root: Any, bullet_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], prog_keys: list[tuple[int, float]], clip_r: float, yf: float) -> bpy.types.Material:
    """Translucent 3D quartz grains clamped strictly inside bezel (r < bezel_in - 2mm) & bag front face."""
    m, nt, out = _new_mat(name)
    bs, vor, ns, tc_o = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexCoord")
    v_lo, v_bul, sep_bag = tc_o.outputs["Object"], _tex_vec(nt, bullet_root), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_tex_vec(nt, bag_root), sep_bag.inputs["Vector"])
    vor.feature, vor.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = "F1", 520.0, 210.0, 6.0
    nt.links.new(v_lo, vor.inputs["Vector"]); nt.links.new(v_lo, ns.inputs["Vector"])
    sep_b, dist_b, prog_v = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeValue")
    dist_b.operation, dist_b.inputs[1].default_value = "DISTANCE", (0.010, 0.004, 0.0)
    nt.links.new(v_bul, sep_b.inputs["Vector"]); nt.links.new(v_bul, dist_b.inputs[0]); _kf_sock(prog_v.outputs[0], prog_keys, nt)
    fwd_w, reach = _mr(nt, sep_b.outputs["Y"], -0.001, 0.006, 0.0, 1.0), _mn(nt, "ADD", 0.010, _mn(nt, "MULTIPLY", prog_v.outputs[0], 0.036))
    stress = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", fwd_w, _mr(nt, _mn(nt, "SUBTRACT", reach, dist_b.outputs["Value"]), -0.002, 0.012, 0.0, 1.0), True), _mr(nt, ns.outputs["Fac"], 0.25, 0.85, 0.55, 1.0), True)
    col_base = _mix_c(nt, vor.outputs["Distance"], (0.30, 0.20, 0.082, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.095, 0.060, 0.022, 1.0), (0.22, 0.145, 0.058, 1.0)))
    nt.links.new(_ao_mul(nt, _mix_c(nt, _mn(nt, "MULTIPLY", stress, 0.85, True), col_base, (0.94, 0.50, 0.065, 1.0)), 0.006, (0.14, 0.09, 0.042), 0.12, 0.85), bs.inputs["Base Color"])
    _set_bsdf(bs, Metallic=0.0, Roughness=0.28, IOR=1.544, **{"Coat Weight": 0.34, "Coat Roughness": 0.10, "Subsurface Weight": 0.0, "Transmission Weight": 0.22})
    rad_ok = _mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r - 0.0005, clip_r + 0.0002, 1.0, 0.0)
    bag_ok = _mr(nt, sep_bag.outputs["Y"], yf + 0.0010, yf + 0.0035, 0.0, 1.0)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mn(nt, "MULTIPLY", rad_ok, bag_ok, True)); return m

def _mat_force_chains(name: str, bag_root: Any, bullet_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], prog_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], clip_r: float, yf: float) -> bpy.types.Material:
    """Strictly forward-cone golden-amber granular friction-chain web radiating from bullet ogive (ZERO neon-pink)."""
    m, nt, out = _new_mat(name)
    em, lw, ns, dist, sep_b, sep_l = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLayerWeight", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ"))
    vec = _tex_vec(nt, bullet_root); dist.operation, dist.inputs[1].default_value = "DISTANCE", (0.014, 0.004, 0.0); nt.links.new(vec, dist.inputs[0]); nt.links.new(vec, sep_l.inputs["Vector"]); nt.links.new(_tex_vec(nt, bag_root), sep_b.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 190.0, 6.0, 0.62; nt.links.new(vec, ns.inputs["Vector"])
    lw.inputs["Blend"].default_value = 0.45; core = _mn(nt, "POWER", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1.8, True)
    prog_v, xw_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"); _kf_sock(prog_v.outputs[0], prog_keys, nt); _kf_sock(xw_v.outputs[0], xw_keys, nt)
    reach = _mn(nt, "ADD", 0.006, _mn(nt, "MULTIPLY", prog_v.outputs[0], 0.042))
    reveal = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "SUBTRACT", reach, dist.outputs["Value"]), -0.0015, 0.0065, 0.0, 1.0), _mr(nt, prog_v.outputs[0], 0.0, 0.05, 0.0, 1.0), True)
    in_bag = _mn(nt, "MULTIPLY", _mr(nt, sep_b.outputs["Y"], yf + 0.001, yf + 0.004, 0.0, 1.0), _mr(nt, sep_l.outputs["Y"], -0.001, 0.003, 0.0, 1.0), True)
    hot = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, _mr(nt, ns.outputs["Fac"], 0.22, 0.82, 0.72, 1.0), True), _mr(nt, dist.outputs["Value"], 0.005, 0.039, 1.0, 0.30), True)
    nt.links.new(_mix_c(nt, hot, (0.72, 0.28, 0.012, 1.0), (0.98, 0.56, 0.045, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "MULTIPLY", _mr(nt, hot, 0.0, 1.0, 3.2, 5.8), _mr(nt, xw_v.outputs[0], 0.0, 1.0, 0.45, 1.0)), em.inputs["Strength"])
    clip = _mn(nt, "MULTIPLY", _mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r - 0.0008, clip_r + 0.0004, 1.0, 0.0), in_bag, True)
    _wire_fade(nt, em.outputs["Emission"], out, fac=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", reveal, clip, True), core, True)); return m

def _mat_titanium(name: str, ref_obj: Any) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 180.0, 7.0, 0.60, 0.10, 0.0002
    nt.links.new(_tex_vec(nt, ref_obj, (24.0, 6.0, 24.0)), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.12, 0.14, 0.17, 1.0), (0.26, 0.29, 0.33, 1.0)), bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.94, Roughness=0.22, Anisotropic=0.55)
    _wire_fade(nt, bs.outputs["BSDF"], out); return m

def _build_burlap_shell(col: Any, bag_root: Any, m_shell: Any, m_fac: Any, C: Any, vis: tuple[int, int], tf: int) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Single seamless plump 3D pillow cutaway sandbag (ZERO top-left stair-step slab!) + recessed inner liner."""
    hx, yf, yb, zb, zt, x_cut, zl = float(C.BAG_HALF_X), float(C.Y_BAG_FRONT), float(C.Y_BAG_BACK), float(C.Z_BAG_BASE), float(C.Z_BAG_TOP), 0.022, float(C.Z_LINE)
    yc, hy, hz, nu, nv, bm_f, grid = 0.5 * (yf + yb), 0.5 * (yb - yf), (zt - zb) - 0.008, 64, 44, bmesh.new(), []
    for iv in range(nv + 1):
        v = iv / float(nv); z, grav = zb + hz * (0.5 * (1.0 - math.cos(math.pi * v))), math.exp(-((v - 0.16) / 0.28) ** 2)
        rx_neg = hx * (1.01 + 0.08 * grav - 0.26 * (max(0.0, (v - 0.54) / 0.46) ** 1.35))
        ry, row = hy * (0.98 + 0.18 * grav) * (1.0 - 0.72 * (max(0.0, (v - 0.66) / 0.34) ** 1.45)), []
        for iu in range(nu):
            th = (math.tau * iu) / float(nu); ct, st = math.cos(th), math.sin(th)
            sq = 1.0 / ((abs(ct) ** 2.15 + abs(st) ** 2.15) ** (1.0 / 2.15))
            fold = (0.0055 * math.sin(4.0 * th + 3.6 * v + 0.5) + 0.0032 * math.cos(7.0 * th - 5.8 * v)) * math.sin(math.pi * v)
            vy, sag = yc + st * sq * ry + fold * st, -0.016 * (abs(st) ** 2.2) * (max(0.0, (v - 0.54) / 0.46) ** 1.35)
            vz = zb if iv == 0 else (zb + hz - 0.014 * (st * st) if iv == nv else max(zb, z + sag))
            if ct >= 0.0:
                d_lens = SA.smoothstep(0.044, 0.095, math.hypot(vy - 0.498, vz - zl))
                px = x_cut * (1.0 - 0.58 * (1.0 - ct) * d_lens) - 0.016 * (max(0.0, (v - 0.62) / 0.38) ** 1.6) * d_lens + (0.0024 * math.sin(22.0 * vz + 12.0 * vy)) * d_lens
                vx = min(x_cut + 0.0004, px) if iv < nv else 0.004 * ct
            else: vx = ct * sq * rx_neg + fold * ct if iv < nv else ct * hx * 0.65
            row.append(bm_f.verts.new((vx, vy, vz)))
        grid.append(row)
    [setattr(bm_f.faces.new((grid[iv][iu], grid[iv][(iu + 1) % nu], grid[iv + 1][(iu + 1) % nu], grid[iv + 1][iu])), "smooth", True) for iv in range(nv) for iu in range(nu)]
    bm_f.faces.new(list(reversed(grid[0]))).smooth = False; bm_f.faces.new(grid[nv]).smooth = True
    fac_o = _finish_mesh("Hero_P17_XRay_BurlapFacade", bm_f, [m_fac], col, bag_root, shadow=True, smooth=True)
    bm_s = bmesh.new(); bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((-0.052, yc, zb + hz * 0.48)) @ Matrix.Diagonal((0.010, (yb - yf) * 0.72, hz * 0.68, 1.0)))
    shell_o = _finish_mesh("Hero_P17_XRay_BurlapShell", bm_s, [m_shell], col, bag_root, shadow=False, smooth=False)
    for o in (shell_o, fac_o): SA.keyframe_visibility(o, [vis], total_frames=tf)
    return shell_o, fac_o

def _build_sand_interior(col: Any, bag_root: Any, m_sand: Any, C: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Recessed golden-ochre quartz bed extending cleanly behind bezel (`yf..yb`) for zero rim leak."""
    yf, yb, zb, zt, zl, y_stp = float(C.Y_BAG_FRONT), float(C.Y_BAG_BACK) + 0.006, float(C.Z_BAG_BASE) + 0.002, float(C.Z_BAG_TOP) - 0.002, float(C.Z_LINE), float(C.Y_BULLET_STOP)
    ny, nz, x_bk, bm = 52, 52, -0.045, bmesh.new()
    grid = [[bm.verts.new((SA.lerp(0.0072, -0.0072, (1.0 - SA.smoothstep(0.0036, 0.0080, abs(vz - zl))) * (1.0 - SA.smoothstep(y_stp + 0.004, y_stp + 0.014, vy))) + 0.0014 * math.sin(vy * 220.0 + vz * 180.0) * math.cos(vz * 300.0 - vy * 150.0), vy, vz)) for iy in range(ny + 1) for vy in (SA.lerp(yf, yb, iy / float(ny)),)] for iz in range(nz + 1) for vz in (SA.lerp(zb, zt, iz / float(nz)),)]
    [setattr(bm.faces.new((grid[iz][iy], grid[iz][iy + 1], grid[iz + 1][iy + 1], grid[iz + 1][iy])), "smooth", True) for iz in range(nz) for iy in range(ny)]
    bk = [bm.verts.new((x_bk, yf, zb)), bm.verts.new((x_bk, yb, zb)), bm.verts.new((x_bk, yb, zt)), bm.verts.new((x_bk, yf, zt))]; bm.faces.new((bk[0], bk[3], bk[2], bk[1]))
    o = _finish_mesh("Hero_P17_XRay_SandInterior", bm, [m_sand], col, bag_root, shadow=False, smooth=True); SA.keyframe_visibility(o, [vis], total_frames=tf); return o

def _build_quartz_grains(col: Any, bag_root: Any, m_q: Any, C: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """2,400 faceted 3D quartz crystals crowding tightly & organically around bullet wake (ZERO ruler-straight corridor!)."""
    rng, zl, yf, bm, meta = random.Random(170317), float(C.Z_LINE), float(C.Y_BAG_FRONT), bmesh.new(), []
    for gi in range(2400):
        gy, gz = rng.uniform(yf + 0.006, 0.655), zl + (rng.uniform(-0.022, 0.022) if (gi % 3 == 0) else rng.uniform(-0.048, 0.048))
        band = 0.0038 + 0.0012 * math.sin(gy * 145.0 + 0.6) * math.cos(gy * 78.0 - 0.5); in_wake = (abs(gz - zl) < band and gy < 0.548)
        if in_wake and not (gy < 0.540 and rng.random() < 0.24): gz, in_wake = zl + (1.0 if gz >= zl else -1.0) * (band + rng.uniform(0.0001, 0.0105)), False
        gx = rng.uniform(-0.0050, -0.0020) if in_wake else (rng.uniform(0.0076, 0.0124) if abs(gz - zl) >= band else rng.uniform(0.0072, 0.0106))
        rad, v0 = rng.uniform(0.00056, 0.00142), len(bm.verts)
        rot = Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "X") @ Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "Y")
        scl = Matrix.Diagonal((rad * rng.uniform(0.70, 1.22), rad * rng.uniform(0.76, 1.42), rad * rng.uniform(0.72, 1.32), 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=Matrix.Translation((gx, gy, gz)) @ rot @ scl); meta.append((v0, len(bm.verts), Vector((gx, gy, gz))))
    o = _finish_mesh("Hero_P17_XRay_QuartzGrains", bm, [m_q], col, bag_root, shadow=True, smooth=False); o.shape_key_add(name="Basis", from_mix=False)
    for zname, y0, y1, fa, fb in (("Push_Early", 0.425, 0.480, 541, 638), ("Push_Mid", 0.480, 0.538, 608, 756), ("Push_Stop", 0.538, 0.615, 696, 828)):
        sk = o.shape_key_add(name=zname, from_mix=False)
        for v0, v1, c in meta:
            w = SA.smoothstep(y0 - 0.008, y0 + 0.010, c.y) * (1.0 - SA.smoothstep(y1 - 0.008, y1 + 0.010, c.y)) * math.exp(-((c.z - zl) / 0.0090) ** 2)
            if w > 0.01 and c.x > 0.0:
                in_ch, j_org = 1.0 - SA.smoothstep(0.0038, 0.0078, abs(c.z - zl)), 0.55 + 0.90 * (0.5 + 0.5 * math.sin(c.y * 370.0 + c.z * 610.0))
                off = Vector((-0.0014 * w * in_ch, -0.0028 * w + 0.0055 * w * in_ch, (1.0 if c.z >= zl else -1.0) * (0.0012 + 0.0009 * in_ch) * j_org * w))
                for idx in range(v0, v1): sk.data[idx].co = o.data.vertices[idx].co + off
        for fr in (vis[0], max(vis[0], fa - 2), int(0.5 * (fa + fb)), fb, vis[1]): sk.value = SA.smoothstep(float(fa), float(fb), float(fr)); sk.keyframe_insert("value", frame=fr)
    for fr, dy in ((vis[0], 0.0), (632, -0.0040), (726, -0.0085), (828, -0.0120), (vis[1], -0.0120)): o.location = Vector((0.0, dy, 0.0)); o.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o

def _sweep_chain(bm: Any, pts: list[Vector], r0: float, r1: float, n_rg: int = 8) -> None:
    rings, n = [], len(pts) - 1
    if n < 1: return
    for i, p in enumerate(pts):
        tan = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized()
        bn = tan.cross(Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.92 else Vector((0.0, 1.0, 0.0))).normalized()
        nm, rr = bn.cross(tan).normalized(), SA.lerp(r0, r1, i / float(max(1, n)))
        rings.append([bm.verts.new(p + rr * (math.cos(a) * nm + math.sin(a) * bn)) for k in range(n_rg) for a in (math.tau * k / float(n_rg),)])
    [setattr(bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % n_rg], rings[i][(k + 1) % n_rg])), "smooth", True) for i in range(n) for k in range(n_rg)]

def _build_force_chains(col: Any, bullet_root: Any, m_chain: Any, vis: tuple[int, int], tf: int) -> bpy.types.Object:
    """Strictly forward-cone granular force chains radiating from bullet ogive/nose (ZERO backward floating twigs!)."""
    rng, bm, r_max, rings_mid = random.Random(91722), bmesh.new(), 0.0384, []
    def _clamp_yz(v: Vector) -> tuple[Vector, bool]:
        rr = math.hypot(v.y, v.z)
        return (Vector((v.x, v.y * (r_max / rr), v.z * (r_max / rr))), True) if rr > r_max else (v, False)
    def _branch(p0: Vector, ang_deg: float, length: float, r0: float, r1: float, depth: int, rec: bool = False) -> None:
        n_seg, pts, cur, ang = (8 if depth == 0 else (5 if depth == 1 else 4)), [p0.copy()], p0.copy(), math.radians(ang_deg)
        for s in range(1, n_seg + 1):
            ang = max(-1.38, min(1.38, ang + rng.uniform(-0.20, 0.20))); step = length / float(n_seg)
            tx = SA.lerp(cur.x, 0.0138 + rng.uniform(-0.0008, 0.0012), 0.72 if depth == 0 else 0.45)
            nxt, hit = _clamp_yz(Vector((max(0.0120, min(0.0158, tx)), max(0.001, cur.y + step * math.cos(ang)), cur.z + step * math.sin(ang))))
            if (nxt - cur).length < 0.0005: break
            cur = nxt; pts.append(cur.copy())
            if rec and s in (3, 5): rings_mid.append((s, cur.copy()))
            if depth < 2 and s in ((3, 5, 7) if depth == 0 else (2, 3)) and rng.random() < (0.88 if depth == 0 else 0.58):
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=max(SA.lerp(r0, r1, s / float(n_seg)), 0.00036) * 1.10, matrix=Matrix.Translation(cur))
                sgn = 1.0 if (math.sin(ang) >= 0.0 if rng.random() < 0.65 else rng.random() < 0.5) else -1.0
                _branch(cur, max(-78.0, min(78.0, math.degrees(ang) + sgn * rng.uniform(18.0, 38.0))), length * rng.uniform(0.45, 0.64), r0 * 0.68, r1 * 0.65, depth + 1)
            if hit: break
        _sweep_chain(bm, pts, r0, r1, n_rg=(8 if depth == 0 else 6))
    for deg in (-74.0, -56.0, -38.0, -19.0, 0.0, 19.0, 38.0, 56.0, 74.0):
        ra = math.radians(deg); _branch(Vector((0.0114, 0.0046 + 0.0034 * math.cos(ra), 0.0042 * math.sin(ra))), deg, rng.uniform(0.032, 0.037), 0.00058, 0.00020, 0, rec=True)
    for ring_s in (3, 5):
        nodes = sorted([p for rs, p in rings_mid if rs == ring_s], key=lambda v: math.atan2(v.z, v.y))
        for p_a, p_b in zip(nodes, nodes[1:]):
            if 0.004 < (p_b - p_a).length < 0.018:
                mid = _clamp_yz(0.5 * (p_a + p_b) + Vector((rng.uniform(-0.0004, 0.0005), rng.uniform(0.0010, 0.0024), rng.uniform(-0.0010, 0.0010))))[0]
                _sweep_chain(bm, [p_a, mid, p_b], 0.00032, 0.00028, n_rg=6)
    o = _finish_mesh("Hero_P17_XRay_ForceChains", bm, [m_chain], col, bullet_root, shadow=False, smooth=True); SA.keyframe_visibility(o, [vis], total_frames=tf); return o

def _build_xray_lens(col: Any, lens_root: Any, bag_root: Any, C: Any, ap_frs: list[int], ap_keys: list[tuple[int, float]], xw_keys: list[tuple[int, float]], vis: tuple[int, int], tf: int) -> dict[str, Any]:
    """72-seg brushed Titanium bezel, strict `r<=0.041m` glass disc & low-energy raking micro-lights."""
    cs, lr, x_bez, x_gl, ns_r = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), float(C.XRAY_LENS_RAD), 0.0235, 0.0245, 72
    m_bz, (m_rm, nt_r, out_r) = _mat_titanium("Mat_P17_XRay_TitaniumBezel", bag_root), _new_mat("Mat_P17_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.94, 0.48, 0.10, 1.0), (1.00, 0.78, 0.36, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.48, 1.05), _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.35, 1.0)), em_r.inputs["Strength"])
    _wire_fade(nt_r, em_r.outputs["Emission"], out_r, _mr(nt_r, xw_r.outputs[0], 0.0, 1.0, 0.45, 1.0))
    def _anim(o: bpy.types.Object) -> bpy.types.Object:
        for fr in ap_frs:
            if vis[0] <= fr <= vis[1]: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((cs * x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (math.tau * i / float(ns_r),)]
        [setattr(bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])), "smooth", True) for i in range(ns_r) for k in range(len(prof))]
        return _anim(_finish_mesh(name, bm, [mat], col, lens_root, shadow=False))
    bz_o = _torus("Hero_P17_XRay_TitaniumBezel", m_bz, ((-0.0010, 0.0016), (0.0014, 0.0032), (0.0038, 0.0032), (0.0046, 0.0014), (0.0046, -0.0038), (-0.0010, -0.0038)))
    rm_o = _torus("Hero_P17_XRay_OpticRim", m_rm, ((-0.0013, 0.0005), (-0.0009, 0.0014), (-0.0002, 0.0014), (0.0001, 0.0003), (0.0001, -0.0010), (-0.0013, -0.0010))); rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P17_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.94, 0.97, 1.0, 1.0), 0.06, 0.06
    r_gl = min(0.0408, lr - 0.0012); edge_r = _mn(nt_g, "POWER", _mr(nt_g, _radial_yz(nt_g, lens_root, ap_keys), r_gl * 0.84, r_gl, 0.0, 1.0), 2.4, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.015, 0.065), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((cs * x_gl + cs * 0.00022, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((cs * x_gl + cs * 0.00022 * (1.0 - u * u), r_gl * u * math.cos(a), r_gl * u * math.sin(a))) for i in range(ns_r) for a in (math.tau * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 1.0)]
    [setattr(bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])), "smooth", True) for i in range(ns_r)]
    [setattr(bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])), "smooth", True) for k in range(len(rgs_g) - 1) for i in range(ns_r)]
    gl_o = _anim(_finish_mesh("Hero_P17_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, shadow=False)); gl_o.visible_diffuse = gl_o.visible_glossy = False
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, pwr, lsz in (("L_P17_XRayMicroKey", (cs * 0.11, -0.17, 0.19), (1.0, 0.90, 0.72), 0.72, 0.042), ("L_P17_XRayMicroRim", (cs * 0.10, 0.17, -0.14), (1.0, 0.72, 0.36), 0.36, 0.048)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(125.0)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_transmission = lens_root, Vector(lloc), False, False
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in ap_frs: ld.energy = pwr * (0.38 + 0.62 * float(C.xray_weight_at(float(fr)))); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_lights": lights}

def build_xray_sand(scene: Any, col: Any, sandbag_obj: Any = None, bullet_obj: Any = None, C: Any = None) -> dict[str, Any]:
    """Build Beats 3 & 4 (f541..864) khaki 3D burlap cutaway, 2200 bezel-clamped quartz grains & zero-leak X-ray lens."""
    C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    f0, f1 = int(C.BEATS["3_XRAY_CHAINS"][0]), int(C.BEATS["4_XRAY_STOP"][1]); vis = (f0, f1); bag_objs = _extract_objs(sandbag_obj)
    [SA.keyframe_visibility(o, [(1, f0 - 1), (f1 + 1, tf)], total_frames=tf) for o in bag_objs]
    bag_root, lens_root, bul_root = (bpy.data.objects.new(nm, None) for nm in ("Hero_P17_XRayBagRoot", "Hero_P17_XRayLensRoot", "Hero_P17_XRayBulletRoot"))
    for rt in (bag_root, lens_root, bul_root): rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.025, True, True; col.objects.link(rt)
    _lens_y = getattr(C, "xray_lens_y_at", lambda f: float(C.bullet_pos_at(f)[1]))
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1)) + [min(tf, f1 + 1), tf])):
        bul_root.location = Vector(C.bullet_pos_at(float(fr))); bul_root.keyframe_insert("location", frame=fr)
        lens_root.location = Vector((0.0, float(_lens_y(float(fr))), float(C.Z_LINE))); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp([lens_root, bul_root], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([lens_root, bul_root], "CONSTANT", frames=[f0 - 1, f1])
    f_lock, f_stp, f_end = int(C.EV["chains_lock"]), int(C.EV["bullet_stop"]), int(C.EV["xray_end"])
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [f_lock, f_stp] + list(range(f_end - 4, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr)))) for fr in ap_frs]
    by_keys = [(fr, float(C.bullet_pos_at(float(fr))[1])) for fr in sorted(set(list(range(f0, f1 + 1, 3)) + [f0, f_lock, f_stp, f1]))]
    prog_keys = [(fr, max(0.0, float(C.force_chain_progress_at(float(fr)))) ** 0.55) for fr in sorted(set(list(range(f0, f1 + 1, 4)) + [f0, f_lock, f_stp, f_end, f1]))]
    bezel_in = float(C.XRAY_LENS_RAD) - 0.0013; r_clip_sand, r_clip_grains, r_clip_ch = bezel_in + 0.0120, bezel_in - 0.0018, bezel_in - 0.0015
    m_shell, m_fac = _mat_burlap("Mat_P17_XRay_BurlapShell", bag_root), _mat_burlap("Mat_P17_XRay_BurlapFacade", bag_root, lens_root, ap_keys, hole_r=bezel_in)
    m_sand, m_quartz = _mat_sand_interior("Mat_P17_XRay_SandInterior", bag_root, lens_root, ap_keys, r_clip_sand, by_keys, float(C.Z_LINE)), _mat_quartz_grains("Mat_P17_XRay_QuartzGrains", bag_root, bul_root, lens_root, ap_keys, prog_keys, r_clip_grains, float(C.Y_BAG_FRONT))
    m_chain = _mat_force_chains("Mat_P17_XRay_ForceChains", bag_root, bul_root, lens_root, ap_keys, prog_keys, xw_keys, r_clip_ch, float(C.Y_BAG_FRONT))
    shell_o, fac_o = _build_burlap_shell(col, bag_root, m_shell, m_fac, C, vis, tf); sand_o, grains_o = _build_sand_interior(col, bag_root, m_sand, C, vis, tf), _build_quartz_grains(col, bag_root, m_quartz, C, vis, tf)
    chains_o, lens_d = _build_force_chains(col, bul_root, m_chain, vis, tf), _build_xray_lens(col, lens_root, bag_root, C, ap_frs, ap_keys, xw_keys, vis, tf)
    b_obj = bullet_obj if isinstance(bullet_obj, bpy.types.Object) else bpy.data.objects.get("Hero_P17_Bullet")
    _link_receivers("LL_P17_XRayInterior", [sand_o, grains_o, lens_d["titanium_bezel"], b_obj], list(lens_d["micro_lights"])); _link_receivers("LL_P17_BulletOnly", [b_obj], [bpy.data.objects.get(n) for n in ("Light_P17_BulletWarmRim", "Light_P17_BulletCoolRim")])
    return {"coordinated_sandbag": len(bag_objs), "bag_root": bag_root, "lens_root": lens_root, "bullet_root": bul_root, "burlap_shell": shell_o, "burlap_facade": fac_o, "sand_interior": sand_o, "quartz_grains": grains_o, "force_chains": chains_o, **lens_d}
