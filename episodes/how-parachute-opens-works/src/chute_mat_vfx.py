"""chute_mat_vfx.py — Blender 5.3 Node Helpers & AgX High-Altitude Aerodynamic VFX Shaders (S2-26 V2.3, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AIR_CYAN_SOFT: RGBA = (0.72, 0.93, 1.00, 1.0)
AIR_CYAN_BRIGHT: RGBA = (0.44, 0.86, 1.00, 1.0)
AIR_WHITE_SUN: RGBA = (0.96, 0.99, 1.00, 1.0)
SLIDER_AMBER_GOLD: RGBA = (1.00, 0.62, 0.028, 1.0)
SLIDER_GOLD_BRIGHT: RGBA = (1.00, 0.86, 0.30, 1.0)
SHOCK_GOLD_CORE: RGBA = (1.00, 0.22, 0.012, 1.0)
SHOCK_GOLD_HOT: RGBA = (1.00, 0.52, 0.028, 1.0)
SHOCK_CRIMSON: RGBA = SHOCK_GOLD_CORE
SHOCK_AMBER: RGBA = SHOCK_GOLD_HOT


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
    n1 = noise(nt, vec_sock, s1, detail=4.0, rough=0.55, dist=0.45).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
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
    """Ultra-soft feathered peripheral slipstream wisps (opacity <= 0.16, ZERO rigid white needles in 0096/0366!)."""
    mat, nt, out = new_mat("Mat_Chute_SlipstreamRibbon")
    o_vec = obj_vec(nt, root, (2.4, 2.4, 0.42))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.14, 7.2, detail=5.0, rough=0.62, dist=0.85)
    sweep = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SIN", 1.15, 0.90, "Slipstream_Phase"), 0.50, 0.96, 0.0, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", sweep, math_n(nt, "MULTIPLY", facing_core(nt, 0.56, 2.8), map_range(nt, turb, 0.44, 0.90, 0.08, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    str_s = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", sig, val_node(nt, "Slipstream_Strength", 0.12)), val_node(nt, "Slipstream_Opacity", 1.0))
    wire_additive_emission(nt, mix_n(nt, "RGBA", sig, AIR_CYAN_SOFT, AIR_WHITE_SUN), str_s, out)
    return mat


def _build_airflow_streamline(root: Any) -> bpy.types.Material:
    """Feathered low-opacity aerodynamic streamlines (gossamer vapor around pilot chute, zero hard white arcs)."""
    mat, nt, out = new_mat("Mat_Chute_AirflowStreamline")
    o_vec = obj_vec(nt, root, (2.4, 2.4, 0.85))
    sweep = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SIN", 1.8, 0.50, "Airflow_Phase"), 0.36, 0.94, 0.12, 1.0, "SMOOTHSTEP")
    core = math_n(nt, "MULTIPLY", facing_core(nt, 0.54, 2.4), sweep, clamp=True)
    str_s = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, val_node(nt, "Airflow_Strength", 0.14)), val_node(nt, "Airflow_Opacity", 1.0))
    wire_additive_emission(nt, mix_n(nt, "RGBA", core, AIR_CYAN_SOFT, AIR_WHITE_SUN), str_s, out)
    return mat


def _build_grommet_friction_glow(root: Any) -> bpy.types.Material:
    """Sleek cool-cyan/gold aerodynamic slider-glide halo hugging the 4 grommets during Beat 3 descent (shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Chute_GrommetFrictionGlow")
    o_vec = obj_vec(nt, root, (4.0, 4.0, 4.0))
    wave = map_range(nt, wave_node(nt, o_vec, "BANDS", "Z", "SIN", 3.4, 0.35, "Slider_Flow_Phase"), 0.15, 0.92, 0.42, 1.0, "SMOOTHSTEP")
    rim = math_n(nt, "MULTIPLY", facing_rim(nt, 0.36, 1.55), wave, clamp=True)
    col = mix_n(nt, "RGBA", rim, (1.00, 0.78, 0.16, 1.0), (0.06, 0.84, 1.00, 1.0))
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", rim, val_node(nt, "Grommet_Friction_Strength", 0.0)), out)
    return mat


def _build_pilot_open_mesh() -> bpy.types.Material:
    """High-contrast woven dark diamond-mesh lower skirt on pilot chute (true UV open holes, alpha=0.0!)."""
    mat, nt, out = new_mat("Mat_PilotChute_OpenMesh")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_a, mp_b = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeMapping")
    mp_a.inputs["Rotation"].default_value, mp_b.inputs["Rotation"].default_value = (0.0, 0.0, 0.7854), (0.0, 0.0, -0.7854)
    mp_a.inputs["Scale"].default_value = mp_b.inputs["Scale"].default_value = (26.0, 14.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp_a.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], mp_b.inputs["Vector"])
    wa, wb = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave")
    wa.wave_type = wb.wave_type = "BANDS"
    wa.bands_direction = wb.bands_direction = "X"
    wa.wave_profile = wb.wave_profile = "SIN"
    wa.inputs["Scale"].default_value = wb.inputs["Scale"].default_value = 1.0
    nt.links.new(mp_a.outputs["Vector"], wa.inputs["Vector"])
    nt.links.new(mp_b.outputs["Vector"], wb.inputs["Vector"])
    net = math_n(nt, "MAXIMUM", map_range(nt, wa.outputs["Fac"], 0.72, 0.88, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, wb.outputs["Fac"], 0.72, 0.88, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.020, 0.024, 0.030, 1.0)), (("Roughness",), 0.72), (("Specular IOR Level", "Specular"), 0.24), (("Sheen Weight",), 0.22)))
    add_bump(nt, net, bsdf, strength=0.40, distance=0.0012)
    mix_transparent(nt, map_range(nt, net, 0.0, 1.0, 0.0, 0.98, "LINEAR"), bsdf.outputs["BSDF"], out)
    return mat


