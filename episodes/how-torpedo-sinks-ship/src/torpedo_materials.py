"""torpedo_materials.py — Real 2K PBR Naval Steel, Matte Mk-48 Paint & Continuous Ocean Surface (<= 345 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import torpedo_mat_blast as MB
import torpedo_mat_sea as MS
import torpedo_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3
DARK_SHEEN: RGBA = (0.05, 0.06, 0.07, 1.0)
DARK_SPEC: RGBA = (0.16, 0.19, 0.22, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
        try:
            if src == "polyhaven":
                return cc0.fetch_polyhaven_pbr(aid, res="2k")
            return cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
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
    metallic_val: float, norm_str: float, ao_mix: float = 0.55, albedo_sat: float = 1.0,
) -> Any:
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        alb_src = t_alb.outputs["Color"]
        if albedo_sat < 0.99:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = float(albedo_sat)
            nt.links.new(alb_src, hsv.inputs["Color"])
            alb_src = hsv.outputs["Color"]
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
        nt.links.new(alb_src, mx.inputs[6])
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
        t_r = _img_tex(nt, maps["roughness"], vec_sock, non_color=True, box=box)
        r_sock = MV.map_range(nt, t_r.outputs["Color"], 0.12, 0.88, rough_range[0], rough_range[1])
    else:
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 90.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.05:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        m_sock = MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.18), metallic_val)
        nt.links.new(m_sock, bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
        h = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"])
        MV.add_bump(nt, h, bsdf, norm_str * 0.48, 0.0016)
    return base_sock


def _build_naval_metal(
    name: str, root: Any, scale: VEC3, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, fallback_rgba: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float],
    metallic: float, norm_str: float, spec_tint: RGBA = DARK_SPEC, sheen_tint: RGBA = DARK_SHEEN,
    aniso: float = 0.40, coat_w: float = 0.20, coat_r: float = 0.18, ao_dist: float = 0.12,
    streak_scale: VEC3 | None = None, streak_max: float = 0.26, albedo_sat: float = 1.0,
    spec_ior: float = 0.42,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, scale)
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec), vec, box=True, tint=tint,
        fallback_rgba=fallback_rgba, rough_range=rough_rng, metallic_val=metallic, norm_str=norm_str, albedo_sat=albedo_sat,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (fallback_rgba[0] * 0.42, fallback_rgba[1] * 0.42, fallback_rgba[2] * 0.42, 1.0)
    col_s = MV.mix_n(nt, "RGBA", ao_fac, dark_c, fallback_rgba, b_sock=base_s)

    if streak_scale is not None:
        s_vec = MV.obj_vec(nt, root, streak_scale)
        grime = MV.noise(nt, s_vec, 1.8, detail=7.0, rough=0.68, dist=0.25).outputs["Fac"]
        g_fac = MV.map_range(nt, grime, 0.44, 0.80, 0.0, streak_max, "SMOOTHSTEP")
        salt_c = (fallback_rgba[0] * 0.42 + 0.028, fallback_rgba[1] * 0.58 + 0.036, fallback_rgba[2] * 0.62 + 0.042, 1.0)
        col_s = MV.mix_n(nt, "RGBA", g_fac, fallback_rgba, salt_c, a_sock=col_s)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, vec, 120.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(
        nt, "MULTIPLY",
        MV.map_range(nt, geom.outputs["Pointiness"], 0.562, 0.630, 0.0, 1.0, "SMOOTHSTEP"),
        MV.map_range(nt, chip, 0.28, 0.84, 0.12, 0.40), clamp=True,
    )
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=col_s), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Specular IOR Level",), spec_ior), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.06), (("Sheen Roughness",), 0.65), (("Sheen Tint",), sheen_tint),
        (("Anisotropic",), aniso), (("Coat Weight",), coat_w), (("Coat Roughness",), coat_r),
    ))
    return mat


def _build_torpedo_matte_olive(root: Any) -> bpy.types.Material:
    """V2: Wet naval olive-gunmetal steel (Metallic 0.72, Rough 0.22-0.38) + subtle top-down blue-green subsea caustics."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Torpedo_Olive", principled=True)
    vec = MV.obj_vec(nt, root, (1.6, 1.6, 1.6))
    grime = MV.noise(nt, MV.obj_vec(nt, root, (0.8, 2.2, 2.2)), 1.6, detail=6.0, rough=0.62, dist=0.20).outputs["Fac"]
    grain = MV.noise(nt, vec, 85.0, detail=7.0, rough=0.58).outputs["Fac"]
    base_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, grime, 0.35, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                        (0.11, 0.16, 0.11, 1.0), (0.18, 0.24, 0.17, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.08
    col_ao = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.90, 0.0, 1.0, "SMOOTHSTEP"),
                      (0.045, 0.068, 0.048, 1.0), (0.15, 0.20, 0.14, 1.0), b_sock=base_col)
    # Subtle underwater blue-green ridge caustic web on upper/flank hull surfaces facing sunlit sea above
    geom = nt.nodes.new("ShaderNodeNewGeometry"); nsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], nsep.inputs["Vector"])
    top_m = MV.map_range(nt, nsep.outputs["Z"], 0.04, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    c_n = MV.domain_warp_noise(nt, MV.obj_vec(nt, root, (1.1, 1.4, 1.4)), 1.4, 0.42, 3.2, detail=4.0, rough=0.52)
    c_ridge = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", c_n, v1=2.0), v1=1.0)), clamp=True), v1=4.2, clamp=True)
    caustic = MV.math_n(nt, "MULTIPLY", c_ridge, top_m, clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", caustic, v1=0.30, clamp=True), (0.12, 0.18, 0.12, 1.0), (0.18, 0.56, 0.64, 1.0), a_sock=col_ao), bsdf.inputs["Base Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", caustic, v1=0.26), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=grime, b_sock=grain), 0.20, 0.82, 0.22, 0.38), bsdf.inputs["Roughness"])
    MV.add_bump(nt, grain, bsdf, 0.08, 0.0005)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.72), (("Specular IOR Level",), 0.58), (("Specular Tint",), (0.46, 0.58, 0.52, 1.0)),
        (("Sheen Weight",), 0.04), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight",), 0.30), (("Coat Roughness",), 0.14),
        (("Emission Color",), (0.14, 0.54, 0.62, 1.0)),
    ))
    return mat

