"""eod_materials.py — Real 2K PBR, Ripstop Nomex, Anti-Reflective Visor, Industrial Concrete & Wet NIH Lungs (<= 348 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.036, 0.044, 0.030, 1.0)
DARK_SPEC: RGBA = (0.14, 0.15, 0.13, 1.0)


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


def _wire_pbr_core(nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *, box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float], metallic_val: float, relief_str: float, ao_mix: float = 0.52) -> tuple[Any, Any]:
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=t_alb.outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=t_ao.outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    if "roughness" in maps:
        r_sock = MV.map_range(nt, _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box).outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 110.0, detail=6.5).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.08:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    norm_out = None
    if not box and "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", relief_str
        nt.links.new(_img_tex(nt, maps["normal"], vec_sock, non_color=True, box=False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        norm_out = nm.outputs["Normal"]
    elif box and relief_str > 1e-4:
        bump_src = maps.get("displacement") or maps.get("roughness")
        if bump_src is not None:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = min(0.36, relief_str), 0.0010
            nt.links.new(_img_tex(nt, bump_src, vec_sock, non_color=True, box=True).outputs["Color"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
            norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _add_cavity_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback_rgba: RGBA, edge_rgba: RGBA, spec_tint: RGBA, sheen_tint: RGBA, aniso: float = 0.22, dust_root: Any = None, dust_z_hi: float = 0.0) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.030
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    ao_col = MV.mix_n(nt, "RGBA", ao_fac, (fallback_rgba[0] * 0.36, fallback_rgba[1] * 0.36, fallback_rgba[2] * 0.36, 1.0), fallback_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 160.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.555, 0.618, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.28, 0.84, 0.06, 0.30), clamp=True)
    col_s = MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col)
    if dust_root is not None and dust_z_hi > 0.0:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(MV.obj_vec(nt, dust_root), sep.inputs["Vector"])
        z_m = MV.map_range(nt, sep.outputs["Z"], 0.02, dust_z_hi, 0.44, 0.0, "SMOOTHSTEP")
        dn = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, dust_root), 9.0, detail=5.0, rough=0.66).outputs["Fac"], 0.25, 0.78, 0.35, 1.0, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", z_m, dn, clamp=True), fallback_rgba, (0.34, 0.28, 0.20, 1.0), a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.34), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.78), (("Sheen Tint",), sheen_tint)))


def _aramid_basketweave_fac(nt: Any, vec_sock: Any, freq: float) -> Any:
    wy, wz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", freq
    wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", freq
    wy.inputs["Distortion"].default_value, wz.inputs["Distortion"].default_value = 0.12, 0.12
    nt.links.new(vec_sock, wy.inputs["Vector"])
    nt.links.new(vec_sock, wz.inputs["Vector"])
    prod = MV.math_n(nt, "MULTIPLY", wy.outputs["Fac"], wz.outputs["Fac"], clamp=True)
    avg = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wy.outputs["Fac"], b_sock=wz.outputs["Fac"])
    return MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=avg, b_sock=prod)


def _build_fabric(
    name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA,
    fallback: RGBA, rough: tuple[float, float], sheen_w: float, sheen_tint: RGBA,
    *, relief_str: float = 0.12, micro_bump: float = 0.12, ripstop_freq: float = 0.0,
    glow_name: str = "", glow_col: RGBA = MV.AMBER_DEEP, edge_only_glow: bool = False,
    impact_ring_glow: bool = False, dust_tint: RGBA | None = None, dust_root: Any = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    raw_vec = MV.obj_vec(nt, None)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    maps = _fetch_pbr(src, aid, fb)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=relief_str)

    if ripstop_freq > 0.0:
        wv_fac = _aramid_basketweave_fac(nt, raw_vec, ripstop_freq)
        dark_w = (fallback[0] * 0.34, fallback[1] * 0.32, fallback[2] * 0.28, 1.0)
        hi_w = (min(1.0, fallback[0] * 1.56), min(1.0, fallback[1] * 1.44), min(1.0, fallback[2] * 1.28), 1.0)
        wv_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, wv_fac, 0.16, 0.78, 0.0, 1.0, "SMOOTHSTEP"), dark_w, hi_w)
        mix_w = 0.74 if impact_ring_glow else 0.40
        base_s = MV.mix_n(nt, "RGBA", mix_w, fallback, fallback, a_sock=base_s, b_sock=wv_col)
        MV.add_bump(nt, wv_fac, bsdf, micro_bump, 0.00038 if not impact_ring_glow else 0.00028, normal_in=norm_s)
    else:
        iso_n = MV.noise(nt, raw_vec, 420.0, detail=6.0, rough=0.66).outputs["Fac"]
        MV.add_bump(nt, iso_n, bsdf, micro_bump, 0.00022, normal_in=norm_s)

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.068
    dark_c = (fallback[0] * 0.28, fallback[1] * 0.28, fallback[2] * 0.28, 1.0)
    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.88, 0.0, 1.0, "SMOOTHSTEP"), dark_c, fallback, b_sock=base_s)
    if dust_tint is not None:
        dust_n = MV.map_range(nt, MV.noise(nt, raw_vec, 6.5, detail=5.5, rough=0.68).outputs["Fac"], 0.38, 0.82, 0.0, 0.24, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", dust_n, fallback, dust_tint, a_sock=col_s)
        if dust_root is not None:
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(MV.obj_vec(nt, dust_root), sep.inputs["Vector"])
            low_z = MV.map_range(nt, sep.outputs["Z"], 0.04, 0.68, 0.48, 0.0, "SMOOTHSTEP")
            patina = MV.math_n(nt, "MULTIPLY", low_z, MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, dust_root), 7.5, detail=5.0, rough=0.66).outputs["Fac"], 0.24, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
            col_s = MV.mix_n(nt, "RGBA", patina, fallback, (0.34, 0.28, 0.20, 1.0), a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.10), (("Specular Tint",), (0.12, 0.13, 0.11, 1.0)), (("Sheen Weight",), sheen_w), (("Sheen Roughness",), 0.86), (("Sheen Tint",), sheen_tint)))

    if glow_name:
        gv = nt.nodes.new("ShaderNodeValue")
        gv.name, gv.outputs[0].default_value = glow_name, 0.0
        bsdf.inputs["Emission Color"].default_value = glow_col
        str_s = gv.outputs[0]
        if edge_only_glow:
            geom = nt.nodes.new("ShaderNodeNewGeometry")
            sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
            front_x = MV.map_range(nt, sep_n.outputs["X"], 0.05, 0.88, 0.0, 1.0, "SMOOTHSTEP")
            lw = nt.nodes.new("ShaderNodeLayerWeight")
            lw.inputs["Blend"].default_value = 0.42
            graze = MV.map_range(nt, MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.8, clamp=True), 0.0, 1.0, 0.35, 1.0, "SMOOTHSTEP")
            str_s = MV.math_n(nt, "MULTIPLY", str_s, MV.math_n(nt, "MULTIPLY", front_x, graze, clamp=True))
        elif impact_ring_glow:
            d_vec = MV.vmath(nt, "SUBTRACT", raw_vec, vec1=(0.0, 0.0, -0.028))
            ring = MV.map_range(nt, MV.vmath(nt, "LENGTH", d_vec), 0.004, 0.068, 1.0, 0.0, "SMOOTHSTEP")
            wv_c = nt.nodes.new("ShaderNodeTexWave")
            wv_c.wave_type, wv_c.rings_direction = "RINGS", "X"
            wv_c.inputs["Scale"].default_value, wv_c.inputs["Distortion"].default_value = 46.0, 0.42
            nt.links.new(d_vec, wv_c.inputs["Vector"])
            contour = MV.map_range(nt, wv_c.outputs["Fac"], 0.18, 0.86, 0.30, 1.0, "SMOOTHSTEP")
            str_s = MV.math_n(nt, "MULTIPLY", str_s, MV.math_n(nt, "MULTIPLY", ring, contour, clamp=True))
        nt.links.new(str_s, bsdf.inputs["Emission Strength"])
    return mat


def _build_composite(name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA, edge_rgba: RGBA, rough: tuple[float, float], metallic: float, vdi_grain: bool = False, dust_root: Any = None, dust_z_hi: float = 0.0) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    maps = _fetch_pbr(src, aid, fb)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=metallic, relief_str=0.22)
    if vdi_grain:
        vn = nt.nodes.new("ShaderNodeTexVoronoi")
        vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 980.0
        nt.links.new(vec, vn.inputs["Vector"])
        peb = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 520.0, detail=6.0, rough=0.62).outputs["Fac"], b_sock=vn.outputs["Distance"])
        MV.add_bump(nt, peb, bsdf, 0.11, 0.00028, normal_in=norm_s)
    else:
        MV.add_bump(nt, MV.noise(nt, vec, 340.0, detail=6.0, rough=0.60).outputs["Fac"], bsdf, 0.07, 0.00018, normal_in=norm_s)
    _add_cavity_wear(nt, bsdf, base_s, vec, fallback, edge_rgba, DARK_SPEC, DARK_SHEEN, aniso=0.14, dust_root=dust_root, dust_z_hi=dust_z_hi)
    MV.set_bsdf(bsdf, ((("IOR",), 1.54), (("Coat Weight", "Clearcoat"), 0.03), (("Coat Roughness", "Clearcoat Roughness"), 0.38)))
    return mat


def _build_visor_polycarbonate() -> bpy.types.Material:
    """Anti-reflective 28mm smoky laminated polycarbonate (Base 0.28/0.36/0.42, Spec 0.25, Coat 0.18, Rough 0.04, ZERO mirror glare!)."""
    mat, nt, out = MV.new_mat("Mat_EOD_Visor_Polycarbonate")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    scuff = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, None, (8.0, 8.0, 8.0)), 180.0, detail=4.5, rough=0.52).outputs["Fac"], 0.20, 0.85, 0.034, 0.048)
    nt.links.new(scuff, bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.28, 0.36, 0.42, 1.0)), (("Metallic",), 0.0), (("IOR",), 1.49),
        (("Transmission Weight", "Transmission"), 0.86), (("Specular IOR Level", "Specular"), 0.25),
        (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.04),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.76, 0.84, 0.88, 1.0))
    return mat


def _build_metal(name: str, aid: str, fb: str, scale: float, tint: RGBA, fallback: RGBA, edge_rgba: RGBA, rough: tuple[float, float], metallic: float, aniso: float = 0.48, heat_val: str = "") -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    maps = _fetch_pbr("ambientcg", aid, ("ambientcg", fb))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=metallic, relief_str=0.26)
    MV.add_bump(nt, MV.noise(nt, vec, 260.0, detail=5.0, rough=0.58).outputs["Fac"], bsdf, 0.05, 0.00016, normal_in=norm_s)
    _add_cavity_wear(nt, bsdf, base_s, vec, fallback, edge_rgba, (0.34, 0.36, 0.39, 1.0), DARK_SHEEN, aniso=aniso)
    if heat_val:
        hv = nt.nodes.new("ShaderNodeValue")
        hv.name, hv.outputs[0].default_value = heat_val, 0.0
        bsdf.inputs["Emission Color"].default_value = MV.AMBER_DEEP
        nt.links.new(hv.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


def _build_shrapnel_hot() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_EOD_Shrapnel_Hot_Rim", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (12.0, 12.0, 12.0)), 36.0, detail=5.0, rough=0.60).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), MV.AMBER_DEEP, MV.AMBER_GOLD), bsdf.inputs["Emission Color"])
    MV.set_bsdf(bsdf, ((("Base Color",), (0.20, 0.09, 0.02, 1.0)), (("Metallic",), 0.90), (("Roughness",), 0.24), (("Emission Strength",), 7.2)))
    return mat


def _build_wet_organ(name: str, col_a: RGBA, col_b: RGBA, sss_w: float, sss_rad: tuple[float, float, float], coat_w: float, coat_r: float, rough: float, scale: float, bump_str: float, glow_name: str = "", glow_col: RGBA = MV.CLINICAL_BLUE, vascular: bool = False, translucent_alpha: float = 1.0) -> bpy.types.Material:
    """Wet vascular NIH lung parenchyma (`Coat 0.78`, branching dark vessels, barotrauma pulse) & pearly tympanic membrane."""
    mat, nt, out = MV.new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    mottle = MV.noise(nt, vec, 12.0, detail=7.5, rough=0.64, dist=0.52).outputs["Fac"]
    lobule = MV.noise(nt, vec, 68.0, detail=6.5, rough=0.66).outputs["Fac"]
    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, mottle, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_a, col_b)
    if vascular:
        vn1 = MV.noise(nt, vec, 22.0, detail=6.5, rough=0.64, dist=1.35).outputs["Fac"]
        ridge = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", vn1, v1=0.50))
        vein_m = MV.map_range(nt, ridge, 0.006, 0.048, 0.84, 0.0, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", vein_m, col_a, (0.065, 0.008, 0.018, 1.0), a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, lobule, 0.2, 0.8, max(0.12, rough - 0.07), min(0.55, rough + 0.07)), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=mottle, b_sock=lobule), bsdf, bump_str, 0.0010)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), sss_w), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), sss_rad), (("Specular IOR Level", "Specular"), 0.52), (("Coat Weight", "Clearcoat"), coat_w), (("Coat Roughness", "Clearcoat Roughness"), coat_r), (("Sheen Weight",), 0.02)))
    if glow_name:
        gv = nt.nodes.new("ShaderNodeValue")
        gv.name, gv.outputs[0].default_value = glow_name, 0.0
        bsdf.inputs["Emission Color"].default_value = glow_col
        core_m = MV.map_range(nt, mottle, 0.22, 0.82, 0.35, 1.0, "SMOOTHSTEP")
        nt.links.new(MV.math_n(nt, "MULTIPLY", gv.outputs[0], core_m), bsdf.inputs["Emission Strength"])
    if translucent_alpha < 0.99:
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        mx.inputs["Fac"].default_value = translucent_alpha
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
        nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
        MV.shadow_bypass(nt, mx.outputs["Shader"], out)
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_uv_ground(name: str, src: str, aid: str, fb: tuple[str, str], env_root: Any, tint: RGBA, fallback: RGBA, rough: tuple[float, float], norm_str: float, macro_scale: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    maps = _fetch_pbr(src, aid, fb)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, mp.outputs["Vector"], box=False, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=norm_str)
    if base_s is not None:
        macro = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), macro_scale, detail=6.0, rough=0.66).outputs["Fac"], 0.20, 0.82, 0.68, 1.18, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro)
        col_s.node.blend_type = "MULTIPLY"
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    if norm_str >= 1.0:
        MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 1.8, detail=7.5, rough=0.72).outputs["Fac"], bsdf, 0.28, 0.025, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), (0.24, 0.22, 0.19, 1.0)), (("Sheen Weight",), 0.02)))
    return mat


def _build_rubber_or_barrier(name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA, rough: tuple[float, float], env_root: Any = None, dust_mix: float = 0.0, formwork: bool = False) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, env_root, (scale, scale, scale))
    maps = _fetch_pbr(src, aid, fb)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=0.28)
    col_s = base_s
    if formwork:
        grit = MV.map_range(nt, MV.noise(nt, vec, 14.0, detail=7.0, rough=0.70).outputs["Fac"], 0.22, 0.82, 0.86, 1.12, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=grit) if col_s else MV.mix_n(nt, "RGBA", grit, (0.30, 0.31, 0.32, 1.0), (0.44, 0.45, 0.46, 1.0))
        if base_s is not None:
            col_s.node.blend_type = "MULTIPLY"
    if dust_mix > 0.0:
        dn = MV.map_range(nt, MV.noise(nt, vec, 2.8, detail=5.5, rough=0.65).outputs["Fac"], 0.25, 0.80, 0.0, dust_mix, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", dn, fallback, (0.20, 0.18, 0.14, 1.0), a_sock=col_s)
    if col_s is not None:
        nt.links.new(col_s, bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = fallback
    MV.add_bump(nt, MV.noise(nt, vec, 95.0, detail=5.5, rough=0.65).outputs["Fac"], bsdf, 0.14, 0.0011, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01)))
    return mat


def _build_optic_or_screen(name: str, base_col: RGBA, em_col: RGBA, em_str: float, rough: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), base_col), (("Metallic",), 0.18), (("Roughness",), rough), (("Coat Weight", "Clearcoat"), 0.92), (("Coat Roughness", "Clearcoat Roughness"), 0.015), (("Emission Color",), em_col), (("Emission Strength",), em_str)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all core 2K PBR / biological materials and merge AgX shadow-bypassed VFX shaders."""
    roots = local_roots or {}
    env, suit_r = MV.pick_root(roots, "env", "stage1", "hero"), MV.pick_root(roots, "suit", "hero")
    return {
        "nomex_olive": _build_fabric("Mat_EOD_Nomex_Olive", "ambientcg", "Fabric031", ("polyhaven", "denim_fabric_06"), 18.0, (0.16, 0.20, 0.11, 1.0), (0.058, 0.072, 0.044, 1.0), (0.80, 0.92), 0.20, (0.034, 0.042, 0.026, 1.0), relief_str=0.30, micro_bump=0.16, ripstop_freq=165.0, glow_name="Nomex_Flash_Glow", glow_col=MV.AMBER_DEEP, edge_only_glow=True, dust_tint=(0.15, 0.13, 0.10, 1.0), dust_root=suit_r),
        "nomex_webbing": _build_fabric("Mat_EOD_Nomex_Webbing", "ambientcg", "Fabric031", ("polyhaven", "denim_fabric_06"), 20.0, (0.18, 0.17, 0.12, 1.0), (0.068, 0.064, 0.046, 1.0), (0.78, 0.92), 0.18, (0.040, 0.038, 0.026, 1.0), relief_str=0.26, micro_bump=0.12, ripstop_freq=120.0),
        "kevlar_weave": _build_fabric("Mat_EOD_Kevlar_Weave", "polyhaven", "hessian_230", ("ambientcg", "Fabric031"), 38.0, (0.98, 0.72, 0.14, 1.0), (0.72, 0.50, 0.09, 1.0), (0.44, 0.66), 0.28, (0.20, 0.13, 0.03, 1.0), relief_str=0.22, micro_bump=0.28, ripstop_freq=280.0, glow_name="Kevlar_Stress_Glow", glow_col=MV.AMBER_GOLD, impact_ring_glow=True),
        "ceramic_chest_plate": _build_composite("Mat_EOD_Ceramic_ChestPlate", "ambientcg", "Porcelain003", ("ambientcg", "Plastic012A"), 5.5, (0.14, 0.17, 0.12, 1.0), (0.060, 0.074, 0.050, 1.0), (0.22, 0.24, 0.20, 1.0), (0.44, 0.60), 0.05),
        "helmet_shell": _build_composite("Mat_EOD_Helmet_Shell", "ambientcg", "Plastic012A", ("ambientcg", "Plastic013A"), 6.8, (0.32, 0.40, 0.24, 1.0), (0.10, 0.13, 0.078, 1.0), (0.26, 0.32, 0.20, 1.0), (0.50, 0.66), 0.04, vdi_grain=True),
        "visor_polycarbonate": _build_visor_polycarbonate(),
        "mannequin_body": _build_composite("Mat_EOD_Mannequin_Body", "ambientcg", "Plastic012A", ("ambientcg", "Rubber004"), 18.0, (0.095, 0.10, 0.106, 1.0), (0.042, 0.044, 0.048, 1.0), (0.09, 0.095, 0.10, 1.0), (0.72, 0.88), 0.02, dust_root=suit_r, dust_z_hi=0.56),
        "tech_eye_skin": _build_wet_organ("Mat_EOD_Tech_Eye_Skin", (0.28, 0.17, 0.125, 1.0), (0.38, 0.24, 0.175, 1.0), 0.24, (0.95, 0.35, 0.20), 0.08, 0.32, 0.46, 16.0, 0.08),
        "parkerized_steel": _build_metal("Mat_EOD_Parkerized_Steel", "Metal009", "Metal032", 6.5, (0.22, 0.24, 0.26, 1.0), (0.13, 0.15, 0.17, 1.0), (0.48, 0.51, 0.54, 1.0), (0.26, 0.42), 0.92, 0.48),
        "chrome_piston": _build_metal("Mat_EOD_Chrome_Piston", "Metal009", "Metal032", 9.0, (0.86, 0.88, 0.91, 1.0), (0.76, 0.79, 0.82, 1.0), (0.95, 0.96, 0.98, 1.0), (0.08, 0.16), 0.98, 0.60),
        "shrapnel_steel": _build_metal("Mat_EOD_Shrapnel_Steel", "Metal032", "Metal009", 10.0, (0.10, 0.12, 0.16, 1.0), (0.055, 0.068, 0.092, 1.0), (0.44, 0.49, 0.56, 1.0), (0.22, 0.30), 0.94, 0.54, "Shrapnel_Heat"),
        "shrapnel_hot": _build_shrapnel_hot(),
        "robot_chassis": _build_metal("Mat_EOD_Robot_Chassis", "Metal009", "Metal032", 5.2, (0.20, 0.22, 0.23, 1.0), (0.13, 0.145, 0.155, 1.0), (0.46, 0.49, 0.52, 1.0), (0.34, 0.50), 0.78, 0.42),
        "rubber_track": _build_rubber_or_barrier("Mat_EOD_Rubber_Track", "ambientcg", "Rubber004", ("ambientcg", "Plastic012A"), 14.0, (0.22, 0.21, 0.20, 1.0), (0.078, 0.076, 0.074, 1.0), (0.74, 0.90), None, dust_mix=0.22),
        "robot_lens": _build_optic_or_screen("Mat_EOD_Robot_Lens", (0.015, 0.035, 0.065, 1.0), (0.06, 0.36, 0.58, 1.0), 0.65, 0.025),
        "console_screen": _build_optic_or_screen("Mat_EOD_Console_Screen", (0.03, 0.08, 0.05, 1.0), (0.14, 0.74, 0.38, 1.0), 1.50, 0.06),
        "scorch_char": _build_metal("Mat_EOD_Scorch_Char", "Metal032", "Metal009", 14.0, (0.06, 0.058, 0.055, 1.0), (0.022, 0.020, 0.018, 1.0), (0.58, 0.60, 0.62, 1.0), (0.64, 0.92), 0.32, 0.40),
        "explosive_charge": _build_composite("Mat_EOD_Explosive_Charge", "ambientcg", "Plastic013A", ("ambientcg", "Fabric031"), 6.0, (0.42, 0.38, 0.28, 1.0), (0.24, 0.22, 0.16, 1.0), (0.38, 0.35, 0.26, 1.0), (0.60, 0.78), 0.04),
        "hazard_yellow": _build_metal("Mat_EOD_Hazard_Yellow", "Metal009", "Metal032", 5.5, (0.86, 0.60, 0.05, 1.0), (0.66, 0.44, 0.03, 1.0), (0.78, 0.62, 0.22, 1.0), (0.34, 0.48), 0.24, 0.20),
        "lung_tissue": _build_wet_organ("Mat_EOD_Lung_Tissue", (0.36, 0.045, 0.075, 1.0), (0.64, 0.11, 0.15, 1.0), 0.34, (0.95, 0.30, 0.24), 0.78, 0.06, 0.24, 6.4, 0.34, "Lung_Tissue_Glow", (1.0, 0.24, 0.04, 1.0), vascular=True, translucent_alpha=0.88),
        "bronchial_cartilage": _build_wet_organ("Mat_EOD_Bronchial_Cartilage", (0.68, 0.56, 0.52, 1.0), (0.84, 0.74, 0.70, 1.0), 0.26, (0.85, 0.62, 0.56), 0.64, 0.09, 0.32, 9.0, 0.20),
        "inner_ear_tissue": _build_wet_organ("Mat_EOD_InnerEar_Tissue", (0.74, 0.56, 0.54, 1.0), (0.88, 0.74, 0.70, 1.0), 0.32, (0.95, 0.52, 0.46), 0.74, 0.07, 0.22, 16.0, 0.14, "Ear_Tissue_Glow", (1.0, 0.34, 0.08, 1.0), translucent_alpha=0.62),
        "inner_ear_bone": _build_wet_organ("Mat_EOD_InnerEar_Bone", (0.72, 0.66, 0.56, 1.0), (0.85, 0.80, 0.70, 1.0), 0.14, (0.85, 0.72, 0.56), 0.22, 0.18, 0.46, 12.0, 0.14),
        "concrete_pad": _build_uv_ground("Mat_EOD_Concrete_Pad", "polyhaven", "concrete_floor_worn_001", ("ambientcg", "Concrete031"), env, (0.76, 0.73, 0.68, 1.0), (0.35, 0.33, 0.30, 1.0), (0.70, 0.88), 0.90, 0.18),
        "desert_terrain": _build_uv_ground("Mat_EOD_Desert_Terrain", "polyhaven", "aerial_rocks_04", ("polyhaven", "sandy_gravel_02"), env, (0.78, 0.65, 0.48, 1.0), (0.40, 0.31, 0.21, 1.0), (0.82, 0.96), 1.08, 0.22),
        "concrete_barrier": _build_rubber_or_barrier("Mat_EOD_Concrete_Barrier", "polyhaven", "concrete_floor_worn_001", ("ambientcg", "Concrete031"), 0.85, (0.64, 0.65, 0.66, 1.0), (0.34, 0.35, 0.36, 1.0), (0.76, 0.90), None, formwork=True),
        "sandbag_burlap": _build_fabric("Mat_EOD_Sandbag_Burlap", "polyhaven", "hessian_230", ("ambientcg", "Fabric031"), 14.0, (0.64, 0.54, 0.38, 1.0), (0.34, 0.28, 0.18, 1.0), (0.84, 0.95), 0.22, (0.12, 0.095, 0.06, 1.0), relief_str=0.22, micro_bump=0.06, ripstop_freq=0.0),
        **MV.build_vfx_materials(roots),
    }
