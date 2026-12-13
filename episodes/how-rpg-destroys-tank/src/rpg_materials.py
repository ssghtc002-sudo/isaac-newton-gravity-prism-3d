"""rpg_materials.py — Real 2K PBR & AgX Metallic/Ordnance Materials for Episode #04 (Blender 5.3, <= 345 lines).

ZERO red `PaintedMetal012` and ZERO green-patina `Metal058C`! All tinted military metals pass through
`ShaderNodeHueSaturation(Saturation=0.0)` + normalized luminance before tint multiply:
- Dark parkerized charcoal RPG-7 tube `(0.045, 0.048, 0.052)`
- Authentic matte Soviet olive-drab warhead `(0.065, 0.082, 0.038)`
- Dark NATO olive-charcoal cast/rolled RHA armor `(0.075, 0.088, 0.062)` & dark hull interior
- Clean burnished pure copper cone/spear `(0.95, 0.44, 0.19)`
- Granular pressed Comp-B wax-tan `(0.34, 0.27, 0.14) -> (0.48, 0.39, 0.21)` with coarse crystalline bump + AO
- Bright sheared cold-worked silver-grey metallic splash steel (ZERO black bore cavity!)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import rpg_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3
DARK_SHEEN: RGBA = (0.04, 0.05, 0.06, 1.0)
DARK_SPEC: RGBA = (0.14, 0.16, 0.19, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Fetch real 2K PBR maps with canonical keys (`albedo`, `normal`, `roughness`, `metallic`, `ao`)."""
    for src, aid in ((source, asset_id), fallback) if fallback else ((source, asset_id),):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image = img
    if box:
        tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex


