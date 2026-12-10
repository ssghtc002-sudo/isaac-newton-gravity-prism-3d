"""mat_optics.py — V8 Architectural Cobalt X-Ray Glass, True Volumetric Smoke & Ballistic Optics
for `how-silencer-works` (Blender 5.3.0 Cycles, exact ShaderNodeMix indices).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

from mat_surfaces import (
    make_map_range, make_mapping, make_math, make_noise, make_texcoord,
    mix_float, mix_rgba, new_shader_mat, pick_hero_root, set_bsdf, wrap_shadow_bypass,
)

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]


def _soft_core_mask(nt: Any, blend: float, power: float) -> Any:
    """Smooth volumetric core factor (`1 - Facing`)^power so gas/flames never show hard polygon rims."""
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return make_math(nt, "POWER", s0=make_math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], use_clamp=True), v1=power, use_clamp=True)


def _generated_radial_dist(nt: Any, x_weight: float = 1.0) -> Any:
    """Normalized ellipsoidal `length((TexCoord.Generated - 0.5) * (x_weight, 1, 1))` (0.0 center -> 0.5 shell)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation, sub.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.5)
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation, mul.inputs[1].default_value = "MULTIPLY", (float(x_weight), 1.0, 1.0)
    nt.links.new(sub.outputs["Vector"], mul.inputs[0])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(mul.outputs["Vector"], ln.inputs[0])
    return ln.outputs["Value"]


def _mix_transparent_bypass(
    nt: Any, out: Any, fac_sock: Any, shader_sock: Any, tr_rgba: RGBA = (1.0, 1.0, 1.0, 1.0),
) -> Any:
    """Mix `Transparent BSDF` with a surface/emissive shader and attach `Is Shadow Ray` bypass."""
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = tr_rgba
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mix_sh.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix_sh.inputs[1])
    nt.links.new(shader_sock, mix_sh.inputs[2])
    return wrap_shadow_bypass(nt, mix_sh.outputs["Shader"], out)


def _build_cobalt_xray_glass() -> bpy.types.Material:
    """V8 glossy architectural sapphire-cobalt X-ray glass (razor-sharp rims, crystal-clear interior)."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Cobalt_XRay_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ("Base Color",), (0.16, 0.36, 0.94, 1.0))
    set_bsdf(bsdf, ("Roughness",), 0.04)
    set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.85)
    set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 1.0)
    set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.022)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.28
    edge_fac = make_map_range(nt, make_math(nt, "POWER", s0=lw.outputs["Facing"], v1=1.85, use_clamp=True), 0.0, 1.0, 0.05, 0.52)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    final_fac = make_math(nt, "MULTIPLY", s0=edge_fac, s1=make_map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.18), use_clamp=True)
    _mix_transparent_bypass(nt, out, final_fac, bsdf.outputs["BSDF"], tr_rgba=(0.68, 0.80, 1.0, 1.0))
    return mat


def _build_baffle_xray_glass() -> bpy.types.Material:
    """V8 sleek smoked-sapphire translucent cone baffles with crisp dark-sapphire bore rims."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Baffle_XRay_Glass")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.38

    _, f_col, _, _, base_col = mix_rgba(nt, a=(0.11, 0.19, 0.38, 1.0), b=(0.04, 0.08, 0.24, 1.0))
    nt.links.new(lw.outputs["Facing"], f_col)
    nt.links.new(base_col, bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ("Metallic",), 0.30)
    set_bsdf(bsdf, ("Roughness",), 0.12)
    set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.65)
    set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.70)
    set_bsdf(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.035)

    edge_fac = make_map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.16, 0.66, interp="SMOOTHSTEP")
    _mix_transparent_bypass(nt, out, edge_fac, bsdf.outputs["BSDF"], tr_rgba=(0.56, 0.64, 0.78, 1.0))
    return mat


