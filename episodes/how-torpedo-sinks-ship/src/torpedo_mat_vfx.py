"""torpedo_mat_vfx.py — Blender 5.3 Node Helpers & AgX Cinema Subsea VFX Shaders (Episode #08, <= 345 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import torpedo_contract as C

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.040, 1.0)
AMBER_HOT: RGBA = (1.0, 0.86, 0.32, 1.0)
WHITE_HOT: RGBA = (1.0, 0.95, 0.80, 1.0)
CYAN_HOT: RGBA = (0.56, 0.90, 1.0, 1.0)
CYAN_FLUX: RGBA = (0.0, 0.52, 1.0, 1.0)
SOOT_BLACK: RGBA = (0.008, 0.008, 0.011, 1.0)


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
    if local_root is not None:
        tc.object = local_root
    if scale is None:
        return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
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
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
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
    setattr(mx.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, mx.inputs[0])
    nt.links.new(a_sock, mx.inputs[ia]) if a_sock is not None else setattr(mx.inputs[ia], "default_value", a)
    nt.links.new(b_sock, mx.inputs[ib]) if b_sock is not None else setattr(mx.inputs[ib], "default_value", b)
    return mx.outputs[io]


def domain_warp_noise(nt: Any, vec_sock: Any, warp_scale: float, warp_amp: float, main_scale: float, detail: float = 7.5, rough: float = 0.62) -> Any:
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


def _mix_transparent(nt: Any, alpha_sock: Any, active_shader: Any, out_node: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(active_shader, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out_node)


def _build_magnetic_flux(root: Any) -> bpy.types.Material:
    """V2.3 (0495): Soft-feathered tapered cyan electromagnetic field core (axial fade + Fresnel softness + travelling pulse)."""
    mat, nt, out = new_mat("Mat_VFX_MagneticFlux")
    fv = nt.nodes.new("ShaderNodeValue"); fv.name = "FluxStrength"; fv.outputs[0].default_value = 1.0
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "FluxPhase"; ph.outputs[0].default_value = 0.0
    amb = nt.nodes.new("ShaderNodeValue"); amb.name = "TriggerAmber"; amb.outputs[0].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Smooth axial taper: softly emerges from coils (Z=0..0.12) & feathers out toward keel ends (Z=0.72..1.0)
    z_fade = math_n(
        nt, "MULTIPLY",
        map_range(nt, sep.outputs["Z"], 0.0, 0.12, 0.0, 1.0, "SMOOTHSTEP"),
        map_range(nt, sep.outputs["Z"], 0.70, 1.0, 1.0, 0.18, "SMOOTHSTEP"), clamp=True,
    )
    frac = math_n(nt, "FRACT", math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", sep.outputs["Z"], v1=1.8), ph.outputs[0]))
    pulse = math_n(nt, "MULTIPLY", map_range(nt, frac, 0.0, 0.36, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, frac, 0.0, 0.05, 0.0, 1.0), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    feath = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.45, clamp=True)
    core = math_n(
        nt, "MULTIPLY",
        math_n(nt, "MULTIPLY", z_fade, math_n(nt, "ADD", map_range(nt, feath, 0.05, 0.88, 0.0, 0.68, "SMOOTHSTEP"),
                                              math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", pulse, feath), v1=0.32))),
        fv.outputs[0], clamp=True,
    )
    em = nt.nodes.new("ShaderNodeEmission")
    base_s = math_n(nt, "ADD", math_n(nt, "MULTIPLY", pulse, v1=4.8), v1=2.2)
    nt.links.new(math_n(nt, "MULTIPLY", fv.outputs[0], base_s), em.inputs["Strength"])
    cyan = mix_n(nt, "RGBA", feath, (0.02, 0.56, 1.0, 1.0), (0.56, 0.96, 1.0, 1.0))
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", amb.outputs[0], math_n(nt, "MULTIPLY", pulse, v1=0.35), clamp=True),
                       (0.0, 0.0, 0.0, 1.0), (1.0, 0.62, 0.14, 1.0), a_sock=cyan), em.inputs["Color"])
    _mix_transparent(nt, core, em.outputs["Emission"], out)
    return mat


def _build_magnetic_flux_halo(root: Any) -> bpy.types.Material:
    """V2.3 (0495): Coaxial soft volumetric cyan electromagnetic bloom sleeve around field loops (zero wireframe edge!)."""
    mat, nt, out = new_mat("Mat_VFX_MagneticFluxHalo")
    fv = nt.nodes.new("ShaderNodeValue"); fv.name = "FluxStrength"; fv.outputs[0].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    z_fade = math_n(
        nt, "MULTIPLY",
        map_range(nt, sep.outputs["Z"], 0.02, 0.18, 0.0, 1.0, "SMOOTHSTEP"),
        map_range(nt, sep.outputs["Z"], 0.64, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True,
    )
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    soft = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.85, clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, z_fade), v1=0.22), fv.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.04, 0.78, 1.0, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", fv.outputs[0], v1=2.4), em.inputs["Strength"])
    _mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_magnetic_aura(root: Any) -> bpy.types.Material:
    """V2.3 (0495): Feathered cyan eddy-current induction highlight hugging overhead steel keel (zero hard disc/white ring!)."""
    mat, nt, out = new_mat("Mat_VFX_MagneticAura")
    fv = nt.nodes.new("ShaderNodeValue"); fv.name = "FluxStrength"; fv.outputs[0].default_value = 1.0
    ph = nt.nodes.new("ShaderNodeValue"); ph.name = "FluxPhase"; ph.outputs[0].default_value = 0.0
    tc_uv = nt.nodes.new("ShaderNodeTexCoord")
    rad = vmath(nt, "LENGTH", vmath(nt, "SUBTRACT", tc_uv.outputs["UV"], vec1=(0.5, 0.5, 0.0)))
    soft = math_n(nt, "POWER", map_range(nt, rad, 0.0, 0.46, 1.0, 0.0, "SMOOTHSTEP"), v1=2.1, clamp=True)
    ring_w = math_n(nt, "SINE", math_n(nt, "SUBTRACT", math_n(nt, "MULTIPLY", rad, v1=26.0), math_n(nt, "MULTIPLY", ph.outputs[0], v1=6.283)))
    rings = math_n(nt, "MULTIPLY", map_range(nt, ring_w, 0.35, 0.98, 0.0, 1.0, "SMOOTHSTEP"), soft, clamp=True)
    n = domain_warp_noise(nt, obj_vec(nt, root, (1.2, 1.2, 1.2)), 1.1, 0.38, 2.8, detail=5.0, rough=0.58)
    base_a = math_n(nt, "MULTIPLY", soft, map_range(nt, n, 0.22, 0.84, 0.26, 0.52, "SMOOTHSTEP"))
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "ADD", base_a, math_n(nt, "MULTIPLY", rings, v1=0.28), clamp=True), fv.outputs[0], clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", rings, (0.02, 0.70, 1.0, 1.0), (0.48, 0.95, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", fv.outputs[0], math_n(nt, "ADD", v0=2.4, s1=math_n(nt, "MULTIPLY", rings, v1=3.2))), em.inputs["Strength"])
    _mix_transparent(nt, alpha, em.outputs["Emission"], out)
    return mat


def _build_cavitation_bubble(root: Any) -> bpy.types.Material:
    """Crisp sparkling sunlit subsea cavitation micro-bubbles (silvery aerated sparkle + subtle IOR 1.05 refraction)."""
    mat, nt, out = new_mat("Mat_VFX_CavitationBubble")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = math_n(nt, "POWER", lw.outputs["Fresnel"], v1=1.45, clamp=True)
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value, glass.inputs["Roughness"].default_value, glass.inputs["IOR"].default_value = (0.90, 0.97, 1.0, 1.0), 0.04, 1.05
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.86, 0.96, 1.0, 1.0), 1.25
    ms = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(map_range(nt, rim, 0.05, 0.80, 0.34, 0.82, "SMOOTHSTEP"), ms.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    _mix_transparent(nt, map_range(nt, rim, 0.0, 0.82, 0.30, 0.90, "SMOOTHSTEP"), ms.outputs["Shader"], out)
    return mat


def _build_marine_snow(root: Any) -> bpy.types.Material:
    """Soft understated pelagic marine snow specks (alpha 0.14..0.28, emission 0.05, shadow-ray bypass)."""
    mat, nt, out = new_mat("Mat_VFX_MarineSnow")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.inputs["Color"].default_value, dif.inputs["Roughness"].default_value = (0.48, 0.68, 0.74, 1.0), 0.92
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.42, 0.68, 0.76, 1.0), 0.05
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(dif.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    alpha = map_range(nt, math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), 0.0, 1.0, 0.14, 0.28, "SMOOTHSTEP")
    _mix_transparent(nt, alpha, add.outputs["Shader"], out)
    return mat


def _build_cavitation_cone(root: Any) -> bpy.types.Material:
    """Silky feathered churning pump-jet cavitation mist core (subtle alpha <= 0.34 so crisp micro-bubbles sparkle through)."""
    mat, nt, out = new_mat("Mat_VFX_CavitationCone")
    churn = domain_warp_noise(nt, obj_vec(nt, root, (0.24, 2.4, 2.4)), 1.4, 0.60, 4.8, detail=7.5, rough=0.66)
    tc_uv = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_uv.outputs["UV"], sep.inputs["Vector"])
    v_f = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], 0.0, 0.06, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Y"], 0.18, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.85, clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value, dif.inputs["Roughness"].default_value = (0.76, 0.92, 0.98, 1.0), 0.90
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.78, 0.94, 1.0, 1.0)
    nt.links.new(map_range(nt, churn, 0.24, 0.80, 0.28, 0.95), em.inputs["Strength"])
    ms = nt.nodes.new("ShaderNodeMixShader"); ms.inputs["Fac"].default_value = 0.56
    nt.links.new(dif.outputs["BSDF"], ms.inputs[1]); nt.links.new(em.outputs["Emission"], ms.inputs[2])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, v_f), map_range(nt, churn, 0.30, 0.78, 0.0, 0.34, "SMOOTHSTEP"), clamp=True)
    _mix_transparent(nt, alpha, ms.outputs["Shader"], out)
    return mat


def _build_surface_foam(root: Any) -> bpy.types.Material:
    """Zero-specular soft backlit sea-spray mist shader (Diffuse + 3D warped Emission + POWER 2.2 Fresnel)."""
    mat, nt, out = new_mat("Mat_VFX_SurfaceFoam")
    mist = domain_warp_noise(nt, obj_vec(nt, root, (0.42, 0.42, 0.22)), 1.05, 0.58, 4.2, detail=9.0, rough=0.68)
    tc_uv = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_uv.outputs["UV"], sep.inputs["Vector"])
    v_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Y"], 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Y"], 0.48, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Roughness"].default_value = 0.92
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, mist, 0.26, 0.80, 0.0, 1.0), (0.42, 0.62, 0.72, 1.0), (0.90, 0.95, 0.98, 1.0)), dif.inputs["Color"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, mist, 0.30, 0.82, 0.0, 1.0), (0.46, 0.70, 0.82, 1.0), (0.94, 0.98, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, mist, 0.24, 0.84, 0.12, 0.56), em.inputs["Strength"])
    mist_s = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(map_range(nt, mist, 0.30, 0.82, 0.18, 0.46, "SMOOTHSTEP"), mist_s.inputs["Fac"])
    nt.links.new(dif.outputs["BSDF"], mist_s.inputs[1]); nt.links.new(em.outputs["Emission"], mist_s.inputs[2])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.36
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.2, clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", core, v_fade), map_range(nt, mist, 0.30, 0.78, 0.0, 0.46, "SMOOTHSTEP"), clamp=True)
    _mix_transparent(nt, alpha, mist_s.outputs["Shader"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    r_torp = pick_root(local_roots, "torpedo", "flux", "hero")
    r_env = pick_root(local_roots, "env", "ocean", "hero")
    return {
        "magnetic_flux": _build_magnetic_flux(r_torp), "magnetic_flux_halo": _build_magnetic_flux_halo(r_torp),
        "magnetic_aura": _build_magnetic_aura(r_torp), "cavitation_bubble": _build_cavitation_bubble(r_torp),
        "marine_snow": _build_marine_snow(r_env), "cavitation_cone": _build_cavitation_cone(r_torp),
        "surface_foam": _build_surface_foam(r_env),
    }