def _wire_pbr_core(
    nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *,
    box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float],
    metallic_val: float, norm_str: float, ao_mix: float = 0.50, desaturate: bool = False,
) -> Any:
    """Wire real 2K PBR maps; optional HueSat(Sat=0.0) + luminance normalization guarantees exact linear tint."""
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        alb_sock = t_alb.outputs["Color"]
        if desaturate:
            hs = nt.nodes.new("ShaderNodeHueSaturation")
            hs.inputs["Saturation"].default_value = 0.0
            hs.inputs["Value"].default_value = 1.0
            nt.links.new(alb_sock, hs.inputs["Color"])
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(hs.outputs["Color"], bw.inputs["Color"])
            alb_sock = MV.map_range(nt, bw.outputs["Val"], 0.18, 0.86, 0.72, 1.24)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(alb_sock, mx.inputs[6])
        base_sock = mx.outputs[2]
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba

    if "ao" in maps and base_sock is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        mx_ao = nt.nodes.new("ShaderNodeMix")
        mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", ao_mix
        nt.links.new(base_sock, mx_ao.inputs[6])
        nt.links.new(t_ao.outputs["Color"], mx_ao.inputs[7])
        base_sock = mx_ao.outputs[2]

    if "roughness" in maps:
        t_r = _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box)
        r_sock = MV.map_range(nt, t_r.outputs["Color"], 0.14, 0.86, rough_range[0], rough_range[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 120.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.20:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        nt.links.new(MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.10), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"]), bsdf, norm_str * 0.46, 0.0011)
    return base_sock


def _build_weathered_metal(
    name: str, root: Any, scale: VEC3, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float], metallic: float,
    norm_str: float, spec_tint: RGBA, aniso: float, *, cast_pitting: bool = False, dust_top: bool = False,
) -> bpy.types.Material:
    """Desaturated neutral 2K PBR steel/painted ordnance with local AO, subtle edge wear & optional pitting/dust."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, scale)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec), vec, box=True, tint=tint,
        fallback_rgba=tint, rough_range=rough_rng, metallic_val=metallic, norm_str=norm_str, desaturate=True,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.035
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.14, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (tint[0] * 0.42, tint[1] * 0.42, tint[2] * 0.42, 1.0)
    col = MV.mix_n(nt, "RGBA", ao_fac, dark_c, tint, b_sock=base_s)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 165.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, geom.outputs["Pointiness"], 0.568, 0.635, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip, 0.34, 0.86, 0.08, 0.34), clamp=True,
    )
    col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    if dust_top:
        sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
        d_fac = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep_n.outputs["Z"], 0.48, 0.92, 0.0, 0.42, "SMOOTHSTEP"), chip, clamp=True)
        col = MV.mix_n(nt, "RGBA", d_fac, tint, (0.24, 0.20, 0.14, 1.0), a_sock=col)
    nt.links.new(col, bsdf.inputs["Base Color"])
    if cast_pitting:
        pit = MV.mix_n(nt, "FLOAT", 0.46, 0.5, 0.5, a_sock=MV.noise(nt, vec, 85.0, 8.0, 0.70).outputs["Fac"], b_sock=MV.noise(nt, vec, 260.0, 6.0, 0.74).outputs["Fac"])
        MV.add_bump(nt, pit, bsdf, 0.58, 0.0026, normal_in=bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None)
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.34), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.78), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_rha_cut(root: Any) -> bpy.types.Material:
    """Gritty machined charcoal Rolled Homogeneous Armor (RHA) steel cross-section (Anisotropic=0, zero glare)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_RHA_Cut", principled=True)
    vec = MV.obj_vec(nt, root, (3.6, 3.6, 3.6))
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal032", ("ambientcg", "Metal049A")), vec, box=True,
        tint=(0.032, 0.036, 0.042, 1.0), fallback_rgba=(0.032, 0.036, 0.042, 1.0),
        rough_range=(0.48, 0.62), metallic_val=0.58, norm_str=0.55, desaturate=True,
    )
    strat = MV.noise(nt, MV.obj_vec(nt, root, (18.0, 140.0, 260.0)), 4.0, detail=7.0, rough=0.58).outputs["Fac"]
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, strat, 0.25, 0.78, 0.0, 0.24), (0.024, 0.027, 0.032, 1.0), (0.048, 0.053, 0.062, 1.0), a_sock=base_s)
    nt.links.new(col, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.0), (("Specular IOR Level", "Specular"), 0.28), (("Specular Tint",), (0.16, 0.18, 0.21, 1.0)), (("Sheen Weight",), 0.0)))
    return mat


def _build_warhead_cut(root: Any) -> bpy.types.Material:
    """Dark CNC-machined gunmetal steel cut rim `(0.12, 0.13, 0.15)` for PG-7V cutaway."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_Warhead_Cut", principled=True)
    mill = MV.noise(nt, MV.obj_vec(nt, root, (26.0, 260.0, 260.0)), 3.2, detail=5.0, rough=0.50).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.12, 0.13, 0.15, 1.0)), (("Metallic",), 0.90), (("Anisotropic",), 0.38),
        (("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), (0.24, 0.26, 0.30, 1.0)), (("Sheen Weight",), 0.0),
    ))
    nt.links.new(MV.map_range(nt, mill, 0.20, 0.80, 0.28, 0.38), bsdf.inputs["Roughness"])
    MV.add_bump(nt, mill, bsdf, 0.06, 0.00014)
    return mat


def _build_warhead_inner(root: Any) -> bpy.types.Material:
    """Machined dark aluminum double-wall standoff cavity interior."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_Warhead_Inner", principled=True)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal038", ("ambientcg", "Metal048A")), MV.obj_vec(nt, root, (4.5, 4.5, 4.5)),
        box=True, tint=(0.15, 0.165, 0.16, 1.0), fallback_rgba=(0.15, 0.165, 0.16, 1.0),
        rough_range=(0.30, 0.42), metallic_val=0.82, norm_str=0.28, desaturate=True,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, root, (180.0, 8.0, 8.0)), 3.8, detail=5.0, rough=0.50).outputs["Fac"], bsdf, 0.08, 0.00016)
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.38), (("Sheen Weight",), 0.0)))
    return mat


