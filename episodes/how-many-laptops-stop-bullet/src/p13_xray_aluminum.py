"""p13_xray_aluminum.py — Beat 4B +X Optical Circular X-Ray Portal, Solid 3-Laptop Cutaway & Aluminum Shear (<= 350L)."""
from __future__ import annotations
import math, sys; from pathlib import Path; from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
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
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _new_mat(name: str) -> tuple[bpy.types.Material, Any, Any]:
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")
def _set_bsdf(bs: Any, **kw: Any) -> None:
    for k, v in kw.items():
        if k in bs.inputs: bs.inputs[k].default_value = v
def _tex_vec(nt: Any, ref_obj: Any, scale: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = ref_obj
    if scale == (1.0, 1.0, 1.0): return tc.outputs["Object"]
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); return mp.outputs["Vector"]
def _add_noise_bump(nt: Any, bs: Any, ref_obj: Any, vsc: tuple[float, float, float], sc: float, det: float, b_str: float, b_dst: float) -> Any:
    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = sc, det, b_str, b_dst
    nt.links.new(_tex_vec(nt, ref_obj, vsc), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
    return ns.outputs["Fac"]
def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any | None) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])
def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool | None = True, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if smooth is not None:
        for f in bm.faces: f.smooth = smooth
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o
def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0) -> None:
    if x1 <= x0 + 1e-6 or y1 <= y0 + 1e-6 or z1 <= z0 + 1e-6: return
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        f = bm.faces.new(tuple(vs[i] for i in q)); f.material_index, f.smooth = mi, False
def _cfg(C: Any) -> dict[str, Any]:
    tf, (f0, f1), ev = int(getattr(C, "TOTAL_FRAMES", 1440)), tuple(getattr(C, "BEATS", {}).get("4B_XRAY_FLATTEN", (829, 1026))), getattr(C, "EV", {})
    ap_frs = tuple(sorted(set([1, max(1, f0 - 1)] + list(range(f0, min(f1, f0 + 8) + 1)) + [(f0 + f1) // 2] + list(range(max(f0, f1 - 8), f1 + 1)) + [min(tf, f1 + 1), tf])))
    return {"tf": tf, "vis": (int(f0), int(f1)), "f0": int(f0), "f1": int(f1), "ap_frs": ap_frs, "f_ent": int(ev.get("stack_entry", 834)), "f_sh2": int(ev.get("shell2_hit", 930)), "f_xr1": int(ev.get("xray_end", 1024)), "z_line": float(getattr(C, "Z_LINE", 1.100)), "z_base": float(getattr(C, "Z_LAPTOP_BASE", 0.960)), "z_top": float(getattr(C, "Z_LAPTOP_TOP", 1.181)), "lens_r": float(getattr(C, "XRAY_LENS_RAD", 0.038)), "cam_side": -1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0, "n_lap": int(getattr(C, "N_LAPTOPS_STACK", 3)), "pitch": float(getattr(C, "LAPTOP_PITCH_STACK", 0.022)), "y_front": float(getattr(C, "Y_STACK_FRONT", 0.720)), "y_back": float(getattr(C, "Y_STACK_BACK", 0.786)), "bul_r": float(getattr(C, "BULLET_RAD", 0.00451))}
def _xw(C: Any, fr: float, g: dict[str, Any]) -> float: return 0.0 if (fr < g["f0"] or fr > g["f1"]) else (float(C.xray_weight_at(float(fr))) if hasattr(C, "xray_weight_at") else 1.0)
def _ap_scale(C: Any, fr: float, g: dict[str, Any]) -> float: return 0.42 + 0.58 * _xw(C, fr, g)
def _xw_node(nt: Any, C: Any, g: dict[str, Any]) -> Any:
    v = nt.nodes.new("ShaderNodeValue"); _kf_sock(v.outputs[0], [(fr, _xw(C, float(fr), g)) for fr in g["ap_frs"]], nt); return v.outputs[0]
def _radial_yz(nt: Any, lens_root: Any, C: Any, g: dict[str, Any]) -> Any:
    tc, sep, cb, dist = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ", "ShaderNodeVectorMath"))
    tc.object, dist.operation = lens_root, "DISTANCE"; cb.inputs["X"].default_value, dist.inputs[1].default_value = 0.0, (0.0, 0.0, 0.0)
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(sep.outputs["Y"], cb.inputs["Y"]); nt.links.new(sep.outputs["Z"], cb.inputs["Z"]); nt.links.new(cb.outputs["Vector"], dist.inputs[0])
    ap = nt.nodes.new("ShaderNodeValue"); _kf_sock(ap.outputs[0], [(fr, _ap_scale(C, float(fr), g)) for fr in g["ap_frs"]], nt)
    return _mn(nt, "DIVIDE", dist.outputs["Value"], ap.outputs[0])
def _wire_clip(nt: Any, surf: Any, out: Any, lens_root: Any, r0: float, r1: float, C: Any, g: dict[str, Any], extra_a: Any = None, outside: bool = False) -> None:
    fac = _mr(nt, _radial_yz(nt, lens_root, C, g), r0, r1, 0.0 if outside else 1.0, 1.0 if outside else 0.0)
    if outside: fac = _mn(nt, "MULTIPLY", fac, _mn(nt, "SUBTRACT", 1.0, nt.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], True), True)
    _wire_fade(nt, surf, out, _mn(nt, "MULTIPLY", fac, extra_a, True) if extra_a is not None else fac)
def _anim_ap(o: Any, C: Any, g: dict[str, Any]) -> None:
    for fr in g["ap_frs"]:
        if g["vis"][0] <= fr <= g["vis"][1]: s = _ap_scale(C, float(fr), g); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [g["vis"]], total_frames=g["tf"])


def _build_portal_and_lights(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """72-seg titanium bezel, TIR-proof glass, 3-laptop beveled MacBook-silver outer facade & Beat-4B softbox/micro lights."""
    cs, lr, tf, vis, ns_r, x_fac, x_bez, x_gl = g["cam_side"], g["lens_r"], g["tf"], g["vis"], 72, g["cam_side"] * 0.028, g["cam_side"] * 0.029, g["cam_side"] * 0.030

    m_bz, nt_bz, out_bz = _new_mat("Mat_P13_XRay_TitaniumBezel"); bs_bz = nt_bz.nodes.new("ShaderNodeBsdfPrincipled")
    _add_noise_bump(nt_bz, bs_bz, tex_ref, (12.0, 12.0, 48.0), 180.0, 6.0, 0.06, 0.00022)
    _set_bsdf(bs_bz, **{"Base Color": (0.14, 0.15, 0.17, 1.0), "Metallic": 0.94, "Roughness": 0.20, "Anisotropic": 0.0}); _wire_fade(nt_bz, bs_bz.outputs["BSDF"], out_bz, _xw_node(nt_bz, C, g))

    m_rm, nt_r, out_r = _new_mat("Mat_P13_XRay_OpticRim"); bs_r = nt_r.nodes.new("ShaderNodeBsdfPrincipled")
    _add_noise_bump(nt_r, bs_r, tex_ref, (16.0, 16.0, 48.0), 140.0, 5.0, 0.04, 0.00018)
    _set_bsdf(bs_r, **{"Base Color": (0.26, 0.29, 0.34, 1.0), "Metallic": 1.0, "Roughness": 0.22, "Anisotropic": 0.0, "Emission Strength": 0.0})
    _wire_fade(nt_r, bs_r.outputs["BSDF"], out_r, _xw_node(nt_r, C, g))

    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = _finish_mesh(name, bm, [mat], col, lens_root); _anim_ap(o, C, g); return o

    bz_o = _torus("Hero_P13_XRay_TitaniumBezel", m_bz, ((0.0008, 0.0018), (0.0018, 0.0032), (0.0040, 0.0032), (0.0046, 0.0014), (0.0046, -0.0040), (0.0008, -0.0040)))
    rm_o = _torus("Hero_P13_XRay_OpticRim", m_rm, ((-0.0005, 0.0005), (-0.0001, 0.0012), (0.0007, 0.0012), (0.0010, 0.0003), (0.0010, -0.0008), (-0.0005, -0.0008)))
    rm_o.visible_glossy = rm_o.visible_diffuse = False

    m_gl, nt_g, out_g = _new_mat("Mat_P13_XRay_OpticalGlass")
    tr_g, gl_g, lw_g, mx_g = (nt_g.nodes.new(t) for t in ("ShaderNodeBsdfTransparent", "ShaderNodeBsdfGlossy", "ShaderNodeLayerWeight", "ShaderNodeMixShader"))
    tr_g.inputs["Color"].default_value, gl_g.inputs["Color"].default_value, gl_g.inputs["Roughness"].default_value, lw_g.inputs["Blend"].default_value = (1.0, 1.0, 1.0, 1.0), (0.90, 0.96, 1.00, 1.0), 0.015, 0.16
    nt_g.links.new(_mn(nt_g, "MULTIPLY", _mr(nt_g, lw_g.outputs["Fresnel"], 0.0, 1.0, 0.012, 0.26), _xw_node(nt_g, C, g), True), mx_g.inputs["Fac"])
    nt_g.links.new(tr_g.outputs["BSDF"], mx_g.inputs[1]); nt_g.links.new(gl_g.outputs["BSDF"], mx_g.inputs[2]); _wire_fade(nt_g, mx_g.outputs["Shader"], out_g, None)
    bm_g = bmesh.new(); vc_g = bm_g.verts.new((x_gl + cs * 0.0016, 0.0, 0.0))
    rgs_g = [[bm_g.verts.new((x_gl + cs * 0.0016 * (1.0 - u * u), lr * u * math.cos(a), lr * u * math.sin(a))) for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)] for u in (0.20, 0.42, 0.64, 0.84, 0.995)]
    for i in range(ns_r):
        t = (vc_g, rgs_g[0][i], rgs_g[0][(i + 1) % ns_r]); bm_g.faces.new(tuple(reversed(t)) if cs < 0 else t).smooth = True
    for k in range(len(rgs_g) - 1):
        for i in range(ns_r):
            q = (rgs_g[k][i], rgs_g[k + 1][i], rgs_g[k + 1][(i + 1) % ns_r], rgs_g[k][(i + 1) % ns_r]); bm_g.faces.new(tuple(reversed(q)) if cs < 0 else q).smooth = True
    gl_o = _finish_mesh("Hero_P13_XRay_OpticalGlass", bm_g, [m_gl], col, lens_root); _anim_ap(gl_o, C, g)

    # Dark anodized brushed Space-Grey MacBook aluminum outer facade (matches Beat 5)
    m_fa, nt_f, out_f = _new_mat("Mat_P13_XRay_OuterFacade"); bs_f, sep_f, tan_f = nt_f.nodes.new("ShaderNodeBsdfPrincipled"), nt_f.nodes.new("ShaderNodeSeparateXYZ"), nt_f.nodes.new("ShaderNodeTangent")
    tan_f.direction_type, tan_f.axis = "RADIAL", "Z"; nt_f.links.new(tan_f.outputs["Tangent"], bs_f.inputs["Tangent"])
    nt_f.links.new(_tex_vec(nt_f, tex_ref), sep_f.inputs["Vector"]); n_fa = _add_noise_bump(nt_f, bs_f, tex_ref, (8.0, 3.0, 220.0), 64.0, 10.0, 0.16, 0.00022)
    seam_pp = _mn(nt_f, "PINGPONG", _mn(nt_f, "SUBTRACT", sep_f.outputs["Y"], g["y_front"]), 0.5 * g["pitch"])
    _set_bsdf(bs_f, **{"Base Color": (0.14, 0.155, 0.18, 1.0), "Metallic": 1.0, "Roughness": 0.32, "Anisotropic": 0.28})
    nt_f.links.new(_mix_c(nt_f, _mr(nt_f, seam_pp, 0.5 * g["pitch"] - 0.00055, 0.5 * g["pitch"], 0.0, 0.65), _mix_c(nt_f, n_fa, (0.11, 0.125, 0.15, 1.0), (0.16, 0.18, 0.21, 1.0)), (0.032, 0.036, 0.044, 1.0)), bs_f.inputs["Base Color"])
    _wire_clip(nt_f, bs_f.outputs["BSDF"], out_f, lens_root, lr - 0.0004, lr + 0.0010, C, g, outside=True)

    m_sm, nt_sm, out_sm = _new_mat("Mat_P13_XRay_OuterSeam"); bs_sm = nt_sm.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs_sm, **{"Base Color": (0.075, 0.082, 0.095, 1.0), "Metallic": 1.0, "Roughness": 0.36}); _wire_clip(nt_sm, bs_sm.outputs["BSDF"], out_sm, lens_root, lr - 0.0004, lr + 0.0010, C, g, outside=True)

    bm_f, x0, x1, zb, zt = bmesh.new(), (-0.0182 if cs > 0 else x_fac), (x_fac if cs > 0 else 0.0182), g["z_base"], g["z_top"]
    for i in range(g["n_lap"]):
        yc = float(C.laptop_stack_y(i))
        ret = bmesh.ops.create_cube(bm_f, size=1.0, matrix=Matrix.Translation((0.5 * (x0 + x1), yc, 0.5 * (zb + zt))) @ Matrix.Diagonal((x1 - x0, 0.0182, zt - zb, 1.0)))
        bmesh.ops.bevel(bm_f, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=0.0014, segments=3, affect="EDGES", clamp_overlap=True)
    bm_f.normal_update()
    front_fs = [f for f in bm_f.faces if f.normal.x * cs > 0.99 and f.calc_area() > 4e-4]
    if front_fs: bmesh.ops.inset_individual(bm_f, faces=front_fs, thickness=0.0008, depth=0.0)
    for f in bm_f.faces: f.material_index, f.smooth = 0, True
    for i in range(g["n_lap"] - 1):
        yc = float(C.laptop_stack_y(i)); xs0, xs1 = (-0.0160, x_fac - 0.0036) if cs > 0 else (x_fac + 0.0036, 0.0160)
        _add_box(bm_f, xs0, xs1, yc + 0.0089, yc + 0.0131, zb + 0.0015, zt - 0.0015, mi=1)
    fac_o = _finish_mesh("Hero_P13_XRay_OuterFacade", bm_f, [m_fa, m_sm], col, stack_root, smooth=True); SA.keyframe_visibility(fac_o, [vis], total_frames=tf)

    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, lpow, lsz, lsy, lspr in (("L_P13_XRayMicroKey", (cs * 0.18, -0.14, 0.20), (0.96, 0.98, 1.00), 2.80, 0.10, 0.10, 84.0), ("L_P13_XRayMicroRim", (cs * 0.16, 0.16, -0.18), (1.00, 0.86, 0.68), 1.35, 0.10, 0.10, 92.0), ("L_P13_XRayFacadeSoftbox", (cs * 0.56, -0.05, 0.07), (0.97, 0.98, 1.00), 0.5, 0.44, 0.78, 110.0)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = ("RECTANGLE" if lsz != lsy else "SQUARE"), lsz, lcol, 0.0
        if lsz != lsy: ld.size_y = lsy
        if hasattr(ld, "spread"): ld.spread = math.radians(lspr)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_transmission, lo.visible_glossy, lo.visible_diffuse = lens_root, Vector(lloc), False, False, True, True
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in g["ap_frs"]: ld.energy = lpow * _xw(C, float(fr), g); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "outer_facade": fac_o, "micro_lights": lights}


def _build_laptop_cross_section(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Solid 3-laptop cutaway: Space-Grey Al plates, dark fiberglass PCB (M=0), cylindrical copper heatpipes, charcoal Li-Po."""
    tf, vis, zl, zb, zt, r_c0, r_c1 = g["tf"], g["vis"], g["z_line"], g["z_base"], g["z_top"], g["lens_r"] - 0.0005, g["lens_r"] + 0.0012

    def _pbr_clip(name: str, base_c: tuple[float, ...], metal: float, rough: float, aniso: float = 0.0, coat: float = 0.0, b_sc: tuple[float, float, float] = (8.0, 8.0, 64.0), b_str: float = 0.06) -> bpy.types.Material:
        m, nt, out = _new_mat(name); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
        _add_noise_bump(nt, bs, tex_ref, b_sc, 48.0, 6.0, b_str, 0.00022)
        if aniso > 0.05 and "Tangent" in bs.inputs:
            tn = nt.nodes.new("ShaderNodeTangent"); tn.direction_type, tn.axis = "RADIAL", "Z"; nt.links.new(tn.outputs["Tangent"], bs.inputs["Tangent"])
        _set_bsdf(bs, **{"Base Color": base_c, "Metallic": metal, "Roughness": rough, "Anisotropic": aniso, "Coat Weight": coat, "Emission Strength": 0.0}); _wire_clip(nt, bs.outputs["BSDF"], out, lens_root, r_c0, r_c1, C, g); return m

    m_al = _pbr_clip("Mat_P13_XRay_AlumPlate", (0.38, 0.41, 0.46, 1.0), 1.0, 0.28, 0.30, 0.0, (4.0, 8.0, 96.0), 0.05)
    m_cu = _pbr_clip("Mat_P13_XRay_CopperPipe", (0.76, 0.34, 0.15, 1.0), 1.0, 0.18, 0.42, 0.0, (6.0, 6.0, 48.0), 0.04)
    m_ic = _pbr_clip("Mat_P13_XRay_SiliconIC", (0.018, 0.020, 0.024, 1.0), 0.0, 0.40, 0.0, 0.10, (24.0, 24.0, 24.0), 0.05)
    m_bk = _pbr_clip("Mat_P13_XRay_ChassisBack", (0.048, 0.052, 0.062, 1.0), 1.0, 0.38, 0.0, 0.0, (12.0, 12.0, 12.0), 0.07)

    m_pcb, nt_p, out_p = _new_mat("Mat_P13_XRay_EmeraldPCB")
    bs_p, wv_z, wv_y, ns_p, tv_p = nt_p.nodes.new("ShaderNodeBsdfPrincipled"), nt_p.nodes.new("ShaderNodeTexWave"), nt_p.nodes.new("ShaderNodeTexWave"), nt_p.nodes.new("ShaderNodeTexNoise"), _tex_vec(nt_p, tex_ref)
    for wv, bd, sc in ((wv_z, "Z", 420.0), (wv_y, "Y", 320.0)):
        wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", bd, sc, 0.22; nt_p.links.new(tv_p, wv.inputs["Vector"])
    ns_p.inputs["Scale"].default_value, ns_p.inputs["Detail"].default_value = 48.0, 5.0; nt_p.links.new(tv_p, ns_p.inputs["Vector"])
    trace = _mn(nt_p, "MULTIPLY", _mr(nt_p, _mn(nt_p, "MAXIMUM", wv_z.outputs["Fac"], wv_y.outputs["Fac"], True), 0.962, 0.992, 0.0, 1.0), _mr(nt_p, ns_p.outputs["Fac"], 0.46, 0.72, 0.0, 1.0), True)
    nt_p.links.new(_mix_c(nt_p, trace, (0.010, 0.038, 0.020, 1.0), (0.056, 0.044, 0.018, 1.0)), bs_p.inputs["Base Color"])
    _add_noise_bump(nt_p, bs_p, tex_ref, (40.0, 40.0, 40.0), 95.0, 5.0, 0.05, 0.00016)
    _set_bsdf(bs_p, Metallic=0.0, Roughness=0.56, **{"Coat Weight": 0.06, "Coat Roughness": 0.34, "Emission Strength": 0.0}); _wire_clip(nt_p, bs_p.outputs["BSDF"], out_p, lens_root, r_c0, r_c1, C, g)

    m_bat, nt_b, out_b = _new_mat("Mat_P13_XRay_LiPoFoil"); bs_b, sep_b = nt_b.nodes.new("ShaderNodeBsdfPrincipled"), nt_b.nodes.new("ShaderNodeSeparateXYZ")
    nt_b.links.new(_tex_vec(nt_b, tex_ref), sep_b.inputs["Vector"]); _add_noise_bump(nt_b, bs_b, tex_ref, (18.0, 18.0, 18.0), 42.0, 5.0, 0.12, 0.00032)
    nt_b.links.new(_mix_c(nt_b, _mr(nt_b, _mn(nt_b, "PINGPONG", sep_b.outputs["Z"], 0.0095), 0.0, 0.0010, 0.85, 0.0), (0.024, 0.027, 0.032, 1.0), (0.010, 0.012, 0.016, 1.0)), bs_b.inputs["Base Color"])
    _set_bsdf(bs_b, Metallic=0.0, Roughness=0.48, **{"Coat Weight": 0.08, "Coat Roughness": 0.30, "Emission Strength": 0.0}); _wire_clip(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, r_c0, r_c1, C, g)

    def _add_pipe(bm_: Any, xc: float, yc: float, z0_: float, z1_: float, rx: float, ry: float, mi: int = 4) -> None:
        if z1_ <= z0_ + 1e-4: return
        vs = set(bmesh.ops.create_cone(bm_, cap_ends=True, cap_tris=False, segments=20, radius1=1.0, radius2=1.0, depth=z1_ - z0_, matrix=Matrix.Translation((xc, yc, 0.5 * (z0_ + z1_))) @ Matrix.Diagonal((rx, ry, 1.0, 1.0)))["verts"])
        for f in bm_.faces:
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)

    bm, x_bk, x_mid, x_fg, dz_ch = bmesh.new(), -0.0182, -0.0086, 0.0032, 0.0098
    _add_box(bm, x_bk, -0.0148, g["y_front"], g["y_back"], zb, zt, mi=0)
    for i in range(g["n_lap"]):
        yc = float(C.laptop_stack_y(i))
        for y0, y1 in ((yc - 0.0090, yc - 0.0068), (yc + 0.0068, yc + 0.0090)):
            _add_box(bm, -0.0148, x_mid, y0, y1, zb, zt, mi=1); _add_box(bm, x_mid, x_fg, y0, y1, zl + dz_ch, zt, mi=1); _add_box(bm, x_mid, x_fg, y0, y1, zb, zl - dz_ch, mi=1)
        _add_box(bm, -0.0148, x_mid, yc - 0.0064, yc - 0.0046, zb, zt, mi=2); _add_box(bm, x_mid, x_fg - 0.0012, yc - 0.0064, yc - 0.0046, zl + dz_ch, zt, mi=2); _add_box(bm, x_mid, x_fg - 0.0012, yc - 0.0064, yc - 0.0046, zb, zl - dz_ch, mi=2)
        for ic_dz in (-0.036, -0.025, -0.015, -0.004, 0.005, 0.016, 0.027, 0.038):
            _add_box(bm, -0.0146, x_fg - 0.0016 if abs(ic_dz) > dz_ch else x_mid + 0.0005, yc - 0.0046, yc - 0.0030, zl + ic_dz - 0.0038, zl + ic_dz + 0.0038, mi=3)
        _add_pipe(bm, -0.0114, yc - 0.0011, zb + 0.010, zt - 0.010, 0.0022, 0.0014, mi=4)
        for z_lo, z_hi in ((zl + dz_ch + 0.002, zl + 0.036), (zl - 0.036, zl - dz_ch - 0.002)): _add_pipe(bm, 0.0006, yc - 0.0011, z_lo, z_hi, 0.0018, 0.0014, mi=4)
        for ci in range(8):
            cz0, cz1 = zl - 0.048 + ci * 0.0124, zl - 0.037 + ci * 0.0124; _add_box(bm, -0.0148, x_mid, yc + 0.0008, yc + 0.0062, cz0, cz1, mi=5)
            if cz0 > zl + dz_ch or cz1 < zl - dz_ch: _add_box(bm, x_mid, x_fg - 0.0010, yc + 0.0008, yc + 0.0062, cz0, cz1, mi=5)
        if i < g["n_lap"] - 1:
            _add_box(bm, -0.0148, x_mid - 0.0008, yc + 0.0090, yc + 0.0130, zb, zt, mi=0); _add_box(bm, x_mid - 0.0008, x_fg - 0.0018, yc + 0.0090, yc + 0.0130, zl + dz_ch, zt, mi=0); _add_box(bm, x_mid - 0.0008, x_fg - 0.0018, yc + 0.0090, yc + 0.0130, zb, zl - dz_ch, mi=0)

    xsec_o = _finish_mesh("Hero_P13_XRay_LaptopCrossSection", bm, [m_bk, m_al, m_pcb, m_ic, m_cu, m_bat], col, stack_root, smooth=None)
    SA.keyframe_visibility(xsec_o, [vis], total_frames=tf); return {"cross_section": xsec_o}


def _build_shear_and_bore(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Solid sheared aluminum/PCB bore walls (zero pitch-black void!) + bright silver bevel rims & torn curls."""
    cs, tf, vis, zl, yf, yb, br, r_c0, r_c1 = g["cam_side"], g["tf"], g["vis"], g["z_line"], g["y_front"], g["y_back"], g["bul_r"], g["lens_r"] - 0.0010, g["lens_r"] + 0.0008
    b_frs = sorted(set(list(range(vis[0], vis[1] + 1, 2)) + [vis[0], g["f_ent"], g["f_sh2"], g["f_xr1"], vis[1]]))

    def _bore_lead_y(nt: Any) -> Any:
        sep, by_v = nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValue")
        nt.links.new(_tex_vec(nt, tex_ref), sep.inputs["Vector"]); _kf_sock(by_v.outputs[0], [(fr, float(C.bullet_pos_at(float(fr))[1]) - 0.0032) for fr in b_frs], nt)
        return _mn(nt, "SUBTRACT", by_v.outputs[0], sep.outputs["Y"])

    m_br, nt_b, out_b = _new_mat("Mat_P13_XRay_ShearedBore"); bs_b, sep_st = nt_b.nodes.new("ShaderNodeBsdfPrincipled"), nt_b.nodes.new("ShaderNodeSeparateXYZ")
    nt_b.links.new(_tex_vec(nt_b, tex_ref), sep_st.inputs["Vector"])
    n_b, dy_b = _add_noise_bump(nt_b, bs_b, tex_ref, (14.0, 2.2, 115.0), 42.0, 8.0, 0.28, 0.00040), _bore_lead_y(nt_b)
    strata = _mr(nt_b, _mn(nt_b, "PINGPONG", _mn(nt_b, "SUBTRACT", sep_st.outputs["Y"], yf), 0.011), 0.0015, 0.0085, 0.0, 1.0)
    soot_m = _mn(nt_b, "MULTIPLY", _mr(nt_b, dy_b, 0.0015, 0.024, 0.18, 0.88), _mr(nt_b, n_b, 0.22, 0.78, 0.50, 1.0), True)
    vor_e = nt_b.nodes.new("ShaderNodeTexVoronoi"); vor_e.feature, vor_e.inputs["Scale"].default_value = "F1", 185.0
    nt_b.links.new(_tex_vec(nt_b, tex_ref), vor_e.inputs["Vector"])
    lip_hot = _mn(nt_b, "MULTIPLY", _mr(nt_b, dy_b, 0.0, 0.0020, 1.0, 0.0), _mr(nt_b, dy_b, -0.0005, 0.0003, 0.0, 1.0), True)
    emb_hot = _mn(nt_b, "MULTIPLY", _mr(nt_b, vor_e.outputs["Distance"], 0.0, 0.15, 1.0, 0.0), _mn(nt_b, "MULTIPLY", _mr(nt_b, dy_b, 0.0004, 0.016, 1.0, 0.0), _mr(nt_b, dy_b, -0.0003, 0.0006, 0.0, 1.0), True), True)
    base_sh = _mix_c(nt_b, strata, _mix_c(nt_b, n_b, (0.16, 0.18, 0.21, 1.0), (0.36, 0.39, 0.44, 1.0)), (0.09, 0.10, 0.12, 1.0))
    nt_b.links.new(_mix_c(nt_b, soot_m, base_sh, (0.018, 0.020, 0.024, 1.0)), bs_b.inputs["Base Color"])
    nt_b.links.new(_mr(nt_b, soot_m, 0.0, 1.0, 0.34, 0.64), bs_b.inputs["Roughness"])
    _set_bsdf(bs_b, Metallic=1.0, **{"Emission Color": (1.00, 0.28, 0.006, 1.0)})
    nt_b.links.new(_mn(nt_b, "ADD", _mn(nt_b, "MULTIPLY", lip_hot, 1.65), _mn(nt_b, "MULTIPLY", emb_hot, 4.4)), bs_b.inputs["Emission Strength"])
    _wire_clip(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, r_c0, r_c1, C, g, extra_a=_mr(nt_b, dy_b, -0.0004, 0.0014, 0.0, 1.0))
    m_rim, nt_rm, out_rm = _new_mat("Mat_P13_XRay_BoreBevelRim"); bs_rm = nt_rm.nodes.new("ShaderNodeBsdfPrincipled")
    _add_noise_bump(nt_rm, bs_rm, tex_ref, (14.0, 4.0, 90.0), 42.0, 7.0, 0.12, 0.00025)
    _set_bsdf(bs_rm, **{"Base Color": (0.48, 0.51, 0.56, 1.0), "Metallic": 1.0, "Roughness": 0.26, "Anisotropic": 0.0})
    _wire_clip(nt_rm, bs_rm.outputs["BSDF"], out_rm, lens_root, r_c0, r_c1, C, g, extra_a=_mr(nt_rm, _bore_lead_y(nt_rm), -0.0004, 0.0014, 0.0, 1.0))
    bm_b, ny_b, nu_b, r_at = bmesh.new(), 44, 18, (lambda u: min(0.0094, br * (1.06 + 0.90 * (u ** 0.80))))
    rgs_b = [[bm_b.verts.new((0.0033 - 0.0085 * math.cos(ang), SA.lerp(yf, yb, u), zl + r_at(u) * math.sin(ang))) for iu in range(nu_b + 1) for ang in (SA.lerp(-0.5 * math.pi, 0.5 * math.pi, iu / float(nu_b)),)] for iy in range(ny_b + 1) for u in (iy / float(ny_b),)]
    for iy in range(ny_b):
        for iu in range(nu_b): bm_b.faces.new((rgs_b[iy][iu], rgs_b[iy][iu + 1], rgs_b[iy + 1][iu + 1], rgs_b[iy + 1][iu])).material_index = 0
    lip_prof = ((0.0, 0.0), (0.00035, 0.00032), (0.00028, 0.00078), (0.0, 0.00112))
    for sgn in (-1.0, 1.0):
        r_lip = [[bm_b.verts.new((0.0033 + dx, SA.lerp(yf, yb, u), zl + sgn * (r_at(u) + dz + (0.0 if dz == 0.0 else 0.00014 * math.sin(iy * 1.9 + sgn))))) for dx, dz in lip_prof] for iy in range(ny_b + 1) for u in (iy / float(ny_b),)]
        for iy in range(ny_b):
            for k in range(len(lip_prof) - 1): bm_b.faces.new((r_lip[iy][k], r_lip[iy][k + 1], r_lip[iy + 1][k + 1], r_lip[iy + 1][k])).material_index = 1
    bm_b.normal_update()
    for f in bm_b.faces:
        if f.normal.x * cs < 0.0: f.normal_flip()
    bore_o = _finish_mesh("Hero_P13_XRay_BoreTunnel", bm_b, [m_br, m_rim], col, stack_root, smooth=True, recalc=False); SA.keyframe_visibility(bore_o, [vis], total_frames=tf)
    m_sh, nt_s, out_s = _new_mat("Mat_P13_XRay_ShearedAlum"); bs_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    _add_noise_bump(nt_s, bs_s, tex_ref, (10.0, 10.0, 72.0), 34.0, 6.0, 0.05, 0.00018)
    _set_bsdf(bs_s, **{"Base Color": (0.40, 0.43, 0.48, 1.0), "Metallic": 1.0, "Roughness": 0.30, "Anisotropic": 0.0}); _wire_clip(nt_s, bs_s.outputs["BSDF"], out_s, lens_root, r_c0, r_c1, C, g)
    plate_ys = (yf + 0.0042, yf + 0.0198, yf + 0.0242, yf + 0.0418, yf + 0.0462)
    plate_fs = tuple(next((fr for fr in range(vis[0], vis[1] + 1) if float(C.bullet_pos_at(float(fr))[1]) >= py), vis[1]) for py in plate_ys)
    pet_specs, n_seg = ((-1.0, -0.0036), (-1.0, -0.0012), (-1.0, 0.0012), (1.0, -0.0036), (1.0, -0.0012), (1.0, 0.0012)), 6
    def _petal_verts(peel_ws: tuple[float, ...]) -> list[Vector]:
        pts: list[Vector] = []
        for py, pw in zip(plate_ys, peel_ws):
            r_b, st_w = r_at(max(0.0, min(1.0, (py - yf) / max(1e-5, yb - yf)))), max(0.015, pw)
            for sgn, x_off in pet_specs:
                for j in range(n_seg + 1):
                    v, curl = j / float(n_seg), pw * ((j / float(n_seg)) ** 1.25)
                    w, th = (0.00115 * (1.0 - 0.35 * v)) * st_w, (0.00054 * (1.0 - 0.25 * v)) * st_w
                    dy, dz, xx = 0.0052 * curl * math.sin(0.80 * math.pi * v) + (0.0008 * pw + 0.00008) * v, sgn * (r_b + (0.0042 * curl + 0.0007 * pw) * v), x_off + 0.0018 * curl * v
                    for sx, st in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)): pts.append(Vector((xx + sx * w, py + dy, zl + dz + sgn * st * th)))
        return pts
    bm_p, stride = bmesh.new(), (n_seg + 1) * 4
    pvs = [bm_p.verts.new(p) for p in _petal_verts((0.0,) * len(plate_ys))]
    for idx_p in range(len(plate_ys) * len(pet_specs)):
        b0 = idx_p * stride
        for j in range(n_seg):
            r0, r1 = b0 + j * 4, b0 + (j + 1) * 4
            for k in range(4): bm_p.faces.new((pvs[r0 + k], pvs[r0 + (k + 1) % 4], pvs[r1 + (k + 1) % 4], pvs[r1 + k])).smooth = True
        bm_p.faces.new((pvs[b0 + n_seg * 4], pvs[b0 + n_seg * 4 + 1], pvs[b0 + n_seg * 4 + 2], pvs[b0 + n_seg * 4 + 3])).smooth = True
    pet_o = _finish_mesh("Hero_P13_XRay_PlatePetals", bm_p, [m_sh], col, stack_root); pet_o.shape_key_add(name="Basis", from_mix=False)
    for pi, fp in enumerate(plate_fs):
        sk = pet_o.shape_key_add(name=f"Peel_{pi + 1}", from_mix=False)
        for idx, c in enumerate(_petal_verts(tuple(1.0 if j == pi else 0.0 for j in range(len(plate_ys))))): sk.data[idx].co = c
        for fr, val in ((vis[0], 0.0), (max(vis[0], fp), 0.0), (min(vis[1], fp + 12), 1.0), (vis[1], 1.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(pet_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(pet_o, [vis], total_frames=tf)
    m_curl, nt_c, out_c = _new_mat("Mat_P13_XRay_GunmetalCurl"); bs_c = nt_c.nodes.new("ShaderNodeBsdfPrincipled"); _add_noise_bump(nt_c, bs_c, tex_ref, (12.0, 12.0, 84.0), 42.0, 7.0, 0.14, 0.00024)
    _set_bsdf(bs_c, **{"Base Color": (0.28, 0.31, 0.35, 1.0), "Metallic": 1.0, "Roughness": 0.26, "Anisotropic": 0.0}); _wire_clip(nt_c, bs_c.outputs["BSDF"], out_c, lens_root, r_c0, r_c1, C, g)
    def _make_torn_curl(name: str, sgn: float, ln_f: float, arc_p: float, y_dir: float, tw: float, wd_f: float) -> bpy.types.Mesh:
        bm_sh, n_c, ap = bmesh.new(), 12, arc_p * math.pi
        for j in range(n_c + 1):
            u, th = j / float(n_c), ap * (j / float(n_c))
            p = Vector(((0.0009 * u + 0.0003 * math.sin(th + tw)) * ln_f, max(0.0, y_dir) * (0.0020 * u + 0.0009 * math.sin(th)) * ln_f, sgn * (0.0017 * (1.0 - math.cos(th)) + 0.0012 * u) * ln_f))
            t = Vector(((0.0009 + 0.0003 * ap * math.cos(th + tw)) * ln_f, max(0.0, y_dir) * (0.0020 + 0.0009 * ap * math.cos(th)) * ln_f, sgn * (0.0017 * ap * math.sin(th) + 0.0012) * ln_f)).normalized()
            b0 = (Vector((1.0, 0.0, 0.0)) - t * t.x).normalized(); n0 = t.cross(b0).normalized(); at = tw * u
            bv, nv = b0 * math.cos(at) + n0 * math.sin(at), -b0 * math.sin(at) + n0 * math.cos(at)
            wd, tk = 0.00145 * wd_f * max(0.28, 1.0 - 0.52 * u), 0.00058 * (1.0 - 0.18 * u)
            for sx, st in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)): bm_sh.verts.new(p + bv * (sx * wd) + nv * (st * tk))
        bm_sh.verts.ensure_lookup_table()
        for j in range(n_c):
            r0, r1 = j * 4, (j + 1) * 4
            for m in range(4): bm_sh.faces.new((bm_sh.verts[r0 + m], bm_sh.verts[r0 + (m + 1) % 4], bm_sh.verts[r1 + (m + 1) % 4], bm_sh.verts[r1 + m])).smooth = True
        bm_sh.faces.new((bm_sh.verts[0], bm_sh.verts[3], bm_sh.verts[2], bm_sh.verts[1])).smooth = True
        bm_sh.faces.new((bm_sh.verts[n_c * 4], bm_sh.verts[n_c * 4 + 1], bm_sh.verts[n_c * 4 + 2], bm_sh.verts[n_c * 4 + 3])).smooth = True
        bmesh.ops.bevel(bm_sh, geom=list(bm_sh.edges), offset=0.00018, segments=2, affect="EDGES", clamp_overlap=True)
        for f in bm_sh.faces: f.smooth = True
        me = bpy.data.meshes.new(name); me.materials.append(m_curl); bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces)); bm_sh.normal_update(); bm_sh.to_mesh(me); bm_sh.free(); return me
    # 10 smooth solidified beveled forward-curling aluminum exit petals strictly inside chassis (y >= y_front + 5.2mm, ZERO exterior overhang!)
    curl_specs = ((0.0052, 1.0, 0.82, 0.85, 0.65, 0.55, 0.92, 0.0024, 0.10, 0.24, -0.14), (0.0056, -1.0, 0.72, 0.76, 0.58, -0.48, 0.84, 0.0020, -0.12, -0.22, 0.16), (0.0196, 1.0, 0.86, 0.82, 0.82, -0.65, 0.92, 0.0024, -0.10, 0.34, 0.14), (0.0202, -1.0, 1.02, 0.96, 0.72, 0.72, 1.04, 0.0026, 0.14, -0.30, -0.18), (0.0242, 1.0, 0.88, 0.86, 0.68, 0.52, 0.90, 0.0025, 0.08, 0.28, 0.12), (0.0246, -1.0, 0.74, 0.72, 0.56, -0.62, 0.82, 0.0022, -0.14, -0.32, -0.12), (0.0416, 1.0, 1.05, 0.94, 0.88, -0.74, 1.02, 0.0026, 0.14, 0.34, -0.16), (0.0422, -1.0, 0.84, 0.78, 0.70, 0.58, 0.88, 0.0023, -0.12, -0.26, 0.18), (0.0462, 1.0, 0.78, 0.74, 0.62, 0.64, 0.86, 0.0024, -0.12, 0.28, 0.16), (0.0466, -1.0, 0.98, 0.90, 0.68, -0.58, 0.96, 0.0026, 0.12, -0.34, -0.14))
    shavings: list[bpy.types.Object] = []
    for k, (dy_sh, sgn_z, ln_f, arc_p, y_dir, tw, wd_f, x_k, rx0, ry1, rz0) in enumerate(curl_specs):
        y_k = yf + dy_sh; r_k = r_at(max(0.0, min(1.0, (y_k - yf) / max(1e-5, yb - yf))))
        me_k = _make_torn_curl(f"P13_XRay_TornCurl_{k + 1:02d}_Mesh", sgn_z, ln_f, arc_p, y_dir, tw, wd_f)
        o = bpy.data.objects.new(f"Hero_P13_XRay_AlumShaving_{k + 1:02d}", me_k); o.parent, o.visible_shadow = stack_root, False
        o.location = Vector((x_k, y_k, zl + sgn_z * (r_k - 0.00020)))
        fp_k = next((fr for fr in range(vis[0], vis[1] + 1) if float(C.bullet_pos_at(float(fr))[1]) - 0.0032 >= y_k), vis[1])
        col.objects.link(o)
        for fr, (sc, ry) in sorted({vis[0]: (0.0, 0.0), max(vis[0], fp_k): (0.0, 0.0), min(vis[1], fp_k + 8 + (k % 4)): (1.0, ry1), vis[1]: (1.0, ry1)}.items()):
            o.scale, o.rotation_euler = Vector((sc, sc, sc)), Euler((rx0, ry, rz0), "XYZ"); o.keyframe_insert("scale", frame=fr); o.keyframe_insert("rotation_euler", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [vis], total_frames=tf); shavings.append(o)
    return {"bore_tunnel": bore_o, "plate_petals": pet_o, "aluminum_shavings": shavings}

