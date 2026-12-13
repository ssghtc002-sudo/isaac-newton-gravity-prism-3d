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
    """Dark charcoal pebbled VDI-30 dashboard, binnacle & hub polymer (linear 0.012, Rough 0.48-0.54, Spec 0.20, 0.0004m grain)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Steering_Hub_Polymer", "ambientcg", "Plastic012A", scale=14.0,
        tint=(0.011, 0.012, 0.015, 1.0), rough_mult=1.0, rough_fb=0.52, rough_range=(0.48, 0.56), norm_str=0.58, ior=1.49, ao_dist=0.14, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "SMOOTH_F1", 320.0
    nt.links.new(vec, vor.inputs["Vector"])
    pebble = MV.mix_n(nt, "FLOAT", 0.55, 0.0, 1.0, a_sock=MV.noise(nt, vec, 220.0, 7.0, 0.66).outputs["Fac"], b_sock=vor.outputs["Distance"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    n1 = MV.add_bump(nt, pebble, bsdf, strength=0.52, distance=0.0004, normal_in=prev_n)
    MV.add_bump(nt, MV.noise(nt, vec, 720.0, 6.0, 0.62).outputs["Fac"], bsdf, strength=0.24, distance=0.00025, normal_in=n1)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.20), (("Coat Weight",), 0.0), (("Sheen Weight",), 0.0)))
    return mat


def _build_corrugated_srs_loom(coord_obj: Any) -> bpy.types.Material:
    """Safety-yellow corrugated automotive SRS wiring conduit with deep transverse rib AO & bump."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_SRS_Yellow_Harness", "ambientcg", "Plastic012A", scale=14.0,
        tint=(0.72, 0.48, 0.010, 1.0), rough_mult=1.0, rough_fb=0.44, rough_range=(0.36, 0.52), norm_str=0.30, coat=0.14, ao_dist=0.04, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value = 115.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_c = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, wv.outputs["Fac"], 0.10, 0.65, 0.0, 1.0, "SMOOTHSTEP"), (0.28, 0.17, 0.004, 1.0), (0.72, 0.48, 0.010, 1.0), b_sock=prev_c), bsdf.inputs["Base Color"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.68, 0.0014, prev_n)
    return mat


def _build_inflator_wire_mesh(coord_obj: Any) -> bpy.types.Material:
    """Woven stainless-steel slag filter mesh (Metal038 + crisp orthogonal wire weave bump)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Inflator_Wire_Mesh", "ambientcg", "Metal038", scale=14.0,
        tint=(0.28, 0.30, 0.34, 1.0), rough_mult=1.10, rough_fb=0.30, metallic=0.95,
        norm_str=0.45, aniso=0.52, edge=(0.58, 0.62, 0.68, 1.0), wear_max=0.18, ao_dist=0.025, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wy.wave_type, wy.bands_direction = "BANDS", "X", "BANDS", "Z"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = 110.0
    nt.links.new(vec, wx.inputs["Vector"]); nt.links.new(vec, wy.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "MAXIMUM", wx.outputs["Fac"], wy.outputs["Fac"], clamp=True), bsdf, 0.56, 0.0009, prev_n)
    return mat


def _build_radiator_fins(coord_obj: Any) -> bpy.types.Material:
    """Weathered metallic aluminum automotive radiator core with crisp horizontal louver relief."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Radiator_Alu_Fins", "ambientcg", "Metal038", scale=9.0,
        tint=(0.20, 0.22, 0.25, 1.0), rough_mult=1.0, rough_fb=0.30, metallic=0.94,
        norm_str=0.38, aniso=0.58, rough_range=(0.24, 0.36), oil_grime=0.24, ao_dist=0.06, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "Z", 88.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.65, 0.0014, prev_n)
    return mat


