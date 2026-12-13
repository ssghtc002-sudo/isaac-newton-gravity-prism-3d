"""sub_mat_vfx.py — Blender 5.3 Node Helpers & @zackdfilms Highlight / Ocean VFX Shaders (Episode #15, <= 340 lines).

100% own-local-space (`coord_object=None`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
2-stage domain-warped organic 3D `Noise` (ZERO Voronoi, ZERO VolumePrincipled haze blobs), and 100% Shadow Bypass.
"""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
import sub_contract as C

RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
DARK_SHEEN: RGBA = (0.04, 0.05, 0.06, 1.0)
DARK_SPEC: RGBA = (0.14, 0.17, 0.21, 1.0)
CYAN_VENT, GOLD_VENT, EMERALD_FLOOD = (0.12, 0.88, 1.0, 1.0), (1.0, 0.68, 0.10, 1.0), (0.04, 0.94, 0.68, 1.0)
SEA_DEEP, SEA_TURQ, FOAM_WHITE = (0.010, 0.125, 0.220, 1.0), (0.06, 0.46, 0.58, 1.0), (0.94, 0.98, 1.0, 1.0)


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
    if local_root is not None: tc.object = local_root
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    setattr(mx.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, mx.inputs[0])
    nt.links.new(a_sock, mx.inputs[ia]) if a_sock is not None else setattr(mx.inputs[ia], "default_value", a)
    nt.links.new(b_sock, mx.inputs[ib]) if b_sock is not None else setattr(mx.inputs[ib], "default_value", b)
    return mx.outputs[io]


def domain_warp_noise(nt: Any, vec_sock: Any, warp_scale: float, warp_amp: float, main_scale: float, detail: float = 7.5, rough: float = 0.62) -> Any:
    """2-stage domain-warped 3D organic Noise (ZERO Voronoi cellular/giraffe artifacts)."""
    w1 = noise(nt, vec_sock, warp_scale, detail=4.5, rough=0.55)
    off = vmath(nt, "SUBTRACT", w1.outputs["Color"], vec1=(0.5, 0.5, 0.5))
    return noise(nt, vmath(nt, "ADD", vec_sock, vmath(nt, "SCALE", off, scale=warp_amp)), main_scale, detail=detail, rough=rough, dist=0.22).outputs["Fac"]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, dist: float = 0.002) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(dist)
    nt.links.new(height_sock, bmp.inputs["Height"])
    if bsdf is not None: nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return bmp.outputs["Normal"]


def shadow_bypass(nt: Any, shader_sock: Any, out_node: Any) -> None:
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out_node.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, active_shader: Any, out_node: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(active_shader, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out_node)


def _pulse_value(nt: Any, name: str, win_list: tuple[tuple[int, int, float], ...]) -> Any:
    nv = nt.nodes.new("ShaderNodeValue"); nv.name = name; sock = nv.outputs[0]
    kfs: dict[int, float] = {1: 1.0, C.TOTAL_FRAMES: 1.0}
    for f0, f1, hz in win_list:
        for f in range(f0, f1 + 1, 8): kfs[f] = 1.05 + 0.38 * math.sin(2.0 * math.pi * hz * ((f - f0) / float(C.FPS)))
    for f, v in sorted(kfs.items()): sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(f))
    return sock


