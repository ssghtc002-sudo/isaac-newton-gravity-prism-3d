"""catapult_mat_vfx.py — Blender 5.3 Node Helpers & Feathered AgX VFX Shaders (Ep #16, <= 348 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
MACH_BLUE: RGBA = (0.24, 0.50, 1.00, 1.0)
DIEGETIC_CYAN: RGBA = (0.12, 0.86, 1.00, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                inp = bsdf.inputs[nm]; dv = inp.default_value
                inp.default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break


def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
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


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR", clamp: bool = True) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, clamp
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a_val: Any, b_val: Any, a_sock: Any = None, b_sock: Any = None, clamp: bool = True) -> Any:
    """Blender 5.3 safe ShaderNodeMix (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type, mx.clamp_factor = dtype, clamp
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    nt.links.new(a_sock, mx.inputs[ia]) if a_sock is not None else setattr(mx.inputs[ia], "default_value", a_val)
    nt.links.new(b_sock, mx.inputs[ib]) if b_sock is not None else setattr(mx.inputs[ib], "default_value", b_val)
    return mx.outputs[io]


def domain_warp_noise(nt: Any, vec_sock: Any, warp_scale: float, warp_amp: float, main_scale: float, detail: float = 6.0, rough: float = 0.58) -> Any:
    n1 = noise(nt, vec_sock, warp_scale, detail=4.0, rough=0.55)
    warped = vmath(nt, "ADD", vec_sock, vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1.outputs["Color"], vec1=(0.5, 0.5, 0.5)), scale=warp_amp))
    return noise(nt, warped, main_scale, detail=detail, rough=rough).outputs["Fac"]


def add_bump(nt: Any, height_sock: Any, bsdf: Any | None, strength: float, distance: float = 0.0015, normal_in: Any = None) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bmp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bmp.inputs["Normal"])
    if bsdf is not None: nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    return bmp.outputs["Normal"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, shader_sock: Any, out: Any, *, shadow_clear: bool = True) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if shadow_clear:
        lp = nt.nodes.new("ShaderNodeLightPath")
        nt.links.new(math_n(nt, "MULTIPLY", alpha_sock, math_n(nt, "SUBTRACT", v0=1.0, s1=lp.outputs["Is Shadow Ray"], clamp=True), clamp=True), ms.inputs["Fac"])
    else:
        nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(shader_sock, ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def _dot_ni_feather(nt: Any, power: float = 2.10, lo: float = 0.14, hi: float = 0.88) -> Any:
    """True volumetric edge feathering `abs(dot(N, I))^power` -> strictly 0.000 at silhouette edges."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    return math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=power, clamp=True), map_range(nt, dot_ni, lo, hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)


def _cyl_feather(nt: Any, power: float = 2.10, lo: float = 0.14, hi: float = 0.88) -> Any:
    """View-angle-invariant radial edge feathering around local X axis (0.0 at silhouette, 1.0 at centerline even at 19 deg in 1620!)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    vt_n, vt_i = nt.nodes.new("ShaderNodeVectorTransform"), nt.nodes.new("ShaderNodeVectorTransform")
    for vt, src in ((vt_n, geom.outputs["Normal"]), (vt_i, geom.outputs["Incoming"])):
        vt.vector_type, vt.convert_from, vt.convert_to = "VECTOR", "WORLD", "OBJECT"
        nt.links.new(src, vt.inputs["Vector"])
    n_rad = vmath(nt, "NORMALIZE", vmath(nt, "MULTIPLY", vt_n.outputs["Vector"], vec1=(0.0, 1.0, 1.0)))
    i_rad = vmath(nt, "NORMALIZE", vmath(nt, "MULTIPLY", vt_i.outputs["Vector"], vec1=(0.0, 1.0, 1.0)))
    dot_r = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", n_rad, i_rad), clamp=True)
    return math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_r, v1=power, clamp=True), map_range(nt, dot_r, lo, hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _axial_uv_fade(nt: Any, in_hi: float = 0.18, out_lo: float = 0.80) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep.inputs["Vector"])
    u = sep.outputs["X"]
    return math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, in_hi, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u, out_lo, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)


