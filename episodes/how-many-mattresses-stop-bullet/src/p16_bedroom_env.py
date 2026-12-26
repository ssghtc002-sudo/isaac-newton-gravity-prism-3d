"""p16_bedroom_env.py — S3-16 Mode-D Cozy Nocturnal Bedroom, Nightstand, Lamp, Clock, Bed Frame & Lighting (<= 350 lines)."""
from __future__ import annotations
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, p16_contract as P16C, studio_animation as SA, studio_compositor as SC  # noqa: E402
WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1, WIN2_Y0, WIN2_Y1 = 0.15, 1.55, 0.88, 2.38, -0.64, -0.06
_SEG_DIGITS: dict[str, tuple[str, ...]] = {"1": ("b", "c"), "4": ("f", "g", "b", "c"), "5": ("a", "f", "g", "c", "d")}
def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir(): return out
    toks = (("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")), ("ao", ("_ambientocclusion", "_ao")),
            ("metallic", ("_metalness", "_metallic", "_metal")), ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower(): continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out
def resolve_pbr_maps(asset_id: str, source: str = "ph", res: str = "2k", drop_metallic: bool = False) -> dict[str, Path]:
    sub, bucket, ec = f"{asset_id}_{res}", ("textures_ph" if source == "ph" else "textures_acg"), Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for cand in (_EP_PBR / sub, ec / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
        if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
        if drop_metallic: maps.pop("metallic", None)
        return maps
    except Exception: return {}
def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if smooth else "LINEAR")
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def make_bsdf_mat(name: str, local_root: Any, base_col: tuple[float, float, float, float], rough: float = 0.5, met: float = 0.0, coat: float = 0.0, sheen: float = 0.0, n_scale: float = 0.0, b_str: float = 0.0, b_dist: float = 0.001, spec_ior: float = 0.45) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = base_col, rough, met
    for k, v in (("Specular IOR Level", spec_ior), ("Coat Weight", coat), ("Sheen Weight", sheen)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    if n_scale > 0.0 and b_str > 0.0:
        tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        tc.object, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = local_root, n_scale, 6.0, b_str, b_dist
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def make_pbr_mat(name: str, asset_id: str, local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0, box_proj: bool = True, normal_str: float = 0.45, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, sat: float = 1.0, val: float = 1.0, sheen: float = 0.0, coat: float = 0.0, drop_metallic: bool = False, fallback_id: str | None = None, fallback_rgba: tuple[float, float, float, float] = (0.12, 0.10, 0.08, 1.0), fallback_rough: float = 0.65, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float | None = None) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_id, source=source, res=res, drop_metallic=drop_metallic) or (resolve_pbr_maps(fallback_id, source=source, res=res, drop_metallic=drop_metallic) if fallback_id else {})
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), sheen=sheen, coat=coat, n_scale=32.0, b_str=0.06, spec_ior=(0.45 if spec_ior is None else spec_ior))
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=box_proj, box_blend=0.25, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
    nt = mat.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        if (abs(sat - 1.0) > 1e-3 or abs(val - 1.0) > 1e-3) and bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0])
            hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat, val
            nt.links.new(src, hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        if min_rough > 0.0 or max_rough < 1.0:
            r_in = bsdf.inputs["Roughness"]
            if r_in.is_linked:
                r_src = r_in.links[0].from_socket; nt.links.remove(r_in.links[0])
                cl = nt.nodes.new("ShaderNodeClamp"); cl.clamp_type, cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = "MINMAX", float(min_rough), float(max_rough)
                nt.links.new(r_src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], r_in)
            else: r_in.default_value = max(float(min_rough), min(float(max_rough), float(r_in.default_value)))
        for k, v in (("Specular IOR Level", spec_ior), ("Sheen Weight", sheen), ("Coat Weight", coat)):
            if v is not None and k in bsdf.inputs: bsdf.inputs[k].default_value = float(v)
        if drop_metallic and not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = 0.0
    return mat
