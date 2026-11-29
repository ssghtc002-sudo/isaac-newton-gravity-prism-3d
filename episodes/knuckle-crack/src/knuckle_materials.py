"""
knuckle_materials.py — V14 3-Layer Anti-Plastic Procedural PBR & Optical X-Ray Shader Factory
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (Blender 5.3.0 Cycles).

Strictly enforces AGENTS.md V14:
  - 3-Layer PBR on every solid surface: Macro color/grime variation + spatially varying Roughness
    (MapRange, NEVER uniform flat roughness) + fine procedural Bump/Normal micro-relief.
  - 100% Local-Space (`ShaderNodeTexCoord.Object`) shading on moving/cutaway anatomy.
  - `LightPath.Is Shadow Ray -> Transparent BSDF` shadow bypass on every glass/fluid/bubble/X-ray shell.
  - Blender 5.3 `ShaderNodeMix` safety: explicit `inputs[2], inputs[3]` (FLOAT) / `inputs[6], inputs[7]` (RGBA).
"""
from __future__ import annotations

import bpy  # type: ignore[import-not-found]


def _mix_rgba(nt, fac_out, col_a: tuple[float, float, float, float], col_b: tuple[float, float, float, float]):
    """Blender 5.3-safe ShaderNodeMix (RGBA) indexing inputs[6], inputs[7]."""
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.clamp_factor = True
    nt.links.new(fac_out, mix.inputs[0])
    mix.inputs[6].default_value = col_a
    mix.inputs[7].default_value = col_b
    return mix.outputs[2]


