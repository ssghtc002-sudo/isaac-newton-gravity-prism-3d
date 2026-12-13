"""catapult_materials.py — Real 2K PBR Naval Aviation, C-13 Catapult & Ocean Materials (Ep #16, <= 340 lines).

Uses smooth warm-cached 2K CC0 PBR maps (`MetalPlates013`, `Metal009`, `Metal034`,
`Metal049A`, `Metal051A`, `Rubber004`, `Asphalt033`, `asphalt_pit_lane`, `blue_metal_plate`,
`rusty_metal_02`, `Foam003`, and `DiamondPlate001` strictly for below-deck floor catwalks).
ZERO Poly Haven diamond-tread floor metal on aircraft/shuttle/holdback/pistons/CNC steel!
ZERO `ShaderNodeNormalMap(space="OBJECT")`: box-projected props use displacement/roughness `ShaderNodeBump`;
UV-mapped planar carrier flight deck & sunlit ocean use `TANGENT` NormalMap.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import catapult_mat_vfx as MV
import cc0_assets as cc0

RGBA = MV.RGBA
VEC3 = MV.VEC3
NAVAL_SPEC: RGBA = (0.18, 0.21, 0.24, 1.0)


def _fetch_pbr(primary: tuple[str, str], fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for pair in (primary, fallback) if fallback else (primary,):
        src, aid = pair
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
    box: bool, tint: RGBA, fallback_rgba: RGBA, rough_rng: tuple[float, float],
    metallic_val: float, bump_str: float, bump_dist: float = 0.0016, ao_mix: float = 0.52,
) -> tuple[Any, Any]:
    """Wire 2K PBR channels; box-projected uses displacement/roughness Bump (ZERO OBJECT NormalMap)."""
    base_s = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        base_s = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=t_alb.outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"
    else:
        bsdf.inputs["Base Color"].default_value = fallback_rgba

    if "ao" in maps and base_s is not None:
        t_ao = _img_tex(nt, maps["ao"], vec_sock, non_color=True, box=box)
        base_s = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=t_ao.outputs["Color"])
        base_s.node.blend_type = "MULTIPLY"

    if "roughness" in maps:
        t_r = _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box)
        r_sock = MV.map_range(nt, t_r.outputs["Color"], 0.10, 0.90, rough_rng[0], rough_rng[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 75.0, detail=6.0).outputs["Fac"], 0.2, 0.8, rough_rng[0], rough_rng[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.05:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        nt.links.new(MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    norm_s = None
    if not box and "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=False)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", float(bump_str)
        nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        norm_s = nm.outputs["Normal"]
    elif bump_str > 1e-4:
        h_path = maps.get("displacement") or maps.get("roughness")
        if h_path is not None:
            norm_s = MV.add_bump(nt, _img_tex(nt, h_path, vec_sock, non_color=True, box=box).outputs["Color"], bsdf, min(0.50, bump_str), bump_dist)
    return base_s, norm_s


def _build_solid_pbr(
    name: str, sc: float, primary: tuple[str, str], fallback: tuple[str, str] | None,
    tint: RGBA, fb: RGBA, edge: RGBA, rough: tuple[float, float], met: float,
    bump: float = 0.24, aniso: float = 0.28, coat: float = 0.0, wear_max: float = 0.26,
    bump_dist: float = 0.0014, coord_obj: Any = None, *, oil_sheen: float = 0.0, aero_panel: bool = False, naval_hull: bool = False,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, coord_obj, (sc, sc, sc))
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr(primary, fallback), vec, box=True, tint=tint, fallback_rgba=fb, rough_rng=rough, metallic_val=met, bump_str=bump, bump_dist=bump_dist)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.52 if naval_hull else (0.24 if oil_sheen > 0.0 else 0.18)
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (fb[0] * 0.28, fb[1] * 0.28, fb[2] * 0.28, 1.0), fb, b_sock=base_s)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 88.0, detail=6.0, rough=0.60).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.542, 0.618, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.34, 0.78, 0.0, wear_max, "SMOOTHSTEP"), clamp=True)
    col_s = MV.mix_n(nt, "RGBA", wear, fb, edge, a_sock=ao_col)
    r_base = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].is_linked else None
    spec_lvl = 0.50

    if oil_sheen > 0.0:
        ovec = MV.obj_vec(nt, coord_obj, (sc * 0.55, sc * 1.85, sc * 1.85))
        oil_m = MV.map_range(nt, MV.domain_warp_noise(nt, ovec, 1.4, 0.36, 4.2, detail=6.0, rough=0.62), 0.42, 0.76, 0.0, oil_sheen, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", oil_m, v1=0.62, clamp=True), fb, (0.022, 0.025, 0.030, 1.0), a_sock=col_s)
        nt.links.new(MV.mix_n(nt, "FLOAT", oil_m, rough[0], max(0.08, rough[0] * 0.48), a_sock=r_base), bsdf.inputs["Roughness"])
        c_in = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
        if c_in is not None:
            nt.links.new(MV.math_n(nt, "ADD", v0=coat, s1=MV.math_n(nt, "MULTIPLY", oil_m, v1=0.52), clamp=True), c_in)
        MV.set_bsdf(bsdf, ((("Coat Roughness", "Clearcoat Roughness"), 0.07),))
        spec_lvl = 0.62
    elif aero_panel:
        # Authentic US Navy TPS weathered aerospace skin (ZERO TexBrick): blotchy corrosion touch-up patches + `-X` airflow grime
        pvec = MV.obj_vec(nt, coord_obj, (0.45, 0.45, 0.45))
        svec = MV.obj_vec(nt, coord_obj, (0.20, 1.85, 1.85))
        patch = MV.map_range(nt, MV.domain_warp_noise(nt, pvec, 0.90, 0.38, 1.85, detail=5.0, rough=0.56), 0.32, 0.74, 0.0, 1.0, "SMOOTHSTEP")
        p_tone = MV.mix_n(nt, "RGBA", patch, (0.83, 0.86, 0.90, 1.0), (1.02, 1.03, 1.04, 1.0))
        col_s = MV.mix_n(nt, "RGBA", 0.42, fb, (0.90, 0.92, 0.95, 1.0), a_sock=col_s, b_sock=p_tone)
        col_s.node.blend_type = "MULTIPLY"
        streak = MV.map_range(nt, MV.domain_warp_noise(nt, svec, 1.15, 0.34, 3.4, detail=5.0, rough=0.58), 0.46, 0.80, 0.0, 0.32, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", streak, fb, (0.10, 0.11, 0.13, 1.0), a_sock=col_s)
        gloss_m = MV.map_range(nt, MV.noise(nt, svec, 2.8, detail=5.0, rough=0.55).outputs["Fac"], 0.26, 0.76, 0.0, 1.0, "SMOOTHSTEP")
        nt.links.new(MV.mix_n(nt, "FLOAT", gloss_m, rough[1], rough[0], a_sock=r_base), bsdf.inputs["Roughness"])
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.16)))
        spec_lvl = 0.56
    elif naval_hull:
        # Authentic US Navy Haze Grey (FED-STD-595 #26270) marine enamel: subtle vertical salt streaks & faint grime (ZERO rusty bark!)
        vvec = MV.obj_vec(nt, coord_obj, (0.45, 0.45, 0.12))
        grime = MV.map_range(nt, MV.domain_warp_noise(nt, vvec, 1.4, 0.30, 3.8, detail=5.0, rough=0.58), 0.62, 0.88, 0.0, 0.10, "SMOOTHSTEP")
        salt = MV.map_range(nt, MV.domain_warp_noise(nt, vvec, 2.0, 0.28, 5.2, detail=4.0, rough=0.56), 0.60, 0.88, 0.0, 0.12, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", grime, fb, (0.14, 0.15, 0.17, 1.0), a_sock=col_s)
        col_s = MV.mix_n(nt, "RGBA", salt, fb, (0.58, 0.62, 0.66, 1.0), a_sock=col_s)
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.28)))
        spec_lvl = 0.44
    else:
        MV.set_bsdf(bsdf, ((("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), 0.18)))

    nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_lvl), (("Specular Tint",), NAVAL_SPEC)))
    return mat


def _build_deck_nonskid_uv() -> bpy.types.Material:
    """UV-mapped carrier flight deck non-skid (`Asphalt033` + scuffs + wet-deck condensation puddles)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Cat_DeckNonSkidUV", principled=True)
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    m_pri = _fetch_pbr(("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"))
    m_sc = _fetch_pbr(("polyhaven", "asphalt_pit_lane"), ("ambientcg", "Asphalt033"))
    base_s, _ = _wire_pbr_core(nt, bsdf, m_pri, uv, box=False, tint=(0.34, 0.36, 0.39, 1.0), fallback_rgba=(0.055, 0.060, 0.066, 1.0), rough_rng=(0.72, 0.90), metallic_val=0.04, bump_str=0.85, ao_mix=0.60)
    scuff_fac = MV.map_range(nt, MV.domain_warp_noise(nt, uv, 0.16, 0.32, 0.38, detail=5.0, rough=0.60), 0.34, 0.72, 0.0, 0.48, "SMOOTHSTEP")
    wet_mask = MV.map_range(nt, MV.domain_warp_noise(nt, uv, 0.11, 0.45, 0.24, detail=5.0, rough=0.58), 0.56, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    if "albedo" in m_sc and base_s is not None:
        t_sc = _img_tex(nt, m_sc["albedo"], uv, non_color=False, box=False)
        sc_dark = MV.mix_n(nt, "RGBA", 1.0, (0.04, 0.042, 0.046, 1.0), (0.22, 0.23, 0.25, 1.0), a_sock=t_sc.outputs["Color"])
        sc_dark.node.blend_type = "MULTIPLY"
        deck_col = MV.mix_n(nt, "RGBA", scuff_fac, (0.05, 0.05, 0.055, 1.0), (0.03, 0.03, 0.035, 1.0), a_sock=base_s, b_sock=sc_dark)
    else:
        deck_col = base_s
    if deck_col is not None:
        nt.links.new(MV.mix_n(nt, "RGBA", wet_mask, (0.05, 0.05, 0.055, 1.0), (0.022, 0.025, 0.030, 1.0), a_sock=deck_col), bsdf.inputs["Base Color"])
    r_dry = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].is_linked else None
    nt.links.new(MV.mix_n(nt, "FLOAT", wet_mask, 0.80, 0.24, a_sock=r_dry), bsdf.inputs["Roughness"])
    coat_in = bsdf.inputs.get("Coat Weight") or bsdf.inputs.get("Clearcoat")
    if coat_in is not None:
        nt.links.new(MV.math_n(nt, "MULTIPLY", wet_mask, v1=0.34, clamp=True), coat_in)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.38), (("Coat Roughness", "Clearcoat Roughness"), 0.14)))
    return mat