def _build_twenty_g_stress_pulse(root: Any) -> bpy.types.Material:
    """AgX crimson-amber kinetic shockwave ring shader radiating from skydiver harness in Beat 2A (feathered, shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_Chute_TwentyGStressPulse")
    o_vec = obj_vec(nt, root, (2.2, 2.2, 2.2))
    ring_w = map_range(nt, wave_node(nt, o_vec, "RINGS", "Z", "SIN", 2.4, 1.1, "Shock_Phase"), 0.22, 0.94, 0.35, 1.0, "SMOOTHSTEP")
    turb = map_range(nt, noise(nt, o_vec, 6.5, detail=4.5, rough=0.60).outputs["Fac"], 0.24, 0.82, 0.45, 1.0, "SMOOTHSTEP")
    feath = math_n(nt, "MULTIPLY", math_n(nt, "ADD", facing_rim(nt, 0.34, 1.65), math_n(nt, "MULTIPLY", facing_core(nt, 0.46, 2.0), v1=0.45), clamp=True), math_n(nt, "MULTIPLY", ring_w, turb, clamp=True), clamp=True)
    col = mix_n(nt, "RGBA", feath, (1.00, 0.05, 0.006, 1.0), (1.00, 0.44, 0.018, 1.0))
    wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", feath, val_node(nt, "Shock_Strength", 0.0)), out)
    return mat


def _build_prop_blur_disc() -> bpy.types.Material:
    """Crisp spinning Cessna 172 motion-blurred propeller disc with visible concentric streaks & yellow safety tips."""
    mat, nt, out = new_mat("Mat_Plane_PropBlurDisc")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    rad = math_n(nt, "SQRT", math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    inner = map_range(nt, rad, 0.08, 0.18, 0.0, 1.0, "SMOOTHSTEP")
    outer = map_range(nt, rad, 0.80, 0.96, 1.0, 0.0, "SMOOTHSTEP")
    tip_band = math_n(nt, "MULTIPLY", map_range(nt, rad, 0.81, 0.85, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, rad, 0.91, 0.95, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    rw = nt.nodes.new("ShaderNodeTexWave")
    rw.wave_type, rw.rings_direction, rw.inputs["Scale"].default_value = "RINGS", "Y", 14.0
    nt.links.new(tc.outputs["Object"], rw.inputs["Vector"])
    streaks = map_range(nt, rw.outputs["Fac"], 0.15, 0.85, 0.62, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", inner, outer, clamp=True), math_n(nt, "MULTIPLY", streaks, v1=0.58), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", tip_band, (0.10, 0.11, 0.13, 1.0), (0.98, 0.78, 0.04, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.42), (("Roughness",), 0.30), (("Specular IOR Level", "Specular"), 0.55)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_cumulus_cloud_sunlit(root: Any) -> bpy.types.Material:
    """Volumetric-shaded 3D high-altitude cumulus puffs (bright sunlit tops, crisp cerulean undersides, feathered edges)."""
    mat, nt, bsdf, out = new_mat("Mat_Chute_CumulusCloudSunlit", principled=True)
    billow = domain_warped_noise(nt, obj_vec(nt, root, (0.018, 0.018, 0.026)), 1.5, 0.32, 4.8, detail=7.0, rough=0.64, dist=0.85)
    geom, sep_n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sun_lit = map_range(nt, sep_n.outputs["Z"], -0.35, 0.45, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", sun_lit, (0.48, 0.65, 0.88, 1.0), (1.00, 0.995, 0.975, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Metallic",), 0.0), (("Roughness",), 0.92), (("Specular IOR Level", "Specular"), 0.02), (("Subsurface Weight",), 0.62), (("Subsurface Scale",), 0.85)))
    add_bump(nt, billow, bsdf, strength=0.34, distance=0.65)
    edge_a = map_range(nt, math_n(nt, "MULTIPLY", facing_core(nt, 0.46, 1.9), map_range(nt, billow, 0.22, 0.76, 0.15, 1.0, "SMOOTHSTEP"), clamp=True), 0.05, 0.85, 0.0, 0.84, "SMOOTHSTEP")
    mix_transparent(nt, edge_a, bsdf.outputs["BSDF"], out)
    return mat


def _build_brand_stencil_materials(root: Any) -> tuple[bpy.types.Material, bpy.types.Material, bpy.types.Material, bpy.types.Material]:
    """Matte woven & screen-printed physical `GOYAL S MO` fabric shaders (light ink on dark, dark ink on golden slider, Emission=0)."""
    mat_t, nt_t, bsdf_t, _ = new_mat("Mat_Chute_BrandStencil_Text", principled=True)
    wv_t = noise(nt_t, obj_vec(nt_t, root, (55.0, 55.0, 55.0)), 28.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt_t.links.new(mix_n(nt_t, "RGBA", map_range(nt_t, wv_t, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.86, 0.87, 0.85, 1.0), (0.94, 0.95, 0.93, 1.0)), bsdf_t.inputs["Base Color"])
    set_bsdf(bsdf_t, ((("Metallic",), 0.0), (("Roughness",), 0.78), (("Specular IOR Level", "Specular"), 0.16), (("Sheen Weight",), 0.34), (("Emission Strength",), 0.0)))
    add_bump(nt_t, wv_t, bsdf_t, strength=0.14, distance=0.0004)

    mat_d, nt_d, bsdf_d, _ = new_mat("Mat_Chute_BrandStencil_DarkInk", principled=True)
    wv_d = noise(nt_d, obj_vec(nt_d, root, (60.0, 60.0, 60.0)), 32.0, detail=6.0, rough=0.68).outputs["Fac"]
    nt_d.links.new(mix_n(nt_d, "RGBA", map_range(nt_d, wv_d, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.018, 0.022, 0.028, 1.0), (0.036, 0.042, 0.052, 1.0)), bsdf_d.inputs["Base Color"])
    set_bsdf(bsdf_d, ((("Metallic",), 0.0), (("Roughness",), 0.84), (("Specular IOR Level", "Specular"), 0.12), (("Sheen Weight",), 0.30), (("Emission Strength",), 0.0)))
    add_bump(nt_d, wv_d, bsdf_d, strength=0.14, distance=0.0004)

    mat_b, nt_b, bsdf_b, _ = new_mat("Mat_Chute_BrandPatch_Backing", principled=True)
    wv_b = noise(nt_b, obj_vec(nt_b, root, (48.0, 48.0, 48.0)), 32.0, detail=6.5, rough=0.72).outputs["Fac"]
    nt_b.links.new(mix_n(nt_b, "RGBA", map_range(nt_b, wv_b, 0.20, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.018, 0.024, 1.0), (0.026, 0.032, 0.042, 1.0)), bsdf_b.inputs["Base Color"])
    set_bsdf(bsdf_b, ((("Metallic",), 0.0), (("Roughness",), 0.88), (("Specular IOR Level", "Specular"), 0.14), (("Sheen Weight",), 0.34), (("Emission Strength",), 0.0)))
    add_bump(nt_b, wv_b, bsdf_b, strength=0.18, distance=0.0006)

    mat_r, nt_r, bsdf_r, _ = new_mat("Mat_Chute_BrandPatch_Border", principled=True)
    set_bsdf(bsdf_r, ((("Base Color",), (0.86, 0.20, 0.018, 1.0)), (("Metallic",), 0.0), (("Roughness",), 0.78), (("Sheen Weight",), 0.34), (("Emission Strength",), 0.0)))
    return mat_t, mat_d, mat_b, mat_r


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    chute_r = pick_root(local_roots, "canopy", "chute", "hero", "vfx")
    slider_r = pick_root(local_roots, "slider", "canopy", "hero", "vfx")
    env_r = pick_root(local_roots, "env", "clouds", "hero")
    brand_text, brand_dark, brand_back, brand_border = _build_brand_stencil_materials(pick_root(local_roots, "pack", "canopy", "hero"))
    return {
        "slipstream_ribbon": _build_slipstream_ribbon(chute_r),
        "airflow_streamline": _build_airflow_streamline(slider_r),
        "grommet_friction_glow": _build_grommet_friction_glow(slider_r),
        "pilot_chute_open_mesh": _build_pilot_open_mesh(),
        "twenty_g_stress_pulse": _build_twenty_g_stress_pulse(None),
        "aircraft_prop_blur": _build_prop_blur_disc(),
        "cumulus_cloud_sunlit": _build_cumulus_cloud_sunlit(env_r),
        "stencil_brand_patch": brand_text,
        "stencil_brand_dark": brand_dark,
        "stencil_patch_backing": brand_back,
        "stencil_patch_border": brand_border,
    }
