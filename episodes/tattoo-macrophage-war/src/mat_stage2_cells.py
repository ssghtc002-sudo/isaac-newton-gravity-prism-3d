"""
mat_stage2_cells.py — V4 "Anatomical Atlas" Stage-2 cell & ECM shaders (`tattoo-macrophage-war`, Blender 5.3 Cycles AgX).

Self-contained (own node helpers, zero imports from other episode material modules) so the
shared facade `tmw_materials.py` stays untouched. Consumers override `mats` entries locally:
  * `build_macrophage_mats()` -> lavender-pink SSS cytoplasm with lamellipodia ruffles (keeps the
    animated Value nodes `M1_Alpha`, `M1_ApopMix`, `M2_Alpha`), H&E kidney nucleus with chromatin
    speckle, amber/pink lysosomes, wet blue-black ink phagosomes.
  * `build_ecm_mats(stage2_root)` -> rose-ivory `#EBC3B8` collagen bundles graded for 3 depth planes,
    spindle fibroblasts, capillary endothelium (cobblestone cell borders), biconcave RBCs, warm particles.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]


def srgb_hex(h: str, a: float = 1.0) -> RGBA:
    """`#RRGGBB` sRGB -> linear RGBA (exact IEC 61966-2-1 transfer)."""
    h, out = h.lstrip("#"), []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], a)


PAL: dict[str, RGBA] = {
    "cyto": srgb_hex("D696BC"), "cyto_ridge": srgb_hex("E6B2CE"), "cyto_rim": srgb_hex("F0C4DA"),
    "cyto_patrol": srgb_hex("CC9CC8"), "apop": srgb_hex("A898B4"), "apop_rim": srgb_hex("C8B8D8"),
    "nuc": srgb_hex("7A4A9A"), "nuc_lo": srgb_hex("9C70BA"), "nuc_dark": srgb_hex("3E1F5A"),
    "lyso_amber": srgb_hex("E8A04A"), "lyso_pink": srgb_hex("E07A92"), "ink": (0.008, 0.010, 0.022, 1.0),
    "collagen": srgb_hex("CC8A88"), "collagen_shade": srgb_hex("A86470"), "near_rose": srgb_hex("B8686E"),
    "far_rose": srgb_hex("C8788A"), "fibro": srgb_hex("EEC6CC"), "fibro_nuc": srgb_hex("8C5CAA"),
    "endo": srgb_hex("F2BCBC"), "endo_border": srgb_hex("C88088"), "endo_nuc": srgb_hex("9A6AB0"),
    "rbc": srgb_hex("B8202C"), "rbc_hi": srgb_hex("DC4A4E"), "particle": srgb_hex("F6D0BC"),
}


# ── Minimal node helpers ────────────────────────────────────────────────────────────────────────
def _new(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name=name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _feed(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)): sock.default_value = float(src)
    elif isinstance(src, tuple): sock.default_value = src
    elif src is not None: nt.links.new(src, sock)


def _node(nt: Any, kind: str, vec: Any = None, attrs: dict[str, Any] | None = None, **inp: Any) -> Any:
    n = nt.nodes.new(kind)
    for k, v in (attrs or {}).items(): setattr(n, k, v)
    for k, v in inp.items(): n.inputs[k].default_value = v
    if vec is not None: nt.links.new(vec, n.inputs["Vector"])
    return n


def _set(bsdf: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v


def _math(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    if isinstance(c, bool): clamp, c = c, None
    n = nt.nodes.new("ShaderNodeMath"); n.operation, n.use_clamp = op, bool(clamp)
    _feed(nt, n.inputs[0], a); _feed(nt, n.inputs[1], b)
    if c is not None: _feed(nt, n.inputs[2], c)
    return n.outputs["Value"]


def _mapr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): mr.inputs[k].default_value = v
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]


def _mix(nt: Any, fac: Any, ca: Any, cb: Any) -> Any:
    """`ShaderNodeMix` RGBA (Blender 5.3: Fac `[0]`, A `[6]`, B `[7]`, Result `[2]`)."""
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.clamp_factor = "RGBA", True
    _feed(nt, m.inputs[0], fac); _feed(nt, m.inputs[6], ca); _feed(nt, m.inputs[7], cb)
    return m.outputs[2]


def _coord(nt: Any, root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None: tc.object = root
    return tc.outputs["Object"]


def _bump(nt: Any, height: Any, strength: float, dist: float) -> Any:
    b = _node(nt, "ShaderNodeBump", Strength=strength, Distance=dist)
    nt.links.new(height, b.inputs["Height"]); return b.outputs["Normal"]


def _val(nt: Any, name: str, default: float) -> Any:
    n = nt.nodes.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = float(default)
    return n.outputs[0]


def _sss(bsdf: Any, weight: float, scale: float, radius: tuple[float, float, float]) -> None:
    if hasattr(bsdf, "subsurface_method"):
        try: bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        except Exception: pass  # noqa: BLE001
    _set(bsdf, **{"Subsurface Weight": weight, "Subsurface Scale": scale, "Subsurface Radius": radius})


def _facing(nt: Any, blend: float) -> Any:
    return _node(nt, "ShaderNodeLayerWeight", Blend=blend).outputs["Facing"]


def _opacity_out(nt: Any, shader: Any, opacity: Any, out: Any) -> None:
    """Mix `Transparent -> shader` by `opacity` and route shadow rays through (`Is Shadow Ray -> Transparent`)."""
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    _feed(nt, mx.inputs["Fac"], opacity); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader, mx.inputs[2])
    lp, tr2, mx2 = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx2.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx2.inputs[1])
    nt.links.new(tr2.outputs["BSDF"], mx2.inputs[2]); nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])


# ── Macrophage family ───────────────────────────────────────────────────────────────────────────
def build_cytoplasm_mat(
    name: str, base: RGBA, alpha_node: str | None = None, apop_node: str | None = None,
    rim_gain: float = 1.0, opacity: tuple[float, float] = (0.48, 0.92), ruffle_scale: float = 46.0,
) -> Any:
    """Translucent lavender-pink cytoplasm: Random-Walk SSS, low transmission, lamellipodia ridge bump
    (Object-space warped Voronoi edges + fine noise), brighter Fresnel rim, milky (not glass) body."""
    mat, nt, out = _new(name); vec = _coord(nt)  # each cell's own object space -> texture rides the cell
    warp = _node(nt, "ShaderNodeTexNoise", vec, Scale=7.5, Detail=3.0)
    wv = nt.nodes.new("ShaderNodeVectorMath"); wv.operation = "MULTIPLY_ADD"
    nt.links.new(warp.outputs["Color"], wv.inputs[0]); wv.inputs[1].default_value = (0.018, 0.018, 0.018); nt.links.new(vec, wv.inputs[2])
    edge = _node(nt, "ShaderNodeTexVoronoi", wv.outputs["Vector"], {"feature": "DISTANCE_TO_EDGE"}, Scale=ruffle_scale)
    ridge = _mapr(nt, edge.outputs["Distance"], 0.0, 0.075, 1.0, 0.0)  # 1.0 on lamellipodia fold crests
    fine = _node(nt, "ShaderNodeTexNoise", vec, Scale=170.0, Detail=8.0, Roughness=0.62)
    height = _math(nt, "MULTIPLY_ADD", ridge, 0.72, _math(nt, "MULTIPLY", fine.outputs["Fac"], 0.28))
    fac = _facing(nt, 0.38); fres = _math(nt, "POWER", fac, 1.6, True)
    col = _mix(nt, _math(nt, "MULTIPLY", ridge, 0.65), base, PAL["cyto_ridge"]); rim = PAL["cyto_rim"]
    if apop_node is not None:
        v_apop = _val(nt, apop_node, 0.0)
        col, rim = _mix(nt, v_apop, col, PAL["apop"]), _mix(nt, v_apop, PAL["cyto_rim"], PAL["apop_rim"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); _feed(nt, bsdf.inputs["Base Color"], col); _feed(nt, bsdf.inputs["Emission Color"], rim)
    _sss(bsdf, 0.38, 0.004, (1.0, 0.62, 0.80))
    _set(bsdf, Roughness=0.30, IOR=1.38, **{"Transmission Weight": 0.12, "Coat Weight": 0.45, "Coat Roughness": 0.08,
                                            "Coat IOR": 1.40, "Sheen Weight": 0.08, "Sheen Tint": PAL["cyto_rim"], "Specular IOR Level": 0.40})
    nt.links.new(_bump(nt, height, 0.42, 0.0012), bsdf.inputs["Normal"])
    nt.links.new(_math(nt, "MULTIPLY_ADD", _math(nt, "POWER", fac, 2.2, True), 0.50 * rim_gain, 0.02), bsdf.inputs["Emission Strength"])
    op = _math(nt, "MULTIPLY_ADD", ridge, 0.10, _mapr(nt, fres, 0.0, 1.0, opacity[0], opacity[1]), True)
    back = nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"]
    op = _math(nt, "MULTIPLY", op, _math(nt, "MULTIPLY_ADD", back, -0.55, 1.0), True)  # thinner far wall -> nucleus reads
    if alpha_node is not None: op = _math(nt, "MULTIPLY", op, _val(nt, alpha_node, 1.0), True)
    _opacity_out(nt, bsdf.outputs["BSDF"], op, out); return mat


def build_hne_nucleus_mat(name: str = "TMW_V4_HnE_Nucleus", base: RGBA = PAL["nuc"], emit: float = 0.32) -> Any:
    """H&E haematoxylin-purple nucleus: chromatin speckle (Voronoi F1) + peripheral heterochromatin rim."""
    mat, nt, out = _new(name); vec = _coord(nt)
    ns = _node(nt, "ShaderNodeTexNoise", vec, Scale=70.0, Detail=6.0)
    vor = _node(nt, "ShaderNodeTexVoronoi", vec, Scale=210.0, Randomness=1.0)
    speck = _mapr(nt, vor.outputs["Distance"], 0.05, 0.24, 1.0, 0.0)
    col = _mix(nt, ns.outputs["Fac"], PAL["nuc_lo"], base)
    col = _mix(nt, _math(nt, "MULTIPLY", speck, 0.80), col, PAL["nuc_dark"])
    col = _mix(nt, _math(nt, "MULTIPLY", _math(nt, "POWER", _facing(nt, 0.35), 2.5, True), 0.55), col, PAL["nuc_dark"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _sss(bsdf, 0.18, 0.002, (0.80, 0.42, 1.0))
    _set(bsdf, Roughness=0.42, **{"Coat Weight": 0.28, "Coat Roughness": 0.12, "Emission Strength": emit})
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", speck, 0.6, _math(nt, "MULTIPLY", ns.outputs["Fac"], 0.4)), 0.35, 0.0006), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def build_lysosome_mat() -> Any:
    """Warm amber <-> rose-pink lysosome granules (per-granule Voronoi cell colour, soft glow)."""
    mat, nt, out = _new("TMW_V4_Lysosome")
    vor = _node(nt, "ShaderNodeTexVoronoi", _coord(nt), Scale=140.0)
    col = _mix(nt, vor.outputs["Color"], PAL["lyso_amber"], PAL["lyso_pink"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _sss(bsdf, 0.30, 0.0015, (1.0, 0.50, 0.30))
    _set(bsdf, Roughness=0.25, **{"Coat Weight": 0.65, "Coat Roughness": 0.06, "Emission Strength": 0.50})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def build_phagosome_ink_mat() -> Any:
    """Ink-laden phagosome: wet blue-black carbon bead (`Coat 1.0`, faint cobalt Fresnel)."""
    mat, nt, out = _new("TMW_V4_PhagosomeInk")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set(bsdf, Roughness=0.20, **{"Base Color": PAL["ink"], "Coat Weight": 1.0, "Coat Roughness": 0.03, "Coat IOR": 1.50,
                                  "Specular IOR Level": 0.60, "Emission Color": (0.04, 0.09, 0.26, 1.0)})
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", _facing(nt, 0.30), 3.0, True), 0.22), bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def build_macrophage_mats() -> dict[str, Any]:
    """Local override set for `hero_macrophages` (same keys + animated node names as the V3 facade)."""
    return {
        "macrophage_m1_membrane": build_cytoplasm_mat("TMW_V4_MacrophageM1", PAL["cyto"], "M1_Alpha", "M1_ApopMix", 1.0),
        "macrophage_m2_membrane": build_cytoplasm_mat("TMW_V4_MacrophageM2", PAL["cyto"], "M2_Alpha", None, 1.10),
        "macrophage_patrol": build_cytoplasm_mat("TMW_V4_MacrophagePatrol", PAL["cyto_patrol"], None, None, 0.80, (0.26, 0.82), 52.0),
        "macrophage_nucleus": build_hne_nucleus_mat(),
        "macrophage_lysosome": build_lysosome_mat(),
        "macrophage_phagosome_ink": build_phagosome_ink_mat(),
    }


# ── ECM family ──────────────────────────────────────────────────────────────────────────────────
def build_collagen_bundle_mat(name: str, fade_col: RGBA, fade: float, alpha: float = 1.0, emit: float = 0.05, root: Any = None) -> Any:
    """Pale rose-ivory `#EBC3B8` collagen; `fade` blends toward the depth-plane tint (atmospheric depth)."""
    mat, nt, out = _new(name); vec = _coord(nt, root)
    ns = _node(nt, "ShaderNodeTexNoise", vec, Scale=240.0, Detail=6.0, Roughness=0.6)
    col = _mix(nt, _math(nt, "MULTIPLY", _facing(nt, 0.35), 0.55), PAL["collagen"], PAL["collagen_shade"])
    col = _mix(nt, float(fade), col, fade_col)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _sss(bsdf, 0.10, 0.0015, (1.0, 0.45, 0.35))
    _set(bsdf, Roughness=0.60, **{"Sheen Weight": 0.08, "Sheen Tint": PAL["collagen"], "Coat Weight": 0.06,
                                  "Specular IOR Level": 0.18, "Emission Strength": emit})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.22, 0.0004), bsdf.inputs["Normal"])
    if alpha < 0.99: _opacity_out(nt, bsdf.outputs["BSDF"], float(alpha), out)
    else: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_capillary_endothelium_mat(root: Any = None) -> Any:
    """Translucent capillary wall with elongated cobblestone endothelial borders + faint nuclei."""
    mat, nt, out = _new("TMW_V4_CapillaryEndothelium")
    mp = _node(nt, "ShaderNodeMapping", _coord(nt, root)); mp.inputs["Scale"].default_value = (0.35, 1.0, 1.0)
    edge = _node(nt, "ShaderNodeTexVoronoi", mp.outputs["Vector"], {"feature": "DISTANCE_TO_EDGE"}, Scale=26.0)
    cell = _node(nt, "ShaderNodeTexVoronoi", mp.outputs["Vector"], Scale=26.0)
    border, nuc = _mapr(nt, edge.outputs["Distance"], 0.0, 0.045, 1.0, 0.0), _mapr(nt, cell.outputs["Distance"], 0.0, 0.16, 1.0, 0.0)
    col = _mix(nt, _math(nt, "MULTIPLY", border, 0.7), PAL["endo"], PAL["endo_border"])
    col = _mix(nt, _math(nt, "MULTIPLY", nuc, 0.55), col, PAL["endo_nuc"])
    fac = _facing(nt, 0.40); fres = _math(nt, "POWER", fac, 1.5, True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _sss(bsdf, 0.25, 0.003, (1.0, 0.45, 0.40))
    _set(bsdf, Roughness=0.30, **{"Transmission Weight": 0.10, "Coat Weight": 0.50, "Coat Roughness": 0.08})
    nt.links.new(_math(nt, "MULTIPLY", fres, 0.35), bsdf.inputs["Emission Strength"])
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", border, 0.6, _math(nt, "MULTIPLY", nuc, 0.4)), 0.30, 0.0008), bsdf.inputs["Normal"])
    _opacity_out(nt, bsdf.outputs["BSDF"], _math(nt, "MULTIPLY_ADD", border, 0.15, _mapr(nt, fres, 0.0, 1.0, 0.22, 0.80), True), out)
    return mat


def build_rbc_mat() -> Any:
    """Biconcave erythrocyte: crimson haemoglobin SSS, lighter rim highlight, satin coat."""
    mat, nt, out = _new("TMW_V4_RBC")
    col = _mix(nt, _math(nt, "MULTIPLY", _facing(nt, 0.35), 0.6), PAL["rbc"], PAL["rbc_hi"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _sss(bsdf, 0.45, 0.004, (1.0, 0.18, 0.10))
    _set(bsdf, Roughness=0.32, **{"Coat Weight": 0.35, "Coat Roughness": 0.10, "Emission Strength": 0.05})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat


def build_particle_mat() -> Any:
    """Subtle warm-peach interstitial micro-particles (`Emission 0.30`, `alpha 0.45`, shadow bypass)."""
    mat, nt, out = _new("TMW_V4_InterstitialParticle")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set(bsdf, Roughness=0.25, **{"Base Color": PAL["particle"], "Emission Color": PAL["particle"], "Emission Strength": 0.30, "Coat Weight": 0.30})
    _opacity_out(nt, bsdf.outputs["BSDF"], 0.45, out); return mat


def build_ecm_mats(stage2_root: Any = None) -> dict[str, Any]:
    """Local override set for `tmw_env_stage2` ECM builders."""
    return {
        "collagen_near": build_collagen_bundle_mat("TMW_V4_CollagenNear", PAL["near_rose"], 0.55, 0.72, 0.02, stage2_root),
        "collagen_mid": build_collagen_bundle_mat("TMW_V4_CollagenMid", PAL["collagen_shade"], 0.45, 1.0, 0.02, stage2_root),
        "collagen_far": build_collagen_bundle_mat("TMW_V4_CollagenFar", PAL["far_rose"], 0.62, 0.85, 0.02, stage2_root),
        "fibroblast_cyto": build_cytoplasm_mat("TMW_V4_FibroblastCyto", PAL["fibro"], None, None, 0.55, (0.44, 0.86), 60.0),
        "fibroblast_nucleus": build_hne_nucleus_mat("TMW_V4_FibroblastNucleus", PAL["fibro_nuc"], 0.16),
        "capillary_endothelium": build_capillary_endothelium_mat(stage2_root),
        "rbc": build_rbc_mat(), "interstitial_particle": build_particle_mat(),
    }


__all__ = ["PAL", "srgb_hex", "build_macrophage_mats", "build_ecm_mats", "build_cytoplasm_mat", "build_hne_nucleus_mat",
           "build_lysosome_mat", "build_phagosome_ink_mat", "build_collagen_bundle_mat", "build_capillary_endothelium_mat",
           "build_rbc_mat", "build_particle_mat"]
