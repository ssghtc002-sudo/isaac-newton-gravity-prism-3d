"""v27_studio_mats.py — V29 Cinema PBR Materials (Diegetic Cotton/Linen Glow, Shredded Tunnel Interior, Brass Bullet & Emerald $1 Bills, <= 350 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR, _REPO_SRC = _EP_SRC.parent / "assets", _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import dollars_mat_vfx as MVFX  # noqa: E402

def _fetch_pbr_safe(kind: str, asset_id: str) -> dict[str, Path] | None:
    try: return cc0_assets.fetch_polyhaven_pbr(asset_id, res="2k") if kind == "polyhaven" else cc0_assets.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
    except Exception: return None
def _resolve_root(local_root: Any, key: str) -> Any:
    return (local_root.get(key) or local_root.get("stage")) if isinstance(local_root, dict) else local_root
def _new_bsdf(name: str) -> tuple[bpy.types.Material, Any, Any, Any]:
    mat, nt, out = MVFX._new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.name = "Principled BSDF"
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat, nt, out, bsdf
def _set_bsdf(bsdf: Any, **kwargs: Any) -> None:
    for k, v in kwargs.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.5) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, ns.inputs["Vector"]); return ns
def _voronoi(nt: Any, vec: Any, scale: float, smooth: float = 0.40) -> Any:
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = "SMOOTH_F1", scale, smooth
    nt.links.new(vec, vor.inputs["Vector"]); return vor
def _wave_x(nt: Any, vec: Any, scale: float, dist: float) -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "X", scale, dist
    nt.links.new(vec, wv.inputs["Vector"]); return wv
def _wire_ao(nt: Any, col: Any, bsdf: Any, dist: float = 0.018, lo: float = 0.38) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, dist
    if isinstance(col, tuple): ao.inputs["Color"].default_value = col
    else: nt.links.new(col, ao.inputs["Color"])
    nt.links.new(MVFX._mix_rgba(nt, 1.0, ao.outputs["Color"], MVFX._mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, True), blend="MULTIPLY"), bsdf.inputs["Base Color"])
def _wire_bump(nt: Any, height: Any, bsdf: Any, strength: float, dist: float, base_nrm: Any = None) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(height, bmp.inputs["Height"])
    if base_nrm is not None: nt.links.new(base_nrm, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); return bmp.outputs["Normal"]
def _img_box(nt: Any, path: Path, vec: Any, non_color: bool = False) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image, tex.projection, tex.projection_blend = bpy.data.images.load(str(path), check_existing=True), "BOX", 0.25
    if non_color: tex.image.colorspace_settings.name = "Non-Color"
    nt.links.new(vec, tex.inputs["Vector"]); return tex.outputs["Color"]
def _wire_pbr_rough_nrm(nt: Any, vec: Any, bsdf: Any, maps: dict[str, Path] | None, r0: float, r1: float, n_str: float, scale: float = 6.0) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale); nt.links.new(vec, mp.inputs["Vector"])
    rp, np_ = (maps or {}).get("roughness"), (maps or {}).get("normal")
    has_r = bool(rp and Path(rp).is_file())
    r_in = _img_box(nt, Path(rp), mp.outputs["Vector"], True) if has_r else _noise(nt, vec, 120.0, 6.0).outputs["Fac"]
    nt.links.new(MVFX._mr(nt, r_in, 0.0 if has_r else 0.2, 1.0 if has_r else 0.8, r0, r1, True), bsdf.inputs["Roughness"])
    if np_ and Path(np_).is_file():
        nrm = nt.nodes.new("ShaderNodeNormalMap"); nrm.inputs["Strength"].default_value = n_str
        nt.links.new(_img_box(nt, Path(np_), mp.outputs["Vector"], True), nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"]); return nrm.outputs["Normal"]
    return _wire_bump(nt, _noise(nt, vec, 180.0, 7.0).outputs["Fac"], bsdf, n_str, 0.00018)
def _grade_currency(nt: Any, col: Any, gamma: float, sat: float, val: float, tint: tuple[float, float, float, float], hue: float = 0.535) -> Any:
    """Rich Federal Reserve emerald-green grade (Gamma 1.72 -> HSV Hue=0.535, Sat=2.15, Val=0.72 * mint-emerald tint)."""
    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
    gam.inputs["Gamma"].default_value, hsv.inputs["Hue"].default_value = gamma, hue
    hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = sat, val
    nt.links.new(col, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
    return MVFX._mix_rgba(nt, 1.0, hsv.outputs["Color"], tint, blend="MULTIPLY")

def _make_nitride_slide(root: Any) -> bpy.types.Material:
    """Satin-blued machined nitride steel slide (0.010/0.013/0.019, Met 0.92, Rough 0.26..0.34 w/ brushed + oil breakup)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_PistolSlide_Nitride")
    vec, geom, mp = MVFX.obj_vec(nt, root), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 12.0, 12.0)
    nt.links.new(vec, mp.inputs["Vector"])
    ns_b, ns_oil, ns_w = _noise(nt, mp.outputs["Vector"], 220.0, 7.0, 0.55), _noise(nt, vec, 45.0, 5.0, 0.55), _noise(nt, vec, 260.0, 6.0, 0.60)
    base_c = MVFX._mix_rgba(nt, ns_b.outputs["Fac"], (0.0086, 0.0112, 0.0165, 1.0), (0.0114, 0.0148, 0.0215, 1.0))
    w_mask = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "MULTIPLY", MVFX._mr(nt, geom.outputs["Pointiness"], 0.53, 0.57, 0.0, 1.0, True), MVFX._mr(nt, ns_w.outputs["Fac"], 0.48, 0.85, 0.0, 1.0, True)), 0.36, clamp=True)
    _wire_ao(nt, MVFX._mix_rgba(nt, w_mask, base_c, (0.14, 0.16, 0.19, 1.0)), bsdf, dist=0.016, lo=0.40)
    _set_bsdf(bsdf, Metallic=0.92, Anisotropic=0.46)
    r_fac = MVFX._math(nt, "MULTIPLY_ADD", ns_b.outputs["Fac"], 0.55, MVFX._math(nt, "MULTIPLY", ns_oil.outputs["Fac"], 0.45), clamp=True)
    nt.links.new(MVFX._mr(nt, r_fac, 0.22, 0.78, 0.26, 0.34, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, ns_b.outputs["Fac"], bsdf, 0.06, 0.00008)
    return mat

def _make_vdi30_polymer(root: Any) -> bpy.types.Material:
    """High-contrast jet-black VDI-30 stippled polymer (0.0020/0.0023/0.0028, Spec 0.18, Rough 0.56..0.64, Voronoi 560)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_PistolFrame_VDI30"); vec = MVFX.obj_vec(nt, root)
    ns, vor = _noise(nt, vec, 200.0, 6.0, 0.55), _voronoi(nt, vec, 560.0, 0.22)
    _wire_ao(nt, MVFX._mix_rgba(nt, ns.outputs["Fac"], (0.0017, 0.0020, 0.0024, 1.0), (0.0023, 0.0026, 0.0032, 1.0)), bsdf, dist=0.018, lo=0.34)
    _set_bsdf(bsdf, Metallic=0.0, IOR=1.49, **{"Specular IOR Level": 0.18, "Coat Weight": 0.0})
    nt.links.new(MVFX._mr(nt, ns.outputs["Fac"], 0.20, 0.80, 0.56, 0.64, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, MVFX._math(nt, "MULTIPLY_ADD", vor.outputs["Distance"], 0.72, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.28)), bsdf, 0.46, 0.00040); return mat

def _make_metal_simple(name: str, root: Any, maps: dict[str, Path] | None, c0: tuple[float, float, float, float], c1: tuple[float, float, float, float], met: float, r0: float, r1: float, aniso: float = 0.42, n_str: float = 0.14) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_bsdf(name); vec = MVFX.obj_vec(nt, root)
    _wire_ao(nt, MVFX._mix_rgba(nt, _noise(nt, vec, 110.0, 6.0).outputs["Fac"], c0, c1), bsdf, dist=0.014, lo=0.42)
    _set_bsdf(bsdf, Metallic=met, Anisotropic=aniso)
    _wire_pbr_rough_nrm(nt, vec, bsdf, maps, r0, r1, n_str, scale=7.0); return mat

def _make_bullet_copper_hero(root: Any, cop_m: dict[str, Path] | None) -> bpy.types.Material:
    """Weathered golden-brass bullet (0.96/0.68/0.18 -> patina 0.42/0.28/0.09, Met 0.96, Rough 0.10..0.24, Aniso 0.48)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_BulletCopperHero")
    vec, mp = MVFX.obj_vec(nt, root), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.5, 32.0, 32.0); nt.links.new(vec, mp.inputs["Vector"])
    ns_pat, ns_fine = _noise(nt, vec, 28.0, 7.0, 0.68), _noise(nt, mp.outputs["Vector"], 140.0, 8.0, 0.60)
    pat_m = MVFX._math(nt, "MULTIPLY_ADD", MVFX._mr(nt, ns_pat.outputs["Fac"], 0.34, 0.74, 0.0, 1.0, True), 0.70, MVFX._math(nt, "MULTIPLY", ns_fine.outputs["Fac"], 0.30), clamp=True)
    _wire_ao(nt, MVFX._mix_rgba(nt, pat_m, (0.96, 0.68, 0.18, 1.0), (0.42, 0.28, 0.09, 1.0)), bsdf, dist=0.008, lo=0.52)
    _set_bsdf(bsdf, Metallic=0.96, Anisotropic=0.48)
    rp = (cop_m or {}).get("roughness"); has_rp = bool(rp and Path(rp).is_file())
    r_src = _img_box(nt, Path(rp), mp.outputs["Vector"], True) if has_rp else ns_fine.outputs["Fac"]
    r_mix = MVFX._math(nt, "MULTIPLY_ADD", pat_m, 0.65, MVFX._math(nt, "MULTIPLY", r_src, 0.35), clamp=True)
    nt.links.new(MVFX._mr(nt, r_mix, 0.12, 0.88, 0.10, 0.24, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, MVFX._math(nt, "MULTIPLY_ADD", ns_fine.outputs["Fac"], 0.58, MVFX._math(nt, "MULTIPLY", ns_pat.outputs["Fac"], 0.42)), bsdf, 0.18, 0.00018); return mat

def _make_bullet_groove_dark(root: Any) -> bpy.types.Material:
    """Deep machined circumferential grooves (dark-gold crevice 0.18/0.13/0.06, Met 0.90, Rough 0.44)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_BulletGrooveDark")
    vec = MVFX.obj_vec(nt, root)
    ns = _noise(nt, vec, 160.0, 6.0, 0.60)
    _wire_ao(nt, MVFX._mix_rgba(nt, ns.outputs["Fac"], (0.15, 0.10, 0.045, 1.0), (0.21, 0.15, 0.072, 1.0)), bsdf, dist=0.006, lo=0.35)
    _set_bsdf(bsdf, Metallic=0.90, Roughness=0.44, Anisotropic=0.35)
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.16, 0.00015)
    return mat

def _make_lead_base(root: Any) -> bpy.types.Material:
    """Flat circular tarnished dark gunmetal-pewter bullet base (0.085..0.15, Met 0.90, Rough 0.26..0.40 w/ central pitting)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_BulletLeadBase")
    vec = MVFX.obj_vec(nt, root)
    rel = MVFX._math(nt, "MULTIPLY_ADD", _voronoi(nt, vec, 260.0, 0.36).outputs["Distance"], 0.58, MVFX._math(nt, "MULTIPLY", _noise(nt, vec, 130.0, 7.0, 0.65).outputs["Fac"], 0.42), clamp=True)
    _wire_ao(nt, MVFX._mix_rgba(nt, rel, (0.085, 0.080, 0.068, 1.0), (0.15, 0.135, 0.105, 1.0)), bsdf, dist=0.008, lo=0.40)
    _set_bsdf(bsdf, Metallic=0.90)
    nt.links.new(MVFX._mr(nt, rel, 0.15, 0.85, 0.40, 0.26, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, rel, bsdf, 0.30, 0.00022)
    return mat

def _feathered_vfx_fac(nt: Any, vec: Any, pow_exp: float, scale: float, soot_cut: float, max_a: float) -> tuple[Any, Any]:
    """Domain-warped turbulent noise * abs(dot(N,I))^pow_exp feathered silhouette (ZERO Voronoi edge, ZERO hard blobs!)."""
    w_scl, warp, geom, dot_ni = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    w_scl.operation, w_scl.inputs["Scale"].default_value, warp.operation, dot_ni.operation = "SCALE", 0.036, "ADD", "DOT_PRODUCT"
    for s_o, d_i in ((_noise(nt, vec, scale * 0.50, 5.0, 0.65).outputs["Color"], w_scl.inputs[0]), (vec, warp.inputs[0]), (w_scl.outputs["Vector"], warp.inputs[1]), (geom.outputs["Normal"], dot_ni.inputs[0]), (geom.outputs["Incoming"], dot_ni.inputs[1])):
        nt.links.new(s_o, d_i)
    f_ns = _noise(nt, warp.outputs["Vector"], scale, 8.0, 0.72)
    core = MVFX._math(nt, "POWER", MVFX._math(nt, "ABSOLUTE", dot_ni.outputs["Value"], clamp=True), pow_exp, clamp=True)
    return MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "MULTIPLY", core, MVFX._mr(nt, f_ns.outputs["Fac"], soot_cut, 0.66, 0.0, 1.0, True), clamp=True), max_a, clamp=True), f_ns.outputs["Fac"]

