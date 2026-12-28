"""p15_xray_core.py — Beat 2 & 5A Recessed Aperture X-Ray Ball, 9mm Mushroom Cavity & 3D Jagged Fracture Veins (<= 350L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import p15_contract as C, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
VIS_B2, VIS_B5A, VIS_SHARDS = (402, 556), (914, 1044), (1008, 1044)
VIS_XRAY, R_AP, R_CUT, R_VEIN_MAX = (VIS_B2, VIS_B5A), 0.0840, 0.0802, 0.0772
X_AP = math.sqrt(max(1e-6, C.BALL_RAD * C.BALL_RAD - R_AP * R_AP))  # +0.06969m on intact sphere
def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _core_rad(th: float) -> float:
    return 0.0415 + 0.0062 * math.cos(th - 0.40) + 0.0042 * math.cos(2.0 * th + 1.25) + 0.0018 * math.sin(3.0 * th)
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _kf_val(nt: Any, keys: list[tuple[int, float]], interp: str = "BEZIER") -> Any:
    sock = nt.nodes.new("ShaderNodeValue").outputs[0]
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type=("AUTO_CLAMPED" if interp == "BEZIER" else None)); return sock
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs: bs.inputs[k].default_value = v
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _apply_ao(nt: Any, col: Any, dist: float = 0.022, lo: float = 0.44) -> Any:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local = True; ao.inputs["Distance"].default_value = float(dist)
    nt.links.new(col, ao.inputs["Color"]); return _mix_c(nt, 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0), blend="MULTIPLY")
def _wire_tr(nt: Any, surf: Any, out: Any, alpha: Any = None, shadow_pass: bool = True, cull_bf: bool = False) -> None:
    def _mx(fac: Any, a: Any, b: Any) -> Any:
        m = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(fac, m.inputs["Fac"]); nt.links.new(a, m.inputs[1]); nt.links.new(b, m.inputs[2]); return m.outputs["Shader"]
    if cull_bf: surf = _mx(nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], surf, nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"])
    if alpha is not None: surf = _mx(alpha, nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"], surf)
    if shadow_pass: surf = _mx(nt.nodes.new("ShaderNodeLightPath").outputs["Is Shadow Ray"], surf, nt.nodes.new("ShaderNodeBsdfTransparent").outputs["BSDF"])
    nt.links.new(surf, out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, smooth: bool | None = True, recalc: bool = False, shadow: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth is not None: [setattr(f, "smooth", smooth) for f in bm.faces]
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _hide_intact_during_xray(intact_ball_obj: Any, tf: int) -> None:
    if intact_ball_obj is None: return
    intact_wins = [(1, VIS_B2[0] - 1), (VIS_B2[1] + 1, VIS_B5A[0] - 1), (VIS_B5A[1] + 1, int(C.EV["ball_explode"]) - 1)]
    for o in (list(intact_ball_obj) if isinstance(intact_ball_obj, (list, tuple)) else [intact_ball_obj]):
        if o is None: continue
        if (ad := getattr(o, "animation_data", None)) is not None and ad.action is not None:
            for fc in list(SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))):
                if getattr(fc, "data_path", "") in ("hide_render", "hide_viewport"):
                    while len(fc.keyframe_points) > 0: fc.keyframe_points.remove(fc.keyframe_points[0])
        SA.keyframe_visibility(o, intact_wins, total_frames=tf)
        for ch in [c for c in getattr(o, "children_recursive", ()) if getattr(c, "type", "") == "MESH"]:
            ch_ad = getattr(ch, "animation_data", None); hr = next((fc for fc in SA.iter_action_fcurves(ch_ad.action, getattr(ch_ad, "action_slot", None)) if getattr(fc, "data_path", "") == "hide_render"), None) if (ch_ad and ch_ad.action) else None
            for w0, w1 in VIS_XRAY:
                for fr, hv in ((w0 - 1, bool(round(hr.evaluate(w0 - 1))) if hr else bool(ch.hide_render)), (w0, True), (w1, True), (w1 + 1, bool(round(hr.evaluate(w1 + 1))) if hr else bool(ch.hide_render))): ch.hide_render = ch.hide_viewport = hv; ch.keyframe_insert("hide_render", frame=fr); ch.keyframe_insert("hide_viewport", frame=fr)
            SA.set_fcurve_interp(ch, interp="CONSTANT", data_paths=("hide_render", "hide_viewport"))
def _wire_cut_cavity_and_rim(nt: Any, bs: Any, out: Any, ball_root: Any, by_keys: list[tuple[int, float]], b5_keys: list[tuple[int, float]], ck_keys: list[tuple[int, float]], base_col: Any, allow_cut: bool = True) -> None:
    """Strictly aperture-gated (|x|<=2.8mm, r<=R_CUT-1.8mm) cavity cutout: Beat 2 smooth 9mm trough, Beat 5A jagged rough bore."""
    if not allow_cut:
        nt.links.new(base_col, bs.inputs["Base Color"]); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return
    sep, ns, ns_j = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    tv = _tex_vec(nt, ball_root); nt.links.new(tv, sep.inputs["Vector"]); nt.links.new(tv, ns.inputs["Vector"]); nt.links.new(tv, ns_j.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 95.0, 5.0; ns_j.inputs["Scale"].default_value, ns_j.inputs["Detail"].default_value, ns_j.inputs["Roughness"].default_value, ns_j.inputs["Distortion"].default_value = 34.0, 8.0, 0.75, 0.65
    by_s, is5, ck_s, y_s, z_s, x_s = _kf_val(nt, by_keys), _kf_val(nt, b5_keys, interp="CONSTANT"), _kf_val(nt, ck_keys), sep.outputs["Y"], sep.outputs["Z"], sep.outputs["X"]
    z_abs = _mn(nt, "ADD", _mn(nt, "MULTIPLY", _mn(nt, "ABSOLUTE", z_s), _mn(nt, "SUBTRACT", 1.0, is5, True)), _mn(nt, "MULTIPLY", _mn(nt, "ABSOLUTE", _mn(nt, "ADD", z_s, _mr(nt, ns_j.outputs["Fac"], 0.0, 1.0, -0.0018, 0.0018, smooth=False))), is5))
    r_yz = _mn(nt, "SQRT", _mn(nt, "ADD", _mn(nt, "POWER", y_s, 2.0), _mn(nt, "POWER", z_s, 2.0)))
    fg = _mn(nt, "MULTIPLY", _mr(nt, _mn(nt, "ABSOLUTE", x_s), 0.0028, 0.0052, 1.0, 0.0), _mr(nt, r_yz, R_CUT - 0.0022, R_CUT - 0.0006, 1.0, 0.0), True)
    r2 = _mn(nt, "ADD", _mn(nt, "ADD", 0.0070, _mn(nt, "MULTIPLY", _mr(nt, y_s, -R_CUT, C.Y_9MM_STOP - C.Y_BALL_CENTER, 0.0, 1.0, smooth=False), -0.0014)), _mr(nt, ns.outputs["Fac"], 0.0, 1.0, -0.00022, 0.00022, smooth=False))
    r5 = _mn(nt, "ADD", _mn(nt, "ADD", 0.0044, _mn(nt, "MULTIPLY", _mr(nt, y_s, -R_CUT, 0.055, 0.0, 1.0, smooth=False), -0.0012)), _mn(nt, "ADD", _mr(nt, ns_j.outputs["Fac"], 0.0, 1.0, -0.0020, 0.0026, smooth=False), _mr(nt, ns.outputs["Fac"], 0.0, 1.0, -0.0009, 0.0009, smooth=False)))
    rc = _mn(nt, "ADD", _mn(nt, "MULTIPLY", r2, _mn(nt, "SUBTRACT", 1.0, is5, True)), _mn(nt, "MULTIPLY", r5, is5))
    dc = _mn(nt, "SQRT", _mn(nt, "ADD", _mn(nt, "POWER", _mn(nt, "DIVIDE", z_abs, _mn(nt, "MAXIMUM", rc, 0.0018)), 2.0), _mn(nt, "POWER", _mn(nt, "DIVIDE", _mn(nt, "MAXIMUM", _mn(nt, "SUBTRACT", y_s, by_s), 0.0), 0.0036), 2.0)))
    act = _mr(nt, by_s, -R_CUT - 0.001, -R_CUT + 0.003, 0.0, 1.0)
    cut_a, rim_b = _mn(nt, "SUBTRACT", 1.0, _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, dc, 0.95, 1.03, 1.0, 0.0), fg, True), act, True), True), _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, dc, 0.97, 1.32, 1.0, 0.0), fg, True), act, True)
    vig = _mix_c(nt, _mn(nt, "MULTIPLY", fg, _mr(nt, r_yz, R_CUT - 0.012, R_CUT, 0.0, 0.36), True), base_col, (0.04, 0.036, 0.034, 1.0))
    nt.links.new(_mix_c(nt, _mn(nt, "MULTIPLY", rim_b, 0.56, True), vig, _mix_c(nt, is5, (0.060, 0.065, 0.075, 1.0), (0.045, 0.030, 0.022, 1.0))), bs.inputs["Base Color"])
    np_ = _mr(nt, _mn(nt, "ABSOLUTE", _mn(nt, "SUBTRACT", y_s, by_s)), 0.0, 0.012, 1.0, 0.0)
    em2 = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", rim_b, np_, True), _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", 1.0, is5, True), 1.1))
    em5 = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mr(nt, dc, 0.96, 1.48, 1.0, 0.0), _mn(nt, "MULTIPLY", _mr(nt, ns_j.outputs["Fac"], 0.44, 0.78, 0.02, 1.0), _mn(nt, "MULTIPLY", np_, _mn(nt, "MULTIPLY", fg, is5, True), True), True), True), _mn(nt, "MULTIPLY", ck_s, 2.4))
    _set_bsdf(bs, **{"Emission Color": (1.0, 0.24, 0.002, 1.0)}); nt.links.new(_mn(nt, "ADD", em2, em5), bs.inputs["Emission Strength"]); _wire_tr(nt, bs.outputs["BSDF"], out, alpha=cut_a, shadow_pass=False)
def _build_cut_materials(ball_root: Any, by_keys: list[tuple[int, float]], b5_keys: list[tuple[int, float]], ck_keys: list[tuple[int, float]]) -> list[bpy.types.Material]:
    """Opaque cobalt coverstock + mineral-grained cast resin + beveled sintered graphite-ironstone composite weight-block core."""
    m_cov, nt1, out1 = _new_mat("Mat_P15_XRay_Coverstock")
    bs1, nw1, vs1, va1, ns1, lw1, mf1, rmp1, bmp1 = (nt1.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeVectorMath", "ShaderNodeVectorMath", "ShaderNodeTexNoise", "ShaderNodeLayerWeight", "ShaderNodeMix", "ShaderNodeValToRGB", "ShaderNodeBump"))
    tv1 = _tex_vec(nt1, ball_root); nw1.inputs["Scale"].default_value, nw1.inputs["Detail"].default_value, nw1.inputs["Distortion"].default_value = 18.0, 6.0, 1.8
    vs1.operation, vs1.inputs[3].default_value, va1.operation = "SCALE", 0.052, "ADD"; ns1.inputs["Scale"].default_value, ns1.inputs["Detail"].default_value, ns1.inputs["Roughness"].default_value, ns1.inputs["Distortion"].default_value = 26.0, 8.0, 0.56, 2.8
    lw1.inputs["Blend"].default_value, mf1.data_type, mf1.clamp_factor, mf1.inputs[0].default_value = 0.28, "FLOAT", True, 0.22
    nt1.links.new(tv1, nw1.inputs["Vector"]); nt1.links.new(nw1.outputs["Color"], vs1.inputs[0]); nt1.links.new(tv1, va1.inputs[0]); nt1.links.new(vs1.outputs["Vector"], va1.inputs[1]); nt1.links.new(va1.outputs["Vector"], ns1.inputs["Vector"])
    nt1.links.new(ns1.outputs["Fac"], mf1.inputs[2]); nt1.links.new(lw1.outputs["Facing"], mf1.inputs[3])
    cr1 = rmp1.color_ramp; cr1.elements[0].position, cr1.elements[0].color = 0.18, (0.004, 0.010, 0.056, 1.0); cr1.elements[1].position, cr1.elements[1].color = 0.42, (0.012, 0.068, 0.310, 1.0); cr1.elements.new(0.60).color = (0.010, 0.220, 0.195, 1.0); cr1.elements.new(0.76).color = (0.155, 0.024, 0.320, 1.0); cr1.elements.new(0.90).color = (0.240, 0.460, 0.620, 1.0)
    nt1.links.new(mf1.outputs[0], rmp1.inputs["Fac"]); bmp1.inputs["Strength"].default_value, bmp1.inputs["Distance"].default_value = 0.014, 0.00018; nt1.links.new(ns1.outputs["Fac"], bmp1.inputs["Height"]); nt1.links.new(bmp1.outputs["Normal"], bs1.inputs["Normal"])
    _set_bsdf(bs1, Metallic=0.34, Roughness=0.08, **{"Specular IOR Level": 0.68, "Coat Weight": 1.0, "Coat Roughness": 0.035, "Coat IOR": 1.58})
    nt1.links.new(_apply_ao(nt1, rmp1.outputs["Color"], 0.020, 0.55), bs1.inputs["Base Color"]); nt1.links.new(bs1.outputs["BSDF"], out1.inputs["Surface"])
    m_res, nt2, out2 = _new_mat("Mat_P15_XRay_ResinCore")
    bs2, ns2, ns2f, bmp2 = (nt2.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump"))
    tv2 = _tex_vec(nt2, ball_root, (18.0, 18.0, 18.0))
    ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value = 18.0, 10.0, 0.72; ns2f.inputs["Scale"].default_value, ns2f.inputs["Detail"].default_value, ns2f.inputs["Roughness"].default_value = 96.0, 10.0, 0.78
    for nd in (ns2, ns2f): nt2.links.new(tv2, nd.inputs["Vector"])
    res_b = _mix_c(nt2, ns2.outputs["Fac"], (0.175, 0.165, 0.150, 1.0), (0.275, 0.255, 0.228, 1.0))
    res_col = _apply_ao(nt2, _mix_c(nt2, _mr(nt2, ns2f.outputs["Fac"], 0.56, 0.84, 0.0, 0.34), res_b, (0.33, 0.305, 0.275, 1.0)), 0.024, 0.38)
    bmp2.inputs["Strength"].default_value, bmp2.inputs["Distance"].default_value = 0.58, 0.0011
    nt2.links.new(_mn(nt2, "ADD", _mn(nt2, "MULTIPLY", ns2.outputs["Fac"], 0.55), _mn(nt2, "MULTIPLY", ns2f.outputs["Fac"], 0.45)), bmp2.inputs["Height"])
    nt2.links.new(bmp2.outputs["Normal"], bs2.inputs["Normal"]); nt2.links.new(_mr(nt2, ns2f.outputs["Fac"], 0.25, 0.75, 0.66, 0.84), bs2.inputs["Roughness"])
    _set_bsdf(bs2, Metallic=0.0, Roughness=0.74, **{"Specular IOR Level": 0.24, "Subsurface Weight": 0.015, "Subsurface Scale": 0.003, "Coat Weight": 0.0})
    _wire_cut_cavity_and_rim(nt2, bs2, out2, ball_root, by_keys, b5_keys, ck_keys, res_col, allow_cut=True)
    m_wt, nt3, out3 = _new_mat("Mat_P15_XRay_WeightBlock")
    bs3, ns3, ns3m, bmp3 = (nt3.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeTexNoise", "ShaderNodeBump"))
    tv3 = _tex_vec(nt3, ball_root); ns3.inputs["Scale"].default_value, ns3.inputs["Detail"].default_value, ns3.inputs["Roughness"].default_value, ns3.inputs["Distortion"].default_value = 92.0, 12.0, 0.76, 0.42; ns3m.inputs["Scale"].default_value, ns3m.inputs["Detail"].default_value, ns3m.inputs["Roughness"].default_value = 390.0, 12.0, 0.82
    for nd in (ns3, ns3m): nt3.links.new(tv3, nd.inputs["Vector"])
    wt_b = _mix_c(nt3, ns3.outputs["Fac"], (0.042, 0.036, 0.038, 1.0), (0.132, 0.092, 0.072, 1.0))
    wt_col = _apply_ao(nt3, _mix_c(nt3, _mr(nt3, ns3m.outputs["Fac"], 0.54, 0.84, 0.0, 0.42), wt_b, (0.215, 0.182, 0.158, 1.0)), 0.024, 0.28)
    bmp3.inputs["Strength"].default_value, bmp3.inputs["Distance"].default_value = 0.72, 0.0014; nt3.links.new(_mn(nt3, "ADD", _mn(nt3, "MULTIPLY", ns3.outputs["Fac"], 0.48), _mn(nt3, "MULTIPLY", ns3m.outputs["Fac"], 0.52)), bmp3.inputs["Height"])
    nt3.links.new(bmp3.outputs["Normal"], bs3.inputs["Normal"]); nt3.links.new(_mr(nt3, ns3m.outputs["Fac"], 0.22, 0.78, 0.54, 0.78), bs3.inputs["Roughness"]); _set_bsdf(bs3, Metallic=0.0, Roughness=0.66, **{"Specular IOR Level": 0.30, "Coat Weight": 0.0})
    _wire_cut_cavity_and_rim(nt3, bs3, out3, ball_root, by_keys, b5_keys, ck_keys, wt_col, allow_cut=True); return [m_cov, m_res, m_wt]
def _build_cut_ball_mesh(col: Any, ball_root: Any, mats: list[Any], tf: int) -> bpy.types.Object:
    """Watertight intact cobalt ball OUTSIDE R_AP=0.084m + recessed circular cutaway aperture with 3D beveled composite weight-block core."""
    bm, n_th, r_out = bmesh.new(), 72, C.BALL_RAD
    ths = [2.0 * math.pi * i / float(n_th) for i in range(n_th)]; v_ctr = bm.verts.new((-0.0008, 0.0, 0.0))
    def _mk(rfn: Any, xv: float) -> list[Any]: return [bm.verts.new((xv, rfn(th) * math.cos(th), rfn(th) * math.sin(th))) for th in ths]
    rings: list[tuple[list[Any], int, bool]] = [
        (_mk(lambda t: 0.24 * _core_rad(t), -0.0008), 2, False), (_mk(lambda t: 0.48 * _core_rad(t), -0.0008), 2, True),
        (_mk(lambda t: 0.54 * _core_rad(t), 0.0014), 2, True), (_mk(lambda t: 0.91 * _core_rad(t), 0.0015), 2, False),
        (_mk(lambda t: _core_rad(t) - 0.0022, 0.0012), 2, True), (_mk(lambda t: _core_rad(t) - 0.0006, -0.0016), 2, True),
        (_mk(_core_rad, -0.0018), 1, True), (_mk(lambda t: _core_rad(t) + 0.0014, 0.0), 1, False),
    ] + [(_mk(lambda t, u=fu: SA.lerp(_core_rad(t) + 0.0014, R_CUT - 0.0008, u), 0.0), 1, False) for fu in (0.30, 0.65, 0.92)] + [
        (_mk(lambda _t: R_CUT - 0.0008, 0.0), 1, True), (_mk(lambda _t: R_CUT, 0.0014), 1, True), (_mk(lambda _t: 0.0812, 0.022), 1, True),
        (_mk(lambda _t: 0.0822, 0.046), 1, True), (_mk(lambda _t: 0.0825, 0.048), 0, True), (_mk(lambda _t: 0.0836, X_AP - 0.0014), 0, True), (_mk(lambda _t: R_AP, X_AP), 0, True),
    ]
    phi_ap = math.asin(R_AP / r_out)
    for j in range(1, 31):
        phi = SA.lerp(phi_ap, math.pi, j / 32.0); rings.append((_mk(lambda _t, r=r_out * math.sin(phi): r, r_out * math.cos(phi)), 0, True))
    v_pole = bm.verts.new((-r_out, 0.0, 0.0))
    for i in range(n_th):
        f = bm.faces.new((v_ctr, rings[0][0][i], rings[0][0][(i + 1) % n_th])); f.material_index, f.smooth = 2, False
    for k in range(len(rings) - 1):
        ra, mi, sm = rings[k]; rb = rings[k + 1][0]
        for i in range(n_th): ni = (i + 1) % n_th; f = bm.faces.new((ra[i], rb[i], rb[ni], ra[ni])); f.material_index, f.smooth = mi, sm
    for i in range(n_th): f = bm.faces.new((rings[-1][0][i], v_pole, rings[-1][0][(i + 1) % n_th])); f.material_index, f.smooth = 0, True
    o = _finish_mesh("P15_XRay_CutBall", bm, mats, col, ball_root, smooth=None, recalc=False, shadow=True)
    o.shape_key_add(name="Basis", from_mix=False); sk_d = o.shape_key_add(name="CoreDent9mm", from_mix=False); y_imp = C.Y_9MM_STOP - C.Y_BALL_CENTER
    for i, v in enumerate(o.data.vertices):
        co = v.co.copy(); dd = math.hypot(co.y - (y_imp + 0.003), co.z)
        if abs(co.x) < 0.006 and dd < 0.0135: w = math.exp(-((dd / 0.0068) ** 2.0)); co.y += 0.0042 * w; co.x -= 0.0024 * w
        sk_d.data[i].co = co
    for fr, val in ((1, 0.0), (446, 0.0), (470, 0.36), (int(C.EV["bullet9_stop"]), 1.0), (VIS_B2[1], 1.0), (VIS_B5A[0], 0.0), (tf, 0.0)): sk_d.value = val; sk_d.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(o.data.shape_keys, "CONSTANT", frames=(VIS_B2[1], VIS_B5A[0])); SA.keyframe_visibility(o, VIS_XRAY, total_frames=tf); return o
def _build_9mm_mushroom_cap(col: Any, ball_root: Any, tf: int) -> bpy.types.Object:
    """Progressive deformed copper mushroom nose cap (flattening f448->f470->f516 against dense weight block)."""
    m_cu, nt, out = _new_mat("Mat_P15_XRay_9mmMushroom"); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 240.0, 6.0; nt.links.new(_tex_vec(nt, ball_root, (18.0, 18.0, 18.0)), ns.inputs["Vector"]); nt.links.new(_mix_c(nt, ns.outputs["Fac"], (0.96, 0.56, 0.15, 1.0), (0.74, 0.36, 0.09, 1.0)), bs.inputs["Base Color"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.00012; nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); _set_bsdf(bs, Metallic=0.95, Roughness=0.22, **{"Anisotropic": 0.45}); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    bm, n_seg, prof = bmesh.new(), 36, ((-0.0040, 0.00445, 0.0), (-0.0028, 0.00525, 0.05), (-0.0016, 0.00645, 0.11), (-0.0005, 0.00690, 0.12), (0.0002, 0.00595, 0.08), (0.00045, 0.00390, 0.02))
    rgs = [[bm.verts.new((rr * (1.0 + lob * math.cos(6.0 * a + 0.4)) * math.cos(a), yy, rr * (1.0 + lob * math.cos(6.0 * a + 0.4)) * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),)] for yy, rr, lob in prof]
    cb, ct = bm.verts.new((0.0, -0.0040, 0.0)), bm.verts.new((0.0, 0.00052, 0.0))
    for s in range(n_seg): sn = (s + 1) % n_seg; bm.faces.new((cb, rgs[0][s], rgs[0][sn])).smooth = False; bm.faces.new((rgs[-1][sn], rgs[-1][s], ct)).smooth = True
    for i in range(len(rgs) - 1): [setattr(bm.faces.new((rgs[i][(s + 1) % n_seg], rgs[i][s], rgs[i + 1][s], rgs[i + 1][(s + 1) % n_seg])), "smooth", True) for s in range(n_seg)]
    cap = _finish_mesh("P15_XRay_9mmMushroomCap", bm, [m_cu], col, ball_root, smooth=None, recalc=True, shadow=True)
    for fr in sorted(set(list(range(448, VIS_B2[1] + 1, 4)) + [448, 470, int(C.EV["bullet9_stop"]), VIS_B2[1]])):
        by, u = float(C.bullet_pos_at(float(fr))[1]) - C.Y_BALL_CENTER, SA.smoothstep(448.0, float(C.EV["bullet9_stop"]), float(fr))
        cap.location, cap.scale = Vector((0.0, by, 0.0)), Vector((0.52 + 0.80 * (u ** 1.15), 0.48 + 0.58 * u, 0.52 + 0.80 * (u ** 1.15))); cap.keyframe_insert("location", frame=fr); cap.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cap, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cap, [(448, VIS_B2[1])], total_frames=tf); return cap
def _build_cavities_and_dust(col: Any, ball_root: Any, by_keys: list[tuple[int, float]], ck_keys: list[tuple[int, float]], tf: int) -> dict[str, Any]:
    """Aperture-clipped crushed slate-grey 9mm recessed beveled trough + flush entry bore + progressive f470->f516 spall/cracks + 5.56mm bore."""
    m2, nt2, out2 = _new_mat("Mat_P15_XRay_9mmCavity"); bs2, sep2, ns2, bmp2 = (nt2.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump"))
    nt2.links.new(_tex_vec(nt2, ball_root), sep2.inputs["Vector"]); nt2.links.new(_tex_vec(nt2, ball_root, (36.0, 36.0, 36.0)), ns2.inputs["Vector"])
    ns2.inputs["Scale"].default_value, ns2.inputs["Detail"].default_value, ns2.inputs["Roughness"].default_value, bmp2.inputs["Strength"].default_value, bmp2.inputs["Distance"].default_value = 110.0, 10.0, 0.80, 0.58, 0.0008
    nt2.links.new(ns2.outputs["Fac"], bmp2.inputs["Height"]); nt2.links.new(bmp2.outputs["Normal"], bs2.inputs["Normal"]); dy2 = _mn(nt2, "SUBTRACT", _kf_val(nt2, [k for k in by_keys if VIS_B2[0] <= k[0] <= VIS_B2[1]]), sep2.outputs["Y"])
    nt2.links.new(_mix_c(nt2, _mr(nt2, sep2.outputs["X"], -0.0068, -0.0015, 0.35, 1.0), (0.048, 0.052, 0.060, 1.0), _mix_c(nt2, ns2.outputs["Fac"], (0.060, 0.065, 0.075, 1.0), (0.088, 0.095, 0.108, 1.0))), bs2.inputs["Base Color"])
    hot2 = _mn(nt2, "MULTIPLY", _mr(nt2, dy2, -0.002, 0.008, 1.0, 0.0), _mr(nt2, sep2.outputs["X"], -0.0065, -0.0015, 0.25, 1.0), True)
    _set_bsdf(bs2, Metallic=0.0, Roughness=0.82, **{"Specular IOR Level": 0.34, "Emission Color": (1.0, 0.28, 0.006, 1.0)}); nt2.links.new(_mn(nt2, "MULTIPLY", hot2, 1.2), bs2.inputs["Emission Strength"]); _wire_tr(nt2, bs2.outputs["BSDF"], out2, alpha=_mr(nt2, dy2, -0.0030, 0.0012, 0.0, 1.0))
    m_dk, nt_dk, out_dk = _new_mat("Mat_P15_XRay_DarkFracture"); bs_dk, ns_dk, bmp_dk = nt_dk.nodes.new("ShaderNodeBsdfPrincipled"), nt_dk.nodes.new("ShaderNodeTexNoise"), nt_dk.nodes.new("ShaderNodeBump")
    ns_dk.inputs["Scale"].default_value, ns_dk.inputs["Detail"].default_value, bmp_dk.inputs["Strength"].default_value, bmp_dk.inputs["Distance"].default_value = 140.0, 8.0, 0.55, 0.0008
    nt_dk.links.new(_tex_vec(nt_dk, ball_root, (24.0, 24.0, 24.0)), ns_dk.inputs["Vector"]); nt_dk.links.new(_mix_c(nt_dk, ns_dk.outputs["Fac"], (0.036, 0.040, 0.048, 1.0), (0.068, 0.074, 0.085, 1.0)), bs_dk.inputs["Base Color"])
    nt_dk.links.new(ns_dk.outputs["Fac"], bmp_dk.inputs["Height"]); nt_dk.links.new(bmp_dk.outputs["Normal"], bs_dk.inputs["Normal"]); _set_bsdf(bs_dk, Metallic=0.0, Roughness=0.82, **{"Specular IOR Level": 0.28}); nt_dk.links.new(bs_dk.outputs["BSDF"], out_dk.inputs["Surface"])
    m_ul, nt_u, out_u = _new_mat("Mat_P15_XRay_UrethaneCraterRim"); bs_u, ns_u, bmp_u = nt_u.nodes.new("ShaderNodeBsdfPrincipled"), nt_u.nodes.new("ShaderNodeTexNoise"), nt_u.nodes.new("ShaderNodeBump")
    ns_u.inputs["Scale"].default_value, ns_u.inputs["Detail"].default_value, bmp_u.inputs["Strength"].default_value, bmp_u.inputs["Distance"].default_value = 95.0, 8.0, 0.32, 0.0005
    nt_u.links.new(_tex_vec(nt_u, ball_root, (22.0, 22.0, 22.0)), ns_u.inputs["Vector"]); nt_u.links.new(_apply_ao(nt_u, _mix_c(nt_u, ns_u.outputs["Fac"], (0.010, 0.036, 0.145, 1.0), (0.034, 0.095, 0.240, 1.0)), 0.014, 0.42), bs_u.inputs["Base Color"])
    nt_u.links.new(ns_u.outputs["Fac"], bmp_u.inputs["Height"]); nt_u.links.new(bmp_u.outputs["Normal"], bs_u.inputs["Normal"]); _set_bsdf(bs_u, Metallic=0.0, Roughness=0.52, **{"Specular IOR Level": 0.42, "Coat Weight": 0.25, "Coat Roughness": 0.16}); nt_u.links.new(bs_u.outputs["BSDF"], out_u.inputs["Surface"])
    def _trough(name: str, mat: Any, y0: float, y1: float, r0: float, r1: float, vis: list[tuple[int, int]], jagged: bool = False) -> bpy.types.Object:
        bm, ny, nu = bmesh.new(), (48 if jagged else 36), (20 if jagged else 32)
        if jagged: rgs = [[bm.verts.new((-0.0001 - rr * (0.82 + 0.48 * _h01(iy * 23 + iu, 53)) * math.cos(a), SA.lerp(y0, y1, u), 0.0013 * math.sin(u * 19.0 + 0.4) + 0.0008 * math.cos(u * 41.0) + rr * math.sin(a))) for iu in range(nu + 1) for a in (SA.lerp(-0.5 * math.pi, 0.5 * math.pi, iu / float(nu)),) for rr in (SA.lerp(r0, r1, u) * math.sqrt(max(0.0, 1.0 - max(0.0, (u - 0.92) / 0.08) ** 2)) * (0.68 + 0.62 * _h01(iy * 37 + iu, 17) + 0.22 * math.sin(u * 29.0 + iu * 1.1)),)] for iy in range(ny + 1) for u in (iy / float(ny),)]
        else: rgs = [[bm.verts.new((px, SA.lerp(y0, y1, u), pz)) for px, pz in [(-0.0016, -(rs + 0.0018)), (-0.0015, -(rs + 0.0003)), (-0.0021, -rs * 0.92), (-0.0029, -rs * 0.84)] + [(-0.0029 - 0.0038 * cs * math.cos(a), rs * 0.84 * math.sin(a)) for k in range(1, 26) for a in (SA.lerp(-0.5 * math.pi, 0.5 * math.pi, k / 26.0),)] + [(-0.0029, rs * 0.84), (-0.0021, rs * 0.92), (-0.0015, rs + 0.0003), (-0.0016, rs + 0.0018)]] for iy in range(ny + 1) for u in (iy / float(ny),) for cs in (math.sqrt(max(0.0, 1.0 - max(0.0, (u - 0.90) / 0.10) ** 2)),) for rs in (SA.lerp(r0, r1, u) * cs,)]
        for iy in range(ny): [bm.faces.new((rgs[iy][iu], rgs[iy + 1][iu], rgs[iy + 1][iu + 1], rgs[iy][iu + 1])) for iu in range(nu)]
        bm.normal_update(); [f.normal_flip() for f in bm.faces if f.normal.x < 0.0]; o = _finish_mesh(name, bm, [mat], col, ball_root, smooth=(not jagged), recalc=False, shadow=jagged); SA.keyframe_visibility(o, vis, total_frames=tf); return o
    bm_cr, n_cr, r_s = bmesh.new(), 36, C.BALL_RAD; vc_cr = bm_cr.verts.new((0.0, -r_s + 0.0068, 0.0))
    cr_rgs = [[bm_cr.verts.new((rr * math.cos(a), -math.sqrt(max(1e-6, r_s * r_s - rr * rr)) - dr, rr * math.sin(a))) for k in range(n_cr) for a in (2.0 * math.pi * k / float(n_cr),) for rr in (rb * (1.0 + 0.045 * math.sin(5.0 * a + 0.7) + 0.028 * math.cos(9.0 * a - 0.4)),)] for rb, dr in ((0.0038, -0.0062), (0.0062, -0.0034), (0.0080, -0.0014), (0.0098, -0.0006), (0.0118, -0.0004))]
    for k in range(n_cr):
        kn = (k + 1) % n_cr; f0 = bm_cr.faces.new((vc_cr, cr_rgs[0][kn], cr_rgs[0][k])); f0.material_index, f0.smooth = 1, True
        for ri, mi in ((0, 1), (1, 1), (2, 0), (3, 0)): f = bm_cr.faces.new((cr_rgs[ri][k], cr_rgs[ri][kn], cr_rgs[ri + 1][kn], cr_rgs[ri + 1][k])); f.material_index, f.smooth = mi, True
    ent_crater = _finish_mesh("P15_XRay_EntryBore", bm_cr, [m_ul, m_dk], col, ball_root, smooth=True, recalc=True, shadow=True); SA.keyframe_visibility(ent_crater, list(VIS_XRAY), total_frames=tf)
    cav9, bm_d, y_st = _trough("P15_XRay_9mmCavity", m2, -R_CUT - 0.0004, C.Y_9MM_STOP - C.Y_BALL_CENTER + 0.0026, 0.0070, 0.0056, [VIS_B2]), bmesh.new(), C.Y_9MM_STOP - C.Y_BALL_CENTER
    for k in range(14):
        a_, rp_, sz = SA.lerp(-1.42, 1.42, k / 13.0) + 0.14 * (_h01(k + 14, 11) - 0.5), 0.0064 + 0.0078 * _h01(k + 14, 12), 0.0011 + 0.0015 * _h01(k + 14, 13); cy_, cz_ = y_st - 0.0020 + rp_ * math.cos(a_), rp_ * math.sin(a_)
        if math.hypot(cy_, cz_) < _core_rad(math.atan2(cz_, cy_)) + 0.0020 or cy_ < y_st - 0.0055: continue
        c = Vector((0.00035 + 0.0009 * _h01(k + 14, 14), cy_, cz_)); vs = [bm_d.verts.new(c + Vector((sz * (0.45 + _h01(k + 14, 20 + j)) * dx, sz * (0.55 + _h01(k + 14, 30 + j)) * dy, sz * (0.55 + _h01(k + 14, 40 + j)) * dz))) for j, (dx, dy, dz) in enumerate(((1, 0, 0), (-0.7, 0.7, 0.2), (-0.5, -0.8, 0.3), (0.1, 0.2, 1.0), (0.0, -0.1, -0.9)))]
        [setattr(bm_d.faces.new(tuple(vs[i] for i in tri)), "smooth", False) for tri in ((0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 4), (2, 1, 4), (1, 0, 4))]
    def _grow_sk(ob: Any, nm: str, f0: int, v470: float, frac: float) -> None:
        ob.shape_key_add(name="Basis", from_mix=False); sk = ob.shape_key_add(name=nm, from_mix=False); bs = ob.data.shape_keys.key_blocks["Basis"]
        for i, v in enumerate(ob.data.vertices): sk.data[i].co = v.co.copy(); bs.data[i].co = Vector((v.co.x, SA.lerp(y_st, v.co.y, frac), v.co.z * frac))
        for fr, val in ((f0, 0.0), (470, v470), (int(C.EV["bullet9_stop"]), 1.0), (VIS_B2[1], 1.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(ob.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(f0, VIS_B2[1])], total_frames=tf)
    dust_o, bm_c = _finish_mesh("P15_XRay_9mmDustLip", bm_d, [m_dk], col, ball_root, smooth=False, recalc=True, shadow=True), bmesh.new(); _grow_sk(dust_o, "SpallGrow", 452, 0.45, 0.22)
    for ci, (ang0, rlen, w0) in enumerate(((-1.35, 0.024, 0.0012), (-0.82, 0.030, 0.0014), (-0.36, 0.028, 0.0013), (0.14, 0.026, 0.0012), (0.58, 0.031, 0.0014), (1.08, 0.027, 0.0012), (1.52, 0.021, 0.0011), (-1.75, 0.020, 0.0010))):
        cy, cz, ang, rows = y_st - 0.001 + 0.0055 * math.cos(ang0), 0.0055 * math.sin(ang0), ang0, []
        for s in range(7):
            if s > 0 and math.hypot(cy, cz) < _core_rad(math.atan2(cz, cy)) + 0.0016: break
            hw, nx, nz = w0 * (1.0 - 0.80 * (s / 6.0)), -math.sin(ang), math.cos(ang); rows.append((bm_c.verts.new((0.00055, cy + nx * hw, cz + nz * hw)), bm_c.verts.new((0.00018, cy, cz)), bm_c.verts.new((0.00055, cy - nx * hw, cz - nz * hw))))
            ang += (0.28 if (ci + s) % 2 == 0 else -0.28) * (0.5 + 0.6 * _h01(ci * 17 + s, 77)); cy += (rlen / 6.0) * math.cos(ang); cz += (rlen / 6.0) * math.sin(ang)
        for j in range(len(rows) - 1): [bm_c.faces.new((rows[j][k2], rows[j][k2 + 1], rows[j + 1][k2 + 1], rows[j + 1][k2])) for k2 in (0, 1)]
    bm_c.normal_update(); [f.normal_flip() for f in bm_c.faces if f.normal.x < 0.0]; cracks9 = _finish_mesh("P15_XRay_9mmCoreCracks", bm_c, [m_dk], col, ball_root, smooth=False, recalc=False, shadow=True); _grow_sk(cracks9, "CrackGrow", 458, 0.40, 0.20)
    m5, nt5, out5 = _new_mat("Mat_P15_XRay_556Bore"); bs5, sep5, ns5, bmp5 = (nt5.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump"))
    nt5.links.new(_tex_vec(nt5, ball_root), sep5.inputs["Vector"]); nt5.links.new(_tex_vec(nt5, ball_root), ns5.inputs["Vector"])
    ns5.inputs["Scale"].default_value, ns5.inputs["Detail"].default_value, ns5.inputs["Roughness"].default_value, ns5.inputs["Distortion"].default_value = 95.0, 9.0, 0.78, 0.65
    bmp5.inputs["Strength"].default_value, bmp5.inputs["Distance"].default_value = 0.85, 0.0012; nt5.links.new(ns5.outputs["Fac"], bmp5.inputs["Height"]); nt5.links.new(bmp5.outputs["Normal"], bs5.inputs["Normal"])
    dy5, ck5 = _mn(nt5, "SUBTRACT", _kf_val(nt5, [k for k in by_keys if VIS_B5A[0] <= k[0] <= VIS_B5A[1]]), sep5.outputs["Y"]), _kf_val(nt5, ck_keys)
    nt5.links.new(_mix_c(nt5, ns5.outputs["Fac"], (0.014, 0.010, 0.009, 1.0), (0.056, 0.032, 0.020, 1.0)), bs5.inputs["Base Color"])
    nt5.links.new(_mix_c(nt5, _mr(nt5, ns5.outputs["Fac"], 0.55, 0.85, 0.0, 1.0), (1.0, 0.18, 0.001, 1.0), (1.0, 0.48, 0.006, 1.0)), bs5.inputs["Emission Color"]); _set_bsdf(bs5, Metallic=0.0, Roughness=0.88, **{"Specular IOR Level": 0.28})
    hot5 = _mn(nt5, "MULTIPLY", _mr(nt5, dy5, -0.002, 0.020, 1.0, 0.0), _mr(nt5, ns5.outputs["Fac"], 0.50, 0.80, 0.0, 1.0), True)
    nt5.links.new(_mn(nt5, "MULTIPLY", hot5, _mn(nt5, "MULTIPLY", ck5, 6.2)), bs5.inputs["Emission Strength"]); _wire_tr(nt5, bs5.outputs["BSDF"], out5, alpha=_mr(nt5, dy5, -0.0025, 0.0012, 0.0, 1.0))
    return {"cavity_9mm": cav9, "entry_bore": ent_crater, "dust_lip_9mm": dust_o, "core_cracks_9mm": cracks9, "mushroom_9mm": _build_9mm_mushroom_cap(col, ball_root, tf), "bore_556": _trough("P15_XRay_556Bore", m5, -R_CUT + 0.0022, 0.056, 0.0060, 0.0040, [VIS_B5A], jagged=True)}
def _build_fractures_and_shards(col: Any, ball_root: Any, by_keys: list[tuple[int, float]], ck_keys: list[tuple[int, float]], tf: int) -> dict[str, Any]:
    """Asymmetric branching fiery molten amber-gold veins (em=11.0, masked y<=bullet_tip_y+0.004m) + gated shards."""
    m_fr, nt, out = _new_mat("Mat_P15_XRay_FractureVeins")
    uv_nd, sep, sep_p, ns, bs, em, mx_s = (nt.nodes.new(t) for t in ("ShaderNodeUVMap", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBsdfPrincipled", "ShaderNodeEmission", "ShaderNodeMixShader"))
    uv_nd.uv_map = "UVMap"; nt.links.new(uv_nd.outputs["UV"], sep.inputs["Vector"]); tv_p = _tex_vec(nt, ball_root); nt.links.new(tv_p, sep_p.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 110.0, 7.0; nt.links.new(tv_p, ns.inputs["Vector"])
    ck_s, by5, u_pr, v_wd = _kf_val(nt, ck_keys), _kf_val(nt, [k for k in by_keys if VIS_B5A[0] <= k[0] <= VIS_B5A[1]]), sep.outputs["X"], sep.outputs["Y"]
    tip_m = _mr(nt, _mn(nt, "SUBTRACT", _mn(nt, "ADD", by5, 0.004), sep_p.outputs["Y"]), 0.0, 0.006, 0.0, 1.0)
    vis_m, dv_c = _mr(nt, _mn(nt, "SUBTRACT", ck_s, u_pr), -0.010, 0.055, 0.0, 1.0), _mn(nt, "ABSOLUTE", _mn(nt, "SUBTRACT", v_wd, 0.5))
    hot_f = _mn(nt, "MAXIMUM", _mr(nt, dv_c, 0.0, 0.14, 1.0, 0.10), _mr(nt, _mn(nt, "SUBTRACT", ck_s, u_pr), 0.0, 0.12, 1.0, 0.15), True)
    _set_bsdf(bs, **{"Base Color": (0.018, 0.008, 0.006, 1.0), "Roughness": 0.78, "Specular IOR Level": 0.30}); nt.links.new(_mix_c(nt, hot_f, (1.0, 0.18, 0.001, 1.0), (1.0, 0.50, 0.006, 1.0)), em.inputs["Color"])
    nt.links.new(_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", _mn(nt, "ADD", 7.8, _mn(nt, "MULTIPLY", hot_f, 3.2)), _mn(nt, "ADD", 0.82, _mn(nt, "MULTIPLY", ns.outputs["Fac"], 0.18))), tip_m), em.inputs["Strength"])
    nt.links.new(_mr(nt, dv_c, 0.13, 0.22, 1.0, 0.0), mx_s.inputs["Fac"]); nt.links.new(bs.outputs["BSDF"], mx_s.inputs[1]); nt.links.new(em.outputs["Emission"], mx_s.inputs[2])
    _wire_tr(nt, mx_s.outputs["Shader"], out, alpha=_mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", vis_m, tip_m, True), _mr(nt, dv_c, 0.44, 0.50, 1.0, 0.0), True))
    bm = bmesh.new(); uv_lay = bm.loops.layers.uv.new("UVMap"); anchors: list[tuple[float, float, float]] = []
    def _emit_groove(pts: list[tuple[float, float, float, float]], x_eps: float) -> None:
        rows = []
        for idx, (py, pz, hw, uu) in enumerate(pts):
            p0, p1 = pts[max(0, idx - 1)], pts[min(len(pts) - 1, idx + 1)]; dy, dz = p1[0] - p0[0], p1[1] - p0[1]; ln = max(1e-5, math.hypot(dy, dz)); nyp, nzp = -dz / ln, dy / ln
            rows.append((bm.verts.new((0.00056 + x_eps, py + nyp * hw * 1.65, pz + nzp * hw * 1.65)), bm.verts.new((0.00018 + x_eps, py + nyp * hw * 0.36, pz + nzp * hw * 0.36)), bm.verts.new((0.00018 + x_eps, py - nyp * hw * 0.36, pz - nzp * hw * 0.36)), bm.verts.new((0.00056 + x_eps, py - nyp * hw * 1.65, pz - nzp * hw * 1.65)), uu))
        for j in range(len(rows) - 1):
            a, b = rows[j], rows[j + 1]
            for ci, (v0, v1) in enumerate(((0.0, 0.36), (0.36, 0.64), (0.64, 1.0))):
                try:
                    f = bm.faces.new((a[ci], a[ci + 1], b[ci + 1], b[ci])); f.smooth = (ci == 1)
                    for lp, ux, uy in zip(f.loops, (a[4], a[4], b[4], b[4]), (v0, v1, v1, v0)): lp[uv_lay].uv = (ux, uy)
                except ValueError: pass
    def _trace_vein(ry: float, rz: float, sgn: float, ang: float, steps: int, slen: float, w0: float, u0: float, u1: float, curve: float, seed: int, x_eps: float, depth: int) -> None:
        cy, cz, zig, pts = ry, rz, (1.0 if (seed % 2 == 0) else -1.0), [(ry, rz, w0, u0)]
        for s in range(1, steps + 1):
            zig = -zig; ang = SA.clamp(ang + curve + zig * (0.20 + 0.36 * _h01(seed, 20 + s)), 0.18, math.pi - 0.18)
            step_l = slen * (0.76 + 0.48 * _h01(seed, 40 + s)); ny, nz = cy + step_l * math.cos(ang), cz + sgn * step_l * math.sin(ang)
            if sgn * nz < 0.0038: nz = sgn * 0.0038
            rp = math.hypot(ny, nz)
            if rp > R_VEIN_MAX: sc = R_VEIN_MAX / rp; ny, nz = ny * sc, nz * sc
            uu, hw = SA.lerp(u0, u1, s / float(steps)), SA.lerp(w0, w0 * 0.14, s / float(steps)); pts.append((ny, nz, hw, uu)); cy, cz = ny, nz
            if depth > 0 and rp < R_VEIN_MAX - 0.010 and ((depth == 2 and s in (3, 7, 11)) or (depth == 1 and s == 3)):
                fsgn = 1.0 if ((seed + s) % 2 == 0) else -1.0; fang = SA.clamp(ang + fsgn * (0.36 + 0.34 * _h01(seed, 60 + s)), 0.18, math.pi - 0.18)
                _trace_vein(cy, cz, sgn, fang, 6 if depth == 2 else 4, slen * 0.78, hw * 0.70, uu, min(0.98, uu + 0.22), -curve * 0.8, seed * 19 + s, x_eps + 0.000009, depth - 1)
            if depth == 2 and s == 5 and len(anchors) < 12 and rp < 0.068: anchors.append((cy, cz, sgn * ang))
            if rp >= R_VEIN_MAX - 0.0005: break
        _emit_groove(pts, x_eps)
    roots = ((-0.068, 1.0, 2.48, 10, 0.0052, 0.00125, -0.04, 101), (-0.050, 1.0, 1.98, 15, 0.0053, 0.00135, 0.03, 117), (-0.031, 1.0, 1.48, 14, 0.0052, 0.00120, -0.05, 131), (-0.007, 1.0, 1.12, 16, 0.0052, 0.00130, 0.04, 149), (0.015, 1.0, 0.74, 13, 0.0048, 0.00110, -0.03, 167), (0.030, 1.0, 0.38, 9, 0.0044, 0.00090, 0.02, 181),
             (-0.060, -1.0, 2.28, 13, 0.0052, 0.00130, 0.04, 211), (-0.038, -1.0, 1.78, 16, 0.0053, 0.00135, -0.03, 229), (-0.018, -1.0, 1.24, 13, 0.0048, 0.00110, 0.06, 241), (0.006, -1.0, 0.88, 15, 0.0052, 0.00125, -0.04, 257), (0.025, -1.0, 0.48, 11, 0.0046, 0.00095, 0.03, 271))
    for ri, (sy, sgn, ang0, stp, sln, w0, crv, sd) in enumerate(roots):
        u0 = SA.clamp((sy + 0.082) / 0.127 * 0.62, 0.02, 0.64); _trace_vein(sy, sgn * (0.0036 + 0.0012 * _h01(sd, 3)), sgn, ang0, stp, sln, w0, u0, min(0.96, u0 + 0.34), crv, sd, ri * 0.000012, 2)
    bm.normal_update(); [f.normal_flip() for f in bm.faces if f.normal.x < 0.0]
    veins_o = _finish_mesh("P15_XRay_FractureVeins", bm, [m_fr], col, ball_root, smooth=None, recalc=False, shadow=False); veins_o.visible_glossy = veins_o.visible_diffuse = False; SA.keyframe_visibility(veins_o, [VIS_B5A], total_frames=tf)
    m_sh, nt_s, out_s = _new_mat("Mat_P15_XRay_CrackShards"); bs_s, lw_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled"), nt_s.nodes.new("ShaderNodeLayerWeight"); lw_s.inputs["Blend"].default_value = 0.32
    _set_bsdf(bs_s, **{"Base Color": (0.24, 0.21, 0.18, 1.0), "Roughness": 0.58, "Emission Color": (1.0, 0.26, 0.003, 1.0)})
    nt_s.links.new(_mn(nt_s, "MULTIPLY", _mn(nt_s, "POWER", lw_s.outputs["Facing"], 2.4, True), 2.2), bs_s.inputs["Emission Strength"]); _wire_tr(nt_s, bs_s.outputs["BSDF"], out_s)
    shards = []
    for idx, (ay, az, ang) in enumerate(anchors[:12]):
        f_s0 = min(VIS_SHARDS[1] - 2, max(VIS_SHARDS[0], int(round(942.0 + max(0.0, (ay + 0.006 + 0.10915) / 0.16415) * 114.0))))
        bm_s, rad = bmesh.new(), 0.0010 + 0.0009 * _h01(idx, 61)
        vs = [bm_s.verts.new(Vector((rad * (0.45 + 0.35 * _h01(idx, 70 + j)) * x, rad * (0.6 + 0.45 * _h01(idx, 80 + j)) * y, rad * (0.6 + 0.45 * _h01(idx, 90 + j)) * z))) for j, (x, y, z) in enumerate(((1, 0, 0), (-0.5, 0.9, 0.2), (-0.4, -0.8, 0.4), (0.1, 0.2, 1.0), (0.0, -0.2, -0.9)))]
        for tri in ((0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 4), (2, 1, 4), (1, 0, 4)): bm_s.faces.new(tuple(vs[i] for i in tri)).smooth = False
        so = _finish_mesh(f"P15_XRay_CrackShard_{idx + 1:02d}", bm_s, [m_sh], col, ball_root, smooth=False, recalc=True, shadow=True)
        for fr in sorted(set(list(range(f_s0, VIS_SHARDS[1] + 1, 2)) + [VIS_SHARDS[1]])):
            u = SA.smoothstep(float(f_s0), float(VIS_SHARDS[1]), float(fr)); vib = 0.0006 + 0.0012 * u; ph = fr * (1.7 + 0.5 * _h01(idx, 63)) + idx * 1.9; sc = SA.lerp(0.05, 1.0, SA.smoothstep(float(f_s0), float(f_s0 + 5), float(fr)))
            so.location, so.rotation_euler, so.scale = Vector((0.0018 + 0.0042 * u + 0.0004 * math.sin(ph), ay + vib * math.sin(ph), az + vib * math.cos(ph * 1.27))), Euler((0.6 * math.sin(ph), ang + 0.4 * math.cos(ph * 1.1), 0.5 * math.sin(ph * 0.9)), "XYZ"), Vector((sc, sc, sc))
            so.keyframe_insert("location", frame=fr); so.keyframe_insert("rotation_euler", frame=fr); so.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(so, "LINEAR"); SA.keyframe_visibility(so, [(f_s0, VIS_SHARDS[1])], total_frames=tf); shards.append(so)
    return {"fracture_veins": veins_o, "crack_shards": shards}
def _build_lens_and_lights(col: Any, lens_root: Any, tf: int) -> dict[str, Any]:
    """Unbroken 72-seg 360-deg titanium bezel & gold optic rim flush on spherical aperture + raking SPOT light."""
    n_seg, x_gl = 72, X_AP + 0.0020; m_bz, nt_b, out_b = _new_mat("Mat_P15_XRay_TitaniumBezel")
    bs_b, ns_b, bmp_b = nt_b.nodes.new("ShaderNodeBsdfPrincipled"), nt_b.nodes.new("ShaderNodeTexNoise"), nt_b.nodes.new("ShaderNodeBump")
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, bmp_b.inputs["Strength"].default_value, bmp_b.inputs["Distance"].default_value = 180.0, 6.0, 0.08, 0.00025
    nt_b.links.new(_tex_vec(nt_b, lens_root, (14.0, 14.0, 52.0)), ns_b.inputs["Vector"]); nt_b.links.new(ns_b.outputs["Fac"], bmp_b.inputs["Height"]); nt_b.links.new(bmp_b.outputs["Normal"], bs_b.inputs["Normal"])
    _set_bsdf(bs_b, **{"Base Color": (0.16, 0.175, 0.195, 1.0), "Metallic": 0.96, "Roughness": 0.22, "Anisotropic": 0.55}); nt_b.links.new(bs_b.outputs["BSDF"], out_b.inputs["Surface"])
    m_rm, nt_r, out_r = _new_mat("Mat_P15_XRay_OpticRim"); em_r = nt_r.nodes.new("ShaderNodeEmission"); em_r.inputs["Color"].default_value, em_r.inputs["Strength"].default_value = (1.0, 0.66, 0.20, 1.0), 1.1; _wire_tr(nt_r, em_r.outputs["Emission"], out_r)
    def _torus_rx(name: str, mat: Any, prof: tuple[tuple[float, float], ...], shadow: bool) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((xv, rv * math.cos(a), rv * math.sin(a))) for rv, xv in prof] for i in range(n_seg) for a in (2.0 * math.pi * i / float(n_seg),)]
        for i in range(n_seg): [bm.faces.new((rgs[i][k], rgs[(i + 1) % n_seg][k], rgs[(i + 1) % n_seg][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])) for k in range(len(prof))]
        o = _finish_mesh(name, bm, [mat], col, lens_root, smooth=True, recalc=True, shadow=shadow); SA.keyframe_visibility(o, VIS_XRAY, total_frames=tf); return o
    bz_o = _torus_rx("P15_XRay_TitaniumBezel", m_bz, ((0.0832, X_AP - 0.0022), (0.0832, X_AP + 0.0032), (0.0842, X_AP + 0.0050), (0.0872, X_AP + 0.0050), (0.0890, X_AP + 0.0018), (0.0890, X_AP - 0.0076), (0.0832, X_AP - 0.0076)), True)
    rm_o = _torus_rx("P15_XRay_OpticRim", m_rm, ((0.0825, X_AP + 0.0002), (0.0828, X_AP + 0.0026), (0.0833, X_AP + 0.0026), (0.0834, X_AP + 0.0002)), False); rm_o.visible_glossy = rm_o.visible_diffuse = False
    m_gl, nt_g, out_g = _new_mat("Mat_P15_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g, sep_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader", "ShaderNodeSeparateXYZ"))
    tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.90, 0.95, 1.00, 1.0), 0.06, 0.06; nt_g.links.new(_tex_vec(nt_g, lens_root), sep_g.inputs["Vector"])
    r_yz = _mn(nt_g, "SQRT", _mn(nt_g, "ADD", _mn(nt_g, "POWER", sep_g.outputs["Y"], 2.0), _mn(nt_g, "POWER", sep_g.outputs["Z"], 2.0)))
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mn(nt_g, "POWER", _mr(nt_g, r_yz, R_AP * 0.78, R_AP * 0.97, 0.0, 1.0), 2.0, True), _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.012, 0.070), True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_tr(nt_g, mx_g.outputs["Shader"], out_g, shadow_pass=True, cull_bf=True)
    bm_g, r_disc = bmesh.new(), 0.0830; vc = bm_g.verts.new((x_gl + 0.0012, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((x_gl + 0.0012 * (1.0 - u * u), r_disc * u * math.cos(a), r_disc * u * math.sin(a))) for i in range(n_seg) for a in (2.0 * math.pi * i / n_seg,)] for u in (0.28, 0.58, 0.84, 1.0)]
    for i in range(n_seg): bm_g.faces.new((vc, rgs_g[0][i], rgs_g[0][(i + 1) % n_seg]))
    for k in range(len(rgs_g) - 1): [bm_g.faces.new((rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % n_seg], rgs_g[k][(i + 1) % n_seg])) for i in range(n_seg)]
    gl_o = _finish_mesh("P15_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root, smooth=True, recalc=False, shadow=False); SA.keyframe_visibility(gl_o, VIS_XRAY, total_frames=tf)
    lights: list[bpy.types.Object] = []
    for lname, ltype, lloc, ltgt, lcol, p2, p5, lsz in (("L_P15_XRayKey", "SPOT", (0.34, 0.16, 0.21), (0.0, -0.015, 0.0), (1.00, 0.94, 0.85), 1.65, 1.25, 0.032), ("L_P15_XRayRim", "AREA", (0.30, 0.02, -0.14), (0.0, -0.02, 0.0), (0.78, 0.86, 0.96), 0.35, 0.30, 0.09)):
        ld = bpy.data.lights.new(lname, type=ltype); ld.color, ld.energy = lcol, 0.0
        if ltype == "SPOT": ld.shadow_soft_size, ld.spot_size, ld.spot_blend = lsz, math.radians(44.0), 0.45
        else: ld.shape, ld.size = "SQUARE", lsz; (setattr(ld, "spread", math.radians(65.0)) if hasattr(ld, "spread") else None)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location = lens_root, Vector(lloc); lo.visible_camera = lo.visible_transmission = False; lo.visible_glossy = lo.visible_diffuse = True
        lo.rotation_euler = (Vector(ltgt) - Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr, en in ((1, 0.0), (VIS_B2[0], p2), (VIS_B2[1], p2), (VIS_B2[1] + 1, 0.0), (VIS_B5A[0], p5), (VIS_B5A[1], p5), (VIS_B5A[1] + 1, 0.0)): ld.energy = float(en); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, VIS_XRAY, total_frames=tf); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "micro_lights": lights}
def build_xray_core(scene: Any, col: Any, intact_ball_obj: Any = None) -> dict[str, Any]:
    """Build Beat 2 & 5A intact cobalt ball with recessed circular X-ray aperture, 3D PBR core, mushroom 9mm & jagged veins."""
    tf = int(C.TOTAL_FRAMES); (setattr(scene.cycles, "transparent_max_bounces", max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)) if (scene is not None and hasattr(scene, "cycles")) else None)
    _hide_intact_during_xray(intact_ball_obj, tf)
    ball_root, lens_root = bpy.data.objects.new("P15_XRay_BallRoot", None), bpy.data.objects.new("P15_XRay_LensRoot", None); ball_root.location = lens_root.location = Vector(C.BALL_CENTER_WORLD)
    for rt in (ball_root, lens_root): rt.empty_display_type, rt.empty_display_size, rt.hide_render, rt.hide_viewport = "PLAIN_AXES", 0.03, True, True; col.objects.link(rt)
    b_frs = sorted(set(list(range(VIS_B2[0], VIS_B2[1] + 1, 4)) + [VIS_B2[0], int(C.EV["bullet9_stop"]), VIS_B2[1]] + list(range(VIS_B5A[0], VIS_B5A[1] + 1, 3)) + [VIS_B5A[0], int(C.EV["rifle_impact"]), int(C.EV["core_fracture"]), VIS_B5A[1]]))
    by_keys, b5_keys = [(fr, float(C.bullet_pos_at(float(fr))[1]) - C.Y_BALL_CENTER) for fr in b_frs], [(1, 0.0), (VIS_B2[1], 0.0), (VIS_B5A[0], 1.0), (VIS_B5A[1], 1.0)]
    ck_keys = [(fr, float(C.core_crack_weight_at(float(fr)))) for fr in sorted(set([1, VIS_B5A[0], int(C.EV["rifle_impact"])] + list(range(int(C.EV["rifle_impact"]), VIS_B5A[1] + 1, 3)) + [VIS_B5A[1]]))]
    cut_ball = _build_cut_ball_mesh(col, ball_root, _build_cut_materials(ball_root, by_keys, b5_keys, ck_keys), tf)
    return {"ball_root": ball_root, "lens_root": lens_root, "cut_ball": cut_ball, **_build_cavities_and_dust(col, ball_root, by_keys, ck_keys, tf), **_build_fractures_and_shards(col, ball_root, by_keys, ck_keys, tf), **_build_lens_and_lights(col, lens_root, tf)}
