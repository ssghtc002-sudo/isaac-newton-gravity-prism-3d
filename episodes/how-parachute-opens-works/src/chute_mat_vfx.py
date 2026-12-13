"""chute_mat_vfx.py — Blender 5.3 Node Helpers & AgX High-Altitude Aerodynamic VFX Shaders (S2-26, <= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO volume shaders),
AgX-calibrated molten amber-gold `(1.0, 0.42, 0.015)` tension pulses (ZERO salmon-pink!),
and `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on all translucent/aerodynamic/cloud-veil VFX shaders.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-Calibrated High-Altitude Aerodynamic & Diegetic Palette
AIR_CYAN_SOFT: RGBA = (0.72, 0.92, 1.00, 1.0)
AIR_CYAN_BRIGHT: RGBA = (0.48, 0.86, 1.00, 1.0)
AIR_WHITE_SUN: RGBA = (0.95, 0.98, 1.00, 1.0)
SLIDER_AMBER_GOLD: RGBA = (1.00, 0.68, 0.035, 1.0)
SLIDER_GOLD_BRIGHT: RGBA = (1.00, 0.88, 0.34, 1.0)
# AgX-calibrated molten amber-gold (ZERO low-green salmon-pink under AgX - Punchy!)
SHOCK_GOLD_CORE: RGBA = (1.00, 0.42, 0.015, 1.0)
SHOCK_GOLD_HOT: RGBA = (1.00, 0.72, 0.045, 1.0)
SHOCK_CRIMSON: RGBA = SHOCK_GOLD_CORE
SHOCK_AMBER: RGBA = SHOCK_GOLD_HOT
CLOUD_SUN_TOP: RGBA = (0.98, 0.97, 0.95, 1.0)
CLOUD_SKY_BASE: RGBA = (0.64, 0.77, 0.91, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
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
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if isinstance(s, (int, float)):
            m.inputs[idx].default_value = float(s)
        elif s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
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


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, clamp
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, (int, float)) else setattr(mx.inputs[0], "default_value", float(fac))
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    elif a_val is not None:
        mx.inputs[ia].default_value = a_val
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    elif b_val is not None:
        mx.inputs[ib].default_value = b_val
    return mx.outputs[io]


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.0015, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def domain_warped_noise(nt: Any, vec_sock: Any, s1: float, amp: float, s2: float, detail: float = 6.5, rough: float = 0.60, dist: float = 0.90) -> Any:
    """2-stage organic 3D `Noise` turbulence (ZERO Voronoi geometric webs)."""
    n1 = noise(nt, vec_sock, s1, detail=4.0, rough=0.55, dist=0.45).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so VFX/glass/wisps cast zero opaque shadows."""
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1])
    nt.links.new(shader_sock, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out)


def wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def facing_core(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def facing_rim(nt: Any, blend: float = 0.34, power: float = 1.80) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)


def wave_node(nt: Any, vec_sock: Any, wtype: str, direction: str, profile: str, scale: float, dist: float, phase_nm: str) -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.wave_profile = wtype, profile
    setattr(wv, "bands_direction" if wtype == "BANDS" else "rings_direction", direction)
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(scale), float(dist)
    nt.links.new(vec_sock, wv.inputs["Vector"])
    nt.links.new(val_node(nt, phase_nm, 0.0), wv.inputs["Phase Offset"])
    return wv.outputs["Fac"]


