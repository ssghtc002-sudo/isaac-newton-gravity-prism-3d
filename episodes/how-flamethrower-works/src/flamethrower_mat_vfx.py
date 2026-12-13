"""flamethrower_mat_vfx.py — Blender 5.3 Node Helpers & AgX-Punchy Feathered VFX Shaders (Episode #09, <= 335 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX - Punchy calibrated fire palette (deep molten crimson/amber-gold + volcanic-black soot, ZERO salmon-pink)
CRIMSON_EDGE: RGBA = (1.0, 0.09, 0.001, 1.0)
AMBER_DEEP: RGBA = (1.0, 0.24, 0.003, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.44, 0.008, 1.0)
AMBER_HOT: RGBA = (1.0, 0.56, 0.015, 1.0)
SOOT_BLACK: RGBA = (0.006, 0.005, 0.005, 1.0)
FLARE_AMBER: RGBA = (1.0, 0.42, 0.012, 1.0)
FLARE_GOLD: RGBA = (1.0, 0.72, 0.040, 1.0)
N2_CYAN_A: RGBA = (0.08, 0.70, 1.0, 1.0)
N2_CYAN_B: RGBA = (0.28, 0.88, 1.0, 1.0)
SEAL_EMERALD: RGBA = (0.04, 0.92, 0.52, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    return next((local_roots[k] for k in keys if local_roots.get(k) is not None), local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None))


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled:
        return mat, nt, out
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
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"]); return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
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
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi, ZERO banding)."""
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.72).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core_mask(nt: Any, blend: float = 0.45, power: float = 2.40) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=float(power), clamp=True)


def _wire_alpha_emission(nt: Any, col_sock: Any, str_sock: Any, alpha_sock: Any, out: Any) -> None:
    """Feathered alpha-blended emission (`MixShader(Transparent, Emission)` — ZERO additive whiteout!)."""
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)


