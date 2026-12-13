"""chute_materials.py — Real 2K PBR & AgX Skydiving Rig/Canopy/Cessna/Aerial-Valley Materials for S2-26 (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import chute_mat_vfx as MV

RGBA = MV.RGBA
DARK_SPEC: RGBA = (0.18, 0.20, 0.22, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _new_pbr_base(name: str, maps: dict[str, Path], *, scale: float = 1.0, box: bool = True, norm_str: float = 0.55, tint: RGBA | None = None, coord_obj: Any = None) -> tuple[bpy.types.Material, Any, Any, Any]:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0: bpy.data.materials.remove(old)
    mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=norm_str, roughness_mult=1.0, tint_rgba=tint, coord_object=coord_obj)
    nt = mat.node_tree
    return mat, nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def _remap_roughness(nt: Any, bsdf: Any, rng: tuple[float, float], vec_sock: Any) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.14, 0.86, rng[0], rng[1]), inp)
    else:
        nt.links.new(MV.map_range(nt, MV.noise(nt, vec_sock, 95.0, detail=5.5).outputs["Fac"], 0.20, 0.80, rng[0], rng[1]), inp)


def _tint_desat_base(nt: Any, bsdf: Any, tint: RGBA, lo: float = 0.78, hi: float = 1.18) -> Any:
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs["Color"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value, mx.inputs[7].default_value = "RGBA", "MULTIPLY", 1.0, tint
        nt.links.new(MV.map_range(nt, bw.outputs["Val"], 0.14, 0.88, lo, hi), mx.inputs[6])
        col = mx.outputs[2]
    else:
        col = MV.mix_n(nt, "RGBA", 0.0, tint, tint)
    nt.links.new(col, inp)
    return col


def _add_ripstop_grid_bump(nt: Any, bsdf: Any, vec_sock: Any, grid_scale: float, strength: float) -> None:
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile = "BANDS", "X", "SIN"
    wy.wave_type, wy.bands_direction, wy.wave_profile = "BANDS", "Y", "SIN"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = float(grid_scale)
    wx.inputs["Distortion"].default_value = wy.inputs["Distortion"].default_value = 0.12
    nt.links.new(vec_sock, wx.inputs["Vector"]); nt.links.new(vec_sock, wy.inputs["Vector"])
    grid = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, wx.outputs["Fac"], 0.80, 0.98, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, wy.outputs["Fac"], 0.80, 0.98, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, grid, bsdf, strength=strength, distance=0.00055, normal_in=prev_n)


def _build_ripstop_nylon(
    name: str, maps: dict[str, Path], tint: RGBA, *, scale: float, grid_scale: float = 42.0,
    translucency: float = 0.20, sss_weight: float = 0.0, rough_rng: tuple[float, float] = (0.72, 0.86),
    pulse_val_name: str | None = None, coord_obj: Any = None, crease_bump: float = 0.0,
) -> bpy.types.Material:
    """Zero-porosity ripstop nylon canopy/slider/jumpsuit with micro-grid bump, SSS & sunlit translucency."""
    mat, nt, bsdf, out = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=0.46, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    col = _tint_desat_base(nt, bsdf, tint, 0.82, 1.15)
    _remap_roughness(nt, bsdf, rough_rng, vec)
    sheen_tint = (tint[0] * 0.25, tint[1] * 0.25, tint[2] * 0.25, 1.0)
    spec_lvl = 0.14 if translucency <= 1e-3 else 0.22
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec_lvl), (("Sheen Weight",), 0.42), (("Sheen Roughness",), 0.54), (("Sheen Tint",), sheen_tint), (("Subsurface Weight",), float(sss_weight)), (("Subsurface Scale",), 0.035), (("Coat Weight",), 0.0)))
    _add_ripstop_grid_bump(nt, bsdf, vec, grid_scale=grid_scale, strength=0.46 if pulse_val_name else 0.28)
    if crease_bump > 1e-3:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, MV.noise(nt, vec, 12.0, detail=5.0, rough=0.62, dist=0.65).outputs["Fac"], bsdf, strength=crease_bump, distance=0.0022, normal_in=prev_n)
    if pulse_val_name:
        bsdf.inputs["Emission Color"].default_value = MV.SLIDER_AMBER_GOLD
        glow_w = MV.math_n(nt, "ADD", v0=0.42, s1=MV.math_n(nt, "MULTIPLY", MV.facing_rim(nt, 0.38, 1.5), v1=0.58), clamp=True)
        nt.links.new(MV.math_n(nt, "MULTIPLY", glow_w, MV.val_node(nt, pulse_val_name, 0.0)), bsdf.inputs["Emission Strength"])
    if translucency > 1e-3:
        tr_bsdf, mx_t, ms = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMixShader")
        mx_t.data_type, mx_t.blend_type, mx_t.inputs[0].default_value = "RGBA", "MULTIPLY", 0.52
        mx_t.inputs[7].default_value = (min(1.0, tint[0] * 1.48 + 0.06), min(1.0, tint[1] * 1.44 + 0.05), min(1.0, tint[2] * 1.38 + 0.04), 1.0)
        nt.links.new(col, mx_t.inputs[6])
        nt.links.new(mx_t.outputs[2], tr_bsdf.inputs["Color"])
        if bsdf.inputs["Normal"].is_linked:
            nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, tr_bsdf.inputs["Normal"])
        ms.inputs["Fac"].default_value = float(translucency)
        nt.links.new(bsdf.outputs["BSDF"], ms.inputs[1])
        nt.links.new(tr_bsdf.outputs["BSDF"], ms.inputs[2])
        nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_textile_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, *, scale: float,
    rough_rng: tuple[float, float] = (0.72, 0.90), sheen: float = 0.38,
    norm_str: float = 0.62, shock_val_name: str | None = None, coord_obj: Any = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    _tint_desat_base(nt, bsdf, tint, 0.72, 1.18)
    _remap_roughness(nt, bsdf, rough_rng, MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)))
    sheen_tint = (tint[0] * 0.25, tint[1] * 0.25, tint[2] * 0.25, 1.0)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.62), (("Sheen Tint",), sheen_tint), (("Coat Weight",), 0.0)))
    if shock_val_name:
        bsdf.inputs["Emission Color"].default_value = MV.SHOCK_GOLD_CORE
        nt.links.new(MV.val_node(nt, shock_val_name, 0.0), bsdf.inputs["Emission Strength"])
    return mat


def _build_metal_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, edge_rgba: RGBA, *,
    scale: float, met: float, rough_rng: tuple[float, float], aniso: float = 0.45,
    norm_str: float = 0.42, edge_wear: float = 0.24, coord_obj: Any = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    col = _tint_desat_base(nt, bsdf, tint, 0.74, 1.22)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.03
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (tint[0] * 0.44, tint[1] * 0.44, tint[2] * 0.44, 1.0), tint, b_sock=col)
    if edge_wear > 1e-3:
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.55, 0.63, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, MV.noise(nt, vec, 160.0, detail=5.5, rough=0.60).outputs["Fac"], 0.30, 0.84, 0.10, edge_wear), clamp=True)
        col = MV.mix_n(nt, "RGBA", wear, tint, edge_rgba, a_sock=col)
    nt.links.new(col, bsdf.inputs["Base Color"])
    if bsdf.inputs["Metallic"].is_linked:
        nt.links.remove(bsdf.inputs["Metallic"].links[0])
    bsdf.inputs["Metallic"].default_value = float(met)
    _remap_roughness(nt, bsdf, rough_rng, vec)
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.56), (("Specular Tint",), DARK_SPEC), (("Coat Weight",), 0.0)))
    return mat


def _build_clear_visor(name: str, tint: RGBA, *, ior: float = 1.49, refl_max: float = 0.20) -> bpy.types.Material:
    """Crystal-clear polycarbonate visor/goggles or dark tinted aviation cockpit glass."""
    mat, nt, out = MV.new_mat(name)
    tr, gl, fr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeFresnel")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value = tint, (0.92, 0.96, 1.0, 1.0), 0.022, float(ior)
    ms_vis, lp, ms_lp = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fr.outputs["Fac"], 0.0, 1.0, 0.04, refl_max, "SMOOTHSTEP"), ms_vis.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms_vis.inputs[1])
    nt.links.new(gl.outputs["BSDF"], ms_vis.inputs[2])
    nt.links.new(MV.math_n(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"], clamp=True), ms_lp.inputs["Fac"])
    nt.links.new(ms_vis.outputs["Shader"], ms_lp.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms_lp.inputs[2])
    nt.links.new(ms_lp.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_cessna_livery() -> bpy.types.Material:
    """Photoreal Cessna 172 aviation enamel (glossy white + navy/orange fuselage racing stripe + aluminum cowling/gear)."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Plane_Cessna172_Livery", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ax = MV.math_n(nt, "ABSOLUTE", sep.outputs["X"])
    fus = MV.map_range(nt, ax, 0.95, 1.35, 1.0, 0.0, "SMOOTHSTEP")
    navy_band = MV.math_n(nt, "MULTIPLY", fus, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], -0.10, -0.06, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], 0.08, 0.12, 1.0, 0.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    tail_navy = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Y"], 2.35, 2.70, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], 0.30, 0.55, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    navy_m = MV.math_n(nt, "MAXIMUM", navy_band, tail_navy, clamp=True)
    org_band = MV.math_n(nt, "MULTIPLY", fus, MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], -0.20, -0.16, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], -0.09, -0.06, 1.0, 0.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    wing_org = MV.map_range(nt, ax, 4.55, 4.85, 0.0, 1.0, "SMOOTHSTEP")
    org_m = MV.math_n(nt, "MAXIMUM", org_band, wing_org, clamp=True)
    alu_m = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, sep.outputs["Y"], -2.85, -2.55, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], -0.68, -0.52, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    c1 = MV.mix_n(nt, "RGBA", navy_m, (0.91, 0.92, 0.91, 1.0), (0.025, 0.065, 0.185, 1.0))
    c2 = MV.mix_n(nt, "RGBA", org_m, None, (0.85, 0.21, 0.022, 1.0), a_sock=c1)
    c3 = MV.mix_n(nt, "RGBA", alu_m, None, (0.68, 0.71, 0.75, 1.0), a_sock=c2)
    nt.links.new(c3, bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.04, 0.92), bsdf.inputs["Metallic"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.14, 0.24), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.85, 0.05), bsdf.inputs["Coat Weight"])
    MV.set_bsdf(bsdf, ((("Coat Roughness",), 0.06), (("Specular IOR Level", "Specular"), 0.55)))
    # Subtle riveted aviation skin panel lines
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 2.2
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 2.0
    nt.links.new(tc.outputs["Object"], wx.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])
    seam = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, wx.outputs["Fac"], 0.94, 0.99, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, wy.outputs["Fac"], 0.94, 0.99, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    MV.add_bump(nt, seam, bsdf, strength=0.14, distance=0.002)
    return mat


