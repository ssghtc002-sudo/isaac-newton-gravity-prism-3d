"""p16_xray_coils.py — Beat 1C Plush Cutaway & Beats 4B/5 Smooth Coils + Solid Porous Foam X-Ray (<= 350L)."""
from __future__ import annotations
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p16_contract as _C_DEFAULT, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None: [setattr(bs.inputs[k], "default_value", v) for k, v in kw.items() if k in bs.inputs]
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED")
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any = None, cull_bf: bool = False, shadow_bypass: bool = True) -> None:
    if cull_bf:
        geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    if shadow_bypass:
        lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); surf = mx_s.outputs["Shader"]
    nt.links.new(surf, out.inputs["Surface"])
def _find_pbr(names: tuple[str, ...]) -> dict[str, Path]:
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    roots = (_EP_SRC.parent / "assets" / "pbr", ec / "textures_acg", ec / "textures_ph", cc0_assets.DEFAULT_CACHE_DIR / "textures_acg", cc0_assets.DEFAULT_CACHE_DIR / "textures_ph", Path("/tmp/studio_cc0_cache/textures_acg"), Path("/tmp/studio_cc0_cache/textures_ph"), Path("/mnt/studio_cache/cc0/textures_acg"), Path("/mnt/studio_cache/cc0/textures_ph"))
    for nm in names:
        for r in roots:
            if not (d := r / nm).is_dir(): continue
            maps = {k: fp for fp in sorted(d.iterdir()) if fp.suffix.lower() in (".jpg", ".jpeg", ".png") for k, ts in (("albedo", ("_color", "_diff", "_albedo", "_col_")), ("normal", ("_nor_gl", "_normalgl")), ("roughness", ("_rough",))) if any(t in fp.name.lower() for t in ts)}
            if "albedo" in maps: return maps
    return {}
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool | None = True, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh"); [me.materials.append(m) for m in mats]  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth is not None: [setattr(f, "smooth", bool(smooth)) for f in bm.faces]
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0) -> None:
    if x1 <= x0 + 1e-6 or y1 <= y0 + 1e-6 or z1 <= z0 + 1e-6: return
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): f = bm.faces.new(tuple(vs[i] for i in q)); f.material_index, f.smooth = mi, False
def _add_cyl_bar(bm: Any, p0: Vector, p1: Vector, rad: float, n_rg: int = 10, mi: int = 0) -> None:
    if (dv := p1 - p0).length < 1e-6: return
    tan = dv.normalized(); bn = tan.cross(Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.92 else Vector((1.0, 0.0, 0.0))).normalized(); nm = bn.cross(tan).normalized()
    r0, r1 = ([bm.verts.new(p + rad * (math.cos(2.0 * math.pi * k / n_rg) * nm + math.sin(2.0 * math.pi * k / n_rg) * bn)) for k in range(n_rg)] for p in (p0, p1))
    for k in range(n_rg): f = bm.faces.new((r0[k], r1[k], r1[(k + 1) % n_rg], r0[(k + 1) % n_rg])); f.material_index, f.smooth = mi, True
    for cap in (tuple(reversed(r0)), tuple(r1)): f = bm.faces.new(cap); f.material_index, f.smooth = mi, False
def _sweep_helix(bm: Any, cx: float, cz: float, y0: float, y1: float, r_fn: Any, wire_r: float, turns: float, n_st: int = 128, n_rg: int = 10, ph0: float = 0.0, mi: int = 0, flat_ends: bool = False) -> None:
    pts: list[Vector] = [Vector((cx + float(r_fn(0.0)) * math.cos(a), y0, cz + float(r_fn(0.0)) * math.sin(a))) for j in (range(16) if flat_ends else ()) for a in (ph0 - 2.0 * math.pi * (1.0 - j / 16.0),)]
    pts.extend(Vector((cx + float(r_fn(u)) * math.cos(ph0 + 2.0 * math.pi * turns * u), SA.lerp(y0, y1, u), cz + float(r_fn(u)) * math.sin(ph0 + 2.0 * math.pi * turns * u))) for i in range(n_st + 1) for u in (i / float(n_st),))
    if flat_ends: pts.extend(Vector((cx + float(r_fn(1.0)) * math.cos(ph0 + 2.0 * math.pi * (turns + j / 16.0)), y1, cz + float(r_fn(1.0)) * math.sin(ph0 + 2.0 * math.pi * (turns + j / 16.0)))) for j in range(1, 17))
    rings, n_p = [], len(pts)
    for i, p in enumerate(pts):
        dv = pts[min(n_p - 1, i + 1)] - pts[max(0, i - 1)]; tan = dv.normalized() if dv.length > 1e-8 else Vector((0.0, 1.0, 0.0))
        bn = tan.cross(Vector((0.0, 1.0, 0.0)) if abs(tan.y) < 0.92 else Vector((1.0, 0.0, 0.0))).normalized(); nm = bn.cross(tan).normalized()
        rings.append([bm.verts.new(p + wire_r * (math.cos(2.0 * math.pi * k / n_rg) * nm + math.sin(2.0 * math.pi * k / n_rg) * bn)) for k in range(n_rg)])
    for i in range(n_p - 1): [setattr(f, "material_index", mi) or setattr(f, "smooth", True) for k in range(n_rg) for f in (bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][(k + 1) % n_rg], rings[i][(k + 1) % n_rg])),)]
    for cap in (tuple(reversed(rings[0])), tuple(rings[-1])): f = bm.faces.new(cap); f.material_index, f.smooth = mi, False
def _extract_objs(item: Any) -> list[bpy.types.Object]:
    found, seen = [], set()
    def _walk(x: Any) -> None:
        if isinstance(x, bpy.types.Object): [seen.add(id(o)) or found.append(o) for o in (x, *getattr(x, "children_recursive", ())) if id(o) not in seen]
        elif isinstance(x, dict): [_walk(v) for v in x.values()]
        elif isinstance(x, (list, tuple, set)): [_walk(v) for v in x]
    _walk(item); return found
