"""eod_materials.py — Real 2K Matte Olive Nomex PBR, Burlap Sandbags, Charcoal Armor, Combat Leather & Organs (<= 345 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import eod_mat_organic as MO
import eod_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.036, 0.044, 0.028, 1.0)
DARK_SPEC: RGBA = (0.14, 0.15, 0.13, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex, img = nt.nodes.new("ShaderNodeTexImage"), bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image = img
    if box:
        tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex


def _wire_pbr_core(nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *, box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float], metallic_val: float, relief_str: float, ao_mix: float = 0.55, bump_dist: float = 0.0018, desat_albedo: bool = False, contrast_bump: bool = False) -> tuple[Any, Any]:
    base_sock = None
    if "albedo" in maps:
        alb_s = _img_tex(nt, maps["albedo"], vec_sock, False, box).outputs["Color"]
        if desat_albedo:
            bw = nt.nodes.new("ShaderNodeRGBToBW")
            nt.links.new(alb_s, bw.inputs["Color"])
            alb_s = MV.map_range(nt, bw.outputs["Val"], 0.04, 0.42, 0.54, 1.32, "SMOOTHSTEP")
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=alb_s)
        base_sock.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=_img_tex(nt, maps["ao"], vec_sock, True, box).outputs["Color"])
        base_sock.node.blend_type = "MULTIPLY"
    r_src = _img_tex(nt, maps["roughness"], vec_sock, True, box).outputs["Color"] if "roughness" in maps else MV.noise(nt, vec_sock, 95.0, detail=6.0).outputs["Fac"]
    nt.links.new(MV.map_range(nt, r_src, 0.12 if "roughness" in maps else 0.2, 0.88 if "roughness" in maps else 0.8, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.08:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, True, box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    norm_out = None
    if not box and "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", relief_str
        nt.links.new(_img_tex(nt, maps["normal"], vec_sock, True, False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = nm.outputs["Normal"]
    elif box and relief_str > 1e-4:
        bump_src = maps.get("displacement") or maps.get("roughness")
        if bump_src is not None:
            h_s = _img_tex(nt, bump_src, vec_sock, True, True).outputs["Color"]
            if contrast_bump:
                h_s = MV.map_range(nt, h_s, 0.18, 0.72, 0.0, 1.0, "SMOOTHSTEP")
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = min(1.0, relief_str), bump_dist
            nt.links.new(h_s, bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _directional_soot_mask(nt: Any, vec: Any, soot_val_name: str, dust_root: Any = None) -> Any:
    """High-contrast directional +X blast-facing soot/char mask darkening front chest, helmet brow, shoulders & legs."""
    sv = nt.nodes.new("ShaderNodeValue")
    sv.name, sv.outputs[0].default_value = soot_val_name, 0.0
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    front_n = MV.map_range(nt, sep_n.outputs["X"], -0.20, 0.65, 0.18, 1.0, "SMOOTHSTEP")
    s_vec = MV.obj_vec(nt, dust_root) if dust_root is not None else vec
    char_n = MV.map_range(nt, MV.noise(nt, s_vec, 4.2, detail=7.5, rough=0.76, dist=0.65).outputs["Fac"], 0.20, 0.64, 0.35, 1.0, "SMOOTHSTEP")
    return MV.math_n(nt, "MULTIPLY", sv.outputs[0], MV.math_n(nt, "MULTIPLY", front_n, char_n, clamp=True), clamp=True)


def _add_cavity_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback_rgba: RGBA, edge_rgba: RGBA, spec_tint: RGBA, sheen_tint: RGBA, aniso: float = 0.22, dust_root: Any = None, dust_z_hi: float = 0.0, soot_val_name: str = "") -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.032
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (fallback_rgba[0] * 0.34, fallback_rgba[1] * 0.34, fallback_rgba[2] * 0.34, 1.0), fallback_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.562, 0.625, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, vec, 150.0, detail=6.0, rough=0.62).outputs["Fac"], 0.32, 0.86, 0.02, 0.24), clamp=True)
    col_s = MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col)
    if dust_root is not None and dust_z_hi > 0.0:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(MV.obj_vec(nt, dust_root), sep.inputs["Vector"])
        z_m = MV.map_range(nt, sep.outputs["Z"], 0.004, dust_z_hi, 0.18, 0.0, "SMOOTHSTEP")
        dn = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, dust_root), 14.0, detail=5.5, rough=0.68).outputs["Fac"], 0.32, 0.80, 0.25, 1.0, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", z_m, dn, clamp=True), fallback_rgba, (0.11, 0.092, 0.068, 1.0), a_sock=col_s)
    if soot_val_name:
        sm = _directional_soot_mask(nt, vec, soot_val_name, dust_root)
        col_s = MV.mix_n(nt, "RGBA", sm, fallback_rgba, (0.014, 0.013, 0.012, 1.0), a_sock=col_s)
        if bsdf.inputs["Roughness"].is_linked:
            nt.links.new(MV.mix_n(nt, "FLOAT", sm, 0.60, 0.94, a_sock=bsdf.inputs["Roughness"].links[0].from_socket), bsdf.inputs["Roughness"])
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.26), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.78), (("Sheen Tint",), sheen_tint)))


def _kevlar_macro_weave_fac(nt: Any, vec_sock: Any, freq: float) -> Any:
    """Crisp cross-weave twill pattern STRICTLY for macro golden Kevlar aramid sheets (NEVER suit or sandbags!)."""
    wy, wz = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", freq
    wz.wave_type, wz.bands_direction, wz.inputs["Scale"].default_value = "BANDS", "Z", freq
    wy.inputs["Distortion"].default_value, wz.inputs["Distortion"].default_value = 0.08, 0.08
    nt.links.new(vec_sock, wy.inputs["Vector"]); nt.links.new(vec_sock, wz.inputs["Vector"])
    prod = MV.math_n(nt, "MULTIPLY", wy.outputs["Fac"], wz.outputs["Fac"], clamp=True)
    return MV.mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wy.outputs["Fac"], b_sock=wz.outputs["Fac"]), b_sock=prod)


def _build_fabric(
    name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA, rough: tuple[float, float], sheen_w: float, sheen_tint: RGBA,
    *, relief_str: float = 1.0, bump_dist: float = 0.0052, micro_bump: float = 0.24, kevlar_weave_freq: float = 0.0, ripstop_freq: float = 0.0, glow_name: str = "", glow_col: RGBA = MV.AMBER_DEEP,
    edge_only_glow: bool = False, impact_ring_glow: bool = False, dust_tint: RGBA | None = None, dust_root: Any = None, soot_val_name: str = "", desat_albedo: bool = True,
    edge_wear_col: RGBA | None = None,
) -> bpy.types.Material:
    """Real 2K woven Ripstop/Cordura/Nomex PBR (`Rough 0.78-0.88, Sheen 0.40`) with crisp weave relief & cavity AO."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    raw_vec, vec = MV.obj_vec(nt, None), MV.obj_vec(nt, None, (scale, scale, scale))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(src, aid, fb), vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=relief_str, ao_mix=0.68, bump_dist=bump_dist, desat_albedo=desat_albedo, contrast_bump=True)
    wv_fac = None
    if kevlar_weave_freq > 0.0:
        wv_fac = _kevlar_macro_weave_fac(nt, raw_vec, kevlar_weave_freq)
        dark_w = (fallback[0] * 0.36, fallback[1] * 0.30, fallback[2] * 0.22, 1.0)
        hi_w = (min(1.0, fallback[0] * 1.38), min(1.0, fallback[1] * 1.24), min(1.0, fallback[2] * 1.06), 1.0)
        base_s = MV.mix_n(nt, "RGBA", 0.62, fallback, fallback, a_sock=base_s, b_sock=MV.mix_n(nt, "RGBA", MV.map_range(nt, wv_fac, 0.16, 0.80, 0.0, 1.0, "SMOOTHSTEP"), dark_w, hi_w))
        MV.add_bump(nt, wv_fac, bsdf, micro_bump, 0.00085, normal_in=norm_s)
    else:
        grain, mottle = MV.noise(nt, raw_vec, 140.0, detail=7.0, rough=0.72).outputs["Fac"], MV.noise(nt, raw_vec, 6.2, detail=5.5, rough=0.68).outputs["Fac"]
        if base_s is not None:
            base_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.map_range(nt, mottle, 0.20, 0.82, 0.80, 1.18, "SMOOTHSTEP"))
            base_s.node.blend_type = "MULTIPLY"
        if ripstop_freq > 0.0:
            rs = _kevlar_macro_weave_fac(nt, raw_vec, ripstop_freq)
            grain = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=grain, b_sock=rs)
        MV.add_bump(nt, grain, bsdf, micro_bump, 0.0014, normal_in=norm_s)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.088
    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (fallback[0] * 0.28, fallback[1] * 0.28, fallback[2] * 0.28, 1.0), fallback, b_sock=base_s)
    if edge_wear_col is not None:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        w_n = MV.map_range(nt, MV.noise(nt, raw_vec, 28.0, detail=6.0, rough=0.68).outputs["Fac"], 0.34, 0.84, 0.0, 0.34, "SMOOTHSTEP")
        ew = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.518, 0.585, 0.0, 1.0, "SMOOTHSTEP"), w_n, clamp=True)
        col_s = MV.mix_n(nt, "RGBA", ew, fallback, edge_wear_col, a_sock=col_s)
    if dust_tint is not None:
        col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, MV.noise(nt, raw_vec, 9.0, detail=6.5, rough=0.72).outputs["Fac"], 0.42, 0.86, 0.0, 0.14, "SMOOTHSTEP"), fallback, dust_tint, a_sock=col_s)
        if dust_root is not None:
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(MV.obj_vec(nt, dust_root), sep.inputs["Vector"])
            patina = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.04, 0.36, 0.18, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, dust_root), 9.5, detail=5.5, rough=0.68).outputs["Fac"], 0.28, 0.80, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
            col_s = MV.mix_n(nt, "RGBA", patina, fallback, (0.12, 0.10, 0.07, 1.0), a_sock=col_s)
    if soot_val_name:
        sm = _directional_soot_mask(nt, raw_vec, soot_val_name, dust_root)
        col_s = MV.mix_n(nt, "RGBA", sm, fallback, (0.011, 0.010, 0.010, 1.0), a_sock=col_s)
        if bsdf.inputs["Roughness"].is_linked:
            nt.links.new(MV.mix_n(nt, "FLOAT", sm, 0.84, 0.96, a_sock=bsdf.inputs["Roughness"].links[0].from_socket), bsdf.inputs["Roughness"])
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.04), (("Specular Tint",), (0.07, 0.08, 0.06, 1.0)), (("Sheen Weight",), min(0.45, sheen_w)), (("Sheen Roughness",), 0.72), (("Sheen Tint",), sheen_tint)))
    if glow_name:
        gv = nt.nodes.new("ShaderNodeValue")
        gv.name, gv.outputs[0].default_value, bsdf.inputs["Emission Color"].default_value = glow_name, 0.0, glow_col
        str_s = gv.outputs[0]
        if edge_only_glow:
            sep_n, lw = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeLayerWeight")
            nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"], sep_n.inputs["Vector"])
            lw.inputs["Blend"].default_value = 0.42
            graze = MV.map_range(nt, MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=1.8, clamp=True), 0.0, 1.0, 0.35, 1.0, "SMOOTHSTEP")
            str_s = MV.math_n(nt, "MULTIPLY", str_s, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep_n.outputs["X"], 0.05, 0.88, 0.0, 1.0, "SMOOTHSTEP"), graze, clamp=True))
        elif impact_ring_glow:
            d_vec, rip = MV.vmath(nt, "SUBTRACT", raw_vec, vec1=(0.0, 0.0, -0.028)), nt.nodes.new("ShaderNodeTexWave")
            rip.wave_type, rip.rings_direction, rip.inputs["Scale"].default_value, rip.inputs["Distortion"].default_value = "RINGS", "SPHERICAL", 32.0, 2.25
            nt.links.new(d_vec, rip.inputs["Vector"])
            r_band = MV.map_range(nt, rip.outputs["Fac"], 0.46, 0.90, 0.0, 1.0, "SMOOTHSTEP")
            strand_m = MV.map_range(nt, wv_fac, 0.14, 0.84, 0.30, 1.45, "SMOOTHSTEP") if wv_fac is not None else r_band
            core_hot = MV.map_range(nt, MV.vmath(nt, "LENGTH", d_vec), 0.008, 0.068, 1.0, 0.0, "SMOOTHSTEP")
            nt.links.new(MV.mix_n(nt, "RGBA", core_hot, MV.AMBER_DEEP, MV.AMBER_GOLD), bsdf.inputs["Emission Color"])
            str_s = MV.math_n(nt, "MULTIPLY", str_s, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", core_hot, r_band), strand_m))
        nt.links.new(str_s, bsdf.inputs["Emission Strength"])
    return mat


def _build_composite(name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA, edge_rgba: RGBA, rough: tuple[float, float], metallic: float, vdi_grain: bool = False, dust_root: Any = None, dust_z_hi: float = 0.0, soot_val_name: str = "") -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(src, aid, fb), vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=metallic, relief_str=0.22)
    if vdi_grain:
        vn = nt.nodes.new("ShaderNodeTexVoronoi")
        vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 480.0
        nt.links.new(vec, vn.inputs["Vector"])
        MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=MV.noise(nt, vec, 360.0, detail=6.0, rough=0.66).outputs["Fac"], b_sock=vn.outputs["Distance"]), bsdf, 0.22, 0.00042, normal_in=norm_s)
    else:
        MV.add_bump(nt, MV.noise(nt, vec, 260.0, detail=6.0, rough=0.62).outputs["Fac"], bsdf, 0.09, 0.00024, normal_in=norm_s)
    _add_cavity_wear(nt, bsdf, base_s, vec, fallback, edge_rgba, DARK_SPEC, DARK_SHEEN, aniso=0.14, dust_root=dust_root, dust_z_hi=dust_z_hi, soot_val_name=soot_val_name)
    MV.set_bsdf(bsdf, ((("IOR",), 1.50), (("Coat Weight", "Clearcoat"), 0.01), (("Coat Roughness", "Clearcoat Roughness"), 0.48)))
    return mat


