"""armor_materials.py — V4 Dark Burnished Gothic Steel, Quilted Linen, Saddle Leather, Ironwood & Cortical Bone (<= 330 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import armor_contract as C  # noqa: E402
import armor_mat_vfx as MV  # noqa: E402
import armor_shader_ops as SO  # noqa: E402
import cc0_assets as cc0  # noqa: E402


def _try_pbr_mat(
    name: str, asset_id: str, scale: float, tint: tuple[float, float, float, float] | None,
    rough_mul: float, root: Any, normal_s: float = 0.45, bump_s: float = 0.06, bump_d: float = 0.0003,
) -> Any | None:
    try:
        maps = cc0.fetch_ambientcg_pbr(asset_id, res="2K-JPG")
        if maps:
            mat = cc0.build_pbr_material(
                name, maps, scale=scale, box_projection=True, box_blend=0.25,
                normal_strength=normal_s, roughness_mult=rough_mul, tint_rgba=tint, coord_object=root,
            )
            for n in mat.node_tree.nodes:
                if n.type == "BUMP":
                    n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = bump_s, bump_d
            return mat
    except Exception as exc:  # noqa: BLE001
        print(f"[armor_materials] PBR fallback for {name} ({asset_id}): {exc}", flush=True)
    return None


def _ensure_bsdf(mat: Any) -> tuple[Any, Any, Any]:
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None:
        nt.nodes.clear()
        out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return nt, bsdf, out


def _remap_roughness(nt: Any, bsdf: Any, r_min: float, r_max: float) -> None:
    r_in = bsdf.inputs["Roughness"]
    if not r_in.is_linked:
        r_in.default_value = 0.5 * (r_min + r_max)
        return
    src = r_in.links[0].from_socket
    nt.links.remove(r_in.links[0])
    nt.links.new(SO.map_range(nt, src, 0.15, 0.85, r_min, r_max), r_in)


def _normalize_tex_bw(nt: Any, bc_in: Any, f0: float, f1: float, t0: float, t1: float, fallback_vec: Any, fb_scale: float) -> Any:
    if bc_in.is_linked:
        src = bc_in.links[0].from_socket
        nt.links.remove(bc_in.links[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(src, bw.inputs["Color"])
        return SO.map_range(nt, bw.outputs["Val"], f0, f1, t0, t1)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = fb_scale, 6.0
    nt.links.new(fallback_vec, ns.inputs["Vector"])
    return SO.map_range(nt, ns.outputs["Fac"], 0.25, 0.78, t0, t1)


def _build_breastplate_steel_mat(name: str, plate_root: Any, allow_xray: bool, allow_shock: bool) -> tuple[Any, dict[str, Any]]:
    """Dark oil-quenched medium-carbon steel (`0.095..0.190`, `Met 0.96, Rough 0.24-0.38, bump 0.18`) + surface shockwave."""
    mat = _try_pbr_mat(name, C.ASSET_IDS["pbr_steel"], 3.8, None, 1.0, plate_root, normal_s=0.48, bump_s=0.075) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf, out = _ensure_bsdf(mat)
    vec = SO.obj_vec(nt, plate_root)
    ryz = SO.radial_yz_dist(nt, vec)

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 44.0, 5.0
    nt.links.new(vec, ns.inputs["Vector"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value, vor.inputs["Smoothness"].default_value = 26.0, 0.55
    nt.links.new(vec, vor.inputs["Vector"])
    hb = nt.nodes.new("ShaderNodeBump")
    hb.inputs["Strength"].default_value, hb.inputs["Distance"].default_value = 0.18, 0.00050
    nt.links.new(SO.mix_node(nt, "FLOAT", 0.48, ns.outputs["Fac"], vor.outputs["Distance"]), hb.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, hb.inputs["Normal"])
    nt.links.new(hb.outputs["Normal"], bsdf.inputs["Normal"])

    _remap_roughness(nt, bsdf, 0.24, 0.38)
    SO.set_bsdf(bsdf, (("Metallic", 0.96), ("Anisotropic", 0.45), ("Coat Weight", 0.05), ("Coat Roughness", 0.20), ("Emission Strength", 0.0)))

    v_dent = nt.nodes.new("ShaderNodeValue")
    v_dent.name, v_dent.outputs[0].default_value = "DentSmear", 0.0
    sep_d = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep_d.inputs["Vector"])
    r_safe = SO.math_node(nt, "MAXIMUM", ryz, 0.002)
    c_rad = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(SO.math_node(nt, "DIVIDE", sep_d.outputs["Y"], r_safe), c_rad.inputs["X"])
    nt.links.new(SO.math_node(nt, "DIVIDE", sep_d.outputs["Z"], r_safe), c_rad.inputs["Y"])
    nt.links.new(SO.math_node(nt, "MULTIPLY", ryz, 5.5), c_rad.inputs["Z"])
    ns_scuff = nt.nodes.new("ShaderNodeTexNoise")
    ns_scuff.inputs["Scale"].default_value, ns_scuff.inputs["Detail"].default_value, ns_scuff.inputs["Roughness"].default_value = 140.0, 6.0, 0.72
    nt.links.new(c_rad.outputs["Vector"], ns_scuff.inputs["Vector"])

    # High-freq radial impact-scuff micro-bump strictly inside proof dent (ryz < 0.022)
    dent_in_m = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, ryz, 0.001, 0.022, 1.0, 0.0, smooth=True), v_dent.outputs[0], True)
    scuff_b = nt.nodes.new("ShaderNodeBump")
    scuff_b.inputs["Strength"].default_value, scuff_b.inputs["Distance"].default_value = 0.28, 0.00045
    nt.links.new(SO.math_node(nt, "MULTIPLY", ns_scuff.outputs["Fac"], dent_in_m, True), scuff_b.inputs["Height"])
    nt.links.new(hb.outputs["Normal"], scuff_b.inputs["Normal"])
    nt.links.new(scuff_b.outputs["Normal"], bsdf.inputs["Normal"])

    bc_in = bsdf.inputs["Base Color"]
    src_l = _normalize_tex_bw(nt, bc_in, 0.18, 0.42, 0.0, 1.0, vec, 42.0)
    steel_col = SO.mix_node(nt, "RGBA", src_l, (0.095, 0.105, 0.125, 1.0), (0.155, 0.168, 0.190, 1.0))
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.032
    nt.links.new(steel_col, ao.inputs["Color"])
    steel_ao = SO.mix_node(nt, "RGBA", SO.map_range(nt, ao.outputs["AO"], 0.28, 1.0, 0.34, 1.0), (0.026, 0.030, 0.036, 1.0), ao.outputs["Color"])
    crater = SO.math_node(nt, "MULTIPLY", dent_in_m, SO.map_range(nt, ns_scuff.outputs["Fac"], 0.28, 0.78, 0.28, 1.0), True)
    smear_col = SO.mix_node(nt, "RGBA", ns_scuff.outputs["Fac"], (0.30, 0.14, 0.05, 1.0), (0.58, 0.25, 0.08, 1.0))
    nt.links.new(SO.mix_node(nt, "RGBA", SO.math_node(nt, "MULTIPLY", crater, 0.62, True), steel_ao, smear_col), bc_in)

    vals: dict[str, Any] = {"dent_smear": v_dent}
    if allow_shock:
        vals["ripple_prog"], vals["ripple_int"] = SO.wire_steel_shockwave(nt, bsdf, vec, ryz)
    if allow_xray:
        v_xr = nt.nodes.new("ShaderNodeValue")
        v_xr.name, v_xr.outputs[0].default_value = "PlateXRay", 0.0
        vals["xray_win"] = v_xr
        SO.wire_xray_window(nt, bsdf.outputs["BSDF"], out, vec, ryz, v_xr, r0=0.078, r1=0.158, max_tr=0.95, keep_dent_ring=True, cy=-0.036, cz=0.010)
    return mat, vals


def _build_gambeson_mat(torso_root: Any) -> tuple[Any, Any]:
    """True cylindrical diamond-quilted dark charcoal-umber linen (`s=atan2(Y,0.13-X)*0.145`, `Fabric026` scale 15, `0.25..0.75`)."""
    mat = _try_pbr_mat("Mat_AR_Gambeson", C.ASSET_IDS["pbr_gambeson"], 15.0, None, 1.0, torso_root, normal_s=0.58, bump_s=0.12, bump_d=0.00045) or bpy.data.materials.new("Mat_AR_Gambeson")
    mat.use_nodes = True
    nt, bsdf, out = _ensure_bsdf(mat)
    vec = SO.obj_vec(nt, torso_root)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vec, sep.inputs["Vector"])

    dx_cyl = SO.math_node(nt, "SUBTRACT", 0.13, sep.outputs["X"])
    s_arc = SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "ARCTAN2", sep.outputs["Y"], dx_cyl), 0.145)
    d1 = SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SINE", SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "ADD", s_arc, sep.outputs["Z"]), 68.9655)))
    d2 = SO.math_node(nt, "ABSOLUTE", SO.math_node(nt, "SINE", SO.math_node(nt, "MULTIPLY", SO.math_node(nt, "SUBTRACT", s_arc, sep.outputs["Z"]), 68.9655)))
    quilt_puff = SO.math_node(nt, "POWER", SO.math_node(nt, "MULTIPLY", d1, d2, True), 0.45, True)
    stitch_seam = SO.map_range(nt, SO.math_node(nt, "MINIMUM", d1, d2, True), 0.0, 0.16, 0.22, 1.0, smooth=True)

    bc_in = bsdf.inputs["Base Color"]
    weave_bw = _normalize_tex_bw(nt, bc_in, 0.25, 0.75, 0.35, 1.0, vec, 110.0)
    weave_rgb = SO.mix_node(nt, "RGBA", SO.math_node(nt, "MULTIPLY", weave_bw, stitch_seam, True), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0))
    nt.links.new(SO.mul_rgba(nt, weave_rgb, (0.022, 0.017, 0.013, 1.0), fac=1.0, name="GambesonDarkMul"), bc_in)

    qb = nt.nodes.new("ShaderNodeBump")
    qb.inputs["Strength"].default_value, qb.inputs["Distance"].default_value = 0.48, 0.0024
    nt.links.new(SO.math_node(nt, "MULTIPLY", quilt_puff, stitch_seam, True), qb.inputs["Height"])
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, qb.inputs["Normal"])
    nt.links.new(qb.outputs["Normal"], bsdf.inputs["Normal"])

    _remap_roughness(nt, bsdf, 0.88, 0.96)
    SO.set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.06), ("Sheen Weight", 0.10), ("Sheen Roughness", 0.76), ("Sheen Tint", (0.04, 0.03, 0.025, 1.0)), ("Emission Strength", 0.0)))
    v_xr = nt.nodes.new("ShaderNodeValue")
    v_xr.name, v_xr.outputs[0].default_value = "GambesonXRay", 0.0
    SO.wire_xray_window(nt, bsdf.outputs["BSDF"], out, vec, SO.radial_yz_dist(nt, vec), v_xr, r0=0.114, r1=0.192, max_tr=0.995, front_x0=0.088, front_x1=0.112, cy=-0.036, cz=0.010, darken_border=True)
    return mat, v_xr


def _build_dark_pbr_mul(
    name: str, asset_id: str, scale: float, root: Any, f0: float, f1: float, t0: float,
    mul_rgba_col: tuple[float, float, float, float], mul_name: str,
    r_lo: float, r_hi: float, spec: float, bump_s: float, bump_d: float,
    normal_s: float = 0.70, rough_from_grain: bool = False,
) -> Any:
    """PBR material explicitly multiplied through `Mix(RGBA, MULTIPLY, fac=1.0)` for rich dark saddle leather / charred oak."""
    mat = _try_pbr_mat(name, asset_id, scale, None, 1.0, root, normal_s=normal_s, bump_s=bump_s, bump_d=bump_d) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf, _ = _ensure_bsdf(mat)
    vec = SO.obj_vec(nt, root)
    bw = _normalize_tex_bw(nt, bsdf.inputs["Base Color"], f0, f1, t0, 1.0, vec, 40.0)
    rgb = SO.mix_node(nt, "RGBA", bw, (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0))
    nt.links.new(SO.mul_rgba(nt, rgb, mul_rgba_col, fac=1.0, name=mul_name), bsdf.inputs["Base Color"])
    if rough_from_grain:
        r_in = bsdf.inputs["Roughness"]
        while r_in.is_linked:
            nt.links.remove(r_in.links[0])
        nt.links.new(SO.map_range(nt, bw, t0, 1.0, r_hi, r_lo), r_in)
    else:
        _remap_roughness(nt, bsdf, r_lo, r_hi)
    SO.set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", spec), ("Sheen Weight", 0.0), ("Sheen Tint", (0.08, 0.05, 0.03, 1.0)), ("Emission Strength", 0.0)))
    return mat


def _build_copper_rifled_mat(is_petal: bool) -> tuple[Any, Any]:
    mat = bpy.data.materials.new("Mat_AR_Copper_Petal" if is_petal else "Mat_AR_Copper_FMJ")
    mat.use_nodes = True
    nt, bsdf, _ = _ensure_bsdf(mat)
    tc, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ang = SO.math_node(nt, "ARCTAN2", sep.outputs["Y"], sep.outputs["Z"])
    twist = SO.math_node(nt, "ADD", ang, SO.math_node(nt, "MULTIPLY", sep.outputs["X"], 24.0))
    grooves = SO.map_range(nt, SO.math_node(nt, "SINE", SO.math_node(nt, "MULTIPLY", twist, 6.0)), -0.15, 0.75, 0.0, 1.0)
    rifling = SO.math_node(nt, "MULTIPLY", grooves, SO.map_range(nt, sep.outputs["X"], -0.0055, -0.0032, 1.0, 0.0), True)
    v_ctrl = nt.nodes.new("ShaderNodeValue")
    v_ctrl.name, v_ctrl.outputs[0].default_value = ("PetalGlow" if is_petal else "BulletSmear"), 0.0
    c_lo, c_hi = ((0.64, 0.23, 0.09, 1.0), (0.78, 0.31, 0.13, 1.0)) if is_petal else ((0.76, 0.31, 0.10, 1.0), (0.94, 0.46, 0.16, 1.0))
    nt.links.new(SO.mix_node(nt, "RGBA", rifling, c_lo, c_hi), bsdf.inputs["Base Color"])
    nt.links.new(SO.map_range(nt, rifling, 0.0, 1.0, 0.18, 0.28), bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.24, 0.00024
    nt.links.new(rifling, bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    SO.set_bsdf(bsdf, (("Metallic", 0.96), ("Anisotropic", 0.50)))
    if is_petal:
        rim_m = SO.math_node(nt, "MULTIPLY", SO.map_range(nt, SO.radial_yz_dist(nt, tc.outputs["Object"]), 0.0076, 0.0130, 0.0, 1.0), v_ctrl.outputs[0], True)
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.34, 0.010, 1.0)
        nt.links.new(SO.math_node(nt, "MULTIPLY", rim_m, 1.6), bsdf.inputs["Emission Strength"])
    return mat, v_ctrl


def _build_simple_metal(
    name: str, rgba: tuple[float, float, float, float], rough: float, met: float, root: Any,
    bump_s: float = 0.07, bump_scale: float = 95.0, aniso: float = 0.38,
) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf, _ = _ensure_bsdf(mat)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = bump_scale, 6.0
    nt.links.new(SO.obj_vec(nt, root), ns.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = bump_s, 0.00032
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    SO.set_bsdf(bsdf, (("Base Color", rgba), ("Metallic", met), ("Roughness", rough), ("Anisotropic", aniso), ("Emission Strength", 0.0)))
    return mat


def _build_bone_pbr(
    name: str, col_lo: tuple[float, float, float, float], col_hi: tuple[float, float, float, float],
    crev_col: tuple[float, float, float, float], rough: float, sss: float, sss_rad: tuple[float, float, float],
    torso_root: Any, glow_strength: float, pore_scale: float = 135.0, ao_dist: float = 0.045,
) -> tuple[Any, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt, bsdf, _ = _ensure_bsdf(mat)
    vec = SO.obj_vec(nt, torso_root)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = pore_scale, 7.0
    nt.links.new(vec, ns.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = ao_dist
    nt.links.new(SO.mix_node(nt, "RGBA", ns.outputs["Fac"], col_lo, col_hi), ao.inputs["Color"])
    nt.links.new(SO.mix_node(nt, "RGBA", SO.map_range(nt, ao.outputs["AO"], 0.22, 0.96, 0.10, 1.0), crev_col, ao.outputs["Color"]), bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.14, 0.00030
    nt.links.new(ns.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    SO.set_bsdf(bsdf, (("Roughness", rough), ("Subsurface Weight", sss), ("Subsurface Scale", 0.004), ("Subsurface Radius", sss_rad), ("Specular IOR Level", 0.24)))
    v_crack, v_b3 = nt.nodes.new("ShaderNodeValue"), nt.nodes.new("ShaderNodeValue")
    v_crack.name, v_crack.outputs[0].default_value = "RibCrackProg", 0.0
    v_b3.name, v_b3.outputs[0].default_value = "Beat3CrimsonFac", 0.0
    if glow_strength > 0.0:
        SO.wire_bone_fracture_glow(nt, bsdf, vec, v_crack, v_b3, strength=glow_strength)
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat, v_crack, v_b3


def _build_stone_wall_mat(env_root: Any) -> Any:
    mat = _try_pbr_mat("Mat_AR_Armory_Stone", C.ASSET_IDS["pbr_stone"], 3.2, (0.42, 0.39, 0.36, 1.0), 1.0, env_root, normal_s=0.55, bump_s=0.10, bump_d=0.0006) or bpy.data.materials.new("Mat_AR_Armory_Stone")
    mat.use_nodes = True
    nt, bsdf, _ = _ensure_bsdf(mat)
    if bsdf.inputs["Base Color"].is_linked:
        src = bsdf.inputs["Base Color"].links[0].from_socket
        nt.links.remove(bsdf.inputs["Base Color"].links[0])
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.5, 0.18, 2.0
        nt.links.new(src, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    _remap_roughness(nt, bsdf, 0.80, 0.90)
    SO.set_bsdf(bsdf, (("Metallic", 0.0), ("Specular IOR Level", 0.18), ("Emission Strength", 0.0)))
    return mat


def build_materials(roots: dict[str, Any]) -> dict[str, Any]:
    """Build all V7 dark oil-quenched steel, cylindrical quilted linen, saddle leather, charred ironwood & anatomical bone materials."""
    plate_intact, plate_vals = _build_breastplate_steel_mat("Mat_AR_Breastplate_Steel", roots["plate"], allow_xray=True, allow_shock=True)
    plate_cut, cut_vals = _build_breastplate_steel_mat("Mat_AR_Breastplate_Cut", roots["plate"], allow_xray=False, allow_shock=False)
    gambeson, v_gamb_xr = _build_gambeson_mat(roots["torso"])
    leather = _build_dark_pbr_mul("Mat_AR_Leather_Strap", C.ASSET_IDS["pbr_leather"], 5.5, roots["plate"], 0.0004, 0.0075, 0.45, (0.032, 0.014, 0.006, 1.0), "LeatherDarkMul", 0.45, 0.62, 0.22, 0.14, 0.0005)
    bench = _build_dark_pbr_mul("Mat_AR_Armory_Bench", C.ASSET_IDS["pbr_bench_wood"], 2.6, roots["env"], 0.06, 0.46, 0.15, (0.055, 0.032, 0.018, 1.0), "IronwoodDarkMul", 0.46, 0.86, 0.26, 0.65, 0.0040, normal_s=1.20, rough_from_grain=True)
    copper_fmj, v_smear = _build_copper_rifled_mat(is_petal=False)
    copper_petal, v_petal_glow = _build_copper_rifled_mat(is_petal=True)
    gel_torso, v_torso_xr = MV.build_ballistic_gel_torso_mat(roots["torso"])
    impact_flash, v_flash_i = MV.build_impact_flash_core_mat()
    trauma_wave, v_trauma = MV.build_trauma_wave_mat()

    rib_ivory, v_rc_bone, v_b3_bone = _build_bone_pbr("Mat_AR_Rib_Ivory", (0.24, 0.19, 0.12, 1.0), (0.36, 0.29, 0.20, 1.0), (0.036, 0.026, 0.017, 1.0), 0.50, 0.07, (0.58, 0.45, 0.30), roots["torso"], 1.8)
    rib_shard, _, _ = _build_bone_pbr("Mat_AR_Rib_Shard", (0.24, 0.19, 0.12, 1.0), (0.35, 0.28, 0.19, 1.0), (0.036, 0.026, 0.017, 1.0), 0.50, 0.06, (0.58, 0.45, 0.30), roots["torso"], 0.0)
    rib_cart, v_rc_cart, _ = _build_bone_pbr("Mat_AR_Rib_Cartilage", (0.055, 0.095, 0.135, 1.0), (0.095, 0.145, 0.190, 1.0), (0.015, 0.026, 0.040, 1.0), 0.44, 0.18, (0.28, 0.48, 0.64), roots["torso"], 0.0, 85.0, ao_dist=0.05)
    bone_marrow, v_rc_marrow, v_b3_marrow = MV.build_bone_marrow_mat(roots["torso"])

    stand_steel = _try_pbr_mat("Mat_AR_Stand_Steel", C.ASSET_IDS["pbr_stand_steel"], 3.4, None, 1.0, roots["stand"], bump_s=0.10)
    if stand_steel is None:
        stand_steel = _build_simple_metal("Mat_AR_Stand_Steel", (0.035, 0.038, 0.044, 1.0), 0.56, 0.80, roots["stand"])
    else:
        nt_s, bs_s, _ = _ensure_bsdf(stand_steel)
        sbw = _normalize_tex_bw(nt_s, bs_s.inputs["Base Color"], 0.14, 0.36, 0.0, 1.0, SO.obj_vec(nt_s, roots["stand"]), 40.0)
        nt_s.links.new(SO.mix_node(nt_s, "RGBA", sbw, (0.025, 0.028, 0.033, 1.0), (0.045, 0.048, 0.055, 1.0)), bs_s.inputs["Base Color"])
        _remap_roughness(nt_s, bs_s, 0.50, 0.64)
        SO.set_bsdf(bs_s, (("Metallic", 0.80), ("Emission Strength", 0.0)))

    return {
        "plate_intact": plate_intact, "plate_cut": plate_cut,
        "plate_edge": _build_simple_metal("Mat_AR_Cutaway_Edge", (0.32, 0.35, 0.40, 1.0), 0.22, 0.96, roots["plate"]),
        "impact_flash": impact_flash, "stand_steel": stand_steel,
        "brand_plaque": _build_simple_metal("Mat_AR_Brand_Plaque", (0.032, 0.035, 0.040, 1.0), 0.66, 0.72, roots["stand"], bump_s=0.05, aniso=0.15),
        "brand_silver": _build_simple_metal("Mat_AR_Brand_Silver", (0.58, 0.60, 0.63, 1.0), 0.38, 0.80, roots["stand"], bump_s=0.04, aniso=0.30),
        "buckle_brass": _build_simple_metal("Mat_AR_Buckle_Brass", (0.36, 0.24, 0.08, 1.0), 0.36, 0.92, roots["plate"], bump_s=0.10),
        "leather_strap": leather, "gambeson": gambeson, "gambeson_core": MV.build_gambeson_core_mat(roots["torso"]),
        "armory_stone": _build_stone_wall_mat(roots["env"]), "armory_bench": bench, "copper_fmj": copper_fmj, "copper_petal": copper_petal,
        "lead_base": _build_simple_metal("Mat_AR_Lead_Base", (0.035, 0.037, 0.042, 1.0), 0.66, 0.72, roots["bullet"], bump_s=0.16, bump_scale=145.0, aniso=0.08),
        "lead_smashed": _build_simple_metal("Mat_AR_Lead_Smashed", (0.035, 0.037, 0.042, 1.0), 0.58, 0.72, roots["bullet"], bump_s=0.28, bump_scale=125.0, aniso=0.12),
        "gel_torso": gel_torso, "rib_ivory": rib_ivory, "rib_shard": rib_shard, "rib_cartilage": rib_cart, "bone_marrow": bone_marrow,
        "spark_streak": MV.build_spark_streak_mat(), "trail_ember": MV.build_trail_ember_mat(),
        "mach_wake": MV.build_mach_wake_mat(roots["bullet"]), "gunsmoke_wisp": MV.build_gunsmoke_wisp_mat(roots["bullet"]), "trauma_wave": trauma_wave,
        "val_nodes": {
            "plate_dent_smear": plate_vals["dent_smear"], "plate_xray_win": plate_vals["xray_win"],
            "cut_dent_smear": cut_vals["dent_smear"], "ripple_prog": plate_vals["ripple_prog"],
            "ripple_int": plate_vals["ripple_int"], "flash_core_int": v_flash_i, "gambeson_xray_win": v_gamb_xr,
            "bullet_smear": v_smear, "petal_glow": v_petal_glow, "torso_xray": v_torso_xr, "trauma_int": v_trauma,
            "rib_crack_nodes": (v_rc_bone, v_rc_cart, v_rc_marrow), "b3_crimson_nodes": (v_b3_bone, v_b3_marrow),
        },
    }
