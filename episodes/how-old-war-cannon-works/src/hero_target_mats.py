"""hero_target_mats.py — Real 2K PBR Sailor Wardrobe, Scuffed Boots, Dark-Brown Hair, Mast Timber & Braided Shrouds (<= 260 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import cannon_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA


def _uv_vec(nt: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _fetch_2k_mat(name: str, sources: tuple[tuple[str, str], ...], scale: float, box: bool = True) -> tuple[Any, Any, Any]:
    """Build base Principled node tree from real 2K CC0 PBR maps (AmbientCG / Poly Haven)."""
    for src_kind, aid in sources:
        try:
            pbr = cc0.fetch_ambientcg_pbr(aid, res="2K-JPG") if src_kind == "acg" else cc0.fetch_polyhaven_pbr(aid, res="2k")
            mat = cc0.build_pbr_material(name, pbr, scale=scale, box_projection=box, normal_strength=0.95, roughness_mult=1.0, tint_rgba=None)
            nt = mat.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            return mat, nt, bsdf
        except Exception:  # noqa: BLE001
            continue
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    return mat, nt, bsdf


def _cloth_weave_height(nt: Any, vec: Any, freq: float) -> Any:
    """Crisp cross-woven warp + weft textile height field visible at 3.5m camera distance."""
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type = wy.wave_type = "BANDS"
    wx.bands_direction, wy.bands_direction = "X", "Z"
    wx.wave_profile = wy.wave_profile = "SIN"
    for w in (wx, wy):
        w.inputs["Scale"].default_value = freq
        w.inputs["Distortion"].default_value = 0.65
        w.inputs["Detail"].default_value = 2.0
        nt.links.new(vec, w.inputs["Vector"])
    cross = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
    slub = MV.noise(nt, vec, freq * 0.42, detail=6.0, rough=0.68).outputs["Fac"]
    return MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=cross, b_sock=slub)


def _leather_grain_height(nt: Any, vec: Any, freq: float) -> Any:
    """Natural pebbled leather hide grain + crease variation."""
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", freq
    nt.links.new(vec, vor.inputs["Vector"])
    crease = MV.noise(nt, vec, freq * 0.22, detail=7.0, rough=0.72, dist=0.35).outputs["Fac"]
    return MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=crease)


def _build_garment_pbr(
    name: str, sources: tuple[tuple[str, str], ...], dark_rgba: RGBA, light_rgba: RGBA,
    rough: float, sheen: float, sheen_tint: RGBA, pbr_scale: float, grime_amt: float, *,
    is_cloth: bool = True, weave_freq: float = 52.0, ao_dist: float = 0.070,
    bump_str: float = 0.55, spec_lvl: float = 0.05, edge_rgba: RGBA | None = None,
    soot_attr: str | None = None,
) -> bpy.types.Material:
    """Real 2K garment/leather PBR with visible weave/grain, cavity fold AO, noise-masked scuffs & optional battle soot."""
    mat, nt, bsdf = _fetch_2k_mat(name, sources, scale=pbr_scale, box=True)
    if bsdf.inputs["Metallic"].is_linked:
        nt.links.remove(bsdf.inputs["Metallic"].links[0])
    bsdf.inputs["Metallic"].default_value = 0.0

    o_vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    micro_h = _cloth_weave_height(nt, o_vec, weave_freq) if is_cloth else _leather_grain_height(nt, o_vec, weave_freq)
    macro_n = MV.noise(nt, o_vec, 7.5, detail=5.5, rough=0.64).outputs["Fac"]

    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        raw_s = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(raw_s, bw.inputs["Color"])
        luma = MV.map_range(nt, bw.outputs["Val"], 0.14, 0.86, 0.0, 1.0, "SMOOTHSTEP")
        tex_f = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=luma, b_sock=micro_h)
    else:
        tex_f = MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=micro_h, b_sock=macro_n)

    col_w = MV.mix_n(nt, "RGBA", tex_f, dark_rgba, light_rgba)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.12, 0.92, 0.34, 1.0, "SMOOTHSTEP")
    c_ao = MV.mix_n(nt, "RGBA", 1.0, dark_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=col_w, b_sock=ao_f)
    c_ao.node.blend_type = "MULTIPLY"

    if edge_rgba is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        scuff_mask = MV.map_range(nt, MV.noise(nt, o_vec, 18.0, detail=6.0, rough=0.70).outputs["Fac"], 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP")
        pt_m = MV.map_range(nt, geom.outputs["Pointiness"], 0.535, 0.625, 0.0, 0.68, "SMOOTHSTEP")
        ed = MV.math_n(nt, "MULTIPLY", pt_m, scuff_mask, clamp=True)
        c_ao = MV.mix_n(nt, "RGBA", ed, dark_rgba, edge_rgba, a_sock=c_ao)

    grime = MV.map_range(nt, MV.noise(nt, o_vec, 5.2, detail=6.0, rough=0.66).outputs["Fac"], 0.48, 0.88, 0.0, grime_amt, "SMOOTHSTEP")
    c_fin = MV.mix_n(nt, "RGBA", grime, dark_rgba, (0.024, 0.020, 0.016, 1.0), a_sock=c_ao)
    if soot_attr:
        att = nt.nodes.new("ShaderNodeAttribute")
        att.attribute_name = soot_attr
        sn = MV.map_range(nt, MV.noise(nt, o_vec, 14.0, detail=6.5, rough=0.72).outputs["Fac"], 0.24, 0.74, 0.38, 1.0, "SMOOTHSTEP")
        sm = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", att.outputs["Fac"], sn, clamp=True), v1=0.68, clamp=True)
        c_fin = MV.mix_n(nt, "RGBA", sm, dark_rgba, (0.015, 0.012, 0.011, 1.0), a_sock=c_fin)
    nt.links.new(c_fin, bc)

    r_lo, r_hi = max(0.36, rough - 0.08), min(0.97, rough + 0.07)
    if bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.map_range(nt, r_src, 0.10, 0.90, r_lo, r_hi), bsdf.inputs["Roughness"])
    else:
        nt.links.new(MV.map_range(nt, micro_h, 0.15, 0.85, r_lo, r_hi), bsdf.inputs["Roughness"])

    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, micro_h, bsdf, bump_str, 0.0014 if is_cloth else 0.0018, normal_in=prev_n)
    MV.set_bsdf(bsdf, (
        (("Specular IOR Level", "Specular"), spec_lvl), (("Sheen Weight",), sheen),
        (("Sheen Roughness",), 0.82), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_boot_sole_welt() -> bpy.types.Material:
    """Stacked dark rawhide block heel & stitched leather sole welt with horizontal leather-lift striations."""
    mat, nt, bsdf = _fetch_2k_mat("Mat_Boot_SoleWelt", (("acg", "Leather034D"), ("ph", "brown_planks_03")), scale=7.0, box=True)
    if bsdf.inputs["Metallic"].is_linked:
        nt.links.remove(bsdf.inputs["Metallic"].links[0])
    bsdf.inputs["Metallic"].default_value = 0.0
    o_vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Z", "SAW"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 46.0, 1.2
    nt.links.new(o_vec, wv.inputs["Vector"])
    grain = MV.noise(nt, o_vec, 28.0, detail=7.0, rough=0.72).outputs["Fac"]
    fac = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=wv.outputs["Fac"], b_sock=grain)
    nt.links.new(MV.mix_n(nt, "RGBA", fac, (0.015, 0.010, 0.007, 1.0), (0.088, 0.054, 0.028, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, 0.58, 0.84), bsdf.inputs["Roughness"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, fac, bsdf, 0.62, 0.0018, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_sailor_hair() -> bpy.types.Material:
    """Natural dark chestnut-brown 3D hair strand shader with lengthwise fiber streaks & anisotropic sheen."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sailor_DarkBrown_Hair", principled=True)
    uvec = _uv_vec(nt, (18.0, 2.5, 1.0))
    strands = MV.noise(nt, uvec, 6.5, detail=7.0, rough=0.62, dist=0.25).outputs["Fac"]
    fine = MV.noise(nt, _uv_vec(nt, (44.0, 4.0, 1.0)), 8.0, detail=5.0, rough=0.58).outputs["Fac"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_uv_vec(nt, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    root_dark = MV.map_range(nt, sep.outputs["Y"], 0.0, 0.35, 0.48, 1.0, "SMOOTHSTEP")
    c_base = MV.mix_n(nt, "RGBA", strands, (0.018, 0.009, 0.004, 1.0), (0.068, 0.036, 0.017, 1.0))
    c_hi = MV.mix_n(nt, "RGBA", MV.map_range(nt, fine, 0.60, 0.92, 0.0, 0.45, "SMOOTHSTEP"),
                    (0.018, 0.009, 0.004, 1.0), (0.105, 0.058, 0.028, 1.0), a_sock=c_base)
    c_rt = MV.mix_n(nt, "RGBA", 1.0, (0.012, 0.006, 0.003, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=c_hi, b_sock=root_dark)
    c_rt.node.blend_type = "MULTIPLY"
    nt.links.new(c_rt, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, fine, 0.15, 0.85, 0.42, 0.62), bsdf.inputs["Roughness"])
    MV.add_bump(nt, fine, bsdf, 0.38, 0.0009)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Anisotropic",), 0.62), (("Specular IOR Level", "Specular"), 0.28),
        (("Specular Tint",), (0.42, 0.28, 0.16, 1.0)), (("Sheen Weight",), 0.14),
        (("Sheen Tint",), (0.14, 0.08, 0.04, 1.0)), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_target_mast_wood() -> bpy.types.Material:
    """Real 2K weathered sunlit timber PBR for enemy warship mast & yardarm (UV-mapped, zero flat black)."""
    mat, nt, bsdf = _fetch_2k_mat("Mat_Target_Mast_Timber", (("ph", "brown_planks_03"), ("acg", "Wood089"), ("ph", "oak_wood_planks")), scale=1.0, box=False)
    if bsdf.inputs["Metallic"].is_linked:
        nt.links.remove(bsdf.inputs["Metallic"].links[0])
    bsdf.inputs["Metallic"].default_value = 0.0
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        tinted = MV.mix_n(nt, "RGBA", 1.0, (0.20, 0.13, 0.075, 1.0), (0.56, 0.40, 0.24, 1.0), a_sock=src)
        tinted.node.blend_type = "MULTIPLY"
        nt.links.new(tinted, bc)
    else:
        grain = MV.noise(nt, _uv_vec(nt, (6.0, 1.2, 1.0)), 8.0, detail=7.0, rough=0.68).outputs["Fac"]
        nt.links.new(MV.mix_n(nt, "RGBA", grain, (0.11, 0.07, 0.038, 1.0), (0.28, 0.19, 0.105, 1.0)), bc)
    if bsdf.inputs["Roughness"].is_linked:
        rs = bsdf.inputs["Roughness"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(MV.map_range(nt, rs, 0.10, 0.90, 0.50, 0.78), bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.64
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.26), (("Specular Tint",), (0.24, 0.18, 0.12, 1.0))))
    return mat


def _build_target_shroud_rope() -> bpy.types.Material:
    """Real 2K braided hemp maritime shroud rope (UV-mapped along rope length + diagonal twist bump)."""
    mat, nt, bsdf = _fetch_2k_mat("Mat_Target_Shroud_Rope", (("acg", "Rope001"), ("acg", "Rope002"), ("ph", "hessian_230")), scale=1.0, box=False)
    if bsdf.inputs["Metallic"].is_linked:
        nt.links.remove(bsdf.inputs["Metallic"].links[0])
    bsdf.inputs["Metallic"].default_value = 0.0
    uvec = _uv_vec(nt, (1.0, 1.0, 1.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "DIAGONAL", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 9.0, 0.4
    nt.links.new(uvec, wv.inputs["Vector"])
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        tinted = MV.mix_n(nt, "RGBA", 1.0, (0.24, 0.18, 0.11, 1.0), (0.58, 0.45, 0.28, 1.0), a_sock=src)
        tinted.node.blend_type = "MULTIPLY"
        nt.links.new(tinted, bc)
    else:
        nt.links.new(MV.mix_n(nt, "RGBA", wv.outputs["Fac"], (0.14, 0.10, 0.055, 1.0), (0.34, 0.26, 0.15, 1.0)), bc)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.55, 0.0022, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.86), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.34), (("Sheen Tint",), (0.26, 0.20, 0.13, 1.0))))
    return mat


