"""
vest_materials.py — Clean @zackdfilms-Style AAA PBR Shaders for `how-bulletproof-vest-works`

Materials & Material Polishers:
  - Scratched metallic copper 9mm bullet (clean & mushroomed patina + warm speculars)
  - Horizontal brushed gunmetal-satin Glock slide + matte charcoal-black VDI-30 polymer frame
  - Polished 9mm brass casing
  - Crisp matte charcoal-black 1000D ballistic Cordura tactical vest shell (Layer 1)
  - High-detail criss-cross woven golden Kevlar aramid sheets (Layers 2-4) & braided catch net (Layer 5)
  - Micro-cellular closed-cell EVA trauma foam pad (Layer 6)
  - Frayed Kevlar yarn strands, blazing white-gold muzzle flame core, fiery orange-amber radial
    muzzle flash wings, billowing warm-grey gunsmoke puffs, Beat 2B impact spark & charcoal dust ring
  - Beat 3 sleek glare-free obsidian plaques, luminous silver/gold/cyan 3D typography & cyan leader pins
  - `polish_pko_officer_materials(root_obj)`: non-destructive 4K Blendkit PKO Officer polish
"""
from __future__ import annotations

from typing import Any
import bpy


def _set_bsdf(bsdf: Any, name: str | tuple[str, ...], val: Any) -> None:
    names = (name,) if isinstance(name, str) else name
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def _get_bsdf_input(bsdf: Any, *names: str) -> Any:
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    return None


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


def _mix_rgba(
    nt: Any,
    fac_sock: Any,
    col_a: tuple[float, float, float, float],
    col_b: tuple[float, float, float, float],
    loc: tuple[float, float] = (0, 0),
    blend_type: str = "MIX",
    fac_val: float = 0.5,
) -> Any:
    """Blender 5.3.0 safe RGBA ShaderNodeMix (inputs[0]=Fac, [6]=A, [7]=B, outputs[2]=Result)."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = blend_type
    mix.clamp_factor = True
    mix.clamp_result = True
    mix.location = loc
    mix.inputs[0].default_value = float(fac_val)
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    if fac_sock is not None:
        nt.links.new(fac_sock, mix.inputs[0])
    return mix


def _wrap_shadow_bypass(
    nt: Any,
    shader_sock: Any,
    out_node: Any,
    loc: tuple[float, float] = (460, 0),
    name: str = "Vest_ShadowBypass",
) -> Any:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` into `out_node.Surface`."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (loc[0] - 180, loc[1] + 160)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.location = (loc[0] - 180, loc[1] - 120)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = name
    mix.location = loc
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs[0])
    nt.links.new(shader_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    for old_lk in list(out_node.inputs["Surface"].links):
        nt.links.remove(old_lk)
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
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
    noise_patina.inputs["Scale"].default_value = 60.0 if not scarred else 85.0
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

    # Rich burnt-copper patina blended with darker oxidized streaks
    mix_col = _mix_rgba(
        nt,
        ramp_patina.outputs["Color"],
        (0.86, 0.35, 0.13, 1.0),
        (0.14, 0.04, 0.015, 1.0),
        loc=(-100, 180),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variation (bright specular highlights + slightly rougher dark streaks)
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.location = (-120, -40)
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.18
    mr_rough.inputs["To Max"].default_value = 0.44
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
    bump.inputs["Strength"].default_value = 0.24 if not scarred else 0.42
    bump.inputs["Distance"].default_value = 0.0004 if not scarred else 0.0009
    nt.links.new(noise_bump.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.96)
    _set_bsdf(bsdf, "Anisotropic", 0.30)
    return mat


def build_glock_slide_material(name: str = "Mat_Glock_Slide_Silver") -> bpy.types.Material:
    """Realistic darker gunmetal-satin Glock slide with crisp HORIZONTAL brushed steel grain along X."""
    mat, nt, bsdf, _ = _new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-660, 0)
    mapping.inputs["Scale"].default_value = (4.0, 140.0, 180.0)  # Horizontal brushed grain along X
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, 0)
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    mix_col = _mix_rgba(
        nt,
        noise.outputs["Fac"],
        (0.22, 0.24, 0.27, 1.0),
        (0.38, 0.41, 0.45, 1.0),
        loc=(-140, 120),
    )
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.location = (-140, -60)
    mr.inputs["To Min"].default_value = 0.19
    mr.inputs["To Max"].default_value = 0.28
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (20, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.0003
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Metallic", 0.94)
    _set_bsdf(bsdf, "Anisotropic", 0.45)
    return mat


def build_glock_polymer_material(name: str = "Mat_Glock_Polymer") -> bpy.types.Material:
    """Rich matte charcoal-black VDI-30 micro-stippled polymer Glock frame."""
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
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_bsdf(bsdf, "Base Color", (0.016, 0.018, 0.022, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.44)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.36)
    return mat


def build_brass_casing_material(name: str = "Mat_Brass_9mm") -> bpy.types.Material:
    """Polished bright cartridge brass for the ejecting 9mm shell casing."""
    mat, _, bsdf, _ = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", (0.94, 0.74, 0.28, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.98)
    _set_bsdf(bsdf, "Roughness", 0.17)
    return mat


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
        (0.032, 0.036, 0.044, 1.0),
        (0.062, 0.068, 0.080, 1.0),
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
    _set_bsdf(bsdf, "Roughness", 0.86)
    _set_bsdf(bsdf, "Specular IOR Level", 0.15)
    return mat


def build_muzzle_flame_core_material(name: str = "Mat_MuzzleFlameCore") -> bpy.types.Material:
    """Blazing hot white-gold inner muzzle flame core with smooth Facing falloff & shadow bypass."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-440, 180)
    lw.inputs["Blend"].default_value = 0.35

    mr_fade = nt.nodes.new("ShaderNodeMapRange")
    mr_fade.location = (-200, 180)
    mr_fade.interpolation_type = "SMOOTHSTEP"
    mr_fade.clamp = True
    mr_fade.inputs["From Min"].default_value = 0.08
    mr_fade.inputs["From Max"].default_value = 0.72
    mr_fade.inputs["To Min"].default_value = 0.0
    mr_fade.inputs["To Max"].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], mr_fade.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (0, 60)
    em.inputs["Color"].default_value = (1.0, 0.80, 0.30, 1.0)
    em.inputs["Strength"].default_value = 13.0

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (0, -100)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (260, 0)
    nt.links.new(mr_fade.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])

    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(520, 0))
    return mat


