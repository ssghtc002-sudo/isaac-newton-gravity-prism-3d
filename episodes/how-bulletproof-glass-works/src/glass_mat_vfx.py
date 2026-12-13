"""glass_mat_vfx.py — Blender 5.3 AgX Ballistics VFX Shaders: Frosted Cone/Dust, Feathered Muzzle Blast & Curling Smoke (<= 350 lines)."""
from __future__ import annotations

from typing import Any, Sequence

import bpy  # type: ignore[import-not-found]


def pick_root(local_roots: dict[str, Any] | None, *keys: str) -> Any:
    if not local_roots:
        return None
    for k in keys:
        if local_roots.get(k) is not None:
            return local_roots[k]
    return next((v for v in local_roots.values() if v is not None), None)


def new_mat(name: str, principled: bool = False) -> tuple[Any, ...]:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if principled:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat, nt, bsdf, out
    return mat, nt, out


def set_bsdf(bsdf: Any, specs: Sequence[tuple[Sequence[str], Any]]) -> None:
    for names, val in specs:
        for nm in names:
            if nm in bsdf.inputs:
                bsdf.inputs[nm].default_value = val
                break


def set_dark_tint_defaults(
    bsdf: Any, spec_tint: tuple[float, float, float, float] = (0.16, 0.18, 0.22, 1.0),
    sheen_tint: tuple[float, float, float, float] = (0.04, 0.045, 0.055, 1.0),
) -> None:
    set_bsdf(bsdf, ((("Specular Tint",), spec_tint), (("Sheen Weight", "Sheen"), 0.0), (("Sheen Tint",), sheen_tint)))


def bind_input(nt: Any, sock: Any, src: Any) -> None:
    if isinstance(src, (int, float)):
        sock.default_value = float(src)
    elif isinstance(src, tuple):
        sock.default_value = src
    elif src is not None:
        nt.links.new(src, sock)


def math_n(nt: Any, op: str, a: Any = None, b: Any = None, clamp: bool = False) -> Any:
    n = nt.nodes.new("ShaderNodeMath")
    n.operation, n.use_clamp = op, clamp
    bind_input(nt, n.inputs[0], a)
    bind_input(nt, n.inputs[1], b)
    return n.outputs["Value"]


def mix_n(nt: Any, data_type: str, fac: Any, a: Any, b: Any, blend_type: str = "MIX") -> Any:
    """Blender 5.3 safe `ShaderNodeMix` (`[2],[3]->[0]` FLOAT, `[6],[7]->[2]` RGBA)."""
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type, m.blend_type, m.clamp_factor = data_type, blend_type, True
    bind_input(nt, m.inputs[0], fac)
    idx_a, idx_b, idx_o = (6, 7, 2) if data_type == "RGBA" else ((4, 5, 1) if data_type == "VECTOR" else (2, 3, 0))
    bind_input(nt, m.inputs[idx_a], a)
    bind_input(nt, m.inputs[idx_b], b)
    return m.outputs[idx_o]


def map_range(nt: Any, val: Any, f0: Any, f1: Any, t0: float = 0.0, t1: float = 1.0, interp: str = "SMOOTHSTEP") -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type, mr.clamp = interp, True
    bind_input(nt, mr.inputs["Value"], val)
    bind_input(nt, mr.inputs["From Min"], f0)
    bind_input(nt, mr.inputs["From Max"], f1)
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(t0), float(t1)
    return mr.outputs["Result"]


def obj_vec(nt: Any, root_obj: Any = None, scale: tuple[float, float, float] | None = None) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if root_obj is not None:
        tc.object = root_obj
    out = tc.outputs["Object"]
    if scale is None:
        return out
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(out, mp.inputs["Vector"])
    return mp.outputs["Vector"]


def noise_n(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.58, dist: float = 0.0) -> Any:
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = float(scale), float(detail)
    n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = float(rough), float(dist)
    nt.links.new(vec, n.inputs["Vector"])
    return n


