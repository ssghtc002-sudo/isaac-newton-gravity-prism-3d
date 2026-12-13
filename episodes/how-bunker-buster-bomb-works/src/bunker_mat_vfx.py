"""bunker_mat_vfx.py — Blender 5.3 Node Helpers & Structured Cycles Principled Volume AgX VFX Shaders (<= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

CRIMSON_DEEP: RGBA = (0.85, 0.08, 0.004, 1.0)
AMBER_MID: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_PEAK: RGBA = (1.0, 0.68, 0.035, 1.0)
SOOT_CHARCOAL: RGBA = (0.048, 0.042, 0.036, 1.0)
SOOT_DEEP: RGBA = (0.028, 0.024, 0.021, 1.0)
SPARK_DEEP: RGBA = (1.0, 0.28, 0.006, 1.0)
SPARK_HOT: RGBA = (1.0, 0.66, 0.032, 1.0)
TELEMETRY_GREEN: RGBA = (0.04, 0.96, 0.32, 1.0)
TELEMETRY_AMBER: RGBA = (1.0, 0.46, 0.02, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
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
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"]); return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", node_name: str = "") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    if node_name: mr.name, mr.label = node_name, node_name
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue"); vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.45) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _dot_ni_edge(nt: Any, power: float = 2.1) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "POWER", dot_ni, v1=float(power), clamp=True)


def _facing_rim(nt: Any, blend: float, power: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=float(power), clamp=True)


def _mix_transparent(nt: Any, fac_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader_sock, mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)


def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _cauliflower_fbm(nt: Any, o_vec: Any, scale_lo: float = 1.45, scale_hi: float = 4.6) -> Any:
    """Cohesive 3D multi-octave domain-warped fBM billowing cauliflower turbulence (ZERO Voronoi ball-pit spheres!)."""
    w_lo = domain_warped_noise(nt, o_vec, scale_lo, 0.34, scale_lo * 1.95, detail=7.5, rough=0.66, dist=1.35)
    n_hi = noise(nt, o_vec, scale_hi, detail=7.0, rough=0.70, dist=0.52).outputs["Fac"]
    return math_n(nt, "ADD", math_n(nt, "MULTIPLY", w_lo, v1=0.64), math_n(nt, "MULTIPLY", n_hi, v1=0.36), clamp=True)


def _build_cauliflower_fire_mat(
    name: str, root: Any, *, iso_scale: float, soot_cut: float, em_hi: float,
    val_nm: str, edge_pow: float = 2.2, scale_lo: float = 1.45,
) -> bpy.types.Material:
    """Multi-shell feathered AgX molten amber-gold/crimson fire + thick dark charcoal soot (`em_hi 7-11`, ZERO peach washout!)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, root, (iso_scale, iso_scale, iso_scale))
    turb = _cauliflower_fbm(nt, o_vec, scale_lo=scale_lo, scale_hi=scale_lo * 3.1)
    edge = _dot_ni_edge(nt, edge_pow)
    # Confine incandescent molten tongues to interior billow cores while thick dark charcoal soot frames outer folds
    heat_sig = math_n(nt, "MULTIPLY", turb, map_range(nt, edge, 0.12, 0.90, 0.28, 1.06, "SMOOTHSTEP"), clamp=True)
    fire_mask = map_range(nt, heat_sig, soot_cut, soot_cut + 0.20, 0.0, 1.0, "SMOOTHSTEP", node_name="Fire_Soot_Cut")
    hot_mask = map_range(nt, heat_sig, soot_cut + 0.16, min(0.95, soot_cut + 0.38), 0.0, 1.0, "SMOOTHSTEP")
    inten = val_node(nt, val_nm, 1.0)
    gate = map_range(nt, inten, 0.0, 0.15, 0.0, 1.0, "SMOOTHSTEP")

    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.20, 0.80, 0.0, 1.0), (0.018, 0.016, 0.014, 1.0), (0.044, 0.038, 0.032, 1.0)), soot.inputs["Base Color"])
    set_bsdf(soot, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    add_bump(nt, turb, soot, 0.86, 0.060)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", hot_mask, AMBER_MID, AMBER_PEAK, a_sock=mix_n(nt, "RGBA", fire_mask, (0.76, 0.05, 0.002, 1.0), AMBER_MID)), em.inputs["Color"])
    em_curve = math_n(nt, "ADD", math_n(nt, "MULTIPLY", fire_mask, v1=0.45), math_n(nt, "MULTIPLY", hot_mask, v1=0.55), clamp=True)
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", em_curve, v1=float(em_hi)), inten), em.inputs["Strength"])

    mx_fs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_mask, mx_fs.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], mx_fs.inputs[1])
    nt.links.new(em.outputs["Emission"], mx_fs.inputs[2])

    cloud_a = math_n(nt, "MULTIPLY", edge, map_range(nt, turb, 0.18, 0.70, 0.0, 0.98, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MULTIPLY", cloud_a, gate, clamp=True)
    _mix_transparent(nt, alpha, mx_fs.outputs["Shader"], out)
    return mat


def _build_cauliflower_smoke_mat(
    name: str, root: Any, base_rgba: RGBA, *, iso_scale: float, max_alpha: float,
    val_nm: str, default_op: float, warm_under: float = 0.0, edge_pow: float = 2.2,
    scale_lo: float = 1.4, soft_dust: bool = False,
) -> bpy.types.Material:
    """Multi-shell feathered organic billowing dark charcoal smoke/dust (`abs(dot(N,I))^2.2 * warped_noise`, ZERO peach washout!)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, root, (iso_scale, iso_scale, iso_scale))
    turb = noise(nt, o_vec, 1.5, detail=5.0, rough=0.58, dist=0.35).outputs["Fac"] if soft_dust else _cauliflower_fbm(nt, o_vec, scale_lo=scale_lo, scale_hi=scale_lo * 2.9)
    edge = _dot_ni_edge(nt, edge_pow)
    op = val_node(nt, val_nm, default_op)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    dark_c = (base_rgba[0] * 0.42, base_rgba[1] * 0.42, base_rgba[2] * 0.42, 1.0)
    lite_c = (min(1.0, base_rgba[0] * 1.18), min(1.0, base_rgba[1] * 1.16), min(1.0, base_rgba[2] * 1.14), 1.0)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0), dark_c, lite_c), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    if not soft_dust:
        add_bump(nt, turb, bsdf, 0.80, 0.055)
    if warm_under > 1e-4:
        geom, sep = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
        under_m = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], -0.90, 0.15, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        bsdf.inputs["Emission Color"].default_value = AMBER_MID
        nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", under_m, v1=float(warm_under)), op), bsdf.inputs["Emission Strength"])

    dens_m = map_range(nt, turb, 0.20 if not soft_dust else 0.22, 0.70, 0.0, float(max_alpha), "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge, dens_m, clamp=True), op, clamp=True)
    _mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_roof_scorch_decal(scorch_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, out = new_mat("Mat_Bunker_Roof_Scorch", principled=True)
    o_vec = obj_vec(nt, scorch_root, (1.0, 1.0, 1.0))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.18, 7.6, detail=6.5, rough=0.68, dist=1.25)
    rad = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, vmath(nt, "LENGTH", o_vec), 0.85, 3.20, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rad, map_range(nt, turb, 0.18, 0.70, 0.42, 0.98, "SMOOTHSTEP"), clamp=True), val_node(nt, "Scorch_Opacity", 0.96), clamp=True)
    embers = map_range(nt, noise(nt, o_vec, 18.0, detail=5.0, rough=0.70).outputs["Fac"], 0.70, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), (0.008, 0.007, 0.006, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.02), (("Emission Color",), AMBER_MID)))
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", embers, rad, clamp=True), val_node(nt, "Scorch_Heat", 0.45)), bsdf.inputs["Emission Strength"])
    _mix_transparent(nt, soot_a, bsdf.outputs["BSDF"], out)
    return mat


def _build_rebar_shear_sparks(vfx_root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Bunker_Rebar_Sparks")
    n = noise(nt, obj_vec(nt, vfx_root, (10.0, 10.0, 26.0)), 34.0, detail=4.5, rough=0.58).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.24, 0.84, 0.0, 1.0, "SMOOTHSTEP"), SPARK_DEEP, SPARK_HOT), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.20, 0.85, 0.75, 1.25), val_node(nt, "Spark_Strength", 16.0)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_htvsf_sonar_ring(name: str, *, amber_default: float = 0.0, default_str: float = 2.4) -> bpy.types.Material:
    """Refined crisp holographic telemetry pulse ring with subtle Fresnel + narrow radial falloff."""
    mat, nt, out = new_mat(name)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    dist_c = math_n(nt, "ABSOLUTE", math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", sep.outputs["Y"], v1=2.0), v1=1.0), clamp=True)
    bell = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=dist_c, clamp=True), v1=4.8, clamp=True)
    fres = map_range(nt, _dot_ni_edge(nt, 1.15), 0.15, 0.95, 0.38, 1.0, "SMOOTHSTEP")
    wisp = map_range(nt, noise(nt, tc.outputs["UV"], 8.5, detail=3.5, rough=0.48).outputs["Fac"], 0.20, 0.82, 0.58, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", val_node(nt, "Pulse_Amber_Mix", amber_default), TELEMETRY_GREEN, TELEMETRY_AMBER), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", bell, fres, clamp=True), val_node(nt, "Pulse_Strength", default_str)), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", bell, wisp, clamp=True), fres, clamp=True), v1=0.28, clamp=True)
    _mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_htvsf_core_pulse() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_HTVSF_Core_Pulse")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    rad = map_range(nt, vmath(nt, "LENGTH", vmath(nt, "SUBTRACT", tc.outputs["UV"], vec1=(0.5, 0.5, 0.0))), 0.0, 0.45, 1.0, 0.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", val_node(nt, "Core_Amber_Mix", 0.0), TELEMETRY_GREEN, TELEMETRY_AMBER)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", math_n(nt, "POWER", rad, v1=3.2, clamp=True), val_node(nt, "Core_Pulse_Strength", 0.0)), out)
    return mat


def _build_htvsf_copper_traces() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_HTVSF_Copper_Traces", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.86, 0.52, 0.18, 1.0)), (("Metallic",), 0.96), (("Roughness",), 0.20)))
    nt.links.new(mix_n(nt, "RGBA", val_node(nt, "Trace_Amber_Mix", 0.0), TELEMETRY_GREEN, TELEMETRY_AMBER), bsdf.inputs["Emission Color"])
    nt.links.new(val_node(nt, "Trace_Strength", 0.45), bsdf.inputs["Emission Strength"])
    return mat


def _build_fresnel_pressure_wave(name: str, root: Any, col_a: RGBA, col_b: RGBA, *, op_nm: str, op_def: float, str_nm: str, str_def: float, max_alpha: float = 0.16) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, root, (1.1, 1.1, 1.1)), 2.2, 0.10, 6.2, detail=4.5, rough=0.56, dist=0.65)
    sig = math_n(nt, "MULTIPLY", _facing_rim(nt, 0.32, 2.55), map_range(nt, turb, 0.24, 0.78, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MINIMUM", math_n(nt, "MULTIPLY", sig, val_node(nt, op_nm, op_def), clamp=True), v1=float(max_alpha), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", sig, col_a, col_b), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", sig, val_node(nt, str_nm, str_def)), em.inputs["Strength"])
    _mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_mach_wisp_mat(gbu_root: Any) -> bpy.types.Material:
    """High-altitude supersonic slipstream vapor ribbons & Mach grazing streaks (`alpha <= 0.14`, ZERO plastic cone)."""
    mat, nt, out = new_mat("Mat_GBU28_Mach_Wisps")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    z_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], 0.02, 0.20, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Y"], 0.62, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    streaks = map_range(nt, noise(nt, obj_vec(nt, gbu_root, (18.0, 18.0, 0.85)), 3.2, detail=5.5, rough=0.56).outputs["Fac"], 0.30, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    rim = map_range(nt, _facing_rim(nt, 0.38, 1.45), 0.08, 0.88, 0.42, 1.0, "SMOOTHSTEP")
    sig = math_n(nt, "MULTIPLY", z_fade, math_n(nt, "MULTIPLY", rim, streaks, clamp=True), clamp=True)
    alpha = math_n(nt, "MINIMUM", math_n(nt, "MULTIPLY", sig, val_node(nt, "Mach_Opacity", 0.13), clamp=True), v1=0.14, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.92, 0.96, 1.0, 1.0), 2.4
    _mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_molten_friction_trail(gbu_root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Bunker_Molten_Friction_Trail")
    turb = domain_warped_noise(nt, obj_vec(nt, gbu_root, (14.0, 14.0, 2.2)), 4.2, 0.09, 14.5, detail=5.5, rough=0.62, dist=0.95)
    sig = math_n(nt, "MULTIPLY", _dot_ni_edge(nt, 1.6), map_range(nt, turb, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.28, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_MID, AMBER_PEAK)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Trail_Strength", 11.0)), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    vfx_root, vault_root = pick_root(local_roots, "vfx", "hero", "env"), pick_root(local_roots, "vault", "vfx", "env")
    scorch_root, gbu_root = pick_root(local_roots, "roof", "env", "vfx"), pick_root(local_roots, "gbu28", "hero", "vfx")
    return {
        "mk82_surface_fireball": _build_cauliflower_fire_mat("Mat_Bunker_MK82_Fireball", scorch_root, iso_scale=0.82, soot_cut=0.44, em_hi=8.8, val_nm="Fireball_Intensity", scale_lo=1.35),
        "mk82_smoke_mantle": _build_cauliflower_smoke_mat("Mat_Bunker_MK82_Smoke", scorch_root, (0.040, 0.035, 0.030, 1.0), iso_scale=0.68, max_alpha=0.94, val_nm="Smoke_Opacity", default_op=0.90, warm_under=0.32, scale_lo=1.35),
        "mk82_surface_dust": _build_cauliflower_smoke_mat("Mat_Bunker_MK82_Dust", scorch_root, (0.14, 0.115, 0.092, 1.0), iso_scale=0.55, max_alpha=0.42, val_nm="Dust_Opacity", default_op=0.40, scale_lo=1.25),
        "mk82_shock_skirt": _build_fresnel_pressure_wave("Mat_MK82_Shock_Skirt", scorch_root, (1.0, 0.44, 0.06, 1.0), (1.0, 0.64, 0.14, 1.0), op_nm="MK82_Shock_Opacity", op_def=0.14, str_nm="MK82_Shock_Strength", str_def=2.4, max_alpha=0.16),
        "roof_scorch_decal": _build_roof_scorch_decal(scorch_root),
        "mach_wisps": _build_mach_wisp_mat(gbu_root),
        "crater_dust_low": _build_cauliflower_smoke_mat("Mat_Bunker_Crater_Dust", vfx_root, (0.28, 0.26, 0.24, 1.0), iso_scale=0.95, max_alpha=0.46, val_nm="Crater_Dust_Opacity", default_op=0.42, soft_dust=True),
        "penetration_concrete_dust": _build_cauliflower_smoke_mat("Mat_Bunker_Penetration_Dust", vfx_root, (0.30, 0.28, 0.26, 1.0), iso_scale=1.15, max_alpha=0.50, val_nm="Dust_Opacity", default_op=0.44, soft_dust=True),
        "ceiling_dust_curtain": _build_cauliflower_smoke_mat("Mat_Bunker_Ceiling_Dust", vfx_root, (0.28, 0.26, 0.24, 1.0), iso_scale=0.62, max_alpha=0.52, val_nm="Ceiling_Dust_Opacity", default_op=0.48, scale_lo=1.45),
        "vault_light_shaft": _build_cauliflower_smoke_mat("Mat_Vault_Dust_Shaft", vault_root, (0.36, 0.34, 0.32, 1.0), iso_scale=0.45, max_alpha=0.14, val_nm="Vault_Shaft_Opacity", default_op=0.14, edge_pow=1.8, soft_dust=True),
        "rebar_shear_sparks": _build_rebar_shear_sparks(vfx_root),
        "molten_friction_trail": _build_molten_friction_trail(gbu_root),
        "htvsf_telemetry_pulse": _build_htvsf_sonar_ring("Mat_Bunker_HTVSF_Pulse", amber_default=0.0, default_str=2.4),
        "htvsf_core_pulse": _build_htvsf_core_pulse(),
        "htvsf_copper_traces": _build_htvsf_copper_traces(),
        "vault_detonation_fireball": _build_cauliflower_fire_mat("Mat_Bunker_Vault_Fireball", vault_root, iso_scale=0.34, soot_cut=0.44, em_hi=8.4, val_nm="Vault_Blast_Intensity", scale_lo=1.30),
        "shaft_fire_jet": _build_cauliflower_fire_mat("Mat_Bunker_Shaft_Fire_Jet", vault_root, iso_scale=0.32, soot_cut=0.44, em_hi=8.6, val_nm="Shaft_Jet_Intensity", scale_lo=1.35),
        "vault_smoke_mantle": _build_cauliflower_smoke_mat("Mat_Bunker_Vault_Smoke", vault_root, (0.038, 0.033, 0.028, 1.0), iso_scale=0.28, max_alpha=0.94, val_nm="Vault_Smoke_Opacity", default_op=0.90, warm_under=0.28, scale_lo=1.30),
        "vault_blast_flash": _build_fresnel_pressure_wave("Mat_Bunker_Vault_Flash", vault_root, AMBER_MID, AMBER_PEAK, op_nm="Vault_Flash_Opacity", op_def=0.20, str_nm="Vault_Flash_Strength", str_def=6.5, max_alpha=0.24),
        "wall_shock_bounce": _build_fresnel_pressure_wave("Mat_Bunker_Wall_Shock_Bounce", vault_root, (1.0, 0.42, 0.04, 1.0), (1.0, 0.62, 0.14, 1.0), op_nm="Shock_Bounce_Opacity", op_def=0.14, str_nm="Shock_Bounce_Strength", str_def=3.2, max_alpha=0.17),
        "collapse_rubble_dust": _build_cauliflower_smoke_mat("Mat_Bunker_Collapse_Dust", vault_root, (0.068, 0.060, 0.052, 1.0), iso_scale=0.26, max_alpha=0.62, val_nm="Collapse_Dust_Opacity", default_op=0.58, warm_under=0.20, scale_lo=1.25),
    }
