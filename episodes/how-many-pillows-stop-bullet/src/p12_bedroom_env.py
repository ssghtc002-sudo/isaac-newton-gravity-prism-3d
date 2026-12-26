"""p12_bedroom_env.py — S3-12 V2 Cozy Bedroom Plaster Env, Night Window, 4K HDRI & Constant Gun Lighting (<= 350 lines)."""
from __future__ import annotations
import math, os, sys; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent; _EP_PBR = _EP_SRC.parent / "assets" / "pbr"
[sys.path.insert(0, str(_p)) for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import cc0_assets, studio_animation as SA, studio_compositor as SC  # noqa: E402

ROOM_X0, ROOM_X1, ROOM_Y0, ROOM_Y1, CEIL_Z = -2.40, 2.40, -2.60, 2.40, 2.85
WIN_X, WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -2.38, 0.20, 1.55, 0.85, 2.35
DOOR_Y, DOOR_X0, DOOR_X1, DOOR_Z1 = -2.56, -0.45, 0.45, 2.12
def _scan_pbr_dir(folder: Path, drop_metallic: bool = False) -> dict[str, Path]:
    out: dict[str, Path] = {}
    if not folder.is_dir(): return out
    toks = (("albedo", ("_color", "_diff", "_albedo", "_col_01", "_col_1")), ("roughness", ("_roughness", "_rough")),
            ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic", "_metal")),
            ("arm", ("_arm",)), ("normal", ("_normalgl", "_nor_gl")), ("displacement", ("_displacement", "_disp")))
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr") or "_normaldx" in fp.stem.lower(): continue
        nm = fp.stem.lower()
        for key, ks in toks:
            if any(t in nm for t in ks):
                if not (key == "metallic" and drop_metallic): out[key] = fp
                break
    return out
def resolve_pbr_maps(asset_id: str, source: str = "ph", res: str = "2k", drop_metallic: bool = False) -> dict[str, Path]:
    """Locate 2K PBR maps in episode assets, STUDIO_CC0_CACHE, or fetch via cc0_assets."""
    sub, bucket = f"{asset_id}_{res}", ("textures_ph" if source == "ph" else "textures_acg")
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    for cand in (_EP_PBR / sub, env_cache / bucket / sub, Path("/tmp/studio_cc0_cache") / bucket / sub, Path("/mnt/studio_cache/cc0") / bucket / sub):
        if (maps := _scan_pbr_dir(cand, drop_metallic=drop_metallic)): return maps
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(asset_id, res=res) if source == "ph" else cc0_assets.fetch_ambientcg_pbr(asset_id, res=res)
        if drop_metallic: maps.pop("metallic", None)
        return maps
    except Exception: return {}
def _new_nt(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")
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

def make_pbr_mat(name: str, asset_id: str, local_root: Any, source: str = "ph", res: str = "2k", scale: float = 1.0, box_proj: bool = True, normal_str: float = 0.45, rough_mult: float = 1.0, tint: tuple[float, float, float, float] | None = None, sat: float = 1.0, val: float = 1.0, sheen: float = 0.0, coat: float = 0.0, drop_metallic: bool = False, fallback_rgba: tuple[float, float, float, float] = (0.12, 0.12, 0.13, 1.0), fallback_rough: float = 0.72, min_rough: float = 0.0, max_rough: float = 1.0, spec_ior: float | None = None) -> bpy.types.Material:
    maps = resolve_pbr_maps(asset_id, source=source, res=res, drop_metallic=drop_metallic)
    if not maps: return make_bsdf_mat(name, local_root, fallback_rgba, rough=max(min_rough, min(max_rough, fallback_rough)), sheen=sheen, coat=coat, n_scale=32.0, b_str=0.06, spec_ior=(0.45 if spec_ior is None else spec_ior))
    mat = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=box_proj, box_blend=0.22, normal_strength=normal_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=local_root)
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

def _make_bedroom_plaster_mat(name: str, local_root: Any, col_lo: tuple[float, float, float, float], col_hi: tuple[float, float, float, float], rough_lo: float = 0.68, rough_hi: float = 0.78) -> bpy.types.Material:
    """Cozy satin-matte painted bedroom plaster/drywall (warm taupe-cream, micro-plaster bump, zero concrete pits)."""
    mat, nt, out = _new_nt(name); n = nt.nodes.new; bsdf, tc = n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"); tc.object = local_root
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    n_col, mr_c, mx_c = n("ShaderNodeTexNoise"), n("ShaderNodeMapRange"), n("ShaderNodeMix")
    n_col.inputs["Scale"].default_value, n_col.inputs["Detail"].default_value, n_col.inputs["Roughness"].default_value, mr_c.clamp, mr_c.inputs["From Min"].default_value, mr_c.inputs["From Max"].default_value = 2.4, 4.0, 0.55, True, 0.28, 0.72
    mx_c.data_type, mx_c.blend_type, mx_c.clamp_factor, mx_c.inputs[6].default_value, mx_c.inputs[7].default_value = "RGBA", "MIX", True, col_lo, col_hi
    nt.links.new(tc.outputs["Object"], n_col.inputs["Vector"]); nt.links.new(n_col.outputs["Fac"], mr_c.inputs["Value"]); nt.links.new(mr_c.outputs["Result"], mx_c.inputs[0]); nt.links.new(mx_c.outputs[2], bsdf.inputs["Base Color"])
    n_r, mr_r = n("ShaderNodeTexNoise"), n("ShaderNodeMapRange"); n_r.inputs["Scale"].default_value, n_r.inputs["Detail"].default_value, mr_r.clamp = 16.0, 5.0, True
    mr_r.inputs["From Min"].default_value, mr_r.inputs["From Max"].default_value, mr_r.inputs["To Min"].default_value, mr_r.inputs["To Max"].default_value = 0.25, 0.75, rough_lo, rough_hi
    nt.links.new(tc.outputs["Object"], n_r.inputs["Vector"]); nt.links.new(n_r.outputs["Fac"], mr_r.inputs["Value"]); nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])
    n_tr, b_tr, n_st, b_st = n("ShaderNodeTexNoise"), n("ShaderNodeBump"), n("ShaderNodeTexNoise"), n("ShaderNodeBump")
    n_tr.inputs["Scale"].default_value, n_tr.inputs["Detail"].default_value, n_tr.inputs["Roughness"].default_value, b_tr.inputs["Strength"].default_value, b_tr.inputs["Distance"].default_value = 5.8, 4.0, 0.50, 0.115, 0.0018
    n_st.inputs["Scale"].default_value, n_st.inputs["Detail"].default_value, n_st.inputs["Roughness"].default_value, b_st.inputs["Strength"].default_value, b_st.inputs["Distance"].default_value = 145.0, 7.0, 0.64, 0.28, 0.0009
    nt.links.new(tc.outputs["Object"], n_tr.inputs["Vector"]); nt.links.new(n_tr.outputs["Fac"], b_tr.inputs["Height"]); nt.links.new(tc.outputs["Object"], n_st.inputs["Vector"])
    nt.links.new(n_st.outputs["Fac"], b_st.inputs["Height"]); nt.links.new(b_tr.outputs["Normal"], b_st.inputs["Normal"]); nt.links.new(b_st.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _make_window_glass_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); n = nt.nodes.new
    lp, tr, gl, lw = n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeBsdfGlossy"), n("ShaderNodeLayerWeight")
    tc, ns, bmp = n("ShaderNodeTexCoord"), n("ShaderNodeTexNoise"), n("ShaderNodeBump"); tc.object = local_root
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 3.2, 2.0, 0.008, 0.0003
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], gl.inputs["Normal"])
    mx1, mx2 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (0.94, 0.96, 0.99, 1.0), (0.84, 0.90, 0.98, 1.0), 0.018, 0.10
    nt.links.new(lw.outputs["Fresnel"], mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx1.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"]); return mat
def _make_sheer_curtain_mat(name: str, local_root: Any) -> bpy.types.Material:
    mat, nt, out = _new_nt(name); n = nt.nodes.new; bsdf = n("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.30, 0.34, 0.42, 1.0), 0.94
    [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Sheen Weight", 0.24), ("Specular IOR Level", 0.06)) if k in bsdf.inputs]
    tc, mp, wx, wy, mx_w, bmp = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeMix", "ShaderNodeBump"))
    tc.object, mp.inputs["Rotation"].default_value = local_root, (0.0, 0.5 * math.pi, 0.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    for w, d, sc in ((wx, "X", 88.0), (wy, "Y", 96.0)):
        w.wave_type, w.bands_direction, w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = "BANDS", d, sc, 0.7
        nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
    mx_w.data_type, mx_w.inputs[0].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "FLOAT", 0.5, 0.22, 0.0005
    nt.links.new(wx.outputs["Fac"], mx_w.inputs[2]); nt.links.new(wy.outputs["Fac"], mx_w.inputs[3]); nt.links.new(mx_w.outputs[0], bmp.inputs["Height"])
    tl, tr, lp = n("ShaderNodeBsdfTranslucent"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeLightPath")
    tl.inputs["Color"].default_value, tr.inputs["Color"].default_value = (0.20, 0.28, 0.44, 1.0), (0.86, 0.90, 0.96, 1.0)
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bmp.outputs["Normal"], tl.inputs["Normal"])
    mx1, mx2, mx3 = n("ShaderNodeMixShader"), n("ShaderNodeMixShader"), n("ShaderNodeMixShader"); mx1.inputs["Fac"].default_value, mx2.inputs["Fac"].default_value = 0.24, 0.18
    nt.links.new(bsdf.outputs["BSDF"], mx1.inputs[1]); nt.links.new(tl.outputs["BSDF"], mx1.inputs[2]); nt.links.new(mx1.outputs["Shader"], mx2.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mx3.inputs["Fac"]); nt.links.new(mx2.outputs["Shader"], mx3.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx3.inputs[2]); nt.links.new(mx3.outputs["Shader"], out.inputs["Surface"]); return mat

def _make_moon_and_art_mats(local_root: Any) -> tuple[bpy.types.Material, bpy.types.Material]:
    """1. Rich deep midnight-indigo vertical gradient + soft distant moonlight haze & horizon depth. 2. Minimalist art."""
    m_sky, nt, out = _new_nt("Mat_P12_MoonIndigoSky"); n = nt.nodes.new
    tc, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"); tc.object = local_root; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    def _m(op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
        nd = n("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
        for i, v in enumerate((a, b)):
            if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
        return nd.outputs["Value"]
    def _mr(val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, sm: bool = False) -> Any:
        nd = n("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, ("SMOOTHSTEP" if sm else "LINEAR")
        nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = f0, f1, t0, t1
        nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
    ramp = n("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.elements[0].position, cr.elements[0].color = 0.00, (0.005, 0.011, 0.030, 1.0)
    cr.elements.new(0.28).color = (0.015, 0.030, 0.078, 1.0); cr.elements.new(0.65).color = (0.007, 0.016, 0.048, 1.0); cr.elements[-1].position, cr.elements[-1].color = 1.00, (0.002, 0.005, 0.018, 1.0)
    nt.links.new(_mr(sep.outputs["Z"], 0.72, 2.42), ramp.inputs["Fac"])
    dy, dz = _m("SUBTRACT", sep.outputs["Y"], 1.28), _m("SUBTRACT", sep.outputs["Z"], 2.08)
    dist = _m("SQRT", _m("MAXIMUM", _m("ADD", _m("MULTIPLY", dy, dy), _m("MULTIPLY", dz, dz)), 1e-6))
    n_cl = n("ShaderNodeTexNoise"); n_cl.inputs["Scale"].default_value, n_cl.inputs["Detail"].default_value, n_cl.inputs["Roughness"].default_value = 2.4, 5.0, 0.58; nt.links.new(tc.outputs["Object"], n_cl.inputs["Vector"])
    mx_h, mx_f = n("ShaderNodeMix"), n("ShaderNodeMix")
    for mx in (mx_h, mx_f): mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MIX", True
    mx_h.inputs[7].default_value = (0.085, 0.145, 0.285, 1.0)
    nt.links.new(_m("MULTIPLY", _mr(dist, 0.06, 1.20, 1.0, 0.0, True), _mr(n_cl.outputs["Fac"], 0.30, 0.76, 0.40, 1.0), True), mx_h.inputs[0]); nt.links.new(ramp.outputs["Color"], mx_h.inputs[6])
    mx_f.inputs[6].default_value = (0.002, 0.005, 0.012, 1.0)
    nt.links.new(_mr(_m("ADD", sep.outputs["Z"], _m("MULTIPLY", n_cl.outputs["Fac"], 0.10)), 0.94, 1.08, 0.0, 1.0, True), mx_f.inputs[0]); nt.links.new(mx_h.outputs[2], mx_f.inputs[7])
    em, lp, tr, mx_s = n("ShaderNodeEmission"), n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader"); em.inputs["Strength"].default_value = 1.20
    nt.links.new(mx_f.outputs[2], em.inputs["Color"]); nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx_s.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
    m_art, nt2, out2 = _new_nt("Mat_P12_MinimalistArt"); bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled"); bsdf2.inputs["Roughness"].default_value = 0.80
    tc2, sep2, ns2 = nt2.nodes.new("ShaderNodeTexCoord"), nt2.nodes.new("ShaderNodeSeparateXYZ"), nt2.nodes.new("ShaderNodeTexNoise"); tc2.object = local_root; ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value = 3.8, 5.0
    m_add, mr2, ramp2 = nt2.nodes.new("ShaderNodeMath"), nt2.nodes.new("ShaderNodeMapRange"), nt2.nodes.new("ShaderNodeValToRGB"); m_add.operation = "ADD"; mr2.clamp = True; mr2.inputs["From Min"].default_value, mr2.inputs["From Max"].default_value = 1.72, 2.65
    cr2 = ramp2.color_ramp; cr2.elements[0].position, cr2.elements[0].color = 0.12, (0.035, 0.048, 0.088, 1.0)
    cr2.elements.new(0.48).color = (0.14, 0.15, 0.18, 1.0); cr2.elements.new(0.66).color = (0.52, 0.36, 0.19, 1.0); cr2.elements[-1].position, cr2.elements[-1].color = 0.88, (0.64, 0.59, 0.52, 1.0)
    nt2.links.new(tc2.outputs["Object"], sep2.inputs["Vector"]); nt2.links.new(tc2.outputs["Object"], ns2.inputs["Vector"]); nt2.links.new(sep2.outputs["Z"], m_add.inputs[0]); nt2.links.new(ns2.outputs["Fac"], m_add.inputs[1])
    nt2.links.new(m_add.outputs["Value"], mr2.inputs["Value"]); nt2.links.new(mr2.outputs["Result"], ramp2.inputs["Fac"]); nt2.links.new(ramp2.outputs["Color"], bsdf2.inputs["Base Color"]); nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])
    return m_sky, m_art

def _build_env_materials(local_root: Any) -> dict[str, bpy.types.Material]:
    m_sky, m_art = _make_moon_and_art_mats(local_root)
    return {
        "floor": make_pbr_mat("Mat_P12_WalnutFloor", "brown_planks_03", local_root, scale=0.58, box_proj=False, normal_str=0.52, rough_mult=0.86, min_rough=0.32, tint=(0.56, 0.44, 0.34, 1.0), coat=0.0, fallback_rgba=(0.085, 0.058, 0.036, 1.0)),
        "rug": make_pbr_mat("Mat_P12_BedsideRug", "fabric_pattern_07", local_root, scale=1.55, box_proj=True, normal_str=0.58, rough_mult=1.10, min_rough=0.78, tint=(0.48, 0.85, 0.95, 1.0), sheen=0.54, drop_metallic=True, fallback_rgba=(0.16, 0.12, 0.11, 1.0)),
        "wall": _make_bedroom_plaster_mat("Mat_P12_WarmPlasterWall", local_root, (0.215, 0.180, 0.148, 1.0), (0.268, 0.228, 0.192, 1.0), 0.68, 0.78),
        "hall": _make_bedroom_plaster_mat("Mat_P12_HallwayPlaster", local_root, (0.105, 0.088, 0.074, 1.0), (0.138, 0.118, 0.100, 1.0), 0.72, 0.82),
        "walnut": make_pbr_mat("Mat_P12_WalnutTrim", "oak_veneer_01", local_root, scale=1.25, box_proj=False, normal_str=0.20, rough_mult=1.05, min_rough=0.36, spec_ior=0.38, tint=(0.36, 0.26, 0.20, 1.0), coat=0.0, fallback_rgba=(0.11, 0.062, 0.032, 1.0), fallback_rough=0.44),
        "crown": make_bsdf_mat("Mat_P12_CreamCrown", local_root, (0.76, 0.72, 0.65, 1.0), rough=0.52, n_scale=32.0, b_str=0.03, b_dist=0.0006, spec_ior=0.38),
        "ceil": make_bsdf_mat("Mat_P12_NightCeiling", local_root, (0.42, 0.39, 0.35, 1.0), rough=0.88, n_scale=24.0, b_str=0.035, b_dist=0.0008, spec_ior=0.30),
        "bronze": make_bsdf_mat("Mat_P12_DarkBronze", local_root, (0.042, 0.038, 0.036, 1.0), rough=0.28, met=0.88, n_scale=55.0, b_str=0.025, b_dist=0.0003),
        "brass": make_bsdf_mat("Mat_P12_BrushedBrass", local_root, (0.78, 0.58, 0.28, 1.0), rough=0.22, met=0.94, n_scale=95.0, b_str=0.02, b_dist=0.0002),
        "mat_board": make_bsdf_mat("Mat_P12_ArtMatBoard", local_root, (0.78, 0.75, 0.69, 1.0), rough=0.84, n_scale=120.0, b_str=0.04, b_dist=0.0004),
        "glass": _make_window_glass_mat("Mat_P12_WindowGlass", local_root), "curtain": _make_sheer_curtain_mat("Mat_P12_SheerCurtain", local_root), "moon_sky": m_sky, "wall_art": m_art,
    }

def box_mesh(name: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mats: list[bpy.types.Material], col: Any, parent: Any, bevel: float = 0.0, plank_uv: bool = False, uv_scale: float = 1.0, bevel_segs: int = 2, smooth_bevel: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh (Blender 5.3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))) @ Matrix.Diagonal((abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=bevel_segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update(); uv_lay = bm.loops.layers.uv.verify() if plank_uv else None
    for f in bm.faces:
        ax, ay, az = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z); f.smooth = (smooth_bevel and max(ax, ay, az) < 0.96)
        if uv_lay is not None:
            for lp in f.loops:
                p = lp.vert.co; u, v = (p.y, p.z) if (ax >= ay and ax >= az) else ((p.x, p.z) if ay >= az else (p.x, p.y)); lp[uv_lay].uv = (u * uv_scale, v * uv_scale)
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent = parent; col.objects.link(obj); return obj

def add_lathe(bm: Any, prof: tuple[tuple[float, float], ...], n: int, cx: float, cy: float, z0: float, mat_idx: int, cap_bot: bool = True, cap_top: bool = True) -> None:
    rings = [[bm.verts.new((cx + r * math.cos(2.0 * math.pi * i / n), cy + r * math.sin(2.0 * math.pi * i / n), z0 + dz)) for i in range(n)] for r, dz in prof]
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])); f.smooth, f.material_index = True, mat_idx
    if cap_bot: f = bm.faces.new(list(reversed(rings[0]))); f.smooth, f.material_index = False, mat_idx
    if cap_top: f = bm.faces.new(rings[-1]); f.smooth, f.material_index = False, mat_idx

def _build_rounded_rug(mat: bpy.types.Material, col: Any, parent: Any) -> bpy.types.Object:
    me = bpy.data.meshes.new("Mesh_Env_P12_BedsideRug"); me.materials.append(mat); bm = bmesh.new(); x0, x1, y0, y1, r, h, seg = -1.42, 1.24, -0.72, 1.68, 0.065, 0.013, 6
    pts = [(cx + r * math.cos(a0 + 0.5 * math.pi * k / seg), cy + r * math.sin(a0 + 0.5 * math.pi * k / seg))
           for cx, cy, a0 in ((x1 - r, y1 - r, 0.0), (x0 + r, y1 - r, 0.5 * math.pi), (x0 + r, y0 + r, math.pi), (x1 - r, y0 + r, 1.5 * math.pi)) for k in range(seg + 1)]
    bot, top = [bm.verts.new((px, py, 0.001)) for px, py in pts], [bm.verts.new((px, py, h)) for px, py in pts]
    bm.faces.new(list(reversed(bot))); bm.faces.new(top)
    for i in range(len(pts)): j = (i + 1) % len(pts); bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.normal_update(); bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v.co.z > h * 0.5 for v in e.verts)], offset=0.005, segments=3, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new("Env_P12_BedsideRug", me); obj.parent = parent; col.objects.link(obj); return obj

