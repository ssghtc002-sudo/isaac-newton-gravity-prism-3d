"""airbag_materials.py — Real 2K PBR & Automotive Teardown Materials for `how-car-airbag-works` (S2-27, <= 350 lines).

Uses verified smooth 2K CC0 PBR maps via `cc0_assets.build_pbr_material`:
`PaintedMetal004`, `Plastic012A`, `Plastic006`, `Plastic013A`, `Rubber001`, `Rubber004`,
`Metal038`, `Metal049A`, `Leather034D`, `Fabric004`, `concrete_floor_worn_001`, `concrete_wall_006`, `Concrete034`.
Exports `build_materials(local_roots=None)` merging `airbag_mat_vfx.build_vfx_materials(local_roots)`.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import airbag_mat_fabric as MF
import airbag_mat_vfx as MV
from airbag_mat_pbr import RGBA, SPEC_NEUTRAL, SPEC_STEEL, _pbr_base  # noqa: F401


def _build_vdi30_hub_polymer(coord_obj: Any) -> bpy.types.Material:
    """Pebbled VDI-30 steering-wheel hub & dashboard polymer (Plastic012A + Noise + Voronoi Smooth F1 bump)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Steering_Hub_Polymer", "ambientcg", "Plastic012A", scale=8.5,
        tint=(0.018, 0.020, 0.024, 1.0), rough_mult=1.08, rough_fb=0.52, rough_range=(0.46, 0.58), norm_str=0.45, ior=1.49, ao_dist=0.05, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 1100.0
    nt.links.new(vec, vor.inputs["Vector"])
    pebble = MV.mix_n(nt, "FLOAT", 0.50, 0.0, 1.0, a_sock=MV.noise(nt, vec, 560.0, 7.0, 0.62).outputs["Fac"], b_sock=vor.outputs["Distance"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, pebble, bsdf, strength=0.30, distance=0.0005, normal_in=prev_n)
    return mat


def _build_corrugated_srs_loom(coord_obj: Any) -> bpy.types.Material:
    """Realistic safety-yellow corrugated automotive SRS wiring loom (Plastic012A + transverse loom ribs)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_SRS_Yellow_Harness", "ambientcg", "Plastic012A", scale=14.0,
        tint=(0.74, 0.50, 0.012, 1.0), rough_mult=1.0, rough_fb=0.44, rough_range=(0.36, 0.50), norm_str=0.30, coat=0.18, ao_dist=0.03, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value = 95.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.52, 0.0012, prev_n)
    return mat


def _build_inflator_wire_mesh(coord_obj: Any) -> bpy.types.Material:
    """Braided stainless-steel wire cooling filter mesh (Metal038 + orthogonal wire weave bump)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Inflator_Wire_Mesh", "ambientcg", "Metal038", scale=14.0,
        tint=(0.32, 0.34, 0.38, 1.0), rough_mult=1.12, rough_fb=0.30, metallic=0.94,
        norm_str=0.45, aniso=0.50, edge=(0.62, 0.65, 0.70, 1.0), wear_max=0.18, ao_dist=0.02, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wy.wave_type, wy.bands_direction = "BANDS", "X", "BANDS", "Z"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = 95.0
    nt.links.new(vec, wx.inputs["Vector"])
    nt.links.new(vec, wy.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "MAXIMUM", wx.outputs["Fac"], wy.outputs["Fac"], clamp=True), bsdf, 0.48, 0.0009, prev_n)
    return mat


