"""era_materials.py — Real 2K PBR & AgX Armor/Ordnance Materials for S2-24 V2.4 (Blender 5.3, <= 350 lines)."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import era_mat_vfx as MV

RGBA, VEC3 = MV.RGBA, MV.VEC3
DARK_SPEC: RGBA = (0.16, 0.18, 0.20, 1.0)
DARK_SHEEN: RGBA = (0.04, 0.05, 0.06, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}

def _new_pbr_base(name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True, norm_str: float = 0.65, tint: RGBA | None = None, coord_obj: Any = None) -> tuple[bpy.types.Material, Any, Any, Any]:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0: bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj)
    nt = mat.node_tree
    return mat, nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")

def _remap_bsdf_roughness(nt: Any, bsdf: Any, rough_rng: tuple[float, float], vec_sock: Any) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src_sock = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src_sock, 0.14, 0.86, rough_rng[0], rough_rng[1]), inp)
    else:
        nt.links.new(MV.map_range(nt, MV.noise(nt, vec_sock, 24.0, detail=6.0).outputs["Fac"], 0.20, 0.80, rough_rng[0], rough_rng[1]), inp)

def _remap_bsdf_metallic(nt: Any, bsdf: Any, metallic_val: float) -> None:
    inp = bsdf.inputs["Metallic"]
    if inp.is_linked:
        src_sock = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        if metallic_val > 0.25: nt.links.new(MV.map_range(nt, src_sock, 0.0, 1.0, max(0.0, metallic_val - 0.10), metallic_val), inp)
        else: inp.default_value = float(metallic_val)
    else:
        inp.default_value = float(metallic_val)


def _enhance_color_chain(
    nt: Any, bsdf: Any, vec_sock: Any, raw_vec: Any, tint: RGBA, edge_rgba: RGBA, *,
    desaturate: bool = True, edge_wear: float = 0.26, grime_crevice: bool = True,
    oil_streaks: bool = False, ao_dist: float = 0.045, macro_scale: float = 1.0,
    pbr_contrast: tuple[float, float] = (0.68, 1.08), dust_coat: float = 0.0,
) -> None:
    """PBR albedo contrast -> linear tint -> local AO cavity -> macro grime/dust/oil -> noise-masked edge wear."""
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if desaturate:
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.0, 1.0
            nt.links.new(src, hs.inputs["Color"])
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(hs.outputs["Color"], bw.inputs["Color"])
            src = MV.map_range(nt, bw.outputs["Val"], 0.16, 0.86, pbr_contrast[0], pbr_contrast[1])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(src, mx.inputs[6])
        col = mx.outputs[2]
    else:
        col = None

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, float(ao_dist)
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (tint[0] * 0.28, tint[1] * 0.28, tint[2] * 0.27, 1.0)
    col = MV.mix_n(nt, "RGBA", ao_f, dark_c, tint, b_sock=col)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, raw_vec, 42.0 * macro_scale, detail=6.5, rough=0.68).outputs["Fac"]
    if grime_crevice:
        gr_lo = MV.noise(nt, raw_vec, 2.8 * macro_scale, detail=6.0, rough=0.68).outputs["Fac"]
        gr_hi = MV.noise(nt, raw_vec, 14.0 * macro_scale, detail=5.5, rough=0.66).outputs["Fac"]
        gr = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=gr_lo, b_sock=gr_hi), 0.30, 0.76, 0.0, 0.36, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", gr, tint, (tint[0] * 0.48, tint[1] * 0.46, tint[2] * 0.40, 1.0), a_sock=col)
    if dust_coat > 1e-3:
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
        up_m = MV.map_range(nt, sep_n.outputs["Z"], 0.15, 0.85, 0.15, 1.0, "SMOOTHSTEP")
        d_n = MV.map_range(nt, MV.noise(nt, raw_vec, 1.8 * macro_scale, detail=6.0, rough=0.68).outputs["Fac"], 0.34, 0.78, 0.0, dust_coat, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", up_m, d_n, clamp=True), tint, (0.34, 0.27, 0.175, 1.0), a_sock=col)
    if oil_streaks:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.4 * macro_scale, 3.4 * macro_scale, 0.48 * macro_scale)
        nt.links.new(raw_vec, mp.inputs["Vector"])
        st_n = MV.noise(nt, mp.outputs["Vector"], 2.2, detail=6.0, rough=0.70, dist=0.40).outputs["Fac"]
        st_f = MV.map_range(nt, st_n, 0.54, 0.80, 0.0, 0.48, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", st_f, tint, (tint[0] * 0.30, tint[1] * 0.27, tint[2] * 0.22, 1.0), a_sock=col)
    if edge_wear > 1e-3:
        wear = MV.math_n(
            nt, "MULTIPLY",
            MV.map_range(nt, geom.outputs["Pointiness"], 0.535, 0.620, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.42, 0.82, 0.0, edge_wear, "SMOOTHSTEP"), clamp=True,
        )
        col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    nt.links.new(col, inp)


def _build_armor_metal(
    name: str, root: Any, scale: float, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float], metallic: float,
    norm_str: float, aniso: float, *, desaturate: bool = True, cast_pitting: bool = False,
    oil_streaks: bool = False, edge_wear: float = 0.26, spec_lvl: float = 0.35, spec_tint: RGBA = DARK_SPEC,
    pulse_node: str | None = None, ao_dist: float = 0.045, macro_scale: float = 1.0,
    pbr_contrast: tuple[float, float] = (0.68, 1.08), dust_coat: float = 0.0, grime_crevice: bool = True,
) -> bpy.types.Material:
    """2K PBR weathered military steel/painted armor via `cc0.build_pbr_material` + AO grime/edge/oil/pitting."""
    maps = _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec)
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=root)
    vec = MV.obj_vec(nt, root, (scale, scale, scale))
    raw_vec = MV.obj_vec(nt, root)
    _enhance_color_chain(
        nt, bsdf, vec, raw_vec, tint, edge_rgba, desaturate=desaturate, edge_wear=edge_wear, grime_crevice=grime_crevice,
        oil_streaks=oil_streaks, ao_dist=ao_dist, macro_scale=macro_scale, pbr_contrast=pbr_contrast, dust_coat=dust_coat,
    )
    _remap_bsdf_roughness(nt, bsdf, rough_rng, raw_vec)
    _remap_bsdf_metallic(nt, bsdf, metallic)
    if cast_pitting:
        pit_a = MV.noise(nt, raw_vec, 22.0 * macro_scale, detail=7.0, rough=0.68).outputs["Fac"]
        pit_b = MV.noise(nt, raw_vec, 85.0 * macro_scale, detail=5.5, rough=0.72).outputs["Fac"]
        pit = MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=pit_a, b_sock=pit_b)
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, pit, bsdf, 0.44, 0.0018, normal_in=prev_n)
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.80), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    if pulse_node is not None:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.28
        rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.8, clamp=True)
        bsdf.inputs["Emission Color"].default_value = MV.AMBER_GOLD
        nt.links.new(MV.math_n(nt, "MULTIPLY", rim, MV.val_node(nt, pulse_node, 0.0)), bsdf.inputs["Emission Strength"])
    return mat


def _build_cnc_cutaway_steel(
    name: str, root: Any, tint: RGBA, rough_rng: tuple[float, float],
    heat_node: str | None = None, heat_default: float = 0.0, *,
    mill_bump: float = 0.14, bore_glow: bool = False, scorched_blast: bool = False,
) -> bpy.types.Material:
    """Machined CNC steel cutaway bevel / glowing molten bore wall / scorched flyer-plate blast face."""
    maps = _fetch_pbr("ambientcg", "Metal032", ("ambientcg", "Metal049A"))
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=4.2, box=True, norm_str=0.38, coord_obj=root)
    vec, raw_vec = MV.obj_vec(nt, root, (4.2, 4.2, 4.2)), MV.obj_vec(nt, root)
    _enhance_color_chain(nt, bsdf, vec, raw_vec, tint, (0.36, 0.38, 0.42, 1.0), desaturate=True, edge_wear=0.20, macro_scale=2.5)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec)
    _remap_bsdf_metallic(nt, bsdf, 0.42 if scorched_blast else 0.90)
    mill = MV.noise(nt, MV.obj_vec(nt, root, (24.0, 220.0, 220.0)), 3.2, detail=5.0, rough=0.48).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, mill, bsdf, mill_bump, 0.00032, normal_in=prev_n)
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.50),
        (("Specular Tint",), (0.68, 0.72, 0.78, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    if heat_node is not None:
        val = MV.val_node(nt, heat_node, heat_default)
        if bore_glow:
            slag = MV.domain_warped_noise(nt, vec, 6.5, 0.06, 22.0, detail=6.5, rough=0.66, dist=1.25)
            edge_h = MV.map_range(nt, slag, 0.20, 0.80, 0.55, 1.55, "SMOOTHSTEP")
            em_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, slag, 0.35, 0.82, 0.0, 1.0, "SMOOTHSTEP"), MV.AMBER_DEEP, MV.AMBER_GOLD)
            nt.links.new(em_c, bsdf.inputs["Emission Color"])
        elif scorched_blast:
            sc = MV.domain_warped_noise(nt, vec, 5.0, 0.07, 16.0, detail=6.0, rough=0.68, dist=1.15)
            edge_h = MV.map_range(nt, sc, 0.36, 0.84, 0.12, 0.95, "SMOOTHSTEP")
            bsdf.inputs["Emission Color"].default_value = MV.AMBER_DEEP
        else:
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            edge_h = MV.map_range(nt, geom.outputs["Pointiness"], 0.515, 0.64, 0.25, 1.0, "SMOOTHSTEP")
            bsdf.inputs["Emission Color"].default_value = MV.AMBER_GOLD
        nt.links.new(MV.math_n(nt, "MULTIPLY", edge_h, val), bsdf.inputs["Emission Strength"])
    return mat


def _build_optics_glass() -> bpy.types.Material:
    mat, _, bsdf, _ = MV.new_mat("Mat_ERA_Tank_OpticsGlass", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.008, 0.011, 0.013, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.16), (("Specular IOR Level", "Specular"), 0.32), (("Specular Tint",), (0.14, 0.22, 0.24, 1.0)), (("Coat Weight", "Clearcoat"), 0.15), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    return mat


def _build_explosive_filler(root: Any) -> bpy.types.Material:
    """Granular cast Comp-B/RDX explosive sheet + vibrant glowing golden-orange core layer in Beat 2B (`f=780`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_ERA_Explosive_Filler", principled=True)
    vec, raw_v = MV.obj_vec(nt, root, (1.4, 1.4, 1.4)), MV.obj_vec(nt, root)
    n_lo, n_hi = MV.noise(nt, vec, 55.0, detail=8.0, rough=0.74).outputs["Fac"], MV.noise(nt, vec, 195.0, detail=7.5, rough=0.72).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 210.0; nt.links.new(vec, vn.inputs["Vector"])
    grain = MV.mix_n(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=n_lo, b_sock=n_hi), b_sock=vn.outputs["Distance"])
    speck = MV.map_range(nt, MV.noise(nt, vec, 360.0, detail=6.0, rough=0.75).outputs["Fac"], 0.62, 0.85, 0.0, 0.34, "SMOOTHSTEP")
    cast_col = MV.mix_n(nt, "RGBA", speck, (0.72, 0.46, 0.12, 1.0), (0.34, 0.21, 0.06, 1.0), a_sock=MV.mix_n(nt, "RGBA", grain, (0.58, 0.36, 0.09, 1.0), (0.88, 0.56, 0.14, 1.0)))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.020
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", ao_f, (0.28, 0.16, 0.045, 1.0), (0.88, 0.56, 0.14, 1.0), b_sock=cast_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grain, 0.15, 0.85, 0.66, 0.82), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.08), (("Subsurface Scale",), 0.0014), (("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, grain, bsdf, 0.72, 0.0010)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_v, sep.inputs["Vector"])
    rim_x = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["X"], v1=-0.0076), clamp=True), 0.0018, 0.0044, 0.35, 1.0, "SMOOTHSTEP")
    rim_z = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"], clamp=True), 0.094, 0.111, 0.0, 1.0, "SMOOTHSTEP")
    rim_m = MV.math_n(nt, "MAXIMUM", rim_x, rim_z, clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", rim_m, (1.0, 0.44, 0.018, 1.0), (1.0, 0.74, 0.065, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Explosive_Glow", 0.35), MV.map_range(nt, rim_m, 0.0, 1.0, 0.65, 1.85)), bsdf.inputs["Emission Strength"])
    return mat


