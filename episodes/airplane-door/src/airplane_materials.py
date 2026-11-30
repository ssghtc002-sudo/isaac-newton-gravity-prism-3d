"""
airplane_materials.py — V14 Anti-Toy 3-Layer Procedural PBR, Brushed Aerospace Metals,
Multi-Pane Borosilicate Glass, Hollow Fresnel Fuselage X-Ray, Holographic 5-SUV Cutaway,
Glowing Pressure Vectors, Turbulent 170-mph Wind Ribbons & Non-Destructive Skin Grading
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Strictly enforces Blender 5.3.0 compatibility (AGENTS.md V14):
  - `ShaderNodeMix` typed sockets indexed explicitly (`inputs[6]`, `inputs[7]`, `outputs[2]` for RGBA;
    `inputs[2]`, `inputs[3]`, `outputs[0]` for FLOAT) — never searched by `.type == 'VALUE'`.
  - 100% Object/Local-Space procedural coordinates (`ShaderNodeTexCoord.Object`, never World `Geometry.Position`).
  - Mandatory Shadow-Ray Bypass (`LightPath.Is Shadow Ray -> MixShader(shader, TransparentBSDF)`) on EVERY
    glass, X-ray, holographic SUV, pressure arrow, and wind ribbon shader.
  - Non-destructive MPFB2 4K skin grading preserving skin pores, normal maps, and roughness textures.
"""
from __future__ import annotations

import bpy  # type: ignore[import-not-found]


def _add_shadow_ray_bypass(
    nt: bpy.types.NodeTree,
    surface_sock: bpy.types.NodeSocket,
    out_node: bpy.types.Node,
    gate_sock: bpy.types.NodeSocket | None = None,
) -> bpy.types.Node:
    """
    Connect `surface_sock` to `out_node.inputs["Surface"]` with mandatory V14 Shadow-Ray Bypass.
    If `gate_sock` is provided (0..1 float), shadow bypass scales by `Is Shadow Ray * gate_sock`;
    otherwise 100% of shadow rays pass directly to `Transparent BSDF`.
    """
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    if gate_sock is None:
        nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    else:
        mul_sh = nt.nodes.new("ShaderNodeMath")
        mul_sh.operation = "MULTIPLY"
        mul_sh.use_clamp = True
        nt.links.new(lp.outputs["Is Shadow Ray"], mul_sh.inputs[0])
        nt.links.new(gate_sock, mul_sh.inputs[1])
        nt.links.new(mul_sh.outputs["Value"], mix_sh.inputs["Fac"])

    nt.links.new(surface_sock, mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])
    return mix_sh


def _build_camera_front_gate(nt: bpy.types.NodeTree) -> bpy.types.NodeSocket:
    """Return float socket evaluating `Is Camera Ray * (1.0 - Backfacing)` for clean hollow shells."""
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
    return cam_gate.outputs["Value"]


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
    """V14 3-Layer Anti-Toy Procedural PBR (Macro Grime + Spatial Roughness + Micro Bump, Object-Space)."""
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

    # Layer 1: Macro color & grime breakup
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
    mr_r.clamp = True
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


