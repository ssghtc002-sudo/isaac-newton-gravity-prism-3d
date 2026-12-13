"""era_materials.py — Real 2K PBR & AgX Armor/Ordnance Materials for S2-24 V2.2 (Blender 5.3, <= 350 lines).

All hero metals & proving-ground surfaces built via `cc0_assets.build_pbr_material` from verified 2K CC0 PBR
maps (`Metal009`, `Metal049A`, `Metal032`, `Metal047A`, `green_metal_rust`, `PaintedMetal006`,
`rusty_painted_metal`, `aerial_rocks_04`, `hessian_230`, `cracked_concrete_wall`, `concrete_floor_worn_001`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import era_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3
DARK_SPEC: RGBA = (0.16, 0.18, 0.20, 1.0)
DARK_SHEEN: RGBA = (0.04, 0.05, 0.06, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch warm-cached 2K CC0 PBR maps (`albedo`, `normal`, `roughness`, `metallic`, `ao`, `displacement`)."""
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _new_pbr_base(
    name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True,
    norm_str: float = 0.65, tint: RGBA | None = None, coord_obj: Any = None,
) -> tuple[bpy.types.Material, Any, Any, Any]:
    """Build a fresh 2K PBR material via `cc0.build_pbr_material` and return `(mat, nt, bsdf, out)`."""
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0:
        bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(
        name, maps, scale=scale, box_projection=box, box_blend=0.25,
        normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj,
    )
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return mat, nt, bsdf, out


def _remap_bsdf_roughness(nt: Any, bsdf: Any, rough_rng: tuple[float, float], vec_sock: Any) -> None:
    """Remap linked PBR roughness map (or fallback noise) cleanly into `[rough_rng[0], rough_rng[1]]`."""
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src_sock = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src_sock, 0.14, 0.86, rough_rng[0], rough_rng[1]), inp)
    else:
        n_s = MV.noise(nt, vec_sock, 120.0, detail=6.0).outputs["Fac"]
        nt.links.new(MV.map_range(nt, n_s, 0.20, 0.80, rough_rng[0], rough_rng[1]), inp)


def _remap_bsdf_metallic(nt: Any, bsdf: Any, metallic_val: float) -> None:
    """Remap linked metallic map around `metallic_val`, or assign scalar for painted/dielectric coats."""
    inp = bsdf.inputs["Metallic"]
    if inp.is_linked:
        src_sock = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        if metallic_val > 0.25:
            nt.links.new(MV.map_range(nt, src_sock, 0.0, 1.0, max(0.0, metallic_val - 0.10), metallic_val), inp)
        else:
            inp.default_value = float(metallic_val)
    else:
        inp.default_value = float(metallic_val)


