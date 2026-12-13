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
    """Real 2K PBR dark parkerized steel (`Metal009`, Rough 0.30..0.38, subtle phosphate grain + edge wear)."""
    mat = _pbr_mat("Mat_M203_Parkerized_Steel", "ambientcg", "Metal009", scale=6.5, tint=(0.14, 0.16, 0.19, 1.0), norm_str=0.24, fallback=("ambientcg", "Metal038"), fallback_rgba=(0.09, 0.10, 0.12, 1.0))
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.30, 0.38)
    oil = MV.noise(nt, MV.obj_vec(nt, None, (2.2, 9.0, 1.4)), 6.0, detail=5.0, rough=0.60).outputs["Fac"]
    r_inp = bsdf.inputs["Roughness"]
    if r_inp.is_linked:
        r_src = r_inp.links[0].from_socket
        nt.links.remove(r_inp.links[0])
        nt.links.new(MV.mix_n(nt, "FLOAT", MV.map_range(nt, oil, 0.45, 0.88, 0.0, 0.22, "SMOOTHSTEP"), 0.34, 0.28, a_sock=r_src), r_inp)
    _add_edge_wear(nt, bsdf, (0.22, 0.24, 0.28, 1.0), (0.025, 0.028, 0.034, 1.0), wear_max=0.07, ao_dist=0.022)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.86), (("Anisotropic",), 0.36), (("Specular IOR Level", "Specular"), 0.44)))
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


def _build_anodized_steel(hero_root: Any = None) -> Any:
    """Dark manganese-phosphate parkerized gunmetal (`Rough 0.30..0.38`, bead-blasted grain, zero chrome glare)."""
    mat = _pbr_mat("Mat_M4_Anodized_Steel", "ambientcg", "Metal009", scale=6.5, tint=(0.11, 0.12, 0.14, 1.0), norm_str=0.26, fallback=("ambientcg", "Metal032"), fallback_rgba=(0.08, 0.09, 0.11, 1.0))
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.30, 0.38)
    _add_edge_wear(nt, bsdf, (0.25, 0.27, 0.30, 1.0), (0.022, 0.025, 0.030, 1.0), wear_max=0.14, ao_dist=0.022)
    bead = MV.noise(nt, MV.obj_vec(nt, hero_root, (1.0, 1.0, 1.0)), 380.0, detail=6.0, rough=0.66).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, bead, bsdf, 0.14, 0.00018, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.82), (("Anisotropic",), 0.24), (("Specular IOR Level", "Specular"), 0.40)))
    return mat


def _build_handguard_polymer(hero_root: Any = None) -> Any:
    """Gritty dark charcoal VDI-30 pebbled polymer (`Noise+Voronoi Smooth F1` at 1:1 true world scale, Rough 0.62..0.82)."""
    ch: RGBA = (0.010, 0.011, 0.013, 1.0)
    mat = _pbr_mat("Mat_M203_Handguard_Polymer", "ambientcg", "Plastic013A", scale=7.0, tint=ch, norm_str=0.18, coord_obj=hero_root, fallback_rgba=ch)
    nt, bsdf = _bsdf_of(mat)
    bsdf.inputs["Base Color"].default_value = ch
    _clamp_roughness(nt, bsdf, 0.62, 0.82)
    _add_edge_wear(nt, bsdf, (0.020, 0.022, 0.025, 1.0), (0.004, 0.005, 0.006, 1.0), wear_max=0.05)
    vec = MV.obj_vec(nt, hero_root, (1.0, 1.0, 1.0))
    vn = nt.nodes.new("ShaderNodeTexVoronoi")
    vn.feature, vn.inputs["Scale"].default_value = "SMOOTH_F1", 860.0
    nt.links.new(vec, vn.inputs["Vector"])
    ns = MV.noise(nt, vec, 460.0, detail=7.0, rough=0.68).outputs["Fac"]
    peb = MV.mix_n(nt, "FLOAT", 0.52, 0.5, 0.5, a_sock=ns, b_sock=vn.outputs["Distance"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, peb, bsdf, 0.42, 0.00055, normal_in=prev_n)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("IOR",), 1.49), (("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight",), 0.0), (("Sheen Tint",), DARK_SHEEN)))
    return mat


