"""revolver_mat_vfx.py — AgX Molten Bore/Gap Fire, Hollow Annular Muzzle Blast, Mach Wake & Sparks (ZERO Glass, <= 240 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return mat, nt, out


def _obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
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


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def _math(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
            nt.links.new(s, m.inputs[idx])
        elif v is not None:
            m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]


def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath")
    vm.operation = op
    nt.links.new(s0, vm.inputs[0])
    if s1 is not None:
        nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None:
        vm.inputs[1].default_value = vec1
    if scale is not None:
        vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def _map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac_sock, (int, float)):
        mx.inputs[0].default_value = float(fac_sock)
    else:
        nt.links.new(fac_sock, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.55) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO cellular/Voronoi webs)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.5, rough=0.58, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so optical/VFX meshes never cast dark shadows."""
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"])
    nt.links.new(surf_sock, bypass.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], bypass.inputs[2])
    nt.links.new(bypass.outputs["Shader"], out.inputs["Surface"])


def _soft_fresnel(nt: Any, blend: float = 0.45, power: float = 1.45) -> Any:
    """Soft edge-feathering factor (`1.0` facing camera -> `0.0` at grazing silhouette edges)."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    inv = _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True)
    return _math(nt, "POWER", inv, v1=float(power), clamp=True)


def _emissive_flame_out(nt: Any, alpha_sock: Any, color_sock: Any, strength_sock: Any, out: Any) -> None:
    """Pure `MixShader(Transparent, Emission)` with Shadow Bypass (ZERO diffuse brown smudge)."""
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(color_sock, em.inputs["Color"])
    nt.links.new(strength_sock, em.inputs["Strength"])
    nt.links.new(alpha_sock, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def build_blast_fire_vol(hero: Any) -> bpy.types.Material:
    """2-stage domain-warped 3D organic AgX molten amber-gold chamber & bore propellant fire (surface Emission)."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Fire_Vol")
    ov = _obj_vec(nt, hero, (20.0, 110.0, 110.0))
    turb = _domain_warped_noise(nt, ov, 1.8, 0.45, 4.2, detail=8.0, rough=0.66, dist=1.45)
    fine = _noise(nt, _obj_vec(nt, hero, (42.0, 210.0, 210.0)), 3.2, detail=6.0, rough=0.64, dist=0.90).outputs["Fac"]
    t_mix = _mix(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = _map_range(nt, t_mix, 0.28, 0.76, 0.0, 1.0, "SMOOTHSTEP")

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_lo = _map_range(nt, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    ax_hi = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, sep.outputs["X"], 0.86, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ax = _math(nt, "MULTIPLY", ax_lo, ax_hi, clamp=True)
    heat = _map_range(nt, sep.outputs["X"], 0.04, 0.86, 0.28, 1.0, "SMOOTHSTEP")

    soft = _soft_fresnel(nt, blend=0.46, power=1.35)
    eroded = _map_range(nt, _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", ax, soft, clamp=True), _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.58), clamp=True), 0.0, 0.42, 0.0, 0.92, "SMOOTHSTEP")
    hot = _math(nt, "MULTIPLY", heat, turb_s, clamp=True)
    col_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.14, 0.62, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.008, 1.0), (1.0, 0.54, 0.020, 1.0))
    col_hot = _mix(nt, "RGBA", _map_range(nt, hot, 0.48, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.54, 0.020, 1.0), (1.0, 0.72, 0.048, 1.0), a_sock=col_mid)
    strength = _mix(nt, "FLOAT", hot, 13.0, 22.0)
    _emissive_flame_out(nt, eroded, col_hot, strength, out)
    return mat


def build_muzzle_blast_vol(hero: Any) -> bpy.types.Material:
    """Punchy 2-stage warped hollow-core AgX molten amber-gold muzzle & gap sunburst (`Strength 14-22`, ZERO brown smudge)."""
    mat, nt, out = _new_mat("Mat_Revolver_Muzzle_Blast_Vol")
    ov = _obj_vec(nt, hero)
    turb = _domain_warped_noise(nt, ov, 44.0, 0.014, 118.0, detail=9.0, rough=0.68, dist=1.60)
    fine = _noise(nt, ov, 240.0, detail=6.0, rough=0.64, dist=0.90).outputs["Fac"]
    t_mix = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=turb, b_sock=fine)
    turb_s = _map_range(nt, t_mix, 0.28, 0.76, 0.0, 1.0, "SMOOTHSTEP")

    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    r_yz = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(0.0, 1.0, 1.0)))
    rad_env = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, r_yz, 0.16, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soft = _soft_fresnel(nt, blend=0.45, power=1.45)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.62)
    mask = _map_range(nt, _math(nt, "SUBTRACT", rad_env, erode, clamp=True), 0.0, 0.40, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mask, soft, clamp=True), v1=0.94, clamp=True)

    hot = _math(nt, "MULTIPLY", rad_env, turb_s, clamp=True)
    col_mid = _mix(nt, "RGBA", _map_range(nt, hot, 0.10, 0.55, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.38, 0.010, 1.0), (1.0, 0.56, 0.022, 1.0))
    col_hot = _mix(nt, "RGBA", _map_range(nt, hot, 0.45, 0.85, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.56, 0.022, 1.0), (1.0, 0.70, 0.040, 1.0), a_sock=col_mid)
    strength = _mix(nt, "FLOAT", hot, 14.0, 22.0)
    _emissive_flame_out(nt, alpha, col_hot, strength, out)
    return mat


def build_blast_smoke_vol(hero: Any) -> bpy.types.Material:
    """Delicate wispy neutral-cool charcoal gunsmoke volume (low density, zero brown smudge)."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 38.0, 0.018, 92.0, detail=8.0, rough=0.68, dist=1.70)
    turb_s = _map_range(nt, turb, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.60)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.78), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", cool_t, (0.22, 0.23, 0.25, 1.0), (0.14, 0.15, 0.17, 1.0)), vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.25, 1.0)), _mix(nt, "FLOAT", cool_t, 2.2, 0.9)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Strength"].default_value = 0.34, 0.0
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_spark_ember() -> bpy.types.Material:
    """Incandescent AgX golden-amber gunpowder spark streaks with Shadow bypass."""
    mat, nt, out = _new_mat("Mat_Revolver_Spark_Ember")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.64, 0.06, 1.0), 130.0
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_vfx_and_glass_materials(hero: Any) -> dict[str, Any]:
    """Build pure AgX VFX materials (ZERO glass cylinder shader, ZERO geometric mach_wake)."""
    return {
        "blast_fire_vol": build_blast_fire_vol(hero),
        "muzzle_blast_vol": build_muzzle_blast_vol(hero),
        "blast_smoke_vol": build_blast_smoke_vol(hero),
        "spark_ember": build_spark_ember(),
    }
