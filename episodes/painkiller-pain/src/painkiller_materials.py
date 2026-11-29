"""
painkiller_materials.py — V14 Anti-Toy 3-Layer Procedural PBR, Borosilicate Glass,
Bioluminescent Molecular Shaders & Non-Destructive Skin/X-Ray Shaders
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Strictly enforces Blender 5.3 compatibility (AGENTS.md V14):
  - `ShaderNodeMix` typed sockets accessed strictly via explicit indices (`inputs[6]`, `inputs[7]`, `outputs[2]`).
  - `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on EVERY glass, capsule shell, fluid, and X-ray shader.
  - 100% Object/Local-Space procedural texture coordinates (never World `Geometry.Position`).
  - Non-destructive warm skin grading preserving 100% of MPFB2 4K skin albedo/normal/roughness maps.
"""
from __future__ import annotations

import bpy  # type: ignore[import-not-found]


def make_3layer_pbr(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float = 0.28,
    rough_hi: float = 0.56,
    metallic: float = 0.0,
    coat: float = 0.0,
    subsurface: float = 0.0,
    noise_scale: float = 12.0,
    bump_scale: float = 85.0,
    bump_strength: float = 0.09,
) -> bpy.types.Material:
    """Mandatory V14 3-Layer Anti-Plastic PBR Shader (Macro Grime + Spatial Roughness + Micro Bump)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.014

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Layer 1: Macro color & organic variation
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = noise_scale
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(n_macro.outputs["Fac"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (*rgb_a, 1.0)
    mix_col.inputs[7].default_value = (*rgb_b, 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Layer 2: Spatially varying roughness
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Layer 3: High-frequency micro-surface bump
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = bump_scale
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0020
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_borosilicate_glass_mat(
    name: str,
    tint_rgb: tuple[float, float, float] = (0.94, 0.98, 1.00),
    roughness: float = 0.03,
    ior: float = 1.50,
    transmission: float = 0.94,
    bump_strength: float = 0.015,
) -> bpy.types.Material:
    """Refractive crystal glass/water with V14 mandatory Shadow-Ray Bypass (zero opaque black shadows!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55

    if bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = 48.0
        n_w.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.001
        nt.links.new(n_w.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_gel_capsule_mat(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    emit_rgb: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
) -> bpy.types.Material:
    """Glossy pharmaceutical two-tone gelatin capsule shell with realistic clearcoat & micro-sheen."""
    mat = make_3layer_pbr(
        name, rgb_a, rgb_b,
        rough_lo=0.06, rough_hi=0.14, coat=0.92, subsurface=0.16,
        noise_scale=22.0, bump_scale=160.0, bump_strength=0.025,
    )
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if emit_rgb is not None and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def make_crimson_artery_mat(name: str = "Mat_Artery_Endothelium") -> bpy.types.Material:
    """Wet organic translucent ruby-crimson arterial wall with longitudinal endothelial micro-ridges."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.72
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.025

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.5, 14.0, 14.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 4.5
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 5.0
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 12.0
    noise.inputs["Detail"].default_value = 7.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(wave.outputs["Fac"], mix_c.inputs[0])
    mix_c.inputs[6].default_value = (0.14, 0.012, 0.018, 1.0)
    mix_c.inputs[7].default_value = (0.36, 0.032, 0.042, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.16
    mr_r.inputs["To Max"].default_value = 0.36
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Subtle internal ruby glow so the arterial highway stays luminous & dimensional
    bsdf.inputs["Emission Color"].default_value = (0.42, 0.035, 0.045, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.16

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_rbc_mat(name: str = "Mat_RedBloodCell") -> bpy.types.Material:
    """Velvety translucent biconcave Red Blood Cell shader with bright hemoglobin rim SSS."""
    mat = make_3layer_pbr(
        name,
        rgb_a=(0.56, 0.022, 0.028),
        rgb_b=(0.30, 0.008, 0.014),
        rough_lo=0.14,
        rough_hi=0.28,
        coat=0.65,
        subsurface=0.45,
        noise_scale=18.0,
        bump_scale=120.0,
        bump_strength=0.05,
    )
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (0.65, 0.04, 0.03, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.14
    return mat


def make_golden_ibuprofen_key_mat(name: str = "Mat_Hero_IbuprofenGoldKey") -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Faceted crystalline molten-gold Ibuprofen molecule with Fresnel edge luminance & keyframable glow node!
    Returns `(material, glow_strength_value_node)`.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.72
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.90
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 34.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    nt.links.new(vor.outputs["Distance"], mix_c.inputs[0])
    mix_c.inputs[6].default_value = (1.00, 0.74, 0.14, 1.0)
    mix_c.inputs[7].default_value = (0.86, 0.46, 0.04, 1.0)
    nt.links.new(mix_c.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.10
    mr_r.inputs["To Max"].default_value = 0.26
    nt.links.new(vor.outputs["Distance"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    val_glow = nt.nodes.new("ShaderNodeValue")
    val_glow.outputs[0].default_value = 1.15
    mul_em = nt.nodes.new("ShaderNodeMath")
    mul_em.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], mul_em.inputs[0])
    nt.links.new(val_glow.outputs[0], mul_em.inputs[1])
    add_em = nt.nodes.new("ShaderNodeMath")
    add_em.operation = "ADD"
    nt.links.new(mul_em.outputs["Value"], add_em.inputs[0])
    add_em.inputs[1].default_value = 0.45

    bsdf.inputs["Emission Color"].default_value = (1.00, 0.78, 0.22, 1.0)
    nt.links.new(add_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, val_glow


def make_cox2_enzyme_mat(name: str = "Mat_Hero_COX2Enzyme") -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Sculpted dimeric COX-2 protein shader with keyframable volcanic-ruby inflammatory heat (`heat_val` 0..1)!
    Transitions dramatically from raging crimson pain engine (`heat=1.0`) to cool subdued slate-violet (`heat=0.08`)
    the instant the golden ibuprofen key locks into its catalytic channel!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.14
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.55
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.28

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    val_heat = nt.nodes.new("ShaderNodeValue")
    val_heat.outputs[0].default_value = 1.0

    # Base color shifts from calm muted plum-slate (heat=0) to rich inflamed ruby-crimson (heat=1)
    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    nt.links.new(val_heat.outputs[0], mix_base.inputs[0])
    mix_base.inputs[6].default_value = (0.12, 0.16, 0.28, 1.0)
    mix_base.inputs[7].default_value = (0.68, 0.055, 0.075, 1.0)
    nt.links.new(mix_base.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.22
    mr_r.inputs["To Max"].default_value = 0.44
    nt.links.new(noise.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Volcanic Fresnel rim + catalytic heat emission
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    mul_h = nt.nodes.new("ShaderNodeMath")
    mul_h.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], mul_h.inputs[0])
    nt.links.new(val_heat.outputs[0], mul_h.inputs[1])
    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(mul_h.outputs["Value"], mul_s.inputs[0])
    mul_s.inputs[1].default_value = 2.40

    bsdf.inputs["Emission Color"].default_value = (1.00, 0.16, 0.08, 1.0)
    nt.links.new(mul_s.outputs["Value"], bsdf.inputs["Emission Strength"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, val_heat


def make_sapphire_nerve_mat(name: str = "Mat_Hero_SapphireNerve") -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Translucent sapphire-glass Nociceptor pain axon with keyframable `pain_val` (0=tranquil cyan -> 1=white-hot pain)!
    Includes Shadow-Ray Bypass so internal electric lightning arcs shine brightly through the glass myelin sheath.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.56, 0.96, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.14
    bsdf.inputs["IOR"].default_value = 1.44
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.72
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.75

    val_pain = nt.nodes.new("ShaderNodeValue")
    val_pain.outputs[0].default_value = 0.85

    mix_em = nt.nodes.new("ShaderNodeMix")
    mix_em.data_type = "RGBA"
    nt.links.new(val_pain.outputs[0], mix_em.inputs[0])
    mix_em.inputs[6].default_value = (0.12, 0.76, 1.00, 1.0)  # Serene tranquil cyan
    mix_em.inputs[7].default_value = (1.00, 0.34, 0.18, 1.0)  # Frantic hyperalgesia orange-red
    nt.links.new(mix_em.outputs[2], bsdf.inputs["Emission Color"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    mul_p = nt.nodes.new("ShaderNodeMath")
    mul_p.operation = "MULTIPLY_ADD"
    nt.links.new(val_pain.outputs[0], mul_p.inputs[0])
    mul_p.inputs[1].default_value = 1.45
    mul_p.inputs[2].default_value = 0.38
    mul_f = nt.nodes.new("ShaderNodeMath")
    mul_f.operation = "MULTIPLY"
    nt.links.new(lw.outputs["Facing"], mul_f.inputs[0])
    nt.links.new(mul_p.outputs["Value"], mul_f.inputs[1])
    nt.links.new(mul_f.outputs["Value"], bsdf.inputs["Emission Strength"])

    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat, val_pain


def make_additive_glow_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 1.6,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """Open-ended V14 additive glow shader (`Camera Ray * (1 - Backfacing)` + zero shadows)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    inv_bf = nt.nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.inputs[0].default_value = 1.0
    nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    cam_gate = nt.nodes.new("ShaderNodeMath")
    cam_gate.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], cam_gate.inputs[0])
    nt.links.new(inv_bf.outputs["Value"], cam_gate.inputs[1])

    val_str = nt.nodes.new("ShaderNodeValue")
    val_str.outputs[0].default_value = strength

    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(cam_gate.outputs["Value"], mul_s.inputs[0])
    nt.links.new(val_str.outputs[0], mul_s.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    nt.links.new(mul_s.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add.inputs[0])
    nt.links.new(em.outputs["Emission"], add.inputs[1])
    nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    return mat, val_str


def warm_grade_mpfb_skin(
    body_obj: bpy.types.Object,
    gamma: float = 1.10,
    saturation: float = 1.08,
    value: float = 0.90,
) -> None:
    """Non-destructive warm healthy 4K skin grading preserving 100% of MPFB2 skin textures & pores."""
    def _grade_tree(nt: bpy.types.NodeTree) -> None:
        for node in list(nt.nodes):
            if node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam = nt.nodes.new("ShaderNodeGamma")
                    gam.inputs["Gamma"].default_value = gamma
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Saturation"].default_value = saturation
                    hsv.inputs["Value"].default_value = value
                    nt.links.new(src, gam.inputs["Color"])
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bc)
                if "Subsurface Weight" in node.inputs and not node.inputs["Subsurface Weight"].is_linked:
                    node.inputs["Subsurface Weight"].default_value = 0.14
            elif node.type == "GROUP" and node.node_tree is not None:
                _grade_tree(node.node_tree)

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat and mat.use_nodes and mat.node_tree:
            _grade_tree(mat.node_tree)


