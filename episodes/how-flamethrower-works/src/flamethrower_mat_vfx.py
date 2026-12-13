"""flamethrower_mat_vfx.py — Blender 5.3 Node Helpers & AgX-Punchy Feathered VFX Shaders (Episode #09, <= 345 lines)."""
from __future__ import annotations
from typing import Any
import bpy  # type: ignore[import-not-found]

RGBA = tuple[float, float, float, float]
VEC3 = tuple[float, float, float]
# AgX - Punchy calibrated fire palette (Strength <= 10.8, ZERO salmon-peach washout!)
CRIMSON_EMBER: RGBA = (0.85, 0.07, 0.002, 1.0)
MOLTEN_AMBER: RGBA = (1.0, 0.28, 0.005, 1.0)
GOLDEN_CORE: RGBA = (1.0, 0.68, 0.06, 1.0)
SOOT_CHARCOAL: RGBA = (0.015, 0.012, 0.010, 1.0)
SKY_CRIMSON: RGBA = (0.88, 0.12, 0.001, 1.0)
SKY_AMBER: RGBA = (1.0, 0.36, 0.004, 1.0)
SKY_GOLD: RGBA = (1.0, 0.72, 0.028, 1.0)
SKY_SOOT: RGBA = (0.004, 0.0035, 0.0035, 1.0)
PILOT_CORE: RGBA = (0.05, 0.55, 1.0, 1.0)
PILOT_BLUE: RGBA = (0.02, 0.18, 1.0, 1.0)
PILOT_AMBER: RGBA = (0.012, 0.10, 0.92, 1.0)
N2_CYAN_A: RGBA = (0.14, 0.78, 1.0, 1.0)
N2_CYAN_B: RGBA = (0.68, 0.96, 1.0, 1.0)
SEAL_ACCENT: RGBA = (0.08, 0.42, 0.28, 1.0)

def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots: return None
    return next((local_roots[k] for k in keys if local_roots.get(k) is not None), local_roots.get("hero") or next((v for v in local_roots.values() if v is not None), None))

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
    if scale is None: return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]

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

def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float, normal_in: Any = None) -> None:
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bp.inputs["Height"])
    if normal_in is not None: nt.links.new(normal_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

def shadow_bypass(nt: Any, shader_sock: Any, out: Any, tint: RGBA = (1.0, 1.0, 1.0, 1.0)) -> None:
    lp, tr_sh, mix_sh = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr_sh.inputs["Color"].default_value = tint
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(shader_sock, mix_sh.inputs[1]); nt.links.new(tr_sh.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

def domain_warped_noise(nt: Any, o_vec: Any, s1: float, amp: float, s2: float, detail: float = 8.0, rough: float = 0.65, dist: float = 1.40) -> Any:
    n1 = noise(nt, o_vec, s1, detail=4.5, rough=0.58, dist=0.72).outputs["Color"]
    shift = vmath(nt, "SCALE", vmath(nt, "SUBTRACT", n1, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return noise(nt, vmath(nt, "ADD", o_vec, s1=shift), s2, detail=detail, rough=rough, dist=dist).outputs["Fac"]

def _facing_core_mask(nt: Any, power: float = 2.10, single_sided: bool = True) -> Any:
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_ni = math_n(nt, "ABSOLUTE", vmath(nt, "DOT_PRODUCT", geom.outputs["Normal"], geom.outputs["Incoming"]), clamp=True)
    core = math_n(nt, "POWER", dot_ni, v1=float(power), clamp=True)
    if not single_sided: return core
    return math_n(nt, "MULTIPLY", core, math_n(nt, "SUBTRACT", v0=1.0, s1=geom.outputs["Backfacing"], clamp=True), clamp=True)

def _wire_alpha_emission(nt: Any, col_sock: Any, str_sock: Any, alpha_sock: Any, out: Any) -> None:
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col_sock, em.inputs["Color"]); nt.links.new(str_sock, em.inputs["Strength"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha_sock, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out)

def _build_n2_sphere_mist(pack_root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_FT_N2_Mist")
    o_vec = obj_vec(nt, pack_root, (7.5, 7.5, 7.5))
    swirl_a = domain_warped_noise(nt, o_vec, 1.8, 0.16, 3.8, detail=7.0, rough=0.62, dist=1.65)
    swirl_b = domain_warped_noise(nt, o_vec, 3.6, 0.08, 9.5, detail=5.5, rough=0.58, dist=1.10)
    mist = mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=swirl_a, b_sock=swirl_b)
    dens = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 1.45, single_sided=True), map_range(nt, mist, 0.30, 0.76, 0.08, 1.0, "SMOOTHSTEP"), clamp=True)
    deep_bg = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(deep_bg, ((("Base Color",), (0.006, 0.018, 0.036, 1.0)), (("Roughness",), 0.76), (("Metallic",), 0.0)))
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, mist, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP"), N2_CYAN_A, N2_CYAN_B), em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", dens, v1=2.6), em.inputs["Strength"])
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(deep_bg.outputs["BSDF"], add_sh.inputs[0]); nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, add_sh.outputs["Shader"], out); return mat

