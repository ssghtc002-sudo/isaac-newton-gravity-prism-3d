"""mudplug_materials.py — Day-1 Cinema 2K PBR & Ballistic Material Library (S2-30, <= 350 lines).

Uses ONLY verified cached 2K PBR maps from `assets/ASSET_MANIFEST.json` via `cc0_assets.build_pbr_material`
(`box_projection=True, box_blend=0.25`) + AgX surface VFX shaders from `mudplug_mat_vfx.py`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import mudplug_contract as C
import mudplug_mat_vfx as MV

RGBA = MV.RGBA
_ACG_IDS = {"Metal009", "Metal038", "Metal049A", "PaintedMetal006", "Metal047A"}


def _scan_cached_ph(asset_id: str, res: str = "2k") -> dict[str, Path]:
    """Read already warm-cached Poly Haven 2K maps directly from disk before hitting HTTP."""
    folder = cc0.DEFAULT_CACHE_DIR / "textures_ph" / f"{asset_id}_{res}"
    if not folder.is_dir():
        return {}
    patterns: tuple[tuple[str, tuple[str, ...]], ...] = (
        ("albedo", ("_diff_", "_col_")),
        ("ao", ("_ao_",)),
        ("arm", ("_arm_",)),
        ("roughness", ("_rough_",)),
        ("normal", ("_nor_gl_",)),
        ("displacement", ("_disp_",)),
        ("metallic", ("_metal_",)),
    )
    found: dict[str, Path] = {}
    for fp in sorted(folder.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        low = fp.name.lower()
        for key, toks in patterns:
            if key not in found and any(t in low for t in toks):
                found[key] = fp
    return found


def _load_pbr_maps(asset_id: str, strip_keys: tuple[str, ...] = ()) -> dict[str, Path]:
    if asset_id in _ACG_IDS:
        maps = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
    else:
        maps = _scan_cached_ph(asset_id, res="2k") or cc0.fetch_polyhaven_pbr(asset_id, res="2k")
    return {k: v for k, v in maps.items() if k not in strip_keys}


def _find_bsdf(mat: Any) -> Any:
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def _pbr(
    name: str, asset_id: str, scale: float, coord_obj: Any,
    normal_strength: float = 0.85, roughness_mult: float = 1.0,
    tint_rgba: RGBA | None = None, box_projection: bool = True, box_blend: float = 0.25,
    strip_keys: tuple[str, ...] = (),
    bsdf_tweaks: tuple[tuple[tuple[str, ...], Any], ...] = (),
) -> bpy.types.Material:
    maps = _load_pbr_maps(asset_id, strip_keys=strip_keys)
    mat = cc0.build_pbr_material(
        name=name, maps=maps, scale=scale, box_projection=box_projection, box_blend=box_blend,
        normal_strength=normal_strength, roughness_mult=roughness_mult,
        tint_rgba=tint_rgba, coord_object=coord_obj,
    )
    if bsdf_tweaks:
        MV.set_bsdf(_find_bsdf(mat), bsdf_tweaks)
    return mat


def _add_gunmetal_edge_wear(mat: Any, hero_root: Any) -> None:
    """Layer subtle dark-oil AO & high-threshold Pointiness silver edge wear onto Metal009 gun-steel."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    bc = bsdf.inputs["Base Color"]
    if not bc.is_linked:
        return
    base_sock = bc.links[0].from_socket
    nt.links.remove(bc.links[0])

    vec = MV.obj_vec(nt, hero_root)
    chip_n = MV.noise(nt, vec, 220.0, detail=7.0, rough=0.62).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    ao_col = MV.mix_n(
        nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
        (0.010, 0.012, 0.015, 1.0), (0.04, 0.045, 0.052, 1.0), b_sock=base_sock,
    )
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wear = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, geom.outputs["Pointiness"], 0.568, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip_n, 0.30, 0.84, 0.08, 0.32), clamp=True,
    )
    nt.links.new(MV.mix_n(nt, "RGBA", wear, (0.025, 0.028, 0.034, 1.0), (0.24, 0.27, 0.31, 1.0), a_sock=ao_col), bc)