def _enhance_color_chain(
    nt: Any, bsdf: Any, vec_sock: Any, tint: RGBA, edge_rgba: RGBA, *,
    desaturate: bool = True, edge_wear: float = 0.26, grime_crevice: bool = True, oil_streaks: bool = False,
) -> None:
    """Desaturate PBR albedo strictly around 1.0 -> linear tint multiply -> local AO grime -> edge wear -> oil streaks."""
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
            src = MV.map_range(nt, bw.outputs["Val"], 0.16, 0.86, 0.74, 1.06)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(src, mx.inputs[6])
        col = mx.outputs[2]
    else:
        col = None

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.045
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (tint[0] * 0.34, tint[1] * 0.34, tint[2] * 0.34, 1.0)
    col = MV.mix_n(nt, "RGBA", ao_f, dark_c, tint, b_sock=col)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec_sock, 165.0, detail=6.0, rough=0.64).outputs["Fac"]
    if grime_crevice:
        gr = MV.map_range(nt, MV.noise(nt, vec_sock, 28.0, detail=6.0, rough=0.68).outputs["Fac"], 0.32, 0.78, 0.0, 0.24, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", gr, tint, (tint[0] * 0.56, tint[1] * 0.54, tint[2] * 0.48, 1.0), a_sock=col)
    if oil_streaks:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (4.5, 4.5, 0.55)
        nt.links.new(vec_sock, mp.inputs["Vector"])
        st_n = MV.noise(nt, mp.outputs["Vector"], 3.8, detail=6.0, rough=0.70, dist=0.35).outputs["Fac"]
        st_f = MV.map_range(nt, st_n, 0.56, 0.80, 0.0, 0.42, "SMOOTHSTEP")
        col = MV.mix_n(nt, "RGBA", st_f, tint, (tint[0] * 0.36, tint[1] * 0.33, tint[2] * 0.28, 1.0), a_sock=col)
    if edge_wear > 1e-3:
        wear = MV.math_n(
            nt, "MULTIPLY",
            MV.map_range(nt, geom.outputs["Pointiness"], 0.545, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
            MV.map_range(nt, chip, 0.36, 0.86, 0.08, edge_wear), clamp=True,
        )
        col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    nt.links.new(col, inp)


def _build_armor_metal(
    name: str, root: Any, scale: float, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float], metallic: float,
    norm_str: float, aniso: float, *, desaturate: bool = True, cast_pitting: bool = False,
    oil_streaks: bool = False, edge_wear: float = 0.26, spec_lvl: float = 0.35, spec_tint: RGBA = DARK_SPEC,
    pulse_node: str | None = None,
) -> bpy.types.Material:
    """2K PBR weathered military steel/painted armor via `cc0.build_pbr_material` + AO grime/edge/oil/pitting."""
    maps = _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec)
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=root)
    vec = MV.obj_vec(nt, root, (scale, scale, scale))
    _enhance_color_chain(nt, bsdf, vec, tint, edge_rgba, desaturate=desaturate, edge_wear=edge_wear, oil_streaks=oil_streaks)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec)
    _remap_bsdf_metallic(nt, bsdf, metallic)
    if cast_pitting:
        pit_a = MV.noise(nt, vec, 95.0, detail=7.0, rough=0.68).outputs["Fac"]
        pit_b = MV.noise(nt, vec, 290.0, detail=5.0, rough=0.72).outputs["Fac"]
        pit = MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=pit_a, b_sock=pit_b)
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, pit, bsdf, 0.42, 0.0016, normal_in=prev_n)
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
    vec = MV.obj_vec(nt, root, (4.2, 4.2, 4.2))
    _enhance_color_chain(nt, bsdf, vec, tint, (0.36, 0.38, 0.42, 1.0), desaturate=True, edge_wear=0.20)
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
            em_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, slag, 0.35, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.005, 1.0), (1.0, 0.62, 0.025, 1.0))
            nt.links.new(em_c, bsdf.inputs["Emission Color"])
        elif scorched_blast:
            sc = MV.domain_warped_noise(nt, vec, 5.0, 0.07, 16.0, detail=6.0, rough=0.68, dist=1.15)
            edge_h = MV.map_range(nt, sc, 0.36, 0.84, 0.12, 0.95, "SMOOTHSTEP")
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.010, 1.0)
        else:
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            edge_h = MV.map_range(nt, geom.outputs["Pointiness"], 0.515, 0.64, 0.25, 1.0, "SMOOTHSTEP")
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.46, 0.016, 1.0)
        nt.links.new(MV.math_n(nt, "MULTIPLY", edge_h, val), bsdf.inputs["Emission Strength"])
    return mat


def _build_optics_glass() -> bpy.types.Material:
    """Dark anti-reflective tinted optical glass for M1A2 Abrams CITV / gunner periscope lenses."""
    mat, _, bsdf, _ = MV.new_mat("Mat_ERA_Tank_OpticsGlass", principled=True)
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.012, 0.026, 0.032, 1.0)), (("Metallic",), 0.06), (("Roughness",), 0.05),
        (("Specular IOR Level", "Specular"), 0.88), (("Specular Tint",), (0.35, 0.82, 0.92, 1.0)),
        (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.03),
    ))
    return mat


