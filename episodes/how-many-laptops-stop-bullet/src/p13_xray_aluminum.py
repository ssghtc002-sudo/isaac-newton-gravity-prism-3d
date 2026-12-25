"""p13_xray_aluminum.py — Beat 4B +X Optical Circular X-Ray Portal, Solid 3-Laptop Cutaway & Aluminum Shear (<= 350L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

def _h01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0

def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value = float(f0), float(f1)
    nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(t0), float(t1)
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

def _wire_fade(nt: Any, surf: Any, out: Any, fac: Any | None) -> None:
    lp, tr_s, mx_s = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    if fac is not None:
        tr_a, mx_a = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(fac, mx_a.inputs["Fac"]); nt.links.new(tr_a.outputs["BSDF"], mx_a.inputs[1]); nt.links.new(surf, mx_a.inputs[2]); surf = mx_a.outputs["Shader"]
    nt.links.new(lp.outputs["Is Shadow Ray"], mx_s.inputs["Fac"]); nt.links.new(surf, mx_s.inputs[1]); nt.links.new(tr_s.outputs["BSDF"], mx_s.inputs[2]); nt.links.new(mx_s.outputs["Shader"], out.inputs["Surface"])

def _finish_mesh(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = False, smooth: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    for f in bm.faces: f.smooth = smooth
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, shadow
    if hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = False
    col.objects.link(o); return o

def _add_box(bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mi: int = 0) -> None:
    if x1 <= x0 + 1e-6 or y1 <= y0 + 1e-6 or z1 <= z0 + 1e-6: return
    vs = [bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
        f = bm.faces.new(tuple(vs[i] for i in q)); f.material_index, f.smooth = mi, False

def _cfg(C: Any) -> dict[str, Any]:
    tf, (f0, f1) = int(getattr(C, "TOTAL_FRAMES", 1440)), tuple(getattr(C, "BEATS", {}).get("4B_XRAY_FLATTEN", (829, 1026)))
    ev = getattr(C, "EV", {})
    ap_frs = tuple(sorted(set([1, max(1, f0 - 1)] + list(range(f0, min(f1, f0 + 8) + 1)) + [(f0 + f1) // 2] + list(range(max(f0, f1 - 8), f1 + 1)) + [min(tf, f1 + 1), tf])))
    return {
        "tf": tf, "vis": (int(f0), int(f1)), "f0": int(f0), "f1": int(f1), "ap_frs": ap_frs,
        "f_ent": int(ev.get("stack_entry", 834)), "f_sh2": int(ev.get("shell2_hit", 930)), "f_xr1": int(ev.get("xray_end", 1024)),
        "z_line": float(getattr(C, "Z_LINE", 1.100)), "z_base": float(getattr(C, "Z_LAPTOP_BASE", 0.960)), "z_top": float(getattr(C, "Z_LAPTOP_TOP", 1.181)),
        "lens_r": float(getattr(C, "XRAY_LENS_RAD", 0.038)), "cam_side": -1.0 if float(getattr(C, "XRAY_CAM_SIDE", 1)) < 0.0 else 1.0,
        "n_lap": int(getattr(C, "N_LAPTOPS_STACK", 3)), "pitch": float(getattr(C, "LAPTOP_PITCH_STACK", 0.022)),
        "y_front": float(getattr(C, "Y_STACK_FRONT", 0.720)), "y_back": float(getattr(C, "Y_STACK_BACK", 0.786)), "bul_r": float(getattr(C, "BULLET_RAD", 0.00451)),
    }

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

def _wire_clip(nt: Any, surf: Any, out: Any, lens_root: Any, r0: float, r1: float, C: Any, g: dict[str, Any], extra_a: Any = None) -> None:
    fac = _mr(nt, _radial_yz(nt, lens_root, C, g), r0, r1, 1.0, 0.0)
    _wire_fade(nt, surf, out, _mn(nt, "MULTIPLY", fac, extra_a, True) if extra_a is not None else fac)

def _anim_ap(o: Any, C: Any, g: dict[str, Any]) -> None:
    for fr in g["ap_frs"]:
        if g["vis"][0] <= fr <= g["vis"][1]: s = _ap_scale(C, float(fr), g); o.scale = Vector((1.0, s, s)); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [g["vis"]], total_frames=g["tf"])


def _build_portal_and_lights(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """72-seg dark titanium bezel, TIR-proof Fresnel glass, brushed Al outer facade & Beat-4B micro-lights."""
    cs, lr, tf, vis, ns_r, x_fac, x_bez, x_gl = g["cam_side"], g["lens_r"], g["tf"], g["vis"], 72, g["cam_side"] * 0.028, g["cam_side"] * 0.029, g["cam_side"] * 0.030

    m_bz, nt_bz, out_bz = _new_mat("Mat_P13_XRay_TitaniumBezel")
    bs_bz, ns_bz, bmp_bz = nt_bz.nodes.new("ShaderNodeBsdfPrincipled"), nt_bz.nodes.new("ShaderNodeTexNoise"), nt_bz.nodes.new("ShaderNodeBump")
    ns_bz.inputs["Scale"].default_value, ns_bz.inputs["Detail"].default_value, bmp_bz.inputs["Strength"].default_value, bmp_bz.inputs["Distance"].default_value = 180.0, 6.0, 0.08, 0.00025
    nt_bz.links.new(_tex_vec(nt_bz, tex_ref, (12.0, 12.0, 48.0)), ns_bz.inputs["Vector"]); nt_bz.links.new(ns_bz.outputs["Fac"], bmp_bz.inputs["Height"]); nt_bz.links.new(bmp_bz.outputs["Normal"], bs_bz.inputs["Normal"])
    _set_bsdf(bs_bz, **{"Base Color": (0.095, 0.105, 0.120, 1.0), "Metallic": 0.96, "Roughness": 0.19, "Anisotropic": 0.58}); _wire_fade(nt_bz, bs_bz.outputs["BSDF"], out_bz, _xw_node(nt_bz, C, g))

    m_rm, nt_r, out_r = _new_mat("Mat_P13_XRay_OpticRim")
    em_r, lw_r, xw_r = nt_r.nodes.new("ShaderNodeEmission"), nt_r.nodes.new("ShaderNodeLayerWeight"), _xw_node(nt_r, C, g)
    lw_r.inputs["Blend"].default_value = 0.42; core_r = _mn(nt_r, "SUBTRACT", 1.0, lw_r.outputs["Facing"], True)
    nt_r.links.new(_mix_c(nt_r, core_r, (0.18, 0.62, 0.95, 1.0), (0.80, 0.94, 1.00, 1.0)), em_r.inputs["Color"])
    nt_r.links.new(_mn(nt_r, "MULTIPLY", _mr(nt_r, core_r, 0.0, 1.0, 1.1, 2.8), xw_r), em_r.inputs["Strength"]); _wire_fade(nt_r, em_r.outputs["Emission"], out_r, xw_r)

    def _torus(name: str, mat: Any, prof: tuple[tuple[float, float], ...]) -> bpy.types.Object:
        bm = bmesh.new(); rgs = [[bm.verts.new((x_bez + cs * dx, (lr + dr) * math.cos(a), (lr + dr) * math.sin(a))) for dr, dx in prof] for i in range(ns_r) for a in (2.0 * math.pi * i / ns_r,)]
        for i in range(ns_r):
            for k in range(len(prof)): bm.faces.new((rgs[i][k], rgs[(i + 1) % ns_r][k], rgs[(i + 1) % ns_r][(k + 1) % len(prof)], rgs[i][(k + 1) % len(prof)])).smooth = True
        o = _finish_mesh(name, bm, [mat], col, lens_root); _anim_ap(o, C, g); return o

    bz_o = _torus("Hero_P13_XRay_TitaniumBezel", m_bz, ((0.0008, 0.0018), (0.0018, 0.0032), (0.0040, 0.0032), (0.0046, 0.0014), (0.0046, -0.0040), (0.0008, -0.0040)))
    rm_o = _torus("Hero_P13_XRay_OpticRim", m_rm, ((-0.0007, 0.0006), (-0.0002, 0.0016), (0.0008, 0.0016), (0.0012, 0.0004), (0.0012, -0.0010), (-0.0007, -0.0010)))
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

    m_fa, nt_f, out_f = _new_mat("Mat_P13_XRay_OuterFacade")
    bs_f, ns_f, bmp_f, sep_f = (nt_f.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexNoise", "ShaderNodeBump", "ShaderNodeSeparateXYZ"))
    nt_f.links.new(_tex_vec(nt_f, tex_ref), sep_f.inputs["Vector"]); nt_f.links.new(_tex_vec(nt_f, tex_ref, (4.0, 6.0, 95.0)), ns_f.inputs["Vector"])
    ns_f.inputs["Scale"].default_value, ns_f.inputs["Detail"].default_value, bmp_f.inputs["Strength"].default_value, bmp_f.inputs["Distance"].default_value = 42.0, 8.0, 0.06, 0.00020
    nt_f.links.new(ns_f.outputs["Fac"], bmp_f.inputs["Height"]); nt_f.links.new(bmp_f.outputs["Normal"], bs_f.inputs["Normal"])
    seam_pp = _mn(nt_f, "PINGPONG", _mn(nt_f, "SUBTRACT", sep_f.outputs["Y"], g["y_front"]), 0.5 * g["pitch"])
    nt_f.links.new(_mix_c(nt_f, _mr(nt_f, seam_pp, 0.0, 0.0022, 0.72, 0.0), _mix_c(nt_f, ns_f.outputs["Fac"], (0.44, 0.47, 0.51, 1.0), (0.58, 0.61, 0.66, 1.0)), (0.08, 0.09, 0.10, 1.0)), bs_f.inputs["Base Color"])
    _set_bsdf(bs_f, Metallic=0.93, Roughness=0.23, Anisotropic=0.62); _wire_fade(nt_f, bs_f.outputs["BSDF"], out_f, _mr(nt_f, _radial_yz(nt_f, lens_root, C, g), lr - 0.0004, lr + 0.0012, 0.0, 1.0))
    bm_f = bmesh.new(); qv = (bm_f.verts.new((x_fac, g["y_front"], g["z_base"])), bm_f.verts.new((x_fac, g["y_back"], g["z_base"])), bm_f.verts.new((x_fac, g["y_back"], g["z_top"])), bm_f.verts.new((x_fac, g["y_front"], g["z_top"])))
    bm_f.faces.new(tuple(reversed(qv)) if cs < 0 else qv).smooth = False; fac_o = _finish_mesh("Hero_P13_XRay_OuterFacade", bm_f, [m_fa], col, stack_root, smooth=False); SA.keyframe_visibility(fac_o, [vis], total_frames=tf)

    lights: list[bpy.types.Object] = []
    for lname, lloc, lcol, lpow, lsz, lspr in (("L_P13_XRayMicroKey", (cs * 0.18, -0.14, 0.20), (0.96, 0.98, 1.00), 2.40, 0.075, 82.0), ("L_P13_XRayMicroRim", (cs * 0.16, 0.16, -0.18), (1.00, 0.84, 0.64), 1.10, 0.085, 92.0)):
        ld = bpy.data.lights.new(lname, type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", lsz, lcol, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(lspr)
        lo = bpy.data.objects.new(lname, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_transmission, lo.visible_glossy, lo.visible_diffuse = lens_root, Vector(lloc), False, False, True, True
        lo.rotation_euler = (-Vector(lloc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr in g["ap_frs"]: ld.energy = lpow * _xw(C, float(fr), g); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lo, [vis], total_frames=tf); lights.append(lo)
    return {"titanium_bezel": bz_o, "optic_rim": rm_o, "optical_glass": gl_o, "outer_facade": fac_o, "micro_lights": lights}


def _build_laptop_cross_section(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Solid 3-laptop cutaway: 2.2mm Al plates, emerald PCB + gold traces & ICs, copper heatpipes, quilted Li-Po."""
    lr, tf, vis, zl, zb, zt, r_c0, r_c1 = g["lens_r"], g["tf"], g["vis"], g["z_line"], g["z_base"], g["z_top"], g["lens_r"] - 0.0005, g["lens_r"] + 0.0012

    def _pbr_clip(name: str, base_c: tuple[float, ...], metal: float, rough: float, aniso: float = 0.0, coat: float = 0.0, b_sc: tuple[float, float, float] = (8.0, 8.0, 64.0), b_str: float = 0.06) -> bpy.types.Material:
        m, nt, out = _new_mat(name); bs, ns, bmp = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 48.0, 6.0, b_str, 0.00022
        nt.links.new(_tex_vec(nt, tex_ref, b_sc), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"])
        _set_bsdf(bs, **{"Base Color": base_c, "Metallic": metal, "Roughness": rough, "Anisotropic": aniso, "Coat Weight": coat}); _wire_clip(nt, bs.outputs["BSDF"], out, lens_root, r_c0, r_c1, C, g); return m

    m_al = _pbr_clip("Mat_P13_XRay_AlumPlate", (0.64, 0.67, 0.72, 1.0), 0.95, 0.19, 0.65, 0.0, (4.0, 8.0, 96.0), 0.07)
    m_cu = _pbr_clip("Mat_P13_XRay_CopperPipe", (0.92, 0.43, 0.22, 1.0), 0.98, 0.13, 0.58, 0.0, (6.0, 6.0, 48.0), 0.04)
    m_ic = _pbr_clip("Mat_P13_XRay_SiliconIC", (0.045, 0.050, 0.058, 1.0), 0.18, 0.42, 0.0, 0.12, (24.0, 24.0, 24.0), 0.05)
    m_bk = _pbr_clip("Mat_P13_XRay_ChassisBack", (0.14, 0.16, 0.19, 1.0), 0.58, 0.44, 0.25, 0.0, (12.0, 12.0, 12.0), 0.08)

    m_pcb, nt_p, out_p = _new_mat("Mat_P13_XRay_EmeraldPCB")
    bs_p, wv_z, wv_y, tv_p = nt_p.nodes.new("ShaderNodeBsdfPrincipled"), nt_p.nodes.new("ShaderNodeTexWave"), nt_p.nodes.new("ShaderNodeTexWave"), _tex_vec(nt_p, tex_ref)
    for wv, bd, sc in ((wv_z, "Z", 220.0), (wv_y, "Y", 160.0)):
        wv.wave_type, wv.bands_direction, wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = "BANDS", bd, sc, 0.6; nt_p.links.new(tv_p, wv.inputs["Vector"])
    trace = _mr(nt_p, _mn(nt_p, "MAXIMUM", wv_z.outputs["Fac"], wv_y.outputs["Fac"], True), 0.80, 0.93, 0.0, 1.0)
    nt_p.links.new(_mix_c(nt_p, trace, (0.015, 0.175, 0.055, 1.0), (0.90, 0.70, 0.18, 1.0)), bs_p.inputs["Base Color"])
    nt_p.links.new(_mr(nt_p, trace, 0.0, 1.0, 0.06, 0.95, False), bs_p.inputs["Metallic"]); nt_p.links.new(_mr(nt_p, trace, 0.0, 1.0, 0.36, 0.18, False), bs_p.inputs["Roughness"])
    _set_bsdf(bs_p, **{"Coat Weight": 0.26, "Coat Roughness": 0.14}); _wire_clip(nt_p, bs_p.outputs["BSDF"], out_p, lens_root, r_c0, r_c1, C, g)

    m_bat, nt_b, out_b = _new_mat("Mat_P13_XRay_LiPoFoil")
    bs_b, sep_b, ns_b, bmp_b = (nt_b.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump"))
    nt_b.links.new(_tex_vec(nt_b, tex_ref), sep_b.inputs["Vector"]); nt_b.links.new(_tex_vec(nt_b, tex_ref, (14.0, 14.0, 14.0)), ns_b.inputs["Vector"])
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, bmp_b.inputs["Strength"].default_value, bmp_b.inputs["Distance"].default_value = 34.0, 5.0, 0.09, 0.00035
    nt_b.links.new(ns_b.outputs["Fac"], bmp_b.inputs["Height"]); nt_b.links.new(bmp_b.outputs["Normal"], bs_b.inputs["Normal"])
    nt_b.links.new(_mix_c(nt_b, _mr(nt_b, _mn(nt_b, "PINGPONG", sep_b.outputs["Z"], 0.0085), 0.0, 0.0011, 0.85, 0.0), (0.74, 0.77, 0.82, 1.0), (0.72, 0.34, 0.02, 1.0)), bs_b.inputs["Base Color"])
    _set_bsdf(bs_b, Metallic=0.88, Roughness=0.24, **{"Coat Weight": 0.18}); _wire_clip(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, r_c0, r_c1, C, g)

    bm, x_bk, x_mid, x_fg, dz_ch = bmesh.new(), -0.0182, -0.0086, 0.0032, 0.0098
    _add_box(bm, x_bk, -0.0148, g["y_front"], g["y_back"], zb, zt, mi=0)
    for i in range(g["n_lap"]):
        yc = float(C.laptop_stack_y(i))
        for y0, y1 in ((yc - 0.0090, yc - 0.0068), (yc + 0.0068, yc + 0.0090)):  # 2.2mm CNC Al plates
            _add_box(bm, -0.0148, x_mid, y0, y1, zb, zt, mi=1); _add_box(bm, x_mid, x_fg, y0, y1, zl + dz_ch, zt, mi=1); _add_box(bm, x_mid, x_fg, y0, y1, zb, zl - dz_ch, mi=1)
        _add_box(bm, -0.0148, x_mid, yc - 0.0064, yc - 0.0046, zb, zt, mi=2)  # Emerald PCB + ICs
        _add_box(bm, x_mid, x_fg - 0.0012, yc - 0.0064, yc - 0.0046, zl + dz_ch, zt, mi=2); _add_box(bm, x_mid, x_fg - 0.0012, yc - 0.0064, yc - 0.0046, zb, zl - dz_ch, mi=2)
        for ic_dz in (-0.036, -0.025, -0.015, -0.004, 0.005, 0.016, 0.027, 0.038):
            _add_box(bm, -0.0146, x_fg - 0.0016 if abs(ic_dz) > dz_ch else x_mid + 0.0005, yc - 0.0046, yc - 0.0030, zl + ic_dz - 0.0038, zl + ic_dz + 0.0038, mi=3)
        _add_box(bm, -0.0148, x_mid + 0.0004, yc - 0.0026, yc + 0.0004, zb + 0.010, zt - 0.010, mi=4)  # Copper heatpipes
        for z_lo, z_hi in ((zl + dz_ch + 0.002, zl + 0.034), (zl - 0.034, zl - dz_ch - 0.002)): _add_box(bm, x_mid, x_fg - 0.0006, yc - 0.0024, yc + 0.0002, z_lo, z_hi, mi=4)
        for ci in range(8):  # Quilted silver-foil Li-Po battery cells
            cz0, cz1 = zl - 0.048 + ci * 0.0124, zl - 0.037 + ci * 0.0124; _add_box(bm, -0.0148, x_mid, yc + 0.0008, yc + 0.0062, cz0, cz1, mi=5)
            if cz0 > zl + dz_ch or cz1 < zl - dz_ch: _add_box(bm, x_mid, x_fg - 0.0010, yc + 0.0008, yc + 0.0062, cz0, cz1, mi=5)
        if i < g["n_lap"] - 1:
            _add_box(bm, -0.0148, x_mid - 0.0008, yc + 0.0090, yc + 0.0130, zb, zt, mi=0)
            _add_box(bm, x_mid - 0.0008, x_fg - 0.0018, yc + 0.0090, yc + 0.0130, zl + dz_ch, zt, mi=0); _add_box(bm, x_mid - 0.0008, x_fg - 0.0018, yc + 0.0090, yc + 0.0130, zb, zl - dz_ch, mi=0)

    xsec_o = _finish_mesh("Hero_P13_XRay_LaptopCrossSection", bm, [m_bk, m_al, m_pcb, m_ic, m_cu, m_bat], col, stack_root, smooth=False)
    SA.keyframe_visibility(xsec_o, [vis], total_frames=tf); return {"cross_section": xsec_o}


def _build_shear_and_bore(col: Any, lens_root: Any, stack_root: Any, tex_ref: Any, C: Any, g: dict[str, Any]) -> dict[str, Any]:
    """Dynamic dark sheared bore tunnel, 5-plate peeling aluminum petals & 18 active bullet-rim curled shavings."""
    lr, tf, vis, zl, yf, yb, br, r_c0, r_c1 = g["lens_r"], g["tf"], g["vis"], g["z_line"], g["y_front"], g["y_back"], g["bul_r"], g["lens_r"] - 0.0010, g["lens_r"] + 0.0008

    m_br, nt_b, out_b = _new_mat("Mat_P13_XRay_ShearedBore")
    bs_b, sep_b, ns_b, bmp_b = (nt_b.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeBump"))
    nt_b.links.new(_tex_vec(nt_b, tex_ref), sep_b.inputs["Vector"]); nt_b.links.new(_tex_vec(nt_b, tex_ref, (8.0, 28.0, 28.0)), ns_b.inputs["Vector"])
    ns_b.inputs["Scale"].default_value, ns_b.inputs["Detail"].default_value, bmp_b.inputs["Strength"].default_value, bmp_b.inputs["Distance"].default_value = 60.0, 8.0, 0.35, 0.0005
    nt_b.links.new(ns_b.outputs["Fac"], bmp_b.inputs["Height"]); nt_b.links.new(bmp_b.outputs["Normal"], bs_b.inputs["Normal"])
    by_val = nt_b.nodes.new("ShaderNodeValue")
    b_frs = sorted(set(list(range(vis[0], vis[1] + 1, 2)) + [vis[0], g["f_ent"], g["f_sh2"], g["f_xr1"], vis[1]]))
    _kf_sock(by_val.outputs[0], [(fr, float(C.bullet_pos_at(float(fr))[1])) for fr in b_frs], nt_b)
    dy_lead = _mn(nt_b, "SUBTRACT", by_val.outputs[0], sep_b.outputs["Y"])
    lip_hot = _mn(nt_b, "MULTIPLY", _mr(nt_b, dy_lead, 0.0, 0.0025, 1.0, 0.0), _mr(nt_b, dy_lead, -0.0012, 0.0004, 0.0, 1.0), True)
    nt_b.links.new(_mix_c(nt_b, ns_b.outputs["Fac"], (0.045, 0.048, 0.055, 1.0), (0.16, 0.17, 0.19, 1.0)), bs_b.inputs["Base Color"])
    _set_bsdf(bs_b, Metallic=0.72, Roughness=0.46, **{"Emission Color": (1.00, 0.46, 0.06, 1.0)}); nt_b.links.new(_mn(nt_b, "MULTIPLY", lip_hot, 4.5), bs_b.inputs["Emission Strength"])
    _wire_clip(nt_b, bs_b.outputs["BSDF"], out_b, lens_root, r_c0, r_c1, C, g, extra_a=_mr(nt_b, dy_lead, -0.0005, 0.0018, 0.0, 1.0))

    bm_b, ny_b, nu_b = bmesh.new(), 36, 14
    rgs_b = [[bm_b.verts.new((-0.0083 - 0.0046 * math.cos(ang), SA.lerp(yf, yb, u), zl + (br * (1.0 + 0.90 * (u ** 0.82)) + 0.0011) * math.sin(ang))) for iu in range(nu_b + 1) for ang in (SA.lerp(-0.5 * math.pi, 0.5 * math.pi, iu / float(nu_b)),)] for iy in range(ny_b + 1) for u in (iy / float(ny_b),)]
    for iy in range(ny_b):
        for iu in range(nu_b): bm_b.faces.new((rgs_b[iy][iu], rgs_b[iy + 1][iu], rgs_b[iy + 1][iu + 1], rgs_b[iy][iu + 1])).smooth = True
    bore_o = _finish_mesh("Hero_P13_XRay_BoreTunnel", bm_b, [m_br], col, stack_root); SA.keyframe_visibility(bore_o, [vis], total_frames=tf)

    m_sh, nt_s, out_s = _new_mat("Mat_P13_XRay_ShearedAlum"); bs_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    _set_bsdf(bs_s, **{"Base Color": (0.91, 0.93, 0.96, 1.0), "Metallic": 0.99, "Roughness": 0.10, "Anisotropic": 0.52}); _wire_clip(nt_s, bs_s.outputs["BSDF"], out_s, lens_root, r_c0, r_c1, C, g)

    plate_ys, plate_fs, n_pet, n_seg = (yf + 0.0020, yf + 0.0200, yf + 0.0240, yf + 0.0420, yf + 0.0460), (g["f_ent"], 874, 888, g["f_sh2"] + 16, 974), 8, 6

    def _petal_verts(peel_ws: tuple[float, ...]) -> list[Vector]:
        pts: list[Vector] = []
        for pi, (py, pw) in enumerate(zip(plate_ys, peel_ws)):
            r_b = br * (1.0 + 0.18 * pi) + 0.0008
            for k in range(n_pet):
                ang = SA.lerp(-0.46 * math.pi, 0.46 * math.pi, (k + 0.5) / float(n_pet))
                for j in range(n_seg + 1):
                    v, curl = j / float(n_seg), pw * ((j / float(n_seg)) ** 1.45)
                    rr, dy, xx = r_b + (0.0012 + 0.0072 * curl) * v, 0.0068 * curl * math.sin(0.85 * math.pi * v) + 0.0014 * pw, -0.0072 + 0.0085 * math.cos(ang) * (0.25 + 0.75 * curl)
                    for sgn in (-1.0, 1.0): pts.append(Vector((xx, py + dy, zl + rr * math.sin(ang + sgn * 0.11 * (1.0 - 0.55 * v)))))
        return pts

    bm_p, stride = bmesh.new(), (n_seg + 1) * 2
    pvs = [bm_p.verts.new(p) for p in _petal_verts((0.0,) * len(plate_ys))]
    for idx_p in range(len(plate_ys) * n_pet):
        for j in range(n_seg):
            r0, r1 = idx_p * stride + j * 2, idx_p * stride + (j + 1) * 2; bm_p.faces.new((pvs[r0], pvs[r0 + 1], pvs[r1 + 1], pvs[r1])).smooth = True
    pet_o = _finish_mesh("Hero_P13_XRay_PlatePetals", bm_p, [m_sh], col, stack_root); pet_o.shape_key_add(name="Basis", from_mix=False)
    for pi, fp in enumerate(plate_fs):
        sk = pet_o.shape_key_add(name=f"Peel_{pi + 1}", from_mix=False)
        for idx, c in enumerate(_petal_verts(tuple(1.0 if j == pi else 0.0 for j in range(len(plate_ys))))): sk.data[idx].co = c
        for fr, val in ((vis[0], 0.0), (max(vis[0], fp - 1), 0.0), (min(vis[1], fp + 14), 1.0), (vis[1], 1.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(pet_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(pet_o, [vis], total_frames=tf)

    bm_sh, n_c = bmesh.new(), 10
    for j in range(n_c + 1):
        u, th = j / float(n_c), 1.9 * math.pi * (j / float(n_c)); rr, wd = 0.0014 * (0.25 + 0.75 * u), 0.00055 * (1.0 - 0.55 * u)
        bm_sh.verts.new((rr * math.cos(th), -0.0065 * u, rr * math.sin(th) - wd)); bm_sh.verts.new((rr * math.cos(th), -0.0065 * u, rr * math.sin(th) + wd))
    bm_sh.verts.ensure_lookup_table()
    for j in range(n_c): bm_sh.faces.new((bm_sh.verts[j * 2], bm_sh.verts[j * 2 + 1], bm_sh.verts[(j + 1) * 2 + 1], bm_sh.verts[(j + 1) * 2])).smooth = True
    me_sh = bpy.data.meshes.new("P13_XRay_ShavingCurl_Mesh"); me_sh.materials.append(m_sh); bmesh.ops.recalc_face_normals(bm_sh, faces=list(bm_sh.faces)); bm_sh.normal_update(); bm_sh.to_mesh(me_sh); bm_sh.free()

    shavings, s_frs = [], list(range(vis[0], vis[1] + 1, 3))
    for k in range(18):
        o = bpy.data.objects.new(f"Hero_P13_XRay_AlumShaving_{k + 1:02d}", me_sh); o.parent, o.visible_shadow = lens_root, False; col.objects.link(o)
        dur, sgn_z, off, spd = 16.0 + 12.0 * _h01(k, 1), (1.0 if k % 2 == 0 else -1.0), _h01(k, 2), 0.018 + 0.014 * _h01(k, 3)
        for fr in s_frs:
            ff = float(fr); act = SA.smoothstep(float(g["f_ent"] - 1), float(g["f_ent"] + 4), ff) * _xw(C, ff, g)
            surge = 1.0 + 0.45 * math.exp(-((ff - float(g["f_ent"] + 6)) / 12.0) ** 2) + 0.50 * math.exp(-((ff - float(g["f_sh2"] + 4)) / 14.0) ** 2)
            rad_sc, u = (float(C.bullet_flatten_scale_at(ff)[0]) if hasattr(C, "bullet_flatten_scale_at") else 1.0), ((ff - vis[0] + off * dur) % dur) / dur
            sc = max(0.0, math.sin(math.pi * u)) * act * surge * (0.75 + 0.45 * _h01(k, 4))
            o.location, o.rotation_euler, o.scale = Vector((-0.002 + 0.008 * _h01(k, 5) * u, 0.002 - spd * u, sgn_z * (br * rad_sc + 0.0012 + 0.011 * u))), Euler((1.4 * u + k, 2.2 * sgn_z * u, -0.6 * sgn_z), "XYZ"), Vector((sc, sc * (1.0 + 0.4 * u), sc))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "LINEAR"); SA.keyframe_visibility(o, [vis], total_frames=tf); shavings.append(o)
    return {"bore_tunnel": bore_o, "plate_petals": pet_o, "aluminum_shavings": shavings}


def build_xray_aluminum(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    """Build Beat 4B circular optical X-ray portal, solid 3-laptop cutaway interior, aluminum shear & micro-fill lights."""
    g = _cfg(C); tf, vis = g["tf"], g["vis"]
    if scene is not None and hasattr(scene, "cycles"): scene.cycles.transparent_max_bounces = max(int(getattr(scene.cycles, "transparent_max_bounces", 8)), 28)
    stack_root, lens_root = bpy.data.objects.new("Hero_P13_XRayStackRoot", None), bpy.data.objects.new("Hero_P13_XRayLensRoot", None)
    lens_root.empty_display_type, lens_root.empty_display_size = "PLAIN_AXES", 0.025
    for rt in (stack_root, lens_root): rt.hide_render = rt.hide_viewport = True; col.objects.link(rt)
    tex_ref = env_root if env_root is not None else stack_root
    for fr in sorted(set([1, max(1, vis[0] - 1)] + list(range(vis[0], vis[1] + 1)) + [min(tf, vis[1] + 1), tf])):
        lens_root.location = Vector(C.bullet_pos_at(float(fr))); lens_root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(lens_root, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(lens_root, "CONSTANT", frames=[max(1, vis[0] - 1), vis[1]])
    return {
        "lens_root": lens_root, "stack_root": stack_root,
        **_build_portal_and_lights(col, lens_root, stack_root, tex_ref, C, g),
        **_build_laptop_cross_section(col, lens_root, stack_root, tex_ref, C, g),
        **_build_shear_and_bore(col, lens_root, stack_root, tex_ref, C, g),
    }
