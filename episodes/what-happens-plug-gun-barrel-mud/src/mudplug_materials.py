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
_ACG_IDS = {"Metal009", "Metal038", "Metal049A", "PaintedMetal006", "Metal047A", "Leather034D", "Rope001", "Plastic012A", "Fabric031"}


def _scan_cached_ph(asset_id: str, res: str = "2k") -> dict[str, Path]:
    """Read already warm-cached Poly Haven 2K maps directly from disk before hitting HTTP."""
    folder = cc0.DEFAULT_CACHE_DIR / "textures_ph" / f"{asset_id}_{res}"
    if not folder.is_dir():
        return {}
    patterns = (
        ("albedo", ("_diff_", "_col_")), ("ao", ("_ao_",)), ("arm", ("_arm_",)),
        ("roughness", ("_rough_",)), ("normal", ("_nor_gl_",)), ("displacement", ("_disp_",)), ("metallic", ("_metal_",)),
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
    maps = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG") if asset_id in _ACG_IDS else (_scan_cached_ph(asset_id, res="2k") or cc0.fetch_polyhaven_pbr(asset_id, res="2k"))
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
    mat = cc0.build_pbr_material(
        name=name, maps=_load_pbr_maps(asset_id, strip_keys=strip_keys), scale=scale,
        box_projection=box_projection, box_blend=box_blend, normal_strength=normal_strength,
        roughness_mult=roughness_mult, tint_rgba=tint_rgba, coord_object=coord_obj,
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
    base_sock = bc.links[0].from_socket; nt.links.remove(bc.links[0])
    vec = MV.obj_vec(nt, hero_root)
    chip_n = MV.noise(nt, vec, 220.0, detail=7.0, rough=0.62).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.010, 0.012, 0.015, 1.0), (0.04, 0.045, 0.052, 1.0), b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.568, 0.625, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip_n, 0.30, 0.84, 0.08, 0.32), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, (0.025, 0.028, 0.034, 1.0), (0.24, 0.27, 0.31, 1.0), a_sock=ao_col), bc)


