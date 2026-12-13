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
    """Ultra-clear neutral CNC crystal optical glass (ZERO milky blue glare, razor-sharp internals)."""
    mat, nt, out = _new_mat("Mat_AK47_Crystal_Cutaway_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.94, 0.97, 1.0, 1.0), 0.018
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value, bsdf.inputs["Coat Roughness"].default_value = 0.25, 0.02
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.18
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=3.6, clamp=True), 0.0, 1.0, 0.010, 0.22)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.12), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.975, 0.988, 1.0, 1.0)
    for src, dst in ((fac, mix_sh.inputs["Fac"]), (tr_tint.outputs["BSDF"], mix_sh.inputs[1]), (bsdf.outputs["BSDF"], mix_sh.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mix_sh.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _box_mask(nt: Any, sep: Any, box: tuple[float, float, float, float, float, float]) -> Any:
    x0, x1, y0, y1, z0, z1 = box
    mx = _math(nt, "MINIMUM", _math(nt, "GREATER_THAN", sep.outputs["X"], v1=x0), _math(nt, "LESS_THAN", sep.outputs["X"], v1=x1))
    my = _math(nt, "MINIMUM", _math(nt, "GREATER_THAN", sep.outputs["Y"], v1=y0), _math(nt, "LESS_THAN", sep.outputs["Y"], v1=y1))
    mz = _math(nt, "MINIMUM", _math(nt, "GREATER_THAN", sep.outputs["Z"], v1=z0), _math(nt, "LESS_THAN", sep.outputs["Z"], v1=z1))
    return _math(nt, "MINIMUM", _math(nt, "MINIMUM", mx, my), mz, clamp=True)


def apply_cnc_cutaway(
    mat: Any, hero: Any, boxes: tuple[tuple[float, float, float, float, float, float], ...],
    edge_w: float = 0.0014, rim_rgba: RGBA = (0.58, 0.62, 0.68, 1.0), rim_metal: float = 0.95,
) -> Any:
    """Inject razor-clean local-space CNC cutaway window + machined bevel rim into an existing material."""
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked:
        return mat
    base_sh = out.inputs["Surface"].links[0].from_socket
    nt.links.remove(out.inputs["Surface"].links[0])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(_obj_vec(nt, hero), sep.inputs["Vector"])
    inner_mask = _box_mask(nt, sep, boxes[0])
    outer_mask = _box_mask(nt, sep, (boxes[0][0] - edge_w, boxes[0][1] + edge_w, boxes[0][2], boxes[0][3], boxes[0][4] - edge_w, boxes[0][5] + edge_w))
    for b in boxes[1:]:
        inner_mask = _math(nt, "MAXIMUM", inner_mask, _box_mask(nt, sep, b), clamp=True)
        outer_mask = _math(nt, "MAXIMUM", outer_mask, _box_mask(nt, sep, (b[0] - edge_w, b[1] + edge_w, b[2], b[3], b[4] - edge_w, b[5] + edge_w)), clamp=True)
    rim_mask = _math(nt, "SUBTRACT", outer_mask, inner_mask, clamp=True)

    rim_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    rim_bsdf.inputs["Base Color"].default_value = rim_rgba
    rim_bsdf.inputs["Metallic"].default_value, rim_bsdf.inputs["Roughness"].default_value = float(rim_metal), 0.16
    mix_rim = nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((rim_mask, mix_rim.inputs["Fac"]), (base_sh, mix_rim.inputs[1]), (rim_bsdf.outputs["BSDF"], mix_rim.inputs[2])):
        nt.links.new(src, dst)

    tr_cut, mix_cut = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_cut.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((inner_mask, mix_cut.inputs["Fac"]), (mix_rim.outputs["Shader"], mix_cut.inputs[1]), (tr_cut.outputs["BSDF"], mix_cut.inputs[2])):
        nt.links.new(src, dst)
    nt.links.new(mix_cut.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_gas_port_core() -> bpy.types.Material:
    """Incandescent molten amber-gold Fresnel gas jet core with LightPath shadow bypass (ZERO salmon-pink)."""
    mat, nt, out = _new_mat("Mat_AK47_Gas_Port_Core")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    core = _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.65, clamp=True)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.58, 0.024, 1.0), 18.0
    for src, dst in ((core, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"]), (mx.outputs["Shader"], bypass.inputs[1]), (tr_sh.outputs["BSDF"], bypass.inputs[2]), (bypass.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_hot_spark() -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Hot_Spark")
    em, tr, lp, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.36, 0.012, 1.0), 14.0
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (em.outputs["Emission"], mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)
    return mat


def _build_mud_mist_vol(hero: Any) -> bpy.types.Material:
    mat, nt, out = _new_mat("Mat_AK47_Mud_Mist_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 42.0, 0.016, 98.0, detail=8.0, rough=0.72, dist=1.5)
    turb_s = _map_range(nt, turb, 0.38, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    rad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, _gen_radial_dist(nt, 0.78), 0.04, 0.42, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    eroded = _map_range(nt, _math(nt, "SUBTRACT", rad, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.78), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.024, 0.015, 0.009, 1.0), 0.25
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", eroded, turb_s), v1=9.5), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gunsmoke_vol(hero: Any) -> bpy.types.Material:
    """Ultra-subtle 3D-noise-eroded wispy gunsmoke tendrils hugging ejection port (ZERO sphere/oval boundary!)."""
    mat, nt, out = _new_mat("Mat_AK47_Gunsmoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 38.0, 0.020, 96.0, detail=10.0, rough=0.72, dist=2.1)
    wisp = _map_range(nt, turb, 0.46, 0.84, 0.0, 1.0, "SMOOTHSTEP")
    rad = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, _gen_radial_dist(nt, 0.74), 0.02, 0.40, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    eroded = _map_range(nt, _math(nt, "SUBTRACT", rad, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=wisp, clamp=True), v1=0.86), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.26, 0.29, 0.34, 1.0), 0.42
    # Low density (3.8 m^-1 over ~3.2cm tendril -> ~0.12 effective optical density, preserves dark background)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", eroded, wisp), v1=3.8), vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_ignition_vol(
    name: str, hero: Any, s1: float, amp: float, s2: float, x_w: float, core_hi: float, hollow_w: float,
    dens_lo: float, dens_hi: float, scatter_col: RGBA, aniso: float, em_pow: float, em_str: float, col_a: RGBA, col_b: RGBA, col_pow: float,
) -> bpy.types.Material:
    mat, nt, out = _new_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), s1, amp, s2, detail=8.0, rough=0.68, dist=1.85)
    turb_s = _map_range(nt, turb, 0.30, 0.74, 0.0, 1.0, "SMOOTHSTEP")
    dist = _gen_radial_dist(nt, x_w)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.12, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.05, core_hi, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.68), clamp=True), 0.0, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    hollow = _math(nt, "SUBTRACT", v0=1.0, s1=_math(nt, "MULTIPLY", core, v1=hollow_w, clamp=True), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", shape, hollow), _mix(nt, "FLOAT", turb_s, dens_lo, dens_hi)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = scatter_col, aniso
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", core, v1=em_pow, clamp=True), _map_range(nt, turb, 0.34, 0.80, 0.18, 1.25, "SMOOTHSTEP"), clamp=True)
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
    el[0].position, el[0].color = 0.00, (1.0, 0.58, 0.030, 1.0)
    el[1].position, el[1].color = 1.00, (0.14, 0.16, 0.20, 1.0)
    el.new(0.45).color = (0.34, 0.28, 0.20, 1.0)
    nt.links.new(cool_t, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.45, 1.12)), _mix(nt, "FLOAT", cool_t, 220.0, 115.0)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.40, (1.0, 0.54, 0.022, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=1.35), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    """Return crystal cutaway glass, molten amber-gold gas/plasma, sparks, wet mud mist & wispy gunsmoke."""
    return {
        "sapphire_glass": _build_sapphire_glass(),
        "gas_port_core": _build_gas_port_core(),
        "mud_mist_vol": _build_mud_mist_vol(hero),
        "gunsmoke_vol": _build_gunsmoke_vol(hero),
        "hot_spark": _build_hot_spark(),
        "gas_port_jet_vol": _build_ignition_vol(
            "Mat_AK47_Gas_Port_Jet_Vol", hero, 58.0, 0.010, 118.0, 0.28, 0.44, 0.18,
            260.0, 480.0, (0.30, 0.13, 0.010, 1.0), 0.38, 0.90, 112.0, (1.0, 0.34, 0.008, 1.0), (1.0, 0.62, 0.030, 1.0), 1.32,
        ),
        "gas_plasma_vol": _build_ignition_vol(
            "Mat_AK47_Gas_Plasma_Vol", hero, 42.0, 0.016, 86.0, 0.58, 0.44, 0.52,
            115.0, 260.0, (0.26, 0.14, 0.012, 1.0), 0.42, 1.10, 38.0, (1.0, 0.45, 0.015, 1.0), (1.0, 0.72, 0.040, 1.0), 1.38,
        ),
        "gas_smoke_vol": _build_gas_smoke_vol(hero),
        "muzzle_flash_vol": _build_ignition_vol(
            "Mat_AK47_Muzzle_Flash_Vol", hero, 52.0, 0.015, 98.0, 0.68, 0.40, 0.74,
            105.0, 225.0, (0.24, 0.12, 0.010, 1.0), 0.44, 1.30, 34.0, (1.0, 0.45, 0.015, 1.0), (1.0, 0.72, 0.040, 1.0), 1.52,
        ),
    }
