"""claymore_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep #13, <= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import claymore_contract as C

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_CORE: RGBA = (1.0, 0.90, 0.28, 1.0)
CYAN_ELECTRIC: RGBA = (0.08, 0.78, 1.0, 1.0)
CYAN_HOT: RGBA = (0.76, 0.94, 1.0, 1.0)
SOOT_BLACK: RGBA = (0.012, 0.011, 0.010, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for static object-space shaders."""
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with OutputMaterial (and optional Principled BSDF)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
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
    """Local-space `TexCoord(object=local_root).Object` vector (`local_root=None` = own object space)."""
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
    """Route Shadow Rays to Transparent BSDF so VFX meshes never cast opaque shadows."""
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 6.5, rough: float = 0.62, dist: float = 1.15) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.0, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.65) -> Any:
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


def _build_glow_vfx(
    name: str, val_name: str, scale_v: VEC3, s1: float, amp: float, s2: float,
    blend: float, power: float, peak: float, c_lo: RGBA, c_mid: RGBA, c_hi: RGBA,
) -> bpy.types.Material:
    """2-stage organic turbulent additive glow shader (100% shadow-bypassed, own object space)."""
    mat, nt, out = new_mat(name)
    turb = domain_warped_noise(nt, obj_vec(nt, None, scale_v), s1, amp, s2, detail=6.0, rough=0.60, dist=1.10)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, blend, power), map_range(nt, turb, 0.24, 0.78, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = val_name, peak
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_mid)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.62, 0.96, 0.0, 1.0, "SMOOTHSTEP"), c_mid, c_hi, a_sock=c1)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_c4_detonation() -> bpy.types.Material:
    """Blinding white-gold core -> AgX molten amber fire + volcanic-black soot with smooth organic feathered edges."""
    mat, nt, out = new_mat("Mat_Claymore_C4_Detonation")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.10, 1.10, 1.20)), 2.4, 0.22, 4.8, detail=6.0, rough=0.58, dist=0.82)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge_f = math_n(nt, "POWER", dot_ni, v1=2.8, clamp=True)
    fire_m = map_range(nt, turb, 0.42, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    hot_m = map_range(nt, turb, 0.54, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    core_m = map_range(nt, math_n(nt, "MULTIPLY", hot_m, edge_f, clamp=True), 0.58, 0.88, 0.0, 1.0, "SMOOTHSTEP")
    soot_cut = map_range(nt, turb, 0.42, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.004, 0.004, 0.004, 1.0), (0.009, 0.008, 0.008, 1.0)), soot.inputs["Base Color"])
    set_bsdf(soot, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.005), (("Sheen Weight",), 0.0)))
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "C4_Detonation_Strength", 26.0
    em_c = mix_n(nt, "RGBA", hot_m, (1.0, 0.36, 0.006, 1.0), (1.0, 0.66, 0.025, 1.0))
    em_hi = mix_n(nt, "RGBA", core_m, (1.0, 0.66, 0.025, 1.0), (1.0, 0.96, 0.65, 1.0), a_sock=em_c)
    em_str = math_n(nt, "ADD", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_m, edge_f, clamp=True), val.outputs[0]), math_n(nt, "MULTIPLY", core_m, v1=34.0))
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(em_hi, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    m_sf, tr, m_tr = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(soot_cut, m_sf.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], m_sf.inputs[1]); nt.links.new(em.outputs["Emission"], m_sf.inputs[2])
    op = map_range(nt, math_n(nt, "MULTIPLY", edge_f, map_range(nt, turb, 0.24, 0.72, 0.32, 1.0, "SMOOTHSTEP"), clamp=True), 0.06, 0.72, 0.0, 0.94, "SMOOTHSTEP")
    nt.links.new(op, m_tr.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m_tr.inputs[1]); nt.links.new(m_sf.outputs["Shader"], m_tr.inputs[2])
    shadow_bypass(nt, m_tr.outputs["Shader"], out)
    return mat