def make_brushed_metal_pbr(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float = 0.16,
    rough_hi: float = 0.34,
    metallic: float = 0.92,
    coat: float = 0.18,
    stretch_axis: tuple[float, float, float] = (1.0, 18.0, 1.0),
    bump_strength: float = 0.08,
) -> bpy.types.Material:
    """Longitudinal brushed aircraft aluminum/titanium PBR with anisotropic sheen & milling micro-bump."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.10
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.58

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Stretched Object-space mapping for longitudinal milling/brushing striations
    mp_brush = nt.nodes.new("ShaderNodeMapping")
    mp_brush.inputs["Scale"].default_value = stretch_axis
    nt.links.new(tc.outputs["Object"], mp_brush.inputs["Vector"])

    n_brush = nt.nodes.new("ShaderNodeTexNoise")
    n_brush.inputs["Scale"].default_value = 42.0
    n_brush.inputs["Detail"].default_value = 10.0
    n_brush.inputs["Roughness"].default_value = 0.68
    nt.links.new(mp_brush.outputs["Vector"], n_brush.inputs["Vector"])

    # Macro patina/oil/wear breakup in isotropic Object space
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 8.5
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.56
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    # Blend macro patina with brushed grain (Blender 5.3 explicit FLOAT socket indices 2, 3 -> 0)
    mix_fac = nt.nodes.new("ShaderNodeMix")
    mix_fac.data_type = "FLOAT"
    mix_fac.inputs[0].default_value = 0.42
    nt.links.new(n_macro.outputs["Fac"], mix_fac.inputs[2])
    nt.links.new(n_brush.outputs["Fac"], mix_fac.inputs[3])

    # Layer 1: Brushed metallic color variation (RGBA explicit indices 6, 7 -> 2)
    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(mix_fac.outputs[0], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (*rgb_a, 1.0)
    mix_col.inputs[7].default_value = (*rgb_b, 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    # Layer 2: Spatially varying brushed roughness
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(mix_fac.outputs[0], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Layer 3: Longitudinal milling striations bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.0014
    nt.links.new(n_brush.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_borosilicate_glass(
    name: str,
    tint_rgb: tuple[float, float, float] = (0.90, 0.96, 1.0),
    roughness: float = 0.025,
    ior: float = 1.50,
    transmission: float = 0.94,
    bump_strength: float = 0.01,
) -> bpy.types.Material:
    """Multi-pane aircraft oval window / acrylic-borosilicate glass with mandatory Shadow-Ray Bypass."""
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
        bsdf.inputs["Coat Weight"].default_value = 0.60
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.02

    if bump_strength > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n_w = nt.nodes.new("ShaderNodeTexNoise")
        n_w.inputs["Scale"].default_value = 46.0
        n_w.inputs["Detail"].default_value = 4.0
        n_w.inputs["Roughness"].default_value = 0.50
        nt.links.new(tc.outputs["Object"], n_w.inputs["Vector"])

        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump_strength
        bmp.inputs["Distance"].default_value = 0.0010
        nt.links.new(n_w.outputs["Fac"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    _add_shadow_ray_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def make_emissive_mat(
    name: str,
    rgb: tuple[float, float, float],
    strength: float = 4.0,
) -> bpy.types.Material:
    """Clean AgX-safe emissive shader for cabin LED strips, illuminated EXIT signs, and runway lights."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_fuselage_xray_mat(
    name: str,
    rgb_a: tuple[float, float, float],
    rgb_b: tuple[float, float, float],
    rough_lo: float = 0.22,
    rough_hi: float = 0.40,
    metallic: float = 0.78,
    xray_rgb: tuple[float, float, float] = (0.14, 0.88, 1.0),
    rim_power: float = 3.4,
    xray_strength: float = 1.85,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Dual-mode fuselage/cabin panel shader returning `(mat, xray_val_node)`:
      - `xray_val_node = 0.0`: Solid V14 3-layer PBR aluminum/cabin wall casting real cabin shadows.
      - `xray_val_node = 1.0`: Hollow translucent Fresnel cyan X-ray cutaway using
        `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(Facing, rim_power))`
        with full Shadow-Ray Bypass so interior plug-door mechanics stay brightly lit!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # ── Solid 3-Layer PBR Branch ──
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.16
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.14

    tc = nt.nodes.new("ShaderNodeTexCoord")

    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 10.0
    n_macro.inputs["Detail"].default_value = 6.0
    n_macro.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    nt.links.new(n_macro.outputs["Fac"], mix_col.inputs[0])
    mix_col.inputs[6].default_value = (*rgb_a, 1.0)
    mix_col.inputs[7].default_value = (*rgb_b, 1.0)
    nt.links.new(mix_col.outputs[2], bsdf.inputs["Base Color"])

    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.clamp = True
    mr_r.inputs["To Min"].default_value = rough_lo
    mr_r.inputs["To Max"].default_value = rough_hi
    nt.links.new(n_macro.outputs["Fac"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 78.0
    n_micro.inputs["Detail"].default_value = 8.0
    n_micro.inputs["Roughness"].default_value = 0.64
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.0018
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # ── Hollow Fresnel X-Ray Branch ──
    cam_gate = _build_camera_front_gate(nt)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    pw.inputs[1].default_value = rim_power

    rim_g = nt.nodes.new("ShaderNodeMath")
    rim_g.operation = "MULTIPLY"
    nt.links.new(cam_gate, rim_g.inputs[0])
    nt.links.new(pw.outputs["Value"], rim_g.inputs[1])

    rim_s = nt.nodes.new("ShaderNodeMath")
    rim_s.operation = "MULTIPLY"
    nt.links.new(rim_g.outputs["Value"], rim_s.inputs[0])
    rim_s.inputs[1].default_value = xray_strength

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*xray_rgb, 1.0)
    nt.links.new(rim_s.outputs["Value"], em.inputs["Strength"])

    tr_xr = nt.nodes.new("ShaderNodeBsdfTransparent")
    xr_shell = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr_xr.outputs["BSDF"], xr_shell.inputs[0])
    nt.links.new(em.outputs["Emission"], xr_shell.inputs[1])

    # ── Animated Solid <-> X-Ray Driver & Shadow-Ray Bypass ──
    xray_val_node = nt.nodes.new("ShaderNodeValue")
    xray_val_node.label = "FuselageXRayMix"
    xray_val_node.outputs[0].default_value = 0.0

    mix_mode = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(xray_val_node.outputs[0], mix_mode.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix_mode.inputs[1])
    nt.links.new(xr_shell.outputs["Shader"], mix_mode.inputs[2])

    # Open shadow bypass rapidly as soon as X-ray turns on (0.0 -> full shadows; >=0.45 -> 100% bypass)
    mr_sh = nt.nodes.new("ShaderNodeMapRange")
    mr_sh.clamp = True
    mr_sh.inputs["From Min"].default_value = 0.0
    mr_sh.inputs["From Max"].default_value = 0.45
    mr_sh.inputs["To Min"].default_value = 0.0
    mr_sh.inputs["To Max"].default_value = 1.0
    nt.links.new(xray_val_node.outputs[0], mr_sh.inputs["Value"])

    _add_shadow_ray_bypass(nt, mix_mode.outputs["Shader"], out, gate_sock=mr_sh.outputs["Result"])
    return mat, xray_val_node


