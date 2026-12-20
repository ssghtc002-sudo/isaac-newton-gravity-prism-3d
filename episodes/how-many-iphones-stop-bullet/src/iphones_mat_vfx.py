"""iphones_mat_vfx.py — Blender 5.3 Optical Glass, Fresnel Cutaway Glow, Voronoi Crater, Acrid Smoke & AgX Vent Flames (<= 330 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]


def obj_vec(nt: Any, root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    return tc.outputs["Object"]


def shadow_bypass(nt: Any, shader_out: Any, mat_out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_out, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], mat_out.inputs["Surface"])


def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _abs_dot_ni_pow(nt: Any, exp: float) -> Any:
    geom, dot_ni = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot_ni.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot_ni.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot_ni.inputs[1])
    abs_ni, pow_ni = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    abs_ni.operation, abs_ni.use_clamp = "ABSOLUTE", True
    pow_ni.operation, pow_ni.use_clamp, pow_ni.inputs[1].default_value = "POWER", True, float(exp)
    nt.links.new(dot_ni.outputs["Value"], abs_ni.inputs[0])
    nt.links.new(abs_ni.outputs["Value"], pow_ni.inputs[0])
    return pow_ni.outputs["Value"]


def make_tir_glass(
    name: str, root: Any, glass_keys: list[tuple[int, float]], keyframe_fn: Any,
    tint: tuple[float, float, float] = (0.90, 0.97, 1.00), glow_max: float = 0.0,
) -> bpy.types.Material:
    """TIR-proof optical Gorilla Glass. When `glow_max > 0`, adds PURE Fresnel rim-only cyan-ice highlight (zero opaque fill!)."""
    mat, nt, out = _new_mat(name)
    lw, tr, gl, mx = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeMixShader")
    lw.inputs["Blend"].default_value = 0.22
    tr.inputs["Color"].default_value = (0.97, 0.99, 1.00, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (*tint, 1.0), 0.014, 1.52
    nt.links.new(lw.outputs["Fresnel"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    out_sh = mx.outputs["Shader"]

    if glow_max > 0.0:
        lw_g, pw = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath")
        lw_g.inputs["Blend"].default_value = 0.38
        pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 2.0
        nt.links.new(lw_g.outputs["Fresnel"], pw.inputs[0])

        attr_r, m_r, mx_r = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        attr_r.attribute_name = "cut_rim"
        m_r.operation, m_r.use_clamp, m_r.inputs[1].default_value = "MULTIPLY", True, 0.72
        mx_r.operation, mx_r.use_clamp = "MAXIMUM", True
        nt.links.new(attr_r.outputs["Fac"], m_r.inputs[0])
        nt.links.new(pw.outputs["Value"], mx_r.inputs[0])
        nt.links.new(m_r.outputs["Value"], mx_r.inputs[1])

        v_g, m1, m2 = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
        v_g.name = v_g.label = "Glow_Glass"
        v_g.outputs[0].default_value = 0.0
        m1.operation, m1.inputs[1].default_value, m2.operation = "MULTIPLY", float(glow_max), "MULTIPLY"
        nt.links.new(v_g.outputs[0], m1.inputs[0])
        nt.links.new(m1.outputs["Value"], m2.inputs[0])
        nt.links.new(mx_r.outputs["Value"], m2.inputs[1])
        em, add_s = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
        em.inputs["Color"].default_value = (0.04, 0.82, 1.00, 1.0)
        nt.links.new(m2.outputs["Value"], em.inputs["Strength"])
        nt.links.new(mx.outputs["Shader"], add_s.inputs[0])
        nt.links.new(em.outputs["Emission"], add_s.inputs[1])
        out_sh = add_s.outputs["Shader"]
        if glass_keys:
            keyframe_fn(mat, "Glow_Glass", glass_keys)
    _ = obj_vec(nt, root)
    shadow_bypass(nt, out_sh, out)
    return mat


def make_oled_screen(name: str, root: Any, is_lit: bool) -> bpy.types.Material:
    """Optically flat deep glossy OLED display with sleek flagship midnight-blue/indigo lock-screen gradient on -X face ONLY."""
    mat, nt, out = _new_mat(name)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.002, 0.003, 0.006, 1.0)
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.018, 0.65
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.90, 0.010

    if is_lit:
        sep, mr_z = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(obj_vec(nt, root), sep.inputs["Vector"])
        mr_z.interpolation_type, mr_z.clamp = "SMOOTHSTEP", True
        mr_z.inputs["From Min"].default_value, mr_z.inputs["From Max"].default_value = -0.15, 0.14
        nt.links.new(sep.outputs["Z"], mr_z.inputs["Value"])
        cm = nt.nodes.new("ShaderNodeMix")
        cm.data_type, cm.clamp_factor = "RGBA", True
        cm.inputs[6].default_value, cm.inputs[7].default_value = (0.008, 0.022, 0.095, 1.0), (0.055, 0.095, 0.260, 1.0)
        nt.links.new(mr_z.outputs["Result"], cm.inputs[0])
        geom, n_sep, f_mask = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(geom.outputs["Normal"], n_sep.inputs["Vector"])
        f_mask.clamp = True
        f_mask.inputs["From Min"].default_value, f_mask.inputs["From Max"].default_value = -0.92, -0.65
        f_mask.inputs["To Min"].default_value, f_mask.inputs["To Max"].default_value = 0.42, 0.0
        nt.links.new(n_sep.outputs["X"], f_mask.inputs["Value"])
        nt.links.new(cm.outputs[2], bsdf.inputs["Emission Color"])
        nt.links.new(f_mask.outputs["Result"], bsdf.inputs["Emission Strength"])
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_refractive_crack_mat(name: str, root: Any) -> bpy.types.Material:
    """Photoreal translucent refractive Gorilla Glass hairline fracture (alpha 0.36-0.64, ZERO opaque white sticks!)."""
    mat, nt, out = _new_mat(name)
    ns, mr = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapRange")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 65.0, 5.0
    nt.links.new(obj_vec(nt, root), ns.inputs["Vector"])
    mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.25, 0.78
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.36, 0.64
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])

    gl, lw, gloss, mx_g = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.86, 0.94, 0.99, 1.0), 0.14, 1.52
    lw.inputs["Blend"].default_value = 0.35
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (0.94, 0.98, 1.00, 1.0), 0.08
    nt.links.new(lw.outputs["Fresnel"], mx_g.inputs["Fac"])
    nt.links.new(gl.outputs["BSDF"], mx_g.inputs[1])
    nt.links.new(gloss.outputs["BSDF"], mx_g.inputs[2])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mr.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(mx_g.outputs["Shader"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_voronoi_crater_mat(name: str, root: Any) -> bpy.types.Material:
    """Dense micro-powdered white Voronoi Gorilla Glass entry crater feathering organically into clear glass."""
    mat, nt, out = _new_mat(name)
    tc, vlen = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeVectorMath")
    _ = obj_vec(nt, root)
    vlen.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vlen.inputs[0])

    core_m = nt.nodes.new("ShaderNodeMapRange")
    core_m.interpolation_type, core_m.clamp = "SMOOTHSTEP", True
    core_m.inputs["From Min"].default_value, core_m.inputs["From Max"].default_value = 0.011, 0.025
    core_m.inputs["To Min"].default_value, core_m.inputs["To Max"].default_value = 0.92, 0.0
    nt.links.new(vlen.outputs["Value"], core_m.inputs["Value"])

    vor, v_edge, halo_m = nt.nodes.new("ShaderNodeTexVoronoi"), nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    vor.feature, vor.inputs["Scale"].default_value = "DISTANCE_TO_EDGE", 115.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    v_edge.clamp, v_edge.inputs["From Min"].default_value, v_edge.inputs["From Max"].default_value = True, 0.0, 0.085
    v_edge.inputs["To Min"].default_value, v_edge.inputs["To Max"].default_value = 0.62, 0.0
    nt.links.new(vor.outputs["Distance"], v_edge.inputs["Value"])
    halo_m.interpolation_type, halo_m.clamp = "SMOOTHSTEP", True
    halo_m.inputs["From Min"].default_value, halo_m.inputs["From Max"].default_value = 0.014, 0.052
    halo_m.inputs["To Min"].default_value, halo_m.inputs["To Max"].default_value = 1.0, 0.0
    nt.links.new(vlen.outputs["Value"], halo_m.inputs["Value"])

    mh, aa = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    mh.operation, mh.use_clamp, aa.operation, aa.use_clamp = "MULTIPLY", True, "ADD", True
    nt.links.new(v_edge.outputs["Result"], mh.inputs[0])
    nt.links.new(halo_m.outputs["Result"], mh.inputs[1])
    nt.links.new(core_m.outputs["Result"], aa.inputs[0])
    nt.links.new(mh.outputs["Value"], aa.inputs[1])

    frost, tr, mx = nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    frost.inputs["Color"].default_value, frost.inputs["Roughness"].default_value, frost.inputs["IOR"].default_value = (0.94, 0.97, 1.00, 1.0), 0.34, 1.52
    nt.links.new(aa.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(frost.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_shock_rim_mat(name: str, root: Any) -> bpy.types.Material:
    """Delicate feathered Fresnel air-shock micro-rim (alpha <= 0.16, shadow bypassed) for frame_0024 strike."""
    mat, nt, out = _new_mat(name)
    lw, pw, mul = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    lw.inputs["Blend"].default_value = 0.25
    pw.operation, pw.use_clamp, pw.inputs[1].default_value = "POWER", True, 2.4
    mul.operation, mul.use_clamp, mul.inputs[1].default_value = "MULTIPLY", True, 0.16
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mul.inputs[0])
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.86, 0.96, 1.00, 1.0), 2.8
    nt.links.new(mul.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _ = obj_vec(nt, root)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_acrid_smoke_mat(name: str, root: Any, opacity_scale: float = 0.82) -> bpy.types.Material:
    """Dark acrid charcoal-grey / soot-black electrolyte smoke (`(0.038,0.043,0.052)..(0.105,0.115,0.128)`) w/ warm firelight underside."""
    mat, nt, out = _new_mat(name)
    vec = obj_vec(nt, root)
    nw, vs, va = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 3.2, 5.0
    vs.operation, vs.inputs["Scale"].default_value, va.operation = "SCALE", 0.30, "ADD"
    nt.links.new(vec, nw.inputs["Vector"])
    nt.links.new(nw.outputs["Color"], vs.inputs[0])
    nt.links.new(vec, va.inputs[0])
    nt.links.new(vs.outputs["Vector"], va.inputs[1])

    nm = nt.nodes.new("ShaderNodeTexNoise")
    nm.inputs["Scale"].default_value, nm.inputs["Detail"].default_value, nm.inputs["Roughness"].default_value = 6.2, 8.0, 0.72
    nt.links.new(va.outputs["Vector"], nm.inputs["Vector"])

    n_rem = nt.nodes.new("ShaderNodeMapRange")
    n_rem.interpolation_type, n_rem.clamp = "SMOOTHSTEP", True
    n_rem.inputs["From Min"].default_value, n_rem.inputs["From Max"].default_value = 0.24, 0.70
    nt.links.new(nm.outputs["Fac"], n_rem.inputs["Value"])

    attr_f, attr_h = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeAttribute")
    attr_f.attribute_name, attr_h.attribute_name = "plume_fade", "heat_glow"
    m1, m2, m3 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    for m in (m1, m2, m3):
        m.operation, m.use_clamp = "MULTIPLY", True
    m3.inputs[1].default_value = float(opacity_scale)
    nt.links.new(_abs_dot_ni_pow(nt, 2.05), m1.inputs[0])
    nt.links.new(n_rem.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(attr_f.outputs["Fac"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], m3.inputs[0])

    cm, hm = nt.nodes.new("ShaderNodeMix"), nt.nodes.new("ShaderNodeMath")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = (0.036, 0.041, 0.049, 1.0), (0.105, 0.115, 0.128, 1.0)
    nt.links.new(nm.outputs["Fac"], cm.inputs[0])
    hm.operation, hm.inputs[1].default_value = "MULTIPLY", 1.65
    nt.links.new(attr_h.outputs["Fac"], hm.inputs[0])

    sb, tr, mx = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cm.outputs[2], sb.inputs["Base Color"])
    sb.inputs["Roughness"].default_value, sb.inputs["Specular IOR Level"].default_value = 0.98, 0.01
    sb.inputs["Emission Color"].default_value = (1.0, 0.28, 0.008, 1.0)
    nt.links.new(hm.outputs["Value"], sb.inputs["Emission Strength"])
    nt.links.new(m3.outputs["Value"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(sb.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_vent_flame_mat(name: str, root: Any) -> bpy.types.Material:
    """Domain-warped turbulent AgX molten amber-orange-red fire (`soot_cut~0.44`, Strength 6-11.5, zero pale yellow!)."""
    mat, nt, out = _new_mat(name)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.9, 1.9, 0.62)  # Vertical upward-licking turbulent flame tongues
    nt.links.new(obj_vec(nt, root), mp.inputs["Vector"])

    nw, vs, va = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = 11.0, 4.0
    vs.operation, vs.inputs["Scale"].default_value, va.operation = "SCALE", 0.055, "ADD"
    nt.links.new(mp.outputs["Vector"], nw.inputs["Vector"])
    nt.links.new(nw.outputs["Color"], vs.inputs[0])
    nt.links.new(mp.outputs["Vector"], va.inputs[0])
    nt.links.new(vs.outputs["Vector"], va.inputs[1])

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 26.0, 8.0, 0.74
    nt.links.new(va.outputs["Vector"], ns.inputs["Vector"])

    attr_f = nt.nodes.new("ShaderNodeAttribute")
    attr_f.attribute_name = "flame_fade"
    m1, m2 = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    m1.operation, m1.use_clamp, m2.operation, m2.use_clamp = "MULTIPLY", True, "MULTIPLY", True
    nt.links.new(_abs_dot_ni_pow(nt, 2.1), m1.inputs[0])
    nt.links.new(ns.outputs["Fac"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(attr_f.outputs["Fac"], m2.inputs[1])

    # Soot cut (~0.44 midpoint) carves crisp ragged turbulent tongues (never smooth pale banana fins!)
    alpha_r = nt.nodes.new("ShaderNodeMapRange")
    alpha_r.interpolation_type, alpha_r.clamp = "SMOOTHSTEP", True
    alpha_r.inputs["From Min"].default_value, alpha_r.inputs["From Max"].default_value = 0.24, 0.64
    nt.links.new(m2.outputs["Value"], alpha_r.inputs["Value"])

    # Strict 4-stop AgX molten crimson-orange -> amber-orange -> tight inner hot core ramp
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation = "LINEAR"
    el = cr.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.04, 0.005, 0.002, 1.0)
    el[1].position, el[1].color = 0.34, (1.00, 0.140, 0.004, 1.0)
    e2 = el.new(0.66)
    e2.color = (1.00, 0.420, 0.012, 1.0)
    e3 = el.new(0.92)
    e3.color = (1.00, 0.720, 0.040, 1.0)
    nt.links.new(alpha_r.outputs["Result"], cr.inputs["Fac"])

    st_r = nt.nodes.new("ShaderNodeMapRange")
    st_r.clamp = True
    st_r.inputs["To Min"].default_value, st_r.inputs["To Max"].default_value = 5.5, 11.2
    nt.links.new(alpha_r.outputs["Result"], st_r.inputs["Value"])

    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cr.outputs["Color"], em.inputs["Color"])
    nt.links.new(st_r.outputs["Result"], em.inputs["Strength"])
    nt.links.new(alpha_r.outputs["Result"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def make_spark_streak_mat(name: str, strength: float = 14.5, rgb: tuple[float, float, float] = (1.0, 0.36, 0.012)) -> bpy.types.Material:
    """High-contrast AgX incandescent molten orange-gold spark streak shader with shadow bypass."""
    mat, nt, out = _new_mat(name)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*rgb, 1.0), float(strength)
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat
