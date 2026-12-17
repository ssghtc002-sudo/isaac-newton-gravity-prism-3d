"""chute_materials.py — Real 2K PBR & AgX Skydiving Rig, Vibrant Backlit Canopy, Cessna 172 & Dropzone Materials (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
import cc0_assets as cc0
import chute_mat_env as ME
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


def _remap_roughness(nt: Any, bsdf: Any, rng: tuple[float, float], vec_sock: Any) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket
        nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.14, 0.86, rng[0], rng[1]), inp)
    else:
        nt.links.new(MV.map_range(nt, MV.noise(nt, vec_sock, 95.0, detail=5.5).outputs["Fac"], 0.20, 0.80, rng[0], rng[1]), inp)


def _build_ripstop_nylon(
    name: str, maps: dict[str, Path], tint: RGBA, *, scale: float, grid_scale: float = 48.0,
    translucency: float = 0.26, sss_weight: float = 0.0, rough_rng: tuple[float, float] = (0.58, 0.76),
    pulse_val_name: str | None = None, coord_obj: Any = None, crease_bump: float = 0.0,
) -> bpy.types.Material:
    """Zero-porosity ripstop nylon slider/jumpsuit with crisp micro-grid bump, wind-ripple creases & sunlit translucency."""
    mat, nt, bsdf, out = ME._new_pbr_base(name, maps, scale=scale, box=True, norm_str=0.46, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    col = ME._tint_desat_base(nt, bsdf, tint, 0.82, 1.15)
    _remap_roughness(nt, bsdf, rough_rng, vec)
    sheen_tint = (tint[0] * 0.28, tint[1] * 0.28, tint[2] * 0.28, 1.0)
    spec_lvl = 0.20 if translucency <= 1e-3 else 0.28
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec_lvl),
        (("Sheen Weight",), 0.38), (("Sheen Roughness",), 0.48), (("Sheen Tint",), sheen_tint),
        (("Subsurface Weight",), float(sss_weight)), (("Subsurface Scale",), 0.035), (("Coat Weight",), 0.0),
    ))
    ME._add_ripstop_grid_bump(nt, bsdf, vec, grid_scale=grid_scale, strength=0.48 if pulse_val_name else 0.30)
    if crease_bump > 1e-3:
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, MV.noise(nt, vec, 14.0, detail=5.5, rough=0.62, dist=0.72).outputs["Fac"], bsdf, strength=crease_bump, distance=0.0028, normal_in=prev_n)
    if pulse_val_name:
        rim_s = MV.facing_rim(nt, 0.36, 1.45)
        nt.links.new(MV.mix_n(nt, "RGBA", rim_s, MV.SLIDER_AMBER_GOLD, (0.08, 0.86, 1.00, 1.0)), bsdf.inputs["Emission Color"])
        glow_w = MV.math_n(nt, "ADD", v0=0.34, s1=MV.math_n(nt, "MULTIPLY", rim_s, v1=0.66), clamp=True)
        nt.links.new(MV.math_n(nt, "MULTIPLY", glow_w, MV.val_node(nt, pulse_val_name, 0.0)), bsdf.inputs["Emission Strength"])
    if translucency > 1e-3:
        tr_bsdf, mx_t, ms = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMixShader")
        mx_t.data_type, mx_t.blend_type, mx_t.inputs[0].default_value = "RGBA", "MULTIPLY", 0.56
        mx_t.inputs[7].default_value = (min(1.0, tint[0] * 1.45 + 0.06), min(1.0, tint[1] * 1.38 + 0.04), min(1.0, tint[2] * 1.25 + 0.02), 1.0)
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
    herringbone: bool = False, coat: float = 0.0, coat_rough: float = 0.20,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = ME._new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    ME._tint_desat_base(nt, bsdf, tint, 0.72, 1.18)
    _remap_roughness(nt, bsdf, rough_rng, vec)
    sheen_tint = (tint[0] * 0.25, tint[1] * 0.25, tint[2] * 0.25, 1.0)
    MV.set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.26),
        (("Sheen Weight",), sheen), (("Sheen Roughness",), 0.60), (("Sheen Tint",), sheen_tint),
        (("Coat Weight",), float(coat)), (("Coat Roughness",), float(coat_rough)),
    ))
    if herringbone:
        tc_o = nt.nodes.new("ShaderNodeTexCoord")
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "DIAGONAL", "SAW"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 95.0, 0.35
        nt.links.new(tc_o.outputs["Object"], wv.inputs["Vector"])
        prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
        MV.add_bump(nt, wv.outputs["Fac"], bsdf, strength=0.38, distance=0.0005, normal_in=prev_n)
    if shock_val_name:
        sw = MV.map_range(nt, MV.wave_node(nt, vec, "BANDS", "Z", "SIN", 6.5, 0.75, f"{shock_val_name}_Phase"), 0.14, 0.92, 0.42, 1.0, "SMOOTHSTEP")
        sp = MV.math_n(nt, "MULTIPLY", sw, MV.math_n(nt, "ADD", v0=0.55, s1=MV.math_n(nt, "MULTIPLY", MV.facing_rim(nt, 0.36, 1.4), v1=0.45), clamp=True), clamp=True)
        nt.links.new(MV.mix_n(nt, "RGBA", sp, (1.00, 0.055, 0.006, 1.0), (1.00, 0.38, 0.014, 1.0)), bsdf.inputs["Emission Color"])
        nt.links.new(MV.math_n(nt, "MULTIPLY", sp, MV.val_node(nt, shock_val_name, 0.0)), bsdf.inputs["Emission Strength"])
    return mat


def _build_metal_pbr(
    name: str, maps: dict[str, Path], tint: RGBA, edge_rgba: RGBA, *,
    scale: float, met: float, rough_rng: tuple[float, float], aniso: float = 0.45,
    norm_str: float = 0.42, edge_wear: float = 0.24, coord_obj: Any = None,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = ME._new_pbr_base(name, maps, scale=scale, box=True, norm_str=norm_str, coord_obj=coord_obj)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    col = ME._tint_desat_base(nt, bsdf, tint, 0.74, 1.22)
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
    MV.set_bsdf(bsdf, ((("Anisotropic",), aniso), (("Specular IOR Level", "Specular"), 0.58), (("Specular Tint",), DARK_SPEC), (("Coat Weight",), 0.0)))
    return mat


def _build_clear_visor(
    name: str, tint: RGBA, *, ior: float = 1.50, refl_min: float = 0.08, refl_max: float = 0.45,
    gloss_col: RGBA = (0.86, 0.94, 1.0, 1.0), rough: float = 0.025,
) -> bpy.types.Material:
    """TIR-proof reflective tinted visor/goggles/cockpit glass with crisp sky speculars & shadow-ray pass-through."""
    mat, nt, out = MV.new_mat(name)
    tr, gl, fr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeFresnel")
    tr.inputs["Color"].default_value, gl.inputs["Color"].default_value = tint, gloss_col
    gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value = float(rough), float(ior)
    ms_vis, lp, ms_lp = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fr.outputs["Fac"], 0.0, 1.0, refl_min, refl_max, "SMOOTHSTEP"), ms_vis.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms_vis.inputs[1])
    nt.links.new(gl.outputs["BSDF"], ms_vis.inputs[2])
    nt.links.new(MV.math_n(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"], clamp=True), ms_lp.inputs["Fac"])
    nt.links.new(ms_vis.outputs["Shader"], ms_lp.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms_lp.inputs[2])
    nt.links.new(ms_lp.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_cessna_livery() -> bpy.types.Material:
    """Glossy Cessna 172 white/navy/orange livery with crisp panel seams & aluminum rivet dot bump."""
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
    c1 = MV.mix_n(nt, "RGBA", navy_m, (0.93, 0.94, 0.93, 1.0), (0.020, 0.058, 0.185, 1.0))
    c2 = MV.mix_n(nt, "RGBA", org_m, None, (0.90, 0.20, 0.015, 1.0), a_sock=c1)
    c3 = MV.mix_n(nt, "RGBA", alu_m, None, (0.72, 0.75, 0.80, 1.0), a_sock=c2)
    nt.links.new(c3, bsdf.inputs["Base Color"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.08, 0.94), bsdf.inputs["Metallic"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.12, 0.20), bsdf.inputs["Roughness"])
    nt.links.new(MV.mix_n(nt, "FLOAT", alu_m, 0.92, 0.10), bsdf.inputs["Coat Weight"])
    MV.set_bsdf(bsdf, ((("Coat Roughness",), 0.04), (("Specular IOR Level", "Specular"), 0.62)))
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 2.6
    wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Y", 2.4
    nt.links.new(tc.outputs["Object"], wx.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])
    seam = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, wx.outputs["Fac"], 0.93, 0.99, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, wy.outputs["Fac"], 0.93, 0.99, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    # Fine flush aircraft aluminum rivet dots along panel seams
    riv_v = nt.nodes.new("ShaderNodeTexVoronoi")
    riv_v.inputs["Scale"].default_value, riv_v.inputs["Randomness"].default_value = 34.0, 0.0
    nt.links.new(tc.outputs["Object"], riv_v.inputs["Vector"])
    rivet = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, riv_v.outputs["Distance"], 0.08, 0.20, 0.65, 0.0, "SMOOTHSTEP"), MV.map_range(nt, seam, 0.05, 0.65, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    MV.add_bump(nt, MV.math_n(nt, "SUBTRACT", rivet, seam), bsdf, strength=0.22, distance=0.0025)
    return mat


def _build_airfield_materials(m_asph: dict[str, Path], m_met: dict[str, Path], env_r: Any) -> dict[str, bpy.types.Material]:
    import chute_airfield as AF
    return AF.build_airfield_materials(m_asph, m_met, env_r, _remap_roughness)


def _build_jumpsuit_cordura(maps: dict[str, Path], coord_obj: Any = None) -> bpy.types.Material:
    """Tactile 2K woven Cordura jumpsuit w/ crisp athletic cobalt-navy grain & smooth AO seam contrast."""
    mat = _build_textile_pbr("Mat_Skydiver_JumpsuitCordura", maps, (0.042, 0.105, 0.245, 1.0), scale=6.2, rough_rng=(0.60, 0.86), sheen=0.48, norm_str=0.86, coord_obj=coord_obj, herringbone=True)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    ME._add_ripstop_grid_bump(nt, bsdf, vec, grid_scale=68.0, strength=0.38)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.noise(nt, vec, 18.0, detail=6.0, rough=0.65, dist=0.55).outputs["Fac"], bsdf, strength=0.26, distance=0.0014, normal_in=prev_n)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.10
    bc_inp = bsdf.inputs["Base Color"]
    if bc_inp.is_linked:
        src = bc_inp.links[0].from_socket
        nt.links.remove(bc_inp.links[0])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 1.0
        nt.links.new(src, mx.inputs[6])
        nt.links.new(MV.map_range(nt, ao.outputs["AO"], 0.16, 0.92, 0.48, 1.12, "SMOOTHSTEP"), mx.inputs[7])
        nt.links.new(mx.outputs[2], bc_inp)
    return mat


def _build_altimeter_dial() -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Gear_AltimeterDial", principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), (0.032, 0.038, 0.044, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.28), (("Coat Weight",), 0.65), (("Coat Roughness",), 0.08)))
    return mat


def _build_warm_agx_skin(coord_obj: Any = None) -> bpy.types.Material:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Skydiver_Skin", principled=True)
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    pores = MV.noise(nt, vec, 280.0, detail=6.0, rough=0.65).outputs["Fac"]
    tone = MV.mix_n(nt, "RGBA", MV.map_range(nt, MV.noise(nt, vec, 18.0, detail=4.0).outputs["Fac"], 0.25, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.48, 0.27, 0.17, 1.0), (0.58, 0.35, 0.23, 1.0))
    nt.links.new(tone, bsdf.inputs["Base Color"])
    if hasattr(bsdf, "subsurface_method"):
        bsdf.subsurface_method = "RANDOM_WALK_SKIN"
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.44), (("Specular IOR Level", "Specular"), 0.42), (("Subsurface Weight",), 0.28), (("Subsurface Scale",), 0.012), (("Subsurface Radius",), (1.0, 0.35, 0.20)), (("Coat Weight",), 0.0)))
    MV.add_bump(nt, pores, bsdf, strength=0.06, distance=0.0003)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 2K PBR parachute rig, backlit ripstop canopy, Cessna 172, photoreal 12,000-ft valley & VFX shaders."""
    chute_r = MV.pick_root(local_roots, "canopy", "chute", "hero")
    slider_r = MV.pick_root(local_roots, "slider", "canopy", "hero")
    pack_r = MV.pick_root(local_roots, "pack", "skydiver", "hero")
    diver_r = MV.pick_root(local_roots, "skydiver", "pack", "hero")
    env_r = MV.pick_root(local_roots, "env", "terrain", "hero")

    m_rip7 = _fetch_pbr("polyhaven", "fabric_pattern_07", fallback=("ambientcg", "Fabric004"))
    m_rip5 = _fetch_pbr("polyhaven", "fabric_pattern_05", fallback=("ambientcg", "Fabric004"))
    m_fab4 = _fetch_pbr("ambientcg", "Fabric004", fallback=("polyhaven", "fabric_pattern_05"))
    m_fab18 = _fetch_pbr("ambientcg", "Fabric018", fallback=("polyhaven", "denim_fabric_06"))
    m_cord = _fetch_pbr("polyhaven", "denim_fabric_06", fallback=("ambientcg", "Fabric018"))
    m_rope1 = _fetch_pbr("ambientcg", "Rope001", fallback=("ambientcg", "Rope002"))
    m_rope2 = _fetch_pbr("ambientcg", "Rope002", fallback=("ambientcg", "Rope001"))
    m_st38 = _fetch_pbr("ambientcg", "Metal038", fallback=("ambientcg", "Metal049A"))
    m_st49 = _fetch_pbr("ambientcg", "Metal049A", fallback=("ambientcg", "Metal038"))
    m_m009 = _fetch_pbr("ambientcg", "Metal009", fallback=("ambientcg", "Metal038"))
    m_plas, m_rub, m_lth = _fetch_pbr("ambientcg", "Plastic012A"), _fetch_pbr("ambientcg", "Rubber004"), _fetch_pbr("ambientcg", "Leather034D")
    m_arock = _fetch_pbr("polyhaven", "aerial_rocks_04")
    m_agras = _fetch_pbr("polyhaven", "aerial_grass_rock", fallback=("polyhaven", "aerial_rocks_04"))
    m_asph = _fetch_pbr("polyhaven", "asphalt_pit_lane", fallback=("polyhaven", "aerial_rocks_04"))
    m_metp = _fetch_pbr("polyhaven", "metal_plate_02", fallback=("ambientcg", "Metal038"))

    mats: dict[str, bpy.types.Material] = {
        "canopy_nylon_orange": ME.build_backlit_canopy_nylon("Mat_Canopy_Nylon_Orange", m_rip7, (0.96, 0.19, 0.010, 1.0), (1.00, 0.44, 0.045, 1.0), scale=2.6, grid_scale=68.0, translucency=0.48, shadow_transmit=0.46, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_nylon_navy": ME.build_backlit_canopy_nylon("Mat_Canopy_Nylon_Navy", m_rip7, (0.012, 0.155, 0.440, 1.0), (0.065, 0.46, 0.96, 1.0), scale=2.6, grid_scale=68.0, translucency=0.44, shadow_transmit=0.42, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_nylon_white": ME.build_backlit_canopy_nylon("Mat_Canopy_Nylon_White", m_rip7, (0.95, 0.96, 0.97, 1.0), (1.00, 0.97, 0.88, 1.0), scale=2.6, grid_scale=68.0, translucency=0.48, shadow_transmit=0.48, pulse_val_name="Canopy_Tension_Glow", coord_obj=chute_r),
        "canopy_nylon_charcoal": ME.build_backlit_canopy_nylon("Mat_Canopy_Nylon_Charcoal", m_rip7, (0.055, 0.085, 0.130, 1.0), (0.16, 0.24, 0.36, 1.0), scale=2.6, grid_scale=68.0, translucency=0.28, shadow_transmit=0.30, coord_obj=chute_r),
        # Deep shadowed internal rib nylon so oval cross-ports read as recessed shadowed ribs, NOT bright cutouts!
        "canopy_rib_fabric": ME.build_backlit_canopy_nylon("Mat_Canopy_Rib_Fabric", m_rip5, (0.11, 0.13, 0.17, 1.0), (0.18, 0.21, 0.27, 1.0), scale=3.2, grid_scale=72.0, translucency=0.14, shadow_transmit=0.12, coord_obj=chute_r, ao_darken=0.30),
        "canopy_intake_dark": ME.build_backlit_canopy_nylon("Mat_Canopy_Intake_Interior", m_rip5, (0.12, 0.14, 0.18, 1.0), (0.20, 0.24, 0.30, 1.0), scale=3.2, grid_scale=68.0, translucency=0.18, shadow_transmit=0.16, coord_obj=chute_r, ao_darken=0.32),
        "slider_ripstop_cloth": _build_ripstop_nylon("Mat_Slider_RipstopCloth", m_fab4, (0.96, 0.70, 0.055, 1.0), scale=8.2, grid_scale=145.0, translucency=0.34, sss_weight=0.18, rough_rng=(0.50, 0.68), pulse_val_name="Slider_Rim_Pulse", coord_obj=slider_r, crease_bump=0.18),
        "slider_webbing_dark": _build_textile_pbr("Mat_Slider_WebbingDark", m_fab18, (0.036, 0.042, 0.052, 1.0), scale=14.0, rough_rng=(0.68, 0.84), sheen=0.36, norm_str=0.88, coord_obj=slider_r, herringbone=True),
        "steering_toggle_yellow": _build_textile_pbr("Mat_SteeringToggle_Yellow", m_fab18, (1.00, 0.68, 0.020, 1.0), scale=9.0, rough_rng=(0.54, 0.72), sheen=0.36, norm_str=0.65, coord_obj=diver_r),
        "pilot_chute_nylon": _build_ripstop_nylon("Mat_PilotChute_Nylon", m_rip5, (0.94, 0.23, 0.018, 1.0), scale=6.2, grid_scale=110.0, translucency=0.44, sss_weight=0.16, rough_rng=(0.54, 0.72), coord_obj=chute_r, crease_bump=0.22),
        "deployment_bag": _build_textile_pbr("Mat_Deployment_Bag", m_cord, (0.042, 0.050, 0.064, 1.0), scale=6.0, rough_rng=(0.76, 0.90), sheen=0.38, norm_str=0.78, coord_obj=chute_r),
        "suspension_lines": ME.build_braided_dacron_line(m_rope1, slider_r),
        "bridle_webbing": _build_textile_pbr("Mat_Bridle_Webbing", m_rope2, (0.42, 0.40, 0.37, 1.0), scale=14.0, rough_rng=(0.76, 0.90), sheen=0.38, norm_str=0.92, coord_obj=chute_r, herringbone=True),
        "container_cordura_navy": _build_textile_pbr("Mat_Container_Cordura_Navy", m_cord, (0.028, 0.055, 0.125, 1.0), scale=6.4, rough_rng=(0.74, 0.88), sheen=0.42, norm_str=0.76, coord_obj=pack_r),
        "container_cordura_orange": _build_textile_pbr("Mat_Container_Cordura_Orange", m_cord, (0.95, 0.22, 0.014, 1.0), scale=6.2, rough_rng=(0.68, 0.84), sheen=0.38, norm_str=0.72, coord_obj=pack_r),
        "container_spandex_dark": _build_textile_pbr("Mat_Container_SpandexDark", m_fab18, (0.018, 0.020, 0.026, 1.0), scale=9.0, rough_rng=(0.80, 0.92), sheen=0.28, norm_str=0.45, coord_obj=pack_r),
        # Dark Cordura risers & chest/shoulder harness straps w/ diegetic Beat 2A crimson-amber 20x body-weight stress wave!
        "harness_webbing": _build_textile_pbr("Mat_Harness_RiserWebbing", m_fab18, (0.020, 0.024, 0.030, 1.0), scale=12.0, rough_rng=(0.72, 0.88), sheen=0.34, norm_str=0.92, shock_val_name="Harness_Shock_Pulse", coord_obj=pack_r, herringbone=True),
        "harness_chest_webbing": _build_textile_pbr("Mat_Harness_ChestWebbing", m_fab18, (0.024, 0.028, 0.036, 1.0), scale=11.0, rough_rng=(0.74, 0.88), sheen=0.36, norm_str=0.86, shock_val_name="Harness_Shock_Pulse", coord_obj=diver_r, herringbone=True),
        "harness_pad_leather": _build_textile_pbr("Mat_Harness_Leather", m_lth, (0.044, 0.042, 0.040, 1.0), scale=5.0, rough_rng=(0.42, 0.62), sheen=0.18, norm_str=0.58, coord_obj=diver_r),
        "grommet_stainless": ME.build_brushed_stainless_grommet(slider_r),
        "hardware_3ring_steel": _build_metal_pbr("Mat_Hardware_3RingSteel", m_st49, (0.64, 0.67, 0.71, 1.0), (0.88, 0.90, 0.92, 1.0), scale=4.8, met=0.96, rough_rng=(0.18, 0.30), aniso=0.0, norm_str=0.36, edge_wear=0.20, coord_obj=pack_r),
        "ripcord_anodized_alu": _build_metal_pbr("Mat_Ripcord_AnodizedAlu", m_m009, (0.86, 0.15, 0.036, 1.0), (0.92, 0.94, 0.96, 1.0), scale=5.5, met=0.90, rough_rng=(0.18, 0.34), aniso=0.28, norm_str=0.36, edge_wear=0.24, coord_obj=pack_r),
        "ripcord_cable_steel": _build_metal_pbr("Mat_Ripcord_CableSteel", m_st38, (0.62, 0.65, 0.69, 1.0), (0.88, 0.90, 0.92, 1.0), scale=12.0, met=0.95, rough_rng=(0.18, 0.32), aniso=0.32, norm_str=0.44, coord_obj=pack_r),
        "buckle_anodized_dark": _build_metal_pbr("Mat_Buckle_AnodizedDark", m_m009, (0.026, 0.030, 0.038, 1.0), (0.40, 0.44, 0.50, 1.0), scale=5.2, met=0.88, rough_rng=(0.26, 0.42), aniso=0.20, norm_str=0.42, edge_wear=0.24, coord_obj=pack_r),
        "jumpsuit_navy": _build_jumpsuit_cordura(m_cord, diver_r),
        "jumpsuit_orange_stripe": _build_textile_pbr("Mat_Skydiver_JumpsuitTrim", m_cord, (0.044, 0.056, 0.080, 1.0), scale=8.0, rough_rng=(0.76, 0.88), sheen=0.42, norm_str=0.72, coord_obj=diver_r),
        "skydiver_skin": _build_warm_agx_skin(diver_r),
        "helmet_shell_matte": _build_textile_pbr("Mat_Skydiver_HelmetShell", m_plas, (0.052, 0.078, 0.148, 1.0), scale=3.6, rough_rng=(0.18, 0.30), sheen=0.04, norm_str=0.14, coord_obj=diver_r, coat=0.42, coat_rough=0.18),
        "helmet_visor_clear": _build_clear_visor("Mat_Skydiver_VisorClear", (0.82, 0.88, 0.94, 1.0), ior=1.50, refl_min=0.12, refl_max=0.46, gloss_col=(0.86, 0.94, 1.0, 1.0), rough=0.016),
        # Crisp reflective high-altitude skydiving goggle lens catching bright sky horizon!
        "goggles_lens_clear": _build_clear_visor("Mat_Skydiver_GogglesClear", (0.08, 0.12, 0.18, 1.0), ior=1.52, refl_min=0.28, refl_max=0.86, gloss_col=(0.82, 0.94, 1.0, 1.0), rough=0.012),
        "rubber_gasket": _build_textile_pbr("Mat_Gear_RubberGasket", m_rub, (0.024, 0.028, 0.034, 1.0), scale=6.0, rough_rng=(0.64, 0.82), sheen=0.06, norm_str=0.48, coord_obj=diver_r),
        "boots_leather": _build_textile_pbr("Mat_Skydiver_BootsLeather", m_lth, (0.040, 0.038, 0.036, 1.0), scale=4.5, rough_rng=(0.44, 0.62), sheen=0.16, norm_str=0.60, coord_obj=diver_r),
        "altimeter_case": _build_metal_pbr("Mat_Gear_AltimeterCase", m_m009, (0.085, 0.092, 0.105, 1.0), (0.52, 0.54, 0.58, 1.0), scale=8.0, met=0.88, rough_rng=(0.24, 0.40), aniso=0.25, coord_obj=diver_r),
        "altimeter_dial": _build_altimeter_dial(),
        "aircraft_fuselage_white": _build_cessna_livery(),
        "aircraft_stripe_navy": _build_textile_pbr("Mat_Plane_StripeNavy", m_plas, (0.024, 0.064, 0.185, 1.0), scale=1.4, rough_rng=(0.12, 0.22), sheen=0.02, norm_str=0.14, coord_obj=env_r),
        "aircraft_stripe_orange": _build_textile_pbr("Mat_Plane_StripeOrange", m_plas, (0.88, 0.20, 0.016, 1.0), scale=1.4, rough_rng=(0.12, 0.22), sheen=0.02, norm_str=0.14, coord_obj=env_r),
        "aircraft_metal_prop": _build_metal_pbr("Mat_Plane_MetalProp", m_st38, (0.74, 0.77, 0.81, 1.0), (0.94, 0.96, 0.98, 1.0), scale=2.2, met=0.96, rough_rng=(0.12, 0.24), aniso=0.55, coord_obj=env_r),
        "aircraft_cockpit_glass": _build_clear_visor("Mat_Plane_CockpitGlass", (0.10, 0.16, 0.24, 1.0), ior=1.54, refl_min=0.32, refl_max=0.84, gloss_col=(0.82, 0.92, 1.0, 1.0), rough=0.015),
        "farmland_patchwork": ME.build_aerial_landscape_material(m_arock, m_agras, env_r),
    }
    mats.update(_build_airfield_materials(m_asph, m_metp, env_r))
    mats.update(MV.build_vfx_materials(local_roots))
    mats["pilot_chute_mesh"] = mats["pilot_chute_open_mesh"]
    mats["brand_stencil_text"] = mats["stencil_brand_patch"]
    mats["brand_patch_backing"] = mats["stencil_patch_backing"]
    return mats


build_all_materials = build_materials
