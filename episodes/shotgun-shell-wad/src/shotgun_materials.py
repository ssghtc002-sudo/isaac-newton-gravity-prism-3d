"""shotgun_materials.py — V19 AgX Photoreal PBR for Episode #4 `shotgun-shell-wad` (Blender 5.3.0, <= 240 lines).

Solid dark parkerized/blued shotgun steel (`albedo 0.022..0.042`), honed dark-chrome smoothbore wall,
CNC silver cutaway rim, matte charcoal-black ribbed VDI-30 pebbled polymer fore-end (`albedo 0.014..0.024`),
blackened FCG pocket cavity, translucent ruby hull, 4-petal HDPE wad & molten AgX VFX via `shotgun_mat_vfx`.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import shotgun_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3


def _voronoi_smooth_f1(nt: Any, vec: Any, scale: float, smoothness: float = 0.24) -> Any:
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature = "SMOOTH_F1"
    vn.inputs["Scale"].default_value = float(scale)
    if "Smoothness" in vn.inputs:
        vn.inputs["Smoothness"].default_value = float(smoothness)
    nt.links.new(vec, vn.inputs["Vector"])
    return vn.outputs["Distance"]


def _build_receiver_steel(hero: Any, name: str = "Mat_Shotgun_Receiver_Steel") -> bpy.types.Material:
    """Authentic dark parkerized/blued shotgun steel (`albedo 0.022..0.042`, local AO, tight micro-chamfer wear)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, hero)
    grain = MV.noise(nt, vec, 860.0, detail=9.0, rough=0.68).outputs["Fac"]
    oil = MV.noise(nt, vec, 34.0, detail=5.0, rough=0.58, dist=0.35).outputs["Fac"]
    brush = MV.noise(nt, MV.obj_vec(nt, hero, (16.0, 280.0, 280.0)), 3.2, detail=6.0, rough=0.56).outputs["Fac"]
    micro = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=grain, b_sock=brush)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    park_var = MV.mix_n(nt, "RGBA", oil, (0.022, 0.025, 0.030, 1.0), (0.040, 0.044, 0.052, 1.0))
    ao_col = MV.mix_n(
        nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.20, 0.94, 0.0, 1.0, "SMOOTHSTEP"),
        (0.010, 0.011, 0.014, 1.0), (0.032, 0.036, 0.042, 1.0), b_sock=park_var,
    )
    # High Pointiness threshold (>0.568) keeps flats rich dark parkerized steel (ZERO pale grey wash!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_n = MV.noise(nt, vec, 210.0, detail=7.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, geom.outputs["Pointiness"], 0.568, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip_n, 0.30, 0.84, 0.08, 0.30), clamp=True,
    )
    nt.links.new(MV.mix_n(nt, "RGBA", wear, (0.025, 0.028, 0.034, 1.0), (0.18, 0.20, 0.23, 1.0), a_sock=ao_col), bsdf.inputs["Base Color"])
    r_oil = MV.mix_n(nt, "FLOAT", 0.30, 0.5, 0.5, a_sock=micro, b_sock=oil)
    nt.links.new(MV.mix_n(nt, "FLOAT", wear, 0.36, 0.22, a_sock=MV.map_range(nt, r_oil, 0.20, 0.80, 0.29, 0.42)), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.42), (("Coat Weight", "Clearcoat"), 0.09), (("Coat Roughness", "Clearcoat Roughness"), 0.26)))
    MV.add_bump(nt, micro, bsdf, 0.085, 0.00018)
    return mat


