"""catapult_materials.py — Real 2K PBR Naval Aviation, Matte Non-Skid Deck, Battleship Hull & UV Grate Materials (Ep #16, <= 348 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import catapult_mat_beats as MB
import catapult_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
VEC3 = MV.VEC3
NAVAL_SPEC: RGBA = (0.18, 0.21, 0.24, 1.0)


def _fetch_pbr(primary: tuple[str, str], fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in ((primary, fallback) if fallback else (primary,)):
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue  # noqa: BLE001
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    tex.image = img
    if box: tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex


def _wire_pbr_core(nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *, box: bool, tint: RGBA, fallback_rgba: RGBA, rough_rng: tuple[float, float], metallic_val: float, bump_str: float, bump_dist: float = 0.0016, ao_mix: float = 0.52) -> tuple[Any, Any]:
    base_s = None
    if "albedo" in maps:
        base_s = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=_img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box).outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_s is not None:
        base_s = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=_img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box).outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"
    r_src = _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box).outputs["Color"] if "roughness" in maps else MV.noise(nt, vec_sock, 75.0, detail=6.0).outputs["Fac"]
    nt.links.new(MV.map_range(nt, r_src, 0.10 if "roughness" in maps else 0.20, 0.90 if "roughness" in maps else 0.80, rough_rng[0], rough_rng[1]), bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05:
        nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val
    norm_s = None
    if not box and "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", float(bump_str)
        nt.links.new(_img_tex(nt, maps["normal"], vec_sock, non_color=True, box=False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); norm_s = nm.outputs["Normal"]
    elif bump_str > 1e-4:
        h_path = maps.get("displacement") or maps.get("roughness")
        if h_path is not None: norm_s = MV.add_bump(nt, _img_tex(nt, h_path, vec_sock, non_color=True, box=box).outputs["Color"], bsdf, min(0.50, bump_str), bump_dist)
    return base_s, norm_s


def _build_solid_pbr(
    name: str, sc: float, primary: tuple[str, str], fallback: tuple[str, str] | None,
    tint: RGBA, fb: RGBA, edge: RGBA, rough: tuple[float, float], met: float,
    bump: float = 0.24, aniso: float = 0.28, coat: float = 0.0, wear_max: float = 0.26,
    bump_dist: float = 0.0014, coord_obj: Any = None, *, oil_sheen: float = 0.0, aero_panel: bool = False, naval_hull: bool = False,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, coord_obj, (sc, sc, sc))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(primary, fallback), vec, box=True, tint=tint, fallback_rgba=fb, rough_rng=rough, metallic_val=met, bump_str=bump, bump_dist=bump_dist)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.65 if naval_hull else (0.24 if oil_sheen > 0.0 else 0.20)
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (fb[0] * 0.24, fb[1] * 0.24, fb[2] * 0.24, 1.0), fb, b_sock=base_s)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 88.0, detail=6.0, rough=0.60).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.542, 0.618, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.34, 0.78, 0.0, wear_max, "SMOOTHSTEP"), clamp=True)
    col_s = MV.mix_n(nt, "RGBA", wear, fb, edge, a_sock=ao_col)
    r_base = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].is_linked else None
    spec_lvl = 0.48

    if oil_sheen > 0.0:
        ovec = MV.obj_vec(nt, coord_obj, (sc * 0.55, sc * 1.85, sc * 1.85))
        oil_m = MV.map_range(nt, MV.domain_warp_noise(nt, ovec, 1.4, 0.36, 4.2, detail=6.0, rough=0.62), 0.42, 0.76, 0.0, oil_sheen, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", oil_m, v1=0.62, clamp=True), fb, (0.022, 0.025, 0.030, 1.0), a_sock=col_s)
        nt.links.new(MV.mix_n(nt, "FLOAT", oil_m, rough[0], max(0.08, rough[0] * 0.48), a_sock=r_base), bsdf.inputs["Roughness"])
        c_in = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
        if c_in is not None: nt.links.new(MV.math_n(nt, "ADD", v0=coat, s1=MV.math_n(nt, "MULTIPLY", oil_m, v1=0.52), clamp=True), c_in)
        MV.set_bsdf(bsdf, ((("Coat Roughness", "Clearcoat Roughness"), 0.07),))
        spec_lvl = 0.62
    elif aero_panel:
        # Weathered US Navy low-vis TPS aerospace skin: 3-axis recessed panel seams + rivet bump + corrosion touch-ups + airflow oil grime
        pvec, svec = MV.obj_vec(nt, coord_obj, (0.52, 0.52, 0.52)), MV.obj_vec(nt, coord_obj, (0.20, 2.10, 2.10))
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, coord_obj), sep.inputs["Vector"])
        sx = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], v1=2.45))), 0.0, 0.048, 1.0, 0.0, "SMOOTHSTEP")
        sy = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], v1=2.15))), 0.0, 0.044, 1.0, 0.0, "SMOOTHSTEP")
        sz = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], v1=2.80))), 0.0, 0.042, 0.85, 0.0, "SMOOTHSTEP")
        seam_raw = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MAXIMUM", sx, sy, clamp=True), sz, clamp=True)
        seam = MV.math_n(nt, "MULTIPLY", seam_raw, v1=0.56, clamp=True)
        vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 32.0
        nt.links.new(MV.obj_vec(nt, coord_obj), vor.inputs["Vector"])
        rivet = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, vor.outputs["Distance"], 0.0, 0.24, 0.35, 0.0, "SMOOTHSTEP"), seam_raw, clamp=True)
        patch = MV.map_range(nt, MV.domain_warp_noise(nt, pvec, 0.85, 0.42, 1.85, detail=5.5, rough=0.60), 0.26, 0.74, 0.0, 1.0, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 0.58, fb, (0.88, 0.90, 0.93, 1.0), a_sock=col_s, b_sock=MV.mix_n(nt, "RGBA", patch, (0.72, 0.76, 0.82, 1.0), (1.03, 1.04, 1.06, 1.0)))
        col_s.node.blend_type = "MULTIPLY"
        streak = MV.map_range(nt, MV.domain_warp_noise(nt, svec, 1.15, 0.38, 3.8, detail=5.5, rough=0.62), 0.40, 0.78, 0.0, 0.44, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", streak, fb, (0.06, 0.07, 0.085, 1.0), a_sock=col_s)
        col_s = MV.mix_n(nt, "RGBA", seam, fb, (0.045, 0.052, 0.062, 1.0), a_sock=col_s)
        MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ADD", seam, rivet, clamp=True)), bsdf, strength=0.30, distance=0.0018, normal_in=norm_s)
        gloss_m = MV.map_range(nt, MV.noise(nt, svec, 2.8, detail=5.0, rough=0.55).outputs["Fac"], 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "FLOAT", gloss_m, rough[1], rough[0], a_sock=r_base), bsdf.inputs["Roughness"])
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.20)))
        spec_lvl = 0.46
    elif naval_hull:
        # Weathered US Navy battleship-grey steel hull plating with vertical salt/rust streaks, hull plate seams & exhaust grime!
        vvec = MV.obj_vec(nt, coord_obj, (0.35, 0.35, 0.10))
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, coord_obj), sep.inputs["Vector"])
        pz_line = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], v1=1.35))), 0.0, 0.026, 0.32, 0.0, "SMOOTHSTEP")
        grime = MV.map_range(nt, MV.domain_warp_noise(nt, vvec, 1.4, 0.32, 4.0, detail=6.0, rough=0.62), 0.50, 0.84, 0.0, 0.28, "SMOOTHSTEP")
        salt = MV.map_range(nt, MV.domain_warp_noise(nt, vvec, 2.0, 0.28, 5.4, detail=5.0, rough=0.58), 0.58, 0.88, 0.0, 0.14, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", grime, fb, (0.065, 0.072, 0.082, 1.0), a_sock=col_s)
        col_s = MV.mix_n(nt, "RGBA", pz_line, fb, (0.08, 0.09, 0.10, 1.0), a_sock=col_s)
        col_s = MV.mix_n(nt, "RGBA", salt, fb, (0.36, 0.40, 0.44, 1.0), a_sock=col_s)
        MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", v0=1.0, s1=pz_line), bsdf, strength=0.22, distance=0.0020, normal_in=norm_s)
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), 0.0),))
        spec_lvl = 0.34
    else:
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))

    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), NAVAL_SPEC)))
    return mat


def _build_deck_nonskid_uv() -> bpy.types.Material:
    """Gritty matte dark US Navy non-skid flight deck (`Roughness 0.80..0.92`, micro-grit bump, Specular 0.22, Coat 0.0 -> ZERO bowling-alley puddle!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cat_DeckNonSkidUV", principled=True)
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    m_pri = _fetch_pbr(("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"))
    m_sc = _fetch_pbr(("polyhaven", "asphalt_pit_lane"), ("ambientcg", "Asphalt033"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, m_pri, uv, box=False, tint=(0.30, 0.32, 0.35, 1.0), fallback_rgba=(0.048, 0.052, 0.058, 1.0), rough_rng=(0.82, 0.92), metallic_val=0.03, bump_str=0.92, ao_mix=0.62)
    # Fine micro-grit non-skid epoxy texture bump so deck reads rugged matte even at low grazing angles (1620)!
    grit = MV.noise(nt, uv, 36.0, detail=8.0, rough=0.78).outputs["Fac"]
    MV.add_bump(nt, grit, bsdf, strength=0.45, distance=0.0026, normal_in=norm_s)
    scuff_fac = MV.map_range(nt, MV.domain_warp_noise(nt, uv, 0.16, 0.32, 0.38, detail=5.0, rough=0.60), 0.34, 0.72, 0.0, 0.52, "SMOOTHSTEP")
    if "albedo" in m_sc and base_s is not None:
        t_sc = _img_tex(nt, m_sc["albedo"], uv, non_color=False, box=False)
        sc_dark = MV.mix_n(nt, "RGBA", 1.0, (0.036, 0.038, 0.042, 1.0), (0.20, 0.21, 0.23, 1.0), a_sock=t_sc.outputs["Color"])
        sc_dark.node.blend_type = "MULTIPLY"
        deck_col = MV.mix_n(nt, "RGBA", scuff_fac, (0.048, 0.052, 0.058, 1.0), (0.025, 0.027, 0.032, 1.0), a_sock=base_s, b_sock=sc_dark)
    else:
        deck_col = base_s
    if deck_col is not None:
        nt.links.new(deck_col, bsdf.inputs["Base Color"])
    # Keep Roughness strictly matte 0.80..0.92 & Coat = 0.0 (NO glossy wet bowling-alley puddles!)
    nt.links.new(MV.map_range(nt, grit, 0.15, 0.85, 0.80, 0.92, "SMOOTHSTEP"), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))
    return mat


def _build_trough_catwalk_grate_uv() -> bpy.types.Material:
    """Crisp UV-mapped dark industrial diamond-plate steel floor (`DiamondPlate001` UV projection -> ZERO stretched parallel streaks in 1868!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cat_TroughCatwalkGrate", principled=True)
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    maps = _fetch_pbr(("ambientcg", "DiamondPlate001"), ("ambientcg", "Metal009"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, uv, box=False, tint=(0.085, 0.095, 0.112, 1.0), fallback_rgba=(0.036, 0.042, 0.050, 1.0), rough_rng=(0.48, 0.68), metallic_val=0.62, bump_str=0.65, ao_mix=0.65)
    grime = MV.map_range(nt, MV.domain_warp_noise(nt, uv, 0.6, 0.35, 1.8, detail=5.0, rough=0.62), 0.36, 0.78, 0.0, 0.45, "SMOOTHSTEP")
    if base_s is not None:
        nt.links.new(MV.mix_n(nt, "RGBA", grime, (0.036, 0.042, 0.050, 1.0), (0.015, 0.018, 0.022, 1.0), a_sock=base_s), bsdf.inputs["Base Color"])
    if norm_s is not None:
        nt.links.new(norm_s, bsdf.inputs["Normal"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.40), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_canopy_glass() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_CanopyGlass")
    tr, gl, lw, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (0.66, 0.60, 0.48, 1.0), (1.0, 0.88, 0.64, 1.0), 0.018, 0.22
    nt.links.new(MV.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.08, 0.66, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def _build_hud_green() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_HudGreen")
    tr, em, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value, em.inputs["Color"].default_value, em.inputs["Strength"].default_value, ms.inputs["Fac"].default_value = (0.60, 0.98, 0.72, 1.0), (0.12, 1.0, 0.36, 1.0), 1.4, 0.32
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def _build_island_bridge_glass() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_Cat_IslandBridgeGlass", principled=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
    nt.links.new(MV.mix_n(nt, "RGBA", lw.outputs["Facing"], (0.012, 0.026, 0.042, 1.0), (0.048, 0.082, 0.118, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.045), (("Metallic",), 0.14), (("IOR",), 1.52), (("Specular IOR Level", "Specular"), 0.72), (("Coat Weight", "Clearcoat"), 0.88), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_simple_dark(name: str, rgba: RGBA, rough: float, met: float, coat: float = 0.0) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), rgba), (("Roughness",), rough), (("Metallic",), met), (("Specular IOR Level", "Specular"), 0.42), (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.06)))
    return mat


def _build_ocean_water_uv() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_Cat_OceanWaterUV", principled=True)
    uv, ovec, fm = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], MV.obj_vec(nt, None, (1.0, 1.0, 1.0)), _fetch_pbr(("ambientcg", "Foam003"))
    wvec = MV.obj_vec(nt, None, (1.0, 1.65, 1.0))
    w_swell = MV.domain_warp_noise(nt, ovec, 0.04, 0.55, 0.075, detail=6.0, rough=0.58)
    w_chop = MV.noise(nt, wvec, 0.44, detail=7.0, rough=0.66).outputs["Fac"]
    w_rip = MV.noise(nt, wvec, 2.25, detail=7.0, rough=0.68).outputs["Fac"]
    w_micro = MV.noise(nt, wvec, 6.20, detail=6.0, rough=0.62).outputs["Fac"]
    crest = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", w_swell, v1=0.56), MV.math_n(nt, "MULTIPLY", w_chop, v1=0.44)), 0.56, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    sea_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, w_swell, 0.18, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.002, 0.014, 0.042, 1.0), (0.006, 0.046, 0.088, 1.0))
    foam_fac = MV.math_n(nt, "MULTIPLY", crest, v1=0.80, clamp=True)
    if "albedo" in fm:
        t_fa = _img_tex(nt, fm["albedo"], uv, non_color=False, box=False)
        if "opacity" in fm: foam_fac = MV.math_n(nt, "MULTIPLY", crest, _img_tex(nt, fm["opacity"], uv, non_color=True, box=False).outputs["Color"], clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", foam_fac, (0.006, 0.046, 0.088, 1.0), (0.93, 0.97, 1.0, 1.0), a_sock=sea_col, b_sock=t_fa.outputs["Color"]), bsdf.inputs["Base Color"])
    else:
        nt.links.new(MV.mix_n(nt, "RGBA", foam_fac, (0.006, 0.046, 0.088, 1.0), (0.92, 0.96, 1.0, 1.0), a_sock=sea_col), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", foam_fac, 0.05, 0.46, a_sock=MV.map_range(nt, w_micro, 0.18, 0.82, 0.025, 0.085, "SMOOTHSTEP")), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.333), (("Specular IOR Level", "Specular"), 0.78), (("Coat Weight", "Clearcoat"), 0.0)))
    h_big = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", w_swell, v1=0.42), MV.math_n(nt, "MULTIPLY", w_chop, v1=0.34))
    h_mix = MV.math_n(nt, "ADD", h_big, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", w_rip, v1=0.16), MV.math_n(nt, "MULTIPLY", w_micro, v1=0.08)))
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 1.0, 0.34
    nt.links.new(h_mix, bmp.inputs["Height"])
    if "normal" in fm:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", 0.38
        nt.links.new(_img_tex(nt, fm["normal"], uv, non_color=True, box=False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_ocean_wake_foam() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_OceanWakeFoam")
    uv, fm, bsdf = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], _fetch_pbr(("ambientcg", "Foam003")), nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1.0)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.44), (("IOR",), 1.333), (("Subsurface Weight", "Subsurface"), 0.38), (("Emission Color", "Emission"), (0.94, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.16)))
    if "albedo" in fm: nt.links.new(_img_tex(nt, fm["albedo"], uv, non_color=False, box=False).outputs["Color"], bsdf.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv, sep.inputs["Vector"])
    eu = MV.math_n(nt, "MULTIPLY", sep.outputs["X"], MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True), clamp=True)
    ev = MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["Y"], clamp=True), clamp=True)
    lace = MV.map_range(nt, MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (0.28, 0.36, 0.28)), 1.6, 0.45, 3.6, detail=6.0, rough=0.64), 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    mask = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, MV.math_n(nt, "MULTIPLY", eu, ev), 0.0, 0.022, 0.0, 0.96, "SMOOTHSTEP"), lace, clamp=True)
    if "opacity" in fm: mask = MV.math_n(nt, "MULTIPLY", mask, MV.map_range(nt, _img_tex(nt, fm["opacity"], uv, non_color=True, box=False).outputs["Color"], 0.0, 1.0, 0.35, 1.0), clamp=True)
    MV.mix_transparent(nt, mask, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat


def _build_worklamp_glow() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_WorklampGlow")
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.78, 0.50, 1.0), 4.5
    MV.shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _pulse_material_emission(mat: bpy.types.Material, windows: tuple[tuple[int, int, float], ...]) -> None:
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or "Emission Strength" not in bsdf.inputs: return
    ec = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if ec is not None: ec.default_value = (1.0, 0.62, 0.14, 1.0)
    es = bsdf.inputs["Emission Strength"]; es.default_value = 0.0; es.keyframe_insert("default_value", frame=1)
    for f0, f1, peak in windows:
        for fi, val in ((max(1, f0 - 1), 0.0), ((f0 + f1) // 2, peak), (f1 + 1, 0.0)):
            es.default_value = float(val); es.keyframe_insert("default_value", frame=fi)


# Declarative smooth 2K PBR table: (key, mat_name, scale, primary, fallback, tint, fb, edge, rough, met, bump, aniso, coat, wear, env_coord)
_SOLID_SPECS: tuple[tuple[Any, ...], ...] = (
    ("jet_airframe_grey", "Mat_Cat_JetAirframeGrey", 0.36, ("ambientcg", "Metal049A"), ("ambientcg", "MetalPlates013"), (0.31, 0.35, 0.40, 1.0), (0.28, 0.32, 0.37, 1.0), (0.48, 0.52, 0.58, 1.0), (0.34, 0.58), 0.30, 0.12, 0.28, 0.08, 0.24, False),
    ("jet_wing_panel", "Mat_Cat_JetWingPanel", 0.42, ("ambientcg", "MetalPlates013"), ("ambientcg", "Metal049A"), (0.20, 0.24, 0.29, 1.0), (0.17, 0.21, 0.26, 1.0), (0.38, 0.42, 0.48, 1.0), (0.36, 0.60), 0.28, 0.14, 0.26, 0.08, 0.24, False),
    ("jet_radome_dark", "Mat_Cat_JetRadomeDark", 0.85, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.17, 0.19, 0.22, 1.0), (0.058, 0.066, 0.078, 1.0), (0.24, 0.26, 0.29, 1.0), (0.42, 0.74), 0.08, 0.20, 0.0, 0.04, 0.20, False),
    ("jet_nozzle_titanium", "Mat_Cat_JetNozzleTitanium", 1.20, ("ambientcg", "Metal051A"), ("ambientcg", "Metal049A"), (0.26, 0.25, 0.31, 1.0), (0.13, 0.13, 0.16, 1.0), (0.70, 0.64, 0.54, 1.0), (0.16, 0.32), 0.96, 0.24, 0.66, 0.12, 0.28, False),
    ("jet_aft_titanium", "Mat_Cat_JetAftTitanium", 1.05, ("ambientcg", "Metal051A"), ("ambientcg", "Metal009"), (0.16, 0.155, 0.19, 1.0), (0.075, 0.072, 0.090, 1.0), (0.46, 0.42, 0.36, 1.0), (0.20, 0.38), 0.94, 0.26, 0.62, 0.10, 0.32, False),
    ("gear_oleo_chrome", "Mat_Cat_GearOleoChrome", 1.40, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.86, 0.90, 0.94, 1.0), (0.82, 0.86, 0.90, 1.0), (0.96, 0.98, 1.0, 1.0), (0.12, 0.22), 0.98, 0.09, 0.55, 0.08, 0.10, False),
    ("gear_strut_white", "Mat_Cat_GearStrutWhite", 1.10, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.74, 0.75, 0.73, 1.0), (0.70, 0.71, 0.69, 1.0), (0.46, 0.48, 0.50, 1.0), (0.30, 0.48), 0.12, 0.14, 0.12, 0.26, 0.16, False),
    ("gear_wheel_aluminum", "Mat_Cat_GearWheelAluminum", 1.60, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.14, 0.15, 0.17, 1.0), (0.14, 0.15, 0.17, 1.0), (0.42, 0.44, 0.48, 1.0), (0.28, 0.44), 0.82, 0.18, 0.42, 0.0, 0.22, False),
    ("gear_tire_rubber", "Mat_Cat_GearTireRubber", 2.40, ("ambientcg", "Rubber004"), ("ambientcg", "Asphalt033"), (0.12, 0.125, 0.13, 1.0), (0.028, 0.030, 0.032, 1.0), (0.14, 0.14, 0.15, 1.0), (0.72, 0.90), 0.0, 0.34, 0.0, 0.0, 0.14, False),
    ("wheel_well_dark", "Mat_Cat_WheelWellDark", 1.20, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.06, 0.065, 0.075, 1.0), (0.020, 0.022, 0.026, 1.0), (0.12, 0.13, 0.14, 1.0), (0.74, 0.90), 0.35, 0.20, 0.10, 0.0, 0.10, False),
    ("shuttle_forged_steel", "Mat_Cat_ShuttleForgedSteel", 1.20, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.46, 0.49, 0.54, 1.0), (0.18, 0.20, 0.23, 1.0), (0.84, 0.86, 0.88, 1.0), (0.20, 0.38), 0.94, 0.24, 0.50, 0.06, 0.34, False),
    ("holdback_steel", "Mat_Cat_HoldbackSteel", 1.60, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.42, 0.45, 0.49, 1.0), (0.38, 0.41, 0.45, 1.0), (0.86, 0.88, 0.90, 1.0), (0.18, 0.32), 0.95, 0.18, 0.54, 0.06, 0.32, False),
    ("holdback_band_yellow", "Mat_Cat_HoldbackBandYellow", 1.80, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.84, 0.54, 0.03, 1.0), (0.78, 0.50, 0.03, 1.0), (0.72, 0.74, 0.76, 1.0), (0.32, 0.48), 0.22, 0.16, 0.18, 0.22, 0.28, False),
    ("jbd_baffle_armor", "Mat_Cat_JbdBaffleArmor", 0.42, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.32, 0.36, 0.41, 1.0), (0.16, 0.18, 0.22, 1.0), (0.68, 0.70, 0.74, 1.0), (0.30, 0.54), 0.80, 0.24, 0.38, 0.06, 0.28, False),
    ("jbd_scorch_steel", "Mat_Cat_JbdScorchSteel", 0.55, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.14, 0.145, 0.155, 1.0), (0.042, 0.045, 0.050, 1.0), (0.22, 0.23, 0.25, 1.0), (0.42, 0.76), 0.64, 0.26, 0.22, 0.04, 0.18, False),
    ("jbd_stripe_hazard", "Mat_Cat_JbdStripeHazard", 0.75, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.86, 0.58, 0.04, 1.0), (0.78, 0.52, 0.04, 1.0), (0.34, 0.36, 0.38, 1.0), (0.46, 0.66), 0.14, 0.18, 0.10, 0.0, 0.24, False),
    ("cyl_outer_steel", "Mat_Cat_CylOuterSteel", 0.65, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.30, 0.34, 0.39, 1.0), (0.12, 0.14, 0.17, 1.0), (0.76, 0.79, 0.83, 1.0), (0.22, 0.44), 0.92, 0.26, 0.48, 0.08, 0.34, False),
    ("cyl_bore_stainless", "Mat_Cat_CylBoreStainless", 1.20, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.76, 0.80, 0.84, 1.0), (0.70, 0.74, 0.78, 1.0), (0.94, 0.96, 0.98, 1.0), (0.13, 0.26), 0.97, 0.14, 0.64, 0.10, 0.18, False),
    ("piston_chrome", "Mat_Cat_PistonChrome", 1.30, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.84, 0.88, 0.92, 1.0), (0.80, 0.84, 0.88, 1.0), (0.96, 0.98, 1.0, 1.0), (0.11, 0.22), 0.99, 0.10, 0.62, 0.16, 0.14, False),
    ("steam_pipe_insulated", "Mat_Cat_SteamPipeInsulated", 0.75, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.42, 0.44, 0.48, 1.0), (0.13, 0.14, 0.16, 1.0), (0.66, 0.68, 0.72, 1.0), (0.34, 0.54), 0.74, 0.24, 0.26, 0.04, 0.24, False),
    ("brass_valve", "Mat_Cat_BrassValve", 1.50, ("ambientcg", "Metal051A"), ("ambientcg", "Metal009"), (0.76, 0.56, 0.22, 1.0), (0.58, 0.42, 0.16, 1.0), (0.92, 0.76, 0.42, 1.0), (0.18, 0.34), 0.96, 0.18, 0.52, 0.08, 0.28, False),
    ("valve_wheel_red", "Mat_Cat_ValveWheelRed", 1.40, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.24, 0.015, 0.010, 1.0), (0.18, 0.012, 0.008, 1.0), (0.36, 0.34, 0.34, 1.0), (0.42, 0.62), 0.28, 0.22, 0.12, 0.08, 0.24, False),
    ("cutaway_section_steel", "Mat_Cat_CutawaySectionSteel", 2.00, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.26, 0.29, 0.33, 1.0), (0.22, 0.25, 0.29, 1.0), (0.52, 0.56, 0.60, 1.0), (0.26, 0.42), 0.92, 0.16, 0.54, 0.06, 0.18, False),
    ("brand_subplate_parkerized", "Mat_Cat_BrandSubplateParkerized", 1.80, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.08, 0.09, 0.105, 1.0), (0.028, 0.032, 0.038, 1.0), (0.16, 0.18, 0.20, 1.0), (0.60, 0.78), 0.62, 0.18, 0.14, 0.0, 0.14, False),
    ("deck_nonskid_box", "Mat_Cat_DeckNonSkidBox", 0.14, ("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"), (0.30, 0.32, 0.35, 1.0), (0.048, 0.052, 0.058, 1.0), (0.16, 0.17, 0.19, 1.0), (0.82, 0.92), 0.03, 0.44, 0.0, 0.0, 0.14, True),
    ("deck_stripe_white", "Mat_Cat_DeckStripeWhite", 0.45, ("ambientcg", "Asphalt033"), None, (0.84, 0.85, 0.86, 1.0), (0.72, 0.74, 0.76, 1.0), (0.45, 0.46, 0.48, 1.0), (0.76, 0.90), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("deck_stripe_yellow", "Mat_Cat_DeckStripeYellow", 0.45, ("ambientcg", "Asphalt033"), None, (0.90, 0.64, 0.06, 1.0), (0.76, 0.52, 0.05, 1.0), (0.44, 0.36, 0.14, 1.0), (0.76, 0.90), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("deck_stripe_red", "Mat_Cat_DeckStripeRed", 0.45, ("ambientcg", "Asphalt033"), None, (0.72, 0.09, 0.06, 1.0), (0.52, 0.07, 0.05, 1.0), (0.36, 0.14, 0.12, 1.0), (0.76, 0.90), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("carrier_hull_grey", "Mat_Cat_CarrierHullGrey", 0.42, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.26, 0.30, 0.34, 1.0), (0.20, 0.23, 0.27, 1.0), (0.42, 0.46, 0.50, 1.0), (0.58, 0.76), 0.24, 0.20, 0.12, 0.0, 0.16, False),
    ("carrier_hull_red", "Mat_Cat_CarrierHullRed", 0.30, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.30, 0.065, 0.048, 1.0), (0.26, 0.052, 0.038, 1.0), (0.38, 0.16, 0.13, 1.0), (0.56, 0.76), 0.16, 0.20, 0.10, 0.0, 0.16, False),
    ("island_radar_panel", "Mat_Cat_IslandRadarPanel", 0.55, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.20, 0.23, 0.27, 1.0), (0.16, 0.19, 0.23, 1.0), (0.36, 0.40, 0.45, 1.0), (0.54, 0.72), 0.32, 0.18, 0.12, 0.0, 0.14, False),
    ("island_window_frame", "Mat_Cat_IslandWindowFrame", 0.80, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.08, 0.09, 0.11, 1.0), (0.028, 0.032, 0.040, 1.0), (0.16, 0.18, 0.20, 1.0), (0.58, 0.76), 0.58, 0.16, 0.10, 0.0, 0.12, False),
    ("island_spy1_face", "Mat_Cat_IslandSpy1Face", 0.55, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.36, 0.40, 0.45, 1.0), (0.30, 0.34, 0.39, 1.0), (0.48, 0.52, 0.57, 1.0), (0.50, 0.66), 0.20, 0.16, 0.10, 0.0, 0.14, False),
    ("satcom_radome_white", "Mat_Cat_SatcomRadomeWhite", 0.60, ("ambientcg", "Metal049A"), None, (0.70, 0.72, 0.74, 1.0), (0.66, 0.68, 0.70, 1.0), (0.80, 0.82, 0.84, 1.0), (0.38, 0.54), 0.04, 0.08, 0.0, 0.12, 0.08, False),
    ("trough_bulkhead", "Mat_Cat_TroughBulkhead", 0.36, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.075, 0.095, 0.125, 1.0), (0.052, 0.068, 0.094, 1.0), (0.24, 0.28, 0.34, 1.0), (0.48, 0.68), 0.68, 0.24, 0.22, 0.0, 0.18, True),
    ("wb_outer_steel", "Mat_Cat_WbOuterSteel", 1.35, ("ambientcg", "Metal049A"), ("ambientcg", "Metal051A"), (0.11, 0.13, 0.16, 1.0), (0.085, 0.10, 0.13, 1.0), (0.34, 0.38, 0.43, 1.0), (0.24, 0.34), 0.90, 0.14, 0.64, 0.04, 0.16, False),
    ("wb_cut_bevel_steel", "Mat_Cat_WbCutBevelSteel", 1.85, ("ambientcg", "Metal049A"), ("ambientcg", "Metal051A"), (0.16, 0.19, 0.23, 1.0), (0.13, 0.16, 0.20, 1.0), (0.44, 0.48, 0.54, 1.0), (0.20, 0.30), 0.92, 0.12, 0.58, 0.06, 0.18, False),
    ("wb_inner_bore", "Mat_Cat_WbInnerBore", 1.40, ("ambientcg", "Metal049A"), ("ambientcg", "Metal051A"), (0.08, 0.16, 0.24, 1.0), (0.06, 0.13, 0.20, 1.0), (0.24, 0.36, 0.46, 1.0), (0.20, 0.30), 0.88, 0.12, 0.60, 0.04, 0.12, False),
)
_OIL_SHEEN: dict[str, float] = {"cyl_outer_steel": 0.78, "cyl_bore_stainless": 0.56, "piston_chrome": 0.44, "shuttle_forged_steel": 0.66, "holdback_steel": 0.54, "cutaway_section_steel": 0.42, "jbd_baffle_armor": 0.44, "jet_nozzle_titanium": 0.42, "jet_aft_titanium": 0.52}
_AERO_PANEL: set[str] = {"jet_airframe_grey", "jet_wing_panel"}
_NAVAL_HULL: set[str] = {"carrier_hull_grey", "island_radar_panel", "island_spy1_face"}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 2K PBR aviation, matte non-skid deck, battleship carrier & UV diamond-plate floor materials + VFX shaders."""
    env_r = MV.pick_root(local_roots, "env", "deck")
    mats: dict[str, bpy.types.Material] = {
        key: _build_solid_pbr(nm, sc, pri, fbk, tint, fb, edg, rgh, met, bmp, aniso, coat, wear, coord_obj=env_r if use_env else None, oil_sheen=_OIL_SHEEN.get(key, 0.0), aero_panel=(key in _AERO_PANEL), naval_hull=(key in _NAVAL_HULL))
        for key, nm, sc, pri, fbk, tint, fb, edg, rgh, met, bmp, aniso, coat, wear, use_env in _SOLID_SPECS
    }
    _pulse_material_emission(mats["shuttle_forged_steel"], ((182, 236, 0.34),))
    _pulse_material_emission(mats["holdback_band_yellow"], ((286, 344, 0.26),))
    mats.update({
        "deck_cutface_steel": MB.build_deck_cutface_steel(mats["cutaway_section_steel"]),
        "wb_spear_gunmetal": MB.build_wb_spear_gunmetal(mats["piston_chrome"]),
        "jet_canopy_glass": _build_canopy_glass(), "hud_green": _build_hud_green(),
        "jet_nozzle_soot": _build_simple_dark("Mat_Cat_JetNozzleSoot", (0.012, 0.013, 0.015, 1.0), 0.88, 0.12),
        "jet_helmet_dark": _build_simple_dark("Mat_Cat_JetHelmetDark", (0.052, 0.060, 0.058, 1.0), 0.36, 0.08, coat=0.22),
        "jet_visor_dark": _build_simple_dark("Mat_Cat_JetVisorDark", (0.012, 0.015, 0.018, 1.0), 0.06, 0.18, coat=0.90),
        "island_num_outline": _build_simple_dark("Mat_Cat_IslandNumOutline", (0.025, 0.028, 0.034, 1.0), 0.78, 0.04),
        "island_bridge_glass": _build_island_bridge_glass(), "deck_nonskid_uv": _build_deck_nonskid_uv(),
        "trough_catwalk_grate": _build_trough_catwalk_grate_uv(), "worklamp_cage_glow": _build_worklamp_glow(),
        "ocean_water_uv": _build_ocean_water_uv(), "ocean_wake_foam": _build_ocean_wake_foam(),
    })
    mats.update(MV.build_vfx_materials(local_roots))
    return mats
