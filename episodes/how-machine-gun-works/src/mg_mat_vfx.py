"""mg_mat_vfx.py — AgX Fire, Gas-Port Jet, Chamber Blast, Mirage & Smoke Shaders (<= 320 lines).

100% Blender 5.3 Cycles safe:
- ZERO `Voronoi(DISTANCE_TO_EDGE)` on fire/gas (uses 2-stage domain-warped 3D organic Noise).
- ZERO `ShaderNodeVolumePrincipled` on daylight muzzle smoke/heat plumes (zero-diffuse surface
  `MixShader(Transparent, Emission)` + Fresnel + `LightPath.Is Shadow Ray` bypass).
- Exact `ShaderNodeMix` indices (`[0]` Fac, `[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA).
- Local-space `TexCoord(object=hero_root).Object` binding on every procedural VFX shader.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


# ── Shared Blender 5.3 Safe Shader Helpers (reused by `mg_materials.py`) ─────

def pick_root(local_roots: dict[str, Any] | None, preferred: str = "hero") -> Any:
    """Return requested local-space Empty root or first non-None root."""
    if not local_roots:
        return None
    if local_roots.get(preferred) is not None:
        return local_roots[preferred]
    return next((v for v in local_roots.values() if v is not None), None)


def new_shader_mat(name: str, with_principled: bool = False) -> tuple[Any, Any, Any, Any]:
    """Create or reset a Cycles node material; returns `(mat, node_tree, out_node, bsdf_or_None)`."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled") if with_principled else None
    if bsdf is not None:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, out, bsdf


def set_bsdf(bsdf: Any, names: tuple[str, ...], value: Any) -> None:
    """Safely assign a Principled BSDF input socket across Blender 5.x naming."""
    for nm in names:
        if nm in bsdf.inputs:
            sock = bsdf.inputs[nm]
            cur = getattr(sock, "default_value", None)
            if isinstance(value, tuple) and isinstance(cur, (int, float)):
                sock.default_value = float(sum(value[:3]) / 3.0)
            elif isinstance(value, (int, float)) and not isinstance(cur, (int, float)):
                v = float(value)
                sock.default_value = (v, v, v, 1.0)
            else:
                sock.default_value = value
            return


def set_dark_tints(
    bsdf: Any, spec_tint: RGBA, sheen_tint: RGBA, sheen_weight: float = 0.0, spec_ior: float | None = None,
) -> None:
    """Enforce dark Specular Tint & Sheen Tint (prevents champagne-gold black steel / grey cloth)."""
    set_bsdf(bsdf, ("Specular Tint",), spec_tint)
    set_bsdf(bsdf, ("Sheen Tint",), sheen_tint)
    set_bsdf(bsdf, ("Sheen Weight", "Sheen"), float(sheen_weight))
    if spec_ior is not None:
        set_bsdf(bsdf, ("Specular IOR Level", "Specular"), float(spec_ior))