def _build_seawater_fill() -> bpy.types.Material:
    mat, nt, bsdf, out = new_mat("Mat_VFX_SeawaterFill", principled=True)
    turb = domain_warp_noise(nt, obj_vec(nt, None, (0.55, 0.55, 0.55)), 0.90, 0.42, 2.8, detail=7.5, rough=0.60)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None, None), sep.inputs["Vector"])
    crest = map_range(nt, math_n(nt, "ADD", sep.outputs["Z"], map_range(nt, turb, 0.14, 0.86, -0.50, 0.44)), 5.88, 6.56, 0.0, 1.0, "SMOOTHSTEP")
    water_c = mix_n(nt, "RGBA", map_range(nt, turb, 0.25, 0.82, 0.0, 1.0, "SMOOTHSTEP"), SEA_DEEP, SEA_TURQ)
    nt.links.new(mix_n(nt, "RGBA", crest, SEA_TURQ, FOAM_WHITE, a_sock=water_c), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", crest, 0.06, 0.20), bsdf.inputs["Roughness"])
    add_bump(nt, turb, bsdf, 0.54, 0.062)
    nt.links.new(mix_n(nt, "RGBA", crest, (0.04, 0.44, 0.56, 1.0), (0.62, 0.98, 1.0, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(mix_n(nt, "FLOAT", crest, 0.34, 1.45), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.36), (("Coat Weight",), 0.24), (("Coat Roughness",), 0.08)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    base_a = map_range(nt, lw.outputs["Facing"], 0.0, 0.95, 0.72, 0.92, "SMOOTHSTEP")
    mix_transparent(nt, mix_n(nt, "FLOAT", crest, 0.74, 0.96, a_sock=base_a), bsdf.outputs["BSDF"], out)
    return mat


def _uv_envelope(nt: Any, noise_sock: Any, four_side: bool = False) -> Any:
    """Noise-eroded axial UV-V envelope `smoothstep(0,0.16,v)*(1-smoothstep(0.42,0.95,v))` (+ optional 4-side U feather)."""
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    v_erode = math_n(nt, "ADD", sep.outputs["Y"], map_range(nt, noise_sock, 0.14, 0.86, -0.18, 0.24))
    env = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, v_erode, 0.42, 0.95, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    if not four_side: return env
    u_erode = math_n(nt, "ADD", sep.outputs["X"], map_range(nt, noise_sock, 0.14, 0.86, -0.14, 0.14))
    u_env = math_n(nt, "MULTIPLY", map_range(nt, u_erode, 0.04, 0.24, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u_erode, 0.76, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    return math_n(nt, "MULTIPLY", env, u_env, clamp=True)


def _build_foam_plume(
    name: str, scale: VEC3, w_sc: float, w_amp: float, m_sc: float, col_lo: RGBA, col_hi: RGBA,
    em_col: RGBA, em_str: float, a_lo: float, a_hi: float, four_side: bool = False,
    facing_pow: float = 2.4, noise_lo: float = 0.36, rough: float = 0.22, coat: float = 0.55, spec: float = 0.46,
) -> bpy.types.Material:
    """Crisp wispy domain-warped sea-foam / spray plume: SSS=0, tunable Facing power, noise erosion & wet sheen."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    foam = domain_warp_noise(nt, obj_vec(nt, None, scale), w_sc, w_amp, m_sc, detail=9.5, rough=0.72)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, foam, 0.26, 0.76, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi), bsdf.inputs["Base Color"])
    add_bump(nt, foam, bsdf, 0.72, 0.055)
    set_bsdf(bsdf, ((("Roughness",), rough), (("Specular IOR Level",), spec), (("Coat Weight",), coat), (("Coat Roughness",), 0.12), (("Subsurface Weight",), 0.0), (("Emission Color",), em_col), (("Emission Strength",), em_str)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.32
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=facing_pow, clamp=True)
    raw_a = math_n(nt, "MULTIPLY", core, map_range(nt, foam, noise_lo, 0.76, a_lo, min(a_hi, 0.92), "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", raw_a, _uv_envelope(nt, foam, four_side=four_side), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_spray_bubble() -> bpy.types.Material:
    """High-IOR refractive translucent white-cyan micro-bubble & sea-spray droplet shader."""
    mat, nt, bsdf, out = new_mat("Mat_VFX_SprayBubble", principled=True)
    sh = domain_warp_noise(nt, obj_vec(nt, None, (2.6, 2.6, 2.6)), 1.0, 0.30, 3.8, detail=5.0, rough=0.55)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, sh, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.78, 0.95, 1.0, 1.0), (0.98, 0.995, 1.0, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.025), (("IOR",), 1.40), (("Transmission Weight", "Transmission"), 0.78), (("Specular IOR Level",), 0.82), (("Coat Weight",), 0.96), (("Coat Roughness",), 0.02), (("Subsurface Weight",), 0.0), (("Emission Color",), (0.86, 0.97, 1.0, 1.0)), (("Emission Strength",), 0.14)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    alpha = math_n(nt, "MULTIPLY", map_range(nt, lw.outputs["Facing"], 0.05, 0.85, 0.32, 0.88, "SMOOTHSTEP"), map_range(nt, sh, 0.16, 0.85, 0.62, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out)
    return mat


def _build_expel_bubble_plume() -> bpy.types.Material:
    """Translucent refractive bubbly air-water exhaust plume with Fresnel bubble-foam edges (ZERO cotton blobs!)."""
    mat, nt, bsdf, out = new_mat("Mat_VFX_ExpelBubblePlume", principled=True)
    froth = domain_warp_noise(nt, obj_vec(nt, None, (1.45, 1.45, 0.65)), 1.35, 0.55, 5.4, detail=9.5, rough=0.70)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.38
    rim = map_range(nt, lw.outputs["Facing"], 0.14, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    foam_mix = map_range(nt, math_n(nt, "MAXIMUM", rim, map_range(nt, froth, 0.42, 0.80, 0.0, 0.85, "SMOOTHSTEP"), clamp=True), 0.15, 0.92, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", foam_mix, (0.52, 0.90, 1.0, 1.0), (0.96, 0.99, 1.0, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", foam_mix, 0.05, 0.24), bsdf.inputs["Roughness"])
    nt.links.new(mix_n(nt, "FLOAT", foam_mix, 0.82, 0.28), bsdf.inputs["Transmission Weight"])
    add_bump(nt, froth, bsdf, 0.62, 0.048)
    set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.72), (("Coat Weight",), 0.88), (("Coat Roughness",), 0.04), (("Emission Color",), (0.64, 0.95, 1.0, 1.0)), (("Emission Strength",), 0.22)))
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.35, clamp=True)
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "MAXIMUM", math_n(nt, "MULTIPLY", core, v1=0.42), math_n(nt, "MULTIPLY", rim, v1=0.62), clamp=True), map_range(nt, froth, 0.34, 0.78, 0.10, 0.56, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", raw_a, _uv_envelope(nt, froth, four_side=False), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_streak_jet(name: str, scale: VEC3, col_lo: RGBA, col_hi: RGBA, em_rng: tuple[float, float], em_fac: float, a_rng: tuple[float, float], f_pow: float = 1.65) -> bpy.types.Material:
    """Z-stretched turbulent swirling air-blast / seawater-inflow vortex stream with shadow bypass."""
    mat, nt, out = new_mat(name)
    streak = domain_warp_noise(nt, obj_vec(nt, None, scale), 1.05, 0.50, 3.4, detail=8.5, rough=0.68)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=f_pow, clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, streak, 0.26, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    nt.links.new(col, gl.inputs["Color"]); gl.inputs["Roughness"].default_value = 0.08
    nt.links.new(add_bump(nt, streak, None, 0.48, 0.042), gl.inputs["Normal"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(map_range(nt, streak, 0.24, 0.86, em_rng[0], em_rng[1]), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = em_fac
    nt.links.new(gl.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    raw_a = math_n(nt, "MULTIPLY", core, map_range(nt, streak, 0.32, 0.80, a_rng[0], a_rng[1], "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", raw_a, _uv_envelope(nt, streak, four_side=False), clamp=True), ms.outputs["Shader"], out)
    return mat


def _build_pulse_highlight(name: str, core_c: RGBA, rim_c: RGBA, em_lo: float, em_hi: float, a_lo: float, a_hi: float, wins: tuple[tuple[int, int, float], ...]) -> bpy.types.Material:
    """Unmistakable `@zackdfilms` glowing Fresnel + animated heartbeat highlight shader (shadow bypassed)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    shimmer = domain_warp_noise(nt, obj_vec(nt, None, (1.1, 1.1, 1.1)), 1.0, 0.25, 2.4, detail=4.5, rough=0.50)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = map_range(nt, lw.outputs["Facing"], 0.08, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", rim, core_c, rim_c)
    pulse = _pulse_value(nt, f"{name}_Pulse", wins)
    nt.links.new(col, bsdf.inputs["Base Color"]); nt.links.new(col, bsdf.inputs["Emission Color"])
    em_base = math_n(nt, "MULTIPLY", map_range(nt, rim, 0.0, 1.0, em_lo, em_hi), map_range(nt, shimmer, 0.2, 0.8, 0.88, 1.15))
    nt.links.new(math_n(nt, "MULTIPLY", em_base, pulse), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Metallic",), 0.35), (("Roughness",), 0.14), (("Specular IOR Level",), 0.62), (("Coat Weight",), 0.45), (("Sheen Tint",), DARK_SHEEN)))
    mix_transparent(nt, map_range(nt, rim, 0.0, 1.0, a_lo, a_hi, "SMOOTHSTEP"), bsdf.outputs["BSDF"], out)
    return mat


def _build_hydro_flow() -> bpy.types.Material:
    """Luminous electric-cyan 3D hydrodynamic wingtip vortex ribbons trailing off the -22 deg diving plane."""
    mat, nt, out = new_mat("Mat_VFX_HydroFlow")
    flow = domain_warp_noise(nt, obj_vec(nt, None, (0.28, 1.3, 1.3)), 0.85, 0.30, 2.8, detail=6.0, rough=0.56)
    col = mix_n(nt, "RGBA", map_range(nt, flow, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.04, 0.82, 1.0, 1.0), (0.52, 0.98, 1.0, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(map_range(nt, flow, 0.18, 0.84, 1.40, 2.60), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, flow, 0.20, 0.74, 0.26, 0.72, "SMOOTHSTEP"), _uv_envelope(nt, flow, four_side=True), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Official in-world marking `GOYAL S MO SSN-01` neutral matte naval tactical stencil paint."""
    mat, nt, bsdf, _ = new_mat("Mat_Sub_StencilBrand", principled=True)
    wear = domain_warp_noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 1.6, 0.22, 4.2, detail=6.0, rough=0.64)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wear, 0.28, 0.82, 0.0, 0.18), (0.85, 0.87, 0.85, 1.0), (0.58, 0.61, 0.60, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, wear, bsdf, 0.12, 0.0005)
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Roughness",), 0.56), (("Specular IOR Level",), 0.28), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.04), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight",), 0.14), (("Coat Roughness",), 0.22)))
    return mat


def _build_air_pocket_glow() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_VFX_AirPocketGlow")
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_breach_crater_water() -> bpy.types.Material:
    """Smooth high-detail Atlantic breach crater wave with radial V-feathering (ZERO radial U seam!) & micro-ripples."""
    mat, nt, bsdf, out = new_mat("Mat_VFX_BreachCraterWater", principled=True)
    vec = obj_vec(nt, None, (0.16, 0.16, 0.16))
    turb = domain_warp_noise(nt, vec, 1.15, 0.52, 4.8, detail=10.0, rough=0.72)
    fine = noise(nt, vec, 28.0, detail=8.5, rough=0.68).outputs["Fac"]
    h_mix = mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=turb, b_sock=fine)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    crest = map_range(nt, math_n(nt, "ADD", sep.outputs["Y"], map_range(nt, turb, 0.18, 0.82, -0.28, 0.32)), 0.32, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", crest, (0.003, 0.028, 0.062, 1.0), FOAM_WHITE), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", crest, 0.07, 0.36), bsdf.inputs["Roughness"])
    add_bump(nt, h_mix, bsdf, 0.82, 0.085)
    set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.52), (("Coat Weight",), 0.42), (("Coat Roughness",), 0.08)))
    env = _uv_envelope(nt, turb, four_side=False)
    mix_transparent(nt, math_n(nt, "MULTIPLY", env, mix_n(nt, "FLOAT", crest, 0.62, 0.90), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_breach_runoff() -> bpy.types.Material:
    """Thin frothy organic cascading runoff sheets tearing off wet breaching hull (ZERO boxy curtains!)."""
    mat, nt, bsdf, out = new_mat("Mat_VFX_BreachRunoff", principled=True)
    streaks = domain_warp_noise(nt, obj_vec(nt, None, (0.65, 0.65, 0.18)), 1.25, 0.56, 4.8, detail=9.5, rough=0.72)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, streaks, 0.32, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.58, 0.86, 0.96, 1.0), (0.98, 0.995, 1.0, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, streaks, bsdf, 0.58, 0.042)
    set_bsdf(bsdf, ((("Roughness",), 0.24), (("IOR",), 1.333), (("Transmission Weight", "Transmission"), 0.42), (("Specular IOR Level",), 0.42), (("Coat Weight",), 0.35), (("Coat Roughness",), 0.12), (("Emission Color",), (0.86, 0.96, 1.0, 1.0)), (("Emission Strength",), 0.14)))
    lace = map_range(nt, streaks, 0.44, 0.80, 0.0, 0.86, "SMOOTHSTEP")
    mix_transparent(nt, math_n(nt, "MULTIPLY", lace, _uv_envelope(nt, streaks, four_side=True), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all own-local-space (`coord_object=None`), shadow-bypassed submarine VFX, highlight & stencil shaders."""
    _ = local_roots
    return {
        "seawater_fill": _build_seawater_fill(),
        "air_bubble_foam": _build_foam_plume("Mat_VFX_AirBubbleFoam", (1.15, 1.15, 0.72), 1.45, 0.60, 5.6, (0.84, 0.92, 0.96, 1.0), (1.0, 0.99, 0.96, 1.0), (0.94, 0.97, 1.0, 1.0), 0.30, 0.06, 0.88, four_side=False, facing_pow=1.75, noise_lo=0.32),
        "expel_bubble_plume": _build_expel_bubble_plume(),
        "hp_air_blast": _build_streak_jet("Mat_VFX_HPAirBlast", (1.15, 1.15, 0.24), (0.98, 0.74, 0.32, 1.0), (1.0, 0.96, 0.84, 1.0), (1.10, 2.5), 0.48, (0.06, 0.58)),
        "breach_spray": _build_foam_plume("Mat_VFX_BreachSpray", (0.72, 0.72, 0.58), 1.35, 0.62, 5.8, (0.62, 0.86, 0.96, 1.0), (0.98, 0.995, 1.0, 1.0), (0.86, 0.96, 1.0, 1.0), 0.18, 0.04, 0.86, four_side=True, facing_pow=1.55, noise_lo=0.38, rough=0.34, coat=0.22, spec=0.32),
        "waterline_foam": _build_foam_plume("Mat_VFX_WaterlineFoam", (0.55, 0.55, 0.55), 1.30, 0.58, 5.2, (0.68, 0.88, 0.96, 1.0), (0.96, 0.99, 1.0, 1.0), (0.82, 0.94, 1.0, 1.0), 0.10, 0.0, 0.82, four_side=False, facing_pow=0.45, noise_lo=0.42, rough=0.58, coat=0.0, spec=0.14),
        "breach_runoff": _build_breach_runoff(),
        "spray_bubble": _build_spray_bubble(),
        "vent_highlight": _build_pulse_highlight("Mat_VFX_VentHighlight", CYAN_VENT, GOLD_VENT, 1.8, 3.6, 0.24, 0.88, ((480, 680, 1.6), (1300, 1480, 1.4))),
        "hl_amber": _build_pulse_highlight("Mat_VFX_HL_Amber", (1.0, 0.44, 0.02, 1.0), (1.0, 0.76, 0.14, 1.0), 1.8, 3.8, 0.22, 0.88, ((475, 785, 1.8), (1540, 1620, 1.8))),
        "hl_rim_amber": _build_pulse_highlight("Mat_VFX_HL_RimAmber", (1.0, 0.42, 0.02, 1.0), (1.0, 0.72, 0.12, 1.0), 1.0, 3.0, 0.05, 0.86, ((1295, 1482, 1.5), (1545, 1752, 2.0))),
        "hl_arrow_orange": _build_pulse_highlight("Mat_VFX_HL_ArrowOrange", (1.0, 0.30, 0.006, 1.0), (1.0, 0.46, 0.015, 1.0), 4.0, 5.4, 0.92, 0.98, ((185, 788, 1.8), (1305, 1480, 1.5), (1645, 1752, 2.0))),
        "hl_arrow_cyan": _build_pulse_highlight("Mat_VFX_HL_ArrowCyan", (0.01, 0.88, 1.0, 1.0), (0.48, 1.0, 1.0, 1.0), 3.8, 5.6, 0.90, 0.98, ((818, 1030, 1.7), (1305, 1480, 1.5), (1645, 1752, 2.0))),
        "hl_grate_rim": _build_pulse_highlight("Mat_VFX_HL_GrateRim", (0.04, 0.94, 1.0, 1.0), (1.0, 0.70, 0.10, 1.0), 2.8, 5.2, 0.52, 0.96, ((815, 1030, 1.7),)),
        "hl_emerald": _build_pulse_highlight("Mat_VFX_HL_Emerald", EMERALD_FLOOD, (0.52, 1.0, 0.94, 1.0), 2.6, 5.2, 0.42, 0.92, ((815, 1030, 1.7),)),
        "hl_cyan_gold": _build_pulse_highlight("Mat_VFX_HL_CyanGold", (0.12, 0.92, 1.0, 1.0), (1.0, 0.82, 0.20, 1.0), 2.0, 4.2, 0.18, 0.86, ((1545, 1752, 2.2),)),
        "water_meniscus": _build_pulse_highlight("Mat_VFX_WaterMeniscus", (0.28, 0.92, 1.0, 1.0), (0.94, 1.0, 1.0, 1.0), 2.4, 4.2, 0.72, 0.96, ((185, 1030, 1.0), (1540, 1750, 1.8))),
        "breach_crater_water": _build_breach_crater_water(),
        "hydro_flow": _build_hydro_flow(),
        "stencil_brand": _build_stencil_brand(),
        "seawater_jet": _build_streak_jet("Mat_VFX_SeawaterJet", (1.35, 1.35, 0.30), (0.06, 0.78, 0.94, 1.0), (0.72, 0.99, 1.0, 1.0), (0.65, 1.65), 0.36, (0.04, 0.46), f_pow=2.15),
        "air_pocket_glow": _build_air_pocket_glow(),
    }
