"""
vest_materials.py — Clean @zackdfilms-Style PBR Shaders for `how-bulletproof-vest-works`

Materials:
  - Scratched metallic copper 9mm bullet (Screenshots 3 & 4 exact patina & warm speculars)
  - Brushed stainless silver Glock slide + matte dark-grey VDI-30 polymer frame (Screenshots 1 & 2)
  - Polished 9mm brass casing
  - Ballistic dark matte Cordura outer fabric (Layer 1)
  - High-detail criss-cross woven golden Kevlar aramid sheets (Layers 2-4)
  - Dense braided golden Kevlar catch net (Layer 5)
  - Micro-cellular closed-cell EVA trauma foam pad (Layer 6)
  - Frayed nylon & Kevlar yarn strands + subtle muzzle flash glow
"""
from __future__ import annotations

from typing import Any
import bpy


def _set_bsdf(bsdf: Any, name: str, val: Any) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def _new_mat(name: str) -> tuple[bpy.types.Material, bpy.types.NodeTree, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _mix_rgba(nt: Any, fac_sock: Any, col_a: tuple, col_b: tuple, loc=(0, 0)) -> Any:
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.location = loc
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    return mix


def build_copper_bullet_material(name: str = "Mat_Copper_9mm", scarred: bool = False) -> bpy.types.Material:
    """
    Realistic fired-copper FMJ 9mm bullet matching @zackdfilms Screenshots 3 & 4:
    warm metallic copper blended with subtle dark burnished/scratched patina & fine bump.
    """
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    # Fine surface patina / heat-scorch variation
    noise_patina = nt.nodes.new("ShaderNodeTexNoise")
    noise_patina.location = (-640, 180)
    noise_patina.inputs["Scale"].default_value = 95.0 if not scarred else 140.0
    noise_patina.inputs["Detail"].default_value = 10.0
    noise_patina.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise_patina.inputs["Vector"])

    ramp_patina = nt.nodes.new("ShaderNodeValToRGB")
    ramp_patina.location = (-400, 180)
    ramp_patina.color_ramp.elements[0].position = 0.34
    ramp_patina.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_patina.color_ramp.elements[1].position = 0.72
    ramp_patina.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(noise_patina.outputs["Fac"], ramp_patina.inputs["Fac"])

    # Warm rich bright copper vs darker fired-copper patina
    mix_col = _mix_rgba(
        nt,
        ramp_patina.outputs["Color"],
        (0.92, 0.42, 0.20, 1.0),
        (0.32, 0.11, 0.05, 1.0) if not scarred else (0.24, 0.08, 0.035, 1.0),
        loc=(-100, 180),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variation (bright specular highlights + slightly rougher dark streaks)
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.location = (-120, -40)
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.16 if not scarred else 0.19
    mr_rough.inputs["To Max"].default_value = 0.38 if not scarred else 0.46
    nt.links.new(ramp_patina.outputs["Color"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # Micro scratches & rifling score bump
    noise_bump = nt.nodes.new("ShaderNodeTexNoise")
    noise_bump.location = (-640, -220)
    noise_bump.inputs["Scale"].default_value = 260.0 if not scarred else 190.0
    noise_bump.inputs["Detail"].default_value = 8.0
    noise_bump.inputs["Roughness"].default_value = 0.70
    nt.links.new(tc.outputs["Object"], noise_bump.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (0, -220)
    bump.inputs["Strength"].default_value = 0.14 if not scarred else 0.34
    bump.inputs["Distance"].default_value = 0.0004 if not scarred else 0.0009
    nt.links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.96)
    _set_bsdf(bsdf, "Anisotropic", 0.30)
    return mat


def build_glock_slide_material(name: str = "Mat_Glock_Slide_Silver") -> bpy.types.Material:
    """Brushed stainless steel Glock slide matching @zackdfilms Screenshots 1 & 2."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-660, 0)
    mapping.inputs["Scale"].default_value = (12.0, 140.0, 140.0)  # Horizontal brushed grain
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, 0)
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    mix_col = _mix_rgba(
        nt,
        noise.outputs["Fac"],
        (0.56, 0.59, 0.62, 1.0),
        (0.76, 0.79, 0.82, 1.0),
        loc=(-140, 120),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-140, -60)
    mr.inputs["To Min"].default_value = 0.20
    mr.inputs["To Max"].default_value = 0.30
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (20, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.90)
    _set_bsdf(bsdf, "Anisotropic", 0.45)
    return mat


def build_glock_polymer_material(name: str = "Mat_Glock_Polymer") -> bpy.types.Material:
    """Matte dark-grey textured polymer Glock frame matching Screenshots 1 & 2."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-760, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -100)
    noise.inputs["Scale"].default_value = 480.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -100)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Base Color", (0.14, 0.15, 0.17, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.48)
    _set_bsdf(bsdf, "Specular IOR Level", 0.38)
    return mat


def build_brass_casing_material(name: str = "Mat_Brass_9mm") -> bpy.types.Material:
    """Polished bright cartridge brass for the ejecting 9mm shell casing."""
    mat, _, bsdf, _ = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", (0.94, 0.74, 0.28, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.98)
    _set_bsdf(bsdf, "Roughness", 0.17)
    return mat


def build_outer_nylon_material(name: str = "Mat_Layer_OuterNylon") -> bpy.types.Material:
    """Layer 1: Deep tactical matte charcoal-black 1000D ballistic Cordura nylon."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)

    w1 = nt.nodes.new("ShaderNodeTexWave")
    w1.location = (-700, 120)
    w1.wave_type = "BANDS"
    w1.bands_direction = "Y"
    w1.inputs["Scale"].default_value = 72.0
    w1.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], w1.inputs["Vector"])

    w2 = nt.nodes.new("ShaderNodeTexWave")
    w2.location = (-700, -120)
    w2.wave_type = "BANDS"
    w2.bands_direction = "Z"
    w2.inputs["Scale"].default_value = 72.0
    w2.inputs["Distortion"].default_value = 0.35
    nt.links.new(tc.outputs["Object"], w2.inputs["Vector"])

    m_add = nt.nodes.new("ShaderNodeMath")
    m_add.operation = "MULTIPLY"
    m_add.location = (-440, 0)
    nt.links.new(w1.outputs["Fac"], m_add.inputs[0])
    nt.links.new(w2.outputs["Fac"], m_add.inputs[1])

    mix_col = _mix_rgba(
        nt,
        m_add.outputs["Value"],
        (0.032, 0.036, 0.044, 1.0),
        (0.068, 0.075, 0.088, 1.0),
        loc=(-160, 120),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -140)
    bump.inputs["Strength"].default_value = 0.38
    bump.inputs["Distance"].default_value = 0.0009
    nt.links.new(m_add.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.76)
    _set_bsdf(bsdf, "Specular IOR Level", 0.16)
    _set_bsdf(bsdf, "Sheen Weight", 0.06)
    return mat


def build_kevlar_weave_material(
    name: str,
    dark_gold: tuple[float, float, float, float],
    bright_gold: tuple[float, float, float, float],
    weave_scale: float = 48.0,
    bump_strength: float = 0.56,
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
    """Layer 6: Soft matte closed-cell EVA trauma foam pad with micro-cellular pores."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-840, 0)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-580, 0)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 520.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix_col = _mix_rgba(
        nt,
        vor.outputs["Distance"],
        (0.085, 0.095, 0.115, 1.0),
        (0.145, 0.160, 0.188, 1.0),
        loc=(-180, 120),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-40, -120)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.0007
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.85)
    _set_bsdf(bsdf, "Specular IOR Level", 0.15)
    return mat


