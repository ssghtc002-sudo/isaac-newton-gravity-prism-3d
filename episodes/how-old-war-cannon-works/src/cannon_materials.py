"""cannon_materials.py — Real 2K PBR & AgX Naval Cannon Materials for Ep #14 (Blender 5.3, <= 345 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cannon_mat_v2 as MV2
import cannon_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.05, 0.045, 0.04, 1.0)
DARK_SPEC: RGBA = (0.16, 0.14, 0.11, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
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
    metallic_val: float, norm_str: float, ao_mix: float = 0.55,
) -> tuple[Any, Any]:
    """Wire canonical 2K PBR channels (`albedo`, `ao`, `roughness`, `metallic`, `normal`) without OBJECT NormalMap."""
    base_sock = None
    if "albedo" in maps:
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=_img_tex(nt, maps["albedo"], vec_sock, False, box).outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=_img_tex(nt, maps["ao"], vec_sock, True, box).outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    if "roughness" in maps:
        rough_sock = MV.map_range(nt, _img_tex(nt, maps["roughness"], vec_sock, True, box).outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        rough_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 120.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(rough_sock, bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, True, box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    norm_out = None
    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, True, box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            norm_out = nm.outputs["Normal"]
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = norm_str * 0.45, 0.0014
            nt.links.new(MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"]), bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
            norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _add_dark_wear(
    nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback_rgba: RGBA,
    edge_rgba: RGBA, spec_tint: RGBA, sheen_tint: RGBA, aniso: float = 0.28,
) -> None:
    """Layer local cavity AO + subtle Pointiness edge rub + dark Specular/Sheen Tints (zero pale haze)."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.032
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_col = (fallback_rgba[0] * 0.40, fallback_rgba[1] * 0.40, fallback_rgba[2] * 0.40, 1.0)
    ao_col = MV.mix_n(nt, "RGBA", ao_fac, dark_col, fallback_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 150.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(
        nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.555, 0.625, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip, 0.28, 0.84, 0.10, 0.36), clamp=True,
    )
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.78), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), 0.0),
    ))


