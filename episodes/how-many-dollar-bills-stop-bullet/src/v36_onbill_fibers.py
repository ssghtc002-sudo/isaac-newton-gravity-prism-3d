"""v36_onbill_fibers.py — V37 Circular Glowing X-Ray Scan Lens on Real $1 Bill + Cotton vs Linen Contrast (<= 350 lines, Blender 5.3.0)."""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_ASSETS_DIR = _EP_SRC.parent / "assets"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))

import dollars_mat_vfx as MVFX  # noqa: E402
import studio_animation as SA  # noqa: E402
try:
    import v36_contract as C  # type: ignore[import-not-found]  # noqa: E402
except ImportError:
    import v35_contract as C  # noqa: E402

# Real US $1 bill dimensions facing -Y (X=width, Z=height) + tightened circular X-ray scan lens (12.6mm fits 100% inside 9:16!)
_BILL_W_X, _BILL_H_Z = 0.1560, 0.0663
_BASE_Y_OFF, _INK_Y_OFF, _RING_Y_OFF = 0.0048, -0.0021, -0.0024
_LENS_R_IN, _LENS_R_OUT, _LENS_R_MID = 0.0119, 0.0131, 0.0126
_FIB_X_LIM, _FIB_Z_LIM, _FIB_Y_MIN, _FIB_Y_MAX = 0.0680, 0.0290, 0.0008, 0.0036
_VIS_WINDOW = (518, 624)

def _clamp(v: float, lo: float, hi: float) -> float: return lo if v < lo else (hi if v > hi else v)
def _resolve_root(lr: Any) -> Any: return (lr.get("bills") or lr.get("stage")) if isinstance(lr, dict) else lr
def _as_list(val: Any) -> list[Any]: return [] if val is None else (list(val) if isinstance(val, (list, tuple)) else [val])
def _clear_anim(*idbs: Any) -> None:
    for idb in idbs:
        if idb is not None and getattr(idb, "animation_data", None) is not None: idb.animation_data_clear()
def _links(nt: Any, *pairs: tuple[Any, Any]) -> None:
    for s_o, d_i in pairs: nt.links.new(s_o, d_i)
def _kf_sock(sock: Any, keys: tuple[tuple[int, Any], ...]) -> None:
    for fr, v in keys: sock.default_value = v; sock.keyframe_insert("default_value", frame=fr)
def _resolve_bill_png() -> Path:
    for p in (_ASSETS_DIR / "dollar_bill_front.png", Path("/opt/newton_repo/episodes/how-many-dollar-bills-stop-bullet/assets/dollar_bill_front.png")):
        if p.is_file(): return p
    return _ASSETS_DIR / "dollar_bill_front.png"

def _radial_dist_in_plane(nt: Any, root_obj: Any, center: Vector) -> Any:
    """Exact in-plane (X, Z) radial distance from `FIBER_MACRO_CENTER` via `TexCoord(object=root).Object` + `VectorMath(DISTANCE)`."""
    n = nt.nodes.new
    tc, sep, comb, dist = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ"), n("ShaderNodeCombineXYZ"), n("ShaderNodeVectorMath")
    tc.name, dist.name, dist.operation = "V37_LensTexCoord", "V37_LensRadialDist", "DISTANCE"
    if root_obj is not None: tc.object = root_obj
    comb.inputs["Y"].default_value = 0.0
    dist.inputs[1].default_value = (float(center.x), 0.0, float(center.z))
    _links(nt, (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]),
           (sep.outputs["Z"], comb.inputs["Z"]), (comb.outputs["Vector"], dist.inputs[0]))
    return dist.outputs["Value"]

