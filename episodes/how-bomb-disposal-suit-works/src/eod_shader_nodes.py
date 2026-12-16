"""eod_shader_nodes.py — Reusable Blender 5.3 Safe Shader Node & AgX Shadow-Bypass Primitives (<= 330 lines)."""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-calibrated molten orange-amber detonation palette (ZERO cream-white or pink washout)
AMBER_DEEP: RGBA = (1.0, 0.28, 0.005, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.58, 0.022, 1.0)
AMBER_CORE: RGBA = (1.0, 0.78, 0.140, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.90, 0.450, 1.0)
SOOT_BLACK: RGBA = (0.009, 0.008, 0.008, 1.0)
CLINICAL_BLUE: RGBA = (0.14, 0.64, 1.0, 1.0)
CLINICAL_CYAN: RGBA = (0.50, 0.88, 1.0, 1.0)
EAR_STRESS_LO: RGBA = (1.0, 0.34, 0.018, 1.0)
EAR_STRESS_HI: RGBA = (1.0, 0.72, 0.090, 1.0)
CRIMSON_STRESS: RGBA = (1.0, 0.14, 0.015, 1.0)
TEAL_XRAY: RGBA = (0.08, 0.58, 0.72, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    """Return the first matching non-None local root object for static environment object-space shaders."""
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    """Create or reset a Cycles node material with OutputMaterial (and optional Principled BSDF)."""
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
    """Local-space `TexCoord(object=local_root).Object` vector (`local_root=None` = own object space)."""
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
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]


def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]


