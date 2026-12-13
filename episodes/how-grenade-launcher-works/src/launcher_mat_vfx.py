"""launcher_mat_vfx.py — Blender 5.3 Node Helpers, Transparent X-Ray & AgX Shadow-Bypassed VFX Shaders (Ep #19, <= 350 lines)."""
from __future__ import annotations

from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]

# AgX-Calibrated Molten Amber-Gold, Fiery Orange & Emerald-Cyan Palette (ZERO salmon-pink under AgX)
AMBER_DEEP: RGBA = (1.0, 0.36, 0.008, 1.0)
AMBER_FIERY: RGBA = (1.0, 0.48, 0.018, 1.0)
AMBER_GOLD: RGBA = (1.0, 0.68, 0.035, 1.0)
WHITE_GOLD: RGBA = (1.0, 0.94, 0.45, 1.0)
SOOT_VOLCANIC: RGBA = (0.010, 0.009, 0.009, 1.0)
CYAN_OPTICAL: RGBA = (0.08, 0.84, 1.0, 1.0)
EMERALD_CYAN: RGBA = (0.04, 0.92, 0.72, 1.0)
XRAY_STEEL_RIM: RGBA = (0.34, 0.80, 1.0, 1.0)


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    for k in keys:
        if local_roots.get(k) is not None: return local_roots[k]
    return local_roots.get("env") or next((v for v in local_roots.values() if v is not None), None)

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
    nt.links.new(vec, mp.inputs["Vector"])
    return mp.outputs["Vector"]

def noise(nt: Any, vec_sock: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = float(scale), float(detail)
    ns.inputs["Roughness"].default_value, ns.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec_sock, ns.inputs["Vector"])
    return ns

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
    nt.links.new(val_sock, mr.inputs["Value"])
    return mr.outputs["Result"]

def mix_n(nt: Any, dtype: str, fac: Any, a: Any, b: Any, a_sock: Any = None, b_sock: Any = None, blend: str = "MIX") -> Any:
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = dtype
    if dtype == "RGBA" and blend != "MIX": mx.blend_type = blend
    ia, ib, io = (2, 3, 0) if dtype == "FLOAT" else (6, 7, 2)
    mx.inputs[ia].default_value, mx.inputs[ib].default_value = a, b
    if isinstance(fac, (int, float)): mx.inputs[0].default_value = float(fac)
    else: nt.links.new(fac, mx.inputs[0])
    for sock, idx in ((a_sock, ia), (b_sock, ib)):
        if sock is not None: nt.links.new(sock, mx.inputs[idx])
    return mx.outputs[io]

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = tint; nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(shader_sock, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 6.5, rough: float = 0.62, dist: float = 1.15) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.0, rough=0.56, dist=0.55).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _facing_core(nt: Any, blend: float = 0.44, power: float = 1.65) -> Any:
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = float(blend)
    return math_n(nt, "POWER", math_n(nt, "SUBTRACT", v0=1.0, s1=lw.outputs["Facing"], clamp=True), v1=power, clamp=True)