def _make_plaster_mat(name: str, local_root: Any, col_lo: tuple[float, float, float, float], col_hi: tuple[float, float, float, float]) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); n = nt.nodes.new; bsdf, tc = n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"); tc.object = local_root
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.32
    n_c, mx_c = n("ShaderNodeTexNoise"), n("ShaderNodeMix"); n_c.inputs["Scale"].default_value, n_c.inputs["Detail"].default_value = 2.4, 4.0
    mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", "MIX", True, col_lo, col_hi
    nt.links.new(tc.outputs["Object"], n_c.inputs["Vector"]); nt.links.new(_mr(nt, n_c.outputs["Fac"], 0.28, 0.72), mx_c.inputs[0]); nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])
    n_r = n("ShaderNodeTexNoise"); n_r.inputs["Scale"].default_value, n_r.inputs["Detail"].default_value = 16.0, 5.0
    nt.links.new(tc.outputs["Object"], n_r.inputs["Vector"]); nt.links.new(_mr(nt, n_r.outputs["Fac"], 0.25, 0.75, 0.70, 0.80), bsdf.inputs["Roughness"])
    n1, b1, n2, b2 = n("ShaderNodeTexNoise"), n("ShaderNodeBump"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, b1.inputs["Strength"].default_value, b1.inputs["Distance"].default_value = 5.6, 4.0, 0.11, 0.0016
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, b2.inputs["Strength"].default_value, b2.inputs["Distance"].default_value = 140.0, 6.0, 0.24, 0.0008
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"]); nt.links.new(n1.outputs["Fac"], b1.inputs["Height"]); nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n2.outputs["Fac"], b2.inputs["Height"]); nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"]); nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _make_special_mats(local_root: Any, bulb_z: float) -> dict[str, bpy.types.Material]:
    def _fg(nm: str, tr_c: tuple[float, float, float, float], gl_c: tuple[float, float, float, float], rgh: float, bld: float) -> bpy.types.Material:
        m, nt, out = _new_nt(nm); lp, tr, gl, lw, mx1, mx2 = (nt.nodes.new(t) for t in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeMixShader"))
        tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = tr_c, gl_c, rgh, bld
        nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
        nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return m
    def _em(nm: str, rgba: tuple[float, float, float, float], strg: float) -> bpy.types.Material:
        m, nt, out = _new_nt(nm); em, lp, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = rgba, strg
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return m
    m_curt, nt, out = _new_nt("Mat_P16_SheerCurtain"); n = nt.nodes.new; bsdf = n("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.58, 0.62, 0.70, 1.0), 0.90
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.48
    tc, wx, wy, mx_w, bmp = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeBump")); tc.object = local_root
    for w, d, sc in ((wx, "X", 85.0), (wy, "Z", 92.0)): w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, sc, 0.7; nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    mx_w.data_type, mx_w.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "FLOAT", 0.5, 0.22, 0.0005
    nt.links.new(wx.outputs["Fac"], mx_w.inputs[2]); nt.links.new(wy.outputs["Fac"], mx_w.inputs[3]); nt.links.new(mx_w.outputs[0], bmp.inputs["Height"])
    tl, tr, lp = n("ShaderNodeBsdfTranslucent"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeLightPath"); tl.inputs["Color"].default_value, tr.inputs["Color"].default_value = (0.48, 0.60, 0.84, 1.0), (0.86, 0.90, 0.96, 1.0)
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], tl.inputs["Normal"])
    mx1, mx2, mx3 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader"), n("ShaderNodeMixShader"); mx1.inputs["Fac"].default_value, mx2.inputs["Fac"].default_value = 0.44, 0.24
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx1.inputs[2]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx3.inputs["Fac"]); nt.links.new(mx2.outputs["Shader"], mx3.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx3.inputs[2]); nt.links.new(mx3.outputs["Shader"], out.inputs["Surface"])
    m_sky, nt2, out2 = _new_nt("Mat_P16_MoonIndigoSky"); n2 = nt2.nodes.new; tc2, sep2 = n2("ShaderNodeTexCoord"), n2("ShaderNodeSeparateXYZ"); tc2.object = local_root; nt2.links.new(tc2.outputs["Object"], sep2.inputs["Vector"])
    cr = n2("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = 0.0, (0.008, 0.020, 0.052, 1.0); cr.color_ramp.elements.new(0.36).color = (0.024, 0.056, 0.145, 1.0); cr.color_ramp.elements[-1].position, cr.color_ramp.elements[-1].color = 1.0, (0.004, 0.012, 0.038, 1.0)
    nt2.links.new(_mr(nt2, sep2.outputs["Z"], 0.72, 2.45), cr.inputs["Fac"])
    dy, dz = _math(nt2, "SUBTRACT", sep2.outputs["Y"], 0.42), _math(nt2, "SUBTRACT", sep2.outputs["Z"], 1.92)
    dist = _math(nt2, "SQRT", _math(nt2, "MAXIMUM", _math(nt2, "ADD", _math(nt2, "MULTIPLY", dy, dy), _math(nt2, "MULTIPLY", dz, dz)), 1e-6))
    n_cl = n2("ShaderNodeTexNoise"); n_cl.inputs["Scale"].default_value, n_cl.inputs["Detail"].default_value = 2.6, 5.0; nt2.links.new(tc2.outputs["Object"], n_cl.inputs["Vector"])
    mx_h = n2("ShaderNodeMix"); mx_h.data_type, mx_h.blend_type, mx_h.clamp_factor, mx_h.inputs[7].default_value = "RGBA", "MIX", True, (0.14, 0.26, 0.52, 1.0)
    nt2.links.new(_math(nt2, "MULTIPLY", _mr(nt2, dist, 0.08, 1.65, 1.0, 0.0, True), _mr(nt2, n_cl.outputs["Fac"], 0.28, 0.76, 0.48, 1.0), True), mx_h.inputs[0]); nt2.links.new(cr.outputs["Color"], mx_h.inputs[6])
    em2, lp2, tr2, mxs2 = (n2(t) for t in ("ShaderNodeEmission", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader")); em2.inputs["Strength"].default_value = 2.15
    nt2.links.new(mx_h.outputs[2], em2.inputs["Color"]); nt2.links.new(lp2.outputs["Is Shadow Ray"], mxs2.inputs["Fac"]); nt2.links.new(em2.outputs["Emission"], mxs2.inputs[1]); nt2.links.new(tr2.outputs["BSDF"], mxs2.inputs[2]); nt2.links.new(mxs2.outputs["Shader"], out2.inputs["Surface"])
    m_art, nt3, out3 = _new_nt("Mat_P16_WallArt"); b3 = nt3.nodes.new("ShaderNodeBsdfPrincipled"); b3.inputs["Roughness"].default_value = 0.80
    tc3, sep3, ns3 = nt3.nodes.new("ShaderNodeTexCoord"), nt3.nodes.new("ShaderNodeSeparateXYZ"), nt3.nodes.new("ShaderNodeTexNoise"); tc3.object = local_root; ns3.inputs["Scale"].default_value, ns3.inputs["Detail"].default_value = 3.6, 5.0
    nt3.links.new(tc3.outputs["Object"], sep3.inputs["Vector"]); nt3.links.new(tc3.outputs["Object"], ns3.inputs["Vector"])
    cr3 = nt3.nodes.new("ShaderNodeValToRGB"); cr3.color_ramp.elements[0].position, cr3.color_ramp.elements[0].color = 0.14, (0.030, 0.052, 0.110, 1.0); cr3.color_ramp.elements.new(0.46).color = (0.12, 0.16, 0.24, 1.0); cr3.color_ramp.elements.new(0.68).color = (0.52, 0.34, 0.18, 1.0); cr3.color_ramp.elements[-1].position, cr3.color_ramp.elements[-1].color = 0.88, (0.66, 0.60, 0.52, 1.0)
    nt3.links.new(_mr(nt3, _math(nt3, "ADD", sep3.outputs["Z"], ns3.outputs["Fac"]), 1.48, 2.74), cr3.inputs["Fac"]); nt3.links.new(cr3.outputs["Color"], b3.inputs["Base Color"]); nt3.links.new(b3.outputs["BSDF"], out3.inputs["Surface"])
    def _mk_shade(nm: str, bz: float, e_hi: float, e_lo: float) -> bpy.types.Material:
        ms = make_pbr_mat(nm, "rough_linen", local_root, scale=4.0, box_proj=False, normal_str=0.42, rough_mult=1.08, min_rough=0.78, tint=(0.98, 0.78, 0.52, 1.0), sat=0.55, val=1.10, sheen=0.45, drop_metallic=True, fallback_rgba=(0.82, 0.72, 0.58, 1.0))
        nt4 = ms.node_tree; n4 = nt4.nodes.new; b4, o4 = next((x for x in nt4.nodes if x.type == "BSDF_PRINCIPLED"), None), next((x for x in nt4.nodes if x.type == "OUTPUT_MATERIAL"), None)
        if b4 and o4:
            if "Subsurface Weight" in b4.inputs: b4.inputs["Subsurface Weight"].default_value = 0.55
            tc4, sep4 = n4("ShaderNodeTexCoord"), n4("ShaderNodeSeparateXYZ"); tc4.object = local_root; nt4.links.new(tc4.outputs["Object"], sep4.inputs["Vector"])
            dz4 = _math(nt4, "ABSOLUTE", _math(nt4, "SUBTRACT", sep4.outputs["Z"], bz)); cr4 = n4("ShaderNodeValToRGB")
            cr4.color_ramp.elements[0].position, cr4.color_ramp.elements[0].color = 0.0, (1.00, 0.68, 0.24, 1.0); cr4.color_ramp.elements.new(0.48).color = (1.00, 0.44, 0.12, 1.0); cr4.color_ramp.elements[-1].position, cr4.color_ramp.elements[-1].color = 1.0, (0.78, 0.28, 0.07, 1.0)
            nt4.links.new(_mr(nt4, dz4, 0.0, 0.135), cr4.inputs["Fac"])
            em4, ad4, lp4, tr4, mx4 = (n4(t) for t in ("ShaderNodeEmission", "ShaderNodeAddShader", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
            nt4.links.new(cr4.outputs["Color"], em4.inputs["Color"]); nt4.links.new(_mr(nt4, dz4, 0.0, 0.135, e_hi, e_lo), em4.inputs["Strength"])
            nt4.links.new(b4.outputs["BSDF"], ad4.inputs[0]); nt4.links.new(em4.outputs["Emission"], ad4.inputs[1]); nt4.links.new(lp4.outputs["Is Shadow Ray"], mx4.inputs["Fac"])
            nt4.links.new(ad4.outputs["Shader"], mx4.inputs[1]); nt4.links.new(tr4.outputs["BSDF"], mx4.inputs[2]); nt4.links.new(mx4.outputs["Shader"], o4.inputs["Surface"])
        return ms
    return {"glass": _fg("Mat_P16_WinGlass", (0.94, 0.96, 0.99, 1.0), (0.84, 0.90, 0.98, 1.0), 0.018, 0.10), "acrylic": _fg("Mat_P16_ClockAcrylic", (0.80, 0.80, 0.82, 1.0), (0.90, 0.92, 0.95, 1.0), 0.025, 0.14),
            "bulb": _em("Mat_P16_LampBulb", (1.00, 0.62, 0.20, 1.0), 12.0), "led_on": _em("Mat_P16_ClockLEDOn", (1.00, 0.045, 0.014, 1.0), 5.5), "curtain": m_curt, "moon_sky": m_sky, "wall_art": m_art,
            "shade": _mk_shade("Mat_P16_LampShade", bulb_z, 3.0, 0.70), "side_shade": _mk_shade("Mat_P16_SideLampShade", 0.905, 1.95, 0.50)}
def _build_materials(local_root: Any, bulb_z: float) -> dict[str, bpy.types.Material]:
    mats = _make_special_mats(local_root, bulb_z)
    mats.update({"floor": make_pbr_mat("Mat_P16_HardwoodFloor", "wood_floor", local_root, scale=0.62, box_proj=True, normal_str=0.52, rough_mult=0.84, min_rough=0.28, max_rough=0.68, tint=(0.66, 0.50, 0.36, 1.0), coat=0.05, fallback_id="brown_planks_03", fallback_rgba=(0.090, 0.058, 0.034, 1.0)),
                 "rug": make_pbr_mat("Mat_P16_BedsideRug", "hessian_380", local_root, scale=2.20, box_proj=True, normal_str=0.68, rough_mult=1.12, min_rough=0.84, tint=(0.72, 0.68, 0.62, 1.0), sat=0.25, val=0.72, sheen=0.58, drop_metallic=True, fallback_id="terry_cloth", fallback_rgba=(0.24, 0.22, 0.20, 1.0)),
                 "wall": _make_plaster_mat("Mat_P16_WarmPlasterWall", local_root, (0.210, 0.178, 0.148, 1.0), (0.264, 0.226, 0.190, 1.0)),
                 "alcove": _make_plaster_mat("Mat_P16_AlcoveDark", local_root, (0.045, 0.045, 0.055, 1.0), (0.060, 0.060, 0.072, 1.0)),
                 "walnut": make_pbr_mat("Mat_P16_WalnutWood", "oak_veneer_01", local_root, scale=1.25, box_proj=True, normal_str=0.24, rough_mult=1.02, min_rough=0.34, max_rough=0.68, spec_ior=0.38, tint=(0.36, 0.24, 0.17, 1.0), fallback_id="wood_table_001", fallback_rgba=(0.11, 0.062, 0.032, 1.0), fallback_rough=0.42)})
    for k, nm, col, rgh, met, ns, bs, bd, si in (
        ("crown", "Mat_P16_CreamCrown", (0.76, 0.72, 0.65, 1.0), 0.52, 0.0, 32.0, 0.03, 0.0006, 0.38), ("ceil", "Mat_P16_NightCeiling", (0.42, 0.39, 0.35, 1.0), 0.88, 0.0, 24.0, 0.035, 0.0008, 0.30),
        ("bronze", "Mat_P16_DarkBronze", (0.042, 0.038, 0.036, 1.0), 0.28, 0.88, 55.0, 0.025, 0.0003, 0.45), ("brass", "Mat_P16_BrushedBrass", (0.78, 0.58, 0.28, 1.0), 0.22, 0.94, 95.0, 0.02, 0.0002, 0.45),
        ("mat_board", "Mat_P16_ArtMatBoard", (0.78, 0.75, 0.69, 1.0), 0.84, 0.0, 120.0, 0.04, 0.0004, 0.45), ("clock_body", "Mat_P16_ClockPolymer", (0.015, 0.015, 0.017, 1.0), 0.38, 0.0, 180.0, 0.08, 0.0004, 0.49),
        ("clock_trim", "Mat_P16_ClockTrim", (0.09, 0.095, 0.105, 1.0), 0.26, 0.88, 80.0, 0.015, 0.0002, 0.45), ("clock_face", "Mat_P16_ClockFace", (0.005, 0.005, 0.006, 1.0), 0.88, 0.0, 0.0, 0.0, 0.001, 0.45),
        ("led_off", "Mat_P16_ClockLEDOff", (0.020, 0.004, 0.004, 1.0), 0.45, 0.0, 0.0, 0.0, 0.001, 0.45)): mats[k] = make_bsdf_mat(nm, local_root, col, rough=rgh, met=met, n_scale=ns, b_str=bs, b_dist=bd, spec_ior=si)
    return mats
def box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, plank_uv: bool = False, uv_scale: float = 1.0, bevel_segs: int = 2, smooth_bevel: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); uv_lay = bm.loops.layers.uv.verify() if plank_uv else None
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z); f.smooth = (smooth_bevel and max(ax, ay, az) < 0.96)
        if uv_lay is not None:
            for lp in f.loops: p = lp.vert.co; u, v = (p.y, p.z) if (ax >= ay and ax >= az) else ((p.x, p.z) if ay >= az else (p.x, p.y)); lp[uv_lay].uv = (u * uv_scale, v * uv_scale)
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj
def _add_lathe(bm: Any, prof: tuple[tuple[float, float], ...], n: int, cx: float, cy: float, z0: float, mat_idx: int, cap_bot: bool = True, cap_top: bool = True) -> None:
    rings = [[bm.verts.new((cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n), z0 + dz)) for i in range(n)] for r, dz in prof]
    for k in range(len(rings) - 1):
        for i in range(n): j = (i + 1) % n; f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])); f.smooth, f.material_index = True, mat_idx
    if cap_bot: f = bm.faces.new(list(reversed(rings[0]))); f.smooth, f.material_index = False, mat_idx
    if cap_top: f = bm.faces.new(rings[-1]); f.smooth, f.material_index = False, mat_idx