def _build_c4_soot() -> bpy.types.Material:
    """Volcanic-black charcoal blast soot with smooth feathered rolling edges & ember veins."""
    mat, nt, out = new_mat("Mat_Claymore_C4_Soot")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (1.10, 1.10, 1.20)), 2.2, 0.20, 4.6, detail=5.5, rough=0.60, dist=0.80)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.8, clamp=True), map_range(nt, turb, 0.26, 0.76, 0.14, 0.92, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.004, 0.004, 1.0), (0.009, 0.008, 0.008, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.005), (("Sheen Weight",), 0.0), (("Emission Color", "Emission"), (1.0, 0.34, 0.006, 1.0))))
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.78, 0.94, 0.0, 1.0, "SMOOTHSTEP"), v1=10.0), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(op, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_c4_shock_ring(mine_root: Any) -> bpy.types.Material:
    """High-energy amber-gold supersonic C-4 detonation wave front (`band=6.2mm`, `Em=34`) + ionized reaction wake."""
    mat, nt, out = new_mat("Mat_Claymore_C4_ShockRing")
    pos = obj_vec(nt, mine_root)
    cap_tip = (C.CAP_POS[0] - 0.001, C.CAP_POS[1], C.CAP_POS[2] - 0.024)
    dist_raw = vmath(nt, "LENGTH", vmath(nt, "SUBTRACT", pos, vec1=cap_tip))
    warp = domain_warped_noise(nt, pos, 42.0, 0.003, 115.0, detail=6.0, rough=0.66, dist=0.55)
    dist_j = math_n(nt, "ADD", dist_raw, map_range(nt, warp, 0.0, 1.0, -0.0034, 0.0034))
    rad_v, str_v = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    rad_v.name, rad_v.outputs[0].default_value = "Shock_Radius", 0.054
    str_v.name, str_v.outputs[0].default_value = "Shock_Ring_Strength", 34.0
    dr = math_n(nt, "SUBTRACT", dist_j, rad_v.outputs[0])
    ring_band = map_range(nt, math_n(nt, "ABSOLUTE", dr), 0.0, 0.0062, 1.0, 0.0, "SMOOTHSTEP")
    ring_core = map_range(nt, math_n(nt, "ABSOLUTE", dr), 0.0, 0.0020, 1.0, 0.0, "SMOOTHSTEP")
    frac_n = noise(nt, pos, 145.0, detail=7.0, rough=0.72, dist=0.60).outputs["Fac"]
    wake_env = math_n(nt, "MULTIPLY", map_range(nt, dr, -0.18, -0.004, 0.20, 0.56, "SMOOTHSTEP"), map_range(nt, dr, -0.004, 0.0012, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wake_dark = math_n(nt, "MULTIPLY", wake_env, map_range(nt, frac_n, 0.22, 0.78, 0.28, 1.0, "SMOOTHSTEP"), clamp=True)
    trail_env = math_n(nt, "MULTIPLY", map_range(nt, dr, -0.042, -0.003, 0.0, 0.68, "SMOOTHSTEP"), map_range(nt, dr, -0.003, 0.0008, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wake_glow = math_n(nt, "MULTIPLY", trail_env, map_range(nt, frac_n, 0.34, 0.84, 0.22, 1.0, "SMOOTHSTEP"), clamp=True)
    char_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(char_bsdf, ((("Base Color",), (0.015, 0.008, 0.004, 1.0)), (("Roughness",), 0.94), (("Specular IOR Level", "Specular"), 0.03)))
    tr, mx_w = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", wake_dark, map_range(nt, str_v.outputs[0], 0.0, 4.0, 0.0, 1.0)), mx_w.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_w.inputs[1]); nt.links.new(char_bsdf.outputs["BSDF"], mx_w.inputs[2])
    col_mid = mix_n(nt, "RGBA", ring_band, (1.0, 0.32, 0.005, 1.0), AMBER_GOLD)
    col_hi = mix_n(nt, "RGBA", ring_core, AMBER_GOLD, (1.0, 0.96, 0.58, 1.0), a_sock=col_mid)
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader"); nt.links.new(col_hi, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "ADD", ring_band, wake_glow, clamp=True), str_v.outputs[0]), em.inputs["Strength"])
    nt.links.new(mx_w.outputs["Shader"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_optical_ring() -> bpy.types.Material:
    """Delicate ultra-feathered supersonic shock-arc shimmer ONLY at leading lip (`uv_y 0.93..0.99`, `Facing^3.4`)."""
    mat, nt, out = new_mat("Mat_Claymore_OpticalShockRing")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_y = sep.outputs["Y"]
    lip = math_n(nt, "MULTIPLY", map_range(nt, uv_y, 0.93, 0.968, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, uv_y, 0.968, 0.994, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    rim = math_n(nt, "POWER", lw.outputs["Facing"], v1=3.4, clamp=True)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (2.4, 4.5, 4.5)), 5.0, 0.12, 12.0, detail=5.0, rough=0.58, dist=0.70)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", lip, rim, clamp=True), map_range(nt, wisp, 0.28, 0.84, 0.35, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Optical_Ring_Strength", 1.5
    col = mix_n(nt, "RGBA", lip, (0.58, 0.78, 1.0, 1.0), (1.0, 0.94, 0.80, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_ball_streak() -> bpy.types.Material:
    """Wispy translucent Mach vapor tail + razor-tight metallic silver-amber leading tip glint (NO white bristle wall)."""
    mat, nt, out = new_mat("Mat_Claymore_Ball_Streak")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    uv_y = sep.outputs["Y"]
    tail = math_n(nt, "POWER", map_range(nt, uv_y, 0.12, 0.92, 0.0, 1.0, "SMOOTHSTEP"), v1=3.4, clamp=True)
    glint_hd = map_range(nt, uv_y, 0.90, 0.996, 0.0, 1.0, "SMOOTHSTEP")
    wisp = noise(nt, obj_vec(nt, None, (1.5, 18.0, 18.0)), 18.0, detail=4.0, rough=0.58).outputs["Fac"]
    body = math_n(nt, "MULTIPLY", tail, map_range(nt, wisp, 0.32, 0.86, 0.18, 0.90, "SMOOTHSTEP"), clamp=True)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "ADD", math_n(nt, "MULTIPLY", body, v1=0.14), glint_hd, clamp=True), _facing_core(nt, 0.44, 1.55), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Ball_Streak_Strength", 5.8
    col = mix_n(nt, "RGBA", glint_hd, (0.50, 0.58, 0.70, 1.0), (1.0, 0.88, 0.52, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _build_feathered_plume(
    name: str, op_val_name: str, scale_v: VEC3, col_dark: RGBA, col_light: RGBA,
    dot_pow: float, max_op: float, heat_glow: float = 0.0,
) -> bpy.types.Material:
    """Feathered organic smoke/dust plume (`abs(dot(N,I))^p`, ZERO VolumePrincipled, 100% shadow bypass)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, scale_v), 5.8, 0.12, 14.5, detail=6.0, rough=0.62, dist=0.90)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    op_v = nt.nodes.new("ShaderNodeValue"); op_v.name, op_v.outputs[0].default_value = op_val_name, max_op
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=dot_pow, clamp=True), map_range(nt, wisp, 0.28, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MULTIPLY", raw_a, op_v.outputs[0], clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_dark, col_light), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Sheen Weight",), 0.0)))
    if heat_glow > 0.0:
        hv = nt.nodes.new("ShaderNodeValue"); hv.name, hv.outputs[0].default_value = "Backblast_Heat_Strength", heat_glow
        bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
        nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.56, 0.86, 0.0, 1.0, "SMOOTHSTEP"), hv.outputs[0]), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_normal_vector_ray() -> bpy.types.Material:
    """Sleek translucent glowing golden-amber -> electric-cyan Fresnel trajectory beams (100% shadow bypass)."""
    mat, nt, out = new_mat("Mat_Claymore_Normal_Vector_Ray")
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_ax = sep.outputs["X"]
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.45, "Normal_Vector_Strength", 6.2
    fres = map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.28, 1.0, "SMOOTHSTEP")
    ax_fade = math_n(nt, "MULTIPLY", map_range(nt, u_ax, 0.0, 0.08, 0.65, 1.0, "SMOOTHSTEP"), map_range(nt, u_ax, 0.88, 1.0, 1.0, 0.72, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, u_ax, 0.05, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.78, 0.22, 1.0), (0.06, 0.86, 1.0, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fres, ax_fade, clamp=True), val.outputs[0]), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 11 AgX-calibrated, 100% shadow-bypassed VFX materials for Episode #13."""
    mine_root = pick_root(local_roots, "mine", "hero", "stage")
    return {
        "wire_pulse": _build_glow_vfx("Mat_Claymore_Wire_Pulse", "Wire_Pulse_Strength", (8.0, 2.5, 2.5), 10.0, 0.05, 26.0, 0.44, 1.65, 14.5, CYAN_ELECTRIC, AMBER_GOLD, CYAN_HOT),
        "cap_flash": _build_glow_vfx("Mat_Claymore_Cap_Flash", "Cap_Flash_Strength", (5.0, 5.0, 5.0), 12.0, 0.06, 28.0, 0.48, 2.20, 22.0, AMBER_DEEP, AMBER_GOLD, AMBER_CORE),
        "c4_detonation": _build_c4_detonation(), "c4_soot": _build_c4_soot(),
        "c4_shock_ring": _build_c4_shock_ring(mine_root), "optical_ring": _build_optical_ring(),
        "ball_streak": _build_ball_streak(),
        "backblast_gas": _build_feathered_plume("Mat_Claymore_Backblast_Gas", "Backblast_Opacity", (1.2, 1.6, 1.6), (0.095, 0.085, 0.072, 1.0), (0.34, 0.28, 0.20, 1.0), 2.1, 0.54, 1.25),
        "ground_dust": _build_feathered_plume("Mat_Claymore_Ground_Dust", "Ground_Dust_Opacity", (1.6, 1.6, 1.8), (0.12, 0.085, 0.050, 1.0), (0.30, 0.21, 0.12, 1.0), 2.2, 0.42, 0.15),
        "wood_splinter_dust": _build_feathered_plume("Mat_Claymore_Wood_Splinter_Dust", "Dust_Opacity", (1.8, 1.8, 2.0), (0.24, 0.16, 0.09, 1.0), (0.48, 0.36, 0.21, 1.0), 2.3, 0.38, 0.0),
        "normal_vector_ray": _build_normal_vector_ray(),
    }