def _build_bronze_cannon() -> bpy.types.Material:
    """Weathered 1776 patinated cast-bronze/iron 24-pdr barrel: hammered metal bump, specular rims & verdigris cavities."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Bronze_Barrel", principled=True)
    vec = MV.obj_vec(nt, None, (2.2, 2.2, 2.2))
    maps = _fetch_pbr("ambientcg", "Metal017", ("ambientcg", "Metal015"))
    base_s, norm_s = _wire_pbr_core(
        nt, bsdf, maps, vec, box=True, tint=(0.48, 0.33, 0.15, 1.0),
        fallback_rgba=(0.24, 0.16, 0.072, 1.0), rough_range=(0.18, 0.39), metallic_val=0.96, norm_str=0.74,
    )
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 46.0
    nt.links.new(vec, vor.inputs["Vector"])
    pit = MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=MV.noise(nt, vec, 110.0, detail=8.0, rough=0.68).outputs["Fac"])
    MV.add_bump(nt, pit, bsdf, 0.24, 0.0009, normal_in=norm_s)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.048
    pat_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ao.outputs["AO"], 0.22, 0.84, 0.70, 0.0, "SMOOTHSTEP"),
                      MV.map_range(nt, MV.noise(nt, vec, 18.0, detail=6.0, rough=0.62).outputs["Fac"], 0.34, 0.78, 0.0, 0.52, "SMOOTHSTEP"), clamp=True)
    pat_col = MV.mix_n(nt, "RGBA", pat_m, (0.24, 0.16, 0.072, 1.0), (0.055, 0.135, 0.095, 1.0), a_sock=base_s)
    _add_dark_wear(nt, bsdf, pat_col, vec, (0.24, 0.16, 0.072, 1.0), (0.74, 0.52, 0.21, 1.0), (0.34, 0.25, 0.13, 1.0), DARK_SHEEN, 0.55)
    return mat


def _uv_vec(nt: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _build_bronze_cut() -> bpy.types.Material:
    """Deep warm machined bronze cutaway wall (`(0.28,0.16,0.055)`, M=0.94, R=0.28, fine milling, ZERO white/peach clip)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Bronze_Cutaway", principled=True)
    vec = MV.obj_vec(nt, None, (5.5, 5.5, 5.5))
    maps = _fetch_pbr("ambientcg", "Metal008", ("ambientcg", "Metal017"))
    base_s, norm_s = _wire_pbr_core(
        nt, bsdf, maps, vec, box=True, tint=(0.34, 0.195, 0.068, 1.0),
        fallback_rgba=(0.28, 0.16, 0.055, 1.0), rough_range=(0.25, 0.31), metallic_val=0.0, norm_str=0.22,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.025
    ao_m = MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.48, 1.0, "SMOOTHSTEP")
    col_s = MV.mix_n(nt, "RGBA", ao_m, (0.12, 0.068, 0.022, 1.0), (0.28, 0.16, 0.055, 1.0), b_sock=base_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    m_vec = MV.obj_vec(nt, None, (18.0, 260.0, 260.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Z", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 38.0, 1.5
    nt.links.new(m_vec, wv.inputs["Vector"])
    mill = MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=wv.outputs["Fac"], b_sock=MV.noise(nt, m_vec, 4.5, detail=6.0, rough=0.55).outputs["Fac"])
    MV.add_bump(nt, mill, bsdf, 0.16, 0.00028, normal_in=norm_s)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.94), (("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.42),
        (("Specular Tint",), (0.42, 0.25, 0.09, 1.0)), (("Emission Strength",), 0.0), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_iron_ball(name: str = "Mat_Cannon_Cast_Iron_Ball", with_scorch: bool = False) -> bpy.types.Material:
    """Dark pitted cast-iron PBR (`R=0.48..0.65`, sand-cast pits + mold seam; darken->charcoal cast-iron + sky rim)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    o_vec, vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0)), MV.obj_vec(nt, None, (7.5, 7.5, 7.5))
    vor_c, vor_f = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeTexVoronoi")
    vor_c.feature, vor_c.inputs["Scale"].default_value = "F1", 24.0
    vor_f.feature, vor_f.inputs["Scale"].default_value = "F1", 76.0
    nt.links.new(vec, vor_c.inputs["Vector"])
    nt.links.new(vec, vor_f.inputs["Vector"])
    pit_n = MV.noise(nt, vec, 46.0, detail=9.5, rough=0.78).outputs["Fac"]
    pit_v = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=vor_c.outputs["Distance"], b_sock=vor_f.outputs["Distance"])
    pits = MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=pit_v, b_sock=pit_n)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    rust_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, pit_n, 0.58, 0.84, 0.0, 0.45, "SMOOTHSTEP"),
                       MV.map_range(nt, ao.outputs["AO"], 0.25, 0.95, 1.0, 0.22, "SMOOTHSTEP"), clamp=True)
    iron_base = MV.mix_n(nt, "RGBA", pits, (0.026, 0.026, 0.029, 1.0), (0.056, 0.056, 0.060, 1.0))
    bc_s = MV.mix_n(nt, "RGBA", rust_m, (0.045, 0.045, 0.048, 1.0), (0.082, 0.036, 0.016, 1.0), a_sock=iron_base)
    r_s = MV.map_range(nt, pits, 0.16, 0.86, 0.65, 0.48)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_vec, sep.inputs["Vector"])
    seam = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.0, 0.0036, 0.38, 0.0, "SMOOTHSTEP")
    MV.add_bump(nt, MV.math_n(nt, "ADD", pits, seam), bsdf, 0.80, 0.0028)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.85), (("Anisotropic",), 0.10), (("Specular IOR Level", "Specular"), 0.36), (("Specular Tint",), (0.14, 0.14, 0.16, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.0)))
    if with_scorch:
        dk_v, rim_v, sky_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
        dk_v.name, rim_v.name, sky_v.name = "Ball_Impact_Darken", "Ball_Scorch_Rim", "Ball_Sky_Rim"
        dk_v.outputs[0].default_value = rim_v.outputs[0].default_value = sky_v.outputs[0].default_value = 0.0
        sky_on = MV.map_range(nt, sky_v.outputs[0], 0.0, 0.25, 0.0, 1.0, "SMOOTHSTEP")
        bc_imp = MV.mix_n(nt, "RGBA", pits, (0.006, 0.006, 0.008, 1.0), (0.022, 0.022, 0.025, 1.0))
        bc_imp = MV.mix_n(nt, "RGBA", sky_on, (0.012, 0.012, 0.014, 1.0), (0.012, 0.012, 0.014, 1.0), a_sock=bc_imp, b_sock=MV.mix_n(nt, "RGBA", pits, (0.008, 0.009, 0.011, 1.0), (0.048, 0.050, 0.056, 1.0)))
        bc_s = MV.mix_n(nt, "RGBA", dk_v.outputs[0], (0.012, 0.012, 0.014, 1.0), (0.012, 0.012, 0.014, 1.0), a_sock=bc_s, b_sock=bc_imp)
        r_imp = MV.mix_n(nt, "FLOAT", sky_on, 0.62, 0.50, a_sock=MV.map_range(nt, pits, 0.14, 0.86, 0.72, 0.55), b_sock=MV.map_range(nt, pits, 0.16, 0.84, 0.78, 0.26))
        r_s = MV.mix_n(nt, "FLOAT", dk_v.outputs[0], 0.58, 0.68, a_sock=r_s, b_sock=r_imp)
        nt.links.new(MV.mix_n(nt, "FLOAT", dk_v.outputs[0], 0.85, 0.78, b_sock=MV.mix_n(nt, "FLOAT", sky_on, 0.78, 0.88)), bsdf.inputs["Metallic"])
        lw, gm, sn = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
        lw.inputs["Blend"].default_value = 0.34
        nt.links.new(gm.outputs["Normal"], sn.inputs["Vector"])
        ur_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sn.outputs["Z"], -0.04, 0.76, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sn.outputs["X"], -0.25, 0.82, 0.10, 1.0, "SMOOTHSTEP"), clamp=True)
        sc_e = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=4.0, clamp=True), rim_v.outputs[0])
        sk_e = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True), ur_m, clamp=True), sky_v.outputs[0])
        nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, sky_v.outputs[0], 0.0, 0.05, 0.0, 1.0), (1.0, 0.32, 0.010, 1.0), (0.76, 0.88, 1.0, 1.0)), bsdf.inputs["Emission Color"])
        nt.links.new(MV.math_n(nt, "ADD", sc_e, sk_e), bsdf.inputs["Emission Strength"])
    nt.links.new(bc_s, bsdf.inputs["Base Color"])
    nt.links.new(r_s, bsdf.inputs["Roughness"])
    return mat


def _build_oak_uv(name: str, tint: RGBA, fallback: RGBA, rough_range: tuple[float, float], uv_sc: float = 1.0) -> bpy.types.Material:
    """UV-mapped horizontal-plank warm aged tarred naval oak (`brown_planks_03` 2K PBR + rich grain & varnish sheen)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    uvec, ovec = _uv_vec(nt, (uv_sc, uv_sc, 1.0)), MV.obj_vec(nt, None, (0.7, 14.0, 14.0))
    maps = _fetch_pbr("polyhaven", "brown_planks_03", ("polyhaven", "oak_wood_planks"))
    base_s, norm_s = _wire_pbr_core(
        nt, bsdf, maps, uvec, box=False, tint=tint, fallback_rgba=fallback,
        rough_range=rough_range, metallic_val=0.0, norm_str=1.02,
    )
    MV.add_bump(nt, MV.noise(nt, ovec, 7.5, detail=7.0, rough=0.64).outputs["Fac"], bsdf, 0.20, 0.0010, normal_in=norm_s)
    _add_dark_wear(nt, bsdf, base_s, ovec, fallback, (tint[0] * 0.90, tint[1] * 0.78, tint[2] * 0.62, 1.0), DARK_SPEC, DARK_SHEEN, 0.06)
    MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness",), 0.28)))
    return mat


def _build_oak_deck(env_root: Any) -> bpy.types.Material:
    """Salty weathered golden-hour oak warship gun deck planks (`brown_planks_03` 2K PBR + sea-spray specular coat)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Oak_Deck", principled=True)
    maps = _fetch_pbr("polyhaven", "brown_planks_03", ("polyhaven", "wood_planks_grey"))
    base_s, _ = _wire_pbr_core(
        nt, bsdf, maps, _uv_vec(nt), box=False, tint=(0.66, 0.49, 0.31, 1.0),
        fallback_rgba=(0.20, 0.135, 0.075, 1.0), rough_range=(0.30, 0.68), metallic_val=0.0, norm_str=0.98,
    )
    e_vec = MV.obj_vec(nt, env_root)
    if base_s is not None:
        macro = MV.map_range(nt, MV.noise(nt, e_vec, 0.34, detail=5.5, rough=0.62).outputs["Fac"], 0.24, 0.78, 0.60, 1.24, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.20, 0.135, 0.075, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    wet = MV.map_range(nt, MV.noise(nt, e_vec, 0.65, detail=4.5, rough=0.55).outputs["Fac"], 0.46, 0.76, 0.0, 0.42, "SMOOTHSTEP")
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(wet, bsdf.inputs["Coat Weight"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.38), (("Specular Tint",), DARK_SPEC), (("Coat Roughness",), 0.12), (("Sheen Weight",), 0.03), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_hemp_rope(name: str = "Mat_Cannon_Hemp_Rope", use_uv: bool = False) -> bpy.types.Material:
    """Thick 65 mm braided maritime hemp rope (`Rope001`/`Rope002`; UV-mapped seam-free on breeching/shrouds)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = _uv_vec(nt, (1.0, 1.0, 1.0)) if use_uv else MV.obj_vec(nt, None, (9.5, 9.5, 9.5))
    maps = _fetch_pbr("ambientcg", "Rope001", ("ambientcg", "Rope002"))
    base_s, _ = _wire_pbr_core(
        nt, bsdf, maps, vec, box=(not use_uv), tint=(0.64, 0.50, 0.32, 1.0),
        fallback_rgba=(0.34, 0.25, 0.14, 1.0), rough_range=(0.76, 0.94), metallic_val=0.0, norm_str=0.90,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), (0.20, 0.16, 0.11, 1.0)), (("Sheen Weight",), 0.38), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.24, 0.19, 0.12, 1.0))))
    return mat