def _build_blast_foam() -> bpy.types.Material:
    """High-density closed-cell ballistic blast-damping foam with animated cyan-amber shock-absorption highlight."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_EOD_Blast_Foam", principled=True)
    raw = MV.obj_vec(nt, None)
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "F1", 210.0
    nt.links.new(raw, vn.inputs["Vector"])
    cell = MV.map_range(nt, vn.outputs["Distance"], 0.08, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", cell, (0.018, 0.024, 0.032, 1.0), (0.056, 0.068, 0.082, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, cell, bsdf, 0.46, 0.0014)
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.outputs[0].default_value = "Foam_Damp_Glow", 0.0
    d_r = MV.map_range(nt, MV.vmath(nt, "LENGTH", MV.vmath(nt, "SUBTRACT", raw, vec1=(-0.032, 0.0, -0.028))), 0.012, 0.074, 1.0, 0.0, "SMOOTHSTEP")
    bsdf.inputs["Emission Color"].default_value = MV.CLINICAL_BLUE
    nt.links.new(MV.math_n(nt, "MULTIPLY", gv.outputs[0], d_r), bsdf.inputs["Emission Strength"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.90), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.06)))
    return mat


def _build_metal(name: str, aid: str, fb: str, scale: float, tint: RGBA, fallback: RGBA, edge_rgba: RGBA, rough: tuple[float, float], metallic: float, aniso: float = 0.48, heat_val: str = "") -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, None, (scale, scale, scale))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", aid, ("ambientcg", fb)), vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=metallic, relief_str=0.26)
    MV.add_bump(nt, MV.noise(nt, vec, 260.0, detail=5.0, rough=0.58).outputs["Fac"], bsdf, 0.05, 0.00016, normal_in=norm_s)
    _add_cavity_wear(nt, bsdf, base_s, vec, fallback, edge_rgba, (0.34, 0.36, 0.39, 1.0), DARK_SHEEN, aniso=aniso)
    if heat_val:
        hv = nt.nodes.new("ShaderNodeValue")
        hv.name, hv.outputs[0].default_value, bsdf.inputs["Emission Color"].default_value = heat_val, 0.0, MV.AMBER_DEEP
        nt.links.new(hv.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


def _build_shrapnel_hot() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_EOD_Shrapnel_Hot_Rim", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (14.0, 14.0, 14.0)), 36.0, detail=5.0, rough=0.60).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), MV.AMBER_GOLD, MV.WHITE_GOLD), bsdf.inputs["Emission Color"])
    MV.set_bsdf(bsdf, ((("Base Color",), (0.16, 0.07, 0.02, 1.0)), (("Metallic",), 0.92), (("Roughness",), 0.22), (("Emission Strength",), 9.5)))
    return mat


def _build_uv_ground(name: str, src: str, aid: str, fb: tuple[str, str], env_root: Any, tint: RGBA, fallback: RGBA, rough: tuple[float, float], norm_str: float, macro_scale: float, spec_lvl: float = 0.20) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(src, aid, fb), mp.outputs["Vector"], box=False, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=norm_str)
    if base_s is not None:
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), macro_scale, detail=6.0, rough=0.66).outputs["Fac"], 0.20, 0.82, 0.68, 1.16, "SMOOTHSTEP"))
        col_s.node.blend_type = "MULTIPLY"; nt.links.new(col_s, bsdf.inputs["Base Color"])
    if norm_str >= 1.0:
        MV.add_bump(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 1.8, detail=7.5, rough=0.72).outputs["Fac"], bsdf, 0.28, 0.025, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), (0.20, 0.18, 0.15, 1.0)), (("Sheen Weight",), 0.0)))
    return mat


def _build_box_pbr(name: str, src: str, aid: str, fb: tuple[str, str], scale: float, tint: RGBA, fallback: RGBA, rough: tuple[float, float], env_root: Any = None, dust_mix: float = 0.0, formwork: bool = False, relief: float = 0.34, bump_dist: float = 0.0022) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, env_root, (scale, scale, scale))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(src, aid, fb), vec, box=True, tint=tint, fallback_rgba=fallback, rough_range=rough, metallic_val=0.0, relief_str=relief, ao_mix=0.62, bump_dist=bump_dist)
    col_s = base_s
    if formwork:
        grit = MV.map_range(nt, MV.noise(nt, vec, 14.0, detail=7.0, rough=0.70).outputs["Fac"], 0.22, 0.82, 0.86, 1.12, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, fallback, (1.0, 1.0, 1.0, 1.0), a_sock=col_s, b_sock=grit) if col_s else MV.mix_n(nt, "RGBA", grit, (0.30, 0.31, 0.32, 1.0), (0.44, 0.45, 0.46, 1.0))
        if base_s is not None: col_s.node.blend_type = "MULTIPLY"
    if dust_mix > 0.0:
        col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, MV.noise(nt, vec, 2.8, detail=5.5, rough=0.65).outputs["Fac"], 0.25, 0.80, 0.0, dust_mix, "SMOOTHSTEP"), fallback, (0.20, 0.18, 0.14, 1.0), a_sock=col_s)
    if col_s is not None: nt.links.new(col_s, bsdf.inputs["Base Color"])
    bsdf.inputs["Base Color"].default_value = fallback
    MV.add_bump(nt, MV.noise(nt, vec, 95.0, detail=5.5, rough=0.65).outputs["Fac"], bsdf, 0.14, 0.0012, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01)))
    return mat


def _build_optic_or_screen(name: str, base_col: RGBA, em_col: RGBA, em_str: float, rough: float, coat: float = 0.92) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), base_col), (("Metallic",), 0.12), (("Roughness",), rough), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.02), (("Emission Color",), em_col), (("Emission Strength",), em_str)))
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build 2K woven Ripstop Nomex PBR, matte-black composite EOD helmet, blast foam, burlap & vibrant organs."""
    roots = local_roots or {}
    env, suit_r = MV.pick_root(roots, "env", "stage1", "hero"), MV.pick_root(roots, "suit", "hero")
    return {
        "nomex_olive": _build_fabric("Mat_EOD_Nomex_Olive", "ambientcg", "Fabric031", ("polyhaven", "hessian_230"), 3.2, (0.056, 0.072, 0.040, 1.0), (0.056, 0.072, 0.040, 1.0), (0.78, 0.88), 0.40, (0.12, 0.15, 0.095, 1.0), relief_str=1.0, bump_dist=0.0058, micro_bump=0.34, ripstop_freq=92.0, glow_name="Nomex_Flash_Glow", glow_col=MV.AMBER_DEEP, edge_only_glow=True, dust_tint=(0.096, 0.082, 0.056, 1.0), dust_root=suit_r, soot_val_name="Suit_Soot_Mix", desat_albedo=True, edge_wear_col=(0.115, 0.132, 0.084, 1.0)),
        "tactical_pad": _build_fabric("Mat_EOD_Tactical_Pad", "ambientcg", "Fabric031", ("polyhaven", "hessian_230"), 3.8, (0.026, 0.035, 0.020, 1.0), (0.026, 0.035, 0.020, 1.0), (0.79, 0.88), 0.36, (0.075, 0.095, 0.060, 1.0), relief_str=1.0, bump_dist=0.0052, micro_bump=0.32, ripstop_freq=108.0, dust_tint=(0.088, 0.075, 0.052, 1.0), dust_root=suit_r, soot_val_name="Pad_Soot_Mix", desat_albedo=True, edge_wear_col=(0.084, 0.098, 0.062, 1.0)),
        "nomex_webbing": _build_fabric("Mat_EOD_Nomex_Webbing", "ambientcg", "Fabric031", ("polyhaven", "hessian_230"), 4.6, (0.068, 0.058, 0.036, 1.0), (0.068, 0.058, 0.036, 1.0), (0.76, 0.86), 0.32, (0.11, 0.095, 0.064, 1.0), relief_str=1.0, bump_dist=0.0044, micro_bump=0.26, soot_val_name="Web_Soot_Mix", desat_albedo=True, edge_wear_col=(0.125, 0.112, 0.080, 1.0)),
        "kevlar_weave": _build_fabric("Mat_EOD_Kevlar_Weave", "polyhaven", "hessian_230", ("ambientcg", "Fabric031"), 26.0, (0.88, 0.56, 0.072, 1.0), (0.70, 0.43, 0.055, 1.0), (0.48, 0.66), 0.14, (0.22, 0.13, 0.02, 1.0), relief_str=0.92, bump_dist=0.0032, micro_bump=0.58, kevlar_weave_freq=104.0, glow_name="Kevlar_Stress_Glow", glow_col=MV.AMBER_GOLD, impact_ring_glow=True, desat_albedo=False),
        "kevlar_weave_alt": _build_fabric("Mat_EOD_Kevlar_Weave_Alt", "polyhaven", "hessian_230", ("ambientcg", "Fabric031"), 30.0, (0.44, 0.24, 0.028, 1.0), (0.32, 0.16, 0.020, 1.0), (0.56, 0.74), 0.12, (0.12, 0.07, 0.015, 1.0), relief_str=0.92, bump_dist=0.0032, micro_bump=0.54, kevlar_weave_freq=88.0, glow_name="Kevlar_Stress_Glow_Alt", glow_col=MV.AMBER_DEEP, impact_ring_glow=True, desat_albedo=False),
        "blast_foam": _build_blast_foam(),
        "ceramic_chest_plate": _build_composite("Mat_EOD_Ceramic_ChestPlate", "ambientcg", "Plastic012A", ("ambientcg", "Plastic013A"), 9.5, (0.088, 0.092, 0.098, 1.0), (0.032, 0.035, 0.039, 1.0), (0.15, 0.16, 0.17, 1.0), (0.48, 0.64), 0.05, vdi_grain=True, soot_val_name="Plate_Soot_Mix"),
        "helmet_shell": _build_composite("Mat_EOD_Helmet_Shell", "ambientcg", "Plastic012A", ("ambientcg", "Plastic013A"), 10.5, (0.095, 0.100, 0.106, 1.0), (0.026, 0.028, 0.032, 1.0), (0.17, 0.18, 0.19, 1.0), (0.52, 0.68), 0.04, vdi_grain=True, soot_val_name="Helmet_Soot_Mix"),
        "mannequin_body": _build_composite("Mat_EOD_Mannequin_Body", "ambientcg", "Leather034D", ("ambientcg", "Rubber004"), 16.0, (0.088, 0.087, 0.085, 1.0), (0.031, 0.031, 0.033, 1.0), (0.105, 0.106, 0.110, 1.0), (0.58, 0.76), 0.02, dust_root=suit_r, dust_z_hi=0.048, soot_val_name="Boot_Soot_Mix"),
        "parkerized_steel": _build_metal("Mat_EOD_Parkerized_Steel", "Metal009", "Metal032", 6.5, (0.24, 0.26, 0.28, 1.0), (0.14, 0.16, 0.18, 1.0), (0.50, 0.53, 0.56, 1.0), (0.26, 0.40), 0.92, 0.48),
        "bolt_steel": _build_metal("Mat_EOD_Bolt_Steel", "Metal009", "Metal032", 14.0, (0.30, 0.33, 0.36, 1.0), (0.18, 0.20, 0.23, 1.0), (0.64, 0.68, 0.72, 1.0), (0.24, 0.32), 0.92, 0.55),
        "chrome_piston": _build_metal("Mat_EOD_Chrome_Piston", "Metal009", "Metal032", 9.0, (0.86, 0.88, 0.91, 1.0), (0.76, 0.79, 0.82, 1.0), (0.95, 0.96, 0.98, 1.0), (0.08, 0.16), 0.98, 0.60),
        "shrapnel_steel": _build_metal("Mat_EOD_Shrapnel_Steel", "Metal032", "Metal009", 11.0, (0.055, 0.064, 0.080, 1.0), (0.026, 0.032, 0.042, 1.0), (0.48, 0.54, 0.62, 1.0), (0.18, 0.30), 0.96, 0.58, "Shrapnel_Heat"),
        "shrapnel_hot": _build_shrapnel_hot(),
        "robot_chassis": _build_metal("Mat_EOD_Robot_Chassis", "Metal009", "Metal032", 5.2, (0.22, 0.24, 0.22, 1.0), (0.13, 0.145, 0.14, 1.0), (0.46, 0.49, 0.50, 1.0), (0.34, 0.50), 0.82, 0.42),
        "rubber_track": _build_box_pbr("Mat_EOD_Rubber_Track", "ambientcg", "Rubber004", ("ambientcg", "Plastic012A"), 14.0, (0.12, 0.118, 0.115, 1.0), (0.036, 0.035, 0.034, 1.0), (0.76, 0.88), None, dust_mix=0.08),
        "robot_lens": _build_optic_or_screen("Mat_EOD_Robot_Lens", (0.02, 0.04, 0.06, 1.0), (0.76, 0.92, 1.0, 1.0), 2.8, 0.02),
        "console_screen": _build_optic_or_screen("Mat_EOD_Console_Screen", (0.03, 0.08, 0.05, 1.0), (0.14, 0.74, 0.38, 1.0), 1.80, 0.06),
        "ied_wire_red": _build_optic_or_screen("Mat_EOD_IED_Wire_Red", (0.58, 0.035, 0.025, 1.0), (0.0, 0.0, 0.0, 1.0), 0.0, 0.32, coat=0.25),
        "ied_wire_yellow": _build_optic_or_screen("Mat_EOD_IED_Wire_Yellow", (0.72, 0.52, 0.03, 1.0), (0.0, 0.0, 0.0, 1.0), 0.0, 0.34, coat=0.22),
        "ied_tape_black": _build_optic_or_screen("Mat_EOD_IED_Tape_Black", (0.018, 0.019, 0.021, 1.0), (0.0, 0.0, 0.0, 1.0), 0.0, 0.40, coat=0.14),
        "scorch_char": _build_metal("Mat_EOD_Scorch_Char", "Metal032", "Metal009", 14.0, (0.04, 0.038, 0.036, 1.0), (0.012, 0.011, 0.010, 1.0), (0.38, 0.40, 0.42, 1.0), (0.72, 0.95), 0.22, 0.35),
        "explosive_charge": _build_composite("Mat_EOD_Explosive_Charge", "ambientcg", "Fabric031", ("ambientcg", "Plastic013A"), 12.0, (0.28, 0.31, 0.19, 1.0), (0.13, 0.145, 0.088, 1.0), (0.22, 0.24, 0.16, 1.0), (0.62, 0.78), 0.02),
        "hazard_yellow": _build_metal("Mat_EOD_Hazard_Yellow", "Metal009", "Metal032", 5.5, (0.74, 0.52, 0.045, 1.0), (0.56, 0.38, 0.03, 1.0), (0.70, 0.54, 0.18, 1.0), (0.56, 0.78), 0.08, 0.14),
        "heart_tissue": MO.build_wet_organ("Mat_EOD_Heart_Tissue", (0.26, 0.010, 0.012, 1.0), (0.68, 0.030, 0.032, 1.0), 0.18, (0.85, 0.08, 0.06), 0.88, 0.05, 0.16, 8.5, 0.36, "Heart_Tissue_Glow", (0.94, 0.065, 0.055, 1.0), vascular=True, translucent_alpha=0.98, default_glow=1.65, ao_sculpt=True, rim_em_pow=1.45, rim_em_floor=0.20),
        "vessel_tissue": MO.build_wet_organ("Mat_EOD_Vessel_Tissue", (0.14, 0.006, 0.010, 1.0), (0.34, 0.018, 0.024, 1.0), 0.12, (0.75, 0.08, 0.08), 0.72, 0.07, 0.22, 9.0, 0.28, "Vessel_Tissue_Glow", (0.72, 0.04, 0.035, 1.0), vascular=False, translucent_alpha=0.72, default_glow=0.40, ao_sculpt=True, rim_em_pow=1.80, rim_em_floor=0.10),
        "lung_tissue": MO.build_wet_organ("Mat_EOD_Lung_Tissue", (0.68, 0.16, 0.17, 1.0), (0.96, 0.34, 0.30, 1.0), 0.36, (0.96, 0.28, 0.24), 0.78, 0.06, 0.20, 6.4, 0.42, "Lung_Tissue_Glow", (1.0, 0.36, 0.32, 1.0), vascular=True, translucent_alpha=0.38, default_glow=1.35, fresnel_translucent=True, rim_em_pow=1.30, rim_em_floor=0.26),
        "bronchial_cartilage": MO.build_wet_organ("Mat_EOD_Bronchial_Cartilage", (0.74, 0.80, 0.86, 1.0), (0.94, 0.96, 0.98, 1.0), 0.24, (0.85, 0.62, 0.58), 0.66, 0.08, 0.26, 9.0, 0.24, "Bronchi_Glow", (0.68, 0.90, 1.0, 1.0), default_glow=1.18, ao_sculpt=True),
        "inner_ear_tissue": MO.build_eardrum_membrane(),
        "inner_ear_bone": MO.build_wet_organ("Mat_EOD_InnerEar_Bone", (0.86, 0.54, 0.10, 1.0), (1.0, 0.80, 0.24, 1.0), 0.16, (0.95, 0.72, 0.36), 0.38, 0.14, 0.30, 12.0, 0.18, "Ear_Cochlea_Glow", (1.0, 0.72, 0.18, 1.0), default_glow=1.65, ao_sculpt=True),
        "concrete_pad": _build_uv_ground("Mat_EOD_Concrete_Pad", "polyhaven", "concrete_floor_worn_001", ("ambientcg", "Concrete031"), env, (0.76, 0.73, 0.68, 1.0), (0.35, 0.33, 0.30, 1.0), (0.72, 0.88), 0.90, 0.18, spec_lvl=0.18),
        "desert_terrain": _build_uv_ground("Mat_EOD_Desert_Terrain", "polyhaven", "aerial_rocks_04", ("polyhaven", "dirt_floor"), env, (0.74, 0.62, 0.46, 1.0), (0.36, 0.28, 0.19, 1.0), (0.91, 0.97), 1.12, 0.22, spec_lvl=0.07),
        "concrete_barrier": _build_box_pbr("Mat_EOD_Concrete_Barrier", "polyhaven", "concrete_floor_worn_001", ("ambientcg", "Concrete031"), 0.85, (0.64, 0.65, 0.66, 1.0), (0.34, 0.35, 0.36, 1.0), (0.78, 0.92), None, formwork=True),
        "wood_crate": _build_box_pbr("Mat_EOD_Wood_Crate", "polyhaven", "weathered_planks", ("ambientcg", "Wood051"), 1.65, (0.64, 0.48, 0.28, 1.0), (0.28, 0.20, 0.11, 1.0), (0.72, 0.88), None, dust_mix=0.14, relief=0.56, bump_dist=0.0032),
        "sandbag_burlap": MO.build_sandbag_burlap(_fetch_pbr, _wire_pbr_core),
        **MV.build_vfx_materials(roots),
    }