def _wire_bill_tex_grade(nt: Any, bill_png: Path, sat: float, val: float, em_str: float, rough: float, hsv_name: str) -> tuple[Any, Any, Any, Any]:
    """UV-mapped `dollar_bill_front.png` -> Gamma/HSV/Tint -> Principled BSDF; returns `(bsdf, hsv, inv_ink, graded_col)`."""
    n = nt.nodes.new
    bsdf, tc, tex, bw = n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeTexImage"), n("ShaderNodeRGBToBW")
    bsdf.name, tex.name, tex.extension = "Principled BSDF", "BillFrontTex", "CLIP"
    if bill_png.is_file(): tex.image = bpy.data.images.load(str(bill_png), check_existing=True)
    gam, hsv, inv = n("ShaderNodeGamma"), n("ShaderNodeHueSaturation"), n("ShaderNodeInvert")
    gam.inputs["Gamma"].default_value, hsv.name, inv.inputs["Fac"].default_value = 1.28, hsv_name, 1.0
    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.514, sat, val
    _links(nt, (tc.outputs["UV"], tex.inputs["Vector"]), (tex.outputs["Color"], bw.inputs["Color"]),
           (tex.outputs["Color"], gam.inputs["Color"]), (gam.outputs["Color"], hsv.inputs["Color"]), (bw.outputs["Val"], inv.inputs["Color"]))
    col = MVFX._mix_rgba(nt, 1.0, hsv.outputs["Color"], (0.88, 0.99, 0.84, 1.0), blend="MULTIPLY")
    nt.links.new(col, bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(col, bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = em_str
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.06
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value, bsdf.inputs["Sheen Roughness"].default_value = 0.14, 0.70
    return bsdf, hsv, inv.outputs["Color"], col

def _build_base_bill_mat(bill_png: Path, root_obj: Any, tf: int) -> bpy.types.Material:
    """Layer 1 mat behind fibers: crisp $1 bill (f=518..536) -> deep dark-emerald velvet backdrop inside X-ray lens (f=540..620)."""
    mat, nt, out = MVFX._new_mat("Mat_V36_OnBill_Base")
    bsdf, hsv, inv_ink, _ = _wire_bill_tex_grade(nt, bill_png, sat=1.34, val=0.88, em_str=0.04, rough=0.84, hsv_name="BaseBillHSV")
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 260.0, 6.0
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.18, 0.00014
    _links(nt, (MVFX.obj_vec(nt, root_obj), ns.inputs["Vector"]),
           (MVFX._math(nt, "MULTIPLY_ADD", inv_ink, 0.65, MVFX._math(nt, "MULTIPLY", ns.outputs["Fac"], 0.35), clamp=True), bmp.inputs["Height"]),
           (bmp.outputs["Normal"], bsdf.inputs["Normal"]))
    MVFX.shadow_bypass(nt, bsdf.outputs["BSDF"], out)
    for fr, val, sat in ((1, 0.88, 1.34), (518, 0.88, 1.34), (536, 0.88, 1.34), (540, 0.22, 1.62), (556, 0.22, 1.62),
                         (604, 0.22, 1.62), (620, 0.22, 1.62), (624, 0.20, 1.55), (626, 0.88, 1.34), (tf, 0.88, 1.34)):
        hsv.inputs["Value"].default_value, hsv.inputs["Saturation"].default_value = val, sat
        hsv.inputs["Value"].keyframe_insert("default_value", frame=fr); hsv.inputs["Saturation"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    return mat

def _build_ink_xray_mat(bill_png: Path, root_obj: Any, center: Vector, tf: int) -> bpy.types.Material:
    """Layer 2 front bill: 100% crisp opaque $1 bill outside r=22mm, 16% ghosted X-ray inside r=19mm + glowing 3mm feathered edge."""
    mat, nt, out = MVFX._new_mat("Mat_V36_OnBill_InkXray")
    n = nt.nodes.new
    tr, mx, bmp = n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader"), n("ShaderNodeBump")
    mx.name, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = "InkXrayMix", 0.20, 0.00014
    bsdf, _, inv_ink, bill_col = _wire_bill_tex_grade(nt, bill_png, sat=1.35, val=0.96, em_str=0.14, rough=0.78, hsv_name="InkXrayHSV")
    _links(nt, (inv_ink, bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]))

    # Circular X-ray lens mask: 0.0 inside r<=19mm -> 1.0 outside r>=22mm (exact 3mm smooth feathered transition)
    r_dist = _radial_dist_in_plane(nt, root_obj, center)
    rad_out = MVFX._mr(nt, r_dist, _LENS_R_IN, _LENS_R_OUT, 0.0, 1.0, smooth=True)
    v_in, v_out, a_mix = n("ShaderNodeValue"), n("ShaderNodeValue"), n("ShaderNodeMix")
    v_in.name, v_out.name, a_mix.name, a_mix.data_type, a_mix.clamp_factor = "InnerXrayAlpha", "OuterBillAlpha", "LensAlphaMix", "FLOAT", True
    _links(nt, (rad_out, a_mix.inputs[0]), (v_in.outputs[0], a_mix.inputs[2]), (v_out.outputs[0], a_mix.inputs[3]))

    # Subtle glowing gold/cyan aperture rim halo along the 1.2mm feathered edge
    rim_band = MVFX._mr(nt, MVFX._math(nt, "ABSOLUTE", MVFX._math(nt, "SUBTRACT", r_dist, _LENS_R_MID)), 0.0, 0.0015, 1.0, 0.0, smooth=True)
    rim_rgb, rim_str = n("ShaderNodeRGB"), n("ShaderNodeValue")
    rim_rgb.name, rim_str.name = "LensRimColor", "LensRimStrength"
    _links(nt, (MVFX._mix_rgba(nt, rim_band, bill_col, rim_rgb.outputs["Color"]), bsdf.inputs["Emission Color"]),
           (MVFX._math(nt, "MULTIPLY_ADD", rim_band, rim_str.outputs[0], 0.14), bsdf.inputs["Emission Strength"]),
           (a_mix.outputs[0], mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2]))
    MVFX.shadow_bypass(nt, mx.outputs["Shader"], out)

    _kf_sock(v_in.outputs[0], ((1, 0.0), (517, 0.0), (518, 0.96), (530, 0.96), (537, 0.56), (544, 0.16), (556, 0.16), (604, 0.16), (616, 0.16), (622, 0.16), (624, 0.0), (625, 0.0), (tf, 0.0)))
    _kf_sock(v_out.outputs[0], ((1, 0.0), (517, 0.0), (518, 1.0), (530, 1.0), (544, 1.0), (556, 1.0), (604, 1.0), (616, 1.0), (622, 1.0), (624, 0.0), (625, 0.0), (tf, 0.0)))
    gold, cyan = (1.00, 0.58, 0.05, 1.0), (0.12, 0.92, 1.00, 1.0)
    _kf_sock(rim_rgb.outputs[0], ((1, gold), (532, gold), (556, gold), (576, gold), (590, cyan), (604, cyan), (624, cyan), (tf, cyan)))
    _kf_sock(rim_str.outputs[0], ((1, 0.0), (532, 0.0), (542, 1.1), (556, 1.4), (576, 1.2), (590, 1.2), (604, 1.4), (618, 1.1), (624, 0.0), (tf, 0.0)))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    return mat

def _build_scan_lens_ring(col: Any, parent: Any, tf: int) -> tuple[bpy.types.Object, bpy.types.Material]:
    """Sleek 0.84mm beveled glowing optical scan rim ring around r=12.6mm (100% inside 9:16) shifting gold -> cyan."""
    mat, nt, out = MVFX._new_mat("Mat_V37_ScanLensRing")
    n = nt.nodes.new
    tr, em, mx, lw, v_vis = n("ShaderNodeBsdfTransparent"), n("ShaderNodeEmission"), n("ShaderNodeMixShader"), n("ShaderNodeLayerWeight"), n("ShaderNodeValue")
    em.name, v_vis.name, lw.inputs["Blend"].default_value = "ScanRingEmission", "ScanRingOpacity", 0.38
    core_a = MVFX._mr(nt, lw.outputs["Facing"], 0.0, 0.85, 0.94, 0.55, smooth=True)
    _links(nt, (MVFX._math(nt, "MULTIPLY", core_a, v_vis.outputs[0], clamp=True), mx.inputs["Fac"]),
           (tr.outputs["BSDF"], mx.inputs[1]), (em.outputs["Emission"], mx.inputs[2]))
    MVFX.shadow_bypass(nt, mx.outputs["Shader"], out)

    gold, mid_c, cyan = (1.00, 0.58, 0.04, 1.0), (0.50, 0.78, 0.62, 1.0), (0.12, 0.92, 1.00, 1.0)
    _kf_sock(em.inputs["Color"], ((1, gold), (531, gold), (556, gold), (576, gold), (584, mid_c), (592, cyan), (604, cyan), (624, cyan), (tf, cyan)))
    _kf_sock(em.inputs["Strength"], ((1, 0.0), (531, 0.0), (534, 2.2), (542, 4.2), (556, 4.6), (576, 4.2), (584, 4.0), (592, 4.2), (604, 4.4), (618, 3.6), (624, 0.0), (tf, 0.0)))
    _kf_sock(v_vis.outputs[0], ((1, 0.0), (531, 0.0), (534, 0.65), (542, 1.0), (556, 1.0), (604, 1.0), (618, 0.92), (624, 0.0), (tf, 0.0)))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")

    mesh = bpy.data.meshes.new("Hero_V36_ScanLensRing_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm, n_seg = bmesh.new(), 96
    prof = ((-0.00042, -0.00009), (-0.00028, -0.00022), (0.00028, -0.00022), (0.00042, -0.00009),
            (0.00042, 0.00009), (0.00028, 0.00022), (-0.00028, 0.00022), (-0.00042, 0.00009))
    rings = [[bm.verts.new(((_LENS_R_MID + dr) * math.cos(2.0 * math.pi * i / n_seg), dy, (_LENS_R_MID + dr) * math.sin(2.0 * math.pi * i / n_seg))) for dr, dy in prof] for i in range(n_seg)]
    for i in range(n_seg):
        in_ = (i + 1) % n_seg
        for k in range(len(prof)):
            kn = (k + 1) % len(prof)
            f = bm.faces.new((rings[i][k], rings[in_][k], rings[in_][kn], rings[i][kn])); f.material_index, f.smooth = 0, True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new("Hero_V36_ScanLensRing", mesh)
    obj.parent, obj.location, obj.visible_shadow = parent, Vector((0.0, _RING_Y_OFF, 0.0)), False
    col.objects.link(obj)
    for fr, sc in ((532, 0.86), (542, 1.00), (618, 1.00), (624, 0.90)):
        obj.scale = Vector((sc, 1.0, sc)); obj.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(532, 623)], total_frames=tf)
    return obj, mat

