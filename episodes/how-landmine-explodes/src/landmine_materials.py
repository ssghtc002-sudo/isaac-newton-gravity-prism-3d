"""landmine_materials.py — Real 2K PBR & AgX Ordnance/Soil/Burlap Materials for Ep #07 (Blender 5.3, <= 350 lines)."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import landmine_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.06, 0.06, 0.07, 1.0)
DARK_SPEC: RGBA = (0.18, 0.20, 0.22, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try: return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception: continue
    return {}


def _img_tex(nt: Any, path: Path, vec_sock: Any, non_color: bool, box: bool) -> Any:
    tex = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"; tex.image = img
    if box: tex.projection, tex.projection_blend = "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"]); return tex


def _wire_pbr_core(nt: Any, bsdf: Any, maps: dict[str, Path], vec_sock: Any, *, box: bool, tint: RGBA, fallback_rgba: RGBA, rough_range: tuple[float, float], metallic_val: float, norm_str: float, ao_mix: float = 0.55) -> tuple[Any, Any]:
    base_sock = None
    if "albedo" in maps:
        base_sock = MV.mix_n(nt, "RGBA", 1.0, fallback_rgba, tint, a_sock=_img_tex(nt, maps["albedo"], vec_sock, False, box).outputs["Color"]); base_sock.node.blend_type = "MULTIPLY"
    else: bsdf.inputs["Base Color"].default_value = fallback_rgba
    if "ao" in maps and base_sock is not None:
        base_sock = MV.mix_n(nt, "RGBA", ao_mix, fallback_rgba, (1.0, 1.0, 1.0, 1.0), a_sock=base_sock, b_sock=_img_tex(nt, maps["ao"], vec_sock, True, box).outputs["Color"]); base_sock.node.blend_type = "MULTIPLY"
    r_in = _img_tex(nt, maps["roughness"], vec_sock, True, box).outputs["Color"] if "roughness" in maps else MV.noise(nt, vec_sock, 120.0, detail=7.0).outputs["Fac"]
    nt.links.new(MV.map_range(nt, r_in, 0.12 if "roughness" in maps else 0.2, 0.88 if "roughness" in maps else 0.8, rough_range[0], rough_range[1]), bsdf.inputs["Roughness"])
    if "metallic" in maps and metallic_val > 0.05: nt.links.new(MV.map_range(nt, _img_tex(nt, maps["metallic"], vec_sock, True, box).outputs["Color"], 0.0, 1.0, max(0.0, metallic_val - 0.14), metallic_val), bsdf.inputs["Metallic"])
    else: bsdf.inputs["Metallic"].default_value = metallic_val
    norm_out = None
    if "normal" in maps:
        t_n = _img_tex(nt, maps["normal"], vec_sock, True, box)
        if not box:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.space, nm.inputs["Strength"].default_value = "TANGENT", norm_str
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = nm.outputs["Normal"]
        else:
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t_n.outputs["Color"], sep.inputs["Color"])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = norm_str * 0.45, 0.0014
            nt.links.new(MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=sep.outputs["Red"], b_sock=sep.outputs["Green"]), bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); norm_out = bp.outputs["Normal"]
    return base_sock, norm_out


def _add_metal_wear(nt: Any, bsdf: Any, base_sock: Any, vec: Any, fallback_rgba: RGBA, edge_rgba: RGBA, spec_tint: RGBA, sheen_tint: RGBA, aniso: float = 0.36, spec_ior: float = 0.42) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    ao_col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (fallback_rgba[0] * 0.48, fallback_rgba[1] * 0.48, fallback_rgba[2] * 0.48, 1.0), fallback_rgba, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry"); chip = MV.noise(nt, vec, 185.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.565, 0.625, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.30, 0.84, 0.08, 0.34), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, fallback_rgba, edge_rgba, a_sock=ao_col), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), spec_ior), (("Specular Tint",), spec_tint), (("Sheen Weight",), 0.02), (("Sheen Roughness",), 0.74), (("Sheen Tint",), sheen_tint), (("Coat Weight", "Clearcoat"), 0.0)))


def _build_soil_surface(env_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Soil_Surface", principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.35, 1.35, 1.35); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr("polyhaven", "aerial_rocks_04", ("polyhaven", "sandy_gravel_02")), mp.outputs["Vector"], box=False, tint=(0.56, 0.46, 0.35, 1.0), fallback_rgba=(0.18, 0.13, 0.085, 1.0), rough_range=(0.78, 0.94), metallic_val=0.0, norm_str=0.95)
    if base_s is not None:
        macro = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 0.28, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.72, 1.15, "SMOOTHSTEP")
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.18, 0.13, 0.085, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=macro); col_s.node.blend_type = "MULTIPLY"; nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.22), (("Specular Tint",), (0.20, 0.17, 0.13, 1.0)), (("Sheen Weight",), 0.03), (("Sheen Tint",), (0.09, 0.07, 0.05, 1.0))))
    return mat


def _build_soil_cut(env_root: Any, name: str = "Mat_Mine_Soil_Cut", tint: RGBA = (0.48, 0.37, 0.26, 1.0)) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr("polyhaven", "brown_mud_02", ("polyhaven", "aerial_rocks_04")), MV.obj_vec(nt, env_root, (2.4, 2.4, 2.4)), box=True, tint=tint, fallback_rgba=(0.10, 0.07, 0.045, 1.0), rough_range=(0.74, 0.90), metallic_val=0.0, norm_str=0.95)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(MV.obj_vec(nt, env_root), sep.inputs["Vector"])
    warp = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root), 5.5, detail=4.0).outputs["Fac"], 0.0, 1.0, -0.025, 0.025)
    strata = MV.map_range(nt, MV.math_n(nt, "ADD", sep.outputs["Z"], warp), -0.24, -0.02, 0.58, 1.05, "SMOOTHSTEP")
    if base_s is not None:
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.10, 0.07, 0.045, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=strata); col_s.node.blend_type = "MULTIPLY"; nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), (0.16, 0.13, 0.09, 1.0)), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_wet_mud_clod(env_root: Any) -> bpy.types.Material:
    """Matte damp dark-brown earth clods (ZERO clearcoat, rough 0.76..0.94, spec 0.14, bump 1.15)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Soil_ClodDark", principled=True)
    vec = MV.obj_vec(nt, env_root, (3.2, 3.2, 3.2))
    maps = _fetch_pbr("polyhaven", "brown_mud_02", ("polyhaven", "aerial_rocks_04"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.24, 0.16, 0.095, 1.0),
                                    fallback_rgba=(0.075, 0.050, 0.028, 1.0), rough_range=(0.76, 0.94), metallic_val=0.0, norm_str=1.15)
    damp = MV.map_range(nt, MV.noise(nt, vec, 16.0, detail=6.0, rough=0.64).outputs["Fac"], 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    if base_s is not None:
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.075, 0.050, 0.028, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.mix_n(nt, "RGBA", damp, (1.0, 1.0, 1.0, 1.0), (0.74, 0.68, 0.62, 1.0)))
        col_s.node.blend_type = "MULTIPLY"; nt.links.new(col_s, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, damp, 0.0, 1.0, 0.94, 0.76), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.noise(nt, vec, 42.0, detail=7.0, rough=0.68).outputs["Fac"], bsdf, 0.45, 0.0022, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Coat Weight", "Clearcoat"), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Specular Tint",), (0.14, 0.11, 0.08, 1.0))))
    return mat