def _build_nitrogen_flow(pack_root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_FT_Nitrogen_Flow")
    o_vec, s_vec = obj_vec(nt, pack_root, (5.5, 5.5, 2.4)), obj_vec(nt, pack_root, (18.0, 18.0, 1.6))
    turb = domain_warped_noise(nt, o_vec, 3.8, 0.16, 9.5, detail=6.5, rough=0.60, dist=1.35)
    jet_raw = domain_warped_noise(nt, s_vec, 1.6, 0.06, 5.2, detail=5.5, rough=0.54, dist=0.55)
    streaks = math_n(nt, "POWER", map_range(nt, jet_raw, 0.32, 0.74, 0.0, 1.0, "SMOOTHSTEP"), v1=1.40, clamp=True)
    wisp = mix_n(nt, "FLOAT", 0.62, 0.5, 0.5, a_sock=turb, b_sock=streaks)
    uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
    v_fade = math_n(nt, "MULTIPLY", map_range(nt, sep_uv.outputs["Y"], 0.0, 0.20, 0.0, 1.0, "SMOOTHSTEP"),
                    map_range(nt, sep_uv.outputs["Y"], 0.56, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    edge_fade = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 2.05, single_sided=True), v_fade, clamp=True)
    alpha = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, wisp, 0.20, 0.74, 0.0, 0.72, "SMOOTHSTEP"), clamp=True)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "N2_Flow_Strength", 4.2
    col = mix_n(nt, "RGBA", map_range(nt, streaks, 0.12, 0.80, 0.0, 1.0, "SMOOTHSTEP"), N2_CYAN_A, N2_CYAN_B)
    _wire_alpha_emission(nt, col, math_n(nt, "MULTIPLY", val.outputs[0], map_range(nt, wisp, 0.18, 0.80, 0.78, 1.45)), alpha, out); return mat

def _build_zero_o2_seal(pack_root: Any) -> bpy.types.Material:
    mat, nt, bsdf, _ = new_mat("Mat_FT_Zero_O2_Seal", principled=True)
    n = noise(nt, obj_vec(nt, pack_root, (18.0, 18.0, 18.0)), 28.0, detail=5.0, rough=0.58).outputs["Fac"]
    set_bsdf(bsdf, ((("Base Color",), (0.018, 0.020, 0.020, 1.0)), (("Metallic",), 0.06), (("Roughness",), 0.44),
                    (("Coat Weight", "Clearcoat"), 0.18), (("Coat Roughness", "Clearcoat Roughness"), 0.26),
                    (("Emission Color", "Emission"), SEAL_ACCENT), (("Sheen Weight",), 0.0)))
    lw, val = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeValue")
    lw.inputs["Blend"].default_value, val.name, val.outputs[0].default_value = 0.35, "Seal_Glow", 0.0
    nt.links.new(math_n(nt, "MULTIPLY", val.outputs[0], map_range(nt, lw.outputs["Facing"], 0.0, 1.0, 0.25, 0.80)), bsdf.inputs["Emission Strength"])
    add_bump(nt, n, bsdf, 0.06, 0.00020); return mat