def build_target_wardrobe_and_rigging_mats() -> dict[str, Any]:
    """Return all V2.8 sailor wardrobe, warm worn #C8B692 leather belts, boots, hair, mast timber & braided shroud PBRs."""
    return {
        "redcoat_wool": _build_garment_pbr(
            "Mat_Redcoat_Wool", (("acg", "Fabric031"), ("ph", "hessian_230"), ("ph", "fabric_pattern_07")),
            (0.125, 0.010, 0.008, 1.0), (0.295, 0.026, 0.017, 1.0), 0.90, 0.48, (0.24, 0.036, 0.026, 1.0),
            pbr_scale=6.5, grime_amt=0.38, is_cloth=True, weave_freq=58.0, ao_dist=0.075, bump_str=0.62, spec_lvl=0.04,
            soot_attr="CoatSoot",
        ),
        "redcoat_breeches": _build_garment_pbr(
            "Mat_Redcoat_Breeches", (("ph", "hessian_230"), ("acg", "Fabric031"), ("ph", "rough_linen")),
            (0.31, 0.24, 0.155, 1.0), (0.50, 0.41, 0.28, 1.0), 0.89, 0.40, (0.44, 0.36, 0.24, 1.0),
            pbr_scale=7.0, grime_amt=0.28, is_cloth=True, weave_freq=64.0, ao_dist=0.075, bump_str=0.58, spec_lvl=0.05,
        ),
        "white_wool": _build_garment_pbr(
            "Mat_Redcoat_BuffLeather", (("acg", "Leather034D"), ("ph", "hessian_230")),
            (0.30, 0.23, 0.135, 1.0), (0.54, 0.44, 0.27, 1.0), 0.78, 0.04, (0.42, 0.34, 0.21, 1.0),
            pbr_scale=6.5, grime_amt=0.36, is_cloth=False, weave_freq=44.0, ao_dist=0.050, bump_str=0.44, spec_lvl=0.10,
            edge_rgba=(0.18, 0.13, 0.072, 1.0),
        ),
        "leather_gear": _build_garment_pbr(
            "Mat_Leather_Gear", (("acg", "Leather034D"), ("ph", "hessian_230")),
            (0.018, 0.010, 0.006, 1.0), (0.068, 0.036, 0.018, 1.0), 0.48, 0.05, (0.08, 0.048, 0.025, 1.0),
            pbr_scale=5.5, grime_amt=0.32, is_cloth=False, weave_freq=36.0, ao_dist=0.050, bump_str=0.58, spec_lvl=0.26,
            edge_rgba=(0.145, 0.082, 0.042, 1.0),
        ),
        "boot_sole_welt": _build_boot_sole_welt(),
        "sailor_hair": _build_sailor_hair(),
        "target_mast_wood": _build_target_mast_wood(),
        "target_shroud_rope": _build_target_shroud_rope(),
    }