def make_texcoord(nt: Any, local_root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    return tc


def make_mapping(nt: Any, vec_sock: Any, scale: VEC3 = (1.0, 1.0, 1.0), rot: VEC3 = (0.0, 0.0, 0.0)) -> Any:
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value, mp.inputs["Rotation"].default_value = scale, rot
    nt.links.new(vec_sock, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def make_noise(
    nt: Any, vec_sock: Any, scale: float, detail: float = 8.0, roughness: float = 0.60,
    distortion: float = 0.0, out_name: str = "Fac",
) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(roughness), float(distortion)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns.outputs[out_name]


def make_math(
    nt: Any, op: str, s0: Any = None, s1: Any = None,
    v0: float | None = None, v1: float | None = None, use_clamp: bool = False,
) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, use_clamp
    if s0 is not None: nt.links.new(s0, m.inputs[0])
    elif v0 is not None: m.inputs[0].default_value = float(v0)
    if s1 is not None: nt.links.new(s1, m.inputs[1])
    elif v1 is not None: m.inputs[1].default_value = float(v1)
    return m.outputs["Value"]


def make_map_range(
    nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float,
    interp: str = "LINEAR", clamp: bool = True,
) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def make_ramp(nt: Any, fac_sock: Any, stops: tuple[tuple[float, RGBA], ...], interp: str = "EASE") -> Any:
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = interp
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        el.new(pos).color = col
    nt.links.new(fac_sock, r.inputs["Fac"])
    return r.outputs["Color"]


def mix_float(nt: Any, fac: Any = 0.5, a: Any = 0.0, b: Any = 1.0) -> Any:
    """Blender 5.3 safe FLOAT ShaderNodeMix (`inputs[0], [2], [3] -> outputs[0]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "FLOAT"
    for val, idx in ((fac, 0), (a, 2), (b, 3)):
        if isinstance(val, (int, float)): mx.inputs[idx].default_value = float(val)
        elif val is not None: nt.links.new(val, mx.inputs[idx])
    return mx.outputs[0]


def mix_rgba(nt: Any, fac: Any = 0.5, a: Any = (0, 0, 0, 1), b: Any = (1, 1, 1, 1), blend: str = "MIX") -> Any:
    """Blender 5.3 safe RGBA ShaderNodeMix (`inputs[0], [6], [7] -> outputs[2]`)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", blend
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    elif fac is not None: nt.links.new(fac, mx.inputs[0])
    for val, idx in ((a, 6), (b, 7)):
        if isinstance(val, tuple): mx.inputs[idx].default_value = val
        elif val is not None: nt.links.new(val, mx.inputs[idx])
    return mx.outputs[2]


def make_value(nt: Any, name: str, default: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue")
    v.name, v.outputs[0].default_value = name, float(default)
    return v.outputs[0]


def _domain_warp_vec(nt: Any, vec_sock: Any, warp_scale: float, warp_strength: float) -> Any:
    """2-stage organic 3D vector domain warp (zero geometric Voronoi webs)."""
    n_col = make_noise(nt, vec_sock, warp_scale, detail=6.0, roughness=0.58, out_name="Color")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation, sub.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.5)
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, sc.inputs["Scale"].default_value = "SCALE", float(warp_strength)
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(n_col, sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], sc.inputs[0])
    nt.links.new(vec_sock, add.inputs[0])
    nt.links.new(sc.outputs["Vector"], add.inputs[1])
    return add.outputs["Vector"]


def _wire_zero_diffuse_emissive(
    nt: Any, out: Any, col_sock: Any, em_strength_sock: Any, opacity_sock: Any,
) -> None:
    """Zero-diffuse surface `MixShader(Transparent, Emission)` + `Is Shadow Ray` bypass."""
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"])
    if isinstance(em_strength_sock, (int, float)):
        em.inputs["Strength"].default_value = float(em_strength_sock)
    else:
        nt.links.new(em_strength_sock, em.inputs["Strength"])
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(opacity_sock, mix_vis.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[2])

    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def _fresnel_core(nt: Any, blend: float, power: float, invert: bool = True) -> Any:
    """Soft Fresnel core (`(1 - Facing)^p`) or grazing edge (`Facing^p`) mask."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    base = make_math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], use_clamp=True) if invert else lw.outputs["Facing"]
    return make_math(nt, "POWER", s0=base, v1=power, use_clamp=True)


# ── AgX-Calibrated Ballistic Fire, Gas-Port, Mirage & Smoke VFX Shaders ──────

_AGX_FIRE_STOPS: tuple[tuple[float, RGBA], ...] = (
    (0.00, (0.014, 0.005, 0.002, 1.0)),  # Volcanic-black soot edge
    (0.24, (0.580, 0.075, 0.003, 1.0)),  # Deep combustion ember
    (0.50, (1.000, 0.340, 0.008, 1.0)),  # AgX molten amber-orange
    (0.74, (1.000, 0.540, 0.022, 1.0)),  # Deep AgX solar amber
    (0.92, (1.000, 0.680, 0.040, 1.0)),  # Calibrated AgX amber-gold core (zero white-out!)
)


_AGX_GAS_JET_STOPS: tuple[tuple[float, RGBA], ...] = (
    (0.00, (0.680, 0.110, 0.003, 1.0)),  # Warm ember edge (feathers to 0% alpha via heat^1.6)
    (0.32, (1.000, 0.260, 0.006, 1.0)),  # Saturated supersonic flame orange
    (0.62, (1.000, 0.440, 0.015, 1.0)),  # Blazing AgX amber
    (0.92, (1.000, 0.720, 0.080, 1.0)),  # Incandescent amber-gold inner core
)


def _build_agx_flame_mat(
    name: str, hero_root: Any, val_name: str, strength: float,
    map_scale: VEC3, warp_scale: float, warp_str: float,
    n_mac_scale: float, n_fin_scale: float,
    core_blend: float, core_pow: float, op_max: float,
    stops: tuple[tuple[float, RGBA], ...] = _AGX_FIRE_STOPS,
    heat_op_pow: float = 0.0,
) -> Any:
    """2-stage domain-warped organic AgX fire/jet shader (zero-diffuse + shadow bypass)."""
    mat, nt, out, _ = new_shader_mat(name, with_principled=False)
    obj_vec = make_mapping(nt, make_texcoord(nt, hero_root).outputs["Object"], scale=map_scale)
    warped = _domain_warp_vec(nt, obj_vec, warp_scale, warp_str)
    n_mac = make_noise(nt, warped, n_mac_scale, detail=10.0, roughness=0.68, distortion=1.2)
    n_fin = make_noise(nt, warped, n_fin_scale, detail=8.0, roughness=0.64, distortion=0.7)
    turb = mix_float(nt, 0.34, make_map_range(nt, n_mac, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                     make_map_range(nt, n_fin, 0.26, 0.76, 0.0, 1.0, "SMOOTHSTEP"))
    core = _fresnel_core(nt, blend=core_blend, power=core_pow, invert=True)
    heat = make_math(nt, "MULTIPLY", s0=turb, s1=make_map_range(nt, core, 0.0, 1.0, 0.36, 1.15), use_clamp=True)
    col = make_ramp(nt, heat, stops, interp="EASE")
    op = make_math(nt, "MULTIPLY", s0=core, s1=make_map_range(nt, turb, 0.14, 0.80, 0.0, op_max, "SMOOTHSTEP"), use_clamp=True)
    if heat_op_pow > 0.0:
        op = make_math(nt, "MULTIPLY", s0=op, s1=make_math(nt, "POWER", s0=heat, v1=heat_op_pow, use_clamp=True), use_clamp=True)
    em_s = make_math(nt, "MULTIPLY", s0=make_math(nt, "POWER", s0=heat, v1=1.35, use_clamp=True), s1=make_value(nt, val_name, strength))
    _wire_zero_diffuse_emissive(nt, out, col, em_s, op)
    return mat


def _build_heat_shimmer(hero_root: Any) -> Any:
    """Desert thermal mirage shimmer above hot barrel & open chamber (zero-diffuse + shadow bypass)."""
    mat, nt, out, _ = new_shader_mat("Mat_MG_Heat_Shimmer", with_principled=False)
    vec = make_mapping(nt, make_texcoord(nt, hero_root).outputs["Object"], scale=(14.0, 14.0, 3.8))
    warped = _domain_warp_vec(nt, vec, 2.6, 0.22)
    ripple = make_noise(nt, warped, 5.2, detail=6.0, roughness=0.52, distortion=0.9)
    band = make_map_range(nt, ripple, 0.42, 0.76, 0.0, 1.0, interp="SMOOTHSTEP")
    rim = _fresnel_core(nt, blend=0.38, power=2.4, invert=False)
    soft_fade = _fresnel_core(nt, blend=0.48, power=1.2, invert=True)
    op = make_math(nt, "MULTIPLY", s0=make_math(nt, "MULTIPLY", s0=rim, s1=soft_fade, use_clamp=True),
                   s1=make_map_range(nt, band, 0.0, 1.0, 0.0, 0.24), use_clamp=True)
    col = mix_rgba(nt, band, (0.96, 0.88, 0.76, 1.0), (1.0, 0.94, 0.84, 1.0))
    _wire_zero_diffuse_emissive(nt, out, col, make_value(nt, "ShimmerStrength", 0.92), op)
    return mat


def _build_spark_amber(hero_root: Any) -> Any:
    """Incandescent amber-gold powder sparks & hot primer flecks (AgX Fog Glow ready)."""
    mat, nt, out, _ = new_shader_mat("Mat_MG_Spark_Amber", with_principled=False)
    vec = make_texcoord(nt, hero_root).outputs["Object"]
    n_s = make_noise(nt, vec, 42.0, detail=5.0, roughness=0.55)
    core = _fresnel_core(nt, blend=0.45, power=1.10, invert=True)
    t = make_map_range(nt, make_math(nt, "MULTIPLY", s0=core, s1=make_map_range(nt, n_s, 0.2, 0.8, 0.68, 1.0)), 0.0, 1.0, 0.0, 1.0)
    col = make_ramp(nt, t, (
        (0.00, (1.000, 0.320, 0.008, 1.0)),
        (0.50, (1.000, 0.540, 0.022, 1.0)),
        (0.92, (1.000, 0.680, 0.040, 1.0)),
    ))
    op = make_map_range(nt, core, 0.04, 0.70, 0.0, 0.98, interp="SMOOTHSTEP")
    _wire_zero_diffuse_emissive(nt, out, col, make_value(nt, "SparkStrength", 18.0), op)
    return mat


def _build_smoke_wisp(hero_root: Any) -> Any:
    """Daylight sunlit cordite smoke wisps (delicate wispy opacity 0.28, zero grey gauze tubes, shadow bypass)."""
    mat, nt, out, _ = new_shader_mat("Mat_MG_Smoke_Wisp", with_principled=False)
    vec = make_mapping(nt, make_texcoord(nt, hero_root).outputs["Object"], scale=(6.0, 8.0, 4.2))
    warped = _domain_warp_vec(nt, vec, 2.4, 0.44)
    n1 = make_noise(nt, warped, 4.2, detail=9.0, roughness=0.68, distortion=1.65)
    n2 = make_noise(nt, vec, 12.0, detail=7.0, roughness=0.62, distortion=0.7)
    curl = mix_float(nt, 0.32, make_map_range(nt, n1, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"),
                     make_map_range(nt, n2, 0.36, 0.76, 0.0, 1.0, "SMOOTHSTEP"))
    core = _fresnel_core(nt, blend=0.44, power=2.35, invert=True)
    op = make_math(nt, "MULTIPLY", s0=core, s1=make_map_range(nt, curl, 0.16, 0.86, 0.0, 0.28, "SMOOTHSTEP"), use_clamp=True)
    col = mix_rgba(nt, curl, (0.74, 0.72, 0.68, 1.0), (0.94, 0.92, 0.88, 1.0))
    _wire_zero_diffuse_emissive(nt, out, col, make_value(nt, "SmokeBrightness", 1.05), op)
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build all 6 AgX-calibrated, shadow-bypassed ballistic VFX shaders for MG-240."""
    hero = pick_root(local_roots, "hero")
    return {
        "muzzle_flame": _build_agx_flame_mat(
            "Mat_MG_Muzzle_Flame", hero, "FlashStrength", 14.0,
            map_scale=(5.0, 16.0, 16.0), warp_scale=2.8, warp_str=0.34,
            n_mac_scale=4.2, n_fin_scale=11.0, core_blend=0.42, core_pow=1.25, op_max=0.96,
        ),
        "gas_port_jet": _build_agx_flame_mat(
            "Mat_MG_Gas_Port_Jet", None, "JetStrength", 18.0,
            map_scale=(2.8, 30.0, 30.0), warp_scale=2.8, warp_str=0.22,
            n_mac_scale=5.4, n_fin_scale=14.0, core_blend=0.44, core_pow=2.3, op_max=0.82,
            stops=_AGX_GAS_JET_STOPS, heat_op_pow=1.6,
        ),
        "chamber_blast": _build_agx_flame_mat(
            "Mat_MG_Chamber_Blast", hero, "BlastStrength", 12.0,
            map_scale=(14.0, 22.0, 22.0), warp_scale=3.8, warp_str=0.36,
            n_mac_scale=6.2, n_fin_scale=15.0, core_blend=0.44, core_pow=1.45, op_max=0.94,
        ),
        "heat_shimmer": _build_heat_shimmer(hero),
        "spark_amber": _build_spark_amber(hero),
        "smoke_wisp": _build_smoke_wisp(hero),
    }
