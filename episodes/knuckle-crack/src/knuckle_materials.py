"""
knuckle_materials.py — V14 High-Contrast 3-Layer Anatomical PBR & Optical X-Ray Shader Factory
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (Blender 5.3.0 Cycles).

Overhauled to eliminate blown-out milky highlights & flat plastic glare:
  - Aged warm ivory cortical bone with darkened Voronoi trabecular pores & fibrous relief (NEVER clips white!).
  - Distinct pale ice-blue pearlescent wet hyaline cartilage caps separating cleanly from bone & golden fluid.
  - Deep crimson-rose anatomical dermis/muscle/tendon cutaway wall framing the open `-Y` finger cross-section.
  - Crystal-clear golden-amber synovial fluid meniscus (tinted Transparent + Fresnel Glossy + shadow bypass).
  - High-contrast dark-rimmed refractive CO2 cavitation bubble (pops sharply inside amber fluid!).
  - Local-space Spatial Hand X-Ray Injection for real 4K MPFB2 character skin (turns ONLY the hand into hollow
    cyan Fresnel X-ray while keeping face, eyes, neck & sweater 100% photoreal!).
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

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = noise_scale
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(coord_out, n_macro.inputs["Vector"])

    col_out = _mix_rgba(nt, n_macro.outputs["Fac"], (*col_a, 1.0), (*col_b, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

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
            bsdf.inputs["Subsurface Scale"].default_value = 0.006

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_cortical_bone_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """High-contrast aged ivory-ochre cortical bone with darkened Voronoi trabecular pores (zero whiteout!)."""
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
    n1.inputs["Scale"].default_value = 16.0
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.64
    nt.links.new(coord, n1.inputs["Vector"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 78.0
    nt.links.new(coord, vor.inputs["Vector"])

    # Combine noise & Voronoi pore darkening so trabecular texture reads crisp even at 720p!
    pore_mix = nt.nodes.new("ShaderNodeMath")
    pore_mix.operation = "MULTIPLY"
    nt.links.new(n1.outputs["Fac"], pore_mix.inputs[0])
    nt.links.new(vor.outputs["Distance"], pore_mix.inputs[1])

    col_out = _mix_rgba(nt, pore_mix.outputs["Value"], (0.36, 0.29, 0.20, 1.0), (0.68, 0.61, 0.48, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.18
    mr.inputs["From Max"].default_value = 0.82
    mr.inputs["To Min"].default_value = 0.48
    mr.inputs["To Max"].default_value = 0.82
    nt.links.new(n1.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump_a = nt.nodes.new("ShaderNodeBump")
    bump_a.inputs["Strength"].default_value = 0.24
    bump_a.inputs["Distance"].default_value = 0.0032
    nt.links.new(vor.outputs["Distance"], bump_a.inputs["Height"])

    bump_b = nt.nodes.new("ShaderNodeBump")
    bump_b.inputs["Strength"].default_value = 0.12
    bump_b.inputs["Distance"].default_value = 0.0022
    nt.links.new(n1.outputs["Fac"], bump_b.inputs["Height"])
    nt.links.new(bump_a.outputs["Normal"], bump_b.inputs["Normal"])
    nt.links.new(bump_b.outputs["Normal"], bsdf.inputs["Normal"])

    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.10

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_hyaline_cartilage_mat(
    name: str,
    healthy_glow_rgb: tuple[float, float, float] | None = None,
    glow_strength: float = 0.95,
    obj_coord: bpy.types.Object | None = None,
) -> bpy.types.Material:
    """Cool pale ice-blue glistening hyaline articular cartilage clearly distinct from warm ivory bone."""
    mat = make_3layer_pbr(
        name,
        col_a=(0.44, 0.72, 0.86),
        col_b=(0.30, 0.56, 0.72),
        rough_lo=0.06,
        rough_hi=0.16,
        coat=0.92,
        sss_weight=0.22,
        noise_scale=24.0,
        bump_scale=90.0,
        bump_strength=0.035,
        obj_coord=obj_coord,
    )
    if healthy_glow_rgb is not None:
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Emission Color"].default_value = (*healthy_glow_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = glow_strength
    return mat


def make_cutaway_skin_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Photoreal 3-layer outer finger skin with dorsal pores & restrained SSS for Stage B cutaway."""
    return make_3layer_pbr(
        name,
        col_a=(0.54, 0.33, 0.24),
        col_b=(0.40, 0.23, 0.16),
        rough_lo=0.40,
        rough_hi=0.60,
        coat=0.08,
        sss_weight=0.14,
        noise_scale=18.0,
        bump_scale=165.0,
        bump_strength=0.085,
        obj_coord=obj_coord,
    )


