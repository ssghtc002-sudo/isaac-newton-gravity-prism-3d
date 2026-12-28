"""p14_xray_paper_plug.py — Beat 4B +X Optical X-Ray Portal, Bowed Newsprint Strata, Fibrous Plug & Beat 5 Book #8 Macro (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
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
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs: bs.inputs[k].default_value = v
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any | None, cull_bf: bool = False) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if cull_bf:
        geo, tr_b, mx_b = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_b.inputs["Fac"]); nt.links.new(surf, mx_b.inputs[1]); nt.links.new(tr_b.outputs["BSDF"], mx_b.inputs[2]); surf = mx_b.outputs["Shader"]
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = smooth
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0) -> None:
    if x1 <= x0 + 1e-6 or y1 <= y0 + 1e-6 or z1 <= z0 + 1e-6: return
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): f = bm.faces.new(tuple(vs[i] for i in q)); f.material_index, f.smooth = mi, False
def _add_miter_frame(bm: Any, x0: float, x1: float, iy0: float, iy1: float, iz0: float, iz1: float, oy0: float, oy1: float, oz0: float, oz1: float, mi: int = 0) -> None:
    ic, oc = ((iy0, iz0), (iy1, iz0), (iy1, iz1), (iy0, iz1)), ((oy0, oz0), (oy1, oz0), (oy1, oz1), (oy0, oz1))
    i0, i1, o0, o1 = ([bm.verts.new((x0, y, z)) for y, z in ic], [bm.verts.new((x1, y, z)) for y, z in ic], [bm.verts.new((x0, y, z)) for y, z in oc], [bm.verts.new((x1, y, z)) for y, z in oc])
    for k in range(4):
        n = (k + 1) % 4
        for q in ((o1[k], o1[n], i1[n], i1[k]), (i0[k], i0[n], o0[n], o0[k]), (o0[k], o0[n], o1[n], o1[k]), (i1[k], i1[n], i0[n], i0[k])): f = bm.faces.new(q); f.material_index, f.smooth = mi, False
def _cfg(C: Any) -> dict[str, Any]:
    tf, ev = int(getattr(C, "TOTAL_FRAMES", 1440)), getattr(C, "EV", {})
    (f0, f1), (f50, f51) = (tuple(int(x) for x in getattr(C, "BEATS", {}).get(k, d)) for k, d in (("4B_XRAY_PAPER_PLUG", (651, 978)), ("5_BOOK8_DEAD_STOP", (979, 1194))))
    ap_frs = tuple(sorted(set([1, max(1, f0 - 1)] + list(range(f0, min(f1, f0 + 8) + 1)) + [(f0 + f1) // 2] + list(range(max(f0, f1 - 8), f1 + 1)) + [f50, f51, min(tf, f51 + 1), tf])))
    zl = float(getattr(C, "Z_LINE", 1.240))
    return {"tf": tf, "vis4": (f0, f1), "vis5": (f50, f51), "vis_all": (f0, f51), "f0": f0, "f1": f1, "f50": f50, "f51": f51, "ap_frs": ap_frs,
            "f_ent": int(ev.get("stack_entry", 654)), "f_plug": int(ev.get("plug_form", 840)), "f_xr1": int(ev.get("xray_end", 972)), "f_stop": int(ev.get("bullet_stop", 1098)),
            "z_line": zl, "z_base": float(getattr(C, "Z_STACK_BASE", 1.101)), "z_top": float(getattr(C, "Z_STACK_TOP", 1.379)), "lens_r": float(getattr(C, "XRAY_LENS_RAD", 0.038)),
            "cam_side": -1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0, "n_books": int(getattr(C, "N_BOOKS", 8)), "b_thk": float(getattr(C, "BOOK_THICK", 0.044)),
            "y_front": float(getattr(C, "Y_STACK_FRONT", 0.788)), "y_b8": float(getattr(C, "Y_BOOK8_FRONT", 1.096)), "y_stop": float(getattr(C, "Y_BULLET_STOP", 1.126)),
            "y_back": float(getattr(C, "Y_STACK_BACK", 1.140)), "bul_r": float(getattr(C, "BULLET_RAD", 0.00451)), "y0f": 1.089, "y1f": 1.160, "z0f": zl - 0.044, "z1f": zl + 0.046}
def _xw(C: Any, fr: float, g: dict[str, Any]) -> float: return 0.0 if (fr < g["f0"] or fr > g["f1"]) else (float(C.xray_weight_at(float(fr))) if hasattr(C, "xray_weight_at") else 1.0)
def _ap_scale(C: Any, fr: float, g: dict[str, Any]) -> float: return 0.44 + 0.56 * _xw(C, fr, g)
def _xw_node(nt: Any, C: Any, g: dict[str, Any]) -> Any: v = nt.nodes.new("ShaderNodeValue"); _kf_sock(v.outputs[0], [(fr, _xw(C, float(fr), g)) for fr in g["ap_frs"]], nt); return v.outputs[0]
def _b5_node(nt: Any, g: dict[str, Any]) -> Any: v = nt.nodes.new("ShaderNodeValue"); _kf_sock(v.outputs[0], [(1, 0.0), (g["f1"], 0.0), (g["f50"], 1.0), (g["f51"], 1.0), (min(g["tf"], g["f51"] + 1), 0.0)], nt, interp="CONSTANT"); return v.outputs[0]
def _bore_r(u: float, br: float) -> float: return br + 0.0010 + 0.0078 * (max(0.0, min(1.0, u)) ** 0.85)
def _radial_yz(nt: Any, lens_root: Any, C: Any, g: dict[str, Any]) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], [(fr, _ap_scale(C, float(fr), g)) for fr in g["ap_frs"]], nt); return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def _wire_clip_4b_5(nt: Any, surf: Any, out: Any, lens_root: Any, tex_ref: Any, r0: float, r1: float, C: Any, g: dict[str, Any], extra_a: Any = None, cull_bf: bool = False) -> None:
    m4, sep = _mr(nt, _radial_yz(nt, lens_root, C, g), r0, r1, 1.0, 0.0), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(_tex_vec(nt, tex_ref), sep.inputs["Vector"])
    my = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], g["y0f"] - 0.003, g["y0f"] - 0.0005, 0.0, 1.0), _mr(nt, sep.outputs["Y"], g["y1f"] - 0.0005, g["y1f"] + 0.002, 1.0, 0.0), True)
    mz = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Z"], g["z0f"] - 0.003, g["z0f"] - 0.0005, 0.0, 1.0), _mr(nt, sep.outputs["Z"], g["z1f"] - 0.0005, g["z1f"] + 0.002, 1.0, 0.0), True)
    m5, is5 = _mn(nt, "MULTIPLY", my, mz, True), _b5_node(nt, g)
    fac = _mn(nt, "ADD", _mn(nt, "MULTIPLY", m4, _mn(nt, "SUBTRACT", 1.0, is5, True), True), _mn(nt, "MULTIPLY", m5, is5, True), True)
    _wire_fade(nt, surf, out, _mn(nt, "MULTIPLY", fac, extra_a, True) if extra_a is not None else fac, cull_bf=cull_bf)
def _anim_ap(o: Any, C: Any, g: dict[str, Any]) -> None:
    for fr in g["ap_frs"]:
        if g["vis4"][0] <= fr <= g["vis4"][1]: s = _ap_scale(C, float(fr), g); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [g["vis4"]], total_frames=g["tf"])
def _build_newsprint_bsdf(nt: Any, bs: Any, vec_y: Any, vec_raw: Any, y_sock: Any, g: dict[str, Any], bow_fac: Any = None, fine_edges: bool = False) -> None:
    """Crisp fine stacked newsprint sheet striations (TexWave Y 360+740, ZERO coarse horizontal checkerboard) + yellow covers every 44mm."""
    _ = fine_edges; wv_p, wv_i, ns_g, ns_i, bmp = (nt.nodes.new(t) for t in ("ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump"))
    wv_p.wave_type, wv_p.bands_direction, wv_p.inputs["Scale"].default_value, wv_p.inputs["Distortion"].default_value, wv_p.inputs["Detail"].default_value = "BANDS", "Y", 360.0, 0.55, 5.0
    wv_i.wave_type, wv_i.bands_direction, wv_i.inputs["Scale"].default_value, wv_i.inputs["Distortion"].default_value, wv_i.inputs["Detail"].default_value = "BANDS", "Y", 740.0, 0.35, 4.0
    ns_g.inputs["Scale"].default_value, ns_g.inputs["Detail"].default_value, ns_g.inputs["Roughness"].default_value, ns_i.inputs["Scale"].default_value, ns_i.inputs["Detail"].default_value, ns_i.inputs["Roughness"].default_value = 95.0, 8.0, 0.68, 340.0, 8.0, 0.70
    mp_a = nt.nodes.new("ShaderNodeMapping"); mp_a.inputs["Scale"].default_value = (0.4, 1.0, 0.08); nt.links.new(vec_y, mp_a.inputs["Vector"])
    for v_s, nd in ((vec_y, wv_p), (vec_y, wv_i), (vec_raw, ns_g), (mp_a.outputs["Vector"], ns_i)): nt.links.new(v_s, nd.inputs["Vector"])
    sheets = _mn(nt, "ADD", _mn(nt, "MULTIPLY", wv_p.outputs["Fac"], 0.68, True), _mn(nt, "MULTIPLY", wv_i.outputs["Fac"], 0.32, True), True)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.38, 0.00032; nt.links.new(_mn(nt, "MULTIPLY", sheets, _mr(nt, ns_i.outputs["Fac"], 0.15, 0.85, 0.55, 1.0), True), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    dy_b = _mn(nt, "SUBTRACT", y_sock, g["y_front"]); sec_y, ping = _mr(nt, _mn(nt, "MODULO", dy_b, g["b_thk"]), 0.015, 0.020, 0.0, 1.0), _mn(nt, "PINGPONG", dy_b, 0.5 * g["b_thk"])
    cov_m, seam_m, fiber_m = _mr(nt, ping, 0.0, 0.0019, 1.0, 0.0), _mr(nt, ping, 0.0, 0.00045, 1.0, 0.0), _mn(nt, "MULTIPLY", _mr(nt, wv_i.outputs["Fac"], 0.25, 0.78, 0.0, 1.0), _mr(nt, ns_i.outputs["Fac"], 0.28, 0.74, 0.0, 0.30), True)
    pg_ink = _mix_c(nt, fiber_m, _mix_c(nt, _mr(nt, sheets, 0.12, 0.88, 0.0, 1.0), (0.19, 0.15, 0.095, 1.0), _mix_c(nt, sec_y, (0.50, 0.45, 0.35, 1.0), (0.54, 0.44, 0.24, 1.0))), (0.14, 0.115, 0.078, 1.0))
    if bow_fac is not None: pg_ink = _mix_c(nt, _mn(nt, "MULTIPLY", bow_fac, 0.42, True), pg_ink, (0.14, 0.10, 0.055, 1.0))
    cov_col = _mix_c(nt, seam_m, _mix_c(nt, ns_g.outputs["Fac"], (0.60, 0.36, 0.024, 1.0), (0.74, 0.48, 0.038, 1.0)), (0.12, 0.08, 0.028, 1.0))
    nt.links.new(_mix_c(nt, cov_m, pg_ink, cov_col), bs.inputs["Base Color"]); nt.links.new(_mix_c(nt, cov_m, _mr(nt, ns_g.outputs["Fac"], 0.2, 0.8, 0.86, 0.96), (0.48, 0.48, 0.48, 1.0)), bs.inputs["Roughness"])
    _set_bsdf(bs, Metallic=0.0, **{"Sheen Weight": 0.26, "Subsurface Weight": 0.04, "Coat Weight": 0.03})

def _build_portal_and_lights(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """72-seg titanium bezel, zero-crescent Fresnel-edge glass, aged outer facade, 4-sided Beat 5 bezel/housing & micro-lights."""
    cs, lr, tf, vis4, vis5, vis_all, ns_r = g["cam_side"], g["lens_r"], g["tf"], g["vis4"], g["vis5"], g["vis_all"], 72
    x_fac, x_bez, x_gl = cs * 0.020, cs * 0.021, cs * 0.022
    def _ti_mat(name: str, sc: tuple[float, float, float], rgb: tuple[float, ...], rgh: float, fade: bool) -> bpy.types.Material:
        m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 180.0, 6.0, 0.08, 0.00025
        nt.links.new(_tex_vec(nt, tex_ref, sc), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        _set_bsdf(bs, **{"Base Color": rgb, "Metallic": 0.96, "Roughness": rgh, "Anisotropic": 0.56}); _wire_fade(nt, bs.outputs["BSDF"], out, _xw_node(nt, C, g) if fade else None); return m
    m_bz, m_fr = _ti_mat("Mat_P14_XRay_TitaniumBezel", (12.0, 12.0, 48.0), (0.085, 0.095, 0.110, 1.0), 0.20, True), _ti_mat("Mat_P14_Book8_CutawayBezel", (12.0, 48.0, 12.0), (0.10, 0.11, 0.13, 1.0), 0.21, False)
    m_rm, nt_r, out_r = _new_mat("Mat_P14_XRay_OpticRim"); em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), _xw_node(nt_r, C, g)
    lw_r.inputs["Blend"].default_value = 0.42; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.90, 0.58, 0.14, 1.0), (1.00, 0.88, 0.64, 1.0)), em_r.inputs["Color"]); nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 0.7, 1.6), xw_r), em_r.inputs["Strength"]); _wire_fade(nt_r, em_r.outputs["Emission"], out_r, xw_r)
    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = _finish_mesh(name, bm, [mat], col, lens_root); _anim_ap(o, C, g); return o
    bz_o = _torus("Hero_P14_XRay_TitaniumBezel", m_bz, ((0.0008, 0.0018), (0.0018, 0.0032), (0.0040, 0.0032), (0.0046, 0.0014), (0.0046, -0.0040), (0.0008, -0.0040)))
    rm_o = _torus("Hero_P14_XRay_OpticRim", m_rm, ((-0.0007, 0.0006), (-0.0002, 0.0016), (0.0008, 0.0016), (0.0012, 0.0004), (0.0012, -0.0010), (-0.0007, -0.0010))); rm_o.visible_glossy = rm_o.visible_diffuse = False
    # Pure low-reflectance Fresnel-edge optical glass (center 84% 100% transparent -> ZERO dark crescent artifact!)
    m_gl, nt_g, out_g = _new_mat("Mat_P14_XRay_OpticalGlass"); tr_g, gl_g, lw_g, mx_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader"))
    tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.90, 0.95, 1.00, 1.0), 0.08, 0.06
    edge_r = _mn(nt_g, "POWER", _mr(nt_g, _radial_yz(nt_g, lens_root, C, g), lr * 0.84, lr * 0.995, 0.0, 1.0), 2.2, True)
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "MULTIPLY", edge_r, _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.02, 0.075), True), _xw_node(nt_g, C, g), True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, None, cull_bf=True)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((x_gl + cs * 0.00025, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((x_gl + cs * 0.00025 * (1.0 - u * u), lr * u * math.cos(a), lr * u * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)] for u in (0.25, 0.55, 0.82, 0.995)]
    for i in range(ns_r): t = (vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r]); bm_g.faces.new(tuple(reversed(t)) if cs < 0 else t).smooth = True
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r): q = (rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r]); bm_g.faces.new(tuple(reversed(q)) if cs < 0 else q).smooth = True
    gl_o = _finish_mesh("Hero_P14_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root); _anim_ap(gl_o, C, g)
    m_fa, nt_f, out_f = _new_mat("Mat_P14_XRay_OuterFacade"); bs_f, sep_f = nt_f.nodes.new("ShaderNodeBsdfPrincipled"), nt_f.nodes.new("ShaderNodeSeparateXYZ")
    tv_f = _tex_vec(nt_f, tex_ref); nt_f.links.new(tv_f, sep_f.inputs["Vector"]); _build_newsprint_bsdf(nt_f, bs_f, tv_f, _tex_vec(nt_f, tex_ref, (22.0, 120.0, 22.0)), sep_f.outputs["Y"], g)
    _wire_fade(nt_f, bs_f.outputs["BSDF"], out_f, _mr(nt_f, _radial_yz(nt_f, lens_root, C, g), lr - 0.0004, lr + 0.0009, 0.0, 1.0), cull_bf=True)
    bm_f = bmesh.new(); qv = (bm_f.verts.new((x_fac, g["y_front"], g["z_base"])), bm_f.verts.new((x_fac, g["y_back"], g["z_base"])), bm_f.verts.new((x_fac, g["y_back"], g["z_top"])), bm_f.verts.new((x_fac, g["y_front"], g["z_top"])))
    bm_f.faces.new(tuple(reversed(qv)) if cs < 0 else qv).smooth = False; fac_o = _finish_mesh("Hero_P14_XRay_OuterFacade", bm_f, [m_fa], col, stack_root, smooth=False); SA.keyframe_visibility(fac_o, [vis4], total_frames=tf)
    # Beat 5 Closed 4-Sided Brushed-Titanium Beveled Bezel + Champagne Inner Lip + Solid Surrounding Book #7/#8 Housing
    m_fl, nt_fl, out_fl = _new_mat("Mat_P14_Book8_BezelLip"); bs_fl = nt_fl.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs_fl, **{"Base Color": (0.88, 0.62, 0.18, 1.0), "Metallic": 0.92, "Roughness": 0.24, "Emission Color": (0.95, 0.68, 0.24, 1.0), "Emission Strength": 0.35}); _wire_fade(nt_fl, bs_fl.outputs["BSDF"], out_fl, None)
    y0f, y1f, z0f, z1f, fw, lw = g["y0f"], g["y1f"], g["z0f"], g["z1f"], 0.0040, 0.0010; bm_fr = bmesh.new()
    _add_miter_frame(bm_fr, -0.006, cs * 0.015, y0f, y1f, z0f, z1f, y0f - fw, y1f + fw, z0f - fw, z1f + fw, mi=0)
    _add_miter_frame(bm_fr, cs * 0.008, cs * 0.0158, y0f + lw, y1f - lw, z0f + lw, z1f - lw, y0f, y1f, z0f, z1f, mi=1)
    bmesh.ops.bevel(bm_fr, geom=list(bm_fr.edges), offset=0.00055, segments=2, affect="EDGES", clamp_overlap=True)
    fr_o = _finish_mesh("Hero_P14_Book8_CutawayFrame", bm_fr, [m_fr, m_fl], col, stack_root, smooth=True); SA.keyframe_visibility(fr_o, [vis5], total_frames=tf)
    m_hs, nt_h, out_h = _new_mat("Mat_P14_Book8_MacroHousing"); bs_h, sep_h = nt_h.nodes.new("ShaderNodeBsdfPrincipled"), nt_h.nodes.new("ShaderNodeSeparateXYZ")
    tv_h = _tex_vec(nt_h, tex_ref); nt_h.links.new(tv_h, sep_h.inputs["Vector"]); _build_newsprint_bsdf(nt_h, bs_h, tv_h, _tex_vec(nt_h, tex_ref, (22.0, 120.0, 22.0)), sep_h.outputs["Y"], g, fine_edges=True); _wire_fade(nt_h, bs_h.outputs["BSDF"], out_h, None)
    bm_h = bmesh.new()
    for a0, a1, b0, b1 in ((g["y_front"] + 4 * g["b_thk"], y0f + 0.0012, g["z_base"], g["z_top"]), (y0f, g["y_back"], z1f - 0.0012, g["z_top"]), (y0f, g["y_back"], g["z_base"], z0f + 0.0012)): _add_box(bm_h, -0.072, cs * 0.013, a0, a1, b0, b1, mi=0)
    bmesh.ops.bevel(bm_h, geom=list(bm_h.edges), offset=0.0005, segments=2, affect="EDGES", clamp_overlap=True)
    hs_o = _finish_mesh("Hero_P14_Book8_MacroHousing", bm_h, [m_hs], col, stack_root, smooth=True); SA.keyframe_visibility(hs_o, [vis5], total_frames=tf)
    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, p4, p5, lsz, lspr in (("L_P14_XRayMicroKey", (cs * 0.22, -0.14, 0.22), (0.98, 0.97, 0.94), 1.35, 1.65, 0.090, 76.0), ("L_P14_XRayMicroRim", (cs * 0.15, 0.16, -0.15), (1.00, 0.82, 0.56), 0.72, 0.98, 0.082, 82.0)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(lspr)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_transmission, lo.visible_glossy, lo.visible_diffuse = lens_root, Vector(lloc), False, False, True, True
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in g["ap_frs"]: ld.energy = (p5 if g["f50"] <= fr <= g["f51"] else p4 * _xw(C, float(fr), g)); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis_all], total_frames=tf); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "outer_facade": fac_o, "book8_cutaway_frame": fr_o, "book8_macro_housing": hs_o, "micro_lights": lights}

def _build_paper_cross_section(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any], b_frs: list[int]) -> dict[str, Any]:
    """Seamless zero-rectangle bowed newsprint cross-section (X=0) + physical Book #8 rear bulge & 2mm yellow back cover."""
    tf, vis_all, vis5, zl, zb, zt = g["tf"], g["vis_all"], g["vis5"], g["z_line"], g["z_base"], g["z_top"]
    r_c0, r_c1, yf, yb, yst, br = g["lens_r"] + 0.0020, g["lens_r"] + 0.0040, g["y_front"], g["y_back"], g["y_stop"], g["bul_r"]
    m_pg, nt, out = _new_mat("Mat_P14_XRay_NewsprintStrata"); bs, sep_e, sep_l, cb_b = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ"))
    tv_e = _tex_vec(nt, tex_ref); nt.links.new(tv_e, sep_e.inputs["Vector"]); nt.links.new(_tex_vec(nt, lens_root), sep_l.inputs["Vector"])
    gp = nt.nodes.new("ShaderNodeValue"); _kf_sock(gp.outputs[0], [(fr, max(0.18, float(C.paper_plug_growth_at(float(fr))))) for fr in b_frs], nt)
    z_abs = _mn(nt, "ABSOLUTE", sep_l.outputs["Z"]); gz = _mn(nt, "POWER", _mr(nt, z_abs, 0.0, 0.026, 1.0, 0.0), 2.0, True)
    gy = _mn(nt, "MULTIPLY", _mr(nt, sep_l.outputs["Y"], -0.004, 0.004, 0.0, 1.0), _mr(nt, sep_l.outputs["Y"], 0.002, 0.032, 1.0, 0.0), True)
    bow_f = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", gz, gy, True), gp.outputs[0], True); y_bow = _mn(nt, "SUBTRACT", sep_e.outputs["Y"], _mn(nt, "MULTIPLY", bow_f, 0.0115))
    nt.links.new(sep_e.outputs["X"], cb_b.inputs["X"]); nt.links.new(y_bow, cb_b.inputs["Y"]); nt.links.new(sep_e.outputs["Z"], cb_b.inputs["Z"])
    _build_newsprint_bsdf(nt, bs, cb_b.outputs["Vector"], _tex_vec(nt, tex_ref, (22.0, 120.0, 22.0)), y_bow, g, bow_fac=bow_f)
    # Smooth curved organic cavity cutout (ZERO rectangular box edge! Dome tucked cleanly inside blunt plug!)
    ns_ed = nt.nodes.new("ShaderNodeTexNoise"); ns_ed.inputs["Scale"].default_value, ns_ed.inputs["Detail"].default_value = 95.0, 5.0; nt.links.new(tv_e, ns_ed.inputs["Vector"])
    u_stk = _mr(nt, sep_e.outputs["Y"], yf, yst, 0.0, 1.0, smooth=False)
    r_eff = _mn(nt, "ADD", _mn(nt, "ADD", br + 0.0010, _mn(nt, "MULTIPLY", _mn(nt, "POWER", _mn(nt, "MAXIMUM", u_stk, 1e-5), 0.85, True), 0.0078)), _mr(nt, ns_ed.outputs["Fac"], 0.0, 1.0, -0.00055, 0.00055, smooth=False))
    d_cav = _mn(nt, "SQRT", _mn(nt, "ADD", _mn(nt, "POWER", _mn(nt, "DIVIDE", z_abs, _mn(nt, "MAXIMUM", r_eff, 0.002)), 2.0), _mn(nt, "POWER", _mn(nt, "DIVIDE", _mn(nt, "MAXIMUM", sep_l.outputs["Y"], 0.0), 0.0034), 2.0)))
    _wire_clip_4b_5(nt, bs.outputs["BSDF"], out, lens_root, tex_ref, r_c0, r_c1, C, g, extra_a=_mr(nt, d_cav, 0.96, 1.04, 0.0, 1.0), cull_bf=True)
    bm, ny_x, nz_x = bmesh.new(), 96, 44; ys_g = [SA.lerp(yf, yb - 0.0020, (i / float(ny_x)) ** 0.72) for i in range(ny_x + 1)]
    gr_x = [[bm.verts.new((0.0, ys_g[iy], SA.lerp(zb, zt, iz / float(nz_x)))) for iz in range(nz_x + 1)] for iy in range(ny_x + 1)]
    for iy in range(ny_x):
        for iz in range(nz_x): bm.faces.new((gr_x[iy][iz], gr_x[iy + 1][iz], gr_x[iy + 1][iz + 1], gr_x[iy][iz + 1])).smooth = True
    xsec_o = _finish_mesh("Hero_P14_XRay_PaperCrossSection", bm, [m_pg], col, stack_root, smooth=True, recalc=False)
    xsec_o.shape_key_add(name="Basis", from_mix=False); sk_x = xsec_o.shape_key_add(name="RearBulge", from_mix=False)
    for idx, v in enumerate(xsec_o.data.vertices): sk_x.data[idx].co = Vector((v.co.x, v.co.y + 0.0062 * SA.smoothstep(yst - 0.004, yb - 0.0020, v.co.y) * math.exp(-((v.co.z - zl) / 0.023) ** 2), v.co.z))
    bulge_frs = sorted(set([vis_all[0], vis5[0], 1018, 1020] + list(range(1024, g["f_stop"] + 4, 4)) + [g["f_stop"], vis5[1]]))
    for fr in bulge_frs: sk_x.value = float(C.book8_bulge_at(float(fr))) if hasattr(C, "book8_bulge_at") else SA.smoothstep(1020.0, float(g["f_stop"]), float(fr)); sk_x.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(xsec_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(xsec_o, [vis_all], total_frames=tf)
    m_cv, nt_c, out_c = _new_mat("Mat_P14_Book8_RearYellowCover"); bs_c, ns_c, bmp_c = nt_c.nodes.new("ShaderNodeBsdfPrincipled"), nt_c.nodes.new("ShaderNodeTexNoise"), nt_c.nodes.new("ShaderNodeBump")
    ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, bmp_c.inputs["Strength"].default_value, bmp_c.inputs["Distance"].default_value = 42.0, 7.0, 0.16, 0.0003
    nt_c.links.new(_tex_vec(nt_c, tex_ref, (24.0, 24.0, 24.0)), ns_c.inputs["Vector"]); nt_c.links.new(ns_c.outputs["Fac"], bmp_c.inputs["Height"]); nt_c.links.new(bmp_c.outputs["Normal"], bs_c.inputs["Normal"])
    nt_c.links.new(_mix_c(nt_c, ns_c.outputs["Fac"], (0.64, 0.38, 0.024, 1.0), (0.82, 0.56, 0.048, 1.0)), bs_c.inputs["Base Color"])
    _set_bsdf(bs_c, Metallic=0.0, Roughness=0.44, **{"Coat Weight": 0.16, "Sheen Weight": 0.16}); _wire_fade(nt_c, bs_c.outputs["BSDF"], out_c, None)
    bm_c, nx_c, nz_c, z_ca, z_cb, x_ca, x_cb, y_ca, y_cb = bmesh.new(), 14, 34, g["z0f"] - 0.002, g["z1f"] + 0.002, -0.044, 0.0006, yb - 0.0020, yb
    g0 = [[bm_c.verts.new((SA.lerp(x_ca, x_cb, ix / nx_c), y_ca, SA.lerp(z_ca, z_cb, iz / nz_c))) for iz in range(nz_c + 1)] for ix in range(nx_c + 1)]
    g1 = [[bm_c.verts.new((SA.lerp(x_ca, x_cb, ix / nx_c), y_cb, SA.lerp(z_ca, z_cb, iz / nz_c))) for iz in range(nz_c + 1)] for ix in range(nx_c + 1)]
    for ix in range(nx_c):
        for iz in range(nz_c):
            bm_c.faces.new((g0[ix][iz], g0[ix][iz + 1], g0[ix + 1][iz + 1], g0[ix + 1][iz])).smooth = True
            bm_c.faces.new((g1[ix][iz], g1[ix + 1][iz], g1[ix + 1][iz + 1], g1[ix][iz + 1])).smooth = True
    for iz in range(nz_c): bm_c.faces.new((g0[nx_c][iz], g0[nx_c][iz + 1], g1[nx_c][iz + 1], g1[nx_c][iz])).smooth = True
    cush_o = _finish_mesh("Hero_P14_Book8_RearCushion", bm_c, [m_cv], col, stack_root, smooth=True)
    cush_o.shape_key_add(name="Basis", from_mix=False); sk_b = cush_o.shape_key_add(name="RearBulge", from_mix=False)
    for idx, v in enumerate(cush_o.data.vertices): sk_b.data[idx].co = Vector((v.co.x, v.co.y + 0.0064 * math.exp(-((v.co.z - zl) / 0.023) ** 2 - (min(0.0, v.co.x) / 0.032) ** 2), v.co.z))
    for fr in bulge_frs: sk_b.value = float(C.book8_bulge_at(float(fr))) if hasattr(C, "book8_bulge_at") else SA.smoothstep(1020.0, float(g["f_stop"]), float(fr)); sk_b.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(cush_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cush_o, [vis5], total_frames=tf)
    return {"cross_section": xsec_o, "book8_rear_cushion": cush_o}

def _build_plug_bore_and_fibers(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any], b_frs: list[int]) -> dict[str, Any]:
    """56-seg smooth concave bore tunnel, dense compacted white-grey fibrous plug, organic curled tufts & irregular paper shreds."""
    tf, vis_all, zl, yf, yst, br, r_c0, r_c1 = g["tf"], g["vis_all"], g["z_line"], g["y_front"], g["y_stop"], g["bul_r"], g["lens_r"] + 0.0018, g["lens_r"] + 0.0038
    m_br, nt_b, out_b = _new_mat("Mat_P14_XRay_ShearedPaperBore")
    bs_b, sep_b, wv_b, ns_b, bmp_b = (nt_b.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeBump"))
    tv_b = _tex_vec(nt_b, tex_ref); nt_b.links.new(tv_b, sep_b.inputs["Vector"]); nt_b.links.new(tv_b, wv_b.inputs["Vector"]); nt_b.links.new(_tex_vec(nt_b, tex_ref, (16.0, 56.0, 56.0)), ns_b.inputs["Vector"])
    wv_b.wave_type, wv_b.bands_direction, wv_b.inputs["Scale"].default_value, wv_b.inputs["Distortion"].default_value, wv_b.inputs["Detail"].default_value = "BANDS", "Y", 220.0, 1.4, 4.0
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, bmp_b.inputs["Strength"].default_value, bmp_b.inputs["Distance"].default_value = 68.0, 8.0, 0.38, 0.0006
    nt_b.links.new(_mn(nt_b, "MULTIPLY", wv_b.outputs["Fac"], ns_b.outputs["Fac"], True), bmp_b.inputs["Height"]); nt_b.links.new(bmp_b.outputs["Normal"], bs_b.inputs["Normal"])
    by_val = nt_b.nodes.new("ShaderNodeValue"); _kf_sock(by_val.outputs[0], [(fr, float(C.bullet_pos_at(float(fr))[1])) for fr in b_frs], nt_b); dy_l = _mn(nt_b, "SUBTRACT", by_val.outputs[0], sep_b.outputs["Y"])
    base_b = _mix_c(nt_b, _mn(nt_b, "MULTIPLY", wv_b.outputs["Fac"], ns_b.outputs["Fac"], True), (0.11, 0.085, 0.048, 1.0), (0.31, 0.24, 0.135, 1.0))
    nt_b.links.new(_mix_c(nt_b, _mr(nt_b, sep_b.outputs["X"], -0.0135, -0.0005, 0.52, 1.0), (0.06, 0.045, 0.025, 1.0), base_b), bs_b.inputs["Base Color"])
    scorch = _mn(nt_b, "MULTIPLY", _mr(nt_b, dy_l, 0.0, 0.0045, 1.0, 0.0), _mr(nt_b, dy_l, -0.001, 0.0008, 0.0, 1.0), True)
    _set_bsdf(bs_b, Metallic=0.0, Roughness=0.92, **{"Emission Color": (0.82, 0.34, 0.04, 1.0)}); nt_b.links.new(_mn(nt_b, "MULTIPLY", scorch, 0.75), bs_b.inputs["Emission Strength"])
    _wire_clip_4b_5(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, tex_ref, r_c0, r_c1, C, g, extra_a=_mr(nt_b, dy_l, -0.0024, 0.0008, 0.0, 1.0))
    bm_b, ny_b, nu_b = bmesh.new(), 84, 56
    rgs_b = [[bm_b.verts.new((-0.0002 - rr * math.cos(ang), SA.lerp(yf, yst + 0.0025, u), zl + rr * math.sin(ang))) for iu in range(nu_b + 1) for ang in (SA.lerp(-0.5 * math.pi, 0.5 * math.pi, iu / float(nu_b)),) for rr in (_bore_r(u, br) + 0.00018 * math.sin(15.0 * u + 5.0 * ang),)] for iy in range(ny_b + 1) for u in (iy / float(ny_b),)]
    for iy in range(ny_b):
        for iu in range(nu_b): bm_b.faces.new((rgs_b[iy][iu], rgs_b[iy + 1][iu], rgs_b[iy + 1][iu + 1], rgs_b[iy][iu + 1])).smooth = True
    bm_b.normal_update()
    for f in bm_b.faces:
        if f.normal.x < 0.0: f.normal_flip()
    bore_o = _finish_mesh("Hero_P14_XRay_BoreTunnel", bm_b, [m_br], col, stack_root, smooth=True, recalc=False); SA.keyframe_visibility(bore_o, [vis_all], total_frames=tf)

    m_pl, nt_p, out_p = _new_mat("Mat_P14_Hero_PaperPlug"); bs_p, wv_p, ns_p, ns_f, ao_p, bmp_p, sep_p = (nt_p.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeAmbientOcclusion", "ShaderNodeBump", "ShaderNodeSeparateXYZ"))
    tv_p = _tex_vec(nt_p, lens_root); nt_p.links.new(tv_p, wv_p.inputs["Vector"]); nt_p.links.new(tv_p, sep_p.inputs["Vector"]); nt_p.links.new(_tex_vec(nt_p, lens_root, (68.0, 115.0, 68.0)), ns_p.inputs["Vector"]); nt_p.links.new(_tex_vec(nt_p, lens_root, (90.0, 160.0, 90.0)), ns_f.inputs["Vector"])
    wv_p.wave_type, wv_p.bands_direction, wv_p.inputs["Scale"].default_value, wv_p.inputs["Distortion"].default_value, wv_p.inputs["Detail"].default_value = "BANDS", "Y", 170.0, 4.6, 7.0
    ns_p.inputs["Scale"].default_value, ns_p.inputs["Detail"].default_value, ns_p.inputs["Roughness"].default_value, ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 42.0, 10.0, 0.78, 140.0, 12.0, 0.84
    bmp_p.inputs["Strength"].default_value, bmp_p.inputs["Distance"].default_value, ao_p.only_local, ao_p.inputs["Distance"].default_value = 0.68, 0.0011, True, 0.0045
    nt_p.links.new(_mn(nt_p, "ADD", _mn(nt_p, "MULTIPLY", wv_p.outputs["Fac"], ns_p.outputs["Fac"], True), _mn(nt_p, "MULTIPLY", ns_f.outputs["Fac"], 0.45, True), True), bmp_p.inputs["Height"]); nt_p.links.new(bmp_p.outputs["Normal"], bs_p.inputs["Normal"])
    ao_pl = _mix_c(nt_p, _mr(nt_p, ao_p.outputs["AO"], 0.15, 0.92, 0.0, 1.0), (0.28, 0.23, 0.15, 1.0), _mix_c(nt_p, wv_p.outputs["Fac"], (0.48, 0.41, 0.28, 1.0), (0.68, 0.60, 0.44, 1.0)))
    char_m = _mn(nt_p, "MULTIPLY", _mr(nt_p, sep_p.outputs["Y"], 0.0022, 0.0060, 0.0, 0.78), _mr(nt_p, ns_p.outputs["Fac"], 0.18, 0.85, 0.35, 1.0), True)
    nt_p.links.new(_mix_c(nt_p, char_m, ao_pl, (0.22, 0.18, 0.14, 1.0)), bs_p.inputs["Base Color"])
    nt_p.links.new(_mr(nt_p, ns_f.outputs["Fac"], 0.15, 0.85, 0.88, 0.98), bs_p.inputs["Roughness"]); _set_bsdf(bs_p, Metallic=0.0, **{"Sheen Weight": 0.58, "Subsurface Weight": 0.04}); _wire_fade(nt_p, bs_p.outputs["BSDF"], out_p, None)
    n_ax, n_th = 26, 48
    def _plug_verts(r_max: float, y_fl: float, y_rl: float) -> list[Vector]:
        return [Vector((rr * math.cos(th), SA.lerp(y_rl, y_fl, u) + 0.00065 * (math.cos(4.0 * th) + 0.5 * math.sin(7.0 * th)) * (u ** 1.5), rr * math.sin(th)))
                for ia in range(n_ax + 1) for u in (ia / float(n_ax),) for prof in ((max(0.0, math.sin(min(1.0, u * 1.15) * 0.5 * math.pi)) ** 0.42) * (1.0 - 0.18 * (u ** 4.5)),)
                for base_r in (SA.lerp(br * 0.96, r_max, prof) * (1.0 + 0.045 * math.sin(u * math.pi * 13.0)),)
                for it in range(n_th) for th in (2.0 * math.pi * it / float(n_th),)
                for rr in (base_r * ((1.0 + 0.08 * math.sin(3.0 * th + 2.2 * u) + 0.06 * math.cos(6.0 * th - 3.5 * u) + 0.04 * math.sin(11.0 * th + 5.0 * u) + 0.03 * (_h01(ia, it) - 0.5)) if ia < n_ax else 0.0),)]
    bm_pl = bmesh.new(); p_vs = [bm_pl.verts.new(p) for p in _plug_verts(0.0058, 0.0040, -0.0004)]
    for ia in range(n_ax):
        for it in range(n_th): bm_pl.faces.new((p_vs[ia * n_th + it], p_vs[ia * n_th + (it + 1) % n_th], p_vs[(ia + 1) * n_th + (it + 1) % n_th], p_vs[(ia + 1) * n_th + it])).smooth = True
    plug_o = _finish_mesh("Hero_P14_PaperPlug_Core", bm_pl, [m_pl], col, lens_root, smooth=True)
    plug_o.shape_key_add(name="Basis", from_mix=False); sk_pl = plug_o.shape_key_add(name="BluntPaperCone", from_mix=False)
    for idx, co in enumerate(_plug_verts(0.0122, 0.0062, -0.0032)): sk_pl.data[idx].co = co
    bm_fg, n_tf, n_ts = bmesh.new(), 34, 6
    for k in range(n_tf):
        th, r_st, r_end, y_st, y_ln, wd, tw = 2.0 * math.pi * (k + 0.55 * _h01(k, 17)) / float(n_tf), 0.0072 + 0.0032 * _h01(k, 18), 0.0108 + 0.0020 * _h01(k, 19), 0.0014 + 0.0024 * _h01(k, 20), 0.0042 + 0.0046 * _h01(k, 21), 0.00038 + 0.00048 * _h01(k, 22), 0.65 * (_h01(k, 23) - 0.5)
        rows = [(bm_fg.verts.new(((rr + dr_e) * math.cos(ang - da), yy + 0.00025 * _h01(k, 40 + s), (rr + dr_e) * math.sin(ang - da))), bm_fg.verts.new(((rr - dr_e) * math.cos(ang + da), yy, (rr - dr_e) * math.sin(ang + da))))
                for s in range(n_ts + 1) for v in (s / float(n_ts),) for ang in (th + tw * v,) for rr in (SA.lerp(r_st, r_end, math.sin(0.5 * math.pi * v)) + 0.0005 * math.sin(math.pi * v * 2.0) * (_h01(k, 29) - 0.3),)
                for dr_e in (0.00042 * (_h01(k, 24 + s) - 0.5),) for yy in (y_st - y_ln * (v ** 1.15),) for da in ((wd * (1.0 - 0.90 * (v ** 1.2))) / max(rr, 0.004),)]
        for s in range(n_ts): bm_fg.faces.new((rows[s][0], rows[s][1], rows[s + 1][1], rows[s + 1][0])).smooth = True
    fringe_o = _finish_mesh("Hero_P14_PaperPlug_Fringe", bm_fg, [m_pl], col, plug_o, smooth=True)
    spin_ang, prev_fr = 0.0, vis_all[0]
    for fr in b_frs:
        ff = float(fr); g_raw = float(C.paper_plug_growth_at(ff)) if hasattr(C, "paper_plug_growth_at") else SA.smoothstep(float(g["f_ent"]), float(g["f_stop"]), ff)
        sk_v = max(0.0, min(1.0, 0.32 * g_raw + 0.68 * (g_raw * (0.52 + 0.48 * SA.smoothstep(float(g["f_plug"]) - 35.0, float(g["f_stop"]), ff)))))
        sc_p = 0.001 if ff < float(g["f_ent"]) else SA.lerp(0.96, 1.0, SA.smoothstep(float(g["f_ent"]), float(g["f_ent"] + 12), ff))
        spin_ang += 0.14 * (1.0 - SA.smoothstep(float(g["f_ent"]), float(g["f_stop"]), ff)) * max(0.0, ff - float(prev_fr)); prev_fr = fr
        sk_pl.value = sk_v; sk_pl.keyframe_insert("value", frame=fr); plug_o.scale, plug_o.rotation_euler = Vector((sc_p, sc_p, sc_p)), Euler((0.0, spin_ang, 0.0), "XYZ")
        plug_o.keyframe_insert("scale", frame=fr); plug_o.keyframe_insert("rotation_euler", frame=fr); f_sc = max(0.001, sk_v); fringe_o.scale = Vector((f_sc, f_sc, f_sc)); fringe_o.keyframe_insert("scale", frame=fr)
    for tgt in (plug_o, plug_o.data.shape_keys, fringe_o): SA.set_fcurve_interp(tgt, "BEZIER", handle_type="AUTO_CLAMPED")
    for o in (plug_o, fringe_o): SA.keyframe_visibility(o, [vis_all], total_frames=tf)

    # Organic irregular fibrous shredded paper strands along upper/lower torn bore lips (ZERO zig-zags, ZERO ahead-of-bullet!)
    m_fb, nt_fb, out_fb = _new_mat("Mat_P14_XRay_PaperFiber"); bs_fb, ns_fb, bmp_fb, sep_fb = (nt_fb.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeSeparateXYZ"))
    nt_fb.links.new(_tex_vec(nt_fb, tex_ref), sep_fb.inputs["Vector"]); ns_fb.inputs["Scale"].default_value, ns_fb.inputs["Detail"].default_value, ns_fb.inputs["Roughness"].default_value = 125.0, 10.0, 0.80; nt_fb.links.new(_tex_vec(nt_fb, tex_ref, (48.0, 48.0, 48.0)), ns_fb.inputs["Vector"])
    bmp_fb.inputs["Strength"].default_value, bmp_fb.inputs["Distance"].default_value = 0.55, 0.00065; nt_fb.links.new(ns_fb.outputs["Fac"], bmp_fb.inputs["Height"]); nt_fb.links.new(bmp_fb.outputs["Normal"], bs_fb.inputs["Normal"])
    by_fb = nt_fb.nodes.new("ShaderNodeValue"); _kf_sock(by_fb.outputs[0], [(fr, float(C.bullet_pos_at(float(fr))[1])) for fr in b_frs], nt_fb); dy_fb = _mn(nt_fb, "SUBTRACT", by_fb.outputs[0], sep_fb.outputs["Y"])
    fb_col = _mix_c(nt_fb, ns_fb.outputs["Fac"], (0.44, 0.37, 0.25, 1.0), (0.68, 0.60, 0.44, 1.0))
    nt_fb.links.new(_mix_c(nt_fb, _mr(nt_fb, dy_fb, 0.0, 0.0055, 0.52, 0.0), fb_col, (0.22, 0.18, 0.14, 1.0)), bs_fb.inputs["Base Color"])
    nt_fb.links.new(_mr(nt_fb, ns_fb.outputs["Fac"], 0.18, 0.82, 0.87, 0.97), bs_fb.inputs["Roughness"]); _set_bsdf(bs_fb, Metallic=0.0, **{"Sheen Weight": 0.52})
    _wire_clip_4b_5(nt_fb, bs_fb.outputs["BSDF"], out_fb, lens_root, tex_ref, r_c0, r_c1, C, g, extra_a=_mr(nt_fb, dy_fb, -0.001, 0.003, 0.0, 1.0))
    bm_t, n_str, n_sg = bmesh.new(), 52, 5
    for k in range(n_str):
        u_s = (k + 0.35 + 0.60 * _h01(k, 31)) / float(n_str); py, rb, sgn = SA.lerp(yf + 0.001, yst - 0.002, u_s), _bore_r(u_s, br), (1.0 if k % 2 == 0 else -1.0)
        ang0, ln, wd, crl = sgn * (0.30 * math.pi + 0.19 * math.pi * _h01(k, 32)), 0.0035 + 0.0068 * _h01(k, 33), 0.00035 + 0.00075 * _h01(k, 34), 0.5 + 1.4 * _h01(k, 35)
        rows = [(bm_t.verts.new((xx, yy, zz - hw)), bm_t.verts.new((xx + 0.0004 * hw / max(wd, 1e-4), yy + 0.0003 * v, zz + hw)))
                for j in range(n_sg + 1) for v in (j / float(n_sg),) for rr in (rb - 0.0010 * v + 0.0016 * math.sin(math.pi * v) * _h01(k, 36),)
                for xx in (-0.0004 - rr * math.cos(ang0) + 0.0018 * (v ** 1.3) * _h01(k, 37),) for yy in (py + ln * v * (0.45 + 0.55 * math.cos(crl * v)),)
                for zz in (zl + rr * math.sin(ang0) - sgn * 0.0018 * (v ** 1.5) * math.sin(crl * v),) for hw in (wd * (1.0 - 0.78 * (v ** 1.2)),)]
        for j in range(n_sg): bm_t.faces.new((rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0])).smooth = True
    tear_o = _finish_mesh("Hero_P14_XRay_PageTears", bm_t, [m_fb], col, stack_root, smooth=True); SA.keyframe_visibility(tear_o, [vis_all], total_frames=tf)
    bm_sh, n_c = bmesh.new(), 7
    for j in range(n_c + 1):
        u, th = j / float(n_c), 1.6 * math.pi * (j / float(n_c)); rr, wd = 0.0012 * (0.20 + 0.80 * u), 0.00065 * (1.0 - 0.65 * u) * (0.7 + 0.3 * math.sin(j * 2.7))
        bm_sh.verts.new((rr * math.cos(th), -0.0068 * u, rr * math.sin(th) - wd)); bm_sh.verts.new((rr * math.cos(th), -0.0068 * u, rr * math.sin(th) + wd))
    bm_sh.verts.ensure_lookup_table()
    for j in range(n_c): bm_sh.faces.new((bm_sh.verts[j * 2], bm_sh.verts[j * 2 + 1], bm_sh.verts[(j + 1) * 2 + 1], bm_sh.verts[(j + 1) * 2])).smooth = True
    me_fb = bpy.data.meshes.new("P14_XRay_PaperFiber_Mesh"); me_fb.materials.append(m_fb); bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces)); bm_sh.normal_update(); bm_sh.to_mesh(me_fb); bm_sh.free()
    fibers, s_frs = [], list(range(vis_all[0], vis_all[1] + 1, 4))
    for k in range(22):
        o = bpy.data.objects.new(f"Hero_P14_XRay_PaperFiber_{k + 1:02d}", me_fb); o.parent, o.visible_shadow = lens_root, False; col.objects.link(o)
        dur, sgn_z, off, spd = 18.0 + 14.0 * _h01(k, 1), (1.0 if k % 2 == 0 else -1.0), _h01(k, 2), 0.018 + 0.014 * _h01(k, 3)
        for fr in s_frs:
            ff = float(fr); act = SA.smoothstep(float(g["f_ent"]), float(g["f_ent"] + 6), ff) * (1.0 - SA.smoothstep(float(g["f_stop"] - 14), float(g["f_stop"] + 4), ff))
            plug_g, u = (float(C.paper_plug_growth_at(ff)) if hasattr(C, "paper_plug_growth_at") else 0.5), ((ff - vis_all[0] + off * dur) % dur) / dur
            sc = max(0.0, math.sin(math.pi * u)) * act * (0.72 + 0.55 * _h01(k, 4))
            o.location, o.rotation_euler, o.scale = Vector((-0.003 + 0.007 * _h01(k, 5) * u, -0.003 - spd * u, sgn_z * (SA.lerp(br + 0.001, 0.0122, plug_g) * (0.65 + 0.35 * _h01(k, 6))))), Euler((1.5 * u + k, 2.2 * sgn_z * u, -0.6 * sgn_z), "XYZ"), Vector((sc, sc * (1.0 + 0.4 * u), sc))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "LINEAR"); SA.keyframe_visibility(o, [vis_all], total_frames=tf); fibers.append(o)
    return {"bore_tunnel": bore_o, "page_tears": tear_o, "paper_fibers": fibers, "paper_plug_core": plug_o, "paper_plug_fringe": fringe_o}