def _ap_scale(C: Any, fr: float) -> float: return 0.36 + 0.64 * float(C.xray_weight_at(float(fr)))
def _radial_yz(nt: Any, lens_root: Any, ap_keys: list[tuple[int, float]]) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], ap_keys, nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def _mat_plush_ticking(name: str, ref_obj: Any, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, hole_r: float = 0.0, C: Any = None) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp, sep = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeSeparateXYZ"))
    nt.links.new(_tex_vec(nt, ref_obj), sep.inputs["Vector"]); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 110.0, 7.0, 0.65
    nt.links.new(_tex_vec(nt, ref_obj, (8.0, 8.0, 8.0)), ns.inputs["Vector"]); ax_h = sep.outputs["Y"] if hole_r > 0.0 else _mn(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])
    u_d, v_d = _mn(nt, "ADD", _mn(nt, "MULTIPLY", ax_h, 6.25), _mn(nt, "MULTIPLY", sep.outputs["Z"], 6.25)), _mn(nt, "SUBTRACT", _mn(nt, "MULTIPLY", ax_h, 6.25), _mn(nt, "MULTIPLY", sep.outputs["Z"], 6.25))
    qh = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", u_d, math.pi))), 0.0, 0.18, 0.0, 1.0), _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SINE", _mn(nt, "MULTIPLY", v_d, math.pi))), 0.0, 0.18, 0.0, 1.0), True)
    col_q = _mix_c(nt, qh, (0.64, 0.60, 0.54, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.76, 0.72, 0.65, 1.0), (0.85, 0.81, 0.74, 1.0)))
    if "albedo" in (maps := _find_pbr(("Fabric030_2K-JPG", "Fabric004_2K-JPG", "Fabric003_2K-JPG", "rough_linen_2k"))):
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True); ti.projection, ti.projection_blend = "BOX", 0.25
        nt.links.new(_tex_vec(nt, ref_obj, (4.5, 4.5, 4.5)), ti.inputs["Vector"]); col_q = _mix_c(nt, 0.35, col_q, _mix_c(nt, 0.78, ti.outputs["Color"], (0.86, 0.83, 0.77, 1.0), blend="MULTIPLY"))
    if C is not None and hole_r > 0.0:
        seam = _mr(nt, _mn(nt, "PINGPONG", _mn(nt, "SUBTRACT", sep.outputs["Y"], float(C.Y_STACK_FRONT)), 0.5 * float(C.MATTRESS_THICK)), 0.0, 0.0038, 1.0, 0.0)
        col_q = _mix_c(nt, _mn(nt, "MULTIPLY", seam, 0.55, True), col_q, (0.34, 0.31, 0.27, 1.0))
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.30, 0.0016
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", qh, 0.65), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.35)), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(col_q, bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.0, Roughness=0.86, **{"Sheen Weight": 0.45, "Subsurface Weight": 0.05})
    fac = _mr(nt, _radial_yz(nt, lens_root, ap_keys), hole_r - 0.0005, hole_r + 0.0008, 0.0, 1.0) if (lens_root is not None and ap_keys is not None and hole_r > 0.0) else None
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, cull_bf=(hole_r > 0.0), shadow_bypass=(hole_r > 0.0)); return m

def _mat_steel(name: str, ref_obj: Any, rough: float = 0.22, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, clip_r: float = 0.0, warm: bool = False, bright: bool = False) -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 180.0, 7.0, 0.60, 0.09, 0.0002
    nt.links.new(_tex_vec(nt, ref_obj, (24.0, 6.0, 24.0)), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    c0, c1 = ((0.44, 0.41, 0.36, 1.0), (0.68, 0.62, 0.54, 1.0)) if warm else (((0.42, 0.45, 0.50, 1.0), (0.72, 0.76, 0.82, 1.0)) if bright else ((0.30, 0.33, 0.37, 1.0), (0.54, 0.58, 0.64, 1.0)))
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], c0, c1), bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.95, Roughness=rough, Anisotropic=0.52)
    fac = _mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r, clip_r + 0.0020, 1.0, 0.0) if (lens_root is not None and ap_keys is not None and clip_r > 0.0) else None
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, shadow_bypass=False); return m