def _build_window_door_art(mats: dict[str, Any], col: Any, parent: Any) -> list[bpy.types.Object]:
    specs = (
        ("WinSill", -2.55, -2.32, WIN_Y0 - 0.05, WIN_Y1 + 0.05, WIN_Z0 - 0.032, WIN_Z0 + 0.005, "walnut", 0.003, True), ("WinHead", -2.55, -2.37, WIN_Y0 - 0.04, WIN_Y1 + 0.04, WIN_Z1, WIN_Z1 + 0.036, "walnut", 0.002, True),
        ("WinJambS", -2.55, -2.37, WIN_Y0 - 0.032, WIN_Y0 + 0.004, WIN_Z0, WIN_Z1, "walnut", 0.002, True), ("WinJambN", -2.55, -2.37, WIN_Y1 - 0.004, WIN_Y1 + 0.032, WIN_Z0, WIN_Z1, "walnut", 0.002, True),
        ("WinMullionV", -2.51, -2.47, 0.86, 0.89, WIN_Z0 + 0.01, WIN_Z1 - 0.01, "bronze", 0.0015, False), ("WinTransomH", -2.51, -2.47, WIN_Y0 + 0.01, WIN_Y1 - 0.01, 1.90, 1.93, "bronze", 0.0015, False),
        ("WinGlass", -2.495, -2.488, WIN_Y0 + 0.005, WIN_Y1 - 0.005, WIN_Z0 + 0.006, WIN_Z1 - 0.006, "glass", 0.0, False), ("MoonBackdrop", -3.12, -3.08, -0.15, 1.90, 0.55, 2.70, "moon_sky", 0.0, False),
        ("MoonAlcoveTop", -3.12, -2.54, -0.15, 1.90, 2.66, 2.72, "hall", 0.0, False), ("MoonAlcoveBot", -3.12, -2.54, -0.15, 1.90, 0.52, 0.58, "hall", 0.0, False),
        ("MoonAlcoveS", -3.12, -2.54, -0.18, -0.12, 0.55, 2.70, "hall", 0.0, False), ("MoonAlcoveN", -3.12, -2.54, 1.88, 1.94, 0.55, 2.70, "hall", 0.0, False),
        ("DoorFrameL", DOOR_X0 - 0.065, DOOR_X0 + 0.005, DOOR_Y - 0.09, DOOR_Y + 0.015, 0.0, DOOR_Z1 + 0.065, "walnut", 0.0025, True), ("DoorFrameR", DOOR_X1 - 0.005, DOOR_X1 + 0.065, DOOR_Y - 0.09, DOOR_Y + 0.015, 0.0, DOOR_Z1 + 0.065, "walnut", 0.0025, True),
        ("DoorFrameTop", DOOR_X0 - 0.065, DOOR_X1 + 0.065, DOOR_Y - 0.09, DOOR_Y + 0.015, DOOR_Z1 - 0.005, DOOR_Z1 + 0.065, "walnut", 0.0025, True), ("HallBack", -1.25, 1.25, -3.52, -3.44, 0.0, CEIL_Z, "hall", 0.0, False),
        ("HallSideL", -1.28, -1.22, -3.52, DOOR_Y - 0.06, 0.0, CEIL_Z, "hall", 0.0, False), ("HallSideR", 1.22, 1.28, -3.52, DOOR_Y - 0.06, 0.0, CEIL_Z, "hall", 0.0, False),
    )
    objs = [box_mesh(f"Env_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, parent, bevel=bv, plank_uv=pu) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu in specs]
    objs[7].visible_diffuse = False
    me_r = bpy.data.meshes.new("Mesh_Env_P12_CurtainRod"); me_r.materials.append(mats["brass"]); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.0105, radius2=0.0105, depth=1.84, matrix=Matrix.Translation((-2.30, 0.875, 2.43)) @ Matrix.Rotation(0.5 * math.pi, 4, "X"))
    for by in (0.04, 1.71):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.007, radius2=0.007, depth=0.10, matrix=Matrix.Translation((-2.35, by, 2.43)) @ Matrix.Rotation(0.5 * math.pi, 4, "Y"))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.018, matrix=Matrix.Translation((-2.30, by + (-0.09 if by < 0.5 else 0.09), 2.43)))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_r); bm.free(); o_rod = bpy.data.objects.new("Env_P12_CurtainRod", me_r); o_rod.parent = parent; col.objects.link(o_rod); objs.append(o_rod)
    for tag, ya, yb in (("S", 0.00, 0.44), ("N", 1.31, 1.75)):
        me_c = bpy.data.meshes.new(f"Mesh_Env_P12_Curtain_{tag}"); me_c.materials.append(mats["curtain"]); bm, ny, nz = bmesh.new(), 28, 22
        grid = [[bm.verts.new((-2.285 + (0.034 * math.sin((iy / (ny - 1)) * 9.0 * math.pi) + 0.010 * math.sin((iy / (ny - 1)) * 17.0 * math.pi + 0.6)) * (0.68 + 0.32 * (1.0 - iz / (nz - 1))), ya + (yb - ya) * (iy / (ny - 1)) + (1.0 - iz / (nz - 1)) * (0.035 if tag == "S" else -0.035) * (0.35 + 0.65 * ((iy / (ny - 1)) if tag == "S" else 1.0 - (iy / (ny - 1)))), 0.03 + 2.38 * (iz / (nz - 1)))) for iz in range(nz)] for iy in range(ny)]
        for iy in range(ny - 1):
            for iz in range(nz - 1): bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1])).smooth = True
        bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0028); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
        for f in bm.faces: f.smooth = True
        bm.to_mesh(me_c); bm.free(); o_c = bpy.data.objects.new(f"Env_P12_Curtain_{tag}", me_c); o_c.parent = parent; col.objects.link(o_c); objs.append(o_c)
    piv = bpy.data.objects.new("Env_P12_DoorHinge", None); piv.location, piv.rotation_euler, piv.parent = Vector((-0.445, -2.62, 0.0)), (0.0, 0.0, math.radians(-26.0)), parent; col.objects.link(piv)
    objs.append(box_mesh("Env_P12_DoorCore", 0.0, 0.89, -0.022, 0.022, 0.004, 2.11, [mats["walnut"]], col, piv, bevel=0.0025, plank_uv=True))
    for i, (za, zb) in enumerate(((0.14, 0.72), (0.82, 1.38), (1.48, 1.98))):
        objs.append(box_mesh(f"Env_P12_DoorPanel_{i}", 0.11, 0.78, -0.026, 0.026, za, zb, [mats["walnut"]], col, piv, bevel=0.003, plank_uv=True))
    me_h = bpy.data.meshes.new("Mesh_Env_P12_DoorHandle"); me_h.materials.append(mats["brass"]); bm = bmesh.new()
    for r1, r2, dp, tr, ax in ((0.028, 0.026, 0.009, (0.80, 0.027, 0.96), "X"), (0.009, 0.009, 0.042, (0.80, 0.048, 0.96), "X"), (0.009, 0.0075, 0.118, (0.745, 0.068, 0.96), "Y")):
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=22, radius1=r1, radius2=r2, depth=dp, matrix=Matrix.Translation(tr) @ Matrix.Rotation(0.5 * math.pi, 4, ax))
    bm.normal_update()
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me_h); bm.free(); o_h = bpy.data.objects.new("Env_P12_DoorHandle", me_h); o_h.parent = piv; col.objects.link(o_h); objs.append(o_h)
    ax0, ax1, az0, az1, fw = -0.66, 0.66, 1.58, 2.24, 0.032
    for tag, x0, x1, z0, z1 in (("Top", ax0, ax1, az1 - fw, az1), ("Bot", ax0, ax1, az0, az0 + fw), ("L", ax0, ax0 + fw, az0 + fw, az1 - fw), ("R", ax1 - fw, ax1, az0 + fw, az1 - fw)):
        objs.append(box_mesh(f"Env_P12_ArtFrame_{tag}", x0, x1, 2.352, 2.400, z0, z1, [mats["walnut"]], col, parent, bevel=0.002, plank_uv=True))
    objs.append(box_mesh("Env_P12_ArtMat", ax0 + fw, ax1 - fw, 2.378, 2.398, az0 + fw, az1 - fw, [mats["mat_board"]], col, parent))
    objs.append(box_mesh("Env_P12_ArtCanvas", ax0 + 0.095, ax1 - 0.095, 2.374, 2.382, az0 + 0.085, az1 - 0.085, [mats["wall_art"]], col, parent))
    return objs

