"""
heli_materials.py — Photorealistic PBR Material Factory (V3 Pro) for Episode #5:
"Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (Blender 5.3.0 Cycles OPTIX + AgX Punchy).

Eliminates flat plastic shaders completely:
  - Weathered Satin/Matte Rescue Crimson & Off-White Aircraft Paint (micro-roughness variation + subtle panel grime)
  - Angular Matte Graphite Anti-Glare Nose & Anodized Titanium / Heat-Blued Turbine Exhausts
  - Grazing-Fresnel Cockpit Windshield Glass with Shadow-Ray Bypass + Animated Fly-Through Opacity Fade!
  - Local-Space Hollow Fresnel X-Ray Cowling Shader (`ShaderNodeTexCoord.Object` -> `Heli_Root`, zero world bleed)
  - Matte Tactical Olive-Drab Nomex Woven Twill Flight Suit & Charcoal Flight Glove Shaders
  - Strictly uses Blender 5.3.0 safe `C.get_mix_sockets()` (inputs[2:] indexing).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import heli_contract as C


def make_pbr(
    name: str,
    rgb: tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.45,
    coat: float = 0.0,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_str: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emit_rgb is not None and emit_str > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = min(2.0, emit_str)
    return mat


def make_weathered_aircraft_paint(
    name: str,
    base_rgb: tuple[float, float, float],
    grime_rgb: tuple[float, float, float],
    rough_lo: float = 0.28,
    rough_hi: float = 0.52,
    metallic: float = 0.10,
    coat: float = 0.22,
    bump_str: float = 0.035,
) -> bpy.types.Material:
    """Realistic satin/matte aircraft paint with subtle weathering, roughness variation & panel micro-bump (no toy gloss!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 2.4
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 24.0
    n_fine.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    # Color weathering blend (subtle oil/soot/panel tone shift)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    fc, ca, cb = C.get_mix_sockets(mix_c)
    ca.default_value = (*base_rgb, 1.0)
    cb.default_value = (*grime_rgb, 1.0)
    mr_c = nt.nodes.new("ShaderNodeMapRange")
    mr_c.clamp = True
    mr_c.inputs["From Min"].default_value = 0.35
    mr_c.inputs["From Max"].default_value = 0.80
    mr_c.inputs["To Min"].default_value = 0.0
    mr_c.inputs["To Max"].default_value = 0.28
    nt.links.new(n_macro.outputs["Fac"], mr_c.inputs["Value"])
    nt.links.new(mr_c.outputs["Result"], fc)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    # Roughness variation (prevents uniform CGI plastic highlights!)
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["From Min"].default_value = 0.25
    mr_r.inputs["From Max"].default_value = 0.78
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.16

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cockpit_glass_mat(
    name: str,
    tint_rgb: tuple[float, float, float] = (0.76, 0.86, 0.96),
    fresnel_blend: float = 0.22,
    keyframe_flythrough: bool = False,
    total_frames: int = C.TOTAL_FRAMES,
) -> bpy.types.Material:
    """
    Ultra-clean Real-World Aircraft Glazing:
      - Routes `LightPath.Is Shadow Ray -> Transparent BSDF` so Cycles never casts black shadows inside cabin!
      - Shows subtle grazing sky reflections from outside while keeping both pilots crystal clear inside!
      - When `keyframe_flythrough=True`, smoothly fades camera-ray opacity to 0.0 during Beat 1B & Beat 5A
        so the camera flies straight through the center windshield with zero flash or near-clip edge!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = fresnel_blend
    lp = nt.nodes.new("ShaderNodeLightPath")

    val_op = nt.nodes.new("ShaderNodeValue")
    val_op.outputs["Value"].default_value = 1.0

    # Reflection factor = Fresnel * 0.38 * CameraRay * Opacity (shadows always 100% transparent!)
    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    m1.inputs[1].default_value = 0.36
    nt.links.new(lw.outputs["Fresnel"], m1.inputs[0])

    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(val_op.outputs["Value"], m2.inputs[1])

    m3 = nt.nodes.new("ShaderNodeMath")
    m3.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], m3.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], m3.inputs[1])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.96, 0.98, 1.00, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (*tint_rgb, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m3.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out.inputs["Surface"])

    if keyframe_flythrough:
        kfs = sorted(
            set(range(88, 120, 3))
            | set(range(232, 266, 3))
            | set(range(1276, 1300, 3))
            | set(range(1442, 1468, 3))
            | {1, total_frames}
        )
        for f in kfs:
            val_op.outputs["Value"].default_value = float(C.windshield_opacity_at(float(f)))
            val_op.outputs["Value"].keyframe_insert("default_value", frame=f)

    return mat


def make_xray_cowling_mat(
    name: str,
    solid_rgb: tuple[float, float, float],
    xray_val_holder: list[Any],
    heli_root: bpy.types.Object,
) -> bpy.types.Material:
    """
    Local-Space Hollow Fresnel X-Ray Cowling Shader (V12 & Blender 5.3.0 Safe):
      - Solid weathered aircraft paint outside Beat 2 (`xray = 0.0`).
      - Sweeps smoothly into crystal hollow cyan Fresnel X-ray (`pow(Facing, 3.8) * CameraRay * (1-Backfacing)`)
        during Beat 2 so the 12 golden cam sprags & seized crimson turbine shine vividly inside!
      - Routes `LightPath.Is Shadow Ray -> Transparent` when X-ray active so clutch catches crisp studio light!
    """
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*solid_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.14
    bsdf.inputs["Roughness"].default_value = 0.36
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22

    # Local-space coordinate driven strictly off Heli_Root (zero world drift!)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.object = heli_root
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    val_x = nt.nodes.new("ShaderNodeValue")
    val_x.outputs["Value"].default_value = 0.0
    xray_val_holder.append(val_x)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lp = nt.nodes.new("ShaderNodeLightPath")

    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    pow_f.inputs[1].default_value = 3.8
    nt.links.new(lw.outputs["Facing"], pow_f.inputs[0])

    m_rim = nt.nodes.new("ShaderNodeMath")
    m_rim.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], m_rim.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], m_rim.inputs[1])

    m_cam = nt.nodes.new("ShaderNodeMath")
    m_cam.operation = "MULTIPLY"
    nt.links.new(m_rim.outputs["Value"], m_cam.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], m_cam.inputs[1])

    m_em = nt.nodes.new("ShaderNodeMath")
    m_em.operation = "MULTIPLY"
    m_em.inputs[1].default_value = 1.35  # AgX-safe hollow cyan X-ray rim glow (zero flat fill!)
    nt.links.new(m_cam.outputs["Value"], m_em.inputs[0])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.14, 0.84, 1.00, 1.0)
    nt.links.new(m_em.outputs["Value"], emit.inputs["Strength"])

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_x = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(transp.outputs["BSDF"], add_x.inputs[0])
    nt.links.new(emit.outputs["Emission"], add_x.inputs[1])

    # Blend Solid -> Hollow Fresnel X-Ray
    mix_main = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(val_x.outputs["Value"], mix_main.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_main.inputs[1])
    nt.links.new(add_x.outputs["Shader"], mix_main.inputs[2])

    # Shadow ray bypass when X-ray active
    m_sh = nt.nodes.new("ShaderNodeMath")
    m_sh.operation = "MULTIPLY"
    nt.links.new(val_x.outputs["Value"], m_sh.inputs[0])
    nt.links.new(lp.outputs["Is Shadow Ray"], m_sh.inputs[1])

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(m_sh.outputs["Value"], mix_sh.inputs["Fac"])
    nt.links.new(mix_main.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[2])

    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_nomex_twill_mat(
    name: str,
    rgb: tuple[float, float, float] = (0.115, 0.148, 0.088),
    roughness: float = 0.89,
) -> bpy.types.Material:
    """Authentic matte tactical olive-drab Nomex woven-twill flight suit / flight glove shader (zero plastic!)."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.30

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 110.0
    noise.inputs["Detail"].default_value = 5.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