def _mix_trans_bypass(nt: Any, out: Any, fac: Any, shader_sock: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for s_o, d_i in ((fac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (shader_sock, mx.inputs[2])):
        nt.links.new(s_o, d_i)
    MVFX.shadow_bypass(nt, mx.outputs["Shader"], out)

def _make_muzzle_fire(name: str, root: Any, c0: tuple[float, float, float, float], c1: tuple[float, float, float, float], s_min: float, s_max: float, pow_exp: float, soot_cut: float, max_a: float) -> bpy.types.Material:
    mat, nt, out = MVFX._new_mat(name)
    fac, n_fac = _feathered_vfx_fac(nt, MVFX.obj_vec(nt, root), pow_exp, 36.0, soot_cut, max_a)
    cr, em = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeEmission")
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = max(0.24, soot_cut), c0
    cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.86, c1
    nt.links.new(n_fac, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    nt.links.new(MVFX._mr(nt, n_fac, max(0.25, soot_cut), 0.86, s_min, s_max, True), em.inputs["Strength"])
    _mix_trans_bypass(nt, out, fac, em.outputs["Emission"])
    return mat

def _make_muzzle_shock(root: Any) -> bpy.types.Material:
    mat, nt, out = MVFX._new_mat("Mat_V27_MuzzleShock")
    lw, ns, em = nt.nodes.new("ShaderNodeLayerWeight"), _noise(nt, MVFX.obj_vec(nt, root), 36.0, 4.0), nt.nodes.new("ShaderNodeEmission")
    lw.inputs["Blend"].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value = 0.45, (1.00, 0.88, 0.72, 1.0), 2.2
    fac = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "POWER", lw.outputs["Facing"], 3.2, clamp=True), MVFX._mr(nt, ns.outputs["Fac"], 0.25, 0.85, 0.45, 1.0, True)), 0.14, clamp=True)
    _mix_trans_bypass(nt, out, fac, em.outputs["Emission"])
    return mat