def _build_cloth_bag() -> bpy.types.Material:
    """Deep dark crimson-scarlet coarse wool cartridge bag `(0.34, 0.022, 0.014)` + dark Sheen Tint."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Cloth_Bag", principled=True)
    maps = _fetch_pbr("polyhaven", "hessian_230", ("polyhaven", "fabric_pattern_07"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (7.5, 7.5, 7.5)), box=True, tint=(0.34, 0.022, 0.014, 1.0), fallback_rgba=(0.18, 0.012, 0.008, 1.0), rough_range=(0.80, 0.95), metallic_val=0.0, norm_str=0.88)
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.12), (("Specular Tint",), (0.14, 0.025, 0.018, 1.0)), (("Sheen Weight",), 0.28), (("Sheen Roughness",), 0.84), (("Sheen Tint",), (0.11, 0.016, 0.012, 1.0))))
    return mat


def _build_black_powder() -> bpy.types.Material:
    """Dense charcoal-black corned gunpowder (`0.020..0.044`) + Voronoi+Noise granular bump + graphite glint + burn front."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Black_Powder", principled=True)
    loc_v, vec = MV.obj_vec(nt, None), MV.obj_vec(nt, None, (22.0, 22.0, 22.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 16.0
    nt.links.new(vec, vor.inputs["Vector"])
    grains = MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=vor.outputs["Distance"], b_sock=MV.noise(nt, vec, 180.0, detail=8.0, rough=0.76).outputs["Fac"])
    turb = MV.domain_warped_noise(nt, loc_v, 16.0, 0.055, 42.0, detail=7.0, rough=0.66, dist=1.05)
    nt.links.new(MV.mix_n(nt, "RGBA", grains, (0.014, 0.014, 0.015, 1.0), (0.042, 0.041, 0.043, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, grains, 0.16, 0.84, 0.40, 0.82), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grains, bsdf, 0.82, 0.0024)
    sep, front_v, glow_v = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    nt.links.new(loc_v, sep.inputs["Vector"])
    front_v.name, front_v.outputs[0].default_value = "Powder_Burn_Front_X", -0.25
    glow_v.name, glow_v.outputs[0].default_value = "Powder_Ignition_Glow", 0.0
    x_pert = MV.math_n(nt, "ADD", sep.outputs["X"], MV.map_range(nt, turb, 0.0, 1.0, -0.055, 0.055))
    behind = MV.map_range(nt, MV.math_n(nt, "SUBTRACT", x_pert, front_v.outputs[0]), -0.06, 0.025, 1.0, 0.0, "SMOOTHSTEP")
    veins = MV.map_range(nt, turb, 0.40, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.math_n(nt, "MULTIPLY", glow_v.outputs[0], MV.math_n(nt, "MULTIPLY", behind, veins, clamp=True)), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, turb, 0.44, 0.86, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.26, 0.004, 1.0), (1.0, 0.62, 0.025, 1.0)), bsdf.inputs["Emission Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), (0.18, 0.18, 0.20, 1.0)), (("Sheen Weight",), 0.0)))
    return mat


def _build_ramrod_wood() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Ramrod_Wood", principled=True)
    maps = _fetch_pbr("ambientcg", "Wood089", ("polyhaven", "oak_wood_planks"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (0.9, 5.5, 5.5)), box=True, tint=(0.68, 0.52, 0.32, 1.0), fallback_rgba=(0.36, 0.25, 0.13, 1.0), rough_range=(0.44, 0.64), metallic_val=0.0, norm_str=0.62)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.28), (("Specular Tint",), (0.24, 0.19, 0.12, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Roughness",), 0.80), (("Sheen Tint",), (0.12, 0.09, 0.06, 1.0))))
    return mat

def _build_brand_plaque() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Brand_Plaque", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal017", ("ambientcg", "Metal015"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (5.0, 5.0, 5.0)), box=True, tint=(0.12, 0.085, 0.045, 1.0), fallback_rgba=(0.055, 0.038, 0.020, 1.0), rough_range=(0.46, 0.56), metallic_val=0.90, norm_str=0.45)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.30), (("Specular Tint",), (0.20, 0.15, 0.09, 1.0)), (("Sheen Weight",), 0.0)))
    return mat

