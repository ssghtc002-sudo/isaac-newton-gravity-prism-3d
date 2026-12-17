"""era_mat_vfx.py — Blender 5.3 Node Helpers & Volumetric AgX Fire/Smoke/Copper VFX Shaders (V2.5, <= 350 lines)."""
from __future__ import annotations
from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA, VEC3 = tuple[float, float, float, float], tuple[float, float, float]
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
AMBER_WHITE: RGBA = (1.0, 0.90, 0.520, 1.0)
SOOT_BLACK: RGBA = (0.014, 0.013, 0.013, 1.0)
CHARCOAL_SMOKE: RGBA = (0.048, 0.044, 0.041, 1.0)

def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None)

def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if not principled: return mat, nt, out
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

def set_bsdf(bsdf: Any, specs: tuple[tuple[tuple[str, ...], Any], ...]) -> None:
    for names, value in specs:
        for nm in names:
            if nm in bsdf.inputs and hasattr(bsdf.inputs[nm], "default_value"):
                dv = bsdf.inputs[nm].default_value
                bsdf.inputs[nm].default_value = float(value[0]) if (isinstance(value, tuple) and not hasattr(dv, "__len__")) else value
                break

def obj_vec(nt: Any, local_root: Any = None, scale: VEC3 | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if local_root is not None: tc.object = local_root
    vec = tc.outputs["Object"]
    if scale is None: return vec
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs["Vector"]

def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"]); return ns

def math_n(nt: Any, op: str, s0: Any = None, s1: Any = None, v0: float | None = None, v1: float | None = None, clamp: bool = False) -> Any:
    m = nt.nodes.new("ShaderNodeMath"); m.operation, m.use_clamp = op, clamp
    for idx, (s, v) in enumerate(((s0, v0), (s1, v1))):
        if s is not None: nt.links.new(s, m.inputs[idx])
        elif v is not None: m.inputs[idx].default_value = float(v)
    return m.outputs["Value"]

def vmath(nt: Any, op: str, s0: Any, s1: Any = None, vec1: VEC3 | None = None, scale: float | None = None) -> Any:
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = op; nt.links.new(s0, vm.inputs[0])
    if s1 is not None: nt.links.new(s1, vm.inputs[1])
    elif vec1 is not None: vm.inputs[1].default_value = vec1
    if scale is not None: vm.inputs["Scale"].default_value = float(scale)
    return vm.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

def map_range(nt: Any, val_sock: Any, fmin: float, fmax: float, tmin: float, tmax: float, interp: str = "LINEAR") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = interp, True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = float(fmin), float(fmax)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(tmin), float(tmax)
    nt.links.new(val_sock, mr.inputs["Value"]); return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None) -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]

def val_node(nt: Any, name: str, default: float) -> Any:
    vn = nt.nodes.new("ShaderNodeValue"); vn.name, vn.label, vn.outputs[0].default_value = name, name, float(default)
    return vn.outputs[0]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"]); nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2]); nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.45) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.70).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _feathered_dot_ni(nt: Any, power: float = 2.1) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    return math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True), v1=float(power), clamp=True)

def _axial_fade(nt: Any, x_in: float = 0.08, x_out: float = 0.34, reverse_x: bool = False, x_end: float = 1.0, out_pow: float = 1.0) -> Any:
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    gx = math_n(nt, "SUBTRACT", v0=1.0, s1=sep.outputs["X"], clamp=True) if reverse_x else sep.outputs["X"]
    f_out = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, gx, x_out, x_end, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if out_pow != 1.0: f_out = math_n(nt, "POWER", f_out, v1=out_pow, clamp=True)
    return math_n(nt, "MULTIPLY", map_range(nt, gx, 0.0, x_in, 0.0, 1.0, "SMOOTHSTEP"), f_out, clamp=True)

def _mix_transparent(nt: Any, fac_sock: Any, shader_sock: Any, out: Any) -> None:
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(shader_sock, mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)

def _facing_rim(nt: Any, blend: float, power: float) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", lw.outputs["Facing"], v1=float(power), clamp=True)

