"""sub_materials.py — Real 2K PBR Submarine Hull, Ballast Steel & Mode C->D Ocean Shaders (Episode #15, <= 340 lines).

Uses warm-cached 2K CC0 PBR maps from `ASSET_MANIFEST.json` (`rubber_tiles`, `dashed_anti_skid_tiles`, `Rubber004`,
`Metal027`, `MetalPlates013`, `metal_plate_02`, `rusty_painted_metal`, `rusty_metal_02`, `Metal009`, `Metal032`,
`Metal048A`, `aerial_rocks_04` — ZERO Poly Haven `metal_plate` diamond-plate!), safe box-projection bump (ZERO
`NormalMap(space='OBJECT')`), dark Specular/Sheen Tints, and merges `sub_mat_vfx.build_vfx_materials`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import sub_mat_vfx as MV

RGBA, VEC3, DARK_SHEEN, DARK_SPEC = MV.RGBA, MV.VEC3, MV.DARK_SHEEN, MV.DARK_SPEC


def _scan_cached_pbr_dir(pbr_dir: Path) -> dict[str, Path]:
    """Scan an already-warm-cached PBR folder for canonical map keys without hitting network."""
    if not pbr_dir.is_dir(): return {}
    maps: dict[str, Path] = {}
    for fp in sorted(pbr_dir.iterdir()):
        if not fp.is_file() or fp.suffix.lower() not in (".jpg", ".jpeg", ".png", ".exr"): continue
        low = fp.name.lower()
        if any(k in low for k in ("_diff_", "_color", "_albedo")): maps.setdefault("albedo", fp)
        elif any(k in low for k in ("_rough_", "_roughness")): maps.setdefault("roughness", fp)
        elif any(k in low for k in ("_nor_gl", "_normalgl")): maps["normal"] = fp
        elif "_normaldx" in low: maps.setdefault("normal", fp)
        elif any(k in low for k in ("_metal_", "_metalness", "_metallic")): maps.setdefault("metallic", fp)
        elif any(k in low for k in ("_ao_", "_ambientocclusion")): maps.setdefault("ao", fp)
        elif any(k in low for k in ("_disp_", "_displacement")): maps.setdefault("displacement", fp)
    return maps


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    """Load real 2K PBR maps from warm cache first, falling back to `cc0_assets` fetch."""
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        sub = f"textures_ph/{aid}_2k" if src == "polyhaven" else f"textures_acg/{aid}_2K-JPG"
        cached = _scan_cached_pbr_dir(cc0.DEFAULT_CACHE_DIR / sub)
        if "albedo" in cached or "roughness" in cached:
            return cached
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
    metallic_val: float, bump_str: float, bump_dist: float = 0.0018, ao_mix: float = 0.55,
) -> Any:
    """Wire real 2K PBR canonical channels safely (box-projection uses displacement bump, never OBJECT NormalMap)."""
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(t_alb.outputs["Color"], mx.inputs[6])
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
        r_sock = MV.map_range(nt, _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box).outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 40.0, detail=6.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.08:
        m_sock = MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.16), metallic_val)
        nt.links.new(m_sock, bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    if box:
        h_path = maps.get("displacement") or maps.get("roughness")
        if h_path is not None and bump_str > 1e-4:
            MV.add_bump(nt, _img_tex(nt, h_path, vec_sock, non_color=True, box=True).outputs["Color"], bsdf, bump_str, bump_dist)
    elif "normal" in maps:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space, nm.inputs["Strength"].default_value = "TANGENT", bump_str
        nt.links.new(_img_tex(nt, maps["normal"], vec_sock, non_color=True, box=False).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return base_sock


def _build_naval_pbr(
    name: str, root: Any, scale: VEC3, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, fallback_rgba: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float],
    metallic: float, bump_str: float, *, bump_dist: float = 0.0018, spec_tint: RGBA = DARK_SPEC,
    spec_ior: float = 0.42, aniso: float = 0.36, coat_w: float = 0.28, coat_r: float = 0.14,
    ao_dist: float = 0.40, streak_scale: VEC3 | None = None, wear_max: float = 0.32,
) -> bpy.types.Material:
    """Real 2K PBR submarine rubber/steel/chrome with local AO, Pointiness edge wear & dark tints."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, scale)
    base_s = _wire_pbr_core(nt, bsdf, _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec), vec, box=True, tint=tint, fallback_rgba=fallback_rgba, rough_range=rough_rng, metallic_val=metallic, bump_str=bump_str, bump_dist=bump_dist)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    dark_c = (fallback_rgba[0] * 0.38, fallback_rgba[1] * 0.38, fallback_rgba[2] * 0.38, 1.0)
    col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), dark_c, fallback_rgba, b_sock=base_s)
    if streak_scale is not None:
        grime = MV.noise(nt, MV.obj_vec(nt, root, streak_scale), 1.6, detail=6.5, rough=0.65, dist=0.20).outputs["Fac"]
        salt_c = (fallback_rgba[0] * 0.65 + 0.025, fallback_rgba[1] * 0.72 + 0.032, fallback_rgba[2] * 0.78 + 0.038, 1.0)
        col_s = MV.mix_n(nt, "RGBA", MV.map_range(nt, grime, 0.50, 0.84, 0.0, 0.24, "SMOOTHSTEP"), fallback_rgba, salt_c, a_sock=col_s)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 45.0, detail=5.0, rough=0.60).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.568, 0.635, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.30, 0.82, 0.10, wear_max), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=col_s), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), spec_ior), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.06), (("Sheen Roughness",), 0.68), (("Sheen Tint",), DARK_SHEEN), (("Anisotropic",), aniso), (("Coat Weight",), coat_w), (("Coat Roughness",), coat_r)))
    return mat