def _build_stencil_brand() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Stencil_Brand", principled=True)
    maps = _fetch_pbr("ambientcg", "Metal008", ("ambientcg", "Metal017"))
    base_s, _ = _wire_pbr_core(nt, bsdf, maps, MV.obj_vec(nt, None, (6.0, 6.0, 6.0)), box=True, tint=(0.98, 0.78, 0.34, 1.0), fallback_rgba=(0.90, 0.70, 0.26, 1.0), rough_range=(0.16, 0.24), metallic_val=0.97, norm_str=0.22)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.38), (("Specular Tint",), (0.92, 0.72, 0.32, 1.0)), (("Emission Color", "Emission"), (0.96, 0.76, 0.30, 1.0)), (("Emission Strength",), 0.03), (("Sheen Weight",), 0.0)))
    return mat

def _build_gold_highlight() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cannon_Gold_Highlight", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, None, (16.0, 200.0, 200.0)), 3.2, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.95, 0.68, 0.14, 1.0)), (("Metallic",), 0.96), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.22)))
    nt.links.new(MV.map_range(nt, grain, 0.20, 0.80, 0.14, 0.22), bsdf.inputs["Roughness"])
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.45, "Highlight_Glow", 0.85
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.70, 0.10, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.45, 1.25)), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, grain, bsdf, 0.03, 0.00010)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all Episode #14 2K PBR materials and merge AgX shadow-bypassed VFX & V2.2 shaders."""
    roots = local_roots or {}
    env = MV.pick_root(roots, "env", "stage1", "hero")
    return {
        "bronze_cannon": _build_bronze_cannon(), "bronze_cut": _build_bronze_cut(),
        "iron_ball": _build_iron_ball("Mat_Cannon_Cast_Iron_Ball", with_scorch=False),
        "hero_iron_ball": _build_iron_ball("Mat_Cannon_Hero_IronBall", with_scorch=True),
        "oak_carriage": _build_oak_uv("Mat_Cannon_Oak_Carriage", (0.36, 0.21, 0.098, 1.0), (0.14, 0.078, 0.034, 1.0), (0.38, 0.66), 0.85),
        "oak_bulwark": _build_oak_uv("Mat_Cannon_Oak_Bulwark", (0.32, 0.19, 0.092, 1.0), (0.12, 0.068, 0.030, 1.0), (0.48, 0.76), 0.80),
        "oak_deck": _build_oak_deck(env), "hemp_rope": _build_hemp_rope("Mat_Cannon_Hemp_Rope", use_uv=False),
        "hemp_rope_uv": _build_hemp_rope("Mat_Cannon_Hemp_Rope_UV", use_uv=True), "cloth_bag": _build_cloth_bag(),
        "black_powder": _build_black_powder(), "ramrod_wood": _build_ramrod_wood(), "brand_plaque": _build_brand_plaque(),
        "stencil_brand": _build_stencil_brand(), "gold_highlight": _build_gold_highlight(),
        **MV.build_vfx_materials(roots), **MV2.build_v2_materials(roots),
    }