def _build_bill_quad(name: str, mat: bpy.types.Material, col: Any, parent: Any, y_off: float) -> bpy.types.Object:
    """Create UV-mapped 1:1 real $1 bill mesh facing -Y (width_X=0.1560m, height_Z=0.0663m)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm, nx, nz, hw, hh = bmesh.new(), 12, 6, 0.5 * _BILL_W_X, 0.5 * _BILL_H_Z
    uv_l = bm.loops.layers.uv.verify()
    grid = [[bm.verts.new((-hw + _BILL_W_X * (ix / nx), 0.0, -hh + _BILL_H_Z * (iz / nz))) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ix in range(nx):
            f = bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix])); f.material_index, f.smooth = 0, True
            for lp, uv in zip(f.loops, ((ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz))):
                lp[uv_l].uv = uv
    bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.location, obj.visible_shadow = parent, Vector((0.0, y_off, 0.0)), False
    col.objects.link(obj); return obj

def _rebuild_curve_strands(obj: bpy.types.Object, strands: list[list[tuple[float, float, float]]], bevel_depth: float) -> None:
    cd = obj.data; cd.splines.clear()
    cd.dimensions, cd.bevel_depth, cd.bevel_resolution, cd.resolution_u, cd.use_fill_caps = "3D", bevel_depth, 2, 4, True
    for pts in strands:
        sp, n = cd.splines.new("NURBS"), len(pts)
        sp.points.add(n - 1); sp.use_smooth, sp.use_endpoint_u, sp.order_u = True, True, min(4, n)
        for i, (px, py, pz) in enumerate(pts):
            sp.points[i].co = (px, py, pz, 1.0)
            sp.points[i].radius = 0.28 if (i == 0 or i == n - 1) else (0.82 if (n >= 5 and (i == 1 or i == n - 2)) else 1.0)

def _sample_onbill_strands(rng: random.Random, count: int, kind: str) -> list[list[tuple[float, float, float]]]:
    """Generate dense 3D fibers concentrated cleanly inside the tightened circular scan lens (r<=13.0mm) behind bullet."""
    out: list[list[tuple[float, float, float]]] = []
    for k in range(count):
        if (k % 5) < 4:
            rr, aa = 0.0130 * math.sqrt(rng.random()), rng.uniform(0.0, 2.0 * math.pi)
            cx, cz = rr * math.cos(aa), rr * math.sin(aa)
        else:
            cx, cz = rng.uniform(-0.062, 0.062), rng.uniform(-0.026, 0.026)
        if kind == "cotton":
            ang = rng.gauss(0.0, 0.28) if (k % 4) < 3 else rng.choice((-1.0, 1.0)) * rng.uniform(0.55, 0.98)
            ln, bend, wave, cy, y_amp = rng.uniform(0.011, 0.023), rng.uniform(-0.0022, 0.0022), rng.uniform(0.00045, 0.00095), rng.uniform(0.0012, 0.0032), 0.00045
        elif kind == "linen":
            ang = rng.gauss(0.5 * math.pi, 0.14) if (k % 4) < 3 else (0.5 * math.pi + rng.choice((-1.0, 1.0)) * rng.uniform(0.42, 0.78))
            ln, bend, wave, cy, y_amp = rng.uniform(0.011, 0.020), rng.uniform(-0.0007, 0.0007), rng.uniform(0.00018, 0.00038), rng.uniform(0.0010, 0.0030), 0.00035
        else:
            ang = rng.uniform(0.0, 2.0 * math.pi)
            ln, bend, wave, cy, y_amp = rng.uniform(0.0046, 0.0092), rng.uniform(-0.0018, 0.0018), rng.uniform(0.00024, 0.00052), rng.uniform(0.0009, 0.0020), 0.00022
        ca, sa, ph, pts = math.cos(ang), math.sin(ang), rng.uniform(0.0, 6.283), []
        for j in range(5):
            u = (j / 4.0) - 0.5
            wig = bend * math.sin(math.pi * (u + 0.5) * 1.5 + ph) + wave * math.sin(2.0 * math.pi * u * 2.2 + k * 0.7)
            pts.append((_clamp(cx + u * ln * ca - wig * sa, -_FIB_X_LIM, _FIB_X_LIM),
                        _clamp(cy + y_amp * math.sin(2.0 * math.pi * (u + 0.5) + ph), _FIB_Y_MIN, _FIB_Y_MAX),
                        _clamp(cz + u * ln * sa + wig * ca, -_FIB_Z_LIM, _FIB_Z_LIM)))
        out.append(pts)
    return out

def _reposition_onbill_fibers(single: dict[str, Any], center: Vector, root_obj: Any, tf: int) -> list[bpy.types.Object]:
    """Refit existing cotton/linen/security fiber objects squarely onto the real $1 bill & lock f=518..624 visibility."""
    rng, all_objs = random.Random(37019), []
    for objs, kind, counts, radii in (
        (_as_list(single.get("macro_cotton")), "cotton", (520, 420), (0.000112, 0.000162)),
        (_as_list(single.get("macro_linen")), "linen", (340, 300), (0.000125, 0.000172)),
        (_as_list(single.get("macro_sec_red")), "sec", (56,), (0.000185,)),
        (_as_list(single.get("macro_sec_blue")), "sec", (56,), (0.000185,)),
    ):
        for i, obj in enumerate(objs):
            _clear_anim(obj); obj.parent, obj.visible_shadow = root_obj, False
            obj.location, obj.rotation_euler, obj.scale = center.copy(), Euler((0.0, 0.0, 0.0), "XYZ"), Vector((1.0, 1.0, 1.0))
            if getattr(obj, "type", "") == "CURVE":
                _rebuild_curve_strands(obj, _sample_onbill_strands(rng, counts[min(i, len(counts) - 1)], kind), radii[min(i, len(radii) - 1)])
            SA.keyframe_visibility(obj, [_VIS_WINDOW], total_frames=tf); all_objs.append(obj)
    return all_objs

def _upgrade_fiber_material(
    mat: Any, kind: str, root_obj: Any, sweep_cx: float, em_col: tuple[float, float, float, float],
    base_em: float, dim_col: tuple[float, float, float, float],
    w_keys: tuple[tuple[int, float], ...], sw_keys: tuple[tuple[int, float], ...],
    dim_keys: tuple[tuple[int, float], ...], bsdf_em_keys: tuple[tuple[int, float], ...],
) -> None:
    """Wire local-space `SweepX` wave + true Cotton (fluffy twisted gold) vs Linen (glossy taut cyan flax) contrast."""
    nt = mat.node_tree if (mat is not None and getattr(mat, "use_nodes", False) and mat.node_tree) else None
    if nt is None: return
    _clear_anim(nt)
    for nd in [x for x in list(nt.nodes) if x.name.startswith(("V36_", "V37_")) or x.name in ("SweepX", "HighlightWeight")]:
        nt.nodes.remove(nd)
    hm, he, dm, bsdf = nt.nodes.get("HighlightMix"), nt.nodes.get("HighlightEmission"), nt.nodes.get("DimMix"), nt.nodes.get("Principled BSDF")
    if hm is None or he is None: return
    he.inputs["Color"].default_value, he.inputs["Strength"].default_value = em_col, base_em
    if dm is not None: dm.inputs[7].default_value = dim_col
    if bsdf is not None and "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value = (0.85, 0.82, 0.74, 1.0)

    n = nt.nodes.new
    tc, sep = n("ShaderNodeTexCoord"), n("ShaderNodeSeparateXYZ")
    tc.name, sep.name = "V36_TexCoord", "V36_SepXYZ"
    if root_obj is not None: tc.object = root_obj
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

    tex_mod: Any = 1.0
    if kind == "cotton":  # Fluffy twisted organic cotton micro-bump (Noise scale=900 -> Bump 0.25)
        ns_f, bmp_f = n("ShaderNodeTexNoise"), n("ShaderNodeBump")
        ns_f.name, bmp_f.name = "V37_CottonFluffNoise", "V37_CottonFluffBump"
        ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, ns_f.inputs["Roughness"].default_value = 900.0, 8.0, 0.72
        bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = 0.25, 0.00018
        _links(nt, (tc.outputs["Object"], ns_f.inputs["Vector"]), (ns_f.outputs["Fac"], bmp_f.inputs["Height"]))
        if bsdf is not None:
            nt.links.new(bmp_f.outputs["Normal"], bsdf.inputs["Normal"]); bsdf.inputs["Roughness"].default_value = 0.84
            if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.65
        tex_mod = MVFX._mr(nt, ns_f.outputs["Fac"], 0.24, 0.82, 0.80, 1.18, smooth=True)
    elif kind == "linen":  # Glossy taut flax sheen + crystalline Fresnel rim luster
        lw_f, wv_f, bmp_f = n("ShaderNodeLayerWeight"), n("ShaderNodeTexWave"), n("ShaderNodeBump")
        lw_f.name, wv_f.name, bmp_f.name = "V37_LinenFresnel", "V37_LinenFlaxWave", "V37_LinenFlaxBump"
        lw_f.inputs["Blend"].default_value, wv_f.wave_type, wv_f.bands_direction = 0.36, "BANDS", "X"
        wv_f.inputs["Scale"].default_value, wv_f.inputs["Distortion"].default_value = 480.0, 1.2
        bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = 0.14, 0.00012
        _links(nt, (tc.outputs["Object"], wv_f.inputs["Vector"]), (wv_f.outputs["Fac"], bmp_f.inputs["Height"]))
        if bsdf is not None:
            nt.links.new(bmp_f.outputs["Normal"], bsdf.inputs["Normal"]); bsdf.inputs["Roughness"].default_value = 0.26
            for k_in, v_in in (("Specular IOR Level", 0.55), ("Coat Weight", 0.65), ("Coat Roughness", 0.12)):
                if k_in in bsdf.inputs: bsdf.inputs[k_in].default_value = v_in
        tex_mod = MVFX._mr(nt, lw_f.outputs["Fresnel"], 0.05, 0.85, 0.84, 1.24, smooth=True)
    elif bsdf is not None:
        bsdf.inputs["Roughness"].default_value = 0.30
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.42

    sw_node, w_node = n("ShaderNodeValue"), n("ShaderNodeValue")
    sw_node.name, w_node.name, sw_node.outputs[0].default_value = "SweepX", "HighlightWeight", sweep_cx
    crest = MVFX._mr(nt, MVFX._math(nt, "ABSOLUTE", MVFX._math(nt, "SUBTRACT", sep.outputs["X"], sw_node.outputs[0])), 0.0, 0.024, 1.0, 0.0, smooth=True)
    spat = MVFX._math(nt, "MULTIPLY_ADD", crest, 0.32, 0.68, clamp=True)
    em_base = MVFX._math(nt, "MULTIPLY", MVFX._math(nt, "MULTIPLY_ADD", crest, 0.44, 0.78), base_em)
    _links(nt, (MVFX._math(nt, "MULTIPLY", w_node.outputs[0], spat, clamp=True), hm.inputs["Fac"]),
           (MVFX._math(nt, "MULTIPLY", em_base, tex_mod) if tex_mod != 1.0 else em_base, he.inputs["Strength"]))
    _kf_sock(w_node.outputs[0], w_keys); _kf_sock(sw_node.outputs[0], sw_keys)
    if dm is not None: _kf_sock(dm.inputs[0], dim_keys)
    if bsdf is not None and "Emission Strength" in bsdf.inputs: _kf_sock(bsdf.inputs["Emission Strength"], bsdf_em_keys)
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")

def build_v36_onbill_fiber_highlight(
    scene: Any, col: Any, single: dict[str, Any], mats: dict[str, Any], fiber_backdrop: Any, local_root: Any,
) -> dict[str, Any]:
    """Circular glowing X-ray scan lens on real printed $1 bill + cotton/linen/security fiber contrast (f=518..624)."""
    if scene is not None and hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 24)
    tf, root_obj = int(getattr(C, "TOTAL_FRAMES", 1188)), _resolve_root(local_root)
    center, bill_png = Vector(getattr(C, "FIBER_MACRO_CENTER", (0.2260, 0.0, 0.0))), _resolve_bill_png()
    for old_bg in {fiber_backdrop, bpy.data.objects.get("Hero_V35_FiberBackdrop")}:
        if old_bg is not None: _clear_anim(old_bg); old_bg.hide_render = old_bg.hide_viewport = True

    plane_root = bpy.data.objects.new("Hero_V36_OnBill_Plane", None)
    plane_root.empty_display_type, plane_root.empty_display_size = "PLAIN_AXES", 0.03
    plane_root.parent, plane_root.location = root_obj, center.copy()
    plane_root.hide_render = plane_root.hide_viewport = True; col.objects.link(plane_root)

    mat_base, mat_ink = _build_base_bill_mat(bill_png, root_obj, tf), _build_ink_xray_mat(bill_png, root_obj, center, tf)
    base_obj = _build_bill_quad("Hero_V36_OnBill_Base", mat_base, col, plane_root, _BASE_Y_OFF)
    ink_obj = _build_bill_quad("Hero_V36_OnBill_InkXray", mat_ink, col, plane_root, _INK_Y_OFF)
    for o in (base_obj, ink_obj): SA.keyframe_visibility(o, [_VIS_WINDOW], total_frames=tf)
    ring_obj, mat_ring = _build_scan_lens_ring(col, plane_root, tf)

    fibers, cx = _reposition_onbill_fibers(single or {}, center, root_obj, tf), float(center.x)
    sw_cot = ((1, cx - 0.082), (536, cx - 0.082), (556, cx), (578, cx + 0.082), (tf, cx + 0.082))
    sw_lin = ((1, cx - 0.082), (582, cx - 0.082), (604, cx), (624, cx + 0.082), (tf, cx + 0.082))
    w_cot = ((1, 0.0), (534, 0.0), (536, 0.12), (546, 0.92), (556, 1.0), (568, 0.96), (576, 0.42), (580, 0.0), (tf, 0.0))
    w_lin = ((1, 0.0), (580, 0.0), (582, 0.12), (592, 0.92), (604, 1.0), (616, 0.96), (622, 0.45), (626, 0.0), (tf, 0.0))
    d_cot = ((1, 0.0), (578, 0.0), (584, 0.88), (604, 0.92), (620, 0.88), (625, 0.0), (tf, 0.0))
    d_lin = ((1, 0.0), (534, 0.0), (542, 0.88), (556, 0.92), (576, 0.88), (582, 0.0), (tf, 0.0))
    d_sec = ((1, 0.0), (534, 0.0), (542, 0.74), (556, 0.78), (576, 0.74), (582, 0.0), (tf, 0.0))
    e_zero = ((1, 0.0), (tf, 0.0))

    for key, kind, em_c, em_s, d_c, wk, swk, dk, ek in (
        ("cotton_fiber", "cotton", (1.00, 0.56, 0.04, 1.0), 3.4, (0.07, 0.08, 0.06, 1.0), w_cot, sw_cot, d_cot, e_zero),
        ("linen_fiber", "linen", (0.10, 0.88, 1.00, 1.0), 2.1, (0.05, 0.07, 0.06, 1.0), w_lin, sw_lin, d_lin, e_zero),
        ("sec_red", "sec", (1.00, 0.06, 0.06, 1.0), 3.2, (0.06, 0.07, 0.06, 1.0), w_lin, sw_lin, d_sec, e_zero),
        ("sec_blue", "sec", (0.08, 0.32, 1.00, 1.0), 3.2, (0.06, 0.07, 0.06, 1.0), w_lin, sw_lin, d_sec, e_zero),
    ):
        _upgrade_fiber_material(mats.get(key), kind, root_obj, cx, em_c, em_s, d_c, wk, swk, dk, ek)

    import v38_macro_lens_bullet as V38_MLB
    lens_catch = V38_MLB.build_v38_macro_lens_bullet_catch(scene, col, plane_root, root_obj, center, tf)
    return {"plane_root": plane_root, "bill_base": base_obj, "bill_ink_xray": ink_obj, "scan_lens_ring": ring_obj,
            "mat_base": mat_base, "mat_ink_xray": mat_ink, "mat_scan_ring": mat_ring, "macro_fibers": fibers,
            "hidden_backdrop": fiber_backdrop, "texture_path": str(bill_png), "macro_lens_catch": lens_catch}