def _make_gun_smoke_wisp(root: Any) -> bpy.types.Material:
    mat, nt, out = MVFX._new_mat("Mat_V27_GunSmokeWisp")
    fac, _ = _feathered_vfx_fac(nt, MVFX.obj_vec(nt, root), 2.1, 24.0, 0.42, 0.34)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.62, 1.0)
    _set_bsdf(bsdf, Roughness=0.95, **{"Specular IOR Level": 0.02})
    _mix_trans_bypass(nt, out, fac, bsdf.outputs["BSDF"])
    return mat

def _wire_currency_paper_bump(nt: Any, vec: Any, bsdf: Any, ink_bw: Any = None, fresh: bool = False) -> None:
    """Cotton-linen woven fiber paper bump (0.14) + tactile intaglio ink relief (RGBToBW->Invert, 0.24)."""
    mp, wv = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexWave")
    mp.inputs["Scale"].default_value = (1.0, 2.4, 1.0)
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "Y", 260.0, 2.2
    nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    p_h = MVFX._math(nt, "MULTIPLY_ADD", _noise(nt, vec, 280.0, 8.0, 0.65).outputs["Fac"], 0.62, MVFX._math(nt, "MULTIPLY", wv.outputs["Fac"], 0.38), clamp=True)
    p_nrm = _wire_bump(nt, p_h, bsdf, 0.14, 0.00012)
    if ink_bw is not None:
        inv = nt.nodes.new("ShaderNodeInvert"); inv.inputs["Fac"].default_value = 1.0
        nt.links.new(ink_bw, inv.inputs["Color"])
        _wire_bump(nt, inv.outputs["Color"], bsdf, 0.24, 0.00018, base_nrm=p_nrm)
        nt.links.new(MVFX._mr(nt, inv.outputs["Color"], 0.15, 0.85, 0.80 if fresh else 0.85, 0.68 if fresh else 0.73, True), bsdf.inputs["Roughness"])

