"""p17_brick_and_sandbag.py — 3D Multi-Course Brick Pier, 2K Coarse Burlap Sandbag, Granular Pour & Mound (<= 350L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets as CC0, p17_contract as C, studio_animation as SA  # noqa: E402
_HIT_FRAMES = (C.EV["brick_hit_1"], C.EV["brick_hit_2"], C.EV["brick_hit_3"], C.EV["brick_shatter"])
_CRATERS = ((0.000, C.Z_LINE - C.Z_BRICK_BASE, 0.048, 0.026), (0.042, C.Z_LINE - C.Z_BRICK_BASE + 0.024, 0.056, 0.036), (-0.042, C.Z_LINE - C.Z_BRICK_BASE - 0.022, 0.062, 0.044), (0.006, C.Z_LINE - C.Z_BRICK_BASE + 0.004, 0.088, 0.056))
_BX0, _BX1, _BY0, _BY1 = -1.32, 1.02, 0.205, 0.855
def _wire(nt: Any, pairs: tuple[tuple[Any, Any], ...]) -> None:
    for s, d in pairs: nt.links.new(s, d)
def _kf(obj: Any, attr: str, val: Any, frame: int) -> None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=int(frame))
def _mk_n(nt: Any, types: tuple[str, ...]) -> list[Any]: return [nt.nodes.new(t) for t in types]
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, loc: tuple[float, float, float], smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats: mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free()
    if smooth: mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update(); obj = bpy.data.objects.new(name, mesh); obj.location = loc
    if col not in obj.users_collection: col.objects.link(obj)
    return obj
def _pbr_or_proc(name: str, sources: list[tuple[str, str]], rgba: tuple[float, ...], rough: float, scale: float, bump_str: float, sheen: float = 0.0, box: bool = True, spec_ior: float = 0.32, ao_fac: float = 0.65) -> Any:
    maps: dict[str, Path] = {}
    for kind, aid in sources:
        try:
            maps = CC0.fetch_polyhaven_pbr(aid, res="2k") if kind == "ph" else CC0.fetch_ambientcg_pbr(aid, res="2K")
            if maps: maps.pop("metallic", None); break
        except Exception: continue
    if maps:
        mat = CC0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=bump_str, tint_rgba=rgba); nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for n in nt.nodes:
                if n.type == "MIX" and n.blend_type == "MULTIPLY" and abs(n.inputs[0].default_value - 0.55) < 0.05: n.inputs[0].default_value = ao_fac
            if bsdf.inputs["Roughness"].is_linked:
                src = bsdf.inputs["Roughness"].links[0].from_socket; nt.links.remove(bsdf.inputs["Roughness"].links[0]); cl = nt.nodes.new("ShaderNodeClamp"); cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = max(0.0, rough - 0.05), min(0.98, rough + 0.05); _wire(nt, ((src, cl.inputs["Value"]), (cl.outputs["Result"], bsdf.inputs["Roughness"])))
            else: bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = 0.0
            if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = spec_ior
            if sheen > 0.0 and "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value, bsdf.inputs["Sheen Roughness"].default_value = sheen, 0.68
            if not box and "displacement" in maps and bsdf.inputs["Normal"].is_linked:
                td, bmp = _mk_n(nt, ("ShaderNodeTexImage", "ShaderNodeBump")); img = bpy.data.images.load(str(maps["displacement"]), check_existing=True); img.colorspace_settings.name = "Non-Color"; td.image = img
                if (mp := next((n for n in nt.nodes if n.type == "MAPPING"), None)) is not None: nt.links.new(mp.outputs["Vector"], td.inputs["Vector"])
                nsrc = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.55, 0.0028; _wire(nt, ((td.outputs["Color"], bmp.inputs["Height"]), (nsrc, bmp.inputs["Normal"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])))
        return mat
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, noi, bmp = _mk_n(nt, ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump")); bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = rgba, rough
    if sheen > 0.0 and "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value, bsdf.inputs["Sheen Roughness"].default_value = sheen, 0.68
    noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = scale * 18.0, 8.0, min(0.75, bump_str * 0.45), 0.0028; _wire(nt, ((tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"]))); return mat
def _splice_col(nt: Any, bsdf: Any, mix: Any) -> None:
    if bsdf.inputs["Base Color"].is_linked: src = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0]); nt.links.new(src, mix.inputs[6])
    else: mix.inputs[6].default_value = tuple(bsdf.inputs["Base Color"].default_value)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
def _upgrade_brick_clay_shader(mat: Any, use_vcol: bool) -> None:
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return
    tc, n1, n2, mix_v, bmp = _mk_n(nt, ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeBump")); n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, mix_v.data_type, mix_v.blend_type, mix_v.inputs[0].default_value = 34.0, 8.0, 135.0, 6.0, "RGBA", "MULTIPLY", 1.0
    if use_vcol: vc, mv = _mk_n(nt, ("ShaderNodeVertexColor", "ShaderNodeMix")); vc.layer_name, mv.data_type, mv.inputs[7].default_value = "BrickTint", "RGBA", (0.34, 0.095, 0.042, 1.0); _wire(nt, ((tc.outputs["Object"], n1.inputs["Vector"]), (n1.outputs["Fac"], mv.inputs[0]), (vc.outputs["Color"], mv.inputs[6]), (mv.outputs[2], mix_v.inputs[7])))
    else: cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.25, (0.20, 0.048, 0.018, 1.0), 0.78, (0.44, 0.135, 0.056, 1.0); _wire(nt, ((tc.outputs["Object"], n1.inputs["Vector"]), (n1.outputs["Fac"], cr.inputs["Fac"]), (cr.outputs["Color"], mix_v.inputs[7])))
    _splice_col(nt, bsdf, mix_v); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.58, 0.0024; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"]); nt.links.new(n2.outputs["Fac"], bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked: nsrc = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(nsrc, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
def _inject_radial_mask(mat: Any, ref_obj: Any, center: tuple[float, float, float], val_name: str, max_r: float, jitter: float, c0: tuple[float, ...], c1: tuple[float, ...], tex_sc: float, bump_add: float = 0.0, rough_in: float = -1.0, spec_in: float = -1.0) -> Any:
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return None
    tc, dist, noi, n_tex, jit, add_r, val, rmax, sub, mr, cr, mix = _mk_n(nt, ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeValToRGB", "ShaderNodeMix"))
    tc.object, dist.operation, dist.inputs[1].default_value = ref_obj, "DISTANCE", center
    noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, n_tex.inputs["Scale"].default_value, n_tex.inputs["Detail"].default_value, n_tex.inputs["Roughness"].default_value = 30.0, 7.0, tex_sc, 10.0, 0.72
    jit.operation, jit.inputs[1].default_value, jit.inputs[2].default_value, add_r.operation, val.name, val.outputs[0].default_value = "MULTIPLY_ADD", jitter, -0.5 * jitter, "ADD", val_name, 0.0
    rmax.operation, rmax.inputs[1].default_value, sub.operation, mr.interpolation_type, mr.clamp = "MULTIPLY", max_r, "SUBTRACT", "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = -0.014, 0.008, 1.0, 0.0
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color, mix.data_type = 0.20, c0, 0.82, c1, "RGBA"; e_mid = cr.color_ramp.elements.new(0.52); e_mid.color = tuple(0.42 * a + 0.58 * b for a, b in zip(c0, c1))
    _wire(nt, ((tc.outputs["Object"], dist.inputs[0]), (tc.outputs["Object"], noi.inputs["Vector"]), (tc.outputs["Object"], n_tex.inputs["Vector"]), (noi.outputs["Fac"], jit.inputs[0]), (dist.outputs["Value"], add_r.inputs[0]), (jit.outputs["Value"], add_r.inputs[1]), (val.outputs[0], rmax.inputs[0]), (add_r.outputs["Value"], sub.inputs[0]), (rmax.outputs[0], sub.inputs[1]), (sub.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], mix.inputs[0]), (n_tex.outputs["Fac"], cr.inputs["Fac"]), (cr.outputs["Color"], mix.inputs[7]))); _splice_col(nt, bsdf, mix)
    for sock_nm, tgt_v in (("Roughness", rough_in), ("Specular IOR Level", spec_in)):
        if tgt_v >= 0.0 and sock_nm in bsdf.inputs:
            mf = nt.nodes.new("ShaderNodeMix"); mf.data_type, mf.inputs[3].default_value = "FLOAT", tgt_v
            if bsdf.inputs[sock_nm].is_linked: s0 = bsdf.inputs[sock_nm].links[0].from_socket; nt.links.remove(bsdf.inputs[sock_nm].links[0]); nt.links.new(s0, mf.inputs[2])
            else: mf.inputs[2].default_value = float(bsdf.inputs[sock_nm].default_value)
            _wire(nt, ((mr.outputs["Result"], mf.inputs[0]), (mf.outputs[0], bsdf.inputs[sock_nm])))
    if bump_add > 0.0:
        vor, hmix, bm_s, bmp = _mk_n(nt, ("ShaderNodeTexVoronoi", "ShaderNodeMix", "ShaderNodeMath", "ShaderNodeBump")); vor.inputs["Scale"].default_value, hmix.data_type, hmix.inputs[0].default_value, bm_s.operation, bm_s.inputs[1].default_value, bmp.inputs["Distance"].default_value = tex_sc * 0.72, "FLOAT", 0.45, "MULTIPLY", bump_add, 0.0044
        if bsdf.inputs["Normal"].is_linked: nsrc = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(nsrc, bmp.inputs["Normal"])
        _wire(nt, ((tc.outputs["Object"], vor.inputs["Vector"]), (n_tex.outputs["Fac"], hmix.inputs[2]), (vor.outputs["Distance"], hmix.inputs[3]), (mr.outputs["Result"], bm_s.inputs[0]), (bm_s.outputs["Value"], bmp.inputs["Strength"]), (hmix.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"])))
    return val
def _upgrade_sand_stream_shader(mat: Any) -> None:
    nt = mat.node_tree; bsdf, out = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None), next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return
    mp = next((n for n in nt.nodes if n.type == "MAPPING"), None)
    if mp is None: uv, mp = _mk_n(nt, ("ShaderNodeTexCoord", "ShaderNodeMapping")); nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
    mp.name, mp.inputs["Scale"].default_value = "P17_SandScrollMap", (16.0, 5.0, 16.0); geo, dot, ab, pw, noi, ramp, mul, lp, tr, mix = _mk_n(nt, ("ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeMath", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    dot.operation, ab.operation, pw.operation, pw.inputs[1].default_value, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, mul.operation, mul.use_clamp = "DOT_PRODUCT", "ABSOLUTE", "POWER", 2.0, 52.0, 8.0, "MULTIPLY", True; ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.28, (0.0, 0.0, 0.0, 1.0), 0.68, (0.92, 0.92, 0.92, 1.0)
    _wire(nt, ((geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]), (dot.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], pw.inputs[0]), (mp.outputs["Vector"], noi.inputs["Vector"]), (noi.outputs["Fac"], ramp.inputs["Fac"]), (pw.outputs["Value"], mul.inputs[0]), (ramp.outputs["Color"], mul.inputs[1]), (mul.outputs["Value"], bsdf.inputs["Alpha"]), (lp.outputs["Is Shadow Ray"], mix.inputs["Fac"]), (bsdf.outputs["BSDF"], mix.inputs[1]), (tr.outputs["BSDF"], mix.inputs[2]), (mix.outputs["Shader"], out.inputs["Surface"])))
def _upgrade_sand_pile_edge(mat: Any, pile_obj: Any, rx: float, ry: float) -> None:
    nt = mat.node_tree; bsdf, out = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None), next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None: return
    tc, mp, sep, comb, ln, noi, jit, add_r, mr, inv, sh_m, lp, tr, ms = _mk_n(nt, ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object, mp.inputs["Scale"].default_value, ln.operation, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, jit.operation, jit.inputs[1].default_value, jit.inputs[2].default_value, add_r.operation, mr.interpolation_type, mr.clamp = pile_obj, (1.0 / rx, 1.0 / ry, 0.0), "LENGTH", 64.0, 7.0, "MULTIPLY_ADD", 0.14, -0.07, "ADD", "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, inv.operation, inv.inputs[0].default_value, sh_m.operation, sh_m.use_clamp = 0.78, 1.00, 1.0, 0.0, "SUBTRACT", 1.0, "MULTIPLY", True
    _wire(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]), (sep.outputs["Y"], comb.inputs["Y"]), (comb.outputs["Vector"], ln.inputs[0]), (tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], jit.inputs[0]), (ln.outputs["Value"], add_r.inputs[0]), (jit.outputs["Value"], add_r.inputs[1]), (add_r.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Alpha"]), (mr.outputs["Result"], inv.inputs[1]), (lp.outputs["Is Shadow Ray"], sh_m.inputs[0]), (inv.outputs["Value"], sh_m.inputs[1]), (sh_m.outputs["Value"], ms.inputs["Fac"]), (bsdf.outputs["BSDF"], ms.inputs[1]), (tr.outputs["BSDF"], ms.inputs[2]), (ms.outputs["Shader"], out.inputs["Surface"])))
def _make_sand_mist_mat() -> Any:
    mat = bpy.data.materials.new("P17_Mat_SandMist"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tr, mx, lp, ms, geo, dot, ab, pw, tc, noi, mr, mul = _mk_n(nt, ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMath"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, dot.operation, ab.operation, pw.operation, pw.inputs[1].default_value, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value, mr.interpolation_type, mr.clamp = (0.82, 0.68, 0.42, 1.0), 0.95, "DOT_PRODUCT", "ABSOLUTE", "POWER", 2.0, 14.0, 5.0, "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value, mul.operation, mul.use_clamp = 0.34, 0.78, 0.0, 0.30, "MULTIPLY", True
    _wire(nt, ((geo.outputs["Normal"], dot.inputs[0]), (geo.outputs["Incoming"], dot.inputs[1]), (dot.outputs["Value"], ab.inputs[0]), (ab.outputs["Value"], pw.inputs[0]), (tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], mr.inputs["Value"]), (pw.outputs["Value"], mul.inputs[0]), (mr.outputs["Result"], mul.inputs[1]), (mul.outputs["Value"], mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2]), (lp.outputs["Is Shadow Ray"], ms.inputs["Fac"]), (mx.outputs["Shader"], ms.inputs[1]), (tr.outputs["BSDF"], ms.inputs[2]), (ms.outputs["Shader"], out.inputs["Surface"]))); return mat
def _tint_vcol(mat: Any, layer: str) -> None:
    if (bsdf := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: return
    nt = mat.node_tree; vc, mx = _mk_n(nt, ("ShaderNodeVertexColor", "ShaderNodeMix")); vc.layer_name, mx.data_type, mx.blend_type, mx.inputs[0].default_value = layer, "RGBA", "MULTIPLY", 1.0; nt.links.new(vc.outputs["Color"], mx.inputs[7]); _splice_col(nt, bsdf, mx)
def _warm_lift(mat: Any, rgba: tuple[float, ...], fac: float, ao_fac: float, nm_s: float, bmp_s: float) -> None:
    if (bsdf := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: return
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == "NORMAL_MAP": n.inputs["Strength"].default_value = nm_s
        elif n.type == "BUMP": n.inputs["Strength"].default_value = bmp_s
        elif n.type == "MIX" and n.blend_type == "MULTIPLY" and n.inputs[7].is_linked and getattr(n.inputs[7].links[0].from_node, "type", "") == "TEX_IMAGE": n.inputs[0].default_value = ao_fac
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.clamp_factor, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MIX", True, fac, rgba; _splice_col(nt, bsdf, mx)
def _inject_vcol_tear_mask(mat: Any, ref_obj: Any, val_name: str) -> Any:
    if (bsdf := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is None: return None
    nt = mat.node_tree; vc, sep, val, m_lip, m_cor, tc, noi, c_lip, c_cor, mx_l, mx_c = _mk_n(nt, ("ShaderNodeVertexColor", "ShaderNodeSeparateColor", "ShaderNodeValue", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix"))
    vc.layer_name, val.name, val.outputs[0].default_value, tc.object, noi.inputs["Scale"].default_value, noi.inputs["Detail"].default_value = "TearMask", val_name, 0.0, ref_obj, 185.0, 8.0
    m_lip.operation = m_cor.operation = "MULTIPLY"; m_lip.use_clamp = m_cor.use_clamp = True; mx_l.data_type = mx_c.data_type = "RGBA"; mx_l.clamp_factor = mx_c.clamp_factor = True
    for mx, ca, cb in ((c_lip, (0.24, 0.160, 0.085, 1.0), (0.30, 0.205, 0.112, 1.0)), (c_cor, (0.30, 0.220, 0.120, 1.0), (0.40, 0.295, 0.165, 1.0))): mx.data_type, mx.inputs[6].default_value, mx.inputs[7].default_value = "RGBA", ca, cb
    _wire(nt, ((vc.outputs["Color"], sep.inputs["Color"]), (sep.outputs["Red"], m_lip.inputs[0]), (val.outputs[0], m_lip.inputs[1]), (sep.outputs["Green"], m_cor.inputs[0]), (val.outputs[0], m_cor.inputs[1]), (tc.outputs["Object"], noi.inputs["Vector"]), (noi.outputs["Fac"], c_lip.inputs[0]), (noi.outputs["Fac"], c_cor.inputs[0]), (m_lip.outputs["Value"], mx_l.inputs[0]), (c_lip.outputs[2], mx_l.inputs[7]), (m_cor.outputs["Value"], mx_c.inputs[0]), (c_cor.outputs[2], mx_c.inputs[7]))); _splice_col(nt, bsdf, mx_l); _splice_col(nt, bsdf, mx_c)
    for n in [x for x in nt.nodes if x.type in ("NORMAL_MAP", "BUMP")]:
        mf = nt.nodes.new("ShaderNodeMix"); mf.data_type, mf.inputs[2].default_value, mf.inputs[3].default_value = "FLOAT", float(n.inputs["Strength"].default_value), (0.35 if n.type == "NORMAL_MAP" else 0.10); _wire(nt, ((m_lip.outputs["Value"], mf.inputs[0]), (mf.outputs[0], n.inputs["Strength"])))
    return val
def _build_materials() -> dict[str, Any]:
    specs = (("brick_ext", "P17_Mat_BrickExt", [("ph", "white_plaster_02"), ("ph", "rock_face_03")], (0.95, 0.92, 0.90, 1.0), 0.88, 2.8, 1.45, 0.0, True, 0.30, 0.65), ("brick_mortar", "P17_Mat_Mortar", [("ph", "concrete_floor_02"), ("ph", "white_plaster_02")], (0.095, 0.090, 0.085, 1.0), 0.96, 4.2, 1.45, 0.0, True, 0.14, 0.82), ("brick_fracture", "P17_Mat_BrickFrac", [("ph", "rock_face_03"), ("ph", "white_plaster_02")], (0.28, 0.072, 0.028, 1.0), 0.93, 5.5, 1.95, 0.0, True, 0.08, 0.84), ("burlap_outer", "P17_Mat_Burlap", [("ph", "hessian_380")], (0.42, 0.31, 0.17, 1.0), 0.92, 3.5, 1.85, 0.44, False, 0.18, 0.70), ("burlap_tie", "P17_Mat_BurlapTie", [("ph", "hessian_230"), ("ph", "hessian_380")], (0.18, 0.115, 0.052, 1.0), 0.94, 4.5, 2.40, 0.36, True, 0.16, 0.86), ("sand_pile", "P17_Mat_SandPile", [("ph", "sand_01"), ("acg", "Ground054")], (0.94, 0.80, 0.50, 1.0), 0.78, 7.2, 1.25, 0.0, True, 0.28, 0.60), ("sand_stream", "P17_Mat_SandStream", [("ph", "sand_01"), ("acg", "Ground054")], (0.96, 0.82, 0.50, 1.0), 0.76, 5.5, 1.10, 0.0, False, 0.26, 0.55))
    mats = {k: _pbr_or_proc(nm, src, rgba, r, sc, b, sh, bx, sp, ao) for k, nm, src, rgba, r, sc, b, sh, bx, sp, ao in specs}
    mats["sand_grain"] = mats["sand_pile"].copy(); mats["sand_grain"].name = "P17_Mat_SandGrain"
    mats["burlap_flap"] = mats["burlap_outer"].copy(); mats["burlap_flap"].name = "P17_Mat_BurlapFlap"; _warm_lift(mats["burlap_flap"], (0.26, 0.175, 0.095, 1.0), 0.60, 0.20, 0.65, 0.14); _tint_vcol(mats["burlap_flap"], "FlapFade")
    mats["sand_cavity"] = mats["sand_pile"].copy(); mats["sand_cavity"].name = "P17_Mat_SandCavity"; _warm_lift(mats["sand_cavity"], (0.34, 0.25, 0.14, 1.0), 0.55, 0.18, 0.60, 0.18); _tint_vcol(mats["sand_cavity"], "CavTint")
    _upgrade_brick_clay_shader(mats["brick_ext"], True); _upgrade_brick_clay_shader(mats["brick_fracture"], False); _upgrade_sand_stream_shader(mats["sand_stream"]); mats["sand_mist"] = _make_sand_mist_mat(); return mats
def _add_brick(bm: Any, col_l: Any, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, mat_idx: int, tint: tuple[float, ...], cuts: int = 0) -> None:
    prev_f = set(bm.faces); res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    if cuts > 0:
        bmesh.ops.subdivide_edges(bm, edges=list({e for v in res["verts"] for e in v.link_edges}), cuts=cuts, use_grid_fill=True)
        if (sh := list({e for f in set(bm.faces) - prev_f for e in f.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 1.0})): bmesh.ops.bevel(bm, geom=sh, offset=0.0022, segments=1, affect="EDGES", clamp_overlap=True)
    else: bmesh.ops.bevel(bm, geom=list({e for v in res["verts"] for e in v.link_edges}), offset=0.0026, segments=2, affect="EDGES", clamp_overlap=True)
    for f in set(bm.faces) - prev_f:
        f.material_index, f.smooth = mat_idx, False
        for lp in f.loops: lp[col_l] = tint
def _crater_depth(x: float, z: float, n_hits: int) -> float:
    raw = 0.0
    for idx in range(n_hits):
        cx, cz, rad, dep = _CRATERS[idx]; dx, dz = x - cx, z - cz; ang = math.atan2(dz, dx)
        r = math.hypot(dx, dz) / max(0.012, rad * (1.0 + 0.16 * math.sin(5.0 * ang + idx * 1.9) + 0.10 * math.cos(8.0 * ang - idx)))
        if r < 1.0: raw += (dep * 0.62) * ((1.0 - r * r) ** 1.45)
    return 0.0 if raw <= 1e-6 else 0.044 * (1.0 - math.exp(-raw / 0.044)) * (1.0 + 0.10 * math.sin(30.0 * x + 24.0 * z) * math.cos(26.0 * z - 22.0 * x))
def _build_brick_pier(col: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    rng, bm = random.Random(1701), bmesh.new(); col_l = bm.loops.layers.color.new("BrickTint"); _add_brick(bm, col_l, 0.0, 0.0, 0.213, C.BRICK_HALF_X * 2.0 - 0.022, 0.176, 0.422, 1, (1.0, 1.0, 1.0, 1.0), cuts=10)
    course_h, bh, palette = C.BRICK_HEIGHT / 7.0, (C.BRICK_HEIGHT / 7.0) - 0.0075, ((0.52, 0.155, 0.068, 1.0), (0.44, 0.125, 0.056, 1.0), (0.58, 0.185, 0.078, 1.0), (0.38, 0.105, 0.048, 1.0), (0.49, 0.145, 0.062, 1.0))
    for row in range(7):
        cz = row * course_h + bh * 0.5; specs = ([(-0.097, -0.052, 0.185, 0.095), (0.097, -0.052, 0.185, 0.095), (-0.097, 0.052, 0.185, 0.095), (0.097, 0.052, 0.185, 0.095)] if row % 2 == 0 else [(-0.145, 0.0, 0.089, 0.198), (0.145, 0.0, 0.089, 0.198), (0.0, -0.052, 0.184, 0.095), (0.0, 0.052, 0.184, 0.095)])
        for bx, by, bw, bd in specs: t, j = palette[rng.randrange(len(palette))], rng.uniform(0.92, 1.08); _add_brick(bm, col_l, bx + rng.uniform(-0.0005, 0.0005), by + rng.uniform(-0.0005, 0.0005), cz, bw, bd, bh, 0, (t[0] * j, t[1] * j, t[2] * j, 1.0), cuts=(6 if (by <= 0.0 and 1 <= row <= 5) else 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pier = _finish_mesh("P17_Brick_Pier", bm, [mats["brick_ext"], mats["brick_mortar"], mats["brick_fracture"]], col, (C.X_BRICK, 0.5 * (C.Y_BRICK_FRONT + C.Y_BRICK_BACK), C.Z_BRICK_BASE), smooth=False)
    cr_c = (0.0, -0.092, C.Z_LINE - C.Z_BRICK_BASE)
    dmg_b = _inject_radial_mask(mats["brick_ext"], pier, cr_c, "P17_BrickDamageVal", 0.112, 0.032, (0.025, 0.006, 0.002, 1.0), (0.085, 0.020, 0.008, 1.0), 120.0, 1.40, 0.92, 0.05)
    dmg_m = _inject_radial_mask(mats["brick_mortar"], pier, cr_c, "P17_MortarDamageVal", 0.112, 0.032, (0.024, 0.006, 0.002, 1.0), (0.078, 0.018, 0.007, 1.0), 125.0, 1.30, 0.94, 0.05)
    pier.shape_key_add(name="Basis", from_mix=False); prev_d = [0.0] * len(pier.data.vertices)
    for idx in range(len(_CRATERS)):
        sk = pier.shape_key_add(name=f"Chip_Hit{idx + 1}", from_mix=False)
        for vi, v in enumerate(pier.data.vertices):
            yw = C.smoothstep(-0.044, -0.094, v.co.y)
            cur = min(_crater_depth(v.co.x, v.co.z, idx + 1) * yw, max(0.0, -0.036 - v.co.y)) if yw > 1e-5 else 0.0
            dy = max(0.0, cur - prev_d[vi]); prev_d[vi] += dy
            if dy > 1e-6: sk.data[vi].co = Vector((v.co.x, v.co.y + dy, v.co.z))
    sk_blocks = pier.data.shape_keys.key_blocks
    for f in sorted({1, C.TOTAL_FRAMES, *range(90, 385, 4), *_HIT_FRAMES, 1200, 1308}):
        dv = C.brick_damage_at(f)
        for dn in (dmg_b, dmg_m):
            if dn is not None: _kf(dn.outputs[0], "default_value", dv, f)
        for idx, hf in enumerate(_HIT_FRAMES): _kf(sk_blocks[f"Chip_Hit{idx + 1}"], "value", C.smoothstep(float(hf) - (4.0 if idx == 3 else 0.0), float(hf) + (10.0 if idx == 3 else 10.0), float(f)), f)
    chunks: list[Any] = []
    for ci in range(24):
        hf, (cx, cz, _, _) = _HIT_FRAMES[ci // 6], _CRATERS[ci // 6]; bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=2, radius=(rng.uniform(0.0045, 0.0085) if ci % 3 == 2 else rng.uniform(0.0095, 0.0165)))
        sx, sy, sz = rng.uniform(0.72, 1.32), rng.uniform(0.62, 1.18), rng.uniform(0.42, 0.72)
        for vi, v in enumerate(bm_c.verts): n = 0.76 + 0.34 * math.sin(vi * 1.93 + ci * 0.7) * math.cos(vi * 1.37 - ci); v.co = Vector((v.co.x * sx * n, v.co.y * sy * n, v.co.z * sz * n))
        half_h = max(0.0035, -min(v.co.z for v in bm_c.verts)); chunk = _finish_mesh(f"P17_BrickChunk_{ci:02d}", bm_c, [mats["brick_fracture"]], col, (0.0, 0.0, 0.0), smooth=False)
        p0 = Vector((C.X_BRICK + cx + rng.uniform(-0.024, 0.024), C.Y_BRICK_FRONT - 0.010, C.Z_BRICK_BASE + cz + rng.uniform(-0.022, 0.022))); to_g = (ci % 4 == 3)
        vx, vy, vz = (rng.uniform(-0.52, 0.25), rng.uniform(-0.95, -0.62), rng.uniform(0.35, 0.85)) if to_g else (rng.uniform(-0.42, 0.32), rng.uniform(-0.36, -0.11), rng.uniform(0.32, 0.92))
        rx, ry, rz, rz_rest, landed = rng.uniform(-12.0, 12.0), rng.uniform(-14.0, 14.0), rng.uniform(-10.0, 10.0), rng.uniform(0.0, 6.28), None; SA.keyframe_visibility(chunk, [(hf, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        for step in range(0, 64, 3):
            fi, t = min(C.TOTAL_FRAMES, hf + step), step / float(C.FPS); x, y, z = p0.x + vx * t, p0.y + vy * t, p0.z + vz * t - 4.905 * t * t
            on_b = (_BX0 <= x <= _BX1) and (_BY0 <= y <= _BY1); fl_z = (C.Z_BENCH + half_h) if on_b else max(0.015, half_h)
            if z <= fl_z and landed is None: landed = Vector((max(_BX0, min(_BX1, x)) if on_b else x, max(_BY0, min(0.410, y)) if on_b else min(0.140, y), fl_z))
            _kf(chunk, "location", landed if landed is not None else Vector((x, y, max(fl_z, z))), fi); _kf(chunk, "rotation_euler", (0.0, 0.0, rz_rest) if landed is not None else (rx * t, ry * t, rz * t), fi)
        chunks.append(chunk)
    return pier, chunks
def _slump_pt(co: Vector, hx: float, hy: float, hz: float, hole_l: Vector) -> Vector:
    zn, xn, th = C.clamp01(co.z / hz), co.x / max(1e-4, hx), math.atan2(co.y, co.x); top_w = C.smoothstep(0.60, 1.0, zn)
    h_att = C.smoothstep(0.045, 0.095, math.hypot(co.x - hole_l.x, co.z - hole_l.z)) if co.y < -0.02 else 1.0
    ear_x, ear_z, ear_y = (1.0 if xn >= 0.0 else -1.0) * 0.024 * (top_w ** 1.25) * (abs(xn) ** 1.45), (-0.022 if xn < 0.0 else -0.013) * (top_w ** 1.4) * (abs(xn) ** 1.6), (0.014 if xn < 0.0 else -0.011) * (top_w ** 1.35) * (abs(xn) ** 1.5)
    side_p = 1.0 - 0.30 * (abs(xn) ** 3.2) * math.sin(math.pi * zn) - 0.42 * (top_w ** 1.5)
    pleat = (0.0125 * math.sin(12.5 * zn + 4.8 * xn + 0.5) + 0.0085 * math.cos(18.0 * zn - 6.5 * xn) + 0.0055 * math.sin(8.0 * th + 7.5 * zn)) * math.sin(math.pi * zn) * h_att
    belly = (0.011 * math.exp(-((zn - 0.22) / 0.16) ** 2) - 0.009 * math.exp(-((zn - 0.70) / 0.18) ** 2)) * h_att
    return Vector((co.x + ear_x + 0.009 * (zn ** 1.3) + pleat * 0.45 * math.cos(th), co.y * max(0.24, side_p) + ear_y + (pleat + belly) * math.sin(th), max(0.0, co.z + ear_z - 0.008 * top_w * (1.0 - abs(xn) ** 2))))
def _deflate_pt(co: Vector, hx: float, hy: float, hz: float) -> Vector:
    zn, xn = C.clamp01(co.z / hz), co.x / max(1e-4, hx); flop_x = (0.028 if xn > 0.0 else -0.022) * (zn ** 1.5) * (abs(xn) ** 1.3)
    lb = 0.036 * math.exp(-(((co.x + 0.095) / 0.125) ** 2 + ((co.y - 0.030) / 0.095) ** 2)) + 0.028 * math.exp(-(((co.x - 0.105) / 0.115) ** 2 + ((co.y + 0.010) / 0.085) ** 2)) - 0.018 * math.exp(-((co.x / 0.072) ** 2 + ((co.y + 0.055) / 0.075) ** 2))
    crease = (0.0135 * math.sin(24.0 * co.x - 16.0 * co.y + 0.8) + 0.0085 * math.cos(34.0 * co.x + 22.0 * co.y - 0.4) + 0.0055 * math.sin(48.0 * co.y + 18.0 * co.x)) * (0.35 + 0.65 * math.sin(math.pi * zn))
    zf = max(0.002, (0.008 + 0.022 * (zn ** 0.72) + lb * (0.28 + 0.72 * zn) + crease) * (1.0 - 0.28 * ((co.x / (hx * 1.15)) ** 2)) * (0.64 + 0.36 * C.clamp01((co.y + hy) / (2.0 * hy))))
    return Vector((co.x * (1.05 + 0.11 * math.sin(math.pi * zn)) + flop_x + 0.020 * (zn ** 1.2) * math.sin(4.4 * co.y + 0.5), co.y * (1.02 + 0.14 * zn) + 0.034 * (zn ** 1.25) + 0.015 * math.sin(6.5 * co.x + 0.3) * zn, min(0.074, zf)))
def _build_tear_flaps_and_cavity(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    bm_f = bmesh.new(); uv_f, vc_f = bm_f.loops.layers.uv.verify(), bm_f.loops.layers.color.new("FlapFade")
    for fi, (ad, sd, ln, drp, cy) in enumerate(((16, 46, 0.036, 0.010, 0.014), (68, 50, 0.030, 0.007, 0.013), (124, 52, 0.034, 0.010, 0.015), (178, 48, 0.040, 0.014, 0.016), (228, 54, 0.042, 0.016, 0.015), (280, 56, 0.044, 0.018, 0.014), (334, 44, 0.038, 0.012, 0.016))):
        a0, sp = math.radians(ad), math.radians(sd)
        rows = [[bm_f.verts.new(((0.020 + ln * v * (0.78 + 0.28 * math.sin(6.5 * u + fi * 1.7) + 0.16 * math.cos(11.0 * u - fi))) * math.cos(a0 + sp * u * (1.0 - 0.52 * (v ** 1.2))), 0.002 - cy * math.sin(math.pi * 0.58 * v) - 0.003 * math.sin(3.6 * u + fi) * v, (0.020 + ln * v * (0.78 + 0.28 * math.sin(6.5 * u + fi * 1.7) + 0.16 * math.cos(11.0 * u - fi))) * math.sin(a0 + sp * u * (1.0 - 0.52 * (v ** 1.2))) - drp * (v ** 1.45))) for iu in range(5) for u in ((iu / 4.0) - 0.5,)] for iv in range(5) for v in (iv / 4.0,)]
        for iv in range(4):
            for iu in range(4):
                f = bm_f.faces.new((rows[iv][iu], rows[iv][iu + 1], rows[iv + 1][iu + 1], rows[iv + 1][iu])); f.smooth = True
                for lp, vv in zip(f.loops, (iv / 4.0, iv / 4.0, (iv + 1) / 4.0, (iv + 1) / 4.0)): lp[uv_f].uv, lp[vc_f] = (lp.vert.co.x * 0.34 + 0.19, lp.vert.co.z * 0.28 + 0.06), (1.0 - 0.03 * vv, 0.98 - 0.04 * vv, 0.94 - 0.05 * vv, 1.0)
    bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces); bm_f.normal_update(); [f.normal_flip() for f in bm_f.faces if f.normal.y > 0.0]; bm_f.normal_update()
    fringe = _finish_mesh("P17_Bag_TearFringe", bm_f, [mats["burlap_flap"]], col, (C.X_BAG, C.Y_BAG_FRONT, C.Z_LINE), smooth=True); fringe.visible_shadow = False; fringe.shape_key_add(name="Basis", from_mix=False); sk_fd = fringe.shape_key_add(name="DroopDeflate", from_mix=False)
    for vi, v in enumerate(fringe.data.vertices): sk_fd.data[vi].co = Vector((v.co.x * 0.94, v.co.y * 0.72 - 0.002, v.co.z * 0.74 - 0.008))
    bm_c, rng_c = bmesh.new(), random.Random(1748); vc_c = bm_c.loops.layers.color.new("CavTint"); res_c = bmesh.ops.create_uvsphere(bm_c, u_segments=22, v_segments=14, radius=0.042)
    for v in res_c["verts"]: rn = min(1.0, math.hypot(v.co.x, v.co.z) / 0.042); v.co = Vector((v.co.x * 1.08, 0.002 + 0.011 * (1.0 - rn * rn) + max(0.0, v.co.y * 0.25) + 0.0025 * math.sin(110.0 * v.co.x + 85.0 * v.co.z) * math.cos(95.0 * v.co.z - 70.0 * v.co.x), v.co.z * 0.96))
    for f in bm_c.faces:
        f.smooth = False
        for lp in f.loops: s = 0.94 + 0.10 * (min(1.0, math.hypot(lp.vert.co.x, lp.vert.co.z) / 0.042) ** 0.85); lp[vc_c] = (s, s * 0.97, s * 0.92, 1.0)
    for _ in range(44):
        ang, rr, gr, prev_f = rng_c.uniform(0.0, 6.283), 0.036 * (rng_c.random() ** 0.55), rng_c.uniform(0.0020, 0.0046), set(bm_c.faces)
        bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=gr, matrix=Matrix.Translation((rr * math.cos(ang), 0.001 + 0.010 * max(0.0, 1.0 - (rr / 0.040) ** 2), rr * math.sin(ang))) @ Matrix.Rotation(rng_c.uniform(0.0, 6.28), 4, "Y") @ Matrix.Diagonal((rng_c.uniform(0.75, 1.3), rng_c.uniform(0.65, 1.1), rng_c.uniform(0.75, 1.3), 1.0)))
        s = (0.94 + 0.10 * (rr / 0.038)) * rng_c.uniform(0.95, 1.05)
        for f in set(bm_c.faces) - prev_f:
            f.smooth = False
            for lp in f.loops: lp[vc_c] = (s, s * 0.97, s * 0.92, 1.0)
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces); plug = _finish_mesh("P17_Bag_SandCore", bm_c, [mats["sand_cavity"]], col, (C.X_BAG, C.Y_BAG_FRONT, C.Z_LINE), smooth=False); plug.visible_shadow = False; return fringe, plug
def _build_sandbag(col: Any, mats: dict[str, Any]) -> tuple[Any, list[Any]]:
    bag_origin, (hx, hy, hz, nu, nv) = (C.X_BAG, 0.5 * (C.Y_BAG_FRONT + C.Y_BAG_BACK), C.Z_BAG_BASE), (C.BAG_HALF_X, C.BAG_THICK * 0.5, C.BAG_HEIGHT_FULL - 0.008, 80, 56)
    hole_l = Vector((0.0, C.Y_BAG_FRONT - bag_origin[1], C.Z_LINE - C.Z_BAG_BASE)); bm, grid = bmesh.new(), []; uv_l, tear_l = bm.loops.layers.uv.verify(), bm.loops.layers.color.new("TearMask")
    for iv in range(nv + 1):
        v = iv / float(nv); z, grav = hz * (0.5 * (1.0 - math.cos(math.pi * v))), math.exp(-((v - 0.27) / 0.30) ** 2)
        rx, ry, row = hx * (0.94 + 0.11 * grav - 0.20 * (max(0.0, (v - 0.62) / 0.38) ** 1.35)), hy * (0.93 + 0.22 * grav) * (1.0 - 0.72 * (max(0.0, (v - 0.68) / 0.32) ** 1.35)), []
        for iu in range(nu):
            th = (2.0 * math.pi * iu) / float(nu); ct, st = math.cos(th), math.sin(th)
            sq, pinch = 1.0 / ((abs(ct) ** 2.08 + abs(st) ** 2.08) ** (1.0 / 2.08)), 1.0 - 0.22 * (abs(ct) ** 4.0) * math.sin(math.pi * v)
            fold = (0.0085 * math.sin(4.0 * th + 3.2 * v + 0.5) + 0.0055 * math.cos(7.0 * th - 5.5 * v) + 0.0032 * math.sin(11.0 * th + 8.0 * v)) * math.sin(math.pi * v)
            sag = -0.022 * (abs(ct) ** 2.2) * (max(0.0, (v - 0.56) / 0.44) ** 1.35) - 0.008 * math.sin(2.0 * th + 0.4) * (v ** 1.4)
            row.append(bm.verts.new((ct * sq * hx * 0.92, st * sq * hy * 0.88, 0.0) if iv == 0 else ((ct * hx * 0.74, st * 0.007, hz - 0.016 * (ct * ct)) if iv == nv else (ct * sq * rx + fold * ct, st * sq * ry * pinch + fold * st, max(0.0, z + sag)))))
        grid.append(row)
    for iv in range(nv):
        v0, v1 = (iv / float(nv)) * 0.12, ((iv + 1) / float(nv)) * 0.12
        for iu in range(nu):
            u0, u1 = (iu / float(nu)) * 0.38, ((iu + 1) / float(nu)) * 0.38; f = bm.faces.new((grid[iv][iu], grid[iv][(iu + 1) % nu], grid[iv + 1][(iu + 1) % nu], grid[iv + 1][iu]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_l].uv = uv
    for face in (bm.faces.new(list(reversed(grid[0]))), bm.faces.new(grid[nv])):
        for lp in face.loops: lp[uv_l].uv = (lp.vert.co.x * 0.26 + 0.19, lp.vert.co.y * 0.26 + 0.06)
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            if co.y < -0.02: dx, dz = co.x - hole_l.x, co.z - hole_l.z; r, ang = math.hypot(dx, dz), math.atan2(dz, dx); fr = 1.0 + 0.24 * math.sin(7.0 * ang + 0.4) + 0.14 * math.cos(11.0 * ang - 0.7); lp[tear_l] = (1.0 - C.smoothstep(0.056 * fr, 0.094 * fr, r), 1.0 - C.smoothstep(0.030 * fr, 0.056 * fr, r), 0.0, 1.0)
            else: lp[tear_l] = (0.0, 0.0, 0.0, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bag = _finish_mesh("P17_Sandbag_Main", bm, [mats["burlap_outer"]], col, bag_origin, smooth=True)
    tear_val = _inject_vcol_tear_mask(mats["burlap_outer"], bag, "P17_BagTearVal")
    bag.shape_key_add(name="Basis", from_mix=False); sk_d1, sk_hole, sk_slump, sk_flat = (bag.shape_key_add(name=n, from_mix=False) for n in ("ImpactDent1", "HoleWiden", "BagSlumpCrease", "DeflateEmpty"))
    for vi, v in enumerate(bag.data.vertices):
        co = v.co
        if co.y < -0.02:
            dx, dz = co.x - hole_l.x, co.z - hole_l.z; r, ang = math.hypot(dx, dz), math.atan2(dz, dx); fray = 1.0 + 0.24 * math.sin(7.0 * ang + 0.4) + 0.14 * math.cos(11.0 * ang - 0.7)
            if r < 0.038 * fray: t1 = max(0.0, 1.0 - r / (0.038 * fray)); sk_d1.data[vi].co = Vector((co.x + dx * 0.10, co.y + 0.018 * (t1 ** 0.78), co.z + dz * 0.10))
            if r < 0.048 * fray: t = max(0.0, 1.0 - r / (0.048 * fray)); sk_hole.data[vi].co = Vector((co.x + dx * 0.20, co.y + 0.014 * (t ** 0.85), co.z + dz * 0.18))
            elif r < 0.078: curl = max(0.0, math.sin(math.pi * (r - 0.044) / 0.034) if r > 0.044 else 0.0) * (0.0045 + 0.0025 * math.sin(7.0 * ang + 0.6)); sk_hole.data[vi].co = Vector((co.x + (dx / max(1e-4, r)) * curl * 0.5, co.y - curl, co.z + (dz / max(1e-4, r)) * curl * 0.5))
        sk_slump.data[vi].co = _slump_pt(co, hx, hy, hz, hole_l); sk_flat.data[vi].co = _deflate_pt(co, hx, hy, hz)
    bm_seam = bmesh.new(); res_s = bmesh.ops.create_cube(bm_seam, size=1.0, matrix=Matrix.Translation((0.0, 0.0, hz - 0.008)) @ Matrix.Diagonal((hx * 1.44, 0.014, 0.012, 1.0)))
    bmesh.ops.subdivide_edges(bm_seam, edges=list({e for v in res_s["verts"] for e in v.link_edges}), cuts=6, use_grid_fill=True)
    seams = _finish_mesh("P17_Sandbag_Seams", bm_seam, [mats["burlap_tie"]], col, bag_origin, smooth=True); seams.shape_key_add(name="Basis", from_mix=False)
    sk_ss, sk_sf = seams.shape_key_add(name="SeamSlump", from_mix=False), seams.shape_key_add(name="DeflateEmpty", from_mix=False)
    for vi, v in enumerate(seams.data.vertices): sk_ss.data[vi].co = _slump_pt(v.co, hx, hy, hz, hole_l); sk_sf.data[vi].co = _deflate_pt(v.co, hx, hy, hz) + Vector((0.0, 0.0, 0.004))
    fringe, plug = _build_tear_flaps_and_cavity(col, mats); bag_sk, seam_sk, fr_sk = bag.data.shape_keys.key_blocks, seams.data.shape_keys.key_blocks, fringe.data.shape_keys.key_blocks
    def _tear_w(f: int) -> float:
        if 171 <= f <= 378: return 0.62 * C.smoothstep(171.0, 173.0, float(f))
        return 0.0 if f <= 535 else (0.44 * C.smoothstep(535.0, 538.0, float(f)) if f <= 540 else (0.0 if f < 865 else C.clamp01(0.42 + 0.22 * C.smoothstep(947.0, 950.0, float(f)) + 0.18 * C.smoothstep(975.0, 978.0, float(f)) + 0.18 * C.smoothstep(1003.0, 1006.0, float(f)))))
    for f in sorted({1, 170, 172, 176, 378, 379, 535, 536, 540, 865, 947, 948, 950, 954, 975, 976, 978, 1003, 1004, 1006, 1012, *range(1038, 1184, 4), C.TOTAL_FRAMES}):
        df, tw, sl = C.bag_deflate_at(f), _tear_w(f), (1.0 - df) if f >= 865 else 0.0
        _kf(bag_sk["ImpactDent1"], "value", 1.0 if 172 <= f <= 378 else 0.0, f); _kf(bag_sk["HoleWiden"], "value", (tw * (1.0 - 0.80 * df)) if f >= 536 else 0.0, f)
        _kf(bag_sk["BagSlumpCrease"], "value", sl, f); _kf(seam_sk["SeamSlump"], "value", sl, f)
        _kf(bag_sk["DeflateEmpty"], "value", df, f); _kf(seam_sk["DeflateEmpty"], "value", df, f); _kf(fr_sk["DroopDeflate"], "value", df, f)
        if tear_val is not None: _kf(tear_val.outputs[0], "default_value", tw, f)
        fsc, psc = (0.64 if 172 <= f <= 378 else (0.58 + 0.56 * tw)) * (1.0 - 0.30 * df), (0.64 if 172 <= f <= 378 else (0.76 + 0.34 * tw)) * max(0.32, 1.0 - 0.58 * df)
        _kf(fringe, "location", (C.X_BAG, C.Y_BAG_FRONT + 0.004 * df, C.Z_LINE - 0.266 * df), f); _kf(fringe, "scale", (fsc, fsc, fsc), f)
        _kf(plug, "location", (C.X_BAG, C.Y_BAG_FRONT + 0.003 * df, C.Z_LINE - 0.270 * df), f); _kf(plug, "scale", (psc, psc, psc), f)
    SA.set_fcurve_interp(bag.data.shape_keys, "CONSTANT", frames=[378, 540]); SA.set_fcurve_interp(seams.data.shape_keys, "CONSTANT", frames=[540])
    for obj in (bag, seams): SA.keyframe_visibility(obj, [(1, 540), (865, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    SA.keyframe_visibility(fringe, [(172, 378), (865, C.TOTAL_FRAMES)], C.TOTAL_FRAMES); SA.keyframe_visibility(plug, [(172, 378), (536, 540), (865, 1148)], C.TOTAL_FRAMES)
    return bag, [seams, fringe, plug]
def _build_sand_waterfall_and_pile(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any]]:
    mound_y, rx_m, ry_m, stream_origin, z_hole0, bm, n_seg, n_rad = C.Y_BAG_FRONT - 0.095, 0.195, 0.138, (C.X_BAG, C.Y_BAG_FRONT, C.Z_BENCH), C.Z_LINE - C.Z_BENCH, bmesh.new(), 32, 20; uv_l = bm.loops.layers.uv.verify()
    rings = [[bm.verts.new(((0.009 + 0.016 * (u ** 1.35)) * (1.0 + 0.18 * math.sin(10.0 * math.pi * ir / n_rad + 7.0 * u)) * math.cos(2.0 * math.pi * ir / n_rad), (0.008 - 0.103 * u) + (0.009 + 0.016 * (u ** 1.35)) * 0.65 * math.sin(2.0 * math.pi * ir / n_rad), max(-0.003, z_hole0 * (1.0 - u * u)))) for ir in range(n_rad)] for iz in range(n_seg + 1) for u in (iz / float(n_seg),)]
    for iz in range(n_seg):
        for ir in range(n_rad):
            face = bm.faces.new((rings[iz][ir], rings[iz][(ir + 1) % n_rad], rings[iz + 1][(ir + 1) % n_rad], rings[iz + 1][ir]))
            for lp, uv in zip(face.loops, ((ir / n_rad, iz * 4.0 / n_seg), ((ir + 1) / n_rad, iz * 4.0 / n_seg), ((ir + 1) / n_rad, (iz + 1) * 4.0 / n_seg), (ir / n_rad, (iz + 1) * 4.0 / n_seg))): lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); stream = _finish_mesh("P17_Sand_Stream", bm, [mats["sand_stream"]], col, stream_origin, smooth=True); stream.visible_shadow = False
    stream.shape_key_add(name="Basis", from_mix=False); sk_drop = stream.shape_key_add(name="DeflateDrop", from_mix=False)
    for vi, v in enumerate(stream.data.vertices): sk_drop.data[vi].co = Vector((v.co.x * 0.68, v.co.y, max(-0.003, 0.048 * (1.0 - C.clamp01(1.0 - v.co.z / max(1e-4, z_hole0))))))
    if (mp := next((n for n in mats["sand_stream"].node_tree.nodes if n.name == "P17_SandScrollMap"), None)) is not None:
        for fr, vy in ((1038, 0.0), (1182, -16.0)): _kf(mp.inputs["Location"], "default_value", (0.0, vy, 0.0), fr)
    s_sk = stream.data.shape_keys.key_blocks
    for f in range(1038, 1184, 4): rate = max(0.05, C.sand_pour_rate_at(f)); _kf(stream, "scale", (rate, rate, 1.0), f); _kf(s_sk["DeflateDrop"], "value", C.bag_deflate_at(f), f)
    SA.keyframe_visibility(stream, [(1042, 1176)], C.TOTAL_FRAMES); bm_p, nr, na = bmesh.new(), 22, 56; cv = bm_p.verts.new((0.0, 0.0, 0.001))
    p_rings = [[bm_p.verts.new((rx_m * rn * (1.0 + 0.03 * math.sin(6.0 * math.pi * ia / na + 0.5)) * math.cos(2.0 * math.pi * ia / na), ry_m * rn * (1.0 + 0.03 * math.sin(6.0 * math.pi * ia / na + 0.5)) * math.sin(2.0 * math.pi * ia / na), -0.004 if ir == nr else 0.0)) for ia in range(na)] for ir in range(1, nr + 1) for rn in (ir / float(nr),)]
    for ia in range(na): bm_p.faces.new((cv, p_rings[0][ia], p_rings[0][(ia + 1) % na]))
    for ir in range(nr - 1):
        for ia in range(na): bm_p.faces.new((p_rings[ir][ia], p_rings[ir + 1][ia], p_rings[ir + 1][(ia + 1) % na], p_rings[ir][(ia + 1) % na]))
    bm_p.faces.new(list(reversed(p_rings[-1]))); bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces); pile = _finish_mesh("P17_Sand_Pile", bm_p, [mats["sand_pile"]], col, (C.X_BAG, mound_y, C.Z_BENCH), smooth=True); _upgrade_sand_pile_edge(mats["sand_pile"], pile, rx_m, ry_m)
    pile.shape_key_add(name="Basis", from_mix=False); sk_grow = pile.shape_key_add(name="GrowMound", from_mix=False)
    for vi, v in enumerate(pile.data.vertices):
        rn, th = min(1.0, math.hypot(v.co.x / rx_m, v.co.y / ry_m)), math.atan2(v.co.y, v.co.x)
        sk_grow.data[vi].co = Vector((v.co.x, v.co.y, -0.004 if rn >= 0.995 else max(0.0, 0.106 * (max(0.0, 1.0 - rn) ** 1.15) + 0.0024 * math.sin(16.0 * rn + 3.0 * th) * max(0.0, 1.0 - rn))))
    p_sk = pile.data.shape_keys.key_blocks
    for f in sorted({1, 1042, *range(1044, 1180, 4), C.TOTAL_FRAMES}): _kf(p_sk["GrowMound"], "value", C.bag_deflate_at(f), f)
    SA.keyframe_visibility(pile, [(1042, C.TOTAL_FRAMES)], C.TOTAL_FRAMES); rng, droplets, bm_sk = random.Random(1717), [], bmesh.new()
    for gi in range(64):
        ang, rn, gr = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.76, 1.24), rng.uniform(0.0014, 0.0030)
        bmesh.ops.create_icosphere(bm_sk, subdivisions=1, radius=gr, matrix=Matrix.Translation((rx_m * rn * math.cos(ang), max(0.186 - mound_y, ry_m * rn * math.sin(ang)), gr * 0.45)) @ Matrix.Rotation(rng.uniform(0.0, 6.28), 4, "Z") @ Matrix.Diagonal((rng.uniform(0.75, 1.35), rng.uniform(0.75, 1.35), rng.uniform(0.45, 0.78), 1.0)))
    skirt = _finish_mesh("P17_SandSkirt_Grains", bm_sk, [mats["sand_grain"]], col, (C.X_BAG, mound_y, C.Z_BENCH), smooth=False); skirt.visible_shadow = False
    for f in sorted({1, 1052, *range(1056, 1180, 6), C.TOTAL_FRAMES}): df = C.bag_deflate_at(f); _kf(skirt, "scale", (0.45 + 0.55 * df, 0.45 + 0.55 * df, 0.65 + 0.35 * df), f)
    SA.keyframe_visibility(skirt, [(1052, C.TOTAL_FRAMES)], C.TOTAL_FRAMES); droplets.append(skirt)
    for di in range(24):
        bm_d = bmesh.new()
        for _ in range(5): bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=rng.uniform(0.0013, 0.0023), matrix=Matrix.Translation((rng.uniform(-0.011, 0.011), rng.uniform(-0.009, 0.009), rng.uniform(-0.016, 0.016))))
        drop = _finish_mesh(f"P17_SandDrop_{di:02d}", bm_d, [mats["sand_grain"]], col, stream_origin, smooth=False); drop.visible_shadow = False; dx, dy_off, phase, wrap_f, prev = rng.uniform(-0.016, 0.016), rng.uniform(-0.014, 0.014), (di / 24.0) * 18.0, [], -1.0; SA.keyframe_visibility(drop, [(1044, 1172)], C.TOTAL_FRAMES)
        for f in range(1044, 1174, 3):
            cyc = ((f - 1044 + phase) % 18.0) / 18.0
            if prev > cyc: wrap_f.append(f - 3)
            prev, z0 = cyc, C._lerp(z_hole0 - 0.010, 0.046, C.bag_deflate_at(f)); _kf(drop, "location", (dx * (0.4 + 2.4 * cyc), C.Y_BAG_FRONT - 0.098 * cyc + dy_off * cyc, C.Z_BENCH + max(0.006, z0 * (1.0 - cyc * cyc))), f)
        if wrap_f: SA.set_fcurve_interp(drop, interp="CONSTANT", frames=wrap_f, data_paths=("location",))
        droplets.append(drop)
    for mi, (ox, oy, oz, r_b) in enumerate(((0.0, 0.0, 0.055, 0.072), (-0.045, -0.015, 0.042, 0.058), (0.045, -0.010, 0.044, 0.060))):
        bm_m = bmesh.new(); bmesh.ops.create_uvsphere(bm_m, u_segments=16, v_segments=12, radius=1.0); mist = _finish_mesh(f"P17_SandMist_{mi}", bm_m, [mats["sand_mist"]], col, (C.X_BAG + ox, mound_y + oy, C.Z_BENCH + oz), smooth=True); mist.visible_shadow = False
        for f in range(1044, 1180, 6): r = r_b * (0.35 + 0.85 * C.sand_pour_rate_at(f)); _kf(mist, "scale", (r * 1.25, r, r * 0.72), f)
        SA.keyframe_visibility(mist, [(1044, 1176)], C.TOTAL_FRAMES); droplets.append(mist)
    return stream, pile, droplets
def build_brick_and_sandbag(scene: Any, col: Any) -> dict[str, Any]:
    """Build 3D multi-course red clay brick pier, coarse 2K burlap sandbag, granular pour & blended sand mound."""
    mats = _build_materials(); brick_pier, brick_chunks = _build_brick_pier(col, mats); sandbag_obj, bag_extras = _build_sandbag(col, mats); sand_stream, sand_pile, sand_droplets = _build_sand_waterfall_and_pile(col, mats)
    for m_key, ref_obj in (("brick_ext", brick_pier), ("brick_mortar", brick_pier), ("burlap_tie", sandbag_obj), ("sand_pile", sand_pile), ("sand_grain", sand_pile), ("sand_cavity", bag_extras[2])):
        for n in mats[m_key].node_tree.nodes:
            if n.type == "TEX_COORD" and n.object is None: n.object = ref_obj
    return {"sandbag_obj": sandbag_obj, "brick_pier": brick_pier, "sand_stream": sand_stream, "sand_pile": sand_pile, "materials": mats, "brick_chunks": brick_chunks, "bag_extras": bag_extras, "sand_droplets": sand_droplets}