def _build_window_and_art(mats: dict[str, Any], col: Any, parent: Any, rx0: float, ry1: float) -> list[bpy.types.Object]:
    specs: list[tuple[Any, ...]] = [("MoonBackdrop", rx0 - 0.72, rx0 - 0.68, -0.96, 1.95, 0.55, 2.75, "moon_sky", 0.0, False), ("MoonAlcoveTop", rx0 - 0.72, rx0 - 0.15, -0.96, 1.95, 2.70, 2.76, "alcove", 0.0, False),
                                    ("MoonAlcoveBot", rx0 - 0.72, rx0 - 0.15, -0.96, 1.95, 0.52, 0.58, "alcove", 0.0, False), ("MoonAlcoveS", rx0 - 0.72, rx0 - 0.15, -0.98, -0.92, 0.55, 2.75, "alcove", 0.0, False),
                                    ("MoonAlcoveN", rx0 - 0.72, rx0 - 0.15, 1.92, 1.98, 0.55, 2.75, "alcove", 0.0, False)]
    for pfx, ya, yb, mv, tz in (("Win", WIN_Y0, WIN_Y1, 0.85, 1.935), ("Win2", WIN2_Y0, WIN2_Y1, -0.35, 1.555)):
        specs.extend(((f"{pfx}Sill", rx0 - 0.16, rx0 + 0.06, ya - 0.05, yb + 0.05, WIN_Z0 - 0.032, WIN_Z0 + 0.005, "walnut", 0.003, True), (f"{pfx}Head", rx0 - 0.16, rx0 + 0.02, ya - 0.04, yb + 0.04, WIN_Z1, WIN_Z1 + 0.036, "walnut", 0.002, True),
                      (f"{pfx}JambS", rx0 - 0.16, rx0 + 0.02, ya - 0.032, ya + 0.004, WIN_Z0, WIN_Z1, "walnut", 0.002, True), (f"{pfx}JambN", rx0 - 0.16, rx0 + 0.02, yb - 0.004, yb + 0.032, WIN_Z0, WIN_Z1, "walnut", 0.002, True),
                      (f"{pfx}MullionV", rx0 - 0.11, rx0 - 0.07, mv - 0.015, mv + 0.015, WIN_Z0 + 0.01, WIN_Z1 - 0.01, "bronze", 0.0015, False), (f"{pfx}TransomH", rx0 - 0.11, rx0 - 0.07, ya + 0.01, yb - 0.01, tz - 0.015, tz + 0.015, "bronze", 0.0015, False),
                      (f"{pfx}Glass", rx0 - 0.095, rx0 - 0.088, ya + 0.005, yb - 0.005, WIN_Z0 + 0.006, WIN_Z1 - 0.006, "glass", 0.0, False)))
    objs = [box_mesh(f"Env_P16_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, parent, bevel=bv, plank_uv=pu) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu in specs]
    objs[0].visible_diffuse = False  # MoonBackdrop
    me_r = bpy.data.meshes.new("Mesh_Env_P16_CurtainRod"); me_r.materials.append(mats["brass"]); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0105, radius2=0.0105, depth=2.66, matrix=Matrix.Translation((rx0 + 0.10, 0.43, 2.46)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    for by in (-0.82, 0.05, 1.70): bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.007, radius2=0.007, depth=0.10, matrix=Matrix.Translation((rx0 + 0.05, by, 2.46)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
    for fy in (-0.91, 1.79): bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.018, matrix=Matrix.Translation((rx0 + 0.10, fy, 2.46)))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_r); bm.free(); o_rod = bpy.data.objects.new("Env_P16_CurtainRod", me_r); o_rod.parent = parent; col.objects.link(o_rod); objs.append(o_rod)
    for tag, ya, yb in (("SW", -0.80, -0.44), ("S", -0.04, 0.40), ("N", 1.30, 1.74)):
        me_c = bpy.data.meshes.new(f"Mesh_Env_P16_Curtain_{tag}"); me_c.materials.append(mats["curtain"]); bm, ny, nz = bmesh.new(), 26, 20
        grid = [[bm.verts.new((rx0 + 0.115 + (0.032 * math.sin((iy / (ny - 1)) * 9.0 * math.pi) + 0.010 * math.sin((iy / (ny - 1)) * 17.0 * math.pi + 0.6)) * (0.68 + 0.32 * (1.0 - iz / (nz - 1))), ya + (yb - ya) * (iy / (ny - 1)) + (1.0 - iz / (nz - 1)) * (0.032 if tag != "N" else -0.032) * (0.35 + 0.65 * ((iy / (ny - 1)) if tag != "N" else 1.0 - (iy / (ny - 1)))), 0.03 + 2.41 * (iz / (nz - 1)))) for iz in range(nz)] for iy in range(ny)]
        for iy in range(ny - 1):
            for iz in range(nz - 1): bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1])).smooth = True
        bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me_c); bm.free(); o_c = bpy.data.objects.new(f"Env_P16_Curtain_{tag}", me_c); o_c.parent = parent; col.objects.link(o_c); objs.append(o_c)
    ax0, ax1, az0, az1, fw, sy0, sy1, sz0, sz1, sw = -0.64, 0.64, 1.66, 2.28, 0.032, -1.26, -0.84, 1.18, 1.66, 0.028
    objs.extend(box_mesh(f"Env_P16_ArtFrame_{tg}", x0, x1, ry1 - 0.048, ry1, z0, z1, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True) for tg, x0, x1, z0, z1 in (("Top", ax0, ax1, az1 - fw, az1), ("Bot", ax0, ax1, az0, az0 + fw), ("L", ax0, ax0 + fw, az0 + fw, az1 - fw), ("R", ax1 - fw, ax1, az0 + fw, az1 - fw)))
    objs.extend((box_mesh("Env_P16_ArtMat", ax0 + fw, ax1 - fw, ry1 - 0.022, ry1 - 0.002, az0 + fw, az1 - fw, [mats["mat_board"]], col, parent), box_mesh("Env_P16_ArtCanvas", ax0 + 0.09, ax1 - 0.09, ry1 - 0.026, ry1 - 0.018, az0 + 0.08, az1 - 0.08, [mats["wall_art"]], col, parent)))
    objs.extend(box_mesh(f"Env_P16_SideArt_{tg}", rx0, rx0 + 0.042, y0, y1, z0, z1, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True) for tg, y0, y1, z0, z1 in (("Top", sy0, sy1, sz1 - sw, sz1), ("Bot", sy0, sy1, sz0, sz0 + sw), ("S", sy0, sy0 + sw, sz0 + sw, sz1 - sw), ("N", sy1 - sw, sy1, sz0 + sw, sz1 - sw)))
    objs.extend((box_mesh("Env_P16_SideArtMat", rx0 + 0.002, rx0 + 0.020, sy0 + sw, sy1 - sw, sz0 + sw, sz1 - sw, [mats["mat_board"]], col, parent), box_mesh("Env_P16_SideArtCanvas", rx0 + 0.018, rx0 + 0.024, sy0 + 0.065, sy1 - 0.065, sz0 + 0.065, sz1 - 0.065, [mats["wall_art"]], col, parent))); return objs