def _build_copper_coil(root: Any) -> bpy.types.Material:
    """Fluxgate magnetometer wound enameled copper coil with crisp turn ridges & warm energized sheen."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Torpedo_CopperCoil", principled=True)
    vec = MV.obj_vec(nt, root, (4.0, 4.0, 4.0))
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal048B", ("polyhaven", "metal_plate_02")), vec,
        box=True, tint=(1.0, 0.48, 0.18, 1.0), fallback_rgba=(0.92, 0.40, 0.14, 1.0),
        rough_range=(0.11, 0.22), metallic_val=0.98, norm_str=0.36,
    )
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value = 56.0, 2.5
    nt.links.new(vec, wv.inputs["Vector"])
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.36, 0.0012)
    MV.set_bsdf(bsdf, (
        (("Specular IOR Level",), 0.66), (("Specular Tint",), (0.98, 0.58, 0.28, 1.0)),
        (("Sheen Tint",), DARK_SHEEN), (("Anisotropic",), 0.68), (("Coat Weight",), 0.40), (("Coat Roughness",), 0.08),
        (("Emission Color",), (1.0, 0.48, 0.14, 1.0)), (("Emission Strength",), 0.52),
    ))
    return mat

def _build_torpedo_pcb(root: Any) -> bpy.types.Material:
    """Military conformal-coated dark emerald guidance PCB with crisp gold trace shimmer."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Torpedo_PCB", principled=True)
    vec = MV.obj_vec(nt, root, (14.0, 14.0, 14.0))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 6.5, 0.35
    nt.links.new(vec, wv.inputs["Vector"])
    trace = MV.map_range(nt, wv.outputs["Fac"], 0.76, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", trace, (0.032, 0.24, 0.095, 1.0), (0.92, 0.74, 0.24, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, trace, 0.0, 1.0, 0.20, 0.92), bsdf.inputs["Metallic"])
    MV.add_bump(nt, trace, bsdf, 0.20, 0.0005)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.18), (("Coat Weight",), 0.58), (("Coat Roughness",), 0.08)))
    return mat


def _build_warhead_charge(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Torpedo_WarheadCharge", principled=True)
    vec = MV.obj_vec(nt, root, (3.2, 3.2, 3.2))
    base_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Concrete031", ("ambientcg", "PaintedMetal006")), vec,
        box=True, tint=(0.58, 0.46, 0.22, 1.0), fallback_rgba=(0.44, 0.34, 0.16, 1.0),
        rough_range=(0.64, 0.86), metallic_val=0.0, norm_str=0.52,
    )
    if base_s is not None:
        nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level",), 0.24), (("Specular Tint",), DARK_SPEC), (("Sheen Tint",), DARK_SHEEN)))
    return mat



