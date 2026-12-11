"""tracer_mat_vfx.py — Episode #9 Blazing Crimson Strontium Flare, Mach Plume, Helical Sparks & Cutaway Glass (<= 240 lines).

Blender 5.3.0 Cycles safe: exact `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA),
100% local-space `TexCoord.Object` / `Generated`, ZERO `ShaderNodeTexVoronoi`, shadow bypass on all FX.
"""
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
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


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


def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, ns.inputs["Vector"])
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


def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def _shadow_bypass(nt: Any, vis_shader: Any, out: Any) -> None:
    lp, tr_s, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_s.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (vis_shader, bypass.inputs[1]), (tr_s.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.64, dist: float = 1.4) -> Any:
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.56, dist=0.65).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _build_crystal_cutaway_glass() -> bpy.types.Material:
    """Ultra-clean crystal cutaway glass edge sheen (zero blue fog wash over barrel/cartridge + shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Tracer_Sapphire_Cutaway")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.14
    rim_pow = _math(nt, "POWER", lw.outputs["Facing"], v1=3.6, clamp=True)
    bsdf.inputs["Base Color"].default_value = (0.76, 0.86, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.80
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.85, 0.02
    bsdf.inputs["Emission Color"].default_value = (0.52, 0.72, 1.0, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", rim_pow, v1=0.06), bsdf.inputs["Emission Strength"])
    fac = _math(nt, "MULTIPLY", _map_range(nt, rim_pow, 0.0, 1.0, 0.008, 0.22),
                _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.08), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.97, 0.985, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat


def _build_crimson_plasma_surface(
    name: str, root: Any, strength: float, radial_pow: float,
    col_tail: RGBA, col_mid: RGBA, col_head: RGBA, turb_scale: VEC3, alpha_mul: float = 1.0,
) -> bpy.types.Material:
    """Feathered surface-emissive crimson strontium plasma with 2-stage domain-warped 3D noise & shadow bypass."""
    mat, nt, out = _new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Generated.X = 1.0 at bullet tail nozzle -> 0.0 at rear flame tip
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.42, 0.0, 1.0, "SMOOTHSTEP"),
                  _map_range(nt, sep.outputs["X"], 0.94, 1.0, 1.0, 0.72, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    edge_soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=radial_pow, clamp=True)
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, turb_scale), 3.2, 0.28, 8.5, detail=6.0, rough=0.62, dist=1.2)
    flame_mask = _map_range(nt, _math(nt, "MULTIPLY", axial, _map_range(nt, turb, 0.16, 0.84, 0.45, 1.15, "SMOOTHSTEP")), 0.04, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    opac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", flame_mask, edge_soft, clamp=True), v1=alpha_mul, clamp=True)

    hot_t = _math(nt, "POWER", _math(nt, "MULTIPLY", sep.outputs["X"], edge_soft, clamp=True), v1=2.1, clamp=True)
    c_mid_mix = _mix(nt, "RGBA", _map_range(nt, sep.outputs["X"], 0.15, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_tail, col_mid)
    c_final = _mix(nt, "RGBA", _map_range(nt, hot_t, 0.42, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), col_head, a_sock=c_mid_mix)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_final, em.inputs["Color"])
    em_mod = _math(nt, "MULTIPLY", _map_range(nt, turb, 0.20, 0.82, 0.75, 1.35), _map_range(nt, sep.outputs["X"], 0.0, 1.0, 0.48, 1.35))
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=strength), em.inputs["Strength"])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((opac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_molten_spark_mat(root: Any) -> bpy.types.Material:
    """Blazing white-gold to incandescent ruby-crimson helical molten spark streak shader."""
    mat, nt, out = _new_mat("Mat_Tracer_Molten_Sparks")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    n = _noise(nt, _obj_vec(nt, root, (16.0, 48.0, 48.0)), 3.0, detail=4.0, rough=0.55).outputs["Fac"]
    # Sparks nearest bullet tail (X->1) burn white-hot gold; trailing sparks burn incandescent crimson-scarlet
    hot = _map_range(nt, _math(nt, "MULTIPLY", sep.outputs["X"], _map_range(nt, n, 0.2, 0.8, 0.75, 1.25)), 0.12, 0.95, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.15, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    c_red_org = _mix(nt, "RGBA", hot, (1.0, 0.03, 0.012, 1.0), (1.0, 0.36, 0.08, 1.0))
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", hot, v1=2.4, clamp=True), (0.0, 0.0, 0.0, 1.0), (1.0, 0.92, 0.72, 1.0), a_sock=c_red_org), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _map_range(nt, hot, 0.0, 1.0, 26.0, 64.0), _map_range(nt, n, 0.15, 0.85, 0.75, 1.25)), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    opac = _math(nt, "MULTIPLY", soft, _map_range(nt, sep.outputs["X"], 0.0, 0.18, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    for src, dst in ((opac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_fire_vol(
    name: str, root: Any, stretch: VEC3, s1: float, amp: float, s2: float, x_w: float, core_hi: float,
    hollow_w: float, dens_lo: float, dens_hi: float, scat_lo: RGBA, scat_hi: RGBA, aniso: float,
    em_pow: float, em_str: float, col_outer: RGBA, col_core: RGBA, col_pow: float,
) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` (`Surface` unlinked) with 2-stage domain-warped 3D `Noise`."""
    mat, nt, out = _new_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, stretch), s1, amp, s2, detail=8.0, rough=0.65, dist=1.55)
    turb_s = _map_range(nt, turb, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    sub_g = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    dist = _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub_g, vec1=(float(x_w), 1.0, 1.0)))
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.60)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, erode, clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    nt.links.new(_mix(nt, "RGBA", core, scat_lo, scat_hi), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = float(aniso)
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.58, 1.22, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=em_str), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=col_pow, clamp=True), col_outer, col_core), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_vfx_materials(hero: Any, flare_root: Any) -> dict[str, Any]:
    """Build crystal cutaway glass, blazing white-core -> deep ruby-crimson strontium rocket flare, molten sparks & laser ribbons."""
    return {
        "sapphire_barrel_cutaway": _build_crystal_cutaway_glass(),
        "strontium_nozzle_core": _build_crimson_plasma_surface(
            "Mat_Tracer_Strontium_Nozzle_Core", flare_root, 62.0, 1.65,
            (1.0, 0.020, 0.008, 1.0), (1.0, 0.14, 0.06, 1.0), (1.0, 0.95, 0.90, 1.0), (3.4, 20.0, 20.0), 1.0,
        ),
        "strontium_mach_plume": _build_crimson_plasma_surface(
            "Mat_Tracer_Strontium_Mach_Plume", flare_root, 13.5, 2.35,
            (0.62, 0.003, 0.024, 1.0), (1.0, 0.014, 0.007, 1.0), (1.0, 0.18, 0.08, 1.0), (2.6, 14.0, 14.0), 0.88,
        ),
        "strontium_flare_vol": _build_fire_vol(
            "Mat_Tracer_Strontium_Flare_Vol", flare_root, (0.60, 1.40, 1.40), 18.0, 0.028, 52.0, 0.54, 0.36, 0.72,
            18.0, 62.0, (0.34, 0.006, 0.018, 1.0), (0.95, 0.015, 0.008, 1.0), 0.58, 1.25, 11.5,
            (0.82, 0.005, 0.022, 1.0), (1.0, 0.08, 0.03, 1.0), 2.2,
        ),
        "molten_sparks": _build_molten_spark_mat(flare_root),
        "laser_streak_mat": _build_crimson_plasma_surface(
            "Mat_Tracer_Laser_Streak", flare_root, 26.0, 1.60,
            (0.88, 0.008, 0.016, 1.0), (1.0, 0.022, 0.010, 1.0), (1.0, 0.72, 0.60, 1.0), (1.4, 24.0, 24.0), 0.96,
        ),
        "laser_halo_mat": _build_crimson_plasma_surface(
            "Mat_Tracer_Laser_Halo", flare_root, 9.5, 2.55,
            (0.65, 0.004, 0.026, 1.0), (1.0, 0.016, 0.008, 1.0), (1.0, 0.05, 0.02, 1.0), (1.2, 14.0, 14.0), 0.56,
        ),
        "powder_fire_vol": _build_fire_vol(
            "Mat_Tracer_Powder_Fire_Vol", hero, (1.0, 1.0, 1.0), 38.0, 0.020, 82.0, 0.62, 0.36, 0.78,
            100.0, 235.0, (0.10, 0.06, 0.03, 1.0), (0.96, 0.46, 0.02, 1.0), 0.44, 1.30, 16.5,
            (1.0, 0.36, 0.01, 1.0), (1.0, 0.68, 0.04, 1.0), 1.65,
        ),
    }