def build_muzzle_flash_material(name: str = "Mat_MuzzleFlash") -> bpy.types.Material:
    """Crisp warm golden-orange muzzle flash active only for 3 frames on gunshot."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.62, 0.18, 1.0)
    em.inputs["Strength"].default_value = 18.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_all_materials() -> dict[str, bpy.types.Material]:
    return {
        "copper_clean": build_copper_bullet_material("Mat_Copper_9mm_Clean", scarred=False),
        "copper_mushroom": build_copper_bullet_material("Mat_Copper_9mm_Mushroom", scarred=True),
        "glock_slide": build_glock_slide_material("Mat_Glock_Slide_Silver"),
        "glock_polymer": build_glock_polymer_material("Mat_Glock_Polymer"),
        "brass_casing": build_brass_casing_material("Mat_Brass_9mm"),
        "nylon": build_outer_nylon_material("Mat_Layer_OuterNylon"),
        "kevlar_1": build_kevlar_weave_material(
            "Mat_Kevlar_L1",
            (0.38, 0.24, 0.03, 1.0),
            (0.82, 0.56, 0.10, 1.0),
            weave_scale=46.0,
            bump_strength=0.55,
        ),
        "kevlar_2": build_kevlar_weave_material(
            "Mat_Kevlar_L2",
            (0.34, 0.20, 0.025, 1.0),
            (0.76, 0.49, 0.08, 1.0),
            weave_scale=48.0,
            bump_strength=0.58,
        ),
        "kevlar_3": build_kevlar_weave_material(
            "Mat_Kevlar_L3",
            (0.30, 0.18, 0.022, 1.0),
            (0.72, 0.45, 0.07, 1.0),
            weave_scale=50.0,
            bump_strength=0.60,
        ),
        "kevlar_net": build_kevlar_weave_material(
            "Mat_Kevlar_CatchNet",
            (0.28, 0.17, 0.02, 1.0),
            (0.90, 0.64, 0.12, 1.0),
            weave_scale=56.0,
            bump_strength=0.70,
        ),
        "foam": build_trauma_foam_material("Mat_Layer_TraumaFoam"),
        "kevlar_strand": build_kevlar_weave_material(
            "Mat_Kevlar_Strand",
            (0.50, 0.34, 0.05, 1.0),
            (0.92, 0.68, 0.15, 1.0),
            weave_scale=90.0,
            bump_strength=0.30,
        ),
        "muzzle_flash": build_muzzle_flash_material("Mat_MuzzleFlash"),
    }