def _build_radiator_fins(coord_obj: Any) -> bpy.types.Material:
    """Finned metallic aluminum automotive radiator core with crisp horizontal louver relief & oil grime."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Radiator_Alu_Fins", "polyhaven", "metal_plate", scale=6.0,
        tint=(0.24, 0.26, 0.29, 1.0), rough_mult=1.0, rough_fb=0.30, metallic=0.94,
        norm_str=0.45, aniso=0.58, rough_range=(0.24, 0.36), oil_grime=0.28, use_albedo=True, ao_dist=0.05, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "Z"
    wv.inputs["Scale"].default_value = 76.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.62, 0.0014, prev_n)
    return mat


def _build_mems_pcb(coord_obj: Any) -> bpy.types.Material:
    """Emerald FR-4 silicon MEMS accelerometer PCB with micro-circuit trace relief."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MEMS_PCB_Board", principled=True)
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction = "BANDS", "X"
    wx.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value = 48.0, 0.6
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wx.inputs["Vector"])
    trace = MV.map_range(nt, wx.outputs["Fac"], 0.72, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", trace, (0.014, 0.115, 0.064, 1.0), (0.036, 0.210, 0.115, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.08), (("Roughness",), 0.24), (("Coat Weight",), 0.68), (("Coat Roughness",), 0.10)))
    MV.add_bump(nt, trace, bsdf, 0.16, 0.0004)
    return mat


def _build_mems_gold_traces(coord_obj: Any) -> bpy.types.Material:
    """Immersion-gold MEMS comb traces & pads with animatable Beat-1B electric highlight."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_MEMS_Gold_Traces", "ambientcg", "Metal049A", scale=12.0,
        tint=(0.95, 0.72, 0.24, 1.0), rough_mult=0.65, rough_fb=0.14, metallic=0.98, norm_str=0.25, aniso=0.35, ao_dist=0.01, coord_obj=coord_obj,
    )
    bsdf.inputs["Emission Color"].default_value = MV.CYAN_ELECTRIC
    nt.links.new(MV.val_node(nt, "MEMS_Trace_Glow", 0.0), bsdf.inputs["Emission Strength"])
    return mat


def _build_nan3_pellets(coord_obj: Any) -> bpy.types.Material:
    """Pressed matte dark-grey NaN3 solid propellant tablets (0.055,0.055,0.060) with Beat-2B ignition heat."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_NaN3_Pellets", "ambientcg", "Plastic013A", scale=18.0,
        tint=(0.055, 0.055, 0.060, 1.0), rough_mult=1.5, rough_fb=0.85, rough_range=(0.82, 0.90), norm_str=0.45, ao_dist=0.015, coord_obj=coord_obj,
    )
    grain = MV.noise(nt, MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), 260.0, 6.0, 0.72).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, grain, bsdf, 0.28, 0.0006, prev_n)
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.01), (("Specular IOR Level", "Specular"), 0.08)))
    bsdf.inputs["Emission Color"].default_value = MV.AMBER_DEEP
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Pellet_Heat", 0.0), MV.map_range(nt, grain, 0.25, 0.85, 0.55, 1.45)), bsdf.inputs["Emission Strength"])
    return mat


def _build_interior_carpet(coord_obj: Any) -> bpy.types.Material:
    """Deep dark charcoal tufted automotive carpet pile (albedo <= 0.012, Rough 0.94, Spec 0.04)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Interior_Dark_Trim", "ambientcg", "Fabric004", scale=16.0,
        tint=(0.008, 0.009, 0.011, 1.0), rough_mult=1.0, rough_fb=0.94, rough_range=(0.91, 0.97),
        metallic=0.0, norm_str=0.58, ao_dist=0.18, coord_obj=coord_obj,
    )
    pile = MV.noise(nt, MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), 880.0, 8.0, 0.72).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, pile, bsdf, 0.28, 0.0008, prev_n)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.04),))
    return mat


def _build_seat_leather(coord_obj: Any) -> bpy.types.Material:
    """Gritty dark stitched automotive bucket-seat leather (Leather034D + Voronoi F1 grain, Rough 0.48-0.62)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Bucket_Seat_Leather", "ambientcg", "Leather034D", scale=7.0,
        tint=(0.015, 0.016, 0.019, 1.0), rough_mult=1.0, rough_fb=0.54, rough_range=(0.48, 0.62),
        norm_str=0.65, sheen=0.04, ao_dist=0.16, coord_obj=coord_obj,
    )
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 390.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), vor.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, vor.outputs["Distance"], bsdf, 0.26, 0.0005, prev_n)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.34),))
    return mat