def _build_mine_olive(root: Any) -> bpy.types.Material:
    """Weathered military ordnance steel: 2K paint/rust PBR + vertical oil grime streaks + bare-metal edge chips."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Olive_Steel", principled=True)
    vec = MV.obj_vec(nt, root, (4.4, 4.4, 4.4))
    maps = _fetch_pbr("polyhaven", "green_metal_rust", ("ambientcg", "PaintedMetal006"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=True, tint=(0.24, 0.30, 0.14, 1.0),
                                    fallback_rgba=(0.052, 0.072, 0.032, 1.0), rough_range=(0.30, 0.58), metallic_val=0.48, norm_str=0.78)
    streak = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, root, (7.5, 7.5, 1.35)), 6.0, detail=6.0, rough=0.65).outputs["Fac"], 0.28, 0.74, 0.64, 1.06, "SMOOTHSTEP")
    if base_s is not None:
        base_s = MV.mix_n(nt, "RGBA", 1.0, (0.052, 0.072, 0.032, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=streak)
        base_s.node.blend_type = "MULTIPLY"
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.555, 0.615, 0.0, 1.0, "SMOOTHSTEP"),
                       MV.map_range(nt, MV.noise(nt, vec, 195.0, detail=6.0, rough=0.62).outputs["Fac"], 0.26, 0.78, 0.12, 0.62), clamp=True)
    nt.links.new(MV.mix_n(nt, "FLOAT", chip_m, 0.46, 0.94), bsdf.inputs["Metallic"])
    nt.links.new(MV.mix_n(nt, "FLOAT", chip_m, 0.44, 0.18), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.noise(nt, vec, 130.0, detail=7.0, rough=0.68).outputs["Fac"], bsdf, 0.14, 0.00045, normal_in=norm_s)
    _add_metal_wear(nt, bsdf, base_s, vec, (0.052, 0.072, 0.032, 1.0), (0.44, 0.46, 0.48, 1.0), (0.24, 0.27, 0.22, 1.0), (0.06, 0.08, 0.05, 1.0), 0.34, 0.44)
    return mat


def _build_mine_cut(root: Any) -> bpy.types.Material:
    """Machined CNC cutaway steel with subtle precision milling sheen (Bump 0.12, softened contrast) + edge AO."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_CNC_Cut", principled=True)
    vec = MV.obj_vec(nt, root)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Z", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 140.0, 0.45, 2.0
    nt.links.new(vec, wv.inputs["Vector"])
    grain = MV.noise(nt, MV.obj_vec(nt, root, (24.0, 240.0, 240.0)), 4.0, detail=5.0, rough=0.52).outputs["Fac"]
    mill = MV.mix_n(nt, "FLOAT", 0.30, 0.5, 0.5, a_sock=wv.outputs["Fac"], b_sock=grain)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.016
    raw_c = MV.mix_n(nt, "RGBA", mill, (0.18, 0.20, 0.23, 1.0), (0.24, 0.26, 0.29, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.10, 0.11, 0.13, 1.0), (0.24, 0.26, 0.29, 1.0), b_sock=raw_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, mill, 0.15, 0.85, 0.26, 0.36), bsdf.inputs["Roughness"])
    MV.add_bump(nt, mill, bsdf, 0.12, 0.00025)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.92), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.46), (("Specular Tint",), (0.24, 0.26, 0.30, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_brass_pin(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Brass_Pin", principled=True); vec = MV.obj_vec(nt, root, (8.0, 8.0, 8.0))
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", "Metal008", ("ambientcg", "Metal048B")), vec, box=True, tint=(0.94, 0.72, 0.26, 1.0), fallback_rgba=(0.82, 0.60, 0.20, 1.0), rough_range=(0.18, 0.30), metallic_val=0.98, norm_str=0.38)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), (0.94, 0.76, 0.36, 1.0)), (("Sheen Weight",), 0.0), (("Coat Weight", "Clearcoat"), 0.10))); return mat


def _build_steel_internal(root: Any, name: str = "Mat_Mine_Steel_Internal", tint: RGBA = (0.34, 0.37, 0.42, 1.0), rough_r: tuple[float, float] = (0.18, 0.32)) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True); vec = MV.obj_vec(nt, root, (5.5, 5.5, 5.5))
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", "Metal048B", ("polyhaven", "rusty_metal_02")), vec, box=True, tint=tint, fallback_rgba=(tint[0] * 0.72, tint[1] * 0.72, tint[2] * 0.72, 1.0), rough_range=rough_r, metallic_val=0.94, norm_str=0.52)
    _add_metal_wear(nt, bsdf, base_s, vec, (tint[0] * 0.65, tint[1] * 0.65, tint[2] * 0.65, 1.0), (0.54, 0.56, 0.60, 1.0), DARK_SPEC, DARK_SHEEN, 0.54, 0.50); return mat


def _build_steel_wire(root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Steel_Wire", principled=True); vec = MV.obj_vec(nt, root, (12.0, 12.0, 4.0))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", "Metal048B", ("ambientcg", "Metal032")), vec, box=True, tint=(0.44, 0.47, 0.52, 1.0), fallback_rgba=(0.30, 0.33, 0.36, 1.0), rough_range=(0.20, 0.32), metallic_val=0.95, norm_str=0.40)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", "DIAGONAL", 30.0, 1.2; nt.links.new(vec, wv.inputs["Vector"])
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.34, 0.00045, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Anisotropic",), 0.58), (("Specular IOR Level", "Specular"), 0.48), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN))); return mat


def _build_comp_b_tnt(root: Any) -> bpy.types.Material:
    """Linear earthy olive-ochre cast Comp-B/TNT main explosive (`0.085..0.155`, matte rough `0.86..0.95`)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_CompB_TNT", principled=True)
    vec = MV.obj_vec(nt, root, (14.0, 14.0, 14.0))
    gran = MV.noise(nt, vec, 42.0, detail=8.0, rough=0.68).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.feature, vn.inputs["Scale"].default_value = "F1", 110.0; nt.links.new(vec, vn.inputs["Vector"])
    h = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=gran, b_sock=vn.outputs["Distance"])
    nt.links.new(MV.mix_n(nt, "RGBA", gran, (0.085, 0.062, 0.022, 1.0), (0.155, 0.112, 0.038, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, h, 0.15, 0.85, 0.86, 0.95), bsdf.inputs["Roughness"])
    MV.add_bump(nt, h, bsdf, 0.55, 0.0012)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.02), (("Sheen Tint",), (0.12, 0.09, 0.04, 1.0))))
    return mat


def _build_black_powder(root: Any) -> bpy.types.Material:
    """Dark matte granular black-powder lifting charge disk (replaces shiny gold-bar look!)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_BlackPowder", principled=True)
    vec = MV.obj_vec(nt, root, (24.0, 24.0, 24.0))
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.feature, vn.inputs["Scale"].default_value = "F1", 160.0; nt.links.new(vec, vn.inputs["Vector"])
    ns = MV.noise(nt, vec, 60.0, detail=7.0, rough=0.72).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", ns, (0.018, 0.017, 0.016, 1.0), (0.052, 0.048, 0.044, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=ns, b_sock=vn.outputs["Distance"]), bsdf, 0.38, 0.0009)
    MV.set_bsdf(bsdf, ((("Roughness",), 0.88), (("Metallic",), 0.04), (("Specular IOR Level", "Specular"), 0.16)))
    return mat


def _build_launch_cup_interior(root: Any) -> bpy.types.Material:
    """Dark oil-stained & textured launch cup floor (`rusty_metal_02` 2K PBR + AO pre-scorch -> soot-black post-scorch)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_LaunchCup_Interior", principled=True)
    vec = MV.obj_vec(nt, root, (6.0, 6.0, 6.0))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("polyhaven", "rusty_metal_02", ("ambientcg", "Metal048B")), vec, box=True, tint=(0.14, 0.13, 0.12, 1.0), fallback_rgba=(0.030, 0.028, 0.026, 1.0), rough_range=(0.70, 0.90), metallic_val=0.42, norm_str=0.65)
    soot_n = MV.noise(nt, vec, 26.0, detail=7.0, rough=0.68).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.040
    ao_m = MV.map_range(nt, ao.outputs["AO"], 0.15, 0.92, 0.35, 1.0, "SMOOTHSTEP")
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Cup_Char_Factor", 0.0
    clean_c = MV.mix_n(nt, "RGBA", 1.0, (0.032, 0.030, 0.028, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=ao_m); clean_c.node.blend_type = "MULTIPLY"
    scorch_c = MV.mix_n(nt, "RGBA", soot_n, (0.007, 0.007, 0.006, 1.0), (0.020, 0.018, 0.016, 1.0))
    nt.links.new(MV.mix_n(nt, "RGBA", val.outputs[0], (0.030, 0.028, 0.026, 1.0), (0.010, 0.009, 0.008, 1.0), a_sock=clean_c, b_sock=scorch_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", val.outputs[0], 0.74, 0.94), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "FLOAT", val.outputs[0], 0.40, 0.14), bsdf.inputs["Metallic"])
    MV.add_bump(nt, soot_n, bsdf, 0.35, 0.0008, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), DARK_SPEC)))
    return mat


def _build_burlap(
    env_root: Any, name: str = "Mat_Mine_Sandbag_Burlap",
    col_a: RGBA = (0.095, 0.075, 0.048, 1.0), col_b: RGBA = (0.34, 0.27, 0.18, 1.0),
    uv_scale: float = 1.0, dirt_var: bool = True, ao_min: float = 0.14,
    sheen_w: float = 0.10, weave_bump: bool = True, use_uv: bool = True, blast_soot: bool = False,
) -> bpy.types.Material:
    """Coarse camera-readable 2K woven jute burlap PBR (Rough 0.89-0.96, bold cross-hatch + heavy crater soot)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    tc, ov = nt.nodes.new("ShaderNodeTexCoord"), MV.obj_vec(nt, env_root)
    if use_uv:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); vec = mp.outputs["Vector"]
    else:
        vec = MV.obj_vec(nt, env_root, (uv_scale, uv_scale, uv_scale))
    maps = _fetch_pbr("polyhaven", "hessian_230", ("ambientcg", "Fabric031"))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, maps, vec, box=(not use_uv), tint=col_b, fallback_rgba=col_a, rough_range=(0.89, 0.96), metallic_val=0.0, norm_str=1.55, ao_mix=0.76)
    if dirt_var and base_s is not None:
        blotch = MV.map_range(nt, MV.noise(nt, ov, 3.6, detail=5.0, rough=0.68).outputs["Fac"], 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP")
        base_s = MV.mix_n(nt, "RGBA", 1.0, col_a, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.mix_n(nt, "RGBA", blotch, (0.44, 0.34, 0.22, 1.0), (1.04, 0.98, 0.90, 1.0))); base_s.node.blend_type = "MULTIPLY"
    if weave_bump:
        wv_v = tc.outputs["UV"] if use_uv else MV.obj_vec(nt, env_root, (1.0, 1.0, 1.0))
        wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
        for wv, d_ax in ((wx, "X"), (wy, "Y")):
            wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", d_ax, (11.5 if use_uv else 18.0), 0.55
            nt.links.new(wv_v, wv.inputs["Vector"])
        wv_h = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=wx.outputs["Fac"], b_sock=wy.outputs["Fac"])
        seam = MV.noise(nt, ov, 9.5, detail=6.0, rough=0.70, dist=0.75).outputs["Fac"]
        MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=wv_h, b_sock=seam), bsdf, 0.62, 0.0075, normal_in=norm_s)
        base_s = MV.mix_n(nt, "RGBA", 1.0, col_a, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.map_range(nt, wv_h, 0.05, 0.95, 0.54, 1.18)); base_s.node.blend_type = "MULTIPLY"
    else:
        MV.add_bump(nt, MV.noise(nt, ov, 14.0, detail=7.0, rough=0.68).outputs["Fac"], bsdf, 0.72, 0.0036, normal_in=norm_s)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.samples, ao.inputs["Distance"].default_value = 8, 0.26
    col_s = MV.mix_n(nt, "RGBA", 1.0, col_a, (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.map_range(nt, ao.outputs["AO"], 0.14, 0.90, ao_min, 1.0, "SMOOTHSTEP")); col_s.node.blend_type = "MULTIPLY"
    if blast_soot:
        rel_c = MV.vmath(nt, "SUBTRACT", ov, vec1=(1.42, 1.85, 0.0))
        rc = MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", rel_c, vec1=(1.0, 1.0, 0.0)))
        gn = nt.nodes.new("ShaderNodeNewGeometry")
        face_cr = MV.map_range(nt, MV.vmath(nt, "DOT_PRODUCT", gn.outputs["Normal"], MV.vmath(nt, "NORMALIZE", MV.vmath(nt, "SCALE", rel_c, scale=-1.0))), -0.25, 0.72, 0.35, 1.0, "SMOOTHSTEP")
        sn = MV.map_range(nt, MV.noise(nt, ov, 4.6, detail=6.0, rough=0.72, dist=0.5).outputs["Fac"], 0.20, 0.80, 0.50, 1.0, "SMOOTHSTEP")
        soot_f = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, rc, 0.62, 1.48, 0.92, 0.16, "SMOOTHSTEP"), MV.math_n(nt, "MULTIPLY", face_cr, sn), clamp=True)
        col_s = MV.mix_n(nt, "RGBA", soot_f, col_a, (0.010, 0.009, 0.008, 1.0), a_sock=col_s)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    sh_tint = (0.14, 0.11, 0.07, 1.0) if weave_bump else (0.12, 0.10, 0.07, 1.0)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.07), (("Sheen Weight",), sheen_w), (("Sheen Roughness",), 0.84), (("Sheen Tint",), sh_tint)))
    return mat


