"""catapult_mat_vfx.py — Blender 5.3 Node Helpers & Shadow-Bypassed VFX Shaders (Ep #16, <= 340 lines).

100% local-space (`TexCoord.Object`, `coord_object=None`), Blender 5.3 safe `ShaderNodeMix`
(`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise`
(ZERO `Voronoi(DISTANCE_TO_EDGE)`, ZERO `ShaderNodeVolumePrincipled`), AgX molten amber-gold,
and 100% `LightPath.Is Shadow Ray -> Transparent BSDF` bypass on all transparent/VFX shaders.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
SPARK_AMBER: RGBA = (1.0, 0.34, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_CORE: RGBA = (1.0, 0.90, 0.36, 1.0)
MACH_BLUE: RGBA = (0.34, 0.48, 1.00, 1.0)
MACH_VIOLET: RGBA = (0.58, 0.34, 1.00, 1.0)
DIEGETIC_CYAN: RGBA = (0.14, 0.84, 0.96, 1.0)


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
            if nm in bsdf.inputs:
                inp = bsdf.inputs[nm]
                if hasattr(inp, "default_value"):
                    dv = inp.default_value
                    inp.default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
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


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe ShaderNodeMix (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, clamp
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    nt.links.new(a_sock, mx.inputs[ia]) if a_sock is not None else setattr(mx.inputs[ia], "default_value", a_val)
    nt.links.new(b_sock, mx.inputs[ib]) if b_sock is not None else setattr(mx.inputs[ib], "default_value", b_val)
    return mx.outputs[io]


def domain_warp_noise(nt: Any, vec_sock: Any, warp_scale: float, warp_amp: float, main_scale: float, detail: float = 6.0, rough: float = 0.58) -> Any:
    """2-stage domain-warped organic 3D Noise turbulence (ZERO Voronoi giraffe webs)."""
    n1 = noise(nt, vec_sock, warp_scale, detail=4.0, rough=0.55)
    warped = vmath(nt, "ADD", vec_sock, vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1.outputs["Color"], vec1=(0.5, 0.5, 0.5)), scale=warp_amp))
    return noise(nt, warped, main_scale, detail=detail, rough=rough).outputs["Fac"]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.0015) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return bmp.outputs["Normal"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so glass/VFX never cast dark shadows."""
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, shader_sock: Any, out: Any, *, shadow_clear: bool = True) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if shadow_clear:
        lp = nt.nodes.new("ShaderNodeLightPath")
        eff_a = math_n(nt, "MULTIPLY", alpha_sock, math_n(nt, "SUBTRACT", v0=1.0, s1=lp.outputs["Is Shadow Ray"], clamp=True), clamp=True)
        nt.links.new(eff_a, ms.inputs["Fac"])
    else:
        nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1])
    nt.links.new(shader_sock, ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def _edge_feather(nt: Any, blend: float = 0.42, power: float = 1.65) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def _axial_uv_fade(nt: Any, in_hi: float = 0.22, out_lo: float = 0.78) -> Any:
    """Smooth 0->1->0 axial fade along mesh UV.x so steam/wash plumes vanish cleanly at both ends."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    return math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, in_hi, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u, out_lo, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)


def _build_afterburner_plume() -> bpy.types.Material:
    """Translucent electric blue-violet outer shear flame + molten amber-gold Mach shock-diamond core (zero peach fill)."""
    mat, nt, out = new_mat("Mat_Cat_AfterburnerPlume")
    vec = obj_vec(nt, None, (1.0, 1.0, 1.0))
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", sep.outputs["X"], v1=-1.0)
    rad = math_n(nt, "SQRT", math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    turb = domain_warp_noise(nt, obj_vec(nt, None, (0.55, 2.4, 2.4)), 1.6, 0.38, 3.8, detail=5.0, rough=0.58)
    fade_in = map_range(nt, ax, 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP")
    fade_out = map_range(nt, ax, 1.55, 4.35, 1.0, 0.0, "SMOOTHSTEP")
    ax_env = math_n(nt, "MULTIPLY", fade_in, fade_out, clamp=True)
    phase = math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", math_n(nt, "ADD", ax, map_range(nt, turb, 0.0, 1.0, -0.05, 0.05)), v1=9.8), math_n(nt, "MULTIPLY", rad, v1=4.2))
    cos_pos = math_n(nt, "MAXIMUM", math_n(nt, "COSINE", phase), v1=0.0)
    ctr_mask = math_n(nt, "MULTIPLY", map_range(nt, rad, 0.0, 0.28, 1.0, 0.0, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", fade_in, map_range(nt, ax, 0.10, 3.80, 1.0, 0.0, "SMOOTHSTEP")), clamp=True)
    diamond = math_n(nt, "MULTIPLY", math_n(nt, "POWER", cos_pos, v1=10.5, clamp=True), ctr_mask, clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    shear_rim = map_range(nt, lw.outputs["Facing"], 0.18, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    core_c = mix_n(nt, "RGBA", map_range(nt, turb, 0.26, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    shear_c = mix_n(nt, "RGBA", shear_rim, AMBER_GOLD, MACH_VIOLET, a_sock=core_c)
    mach_c = mix_n(nt, "RGBA", map_range(nt, rad, 0.18, 0.42, 0.0, 0.72, "SMOOTHSTEP"), AMBER_GOLD, MACH_BLUE, a_sock=shear_c)
    hot_c = mix_n(nt, "RGBA", diamond, AMBER_GOLD, (1.0, 0.96, 0.72, 1.0), a_sock=mach_c)
    outer_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _edge_feather(nt, 0.44, 1.65), ax_env), map_range(nt, turb, 0.24, 0.82, 0.16, 0.50, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "ADD", outer_a, math_n(nt, "MULTIPLY", diamond, v1=0.90), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(hot_c, em.inputs["Color"])
    nt.links.new(math_n(nt, "ADD", v0=16.0, s1=math_n(nt, "MULTIPLY", diamond, v1=78.0)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out, shadow_clear=True)
    return mat


def _build_afterburner_core() -> bpy.types.Material:
    """Blazing centerline Mach shock-diamond chain with electric blue-violet rim & incandescent gold peaks."""
    mat, nt, out = new_mat("Mat_Cat_AfterburnerCore")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None, (1.0, 1.0, 1.0)), sep.inputs["Vector"])
    ax = math_n(nt, "MULTIPLY", sep.outputs["X"], v1=-1.0)
    ax_env = math_n(nt, "MULTIPLY", map_range(nt, ax, 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, ax, 1.15, 2.45, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    cos_pos = math_n(nt, "MAXIMUM", math_n(nt, "COSINE", math_n(nt, "MULTIPLY", ax, v1=9.8)), v1=0.0)
    diamond = math_n(nt, "POWER", cos_pos, v1=9.5, clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _edge_feather(nt, 0.36, 1.30), ax_env), map_range(nt, diamond, 0.0, 1.0, 0.28, 0.96), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    base_c = mix_n(nt, "RGBA", map_range(nt, diamond, 0.06, 0.55, 0.0, 1.0, "SMOOTHSTEP"), MACH_BLUE, AMBER_GOLD)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, diamond, 0.45, 1.0, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, (1.0, 0.97, 0.76, 1.0), a_sock=base_c), em.inputs["Color"])
    nt.links.new(math_n(nt, "ADD", v0=22.0, s1=math_n(nt, "MULTIPLY", diamond, v1=82.0)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out, shadow_clear=True)
    return mat


def _build_mach_diamond_node() -> bpy.types.Material:
    """Discrete glowing supersonic Mach shock-diamond bicone (incandescent white-gold core + Mach-blue Fresnel rim)."""
    mat, nt, out = new_mat("Mat_Cat_MachDiamondNode")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.36
    core_f = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core_f, 0.12, 0.78, 0.0, 1.0, "SMOOTHSTEP"), MACH_VIOLET, (1.0, 0.96, 0.74, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(map_range(nt, core_f, 0.0, 1.0, 26.0, 92.0), em.inputs["Strength"])
    mix_transparent(nt, map_range(nt, core_f, 0.05, 0.95, 0.14, 0.92, "SMOOTHSTEP"), em.outputs["Emission"], out, shadow_clear=True)
    return mat


def _build_jbd_blast_wash() -> bpy.types.Material:
    """Turbulent 3D domain-warped scorching flame tongues roaring up the 48-deg JBD face (zero flat sheet)."""
    mat, nt, out = new_mat("Mat_Cat_JbdBlastWash")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep_uv.inputs["Vector"])
    u, v = sep_uv.outputs["X"], sep_uv.outputs["Y"]
    eu = math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u, 0.42, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    ev = math_n(nt, "MULTIPLY", map_range(nt, v, 0.04, 0.28, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, v, 0.72, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    tongue = domain_warp_noise(nt, obj_vec(nt, None, (0.42, 1.65, 1.45)), 1.8, 0.58, 3.6, detail=6.0, rough=0.64)
    lick = domain_warp_noise(nt, obj_vec(nt, None, (0.85, 2.80, 2.20)), 2.4, 0.40, 5.4, detail=5.0, rough=0.62)
    flame_m = math_n(nt, "MULTIPLY", map_range(nt, tongue, 0.36, 0.80, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, lick, 0.28, 0.78, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    hot_zone = map_range(nt, u, 0.0, 0.38, 1.0, 0.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", eu, ev), math_n(nt, "MULTIPLY", flame_m, v1=0.68), clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    wash_c = mix_n(nt, "RGBA", map_range(nt, tongue, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", hot_zone, v1=0.62, clamp=True), AMBER_GOLD, AMBER_CORE, a_sock=wash_c), em.inputs["Color"])
    nt.links.new(math_n(nt, "ADD", map_range(nt, flame_m, 0.1, 0.9, 6.0, 26.0), math_n(nt, "MULTIPLY", hot_zone, v1=12.0)), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out, shadow_clear=True)
    return mat


def _build_steam_wispy(
    name: str, scale: VEC3, max_alpha: float, em_str: float, tint: RGBA, *,
    feather_pow: float = 2.4, feather_blend: float = 0.52, longitudinal_streak: bool = False,
) -> bpy.types.Material:
    """Airy Fresnel-feathered 3D catapult steam wisps (wide noise cutoff 0.36..0.78, zero bedsheet edges)."""
    mat, nt, out = new_mat(name)
    vec = obj_vec(nt, None, scale)
    wisp = domain_warp_noise(nt, vec, 1.35, 0.62, 2.5, detail=6.0, rough=0.64)
    lobe = domain_warp_noise(nt, vec, 2.80, 0.38, 5.2, detail=5.0, rough=0.62)
    cloud = math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, lobe, 0.28, 0.78, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    if longitudinal_streak:
        jet_v = obj_vec(nt, None, (scale[0] * 0.28, scale[1] * 2.40, scale[2] * 2.40))
        jet_s = map_range(nt, domain_warp_noise(nt, jet_v, 1.5, 0.45, 3.8, detail=5.0, rough=0.60), 0.34, 0.78, 0.22, 1.0, "SMOOTHSTEP")
        cloud = math_n(nt, "MULTIPLY", cloud, jet_s, clamp=True)
    env = math_n(nt, "MULTIPLY", _edge_feather(nt, feather_blend, feather_pow), _axial_uv_fade(nt, 0.16, 0.84), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cloud, env), v1=max_alpha, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = tint
    set_bsdf(bsdf, ((("Roughness",), 0.84), (("Metallic",), 0.0), (("IOR",), 1.04), (("Subsurface Weight", "Subsurface"), 0.52), (("Emission Color", "Emission"), tint), (("Emission Strength",), em_str)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat


def _build_water_brake_spray() -> bpy.types.Material:
    """Bright sunlit pure-white bow water-brake frothy spray (high-key aerated mist, zero dark grey smudge)."""
    mat, nt, out = new_mat("Mat_Cat_WaterBrakeSpray")
    foam = map_range(nt, domain_warp_noise(nt, obj_vec(nt, None, (1.4, 1.4, 1.4)), 2.0, 0.48, 5.8, detail=7.0, rough=0.66), 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    env = math_n(nt, "MULTIPLY", _edge_feather(nt, 0.48, 2.0), _axial_uv_fade(nt, 0.14, 0.84), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", foam, env), v1=0.46, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", foam, (0.90, 0.96, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.24), (("IOR",), 1.333), (("Subsurface Weight", "Subsurface"), 0.65), (("Coat Weight", "Clearcoat"), 0.72), (("Coat Roughness", "Clearcoat Roughness"), 0.08), (("Emission Color", "Emission"), (0.95, 0.98, 1.0, 1.0)), (("Emission Strength",), 0.65)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat


def _build_water_brake_water() -> bpy.types.Material:
    """Crystal-clear turbulent blue-white pressurized brake water (`Transmission=0.90`, crisp white cavitation streaks)."""
    mat, nt, out = new_mat("Mat_Cat_WaterBrakeWater")
    swirl = domain_warp_noise(nt, obj_vec(nt, None, (1.8, 2.8, 2.8)), 1.8, 0.44, 5.4, detail=6.0, rough=0.60)
    foam_m = map_range(nt, swirl, 0.58, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", foam_m, (0.48, 0.84, 0.96, 1.0), (0.98, 0.99, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", foam_m, 0.90, 0.22), bsdf.inputs["Transmission Weight"])
    nt.links.new(mix_n(nt, "FLOAT", foam_m, 0.035, 0.24), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("IOR",), 1.333), (("Coat Weight", "Clearcoat"), 0.85), (("Coat Roughness", "Clearcoat Roughness"), 0.02), (("Emission Color", "Emission"), (0.86, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.14)))
    add_bump(nt, swirl, bsdf, strength=0.34, distance=0.014)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_spark_amber() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_Cat_SparkAmber")
    flk = domain_warp_noise(nt, obj_vec(nt, None, (6.0, 6.0, 6.0)), 2.0, 0.30, 5.5, detail=4.0, rough=0.52)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, flk, 0.2, 0.85, 0.0, 1.0, "SMOOTHSTEP"), SPARK_AMBER, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(map_range(nt, flk, 0.0, 1.0, 16.0, 32.0), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Crisp neutral weathered naval stencil (`CAT-1 // GOYAL S MO`), matte off-white (zero neon)."""
    mat, nt, bsdf, _ = new_mat("Mat_Cat_StencilBrand", principled=True)
    grit = noise(nt, obj_vec(nt, None, (6.5, 6.5, 6.5)), 18.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grit, 0.25, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.68, 0.70, 0.72, 1.0), (0.94, 0.95, 0.97, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, grit, 0.0, 1.0, 0.70, 0.88), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Specular IOR Level", "Specular"), 0.32)))
    add_bump(nt, grit, bsdf, strength=0.14, distance=0.0012)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 100% local-space (`coord_object=None`) shadow-bypassed VFX shaders for Ep #16."""
    _ = local_roots
    return {
        "afterburner_plume": _build_afterburner_plume(),
        "afterburner_core": _build_afterburner_core(),
        "afterburner_diamond": _build_mach_diamond_node(),
        "jbd_blast_wash": _build_jbd_blast_wash(),
        "steam_plume": _build_steam_wispy("Mat_Cat_SteamPlume", (0.68, 1.12, 1.12), 0.28, 0.08, (0.96, 0.98, 1.0, 1.0), feather_pow=2.4, feather_blend=0.52),
        "steam_chamber_mist": _build_steam_wispy("Mat_Cat_SteamChamberMist", (1.25, 1.25, 1.25), 0.28, 0.14, (0.95, 0.98, 1.0, 1.0), feather_pow=2.2, feather_blend=0.52, longitudinal_streak=True),
        "steam_slot_puff": _build_steam_wispy("Mat_Cat_SteamSlotPuff", (1.65, 1.65, 1.65), 0.20, 0.06, (0.95, 0.98, 1.0, 1.0), feather_pow=2.6, feather_blend=0.56),
        "water_brake_spray": _build_water_brake_spray(),
        "water_brake_water": _build_water_brake_water(),
        "spark_amber": _build_spark_amber(),
        "stencil_brand": _build_stencil_brand(),
    }
