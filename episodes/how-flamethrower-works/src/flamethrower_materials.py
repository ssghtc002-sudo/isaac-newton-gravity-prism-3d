"""flamethrower_materials.py — Real 2K PBR & AgX Military Hardware Materials (Episode #09, Blender 5.3, <= 346 lines)."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import flamethrower_contract as C
import flamethrower_mat_vfx as MV

RGBA, VEC3 = MV.RGBA, MV.VEC3
DARK_SHEEN: RGBA = (0.04, 0.045, 0.055, 1.0)
DARK_SPEC: RGBA = (0.24, 0.26, 0.30, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"; tex.image = img
    if box: tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"]); return tex


def _wire_pbr_core(
    nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *,
    box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float],
    metallic_val: float, norm_str: float, ao_mix: float = 0.55,
) -> tuple[Any, Any]:
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(t_alb.outputs["Color"], mx.inputs[6]); base_sock = mx.outputs[2]
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        mx_ao = nt.nodes.new("ShaderNodeMix"); mx_ao.data_type, mx_ao.blend_type, mx_ao.inputs[0].default_value = "RGBA", "MULTIPLY", ao_mix
        nt.links.new(base_sock, mx_ao.inputs[6]); nt.links.new(t_ao.outputs["Color"], mx_ao.inputs[7]); base_sock = mx_ao.outputs[2]
    if "roughness" in maps:
        r_sock = MV.map_range(nt, _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box).outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 110.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        nt.links.new(MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.08), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            h = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"])
            MV.add_bump(nt, h, bsdf, norm_str * 0.45, 0.0012)
    return base_sock, r_sock


def _build_weathered_dark_metal(
    name: str, root: Any, scale: VEC3, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, fallback_rgba: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float],
    metallic: float, norm_str: float, spec_tint: RGBA, sheen_tint: RGBA, aniso: float,
    wear_max: float = 0.36, gritty: bool = False, spec_level: float = 0.46,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, scale)
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec), vec, box=True, tint=tint,
        fallback_rgba=fallback_rgba, rough_range=rough_rng, metallic_val=metallic, norm_str=norm_str, ao_mix=0.62 if gritty else 0.50,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.026
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (fallback_rgba[0] * 0.45, fallback_rgba[1] * 0.45, fallback_rgba[2] * 0.45, 1.0)
    ao_col = MV.mix_n(nt, "RGBA", ao_fac, dark_c, fallback_rgba, b_sock=base_s)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 165.0, detail=6.0, rough=0.64).outputs["Fac"]
    brk = MV.noise(nt, vec, 28.0, detail=5.0, rough=0.60).outputs["Fac"]
    chip_m = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", chip, brk, clamp=True), 0.24, 0.52, 0.0, wear_max, "SMOOTHSTEP")
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.570, 0.640, 0.0, 1.0, "SMOOTHSTEP"), chip_m, clamp=True)
    if gritty:
        streak = MV.noise(nt, MV.obj_vec(nt, root, (4.8, 4.8, 0.46)), 11.5, detail=6.5, rough=0.68).outputs["Fac"]
        grit = MV.mix_n(nt, "FLOAT", 0.54, 0.5, 0.5, a_sock=streak, b_sock=chip)
        nt.links.new(MV.mix_n(nt, "FLOAT", 0.60, 0.45, 0.45, a_sock=rough_s, b_sock=MV.map_range(nt, grit, 0.20, 0.80, rough_rng[0], rough_rng[1])), bsdf.inputs["Roughness"])
        nt.links.new(MV.mix_n(nt, "FLOAT", wear, metallic, 0.90), bsdf.inputs["Metallic"])
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, MV.noise(nt, vec, 185.0, detail=7.0, rough=0.68).outputs["Fac"], bsdf, 0.26, 0.0011, normal_in=prev_n)
        ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, streak, 0.22, 0.70, 0.0, 0.58, "SMOOTHSTEP"), fallback_rgba, (0.009, 0.012, 0.006, 1.0), a_sock=ao_col)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_level), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.72), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_tank_cut(root: Any) -> bpy.types.Material:
    """Bright CNC-machined brushed steel (`Metallic 0.96, Rough 0.16..0.24`) for cut bevel rims, dip-tube, spring & pins."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Tank_Cut", principled=True)
    mill = MV.noise(nt, MV.obj_vec(nt, root, (24.0, 280.0, 280.0)), 3.6, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.46, 0.49, 0.54, 1.0)), (("Metallic",), 0.96), (("Anisotropic",), 0.52),
        (("Specular IOR Level", "Specular"), 0.52), (("Specular Tint",), (0.64, 0.68, 0.74, 1.0)),
        (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    nt.links.new(MV.map_range(nt, mill, 0.20, 0.80, 0.16, 0.24), bsdf.inputs["Roughness"])
    MV.add_bump(nt, mill, bsdf, 0.08, 0.00018)
    return mat


def _build_oiled_bore(root: Any) -> bpy.types.Material:
    """Dark oiled machined gunmetal bore & inner tank lining (`Base 0.048..0.095, Metallic 0.92, Rough 0.20..0.36`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Oiled_Bore", principled=True)
    hone = MV.noise(nt, MV.obj_vec(nt, root, (6.0, 190.0, 190.0)), 4.2, detail=6.5, rough=0.56).outputs["Fac"]
    oil = MV.noise(nt, MV.obj_vec(nt, root, (9.0, 9.0, 9.0)), 6.5, detail=5.5, rough=0.60).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.045
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.14, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, oil, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.042, 0.048, 0.056, 1.0), (0.092, 0.082, 0.068, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", ao_fac, (0.012, 0.014, 0.018, 1.0), (0.05, 0.05, 0.06, 1.0), b_sock=col), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=hone, b_sock=oil), 0.18, 0.82, 0.20, 0.36), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.92), (("Anisotropic",), 0.56), (("Specular IOR Level", "Specular"), 0.48),
        (("Specular Tint",), (0.55, 0.52, 0.48, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.08),
    ))
    MV.add_bump(nt, hone, bsdf, 0.10, 0.00022)
    return mat


def _build_cutaway_glass() -> bpy.types.Material:
    """Crystal-clear single-sided cutaway sight glass (`Backfacing -> Transparent`, `Rough 0.018`, `Shadow Bypass`)."""
    mat, nt, out = MV.new_mat("Mat_FT_Cutaway_Glass")
    geom, fr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.48
    tr, gl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.94, 0.97, 1.0, 1.0), 0.018
    front = MV.math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True)
    ref_fac = MV.math_n(nt, "MULTIPLY", front, MV.math_n(nt, "MULTIPLY", fr.outputs["Fac"], v1=0.20, clamp=True), clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(ref_fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_brass_valve(root: Any) -> bpy.types.Material:
    """Machined brushed military brass (`Metallic 0.96, Rough 0.19..0.29, Aniso 0.56`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Brass_Valve", principled=True)
    vec = MV.obj_vec(nt, root, (4.0, 12.0, 12.0))
    lathe = MV.noise(nt, MV.obj_vec(nt, root, (8.0, 220.0, 220.0)), 4.0, detail=6.0, rough=0.54).outputs["Fac"]
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal048B", ("ambientcg", "Metal058A")), vec, box=True,
        tint=(0.72, 0.52, 0.20, 1.0), fallback_rgba=(0.64, 0.46, 0.16, 1.0),
        rough_range=(0.19, 0.29), metallic_val=0.96, norm_str=0.38, ao_mix=0.45,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.018
    grime = MV.noise(nt, vec, 90.0, detail=6.0, rough=0.64).outputs["Fac"]
    oil_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.86, 1.0, 0.0, "SMOOTHSTEP"),
                      MV.map_range(nt, grime, 0.28, 0.82, 0.25, 0.82), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", oil_m, (0.64, 0.46, 0.16, 1.0), (0.12, 0.08, 0.03, 1.0), a_sock=base_s), bsdf.inputs["Base Color"])
    r_lathe = MV.mix_n(nt, "FLOAT", 0.38, 0.22, 0.22, a_sock=rough_s, b_sock=MV.map_range(nt, lathe, 0.20, 0.80, 0.19, 0.29))
    nt.links.new(MV.mix_n(nt, "FLOAT", oil_m, 0.24, 0.34, a_sock=r_lathe), bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.96
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.56), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), (0.92, 0.74, 0.36, 1.0)),
        (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, lathe, bsdf, 0.10, 0.00022, normal_in=prev_n)
    return mat