def _build_weathered_concrete(env_root: Any) -> bpy.types.Material:
    """Clean UV-mapped weathered precast concrete slab with soft dusty ground contact (ZERO dark streaks)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Concrete_Weathered", principled=True)
    tc, ov = nt.nodes.new("ShaderNodeTexCoord"), MV.obj_vec(nt, env_root)
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", "Concrete034", ("polyhaven", "aerial_rocks_04")), tc.outputs["UV"], box=False, tint=(0.30, 0.28, 0.25, 1.0), fallback_rgba=(0.16, 0.15, 0.13, 1.0), rough_range=(0.86, 0.95), metallic_val=0.0, norm_str=0.48)
    grime = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, env_root, (2.2, 2.2, 1.2)), 4.2, detail=6.0, rough=0.66).outputs["Fac"], 0.20, 0.80, 0.78, 1.04, "SMOOTHSTEP")
    col_g = MV.mix_n(nt, "RGBA", 1.0, (0.16, 0.15, 0.13, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=grime); col_g.node.blend_type = "MULTIPLY"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    dust_f = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.0, 0.24, 0.36, 0.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, ov, 7.5, detail=5.0).outputs["Fac"], 0.25, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", dust_f, (0.16, 0.15, 0.13, 1.0), (0.14, 0.10, 0.065, 1.0), a_sock=col_g), bsdf.inputs["Base Color"])
    MV.add_bump(nt, MV.noise(nt, ov, 28.0, detail=7.0, rough=0.70).outputs["Fac"], bsdf, 0.24, 0.0016, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_soil_surface_sealed(env_root: Any) -> bpy.types.Material:
    """Continuous 2K rocky dirt PBR for Env_Terrain_Sealed (f>=1188) + organic noise-warped radial blast scorch marks."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Mine_Soil_Sealed", principled=True)
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.35, 1.35, 1.35); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    base_s, _ = _wire_pbr_core(nt, bsdf, _fetch_pbr("polyhaven", "aerial_rocks_04", ("polyhaven", "sandy_gravel_02")), mp.outputs["Vector"], box=False, tint=(0.56, 0.46, 0.35, 1.0), fallback_rgba=(0.18, 0.13, 0.085, 1.0), rough_range=(0.78, 0.94), metallic_val=0.0, norm_str=0.95)
    ov = MV.obj_vec(nt, env_root)
    macro = MV.map_range(nt, MV.noise(nt, ov, 0.28, detail=5.0, rough=0.62).outputs["Fac"], 0.22, 0.78, 0.72, 1.15, "SMOOTHSTEP")
    wn = MV.map_range(nt, MV.noise(nt, ov, 4.2, detail=6.0, rough=0.68).outputs["Fac"], 0.0, 1.0, -0.16, 0.16)
    sc0 = MV.map_range(nt, MV.math_n(nt, "ADD", MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", ov, vec1=(1.0, 1.0, 0.0))), wn), 0.14, 0.72, 0.05, 1.0, "SMOOTHSTEP")
    sc1 = MV.map_range(nt, MV.math_n(nt, "ADD", MV.vmath(nt, "LENGTH", MV.vmath(nt, "MULTIPLY", MV.vmath(nt, "SUBTRACT", ov, vec1=(1.42, 1.85, 0.0)), vec1=(1.0, 1.0, 0.0))), wn), 0.35, 1.35, 0.04, 1.0, "SMOOTHSTEP")
    if base_s is not None:
        col_s = MV.mix_n(nt, "RGBA", 1.0, (0.18, 0.13, 0.085, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=base_s, b_sock=MV.math_n(nt, "MULTIPLY", macro, MV.math_n(nt, "MULTIPLY", sc0, sc1))); col_s.node.blend_type = "MULTIPLY"; nt.links.new(col_s, bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Specular Tint",), (0.18, 0.15, 0.12, 1.0)), (("Sheen Weight",), 0.03), (("Sheen Tint",), (0.09, 0.07, 0.05, 1.0)))); return mat


def _build_boot_mats(boot_root: Any) -> dict[str, bpy.types.Material]:
    """Full 3-slot combat boot override: lifted muddy leather, deep charcoal lug rubber sole, muddy olive-brown laces."""
    m_l, nt, bsdf, _ = MV.new_mat("Mat_Mine_Boot_Leather", principled=True)
    vec = MV.obj_vec(nt, boot_root, (6.0, 6.0, 6.0))
    base_s, norm_s = _wire_pbr_core(nt, bsdf, _fetch_pbr("ambientcg", "Leather034D"), vec, box=True, tint=(0.24, 0.18, 0.14, 1.0), fallback_rgba=(0.068, 0.050, 0.038, 1.0), rough_range=(0.46, 0.66), metallic_val=0.0, norm_str=0.68)
    if base_s is not None: nt.links.new(base_s, bsdf.inputs["Base Color"])
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 380.0; nt.links.new(vec, vn.inputs["Vector"])
    MV.add_bump(nt, vn.outputs["Distance"], bsdf, 0.18, 0.00025, normal_in=norm_s)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.28), (("Specular Tint",), (0.14, 0.12, 0.10, 1.0)), (("Sheen Weight",), 0.04), (("Sheen Tint",), (0.06, 0.05, 0.04, 1.0))))
    m_s, nt_s, bs_s, _ = MV.new_mat("Mat_Mine_Boot_Sole", principled=True)
    ns_s = MV.noise(nt_s, MV.obj_vec(nt_s, boot_root, (18.0, 18.0, 18.0)), 32.0, detail=6.0, rough=0.68).outputs["Fac"]
    nt_s.links.new(MV.mix_n(nt_s, "RGBA", ns_s, (0.012, 0.011, 0.010, 1.0), (0.022, 0.020, 0.018, 1.0)), bs_s.inputs["Base Color"])
    MV.add_bump(nt_s, ns_s, bs_s, 0.24, 0.0004); MV.set_bsdf(bs_s, ((("Roughness",), 0.84), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14)))
    m_c, nt_c, bs_c, _ = MV.new_mat("Mat_Mine_Boot_Laces", principled=True)
    ns_c = MV.noise(nt_c, MV.obj_vec(nt_c, boot_root, (30.0, 30.0, 30.0)), 44.0, detail=6.0, rough=0.70).outputs["Fac"]
    nt_c.links.new(MV.mix_n(nt_c, "RGBA", ns_c, (0.042, 0.036, 0.020, 1.0), (0.078, 0.064, 0.036, 1.0)), bs_c.inputs["Base Color"])
    MV.add_bump(nt_c, ns_c, bs_c, 0.26, 0.0003); MV.set_bsdf(bs_c, ((("Roughness",), 0.88), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.10)))
    return {"boot_leather": m_l, "boot_sole": m_s, "boot_laces": m_c}


