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
    n_bl = nt.nodes.new("ShaderNodeValue"); n_bl.name = "AirBlow_Churn_Fac"
    for bf, bv in ((1, 0.0), (1480, 0.0), (1535, 1.0), (1760, 1.0), (1770, 0.0), (C.TOTAL_FRAMES, 0.0)):
        n_bl.outputs[0].default_value = float(bv); n_bl.outputs[0].keyframe_insert("default_value", frame=bf)
    bl = n_bl.outputs[0]
    turb = domain_warp_noise(nt, obj_vec(nt, None, (0.55, 0.55, 0.55)), 0.90, 0.42, 2.8, detail=7.5, rough=0.60)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None, None), sep.inputs["Vector"])
    crest = map_range(nt, math_n(nt, "ADD", sep.outputs["Z"], map_range(nt, turb, 0.14, 0.86, -0.50, 0.44)), 5.88, 6.56, 0.0, 1.0, "SMOOTHSTEP")
    # Unmistakable luminous glowing cyan seawater during BOTH flooding AND emergency blow
    water_c_old = mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.36, 0.56, 1.0), (0.14, 0.84, 0.98, 1.0))
    water_c_deep = mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.30, 0.48, 1.0), (0.14, 0.78, 0.96, 1.0))
    water_c = mix_n(nt, "RGBA", bl, SEA_DEEP, SEA_DEEP, a_sock=water_c_old, b_sock=water_c_deep)
    nt.links.new(mix_n(nt, "RGBA", crest, SEA_TURQ, FOAM_WHITE, a_sock=water_c), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", crest, 0.04, 0.26), bsdf.inputs["Roughness"])
    add_bump(nt, turb, bsdf, 0.64, 0.068)
    em_old = mix_n(nt, "FLOAT", crest, 0.78, 2.60)
    em_new = mix_n(nt, "FLOAT", crest, 0.58, 2.20)
    nt.links.new(mix_n(nt, "RGBA", crest, (0.08, 0.74, 0.96, 1.0), (0.86, 0.98, 1.0, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(mix_n(nt, "FLOAT", bl, 0.78, 0.58, a_sock=em_old, b_sock=em_new), bsdf.inputs["Emission Strength"])
    trans_sock = bsdf.inputs["Transmission Weight"] if "Transmission Weight" in bsdf.inputs else bsdf.inputs["Transmission"]
    nt.links.new(math_n(nt, "MULTIPLY", bl, math_n(nt, "SUBTRACT", v0=0.72, s1=math_n(nt, "MULTIPLY", crest, v1=0.68), clamp=True), clamp=True), trans_sock)
    set_bsdf(bsdf, ((("IOR",), 1.333), (("Specular IOR Level",), 0.52), (("Coat Weight",), 0.42), (("Coat Roughness",), 0.05)))
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (0.04, 0.34, 0.46, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", bl, v1=0.45), va.inputs["Density"])
    nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    base_a = map_range(nt, lw.outputs["Facing"], 0.0, 0.95, 0.70, 0.90, "SMOOTHSTEP")
    a_old = mix_n(nt, "FLOAT", crest, 0.72, 0.95, a_sock=base_a)
    a_new = mix_n(nt, "FLOAT", crest, 0.76, 0.96)
    mix_transparent(nt, mix_n(nt, "FLOAT", bl, 0.72, 0.78, a_sock=a_old, b_sock=a_new), bsdf.outputs["BSDF"], out)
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
    facing_pow: float = 2.3, noise_lo: float = 0.44, rough: float = 0.14, coat: float = 0.66, spec: float = 0.56,
) -> bpy.types.Material:
    """Feathered translucent sea-spray & aerated mist plume (abs(dot(N,I))^2.2+ * noise, alpha <= 0.35, ZERO cotton-balls!)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    foam = domain_warp_noise(nt, obj_vec(nt, None, scale), w_sc, w_amp, m_sc, detail=9.5, rough=0.72)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, foam, 0.28, 0.78, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi), bsdf.inputs["Base Color"])
    add_bump(nt, foam, bsdf, 0.68, 0.048)
    set_bsdf(bsdf, ((("Roughness",), rough), (("Specular IOR Level",), spec), (("Coat Weight",), coat), (("Coat Roughness",), 0.08), (("Subsurface Weight",), 0.0), (("Emission Color",), em_col), (("Emission Strength",), em_str)))
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=facing_pow, clamp=True)
    raw_a = math_n(nt, "MULTIPLY", core, map_range(nt, foam, noise_lo, 0.80, a_lo, min(a_hi, 0.82), "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, math_n(nt, "MULTIPLY", raw_a, _uv_envelope(nt, foam, four_side=four_side), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_spray_bubble() -> bpy.types.Material:
    """Photoreal Fresnel + Glossy shimmering translucent micro-bubble & sea-spray droplet shader (ZERO opaque beads)."""
    mat, nt, out = new_mat("Mat_VFX_SprayBubble")
    sh = domain_warp_noise(nt, obj_vec(nt, None, (2.6, 2.6, 2.6)), 1.0, 0.28, 3.8, detail=5.0, rough=0.55)
    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.333
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, sh, 0.22, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.76, 0.95, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)), gl.inputs["Color"])
    gl.inputs["Roughness"].default_value = 0.028
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.82, 0.97, 1.0, 1.0)
    nt.links.new(map_range(nt, fres.outputs["Fac"], 0.15, 0.92, 0.12, 0.72, "SMOOTHSTEP"), em.inputs["Strength"])
    sh_rim = nt.nodes.new("ShaderNodeMixShader"); sh_rim.inputs["Fac"].default_value = 0.24
    nt.links.new(gl.outputs["BSDF"], sh_rim.inputs[1]); nt.links.new(em.outputs["Emission"], sh_rim.inputs[2])
    # Clear refractive interior -> shimmering silver-cyan Fresnel grazing rim
    alpha = math_n(nt, "MULTIPLY", map_range(nt, fres.outputs["Fac"], 0.04, 0.82, 0.18, 0.92, "SMOOTHSTEP"), map_range(nt, sh, 0.16, 0.85, 0.72, 1.0, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, sh_rim.outputs["Shader"], out)
    return mat


def _build_streak_jet(name: str, scale: VEC3, col_lo: RGBA, col_hi: RGBA, em_rng: tuple[float, float], em_fac: float, a_rng: tuple[float, float], f_pow: float = 2.20) -> bpy.types.Material:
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
    raw_a = math_n(nt, "MULTIPLY", core, map_range(nt, streak, 0.36, 0.82, a_rng[0], a_rng[1], "SMOOTHSTEP"), clamp=True)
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
    """Delicate translucent electric-cyan hydrodynamic tip slipstream ribbon (soft feather, zero clutter)."""
    mat, nt, out = new_mat("Mat_VFX_HydroFlow")
    flow = domain_warp_noise(nt, obj_vec(nt, None, (0.28, 1.3, 1.3)), 0.85, 0.30, 2.8, detail=6.0, rough=0.56)
    col = mix_n(nt, "RGBA", map_range(nt, flow, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.02, 0.82, 1.0, 1.0), (0.48, 0.98, 1.0, 1.0))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(map_range(nt, flow, 0.18, 0.84, 1.35, 2.40), em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", map_range(nt, flow, 0.24, 0.76, 0.12, 0.46, "SMOOTHSTEP"), _uv_envelope(nt, flow, four_side=True), clamp=True)
    mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_stencil_brand() -> bpy.types.Material:
    """Official in-world marking `GOYAL S MO SSN-01` crisp naval tactical stencil paint (legible even in deep dive)."""
    mat, nt, bsdf, _ = new_mat("Mat_Sub_StencilBrand", principled=True)
    wear = domain_warp_noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 1.6, 0.22, 4.2, detail=6.0, rough=0.64)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wear, 0.28, 0.82, 0.0, 0.14), (0.93, 0.95, 0.94, 1.0), (0.68, 0.72, 0.70, 1.0)), bsdf.inputs["Base Color"])
    add_bump(nt, wear, bsdf, 0.10, 0.0005)
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Roughness",), 0.52), (("Specular IOR Level",), 0.30), (("Specular Tint",), DARK_SPEC), (("Sheen Weight",), 0.04), (("Sheen Tint",), DARK_SHEEN), (("Coat Weight",), 0.16), (("Coat Roughness",), 0.20), (("Emission Color",), (0.76, 0.90, 0.96, 1.0)), (("Emission Strength",), 0.14)))
    return mat


def _build_air_pocket_glow() -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_VFX_AirPocketGlow")
    nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all own-local-space (`coord_object=None`), shadow-bypassed submarine VFX, highlight & stencil shaders."""
    import sub_mat_details as MVD
    import sub_mat_vfx_extra as MVE

    mats = {
        "seawater_fill": _build_seawater_fill(),
        "air_bubble_foam": _build_foam_plume("Mat_VFX_AirBubbleFoam", (1.25, 1.25, 0.78), 1.55, 0.65, 6.0, (0.74, 0.94, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0), (0.86, 0.97, 1.0, 1.0), 0.22, 0.0, 0.30, four_side=False, facing_pow=2.30, noise_lo=0.44, rough=0.14, coat=0.68, spec=0.58),
        "expel_bubble_plume": MVE.build_expel_billow_plume(),
        "expel_micro_bubble": MVE.build_expel_micro_bubble(),
        "breach_spray": _build_foam_plume("Mat_VFX_BreachSpray", (1.25, 1.25, 0.86), 1.95, 0.80, 8.2, (0.68, 0.90, 0.98, 1.0), (1.0, 1.0, 1.0, 1.0), (0.84, 0.96, 1.0, 1.0), 0.18, 0.0, 0.32, four_side=True, facing_pow=2.25, noise_lo=0.46, rough=0.14, coat=0.65, spec=0.52),
        "waterline_foam": _build_foam_plume("Mat_VFX_WaterlineFoam", (0.55, 0.55, 0.55), 1.30, 0.58, 5.2, (0.68, 0.88, 0.96, 1.0), (0.96, 0.99, 1.0, 1.0), (0.82, 0.94, 1.0, 1.0), 0.10, 0.0, 0.58, four_side=False, facing_pow=0.65, noise_lo=0.42, rough=0.42, coat=0.18, spec=0.22),
        "hull_bow_foam": MVE.build_hull_bow_foam(),
        "breach_foam_turbulent": MVE.build_breach_foam_turbulent(),
        "breach_runoff": MVE.build_breach_runoff_froth(),
        "spray_bubble": _build_spray_bubble(),
        "vent_highlight": _build_pulse_highlight("Mat_VFX_VentHighlight", CYAN_VENT, GOLD_VENT, 2.2, 4.2, 0.28, 0.90, ((480, 680, 1.6), (1300, 1480, 1.4))),
        "hl_amber": _build_pulse_highlight("Mat_VFX_HL_Amber", (1.0, 0.50, 0.04, 1.0), (1.0, 0.82, 0.18, 1.0), 2.2, 4.2, 0.24, 0.88, ((475, 785, 1.8), (1540, 1625, 1.8))),
        "hl_rim_amber": _build_pulse_highlight("Mat_VFX_HL_RimAmber", (1.0, 0.52, 0.04, 1.0), (1.0, 0.82, 0.18, 1.0), 0.85, 3.2, 0.08, 0.72, ((1295, 1482, 1.5), (1545, 1752, 2.0))),
        "hl_arrow_orange": MVE.build_flow_ribbon_mat("Mat_VFX_HL_ArrowOrange", (1.0, 0.34, 0.01, 1.0), (1.0, 0.72, 0.08, 1.0), 2.0, 3.4, 0.80, ((185, 788, 1.8), (1305, 1480, 1.5), (1645, 1752, 2.0))),
        "hl_arrow_warm_white": MVE.build_flow_ribbon_mat("Mat_VFX_HL_ArrowWarmWhite", (1.0, 0.86, 0.54, 1.0), (1.0, 0.98, 0.90, 1.0), 1.65, 2.80, 0.84, ((185, 480, 1.6),)),
        "hl_arrow_cyan": MVE.build_flow_ribbon_mat("Mat_VFX_HL_ArrowCyan", (0.04, 0.78, 1.0, 1.0), (0.52, 0.98, 1.0, 1.0), 2.2, 3.8, 0.82, ((818, 1030, 1.7), (1305, 1480, 1.5), (1645, 1752, 2.0))),
        "hl_arrow_hp_air": MVE.build_flow_ribbon_mat("Mat_VFX_HL_ArrowHPAir", (0.34, 0.94, 1.0, 1.0), (0.94, 1.0, 1.0, 1.0), 2.8, 4.8, 0.80, ((1645, 1752, 2.4),)),
        "hl_hp_pipe_cyan": MVE.build_hp_pipe_pulse_mat(),
        "hl_grate_rim": _build_pulse_highlight("Mat_VFX_HL_GrateRim", (0.04, 0.82, 1.0, 1.0), (0.48, 0.98, 1.0, 1.0), 1.8, 3.8, 0.34, 0.86, ((815, 1030, 1.7),)),
        "hl_emerald": _build_pulse_highlight("Mat_VFX_HL_Emerald", EMERALD_FLOOD, (0.52, 1.0, 0.94, 1.0), 2.6, 5.2, 0.42, 0.92, ((815, 1030, 1.7),)),
        "hl_cyan_gold": _build_pulse_highlight("Mat_VFX_HL_CyanGold", (0.28, 0.94, 1.0, 1.0), (0.92, 0.99, 1.0, 1.0), 3.0, 5.6, 0.32, 0.90, ((1545, 1752, 2.2),)),
        "water_meniscus": _build_pulse_highlight("Mat_VFX_WaterMeniscus", (0.28, 0.94, 1.0, 1.0), (0.96, 1.0, 1.0, 1.0), 2.8, 4.8, 0.78, 0.98, ((185, 1030, 1.0), (1540, 1750, 1.8))),
        "breach_crater_water": MVE.build_breach_crater_turbulent(),
        "hydro_flow": _build_hydro_flow(),
        "stencil_brand": _build_stencil_brand(),
        "seawater_jet": _build_streak_jet("Mat_VFX_SeawaterJet", (1.35, 1.35, 0.30), (0.06, 0.82, 0.98, 1.0), (0.76, 0.99, 1.0, 1.0), (0.85, 2.05), 0.38, (0.02, 0.34), f_pow=2.25),
        "air_pocket_glow": _build_air_pocket_glow(),
    }
    mats.update(MVD.build_detail_materials(local_roots))
    return mats