def _build_barrel_ghost_glass() -> bpy.types.Material:
    """Ultra-clear 0.02..0.18 Fresnel rim glass revealing inner barrel silhouette with zero interior haze."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Barrel_Ghost_Glass")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value, glossy.inputs["Roughness"].default_value = (0.68, 0.80, 0.98, 1.0), 0.08

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    rim_fac = make_map_range(nt, lw.outputs["Fresnel"], 0.0, 1.0, 0.02, 0.18, interp="SMOOTHSTEP")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    final_fac = make_math(nt, "MULTIPLY", s0=rim_fac, s1=make_map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.45), use_clamp=True)
    _mix_transparent_bypass(nt, out, final_fac, glossy.outputs["BSDF"], tr_rgba=(0.86, 0.92, 1.0, 1.0))
    return mat


def _build_schlieren_dome() -> bpy.types.Material:
    """Ultra-subtle high-speed Schlieren refractive air-compression dome (IOR 1.018 + shadow bypass)."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Schlieren_Dome")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ("Base Color",), (0.95, 0.98, 1.0, 1.0))
    set_bsdf(bsdf, ("IOR",), 1.018)
    set_bsdf(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_bsdf(bsdf, ("Roughness",), 0.008)
    set_bsdf(bsdf, ("Specular IOR Level", "Specular"), 0.35)
    set_bsdf(bsdf, ("Coat Weight", "Clearcoat"), 0.0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    fac = make_map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.08, 0.48, interp="SMOOTHSTEP")
    _mix_transparent_bypass(nt, out, fac, bsdf.outputs["BSDF"], tr_rgba=(1.0, 1.0, 1.0, 1.0))
    return mat


def _build_gas_cloud_volume(name: str, hero_root: Any, is_cool: bool = False) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` billowing smoke (`Surface` unlinked, continuous X cooling)."""
    mat, nt, out = new_shader_mat(name)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]

    dist = _generated_radial_dist(nt, x_weight=0.58)
    radial = make_math(nt, "SUBTRACT", v0=1.0, s1=make_map_range(nt, dist, 0.22, 0.48, 0.0, 1.0, interp="SMOOTHSTEP"), use_clamp=True)
    turb = make_noise(nt, obj_vec, 82.0, detail=9.0, roughness=0.66, distortion=1.85).outputs["Fac"]
    turb_s = make_map_range(nt, turb, 0.30, 0.70, 0.0, 1.0, interp="SMOOTHSTEP")

    erode = make_math(nt, "MULTIPLY", s0=make_math(nt, "SUBTRACT", v0=1.0, s1=turb_s, use_clamp=True), v1=0.62)
    eroded = make_map_range(nt, make_math(nt, "SUBTRACT", s0=radial, s1=erode, use_clamp=True), 0.0, 0.58, 0.0, 1.0, interp="SMOOTHSTEP")
    cloud_shape = make_math(nt, "MULTIPLY", s0=eroded, s1=make_map_range(nt, turb_s, 0.0, 1.0, 0.45, 1.12))

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec, sep.inputs["Vector"])
    x_norm = make_map_range(nt, sep.outputs["X"], -0.02, 0.20, 0.0, 1.0, interp="LINEAR")

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    elems = ramp.color_ramp.elements
    stops = (
        ((0.00, (0.99, 0.58, 0.020, 1.0)), (0.42, (0.94, 0.52, 0.018, 1.0)),
         (0.74, (0.60, 0.56, 0.420, 1.0)), (1.00, (0.44, 0.72, 0.920, 1.0)))
        if not is_cool else
        ((0.00, (0.68, 0.60, 0.360, 1.0)), (0.68, (0.62, 0.58, 0.440, 1.0)),
         (0.86, (0.44, 0.72, 0.920, 1.0)), (1.00, (0.44, 0.72, 0.920, 1.0)))
    )
    elems[0].position, elems[0].color = stops[0]
    elems[1].position, elems[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        elems.new(pos).color = col
    nt.links.new(x_norm, ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], vol.inputs["Color"])

    t_dx = make_map_range(nt, sep.outputs["X"], 0.08, 0.20, 0.0, 1.0, interp="SMOOTHSTEP")
    peak_dens = 215.0 if is_cool else 420.0
    _, f_dm, _, _, dens_mult = mix_float(nt, a=peak_dens, b=peak_dens * 0.46)
    nt.links.new(t_dx, f_dm)
    nt.links.new(make_math(nt, "MULTIPLY", s0=cloud_shape, s1=dens_mult), vol.inputs["Density"])

    vol.inputs["Anisotropy"].default_value = 0.40 if is_cool else 0.36
    if not is_cool:
        t_em = make_map_range(nt, sep.outputs["X"], 0.02, 0.10, 0.0, 1.0, interp="SMOOTHSTEP")
        _, f_em, _, _, em_x = mix_float(nt, a=0.55, b=0.04)
        nt.links.new(t_em, f_em)
        nt.links.new(make_math(nt, "MULTIPLY", s0=em_x, s1=eroded), vol.inputs["Emission Strength"])
        vol.inputs["Emission Color"].default_value = (1.0, 0.52, 0.03, 1.0)
    else:
        nt.links.new(make_math(nt, "MULTIPLY", s0=eroded, v1=0.025), vol.inputs["Emission Strength"])
        vol.inputs["Emission Color"].default_value = (0.50, 0.76, 0.96, 1.0)

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_muzzle_plasma_vol(hero_root: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` fiery deep-amber chamber plasma (zero milky washout)."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Muzzle_Plasma_Vol")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    dist = _generated_radial_dist(nt, x_weight=0.80)

    turb = make_noise(nt, obj_vec, 92.0, detail=7.0, roughness=0.64, distortion=1.65).outputs["Fac"]
    turb_s = make_map_range(nt, turb, 0.34, 0.68, 0.0, 1.0, interp="SMOOTHSTEP")

    outer_rad = make_math(nt, "SUBTRACT", v0=1.0, s1=make_map_range(nt, dist, 0.18, 0.46, 0.0, 1.0, interp="SMOOTHSTEP"), use_clamp=True)
    core_rad = make_math(nt, "SUBTRACT", v0=1.0, s1=make_map_range(nt, dist, 0.10, 0.34, 0.0, 1.0, interp="SMOOTHSTEP"), use_clamp=True)

    erode = make_math(nt, "MULTIPLY", s0=make_math(nt, "SUBTRACT", v0=1.0, s1=turb_s, use_clamp=True), v1=0.68)
    smoke_mask = make_map_range(nt, make_math(nt, "SUBTRACT", s0=outer_rad, s1=erode, use_clamp=True), 0.0, 0.64, 0.0, 1.0, interp="SMOOTHSTEP")
    core_hollow = make_math(nt, "SUBTRACT", v0=1.0, s1=make_math(nt, "MULTIPLY", s0=core_rad, v1=0.90, use_clamp=True), use_clamp=True)
    _, f_dp, _, _, dens_peak = mix_float(nt, a=110.0, b=240.0)
    nt.links.new(turb_s, f_dp)
    smoke_dens = make_math(nt, "MULTIPLY", s0=make_math(nt, "MULTIPLY", s0=smoke_mask, s1=core_hollow), s1=dens_peak)
    nt.links.new(smoke_dens, vol.inputs["Density"])

    vol.inputs["Color"].default_value = (0.98, 0.46, 0.02, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.42

    core_turb = make_math(nt, "MULTIPLY", s0=make_math(nt, "POWER", s0=core_rad, v1=1.35, use_clamp=True),
                          s1=make_map_range(nt, turb, 0.24, 0.76, 0.55, 1.15, interp="SMOOTHSTEP"), use_clamp=True)
    nt.links.new(make_math(nt, "MULTIPLY", s0=core_turb, v1=14.0), vol.inputs["Emission Strength"])

    hot_fac = make_math(nt, "POWER", s0=core_rad, v1=1.9, use_clamp=True)
    _, f_ec, _, _, em_col = mix_rgba(nt, a=(1.0, 0.24, 0.01, 1.0), b=(1.0, 0.58, 0.08, 1.0))
    nt.links.new(hot_fac, f_ec)
    nt.links.new(em_col, vol.inputs["Emission Color"])

    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_gas_emissive(
    name: str, hero_root: Any, col_outer: RGBA, col_core: RGBA, strength: float,
    map_scale: VEC3, noise_scale: float, distortion: float,
    core_blend: float, core_pow: float, op_min: float, op_max: float,
) -> bpy.types.Material:
    """Volumetric wispy glowing gas/flame shader with Fresnel soft falloff & shadow bypass."""
    mat, nt, out = new_shader_mat(name)
    vec = make_mapping(nt, make_texcoord(nt, hero_root).outputs["Object"], scale=map_scale)
    ns = make_noise(nt, vec, noise_scale, detail=6.0, roughness=0.58, distortion=distortion).outputs["Fac"]
    density = make_math(
        nt, "MULTIPLY", s0=_soft_core_mask(nt, blend=core_blend, power=core_pow),
        s1=make_map_range(nt, ns, 0.32, 0.78, op_min, op_max, interp="SMOOTHSTEP"), use_clamp=True,
    )
    _, fac_c, _, _, em_col = mix_rgba(nt, a=col_outer, b=col_core)
    nt.links.new(density, fac_c)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em_col, em.inputs["Color"])
    em.inputs["Strength"].default_value = float(strength)
    _mix_transparent_bypass(nt, out, density, em.outputs["Emission"])
    return mat