def _build_epdm_hose(coord_obj: Any) -> bpy.types.Material:
    """Ribbed matte black EPDM radiator & wiring-loom rubber hose (Rubber001 + transverse ribs)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Engine_Hose_Rubber", "ambientcg", "Rubber001", scale=10.0,
        tint=(0.014, 0.015, 0.017, 1.0), rough_mult=1.0, rough_fb=0.74, rough_range=(0.66, 0.82), norm_str=0.50, ao_dist=0.06, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "X", 85.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.32, 0.0009, prev_n)
    return mat


def _build_barrier_chevron(coord_obj: Any) -> bpy.types.Material:
    """IIHS concrete crash barrier with 45-deg yellow/black hazard chevrons over concrete_wall_006."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Barrier_Concrete_Chevron", "polyhaven", "concrete_wall_006", scale=0.85,
        tint=(0.90, 0.90, 0.90, 1.0), rough_mult=1.05, rough_fb=0.58, norm_str=0.65, ao_dist=0.22, use_albedo=True, coord_obj=coord_obj,
    )
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    diag = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", sep.outputs["Y"], sep.outputs["Z"]), MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 0.35))
    is_yel = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", diag, 11.5)), -0.04, 0.04, 0.0, 1.0)
    paint = MV.mix_n(nt, "RGBA", is_yel, (0.018, 0.020, 0.024, 1.0), (0.90, 0.68, 0.016, 1.0))
    base_inp = bsdf.inputs["Base Color"]
    prev_col = base_inp.links[0].from_socket if base_inp.is_linked else None
    if prev_col is not None:
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.inputs[0].default_value = "RGBA", "MULTIPLY", 0.88
        nt.links.new(paint, mx.inputs[6]); nt.links.new(prev_col, mx.inputs[7]); nt.links.new(mx.outputs[2], base_inp)
    else:
        nt.links.new(paint, base_inp)
    return mat


def _build_brand_stencil(coord_obj: Any) -> bpy.types.Material:
    """Physical non-emissive 'SRS // GOYAL S MO' embossed hub & sled stencil (Emission = 0.0)."""
    mat, _, bsdf, _ = _pbr_base(
        "Mat_Brand_Hub_Stencil", "ambientcg", "Plastic013A", scale=10.0,
        tint=(0.64, 0.67, 0.72, 1.0), rough_mult=0.95, rough_fb=0.40, metallic=0.14, norm_str=0.22, ao_dist=0.02, coord_obj=coord_obj,
    )
    MV.set_bsdf(bsdf, ((("Emission Strength",), 0.0), (("Emission Color",), (0.0, 0.0, 0.0, 1.0))))
    return mat


