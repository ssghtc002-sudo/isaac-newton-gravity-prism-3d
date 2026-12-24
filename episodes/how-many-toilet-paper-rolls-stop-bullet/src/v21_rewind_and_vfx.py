"""v21_rewind_and_vfx.py — S3-11 V21 Rewind, Entry/Exit Fresnel Shocks, Pixar Vortex & Smooth Smoke (<= 340 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA, studio_framing_qa as QA, v21_gunsmoke_vfx as GSVFX, v21_tp_contract as C  # noqa: E402

def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any) -> Any:
    """Blender 5.3 safe ShaderNodeMix (FLOAT: [2],[3]->[0]; RGBA: [6],[7]->[2])."""
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    idxs, oi = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[oi]
def _map_range(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, mr.inputs["Value"]); return mr.outputs["Result"]
def _shadow_bypass(nt: Any, out: Any, surf: Any) -> None:
    lp, tr, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1]); return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _warped_noise(nt: Any, vec_out: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.0) -> Any:
    nw, ns = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
    nw.inputs["Scale"].default_value, nw.inputs["Detail"].default_value = w_sc, 3.0; nt.links.new(vec_out, nw.inputs["Vector"])
    sc, add = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec_out, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = m_sc, det, 0.62
    nt.links.new(add.outputs["Vector"], ns.inputs["Vector"]); return ns.outputs["Fac"]
def _kf_val(node: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _kf_tr(obj: Any, fr: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None: setattr(obj, attr, val); obj.keyframe_insert(attr, frame=int(fr))
def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None); obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.015
    obj.parent, obj.location, obj.hide_render, obj.hide_viewport = parent, Vector(loc), True, True; col.objects.link(obj); return obj
def _new_mat_local(name: str, ref_obj: Any) -> tuple[Any, Any, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj; return mat, nt, out, tc
def _finish(name: str, bm: bmesh.types.BMesh, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)): me.materials.append(m)  # Append BEFORE bm.to_mesh() (Blender 5.3)
    bm.normal_update(); bm.to_mesh(me); bm.free(); obj = bpy.data.objects.new(name, me); obj.parent, obj.location = parent, Vector(loc)
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(obj, attr): setattr(obj, attr, False)
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = False
    col.objects.link(obj); return obj
def _loft_rings(bm: Any, rings: list[list[Any]], close_u: bool = False, uv_l: Any = None, mid_v: bool = False, mat_idx: int = 0) -> None:
    nu, nv = len(rings), len(rings[0]); u_lim = nu if close_u else nu - 1
    for i in range(u_lim):
        i1, u0, u1 = (i + 1) % nu, i / float(max(1, u_lim)), (i + 1) / float(max(1, u_lim))
        for j in range(nv):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i1][j], rings[i1][j1], rings[i][j1])); f.smooth, f.material_index = True, mat_idx
            if uv_l is not None:
                v0, v1 = (0.5, 0.5) if mid_v else (j / float(nv), (j + 1) / float(nv))
                for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lp[uv_l].uv = uv
def _cam_basis(f: float) -> tuple[Vector, Vector, Vector, Vector, Quaternion, float, float, float]:
    """Return `(loc, fwd, right, up, cam_quat, lens, focus_dist, fstop)` matching `SA.orient_camera_look_at`."""
    p = C.camera_pose_at(float(f))
    loc, tgt, lens, fstop, foc, roll = Vector(p["loc"]), Vector(p["tgt"]), float(p["lens_mm"]), float(p["fstop"]), float(p["focus_dist"]), float(p["roll_deg"])
    q = (tgt - loc).to_track_quat("-Z", "Y")
    if abs(roll) > 1e-6: q = q @ Quaternion((0.0, 0.0, 1.0), math.radians(roll))
    m = q.to_matrix(); return loc, -Vector(m.col[2]), Vector(m.col[0]), Vector(m.col[1]), q, lens, foc, fstop
def _em_alpha_mat(name: str, local_root: Any, col_a: tuple[float, ...], col_b: tuple[float, ...], strength: float, max_alpha: float, fade_keys: list[tuple[int, float]], mode: str = "ribbon", edge_pow: float = 0.56) -> bpy.types.Material:
    mat, nt, out, tc = _new_mat_local(name, local_root); fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    if mode == "ring":
        du = _math(nt, "SUBTRACT", sep.outputs["X"], 0.42)
        g_bell = _math(nt, "EXPONENT", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", du, du), -18.0), clamp=True)
        u_end = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.10, 0.0, 1.0), _map_range(nt, sep.outputs["X"], 0.90, 1.0, 1.0, 0.0), True)
        u_m = _math(nt, "MULTIPLY", g_bell, u_end, True)
        mask = _math(nt, "MULTIPLY", u_m, _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-5), edge_pow, True), True); col_fac, n_lo = u_m, 0.25
    else:
        if mode in ("vortex", "tube"):
            u_m = (_math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.15, 0.0, 1.0), _map_range(nt, sep.outputs["X"], 0.85, 1.0, 1.0, 0.0), True) if mode == "tube" else _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.12, 0.0, 1.0), _map_range(nt, sep.outputs["X"], 0.72, 1.0, 1.0, 0.0), True)); edge_v = _abs_ni(nt); n_lo = 0.42
        else:
            edge_v = _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", sep.outputs["Y"], 0.5)), 2.0), True); n_lo = 0.74
            u_m = (_map_range(nt, sep.outputs["X"], 0.0, 1.0, 1.0, 0.0) if mode == "ribbon" else _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.08, 0.0, 1.0), _map_range(nt, sep.outputs["X"], 0.92, 1.0, 1.0, 0.0), True))
        mask = _math(nt, "MULTIPLY", u_m, _math(nt, "POWER", _math(nt, "MAXIMUM", edge_v, 1e-5), edge_pow, True), True); col_fac = sep.outputs["X"]
    if mode == "chevron": alpha = _math(nt, "MULTIPLY", mask, _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    else:
        ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = (24.0 if mode == "ring" else 16.0), 3.5; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", mask, _mix(nt, "FLOAT", ns.outputs["Fac"], n_lo, 1.0), True), _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = float(strength); nt.links.new(_mix(nt, "RGBA", col_fac, col_a, col_b), em.inputs["Color"])
    tr, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    surf = mx.outputs["Shader"]
    if mode in ("ring", "tube", "vortex"):
        geo, mx_bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(surf, mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); surf = mx_bf.outputs["Shader"]
    _shadow_bypass(nt, out, surf); return mat
def _make_flush_heal_ring(name: str, r_in: float, r_out: float, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> bpy.types.Object:
    """Flush contoured radial Fresnel heal halo in YZ plane staying strictly proud (-X) of curved forehead skin."""
    bm, nu, nv = bmesh.new(), 16, 64; uv_l = bm.loops.layers.uv.new("UVMap")
    rings = [[bm.verts.new((0.18 * u * u, rr * math.cos(a), rr * math.sin(a))) for j in range(nv) for a in (2.0 * math.pi * j / nv,)]
             for i in range(nu + 1) for u in (i / float(nu),) for rr in (r_in + (r_out - r_in) * u,)]
    _loft_rings(bm, rings, close_u=False, uv_l=uv_l); bm.normal_update()
    for f in bm.faces: f.normal_flip() if f.normal.x > 0.0 else None
    return _finish(name, bm, mat, col, parent, loc)
def _make_ribbon(name: str, length: float, width: float, rad: float, ang0: float, twist: float, mat: Any, col: Any, parent: Any, x_dir: float = -1.0, flare: float = 1.10, x_start: float = -0.004, n_s: int = 72, tube_nv: int = 8) -> bpy.types.Object:
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.new("UVMap")
    if tube_nv >= 6:
        pts = [Vector((x_start + x_dir * u * length, rad * (1.0 + flare * u) * math.cos(ang0 + twist * u), rad * (1.0 + flare * u) * math.sin(ang0 + twist * u))) for i in range(n_s + 1) for u in (i / float(n_s),)]
        rings = []
        for i, pt in enumerate(pts):
            u, ang = i / float(n_s), ang0 + twist * (i / float(n_s))
            t_v = (pts[min(n_s, i + 1)] - pts[max(0, i - 1)]).normalized(); r_d = Vector((0.0, math.cos(ang), math.sin(ang)))
            b_d = t_v.cross(r_d).normalized(); n_d = b_d.cross(t_v).normalized(); hw = 0.5 * width * (1.0 - 0.68 * (u ** 1.6))
            rings.append([bm.verts.new(pt + b_d * (hw * math.cos(a)) + n_d * (0.55 * hw * math.sin(a))) for j in range(tube_nv) for a in (2.0 * math.pi * j / tube_nv,)])
        _loft_rings(bm, rings, close_u=False, uv_l=uv_l, mid_v=True)
        for cap, u_c in ((rings[0], 0.0), (list(reversed(rings[-1])), 1.0)):
            fc = bm.faces.new(cap); fc.smooth = True
            for lp in fc.loops: lp[uv_l].uv = (u_c, 0.5)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return _finish(name, bm, mat, col, parent)
    rows = [(bm.verts.new((x_start + x_dir * u * length, rr * math.cos(ang) - hw * math.sin(ang), rr * math.sin(ang) + hw * math.cos(ang))),
             bm.verts.new((x_start + x_dir * u * length, rr * math.cos(ang) + hw * math.sin(ang), rr * math.sin(ang) - hw * math.cos(ang))), u)
            for i in range(n_s + 1) for u in (i / float(n_s),) for ang in (ang0 + twist * u,)
            for rr in (rad * (1.0 + flare * u),) for hw in (0.5 * width * (1.0 - 0.86 * (u ** 1.15)),)]
    for i in range(n_s):
        a0, a1, u0 = rows[i]; b0, b1, u1 = rows[i + 1]; f = bm.faces.new((a0, b0, b1, a1)); f.smooth = True
        for lp, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))): lp[uv_l].uv = uv
    return _finish(name, bm, mat, col, parent)
def _make_chevron_3d(name: str, x_ctr: float, mat: Any, col: Any, parent: Any, rad_sc: float = 1.0, z_off: float = 0.0) -> bpy.types.Object:
    """Sleek 3D beveled `<` chevron in camera-aligned XY plane (unit=screen half-width), pointing `-X`."""
    bm, nv = bmesh.new(), 10; uv_l = bm.loops.layers.uv.new("UVMap")
    p_top, p_mid, p_bot = Vector((x_ctr + 0.052, 0.088, z_off)), Vector((x_ctr - 0.038, 0.0, z_off)), Vector((x_ctr + 0.052, -0.088, z_off))
    pts = [p_top.lerp(p_mid, i / 8.0) for i in range(8)] + [p_mid] + [p_mid.lerp(p_bot, i / 8.0) for i in range(1, 9)]
    pts[8] = 0.72 * p_mid + 0.14 * pts[7] + 0.14 * pts[9]; n_p, rings = len(pts), []
    for i, pt in enumerate(pts):
        t = (pts[min(n_p - 1, i + 1)] - pts[max(0, i - 1)]).normalized(); nrm, s = Vector((-t.y, t.x, 0.0)).normalized(), (0.55 if i in (0, n_p - 1) else 1.0) * rad_sc
        rings.append([bm.verts.new(pt + nrm * (0.015 * s * math.cos(a)) + Vector((0.0, 0.0, 0.0075 * s * math.sin(a)))) for j in range(nv) for a in (2.0 * math.pi * j / nv,)])
    _loft_rings(bm, rings, close_u=False, uv_l=uv_l, mid_v=True)
    for cap in (rings[0], list(reversed(rings[-1]))): bm.faces.new(cap).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); return _finish(name, bm, mat, col, parent)
def _shock_fresnel_mat(name: str, ref_obj: Any, col_a: tuple[float, ...], col_b: tuple[float, ...], strength: float, max_alpha: float, fade_keys: list[tuple[int, float]], facing_pow: float = 2.6, n_sc: float = 42.0, n_lo: float = 0.50, additive: bool = False, soft_rim: bool = False) -> bpy.types.Material:
    """Single-sided translucent Fresnel air-compression shockwave shader (Backfacing->Transparent, shadow bypass)."""
    mat, nt, out, tc = _new_mat_local(name, ref_obj); fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, fade_keys, nt)
    lw, sep, geo = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry")
    lw.inputs["Blend"].default_value = 0.50; nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    u_env = _math(nt, "MULTIPLY", _map_range(nt, sep.outputs["X"], 0.0, 0.32, 0.0, 1.0), _map_range(nt, sep.outputs["X"], 0.55, 1.0, 1.0, 0.0), True)
    fw = _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4)
    if soft_rim:
        omf = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, fw, True), 1e-4)
        fres = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", fw, 1.6, True), _math(nt, "POWER", omf, 2.0, True), True), 9.5, True)
    else: fres = _math(nt, "POWER", fw, facing_pow, True)
    ns = _warped_noise(nt, tc.outputs["Object"], n_sc * 0.45, 0.010, n_sc, 4.5)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", fres, u_env, True), _mix(nt, "FLOAT", ns, n_lo, 1.0), True), _math(nt, "MULTIPLY", fade.outputs[0], max_alpha, True), True)
    em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(_mix(nt, "RGBA", u_env, col_a, col_b), em.inputs["Color"])
    if additive:
        nt.links.new(_math(nt, "MULTIPLY", alpha, float(strength)), em.inputs["Strength"])
        add_s = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(tr.outputs["BSDF"], add_s.inputs[0]); nt.links.new(em.outputs["Emission"], add_s.inputs[1]); surf = add_s.outputs["Shader"]
    else:
        em.inputs["Strength"].default_value = float(strength)
        mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); surf = mx.outputs["Shader"]
    mx_bf = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(surf, mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); _shadow_bypass(nt, out, mx_bf.outputs["Shader"]); return mat
def _make_shock_ring(name: str, r_in: float, r_out: float, sweep_x: float, mat: Any, col: Any, parent: Any, loc: tuple[float, float, float]) -> bpy.types.Object:
    """Smooth 64-seg curved open air-compression wave skirt around +X with guaranteed outward radial normals."""
    bm, nu, nv = bmesh.new(), 14, 64; uv_l = bm.loops.layers.uv.new("UVMap")
    rings = [[bm.verts.new((sweep_x * (u ** 1.35), rr * math.cos(a), rr * math.sin(a))) for j in range(nv) for a in (2.0 * math.pi * j / nv,)]
             for i in range(nu + 1) for u in (i / float(nu),) for rr in (r_in + (r_out - r_in) * (u ** 0.85),)]
    _loft_rings(bm, rings, close_u=False, uv_l=uv_l); bm.normal_update()
    for f in bm.faces: f.normal_flip() if (f.normal.y * f.calc_center_median().y + f.normal.z * f.calc_center_median().z < 0.0) else None
    return _finish(name, bm, mat, col, parent, loc)

def _chevron_ndc(fr: float) -> tuple[float, float]:
    """Place `<<` chevrons cleanly clear of hero head & MirrorFrame_R across f=341..417."""
    if fr <= 345.0: return (0.56, 0.60)
    if fr <= 366.0: return (C.lerp(0.56, 0.58, C.smoothstep(345.0, 366.0, fr)), 0.60)
    if fr <= 394.0: return (C.lerp(0.58, 0.72, C.smoothstep(366.0, 394.0, fr)), C.lerp(0.60, 0.62, C.smoothstep(366.0, 394.0, fr)))
    return (C.lerp(0.72, 0.52, C.smoothstep(394.0, 417.0, fr)), 0.62)

def _build_rewind_vfx(col: Any, local_root: Any, fh_skin_x: float, tf: int) -> dict[str, Any]:
    """Deep Electric-Cyan Time-Rewind (f=336..435): smooth 3D forward tubes, boosted wake, roll suction & bold 3D helical vortex."""
    c_deep, c_hot = (0.0, 0.22, 1.0, 1.0), (0.0, 0.70, 1.0, 1.0)
    vfx_root = _make_empty("VFX_V21_RewindRoot", (0.0, 0.0, 0.0), col, local_root)
    by0 = float(C.bullet_y(336.0)) if hasattr(C, "bullet_y") else 0.0
    rew_root = _make_empty("VFX_V21_RewindTrack", (C.bullet_x(336.0), by0, 0.0), col, vfx_root)
    for fr in sorted({*range(336, 436, 2), 336, 345, 360, 366, 394, 419, 420, 422, 425, 430, 435}):
        bx = C.bullet_x(float(fr)); by = float(C.bullet_y(float(fr))) if hasattr(C, "bullet_y") else 0.0
        sx = min(1.0, max(0.18, (bx - C.X_MUZZLE) / 0.18)) if fr >= 420 else 1.0
        _kf_tr(rew_root, fr, loc=Vector((bx, by, 0.0)), sc=Vector((sx, 1.0, 1.0)))
    SA.set_fcurve_interp(rew_root, "BEZIER", handle_type="AUTO_CLAMPED")
    c_rb_deep = (0.0, 0.14, 0.92, 1.0)
    m_cyan = _em_alpha_mat("Mat_V21_RewindCyan", local_root, (0.0, 0.44, 1.0, 1.0), c_rb_deep, 4.2, 0.50, [(335, 0.0), (340, 0.90), (354, 0.95), (362, 1.0), (417, 1.0), (422, 0.0)], mode="tube", edge_pow=1.65)
    m_wake = _em_alpha_mat("Mat_V21_RewindWake", local_root, (0.0, 0.45, 1.0, 1.0), c_rb_deep, 4.4, 0.68, [(335, 0.0), (339, 1.0), (354, 0.95), (360, 0.0)], mode="tube", edge_pow=1.25)
    ribbons = []
    for k, (ln, wd, rad, tw, xs, fl) in enumerate(((0.112, 0.0024, 0.0120, 6.8, 0.024, -0.34), (0.108, 0.0027, 0.0128, -6.8, 0.024, -0.36), (0.064, 0.0030, 0.0115, 4.6, -0.028, -0.65), (0.058, 0.0032, 0.0125, -4.6, -0.028, -0.65))):
        rb = _make_ribbon(f"VFX_V21_RewindRibbon_{k}", ln, wd, rad, 0.5 * math.pi * k + 0.35, tw, m_cyan, col, rew_root, x_dir=-1.0, flare=fl, x_start=xs, n_s=72, tube_nv=12)
        for fr, ang_x, sx_r in ((336, 0.0, 0.95), (354, (-0.67 if k % 2 == 0 else 0.58) * math.pi, 0.95), (364, (-1.04 if k % 2 == 0 else 0.91) * math.pi, 1.00), (422, (-3.2 if k % 2 == 0 else 2.8) * math.pi, 1.00)):
            _kf_tr(rb, fr, rot=Euler((ang_x, 0.0, 0.0), "XYZ"), sc=Vector((sx_r, 1.0, 1.0)))
        SA.set_fcurve_interp(rb, "LINEAR"); SA.keyframe_visibility(rb, [(336, 422)], total_frames=tf); ribbons.append(rb)
    for k, (ln, wd, rad, tw) in enumerate(((0.115, 0.0036, 0.0095, 5.0), (0.105, 0.0032, 0.0105, -5.0))):
        wk = _make_ribbon(f"VFX_V21_RewindWake_{k}", ln, wd, rad, math.pi * k + 0.55, tw, m_wake, col, rew_root, x_dir=1.0, flare=0.50, x_start=-0.002, n_s=72, tube_nv=12)
        _kf_tr(wk, 336, rot=Euler((0.0, 0.0, 0.0), "XYZ")); _kf_tr(wk, 360, rot=Euler((1.6 * math.pi if k == 0 else -1.4 * math.pi, 0.0, 0.0), "XYZ"))
        SA.set_fcurve_interp(wk, "LINEAR"); SA.keyframe_visibility(wk, [(336, 360)], total_frames=tf); ribbons.append(wk)
    # 1f-baked crisp `<<` chevrons w/ slim translucent navy-cyan rim (f=341..417)
    ch_root, prev_eu = _make_empty("VFX_V21_RewindChevronRoot", (0.0, 0.0, 0.0), col, vfx_root), None
    for fr in range(341, 418):
        loc, fwd, right, up, q_cam, lens, foc, fstop = _cam_basis(float(fr))
        dist = max(QA.compute_dof_slab_m(foc, lens, fstop)[0] + 0.006, foc * 0.94)
        hw, hh = dist * (C.SENSOR_W_MM * 0.5) / lens, dist * (C.SENSOR_H_MM * 0.5) / lens
        nx, ny = _chevron_ndc(float(fr)); pos = loc + fwd * dist + right * (nx * hw) + up * (ny * hh)
        eu = SA.unwrap_euler_xyz((q_cam @ Quaternion((0.0, 1.0, 0.0), math.radians(8.0))).to_euler("XYZ"), prev_eu); prev_eu = eu
        _kf_tr(ch_root, fr, loc=pos, rot=Euler(eu, "XYZ"), sc=Vector((hw, hw, hw)))
    SA.set_fcurve_interp(ch_root, "LINEAR"); chevrons = []
    for tag, xc, ph in (("L", -0.064, 1.0), ("R", 0.064, 0.0)):
        keys = [(340, 0.0), (345, 1.00)] + [(fr, 0.82 + 0.18 * math.sin(2.0 * math.pi * (fr - 345.0) / 18.0 + ph * 1.6)) for fr in range(351, 412, 6)] + [(413, 0.88), (417, 0.0)]
        m_ch = _em_alpha_mat(f"Mat_V21_RewindChevron_{tag}", local_root, c_hot, c_deep, 1.9, 0.98, keys, mode="chevron", edge_pow=0.28)
        m_rim = _em_alpha_mat(f"Mat_V21_RewindChevronRim_{tag}", local_root, (0.005, 0.065, 0.180, 1.0), (0.003, 0.040, 0.120, 1.0), 0.45, 0.52, keys, mode="chevron", edge_pow=0.25)
        ch = _make_chevron_3d(f"VFX_V21_RewindChevron_{tag}", xc, m_ch, col, ch_root, rad_sc=1.0, z_off=0.0)
        rim = _make_chevron_3d(f"VFX_V21_RewindChevronRim_{tag}", xc, m_rim, col, ch_root, rad_sc=1.20, z_off=-0.0050)
        SA.keyframe_visibility(ch, [(341, 417)], total_frames=tf); SA.keyframe_visibility(rim, [(341, 417)], total_frames=tf); chevrons.extend((ch, rim))
    # Single soft feathered outer Fresnel Forehead Heal Halo strictly outside 12.68mm bore & clear of brows (f=352..380)
    fh_w, x_proud = C.CHAR_FOREHEAD_WORLD, float(fh_skin_x)
    m_hr = _em_alpha_mat("Mat_V21_ForeheadHealRing_0", local_root, c_deep, c_hot, 2.6, 0.42, [(351, 0.0), (356, 0.72), (366, 1.00), (374, 0.56), (379, 0.12), (380, 0.0)], mode="ring", edge_pow=0.95)
    pos_h = (x_proud - 0.0028, fh_w[1], 0.0); hr = _make_flush_heal_ring("VFX_V21_ForeheadHealRing_0", 1.06, 1.95, m_hr, col, vfx_root, pos_h)
    for fr, rr in ((352, 0.0155), (366, 0.0124), (374, 0.0058), (380, 0.0008)): _kf_tr(hr, fr, loc=Vector(pos_h), rot=Euler((0.0, 0.0, 0.0), "XYZ"), sc=Vector((rr, rr, rr)))
    SA.set_fcurve_interp(hr, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(hr, [(352, 380)], total_frames=tf); heal_rings = [hr]
    # Crisp cyan roll suction trails outside +X crater + suction wisps bridging -0.263..-0.285 (f=378..410, hero f=394)
    rs_root = _make_empty("VFX_V21_RollSuctionRoot", (C.SINGLE_ROLL_X + C.ROLL_RAD, 0.0, 0.0), col, vfx_root)
    for fr in (378, 394, 398, 402, 406, 410):
        rp = C.single_roll_pos(float(fr)); _kf_tr(rs_root, fr, loc=Vector((rp[0] + C.ROLL_RAD, rp[1], rp[2])))
    SA.set_fcurve_interp(rs_root, "BEZIER", handle_type="AUTO_CLAMPED")
    m_rs = _em_alpha_mat("Mat_V21_RollSuction", local_root, c_hot, c_deep, 3.6, 0.58, [(377, 0.0), (384, 0.78), (394, 1.00), (404, 0.55), (410, 0.0)], mode="tube", edge_pow=1.35)
    for k, wd in enumerate((0.0026, 0.0032, 0.0038)):
        rs = _make_ribbon(f"VFX_V21_RollSuctionArm_{k}", 0.145, wd, 0.0085, (2.0 * math.pi * k) / 3.0, 5.0, m_rs, col, rs_root, x_dir=1.0, flare=1.9, x_start=0.008, n_s=72, tube_nv=12)
        for fr, ang_x, sc in ((378, 0.0, 0.92), (394, -2.2 * math.pi, 1.0), (410, -4.4 * math.pi, 0.25)): _kf_tr(rs, fr, rot=Euler((ang_x, 0.0, 0.0), "XYZ"), sc=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(rs, "LINEAR"); SA.keyframe_visibility(rs, [(378, 410)], total_frames=tf); ribbons.append(rs)
    m_br = _em_alpha_mat("Mat_V21_RollBridgeWisp", local_root, c_hot, c_deep, 2.0, 0.24, [(383, 0.0), (388, 0.65), (394, 1.00), (398, 0.25), (401, 0.0)], mode="tube", edge_pow=2.1)
    for k, (wd, rd) in enumerate(((0.0020, 0.0072), (0.0024, 0.0080), (0.0022, 0.0084))):
        bw = _make_ribbon(f"VFX_V21_RollBridgeWisp_{k}", 0.024, wd, rd, (2.0 * math.pi * k) / 3.0 + 0.4, 2.6, m_br, col, rs_root, x_dir=-1.0, flare=-0.18, x_start=-2.0 * C.ROLL_RAD, n_s=36, tube_nv=10)
        for fr, ang_x in ((384, 0.0), (394, 1.4 * math.pi), (401, 2.4 * math.pi)): _kf_tr(bw, fr, rot=Euler((ang_x, 0.0, 0.0), "XYZ"))
        SA.set_fcurve_interp(bw, "LINEAR"); SA.keyframe_visibility(bw, [(384, 401)], total_frames=tf); ribbons.append(bw)
    # Thin Translucent Helical Barrel-Suck Spirals + Delicate Grazing Suction Rings at Deagle muzzle (f=419..435, hero f=425)
    vtx_root = _make_empty("VFX_V21_BarrelVortexRoot", (C.X_MUZZLE + 0.006, 0.0, 0.0), col, vfx_root)
    m_vtx = _em_alpha_mat("Mat_V21_BarrelVortex", local_root, c_hot, c_deep, 2.8, 0.45, [(418, 0.0), (421, 0.88), (425, 1.00), (431, 0.84), (435, 0.0)], mode="vortex", edge_pow=1.85)
    m_vr = _shock_fresnel_mat("Mat_V21_BarrelVortexRing", vtx_root, c_deep, c_hot, 2.0, 0.18, [(418, 0.0), (421, 0.80), (425, 1.00), (431, 0.72), (435, 0.0)], facing_pow=2.8, n_sc=54.0, n_lo=0.24)
    vortex_objs: list[bpy.types.Object] = []
    for k, wd in enumerate((0.0045, 0.0050, 0.0055)):
        vb = _make_ribbon(f"VFX_V21_BarrelVortexArm_{k}", 0.145, wd, 0.010, (2.0 * math.pi * k) / 3.0, 7.5, m_vtx, col, vtx_root, x_dir=1.0, flare=2.5, x_start=-0.006, n_s=64, tube_nv=12)
        for fr, ang_x, sc in ((419, 0.0, 1.0), (425, -2.2 * math.pi, 1.0), (435, -5.4 * math.pi, 0.25)): _kf_tr(vb, fr, rot=Euler((ang_x, 0.0, 0.0), "XYZ"), sc=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(vb, "LINEAR"); SA.keyframe_visibility(vb, [(419, 435)], total_frames=tf); vortex_objs.append(vb)
    for idx, (dx, r0, r_pk, r1) in enumerate(((0.014, 1.25, 0.90, 0.35), (0.042, 1.35, 1.00, 0.38))):
        vr = _make_shock_ring(f"VFX_V21_BarrelVortexRing_{idx}", 0.010, 0.032 + 0.008 * idx, 0.016, m_vr, col, vtx_root, (dx, 0.0, 0.0))
        for fr, rr in ((419, r0), (425, r_pk), (435, r1)): _kf_tr(vr, fr, loc=Vector((dx, 0.0, 0.0)), sc=Vector((rr, rr, rr)))
        SA.set_fcurve_interp(vr, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(vr, [(419, 435)], total_frames=tf); vortex_objs.append(vr)
    return {"root": vfx_root, "rewind_track": rew_root, "ribbons": ribbons, "chevron_root": ch_root, "chevrons": chevrons, "heal_rings": heal_rings, "barrel_vortex": vortex_objs}

def _build_entry_impact_ring(col: Any, local_root: Any, fh_skin_x: float, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Soft additive pale cyan-white forehead entry shock collar clear of brows & far eye (f=220..229, peak f=224)."""
    entry_root = _make_empty("VFX_V21_EntryImpactRoot", C.CHAR_FOREHEAD_WORLD, col, local_root)
    dx_s = float(fh_skin_x) - float(C.CHAR_FOREHEAD_WORLD[0])
    m_sh = _shock_fresnel_mat("Mat_V21_EntryShockRing", entry_root, (0.75, 0.90, 1.0, 1.0), (0.84, 0.94, 1.0, 1.0), 1.3, 0.14, [(219, 0.0), (221, 0.72), (224, 1.00), (227, 0.45), (229, 0.0)], facing_pow=2.8, n_sc=56.0, n_lo=0.28, additive=True, soft_rim=True)
    m_ms = _shock_fresnel_mat("Mat_V21_EntryMistRing", entry_root, (0.75, 0.90, 1.0, 1.0), (0.86, 0.95, 1.0, 1.0), 1.3, 0.11, [(219, 0.0), (222, 0.80), (224, 1.00), (227, 0.50), (229, 0.0)], facing_pow=3.0, n_sc=96.0, n_lo=0.22, additive=True, soft_rim=True)
    sh = _make_shock_ring("VFX_V21_EntryShockRing", 0.0080, 0.0155, -0.012, m_sh, col, entry_root, (dx_s - 0.002, 0.0, 0.0))
    ms = _make_shock_ring("VFX_V21_EntryMistRing", 0.0078, 0.0185, -0.017, m_ms, col, entry_root, (dx_s - 0.004, 0.0, 0.0))
    for obj, s0, s1 in ((sh, 0.42, 1.28), (ms, 0.38, 1.35)):
        for fr, sc in ((220, s0), (224, 1.00), (229, s1)): _kf_tr(obj, fr, sc=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(220, 229)], total_frames=tf)
    return entry_root, [sh, ms]

