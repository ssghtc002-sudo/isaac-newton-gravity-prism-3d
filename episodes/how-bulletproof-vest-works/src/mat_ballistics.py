"""
mat_ballistics.py — Firearm & Projectile PBR Shaders for `how-bulletproof-vest-works`:
  - Scratched metallic copper 9mm bullet (clean & mushroomed patina + warm speculars)
  - Horizontal brushed gunmetal-satin Glock slide
  - Matte charcoal-black VDI-30 polymer Glock frame
  - Polished 9mm brass casing
"""
from __future__ import annotations

from pathlib import Path
import sys
import bpy

_SRC_DIR = str(Path(__file__).resolve().parent)
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from mat_helpers import _mix_rgba, _new_mat, _set_bsdf  # noqa: E402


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
