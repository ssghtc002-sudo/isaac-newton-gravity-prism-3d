"""p30_shaders_optics.py — Crystal Borosilicate, Clear Water, Creamy Oobleck & Localized 3D Shear-Jam Shaders (<= 295L)."""
from __future__ import annotations

from typing import Any, Sequence

import bpy  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]


def _optic_shadow_diffuse_bypass(
    nt: Any, out: Any, surf_sock: Any, tint_rgb: Sequence[float], max_trans_depth: int = 6,
) -> None:
    """Bypass Shadow, Diffuse & deep-TIR rays to Transparent BSDF so stacked glass/water NEVER turns milky white!"""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*map(float, tint_rgb[:3]), 1.0)
    f_sd = W4SH._math(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"], clamp=True)
    if max_trans_depth > 0:
        f_sd = W4SH._math(nt, "MAXIMUM", f_sd, W4SH._math(nt, "GREATER_THAN", lp.outputs["Transmission Depth"], float(max_trans_depth)), clamp=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f_sd, mx.inputs["Fac"])
    nt.links.new(surf_sock, mx.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])


def build_clear_borosilicate_mat(
    name: str, ref_obj: Any = None, *, ior: float = 1.47, rough: float = 0.005, trans: float = 1.0,
    tint: tuple[float, float, float] = (0.985, 0.996, 1.0), arch_mix: float = 0.08,
) -> Any:
    """Crystal-clear TIR-proof borosilicate glass / acrylic (Rough=0.005, Trans=1.0, shadow/diffuse bypass, 0% milk haze)."""
    mat, nt, out, bsdf, _vec = W4SH._new_mat(name, ref_obj)
    W4SH._set(bsdf, **{
        "Base Color": (*tint, 1.0), "Metallic": 0.0, "IOR": float(ior), "Roughness": float(rough),
        "Transmission Weight": float(trans), "Specular IOR Level": 0.54, "Coat Weight": 0.0,
    })
    surf = bsdf.outputs["BSDF"]
    if arch_mix > 1e-4:
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.16
        tr_c = nt.nodes.new("ShaderNodeBsdfTransparent"); tr_c.inputs["Color"].default_value = (*tint, 1.0)
        keep_ref = W4SH._mr(nt, lw.outputs["Fresnel"], 0.0, 0.45, 1.0 - float(arch_mix), 1.0, smooth=True)
        mx_c = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(keep_ref, mx_c.inputs["Fac"])
        nt.links.new(tr_c.outputs["BSDF"], mx_c.inputs[1])
        nt.links.new(surf, mx_c.inputs[2])
        surf = mx_c.outputs["Shader"]
    _optic_shadow_diffuse_bypass(nt, out, surf, tint, max_trans_depth=8)
    return mat