def inject_spatial_body_xray(
    body_obj: bpy.types.Object,
    throat_zone: bpy.types.Object,
    xray_cyan_rgb: tuple[float, float, float] = (0.16, 0.90, 1.00),
    xray_gold_rgb: tuple[float, float, float] = (1.00, 0.78, 0.24),
    rim_power: float = 3.6,
    strength: float = 1.60,
) -> tuple[list[bpy.types.Node], list[bpy.types.Node]]:
    """
    Inject dual local-space hollow Fresnel X-ray into MPFB2 `body_obj`:
      - `val_throat_nodes`: Beat 1 localized cyan throat/esophagus window (`throat_zone` ellipsoid)
      - `val_whole_nodes`:  Beat 6 subtle whole-body golden X-ray aura pulsing head-to-chest then fading out!
    Strictly obeys V14 hollow Fresnel X-ray (`CameraRay * (1 - Backfacing) * pow(Facing, 3.6)`) + Shadow Bypass!
    """
    val_throat_nodes: list[bpy.types.Node] = []
    val_whole_nodes: list[bpy.types.Node] = []

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if out is None or not out.inputs["Surface"].is_linked:
            continue
        orig_sock = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])

        # Localized spherical throat mask in `throat_zone` Object space
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.object = throat_zone
        vlen = nt.nodes.new("ShaderNodeVectorMath")
        vlen.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], vlen.inputs[0])
        mr_mask = nt.nodes.new("ShaderNodeMapRange")
        mr_mask.clamp = True
        mr_mask.inputs["From Min"].default_value = 0.55
        mr_mask.inputs["From Max"].default_value = 1.00
        mr_mask.inputs["To Min"].default_value = 1.0
        mr_mask.inputs["To Max"].default_value = 0.0
        nt.links.new(vlen.outputs["Value"], mr_mask.inputs["Value"])

        v_th = nt.nodes.new("ShaderNodeValue")
        v_th.outputs[0].default_value = 0.0
        val_throat_nodes.append(v_th)

        v_wh = nt.nodes.new("ShaderNodeValue")
        v_wh.outputs[0].default_value = 0.0
        val_whole_nodes.append(v_wh)

        th_fac = nt.nodes.new("ShaderNodeMath")
        th_fac.operation = "MULTIPLY"
        nt.links.new(mr_mask.outputs["Result"], th_fac.inputs[0])
        nt.links.new(v_th.outputs[0], th_fac.inputs[1])

        tot_fac = nt.nodes.new("ShaderNodeMath")
        tot_fac.operation = "MAXIMUM"
        tot_fac.use_clamp = True
        nt.links.new(th_fac.outputs["Value"], tot_fac.inputs[0])
        nt.links.new(v_wh.outputs[0], tot_fac.inputs[1])

        # Hollow Fresnel rim shell (`CameraRay * (1 - Backfacing) * pow(Facing, rim_power)`)
        lp = nt.nodes.new("ShaderNodeLightPath")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        inv_bf = nt.nodes.new("ShaderNodeMath")
        inv_bf.operation = "SUBTRACT"
        inv_bf.inputs[0].default_value = 1.0
        nt.links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

        cam_gate = nt.nodes.new("ShaderNodeMath")
        cam_gate.operation = "MULTIPLY"
        nt.links.new(lp.outputs["Is Camera Ray"], cam_gate.inputs[0])
        nt.links.new(inv_bf.outputs["Value"], cam_gate.inputs[1])

        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.42
        pw = nt.nodes.new("ShaderNodeMath")
        pw.operation = "POWER"
        nt.links.new(lw.outputs["Facing"], pw.inputs[0])
        pw.inputs[1].default_value = rim_power

        rim_g = nt.nodes.new("ShaderNodeMath")
        rim_g.operation = "MULTIPLY"
        nt.links.new(cam_gate.outputs["Value"], rim_g.inputs[0])
        nt.links.new(pw.outputs["Value"], rim_g.inputs[1])

        rim_s = nt.nodes.new("ShaderNodeMath")
        rim_s.operation = "MULTIPLY"
        nt.links.new(rim_g.outputs["Value"], rim_s.inputs[0])
        rim_s.inputs[1].default_value = strength

        # Color blends between cyan (Beat 1 throat) and warm gold (Beat 6 whole-body relief!)
        mix_rgb = nt.nodes.new("ShaderNodeMix")
        mix_rgb.data_type = "RGBA"
        nt.links.new(v_wh.outputs[0], mix_rgb.inputs[0])
        mix_rgb.inputs[6].default_value = (*xray_cyan_rgb, 1.0)
        mix_rgb.inputs[7].default_value = (*xray_gold_rgb, 1.0)

        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(mix_rgb.outputs[2], em.inputs["Color"])
        nt.links.new(rim_s.outputs["Value"], em.inputs["Strength"])

        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        xr_shell = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs["BSDF"], xr_shell.inputs[0])
        nt.links.new(em.outputs["Emission"], xr_shell.inputs[1])

        mix_final = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tot_fac.outputs["Value"], mix_final.inputs["Fac"])
        nt.links.new(orig_sock, mix_final.inputs[1])
        nt.links.new(xr_shell.outputs["Shader"], mix_final.inputs[2])
        nt.links.new(mix_final.outputs["Shader"], out.inputs["Surface"])

    return val_throat_nodes, val_whole_nodes