def _make_currency_front(name: str, root: Any, front_png: Path, fresh: bool = False, repeat: bool = False) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_bsdf(name); ink_bw = None
    if front_png.is_file():
        tex, bw = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeRGBToBW")
        tex.image = bpy.data.images.load(str(front_png), check_existing=True)
        if repeat: tex.extension = "REPEAT"
        col = _grade_currency(nt, tex.outputs["Color"], 1.72, 2.15, 0.72, (0.76, 0.96, 0.70, 1.0), hue=0.535)
        if repeat: nt.links.new(col, bsdf.inputs["Base Color"])
        else: _wire_ao(nt, col, bsdf, dist=0.010, lo=(0.60 if fresh else 0.52))
        nt.links.new(tex.outputs["Color"], bw.inputs["Color"]); ink_bw = bw.outputs["Val"]
    else:
        bsdf.inputs["Base Color"].default_value = (0.18, 0.42, 0.16, 1.0) if fresh else (0.15, 0.36, 0.14, 1.0)
    _set_bsdf(bsdf, Roughness=(0.78 if fresh else 0.84), **{"Specular IOR Level": (0.07 if fresh else 0.06), "Sheen Weight": (0.10 if fresh else 0.08), "Sheen Roughness": 0.72, "Subsurface Weight": (0.06 if fresh else 0.05), "Subsurface Scale": 0.0005})
    _wire_currency_paper_bump(nt, MVFX.obj_vec(nt, root), bsdf, ink_bw=ink_bw, fresh=fresh)
    return mat