def _build_n2_sphere_mist(pack_root: Any) -> bpy.types.Material:
    """High-contrast pressurized cyan swirling nitrogen mist inside deep recessed N2 sphere cavity."""
    mat, nt, out = new_mat("Mat_FT_N2_Mist")
    o_vec = obj_vec(nt, pack_root, (7.5, 7.5, 7.5))
    swirl_a = domain_warped_noise(nt, o_vec, 1.8, 0.16, 3.8, detail=7.0, rough=0.62, dist=1.65)
    swirl_b = domain_warped_noise(nt, o_vec, 3.6, 0.08, 9.5, detail=5.5, rough=0.58, dist=1.10)
    mist = mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=swirl_a, b_sock=swirl_b)
    dens = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.48, 1.65), map_range(nt, mist, 0.34, 0.78, 0.04, 1.0, "SMOOTHSTEP"), clamp=True)
    deep_bg = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(deep_bg, ((("Base Color",), (0.005, 0.015, 0.030, 1.0)), (("Roughness",), 0.78), (("Metallic",), 0.0)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, mist, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"), N2_CYAN_A, (0.56, 0.90, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", dens, v1=2.1), em.inputs["Strength"])
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(deep_bg.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_nitrogen_flow(pack_root: Any) -> bpy.types.Material:
    """Sharpened vertical compressed N2 gas-jet streaks + soft volumetric feathered mist (`fresnel_pow=2.55`)."""
    mat, nt, out = new_mat("Mat_FT_Nitrogen_Flow")
    o_vec, s_vec = obj_vec(nt, pack_root, (5.8, 5.8, 2.6)), obj_vec(nt, pack_root, (24.0, 24.0, 1.8))
    turb = domain_warped_noise(nt, o_vec, 4.2, 0.14, 10.5, detail=6.5, rough=0.60, dist=1.30)
    jet_raw = domain_warped_noise(nt, s_vec, 1.8, 0.05, 5.8, detail=6.0, rough=0.52, dist=0.45)
    streaks = math_n(nt, "POWER", map_range(nt, jet_raw, 0.34, 0.72, 0.0, 1.0, "SMOOTHSTEP"), v1=1.65, clamp=True)
    wisp = mix_n(nt, "FLOAT", 0.66, 0.5, 0.5, a_sock=turb, b_sock=streaks)
    uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
    v_fade = math_n(nt, "MULTIPLY", map_range(nt, sep_uv.outputs["Y"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"),
                    map_range(nt, sep_uv.outputs["Y"], 0.72, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    edge_fade = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.46, 2.55), v_fade, clamp=True)
    alpha = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, wisp, 0.22, 0.76, 0.0, 0.54, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "N2_Flow_Strength", 2.15
    col = mix_n(nt, "RGBA", map_range(nt, streaks, 0.15, 0.85, 0.0, 1.0, "SMOOTHSTEP"), N2_CYAN_A, N2_CYAN_B)
    _wire_alpha_emission(nt, col, math_n(nt, "MULTIPLY", val.outputs[0], map_range(nt, wisp, 0.22, 0.82, 0.75, 1.45)), alpha, out)
    return mat


def _build_zero_o2_seal(pack_root: Any) -> bpy.types.Material:
    """Rich emerald-teal zero-oxygen airtight gasket (`(0.04, 0.92, 0.52)`, `Em 2.2-2.6`, NEVER blows out white!)."""
    mat, nt, bsdf, _ = new_mat("Mat_FT_Zero_O2_Seal", principled=True)
    n = noise(nt, obj_vec(nt, pack_root, (14.0, 14.0, 14.0)), 22.0, detail=5.0, rough=0.56).outputs["Fac"]
    set_bsdf(bsdf, (
        (("Base Color",), (0.02, 0.24, 0.14, 1.0)), (("Metallic",), 0.04), (("Roughness",), 0.34),
        (("Coat Weight", "Clearcoat"), 0.38), (("Coat Roughness", "Clearcoat Roughness"), 0.16),
        (("Emission Color", "Emission"), SEAL_EMERALD), (("Sheen Weight",), 0.0),
    ))
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.40, "Seal_Glow", 0.20
    nt.links.new(math_n(nt, "MULTIPLY", val.outputs[0], map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.65, 1.15)), bsdf.inputs["Emission Strength"])
    add_bump(nt, n, bsdf, 0.08, 0.00025)
    return mat


def _build_flare_ring(vfx_root: Any) -> bpy.types.Material:
    """Incandescent magnesium amber-gold pyrotechnic igniter flare (`Flare_Strength=9.0`, ZERO salmon dart!)."""
    mat, nt, out = new_mat("Mat_FT_Flare_Ring")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (12.0, 12.0, 12.0)), 10.0, 0.06, 26.0, detail=7.0, rough=0.64, dist=1.30)
    core = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 0.44, 2.05), map_range(nt, turb, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = "Flare_Strength", 9.0
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.14, 0.78, 0.0, 1.0, "SMOOTHSTEP"), FLARE_AMBER, FLARE_GOLD)
    _wire_alpha_emission(nt, col, math_n(nt, "MULTIPLY", core, val.outputs[0]), map_range(nt, core, 0.05, 0.40, 0.0, 0.94, "SMOOTHSTEP"), out)
    return mat


