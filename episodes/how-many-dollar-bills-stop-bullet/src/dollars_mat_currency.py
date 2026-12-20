"""dollars_mat_currency.py — High-Contrast Intaglio $1 Face, Unified Bowed Stack Edges + Organic Cotton/Linen Weaves, $100 Straps & Printed Confetti (<= 235 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
import dollars_contract as C
import dollars_mat_vfx as MVFX
import dollars_mat_weave as MWEAVE


def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def wire_linen_micro_bump(
    nt: Any, vec: Any, bsdf: Any, linen_maps: dict[str, Path] | None, strength: float = 0.56, ink_height: Any = None,
) -> None:
    """Add real 2K `rough_linen` normal/weave bump + optional intaglio ink relief micro-bump."""
    n_path = (linen_maps or {}).get("normal")
    base_nrm = None
    if n_path is not None and Path(n_path).is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(n_path), check_existing=True)
        tex.image.colorspace_settings.name = "Non-Color"
        tex.projection, tex.projection_blend = "BOX", 0.25
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (20.0, 20.0, 20.0)
        nt.links.new(vec, mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = strength
        nt.links.new(tex.outputs["Color"], nrm.inputs["Color"])
        base_nrm = nrm.outputs["Normal"]
    else:
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 260.0, 8.0
        nt.links.new(vec, ns.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, 0.0006
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
        base_nrm = bmp.outputs["Normal"]

    if ink_height is not None:
        ibmp = nt.nodes.new("ShaderNodeBump")
        ibmp.invert = True  # Dark intaglio ink sits slightly proud as raised copperplate ink relief
        ibmp.inputs["Strength"].default_value, ibmp.inputs["Distance"].default_value = 0.30, 0.00035
        nt.links.new(ink_height, ibmp.inputs["Height"])
        nt.links.new(base_nrm, ibmp.inputs["Normal"])
        nt.links.new(ibmp.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        nt.links.new(base_nrm, bsdf.inputs["Normal"])


def make_bill_front_mat(root: Any, front_png: Path, linen_maps: dict[str, Path] | None) -> bpy.types.Material:
    """High-contrast intaglio charcoal-green US $1 face on warm muted sage-ivory base (ZERO grazing sheen washout!)."""
    mat, nt, out = _new_mat("Mat_DollarBill_FrontFace")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ink_sock = None
    if front_png.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(front_png), check_existing=True)
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.32
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 1.22
        hsv.inputs["Value"].default_value = 0.72
        nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
        ink_sock = bw.outputs["Val"]
    else:
        bsdf.inputs["Base Color"].default_value = (0.44, 0.48, 0.36, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    bsdf.inputs["Specular IOR Level"].default_value = 0.04
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0  # Eliminates grazing white milky veil in f=28 & f=66!
    wire_linen_micro_bump(nt, MVFX.obj_vec(nt, root), bsdf, linen_maps, strength=0.46, ink_height=ink_sock)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_bill_edge_mat(
    root: Any, edge_png: Path,
    nose_keys: list[tuple[int, float]], bulge_keys: list[tuple[int, float]],
    cot_keys: list[tuple[int, float]], cot_scan: list[tuple[int, float]],
    lin_keys: list[tuple[int, float]], lin_scan: list[tuple[int, float]],
    keyframe_fn: Any,
) -> bpy.types.Material:
    """Unified 700-bill edge shader w/ seamless Gaussian bill-bowing, subtle pale sage-ivory crevices & organic cotton/linen fibers."""
    mat, nt, out = _new_mat("Mat_DollarBill_StackEdges")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    raw_vec = MVFX.obj_vec(nt, root)
    warped_vec, x_warped, z_raw, bow_mask = MWEAVE.wire_seamless_bill_bowing(nt, raw_vec)

    mx_u, mz_v = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
    mx_u.clamp, mx_u.inputs["From Min"].default_value, mx_u.inputs["From Max"].default_value = True, C.STACK_X0, C.STACK_X1
    mz_v.clamp, mz_v.inputs["From Min"].default_value, mz_v.inputs["From Max"].default_value = True, -C.BILL_HALF_H, C.BILL_HALF_H
    nt.links.new(x_warped, mx_u.inputs["Value"])
    nt.links.new(z_raw, mz_v.inputs["Value"])
    uv_c = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(mx_u.outputs["Result"], uv_c.inputs["X"])
    nt.links.new(mz_v.outputs["Result"], uv_c.inputs["Y"])

    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type, wv.bands_direction = "BANDS", "X"
    wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 420.0, 1.30
    nt.links.new(warped_vec, wv.inputs["Vector"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local = True
    ao.inputs["Distance"].default_value = 0.012
    if edge_png.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(edge_png), check_existing=True)
        nt.links.new(uv_c.outputs["Vector"], tex.inputs["Vector"])
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.12
        nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], ao.inputs["Color"])
    else:
        ao.inputs["Color"].default_value = (0.46, 0.50, 0.40, 1.0)

    # Subtle warm sage-olive micro-crevice shading ONLY inside bowed zone (ZERO jet-black zebra bars!)
    crev_w = MWEAVE._map_range(nt, wv.outputs["Fac"], 0.0, 0.35, 1.0, 0.0, smooth=True)
    crev_fac = MWEAVE._math(nt, "MULTIPLY", MWEAVE._math(nt, "MULTIPLY", bow_mask, crev_w), 0.30, clamp=True)
    cm_crev = nt.nodes.new("ShaderNodeMix")
    cm_crev.data_type, cm_crev.clamp_factor = "RGBA", True
    cm_crev.inputs[7].default_value = (0.16, 0.18, 0.13, 1.0)  # Soft warm olive-sage sheet shadow
    nt.links.new(crev_fac, cm_crev.inputs[0])
    nt.links.new(ao.outputs["Color"], cm_crev.inputs[6])
    nt.links.new(cm_crev.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.10
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.62, 0.0011
    nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    MWEAVE.wire_organic_cotton_linen_emission(
        nt, warped_vec, raw_vec, bsdf, cot_keys, cot_scan, lin_keys, lin_scan, keyframe_fn, mat,
    )
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    keyframe_fn(mat, "BulletNoseX", nose_keys)
    keyframe_fn(mat, "BulgeAmp", bulge_keys)
    return mat


def make_currency_strap_mat(root: Any, strap_png: Path) -> bpy.types.Material:
    """Authentic right-reading printed ABA blue/brown `$100` kraft-ivory paper currency strap material (LOCKED 10/10)."""
    mat, nt, out = _new_mat("Mat_Dollar_CurrencyStrap")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if strap_png.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(strap_png), check_existing=True)
        tex.extension = "REPEAT"
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.12
        nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.68, 0.63, 0.48, 1.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 180.0, 5.0
    nt.links.new(MVFX.obj_vec(nt, root), ns.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.22, 0.0005
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Specular IOR Level"].default_value = 0.12
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.24
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_confetti_mat(root: Any, front_png: Path | None) -> bpy.types.Material:
    """Muted printed sage-ivory US $1 confetti shreds (tamed albedo/specular so f=175 bench shreds NEVER blow out white!)."""
    mat, nt, out = _new_mat("Mat_Dollar_ConfettiShred")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if front_png is not None and front_png.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(front_png), check_existing=True)
        tex.extension = "REPEAT"
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.inputs["Gamma"].default_value = 1.48
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 1.28
        hsv.inputs["Value"].default_value = 0.54
        nt.links.new(tex.outputs["Color"], gam.inputs["Color"])
        nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.32, 0.36, 0.26, 1.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 160.0, 6.0
    nt.links.new(MVFX.obj_vec(nt, root), ns.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.32, 0.0007
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.94
    bsdf.inputs["Specular IOR Level"].default_value = 0.03
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat
