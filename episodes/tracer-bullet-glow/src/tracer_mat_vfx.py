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
    col_tail: RGBA, col_mid: RGBA, col_head: RGBA, turb_scale: VEC3,
    alpha_mul: float = 1.0, turb_amp: float = 0.18, head_fade: float = 0.94, disp_scale: float = 0.0,
) -> bpy.types.Material:
    """Feathered single-sided crimson/amber supersonic jet: pow(abs(Facing), radial_pow) * 2-stage 3D Noise * axial_fade."""
    mat, nt, out = _new_mat(name)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Generated.X = 1.0 at bullet tail base -> 0.0 at rear tail tip
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.62, 0.0, 1.0, "SMOOTHSTEP"),
                  _map_range(nt, sep.outputs["X"], head_fade, 1.0, 1.0, 0.12 if head_fade < 0.95 else 0.72, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.50  # 1 - Facing == exact abs(dot(N, I))
    edge_soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=radial_pow, clamp=True)
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, turb_scale), 3.4, turb_amp, 10.5, detail=7.0, rough=0.62, dist=1.15)
    turb_op = _map_range(nt, turb, 0.20, 0.80, 0.30, 1.0, "SMOOTHSTEP")
    front_only = _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.0)
    opac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", edge_soft, turb_op, clamp=True), axial, clamp=True),
                 _math(nt, "MULTIPLY", front_only, v1=alpha_mul, clamp=True), clamp=True)

    hot_t = _math(nt, "POWER", _math(nt, "MULTIPLY", sep.outputs["X"], edge_soft, clamp=True), v1=2.40, clamp=True)
    c_mid_mix = _mix(nt, "RGBA", _map_range(nt, sep.outputs["X"], 0.08, 0.78, 0.0, 1.0, "SMOOTHSTEP"), col_tail, col_mid)
    c_final = _mix(nt, "RGBA", _map_range(nt, hot_t, 0.50, 0.92, 0.0, 1.0, "SMOOTHSTEP"), (0.0, 0.0, 0.0, 1.0), col_head, a_sock=c_mid_mix)

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_final, em.inputs["Color"])
    em_mod = _math(nt, "MULTIPLY", _map_range(nt, turb, 0.18, 0.84, 0.76, 1.00), _map_range(nt, sep.outputs["X"], 0.0, 1.0, 0.24, 1.00, "SMOOTHSTEP"))
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=strength), em.inputs["Strength"])

    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((opac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)

    if disp_scale > 0.0:
        disp = nt.nodes.new("ShaderNodeDisplacement")
        disp.inputs["Midlevel"].default_value, disp.inputs["Scale"].default_value = 0.5, float(disp_scale)
        mid_mask = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.04, 0.25, 0.0, 1.0, "SMOOTHSTEP"),
                         _map_range(nt, sep.outputs["X"], 0.86, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        nt.links.new(_math(nt, "ADD", v0=0.5, s1=_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", turb, v1=0.5), mid_mask)), disp.inputs["Height"])
        nt.links.new(disp.outputs["Displacement"], out.inputs["Displacement"])
        if hasattr(mat, "displacement_method"):
            mat.displacement_method = "DISPLACEMENT"
    return mat


def _build_muzzle_flash_petal_mat(root: Any) -> bpy.types.Material:
    """Razor-sharp transparent feathered multi-petal AgX molten amber-gold muzzle flash (ZERO opaque cotton blob)."""
    mat, nt, out = _new_mat("Mat_Tracer_Muzzle_Flash_Petal")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    # Generated.X = 0.0 at muzzle port root -> 1.0 at needle-sharp supersonic flame tip
    axial = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.12, 0.15, 1.0, "SMOOTHSTEP"),
                  _map_range(nt, sep.outputs["X"], 0.45, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    edge_soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.85, clamp=True)
    turb = _domain_warped_noise(nt, _obj_vec(nt, root, (1.8, 16.0, 16.0)), 4.2, 0.30, 11.0, detail=6.0, rough=0.64, dist=1.35)
    mask = _map_range(nt, _math(nt, "MULTIPLY", axial, _map_range(nt, turb, 0.16, 0.84, 0.32, 1.25, "SMOOTHSTEP")), 0.06, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    opac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mask, edge_soft, clamp=True), v1=0.92, clamp=True)
    core_t = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.65, 1.0, 0.0, "SMOOTHSTEP"), edge_soft, clamp=True)
    c_mid = _mix(nt, "RGBA", core_t, (1.0, 0.22, 0.005, 1.0), (1.0, 0.54, 0.025, 1.0))
    c_hot = _mix(nt, "RGBA", _math(nt, "POWER", core_t, v1=2.2, clamp=True), (0.0, 0.0, 0.0, 1.0), (1.0, 0.88, 0.38, 1.0), a_sock=c_mid)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(c_hot, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _map_range(nt, core_t, 0.0, 1.0, 18.0, 56.0), _map_range(nt, turb, 0.2, 0.8, 0.75, 1.30)), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((opac, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_molten_spark_mat(root: Any) -> bpy.types.Material:
    """Crisp AgX molten amber-gold to deep orange-crimson ballistic ember streak shader (ZERO pale-pink speckles)."""
    mat, nt, out = _new_mat("Mat_Tracer_Molten_Sparks")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    n = _noise(nt, _obj_vec(nt, root, (16.0, 48.0, 48.0)), 3.0, detail=4.0, rough=0.55).outputs["Fac"]
    hot = _map_range(nt, _math(nt, "MULTIPLY", sep.outputs["X"], _map_range(nt, n, 0.2, 0.8, 0.75, 1.25)), 0.10, 0.95, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.34
    soft = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.45, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    c_red_gold = _mix(nt, "RGBA", hot, (1.0, 0.12, 0.004, 1.0), (1.0, 0.42, 0.015, 1.0))
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", hot, v1=2.4, clamp=True), (0.0, 0.0, 0.0, 1.0), (1.0, 0.68, 0.08, 1.0), a_sock=c_red_gold), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _map_range(nt, hot, 0.0, 1.0, 10.0, 22.0), _map_range(nt, n, 0.15, 0.85, 0.80, 1.12)), em.inputs["Strength"])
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
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.05, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    erode = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.65)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, erode, clamp=True), 0.0, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    nt.links.new(_mix(nt, "RGBA", core, scat_lo, scat_hi), vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = float(aniso)
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.58, 1.25, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=em_str), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=col_pow, clamp=True), col_outer, col_core), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_vfx_materials(hero: Any, flare_root: Any) -> dict[str, Any]:
    """Build cutaway glass, molten amber throat (13.0) + pure deep strontium-crimson sheath (4.5-6.5, ZERO coral-pink)."""
    crimson = (1.0, 0.002, 0.004, 1.0)
    deep_tail = (0.50, 0.001, 0.002, 1.0)
    return {
        "sapphire_barrel_cutaway": _build_crystal_cutaway_glass(),
        "strontium_nozzle_core": _build_crimson_plasma_surface(
            "Mat_Tracer_Strontium_Nozzle_Core", flare_root, 13.0, 1.85,
            (1.0, 0.28, 0.008, 1.0), (1.0, 0.42, 0.015, 1.0), (1.0, 0.58, 0.035, 1.0),
            (1.6, 18.0, 18.0), 0.94, turb_amp=0.12, head_fade=0.98,
        ),
        "strontium_mach_plume": _build_crimson_plasma_surface(
            "Mat_Tracer_Strontium_Mach_Plume", flare_root, 5.4, 2.30,
            deep_tail, crimson, crimson, (1.8, 16.0, 16.0), 0.88, turb_amp=0.24, head_fade=0.90, disp_scale=0.0022,
        ),
        "strontium_flare_vol": _build_fire_vol(
            "Mat_Tracer_Strontium_Flare_Vol", flare_root, (0.55, 1.35, 1.35), 14.0, 0.018, 42.0, 0.54, 0.34, 0.84,
            0.35, 1.40, (0.03, 0.0002, 0.0004, 1.0), (0.09, 0.0004, 0.0008, 1.0), 0.58, 1.50, 1.8,
            deep_tail, crimson, 2.1,
        ),
        "muzzle_flash_petal": _build_muzzle_flash_petal_mat(hero),
        "molten_sparks": _build_molten_spark_mat(flare_root),
        "laser_streak_mat": _build_crimson_plasma_surface(
            "Mat_Tracer_Laser_Streak", flare_root, 5.6, 2.15,
            deep_tail, crimson, crimson, (1.1, 16.0, 16.0), 0.80, turb_amp=0.12, head_fade=0.92,
        ),
        "laser_halo_mat": _build_crimson_plasma_surface(
            "Mat_Tracer_Laser_Halo", flare_root, 3.8, 3.00,
            deep_tail, crimson, crimson, (0.9, 12.0, 12.0), 0.22, turb_amp=0.10, head_fade=0.92,
        ),
        "distant_sky_arc_mat": _build_crimson_plasma_surface(
            "Mat_Tracer_Distant_Sky_Arc", hero, 5.8, 2.25,
            deep_tail, crimson, (1.0, 0.42, 0.015, 1.0), (0.7, 12.0, 12.0), 0.68, turb_amp=0.08, head_fade=0.97,
        ),
        "powder_fire_vol": _build_fire_vol(
            "Mat_Tracer_Powder_Fire_Vol", hero, (1.0, 1.0, 1.0), 38.0, 0.022, 84.0, 0.62, 0.36, 0.80,
            42.0, 105.0, (0.08, 0.04, 0.01, 1.0), (0.98, 0.44, 0.015, 1.0), 0.48, 1.35, 18.0,
            (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), 1.65,
        ),
    }