def _build_canopy_glass() -> bpy.types.Material:
    """Clean blown gold-smoke tinted fighter canopy (thin optical Fresnel + LightPath.Is Shadow Ray -> Transparent)."""
    mat, nt, out = MV.new_mat("Mat_Cat_CanopyGlass")
    tr_tint = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_tint.inputs["Color"].default_value = (0.72, 0.64, 0.46, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (1.0, 0.86, 0.56, 1.0), 0.016
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.20
    refl = MV.map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.07, 0.68, "SMOOTHSTEP")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(refl, ms.inputs["Fac"])
    nt.links.new(tr_tint.outputs["BSDF"], ms.inputs[1])
    nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def _build_island_bridge_glass() -> bpy.types.Material:
    """Dark navy-tinted reflective carrier bridge glass (recessed inside island tower, zero glowing sky-slabs)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Cat_IslandBridgeGlass", principled=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    nt.links.new(MV.mix_n(nt, "RGBA", lw.outputs["Facing"], (0.015, 0.032, 0.048, 1.0), (0.055, 0.095, 0.135, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.045), (("Metallic",), 0.14), (("IOR",), 1.52), (("Specular IOR Level", "Specular"), 0.65), (("Coat Weight", "Clearcoat"), 0.88), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_ocean_water_uv() -> bpy.types.Material:
    """IMAX choppy sunlit Atlantic ocean (`Bump Strength=1.0`, crisp specular micro-ripple `Roughness 0.05-0.12`, whitecaps)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Cat_OceanWaterUV", principled=True)
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    ovec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    fm = _fetch_pbr(("ambientcg", "Foam003"))
    w_swell = MV.domain_warp_noise(nt, ovec, 0.04, 0.60, 0.08, detail=6.0, rough=0.58)
    w_chop = MV.noise(nt, ovec, 0.38, detail=7.0, rough=0.64).outputs["Fac"]
    w_rip = MV.noise(nt, ovec, 1.65, detail=6.0, rough=0.66).outputs["Fac"]
    crest = MV.map_range(nt, MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", w_swell, v1=0.60), MV.math_n(nt, "MULTIPLY", w_chop, v1=0.40)), 0.54, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    sea_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, w_swell, 0.20, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.002, 0.015, 0.042, 1.0), (0.008, 0.048, 0.088, 1.0))
    foam_fac = MV.math_n(nt, "MULTIPLY", crest, v1=0.84, clamp=True)
    if "albedo" in fm:
        t_fa = _img_tex(nt, fm["albedo"], uv, non_color=False, box=False)
        if "opacity" in fm:
            foam_fac = MV.math_n(nt, "MULTIPLY", crest, _img_tex(nt, fm["opacity"], uv, non_color=True, box=False).outputs["Color"], clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", foam_fac, (0.008, 0.048, 0.088, 1.0), (0.92, 0.96, 0.99, 1.0), a_sock=sea_col, b_sock=t_fa.outputs["Color"]), bsdf.inputs["Base Color"])
    else:
        nt.links.new(MV.mix_n(nt, "RGBA", foam_fac, (0.008, 0.048, 0.088, 1.0), (0.90, 0.95, 0.99, 1.0), a_sock=sea_col), bsdf.inputs["Base Color"])
    w_r = MV.map_range(nt, w_rip, 0.20, 0.80, 0.05, 0.12, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", foam_fac, 0.08, 0.48, a_sock=w_r), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.333), (("Specular IOR Level", "Specular"), 0.66), (("Coat Weight", "Clearcoat"), 0.0)))
    h12 = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", w_swell, v1=0.50), MV.math_n(nt, "MULTIPLY", w_chop, v1=0.34))
    h_mix = MV.math_n(nt, "ADD", h12, MV.math_n(nt, "MULTIPLY", w_rip, v1=0.16))
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 1.0, 0.55
    nt.links.new(h_mix, bmp.inputs["Height"])
    if "normal" in fm:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", 0.34
        nt.links.new(_img_tex(nt, fm["normal"], uv, non_color=True, box=False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_ocean_wake_foam() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_OceanWakeFoam")
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    fm = _fetch_pbr(("ambientcg", "Foam003"))
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.98, 1.0, 1.0)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.48), (("IOR",), 1.333), (("Subsurface Weight", "Subsurface"), 0.35), (("Emission Color", "Emission"), (0.92, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.14)))
    if "albedo" in fm:
        nt.links.new(_img_tex(nt, fm["albedo"], uv, non_color=False, box=False).outputs["Color"], bsdf.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    eu = MV.math_n(nt, "MULTIPLY", sep.outputs["X"], MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True), clamp=True)
    ev = MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], MV.math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["Y"], clamp=True), clamp=True)
    mask = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", eu, ev), 0.0, 0.036, 0.0, 0.94, "SMOOTHSTEP")
    if "opacity" in fm:
        mask = MV.math_n(nt, "MULTIPLY", mask, _img_tex(nt, fm["opacity"], uv, non_color=True, box=False).outputs["Color"], clamp=True)
    MV.mix_transparent(nt, mask, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat


def _build_worklamp_glow() -> bpy.types.Material:
    mat, nt, out = MV.new_mat("Mat_Cat_WorklampGlow")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.78, 0.50, 1.0), 4.5
    MV.shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _pulse_material_emission(mat: bpy.types.Material, windows: tuple[tuple[int, int, float], ...]) -> None:
    """Subtle diegetic amber emission pulse directly on mechanical part BSDF (zero floating hoops)."""
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None or "Emission Strength" not in bsdf.inputs:
        return
    ec = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if ec is not None:
        ec.default_value = (1.0, 0.62, 0.14, 1.0)
    es = bsdf.inputs["Emission Strength"]
    es.default_value = 0.0
    es.keyframe_insert("default_value", frame=1)
    for f0, f1, peak in windows:
        fm = (f0 + f1) // 2
        for fi, val in ((max(1, f0 - 1), 0.0), (fm, peak), (f1 + 1, 0.0)):
            es.default_value = float(val)
            es.keyframe_insert("default_value", frame=fi)