def _make_currency_edge(name: str, root: Any, edge_png: Path, fresh: bool = False) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_bsdf(name); vec = MVFX.obj_vec(nt, root)
    wv_lo, wv_hi, ns = _wave_x(nt, vec, 140.0, 0.55 if fresh else 1.15), _wave_x(nt, vec, 360.0, 0.45 if fresh else 0.95), _noise(nt, vec, 190.0, 6.0, 0.60)
    h_sh = MVFX._math(nt, "MULTIPLY_ADD", MVFX._math(nt, "MULTIPLY_ADD", wv_hi.outputs["Fac"], 0.62, MVFX._math(nt, "MULTIPLY", wv_lo.outputs["Fac"], 0.38), clamp=True), 0.78, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.22), clamp=True)
    c_tone = MVFX._mix_rgba(nt, MVFX._math(nt, "MULTIPLY_ADD", wv_lo.outputs["Fac"], 0.65, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.35), clamp=True), (0.42, 0.62, 0.38, 1.0), (0.68, 0.86, 0.60, 1.0))
    c_proc = MVFX._mix_rgba(nt, 1.0, c_tone, MVFX._mr(nt, wv_hi.outputs["Fac"], 0.0, 0.36, 0.34 if fresh else 0.28, 1.0, True), blend="MULTIPLY")
    if edge_png.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(edge_png), check_existing=True)
        c_proc = MVFX._mix_rgba(nt, 0.50, _grade_currency(nt, tex.outputs["Color"], 1.72, 2.15, 0.72, (0.76, 0.96, 0.70, 1.0), hue=0.535), c_proc)
    _wire_ao(nt, c_proc, bsdf, dist=0.014, lo=(0.44 if fresh else 0.36))
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.06, "Sheen Weight": 0.10})
    nt.links.new(MVFX._mr(nt, h_sh, 0.15, 0.85, 0.78 if fresh else 0.82, 0.86 if fresh else 0.90, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, h_sh, bsdf, 0.42, 0.00028); return mat

def _make_currency_strap(name: str, root: Any, strap_png: Path, fresh: bool = False) -> bpy.types.Material:
    """Classic warm gold-kraft Federal Reserve bank strap (0.76/0.50/0.14) with crisp dark forest-green ink accents."""
    mat, nt, _out, bsdf = _new_bsdf(name); vec = MVFX.obj_vec(nt, root)
    ns = _noise(nt, vec, 180.0, 6.0, 0.60)
    kraft = MVFX._mix_rgba(nt, ns.outputs["Fac"], (0.66, 0.42, 0.11, 1.0), (0.80, 0.54, 0.16, 1.0) if fresh else (0.76, 0.50, 0.14, 1.0))
    if strap_png.is_file():
        tex, bw = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeRGBToBW")
        tex.image, tex.extension = bpy.data.images.load(str(strap_png), check_existing=True), "REPEAT"
        nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
        col = MVFX._mix_rgba(nt, MVFX._mr(nt, bw.outputs["Val"], 0.10, 0.30, 0.0, 1.0, True), (0.016, 0.140, 0.040, 1.0), kraft)
    else:
        col = kraft
    _wire_ao(nt, col, bsdf, dist=0.010, lo=0.55)
    _set_bsdf(bsdf, Roughness=(0.76 if fresh else 0.84), **{"Specular IOR Level": 0.10, "Sheen Weight": 0.18, "Sheen Roughness": 0.70})
    _wire_bump(nt, ns.outputs["Fac"], bsdf, 0.22, 0.00040); return mat

def _make_cotton_or_thread(name: str, root: Any, col: tuple[float, float, float, float], r0: float, r1: float, sss: float, sheen: float, b_str: float = 0.34, em_col: tuple[float, float, float, float] | None = None) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_bsdf(name); vec = MVFX.obj_vec(nt, root)
    tw = MVFX._math(nt, "MULTIPLY_ADD", _noise(nt, vec, 260.0, 7.0, 0.68).outputs["Fac"], 0.55, MVFX._math(nt, "MULTIPLY", _wave_x(nt, vec, 320.0, 3.2).outputs["Fac"], 0.45), clamp=True)
    c_nat = MVFX._mix_rgba(nt, tw, tuple(c * 0.85 for c in col[:3]) + (1.0,), col)
    dim_mix = nt.nodes.new("ShaderNodeMix"); dim_mix.data_type, dim_mix.name = "RGBA", "DimMix"
    dim_mix.inputs[0].default_value, dim_mix.inputs[7].default_value = 0.0, (0.04, 0.06, 0.05, 1.0)
    nt.links.new(c_nat, dim_mix.inputs[6]); _wire_ao(nt, dim_mix.outputs[2], bsdf, dist=0.006, lo=0.45)
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.06, "Subsurface Weight": sss, "Subsurface Scale": 0.0008, "Sheen Weight": sheen, "Sheen Roughness": 0.72, "Transmission Weight": 0.0})
    if em_col is not None:
        _set_bsdf(bsdf, **{"Emission Color": em_col, "Emission Strength": 0.0})
        em_node, hm = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
        em_node.name, em_node.inputs["Color"].default_value, em_node.inputs["Strength"].default_value = "HighlightEmission", em_col, 1.9
        hm.name, hm.inputs["Fac"].default_value = "HighlightMix", 0.0
        for s_o, d_i in ((bsdf.outputs["BSDF"], hm.inputs[1]), (em_node.outputs["Emission"], hm.inputs[2]), (hm.outputs["Shader"], _out.inputs["Surface"])): nt.links.new(s_o, d_i)
    nt.links.new(MVFX._mr(nt, tw, 0.15, 0.85, r0, r1, True), bsdf.inputs["Roughness"]); _wire_bump(nt, tw, bsdf, b_str, 0.00028); return mat