def _build_blued_steel_dark(hero: Any) -> bpy.types.Material:
    """Dark parkerized/blued gunmetal steel (`linear 0.022..0.030, Metallic 0.88, Roughness 0.42-0.46, Coat 0.0`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Blued_Steel_Dark", principled=True)
    vec = MV.obj_vec(nt, hero)
    bead = MV.noise(nt, vec, 980.0, detail=8.0, rough=0.68).outputs["Fac"]
    macro = MV.noise(nt, vec, 42.0, detail=4.0, rough=0.56).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.016
    base_c = MV.mix_n(nt, "RGBA", macro, (0.019, 0.022, 0.027, 1.0), (0.026, 0.029, 0.035, 1.0))
    nt.links.new(
        MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
                 (0.009, 0.010, 0.013, 1.0), (0.022, 0.025, 0.030, 1.0), b_sock=base_c),
        bsdf.inputs["Base Color"],
    )
    nt.links.new(MV.map_range(nt, bead, 0.20, 0.80, 0.42, 0.46), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.16), (("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), (0.36, 0.40, 0.46, 1.0)), (("Coat Weight", "Clearcoat"), 0.0), (("Coat Roughness", "Clearcoat Roughness"), 0.50)))
    MV.add_bump(nt, bead, bsdf, 0.095, 0.00018)
    return mat


def _build_bore_steel(hero: Any) -> bpy.types.Material:
    """Dark carbon-fouled smoothbore interior (`Roughness 0.61-0.69`, `Coat 0.0`, ZERO golden mirror tube)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Bore_Steel", principled=True)
    hone = MV.noise(nt, MV.obj_vec(nt, hero, (12.0, 340.0, 340.0)), 3.8, detail=6.0, rough=0.58).outputs["Fac"]
    soot = MV.noise(nt, MV.obj_vec(nt, hero), 120.0, detail=6.0, rough=0.65).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.012
    nt.links.new(
        MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"),
                 (0.009, 0.010, 0.012, 1.0), (0.024, 0.027, 0.032, 1.0)),
        bsdf.inputs["Base Color"],
    )
    nt.links.new(MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=hone, b_sock=soot), 0.20, 0.80, 0.61, 0.69), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.78), (("Anisotropic",), 0.18), (("Specular IOR Level", "Specular"), 0.34), (("Specular Tint",), (0.34, 0.37, 0.42, 1.0)), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, hone, bsdf, 0.085, 0.00016)
    return mat


def _build_cutaway_silver(hero: Any) -> bpy.types.Material:
    """CNC-milled satin gunmetal-steel cross-section rim (crisp cool cutaway edge, ZERO champagne-gold glare)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Cutaway_Silver", principled=True)
    mill = MV.noise(nt, MV.obj_vec(nt, hero, (22.0, 420.0, 420.0)), 4.0, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.26, 0.29, 0.33, 1.0)), (("Metallic",), 0.92), (("Anisotropic",), 0.30), (("Specular Tint",), (0.55, 0.58, 0.64, 1.0)), (("Coat Weight", "Clearcoat"), 0.0)))
    nt.links.new(MV.map_range(nt, mill, 0.20, 0.80, 0.28, 0.36), bsdf.inputs["Roughness"])
    MV.add_bump(nt, mill, bsdf, 0.055, 0.00012)
    return mat


def _build_polymer_forend(hero: Any) -> bpy.types.Material:
    """Gritty dark charcoal-black VDI-30 pebbled polymer (`linear 0.015..0.028`, `Roughness 0.54`, crisp micro-bump)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Polymer_Forend", principled=True)
    vec = MV.obj_vec(nt, hero)
    peb_ns = MV.noise(nt, vec, 540.0, detail=8.0, rough=0.68).outputs["Fac"]
    peb_v = _voronoi_smooth_f1(nt, vec, 940.0, smoothness=0.18)
    macro = MV.noise(nt, vec, 38.0, detail=4.0, rough=0.54).outputs["Fac"]
    stipple = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=peb_ns, b_sock=peb_v), 0.22, 0.78, 0.0, 1.0)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.016
    base_p = MV.mix_n(nt, "RGBA", macro, (0.014, 0.016, 0.019, 1.0), (0.022, 0.024, 0.028, 1.0))
    nt.links.new(
        MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"),
                 (0.005, 0.006, 0.007, 1.0), (0.020, 0.022, 0.026, 1.0), b_sock=base_p),
        bsdf.inputs["Base Color"],
    )
    r_mix = MV.mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=macro, b_sock=stipple)
    nt.links.new(MV.map_range(nt, r_mix, 0.15, 0.85, 0.50, 0.58), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.26), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, stipple, bsdf, 0.58, 0.00060)
    return mat