def _build_gas_wisp(hero_root: Any) -> bpy.types.Material:
    """True Cycles `ShaderNodeVolumePrincipled` wispy curling cool vapor puff exiting suppressor."""
    mat, nt, out = new_shader_mat("Mat_Silencer_Gas_Wisp")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    dist = _generated_radial_dist(nt, x_weight=0.72)
    radial = make_math(nt, "SUBTRACT", v0=1.0, s1=make_map_range(nt, dist, 0.14, 0.48, 0.0, 1.0, interp="SMOOTHSTEP"), use_clamp=True)
    turb = make_noise(nt, obj_vec, 64.0, detail=8.0, roughness=0.66, distortion=2.15).outputs["Fac"]
    turb_s = make_map_range(nt, turb, 0.38, 0.74, 0.0, 1.0, interp="SMOOTHSTEP")
    sep_g = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep_g.inputs["Vector"])
    tail_fade = make_map_range(nt, sep_g.outputs["X"], 0.05, 0.62, 0.0, 1.0, interp="SMOOTHSTEP")
    erode = make_math(nt, "MULTIPLY", s0=make_math(nt, "SUBTRACT", v0=1.0, s1=turb_s, use_clamp=True), v1=0.72)
    wisp = make_math(nt, "MULTIPLY", s0=make_map_range(nt, make_math(nt, "SUBTRACT", s0=radial, s1=erode, use_clamp=True), 0.0, 0.55, 0.0, 1.0, interp="SMOOTHSTEP"), s1=tail_fade, use_clamp=True)
    nt.links.new(make_math(nt, "MULTIPLY", s0=wisp, v1=72.0), vol.inputs["Density"])
    vol.inputs["Color"].default_value = (0.76, 0.85, 0.94, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.48
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def _build_fresnel_shock(
    name: str, hero_root: Any, map_scale: VEC3 | None,
    noise_scale: float, noise_detail: float, noise_rough: float,
    lw_blend: float, power: float, edge_range: RGBA,
    noise_floor: float, col_a: RGBA, col_b: RGBA, strength: float,
) -> bpy.types.Material:
    """Translucent Schlieren-style Fresnel acoustic shockwave ring or Mach cone with shadow bypass."""
    mat, nt, out = new_shader_mat(name)
    obj_vec = make_texcoord(nt, hero_root).outputs["Object"]
    vec = make_mapping(nt, obj_vec, scale=map_scale) if map_scale else obj_vec
    ripple = make_noise(nt, vec, noise_scale, detail=noise_detail, roughness=noise_rough).outputs["Fac"]

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(lw_blend)
    edge = make_math(nt, "POWER", s0=lw.outputs["Facing"], v1=power, use_clamp=True)
    fac = make_math(
        nt, "MULTIPLY",
        s0=make_map_range(nt, edge, *edge_range, interp="SMOOTHSTEP"),
        s1=make_map_range(nt, ripple, 0.15, 0.85, noise_floor, 1.0), use_clamp=True,
    )
    _, fac_c, _, _, col_out = mix_rgba(nt, a=col_a, b=col_b)
    nt.links.new(edge, fac_c)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_out, em.inputs["Color"])
    em.inputs["Strength"].default_value = float(strength)
    _mix_transparent_bypass(nt, out, fac, em.outputs["Emission"])
    return mat


