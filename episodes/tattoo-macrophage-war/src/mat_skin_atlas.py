"""
mat_skin_atlas.py — V4 "Anatomical Atlas" Tissue-Layer Shaders for `tattoo-macrophage-war` (Blender 5.3 Cycles AgX)
Rich warm peach -> pink -> rose atlas palette (user reference) kept photoreal: Random-Walk-Skin SSS, wet coat,
micro bump. ALL texture coords via `TexCoord.Object` bound to the skin local root (stage-2 root for collagen).

Attribute contract (FLOAT, point domain, written by `hero_skin_cutaway` / `hero_skin_deep_layers`):
  * `tmw_depth` — 0 = layer bottom -> 1 = layer top (epidermis: papilla -> surface; dermis: hypodermis -> papilla).
                  Missing attribute (reads 0) -> automatic fallback to a local-Z depth estimate.
  * `tmw_cell`  — 0..1 constant per adipocyte lobule (missing -> `Geometry.Random Per Island`).
Keyed node: `SurfInk_Fade` (ShaderNodeValue, outputs[0]) on `epidermis_top` — 0 = surface ink stain, 1 = faded.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

import bpy  # noqa: E402,F401  (ensures Blender context; node trees built through helpers)
from mat_skin_cells import (  # noqa: E402
    PALETTE as P, _bump, _map_range, _math, _mix_rgba, _new_mat, _obj_coord, _root,
    _set_bsdf, _set_sss_skin, _tex, _val_node, _wrap_shadow_bypass,
)

# ── Atlas palette: sRGB hex -> linear, with AgX compensation (single retune point) ──────────
# AgX desaturates bright highlights toward white; a mild chroma lift + gain < 1 keeps pinks rich at p50 ~0.65.
AGX_SAT, AGX_GAIN = 1.15, 0.86


def _srgb_to_lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h: str, sat: float = AGX_SAT, gain: float = AGX_GAIN) -> tuple[float, float, float, float]:
    """`#RRGGBB` sRGB -> linear RGBA with luminance-preserving saturation lift and gain."""
    r, g, b = (_srgb_to_lin(int(h.lstrip("#")[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    out = [max(0.0, min(1.0, (y + (c - y) * sat) * gain)) for c in (r, g, b)]
    return (out[0], out[1], out[2], 1.0)


ATLAS_HEX: dict[str, str] = {
    "epi": "#F2B8A0", "epi_lo": "#E9A890", "epi_groove": "#DA9682", "pore": "#C9806E",
    "corneum": "#F6D2BE", "corneum_lo": "#EDC0A9", "granulosum": "#D98579",
    "spinosum": "#EE9F9A", "spin_membrane": "#DA8183", "spin_nucleus": "#C46A78", "basale": "#D9606E", "melanin": "#5E2C1E",
    "flake": "#F8DDCC", "flake_lo": "#F0C6B0",
    "papillary": "#F0A0A0", "reticular": "#E3878C", "dermis_fiber": "#D6767E", "fibroblast": "#B65366",
    "septa": "#E07A7A", "septa_lo": "#D26A6E", "adipo": "#EE9A80", "adipo_hi": "#D9735F",
    "muscle": "#B23A55", "muscle_hi": "#E07088", "fascia": "#F2B2B0", "fascia_lo": "#E89C9C",
    "collagen": "#EBC3B8", "collagen_pink": "#E2A89E",
}
ATLAS: dict[str, tuple[float, float, float, float]] = {k: hexlin(v) for k, v in ATLAS_HEX.items()}
A = ATLAS
EPI_Z, DERMIS_Z = (0.165, 0.200), (0.0, 0.165)  # local-Z fallbacks for `tmw_depth`
INK_CENTER = (0.0, -0.1415, 0.198)  # surface ink stain centre (skin-root local)


# ── Small node helpers ──────────────────────────────────────────────────────────────────────
def _lin_map(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "LINEAR", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = f0, f1
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]

def _lerp(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    """Float lerp `a + fac * (b - a)` (sockets or constants)."""
    return _math(nt, "MULTIPLY_ADD", _math(nt, "SUBTRACT", b, a), fac, a)

def _sep(nt: Any, vec: Any) -> Any:
    s = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, s.inputs["Vector"])
    return s

def _attr(nt: Any, name: str) -> Any:
    n = nt.nodes.new("ShaderNodeAttribute"); n.attribute_type, n.attribute_name = "GEOMETRY", name
    n.label = name
    return n.outputs["Fac"]

def _layer_depth(nt: Any, vec: Any, z0: float, z1: float) -> Any:
    """`tmw_depth` attribute, falling back to a local-Z estimate where the attribute reads ~0 (missing)."""
    a = _attr(nt, "tmw_depth")
    z_est = _lin_map(nt, _sep(nt, vec).outputs["Z"], z0, z1, 0.0, 1.0)
    return _lerp(nt, _lin_map(nt, a, 0.0, 0.004, 0.0, 1.0), z_est, a)

def _cut_mask(nt: Any) -> Any:
    """1.0 on the flat surgical cut face (object-space normal.y < -0.9), 0.0 elsewhere."""
    geo, vt = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "OBJECT"
    nt.links.new(geo.outputs["True Normal"], vt.inputs["Vector"])
    return _lin_map(nt, _sep(nt, vt.outputs["Vector"]).outputs["Y"], -0.93, -0.84, 1.0, 0.0)

def _stretch(nt: Any, vec: Any, scale: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping"); mp.vector_type = "POINT"
    nt.links.new(vec, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = scale, rot
    return mp.outputs["Vector"]

def _bsdf(nt: Any) -> Any:
    return nt.nodes.new("ShaderNodeBsdfPrincipled")

def _finish(nt: Any, bsdf: Any, out: Any, shadow_bypass: bool = False) -> None:
    if shadow_bypass: _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

def _skin_lines(nt: Any, vec: Any, scale: float = 430.0) -> Any:
    """Fine rhomboid dermatoglyphic grooves (~2.3 mm cells, anisotropic + rotated Voronoi edge) -> 1 in groove."""
    v = _tex(nt, "ShaderNodeTexVoronoi", _stretch(nt, vec, (1.0, 1.7, 1.0), (0.0, 0.0, 0.62)),
             {"feature": "DISTANCE_TO_EDGE"}, Scale=scale, Randomness=0.70)
    return _lin_map(nt, v.outputs["Distance"], 0.0, 0.045, 1.0, 0.0)


# ── Epidermis: skin surface + stratified cut face ──────────────────────────────────────────
def _epidermis_strata(nt: Any, vec: Any) -> tuple[Any, Any]:
    """Basale (rose + melanin) / spinosum (keratinocyte cells) / granulosum / corneum lamellae via `tmw_depth`."""
    d = _layer_depth(nt, vec, *EPI_Z)
    memb = _lin_map(nt, _tex(nt, "ShaderNodeTexVoronoi", vec, {"feature": "DISTANCE_TO_EDGE"}, Scale=1100.0, Randomness=0.85).outputs["Distance"], 0.0, 0.07, 1.0, 0.0)
    nuc = _map_range(nt, _tex(nt, "ShaderNodeTexVoronoi", vec, Scale=1100.0, Randomness=0.85).outputs["Distance"], 0.10, 0.20, 1.0, 0.0)
    spin = _mix_rgba(nt, _math(nt, "MULTIPLY", memb, 0.45), A["spinosum"], A["spin_membrane"])
    spin = _mix_rgba(nt, _math(nt, "MULTIPLY", nuc, 0.35), spin, A["spin_nucleus"])
    basale = _mix_rgba(nt, _math(nt, "MULTIPLY", memb, 0.30), A["basale"], A["spin_nucleus"])
    speck = _map_range(nt, _tex(nt, "ShaderNodeTexVoronoi", vec, Scale=1700.0, Randomness=1.0).outputs["Distance"], 0.06, 0.14, 1.0, 0.0)
    gran = _mix_rgba(nt, _math(nt, "MULTIPLY", speck, 0.55), A["granulosum"], A["spin_nucleus"])
    lam = _tex(nt, "ShaderNodeTexWave", vec, {"wave_type": "BANDS", "bands_direction": "Z"}, Scale=520.0, Distortion=1.5).outputs["Fac"]
    corn = _mix_rgba(nt, _math(nt, "MULTIPLY", lam, 0.40), A["corneum"], A["corneum_lo"])
    col = _mix_rgba(nt, _map_range(nt, d, 0.11, 0.17, 0.0, 1.0), basale, spin)
    col = _mix_rgba(nt, _map_range(nt, d, 0.68, 0.72, 0.0, 1.0), col, gran)
    col = _mix_rgba(nt, _map_range(nt, d, 0.78, 0.82, 0.0, 1.0), col, corn)
    dot = _map_range(nt, _tex(nt, "ShaderNodeTexVoronoi", vec, Scale=520.0, Randomness=1.0).outputs["Distance"], 0.09, 0.17, 1.0, 0.0)
    clus = _map_range(nt, _tex(nt, "ShaderNodeTexNoise", vec, Scale=60.0, Detail=3.0).outputs["Fac"], 0.42, 0.60, 0.25, 1.0)
    keep = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", _map_range(nt, d, 0.10, 0.45, 0.0, 1.0), 0.88), True)
    mel = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", dot, clus, True), keep, True)
    col = _mix_rgba(nt, mel, col, A["melanin"])
    h_cut = _math(nt, "MULTIPLY_ADD", memb, -0.5, _math(nt, "MULTIPLY_ADD", lam, 0.12, 1.0))
    return col, h_cut


def build_epidermis_top_mat(skin_root: Any = None) -> Any:
    """Warm peach `#F2B8A0` skin (fine rhomboid lines + pores) with stratified cut face & keyed `SurfInk_Fade` stain."""
    mat, nt, out = _new_mat("TMW_EpidermisTop"); vec = _obj_coord(nt, skin_root); bsdf = _bsdf(nt)
    cut = _cut_mask(nt)
    mott = _tex(nt, "ShaderNodeTexNoise", vec, Scale=24.0, Detail=5.0, Roughness=0.55).outputs["Fac"]
    groove = _skin_lines(nt, vec)
    pore = _map_range(nt, _tex(nt, "ShaderNodeTexVoronoi", vec, Scale=150.0, Randomness=1.0).outputs["Distance"], 0.03, 0.075, 1.0, 0.0)
    top = _mix_rgba(nt, _map_range(nt, mott, 0.30, 0.70, 0.0, 1.0), A["epi_lo"], A["epi"])
    top = _mix_rgba(nt, _math(nt, "MULTIPLY", groove, 0.38), top, A["epi_groove"])
    top = _mix_rgba(nt, _math(nt, "MULTIPLY", pore, 0.55), top, A["pore"])
    h_top = _math(nt, "MULTIPLY_ADD", groove, -0.55, _math(nt, "MULTIPLY_ADD", pore, -0.45, _math(nt, "MULTIPLY_ADD", mott, 0.15, 1.0)))
    strata, h_cut = _epidermis_strata(nt, vec)
    col = _mix_rgba(nt, cut, top, strata)
    # Surface tattoo-ink stain (radial, jittered) faded by keyed `SurfInk_Fade` (0 = stain, 1 = gone).
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "DISTANCE"
    nt.links.new(vec, vm.inputs[0]); vm.inputs[1].default_value = INK_CENTER
    ns_ink = _tex(nt, "ShaderNodeTexNoise", vec, Scale=55.0, Detail=6.0)
    dist_j = _math(nt, "MULTIPLY_ADD", _math(nt, "SUBTRACT", ns_ink.outputs["Fac"], 0.5), 0.016, vm.outputs["Value"])
    radial = _math(nt, "SUBTRACT", 1.0, _map_range(nt, dist_j, 0.018, 0.048, 0.0, 1.0), True)
    fade_inv = _math(nt, "SUBTRACT", 1.0, _val_node(nt, "SurfInk_Fade", 0.0), True)
    stain = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", radial, fade_inv, True), 0.90, True)
    nt.links.new(_mix_rgba(nt, stain, col, P["ink"]), bsdf.inputs["Base Color"])
    _set_sss_skin(bsdf, 0.30, 0.012, (1.0, 0.35, 0.20))
    nt.links.new(_math(nt, "MULTIPLY", 0.30, _math(nt, "MULTIPLY_ADD", stain, -0.68, 1.0, True), True), bsdf.inputs["Subsurface Weight"])
    r_top = _math(nt, "MULTIPLY_ADD", groove, 0.06, _map_range(nt, mott, 0.2, 0.8, 0.44, 0.52))
    nt.links.new(_lerp(nt, cut, r_top, 0.36), bsdf.inputs["Roughness"])
    nt.links.new(_lerp(nt, cut, 0.06, 0.22), bsdf.inputs["Coat Weight"])
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.45, "Coat Roughness": 0.18, "Coat IOR": 1.40})
    nt.links.new(_bump(nt, _lerp(nt, cut, h_top, h_cut), 0.12, 0.0003), bsdf.inputs["Normal"])
    _finish(nt, bsdf, out); return mat


def build_epidermis_flake_mat(skin_root: Any = None) -> Any:
    """Paper-thin translucent peeling keratin sheets (pale peach-ivory, `0.22` transparent + shadow bypass)."""
    mat, nt, out = _new_mat("TMW_EpidermisFlake"); vec = _obj_coord(nt, skin_root); bsdf = _bsdf(nt)
    ns = _tex(nt, "ShaderNodeTexNoise", vec, Scale=54.0, Detail=6.0).outputs["Fac"]
    groove = _skin_lines(nt, vec)
    col = _mix_rgba(nt, _map_range(nt, ns, 0.3, 0.7, 0.0, 1.0), A["flake_lo"], A["flake"])
    nt.links.new(_mix_rgba(nt, _math(nt, "MULTIPLY", groove, 0.30), col, A["epi_groove"]), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, ns, 0.2, 0.8, 0.52, 0.62), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", groove, -0.5, ns), 0.14, 0.0003), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.25, 0.006, (1.0, 0.45, 0.28))
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.36, "Sheen Weight": 0.20, "Sheen Tint": A["flake"], "Coat Weight": 0.05,
                       "Transmission Weight": 0.15})
    tr, mix_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    mix_a.name = mix_a.label = "Flake_Translucency"; mix_a.inputs["Fac"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], mix_a.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix_a.inputs[2])
    _wrap_shadow_bypass(nt, mix_a.outputs["Shader"], out); return mat


def build_stratum_corneum_mat(skin_root: Any = None) -> Any:
    """Pale peach `#F6D2BE` lamellar keratin rim (horizontal lamellae, slight sheen)."""
    mat, nt, out = _new_mat("TMW_StratumCorneum"); vec = _obj_coord(nt, skin_root); bsdf = _bsdf(nt)
    lam = _tex(nt, "ShaderNodeTexWave", vec, {"wave_type": "BANDS", "bands_direction": "Z"}, Scale=300.0, Distortion=2.0).outputs["Fac"]
    ns = _tex(nt, "ShaderNodeTexNoise", vec, Scale=46.0, Detail=6.0).outputs["Fac"]
    fac = _math(nt, "MULTIPLY_ADD", lam, 0.45, _math(nt, "MULTIPLY", ns, 0.25))
    nt.links.new(_mix_rgba(nt, fac, A["corneum"], A["corneum_lo"]), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, fac, 0.18, 0.0003), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.20, 0.008, (1.0, 0.45, 0.28))
    _set_bsdf(bsdf, Roughness=0.50, **{"Specular IOR Level": 0.40, "Sheen Weight": 0.25, "Sheen Tint": A["corneum"],
                                       "Coat Weight": 0.10, "Coat Roughness": 0.25})
    _finish(nt, bsdf, out); return mat


# ── Dermis, hypodermis matrix, adipocytes ─────────────────────────────────────────────────
def build_dermis_tissue_mat(skin_root: Any = None, cut_face: bool = False) -> Any:
    """Papillary `#F0A0A0` -> reticular `#E3878C` fibrous wet dermis; cut face adds stippled fibroblast nuclei."""
    mat, nt, out = _new_mat("TMW_DermisCutFace" if cut_face else "TMW_DermisTissue"); vec = _obj_coord(nt, skin_root)
    bsdf, d = _bsdf(nt), _layer_depth(nt, vec, *DERMIS_Z)
    fib = _tex(nt, "ShaderNodeTexNoise", _stretch(nt, vec, (0.16, 1.0, 1.0)), Scale=95.0, Detail=8.0, Roughness=0.6, Distortion=0.4).outputs["Fac"]
    base = _mix_rgba(nt, _map_range(nt, d, 0.70, 0.88, 0.0, 1.0), A["reticular"], A["papillary"])
    col = _mix_rgba(nt, _math(nt, "MULTIPLY", _map_range(nt, fib, 0.40, 0.68, 0.0, 1.0), 0.42), base, A["dermis_fiber"])
    h = fib
    if cut_face:
        nv = _tex(nt, "ShaderNodeTexVoronoi", _stretch(nt, vec, (0.45, 1.0, 1.0)), Scale=260.0, Randomness=1.0)
        speck = _map_range(nt, nv.outputs["Distance"], 0.06, 0.12, 1.0, 0.0)
        nuc = _math(nt, "MULTIPLY", speck, _lin_map(nt, nv.outputs["Color"], 0.55, 0.65, 0.0, 1.0), True)
        col = _mix_rgba(nt, _math(nt, "MULTIPLY", nuc, 0.75), col, A["fibroblast"])
        h = _math(nt, "MULTIPLY_ADD", nuc, -0.6, fib)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, h, 0.20 if cut_face else 0.14, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.30, 0.012, (1.0, 0.35, 0.20))
    _set_bsdf(bsdf, Roughness=0.38 if cut_face else 0.42, **{"Coat Weight": 0.32 if cut_face else 0.26, "Coat Roughness": 0.12,
                                                             "Specular IOR Level": 0.45})
    _finish(nt, bsdf, out); return mat


def build_hypodermis_fat_mat(skin_root: Any = None) -> Any:
    """Rose `#E07A7A` fibrous matrix / septa between adipocyte lobules (wet, `SSS 0.35`)."""
    mat, nt, out = _new_mat("TMW_HypodermisFat"); vec = _obj_coord(nt, skin_root); bsdf = _bsdf(nt)
    ns = _tex(nt, "ShaderNodeTexNoise", _stretch(nt, vec, (0.3, 1.0, 1.0)), Scale=60.0, Detail=6.0).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, _map_range(nt, ns, 0.3, 0.7, 0.0, 1.0), A["septa_lo"], A["septa"]), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, ns, 0.15, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.35, 0.012, (1.0, 0.40, 0.25))
    _set_bsdf(bsdf, Roughness=0.36, **{"Coat Weight": 0.30, "Coat Roughness": 0.10, "Specular IOR Level": 0.45})
    _finish(nt, bsdf, out); return mat


def build_adipocyte_mat(skin_root: Any = None) -> Any:
    """Glossy packed fat globules `#EE9A80` core -> saturated rose rim `#D9735F` at grazing, ±8% per-lobule jitter via `tmw_cell`."""
    mat, nt, out = _new_mat("TMW_Adipocyte"); vec = _obj_coord(nt, skin_root); bsdf = _bsdf(nt)
    cell, geo = _attr(nt, "tmw_cell"), nt.nodes.new("ShaderNodeNewGeometry")
    j = _lerp(nt, _lin_map(nt, cell, 0.0, 0.002, 0.0, 1.0), geo.outputs["Random Per Island"], cell)
    jc = _math(nt, "SUBTRACT", j, 0.5)
    lw = _tex(nt, "ShaderNodeLayerWeight", Blend=0.45)
    col = _mix_rgba(nt, _map_range(nt, lw.outputs["Facing"], 0.10, 0.85, 0.0, 1.0), A["adipo"], A["adipo_hi"])
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Fac"].default_value = 1.0
    nt.links.new(_math(nt, "MULTIPLY_ADD", jc, 0.05, 0.5), hs.inputs["Hue"])
    nt.links.new(_math(nt, "MULTIPLY_ADD", jc, 0.12, 1.0), hs.inputs["Saturation"])
    nt.links.new(_math(nt, "MULTIPLY_ADD", jc, 0.16, 1.0), hs.inputs["Value"])
    nt.links.new(col, hs.inputs["Color"]); nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
    ns = _tex(nt, "ShaderNodeTexNoise", vec, Scale=160.0, Detail=4.0).outputs["Fac"]
    nt.links.new(_bump(nt, ns, 0.05, 0.0002), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.35, 0.004, (1.0, 0.40, 0.22))
    _set_bsdf(bsdf, Roughness=0.30, **{"Coat Weight": 0.45, "Coat Roughness": 0.10, "Coat IOR": 1.45, "Specular IOR Level": 0.35})
    _finish(nt, bsdf, out); return mat


# ── Deep layers: skeletal muscle, deep fascia, collagen ──────────────────────────────────
def build_muscle_fiber_mat(root: Any = None) -> Any:
    """Deep rose `#B23A55` skeletal muscle bundles, lighter `#E07088` striations along local X, anisotropic sheen."""
    mat, nt, out = _new_mat("TMW_MuscleFiber"); vec = _obj_coord(nt, root); bsdf = _bsdf(nt)
    fv = _stretch(nt, vec, (0.12, 1.0, 1.0))
    bund = _tex(nt, "ShaderNodeTexWave", fv, {"wave_type": "BANDS", "bands_direction": "Z"}, Scale=105.0, Distortion=5.0,
                Detail=3.0, **{"Detail Scale": 1.2}).outputs["Fac"]
    fibril = _tex(nt, "ShaderNodeTexNoise", fv, Scale=260.0, Detail=6.0).outputs["Fac"]
    cross = _tex(nt, "ShaderNodeTexWave", vec, {"wave_type": "BANDS", "bands_direction": "X"}, Scale=900.0).outputs["Fac"]
    col = _mix_rgba(nt, _map_range(nt, bund, 0.25, 0.85, 0.0, 1.0), A["muscle"], A["muscle_hi"])
    col = _mix_rgba(nt, _map_range(nt, fibril, 0.45, 0.70, 0.0, 0.35), col, A["muscle"])
    col = _mix_rgba(nt, _math(nt, "MULTIPLY", cross, 0.10), col, A["muscle"])
    nt.links.new(col, bsdf.inputs["Base Color"])
    h = _math(nt, "MULTIPLY_ADD", bund, 0.6, _math(nt, "MULTIPLY_ADD", fibril, 0.3, _math(nt, "MULTIPLY", cross, 0.08)))
    nt.links.new(_bump(nt, h, 0.22, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.30, 0.010, (1.0, 0.30, 0.18))
    _set_bsdf(bsdf, Roughness=0.34, Anisotropic=0.55, **{"Anisotropic Rotation": 0.0, "Sheen Weight": 0.30, "Sheen Tint": A["muscle_hi"],
                                                         "Coat Weight": 0.40, "Coat Roughness": 0.10, "Specular IOR Level": 0.50})
    _finish(nt, bsdf, out); return mat


def build_deep_fascia_mat(root: Any = None) -> Any:
    """Translucent pale-pink `#F2B2B0` deep-fascia membrane (`Coat 0.5`, `Transmission 0.2`, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_DeepFascia"); vec = _obj_coord(nt, root); bsdf = _bsdf(nt)
    ns = _tex(nt, "ShaderNodeTexNoise", _stretch(nt, vec, (0.2, 1.0, 1.0)), Scale=120.0, Detail=5.0).outputs["Fac"]
    nt.links.new(_mix_rgba(nt, _map_range(nt, ns, 0.35, 0.70, 0.0, 1.0), A["fascia_lo"], A["fascia"]), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, ns, 0.08, 0.0003), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.20, 0.006, (1.0, 0.40, 0.30))
    _set_bsdf(bsdf, Roughness=0.26, **{"Coat Weight": 0.50, "Coat Roughness": 0.08, "Transmission Weight": 0.20,
                                       "Sheen Weight": 0.20, "Sheen Tint": A["fascia"], "Specular IOR Level": 0.50})
    _finish(nt, bsdf, out, shadow_bypass=True); return mat