def _build_nightstand_lamp_clock(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> list[bpy.types.Object]:
    lp, cp = tuple(getattr(C, "LAMP_POS", (-1.18, 1.55, 0.58))), tuple(getattr(C, "CLOCK_POS", (-1.02, 1.38, 0.58)))
    lx, ly, lz = float(lp[0]), float(lp[1]), float(lp[2])
    ns_specs = (("NightstandTop", -1.42, -0.90, 1.24, 1.72, lz - 0.024, lz, 0.003, 3, True), ("NightstandBody", -1.40, -0.92, 1.26, 1.70, 0.16, lz - 0.024, 0.0025, 2, False),
                ("NightstandDrawerTop", -1.38, -0.94, 1.245, 1.262, 0.368, lz - 0.038, 0.0025, 2, False), ("NightstandDrawerBot", -1.38, -0.94, 1.245, 1.262, 0.178, 0.354, 0.0025, 2, False),
                ("SideTableTop", -2.46, -2.04, -1.34, -0.86, 0.538, 0.560, 0.003, 3, True), ("SideTableBody", -2.44, -2.06, -1.32, -0.88, 0.16, 0.538, 0.0025, 2, False), ("SideTableDrawer", -2.062, -2.045, -1.30, -0.90, 0.34, 0.522, 0.0025, 2, False))
    objs = [box_mesh(f"Prop_P16_{tg}", x0, x1, y0, y1, z0, z1, [mats["walnut"]], col, parent, bevel=bv, plank_uv=True, bevel_segs=bs, smooth_bevel=sb) for tg, x0, x1, y0, y1, z0, z1, bv, bs, sb in ns_specs]
    me_hw = bpy.data.meshes.new("Mesh_Prop_P16_NightstandHW"); me_hw.materials.append(mats["walnut"]); me_hw.materials.append(mats["brass"]); bm = bmesh.new()
    for sx, sy in ((-1.36, 1.30), (-0.96, 1.30), (-1.36, 1.66), (-0.96, 1.66), (-2.40, -1.28), (-2.10, -1.28), (-2.40, -0.92), (-2.10, -0.92)): _add_lathe(bm, ((0.011, 0.0), (0.012, 0.025)), 18, sx, sy, 0.0, 1); _add_lathe(bm, ((0.012, 0.025), (0.018, 0.160)), 18, sx, sy, 0.0, 0)
    for kz in (0.455, 0.266):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=22, radius1=0.0055, radius2=0.0055, depth=0.016, matrix=Matrix.Translation((-1.16, 1.238, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.012, radius2=0.013, depth=0.009, matrix=Matrix.Translation((-1.16, 1.228, kz)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=22, radius1=0.011, radius2=0.012, depth=0.012, matrix=Matrix.Translation((-2.036, -1.10, 0.43)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True; (setattr(f, "material_index", 1) if (0.0 < f.calc_center_median().y < 1.25) or f.calc_center_median().x > -2.042 else None)
    bm.to_mesh(me_hw); bm.free(); o_hw = bpy.data.objects.new("Prop_P16_NightstandHW", me_hw); o_hw.parent = parent; col.objects.link(o_hw); objs.append(o_hw)
    for tag, bx, by, bz, sc, smk in (("Lamp", lx, ly, lz, 1.0, "shade"), ("SideLamp", -2.22, -1.16, 0.56, 0.92, "side_shade")):
        me_lb = bpy.data.meshes.new(f"Mesh_Prop_P16_{tag}Base"); [me_lb.materials.append(mats[k]) for k in ("walnut", "brass", "bulb")]; bm = bmesh.new()
        _add_lathe(bm, tuple((r * sc, dz * sc) for r, dz in ((0.072, 0.0), (0.074, 0.012), (0.064, 0.026), (0.044, 0.055), (0.052, 0.140), (0.036, 0.210), (0.020, 0.240))), 44, bx, by, bz, 0)
        _add_lathe(bm, tuple((r * sc, dz * sc) for r, dz in ((0.020, 0.240), (0.012, 0.295), (0.018, 0.305), (0.018, 0.332))), 36, bx, by, bz, 1)
        bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=0.028 * sc, matrix=Matrix.Translation((bx, by, bz + 0.375 * sc)))
        for f in bm.faces: f.smooth = True; (setattr(f, "material_index", 2) if f.calc_center_median().z > bz + 0.340 * sc else None)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_lb); bm.free(); o_lb = bpy.data.objects.new(f"Prop_P16_{tag}Base", me_lb); o_lb.parent = parent; col.objects.link(o_lb); objs.append(o_lb)
        me_sh = bpy.data.meshes.new(f"Mesh_Prop_P16_{tag}Shade"); me_sh.materials.append(mats[smk]); me_sh.materials.append(mats["brass"]); bm = bmesh.new()
        _add_lathe(bm, tuple((r * sc, dz * sc) for r, dz in ((0.132, 0.240), (0.128, 0.305), (0.123, 0.370), (0.118, 0.435), (0.115, 0.500))), 64, bx, by, bz, 0, cap_bot=False, cap_top=False)
        bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028)
        for prof in (((0.134, 0.238), (0.134, 0.244), (0.130, 0.244), (0.130, 0.238)), ((0.117, 0.496), (0.117, 0.502), (0.113, 0.502), (0.113, 0.496))): _add_lathe(bm, tuple((r * sc, dz * sc) for r, dz in prof), 64, bx, by, bz, 1, cap_bot=False, cap_top=False)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); uv_s = bm.loops.layers.uv.verify()
        for f in bm.faces:
            f.smooth = True
            for lp_v in f.loops: p = lp_v.vert.co; lp_v[uv_s].uv = ((math.atan2(p.y - by, p.x - bx) / (2.0 * math.pi) + 0.5) * 3.0, (p.z - (bz + 0.240 * sc)) / (0.260 * sc))
        bm.to_mesh(me_sh); bm.free(); o_sh = bpy.data.objects.new(f"Prop_P16_{tag}Shade", me_sh); o_sh.parent = parent; col.objects.link(o_sh); objs.append(o_sh)
    c_root = bpy.data.objects.new("Prop_P16_AlarmClockRoot", None); c_root.location, c_root.rotation_euler, c_root.parent = Vector(cp), (0.0, 0.0, math.radians(22.0)), parent; col.objects.link(c_root)
    me_cb = bpy.data.meshes.new("Mesh_Prop_P16_ClockBody"); me_cb.materials.append(mats["clock_body"]); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.042)) @ Matrix.Diagonal((0.154, 0.064, 0.078, 1.0)))
    for v in bm.verts:
        if v.co.y < 0.0 and v.co.z > 0.02: v.co.y += 0.013
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0042, segments=3, affect="EDGES", clamp_overlap=True); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.92
    bm.to_mesh(me_cb); bm.free(); o_cb = bpy.data.objects.new("Prop_P16_ClockBody", me_cb); o_cb.parent = c_root; col.objects.link(o_cb)
    objs.extend((c_root, o_cb, box_mesh("Prop_P16_ClockSnooze", -0.028, 0.028, -0.008, 0.014, 0.079, 0.085, [mats["clock_trim"]], col, c_root, bevel=0.0015)))
    tilt = Matrix.Translation((0.0, -0.0265, 0.043)) @ Matrix.Rotation(math.radians(-9.5), 4, "X")
    me_ld = bpy.data.meshes.new("Mesh_Prop_P16_ClockLEDs"); [me_ld.materials.append(mats[k]) for k in ("clock_face", "led_on", "led_off")]; bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=tilt @ Matrix.Translation((0.0, 0.0012, 0.0)) @ Matrix.Diagonal((0.142, 0.002, 0.062, 1.0)))
    for f in bm.faces: f.material_index = 0
    sw, sh, st = 0.019, 0.019, 0.0038; sdef = {"a": (0.0, sh, sw, True), "g": (0.0, 0.0, sw, True), "d": (0.0, -sh, sw, True), "f": (-0.5 * sw, 0.5 * sh, sh - 0.001, False), "b": (0.5 * sw, 0.5 * sh, sh - 0.001, False), "e": (-0.5 * sw, -0.5 * sh, sh - 0.001, False), "c": (0.5 * sw, -0.5 * sh, sh - 0.001, False)}
    for dx, dig in ((-0.048, "1"), (-0.022, "1"), (0.018, "4"), (0.050, "5")):
        for sk, (ox, oz, sl, hz) in sdef.items():
            hl, ht = 0.5 * sl, 0.5 * st; pts2 = ((-hl, -ht), (hl, -ht), (hl, ht), (-hl, ht)) if hz else ((-ht, -hl), (ht, -hl), (ht, hl), (-ht, hl))
            vb, vf, mi = [bm.verts.new(tilt @ Vector((dx + ox + px, 0.0, oz + pz))) for px, pz in pts2], [bm.verts.new(tilt @ Vector((dx + ox + px, -0.0016, oz + pz))) for px, pz in pts2], (1 if sk in _SEG_DIGITS[dig] else 2)
            for fvs in (list(reversed(vb)), vf): bm.faces.new(fvs).material_index = mi
            for i in range(4): bm.faces.new((vb[i], vb[(i + 1) % 4], vf[(i + 1) % 4], vf[i])).material_index = mi
    for dz_c in (0.008, -0.008):
        dv = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.0024, radius2=0.0020, depth=0.0018, matrix=tilt @ Matrix.Translation((-0.004, -0.0010, dz_c)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))["verts"])
        for f in bm.faces:
            if any(v in dv for v in f.verts): f.material_index = 1; f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me_ld); bm.free()
    o_ld = bpy.data.objects.new("Prop_P16_ClockLEDs", me_ld); o_ld.parent = c_root; col.objects.link(o_ld); objs.extend((o_ld, box_mesh("Prop_P16_ClockAcrylic", -0.072, 0.072, -0.031, -0.029, 0.011, 0.075, [mats["acrylic"]], col, c_root, bevel=0.0005))); return objs