def _build_explosive_filler(root: Any) -> bpy.types.Material:
    """Pressed granular warm ochre-amber RDX/PVV-5A explosive filler sheet with animatable `Explosive_Glow`."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_ERA_Explosive_Filler", principled=True)
    vec = MV.obj_vec(nt, root, (1.4, 1.4, 1.4))
    n_lo = MV.noise(nt, vec, 90.0, detail=8.0, rough=0.72).outputs["Fac"]
    n_hi = MV.noise(nt, vec, 185.0, detail=7.0, rough=0.70).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 150.0
    nt.links.new(vec, vn.inputs["Vector"])
    cryst = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=n_lo, b_sock=n_hi), b_sock=vn.outputs["Distance"])
    wax_col = MV.mix_n(nt, "RGBA", cryst, (0.68, 0.48, 0.14, 1.0), (0.96, 0.76, 0.24, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    ao_f = MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", ao_f, (0.26, 0.18, 0.06, 1.0), (0.96, 0.76, 0.24, 1.0), b_sock=wax_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, cryst, 0.18, 0.82, 0.62, 0.82), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.10), (("Subsurface Scale",), 0.002), (("Specular IOR Level", "Specular"), 0.22), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, cryst, bsdf, 0.66, 0.00085)

    glow = MV.val_node(nt, "Explosive_Glow", 0.0)
    bsdf.inputs["Emission Color"].default_value = MV.AMBER_GOLD
    nt.links.new(MV.math_n(nt, "MULTIPLY", glow, MV.map_range(nt, cryst, 0.20, 0.85, 0.65, 1.25)), bsdf.inputs["Emission Strength"])
    return mat


def _build_copper_spear(name: str, root: Any, tint: RGBA, rough_rng: tuple[float, float], melt_default: float) -> bpy.types.Material:
    """Burnished pure copper shaped-charge spear & conical liner (`Metal047A`, incandescent tip/melt rim)."""
    maps = _fetch_pbr("ambientcg", "Metal047A", ("ambientcg", "Metal032"))
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=3.2, box=True, norm_str=0.22, coord_obj=root)
    vec = MV.obj_vec(nt, root, (1.4, 14.0, 14.0))
    _enhance_color_chain(nt, bsdf, vec, tint, (1.0, 0.62, 0.30, 1.0), desaturate=True, edge_wear=0.18, grime_crevice=False)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec)
    _remap_bsdf_metallic(nt, bsdf, 1.0)
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.74), (("Specular IOR Level", "Specular"), 0.68), (("Specular Tint",), (0.98, 0.56, 0.28, 1.0)),
        (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.10), (("Coat Roughness", "Clearcoat Roughness"), 0.08),
    ))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.8, clamp=True)
    melt = MV.val_node(nt, "Copper_Melt_Glow", melt_default)
    bsdf.inputs["Emission Color"].default_value = MV.AMBER_GOLD
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, rim, 0.0, 1.0, 0.20, 1.25), melt), bsdf.inputs["Emission Strength"])
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    """Physical NON-EMISSIVE stencil `'ERA // GOYAL S MO'` (`Emission Strength = 0.0`, weathered cream-white #EDEDED)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_ERA_Stencil_Brand", principled=True)
    speck = MV.noise(nt, MV.obj_vec(nt, root, (1.0, 1.0, 1.0)), 320.0, detail=5.0, rough=0.65).outputs["Fac"]
    col = MV.mix_n(nt, "RGBA", speck, (0.82, 0.82, 0.80, 1.0), (0.94, 0.94, 0.92, 1.0))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, speck, 0.20, 0.80, 0.50, 0.62), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Sheen Weight",), 0.02),
        (("Coat Weight", "Clearcoat"), 0.0), (("Emission Color", "Emission"), (0.0, 0.0, 0.0, 1.0)), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, speck, bsdf, 0.12, 0.00022)
    return mat