def make_cutaway_tissue_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Rich anatomical crimson-rose subcutaneous tissue & muscle cross-section rim framing the open cutaway."""
    return make_3layer_pbr(
        name,
        col_a=(0.46, 0.085, 0.095),
        col_b=(0.24, 0.038, 0.048),
        rough_lo=0.22,
        rough_hi=0.42,
        coat=0.45,
        sss_weight=0.16,
        noise_scale=24.0,
        bump_scale=110.0,
        bump_strength=0.14,
        obj_coord=obj_coord,
    )


def make_tendon_ligament_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """Fibrous pearl-rose extensor/flexor tendon & inner synovial capsule with longitudinal collagen striations."""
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
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 22.0
    wave.inputs["Distortion"].default_value = 2.4
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    col_out = _mix_rgba(nt, wave.outputs["Fac"], (0.58, 0.34, 0.36, 1.0), (0.76, 0.62, 0.58, 1.0))
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.52

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.0025
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_synovial_fluid_mat(name: str, obj_coord: bpy.types.Object | None = None) -> bpy.types.Material:
    """
    Crystal-clear honey-amber synovial fluid meniscus (NEVER milky white!).
    Uses rich golden-tinted Transparent BSDF in the center + sharp Fresnel glossy amber reflection on edges
    + shadow bypass so the bones, cartilage caps, and dark-rimmed cavitation bubble stay razor-sharp inside!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    if obj_coord is not None:
        tc.object = obj_coord
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 12.0
    n.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(n.outputs["Fac"], bump.inputs["Height"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.96, 0.72, 0.24, 1.0)

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (1.00, 0.80, 0.30, 1.0)
    gloss.inputs["Roughness"].default_value = 0.035
    nt.links.new(bump.outputs["Normal"], gloss.inputs["Normal"])

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    nt.links.new(bump.outputs["Normal"], lw.inputs["Normal"])

    mix_f = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_f.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_f.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_f.inputs[2])

    # Ultra-subtle honey edge glow (0.08 max, camera-ray only) for warm jewel depth without fogging!
    lp = nt.nodes.new("ShaderNodeLightPath")
    pow_r = nt.nodes.new("ShaderNodeMath")
    pow_r.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pow_r.inputs[0])
    pow_r.inputs[1].default_value = 2.6

    mul_c = nt.nodes.new("ShaderNodeMath")
    mul_c.operation = "MULTIPLY"
    nt.links.new(lp.outputs["Is Camera Ray"], mul_c.inputs[0])
    nt.links.new(pow_r.outputs["Value"], mul_c.inputs[1])

    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(mul_c.outputs["Value"], mul_s.inputs[0])
    mul_s.inputs[1].default_value = 0.22

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.98, 0.68, 0.16, 1.0)
    nt.links.new(mul_s.outputs["Value"], em.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_f.outputs["Shader"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])

    surf = _add_shadow_bypass(nt, add_s.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat


def make_cavitation_bubble_mat(name: str) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    High-Contrast Optical CO2 Cavitation Bubble (real air-in-liquid total internal reflection look!):
      - Deep sapphire-cyan crystal core tint so it stands out dramatically against warm golden synovial fluid.
      - Dark total-internal-reflection meniscus ring (`Diffuse/Principled` deep navy band at mid-grazing angle).
      - Razor-crisp wet specular glint (`Glossy BSDF Roughness=0.012`) + animated electric-cyan outer Fresnel rim!
    Returns `(mat, emit_strength_value_node)` for keyframing across Beats 3-5.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34

    # Core crystal transparency tinted cool sapphire-ice (high color contrast vs golden fluid!)
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.48, 0.86, 0.98, 1.0)

    # Crisp dark-refractive meniscus rim + mirror-sharp specular catchlight
    dark_rim = nt.nodes.new("ShaderNodeBsdfPrincipled")
    dark_rim.inputs["Base Color"].default_value = (0.015, 0.08, 0.14, 1.0)
    dark_rim.inputs["Roughness"].default_value = 0.025
    if "Coat Weight" in dark_rim.inputs:
        dark_rim.inputs["Coat Weight"].default_value = 1.0
    if "Coat Roughness" in dark_rim.inputs:
        dark_rim.inputs["Coat Roughness"].default_value = 0.01

    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value = (0.78, 0.96, 1.00, 1.0)
    gloss.inputs["Roughness"].default_value = 0.012

    # Layer 1: center transparent -> mid-rim dark refractive band
    mr_dark = nt.nodes.new("ShaderNodeMapRange")
    mr_dark.inputs["From Min"].default_value = 0.32
    mr_dark.inputs["From Max"].default_value = 0.68
    mr_dark.inputs["To Min"].default_value = 0.0
    mr_dark.inputs["To Max"].default_value = 0.78
    nt.links.new(lw.outputs["Facing"], mr_dark.inputs["Value"])

    mix_core = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr_dark.outputs["Result"], mix_core.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_core.inputs[1])
    nt.links.new(dark_rim.outputs["BSDF"], mix_core.inputs[2])

    # Layer 2: sharp Fresnel specular glint on outer edge
    mix_spec = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lw.outputs["Fresnel"], mix_spec.inputs["Fac"])
    nt.links.new(mix_core.outputs["Shader"], mix_spec.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mix_spec.inputs[2])

    # Layer 3: keyframed electric-cyan Fresnel halo peaking on f=1050 partial collapse!
    val_glow = nt.nodes.new("ShaderNodeValue")
    val_glow.outputs[0].default_value = 0.95

    pow_f = nt.nodes.new("ShaderNodeMath")
    pow_f.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pow_f.inputs[0])
    pow_f.inputs[1].default_value = 3.2

    mul_e = nt.nodes.new("ShaderNodeMath")
    mul_e.operation = "MULTIPLY"
    nt.links.new(pow_f.outputs["Value"], mul_e.inputs[0])
    nt.links.new(val_glow.outputs[0], mul_e.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.20, 0.92, 1.00, 1.0)
    nt.links.new(mul_e.outputs["Value"], em.inputs["Strength"])

    add_s = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(mix_spec.outputs["Shader"], add_s.inputs[0])
    nt.links.new(em.outputs["Emission"], add_s.inputs[1])

    surf = _add_shadow_bypass(nt, add_s.outputs["Shader"])
    nt.links.new(surf, out.inputs["Surface"])
    return mat, val_glow


