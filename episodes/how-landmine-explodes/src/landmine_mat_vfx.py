"""landmine_mat_vfx.py — Blender 5.3 Node Helpers & AgX Shadow-Bypassed VFX Shaders (Ep #07 R2, <= 340 lines).

100% local-space (`TexCoord(object=local_root).Object`), Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT,
`[6]/[7]->[2]` RGBA), 2-stage domain-warped organic 3D `Noise` (ZERO Voronoi), calibrated AgX molten amber-gold
`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)` + volcanic soot, wispy `Shock_Ring_Strength=2.8`, sunlit khaki-ochre
`dirt_dust`, and sequential Fresnel diegetic pulse helper.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

AMBER_DEEP: RGBA = (1.0, 0.22, 0.003, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.48, 0.014, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.74, 0.080, 1.0)
SOOT_BLACK: RGBA = (0.006, 0.0055, 0.005, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for object-space shaders."""
    if not local_roots:
        return None
    fallback = local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)
    return next((local_roots[k] for k in keys if local_roots.get(k) is not None), fallback)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with an OutputMaterial (and optional Principled BSDF)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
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
    """Local-space `TexCoord(object=local_root).Object` vector with optional Mapping scale."""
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
    for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist)):
        ns.inputs[k].default_value = float(v)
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
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route Shadow Rays to Transparent BSDF so VFX shells never cast dark opaque shadows."""
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.95) -> Any:
    """2-stage low-frequency domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=3.5, rough=0.52, dist=0.45).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def make_pulse_mat(base_mat: Any, name: str, val_name: str, em_rgba: RGBA = (1.0, 0.66, 0.08, 1.0)) -> Any:
    """Clone `base_mat` and wire an animatable Fresnel gold/amber diegetic highlight pulse (`0.0 -> 1.6`)."""
    old = bpy.data.materials.get(name)
    if old is not None: bpy.data.materials.remove(old)
    mat = base_mat.copy(); mat.name = name; nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None: return mat
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value = 0.46; val.name, val.outputs[0].default_value = val_name, 0.0
    rim = map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.35, 1.15, "SMOOTHSTEP")
    if "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value = em_rgba
    if "Emission Strength" in bsdf.inputs: nt.links.new(math_n(nt, "MULTIPLY", val.outputs[0], rim), bsdf.inputs["Emission Strength"])
    return mat


def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.55) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def _build_primer_spark(vfx_root: Any) -> bpy.types.Material:
    """Golden-amber percussion primer / detonator ignition core (Strength=10.5, zero peach tint, shadow bypass)."""
    mat, nt, out = new_mat("Mat_Mine_Primer_Spark")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (5.0, 5.0, 5.0)), 6.0, 0.06, 14.0, detail=4.5, rough=0.58, dist=0.80)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.38, 1.85), map_range(nt, turb, 0.20, 0.78, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Primer_Spark_Strength", 10.5
    col1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.58, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.42, 0.010, 1.0), (1.0, 0.62, 0.050, 1.0))
    col2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.60, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.62, 0.050, 1.0), (1.0, 0.86, 0.220, 1.0), a_sock=col1)
    _add_em_bypass(nt, col2, math_n(nt, "MULTIPLY", sig, val.outputs[0]), out)
    return mat