def _build_conning_glass() -> bpy.types.Material:
    """Armored submarine conning-tower glass & dial-gauge cover with 100% shadow bypass."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Sub_ConningGlass", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.78, 0.90, 0.96, 1.0)), (("Roughness",), 0.04), (("IOR",), 1.50), (("Transmission Weight", "Transmission"), 0.88), (("Specular IOR Level",), 0.55), (("Coat Weight",), 0.35), (("Coat Roughness",), 0.03)))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_worklight_amber() -> bpy.types.Material:
    """Warm 2800 K interior ballast-bay waterproof bulkhead cage lamp."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Sub_WorklightAmber", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (1.0, 0.68, 0.28, 1.0)), (("Roughness",), 0.18), (("Emission Color",), (1.0, 0.58, 0.18, 1.0)), (("Emission Strength",), 6.5)))
    return mat


def _build_ocean_surface(r_sub: Any = None) -> bpy.types.Material:
    """Continuous Mode C->D North Atlantic ocean: crisp ripples, organic cutaway transition & feathered horizon (1210 locked)."""
    mat, nt, out = MV.new_mat("Mat_Sub_OceanSurface")
    n_boost = nt.nodes.new("ShaderNodeValue"); n_boost.name = "Ocean_Ripple_Boost"
    for bf, bv in ((1, 1.0), (1000, 1.0), (1040, 0.0), (1490, 0.0), (1756, 0.0), (1757, 1.0), (1980, 1.0)):
        n_boost.outputs[0].default_value = float(bv); n_boost.outputs[0].keyframe_insert("default_value", frame=bf)
    boost = n_boost.outputs[0]
    n_crisp = nt.nodes.new("ShaderNodeValue"); n_crisp.name = "Ocean_Breach_Crisp"
    for bf, bv in ((1, 0.0), (1756, 0.0), (1757, 1.0), (1980, 1.0)):
        n_crisp.outputs[0].default_value = float(bv); n_crisp.outputs[0].keyframe_insert("default_value", frame=bf)
    crisp = n_crisp.outputs[0]

    vec = MV.obj_vec(nt, None, (0.052, 0.052, 0.052))
    swell = MV.domain_warp_noise(nt, vec, 0.58, 0.42, 1.65, detail=6.5, rough=0.60)
    chop = MV.noise(nt, vec, 11.5, detail=8.5, rough=0.68).outputs["Fac"]
    cap = MV.noise(nt, vec, 42.0, detail=7.5, rough=0.64).outputs["Fac"]
    wave_base = MV.mix_n(nt, "FLOAT", 0.26, 0.5, 0.5, a_sock=MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=swell, b_sock=chop), b_sock=cap)
    # Extra fine Atlantic wind-chop & capillary detail on low-angle surface/breach shots (strictly 0 on locked f=1210!)
    fine_rip = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=MV.noise(nt, vec, 22.0, detail=9.0, rough=0.72).outputs["Fac"], b_sock=MV.noise(nt, vec, 60.0, detail=8.0, rough=0.68).outputs["Fac"])
    wave_h = MV.mix_n(nt, "FLOAT", MV.math_n(nt, "MULTIPLY", boost, v1=0.34), 0.5, 0.5, a_sock=wave_base, b_sock=fine_rip)
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Distance"].default_value = 0.30
    bmp_str_old = MV.mix_n(nt, "FLOAT", boost, 0.82, 1.0)
    nt.links.new(MV.mix_n(nt, "FLOAT", crisp, 0.82, 0.12, a_sock=bmp_str_old), bmp.inputs["Strength"]); nt.links.new(wave_h, bmp.inputs["Height"])
    # Beat-9 breach multi-octave directional TexWave ocean swells + cross-chop + capillary micro-ripples (0.0 on f<=1756 -> ZERO regression!)
    wvec = MV.obj_vec(nt, None, (0.11, 0.25, 0.11))
    tw1 = nt.nodes.new("ShaderNodeTexWave"); tw1.wave_type, tw1.bands_direction, tw1.wave_profile = "BANDS", "DIAGONAL", "SIN"
    tw1.inputs["Scale"].default_value, tw1.inputs["Distortion"].default_value, tw1.inputs["Detail"].default_value, tw1.inputs["Detail Scale"].default_value, tw1.inputs["Detail Roughness"].default_value = 0.42, 3.6, 5.0, 1.5, 0.62
    nt.links.new(wvec, tw1.inputs["Vector"])
    tw2 = nt.nodes.new("ShaderNodeTexWave"); tw2.wave_type, tw2.bands_direction, tw2.wave_profile = "BANDS", "Y", "SIN"
    tw2.inputs["Scale"].default_value, tw2.inputs["Distortion"].default_value, tw2.inputs["Detail"].default_value, tw2.inputs["Detail Scale"].default_value, tw2.inputs["Detail Roughness"].default_value = 0.92, 4.4, 6.0, 1.8, 0.64
    nt.links.new(MV.obj_vec(nt, None, (0.19, 0.14, 0.15)), tw2.inputs["Vector"])
    br_swell = MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=tw1.outputs["Fac"], b_sock=tw2.outputs["Fac"])
    w_chop = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=MV.noise(nt, wvec, 5.8, detail=10.0, rough=0.70).outputs["Fac"], b_sock=MV.noise(nt, wvec, 16.5, detail=9.5, rough=0.68).outputs["Fac"])
    w_cap = MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=MV.noise(nt, wvec, 42.0, detail=9.0, rough=0.66).outputs["Fac"], b_sock=MV.noise(nt, wvec, 98.0, detail=7.5, rough=0.62).outputs["Fac"])
    bmp_sw = nt.nodes.new("ShaderNodeBump"); bmp_sw.inputs["Distance"].default_value = 0.22
    nt.links.new(MV.math_n(nt, "MULTIPLY", crisp, v1=0.92), bmp_sw.inputs["Strength"]); nt.links.new(br_swell, bmp_sw.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bmp_sw.inputs["Normal"])
    bmp2 = nt.nodes.new("ShaderNodeBump"); bmp2.inputs["Distance"].default_value = 0.075
    nt.links.new(MV.math_n(nt, "MULTIPLY", crisp, v1=0.78), bmp2.inputs["Strength"]); nt.links.new(w_chop, bmp2.inputs["Height"]); nt.links.new(bmp_sw.outputs["Normal"], bmp2.inputs["Normal"])
    bmp3 = nt.nodes.new("ShaderNodeBump"); bmp3.inputs["Distance"].default_value = 0.018
    nt.links.new(MV.math_n(nt, "MULTIPLY", crisp, v1=0.62), bmp3.inputs["Strength"]); nt.links.new(w_cap, bmp3.inputs["Height"]); nt.links.new(bmp2.outputs["Normal"], bmp3.inputs["Normal"])
    bump_n = bmp3.outputs["Normal"]

    sep = None
    foam_old = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, wave_h, 0.68, 0.86, 0.0, 0.46, "SMOOTHSTEP"), MV.math_n(nt, "SUBTRACT", v0=1.0, s1=crisp, clamp=True), clamp=True)
    w_streak = MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (0.065, 0.36, 0.12)), 1.6, 0.52, 4.8, detail=9.0, rough=0.72)
    br_whitecap = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, br_swell, 0.66, 0.90, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, w_chop, 0.50, 0.82, 0.0, 0.56, "SMOOTHSTEP"), clamp=True)
    br_foam = MV.math_n(nt, "MULTIPLY", crisp, MV.math_n(nt, "MAXIMUM", br_whitecap, MV.map_range(nt, w_streak, 0.67, 0.85, 0.0, 0.30, "SMOOTHSTEP"), clamp=True), clamp=True)
    foam_fac = MV.math_n(nt, "MAXIMUM", foam_old, br_foam, clamp=True)
    if r_sub is not None:
        tc_sub = nt.nodes.new("ShaderNodeTexCoord"); tc_sub.name, tc_sub.object = "Ocean_SubHull_Coord", r_sub
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_sub.outputs["Object"], sep.inputs["Vector"])
        rx, ry = MV.math_n(nt, "DIVIDE", sep.outputs["X"], v1=48.5), MV.math_n(nt, "DIVIDE", sep.outputs["Y"], v1=5.6)
        r2 = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", rx, rx), MV.math_n(nt, "MULTIPLY", ry, ry))
        az = MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"])
        foam_n = MV.domain_warp_noise(nt, vec, 1.5, 0.48, 5.8, detail=8.0, rough=0.66)
        foam_fine = MV.domain_warp_noise(nt, vec, 3.2, 0.55, 16.0, detail=9.5, rough=0.74)
        fn_eff = MV.mix_n(nt, "FLOAT", boost, 0.5, 0.5, a_sock=foam_n, b_sock=MV.math_n(nt, "MULTIPLY", foam_n, MV.map_range(nt, foam_fine, 0.30, 0.78, 0.20, 1.35)))
        ring_w = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r2, 0.88, 2.15, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, az, 2.2, 4.5, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        hull_foam = MV.math_n(nt, "MULTIPLY", ring_w, MV.map_range(nt, fn_eff, 0.28, 0.72, 0.0, 0.90, "SMOOTHSTEP"), clamp=True)
        foam_fac = MV.math_n(nt, "MAXIMUM", foam_fac, hull_foam, clamp=True)

    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.333; nt.links.new(bump_n, fres.inputs["Normal"])
    wc_old = MV.mix_n(nt, "RGBA", MV.map_range(nt, wave_h, 0.38, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.001, 0.008, 0.026, 1.0), (0.005, 0.044, 0.084, 1.0))
    wc_br = MV.mix_n(nt, "RGBA", MV.map_range(nt, br_swell, 0.28, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.001, 0.009, 0.026, 1.0), (0.004, 0.046, 0.086, 1.0))
    pelagic = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(MV.mix_n(nt, "RGBA", crisp, (0.001, 0.008, 0.026, 1.0), (0.004, 0.046, 0.086, 1.0), a_sock=wc_old, b_sock=wc_br), pelagic.inputs["Base Color"]); nt.links.new(bump_n, pelagic.inputs["Normal"])
    nt.links.new(MV.mix_n(nt, "FLOAT", crisp, 0.16, 0.062), pelagic.inputs["Roughness"])
    MV.set_bsdf(pelagic, ((("Specular IOR Level",), 0.48), (("Coat Weight",), 0.28), (("Coat Roughness",), 0.04)))
    refr = nt.nodes.new("ShaderNodeBsdfRefraction")
    refr.inputs["Color"].default_value, refr.inputs["Roughness"].default_value, refr.inputs["IOR"].default_value = (0.03, 0.16, 0.28, 1.0), 0.04, 1.333
    nt.links.new(bump_n, refr.inputs["Normal"])
    body_top = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(MV.mix_n(nt, "FLOAT", crisp, 0.82, 0.96), body_top.inputs["Fac"])
    nt.links.new(refr.outputs["BSDF"], body_top.inputs[1]); nt.links.new(pelagic.outputs["BSDF"], body_top.inputs[2])
    gl_top = nt.nodes.new("ShaderNodeBsdfGlossy")
    nt.links.new(MV.mix_n(nt, "RGBA", crisp, (0.58, 0.78, 0.92, 1.0), (0.80, 0.91, 0.99, 1.0)), gl_top.inputs["Color"])
    gl_r_base = MV.math_n(nt, "ADD", MV.map_range(nt, cap, 0.18, 0.86, 0.042, 0.115, "SMOOTHSTEP"), MV.math_n(nt, "MULTIPLY", boost, v1=0.058), clamp=True)
    gl_r = MV.mix_n(nt, "FLOAT", crisp, 0.05, 0.05, a_sock=gl_r_base, b_sock=MV.map_range(nt, w_cap, 0.15, 0.86, 0.040, 0.078, "SMOOTHSTEP"))
    nt.links.new(gl_r, gl_top.inputs["Roughness"]); nt.links.new(bump_n, gl_top.inputs["Normal"])
    water_phys = nt.nodes.new("ShaderNodeMixShader")
    fres_old = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, fres.outputs["Fac"], 0.04, 0.95, 0.05, 0.62, "SMOOTHSTEP"), MV.mix_n(nt, "FLOAT", boost, 1.0, 0.72), clamp=True)
    fres_br = MV.map_range(nt, fres.outputs["Fac"], 0.02, 0.88, 0.08, 0.94, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", crisp, 0.5, 0.5, a_sock=fres_old, b_sock=fres_br), water_phys.inputs["Fac"])
    nt.links.new(body_top.outputs["Shader"], water_phys.inputs[1]); nt.links.new(gl_top.outputs["BSDF"], water_phys.inputs[2])
    foam_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", crisp, (0.90, 0.95, 0.98, 1.0), (0.94, 0.98, 1.0, 1.0)), foam_bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", crisp, 0.46, 0.62), foam_bsdf.inputs["Roughness"]); nt.links.new(bump_n, foam_bsdf.inputs["Normal"])
    MV.set_bsdf(foam_bsdf, ((("Specular IOR Level",), 0.22), (("Coat Weight",), 0.06), (("Coat Roughness",), 0.24)))
    sh_above = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(foam_fac, sh_above.inputs["Fac"])
    nt.links.new(water_phys.outputs["Shader"], sh_above.inputs[1]); nt.links.new(foam_bsdf.outputs["BSDF"], sh_above.inputs[2])

    # Bottom face (Backfacing == 1): Snell window overhead fading cleanly by View Z & elevation angle
    lw_bot = nt.nodes.new("ShaderNodeLayerWeight"); lw_bot.inputs["Blend"].default_value = 0.36; nt.links.new(bump_n, lw_bot.inputs["Normal"])
    bot_body = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wave_h, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.024, 0.145, 0.235, 1.0), (0.12, 0.44, 0.58, 1.0)), bot_body.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, wave_h, 0.18, 0.85, 0.08, 0.16), bot_body.inputs["Roughness"]); nt.links.new(bump_n, bot_body.inputs["Normal"])
    MV.set_bsdf(bot_body, ((("Specular IOR Level",), 0.65), (("Coat Weight",), 0.70), (("Coat Roughness",), 0.08), (("Emission Color",), (0.16, 0.62, 0.78, 1.0))))
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, lw_bot.outputs["Facing"], 0.15, 0.78, 0.44, 0.08, "SMOOTHSTEP"), MV.map_range(nt, wave_h, 0.25, 0.82, 0.35, 1.15, "SMOOTHSTEP")), bot_body.inputs["Emission Strength"])
    gl_bot, snell_mix = nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wave_h, 0.22, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.08, 0.34, 0.46, 1.0), (0.46, 0.80, 0.92, 1.0)), gl_bot.inputs["Color"])
    nt.links.new(MV.map_range(nt, wave_h, 0.18, 0.85, 0.08, 0.16), gl_bot.inputs["Roughness"]); nt.links.new(bump_n, gl_bot.inputs["Normal"])
    nt.links.new(MV.map_range(nt, lw_bot.outputs["Facing"], 0.18, 0.72, 0.30, 0.82, "SMOOTHSTEP"), snell_mix.inputs["Fac"])
    nt.links.new(bot_body.outputs["BSDF"], snell_mix.inputs[1]); nt.links.new(gl_bot.outputs["BSDF"], snell_mix.inputs[2])

    geom, sep_inc = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geom.outputs["Incoming"], sep_inc.inputs["Vector"])
    elev_fade = MV.map_range(nt, MV.math_n(nt, "MULTIPLY", sep_inc.outputs["Z"], v1=-1.0), 0.16, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    cam_d_w, tr_fade, sh_below = nt.nodes.new("ShaderNodeCameraData"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.map_range(nt, cam_d_w.outputs["View Z Depth"], 28.0, 78.0, 1.0, 0.0, "SMOOTHSTEP"), elev_fade, clamp=True), sh_below.inputs["Fac"])
    nt.links.new(tr_fade.outputs["BSDF"], sh_below.inputs[1]); nt.links.new(snell_mix.outputs["Shader"], sh_below.inputs[2])

    # Distant horizon atmospheric mist feather on surface/breach shots (eliminates dark horizon cutoff; 0 on f=1210!)
    hor_fade = MV.math_n(nt, "MULTIPLY", boost, MV.map_range(nt, cam_d_w.outputs["View Z Depth"], 220.0, 540.0, 0.0, 0.95, "SMOOTHSTEP"), clamp=True)
    tr_hor, sh_above_hor = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(hor_fade, sh_above_hor.inputs["Fac"]); nt.links.new(sh_above.outputs["Shader"], sh_above_hor.inputs[1]); nt.links.new(tr_hor.outputs["BSDF"], sh_above_hor.inputs[2])

    side_mix = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(geom.outputs["Backfacing"], side_mix.inputs["Fac"])
    nt.links.new(sh_above_hor.outputs["Shader"], side_mix.inputs[1]); nt.links.new(sh_below.outputs["Shader"], side_mix.inputs[2])

    # Organic noise-perturbed cutaway waterline transition (ZERO ruler-straight opaque glass cut-slice!)
    surf_sock = side_mix.outputs["Shader"]
    if sep is not None:
        n_cut = nt.nodes.new("ShaderNodeValue"); n_cut.name = "Ocean_Cutaway_Clear"
        for cf, cv in ((1, 0.0), (146, 0.0), (186, 1.0), (1004, 1.0), (1046, 0.0), (1980, 0.0)):
            n_cut.outputs[0].default_value = float(cv); n_cut.outputs[0].keyframe_insert("default_value", frame=cf)
        y_pert = MV.math_n(nt, "ADD", sep.outputs["Y"], MV.map_range(nt, wave_h, 0.15, 0.85, -0.85, 0.85))
        cw_x = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["X"], -16.8, -15.2, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["X"], 13.8, 15.4, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        cw_y = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, y_pert, -6.10, -4.15, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Y"], 3.6, 4.4, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        cw_z = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 4.6, 5.2, 1.0, 0.0, "SMOOTHSTEP")
        cut_win = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", cw_x, cw_y), MV.math_n(nt, "MULTIPLY", cw_z, n_cut.outputs[0]), clamp=True)
        tr_cut, cut_mix = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        cut_mix.name = "Ocean_SubHull_Exclusion"
        nt.links.new(MV.math_n(nt, "SUBTRACT", v0=1.0, s1=cut_win, clamp=True), cut_mix.inputs["Fac"])
        nt.links.new(tr_cut.outputs["BSDF"], cut_mix.inputs[1]); nt.links.new(surf_sock, cut_mix.inputs[2])
        surf_sock = cut_mix.outputs["Shader"]

    MV.shadow_bypass(nt, surf_sock, out)
    return mat