def _build_slipstream_ribbon(root: Any) -> bpy.types.Material:
    """Ultra-subtle wispy aerodynamic slipstream mist during freefall (alpha <= 0.065, ZERO plastic lines)."""
    mat, nt, out = new_mat("Mat_Chute_SlipstreamRibbon")
    o_vec = obj_vec(nt, root, (2.2, 2.2, 0.35))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.16, 7.5, detail=5.5, rough=0.62, dist=0.90)
    sweep = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SIN", 1.15, 0.95, "Slipstream_Phase"), 0.42, 0.96, 0.0, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", sweep, math_n(nt, "MULTIPLY", facing_core(nt, 0.56, 2.60), map_range(nt, turb, 0.42, 0.88, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", sig, AIR_CYAN_SOFT, AIR_WHITE_SUN), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", sig, val_node(nt, "Slipstream_Strength", 0.38)), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, sig, 0.08, 0.85, 0.0, 0.065, "SMOOTHSTEP"), val_node(nt, "Slipstream_Opacity", 1.0), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_pilot_open_mesh(root: Any) -> bpy.types.Material:
    """True perforated dark open-mesh lower skirt on the 8-gore spring pilot chute (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_PilotChute_OpenMesh")
    vec = obj_vec(nt, root, (42.0, 42.0, 42.0))
    wx, wy = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type, wx.bands_direction, wx.wave_profile = "BANDS", "X", "SIN"
    wy.wave_type, wy.bands_direction, wy.wave_profile = "BANDS", "Y", "SIN"
    wx.inputs["Scale"].default_value = wy.inputs["Scale"].default_value = 3.2
    nt.links.new(vec, wx.inputs["Vector"])
    nt.links.new(vec, wy.inputs["Vector"])
    grid = math_n(nt, "MAXIMUM", map_range(nt, wx.outputs["Fac"], 0.62, 0.84, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, wy.outputs["Fac"], 0.62, 0.84, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = map_range(nt, grid, 0.0, 1.0, 0.14, 0.92, "LINEAR")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.045, 0.052, 0.062, 1.0)), (("Roughness",), 0.78), (("Specular IOR Level", "Specular"), 0.18), (("Sheen Weight",), 0.20)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_slider_drag_glow(root: Any) -> bpy.types.Material:
    """Aerodynamic slider-drag braking glow & upward airflow shear beneath cloth slider & 4 grommets."""
    mat, nt, out = new_mat("Mat_Chute_SliderDragGlow")
    o_vec = obj_vec(nt, root, (1.8, 1.8, 1.2))
    turb = domain_warped_noise(nt, o_vec, 3.0, 0.15, 10.5, detail=6.0, rough=0.62, dist=1.05)
    shear = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SAW", 4.6, 2.4, "Slider_Drag_Phase"), 0.26, 0.94, 0.22, 1.0, "SMOOTHSTEP")
    rim = math_n(nt, "ADD", math_n(nt, "MULTIPLY", facing_rim(nt, 0.36, 1.55), v1=0.62), math_n(nt, "MULTIPLY", facing_core(nt, 0.48, 1.40), v1=0.45), clamp=True)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", shear, rim, clamp=True), map_range(nt, turb, 0.28, 0.82, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.32, 0.82, 0.0, 1.0, "SMOOTHSTEP"), AIR_CYAN_BRIGHT, SLIDER_AMBER_GOLD)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Slider_Drag_Strength", 0.0)), out)
    return mat


def _build_slider_highlight_pulse(root: Any) -> bpy.types.Material:
    """Diegetic Beat 2B golden Fresnel highlight pulse around the cloth slider & brass corner grommets."""
    mat, nt, out = new_mat("Mat_Chute_SliderHighlightPulse")
    turb = domain_warped_noise(nt, obj_vec(nt, root, (4.0, 4.0, 4.0)), 3.2, 0.10, 9.5, detail=5.0, rough=0.54, dist=0.60)
    rim = math_n(nt, "MULTIPLY", facing_rim(nt, 0.32, 1.85), map_range(nt, turb, 0.20, 0.85, 0.65, 1.0, "SMOOTHSTEP"), clamp=True)
    wire_additive_emission(nt, mix_n(nt, "RGBA", rim, SLIDER_AMBER_GOLD, SLIDER_GOLD_BRIGHT), math_n(nt, "MULTIPLY", rim, val_node(nt, "Slider_Pulse_Strength", 0.0)), out)
    return mat


def _build_twenty_g_stress_pulse(root: Any) -> bpy.types.Material:
    """Beat 2A smooth continuous AgX molten amber-gold `(1.0, 0.42, 0.015)->(1.0, 0.72, 0.04)` tension sleeve (ZERO dashes!)."""
    mat, nt, out = new_mat("Mat_Chute_TwentyGStressPulse")
    o_vec = obj_vec(nt, root, (1.8, 1.8, 0.55))
    turb = domain_warped_noise(nt, o_vec, 1.8, 0.06, 5.2, detail=4.5, rough=0.52, dist=0.40)
    # Gentle continuous longitudinal heat-wave flow (floor=0.68 -> NEVER dashed or ladder-rung!)
    flow = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SIN", 0.72, 0.22, "Shock_Phase"), 0.0, 1.0, 0.68, 1.0, "SMOOTHSTEP")
    core = math_n(nt, "ADD", v0=0.56, s1=math_n(nt, "MULTIPLY", facing_core(nt, 0.46, 1.25), v1=0.44), clamp=True)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", flow, core, clamp=True), map_range(nt, turb, 0.15, 0.88, 0.78, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.52, 0.96, 0.0, 1.0, "SMOOTHSTEP"), SHOCK_GOLD_CORE, SHOCK_GOLD_HOT)
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Shock_Strength", 12.0)), out)
    return mat


def _build_prop_blur_disc() -> bpy.types.Material:
    """Semi-transparent radial motion-blurred spinning aviation propeller disc (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Plane_PropBlurDisc")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    rad = math_n(nt, "SQRT", math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    inner = map_range(nt, rad, 0.08, 0.20, 0.0, 1.0, "SMOOTHSTEP")
    outer = map_range(nt, rad, 0.78, 0.96, 1.0, 0.0, "SMOOTHSTEP")
    tip_band = math_n(nt, "MULTIPLY", map_range(nt, rad, 0.80, 0.85, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, rad, 0.90, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    streaks = map_range(nt, noise(nt, tc.outputs["Object"], 22.0, detail=4.0, rough=0.55).outputs["Fac"], 0.25, 0.78, 0.65, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", inner, outer, clamp=True), math_n(nt, "MULTIPLY", streaks, v1=0.42), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", tip_band, (0.14, 0.15, 0.17, 1.0), (0.92, 0.72, 0.06, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.35), (("Roughness",), 0.38), (("Specular IOR Level", "Specular"), 0.45)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_cumulus_cloud_sunlit(root: Any) -> bpy.types.Material:
    """Rich 3D volumetric-feel sunlit cumulus clouds with warm tops, cool undersides & soft feathered edges."""
    mat, nt, bsdf, out = new_mat("Mat_Chute_CumulusCloudSunlit", principled=True)
    billow = domain_warped_noise(nt, obj_vec(nt, root, (0.028, 0.028, 0.048)), 1.9, 0.28, 5.8, detail=7.0, rough=0.65, dist=0.90)
    geom, sep_n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, sep_n.outputs["Z"], -0.30, 0.55, 0.0, 1.0, "SMOOTHSTEP"), (0.54, 0.66, 0.84, 1.0), (0.99, 0.985, 0.96, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.95), (("Specular IOR Level", "Specular"), 0.02), (("Subsurface Weight",), 0.42), (("Subsurface Scale",), 0.65)))
    add_bump(nt, billow, bsdf, strength=0.30, distance=0.45)
    edge_a = map_range(nt, math_n(nt, "MULTIPLY", facing_core(nt, 0.52, 2.2), map_range(nt, billow, 0.18, 0.76, 0.25, 1.0, "SMOOTHSTEP"), clamp=True), 0.04, 0.82, 0.0, 0.82, "SMOOTHSTEP")
    mix_transparent(nt, edge_a, bsdf.outputs["BSDF"], out)
    return mat


def _build_brand_stencil_materials(root: Any) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Flush dark charcoal Cordura woven patch (`AIRBORNE // GOYAL S MO`, crisp white text, Emission=0.0)."""
    mat_t, nt_t, bsdf_t, _ = new_mat("Mat_Chute_BrandStencil_Text", principled=True)
    wv_t = noise(nt_t, obj_vec(nt_t, root, (55.0, 55.0, 55.0)), 28.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt_t.links.new(mix_n(nt_t, "RGBA", map_range(nt_t, wv_t, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.94, 0.95, 0.93, 1.0), (0.99, 0.99, 0.98, 1.0)), bsdf_t.inputs["Base Color"])
    set_bsdf(bsdf_t, ((("Metallic",), 0.0), (("Roughness",), 0.64), (("Specular IOR Level", "Specular"), 0.26), (("Sheen Weight",), 0.30), (("Emission Strength",), 0.0)))
    add_bump(nt_t, wv_t, bsdf_t, strength=0.10, distance=0.0004)

    mat_b, nt_b, bsdf_b, _ = new_mat("Mat_Chute_BrandPatch_Backing", principled=True)
    wv_b = noise(nt_b, obj_vec(nt_b, root, (48.0, 48.0, 48.0)), 32.0, detail=6.5, rough=0.72).outputs["Fac"]
    nt_b.links.new(mix_n(nt_b, "RGBA", map_range(nt_b, wv_b, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.012, 0.014, 0.018, 1.0), (0.024, 0.028, 0.036, 1.0)), bsdf_b.inputs["Base Color"])
    set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.32), (("Emission Strength",), 0.0)))
    add_bump(nt_b, wv_b, bsdf_b, strength=0.18, distance=0.0006)

    mat_r, nt_r, bsdf_r, _ = new_mat("Mat_Chute_BrandPatch_Border", principled=True)
    set_bsdf(bsdf_r, ((("Base Color",), (0.036, 0.040, 0.048, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.82), (("Sheen Weight",), 0.34), (("Emission Strength",), 0.0)))
    return mat_t, mat_b, mat_r


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed aerodynamic VFX + brand stencil shaders."""
    chute_r = pick_root(local_roots, "canopy", "chute", "hero", "vfx")
    slider_r = pick_root(local_roots, "slider", "canopy", "hero", "vfx")
    env_r = pick_root(local_roots, "env", "clouds", "hero")
    brand_text, brand_back, brand_border = _build_brand_stencil_materials(pick_root(local_roots, "pack", "canopy", "hero"))
    return {
        "slipstream_ribbon": _build_slipstream_ribbon(chute_r),
        "pilot_chute_open_mesh": _build_pilot_open_mesh(chute_r),
        "slider_drag_glow": _build_slider_drag_glow(slider_r),
        "slider_highlight_pulse": _build_slider_highlight_pulse(slider_r),
        "twenty_g_stress_pulse": _build_twenty_g_stress_pulse(slider_r),
        "aircraft_prop_blur": _build_prop_blur_disc(),
        "cumulus_cloud_sunlit": _build_cumulus_cloud_sunlit(env_r),
        "stencil_brand_patch": brand_text,
        "stencil_patch_backing": brand_back,
        "stencil_patch_border": brand_border,
    }