def domain_warped_noise(
    nt: Any, vec: Any, warp_scale: float = 14.0, warp_amp: float = 0.06,
    main_scale: float = 36.0, detail: float = 7.0, rough: float = 0.65, dist: float = 0.85,
) -> Any:
    """2-stage organic domain-warped 3D Noise (ZERO geometric Voronoi tile webs)."""
    n_warp = noise_n(nt, vec, warp_scale, detail=4.0, rough=0.55)
    v_sub, v_scl, v_add = (nt.nodes.new("ShaderNodeVectorMath") for _ in range(3))
    v_sub.operation, v_scl.operation, v_add.operation = "SUBTRACT", "SCALE", "ADD"
    v_sub.inputs[1].default_value, v_scl.inputs["Scale"].default_value = (0.5, 0.5, 0.5), float(warp_amp)
    nt.links.new(n_warp.outputs["Color"], v_sub.inputs[0])
    nt.links.new(v_sub.outputs["Vector"], v_scl.inputs[0])
    nt.links.new(vec, v_add.inputs[0])
    nt.links.new(v_scl.outputs["Vector"], v_add.inputs[1])
    return noise_n(nt, v_add.outputs["Vector"], main_scale, detail=detail, rough=rough, dist=dist).outputs["Fac"]


def add_bump(nt: Any, height_sock: Any, bsdf: Any, strength: float, distance: float) -> Any:
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = float(strength), float(distance)
    nt.links.new(height_sock, bmp.inputs["Height"])
    n_inp = bsdf.inputs["Normal"]
    if n_inp.is_linked:
        prev_n = n_inp.links[0].from_socket
        nt.links.remove(n_inp.links[0])
        nt.links.new(prev_n, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], n_inp)
    return bmp


def shadow_bypass(nt: Any, surface_sock: Any, out_node: Any) -> Any:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"])
    nt.links.new(surface_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out_node.inputs["Surface"])
    return mx


def _link_mix(nt: Any, fac: Any, s1: Any, s2: Any) -> Any:
    mx = nt.nodes.new("ShaderNodeMixShader")
    bind_input(nt, mx.inputs["Fac"], fac)
    nt.links.new(s1, mx.inputs[1])
    nt.links.new(s2, mx.inputs[2])
    return mx.outputs["Shader"]


def _feathered_dot_ni(nt: Any, power: float) -> Any:
    """True view-normal grazing feathering `abs(dot(N, I))^power * (1 - Backfacing)` -> 0.0 cleanly at every rim."""
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    dot_v = nt.nodes.new("ShaderNodeVectorMath")
    dot_v.operation = "DOT_PRODUCT"
    nt.links.new(geom.outputs["Normal"], dot_v.inputs[0])
    nt.links.new(geom.outputs["Incoming"], dot_v.inputs[1])
    front = math_n(nt, "SUBTRACT", 1.0, geom.outputs["Backfacing"], True)
    return math_n(nt, "MULTIPLY", math_n(nt, "POWER", math_n(nt, "ABSOLUTE", dot_v.outputs["Value"], clamp=True), float(power), True), front, True)