def _build_pilot_flame(vfx_root: Any, halo: bool = False) -> bpy.types.Material:
    """Razor-sharp dual-layer Bunsen pilot: electric cyan-blue core (Em 26) + cobalt outer cone (Em 20)."""
    mat, nt, out = new_mat("Mat_FT_Pilot_Halo" if halo else "Mat_FT_Flare_Ring")
    turb = domain_warped_noise(nt, obj_vec(nt, vfx_root, (18.0, 18.0, 18.0)), 6.0, 0.04, 16.0, detail=5.0, rough=0.52, dist=0.80)
    uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
    u_len = sep_uv.outputs["Y"]
    tip_fade = math_n(nt, "MULTIPLY", map_range(nt, u_len, 0.0, 0.06, 0.0, 1.0, "SMOOTHSTEP"),
                      map_range(nt, u_len, 0.68 if halo else 0.72, 0.98, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    f_core = map_range(nt, _facing_core_mask(nt, 1.70 if halo else 1.35, single_sided=True), 0.04, 0.42, 0.0, 1.0, "SMOOTHSTEP")
    core = math_n(nt, "MULTIPLY", f_core, tip_fade, clamp=True)
    val = nt.nodes.new("ShaderNodeValue")
    val.name, val.outputs[0].default_value = ("Pilot_Halo_Strength", 20.0) if halo else ("Flare_Strength", 26.0)
    col = mix_n(nt, "RGBA", map_range(nt, u_len, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), PILOT_BLUE, PILOT_AMBER) if halo else mix_n(nt, "RGBA", map_range(nt, u_len, 0.35, 0.88, 0.0, 1.0, "SMOOTHSTEP"), PILOT_CORE, PILOT_BLUE)
    em_s = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, u_len, 0.0, 0.94, 1.05, 0.72), val.outputs[0]), map_range(nt, turb, 0.20, 0.80, 0.90, 1.08))
    alpha = math_n(nt, "MULTIPLY", core, map_range(nt, turb, 0.14, 0.74, 0.42 if halo else 0.78, 0.74 if halo else 0.98, "SMOOTHSTEP"), clamp=True)
    _wire_alpha_emission(nt, col, em_s, alpha, out); return mat


def _build_splash_gel(wall_root: Any) -> bpy.types.Material:
    """Pure neutral pitch-black glossy charred petroleum tar film (`Base 0.005`, `Rough 0.08..0.14`, `Coat 1.0`, ZERO ketchup-red or shadow!)."""
    mat, nt, bsdf, out = new_mat("Mat_FT_Splash_Gel", principled=True)
    o_vec = obj_vec(nt, wall_root, (3.6, 3.6, 3.2))
    ripple = noise(nt, o_vec, 7.5, detail=6.5, rough=0.60, dist=0.60).outputs["Fac"]
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature, vor.inputs["Scale"].default_value = "F1", 28.0
    nt.links.new(o_vec, vor.inputs["Vector"])
    tar_h = mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=ripple, b_sock=map_range(nt, vor.outputs["Distance"], 0.08, 0.52, 0.0, 1.0, "SMOOTHSTEP"))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, tar_h, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"),
                       (0.0038, 0.0038, 0.0038, 1.0), (0.0065, 0.0065, 0.0065, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, tar_h, 0.18, 0.82, 0.08, 0.14), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.48), (("Transmission Weight", "Transmission"), 0.0), (("Subsurface Weight",), 0.0),
        (("Specular IOR Level", "Specular"), 0.85), (("Specular Tint",), (1.0, 1.0, 1.0, 1.0)),
        (("Coat Weight", "Clearcoat"), 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.06), (("Coat IOR",), 1.48),
        (("Coat Tint",), (1.0, 1.0, 1.0, 1.0)), (("Emission Strength",), 0.0), (("Sheen Weight",), 0.0),
    ))
    add_bump(nt, tar_h, bsdf, 0.30, 0.0014)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(1.0, 1.0, 1.0, 1.0)); return mat