def _add_shadow_bypass(nt, surface_out):
    """Route LightPath.Is Shadow Ray -> Transparent BSDF so translucent shells never cast black shadows."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(surface_out, mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    return mix_sh.outputs["Shader"]


def make_3layer_pbr(
    name: str,
    col_a: tuple[float, float, float],
    col_b: tuple[float, float, float],
    rough_lo: float,
    rough_hi: float,
    metallic: float = 0.0,
    coat: float = 0.0,
    sss_weight: float = 0.0,
    noise_scale: float = 18.0,
    bump_scale: float = 95.0,
    bump_strength: float = 0.08,
    obj_coord: bpy.types.Object | None = None,
) -> bpy.types.Material:
    """Universal V14 3-layer procedural PBR shader (Macro grime + Roughness MapRange + Micro-bump)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_coord is not None:
        tc.object = obj_coord
    coord_out = tc.outputs["Object"]

    # Layer 1: Macro color/wear breakup
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = noise_scale
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(coord_out, n_macro.inputs["Vector"])

    col_out = _mix_rgba(nt, n_macro.outputs["Fac"], (*col_a, 1.0), (*col_b, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    # Layer 2: Spatially varying roughness via Voronoi + Noise -> MapRange
    n_rough = nt.nodes.new("ShaderNodeTexNoise")
    n_rough.inputs["Scale"].default_value = noise_scale * 2.4
    n_rough.inputs["Detail"].default_value = 8.0
    nt.links.new(coord_out, n_rough.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_lo
    mr.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_rough.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # Layer 3: Micro-surface bump/normal relief
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = bump_scale
    n_micro.inputs["Detail"].default_value = 10.0
    n_micro.inputs["Roughness"].default_value = 0.65
    nt.links.new(coord_out, n_micro.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and sss_weight > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss_weight
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cortical_bone_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Porous trabecular ivory-cream cortical bone with Voronoi micro-pitting & warm marrow SSS."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_coord is not None:
        tc.object = obj_coord
    coord = tc.outputs["Object"]

    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 14.0
    n1.inputs["Detail"].default_value = 8.0
    nt.links.new(coord, n1.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 62.0
    nt.links.new(coord, vor.inputs["Vector"])

    col_out = _mix_rgba(nt, n1.outputs["Fac"], (0.79, 0.73, 0.61, 1.0), (0.62, 0.54, 0.42, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.20
    mr.inputs["From Max"].default_value = 0.80
    mr.inputs["To Min"].default_value = 0.46
    mr.inputs["To Max"].default_value = 0.78
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump_a = nt.nodes.new("ShaderNodeBump")
    bump_a.inputs["Strength"].default_value = 0.16
    bump_a.inputs["Distance"].default_value = 0.003
    nt.links.new(vor.outputs["Distance"], bump_a.inputs["Height"])

    bump_b = nt.nodes.new("ShaderNodeBump")
    bump_b.inputs["Strength"].default_value = 0.09
    bump_b.inputs["Distance"].default_value = 0.002
    nt.links.new(n1.outputs["Fac"], bump_b.inputs["Height"])
    nt.links.new(bump_a.outputs["Normal"], bump_b.inputs["Normal"])
    nt.links.new(bump_b.outputs["Normal"], bsdf.inputs["Normal"])

    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.12

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_hyaline_cartilage_mat(
    name: str,
    healthy_glow_rgb: tuple[float, float, float] | None = None,
    obj_coord: bpy.types.Object | None = None,
) -> bpy.types.Material:
    """Glistening pearlescent blue-white articular hyaline cartilage with wet clearcoat & micro-sheen."""
    mat = make_3layer_pbr(
        name,
        col_a=(0.76, 0.88, 0.94),
        col_b=(0.64, 0.78, 0.86),
        rough_lo=0.07,
        rough_hi=0.18,
        coat=0.82,
        sss_weight=0.35,
        noise_scale=22.0,
        bump_scale=75.0,
        bump_strength=0.035,
        obj_coord=obj_coord,
    )
    if healthy_glow_rgb is not None:
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Emission Color"].default_value = (*healthy_glow_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.65
    return mat


def make_synovial_fluid_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Translucent luminous golden-amber viscous synovial fluid with Cycles shadow bypass."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.96, 0.78, 0.34, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.345
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.88
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
    bsdf.inputs["Emission Color"].default_value = (0.92, 0.68, 0.22, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_coord is not None:
        tc.object = obj_coord
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 8.0
    n.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Light-weight translucent mix so interior cavitation bubble stays razor-sharp!
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.98, 0.88, 0.62, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.32

    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_f.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_f.inputs[2])

    surf = _add_shadow_bypass(nt, mix_f.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat


def make_synovial_capsule_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Fibrous semi-translucent synovial ligament sleeve showing collagen striations + hollow Fresnel rim."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_coord is not None:
        tc.object = obj_coord
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 2.8
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    col_out = _mix_rgba(nt, wave.outputs["Fac"], (0.80, 0.42, 0.44, 1.0), (0.92, 0.72, 0.68, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Facing"], mix_s.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_s.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mix_s.inputs[2])

    surf = _add_shadow_bypass(nt, mix_s.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat


def make_cavitation_bubble_mat(name: str) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Hero refractive iridescent CO2 cavitation bubble with animated glow emission input!
    Combines razor-crisp Fresnel silver-cyan meniscus reflection + shadow bypass so it pops inside golden fluid.
    Returns `(mat, emit_strength_value_node)` for smooth keyframing across Beat 3-5.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.86, 0.98, 1.00, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.72, 0.96, 1.00, 1.0)
    gloss.inputs["Roughness"].default_value = 0.018

    mix_rim = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_rim.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_rim.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_rim.inputs[2])

    # Additive Fresnel cyan rim glow driven by keyframed Value node (AgX-safe)
    val_glow = nt.nodes.new("ShaderNodeValue")
    val_glow.outputs[0].default_value = 1.15

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pow_f.inputs[0])
    pow_f.inputs[1].default_value = 2.2

    mul_e = nt.nodes.new("ShaderNodeMath")
    mul_e.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], mul_e.inputs[0])
    nt.links.new(val_glow.outputs[0], mul_e.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.28, 0.92, 1.00, 1.0)
    nt.links.new(mul_e.outputs["Value"], em.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_rim.outputs["Shader"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])

    surf = _add_shadow_bypass(nt, add_s.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat, val_glow


def make_hollow_xray_skin_mat(
    name: str,
    xray_rgb: tuple[float, float, float] = (0.18, 0.88, 1.00),
    rim_power: float = 3.6,
    strength: float = 1.65,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    V14 Hollow Fresnel X-Ray Shell:
      `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, rim_power))`
    Blends cleanly from photoreal skin (with 3-layer pores + SSS) -> hollow ice-cyan X-ray via `val_xray` (0..1)!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # Photoreal 3-layer skin BSDF
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_skin = nt.nodes.new("ShaderNodeTexNoise")
    n_skin.inputs["Scale"].default_value = 26.0
    n_skin.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n_skin.inputs["Vector"])

    n_pore = nt.nodes.new("ShaderNodeTexNoise")
    n_pore.inputs["Scale"].default_value = 180.0
    n_pore.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], n_pore.inputs["Vector"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    skin_col = _mix_rgba(nt, n_skin.outputs["Fac"], (0.64, 0.41, 0.31, 1.0), (0.52, 0.31, 0.23, 1.0))
    nt.links.new(skin_col, bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.36
    mr.inputs["To Max"].default_value = 0.56
    nt.links.new(n_skin.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.16
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.006
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.0012
    nt.links.new(n_pore.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Hollow Fresnel X-Ray branch (zero opaque center fill!)
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38

    one_minus_bf = nt.nodes.new("ShaderNodeMath")
    one_minus_bf.operation = "SUBTRACT"
    one_minus_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], one_minus_bf.inputs[1])

    cam_front = nt.nodes.new("ShaderNodeMath")
    cam_front.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], cam_front.inputs[0])
    nt.links.new(one_minus_bf.outputs["Value"], cam_front.inputs[1])

    pow_rim = nt.nodes.new("ShaderNodeMath")
    pow_rim.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pow_rim.inputs[0])
    pow_rim.inputs[1].default_value = rim_power

    mul_rim = nt.nodes.new("ShaderNodeMath")
    mul_rim.operation = "MULTIPLY"
    nt.links.new(cam_front.outputs["Value"], mul_rim.inputs[0])
    nt.links.new(pow_rim.outputs["Value"], mul_rim.inputs[1])

    mul_str = nt.nodes.new("ShaderNodeMath")
    mul_str.operation = "MULTIPLY"
    nt.links.new(mul_rim.outputs["Value"], mul_str.inputs[0])
    mul_str.inputs[1].default_value = strength

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*xray_rgb, 1.0)
    nt.links.new(mul_str.outputs["Value"], em.inputs["Strength"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_xr = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(trans.outputs["BSDF"], add_xr.inputs[0])
    nt.links.new(em.outputs["Emission"], add_xr.inputs[1])

    val_xray = nt.nodes.new("ShaderNodeValue")
    val_xray.outputs[0].default_value = 0.0

    mix_all = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(val_xray.outputs[0], mix_all.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_all.inputs[1])
    nt.links.new(add_xr.outputs["Shader"], mix_all.inputs[2])

    surf = _add_shadow_bypass(nt, mix_all.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat, val_xray


def make_additive_glow_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 1.75,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """Open-ended camera-ray front-facing additive glow shader (for cyan toroidal vortex rings & arrows)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    one_minus_bf = nt.nodes.new("ShaderNodeMath")
    one_minus_bf.operation = "SUBTRACT"
    one_minus_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], one_minus_bf.inputs[1])

    gate = nt.nodes.new("ShaderNodeMath")
    gate.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], gate.inputs[0])
    nt.links.new(one_minus_bf.outputs["Value"], gate.inputs[1])

    val_str = nt.nodes.new("ShaderNodeValue")
    val_str.outputs[0].default_value = strength

    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(gate.outputs["Value"], mul_s.inputs[0])
    nt.links.new(val_str.outputs[0], mul_s.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    nt.links.new(mul_s.outputs["Value"], em.inputs["Strength"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(trans.outputs["BSDF"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])

    nt.links.new(add_s.outputs["Shader"], out.inputs["Surface"])
    return mat, val_str
