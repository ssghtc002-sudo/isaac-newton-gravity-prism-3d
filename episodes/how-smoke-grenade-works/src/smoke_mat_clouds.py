"""smoke_mat_clouds.py — True Cycles `Principled Volume` Smoke & Ignition Puff Shaders (Ep S2-29, <= 350 lines).

100% local-space (`TexCoord(object=can_root).Object`), single-domain continuous 3D scalar fields
with 2-stage domain-warped multi-octave `Noise` + `Voronoi(SMOOTH_F1)`, smooth radial & box-edge
falloff to `0.0` (ZERO hard mesh edges, ZERO sphere creases, ZERO straight cone boundaries).
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]

import smoke_contract as C
import smoke_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3


def _box_mask(
    nt: Any, sep: Any,
    bounds: tuple[tuple[float, float, float, float], tuple[float, float, float, float], tuple[float, float, float, float]],
) -> Any:
    """Guarantee density smoothly hits `0.0` well inside all 6 bounding faces of a volume domain."""
    masks = []
    for axis, (lo, hi, p_lo, p_hi) in zip(("X", "Y", "Z"), bounds):
        s = sep.outputs[axis]
        m_lo = MV.map_range(nt, s, lo + p_lo * 0.35, lo + p_lo * 1.65, 0.0, 1.0, "SMOOTHSTEP")
        m_hi = MV.map_range(nt, s, hi - p_hi * 1.65, hi - p_hi * 0.35, 1.0, 0.0, "SMOOTHSTEP")
        masks.append(MV.math_n(nt, "MULTIPLY", m_lo, m_hi, clamp=True))
    return MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", masks[0], masks[1], clamp=True), masks[2], clamp=True)


def _voronoi_puff(nt: Any, vec_sock: Any, scale: float, smoothness: float = 0.35) -> Any:
    """Inverted `Voronoi(SMOOTH_F1)` billowing cumulus cauliflower pocket field (`0..1`)."""
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = float(scale)
    if "Smoothness" in vor.inputs:
        vor.inputs["Smoothness"].default_value = float(smoothness)
    nt.links.new(vec_sock, vor.inputs["Vector"])
    return MV.map_range(nt, vor.outputs["Distance"], 0.05, 0.88, 1.0, 0.0, "SMOOTHSTEP")


def _warp_vec(nt: Any, base_vec: Any, scale: float, amp_sock: Any, detail: float = 4.5, dist: float = 0.65) -> tuple[Any, Any]:
    """Return `(warped_vec, centered_warp_col)` for 3D curl-like turbulent coordinate distortion."""
    n_col = MV.noise(nt, base_vec, scale, detail=detail, rough=0.60, dist=dist).outputs["Color"]
    centered = MV.vmath(nt, "SUBTRACT", n_col, vec1=(0.5, 0.5, 0.5))
    scaled = nt.nodes.new("ShaderNodeVectorMath")
    scaled.operation = "SCALE"
    nt.links.new(centered, scaled.inputs[0])
    if isinstance(amp_sock, (int, float)):
        scaled.inputs["Scale"].default_value = float(amp_sock)
    else:
        nt.links.new(amp_sock, scaled.inputs["Scale"])
    return MV.vmath(nt, "ADD", base_vec, s1=scaled.outputs["Vector"]), centered


def _ellipsoid_field(nt: Any, p_vec: Any, center: tuple[Any, Any, Any], radii: tuple[Any, Any, Any]) -> Any:
    """Smooth radial ellipsoidal falloff (`1.0` core -> `0.0` at `r >= 1.0`) from warped 3D coordinates."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_vec, sep.inputs["Vector"])
    sq_terms = []
    for axis, c_v, r_v in zip(("X", "Y", "Z"), center, radii):
        diff = MV.math_n(nt, "SUBTRACT", sep.outputs[axis], c_v)
        norm = MV.math_n(nt, "DIVIDE", diff, r_v)
        sq_terms.append(MV.math_n(nt, "MULTIPLY", norm, norm))
    r2 = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", sq_terms[0], sq_terms[1]), sq_terms[2])
    dist = MV.math_n(nt, "SQRT", MV.math_n(nt, "MAXIMUM", r2, 1e-6))
    return MV.map_range(nt, dist, 0.18, 1.00, 1.0, 0.0, "SMOOTHSTEP")