def _build_seabed_abyss() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_Sub_SeabedAbyss", principled=True)
    pbr_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("polyhaven", "aerial_rocks_04"), MV.obj_vec(nt, None, (0.03, 0.03, 0.03)), box=True, tint=(0.04, 0.10, 0.17, 1.0), fallback_rgba=(0.008, 0.028, 0.054, 1.0), rough_range=(0.86, 0.96), metallic_val=0.0, bump_str=0.55, bump_dist=0.08)
    if pbr_s is not None: nt.links.new(pbr_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.08), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    fade = MV.map_range(nt, nt.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"], 45.0, 115.0, 1.0, 0.0, "SMOOTHSTEP")
    MV.mix_transparent(nt, fade, bsdf.outputs["BSDF"], out)
    return mat


def _build_bow_plane_steel(r_sub: Any) -> bpy.types.Material:
    """Matte dark naval steel bow hydroplane leading edge (warm gold-tinted ONLY on Beat 3 f=1295..1480; 100% dark matte on f=1895)."""
    mat = _build_naval_pbr("Mat_Sub_BowPlaneSteel", r_sub, (0.58, 0.58, 0.58), ("polyhaven", "rubber_tiles"), ("ambientcg", "Rubber004"), (0.24, 0.27, 0.32, 1.0), (0.036, 0.044, 0.056, 1.0), (0.18, 0.22, 0.27, 1.0), (0.24, 0.50), 0.22, 0.42, bump_dist=0.0040, spec_ior=0.46, spec_tint=(0.42, 0.50, 0.60, 1.0), coat_w=0.90, coat_r=0.05)
    nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and bsdf.inputs["Base Color"].is_linked:
        orig_c = bsdf.inputs["Base Color"].links[0].from_socket
        n_hl = nt.nodes.new("ShaderNodeValue"); n_hl.name = "BowPlane_Beat3_HL"
        for cf, cv in ((1, 0.0), (1285, 0.0), (1300, 1.0), (1475, 1.0), (1495, 0.0), (1980, 0.0)):
            n_hl.outputs[0].default_value = float(cv); n_hl.outputs[0].keyframe_insert("default_value", frame=cf)
        nt.links.new(MV.mix_n(nt, "RGBA", n_hl.outputs[0], (0.04, 0.045, 0.055, 1.0), (0.86, 0.62, 0.18, 1.0), a_sock=orig_c), bsdf.inputs["Base Color"])
        nt.links.new(MV.mix_n(nt, "FLOAT", n_hl.outputs[0], 0.22, 0.92), bsdf.inputs["Metallic"])
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all 17 core 2K PBR naval/ocean materials and merge all VFX/highlight/stencil shaders."""
    import sub_mat_details as MVD
    r_sub = MV.pick_root(local_roots, "sub", "submarine", "hero")
    specs: tuple[tuple[str, str, VEC3, tuple[str, str], tuple[str, str], RGBA, RGBA, RGBA, tuple[float, float], float, float, dict[str, Any]], ...] = (
        ("hull_anechoic", "Mat_Sub_HullAnechoic", (0.58, 0.58, 0.58), ("polyhaven", "rubber_tiles"), ("ambientcg", "Rubber004"), (0.24, 0.27, 0.32, 1.0), (0.036, 0.044, 0.056, 1.0), (0.18, 0.22, 0.27, 1.0), (0.22, 0.52), 0.16, 0.54, {"bump_dist": 0.0058, "spec_ior": 0.46, "spec_tint": (0.42, 0.50, 0.60, 1.0), "aniso": 0.22, "coat_w": 1.0, "coat_r": 0.04, "ao_dist": 0.55, "streak_scale": (0.14, 0.14, 0.03), "wear_max": 0.26}),
        ("hull_deck_nonskid", "Mat_Sub_DeckNonSkid", (0.55, 0.55, 0.55), ("polyhaven", "dashed_anti_skid_tiles"), ("ambientcg", "Rubber004"), (0.28, 0.32, 0.37, 1.0), (0.045, 0.052, 0.064, 1.0), (0.18, 0.21, 0.25, 1.0), (0.36, 0.60), 0.08, 0.34, {"bump_dist": 0.0024, "spec_ior": 0.48, "spec_tint": (0.48, 0.56, 0.66, 1.0), "aniso": 0.14, "coat_w": 0.52, "coat_r": 0.12, "ao_dist": 0.40}),
        ("sonar_rubber", "Mat_Sub_SonarRubber", (0.60, 0.60, 0.60), ("ambientcg", "Rubber004"), ("polyhaven", "rubber_tiles"), (0.26, 0.30, 0.36, 1.0), (0.042, 0.048, 0.060, 1.0), (0.16, 0.19, 0.23, 1.0), (0.36, 0.60), 0.06, 0.24, {"bump_dist": 0.0020, "spec_ior": 0.48, "spec_tint": (0.48, 0.56, 0.66, 1.0), "aniso": 0.14, "coat_w": 0.48, "coat_r": 0.12, "ao_dist": 0.35}),
        ("ballast_tank_steel", "Mat_Sub_BallastTankSteel", (0.34, 0.34, 0.34), ("ambientcg", "Metal027"), ("polyhaven", "metal_plate_02"), (0.21, 0.26, 0.31, 1.0), (0.075, 0.094, 0.112, 1.0), (0.38, 0.43, 0.48, 1.0), (0.24, 0.46), 0.80, 0.26, {"bump_dist": 0.0018, "aniso": 0.42, "coat_w": 0.32, "coat_r": 0.14, "ao_dist": 0.45, "streak_scale": (0.20, 0.20, 0.04)}),
        ("ballast_ribs_welded", "Mat_Sub_BallastRibsWelded", (0.42, 0.42, 0.42), ("ambientcg", "MetalPlates013"), ("polyhaven", "metal_plate_02"), (0.29, 0.34, 0.40, 1.0), (0.115, 0.138, 0.162, 1.0), (0.50, 0.54, 0.59, 1.0), (0.22, 0.44), 0.86, 0.30, {"bump_dist": 0.0020, "aniso": 0.44, "coat_w": 0.26, "coat_r": 0.14, "ao_dist": 0.35, "streak_scale": (0.22, 0.22, 0.05)}),
        ("pressure_hull_hy100", "Mat_Sub_PressureHullHY100", (0.38, 0.38, 0.38), ("polyhaven", "metal_plate_02"), ("ambientcg", "Metal027"), (0.36, 0.42, 0.49, 1.0), (0.17, 0.20, 0.235, 1.0), (0.58, 0.63, 0.68, 1.0), (0.38, 0.46), 0.88, 0.32, {"bump_dist": 0.0022, "aniso": 0.42, "coat_w": 0.04, "coat_r": 0.28, "ao_dist": 0.38}),
        ("cutaway_bevel", "Mat_Sub_CutawayBevel", (1.4, 1.4, 1.4), ("ambientcg", "Metal032"), ("polyhaven", "metal_plate_02"), (0.68, 0.72, 0.76, 1.0), (0.58, 0.62, 0.66, 1.0), (0.82, 0.86, 0.90, 1.0), (0.12, 0.24), 0.96, 0.16, {"bump_dist": 0.0010, "spec_tint": (0.68, 0.74, 0.80, 1.0), "aniso": 0.56, "coat_w": 0.18, "coat_r": 0.10, "ao_dist": 0.12}),
        ("flood_grates", "Mat_Sub_FloodGrates", (0.65, 0.65, 0.65), ("polyhaven", "rusty_painted_metal"), ("polyhaven", "rusty_metal_02"), (0.28, 0.28, 0.28, 1.0), (0.10, 0.098, 0.094, 1.0), (0.48, 0.46, 0.44, 1.0), (0.28, 0.56), 0.76, 0.34, {"bump_dist": 0.0022, "aniso": 0.32, "coat_w": 0.28, "coat_r": 0.16, "ao_dist": 0.25}),
        ("hydraulic_chrome", "Mat_Sub_HydraulicChrome", (1.6, 1.6, 1.6), ("ambientcg", "Metal009"), ("ambientcg", "Metal032"), (0.82, 0.86, 0.90, 1.0), (0.76, 0.80, 0.84, 1.0), (0.92, 0.95, 0.98, 1.0), (0.09, 0.20), 0.98, 0.14, {"bump_dist": 0.0008, "spec_tint": (0.80, 0.84, 0.88, 1.0), "aniso": 0.58, "coat_w": 0.20, "coat_r": 0.08, "ao_dist": 0.12}),
        ("air_flask_brass", "Mat_Sub_AirFlaskBrass", (1.2, 1.2, 1.2), ("ambientcg", "Metal048A"), ("polyhaven", "metal_plate_02"), (0.88, 0.64, 0.20, 1.0), (0.80, 0.58, 0.18, 1.0), (0.96, 0.80, 0.40, 1.0), (0.14, 0.26), 0.95, 0.18, {"bump_dist": 0.0010, "spec_tint": (0.86, 0.66, 0.28, 1.0), "aniso": 0.54, "coat_w": 0.28, "coat_r": 0.09, "ao_dist": 0.18}),
        ("propeller_bronze", "Mat_Sub_PropellerBronze", (1.0, 1.0, 1.0), ("ambientcg", "Metal048A"), ("ambientcg", "Metal027"), (0.70, 0.50, 0.20, 1.0), (0.62, 0.44, 0.18, 1.0), (0.86, 0.68, 0.34, 1.0), (0.16, 0.30), 0.96, 0.22, {"bump_dist": 0.0012, "spec_tint": (0.74, 0.56, 0.26, 1.0), "aniso": 0.56, "coat_w": 0.24, "coat_r": 0.11, "ao_dist": 0.22}),
        ("valve_red", "Mat_Sub_ValveRed", (1.4, 1.4, 1.4), ("polyhaven", "rusty_painted_metal"), ("ambientcg", "Metal027"), (0.68, 0.08, 0.06, 1.0), (0.48, 0.055, 0.042, 1.0), (0.74, 0.28, 0.20, 1.0), (0.28, 0.48), 0.18, 0.22, {"bump_dist": 0.0012, "aniso": 0.16, "coat_w": 0.34, "coat_r": 0.14, "ao_dist": 0.14}),
    )
    mats: dict[str, bpy.types.Material] = {k: _build_naval_pbr(nm, r_sub, sc, ps, fb, ti, flb, ed, rr, mt, bs, **kw) for k, nm, sc, ps, fb, ti, flb, ed, rr, mt, bs, kw in specs}
    MVD.inject_hull_caustics(mats["hull_anechoic"], r_sub)
    MVD.inject_flask_rim_glow(mats["air_flask_brass"])
    MVD.inject_pressure_hull_weathering(mats["pressure_hull_hy100"], r_sub)
    mats.update({"bow_plane_steel": _build_bow_plane_steel(r_sub), "conning_glass": _build_conning_glass(), "worklight_amber": _build_worklight_amber(), "ocean_surface": _build_ocean_surface(r_sub), "seabed_abyss": _build_seabed_abyss()})
    mats.update(MV.build_vfx_materials(local_roots))
    return mats


build_all_materials = build_materials