def _build_splash_gel(wall_root: Any) -> bpy.types.Material:
    """Wet dark charred burning tar (`Base 0.003->0.024, Rough 0.08..0.22, Coat 0.85`) + boiling amber-gold fissures."""
    mat, nt, bsdf, out = new_mat("Mat_FT_Splash_Gel", principled=True)
    o_vec = obj_vec(nt, wall_root, (3.8, 3.8, 2.6))
    swirl = domain_warped_noise(nt, o_vec, 4.8, 0.12, 14.5, detail=7.5, rough=0.68, dist=1.45)
    blist = noise(nt, o_vec, 38.0, detail=6.0, rough=0.64).outputs["Fac"]
    mix_t = mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=swirl, b_sock=blist)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, mix_t, 0.24, 0.80, 0.0, 1.0, "SMOOTHSTEP"),
                       (0.003, 0.0015, 0.0005, 1.0), (0.024, 0.007, 0.0008, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, mix_t, 0.18, 0.82, 0.08, 0.22), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.52), (("Transmission Weight", "Transmission"), 0.0),
        (("Subsurface Weight",), 0.0), (("Specular IOR Level", "Specular"), 0.50), (("Specular Tint",), (1.0, 0.54, 0.08, 1.0)),
        (("Coat Weight", "Clearcoat"), 0.85), (("Coat Roughness", "Clearcoat Roughness"), 0.06), (("Sheen Weight",), 0.0),
    ))
    crack = map_range(nt, swirl, 0.56, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", crack, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", crack, map_range(nt, blist, 0.18, 0.84, 5.5, 11.0)), bsdf.inputs["Emission Strength"])
    add_bump(nt, mix_t, bsdf, 0.86, 0.0042)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(0.14, 0.05, 0.005, 1.0))
    return mat