def _build_emissive_lamp(name: str, color: RGBA, strength: float) -> bpy.types.Material:
    mat, nt, out = MV.new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = color, float(strength)
    MV.shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all PBR + automotive teardown + VFX materials for `how-car-airbag-works`."""
    r_env = MV.pick_root(local_roots, "env", "lab", "hero")
    mats: dict[str, bpy.types.Material] = {
        "sedan_tire_rubber": _pbr_base("Mat_Sedan_Tire_Rubber", "ambientcg", "Rubber001", scale=4.5, tint=(0.016, 0.017, 0.019, 1.0), rough_mult=1.08, rough_fb=0.76, rough_range=(0.70, 0.84), norm_str=0.72, coord_obj=None)[0],
        "steering_hub_polymer": _build_vdi30_hub_polymer(None),
        "steering_rim_leather": _pbr_base("Mat_Steering_Rim_Leather", "ambientcg", "Leather034D", scale=14.0, tint=(0.016, 0.018, 0.020, 1.0), rough_mult=1.0, rough_fb=0.56, rough_range=(0.48, 0.62), norm_str=0.68, sheen=0.04, ao_dist=0.04, coord_obj=None)[0],
        "bucket_seat_leather": _build_seat_leather(None),
        "interior_dark_trim": _build_interior_carpet(None),
        "gloss_bezel_black": _pbr_base("Mat_Gloss_Bezel_Black", "ambientcg", "Plastic006", scale=8.0, tint=(0.015, 0.017, 0.020, 1.0), rough_mult=0.52, rough_fb=0.18, norm_str=0.20, coat=0.80, coat_rough=0.06, coord_obj=None)[0],
        "brand_hub_stencil": _build_brand_stencil(None),
        "inflator_brushed_stainless": _pbr_base("Mat_Inflator_Brushed_Stainless", "ambientcg", "Metal038", scale=9.0, tint=(0.18, 0.20, 0.23, 1.0), rough_mult=1.0, rough_fb=0.26, metallic=0.95, norm_str=0.45, aniso=0.62, rough_range=(0.22, 0.32), edge=(0.56, 0.60, 0.66, 1.0), wear_max=0.20, oil_grime=0.16, use_albedo=True, ao_dist=0.03, coord_obj=None)[0],
        "inflator_wire_mesh": _build_inflator_wire_mesh(None),
        "cnc_machined_steel": _pbr_base("Mat_CNC_Machined_Steel", "ambientcg", "Metal038", scale=7.0, tint=(0.26, 0.28, 0.32, 1.0), rough_mult=1.0, rough_fb=0.24, metallic=0.95, norm_str=0.42, aniso=0.58, rough_range=(0.22, 0.34), edge=(0.64, 0.68, 0.74, 1.0), wear_max=0.24, oil_grime=0.22, use_albedo=True, ao_dist=0.04, coord_obj=None)[0],
        "cutaway_section_rim": _pbr_base("Mat_Cutaway_Section_Rim", "ambientcg", "Metal038", scale=10.0, tint=(0.26, 0.28, 0.31, 1.0), rough_mult=1.0, rough_fb=0.26, metallic=0.92, norm_str=0.26, aniso=0.52, rough_range=(0.22, 0.32), ao_dist=0.02, coord_obj=None)[0],
        "sled_forged_steel": _pbr_base("Mat_Sled_Forged_Steel", "polyhaven", "metal_plate_02", scale=2.8, tint=(0.14, 0.15, 0.17, 1.0), rough_mult=1.0, rough_fb=0.32, metallic=0.90, norm_str=0.54, aniso=0.45, rough_range=(0.26, 0.40), edge=(0.48, 0.52, 0.58, 1.0), wear_max=0.26, oil_grime=0.34, use_albedo=True, ao_dist=0.12, coord_obj=None)[0],
        "engine_cast_aluminum": _pbr_base("Mat_Engine_Cast_Alu", "polyhaven", "metal_plate", scale=4.2, tint=(0.34, 0.36, 0.40, 1.0), rough_mult=1.0, rough_fb=0.34, metallic=0.93, norm_str=0.62, aniso=0.36, rough_range=(0.26, 0.42), edge=(0.72, 0.76, 0.82, 1.0), wear_max=0.30, oil_grime=0.38, use_albedo=True, ao_dist=0.10, coord_obj=None)[0],
        "engine_valve_red": _pbr_base("Mat_Engine_Valve_Red", "ambientcg", "Metal038", scale=6.0, tint=(0.28, 0.018, 0.014, 1.0), rough_mult=0.90, rough_fb=0.26, metallic=0.78, norm_str=0.18, coat=0.62, coat_rough=0.08, rough_range=(0.22, 0.32), edge=(0.55, 0.25, 0.20, 1.0), wear_max=0.16, ao_dist=0.06, coord_obj=None)[0],
        "engine_hose_rubber": _build_epdm_hose(None),
        "radiator_alu_fins": _build_radiator_fins(None),
        "srs_yellow_harness": _build_corrugated_srs_loom(None),
        "battery_red_cable": _pbr_base("Mat_Battery_Red_Cable", "ambientcg", "Rubber001", scale=12.0, tint=(0.45, 0.022, 0.016, 1.0), rough_mult=0.95, rough_fb=0.46, norm_str=0.30, ao_dist=0.03, coord_obj=None)[0],
        "dash_cluster_glow": _build_emissive_lamp("Mat_Dash_Cluster_Glow", (0.28, 0.84, 1.00, 1.0), 4.2),
        "dash_srs_lamp": _build_emissive_lamp("Mat_Dash_SRS_Lamp", (1.00, 0.16, 0.04, 1.0), 6.0),
        "mems_pcb_board": _build_mems_pcb(None),
        "mems_gold_traces": _build_mems_gold_traces(None),
        "mems_silicon_die": _pbr_base("Mat_MEMS_Silicon_Die", "ambientcg", "Plastic006", scale=14.0, tint=(0.06, 0.09, 0.14, 1.0), rough_mult=0.32, rough_fb=0.08, metallic=0.72, norm_str=0.12, coat=0.90, coat_rough=0.03, coord_obj=None)[0],
        "copper_squib_leads": _pbr_base("Mat_Copper_Squib_Leads", "ambientcg", "Metal038", scale=12.0, tint=(0.86, 0.42, 0.20, 1.0), rough_mult=0.72, rough_fb=0.18, metallic=0.97, norm_str=0.28, aniso=0.45, coord_obj=None)[0],
        "nan3_pellets": _build_nan3_pellets(None),
        "lab_epoxy_floor": _pbr_base("Mat_Lab_Epoxy_Floor", "polyhaven", "concrete_floor_worn_001", scale=0.42, tint=(0.42, 0.44, 0.48, 1.0), rough_mult=0.82, rough_fb=0.40, norm_str=0.46, coat=0.26, coat_rough=0.20, ao_dist=0.28, use_albedo=True, coord_obj=r_env)[0],
        "lab_clinical_wall": _pbr_base("Mat_Lab_Clinical_Wall", "ambientcg", "Concrete034", scale=0.38, tint=(0.50, 0.52, 0.56, 1.0), rough_mult=1.05, rough_fb=0.72, norm_str=0.36, ao_dist=0.35, use_albedo=True, coord_obj=r_env)[0],
        "barrier_concrete_chevron": _build_barrier_chevron(r_env),
        "barrier_concrete_raw": _pbr_base("Mat_Barrier_Concrete_Raw", "polyhaven", "concrete_wall_006", scale=0.70, tint=(0.54, 0.56, 0.59, 1.0), rough_mult=1.08, rough_fb=0.72, norm_str=0.65, ao_dist=0.24, use_albedo=True, coord_obj=r_env)[0],
        "floor_tape_yellow": _pbr_base("Mat_Floor_Tape_Yellow", "ambientcg", "Plastic013A", scale=3.0, tint=(0.88, 0.66, 0.016, 1.0), rough_mult=0.92, rough_fb=0.42, norm_str=0.18, coord_obj=r_env)[0],
        "floor_tape_black": _pbr_base("Mat_Floor_Tape_Black", "ambientcg", "Plastic013A", scale=3.0, tint=(0.018, 0.020, 0.024, 1.0), rough_mult=0.92, rough_fb=0.42, norm_str=0.18, coord_obj=r_env)[0],
        "lab_gantry_steel": _pbr_base("Mat_Lab_Gantry_Steel", "ambientcg", "Metal049A", scale=1.5, tint=(0.18, 0.20, 0.23, 1.0), rough_mult=0.90, rough_fb=0.34, metallic=0.72, norm_str=0.28, coord_obj=r_env)[0],
        "lab_fluorescent_emit": _build_emissive_lamp("Mat_Lab_Fluorescent_Emit", (0.96, 0.98, 1.00, 1.0), 5.0),
    }
    mats.update(MF.build_fabric_mats())
    mats.update(MV.build_vfx_materials(local_roots))
    for _m in mats.values():
        if _m is not None:
            _m.use_fake_user = True
    return mats


build_all_materials = build_materials
