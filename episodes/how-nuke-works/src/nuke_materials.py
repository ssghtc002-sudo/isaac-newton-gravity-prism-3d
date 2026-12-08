"""nuke_materials.py — Blender 5.3 PBR, Machined Metals, Local-Space X-Ray & Plasma Shaders (<= 350 lines)."""
from __future__ import annotations

from typing import Any
import cc0_assets as cc0
import nuke_contract as C


def _mix_rgba(nodes: Any, links: Any, fac: float, col_a: Any, col_b: Any, blend: str = "MIX") -> Any:
    """Blender 5.3 safe ShaderNodeMix (RGBA inputs[6],[7] -> outputs[2])."""
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    m.inputs[0].default_value = fac
    if isinstance(col_a, tuple):
        m.inputs[6].default_value = col_a
    else:
        links.new(col_a, m.inputs[6])
    if isinstance(col_b, tuple):
        m.inputs[7].default_value = col_b
    else:
        links.new(col_b, m.inputs[7])
    return m


def _new_mat(name: str) -> tuple[Any, Any, Any, Any]:
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (450, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, nt.nodes, nt.links


def _metal_mat(
    name: str, color: tuple[float, float, float], metallic: float = 0.94,
    rough: float = 0.22, coat: float = 0.12, bump_scale: float = 180.0, bump_str: float = 0.04,
) -> Any:
    mat, _, nodes, links = _new_mat(name)
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_str > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 7.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.0012
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _emissive_shell_mat(
    name: str, core_rgb: tuple[float, float, float], rim_rgb: tuple[float, float, float],
    strength: float = 16.0, fresnel_pow: float = 2.6, noise_scale: float = 0.0, rim_floor: float = 0.12,
) -> Any:
    """Open translucent additive plasma/shockwave shader with Shadow-Ray bypass (Blender 5.3)."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out, lp = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeLightPath")
    geom, lw = nodes.new("ShaderNodeNewGeometry"), nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    trans = nodes.new("ShaderNodeBsdfTransparent")

    pow_n = nodes.new("ShaderNodeMath")
    pow_n.operation, pow_n.use_clamp = "POWER", True
    pow_n.inputs[1].default_value = fresnel_pow
    links.new(lw.outputs["Facing"], pow_n.inputs[0])

    col_mix = _mix_rgba(nodes, links, 0.0, (*core_rgb, 1.0), (*rim_rgb, 1.0))
    links.new(pow_n.outputs["Value"], col_mix.inputs[0])

    inv_bf = nodes.new("ShaderNodeMath")
    inv_bf.operation = "SUBTRACT"
    inv_bf.inputs[0].default_value = 1.0
    links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    cam_front = nodes.new("ShaderNodeMath")
    cam_front.operation = "MULTIPLY"
    links.new(lp.outputs["Is Camera Ray"], cam_front.inputs[0])
    links.new(inv_bf.outputs["Value"], cam_front.inputs[1])

    rim_boost = nodes.new("ShaderNodeMath")
    rim_boost.operation = "MULTIPLY_ADD"
    rim_boost.inputs[1].default_value, rim_boost.inputs[2].default_value = 1.0 - rim_floor, rim_floor
    links.new(pow_n.outputs["Value"], rim_boost.inputs[0])

    val_str = nodes.new("ShaderNodeValue")
    val_str.name = "GlowStrength"
    val_str.outputs[0].default_value = strength

    m_str = nodes.new("ShaderNodeMath")
    m_str.operation = "MULTIPLY"
    links.new(rim_boost.outputs["Value"], m_str.inputs[0])
    links.new(val_str.outputs[0], m_str.inputs[1])

    if noise_scale > 0.0:
        tc, ns = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = noise_scale, 7.0
        links.new(tc.outputs["Object"], ns.inputs["Vector"])
        m_ns = nodes.new("ShaderNodeMath")
        m_ns.operation = "MULTIPLY"
        links.new(m_str.outputs["Value"], m_ns.inputs[0])
        links.new(ns.outputs["Fac"], m_ns.inputs[1])
        final_s = m_ns.outputs["Value"]
    else:
        final_s = m_str.outputs["Value"]

    vis_s = nodes.new("ShaderNodeMath")
    vis_s.operation = "MULTIPLY"
    links.new(final_s, vis_s.inputs[0])
    links.new(cam_front.outputs["Value"], vis_s.inputs[1])

    emis, add_sh, sh_mix = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeAddShader"), nodes.new("ShaderNodeMixShader")
    links.new(col_mix.outputs[2], emis.inputs["Color"])
    links.new(vis_s.outputs["Value"], emis.inputs["Strength"])
    links.new(trans.outputs["BSDF"], add_sh.inputs[0])
    links.new(emis.outputs["Emission"], add_sh.inputs[1])
    links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs["Fac"])
    links.new(add_sh.outputs["Shader"], sh_mix.inputs[1])
    links.new(trans.outputs["BSDF"], sh_mix.inputs[2])
    links.new(sh_mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_fireball_mat() -> Any:
    """Opaque turbulent blackbody plasma fireball (molten crimson-orange plumes + white-gold core)."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("Mat_Fireball_Plasma")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out, emis = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeEmission")
    tc, ns = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 3.8, 10.0, 0.65
    links.new(tc.outputs["Object"], ns.inputs["Vector"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38
    inv = nodes.new("ShaderNodeMath")
    inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
    links.new(lw.outputs["Facing"], inv.inputs[1])

    heat = nodes.new("ShaderNodeMath")
    heat.operation = "MULTIPLY_ADD"
    heat.inputs[1].default_value = 0.62
    links.new(ns.outputs["Fac"], heat.inputs[0])
    links.new(inv.outputs["Value"], heat.inputs[2])

    ramp = nodes.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.25, (0.35, 0.03, 0.005, 1.0)
    el[1].position, el[1].color = 0.92, (1.0, 0.92, 0.64, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (1.0, 0.24, 0.02, 1.0)
    e_hi = ramp.color_ramp.elements.new(0.76)
    e_hi.color = (1.0, 0.62, 0.08, 1.0)
    links.new(heat.outputs["Value"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], emis.inputs["Color"])
    emis.inputs["Strength"].default_value = 11.5
    links.new(emis.outputs["Emission"], out.inputs["Surface"])
    return mat


def _build_casing_pbr() -> Any:
    """Sleek satin-brushed aerospace olive-gunmetal alloy with fine lathe grain & subtle wear."""
    mat = _metal_mat("Mat_Bomb_Casing", (0.14, 0.168, 0.148), metallic=0.88, rough=0.25, coat=0.18, bump_scale=280.0, bump_str=0.03)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.42
    return mat


def _build_plutonium_xray_mat(local_root: Any = None) -> Any:
    """Machined champagne-silver plutonium core with animatable local-space Fresnel X-Ray & heat glow."""
    import bpy  # type: ignore[import-not-found]

    mat = bpy.data.materials.new("Mat_Plutonium_Pit")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()

    out, bsdf = nodes.new("ShaderNodeOutputMaterial"), nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.79, 0.84, 1.0)
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = 0.96, 0.17
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.28, 1.0)

    heat_val = nodes.new("ShaderNodeValue")
    heat_val.name, heat_val.outputs[0].default_value = "HeatGlow", 0.0
    links.new(heat_val.outputs[0], bsdf.inputs["Emission Strength"])

    tc, lw = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeLayerWeight")
    if local_root is not None:
        tc.object = local_root
    lw.inputs["Blend"].default_value = 0.35
    pw = nodes.new("ShaderNodeMath")
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 3.2
    links.new(lw.outputs["Facing"], pw.inputs[0])

    lp, geom = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeNewGeometry")
    inv_bf = nodes.new("ShaderNodeMath")
    inv_bf.operation, inv_bf.inputs[0].default_value = "SUBTRACT", 1.0
    links.new(geom.outputs["Backfacing"], inv_bf.inputs[1])

    m_f, m_s = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
    m_f.operation, m_s.operation, m_s.inputs[1].default_value = "MULTIPLY", "MULTIPLY", 5.5
    links.new(pw.outputs["Value"], m_f.inputs[0])
    links.new(inv_bf.outputs["Value"], m_f.inputs[1])
    links.new(m_f.outputs["Value"], m_s.inputs[0])

    xr_em, trans, xr_add = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeAddShader")
    xr_em.inputs["Color"].default_value = (0.30, 0.86, 1.0, 1.0)
    links.new(m_s.outputs["Value"], xr_em.inputs["Strength"])
    links.new(trans.outputs["BSDF"], xr_add.inputs[0])
    links.new(xr_em.outputs["Emission"], xr_add.inputs[1])

    xr_fac, mix_xr = nodes.new("ShaderNodeValue"), nodes.new("ShaderNodeMixShader")
    xr_fac.name, xr_fac.outputs[0].default_value = "XRayFactor", 0.0
    links.new(xr_fac.outputs[0], mix_xr.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_xr.inputs[1])
    links.new(xr_add.outputs["Shader"], mix_xr.inputs[2])

    sh_fac, mix_sh = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMixShader")
    sh_fac.operation = "MULTIPLY"
    links.new(lp.outputs["Is Shadow Ray"], sh_fac.inputs[0])
    links.new(xr_fac.outputs[0], sh_fac.inputs[1])
    links.new(sh_fac.outputs["Value"], mix_sh.inputs["Fac"])
    links.new(mix_xr.outputs["Shader"], mix_sh.inputs[1])
    links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_cloud_mat(name: str, tint: tuple[float, float, float], alpha: float = 0.55) -> Any:
    """Airy backlit cloud / Wilson condensation ring shader with full Shadow-Ray bypass."""
    mat, _, nodes, links = _new_mat(name)
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (*tint, 1.0), 0.88
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*tint, 1.0), 0.45

    lw, inv, fade = nodes.new("ShaderNodeLayerWeight"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
    lw.inputs["Blend"].default_value = 0.48
    inv.operation, inv.inputs[0].default_value = "SUBTRACT", 1.0
    fade.operation, fade.inputs[1].default_value = "MULTIPLY", alpha
    links.new(lw.outputs["Facing"], inv.inputs[1])
    links.new(inv.outputs["Value"], fade.inputs[0])

    trans, lp = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeLightPath")
    mix_a, mix_sh = nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeMixShader")
    links.new(fade.outputs["Value"], mix_a.inputs["Fac"])
    links.new(trans.outputs["BSDF"], mix_a.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_a.inputs[2])
    links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    links.new(mix_a.outputs["Shader"], mix_sh.inputs[1])
    links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_explosive_mat() -> Any:
    mat = _metal_mat("Mat_Explosive_Lens", (0.60, 0.44, 0.16), metallic=0.05, rough=0.52, coat=0.08, bump_scale=380.0, bump_str=0.14)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.10, 1.0)
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = "DetonateGlow", 0.0
    nt.links.new(v.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


def _build_simple_glow(name: str, rgb: tuple[float, float, float], strength: float, metallic: float = 0.25, rough: float = 0.24) -> Any:
    mat = _metal_mat(name, rgb, metallic=metallic, rough=rough, coat=0.45, bump_str=0.0)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = "GlowStrength", strength
    nt.links.new(v.outputs[0], bsdf.inputs["Emission Strength"])
    return mat


def build_all_materials(local_root: Any = None) -> dict[str, Any]:
    """Build and return the complete material registry for `how-nuke-works`."""
    try:
        desert_maps = cc0.fetch_polyhaven_pbr(C.ASSET_IDS["pbr_desert"], res="2k")
        mat_desert = cc0.build_pbr_material("Mat_Desert_Floor", desert_maps, scale=18.0, box_projection=True, roughness_mult=1.15)
    except Exception:  # noqa: BLE001
        mat_desert = _metal_mat("Mat_Desert_Floor", (0.52, 0.40, 0.28), metallic=0.0, rough=0.92, coat=0.0, bump_scale=40.0, bump_str=0.25)

    return {
        "casing": _build_casing_pbr(),
        "cutaway_edge": _metal_mat("Mat_Cutaway_Edge", (0.78, 0.81, 0.85), metallic=0.96, rough=0.18, coat=0.15),
        "hardware": _metal_mat("Mat_Steel_Hardware", (0.24, 0.26, 0.29), metallic=0.95, rough=0.24),
        "brass": _metal_mat("Mat_Champagne_Brass", (0.95, 0.76, 0.42), metallic=1.0, rough=0.14),
        "copper": _metal_mat("Mat_Copper_Wire", (0.88, 0.42, 0.20), metallic=1.0, rough=0.16),
        "tungsten": _metal_mat("Mat_Tungsten_Tamper", (0.16, 0.18, 0.21), metallic=0.96, rough=0.20),
        "hohlraum": _metal_mat("Mat_Hohlraum_Gold", (0.82, 0.60, 0.22), metallic=1.0, rough=0.09, coat=0.20),
        "stage2_casing": _metal_mat("Mat_Stage2_Pusher", (0.20, 0.24, 0.30), metallic=0.92, rough=0.22, coat=0.18),
        "hazard_yellow": _metal_mat("Mat_Hazard_Yellow", (0.86, 0.62, 0.06), metallic=0.18, rough=0.32, coat=0.28, bump_str=0.02),
        "stencil_white": _metal_mat("Mat_Stencil_White", (0.92, 0.90, 0.84), metallic=0.0, rough=0.52, coat=0.0, bump_str=0.01),
        "explosive": _build_explosive_mat(),
        "plutonium": _build_plutonium_xray_mat(local_root),
        "initiator": _build_simple_glow("Mat_Initiator", (0.20, 0.90, 1.0), 1.5, metallic=0.6, rough=0.16),
        "altimeter_red": _build_simple_glow("Mat_Altimeter_Red", (1.0, 0.08, 0.04), 1.2, metallic=0.1, rough=0.15),
        "seam_glow": _build_simple_glow("Mat_Seam_Glow", (1.0, 0.84, 0.42), 0.0, metallic=0.2, rough=0.18),
        "fusion_fuel": _build_simple_glow("Mat_Fusion_Fuel", (0.14, 0.84, 0.96), 2.8, metallic=0.10, rough=0.14),
        "spark_plug": _build_simple_glow("Mat_Spark_Plug", (1.0, 0.72, 0.26), 1.6, metallic=0.85, rough=0.15),
        "proton": _build_simple_glow("Mat_Nucleon_Proton", (0.95, 0.22, 0.10), 1.8, metallic=0.35, rough=0.20),
        "neutron_nuc": _build_simple_glow("Mat_Nucleon_Neutron", (0.55, 0.78, 0.98), 1.4, metallic=0.35, rough=0.20),
        "neutron_fast": _build_simple_glow("Mat_Neutron_Fast", (0.12, 0.94, 1.0), 34.0, metallic=0.0, rough=0.08),
        "daughter": _build_simple_glow("Mat_Daughter_Frac", (1.0, 0.56, 0.08), 22.0, metallic=0.15, rough=0.14),
        "hydrogen": _build_simple_glow("Mat_Hydrogen_Atom", (0.14, 0.68, 1.0), 18.0, metallic=0.10, rough=0.12),
        "shockwave_cyan": _emissive_shell_mat("Mat_Cyan_Shockwave", (0.0, 0.14, 0.28), (0.02, 0.88, 1.0), 15.0, 3.2, rim_floor=0.02),
        "xray_violet": _emissive_shell_mat("Mat_Violet_XRay", (0.36, 0.04, 0.96), (0.82, 0.34, 1.0), 9.5, 2.2, rim_floor=0.14),
        "orange_debris": _emissive_shell_mat("Mat_Orange_Debris", (1.0, 0.36, 0.03), (0.95, 0.10, 0.01), 13.0, 1.8, noise_scale=8.0, rim_floor=0.22),
        "energy_ring": _emissive_shell_mat("Mat_Energy_Ring", (1.0, 0.78, 0.16), (1.0, 0.36, 0.02), 18.0, 1.6, rim_floor=0.25),
        "fusion_star": _emissive_shell_mat("Mat_Fusion_Star", (0.86, 0.96, 1.0), (0.08, 0.56, 1.0), 38.0, 1.6, rim_floor=0.32),
        "fireball": _build_fireball_mat(),
        "wind_streak": _emissive_shell_mat("Mat_Wind_Streak", (0.95, 0.98, 1.0), (0.75, 0.88, 1.0), 2.5, 1.4, rim_floor=0.05),
        "cloud": _build_cloud_mat("Mat_Sky_Cloud", (0.96, 0.95, 0.92), alpha=0.52),
        "wilson_ring": _build_cloud_mat("Mat_Wilson_Cloud", (0.98, 0.98, 0.96), alpha=0.88),
        "desert": mat_desert,
    }