def _add_em_bypass(nt: Any, col_sock: Any, str_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    em, tr, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeAddShader")
    tr.inputs["Color"].default_value = tint
    if isinstance(col_sock, tuple): em.inputs["Color"].default_value = col_sock
    else: nt.links.new(col_sock, em.inputs["Color"])
    nt.links.new(str_sock, em.inputs["Strength"]); nt.links.new(tr.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)

def _val_node(nt: Any, name: str, val: float) -> Any:
    v = nt.nodes.new("ShaderNodeValue"); v.name, v.outputs[0].default_value = name, float(val)
    return v.outputs[0]


def _build_xray_glass() -> bpy.types.Material:
    """Crystal-clear Fresnel Transparent X-Ray Gun/Barrel/Warhead Shader (`pow(Facing, 3.2)` + shadow bypass)."""
    mat, nt, out = new_mat("Mat_M203_XRay_Glass")
    lw, lp, geom = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.42
    rim = math_n(nt, "POWER", lw.outputs["Facing"], v1=3.2, clamp=True)
    vis = math_n(nt, "MULTIPLY", lp.outputs["Is Camera Ray"], math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)
    rim_str = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", rim, vis, clamp=True), _val_node(nt, "XRay_Rim_Strength", 1.55))
    tr, gl, mx_g = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlossy"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.68, 0.84, 0.96, 1.0), 0.14
    nt.links.new(math_n(nt, "MULTIPLY", rim, math_n(nt, "MULTIPLY", vis, v1=0.22, clamp=True), clamp=True), mx_g.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx_g.inputs[1]); nt.links.new(gl.outputs["BSDF"], mx_g.inputs[2])
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em.inputs["Color"].default_value = XRAY_STEEL_RIM; nt.links.new(rim_str, em.inputs["Strength"])
    nt.links.new(mx_g.outputs["Shader"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out)
    return mat


def _build_flow_arrow_mat() -> bpy.types.Material:
    """Glowing `@zackdfilms` 3D gas-bleed arrow (fiery amber tail -> emerald-cyan tip, shadow bypass)."""
    mat, nt, out = new_mat("Mat_FlowArrow_AmberCyan")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(obj_vec(nt, None), sep.inputs["Vector"])
    col = mix_n(nt, "RGBA", map_range(nt, sep.outputs["Z"], 0.001, 0.0105, 0.0, 1.0, "SMOOTHSTEP"), AMBER_FIERY, EMERALD_CYAN)
    vs = _val_node(nt, "FlowArrow_Strength", 4.8)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(vs, em.inputs["Strength"])
    nt.links.new(map_range(nt, vs, 0.0, 0.4, 0.0, 0.90, "SMOOTHSTEP"), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_hp_ignition_flash() -> bpy.types.Material:
    """Richer amber-gold 35,000 PSI copper cup ignition flash (peaked at 8.5, tight hot core)."""
    mat, nt, out = new_mat("Mat_Launcher_HP_Ignition_Flash")
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.4, 3.2, 3.2)), 6.0, 0.14, 15.0, detail=6.0, rough=0.60, dist=1.15)
    sig = math_n(nt, "MULTIPLY", _facing_core(nt, 0.44, 1.75), map_range(nt, turb, 0.24, 0.82, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    c1 = mix_n(nt, "RGBA", map_range(nt, sig, 0.08, 0.52, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.24, 0.004, 1.0), AMBER_GOLD)
    c2 = mix_n(nt, "RGBA", map_range(nt, sig, 0.68, 0.96, 0.0, 1.0, "SMOOTHSTEP"), AMBER_GOLD, WHITE_GOLD, a_sock=c1)
    _add_em_bypass(nt, c2, math_n(nt, "MULTIPLY", sig, _val_node(nt, "HP_Flash_Strength", 8.5)), out)
    return mat


def _build_feathered_smoke(name: str, op_name: str, scale_v: VEC3, col_lo: RGBA, col_hi: RGBA, dot_pow: float, max_op: float, heat_name: str = "", heat_val: float = 0.0, axial_x_span: tuple[float, float] | None = None) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    ov = obj_vec(nt, None)
    wisp = domain_warped_noise(nt, obj_vec(nt, None, scale_v), 4.6, 0.20, 11.5, detail=6.0, rough=0.64, dist=0.98)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "POWER", dot_ni, v1=dot_pow, clamp=True), map_range(nt, wisp, 0.24, 0.82, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if axial_x_span is not None:
        x0, x1 = axial_x_span; span = max(1e-4, x1 - x0)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
        raw_a = math_n(nt, "MULTIPLY", raw_a, math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], x0, x0 + 0.22 * span, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["X"], x1 - 0.28 * span, x1, 1.0, 0.0, "SMOOTHSTEP"), clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", wisp, col_lo, col_hi), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    if heat_name:
        bsdf.inputs["Emission Color"].default_value = AMBER_GOLD
        nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.54, 0.88, 0.0, 1.0, "SMOOTHSTEP"), _val_node(nt, heat_name, heat_val)), bsdf.inputs["Emission Strength"])
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, _val_node(nt, op_name, max_op), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_muzzle_embers() -> bpy.types.Material:
    """AgX-calibrated incandescent steel fragmentation sparks: deep orange (1.0, 0.30, 0.006) to bright amber-gold."""
    mat, nt, out = new_mat("Mat_Launcher_Muzzle_Embers")
    turb = noise(nt, obj_vec(nt, None, (2.2, 2.2, 2.2)), 3.2, detail=4.5, rough=0.60).outputs["Fac"]
    col = mix_n(nt, "RGBA", map_range(nt, turb, 0.20, 0.82, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.30, 0.006, 1.0), (1.0, 0.74, 0.08, 1.0))
    _add_em_bypass(nt, col, math_n(nt, "MULTIPLY", map_range(nt, turb, 0.16, 0.84, 0.45, 1.0, "SMOOTHSTEP"), _val_node(nt, "Ember_Strength", 13.5)), out)
    return mat