def _add_light(name: str, col: Any, ltype: str, loc: tuple[float, float, float], tgt: tuple[float, float, float] | None, energy: float, color: tuple[float, float, float], size: float = 0.5, size_y: float = 0.5, spread_deg: float = 85.0, vis_glossy: bool = False, vis_diffuse: bool = True, diff_fac: float = 1.0, spec_fac: float = 1.0, vis_trans: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type=ltype); ld.energy, ld.color = float(energy), color
    if ltype == "AREA":
        ld.shape = "SQUARE" if abs(size - size_y) < 1e-4 else "RECTANGLE"; ld.size = float(size)
        if ld.shape == "RECTANGLE": ld.size_y = float(size_y)
        if hasattr(ld, "spread"): ld.spread = math.radians(spread_deg)
    elif ltype == "POINT": ld.shadow_soft_size = float(size)
    elif ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = float(size), math.radians(spread_deg), 0.45
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = float(diff_fac)
    if hasattr(ld, "specular_factor"): ld.specular_factor = float(spec_fac)
    obj = bpy.data.objects.new(name, ld); obj.location = Vector(loc)
    if tgt is not None: obj.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    obj.visible_camera, obj.visible_glossy, obj.visible_diffuse = False, vis_glossy, vis_diffuse
    if hasattr(obj, "visible_transmission"): obj.visible_transmission = vis_trans
    col.objects.link(obj); return obj

