"""flamethrower_materials.py — Real 2K PBR & AgX Military Hardware Materials for Episode #09 (Blender 5.3, <= 348 lines).

ZERO Poly Haven `metal_plate` diamond-plate! Uses `Metal032`/`Metal063`/`metal_plate_02`/`green_metal_rust`/`Metal048B`/
`concrete_wall_006`/`aerial_rocks_04`, weathered concrete + unmistakable charred carbon scorch, dark parkerized gunmetal,
translucent honey-amber gel (`IOR 1.38`), dark braided rubber hose & VDI-30 knurled tactical polymer grip.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import flamethrower_mat_vfx as MV

RGBA, VEC3 = MV.RGBA, MV.VEC3
DARK_SHEEN: RGBA = (0.04, 0.045, 0.055, 1.0)
DARK_SPEC: RGBA = (0.18, 0.20, 0.24, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    specs = ((source, asset_id), fallback) if fallback else ((source, asset_id),)
    for src, aid in specs:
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
    """Wire real 2K PBR canonical channels (`albedo`, `ao`, `roughness`, `metallic`, `normal`) and return `(base_sock, rough_sock)`."""
    base_sock = None
    if "albedo" in maps:
        t_alb = _img_tex(nt, maps["albedo"], vec_sock, non_color=False, box=box)
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        mx.inputs[7].default_value = tint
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
        r_sock = MV.map_range(nt, MV.noise(nt, vec_sock, 110.0, detail=7.0).outputs["Fac"], 0.2, 0.8, rough_range[0], rough_range[1])
    nt.links.new(r_sock, bsdf.inputs["Roughness"])

    if "metallic" in maps and metallic_val > 0.05:
        t_m = _img_tex(nt, maps["metallic"], vec_sock, non_color=True, box=box)
        nt.links.new(MV.map_range(nt, t_m.outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = metallic_val

    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, non_color=True, box=box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            h = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"])
            MV.add_bump(nt, h, bsdf, norm_str * 0.45, 0.0012)
    return base_sock, r_sock


def _build_weathered_dark_metal(
    name: str, root: Any, scale: VEC3, pbr_spec: tuple[str, str], fb_spec: tuple[str, str],
    tint: RGBA, fallback_rgba: RGBA, edge_rgba: RGBA, rough_rng: tuple[float, float],
    metallic: float, norm_str: float, spec_tint: RGBA, sheen_tint: RGBA, aniso: float,
    wear_max: float = 0.36, gritty: bool = False, spec_level: float = 0.40,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    vec = MV.obj_vec(nt, root, scale)
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr(pbr_spec[0], pbr_spec[1], fb_spec), vec, box=True, tint=tint,
        fallback_rgba=fallback_rgba, rough_range=rough_rng, metallic_val=metallic, norm_str=norm_str, ao_mix=0.65 if gritty else 0.55,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.028
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    dark_c = (fallback_rgba[0] * 0.42, fallback_rgba[1] * 0.42, fallback_rgba[2] * 0.42, 1.0)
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
        ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, streak, 0.22, 0.70, 0.0, 0.68, "SMOOTHSTEP"), fallback_rgba, (0.006, 0.008, 0.004, 1.0), a_sock=ao_col)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_level), (("Specular Tint",), spec_tint),
        (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.72), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    return mat


def _build_tank_cut(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Tank_Cut", principled=True)
    mill = MV.noise(nt, MV.obj_vec(nt, root, (26.0, 320.0, 320.0)), 3.4, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.28, 0.31, 0.36, 1.0)), (("Metallic",), 0.94), (("Anisotropic",), 0.42),
        (("Specular IOR Level", "Specular"), 0.44), (("Specular Tint",), (0.38, 0.42, 0.48, 1.0)),
        (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.0),
    ))
    nt.links.new(MV.map_range(nt, mill, 0.20, 0.80, 0.22, 0.32), bsdf.inputs["Roughness"])
    MV.add_bump(nt, mill, bsdf, 0.06, 0.00014)
    return mat


def _build_brass_valve(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Brass_Valve", principled=True)
    vec = MV.obj_vec(nt, root, (3.2, 6.0, 6.0))
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("ambientcg", "Metal048B", ("ambientcg", "Metal058A")), vec, box=True,
        tint=(0.76, 0.54, 0.17, 1.0), fallback_rgba=(0.58, 0.40, 0.12, 1.0),
        rough_range=(0.24, 0.42), metallic_val=0.94, norm_str=0.50,
    )
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    grime = MV.noise(nt, vec, 95.0, detail=6.0, rough=0.66).outputs["Fac"]
    oil_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, ao.outputs["AO"], 0.15, 0.88, 1.0, 0.0, "SMOOTHSTEP"),
                      MV.map_range(nt, grime, 0.25, 0.80, 0.35, 1.0), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", oil_m, (0.58, 0.40, 0.12, 1.0), (0.09, 0.06, 0.02, 1.0), a_sock=base_s), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", oil_m, 0.32, 0.42, a_sock=rough_s), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.48), (("Specular Tint",), (0.86, 0.66, 0.28, 1.0)),
        (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight", "Clearcoat"), 0.04),
        (("Coat Roughness", "Clearcoat Roughness"), 0.24),
    ))
    return mat


def _build_gel_fuel(root: Any) -> bpy.types.Material:
    """Glass-clear glossy honey-amber napalm (`Trans 0.92, IOR 1.44, Rough 0.02..0.06, Coat 1.0`) + Beer-Lambert VolumeAbsorption."""
    mat, nt, bsdf, out = MV.new_mat("Mat_FT_Gel_Fuel", principled=True)
    vec = MV.obj_vec(nt, root, (4.2, 4.2, 4.2))
    swirl = MV.domain_warped_noise(nt, vec, 6.0, 0.07, 15.0, detail=6.5, rough=0.52, dist=0.95)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, swirl, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"),
                          (0.86, 0.46, 0.04, 1.0), (0.98, 0.70, 0.12, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, swirl, 0.20, 0.80, 0.02, 0.06), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.44), (("Transmission Weight", "Transmission"), 0.92),
        (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), (1.0, 0.68, 0.18, 1.0)),
        (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.02), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN),
    ))
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Gel_Glow", 0.0
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.008, 1.0)
    nt.links.new(val.outputs[0], bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, swirl, bsdf, 0.14, 0.0014)
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.92, 0.56, 0.08, 1.0))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value, va.inputs["Density"].default_value = (0.48, 0.14, 0.006, 1.0), 22.0
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gel_bubble() -> bpy.types.Material:
    mat, nt, bsdf, out = MV.new_mat("Mat_FT_Gel_Bubble", principled=True)
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.92, 0.58, 0.14, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.10),
        (("IOR",), 1.06), (("Transmission Weight", "Transmission"), 0.72),
        (("Coat Weight", "Clearcoat"), 0.45), (("Coat Roughness", "Clearcoat Roughness"), 0.10),
    ))
    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.95, 0.70, 0.28, 1.0))
    return mat


def _build_braided_hose(root: Any) -> bpy.types.Material:
    """True matte-black braided reinforced rubber hose (`Base 0.005..0.014`, tight `Scale=145` weave, `Bump=0.72`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Braided_Hose", principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for w, ang in ((w1, 0.785), (w2, -0.785)):
        w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "DIAGONAL", "SIN"
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 145.0, 1.0
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (ang, 0.0, ang)
        nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
    weave = MV.math_n(nt, "MAXIMUM", w1.outputs["Fac"], w2.outputs["Fac"], clamp=True)
    h = MV.mix_n(nt, "FLOAT", 0.22, 0.5, 0.5, a_sock=weave, b_sock=MV.noise(nt, vec, 320.0, detail=6.0, rough=0.68).outputs["Fac"])
    nt.links.new(MV.mix_n(nt, "RGBA", h, (0.005, 0.0055, 0.006, 1.0), (0.014, 0.015, 0.017, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h, 0.15, 0.85, 0.60, 0.78), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.16), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, h, bsdf, 0.72, 0.0014)
    return mat


def _build_tactical_grip(root: Any) -> bpy.types.Material:
    """Deep VDI-30 diamond-checkered matte-black tactical polymer grip (`Base 0.005..0.016`, `IOR 1.49`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Tactical_Grip", principled=True)
    vec = MV.obj_vec(nt, root, (1.0, 1.0, 1.0))
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    for w, rot in ((w1, (0.0, 0.785, 0.0)), (w2, (0.0, -0.785, 0.0))):
        w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "X", "TRI"
        w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value = 260.0, 0.25
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = rot
        nt.links.new(vec, mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], w.inputs["Vector"])
    chk = MV.math_n(nt, "MULTIPLY", w1.outputs["Fac"], w2.outputs["Fac"], clamp=True)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 560.0
    nt.links.new(vec, vor.inputs["Vector"])
    pebble = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=chk, b_sock=vor.outputs["Distance"])
    nt.links.new(MV.mix_n(nt, "RGBA", pebble, (0.005, 0.0055, 0.006, 1.0), (0.016, 0.017, 0.020, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, pebble, 0.12, 0.88, 0.54, 0.76), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.01), (("Sheen Tint",), DARK_SHEEN)))
    MV.add_bump(nt, pebble, bsdf, 0.78, 0.0020)
    return mat


def _build_concrete_wall(wall_root: Any) -> bpy.types.Material:
    """Weathered grey reinforced concrete (`concrete_wall_006`) + unmistakable dark charred carbon blast scorch & soot fan."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Concrete_Wall", principled=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    base_s, rough_s = _wire_pbr_core(
        nt, bsdf, _fetch_pbr("polyhaven", "concrete_wall_006", ("polyhaven", "concrete_floor_worn_001")),
        tc.outputs["UV"], box=False, tint=(0.46, 0.48, 0.50, 1.0), fallback_rgba=(0.24, 0.25, 0.27, 1.0),
        rough_range=(0.76, 0.92), metallic_val=0.0, norm_str=0.88, ao_mix=0.58,
    )
    w_vec = MV.obj_vec(nt, wall_root)
    warp = MV.noise(nt, w_vec, 2.0, detail=6.0, rough=0.65).outputs["Color"]
    w_off = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", warp, vec1=(0.5, 0.5, 0.5)), scale=0.38)
    p_scorch = MV.vmath(nt, "ADD", MV.vmath(nt, "MULTIPLY", w_vec, vec1=(1.0, 0.92, 0.54)), s1=w_off)
    dist = MV.vmath(nt, "LENGTH", MV.vmath(nt, "SUBTRACT", p_scorch, vec1=(0.0, 0.0, 0.24)))
    scorch_mask = MV.map_range(nt, dist, 0.22, 1.48, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", scorch_mask, (0.005, 0.005, 0.005, 1.0), (0.24, 0.25, 0.27, 1.0), b_sock=base_s), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", scorch_mask, 0.97, 0.85, b_sock=rough_s), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.85), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_gravel_ground(env_root: Any) -> bpy.types.Material:
    """Warm-brown/grey dry compacted earthen range berms & gravel (`aerial_rocks_04` / `sandy_gravel_02` 2K PBR)."""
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
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(base_s, mx.inputs[6]); nt.links.new(soil_tint, mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.86), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_gold_highlight(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Gold_Highlight", principled=True)
    grain = MV.noise(nt, MV.obj_vec(nt, root, (16.0, 200.0, 200.0)), 3.2, detail=6.0, rough=0.52).outputs["Fac"]
    MV.set_bsdf(bsdf, ((("Base Color",), (0.95, 0.68, 0.14, 1.0)), (("Metallic",), 0.96), (("Anisotropic",), 0.36), (("Coat Weight", "Clearcoat"), 0.20), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    nt.links.new(MV.map_range(nt, grain, 0.2, 0.8, 0.14, 0.22), bsdf.inputs["Roughness"])
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.45, "Highlight_Glow", 0.28
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.64, 0.06, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", val.outputs[0], MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.45, 1.20)), bsdf.inputs["Emission Strength"])
    MV.add_bump(nt, grain, bsdf, 0.03, 0.00010)
    return mat


def _build_stencil_brand(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_FT_Stencil_Brand", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, root), 560.0, detail=5.0, rough=0.58).outputs["Fac"]
    MV.set_bsdf(bsdf, (
        (("Base Color",), (0.88, 0.86, 0.78, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.75),
        (("Specular IOR Level", "Specular"), 0.16), (("Emission Color", "Emission"), (0.90, 0.88, 0.80, 1.0)),
        (("Emission Strength",), 0.12), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN),
    ))
    MV.add_bump(nt, n, bsdf, 0.04, 0.00008)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 14 Episode #09 2K PBR hardware/range materials and merge 10 AgX VFX shaders."""
    roots = local_roots or {}
    hero, tank = MV.pick_root(roots, "hero", "wand"), MV.pick_root(roots, "backpack", "tank", "hero")
    wand, wall, env = MV.pick_root(roots, "wand", "hero"), MV.pick_root(roots, "wall", "env", "hero"), MV.pick_root(roots, "env", "wall", "hero")
    return {
        "tank_olive": _build_weathered_dark_metal(
            "Mat_FT_Tank_Olive", tank, (2.8, 2.8, 2.8), ("polyhaven", "green_metal_rust"), ("ambientcg", "PaintedMetal006"),
            (0.30, 0.36, 0.19, 1.0), (0.048, 0.066, 0.028, 1.0), (0.22, 0.25, 0.24, 1.0),
            (0.38, 0.76), 0.28, 0.88, (0.20, 0.24, 0.16, 1.0), (0.05, 0.07, 0.04, 1.0), 0.22, wear_max=0.24, gritty=True,
        ),
        "tank_cut": _build_tank_cut(tank), "brass_valve": _build_brass_valve(wand),
        "nitrogen_steel": _build_weathered_dark_metal(
            "Mat_FT_Nitrogen_Steel", tank, (2.6, 2.6, 2.6), ("ambientcg", "Metal032"), ("polyhaven", "metal_plate_02"),
            (0.18, 0.21, 0.26, 1.0), (0.052, 0.062, 0.076, 1.0), (0.30, 0.34, 0.40, 1.0),
            (0.28, 0.44), 0.88, 0.54, DARK_SPEC, DARK_SHEEN, 0.40, wear_max=0.26,
        ),
        "wand_gunmetal": _build_weathered_dark_metal(
            "Mat_FT_Wand_Gunmetal", wand, (3.0, 3.0, 3.0), ("ambientcg", "Metal063"), ("polyhaven", "metal_plate_02"),
            (0.030, 0.036, 0.046, 1.0), (0.014, 0.017, 0.022, 1.0), (0.20, 0.24, 0.30, 1.0),
            (0.30, 0.48), 0.86, 0.62, DARK_SPEC, DARK_SHEEN, 0.38, wear_max=0.28,
        ),
        "gel_fuel": _build_gel_fuel(tank), "gel_bubble": _build_gel_bubble(),
        "braided_hose": _build_braided_hose(wand), "tactical_grip": _build_tactical_grip(wand),
        "concrete_wall": _build_concrete_wall(wall), "gravel_ground": _build_gravel_ground(env),
        "tripod_steel": _build_weathered_dark_metal(
            "Mat_FT_Tripod_Steel", env, (2.4, 2.4, 2.4), ("ambientcg", "Metal063"), ("polyhaven", "metal_plate_02"),
            (0.016, 0.018, 0.022, 1.0), (0.010, 0.012, 0.015, 1.0), (0.08, 0.09, 0.11, 1.0),
            (0.64, 0.84), 0.32, 0.62, DARK_SPEC, DARK_SHEEN, 0.16, wear_max=0.14, spec_level=0.14,
        ),
        "gold_highlight": _build_gold_highlight(hero), "stencil_brand": _build_stencil_brand(tank),
        **MV.build_vfx_materials(roots),
    }