def _gen_r_local(nt: Any, center: VEC3 = (0.5, 0.5, 0.5)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return vmath(nt, "LENGTH", vmath(nt, "SCALE", vmath(nt, "SUBTRACT", tc.outputs["Generated"], vec1=center), scale=2.0))


def _build_vol_fire_mat(name: str, val_name: str, vfx_root: Any, scale_v: VEC3, s1: float, s2: float, dens_lo: float, dens_hi: float, em_hi: float, soot_col: RGBA = (0.015, 0.014, 0.013, 1.0), center: VEC3 = (0.5, 0.5, 0.5)) -> bpy.types.Material:
    mat, nt, out = new_mat(name); r_loc = _gen_r_local(nt, center)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, scale_v), s1, 0.28, s2, detail=6.0, rough=0.60, dist=1.05)
    cloud = math_n(nt, "MULTIPLY", map_range(nt, r_loc, 0.35, 0.98, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    tongues = math_n(nt, "MULTIPLY", map_range(nt, r_loc, 0.26, 0.72, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.42, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    inner_c = math_n(nt, "MULTIPLY", map_range(nt, r_loc, 0.0, 0.44, 0.92, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.24, 0.66, 0.38, 1.0, "SMOOTHSTEP"), clamp=True)
    heat = math_n(nt, "MAXIMUM", tongues, inner_c, clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, 1.0
    dens = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cloud, mix_n(nt, "FLOAT", heat, dens_hi, dens_lo)), val.outputs[0])
    em_c1 = mix_n(nt, "RGBA", map_range(nt, heat, 0.08, 0.58, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0))
    em_c2 = mix_n(nt, "RGBA", map_range(nt, heat, 0.62, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.68, 0.035, 1.0), (1.0, 0.88, 0.220, 1.0), a_sock=em_c1)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value, vol.inputs["Absorption Color"].default_value = soot_col, 0.35, (0.010, 0.009, 0.008, 1.0)
    nt.links.new(dens, vol.inputs["Density"]); nt.links.new(em_c2, vol.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, 0.06, 0.94, 0.0, em_hi, "SMOOTHSTEP"), val.outputs[0]), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"]); return mat


def _build_feathered_fire_mat(name: str, val_name: str, vfx_root: Any, scale_v: VEC3, s1: float, s2: float, soot_cut: float = 0.46, em_lo: float = 4.2, em_hi: float = 11.5) -> bpy.types.Material:
    """Multi-shell feathered AgX fireball: deep crimson -> molten amber-gold (6-13) erupting out of charcoal soot."""
    mat, nt, out = new_mat(name); geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    feather = math_n(nt, "POWER", dot_ni, v1=2.1, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, scale_v), s1, 0.32, s2, detail=6.5, rough=0.64, dist=1.18)
    heat = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.84), math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=1.15, clamp=True), v1=0.18), clamp=True)
    fire_m = map_range(nt, heat, max(0.05, soot_cut - 0.03), min(0.95, soot_cut + 0.08), 0.0, 1.0, "SMOOTHSTEP")
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, 1.0
    em_c1 = mix_n(nt, "RGBA", map_range(nt, heat, soot_cut, 0.68, 0.0, 1.0, "SMOOTHSTEP"), (0.85, 0.10, 0.001, 1.0), (1.0, 0.34, 0.006, 1.0))
    em_c2 = mix_n(nt, "RGBA", map_range(nt, heat, 0.68, 0.94, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.006, 1.0), (1.0, 0.62, 0.025, 1.0), a_sock=em_c1)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_c2, em.inputs["Color"]); nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, heat, soot_cut, 0.94, em_lo, em_hi, "SMOOTHSTEP"), val.outputs[0]), em.inputs["Strength"])
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.010, 0.009, 0.008, 1.0), (0.022, 0.019, 0.016, 1.0)), soot.inputs["Base Color"])
    set_bsdf(soot, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    mx_fs = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fire_m, mx_fs.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], mx_fs.inputs[1]); nt.links.new(em.outputs["Emission"], mx_fs.inputs[2])
    wisp_a = math_n(nt, "MULTIPLY", feather, map_range(nt, turb, 0.16, 0.72, 0.30, 0.96, "SMOOTHSTEP"), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MAXIMUM", wisp_a, math_n(nt, "MULTIPLY", feather, fire_m, clamp=True), clamp=True), val.outputs[0], clamp=True)
    tr, mx_tr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_tr.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_tr.inputs[1]); nt.links.new(mx_fs.outputs["Shader"], mx_tr.inputs[2])
    shadow_bypass(nt, mx_tr.outputs["Shader"], out); return mat


def _build_feathered_soot_mat(name: str, val_name: str, vfx_root: Any) -> bpy.types.Material:
    """Multi-shell feathered dense charcoal-black outer soot crown & base dust with fiery crevice underglow."""
    mat, nt, out = new_mat(name); geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    feather = math_n(nt, "POWER", dot_ni, v1=2.1, clamp=True)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.25, 1.25, 1.25)), 2.6, 0.30, 7.6, detail=6.0, rough=0.65, dist=1.12)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, 1.0
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.011, 0.010, 0.009, 1.0), (0.032, 0.026, 0.020, 1.0)), soot.inputs["Base Color"])
    set_bsdf(soot, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.02)))
    if "Emission Color" in soot.inputs: soot.inputs["Emission Color"].default_value = (1.0, 0.28, 0.004, 1.0)
    if "Emission Strength" in soot.inputs: nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.72, 0.94, 0.0, 1.9, "SMOOTHSTEP"), val.outputs[0]), soot.inputs["Emission Strength"])
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", feather, map_range(nt, turb, 0.20, 0.74, 0.0, 0.90, "SMOOTHSTEP"), clamp=True), val.outputs[0], clamp=True)
    tr, mx_tr = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx_tr.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_tr.inputs[1]); nt.links.new(soot.outputs["BSDF"], mx_tr.inputs[2])
    shadow_bypass(nt, mx_tr.outputs["Shader"], out); return mat


