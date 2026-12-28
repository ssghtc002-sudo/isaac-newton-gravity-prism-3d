"""p19_gold_bar.py — 400oz 24k Gold Bar, Ballistic Cradle, Scratch, Clay Crater, Steel Ref & Chest Armor (<=345L)."""
from __future__ import annotations
import math, random, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p19_contract as C, studio_animation as SA  # noqa: E402
def _mk_mat(name: str, types: tuple[str, ...]) -> tuple[Any, Any, list[Any]]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, [nt.nodes.new(t) for t in types]
def _wire(nt: Any, links: tuple[tuple[Any, Any], ...]) -> None:
    for s, d in links: nt.links.new(s, d)
def _set_in(node: Any, kvs: dict[str, Any]) -> None:
    for k, v in kvs.items():
        if k in node.inputs: node.inputs[k].default_value = v
def _add_face(bm: Any, verts: tuple[Any, ...], mat_idx: int = 0, smooth: bool = True) -> None:
    f = bm.faces.new(verts); f.smooth, f.material_index = smooth, mat_idx
def _new_mesh_obj(name: str, bm: Any, mats: list[Any], col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh); obj.location = loc
    if parent is not None: obj.parent = parent
    col.objects.link(obj); return obj

def _add_chamfer_box(bm: Any, cx: float, cy: float, cz: float, hx: float, hy: float, hz: float, bev: float, mat_idx: int = 0) -> None:
    b = min(bev, hx * 0.35, hy * 0.35, hz * 0.35)
    rings = [[bm.verts.new((px, py, z)) for px, py in ((cx - rx + b, cy - ry), (cx + rx - b, cy - ry), (cx + rx, cy - ry + b), (cx + rx, cy + ry - b), (cx + rx - b, cy + ry), (cx - rx + b, cy + ry), (cx - rx, cy + ry - b), (cx - rx, cy - ry + b))] for z, rx, ry in ((cz - hz, hx - b, hy - b), (cz - hz + b, hx, hy), (cz + hz - b, hx, hy), (cz + hz, hx - b, hy - b))]
    for ri in range(3):
        for k in range(8): nk = (k + 1) % 8; _add_face(bm, (rings[ri][k], rings[ri][nk], rings[ri + 1][nk], rings[ri + 1][k]), mat_idx, False)
    _add_face(bm, tuple(reversed(rings[0])), mat_idx, False); _add_face(bm, tuple(rings[-1]), mat_idx, False)

def _add_cyl(bm: Any, p0: tuple[float, float, float], axis: str, length: float, rad: float, segs: int = 12, mat_idx: int = 0) -> None:
    r0, r1 = [], []
    for k in range(segs):
        ca, sa = rad * math.cos(2.0 * math.pi * k / segs), rad * math.sin(2.0 * math.pi * k / segs)
        v0, v1 = ((p0[0] + ca, p0[1] + sa, p0[2]), (p0[0] + ca, p0[1] + sa, p0[2] + length)) if axis == "Z" else (((p0[0], p0[1] + ca, p0[2] + sa), (p0[0] + length, p0[1] + ca, p0[2] + sa)) if axis == "X" else ((p0[0] + ca, p0[1], p0[2] + sa), (p0[0] + ca, p0[1] + length, p0[2] + sa)))
        r0.append(bm.verts.new(v0)); r1.append(bm.verts.new(v1))
    for k in range(segs): nk = (k + 1) % segs; _add_face(bm, (r0[k], r0[nk], r1[nk], r1[k]), mat_idx, True)
    _add_face(bm, tuple(reversed(r0)), mat_idx, False); _add_face(bm, tuple(r1), mat_idx, False)