def _build_shell_ruby_hull(hero: Any) -> bpy.types.Material:
    """Opaque deep crimson 12ga hull rim walls (`linear 0.28, 0.012, 0.008`, non-emissive, ZERO pink SSS/trans)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Shell_Ruby_Hull", principled=True)
    extrude = MV.noise(nt, MV.obj_vec(nt, hero, (2.2, 180.0, 180.0)), 3.2, detail=6.0, rough=0.54).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.28, 0.012, 0.008, 1.0)), (("Metallic",), 0.0), (("IOR",), 1.50), (("Transmission Weight", "Transmission"), 0.0), (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.36), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    nt.links.new(MV.map_range(nt, extrude, 0.2, 0.8, 0.30, 0.38), bsdf.inputs["Roughness"])
    MV.add_bump(nt, extrude, bsdf, 0.09, 0.00018)
    return mat


def _build_shell_hull_char(hero: Any) -> bpy.types.Material:
    """Charred dark matte carbon-black interior chamber wall (`albedo <= 0.016`, `Roughness 0.84`, ZERO pink glow)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Shell_Hull_Char", principled=True)
    soot = MV.noise(nt, MV.obj_vec(nt, hero), 180.0, detail=7.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", soot, (0.008, 0.008, 0.009, 1.0), (0.016, 0.015, 0.016, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, soot, 0.2, 0.8, 0.78, 0.90), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, soot, bsdf, 0.34, 0.00032)
    return mat


def _build_cast_lead_pellet() -> bpy.types.Material:
    """Dull satin cast-lead 00-buckshot (`linear 0.13, 0.135, 0.145`, `Metallic 0.82`, `Roughness 0.38-0.48`, pitted)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Buckshot_Pellet", principled=True)
    vec = MV.obj_vec(nt, None)
    oxide = MV.noise(nt, vec, 120.0, detail=6.0, rough=0.60).outputs["Fac"]
    pits = MV.noise(nt, vec, 400.0, detail=8.0, rough=0.68).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", oxide, (0.115, 0.120, 0.130, 1.0), (0.145, 0.150, 0.160, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, pits, 0.20, 0.80, 0.38, 0.48), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.82), (("Anisotropic",), 0.0), (("Specular IOR Level", "Specular"), 0.45), (("Specular Tint",), (0.62, 0.65, 0.68, 1.0)), (("Coat Weight", "Clearcoat"), 0.0)))
    MV.add_bump(nt, pits, bsdf, 0.22, 0.00022)
    return mat


def _build_machined_metal(
    name: str, hero: Any, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float,
    aniso: float, coat: float, coat_r: float, brush: VEC3, bump_s: float,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, brush), 3.4, detail=7.0, rough=0.56).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.62), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_r)))
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, bump_s, 0.00010)
    return mat


def _build_wad_polymer(hero: Any, rear_soot: bool = False) -> bpy.types.Material:
    """Translucent pearl-white molded HDPE shot-cup wad (`SSS 0.34`), optional rear powder-soot darkening."""
    name = "Mat_Shotgun_Wad_Gas_Seal" if rear_soot else "Mat_Shotgun_Wad_Polymer"
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero), 480.0, detail=6.0, rough=0.56).outputs["Fac"]
    if rear_soot:
        tc_g = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc_g.outputs["Generated"], sep.inputs["Vector"])
        soot_n = MV.noise(nt, tc_g.outputs["Generated"], 14.0, detail=6.0, rough=0.62).outputs["Fac"]
        soot_grad = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.map_range(nt, sep.outputs["X"], 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        soot_m = MV.math_n(nt, "MULTIPLY", soot_grad, MV.map_range(nt, soot_n, 0.22, 0.82, 0.44, 0.94), clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", soot_m, (0.92, 0.91, 0.87, 1.0), (0.14, 0.12, 0.10, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(MV.mix_n(nt, "FLOAT", soot_m, 0.31, 0.68), bsdf.inputs["Roughness"])
    else:
        MV.set_bsdf(bsdf, ((("Base Color",), (0.92, 0.91, 0.87, 1.0)),))
        nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, 0.28, 0.36), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.52), (("Subsurface Weight",), 0.34), (("Subsurface Radius",), (0.96, 0.92, 0.84)), (("Subsurface Scale",), 0.0042), (("Specular IOR Level", "Specular"), 0.50), (("Coat Weight", "Clearcoat"), 0.26), (("Coat Roughness", "Clearcoat Roughness"), 0.11)))
    MV.add_bump(nt, grain, bsdf, 0.032, 0.00009)
    return mat


def _build_powder_bed(hero: Any) -> bpy.types.Material:
    """Charcoal smokeless powder flakes with blazing AgX molten amber-gold ignition glow (`Powder_Ignite_Glow`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Powder_Bed", principled=True)
    vec = MV.obj_vec(nt, hero)
    flakes = MV.mix_n(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=MV.noise(nt, vec, 940.0, detail=10.0, rough=0.72, dist=0.35).outputs["Fac"], b_sock=MV.noise(nt, vec, 2150.0, detail=5.0, rough=0.60).outputs["Fac"])
    nt.links.new(MV.mix_n(nt, "RGBA", flakes, (0.022, 0.022, 0.026, 1.0), (0.048, 0.048, 0.054, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, flakes, 0.2, 0.8, 0.34, 0.48), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.42), (("Specular IOR Level", "Specular"), 0.48), (("Coat Weight", "Clearcoat"), 0.10), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "Powder_Ignite_Glow"
    val.outputs[0].default_value = 0.0
    hot = MV.map_range(nt, flakes, 0.26, 0.80, 0.38, 1.45, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", hot, (1.0, 0.45, 0.015, 1.0), (1.0, 0.80, 0.14, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], hot), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, flakes, bsdf, 0.68, 0.00058)
    return mat


def _build_highlight_metal(
    name: str, val_name: str, hero: Any, base_rgba: RGBA, r_lo: float, r_hi: float,
    metallic: float, em_rgba: RGBA, rim_bias: float = 0.42,
) -> bpy.types.Material:
    """Machined metal with Fresnel-weighted Zack D. Films warm gold diegetic highlight pulse (`ShaderNodeValue`)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, hero, (28.0, 260.0, 260.0)), 3.2, detail=6.0, rough=0.56).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), metallic), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.28), (("Coat Roughness", "Clearcoat Roughness"), 0.08)))
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, r_lo, r_hi), bsdf.inputs["Roughness"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    rim = MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, rim_bias, 1.25)
    val = nt.nodes.new("ShaderNodeValue")
    val.name = val_name
    val.outputs[0].default_value = 0.0
    bsdf.inputs["Emission Color"].default_value = em_rgba
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], rim), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, grain, bsdf, 0.035, 0.00010)
    return mat


def _build_brand_white(hero: Any) -> bpy.types.Material:
    """Crisp engraved titanium-white stencil (`Emission 0.34`) for `GOYAL S MO 12GA`."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Shotgun_Brand_White", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, hero), 720.0, detail=5.0, rough=0.55).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.95, 0.97, 0.99, 1.0)), (("Metallic",), 0.18), (("Roughness",), 0.24), (("Emission Color", "Emission"), (0.96, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.34)))
    MV.add_bump(nt, n, bsdf, 0.025, 0.00006)
    return mat