def _build_spin_arming_glow() -> bpy.types.Material:
    """Sleek luminous golden-amber coaxial helical spin ribbon matching internal `up/down` arrows (shadow bypass)."""
    mat, nt, out = new_mat("Mat_Launcher_Spin_Arming_Glow")
    ov = obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    grad = map_range(nt, sep.outputs["X"], -0.0218, -0.0110, 0.0, 1.0, "SMOOTHSTEP")
    col = mix_n(nt, "RGBA", grad, AMBER_DEEP, AMBER_GOLD)
    tail_a = map_range(nt, sep.outputs["X"], -0.0218, -0.0150, 0.14, 0.96, "SMOOTHSTEP")
    vs = _val_node(nt, "Spin_Glow_Strength", 4.2)
    em, tr, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(col, em.inputs["Color"]); nt.links.new(vs, em.inputs["Strength"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, vs, 0.0, 0.4, 0.0, 1.0, "SMOOTHSTEP"), tail_a, clamp=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)
    return mat


def _build_mach_shockwave() -> bpy.types.Material:
    """Grounded wide billowing earth-brown radial blast dust skirt hugging sandbag base & crater floor."""
    mat, nt, out = new_mat("Mat_Airburst_DustShockwave")
    ov = obj_vec(nt, None)
    turb = domain_warped_noise(nt, obj_vec(nt, None, (2.0, 2.0, 2.8)), 3.0, 0.30, 7.2, detail=6.0, rough=0.66, dist=0.85)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(ov, sep.inputs["Vector"])
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_f = math_n(nt, "POWER", math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True), v1=1.85, clamp=True)
    r_xy = vmath(nt, "LENGTH", vmath(nt, "MULTIPLY", ov, vec1=(1.0, 1.0, 0.0)))
    r_fade = math_n(nt, "MULTIPLY", map_range(nt, r_xy, 0.36, 0.56, 0.35, 1.0, "SMOOTHSTEP"), map_range(nt, r_xy, 0.90, 1.28, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    z_fade = math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["Z"], 0.0, 0.05, 0.72, 1.0, "SMOOTHSTEP"), map_range(nt, sep.outputs["Z"], 0.20, 0.36, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", dot_f, math_n(nt, "MULTIPLY", r_fade, z_fade, clamp=True), clamp=True), map_range(nt, turb, 0.18, 0.76, 0.32, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(mix_n(nt, "RGBA", turb, (0.14, 0.105, 0.070, 1.0), (0.28, 0.22, 0.145, 1.0)), bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.0), (("Sheen Weight",), 0.0)))
    tr, m1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(math_n(nt, "MULTIPLY", raw_a, _val_node(nt, "Shockwave_Opacity", 0.82), clamp=True), m1.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat


def _build_shrapnel_hot_rim() -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_Launcher_Shrapnel_Hot_Rim", principled=True)
    turb = noise(nt, obj_vec(nt, None, (8.0, 8.0, 8.0)), 14.0, detail=5.0, rough=0.58).outputs["Fac"]
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, turb, 0.22, 0.80, 0.0, 1.0, "SMOOTHSTEP"), AMBER_DEEP, WHITE_GOLD), bsdf.inputs["Emission Color"])
    nt.links.new(math_n(nt, "MULTIPLY", map_range(nt, turb, 0.18, 0.82, 0.55, 1.0, "SMOOTHSTEP"), _val_node(nt, "Shrapnel_Glow_Strength", 12.0)), bsdf.inputs["Emission Strength"])
    set_bsdf(bsdf, ((("Base Color",), (0.06, 0.055, 0.05, 1.0)), (("Metallic",), 0.92), (("Roughness",), 0.30)))
    return mat


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    _ = local_roots
    import launcher_mat_blast as MB

    return {
        "xray_glass": _build_xray_glass(), "flow_arrow_amber_cyan": _build_flow_arrow_mat(),
        "hp_ignition_flash": _build_hp_ignition_flash(), "vent_jet_plume": MB.build_vent_jet_plume(),
        "vent_metering_gas": MB.build_vent_metering_gas(),
        "muzzle_blast_smoke": MB.build_muzzle_blast_smoke(), "muzzle_crown_flash": MB.build_muzzle_crown_flash(),
        "muzzle_embers": _build_muzzle_embers(), "spin_arming_glow": _build_spin_arming_glow(),
        "aero_streamlines": MB.build_aero_streamline(),
        "airburst_fireball_core": MB.build_airburst_fireball_core(),
        "airburst_fireball": MB.build_airburst_fireball(), "airburst_smoke_plume": MB.build_airburst_smoke_plume(),
        "mach_shockwave": _build_mach_shockwave(), "shrapnel_hot_rim": _build_shrapnel_hot_rim(),
        "sandbag_sand_spray": MB.build_sandbag_sand_spray(),
        "dud_dust_puff": _build_feathered_smoke("Mat_Launcher_Dud_Dust_Puff", "Dud_Dust_Opacity", (2.2, 2.2, 2.4), (0.50, 0.40, 0.25, 1.0), (0.80, 0.68, 0.48, 1.0), 2.2, 0.42),
    }