def _build_agx_fire_shader(
    name: str, root: Any, scale: VEC3, s1: float, amp: float, s2: float,
    max_em: float, fresnel_pow: float, val_name: str, soot_crown: float = 0.0, tip_erode: bool = False, root_fade: bool = False,
) -> bpy.types.Material:
    """Turbulent 2-stage domain-warped AgX molten flame with longitudinal root alpha fade, UV tip erosion & soot crown."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, root, scale)
    turb = domain_warped_noise(nt, o_vec, s1, amp, s2, detail=7.5, rough=0.66, dist=1.55)
    t_mix = mix_n(nt, "FLOAT", 0.30, 0.5, 0.5, a_sock=turb, b_sock=noise(nt, o_vec, s2 * 2.1, detail=5.5, rough=0.62, dist=0.80).outputs["Fac"])
    t_use, tip_ramp, edge_fade = t_mix, None, _facing_core_mask(nt, 0.45, fresnel_pow)
    if tip_erode or root_fade:
        uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
        if root_fade:
            edge_fade = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, sep_uv.outputs["X"], 0.0, 0.05, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        if tip_erode:
            tip_ramp = map_range(nt, sep_uv.outputs["Y"], 0.36, 0.98, 0.0, 1.0, "SMOOTHSTEP")
            t_use = math_n(nt, "SUBTRACT", t_mix, math_n(nt, "MULTIPLY", tip_ramp, v1=0.56), clamp=True)
    fire_fac = map_range(nt, t_use, 0.26 if soot_crown > 0.0 else 0.22, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    c_mid = mix_n(nt, "RGBA", map_range(nt, t_use, 0.28, 0.54, 0.0, 1.0, "SMOOTHSTEP"),
                  CRIMSON_EDGE if soot_crown > 0.0 else AMBER_DEEP, AMBER_DEEP if soot_crown > 0.0 else AMBER_GOLD)
    c_hot = mix_n(nt, "RGBA", map_range(nt, t_use, 0.52, 0.84, 0.0, 1.0, "SMOOTHSTEP"),
                  AMBER_DEEP, AMBER_GOLD if soot_crown > 0.0 else AMBER_HOT, a_sock=c_mid)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, float(max_em)
    em_str = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_fac, edge_fade, clamp=True), val.outputs[0])
    if soot_crown <= 0.0:
        sil_alpha = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, t_use, 0.20, 0.58, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        _wire_alpha_emission(nt, c_hot, em_str, sil_alpha, out)
        return mat

    geom, sep_n = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    crown_z = map_range(nt, sep_n.outputs["Z"], 0.34, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    if tip_ramp is not None:
        crown_z = math_n(nt, "MAXIMUM", crown_z, map_range(nt, tip_ramp, 0.15, 0.85, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_fac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", crown_z, map_range(nt, t_mix, 0.22, 0.52, 1.0, 0.0, "SMOOTHSTEP"), clamp=True), v1=float(soot_crown), clamp=True)
    em, soot_bsdf = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(c_hot, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    set_bsdf(soot_bsdf, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    mx_fire = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(soot_fac, mx_fire.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx_fire.inputs[1]); nt.links.new(soot_bsdf.outputs["BSDF"], mx_fire.inputs[2])
    sil_alpha = math_n(nt, "MULTIPLY", edge_fade, math_n(nt, "MAXIMUM", map_range(nt, t_use, 0.24, 0.62, 0.0, 1.0, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", soot_fac, v1=0.72, clamp=True), clamp=True), clamp=True)
    tr, mx_out = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sil_alpha, mx_out.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_out.inputs[1]); nt.links.new(mx_fire.outputs["Shader"], mx_out.inputs[2])
    shadow_bypass(nt, mx_out.outputs["Shader"], out)
    return mat


def _build_spark_amber(vfx_root: Any) -> bpy.types.Material:
    """Molten orange-amber micro-embers (`(1.0,0.34,0.008)->(1.0,0.56,0.018)`, `Strength=8.5..14.0`, ZERO white laser bolts!)."""
    mat, nt, out = new_mat("Mat_FT_Spark_Amber")
    n = noise(nt, obj_vec(nt, vfx_root), 42.0, detail=4.0, rough=0.55).outputs["Fac"]
    col = mix_n(nt, "RGBA", map_range(nt, n, 0.22, 0.76, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.008, 1.0), (1.0, 0.56, 0.018, 1.0))
    str_s = map_range(nt, n, 0.18, 0.82, 8.5, 14.0)
    _wire_alpha_emission(nt, col, str_s, _facing_core_mask(nt, 0.38, 1.25), out)
    return mat


def _build_soot_wisp(vfx_root: Any) -> bpy.types.Material:
    """Billowing dark volcanic-charcoal soot wisps rising above burning napalm."""
    mat, nt, out = new_mat("Mat_FT_Soot_Wisp")
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.2, 1.4, 0.85)), 3.8, 0.15, 11.0, detail=6.5, rough=0.64, dist=1.20)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.2, clamp=True), map_range(nt, wisp, 0.24, 0.74, 0.0, 0.78, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02), (("Sheen Weight",), 0.0)))
    tr, mix1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    shadow_bypass(nt, mix1.outputs["Shader"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 10 AgX-Punchy, 100% feathered & shadow-bypassed VFX shaders for Episode #09."""
    pack_root = pick_root(local_roots, "backpack", "tank", "vfx", "hero")
    vfx_root = pick_root(local_roots, "vfx", "wand", "hero")
    wall_root = pick_root(local_roots, "wall", "vfx", "env", "hero")
    return {
        "n2_sphere_mist": _build_n2_sphere_mist(pack_root),
        "nitrogen_flow": _build_nitrogen_flow(pack_root),
        "zero_o2_seal": _build_zero_o2_seal(pack_root),
        "flare_ring": _build_flare_ring(vfx_root),
        "splash_gel": _build_splash_gel(wall_root),
        "burning_gel_core": _build_agx_fire_shader(
            "Mat_FT_Burning_Gel_Core", vfx_root, (0.75, 2.0, 2.0), 4.2, 0.12, 11.5, 12.0, 1.65, "Gel_Core_Fire_Strength", soot_crown=0.0, tip_erode=True, root_fade=True,
        ),
        "burning_gel_rope": _build_agx_fire_shader(
            "Mat_FT_Burning_Gel_Rope", vfx_root, (0.55, 1.7, 1.7), 3.8, 0.14, 10.0, 7.5, 2.35, "Gel_Rope_Fire_Strength", soot_crown=0.44, tip_erode=False, root_fade=True,
        ),
        "splash_fire": _build_agx_fire_shader(
            "Mat_FT_Splash_Fire", wall_root, (1.8, 1.8, 1.0), 4.4, 0.15, 12.0, 9.5, 2.35, "Splash_Fire_Strength", soot_crown=0.62, tip_erode=True, root_fade=False,
        ),
        "spark_amber": _build_spark_amber(vfx_root),
        "soot_wisp": _build_soot_wisp(vfx_root),
    }