def _build_dummy_and_simple(dummy_root: Any, hero_root: Any) -> dict[str, bpy.types.Material]:
    m_y, nt, bsdf, _ = MV.new_mat("Mat_Mine_Dummy_Yellow", principled=True)
    vec = MV.obj_vec(nt, dummy_root, (4.0, 4.0, 4.0)); scuff = MV.noise(nt, vec, 14.0, detail=5.0, rough=0.60).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", scuff, (0.68, 0.44, 0.025, 1.0), (0.86, 0.62, 0.045, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, scuff, 0.20, 0.80, 0.36, 0.52), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.noise(nt, vec, 420.0, detail=6.0, rough=0.62).outputs["Fac"], bsdf, 0.14, 0.00035)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.38), (("Coat Weight", "Clearcoat"), 0.14), (("Coat Roughness",), 0.24)))
    m_b, _, bs_b, _ = MV.new_mat("Mat_Mine_Dummy_Black", principled=True)
    MV.set_bsdf(bs_b, ((("Base Color",), (0.010, 0.011, 0.010, 1.0)), (("Roughness",), 0.84), (("Metallic",), 0.02), (("Specular IOR Level", "Specular"), 0.10)))
    m_h, nt_h, bs_h, _ = MV.new_mat("Mat_Mine_Helmet_Ballistic", principled=True)
    vh = MV.obj_vec(nt_h, dummy_root, (5.5, 5.5, 5.5))
    bh_s, nh_s = _wire_pbr_core(nt_h, bs_h, _fetch_pbr("polyhaven", "green_metal_rust", ("ambientcg", "PaintedMetal006")), vh, box=True, tint=(0.14, 0.16, 0.09, 1.0), fallback_rgba=(0.048, 0.056, 0.032, 1.0), rough_range=(0.64, 0.80), metallic_val=0.04, norm_str=0.72)
    scuff_n = MV.map_range(nt_h, MV.noise(nt_h, vh, 24.0, detail=7.0, rough=0.72).outputs["Fac"], 0.56, 0.84, 0.0, 0.58, "SMOOTHSTEP")
    gh = nt_h.nodes.new("ShaderNodeNewGeometry"); edge_m = MV.math_n(nt_h, "MULTIPLY", MV.map_range(nt_h, gh.outputs["Pointiness"], 0.54, 0.62, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt_h, MV.noise(nt_h, vh, 85.0, detail=6.0, rough=0.66).outputs["Fac"], 0.22, 0.78, 0.18, 0.72), clamp=True)
    nt_h.links.new(MV.mix_n(nt_h, "RGBA", MV.math_n(nt_h, "MAXIMUM", scuff_n, edge_m, clamp=True), (0.048, 0.056, 0.032, 1.0), (0.14, 0.125, 0.092, 1.0), a_sock=bh_s), bs_h.inputs["Base Color"])
    MV.add_bump(nt_h, MV.noise(nt_h, vh, 420.0, detail=6.0, rough=0.68).outputs["Fac"], bs_h, 0.38, 0.00075, normal_in=nh_s)
    MV.set_bsdf(bs_h, ((("Specular IOR Level", "Specular"), 0.16), (("Coat Weight", "Clearcoat"), 0.0)))
    m_st, nt_st, bs_st, _ = MV.new_mat("Mat_Mine_Stencil_Brand", principled=True)
    MV.set_bsdf(bs_st, ((("Base Color",), (0.94, 0.76, 0.14, 1.0)), (("Metallic",), 0.06), (("Roughness",), 0.38), (("Emission Color", "Emission"), (0.96, 0.78, 0.16, 1.0)), (("Emission Strength",), 0.20)))
    MV.add_bump(nt_st, MV.noise(nt_st, MV.obj_vec(nt_st, hero_root), 540.0, detail=5.0, rough=0.58).outputs["Fac"], bs_st, 0.04, 0.00008)
    return {"dummy_yellow": m_y, "dummy_black": m_b, "helmet_ballistic": m_h, "stencil_brand": m_st}


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all Episode #07 PBR materials: weathered steel, wet mud clods, 2K burlap, weathered concrete, matte olive helmet & VFX."""
    roots = local_roots or {}
    hero, env = MV.pick_root(roots, "canister", "mine", "hero"), MV.pick_root(roots, "env", "hero")
    boot, dummy, tether = MV.pick_root(roots, "boot", "hero"), MV.pick_root(roots, "dummy", "hero"), MV.pick_root(roots, "tether", "canister", "hero")
    steel_int, brass = _build_steel_internal(hero), _build_brass_pin(hero)
    return {
        "soil_surface": _build_soil_surface(env), "soil_cut": _build_soil_cut(env), "soil_clod_dark": _build_wet_mud_clod(env),
        "mine_olive": _build_mine_olive(hero), "mine_cut": _build_mine_cut(hero), "brass_pin": brass, "steel_internal": steel_int,
        "steel_waffle": _build_steel_internal(hero, "Mat_Mine_Steel_Waffle", (0.20, 0.22, 0.25, 1.0), (0.26, 0.42)),
        "shrapnel_char": _build_steel_internal(hero, "Mat_Mine_Shrapnel_Char", (0.045, 0.050, 0.056, 1.0), (0.34, 0.48)),
        "gunmetal_liner": _build_steel_internal(hero, "Mat_Mine_Gunmetal_Liner", (0.048, 0.052, 0.058, 1.0), (0.50, 0.64)),
        "steel_wire": _build_steel_wire(tether), "comp_b_tnt": _build_comp_b_tnt(hero), "black_powder": _build_black_powder(env),
        "launch_cup_interior": _build_launch_cup_interior(env), "burlap": _build_burlap(env, uv_scale=1.15, weave_bump=True, blast_soot=True),
        "burlap_berm": _build_burlap(env, name="Mat_Mine_Sandbag_BurlapBerm", uv_scale=0.88, weave_bump=True, blast_soot=True),
        "concrete_weathered": _build_weathered_concrete(env), "soil_surface_sealed": _build_soil_surface_sealed(env),
        "trouser_cuff": _build_burlap(boot, "Mat_Mine_Trouser_Cuff", (0.06, 0.07, 0.048, 1.0), (0.20, 0.22, 0.16, 1.0), uv_scale=5.4, dirt_var=False, ao_min=0.26, sheen_w=0.14, weave_bump=False, use_uv=False),
        "prong_pulse": MV.make_pulse_mat(steel_int, "Mat_Pulse_Prong", "Pulse_Prong"),
        "pin_pulse": MV.make_pulse_mat(brass, "Mat_Pulse_Pin", "Pulse_Pin"),
        "striker_pulse": MV.make_pulse_mat(steel_int, "Mat_Pulse_Striker", "Pulse_Striker"),
        "detpin_pulse": MV.make_pulse_mat(brass, "Mat_Pulse_DetPin", "Pulse_DetPin"),
        **_build_boot_mats(boot), **_build_dummy_and_simple(dummy, hero), **MV.build_vfx_materials(roots),
    }