def _mat_cavity_batting(name: str, ref_obj: Any, lens_root: Any = None, ap_keys: list[tuple[int, float]] | None = None, clip_r: float = 0.0, dark: bool = False, mode: str = "") -> bpy.types.Material:
    m, nt, out = _new_mat(name); bs, ns, vor, bmp = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexVoronoi", "ShaderNodeBump"))
    md = mode or ("xray_dark" if dark else "cotton")
    cfg = {"xray_dark": (72.0, 140.0, 5.0, (0.22, 0.18, 0.135, 1.0), (0.42, 0.36, 0.28, 1.0), 0.78, 0.0018, 0.94, 0.55, 0.08, 0.04), "cotton": (24.0, 42.0, 2.4, (0.72, 0.66, 0.56, 1.0), (0.94, 0.90, 0.82, 1.0), 0.78, 0.0030, 0.96, 0.78, 0.22, 0.06), "felt": (48.0, 96.0, 3.0, (0.012, 0.011, 0.012, 1.0), (0.034, 0.031, 0.032, 1.0), 0.84, 0.0024, 0.96, 0.16, 0.0, 0.04), "foam": (58.0, 130.0, 3.0, (0.20, 0.092, 0.016, 1.0), (0.44, 0.23, 0.045, 1.0), 0.82, 0.0020, 0.88, 0.06, 0.14, 0.07)}[md]
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value, vor.feature, vor.inputs["Scale"].default_value = cfg[0], 9.0, 0.76, "F1", cfg[1]
    tv = _tex_vec(nt, ref_obj, (cfg[2], cfg[2], cfg[2])); nt.links.new(tv, ns.inputs["Vector"]); nt.links.new(tv, vor.inputs["Vector"])
    h = _mn(nt, "ADD", _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.45 if md == "foam" else 0.62), _mn(nt, "MULTIPLY", vor.outputs["Distance"], 0.55 if md == "foam" else 0.38), True)
    if md in ("felt", "xray_dark"):
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 28.0, 3.2
        nt.links.new(tv, wv.inputs["Vector"]); h = _mn(nt, "ADD", _mn(nt, "MULTIPLY", h, 0.68), _mn(nt, "MULTIPLY", wv.outputs["Fac"], 0.32), True)
    nt.links.new(_mix_c(nt, h, cfg[3], cfg[4]), bs.inputs["Base Color"]); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = cfg[5], cfg[6]
    nt.links.new(h, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    _set_bsdf(bs, Metallic=0.0, Roughness=cfg[7], **{"Sheen Weight": cfg[8], "Subsurface Weight": cfg[9], "Specular IOR Level": cfg[10]})
    fac = _mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r, clip_r + 0.0020, 1.0, 0.0) if (lens_root is not None and ap_keys is not None and clip_r > 0.0) else None
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=fac, shadow_bypass=False); return m
def _mat_foam(name: str, stack_root: Any, lens_root: Any, ap_keys: list[tuple[int, float]], clip_r: float, y_min_mask: float = 0.715) -> bpy.types.Material:
    """Rich warm honey-ochre / golden-amber memory foam PBR (Base=(0.24,0.11,0.022), Rough=0.86, SSS=0.28, Voronoi F1 pores)."""
    m, nt, out = _new_mat(name); bs, v1, v2, ns, bmp, sep_w, sep_l = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexVoronoi", "ShaderNodeTexVoronoi", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ"))
    tv_w = _tex_vec(nt, stack_root); nt.links.new(tv_w, sep_w.inputs["Vector"]); nt.links.new(_tex_vec(nt, lens_root), sep_l.inputs["Vector"])
    v1.feature, v1.inputs["Scale"].default_value, v2.feature, v2.inputs["Scale"].default_value = "F1", 440.0, "F1", 960.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 115.0, 9.0, 0.76
    nt.links.new(tv_w, v1.inputs["Vector"]); nt.links.new(tv_w, v2.inputs["Vector"]); nt.links.new(_tex_vec(nt, stack_root, (3.2, 3.2, 3.2)), ns.inputs["Vector"])
    pore = _mn(nt, "ADD", _mn(nt, "MULTIPLY", _mr(nt, v1.outputs["Distance"], 0.05, 0.54, 0.0, 1.0), 0.66), _mn(nt, "MULTIPLY", _mr(nt, v2.outputs["Distance"], 0.07, 0.60, 0.0, 1.0), 0.34), True)
    col_f = _mix_c(nt, pore, (0.115, 0.052, 0.011, 1.0), _mix_c(nt, ns.outputs["Fac"], (0.24, 0.115, 0.024, 1.0), (0.34, 0.175, 0.040, 1.0)))
    if "albedo" in (maps := _find_pbr(("Foam003_2K-JPG",))):
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(str(maps["albedo"]), check_existing=True); ti.projection, ti.projection_blend = "BOX", 0.25
        nt.links.new(_tex_vec(nt, stack_root, (8.0, 8.0, 8.0)), ti.inputs["Vector"]); col_f = _mix_c(nt, 0.22, col_f, _mix_c(nt, 0.90, ti.outputs["Color"], (0.28, 0.135, 0.028, 1.0), blend="MULTIPLY"))
    cav_ao = _mr(nt, sep_l.outputs["X"], -0.0052, 0.0008, 0.84, 1.0); col_f = _mix_c(nt, 1.0, col_f, _mix_c(nt, cav_ao, (0.84, 0.68, 0.44, 1.0), (1.0, 1.0, 1.0, 1.0)), blend="MULTIPLY")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.72, 0.00070
    nt.links.new(_mn(nt, "ADD", _mn(nt, "MULTIPLY", pore, 0.82), _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.18)), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(col_f, bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.0, Roughness=0.86, **{"Subsurface Weight": 0.28, "Subsurface Scale": 0.0045, "Sheen Weight": 0.06, "Specular IOR Level": 0.06})
    rad_a, y_a = _mr(nt, _radial_yz(nt, lens_root, ap_keys), clip_r, clip_r + 0.0020, 1.0, 0.0), _mr(nt, sep_w.outputs["Y"], y_min_mask, y_min_mask + 0.014, 0.0, 1.0)
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mn(nt, "MULTIPLY", rad_a, y_a, True), shadow_bypass=False); return m
def _build_cutaway1_single(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beat 1C (f163..336): Unified seamless beveled outer rim + fluffy cotton tufts, 18mm comfort foam & charcoal felt."""
    vis1, root = tuple(int(x) for x in C.BEATS["1C_HOLLOW_SPRINGS"]), bpy.data.objects.new("Hero_P16_SingleCutawayRoot", None)
    root.location = Vector((0.0, float(C.Y_SINGLE_MATTRESS), 0.0)); col.objects.link(root)
    hx, ht, mh, x_cut, z_lo, z_hi = float(C.MATTRESS_HALF_X), 0.5 * float(C.MATTRESS_THICK), float(C.MATTRESS_HEIGHT), -0.42, 0.34, 1.138
    y_back_in, m_quilt, m_coil = ht - 0.036, _mat_plush_ticking("Mat_P16_SingleCutaway_Quilt", root), _mat_steel("Mat_P16_SingleCutaway_BonnellSteel", root, 0.19, bright=True)
    m_cot, m_cfm, m_flt = (_mat_cavity_batting(f"Mat_P16_SingleCutaway_{t}", root, mode=md) for t, md in (("Cotton", "cotton"), ("ComfortFoam", "foam"), ("DarkFelt", "felt")))
    m_pip, nt_p, out_p = _new_mat("Mat_P16_SingleCutaway_Piping"); bs_p = nt_p.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs_p, **{"Base Color": (0.045, 0.068, 0.145, 1.0), "Roughness": 0.82, "Sheen Weight": 0.45}); nt_p.links.new(bs_p.outputs["BSDF"], out_p.inputs["Surface"])
    bm_sh, xv, yv, zv = bmesh.new(), (-hx, x_cut, hx), (-ht, y_back_in, ht), (0.0, z_lo, z_hi, mh)
    vg = [[[bm_sh.verts.new((xv[i], yv[j], zv[k])) for k in range(4)] for j in range(3)] for i in range(3)]
    occ = lambda i, j, k: (0 <= i < 2 and 0 <= j < 2 and 0 <= k < 3) and not (i == 1 and j == 0 and k == 1)
    for i, j, k in ((a, b, c) for a in range(2) for b in range(2) for c in range(3) if occ(a, b, c)):
        for di, dj, dk, q in ((-1, 0, 0, (vg[i][j][k], vg[i][j][k+1], vg[i][j+1][k+1], vg[i][j+1][k])), (1, 0, 0, (vg[i+1][j][k], vg[i+1][j+1][k], vg[i+1][j+1][k+1], vg[i+1][j][k+1])), (0, -1, 0, (vg[i][j][k], vg[i+1][j][k], vg[i+1][j][k+1], vg[i][j][k+1])), (0, 1, 0, (vg[i][j+1][k], vg[i][j+1][k+1], vg[i+1][j+1][k+1], vg[i+1][j+1][k])), (0, 0, -1, (vg[i][j][k], vg[i][j+1][k], vg[i+1][j+1][k], vg[i+1][j][k])), (0, 0, 1, (vg[i][j][k+1], vg[i+1][j][k+1], vg[i+1][j+1][k+1], vg[i][j+1][k+1]))):
            if not occ(i + di, j + dj, k + dk): f = bm_sh.faces.new(q); f.material_index, f.smooth = 0, False
    out_e = [e for e in bm_sh.edges if all(abs(v.co.z - z_hi) > 0.003 and abs(v.co.z - z_lo) > 0.003 and abs(v.co.x - x_cut) > 0.003 for v in e.verts)]
    in_e = [e for e in bm_sh.edges if e not in out_e]
    bmesh.ops.bevel(bm_sh, geom=out_e, offset=0.012, segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.bevel(bm_sh, geom=[e for e in in_e if e.is_valid], offset=0.0018, segments=1, affect="EDGES", clamp_overlap=True)
    for f in bm_sh.faces: f.smooth = (f.calc_area() < 0.0045)
    shell_o, bm_bt, yf_in = _finish_mesh("Hero_P16_SingleCutaway_Shell", bm_sh, [m_quilt], col, root, shadow=True, smooth=None), bmesh.new(), -ht + 0.0005
    for mi, d0, d1 in ((0, 0.0, 0.020), (1, 0.020, 0.038), (2, 0.038, 0.050)):
        for bx in ((x_cut + d0, hx - 0.0005, yf_in, y_back_in + 0.001, z_hi - d1, z_hi - d0), (x_cut + d0, hx - 0.0005, yf_in, y_back_in + 0.001, z_lo + d0, z_lo + d1), (x_cut + d0, x_cut + d1, yf_in, y_back_in + 0.001, z_lo + d1 - 0.0005, z_hi - d1 + 0.0005)): _add_box(bm_bt, *bx, mi=mi)
    _add_box(bm_bt, x_cut + 0.049, hx - 0.0005, y_back_in - 0.016, y_back_in + 0.001, z_lo + 0.049, z_hi - 0.049, mi=2)
    def _add_cotton_tuft(cx: float, cy: float, cz: float, rx: float, ry: float, rz: float, ph: float) -> None:
        r0 = bmesh.ops.create_icosphere(bm_bt, subdivisions=2, radius=1.0)
        for v in r0["verts"]: w = 0.62 + 0.38 * abs(math.sin(3.3 * v.co.x + 2.7 * v.co.y + ph) * math.cos(3.1 * v.co.z - 2.4 * v.co.x - ph)); v.co = Vector((cx + rx * v.co.x * w, cy + ry * v.co.y * w, cz + rz * v.co.z * w))
        for f in {fc for v in r0["verts"] for fc in v.link_faces}: f.material_index, f.smooth = 0, True
    for k in range(18):
        tx = SA.lerp(x_cut + 0.03, hx - 0.03, k / 17.0); _add_cotton_tuft(tx, yf_in + 0.006, z_hi - 0.010, 0.048, 0.010, 0.011, k * 1.7); _add_cotton_tuft(tx, yf_in + 0.006, z_lo + 0.010, 0.048, 0.010, 0.011, k * 2.3 + 1.0)
    for k in range(10): _add_cotton_tuft(x_cut + 0.010, yf_in + 0.006, SA.lerp(z_lo + 0.03, z_hi - 0.03, k / 9.0), 0.011, 0.010, 0.045, k * 1.9 + 0.5)
    bat_o, bm_pp = _finish_mesh("Hero_P16_SingleCutaway_Batting", bm_bt, [m_cot, m_cfm, m_flt], col, root, shadow=True, smooth=None), bmesh.new()
    for yy in (-ht + 0.006, ht - 0.006):
        for p0, p1 in ((Vector((-hx + 0.006, yy, mh - 0.002)), Vector((hx - 0.006, yy, mh - 0.002))), (Vector((-hx + 0.006, yy, 0.006)), Vector((hx - 0.006, yy, 0.006))), (Vector((-hx + 0.006, yy, 0.006)), Vector((-hx + 0.006, yy, mh - 0.002)))): _add_cyl_bar(bm_pp, p0, p1, 0.0046, 10, 0)
    _add_cyl_bar(bm_pp, Vector((hx - 0.006, -ht + 0.006, mh - 0.002)), Vector((hx - 0.006, ht - 0.006, mh - 0.002)), 0.0046, 10, 0)
    pip_o = _finish_mesh("Hero_P16_SingleCutaway_Piping", bm_pp, [m_pip], col, root, shadow=False, smooth=None)
    bm_co, xs, zs, y_c0, y_c1 = bmesh.new(), [-0.28, -0.09, 0.10, 0.29, 0.48, 0.67, 0.84], [0.47, 0.65, 0.83, 1.00], -ht + 0.026, y_back_in - 0.024
    for cx in xs:
        for cz in zs: _sweep_helix(bm_co, cx, cz, y_c0, y_c1, lambda u: 0.042 - 0.020 * math.sin(math.pi * u), 0.0021, 4.5, n_st=128, n_rg=10, ph0=0.5 * math.pi, flat_ends=True)
    for yy in (y_c0, y_c1):
        for cz in zs: _add_cyl_bar(bm_co, Vector((xs[0] - 0.044, yy, cz + 0.042)), Vector((xs[-1] + 0.044, yy, cz + 0.042)), 0.0023, 10, 0); _add_cyl_bar(bm_co, Vector((xs[0] - 0.044, yy, cz - 0.042)), Vector((xs[-1] + 0.044, yy, cz - 0.042)), 0.0023, 10, 0)
        _add_cyl_bar(bm_co, Vector((xs[0] - 0.044, yy, zs[0] - 0.044)), Vector((xs[0] - 0.044, yy, zs[-1] + 0.044)), 0.0024, 10, 0)
    _add_cyl_bar(bm_co, Vector((xs[-1] + 0.044, y_c1, zs[0] - 0.044)), Vector((xs[-1] + 0.044, y_c1, zs[-1] + 0.044)), 0.0024, 10, 0)
    for zz in (zs[0] - 0.042, zs[-1] + 0.042): _add_cyl_bar(bm_co, Vector((xs[-1] + 0.044, y_c0, zz)), Vector((xs[-1] + 0.044, y_c1, zz)), 0.0023, 10, 0)
    coils_o = _finish_mesh("Hero_P16_SingleCutaway_Coils", bm_co, [m_coil], col, root, shadow=True, smooth=None)
    ld = bpy.data.lights.new("L_P16_SingleCutawayBounce", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", 0.48, 0.30, (1.0, 0.93, 0.82), 4.2
    lo = bpy.data.objects.new("L_P16_SingleCutawayBounce", ld); lo.parent, lo.location, lo.visible_camera, lo.visible_glossy = root, Vector((0.55, -0.36, 1.02)), False, True
    lo.rotation_euler = Vector((-0.38, 0.78, -0.44)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
    for o in (shell_o, bat_o, pip_o, coils_o, lo): SA.keyframe_visibility(o, [vis1], total_frames=tf)
    return {"single_cutaway_root": root, "single_cutaway_shell": shell_o, "single_cutaway_batting": bat_o, "single_cutaway_coils": coils_o, "single_cutaway_light": lo}
def _slug_2d_sdf(y: float, z: float) -> float:
    cy, cz = math.cos(math.radians(-16.0)), math.sin(math.radians(-16.0))
    yr, zr = y * cy + z * cz, -y * cz + z * cy
    hw = 0.00465 * math.sqrt(max(0.0, 1.0 - min(1.0, (yr - 0.0018) / 0.0064) ** 2)) if yr > 0.0018 else 0.00465
    dy, dz = (yr - 0.0082 if yr > 0.0 else -0.0082 - yr), abs(zr) - hw
    return math.hypot(max(0.0, dy), max(0.0, dz)) if (dy > 0.0 and dz > 0.0) else max(dy, dz)
def _build_solid_foam_mass(col: Any, lens_root: Any, m_foam: Any, C: Any, vis_foam: tuple[int, int], tf: int) -> bpy.types.Object:
    """Smooth Subsurf-2 porous honey-ochre memory foam wrap cradling horizontal/angled bullet (0 black pit)."""
    f0, f_wrap, f_stop, f_end, ny, nz, lim, x_back = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.EV["foam_wrap_start"]), int(C.EV["bullet_stop"]), vis_foam[1], 64, 64, 0.056, -0.024
    ax = lambda n: [lim * math.copysign(0.36 * abs(s) + 0.64 * (abs(s) ** 1.55), s) for i in range(n + 1) for s in (-1.0 + 2.0 * i / float(n),)]
    ys, zs = ax(ny), ax(nz)
    def _front_co(y: float, z: float, wrapped: bool) -> Vector:
        d = _slug_2d_sdf(y, z); org = 0.00014 * math.sin(95.0 * y + 75.0 * z) * math.cos(85.0 * z - 65.0 * y)
        lip = SA.smoothstep(-0.0010, 0.0058, d)
        in_wake = SA.smoothstep(-0.0015, -0.0130, y) * math.exp(-(((z - 0.0005) / 0.0088) ** 2.0))
        fw_b = SA.smoothstep(-0.0050, 0.0140, y) * math.exp(-((max(0.0, d) / 0.036) ** 2.0))
        x_base = 0.0020 + (0.0014 if wrapped else 0.0009) * fw_b + org
        x_surf = SA.lerp(-0.0036 + 0.12 * org, SA.lerp(x_base, -0.0022 if wrapped else -0.0028, in_wake * (0.62 if wrapped else 0.72)), lip)
        return Vector((x_surf, y, z))
    bm = bmesh.new(); fg = [[bm.verts.new(_front_co(ys[iy], zs[iz], False)) for iy in range(ny + 1)] for iz in range(nz + 1)]; bg = [[bm.verts.new((x_back, ys[iy], zs[iz])) for iy in range(ny + 1)] for iz in range(nz + 1)]
    for iz in range(nz): [setattr(bm.faces.new(q), "smooth", True) for iy in range(ny) for q in ((fg[iz][iy], fg[iz][iy + 1], fg[iz + 1][iy + 1], fg[iz + 1][iy]), (bg[iz][iy], bg[iz + 1][iy], bg[iz + 1][iy + 1], bg[iz][iy + 1]))]
    for iy in range(ny): bm.faces.new((bg[0][iy], bg[0][iy + 1], fg[0][iy + 1], fg[0][iy])).smooth = False; bm.faces.new((fg[nz][iy], fg[nz][iy + 1], bg[nz][iy + 1], bg[nz][iy])).smooth = False
    for iz in range(nz): bm.faces.new((fg[iz][0], fg[iz + 1][0], bg[iz + 1][0], bg[iz][0])).smooth = False; bm.faces.new((bg[iz][ny], bg[iz + 1][ny], fg[iz + 1][ny], fg[iz][ny])).smooth = False
    foam_o = _finish_mesh("Hero_P16_XRay_FoamWrap", bm, [m_foam], col, lens_root, shadow=False, smooth=None)
    sm = foam_o.modifiers.new("SmoothRim", "SMOOTH"); sm.factor, sm.iterations, sm.use_x, sm.use_y, sm.use_z = 0.50, 4, True, False, False
    ss = foam_o.modifiers.new("SubsurfFoam", "SUBSURF"); ss.levels, ss.render_levels = 2, 2; foam_o.shape_key_add(name="Basis", from_mix=False); sk_w = foam_o.shape_key_add(name="FoamWrapStop", from_mix=False)
    for iz in range(nz + 1): [setattr(sk_w.data[iz * (ny + 1) + iy], "co", _front_co(ys[iy], zs[iz], True)) for iy in range(ny + 1)]
    for k in range((ny + 1) * (nz + 1), len(foam_o.data.vertices)): sk_w.data[k].co = foam_o.data.vertices[k].co.copy()
    for fr in sorted(set([f0, f_wrap, 960, 1020, 1080, f_stop, f_end] + list(range(f_wrap, f_stop + 1, 6)))): sk_w.value = max(0.28 * SA.smoothstep(float(f_wrap), 960.0, float(fr)), float(C.foam_wrap_at(float(fr)))); sk_w.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(foam_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(foam_o, [vis_foam], total_frames=tf); return foam_o
def _build_torn_fibers(col: Any, lens_root: Any, stack_root: Any, ap_keys: list[tuple[int, float]], r_clip: float, tf: int) -> bpy.types.Object:
    m_fb, nt, out = _new_mat("Mat_P16_XRay_TornFibers"); bs, ns = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 140.0, 6.0; nt.links.new(_tex_vec(nt, stack_root, (8.0, 8.0, 8.0)), ns.inputs["Vector"])
    nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.72, 0.65, 0.54, 1.0), (0.94, 0.90, 0.82, 1.0)), bs.inputs["Base Color"]); _set_bsdf(bs, Metallic=0.0, Roughness=0.92, **{"Sheen Weight": 0.72, "Subsurface Weight": 0.22})
    _wire_fade(nt, bs.outputs["BSDF"], out, fac=_mr(nt, _radial_yz(nt, lens_root, ap_keys), r_clip, r_clip + 0.002, 1.0, 0.0), shadow_bypass=False); bm = bmesh.new()
    for k in range(18):
        ang, x0, ln = -0.95 + 1.90 * (k / 17.0), 0.0012 + 0.0026 * math.cos(k * 2.1), 0.014 + 0.018 * ((k * 37 % 11) / 10.0)
        z0, dz = 0.0068 * math.sin(ang), 0.0095 * math.sin(ang * 1.4) + 0.0025 * math.cos(k * 1.7)
        pts = [Vector((x0 - 0.002 * u + 0.0010 * math.sin(8.0 * u + k), -0.0056 - ln * u, z0 + dz * (u ** 1.15) + 0.0018 * math.sin(11.0 * u + k * 1.3))) for i in range(13) for u in (i / 12.0,)]
        rgs = [[bm.verts.new(p + (0.00058 * (1.0 - 0.68 * (i / 12.0)) * (0.75 + 0.35 * math.sin(k * 2.3 + 5.0 * i / 12.0))) * (math.cos(2.0 * math.pi * j / 6.0) * nm + math.sin(2.0 * math.pi * j / 6.0) * bn)) for j in range(6)]
               for i, p in enumerate(pts) for tan in ((pts[min(12, i + 1)] - pts[max(0, i - 1)]).normalized(),) for bn in (tan.cross(Vector((1.0, 0.0, 0.0))).normalized(),) for nm in (bn.cross(tan).normalized(),)]
        for i in range(12): [setattr(bm.faces.new((rgs[i][j], rgs[i + 1][j], rgs[i + 1][(j + 1) % 6], rgs[i][(j + 1) % 6])), "smooth", True) for j in range(6)]
    fb_o = _finish_mesh("Hero_P16_XRay_TornFibers", bm, [m_fb], col, lens_root, shadow=False, smooth=True)
    for fr, sc in ((760, 0.18), (786, 0.60), (840, 0.94), (864, 1.12), (924, 1.04), (1152, 1.00), (1174, 0.96)): fb_o.scale = Vector((sc, sc, sc)); fb_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(fb_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fb_o, [(765, 1174)], total_frames=tf); return fb_o
def _build_cutaway2_xray(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beats 4B & 5 (f743..1176): +X circular optical X-ray, continuous smooth pocket coils & solid porous foam cradle."""
    f0, f1 = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]); vis_all, vis_lens, vis_foam = (f0, f1), (f0, 1174), (905, 1174)
    cs, lr, zl = (1.0 if float(C.XRAY_CAM_SIDE) >= 0.0 else -1.0), float(C.XRAY_LENS_RAD), float(C.Z_LINE)
    yf, ym2, yb, y_foam_start, f_clip, f_tumb = float(C.Y_STACK_FRONT), float(C.Y_M2_FRONT), float(C.Y_STACK_BACK), 0.715, int(C.EV["coil_clip"]), int(C.EV["tumble_90"])
    y_clip_786, y_clip_c, y_clip_864 = float(C.bullet_pos_at(float(f_clip))[1]), float(C.Y_COIL_CLIP), float(C.bullet_pos_at(float(f_tumb))[1]) - 0.005
    stack_root, lens_root = bpy.data.objects.new("Hero_P16_XRayStackRoot", None), bpy.data.objects.new("Hero_P16_XRayLensRoot", None); lens_root.empty_display_type, lens_root.empty_display_size = "PLAIN_AXES", 0.025
    for rt in (stack_root, lens_root): rt.hide_render = rt.hide_viewport = True; col.objects.link(rt)
    for fr in sorted(set([1, f0 - 1] + list(range(f0, f1 + 1)) + [min(tf, f1 + 1), tf])): lens_root.location = Vector(C.bullet_pos_at(float(fr))); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lens_root, "CONSTANT", frames=[f0 - 1, f1])
    ap_frs = sorted(set([1, f0 - 1] + list(range(f0, f0 + 8)) + [f_clip, int(C.EV["foam_wrap_start"]), int(C.EV["bullet_stop"])] + list(range(1165, f1 + 1)) + [min(tf, f1 + 1), tf]))
    ap_keys, xw_keys = [(fr, _ap_scale(C, float(fr))) for fr in ap_frs], [(fr, float(C.xray_weight_at(float(fr)))) for fr in ap_frs]
    x_fac, x_bez, x_gl, ns_r, r_clip = cs * 0.020, cs * 0.021, cs * 0.022, 72, lr + 0.0018
    m_bz, (m_rm, nt_r, out_r) = _mat_steel("Mat_P16_XRay_TitaniumBezel", stack_root, 0.20), _new_mat("Mat_P16_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), nt_r.nodes.new("ShaderNodeValue")
    _kf_sock(xw_r.outputs[0], xw_keys, nt_r); lw_r.inputs["Blend"].default_value = 0.40; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.90, 0.62, 0.18, 1.0), (1.00, 0.88, 0.62, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.65, 1.45), xw_r.outputs[0]), em_r.inputs["Strength"]); _wire_fade(nt_r, em_r.outputs["Emission"], out_r, xw_r.outputs[0])
    def _anim_lens(o: bpy.types.Object) -> bpy.types.Object:
        for fr in ap_frs:
            if vis_lens[0] <= fr <= vis_lens[1]: s = _ap_scale(C, float(fr)); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis_lens], total_frames=tf); return o
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (2.0 * math.pi * i / float(ns_r),)]
        for i in range(ns_r): [setattr(bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])), "smooth", True) for k in range(len(prof))]
        return _anim_lens(_finish_mesh(name, bm, [mat], col, lens_root))
    bz_o = _torus("Hero_P16_XRay_TitaniumBezel", m_bz, ((0.0007, 0.0018), (0.0018, 0.0032), (0.0038, 0.0032), (0.0044, 0.0014), (0.0044, -0.0038), (0.0007, -0.0038)))
    rm_o = _torus("Hero_P16_XRay_OpticRim", m_rm, ((-0.0006, 0.0006), (-0.0002, 0.0015), (0.0007, 0.0015), (0.0011, 0.0004), (0.0011, -0.0010), (-0.0006, -0.0010))); rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P16_XRay_OpticalGlass"); tr_g, gl_g, lw_g, mx_g, xw_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeValue"))
    _kf_sock(xw_g.outputs[0], xw_keys, nt_g); tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.92, 0.96, 1.0, 1.0), 0.07, 0.06
    edge_r = _mn(nt_g, "POWER", _mr(nt_g, _radial_yz(nt_g, lens_root, ap_keys), lr * 0.84, lr * 0.995, 0.0, 1.0), 2.2, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.02, 0.08), True), xw_g.outputs[0], True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((x_gl + cs * 0.00025, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((x_gl + cs * 0.00025 * (1.0 - u * u), lr * u * math.cos(a), lr * u * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / float(ns_r),)] for u in (0.25, 0.55, 0.82, 0.995)]
    for i in range(ns_r): bm_g.faces.new((vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r])).smooth = True
    for k in range(len(rgs_g) - 1): [setattr(bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r])), "smooth", True) for i in range(ns_r)]
    gl_o = _anim_lens(_finish_mesh("Hero_P16_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root))
    m_fac = _mat_plush_ticking("Mat_P16_XRay_OuterFacade", stack_root, lens_root, ap_keys, hole_r=lr, C=C)
    bm_fa = bmesh.new(); bm_fa.faces.new((bm_fa.verts.new((x_fac, yf, 0.0)), bm_fa.verts.new((x_fac, yb, 0.0)), bm_fa.verts.new((x_fac, yb, float(C.Z_MATTRESS_TOP))), bm_fa.verts.new((x_fac, yf, float(C.Z_MATTRESS_TOP)))))
    fac_o = _finish_mesh("Hero_P16_XRay_OuterFacade", bm_fa, [m_fac], col, stack_root, smooth=False); SA.keyframe_visibility(fac_o, [vis_all], total_frames=tf)
    m_bat_in = _mat_cavity_batting("Mat_P16_XRay_DarkQuiltBacking", stack_root, lens_root, ap_keys, clip_r=r_clip, dark=True)
    m_fm = _mat_foam("Mat_P16_XRay_MemoryFoam", stack_root, lens_root, ap_keys, clip_r=r_clip, y_min_mask=y_foam_start)
    m_coil, m_hcoil = _mat_steel("Mat_P16_XRay_PocketCoilSteel", stack_root, 0.21, lens_root, ap_keys, r_clip, bright=True), _mat_steel("Mat_P16_XRay_HeroClipCoilSteel", stack_root, 0.19, lens_root, ap_keys, r_clip, warm=True)
    bm_in = bmesh.new(); _add_box(bm_in, -0.052, -0.035, yf, yb, zl - 0.095, zl + 0.095, mi=0)
    interior_o = _finish_mesh("Hero_P16_XRay_FilledInterior", bm_in, [m_bat_in], col, stack_root, shadow=False, smooth=False); SA.keyframe_visibility(interior_o, [vis_lens], total_frames=tf)
    bm_pa = bmesh.new()
    for row_y0, row_y1, x_sh in ((yf + 0.014, ym2 - 0.012, -0.0085), (ym2 + 0.012, y_foam_start + 0.048, -0.0030), (y_foam_start + 0.056, yb - 0.016, 0.0010)):
        for cz_off in (-0.046, -0.023, 0.023, 0.046): _sweep_helix(bm_pa, x_sh, zl + cz_off, row_y0, row_y1, lambda u: 0.0102, 0.00145, 5.5, n_st=160, n_rg=12, ph0=cz_off * 32.0)
        for cz_off in (-0.034, 0.001, 0.035): _sweep_helix(bm_pa, x_sh - 0.0075, zl + cz_off, row_y0, row_y1, lambda u: 0.0085, 0.00125, 5.5, n_st=144, n_rg=10, ph0=1.4 + cz_off * 24.0)
    coil_arr_o = _finish_mesh("Hero_P16_XRay_PocketCoilArray", bm_pa, [m_coil], col, stack_root, shadow=False, smooth=True); SA.keyframe_visibility(coil_arr_o, [vis_lens], total_frames=tf)
    def _hero_clip_coil(name: str, y_ctr: float, f_hit: int, z_off: float = 0.0145) -> bpy.types.Object:
        bm_h = bmesh.new(); _sweep_helix(bm_h, -0.0035, zl + z_off, y_ctr - 0.034, y_ctr + 0.034, lambda u: 0.0108, 0.00175, 4.0, n_st=136, n_rg=12, ph0=0.4)
        co = _finish_mesh(name, bm_h, [m_hcoil], col, stack_root, shadow=False, smooth=True); co.shape_key_add(name="Basis", from_mix=False); sk = co.shape_key_add(name="ImpactFlex", from_mix=False)
        for idx, v in enumerate(co.data.vertices):
            w = math.exp(-((v.co.y - y_ctr) / 0.018) ** 2) * SA.smoothstep(zl + z_off + 0.014, zl + z_off - 0.012, v.co.z)
            sk.data[idx].co = Vector((v.co.x - 0.0028 * w, v.co.y + 0.0095 * w, v.co.z + 0.0072 * w))
        for fr in sorted(set([f0, f_hit - 2, f_hit - 1] + list(range(f_hit, min(f1, f_hit + 72) + 1, 2)) + [f1])):
            dt = float(fr - f_hit); sk.value = 0.0 if dt < 0.0 else max(-0.20, min(1.0, 0.72 * math.exp(-dt * 0.055) * math.sin(dt * 0.55) + 0.78 * SA.smoothstep(0.0, 3.0, dt))); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(co.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(co, [(f0, 965)], total_frames=tf); return co
    hcoil_a, hcoil_b, hcoil_c = _hero_clip_coil("Hero_P16_XRay_HeroClipCoil_F786", y_clip_786, f_clip - 2, 0.0145), _hero_clip_coil("Hero_P16_XRay_HeroClipCoil_Y455", y_clip_c, f_clip + 19, 0.0140), _hero_clip_coil("Hero_P16_XRay_HeroClipCoil_F864", y_clip_864, f_tumb - 4, 0.0135)
    fibers_o, foam_o, lights = _build_torn_fibers(col, lens_root, stack_root, ap_keys, r_clip, tf), _build_solid_foam_mass(col, lens_root, m_fm, C, vis_foam, tf), []
    for lname, lloc, lcol, pwr, lsz, spr in (("L_P16_XRayMicroKey", (cs * 0.095, -0.145, 0.165), (1.0, 0.94, 0.84), 0.95, 0.055, 64.0), ("L_P16_XRayMicroRim", (cs * 0.072, 0.140, -0.130), (1.0, 0.78, 0.46), 0.52, 0.048, 58.0)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(spr)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.85
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_transmission = lens_root, Vector(lloc), False, False
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in sorted(set(ap_frs + [824, 850, 864])): f_lo = (0.48 / pwr) if lname == "L_P16_XRayMicroKey" else 0.42; ld.energy = pwr * float(C.xray_weight_at(float(fr))) * (f_lo + (1.0 - f_lo) * SA.smoothstep(824.0, 850.0, float(fr))); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis_all], total_frames=tf); lights.append(lo)
    return {"lens_root": lens_root, "stack_root": stack_root, "titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "outer_facade": fac_o, "filled_interior": interior_o, "coil_array": coil_arr_o, "hero_clip_coil_f786": hcoil_a, "hero_clip_coil_y455": hcoil_b, "hero_clip_coil_f864": hcoil_c, "torn_fibers": fibers_o, "foam_wrap": foam_o, "micro_lights": lights}
def build_xray_coils(scene: Any, col: Any, single_m: Any = None, stack_ms: Any = None, bullet_obj: Any = None, C: Any = None) -> dict[str, Any]:
    """Build Beat 1C cutaway, Beats 4B/5 smooth coil + solid foam X-ray & coordinate CONSTANT hides (incl. Beat 1C bullet)."""
    C = _C_DEFAULT if C is None else C; tf = int(C.TOTAL_FRAMES)
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    b1c0, b1c1 = (int(x) for x in C.BEATS["1C_HOLLOW_SPRINGS"]); b2_end, b3_start = int(C.BEATS["2_REWIND_TRACK"][1]), int(C.BEATS["3_THREE_MATTRESS_STACK"][0])
    xr0, xr1, tower_swap = int(C.BEATS["4B_XRAY_COIL_TUMBLE"][0]), int(C.BEATS["5_XRAY_FOAM_STOP"][1]), int(C.TOWER_SWAP_FRAME)
    single_objs, stack_objs = _extract_objs(single_m), _extract_objs(stack_ms)
    for o in single_objs: SA.keyframe_visibility(o, [(1, b1c0 - 1), (b1c1 + 1, b2_end)], total_frames=tf)
    for o in stack_objs: SA.keyframe_visibility(o, [(b3_start, xr0 - 1), (xr1 + 1, tower_swap - 1)], total_frames=tf)
    f_s1, f_rw1, f_s2, f_ent = int(C.EV["shot1_fire"]), int(C.EV["rewind_end"]), int(C.EV["shot2_fire"]), int(C.EV["stack_entry"])
    if (fl := bpy.data.objects.get("Light_P16_CoilSparkFlash")) is not None and fl.data is not None:
        fl.visible_diffuse = False
        if hasattr(fl.data, "diffuse_factor"): fl.data.diffuse_factor = 0.0
    if (b_o := (bullet_obj or bpy.data.objects.get("Hero_P16_Bullet"))) is not None:
        SA.keyframe_visibility(b_o, [(f_s1, b1c0 - 1), (332, f_rw1), (f_s2, xr1)], total_frames=tf)
        if b_o.type == "MESH" and b_o.data is not None and len(b_o.data.vertices) > 0:
            if not b_o.data.shape_keys: b_o.shape_key_add(name="Basis", from_mix=False)
            sk_m, d_lead = b_o.shape_key_add(name="FoamImpactMushroom", from_mix=False), Vector((-0.805, 0.035, -0.592)).normalized()
            for idx, v in enumerate(b_o.data.vertices):
                co = v.co.copy(); p_ld = co.dot(d_lead); perp = co - d_lead * p_ld
                if p_ld > 0.0014: co = co - d_lead * (0.00068 * SA.smoothstep(0.0014, 0.0045, p_ld)) + (perp.normalized() * (0.00036 * SA.smoothstep(0.0018, 0.0044, p_ld)) if perp.length > 1e-6 else Vector())
                if co.y > 0.0042: co.y -= 0.00058 * SA.smoothstep(0.0042, 0.00775, co.y); w_n = SA.smoothstep(0.0036, 0.0068, co.y); co.x *= (1.0 + 0.08 * w_n); co.z *= (1.0 + 0.08 * w_n)
                sk_m.data[idx].co = co
            for fr, val in ((1, 0.0), (900, 0.0), (960, 0.28), (1100, 0.82), (1152, 1.0), (xr1, 1.0), (xr1 + 1, 0.0), (tf, 0.0)): sk_m.value = val; sk_m.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(b_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(b_o.data.shape_keys, "CONSTANT", frames=[900, xr1])
    if (mc_o := bpy.data.objects.get("VFX_P16_MachCone")) is not None: SA.keyframe_visibility(mc_o, [(f_s1, b1c0 - 1), (332, 440), (f_s2, f_ent)], total_frames=tf)
    return {"coordinated_single": len(single_objs), "coordinated_stack": len(stack_objs), **_build_cutaway1_single(col, C, tf), **_build_cutaway2_xray(col, C, tf)}