def _build_aluminum_casing() -> Any:
    """Anodized 40x46mm aluminum low-pressure casing (`Metal038`) with subtle rim highlight (ZERO flat mint wall)."""
    mat = _pbr_mat("Mat_M406_Aluminum_Casing", "ambientcg", "Metal038", scale=8.0, tint=(0.76, 0.78, 0.82, 1.0), norm_str=0.18)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.18, 0.29)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.54), (("Specular IOR Level", "Specular"), 0.58)))
    _wire_pulse_emit(nt, bsdf, "LP_Chamber_Glow", MV.AMBER_GOLD, 0.0, fresnel_boost=True)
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
    """Solid dark machined steel core + bright golden Fresnel diegetic rim highlight (ZERO waxy plastic)."""
    mat = _pbr_mat("Mat_M203_TriggerPin_Pulse", "ambientcg", "Metal038", scale=11.0, tint=(0.24, 0.26, 0.30, 1.0), norm_str=0.16)
    nt, bsdf = _bsdf_of(mat)
    _clamp_roughness(nt, bsdf, 0.18, 0.28)
    MV.set_bsdf(bsdf, ((("Metallic",), 0.96), (("Anisotropic",), 0.44), (("Specular IOR Level", "Specular"), 0.58), (("Emission Color", "Emission"), MV.AMBER_GOLD)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.46
    fres = MV.math_n(nt, "POWER", lw.outputs["Facing"], v1=2.4, clamp=True)
    rim_k = MV.map_range(nt, fres, 0.0, 1.0, 0.03, 1.85, "SMOOTHSTEP")
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = "Pulse_Emit", 0.0
    nt.links.new(MV.math_n(nt, "MULTIPLY", rim_k, v.outputs[0]), bsdf.inputs["Emission Strength"])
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
    plywood = _pbr_mat("Mat_Range_Plywood_5m", "polyhaven", "plywood", scale=1.8, tint=(0.82, 0.69, 0.49, 1.0), norm_str=0.80, fallback=("ambientcg", "Wood089"))
    nt_p, bsdf_p = _bsdf_of(plywood); _clamp_roughness(nt_p, bsdf_p, 0.64, 0.84)
    p_w = MV.noise(nt_p, MV.obj_vec(nt_p, None, (2.2, 2.2, 8.5)), 4.5, detail=6.0, rough=0.68).outputs["Fac"]
    p_inp = bsdf_p.inputs["Base Color"]; p_src = p_inp.links[0].from_socket if p_inp.is_linked else None
    if p_src is not None: nt_p.links.remove(p_inp.links[0])
    nt_p.links.new(MV.mix_n(nt_p, "RGBA", MV.map_range(nt_p, p_w, 0.34, 0.82, 0.0, 0.32, "SMOOTHSTEP"), (0.42, 0.33, 0.21, 1.0), (0.16, 0.12, 0.075, 1.0), a_sock=p_src), p_inp)
    wood_post = _pbr_mat("Mat_Range_Wood_Post", "polyhaven", "plywood", scale=2.4, tint=(0.44, 0.34, 0.22, 1.0), norm_str=0.72, fallback=("ambientcg", "Wood089"))
    _clamp_roughness(*_bsdf_of(wood_post), 0.72, 0.90)
    # Real UV-mapped 2K woven burlap (`hessian_230`, Rough 0.85..0.95, Sheen 0.45, coarse cross-weave bump + dirt grime)
    burlap = _pbr_mat("Mat_Range_Sandbag_Burlap", "polyhaven", "hessian_230", scale=1.0, tint=(0.38, 0.31, 0.21, 1.0), norm_str=1.05, box=False, fallback=("ambientcg", "Fabric031"), fallback_rgba=(0.24, 0.19, 0.13, 1.0))
    nt_b, bsdf_b = _bsdf_of(burlap); _clamp_roughness(nt_b, bsdf_b, 0.85, 0.95)
    grime = MV.noise(nt_b, MV.obj_vec(nt_b, env_root, (1.4, 1.4, 1.4)), 2.8, detail=6.0, rough=0.68).outputs["Fac"]
    b_inp = bsdf_b.inputs["Base Color"]; b_src = b_inp.links[0].from_socket if b_inp.is_linked else None
    if b_src is not None: nt_b.links.remove(b_inp.links[0])
    nt_b.links.new(MV.mix_n(nt_b, "RGBA", MV.map_range(nt_b, grime, 0.40, 0.84, 0.0, 0.46, "SMOOTHSTEP"), (0.24, 0.19, 0.13, 1.0), (0.072, 0.056, 0.038, 1.0), a_sock=b_src), b_inp)
    _add_edge_wear(nt_b, bsdf_b, (0.30, 0.24, 0.16, 1.0), (0.055, 0.042, 0.028, 1.0), wear_max=0.10, ao_dist=0.12)
    tc_b = nt_b.nodes.new("ShaderNodeTexCoord")
    w1, w2 = nt_b.nodes.new("ShaderNodeTexWave"), nt_b.nodes.new("ShaderNodeTexWave")
    w1.bands_direction, w2.bands_direction = "X", "Y"
    w1.inputs["Scale"].default_value = w2.inputs["Scale"].default_value = 95.0
    nt_b.links.new(tc_b.outputs["UV"], w1.inputs["Vector"]); nt_b.links.new(tc_b.outputs["UV"], w2.inputs["Vector"])
    prev_nb = bsdf_b.inputs["Normal"].links[0].from_socket if bsdf_b.inputs["Normal"].is_linked else None
    MV.add_bump(nt_b, MV.mix_n(nt_b, "FLOAT", 0.5, 0.5, 0.5, a_sock=w1.outputs["Fac"], b_sock=w2.outputs["Fac"]), bsdf_b, 0.36, 0.0022, normal_in=prev_nb)
    MV.set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Sheen Weight",), 0.45), (("Sheen Roughness",), 0.78), (("Sheen Tint",), (0.24, 0.20, 0.14, 1.0)), (("Specular IOR Level", "Specular"), 0.08)))
    import launcher_mat_blast as MB

    return {
        "hillside_terrain": _build_hillside_terrain(env_root), "range_concrete": concrete, "plywood_target": plywood,
        "buffer_rubber": _flat_mat("Mat_Buffer_RubberPad", (0.032, 0.034, 0.038, 1.0), 0.78, 0.20),
        "wood_post": wood_post, "sandbag_burlap": burlap, **MB.build_target_and_debris_mats(),
    }


def build_all_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all real 2K PBR ordnance/range materials, transparent X-ray shader & AgX VFX shaders."""
    roots = local_roots or {}
    env_root, hero_root = MV.pick_root(roots, "env", "range", "hero"), MV.pick_root(roots, "hero", "launcher", "env")
    import launcher_mat_blast as MB

    return {
        "parkerized_steel": _build_parkerized_steel(), "anodized_steel": _build_anodized_steel(hero_root),
        "receiver_cutaway_steel": _build_brushed_dark_metal("Mat_M203_Receiver_Cutaway", (0.040, 0.045, 0.052, 1.0), 0.90, 0.30, 0.38, (3.0, 150.0, 150.0)),
        "fuze_backplate": _build_brushed_dark_metal("Mat_M406_Fuze_Backplate", (0.035, 0.040, 0.048, 1.0), 0.85, 0.40, 0.44, (140.0, 140.0, 10.0)),
        "handguard_polymer": _build_handguard_polymer(hero_root), "aluminum_casing": _build_aluminum_casing(),
        "rifling_glow": _build_rifling_groove_glow(), "trigger_pin_pulse": _build_trigger_pin_pulse(),
        "copper_cup": _build_copper_cup(), "olive_grenade_body": _build_olive_grenade_body(),
        "gold_ogive_nose": _build_gold_ogive_nose(), "brass_mechanism": _build_brass_mechanism(),
        "cnc_cutaway_steel": _build_cnc_cutaway_steel(), "spring_steel": _build_spring_steel(),
        "comp_b_fill": MB.build_comp_b_fill(), "stencil_brand": _build_stencil_brand(),
        "obsidian_liner": _flat_mat("Mat_Chamber_Obsidian_Liner", (0.008, 0.008, 0.009, 1.0), 0.96, 0.02),
        "pulse_emit_amber": _build_pulse_highlight("Mat_Diegetic_Pulse_Amber", (0.38, 0.24, 0.09, 1.0), MV.AMBER_GOLD, 0.0),
        "pulse_emit_cyan": _build_pulse_highlight("Mat_Diegetic_Pulse_Cyan", (0.28, 0.62, 0.76, 1.0), MV.EMERALD_CYAN, 0.0),
        "rotor_primer_red": _build_pulse_highlight("Mat_M406_Rotor_PrimerRed", (0.76, 0.035, 0.018, 1.0), (1.0, 0.08, 0.02, 1.0), 0.38),
        **_build_env_materials(env_root), **MV.build_vfx_materials(roots),
    }

build_materials = build_all_materials
