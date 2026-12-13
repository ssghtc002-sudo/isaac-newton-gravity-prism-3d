"""rocket_mat_nodes.py — Reusable Blender 5.3 Safe Shader Node Primitives for S2-28 (<= 350 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("rocket") or local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)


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
        if isinstance(s, (int, float)):
            m.inputs[idx].default_value = float(s)
        elif s is not None:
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
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.clamp_factor = dtype, clamp
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a_val, b_val
    nt.links.new(fac, mx.inputs[0]) if not isinstance(fac, (int, float)) else setattr(mx.inputs[0], "default_value", float(fac))
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue")
    vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float = 0.002, normal_in: Any = None) -> Any:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return bp.outputs["Normal"]


def domain_warped_noise(nt: Any, vec_sock: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.20) -> Any:
    n1 = noise(nt, vec_sock, s1, detail=4.5, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", vec_sock, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, ms = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], ms.inputs["Fac"])
    nt.links.new(shader_sock, ms.inputs[1]); nt.links.new(tr.outputs["BSDF"], ms.inputs[2])
    nt.links.new(ms.outputs["Shader"], out.inputs["Surface"])


def mix_transparent(nt: Any, alpha_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, ms = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, ms.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], ms.inputs[1]); nt.links.new(shader_sock, ms.inputs[2])
    shadow_bypass(nt, ms.outputs["Shader"], out)


def wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def facing_core(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def facing_rim(nt: Any, blend: float = 0.34, power: float = 2.0) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=power, clamp=True)


def scroll_vec_z(nt: Any, local_root: Any, scale: VEC3, phase_name: str) -> Any:
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(val_node(nt, phase_name, 0.0), comb.inputs["Z"])
    return vmath(nt, "ADD", obj_vec(nt, local_root, scale), s1=comb.outputs["Vector"])


def wave_z(nt: Any, vec_sock: Any, scale: float, dist: float, phase_nm: str, profile: str = "SAW") -> Any:
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Z", profile
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = float(scale), float(dist)
    nt.links.new(vec_sock, wv.inputs["Vector"]); nt.links.new(val_node(nt, phase_nm, 0.0), wv.inputs["Phase Offset"])
    return wv.outputs["Fac"]


def abs_dot_ni_pow(nt: Any, power: float, *, front_only_att: float | None = None) -> Any:
    """Exact `abs(dot(N, I))^power` Fresnel silhouette feathering (zero hard shell edges, optional backfacing attenuation)."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"])
    core = math_n(nt, "POWER", math_n(nt, "ABSOLUTE", dot_ni, clamp=True), v1=float(power), clamp=True)
    if front_only_att is None:
        return core
    bf = mix_n(nt, "FLOAT", geom.outputs["Backfacing"], 1.0, float(front_only_att))
    return math_n(nt, "MULTIPLY", core, bf, clamp=True)


def gauss_z(nt: Any, z_sock: Any, z_center: float, width: float) -> Any:
    """Noiseless analytical axial Gaussian `exp(-((z - z_center) / width)^2)` for silky Mach shock-diamond nodes."""
    dz = math_n(nt, "DIVIDE", math_n(nt, "SUBTRACT", z_sock, v1=float(z_center)), v1=max(1e-4, float(width)))
    neg_sq = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", dz, dz), v1=-1.0)
    return math_n(nt, "EXPONENT", neg_sq, clamp=True)


def wire_feathered_fire(
    nt: Any, alpha_sock: Any, fire_fac_sock: Any, fire_col_sock: Any, fire_str_sock: Any, out: Any,
    *, soot_rgba: RGBA = (0.018, 0.016, 0.018, 1.0),
) -> None:
    """AgX-safe multi-shell feathered `MixShader(Transparent, MixShader(Soot, FireEmission))` + `shadow_bypass`."""
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), soot_rgba), (("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(fire_col_sock, em.inputs["Color"]); nt.links.new(fire_str_sock, em.inputs["Strength"])
    ms_fs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fire_fac_sock, ms_fs.inputs["Fac"])
    nt.links.new(soot.outputs["BSDF"], ms_fs.inputs[1]); nt.links.new(em.outputs["Emission"], ms_fs.inputs[2])
    mix_transparent(nt, alpha_sock, ms_fs.outputs["Shader"], out)


def add_brushed_metal_breakup(nt: Any, bsdf: Any, coord_obj: Any, *, r_lo: float = 0.34, r_hi: float = 0.60) -> None:
    """Blend fine circumferential brushed-metal lathe streaks into Roughness and micro-Bump (100% local space)."""
    brush = noise(nt, obj_vec(nt, coord_obj, (3.0, 3.0, 52.0)), 2.4, detail=8.0, rough=0.68).outputs["Fac"]
    br_r = map_range(nt, brush, 0.18, 0.84, r_lo, r_hi, "SMOOTHSTEP")
    if bsdf.inputs["Roughness"].is_linked:
        r_src = bsdf.inputs["Roughness"].links[0].from_socket
        for lk in list(bsdf.inputs["Roughness"].links):
            nt.links.remove(lk)
        pbr_r = map_range(nt, r_src, 0.05, 0.90, r_lo + 0.06, r_hi, "SMOOTHSTEP")
        nt.links.new(mix_n(nt, "FLOAT", 0.55, r_lo, r_hi, a_sock=pbr_r, b_sock=br_r), bsdf.inputs["Roughness"])
    else:
        nt.links.new(br_r, bsdf.inputs["Roughness"])
    n_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    add_bump(nt, brush, bsdf, strength=0.09, distance=0.0006, normal_in=n_in)