def warm_grade_mpfb_skin(
    body_obj: bpy.types.Object,
    gamma: float = 1.16,
    saturation: float = 1.16,
    value: float = 0.84,
) -> None:
    """
    Non-destructively warm & deepen MPFB2's 4K ENHANCED_SSS skin (preserving 100% of pores, lip tone &
    brow shadows while eliminating chalky pale mannequin brightness under AgX!).
    """
    visited: set[int] = set()

    def _walk(nt) -> None:
        if nt is None or id(nt) in visited:
            return
        visited.add(id(nt))
        for node in nt.nodes:
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is None:
                    continue
                if bc.is_linked:
                    src_sock = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam = nt.nodes.new("ShaderNodeGamma")
                    gam.inputs["Gamma"].default_value = gamma
                    nt.links.new(src_sock, gam.inputs["Color"])
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Hue"].default_value = 0.495
                    hsv.inputs["Saturation"].default_value = saturation
                    hsv.inputs["Value"].default_value = value
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.42

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        _walk(mat.node_tree)


def inject_spatial_hand_xray(
    body_obj: bpy.types.Object,
    scan_zone_l: bpy.types.Object,
    scan_zone_r: bpy.types.Object,
    xray_rgb: tuple[float, float, float] = (0.18, 0.88, 1.00),
    rim_power: float = 3.2,
    strength: float = 1.65,
) -> tuple[list[bpy.types.Node], list[bpy.types.Node]]:
    """
    Non-destructively splice a Spatial Local-Space Hand X-Ray Mask into every material slot of the
    4K MPFB2 character body!
      - Inside `scan_zone_l` (unit sphere scaled around the Left Hand) OR `scan_zone_r` (Right Hand),
        blends smoothly from photoreal 4K ENHANCED_SSS skin -> V14 Hollow Cyan Fresnel X-Ray + shadow bypass!
      - Outside the hand spheres (face, eyes, neck, arms, torso), mask == 0.0 -> 100% untouched 4K photoreal skin!
    Returns `(val_l_nodes, val_r_nodes)` so Beat 1 animates Left Hand X-ray and Beat 6 animates BOTH Hands!
    """
    val_l_nodes: list[bpy.types.Node] = []
    val_r_nodes: list[bpy.types.Node] = []

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        out_node = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out_node is None or not out_node.inputs["Surface"].is_linked:
            continue
        orig_surf_socket = out_node.inputs["Surface"].links[0].from_socket
        nt.links.remove(out_node.inputs["Surface"].links[0])

        # Helper to build 1 smooth spherical mask from an Empty's Object coordinates (radius <= 1.0 -> 1.0)
        def _zone_mask(zone_obj: bpy.types.Object) -> tuple[bpy.types.NodeSocket, bpy.types.Node]:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            tc.object = zone_obj
            vlen = nt.nodes.new("ShaderNodeVectorMath")
            vlen.operation = "LENGTH"
            nt.links.new(tc.outputs["Object"], vlen.inputs[0])

            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.clamp = True
            mr.inputs["From Min"].default_value = 0.72
            mr.inputs["From Max"].default_value = 1.02
            mr.inputs["To Min"].default_value = 1.0
            mr.inputs["To Max"].default_value = 0.0
            nt.links.new(vlen.outputs["Value"], mr.inputs["Value"])

            val_n = nt.nodes.new("ShaderNodeValue")
            val_n.outputs[0].default_value = 0.0

            mul = nt.nodes.new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            mul.use_clamp = True
            nt.links.new(mr.outputs["Result"], mul.inputs[0])
            nt.links.new(val_n.outputs[0], mul.inputs[1])
            return mul.outputs["Value"], val_n

        mask_l, val_l = _zone_mask(scan_zone_l)
        mask_r, val_r = _zone_mask(scan_zone_r)
        val_l_nodes.append(val_l)
        val_r_nodes.append(val_r)

        max_mask = nt.nodes.new("ShaderNodeMath")
        max_mask.operation = "MAXIMUM"
        max_mask.use_clamp = True
        nt.links.new(mask_l, max_mask.inputs[0])
        nt.links.new(mask_r, max_mask.inputs[1])

        # V14 Hollow Fresnel X-Ray branch (`CameraRay * (1 - Backfacing) * pow(Facing, rim_power)`)
        lp = nt.nodes.new("ShaderNodeLightPath")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.40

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

        # Shadow bypass ONLY inside the X-ray hand mask so normal body/face still casts grounded shadows!
        sh_gate = nt.nodes.new("ShaderNodeMath")
        sh_gate.operation = "MULTIPLY"
        sh_gate.use_clamp = True
        nt.links.new(lp.outputs["Is Shadow Ray"], sh_gate.inputs[0])
        nt.links.new(max_mask.outputs["Value"], sh_gate.inputs[1])

        mix_vis = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(max_mask.outputs["Value"], mix_vis.inputs["Fac"])
        nt.links.new(orig_surf_socket, mix_vis.inputs[1])
        nt.links.new(add_xr.outputs["Shader"], mix_vis.inputs[2])

        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(sh_gate.outputs["Value"], mix_sh.inputs["Fac"])
        nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])

        nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])

    return val_l_nodes, val_r_nodes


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