def _build_vol_smoke_mat(name: str, val_name: str, vfx_root: Any, soot_col: RGBA, dens_hi: float, glow_str: float, s1: float = 2.8, s2: float = 8.4) -> bpy.types.Material:
    mat, nt, out = new_mat(name); r_loc = _gen_r_local(nt)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.1, 1.1, 1.1)), s1, 0.26, s2, detail=5.5, rough=0.62, dist=1.10)
    cloud = math_n(nt, "MULTIPLY", map_range(nt, r_loc, 0.35, 0.98, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, 1.0
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = soot_col, 0.35, (1.0, 0.36, 0.008, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", cloud, v1=dens_hi), val.outputs[0]), vol.inputs["Density"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, r_loc, 0.15, 0.62, 1.0, 0.0, "SMOOTHSTEP"), map_range(nt, turb, 0.66, 0.92, 0.0, glow_str, "SMOOTHSTEP"), clamp=True), val.outputs[0]), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"]); return mat


def _build_shock_ring(_vfx_root: Any = None) -> bpy.types.Material:
    """Delicate thin feathered 360-deg Mach shockwave mist (grazing edge fades to 0.00, Strength=1.10, zero saucer!)."""
    mat, nt, out = new_mat("Mat_Mine_Shock_Ring")
    raw_v = obj_vec(nt, None)
    ripple = domain_warped_noise(nt, obj_vec(nt, None, (2.6, 2.6, 3.2)), 4.5, 0.14, 12.0, detail=5.5, rough=0.58, dist=0.80)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    edge_soft = map_range(nt, dot_ni, 0.08, 0.55, 0.0, 1.0, "SMOOTHSTEP")
    sep, comb = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(raw_v, sep.inputs["Vector"]); nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    z_soft = map_range(nt, math_n(nt, "ABSOLUTE", sep.outputs["Z"]), 0.015, 0.068, 1.0, 0.0, "SMOOTHSTEP")
    r_xy = vmath(nt, "LENGTH", comb.outputs["Vector"])
    r_soft = math_n(nt, "MULTIPLY", map_range(nt, r_xy, 0.88, 0.935, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, r_xy, 0.955, 1.00, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    ring = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", z_soft, r_soft, clamp=True), edge_soft, clamp=True), map_range(nt, ripple, 0.28, 0.82, 0.18, 0.88, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "Shock_Ring_Strength", 1.10
    col = mix_n(nt, "RGBA", map_range(nt, ring, 0.08, 0.58, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.62, 0.18, 1.0), (1.0, 0.84, 0.48, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", ring, val.outputs[0]), out)
    return mat


def _build_spark_amber(vfx_root: Any, varied_alpha: bool = False, name: str | None = None, str_range: tuple[float, float] = (8.0, 13.0), taper_z: bool = False) -> bpy.types.Material:
    """Incandescent molten amber-orange `(1.0, 0.24, 0.003) -> (1.0, 0.64, 0.025)` embers/tapered spark streaks."""
    mat, nt, out = new_mat(name or ("Mat_Mine_Airburst_Spark" if varied_alpha else "Mat_Mine_Spark_Amber"))
    n = noise(nt, obj_vec(nt, vfx_root), 18.0, detail=4.0, rough=0.55).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    if varied_alpha:
        oi = nt.nodes.new("ShaderNodeObjectInfo"); rnd = oi.outputs["Random"]
        tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        if taper_z:
            tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"]); zf = sep.outputs["Z"]
            nt.links.new(mix_n(nt, "RGBA", zf, (1.0, 0.22, 0.002, 1.0), (1.0, 0.64, 0.028, 1.0)), em.inputs["Color"])
            nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, rnd, 0.0, 1.0, str_range[0], str_range[1]), map_range(nt, zf, 0.0, 1.0, 0.35, 1.0)), em.inputs["Strength"])
            nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, zf, 0.0, 0.85, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, rnd, 0.0, 1.0, 0.55, 0.96), clamp=True), mx.inputs["Fac"])
        else:
            nt.links.new(mix_n(nt, "RGBA", rnd, (1.0, 0.36, 0.008, 1.0), (1.0, 0.72, 0.06, 1.0)), em.inputs["Color"])
            nt.links.new(map_range(nt, rnd, 0.0, 1.0, str_range[0], str_range[1]), em.inputs["Strength"])
            nt.links.new(map_range(nt, rnd, 0.0, 1.0, 0.45, 0.96), mx.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
        shadow_bypass(nt, mx.outputs["Shader"], out); return mat
    nt.links.new(mix_n(nt, "RGBA", n, (1.0, 0.36, 0.008, 1.0), (1.0, 0.74, 0.06, 1.0)), em.inputs["Color"])
    nt.links.new(map_range(nt, n, 0.18, 0.82, 14.0, 24.0), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out); return mat


def _build_shrapnel_rim() -> bpy.types.Material:
    """Incandescent molten-orange sheared steel splinter rim (`(1.0, 0.32, 0.005)`, Strength `6.5`, shadow bypass)."""
    mat, nt, out = new_mat("Mat_Mine_Shrapnel_Rim")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.32, 0.005, 1.0), 6.5
    shadow_bypass(nt, em.outputs["Emission"], out); return mat