def _wire_additive_emission(nt: Any, col_sock: Any, str_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    tr, add_sh = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def _build_feathered_fire_blast(vfx_root: Any, name: str, val_name: str, *, em_peak: float, soot_cut: float, n_scale: float, feather_pow: float = 2.1, soot_opacity: float = 0.88) -> bpy.types.Material:
    """AgX multi-shell feathered molten amber-gold fire + rolling carbon soot (`abs(dot(N,I))^2.1 * warped_noise`, `shadow_bypass`)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, vfx_root, (n_scale, n_scale, n_scale * 0.90))
    turb = domain_warped_noise(nt, o_vec, 2.8, 0.22, 6.8, detail=6.5, rough=0.64, dist=1.20)
    inten = val_node(nt, val_name, 1.0)
    sig = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, feather_pow), map_range(nt, turb, 0.16, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    fire_t = map_range(nt, sig, soot_cut, min(0.95, soot_cut + 0.28), 0.0, 1.0, "SMOOTHSTEP")
    hot_t = map_range(nt, sig, soot_cut + 0.14, min(0.98, soot_cut + 0.40), 0.0, 1.0, "SMOOTHSTEP")
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mix_n(nt, "RGBA", hot_t, AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fire_t, v1=em_peak), inten), em.inputs["Strength"])
    soot = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(soot, ((("Base Color",), SOOT_BLACK), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.03), (("Metallic",), 0.0)))
    mix_fs = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fire_t, mix_fs.inputs["Fac"]); nt.links.new(soot.outputs["BSDF"], mix_fs.inputs[1]); nt.links.new(em.outputs["Emission"], mix_fs.inputs[2])
    _mix_transparent(nt, math_n(nt, "MULTIPLY", map_range(nt, sig, 0.08, 0.54, 0.0, soot_opacity, "SMOOTHSTEP"), inten, clamp=True), mix_fs.outputs["Shader"], out)
    return mat


def _build_feathered_smoke(
    vfx_root: Any, name: str, op_node: str, ember_node: str, default_op: float, default_ember: float, *,
    n_scale: float = 3.2, feather_pow: float = 2.25, axial_rise: bool = False,
) -> bpy.types.Material:
    """Grounded feathered multi-shell dark-charcoal blast smoke (`abs(dot(N,I))^2.25 * warped_noise`, `shadow_bypass`)."""
    mat, nt, out = new_mat(name)
    o_vec = obj_vec(nt, vfx_root, (n_scale, n_scale, n_scale * 0.80))
    billow = domain_warped_noise(nt, o_vec, 2.2, 0.24, 5.4, detail=6.0, rough=0.66, dist=1.05)
    sig = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, feather_pow), map_range(nt, billow, 0.20, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if axial_rise:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
        fz = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.16, 0.0, 1.0, "SMOOTHSTEP"),
                    math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, sep.outputs["Z"], 0.48, 0.98, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
        sig = math_n(nt, "MULTIPLY", sig, fz, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, billow, 0.20, 0.80, 0.0, 1.0), SOOT_BLACK, CHARCOAL_SMOKE), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Metallic",), 0.0)))
    bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
    ember_m = math_n(nt, "MULTIPLY", map_range(nt, sig, 0.42, 0.82, 0.0, 1.0, "SMOOTHSTEP"), val_node(nt, ember_node, default_ember))
    nt.links.new(ember_m, bsdf.inputs["Emission Strength"])
    alpha_f = math_n(nt, "MULTIPLY", map_range(nt, sig, 0.10, 0.62, 0.0, 0.84, "SMOOTHSTEP"), val_node(nt, op_node, default_op), clamp=True)
    _mix_transparent(nt, alpha_f, bsdf.outputs["BSDF"], out)
    return mat


def _build_copper_jet_glow(vfx_root: Any) -> bpy.types.Material:
    """Searing Mach-25 white-gold/molten-amber hypersonic plasma boundary sheath (feathered, ZERO thick neon tube)."""
    mat, nt, out = new_mat("Mat_ERA_Copper_Jet_Glow")
    streak = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.8, 32.0, 32.0)), 12.0, 0.025, 36.0, detail=5.5, rough=0.60, dist=0.90)
    taper = _axial_fade(nt, 0.06, 0.86, reverse_x=False)
    core = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 2.35), taper, clamp=True)
    glow = math_n(nt, "MULTIPLY", core, map_range(nt, streak, 0.28, 0.82, 0.30, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, glow, 0.16, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", glow, val_node(nt, "Jet_Glow_Strength", 13.5)), out)
    return mat


def _build_copper_molten_slug(vfx_root: Any) -> bpy.types.Material:
    """Jagged tumbling incandescent sheared copper slug: bright molten white-gold core fading to hot copper edges."""
    mat, nt, bsdf, _ = new_mat("Mat_ERA_Copper_MoltenSlug", principled=True)
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (18.0, 18.0, 18.0)), 5.0, 0.06, 16.0, detail=5.5, rough=0.62, dist=1.0)
    hot = map_range(nt, turb, 0.22, 0.80, 0.38, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", hot, (0.32, 0.11, 0.032, 1.0), (1.0, 0.56, 0.14, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, hot, 0.0, 1.0, 0.28, 0.08), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.96), (("Specular IOR Level", "Specular"), 0.68), (("Coat Weight", "Clearcoat"), 0.06)))
    add_bump(nt, turb, bsdf, 0.28, 0.0007)
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, hot, 0.45, 0.92, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE), bsdf.inputs["Emission Color"])
    nt.links.new(map_range(nt, hot, 0.20, 0.92, 2.2, 12.5, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    return mat


def _build_flyer_shear_scar(vfx_root: Any) -> bpy.types.Material:
    """Crisp white-hot glowing jet-gouge scar across moving outer flyer plate face (ZERO lumpy coral blob!)."""
    mat, nt, out = new_mat("Mat_ERA_Flyer_ShearScar")
    gen = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gen, sep.inputs["Vector"])
    # Fade softly along length (Z) and across narrow gouge width (Y) so scar glows crisply inside metal groove
    fy = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, math_n(nt, "ABSOLUTE", math_n(nt, "SUBTRACT", sep.outputs["Y"], v1=0.5)), 0.08, 0.48, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    fz = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.14, 0.0, 1.0, "SMOOTHSTEP"),
                math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, sep.outputs["Z"], 0.62, 1.0, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    turb = noise(nt, obj_vec(nt, vfx_root, (24.0, 24.0, 14.0)), 18.0, detail=5.0, rough=0.65).outputs["Fac"]
    sig = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", fy, fz, clamp=True), map_range(nt, turb, 0.22, 0.82, 0.55, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", sig, val_node(nt, "Shear_Scar_Strength", 16.0)), em.inputs["Strength"])
    _mix_transparent(nt, map_range(nt, sig, 0.05, 0.45, 0.0, 0.96, "SMOOTHSTEP"), em.outputs["Emission"], out)
    return mat


def _build_copper_splash_glow(vfx_root: Any) -> bpy.types.Material:
    """Crisp molten copper & piezo impact spark-flash core (AgX molten amber-gold -> white-gold, ZERO pale-pink blob!)."""
    mat, nt, out = new_mat("Mat_ERA_Copper_Splash_Glow")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (5.5, 5.5, 5.5)), 9.0, 0.07, 24.0, detail=6.5, rough=0.64, dist=1.25)
    core = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 2.3), map_range(nt, turb, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.22, 0.86, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", map_range(nt, core, 0.0, 1.0, 0.0, 15.0), val_node(nt, "Splash_Glow_Strength", 1.15)), out)
    return mat


def _build_ordinary_exit_jet(vfx_root: Any) -> bpy.types.Material:
    """Beat-1C narrow incandescent plasma exit jet stream fading cleanly into spall droplets."""
    mat, nt, out = new_mat("Mat_ERA_Ordinary_Exit_Jet")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (2.2, 16.0, 16.0)), 10.0, 0.06, 28.0, detail=6.5, rough=0.65, dist=1.2)
    ax = _axial_fade(nt, 0.04, 0.14, x_end=0.68, out_pow=1.55)
    core = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 2.4), ax, clamp=True), map_range(nt, turb, 0.30, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, core, 0.18, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, math_n(nt, "MULTIPLY", map_range(nt, core, 0.0, 1.0, 0.0, 14.5), val_node(nt, "Exit_Jet_Strength", 1.10)), out)
    return mat


def _build_deflection_sparks(vfx_root: Any) -> bpy.types.Material:
    """Crisp molten amber-gold directional ballistic sparks (100% shadow-bypassed, zero stiff white toothpicks)."""
    mat, nt, out = new_mat("Mat_ERA_Deflection_Sparks")
    n = noise(nt, obj_vec(nt, vfx_root, (6.0, 18.0, 18.0)), 42.0, detail=4.5, rough=0.58).outputs["Fac"]
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, n, 0.25, 0.85, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_GOLD), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, n, 0.18, 0.84, 0.65, 1.25), val_node(nt, "Spark_Strength", 12.5)), em.inputs["Strength"])
    shadow_bypass(nt, em.outputs["Emission"], out)
    return mat


def _build_rpg_exhaust(vfx_root: Any) -> bpy.types.Material:
    """Blazing RPG-7 rocket motor exhaust plume (AgX molten amber-gold core, shadow bypass)."""
    mat, nt, out = new_mat("Mat_ERA_RPG_Exhaust")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.2, 4.8, 4.8)), 7.2, 0.06, 21.0, detail=7.0, rough=0.66, dist=1.55)
    core = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 1.85), _axial_fade(nt, 0.04, 0.34, reverse_x=True), clamp=True)
    sig = math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.24, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    col = mix_n(nt, "RGBA", map_range(nt, sig, 0.14, 0.84, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, AMBER_WHITE)
    _wire_additive_emission(nt, col, map_range(nt, sig, 0.0, 1.0, 0.0, 18.0), out)
    return mat


def _build_dust_kickup_plume(vfx_root: Any, name: str = "Mat_ERA_Dust_Kickup_Plume", tint: RGBA = (0.52, 0.43, 0.31, 1.0), val_name: str = "Dust_Opacity", default_op: float = 0.10) -> bpy.types.Material:
    """Feathered wind-sheared desert dust / contrail wisps (`abs(dot(N,I))^2.1 * warped_noise`, shadow bypass)."""
    mat, nt, out = new_mat(name)
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.2, 2.0, 1.2)), 2.4, 0.24, 4.8, detail=4.5, rough=0.62, dist=0.70)
    mask = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 2.15), map_range(nt, wisp, 0.30, 0.80, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), tint), (("Roughness",), 0.96), (("Specular IOR Level", "Specular"), 0.02), (("Metallic",), 0.0)))
    _mix_transparent(nt, math_n(nt, "MULTIPLY", mask, val_node(nt, val_name, default_op), clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_hull_scorch_splatter(vfx_root: Any) -> bpy.types.Material:
    """Dead-flat radial black carbon-soot blast starburst (`Specular=0.03`) + fused copper slag flecks on intact RHA."""
    mat, nt, bsdf, out = new_mat("Mat_ERA_Hull_Scorch_Splatter", principled=True)
    o_vec, fan_vec = obj_vec(nt, vfx_root, (1.0, 1.0, 1.0)), obj_vec(nt, vfx_root, (1.0, 0.82, 0.62))
    turb = domain_warped_noise(nt, fan_vec, 7.0, 0.075, 20.0, detail=7.0, rough=0.72, dist=1.40)
    flecks = map_range(nt, noise(nt, o_vec, 72.0, detail=5.5, rough=0.74).outputs["Fac"], 0.60, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    rad = vmath(nt, "LENGTH", fan_vec)
    core_char = math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, rad, 0.16, 0.56, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    soot_a = math_n(nt, "MULTIPLY", core_char, map_range(nt, turb, 0.10, 0.60, 0.58, 0.99, "SMOOTHSTEP"), clamp=True)
    fleck_a = math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", v0=1.0, s1=map_range(nt, rad, 0.04, 0.22, 0.0, 1.0, "SMOOTHSTEP"), clamp=True), flecks, clamp=True)
    nt.links.new(mix_n(nt, "RGBA", flecks, (0.004, 0.0035, 0.0035, 1.0), (0.86, 0.38, 0.12, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(mix_n(nt, "FLOAT", flecks, 0.02, 0.94), bsdf.inputs["Metallic"])
    nt.links.new(mix_n(nt, "FLOAT", flecks, 0.98, 0.20), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Specular IOR Level", "Specular"), 0.03), (("Coat Weight", "Clearcoat"), 0.0), (("Sheen Weight",), 0.0)))
    bsdf.inputs["Emission Color"].default_value = AMBER_DEEP
    nt.links.new(math_n(nt, "MULTIPLY", fleck_a, val_node(nt, "Scorch_Heat", 0.35)), bsdf.inputs["Emission Strength"])
    _mix_transparent(nt, math_n(nt, "MAXIMUM", soot_a, fleck_a, clamp=True), bsdf.outputs["BSDF"], out)
    return mat


def _build_shock_ring_optical(vfx_root: Any) -> bpy.types.Material:
    """Thin feathered grazing-rim optical shockwave ring expanding from ERA blast (alpha <= 0.14, ZERO plastic dome)."""
    mat, nt, out = new_mat("Mat_ERA_Shock_Ring_Optical")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (3.0, 3.0, 3.0)), 8.0, 0.05, 22.0, detail=5.0, rough=0.60, dist=0.80)
    sig = math_n(nt, "MULTIPLY", _facing_rim(nt, 0.22, 2.8), map_range(nt, turb, 0.30, 0.80, 0.20, 1.0, "SMOOTHSTEP"), clamp=True)
    _wire_additive_emission(nt, mix_n(nt, "RGBA", sig, (1.0, 0.72, 0.40, 1.0), (1.0, 0.92, 0.78, 1.0)), math_n(nt, "MULTIPLY", sig, val_node(nt, "Shock_Ring_Strength", 2.2)), out)
    return mat


def _build_copper_sheared_slug(vfx_root: Any) -> bpy.types.Material:
    """Warm AgX sheared ballistic copper slug: molten copper-amber `(1.0,0.38,0.01)` tail -> bright gold `(1.0,0.80,0.22)` head."""
    mat, nt, bsdf, _ = new_mat("Mat_ERA_Copper_ShearedSlug", principled=True)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs["Vector"])
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (16.0, 16.0, 16.0)), 6.0, 0.05, 18.0, detail=5.0, rough=0.60, dist=0.9)
    tip_t = map_range(nt, sep.outputs["X"], 0.10, 0.90, 0.0, 1.0, "SMOOTHSTEP")
    hot = map_range(nt, math_n(nt, "MULTIPLY", tip_t, map_range(nt, turb, 0.18, 0.82, 0.68, 1.0), clamp=True), 0.04, 0.94, 0.0, 1.0, "SMOOTHSTEP")
    nt.links.new(mix_n(nt, "RGBA", hot, (0.36, 0.11, 0.022, 1.0), (1.0, 0.56, 0.10, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, hot, 0.0, 1.0, 0.28, 0.09), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ((("Metallic",), 0.96), (("Specular IOR Level", "Specular"), 0.68), (("Coat Weight", "Clearcoat"), 0.05)))
    add_bump(nt, turb, bsdf, 0.22, 0.0005)
    nt.links.new(mix_n(nt, "RGBA", hot, (1.0, 0.38, 0.012, 1.0), (1.0, 0.80, 0.22, 1.0)), bsdf.inputs["Emission Color"])
    nt.links.new(map_range(nt, hot, 0.0, 1.0, 4.8, 12.2, "SMOOTHSTEP"), bsdf.inputs["Emission Strength"])
    return mat


def _build_cavity_blast_wisp(vfx_root: Any) -> bpy.types.Material:
    """Compact multi-shell feathered dark-soot wisp rimmed with internal AgX molten embers (`1188/1410`, zero beige fog!)."""
    mat, nt, out = new_mat("Mat_ERA_CavityBlastWisp")
    o_vec = obj_vec(nt, vfx_root, (5.2, 5.2, 4.6))
    billow = domain_warped_noise(nt, o_vec, 2.8, 0.26, 6.8, detail=6.5, rough=0.68, dist=1.25)
    sig = math_n(nt, "MULTIPLY", _feathered_dot_ni(nt, 2.35), map_range(nt, billow, 0.22, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    ember_t = map_range(nt, sig, 0.46, 0.80, 0.0, 1.0, "SMOOTHSTEP")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, billow, 0.20, 0.82, 0.0, 1.0), (0.006, 0.006, 0.0065, 1.0), (0.022, 0.020, 0.019, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Specular IOR Level", "Specular"), 0.01), (("Metallic",), 0.0)))
    nt.links.new(mix_n(nt, "RGBA", ember_t, AMBER_DEEP, AMBER_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", ember_t, val_node(nt, "CavityWisp_Ember", 4.8)), bsdf.inputs["Emission Strength"])
    alpha_f = math_n(nt, "MULTIPLY", map_range(nt, sig, 0.12, 0.64, 0.0, 0.86, "SMOOTHSTEP"), val_node(nt, "CavityWisp_Op", 0.78), clamp=True)
    _mix_transparent(nt, alpha_f, bsdf.outputs["BSDF"], out)
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all 18 AgX-calibrated, 100% local-space multi-shell feathered & shadow-bypassed VFX materials (V2.5)."""
    vr, sr = pick_root(local_roots, "vfx", "era", "hero"), pick_root(local_roots, "hull", "armor", "hero")
    return {
        "copper_jet_glow": _build_copper_jet_glow(vr), "copper_molten_slug": _build_copper_molten_slug(vr),
        "copper_sheared_slug": _build_copper_sheared_slug(vr), "era_cavity_wisp": _build_cavity_blast_wisp(vr),
        "flyer_shear_scar": _build_flyer_shear_scar(vr), "copper_splash_glow": _build_copper_splash_glow(vr),
        "ordinary_exit_jet": _build_ordinary_exit_jet(vr),
        "era_blast_wave": _build_feathered_fire_blast(vr, "Mat_ERA_Blast_Wave", "Blast_Intensity", em_peak=9.8, soot_cut=0.45, n_scale=3.6, feather_pow=2.1, soot_opacity=0.86),
        "era_blast_flash": _build_feathered_fire_blast(vr, "Mat_ERA_Blast_Flash", "Flash_Strength", em_peak=13.5, soot_cut=0.41, n_scale=4.8, feather_pow=2.0, soot_opacity=0.92),
        "era_blast_smoke_dense": _build_feathered_smoke(vr, "Mat_ERA_BlastSmoke_Dense", "BlastSmoke_Opacity", "BlastSmoke_Ember", 0.78, 1.4, n_scale=3.4, feather_pow=2.2),
        "aftermath_smoke": _build_feathered_smoke(vr, "Mat_ERA_AftermathSmoke", "AftermathSmoke_Op", "AftermathSmoke_Ember", 0.56, 0.08, n_scale=3.8, feather_pow=2.3, axial_rise=True),
        "rpg_det_wave": _build_feathered_fire_blast(vr, "Mat_ERA_RPG_DetWave", "RPG_Det_Strength", em_peak=12.0, soot_cut=0.42, n_scale=14.0, feather_pow=1.8, soot_opacity=0.90),
        "deflection_sparks": _build_deflection_sparks(vr), "rpg_rocket_exhaust": _build_rpg_exhaust(vr),
        "dust_kickup_plume": _build_dust_kickup_plume(vr),
        "blast_smoke_pale": _build_dust_kickup_plume(vr, "Mat_ERA_Blast_Smoke", (0.36, 0.34, 0.31, 1.0), "Smoke_Opacity", 0.20),
        "hull_scorch_splatter": _build_hull_scorch_splatter(sr), "shock_ring_optical": _build_shock_ring_optical(vr),
    }
