"""crossbow_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep #20, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-Calibrated Energy, Spark & Aerodynamic Palette (ZERO salmon-pink under AgX - Punchy)
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.92, 0.34, 1.0)
CYAN_OPTICAL: RGBA = (0.08, 0.78, 1.0, 1.0)
SLIPSTREAM_AIR: RGBA = (0.84, 0.92, 1.0, 1.0)
STRAW_DUST_LO: RGBA = (0.48, 0.36, 0.16, 1.0)
STRAW_DUST_HI: RGBA = (0.86, 0.72, 0.40, 1.0)
STRING_BLUR_TINT: RGBA = (0.78, 0.84, 0.90, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for object-space shaders."""
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with OutputMaterial (and optional Principled BSDF)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    """Safely assign Principled BSDF defaults across Blender 4/5 socket names."""
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    """100% local-space `TexCoord(object=local_root).Object` vector (`None` = own object space)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    """3D organic Perlin Noise texture node."""
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    """Blender 5.3 scalar ShaderNodeMath helper."""
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    """Blender 5.3 VectorMath helper."""
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    """Clamped ShaderNodeMapRange helper."""
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    if dtype == "RGBA" and blend != "MIX":
        mx.blend_type = blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    """Wire a ShaderNodeBump cleanly onto Principled BSDF Normal."""
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so VFX shells cast zero hard shadows."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 6.0, rough: float = 0.60, dist: float = 1.05) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.0, rough=0.56, dist=0.50).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core(nt: Any, blend: float = 0.42, power: float = 1.60) -> Any:
    """Soft center-dense facing falloff (`(1 - Facing)^power`) for feathered energy shells."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def _edge_feather(nt: Any, power: float = 1.80) -> Any:
    """View-aligned edge feather (`abs(dot(N, I))^power`) for wisps, air ribbons & dust clouds."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "POWER", dot_ni, v1=power, clamp=True)


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    """Additive transparent emission shader routed through full shadow bypass."""
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _build_limb_flex_stress_glow(hero_root: Any) -> bpy.types.Material:
    """Vivid AgX molten amber-gold flexural elastic-strain halo enveloping bent limbs (f=312 & f=1146)."""
    mat, nt, out = new_mat("Mat_Crossbow_Limb_Flex_Glow")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, hero_root), sep.inputs["Vector"])
    abs_y = math_n(nt, "ABSOLUTE", sep.outputs["Y"])
    bend_grad = math_n(nt, "MULTIPLY", map_range(nt, abs_y, 0.060, 0.145, 0.0, 1.0, "SMOOTHSTEP"),
                       map_range(nt, abs_y, 0.320, 0.440, 1.0, 0.25, "SMOOTHSTEP"), clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, hero_root, (16.0, 4.5, 20.0)), 4.6, 0.14, 11.0, detail=5.5, rough=0.56, dist=0.80)
    sig = math_n(nt, "MULTIPLY", bend_grad, math_n(nt, "MULTIPLY", _facing_core(nt, 0.44, 1.60),
                 map_range(nt, turb, 0.28, 0.84, 0.25, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    val_s = nt.nodes.new("ShaderNodeValue")
    val_s.name, val_s.outputs[0].default_value = "Limb_Stress_Strength", 0.0
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.12, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val_s.outputs[0]), out)
    return mat


def _build_bowstring_vibration_blur(hero_root: Any) -> bpy.types.Material:
    """Supersonic-fast multi-harmonic bowstring vibration blur fan/ribbon after limb snap (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Crossbow_String_Vib_Blur")
    streaks = domain_warped_noise(nt, obj_vec(nt, hero_root, (32.0, 1.2, 28.0)), 7.2, 0.11, 19.0, detail=5.5, rough=0.52, dist=0.72)
    op_v, gl_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    op_v.name, op_v.outputs[0].default_value = "String_Blur_Opacity", 0.0
    gl_v.name, gl_v.outputs[0].default_value = "String_Blur_Glow", 1.85
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _edge_feather(nt, 1.55),
                   map_range(nt, streaks, 0.24, 0.76, 0.16, 1.0, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", streaks, (0.56, 0.62, 0.68, 1.0), STRING_BLUR_TINT), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", streaks, CYAN_OPTICAL, WHITE_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", alpha, gl_v.outputs[0]), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.64), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.24)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_rail_friction_sparks() -> bpy.types.Material:
    """High-velocity rail & latch release molten amber-gold micro-sparks (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Crossbow_Rail_Friction_Sparks")
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 11.0, detail=4.5, rough=0.56).outputs["Fac"]
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Spark_Strength", 8.5
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", map_range(nt, turb, 0.15, 0.85, 0.45, 1.0, "SMOOTHSTEP"), val.outputs[0]), out)
    return mat


def _build_bolt_slipstream_ribbon() -> bpy.types.Material:
    """Subtle translucent Fresnel silver-cyan aerodynamic air-vortex & whip shock ribbons (max_op 0.26-0.34, ZERO smoke)."""
    mat, nt, out = new_mat("Mat_Crossbow_Bolt_Slipstream")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.4, 14.0, 14.0)), 6.0, 0.10, 18.0, detail=5.5, rough=0.50, dist=0.70)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    fres = map_range(nt, lw.outputs["Facing"], 0.14, 0.86, 0.34, 1.0, "SMOOTHSTEP")
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = "Slipstream_Opacity", 0.30
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _edge_feather(nt, 1.20), fres, clamp=True),
                   map_range(nt, wisp, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.68, 0.88, 1.0, 1.0), (0.96, 0.99, 1.0, 1.0)), em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.65
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_bolt_kinetic_surge() -> bpy.types.Material:
    """Feathered Fresnel amber-gold kinetic energy surge sleeve wrapping the bolt down the rail (f=1146)."""
    mat, nt, out = new_mat("Mat_Crossbow_Bolt_Kinetic_Surge")
    streaks = domain_warped_noise(nt, obj_vec(nt, None, (3.2, 18.0, 18.0)), 5.0, 0.14, 14.0, detail=5.0, rough=0.54, dist=0.75)
    sig = math_n(nt, "MULTIPLY", _edge_feather(nt, 1.65), map_range(nt, streaks, 0.24, 0.82, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Bolt_Surge_Strength", 0.0
    col = mix_n(nt, "RGBA", streaks, AMBER_GOLD, WHITE_GOLD)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_apple_juice_mist() -> bpy.types.Material:
    """Subtle translucent ruby-crimson apple juice mist burst around aar-paar entry/exit (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Apple_Juice_Mist")
    rad = vmath(nt, "LENGTH", obj_vec(nt, None))
    r_mask = map_range(nt, rad, 0.015, 0.095, 1.0, 0.0, "SMOOTHSTEP")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (16.0, 16.0, 16.0)), 5.2, 0.18, 14.0, detail=5.5, rough=0.62, dist=0.95)
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = "Juice_Mist_Opacity", 0.0
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", r_mask, map_range(nt, wisp, 0.34, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.58, 0.035, 0.025, 1.0), (0.94, 0.24, 0.10, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.14), (("Metallic",), 0.0), (("Transmission Weight",), 0.65), (("Specular IOR Level", "Specular"), 0.55)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_feathered_cloud(name: str, op_name: str, scale_v: VEC3, col_lo: RGBA, col_hi: RGBA, dot_pow: float, max_op: float) -> bpy.types.Material:
    """Feathered open-shell air wake ring (shadow-bypassed, zero volume)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, scale_v), 4.6, 0.16, 12.0, detail=6.0, rough=0.62, dist=0.92)
    op_v = nt.nodes.new("ShaderNodeValue")
    op_v.name, op_v.outputs[0].default_value = op_name, float(max_op)
    raw_a = math_n(nt, "MULTIPLY", _edge_feather(nt, dot_pow), map_range(nt, wisp, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_lo, col_hi), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.05), (("Sheen Weight",), 0.0)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, op_v.outputs[0], clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_impact_flash(name: str, val_name: str, default_str: float, scale_v: VEC3) -> bpy.types.Material:
    """AgX molten amber-gold kinetic shear / broadhead bullseye splinter flash (shadow-bypassed)."""
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, None, scale_v), 5.6, 0.14, 14.0, detail=5.5, rough=0.58, dist=1.05)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.44, 1.65), map_range(nt, turb, 0.20, 0.78, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, float(default_str)
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.58, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.58, 0.92, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, WHITE_GOLD, a_sock=c1)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_sear_micro_flash() -> bpy.types.Material:
    """Thin feathered transparent Fresnel micro-flash (`alpha <= 0.32`, zero hard edge, sear gap 100% visible)."""
    mat, nt, out = new_mat("Mat_Crossbow_Sear_Release_Flash")
    rad_fall = map_range(nt, vmath(nt, "LENGTH", obj_vec(nt, None)), 0.001, 0.0095, 1.0, 0.0, "SMOOTHSTEP")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 4.5, 0.18, 12.0, detail=5.0, rough=0.60, dist=0.95)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Sear_Flash_Strength", 0.0
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _edge_feather(nt, 2.60), rad_fall, clamp=True),
                   map_range(nt, turb, 0.28, 0.84, 0.15, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MINIMUM", math_n(nt, "MULTIPLY", raw_a, math_n(nt, "MULTIPLY", val.outputs[0], v1=0.30), clamp=True), v1=0.32)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.2
    nt.links.new(mix_n(nt, "RGBA", rad_fall, AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_whip_streamline() -> bpy.types.Material:
    """Ultra-delicate wispy aerodynamic slipstream ribbons (Alpha max 0.14-0.20, Emission 0.32, longitudinal+edge feather, shadow bypass)."""
    mat, nt, out = new_mat("Mat_Crossbow_String_Whip_Streamline")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    fade_u = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.0, 0.30, 0.0, 1.0, "SMOOTHSTEP"),
                    map_range(nt, sep.outputs["X"], 0.70, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    fade_v = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], 0.0, 0.36, 0.0, 1.0, "SMOOTHSTEP"),
                    map_range(nt, sep.outputs["Y"], 0.64, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wisp = map_range(nt, noise(nt, obj_vec(nt, None, (6.0, 18.0, 18.0)), 4.6, detail=4.5, rough=0.54).outputs["Fac"], 0.16, 0.84, 0.55, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fade_u, fade_v, clamp=True),
                   math_n(nt, "MULTIPLY", _edge_feather(nt, 1.90), wisp, clamp=True), clamp=True), v1=0.20, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.86, 0.93, 1.0, 1.0), 0.32
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, local-space, shadow-bypassed VFX shaders for Ep #20."""
    hero_root = pick_root(local_roots, "crossbow", "hero")
    return {
        "limb_flex_stress_glow": _build_limb_flex_stress_glow(hero_root), "bowstring_vibration_blur": _build_bowstring_vibration_blur(hero_root),
        "rail_friction_sparks": _build_rail_friction_sparks(), "bolt_slipstream_ribbon": _build_bolt_slipstream_ribbon(),
        "bolt_kinetic_surge": _build_bolt_kinetic_surge(), "apple_juice_mist": _build_apple_juice_mist(),
        "string_whip_streamline": _build_whip_streamline(), "sear_release_flash": _build_sear_micro_flash(),
        "bolt_wake_vortex_ring": _build_feathered_cloud("Mat_Crossbow_Bolt_Wake_Ring", "Wake_Ring_Opacity", (1.8, 3.6, 3.6), (0.68, 0.78, 0.88, 1.0), SLIPSTREAM_AIR, 1.80, 0.20),
        "target_impact_splinter_glow": _build_impact_flash("Mat_Crossbow_Impact_Splinter_Glow", "Impact_Flash_Strength", 15.5, (2.4, 3.0, 3.0)),
    }
