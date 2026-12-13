"""airbag_mat_fabric.py — Nylon 6,6 weave, Hybrid-III vinyl/steel, webbing & car-paint materials (S2-27, <= 350 lines).

Every albedo here is a constant physical colour; only the REAL roughness / normal / displacement maps of the CC0 sets
(Fabric004 twill weave, Rubber004 vinyl, Metal038 steel, PaintedMetal004 clearcoat orange-peel) are used, so no source
plaid / red paint / white plastic can leak through.  The bag & webbing sample the UV set (no swimming on shape keys).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import airbag_mat_vfx as MV
from airbag_mat_pbr import _pbr_base

RGBA = MV.RGBA
NYLON_IVORY: RGBA = (0.42, 0.39, 0.34, 1.0)  # undyed Nylon 6,6 warm woven off-white (crisp 3D shadow modeling, zero whiteout!)


def _uv_vec(nt: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return tc.outputs["UV"]


def _stitch_mask(nt: Any, uv: Any, v_center: float, half_w: float, dashes: float, circ_u: float = 1.0) -> Any:
    """Dashed running-stitch line along constant-v (a sewn circle) — pure UV maths, deformation-proof."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    band = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", MV.math_n(nt, "SUBTRACT", sep.outputs["Y"], v_center)), half_w, half_w * 0.45, 0.0, 1.0)
    dash = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], dashes * 6.2832)), 0.05, 0.35, 0.0, 1.0)
    return MV.math_n(nt, "MULTIPLY", band, dash, clamp=True)