def build_clear_water_mat(
    name: str, ref_obj: Any = None, *, ior: float = 1.333, rough: float = 0.005,
    vol_rgb: tuple[float, float, float] = (0.88, 0.97, 1.0), vol_d: float = 0.35,
    tint: tuple[float, float, float] = (0.985, 0.996, 1.0),
) -> Any:
    """Pure crystal-clear optical water (IOR=1.333, Rough=0.005, Trans=1.0, clean VolumeAbsorption, zero VolumeScatter)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_rip = W4SH._noise(nt, vec, 28.0, 2.0, 0.40)
    nt.links.new(W4SH._bump(nt, n_rip, 0.0025, 0.00008), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Base Color": (0.995, 0.999, 1.0, 1.0), "Metallic": 0.0, "IOR": float(ior), "Roughness": float(rough),
        "Transmission Weight": 1.0, "Specular IOR Level": 0.50, "Coat Weight": 0.0,
    })
    if vol_d > 0.0:
        va = nt.nodes.new("ShaderNodeVolumeAbsorption")
        va.inputs["Color"].default_value, va.inputs["Density"].default_value = (*vol_rgb, 1.0), float(vol_d)
        nt.links.new(va.outputs["Volume"], out.inputs["Volume"])
    _optic_shadow_diffuse_bypass(nt, out, bsdf.outputs["BSDF"], tint, max_trans_depth=8)
    return mat


def build_cavitation_bubble_mat(name: str, ref_obj: Any = None) -> Any:
    """Submerged hydrodynamic clear air-vapor cavitation bubbles inside water (relative IOR=0.75 + crisp silver rim)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_turb = W4SH._noise(nt, vec, 72.0, 4.0, 0.52)
    nt.links.new(W4SH._bump(nt, n_turb, 0.14, 0.0006), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Base Color": (0.96, 0.99, 1.0, 1.0), "Metallic": 0.0, "IOR": 0.75, "Roughness": 0.015,
        "Transmission Weight": 1.0, "Specular IOR Level": 0.90, "Coat Weight": 0.25, "Coat Roughness": 0.01,
    })
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.97, 0.995, 1.0, 1.0)
    vis = W4SH._mr(nt, W4SH._math(nt, "MAXIMUM", lw.outputs["Fresnel"], W4SH._mr(nt, n_turb, 0.45, 0.85, 0.0, 0.35)), 0.08, 0.78, 0.18, 0.88, smooth=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(vis, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _optic_shadow_diffuse_bypass(nt, out, mx.outputs["Shader"], (0.98, 0.995, 1.0), max_trans_depth=8)
    return mat


def build_glass_crack_mat(name: str, ref_obj: Any = None) -> Any:
    """Flush refracting Fresnel glass-crack shards: MixShader(Transparent, Glass(1.47, 0.05), clamp(LW.Fresnel*0.65, 0, 0.62)) + shadow bypass."""
    mat, nt, out, _bsdf, vec = W4SH._new_mat(name, ref_obj)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if ref_obj is not None:
        tc.object = ref_obj
    n_fr = W4SH._noise(nt, tc.outputs["Object"], 140.0, 3.0, 0.45)
    gl = nt.nodes.new("ShaderNodeBsdfGlass")
    gl.inputs["Color"].default_value = (0.985, 0.996, 1.0, 1.0)
    gl.inputs["Roughness"].default_value = 0.05
    gl.inputs["IOR"].default_value = 1.47
    nt.links.new(W4SH._bump(nt, n_fr, 0.08, 0.00018), gl.inputs["Normal"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    fr_scaled = W4SH._math(nt, "MULTIPLY", lw.outputs["Fresnel"], 0.65, clamp=True)
    fr_clamped = W4SH._math(nt, "MINIMUM", fr_scaled, 0.62, clamp=True)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr_clamped, mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mx.inputs[2])
    _optic_shadow_diffuse_bypass(nt, out, mx.outputs["Shader"], (1.0, 1.0, 1.0), max_trans_depth=0)
    return mat


def build_finger_wet_coat_mat(name: str, ref_obj: Any = None) -> Any:
    """Glossy creamy wet oobleck meniscus glaze clinging smoothly around dipped fingertip (feathered upper edge)."""
    mat, nt, out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_w = W4SH._noise(nt, vec, 42.0, 3.0, 0.45)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sep.inputs["Vector"])
    nt.links.new(W4SH._bump(nt, n_w, 0.018, 0.00018), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Base Color": (0.46, 0.43, 0.38, 1.0), "Metallic": 0.0, "IOR": 1.37, "Roughness": 0.075,
        "Specular IOR Level": 0.62, "Subsurface Weight": 0.32, "Subsurface Scale": 0.004,
        "Coat Weight": 1.0, "Coat Roughness": 0.022, "Coat IOR": 1.36,
    })
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    # Taper softly to transparent along local +Y (towards knuckle) with subtle organic noise edge
    y_edge = W4SH._math(nt, "ADD", sep.outputs["Y"], W4SH._mr(nt, n_w, 0.2, 0.8, -0.003, 0.003))
    alpha = W4SH._mr(nt, y_edge, -0.004, 0.014, 0.92, 0.0, smooth=True)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2])
    _optic_shadow_diffuse_bypass(nt, out, mx.outputs["Shader"], (1.0, 1.0, 1.0), max_trans_depth=0)
    return mat


