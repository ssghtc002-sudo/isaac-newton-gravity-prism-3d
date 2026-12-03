"""
hg_fallbacks.py — Defensive local fallback materials & fading gunsmoke shader helper
for `how-bulletproof-vest-works` (prefers `vest_materials.py` keys first).
"""
from __future__ import annotations

import bpy

import vest_contract as C
from hg_utils import _set_fcurve_interpolation


def _fallback_plaque_obsidian() -> bpy.types.Material:
    name = "Mat_Plaque_Obsidian_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.011, 0.018, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_emissive_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    strength: float,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_impact_dust() -> bpy.types.Material:
    name = "Mat_Impact_Dust_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_vis.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_muzzle_flame(
    name: str,
    rgba: tuple[float, float, float, float],
    strength: float,
    blend: float,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = blend
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_vis.inputs["Fac"])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _fallback_gunsmoke_puff() -> bpy.types.Material:
    name = "Mat_Gunsmoke_Puff_Fallback"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.60, 0.64, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.05
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.55
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.clamp = True
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.90
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(noise.outputs["Fac"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.use_clamp = True
    mul2.inputs[1].default_value = 0.65
    nt.links.new(mul.outputs["Value"], mul2.inputs[0])
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul2.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_fading_gunsmoke_material(
    base_mat: bpy.types.Material,
    mat_name: str,
    fade_keys: list[tuple[int, float]],
) -> bpy.types.Material:
    """
    Create a lightweight animated copy of `mats['gunsmoke_puff']` with a clamped LINEAR
    `Smoke_Fade` transparency dissolve right before Output Surface (so clouds expand while
    fading cleanly to 0% opacity with zero shadows!).
    """
    mat = base_mat.copy()
    mat.name = mat_name
    mat.use_nodes = True
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return mat

    prev_link = out.inputs["Surface"].links[0]
    prev_sock = prev_link.from_socket
    nt.links.remove(prev_link)

    fade_node = nt.nodes.new("ShaderNodeValue")
    fade_node.name = "Smoke_Fade"
    fade_node.location = (out.location.x - 240, out.location.y + 180)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.location = (out.location.x - 240, out.location.y - 120)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (out.location.x - 60, out.location.y)
    nt.links.new(fade_node.outputs[0], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(prev_sock, mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    for f, alpha_v in fade_keys:
        fade_node.outputs[0].default_value = float(C.clamp(alpha_v, 0.0, 1.0))
        fade_node.outputs[0].keyframe_insert("default_value", frame=int(f))
    _set_fcurve_interpolation(nt, ("Smoke_Fade", "default_value"), "LINEAR")
    return mat
