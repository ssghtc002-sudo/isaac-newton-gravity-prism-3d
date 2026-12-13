"""hollowpoint_mat_vfx.py — V19 AgX Photoreal @zackdfilms Medical Cutaway & Action VFX Shaders (<= 340 lines).

Blender 5.3 safe: `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), ZERO Voronoi,
100% local-space `TexCoord(object=hero)`, mandatory `Is Shadow Ray -> Transparent BSDF` bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

VEC3 = tuple[float, float, float]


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
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = value
                break


def obj_vec(nt: Any, hero: Any, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if hero is not None:
        tc.object = hero
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.55, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns


def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath")
    m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None:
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
    return vm.outputs["Value" if op == "LENGTH" else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac_sock: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    nt.links.new(fac_sock, mx.inputs[0])
    if a_sock is not None:
        nt.links.new(a_sock, mx.inputs[ia])
    if b_sock is not None:
        nt.links.new(b_sock, mx.inputs[ib])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (shader_sock, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(src, dst)


def domain_warped_noise(nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.64, dist: float = 1.45) -> Any:
    n1 = noise(nt, vec, s1, detail=4.0, rough=0.55, dist=0.70).outputs["Color"]
    warp = vmath(nt, "ADD", vec, s1=vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return noise(nt, warp, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _build_xray_bone(hero: Any) -> bpy.types.Material:
    """Porous aged-ivory osteology: mottled (0.48,0.42,0.32)->(0.28,0.22,0.15), 40% AO crevices, Noise(180)+Voronoi(320) bump."""
    mat, nt, bsdf, out = new_mat("Mat_HP_XRay_Bone", principled=True)
    vec = obj_vec(nt, hero)
    n_macro = noise(nt, vec, 48.0, detail=6.0, rough=0.64).outputs["Fac"]
    n_pores = noise(nt, vec, 180.0, detail=8.0, rough=0.68).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature, vor.inputs["Scale"].default_value = "F1", 320.0
    nt.links.new(vec, vor.inputs["Vector"])
    mottled = mix_n(nt, "RGBA", map_range(nt, n_macro, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.28, 0.22, 0.15, 1.0), (0.48, 0.42, 0.32, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 10, True, 0.055
    crev_col = mix_n(nt, "RGBA", map_range(nt, ao.outputs["AO"], 0.18, 0.88, 0.0, 1.0, "SMOOTHSTEP"), (0.16, 0.12, 0.08, 1.0), (0.48, 0.42, 0.32, 1.0), b_sock=mottled)
    nt.links.new(crev_col, bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, n_pores, 0.18, 0.82, 0.56, 0.66), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Specular IOR Level",), 0.24), (("Coat Weight", "Clearcoat"), 0.0), (("Transmission Weight", "Transmission"), 0.0), (("Alpha",), 1.0), (("Subsurface Weight",), 0.10), (("Subsurface Scale",), 0.005), (("Subsurface Radius",), (0.85, 0.48, 0.28)), (("Emission Strength",), 0.0)))
    h_bone = math_n(nt, "ADD", math_n(nt, "MULTIPLY", n_pores, v1=0.62), math_n(nt, "MULTIPLY", vor.outputs["Distance"], v1=0.38), clamp=True)
    add_bump(nt, h_bone, bsdf, 0.58, 0.0018)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_xray_cartilage(hero: Any) -> bpy.types.Material:
    """Textured dark-ivory fibrocartilage for intervertebral discs & costal junctions."""
    mat, nt, bsdf, out = new_mat("Mat_HP_XRay_Cartilage", principled=True)
    n = noise(nt, obj_vec(nt, hero, (2.2, 2.2, 6.0)), 90.0, detail=7.0, rough=0.66).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", n, (0.14, 0.11, 0.085, 1.0), (0.23, 0.19, 0.145, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.72), (("Specular IOR Level",), 0.16), (("Transmission Weight", "Transmission"), 0.0), (("Subsurface Weight",), 0.08), (("Subsurface Scale",), 0.005)))
    add_bump(nt, n, bsdf, 0.28, 0.00055)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_wet_organ_pbr(
    name: str, hero: Any, c_base: tuple[float, float, float, float], c_vein: tuple[float, float, float, float],
    coat: float = 0.55, coat_rough: float = 0.14, rough: float = 0.30, sss: float = 0.28, spec: float = 0.26,
    noise_scale: float = 42.0, bump_scale: float = 150.0, bump_s: float = 0.34, bump_d: float = 0.00070,
    vec_scale: VEC3 | None = None,
) -> bpy.types.Material:
    """Opaque wet subsurface `@zackdfilms` organ/vessel PBR (`Transmission=0.0, Alpha=1.0`, ZERO pastel jelly)."""
    mat, nt, bsdf, out = new_mat(name, principled=True)
    vec = obj_vec(nt, hero, vec_scale)
    turb = domain_warped_noise(nt, vec, noise_scale, 0.011, noise_scale * 2.1, detail=7.0, rough=0.64, dist=0.95)
    micro = noise(nt, obj_vec(nt, hero), bump_scale, detail=8.0, rough=0.68).outputs["Fac"]
    # Ridge-vein lobular/coronary pattern: `abs(turb - 0.5)` creates crisp dark organic polygonal septa
    ridge = map_range(nt, math_n(nt, "ABSOLUTE", math_n(nt, "SUBTRACT", turb, v1=0.50)), 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", ridge, c_vein, c_base)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local = 6, True
    ao.inputs["Distance"].default_value = 0.034
    dark_crev = (c_vein[0] * 0.55, c_vein[1] * 0.55, c_vein[2] * 0.58, 1.0)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, ao.outputs["AO"], 0.18, 0.88, 0.0, 1.0, "SMOOTHSTEP"), dark_crev, c_base, b_sock=col), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, (
        (("Roughness",), rough), (("Specular IOR Level",), spec),
        (("Transmission Weight", "Transmission"), 0.0), (("Alpha",), 1.0),
        (("Coat Weight", "Clearcoat"), coat), (("Coat Roughness", "Clearcoat Roughness"), coat_rough),
        (("Subsurface Weight",), sss), (("Subsurface Scale",), 0.008), (("Subsurface Radius",), (0.78, 0.11, 0.08)),
        (("Emission Strength",), 0.0),
    ))
    h_org = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.45), math_n(nt, "MULTIPLY", micro, v1=0.55), clamp=True)
    add_bump(nt, h_org, bsdf, bump_s, bump_d)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    return mat


def _build_cavity_wall_glass(hero: Any) -> bpy.types.Material:
    """Seam-free Fresnel cavitation shell: dual-end longitudinal fade (u<0.16 & u>0.84 -> 0) x Fresnel^3.2 x ripple."""
    mat, nt, out = new_mat("Mat_HP_Cavity_Wall_Glass")
    tc_own, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_own.outputs["Object"], sep.inputs["Vector"])
    fade_l = map_range(nt, sep.outputs["X"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP")
    fade_r = map_range(nt, sep.outputs["X"], 0.84, 1.0, 1.0, 0.0, "SMOOTHSTEP")
    u_fade = math_n(nt, "MULTIPLY", fade_l, fade_r, clamp=True)

    vec = obj_vec(nt, hero, (1.0, 2.0, 2.0))
    turb = domain_warped_noise(nt, vec, 26.0, 0.012, 64.0, detail=6.0, rough=0.58, dist=0.95)
    wav = nt.nodes.new("ShaderNodeTexWave")
    wav.wave_type, wav.bands_direction = "BANDS", "X"
    wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value = 32.0, 2.2
    nt.links.new(vec, wav.inputs["Vector"])
    rip = math_n(nt, "ADD", math_n(nt, "MULTIPLY", turb, v1=0.58), math_n(nt, "MULTIPLY", wav.outputs["Fac"], v1=0.42), clamp=True)

    lw, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.50
    fres = math_n(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True)
    gloss = nt.nodes.new("ShaderNodeBsdfGlossy")
    gloss.inputs["Color"].default_value, gloss.inputs["Roughness"].default_value = (1.0, 0.82, 0.76, 1.0), 0.12
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, rip, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.62, 0.10, 0.06, 1.0), (0.95, 0.46, 0.30, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, fres, 0.0, 1.0, 0.12, 1.45), map_range(nt, rip, 0.15, 0.85, 0.65, 1.25)), em.inputs["Strength"])

    rim_sh, tr_c, mx = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_c.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(gloss.outputs["BSDF"], rim_sh.inputs[0]); nt.links.new(em.outputs["Emission"], rim_sh.inputs[1])
    rim_alpha = math_n(nt, "MULTIPLY", map_range(nt, fres, 0.0, 1.0, 0.0, 0.56), map_range(nt, rip, 0.15, 0.85, 0.55, 1.0))
    edge_fac = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rim_alpha, u_fade, clamp=True), map_range(nt, geom.outputs["Backfacing"], 0.0, 1.0, 1.0, 0.16), clamp=True)
    for src, dst in ((edge_fac, mx.inputs["Fac"]), (tr_c.outputs["BSDF"], mx.inputs[1]), (rim_sh.outputs["Shader"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_hydraulic_jet_vol(hero: Any) -> bpy.types.Material:
    """Compact translucent wet crimson-amber fluid flooding the scooped-out hollow-point tip."""
    mat, nt, out = new_mat("Mat_HP_Hydraulic_Jet_Vol")
    turb = domain_warped_noise(nt, obj_vec(nt, hero), 42.0, 0.012, 88.0, detail=6.0, rough=0.60, dist=1.25)
    turb_s = map_range(nt, turb, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.34
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=1.45, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", turb_s, (0.58, 0.04, 0.03, 1.0), (0.86, 0.22, 0.06, 1.0)), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", core, map_range(nt, turb_s, 0.0, 1.0, 0.45, 1.45)), em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    vis = math_n(nt, "MULTIPLY", core, map_range(nt, turb_s, 0.0, 1.0, 0.14, 0.42), clamp=True)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_agx_flash_mat(name: str, val_name: str, hero: Any, c_outer: tuple[float, float, float, float], c_inner: tuple[float, float, float, float], noise_scale: float = 36.0, max_alpha: float = 0.90) -> bpy.types.Material:
    """AgX-calibrated organic energy/stress shader (ZERO Voronoi, shadow bypass)."""
    mat, nt, out = new_mat(name)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.label, val.outputs[0].default_value = val_name, val_name, 0.0
    turb = domain_warped_noise(nt, obj_vec(nt, hero), noise_scale, 0.015, noise_scale * 2.2, detail=6.0, rough=0.62, dist=1.40)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.40
    core = math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=2.1, clamp=True)
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", math_n(nt, "POWER", core, v1=2.4, clamp=True), c_outer, c_inner), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", val.outputs[0], math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.25, 0.82, 0.45, 1.25, "SMOOTHSTEP"))), em.inputs["Strength"])
    vis = math_n(nt, "MULTIPLY", map_range(nt, val.outputs[0], 0.0, 0.25, 0.0, max_alpha, "SMOOTHSTEP"), math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.28, 0.82, 0.30, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    for src, dst in ((vis, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_impact_dent_mat(hero: Any) -> bpy.types.Material:
    """Recessed matte charred black torn-cloth crater blending seamlessly into dark tactical jacket (ZERO grey disc!)."""
    mat, nt, out = new_mat("Mat_HP_Impact_Dent")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    rad = vmath(nt, "LENGTH", tc.outputs["Object"])
    n = noise(nt, obj_vec(nt, hero), 460.0, detail=7.0, rough=0.70).outputs["Fac"]
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    c_cloth = mix_n(nt, "RGBA", n, (0.0040, 0.0046, 0.0060, 1.0), (0.0085, 0.0096, 0.0122, 1.0))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, rad, 0.004, 0.016, 0.0, 1.0, "SMOOTHSTEP"), (0.0006, 0.0006, 0.0008, 1.0), (0.006, 0.007, 0.009, 1.0), b_sock=c_cloth), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.94), (("Specular IOR Level",), 0.06), (("Sheen Weight",), 0.04), (("Coat Weight", "Clearcoat"), 0.0)))
    add_bump(nt, n, bsdf, 0.52, 0.0010)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    feather = map_range(nt, rad, 0.018, 0.032, 1.0, 0.0, "SMOOTHSTEP")
    for src, dst in ((feather, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2])):
        nt.links.new(src, dst)
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_impact_extras(hero: Any) -> dict[str, bpy.types.Material]:
    """Torn matte black cloth fibers, recessed dark spongy bone marrow, fracture cracks & molten sparks."""
    m_fab, _, b_fab, _ = new_mat("Mat_HP_Fabric_Fiber", principled=True)
    set_bsdf(b_fab, ((("Base Color",), (0.0045, 0.0052, 0.0068, 1.0)), (("Roughness",), 0.92), (("Specular IOR Level",), 0.08), (("Sheen Weight",), 0.04)))
    m_crk, _, b_crk, _ = new_mat("Mat_HP_Bone_Crack", principled=True)
    set_bsdf(b_crk, ((("Base Color",), (0.018, 0.012, 0.009, 1.0)), (("Roughness",), 0.88), (("Specular IOR Level",), 0.06), (("Coat Weight", "Clearcoat"), 0.0)))
    m_mar, nt_m, b_mar, out_m = new_mat("Mat_HP_Bone_Marrow", principled=True)
    nm = noise(nt_m, obj_vec(nt_m, hero), 320.0, detail=8.0, rough=0.72).outputs["Fac"]
    nt_m.links.new(mix_n(nt_m, "RGBA", nm, (0.095, 0.014, 0.010, 1.0), (0.165, 0.032, 0.022, 1.0)), b_mar.inputs["Base Color"])
    set_bsdf(b_mar, ((("Roughness",), 0.56), (("Specular IOR Level",), 0.28), (("Coat Weight", "Clearcoat"), 0.24), (("Coat Roughness", "Clearcoat Roughness"), 0.24)))
    add_bump(nt_m, nm, b_mar, 0.72, 0.0014)
    shadow_bypass(nt_m, b_mar.outputs["BSDF"], out_m)
    m_spk, _, b_spk, _ = new_mat("Mat_HP_Impact_Spark", principled=True)
    set_bsdf(b_spk, ((("Base Color",), (1.0, 0.62, 0.08, 1.0)), (("Roughness",), 0.10), (("Emission Color", "Emission"), (1.0, 0.56, 0.04, 1.0)), (("Emission Strength",), 18.0)))
    m_pl, nt_p, b_pl, out_p = new_mat("Mat_HP_Thoracic_Pleura_Backdrop", principled=True)
    np = domain_warped_noise(nt_p, obj_vec(nt_p, hero, (1.2, 1.2, 2.2)), 24.0, 0.018, 62.0, detail=7.0, rough=0.66, dist=1.05)
    nt_p.links.new(mix_n(nt_p, "RGBA", np, (0.028, 0.005, 0.007, 1.0), (0.058, 0.011, 0.014, 1.0)), b_pl.inputs["Base Color"])
    set_bsdf(b_pl, ((("Roughness",), 0.70), (("Specular IOR Level",), 0.16), (("Coat Weight", "Clearcoat"), 0.16), (("Coat Roughness", "Clearcoat Roughness"), 0.32), (("Emission Color", "Emission"), (0.036, 0.006, 0.008, 1.0)), (("Emission Strength",), 0.24)))
    add_bump(nt_p, np, b_pl, 0.44, 0.0012)
    shadow_bypass(nt_p, b_pl.outputs["BSDF"], out_p)
    return {"fabric_fiber": m_fab, "bone_crack": m_crk, "bone_marrow": m_mar, "impact_spark": m_spk, "thoracic_pleura_backdrop": m_pl}


def build_vfx_materials(hero: Any) -> dict[str, Any]:
    """Build opaque dark crimson-rose organs, burgundy heart, porous aged-ivory bone & seam-free AgX VFX shaders."""
    mats: dict[str, Any] = {
        "xray_bone": _build_xray_bone(hero),
        "xray_cartilage": _build_xray_cartilage(hero),
        "xray_lung_front": _build_wet_organ_pbr(
            "Mat_HP_XRay_Lung_Front", hero, (0.18, 0.028, 0.032, 1.0), (0.06, 0.012, 0.016, 1.0),
            coat=0.45, coat_rough=0.17, rough=0.34, sss=0.28, spec=0.22, noise_scale=38.0, bump_scale=240.0, bump_s=0.48, bump_d=0.00085,
        ),
        "xray_lung_rear": _build_wet_organ_pbr(
            "Mat_HP_XRay_Lung_Rear", hero, (0.18, 0.028, 0.032, 1.0), (0.06, 0.012, 0.016, 1.0),
            coat=0.45, coat_rough=0.17, rough=0.34, sss=0.28, spec=0.22, noise_scale=36.0, bump_scale=240.0, bump_s=0.48, bump_d=0.00085,
        ),
        "xray_bronchus": _build_wet_organ_pbr(
            "Mat_HP_XRay_Bronchus", hero, (0.14, 0.024, 0.028, 1.0), (0.05, 0.010, 0.014, 1.0),
            coat=0.42, coat_rough=0.19, rough=0.36, sss=0.20, spec=0.22, noise_scale=46.0, bump_scale=160.0, bump_s=0.34,
        ),
        "xray_heart": _build_wet_organ_pbr(
            "Mat_HP_XRay_Heart", hero, (0.11, 0.012, 0.014, 1.0), (0.038, 0.005, 0.007, 1.0),
            coat=0.50, coat_rough=0.17, rough=0.32, sss=0.24, spec=0.22, noise_scale=48.0, bump_scale=200.0, bump_s=0.36, vec_scale=(1.4, 2.8, 1.0),
        ),
        "xray_vessel": _build_wet_organ_pbr(
            "Mat_HP_XRay_Vessel", hero, (0.14, 0.008, 0.008, 1.0), (0.065, 0.004, 0.004, 1.0),
            coat=0.85, coat_rough=0.10, rough=0.22, sss=0.20, spec=0.36, noise_scale=68.0, bump_scale=170.0, bump_s=0.24,
        ),
        "xray_vessel_venous": _build_wet_organ_pbr(
            "Mat_HP_XRay_Vessel_Venous", hero, (0.025, 0.012, 0.055, 1.0), (0.012, 0.006, 0.028, 1.0),
            coat=0.72, coat_rough=0.12, rough=0.26, sss=0.14, spec=0.32, noise_scale=68.0, bump_scale=170.0, bump_s=0.24,
        ),
        "xray_vessel_trauma": _build_wet_organ_pbr(
            "Mat_HP_XRay_Vessel_Trauma", hero, (0.12, 0.005, 0.006, 1.0), (0.045, 0.002, 0.003, 1.0),
            coat=0.88, coat_rough=0.08, rough=0.20, sss=0.18, spec=0.38, noise_scale=78.0, bump_scale=190.0, bump_s=0.24,
        ),
        "tear_stress_glow": _build_agx_flash_mat("Mat_HP_Tear_Stress_Glow", "TearStrength", hero, (0.24, 0.010, 0.010, 1.0), (0.38, 0.020, 0.015, 1.0), noise_scale=48.0, max_alpha=0.34),
        "impact_dent_fabric": _build_impact_dent_mat(hero),
        "cavity_wall_glass": _build_cavity_wall_glass(hero),
        "hydraulic_jet_vol": _build_hydraulic_jet_vol(hero),
    }
    mats.update(_build_impact_extras(hero))
    return mats