def _make_paper_plug(root: Any, front_png: Path) -> bpy.types.Material:
    """Compressed emerald-green shredded US dollar pulp (box-projected bill + fibrous emerald-olive mottle)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_PaperPlug"); vec = MVFX.obj_vec(nt, root)
    wv, ns_hi, ns_lo = _wave_x(nt, vec, 520.0, 4.8), _noise(nt, vec, 260.0, 10.0, 0.80), _noise(nt, vec, 75.0, 6.0, 0.65)
    fac = MVFX._math(nt, "MULTIPLY_ADD", wv.outputs["Fac"], 0.38, MVFX._math(nt, "MULTIPLY_ADD", ns_hi.outputs["Fac"], 0.42, MVFX._math(nt, "MULTIPLY", ns_lo.outputs["Fac"], 0.20)), clamp=True)
    c_fib = MVFX._mix_rgba(nt, fac, (0.08, 0.18, 0.08, 1.0), (0.30, 0.44, 0.26, 1.0))
    if front_png.is_file():
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (22.0, 22.0, 22.0); nt.links.new(vec, mp.inputs["Vector"])
        c_fib = MVFX._mix_rgba(nt, 0.56, c_fib, _grade_currency(nt, _img_box(nt, front_png, mp.outputs["Vector"]), 1.72, 2.15, 0.70, (0.76, 0.96, 0.70, 1.0), hue=0.535))
    _wire_ao(nt, c_fib, bsdf, dist=0.010, lo=0.34)
    _set_bsdf(bsdf, Roughness=0.88, **{"Specular IOR Level": 0.05, "Sheen Weight": 0.50, "Sheen Roughness": 0.75, "Subsurface Weight": 0.06, "Subsurface Scale": 0.0005})
    _wire_bump(nt, fac, bsdf, 0.45, 0.00065); return mat

def _make_cutaway_tunnel_inner(root: Any, front_png: Path) -> bpy.types.Material:
    """Shredded emerald-currency bullet-tunnel interior: box-projected $1 bills + cotton pulp + cavity AO + deep rip bump."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_CutawayTunnelInner"); vec = MVFX.obj_vec(nt, root)
    shred = MVFX._math(nt, "MULTIPLY_ADD", _noise(nt, vec, 95.0, 10.0, 0.78).outputs["Fac"], 0.58, MVFX._math(nt, "MULTIPLY", _wave_x(nt, vec, 420.0, 4.2).outputs["Fac"], 0.42), clamp=True)
    pulp = MVFX._mix_rgba(nt, shred, (0.44, 0.54, 0.38, 1.0), (0.62, 0.66, 0.54, 1.0))
    if front_png.is_file():
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (16.0, 16.0, 16.0); nt.links.new(vec, mp.inputs["Vector"])
        bill = _grade_currency(nt, _img_box(nt, front_png, mp.outputs["Vector"]), 1.72, 2.15, 0.72, (0.76, 0.96, 0.70, 1.0), hue=0.535)
        base = MVFX._mix_rgba(nt, MVFX._mr(nt, shred, 0.28, 0.74, 0.20, 0.72, True), bill, pulp)
    else:
        base = MVFX._mix_rgba(nt, shred, (0.14, 0.34, 0.14, 1.0), pulp)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, 0.018
    nt.links.new(MVFX._mix_rgba(nt, MVFX._mr(nt, ao.outputs["AO"], 0.12, 0.92, 0.0, 1.0, True), (0.06, 0.10, 0.06, 1.0), base), bsdf.inputs["Base Color"])
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.04, "Sheen Weight": 0.45, "Sheen Roughness": 0.78, "Subsurface Weight": 0.05, "Subsurface Scale": 0.0005})
    nt.links.new(MVFX._mr(nt, shred, 0.15, 0.85, 0.82, 0.94, True), bsdf.inputs["Roughness"])
    _wire_bump(nt, shred, bsdf, 0.65, 0.00060); return mat