def _configure_emerald_volume(
    nt: Any, out: Any, density_sock: Any, tex_sock: Any,
    col_lo: RGBA, col_hi: RGBA, absorb: RGBA, aniso: float = 0.40,
    em_strength_sock: Any = None, em_color: RGBA = (0.12, 0.82, 0.34, 1.0),
) -> Any:
    """Wire `ShaderNodeVolumePrincipled` (`Surface` unlinked) with emerald scatter & deep forest absorption."""
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    col = MV.mix_n(nt, "RGBA", MV.map_range(nt, tex_sock, 0.18, 0.82, 0.0, 1.0, "SMOOTHSTEP"), col_lo, col_hi)
    nt.links.new(col, vol.inputs["Color"])
    nt.links.new(density_sock, vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = float(aniso)
    if "Absorption Color" in vol.inputs:
        vol.inputs["Absorption Color"].default_value = absorb
    if em_strength_sock is not None:
        nt.links.new(em_strength_sock, vol.inputs["Emission Strength"])
        vol.inputs["Emission Color"].default_value = em_color
    else:
        vol.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return vol


def build_beat3_vent_volume_mat(can_root: Any) -> bpy.types.Material:
    """Beat 3A/3B unified 4-port curling emerald vent plumes + silky cool-air condensation mist (`Principled Volume`)."""
    mat, nt, out = MV.new_mat("Mat_Smoke_Beat3_Vent_Volume")
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = 0.35

    raw_p = MV.obj_vec(nt, can_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_p, sep.inputs["Vector"])

    jet_pow = MV.val_node(nt, "Vent_Jet_Power", 0.95)
    phase = MV.val_node(nt, "Vent_Phase", 0.0)
    cond_amt = MV.val_node(nt, "Condense_Amount", 0.0)

    # Upward scrolling 3D curl-warp field whose amplitude grows strongly with height above the 4 foil ports
    scroll_p = MV.obj_vec(nt, can_root, (1.0, 1.0, 1.0), loc_z_sock=phase)
    dz_raw = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], 0.1135), 0.0)
    curl_amp = MV.math_n(nt, "ADD", 0.0022, MV.math_n(nt, "MULTIPLY", dz_raw, MV.mix_n(nt, "FLOAT", cond_amt, 0.34, 0.56)))
    p_curl, warp_c = _warp_vec(nt, scroll_p, 16.0, curl_amp, detail=5.0, dist=0.95)
    sep_w = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(warp_c, sep_w.inputs["Vector"])

    # Evaluate all 4 turbulent curling vent streams anchored right at the ruptured foil ports
    r_jet = MV.math_n(
        nt, "ADD", 0.0044,
        MV.math_n(nt, "MULTIPLY", dz_raw, MV.mix_n(nt, "FLOAT", cond_amt, 0.115, 0.245)),
    )
    port_fields = []
    for vx, vy, _ in C.VENT_PORTS:
        sx = 0.12 if vx > 0.0 else -0.12
        sy = 0.12 if vy > 0.0 else -0.12
        dx = MV.math_n(nt, "ADD", MV.math_n(nt, "SUBTRACT", sep.outputs["X"], MV.math_n(nt, "ADD", vx, MV.math_n(nt, "MULTIPLY", dz_raw, sx))), MV.math_n(nt, "MULTIPLY", sep_w.outputs["X"], curl_amp))
        dy = MV.math_n(nt, "ADD", MV.math_n(nt, "SUBTRACT", sep.outputs["Y"], MV.math_n(nt, "ADD", vy, MV.math_n(nt, "MULTIPLY", dz_raw, sy))), MV.math_n(nt, "MULTIPLY", sep_w.outputs["Y"], curl_amp))
        r_d = MV.math_n(nt, "DIVIDE", MV.math_n(nt, "SQRT", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dy, dy))), r_jet)
        port_fields.append(MV.map_range(nt, r_d, 0.18, 1.15, 1.0, 0.0, "SMOOTHSTEP"))

    jets_01 = MV.math_n(nt, "MAXIMUM", port_fields[0], port_fields[1])
    jets_23 = MV.math_n(nt, "MAXIMUM", port_fields[2], port_fields[3])
    jets_max = MV.math_n(nt, "MAXIMUM", jets_01, jets_23)
    z_jet_in = MV.map_range(nt, sep.outputs["Z"], 0.1135, 0.1210, 0.0, 1.0, "SMOOTHSTEP")
    z_jet_out = MV.map_range(nt, sep.outputs["Z"], 0.240, 0.375, 1.0, 0.0, "SMOOTHSTEP")
    jets_env = MV.math_n(nt, "MULTIPLY", jets_max, MV.math_n(nt, "MULTIPLY", z_jet_in, z_jet_out, clamp=True), clamp=True)

    # Beat 3B swirling cool-air condensation plume swelling above the ruptured vents (Z=0.140..0.375m)
    p_cond_eval, _ = _warp_vec(nt, raw_p, 11.0, 0.058, detail=5.5, dist=0.85)
    p_cond_anim = MV.vmath(nt, "ADD", p_cond_eval, s1=MV.vmath(nt, "SCALE", warp_c, scale=0.042))
    cond_ell = _ellipsoid_field(nt, p_cond_anim, (0.0, 0.008, 0.248), (0.145, 0.125, 0.125))
    z_cond_in = MV.map_range(nt, sep.outputs["Z"], 0.132, 0.168, 0.0, 1.0, "SMOOTHSTEP")
    cond_env = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", cond_ell, z_cond_in, clamp=True), cond_amt, clamp=True)
    env = MV.math_n(nt, "MAXIMUM", jets_env, cond_env, clamp=True)

    # Multi-octave wispy eddy + silky fine micro-vortex condensation texture
    n_med = MV.noise(nt, p_curl, 26.0, detail=7.5, rough=0.66, dist=1.20).outputs["Fac"]
    v_puff = _voronoi_puff(nt, p_curl, 28.0, smoothness=0.38)
    n_micro = MV.noise(nt, p_curl, 82.0, detail=6.0, rough=0.70, dist=0.85).outputs["Fac"]
    tex_01 = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=n_med, b_sock=v_puff)
    tex = MV.mix_n(nt, "FLOAT", 0.26, 0.5, 0.5, a_sock=tex_01, b_sock=n_micro)

    eroded = MV.map_range(nt, MV.math_n(nt, "ADD", tex, MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", env, 0.55), 0.28)), 0.16, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    bmask = _box_mask(nt, sep, ((-0.20, 0.20, 0.016, 0.016), (-0.18, 0.22, 0.016, 0.016), (0.106, 0.40, 0.003, 0.016)))
    dens_peak = MV.mix_n(nt, "FLOAT", cond_amt, 108.0, 148.0)
    dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", env, eroded), bmask), MV.math_n(nt, "MULTIPLY", jet_pow, dens_peak))

    # Faint hot-vapor inner glow strictly right at vent exit (Z=0.114..0.138m), zero in cool cloud
    hot_z = MV.map_range(nt, sep.outputs["Z"], 0.114, 0.140, 0.22, 0.0, "SMOOTHSTEP")
    em_s = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", jets_env, eroded), MV.math_n(nt, "MULTIPLY", hot_z, jet_pow))
    _configure_emerald_volume(
        nt, out, dens, tex,
        col_lo=(0.024, 0.28, 0.082, 1.0), col_hi=(0.135, 0.66, 0.21, 1.0),
        absorb=(0.006, 0.085, 0.025, 1.0), aniso=0.38, em_strength_sock=em_s,
    )
    return mat


def _soft_cloud_puff(nt: Any, p_vec: Any, center: tuple[Any, Any, Any], radii: tuple[Any, Any, Any], power: float = 2.5) -> Any:
    """Feathered `(1 - r^2)^power` radial cloud envelope from domain-warped 3D coordinates (ZERO sharp edges)."""
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_vec, sep.inputs["Vector"])
    sq_terms = []
    for axis, c_v, r_v in zip(("X", "Y", "Z"), center, radii):
        norm = MV.math_n(nt, "DIVIDE", MV.math_n(nt, "SUBTRACT", sep.outputs[axis], c_v), r_v)
        sq_terms.append(MV.math_n(nt, "MULTIPLY", norm, norm))
    r2 = MV.math_n(nt, "ADD", MV.math_n(nt, "ADD", sq_terms[0], sq_terms[1]), sq_terms[2])
    base = MV.math_n(nt, "SUBTRACT", 1.0, r2, clamp=True)
    return MV.math_n(nt, "POWER", base, power, clamp=True)


def build_beat4_smoke_wall_volume_mat(can_root: Any, part: str = "wall") -> bpy.types.Material:
    """Beat 4 organic crosswind-curled 4-port plume + billowing sunlit cumulus smoke wall (ZERO V-cone, ZERO black bar).

    `part="wall"` (big domain, coarse biased steps) / `"stem"` (small vent-plume domain, fine steps) / `"both"`.
    Stem domain owns the FULL field inside `C.BEAT4_STEM_BOX`, wall owns it outside -> sum == original 1:1.
    """
    part = "both" if (part == "wall" and not C.BEAT4_SPLIT) else part
    mat, nt, out = MV.new_mat("Mat_Smoke_Beat4_Stem_Volume" if part == "stem" else "Mat_Smoke_Beat4_Wall_Volume")
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = C.BEAT4_STEM_STEP_RATE if part == "stem" else C.BEAT4_WALL_STEP_RATE

    raw_p = MV.obj_vec(nt, can_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_p, sep.inputs["Vector"])

    g_v = MV.val_node(nt, "Wall_Growth", 0.85)
    phase = MV.val_node(nt, "Wall_Phase", 0.0)
    dens_mult = MV.val_node(nt, "Wall_Density", 1.0)

    # Scrolling coordinate for upward turbulent boil + crosswind (+X/+Y) rolling drift
    cmb_sh = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MV.math_n(nt, "MULTIPLY", phase, -0.44), cmb_sh.inputs["X"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", phase, -0.42), cmb_sh.inputs["Y"])
    nt.links.new(MV.math_n(nt, "MULTIPLY", phase, -0.76), cmb_sh.inputs["Z"])
    p_anim = MV.vmath(nt, "ADD", raw_p, s1=cmb_sh.outputs["Vector"])

    # 2-stage 3D domain-warped cumulus fBm + Voronoi SMOOTH_F1 cauliflower puffs matching 1146 photoreal scale
    p_w1, warp_c1 = _warp_vec(nt, p_anim, 0.95, 0.48, detail=4.5, dist=0.75)
    p_w2, warp_c2 = _warp_vec(nt, p_w1, 2.35, 0.20, detail=5.5, dist=0.82)
    n_billow = MV.noise(nt, p_w2, 3.10, detail=8.0, rough=0.68, dist=0.78).outputs["Fac"]
    v_puff = _voronoi_puff(nt, p_w2, 3.35, smoothness=0.38)
    n_fine = MV.noise(nt, p_w2, 9.80, detail=6.5, rough=0.72, dist=0.52).outputs["Fac"]
    cloud_01 = MV.mix_n(nt, "FLOAT", 0.36, 0.5, 0.5, a_sock=n_billow, b_sock=v_puff)
    cloud_tex = MV.mix_n(nt, "FLOAT", 0.22, 0.5, 0.5, a_sock=cloud_01, b_sock=n_fine)

    # 1. Organic crosswind-bent 4-port curling plume rising from top vents (soft (1-r^2)^2.5, ZERO straight V-cone!)
    dz_s = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "SUBTRACT", sep.outputs["Z"], 0.113), 0.0)
    s_amp = MV.math_n(nt, "ADD", 0.008, MV.math_n(nt, "MULTIPLY", dz_s, 0.44))
    p_sw, sw_c = _warp_vec(nt, p_anim, 3.8, s_amp, detail=5.5, dist=0.95)
    sep_sw = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(sw_c, sep_sw.inputs["Vector"])
    cx_bend = MV.math_n(nt, "MULTIPLY", dz_s, MV.math_n(nt, "ADD", 0.20, MV.math_n(nt, "MULTIPLY", dz_s, 0.30)))
    cy_bend = MV.math_n(nt, "MULTIPLY", dz_s, MV.math_n(nt, "ADD", 0.28, MV.math_n(nt, "MULTIPLY", dz_s, 0.48)))
    r_jet = MV.math_n(nt, "ADD", 0.012, MV.math_n(nt, "MULTIPLY", dz_s, MV.math_n(nt, "ADD", 0.26, MV.math_n(nt, "MULTIPLY", dz_s, 0.32))))
    p_fields = []
    for vx, vy, _ in C.VENT_PORTS:
        dx = MV.math_n(nt, "ADD", MV.math_n(nt, "SUBTRACT", sep.outputs["X"], MV.math_n(nt, "ADD", vx, cx_bend)), MV.math_n(nt, "MULTIPLY", sep_sw.outputs["X"], s_amp))
        dy = MV.math_n(nt, "ADD", MV.math_n(nt, "SUBTRACT", sep.outputs["Y"], MV.math_n(nt, "ADD", vy, cy_bend)), MV.math_n(nt, "MULTIPLY", sep_sw.outputs["Y"], s_amp))
        r2 = MV.math_n(nt, "DIVIDE", MV.math_n(nt, "ADD", MV.math_n(nt, "MULTIPLY", dx, dx), MV.math_n(nt, "MULTIPLY", dy, dy)), MV.math_n(nt, "MULTIPLY", r_jet, r_jet))
        p_fields.append(MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", 1.0, r2, clamp=True), 2.5, clamp=True))
    jets_u = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MAXIMUM", p_fields[0], p_fields[1]), MV.math_n(nt, "MAXIMUM", p_fields[2], p_fields[3]))
    stem_z = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.113, 0.130, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, sep.outputs["Z"], 0.42, 0.96, 1.0, 0.0, "SMOOTHSTEP"), clamp=True)
    stem_env = MV.math_n(nt, "MULTIPLY", jets_u, stem_z, clamp=True)
    stem_n = MV.noise(nt, p_sw, 7.2, detail=6.5, rough=0.68, dist=0.95).outputs["Fac"]
    stem_erode = MV.map_range(nt, MV.math_n(nt, "ADD", stem_n, MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", stem_env, 0.48), 0.26)), 0.22, 0.70, 0.0, 1.0, "SMOOTHSTEP")
    stem_gain = MV.map_range(nt, sep.outputs["Z"], 0.114, 0.56, 18.0, 6.2, "SMOOTHSTEP")
    stem_dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", stem_env, stem_erode), stem_gain)

    # 2. Asymmetric crosswind-swept cumulus smoke wall (5 warped (1-r^2)^2.5 banks hugging concrete organically!)
    p_wall = MV.vmath(nt, "ADD", MV.vmath(nt, "ADD", raw_p, s1=MV.vmath(nt, "SCALE", warp_c1, scale=0.52)), s1=MV.vmath(nt, "SCALE", warp_c2, scale=0.22))
    sep_pw = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p_wall, sep_pw.inputs["Vector"])
    g_sc = lambda a, b: MV.math_n(nt, "ADD", a, MV.math_n(nt, "MULTIPLY", g_v, b))
    banks = (
        _soft_cloud_puff(nt, p_wall, (g_sc(0.14, 0.18), g_sc(0.72, 0.40), g_sc(0.22, 0.20)), (g_sc(0.80, 0.85), g_sc(0.50, 0.45), g_sc(0.44, 0.42))),
        _soft_cloud_puff(nt, p_wall, (g_sc(0.42, 0.48), g_sc(1.12, 0.62), g_sc(0.58, 0.56)), (g_sc(0.76, 0.92), g_sc(0.58, 0.56), g_sc(0.58, 0.66))),
        _soft_cloud_puff(nt, p_wall, (g_sc(-0.56, -0.58), g_sc(1.15, 0.65), g_sc(0.36, 0.32)), (g_sc(0.72, 0.86), g_sc(0.54, 0.52), g_sc(0.42, 0.44))),
        _soft_cloud_puff(nt, p_wall, (g_sc(0.06, 0.24), g_sc(1.72, 0.68), g_sc(0.74, 0.56)), (g_sc(0.95, 1.05), g_sc(0.72, 0.62), g_sc(0.56, 0.62))),
        _soft_cloud_puff(nt, p_wall, (g_sc(0.85, 0.95), g_sc(0.85, 0.52), g_sc(0.18, 0.18)), (g_sc(0.78, 0.92), g_sc(0.52, 0.48), g_sc(0.38, 0.38))),
    )
    wall_u = banks[0]
    for bk in banks[1:]:
        wall_u = MV.math_n(nt, "MAXIMUM", wall_u, bk)
    # Warped front-Y clearance keeps hero canister & spoon crisp while smoke hugs Z=0 organically (ZERO flat Z cutoff!)
    y_clear = MV.map_range(nt, sep_pw.outputs["Y"], 0.18, 0.58, 0.0, 1.0, "SMOOTHSTEP")
    wall_env = MV.math_n(nt, "MULTIPLY", wall_u, y_clear, clamp=True)
    wall_erode = MV.map_range(nt, MV.math_n(nt, "ADD", cloud_tex, MV.math_n(nt, "SUBTRACT", MV.math_n(nt, "MULTIPLY", wall_env, 0.46), 0.29)), 0.22, 0.68, 0.0, 1.0, "SMOOTHSTEP")
    wall_dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", wall_env, wall_erode), 8.6)

    bmask = _box_mask(nt, sep, ((-3.6, 4.0, 0.22, 0.22), (-0.12, 3.8, 0.04, 0.22), (-0.06, 3.4, 0.012, 0.22)))
    part_dens = MV.math_n(nt, "ADD", stem_dens, wall_dens)
    if part in ("stem", "wall"):  # exact partition of space: stem domain owns the FULL field inside its box
        ins = None
        for axis, (lo, hi) in zip(("X", "Y", "Z"), C.BEAT4_STEM_BOX):
            s = sep.outputs[axis]
            m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "GREATER_THAN", s, lo), MV.math_n(nt, "LESS_THAN", s, hi))
            ins = m if ins is None else MV.math_n(nt, "MULTIPLY", ins, m)
        part_dens = MV.math_n(nt, "MULTIPLY", part_dens, ins if part == "stem" else MV.math_n(nt, "SUBTRACT", 1.0, ins))
    cam_dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", part_dens, bmask), dens_mult)

    # Shadow-ray attenuation: zero black shadow bar on concrete/canister, rich 3D self-shadowing inside upper cloud billows!
    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_z = MV.map_range(nt, sep.outputs["Z"], 0.16, 0.90, 0.035, 0.16, "SMOOTHSTEP")
    sh_y = MV.map_range(nt, sep.outputs["Y"], 0.22, 0.80, 0.12, 1.0, "SMOOTHSTEP")
    sh_scale = MV.math_n(nt, "MULTIPLY", sh_z, sh_y, clamp=True)
    final_dens = MV.math_n(nt, "MULTIPLY", cam_dens, MV.mix_n(nt, "FLOAT", lp.outputs["Is Shadow Ray"], 1.0, 0.14, b_sock=sh_scale))

    _configure_emerald_volume(
        nt, out, final_dens, cloud_tex,
        col_lo=(0.016, 0.21, 0.064, 1.0), col_hi=(0.175, 0.74, 0.240, 1.0),
        absorb=(0.004, 0.072, 0.022, 1.0), aniso=0.44,
    )
    return mat