# Declarative smooth 2K PBR table: (key, mat_name, scale, primary, fallback, tint, fb, edge, rough, met, bump, aniso, coat, wear, env_coord)
_SOLID_SPECS: tuple[tuple[Any, ...], ...] = (
    ("jet_airframe_grey", "Mat_Cat_JetAirframeGrey", 0.34, ("ambientcg", "Metal049A"), ("ambientcg", "MetalPlates013"), (0.37, 0.41, 0.46, 1.0), (0.34, 0.38, 0.43, 1.0), (0.56, 0.60, 0.66, 1.0), (0.34, 0.52), 0.34, 0.08, 0.30, 0.12, 0.22, False),
    ("jet_wing_panel", "Mat_Cat_JetWingPanel", 0.40, ("ambientcg", "MetalPlates013"), ("ambientcg", "Metal049A"), (0.29, 0.33, 0.38, 1.0), (0.26, 0.30, 0.35, 1.0), (0.48, 0.52, 0.58, 1.0), (0.34, 0.52), 0.32, 0.08, 0.28, 0.12, 0.22, False),
    ("jet_radome_dark", "Mat_Cat_JetRadomeDark", 0.65, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.22, 0.24, 0.27, 1.0), (0.065, 0.072, 0.082, 1.0), (0.24, 0.26, 0.29, 1.0), (0.50, 0.68), 0.08, 0.12, 0.0, 0.04, 0.10, False),
    ("jet_nozzle_titanium", "Mat_Cat_JetNozzleTitanium", 1.20, ("ambientcg", "Metal051A"), ("ambientcg", "Metal049A"), (0.28, 0.27, 0.33, 1.0), (0.14, 0.14, 0.17, 1.0), (0.72, 0.66, 0.56, 1.0), (0.14, 0.30), 0.97, 0.24, 0.68, 0.14, 0.30, False),
    ("gear_oleo_chrome", "Mat_Cat_GearOleoChrome", 1.40, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.86, 0.90, 0.94, 1.0), (0.82, 0.86, 0.90, 1.0), (0.96, 0.98, 1.0, 1.0), (0.12, 0.22), 0.98, 0.09, 0.55, 0.08, 0.10, False),
    ("gear_strut_white", "Mat_Cat_GearStrutWhite", 1.10, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.80, 0.81, 0.79, 1.0), (0.76, 0.77, 0.75, 1.0), (0.48, 0.50, 0.52, 1.0), (0.26, 0.44), 0.12, 0.14, 0.12, 0.36, 0.16, False),
    ("gear_wheel_aluminum", "Mat_Cat_GearWheelAluminum", 1.60, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.14, 0.15, 0.17, 1.0), (0.14, 0.15, 0.17, 1.0), (0.42, 0.44, 0.48, 1.0), (0.28, 0.44), 0.82, 0.18, 0.42, 0.0, 0.22, False),
    ("gear_tire_rubber", "Mat_Cat_GearTireRubber", 2.40, ("ambientcg", "Rubber004"), ("ambientcg", "Asphalt033"), (0.14, 0.145, 0.15, 1.0), (0.032, 0.034, 0.036, 1.0), (0.16, 0.16, 0.17, 1.0), (0.68, 0.88), 0.0, 0.34, 0.0, 0.0, 0.14, False),
    ("wheel_well_dark", "Mat_Cat_WheelWellDark", 1.20, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.08, 0.085, 0.095, 1.0), (0.025, 0.028, 0.032, 1.0), (0.14, 0.15, 0.16, 1.0), (0.70, 0.88), 0.35, 0.20, 0.10, 0.0, 0.10, False),
    ("shuttle_forged_steel", "Mat_Cat_ShuttleForgedSteel", 1.20, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.50, 0.53, 0.57, 1.0), (0.20, 0.22, 0.25, 1.0), (0.86, 0.88, 0.90, 1.0), (0.18, 0.36), 0.94, 0.24, 0.50, 0.08, 0.36, False),
    ("holdback_steel", "Mat_Cat_HoldbackSteel", 1.60, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.48, 0.51, 0.55, 1.0), (0.44, 0.47, 0.50, 1.0), (0.88, 0.90, 0.92, 1.0), (0.16, 0.30), 0.95, 0.18, 0.56, 0.06, 0.34, False),
    ("holdback_band_yellow", "Mat_Cat_HoldbackBandYellow", 1.80, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.88, 0.58, 0.03, 1.0), (0.82, 0.54, 0.03, 1.0), (0.76, 0.78, 0.80, 1.0), (0.28, 0.46), 0.20, 0.16, 0.18, 0.26, 0.30, False),
    ("jbd_baffle_armor", "Mat_Cat_JbdBaffleArmor", 0.42, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.32, 0.36, 0.41, 1.0), (0.14, 0.16, 0.19, 1.0), (0.68, 0.70, 0.74, 1.0), (0.28, 0.52), 0.82, 0.24, 0.38, 0.08, 0.28, False),
    ("jbd_scorch_steel", "Mat_Cat_JbdScorchSteel", 0.55, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.14, 0.145, 0.155, 1.0), (0.042, 0.045, 0.050, 1.0), (0.22, 0.23, 0.25, 1.0), (0.42, 0.76), 0.64, 0.26, 0.22, 0.04, 0.18, False),
    ("jbd_stripe_hazard", "Mat_Cat_JbdStripeHazard", 0.75, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.86, 0.58, 0.04, 1.0), (0.78, 0.52, 0.04, 1.0), (0.34, 0.36, 0.38, 1.0), (0.46, 0.66), 0.14, 0.18, 0.10, 0.0, 0.24, False),
    ("cyl_outer_steel", "Mat_Cat_CylOuterSteel", 0.65, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.32, 0.36, 0.41, 1.0), (0.13, 0.15, 0.18, 1.0), (0.78, 0.81, 0.85, 1.0), (0.22, 0.44), 0.92, 0.26, 0.48, 0.10, 0.34, False),
    ("cyl_bore_stainless", "Mat_Cat_CylBoreStainless", 1.20, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.78, 0.82, 0.86, 1.0), (0.72, 0.76, 0.80, 1.0), (0.94, 0.96, 0.98, 1.0), (0.13, 0.26), 0.97, 0.14, 0.64, 0.12, 0.18, False),
    ("piston_chrome", "Mat_Cat_PistonChrome", 1.30, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.86, 0.90, 0.94, 1.0), (0.82, 0.86, 0.90, 1.0), (0.96, 0.98, 1.0, 1.0), (0.11, 0.23), 0.99, 0.11, 0.62, 0.14, 0.14, False),
    ("steam_pipe_insulated", "Mat_Cat_SteamPipeInsulated", 0.75, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.44, 0.46, 0.50, 1.0), (0.14, 0.15, 0.17, 1.0), (0.68, 0.70, 0.74, 1.0), (0.34, 0.54), 0.74, 0.24, 0.26, 0.04, 0.24, False),
    ("brass_valve", "Mat_Cat_BrassValve", 1.50, ("ambientcg", "Metal051A"), ("ambientcg", "Metal009"), (0.76, 0.56, 0.22, 1.0), (0.58, 0.42, 0.16, 1.0), (0.92, 0.76, 0.42, 1.0), (0.18, 0.34), 0.96, 0.18, 0.52, 0.08, 0.28, False),
    ("valve_wheel_red", "Mat_Cat_ValveWheelRed", 1.40, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.24, 0.015, 0.010, 1.0), (0.18, 0.012, 0.008, 1.0), (0.36, 0.34, 0.34, 1.0), (0.42, 0.62), 0.28, 0.22, 0.12, 0.08, 0.24, False),
    ("cutaway_section_steel", "Mat_Cat_CutawaySectionSteel", 2.00, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.32, 0.35, 0.39, 1.0), (0.28, 0.31, 0.35, 1.0), (0.56, 0.60, 0.64, 1.0), (0.24, 0.38), 0.94, 0.16, 0.54, 0.06, 0.18, False),
    ("brand_subplate_parkerized", "Mat_Cat_BrandSubplateParkerized", 1.80, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.09, 0.10, 0.115, 1.0), (0.032, 0.036, 0.042, 1.0), (0.18, 0.20, 0.22, 1.0), (0.60, 0.78), 0.62, 0.18, 0.14, 0.0, 0.14, False),
    ("deck_nonskid_box", "Mat_Cat_DeckNonSkidBox", 0.14, ("ambientcg", "Asphalt033"), ("polyhaven", "asphalt_pit_lane"), (0.34, 0.36, 0.39, 1.0), (0.055, 0.060, 0.066, 1.0), (0.18, 0.19, 0.21, 1.0), (0.70, 0.90), 0.04, 0.38, 0.0, 0.0, 0.14, True),
    ("deck_stripe_white", "Mat_Cat_DeckStripeWhite", 0.45, ("ambientcg", "Asphalt033"), None, (0.86, 0.87, 0.88, 1.0), (0.74, 0.76, 0.78, 1.0), (0.45, 0.46, 0.48, 1.0), (0.70, 0.88), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("deck_stripe_yellow", "Mat_Cat_DeckStripeYellow", 0.45, ("ambientcg", "Asphalt033"), None, (0.92, 0.66, 0.07, 1.0), (0.78, 0.54, 0.05, 1.0), (0.44, 0.36, 0.14, 1.0), (0.68, 0.86), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("deck_stripe_red", "Mat_Cat_DeckStripeRed", 0.45, ("ambientcg", "Asphalt033"), None, (0.74, 0.10, 0.07, 1.0), (0.54, 0.08, 0.05, 1.0), (0.36, 0.14, 0.12, 1.0), (0.68, 0.86), 0.02, 0.26, 0.0, 0.0, 0.18, True),
    ("carrier_hull_grey", "Mat_Cat_CarrierHullGrey", 0.55, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.44, 0.48, 0.53, 1.0), (0.36, 0.40, 0.45, 1.0), (0.58, 0.62, 0.67, 1.0), (0.56, 0.74), 0.14, 0.14, 0.10, 0.0, 0.14, False),
    ("carrier_hull_red", "Mat_Cat_CarrierHullRed", 0.30, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.34, 0.075, 0.055, 1.0), (0.30, 0.06, 0.045, 1.0), (0.42, 0.18, 0.15, 1.0), (0.52, 0.74), 0.16, 0.20, 0.10, 0.0, 0.16, False),
    ("island_radar_panel", "Mat_Cat_IslandRadarPanel", 0.55, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.31, 0.35, 0.40, 1.0), (0.25, 0.29, 0.34, 1.0), (0.46, 0.50, 0.56, 1.0), (0.52, 0.70), 0.20, 0.16, 0.12, 0.0, 0.14, False),
    ("island_window_frame", "Mat_Cat_IslandWindowFrame", 0.80, ("ambientcg", "Metal009"), ("ambientcg", "Metal049A"), (0.09, 0.10, 0.12, 1.0), (0.032, 0.036, 0.044, 1.0), (0.18, 0.20, 0.22, 1.0), (0.58, 0.76), 0.55, 0.16, 0.10, 0.0, 0.12, False),
    ("island_spy1_face", "Mat_Cat_IslandSpy1Face", 0.55, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.52, 0.56, 0.61, 1.0), (0.42, 0.46, 0.51, 1.0), (0.62, 0.66, 0.71, 1.0), (0.48, 0.64), 0.16, 0.14, 0.10, 0.0, 0.14, False),
    ("satcom_radome_white", "Mat_Cat_SatcomRadomeWhite", 0.60, ("ambientcg", "Metal049A"), None, (0.78, 0.80, 0.82, 1.0), (0.74, 0.76, 0.78, 1.0), (0.86, 0.88, 0.90, 1.0), (0.36, 0.52), 0.04, 0.08, 0.0, 0.16, 0.08, False),
    ("trough_bulkhead", "Mat_Cat_TroughBulkhead", 0.36, ("ambientcg", "Metal049A"), ("ambientcg", "Metal009"), (0.085, 0.108, 0.142, 1.0), (0.062, 0.082, 0.112, 1.0), (0.28, 0.32, 0.38, 1.0), (0.46, 0.66), 0.68, 0.22, 0.22, 0.0, 0.18, True),
    ("trough_catwalk_grate", "Mat_Cat_TroughCatwalkGrate", 1.35, ("ambientcg", "DiamondPlate001"), ("ambientcg", "Metal009"), (0.075, 0.084, 0.098, 1.0), (0.032, 0.036, 0.044, 1.0), (0.20, 0.22, 0.24, 1.0), (0.54, 0.74), 0.56, 0.50, 0.20, 0.0, 0.18, True),
)
_OIL_SHEEN: dict[str, float] = {"cyl_outer_steel": 0.78, "cyl_bore_stainless": 0.56, "piston_chrome": 0.52, "shuttle_forged_steel": 0.68, "holdback_steel": 0.58, "cutaway_section_steel": 0.45, "jbd_baffle_armor": 0.46, "jet_nozzle_titanium": 0.42}
_AERO_PANEL: set[str] = {"jet_airframe_grey", "jet_wing_panel"}
_NAVAL_HULL: set[str] = {"carrier_hull_grey", "island_radar_panel", "island_spy1_face"}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 2K PBR aviation, C-13 catapult, carrier & ocean materials + merged VFX shaders."""
    env_r = MV.pick_root(local_roots, "env", "deck")
    mats: dict[str, bpy.types.Material] = {
        key: _build_solid_pbr(nm, sc, pri, fbk, tint, fb, edg, rgh, met, bmp, aniso, coat, wear, bump_dist=(0.0038 if key == "trough_catwalk_grate" else 0.0014), coord_obj=env_r if use_env else None, oil_sheen=_OIL_SHEEN.get(key, 0.0), aero_panel=(key in _AERO_PANEL), naval_hull=(key in _NAVAL_HULL))
        for key, nm, sc, pri, fbk, tint, fb, edg, rgh, met, bmp, aniso, coat, wear, use_env in _SOLID_SPECS
    }
    _pulse_material_emission(mats["shuttle_forged_steel"], ((182, 236, 0.42),))
    _pulse_material_emission(mats["holdback_band_yellow"], ((288, 352, 0.55), (1158, 1185, 0.72)))
    _pulse_material_emission(mats["piston_chrome"], ((1846, 1898, 0.45),))
    mats.update({"jet_canopy_glass": _build_canopy_glass(), "island_bridge_glass": _build_island_bridge_glass(), "deck_nonskid_uv": _build_deck_nonskid_uv(), "worklamp_cage_glow": _build_worklamp_glow(), "ocean_water_uv": _build_ocean_water_uv(), "ocean_wake_foam": _build_ocean_wake_foam()})
    mats.update(MV.build_vfx_materials(local_roots))
    return mats