def build_collagen_fiber_mat(root: Any = None) -> Any:
    """Pale rose-ivory `#EBC3B8` collagen strands / septa (pinker at grazing; `SSS 0.30`, anisotropic sheen)."""
    mat, nt, out = _new_mat("TMW_CollagenFiber"); bsdf = _bsdf(nt)
    tw = _tex(nt, "ShaderNodeTexWave", _obj_coord(nt, root), Scale=42.0, Distortion=1.8)
    lw = _tex(nt, "ShaderNodeLayerWeight", Blend=0.35)
    nt.links.new(_mix_rgba(nt, lw.outputs["Facing"], A["collagen"], A["collagen_pink"]), bsdf.inputs["Base Color"])
    nt.links.new(_bump(nt, tw.outputs["Fac"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_sss_skin(bsdf, 0.30, 0.010, (1.0, 0.45, 0.30))
    _set_bsdf(bsdf, Roughness=0.36, Anisotropic=0.55, **{"Anisotropic Rotation": 0.25, "Coat Weight": 0.18, "Coat Roughness": 0.12,
                                                         "Sheen Weight": 0.30, "Sheen Tint": A["collagen"]})
    _finish(nt, bsdf, out); return mat


def build_skin_atlas_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble the 10 V4 atlas tissue-layer materials (call LAST in the facade so these keys override)."""
    skin_r = _root(local_roots, "skin", "skin_root", "stage1_root", "stage1")
    s2_r = _root(local_roots, "stage2_root", "stage2", "cavern_root")
    return {
        "epidermis_top": build_epidermis_top_mat(skin_r), "epidermis_flake": build_epidermis_flake_mat(skin_r),
        "stratum_corneum": build_stratum_corneum_mat(skin_r),
        "dermis_tissue": build_dermis_tissue_mat(skin_r, cut_face=False), "dermis_cut_face": build_dermis_tissue_mat(skin_r, cut_face=True),
        "hypodermis_fat": build_hypodermis_fat_mat(skin_r), "adipocyte": build_adipocyte_mat(skin_r),
        "muscle_fiber": build_muscle_fiber_mat(skin_r), "deep_fascia": build_deep_fascia_mat(skin_r),
        "collagen_fiber": build_collagen_fiber_mat(s2_r or skin_r),
    }


__all__ = [
    "ATLAS", "ATLAS_HEX", "hexlin", "build_skin_atlas_materials", "build_epidermis_top_mat", "build_epidermis_flake_mat",
    "build_stratum_corneum_mat", "build_dermis_tissue_mat", "build_hypodermis_fat_mat", "build_adipocyte_mat",
    "build_muscle_fiber_mat", "build_deep_fascia_mat", "build_collagen_fiber_mat",
]