def build_muzzle_flash_material(name: str = "Mat_MuzzleFlash") -> bpy.types.Material:
    """Fiery orange-amber radial muzzle flame wings with smooth Facing falloff & shadow bypass."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-440, 180)
    lw.inputs["Blend"].default_value = 0.52

    mr_fade = nt.nodes.new("ShaderNodeMapRange")
    mr_fade.location = (-200, 180)
    mr_fade.interpolation_type = "SMOOTHSTEP"
    mr_fade.clamp = True
    mr_fade.inputs["From Min"].default_value = 0.10
    mr_fade.inputs["From Max"].default_value = 0.68
    mr_fade.inputs["To Min"].default_value = 0.0
    mr_fade.inputs["To Max"].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], mr_fade.inputs["Value"])

    em = nt.nodes.new("ShaderNodeEmission")
    em.location = (0, 60)
    em.inputs["Color"].default_value = (1.0, 0.30, 0.02, 1.0)
    em.inputs["Strength"].default_value = 7.5

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (0, -100)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (260, 0)
    nt.links.new(mr_fade.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])

    _wrap_shadow_bypass(nt, mix.outputs["Shader"], out, loc=(520, 0))
    return mat


def build_gunsmoke_material(name: str = "Mat_Gunsmoke_Puff") -> bpy.types.Material:
    """Soft billowing translucent warm-grey gunsmoke puff (TexNoise * center-dense Facing) + shadow bypass."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, -140)
    _set_bsdf(bsdf, "Base Color", (0.58, 0.60, 0.64, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.92)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.05)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.0)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (60, 60)

    # Center-dense Facing profile (Facing=0 center -> 1.0; Facing=1 grazing edge -> 0.0 transparent)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-680, 260)
    lw.inputs["Blend"].default_value = 0.55

    mr_facing = nt.nodes.new("ShaderNodeMapRange")
    mr_facing.location = (-440, 260)
    mr_facing.interpolation_type = "SMOOTHSTEP"
    mr_facing.clamp = True
    mr_facing.inputs["From Min"].default_value = 0.0
    mr_facing.inputs["From Max"].default_value = 0.90
    mr_facing.inputs["To Min"].default_value = 1.0
    mr_facing.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], mr_facing.inputs["Value"])

    # Billowing local-space 3D noise wisps
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 40)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-680, 40)
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr_noise = nt.nodes.new("ShaderNodeMapRange")
    mr_noise.location = (-440, 40)
    mr_noise.interpolation_type = "SMOOTHSTEP"
    mr_noise.clamp = True
    mr_noise.inputs["From Min"].default_value = 0.24
    mr_noise.inputs["From Max"].default_value = 0.78
    mr_noise.inputs["To Min"].default_value = 0.08
    mr_noise.inputs["To Max"].default_value = 0.68
    nt.links.new(noise.outputs["Fac"], mr_noise.inputs["Value"])

    m_alpha = nt.nodes.new("ShaderNodeMath")
    m_alpha.operation = "MULTIPLY"
    m_alpha.use_clamp = True
    m_alpha.location = (-180, 180)
    nt.links.new(mr_noise.outputs["Result"], m_alpha.inputs[0])
    nt.links.new(mr_facing.outputs["Result"], m_alpha.inputs[1])

    mix_smoke = nt.nodes.new("ShaderNodeMixShader")
    mix_smoke.location = (320, 0)
    nt.links.new(m_alpha.outputs["Value"], mix_smoke.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_smoke.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_smoke.inputs[2])

    _wrap_shadow_bypass(nt, mix_smoke.outputs["Shader"], out, loc=(560, 0))
    return mat