def _build_rha_splash(root: Any) -> bpy.types.Material:
    """Gritty brushed sheared metallic steel for hydrodynamic splash crown & bore."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_RHA_Splash", principled=True)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal048A", ("ambientcg", "Metal038")), MV.obj_vec(nt, root, (5.0, 12.0, 12.0)),
        box=True, tint=(0.40, 0.44, 0.50, 1.0), fallback_rgba=(0.40, 0.44, 0.50, 1.0),
        rough_range=(0.20, 0.32), metallic_val=0.92, norm_str=0.40, desaturate=True,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.52), (("Specular IOR Level", "Specular"), 0.48), (("Specular Tint",), (0.54, 0.58, 0.65, 1.0)),
        (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.14),
    ))
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.50, 0.06, 1.0)
    nt.links.new(MV.map_range(nt, geom.outputs["Pointiness"], 0.60, 0.70, 0.0, 0.18, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    return mat


def _build_copper_metal(root: Any, name: str, tint: RGBA, r_rng: tuple[float, float], scale: VEC3, kinetic_glow: float = 0.0) -> bpy.types.Material:
    """Clean burnished pure warm copper cone/spear (`Metal047A` / desaturated `Metal032`, ZERO green patina!)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal047A", ("ambientcg", "Metal032")), MV.obj_vec(nt, root, scale), box=True,
        tint=tint, fallback_rgba=tint, rough_range=r_rng, metallic_val=1.0, norm_str=0.22, desaturate=True,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.74), (("Specular IOR Level", "Specular"), 0.65), (("Specular Tint",), (0.98, 0.56, 0.28, 1.0)),
        (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.08),
    ))
    if kinetic_glow > 0.0:
        lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
        lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.24, "Spear_Kinetic_Glow", kinetic_glow
        bsdf.inputs["Emission Color"].default_value = MV.AMBER_GOLD
        nt.links.new(MV.math_n(nt, "MULTIPLY", lw.outputs["Facing"], val.outputs[0]), bsdf.inputs["Emission Strength"])
    return mat


