"""
mat_ink_laser.py — V2 Carbon-Black Ink, Precision Pen Hardware, Multi-Layer Picosecond Laser & Backdrops
Episode: `tattoo-macrophage-war` (Mode B Clinical Medical + Backlit Biological Macro, Blender 5.3)
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_skin_cells import (  # noqa: E402
    _bind, _bump, _map_range, _math, _mix_rgba, _new_mat, _obj_coord,
    _root, _set_bsdf, _val_node, _wrap_shadow_bypass, cc0_assets, ASSET_IDS, PALETTE as P,
)

# Beat 1 teal cyclorama radial falloff (sRGB #2a8aa0 centre -> #164f5c edge, linear values).
BACKDROP_CENTER_LIN = (0.0232, 0.2541, 0.3515, 1.0)
BACKDROP_EDGE_LIN = (0.0080, 0.0782, 0.1070, 1.0)
BACKDROP_HOTSPOT = (0.0, 0.0, 0.30)  # local stage1 XZ centre of the radial pool (behind the slab)


def _add_optical_emit(nt: Any, col_sock: Any, str_sock: Any, out_node: Any) -> None:
    em, tr, add = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    if isinstance(col_sock, tuple): em.inputs["Color"].default_value = col_sock
    else: nt.links.new(col_sock, em.inputs["Color"])
    _bind(nt, em.inputs["Strength"], str_sock)
    nt.links.new(tr.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    _wrap_shadow_bypass(nt, add.outputs["Shader"], out_node)


def build_tattoo_ink_boulder_mat(ink_root: Any = None) -> Any:
    """Blue-black carbon pigment agglomerate (`Coat 1.0` wet, micro-pitted Voronoi, `<= 0.10` blue rim)."""
    mat, nt, out = _new_mat("TMW_TattooInkBoulder"); vec = _obj_coord(nt, ink_root)
    vor1, vor2 = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
    vor1.inputs["Scale"].default_value, vor2.feature, vor2.inputs["Scale"].default_value = 46.0, "DISTANCE_TO_EDGE", 110.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    nt.links.new(vec, vor1.inputs["Vector"]); nt.links.new(vec, vor2.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, vor1.outputs["Distance"], (0.006, 0.007, 0.011, 1.0), P["ink"]), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, vor1.outputs["Distance"], 0.1, 0.85, 0.14, 0.22), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, _math(nt, "MULTIPLY_ADD", vor2.outputs["Distance"], 0.42, vor1.outputs["Distance"]), 0.52, 0.0012), bsdf.inputs["Normal"])
    bsdf.inputs["Emission Color"].default_value = (0.03, 0.08, 0.26, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 3.4, True), 0.10), bsdf.inputs["Emission Strength"])
    _set_bsdf(bsdf, **{"Coat Weight": 1.0, "Coat Roughness": 0.03, "Coat IOR": 1.50, "Specular IOR Level": 0.56})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_tattoo_ink_surface_mat(skin_root: Any = None) -> Any:
    """Matte jet-indigo dried pigment on outer epidermis."""
    mat, nt, out = _new_mat("TMW_TattooInkSurface")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 75.0, 6.0
    nt.links.new(_obj_coord(nt, skin_root), ns.inputs["Vector"]); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(_mix_rgba(nt, ns.outputs["Fac"], (0.006, 0.007, 0.011, 1.0), P["ink"]), bsdf.inputs["Base Color"])
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.62, 0.74), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.18, 0.0005), bsdf.inputs["Normal"])
    _set_bsdf(bsdf, **{"Specular IOR Level": 0.30, "Coat Weight": 0.04})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_needle_steel_mat(needle_root: Any = None) -> Any:
    """Polished surgical stainless steel (`Metallic 0.98, Rough 0.12, Anisotropic 0.55`)."""
    mat, nt, out = _new_mat("TMW_NeedleSteel")
    mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (24.0, 24.0, 140.0), 4.0, 5.0
    nt.links.new(_obj_coord(nt, needle_root), mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.86, 0.89, 0.93, 1.0), "Metallic": 0.98, "Anisotropic": 0.55,
                       "Anisotropic Rotation": 0.25, "Coat Weight": 0.14, "Coat Roughness": 0.05})
    nt.links.new(_map_range(nt, ns.outputs["Fac"], 0.2, 0.8, 0.10, 0.15), bsdf.inputs["Roughness"])
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.04, 0.0002), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_tattoo_grip_metal_mat(grip_root: Any = None) -> Any:
    """Machined brushed slate-steel with Poly Haven `metal_plate` PBR grain + fallback."""
    try:
        maps = cc0_assets.fetch_polyhaven_pbr(ASSET_IDS["pbr_metal_grip"], res="2k")
        mat = cc0_assets.build_pbr_material(
            "TMW_TattooGripMetal", maps, scale=3.6, box_projection=True, box_blend=0.25,
            normal_strength=0.40, roughness_mult=0.65, tint_rgba=(0.36, 0.40, 0.46, 1.0), coord_object=grip_root,
        )
        nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for sock_name, mode in (("Metallic", "MAX"), ("Roughness", "MAP")):
                inp = bsdf.inputs[sock_name]
                if inp.is_linked:
                    src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
                    nt.links.new(_math(nt, "MAXIMUM", src, 0.92, True) if mode == "MAX" else _map_range(nt, src, 0.0, 1.0, 0.18, 0.32), inp)
                else: inp.default_value = 0.92 if mode == "MAX" else 0.24
            _set_bsdf(bsdf, Anisotropic=0.48, **{"Anisotropic Rotation": 0.25, "Coat Weight": 0.10, "Coat Roughness": 0.12})
        return mat
    except Exception:
        mat, nt, out = _new_mat("TMW_TattooGripMetal")
        mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
        mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (18.0, 18.0, 90.0), 5.0, 6.0
        nt.links.new(_obj_coord(nt, grip_root), mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf(bsdf, **{"Base Color": (0.34, 0.38, 0.44, 1.0), "Metallic": 0.92, "Roughness": 0.24,
                           "Anisotropic": 0.48, "Anisotropic Rotation": 0.25, "Coat Weight": 0.10})
        nt.links.new(_bump(nt, ns.outputs["Fac"], 0.09, 0.0004), bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat


def build_laser_nozzle_body_mat(nozzle_root: Any = None) -> Any:
    """Clinical titanium-silver & brushed steel medical laser handpiece."""
    mat, nt, out = _new_mat("TMW_LaserNozzleBody")
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 44.0, 5.0
    nt.links.new(_obj_coord(nt, nozzle_root), ns.inputs["Vector"]); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.72, 0.76, 0.82, 1.0), "Metallic": 0.55, "Roughness": 0.22,
                       "Anisotropic": 0.35, "Coat Weight": 0.55, "Coat Roughness": 0.08})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.05, 0.0003), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_laser_beam_1064_mat(laser_root: Any = None) -> Any:
    """Pure smooth Fresnel-feathered blazing ruby-crimson `1064 nm` optical beam (`Laser_Strength`, zero stripes)."""
    del laser_root
    mat, nt, out = _new_mat("TMW_LaserBeam1064"); v_str = _val_node(nt, "Laser_Strength", 0.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.46
    inv_f = _math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True)
    feather = _math(nt, "POWER", inv_f, 1.9, True)
    col = _mix_rgba(nt, inv_f, (1.0, 0.04, 0.01, 1.0), (1.0, 0.18, 0.03, 1.0))
    _add_optical_emit(nt, col, _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", v_str, 0.0), feather), out)
    return mat


def build_shockwave_ring_mat(shock_root: Any = None) -> Any:
    """Warm-orange photoacoustic flash ring cooling to ash grey as `Shock_Strength` decays (shadow bypass)."""
    mat, nt, out = _new_mat("TMW_ShockwaveRing"); v_str = _val_node(nt, "Shock_Strength", 0.0)
    lw, ns = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeTexNoise")
    lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value = 0.40, 28.0
    nt.links.new(_obj_coord(nt, shock_root), ns.inputs["Vector"])
    hot = _mix_rgba(nt, lw.outputs["Facing"], P["flash_orange"], P["laser_ruby"])
    col = _mix_rgba(nt, _map_range(nt, _math(nt, "MAXIMUM", v_str, 0.0), 0.15, 1.0, 1.0, 0.0), hot, P["ash_grey"])  # cools to grey
    rim = _math(nt, "MULTIPLY", _math(nt, "POWER", lw.outputs["Facing"], 1.35, True), _map_range(nt, ns.outputs["Fac"], 0.1, 0.9, 0.72, 1.0), True)
    _add_optical_emit(nt, col, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", v_str, 0.0), 1.2), rim), out)
    return mat


def build_pen_gold_accent_mat(grip_root: Any = None) -> Any:
    """Anodized champagne-gold CNC collar (`Metallic 1.0, Rough 0.16, Anisotropic 0.50`)."""
    mat, nt, out = _new_mat("TMW_PenGoldAccent")
    mp, ns = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexNoise")
    mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (16.0, 16.0, 120.0), 6.0, 4.0
    nt.links.new(_obj_coord(nt, grip_root), mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, **{"Base Color": (0.92, 0.72, 0.34, 1.0), "Metallic": 1.0, "Roughness": 0.16,
                       "Anisotropic": 0.50, "Anisotropic Rotation": 0.25, "Coat Weight": 0.14, "Coat Roughness": 0.06})
    nt.links.new(_bump(nt, ns.outputs["Fac"], 0.035, 0.0002), bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_pen_cartridge_clear_mat() -> Any:
    """Crystal-clear medical polycarbonate nozzle (`Transparent` center + glossy `IOR 1.49` Fresnel edges + shadow bypass)."""
    mat, nt, out = _new_mat("TMW_PenCartridgeClear")
    fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.49
    tr, gl, mix = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeMixShader")
    _set_bsdf(gl, Roughness=0.04, IOR=1.49, **{"Base Color": (0.94, 0.97, 1.0, 1.0), "Coat Weight": 0.90, "Coat Roughness": 0.03})
    nt.links.new(_map_range(nt, fr.outputs["Fac"], 0.0, 1.0, 0.05, 0.88), mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1]); nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out)
    return mat


def build_laser_core_white_mat() -> Any:
    """Razor-thin white-hot optical plasma core (`v_str * 1.4`, Fresnel-feathered, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_LaserCoreWhite"); v_str = _val_node(nt, "Laser_Strength", 0.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    feather = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 1.6, True)
    _add_optical_emit(nt, (1.0, 0.94, 0.86, 1.0), _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", v_str, 0.0), 1.4), feather), out)
    return mat


def build_laser_halo_ruby_mat() -> Any:
    """Wide soft atmospheric ruby glow halo (`v_str * 0.45`, `(1 - Facing)^3.0` edge taper, shadow bypass)."""
    mat, nt, out = _new_mat("TMW_LaserHaloRuby"); v_str = _val_node(nt, "Laser_Strength", 0.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.50
    halo_op = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 3.0, True)
    _add_optical_emit(nt, (1.0, 0.02, 0.01, 1.0), _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", v_str, 0.0), 0.45), halo_op), out)
    return mat


def build_laser_status_cyan_mat() -> Any:
    """Glowing clinical cyan LED status ring `(0.05, 0.88, 1.0)`, `Emission 5.5`."""
    mat, nt, out = _new_mat("TMW_LaserStatusCyan"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bsdf, Roughness=0.12, **{"Base Color": (0.04, 0.72, 0.88, 1.0), "Emission Color": (0.05, 0.88, 1.0, 1.0),
                                       "Emission Strength": 5.5, "Coat Weight": 0.80, "Coat Roughness": 0.04})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_laser_caustic_spot_mat() -> Any:
    """Ruby-gold radial entry caustic spot on Stage 2 skin roof (`Laser_Strength`, `Generated` radial falloff)."""
    mat, nt, out = _new_mat("TMW_LaserCausticSpot"); v_str = _val_node(nt, "Laser_Strength", 0.0)
    tc, sep, comb = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "DISTANCE"; vm.inputs[1].default_value = (0.5, 0.5, 0.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], vm.inputs[0])
    spot = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _map_range(nt, vm.outputs["Value"], 0.0, 0.48, 0.0, 1.0), True), 2.2, True)
    col = _mix_rgba(nt, spot, (1.0, 0.04, 0.01, 1.0), (1.0, 0.74, 0.24, 1.0))
    _add_optical_emit(nt, col, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MAXIMUM", v_str, 0.0), 1.25), spot), out)
    return mat


def build_studio_backdrop_mat(stage1_root: Any = None) -> Any:
    """Mode-A teal cyclorama with radial falloff `#2a8aa0 -> #164f5c` (soft vignette) vs warm skin."""
    mat, nt, out = _new_mat("TMW_StudioBackdrop")
    flat = nt.nodes.new("ShaderNodeVectorMath"); flat.operation = "MULTIPLY"; flat.inputs[1].default_value = (1.0, 0.0, 1.0)
    nt.links.new(_obj_coord(nt, stage1_root), flat.inputs[0])
    dist = nt.nodes.new("ShaderNodeVectorMath"); dist.operation = "DISTANCE"; dist.inputs[1].default_value = BACKDROP_HOTSPOT
    nt.links.new(flat.outputs["Vector"], dist.inputs[0])  # radial XZ falloff + soft vignette roll-off
    col = _mix_rgba(nt, _map_range(nt, dist.outputs["Value"], 0.12, 1.25, 0.0, 1.0), BACKDROP_CENTER_LIN, BACKDROP_EDGE_LIN)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    _set_bsdf(bsdf, Roughness=0.88, **{"Specular IOR Level": 0.16, "Emission Strength": 0.06})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


CAVERN_DEEP_ROSE = (0.3916, 0.0648, 0.0976, 1.0)   # sRGB #A84858 — far / low interstitium
CAVERN_MID_ROSE = (0.6584, 0.1812, 0.2086, 1.0)    # sRGB #D4767E — mid dermis
CAVERN_NEAR_PEACH = (0.8879, 0.4793, 0.3515, 1.0)  # sRGB #F2B8A0 — near / papillary glow under epidermis


def build_dermal_cavern_bg_mat(stage2_root: Any = None) -> Any:
    """V4 atlas interstitium: rose depth gradient (deep rose far/low -> peach near/top), soft out-of-focus
    cell lobules (smooth Voronoi) + wavy far collagen haze (distorted Z-bands), emission-anchored exposure."""
    mat, nt, out = _new_mat("TMW_DermalCavernBG"); vec = _obj_coord(nt, stage2_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    depth = _map_range(nt, sep.outputs["Y"], 0.48, 0.84, 0.0, 1.0)   # dome centre is farthest from camera
    high = _map_range(nt, sep.outputs["Z"], -0.35, 0.62, 0.0, 1.0)   # warmer light filtering down from epidermis
    lob = nt.nodes.new("ShaderNodeTexVoronoi"); lob.feature, lob.inputs["Scale"].default_value = "SMOOTH_F1", 5.5
    if "Smoothness" in lob.inputs: lob.inputs["Smoothness"].default_value = 1.0
    haze = nt.nodes.new("ShaderNodeTexWave"); haze.bands_direction = "Z"
    for k, v in (("Scale", 4.2), ("Distortion", 5.5), ("Detail", 2.0)): haze.inputs[k].default_value = v
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 3.2, 3.0
    for tex in (lob, haze, ns): nt.links.new(vec, tex.inputs["Vector"])
    col = _mix_rgba(nt, _math(nt, "MULTIPLY", depth, 0.85), CAVERN_NEAR_PEACH, CAVERN_MID_ROSE)
    col = _mix_rgba(nt, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", depth, _math(nt, "SUBTRACT", 1.0, high, True)), 0.75, True), col, CAVERN_DEEP_ROSE)
    col = _mix_rgba(nt, _math(nt, "MULTIPLY", _math(nt, "POWER", high, 2.0, True), 0.40), col, CAVERN_NEAR_PEACH)
    lum = _math(nt, "ADD", _map_range(nt, lob.outputs["Distance"], 0.05, 0.55, 0.16, 0.0), _map_range(nt, haze.outputs["Fac"], 0.60, 0.98, 0.0, 0.05))
    lum = _math(nt, "ADD", _math(nt, "ADD", lum, 0.80), _map_range(nt, ns.outputs["Fac"], 0.3, 0.7, -0.05, 0.05))
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; nt.links.new(col, sc.inputs[0]); nt.links.new(lum, sc.inputs["Scale"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(sc.outputs["Vector"], bsdf.inputs["Base Color"]); nt.links.new(sc.outputs["Vector"], bsdf.inputs["Emission Color"])
    _set_bsdf(bsdf, Roughness=0.74, **{"Emission Strength": 0.12, "Specular IOR Level": 0.20})
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_ink_laser_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble all 15 ink, needle, pen hardware, multi-layer laser, shockwave & backdrop materials."""
    s1_r = _root(local_roots, "stage1_root", "stage1", "skin", "skin_root")
    s2_r = _root(local_roots, "stage2_root", "stage2", "cavern_root")
    grip_r = _root(local_roots, "grip", "grip_root", "needle_root", "stage1_root")
    return {
        "tattoo_ink_boulder": build_tattoo_ink_boulder_mat(_root(local_roots, "ink", "ink_root", "boulder_root", "stage2_root")),
        "tattoo_ink_surface": build_tattoo_ink_surface_mat(s1_r),
        "needle_steel": build_needle_steel_mat(_root(local_roots, "needle", "needle_root", "stage1_root")),
        "tattoo_grip_metal": build_tattoo_grip_metal_mat(grip_r),
        "laser_nozzle_body": build_laser_nozzle_body_mat(_root(local_roots, "laser", "laser_root", "nozzle_root", "stage2_root")),
        "laser_beam_1064": build_laser_beam_1064_mat(_root(local_roots, "laser", "laser_root", "stage2_root")),
        "shockwave_ring": build_shockwave_ring_mat(_root(local_roots, "shock", "shock_root", "ink_root", "stage2_root")),
        "studio_backdrop": build_studio_backdrop_mat(s1_r), "dermal_cavern_bg": build_dermal_cavern_bg_mat(s2_r),
        "pen_gold_accent": build_pen_gold_accent_mat(grip_r), "pen_cartridge_clear": build_pen_cartridge_clear_mat(),
        "laser_core_white": build_laser_core_white_mat(), "laser_halo_ruby": build_laser_halo_ruby_mat(),
        "laser_status_cyan": build_laser_status_cyan_mat(), "laser_caustic_spot": build_laser_caustic_spot_mat(),
    }