def _build_brushed_machined_steel(name: str, tint: RGBA, coord_obj: Any, rough_fb: float = 0.22, rough_range: tuple[float, float] = (0.18, 0.26), metallic: float = 0.94, grime: float = 0.06) -> bpy.types.Material:
    """Precision lathe-brushed machined steel (Metallic 0.92-0.95, crisp directional anisotropy)."""
    mat, nt, bsdf, _ = _pbr_base(
        name, "ambientcg", "Metal038", scale=10.0, tint=tint, rough_mult=1.0, rough_fb=rough_fb,
        metallic=metallic, norm_str=0.32, aniso=0.68, rough_range=rough_range,
        edge=(min(0.85, tint[0] * 1.45), min(0.88, tint[1] * 1.45), min(0.92, tint[2] * 1.45), 1.0),
        wear_max=0.14, oil_grime=grime, ao_dist=0.035, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 180.0, 1.4
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.18, 0.00035, prev_n)
    return mat


def _build_brake_rotor_steel() -> bpy.types.Material:
    """Cross-drilled anisotropic lathe-turned steel brake rotor with radial brake-pad score rings."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Brake_Rotor_Steel", "ambientcg", "Metal049A", scale=12.0,
        tint=(0.46, 0.48, 0.52, 1.0), rough_mult=0.85, rough_fb=0.19, metallic=0.97,
        norm_str=0.18, aniso=0.86, rough_range=(0.15, 0.24), oil_grime=0.12, ao_dist=0.04, coord_obj=None,
    )
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, None, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    rad = MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), MV.math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    grooves = MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", rad, 620.0))
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, grooves, bsdf, 0.28, 0.0004, prev_n)
    return mat


def _build_braided_steel_line(coord_obj: Any) -> bpy.types.Material:
    """Automotive stainless-steel braided fuel/brake hose & sensor harness sleeve."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Braided_Steel_Line", "ambientcg", "Metal049A", scale=12.0,
        tint=(0.34, 0.36, 0.40, 1.0), rough_mult=1.0, rough_fb=0.28, metallic=0.94,
        norm_str=0.28, aniso=0.55, rough_range=(0.22, 0.34), oil_grime=0.14, ao_dist=0.03, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    w1, w2 = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    w1.wave_type, w1.bands_direction, w2.wave_type, w2.bands_direction = "BANDS", "DIAGONAL", "BANDS", "X"
    w1.inputs["Scale"].default_value, w2.inputs["Scale"].default_value = 140.0, 140.0
    nt.links.new(vec, w1.inputs["Vector"]); nt.links.new(vec, w2.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, MV.math_n(nt, "MAXIMUM", w1.outputs["Fac"], w2.outputs["Fac"], clamp=True), bsdf, 0.54, 0.0008, prev_n)
    return mat


def _build_mems_pcb(coord_obj: Any) -> bpy.types.Material:
    """Dark emerald FR-4 silicon MEMS accelerometer PCB with micro-circuit trace relief."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_MEMS_PCB_Board", principled=True)
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction = "BANDS", "X"
    wx.inputs["Scale"].default_value, wx.inputs["Distortion"].default_value = 54.0, 0.4
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wx.inputs["Vector"])
    trace = MV.map_range(nt, wx.outputs["Fac"], 0.74, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "RGBA", trace, (0.007, 0.075, 0.036, 1.0), (0.022, 0.145, 0.072, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.10), (("Roughness",), 0.22), (("Coat Weight",), 0.74), (("Coat Roughness",), 0.08)))
    MV.add_bump(nt, trace, bsdf, 0.18, 0.0004)
    return mat


def _build_mems_gold_traces(coord_obj: Any) -> bpy.types.Material:
    """Immersion-gold MEMS comb traces & pads with animatable Beat-1B gold-amber trigger circuit highlight."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_MEMS_Gold_Traces", "ambientcg", "Metal049A", scale=12.0,
        tint=(0.95, 0.72, 0.20, 1.0), rough_mult=0.65, rough_fb=0.16, metallic=0.98, norm_str=0.25, aniso=0.35, ao_dist=0.01, coord_obj=coord_obj,
    )
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.58, 0.03, 1.0)
    nt.links.new(MV.val_node(nt, "MEMS_Trace_Glow", 0.0), bsdf.inputs["Emission Strength"])
    return mat