def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2]/[3]->[0]` FLOAT, `[6]/[7]->[2]` RGBA)."""
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)):
        mx.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None:
            nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])


def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    """Route Shadow Rays to Transparent BSDF so VFX/glass meshes never cast opaque shadows."""
    lp, tr, m = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], m.inputs["Fac"])
    nt.links.new(shader_sock, m.inputs[1])
    nt.links.new(tr.outputs["BSDF"], m.inputs[2])
    nt.links.new(m.outputs["Shader"], out.inputs["Surface"])


def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 7.0, rough: float = 0.62, dist: float = 1.35) -> Any:
    """2-stage domain-warped 3D organic `Noise` turbulence (ZERO Voronoi)."""
    n1 = noise(nt, o_vec, s1, detail=4.0, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def facing_core(nt: Any, blend: float = 0.44, power: float = 1.50) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)


def add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"])
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)


def build_clearing_smoke() -> bpy.types.Material:
    """Feathered noise-dissolved drifting smoke wisps (`alpha=0` well inside mesh bounds -> ZERO circular sky spheres!)."""
    mat, nt, out = new_mat("Mat_EOD_Clearing_Smoke")
    raw = obj_vec(nt, None)
    r_local = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(1.0, 1.0, 0.78)))
    # Strict radial dissolve to 0.0 well inside displaced cloud radius (~0.85) so NO sphere rim EVER appears!
    r_fade = map_range(nt, r_local, 0.28, 0.80, 1.0, 0.0, "SMOOTHSTEP")
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 0.95, 1.25)), 1.8, 0.46, 4.6, detail=7.5, rough=0.70, dist=1.35)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    sun_rim = map_range(nt, math_n(nt, "ADD", sep_n.outputs["Z"], sep_n.outputs["X"]), -0.40, 1.15, 0.0, 1.0, "SMOOTHSTEP")
    feath = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=2.40, clamp=True), r_fade, clamp=True)
    alpha = math_n(nt, "MULTIPLY", feath, map_range(nt, wisp, 0.42, 0.84, 0.0, 0.40, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    core_c = mix_n(nt, "RGBA", wisp, (0.055, 0.052, 0.050, 1.0), (0.18, 0.165, 0.145, 1.0))
    nt.links.new(mix_n(nt, "RGBA", sun_rim, (0.07, 0.066, 0.062, 1.0), (0.46, 0.39, 0.30, 1.0), a_sock=core_c), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.010), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_boron_ceramic() -> bpy.types.Material:
    """Gritty matte dark-charcoal sintered SiC/B4C hexagonal strike ceramic (linear 0.014-0.032, Rough 0.54-0.78)."""
    mat, nt, bsdf, _ = new_mat("Mat_EOD_Boron_Ceramic", principled=True)
    vec = obj_vec(nt, None, (36.0, 36.0, 36.0))
    grit = noise(nt, vec, 28.0, detail=8.0, rough=0.76).outputs["Fac"]
    micro = noise(nt, vec, 145.0, detail=6.0, rough=0.72).outputs["Fac"]
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.012
    base_c = mix_n(nt, "RGBA", grit, (0.013, 0.014, 0.016, 1.0), (0.032, 0.034, 0.038, 1.0))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, ao.outputs["AO"], 0.16, 0.90, 0.0, 1.0, "SMOOTHSTEP"), (0.004, 0.004, 0.005, 1.0), (0.02, 0.02, 0.02, 1.0), b_sock=base_c), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, mix_n(nt, "FLOAT", 0.40, 0.5, 0.5, a_sock=grit, b_sock=micro), 0.18, 0.82, 0.54, 0.78), bsdf.inputs["Roughness"])
    add_bump(nt, mix_n(nt, "FLOAT", 0.48, 0.5, 0.5, a_sock=grit, b_sock=micro), bsdf, 0.34, 0.00058)
    set_bsdf(bsdf, ((("Metallic",), 0.03), (("Specular IOR Level", "Specular"), 0.30), (("Coat Weight", "Clearcoat"), 0.0)))
    return mat


def _build_ceramic_crack() -> bpy.types.Material:
    """Dark fractured charcoal ceramic with animated molten-amber spiderweb glow for Beat 2B strike highlight."""
    mat, nt, bsdf, _ = new_mat("Mat_EOD_Ceramic_Crack", principled=True)
    raw = obj_vec(nt, None)
    d_c = vmath(nt, "LENGTH", vmath(nt, "SUBTRACT", raw, vec1=(0.024, -0.010, -0.006)))
    hot = map_range(nt, d_c, 0.012, 0.070, 1.0, 0.10, "SMOOTHSTEP")
    grit = noise(nt, obj_vec(nt, None, (95.0, 95.0, 95.0)), 8.0, detail=6.0, rough=0.72).outputs["Fac"]
    gv = nt.nodes.new("ShaderNodeValue")
    gv.name, gv.outputs[0].default_value = "Ceramic_Crack_Glow", 5.2
    nt.links.new(mix_n(nt, "RGBA", grit, (0.006, 0.006, 0.006, 1.0), (0.022, 0.020, 0.018, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "RGBA", hot, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", hot, gv.outputs[0]), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Roughness",), 0.76), (("Metallic",), 0.04), (("Specular IOR Level", "Specular"), 0.18)))
    return mat


def _build_chest_carbon_scorch() -> bpy.types.Material:
    """Heavy feathered radial carbon-black blast scorching & soot deposition across Beat 4 damaged hex plate."""
    mat, nt, out = new_mat("Mat_EOD_Chest_Carbon_Scorch")
    raw = obj_vec(nt, None)
    r_yz = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(0.0, 1.0, 0.88)))
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (16.0, 16.0, 16.0)), 1.5, 0.36, 4.5, detail=7.0, rough=0.72, dist=1.15)
    r_fade = map_range(nt, r_yz, 0.022, 0.118, 0.96, 0.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", r_fade, map_range(nt, wisp, 0.14, 0.72, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.004, 0.004, 0.004, 1.0), (0.020, 0.018, 0.016, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.014)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_detonator_box_metal() -> bpy.types.Material:
    """Clean matte painted dark olive-black metal PBR for EOD detonator box."""
    mat, nt, bsdf, _ = new_mat("Mat_EOD_Detonator_Metal", principled=True)
    vec = obj_vec(nt, None, (14.0, 14.0, 14.0))
    wear = noise(nt, vec, 9.0, detail=6.0, rough=0.64).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, wear, 0.25, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (0.022, 0.027, 0.020, 1.0), (0.042, 0.048, 0.038, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, wear, 0.2, 0.8, 0.42, 0.52), bsdf.inputs["Roughness"])
    add_bump(nt, wear, bsdf, 0.08, 0.00035)
    set_bsdf(bsdf, ((("Metallic",), 0.34), (("Specular IOR Level", "Specular"), 0.32)))
    return mat


def _build_pad_scorch() -> bpy.types.Material:
    """Bold feathered radial dark charred concrete blast-scorch decal grounding detonation fireball onto Z=0 pad."""
    mat, nt, out = new_mat("Mat_EOD_Pad_Scorch")
    raw = obj_vec(nt, None)
    r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(1.0, 1.0, 0.0)))
    wisp = domain_warped_noise(nt, obj_vec(nt, None, (0.95, 0.95, 0.95)), 1.6, 0.38, 4.4, detail=7.0, rough=0.68, dist=0.95)
    r_fade = map_range(nt, r_xy, 0.30, 0.98, 0.98, 0.0, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", r_fade, map_range(nt, wisp, 0.16, 0.72, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, (0.004, 0.004, 0.004, 1.0), (0.022, 0.018, 0.014, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.015)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def build_visor_polycarbonate() -> bpy.types.Material:
    """Sleek TIR-proof dark-tinted ballistic polycarbonate shield with crisp HDRI Fresnel & directional Beat 4 soot."""
    mat, nt, out = new_mat("Mat_EOD_Visor_Polycarbonate")
    vec = obj_vec(nt, None, (9.0, 9.0, 9.0))
    scuff = map_range(nt, noise(nt, vec, 120.0, detail=5.0, rough=0.56).outputs["Fac"], 0.20, 0.85, 0.012, 0.034)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.09, 0.13, 0.16, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.90, 0.95, 1.00, 1.0)
    nt.links.new(scuff, gl.inputs["Roughness"])
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.58
    mx_glass = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(map_range(nt, fr.outputs["Fac"], 0.0, 1.0, 0.18, 0.82, "SMOOTHSTEP"), mx_glass.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_glass.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx_glass.inputs[2])
    sv = nt.nodes.new("ShaderNodeValue")
    sv.name, sv.outputs[0].default_value = "Visor_Soot_Mix", 0.0
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    rim_m = map_range(nt, sep.outputs["Z"], -0.02, 0.052, 0.25, 1.0, "SMOOTHSTEP")
    soot_pat = math_n(nt, "MULTIPLY", rim_m, map_range(nt, noise(nt, vec, 4.8, detail=7.0, rough=0.74).outputs["Fac"], 0.22, 0.72, 0.18, 0.82, "SMOOTHSTEP"), clamp=True)
    soot_bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot_bsdf, ((("Base Color",), (0.018, 0.016, 0.015, 1.0)), (("Roughness",), 0.94), (("Specular IOR Level", "Specular"), 0.03)))
    mx_soot = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", sv.outputs[0], soot_pat, clamp=True), mx_soot.inputs["Fac"])
    nt.links.new(mx_glass.outputs["Shader"], mx_soot.inputs[1])
    nt.links.new(soot_bsdf.outputs["BSDF"], mx_soot.inputs[2])
    shadow_bypass(nt, mx_soot.outputs["Shader"], out, tint=(0.76, 0.82, 0.86, 1.0))
    return mat


def _build_xray_vignette_backdrop() -> bpy.types.Material:
    """Feathered deep midnight-teal backdrop behind Beat 3B X-ray tech so sandbags NEVER clutter translucent organs."""
    mat, nt, out = new_mat("Mat_EOD_Xray_Vignette_Backdrop")
    raw = obj_vec(nt, None)
    r_xz = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", raw, vec1=(0.46, 0.0, 0.44)))
    alpha = map_range(nt, r_xz, 0.58, 0.98, 0.96, 0.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.001, 0.004, 0.009, 1.0)), (("Roughness",), 0.98), (("Specular IOR Level", "Specular"), 0.0)))
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def build_simple_vfx_mats() -> dict[str, Any]:
    """Build matte cutaway liner, dark helmet liner, pulsing LED, visor edge, clinical backing, SiC ceramic & scorch."""
    m_cav, _, b_cav, _ = new_mat("Mat_EOD_Cutaway_Cavity", principled=True)
    set_bsdf(b_cav, ((("Base Color",), (0.007, 0.008, 0.009, 1.0)), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02)))
    m_lin, _, b_lin, _ = new_mat("Mat_EOD_Helmet_Liner", principled=True)
    set_bsdf(b_lin, ((("Base Color",), (0.010, 0.011, 0.012, 1.0)), (("Roughness",), 0.94), (("Specular IOR Level", "Specular"), 0.04)))
    m_led, nt_l, b_led, _ = new_mat("Mat_EOD_Armed_LED", principled=True)
    lv = nt_l.nodes.new("ShaderNodeValue")
    lv.name, lv.outputs[0].default_value = "Armed_LED_Strength", 18.0
    set_bsdf(b_led, ((("Base Color",), (0.65, 0.02, 0.01, 1.0)), (("Roughness",), 0.18), (("Emission Color",), (1.0, 0.03, 0.01, 1.0))))
    nt_l.links.new(lv.outputs[0], b_led.inputs["Emission Strength"])
    m_ve, nt_v, out_v = new_mat("Mat_EOD_Visor_Edge_Green")
    b_ve = nt_v.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(b_ve, ((("Base Color",), (0.02, 0.10, 0.06, 1.0)), (("Roughness",), 0.18), (("IOR",), 1.50), (("Specular IOR Level", "Specular"), 0.32)))
    shadow_bypass(nt_v, b_ve.outputs["BSDF"], out_v, tint=(0.65, 0.85, 0.74, 1.0))
    return {
        "cutaway_cavity": m_cav, "helmet_liner": m_lin, "armed_led": m_led, "visor_edge_green": m_ve,
        "clinical_backing": _build_xray_vignette_backdrop(), "visor_polycarbonate": build_visor_polycarbonate(),
        "boron_ceramic": _build_boron_ceramic(), "ceramic_crack": _build_ceramic_crack(),
        "chest_carbon_scorch": _build_chest_carbon_scorch(),
        "detonator_box_metal": _build_detonator_box_metal(), "pad_scorch": _build_pad_scorch(),
    }
