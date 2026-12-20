"""chainmail_mat_vfx.py — AgX Feathered Muzzle Plume, Refractive Gel Cavity, Shock Wake & Tapered Spark Shaders (<= 260 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import chainmail_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def set_bsdf(bsdf: Any, pairs: tuple[tuple[str, Any], ...]) -> None:
    for k, v in pairs:
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v


def obj_vec(nt: Any, root: Any = None, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    if scale == (1.0, 1.0, 1.0):
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def math_node(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    for idx, val in ((0, a), (1, b)):
        if val is not None:
            if isinstance(val, (int, float)):
                n.inputs[idx].default_value = float(val)
            else:
                nt.links.new(val, n.inputs[idx])
    return n.outputs["Value"]


def mix_node(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type, n.clamp_factor = dtype, True
    i_a, i_b, o_idx = (6, 7, 2) if dtype == "RGBA" else (2, 3, 0)
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    for idx, val in ((i_a, a), (i_b, b)):
        if isinstance(val, (int, float, tuple)):
            n.inputs[idx].default_value = val
        else:
            nt.links.new(val, n.inputs[idx])
    return n.outputs[o_idx]


def map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    n = nt.nodes.new("ShaderNodeMapRange")
    n.interpolation_type, n.clamp = "SMOOTHSTEP", True
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = f0, f1
    n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = t0, t1
    nt.links.new(val, n.inputs["Value"])
    return n.outputs["Result"]


def _shadow_bypass(nt: Any, shader_out: Any, trans_col: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0)) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = trans_col
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_out, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    return mx.outputs["Shader"]


def _domain_warped_noise(nt: Any, vec: Any, scale_a: float, scale_b: float) -> Any:
    n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n1.inputs["Distortion"].default_value = scale_a, 5.0, 1.25
    n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value, n2.inputs["Roughness"].default_value = scale_b, 7.0, 0.68
    vadd, vscale = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    vadd.operation, vscale.operation, vscale.inputs["Scale"].default_value = "ADD", "SCALE", 0.018
    nt.links.new(vec, n1.inputs["Vector"])
    nt.links.new(n1.outputs["Color"], vscale.inputs[0])
    nt.links.new(vec, vadd.inputs[0])
    nt.links.new(vscale.outputs["Vector"], vadd.inputs[1])
    nt.links.new(vadd.outputs["Vector"], n2.inputs["Vector"])
    return n2.outputs["Fac"]


def _abs_dot_ni_pow(nt: Any, power: float) -> Any:
    geom, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot.inputs[1])
    return math_node(nt, "POWER", math_node(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True), power, clamp=True)


def build_gel_interior_bypass(nt: Any, lp: Any, visible_shader: Any) -> Any:
    """Bypass pure TIR/glossy reflections, shadow, diffuse & multi-bounce rays while ALLOWING direct rough-gel transmission."""
    # Cycles GGX transmission (gel Roughness=0.018) sets Is Transmission=1 AND Is Glossy=1; TIR sets Is Glossy=1, Is Trans=0, Ray Depth>=2.
    pure_gl = math_node(nt, "MULTIPLY", lp.outputs["Is Glossy Ray"], math_node(nt, "SUBTRACT", 1.0, lp.outputs["Is Transmission Ray"], True), True)
    deep = math_node(nt, "MAXIMUM", math_node(nt, "GREATER_THAN", lp.outputs["Ray Depth"], 1.5, True), math_node(nt, "GREATER_THAN", lp.outputs["Transmission Depth"], 1.5, True), True)
    bypass = math_node(nt, "MAXIMUM", math_node(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"], True), math_node(nt, "MAXIMUM", pure_gl, deep, True), True)
    tr_b, mx_b = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_b.inputs["Color"].default_value, mx_b.name = (1.0, 1.0, 1.0, 1.0), "GelInteriorBypassMix"
    for src, dst in ((bypass, mx_b.inputs["Fac"]), (visible_shader, mx_b.inputs[1]), (tr_b.outputs["BSDF"], mx_b.inputs[2])):
        nt.links.new(src, dst)
    return mx_b.outputs["Shader"]


def build_gel_cavity_mat(gel_root: Any) -> Any:
    """Hollow translucent air-in-gel interface (~82% clear amber core, Fresnel^2.8 glassy rim, longitudinal tear bump, ZERO diffuse cream)."""
    mat = bpy.data.materials.new("Mat_CM_Gel_Cavity")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, tr = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent")
    gl, em = nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeEmission")
    lw, geom, lp = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath")
    vec, ns, bump = obj_vec(nt, gel_root, (0.28, 3.8, 3.8)), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tr.inputs["Color"].default_value = (0.94, 0.84, 0.66, 1.0)
    gl.distribution, gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = "MULTI_GGX", (0.96, 0.90, 0.78, 1.0), 0.11
    em.inputs["Color"].default_value, lw.inputs["Blend"].default_value = (1.0, 0.90, 0.72, 1.0), 0.50
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 48.0, 7.0, 0.65
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.45, 0.0012
    for src, dst in ((vec, ns.inputs["Vector"]), (ns.outputs["Fac"], bump.inputs["Height"]), (bump.outputs["Normal"], gl.inputs["Normal"]), (bump.outputs["Normal"], lw.inputs["Normal"])):
        nt.links.new(src, dst)
    bf_mul = mix_node(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, 0.45)
    rim_pow = math_node(nt, "POWER", lw.outputs["Facing"], 2.8, True)
    em_pow = math_node(nt, "POWER", lw.outputs["Facing"], 4.0, True)
    nt.links.new(math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", em_pow, 0.14, True), bf_mul, True), em.inputs["Strength"])
    add_rim = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(gl.outputs["BSDF"], add_rim.inputs[0])
    nt.links.new(em.outputs["Emission"], add_rim.inputs[1])
    fiss = math_node(nt, "MULTIPLY", map_range(nt, ns.outputs["Fac"], 0.56, 0.88, 0.0, 0.12), lw.outputs["Facing"], True)
    raw_op = math_node(nt, "ADD", map_range(nt, rim_pow, 0.0, 1.0, 0.16, 0.86), fiss, True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    mx.name = "CavityCoreRimMix"
    for src, dst in (
        (math_node(nt, "MULTIPLY", raw_op, bf_mul, True), mx.inputs["Fac"]),
        (tr.outputs["BSDF"], mx.inputs[1]), (add_rim.outputs["Shader"], mx.inputs[2]),
        (build_gel_interior_bypass(nt, lp, mx.outputs["Shader"]), out.inputs["Surface"]),
    ):
        nt.links.new(src, dst)
    return mat


def _build_single_plume_shell(
    name: str, pistol_root: Any, base_em: float, soot_cut: float, power: float, max_alpha: float,
) -> tuple[Any, Any]:
    """Pure feathered AgX molten amber-gold muzzle flash (`Transparent + Emission`, ZERO white diffuse napkin cuff!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr, em, lp = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeLightPath")

    vec = obj_vec(nt, pistol_root)
    warp = _domain_warped_noise(nt, vec, 28.0, 62.0)
    core = _abs_dot_ni_pow(nt, power)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_node(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.00, 0.18, 0.35, 1.0), map_range(nt, sep.outputs["X"], 0.65, 1.00, 1.0, 0.0), True)
    density = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", core, map_range(nt, warp, 0.24, 0.82, 0.10, 1.0), True), ax_fade, True)

    # AgX deep molten fire ramp: (1.0, 0.22, 0.002) -> (1.0, 0.50, 0.010), core 9.5 / outer 5.8
    fire_mask = map_range(nt, density, soot_cut, 0.88, 0.0, 1.0)
    amber = mix_node(nt, "RGBA", fire_mask, (1.0, 0.22, 0.002, 1.0), (1.0, 0.50, 0.010, 1.0))
    nt.links.new(amber, em.inputs["Color"])

    v_heat = nt.nodes.new("ShaderNodeValue")
    v_heat.name, v_heat.outputs[0].default_value = "MuzzleHeat", 1.0
    ray_mul = mix_node(nt, "FLOAT", lp.outputs["Is Diffuse Ray"], 1.0, 0.18)
    em_str = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", v_heat.outputs[0], base_em), math_node(nt, "MULTIPLY", ray_mul, map_range(nt, fire_mask, 0.0, 1.0, 0.45, 1.0)))
    nt.links.new(em_str, em.inputs["Strength"])

    mx_alpha = nt.nodes.new("ShaderNodeMixShader")
    alpha = map_range(nt, density, 0.14, 0.78, 0.0, max_alpha)
    nt.links.new(alpha, mx_alpha.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_alpha.inputs[1])
    nt.links.new(em.outputs["Emission"], mx_alpha.inputs[2])
    nt.links.new(_shadow_bypass(nt, mx_alpha.outputs["Shader"]), out.inputs["Surface"])
    return mat, v_heat