def _add_puddle_wet_coat(mat: Any, env_root: Any) -> None:
    """Modulate Clearcoat & macro color darkening across the outdoor proving range for real wet mud puddles."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    vec = MV.obj_vec(nt, env_root, (0.35, 0.35, 0.35))
    pud = MV.domain_warp_noise(nt, vec, 0.65, 0.45, 1.45, detail=5.0, rough=0.58, dist=0.25)
    wet_m = MV.map_range(nt, pud, 0.46, 0.68, 0.18, 0.92, "SMOOTHSTEP")
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(wet_m, bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        nt.links.new(MV.map_range(nt, pud, 0.46, 0.68, 0.22, 0.035, "SMOOTHSTEP"), bsdf.inputs["Coat Roughness"])
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        nt.links.remove(bc.links[0])
        dark_fac = MV.map_range(nt, pud, 0.44, 0.72, 1.0, 0.56, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "RGBA", dark_fac, (0.032, 0.020, 0.011, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=src), bc)


def _build_polycarbonate_shield(hero_root: Any) -> bpy.types.Material:
    """Clear polycarbonate ballistic blast shield (IOR 1.58, LightPath Shadow Bypass, micro-scuff sheen)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_MudPlug_BallisticShieldGlass", principled=True)
    scuff = MV.noise(nt, MV.obj_vec(nt, hero_root, (4.5, 4.5, 4.5)), 6.0, detail=5.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.94, 0.98, 0.97, 1.0)),
        (("Metallic",), 0.0),
        (("IOR",), 1.58),
        (("Transmission Weight", "Transmission"), 0.96),
        (("Specular IOR Level", "Specular"), 0.55),
        (("Coat Weight", "Clearcoat"), 0.34),
        (("Coat Roughness", "Clearcoat Roughness"), 0.03),
    ))
    nt.links.new(MV.map_range(nt, scuff, 0.25, 0.85, 0.024, 0.052), bsdf.inputs["Roughness"])
    MV.add_bump(nt, scuff, bsdf, 0.015, 0.0001)
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.95, 0.98, 0.97, 1.0))
    return mat


def _build_brand_stencil_matte(hero_root: Any) -> bpy.types.Material:
    """Physical non-emissive light-neutral matte paint stencil for `GOYAL S MO // TEST-30` (`Emission = 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_BrandStencilMatte", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero_root), 520.0, detail=6.0, rough=0.62).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.72, 0.73, 0.70, 1.0)), (("Metallic",), 0.0),
        (("Specular IOR Level", "Specular"), 0.22), (("Coat Weight", "Clearcoat"), 0.0),
        (("Emission Color", "Emission"), (0.0, 0.0, 0.0, 1.0)), (("Emission Strength",), 0.0),
    ))
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.80, 0.58, 0.72), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.08, 0.00008)
    return mat


def _build_tactical_stock_polymer(hero_root: Any) -> bpy.types.Material:
    """Dark matte OD-charcoal VDI-30 pebbled tactical rifle stock polymer (IOR 1.49, AO cavity darkening)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_TacticalStockPolymer", principled=True)
    vec = MV.obj_vec(nt, hero_root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0
    nt.links.new(vec, vor.inputs["Vector"])
    h_peb = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=MV.noise(nt, vec, 580.0, detail=7.0, rough=0.65).outputs["Fac"], b_sock=vor.outputs["Distance"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.025
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.2, 0.9, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.022, 0.026, 0.021, 1.0), (0.058, 0.066, 0.054, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h_peb, 0.2, 0.8, 0.58, 0.72), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.34), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, h_peb, bsdf, 0.32, 0.0005)
    return mat