def _build_afterburner_plume() -> bpy.types.Material:
    """AgX feathered supersonic outer sheath using cylindrical radial feathering (roars full-length at 0680, 1620 & 1955!)."""
    mat, nt, out = new_mat("Mat_Cat_AfterburnerPlume")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    exit_f = map_range(nt, sep.outputs["X"], -0.22, -0.01, 1.0, 0.28, "SMOOTHSTEP")
    tail_f = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -4.55, -0.08, 0.0, 1.0, "SMOOTHSTEP"), v1=1.42, clamp=True)
    turb = domain_warp_noise(nt, obj_vec(nt, None, (0.75, 2.4, 2.4)), 2.2, 0.22, 5.4, detail=5.5, rough=0.58)
    feath = _cyl_feather(nt, power=2.15, lo=0.14, hi=0.90)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.18, 0.84, 0.42, 1.0, "SMOOTHSTEP"), clamp=True), math_n(nt, "MULTIPLY", exit_f, tail_f, clamp=True), clamp=True)
    root_blue = map_range(nt, sep.outputs["X"], -1.05, -0.05, 0.0, 0.62, "SMOOTHSTEP")
    c_amber = mix_n(nt, "RGBA", map_range(nt, feath, 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    col = mix_n(nt, "RGBA", root_blue, AMBER_GOLD, MACH_BLUE, a_sock=c_amber)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, v1=4.4), out)
    return mat


def _build_afterburner_core() -> bpy.types.Material:
    """Feathered hot blue-white root to molten amber-gold supersonic core (cylindrical radial feathering -> vivid at 1620/1955!)."""
    mat, nt, out = new_mat("Mat_Cat_AfterburnerCore")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    axial = math_n(nt, "POWER", map_range(nt, sep.outputs["X"], -3.45, -0.04, 0.0, 1.0, "SMOOTHSTEP"), v1=1.24, clamp=True)
    turb = domain_warp_noise(nt, obj_vec(nt, None, (0.90, 2.6, 2.6)), 2.5, 0.16, 6.0, detail=5.0, rough=0.56)
    feath = _cyl_feather(nt, power=2.15, lo=0.14, hi=0.90)
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.18, 0.84, 0.58, 1.0, "SMOOTHSTEP"), clamp=True), axial, clamp=True)
    throat_blue = map_range(nt, sep.outputs["X"], -1.25, -0.06, 0.0, 0.64, "SMOOTHSTEP")
    c_gold = mix_n(nt, "RGBA", map_range(nt, feath, 0.22, 0.86, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    col = mix_n(nt, "RGBA", throat_blue, AMBER_GOLD, (0.48, 0.72, 1.0, 1.0), a_sock=c_gold)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, v1=8.2), out)
    return mat


def _build_mach_diamond_node() -> bpy.types.Material:
    """Soft volumetric-feathered 3D Mach shock-diamond focal pods (cylindrical feather -> crisp diamonds at 0680, 1620 & 1955!)."""
    mat, nt, out = new_mat("Mat_Cat_MachDiamondNode")
    turb = domain_warp_noise(nt, obj_vec(nt, None, (1.5, 3.0, 3.0)), 2.8, 0.12, 6.8, detail=4.5, rough=0.55)
    feath = _cyl_feather(nt, power=2.20, lo=0.16, hi=0.92)
    sig = math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.16, 0.86, 0.70, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, feath, 0.20, 0.88, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD)
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", sig, v1=13.5), out)
    return mat


def _build_flameholder_glow() -> bpy.types.Material:
    """Recessed glowing F414 afterburner flameholder ring (0.0 before f=618 -> blazing amber on full afterburner)."""
    mat, nt, bsdf, _ = new_mat("Mat_Cat_FlameholderGlow", principled=True)
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 6.0, detail=5.0, rough=0.60).outputs["Fac"]
    gv = nt.nodes.new("ShaderNodeValue"); gv.name, gv.outputs[0].default_value = "Flameholder_Glow", 0.0
    nt.links.new(mix_n(nt, "RGBA", turb, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.2, 0.85, 0.72, 1.15), gv.outputs[0]), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.04, 0.035, 0.035, 1.0)), (("Metallic",), 0.88), (("Roughness",), 0.42)))
    return mat