def _build_env_pbr(
    name: str, env_root: Any, pbr_spec: tuple[str, str], fb_spec: tuple[str, str], *,
    scale: float, box: bool, tint: RGBA, rough_rng: tuple[float, float], norm_str: float,
    sheen: float = 0.02, macro_var: bool = False,
) -> bpy.types.Material:
    """Real 2K PBR environment surface (arid terrain, burlap sandbags, cracked concrete barriers/pad)."""
    maps = _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec)
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=box, norm_str=norm_str, tint=tint, coord_obj=env_root)
    vec = MV.obj_vec(nt, env_root)
    _remap_bsdf_roughness(nt, bsdf, rough_rng, vec)
    _remap_bsdf_metallic(nt, bsdf, 0.0)
    if macro_var and bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        mv = MV.map_range(nt, MV.noise(nt, vec, 0.16, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.72, 1.16, "SMOOTHSTEP")
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(src, mx.inputs[6]); nt.links.new(mv, mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight",), sheen), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 2K PBR armor/environment materials (V2.2 deep NATO olive ERA + dark gunmetal RHA + CARC tan) + VFX."""
    roots = local_roots or {}
    era_r, hull_r, jet_r, env_r = MV.pick_root(roots, "era", "brick", "hero"), MV.pick_root(roots, "hull", "armor", "hero"), MV.pick_root(roots, "jet", "rpg", "hero"), MV.pick_root(roots, "env", "hero")
    return {
        # Rugged Dark Olive-Charcoal Gunmetal RHA Backing (P0-2) & Heavy Dark Charcoal-Gunmetal Ordinary RHA Plate (P0-5)
        "rha_main_hull": _build_armor_metal("Mat_ERA_RHA_MainHull", hull_r, 1.9, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.045, 0.055, 0.042, 1.0), (0.18, 0.20, 0.18, 1.0), (0.45, 0.58), 0.55, 0.72, 0.24, cast_pitting=True, oil_streaks=True, edge_wear=0.28, spec_lvl=0.38),
        "rha_ordinary_steel": _build_armor_metal("Mat_ERA_RHA_OrdinarySteel", hull_r, 2.2, ("ambientcg", "Metal009"), ("ambientcg", "Metal032"), (0.032, 0.036, 0.042, 1.0), (0.16, 0.18, 0.20, 1.0), (0.42, 0.55), 0.78, 0.78, 0.34, cast_pitting=True, oil_streaks=True, edge_wear=0.30, spec_lvl=0.42),
        "rha_ordinary_cut": _build_cnc_cutaway_steel("Mat_ERA_RHA_OrdinaryCut", hull_r, (0.046, 0.052, 0.060, 1.0), (0.30, 0.42), mill_bump=0.28),
        "rha_bore_haz": _build_cnc_cutaway_steel("Mat_ERA_RHA_BoreHAZ", hull_r, (0.022, 0.015, 0.013, 1.0), (0.52, 0.68), heat_node="Splash_Rim_Heat", heat_default=0.18, scorched_blast=True),
        "rha_cut": _build_cnc_cutaway_steel("Mat_ERA_RHA_Cut", hull_r, (0.065, 0.072, 0.082, 1.0), (0.28, 0.42), mill_bump=0.26),
        "rha_splash": _build_cnc_cutaway_steel("Mat_ERA_RHA_Splash", hull_r, (0.56, 0.22, 0.06, 1.0), (0.18, 0.32), heat_node="Splash_Rim_Heat", heat_default=1.40, bore_glow=True),
        "tank_interior_dark": _build_armor_metal("Mat_ERA_Tank_Interior", hull_r, 2.2, ("ambientcg", "Metal032"), ("ambientcg", "Metal009"), (0.024, 0.028, 0.032, 1.0), (0.08, 0.09, 0.10, 1.0), (0.62, 0.78), 0.60, 0.40, 0.20, edge_wear=0.12),
        # Multi-Material Battle-Worn M1A2 Abrams (Rich CARC Desert Tan w/ Grime & Oil Streaks + Rubber Tracks + Gunmetal + Optics)
        "tank_nato_olive": _build_armor_metal("Mat_ERA_Tank_NATO_Olive", env_r, 0.65, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.042, 0.058, 0.030, 1.0), (0.16, 0.18, 0.14, 1.0), (0.56, 0.72), 0.20, 0.52, 0.14, cast_pitting=True, oil_streaks=True),
        "tank_desert_camo": _build_armor_metal("Mat_ERA_Tank_DesertCamo", env_r, 2.4, ("ambientcg", "PaintedMetal006"), ("ambientcg", "Metal049A"), (0.20, 0.155, 0.098, 1.0), (0.14, 0.13, 0.11, 1.0), (0.64, 0.82), 0.08, 0.88, 0.08, cast_pitting=True, oil_streaks=True, edge_wear=0.32, spec_lvl=0.28),
        "tank_rubber_track": _build_armor_metal("Mat_ERA_Tank_RubberTrack", env_r, 3.0, ("ambientcg", "Metal009"), ("ambientcg", "Metal032"), (0.022, 0.022, 0.023, 1.0), (0.09, 0.085, 0.080, 1.0), (0.80, 0.90), 0.04, 0.72, 0.05, cast_pitting=True, edge_wear=0.14),
        "tank_gunmetal": _build_armor_metal("Mat_ERA_Tank_Gunmetal", env_r, 3.4, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.036, 0.038, 0.042, 1.0), (0.24, 0.26, 0.30, 1.0), (0.30, 0.44), 0.88, 0.52, 0.48, edge_wear=0.32),
        "tank_optics_glass": _build_optics_glass(),
        # Detailed Weathered Painted/Rusted Structural Steel Test Stand (P1-4)
        "structural_steel_stand": _build_armor_metal("Mat_ERA_Structural_SteelStand", env_r, 2.6, ("polyhaven", "rusty_painted_metal"), ("ambientcg", "Metal009"), (0.030, 0.034, 0.036, 1.0), (0.16, 0.12, 0.08, 1.0), (0.56, 0.74), 0.48, 0.76, 0.22, desaturate=False, cast_pitting=True, oil_streaks=True, edge_wear=0.34, spec_lvl=0.34),
        "scorch_blackened": _build_armor_metal("Mat_ERA_Scorch_Blackened", era_r, 3.4, ("ambientcg", "Metal009"), ("ambientcg", "Metal032"), (0.012, 0.011, 0.011, 1.0), (0.12, 0.11, 0.10, 1.0), (0.78, 0.94), 0.32, 0.65, 0.15, cast_pitting=True, edge_wear=0.22),
        # Deep Military NATO Olive-Drab ERA Bricks (P0-2: strictly linear ~(0.032, 0.048, 0.022), Met 0.18, Rgh 0.52-0.65, Spec 0.35!)
        "era_brick_outer": _build_armor_metal("Mat_ERA_Brick_Outer", era_r, 2.8, ("polyhaven", "green_metal_rust"), ("ambientcg", "PaintedMetal006"), (0.032, 0.048, 0.022, 1.0), (0.14, 0.15, 0.14, 1.0), (0.52, 0.65), 0.18, 0.62, 0.14, desaturate=True, cast_pitting=True, oil_streaks=True, edge_wear=0.22, spec_lvl=0.35, pulse_node="Tile_Pulse"),
        "era_brick_cut": _build_cnc_cutaway_steel("Mat_ERA_Brick_Cut", era_r, (0.48, 0.52, 0.58, 1.0), (0.20, 0.30)),
        "era_brick_bolt": _build_armor_metal("Mat_ERA_Brick_Bolt", era_r, 4.5, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.040, 0.044, 0.050, 1.0), (0.26, 0.28, 0.32, 1.0), (0.34, 0.46), 0.86, 0.42, 0.38, edge_wear=0.28),
        "era_explosive_filler": _build_explosive_filler(era_r),
        # 12mm Chamfered 3D Hardened Steel Flyer Plates (Deep NATO Olive-Steel Outer + Glowing Scorched Inner + Sheared Edge)
        "flyer_plate_outer": _build_armor_metal("Mat_ERA_Flyer_Outer", era_r, 3.0, ("ambientcg", "Metal009"), ("ambientcg", "Metal032"), (0.032, 0.046, 0.024, 1.0), (0.36, 0.38, 0.40, 1.0), (0.34, 0.48), 0.48, 0.52, 0.36, cast_pitting=True, edge_wear=0.36, spec_lvl=0.40, pulse_node="Flyer_Pulse"),
        "flyer_plate_scorched_inner": _build_cnc_cutaway_steel("Mat_ERA_Flyer_ScorchedInner", era_r, (0.020, 0.016, 0.014, 1.0), (0.54, 0.72), heat_node="Shear_Heat_Glow", heat_default=1.40, scorched_blast=True),
        "flyer_plate_sheared_edge": _build_cnc_cutaway_steel("Mat_ERA_Flyer_Sheared", era_r, (0.78, 0.82, 0.88, 1.0), (0.14, 0.24), heat_node="Shear_Heat_Glow", heat_default=0.85),
        # Burnished Pure Copper Shaped-Charge Spear, Conical Liner & Incoming PG-7V
        "copper_spear": _build_copper_spear("Mat_ERA_Copper_Spear", jet_r, (0.98, 0.46, 0.16, 1.0), (0.06, 0.13), melt_default=0.42),
        "copper_droplet": _build_copper_spear("Mat_ERA_Copper_Droplet", jet_r, (0.98, 0.48, 0.18, 1.0), (0.07, 0.15), melt_default=0.95),
        "rpg_olive_steel": _build_armor_metal("Mat_ERA_RPG_Olive", jet_r, 3.0, ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.036, 0.052, 0.022, 1.0), (0.18, 0.20, 0.16, 1.0), (0.50, 0.64), 0.22, 0.46, 0.16, pulse_node="Warhead_Pulse"),
        "rpg_gunmetal": _build_armor_metal("Mat_ERA_RPG_Gunmetal", jet_r, 3.6, ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.042, 0.046, 0.052, 1.0), (0.22, 0.24, 0.26, 1.0), (0.40, 0.54), 0.82, 0.38, 0.32),
        # Physical Non-Emissive Stencil ("ERA // GOYAL S MO", Emission Strength = 0.0, cream-white #EDEDED)
        "stencil_brand": _build_stencil_brand(era_r),
        # Arid Proving Ground Environment Surfaces (Real 2K PBR)
        "arid_terrain": _build_env_pbr("Mat_ERA_Arid_Terrain", env_r, ("polyhaven", "aerial_rocks_04"), ("polyhaven", "sandy_gravel_02"), scale=1.0, box=False, tint=(0.68, 0.56, 0.42, 1.0), rough_rng=(0.86, 0.96), norm_str=0.90, macro_var=True),
        "sandbag_burlap": _build_env_pbr("Mat_ERA_Sandbag_Burlap", env_r, ("polyhaven", "hessian_230"), ("polyhaven", "sandy_gravel_02"), scale=3.2, box=True, tint=(0.60, 0.50, 0.35, 1.0), rough_rng=(0.86, 0.95), norm_str=0.68, sheen=0.40),
        "concrete_barrier": _build_env_pbr("Mat_ERA_Concrete_Barrier", env_r, ("polyhaven", "cracked_concrete_wall"), ("polyhaven", "concrete_floor_worn_001"), scale=1.2, box=True, tint=(0.64, 0.60, 0.54, 1.0), rough_rng=(0.78, 0.92), norm_str=0.72),
        "concrete_pad": _build_env_pbr("Mat_ERA_Concrete_Pad", env_r, ("polyhaven", "concrete_floor_worn_001"), ("polyhaven", "cracked_concrete_wall"), scale=0.45, box=False, tint=(0.56, 0.50, 0.43, 1.0), rough_rng=(0.82, 0.94), norm_str=0.68, macro_var=True),
        **MV.build_vfx_materials(roots),
    }