def _build_bed_frame(mats: dict[str, Any], col: Any, parent: Any, C: Any) -> list[bpy.types.Object]:
    (cx, cy), zt, swap_f, tf = tuple(getattr(C, "TOWER_CENTER_XY", (0.0, 1.120))), float(getattr(C, "Z_BED_FRAME_TOP", 0.480)), int(getattr(C, "TOWER_SWAP_FRAME", 1249)), int(getattr(C, "TOTAL_FRAMES", 1440))
    x0, x1, y0, y1 = cx - 0.84, cx + 0.84, cy - 0.66, cy + 0.66
    bed_specs = (("BedRailL", x0, x0 + 0.05, y0, y1, 0.28, zt, 0.003, 2, False), ("BedRailR", x1 - 0.05, x1, y0, y1, 0.28, zt, 0.003, 2, False), ("BedFootboard", x0, x1, y0 - 0.045, y0, 0.26, zt + 0.04, 0.004, 2, False),
                 ("BedDeck", x0 + 0.05, x1 - 0.05, y0, y1, zt - 0.040, zt, 0.0, 2, False), ("BedLegFL", x0 + 0.01, x0 + 0.07, y0 - 0.04, y0 + 0.02, 0.0, 0.28, 0.003, 2, False), ("BedLegFR", x1 - 0.07, x1 - 0.01, y0 - 0.04, y0 + 0.02, 0.0, 0.28, 0.003, 2, False),
                 ("BedLegMidL", cx - 0.035, cx + 0.035, cy - 0.30, cy - 0.24, 0.0, zt - 0.04, 0.002, 2, False), ("BedLegMidR", cx - 0.035, cx + 0.035, cy + 0.24, cy + 0.30, 0.0, zt - 0.04, 0.002, 2, False),
                 ("HeadboardPostL", x0 - 0.005, x0 + 0.055, y1, y1 + 0.070, 0.0, 1.54, 0.0035, 3, True), ("HeadboardPostR", x1 - 0.055, x1 + 0.005, y1, y1 + 0.070, 0.0, 1.54, 0.0035, 3, True), ("HeadboardTop", x0 - 0.014, x1 + 0.014, y1 - 0.006, y1 + 0.076, 1.54, 1.615, 0.007, 3, True), ("HeadboardMid", x0 + 0.055, x1 - 0.055, y1 + 0.008, y1 + 0.062, zt, zt + 0.070, 0.003, 2, True))
    objs = [box_mesh(f"Prop_P16_{tg}", a0, a1, b0, b1, c0, c1, [mats["walnut"]], col, parent, bevel=bv, plank_uv=True, bevel_segs=bs, smooth_bevel=sb) for tg, a0, a1, b0, b1, c0, c1, bv, bs, sb in bed_specs]
    objs.extend(box_mesh(f"Prop_P16_HeadboardSlat_{i:02d}", cx - 0.65 + i * 0.13 - 0.036, cx - 0.65 + i * 0.13 + 0.036, y1 + 0.018, y1 + 0.052, zt + 0.070, 1.54, [mats["walnut"]], col, parent, bevel=0.0025, plank_uv=True, bevel_segs=2, smooth_bevel=True) for i in range(11))
    for o in objs: SA.keyframe_visibility(o, [(swap_f, tf)], total_frames=tf)
    return objs