def build_ignition_puff_volume_mat(can_root: Any) -> bpy.types.Material:
    """Beat 1C wispy translucent grey-amber primer ignition puff (`Principled Volume`)."""
    mat, nt, out = MV.new_mat("Mat_Smoke_Primer_Ignition_Puff")
    if hasattr(mat, "cycles") and hasattr(mat.cycles, "volume_step_rate"):
        mat.cycles.volume_step_rate = 0.35
    raw_p = MV.obj_vec(nt, can_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(raw_p, sep.inputs["Vector"])
    phase = MV.val_node(nt, "Puff_Phase", 0.0)
    dens_v = MV.val_node(nt, "Puff_Density", 0.0)
    scroll_p = MV.obj_vec(nt, can_root, (1.0, 1.0, 1.0), loc_z_sock=phase)
    p_w, _ = _warp_vec(nt, scroll_p, 48.0, 0.0085, detail=5.0, dist=0.90)
    ell = _ellipsoid_field(nt, p_w, (0.0, -0.003, 0.136), (0.015, 0.014, 0.019))
    wisp = MV.noise(nt, p_w, 95.0, detail=6.0, rough=0.66, dist=1.10).outputs["Fac"]
    erode = MV.map_range(nt, wisp, 0.34, 0.78, 0.0, 1.0, "SMOOTHSTEP")
    bmask = _box_mask(nt, sep, ((-0.026, 0.026, 0.003, 0.003), (-0.026, 0.022, 0.003, 0.003), (0.116, 0.168, 0.003, 0.003)))
    dens = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ell, erode), bmask), MV.math_n(nt, "MULTIPLY", dens_v, 36.0))
    hot = MV.map_range(nt, sep.outputs["Z"], 0.124, 0.138, 0.45, 0.0, "SMOOTHSTEP")
    em_s = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", ell, erode), MV.math_n(nt, "MULTIPLY", hot, dens_v))
    _configure_emerald_volume(
        nt, out, dens, wisp,
        col_lo=(0.24, 0.22, 0.19, 1.0), col_hi=(0.56, 0.48, 0.38, 1.0),
        absorb=(0.14, 0.12, 0.10, 1.0), aniso=0.42, em_strength_sock=em_s, em_color=(1.0, 0.44, 0.04, 1.0),
    )
    return mat