def _build_tactical_paracord(env_root: Any) -> bpy.types.Material:
    """Dark matte braided tactical OD-charcoal paracord lanyard."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_TacticalParacord", principled=True)
    br = MV.noise(nt, MV.obj_vec(nt, env_root), 420.0, detail=6.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", br, (0.028, 0.032, 0.026, 1.0), (0.062, 0.068, 0.056, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.82), (("Specular IOR Level", "Specular"), 0.22), (("Sheen Weight", "Sheen"), 0.35)))
    MV.add_bump(nt, br, bsdf, 0.45, 0.0006)
    return mat


def _add_lumpy_mud_bump(mat: Any, hero_root: Any) -> None:
    """Layer organic lumpy procedural bump onto dark wet mud normal map (zero mirror smoothness)."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    lump = MV.domain_warp_noise(nt, MV.obj_vec(nt, hero_root, (18.0, 18.0, 18.0)), 2.2, 0.32, 6.5, detail=8.0, rough=0.70, dist=0.35)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.72, 0.0035
    nt.links.new(lump, bmp.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def _add_rupture_base_char(mat: Any, hero_root: Any) -> None:
    """Darken and scorch banana-peel steel near rupture tear base (local X in [0.32..0.42]) for charred silhouette."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    bc = bsdf.inputs["Base Color"]
    if not bc.is_linked: return
    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
    vec, sep = MV.obj_vec(nt, hero_root), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    soot_n = MV.noise(nt, vec, 95.0, detail=6.0, rough=0.68).outputs["Fac"]
    char_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], 0.33, 0.44, 0.85, 0.25, "SMOOTHSTEP"),
                       MV.map_range(nt, soot_n, 0.2, 0.8, 0.65, 1.0), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", char_m, (0.025, 0.027, 0.032, 1.0), (0.020, 0.022, 0.026, 1.0), a_sock=src), bc)


def _build_blackened_chamber(hero_root: Any) -> bpy.types.Material:
    """Ultra-matte carbon-fouled breech/chamber interior so 60,000 PSI amber blast & shockwaves pop."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_BlackenedChamber", principled=True)
    soot = MV.noise(nt, MV.obj_vec(nt, hero_root), 260.0, detail=7.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", soot, (0.007, 0.007, 0.009, 1.0), (0.015, 0.015, 0.018, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, soot, 0.2, 0.8, 0.84, 0.94), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.15), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, soot, bsdf, 0.28, 0.00025)
    return mat


def _build_powder_grains(hero_root: Any) -> bpy.types.Material:
    """Charcoal smokeless .308 rifle powder grains with animatable `Powder_Ignite_Glow` amber ignition."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_PowderGrains", principled=True)
    vec = MV.obj_vec(nt, hero_root)
    flakes = MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5,
                      a_sock=MV.noise(nt, vec, 960.0, detail=9.0, rough=0.72, dist=0.30).outputs["Fac"],
                      b_sock=MV.noise(nt, vec, 2100.0, detail=5.0, rough=0.60).outputs["Fac"])
    nt.links.new(MV.mix_n(nt, "RGBA", flakes, (0.020, 0.021, 0.025, 1.0), (0.048, 0.048, 0.054, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, flakes, 0.2, 0.8, 0.36, 0.52), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.38), (("Specular IOR Level", "Specular"), 0.42)))
    glow_v, hot = MV.val_node(nt, "Powder_Ignite_Glow", 0.0), MV.map_range(nt, flakes, 0.28, 0.82, 0.35, 1.45, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", hot, MV.AMBER_DEEP, MV.AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", glow_v, hot), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, flakes, bsdf, 0.65, 0.0005)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build full Day-1 2K PBR + AgX VFX material library for S2-30 `what-happens-plug-gun-barrel-mud`."""
    r_hero, r_env, aid = MV.pick_root(local_roots, "rifle", "hero"), MV.pick_root(local_roots, "env", "range", "hero"), C.ASSET_IDS
    gunmetal = _pbr("Mat_MudPlug_GunmetalBarrel", aid["pbr_gun_steel"], 3.8, r_hero, 0.65, 0.80, (0.09, 0.10, 0.12, 1.0),
                    bsdf_tweaks=((("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.28)))
    _add_gunmetal_edge_wear(gunmetal, r_hero)
    peel_charred = _pbr("Mat_MudPlug_PeelSteelCharred", aid["pbr_gun_steel"], 4.2, r_hero, 0.72, 0.86, (0.075, 0.082, 0.098, 1.0),
                        bsdf_tweaks=((("Anisotropic",), 0.45), (("Coat Weight", "Clearcoat"), 0.04)))
    _add_gunmetal_edge_wear(peel_charred, r_hero); _add_rupture_base_char(peel_charred, r_hero)
    rifled_bore = _pbr("Mat_MudPlug_RifledBoreSteel", aid["pbr_brushed_metal"], 6.0, r_hero, 0.55, 0.90, (0.20, 0.22, 0.26, 1.0),
                       bsdf_tweaks=((("Anisotropic",), 0.52), (("Coat Weight", "Clearcoat"), 0.0)))
    cnc_bevel = _pbr("Mat_MudPlug_CNCCutawayBevel", aid["pbr_cnc_cutaway"], 7.5, r_hero, 0.48, 1.05, (0.14, 0.16, 0.19, 1.0),
                     strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.72), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.0)))
    brass_308 = _pbr("Mat_MudPlug_BrassCartridge308", aid["pbr_brushed_metal"], 8.5, r_hero, 0.35, 0.40, (0.94, 0.70, 0.22, 1.0),
                     bsdf_tweaks=((("Anisotropic",), 0.34), (("Coat Weight", "Clearcoat"), 0.24), (("Coat Roughness", "Clearcoat Roughness"), 0.10)))
    copper_308 = _pbr("Mat_MudPlug_CopperBullet308", aid["pbr_copper_jacket"], 9.0, r_hero, 0.40, 0.44, (0.92, 0.44, 0.24, 1.0),
                      bsdf_tweaks=((("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.20), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    wet_mud_plug = _pbr("Mat_MudPlug_WetMudPlug", aid["pbr_mud_plug"], 14.0, r_hero, 1.55, 0.85, (0.14, 0.075, 0.035, 1.0),
                        bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.36),
                                     (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    _add_lumpy_mud_bump(wet_mud_plug, r_hero)
    splattered_mud = _pbr("Mat_MudPlug_SplatteredRangeMud", aid["pbr_wet_mud"], 4.5, r_hero, 1.25, 0.82, (0.16, 0.09, 0.045, 1.0),
                          bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.30), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    vise_od = _pbr("Mat_MudPlug_ViseODGreen", aid["pbr_vise_olive"], 3.2, r_hero, 0.75, 0.86, (0.14, 0.18, 0.11, 1.0),
                   bsdf_tweaks=((("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.30)))
    bench_wood = _pbr("Mat_MudPlug_BenchWood", aid["pbr_wood_bench"], 1.35, r_env, 0.85, 1.12, (0.20, 0.125, 0.075, 1.0),
                      bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.38)))
    burlap_sandbag = _pbr("Mat_MudPlug_BurlapSandbag", aid["pbr_sandbag"], 2.8, r_env, 0.90, 1.15, (0.56, 0.48, 0.34, 1.0),
                          strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0), (("Sheen Weight", "Sheen"), 0.45), (("Sheen Roughness",), 0.65)))
    concrete_pad = _pbr("Mat_MudPlug_ConcretePad", aid["pbr_concrete_pad"], 0.65, r_env, 0.78, 0.90, (0.54, 0.52, 0.50, 1.0),
                        bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.22)))
    wet_berm_rocks = _pbr("Mat_MudPlug_WetBermRocks", aid["pbr_proving_ground"], 0.38, r_env, 0.95, 0.84, (0.44, 0.35, 0.26, 1.0),
                          bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))
    muddy_ground = _pbr("Mat_MudPlug_MuddyRangeGround", aid["pbr_wet_mud"], 0.42, r_env, 0.92, 0.68, (0.30, 0.19, 0.11, 1.0),
                        bsdf_tweaks=((("Metallic",), 0.0),))
    _add_puddle_wet_coat(muddy_ground, r_env)
    cardboard_target = _pbr("Mat_MudPlug_CardboardTarget", aid["pbr_sandbag"], 3.8, r_env, 0.35, 1.20, (0.58, 0.43, 0.26, 1.0),
                            strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0),))

    mats: dict[str, bpy.types.Material] = {
        "gunmetal_barrel": gunmetal, "peel_steel_charred": peel_charred, "rifled_bore_steel": rifled_bore,
        "cnc_cutaway_bevel": cnc_bevel, "brass_cartridge_308": brass_308, "copper_bullet_308": copper_308,
        "wet_mud_plug": wet_mud_plug, "splattered_range_mud": splattered_mud, "vise_od_green": vise_od,
        "ballistic_shield_glass": _build_polycarbonate_shield(r_hero), "bench_wood": bench_wood,
        "burlap_sandbag": burlap_sandbag, "concrete_pad": concrete_pad, "wet_berm_rocks": wet_berm_rocks,
        "muddy_range_ground": muddy_ground, "brand_stencil_matte": _build_brand_stencil_matte(r_hero),
        "tactical_stock_polymer": _build_tactical_stock_polymer(r_hero), "tactical_paracord": _build_tactical_paracord(r_env),
        "blackened_chamber": _build_blackened_chamber(r_hero), "cardboard_target": cardboard_target,
        "powder_grains": _build_powder_grains(r_hero),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
