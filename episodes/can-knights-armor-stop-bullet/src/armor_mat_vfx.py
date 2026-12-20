"""armor_mat_vfx.py — V4 AgX VFX, Gambeson Core, Bone Marrow, Gunsmoke & Trauma Wave Materials (<= 215 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import armor_shader_ops as SO


def build_gambeson_core_mat(torso_root: Any) -> Any:
    """3-layer cutaway cross-section via UV.x: crisp dark linen borders (0..0.16, 0.84..1.0) + dual-scale coarse wool batting."""
    mat = bpy.data.materials.new("Mat_AR_Gambeson_Core")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    vec = SO.obj_vec(nt, torso_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    uv, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep_uv.inputs["Vector"])
    ns_c, ns_f = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    ns_c.inputs["Scale"].default_value, ns_c.inputs["Detail"].default_value, ns_c.inputs["Roughness"].default_value = 140.0, 8.0, 0.78
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 420.0, 7.0, 0.82
    nt.links.new(vec, ns_c.inputs["Vector"])
    nt.links.new(vec, ns_f.inputs["Vector"])
    wool_n = SO.mix_node(nt, "FLOAT", 0.52, ns_c.outputs["Fac"], ns_f.outputs["Fac"])

    # UV.x: 0..0.16 crisp outer linen skin, 0.16..0.84 coarse fibrous wool batting, 0.84..1.0 crisp inner linen lining
    core_m = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep_uv.outputs["X"], 0.14, 0.18, 0.0, 1.0, smooth=True), SO.map_range(nt, sep_uv.outputs["X"], 0.82, 0.86, 1.0, 0.0, smooth=True), True)
    pinch = SO.map_range(nt, SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SINE", SO.math_node(nt, "MULTIPLY", sep.outputs["Z"], 68.9655))), 0.0, 0.24, 0.36, 1.0, smooth=True)
    wool = SO.mix_node(nt, "RGBA", wool_n, (0.022, 0.018, 0.014, 1.0), (0.038, 0.032, 0.024, 1.0))
    wool_tuft = SO.mix_node(nt, "RGBA", pinch, (0.014, 0.011, 0.008, 1.0), wool)
    linen_skin = (0.011, 0.009, 0.007, 1.0)
    nt.links.new(SO.mix_node(nt, "RGBA", core_m, linen_skin, wool_tuft), bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.68, 0.0018
    nt.links.new(SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "MULTIPLY", wool_n, pinch, True), SO.map_range(nt, core_m, 0.0, 1.0, 0.28, 1.0), True), bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    SO.set_bsdf(bsdf, (("Roughness", 0.95), ("Specular IOR Level", 0.04), ("Sheen Weight", 0.08), ("Sheen Tint", (0.03, 0.025, 0.02, 1.0)), ("Emission Strength", 0.0)))
    return mat


def build_bone_marrow_mat(torso_root: Any) -> tuple[Any, Any, Any]:
    """V9 Dark wet oxblood trabecular marrow (`Em=0.0, SSS=0.0` Beat 2 -> ZERO salmon-pink; Beat 3 `(0.88,0.004,0.006)` @ 1.55)."""
    mat = bpy.data.materials.new("Mat_AR_Bone_Marrow")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    out = nt.nodes["Material Output"]
    vec = SO.obj_vec(nt, torso_root)

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "F1"
    vor.inputs["Scale"].default_value, vor.inputs["Randomness"].default_value = 220.0, 0.90
    nt.links.new(vec, vor.inputs["Vector"])
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 120.0, 10.0, 0.78
    nt.links.new(vec, ns.inputs["Vector"])
    trab = SO.mix_node(nt, "FLOAT", 0.42, SO.map_range(nt, vor.outputs["Distance"], 0.05, 0.72, 0.0, 1.0), ns.outputs["Fac"])

    bc_mix = nt.nodes.new("ShaderNodeMix")
    bc_mix.name, bc_mix.data_type, bc_mix.clamp_factor = "MarrowBaseMix", "RGBA", True
    nt.links.new(trab, bc_mix.inputs[0])
    bc_mix.inputs[6].default_value = (0.008, 0.0005, 0.0008, 1.0)
    bc_mix.inputs[7].default_value = (0.055, 0.003, 0.004, 1.0)
    nt.links.new(bc_mix.outputs[2], bsdf.inputs["Base Color"])

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.45, 0.0015
    nt.links.new(trab, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    v_crack = nt.nodes.new("ShaderNodeValue")
    v_crack.name, v_crack.outputs[0].default_value = "RibCrackProg", 0.0
    v_b3 = nt.nodes.new("ShaderNodeValue")
    v_b3.name, v_b3.outputs[0].default_value = "Beat3CrimsonFac", 0.0
    SO.set_bsdf(bsdf, (
        ("Roughness", 0.18), ("Coat Weight", 1.0), ("Coat Roughness", 0.05), ("Coat IOR", 1.40),
        ("Specular IOR Level", 0.65), ("Subsurface Weight", 0.0),
    ))
    nt.links.new(SO.mix_node(nt, "RGBA", v_b3.outputs[0], (0.0, 0.0, 0.0, 1.0), (0.88, 0.004, 0.006, 1.0)), bsdf.inputs["Emission Color"])
    v_em_b2 = nt.nodes.new("ShaderNodeValue")
    v_em_b2.name, v_em_b2.outputs[0].default_value = "MarrowEmB2", 0.0
    v_em_b3 = nt.nodes.new("ShaderNodeValue")
    v_em_b3.name, v_em_b3.outputs[0].default_value = "MarrowEmB3", 1.55
    em_mult = SO.mix_node(nt, "FLOAT", v_b3.outputs[0], v_em_b2.outputs[0], v_em_b3.outputs[0])
    nt.links.new(SO.math_node(nt, "MULTIPLY", v_crack.outputs[0], em_mult), bsdf.inputs["Emission Strength"])

    # Hard transparency gate when rib_crack <= 0.02 so ZERO premature red can ever show at f=916
    vis_gate = SO.map_range(nt, v_crack.outputs[0], 0.02, 0.06, 0.0, 1.0, clamp_out=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(vis_gate, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat, v_crack, v_b3


def build_spark_streak_mat() -> Any:
    """High-contrast pure `Emission + Transparent` tapered white-gold -> molten-amber spark streaks (`Emission 12-22`)."""
    mat = bpy.data.materials.new("Mat_AR_Spark_Streak")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    uv, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    w_mask = SO.map_range(nt, SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 0.0, 0.46, 1.0, 0.0, smooth=True)
    len_mask = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep.outputs["X"], 0.0, 0.30, 0.0, 1.0, smooth=True), SO.map_range(nt, sep.outputs["X"], 0.86, 1.0, 1.0, 0.0, smooth=True))
    alpha = SO.math_node(nt, "POWER", SO.math_node(nt, "MULTIPLY", w_mask, len_mask, True), 1.30, True)
    nt.links.new(SO.mix_node(nt, "RGBA", sep.outputs["X"], (1.0, 0.24, 0.004, 1.0), (1.0, 0.84, 0.22, 1.0)), em.inputs["Color"])
    nt.links.new(SO.map_range(nt, sep.outputs["X"], 0.0, 1.0, 11.0, 21.0), em.inputs["Strength"])
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_trail_ember_mat() -> Any:
    """Fine Shot 1A propellant embers tapering from white-hot needle tips (`UV.x=1`) to deep molten ember-orange tails (`UV.x=0`)."""
    mat = bpy.data.materials.new("Mat_AR_Trail_Ember")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    uv, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    w_mask = SO.map_range(nt, SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 0.0, 0.45, 1.0, 0.0, smooth=True)
    len_mask = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep.outputs["X"], 0.0, 0.35, 0.0, 1.0, smooth=True), SO.map_range(nt, sep.outputs["X"], 0.90, 1.0, 1.0, 0.0, smooth=True))
    alpha = SO.math_node(nt, "POWER", SO.math_node(nt, "MULTIPLY", w_mask, len_mask, True), 1.35, True)
    t_tip = SO.map_range(nt, sep.outputs["X"], 0.25, 1.0, 0.0, 1.0, smooth=True)
    nt.links.new(SO.mix_node(nt, "RGBA", t_tip, (1.0, 0.14, 0.002, 1.0), (1.0, 0.92, 0.52, 1.0)), em.inputs["Color"])
    nt.links.new(SO.map_range(nt, sep.outputs["X"], 0.0, 1.0, 7.5, 19.0), em.inputs["Strength"])
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_mach_wake_mat(bullet_root: Any) -> Any:
    """Crisp feathered Fresnel supersonic Mach wake trailing 9mm FMJ (`alpha <= 0.22` for crisp f=138 bullet pop)."""
    mat = bpy.data.materials.new("Mat_AR_Mach_Wake")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.30
    rim = SO.math_node(nt, "POWER", SO.map_range(nt, lw.outputs["Facing"], 0.16, 0.86, 0.0, 1.0), 1.9, True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(SO.obj_vec(nt, bullet_root), sep.inputs["Vector"])
    axial = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep.outputs["X"], -0.145, -0.018, 0.0, 1.0), SO.map_range(nt, sep.outputs["X"], -0.012, -0.002, 1.0, 0.0))
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 42.0, 5.0
    nt.links.new(SO.obj_vec(nt, bullet_root, (0.26, 3.0, 3.0)), ns.inputs["Vector"])
    alpha = SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "MULTIPLY", rim, axial, True), SO.map_range(nt, ns.outputs["Fac"], 0.26, 0.76, 0.03, 0.22), True)
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.78, 0.90, 1.0, 1.0), 3.0
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_gunsmoke_wisp_mat(bullet_root: Any) -> Any:
    """Subtle wispy warm-grey gunsmoke propellant trail behind 9mm bullet in Shot 1A (`alpha <= 0.12`)."""
    mat = bpy.data.materials.new("Mat_AR_Gunsmoke_Wisp")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf, tr, mx = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    SO.set_bsdf(bsdf, (("Base Color", (0.28, 0.27, 0.25, 1.0)), ("Roughness", 0.95), ("Specular IOR Level", 0.0), ("Emission Color", (0.42, 0.36, 0.30, 1.0)), ("Emission Strength", 0.35)))
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    core = SO.math_node(nt, "POWER", SO.map_range(nt, lw.outputs["Facing"], 0.0, 0.82, 1.0, 0.0), 2.0, True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(SO.obj_vec(nt, bullet_root), sep.inputs["Vector"])
    axial = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep.outputs["X"], -0.070, -0.018, 0.0, 1.0, smooth=True), SO.map_range(nt, sep.outputs["X"], -0.017, -0.014, 1.0, 0.0, smooth=True))
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 65.0, 5.0
    nt.links.new(SO.obj_vec(nt, bullet_root, (0.45, 2.5, 2.5)), ns.inputs["Vector"])
    alpha = SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "MULTIPLY", core, axial, True), SO.map_range(nt, ns.outputs["Fac"], 0.35, 0.82, 0.0, 0.12), True)
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat


def build_impact_flash_core_mat() -> tuple[Any, Any]:
    """Tight feathered AgX amber-gold steel-contact impact flash (`f=192..200`, ZERO pale peach blob!)."""
    mat = bpy.data.materials.new("Mat_AR_Impact_Flash_Core")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    core = SO.math_node(nt, "POWER", SO.map_range(nt, lw.outputs["Facing"], 0.0, 0.78, 1.0, 0.0, smooth=True), 2.5, True)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 34.0, 4.0
    v_int = nt.nodes.new("ShaderNodeValue")
    v_int.name, v_int.outputs[0].default_value = "FlashCoreInt", 0.0
    nt.links.new(SO.mix_node(nt, "RGBA", core, (1.0, 0.18, 0.002, 1.0), (1.0, 0.56, 0.020, 1.0)), em.inputs["Color"])
    em.inputs["Strength"].default_value = 11.5
    alpha = SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "MULTIPLY", core, SO.map_range(nt, ns.outputs["Fac"], 0.25, 0.80, 0.55, 1.0), True), v_int.outputs[0], True)
    nt.links.new(alpha, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat, v_int


def build_ballistic_gel_torso_mat(torso_root: Any) -> tuple[Any, Any]:
    """Ultra-clear single-sided anatomical cutaway torso (`Backfacing -> Transparent`, facing alpha <= 0.06, ZERO blue wash!)."""
    mat = bpy.data.materials.new("Mat_AR_Ballistic_Gel_Torso")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr, bsdf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    geom, lw = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    v_xray = nt.nodes.new("ShaderNodeValue")
    v_xray.name, v_xray.outputs[0].default_value = "TorsoXRay", 0.0
    rim = SO.math_node(nt, "POWER", SO.map_range(nt, lw.outputs["Facing"], 0.28, 0.94, 0.0, 1.0), 2.8, True)
    SO.set_bsdf(bsdf, (("Base Color", (0.24, 0.34, 0.44, 1.0)), ("Emission Color", (0.20, 0.46, 0.68, 1.0)), ("Roughness", 0.06), ("IOR", 1.44), ("Specular IOR Level", 0.36)))
    nt.links.new(SO.math_node(nt, "MULTIPLY", rim, 0.36), bsdf.inputs["Emission Strength"])
    front_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(SO.math_node(nt, "MULTIPLY", rim, 0.22, True), front_mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], front_mix.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], front_mix.inputs[2])
    bf_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], bf_mix.inputs["Fac"])
    nt.links.new(front_mix.outputs["Shader"], bf_mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], bf_mix.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, bf_mix.outputs["Shader"]), out.inputs["Surface"])
    return mat, v_xray


def build_trauma_wave_mat() -> tuple[Any, Any]:
    """Thin razor-crisp deep-crimson-to-amber shockwave front with domain-warped noise breakup (`alpha<=0.62`, `Em=3.2`)."""
    mat = bpy.data.materials.new("Mat_AR_Trauma_Wave")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    v_int = nt.nodes.new("ShaderNodeValue")
    v_int.name, v_int.outputs[0].default_value = "TraumaWaveInt", 0.0
    uv, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])

    # Domain-warped organic noise breakup across thin wavefront (ZERO solid pastel-peach Wi-Fi bars!)
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value, n_warp.inputs["Detail"].default_value, n_warp.inputs["Roughness"].default_value = 9.0, 5.0, 0.65
    nt.links.new(uv.outputs["UV"], n_warp.inputs["Vector"])
    u_warp = SO.math_node(nt, "ADD", sep.outputs["X"], SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "SUBTRACT", n_warp.outputs["Fac"], 0.5), 0.22))
    w_core = SO.map_range(nt, SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SUBTRACT", u_warp, 0.5)), 0.0, 0.44, 1.0, 0.0, smooth=True)
    span_fade = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, sep.outputs["Y"], 0.0, 0.16, 0.0, 1.0, smooth=True), SO.map_range(nt, sep.outputs["Y"], 0.84, 1.0, 1.0, 0.0, smooth=True))
    n_brk = nt.nodes.new("ShaderNodeTexNoise")
    n_brk.inputs["Scale"].default_value, n_brk.inputs["Detail"].default_value = 24.0, 6.0
    nt.links.new(uv.outputs["UV"], n_brk.inputs["Vector"])
    brk = SO.map_range(nt, n_brk.outputs["Fac"], 0.24, 0.78, 0.34, 1.0)
    band = SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "POWER", SO.math_node(nt, "MULTIPLY", w_core, span_fade, True), 1.65, True), brk, True)

    nt.links.new(SO.mix_node(nt, "RGBA", w_core, (0.72, 0.004, 0.001, 1.0), (1.0, 0.16, 0.003, 1.0)), em.inputs["Color"])
    em.inputs["Strength"].default_value = 4.6
    nt.links.new(SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "MULTIPLY", band, 0.78, True), v_int.outputs[0], True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(SO.shadow_bypass(nt, mx.outputs["Shader"]), out.inputs["Surface"])
    return mat, v_int
