"""bunker_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders for S2-23 (<= 350 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO Principled Volume),
AgX molten amber-gold `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`, and 100% LightPath shadow bypass on all VFX.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.14, 0.004, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.42, 0.014, 1.0)
AMBER_WHITE: RGBA = (1.0, 0.72, 0.09, 1.0)
SOOT_BLACK: RGBA = (0.008, 0.007, 0.006, 1.0)
SPARK_DEEP: RGBA = (1.0, 0.18, 0.005, 1.0)
SPARK_HOT: RGBA = (1.0, 0.48, 0.024, 1.0)
TELEMETRY_GREEN: RGBA = (0.04, 1.0, 0.28, 1.0)
TELEMETRY_AMBER: RGBA = (1.0, 0.46, 0.02, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for object-space shaders."""
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with an OutputMaterial (and optional Principled BSDF)."""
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
    """Safely assign Principled BSDF input defaults across Blender 4/5 socket names."""
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs:
                inp = bsdf.inputs[nm]
                if hasattr(inp, "default_value"):
                    dv = inp.default_value
                    inp.default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    """Local-space `TexCoord(object=local_root).Object` vector with optional anisotropic Mapping scale."""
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


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", node_name: str = "") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    if node_name:
        mr.name, mr.label = node_name, node_name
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


def val_node(nt: Any, name: str, default: float) -> Any:
    """Create a named animatable `ShaderNodeValue` for Stage-2B keyframing."""
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route Shadow Rays to Transparent BSDF so VFX shells never cast dark opaque shadows."""
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.45) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core_mask(nt: Any, blend: float = 0.48, power: float = 1.25) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=float(power), clamp=True)


def _facing_rim(nt: Any, blend: float, power: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=float(power), clamp=True)


def _mix_transparent(nt: Any, fac_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(shader_sock, mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)


def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _wire_soot_fire_shell(
    nt: Any, out: Any, turb: Any, core_f: Any, *, soot_cut: float, em_lo: float, em_hi: float,
    intensity_sock: Any, edge_max: float = 0.98,
) -> None:
    """Deep volcanic-black soot (~58%) + AgX molten amber fire cores via POWER(1.45) before Fire_Soot_Cut."""
    turb_p = math_n(nt, "POWER", turb, v1=1.45, clamp=True)
    fire_mask = map_range(nt, turb_p, soot_cut, soot_cut + 0.18, 0.0, 1.0, "SMOOTHSTEP", node_name="Fire_Soot_Cut")
    hot_mask = map_range(nt, turb_p, soot_cut + 0.14, min(0.92, soot_cut + 0.34), 0.0, 1.0, "SMOOTHSTEP")
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    em_col = mix_n(nt, "RGBA", hot_mask, AMBER_DEEP, AMBER_GOLD)
    em_peak = mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", hot_mask, core_f, clamp=True), AMBER_GOLD, AMBER_WHITE, a_sock=em_col)
    em_str = math_n(nt, "MULTIPLY", map_range(nt, fire_mask, 0.0, 1.0, em_lo, em_hi), intensity_sock)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_peak, em.inputs["Color"])
    nt.links.new(em_str, em.inputs["Strength"])
    mix_sf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_mask, mix_sf.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], mix_sf.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_sf.inputs[2])
    edge_op = map_range(nt, math_n(nt, "MULTIPLY", core_f, map_range(nt, turb, 0.18, 0.62, 0.56, 1.0, "SMOOTHSTEP"), clamp=True), 0.08, 0.52, 0.0, edge_max, "SMOOTHSTEP")
    _mix_transparent(nt, edge_op, mix_sf.outputs["Shader"], out)


