"""v21_xray_sheets.py — S3-11 V21 X-Ray Optical Lens Helpers: Coupled Air Pillows, 66-Ply Wood Pulp & Flush Wad (<= 350 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, v21_tp_contract as C  # type: ignore[import-not-found]  # noqa: E402

TF, ROLL_RAD, ROLL_H, CENTER, VIS_WIN = int(C.TOTAL_FRAMES), float(C.ROLL_RAD), float(C.ROLL_H), Vector(C.XRAY_MACRO_CENTER), (646, 875)
LENS_R_MID = float(C.XRAY_CIRCLE_RAD); LENS_R_IN, LENS_R_OUT, CLIP_IN, CLIP_OUT = LENS_R_MID - 0.0005, LENS_R_MID + 0.0004, LENS_R_MID + 0.00100, LENS_R_MID + 0.00120
BUL_LEN, BUL_RAD, BUL_Y, FRONT_Y0, CYAN, GOLD = 0.0124, 0.0034, 0.0004, -0.0076, (0.04, 0.90, 1.00, 1.0), (1.00, 0.38, 0.008, 1.0)
AP_FR = (1, 645, 646, 654, 658, 666, 672, 718, 730, 748, 812, 855, 866, 875, 876, TF)
X_WIPE_KEYS = ((1, 0.028), (714, 0.028), (718, 0.013), (730, -0.00073), (748, -0.013), (752, -0.028), (TF, -0.028))
BUL_TRACK = ((646.0, -0.0086), (666.0, -0.0045), (696.0, -0.0005), (730.0, 0.0020), (738.0, 0.0024), (752.0, -0.0025), (765.0, -0.0018), (812.0, 0.0030), (855.0, 0.0058), (875.0, 0.0066))
FLARE_TRACK = ((646.0, 0.0), (696.0, 0.0), (730.0, 0.03), (748.0, 0.06), (765.0, 0.22), (812.0, 0.62), (855.0, 0.78), (875.0, 0.84))
XS_2PLY, XS_1PLY, THK_2PLY, THK_1PLY = [-0.0105 + 0.0035 * k for k in range(7)], [-0.01365 + 0.000420 * k for k in range(66)], 0.00038, 0.00039
PIL_SPECS: tuple[tuple[int, float, float], ...] = (
    (0, 0.0038, 0.00165), (0, -0.0038, 0.00165), (1, 0.0000, 0.00175), (1, 0.0064, 0.00170), (1, -0.0064, 0.00170), (2, 0.0034, 0.00175),
    (2, -0.0034, 0.00175), (2, 0.0084, 0.00150), (2, -0.0084, 0.00150), (3, 0.0000, 0.00175), (3, 0.0062, 0.00170), (3, -0.0062, 0.00170),
    (4, 0.0034, 0.00175), (4, -0.0034, 0.00175), (4, 0.0078, 0.00150), (4, -0.0078, 0.00150), (5, 0.0038, 0.00165), (5, -0.0038, 0.00165))
_clamp, _lerp, _smooth = C.clamp, C.lerp, C.smoothstep

def ap_scale(fr: float) -> float: return 0.48 + 0.52 * _smooth(646.0, 672.0, float(fr)) * (1.0 - _smooth(866.0, 875.0, float(fr)))
def cyl_dy(x: float) -> float: return ROLL_RAD - math.sqrt(max(1e-6, ROLL_RAD * ROLL_RAD - min(x * x, (ROLL_RAD * 0.92) ** 2)))
def no_blur(obj: Any) -> None:
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
def links(nt: Any, *pairs: tuple[Any, Any]) -> None:
    for s_o, d_i in pairs: nt.links.new(s_o, d_i)
def kf_sock(sock: Any, keys: list[tuple[int, Any]] | tuple[tuple[int, Any], ...]) -> None:
    for fr, v in keys: sock.default_value = v; sock.keyframe_insert("default_value", frame=fr)
def new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    return mat, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def mnode(nt: Any, op: str, a: Any, b: Any = None, c: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b, c)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def mix_rgba(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def mix_float(nt: Any, fac: Any, a: Any, b: Any) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = "FLOAT", True
    for i, v in ((0, fac), (2, a), (3, b)): (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[0]
def shadow_bypass(nt: Any, shader_out: Any, mat_out: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    links(nt, (lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]), (shader_out, mx.inputs[1]), (tr.outputs["BSDF"], mx.inputs[2]), (mx.outputs["Shader"], mat_out.inputs["Surface"]))
def finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow; no_blur(o); col.objects.link(o); return o
def radial_dist(nt: Any, root_obj: Any, center: Vector, scale_anim: bool = True) -> Any:
    tc, sep, comb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath")); dist.operation = "DISTANCE"
    if root_obj is not None: tc.object = root_obj
    comb.inputs["Y"].default_value, dist.inputs[1].default_value = 0.0, (float(center.x), 0.0, float(center.z))
    links(nt, (tc.outputs["Object"], sep.inputs["Vector"]), (sep.outputs["X"], comb.inputs["X"]), (sep.outputs["Z"], comb.inputs["Z"]), (comb.outputs["Vector"], dist.inputs[0]))
    if not scale_anim: return dist.outputs["Value"]
    ap = nt.nodes.new("ShaderNodeValue"); kf_sock(ap.outputs[0], [(fr, ap_scale(fr)) for fr in AP_FR]); SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    return mnode(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def x_wipe_mask(nt: Any, plane_root: Any, keep_right: bool) -> Any:
    """Perspective-projected 0.28mm spatial wipe onto scanline plane y=+0.0015 (zero parallax drift, 0666/0696 untouched)."""
    tc, sep, xw = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValue")
    tc.object, xw.name = plane_root, "XWipeVal"; kf_sock(xw.outputs[0], X_WIPE_KEYS); SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    x_proj = mnode(nt, "MULTIPLY", sep.outputs["X"], mnode(nt, "DIVIDE", 0.1415, mnode(nt, "ADD", sep.outputs["Y"], 0.1400)))
    diff = mnode(nt, "SUBTRACT", x_proj, xw.outputs[0])
    return mr(nt, diff, -0.00014, 0.00014, 0.0, 1.0) if keep_right else mr(nt, diff, -0.00014, 0.00014, 1.0, 0.0)
def wire_lens_aperture_clip(nt: Any, bsdf_out: Any, mat_out: Any, root_obj: Any, center: Vector, shadow_free: bool = False, r_in: float = CLIP_IN, r_out: float = CLIP_OUT) -> None:
    in_lens, tr, mx = mr(nt, radial_dist(nt, root_obj, center, True), r_in, r_out, 1.0, 0.0), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    links(nt, (in_lens, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf_out, mx.inputs[2]))
    if shadow_free: shadow_bypass(nt, mx.outputs["Shader"], mat_out)
    else: nt.links.new(mx.outputs["Shader"], mat_out.inputs["Surface"])

def _pw_eval(trk: tuple[tuple[float, float], ...], frame: float, smooth_all: bool) -> float:
    ff = float(frame)
    if ff <= trk[0][0]: return trk[0][1]
    for i in range(len(trk) - 1):
        f0, v0 = trk[i]; f1, v1 = trk[i + 1]
        if ff <= f1: return _lerp(v0, v1, _smooth(f0, f1, ff) if (smooth_all or 738.0 <= f0 < 752.0) else (ff - f0) / (f1 - f0))
    return trk[-1][1]
def bullet_tip_x_at(frame: float) -> float: return _pw_eval(BUL_TRACK, frame, False)
def bullet_flare_at(frame: float) -> float: return _pw_eval(FLARE_TRACK, frame, True)
def _hash01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF
    x ^= (x >> 13); x = (x * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def flare_weights(fl: float) -> tuple[float, float]:
    f = _clamp(fl, 0.0, 1.0)
    return (2.0 * f, 0.0) if f <= 0.5 else (2.0 * (1.0 - f), 2.0 * f - 1.0)
def _spine_from_raw(raw: list[tuple[float, float]], ts: list[float], ws: list[float]) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    n_st = len(ts)
    nms = [(-dr / max(1e-9, math.hypot(dx, dr)), dx / max(1e-9, math.hypot(dx, dr))) for j in range(n_st)
           for dx, dr in ((raw[min(n_st - 1, j + 1)][0] - raw[max(0, j - 1)][0], raw[min(n_st - 1, j + 1)][1] - raw[max(0, j - 1)][1]),)]
    sp = [(raw[j][0] - 0.5 * ws[0] * (1.0 - ts[j]) * nms[0][0], raw[j][1] - 0.5 * ws[0] * (1.0 - ts[j]) * nms[0][1]) for j in range(n_st)]
    return sp, nms
def _scroll_pts(x0: float, r0: float, s_len: float, a0: float, a1: float, p_exp: float, n_st: int) -> list[tuple[float, float]]:
    sub, x, r, ds = 160, x0, r0, s_len / 160.0; pts = [(x, r)]
    for k in range(1, sub + 1):
        phi = math.radians(a0 + (a1 - a0) * (((k - 0.5) / sub) ** p_exp)); x += math.cos(phi) * ds; r += math.sin(phi) * ds; pts.append((x, r))
    return [pts[round(j * sub / (n_st - 1))] for j in range(n_st)]
def petal_spine_data() -> tuple[list[float], list[float], list[tuple[float, float]], list[tuple[float, float]], list[tuple[float, float]], list[tuple[float, float]]]:
    """Smooth arc-length rolled copper mushroom scrolls (ZERO 90deg box-flaps) hugging enlarged compressed pulp wad."""
    n_st = 14; ts = [j / float(n_st - 1) for j in range(n_st)]; ws = [BUL_RAD * _lerp(0.13, 0.045, t) for t in ts]
    raw_m = _scroll_pts(-BUL_LEN * 0.336, BUL_RAD * 1.015, 0.00425, -4.0, 148.0, 1.48, n_st)
    raw_f = _scroll_pts(-BUL_LEN * 0.272, BUL_RAD * 1.040, 0.00545, 16.0, 214.0, 0.90, n_st)
    sp_m, nm_m = _spine_from_raw(raw_m, ts, ws); sp_f, nm_f = _spine_from_raw(raw_f, ts, ws)
    return ts, ws, sp_m, nm_m, sp_f, nm_f
_PET_TS, _PET_WS, _PET_SM, _PET_NM_M, _PET_SF, _PET_NM_F = petal_spine_data()
def _petal_env_pts(flare: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    wm, wf = flare_weights(flare); wb = 1.0 - wm - wf; og, ig = [], []
    for j, t in enumerate(_PET_TS):
        xb, rb_o, wj = _lerp(-BUL_LEN * 0.40, 0.0, t), BUL_RAD * (0.99 - 0.44 * (t ** 1.45)), _PET_WS[j]
        rb_i = max(0.0005, rb_o - wj); (xm, rm), (nxm, nrm), (xf, rf), (nxf, nrf) = _PET_SM[j], _PET_NM_M[j], _PET_SF[j], _PET_NM_F[j]
        og.append((wb * xb + wm * (xm + 0.5 * wj * nxm) + wf * (xf + 0.5 * wj * nxf), wb * rb_o + wm * (rm + 0.5 * wj * nrm) + wf * (rf + 0.5 * wj * nrf)))
        ig.append((wb * xb + wm * (xm - 0.5 * wj * nxm) + wf * (xf - 0.5 * wj * nxf), wb * rb_i + wm * max(0.0006, rm - 0.5 * wj * nrm) + wf * max(0.0006, rf - 0.5 * wj * nrf)))
    return og, ig
def bullet_front_dx(flare: float) -> float:
    og, ig = _petal_env_pts(flare); return max(px for px, _ in og + ig)
def bul_rad_at(dx: float, flare: float) -> float:
    """Exact radial envelope matching seamless Basis ogive, shortened shank, NoseFlareMid & NoseFlare."""
    if dx > bullet_front_dx(flare) + 0.0001 or dx < -BUL_LEN * (1.0 - 0.26 * flare): return 0.0
    r_sh = BUL_RAD * _lerp(1.0, 1.04, flare) if dx <= _lerp(-BUL_LEN * 0.40, -BUL_LEN * 0.272, flare) else 0.0
    og, ig = _petal_env_pts(flare); r_p = 0.0
    for pts in (og, ig):
        for i in range(len(pts) - 1):
            x0, r0 = pts[i]; x1, r1 = pts[i + 1]
            if (x0 - 1e-6 <= dx <= x1 + 1e-6) or (x1 - 1e-6 <= dx <= x0 + 1e-6):
                r_p = max(r_p, _lerp(r0, r1, 0.0 if abs(x1 - x0) < 1e-9 else _clamp((dx - x0) / (x1 - x0), 0.0, 1.0)))
    return max(r_sh, r_p)
def wad_pose_at(frame: float) -> tuple[float, float, float, float, float]:
    """Enlarged compressed wood-pulp wad hugged tightly inside rolled copper petal cup + leading tear wall x_wall."""
    ff = float(frame); xt, fl = bullet_tip_x_at(ff), bullet_flare_at(ff)
    wad_x = xt + bullet_front_dx(fl)
    sx, sz = 0.64 + 0.58 * (max(0.0, fl) ** 0.62), 0.38 + 0.80 * (max(0.0, fl) ** 0.92)
    return wad_x, sx, sz, sz, wad_x + 0.00240 * sx * _smooth(746.0, 754.0, ff)
def wad_rad_at(x0: float, frame: float) -> float:
    wad_x, sx, _, sz, x_wall = wad_pose_at(frame)
    w_vis = _smooth(746.0, 754.0, float(frame))
    if w_vis <= 1e-4 or x0 < wad_x - 0.0008 or x0 > x_wall: return 0.0
    u = _clamp((x0 - wad_x) / max(1e-5, x_wall - wad_x), 0.0, 1.0)
    return 0.0044 * sz * w_vis * math.sqrt(max(0.0, 1.0 - (u ** 1.8)))
def sheet_torn_at(x0: float, xt: float, dense: bool, tear_w: float = 0.0014) -> float:
    """Strict zero-pre-tear activation: torn == 0.0 for ALL x0 >= xt (zero vacuum cavern ahead of nose/wad)."""
    return _smooth(xt, xt - tear_w, x0) if dense else _smooth(xt - 0.0002, xt - 0.0024, x0)
def sheet_comp_at(x0: float, xt: float, dense: bool, tear_w: float = 0.0014) -> float:
    """C1-continuous bell compression: peaks flush on 1-ply x_tear so 15+ layers visibly bow +1.6mm ahead of wad."""
    if dense: return _smooth(xt - tear_w, xt, x0) * _smooth(xt + 0.0072, xt, x0)
    return _smooth(xt - 0.0016, xt, x0) * _smooth(xt + 0.0038, xt, x0)
def sheet_chord_lim(x0: float) -> float:
    r_c = CLIP_OUT + 0.0004
    return math.sqrt(max(0.0, r_c * r_c - x0 * x0))
def sheet_x_at(x0: float, si: int, z: float, u: float, torn: float, comp: float, dense: bool, bow_sig: float = 0.0054) -> float:
    """Shared local-X deformation (+1.6mm ahead-bow & +2.4mm torn 1-ply forward sweep; 2-ply bit-for-bit untouched)."""
    zn = z / 0.01142
    if dense:
        amp = 0.000070 + 0.000025 * ((si * 5) % 4) / 3.0
        f1, ph1, ph2 = 3.8 + 2.4 * (((si * 11) % 7) / 6.0), si * 2.39996, si * 4.173
        sw = 0.0024 * (0.84 + 0.32 * _hash01(si, 9))
        return x0 + amp * math.sin(f1 * math.pi * zn + ph1) + 0.000032 * math.sin(17.5 * math.pi * zn + ph2) + 0.0016 * comp * math.exp(-((z / bow_sig) ** 2.0)) + sw * torn * ((1.0 - u) ** 2.15)
    return x0 + 0.00028 * math.sin(4.8 * math.pi * zn + si * 1.18) + 0.000075 * math.sin(15.5 * math.pi * zn + si * 2.15) + 0.00078 * comp * math.exp(-((z / 0.0054) ** 2.0)) + 0.00068 * torn * ((1.0 - u) ** 2.4)
def eval_air_pocket_pose(bay_idx: int, bz0: float, rz0: float, fr: float) -> tuple[float, float, float, float, bool]:
    """Couple air pocket strictly inside deformed 2-ply trough; deflate BEFORE bullet or torn-sheet overlap."""
    xt, fl = bullet_tip_x_at(min(fr, 738.0)), bullet_flare_at(min(fr, 738.0))
    x0_l, x0_r = XS_2PLY[bay_idx], XS_2PLY[bay_idx + 1]
    t_l, t_r = sheet_torn_at(x0_l, xt, False), sheet_torn_at(x0_r, xt, False)
    c_l, c_r = sheet_comp_at(x0_l, xt, False), sheet_comp_at(x0_r, xt, False)
    z_lim_l, z_lim_r = max(1e-5, sheet_chord_lim(x0_l)), max(1e-5, sheet_chord_lim(x0_r))
    zs_l = max(bul_rad_at(x0_l - xt, fl) + 0.00065, 0.0024 + 0.0014 * fl) * t_l
    zs_r = max(bul_rad_at(x0_r - xt, fl) + 0.00065, 0.0024 + 0.0014 * fl) * t_r
    if x0_l < xt - 0.002: zs_l = max(zs_l, BUL_RAD + 0.00065)
    if x0_r < xt - 0.002: zs_r = max(zs_r, BUL_RAD + 0.00065)
    xl_s, xr_s = [], []
    for k_z in (-1.0, -0.5, 0.0, 0.5, 1.0):
        zs = bz0 + k_z * rz0
        ul = _clamp((abs(zs) - zs_l) / max(1e-5, z_lim_l - zs_l), 0.0, 1.0)
        ur = _clamp((abs(zs) - zs_r) / max(1e-5, z_lim_r - zs_r), 0.0, 1.0)
        xl_s.append(sheet_x_at(x0_l, bay_idx, zs, ul, t_l, c_l, False))
        xr_s.append(sheet_x_at(x0_r, bay_idx + 1, zs, ur, t_r, c_r, False))
    xl_max, xr_min = max(xl_s), min(xr_s); bx_mid = 0.5 * (xl_max + xr_min)
    max_rx = min(0.00072, max(0.0, 0.5 * (xr_min - xl_max) - 0.5 * THK_2PLY - 0.00024))
    pop_near = _smooth(xt + 0.0036, xt + 0.0014, bx_mid) if abs(bz0) < 0.0054 else 0.0
    bul_overlap = (bx_mid - max_rx <= xt + 0.0012) and (abs(bz0) - rz0 <= max(BUL_RAD + 0.0005, max(zs_l, zs_r) + 0.00025))
    alive_fac = max(0.0, 1.0 - pop_near) if (not bul_overlap and max_rx >= 0.00016) else 0.0
    if alive_fac < 0.08: return (bx_mid, 0.0, 0.0, 0.0, False)
    sx, sy, sz = min(max_rx, 0.00072 * (0.30 + 0.70 * alive_fac)), 0.00078 * (0.35 + 0.65 * alive_fac), rz0 * (0.45 + 0.55 * alive_fac)
    r_air_lim = LENS_R_MID - 0.0008
    if math.hypot(bx_mid + sx, abs(bz0) + sz) > r_air_lim:
        sz = max(0.0003, min(sz, math.sqrt(max(0.0, r_air_lim ** 2 - (bx_mid + sx) ** 2)) - abs(bz0)))
    return (bx_mid, sx, sy, sz, sz >= 0.0004)

def _build_air_pillow_mat(plane_root: Any, root_obj: Any, center: Vector) -> bpy.types.Material:
    """Organic 3D Fresnel quilted air-cell pillow material (cyan-ice grazing rim + specular depth + hollow core)."""
    m, nt, out = new_mat("Mat_V21_Macro2PlyAirPockets"); n = nt.nodes.new
    tr, em, gl, mx_eg, mx_al, lw, gm, val = (n(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeEmission", "ShaderNodeBsdfGlossy", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeLayerWeight", "ShaderNodeNewGeometry", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value, em.inputs["Strength"].default_value = 0.34, 3.2
    rim_f = mnode(nt, "POWER", mnode(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.5, clamp=True)
    fres = mnode(nt, "POWER", mnode(nt, "MAXIMUM", lw.outputs["Fresnel"], 1e-4), 1.4, clamp=True)
    nt.links.new(mix_rgba(nt, rim_f, (0.08, 0.64, 0.92, 1.0), (0.48, 0.98, 1.00, 1.0)), em.inputs["Color"])
    gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.76, 0.96, 1.00, 1.0), 0.10
    links(nt, (mr(nt, fres, 0.05, 0.85, 0.18, 0.55), mx_eg.inputs["Fac"]), (em.outputs["Emission"], mx_eg.inputs[1]), (gl.outputs["BSDF"], mx_eg.inputs[2]))
    front_m = mnode(nt, "SUBTRACT", 1.0, gm.outputs["Backfacing"], clamp=True)
    alpha = mnode(nt, "MULTIPLY", mnode(nt, "MULTIPLY_ADD", rim_f, 0.52, 0.045, clamp=True), mnode(nt, "MULTIPLY", front_m, mnode(nt, "MULTIPLY", val.outputs[0], x_wipe_mask(nt, plane_root, False), clamp=True), clamp=True), clamp=True)
    links(nt, (alpha, mx_al.inputs["Fac"]), (tr.outputs["BSDF"], mx_al.inputs[1]), (mx_eg.outputs["Shader"], mx_al.inputs[2]))
    wire_lens_aperture_clip(nt, mx_al.outputs["Shader"], out, root_obj, center, shadow_free=True)
    kf_sock(val.outputs[0], ((1, 0.0), (645, 0.0), (654, 1.0), (748, 1.0), (749, 0.0), (TF, 0.0)))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); return m

def _build_pulp_mat(name: str, plane_root: Any, root_obj: Any, center: Vector, bc: tuple[float, ...], bc2: tuple[float, ...], ec: tuple[float, ...], em_max: float, ok: list[tuple[int, float]], wipe_mode: str = "", ns_scale: float = 240.0, b_str: float = 0.56, tc_obj: Any = None, r_in: float = CLIP_IN, r_out: float = CLIP_OUT) -> bpy.types.Material:
    m, nt, out = new_mat(name); n = nt.nodes.new
    bsdf, tr, mx, tc, mp, ns, ns_f, bmp, lw, ov = (n(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeLayerWeight", "ShaderNodeValue"))
    tc.name = "PulpFiberTC"
    if tc_obj is not None: tc.object = tc_obj
    mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = (1.0, 1.0, 2.4), ns_scale, 8.0, 0.65
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = ns_scale * 2.2, 6.0, b_str, 0.00042
    links(nt, (tc.outputs["Object"], mp.inputs["Vector"]), (mp.outputs["Vector"], ns.inputs["Vector"]), (tc.outputs["Object"], ns_f.inputs["Vector"]))
    fib_h = mix_float(nt, 0.38, ns.outputs["Fac"], ns_f.outputs["Fac"])
    links(nt, (fib_h, bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]))
    nt.links.new(mix_rgba(nt, fib_h, bc, bc2), bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = 0.90, 0.34
    for k, v in (("Specular IOR Level", 0.14), ("Sheen Weight", 0.38)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    op_s = mnode(nt, "MULTIPLY", ov.outputs[0], x_wipe_mask(nt, plane_root, wipe_mode == "right"), clamp=True) if wipe_mode else ov.outputs[0]
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = ec
        nt.links.new(mnode(nt, "MULTIPLY", op_s, mnode(nt, "MULTIPLY_ADD", lw.outputs["Facing"], em_max * 0.68, em_max * 0.32)), bsdf.inputs["Emission Strength"])
    links(nt, (op_s, mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2]))
    wire_lens_aperture_clip(nt, mx.outputs["Shader"], out, root_obj, center, shadow_free=True, r_in=r_in, r_out=r_out)
    kf_sock(ov.outputs[0], ok); SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED"); return m

def build_phase_air_and_pulp(col: Any, plane_root: Any, root_obj: Any, center: Vector) -> dict[str, Any]:
    """Build coupled Fresnel 2-ply air pillows, 7-ply 2-ply sheets, 66-ply bowed/swept 1-ply wood pulp & enlarged flush wad."""
    m_air = _build_air_pillow_mat(plane_root, root_obj, center)
    ok2, ok1, okw = [(1, 0.0), (645, 0.0), (654, 1.0), (748, 1.0), (749, 0.0), (TF, 0.0)], [(1, 0.0), (717, 0.0), (718, 1.0), (866, 1.0), (875, 0.0), (TF, 0.0)], [(1, 0.0), (746, 0.0), (754, 1.0), (868, 1.0), (875, 0.0), (TF, 0.0)]
    m_2p = _build_pulp_mat("Mat_V21_Macro2PlySheets", plane_root, root_obj, center, (0.95, 0.96, 0.98, 1.0), (0.82, 0.87, 0.91, 1.0), (0.72, 0.95, 1.00, 1.0), 0.18, ok2, "left", 210.0, 0.46, plane_root)
    m_1a = _build_pulp_mat("Mat_V21_Macro1PlyWoodA", plane_root, root_obj, center, (0.76, 0.58, 0.34, 1.0), (0.62, 0.44, 0.24, 1.0), (0.88, 0.68, 0.38, 1.0), 0.06, ok1, "right", 280.0, 0.58, plane_root)
    m_1b = _build_pulp_mat("Mat_V21_Macro1PlyWoodB", plane_root, root_obj, center, (0.62, 0.45, 0.25, 1.0), (0.48, 0.33, 0.17, 1.0), (0.78, 0.58, 0.30, 1.0), 0.05, ok1, "right", 310.0, 0.60, plane_root)
    m_wd = _build_pulp_mat("Mat_V21_MacroPulpWad", plane_root, root_obj, center, (0.56, 0.42, 0.25, 1.0), (0.42, 0.30, 0.16, 1.0), (0.70, 0.52, 0.28, 1.0), 0.04, okw, "", 680.0, 0.72, None, LENS_R_MID + 0.00065, LENS_R_MID + 0.00085)
    m_wk = _build_pulp_mat("Mat_V21_MacroWakeFringe", plane_root, root_obj, center, (0.28, 0.19, 0.095, 1.0), (0.15, 0.095, 0.048, 1.0), (0.32, 0.21, 0.10, 1.0), 0.014, okw, "right", 460.0, 0.70, plane_root)
    # 1) Organic quilted pillow air cells coupled directly to adjacent 2-ply sheet midpoints (glossy=False kills lime-green bullet tint!)
    pil_frs, bm_b, unit_specs, by_p = (646, 656, 666, 676, 686, 696, 706, 718, 730, 748), bmesh.new(), [], 0.0032
    for bay_i, bz0, rz0 in PIL_SPECS:
        bx0, sx0, sy0, sz0, _ = eval_air_pocket_pose(bay_i, bz0, rz0, float(pil_frs[0]))
        nvs, u_cos = bmesh.ops.create_uvsphere(bm_b, u_segments=20, v_segments=14, radius=1.0)["verts"], []
        for v in nvs:
            nx, ny, nz = v.co.x, v.co.y, v.co.z; zn = _clamp(abs(nz), 0.0, 1.0)
            pinch = (1.0 - 0.30 * (zn ** 2.2)) * (1.0 + 0.06 * math.cos(4.0 * math.atan2(ny, nx)) * (1.0 - zn * zn))
            ux, uy, uz = nx * pinch, ny * pinch, math.copysign(zn ** 0.90, nz)
            u_cos.append((ux, uy, uz)); v.co = Vector((bx0 + ux * sx0, by_p + uy * sy0, bz0 + uz * sz0))
        unit_specs.append((nvs, u_cos, bay_i, bz0, rz0))
    bm_b.verts.index_update(); idx_specs = [([v.index for v in nvs], u_cos, bay_i, bz0, rz0) for nvs, u_cos, bay_i, bz0, rz0 in unit_specs]
    for f in bm_b.faces: f.smooth = True
    bub_o = finish_mesh("Hero_V21_MacroAirBubbles", bm_b, [m_air], col, plane_root, recalc=False)
    bub_o.visible_glossy = False; bub_o.visible_diffuse = False; bub_o.shape_key_add(name="Basis", from_mix=False)
    for k_i, fr in enumerate(pil_frs[1:]):
        sk = bub_o.shape_key_add(name=f"Pop_{fr}", from_mix=False)
        for v_ids, u_cos, bay_i, bz0, rz0 in idx_specs:
            bx, sx, sy, sz, _ = eval_air_pocket_pose(bay_i, bz0, rz0, float(fr))
            for idx, (ux, uy, uz) in zip(v_ids, u_cos): sk.data[idx].co = Vector((bx + ux * sx, by_p + uy * sy, bz0 + uz * sz))
        for m_i, fm in enumerate(pil_frs): sk.value = 1.0 if (m_i == k_i + 1) else 0.0; sk.keyframe_insert("value", frame=fm)
    SA.set_fcurve_interp(bub_o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(bub_o, [(646, 748)], total_frames=TF)
    # 2) Flush-clipped 2-ply (7 layers) & full-aperture 1-ply (66 layers) with +1.6mm ahead-bow & +2.4mm feathered torn sweep
    def _build_sheet_stack(name: str, xs: list[float], thk: float, y0: float, y1: float, mats: list[Any], sample_frs: tuple[int, ...], vis_w: tuple[int, int], dense: bool) -> bpy.types.Object:
        nz = 32 if dense else 36
        def _verts_at(fr: float) -> list[Vector]:
            fe = fr if dense else min(fr, 738.0)
            xt, fl, out_v, y_mid = bullet_tip_x_at(fe), bullet_flare_at(fe), [], 0.5 * (y0 + y1)
            wad_x, _, _, sz_w, x_wall = wad_pose_at(fe); w_vis = _smooth(746.0, 754.0, fe); ef = (w_vis * _smooth(0.56, 0.24, fl)) if dense else 0.0
            x_ref, x_bf, tear_w, bow_sig, r_w0 = ((x_wall - _lerp(0.00155, 0.00195, ef)) if dense else xt), xt + bullet_front_dx(fl), _lerp(0.0014, 0.0009, ef), _lerp(0.0054, 0.0034, ef), 0.0044 * sz_w * w_vis
            dx_tail, dx_pet, dy_y0 = -BUL_LEN * (1.0 - 0.26 * fl), -0.46 * BUL_LEN * (1.0 - 0.26 * fl), max(0.0, y0 - BUL_Y)
            for si, x0 in enumerate(xs):
                torn, comp, dx = sheet_torn_at(x0, x_ref, dense, tear_w), sheet_comp_at(x0, x_ref, dense, tear_w), x0 - xt
                thk_i = thk * (0.94 + 0.14 * (((si * 7) % 5) / 4.0)) if dense else thk
                if dense:
                    sw_i = 0.0024 * (0.84 + 0.32 * _hash01(si, 9)); dx_tip = (x0 + 0.0016 * comp + sw_i * torn) - xt
                    rb = max(bul_rad_at(dx, fl), bul_rad_at(0.5 * (dx + dx_tip), fl), bul_rad_at(dx_tip, fl))
                    rb_s = max(rb, bul_rad_at(dx_tip - 0.5 * thk_i - 0.00010, fl), bul_rad_at(dx_tip + 0.5 * thk_i + 0.00010, fl))
                    rb_lim = max(max(0.0, rb - 0.00020), (math.sqrt(max(0.0, rb_s * rb_s - dy_y0 * dy_y0)) + 0.00010) if rb_s > dy_y0 else 0.0)
                    rw, z_lim = _lerp(max(wad_rad_at(x0, fe), wad_rad_at(x0 + 0.5 * sw_i * torn, fe), wad_rad_at(x0 + sw_i * torn, fe)), max(wad_rad_at(x_ef := x0 + 0.0016 * comp * 0.72 + sw_i * torn, fe), wad_rad_at(0.5 * (x0 + x_ef), fe)), ef), CLIP_OUT + 0.0006
                else:
                    rb, rb_lim, rw, z_lim = bul_rad_at(dx, fl), 0.0, 0.0, sheet_chord_lim(x0)
                for sgn in (1.0, -1.0):
                    if dense:
                        tag = 1 if sgn > 0 else 2; fray = (_hash01(si, tag) * 2.0 - 1.0) * 0.00062; rw_l = max(0.0, rw - 0.00020)
                        z_body = max(rb_lim, rw_l, (BUL_RAD * 0.88 + 0.35 * fray) if dx < dx_pet else 0.0)
                        z_wake = _clamp(BUL_RAD * _lerp(0.76, 0.50, _clamp((dx_tail - dx) / 0.0075, 0.0, 1.0)) + fray, 0.00110, BUL_RAD * 0.92)
                        z_start = _lerp(z_body, z_wake, _smooth(dx_tail - 0.0002, dx_tail - 0.0022, dx)) * torn
                        if torn > 0.02: z_start = max(z_start, rb_lim, rw_l)
                        y_flut, tip_min, u_tap = (_hash01(si, tag + 6) * 2.0 - 1.0) * 0.00034, _lerp(0.05, 0.22, _hash01(si, tag + 2)), _lerp(0.18, 0.36, _hash01(si, tag + 4))
                    else:
                        z_start = max(rb + 0.00065, 0.0024 + 0.0014 * fl) * torn
                        if x0 < xt - 0.002: z_start = max(z_start, BUL_RAD + 0.00065)
                        if (z_lim < 0.0016) or (z_lim - z_start < 0.0016):
                            z_hide = sgn * math.sqrt(max(0.0, (CLIP_OUT + 0.0018) ** 2 - min(x0 * x0, CLIP_OUT * CLIP_OUT)))
                            for iz in range(nz):
                                z_p = z_hide + sgn * 0.00001 * iz
                                for dx_t, yy in ((-0.00001, y_mid - 0.00001), (0.00001, y_mid - 0.00001), (0.00001, y_mid + 0.00001), (-0.00001, y_mid + 0.00001)): out_v.append(Vector((x0 + dx_t, yy, z_p)))
                            continue
                        y_flut, tip_min, u_tap = 0.00028 * math.sin(9.0 * si + 2.5 * sgn), 0.15, 0.22
                    for iz in range(nz):
                        u = iz / float(nz - 1); z = sgn * _lerp(z_start, z_lim, u); x = sheet_x_at(x0, si, z, u, torn, comp, dense, bow_sig)
                        t_w, dy_f = thk_i * _lerp(1.0, _lerp(tip_min, 1.0, _smooth(0.0, u_tap, u)), torn), y_flut * torn * ((1.0 - u) ** 2.6)
                        if dense and torn <= 0.02 and (az := abs(z)) < 0.0042:
                            x_dom = (wad_x + (x_wall - wad_x) * (max(0.0, 1.0 - (az / r_w0) ** 2) ** (1.0 / 1.8))) if (r_w0 > 1e-6 and az < r_w0) else wad_x
                            x += max(0.0, _lerp(max(x_bf, x_wall), max(x_bf, x_dom) + max(0.0, x0 - x_ref) * 0.65, ef) + 0.00004 - (x - 0.5 * t_w)) * _lerp(_smooth(0.0042, 0.0018, az), _smooth(0.0034, 0.0012, az), ef)
                        yf = _lerp(1.0, _lerp(0.45, 1.0, _smooth(0.0, u_tap, u)), torn) if dense else 1.0
                        ya, yb = y_mid + (y0 - y_mid) * yf + dy_f, y_mid + (y1 - y_mid) * yf + dy_f
                        for dx_t, yy in ((-0.5 * t_w, ya), (0.5 * t_w, ya), (0.5 * t_w, yb), (-0.5 * t_w, yb)): out_v.append(Vector((x + dx_t, yy, z)))
            return out_v
        bm = bmesh.new(); bvs = [bm.verts.new(c) for c in _verts_at(float(sample_frs[0]))]; stride = nz * 4
        for si in range(len(xs) * 2):
            base, mi = si * stride, (si // 2) % len(mats)
            for iz in range(nz - 1):
                r0, r1 = base + iz * 4, base + (iz + 1) * 4
                for j in range(4): f = bm.faces.new((bvs[r0 + j], bvs[r0 + (j + 1) % 4], bvs[r1 + (j + 1) % 4], bvs[r1 + j])); f.smooth, f.material_index = True, mi
            for cap in ((bvs[base], bvs[base + 1], bvs[base + 2], bvs[base + 3]), (bvs[base + (nz - 1) * 4], bvs[base + (nz - 1) * 4 + 3], bvs[base + (nz - 1) * 4 + 2], bvs[base + (nz - 1) * 4 + 1])):
                fc = bm.faces.new(cap); fc.smooth, fc.material_index = False, mi
        o = finish_mesh(name, bm, mats, col, plane_root); o.shape_key_add(name="Basis", from_mix=False)
        for ki, fr in enumerate(sample_frs[1:]):
            sk = o.shape_key_add(name=f"SK_{fr}", from_mix=False)
            for idx, c in enumerate(_verts_at(float(fr))): sk.data[idx].co = c
            for mi, fm in enumerate(sample_frs): sk.value = 1.0 if (mi == ki + 1) else 0.0; sk.keyframe_insert("value", frame=fm)
        SA.set_fcurve_interp(o.data.shape_keys, "LINEAR"); SA.keyframe_visibility(o, [vis_w], total_frames=TF); return o
    s2_o = _build_sheet_stack("Hero_V21_Macro2PlyLayers", XS_2PLY, THK_2PLY, 0.0018, 0.0046, [m_2p], pil_frs, (646, 748), False)
    s1_frs = tuple(sorted(set(list(range(718, 876, 3)) + list(range(738, 753, 2)) + [718, 730, 748, 756, 765, 812, 855, 875])))
    s1_o = _build_sheet_stack("Hero_V21_Macro1PlyPulp", XS_1PLY, THK_1PLY, 0.0021, 0.0052, [m_1a, m_1b], s1_frs, (718, 875), True)
    # 3) Enlarged 5-lobe compressed wood-pulp wad hugged tightly inside rolled copper petal cup
    bm_w = bmesh.new()
    for xo, rx_w, r_w, ph in ((-0.00085, 0.00072, 0.0029, 3.6), (-0.00010, 0.00088, 0.00385, 1.1), (0.00062, 0.00095, 0.0044, 2.7), (0.00130, 0.00086, 0.0038, 4.4), (0.00182, 0.00065, 0.0026, 0.5)):
        for v in bmesh.ops.create_uvsphere(bm_w, u_segments=24, v_segments=14, radius=1.0)["verts"]:
            nx, ny, nz = v.co.x, v.co.y, v.co.z; th = math.atan2(nz, ny)
            rag = 1.0 + 0.08 * math.sin(7.0 * th + ph) + 0.05 * math.cos(13.0 * th - 0.6 * ph)
            v.co = Vector((xo + rx_w * nx, r_w * 0.78 * ny * rag, r_w * nz * rag))
    for f in bm_w.faces: f.smooth = True
    wad_o = finish_mesh("Hero_V21_MacroPulpWad", bm_w, [m_wd], col, plane_root, recalc=False)
    if (ftc := m_wd.node_tree.nodes.get("PulpFiberTC")) is not None: ftc.object = wad_o
    for fr in sorted(set(list(range(748, 876, 4)) + [748, 756, 765, 812, 855, 875])):
        wx, sx, sy, sz, _ = wad_pose_at(float(fr)); wad_o.location, wad_o.scale = Vector((wx, BUL_Y, 0.0)), Vector((sx, sy, sz))
        wad_o.keyframe_insert("location", frame=fr); wad_o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(wad_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(wad_o, [(748, 875)], total_frames=TF)
    return {"air_bubbles": bub_o, "loose_2ply": s2_o, "packed_1ply": s1_o, "pulp_wad": wad_o, "wake_mat": m_wk}
