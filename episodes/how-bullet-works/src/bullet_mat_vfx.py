"""bullet_mat_vfx.py — Round-4 Saturated AgX Fire, Volcanic Smoke, Axial Gas, Amber Seal & Mach Cone (<= 340 lines).

Zero butter-cream white clipping, zero peach-pink washout, zero cyan dashed LEDs, zero Voronoi webs, zero volumes.
Uses 2-stage domain-warped 3D organic `Noise`, local-space `TexCoord(object=root).Object`,
Blender 5.3 safe `ShaderNodeMix` indices (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA), and `LightPath.Is Shadow Ray` bypass.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

VEC3 = tuple[float, float, float]


def _pick(roots: dict[str, Any] | None, *keys: str) -> Any:
    if not roots:
        return None
    for k in keys:
        if roots.get(k) is not None:
            return roots[k]
    return next((v for v in roots.values() if v is not None), None)


def _new_mat(name: str) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def _obj_vec(nt: Any, root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root is not None:
        tc.object = root
    vec = tc.outputs["Object"]
    if scale is None:
        return vec
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt: Any, vec: Any, scale: float, detail: float = 7.0, rough: float = 0.62, dist: float = 0.0) -> Any:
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
    return vm.outputs["Value" if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else "Vector"]


def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(f0), float(f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"])
    return mr.outputs["Result"]


def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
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


def _warped_noise(nt: Any, vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.66, dist: float = 1.45) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO cellular Voronoi webs)."""
    n1 = _noise(nt, vec, s1, detail=4.5, rough=0.58, dist=0.75).outputs["Color"]
    warped = _vmath(nt, "ADD", vec, s1=_vmath(nt, "SCALE", _vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp))
    return _noise(nt, warped, s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def _soft_fresnel(nt: Any, blend: float = 0.45, power: float = 1.40) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return _math(nt, "POWER", _math(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=float(power), clamp=True)


def _shadow_bypass(nt: Any, surf: Any, out: Any) -> None:
    """Route `LightPath.Is Shadow Ray -> Transparent BSDF` so optical/VFX meshes never cast dark shadows."""
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surf, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def _emissive_out(nt: Any, alpha: Any, color: Any, strength: Any, out: Any) -> None:
    """Pure `MixShader(Transparent, Emission)` with animatable `VFXIntensity` & Shadow Bypass."""
    iv = nt.nodes.new("ShaderNodeValue")
    iv.name, iv.label, iv.outputs[0].default_value = "VFXIntensity", "VFXIntensity", 1.0
    tr, em, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(color, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", strength, iv.outputs[0]), em.inputs["Strength"])
    nt.links.new(_math(nt, "MULTIPLY", alpha, iv.outputs[0], clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    _shadow_bypass(nt, mx.outputs["Shader"], out)


def _fire_soot_out(
    nt: Any, fire_a: Any, soot_a: Any, col: Any, strength: Any, out: Any,
    soot_rgb: VEC3 = (0.014, 0.012, 0.011), soot_over: bool = False,
) -> None:
    """Blend volcanic charcoal soot wisps with AgX-calibrated fiery emission + `VFXIntensity` + Shadow Bypass."""
    iv = nt.nodes.new("ShaderNodeValue")
    iv.name, iv.label, iv.outputs[0].default_value = "VFXIntensity", "VFXIntensity", 1.0
    tr, em, dif = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfDiffuse")
    tr.inputs["Color"].default_value, dif.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (*soot_rgb, 1.0)
    nt.links.new(col, em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", strength, iv.outputs[0]), em.inputs["Strength"])
    mx1, mx2 = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    s_fac = _math(nt, "MULTIPLY", soot_a, iv.outputs[0], clamp=True)
    f_fac = _math(nt, "MULTIPLY", fire_a, iv.outputs[0], clamp=True)
    if soot_over:
        nt.links.new(f_fac, mx1.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx1.inputs[1])
        nt.links.new(em.outputs["Emission"], mx1.inputs[2])
        nt.links.new(s_fac, mx2.inputs["Fac"])
        nt.links.new(mx1.outputs["Shader"], mx2.inputs[1])
        nt.links.new(dif.outputs["BSDF"], mx2.inputs[2])
    else:
        nt.links.new(s_fac, mx1.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mx1.inputs[1])
        nt.links.new(dif.outputs["BSDF"], mx1.inputs[2])
        nt.links.new(f_fac, mx2.inputs["Fac"])
        nt.links.new(mx1.outputs["Shader"], mx2.inputs[1])
        nt.links.new(em.outputs["Emission"], mx2.inputs[2])
    _shadow_bypass(nt, mx2.outputs["Shader"], out)


def _build_primer_spark(root: Any) -> bpy.types.Material:
    """AgX-calibrated molten amber-gold Boxer anvil spark (`f=412..420`, Fresnel power=1.65 edge erosion)."""
    mat, nt, out = _new_mat("Mat_Bullet_PrimerSpark")
    turb = _mr(nt, _warped_noise(nt, _obj_vec(nt, root, (48.0, 86.0, 86.0)), 2.2, 0.56, 5.2), 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    soft = _soft_fresnel(nt, 0.44, 1.65)
    eroded = _math(nt, "SUBTRACT", soft, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb, clamp=True), v1=0.58), clamp=True)
    hot = _math(nt, "MULTIPLY", soft, _mr(nt, turb, 0.0, 1.0, 0.24, 1.0), clamp=True)
    col = _mix(nt, "RGBA", hot, (1.0, 0.34, 0.006, 1.0), (1.0, 0.64, 0.028, 1.0))
    _emissive_out(nt, _mr(nt, eroded, 0.06, 0.46, 0.0, 0.90, "SMOOTHSTEP"), col, _mix(nt, "FLOAT", hot, 3.6, 7.2), out)
    return mat


def _build_flash_jet(root: Any) -> bpy.types.Material:
    """Ragged 3D turbulent flame jet: AgX molten amber-gold `(1.0,0.34,0.006)->(1.0,0.64,0.028)` + soot crevices."""
    mat, nt, out = _new_mat("Mat_Bullet_FlashJet")
    t1 = _warped_noise(nt, _obj_vec(nt, root, (14.0, 88.0, 88.0)), 2.0, 0.62, 4.8, detail=8.0, rough=0.68, dist=1.45)
    t2 = _noise(nt, _obj_vec(nt, root, (32.0, 145.0, 145.0)), 3.2, detail=6.0, rough=0.64, dist=0.90).outputs["Fac"]
    n_comb = _mix(nt, "FLOAT", 0.32, 0.5, 0.5, a_sock=t1, b_sock=t2)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.08, 0.42, 1.0, "SMOOTHSTEP"),
               _mr(nt, sep.outputs["X"], 0.58, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    soft = _math(nt, "MULTIPLY", ax, _soft_fresnel(nt, 0.40, 1.45), clamp=True)
    turb = _mr(nt, n_comb, 0.32, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    eroded = _math(nt, "SUBTRACT", soft, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", v0=1.0, s1=turb, clamp=True), v1=0.68), clamp=True)
    fire_a = _mr(nt, eroded, 0.06, 0.44, 0.0, 0.90, "SMOOTHSTEP")
    soot_a = _math(nt, "MULTIPLY", _mr(nt, n_comb, 0.16, 0.38, 0.52, 0.0, "SMOOTHSTEP"), soft, clamp=True)
    hot = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.85, 1.0, 0.14, "SMOOTHSTEP"), _mr(nt, turb, 0.0, 1.0, 0.20, 1.0), clamp=True)
    col = _mix(nt, "RGBA", hot, (1.0, 0.34, 0.006, 1.0), (1.0, 0.64, 0.028, 1.0))
    _fire_soot_out(nt, fire_a, soot_a, col, _mix(nt, "FLOAT", hot, 2.8, 5.8), out, soot_rgb=(0.010, 0.009, 0.009), soot_over=True)
    return mat


def _build_powder_burn(root: Any) -> bpy.types.Material:
    """High-contrast 2-stage turbulent volcanic-soot (0.014,0.013,0.015) & saturated AgX molten-amber chamber gas."""
    mat, nt, out = _new_mat("Mat_Bullet_PowderBurn")
    t1 = _warped_noise(nt, _obj_vec(nt, root, (7.5, 42.0, 42.0)), 2.2, 0.64, 4.4, detail=8.0, rough=0.68, dist=1.45)
    t2 = _noise(nt, _obj_vec(nt, root, (16.0, 88.0, 88.0)), 3.2, detail=6.0, rough=0.65, dist=0.95).outputs["Fac"]
    n_comb = _mix(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=t1, b_sock=t2)
    hot = _mr(nt, n_comb, 0.46, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax_fade = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.07, 0.45, 1.0, "SMOOTHSTEP"),
                    _mr(nt, sep.outputs["X"], 0.85, 1.0, 1.0, 0.25, "SMOOTHSTEP"), clamp=True)
    soft = _math(nt, "MULTIPLY", _soft_fresnel(nt, 0.42, 1.48), ax_fade, clamp=True)
    fire_a = _math(nt, "MULTIPLY", _mr(nt, hot, 0.08, 0.68, 0.0, 0.80, "SMOOTHSTEP"), soft, clamp=True)
    soot_a = _math(nt, "MULTIPLY", _mr(nt, n_comb, 0.14, 0.52, 0.92, 0.0, "SMOOTHSTEP"), soft, clamp=True)
    c1 = _mix(nt, "RGBA", _mr(nt, hot, 0.0, 0.52, 0.0, 1.0, "SMOOTHSTEP"), (0.88, 0.14, 0.002, 1.0), (1.0, 0.34, 0.008, 1.0))
    c2 = _mix(nt, "RGBA", _mr(nt, hot, 0.48, 0.96, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.34, 0.008, 1.0), (1.0, 0.62, 0.024, 1.0), a_sock=c1)
    _fire_soot_out(nt, fire_a, soot_a, c2, _mix(nt, "FLOAT", hot, 1.8, 4.6), out, soot_rgb=(0.014, 0.013, 0.015), soot_over=True)
    return mat


def _build_obturation_glow(root: Any) -> bpy.types.Material:
    """Crisp electric-amber pressurized brass-to-steel obturation seal lock highlight (ZERO dashes/cyan)."""
    mat, nt, out = _new_mat("Mat_Bullet_ObturationGlow")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "X", "SIN"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 2.8, 0.35
    nt.links.new(_obj_vec(nt, root), wv.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.04, 0.35, 1.0, "SMOOTHSTEP"),
               _mr(nt, sep.outputs["X"], 0.94, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    pulse = _mr(nt, wv.outputs["Fac"], 0.0, 1.0, 0.88, 1.0, "SMOOTHSTEP")
    col = _mix(nt, "RGBA", wv.outputs["Fac"], (1.0, 0.46, 0.012, 1.0), (1.0, 0.84, 0.110, 1.0))
    _emissive_out(nt, _math(nt, "MULTIPLY", ax, pulse, clamp=True), col, _mix(nt, "FLOAT", wv.outputs["Fac"], 5.8, 9.8), out)
    return mat


def _build_rifling_vortex(root: Any) -> bpy.types.Material:
    """Ultra-subtle warm amber propellant velocity veil (`alpha <= 0.12`, never muddies bore gas)."""
    mat, nt, out = _new_mat("Mat_Bullet_PropellantWisp")
    wisp = _mr(nt, _warped_noise(nt, _obj_vec(nt, root, (10.0, 52.0, 52.0)), 1.6, 0.42, 3.6, detail=6.0, rough=0.62), 0.46, 0.86, 0.0, 1.0, "SMOOTHSTEP")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    fade = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"),
                 _mr(nt, sep.outputs["X"], 0.74, 1.0, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, fade, clamp=True), _math(nt, "MULTIPLY", _soft_fresnel(nt, 0.50, 1.65), v1=0.12), clamp=True)
    _emissive_out(nt, alpha, _mix(nt, "RGBA", wisp, (0.95, 0.22, 0.005, 1.0), (1.0, 0.46, 0.018, 1.0)), _mix(nt, "FLOAT", wisp, 1.2, 2.6), out)
    return mat


def _build_muzzle_flash(root: Any, core: bool = False) -> bpy.types.Material:
    """Blazing AgX molten amber-gold plasma jet (`20..36` core strength, zero salmon-pink, ragged transparent tips)."""
    mat, nt, out = _new_mat("Mat_Bullet_MuzzleCore" if core else "Mat_Bullet_MuzzleFlash")
    wn = _warped_noise(nt, _obj_vec(nt, root, (13.0, 17.0, 17.0) if core else (9.5, 11.5, 11.5)), 2.6, 0.52, 5.5, detail=8.0, rough=0.66, dist=1.40)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    ax = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["X"], 0.0, 0.06, 0.78 if core else 0.42, 1.0, "SMOOTHSTEP"),
               _mr(nt, sep.outputs["X"], 0.18 if core else 0.24, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    turb = _mr(nt, wn, 0.24 if core else 0.30, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    falloff = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", turb, ax, clamp=True), _soft_fresnel(nt, 0.48, 1.65 if core else 1.85), clamp=True)
    alpha = _mr(nt, falloff, 0.03, 0.58, 0.0, 0.94 if core else 0.82, "SMOOTHSTEP")
    prox = _mr(nt, sep.outputs["X"], 0.0, 0.72 if core else 0.88, 1.0 if core else 0.90, 0.18 if core else 0.08, "SMOOTHSTEP")
    heat = _math(nt, "MULTIPLY", prox, _mr(nt, turb, 0.0, 1.0, 0.54 if core else 0.36, 1.0), clamp=True)
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.interpolation, el = "LINEAR", cr.color_ramp.elements
    el[0].position, el[0].color, el[1].position, el[1].color = 0.08, (1.0, 0.24, 0.004, 1.0), 0.92, (1.0, 0.92, 0.45, 1.0)
    el.new(0.42).color, el.new(0.74).color = (1.0, 0.48, 0.015, 1.0), (1.0, 0.78, 0.14, 1.0)
    nt.links.new(heat, cr.inputs["Fac"])
    s_core = _mr(nt, heat, 0.08, 0.94, 7.5 if core else 4.8, 36.0 if core else 23.0, "SMOOTHSTEP")
    _emissive_out(nt, alpha, cr.outputs["Color"], _math(nt, "MULTIPLY", s_core, _mr(nt, falloff, 0.0, 0.42, 0.0, 1.0, "SMOOTHSTEP")), out)
    return mat


def _build_muzzle_smoke(root: Any) -> bpy.types.Material:
    """Gritty dark charcoal gunsmoke (`Detail=10, Rough=0.68`, crisp teal voids, bore-throat-only amber scatter)."""
    mat, nt, out = _new_mat("Mat_Bullet_MuzzleSmoke")
    wisp = _mr(nt, _warped_noise(nt, _obj_vec(nt, root, (8.5, 16.5, 16.5)), 2.4, 0.68, 5.2, detail=10.0, rough=0.68, dist=1.60), 0.36, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", wisp, _soft_fresnel(nt, 0.44, 2.10), clamp=True), v1=0.72, clamp=True)
    tr, bsdf, em = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeEmission")
    tr.inputs["Color"].default_value, em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0), (1.0, 0.48, 0.018, 1.0)
    nt.links.new(_mix(nt, "RGBA", wisp, (0.018, 0.021, 0.026, 1.0), (0.045, 0.052, 0.062, 1.0)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.96, 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.015
    throat = _mr(nt, _vmath(nt, "LENGTH", _obj_vec(nt, root)), 0.022, 0.088, 1.0, 0.0, "SMOOTHSTEP")
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "MULTIPLY", throat, wisp, clamp=True), v1=1.85), em.inputs["Strength"])
    add_s, mx = nt.nodes.new("ShaderNodeAddShader"), nt.nodes.new("ShaderNodeMixShader")
    for src, dst in ((bsdf.outputs["BSDF"], add_s.inputs[0]), (em.outputs["Emission"], add_s.inputs[1]), (alpha, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (add_s.outputs["Shader"], mx.inputs[2])):
        nt.links.new(src, dst)
    _shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_spark_amber(muzzle: bool = False) -> bpy.types.Material:
    """Incandescent molten amber-gold sparks (per-island molten gold-to-amber variation when `muzzle=True`)."""
    mat, nt, out = _new_mat("Mat_Bullet_MuzzleSpark" if muzzle else "Mat_Bullet_SparkAmber")
    em = nt.nodes.new("ShaderNodeEmission")
    if muzzle:
        rnd, cr = nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"], nt.nodes.new("ShaderNodeValToRGB")
        el = cr.color_ramp.elements
        el[0].position, el[0].color, el[1].position, el[1].color = 0.05, (1.0, 0.28, 0.004, 1.0), 0.94, (1.0, 0.88, 0.28, 1.0)
        el.new(0.55).color = (1.0, 0.56, 0.022, 1.0)
        nt.links.new(rnd, cr.inputs["Fac"])
        nt.links.new(cr.outputs["Color"], em.inputs["Color"])
        nt.links.new(_mix(nt, "FLOAT", rnd, 9.5, 24.0), em.inputs["Strength"])
    else:
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        nt.links.new(_mix(nt, "RGBA", oi.outputs["Random"], (1.0, 0.40, 0.010, 1.0), (1.0, 0.58, 0.025, 1.0)), em.inputs["Color"])
        nt.links.new(_mix(nt, "FLOAT", oi.outputs["Random"], 7.5, 14.0), em.inputs["Strength"])
    _shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_mach_cone(root: Any) -> bpy.types.Material:
    """Wispy noise-modulated translucent compression mist (ZERO Refraction, alpha<=0.15, Strength<=0.32)."""
    mat, nt, out = _new_mat("Mat_Bullet_MachCone")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    u_nose = _math(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True)
    ax = _math(nt, "MULTIPLY", _mr(nt, u_nose, 0.02, 0.10, 0.0, 1.0, "SMOOTHSTEP"),
               _mr(nt, u_nose, 0.22, 0.65, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.42
    limb = _math(nt, "MULTIPLY", _mr(nt, lw.outputs["Facing"], 0.10, 0.56, 0.18, 1.0, "SMOOTHSTEP"),
                 _mr(nt, lw.outputs["Facing"], 0.66, 0.95, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    wisp = _mr(nt, _warped_noise(nt, _obj_vec(nt, root, (16.0, 28.0, 28.0)), 2.0, 0.45, 4.2, detail=6.0, rough=0.64, dist=0.85), 0.26, 0.80, 0.20, 1.0, "SMOOTHSTEP")
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", ax, limb, clamp=True), _math(nt, "MULTIPLY", wisp, v1=0.15), clamp=True)
    col = _mix(nt, "RGBA", wisp, (0.80, 0.91, 1.0, 1.0), (0.94, 0.98, 1.0, 1.0))
    _emissive_out(nt, alpha, col, _mix(nt, "FLOAT", wisp, 0.18, 0.32), out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 11 AgX-calibrated, 100% shadow-bypassed ballistic VFX shaders bound to local roots."""
    r_primer, r_cart = _pick(local_roots, "primer", "cartridge", "hero", "stage1"), _pick(local_roots, "cartridge", "hero", "stage1")
    r_bullet, r_muzzle = _pick(local_roots, "bullet", "hero", "stage1"), _pick(local_roots, "muzzle", "barrel", "hero", "stage1")
    return {
        "primer_spark": _build_primer_spark(r_primer), "flash_jet": _build_flash_jet(r_cart),
        "powder_burn": _build_powder_burn(r_cart), "obturation_glow": _build_obturation_glow(r_cart),
        "rifling_vortex": _build_rifling_vortex(r_bullet), "muzzle_flash": _build_muzzle_flash(r_muzzle, core=False),
        "muzzle_core": _build_muzzle_flash(r_muzzle, core=True), "muzzle_smoke": _build_muzzle_smoke(r_muzzle),
        "spark_amber": _build_spark_amber(muzzle=False), "muzzle_spark": _build_spark_amber(muzzle=True),
        "mach_cone": _build_mach_cone(r_bullet),
    }
