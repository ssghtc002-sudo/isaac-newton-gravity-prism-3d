"""p31_masonry_shaders.py — S3-31 Photoreal Dark Kiln-Fired Terracotta Brick, Rough CMU Concrete & Dust PBR (<= 190L)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Sequence

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _build_kiln_terracotta_mat(
    name: str, ref_obj: Any,
    c_dark: Sequence[float], c_mid: Sequence[float], c_scorch: Sequence[float],
    rough_rng: tuple[float, float] = (0.86, 0.96), diff_r: float = 0.94,
    bmp_s: float = 0.64, bmp_d: float = 0.0012, ao_lo: float = 0.24,
) -> Any:
    """Dark kiln-fired earthy terracotta clay PBR (linear ~(0.11, 0.022, 0.012), fine sand-struck pores, zero salmon wash)."""
    import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    n_kiln = W4SH._noise(nt, vec, 20.0, 5.0, 0.64)
    n_scorch = W4SH._noise(nt, vec, 8.0, 4.0, 0.60)
    n_sand = W4SH._noise(nt, vec, 260.0, 6.0, 0.72)
    v_pit = W4SH._voronoi(nt, vec, 920.0).outputs["Distance"]
    v_grog = W4SH._voronoi(nt, vec, 1150.0).outputs["Distance"]

    clay_var = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.26, n_kiln, oi.outputs["Random"]), c_dark, c_mid)
    sc_mask = W4SH._mr(nt, n_scorch, 0.54, 0.78, 0.0, 0.60, smooth=True)
    clay_sc = W4SH._mix_rgb(nt, sc_mask, clay_var, c_scorch)
    grog_m = W4SH._mr(nt, v_grog, 0.0, 0.16, 0.45, 0.0, smooth=True)
    clay_gr = W4SH._mix_rgb(nt, grog_m, clay_sc, (0.028, 0.009, 0.006))
    col_ao, _ = W4SH._ao_mul(nt, clay_gr, dist=0.028, ao_lo=ao_lo)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    rgh_fac = W4SH._mix_flt(nt, 0.44, n_kiln, n_sand)
    nt.links.new(W4SH._mr(nt, rgh_fac, 0.16, 0.84, rough_rng[0], rough_rng[1]), bsdf.inputs["Roughness"])

    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.0014, wear_scale=28.0)
    h_tex = W4SH._mix_flt(nt, 0.30, W4SH._mix_flt(nt, 0.62, n_kiln, n_sand), v_pit)
    nt.links.new(W4SH._bump(nt, h_tex, bmp_s, bmp_d, normal=bev_n), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": 0.14,
        "Diffuse Roughness": diff_r, "Coat Weight": 0.0,
    })
    return mat


def _build_porous_concrete_mat(
    name: str, ref_obj: Any,
    c0: Sequence[float], c1: Sequence[float], c_pore: Sequence[float],
    rough_rng: tuple[float, float] = (0.88, 0.97), diff_r: float = 0.93,
    bmp_s: float = 0.78, bmp_d: float = 0.0020, ao_lo: float = 0.28,
) -> Any:
    """Rough porous dark-grey concrete CMU PBR (fine realistic aggregate pores, zero chalky styrofoam wash)."""
    import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_mac = W4SH._noise(nt, vec, 22.0, 5.0, 0.66)
    n_grit = W4SH._noise(nt, vec, 180.0, 6.0, 0.72)
    v_agg = W4SH._voronoi(nt, vec, 320.0).outputs["Distance"]
    v_por = W4SH._voronoi(nt, vec, 740.0).outputs["Distance"]

    base = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.38, n_mac, v_agg), c0, c1)
    pore_dark = W4SH._mr(nt, v_por, 0.0, 0.22, 0.68, 0.0, smooth=True)
    with_pores = W4SH._mix_rgb(nt, pore_dark, base, c_pore)
    col_ao, _ = W4SH._ao_mul(nt, with_pores, dist=0.036, ao_lo=ao_lo)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    nt.links.new(
        W4SH._mr(nt, W4SH._mix_flt(nt, 0.48, n_grit, v_por), 0.15, 0.85, rough_rng[0], rough_rng[1]),
        bsdf.inputs["Roughness"],
    )
    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.0014, wear_scale=22.0)
    h_tex = W4SH._mix_flt(nt, 0.38, W4SH._mix_flt(nt, 0.55, n_grit, v_agg), v_por)
    nt.links.new(W4SH._bump(nt, h_tex, bmp_s, bmp_d, normal=bev_n), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": 0.14,
        "Diffuse Roughness": diff_r, "Coat Weight": 0.0,
    })
    return mat


def _build_cutaway_kiln_mat(
    name: str, ref_obj: Any,
    c_dark: Sequence[float], c_mid: Sequence[float], c_scorch: Sequence[float],
    *, lift_bore: bool = False, rough_rng: tuple[float, float] = (0.80, 0.94),
    bmp_s: float = 0.88, bmp_d: float = 0.0025, ao_lo: float = 0.36,
) -> Any:
    """Deep iron-oxide cutaway kiln brick PBR: high-freq porous pitting (d=2.5mm, R=0.80-0.94) + bore interior lift."""
    import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]
    mat, nt, _out, bsdf, vec = W4SH._new_mat(name, ref_obj)
    n_kiln = W4SH._noise(nt, vec, 28.0, 5.0, 0.65)
    n_scorch = W4SH._noise(nt, vec, 11.0, 4.0, 0.60)
    n_sand = W4SH._noise(nt, vec, 165.0, 6.0, 0.72)
    n_grit = W4SH._noise(nt, vec, 480.0, 6.0, 0.76)
    v_pit1 = W4SH._voronoi(nt, vec, 460.0).outputs["Distance"]
    v_pit2 = W4SH._voronoi(nt, vec, 1050.0).outputs["Distance"]

    clay_var = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.35, n_kiln, n_sand), c_dark, c_mid)
    clay_sc = W4SH._mix_rgb(nt, W4SH._mr(nt, n_scorch, 0.52, 0.78, 0.0, 0.52, smooth=True), clay_var, c_scorch)
    pit_m = W4SH._mr(nt, v_pit1, 0.0, 0.26, 0.55, 0.0, smooth=True)
    clay_pt = W4SH._mix_rgb(nt, pit_m, clay_sc, (0.022, 0.007, 0.005))
    grog_m = W4SH._mr(nt, v_pit2, 0.0, 0.16, 0.38, 0.0, smooth=True)
    base_col = W4SH._mix_rgb(nt, grog_m, clay_pt, (0.140, 0.055, 0.028))

    if lift_bore:
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(vec, sep.inputs["Vector"])
        bore_w = W4SH._mr(nt, sep.outputs["X"], -0.0022, -0.0110, 0.0, 1.0, smooth=True)
        bore_col = W4SH._mix_rgb(nt, W4SH._mix_flt(nt, 0.45, n_kiln, n_sand), (0.125, 0.038, 0.024), (0.175, 0.055, 0.034))
        base_col = W4SH._mix_rgb(nt, bore_w, base_col, bore_col)
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.022
        ao_floor = W4SH._mix_flt(nt, bore_w, ao_lo, 0.56)
        ao_fac = W4SH._mix_flt(nt, ao.outputs["AO"], ao_floor, 1.0)
        col_ao = W4SH._mix_rgb(nt, 1.0, base_col, ao_fac, blend="MULTIPLY")
    else:
        col_ao, _ = W4SH._ao_mul(nt, base_col, dist=0.024, ao_lo=ao_lo)
    nt.links.new(col_ao, bsdf.inputs["Base Color"])

    rgh_fac = W4SH._mix_flt(nt, 0.46, W4SH._mix_flt(nt, 0.50, n_kiln, n_sand), v_pit1)
    nt.links.new(W4SH._mr(nt, rgh_fac, 0.14, 0.86, rough_rng[0], rough_rng[1]), bsdf.inputs["Roughness"])

    bev_n, _ = W4SH._bevel_wear(nt, vec, radius=0.0010, wear_scale=32.0)
    pit_h = W4SH._mr(nt, v_pit1, 0.0, 0.28, 0.0, 1.0, smooth=True)
    pit_h2 = W4SH._mr(nt, v_pit2, 0.0, 0.24, 0.0, 1.0, smooth=True)
    h_macro = W4SH._mix_flt(nt, 0.52, n_sand, n_grit)
    h_tex = W4SH._mix_flt(nt, 0.42, h_macro, W4SH._mix_flt(nt, 0.45, pit_h, pit_h2))
    nt.links.new(W4SH._bump(nt, h_tex, bmp_s, bmp_d, normal=bev_n), bsdf.inputs["Normal"])
    W4SH._set(bsdf, **{
        "Metallic": 0.0, "IOR": 1.50, "Specular IOR Level": 0.12,
        "Diffuse Roughness": 0.94, "Coat Weight": 0.0,
    })
    return mat


def _build_dust_plume_mat(
    name: str, rgb: Sequence[float], alpha: float, ref_obj: Any, *, n_scale: float = 7.5, edge_pow: float = 2.0,
    single_sided: bool = False,
) -> Any:
    """Feathered volumetric masonry dust puff (|dot(N,I)|^p * warped Noise, shadow bypass, zero opaque blobs)."""
    import bpy, studio_wave4_shaders as W4SH  # type: ignore[import-not-found]
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    out, bsdf, tr, tc, geo, vdt, lp, mx1, mx2 = (
        n(t) for t in (
            "ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent",
            "ShaderNodeTexCoord", "ShaderNodeNewGeometry", "ShaderNodeVectorMath",
            "ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeMixShader",
        )
    )
    tc.object, vdt.operation = ref_obj, "DOT_PRODUCT"
    W4SH._set(bsdf, **{
        "Base Color": (*rgb, 1.0), "Roughness": 0.96, "Diffuse Roughness": 0.95, "Specular IOR Level": 0.04,
    })
    nt.links.new(geo.outputs["Normal"], vdt.inputs[0])
    nt.links.new(geo.outputs["Incoming"], vdt.inputs[1])
    edge = W4SH._math(
        nt, "POWER",
        W4SH._math(nt, "MAXIMUM", W4SH._math(nt, "ABSOLUTE", vdt.outputs["Value"], clamp=True), 1e-4),
        float(edge_pow), clamp=True,
    )
    ns = W4SH._mr(nt, W4SH._noise(nt, tc.outputs["Object"], n_scale, 5.0, 0.64), 0.30, 0.80, 0.0, 1.0, smooth=True)
    fac = W4SH._math(nt, "MULTIPLY", W4SH._math(nt, "MULTIPLY", edge, ns, clamp=True), float(alpha), clamp=True)
    bypass = W4SH._math(nt, "MAXIMUM", lp.outputs["Is Shadow Ray"], geo.outputs["Backfacing"], clamp=True) if single_sided else lp.outputs["Is Shadow Ray"]
    for a, b in (
        (fac, mx1.inputs["Fac"]), (tr.outputs["BSDF"], mx1.inputs[1]), (bsdf.outputs["BSDF"], mx1.inputs[2]),
        (bypass, mx2.inputs["Fac"]), (mx1.outputs["Shader"], mx2.inputs[1]),
        (tr.outputs["BSDF"], mx2.inputs[2]), (mx2.outputs["Shader"], out.inputs["Surface"]),
    ):
        nt.links.new(a, b)
    return mat


def build_p31_materials(anchor: Any) -> dict[str, Any]:
    """Build complete S3-31 photoreal dark terracotta brick, recessed joint, concrete CMU, steel, brass & dust PBR."""
    import studio_wave4_shaders as W4SH  # type: ignore[import-not-found]
    m_steel = W4SH.build_aniso_metal_mat("Mat_P31_RangeSteel", (0.032, 0.035, 0.040), rough=0.36, aniso=0.45, ref_obj=anchor)
    if (bs_s := next((n for n in m_steel.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)) is not None:
        bs_s.inputs["Metallic"].default_value = 0.90
    m_brass = W4SH.build_aniso_metal_mat("Mat_P31_ClampBrass", (0.52, 0.36, 0.12), rough=0.26, aniso=0.48, ref_obj=anchor)
    return {
        "steel": m_steel,
        "brass": m_brass,
        "cmu": _build_porous_concrete_mat(
            "Mat_P31_CMU", anchor,
            (0.088, 0.094, 0.102), (0.132, 0.138, 0.146), (0.036, 0.040, 0.044),
            (0.88, 0.97), 0.93, 0.78, 0.0020, ao_lo=0.28,
        ),
        "spall": _build_porous_concrete_mat(
            "Mat_P31_CMU_Spall", anchor,
            (0.096, 0.101, 0.108), (0.140, 0.146, 0.152), (0.044, 0.047, 0.052),
            (0.90, 0.98), 0.94, 0.82, 0.0022, ao_lo=0.32,
        ),
        "brick": _build_kiln_terracotta_mat(
            "Mat_P31_RedBrick", anchor,
            (0.095, 0.018, 0.009), (0.148, 0.030, 0.015), (0.042, 0.011, 0.006),
            (0.86, 0.95), 0.92, 0.62, 0.0012, ao_lo=0.30,
        ),
        "clay": _build_kiln_terracotta_mat(
            "Mat_P31_FracturedClay", anchor,
            (0.072, 0.014, 0.007), (0.112, 0.023, 0.012), (0.030, 0.008, 0.004),
            (0.88, 0.97), 0.94, 0.68, 0.0013, ao_lo=0.18,
        ),
        "cut_brick": _build_cutaway_kiln_mat(
            "Mat_P31_CutawayBrick", anchor,
            (0.068, 0.016, 0.012), (0.105, 0.026, 0.018), (0.034, 0.010, 0.007),
            lift_bore=False, rough_rng=(0.80, 0.94), bmp_s=0.88, bmp_d=0.0025, ao_lo=0.36,
        ),
        "cut_clay": _build_cutaway_kiln_mat(
            "Mat_P31_CutawayClay", anchor,
            (0.062, 0.015, 0.011), (0.098, 0.024, 0.017), (0.030, 0.009, 0.007),
            lift_bore=True, rough_rng=(0.80, 0.94), bmp_s=0.90, bmp_d=0.0025, ao_lo=0.36,
        ),
        "cut_powder": _build_cutaway_kiln_mat(
            "Mat_P31_CutawayPowder", anchor,
            (0.098, 0.028, 0.018), (0.145, 0.044, 0.026), (0.056, 0.018, 0.012),
            lift_bore=False, rough_rng=(0.84, 0.96), bmp_s=0.82, bmp_d=0.0022, ao_lo=0.46,
        ),
        "powder": _build_kiln_terracotta_mat(
            "Mat_P31_CrushedPowder", anchor,
            (0.092, 0.020, 0.009), (0.135, 0.032, 0.015), (0.045, 0.011, 0.005),
            (0.93, 0.98), 0.96, 0.56, 0.0011, ao_lo=0.28,
        ),
        "mortar": _build_kiln_terracotta_mat(
            "Mat_P31_Mortar", anchor,
            (0.038, 0.018, 0.012), (0.062, 0.028, 0.018), (0.018, 0.009, 0.006),
            (0.92, 0.98), 0.95, 0.58, 0.0010, ao_lo=0.20,
        ),
        "crack": _build_kiln_terracotta_mat(
            "Mat_P31_CrackDark", anchor,
            (0.016, 0.005, 0.003), (0.032, 0.010, 0.006), (0.008, 0.003, 0.002),
            (0.94, 0.99), 0.96, 0.50, 0.0010, ao_lo=0.18,
        ),
        "cmu_dust": _build_dust_plume_mat("Mat_P31_CMUDust", (0.22, 0.225, 0.23), 0.28, anchor, n_scale=7.0, edge_pow=1.9),
        "red_dust": _build_dust_plume_mat("Mat_P31_RedClayDust", (0.135, 0.036, 0.018), 0.28, anchor, n_scale=8.5, edge_pow=2.4, single_sided=True),
        "red_dust_light": _build_dust_plume_mat("Mat_P31_RedDustSettle", (0.16, 0.042, 0.018), 0.085, anchor, n_scale=9.5, edge_pow=2.2),
    }