def _kf_light_energy(l_obj: Any, keys: tuple[tuple[int, float], ...], interp: str = "CONSTANT", const_frames: tuple[int, ...] = (), prop: str = "energy") -> None:
    ld = l_obj.data
    if not hasattr(ld, prop): return
    for fr, val in keys: setattr(ld, prop, float(val)); ld.keyframe_insert(prop, frame=int(fr))
    SA.set_fcurve_interp(ld, interp, data_paths=(prop,))
    if const_frames: SA.set_fcurve_interp(ld, "CONSTANT", frames=const_frames, data_paths=(prop,))

def _setup_night_hdri(scene: Any) -> bpy.types.World:
    env_cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    exr_ov = next((p for p in (env_cache / "hdris/studio_small_09_4k.exr", Path("/tmp/studio_cc0_cache/hdris/studio_small_09_4k.exr"), Path("/mnt/studio_cache/cc0/hdris/studio_small_09_4k.exr")) if p.is_file()), None)
    try: world = cc0_assets.apply_hdri_world(asset_id="studio_small_09", res="4k", strength=0.35, rot_z_deg=142.0, camera_bg_linear=(0.010, 0.018, 0.044), camera_bg_strength=0.60, exr_path_override=exr_ov)
    except Exception:
        world = (scene.world if scene is not None else None) or bpy.data.worlds.new("World_P12_BedroomNight"); world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
        out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.035, 0.050, 0.10, 1.0), 0.35; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    if scene is not None: scene.world = world
    return world

