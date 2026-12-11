"""ak47_mat_vfx.py — Sapphire Glass, AgX Volumetric Fire/Plasma, Mud Mist & Hot Sparks (<= 150 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _obj_vec(nt: Any, local_root: Any = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None:
        tc.object = local_root
    return tc.outputs["Object"]


def _noise(nt: Any, vec_sock: Any, scale: float, detail: float = 8.0, rough: float = 0.65, dist: float = 0.0) -> Any:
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


def _vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: tuple[float, float, float] | None = None, scale: float | None = None) -> Any:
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


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    return mx.outputs[io]


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi on fire/plasma)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _gen_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


def _build_sapphire_glass() -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Sapphire_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.14, 0.34, 0.92, 1.0), 0.035
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.88
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 1.0, 0.02
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.26
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=1.9, clamp=True), 0.0, 1.0, 0.04, 0.50)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.16), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.74, 0.84, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_hot_spark() -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Hot_Spark")
    em, tr, lp, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.62, 0.04, 1.0), 65.0
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_mud_mist_vol(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Mud_Mist_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 34.0, 0.018, 86.0, detail=8.0, rough=0.72, dist=1.4)
    rad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, _gen_radial_dist(nt, 0.75), 0.10, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.055, 0.040, 0.028, 1.0), 0.25
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", rad, _map_range(nt, turb, 0.36, 0.78, 0.0, 1.0, "SMOOTHSTEP")), v1=72.0), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_ignition_vol(
    name: str, hero: Any, s1: float, amp: float, s2: float, x_w: float, core_hi: float, hollow_w: float,
    dens_lo: float, dens_hi: float, scatter_col: RGBA, aniso: float, em_pow: float, em_str: float, col_a: RGBA, col_b: RGBA, col_pow: float,
) -> bpy.types.Material:
    mat, nt, out = _new_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), s1, amp, s2, detail=8.0, rough=0.65, dist=1.65)
    turb_s = _map_range(nt, turb, 0.28, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _gen_radial_dist(nt, x_w)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.06, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.64), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = scatter_col, aniso
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.24, 0.78, 0.55, 1.20, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=em_str), vol.inputs["Emission Strength"])
    nt.links.new(_mix(nt, "RGBA", _math(nt, "POWER", core, v1=col_pow, clamp=True), col_a, col_b), vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gas_smoke_vol(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Gas_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 26.0, 0.024, 64.0, detail=9.0, rough=0.66, dist=1.8)
    turb_s = _map_range(nt, turb, 0.30, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    dist = _gen_radial_dist(nt, 0.56)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.18, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.66), clamp=True), 0.0, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.98, 0.56, 0.04, 1.0)
    el[1].position, el[1].color = 1.00, (0.24, 0.27, 0.32, 1.0)
    el.new(0.45).color = (0.48, 0.42, 0.34, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.45, 1.12)), _mix(nt, "FLOAT", cool_t, 290.0, 150.0)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.40, (1.0, 0.52, 0.020, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=1.35), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    """Return sapphire glass, incandescent hot sparks, mud mist & AgX molten amber-gold fire/smoke volumes."""
    return {
        "sapphire_glass": _build_sapphire_glass(),
        "mud_mist_vol": _build_mud_mist_vol(hero),
        "hot_spark": _build_hot_spark(),
        "gas_plasma_vol": _build_ignition_vol(
            "Mat_AK47_Gas_Plasma_Vol", hero, 38.0, 0.018, 78.0, 0.56, 0.45, 0.58,
            135.0, 295.0, (0.42, 0.20, 0.025, 1.0), 0.44, 1.02, 42.0, (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), 1.38,
        ),
        "gas_smoke_vol": _build_gas_smoke_vol(hero),
        "muzzle_flash_vol": _build_ignition_vol(
            "Mat_AK47_Muzzle_Flash_Vol", hero, 46.0, 0.016, 94.0, 0.68, 0.40, 0.80,
            125.0, 240.0, (0.36, 0.16, 0.020, 1.0), 0.46, 1.30, 44.0, (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0), 1.55,
        ),
    }