def build_nylon_airbag() -> bpy.types.Material:
    """Uncoated ripstop Nylon 6,6 cushion: Fabric004 weave + ripstop cross-grid + radial tension creases + sewn seams."""
    mat, nt, bsdf, out = _pbr_base(
        "Mat_Airbag_Nylon_66", "ambientcg", "Fabric004", scale=48.0, box=False, use_albedo=False,
        tint=NYLON_IVORY, rough_mult=1.0, rough_fb=0.84, norm_str=2.10, sheen=0.28, ao_dist=0.24, rough_range=(0.78, 0.90),
    )
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.10), (("Sheen Roughness",), 0.62)))
    uv = _uv_vec(nt)
    seam = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MAXIMUM", _stitch_mask(nt, uv, 0.50, 0.011, 140.0), _stitch_mask(nt, uv, 0.20, 0.007, 92.0)), _stitch_mask(nt, uv, 0.80, 0.007, 92.0), clamp=True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    rad_st = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 25.1327)), 0.96, 0.995, 0.0, 0.58)
    # Ripstop micro-grid + subtle radial tension crease shading across the inflated panel
    rip_u = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 580.0)), 0.82, 0.98, 0.0, 1.0)
    rip_v = MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], 440.0)), 0.82, 0.98, 0.0, 1.0)
    rip_grid = MV.math_n(nt, "MAXIMUM", rip_u, rip_v, clamp=True)
    crease = MV.noise(nt, uv, 14.0, detail=5.0, rough=0.58, dist=0.55).outputs["Fac"]
    seam_all = MV.math_n(nt, "MAXIMUM", seam, rad_st, clamp=True)
    base_in = bsdf.inputs["Base Color"]
    prev = base_in.links[0].from_socket if base_in.is_linked else None
    shaded = MV.mix_n(nt, "RGBA", MV.map_range(nt, crease, 0.25, 0.78, 0.0, 0.16, "SMOOTHSTEP"), NYLON_IVORY, (0.28, 0.26, 0.22, 1.0), a_sock=prev)
    nt.links.new(MV.mix_n(nt, "RGBA", MV.math_n(nt, "MULTIPLY", seam_all, 0.78), NYLON_IVORY, (0.20, 0.18, 0.15, 1.0), a_sock=shaded), base_in)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    n1 = MV.add_bump(nt, rip_grid, bsdf, 0.26, 0.00045, prev_n)
    n2 = MV.add_bump(nt, crease, bsdf, 0.22, 0.0022, n1)
    bump_out = MV.add_bump(nt, seam_all, bsdf, 0.85, 0.0012, n2)
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    tr.inputs["Color"].default_value = (0.40, 0.37, 0.32, 1.0)
    nt.links.new(bump_out, tr.inputs["Normal"])
    ms = nt.nodes.new("ShaderNodeMixShader")
    ms.inputs["Fac"].default_value = 0.025
    nt.links.new(bsdf.outputs["BSDF"], ms.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_tether_webbing() -> bpy.types.Material:
    """Heavier 24 mm nylon tether webbing (Fabric004 twill, stone-grey, tighter weave, UV mapped)."""
    return _pbr_base(
        "Mat_Airbag_Seam_Tether", "ambientcg", "Fabric004", scale=60.0, box=False, tint=(0.36, 0.34, 0.29, 1.0),
        rough_mult=1.0, rough_fb=0.82, norm_str=1.1, sheen=0.22, ao_dist=0.04, rough_range=(0.74, 0.88),
    )[0]


def build_vent_collar() -> bpy.types.Material:
    """Flush circular woven Nylon 6,6 exhaust port reinforcement patch matching cushion fabric."""
    return _pbr_base(
        "Mat_Airbag_Vent_Collar", "ambientcg", "Fabric004", scale=55.0, tint=(0.34, 0.31, 0.27, 1.0),
        rough_mult=1.0, rough_fb=0.84, norm_str=1.35, sheen=0.22, ao_dist=0.05, rough_range=(0.78, 0.88),
    )[0]


def build_seatbelt() -> bpy.types.Material:
    """Deep black woven 3-point automotive nylon seatbelt webbing (Rough 0.82-0.90, UV diagonal twill)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Seatbelt_Webbing", "ambientcg", "Fabric004", scale=28.0, box=False, tint=(0.009, 0.010, 0.012, 1.0),
        rough_mult=1.0, rough_fb=0.85, norm_str=0.75, sheen=0.12, ao_dist=0.06, rough_range=(0.80, 0.90),
    )
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.08),))
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value = "BANDS", "DIAGONAL", 96.0
    nt.links.new(_uv_vec(nt), wv.inputs["Vector"])
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, wv.outputs["Fac"], bsdf, 0.34, 0.0005, prev_n)
    return mat


def build_buckle_steel() -> bpy.types.Material:
    return _pbr_base(
        "Mat_Seatbelt_Buckle", "ambientcg", "Metal038", scale=10.0, tint=(0.36, 0.38, 0.42, 1.0), rough_fb=0.26,
        metallic=0.94, norm_str=0.25, aniso=0.5, ao_dist=0.02, rough_range=(0.20, 0.30),
    )[0]


def build_dummy_vinyl() -> bpy.types.Material:
    """Hybrid-III rich matte tan/ochre vinyl limbs/head: linear (0.14,0.09,0.05), Rubber004 grain, Rough 0.62."""
    mat, _, bsdf, _ = _pbr_base(
        "Mat_Dummy_Vinyl_Skin", "ambientcg", "Rubber004", scale=6.0, tint=(0.14, 0.09, 0.05, 1.0), rough_mult=1.0,
        rough_fb=0.62, norm_str=0.45, sheen=0.0, ao_dist=0.08, rough_range=(0.58, 0.66),
    )
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16),))
    return mat


def build_dummy_joint_steel() -> bpy.types.Material:
    """Hybrid-III dark charcoal torso/pelvis/joints: linear (0.03,0.032,0.036), matte vinyl/steel (Rough 0.60)."""
    mat, _, bsdf, _ = _pbr_base(
        "Mat_Dummy_Joint_Steel", "ambientcg", "Rubber004", scale=8.0, tint=(0.03, 0.032, 0.036, 1.0), rough_fb=0.60,
        metallic=0.14, norm_str=0.38, aniso=0.2, ao_dist=0.05, rough_range=(0.56, 0.64),
    )
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.16),))
    return mat


def build_dummy_fiducial() -> bpy.types.Material:
    """IIHS yellow/black quadrant target disc — object-space quadrants, matte vinyl decal."""
    mat, nt, bsdf, _ = MV.new_mat("Mat_Dummy_Fiducial_Target", principled=True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, None), sep.inputs["Vector"])
    quad = MV.math_n(nt, "GREATER_THAN", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["Z"]), 0.0)
    nt.links.new(MV.mix_n(nt, "RGBA", quad, (0.014, 0.014, 0.016, 1.0), (0.92, 0.66, 0.012, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.55), (("Coat Weight",), 0.0)))
    return mat


def build_windshield_glass() -> bpy.types.Material:
    """Thin laminated windshield: Fresnel-mixed clear/glossy (never a black solid wedge), shadow-ray bypass."""
    mat, nt, out = MV.new_mat("Mat_Sedan_Windshield_Glass")
    fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.52
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02; gl.inputs["Color"].default_value = (0.86, 0.92, 0.94, 1.0)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.90, 0.96, 0.95, 1.0)
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.math_n(nt, "MULTIPLY", fr.outputs["Fac"], 0.8, clamp=True), ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(gl.outputs["BSDF"], ms.inputs[2])
    MV.shadow_bypass(nt, ms.outputs["Shader"], out)
    return mat


def build_car_paint(name: str, tint: RGBA, scale: float, metallic: float, coat: float, wear: float, *, barrier_scuff: bool = False) -> bpy.types.Material:
    """Smooth metallic dark-blue automotive clearcoat with optional yellow/black crash-barrier impact scuff."""
    mat, nt, bsdf, _ = _pbr_base(
        name, "ambientcg", "Metal049A", scale=scale, tint=tint, rough_mult=0.65, rough_fb=0.18, metallic=metallic,
        norm_str=0.04, coat=coat, coat_rough=0.025, edge=(0.45, 0.50, 0.58, 1.0), wear_max=wear, ao_dist=0.14, rough_range=(0.14, 0.22),
    )
    if barrier_scuff and bsdf is not None:
        vec = MV.obj_vec(nt, None, (1.0, 1.0, 1.0))
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(vec, sep.inputs["Vector"])
        nose_m = MV.map_range(nt, sep.outputs["X"], -0.14, -0.02, 0.0, 1.0, "SMOOTHSTEP")
        streak = MV.map_range(nt, MV.noise(nt, MV.obj_vec(nt, None, (8.0, 26.0, 42.0)), 6.5, detail=6.0, rough=0.72).outputs["Fac"], 0.54, 0.82, 0.0, 0.72, "SMOOTHSTEP")
        scuff_fac = MV.math_n(nt, "MULTIPLY", nose_m, streak, clamp=True)
        prev_c = bsdf.inputs["Base Color"].links[0].from_socket if bsdf.inputs["Base Color"].is_linked else None
        nt.links.new(MV.mix_n(nt, "RGBA", scuff_fac, tint, (0.76, 0.56, 0.022, 1.0), a_sock=prev_c), bsdf.inputs["Base Color"])
    return mat


def build_folded_nylon_pack() -> bpy.types.Material:
    """Tightly packed off-white woven Nylon 6,6 accordion pleats (Rough 0.68, micro-weave bump + warm cavity AO)."""
    mat, nt, bsdf, _ = _pbr_base(
        "Mat_Airbag_Folded_Nylon", "ambientcg", "Fabric004", scale=38.0, box=False, use_albedo=False,
        tint=(0.30, 0.275, 0.235, 1.0), rough_mult=1.0, rough_fb=0.68, norm_str=1.65, sheen=0.32, ao_dist=0.045, rough_range=(0.64, 0.74),
    )
    MV.set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.12), (("Sheen Roughness",), 0.58)))
    uv = _uv_vec(nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs["Vector"])
    rip = MV.math_n(nt, "MAXIMUM", MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["X"], 420.0)), 0.80, 0.98, 0.0, 1.0), MV.map_range(nt, MV.math_n(nt, "SINE", MV.math_n(nt, "MULTIPLY", sep.outputs["Y"], 340.0)), 0.80, 0.98, 0.0, 1.0), clamp=True)
    prev_n = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    MV.add_bump(nt, rip, bsdf, 0.34, 0.00055, prev_n)
    return mat


def build_fabric_mats() -> dict[str, bpy.types.Material]:
    return {
        "airbag_nylon_fabric": build_nylon_airbag(), "airbag_folded_nylon": build_folded_nylon_pack(),
        "airbag_seam_tether": build_tether_webbing(), "airbag_vent_collar": build_vent_collar(),
        "seatbelt_webbing": build_seatbelt(), "seatbelt_buckle": build_buckle_steel(), "dummy_vinyl_skin": build_dummy_vinyl(),
        "dummy_joint_amber": build_dummy_joint_steel(), "dummy_fiducial_target": build_dummy_fiducial(),
        "sedan_windshield_glass": build_windshield_glass(),
        "sedan_body_paint": build_car_paint("Mat_Sedan_Body_Paint", (0.016, 0.042, 0.098, 1.0), 3.0, 0.78, 1.0, 0.0),
        "sedan_bumper_paint": build_car_paint("Mat_Sedan_Bumper_Paint", (0.016, 0.042, 0.098, 1.0), 3.0, 0.74, 0.95, 0.0, barrier_scuff=True),
    }