def build_oobleck_wet_mat(
    name: str, ref_obj: Any = None, *, base_rgb: tuple[float, float, float] = (0.42, 0.39, 0.34),
    rough: float = 0.11, coat: float = 0.92,
) -> Any:
    """Glossy warm creamy ivory cornstarch slurry (linear 0.34..0.44 — crisp wet specular meniscus, NEVER blown-out white!)."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_sw = W4SH._noise(nt, vec, 14.0, 4.0, 0.48)
    n_gr = W4SH._noise(nt, vec, 140.0, 5.0, 0.55)
    lo = tuple(c * 0.88 for c in base_rgb)
    hi = tuple(min(0.54, c * 1.06) for c in base_rgb)
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, n_sw, lo, hi), dist=0.022, ao_lo=0.50)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, n_sw, 0.2, 0.8, max(0.06, rough - 0.025), rough + 0.03), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, W4SH._mix_flt(nt, 0.35, n_sw, n_gr), 0.024, 0.00028), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.37, "Diffuse Roughness": 0.24, "Specular IOR Level": 0.55,
        "Subsurface Weight": 0.38, "Subsurface Scale": 0.006, "Subsurface Radius": (1.0, 0.92, 0.78),
        "Subsurface IOR": 1.37, "Subsurface Anisotropy": 0.55,
        "Coat Weight": float(coat), "Coat Roughness": 0.032, "Coat IOR": 1.36,
    })
    return mat


def build_oobleck_localized_jam_mat(
    name: str, tank_root: Any, bullet_tracker: Any, *, base_rgb: tuple[float, float, float] = (0.34, 0.31, 0.265),
) -> Any:
    """Micro-granular wet creamy cornstarch suspension + concave wake AO recess + localized nose shear-jam cone."""
    mat, nt, _out, bsdf, vec_t = W4SH._new_mat(name, tank_root)
    val = nt.nodes.new("ShaderNodeValue"); val.name, val.outputs[0].default_value = "W4_OobleckCrack", 0.0
    jam_drv = val.outputs[0]

    # Geometry Nodes sculpted attributes: concave U-trough interior AO, raised creamy lip, convex nose compression bulge
    def _attr(aname: str) -> Any:
        nd = nt.nodes.new("ShaderNodeAttribute"); nd.attribute_type, nd.attribute_name = "GEOMETRY", aname
        return nd.outputs["Fac"]
    a_rec, a_lip, a_blg = _attr("wake_recess"), _attr("wake_lip"), _attr("nose_bulge")

    # Bullet-tracker local coords: strictly <= 1.8x bullet length (0.028m) ahead of nose — ZERO tank-wide wallpaper!
    tc_b = nt.nodes.new("ShaderNodeTexCoord"); tc_b.object = bullet_tracker
    sep_b = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_b.outputs["Object"], sep_b.inputs["Vector"])
    xb, yb, zb = sep_b.outputs["X"], sep_b.outputs["Y"], sep_b.outputs["Z"]
    r_perp = W4SH._math(nt, "SQRT", W4SH._math(nt, "ADD", W4SH._math(nt, "MULTIPLY", xb, xb), W4SH._math(nt, "MULTIPLY", zb, zb)))
    n_edge = W4SH._noise(nt, vec_t, 58.0, 4.0, 0.56)
    cone_r = W4SH._mr(nt, yb, -0.004, 0.026, 0.0072, 0.0220, smooth=True)
    r_noisy = W4SH._math(nt, "ADD", r_perp, W4SH._mr(nt, n_edge, 0.0, 1.0, -0.0028, 0.0028))
    m_rad = W4SH._mr(nt, W4SH._math(nt, "SUBTRACT", r_noisy, cone_r), -0.0035, 0.0045, 1.0, 0.0, smooth=True)
    m_back = W4SH._mr(nt, yb, -0.0020, 0.0055, 0.0, 1.0, smooth=True)
    m_fwd = W4SH._mr(nt, yb, 0.0205, 0.0295, 1.0, 0.0, smooth=True)
    jam_base = W4SH._math(nt, "MULTIPLY", m_rad, W4SH._math(nt, "MULTIPLY", m_back, m_fwd, clamp=True), clamp=True)
    jam_mask = W4SH._math(nt, "MULTIPLY", jam_drv, W4SH._math(nt, "MAXIMUM", jam_base, W4SH._math(nt, "MULTIPLY", a_blg, 0.28, clamp=True), clamp=True), clamp=True)

    # Multi-scale micro-granular cornstarch suspension (Noise Scale 185 & 315 + subtle slurry flow swirl)
    n_sw = W4SH._noise(nt, vec_t, 18.0, 4.0, 0.48)
    n_g1 = W4SH._noise(nt, vec_t, 185.0, 6.0, 0.65)
    n_g2 = W4SH._noise(nt, vec_t, 315.0, 7.0, 0.72)
    gran = W4SH._mix_flt(nt, 0.52, n_g1, n_g2)
    wall_h = W4SH._mix_flt(nt, 0.24, gran, n_sw)

    # Creamy liquid suspension -> darker warm-cream concave trough interior AO -> subtle bright beveled lip -> compacted starch nose
    col_liq = W4SH._mix_rgb(nt, wall_h, tuple(c * 0.85 for c in base_rgb), tuple(c * 1.07 for c in base_rgb))
    col_rec = W4SH._mix_rgb(nt, gran, (0.165, 0.144, 0.118), (0.232, 0.205, 0.170))
    col_w = W4SH._mix_rgb(nt, W4SH._math(nt, "MULTIPLY", a_rec, 0.88, clamp=True), col_liq, col_rec)
    col_w = W4SH._mix_rgb(nt, W4SH._math(nt, "MULTIPLY", a_lip, 0.32, clamp=True), col_w, (0.41, 0.378, 0.325))
    col_jam = W4SH._mix_rgb(nt, gran, (0.31, 0.282, 0.240), (0.46, 0.425, 0.365))
    col_ao, _ = W4SH._ao_mul(nt, W4SH._mix_rgb(nt, jam_mask, col_w, col_jam), dist=0.018, ao_lo=0.44)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    rgh_wall = W4SH._mix_flt(nt, a_rec, W4SH._mr(nt, gran, 0.18, 0.82, 0.24, 0.42), W4SH._mr(nt, gran, 0.2, 0.8, 0.15, 0.23))
    nt.links.new(W4SH._mix_flt(nt, jam_mask, rgh_wall, W4SH._mr(nt, gran, 0.18, 0.82, 0.74, 0.88)), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._mix_flt(nt, jam_mask, 0.32, 0.86), bsdf.inputs["Diffuse Roughness"])
    nt.links.new(W4SH._mix_flt(nt, jam_mask, 0.35, 0.14), bsdf.inputs["Subsurface Weight"])
    coat_wet = W4SH._mix_flt(nt, W4SH._math(nt, "MAXIMUM", a_rec, a_lip, clamp=True), W4SH._mr(nt, n_sw, 0.2, 0.8, 0.20, 0.30), 0.48)
    nt.links.new(W4SH._mix_flt(nt, jam_mask, coat_wet, 0.06), bsdf.inputs["Coat Weight"])
    nt.links.new(W4SH._mix_flt(nt, jam_mask, W4SH._mix_flt(nt, a_rec, 0.14, 0.08), 0.36), bsdf.inputs["Coat Roughness"])
    nt.links.new(W4SH._bump(nt, wall_h, W4SH._mix_flt(nt, jam_mask, 0.34, 0.56), W4SH._mix_flt(nt, jam_mask, 0.00060, 0.00110)), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(bsdf, **{"Metallic": 0.0, "IOR": 1.37, "Specular IOR Level": 0.48, "Subsurface Scale": 0.005, "Subsurface Radius": (1.0, 0.90, 0.74), "Coat IOR": 1.36})
    return mat


def build_oobleck_chalk_solid_mat(name: str, ref_obj: Any = None) -> Any:
    """Smooth compacted powdery-creamy cornstarch ovoid shader (ZERO harsh black Voronoi polygon creases!)."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_g1, n_g2 = W4SH._noise(nt, vec, 230.0, 6.0, 0.65), W4SH._noise(nt, vec, 340.0, 6.0, 0.70)
    gran = W4SH._mix_flt(nt, 0.50, n_g1, n_g2)
    col_base = W4SH._mix_rgb(nt, gran, (0.43, 0.398, 0.340), (0.55, 0.515, 0.448))
    col_ao, _ = W4SH._ao_mul(nt, col_base, dist=0.009, ao_lo=0.48)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])
    nt.links.new(W4SH._mr(nt, gran, 0.18, 0.82, 0.66, 0.84), bsdf.inputs["Roughness"])
    nt.links.new(W4SH._bump(nt, gran, 0.18, 0.00045), bsdf.inputs["Normal"])
    bsdf.subsurface_method = "RANDOM_WALK"
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.40, "Diffuse Roughness": 0.78, "Specular IOR Level": 0.34,
        "Subsurface Weight": 0.22, "Subsurface Scale": 0.0032, "Subsurface Radius": (1.0, 0.90, 0.74),
        "Coat Weight": 0.10, "Coat Roughness": 0.26, "Coat IOR": 1.36,
    })
    return mat