def _load_tex_node(nt: Any, maps: dict[str, Path], key: str, vec_sock: Any, colorspace: str = "sRGB") -> Any | None:
    p = maps.get(key)
    if not p or not Path(p).is_file():
        return None
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(p), check_existing=True)
    if hasattr(img, "colorspace_settings"):
        img.colorspace_settings.name = colorspace
    tex.image, tex.projection, tex.projection_blend = img, "BOX", 0.25
    nt.links.new(vec_sock, tex.inputs["Vector"])
    return tex.outputs["Color"]


def _build_aerial_valley_terrain(
    m_rocks: dict[str, Path], m_forest: dict[str, Path], m_grass: dict[str, Path], env_root: Any,
) -> bpy.types.Material:
    """High-res aerial patchwork farmland valley (emerald crops, golden wheat, dark woods, winding river & Rayleigh haze)."""
    mat, nt, bsdf, out = MV.new_mat("Mat_Env_AerialValley", principled=True)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    if env_root is not None:
        tc.object = env_root
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    vec_p = MV.obj_vec(nt, env_root, (0.0042, 0.0032, 0.0042))
    c_rock = _load_tex_node(nt, m_rocks, "albedo", MV.obj_vec(nt, env_root, (0.0055, 0.0055, 0.0055)))
    c_forest = _load_tex_node(nt, m_forest, "albedo", MV.obj_vec(nt, env_root, (0.018, 0.018, 0.018)))
    c_grass = _load_tex_node(nt, m_grass, "albedo", MV.obj_vec(nt, env_root, (0.0065, 0.0065, 0.0065)))

    # Patchwork agricultural parcels (Voronoi F1 Color on terrain ONLY — NOT fire/plasma!) + organic woodland blobs
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = "F1", 1.35, 0.34
    nt.links.new(vec_p, vor.inputs["Vector"])
    sep_v = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep_v.inputs["Color"])
    wood_m = MV.map_range(nt, MV.domain_warped_noise(nt, tc.outputs["Object"], 0.0009, 180.0, 0.0022, detail=5.5, rough=0.62, dist=0.55), 0.48, 0.68, 0.0, 0.92, "SMOOTHSTEP")

    emerald = MV.mix_n(nt, "RGBA", 0.38, (0.085, 0.220, 0.048, 1.0), (0.085, 0.220, 0.048, 1.0), a_sock=c_grass) if c_grass else (0.085, 0.220, 0.048, 1.0)
    wheat = MV.mix_n(nt, "RGBA", 0.36, (0.420, 0.330, 0.118, 1.0), (0.420, 0.330, 0.118, 1.0), a_sock=c_rock) if c_rock else (0.420, 0.330, 0.118, 1.0)
    loam = (0.240, 0.175, 0.105, 1.0)
    forest = MV.mix_n(nt, "RGBA", 0.42, (0.036, 0.095, 0.032, 1.0), (0.036, 0.095, 0.032, 1.0), a_sock=c_forest) if c_forest else (0.036, 0.095, 0.032, 1.0)
    p1 = MV.mix_n(nt, "RGBA", MV.map_range(nt, sep_v.outputs["Red"], 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP"), emerald if isinstance(emerald, tuple) else None, wheat if isinstance(wheat, tuple) else None, a_sock=None if isinstance(emerald, tuple) else emerald, b_sock=None if isinstance(wheat, tuple) else wheat)
    p2 = MV.mix_n(nt, "RGBA", MV.map_range(nt, sep_v.outputs["Green"], 0.62, 0.88, 0.0, 0.78, "SMOOTHSTEP"), None, loam, a_sock=p1)
    p3 = MV.mix_n(nt, "RGBA", wood_m, None, forest if isinstance(forest, tuple) else None, a_sock=p2, b_sock=None if isinstance(forest, tuple) else forest)

    # Winding high-altitude river ribbon (reflects sky slightly) + subtle country roads
    riv_w = MV.math_n(nt, "ADD", sep.outputs["X"], s1=MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], v1=0.0032)), v1=210.0))
    riv_m = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", riv_w, v1=145.0)), 18.0, 42.0, 1.0, 0.0, "SMOOTHSTEP")
    road_w = MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["X"], v1=-185.0))
    road_m = MV.map_range(nt, road_w, 5.0, 12.0, 0.65, 0.0, "SMOOTHSTEP")
    v_riv = MV.mix_n(nt, "RGBA", riv_m, None, (0.048, 0.118, 0.185, 1.0), a_sock=p3)
    valley_col = MV.mix_n(nt, "RGBA", road_m, None, (0.46, 0.44, 0.39, 1.0), a_sock=v_riv)

    # Broad seamless Rayleigh blue-haze horizon fade (950m -> 4200m, alpha dissolves 4100m -> 5300m)
    dist_r = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    haze = MV.map_range(nt, dist_r, 950.0, 4200.0, 0.0, 0.96, "SMOOTHSTEP")
    sky_haze: RGBA = (0.64, 0.80, 0.97, 1.0)
    nt.links.new(MV.mix_n(nt, "RGBA", haze, None, sky_haze, a_sock=valley_col), bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = sky_haze
    nt.links.new(MV.math_n(nt, "MULTIPLY", haze, v1=0.68), bsdf.inputs["Emission Strength"])
    nt.links.new(MV.mix_n(nt, "FLOAT", riv_m, 0.92, 0.24), bsdf.inputs["Roughness"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14), (("Coat Weight",), 0.0)))
    MV.add_bump(nt, MV.noise(nt, tc.outputs["Object"], 0.016, detail=7.0, rough=0.66).outputs["Fac"], bsdf, strength=0.34, distance=1.6)
    MV.mix_transparent(nt, MV.map_range(nt, dist_r, 4100.0, 5350.0, 1.0, 0.0, "SMOOTHSTEP"), bsdf.outputs["BSDF"], out)
    return mat


