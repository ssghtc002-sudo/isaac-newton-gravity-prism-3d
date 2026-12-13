"""cannon_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep #14, <= 300 lines).

100% local-space (`TexCoord.Object`, `coord_object=None` on moving VFX), Blender 5.3 safe `ShaderNodeMix`
(`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO
`Voronoi(DISTANCE_TO_EDGE)`, ZERO `ShaderNodeVolumePrincipled`), AgX molten amber-gold, 100% shadow bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.22, 0.004, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.52, 0.018, 1.0)
AMBER_CORE: RGBA = (1.0, 0.68, 0.035, 1.0)
EMBER_RED: RGBA = (1.0, 0.20, 0.003, 1.0)
SOOT_BLACK: RGBA = (0.012, 0.011, 0.010, 1.0)
SONIC_MIST: RGBA = (0.88, 0.94, 0.98, 1.0)
SONIC_RIM: RGBA = (0.68, 0.88, 1.0, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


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
        if s is not None:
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


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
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
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.40) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _build_match_ember() -> bpy.types.Material:
    """Smoldering linstock slow-match tip: dark charred ash crust cracked with blazing AgX amber embers."""
    mat, nt, out = new_mat("Mat_Cannon_Match_Ember")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (9.0, 9.0, 9.0)), 22.0, 0.04, 62.0, detail=7.5, rough=0.68, dist=1.35)
    glow_m, hot_m = map_range(nt, turb, 0.34, 0.74, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, turb, 0.58, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    ash, em, val, mx = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeMixShader")
    set_bsdf(ash, ((("Base Color",), (0.025, 0.022, 0.020, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.04)))
    val.name, val.outputs[0].default_value = "Match_Ember_Strength", 14.0
    col1 = mix_n(nt, "RGBA", hot_m, EMBER_RED, AMBER_GOLD)
    col2 = mix_n(nt, "RGBA", map_range(nt, turb, 0.74, 0.95, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_CORE, a_sock=col1)
    nt.links.new(col2, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", glow_m, val.outputs[0]), em.inputs["Strength"])
    nt.links.new(glow_m, mx.inputs["Fac"])
    nt.links.new(ash.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _dot_ni(nt: Any, power: float) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    d = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "POWER", d, v1=power, clamp=True)


def _build_touchhole_flame() -> bpy.types.Material:
    """AgX molten amber-orange-red vent flame jet (`Strength=5.6`, saturated orange-gold, zero white washout)."""
    mat, nt, out = new_mat("Mat_Cannon_Touchhole_Flame")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (6.0, 6.0, 2.8)), 10.0, 0.06, 26.0, detail=6.5, rough=0.64, dist=1.20)
    sig = math_n(nt, "MULTIPLY", _dot_ni(nt, 1.50), map_range(nt, turb, 0.24, 0.78, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Touchhole_Flame_Strength", 5.6
    col1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.72, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    _add_em_bypass(nt, col1, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_breech_blast() -> bpy.types.Material:
    """Rich AgX molten amber-orange-red breech ignition fire (`Strength=5.2`) + dark volcanic soot turbulence."""
    mat, nt, out = new_mat("Mat_Cannon_Breech_Blast")
    o_vec = obj_vec(nt, None, (1.4, 1.6, 1.6))
    turb = domain_warped_noise(nt, o_vec, 5.2, 0.16, 14.0, detail=7.5, rough=0.65, dist=1.15)
    fire_m = map_range(nt, turb, 0.42, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, turb, 0.58, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    feather = _dot_ni(nt, 2.10)
    soot, val, em = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeEmission")
    set_bsdf(soot, ((("Base Color",), (0.011, 0.010, 0.010, 1.0)), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    val.name, val.outputs[0].default_value = "Breech_Blast_Strength", 5.2
    em_c = mix_n(nt, "RGBA", hot_m, (1.0, 0.22, 0.004, 1.0), (1.0, 0.52, 0.018, 1.0))
    nt.links.new(em_c, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, feather, clamp=True), val.outputs[0]), em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_m, m_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = map_range(nt, math_n(nt, "MULTIPLY", feather, map_range(nt, turb, 0.22, 0.72, 0.28, 1.0, "SMOOTHSTEP"), clamp=True), 0.04, 0.62, 0.0, 0.94, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1])
    nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_sulfur_smoke() -> bpy.types.Material:
    """Darker softer billowing black-powder smoke (`Opacity=0.32`, soft `_dot_ni(2.65)`, zero hard cloud edge)."""
    mat, nt, out = new_mat("Mat_Cannon_Sulfur_Smoke")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.1, 1.1, 1.1)), 3.2, 0.14, 6.8, detail=5.5, rough=0.58, dist=0.75)
    soft_ni = _dot_ni(nt, 2.65)
    op_v, hv, bsdf = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    op_v.name, op_v.outputs[0].default_value = "Smoke_Opacity", 0.32
    hv.name, hv.outputs[0].default_value = "Smoke_Heat_Strength", 0.35
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft_ni, map_range(nt, wisp, 0.24, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), op_v.outputs[0], clamp=True)
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.16, 0.15, 0.145, 1.0), (0.48, 0.46, 0.43, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.68, 0.94, 0.0, 1.0, "SMOOTHSTEP"), hv.outputs[0]), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_spark_amber() -> bpy.types.Material:
    """Crisp incandescent amber-orange ballistic spark streaks off touchhole, breech, muzzle & impact."""
    mat, nt, out = new_mat("Mat_Cannon_Spark_Amber")
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 14.0, detail=4.5, rough=0.55).outputs["Fac"]
    core = math_n(nt, "MULTIPLY", _facing_core(nt, 0.36, 1.25), map_range(nt, turb, 0.20, 0.82, 0.50, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Spark_Amber_Strength", 10.5
    col1 = mix_n(nt, "RGBA", map_range(nt, core, 0.14, 0.72, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.26, 0.004, 1.0), (1.0, 0.58, 0.022, 1.0))
    _add_em_bypass(nt, col1, math_n(nt, "MULTIPLY", core, val.outputs[0]), out)
    return mat


def _build_sonic_ring() -> bpy.types.Material:
    """Tapered Prandtl-Glauert condensation cone (`Opacity=0.54, Glow=1.45`, wide leading fade, crisp iron ball)."""
    mat, nt, out = new_mat("Mat_Cannon_Sonic_Ring")
    tc_uv, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_uv.outputs["UV"], sep.inputs["Vector"])
    u_fade = math_n(
        nt, "MULTIPLY",
        map_range(nt, sep.outputs["X"], 0.00, 0.24, 0.0, 1.0, "SMOOTHSTEP"),
        map_range(nt, sep.outputs["X"], 0.48, 0.98, 1.0, 0.0, "SMOOTHSTEP"),
        clamp=True,
    )
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (1.8, 3.6, 3.6)), 3.4, 0.12, 9.0, detail=5.5, rough=0.60, dist=0.65)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    rim_vis = map_range(nt, lw.outputs["Facing"], 0.0, 0.88, 0.14, 0.94, "SMOOTHSTEP")
    rim_em = map_range(nt, lw.outputs["Facing"], 0.0, 0.88, 0.14, 0.94, "SMOOTHSTEP")
    op_v, gv, bsdf = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    op_v.name, op_v.outputs[0].default_value = "Sonic_Ring_Opacity", 0.54
    gv.name, gv.outputs[0].default_value = "Sonic_Ring_Glow", 1.45
    wisp_m = map_range(nt, wisp, 0.20, 0.76, 0.28, 1.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", u_fade, rim_vis, clamp=True), wisp_m, clamp=True), op_v.outputs[0], clamp=True)
    col_s = mix_n(nt, "RGBA", rim_em, (0.95, 0.94, 0.92, 1.0), SONIC_RIM)
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    nt.links.new(col_s, bsdf.inputs["Emission Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.72), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.20)))
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rim_em, u_fade, clamp=True), wisp_m, clamp=True), gv.outputs[0]), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_vent_soot_iron() -> bpy.types.Material:
    """Ultra-matte carbon-soot touchhole vent bore (`albedo 0.008..0.020`, M=0.06, Spec=0.04, R=0.86..0.96)."""
    mat, nt, bsdf, _ = new_mat("Mat_Cannon_Vent_SootIron", principled=True)
    vec = obj_vec(nt, None, (22.0, 22.0, 22.0))
    soot = noise(nt, vec, 18.0, detail=7.0, rough=0.72).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", soot, (0.008, 0.0076, 0.0072, 1.0), (0.020, 0.0185, 0.017, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, soot, 0.18, 0.84, 0.86, 0.96), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.06), (("Specular IOR Level", "Specular"), 0.04), (("Specular Tint",), (0.06, 0.055, 0.05, 1.0)), (("Sheen Weight",), 0.0)))
    add_bump(nt, soot, bsdf, 0.24, 0.0005)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 6 AgX shadow-bypassed VFX materials + dark soot-iron vent shader for Episode #14."""
    _ = local_roots
    return {
        "match_ember": _build_match_ember(),
        "touchhole_flame": _build_touchhole_flame(),
        "breech_blast": _build_breech_blast(),
        "sulfur_smoke": _build_sulfur_smoke(),
        "spark_amber": _build_spark_amber(),
        "sonic_ring": _build_sonic_ring(),
        "vent_soot_iron": _build_vent_soot_iron(),
    }