def _build_jbd_blast_wash() -> bpy.types.Material:
    """Organic twin-nozzle feathered AgX molten amber-gold JBD flame wash (`abs(dot(N,I))^2.25 * noise`, ZERO blocky polygons!)."""
    mat, nt, out = new_mat("Mat_Cat_JbdBlastWash")
    sep_uv = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["UV"], sep_uv.inputs["Vector"])
    u, v = sep_uv.outputs["X"], sep_uv.outputs["Y"]
    eu = math_n(nt, "MULTIPLY", map_range(nt, u, 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, u, 0.26, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    ev = math_n(nt, "MULTIPLY", map_range(nt, v, 0.06, 0.30, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, v, 0.70, 0.94, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    billow = domain_warp_noise(nt, obj_vec(nt, None, (1.10, 1.25, 1.25)), 1.7, 0.68, 3.2, detail=5.5, rough=0.58)
    wisp = domain_warp_noise(nt, obj_vec(nt, None, (2.20, 2.35, 2.35)), 2.4, 0.46, 5.2, detail=4.5, rough=0.54)
    turb_m = math_n(nt, "MULTIPLY", map_range(nt, billow, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, wisp, 0.24, 0.78, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    feath = _dot_ni_feather(nt, power=2.25, lo=0.16, hi=0.90)
    mask = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", eu, ev), feath, clamp=True), turb_m, clamp=True)
    hot = map_range(nt, u, 0.02, 0.48, 1.0, 0.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, billow, 0.38, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(math_n(nt, "ADD", v0=0.55, s1=math_n(nt, "MULTIPLY", hot, v1=9.2)), em.inputs["Strength"])
    vap = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(vap, ((("Base Color",), (0.34, 0.30, 0.27, 1.0)), (("Roughness",), 0.95), (("Specular IOR Level", "Specular"), 0.03), (("Emission Color", "Emission"), AMBER_DEEP), (("Emission Strength",), 0.18)))
    ms_fv = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(hot, ms_fv.inputs["Fac"]); nt.links.new(vap.outputs["BSDF"], ms_fv.inputs[1]); nt.links.new(em.outputs["Emission"], ms_fv.inputs[2])
    alpha = math_n(nt, "MULTIPLY", mask, map_range(nt, hot, 0.0, 1.0, 0.24, 0.56, "SMOOTHSTEP"), clamp=True)
    mix_transparent(nt, alpha, ms_fv.outputs["Shader"], out, shadow_clear=True)
    return mat


def _build_steam_wispy(
    name: str, scale: VEC3, max_alpha: float, em_str: float, tint: RGBA, *,
    feather_pow: float = 2.15, longitudinal_streak: bool = False, cyl_feath: bool = False,
    soft_billow: bool = False, use_uv_fade: bool = True,
) -> bpy.types.Material:
    """Volumetric wispy steam (`abs(dot(N,I))^power`, optional cylindrical feather for 1620 or ultra-soft billow for 1868/1955)."""
    mat, nt, out = new_mat(name)
    vec = obj_vec(nt, None, scale)
    ws = (0.72, 0.44, 1.95, 3.8, 0.48, 1.45, 0.28, 3.40, 3.5, 0.46) if soft_billow else (1.85, 0.56, 4.4, 7.0, 0.64, 3.60, 0.38, 8.2, 6.0, 0.62)
    wisp = domain_warp_noise(nt, vec, ws[0], ws[1], ws[2], detail=ws[3], rough=ws[4])
    fil = domain_warp_noise(nt, vec, ws[5], ws[6], ws[7], detail=ws[8], rough=ws[9])
    cloud = math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.34, 0.76, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, fil, 0.26, 0.78, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    if longitudinal_streak:
        jv = obj_vec(nt, None, (scale[0] * 0.24, scale[1] * 2.60, scale[2] * 2.60))
        cloud = math_n(nt, "MULTIPLY", cloud, map_range(nt, domain_warp_noise(nt, jv, 1.4, 0.40, 3.8, detail=4.5, rough=0.56), 0.26, 0.74, 0.34, 1.0, "SMOOTHSTEP"), clamp=True)
    f_sock = _cyl_feather(nt, power=feather_pow, lo=0.14, hi=0.88) if cyl_feath else _dot_ni_feather(nt, power=feather_pow, lo=0.14, hi=0.88)
    env = math_n(nt, "MULTIPLY", f_sock, _axial_uv_fade(nt, 0.14, 0.84), clamp=True) if use_uv_fade else f_sock
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cloud, env), v1=max_alpha, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.inputs["Base Color"].default_value = tint
    set_bsdf(bsdf, ((("Roughness",), 0.94), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Subsurface Weight", "Subsurface"), 0.45), (("Emission Color", "Emission"), tint), (("Emission Strength",), em_str)))
    mix_transparent(nt, alpha, bsdf.outputs["BSDF"], out, shadow_clear=True)
    return mat

def _build_water_brake_spray(name: str, scale_f: float, max_a: float, em_hi: float, c_lo: RGBA) -> bpy.types.Material:
    """High-energy aerated white-cyan cavitation foam & hydraulic spray jets (`abs(dot(N,I))^2.0`, shadow_bypass)."""
    mat, nt, out = new_mat(name)
    foam = map_range(nt, domain_warp_noise(nt, obj_vec(nt, None, (scale_f, scale_f, scale_f)), 1.9, 0.48, 5.2, detail=5.5, rough=0.58), 0.30, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    env = math_n(nt, "MULTIPLY", _dot_ni_feather(nt, power=1.95, lo=0.14, hi=0.88), _axial_uv_fade(nt, 0.10, 0.84), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", foam, env), v1=max_a, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", foam, c_lo, (1.0, 1.0, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, foam, 0.0, 1.0, 0.95, em_hi), em.inputs["Strength"])
    mix_transparent(nt, alpha, em.outputs["Emission"], out, shadow_clear=True)
    return mat

def _build_water_brake_water() -> bpy.types.Material:
    """Vivid translucent hydraulic cyan-blue water (`Transmission 0.90`, `Backfacing -> Transparent`, `VolumeAbsorption Density 6.5`)."""
    mat, nt, out = new_mat("Mat_Cat_WaterBrakeWater")
    swirl = domain_warp_noise(nt, obj_vec(nt, None, (2.2, 3.6, 3.6)), 2.2, 0.48, 5.8, detail=6.0, rough=0.56)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.04, 0.42, 0.78, 1.0)), (("Roughness",), 0.04), (("IOR",), 1.333), (("Transmission Weight", "Transmission"), 0.90), (("Specular IOR Level", "Specular"), 0.52), (("Coat Weight", "Clearcoat"), 0.22), (("Coat Roughness", "Clearcoat Roughness"), 0.03)))
    add_bump(nt, swirl, bsdf, strength=0.34, distance=0.008)
    geom, tr_bf, ms_bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geom.outputs["Backfacing"], ms_bf.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], ms_bf.inputs[1]); nt.links.new(tr_bf.outputs["BSDF"], ms_bf.inputs[2])
    shadow_bypass(nt, ms_bf.outputs["Shader"], out)
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value, vol.inputs["Density"].default_value = (0.03, 0.36, 0.72, 1.0), 6.5
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat

def _build_diegetic_glow(name: str, c_lo: RGBA, c_hi: RGBA, str_lo: float, str_hi: float, *, power: float = 1.65) -> bpy.types.Material:
    """Feathered additive diegetic glow (for steam force chevrons, hydraulic energy rings, lock highlight & shear starburst)."""
    mat, nt, out = new_mat(name)
    turb = domain_warp_noise(nt, obj_vec(nt, None, (2.2, 2.2, 2.2)), 2.0, 0.20, 4.5, detail=4.0, rough=0.55)
    feath = _dot_ni_feather(nt, power=power, lo=0.10, hi=0.90)
    sig = math_n(nt, "MULTIPLY", feath, map_range(nt, turb, 0.15, 0.85, 0.65, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, feath, 0.15, 0.85, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi)
    _add_em_bypass(nt, col, map_range(nt, sig, 0.0, 1.0, str_lo, str_hi), out)
    return mat

def _build_spark_amber() -> bpy.types.Material:
    """Razor-hot tapered incandescent steel sparks (AgX molten amber-gold core cooling cleanly toward spark tail)."""
    mat, nt, out = new_mat("Mat_Cat_SparkAmber")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    flk = domain_warp_noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 2.0, 0.28, 6.0, detail=4.0, rough=0.50)
    hot = map_range(nt, sep.outputs["Z"], -0.06, 0.06, 1.0, 0.30, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "MULTIPLY", hot, map_range(nt, flk, 0.2, 0.85, 0.4, 1.0, "SMOOTHSTEP"), clamp=True), AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(map_range(nt, hot, 0.0, 1.0, 8.5, 22.0), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat

def _build_stencil_brand() -> bpy.types.Material:
    """Crisp neutral weathered naval stencil (`CAT-1 // GOYAL S MO` & hull number `73`), matte off-white."""
    mat, nt, bsdf, _ = new_mat("Mat_Cat_StencilBrand", principled=True)
    grit = noise(nt, obj_vec(nt, None, (6.5, 6.5, 6.5)), 18.0, detail=6.0, rough=0.65).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, grit, 0.25, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (0.72, 0.74, 0.76, 1.0), (0.95, 0.96, 0.98, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, grit, 0.0, 1.0, 0.70, 0.88), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.02), (("Specular IOR Level", "Specular"), 0.28)))
    add_bump(nt, grit, bsdf, strength=0.14, distance=0.0012)
    return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, bpy.types.Material]:
    """Build all 100% local-space (`coord_object=None`) shadow-bypassed AgX VFX shaders for Ep #16."""
    _ = local_roots
    return {
        "afterburner_plume": _build_afterburner_plume(), "afterburner_core": _build_afterburner_core(),
        "afterburner_diamond": _build_mach_diamond_node(), "flameholder_glow": _build_flameholder_glow(),
        "jbd_blast_wash": _build_jbd_blast_wash(), "water_brake_water": _build_water_brake_water(),
        "steam_plume": _build_steam_wispy("Mat_Cat_SteamPlume", (1.65, 1.65, 1.65), 0.46, 0.22, (0.97, 0.99, 1.0, 1.0), feather_pow=2.15),
        "steam_catapult_trail": _build_steam_wispy("Mat_Cat_SteamCatapultTrail", (0.90, 1.65, 1.65), 0.68, 0.36, (0.97, 0.99, 1.0, 1.0), feather_pow=2.00, longitudinal_streak=True, cyl_feath=True, soft_billow=True),
        "wb_slot_steam": _build_steam_wispy("Mat_Cat_WbSlotSteam", (1.15, 1.15, 1.15), 0.42, 0.18, (0.95, 0.98, 1.0, 1.0), feather_pow=2.20, soft_billow=True),
        "bow_deck_steam": _build_steam_wispy("Mat_Cat_BowDeckSteam", (0.72, 0.72, 0.72), 0.36, 0.18, (0.94, 0.96, 0.99, 1.0), feather_pow=2.25, soft_billow=True),
        "steam_chamber_mist": _build_steam_wispy("Mat_Cat_SteamChamberMist", (1.85, 1.85, 1.85), 0.50, 0.38, (0.96, 0.99, 1.0, 1.0), feather_pow=2.00, longitudinal_streak=True),
        "steam_slot_puff": _build_steam_wispy("Mat_Cat_SteamSlotPuff", (2.10, 2.10, 2.10), 0.36, 0.20, (0.97, 0.99, 1.0, 1.0), feather_pow=2.25),
        "water_brake_spray": _build_water_brake_spray("Mat_Cat_WaterBrakeSpray", 1.55, 0.64, 2.20, (0.82, 0.97, 1.0, 1.0)),
        "cavitation_foam": _build_water_brake_spray("Mat_Cat_CavitationFoam", 1.95, 0.86, 2.90, (0.86, 0.97, 1.0, 1.0)),
        "water_brake_energy": _build_diegetic_glow("Mat_Cat_WaterBrakeEnergy", (0.04, 0.56, 0.98, 1.0), (0.48, 0.94, 1.0, 1.0), 0.4, 3.8, power=1.60),
        "steam_chevron_glow": _build_diegetic_glow("Mat_Cat_SteamChevronGlow", DIEGETIC_CYAN, AMBER_GOLD, 1.8, 11.5, power=1.30),
        "diegetic_lock_glow": _build_diegetic_glow("Mat_Cat_DiegeticLockGlow", AMBER_DEEP, AMBER_GOLD, 0.8, 7.6, power=1.65),
        "holdback_shear_flash": _build_diegetic_glow("Mat_Cat_HoldbackShearFlash", (1.0, 0.68, 0.18, 1.0), (1.0, 0.96, 0.82, 1.0), 5.0, 20.0, power=0.80),
        "holdback_shear_rim": _build_diegetic_glow("Mat_Cat_HoldbackShearRim", AMBER_DEEP, AMBER_GOLD, 2.2, 9.0, power=0.75),
        "spark_amber": _build_spark_amber(), "stencil_brand": _build_stencil_brand(),
    }