def _make_soda_aluminum(root: Any, steel_m: dict[str, Path] | None) -> bpy.types.Material:
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_SodaAluminum")
    vec, sep, mp = MVFX.obj_vec(nt, root), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (36.0, 36.0, 2.0); nt.links.new(vec, sep.inputs["Vector"]); nt.links.new(vec, mp.inputs["Vector"])
    ns = _noise(nt, mp.outputs["Vector"], 110.0, 6.0)
    _wire_ao(nt, MVFX._mix_rgba(nt, ns.outputs["Fac"], (0.80, 0.82, 0.85, 1.0), (0.88, 0.90, 0.92, 1.0)), bsdf, dist=0.015, lo=0.52)
    _set_bsdf(bsdf, Metallic=0.97, Anisotropic=0.60)
    base_nrm = _wire_pbr_rough_nrm(nt, vec, bsdf, steel_m, 0.18, 0.25, 0.06, scale=12.0)
    rad = MVFX._math(nt, "SQRT", MVFX._math(nt, "ADD", MVFX._math(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MVFX._math(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    _wire_bump(nt, MVFX._math(nt, "MULTIPLY_ADD", MVFX._math(nt, "SINE", MVFX._math(nt, "MULTIPLY", rad, 900.0)), 0.45, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.55)), bsdf, 0.12, 0.00012, base_nrm=base_nrm)
    return mat

def _make_soda_label(root: Any) -> bpy.types.Material:
    """Brand-free anodized crimson-red metallic sleeve w/ clearcoat & condensation micro-bump (ZERO copyrighted logos!)."""
    mat, nt, _out, bsdf = _new_bsdf("Mat_V27_SodaCrimsonLabel"); vec = MVFX.obj_vec(nt, root)
    vor, ns = _voronoi(nt, vec, 260.0, 0.35), _noise(nt, vec, 90.0, 5.0)
    _wire_ao(nt, MVFX._mix_rgba(nt, ns.outputs["Fac"], (0.56, 0.022, 0.026, 1.0), (0.64, 0.029, 0.034, 1.0)), bsdf, dist=0.018, lo=0.55)
    _set_bsdf(bsdf, Metallic=0.86, Roughness=0.24, **{"Coat Weight": 0.35, "Coat Roughness": 0.12})
    _wire_bump(nt, MVFX._math(nt, "MULTIPLY_ADD", MVFX._mr(nt, vor.outputs["Distance"], 0.0, 0.22, 1.0, 0.0, True), 0.65, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.15)), bsdf, 0.16, 0.00018)
    return mat

def build_v27_materials(local_root: Any = None) -> dict[str, bpy.types.Material]:
    """Build all 29 V29 cinema PBR & AgX VFX materials (diegetic cotton/linen glow, shredded tunnel, brass bullet & $1 bills)."""
    pr, bul, br, sr = _resolve_root(local_root, "pistol"), _resolve_root(local_root, "bullet"), _resolve_root(local_root, "bills"), _resolve_root(local_root, "stage")
    steel_m, cop_m = _fetch_pbr_safe("ambientcg", "Metal046B"), _fetch_pbr_safe("ambientcg", "Metal048B")
    front_p, edge_p, strap_p = _ASSETS_DIR / "dollar_bill_front.png", _ASSETS_DIR / "dollar_bill_edge.png", _ASSETS_DIR / "dollar_strap_100.png"
    return {
        "pistol_slide": _make_nitride_slide(pr),
        "pistol_frame": _make_vdi30_polymer(pr),
        "pistol_barrel": _make_metal_simple("Mat_V27_PistolBarrel", pr, steel_m, (0.028, 0.031, 0.036, 1.0), (0.038, 0.041, 0.047, 1.0), 0.94, 0.23, 0.29, 0.48, 0.14),
        "brand_engraved": _make_metal_simple("Mat_V27_BrandEngraved", pr, None, (0.24, 0.26, 0.29, 1.0), (0.28, 0.30, 0.33, 1.0), 0.88, 0.34, 0.38, 0.30, 0.06),
        "bullet_copper_hero": _make_bullet_copper_hero(bul, cop_m),
        "bullet_groove_dark": _make_bullet_groove_dark(bul),
        "bullet_lead_base": _make_lead_base(bul),
        "brass_casing": _make_metal_simple("Mat_V27_BrassCasing", pr, cop_m, (0.80, 0.60, 0.17, 1.0), (0.91, 0.71, 0.24, 1.0), 0.96, 0.14, 0.19, 0.50, 0.10),
        "mach_cone": MVFX.make_mach_slipstream_mat(bul),
        "muzzle_flash_core": _make_muzzle_fire("Mat_V27_MuzzleCore", pr, (1.00, 0.14, 0.0005, 1.0), (1.00, 0.44, 0.002, 1.0), 4.5, 7.8, 1.80, 0.38, 0.96),
        "muzzle_flash_outer": _make_muzzle_fire("Mat_V27_MuzzleOuter", pr, (1.00, 0.18, 0.0008, 1.0), (1.00, 0.42, 0.002, 1.0), 2.8, 4.8, 2.30, 0.46, 0.86),
        "muzzle_shock": _make_muzzle_shock(pr),
        "gun_smoke_wisp": _make_gun_smoke_wisp(pr),
        "bill_front": _make_currency_front("Mat_V27_BillFront", br, front_p, fresh=False),
        "bill_edge": _make_currency_edge("Mat_V27_BillEdge", br, edge_p, fresh=False),
        "bill_strap": _make_currency_strap("Mat_V27_BillStrap", br, strap_p, fresh=False),
        "confetti": _make_currency_front("Mat_V27_ConfettiShred", br, front_p, fresh=False, repeat=True),
        "bill_torn_core": _make_cotton_or_thread("Mat_V27_BillTornCore", br, (0.58, 0.66, 0.52, 1.0), 0.84, 0.92, 0.14, 0.48, 0.36),
        "cotton_fiber": _make_cotton_or_thread("Mat_V27_CottonFiber", br, (0.64, 0.68, 0.58, 1.0), 0.78, 0.90, 0.35, 0.60, 0.36, (1.0, 0.38, 0.005, 1.0)),
        "linen_fiber": _make_cotton_or_thread("Mat_V27_LinenFiber", br, (0.58, 0.66, 0.54, 1.0), 0.52, 0.58, 0.30, 0.65, 0.30, (0.0, 0.68, 1.0, 1.0)),
        "sec_red": _make_cotton_or_thread("Mat_V27_SecThreadRed", br, (0.68, 0.025, 0.03, 1.0), 0.62, 0.74, 0.28, 0.45, 0.32, (1.0, 0.015, 0.01, 1.0)),
        "sec_blue": _make_cotton_or_thread("Mat_V27_SecThreadBlue", br, (0.025, 0.09, 0.58, 1.0), 0.62, 0.74, 0.28, 0.45, 0.32, (0.02, 0.22, 1.0, 1.0)),
        "paper_plug": _make_paper_plug(br, front_p),
        "cutaway_tunnel_inner": _make_cutaway_tunnel_inner(br, front_p),
        "fresh_bill_front": _make_currency_front("Mat_V27_FreshBillFront", br, front_p, fresh=True),
        "fresh_bill_edge": _make_currency_edge("Mat_V27_FreshBillEdge", br, edge_p, fresh=True),
        "fresh_strap": _make_currency_strap("Mat_V27_FreshStrap", br, strap_p, fresh=True),
        "soda_aluminum": _make_soda_aluminum(sr, steel_m),
        "soda_label": _make_soda_label(sr),
    }