def _build_nan3_pellets(coord_obj: Any) -> bpy.types.Material:
    """Charred dark-anthracite NaN3 propellant tablets splitting with glowing molten amber cracks at ignition."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_NaN3_Pellets", "ambientcg", "Plastic013A", scale=20.0,
        tint=(0.011, 0.011, 0.013, 1.0), rough_mult=1.5, rough_fb=0.90, rough_range=(0.86, 0.94), norm_str=0.52, ao_dist=0.018, coord_obj=coord_obj,
    )
    vec = MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0))
    grain = MV.noise(nt, vec, 280.0, 6.0, 0.74).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 340.0
    nt.links.new(vec, vor.inputs["Vector"])
    cracks = MV.map_range(nt, vor.outputs["Distance"], 0.0, 0.16, 1.0, 0.0, "SMOOTHSTEP")
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    n1 = MV.add_bump(nt, grain, bsdf, 0.34, 0.0006, prev_n)
    MV.add_bump(nt, cracks, bsdf, -0.45, 0.0008, n1)
    MV.set_bsdf(bsdf, ((("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.05)))
    bsdf.inputs["Emission Color"].default_value = (1.00, 0.24, 0.003, 1.0)
    em_mask = MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", cracks, 1.65), MV.math_n(nt, "MULTIPLY", grain, 0.18))
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.val_node(nt, "Pellet_Heat", 0.0), em_mask), bsdf.inputs["Emission Strength"])
    return mat


def _build_interior_carpet(coord_obj: Any) -> bpy.types.Material:
    """Deep dark charcoal tufted automotive carpet pile (albedo <= 0.010, Rough 0.95, Spec 0.03)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Interior_Dark_Trim", "ambientcg", "Fabric004", scale=18.0,
        tint=(0.007, 0.008, 0.010, 1.0), rough_mult=1.0, rough_fb=0.95, rough_range=(0.92, 0.98),
        metallic=0.0, norm_str=0.58, ao_dist=0.18, coord_obj=coord_obj,
    )
    pile = MV.noise(nt, MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), 920.0, 8.0, 0.74).outputs["Fac"]
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, pile, bsdf, 0.30, 0.0008, prev_n)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.03),))
    return mat


def _build_seat_leather(coord_obj: Any) -> bpy.types.Material:
    """Gritty dark stitched automotive bucket-seat leather (Leather034D + Voronoi F1 grain, Rough 0.48-0.62)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Bucket_Seat_Leather", "ambientcg", "Leather034D", scale=7.0,
        tint=(0.014, 0.015, 0.018, 1.0), rough_mult=1.0, rough_fb=0.54, rough_range=(0.48, 0.62),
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
    """Dark ribbed matte EPDM radiator, fuel & serpentine belt rubber (linear 0.014, Rough 0.68, crisp transverse ribs)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Engine_Hose_Rubber", "ambientcg", "Rubber001", scale=10.0,
        tint=(0.014, 0.014, 0.017, 1.0), rough_mult=1.0, rough_fb=0.68, rough_range=(0.64, 0.74), norm_str=0.58, ao_dist=0.08, coord_obj=coord_obj,
    )
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "X", 115.0
    nt.links.new(MV.obj_vec(nt, coord_obj, (1.0, 1.0, 1.0)), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.44, 0.0011, prev_n)
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.14),))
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


