"""launcher_materials.py — Real 2K PBR Weathered Gunmetal & `@zackdfilms` Highlight Materials for Ep #19 (<= 350 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

import cc0_assets as cc0
import launcher_mat_vfx as MV

RGBA = MV.RGBA
DARK_SHEEN: RGBA = (0.04, 0.04, 0.04, 1.0)


def _fetch_pbr(source: str, asset_id: str, fallback: tuple[str, str] | None = None) -> dict[str, Path]:
    for src, aid in (((source, asset_id), fallback) if fallback else ((source, asset_id),)):
        try:
            return cc0.fetch_polyhaven_pbr(aid, res="2k") if src == "polyhaven" else cc0.fetch_ambientcg_pbr(aid, res="2K-JPG")
        except Exception:  # noqa: BLE001
            continue
    return {}


def _bsdf_of(mat: Any) -> tuple[Any, Any]:
    nt = mat.node_tree
    return nt, next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

def _pbr_mat(name: str, source: str, asset_id: str, *, scale: float = 4.0, tint: RGBA | None = None, rough_mult: float = 1.0, norm_str: float = 0.45, box: bool = True, coord_obj: Any = None, fallback: tuple[str, str] | None = None, fallback_rgba: RGBA = (0.25, 0.25, 0.25, 1.0)) -> Any:
    old = bpy.data.materials.get(name)
    if old is not None and old.users == 0: bpy.data.materials.remove(old)
    maps = _fetch_pbr(source, asset_id, fallback=fallback)
    if maps: return cc0.build_pbr_material(name, maps, scale=scale, box_projection=box, box_blend=0.25, normal_strength=norm_str, roughness_mult=rough_mult, tint_rgba=tint, coord_object=coord_obj)
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    bsdf.inputs["Base Color"].default_value = tint or fallback_rgba
    return mat

def _clamp_roughness(nt: Any, bsdf: Any, lo: float, hi: float) -> None:
    inp = bsdf.inputs["Roughness"]
    if inp.is_linked:
        src = inp.links[0].from_socket; nt.links.remove(inp.links[0])
        nt.links.new(MV.map_range(nt, src, 0.08, 0.92, lo, hi), inp)
    else: inp.default_value = 0.5 * (lo + hi)

def _add_edge_wear(nt: Any, bsdf: Any, edge_rgba: RGBA, ao_rgba: RGBA, wear_max: float = 0.24, ao_dist: float = 0.020) -> None:
    col_inp = bsdf.inputs["Base Color"]
    base_sock = col_inp.links[0].from_socket if col_inp.is_linked else None
    base_val = tuple(col_inp.default_value) if hasattr(col_inp, "default_value") else (0.2, 0.2, 0.2, 1.0)
    if col_inp.is_linked: nt.links.remove(col_inp.links[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, ao_dist
    ao_fac = MV.map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    crev = MV.mix_n(nt, "RGBA", ao_fac, ao_rgba, base_val, b_sock=base_sock)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    chip = MV.noise(nt, MV.obj_vec(nt, None, (6.0, 6.0, 6.0)), 32.0, detail=6.0, rough=0.62).outputs["Fac"]
    wear = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, geom.outputs["Pointiness"], 0.595, 0.665, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, chip, 0.28, 0.82, 0.02, wear_max), clamp=True)
    nt.links.new(MV.mix_n(nt, "RGBA", wear, base_val, edge_rgba, a_sock=crev), col_inp)


def _wire_pulse_emit(nt: Any, bsdf: Any, val_name: str, emit_rgba: RGBA, default_val: float = 0.0, fresnel_boost: bool = False) -> None:
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = val_name, float(default_val)
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), emit_rgba),))
    if fresnel_boost:
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.40
        rim = MV.map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.55, 1.35, "SMOOTHSTEP")
        nt.links.new(MV.math_n(nt, "MULTIPLY", rim, v.outputs[0]), bsdf.inputs["Emission Strength"])
    else:
        nt.links.new(v.outputs[0], bsdf.inputs["Emission Strength"])


def _build_parkerized_steel() -> Any:
    """Real 2K PBR clean brushed dark parkerized steel (`Metal009` + oil sheen + subtle edge wear + cavity AO)."""
    mat = _pbr_mat("Mat_M203_Parkerized_Steel", "ambientcg", "Metal009", scale=6.5, tint=(0.18, 0.20, 0.24, 1.0), norm_str=0.22, fallback=("ambientcg", "Metal038"), fallback_rgba=(0.10, 0.11, 0.13, 1.0))
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.26, 0.38)
    oil = MV.noise(nt, MV.obj_vec(nt, None, (2.2, 9.0, 1.4)), 6.0, detail=5.0, rough=0.60).outputs["Fac"]
    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        r_src = r_inp.links[0].from_socket
        nt.links.remove(r_inp.links[0])
        nt.links.new(MV.mix_n(nt, "FLOAT", MV.map_range(nt, oil, 0.42, 0.85, 0.0, 0.28, "SMOOTHSTEP"), 0.30, 0.18, a_sock=r_src), r_inp)
    _add_edge_wear(nt, bsdf, (0.22, 0.24, 0.28, 1.0), (0.030, 0.034, 0.040, 1.0), wear_max=0.06, ao_dist=0.022)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.90), (("Anisotropic",), 0.52), (("Specular IOR Level", "Specular"), 0.52)))
    return mat


def _build_brushed_dark_metal(name: str, base_rgba: RGBA, metallic: float, r_lo: float, r_hi: float, brush_scale: tuple[float, float, float]) -> Any:
    """Clean directional brushed dark anodized/parkerized steel (`Emission=0`, ZERO white noise flecks)."""
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    br = MV.noise(nt, MV.obj_vec(nt, None, brush_scale), 5.0, detail=5.0, rough=0.52).outputs["Fac"]
    lo_c = (base_rgba[0] * 0.85, base_rgba[1] * 0.85, base_rgba[2] * 0.85, 1.0)
    hi_c = (base_rgba[0] * 1.15, base_rgba[1] * 1.15, base_rgba[2] * 1.15, 1.0)
    nt.links.new(MV.mix_n(nt, "RGBA", br, lo_c, hi_c), bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, br, 0.15, 0.85, r_lo, r_hi), bsdf.inputs["Roughness"])
    MV.add_bump(nt, br, bsdf, 0.06, 0.00012)
    MV.set_bsdf(bsdf, ((("Metallic",), metallic), (("Anisotropic",), 0.48), (("Specular IOR Level", "Specular"), 0.40), (("Emission Strength",), 0.0)))
    return mat


def _build_anodized_steel() -> Any:
    """Real 2K PBR weathered dark charcoal-gunmetal (`Metal009` + brushed edge wear) for M4 carbine & stand."""
    mat = _pbr_mat("Mat_M4_Anodized_Steel", "ambientcg", "Metal009", scale=6.0, tint=(0.19, 0.21, 0.25, 1.0), norm_str=0.28, fallback=("ambientcg", "Metal032"), fallback_rgba=(0.11, 0.12, 0.14, 1.0))
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.25, 0.39)
    _add_edge_wear(nt, bsdf, (0.42, 0.45, 0.50, 1.0), (0.032, 0.036, 0.042, 1.0), wear_max=0.16, ao_dist=0.022)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.88), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.54)))
    return mat


def _build_handguard_polymer() -> Any:
    """Tactical dark charcoal M4/M203 polymer (`Plastic013A`, linear 0.015..0.018 + VDI-30 bump, Rough 0.56..0.72)."""
    ch: RGBA = (0.015, 0.016, 0.018, 1.0)
    mat = _pbr_mat("Mat_M203_Handguard_Polymer", "ambientcg", "Plastic013A", scale=7.0, tint=ch, norm_str=0.20, fallback_rgba=ch)
    nt, bsdf = _bsdf_of(mat)
    bsdf.inputs["Base Color"].default_value = ch
    _clamp_roughness(nt, bsdf, 0.56, 0.72)
    _add_edge_wear(nt, bsdf, (0.032, 0.034, 0.038, 1.0), (0.007, 0.008, 0.009, 1.0), wear_max=0.08)
    vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0
    nt.links.new(vec, vn.inputs["Vector"])
    peb = MV.mix_n(nt, "FLOAT", 0.5, 0.5, 0.5, a_sock=MV.noise(nt, vec, 560.0, detail=6.0, rough=0.62).outputs["Fac"], b_sock=vn.outputs["Distance"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, peb, bsdf, 0.22, 0.00048, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.28), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_aluminum_casing() -> Any:
    """Anodized 40x46mm aluminum low-pressure casing (`Metal038`) with animatable emerald-cyan LP highlight."""
    mat = _pbr_mat("Mat_M406_Aluminum_Casing", "ambientcg", "Metal038", scale=8.0, tint=(0.80, 0.82, 0.85, 1.0), norm_str=0.18)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.16, 0.28)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.54), (("Specular IOR Level", "Specular"), 0.60)))
    _wire_pulse_emit(nt, bsdf, "LP_Chamber_Glow", MV.EMERALD_CYAN, 0.0, fresnel_boost=True)
    return mat


def _build_rifling_groove_glow() -> Any:
    """Satin brushed steel 6-groove helical rifling with bright `@zackdfilms` spiral highlight (`Rifling_Glow`)."""
    mat = _pbr_mat("Mat_M203_Rifling_Glow", "ambientcg", "Metal038", scale=10.0, tint=(0.84, 0.87, 0.90, 1.0), norm_str=0.16)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.14, 0.24)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.56), (("Specular IOR Level", "Specular"), 0.62)))
    _wire_pulse_emit(nt, bsdf, "Rifling_Glow", MV.CYAN_OPTICAL, 0.0, fresnel_boost=True)
    return mat


def _build_trigger_pin_pulse() -> Any:
    """Brushed spring-steel trigger & firing pin pulsing fiery amber-gold on Shot 1A (`f=55..115`)."""
    mat = _pbr_mat("Mat_M203_TriggerPin_Pulse", "ambientcg", "Metal038", scale=10.0, tint=(0.74, 0.78, 0.84, 1.0), norm_str=0.12)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.14, 0.24)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.95), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.60)))
    _wire_pulse_emit(nt, bsdf, "Pulse_Emit", MV.AMBER_GOLD, 0.0, fresnel_boost=True)
    return mat


def _build_copper_cup() -> Any:
    """35,000 PSI copper burst cup blazing fiery amber-orange on `f=210..520` (AgX-calibrated, ZERO salmon-pink!)."""
    mat = _pbr_mat("Mat_M406_Copper_BurstCup", "ambientcg", "Metal048A", scale=9.0, tint=(0.86, 0.50, 0.20, 1.0), norm_str=0.26)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.18, 0.30)
    soot_n = MV.noise(nt, MV.obj_vec(nt, None, (60.0, 60.0, 60.0)), 6.5, detail=6.0, rough=0.68).outputs["Fac"]
    _add_edge_wear(nt, bsdf, (0.94, 0.66, 0.28, 1.0), (0.045, 0.028, 0.010, 1.0), wear_max=0.12, ao_dist=0.014)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.54)))
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = "Cup_Heat_Glow", 0.0
    MV.set_bsdf(bsdf, ((("Emission Color", "Emission"), MV.AMBER_FIERY),))
    glow_mod = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, soot_n, 0.22, 0.80, 0.42, 1.0, "SMOOTHSTEP"), v.outputs[0])
    nt.links.new(glow_mod, bsdf.inputs["Emission Strength"])
    return mat


def _build_olive_grenade_body() -> Any:
    mat = _pbr_mat("Mat_M406_Olive_Body", "ambientcg", "PaintedMetal006", scale=7.5, tint=(0.14, 0.18, 0.085, 1.0), norm_str=0.34, fallback=("polyhaven", "green_metal_rust"))
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.36, 0.54)
    _add_edge_wear(nt, bsdf, (0.42, 0.44, 0.40, 1.0), (0.045, 0.056, 0.028, 1.0), wear_max=0.16)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.42), (("Anisotropic",), 0.28), (("Specular IOR Level", "Specular"), 0.42)))
    return mat


def _build_gold_ogive_nose() -> Any:
    mat = _pbr_mat("Mat_M406_Gold_Ogive", "ambientcg", "Metal017", scale=8.5, tint=(0.96, 0.72, 0.22, 1.0), norm_str=0.28)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.18, 0.30)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.58)))
    return mat


def _build_brass_mechanism() -> Any:
    mat = _pbr_mat("Mat_M406_Brass_Mechanism", "ambientcg", "Metal017", scale=10.0, tint=(0.94, 0.72, 0.28, 1.0), norm_str=0.24)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.14, 0.25)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.97), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.60)))
    _wire_pulse_emit(nt, bsdf, "Pulse_Emit", MV.AMBER_GOLD, 0.0, fresnel_boost=True)
    return mat


def _build_cnc_cutaway_steel() -> Any:
    mat = _pbr_mat("Mat_CNC_Cutaway_Steel", "ambientcg", "Metal038", scale=10.0, tint=(0.66, 0.69, 0.73, 1.0), norm_str=0.14)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.18, 0.28)
    mill = MV.noise(nt, MV.obj_vec(nt, None, (24.0, 280.0, 280.0)), 3.2, detail=5.0, rough=0.50).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, mill, bsdf, 0.08, 0.00014, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.95), (("Anisotropic",), 0.50), (("Specular IOR Level", "Specular"), 0.56)))
    return mat


def _build_spring_steel() -> Any:
    mat = _pbr_mat("Mat_M203_Spring_Steel", "ambientcg", "Metal038", scale=11.0, tint=(0.72, 0.76, 0.82, 1.0), norm_str=0.10)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.14, 0.24)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.46), (("Specular IOR Level", "Specular"), 0.60)))
    return mat


def _build_comp_b_fill() -> Any:
    mat, nt, bsdf, _ = MV.new_mat("Mat_M406_CompB_Explosive", principled=True)
    vec = MV.obj_vec(nt, None, (8.0, 8.0, 8.0))
    g1 = MV.noise(nt, vec, 45.0, detail=7.0, rough=0.70).outputs["Fac"]
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "F1", 220.0
    nt.links.new(vec, vn.inputs["Vector"])
    g2 = vn.outputs["Distance"]
    col = MV.mix_n(nt, "RGBA", g1, (0.065, 0.038, 0.010, 1.0), (0.145, 0.088, 0.024, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
    col_ao = MV.mix_n(nt, "RGBA", MV.map_range(nt, ao.outputs["AO"], 0.18, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.028, 0.016, 0.004, 1.0), (0.10, 0.06, 0.016, 1.0), b_sock=col)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(MV.map_range(nt, g2, 0.12, 0.85, 0.82, 0.96), bsdf.inputs["Roughness"])
    MV.add_bump(nt, MV.mix_n(nt, "FLOAT", 0.55, 0.5, 0.5, a_sock=g1, b_sock=g2), bsdf, 0.72, 0.0012)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.12)))
    _wire_pulse_emit(nt, bsdf, "Pulse_Emit", MV.AMBER_GOLD, 0.0)
    return mat


def _build_pulse_highlight(name: str, base_rgba: RGBA, emit_rgba: RGBA, default_pulse: float = 0.0) -> Any:
    mat, nt, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Metallic",), 0.78), (("Roughness",), 0.26)))
    _wire_pulse_emit(nt, bsdf, "Pulse_Emit", emit_rgba, default_pulse, fresnel_boost=True)
    return mat


def _build_stencil_brand() -> Any:
    mat, nt, bsdf, _ = MV.new_mat("Mat_Stencil_GoyalSMo_40MM", principled=True)
    n = MV.noise(nt, MV.obj_vec(nt, None, (20.0, 20.0, 20.0)), 140.0, detail=5.0, rough=0.58).outputs["Fac"]
    nt.links.new(MV.mix_n(nt, "RGBA", n, (0.76, 0.75, 0.72, 1.0), (0.88, 0.87, 0.84, 1.0)), bsdf.inputs["Base Color"])
    MV.add_bump(nt, n, bsdf, 0.08, 0.00010)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.48), (("Emission Strength",), 0.0), (("Specular IOR Level", "Specular"), 0.24), (("Sheen Weight",), 0.02), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _flat_mat(name: str, rgba: RGBA, rough: float, spec: float = 0.12) -> Any:
    mat, _, bsdf, _ = MV.new_mat(name, principled=True)
    MV.set_bsdf(bsdf, ((("Base Color",), rgba), (("Roughness",), rough), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), spec)))
    return mat


def _build_hillside_terrain(env_root: Any) -> Any:
    mat = _pbr_mat("Mat_Range_Hillside_Terrain", "polyhaven", "aerial_rocks_04", scale=1.0, tint=(0.82, 0.76, 0.66, 1.0), norm_str=0.88, box=False, coord_obj=env_root)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.76, 0.94)
    grass_maps = _fetch_pbr("polyhaven", "aerial_grass_rock")
    col_inp = bsdf.inputs["Base Color"]
    rock_sock = col_inp.links[0].from_socket if col_inp.is_linked else None
    o_vec = MV.obj_vec(nt, env_root)
    if grass_maps.get("albedo") and rock_sock is not None:
        tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.72, 0.72, 0.72); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        t_gr = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(str(grass_maps["albedo"]), check_existing=True)
        img.colorspace_settings.name = "sRGB"; t_gr.image = img; nt.links.new(mp.outputs["Vector"], t_gr.inputs["Vector"])
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(o_vec, sep.inputs["Vector"])
        patch = MV.noise(nt, o_vec, 0.18, detail=5.0, rough=0.60).outputs["Fac"]
        g_fac = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.18, 2.20, 0.0, 0.82, "SMOOTHSTEP"), MV.map_range(nt, patch, 0.25, 0.78, 0.35, 1.0), clamp=True)
        blended = MV.mix_n(nt, "RGBA", g_fac, (0.3, 0.26, 0.2, 1.0), (0.28, 0.32, 0.16, 1.0), a_sock=rock_sock, b_sock=t_gr.outputs["Color"])
        macro = MV.map_range(nt, MV.noise(nt, o_vec, 0.12, detail=4.0, rough=0.58).outputs["Fac"], 0.2, 0.8, 0.78, 1.15, "SMOOTHSTEP")
        nt.links.remove(col_inp.links[0])
        nt.links.new(MV.mix_n(nt, "RGBA", 1.0, (0.3, 0.26, 0.2, 1.0), (1.0, 1.0, 1.0, 1.0), a_sock=blended, b_sock=macro, blend="MULTIPLY"), col_inp)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.22), (("Sheen Weight",), 0.02)))
    return mat


def _build_env_materials(env_root: Any) -> dict[str, Any]:
    concrete = _pbr_mat("Mat_Range_Concrete_Pad", "polyhaven", "concrete_floor_worn_001", scale=0.65, tint=(0.82, 0.80, 0.76, 1.0), norm_str=0.65, coord_obj=env_root)
    _clamp_roughness(*_bsdf_of(concrete), 0.72, 0.90)
    plywood = _pbr_mat("Mat_Range_Plywood_5m", "polyhaven", "plywood", scale=1.6, tint=(0.94, 0.82, 0.62, 1.0), norm_str=0.58)
    _clamp_roughness(*_bsdf_of(plywood), 0.56, 0.74)
    wood_post = _pbr_mat("Mat_Range_Wood_Post", "polyhaven", "plywood", scale=2.4, tint=(0.46, 0.36, 0.24, 1.0), norm_str=0.68)
    _clamp_roughness(*_bsdf_of(wood_post), 0.70, 0.88)
    # Dark earthy military burlap (~0.18, 0.15, 0.11 linear) + coarse weave bump + ground dirt grime (ZERO pale putty)
    burlap = _pbr_mat("Mat_Range_Sandbag_Burlap", "polyhaven", "hessian_230", scale=4.2, tint=(0.30, 0.25, 0.18, 1.0), norm_str=0.95, coord_obj=env_root, fallback_rgba=(0.18, 0.15, 0.11, 1.0))
    nt_b, bsdf_b = _bsdf_of(burlap); _clamp_roughness(nt_b, bsdf_b, 0.84, 0.96)
    grime = MV.noise(nt_b, MV.obj_vec(nt_b, env_root, (1.6, 1.6, 1.6)), 2.8, detail=6.0, rough=0.68).outputs["Fac"]
    b_inp = bsdf_b.inputs["Base Color"]; b_src = b_inp.links[0].from_socket if b_inp.is_linked else None
    if b_src is not None: nt_b.links.remove(b_inp.links[0])
    nt_b.links.new(MV.mix_n(nt_b, "RGBA", MV.map_range(nt_b, grime, 0.38, 0.82, 0.0, 0.55, "SMOOTHSTEP"), (0.18, 0.15, 0.11, 1.0), (0.065, 0.052, 0.036, 1.0), a_sock=b_src), b_inp)
    _add_edge_wear(nt_b, bsdf_b, (0.22, 0.18, 0.13, 1.0), (0.06, 0.048, 0.032, 1.0), wear_max=0.08, ao_dist=0.10)
    MV.set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Sheen Weight",), 0.22), (("Sheen Roughness",), 0.88), (("Sheen Tint",), DARK_SHEEN), (("Specular IOR Level", "Specular"), 0.10)))
    mud, nt_m, bsdf_m, _ = MV.new_mat("Mat_Blast_MudClod", principled=True)
    mn = MV.noise(nt_m, MV.obj_vec(nt_m, None, (9.0, 9.0, 9.0)), 14.0, detail=7.0, rough=0.72).outputs["Fac"]
    nt_m.links.new(MV.mix_n(nt_m, "RGBA", mn, (0.042, 0.032, 0.022, 1.0), (0.078, 0.058, 0.038, 1.0)), bsdf_m.inputs["Base Color"])
    nt_m.links.new(MV.map_range(nt_m, mn, 0.15, 0.85, 0.88, 0.96), bsdf_m.inputs["Roughness"])
    MV.add_bump(nt_m, mn, bsdf_m, 0.65, 0.004); MV.set_bsdf(bsdf_m, ((("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.12)))
    spl, nt_s, bsdf_s, _ = MV.new_mat("Mat_Plywood_BirchSplinter", principled=True)
    sp_n = MV.noise(nt_s, MV.obj_vec(nt_s, None, (22.0, 22.0, 6.0)), 18.0, detail=5.0, rough=0.62).outputs["Fac"]
    nt_s.links.new(MV.mix_n(nt_s, "RGBA", sp_n, (0.30, 0.20, 0.10, 1.0), (0.58, 0.42, 0.22, 1.0)), bsdf_s.inputs["Base Color"])
    MV.set_bsdf(bsdf_s, ((("Roughness",), 0.78), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.14)))
    return {
        "hillside_terrain": _build_hillside_terrain(env_root), "range_concrete": concrete, "plywood_target": plywood, "mud_clod": mud,
        "plywood_bullseye": _flat_mat("Mat_Range_Plywood_Bullseye", (0.048, 0.048, 0.052, 1.0), 0.82, 0.12),
        "plywood_dent": _flat_mat("Mat_Plywood_BonkDent", (0.068, 0.040, 0.016, 1.0), 0.92, 0.10),
        "plywood_splinter": spl, "buffer_rubber": _flat_mat("Mat_Buffer_RubberPad", (0.038, 0.040, 0.044, 1.0), 0.76, 0.24),
        "wood_post": wood_post, "sandbag_burlap": burlap,
    }


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all real 2K PBR ordnance/range materials, transparent X-ray shader & AgX VFX shaders."""
    roots = local_roots or {}
    env_root = MV.pick_root(roots, "env", "range", "hero")
    return {
        "parkerized_steel": _build_parkerized_steel(), "anodized_steel": _build_anodized_steel(),
        "receiver_cutaway_steel": _build_brushed_dark_metal("Mat_M203_Receiver_Cutaway", (0.040, 0.045, 0.052, 1.0), 0.90, 0.30, 0.38, (3.0, 150.0, 150.0)),
        "fuze_backplate": _build_brushed_dark_metal("Mat_M406_Fuze_Backplate", (0.035, 0.040, 0.048, 1.0), 0.85, 0.40, 0.44, (140.0, 140.0, 10.0)),
        "handguard_polymer": _build_handguard_polymer(), "aluminum_casing": _build_aluminum_casing(),
        "rifling_glow": _build_rifling_groove_glow(), "trigger_pin_pulse": _build_trigger_pin_pulse(),
        "copper_cup": _build_copper_cup(), "olive_grenade_body": _build_olive_grenade_body(),
        "gold_ogive_nose": _build_gold_ogive_nose(), "brass_mechanism": _build_brass_mechanism(),
        "cnc_cutaway_steel": _build_cnc_cutaway_steel(), "spring_steel": _build_spring_steel(),
        "comp_b_fill": _build_comp_b_fill(), "stencil_brand": _build_stencil_brand(),
        "obsidian_liner": _flat_mat("Mat_Chamber_Obsidian_Liner", (0.008, 0.008, 0.009, 1.0), 0.96, 0.02),
        "pulse_emit_amber": _build_pulse_highlight("Mat_Diegetic_Pulse_Amber", (0.82, 0.62, 0.18, 1.0), MV.AMBER_GOLD, 0.0),
        "pulse_emit_cyan": _build_pulse_highlight("Mat_Diegetic_Pulse_Cyan", (0.28, 0.62, 0.76, 1.0), MV.EMERALD_CYAN, 0.0),
        "rotor_primer_red": _build_pulse_highlight("Mat_M406_Rotor_PrimerRed", (0.76, 0.035, 0.018, 1.0), (1.0, 0.08, 0.02, 1.0), 0.38),
        **_build_env_materials(env_root), **MV.build_vfx_materials(roots),
    }

build_materials = build_all_materials