def attach_cavitation_sculpt_gn(oob_cut: Any, bullet_tracker: Any, x_face: float, z_max: float, y_front: float) -> Any:
    """Geometry Nodes sculptor carving a 3D concave U-trough + creamy lip + convex nose compression bulge."""
    name = "GN_P30_CavitationSculpt"
    if (old := bpy.data.node_groups.get(name)) is not None: bpy.data.node_groups.remove(old)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni, no, oi = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput"), ng.nodes.new("GeometryNodeObjectInfo")
    oi.transform_space = "RELATIVE"; oi.inputs["Object"].default_value = bullet_tracker
    pos, sp_p, sp_b = ng.nodes.new("GeometryNodeInputPosition"), ng.nodes.new("ShaderNodeSeparateXYZ"), ng.nodes.new("ShaderNodeSeparateXYZ")
    ng.links.new(pos.outputs["Position"], sp_p.inputs["Vector"]); ng.links.new(oi.outputs["Location"], sp_b.inputs["Vector"])
    px, py, pz, by, bz = sp_p.outputs["X"], sp_p.outputs["Y"], sp_p.outputs["Z"], sp_b.outputs["Y"], sp_b.outputs["Z"]

    def _m(op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
        nd = ng.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
        W4SH._feed(ng, a, nd.inputs[0])
        if b is not None: W4SH._feed(ng, b, nd.inputs[1])
        return nd.outputs["Value"]

    def _mr(val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
        nd = ng.nodes.new("ShaderNodeMapRange"); nd.clamp, nd.interpolation_type = True, "SMOOTHSTEP"
        for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
        ng.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

    f_mask = _m("MULTIPLY", _mr(px, x_face - 0.012, x_face - 0.0028, 0.0, 1.0), _mr(pz, z_max - 0.007, z_max - 0.0022, 1.0, 0.0), True)
    dy, dz = _m("SUBTRACT", py, by), _m("SUBTRACT", pz, bz)
    r_wave = _m("ADD", _m("MULTIPLY", _m("SINE", _m("MULTIPLY", py, 58.0)), 0.00062), _m("MULTIPLY", _m("COSINE", _m("MULTIPLY", py, 112.0)), 0.00035))
    q = _m("DIVIDE", _m("ABSOLUTE", dz), _m("MAXIMUM", _m("ADD", _mr(dy, -0.040, -0.005, 0.0075, 0.0050), r_wave), 0.0030))
    rec_val = _m("MULTIPLY", f_mask, _m("MULTIPLY", _m("POWER", _m("SUBTRACT", 1.0, _m("MULTIPLY", q, q), True), 1.15, True), _mr(dy, -0.0145, -0.0035, 1.0, 0.0), True), True)
    d_lip = _m("DIVIDE", _m("SUBTRACT", q, 1.12), 0.38)
    lip_val = _m("MULTIPLY", f_mask, _m("MULTIPLY", _m("EXPONENT", _m("MULTIPLY", -1.0, _m("MULTIPLY", d_lip, d_lip))), _mr(dy, -0.012, 0.001, 1.0, 0.0), True), True)
    dx_lip = _m("MULTIPLY", _m("MULTIPLY", lip_val, _m("ADD", 1.0, _m("MULTIPLY", _m("SINE", _m("ADD", _m("MULTIPLY", py, 72.0), 0.8)), 0.16))), 0.0032)
    dy_n, dz_n = _m("DIVIDE", _m("SUBTRACT", dy, 0.0175), 0.0140), _m("DIVIDE", dz, 0.0160)
    blg_val = _m("MULTIPLY", f_mask, _m("MULTIPLY", _m("EXPONENT", _m("MULTIPLY", -1.0, _m("ADD", _m("MULTIPLY", dy_n, dy_n), _m("MULTIPLY", dz_n, dz_n)))), _mr(dy, 0.0010, 0.0085, 0.0, 1.0), True), True)
    dx_tot = _m("ADD", _m("ADD", _m("MULTIPLY", rec_val, -0.0115), dx_lip), _m("MULTIPLY", blg_val, _mr(by, y_front + 0.002, y_front + 0.032, 0.0022, 0.0052)))
    cur = ni.outputs[0]
    for aname, sock in (("wake_recess", rec_val), ("wake_lip", lip_val), ("nose_bulge", blg_val)):
        st = ng.nodes.new("GeometryNodeStoreNamedAttribute"); st.data_type, st.domain, st.inputs["Name"].default_value = "FLOAT", "POINT", aname
        ng.links.new(cur, st.inputs["Geometry"]); ng.links.new(sock, next(s for s in st.inputs if s.name == "Value" and s.enabled)); cur = st.outputs["Geometry"]
    comb, sp = ng.nodes.new("ShaderNodeCombineXYZ"), ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(dx_tot, comb.inputs["X"]); ng.links.new(cur, sp.inputs["Geometry"]); ng.links.new(comb.outputs["Vector"], sp.inputs["Offset"])
    ng.links.new(sp.outputs["Geometry"], no.inputs[0])
    mod = oob_cut.modifiers.new("CavitationSculpt", "NODES"); mod.node_group = ng
    return mod


def build_dark_anodized_mat(name: str, ref_obj: Any = None) -> Any:
    """Dark bead-blasted gunmetal anodized aluminum frame for the unified acrylic aquarium tank."""
    mat = W4SH.build_aniso_metal_mat(name, (0.022, 0.025, 0.030), rough=0.34, aniso=0.48, ref_obj=ref_obj)
    if (bs := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None: bs.inputs["Metallic"].default_value = 0.92
    return mat


def build_silicone_seam_mat(name: str, ref_obj: Any = None) -> Any:
    """Dark translucent-tinted black aquarium silicone corner bead."""
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    nt.links.new(W4SH._mr(nt, W4SH._noise(nt, vec, 60.0, 4.0, 0.50), 0.2, 0.8, 0.34, 0.48), bsdf.inputs["Roughness"])
    W4SH._set(bsdf, **{"Base Color": (0.020, 0.023, 0.026, 1.0), "Metallic": 0.0, "IOR": 1.46, "Specular IOR Level": 0.45, "Coat Weight": 0.12, "Coat Roughness": 0.18})
    return mat


def soften_rewind_trails_feathered(rewind_objs: Sequence[Any], C: Any) -> None:
    """Replace bright stiff neon rewind sticks (f=390..420) with thin feathered LayerWeight^3.8 coaxial air ribbons."""
    rw0, rw1, tf = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.TOTAL_FRAMES)
    for ob in (rewind_objs or ()):
        if ob is not None and ob.type == "MESH" and ob.data and "rewribbon" in ob.name.lower():
            for v in ob.data.vertices: v.co.x *= 0.62; v.co.z *= 0.62
            ob.data.update()
    for mname, c0, c1, max_a in (
        ("Mat_P30_RewGold", (1.0, 0.84, 0.48, 1.0), (0.95, 0.62, 0.22, 1.0), 0.13),
        ("Mat_P30_RewCyan", (0.76, 0.94, 1.0, 1.0), (0.42, 0.72, 0.96, 1.0), 0.11),
        ("Mat_P30_RewRing", (1.0, 0.88, 0.62, 1.0), (0.68, 0.90, 1.0, 1.0), 0.10),
    ):
        mat = bpy.data.materials.get(mname)
        if mat is None or not mat.use_nodes or not mat.node_tree: continue
        nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
        out, tc, sp, lw, ns, mxc, em, tr, mxa, lp, mxs, fd = (n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight",
            "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeEmission", "ShaderNodeBsdfTransparent",
            "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeValue",
        ))
        lw.inputs["Blend"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 0.42, 22.0, 4.0
        mxc.data_type, mxc.clamp_factor, mxc.inputs[6].default_value, mxc.inputs[7].default_value = "RGBA", True, c0, c1
        em.inputs["Strength"].default_value = 1.15
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
        for fr, vl in ((1, 0.0), (max(1, rw0 - 1), 0.0), (min(rw1, rw0 + 4), 1.0), (max(rw0, rw1 - 5), 1.0), (min(tf, rw1 + 1), 0.0), (tf, 0.0)):
            fd.outputs[0].default_value = float(vl); fd.outputs[0].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
        f_pow = W4SH._math(nt, "POWER", W4SH._math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 3.8, clamp=True)
        if "ring" in mname.lower():
            env = f_pow; nt.links.new(lw.outputs["Facing"], mxc.inputs[0])
        else:
            ev = W4SH._math(nt, "SUBTRACT", 1.0, W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "ABSOLUTE", W4SH._math(nt, "SUBTRACT", sp.outputs["Y"], 0.5)), 2.0), clamp=True)
            ax = W4SH._math(nt, "MULTIPLY", W4SH._mr(nt, sp.outputs["X"], 0.0, 1.0, 1.0, 0.0, smooth=True), W4SH._math(nt, "POWER", W4SH._math(nt, "MAXIMUM", ev, 1e-4), 1.35, clamp=True), clamp=True)
            env = W4SH._math(nt, "MULTIPLY", ax, W4SH._mr(nt, f_pow, 0.0, 0.85, 0.18, 1.0, smooth=True), clamp=True)
            nt.links.new(sp.outputs["X"], mxc.inputs[0])
        al = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "MULTIPLY", env, W4SH._mr(nt, ns.outputs["Fac"], 0.25, 0.80, 0.55, 1.0), clamp=True), W4SH._math(nt, "MULTIPLY", fd.outputs[0], max_a, clamp=True), clamp=True)
        for a, b in ((mxc.outputs[2], em.inputs["Color"]), (al, mxa.inputs["Fac"]), (tr.outputs["BSDF"], mxa.inputs[1]), (em.outputs["Emission"], mxa.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mxa.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, b)


def keyframe_oobleck_crack(mat: Any, frames_vals: Sequence[tuple[int, float]]) -> None:
    nd = mat.node_tree.nodes.get("W4_OobleckCrack") if (mat and mat.use_nodes and mat.node_tree) else None
    if nd is None: return
    for fr, val in frames_vals: nd.outputs[0].default_value = float(val); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(mat.node_tree, "BEZIER", handle_type="AUTO_CLAMPED")