def _build_gel_fuel(root: Any, name: str = "Mat_FT_Gel_Fuel", vol_density: float = 5.0, deep: bool = False, wand_barrel: bool = False) -> bpy.types.Material:
    """True translucent rich honey-amber napalm (`Trans 0.92..0.96, IOR 1.46..1.48, Rough 0.024..0.08` + Beer-Lambert VolumeAbsorption)."""
    mat, nt, bsdf, out = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, (6.0, 6.0, 6.0) if wand_barrel else ((9.5, 9.5, 9.5) if deep else (4.4, 4.4, 4.4)))
    swirl = MV.domain_warped_noise(nt, vec, 5.2, 0.09, 12.5, detail=5.5, rough=0.50, dist=0.80)
    c_lo = (0.28, 0.072, 0.004, 1.0) if wand_barrel else ((0.32, 0.075, 0.005, 1.0) if deep else (0.84, 0.36, 0.026, 1.0))
    c_hi = (0.38, 0.110, 0.008, 1.0) if wand_barrel else ((0.48, 0.135, 0.010, 1.0) if deep else (0.94, 0.48, 0.052, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, swirl, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, swirl, 0.20, 0.80, 0.032 if wand_barrel else (0.040 if deep else 0.024), 0.052 if wand_barrel else (0.080 if deep else 0.040)), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.46 if wand_barrel else (1.48 if deep else 1.47)),
        (("Transmission Weight", "Transmission"), 0.95 if wand_barrel else (0.92 if deep else 0.96)),
        (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.50 if wand_barrel else (0.58 if deep else 0.54)),
        (("Specular Tint",), (1.0, 1.0, 1.0, 1.0) if wand_barrel else (1.0, 0.56, 0.10, 1.0)),
        (("Coat Weight", "Clearcoat"), 1.00 if (deep or wand_barrel) else 0.72), (("Coat Roughness", "Clearcoat Roughness"), 0.025 if wand_barrel else (0.030 if deep else 0.024)),
        (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Emission Strength",), 0.0),
    ))
    MV.add_bump(nt, swirl, bsdf, 0.038 if wand_barrel else (0.11 if deep else 0.05), 0.0004 if wand_barrel else (0.0007 if deep else 0.0005))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.48, 0.13, 0.008, 1.0) if wand_barrel else ((0.62, 0.18, 0.012, 1.0) if deep else (0.94, 0.54, 0.08, 1.0)))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.45, 0.12, 0.010, 1.0) if wand_barrel else ((0.70, 0.18, 0.008, 1.0) if deep else (0.78, 0.28, 0.03, 1.0))
    va.inputs["Density"].default_value = float(vol_density)
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gel_bubble() -> bpy.types.Material:
    """True refractive 3D air bubbles suspended inside IOR-1.47 honey-amber gel (`IOR 1.005`, ZERO white dots!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_FT_Gel_Bubble", principled=True)
    MV.set_bsdf(bsdf, (
        (("Base Color",), (1.0, 0.84, 0.46, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.015),
        (("IOR",), 1.005), (("Transmission Weight", "Transmission"), 0.98), (("Specular IOR Level", "Specular"), 0.24),
        (("Coat Weight", "Clearcoat"), 0.12), (("Coat Roughness", "Clearcoat Roughness"), 0.02),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(1.0, 0.86, 0.50, 1.0))
    return mat


def _build_braided_hose(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Braided_Hose", principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for w, ang in ((w1, 0.785), (w2, -0.785)):
        w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "DIAGONAL", "SIN"
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 145.0, 1.0
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (ang, 0.0, ang)
        nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
    weave = MV.math_n(nt, "MAXIMUM", w1.outputs["Fac"], w2.outputs["Fac"], clamp=True)
    h = MV.mix_n(nt, "FLOAT", 0.22, 0.5, 0.5, a_sock=weave, b_sock=MV.noise(nt, vec, 320.0, detail=6.0, rough=0.68).outputs["Fac"])
    nt.links.new(MV.mix_n(nt, "RGBA", h, (0.005, 0.0055, 0.006, 1.0), (0.014, 0.015, 0.017, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h, 0.15, 0.85, 0.60, 0.78), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, h, bsdf, 0.72, 0.0014)
    return mat


def _build_tactical_grip(root: Any) -> bpy.types.Material:
    """Deep dark charcoal VDI-30 pebbled polymer grip (`IOR 1.49`, `Noise + Voronoi SMOOTH_F1 -> Bump 0.0005m`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Tactical_Grip", principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 920.0
    nt.links.new(vec, vor.inputs["Vector"])
    micro = MV.noise(nt, vec, 1400.0, detail=6.0, rough=0.68).outputs["Fac"]
    pebble = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=micro)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    base_c = MV.mix_n(nt, "RGBA", pebble, (0.0028, 0.0031, 0.0036, 1.0), (0.0092, 0.0098, 0.0112, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.0014, 0.0015, 0.0018, 1.0), (0.009, 0.009, 0.010, 1.0), b_sock=base_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, pebble, 0.14, 0.86, 0.44, 0.64), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.11), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, pebble, bsdf, 0.45, 0.0005)
    return mat