def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 85.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False, spot_blend: float = 0.45) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape, ld.size = ("SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"), float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), float(spot_blend)
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj
def _kf_energy(lobj: Any, keys: tuple[tuple[int, float], ...]) -> None:
    for fr, en in keys: lobj.data.energy = float(en); lobj.data.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(lobj.data, interp="CONSTANT", data_paths=("energy",))
def _setup_night_hdri(scene: Any) -> bpy.types.World:
    ec = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    exr_ov = next((p for p in (ec / "hdris/studio_small_09_4k.exr", Path("/tmp/studio_cc0_cache/hdris/studio_small_09_4k.exr"), Path("/mnt/studio_cache/cc0/hdris/studio_small_09_4k.exr")) if p.is_file()), None)
    try: world = cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=0.38, rot_z_deg=142.0, camera_bg_linear=(0.008, 0.015, 0.036), camera_bg_strength=0.55, exr_path_override=exr_ov)
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P16_BedroomNight"); world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground"); bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.032, 0.048, 0.095, 1.0), 0.38; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world
def build_bedroom_environment(scene: Any, col: Any, C: Any = None) -> dict[str, Any]:
    """Build S3-16 Mode-D Cozy Nocturnal Bedroom + Twin Moonlit Windows + Nightstand/Lamp/Clock + Bed Frame + QA2 Lighting."""
    C = P16C if C is None else C
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.40, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P16_BedroomRoot", None); env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(env_root)
    rx0, rx1, ry0, ry1, cz = float(getattr(C, "ROOM_X_MIN", -2.50)), float(getattr(C, "ROOM_X_MAX", 2.50)), float(getattr(C, "ROOM_Y_MIN", -2.60)), float(getattr(C, "ROOM_Y_MAX", 2.40)), float(getattr(C, "ROOM_Z_MAX", 2.90))
    lp, swf, tf = tuple(getattr(C, "LAMP_POS", (-1.18, 1.55, 0.58))), int(getattr(C, "TOWER_SWAP_FRAME", 1249)), int(getattr(C, "TOTAL_FRAMES", 1440))
    world, mats, ct = _setup_night_hdri(scene), _build_materials(env_root, bulb_z=float(lp[2]) + 0.375), cz + 0.04
    shell_specs = (("Floor", rx0 - 0.16, rx1 + 0.16, ry0 - 0.16, ry1 + 0.16, -0.06, 0.0, "floor", 0.0, True, 0.55), ("Ceiling", rx0 - 0.16, rx1 + 0.16, ry0 - 0.16, ry1 + 0.16, cz, cz + 0.08, "ceil", 0.0, False, 1.0),
                   ("WallBack_PosY", rx0 - 0.14, rx1 + 0.14, ry1, ry1 + 0.12, -0.01, ct, "wall", 0.0, False, 1.0), ("WallFront_NegY", rx0 - 0.14, rx1 + 0.14, ry0 - 0.12, ry0, -0.01, ct, "wall", 0.0, False, 1.0),
                   ("WallRight_PosX", rx1, rx1 + 0.12, ry0 - 0.10, ry1 + 0.10, -0.01, ct, "wall", 0.0, False, 1.0), ("WallWin_S", rx0 - 0.14, rx0, ry0 - 0.10, WIN2_Y0, -0.01, ct, "wall", 0.0, False, 1.0),
                   ("WallWin_Pier", rx0 - 0.14, rx0, WIN2_Y1, WIN_Y0, -0.01, ct, "wall", 0.0, False, 1.0), ("WallWin_N", rx0 - 0.14, rx0, WIN_Y1, ry1 + 0.10, -0.01, ct, "wall", 0.0, False, 1.0),
                   ("WallWin2_Apron", rx0 - 0.14, rx0, WIN2_Y0, WIN2_Y1, -0.01, WIN_Z0, "wall", 0.0, False, 1.0), ("WallWin2_Header", rx0 - 0.14, rx0, WIN2_Y0, WIN2_Y1, WIN_Z1, ct, "wall", 0.0, False, 1.0),
                   ("WallWin_Apron", rx0 - 0.14, rx0, WIN_Y0, WIN_Y1, -0.01, WIN_Z0, "wall", 0.0, False, 1.0), ("WallWin_Header", rx0 - 0.14, rx0, WIN_Y0, WIN_Y1, WIN_Z1, ct, "wall", 0.0, False, 1.0),
                   ("CrownBack", rx0 - 0.008, rx1 + 0.008, ry1 - 0.055, ry1 + 0.008, cz - 0.095, cz + 0.010, "crown", 0.006, False, 1.0), ("CrownFront", rx0 - 0.008, rx1 + 0.008, ry0 - 0.008, ry0 + 0.055, cz - 0.095, cz + 0.010, "crown", 0.006, False, 1.0),
                   ("CrownLeft", rx0 - 0.008, rx0 + 0.055, ry0 + 0.050, ry1 - 0.050, cz - 0.094, cz + 0.010, "crown", 0.006, False, 1.0), ("CrownRight", rx1 - 0.055, rx1 + 0.008, ry0 + 0.050, ry1 - 0.050, cz - 0.094, cz + 0.010, "crown", 0.006, False, 1.0),
                   ("BaseBack", rx0 - 0.006, rx1 + 0.006, ry1 - 0.018, ry1 + 0.006, -0.004, 0.105, "walnut", 0.0025, True, 1.0), ("BaseFront", rx0 - 0.006, rx1 + 0.006, ry0 - 0.006, ry0 + 0.018, -0.004, 0.105, "walnut", 0.0025, True, 1.0),
                   ("BaseLeft", rx0 - 0.006, rx0 + 0.018, ry0 + 0.016, ry1 - 0.016, -0.004, 0.104, "walnut", 0.0025, True, 1.0), ("BaseRight", rx1 - 0.018, rx1 + 0.006, ry0 + 0.016, ry1 - 0.016, -0.004, 0.104, "walnut", 0.0025, True, 1.0))
    room_objs = [box_mesh(f"Env_P16_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, env_root, bevel=bv, plank_uv=pu, uv_scale=us) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu, us in shell_specs]
    room_objs.append(box_mesh("Env_P16_BedsideRug", -2.12, -0.98, 0.35, 1.88, 0.001, 0.011, [mats["rug"]], col, env_root, bevel=0.004, bevel_segs=3, smooth_bevel=True))
    detail_objs, furn_objs, bed_objs = _build_window_and_art(mats, col, env_root, rx0, ry1), _build_nightstand_lamp_clock(mats, col, env_root, C), _build_bed_frame(mats, col, env_root, C)
    gp, zl, eye_tgt = tuple(getattr(C, "GLOCK_ROOT_POS", (0.0, -1.497, 0.912))), float(getattr(C, "Z_LINE", 0.960)), tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.240, 1.310)))
    g_aim = (float(gp[0]), float(gp[1]) + 0.010, zl - 0.015)
    l_specs = (
        ("lamp", "L_P16_LampPractical", "POINT", (lp[0], lp[1], lp[2] + 0.375), None, 48.0, (1.00, 0.54, 0.19), 0.08, 0.08, 85.0, True, True, 1.0, 1.0, 0.45), ("side_lamp", "L_P16_SideLampPractical", "POINT", (-2.22, -1.16, 0.905), None, 10.0, (1.00, 0.58, 0.22), 0.06, 0.06, 85.0, True, True, 1.0, 1.0, 0.45),
        ("warm_key", "L_P16_WarmKey", "AREA", (-1.18, 0.42, 1.72), (0.0, 1.18, 1.12), 42.0, (1.00, 0.72, 0.44), 0.90, 0.72, 72.0, False, True, 1.0, 1.0, 0.45), ("moon_rim", "L_P16_MoonRim", "AREA", (rx0 + 0.12, 0.85, 1.92), (0.12, 1.05, 1.05), 145.0, (0.42, 0.66, 1.00), 0.85, 1.15, 60.0, False, True, 1.0, 0.50, 0.45),
        ("moon_win_south", "L_P16_MoonWinSouth", "AREA", (rx0 + 0.38, -0.35, 1.64), (-0.40, -0.50, 0.88), 24.0, (0.36, 0.68, 1.00), 0.44, 0.72, 64.0, False, True, 1.0, 0.45, 0.45), ("moon_shaft", "L_P16_MoonShaft", "SPOT", (rx0 + 0.06, 0.85, 2.04), (0.28, 0.72, 0.45), 185.0, (0.46, 0.70, 1.00), 0.14, 0.14, 48.0, False, True, 1.0, 1.0, 0.55),
        ("warm_fill", "L_P16_WarmFill", "AREA", (0.85, -0.70, 1.50), (0.0, 1.12, 1.08), 4.0, (1.00, 0.76, 0.50), 1.30, 1.00, 105.0, False, True, 1.0, 1.0, 0.45), ("gun_key", "L_P16_GunKey", "SPOT", (g_aim[0] + 0.72, g_aim[1] - 0.42, g_aim[2] + 0.36), g_aim, 15.0, (1.00, 0.74, 0.46), 0.18, 0.18, 44.0, True, True, 0.45, 0.95, 0.50),
        ("gun_moon_rim", "L_P16_GunMoonRim", "SPOT", (g_aim[0] - 0.54, g_aim[1] + 0.40, g_aim[2] + 0.56), (g_aim[0], g_aim[1] - 0.03, g_aim[2] + 0.015), 34.0, (0.42, 0.68, 1.00), 0.14, 0.14, 46.0, True, True, 0.48, 1.05, 0.45), ("hair_rim", "L_P16_HairRim", "SPOT", (-0.58, 1.86, 2.06), (0.0, 1.24, 1.36), 62.0, (0.50, 0.74, 1.00), 0.18, 0.18, 52.0, True, True, 0.80, 1.30, 0.45),
        ("ladder_fill", "L_P16_LadderPracticalFill", "AREA", (2.18, -0.45, 1.58), (0.98, 0.78, 0.76), 0.0, (1.00, 0.62, 0.28), 1.30, 1.15, 92.0, False, True, 1.0, 0.0, 0.45), ("floor_bounce", "L_P16_FloorLadderBounce", "AREA", (1.96, 0.02, 0.58), (1.04, 0.78, 0.16), 0.0, (1.00, 0.58, 0.24), 1.15, 0.65, 96.0, False, True, 1.0, 0.0, 0.45),
        ("right_ambient", "L_P16_RightCornerAmbient", "AREA", (1.72, 1.45, 2.38), (1.35, 0.85, 0.45), 0.0, (0.48, 0.66, 0.96), 1.10, 1.10, 100.0, False, True, 1.0, 0.0, 0.45), ("tower_back_rim", "L_P16_TowerBackRim", "SPOT", (1.62, 2.08, 2.74), (0.46, 0.84, 1.94), 0.0, (0.76, 0.88, 1.00), 0.16, 0.16, 54.0, True, True, 0.90, 1.30, 0.45),
        ("tower_crown_rim", "L_P16_TowerCrownKicker", "SPOT", (-0.52, 2.06, 2.76), (0.28, 0.84, 2.18), 0.0, (1.00, 0.80, 0.54), 0.15, 0.15, 56.0, True, True, 0.70, 1.35, 0.45), ("eye_catchlight", "L_P16_EyeCatchlight", "AREA", (-0.12, 0.52, 1.78), eye_tgt, 95.0, (0.96, 0.98, 1.00), 0.030, 0.030, 42.0, True, False, 0.0, 1.0, 0.45))
    light_map = {k: _add_light(nm, col, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, False, sb) for k, nm, lt, loc, tgt, en, cl, sz, sy, sp, vg, vd, df, sf, sb in l_specs}
    for lk, ks in (("moon_win_south", ((1, 24.0), (79, 85.0), (673, 1.5), (693, 85.0), (tf, 85.0))), ("warm_key", ((1, 42.0), (79, 28.5), (163, 42.0), (tf, 42.0))), ("moon_rim", ((1, 145.0), (79, 100.0), (163, 145.0), (tf, 145.0))), ("warm_fill", ((1, 4.0), (79, 10.0), (673, 0.5), (693, 10.0), (tf, 10.0))), ("gun_key", ((1, 15.0), (79, 38.0), (673, 1.0), (693, 38.0), (tf, 38.0))), ("gun_moon_rim", ((1, 34.0), (79, 92.0), (673, 5.5), (693, 92.0), (tf, 92.0)))): _kf_energy(light_map[lk], ks)
    for lk, en in (("ladder_fill", 72.0), ("floor_bounce", 42.0), ("right_ambient", 30.0), ("tower_back_rim", 210.0), ("tower_crown_rim", 135.0)): _kf_energy(light_map[lk], ((1, 0.0), (swf - 1, 0.0), (swf, en), (tf, en)))
    hr = light_map["hair_rim"]; hr_t = (Vector((-0.34, 1.78, 2.72)), (Vector((0.28, 0.84, 2.22)) - Vector((-0.34, 1.78, 2.72))).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"), 145.0)
    for fr, lc, rt, en in ((1, hr.location.copy(), hr.rotation_euler.copy(), 62.0), (swf - 1, hr.location.copy(), hr.rotation_euler.copy(), 62.0), (swf, *hr_t), (tf, *hr_t)): hr.location, hr.rotation_euler, hr.data.energy = lc, rt, en; hr.keyframe_insert("location", frame=fr); hr.keyframe_insert("rotation_euler", frame=fr); hr.data.keyframe_insert("energy", frame=fr)
    SA.set_fcurve_interp([hr, hr.data], interp="CONSTANT"); l_eye = light_map["eye_catchlight"]; ll_col = bpy.data.collections.get("LL_P16_EyesOnly") or bpy.data.collections.new("LL_P16_EyesOnly")
    if hasattr(l_eye, "light_linking"): l_eye.light_linking.receiver_collection = ll_col
    return {"local_root": env_root, "env_root": env_root, "world": world, "materials": mats, "room_objs": room_objs, "detail_objs": detail_objs, "furniture_objs": furn_objs, "bed_frame_objs": bed_objs, "lights": list(light_map.values()), "light_map": light_map, "eye_catchlight": l_eye, "eye_ll_col": ll_col, "LL_P16_EyesOnly": ll_col}