def _build_stress_cone(cone_root: Any) -> bpy.types.Material:
    """Delicate translucent icy-cyan Hertzian refractive shimmer (NEVER an opaque white haze wall)."""
    mat, nt, out = new_mat("Mat_BG_Stress_Cone")
    v_int = nt.nodes.new("ShaderNodeValue")
    v_int.name = v_int.label = "StressIntensity"
    v_int.outputs[0].default_value = 0.0

    vec = obj_vec(nt, cone_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])
    r_rad = math_n(nt, "SQRT", math_n(nt, "ADD", math_n(nt, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"]), math_n(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])))
    theta = math_n(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["Y"])

    env = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", map_range(nt, sep.outputs["X"], 0.018, 0.045, 0.0, 1.0), map_range(nt, sep.outputs["X"], 0.125, 0.162, 1.0, 0.0), True), map_range(nt, r_rad, 0.115, 0.180, 1.0, 0.0), True)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_n(nt, "MULTIPLY", sep.outputs["X"], 1.8), comb.inputs["X"])
    nt.links.new(math_n(nt, "MULTIPLY", theta, 6.4), comb.inputs["Y"])
    nt.links.new(math_n(nt, "MULTIPLY", r_rad, 3.2), comb.inputs["Z"])
    streaks = math_n(nt, "POWER", map_range(nt, domain_warped_noise(nt, comb.outputs["Vector"], 2.6, 0.18, 7.5, detail=6.0, rough=0.68, dist=0.60), 0.42, 0.82, 0.0, 1.0), 1.65, True)
    pat = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", streaks, env, True), _feathered_dot_ni(nt, 1.6), True)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.34, 0.90, 0.98, 1.0)
    nt.links.new(math_n(nt, "MULTIPLY", pat, v_int.outputs[0], True), em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.99, 0.998, 1.0, 1.0)
    vis = map_range(nt, v_int.outputs[0], 0.0, 0.35, 0.0, 0.14)
    shadow_bypass(nt, _link_mix(nt, math_n(nt, "MULTIPLY", map_range(nt, pat, 0.06, 0.50, 0.0, 1.0), vis, True), tr.outputs["BSDF"], em.outputs["Emission"]), out)
    return mat


def _build_shard_sparkle() -> bpy.types.Material:
    """Faceted crystalline emerald-white glass shards w/ crisp optical refraction."""
    mat, nt, out = new_mat("Mat_BG_Shard_Sparkle", principled=False)
    geom, lp, fr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.54
    bevel = map_range(nt, geom.outputs["Pointiness"], 0.506, 0.558, 0.0, 1.0, "SMOOTHSTEP")
    tr, gl, gs = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfGlass"), nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs["Color"].default_value = (0.86, 0.98, 0.96, 1.0)
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.88, 0.99, 0.96, 1.0), 0.025, 1.54
    gs.inputs["Roughness"].default_value = 0.020
    nt.links.new(mix_n(nt, "RGBA", bevel, (0.90, 0.99, 0.98, 1.0), (1.00, 1.00, 1.00, 1.0)), gs.inputs["Color"])
    opt = _link_mix(nt, math_n(nt, "MULTIPLY", math_n(nt, "LESS_THAN", lp.outputs["Transmission Depth"], 2.5), 0.35, True), gs.outputs["BSDF"], gl.outputs["BSDF"])
    front = _link_mix(nt, map_range(nt, math_n(nt, "MAXIMUM", fr.outputs["Fac"], math_n(nt, "MULTIPLY", bevel, 0.65, True), True), 0.0, 1.0, 0.36, 0.92, "LINEAR"), tr.outputs["BSDF"], opt)
    side = _link_mix(nt, math_n(nt, "MULTIPLY", geom.outputs["Backfacing"], 0.78, True), front, tr.outputs["BSDF"])
    shadow_bypass(nt, side, out)
    return mat


def _build_impact_flash() -> bpy.types.Material:
    """AgX fiery molten amber-gold arcing powder embers & impact sparks (`spark_u` cooled tips)."""
    mat, nt, out = new_mat("Mat_BG_Impact_Flash")
    v_str = nt.nodes.new("ShaderNodeValue")
    v_str.name = v_str.label = "FlashStrength"
    v_str.outputs[0].default_value = 9.0

    attr_su = nt.nodes.new("ShaderNodeAttribute")
    attr_su.attribute_name = "spark_u"
    tip_cool = math_n(nt, "SUBTRACT", 1.0, math_n(nt, "POWER", attr_su.outputs["Fac"], 1.15, True), True)
    turb = domain_warped_noise(nt, obj_vec(nt, None), 24.0, 0.04, 72.0, detail=6.0, rough=0.68, dist=1.35)
    heat = math_n(nt, "MULTIPLY", map_range(nt, turb, 0.12, 0.88, 0.50, 1.0), math_n(nt, "ADD", 0.22, math_n(nt, "MULTIPLY", tip_cool, 0.78, True), True), True)

    c_mid = mix_n(nt, "RGBA", map_range(nt, heat, 0.16, 0.62, 0.0, 1.0), (1.0, 0.26, 0.005, 1.0), (1.0, 0.46, 0.012, 1.0))
    c_hot = mix_n(nt, "RGBA", map_range(nt, heat, 0.62, 0.95, 0.0, 1.0), c_mid, (1.0, 0.70, 0.036, 1.0))
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(c_hot, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", v_str.outputs[0], map_range(nt, heat, 0.12, 0.95, 0.35, 1.35)), em.inputs["Strength"])
    fac = math_n(nt, "MULTIPLY", map_range(nt, heat, 0.12, 0.52, 0.0, 0.95), map_range(nt, attr_su.outputs["Fac"], 0.65, 1.0, 1.0, 0.16), True)
    shadow_bypass(nt, _link_mix(nt, fac, tr.outputs["BSDF"], em.outputs["Emission"]), out)
    return mat


def _build_feathered_fire_mat(
    name: str, val_name: str, pistol_root: Any, feather_pow: float, alpha_max: float, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Organic feathered AgX molten amber-gold plasma / hot gas bloom (LOCKED 10/10 at f=24)."""
    mat, nt, out = new_mat(name)
    v_int = nt.nodes.new("ShaderNodeValue")
    v_int.name = v_int.label = val_name
    v_int.outputs[0].default_value = 0.0

    turb = domain_warped_noise(nt, obj_vec(nt, pistol_root), 22.0, 0.065, 68.0, detail=7.0, rough=0.72, dist=1.55)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.44
    feather = math_n(nt, "POWER", math_n(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), feather_pow, True)
    heat = math_n(nt, "MULTIPLY", feather, map_range(nt, turb, 0.18, 0.84, 0.14, 1.0), True)

    c_deep = mix_n(nt, "RGBA", map_range(nt, heat, 0.06, 0.48, 0.0, 1.0), (1.0, 0.24, 0.004, 1.0), (1.0, 0.38, 0.009, 1.0))
    c_core = mix_n(nt, "RGBA", map_range(nt, heat, 0.48, 0.90, 0.0, 1.0), c_deep, (1.0, 0.68, 0.034, 1.0))
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(c_core, em.inputs["Color"])
    nt.links.new(math_n(nt, "MULTIPLY", v_int.outputs[0], map_range(nt, heat, 0.08, 0.90, 0.35, 1.25)), em.inputs["Strength"])
    fac = math_n(nt, "MULTIPLY", map_range(nt, heat, 0.10, 0.62, 0.0, alpha_max), map_range(nt, v_int.outputs[0], 0.0, 1.2, 0.0, 1.0), True)
    shadow_bypass(nt, _link_mix(nt, fac, tr.outputs["BSDF"], em.outputs["Emission"]), out)
    for fi, val in keys:
        v_int.outputs[0].default_value = float(val)
        v_int.outputs[0].keyframe_insert("default_value", frame=fi)
    return mat


def _build_feathered_cloud_mat(
    name: str, val_name: str, root: Any, attr_name: str, pow_ni: float, alpha_cap: float,
    color_rgba: tuple[float, float, float, float], rough: float, keys: tuple[tuple[int, float], ...],
) -> bpy.types.Material:
    """Shared feathered translucent cloud shader: `abs(dot(N,I))^pow * domain_warped_3D_noise * attr <= alpha_cap` + shadow_bypass."""
    mat, nt, out = new_mat(name)
    v_op = nt.nodes.new("ShaderNodeValue")
    v_op.name = v_op.label = val_name
    v_op.outputs[0].default_value = 0.0
    wisp = domain_warped_noise(nt, obj_vec(nt, root), 18.0, 0.055, 44.0, detail=7.0, rough=0.70, dist=1.35)
    soft = _feathered_dot_ni(nt, pow_ni)
    attr_f = nt.nodes.new("ShaderNodeAttribute")
    attr_f.attribute_name = attr_name
    raw_a = math_n(nt, "MULTIPLY", math_n(nt, "MULTIPLY", soft, map_range(nt, wisp, 0.34, 0.84, 0.0, alpha_cap), True), attr_f.outputs["Fac"], True)
    alpha = math_n(nt, "MULTIPLY", raw_a, v_op.outputs[0], True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, ((("Base Color",), color_rgba), (("Roughness",), rough), (("Specular IOR Level",), 0.08), (("Emission Strength",), 0.0)))
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    shadow_bypass(nt, _link_mix(nt, alpha, tr.outputs["BSDF"], bsdf.outputs["BSDF"]), out)
    for fi, val in keys:
        v_op.outputs[0].default_value = float(val)
        v_op.outputs[0].keyframe_insert("default_value", frame=fi)
    return mat


def _build_glass_dust() -> bpy.types.Material:
    """Translucent frosted crystalline glass micro-flecks (ZERO opaque white emission blowout; shadow-bypassed)."""
    mat, nt, out = new_mat("Mat_BG_Glass_Dust")
    sparkle = noise_n(nt, obj_vec(nt, None), 240.0, detail=5.0, rough=0.58).outputs["Fac"]
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.52
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.92, 0.98, 0.99, 1.0)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, gl.inputs["IOR"].default_value = (0.84, 0.95, 0.97, 1.0), 0.18, 1.52
    em, add_sh = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeAddShader")
    em.inputs["Color"].default_value = (0.68, 0.94, 0.98, 1.0)
    nt.links.new(map_range(nt, sparkle, 0.52, 0.94, 0.0, 0.12), em.inputs["Strength"])
    nt.links.new(gl.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    shadow_bypass(nt, _link_mix(nt, map_range(nt, fr.outputs["Fac"], 0.0, 1.0, 0.24, 0.58, "LINEAR"), tr.outputs["BSDF"], add_sh.outputs["Shader"]), out)
    return mat


def animate_stress_cone_shader(mat: bpy.types.Material) -> None:
    import glass_contract as C  # noqa: PLC0415

    nt = getattr(mat, "node_tree", None)
    v_int = nt.nodes.get("StressIntensity") if nt is not None else None
    if v_int is None:
        return
    for fi, inten in (
        (1, 0.0), (C.EV["outer_shatter"], 0.0), (300, 0.16), (C.EV["mushroom_peak"], 0.22),
        (C.EV["crack_start"], 0.28), (620, 0.30), (C.EV["cone_peak"], 0.22), (C.EV["pvb_engage"], 0.10), (960, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        v_int.outputs[0].default_value = float(inten)
        v_int.outputs[0].keyframe_insert("default_value", frame=fi)


def build_vfx_materials(local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    cone_root = pick_root(local_roots, "cone", "hero", "glass", "stage1")
    pistol_root = pick_root(local_roots, "pistol", "hero", "stage1")
    hero_root = pick_root(local_roots, "hero", "glass", "stage1")
    stress_mat = _build_stress_cone(cone_root)
    animate_stress_cone_shader(stress_mat)
    flash_keys = ((1, 0.0), (17, 0.0), (19, 8.2), (22, 10.6), (24, 12.2), (26, 7.6), (29, 0.0), (1560, 0.0))
    bloom_keys = ((1, 0.0), (17, 0.0), (19, 3.8), (22, 5.2), (24, 6.0), (26, 4.2), (31, 0.0), (1560, 0.0))
    smoke_keys = ((1, 0.0), (25, 0.0), (30, 0.78), (36, 0.92), (46, 0.54), (64, 0.0), (1560, 0.0))
    dust_keys = ((1, 0.0), (65, 0.0), (68, 0.85), (72, 0.95), (78, 0.58), (88, 0.0), (1560, 0.0))
    return {
        "stress_cone": stress_mat, "shard_sparkle": _build_shard_sparkle(),
        "impact_flash": _build_impact_flash(), "glass_dust": _build_glass_dust(),
        "impact_dust_cloud": _build_feathered_cloud_mat("Mat_BG_Impact_Dust_Cloud", "DustCloudOp", hero_root, "cloud_fade", 2.2, 0.34, (0.86, 0.94, 0.96, 1.0), 0.76, dust_keys),
        "muzzle_flash": _build_feathered_fire_mat("Mat_BG_Muzzle_Flash", "MuzzleFlashStrength", pistol_root, 1.85, 0.88, flash_keys),
        "muzzle_bloom": _build_feathered_fire_mat("Mat_BG_Muzzle_Bloom", "MuzzleBloomStrength", pistol_root, 2.35, 0.56, bloom_keys),
        "muzzle_smoke": _build_feathered_cloud_mat("Mat_BG_Muzzle_Smoke", "SmokeOpacity", pistol_root, "smoke_fade", 2.4, 0.32, (0.62, 0.65, 0.68, 1.0), 0.90, smoke_keys),
    }