def build_optical_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Build all 13 V8 X-ray glass, true volumetric smoke, muzzle plasma, Schlieren & shock shaders."""
    hero = pick_hero_root(local_roots)
    return {
        "cobalt_xray_glass": _build_cobalt_xray_glass(),
        "baffle_xray_glass": _build_baffle_xray_glass(),
        "barrel_ghost_glass": _build_barrel_ghost_glass(),
        "schlieren_dome": _build_schlieren_dome(),
        "gas_cloud_gold": _build_gas_cloud_volume("Mat_Silencer_Gas_Cloud_Gold", hero, is_cool=False),
        "gas_cloud_cool": _build_gas_cloud_volume("Mat_Silencer_Gas_Cloud_Cool", hero, is_cool=True),
        "muzzle_plasma_vol": _build_muzzle_plasma_vol(hero),
        "gas_fire_orange": _build_gas_emissive(
            "Mat_Silencer_Gas_Fire_Orange", hero,
            col_outer=(1.0, 0.14, 0.005, 1.0), col_core=(1.0, 0.54, 0.02, 1.0),
            strength=7.5, map_scale=(9.0, 34.0, 34.0), noise_scale=4.2, distortion=2.1,
            core_blend=0.52, core_pow=1.55, op_min=0.02, op_max=0.92,
        ),
        "gas_vortex_warm": _build_gas_emissive(
            "Mat_Silencer_Gas_Vortex_Warm", hero,
            col_outer=(1.0, 0.20, 0.01, 1.0), col_core=(1.0, 0.44, 0.03, 1.0),
            strength=6.2, map_scale=(1.0, 1.0, 1.0), noise_scale=32.0, distortion=2.4,
            core_blend=0.48, core_pow=1.40, op_min=0.06, op_max=0.88,
        ),
        "gas_vortex_cool": _build_gas_emissive(
            "Mat_Silencer_Gas_Vortex_Cool", hero,
            col_outer=(0.01, 0.46, 1.0, 1.0), col_core=(0.16, 0.84, 1.0, 1.0),
            strength=5.8, map_scale=(1.0, 1.0, 1.0), noise_scale=28.0, distortion=2.2,
            core_blend=0.48, core_pow=1.40, op_min=0.06, op_max=0.86,
        ),
        "gas_wisp": _build_gas_wisp(hero),
        "shockwave_ring": _build_fresnel_shock(
            "Mat_Silencer_Shockwave_Ring", hero,
            map_scale=None, noise_scale=36.0, noise_detail=3.0, noise_rough=0.45,
            lw_blend=0.30, power=2.6, edge_range=(0.05, 0.95, 0.01, 0.62), noise_floor=0.72,
            col_a=(0.24, 0.78, 1.0, 1.0), col_b=(0.94, 0.99, 1.0, 1.0), strength=3.8,
        ),
        "mach_cone": _build_fresnel_shock(
            "Mat_Silencer_Mach_Cone", hero,
            map_scale=(6.0, 38.0, 38.0), noise_scale=4.0, noise_detail=4.0, noise_rough=0.42,
            lw_blend=0.42, power=2.8, edge_range=(0.04, 0.96, 0.02, 0.78), noise_floor=0.75,
            col_a=(0.18, 0.76, 1.0, 1.0), col_b=(0.95, 0.99, 1.0, 1.0), strength=4.5,
        ),
    }