def _build_altimeter_dial() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Gear_AltimeterDial", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.032, 0.038, 0.044, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.28), (("Coat Weight",), 0.65), (("Coat Roughness",), 0.08)))
    return mat


def _build_warm_agx_skin(coord_obj: Any = None) -> bpy.types.Material:
    """AgX-calibrated warm human skin with Random Walk SSS & subtle micro-pore bump."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Skydiver_Skin", principled=True)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    pores = MV.noise(nt, vec, 280.0, detail=6.0, rough=0.65).outputs["Fac"]
    tone = MV.mix_n(nt, "RGBA", MV.map_range(nt, MV.noise(nt, vec, 18.0, detail=4.0).outputs["Fac"], 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.28, 0.19, 1.0), (0.58, 0.36, 0.25, 1.0))
    nt.links.new(tone, bsdf.inputs["Base Color"])
    if hasattr(bsdf, "subsurface_method"):
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.42), (("Subsurface Weight",), 0.28), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), (1.0, 0.35, 0.20)), (("Coat Weight",), 0.0)))
    MV.add_bump(nt, pores, bsdf, strength=0.06, distance=0.0003)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 2K PBR parachute rig, canopy, skydiver gear, Cessna 172 livery, aerial valley & AgX VFX shaders."""
    chute_r = MV.pick_root(local_roots, "canopy", "chute", "hero")
    slider_r = MV.pick_root(local_roots, "slider", "canopy", "hero")
    pack_r = MV.pick_root(local_roots, "pack", "skydiver", "hero")
    diver_r = MV.pick_root(local_roots, "skydiver", "pack", "hero")
    env_r = MV.pick_root(local_roots, "env", "terrain", "hero")

    m_rip7 = _fetch_pbr("polyhaven", "fabric_pattern_07", fallback=("ambientcg", "Fabric004"))
    m_rip5 = _fetch_pbr("polyhaven", "fabric_pattern_05", fallback=("ambientcg", "Fabric004"))
    m_fab4 = _fetch_pbr("ambientcg", "Fabric004", fallback=("polyhaven", "fabric_pattern_05"))
    m_fab31 = _fetch_pbr("ambientcg", "Fabric031", fallback=("polyhaven", "fabric_pattern_05"))
    m_fab18 = _fetch_pbr("ambientcg", "Fabric018", fallback=("polyhaven", "denim_fabric_06"))
    m_cord = _fetch_pbr("polyhaven", "denim_fabric_06", fallback=("ambientcg", "Fabric018"))
    m_rope1 = _fetch_pbr("ambientcg", "Rope001", fallback=("ambientcg", "Rope002"))
    m_rope2 = _fetch_pbr("ambientcg", "Rope002", fallback=("ambientcg", "Rope001"))
    m_st38 = _fetch_pbr("ambientcg", "Metal038", fallback=("ambientcg", "Metal049A"))
    m_st49 = _fetch_pbr("ambientcg", "Metal049A", fallback=("ambientcg", "Metal038"))
    m_m009 = _fetch_pbr("ambientcg", "Metal009", fallback=("ambientcg", "Metal038"))
    m_plas, m_rub, m_lth = _fetch_pbr("ambientcg", "Plastic012A"), _fetch_pbr("ambientcg", "Rubber004"), _fetch_pbr("ambientcg", "Leather034D")
    m_arock = _fetch_pbr("polyhaven", "aerial_rocks_04")
    m_forest = _fetch_pbr("polyhaven", "forest_floor", fallback=("polyhaven", "aerial_grass_rock"))
    m_agras = _fetch_pbr("polyhaven", "aerial_grass_rock", fallback=("polyhaven", "aerial_rocks_04"))

    mats: dict[str, bpy.types.Material] = {
        "canopy_nylon_orange": _build_ripstop_nylon("Mat_Canopy_Nylon_Orange", m_rip7, (0.84, 0.20, 0.018, 1.0), scale=2.2, grid_scale=42.0, translucency=0.32, sss_weight=0.22, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_nylon_charcoal": _build_ripstop_nylon("Mat_Canopy_Nylon_Charcoal", m_rip7, (0.072, 0.082, 0.098, 1.0), scale=2.2, grid_scale=42.0, translucency=0.18, sss_weight=0.14, coord_obj=chute_r),
        "canopy_nylon_navy": _build_ripstop_nylon("Mat_Canopy_Nylon_Navy", m_rip7, (0.028, 0.068, 0.185, 1.0), scale=2.2, grid_scale=42.0, translucency=0.24, sss_weight=0.20, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_nylon_white": _build_ripstop_nylon("Mat_Canopy_Nylon_White", m_rip7, (0.86, 0.88, 0.90, 1.0), scale=2.2, grid_scale=42.0, translucency=0.34, sss_weight=0.22, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_rib_fabric": _build_ripstop_nylon("Mat_Canopy_Rib_Fabric", m_rip5, (0.24, 0.26, 0.30, 1.0), scale=2.8, grid_scale=48.0, translucency=0.26, sss_weight=0.22, coord_obj=chute_r),
        "canopy_intake_dark": _build_ripstop_nylon("Mat_Canopy_Intake_Interior", m_rip5, (0.095, 0.088, 0.098, 1.0), scale=3.2, grid_scale=48.0, translucency=0.24, sss_weight=0.20, rough_rng=(0.82, 0.94), coord_obj=chute_r),
        "slider_ripstop_cloth": _build_ripstop_nylon("Mat_Slider_RipstopCloth", m_fab4, (0.88, 0.66, 0.075, 1.0), scale=7.8, grid_scale=135.0, translucency=0.16, sss_weight=0.16, rough_rng=(0.72, 0.84), pulse_val_name="Slider_Rim_Pulse", coord_obj=slider_r, crease_bump=0.18),
        "slider_webbing_dark": _build_textile_pbr("Mat_Slider_WebbingDark", m_fab18, (0.036, 0.040, 0.050, 1.0), scale=12.0, rough_rng=(0.72, 0.86), sheen=0.30, norm_str=0.82, coord_obj=slider_r),
        "steering_toggle_yellow": _build_textile_pbr("Mat_SteeringToggle_Yellow", m_fab18, (0.98, 0.64, 0.025, 1.0), scale=9.0, rough_rng=(0.60, 0.78), sheen=0.35, norm_str=0.65, coord_obj=diver_r),
        "pilot_chute_nylon": _build_ripstop_nylon("Mat_PilotChute_Nylon", m_rip5, (0.86, 0.21, 0.018, 1.0), scale=4.8, grid_scale=76.0, translucency=0.26, sss_weight=0.20, coord_obj=chute_r, crease_bump=0.28),
        "deployment_bag": _build_textile_pbr("Mat_Deployment_Bag", m_fab31, (0.055, 0.064, 0.078, 1.0), scale=5.4, rough_rng=(0.76, 0.92), sheen=0.36, norm_str=0.72, coord_obj=chute_r),
        "suspension_lines": _build_textile_pbr("Mat_Suspension_Lines", m_rope1, (0.78, 0.79, 0.76, 1.0), scale=14.0, rough_rng=(0.62, 0.78), sheen=0.30, norm_str=0.72, shock_val_name="Line_Shock_Glow", coord_obj=slider_r),
        "bridle_webbing": _build_textile_pbr("Mat_Bridle_Webbing", m_rope2, (0.72, 0.73, 0.70, 1.0), scale=10.0, rough_rng=(0.68, 0.84), sheen=0.32, norm_str=0.68, coord_obj=chute_r),
        "container_cordura_navy": _build_textile_pbr("Mat_Container_Cordura_Navy", m_cord, (0.032, 0.058, 0.130, 1.0), scale=5.4, rough_rng=(0.78, 0.92), sheen=0.40, norm_str=0.70, coord_obj=pack_r),
        "container_cordura_orange": _build_textile_pbr("Mat_Container_Cordura_Orange", m_cord, (0.82, 0.22, 0.024, 1.0), scale=5.2, rough_rng=(0.74, 0.88), sheen=0.36, norm_str=0.65, coord_obj=pack_r),
        "harness_webbing": _build_textile_pbr("Mat_Harness_Webbing", m_fab18, (0.052, 0.056, 0.066, 1.0), scale=7.5, rough_rng=(0.74, 0.88), sheen=0.34, norm_str=0.72, shock_val_name="Riser_Shock_Glow", coord_obj=pack_r),
        "harness_pad_leather": _build_textile_pbr("Mat_Harness_Leather", m_lth, (0.048, 0.046, 0.044, 1.0), scale=5.0, rough_rng=(0.48, 0.68), sheen=0.18, norm_str=0.58, coord_obj=diver_r),
        "grommet_stainless": _build_metal_pbr("Mat_Grommet_Stainless", m_st38, (0.76, 0.79, 0.84, 1.0), (0.96, 0.97, 0.99, 1.0), scale=6.0, met=0.98, rough_rng=(0.10, 0.22), aniso=0.58, norm_str=0.30, edge_wear=0.25, coord_obj=slider_r),
        "hardware_3ring_steel": _build_metal_pbr("Mat_Hardware_3RingSteel", m_st49, (0.64, 0.67, 0.71, 1.0), (0.88, 0.90, 0.93, 1.0), scale=4.8, met=0.95, rough_rng=(0.18, 0.34), aniso=0.42, norm_str=0.40, edge_wear=0.26, coord_obj=pack_r),
        "ripcord_anodized_alu": _build_metal_pbr("Mat_Ripcord_AnodizedAlu", m_m009, (0.78, 0.14, 0.045, 1.0), (0.86, 0.88, 0.90, 1.0), scale=5.5, met=0.88, rough_rng=(0.24, 0.40), aniso=0.36, norm_str=0.36, edge_wear=0.30, coord_obj=pack_r),
        "ripcord_cable_steel": _build_metal_pbr("Mat_Ripcord_CableSteel", m_st38, (0.58, 0.61, 0.65, 1.0), (0.86, 0.88, 0.90, 1.0), scale=12.0, met=0.94, rough_rng=(0.20, 0.36), aniso=0.48, norm_str=0.44, coord_obj=pack_r),
        "buckle_anodized_dark": _build_metal_pbr("Mat_Buckle_AnodizedDark", m_m009, (0.08, 0.09, 0.105, 1.0), (0.48, 0.50, 0.54, 1.0), scale=5.0, met=0.84, rough_rng=(0.28, 0.46), aniso=0.28, norm_str=0.38, coord_obj=pack_r),
        "jumpsuit_navy": _build_ripstop_nylon("Mat_Skydiver_JumpsuitNavy", m_rip7, (0.024, 0.048, 0.118, 1.0), scale=7.2, grid_scale=88.0, translucency=0.0, rough_rng=(0.76, 0.88), coord_obj=diver_r, crease_bump=0.22),
        "jumpsuit_orange_stripe": _build_ripstop_nylon("Mat_Skydiver_JumpsuitTrim", m_rip7, (0.036, 0.044, 0.062, 1.0), scale=7.2, grid_scale=88.0, translucency=0.0, rough_rng=(0.78, 0.90), coord_obj=diver_r, crease_bump=0.20),
        "skydiver_skin": _build_warm_agx_skin(diver_r),
        "helmet_shell_matte": _build_textile_pbr("Mat_Skydiver_HelmetShell", m_plas, (0.048, 0.062, 0.102, 1.0), scale=3.6, rough_rng=(0.30, 0.44), sheen=0.05, norm_str=0.24, coord_obj=diver_r),
        "helmet_visor_clear": _build_clear_visor("Mat_Skydiver_VisorClear", (0.64, 0.72, 0.82, 1.0), ior=1.49, refl_max=0.30),
        "goggles_lens_clear": _build_clear_visor("Mat_Skydiver_GogglesClear", (0.68, 0.76, 0.84, 1.0), ior=1.50, refl_max=0.28),
        "rubber_gasket": _build_textile_pbr("Mat_Gear_RubberGasket", m_rub, (0.032, 0.035, 0.040, 1.0), scale=6.0, rough_rng=(0.68, 0.86), sheen=0.06, norm_str=0.45, coord_obj=diver_r),
        "boots_leather": _build_textile_pbr("Mat_Skydiver_BootsLeather", m_lth, (0.044, 0.040, 0.038, 1.0), scale=4.5, rough_rng=(0.46, 0.66), sheen=0.16, norm_str=0.60, coord_obj=diver_r),
        "altimeter_case": _build_metal_pbr("Mat_Gear_AltimeterCase", m_m009, (0.085, 0.092, 0.105, 1.0), (0.52, 0.54, 0.58, 1.0), scale=8.0, met=0.86, rough_rng=(0.26, 0.42), aniso=0.25, coord_obj=diver_r),
        "altimeter_dial": _build_altimeter_dial(),
        "aircraft_fuselage_white": _build_cessna_livery(),
        "aircraft_stripe_navy": _build_textile_pbr("Mat_Plane_StripeNavy", m_plas, (0.028, 0.068, 0.185, 1.0), scale=1.4, rough_rng=(0.14, 0.24), sheen=0.02, norm_str=0.14, coord_obj=env_r),
        "aircraft_stripe_orange": _build_textile_pbr("Mat_Plane_StripeOrange", m_plas, (0.84, 0.20, 0.018, 1.0), scale=1.4, rough_rng=(0.14, 0.24), sheen=0.02, norm_str=0.14, coord_obj=env_r),
        "aircraft_metal_prop": _build_metal_pbr("Mat_Plane_MetalProp", m_st38, (0.72, 0.75, 0.78, 1.0), (0.92, 0.94, 0.96, 1.0), scale=2.2, met=0.95, rough_rng=(0.14, 0.26), aniso=0.52, coord_obj=env_r),
        "aircraft_cockpit_glass": _build_clear_visor("Mat_Plane_CockpitGlass", (0.14, 0.20, 0.28, 1.0), ior=1.52, refl_max=0.68),
        "farmland_patchwork": _build_aerial_valley_terrain(m_arock, m_forest, m_agras, env_r),
    }
    mats.update(MV.build_vfx_materials(local_roots))
    mats["pilot_chute_mesh"] = mats["pilot_chute_open_mesh"]
    mats["brand_stencil_text"] = mats["stencil_brand_patch"]
    mats["brand_patch_backing"] = mats["stencil_patch_backing"]
    return mats


build_all_materials = build_materials