def _build_subsea_backdrop(root: Any) -> bpy.types.Material:
    """Deep abyssal seabed faded smoothly to transparent #000810 (ZERO bottom 7% floor seam!)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Subsea_Backdrop", principled=True)
    bsdf.inputs["Base Color"].default_value = (0.0012, 0.0085, 0.020, 1.0)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Specular IOR Level",), 0.0), (("Sheen Weight",), 0.0), (("Emission Strength",), 0.0)))
    cam_d = nt.nodes.new("ShaderNodeCameraData")
    alpha = MV.map_range(nt, cam_d.outputs["View Z Depth"], 42.0, 95.0, 1.0, 0.0, "SMOOTHSTEP")
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, ms.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_gold_highlight(root: Any) -> bpy.types.Material:
    """Diegetic pre-snap molten-amber structural yield stress band at X=0 (smooth transparent falloff, zero rectangular seams)."""
    mat, nt, out = MV.new_mat("Mat_Diegetic_GoldHighlight")
    stress_v = nt.nodes.new("ShaderNodeValue"); stress_v.name = "StressGlowFactor"; stress_v.outputs[0].default_value = 0.0
    vec = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    xn = MV.math_n(nt, "DIVIDE", sep.outputs["X"], v1=1.85)
    gauss = MV.math_n(nt, "EXPONENT", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", xn, xn), v1=-1.0), clamp=True)
    crk = MV.domain_warp_noise(nt, vec, 0.55, 0.42, 1.45, detail=6.0, rough=0.66)
    vein = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", v0=1.0, s1=MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", crk, v1=2.0), v1=1.0)), clamp=True), v1=1.8, clamp=True)
    eff = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", stress_v.outputs[0], gauss), MV.map_range(nt, vein, 0.12, 0.88, 0.38, 1.0, "SMOOTHSTEP"), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, eff, 0.25, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.010, 1.0), (1.0, 0.68, 0.045, 1.0)), em.inputs["Color"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", eff, v1=4.4), em.inputs["Strength"])
    MV._mix_transparent(nt, MV.map_range(nt, eff, 0.04, 0.78, 0.0, 0.92, "SMOOTHSTEP"), em.outputs["Emission"], out)
    return mat


def _build_charred_hull_red(root: Any) -> bpy.types.Material:
    """Blast-scorched dark crimson naval plates with charred oil-black torn edges (zero flat origami paper!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Ship_HullRedCharred", principled=True)
    soot_n = MV.domain_warp_noise(nt, MV.obj_vec(nt, None, (0.45, 0.45, 0.45)), 1.2, 0.45, 3.6, detail=7.0, rough=0.68)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    edge_c = MV.map_range(nt, geom.outputs["Pointiness"], 0.515, 0.585, 0.0, 1.0, "SMOOTHSTEP")
    char_f = MV.math_n(nt, "ADD", MV.map_range(nt, soot_n, 0.36, 0.78, 0.18, 0.88, "SMOOTHSTEP"), MV.math_n(nt, "MULTIPLY", edge_c, v1=0.65), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", char_f, (0.16, 0.032, 0.022, 1.0), (0.014, 0.012, 0.013, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, char_f, 0.0, 1.0, 0.56, 0.88), bsdf.inputs["Roughness"])
    MV.add_bump(nt, soot_n, bsdf, 0.42, 0.004)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.24), (("Specular IOR Level",), 0.26), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_fracture_cold_edge(root: Any) -> bpy.types.Material:
    """Sheared raw cold naval steel fracture edges (bright brushed bare steel, zero underwater molten orange)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Fracture_ColdSteel", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, root, (2.4, 2.4, 2.4)), 4.0, detail=6.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, n, 0.25, 0.80, 0.0, 1.0), (0.26, 0.30, 0.34, 1.0), (0.64, 0.70, 0.74, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, n, 0.20, 0.82, 0.18, 0.38), bsdf.inputs["Roughness"])
    MV.add_bump(nt, n, bsdf, 0.28, 0.002)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Specular IOR Level",), 0.52), (("Anisotropic",), 0.55)))
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    """Official in-world channel marking `GOYAL S MO MK-48` crisp naval tactical white stencil."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Torpedo_StencilBrand", principled=True)
    wear = MV.noise(nt, MV.obj_vec(nt, root, (16.0, 16.0, 16.0)), 2.2, detail=5.0, rough=0.62).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wear, 0.28, 0.82, 0.0, 0.16), (0.90, 0.92, 0.88, 1.0), (0.64, 0.68, 0.64, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.04), (("Roughness",), 0.48), (("Specular IOR Level",), 0.28), (("Emission Color",), (0.85, 0.90, 0.88, 1.0)), (("Emission Strength",), 0.12)))
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all 15 core naval/subsea PBR materials and merge all AgX VFX materials."""
    r_torp = MV.pick_root(local_roots, "torpedo", "hero")
    r_ship = MV.pick_root(local_roots, "ship", "hero")
    r_env = MV.pick_root(local_roots, "env", "ocean", "hero")
    mats: dict[str, bpy.types.Material] = {
        "torpedo_olive": _build_torpedo_matte_olive(r_torp),
        "torpedo_cut": _build_naval_metal(
            "Mat_Torpedo_Cutaway", r_torp, (2.2, 2.2, 2.2), ("ambientcg", "Metal027"), ("polyhaven", "metal_plate_02"),
            tint=(0.48, 0.52, 0.56, 1.0), fallback_rgba=(0.30, 0.33, 0.36, 1.0), edge_rgba=(0.74, 0.78, 0.82, 1.0),
            rough_rng=(0.16, 0.30), metallic=0.94, norm_str=0.38, aniso=0.58, coat_w=0.16, coat_r=0.12, ao_dist=0.04,
        ),
        "bronze_prop": _build_naval_metal(
            "Mat_Torpedo_BronzeProp", r_torp, (1.8, 1.8, 1.8), ("ambientcg", "Metal048A"), ("polyhaven", "metal_plate_02"),
            tint=(0.84, 0.62, 0.24, 1.0), fallback_rgba=(0.62, 0.42, 0.16, 1.0), edge_rgba=(0.96, 0.78, 0.42, 1.0),
            rough_rng=(0.11, 0.24), metallic=0.98, norm_str=0.38, spec_tint=(0.82, 0.64, 0.30, 1.0), aniso=0.64, coat_w=0.24, coat_r=0.09, ao_dist=0.08,
        ),
        "copper_coil": _build_copper_coil(r_torp),
        "torpedo_pcb": _build_torpedo_pcb(r_torp),
        "warhead_charge": _build_warhead_charge(r_torp),
        "hull_grey": _build_naval_metal(
            "Mat_Ship_HullGrey", r_ship, (0.14, 0.14, 0.14), ("ambientcg", "MetalPlates013"), ("polyhaven", "metal_plate_02"),
            tint=(0.35, 0.40, 0.45, 1.0), fallback_rgba=(0.24, 0.28, 0.32, 1.0), edge_rgba=(0.48, 0.52, 0.56, 1.0),
            rough_rng=(0.38, 0.58), metallic=0.44, norm_str=0.52, aniso=0.28, coat_w=0.10, coat_r=0.28, ao_dist=0.85,
            streak_scale=(0.24, 0.24, 0.04), streak_max=0.11, albedo_sat=0.06,
        ),
        "hull_boottop": _build_naval_metal(
            "Mat_Ship_HullBootTop", r_ship, (0.20, 0.20, 0.20), ("ambientcg", "MetalPlates013"), ("polyhaven", "metal_plate_02"),
            tint=(0.11, 0.13, 0.16, 1.0), fallback_rgba=(0.018, 0.022, 0.026, 1.0), edge_rgba=(0.12, 0.14, 0.16, 1.0),
            rough_rng=(0.48, 0.74), metallic=0.22, norm_str=0.68, aniso=0.18, coat_w=0.10, coat_r=0.30, ao_dist=0.85,
            streak_scale=(0.26, 0.26, 0.06), streak_max=0.22, albedo_sat=0.10,
        ),
        "hull_red_antifoul": _build_naval_metal(
            "Mat_Ship_HullRedAntifoul", r_ship, (0.22, 0.22, 0.22), ("ambientcg", "MetalPlates013"), ("polyhaven", "metal_plate_02"),
            tint=(0.64, 0.075, 0.052, 1.0), fallback_rgba=(0.22, 0.028, 0.020, 1.0), edge_rgba=(0.38, 0.078, 0.052, 1.0),
            rough_rng=(0.64, 0.88), metallic=0.06, norm_str=0.62, aniso=0.08, coat_w=0.0, coat_r=0.40, ao_dist=0.85,
            streak_scale=None, albedo_sat=0.12, spec_ior=0.20,
        ),
        "hull_red_charred": _build_charred_hull_red(r_ship),
        "keel_steel": _build_naval_metal(
            "Mat_Ship_KeelSteel", r_ship, (0.28, 0.28, 0.28), ("polyhaven", "rusty_metal_02"), ("polyhaven", "metal_plate_02"),
            tint=(0.22, 0.24, 0.27, 1.0), fallback_rgba=(0.12, 0.13, 0.15, 1.0), edge_rgba=(0.58, 0.62, 0.66, 1.0),
            rough_rng=(0.22, 0.44), metallic=0.92, norm_str=0.68, aniso=0.48, coat_w=0.22, coat_r=0.14, ao_dist=0.45,
        ),
        "subsea_backdrop": _build_subsea_backdrop(r_env),
        "gold_highlight": _build_gold_highlight(r_ship), "fracture_hot": _build_fracture_cold_edge(r_ship),
        "stencil_brand": _build_stencil_brand(r_torp),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    mats.update(MB.build_blast_materials(local_roots))
    mats.update(MS.build_sea_materials(local_roots))
    MS.key_sea_time()
    return mats


build_all_materials = build_materials
