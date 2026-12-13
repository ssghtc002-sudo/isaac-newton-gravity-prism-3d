"""c4_mat_blast_dust.py — Beat-4A Cool-Grey Volumetric Concrete Dust, Charred Base Collar, Crisp Shards & Sandbag Scorch (<= 350 lines).

Strictly isolated to Beat 4A (`f=1363..1544`, gates=0 at `f<=1362` & `f>=1520`) so Beats 1-3 & Beat 4B (`1548`/`1650`) stay 100% locked.
"""
from __future__ import annotations

from typing import Any

import bpy  # type: ignore[import-not-found]
import c4_mat_vfx as MV

RGBA = MV.RGBA
VEC3 = MV.VEC3


def _voronoi_puff(nt: Any, vec_sock: Any, scale: float, smoothness: float = 0.36) -> Any:
    """Fast GPU cauliflower cloud billow field (`0..1`) replacing slow 27-cell 3D SMOOTH_F1 Voronoi inside volumes."""
    n = MV.noise(nt, vec_sock, float(scale) * 0.92, detail=3.2, rough=0.58, dist=0.28).outputs["Fac"]
    return MV.map_range(nt, n, 0.24, 0.76, 1.0, 0.0, "SMOOTHSTEP")


def _warp_vec(nt: Any, vec_sock: Any, scale: float, amp: float, detail: float = 5.0, rough: float = 0.64, dist: float = 0.38) -> Any:
    """3D curl-like coordinate distortion via RGB Noise vector offset."""
    n_col = MV.noise(nt, vec_sock, scale, detail=detail, rough=rough, dist=dist).outputs["Color"]
    shift = MV.vmath(nt, "SCALE", MV.vmath(nt, "SUBTRACT", n_col, vec1=(0.5, 0.5, 0.5)), scale=amp)
    return MV.vmath(nt, "ADD", vec_sock, s1=shift)