def build_xray_aluminum(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Build Beat 4B circular optical X-ray portal, solid 3-laptop cutaway interior, aluminum shear & facade softbox."""
    g = _cfg(C); tf, vis = g["tf"], g["vis"]
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    stack_root, lens_root = bpy.data.objects.new("Hero_P13_XRayStackRoot", None), bpy.data.objects.new("Hero_P13_XRayLensRoot", None)
    lens_root.empty_display_type, lens_root.empty_display_size = "PLAIN_AXES", 0.025
    for rt in (stack_root, lens_root): rt.hide_render = rt.hide_viewport = True; col.objects.link(rt)
    tex_ref = env_root if env_root is not None else stack_root
    for fr in sorted(set([1, max(1, vis[0] - 1)] + list(range(vis[0], vis[1] + 1)) + [min(tf, vis[1] + 1), tf])):
        lens_root.location = Vector(C.bullet_pos_at(float(fr))); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lens_root, "CONSTANT", frames=[max(1, vis[0] - 1), vis[1]])
    portal, xsec, shear = _build_portal_and_lights(col, lens_root, stack_root, tex_ref, C, g), _build_laptop_cross_section(col, lens_root, stack_root, tex_ref, C, g), _build_shear_and_bore(col, lens_root, stack_root, tex_ref, C, g)
    if (softbox := next((lo for lo in portal["micro_lights"] if lo.name == "L_P13_XRayFacadeSoftbox"), None)) is not None and hasattr(softbox, "light_linking"):
        ll_col = bpy.data.collections.get("LL_P13_XRayFacadeMetal") or bpy.data.collections.new("LL_P13_XRayFacadeMetal")
        for o in (portal["outer_facade"], portal["titanium_bezel"], shear["plate_petals"], *shear["aluminum_shavings"]):
            if o.name not in ll_col.objects: ll_col.objects.link(o)
        softbox.light_linking.receiver_collection = ll_col
    return {"lens_root": lens_root, "stack_root": stack_root, **portal, **xsec, **shear}
