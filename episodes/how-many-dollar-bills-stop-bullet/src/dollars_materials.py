"""dollars_materials.py — Day-1 Cinema PBR Walnut, Steel, Bullet Copper/Lead, Currency & Live 100..700 Scale (<= 205 lines)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0  # noqa: E402
import dollars_contract as C  # noqa: E402
import dollars_mat_bullet as MBUL  # noqa: E402
import dollars_mat_currency as MCUR  # noqa: E402
import dollars_mat_vfx as MVFX  # noqa: E402
import studio_animation as SA  # noqa: E402


def _fetch_pbr(kind: str, asset_id: str, res: str = "2k") -> dict[str, Path] | None:
    try:
        return cc0.fetch_polyhaven_pbr(asset_id, res=res) if kind == "ph" else cc0.fetch_ambientcg_pbr(asset_id, res=res)
    except Exception:  # noqa: BLE001
        return None


def _keyframe_node_val(mat: bpy.types.Material, node_name: str, keys: list[tuple[int, float]]) -> None:
    nt = mat.node_tree
    nd = nt.nodes.get(node_name)
    if nd is None:
        return
    for fr, val in keys:
        nd.outputs[0].default_value = float(val)
        nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            if hasattr(fc, "update"):
                fc.update()


def _make_pbr_metal(
    name: str, maps: dict[str, Path] | None, root: Any, scale: float,
    tint: tuple[float, float, float, float], metallic: float, rough_mult: float, aniso: float = 0.50,
) -> bpy.types.Material:
    if maps:
        mat = cc0.build_pbr_material(
            name, maps, scale=scale, box_projection=True, box_blend=0.25,
            normal_strength=0.60, roughness_mult=rough_mult, tint_rgba=tint, coord_object=root,
        )
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            for lk in list(bsdf.inputs["Metallic"].links):
                mat.node_tree.links.remove(lk)
            bsdf.inputs["Metallic"].default_value = metallic
            if "Anisotropic" in bsdf.inputs:
                bsdf.inputs["Anisotropic"].default_value = aniso
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = min(0.85, 0.26 * rough_mult)
    return mat


def _make_walnut_bench_mat(maps: dict[str, Path] | None, root: Any) -> bpy.types.Material:
    """Natural warm oiled American walnut bench (desaturated Sat 0.76, Roughness 0.48-0.58 grain variation, Coat 0.0)."""
    tint = (0.26, 0.175, 0.105, 1.0)
    if maps:
        mat = cc0.build_pbr_material(
            "Mat_Walnut_BallisticBench", maps, scale=1.45, box_projection=True, box_blend=0.25,
            normal_strength=0.62, roughness_mult=1.0, tint_rgba=tint, coord_object=root,
        )
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if bsdf.inputs["Base Color"].is_linked:
                prev_c = bsdf.inputs["Base Color"].links[0].from_socket
                hsv, gam = nt.nodes.new("ShaderNodeHueSaturation"), nt.nodes.new("ShaderNodeGamma")
                hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.505, 0.76, 0.92
                gam.inputs["Gamma"].default_value = 1.08
                nt.links.new(prev_c, hsv.inputs["Color"])
                nt.links.new(hsv.outputs["Color"], gam.inputs["Color"])
                nt.links.new(gam.outputs["Color"], bsdf.inputs["Base Color"])
            if bsdf.inputs["Roughness"].is_linked:
                prev_r = bsdf.inputs["Roughness"].links[0].from_socket
                mr = nt.nodes.new("ShaderNodeMapRange")
                mr.clamp, mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = True, 0.15, 0.85
                mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.48, 0.58
                nt.links.new(prev_r, mr.inputs["Value"])
                nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
            else:
                bsdf.inputs["Roughness"].default_value = 0.53
            bsdf.inputs["Specular IOR Level"].default_value = 0.28
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.0
        return mat
    mat = bpy.data.materials.new("Mat_Walnut_BallisticBench")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = (0.12, 0.078, 0.046, 1.0), 0.53, 0.28
    return mat


def _make_scale_mark_mat(bill_num: int) -> bpy.types.Material:
    """Per-mark etched steel material synced strictly to `int(bullet_bill_depth // 100) * 100`; `600` gold at `f=1326+`."""
    mat = bpy.data.materials.new(f"Mat_DepthScale_{bill_num}")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, bsdf, v = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeValue")
    v.name, v.label, v.outputs[0].default_value = "ScaleGlow", "ScaleGlow", 0.0
    is_600 = (bill_num == 600)
    lit_col = (0.96, 0.64, 0.14, 1.0) if is_600 else (0.42, 0.72, 0.82, 1.0)
    emit_rgb = (1.00, 0.60, 0.06, 1.0) if is_600 else (0.44, 0.86, 1.00, 1.0)
    emit_max = 5.4 if is_600 else 1.75
    cm = nt.nodes.new("ShaderNodeMix")
    cm.data_type, cm.clamp_factor = "RGBA", True
    cm.inputs[6].default_value, cm.inputs[7].default_value = (0.025, 0.028, 0.032, 1.0), lit_col
    nt.links.new(v.outputs[0], cm.inputs[0])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["Emission Color"].default_value = 0.28, 0.52, emit_rgb
    em_m = nt.nodes.new("ShaderNodeMath")
    em_m.operation, em_m.inputs[1].default_value = "MULTIPLY", emit_max
    nt.links.new(v.outputs[0], em_m.inputs[0])
    nt.links.new(em_m.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if bill_num < 700:
        fp = C.scale_pass_frame(bill_num)
        _keyframe_node_val(mat, "ScaleGlow", [(1, 0.0), (max(2, fp - 1), 0.0), (min(C.TOTAL_FRAMES, fp + 8), 1.0), (C.TOTAL_FRAMES, 1.0)])
    return mat


def _make_simple_pbr(name: str, rgba: tuple[float, float, float, float], metal: float, rough: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def build_materials(local_roots: dict[str, Any]) -> dict[str, bpy.types.Material]:
    """Assemble all V6 PBR, currency, hair-thin cotton/linen weave, scuffed copper/lead & shredded paper cavity materials."""
    walnut_maps = _fetch_pbr("ph", C.ASSET_IDS["pbr_walnut"]) or _fetch_pbr("acg", C.ASSET_IDS["pbr_walnut_alt"])
    steel_maps = _fetch_pbr("acg", C.ASSET_IDS["pbr_steel"])
    gun_maps = _fetch_pbr("acg", C.ASSET_IDS["pbr_gunmetal"])
    cop_maps = _fetch_pbr("acg", C.ASSET_IDS["pbr_copper"])
    linen_maps = _fetch_pbr("ph", C.ASSET_IDS["pbr_linen"])

    front_png = _ASSETS_DIR / C.ASSET_IDS["bill_front_png"]
    edge_png = _ASSETS_DIR / C.ASSET_IDS["bill_edge_png"]
    strap_png = _ASSETS_DIR / C.ASSET_IDS["bill_strap_png"]

    sample_fs = sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 6)) + [259, 354, 360, 415, 470, 472, 515, 565, 580, 625, 740, 890, 1020, 1325, 1326, 1340, 1465, C.TOTAL_FRAMES]))
    cot_keys = [(f, C.fiber_highlight_weights(float(f))["cotton"]) for f in sample_fs]
    lin_keys = [(f, C.fiber_highlight_weights(float(f))["linen"]) for f in sample_fs]
    cot_scan = [(f, C.weave_scan_x(float(f), "cotton")) for f in sample_fs]
    lin_scan = [(f, C.weave_scan_x(float(f), "linen")) for f in sample_fs]
    wrp_keys = [(f, C.fiber_highlight_weights(float(f))["wrap"]) for f in sample_fs]
    nose_keys = [(f, min(C.X_STOP_600, C.bullet_nose_x(float(f)))) for f in sample_fs]
    bulge_keys = [(f, C.bill_compression_bulge(float(f))) for f in sample_fs]

    mats: dict[str, bpy.types.Material] = {
        "walnut_bench": _make_walnut_bench_mat(walnut_maps, local_roots["bench"]),
        "clamp_steel": _make_pbr_metal("Mat_Clamp_BrushedSteel", steel_maps, local_roots["clamp"], 3.5, (0.68, 0.71, 0.74, 1.0), 0.94, 0.80, 0.56),
        "clamp_gunmetal": _make_pbr_metal("Mat_Clamp_Gunmetal", gun_maps, local_roots["clamp"], 4.2, (0.20, 0.22, 0.25, 1.0), 0.92, 0.78, 0.45),
        "brand_plate": _make_simple_pbr("Mat_Brand_BackingPlate", (0.055, 0.062, 0.072, 1.0), 0.82, 0.42),
        "brand_stencil": _make_simple_pbr("Mat_Brand_MatteSilver", (0.76, 0.78, 0.80, 1.0), 0.74, 0.38),
        "scale_rail": _make_pbr_metal("Mat_DepthScale_Rail", steel_maps, local_roots["clamp"], 4.5, (0.76, 0.79, 0.82, 1.0), 0.92, 0.68, 0.55),
        "scale_etch": _make_simple_pbr("Mat_DepthScale_Etch", (0.025, 0.028, 0.032, 1.0), 0.20, 0.58),
        "bill_front": MCUR.make_bill_front_mat(local_roots["bills"], front_png, linen_maps),
        "bill_edge": MCUR.make_bill_edge_mat(
            local_roots["bills"], edge_png, nose_keys, bulge_keys, cot_keys, cot_scan, lin_keys, lin_scan, _keyframe_node_val,
        ),
        "bill_strap": MCUR.make_currency_strap_mat(local_roots["bills"], strap_png),
        "bullet_copper": MBUL.make_rifled_copper_mat(cop_maps, local_roots["bullet"], _make_pbr_metal),
        "bullet_copper_peel": MBUL.make_peeled_copper_mat(cop_maps, local_roots["bullet"], _make_pbr_metal),
        "bullet_lead": MBUL.make_oxidized_lead_mat(local_roots["bullet"]),
        "bullet_lead_core": MBUL.make_scuffed_lead_core_mat(local_roots["bullet"]),
        "mach_slipstream": MVFX.make_mach_slipstream_mat(local_roots["bullet"]),
        "agx_spark": MVFX.make_agx_spark_mat(local_roots["vfx"]),
        "wrap_fiber": MVFX.make_wrap_fiber_mat(local_roots["vfx"], wrp_keys, _keyframe_node_val),
        "cavity_fray": MVFX.make_cavity_fray_mat(local_roots["bills"]),
        "entry_crater_fray": MVFX.make_entry_crater_fray_mat(local_roots["bills"]),
        "entry_scorch": MVFX.make_entry_scorch_mat(local_roots["bills"]),
        "micro_lint": MVFX.make_micro_lint_mat(local_roots["vfx"]),
        "confetti_shred": MCUR.make_confetti_mat(local_roots["vfx"], front_png),
    }
    for b_num in range(100, 701, 100):
        mats[f"scale_{b_num}"] = _make_scale_mark_mat(b_num)
    return mats