def _build_burning_liquid_core(vfx_root: Any, muzzle_tar: bool = False) -> bpy.types.Material:
    """Pressurized opaque pitch-black crude-tar jet (`muzzle_tar=True` clamps bright daylight sky reflection in f=1170)."""
    mat, nt, bsdf, out = new_mat("Mat_FT_Muzzle_Tar_Jet" if muzzle_tar else "Mat_FT_Burning_Liquid_Core", principled=True)
    o_vec = obj_vec(nt, vfx_root, (1.6, 8.8, 8.8) if muzzle_tar else (1.8, 4.6, 4.6))
    swirl = domain_warped_noise(nt, o_vec, 4.5, 0.18, 11.5, detail=6.5, rough=0.60, dist=1.35)
    h_sock = mix_n(nt, "FLOAT", 0.35, 0.5, 0.5, a_sock=swirl, b_sock=noise(nt, obj_vec(nt, vfx_root, (4.8, 18.0, 18.0)), 14.0, detail=5.0, rough=0.58).outputs["Fac"]) if muzzle_tar else swirl
    c_lo, c_hi = ((0.0012, 0.0010, 0.0009, 1.0), (0.0026, 0.0022, 0.0018, 1.0)) if muzzle_tar else ((0.0045, 0.0045, 0.0045, 1.0), (0.0078, 0.0078, 0.0078, 1.0))
    nt.links.new(mix_n(nt, "RGBA", map_range(nt, h_sock, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), c_lo, c_hi), bsdf.inputs["Base Color"])
    nt.links.new(map_range(nt, h_sock, 0.20, 0.80, 0.300 if muzzle_tar else 0.070, 0.440 if muzzle_tar else 0.120), bsdf.inputs["Roughness"])
    set_bsdf(bsdf, (
        (("Metallic",), 0.0), (("IOR",), 1.38 if muzzle_tar else 1.48), (("Transmission Weight", "Transmission"), 0.0), (("Subsurface Weight",), 0.0),
        (("Specular IOR Level", "Specular"), 0.09 if muzzle_tar else 0.85), (("Specular Tint",), (0.55, 0.52, 0.50, 1.0) if muzzle_tar else (1.0, 1.0, 1.0, 1.0)),
        (("Coat Weight", "Clearcoat"), 0.0 if muzzle_tar else 1.0), (("Coat Roughness", "Clearcoat Roughness"), 0.24 if muzzle_tar else 0.05),
        (("Coat IOR",), 1.38 if muzzle_tar else 1.48), (("Coat Tint",), (0.75, 0.72, 0.70, 1.0) if muzzle_tar else (1.0, 1.0, 1.0, 1.0)),
        (("Emission Strength",), 0.0), (("Sheen Weight",), 0.0),
    ))
    add_bump(nt, h_sock, bsdf, 0.68 if muzzle_tar else 0.26, 0.0060 if muzzle_tar else 0.0022)
    shadow_bypass(nt, bsdf.outputs["BSDF"], out, tint=(1.0, 1.0, 1.0, 1.0)); return mat