def _build_concrete_wall(wall_root: Any) -> bpy.types.Material:
    """Weathered concrete monolith + bold rising blackened scorch halo centered at (WALL_X, 0, WALL_HIT_Z)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Concrete_Wall", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("polyhaven", "concrete_wall_006", ("polyhaven", "concrete_floor_worn_001")),
        tc.outputs["UV"], box=False, tint=(0.54, 0.56, 0.58, 1.0), fallback_rgba=(0.28, 0.29, 0.31, 1.0),
        rough_range=(0.74, 0.90), metallic_val=0.0, norm_str=0.88, ao_mix=0.55,
    )
    w_vec = MV.vmath(nt, "SUBTRACT", tc.outputs["Object"], vec1=(C.WALL_X, 0.0, C.WALL_HIT_Z))
    warp = MV.noise(nt, MV.vmath(nt, "MULTIPLY", w_vec, vec1=(1.0, 1.45, 0.50)), 2.1, detail=6.5, rough=0.68).outputs["Color"]
    w_off = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", warp, vec1=(0.5, 0.5, 0.5)), scale=0.46)
    p_wake = MV.vmath(nt, "ADD", MV.vmath(nt, "MULTIPLY", MV.vmath(nt, "SUBTRACT", w_vec, vec1=(0.0, 0.0, 0.82)), vec1=(1.0, 1.05, 0.46)), s1=w_off)
    d_rad = MV.vmath(nt, "LENGTH", MV.vmath(nt, "ADD", MV.vmath(nt, "MULTIPLY", w_vec, vec1=(1.0, 0.85, 0.90)), s1=w_off))
    raw_soot = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, MV.vmath(nt, "LENGTH", p_wake), 0.28, 1.24, 0.94, 0.0, "SMOOTHSTEP"), MV.map_range(nt, d_rad, 0.34, 1.26, 0.96, 0.0, "SMOOTHSTEP"), clamp=True)
    val_sc = nt.nodes.new("ShaderNodeValue"); val_sc.name, val_sc.outputs[0].default_value = "Scorch_Strength", 0.0
    soot_amt = MV.math_n(nt, "MULTIPLY", raw_soot, val_sc.outputs[0], clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", soot_amt, v1=0.88, clamp=True), (0.28, 0.29, 0.31, 1.0), (0.010, 0.010, 0.010, 1.0), a_sock=base_s), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", soot_amt, 0.84, 0.92, a_sock=rough_s), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "FLOAT", soot_amt, 0.24, 0.03), bsdf.inputs["Specular IOR Level"])
    MV.set_bsdf(bsdf, ((("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01), (("Sheen Roughness",), 0.88), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_gravel_ground(env_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Gravel_Ground", principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s, _ = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("polyhaven", "aerial_rocks_04", ("polyhaven", "sandy_gravel_02")), mp.outputs["Vector"], box=False,
        tint=(0.72, 0.56, 0.40, 1.0), fallback_rgba=(0.24, 0.19, 0.14, 1.0),
        rough_range=(0.74, 0.94), metallic_val=0.0, norm_str=0.92, ao_mix=0.55,
    )
    if base_s is not None:
        macro_n = MV.noise(nt, MV.obj_vec(nt, env_root), 0.14, detail=5.0, rough=0.60).outputs["Fac"]
        soil_tint = MV.mix_n(nt, "RGBA", MV.map_range(nt, macro_n, 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.76, 0.62, 0.48, 1.0), (1.16, 0.96, 0.78, 1.0))
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(base_s, mx.inputs[6]); nt.links.new(soil_tint, mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.86), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_gold_highlight(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Gold_Highlight", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, root, (16.0, 200.0, 200.0)), 3.2, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.82, 0.58, 0.16, 1.0)), (("Metallic",), 0.96), (("Anisotropic",), 0.46), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, 0.18, 0.26), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.05, 0.00014)
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Stencil_Brand", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, root), 560.0, detail=5.0, rough=0.58).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.86, 0.85, 0.80, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.84),
        (("Specular IOR Level", "Specular"), 0.10), (("Emission Color", "Emission"), (0.86, 0.85, 0.80, 1.0)),
        (("Emission Strength",), 0.04), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN),
    ))
    MV.add_bump(nt, n, bsdf, 0.04, 0.00008)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all Episode #09 2K PBR hardware/range materials and merge AgX VFX shaders."""
    roots = local_roots or {}
    hero, tank = MV.pick_root(roots, "hero", "wand"), MV.pick_root(roots, "backpack", "tank", "hero")
    wand, wall, env = MV.pick_root(roots, "wand", "hero"), MV.pick_root(roots, "wall", "env", "hero"), MV.pick_root(roots, "env", "wall", "hero")
    return {
        "tank_olive": _build_weathered_dark_metal(
            "Mat_FT_Tank_Olive", tank, (2.8, 2.8, 2.8), ("polyhaven", "green_metal_rust"), ("ambientcg", "PaintedMetal006"),
            (0.30, 0.36, 0.19, 1.0), (0.048, 0.066, 0.028, 1.0), (0.22, 0.25, 0.24, 1.0),
            (0.36, 0.72), 0.32, 0.85, (0.22, 0.26, 0.18, 1.0), (0.05, 0.07, 0.04, 1.0), 0.24, wear_max=0.24, gritty=True,
        ),
        "tank_cut": _build_tank_cut(tank), "oiled_bore": _build_oiled_bore(wand),
        "cutaway_glass": _build_cutaway_glass(), "brass_valve": _build_brass_valve(wand),
        "nitrogen_steel": _build_weathered_dark_metal(
            "Mat_FT_Nitrogen_Steel", tank, (2.6, 2.6, 2.6), ("ambientcg", "Metal032"), ("polyhaven", "metal_plate_02"),
            (0.22, 0.26, 0.32, 1.0), (0.075, 0.088, 0.105, 1.0), (0.34, 0.38, 0.44, 1.0), (0.24, 0.40), 0.90, 0.50, DARK_SPEC, DARK_SHEEN, 0.44, wear_max=0.26,
        ),
        "wand_gunmetal": _build_weathered_dark_metal(
            "Mat_FT_Wand_Gunmetal", wand, (3.0, 3.0, 3.0), ("ambientcg", "Metal063"), ("polyhaven", "metal_plate_02"),
            (0.055, 0.064, 0.078, 1.0), (0.032, 0.038, 0.048, 1.0), (0.26, 0.30, 0.36, 1.0), (0.22, 0.36), 0.92, 0.56, DARK_SPEC, DARK_SHEEN, 0.46, wear_max=0.28,
        ),
        "gel_fuel": _build_gel_fuel(tank), "barrel_gel_fuel": _build_gel_fuel(wand, "Mat_FT_Barrel_Gel_Fuel", vol_density=66.0, deep=True),
        "wand_barrel_gel": _build_gel_fuel(wand, "Mat_FT_Wand_Barrel_Gel", vol_density=28.0, wand_barrel=True),
        "gel_bubble": _build_gel_bubble(), "braided_hose": _build_braided_hose(wand),
        "tactical_grip": _build_tactical_grip(wand), "concrete_wall": _build_concrete_wall(wall), "gravel_ground": _build_gravel_ground(env),
        "tripod_steel": _build_weathered_dark_metal(
            "Mat_FT_Tripod_Steel", env, (2.4, 2.4, 2.4), ("ambientcg", "Metal063"), ("polyhaven", "metal_plate_02"),
            (0.085, 0.095, 0.112, 1.0), (0.052, 0.058, 0.068, 1.0), (0.26, 0.29, 0.34, 1.0), (0.34, 0.52), 0.72, 0.58, DARK_SPEC, DARK_SHEEN, 0.28, wear_max=0.22, spec_level=0.48,
        ),
        "gold_highlight": _build_gold_highlight(hero), "stencil_brand": _build_stencil_brand(tank),
        **MV.build_vfx_materials(roots),
    }