def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all AgX PBR, solid CNC cutaway barrel, FCG watchmaker metals, shell, wad & VFX materials."""
    hero, vfx_root = MV.pick_root(local_roots, "hero"), MV.pick_root(local_roots, "vfx")
    rec_steel = _build_receiver_steel(hero)
    blued_steel = _build_blued_steel_dark(hero)
    return {
        "receiver_steel": rec_steel,
        "barrel_steel": blued_steel,
        "blued_steel_dark": blued_steel,
        "bore_steel": _build_bore_steel(hero),
        "cutaway_silver": _build_cutaway_silver(hero),
        "polymer_forend": _build_polymer_forend(hero),
        "fcg_cavity_dark": _build_machined_metal("Mat_Shotgun_FCG_Cavity", hero, (0.006, 0.007, 0.009, 1.0), 0.55, 0.56, 0.68, 0.14, 0.0, 0.45, (160.0, 160.0, 160.0), 0.045),
        "trigger_highlight_steel": _build_highlight_metal("Mat_Shotgun_Trigger_Steel", "Trigger_Glow", hero, (0.14, 0.15, 0.17, 1.0), 0.20, 0.30, 0.94, (1.0, 0.56, 0.05, 1.0), rim_bias=0.48),
        "sear_gold_brass": _build_highlight_metal("Mat_Shotgun_Sear_Gold", "Sear_Glow", hero, (0.98, 0.72, 0.14, 1.0), 0.09, 0.16, 0.99, (1.0, 0.72, 0.12, 1.0), rim_bias=0.55),
        "hammer_steel": _build_machined_metal("Mat_Shotgun_Hammer_Steel", hero, (0.68, 0.72, 0.78, 1.0), 0.98, 0.13, 0.21, 0.34, 0.28, 0.07, (24.0, 260.0, 260.0), 0.026),
        "chrome_firing_pin": _build_machined_metal("Mat_Shotgun_Chrome_Pin", hero, (0.94, 0.96, 0.99, 1.0), 1.00, 0.04, 0.08, 0.18, 0.65, 0.02, (460.0, 18.0, 18.0), 0.008),
        "safety_red": _build_machined_metal("Mat_Shotgun_Safety_Red", hero, (0.68, 0.015, 0.012, 1.0), 0.05, 0.24, 0.32, 0.0, 0.38, 0.08, (200.0, 200.0, 200.0), 0.012),
        "shell_ruby_hull": _build_shell_ruby_hull(hero),
        "shell_hull_char": _build_shell_hull_char(hero),
        "brass_head": _build_machined_metal("Mat_Shotgun_Brass_Head", hero, (0.92, 0.68, 0.20, 1.0), 0.99, 0.08, 0.15, 0.22, 0.52, 0.035, (520.0, 14.0, 14.0), 0.016),
        "wad_polymer": _build_wad_polymer(hero, rear_soot=False),
        "wad_gas_seal": _build_wad_polymer(hero, rear_soot=True),
        "buckshot_pellet": _build_cast_lead_pellet(),
        "powder_bed": _build_powder_bed(hero),
        "brand_white": _build_brand_white(hero),
        **MV.build_vfx_materials(vfx_root, hero),
    }