def _add_puddle_wet_coat(mat: Any, env_root: Any) -> None:
    """Modulate Clearcoat & macro color darkening across the outdoor proving range for real wet mud puddles."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    pud = MV.domain_warp_noise(nt, MV.obj_vec(nt, env_root, (0.35, 0.35, 0.35)), 0.65, 0.45, 1.45, detail=5.0, rough=0.58, dist=0.25)
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(MV.map_range(nt, pud, 0.46, 0.68, 0.14, 0.72, "SMOOTHSTEP"), bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        nt.links.new(MV.map_range(nt, pud, 0.46, 0.68, 0.26, 0.08, "SMOOTHSTEP"), bsdf.inputs["Coat Roughness"])
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, pud, 0.44, 0.72, 1.0, 0.56, "SMOOTHSTEP"), (0.032, 0.020, 0.011, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=src), bc)


def _build_polycarbonate_shield(env_root: Any) -> bpy.types.Material:
    """TIR-proof clear polycarbonate shield with subtle spall/dust scuffs + crisp Fresnel rim (`Shadow Bypass`)."""
    mat, nt, out = MV.new_mat("Mat_MudPlug_BallisticShieldGlass")
    vec = MV.obj_vec(nt, env_root, (5.5, 5.5, 5.5))
    scuff = MV.noise(nt, vec, 7.5, detail=6.0, rough=0.58).outputs["Fac"]
    spall = MV.map_range(nt, MV.noise(nt, vec, 46.0, detail=7.0, rough=0.72).outputs["Fac"], 0.66, 0.82, 0.0, 0.28, "SMOOTHSTEP")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.94, 0.985, 0.975, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Color"].default_value = (0.95, 0.985, 0.975, 1.0)
    nt.links.new(MV.map_range(nt, scuff, 0.20, 0.85, 0.018, 0.068), gl.inputs["Roughness"])
    dust = nt.nodes.new("ShaderNodeBsdfDiffuse"); dust.inputs["Color"].default_value, dust.inputs["Roughness"].default_value = (0.56, 0.50, 0.44, 1.0), 0.76
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.26
    fres = MV.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.08, 0.46, "SMOOTHSTEP")
    m1 = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fres, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(gl.outputs["BSDF"], m1.inputs[2])
    m2 = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(spall, m2.inputs["Fac"]); nt.links.new(m1.outputs["Shader"], m2.inputs[1]); nt.links.new(dust.outputs["BSDF"], m2.inputs[2])
    MV.shadow_bypass(nt, m2.outputs["Shader"], out, tint=(0.96, 0.99, 0.98, 1.0))
    return mat


def _build_polycarbonate_edge() -> bpy.types.Material:
    """Polished optical emerald-cyan polycarbonate perimeter bevel edge on thick 18mm ballistic shield."""
    mat, nt, bsdf, out = MV.new_mat("Mat_MudPlug_BallisticShieldEdge", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.36, 0.62, 0.56, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.14),
                       (("IOR",), 1.58), (("Transmission Weight", "Transmission"), 0.72), (("Specular IOR Level", "Specular"), 0.65)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.75, 0.92, 0.88, 1.0))
    return mat


def _build_brand_stencil_matte(hero_root: Any) -> bpy.types.Material:
    """Laser-engraved matte silver-grey `GOYAL  S  MO` receiver marking (`Emission = 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_BrandStencilMatte", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero_root), 520.0, detail=6.0, rough=0.62).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.68, 0.70, 0.72, 1.0)), (("Metallic",), 0.36),
                       (("Specular IOR Level", "Specular"), 0.26), (("Coat Weight", "Clearcoat"), 0.0),
                       (("Emission Color", "Emission"), (0.0, 0.0, 0.0, 1.0)), (("Emission Strength",), 0.0)))
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.80, 0.48, 0.60), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.10, 0.00008)
    return mat


def _build_tactical_stock_polymer(hero_root: Any) -> bpy.types.Material:
    """Deep dark charcoal matte VDI-30 pebbled tactical rifle stock polymer (Rough 0.52, IOR 1.49, crisp stipple)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_TacticalStockPolymer", principled=True)
    vec = MV.obj_vec(nt, hero_root)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1350.0
    nt.links.new(vec, vor.inputs["Vector"])
    h_peb = MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=MV.noise(nt, vec, 720.0, detail=8.0, rough=0.68).outputs["Fac"], b_sock=vor.outputs["Distance"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.030
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.005, 0.006, 0.007, 1.0), (0.013, 0.014, 0.016, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h_peb, 0.2, 0.8, 0.48, 0.56), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.26), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, h_peb, bsdf, 0.52, 0.00055)
    return mat


def _build_tactical_paracord(env_root: Any) -> bpy.types.Material:
    """High-visibility braided safety-orange & charcoal-black remote firing lanyard cord."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_TacticalParacord", principled=True)
    vec = MV.obj_vec(nt, env_root)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "DIAGONAL"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 48.0, 1.2
    nt.links.new(vec, wv.inputs["Vector"])
    br = MV.noise(nt, vec, 480.0, detail=6.0, rough=0.68).outputs["Fac"]
    stripe = MV.map_range(nt, wv.outputs["Fac"], 0.36, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", stripe, (0.012, 0.013, 0.015, 1.0), (0.94, 0.22, 0.012, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.78), (("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight", "Sheen"), 0.38)))
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=br, b_sock=wv.outputs["Fac"]), bsdf, 0.55, 0.0007)
    return mat


def _enhance_gritty_wet_mud(mat: Any, ref_root: Any, wet_coat: float = 0.84, coat_rough: float = 0.10) -> None:
    """Gritty 2K wet mud PBR: dark wet brown soil `(0.055,0.030,0.014)` + glossy wet Clearcoat & micro-grit bump."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    ov = MV.obj_vec(nt, ref_root)
    lump = MV.domain_warp_noise(nt, MV.obj_vec(nt, ref_root, (24.0, 24.0, 24.0)), 2.2, 0.34, 6.8, detail=8.0, rough=0.72, dist=0.36)
    grit = MV.noise(nt, ov, 420.0, detail=9.0, rough=0.80).outputs["Fac"]
    puddle = MV.noise(nt, ov, 20.0, detail=5.0, rough=0.58).outputs["Fac"]
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, grit, 0.25, 0.80, 0.0, 1.0), (0.022, 0.012, 0.005, 1.0), (0.060, 0.035, 0.018, 1.0), a_sock=src), bc)
    for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
    r_fac = MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=puddle, b_sock=grit)
    nt.links.new(MV.map_range(nt, r_fac, 0.18, 0.84, 0.20, 0.40, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(MV.map_range(nt, puddle, 0.30, 0.72, wet_coat * 0.55, wet_coat, "SMOOTHSTEP"), bsdf.inputs["Coat Weight"])
    if "Coat Roughness" in bsdf.inputs:
        nt.links.new(MV.map_range(nt, puddle, 0.30, 0.72, coat_rough + 0.08, coat_rough, "SMOOTHSTEP"), bsdf.inputs["Coat Roughness"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if prev_n: nt.links.remove(bsdf.inputs["Normal"].links[0])
    n1 = MV.add_bump(nt, lump, None, 0.72, 0.0036, prev_n)
    MV.add_bump(nt, grit, bsdf, 0.84, 0.0012, n1)


def _add_rupture_base_char(mat: Any, hero_root: Any) -> None:
    """Scorched soot & heat-blued iridescent temper (straw -> purple -> blue -> soot) gated by `VFX_Char_Progress`."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    bc = bsdf.inputs["Base Color"]
    if not bc.is_linked: return
    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
    prog = MV.val_node(nt, "VFX_Char_Progress", 0.0)
    vec, sep = MV.obj_vec(nt, hero_root), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    soot_n = MV.noise(nt, vec, 85.0, detail=6.0, rough=0.68).outputs["Fac"]
    # Peel zone local X is [0.360..0.500] (world 0.280..0.420): straw -> violet -> temper blue -> charred soot tips
    u_x = MV.map_range(nt, MV.math_n(nt, "ADD", sep.outputs["X"], MV.map_range(nt, soot_n, 0.0, 1.0, -0.020, 0.020)), 0.352, 0.488, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.00, (0.045, 0.050, 0.060, 1.0)
    cr.elements[1].position, cr.elements[1].color = 0.24, (0.38, 0.24, 0.07, 1.0)   # heat-temper straw gold
    cr.elements.new(0.46).color = (0.20, 0.06, 0.34, 1.0)                          # iridescent temper purple
    cr.elements.new(0.68).color = (0.04, 0.14, 0.42, 1.0)                          # heat-blued steel
    cr.elements.new(0.88).color = (0.008, 0.008, 0.010, 1.0)                       # scorched carbon soot
    nt.links.new(u_x, ramp.inputs["Fac"])
    m_tot = MV.math_n(nt, "MULTIPLY", prog, MV.map_range(nt, u_x, 0.02, 0.22, 0.0, 0.92, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", m_tot, (0.045, 0.050, 0.060, 1.0), (0.01, 0.01, 0.01, 1.0), a_sock=src, b_sock=ramp.outputs["Color"]), bc)


def _enhance_cloth_pbr(mat: Any, ref_root: Any, fold_scale: float, r_lo: float, r_hi: float, coarse_weave: float = 0.0) -> None:
    """Layer macro cloth folds, seam AO, matte roughness (`0.80..0.94`) & optional coarse burlap crosshatch weave."""
    nt, bsdf = mat.node_tree, _find_bsdf(mat)
    vec = MV.obj_vec(nt, ref_root)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.12
    fold = MV.domain_warp_noise(nt, vec, fold_scale * 0.4, 0.25, fold_scale, detail=6.0, rough=0.62, dist=0.22)
    bc = bsdf.inputs["Base Color"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    if prev_n: nt.links.remove(bsdf.inputs["Normal"].links[0])
    if coarse_weave > 1e-3:
        wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        wx.wave_type, wx.bands_direction, wy.wave_type, wy.bands_direction = "BANDS", "X", "BANDS", "Y"
        for w in (wx, wy):
            w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = coarse_weave, 1.1, 3.0
            nt.links.new(vec, w.inputs["Vector"])
        weave = MV.math_n(nt, "MULTIPLY", wx.outputs["Fac"], wy.outputs["Fac"], clamp=True)
        if bc.is_linked:
            src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
            w_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, weave, 0.10, 0.80, 0.38, 1.0), (0.04, 0.025, 0.012, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=src)
            nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.012, 0.009, 0.006, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=w_col), bc)
        prev_n = MV.add_bump(nt, weave, None, 0.88, 0.0038, prev_n)
    elif bc.is_linked:
        src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.008, 0.009, 0.010, 1.0), (1.0, 1.0, 1.0, 1.0), b_sock=src), bc)
    for lk in list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
    nt.links.new(MV.map_range(nt, fold, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    MV.add_bump(nt, fold, bsdf, 0.42, 0.0036, prev_n)


def _build_blackened_chamber(hero_root: Any) -> bpy.types.Material:
    """Ultra-matte carbon-fouled breech/chamber interior so brass cartridge & molten ignition pop."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_BlackenedChamber", principled=True)
    soot = MV.noise(nt, MV.obj_vec(nt, hero_root), 260.0, detail=7.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", soot, (0.006, 0.006, 0.008, 1.0), (0.014, 0.015, 0.018, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, soot, 0.2, 0.8, 0.84, 0.94), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.15), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, soot, bsdf, 0.28, 0.00025)
    return mat


def _build_powder_grains(hero_root: Any) -> bpy.types.Material:
    """Matte dark charcoal extruded .308 powder grains (`Rough 0.75`) igniting into AgX molten amber-orange fire."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MudPlug_PowderGrains", principled=True)
    vec = MV.obj_vec(nt, hero_root)
    flakes = MV.noise(nt, vec, 520.0, detail=8.0, rough=0.70, dist=0.25).outputs["Fac"]
    pockets = MV.noise(nt, vec, 115.0, detail=5.0, rough=0.65).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", flakes, (0.012, 0.013, 0.015, 1.0), (0.028, 0.028, 0.032, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, flakes, 0.2, 0.8, 0.70, 0.82), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.08), (("Specular IOR Level", "Specular"), 0.24)))
    glow_v = MV.val_node(nt, "Powder_Ignite_Glow", 0.0)
    # High-contrast fiery pockets: ~55% dark charcoal grains contrasting with bright molten amber-orange embers!
    hot = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=pockets, b_sock=flakes), 0.46, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", hot, (1.0, 0.30, 0.004, 1.0), (1.0, 0.64, 0.028, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", glow_v, hot), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, flakes, bsdf, 0.65, 0.0005)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build full Day-1 2K PBR + AgX VFX material library for S2-30 `what-happens-plug-gun-barrel-mud`."""
    r_hero, r_env, aid = MV.pick_root(local_roots, "rifle", "hero"), MV.pick_root(local_roots, "env", "range", "hero"), C.ASSET_IDS
    gunmetal = _pbr("Mat_MudPlug_GunmetalBarrel", aid["pbr_gun_steel"], 3.8, r_hero, 0.65, 0.84, (0.045, 0.050, 0.060, 1.0),
                    bsdf_tweaks=((("Metallic",), 0.90), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.04)))
    _add_gunmetal_edge_wear(gunmetal, r_hero)
    anodized_scope = _pbr("Mat_MudPlug_AnodizedScope", aid["pbr_gun_steel"], 4.6, r_hero, 0.45, 0.60, (0.026, 0.029, 0.036, 1.0),
                          bsdf_tweaks=((("Metallic",), 0.90), (("Roughness",), 0.24), (("Anisotropic",), 0.42), (("Coat Weight", "Clearcoat"), 0.04)))
    _add_gunmetal_edge_wear(anodized_scope, r_hero)
    peel_charred = _pbr("Mat_MudPlug_PeelSteelCharred", aid["pbr_gun_steel"], 3.8, r_hero, 0.65, 0.84, (0.045, 0.050, 0.060, 1.0),
                        bsdf_tweaks=((("Metallic",), 0.90), (("Anisotropic",), 0.48), (("Coat Weight", "Clearcoat"), 0.04)))
    _add_gunmetal_edge_wear(peel_charred, r_hero); _add_rupture_base_char(peel_charred, r_hero)
    rifled_bore = _pbr("Mat_MudPlug_RifledBoreSteel", aid["pbr_brushed_metal"], 6.0, r_hero, 0.55, 0.85, (0.12, 0.135, 0.155, 1.0),
                       bsdf_tweaks=((("Metallic",), 0.90), (("Anisotropic",), 0.54), (("Coat Weight", "Clearcoat"), 0.0)))
    cnc_bevel = _pbr("Mat_MudPlug_CNCCutawayBevel", aid["pbr_cnc_cutaway"], 7.5, r_hero, 0.45, 0.72, (0.26, 0.29, 0.34, 1.0),
                     strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.92), (("Roughness",), 0.26), (("Anisotropic",), 0.50), (("Coat Weight", "Clearcoat"), 0.0)))
    brass_308 = _pbr("Mat_MudPlug_BrassCartridge308", aid["pbr_brushed_metal"], 8.5, r_hero, 0.30, 0.32, (0.94, 0.66, 0.16, 1.0),
                     bsdf_tweaks=((("Metallic",), 0.96), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    copper_308 = _pbr("Mat_MudPlug_CopperBullet308", aid["pbr_copper_jacket"], 9.0, r_hero, 0.40, 0.42, (0.90, 0.42, 0.22, 1.0),
                      bsdf_tweaks=((("Metallic",), 0.95), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.12)))
    wet_mud_plug = _pbr("Mat_MudPlug_WetMudPlug", aid["pbr_mud_plug"], 14.0, r_env, 1.35, 0.70, (0.058, 0.033, 0.016, 1.0),
                        bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.42)))
    _enhance_gritty_wet_mud(wet_mud_plug, r_env, wet_coat=0.85, coat_rough=0.10)
    splattered_mud = _pbr("Mat_MudPlug_SplatteredRangeMud", aid["pbr_wet_mud"], 6.0, r_env, 1.30, 0.76, (0.054, 0.030, 0.014, 1.0),
                          bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.34)))
    _enhance_gritty_wet_mud(splattered_mud, r_env, wet_coat=0.42, coat_rough=0.22)
    vise_od = _pbr("Mat_MudPlug_ViseODGreen", aid["pbr_vise_olive"], 3.2, r_hero, 0.75, 0.86, (0.12, 0.15, 0.09, 1.0), bsdf_tweaks=((("Coat Weight", "Clearcoat"), 0.08), (("Coat Roughness", "Clearcoat Roughness"), 0.30)))
    bench_wood = _pbr("Mat_MudPlug_BenchWood", aid["pbr_wood_bench"], 1.35, r_env, 0.85, 1.12, (0.20, 0.125, 0.075, 1.0), bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.06), (("Coat Roughness", "Clearcoat Roughness"), 0.38)))
    burlap_sandbag = _pbr("Mat_MudPlug_BurlapSandbag", aid["pbr_sandbag"], 1.65, r_env, 1.90, 1.15, (0.26, 0.19, 0.11, 1.0), strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0), (("Sheen Weight", "Sheen"), 0.48), (("Sheen Roughness",), 0.65)))
    _enhance_cloth_pbr(burlap_sandbag, r_env, 9.5, 0.86, 0.95, coarse_weave=44.0)
    concrete_pad = _pbr("Mat_MudPlug_ConcretePad", aid["pbr_concrete_pad"], 1.85, r_env, 1.25, 1.08, (0.58, 0.56, 0.54, 1.0), bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.0)))
    wet_berm_rocks = _pbr("Mat_MudPlug_WetBermRocks", aid["pbr_proving_ground"], 0.38, r_env, 0.95, 0.84, (0.44, 0.35, 0.26, 1.0), bsdf_tweaks=((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    muddy_ground = _pbr("Mat_MudPlug_MuddyRangeGround", aid["pbr_wet_mud"], 0.42, r_env, 0.92, 0.72, (0.30, 0.19, 0.11, 1.0), bsdf_tweaks=((("Metallic",), 0.0),))
    _add_puddle_wet_coat(muddy_ground, r_env)
    cardboard_target = _pbr("Mat_MudPlug_CardboardTarget", aid["pbr_sandbag"], 3.8, r_env, 0.35, 1.20, (0.58, 0.43, 0.26, 1.0), strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0),))
    # Resolve-calibrated 2K PBR fabrics (2.6x linen, 2.4x denim -> crisp weave at 1080p): dark olive-drab shirt & weathered dark indigo jeans
    op_shirt = _pbr("Mat_Op_TacticalRangeShirt", aid["pbr_shirt_cloth"], 2.6, None, 1.35, 1.05, (0.072, 0.064, 0.020, 1.0), box_projection=True, box_blend=0.25, strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level",), 0.12)))
    op_pants = _pbr("Mat_Op_RangeDenimTrousers", aid["pbr_pants_denim"], 2.4, None, 1.40, 1.08, (0.50, 0.58, 0.72, 1.0), box_projection=True, box_blend=0.25, strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level",), 0.12)))
    op_boots = _pbr("Mat_Op_LeatherRangeBoots", aid["pbr_boots_leather"], 12.0, None, 1.75, 1.15, None, box_projection=True, box_blend=0.25, strip_keys=("metallic",), bsdf_tweaks=((("Metallic",), 0.0), (("Specular IOR Level",), 0.20), (("Coat Weight", "Clearcoat"), 0.0)))

    mats: dict[str, bpy.types.Material] = {
        "gunmetal_barrel": gunmetal, "anodized_scope_metal": anodized_scope, "peel_steel_charred": peel_charred,
        "rifled_bore_steel": rifled_bore, "cnc_cutaway_bevel": cnc_bevel, "brass_cartridge_308": brass_308,
        "copper_bullet_308": copper_308, "wet_mud_plug": wet_mud_plug, "splattered_range_mud": splattered_mud,
        "vise_od_green": vise_od, "ballistic_shield_glass": _build_polycarbonate_shield(r_env),
        "ballistic_shield_edge": _build_polycarbonate_edge(), "bench_wood": bench_wood, "burlap_sandbag": burlap_sandbag,
        "concrete_pad": concrete_pad, "wet_berm_rocks": wet_berm_rocks, "muddy_range_ground": muddy_ground,
        "brand_stencil_matte": _build_brand_stencil_matte(r_hero), "tactical_stock_polymer": _build_tactical_stock_polymer(r_hero),
        "tactical_paracord": _build_tactical_paracord(r_env), "blackened_chamber": _build_blackened_chamber(r_hero),
        "cardboard_target": cardboard_target, "powder_grains": _build_powder_grains(r_hero),
        "op_shirt_cloth": op_shirt, "op_pants_denim": op_pants, "op_boots_leather": op_boots,
    }
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