def _wire_dust_plume(name: str, vfx_root: Any, base_rgba: RGBA, *, scale_v: VEC3, n_s1: float, n_s2: float, edge_pow: float, val_nm: str, default_op: float) -> bpy.types.Material:
    """Feathered dust/smoke plume (`abs(dot(N,I))^p`, ZERO Principled Volume, 100% shadow-bypassed)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, scale_v), n_s1, 0.09, n_s2, detail=6.5, rough=0.66, dist=1.10)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge = math_n(nt, "POWER", dot_ni, v1=edge_pow, clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", edge, map_range(nt, wisp, 0.24, 0.76, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), val_node(nt, val_nm, default_op), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), base_rgba), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    _mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_mk82_surface_fireball(vfx_root: Any) -> bpy.types.Material:
    """Beat 1A Mk-82 fireball: ~58% volcanic-black soot + molten amber fire cores (soot_cut=0.41, em_lo=0.0, em_hi=9.5)."""
    mat, nt, out = new_mat("Mat_Bunker_MK82_Fireball")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (0.95, 0.95, 0.85)), 1.8, 0.24, 4.2, detail=6.0, rough=0.62, dist=1.05)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.48, 1.45), soot_cut=0.41, em_lo=0.0, em_hi=9.5, intensity_sock=val_node(nt, "Fireball_Intensity", 1.0))
    return mat


def _build_roof_scorch_decal(scorch_root: Any) -> bpy.types.Material:
    """Beat 1A harmless surface scorch mark left on concrete bunker roof apron at X=-2.20m."""
    mat, nt, bsdf, out = new_mat("Mat_Bunker_Roof_Scorch", principled=True)
    o_vec = obj_vec(nt, scorch_root, (1.0, 1.0, 1.0))
    turb = domain_warped_noise(nt, o_vec, 2.2, 0.14, 7.5, detail=6.5, rough=0.68, dist=1.15)
    rad = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, vmath(nt, "LENGTH", o_vec), 0.35, 1.65, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rad, map_range(nt, turb, 0.24, 0.72, 0.18, 0.96, "SMOOTHSTEP"), clamp=True), val_node(nt, "Scorch_Opacity", 0.92), clamp=True)
    embers = map_range(nt, noise(nt, o_vec, 18.0, detail=5.0, rough=0.70).outputs["Fac"], 0.68, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    set_bsdf(bsdf, ((("Base Color",), (0.014, 0.013, 0.012, 1.0)), (("Roughness",), 0.95), (("Metallic",), 0.02), (("Emission Color",), AMBER_DEEP)))
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", embers, rad, clamp=True), val_node(nt, "Scorch_Heat", 0.25)), bsdf.inputs["Emission Strength"])
    _mix_transparent(nt, soot_a, bsdf.outputs["BSDF"], out)
    return mat


def _build_rebar_shear_sparks(vfx_root: Any) -> bpy.types.Material:
    """Slender deep orange-red molten steel rebar sparks (`SPARK_DEEP=(1.0,0.18,0.005)`, ZERO blown-out white)."""
    mat, nt, out = new_mat("Mat_Bunker_Rebar_Sparks")
    n = noise(nt, obj_vec(nt, vfx_root, (10.0, 10.0, 26.0)), 34.0, detail=4.5, rough=0.58).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.28, 0.86, 0.0, 1.0, "SMOOTHSTEP"), SPARK_DEEP, SPARK_HOT), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.20, 0.85, 0.60, 1.15), val_node(nt, "Spark_Strength", 18.0)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_htvsf_sonar_ring(name: str, *, amber_default: float = 0.0, default_str: float = 10.0) -> bpy.types.Material:
    """Crisp thin radial HTVSF sonar/accelerometer ring wave (emerald green -> urgent molten amber, ZERO sphere)."""
    mat, nt, out = new_mat(name)
    core = math_n(nt, "ADD", v0=0.45, s1=math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.40, 1.1), v1=0.55), clamp=True)
    col = mix_n(nt, "RGBA", val_node(nt, "Pulse_Amber_Mix", amber_default), TELEMETRY_GREEN, TELEMETRY_AMBER)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Pulse_Strength", default_str)), out)
    return mat


def _build_htvsf_copper_traces() -> bpy.types.Material:
    """Glowing metallic copper PCB traces pulsing emerald green on floor pings -> molten amber on arming."""
    mat, nt, bsdf, _ = new_mat("Mat_HTVSF_Copper_Traces", principled=True)
    set_bsdf(bsdf, ((("Base Color",), (0.88, 0.56, 0.22, 1.0)), (("Metallic",), 0.94), (("Roughness",), 0.22)))
    col = mix_n(nt, "RGBA", val_node(nt, "Trace_Amber_Mix", 0.0), TELEMETRY_GREEN, TELEMETRY_AMBER)
    nt.links.new(col, bsdf.inputs["Emission Color"])
    nt.links.new(val_node(nt, "Trace_Strength", 0.6), bsdf.inputs["Emission Strength"])
    return mat


def _build_vault_detonation_fireball(vault_root: Any) -> bpy.types.Material:
    """Beat 4 buried vault fireball: ~58% volcanic-black soot + molten amber cores (soot_cut=0.41, em_lo=0.0, em_hi=11.5)."""
    mat, nt, out = new_mat("Mat_Bunker_Vault_Fireball")
    turb = domain_warped_noise(nt, obj_vec(nt, vault_root, (0.72, 0.72, 0.76)), 1.65, 0.24, 3.8, detail=6.0, rough=0.62, dist=1.05)
    _wire_soot_fire_shell(nt, out, turb, _facing_core_mask(nt, 0.48, 1.45), soot_cut=0.41, em_lo=0.0, em_hi=11.5, intensity_sock=val_node(nt, "Vault_Blast_Intensity", 1.0))
    return mat


def _build_vault_blast_flash(vault_root: Any) -> bpy.types.Material:
    """Brief incandescent detonation core flash at f=1650 (decays completely before wall bounce)."""
    mat, nt, out = new_mat("Mat_Bunker_Vault_Flash")
    turb = domain_warped_noise(nt, obj_vec(nt, vault_root, (1.6, 1.6, 1.6)), 4.5, 0.09, 14.0, detail=6.5, rough=0.64, dist=1.40)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.55, 1.05), map_range(nt, turb, 0.24, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.34, 0.86, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", core, val_node(nt, "Vault_Flash_Strength", 20.0)), out)
    return mat


def _build_wall_shock_bounce(vault_root: Any) -> bpy.types.Material:
    """Clearly visible luminous amber-gold rebounding shock arcs off interior vault walls (`X = +-5.3m`)."""
    mat, nt, out = new_mat("Mat_Bunker_Wall_Shock_Bounce")
    o_vec = obj_vec(nt, vault_root, (0.85, 0.85, 0.85))
    turb = domain_warped_noise(nt, o_vec, 2.4, 0.08, 6.8, detail=4.5, rough=0.54, dist=0.55)
    body = math_n(nt, "ADD", v0=0.45, s1=math_n(nt, "MULTIPLY", _facing_rim(nt, 0.42, 1.35), v1=0.55), clamp=True)
    sig = math_n(nt, "MULTIPLY", body, map_range(nt, turb, 0.22, 0.76, 0.38, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", sig, AMBER_GOLD, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Shock_Bounce_Strength", 12.0)), out)
    return mat


def _build_molten_friction_trail(gbu_root: Any) -> bpy.types.Material:
    """Streaked AgX molten amber-gold concrete friction plasma trails hugging GBU-28 nose during slab punches."""
    mat, nt, out = new_mat("Mat_Bunker_Molten_Friction_Trail")
    turb = domain_warped_noise(nt, obj_vec(nt, gbu_root, (14.0, 14.0, 2.2)), 4.2, 0.09, 14.5, detail=5.5, rough=0.62, dist=0.95)
    sig = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.45, 1.25), map_range(nt, turb, 0.32, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.30, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", sig, val_node(nt, "Trail_Strength", 16.0)), out)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-calibrated, 100% local-space & shadow-bypassed VFX materials for S2-23."""
    vfx_root, vault_root = pick_root(local_roots, "vfx", "hero", "env"), pick_root(local_roots, "vault", "vfx", "env")
    scorch_root, gbu_root = pick_root(local_roots, "roof", "env", "vfx"), pick_root(local_roots, "gbu28", "hero", "vfx")
    return {
        "mk82_surface_fireball": _build_mk82_surface_fireball(vfx_root),
        "mk82_smoke_mantle": _wire_dust_plume("Mat_Bunker_MK82_Smoke", vfx_root, (0.014, 0.013, 0.012, 1.0), scale_v=(1.1, 1.1, 1.0), n_s1=2.4, n_s2=7.2, edge_pow=2.10, val_nm="Smoke_Opacity", default_op=0.76),
        "mk82_surface_dust": _wire_dust_plume("Mat_Bunker_MK82_Dust", vfx_root, (0.28, 0.24, 0.19, 1.0), scale_v=(1.1, 1.1, 1.0), n_s1=3.8, n_s2=11.0, edge_pow=2.4, val_nm="Dust_Opacity", default_op=0.34),
        "roof_scorch_decal": _build_roof_scorch_decal(scorch_root),
        "crater_dust_low": _wire_dust_plume("Mat_Bunker_Crater_Dust", vfx_root, (0.14, 0.135, 0.13, 1.0), scale_v=(1.5, 1.5, 1.3), n_s1=4.8, n_s2=13.5, edge_pow=2.3, val_nm="Crater_Dust_Opacity", default_op=0.40),
        "penetration_concrete_dust": _wire_dust_plume("Mat_Bunker_Penetration_Dust", vfx_root, (0.17, 0.165, 0.155, 1.0), scale_v=(1.6, 1.6, 1.4), n_s1=4.2, n_s2=12.5, edge_pow=2.55, val_nm="Dust_Opacity", default_op=0.30),
        "rebar_shear_sparks": _build_rebar_shear_sparks(vfx_root),
        "molten_friction_trail": _build_molten_friction_trail(gbu_root),
        "htvsf_telemetry_pulse": _build_htvsf_sonar_ring("Mat_Bunker_HTVSF_Pulse", amber_default=0.0, default_str=10.0),
        "htvsf_copper_traces": _build_htvsf_copper_traces(),
        "vault_detonation_fireball": _build_vault_detonation_fireball(vault_root),
        "vault_smoke_mantle": _wire_dust_plume("Mat_Bunker_Vault_Smoke", vault_root, (0.012, 0.011, 0.010, 1.0), scale_v=(0.85, 0.85, 0.95), n_s1=2.2, n_s2=6.8, edge_pow=2.10, val_nm="Vault_Smoke_Opacity", default_op=0.74),
        "vault_blast_flash": _build_vault_blast_flash(vault_root),
        "wall_shock_bounce": _build_wall_shock_bounce(vault_root),
        "collapse_rubble_dust": _wire_dust_plume("Mat_Bunker_Collapse_Dust", vault_root, (0.042, 0.040, 0.038, 1.0), scale_v=(0.85, 0.85, 0.95), n_s1=3.2, n_s2=9.5, edge_pow=2.45, val_nm="Collapse_Dust_Opacity", default_op=0.28),
    }