def _build_rdx_explosive(root: Any) -> bpy.types.Material:
    """Granular pressed military Comp-B wax-tan `(0.34,0.27,0.14)->(0.48,0.39,0.21)` with coarse crystal bump + AO."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_RDX_Explosive", principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    n_lo = MV.noise(nt, vec, 95.0, detail=8.0, rough=0.72).outputs["Fac"]
    n_hi = MV.noise(nt, vec, 175.0, detail=7.0, rough=0.70).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 145.0
    nt.links.new(vec, vn.inputs["Vector"])
    cryst = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=n_lo, b_sock=n_hi), b_sock=vn.outputs["Distance"])
    base_c = MV.mix_n(nt, "RGBA", cryst, (0.34, 0.27, 0.14, 1.0), (0.48, 0.39, 0.21, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.020
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.14, 0.11, 0.055, 1.0), (0.48, 0.39, 0.21, 1.0), b_sock=base_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, cryst, 0.18, 0.82, 0.62, 0.82), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.08), (("Subsurface Scale",), 0.002), (("Specular IOR Level", "Specular"), 0.22), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, cryst, bsdf, 0.68, 0.00090)
    return mat


def _build_piezo_crystal(root: Any) -> bpy.types.Material:
    """Translucent quartz piezo nose crystal with glowing internal cyan fracture stress veins & shadow bypass."""
    mat, nt, bsdf, out = MV.new_mat("Mat_RPG_Piezo_Crystal", principled=True)
    vec = MV.obj_vec(nt, root, (18.0, 18.0, 18.0))
    facet = MV.noise(nt, vec, 42.0, detail=5.0, rough=0.52).outputs["Fac"]
    crack_w = MV.noise(nt, vec, 95.0, detail=7.0, rough=0.72, dist=1.8).outputs["Fac"]
    crack_vein = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", crack_w, v1=0.50)), 0.0, 0.045, 1.0, 0.0, "SMOOTHSTEP")
    MV.set_bsdf(bsdf, ((("Base Color",), (0.62, 0.88, 1.0, 1.0)), (("Metallic",), 0.0), (("IOR",), 1.56), (("Transmission Weight", "Transmission"), 0.62), (("Coat Weight", "Clearcoat"), 0.45), (("Coat Roughness", "Clearcoat Roughness"), 0.05)))
    nt.links.new(MV.map_range(nt, facet, 0.2, 0.8, 0.08, 0.16), bsdf.inputs["Roughness"])
    MV.add_bump(nt, crack_vein, bsdf, 0.45, 0.0004)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Piezo_Crush_Glow", 5.0
    bsdf.inputs["Emission Color"].default_value = (0.05, 0.86, 1.0, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], MV.map_range(nt, crack_vein, 0.0, 1.0, 0.04, 1.25)), bsdf.inputs["Emission Strength"])
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_simple_mat(name: str, rgba: RGBA, rough: float, met: float, em_rgba: RGBA | None = None, em_str: float = 0.0, aniso: float = 0.0) -> bpy.types.Material:
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    specs: list[tuple[tuple[str, ...], Any]] = [(("Base Color",), rgba), (("Roughness",), rough), (("Metallic",), met), (("Anisotropic",), aniso), (("Sheen Weight",), 0.0)]
    if em_rgba is not None:
        specs.extend([(("Emission Color", "Emission"), em_rgba), (("Emission Strength",), em_str)])
    MV.set_bsdf(bsdf, tuple(specs))
    return mat


def _build_proving_ground(env_root: Any) -> bpy.types.Material:
    """Dusty arid proving-ground soil (`sandy_gravel_02` / `aerial_rocks_04` 2K PBR + anti-tile variation)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_Proving_Ground", principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("polyhaven", "sandy_gravel_02", ("polyhaven", "aerial_rocks_04")), mp.outputs["Vector"], box=False,
        tint=(0.64, 0.54, 0.40, 1.0), fallback_rgba=(0.24, 0.19, 0.13, 1.0), rough_range=(0.86, 0.96), metallic_val=0.0, norm_str=0.92,
    )
    if base_s is not None:
        macro_v = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 0.18, detail=5.0, rough=0.62).outputs["Fac"], 0.24, 0.78, 0.72, 1.18, "SMOOTHSTEP")
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(base_s, mx.inputs[6])
        nt.links.new(macro_v, mx.inputs[7])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Sheen Weight",), 0.02)))
    return mat