def _build_exit_air_blast(col: Any, local_root: Any, tf: int) -> tuple[bpy.types.Object, bpy.types.Object, None, list[bpy.types.Object]]:
    """Compact non-veiling exit blast (l_tot<=0.028, X=0.518..0.543 strictly behind bullet) + crisp cyan-white ExitMachRings."""
    blast_root = _make_empty("VFX_V21_HeadExitBlastRoot", C.CHAR_SKULL_EXIT_WORLD, col, local_root)
    mat, nt, out, tc = _new_mat_local("Mat_V21_HeadExitBlast", blast_root)
    vapor_n = _map_range(nt, _warped_noise(nt, tc.outputs["Object"], 22.0, 0.022, 42.0, 5.0), 0.30, 0.74, 0.0, 1.0)
    sep_o, geo = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(tc.outputs["Object"], sep_o.inputs["Vector"])
    r_yz = _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", sep_o.outputs["Y"], sep_o.outputs["Y"]), _math(nt, "MULTIPLY", sep_o.outputs["Z"], sep_o.outputs["Z"])))
    r_clr = _map_range(nt, r_yz, 0.011, 0.015, 0.0, 1.0)
    x_env = _math(nt, "MULTIPLY", _map_range(nt, sep_o.outputs["X"], 0.004, 0.011, 0.25, 1.0), _map_range(nt, sep_o.outputs["X"], 0.020, 0.029, 1.0, 0.0), True)
    core = _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.1, True)
    fade = nt.nodes.new("ShaderNodeValue"); _kf_val(fade, [(247, 0.0), (250, 0.65), (256, 1.00), (264, 0.56), (274, 0.18), (280, 0.0)], nt)
    alpha = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", core, vapor_n, True), _math(nt, "MULTIPLY", x_env, r_clr, True), True), _math(nt, "MULTIPLY", fade.outputs[0], 0.22, True), True)
    diff, em, mx_sh = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(_mix(nt, "RGBA", vapor_n, (0.86, 0.95, 1.0, 1.0), (1.0, 1.0, 1.0, 1.0)), diff.inputs["Color"])
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value, mx_sh.inputs["Fac"].default_value = (0.86, 0.96, 1.0, 1.0), 1.70, 0.84
    nt.links.new(diff.outputs["BSDF"], mx_sh.inputs[1]); nt.links.new(em.outputs["Emission"], mx_sh.inputs[2])
    tr, mx, mx_bf = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(alpha, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(mx_sh.outputs["Shader"], mx.inputs[2])
    nt.links.new(geo.outputs["Backfacing"], mx_bf.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mx_bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx_bf.inputs[2]); _shadow_bypass(nt, out, mx_bf.outputs["Shader"])
    bm, x0 = bmesh.new(), 0.004
    for l_tot, r_max, ph, tw in ((0.025, 0.022, 0.4, 2.4), (0.020, 0.017, 2.3, -2.0), (0.015, 0.013, 4.1, 1.8)):
        nu, nv = 24, 32
        rings = [[bm.verts.new((x0 + u * l_tot, max(0.0115, rad * fl) * math.cos(a), max(0.0115, rad * fl) * math.sin(a))) for iv in range(nv) for a in (2.0 * math.pi * iv / nv,)
                  for fl in (1.0 + 0.14 * math.sin(6.0 * a + tw * u + ph) + 0.08 * math.cos(9.0 * a - 3.5 * u),)]
                 for iu in range(nu + 1) for u in (iu / float(nu),) for rad in (0.0120 + r_max * (max(0.0, math.sin(math.pi * (u ** 0.68))) ** 0.82),)]
        _loft_rings(bm, rings, close_u=False)
    bm.normal_update()
    for f in bm.faces: f.normal_flip() if (f.normal.y * f.calc_center_median().y + f.normal.z * f.calc_center_median().z < 0.0) else None
    blast_obj = _finish("VFX_V21_HeadExitBlast", bm, mat, col, blast_root)
    for fr, sc, rx in ((248, (0.48, 0.48, 0.48), 0.0), (252, (0.86, 0.86, 0.86), 0.10), (256, (1.00, 1.00, 1.00), 0.18), (266, (1.06, 1.10, 1.10), 0.28), (280, (1.08, 1.12, 1.12), 0.34)):
        _kf_tr(blast_obj, fr, sc=Vector(sc), rot=Euler((rx, 0.0, 0.0), "XYZ"))
    SA.set_fcurve_interp(blast_obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(blast_obj, [(248, 280)], total_frames=tf)
    m_mach = _shock_fresnel_mat("Mat_V21_ExitMachRing", blast_root, (0.58, 0.86, 1.0, 1.0), (0.88, 0.97, 1.0, 1.0), 1.9, 0.18, [(247, 0.0), (252, 0.85), (256, 1.00), (266, 0.50), (274, 0.15), (280, 0.0)], facing_pow=3.1, n_sc=54.0, n_lo=0.26)
    mach_rings: list[bpy.types.Object] = []
    for idx, (xp, r_in, r_out, sw, s0, s_pk, s_end) in enumerate(((0.018, 0.013, 0.032, -0.016, 0.52, 1.00, 1.16), (0.036, 0.015, 0.040, -0.020, 0.48, 1.00, 1.18))):
        mr = _make_shock_ring(f"VFX_V21_ExitMachRing_{idx}", r_in, r_out, sw, m_mach, col, blast_root, (xp, 0.0, 0.0))
        for fr, rr in ((248, s0), (256, s_pk), (266, s_end), (280, s_end * 1.04)): _kf_tr(mr, fr, loc=Vector((xp, 0.0, 0.0)), sc=Vector((rr, rr, rr)))
        SA.set_fcurve_interp(mr, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(mr, [(248, 280)], total_frames=tf); mach_rings.append(mr)
    return blast_root, blast_obj, None, mach_rings

_build_tunnel_smoke = GSVFX.build_tunnel_smoke

def build_v21_rewind_and_vfx(scene: Any, col: Any, local_root: Any, forehead_world_x: float | None = None) -> dict[str, Any]:
    """Build S3-11 V21 Rewind, Entry Shock/Mist Rings, Compact Exit Blast + Fresnel Shock Rings & Coherent Gunsmoke."""
    _ = scene; tf = int(C.TOTAL_FRAMES); fh_skin_x = float(forehead_world_x) if forehead_world_x is not None else float(C.CHAR_FOREHEAD_WORLD[0])
    rew = _build_rewind_vfx(col, local_root, fh_skin_x, tf); entry_root, entry_rings = _build_entry_impact_ring(col, local_root, fh_skin_x, tf)
    blast_root, blast_obj, wisps_obj, mach_rings = _build_exit_air_blast(col, local_root, tf); smoke_root, smoke_obj = _build_tunnel_smoke(col, local_root, tf)
    pop_root = _make_empty("VFX_V21_ComicPopRoot", C.CHAR_HEAD_CENTER, col, local_root)
    return {**rew, "entry_impact_root": entry_root, "entry_impact_rings": entry_rings, "head_exit_blast_root": blast_root, "head_exit_blast": blast_obj,
            "head_exit_wisps": wisps_obj, "head_exit_mach_rings": mach_rings, "tunnel_smoke_root": smoke_root, "tunnel_smoke": smoke_obj, "comic_pop_root": pop_root, "comic_pop_burst": None}