def build_bedroom_env(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build S3-12 V2 Mode-D Cozy Bedroom + 4K HDRI + Beat-Locked Gun/X-Ray Lighting + Hair Rim + Eyes-Only Catchlight."""
    if scene is not None:
        scene.render.engine, scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.view_settings.view_transform = "CYCLES", True, 0.40, "AgX"
        if hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
        try: scene.view_settings.look = "AgX - Punchy"
        except Exception: scene.view_settings.look = "None"
        SC.setup_agx_compositor(mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10)
        if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"
    env_root = bpy.data.objects.new("Env_P12_BedroomRoot", None)
    env_root.empty_display_type, env_root.empty_display_size, env_root.hide_render, env_root.hide_viewport = "PLAIN_AXES", 0.15, True, True; col.objects.link(env_root)
    world, mats, ct = _setup_night_hdri(scene), _build_env_materials(env_root), CEIL_Z + 0.04
    shell_specs = (
        ("Floor", ROOM_X0 - 0.20, ROOM_X1 + 0.20, -3.55, ROOM_Y1 + 0.20, -0.06, 0.0, "floor", 0.0, True, 0.55), ("Ceiling", ROOM_X0 - 0.20, ROOM_X1 + 0.20, -3.55, ROOM_Y1 + 0.20, CEIL_Z, CEIL_Z + 0.08, "ceil", 0.0, False, 1.0),
        ("WallBack_PosY", ROOM_X0 - 0.16, ROOM_X1 + 0.16, ROOM_Y1, ROOM_Y1 + 0.12, -0.01, ct, "wall", 0.0, False, 1.0), ("WallRight_PosX", ROOM_X1, ROOM_X1 + 0.12, ROOM_Y0 - 0.10, ROOM_Y1 + 0.12, -0.01, ct, "wall", 0.0, False, 1.0),
        ("WallWin_S", ROOM_X0 - 0.16, ROOM_X0, ROOM_Y0 - 0.10, WIN_Y0, -0.01, ct, "wall", 0.0, False, 1.0), ("WallWin_N", ROOM_X0 - 0.16, ROOM_X0, WIN_Y1, ROOM_Y1 + 0.12, -0.01, ct, "wall", 0.0, False, 1.0),
        ("WallWin_Apron", ROOM_X0 - 0.16, ROOM_X0, WIN_Y0, WIN_Y1, -0.01, WIN_Z0, "wall", 0.0, False, 1.0), ("WallWin_Header", ROOM_X0 - 0.16, ROOM_X0, WIN_Y0, WIN_Y1, WIN_Z1, ct, "wall", 0.0, False, 1.0),
        ("WallDoor_W", ROOM_X0 - 0.16, DOOR_X0, DOOR_Y - 0.08, DOOR_Y, -0.01, ct, "wall", 0.0, False, 1.0), ("WallDoor_E", DOOR_X1, ROOM_X1 + 0.12, DOOR_Y - 0.08, DOOR_Y, -0.01, ct, "wall", 0.0, False, 1.0),
        ("WallDoor_Header", DOOR_X0, DOOR_X1, DOOR_Y - 0.08, DOOR_Y, DOOR_Z1, ct, "wall", 0.0, False, 1.0), ("CrownBack", ROOM_X0 - 0.010, ROOM_X1 + 0.010, ROOM_Y1 - 0.055, ROOM_Y1 + 0.010, CEIL_Z - 0.095, CEIL_Z + 0.012, "crown", 0.006, False, 1.0),
        ("CrownFront", ROOM_X0 - 0.010, ROOM_X1 + 0.010, DOOR_Y - 0.010, DOOR_Y + 0.055, CEIL_Z - 0.095, CEIL_Z + 0.012, "crown", 0.006, False, 1.0), ("CrownLeft", ROOM_X0 - 0.010, ROOM_X0 + 0.055, DOOR_Y + 0.049, ROOM_Y1 - 0.049, CEIL_Z - 0.0944, CEIL_Z + 0.012, "crown", 0.006, False, 1.0),
        ("CrownRight", ROOM_X1 - 0.055, ROOM_X1 + 0.010, DOOR_Y + 0.049, ROOM_Y1 - 0.049, CEIL_Z - 0.0944, CEIL_Z + 0.012, "crown", 0.006, False, 1.0), ("BaseBack", ROOM_X0 - 0.006, ROOM_X1 + 0.006, ROOM_Y1 - 0.018, ROOM_Y1 + 0.006, -0.006, 0.105, "walnut", 0.0025, True, 1.0),
        ("BaseLeft", ROOM_X0 - 0.006, ROOM_X0 + 0.018, DOOR_Y + 0.015, ROOM_Y1 - 0.015, -0.006, 0.1046, "walnut", 0.0025, True, 1.0), ("BaseRight", ROOM_X1 - 0.018, ROOM_X1 + 0.006, DOOR_Y + 0.015, ROOM_Y1 - 0.015, -0.006, 0.1046, "walnut", 0.0025, True, 1.0),
        ("BaseDoorW", ROOM_X0 - 0.006, DOOR_X0 - 0.06, DOOR_Y - 0.006, DOOR_Y + 0.018, -0.006, 0.105, "walnut", 0.0025, True, 1.0), ("BaseDoorE", DOOR_X1 + 0.06, ROOM_X1 + 0.006, DOOR_Y - 0.006, DOOR_Y + 0.018, -0.006, 0.105, "walnut", 0.0025, True, 1.0),
    )
    room = [box_mesh(f"Env_P12_{tg}", x0, x1, y0, y1, z0, z1, [mats[mk]], col, env_root, bevel=bv, plank_uv=pu, uv_scale=us) for tg, x0, x1, y0, y1, z0, z1, mk, bv, pu, us in shell_specs]
    room.append(_build_rounded_rug(mats["rug"], col, env_root)); detail_objs = _build_window_door_art(mats, col, env_root)
    lp, gp = (tuple(getattr(C, "LAMP_POS", (-1.04, 1.55, 0.58))), tuple(getattr(C, "GLOCK_ROOT_POS", (0.0, -1.427, 1.127)))) if C is not None else ((-1.04, 1.55, 0.58), (0.0, -1.427, 1.127))
    zl, tf = (float(getattr(C, "Z_LINE", 1.175)), int(getattr(C, "TOTAL_FRAMES", 1440))) if C is not None else (1.175, 1440)
    g_aim, (b4b0, b4b1), (b6b0, b6b1) = (float(gp[0]), float(gp[1]) + 0.006, zl - 0.015), (getattr(C, "BEATS", {}) if C is not None else {}).get("4B_XRAY_SNOWBALL", (697, 936)), (getattr(C, "BEATS", {}) if C is not None else {}).get("6B_CLOCK_555", (1213, 1284))
    l_lamp = _add_light("L_P12_LampPractical", col, "POINT", (lp[0], lp[1], lp[2] + 0.375), None, 54.0, (1.00, 0.56, 0.22), size=0.08, vis_glossy=True, vis_diffuse=True)
    l_key = _add_light("L_P12_WarmKey", col, "AREA", (-1.26, 0.56, 1.74), (0.00, 1.18, 1.12), 48.0, (1.00, 0.60, 0.26), size=0.95, size_y=0.75, spread_deg=74.0, vis_glossy=False, vis_diffuse=True)
    l_moon = _add_light("L_P12_MoonRim", col, "AREA", (-2.14, 0.88, 1.88), (0.12, 1.12, 1.12), 165.0, (0.32, 0.60, 1.00), size=0.60, size_y=0.94, spread_deg=64.0, vis_glossy=False, vis_diffuse=True, spec_fac=0.55, vis_trans=False)
    l_fill = _add_light("L_P12_WarmFill", col, "AREA", (0.68, -0.78, 1.48), (0.00, 1.18, 1.18), 10.0, (1.00, 0.76, 0.50), size=1.35, size_y=1.05, spread_deg=105.0, vis_glossy=False, vis_diffuse=True)
    l_gkey = _add_light("L_P12_GunKey", col, "AREA", (g_aim[0] + 0.74, g_aim[1] - 0.44, g_aim[2] + 0.34), g_aim, 13.5, (1.00, 0.74, 0.46), size=0.44, size_y=0.30, spread_deg=46.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.24, spec_fac=1.15)
    l_grim = _add_light("L_P12_GunMoonRim", col, "AREA", (g_aim[0] - 0.52, g_aim[1] + 0.38, g_aim[2] + 0.58), (g_aim[0], g_aim[1] - 0.035, g_aim[2] + 0.016), 66.0, (0.40, 0.68, 1.00), size=0.32, size_y=0.54, spread_deg=46.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.30, spec_fac=1.20)
    l_shoot = _add_light("L_P12_ShooterMoonRim", col, "AREA", (-1.82, -0.58, 1.72), (g_aim[0], g_aim[1] - 0.18, g_aim[2] - 0.04), 18.0, (0.56, 0.76, 1.00), size=0.55, size_y=0.80, spread_deg=62.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.42, spec_fac=0.75)
    l_hair = _add_light("L_P12_HairRim", col, "SPOT", (-0.55, 1.84, 2.04), (0.0, 1.24, 1.35), 65.0, (0.56, 0.78, 1.00), size=0.18, spread_deg=44.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.85, spec_fac=1.30)
    l_hall = _add_light("L_P12_HallDim", col, "AREA", (0.50, -3.15, 2.05), (-0.35, -3.35, 0.85), 6.0, (1.00, 0.62, 0.28), size=0.60, size_y=0.60, spread_deg=110.0, vis_glossy=False, vis_diffuse=True)
    _kf_light_energy(l_lamp, ((1, 54.0), (b4b0 - 1, 54.0), (b4b0, 54.0 * 0.12), (b4b1, 54.0 * 0.12), (b4b1 + 1, 54.0), (1115, 54.0), (1135, 22.0), (b6b0 - 1, 22.0), (b6b0, 44.0), (b6b1, 44.0), (b6b1 + 1, 17.6), (tf, 17.6)), interp="LINEAR", const_frames=(b4b0 - 1, b4b1, b6b0 - 1, b6b1))
    _kf_light_energy(l_key, ((1, 48.0), (b4b0 - 1, 48.0), (b4b0, 48.0 * 0.12), (b4b1, 48.0 * 0.12), (b4b1 + 1, 48.0), (1115, 48.0), (1135, 15.0), (b6b1, 15.0), (b6b1 + 1, 10.2), (tf, 10.2)), interp="LINEAR", const_frames=(b4b0 - 1, b4b1, b6b1))
    for lo, e0, e6c in ((l_moon, 165.0, 78.0), (l_fill, 10.0, 4.8), (l_shoot, 18.0, 0.0), (l_hair, 65.0, 0.0), (l_hall, 6.0, 5.0)): _kf_light_energy(lo, ((1, e0), (b4b0 - 1, e0), (b4b0, e0 * 0.12), (b4b1, e0 * 0.12), (b4b1 + 1, e0), (b6b1, e0), (b6b1 + 1, e6c), (tf, e6c)))
    for lo, pr, v0, v6c in ((l_lamp, "shadow_soft_size", 0.08, 0.13), (l_key, "size", 0.95, 1.28), (l_key, "size_y", 0.75, 1.05), (l_key, "spread", math.radians(74.0), math.radians(92.0)), (l_moon, "size", 0.60, 0.76), (l_moon, "size_y", 0.94, 1.08), (l_moon, "spread", math.radians(64.0), math.radians(82.0)), (l_moon, "specular_factor", 0.55, 0.42), (l_hair, "shadow_soft_size", 0.18, 0.30), (l_hair, "spot_size", math.radians(44.0), math.radians(60.0)), (l_hair, "spot_blend", 0.45, 0.72)): _kf_light_energy(lo, ((1, v0), (b6b1, v0), (b6b1 + 1, v6c), (tf, v6c)), prop=pr)
    for fr, p, col_h in ((1, (-0.55, 1.84, 2.04), (0.56, 0.78, 1.00)), (b6b1, (-0.55, 1.84, 2.04), (0.56, 0.78, 1.00)), (b6b1 + 1, (0.54, 1.72, 1.98), (1.00, 0.80, 0.56)), (tf, (0.54, 1.72, 1.98), (1.00, 0.80, 0.56))): l_hair.location, l_hair.rotation_euler, l_hair.data.color = Vector(p), (Vector((0.02, 1.32, 1.30)) - Vector(p)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"), col_h; l_hair.keyframe_insert("location", frame=fr); l_hair.keyframe_insert("rotation_euler", frame=fr); l_hair.data.keyframe_insert("color", frame=fr)
    SA.set_fcurve_interp((l_hair, l_hair.data), "CONSTANT", frames=(b6b1,))
    l_hfront = _add_light("L_P12_HairFront6C", col, "AREA", (-0.22, 0.78, 1.98), (-0.020, 1.355, 1.355), 0.0, (0.96, 0.94, 0.92), size=0.55, size_y=0.38, spread_deg=54.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.45, spec_fac=1.25)
    l_hmoon = _add_light("L_P12_HairMoon6C", col, "AREA", (-0.48, 1.12, 2.12), (-0.015, 1.365, 1.355), 0.0, (0.88, 0.92, 0.98), size=0.58, size_y=0.52, spread_deg=56.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.45, spec_fac=1.15)
    l_hmoon_r = _add_light("L_P12_HairMoonRight6C", col, "AREA", (0.76, 1.72, 1.40), (0.082, 1.385, 1.290), 0.0, (0.64, 0.82, 1.00), size=0.16, size_y=0.34, spread_deg=28.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.78, spec_fac=0.34)
    l_shrim_r = _add_light("L_P12_ShoulderRimRight6C", col, "AREA", (0.96, 1.62, 1.18), (0.260, 1.240, 0.955), 0.0, (0.68, 0.82, 1.00), size=0.18, size_y=0.38, spread_deg=30.0, vis_glossy=True, vis_diffuse=True, diff_fac=0.90, spec_fac=0.14)
    for lo, e6c in ((l_hfront, 14.0), (l_hmoon, 14.0), (l_hmoon_r, 8.5), (l_shrim_r, 8.0)):
        _kf_light_energy(lo, ((1, 0.0), (b6b1, 0.0), (b6b1 + 1, e6c), (tf, e6c)))
        for fr, hr in ((1, True), (b6b1, True), (b6b1 + 1, False), (tf, False)): lo.hide_render = hr; lo.keyframe_insert("hide_render", frame=int(fr))
        SA.set_fcurve_interp(lo, "CONSTANT", data_paths=("hide_render",))
    ll_hair, ll_shirt = (bpy.data.collections.get(nm) or bpy.data.collections.new(nm) for nm in ("LL_P12_HairOnly", "LL_P12_ShirtOnly"))
    for lo, lc in ((l_hfront, ll_hair), (l_hmoon, ll_hair), (l_hmoon_r, ll_hair), (l_shrim_r, ll_shirt)): (setattr(lo.light_linking, "receiver_collection", lc) if hasattr(lo, "light_linking") else None)
    for lo, e0 in ((l_gkey, 13.5), (l_grim, 66.0)): _kf_light_energy(lo, ((1, e0), (78, e0), (79, 0.0), (454, 0.0), (455, e0), (468, e0), (469, 0.0), (618, 0.0), (619, e0), (644, e0), (645, 0.0), (tf, 0.0)))
    eye_tgt = tuple(getattr(C, "HERO_EYES_WORLD", (0.0, 1.170, 1.250))) if C is not None else (0.0, 1.170, 1.250)
    l_eye = _add_light("L_P12_EyeCatchlight", col, "AREA", (0.38, 0.56, 1.54), eye_tgt, 115.0, (0.96, 0.98, 1.00), size=0.026, size_y=0.026, spread_deg=40.0, vis_glossy=True, vis_diffuse=False, diff_fac=0.0, spec_fac=1.0, vis_trans=False)
    ll_col = bpy.data.collections.get("LL_P12_EyesOnly") or bpy.data.collections.new("LL_P12_EyesOnly"); (setattr(l_eye.light_linking, "receiver_collection", ll_col) if hasattr(l_eye, "light_linking") else None)
    l_map = {"lamp": l_lamp, "warm_key": l_key, "moon_rim": l_moon, "warm_fill": l_fill, "gun_key": l_gkey, "gun_moon_rim": l_grim, "shooter_rim": l_shoot, "hair_rim": l_hair, "hair_front_6c": l_hfront, "hair_moon_6c": l_hmoon, "hair_moon_right_6c": l_hmoon_r, "shoulder_rim_right_6c": l_shrim_r, "hall_dim": l_hall, "eye_catchlight": l_eye}
    return {"local_root": env_root, "env_root": env_root, "world": world, "materials": mats, "room_objs": room, "detail_objs": detail_objs, "lights": list(l_map.values()), "eye_catchlight": l_eye, "eye_ll_col": ll_col, "hair_ll_col": ll_hair, "shirt_ll_col": ll_shirt, "light_map": l_map}