def build_muzzle_plume_mats(pistol_root: Any) -> dict[str, Any]:
    """Build AgX deep molten amber-orange muzzle core (9.5 str) & outer halo (5.8 str) + wispy dark smoke (alpha<=0.14)."""
    m_core, h_core = _build_single_plume_shell("Mat_CM_Muzzle_Core", pistol_root, 9.5, 0.30, 2.20, 0.86)
    m_outer, h_outer = _build_single_plume_shell("Mat_CM_Muzzle_Outer", pistol_root, 5.8, 0.42, 2.35, 0.50)

    for vn in (h_core, h_outer):
        for f, val in ((550, 0.0), (552, 1.0), (562, 1.0), (578, 0.94), (588, 0.92), (600, 0.24), (606, 0.0)):
            vn.outputs[0].default_value = val
            vn.outputs[0].keyframe_insert("default_value", frame=f)
    for m in (m_core, m_outer):
        SA.set_fcurve_interp(m.node_tree, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Ultra-subtle wispy dark-grey burnt-gunpowder smoke (alpha <= 0.14, ZERO emission, ZERO pale napkin!)
    m_smoke = bpy.data.materials.new("Mat_CM_Gunpowder_Smoke")
    m_smoke.use_nodes = True
    nt = m_smoke.node_tree
    nt.nodes.clear()
    out, tr = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, (("Base Color", (0.012, 0.012, 0.014, 1.0)), ("Roughness", 0.96), ("Specular IOR Level", 0.02), ("Emission Strength", 0.0)))
    warp = _domain_warped_noise(nt, obj_vec(nt, pistol_root), 18.0, 44.0)
    core = _abs_dot_ni_pow(nt, 2.35)
    alpha = math_node(nt, "MULTIPLY", core, map_range(nt, warp, 0.38, 0.86, 0.0, 0.14), clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    nt.links.new(_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return {"muzzle_core": m_core, "muzzle_outer": m_outer, "gunpowder_smoke": m_smoke}


def build_shock_wake_mat(name: str, root: Any, max_alpha: float = 0.11) -> Any:
    """Wide-feathered translucent Fresnel Mach air-compression shimmer cone (ZERO sharp wire silhouette lines!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, tr, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.78, 0.88, 1.0, 1.0), 1.35
    geom, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot.inputs[1])
    adot = math_node(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
    bell = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", math_node(nt, "POWER", adot, 0.95, True), math_node(nt, "POWER", math_node(nt, "SUBTRACT", 1.0, adot, True), 1.15, True), True), 3.6, True)
    tc, sep, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ax_fade = math_node(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.02, 0.42, 0.0, 1.0), map_range(nt, sep.outputs["X"], 0.78, 0.99, 1.0, 0.0), True)
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 34.0, 4.0
    nt.links.new(obj_vec(nt, root, (0.6, 2.5, 2.5)), ns.inputs["Vector"])
    alpha = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", bell, ax_fade, True), map_range(nt, ns.outputs["Fac"], 0.22, 0.82, 0.35, 1.0), True), max_alpha, True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_spark_streak_mat() -> Any:
    """Rich AgX molten orange-gold spark streaks (`(1.0,0.38,0.01)->(1.0,0.68,0.04)`, Str 4.5..12.0, ZERO white needles!)."""
    mat = bpy.data.materials.new("Mat_CM_Spark_Amber")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, tr, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    tc, sep, mx = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(mix_node(nt, "RGBA", map_range(nt, sep.outputs["Z"], 0.18, 0.94, 0.0, 1.0), (1.0, 0.38, 0.010, 1.0), (1.0, 0.68, 0.040, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, sep.outputs["Z"], 0.05, 0.95, 4.2, 12.0), em.inputs["Strength"])
    nt.links.new(map_range(nt, sep.outputs["Z"], 0.0, 0.38, 0.0, 0.92), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(_shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_sheared_and_rivet_mats(mail_root: Any) -> tuple[Any, Any, Any]:
    """Blazing `<0.4mm` sheared cut-cap rims (6.8 str at 0772), tip_heat-tapered C-half body & dark rivets."""
    m_sh = bpy.data.materials.new("Mat_CM_Sheared_Steel_Hot")
    m_sh.use_nodes = True
    nt_s = m_sh.node_tree
    bsdf = nt_s.nodes["Principled BSDF"]
    ns = nt_s.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 5.0
    nt_s.links.new(obj_vec(nt_s, mail_root), ns.inputs["Vector"])
    set_bsdf(bsdf, (("Base Color", (0.045, 0.048, 0.055, 1.0)), ("Metallic", 0.92), ("Roughness", 0.26)))
    em_col = mix_node(nt_s, "RGBA", map_range(nt_s, ns.outputs["Fac"], 0.25, 0.80, 0.0, 1.0), (1.0, 0.36, 0.003, 1.0), (1.0, 0.58, 0.012, 1.0))
    nt_s.links.new(em_col, bsdf.inputs["Emission Color"])
    v_shem = nt_s.nodes.new("ShaderNodeValue")
    v_shem.name = "ShearedTipEmission"
    nt_s.links.new(v_shem.outputs[0], bsdf.inputs["Emission Strength"])
    for f, val in ((1, 0.0), (738, 0.0), (740, 7.6), (772, 6.8), (820, 3.8), (900, 1.2), (995, 0.35), (C.TOTAL_FRAMES, 0.2)):
        v_shem.outputs[0].default_value = val
        v_shem.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt_s, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Spatial tip_heat taper: middle 70% stays dark gunmetal steel (Em<=0.15), ends ramp to molten amber-orange
    m_sb = bpy.data.materials.new("Mat_CM_Hero_SnapBody")
    m_sb.use_nodes = True
    nt_b = m_sb.node_tree
    bsdf_b = nt_b.nodes["Principled BSDF"]
    ns_b = nt_b.nodes.new("ShaderNodeTexNoise")
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value = 85.0, 5.0
    nt_b.links.new(obj_vec(nt_b, None), ns_b.inputs["Vector"])
    set_bsdf(bsdf_b, (("Base Color", (0.055, 0.060, 0.068, 1.0)), ("Metallic", 0.94), ("Roughness", 0.24), ("Anisotropic", 0.38)))
    attr_th = nt_b.nodes.new("ShaderNodeAttribute")
    attr_th.attribute_name = "tip_heat"
    th_ramp = map_range(nt_b, attr_th.outputs["Fac"], 0.36, 0.96, 0.02, 1.0)
    cool_col = mix_node(nt_b, "RGBA", th_ramp, (0.95, 0.025, 0.0003, 1.0), (1.0, 0.30, 0.003, 1.0))
    nt_b.links.new(cool_col, bsdf_b.inputs["Emission Color"])
    v_sb = nt_b.nodes.new("ShaderNodeValue")
    v_sb.name = "SnapBodyCoolEmission"
    em_mod = math_node(nt_b, "MULTIPLY", th_ramp, map_range(nt_b, ns_b.outputs["Fac"], 0.15, 0.85, 0.84, 1.0))
    nt_b.links.new(math_node(nt_b, "MULTIPLY", v_sb.outputs[0], em_mod), bsdf_b.inputs["Emission Strength"])
    for f, val in ((1, 0.0), (738, 0.0), (740, 3.4), (772, 2.8), (815, 1.6), (852, 0.7), (900, 0.0), (C.TOTAL_FRAMES, 0.0)):
        v_sb.outputs[0].default_value = val
        v_sb.outputs[0].keyframe_insert("default_value", frame=f)
    SA.set_fcurve_interp(nt_b, interp="BEZIER", handle_type="AUTO_CLAMPED")

    # Dark gunmetal forged steel rivets with subtle volcanic amber-orange sheared-shank glint
    m_rv = bpy.data.materials.new("Mat_CM_Rivet_Steel")
    m_rv.use_nodes = True
    nt_r = m_rv.node_tree
    bsdf_r = nt_r.nodes["Principled BSDF"]
    tc_r, sep_r = nt_r.nodes.new("ShaderNodeTexCoord"), nt_r.nodes.new("ShaderNodeSeparateXYZ")
    nt_r.links.new(tc_r.outputs["Object"], sep_r.inputs["Vector"])
    set_bsdf(bsdf_r, (
        ("Base Color", (0.075, 0.082, 0.095, 1.0)), ("Metallic", 0.94), ("Roughness", 0.28),
        ("Anisotropic", 0.30), ("Emission Color", (1.0, 0.32, 0.006, 1.0)),
    ))
    nt_r.links.new(map_range(nt_r, sep_r.outputs["X"], -0.0018, -0.0011, 1.6, 0.0), bsdf_r.inputs["Emission Strength"])
    return m_sh, m_rv, m_sb


def build_leather_grip_mat(_sword_root: Any = None) -> Any:
    """Dark espresso stitched leather grip in object-local coords (`(0.0025..0.0085), Rough 0.62..0.74, Spec 0.10`)."""
    mat = bpy.data.materials.new("Mat_CM_Leather_Grip")
    mat.use_nodes = True
    nt, bsdf = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
    vec = obj_vec(nt, None)
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "DIAGONAL", "SAW"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 28.0, 1.1
    nt.links.new(vec, wv.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 280.0, 6.0
    nt.links.new(vec, ns.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.014
    ht = math_node(nt, "ADD", math_node(nt, "MULTIPLY", wv.outputs["Fac"], 0.72), math_node(nt, "MULTIPLY", ns.outputs["Fac"], 0.28), True)
    base_l = mix_node(nt, "RGBA", wv.outputs["Fac"], (0.0025, 0.0010, 0.0004, 1.0), (0.0085, 0.0035, 0.0014, 1.0))
    nt.links.new(mix_node(nt, "RGBA", ao.outputs["AO"], (0.0018, 0.0007, 0.0003, 1.0), base_l), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, ht, 0.15, 0.85, 0.62, 0.74), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.48, 0.0012
    nt.links.new(ht, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.10), ("Coat Weight", 0.0)))
    return mat
