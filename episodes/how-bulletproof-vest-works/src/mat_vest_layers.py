"""
mat_vest_layers.py — Ballistic Armor Layer PBR Shaders for `how-bulletproof-vest-works`:
  - Crisp matte charcoal-black 1000D ballistic Cordura tactical vest shell (Layer 1)
  - High-detail criss-cross woven golden Kevlar aramid sheets (Layers 2-4), braided catch net (Layer 5) & strands
  - Micro-cellular closed-cell EVA trauma foam pad (Layer 6)
"""
from __future__ import annotations

from pathlib import Path
import sys
import bpy

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_helpers import _mix_rgba, _new_mat, _set_bsdf  # noqa: E402


def build_outer_nylon_material(name: str = "Mat_Layer_OuterNylon") -> bpy.types.Material:
    """Layer 1: Crisp deep-black 1000D ballistic Cordura tactical vest shell with weave & crevice AO."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1160, 0)

    # True orthogonal 1000D ballistic Cordura warp (Y) + weft (Z) basket-weave in local Object space
    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.location = (-900, 160)
    w1.wave_type = "BANDS"
    w1.bands_direction = "Y"
    w1.wave_profile = "SIN"
    w1.inputs["Scale"].default_value = 86.0
    w1.inputs["Distortion"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.location = (-900, -120)
    w2.wave_type = "BANDS"
    w2.bands_direction = "Z"
    w2.wave_profile = "SIN"
    w2.inputs["Scale"].default_value = 86.0
    w2.inputs["Distortion"].default_value = 0.22
    nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])

    m_max = nt.nodes.new("ShaderNodeMath")
    m_max.operation = "MAXIMUM"
    m_max.location = (-660, 100)
    nt.links.new(w1.outputs["Fac"], m_max.inputs[0])
    nt.links.new(w2.outputs["Fac"], m_max.inputs[1])

    m_mul = nt.nodes.new("ShaderNodeMath")
    m_mul.operation = "MULTIPLY"
    m_mul.location = (-660, -80)
    nt.links.new(w1.outputs["Fac"], m_mul.inputs[0])
    nt.links.new(w2.outputs["Fac"], m_mul.inputs[1])

    m_mul_s = nt.nodes.new("ShaderNodeMath")
    m_mul_s.operation = "MULTIPLY"
    m_mul_s.location = (-480, -80)
    m_mul_s.inputs[1].default_value = 0.35
    nt.links.new(m_mul.outputs["Value"], m_mul_s.inputs[0])

    m_weave = nt.nodes.new("ShaderNodeMath")
    m_weave.operation = "MULTIPLY_ADD"
    m_weave.use_clamp = True
    m_weave.location = (-300, 40)
    m_weave.inputs[1].default_value = 0.65
    nt.links.new(m_max.outputs["Value"], m_weave.inputs[0])
    nt.links.new(m_mul_s.outputs["Value"], m_weave.inputs[2])

    # Fine ballistic nylon filament micro-grain for crisp macro close-ups
    noise_grain = nt.nodes.new("ShaderNodeTexNoise")
    noise_grain.location = (-660, -280)
    noise_grain.inputs["Scale"].default_value = 320.0
    noise_grain.inputs["Detail"].default_value = 6.0
    noise_grain.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise_grain.inputs["Vector"])

    m_weave_w = nt.nodes.new("ShaderNodeMath")
    m_weave_w.operation = "MULTIPLY"
    m_weave_w.location = (-300, -160)
    m_weave_w.inputs[1].default_value = 0.82
    nt.links.new(m_weave.outputs["Value"], m_weave_w.inputs[0])

    m_height = nt.nodes.new("ShaderNodeMath")
    m_height.operation = "MULTIPLY_ADD"
    m_height.use_clamp = True
    m_height.location = (-120, -160)
    m_height.inputs[1].default_value = 0.18
    nt.links.new(noise_grain.outputs["Fac"], m_height.inputs[0])
    nt.links.new(m_weave_w.outputs["Value"], m_height.inputs[2])

    # Deep tactical charcoal-black Cordura threads with subtle crevice AO depth
    mix_col = _mix_rgba(
        nt,
        m_weave.outputs["Value"],
        (0.014, 0.016, 0.020, 1.0),
        (0.036, 0.040, 0.048, 1.0),
        loc=(-100, 180),
    )

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.location = (-340, 360)
    ao.inputs["Distance"].default_value = 0.09

    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.location = (-140, 360)
    mr_ao.inputs["From Min"].default_value = 0.0
    mr_ao.inputs["From Max"].default_value = 1.0
    mr_ao.inputs["To Min"].default_value = 0.62
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    mix_ao = _mix_rgba(
        nt,
        fac_sock=None,
        col_a=(1.0, 1.0, 1.0, 1.0),
        col_b=(1.0, 1.0, 1.0, 1.0),
        loc=(80, 220),
        blend_type="MULTIPLY",
        fac_val=0.34,
    )
    nt.links.new(mix_col.outputs[2], mix_ao.inputs[6])
    nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    # Subtle weave-driven matte roughness variation so rim light sculpts the curved shell
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.clamp = True
    mr_rough.location = (60, -10)
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.84
    mr_rough.inputs["To Max"].default_value = 0.72
    nt.links.new(m_weave.outputs["Value"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (80, -180)
    bump.inputs["Strength"].default_value = 0.44
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(m_height.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.22)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.08)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    return mat


def build_kevlar_weave_material(
    name: str,
    dark_gold: tuple[float, float, float, float],
    bright_gold: tuple[float, float, float, float],
    weave_scale: float = 48.0,
    bump_strength: float = 0.68,
) -> bpy.types.Material:
    """
    Crisp high-detail woven golden Kevlar aramid sheet with visible orthogonal braided threads.
    Uses Object coordinates so threads stretch naturally with layer Shape Keys!
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1040, 0)

    # Warp (Y) and Weft (Z) yarn waves
    wy = nt.nodes.new("ShaderNodeTexWave")
    wy.location = (-780, 160)
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.wave_profile = "SIN"
    wy.inputs["Scale"].default_value = weave_scale
    wy.inputs["Distortion"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])

    wz = nt.nodes.new("ShaderNodeTexWave")
    wz.location = (-780, -140)
    wz.wave_type = "BANDS"
    wz.bands_direction = "Z"
    wz.wave_profile = "SIN"
    wz.inputs["Scale"].default_value = weave_scale
    wz.inputs["Distortion"].default_value = 0.25
    nt.links.new(tc.outputs["Object"], wz.inputs["Vector"])

    # Combine into crisp basket-weave height (max of warp/weft with slight cross depression)
    m_max = nt.nodes.new("ShaderNodeMath")
    m_max.operation = "MAXIMUM"
    m_max.location = (-500, 60)
    nt.links.new(wy.outputs["Fac"], m_max.inputs[0])
    nt.links.new(wz.outputs["Fac"], m_max.inputs[1])

    m_mul = nt.nodes.new("ShaderNodeMath")
    m_mul.operation = "MULTIPLY"
    m_mul.location = (-500, -120)
    nt.links.new(wy.outputs["Fac"], m_mul.inputs[0])
    nt.links.new(wz.outputs["Fac"], m_mul.inputs[1])

    m_weave = nt.nodes.new("ShaderNodeMath")
    m_weave.operation = "MULTIPLY_ADD"
    m_weave.location = (-300, 0)
    m_weave.inputs[1].default_value = 0.65
    nt.links.new(m_max.outputs["Value"], m_weave.inputs[0])
    nt.links.new(m_mul.outputs["Value"], m_weave.inputs[2])

    mix_col = _mix_rgba(nt, m_weave.outputs["Value"], dark_gold, bright_gold, loc=(-80, 140))
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0014
    nt.links.new(m_weave.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.04)
    _set_bsdf(bsdf, "Roughness", 0.56)
    _set_bsdf(bsdf, "Specular IOR Level", 0.34)
    _set_bsdf(bsdf, "Sheen Weight", 0.14)
    return mat