def make_holographic_suv_mat(
    name: str,
    edge_rgb: tuple[float, float, float] = (0.18, 0.90, 1.0),
    core_rgb: tuple[float, float, float] = (1.0, 0.72, 0.22),
    base_strength: float = 2.2,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Sleek translucent cyan-gold Fresnel architectural CAD hologram shader for the 5-SUV scale formation.
    Returns `(mat, alpha_val_node)` with Object-space holo scanlines and mandatory Shadow-Ray Bypass.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    cam_gate = _build_camera_front_gate(nt)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38

    # Edge-vs-core Fresnel curve
    pw_col = nt.nodes.new("ShaderNodeMath")
    pw_col.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pw_col.inputs[0])
    pw_col.inputs[1].default_value = 1.75

    # Core amber-gold -> rim electric cyan (RGBA explicit indices 6, 7 -> 2)
    mix_rgb = nt.nodes.new("ShaderNodeMix")
    mix_rgb.data_type = "RGBA"
    nt.links.new(pw_col.outputs["Value"], mix_rgb.inputs[0])
    mix_rgb.inputs[6].default_value = (*core_rgb, 1.0)
    mix_rgb.inputs[7].default_value = (*edge_rgb, 1.0)

    # Subtle Object-space horizontal architectural scanline bands
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 22.0
    wave.inputs["Distortion"].default_value = 0.0
    wave.inputs["Detail"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    mr_scan = nt.nodes.new("ShaderNodeMapRange")
    mr_scan.clamp = True
    mr_scan.inputs["To Min"].default_value = 0.72
    mr_scan.inputs["To Max"].default_value = 1.00
    nt.links.new(wave.outputs["Fac"], mr_scan.inputs["Value"])

    # Luminance profile: subtle amber core + intense cyan Fresnel rim
    pw_rim = nt.nodes.new("ShaderNodeMath")
    pw_rim.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pw_rim.inputs[0])
    pw_rim.inputs[1].default_value = 2.4

    ma_lum = nt.nodes.new("ShaderNodeMath")
    ma_lum.operation = "MULTIPLY_ADD"
    nt.links.new(pw_rim.outputs["Value"], ma_lum.inputs[0])
    ma_lum.inputs[1].default_value = 1.15
    ma_lum.inputs[2].default_value = 0.24

    mul_scan = nt.nodes.new("ShaderNodeMath")
    mul_scan.operation = "MULTIPLY"
    nt.links.new(ma_lum.outputs["Value"], mul_scan.inputs[0])
    nt.links.new(mr_scan.outputs["Result"], mul_scan.inputs[1])

    mul_base = nt.nodes.new("ShaderNodeMath")
    mul_base.operation = "MULTIPLY"
    nt.links.new(mul_scan.outputs["Value"], mul_base.inputs[0])
    mul_base.inputs[1].default_value = base_strength

    alpha_val_node = nt.nodes.new("ShaderNodeValue")
    alpha_val_node.label = "HoloSUVAlpha"
    alpha_val_node.outputs[0].default_value = 1.0

    mul_alpha = nt.nodes.new("ShaderNodeMath")
    mul_alpha.operation = "MULTIPLY"
    nt.links.new(mul_base.outputs["Value"], mul_alpha.inputs[0])
    nt.links.new(alpha_val_node.outputs[0], mul_alpha.inputs[1])

    mul_cam = nt.nodes.new("ShaderNodeMath")
    mul_cam.operation = "MULTIPLY"
    nt.links.new(mul_alpha.outputs["Value"], mul_cam.inputs[0])
    nt.links.new(cam_gate, mul_cam.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_rgb.outputs[2], em.inputs["Color"])
    nt.links.new(mul_cam.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat, alpha_val_node


def make_pressure_arrow_mat(
    name: str,
    rgb: tuple[float, float, float] = (1.0, 0.56, 0.14),
    strength: float = 2.6,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Additive/transparent glowing 8.2 PSI pressure vector shader gated by `CameraRay * (1 - Backfacing)`
    with animated `alpha_val_node` and mandatory Shadow-Ray Bypass.
    Returns `(mat, alpha_val_node)`.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    cam_gate = _build_camera_front_gate(nt)

    # Dimensional Fresnel sheen so 3D arrow bevels pop cleanly without washing out under AgX
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    pw.inputs[1].default_value = 1.8

    ma_body = nt.nodes.new("ShaderNodeMath")
    ma_body.operation = "MULTIPLY_ADD"
    nt.links.new(pw.outputs["Value"], ma_body.inputs[0])
    ma_body.inputs[1].default_value = 0.55
    ma_body.inputs[2].default_value = 0.65

    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(ma_body.outputs["Value"], mul_s.inputs[0])
    mul_s.inputs[1].default_value = strength

    alpha_val_node = nt.nodes.new("ShaderNodeValue")
    alpha_val_node.label = "PressureArrowAlpha"
    alpha_val_node.outputs[0].default_value = 1.0

    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"
    nt.links.new(mul_s.outputs["Value"], mul_a.inputs[0])
    nt.links.new(alpha_val_node.outputs[0], mul_a.inputs[1])

    mul_cam = nt.nodes.new("ShaderNodeMath")
    mul_cam.operation = "MULTIPLY"
    nt.links.new(mul_a.outputs["Value"], mul_cam.inputs[0])
    nt.links.new(cam_gate, mul_cam.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    nt.links.new(mul_cam.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat, alpha_val_node


def make_wind_ribbon_mat(
    name: str,
    rgb: tuple[float, float, float] = (0.86, 0.96, 1.0),
    strength: float = 1.75,
) -> tuple[bpy.types.Material, bpy.types.Node]:
    """
    Swirling turbulent 170-mph condensation/wind-stream shader with 3D Object-space noise opacity streaks,
    animated `alpha_val_node`, and mandatory Shadow-Ray Bypass.
    Returns `(mat, alpha_val_node)`.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")

    # Elongated Object-space aerodynamic condensation streaks
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.2, 6.5, 6.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.5
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 1.35
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mr_streak = nt.nodes.new("ShaderNodeMapRange")
    mr_streak.clamp = True
    mr_streak.inputs["From Min"].default_value = 0.36
    mr_streak.inputs["From Max"].default_value = 0.78
    mr_streak.inputs["To Min"].default_value = 0.0
    mr_streak.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], mr_streak.inputs["Value"])

    # Soft edge feathering so thin ribbons curl naturally without hard polygon borders
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    inv_edge = nt.nodes.new("ShaderNodeMath")
    inv_edge.operation = "SUBTRACT"
    inv_edge.use_clamp = True
    inv_edge.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv_edge.inputs[1])

    ma_soft = nt.nodes.new("ShaderNodeMath")
    ma_soft.operation = "MULTIPLY_ADD"
    nt.links.new(inv_edge.outputs["Value"], ma_soft.inputs[0])
    ma_soft.inputs[1].default_value = 0.65
    ma_soft.inputs[2].default_value = 0.35

    mul_wisp = nt.nodes.new("ShaderNodeMath")
    mul_wisp.operation = "MULTIPLY"
    nt.links.new(mr_streak.outputs["Result"], mul_wisp.inputs[0])
    nt.links.new(ma_soft.outputs["Value"], mul_wisp.inputs[1])

    mul_s = nt.nodes.new("ShaderNodeMath")
    mul_s.operation = "MULTIPLY"
    nt.links.new(mul_wisp.outputs["Value"], mul_s.inputs[0])
    mul_s.inputs[1].default_value = strength

    alpha_val_node = nt.nodes.new("ShaderNodeValue")
    alpha_val_node.label = "WindRibbonAlpha"
    alpha_val_node.outputs[0].default_value = 1.0

    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"
    nt.links.new(mul_s.outputs["Value"], mul_a.inputs[0])
    nt.links.new(alpha_val_node.outputs[0], mul_a.inputs[1])

    # Camera-ray gate keeps swirling condensation bright without polluting cabin GI bounces
    mul_cam = nt.nodes.new("ShaderNodeMath")
    mul_cam.operation = "MULTIPLY"
    nt.links.new(mul_a.outputs["Value"], mul_cam.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], mul_cam.inputs[1])

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    nt.links.new(mul_cam.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])

    _add_shadow_ray_bypass(nt, add_sh.outputs["Shader"], out)
    return mat, alpha_val_node


def warm_grade_mpfb_skin(
    body_obj: bpy.types.Object,
    gamma: float = 1.08,
    saturation: float = 1.06,
    value: float = 0.92,
) -> None:
    """Non-destructive warm skin grading preserving 100% of MPFB2 4K skin albedo/normal/roughness maps."""
    visited: set[int] = set()

    def _grade_tree(nt: bpy.types.NodeTree) -> None:
        tree_id = nt.as_pointer()
        if tree_id in visited:
            return
        visited.add(tree_id)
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


def make_obsidian_plaque_mat(name: str = "Mat_Obsidian_Plaque") -> bpy.types.Material:
    """
    V14 High-Contrast Obsidian Backing Plaque `(0.008, 0.012, 0.020)`, roughness `0.42`,
    specular `0.10`, with ultra-fine Object-space micro-grain for crisp daylight/cabin readability (>15:1 contrast).
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.012, 0.020, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Metallic"].default_value = 0.08
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.10
    elif "Specular" in bsdf.inputs:
        bsdf.inputs["Specular"].default_value = 0.10

    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_micro = nt.nodes.new("ShaderNodeTexNoise")
    n_micro.inputs["Scale"].default_value = 140.0
    n_micro.inputs["Detail"].default_value = 6.0
    n_micro.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], n_micro.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0010
    nt.links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