def _build_metal_pbr(name: str, rgba: tuple[float, ...], r0: float, r1: float, aniso: float, nsc: float, msc: tuple[float, float, float], bs: float, met: float = 1.0) -> Any:
    m, nt, (out, bsdf, tc, mp, n1, n2, mr, bmp) = _mk_mat(name, ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeBump"))
    _set_in(bsdf, {"Base Color": rgba, "Metallic": met, "Anisotropic": aniso}); mp.inputs["Scale"].default_value = msc; mr.clamp = True
    _set_in(n1, {"Scale": nsc, "Detail": 6.0, "Roughness": 0.58}); _set_in(n2, {"Scale": nsc * 0.42, "Detail": 4.0})
    _set_in(mr, {"From Min": 0.28, "From Max": 0.72, "To Min": r0, "To Max": r1}); _set_in(bmp, {"Strength": bs, "Distance": 0.00028})
    _wire(nt, ((tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n1.inputs["Vector"]), (tc.outputs["Object"], n2.inputs["Vector"]), (n2.outputs["Fac"], mr.inputs["Value"]), (mr.outputs["Result"], bsdf.inputs["Roughness"]), (n1.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    return m

def _build_gold_cast_mat() -> Any:
    """V3 Swiss 24k cast bullion PBR: Scale=85/Strength=0.04 hammered micro-imperfections, 0.10..0.24 rough & AgX sparkle."""
    m, nt, (out, bsdf, tc, sep, cmb, mp, n_mic, n_rip, mr_r, mr_y, mr_rad, v_len, m_cr, mix_c, mix_r, mix_b, bmp) = _mk_mat("P19_Gold_24k_Cast", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeMapRange", "ShaderNodeVectorMath", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
    _set_in(bsdf, {"Metallic": 1.0, "Anisotropic": 0.34, "Coat Weight": 0.22, "Coat Roughness": 0.07}); mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    _set_in(n_mic, {"Scale": 85.0, "Detail": 8.0, "Roughness": 0.60}); _set_in(n_rip, {"Scale": 22.0, "Detail": 4.0, "Roughness": 0.48})
    for mr, f0, f1, t0, t1 in ((mr_r, 0.26, 0.74, 0.10, 0.24), (mr_y, -0.0246, -0.0185, 0.0, 1.0), (mr_rad, 0.019, 0.012, 0.0, 1.0)):
        mr.clamp = True; _set_in(mr, {"From Min": f0, "From Max": f1, "To Min": t0, "To Max": t1})
    v_len.operation = "LENGTH"; m_cr.operation, m_cr.use_clamp = "MULTIPLY", True
    mix_c.data_type = "RGBA"; mix_c.inputs[6].default_value = (1.0, 0.78, 0.28, 1.0); mix_c.inputs[7].default_value = (1.0, 0.84, 0.34, 1.0)
    mix_r.data_type, mix_b.data_type = "FLOAT", "FLOAT"; mix_r.inputs[3].default_value, mix_b.inputs[0].default_value = 0.075, 0.35
    _set_in(bmp, {"Strength": 0.04, "Distance": 0.00025})
    _wire(nt, ((tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], cmb.inputs["X"]), (sep.outputs["Z"], cmb.inputs["Z"]), (cmb.outputs["Vector"], v_len.inputs[0]), (v_len.outputs["Value"], mr_rad.inputs["Value"]), (sep.outputs["Y"], mr_y.inputs["Value"]), (mr_y.outputs["Result"], m_cr.inputs[0]), (mr_rad.outputs["Result"], m_cr.inputs[1]), (tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], n_mic.inputs["Vector"]), (tc.outputs["Object"], n_rip.inputs["Vector"]), (n_rip.outputs["Fac"], mr_r.inputs["Value"]), (m_cr.outputs["Value"], mix_c.inputs[0]), (mix_c.outputs[2], bsdf.inputs["Base Color"]), (m_cr.outputs["Value"], mix_r.inputs[0]), (mr_r.outputs["Result"], mix_r.inputs[2]), (mix_r.outputs[0], bsdf.inputs["Roughness"]), (n_mic.outputs["Fac"], mix_b.inputs[2]), (n_rip.outputs["Fac"], mix_b.inputs[3]), (mix_b.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    return m

def _build_nylon_mat() -> Any:
    m, nt, (out, bsdf, tc, w1, w2, noi, mx1, mx2, bmp) = _mk_mat("P19_Tactical_Nylon", ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeTexNoise", "ShaderNodeMix", "ShaderNodeMix", "ShaderNodeBump"))
    _set_in(bsdf, {"Base Color": (0.011, 0.012, 0.015, 1.0), "Metallic": 0.0, "Roughness": 0.86, "Specular IOR Level": 0.14, "Sheen Weight": 0.03, "Sheen Tint": (0.05, 0.06, 0.08, 1.0)})
    w1.wave_type, w1.bands_direction = "BANDS", "X"; w2.wave_type, w2.bands_direction = "BANDS", "Z"
    _set_in(w1, {"Scale": 145.0, "Distortion": 0.6, "Detail": 2.0}); _set_in(w2, {"Scale": 145.0, "Distortion": 0.6, "Detail": 2.0}); _set_in(noi, {"Scale": 240.0, "Detail": 5.0})
    mx1.data_type = mx2.data_type = "FLOAT"; mx1.inputs[0].default_value, mx2.inputs[0].default_value = 0.5, 0.28; _set_in(bmp, {"Strength": 0.38, "Distance": 0.00065})
    _wire(nt, ((tc.outputs["Object"], w1.inputs["Vector"]), (tc.outputs["Object"], w2.inputs["Vector"]), (tc.outputs["Object"], noi.inputs["Vector"]), (w1.outputs["Fac"], mx1.inputs[2]), (w2.outputs["Fac"], mx1.inputs[3]), (mx1.outputs[0], mx2.inputs[2]), (noi.outputs["Fac"], mx2.inputs[3]), (mx2.outputs[0], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])))
    return m

def _build_materials() -> dict[str, Any]:
    sh_g = _build_metal_pbr("P19_Gold_24k_Sheared", (1.0, 0.84, 0.32, 1.0), 0.06, 0.12, 0.58, 85.0, (1.8, 1.8, 1.0), 0.038)
    _set_in(next(n for n in sh_g.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), {"Coat Weight": 0.30, "Coat Roughness": 0.05})
    return {
        "gold_cast": _build_gold_cast_mat(), "gold_sheared": sh_g,
        "gold_stamp": _build_metal_pbr("P19_Gold_Stamp_Recess", (0.72, 0.50, 0.16, 1.0), 0.30, 0.38, 0.20, 64.0, (1.0, 1.0, 1.0), 0.09),
        "tool_steel": _build_metal_pbr("P19_ToolSteel_Dark", (0.095, 0.105, 0.122, 1.0), 0.24, 0.34, 0.62, 28.0, (4.0, 1.0, 1.0), 0.10, 0.94),
        "mild_steel": _build_metal_pbr("P19_MildSteel_Ref", (0.48, 0.51, 0.55, 1.0), 0.20, 0.30, 0.58, 34.0, (1.0, 3.5, 1.0), 0.085, 0.96),
        "copper_slug": _build_metal_pbr("P19_Copper_Slug", (0.88, 0.43, 0.21, 1.0), 0.16, 0.26, 0.45, 44.0, (1.0, 2.5, 1.0), 0.08, 0.98),
        "lead_core": _build_metal_pbr("P19_Lead_Core", (0.24, 0.25, 0.28, 1.0), 0.38, 0.48, 0.15, 55.0, (1.0, 1.0, 1.0), 0.11, 0.90),
        "nylon": _build_nylon_mat(),
    }

def _rf3(theta: float, hx: float, hzb: float, hzt: float, rc: float, yv: float) -> tuple[float, float, float]:
    cx, cz = math.cos(theta), math.sin(theta)
    tx = (hx / abs(cx)) if abs(cx) > 1e-6 else 1e9
    tz = (hzt / cz) if cz > 1e-6 else ((abs(hzb) / (-cz)) if cz < -1e-6 else 1e9)
    t = min(tx, tz); rx, rz = cx * t, cz * t
    qx, qz = max(-hx + rc, min(hx - rc, rx)), max(hzb + rc, min(hzt - rc, rz))
    dx, dz = rx - qx, rz - qz; d = math.hypot(dx, dz)
    return (qx + dx * rc / d, yv, qz + dz * rc / d) if d > rc else (rx, yv, rz)

def _build_ballistic_cradle(mats: dict[str, Any], col: Any) -> Any:
    """Machined dark tool-steel cradle grounded flush on `Z_TABLE_TOP=1.000`, clamping bottom 55mm of gold bar + steel ref bay."""
    bm, zt, zb, yc, sx0 = bmesh.new(), C.Z_TABLE_TOP, C.Z_BAR_BASE, C.Y_BAR_CENTER, C.STEEL_REF_POS[0]
    _add_chamfer_box(bm, -0.068, yc, zt + 0.009, 0.148, 0.072, 0.009, 0.0025, 0)
    for bx, by in ((-0.198, yc - 0.054), (-0.198, yc + 0.054), (0.064, yc - 0.054), (0.064, yc + 0.054)):
        _add_cyl(bm, (bx, by, zt + 0.018), "Z", 0.008, 0.0075, 12, 0); _add_cyl(bm, (bx, by, zt + 0.026), "Z", 0.006, 0.0052, 6, 0)
    _add_chamfer_box(bm, 0.0, yc, zt + 0.0365, 0.056, 0.038, 0.0185, 0.002, 0)  # Flush seat Z=1.055
    for sx in (-1.0, 1.0):
        _add_chamfer_box(bm, sx * 0.0505, yc, zb + 0.0275, 0.0105, 0.036, 0.0275, 0.0022, 0)  # Bottom-55mm clamp jaws
        _add_cyl(bm, (sx * 0.061, yc, zb + 0.028), "X", sx * 0.011, 0.0065, 6, 0)
    _add_chamfer_box(bm, 0.0, C.Y_BAR_BACK + 0.011, zt + 0.064, 0.054, 0.011, 0.046, 0.0022, 0)  # Rear recoil stop
    _add_chamfer_box(bm, 0.0, C.Y_BAR_FRONT - 0.0085, zt + 0.047, 0.046, 0.0085, 0.029, 0.0020, 0)  # Low front lip
    _add_chamfer_box(bm, sx0, yc, zt + 0.0365, 0.048, 0.034, 0.0185, 0.002, 0)  # Steel ref block seat (flush Z=1.055)
    for sgn in (-1.0, 1.0): _add_chamfer_box(bm, sx0 + sgn * 0.046, yc, zb + 0.009, 0.0055, 0.031, 0.009, 0.0015, 0)
    cm = mats["tool_steel"].copy(); cm.name = "P19_Cradle_Gunmetal"; cnt = cm.node_tree; cbs = next(n for n in cnt.nodes if n.type == "BSDF_PRINCIPLED")
    for fr, col_v, met_v in ((1, (0.095, 0.105, 0.122, 1.0), 0.94), (792, (0.095, 0.105, 0.122, 1.0), 0.94), (793, (0.078, 0.090, 0.112, 1.0), 0.94), (1134, (0.078, 0.090, 0.112, 1.0), 0.94)):
        cbs.inputs["Base Color"].default_value, cbs.inputs["Metallic"].default_value = col_v, met_v; cbs.inputs["Base Color"].keyframe_insert("default_value", frame=fr); cbs.inputs["Metallic"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(cnt, interp="CONSTANT")
    obj = _new_mesh_obj("P19_Ballistic_Cradle", bm, [cm], col)
    SA.keyframe_visibility(obj, [(1, 1134)], total_frames=C.TOTAL_FRAMES)
    return obj

def _crater_val(fr: int) -> float:
    """Crater/volcano rim progression: underway at live_impact=f276 (`0.40`) & micro-rim at slow_impact=f636 (`0.14`)."""
    if 275 <= fr <= 306:
        return 0.40 * SA.smoothstep(275.0, 276.0, float(fr)) + 0.60 * float(C.crater_progress_at(fr))
    if 635 <= fr <= 664:
        return 0.14 * SA.smoothstep(634.5, 636.0, float(fr)) + 0.86 * float(C.crater_progress_at(fr))
    return float(C.crater_progress_at(fr))

def _build_gold_bar_mesh(name: str, mats: dict[str, Any], col: Any, loc: tuple[float, float, float], parent: Any = None, static_crater: bool = False) -> Any:
    """Watertight 64-seg trapezoidal LBMA 400oz 24k bullion ingot with C1 quarter-circle bevels & Crater ShapeKey."""
    bm, n_seg, hy = bmesh.new(), 64, C.BAR_THICK_Y * 0.5
    hx_f, hx_b, hz_b, hz_tf, hz_tb = 0.0322, C.BAR_HALF_X, -C.BAR_HALF_Z, 0.1190, C.BAR_HALF_Z
    rings: list[list[Any]] = []; front_ring_idx: set[int] = set(); c_front = bm.verts.new((0.0, -hy, 0.0))
    angs = [2.0 * math.pi * k / n_seg for k in range(n_seg)]
    for r in (0.0018, 0.0036, 0.0054, 0.0072, 0.0090, 0.0108, 0.0128, 0.0150, 0.0175, 0.0202, 0.0230, 0.0256):
        front_ring_idx.add(len(rings)); rings.append([bm.verts.new((r * math.cos(a), -hy, r * math.sin(a))) for a in angs])
    for wb in (0.35, 0.72, 1.0):
        front_ring_idx.add(len(rings)); pts = []
        for a in angs:
            rx, _, rz = _rf3(a, hx_f - 0.0032, hz_b + 0.0032, hz_tf - 0.0032, 0.0050, -hy)
            px, pz = 0.0256 * math.cos(a) * (1.0 - wb) + rx * wb, 0.0256 * math.sin(a) * (1.0 - wb) + rz * wb
            pts.append(bm.verts.new((px, -hy + 0.00016 * math.sin(145.0 * px + 55.0 * pz) * math.cos(85.0 * pz) * wb, pz)))
        rings.append(pts)
    for bi in (1, 2, 3):  # True C1 quarter-circle front cast bevel (monotonic y, zero fold/crease!)
        ang = 0.5 * math.pi * (bi / 3.0); ins, yv = 0.0032 * (1.0 - math.sin(ang)), -hy + 0.0032 * (1.0 - math.cos(ang)); ty = (yv + hy) / C.BAR_THICK_Y
        rings.append([bm.verts.new(_rf3(a, hx_f + (hx_b - hx_f) * ty - ins, hz_b + ins, hz_tf + (hz_tb - hz_tf) * ty - ins, 0.0052, yv)) for a in angs])
    for yi in range(1, 6):  # Trapezoidal body slices
        yv = -hy + 0.0032 + (C.BAR_THICK_Y - 0.0064) * (yi / 5.0); ty = (yv + hy) / C.BAR_THICK_Y
        rings.append([bm.verts.new(_rf3(a, hx_f + (hx_b - hx_f) * ty, hz_b, hz_tf + (hz_tb - hz_tf) * ty, 0.0055, yv)) for a in angs])
    for bi in (1, 2, 3):  # True C1 quarter-circle back cast bevel
        ang = 0.5 * math.pi * (bi / 3.0); ins, yv = 0.0032 * (1.0 - math.cos(ang)), hy - 0.0032 * (1.0 - math.sin(ang))
        rings.append([bm.verts.new(_rf3(a, hx_b - ins, hz_b + ins, hz_tb - ins, 0.0052, yv)) for a in angs])
    rings.append([bm.verts.new(_rf3(a, hx_b * 0.42, hz_b * 0.42, hz_tb * 0.42, 0.002, hy)) for a in angs])
    c_back = bm.verts.new((0.0, hy, 0.0))
    for k in range(n_seg): _add_face(bm, (c_front, rings[0][(k + 1) % n_seg], rings[0][k]), 0, True)
    for ri in range(len(rings) - 1):
        for k in range(n_seg): nk = (k + 1) % n_seg; _add_face(bm, (rings[ri][k], rings[ri][nk], rings[ri + 1][nk], rings[ri + 1][k]), 0, True)
    for k in range(n_seg): _add_face(bm, (c_back, rings[-1][k], rings[-1][(k + 1) % n_seg]), 0, True)
    bm.verts.index_update(); front_vidx = {c_front.index} | {v.index for ri in front_ring_idx for v in rings[ri]}
    obj = _new_mesh_obj(name, bm, [mats["gold_cast"]], col, loc, parent=parent)
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Crater", from_mix=False); sk.slider_min, sk.slider_max = 0.0, 1.0
    for vi, kv in enumerate(sk.data):
        if vi not in front_vidx: continue
        x, y, z = kv.co.x, kv.co.y, kv.co.z; r = math.hypot(x, z)
        if r < 0.018:
            ang = math.atan2(z, x)
            cav = C.CRATER_DEPTH * math.exp(-((r / 0.0062) ** 3.2))
            lip = -0.0038 * math.exp(-(((r - 0.0086) / 0.0025) ** 2)) * (1.0 + 0.18 * math.sin(3.0 * ang + 0.4) + 0.12 * math.cos(5.0 * ang - 1.1))
            flare = 1.0 + 0.16 * math.exp(-(((r - 0.0056) / 0.0030) ** 2))
            kv.co = Vector((x * flare, y + cav + lip, z * flare))
    if static_crater: sk.value = 1.0
    else:
        for fr in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=((274, 306), (372, 436), (634, 1056))):
            sk.value = _crater_val(fr); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR")
    return obj

def _build_clay_petals(name: str, mats: dict[str, Any], col: Any, parent: Any, static_open: bool = False) -> Any:
    """Tight 20-24mm OD organically uneven rolled ductile-gold volcano crater rim + 5 small irregular tear burrs."""
    bm, rng, hy, target_coords = bmesh.new(), random.Random(1907), C.BAR_THICK_Y * 0.5, []
    ns, prof = 48, ((0.0056, 0.0024), (0.0058, -0.0012), (0.0066, -0.0044), (0.0080, -0.0054), (0.0096, -0.0048), (0.0108, -0.0032), (0.0114, -0.0012), (0.0110, 0.0004), (0.0092, 0.0014), (0.0068, 0.0022))
    v_rings = []
    for k in range(ns):
        a = math.tau * k / float(ns); ca, sa = math.cos(a), math.sin(a)
        ar = 1.0 + 0.11 * math.sin(3.0 * a + 0.5) + 0.08 * math.cos(5.0 * a - 1.3) + 0.05 * math.sin(7.0 * a + 2.1)
        ay = 1.0 + 0.22 * math.sin(2.0 * a - 0.7) + 0.16 * math.cos(4.0 * a + 1.4) + 0.10 * math.sin(5.0 * a - 0.3)
        ring = []
        for pr, py in prof:
            ring.append(bm.verts.new((0.0062 * ca, -hy + 0.0022, 0.0062 * sa)))
            rr = 0.0054 + (pr - 0.0054) * ar; target_coords.append((rr * ca, -hy + (py * ay if py < 0.0 else py), rr * sa))
        v_rings.append(ring)
    for k in range(ns):
        nk = (k + 1) % ns; [_add_face(bm, (v_rings[k][j], v_rings[nk][j], v_rings[nk][(j + 1) % len(prof)], v_rings[k][(j + 1) % len(prof)]), 0, True) for j in range(len(prof))]
    for ang_deg, plen, flare, w0 in ((24.0, 0.0046, 0.0042, 0.0026), (98.0, 0.0054, 0.0048, 0.0030), (168.0, 0.0042, 0.0038, 0.0024), (242.0, 0.0052, 0.0046, 0.0028), (312.0, 0.0048, 0.0044, 0.0027)):
        ang0 = math.radians(ang_deg + rng.uniform(-8.0, 8.0)); ca, sa = math.cos(ang0), math.sin(ang0); tx, tz, p_rings = -sa, ca, []
        for iu in range(7):
            u = iu / 6.0; rr = 0.0074 + plen * (0.58 * u + 0.28 * math.sin(2.2 * u)); yy = -hy - 0.0014 - flare * math.sin(2.55 * u) + 0.0026 * (u ** 2.0)
            ww, th, ring = w0 * (1.0 - 0.62 * (u ** 1.8)), 0.0014 * (1.0 - 0.60 * u) + 0.00035, []
            for ic in range(6):
                phi = math.tau * ic / 6.0; cw, ct = ww * math.cos(phi), th * math.sin(phi)
                ring.append(bm.verts.new((0.0062 * ca, -hy + 0.0022, 0.0062 * sa))); target_coords.append((rr * ca + tx * cw + ca * ct * 0.25, yy + ct * 0.85, rr * sa + tz * cw + sa * ct * 0.25))
            p_rings.append(ring)
        [_add_face(bm, (p_rings[iu][ic], p_rings[iu][(ic + 1) % 6], p_rings[iu + 1][(ic + 1) % 6], p_rings[iu + 1][ic]), 0, True) for iu in range(6) for ic in range(6)]
        _add_face(bm, tuple(reversed(p_rings[0])), 0, False); _add_face(bm, tuple(p_rings[-1]), 0, True)
    obj = _new_mesh_obj(name, bm, [mats["gold_sheared"]], col, parent=parent); obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Peel", from_mix=False); sk.slider_min, sk.slider_max = 0.0, 1.0
    for kv, co in zip(sk.data, target_coords): kv.co = Vector(co)
    if static_open: sk.value = 1.0
    else:
        for fr in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=((274, 306), (372, 436), (634, 1056))): sk.value = _crater_val(fr); sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(obj.data.shape_keys, interp="LINEAR"); SA.keyframe_visibility(obj, [(276, 434), (636, 1134)], total_frames=C.TOTAL_FRAMES)
    return obj

def _build_bullion_stamps(prefix: str, mats: dict[str, Any], col: Any, parent: Any, vis: list[tuple[int, int]]) -> list[Any]:
    """Crisp beveled 3D `999.9 / FINE GOLD / 400 OZ` bullion stamps on upper front face (`Z>1.23`, right-side-up facing `-Y`)."""
    objs, hy = [], C.BAR_THICK_Y * 0.5
    for i, (txt, zloc, sz) in enumerate((("999.9", 0.095, 0.0112), ("FINE GOLD", 0.080, 0.0068), ("400 OZ", 0.066, 0.0080))):
        cu = bpy.data.curves.new(f"{prefix}_Stamp_{i}", type="FONT"); cu.body, cu.size, cu.extrude, cu.bevel_depth, cu.bevel_resolution = txt, sz, 0.00045, 0.00016, 2
        cu.align_x, cu.align_y, cu.space_character = "CENTER", "CENTER", 1.06; cu.materials.append(mats["gold_stamp"])
        o = bpy.data.objects.new(f"{prefix}_Stamp_{i}", cu); o.parent, o.location, o.rotation_euler = parent, (0.0, -hy - 0.00018, zloc), Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
        col.objects.link(o); SA.keyframe_visibility(o, vis, total_frames=C.TOTAL_FRAMES); objs.append(o)
    return objs

def _build_fingernail_scratch(mats: dict[str, Any], col: Any, parent: Any) -> tuple[Any, Any]:
    """Beat 3 Mohs-2.5 gleaming front-face scratch track + curled gold micro-shaving (`f492..624`, flush at SCRATCH_CORNER_WORLD)."""
    lx, ly, lz = C.SCRATCH_CORNER_WORLD[0], -C.BAR_THICK_Y * 0.5 - 0.00015, C.SCRATCH_CORNER_WORLD[2] - C.Z_BAR_CENTER
    z_top, trk_len, bm_g, g_rows, g_tgt = lz + 0.018, 0.036, bmesh.new(), [], []
    g_prof = ((-0.0018, 0.00010), (-0.0012, -0.00048), (-0.0005, 0.00038), (0.0, 0.00052), (0.0005, 0.00038), (0.0012, -0.00048), (0.0018, 0.00010))
    for iu in range(14):
        u, row = iu / 13.0, []; wt = 0.35 + 0.65 * math.sin(math.pi * min(1.0, u * 1.15))
        for s_off, d_off in g_prof: px0 = lx + s_off * wt; row.append(bm_g.verts.new((px0, ly + 0.00025, z_top))); g_tgt.append((px0, ly + d_off, z_top - trk_len * u))
        g_rows.append(row)
    [_add_face(bm_g, (g_rows[iu][ic], g_rows[iu][ic + 1], g_rows[iu + 1][ic + 1], g_rows[iu + 1][ic]), 0, True) for iu in range(13) for ic in range(len(g_prof) - 1)]
    groove = _new_mesh_obj("P19_Gold_ScratchGroove", bm_g, [mats["gold_sheared"]], col, parent=parent)
    groove.shape_key_add(name="Basis", from_mix=False); sk_g = groove.shape_key_add(name="Scratch", from_mix=False)
    for kv, co in zip(sk_g.data, g_tgt): kv.co = Vector(co)
    bm_c, c_rows = bmesh.new(), []
    for iu in range(10):
        u = iu / 9.0; ang, rr = 2.6 * math.pi * u, 0.0007 + 0.0019 * (1.0 - 0.55 * u)
        c_rows.append([bm_c.verts.new((0.00095 * s, -rr * math.cos(ang) + 0.00024 * t, -rr * math.sin(ang))) for s, t in ((-1, 0), (0, 1), (1, 0), (0, -1))])
    [_add_face(bm_c, (c_rows[iu][ic], c_rows[iu][(ic + 1) % 4], c_rows[iu + 1][(ic + 1) % 4], c_rows[iu + 1][ic]), 0, True) for iu in range(9) for ic in range(4)]
    curl = _new_mesh_obj("P19_Gold_ScratchCurl", bm_c, [mats["gold_sheared"]], col, (lx, ly - 0.0008, z_top), parent=parent)
    for fr in sorted({1, 491, 492, 588, 624, C.TOTAL_FRAMES} | set(range(492, 589, 2))):
        w = float(C.fingernail_scratch_at(fr)); s = 0.08 + 0.92 * w; sk_g.value = w; sk_g.keyframe_insert("value", frame=fr)
        curl.location, curl.scale = (lx, ly - 0.0010, z_top - trk_len * w), (s, s, s); curl.keyframe_insert("location", frame=fr); curl.keyframe_insert("scale", frame=fr)
    groove.hide_render = groove.hide_viewport = True; curl.hide_render = curl.hide_viewport = True
    return groove, curl

def _build_steel_ref_block(mats: dict[str, Any], col: Any) -> Any:
    """Consistent beveled mild-steel ref block (`7.85 g/cm^3`) at `STEEL_REF_POS`, smooth 4-seg bevels, visible 1..1134."""
    from mathutils import Matrix  # noqa: PLC0415
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((C.BAR_WIDTH_X, C.BAR_THICK_Y, C.BAR_HEIGHT_Z, 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0052, segments=4, profile=0.5, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in bm.faces: f.smooth, f.material_index = (max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96), 0
    obj = _new_mesh_obj("P19_Steel_Ref_Block", bm, [mats["mild_steel"]], col, C.STEEL_REF_POS)
    SA.keyframe_visibility(obj, [(1, 1134)], total_frames=C.TOTAL_FRAMES)
    return obj

def _add_strap_ribbon(bm: Any, p0: list[tuple[float, float, float]], p1: list[tuple[float, float, float]], hw: float, th: float, u_ax: Vector, smap: list[tuple[Any, Vector]], mi: int = 0, b_idx: int = -1) -> None:
    """Loft crisp tactical webbing (4 split corner strips + optional beveled steel tri-glide buckle synced to Slump)."""
    def _rng(pts: list[tuple[float, float, float]]) -> list[list[Vector]]:
        res = []
        for i, q in enumerate(pts):
            pv, t = Vector(q), (Vector(pts[min(len(pts) - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
            n = u_ax.cross(t); n = n.normalized() if n.length > 1e-5 else Vector((0.0, -1.0, 0.0)); u = t.cross(n).normalized()
            res.append([pv - u * hw - n * th, pv + u * hw - n * th, pv + u * hw + n * th, pv - u * hw + n * th])
        return res
    r0, r1 = _rng(p0), _rng(p1)
    for k in range(4):
        nk, strip = (k + 1) % 4, []
        for c0, c1 in zip(r0, r1):
            va, vb = bm.verts.new(c0[k]), bm.verts.new(c0[nk]); smap.extend(((va, c1[k]), (vb, c1[nk]))); strip.append((va, vb))
        for i in range(len(strip) - 1): _add_face(bm, (strip[i][0], strip[i][1], strip[i + 1][1], strip[i + 1][0]), mi, True)
    for end_i, rev in ((0, True), (-1, False)):
        cv = [bm.verts.new(r0[end_i][k]) for k in range(4)]; smap.extend(zip(cv, r1[end_i])); _add_face(bm, tuple(reversed(cv)) if rev else tuple(cv), mi, False)
    if 0 < b_idx < len(p0) - 1:
        q0, t0 = Vector(p0[b_idx]), (Vector(p0[b_idx + 1]) - Vector(p0[b_idx - 1])).normalized()
        q1, t1 = Vector(p1[b_idx]), (Vector(p1[b_idx + 1]) - Vector(p1[b_idx - 1])).normalized()
        for dl, dhw, dth, bmi in ((0.0085, 0.0032, 0.0018, 1), (0.0022, 0.0014, 0.0026, 2)):
            _add_strap_ribbon(bm, [tuple(q0 - t0 * dl), tuple(q0 + t0 * dl)], [tuple(q1 - t1 * dl), tuple(q1 + t1 * dl)], hw + dhw, th + dth, u_ax, smap, bmi)

def _build_chest_armor_variant(mats: dict[str, Any], col: Any) -> dict[str, Any]:
    """Beat 6A/6B open-face cratered gold bar + fitted matte-black flat woven nylon harness + machined steel buckles."""
    vis = [(1135, C.TOTAL_FRAMES)]; root = bpy.data.objects.new("P19_ChestArmor_Root", None)
    root.location = (0.0, 0.866, C.HERO_CHEST_ARMOR_Z0); col.objects.link(root)
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=((1135, 1150), (1198, 1236), (1270, 1365)))
    for fr in kfs:
        s = float(C.hero_slump_at(fr)); tug = -0.007 * math.sin(math.pi * C.clamp01((fr - 1200.0) / 32.0)) if 1200 <= fr <= 1232 else 0.0
        breath = 0.0014 * math.sin(2.0 * math.pi * (fr / 150.0)) * (1.0 - 0.7 * s)
        root.location, root.rotation_euler = (0.0, 0.866 - 0.085 * s, C.HERO_CHEST_ARMOR_Z0 + C.HERO_SLUMP_DZ * s + tug + breath), Euler((0.14 * s, 0.0, 0.0), "XYZ")
        root.keyframe_insert("location", frame=fr); root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(root, interp="BEZIER", handle_type="AUTO_CLAMPED")
    c_bar = _build_gold_bar_mesh("P19_ChestArmor_GoldBar", mats, col, (0.0, 0.0, 0.0), parent=root, static_crater=True)
    c_petals = _build_clay_petals("P19_ChestArmor_Petals", mats, col, parent=root, static_open=True)
    c_stamps = _build_bullion_stamps("P19_ChestArmor", mats, col, parent=root, vis=vis)
    SA.keyframe_visibility(c_bar, vis, total_frames=C.TOTAL_FRAMES); SA.keyframe_visibility(c_petals, vis, total_frames=C.TOTAL_FRAMES)
    bm_s = bmesh.new(); prof = ((-0.0130, 0.0045, 1), (-0.0110, 0.0052, 0), (-0.0060, 0.0070, 0), (-0.0015, 0.0086, 0), (0.0015, 0.0062, 0))
    s_rings = [[bm_s.verts.new((r * math.cos(2.0 * math.pi * k / 24), yv, r * math.sin(2.0 * math.pi * k / 24))) for k in range(24)] for yv, r, _ in prof]
    for ri in range(len(s_rings) - 1):
        for k in range(24): nk = (k + 1) % 24; _add_face(bm_s, (s_rings[ri][k], s_rings[ri][nk], s_rings[ri + 1][nk], s_rings[ri + 1][k]), prof[ri + 1][2], True)
    _add_face(bm_s, tuple(reversed(s_rings[0])), 1, False); _add_face(bm_s, tuple(s_rings[-1]), 0, True)
    c_slug = _new_mesh_obj("P19_ChestArmor_Slug", bm_s, [mats["copper_slug"], mats["lead_core"]], col, parent=root)
    SA.keyframe_visibility(c_slug, vis, total_frames=C.TOTAL_FRAMES)
    bm_h, slump_map = bmesh.new(), []  # Open-face cradle + shirt-flush flat nylon webbing + shoulder tri-glide buckles
    _add_chamfer_box(bm_h, 0.0, 0.0285, -0.002, 0.0435, 0.0028, 0.126, 0.0012, 0)
    _add_chamfer_box(bm_h, 0.0, 0.002, -0.1275, 0.0445, 0.0295, 0.0040, 0.0015, 0)
    _add_chamfer_box(bm_h, 0.0, -0.0266, -0.1225, 0.034, 0.0016, 0.0030, 0.0008, 0)
    for sx in (-1.0, 1.0):
        _add_chamfer_box(bm_h, sx * 0.0432, 0.004, -0.002, 0.0026, 0.0270, 0.125, 0.0010, 0)
        _add_chamfer_box(bm_h, sx * 0.0355, -0.0246, 0.1205, 0.0075, 0.0026, 0.0040, 0.0010, 1)
        _add_chamfer_box(bm_h, sx * 0.0365, -0.0248, -0.1215, 0.0075, 0.0026, 0.0042, 0.0010, 1)
        for bz, bhz, by in ((0.116, 0.0110, 0.020), (0.018, 0.0145, 0.014), (-0.088, 0.0145, 0.022)):
            _add_chamfer_box(bm_h, sx * 0.0470, by, bz, 0.0048, 0.0038, bhz, 0.0010, 1); _add_cyl(bm_h, (sx * 0.0496, by, bz - bhz * 0.72), "Z", bhz * 1.44, 0.0014, 8, 2)
    sh_l0 = [(0.046, 0.023, 0.116), (0.080, 0.031, 0.142), (0.108, 0.043, 0.172), (0.124, 0.063, 0.202), (0.128, 0.083, 0.228), (0.128, 0.108, 0.255), (0.128, 0.146, 0.276), (0.126, 0.186, 0.264), (0.124, 0.218, 0.242), (0.118, 0.264, 0.140), (0.112, 0.252, 0.075), (0.106, 0.252, 0.018), (0.102, 0.238, -0.088)]
    sh_l1 = [(0.046, 0.018, 0.116), (0.080, 0.025, 0.142), (0.108, 0.046, 0.172), (0.124, 0.073, 0.202), (0.128, 0.089, 0.226), (0.128, 0.112, 0.245), (0.128, 0.146, 0.245), (0.126, 0.180, 0.224), (0.124, 0.206, 0.196), (0.118, 0.246, 0.140), (0.112, 0.246, 0.075), (0.106, 0.238, 0.018), (0.102, 0.229, -0.088)]
    sh_r0 = [(-0.046, 0.019, 0.116), (-0.080, 0.016, 0.142), (-0.108, 0.025, 0.172), (-0.124, 0.045, 0.202), (-0.128, 0.065, 0.228), (-0.128, 0.098, 0.258), (-0.128, 0.140, 0.272), (-0.126, 0.180, 0.254), (-0.124, 0.212, 0.226), (-0.118, 0.253, 0.140), (-0.112, 0.238, 0.075), (-0.106, 0.236, 0.018), (-0.102, 0.228, -0.088)]
    sh_r1 = [(-0.046, 0.007, 0.116), (-0.080, 0.004, 0.142), (-0.108, 0.021, 0.172), (-0.124, 0.040, 0.202), (-0.128, 0.068, 0.226), (-0.128, 0.102, 0.238), (-0.128, 0.138, 0.235), (-0.126, 0.174, 0.208), (-0.124, 0.198, 0.178), (-0.118, 0.226, 0.140), (-0.112, 0.222, 0.075), (-0.106, 0.220, 0.018), (-0.102, 0.216, -0.088)]
    for s0, s1, ua in ((sh_l0, sh_l1, Vector((0.95, 0.0, -0.31)).normalized()), (sh_r0, sh_r1, Vector((0.95, 0.0, 0.31)).normalized())): _add_strap_ribbon(bm_h, s0, s1, 0.0130, 0.0020, ua, slump_map, 0, b_idx=2)
    b_up0 = ((0.046, 0.0225), (0.0835, 0.0212), (0.1289, 0.0368), (0.1558, 0.0756), (0.1663, 0.1157), (0.1664, 0.1625), (0.1507, 0.2121), (0.1112, 0.2524), (0.0513, 0.2602), (0.0, 0.2539), (-0.0484, 0.2537), (-0.1003, 0.2418), (-0.1422, 0.2083), (-0.1606, 0.1619), (-0.1599, 0.1168), (-0.1498, 0.0783), (-0.1272, 0.0383), (-0.0906, 0.0108), (-0.046, 0.0125))
    b_up1 = ((0.046, 0.0065), (0.0958, 0.0030), (0.1406, 0.0270), (0.1645, 0.0718), (0.1720, 0.1147), (0.1675, 0.1626), (0.1459, 0.2100), (0.0980, 0.2397), (0.0426, 0.2406), (0.0, 0.2370), (-0.0404, 0.2357), (-0.0874, 0.2294), (-0.1295, 0.2026), (-0.1531, 0.1611), (-0.1563, 0.1174), (-0.1503, 0.0781), (-0.1320, 0.0342), (-0.0999, -0.0031), (-0.046, -0.0060))
    b_lo0 = ((0.046, 0.0255), (0.0758, 0.0327), (0.1129, 0.0503), (0.1391, 0.0831), (0.1507, 0.1184), (0.1511, 0.1609), (0.1378, 0.2064), (0.1018, 0.2433), (0.0497, 0.2566), (0.0, 0.2520), (-0.0428, 0.2410), (-0.0923, 0.2341), (-0.1343, 0.2048), (-0.1480, 0.1606), (-0.1472, 0.1190), (-0.1370, 0.0840), (-0.1128, 0.0503), (-0.0776, 0.0300), (-0.046, 0.0245))
    b_lo1 = ((0.046, 0.0211), (0.0801, 0.0262), (0.1188, 0.0454), (0.1476, 0.0793), (0.1603, 0.1167), (0.1581, 0.1616), (0.1386, 0.2067), (0.0941, 0.2359), (0.0425, 0.2405), (0.0, 0.2341), (-0.0374, 0.2290), (-0.0817, 0.2239), (-0.1285, 0.2022), (-0.1482, 0.1606), (-0.1503, 0.1185), (-0.1423, 0.0816), (-0.1194, 0.0448), (-0.0842, 0.0202), (-0.046, 0.0135))
    for zc, h0, h1 in ((0.018, b_up0, b_up1), (-0.088, b_lo0, b_lo1)): _add_strap_ribbon(bm_h, [(x, y, zc) for x, y in h0], [(x, y, zc) for x, y in h1], 0.0125, 0.0018, Vector((0.0, 0.0, 1.0)), slump_map, 0)
    bm_h.verts.index_update(); slump_by_idx = {v.index: co for v, co in slump_map}
    c_straps = _new_mesh_obj("P19_ChestArmor_Straps", bm_h, [mats["nylon"], mats["tool_steel"], mats["mild_steel"]], col, parent=root)
    c_straps.shape_key_add(name="Basis", from_mix=False); sk_sl = c_straps.shape_key_add(name="Slump", from_mix=False)
    for vi, co in slump_by_idx.items(): sk_sl.data[vi].co = co
    for fr in kfs: sk_sl.value = float(C.hero_slump_at(fr)); sk_sl.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(c_straps.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(c_straps, vis, total_frames=C.TOTAL_FRAMES)
    return {"root": root, "bar": c_bar, "petals": c_petals, "stamps": c_stamps, "slug": c_slug, "straps": c_straps}

def build_gold_bar_and_cradle(col: Any) -> dict[str, Any]:
    """Build S3-19 steel cradle, hero 400oz 24k gold bar, scratch, crater+petals, steel ref & Beat 6 chest armor."""
    mats = _build_materials(); cradle = _build_ballistic_cradle(mats, col)
    gold_bar = _build_gold_bar_mesh("P19_GoldBar_Hero", mats, col, (0.0, C.Y_BAR_CENTER, C.Z_BAR_CENTER))
    SA.keyframe_visibility(gold_bar, [(1, 1134)], total_frames=C.TOTAL_FRAMES)
    petals = _build_clay_petals("P19_Gold_Petals", mats, col, parent=gold_bar)
    stamps = _build_bullion_stamps("P19_GoldBar", mats, col, parent=gold_bar, vis=[(1, 1134)])
    groove, curl = _build_fingernail_scratch(mats, col, parent=gold_bar)
    steel_ref, chest = _build_steel_ref_block(mats, col), _build_chest_armor_variant(mats, col)
    return {"cradle": cradle, "gold_bar": gold_bar, "petals": petals, "stamps": stamps, "scratch_groove": groove, "scratch_curl": curl, "steel_ref": steel_ref, "chest_root": chest["root"], "chest_bar": chest["bar"], "chest_petals": chest["petals"], "chest_stamps": chest["stamps"], "chest_slug": chest["slug"], "chest_straps": chest["straps"], "materials": mats}