def _build_dirt_dust(vfx_root: Any, name: str = "Mat_Mine_Dirt_Dust", max_a: float = 0.20, col_a: RGBA = (0.28, 0.21, 0.13, 1.0), col_b: RGBA = (0.42, 0.33, 0.22, 1.0)) -> bpy.types.Material:
    """Sunlit feathered proving-ground impact dust / post-blast smoke wisp (alpha <= 0.25, zero opaque blobs)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.4, 1.4, 1.8)), 3.8, 0.22, 9.5, detail=5.5, rough=0.62, dist=0.92)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=1.9, clamp=True), map_range(nt, wisp, 0.26, 0.80, 0.0, max_a, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_a, col_b), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.04), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out); return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all Cycles AgX-calibrated VFX materials (feathered fireball/soot, molten embers, wispy dust)."""
    vfx_root = pick_root(local_roots, "vfx", "canister", "hero")
    lift_root = pick_root(local_roots, "lift_jet", "env", "hero")
    air_root = pick_root(local_roots, "airburst", "vfx", "hero")
    return {
        "primer_spark": _build_primer_spark(vfx_root),
        "lift_charge": _build_vol_fire_mat("Mat_Mine_Lift_Charge", "Lift_Charge_Strength", lift_root, (2.2, 2.2, 1.4), 3.2, 8.0, 4.0, 9.5, 13.5, soot_col=(0.045, 0.042, 0.038, 1.0), center=(0.5, 0.5, 0.42)),
        "lift_smoke": _build_vol_smoke_mat("Mat_Mine_Lift_Smoke", "Lift_Smoke_Strength", lift_root, (0.062, 0.058, 0.054, 1.0), 6.2, 0.65, 3.6, 9.2),
        "lift_ember": _build_spark_amber(lift_root, varied_alpha=True, name="Mat_Mine_Lift_Ember", str_range=(6.5, 13.5)),
        "airburst_core": _build_feathered_fire_mat("Mat_Mine_Airburst_Core", "Airburst_Core_Strength", air_root, (1.45, 1.45, 1.45), 2.8, 7.6, soot_cut=0.46, em_lo=4.4, em_hi=9.6),
        "airburst_fire": _build_feathered_fire_mat("Mat_Mine_Airburst_Fire", "Airburst_Fire_Strength", air_root, (1.25, 1.25, 1.25), 2.4, 6.8, soot_cut=0.50, em_lo=2.4, em_hi=7.8),
        "airburst_smoke": _build_feathered_soot_mat("Mat_Mine_Airburst_Smoke", "Airburst_Smoke_Strength", air_root),
        "crater_plume": _build_dirt_dust(air_root, "Mat_Mine_Crater_Plume", max_a=0.78, col_a=(0.016, 0.013, 0.010, 1.0), col_b=(0.055, 0.042, 0.030, 1.0)),
        "shock_ring": _build_shock_ring(),
        "spark_amber": _build_spark_amber(air_root, varied_alpha=False),
        "airburst_spark": _build_spark_amber(air_root, varied_alpha=True, name="Mat_Mine_Airburst_Spark", str_range=(7.5, 12.8), taper_z=True),
        "shrapnel_rim": _build_shrapnel_rim(),
        "dirt_dust": _build_dirt_dust(vfx_root),
        "aftermath_wisp": _build_dirt_dust(air_root, "Mat_Mine_Aftermath_Wisp", max_a=0.15, col_a=(0.24, 0.20, 0.15, 1.0), col_b=(0.44, 0.36, 0.27, 1.0)),
    }