def _build_copper_spear(name: str, root: Any, tint: RGBA, rough_rng: tuple[float, float], melt_default: float, *, searing_core: bool = False) -> bpy.types.Material:
    """Searing white-gold / molten-copper hypersonic jet & conical liner (`Metal047A`, em 14-18 core!)."""
    maps = _fetch_pbr("ambientcg", "Metal047A", ("ambientcg", "Metal032"))
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=3.2, box=True, norm_str=0.18, coord_obj=root)
    vec, raw_vec = MV.obj_vec(nt, root, (1.4, 14.0, 14.0)), MV.obj_vec(nt, root)
    _enhance_color_chain(nt, bsdf, vec, raw_vec, tint, (1.0, 0.76, 0.40, 1.0), desaturate=True, edge_wear=0.18, grime_crevice=False)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec); _remap_bsdf_metallic(nt, bsdf, 1.0)
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.72), (("Specular IOR Level", "Specular"), 0.75), (("Specular Tint",), (1.0, 0.70, 0.34, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core_f = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.6, clamp=True), clamp=True)
    melt = MV.val_node(nt, "Copper_Melt_Glow", melt_default)
    em_col = MV.mix_n(nt, "RGBA", core_f, (1.0, 0.44, 0.016, 1.0), (1.0, 0.92, 0.60, 1.0)) if searing_core else MV.mix_n(nt, "RGBA", core_f, MV.AMBER_DEEP, MV.AMBER_GOLD)
    em_str = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, core_f, 0.0, 1.0, 7.2 if searing_core else 0.65, 17.5 if searing_core else 2.8), melt)
    nt.links.new(em_col, bsdf.inputs["Emission Color"]); nt.links.new(em_str, bsdf.inputs["Emission Strength"])
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    """Matte neutral off-white military stencil `'ERA // GOYAL S MO'` (`Roughness 0.80`, `Emission=0.0`, ZERO bloom!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_ERA_Stencil_Brand", principled=True)
    speck = MV.noise(nt, MV.obj_vec(nt, root, (1.0, 1.0, 1.0)), 260.0, detail=5.5, rough=0.68).outputs["Fac"]
    col = MV.mix_n(nt, "RGBA", speck, (0.38, 0.375, 0.355, 1.0), (0.46, 0.45, 0.425, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, speck, 0.20, 0.80, 0.78, 0.86), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.05), (("Sheen Weight",), 0.0),
        (("Coat Weight", "Clearcoat"), 0.0), (("Emission Color", "Emission"), (0.0, 0.0, 0.0, 1.0)), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, speck, bsdf, 0.10, 0.00018)
    return mat


def _inject_radial_aftermath_scorch(mat: bpy.types.Material, sc_root: Any, r_min: float = 0.14, r_max: float = 0.52) -> None:
    """Add radial dead-flat carbon blast soot & blistered scorching around blown cavity (keyed by `Aftermath_Scorch`)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    raw_v = MV.obj_vec(nt, sc_root)
    turb = MV.domain_warped_noise(nt, raw_v, 6.0, 0.07, 20.0, detail=6.5, rough=0.72, dist=1.30)
    rad = MV.vmath(nt, "LENGTH", raw_v)
    falloff = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, rad, r_min, r_max, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    scorch_m = MV.math_n(nt, "MULTIPLY", falloff, MV.map_range(nt, turb, 0.14, 0.68, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    scorch_f = MV.math_n(nt, "MULTIPLY", scorch_m, MV.val_node(nt, "Aftermath_Scorch", 0.0), clamp=True)
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        src_c = bc_inp.links[0].from_socket; nt.links.remove(bc_inp.links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", scorch_f, (0.04, 0.05, 0.03, 1.0), (0.005, 0.0045, 0.0045, 1.0), a_sock=src_c), bc_inp)
    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        src_r = r_inp.links[0].from_socket; nt.links.remove(r_inp.links[0])
        nt.links.new(MV.mix_n(nt, "FLOAT", scorch_f, 0.45, 0.97, a_sock=src_r), r_inp)
    if "Specular IOR Level" in bsdf.inputs:
        base_sp = float(bsdf.inputs["Specular IOR Level"].default_value)
        nt.links.new(MV.mix_n(nt, "FLOAT", scorch_f, base_sp, 0.04), bsdf.inputs["Specular IOR Level"])


def _build_env_pbr(
    name: str, env_root: Any, pbr_spec: tuple[str, str], fb_spec: tuple[str, str], *,
    scale: float, box: bool, tint: RGBA, rough_rng: tuple[float, float], norm_str: float,
    sheen: float = 0.02, macro_var: bool = False, sand_blend_pad: bool = False,
) -> bpy.types.Material:
    """Real 2K PBR environment surface (arid terrain, burlap sandbags, concrete barriers & sand-blended apron)."""
    maps = _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec)
    mat, nt, bsdf, out = _new_pbr_base(name, maps, scale=scale, box=box, norm_str=norm_str, tint=tint, coord_obj=env_root)
    vec = MV.obj_vec(nt, env_root)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec)
    _remap_bsdf_metallic(nt, bsdf, 0.0)
    if macro_var and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0])
        mv = MV.map_range(nt, MV.noise(nt, vec, 0.16, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.74, 1.14, "SMOOTHSTEP")
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(src, mx.inputs[6]); nt.links.new(mv, mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Sheen Weight",), sheen), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0)))
    if sand_blend_pad and bsdf.inputs["Base Color"].is_linked:
        # Organic sand-drift edge blend + feathered perimeter dissolution into arid desert sand (ZERO hard concrete box seam!)
        ctr = MV.vmath(nt, "SUBTRACT", vec, vec1=(0.5, 0.6, 0.0))
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ctr, sep.inputs["Vector"])
        box_r = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "ABSOLUTE", sep.outputs["X"]), MV.math_n(nt, "ABSOLUTE", sep.outputs["Y"]))
        wn = MV.domain_warped_noise(nt, vec, 0.42, 0.35, 1.35, detail=5.5, rough=0.68, dist=0.90)
        eff_r = MV.math_n(nt, "ADD", box_r, MV.map_range(nt, wn, 0.15, 0.85, -0.85, 0.85))
        sand_f = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, eff_r, 2.35, 4.10, 0.0, 1.0, "SMOOTHSTEP"),
                           MV.map_range(nt, wn, 0.56, 0.86, 0.0, 0.46, "SMOOTHSTEP"), clamp=True)
        src_c = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", sand_f, tint, (0.36, 0.285, 0.195, 1.0), a_sock=src_c), bsdf.inputs["Base Color"])
        alpha_edge = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, eff_r, 3.85, 4.95, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(alpha_edge, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], ms.inputs[2])
        MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 2K PBR armor/ordnance/env materials (sunlit RPG olive/steel/brass, bright ERA sandwich & CARC M1A2)."""
    roots = local_roots or {}
    era_r, hull_r, jet_r, env_r = MV.pick_root(roots, "era", "brick", "hero"), MV.pick_root(roots, "hull", "armor", "hero"), MV.pick_root(roots, "jet", "rpg", "hero"), MV.pick_root(roots, "env", "hero")
    era_outer = _build_armor_metal("Mat_ERA_Brick_Outer", era_r, 2.6, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.082, 0.112, 0.048, 1.0), (0.34, 0.37, 0.34, 1.0), (0.46, 0.62), 0.20, 0.48, 0.16, desaturate=True, cast_pitting=True, oil_streaks=True, edge_wear=0.34, spec_lvl=0.38, pulse_node="Tile_Pulse", macro_scale=2.4, pbr_contrast=(0.84, 1.08), dust_coat=0.12)
    _inject_radial_aftermath_scorch(era_outer, era_r, r_min=0.13, r_max=0.46)
    rha_main = _build_armor_metal("Mat_ERA_RHA_MainHull", hull_r, 1.6, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.105, 0.118, 0.132, 1.0), (0.34, 0.37, 0.40, 1.0), (0.28, 0.44), 0.88, 0.50, 0.40, cast_pitting=True, oil_streaks=True, edge_wear=0.34, spec_lvl=0.52, macro_scale=2.0, dust_coat=0.08)
    _inject_radial_aftermath_scorch(rha_main, hull_r, r_min=0.14, r_max=0.56)
    return {
        "rha_main_hull": rha_main,
        "rha_ordinary_steel": _build_armor_metal("Mat_ERA_RHA_OrdinarySteel", hull_r, 1.6, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.102, 0.115, 0.130, 1.0), (0.34, 0.37, 0.42, 1.0), (0.26, 0.42), 0.90, 0.52, 0.44, cast_pitting=True, oil_streaks=True, edge_wear=0.36, spec_lvl=0.54, macro_scale=2.0),
        "rha_ordinary_cut": _build_cnc_cutaway_steel("Mat_ERA_RHA_OrdinaryCut", hull_r, (0.22, 0.245, 0.275, 1.0), (0.20, 0.32), mill_bump=0.28),
        "rha_bore_haz": _build_cnc_cutaway_steel("Mat_ERA_RHA_BoreHAZ", hull_r, (0.024, 0.018, 0.015, 1.0), (0.52, 0.68), heat_node="Splash_Rim_Heat", heat_default=0.22, scorched_blast=True),
        "rha_cut": _build_cnc_cutaway_steel("Mat_ERA_RHA_Cut", hull_r, (0.22, 0.245, 0.275, 1.0), (0.20, 0.32), mill_bump=0.26),
        "rha_splash": _build_cnc_cutaway_steel("Mat_ERA_RHA_Splash", hull_r, (0.18, 0.06, 0.016, 1.0), (0.20, 0.32), heat_node="Splash_Rim_Heat", heat_default=1.25, bore_glow=True),
        "tank_interior_dark": _build_armor_metal("Mat_ERA_Tank_Interior", hull_r, 2.2, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.036, 0.042, 0.048, 1.0), (0.12, 0.14, 0.16, 1.0), (0.58, 0.74), 0.62, 0.40, 0.22, edge_wear=0.14),
        "tank_nato_olive": _build_armor_metal("Mat_ERA_Tank_NATO_Olive", env_r, 1.4, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.080, 0.108, 0.048, 1.0), (0.24, 0.27, 0.22, 1.0), (0.50, 0.66), 0.18, 0.56, 0.14, cast_pitting=True, oil_streaks=True, ao_dist=0.26, macro_scale=1.2),
        "tank_desert_camo": _build_armor_metal("Mat_ERA_Tank_DesertCamo", env_r, 2.2, ("ambientcg", "Metal049A"), ("polyhaven", "rusty_metal_02"), (0.285, 0.228, 0.148, 1.0), (0.20, 0.21, 0.22, 1.0), (0.52, 0.72), 0.14, 0.82, 0.12, cast_pitting=True, oil_streaks=True, edge_wear=0.46, spec_lvl=0.30, ao_dist=0.28, macro_scale=2.2, pbr_contrast=(0.78, 1.14), dust_coat=0.26),
        "tank_barrel_bore": _build_armor_metal("Mat_ERA_Tank_BarrelBore", env_r, 2.8, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.18, 0.20, 0.22, 1.0), (0.38, 0.40, 0.44, 1.0), (0.22, 0.32), 0.94, 0.40, 0.65, edge_wear=0.35, spec_lvl=0.60, spec_tint=(0.76, 0.80, 0.85, 1.0), ao_dist=0.12),
        "tank_rubber_track": _build_armor_metal("Mat_ERA_Tank_RubberTrack", env_r, 1.8, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.068, 0.062, 0.054, 1.0), (0.20, 0.18, 0.14, 1.0), (0.74, 0.88), 0.05, 0.70, 0.05, cast_pitting=True, edge_wear=0.24, ao_dist=0.16, macro_scale=0.8, dust_coat=0.44),
        "tank_gunmetal": _build_armor_metal("Mat_ERA_Tank_Gunmetal", env_r, 2.2, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.12, 0.13, 0.145, 1.0), (0.34, 0.36, 0.40, 1.0), (0.30, 0.44), 0.88, 0.48, 0.48, edge_wear=0.38, ao_dist=0.18),
        "tank_optics_glass": _build_optics_glass(),
        "structural_steel_stand": _build_armor_metal("Mat_ERA_Structural_SteelStand", env_r, 1.8, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.068, 0.075, 0.084, 1.0), (0.26, 0.28, 0.31, 1.0), (0.42, 0.58), 0.84, 0.60, 0.34, desaturate=True, cast_pitting=True, oil_streaks=True, edge_wear=0.36, spec_lvl=0.44, ao_dist=0.14, macro_scale=1.6),
        "scorch_blackened": _build_armor_metal("Mat_ERA_Scorch_Blackened", era_r, 3.0, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.012, 0.011, 0.011, 1.0), (0.16, 0.15, 0.14, 1.0), (0.80, 0.94), 0.24, 0.66, 0.15, cast_pitting=True, edge_wear=0.22, spec_lvl=0.10, macro_scale=2.5),
        "era_brick_outer": era_outer,
        "era_brick_cut": _build_cnc_cutaway_steel("Mat_ERA_Brick_Cut", era_r, (0.28, 0.31, 0.35, 1.0), (0.20, 0.32), mill_bump=0.24),
        "era_brick_bolt": _build_armor_metal("Mat_ERA_Brick_Bolt", era_r, 4.5, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.14, 0.155, 0.175, 1.0), (0.42, 0.45, 0.49, 1.0), (0.26, 0.38), 0.90, 0.38, 0.44, edge_wear=0.32, macro_scale=3.0),
        "era_explosive_filler": _build_explosive_filler(era_r),
        "flyer_plate_outer": _build_armor_metal("Mat_ERA_Flyer_Outer", era_r, 2.8, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.115, 0.150, 0.072, 1.0), (0.42, 0.45, 0.48, 1.0), (0.42, 0.56), 0.32, 0.46, 0.28, cast_pitting=True, edge_wear=0.40, spec_lvl=0.42, pulse_node="Flyer_Pulse", macro_scale=2.4, pbr_contrast=(0.86, 1.08)),
        "flyer_plate_scorched_inner": _build_armor_metal("Mat_ERA_Flyer_ScorchedInner", era_r, 3.0, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.010, 0.010, 0.011, 1.0), (0.08, 0.08, 0.09, 1.0), (0.84, 0.96), 0.14, 0.70, 0.14, cast_pitting=True, edge_wear=0.08, spec_lvl=0.04, macro_scale=2.8),
        "flyer_plate_sheared_edge": _build_cnc_cutaway_steel("Mat_ERA_Flyer_Sheared", era_r, (0.40, 0.44, 0.48, 1.0), (0.18, 0.28), heat_node="Shear_Heat_Glow", heat_default=0.0, mill_bump=0.22),
        "copper_spear": _build_copper_spear("Mat_ERA_Copper_Spear", jet_r, (1.0, 0.58, 0.22, 1.0), (0.05, 0.10), melt_default=1.15, searing_core=True),
        "copper_droplet": _build_copper_spear("Mat_ERA_Copper_Droplet", jet_r, (1.0, 0.52, 0.18, 1.0), (0.07, 0.14), melt_default=1.5),
        "rpg_copper_liner": _build_copper_spear("Mat_ERA_RPG_CopperLiner", jet_r, (0.94, 0.40, 0.14, 1.0), (0.12, 0.22), melt_default=0.35, searing_core=False),
        "rpg_olive_steel": _build_armor_metal("Mat_ERA_RPG_Olive", jet_r, 3.2, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.055, 0.088, 0.032, 1.0), (0.28, 0.32, 0.24, 1.0), (0.38, 0.52), 0.22, 0.40, 0.24, edge_wear=0.32, spec_lvl=0.46, spec_tint=(0.45, 0.48, 0.40, 1.0), pulse_node="Warhead_Pulse", macro_scale=2.6, pbr_contrast=(0.86, 1.12), dust_coat=0.08, grime_crevice=False),
        "rpg_nose_steel": _build_armor_metal("Mat_ERA_RPG_NoseSteel", jet_r, 4.2, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.42, 0.44, 0.46, 1.0), (0.70, 0.72, 0.75, 1.0), (0.20, 0.28), 0.92, 0.28, 0.58, edge_wear=0.26, spec_lvl=0.64, spec_tint=(0.86, 0.88, 0.92, 1.0), macro_scale=3.2, pbr_contrast=(0.88, 1.10), grime_crevice=False),
        "rpg_brass_fuze": _build_armor_metal("Mat_ERA_RPG_BrassFuze", jet_r, 4.0, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.58, 0.40, 0.12, 1.0), (0.82, 0.64, 0.28, 1.0), (0.22, 0.30), 0.94, 0.28, 0.52, edge_wear=0.28, spec_lvl=0.64, spec_tint=(0.94, 0.78, 0.42, 1.0), macro_scale=3.2, pbr_contrast=(0.88, 1.10), grime_crevice=False),
        "rpg_stencil_band": _build_armor_metal("Mat_ERA_RPG_StencilBand", jet_r, 3.6, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.64, 0.50, 0.06, 1.0), (0.72, 0.60, 0.22, 1.0), (0.50, 0.64), 0.06, 0.26, 0.10, edge_wear=0.14, spec_lvl=0.28, macro_scale=3.0, pbr_contrast=(0.90, 1.08), grime_crevice=False),
        "rpg_gunmetal": _build_armor_metal("Mat_ERA_RPG_Gunmetal", jet_r, 3.6, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.16, 0.18, 0.21, 1.0), (0.44, 0.48, 0.52, 1.0), (0.24, 0.36), 0.88, 0.34, 0.56, edge_wear=0.34, spec_lvl=0.60, spec_tint=(0.78, 0.82, 0.88, 1.0), macro_scale=3.0, pbr_contrast=(0.86, 1.12), grime_crevice=False),
        "stencil_brand": _build_stencil_brand(era_r),
        "arid_terrain": _build_env_pbr("Mat_ERA_Arid_Terrain", env_r, ("polyhaven", "aerial_rocks_04"), ("polyhaven", "sandy_gravel_02"), scale=1.0, box=False, tint=(0.68, 0.56, 0.42, 1.0), rough_rng=(0.86, 0.96), norm_str=0.90, macro_var=True),
        "sandbag_burlap": _build_env_pbr("Mat_ERA_Sandbag_Burlap", env_r, ("polyhaven", "hessian_230"), ("polyhaven", "sandy_gravel_02"), scale=3.2, box=True, tint=(0.60, 0.50, 0.35, 1.0), rough_rng=(0.86, 0.95), norm_str=0.68, sheen=0.40),
        "concrete_barrier": _build_env_pbr("Mat_ERA_Concrete_Barrier", env_r, ("polyhaven", "cracked_concrete_wall"), ("polyhaven", "concrete_floor_worn_001"), scale=1.2, box=True, tint=(0.64, 0.60, 0.54, 1.0), rough_rng=(0.78, 0.92), norm_str=0.72),
        "concrete_pad": _build_env_pbr("Mat_ERA_Concrete_Pad", env_r, ("polyhaven", "concrete_floor_worn_001"), ("polyhaven", "cracked_concrete_wall"), scale=0.45, box=False, tint=(0.56, 0.50, 0.43, 1.0), rough_rng=(0.84, 0.95), norm_str=0.68, macro_var=True, sand_blend_pad=True),
        **MV.build_vfx_materials(roots),
    }