def build_trauma_foam_material(name: str = "Mat_Layer_TraumaFoam") -> bpy.types.Material:
    """
    Layer 6: High-tech two-tone SKYDEX-style 3D cellular ballistic trauma pad material:
      - Deep matte tactical charcoal closed-cell EVA base (`Roughness 0.86`)
      - Tactical olive-lime `(0.26, 0.42, 0.14)` TPU dome accent rims driven by `CellDomeMask`
        + Cycles crevice AO so every 3D dome pops crisply in 3/4 lighting without looking neon!
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 520.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix_base = _mix_rgba(nt, vor.outputs["Distance"], (0.022, 0.025, 0.030, 1.0), (0.048, 0.053, 0.062, 1.0))
    mix_lime = _mix_rgba(nt, vor.outputs["Distance"], (0.20, 0.33, 0.10, 1.0), (0.26, 0.42, 0.14, 1.0))

    attr_dome = nt.nodes.new("ShaderNodeAttribute")
    attr_dome.attribute_name = "CellDomeMask"

    m_mask = nt.nodes.new("ShaderNodeMath")
    m_mask.operation = "MULTIPLY"
    m_mask.use_clamp = True
    m_mask.inputs[1].default_value = 0.82
    nt.links.new(attr_dome.outputs["Fac"], m_mask.inputs[0])

    mix_tone = _mix_rgba(nt, m_mask.outputs["Value"], (0.022, 0.025, 0.030, 1.0), (0.26, 0.42, 0.14, 1.0))
    nt.links.new(mix_base.outputs[2], mix_tone.inputs[6])
    nt.links.new(mix_lime.outputs[2], mix_tone.inputs[7])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.018
    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.clamp = True
    mr_ao.inputs["To Min"].default_value = 0.46
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    mix_ao = _mix_rgba(nt, None, (1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), blend_type="MULTIPLY", fac_val=0.56)
    nt.links.new(mix_tone.outputs[2], mix_ao.inputs[6])
    nt.links.new(mr_ao.outputs["Result"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.clamp = True
    mr_rough.inputs["To Min"].default_value = 0.86
    mr_rough.inputs["To Max"].default_value = 0.52
    nt.links.new(attr_dome.outputs["Fac"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    mr_spec = nt.nodes.new("ShaderNodeMapRange")
    mr_spec.clamp = True
    mr_spec.inputs["To Min"].default_value = 0.16
    mr_spec.inputs["To Max"].default_value = 0.40
    nt.links.new(attr_dome.outputs["Fac"], mr_spec.inputs["Value"])
    if "Specular IOR Level" in bsdf.inputs:
        nt.links.new(mr_spec.outputs["Result"], bsdf.inputs["Specular IOR Level"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.0)
    return mat