def _build_heatshield_wood(root: Any) -> bpy.types.Material:
    """Rich dark Soviet walnut/bakelite ribbed heat shield (`wood_table_worn` / `Wood089` 2K PBR)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_RPG_Heatshield_Wood", principled=True)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("polyhaven", "wood_table_worn", ("ambientcg", "Wood089")), MV.obj_vec(nt, root, (2.2, 4.0, 4.0)), box=True,
        tint=(0.42, 0.17, 0.062, 1.0), fallback_rgba=(0.20, 0.082, 0.032, 1.0), rough_range=(0.34, 0.48), metallic_val=0.0, norm_str=0.55,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.36), (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.24), (("Sheen Weight",), 0.0)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all R4 desaturated-PBR cinema materials and merge AgX optical VFX shaders."""
    roots = local_roots or {}
    hero, warhead = MV.pick_root(roots, "hero", "launcher"), MV.pick_root(roots, "warhead", "hero")
    armor, env = MV.pick_root(roots, "armor", "hero"), MV.pick_root(roots, "env", "hero")
    return {
        "tube_steel": _build_weathered_metal("Mat_RPG_Tube_Steel", hero, (3.2, 3.2, 3.2), ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.045, 0.048, 0.052, 1.0), (0.14, 0.15, 0.16, 1.0), (0.48, 0.62), 0.72, 0.46, DARK_SPEC, 0.28),
        "olive_warhead": _build_weathered_metal("Mat_RPG_Olive_Warhead", warhead, (3.0, 3.0, 3.0), ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.065, 0.082, 0.038, 1.0), (0.17, 0.19, 0.14, 1.0), (0.58, 0.72), 0.15, 0.40, (0.18, 0.20, 0.15, 1.0), 0.12),
        "tail_gunmetal": _build_weathered_metal("Mat_RPG_Tail_Gunmetal", warhead, (3.6, 3.6, 3.6), ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.056, 0.060, 0.062, 1.0), (0.16, 0.17, 0.18, 1.0), (0.48, 0.62), 0.76, 0.42, DARK_SPEC, 0.30),
        "rha_armor": _build_weathered_metal("Mat_RPG_RHA_Armor", armor, (1.8, 1.8, 1.8), ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.075, 0.088, 0.062, 1.0), (0.19, 0.21, 0.18, 1.0), (0.54, 0.68), 0.34, 0.68, DARK_SPEC, 0.20, cast_pitting=True),
        "tank_nato_olive": _build_weathered_metal("Mat_RPG_Tank_NATO_Olive", env, (0.45, 0.45, 0.45), ("ambientcg", "Metal049A"), ("ambientcg", "Metal032"), (0.11, 0.125, 0.075, 1.0), (0.24, 0.25, 0.20, 1.0), (0.62, 0.78), 0.18, 0.44, (0.22, 0.22, 0.18, 1.0), 0.12, dust_top=True),
        "tank_interior_dark": _build_weathered_metal("Mat_RPG_Tank_Interior", armor, (2.2, 2.2, 2.2), ("ambientcg", "Metal032"), ("ambientcg", "Metal049A"), (0.030, 0.034, 0.040, 1.0), (0.09, 0.10, 0.11, 1.0), (0.62, 0.78), 0.64, 0.42, DARK_SPEC, 0.22),
        "warhead_inner": _build_warhead_inner(warhead),
        "warhead_cut": _build_warhead_cut(warhead),
        "rha_cut": _build_rha_cut(armor),
        "rha_splash": _build_rha_splash(armor),
        "copper_cone": _build_copper_metal(warhead, "Mat_RPG_Copper_Cone", (0.95, 0.44, 0.19, 1.0), (0.09, 0.16), (2.4, 8.0, 8.0)),
        "copper_spear": _build_copper_metal(warhead, "Mat_RPG_Copper_Spear", (0.98, 0.46, 0.19, 1.0), (0.07, 0.13), (1.2, 16.0, 16.0), kinetic_glow=0.10),
        "rdx_explosive": _build_rdx_explosive(warhead),
        "piezo_crystal": _build_piezo_crystal(warhead),
        "gold_highlight": _build_simple_mat("Mat_RPG_Gold_Highlight", (0.88, 0.62, 0.15, 1.0), 0.19, 0.96, aniso=0.36),
        "stencil_brand": _build_simple_mat("Mat_RPG_Stencil_Brand", (0.94, 0.94, 0.90, 1.0), 0.36, 0.05, (0.96, 0.96, 0.92, 1.0), 0.42),
        "ordnance_band": _build_simple_mat("Mat_RPG_Ordnance_Band", (0.64, 0.52, 0.14, 1.0), 0.64, 0.05),
        "tank_instr_amber": _build_simple_mat("Mat_RPG_Tank_InstrAmber", (0.85, 0.22, 0.02, 1.0), 0.25, 0.10, (1.0, 0.28, 0.02, 1.0), 4.2),
        "proving_ground": _build_proving_ground(env),
        "heatshield_wood": _build_heatshield_wood(hero),
        **MV.build_vfx_materials(roots),
    }