def build_plaque_obsidian_material(name: str = "Mat_Plaque_Obsidian") -> bpy.types.Material:
    """Velvety matte jet-black obsidian plaque for Beat 3 3D callouts (zero overhead softbox glare)."""
    mat, nt, bsdf, out = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", (0.008, 0.011, 0.018, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.78)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.10)
    _set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out, loc=(480, 0))
    return mat


def build_plaque_text_material(
    name: str,
    base_color: tuple[float, float, float, float],
    emission_color: tuple[float, float, float, float],
    emission_strength: float,
    roughness: float = 0.22,
) -> bpy.types.Material:
    """Crisp self-luminous 3D typography / leader pin material for Beat 3 exploded-layer labels."""
    mat, nt, bsdf, out = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", base_color)
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", roughness)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.35)
    _set_bsdf(bsdf, ("Emission Color", "Emission"), emission_color)
    _set_bsdf(bsdf, "Emission Strength", emission_strength)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out, loc=(480, 0))
    return mat


def build_impact_spark_material(name: str = "Mat_Impact_Spark") -> bpy.types.Material:
    """Hot golden-white ballistic spark emitter for Beat 2B direct vest impact."""
    mat, nt, bsdf, out = _new_mat(name)
    _set_bsdf(bsdf, "Base Color", (1.0, 0.90, 0.58, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.20)
    _set_bsdf(bsdf, ("Emission Color", "Emission"), (1.0, 0.72, 0.24, 1.0))
    _set_bsdf(bsdf, "Emission Strength", 14.0)
    _wrap_shadow_bypass(nt, bsdf.outputs["BSDF"], out, loc=(480, 0))
    return mat


def build_impact_dust_material(name: str = "Mat_Impact_Dust") -> bpy.types.Material:
    """Soft translucent charcoal-grey ballistic dust ring (Fresnel alpha mix Transparent + matte Principled)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, -140)
    _set_bsdf(bsdf, "Base Color", (0.18, 0.20, 0.23, 1.0))
    _set_bsdf(bsdf, "Metallic", 0.0)
    _set_bsdf(bsdf, "Roughness", 0.92)
    _set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.06)
    _set_bsdf(bsdf, ("Sheen Weight", "Sheen"), 0.0)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (60, 60)

    # Soft Fresnel edge fade so silhouette melts cleanly into the sky-blue studio backdrop
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-680, 260)
    lw.inputs["Blend"].default_value = 0.40

    mr_fresnel = nt.nodes.new("ShaderNodeMapRange")
    mr_fresnel.location = (-440, 260)
    mr_fresnel.interpolation_type = "SMOOTHSTEP"
    mr_fresnel.clamp = True
    mr_fresnel.inputs["From Min"].default_value = 0.0
    mr_fresnel.inputs["From Max"].default_value = 0.78
    mr_fresnel.inputs["To Min"].default_value = 0.56
    mr_fresnel.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Fresnel"], mr_fresnel.inputs["Value"])

    # Subtle 3D wispy noise breakup so dust ring reads like airborne ballistic powder, never solid plastic
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 40)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-680, 40)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mr_noise = nt.nodes.new("ShaderNodeMapRange")
    mr_noise.location = (-440, 40)
    mr_noise.clamp = True
    mr_noise.inputs["From Min"].default_value = 0.22
    mr_noise.inputs["From Max"].default_value = 0.78
    mr_noise.inputs["To Min"].default_value = 0.55
    mr_noise.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], mr_noise.inputs["Value"])

    m_alpha = nt.nodes.new("ShaderNodeMath")
    m_alpha.operation = "MULTIPLY"
    m_alpha.use_clamp = True
    m_alpha.location = (-180, 180)
    nt.links.new(mr_fresnel.outputs["Result"], m_alpha.inputs[0])
    nt.links.new(mr_noise.outputs["Result"], m_alpha.inputs[1])

    mix_dust = nt.nodes.new("ShaderNodeMixShader")
    mix_dust.location = (320, 0)
    nt.links.new(m_alpha.outputs["Value"], mix_dust.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_dust.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_dust.inputs[2])

    _wrap_shadow_bypass(nt, mix_dust.outputs["Shader"], out, loc=(560, 0))
    return mat


# ─────────────────────────────────────────────────────────────────────────────
# Non-Destructive Blendkit PKO Officer 4K Material Polisher
# ─────────────────────────────────────────────────────────────────────────────

_EYE_SHADOW_TOKENS = ("eye", "cornea", "sclera", "iris", "lash", "eyelash", "ocular")
_LASH_TOKENS = ("lash", "eyelash")
_EYE_CATCHLIGHT_TOKENS = ("eye", "cornea", "sclera", "iris", "ocular")
_GLASS_TOKENS = ("glass", "goggle", "visor", "lens")
_SKIN_TOKENS = ("skin", "head", "face", "hand", "arm", "body", "neck", "ear", "human", "flesh")
_NON_SKIN_TOKENS = (
    "eye", "cornea", "sclera", "iris", "lash", "eyelash", "ocular",
    "tooth", "teeth", "mouth", "tongue", "gum",
    "hair", "beard", "brow", "mustache", "moustache",
    "vest", "plate", "helmet", "boot", "shoe", "glove", "cloth", "shirt", "pant",
    "trouser", "uniform", "glass", "goggle", "visor", "lens", "pouch", "belt",
    "strap", "gear", "gun", "rifle", "pistol", "holster", "badge", "patch",
    "armor", "tactical", "jacket", "sleeve", "collar", "metal", "buckle",
    "zipper", "cap", "hat", "cordura", "nylon", "kevlar", "fabric", "carrier",
    "webbing", "molle", "velcro", "police", "swat", "radio", "pack", "bag", "pad",
)
_HAIR_TEETH_TOKENS = ("hair", "beard", "brow", "mustache", "moustache", "tooth", "teeth", "mouth", "tongue", "gum")
_METAL_TOKENS = (
    "metal", "badge", "buckle", "zipper", "chrome", "steel", "brass", "iron",
    "gold", "silver", "gun", "rifle", "pistol", "emblem", "button", "clip", "ring", "pin",
)


def _collect_mesh_descendants(root_obj: Any) -> list[Any]:
    """Walk and collect all MESH descendants under an Object, Collection, or iterable."""
    if root_obj is None:
        return []
    meshes: list[Any] = []
    seen: set[int] = set()

    def _visit(obj: Any) -> None:
        if obj is None or id(obj) in seen:
            return
        seen.add(id(obj))
        if hasattr(obj, "all_objects"):
            for child in obj.all_objects:
                _visit(child)
            return
        if isinstance(obj, (list, tuple, set)):
            for child in obj:
                _visit(child)
            return
        if getattr(obj, "type", None) == "MESH":
            meshes.append(obj)
        for child in getattr(obj, "children", ()):
            _visit(child)

    _visit(root_obj)
    return meshes


def _find_principled_nodes(nt: Any, visited: set[int] | None = None) -> list[tuple[Any, Any]]:
    """Recursively locate all Principled BSDF nodes, copying shared ShaderNodeGroups first."""
    if visited is None:
        visited = set()
    if nt is None or id(nt) in visited:
        return []
    visited.add(id(nt))
    found: list[tuple[Any, Any]] = []
    for node in list(nt.nodes):
        if node.type == "BSDF_PRINCIPLED":
            found.append((nt, node))
        elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
            if node.node_tree.users > 1:
                node.node_tree = node.node_tree.copy()
            found.extend(_find_principled_nodes(node.node_tree, visited))
    return found


def _clamp_scalar_socket(
    nt: Any,
    sock: Any,
    op: str,
    bound: float,
    tag: str,
    *,
    unlinked_floor: float | None = None,
) -> None:
    """
    Enforce a lower/upper bound on a scalar Principled BSDF input WITHOUT removing any 4K texture link.
      - `op="MINIMUM"` guarantees output `<= bound`
      - `op="MAXIMUM"` guarantees output `>= bound`
    """
    if sock is None:
        return
    if not sock.is_linked:
        cur = float(sock.default_value)
        val = min(cur, bound) if op == "MINIMUM" else max(cur, bound)
        if unlinked_floor is not None:
            val = max(val, unlinked_floor)
        sock.default_value = val
        return

    src_link = sock.links[0]
    if getattr(src_link.from_node, "name", "").startswith(tag):
        return
    src_sock = src_link.from_socket
    nt.links.remove(src_link)
    m_node = nt.nodes.new("ShaderNodeMath")
    m_node.name = f"{tag}_{sock.name}"
    m_node.operation = op
    m_node.use_clamp = True
    m_node.location = (sock.node.location.x - 180, sock.node.location.y - 80)
    m_node.inputs[1].default_value = float(bound)
    nt.links.new(src_sock, m_node.inputs[0])
    nt.links.new(m_node.outputs["Value"], sock)


def _insert_skin_agx_grade(nt: Any, bsdf: Any) -> None:
    """Insert AgX-safe warm skin grading (`Gamma 1.16 -> HSV(0.495, 1.16, 0.84)`) preserving 4K textures."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_Skin"):
        return

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.name = "VestPKO_SkinGamma"
    gamma.location = (bsdf.location.x - 420, bsdf.location.y + 200)
    gamma.inputs["Gamma"].default_value = 1.16

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "VestPKO_SkinHSV"
    hsv.location = (bsdf.location.x - 220, bsdf.location.y + 200)
    hsv.inputs["Hue"].default_value = 0.495
    hsv.inputs["Saturation"].default_value = 1.16
    hsv.inputs["Value"].default_value = 0.84

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, gamma.inputs["Color"])
    else:
        gamma.inputs["Color"].default_value = tuple(bc_in.default_value)

    nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc_in)