def build_xray_paper_plug(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Build Beat 4B optical X-ray portal, bowed aged newsprint strata, fibrous plug & Beat 5 Book #8 macro cutaway."""
    g = _cfg(C); tf, vis_all = g["tf"], g["vis_all"]
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    stack_root, lens_root = bpy.data.objects.new("Hero_P14_XRayStackRoot", None), bpy.data.objects.new("Hero_P14_XRayLensRoot", None)
    lens_root.empty_display_type, lens_root.empty_display_size = "PLAIN_AXES", 0.025
    for rt in (stack_root, lens_root): rt.hide_render = rt.hide_viewport = True; col.objects.link(rt)
    tex_ref = env_root if env_root is not None else stack_root
    b_frs = sorted(set(list(range(vis_all[0], vis_all[1] + 1, 3)) + [vis_all[0], g["f_ent"], g["f_plug"], g["f_xr1"], g["f50"], g["f_stop"], vis_all[1]]))
    for fr in sorted(set([1, max(1, vis_all[0] - 1)] + list(range(vis_all[0], vis_all[1] + 1)) + [min(tf, vis_all[1] + 1), tf])):
        lens_root.location = Vector(C.bullet_pos_at(float(fr))); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lens_root, "CONSTANT", frames=[max(1, vis_all[0] - 1), vis_all[1]])
    return {"lens_root": lens_root, "stack_root": stack_root, **_build_portal_and_lights(col, lens_root, stack_root, tex_ref, C, g), **_build_paper_cross_section(col, lens_root, stack_root, tex_ref, C, g, b_frs), **_build_plug_bore_and_fibers(col, lens_root, stack_root, tex_ref, C, g, b_frs)}
