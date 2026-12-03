"""
mat_vfx_labels.py — Muzzle VFX, Smoke, Callout Plaques & Impact Shaders
for `how-bulletproof-vest-works`:
  - Blazing white-gold muzzle flame core & fiery orange-amber radial muzzle flash wings
  - Billowing warm-grey gunsmoke puffs
  - Beat 3 sleek glare-free obsidian plaques, luminous silver/gold/cyan 3D typography & cyan leader pins
  - Beat 2B impact spark & charcoal dust ring
"""
from __future__ import annotations

from pathlib import Path
import sys
import bpy

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_helpers import _new_mat, _set_bsdf, _wrap_shadow_bypass  # noqa: E402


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