def _insert_eye_iris_grade(nt: Any, bsdf: Any) -> None:
    """Insert non-destructive eye contrast grade (`Gamma 1.45 -> HSV(0.50, 0.78, 0.96)`) preserving pure white sclera & deep irises."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_EyeIrisGrade"):
        return

    gamma = nt.nodes.new("ShaderNodeGamma")
    gamma.name = "VestPKO_EyeIrisGrade_Gamma"
    gamma.location = (bsdf.location.x - 420, bsdf.location.y + 200)
    gamma.inputs["Gamma"].default_value = 1.45

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.name = "VestPKO_EyeIrisGrade_HSV"
    hsv.location = (bsdf.location.x - 220, bsdf.location.y + 200)
    hsv.inputs["Hue"].default_value = 0.50
    hsv.inputs["Saturation"].default_value = 0.78
    hsv.inputs["Value"].default_value = 0.96

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, gamma.inputs["Color"])
    else:
        gamma.inputs["Color"].default_value = tuple(bc_in.default_value)

    nt.links.new(gamma.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bc_in)


def _insert_subtle_cycles_ao(nt: Any, bsdf: Any, ao_fac: float = 0.34, ao_dist: float = 0.14) -> None:
    """Multiply subtle Cycles crevice AO into `Base Color`, keeping all 4K PBR image maps intact."""
    bc_in = bsdf.inputs.get("Base Color")
    if bc_in is None:
        return
    if bc_in.is_linked and getattr(bc_in.links[0].from_node, "name", "").startswith("VestPKO_CyclesAO"):
        return

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.name = "VestPKO_CyclesAO_Src"
    ao.samples = 8
    ao.location = (bsdf.location.x - 540, bsdf.location.y + 420)
    ao.inputs["Distance"].default_value = float(ao_dist)

    mr_ao = nt.nodes.new("ShaderNodeMapRange")
    mr_ao.name = "VestPKO_CyclesAO_Map"
    mr_ao.clamp = True
    mr_ao.location = (bsdf.location.x - 340, bsdf.location.y + 420)
    mr_ao.inputs["From Min"].default_value = 0.0
    mr_ao.inputs["From Max"].default_value = 1.0
    mr_ao.inputs["To Min"].default_value = 0.64
    mr_ao.inputs["To Max"].default_value = 1.0
    nt.links.new(ao.outputs["AO"], mr_ao.inputs["Value"])

    mix = _mix_rgba(
        nt,
        fac_sock=None,
        col_a=(1.0, 1.0, 1.0, 1.0),
        col_b=(1.0, 1.0, 1.0, 1.0),
        loc=(bsdf.location.x - 140, bsdf.location.y + 340),
        blend_type="MULTIPLY",
        fac_val=ao_fac,
    )
    mix.name = "VestPKO_CyclesAO_Mult"

    if bc_in.is_linked:
        src_link = bc_in.links[0]
        src_sock = src_link.from_socket
        nt.links.remove(src_link)
        nt.links.new(src_sock, mix.inputs[6])
    else:
        mix.inputs[6].default_value = tuple(bc_in.default_value)

    nt.links.new(mr_ao.outputs["Result"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bc_in)


def _ensure_material_shadow_bypass(nt: Any) -> None:
    """Wrap the active Material Output surface with `LightPath.Is Shadow Ray -> Transparent BSDF`."""
    if nt.nodes.get("Vest_ShadowBypass") is not None:
        return
    out_node = next(
        (n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and getattr(n, "is_active_output", True)),
        None,
    ) or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out_node is not None and out_node.inputs["Surface"].is_linked:
        lnk = out_node.inputs["Surface"].links[0]
        src = lnk.from_socket
        _wrap_shadow_bypass(nt, src, out_node, loc=(out_node.location.x + 180, out_node.location.y))
        out_node.location.x += 360


def polish_pko_officer_materials(root_obj: Any) -> int:
    """
    Non-destructive AAA studio polish for the Blendkit PKO Officer (`b176584e-0412-4876-80b2-1143545e09b6`):
      - Walks all mesh descendants of `root_obj`
      - Keeps ALL real 4K artist albedo/normal/roughness/metallic textures 100% intact
      - Sets `visible_shadow = False` on eye/cornea/lash meshes + shadow bypass & crisp glossy catchlights
      - Tunes skin `Subsurface Weight = 0.22`, `Roughness <= 0.48`, plus AgX warm grade & subtle crevice AO
      - Keeps vest & uniform crisp matte dark (`Roughness >= 0.62`, `Sheen Weight <= 0.08`) under bright studio light

    Returns the count of unique materials polished.
    """
    meshes = _collect_mesh_descendants(root_obj)
    polished_ids: set[int] = set()

    for mesh_obj in meshes:
        obj_tag = mesh_obj.name.lower()
        slot_mats = [s.material for s in mesh_obj.material_slots if s.material is not None]
        is_eye_only_mesh = any(tok in obj_tag for tok in _EYE_SHADOW_TOKENS) or (
            bool(slot_mats)
            and all(any(tok in m.name.lower() for tok in _EYE_SHADOW_TOKENS) for m in slot_mats)
        )
        if is_eye_only_mesh:
            try:
                mesh_obj.visible_shadow = False
            except Exception:
                pass

        for slot in mesh_obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes or mat.node_tree is None:
                continue
            if id(mat) in polished_ids or mat.get("vest_pko_polished", False):
                continue

            polished_ids.add(id(mat))
            mat["vest_pko_polished"] = True

            nt = mat.node_tree
            mat_tag = mat.name.lower()
            tag = f"{obj_tag} {mat_tag}"
            bsdfs = _find_principled_nodes(nt)

            is_lash = any(tok in mat_tag for tok in _LASH_TOKENS) or (
                any(tok in obj_tag for tok in _LASH_TOKENS) and not any(tok in mat_tag for tok in _SKIN_TOKENS)
            )
            is_eye_catchlight = (
                not is_lash
                and (
                    any(tok in mat_tag for tok in _EYE_CATCHLIGHT_TOKENS)
                    or (
                        any(tok in obj_tag for tok in _EYE_CATCHLIGHT_TOKENS)
                        and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS)
                    )
                )
            )
            is_glass = any(tok in tag for tok in _GLASS_TOKENS)
            if not is_glass:
                for _sub_nt, b in bsdfs:
                    tr_in = _get_bsdf_input(b, "Transmission Weight", "Transmission")
                    if tr_in is not None and not tr_in.is_linked and float(tr_in.default_value) > 0.35:
                        is_glass = True
                        break
                if any(n.type in ("BSDF_GLASS", "BSDF_REFRACTION") for n in nt.nodes):
                    is_glass = True

            # 1. Eyes & Cornea: shadow bypass + cornea catchlights vs deep contrast-graded inner iris/sclera
            if is_eye_catchlight:
                _ensure_material_shadow_bypass(nt)
                is_cornea = "cornea" in tag or "wet" in tag or "tear" in tag or is_glass
                for sub_nt, bsdf in bsdfs:
                    if is_cornea:
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MINIMUM",
                            0.03,
                            "VestPKO_EyeRoughMax",
                        )
                        coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                        if coat_in is not None and not coat_in.is_linked:
                            coat_in.default_value = max(float(coat_in.default_value), 0.90)
                        coat_r = _get_bsdf_input(bsdf, "Coat Roughness", "Clearcoat Roughness")
                        if coat_r is not None and not coat_r.is_linked:
                            coat_r.default_value = min(float(coat_r.default_value), 0.02)
                        coat_ior = _get_bsdf_input(bsdf, "Coat IOR")
                        if coat_ior is not None and not coat_ior.is_linked:
                            coat_ior.default_value = 1.40
                        sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                        if sp_in is not None and not sp_in.is_linked:
                            sp_in.default_value = max(float(sp_in.default_value), 0.55)
                    else:
                        _insert_eye_iris_grade(sub_nt, bsdf)
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MAXIMUM",
                            0.15,
                            "VestPKO_EyeRoughMin",
                        )
                        _clamp_scalar_socket(
                            sub_nt,
                            bsdf.inputs.get("Roughness"),
                            "MINIMUM",
                            0.18,
                            "VestPKO_EyeRoughMax",
                        )
                        coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                        if coat_in is not None and not coat_in.is_linked:
                            coat_in.default_value = 0.28
                        coat_r = _get_bsdf_input(bsdf, "Coat Roughness", "Clearcoat Roughness")
                        if coat_r is not None and not coat_r.is_linked:
                            coat_r.default_value = 0.04
                        coat_ior = _get_bsdf_input(bsdf, "Coat IOR")
                        if coat_ior is not None and not coat_ior.is_linked:
                            coat_ior.default_value = 1.40
                        sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                        if sp_in is not None and not sp_in.is_linked:
                            sp_in.default_value = 0.38
                continue

            # 2. Lashes / Glasses / Visors: clean shadow bypass without altering artist textures
            if is_lash or is_glass:
                _ensure_material_shadow_bypass(nt)
                continue

            # 3. Skin: preserve 4K pores + AgX warm grade + Subsurface Weight = 0.22 + Roughness <= 0.48
            is_skin = (
                (any(tok in mat_tag for tok in _SKIN_TOKENS) and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS))
                or (
                    any(tok in obj_tag for tok in _SKIN_TOKENS)
                    and not any(tok in obj_tag for tok in _NON_SKIN_TOKENS)
                    and not any(tok in mat_tag for tok in _NON_SKIN_TOKENS)
                )
            )
            if is_skin:
                for sub_nt, bsdf in bsdfs:
                    if bsdf.inputs.get("Base Color") is not None:
                        _insert_skin_agx_grade(sub_nt, bsdf)
                        _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.22, ao_dist=0.08)
                    if hasattr(bsdf, "subsurface_method"):
                        try:
                            bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                        except Exception:
                            try:
                                bsdf.subsurface_method = "RANDOM_WALK"
                            except Exception:
                                pass
                    sss_in = _get_bsdf_input(bsdf, "Subsurface Weight", "Subsurface")
                    if sss_in is not None:
                        if not sss_in.is_linked:
                            sss_in.default_value = 0.22
                        elif not getattr(sss_in.links[0].from_node, "name", "").startswith("VestPKO_SkinSSS"):
                            src_link = sss_in.links[0]
                            src_sock = src_link.from_socket
                            sub_nt.links.remove(src_link)
                            m_sss = sub_nt.nodes.new("ShaderNodeMath")
                            m_sss.name = "VestPKO_SkinSSS_Scale"
                            m_sss.operation = "MULTIPLY"
                            m_sss.use_clamp = True
                            m_sss.location = (bsdf.location.x - 180, bsdf.location.y - 160)
                            m_sss.inputs[1].default_value = 0.22
                            sub_nt.links.new(src_sock, m_sss.inputs[0])
                            sub_nt.links.new(m_sss.outputs["Value"], sss_in)
                    sss_scale = _get_bsdf_input(bsdf, "Subsurface Scale")
                    if sss_scale is not None and not sss_scale.is_linked:
                        sss_scale.default_value = 0.008
                    sss_rad = _get_bsdf_input(bsdf, "Subsurface Radius")
                    if sss_rad is not None and not sss_rad.is_linked:
                        sss_rad.default_value = (1.0, 0.35, 0.20)
                    _clamp_scalar_socket(
                        sub_nt,
                        bsdf.inputs.get("Roughness"),
                        "MINIMUM",
                        0.48,
                        "VestPKO_SkinRoughMax",
                        unlinked_floor=0.36,
                    )
                    sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                    if sp_in is not None and not sp_in.is_linked:
                        sp_in.default_value = 0.42
                continue

            # 4. Hair / Beard / Teeth: keep real 4K artist maps intact, keep hair natural matte
            if any(tok in tag for tok in _HAIR_TEETH_TOKENS):
                is_hair = any(tok in tag for tok in ("hair", "beard", "brow", "mustache", "moustache"))
                if is_hair:
                    for sub_nt, bsdf in bsdfs:
                        _clamp_scalar_socket(sub_nt, bsdf.inputs.get("Roughness"), "MAXIMUM", 0.50, "VestPKO_HairRoughMin")
                        _clamp_scalar_socket(
                            sub_nt,
                            _get_bsdf_input(bsdf, "Sheen Weight", "Sheen"),
                            "MINIMUM",
                            0.10,
                            "VestPKO_HairSheenMax",
                        )
                continue

            # 5. Metallic Badges / Buckles / Hardware vs Crisp Matte Dark Vest & Uniform
            is_metal_hw = any(tok in mat_tag for tok in _METAL_TOKENS) or any(tok in obj_tag for tok in _METAL_TOKENS)
            for sub_nt, bsdf in bsdfs:
                met_in = bsdf.inputs.get("Metallic")
                is_metallic_bsdf = is_metal_hw or (
                    met_in is not None and not met_in.is_linked and float(met_in.default_value) > 0.55
                )
                if is_metallic_bsdf:
                    if bsdf.inputs.get("Base Color") is not None:
                        _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.24, ao_dist=0.10)
                    continue

                # Vest, uniform, tactical fabric, pouches, straps, gloves: crisp matte dark + preserved 4K maps
                _clamp_scalar_socket(
                    sub_nt,
                    bsdf.inputs.get("Roughness"),
                    "MAXIMUM",
                    0.62,
                    "VestPKO_VestRoughMin",
                )
                _clamp_scalar_socket(
                    sub_nt,
                    _get_bsdf_input(bsdf, "Sheen Weight", "Sheen"),
                    "MINIMUM",
                    0.08,
                    "VestPKO_VestSheenMax",
                )
                coat_in = _get_bsdf_input(bsdf, "Coat Weight", "Clearcoat")
                if coat_in is not None and not coat_in.is_linked:
                    coat_in.default_value = 0.0
                sp_in = _get_bsdf_input(bsdf, "Specular IOR Level", "Specular")
                if sp_in is not None and not sp_in.is_linked:
                    sp_in.default_value = min(float(sp_in.default_value), 0.28)
                if bsdf.inputs.get("Base Color") is not None:
                    _insert_subtle_cycles_ao(sub_nt, bsdf, ao_fac=0.35, ao_dist=0.14)

    return len(polished_ids)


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
            (0.18, 0.10, 0.008, 1.0),
            (0.62, 0.38, 0.035, 1.0),
            weave_scale=46.0,
            bump_strength=0.68,
        ),
        "kevlar_2": build_kevlar_weave_material(
            "Mat_Kevlar_L2",
            (0.16, 0.088, 0.007, 1.0),
            (0.58, 0.35, 0.030, 1.0),
            weave_scale=48.0,
            bump_strength=0.68,
        ),
        "kevlar_3": build_kevlar_weave_material(
            "Mat_Kevlar_L3",
            (0.15, 0.082, 0.006, 1.0),
            (0.54, 0.32, 0.026, 1.0),
            weave_scale=50.0,
            bump_strength=0.68,
        ),
        "kevlar_net": build_kevlar_weave_material(
            "Mat_Kevlar_CatchNet",
            (0.14, 0.075, 0.006, 1.0),
            (0.66, 0.42, 0.040, 1.0),
            weave_scale=56.0,
            bump_strength=0.68,
        ),
        "foam": build_trauma_foam_material("Mat_Layer_TraumaFoam"),
        "kevlar_strand": build_kevlar_weave_material(
            "Mat_Kevlar_Strand",
            (0.21, 0.12, 0.010, 1.0),
            (0.66, 0.41, 0.038, 1.0),
            weave_scale=90.0,
            bump_strength=0.68,
        ),
        "muzzle_flame_core": build_muzzle_flame_core_material("Mat_MuzzleFlameCore"),
        "muzzle_flash": build_muzzle_flash_material("Mat_MuzzleFlash"),
        "gunsmoke_puff": build_gunsmoke_material("Mat_Gunsmoke_Puff"),
        # Beat 3 sleek 3D callout label materials
        "plaque_obsidian": build_plaque_obsidian_material("Mat_Plaque_Obsidian"),
        "plaque_text_silver": build_plaque_text_material(
            "Mat_Plaque_Text_Silver",
            base_color=(0.94, 0.96, 1.0, 1.0),
            emission_color=(0.92, 0.96, 1.0, 1.0),
            emission_strength=1.65,
            roughness=0.25,
        ),
        "plaque_text_gold": build_plaque_text_material(
            "Mat_Plaque_Text_Gold",
            base_color=(1.0, 0.80, 0.30, 1.0),
            emission_color=(1.0, 0.78, 0.25, 1.0),
            emission_strength=1.75,
            roughness=0.22,
        ),
        "plaque_text_cyan": build_plaque_text_material(
            "Mat_Plaque_Text_Cyan",
            base_color=(0.35, 0.90, 1.0, 1.0),
            emission_color=(0.30, 0.88, 1.0, 1.0),
            emission_strength=1.70,
            roughness=0.22,
        ),
        "leader_pin_cyan": build_plaque_text_material(
            "Mat_Leader_Pin_Cyan",
            base_color=(0.25, 0.85, 1.0, 1.0),
            emission_color=(0.25, 0.85, 1.0, 1.0),
            emission_strength=1.40,
            roughness=0.25,
        ),
        # Beat 2B direct vest-impact VFX materials
        "impact_spark": build_impact_spark_material("Mat_Impact_Spark"),
        "impact_dust": build_impact_dust_material("Mat_Impact_Dust"),
    }