def _build_headlight_glass() -> bpy.types.Material:
    """Clear polycarbonate headlight lens (TIR-proof Fresnel + shadow bypass)."""
    mat, nt, out = MV.new_mat("Mat_Headlight_Polycarb_Glass")
    fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.58
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.020; gl.inputs["Color"].default_value = (0.94, 0.97, 1.00, 1.0)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.95, 0.98, 1.00, 1.0)
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.map_range(nt, fr.outputs["Fac"], 0.0, 1.0, 0.08, 0.88, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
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
    tire_m, t_nt, tire_bsdf, _ = _pbr_base("Mat_Sedan_Tire_Rubber", "ambientcg", "Rubber001", scale=6.5, tint=(0.0065, 0.0070, 0.0078, 1.0), rough_mult=1.0, rough_fb=0.72, rough_range=(0.68, 0.78), norm_str=0.78, ao_dist=0.18, coord_obj=None)
    MV.set_bsdf(tire_bsdf, ((("Specular IOR Level", "Specular"), 0.10),))
    prev_tn = tire_bsdf.inputs["Normal"].links[0].from_socket if tire_bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(t_nt, MV.noise(t_nt, MV.obj_vec(t_nt, None, (1.0, 1.0, 1.0)), 420.0, 6.0, 0.68).outputs["Fac"], tire_bsdf, 0.28, 0.0007, prev_tn)

    cast_m, c_nt, cast_bsdf, _ = _pbr_base("Mat_Engine_Cast_Alu", "ambientcg", "Metal049A", scale=8.0, tint=(0.058, 0.064, 0.072, 1.0), rough_mult=1.0, rough_fb=0.42, metallic=0.88, norm_str=0.56, aniso=0.28, rough_range=(0.34, 0.48), edge=(0.28, 0.31, 0.36, 1.0), wear_max=0.22, oil_grime=0.52, ao_dist=0.18, coord_obj=None)
    prev_cn = cast_bsdf.inputs["Normal"].links[0].from_socket if cast_bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(c_nt, MV.noise(c_nt, MV.obj_vec(c_nt, None, (1.0, 1.0, 1.0)), 460.0, 8.0, 0.72).outputs["Fac"], cast_bsdf, 0.36, 0.0008, prev_cn)

    rim_m, _, rim_bsdf, _ = _pbr_base("Mat_Steering_Rim_Leather", "ambientcg", "Leather034D", scale=16.0, tint=(0.011, 0.011, 0.014, 1.0), rough_mult=1.0, rough_fb=0.56, rough_range=(0.52, 0.62), norm_str=0.78, sheen=0.0, ao_dist=0.08, coord_obj=None)
    MV.set_bsdf(rim_bsdf, ((("Specular IOR Level", "Specular"), 0.16), (("Coat Weight",), 0.0)))

    mats: dict[str, bpy.types.Material] = {
        "sedan_tire_rubber": tire_m,
        "alloy_wheel_metal": _build_brushed_machined_steel("Mat_Alloy_Wheel_Metal", (0.64, 0.68, 0.74, 1.0), None, rough_fb=0.24, rough_range=(0.20, 0.28), metallic=0.94, grime=0.05),
        "brake_rotor_steel": _build_brake_rotor_steel(),
        "headlight_polycarb_glass": _build_headlight_glass(),
        "braided_steel_line": _build_braided_steel_line(None),
        "steering_hub_polymer": _build_vdi30_hub_polymer(None),
        "steering_rim_leather": rim_m,
        "column_dark_steel": _build_brushed_machined_steel("Mat_Column_Dark_Steel", (0.055, 0.060, 0.068, 1.0), None, rough_fb=0.30, rough_range=(0.26, 0.34), metallic=0.88, grime=0.28),
        "bucket_seat_leather": _build_seat_leather(None),
        "interior_dark_trim": _build_interior_carpet(None),
        "gloss_bezel_black": _pbr_base("Mat_Gloss_Bezel_Black", "ambientcg", "Plastic006", scale=8.0, tint=(0.008, 0.009, 0.011, 1.0), rough_mult=0.55, rough_fb=0.20, norm_str=0.20, coat=0.65, coat_rough=0.08, coord_obj=None)[0],
        "brand_hub_stencil": _build_brand_stencil(None),
        "inflator_brushed_stainless": _build_brushed_machined_steel("Mat_Inflator_Brushed_Stainless", (0.44, 0.47, 0.52, 1.0), None, rough_fb=0.22),
        "inflator_wire_mesh": _build_inflator_wire_mesh(None),
        "cnc_machined_steel": _build_brushed_machined_steel("Mat_CNC_Machined_Steel", (0.36, 0.39, 0.44, 1.0), None, rough_fb=0.23),
        "cutaway_section_rim": _pbr_base("Mat_Cutaway_Section_Rim", "ambientcg", "Metal038", scale=10.0, tint=(0.30, 0.33, 0.38, 1.0), rough_mult=1.0, rough_fb=0.24, metallic=0.94, norm_str=0.24, aniso=0.55, rough_range=(0.18, 0.28), ao_dist=0.02, coord_obj=None)[0],
        "sled_forged_steel": _pbr_base("Mat_Sled_Forged_Steel", "ambientcg", "Metal046B", scale=4.8, tint=(0.048, 0.054, 0.064, 1.0), rough_mult=1.0, rough_fb=0.38, metallic=0.88, norm_str=0.46, aniso=0.44, rough_range=(0.32, 0.46), edge=(0.28, 0.31, 0.36, 1.0), wear_max=0.22, oil_grime=0.38, ao_dist=0.16, coord_obj=None)[0],
        "engine_cast_aluminum": cast_m,
        "engine_valve_cover_dark": _pbr_base("Mat_Engine_Valve_Cover_Dark", "ambientcg", "Metal046B", scale=7.0, tint=(0.036, 0.039, 0.046, 1.0), rough_mult=1.0, rough_fb=0.32, metallic=0.82, norm_str=0.34, coat=0.22, coat_rough=0.14, rough_range=(0.26, 0.38), edge=(0.22, 0.24, 0.28, 1.0), wear_max=0.18, oil_grime=0.26, ao_dist=0.10, coord_obj=None)[0],
        "mems_anodized_housing": _build_brushed_machined_steel("Mat_MEMS_Anodized_Housing", (0.055, 0.062, 0.074, 1.0), None, rough_fb=0.24, rough_range=(0.20, 0.28), metallic=0.94, grime=0.06),
        "engine_valve_red": _pbr_base("Mat_Engine_Valve_Red", "ambientcg", "Metal038", scale=6.0, tint=(0.36, 0.012, 0.009, 1.0), rough_mult=0.85, rough_fb=0.22, metallic=0.48, norm_str=0.14, coat=0.90, coat_rough=0.04, rough_range=(0.18, 0.28), edge=(0.56, 0.22, 0.18, 1.0), wear_max=0.12, ao_dist=0.06, coord_obj=None)[0],
        "engine_hose_rubber": _build_epdm_hose(None),
        "radiator_alu_fins": _build_radiator_fins(None),
        "srs_yellow_harness": _build_corrugated_srs_loom(None),
        "battery_red_cable": _pbr_base("Mat_Battery_Red_Cable", "ambientcg", "Rubber001", scale=12.0, tint=(0.38, 0.018, 0.014, 1.0), rough_mult=0.95, rough_fb=0.48, norm_str=0.30, ao_dist=0.03, coord_obj=None)[0],
        "dash_cluster_glow": _build_emissive_lamp("Mat_Dash_Cluster_Glow", (0.14, 0.88, 1.00, 1.0), 6.5),
        "dash_srs_lamp": _build_emissive_lamp("Mat_Dash_SRS_Lamp", (1.00, 0.16, 0.04, 1.0), 6.0),
        "mems_pcb_board": _build_mems_pcb(None),
        "mems_gold_traces": _build_mems_gold_traces(None),
        "mems_silicon_die": _pbr_base("Mat_MEMS_Silicon_Die", "ambientcg", "Plastic006", scale=14.0, tint=(0.04, 0.07, 0.12, 1.0), rough_mult=0.30, rough_fb=0.07, metallic=0.78, norm_str=0.12, coat=0.92, coat_rough=0.03, coord_obj=None)[0],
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
