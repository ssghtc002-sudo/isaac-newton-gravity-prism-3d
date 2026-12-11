"""revolver_mat_vfx.py — Crystal X-Ray Cylinder Glass, Sapphire Window, AgX Fire/Smoke Volumes & Sparks (<= 215 lines)."""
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


def _mix(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    return mx.outputs[io]


def _domain_warped_noise(nt: Any, obj_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.6) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO cellular/Voronoi webs)."""
    n1 = _noise(nt, obj_vec, s1, detail=4.0, rough=0.55, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", obj_vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _generated_radial_dist(nt: Any, x_weight: float) -> Any:
    sub = _vmath(nt, "SUBTRACT", nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], vec1=(0.5, 0.5, 0.5))
    return _vmath(nt, "LENGTH", _vmath(nt, "MULTIPLY", sub, vec1=(float(x_weight), 1.0, 1.0)))


def _shadow_bypass(nt: Any, surf_sock: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so optical glass/FX never darken interior cartridges."""
    lp, tr_sh, bypass = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], bypass.inputs["Fac"])
    nt.links.new(surf_sock, bypass.inputs[1])
    nt.links.new(tr_sh.outputs["BSDF"], bypass.inputs[2])
    nt.links.new(bypass.outputs["Shader"], out.inputs["Surface"])


def build_crystal_cylinder_glass() -> bpy.types.Material:
    """Crystal-clear optical X-ray sapphire-glass cylinder (Roughness=0.04, IOR=1.18, Fresnel rim + Shadow bypass)."""
    mat, nt, out = _new_mat("Mat_Revolver_Crystal_Cylinder")
    tr_clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr_clear.inputs["Color"].default_value = (0.96, 0.985, 1.0, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value, glossy.inputs["Roughness"].default_value = (0.88, 0.94, 1.0, 1.0), 0.04
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.18
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.24
    rim_pow = _math(nt, "POWER", lw.outputs["Facing"], v1=2.5, clamp=True)
    refl_raw = _math(nt, "ADD", _math(nt, "MULTIPLY", fres.outputs["Fac"], v1=0.62), _math(nt, "MULTIPLY", rim_pow, v1=0.40), clamp=True)
    refl_fac = _map_range(nt, refl_raw, 0.0, 1.0, 0.032, 0.54)
    back_atten = _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.14)
    mix_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_math(nt, "MULTIPLY", refl_fac, back_atten, clamp=True), mix_glass.inputs["Fac"])
    nt.links.new(tr_clear.outputs["BSDF"], mix_glass.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_glass.inputs[2])
    _shadow_bypass(nt, mix_glass.outputs["Shader"], out)
    return mat


def build_sapphire_sideplate() -> bpy.types.Material:
    """Ultra-clean watch-crystal sapphire sideplate: whisper-thin Fresnel edge catchlight + Shadow bypass."""
    mat, nt, out = _new_mat("Mat_Revolver_Sapphire_Sideplate")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value, glossy.inputs["Roughness"].default_value = (0.78, 0.90, 1.0, 1.0), 0.018
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.16
    rim = _map_range(nt, _math(nt, "POWER", lw.outputs["Facing"], v1=3.6, clamp=True), 0.0, 1.0, 0.006, 0.15)
    fac = _math(nt, "MULTIPLY", rim, _map_range(nt, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], 0.0, 1.0, 1.0, 0.04), clamp=True)
    tr_tint, mix_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_tint.inputs["Color"].default_value = (0.98, 0.99, 1.0, 1.0)
    nt.links.new(fac, mix_sh.inputs["Fac"])
    nt.links.new(tr_tint.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
    _shadow_bypass(nt, mix_sh.outputs["Shader"], out)
    return mat


def build_blast_fire_vol(hero: Any) -> bpy.types.Material:
    """Crisp organic AgX molten amber-gold fire volume (`Surface` unlinked, hot gold core, ZERO muddy brown/pink)."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Fire_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 52.0, 0.016, 115.0, detail=9.0, rough=0.68, dist=1.75)
    turb_s = _map_range(nt, turb, 0.32, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.70)
    outer = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.10, 0.45, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    core = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.04, 0.35, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    shape = _map_range(nt, _math(nt, "SUBTRACT", outer, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.76), clamp=True), 0.0, 0.50, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_math(nt, "MULTIPLY", shape, _mix(nt, "FLOAT", turb_s, 1.4, 5.4)), vol.inputs["Density"])
    vol.inputs["Color"].default_value, vol.inputs["Anisotropy"].default_value = (0.06, 0.032, 0.012, 1.0), 0.35
    em_mod = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MULTIPLY", shape, core), v1=1.02, clamp=True), _map_range(nt, turb, 0.25, 0.80, 0.50, 1.40, "SMOOTHSTEP"), clamp=True)
    nt.links.new(_math(nt, "MULTIPLY", em_mod, v1=135.0), vol.inputs["Emission Strength"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.00, (0.96, 0.22, 0.004, 1.0)
    el[1].position, el[1].color = 1.00, (1.00, 0.88, 0.240, 1.0)
    el.new(0.48).color = (1.00, 0.50, 0.016, 1.0)
    nt.links.new(_math(nt, "POWER", core, v1=1.20, clamp=True), ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Emission Color"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_blast_smoke_vol(hero: Any) -> bpy.types.Material:
    """Wispy translucent warm-grey gunsmoke volume (`tau ~ 0.3-0.6`, never muddies the fire core)."""
    mat, nt, out = _new_mat("Mat_Revolver_Blast_Smoke_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    turb = _domain_warped_noise(nt, _obj_vec(nt, hero), 34.0, 0.022, 82.0, detail=9.0, rough=0.68, dist=1.80)
    turb_s = _map_range(nt, turb, 0.38, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    dist = _generated_radial_dist(nt, 0.62)
    radial = _math(nt, "SUBTRACT", v0=1.0, s1=_map_range(nt, dist, 0.14, 0.46, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    billow = _map_range(nt, _math(nt, "SUBTRACT", radial, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb_s, clamp=True), v1=0.76), clamp=True), 0.0, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    cool_t = _map_range(nt, dist, 0.08, 0.44, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(_mix(nt, "RGBA", cool_t, (0.36, 0.24, 0.12, 1.0), (0.18, 0.19, 0.21, 1.0)), vol.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _map_range(nt, turb_s, 0.0, 1.0, 0.25, 1.0)), _mix(nt, "FLOAT", cool_t, 5.8, 2.2)), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value, vol.inputs["Emission Color"].default_value = 0.28, (1.0, 0.46, 0.015, 1.0)
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", billow, _math(nt, "SUBTRACT", v0=1.0, s1=cool_t, clamp=True)), v1=0.22), vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_spark_ember() -> bpy.types.Material:
    """Incandescent AgX golden-amber gunpowder spark streaks with Shadow bypass."""
    mat, nt, out = _new_mat("Mat_Revolver_Spark_Ember")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.68, 0.10, 1.0), 145.0
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def build_vfx_and_glass_materials(hero: Any) -> dict[str, Any]:
    return {
        "crystal_cylinder_glass": build_crystal_cylinder_glass(),
        "sapphire_sideplate": build_sapphire_sideplate(),
        "blast_fire_vol": build_blast_fire_vol(hero),
        "blast_smoke_vol": build_blast_smoke_vol(hero),
        "spark_ember": build_spark_ember(),
    }