def _build_agx_fire_shader(
    name: str, root: Any, scale: VEC3, s1: float, amp: float, s2: float,
    max_em: float, fresnel_pow: float, val_name: str, soot_cut: float = 0.44, soot_wt: float = 0.38,
    tip_erode: bool = False, root_fade: bool = False, wall_fade: bool = False, alpha_cap: float = 0.86,
    core_gold: bool = False, sky_dense: bool = False,
) -> bpy.types.Material:
    """AgX-Punchy golden/amber/crimson fire (`sky_dense=True` adds dark charcoal soot contrast + golden core over bright sky)."""
    mat, nt, out = new_mat(name)
    raw_vec, o_vec = obj_vec(nt, root), obj_vec(nt, root, scale)
    turb = domain_warped_noise(nt, o_vec, s1, amp, s2, detail=10.0, rough=0.68, dist=2.15)
    fine = noise(nt, o_vec, s2 * 2.15, detail=10.0, rough=0.68, dist=1.85).outputs["Fac"]
    t_mix = mix_n(nt, "FLOAT", 0.34, 0.5, 0.5, a_sock=turb, b_sock=fine)
    t_use, tip_ramp = t_mix, None
    edge_fade = _facing_core_mask(nt, max(2.15, fresnel_pow), single_sided=True)
    if wall_fade:
        sep_w = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(raw_vec, sep_w.inputs["Vector"])
        edge_fade = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, math_n(nt, "MULTIPLY", sep_w.outputs["X"], v1=-1.0), 0.006, 0.052, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    if tip_erode or root_fade:
        uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
        if root_fade:
            jit_x = math_n(nt, "ADD", sep_uv.outputs["X"], math_n(nt, "MULTIPLY", math_n(nt, "SUBTRACT", t_mix, v1=0.5), v1=0.34))
            edge_fade = math_n(nt, "MULTIPLY", edge_fade, map_range(nt, jit_x, 0.0, 0.24, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
        if tip_erode:
            tip_ramp = map_range(nt, sep_uv.outputs["Y"], 0.22, 0.92, 0.0, 1.0, "SMOOTHSTEP")
            t_use = math_n(nt, "SUBTRACT", t_mix, math_n(nt, "MULTIPLY", tip_ramp, v1=0.46), clamp=True)
            uv_bounds = math_n(nt, "MULTIPLY", map_range(nt, sep_uv.outputs["Y"], 0.0, 0.10, 0.0, 1.0, "SMOOTHSTEP"),
                               map_range(nt, sep_uv.outputs["Y"], 0.54, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
            edge_fade = math_n(nt, "MULTIPLY", edge_fade, uv_bounds, clamp=True)
    c_crim, c_amb, c_gld = (SKY_CRIMSON, SKY_AMBER, SKY_GOLD) if sky_dense else (CRIMSON_EMBER, MOLTEN_AMBER, GOLDEN_CORE)
    c_mid = mix_n(nt, "RGBA", map_range(nt, t_use, 0.42 if sky_dense else 0.36, 0.60 if sky_dense else 0.58, 0.0, 1.0, "SMOOTHSTEP"), c_crim, c_amb)
    g0, g1 = ((0.56, 0.74) if core_gold else (0.60, 0.78)) if sky_dense else ((0.60, 0.82) if core_gold else (0.66, 0.88))
    c_hot = mix_n(nt, "RGBA", map_range(nt, t_use, g0, g1, 0.0, 1.0, "SMOOTHSTEP"), c_amb, c_gld, a_sock=c_mid)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, (min(12.5, float(max_em)) if (sky_dense and core_gold) else (min(6.4, float(max_em)) if sky_dense else min(10.8, float(max_em))))
    em_prof = map_range(nt, t_use, 0.42, 0.80, 0.16, 1.00, "SMOOTHSTEP") if sky_dense else map_range(nt, t_use, 0.34, 0.84, 0.24, 1.00, "SMOOTHSTEP")
    em_str = math_n(nt, "MULTIPLY", em_prof, val.outputs[0])
    f_lo, f_hi = (0.36, 0.74) if sky_dense else (0.32, 0.78)
    fire_a = map_range(nt, t_use, f_lo, f_hi, 0.0, min(0.84, alpha_cap) if sky_dense else alpha_cap, "SMOOTHSTEP")
    if soot_wt <= 0.0:
        _wire_alpha_emission(nt, c_hot, em_str, math_n(nt, "MULTIPLY", edge_fade, fire_a, clamp=True), out); return mat
    s_cut = max(0.50, soot_cut) if sky_dense else soot_cut
    cool_soot = map_range(nt, t_use, s_cut - 0.10, s_cut + 0.06, 1.0, 0.0, "SMOOTHSTEP")
    soot_fac = math_n(nt, "MULTIPLY", cool_soot, v1=(min(0.95, float(soot_wt) * 1.25) if sky_dense else float(soot_wt)), clamp=True)
    if tip_ramp is not None:
        soot_fac = math_n(nt, "MAXIMUM", soot_fac, math_n(nt, "MULTIPLY", tip_ramp, v1=0.88 if sky_dense else 0.62, clamp=True), clamp=True)
    em, soot_bsdf = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(c_hot, em.inputs["Color"]); nt.links.new(em_str, em.inputs["Strength"])
    set_bsdf(soot_bsdf, ((("Base Color",), SKY_SOOT if sky_dense else SOOT_CHARCOAL), (("Roughness",), 0.98 if sky_dense else 0.96), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.005 if sky_dense else 0.02), (("Sheen Weight",), 0.0)))
    mx_fire = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(soot_fac, mx_fire.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx_fire.inputs[1]); nt.links.new(soot_bsdf.outputs["BSDF"], mx_fire.inputs[2])
    soot_a = math_n(nt, "MULTIPLY", soot_fac, map_range(nt, t_mix, 0.24 if sky_dense else 0.30, 0.56 if sky_dense else 0.72, 0.0, 0.82 if sky_dense else 0.56, "SMOOTHSTEP"), clamp=True)
    sil_alpha = math_n(nt, "MULTIPLY", edge_fade, math_n(nt, "MAXIMUM", fire_a, soot_a, clamp=True), clamp=True)
    tr, mx_out = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(sil_alpha, mx_out.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx_out.inputs[1]); nt.links.new(mx_fire.outputs["Shader"], mx_out.inputs[2])
    shadow_bypass(nt, mx_out.outputs["Shader"], out); return mat

def _build_spark_amber(vfx_root: Any) -> bpy.types.Material:
    mat, nt, out = new_mat("Mat_FT_Spark_Amber")
    n = noise(nt, obj_vec(nt, vfx_root), 32.0, detail=3.5, rough=0.50).outputs["Fac"]
    col = mix_n(nt, "RGBA", map_range(nt, n, 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.36, 0.005, 1.0), (1.0, 0.58, 0.014, 1.0))
    _wire_alpha_emission(nt, col, map_range(nt, n, 0.18, 0.82, 18.0, 26.0), _facing_core_mask(nt, 0.90, single_sided=False), out); return mat

def _build_soot_wisp(vfx_root: Any, plume: bool = False) -> bpy.types.Material:
    """Feathered dark hydrocarbon smoke (locked wall smoke untouched; `plume=True` gives rich oily charcoal-black wisps)."""
    mat, nt, out = new_mat("Mat_FT_Plume_Soot_Wisp" if plume else "Mat_FT_Soot_Wisp")
    wisp = domain_warped_noise(nt, obj_vec(nt, vfx_root, (1.4, 1.6, 0.95)), 3.8, 0.18, 11.0, detail=7.5 if plume else 7.0, rough=0.66, dist=1.55 if plume else 1.35)
    uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
    uv_fade = math_n(nt, "MULTIPLY", map_range(nt, sep_uv.outputs["Y"], 0.0, 0.14 if plume else 0.18, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep_uv.outputs["Y"], 0.52 if plume else 0.48, 0.95 if plume else 0.92, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    f_mask = map_range(nt, _facing_core_mask(nt, 1.35, single_sided=True), 0.04, 0.42, 0.0, 1.0, "SMOOTHSTEP") if plume else _facing_core_mask(nt, 1.85, single_sided=True)
    w_a = math_n(nt, "MULTIPLY", map_range(nt, wisp, 0.18, 0.36, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, wisp, 0.24, 0.68, 0.55, 0.78, "SMOOTHSTEP"), clamp=True) if plume else map_range(nt, wisp, 0.22, 0.70, 0.0, 0.74, "SMOOTHSTEP")
    alpha = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", f_mask, uv_fade, clamp=True), w_a, clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), (0.005, 0.005, 0.005, 1.0) if plume else (0.006, 0.006, 0.006, 1.0)), (("Roughness",), 0.97), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    tr, mix1 = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mix1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mix1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mix1.inputs[2])
    shadow_bypass(nt, mix1.outputs["Shader"], out); return mat

def _build_diegetic_glow(name: str, color: RGBA, strength: float, val_name: str, uv_fade: bool = False) -> bpy.types.Material:
    mat, nt, out = new_mat(name)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = val_name, float(strength)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = color; nt.links.new(val.outputs[0], em.inputs["Strength"])
    alpha = math_n(nt, "MULTIPLY", _facing_core_mask(nt, 1.35 if uv_fade else 0.75, single_sided=False), v1=0.86 if uv_fade else 0.92, clamp=True)
    if uv_fade:
        uv_tc, sep_uv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(uv_tc.outputs["UV"], sep_uv.inputs["Vector"])
        ends = math_n(nt, "MULTIPLY", map_range(nt, sep_uv.outputs["Y"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP"), map_range(nt, sep_uv.outputs["Y"], 0.84, 1.00, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
        alpha = math_n(nt, "MULTIPLY", alpha, ends, clamp=True)
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    shadow_bypass(nt, mx.outputs["Shader"], out); return mat

def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build all AgX-Punchy, single-sided feathered & shadow-bypassed VFX shaders for Episode #09."""
    pack_root = pick_root(local_roots, "backpack", "tank", "vfx", "hero")
    vfx_root, wall_root = pick_root(local_roots, "vfx", "wand", "hero"), pick_root(local_roots, "wall", "vfx", "env", "hero")
    return {
        "n2_sphere_mist": _build_n2_sphere_mist(pack_root), "nitrogen_flow": _build_nitrogen_flow(pack_root),
        "zero_o2_seal": _build_zero_o2_seal(pack_root), "flare_ring": _build_pilot_flame(vfx_root, halo=False),
        "pilot_halo": _build_pilot_flame(vfx_root, halo=True), "splash_gel": _build_splash_gel(wall_root),
        "burning_liquid_core": _build_burning_liquid_core(vfx_root, muzzle_tar=False),
        "muzzle_tar_jet": _build_burning_liquid_core(vfx_root, muzzle_tar=True),
        "burning_gel_core": _build_agx_fire_shader("Mat_FT_Burning_Gel_Core", vfx_root, (0.45, 2.5, 2.5), 3.2, 0.28, 7.2, 10.4, 2.25, "Gel_Core_Fire_Strength", soot_cut=0.44, soot_wt=0.18, root_fade=True, alpha_cap=0.86, core_gold=True),
        "burning_gel_rope": _build_agx_fire_shader("Mat_FT_Burning_Gel_Rope", vfx_root, (0.38, 2.2, 2.2), 2.8, 0.32, 6.6, 8.8, 2.35, "Gel_Rope_Fire_Strength", soot_cut=0.44, soot_wt=0.44, root_fade=True, alpha_cap=0.74),
        "burning_gel_veil": _build_agx_fire_shader("Mat_FT_Burning_Gel_Veil", vfx_root, (0.32, 1.9, 1.9), 2.4, 0.34, 5.8, 6.2, 2.55, "Gel_Veil_Fire_Strength", soot_cut=0.45, soot_wt=0.58, root_fade=True, alpha_cap=0.56),
        "muzzle_gel_core": _build_agx_fire_shader("Mat_FT_Muzzle_Gel_Core", vfx_root, (0.45, 2.5, 2.5), 3.2, 0.28, 7.2, 10.6, 2.25, "Muzzle_Core_Strength", soot_cut=0.44, soot_wt=0.34, root_fade=True, alpha_cap=0.96, core_gold=True, sky_dense=True),
        "muzzle_gel_rope": _build_agx_fire_shader("Mat_FT_Muzzle_Gel_Rope", vfx_root, (0.38, 2.2, 2.2), 2.8, 0.32, 6.6, 10.0, 2.35, "Muzzle_Rope_Strength", soot_cut=0.46, soot_wt=0.66, root_fade=True, alpha_cap=0.94, sky_dense=True),
        "muzzle_gel_veil": _build_agx_fire_shader("Mat_FT_Muzzle_Gel_Veil", vfx_root, (0.32, 1.9, 1.9), 2.4, 0.34, 5.8, 9.5, 2.55, "Muzzle_Veil_Strength", soot_cut=0.48, soot_wt=0.68, root_fade=True, alpha_cap=0.74, sky_dense=True),
        "muzzle_tongue_core": _build_agx_fire_shader("Mat_FT_Muzzle_Tongue_Core", vfx_root, (1.5, 1.5, 0.72), 3.2, 0.28, 7.2, 10.6, 2.25, "Muzzle_Tongue_Core_Str", soot_cut=0.44, soot_wt=0.38, tip_erode=True, alpha_cap=0.96, core_gold=True, sky_dense=True),
        "arc_tongue_fire": _build_agx_fire_shader("Mat_FT_Arc_Tongue_Fire", vfx_root, (1.5, 1.5, 0.72), 3.0, 0.30, 7.0, 9.8, 2.30, "Arc_Tongue_Strength", soot_cut=0.46, soot_wt=0.74, tip_erode=True, alpha_cap=0.94, sky_dense=True),
        "splash_fire_core": _build_agx_fire_shader("Mat_FT_Splash_Fire_Core", wall_root, (1.9, 1.9, 0.72), 3.2, 0.28, 7.4, 10.5, 2.25, "Splash_Core_Strength", soot_cut=0.44, soot_wt=0.16, tip_erode=True, wall_fade=True, alpha_cap=0.86, core_gold=True),
        "splash_fire": _build_agx_fire_shader("Mat_FT_Splash_Fire", wall_root, (1.8, 1.8, 0.62), 2.8, 0.32, 6.8, 8.6, 2.35, "Splash_Fire_Strength", soot_cut=0.44, soot_wt=0.44, tip_erode=True, wall_fade=True, alpha_cap=0.78),
        "spark_amber": _build_spark_amber(vfx_root), "soot_wisp": _build_soot_wisp(vfx_root, plume=False),
        "plume_soot_wisp": _build_soot_wisp(vfx_root, plume=True),
        "diegetic_amber": _build_diegetic_glow("Mat_FT_Diegetic_Amber", (1.0, 0.50, 0.02, 1.0), 6.2, "Diegetic_Amber_Strength"),
        "intake_stream": _build_diegetic_glow("Mat_FT_Intake_Stream", (1.0, 0.52, 0.025, 1.0), 5.4, "Intake_Stream_Strength", uv_fade=True),
        "diegetic_cyan": _build_diegetic_glow("Mat_FT_Diegetic_Cyan", (0.20, 0.88, 1.0, 1.0), 5.6, "Diegetic_Cyan_Strength"),
    }