def _shadow_scaled_density(nt: Any, density_sock: Any, shadow_mul: float = 0.35) -> Any:
    """Scale volume density on `LightPath.Is Shadow Ray` for crisp self-shadowing without harsh black pad shadows."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    scale = MV.mix_n(nt, "FLOAT", lp.outputs["Is Shadow Ray"], 1.0, shadow_mul)
    return MV.math_n(nt, "MULTIPLY", density_sock, scale)


def _rand_phase_vec(nt: Any, p_vec: Any) -> Any:
    """Per-object random 3D noise phase shift so each billowing volumetric lobe has a unique cauliflower silhouette."""
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    off = MV.vmath(nt, "SCALE", MV.vmath(nt, "ADD", oi.outputs["Location"], vec1=(1.7, -2.3, 0.9)), scale=0.85)
    return MV.vmath(nt, "ADD", p_vec, s1=off)


def build_beat4a_ground_dust_vol() -> bpy.types.Material:
    """Dense concrete-grey/warm-ash feathered dust billows (0.055..0.145 albedo, 0.95 core alpha, flush to Z=0)."""
    mat, nt, out = MV.new_mat("Mat_C4_Beat4A_Ground_Dust")
    p = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p, sep.inputs["Vector"])
    g = nt.nodes.new("ShaderNodeNewGeometry")
    front_m = MV.math_n(nt, "SUBTRACT", 1.0, g.outputs["Backfacing"], clamp=True)

    p_seed = _rand_phase_vec(nt, p)
    p_w1 = _warp_vec(nt, p_seed, 3.2, 0.25, detail=4.2, rough=0.66, dist=0.44)
    n_billow = MV.noise(nt, p_w1, 6.4, detail=5.8, rough=0.68, dist=0.42).outputs["Fac"]
    v_puff = _voronoi_puff(nt, p_w1, 4.5, smoothness=0.20)
    crest_tex = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.44, 0.5, 0.5, a_sock=n_billow, b_sock=v_puff), 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP")

    dni = MV._dot_ni(nt)
    soft_edge = MV.math_n(nt, "POWER", dni, 1.80, clamp=True)
    core_m = MV.map_range(nt, dni, 0.26, 0.60, 0.0, 1.0, "SMOOTHSTEP")
    rim_carve = MV.map_range(nt, crest_tex, 0.20, 0.78, 0.0, 0.95, "SMOOTHSTEP")
    turb_core = MV.map_range(nt, crest_tex, 0.10, 0.72, 0.46, 0.95, "SMOOTHSTEP")
    turb_a = MV.mix_n(nt, "FLOAT", core_m, 0.5, 0.5, a_sock=rim_carve, b_sock=turb_core)
    g_dens = MV.map_range(nt, MV._val_node(nt, "Ground_Dust_Density", 11.8), 0.0, 12.0, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft_edge, turb_a, clamp=True), MV.math_n(nt, "MULTIPLY", g_dens, front_m, clamp=True), clamp=True)

    # Ground-contact darkening near pad + gentle top-cap fire-clipping guard so crests stay concrete-taupe (never milky-white)
    base_ao = MV.map_range(nt, sep.outputs["Z"], -0.62, 0.04, 0.26, 1.0, "SMOOTHSTEP")
    top_guard = MV.map_range(nt, sep.outputs["Z"], 0.48, 0.96, 1.0, 0.42, "SMOOTHSTEP")
    crest_fac = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, crest_tex, 0.16, 0.84, 0.12, 1.0, "SMOOTHSTEP"), MV.math_n(nt, "MULTIPLY", base_ao, top_guard, clamp=True), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", crest_fac, (0.055, 0.052, 0.050, 1.0), (0.145, 0.138, 0.128, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, crest_tex, bsdf, 0.55, 0.045)
    _ = MV._val_node(nt, "Ground_Dust_Glow", 0.0)
    tr, m_op = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m_op.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_op.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_op.inputs[2])
    MV.shadow_bypass(nt, m_op.outputs["Shader"], out)
    return mat


def build_beat4a_base_collar_vol() -> bpy.types.Material:
    """Grounded charred blast-stem & crater soot collar flush to Z=0 bridging fireball belly into concrete pad."""
    mat, nt, out = MV.new_mat("Mat_C4_Beat4A_Base_Collar")
    p = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(p, sep.inputs["Vector"])
    g = nt.nodes.new("ShaderNodeNewGeometry")
    front_m = MV.math_n(nt, "SUBTRACT", 1.0, g.outputs["Backfacing"], clamp=True)

    p_seed = _rand_phase_vec(nt, p)
    p_w = _warp_vec(nt, p_seed, 3.4, 0.24, detail=4.2, rough=0.68, dist=0.42)
    n_soot = MV.noise(nt, p_w, 6.2, detail=5.5, rough=0.68, dist=0.38).outputs["Fac"]
    v_puff = _voronoi_puff(nt, p_w, 4.4, smoothness=0.22)
    tex = MV.map_range(nt, MV.mix_n(nt, "FLOAT", 0.42, 0.5, 0.5, a_sock=n_soot, b_sock=v_puff), 0.20, 0.80, 0.0, 1.0, "SMOOTHSTEP")

    dni = MV._dot_ni(nt)
    soft_edge = MV.math_n(nt, "POWER", dni, 1.70, clamp=True)
    core_m = MV.map_range(nt, dni, 0.24, 0.56, 0.0, 1.0, "SMOOTHSTEP")
    turb_a = MV.mix_n(nt, "FLOAT", core_m, 0.5, 0.5, a_sock=MV.map_range(nt, tex, 0.18, 0.76, 0.0, 0.97, "SMOOTHSTEP"), b_sock=MV.map_range(nt, tex, 0.08, 0.70, 0.52, 0.97, "SMOOTHSTEP"))
    c_dens = MV.map_range(nt, MV._val_node(nt, "Base_Collar_Density", 13.5), 0.0, 13.5, 0.0, 1.0, "SMOOTHSTEP")
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", soft_edge, turb_a, clamp=True), MV.math_n(nt, "MULTIPLY", c_dens, front_m, clamp=True), clamp=True)

    top_rim = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, sep.outputs["Z"], 0.34, 0.88, 0.0, 1.0, "SMOOTHSTEP"), MV.map_range(nt, tex, 0.28, 0.82, 0.10, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(MV.mix_n(nt, "RGBA", MV.map_range(nt, tex, 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.014, 0.014, 0.016, 1.0), (0.048, 0.046, 0.048, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    MV.add_bump(nt, tex, bsdf, 0.50, 0.040)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.32, 0.010, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", top_rim, MV._val_node(nt, "Base_Collar_Glow", 0.95)), bsdf.inputs["Emission Strength"])
    tr, m_op = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, m_op.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], m_op.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], m_op.inputs[2])
    MV.shadow_bypass(nt, m_op.outputs["Shader"], out)
    return mat


def inject_beat4a_charred_shard_hook(mat: bpy.types.Material) -> bpy.types.Material:
    """Beat-4A dark backlit concrete shards (0.42-0.52x darkened silhouettes + razor-hot orange-gold bevel rim; gate=0 locks f=1548)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    o_vec = MV.obj_vec(nt, None)
    gate = MV._val_node(nt, "Beat4A_Backlit_Char", 0.0)
    dni = MV._dot_ni(nt)
    g = nt.nodes.new("ShaderNodeNewGeometry")

    # Boost existing 2K PBR NormalMap strength from 1.0 (locked f=1548) to 1.6 on Beat 4A, and scale PBR mapping x3.5
    for n in list(nt.nodes):
        if n.type == "NORMAL_MAP" and not n.inputs["Strength"].is_linked:
            base_str = float(n.inputs["Strength"].default_value)
            nt.links.new(MV.mix_n(nt, "FLOAT", gate, base_str, 1.60), n.inputs["Strength"])
        elif n.type == "MAPPING" and not n.inputs["Scale"].is_linked:
            sc0 = tuple(float(v) for v in n.inputs["Scale"].default_value)
            n.inputs["Scale"].default_value = (sc0[0] * 3.5, sc0[1] * 3.5, sc0[2] * 3.5)

    # High-contrast multi-scale fractured concrete aggregate relief (0.020m bump distance on Beat 4A)
    o3 = MV.vmath(nt, "SCALE", o_vec, scale=3.5)
    agg_mac = MV.noise(nt, o3, 4.2, detail=8.5, rough=0.74, dist=0.28).outputs["Fac"]
    agg_hf = MV.noise(nt, o3, 18.0, detail=10.0, rough=0.78, dist=0.22).outputs["Fac"]
    vor_med = nt.nodes.new("ShaderNodeTexVoronoi")
    vor_med.feature, vor_med.inputs["Scale"].default_value = "F1", 11.0
    nt.links.new(o3, vor_med.inputs["Vector"])
    v_peb = MV.map_range(nt, vor_med.outputs["Distance"], 0.04, 0.72, 0.0, 1.0, "SMOOTHSTEP")
    grit = MV.mix_n(nt, "FLOAT", 0.45, 0.5, 0.5, a_sock=agg_hf, b_sock=v_peb)
    pit_h = MV.mix_n(nt, "FLOAT", 0.50, 0.5, 0.5, a_sock=agg_mac, b_sock=grit)
    norm_in = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 1.00
    nt.links.new(MV.mix_n(nt, "FLOAT", gate, 0.011, 0.020), bp.inputs["Distance"])
    nt.links.new(pit_h, bp.inputs["Height"])
    if norm_in is not None:
        nt.links.new(norm_in, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])

    # Matte fractured concrete roughness (0.82-0.95)
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        nt.links.remove(r_in.links[0])
    r_1548 = MV.map_range(nt, pit_h, 0.18, 0.84, 0.86, 0.95, "SMOOTHSTEP")
    r_4a = MV.map_range(nt, pit_h, 0.14, 0.86, 0.82, 0.96, "SMOOTHSTEP")
    nt.links.new(MV.mix_n(nt, "FLOAT", gate, 0.90, 0.90, a_sock=r_1548, b_sock=r_4a), r_in)
    spec_in = bsdf.inputs.get("Specular IOR Level") or bsdf.inputs.get("Specular")
    if spec_in is not None:
        nt.links.new(MV.mix_n(nt, "FLOAT", gate, 0.22, 0.26), spec_in)

    # Beat-4A deepened backlit concrete albedo (~0.45x): dark charcoal-slate facets + soot-charred blast/shadow faces
    bc_in = bsdf.inputs["Base Color"]
    src_col = bc_in.links[0].from_socket if bc_in.is_linked else None
    if src_col is not None:
        nt.links.remove(bc_in.links[0])
    pbr_mid = MV.vmath(nt, "SCALE", src_col, scale=1.15) if src_col is not None else MV.mix_n(nt, "RGBA", agg_mac, (0.048, 0.046, 0.045, 1.0), (0.095, 0.092, 0.088, 1.0))
    body_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, pit_h, 0.18, 0.84, 0.0, 1.0, "SMOOTHSTEP"), (0.044, 0.043, 0.044, 1.0), (0.092, 0.089, 0.086, 1.0))
    body_pbr = MV.mix_n(nt, "RGBA", 0.40, (0.072, 0.070, 0.068, 1.0), (0.072, 0.070, 0.068, 1.0), a_sock=body_c, b_sock=pbr_mid)
    # Subtle noise-broken fractured aggregate edges (restrained so facets stay dramatically dark backlit silhouettes)
    edge_n = MV.map_range(nt, MV.noise(nt, o3, 12.0, detail=7.5, rough=0.72).outputs["Fac"], 0.30, 0.76, 0.0, 1.0, "SMOOTHSTEP")
    pt_edge = MV.map_range(nt, g.outputs["Pointiness"], 0.508, 0.570, 0.0, 1.0, "SMOOTHSTEP")
    edge_m = MV.math_n(nt, "MULTIPLY", pt_edge, edge_n, clamp=True)
    with_edges = MV.mix_n(nt, "RGBA", edge_m, (0.072, 0.070, 0.068, 1.0), (0.175, 0.170, 0.162, 1.0), a_sock=body_pbr)
    # Deep soot-char darkening on camera-facing backlit facets & blast-charred undersides
    cam_shadow = MV.map_range(nt, MV.vmath(nt, "DOT_PRODUCT", g.outputs["Normal"], vec1=(0.0, -0.88, -0.47)), -0.08, 0.72, 0.18, 0.82, "SMOOTHSTEP")
    soot_break = MV.map_range(nt, MV.noise(nt, o3, 7.5, detail=7.0, rough=0.74).outputs["Fac"], 0.20, 0.74, 0.42, 1.0, "SMOOTHSTEP")
    soot_fac = MV.math_n(nt, "MULTIPLY", cam_shadow, soot_break, clamp=True)
    conc_4a = MV.mix_n(nt, "RGBA", soot_fac, (0.072, 0.070, 0.068, 1.0), (0.020, 0.019, 0.020, 1.0), a_sock=with_edges)
    nt.links.new(MV.mix_n(nt, "RGBA", gate, (0.04, 0.038, 0.035, 1.0), (0.072, 0.070, 0.068, 1.0), a_sock=src_col, b_sock=conc_4a), bc_in)

    # Razor-hot molten orange-gold rim-light on beveled grazing edges catching the fireball (strictly 0 outside Beat 4A)
    grazing = MV.math_n(nt, "POWER", MV.math_n(nt, "SUBTRACT", 1.0, dni, clamp=True), 3.0, clamp=True)
    bevel_rim = MV.math_n(nt, "MAXIMUM", MV.math_n(nt, "MULTIPLY", grazing, 0.85, clamp=True), MV.math_n(nt, "MULTIPLY", pt_edge, grazing, clamp=True), clamp=True)
    rim_var = MV.math_n(nt, "MULTIPLY", bevel_rim, MV.map_range(nt, pit_h, 0.32, 0.84, 0.25, 1.0, "SMOOTHSTEP"), clamp=True)
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.015, 1.0)
    nt.links.new(MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", rim_var, gate, clamp=True), 2.40), bsdf.inputs["Emission Strength"])
    return mat


def inject_beat4a_sandbag_scorch(mat: bpy.types.Material, env_root: Any = None) -> bpy.types.Material:
    """Darken/scorch center sandbags beneath fireball ONLY during Beat 4A (`Beat4A_Sandbag_Scorch=0` locks Beats 1-3 & 4B)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gate = MV._val_node(nt, "Beat4A_Sandbag_Scorch", 0.0)
    rsep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(MV.obj_vec(nt, env_root), rsep.inputs["Vector"])
    ctr_m = MV.map_range(nt, MV.math_n(nt, "ABSOLUTE", rsep.outputs["X"]), 1.45, 2.35, 1.0, 0.0, "SMOOTHSTEP")
    char_m = MV.math_n(nt, "MULTIPLY", ctr_m, gate, clamp=True)
    bc_in = bsdf.inputs["Base Color"]
    src_col = bc_in.links[0].from_socket if bc_in.is_linked else None
    if src_col is not None:
        nt.links.remove(bc_in.links[0])
    nt.links.new(MV.mix_n(nt, "RGBA", char_m, (0.36, 0.29, 0.19, 1.0), (0.018, 0.017, 0.016, 1.0), a_sock=src_col), bc_in)
    return mat


def inject_beat4a_pad_scorch(mat: bpy.types.Material, env_root: Any = None) -> bpy.types.Material:
    """Strong organic radial charcoal blast-scorch & contact shadow beneath dust base ONLY during Beat 4A (`Beat4A_Pad_Scorch=0` locks Beats 1-3 & 4B)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gate = MV._val_node(nt, "Beat4A_Pad_Scorch", 0.0)
    p = MV.obj_vec(nt, env_root)
    rel = MV.vmath(nt, "SUBTRACT", p, vec1=(0.0, -0.62, 0.0))
    rel_xy = MV.vmath(nt, "MULTIPLY", rel, vec1=(0.76, 1.0, 0.0))
    p_w = _warp_vec(nt, rel_xy, 1.45, 0.56, detail=5.5, rough=0.64, dist=0.38)
    r_w = MV.vmath(nt, "LENGTH", p_w)
    streak = MV.noise(nt, p_w, 3.8, detail=7.0, rough=0.68, dist=0.42).outputs["Fac"]
    inner_m = MV.map_range(nt, r_w, 0.85, 2.05, 1.0, 0.0, "SMOOTHSTEP")
    outer_m = MV.math_n(nt, "MULTIPLY", MV.map_range(nt, r_w, 1.05, 3.15, 1.0, 0.0, "SMOOTHSTEP"), MV.map_range(nt, streak, 0.18, 0.80, 0.42, 1.0, "SMOOTHSTEP"), clamp=True)
    scorch_m = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MAXIMUM", inner_m, outer_m, clamp=True), gate, clamp=True)
    scorch_col = MV.mix_n(nt, "RGBA", inner_m, (0.012, 0.011, 0.010, 1.0), (0.0035, 0.0032, 0.0032, 1.0))
    bc_in = bsdf.inputs["Base Color"]
    src_col = bc_in.links[0].from_socket if bc_in.is_linked else None
    if src_col is not None:
        nt.links.remove(bc_in.links[0])
    nt.links.new(MV.mix_n(nt, "RGBA", scorch_m, (0.38, 0.36, 0.33, 1.0), (0.004, 0.0038, 0.0038, 1.0), a_sock=src_col, b_sock=scorch_col), bc_in)
    r_in = bsdf.inputs["Roughness"]
    src_r = r_in.links[0].from_socket if r_in.is_linked else None
    if src_r is not None:
        nt.links.remove(r_in.links[0])
        nt.links.new(MV.mix_n(nt, "FLOAT", scorch_m, 0.82, 0.98, a_sock=src_r), r_in)
    spec_in = bsdf.inputs.get("Specular IOR Level") or bsdf.inputs.get("Specular")
    if spec_in is not None and not spec_in.is_linked:
        nt.links.new(MV.mix_n(nt, "FLOAT", scorch_m, float(spec_in.default_value), 0.02), spec_in)
    return mat


def inject_beat4a_crater_gate(mat: bpy.types.Material) -> bpy.types.Material:
    """Deepen crater overlay albedo under 28kW Beat-4A flash ONLY (`Beat4A_Pad_Scorch=0` keeps `1548` 100% identical)."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    gate = MV._val_node(nt, "Beat4A_Pad_Scorch", 0.0)
    bc_in = bsdf.inputs["Base Color"]
    src_col = bc_in.links[0].from_socket if bc_in.is_linked else None
    if src_col is not None:
        nt.links.remove(bc_in.links[0])
        dark_col = MV.vmath(nt, "SCALE", src_col, scale=0.14)
        nt.links.new(MV.mix_n(nt, "RGBA", gate, (0.015, 0.014, 0.013, 1.0), (0.003, 0.003, 0.003, 1.0), a_sock=src_col, b_sock=dark_col), bc_in)
    return mat


def build_detonation_burst_sparks_mat() -> bpy.types.Material:
    """Beat-4A varied-intensity sparks with white-gold leading tips & hotter molten amber-orange tails (strictly Beat 4A)."""
    mat, nt, out = MV.new_mat("Mat_C4_Detonation_Burst_Sparks")
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    o_v = MV.obj_vec(nt, None)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(o_v, sep.inputs["Vector"])
    # Cone axis Z spans [-0.048..+0.048]: +Z is leading hot head, -Z is molten amber-orange fading tail
    head_t = MV.map_range(nt, sep.outputs["Z"], -0.048, 0.042, 0.0, 1.0, "SMOOTHSTEP")
    turb = MV.domain_warped_noise(nt, MV.obj_vec(nt, None, (1.2, 16.0, 16.0)), 8.0, 0.05, 22.0, 5.0, 0.58, 0.90)
    tail_c = MV.mix_n(nt, "RGBA", oi.outputs["Random"], (0.98, 0.14, 0.001, 1.0), (1.0, 0.32, 0.004, 1.0))
    mid_c = MV.mix_n(nt, "RGBA", MV.map_range(nt, head_t, 0.18, 0.72, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.28, 0.003, 1.0), (1.0, 0.62, 0.025, 1.0), a_sock=tail_c)
    col_fin = MV.mix_n(nt, "RGBA", MV.map_range(nt, head_t, 0.68, 0.98, 0.0, 1.0, "SMOOTHSTEP"), (1.0, 0.62, 0.025, 1.0), (1.0, 0.92, 0.30, 1.0), a_sock=mid_c)
    tail_env = MV.map_range(nt, head_t, 0.0, 0.38, 0.22, 1.0, "SMOOTHSTEP")
    sig = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", MV._facing_core(nt, 0.34, 1.15), tail_env, clamp=True), MV.map_range(nt, turb, 0.18, 0.82, 0.45, 1.0, "SMOOTHSTEP"), clamp=True)
    v_mul = MV.map_range(nt, oi.outputs["Random"], 0.0, 1.0, 0.35, 1.85)
    MV._add_em_bypass(nt, col_fin, MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", sig, v_mul), MV._val_node(nt, "Burst_Spark_Strength", 56.0)), out)
    return mat


def build_beat4a_fg_wisp_mat() -> bpy.types.Material:
    """Ground-hugging warm-grey concrete-dust tongues skimming lower foreground pad (Y~70-80%, grazing-angle calibrated, hidden f=1538)."""
    mat, nt, out = MV.new_mat("Mat_C4_Beat4A_FG_Wisp")
    p = MV.obj_vec(nt, None)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    front_m = MV.math_n(nt, "SUBTRACT", 1.0, g.outputs["Backfacing"], clamp=True)
    p_s = _rand_phase_vec(nt, p)
    wisp = MV.domain_warped_noise(nt, p_s, 2.4, 0.24, 6.2, detail=7.5, rough=0.66, dist=0.72)
    r_fade = MV.map_range(nt, MV.vmath(nt, "LENGTH", p), 0.18, 0.95, 1.0, 0.0, "SMOOTHSTEP")
    edge_soft = MV.math_n(nt, "POWER", MV._dot_ni(nt), 0.45, clamp=True)
    shape_a = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", edge_soft, r_fade, clamp=True), MV.map_range(nt, wisp, 0.26, 0.78, 0.0, 1.0, "SMOOTHSTEP"), clamp=True)
    alpha = MV.math_n(nt, "MULTIPLY", MV.math_n(nt, "MULTIPLY", shape_a, front_m, clamp=True), MV._val_node(nt, "FG_Wisp_Opacity", 0.58), clamp=True)
    bsdf, tr, m1 = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(MV.mix_n(nt, "RGBA", wisp, (0.045, 0.043, 0.041, 1.0), (0.115, 0.110, 0.104, 1.0)), bsdf.inputs["Base Color"])
    MV.set_bsdf(bsdf, ((("Roughness",), 0.98), (("Metallic",), 0.0), (("Specular IOR Level", "Specular"), 0.01), (("Sheen Weight",), 0.0)))
    nt.links.new(alpha, m1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], m1.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], m1.inputs[2])
    MV.shadow_bypass(nt, m1.outputs["Shader"], out)
    return mat
