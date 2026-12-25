"""p13_gun_and_vfx.py — S3-13 ZEV/TTI Glock 9mm, Deforming 9mm FMJ, Muzzle/Mach & Li-Po Runaway VFX (<= 350 lines)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, studio_animation as SA  # noqa: E402

_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
_MUZ_SPARKS = ((0.009, 0.008, 0.014, 0.010, 0.10, 0.30, 0.20), (0.010, -0.009, 0.018, 0.013, -0.12, 0.34, 0.24),
               (0.009, 0.011, 0.016, -0.008, 0.14, 0.28, -0.16), (0.010, -0.008, 0.020, -0.011, -0.11, 0.32, -0.18),
               (0.009, 0.012, 0.019, 0.012, 0.15, 0.31, 0.18), (0.009, -0.006, 0.021, 0.007, -0.08, 0.34, 0.14))

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _set_blur(obj: Any, on: bool) -> None:
    if obj is not None and hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = bool(on)
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    if dtype == "RGBA": nd.blend_type = blend
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    idxs, oi = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[oi]
def _noise(nt: Any, vec: Any, sc: float, det: float = 5.5, rough: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, det, rough
    nt.links.new(vec, nd.inputs["Vector"]); return nd
def _warped_noise(nt: Any, vec: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.5) -> Any:
    nw = _noise(nt, vec, w_sc, 3.5, 0.55); sc, add = nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1])
    return _noise(nt, add.outputs["Vector"], m_sc, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1]); return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _out_bypass(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf:
        geo, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size = "PLAIN_AXES", 0.015
    o.parent, o.location, o.hide_render, o.hide_viewport = parent, Vector(loc), True, True; col.objects.link(o); return o
def _pt_light(name: str, col: Any, parent: Any, loc: tuple[float, float, float], rgb: tuple[float, float, float], soft: float, keys: list[tuple[int, float]], wins: list[tuple[int, int]], tf: int, interp: str = "BEZIER") -> bpy.types.Object:
    ld = bpy.data.lights.new(f"{name}_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = rgb, soft, 0.0
    lo = bpy.data.objects.new(name, ld); lo.parent, lo.location, lo.visible_glossy = parent, Vector(loc), False; col.objects.link(lo)
    for fr, en in sorted(dict(keys).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None); SA.keyframe_visibility(lo, wins, total_frames=tf); return lo
def _finish_fx(name: str, bm: Any, mats: Any, col: Any, parent: Any, blur: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)): me.materials.append(m)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); o.parent, o.visible_shadow = parent, False
    for a in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        if hasattr(o, a): setattr(o, a, False)
    _set_blur(o, blur); col.objects.link(o); return o
def _loft_uv(bm: Any, rings: list[list[Any]], uv_l: Any) -> None:
    nu, nv = len(rings) - 1, len(rings[0])
    for i in range(nu):
        u0, u1 = i / float(max(1, nu)), (i + 1) / float(max(1, nu))
        for j in range(nv):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth = True
            for lp, uv in zip(f.loops, ((u0, j / float(nv)), (u1, j / float(nv)), (u1, (j + 1) / float(nv)), (u0, (j + 1) / float(nv)))): lp[uv_l].uv = uv
def _simple_metal(mat: Any, ref_obj: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref_obj is not None: tc.object = ref_obj
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001
    nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float) -> bpy.types.Object:
    """Satin black DLC steel on Glock slide + grounded CNC ballistic vise & steel pedestal to Z=0.0."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_metal(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s, rz in (((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0),
                     ((0.0, 0.0, z_mag - 0.048), (0.028, 0.038, 0.058), 0.0), *(((0.125 * math.cos(math.radians(d)), 0.125 * math.sin(math.radians(d)), 0.022), (0.20, 0.026, 0.020), math.radians(d)) for d in (30.0, 150.0, 270.0))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    for p0, p1, r0, r1, sg, mi in (((-0.024, 0.0, z_mag - 0.010), (0.032, 0.0, z_mag - 0.010), 0.0045, 0.0045, 20, 1), ((0.0, 0.0, z_mag - 0.145), (0.0, 0.0, z_mag - 0.074), 0.017, 0.017, 28, 1),
                                   ((0.0, 0.0, 0.042), (0.0, 0.0, z_mag - 0.140), 0.024, 0.022, 32, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.045), 0.062, 0.046, 36, 0)):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in bm.faces:
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Prop_P13_BallisticRest"); obj = bpy.data.objects.new("Prop_P13_BallisticRest", me)
    me.materials.append(_simple_metal(bpy.data.materials.new("Mat_P13_RestBlk"), obj, (0.018, 0.020, 0.024, 1.0), 0.85, 0.30, 380.0))
    me.materials.append(_simple_metal(bpy.data.materials.new("Mat_P13_RestSS"), obj, (0.56, 0.59, 0.63, 1.0), 0.96, 0.20, 260.0))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _upgrade_bullet_9mm_y(bullet: Any, C: Any) -> None:
    """High-res 48-seg 9x19mm FMJ copper jacket + exposed rear lead base core along local +Y (nose=0, base=-L)."""
    m_cu = bpy.data.materials.new("Mat_P13_BulletCopper"); m_cu.use_nodes = True; nt = m_cu.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), clamp=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"])
    nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008
    nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_metal(bpy.data.materials.new("Mat_P13_BulletLeadCore"), bullet, (0.028, 0.030, 0.036, 1.0), 0.24, 0.78, 220.0, 0.18, 0.10)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.968 * L, 0.18 * R, 1), (-0.974 * L, 0.44 * R, 1), (-0.980 * L, 0.68 * R, 1), (-0.994 * L, 0.71 * R, 0), (-1.000 * L, 0.84 * R, 0), (-0.992 * L, 0.94 * R, 0),
            (-0.960 * L, 0.995 * R, 0), (-0.820 * L, 1.000 * R, 0), (-0.675 * L, 1.000 * R, 0), (-0.665 * L, 0.982 * R, 0), (-0.652 * L, 1.000 * R, 0), (-0.365 * L, 1.000 * R, 0), (-0.348 * L, 0.990 * R, 0),
            *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new()
    rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),)
              for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.966 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = True, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = True, prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
    me = bpy.data.meshes.new("Mesh_Hero_P13_Bullet9mmFMJ"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback strictly from C.gun_slide_recoil(f) on Shot 1/2 + spinning brass at brass_casing_1/2."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"])
    sl_r, br_r = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler())
    tr_y = float(trigger.rotation_euler.y) if trigger else math.radians(10.0)
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | {f for f0 in (f_s1, f_s2) for f in range(max(1, f0 - 2), min(tf, f0 + 28) + 1)}):
        sl, pd, kx, td = _recoil(float(fr))
        _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(f0 - 2, f0, fr) * (1.0 - SA.smoothstep(f0 + 6, f0 + 16, fr)) for f0 in (f_s1, f_s2))), 0.0), "XYZ"))
    objs = [o for o in (gun_root, slide, barrel, trigger) if o is not None]
    SA.set_fcurve_interp(objs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(objs, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 2)])
    if casing is not None:
        casing.parent = None; casing.matrix_parent_inverse.identity(); casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
        ej = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008))
        wins = [(f_s1 + 3, min(tf, int(C.EV["brass_casing_1"]) + 12)), (f_s2 + 3, min(tf, max(int(C.EV["brass_casing_2"]) + 5, int(C.EV["bullet_cam_2"]) + 1)))]
        for si, (fa, fb) in enumerate(wins):
            vel = Vector((0.38, -0.14, 0.92)) if si == 0 else Vector((0.42, -0.15, 0.95))
            for off in range(0, fb - fa + 1):
                t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t
                _kf(casing, fa + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
        SA.set_fcurve_interp(casing, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(casing, "CONSTANT", frames=[wins[0][1], max(1, wins[1][0] - 1)]); SA.keyframe_visibility(casing, wins, total_frames=tf)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr))
        p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL
        return (float(p.x), float(p.y), float(p.z))
    return _crown

def _animate_bullet_and_rim(bullet: Any, col: Any, C: Any, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Animate 9mm FMJ via bullet_pos_at/visible_at/flatten_scale_at + non-spinning tracker & grazing rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "XYZ", True; _set_blur(bullet, True)
    f_s1, f_rw0, f_rw1, f_s2, f_stp = (int(C.EV[k]) for k in ("shot1_fire", "rewind_start", "rewind_end", "shot2_fire", "bullet_stop"))
    spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.12)
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    kfs = SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=2, dense_windows=[(1, f_s1 + 20), (f_rw0 - 2, f_rw1 + 4), (f_s2 - 2, f_stp + 8)])
    trk = _empty("VFX_P13_BulletTrackRoot", C.bullet_pos_at(1.0), col)
    for fr in kfs:
        pos = Vector(C.bullet_pos_at(float(fr))); _kf(bullet, fr, location=pos, rotation_euler=Euler((0.0, smap[fr], 0.0), "XYZ"), scale=Vector(C.bullet_flatten_scale_at(float(fr)))); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=[max(1, f_s1 - 1), f_rw1, max(1, f_s2 - 1)])
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    ra, rb, rims = int(C.EV["bullet_cam_2"]) - 4, int(C.BEATS["5_SHELL3_DENT_TRAP"][1]), []
    for nm, loc, rgb, en in (("Light_P13_BulletWarmRim", (0.14, -0.02, 0.08), (1.00, 0.80, 0.50), 2.2), ("Light_P13_BulletCoolRim", (-0.11, -0.02, 0.09), (0.78, 0.90, 1.00), 1.4)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(45.0)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.08
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location = trk, Vector(loc); lo.rotation_euler = (Vector((0.0, -0.006, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = False, False, True; col.objects.link(lo)
        for fr, val in ((1, 0.0), (max(1, ra - 1), 0.0), (ra, en), (rb, en), (min(tf, rb + 1), 0.0), (tf, 0.0)): _kf(ld, fr, energy=val)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, [(ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims

def _make_fire_mat(name: str, root: Any, pow_ni: float, s0: float, s1: float, soot: float, max_a: float, n_sc: float, scroll: list[tuple[int, float]] | None = None, w_keys: list[tuple[int, float]] | None = None) -> bpy.types.Material:
    """Local-space feathered AgX amber-gold flame: |N.I|^pow * warped noise + Backfacing & Shadow bypass."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, tc, mp, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    if scroll:
        for fr, zv in scroll: mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "LINEAR")
    ns = _warped_noise(nt, mp.outputs["Vector"], 22.0, 0.016, n_sc, 5.5)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), pow_ni, clamp=True), _mr(nt, ns, soot, 0.74, 0.0, 1.0), clamp=True), max_a, clamp=True)
    if w_keys: wn = nt.nodes.new("ShaderNodeValue"); _kf_val(wn, w_keys, nt); fac = _math(nt, "MULTIPLY", fac, wn.outputs[0], clamp=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.24, 0.002, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.74, (1.0, 0.64, 0.028, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.74, s0, s1), em.inputs["Strength"])
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bypass(nt, out, mx.outputs["Shader"]); return mat

def _make_teardrop(name: str, axis: str, off: float, rx: float, ry: float, rz: float, turb: float, ph: float, mat: Any, col: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ax_u, a1, a2 = (uy, ux, uz) if axis == "Y" else (uz, ux, uy); ang, u01 = math.atan2(a2, a1), max(0.0, 0.5 * (ax_u + 1.0))
        tr = 1.0 + turb * (0.48 * math.sin(3.0 * ang + 3.4 * ax_u + ph) + 0.32 * math.cos(5.0 * ang - 4.6 * ax_u + ph)); env = 0.42 + 0.62 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8)
        v.co = Vector((rx * ux * env * tr, off + ry * uy, rz * uz * env * tr)) if axis == "Y" else Vector((rx * ux * env * tr, ry * uy * env * tr, off + rz * uz))
    for f in bm.faces: f.smooth = True
    return _finish_fx(name, bm, mat, col, parent)

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested teardrop muzzle plumes (|N.I|^2.2) flush on crown + momentary light + sparks + Beat 4A Facing^3.8 Mach cone."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]); fw, sw = [(f_s1, f_s1 + 3), (f_s2, f_s2 + 3)], [(f_s1, f_s1 + 6), (f_s2, f_s2 + 6)]
    muz = _empty("VFX_P13_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in (f_s1, f_s2) for f in range(max(1, sf - 1), min(tf, sf + 28) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 1)])
    mc, mo = _make_fire_mat("Mat_P13_MuzzleCore", muz, 2.2, 10.5, 15.0, 0.43, 0.86, 30.0), _make_fire_mat("Mat_P13_MuzzleOuter", muz, 2.2, 6.8, 11.0, 0.46, 0.64, 38.0)
    flashes = [_make_teardrop("VFX_P13_MuzzleCore", "Y", 0.015, 0.013, 0.017, 0.013, 0.16, 0.4, mc, col, muz), _make_teardrop("VFX_P13_MuzzleJet", "Y", 0.025, 0.018, 0.024, 0.018, 0.15, 2.1, mo, col, muz), _make_teardrop("VFX_P13_MuzzleSideFlare", "Y", 0.010, 0.022, 0.013, 0.022, 0.18, 4.2, mo, col, muz)]
    for i, fl in enumerate(flashes):
        for sf in (f_s1, f_s2):
            for off, sc in ((0, 1.05), (1, 1.18), (2, 1.00), (3, 0.36)): s = sc * (1.0 + 0.03 * i); _kf(fl, sf + off, scale=Vector((s * 0.96, s, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[f_s1 + 3, max(1, f_s2 - 1)]); SA.keyframe_visibility(fl, fw, total_frames=tf)
    lk = [(1, 0.0), (tf, 0.0), *[kv for sf in (f_s1, f_s2) for kv in ((max(1, sf - 1), 0.0), (sf, 320.0), (sf + 1, 350.0), (sf + 2, 260.0), (sf + 3, 85.0), (sf + 4, 0.0))]]
    ml = _pt_light("Light_P13_MuzzleFlash", col, muz, (0.0, 0.032, 0.006), (1.0, 0.34, 0.02), 0.05, lk, fw, tf, "CONSTANT")
    m_sp = bpy.data.materials.new("Mat_P13_MuzzleSpark"); m_sp.use_nodes = True; nts = m_sp.node_tree; nts.nodes.clear()
    os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 11.5
    nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.34, 0.006, 1.0), (1.0, 0.68, 0.032, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 1.2, clamp=True), mxs.inputs["Fac"])
    nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bypass(nts, os_, mxs.outputs["Shader"], False)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00075; uv_l = bm.loops.layers.uv.verify()
        _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], uv_l)
        sp = _finish_fx(f"VFX_P13_MuzzleSpark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in (f_s1, f_s2):
            for off, sc in ((0, 0.72), (1, 1.0), (4, 0.75), (6, 0.35)): dt = max(0.0, (off - 1) / float(fps)); _kf(sp, sf + off, location=(p1 + vel * dt if off >= 1 else p1 * 0.45), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[f_s1 + 6, max(1, f_s2 - 1)]); SA.keyframe_visibility(sp, sw, total_frames=tf); sparks.append(sp)
    f_bc0, f_bc1 = int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1])
    mc_mat = bpy.data.materials.new("Mat_P13_MachCone"); mc_mat.use_nodes = True; ntm = mc_mat.node_tree; ntm.nodes.clear()
    om, tcm, spm, lwm, mpm, emm, trm, addm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.50, (30.0, 7.0, 30.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 6.0, 0.65).outputs["Fac"]; _kf_val(fdm, [(max(1, f_bc0 - 1), 0.0), (f_bc0 + 4, 0.95), (f_bc1 - 4, 1.0), (f_bc1, 0.0)], ntm)
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], -0.029, -0.017, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], -0.105, -0.029, 0.0, 1.0), clamp=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, clamp=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.24, 0.78, 0.30, 1.0), clamp=True), clamp=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.14, clamp=True), clamp=True)
    emm.inputs["Color"].default_value = (0.56, 0.88, 1.0, 1.0); ntm.links.new(_math(ntm, "MULTIPLY", alf, 1.65), emm.inputs["Strength"])
    ntm.links.new(trm.outputs["BSDF"], addm.inputs[0]); ntm.links.new(emm.outputs["Emission"], addm.inputs[1]); _out_bypass(ntm, om, addm.outputs["Shader"])
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), -0.017 - 0.088 * u, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for rad in (0.0066 + 0.0244 * (u ** 0.9),)], uv_l)
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P13_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_bc0, f_bc1)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach}

def _build_lipo_runaway_vfx(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beat 2A Li-Po thermal runaway at (0, Y_BATT2_SHOT1, Z_LINE): cyan sparks, feathered white-hot smoke & amber flame jets reversing in rewind."""
    f_sp, f_sm, f_fi, f_rw0, f_rw1 = (int(C.EV[k]) for k in ("short_spark", "smoke_vent", "fire_jet", "rewind_start", "rewind_end"))
    root = _empty("VFX_P13_LiPoRunawayRoot", (0.0, float(C.Y_BATT2_SHOT1), float(C.Z_LINE)), col)
    samp = sorted(set(range(f_sp - 2, f_rw1 + 2, 3)) | {1, f_sp - 1, f_sp, f_sm - 1, f_sm, f_fi - 1, f_fi, f_rw0, f_rw0 + 34, f_rw1, tf})
    sp_k, sm_k, fi_k = [(fr, C.battery_runaway_at(fr)[0]) for fr in samp], [(fr, C.battery_runaway_at(fr)[1]) for fr in samp], [(fr, C.battery_runaway_at(fr)[2]) for fr in samp]
    m_arc = bpy.data.materials.new("Mat_P13_LiPoShortArc"); m_arc.use_nodes = True; nta = m_arc.node_tree; nta.nodes.clear()
    oa, tca, spa, ema, tra, mxa, w_sp = (nta.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    nta.links.new(tca.outputs["UV"], spa.inputs["Vector"]); _kf_val(w_sp, [(fr, v * (0.72 + 0.28 * abs(math.sin(fr * 1.7)))) for fr, v in sp_k], nta)
    nta.links.new(_mix(nta, "RGBA", spa.outputs["X"], (0.94, 0.99, 1.0, 1.0), (0.38, 0.86, 1.0, 1.0)), ema.inputs["Color"]); nta.links.new(_math(nta, "MULTIPLY", w_sp.outputs[0], 18.0), ema.inputs["Strength"])
    nta.links.new(_math(nta, "MULTIPLY", w_sp.outputs[0], _mr(nta, spa.outputs["X"], 0.65, 1.0, 1.0, 0.0), clamp=True), mxa.inputs["Fac"])
    nta.links.new(tra.outputs["BSDF"], mxa.inputs[1]); nta.links.new(ema.outputs["Emission"], mxa.inputs[2]); _out_bypass(nta, oa, mxa.outputs["Shader"], False)
    lipo_sparks: list[bpy.types.Object] = []
    for k, d in enumerate(((0.06, -0.04, 0.08), (-0.05, -0.03, 0.09), (0.08, -0.02, 0.04), (-0.07, -0.04, 0.05), (0.04, -0.06, 0.07), (-0.03, -0.05, 0.10))):
        bm, dvec = bmesh.new(), Vector(d); uv_l = bm.loops.layers.uv.verify()
        u_ax = dvec.cross(Vector((1.0, 0.0, 0.0)) if abs(dvec.normalized().z) > 0.8 else Vector((0.0, 0.0, 1.0))).normalized(); v_ax = dvec.cross(u_ax).normalized()
        _loft_uv(bm, [[bm.verts.new(dvec * u + 0.011 * math.sin(math.pi * u) * (math.sin(7.5 * u + 1.9 * k) * u_ax + math.cos(9.2 * u - 1.3 * k) * v_ax) + (0.0018 * (1.0 - 0.72 * u)) * (math.cos(a) * u_ax + math.sin(a) * v_ax)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for i in range(11) for u in (i / 10.0,)], uv_l)
        arc = _finish_fx(f"VFX_P13_LiPoSparkArc_{k:02d}", bm, m_arc, col, root)
        for fr, sw in sp_k: sc = max(0.01, sw * (0.80 + 0.25 * math.sin(fr * 1.3 + k * 1.1))); _kf(arc, fr, scale=Vector((sc, sc, sc)), rotation_euler=Euler((0.0, 0.0, 0.16 * math.sin(fr * 0.9 + k)), "XYZ"))
        SA.set_fcurve_interp(arc, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(arc, [(f_sp, f_rw1)], total_frames=tf); lipo_sparks.append(arc)
    m_smk = bpy.data.materials.new("Mat_P13_LiPoWhiteSmoke"); m_smk.use_nodes = True; nts = m_smk.node_tree; nts.nodes.clear()
    os_, tcs, mps, sps, w_sm, w_fi, bsdf_s, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tcs.object = root; nts.links.new(tcs.outputs["Object"], mps.inputs["Vector"]); nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"])
    for fr, zv in ((f_sm, 0.0), (f_rw0, -0.58), (f_rw1, 0.05)): mps.inputs["Location"].default_value = (0.0, 0.0, zv); mps.inputs["Location"].keyframe_insert("default_value", frame=fr)
    SA.set_fcurve_interp(nts, "LINEAR"); _kf_val(w_sm, sm_k, nts); _kf_val(w_fi, fi_k, nts)
    wisp = _mr(nts, _warped_noise(nts, mps.outputs["Vector"], 14.0, 0.028, 24.0, 5.5), 0.32, 0.76, 0.0, 1.0)
    u_env = _math(nts, "MULTIPLY", _mr(nts, sps.outputs["X"], 0.0, 0.12, 0.0, 1.0), _mr(nts, sps.outputs["X"], 0.45, 1.0, 1.0, 0.0), clamp=True)
    alf_s = _math(nts, "MULTIPLY", _math(nts, "MULTIPLY", _math(nts, "MULTIPLY", _math(nts, "POWER", _math(nts, "MAXIMUM", _abs_ni(nts), 1e-4), 2.4, clamp=True), wisp, clamp=True), u_env, clamp=True), _math(nts, "MULTIPLY", w_sm.outputs[0], 0.38, clamp=True), clamp=True)
    bsdf_s.inputs["Roughness"].default_value = 0.92; nts.links.new(_mix(nts, "RGBA", wisp, (0.84, 0.89, 0.94, 1.0), (0.97, 0.98, 1.0, 1.0)), bsdf_s.inputs["Base Color"])
    if "Emission Color" in bsdf_s.inputs: bsdf_s.inputs["Emission Color"].default_value = (1.0, 0.72, 0.36, 1.0)
    if "Emission Strength" in bsdf_s.inputs: nts.links.new(_math(nts, "MULTIPLY", w_fi.outputs[0], 0.55), bsdf_s.inputs["Emission Strength"])
    nts.links.new(alf_s, mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(bsdf_s.outputs["BSDF"], mxs.inputs[2]); _out_bypass(nts, os_, mxs.outputs["Shader"])
    lipo_smoke: list[bpy.types.Object] = []
    for nm, h, r0, r1, dy, dx, ph in (("VFX_P13_LiPoSmokeCore", 0.36, 0.014, 0.088, -0.09, 0.020, 0.4), ("VFX_P13_LiPoSmokeLeft", 0.30, 0.012, 0.072, -0.11, -0.036, 2.2), ("VFX_P13_LiPoSmokeRight", 0.32, 0.012, 0.076, -0.07, 0.044, 4.1)):
        bm, nu, nv = bmesh.new(), 32, 20; uv_l = bm.loops.layers.uv.verify()
        _loft_uv(bm, [[bm.verts.new((dx * (u ** 1.1) + 0.014 * math.sin(4.6 * u + ph) * u + ru * lb * math.cos(a), dy * (u ** 1.15) + 0.012 * math.cos(3.8 * u + ph) * u + ru * lb * math.sin(a), h * u)) for j in range(nv) for a in (-2.0 * math.pi * j / nv,) for lb in (1.0 + 0.24 * math.sin(3.0 * a + 5.2 * u + ph),)] for i in range(nu + 1) for u in (i / float(nu),) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], uv_l)
        sm_o = _finish_fx(nm, bm, m_smk, col, root, recalc=False)
        for fr, sw in sm_k: sc = max(0.02, 0.15 + 0.85 * sw); _kf(sm_o, fr, scale=Vector((sc, sc, max(0.02, sw))))
        SA.set_fcurve_interp(sm_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sm_o, [(f_sm, f_rw1)], total_frames=tf); lipo_smoke.append(sm_o)
    f_scroll = [(f_fi, 0.0), (f_rw0, -0.42), (f_rw1, 0.04)]
    mf_in, mf_out = _make_fire_mat("Mat_P13_LiPoFlameCore", root, 2.1, 8.8, 14.0, 0.43, 0.84, 24.0, f_scroll, fi_k), _make_fire_mat("Mat_P13_LiPoFlameOuter", root, 2.1, 5.8, 10.2, 0.45, 0.58, 30.0, f_scroll, fi_k)
    lipo_flames: list[bpy.types.Object] = []
    for nm, oz, rx, ry, rz, ry_r, rx_r, ph, mat in (("VFX_P13_LiPoFlameCore", 0.085, 0.026, 0.026, 0.090, 0.06, -0.22, 0.5, mf_in), ("VFX_P13_LiPoFlameJet", 0.120, 0.040, 0.038, 0.125, -0.10, -0.28, 2.4, mf_out), ("VFX_P13_LiPoFlameFlare", 0.065, 0.046, 0.042, 0.075, 0.16, -0.18, 4.3, mf_out)):
        fl = _make_teardrop(nm, "Z", oz, rx, ry, rz, 0.22, ph, mat, col, root); fl.rotation_euler = Euler((rx_r, ry_r, 0.0), "XYZ")
        for fr, fw in fi_k: s = max(0.02, fw * (1.0 + 0.08 * math.sin(fr * 0.85 + ph))); _kf(fl, fr, scale=Vector((s * 0.94, s * 0.94, s)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(f_fi, f_rw1)], total_frames=tf); lipo_flames.append(fl)
    lipo_lights = [_pt_light("Light_P13_ShortSpark", col, root, (0.02, -0.05, 0.09), (0.52, 0.88, 1.0), 0.08, [(fr, 65.0 * w * (0.84 + 0.16 * math.sin(fr * 1.1))) for fr, w in sp_k], [(f_sp, f_rw1)], tf),
                   _pt_light("Light_P13_LiPoFire", col, root, (0.02, -0.05, 0.09), (1.0, 0.42, 0.04), 0.08, [(fr, 110.0 * w * (0.84 + 0.16 * math.sin(fr * 1.1))) for fr, w in fi_k], [(f_fi, f_rw1)], tf)]
    return {"lipo_root": root, "lipo_sparks": lipo_sparks, "lipo_smoke": lipo_smoke, "lipo_flames": lipo_flames, "lipo_lights": lipo_lights}

def build_gun_and_vfx(scene: Any, col: Any, C: Any, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, deforming 9mm FMJ, muzzle/Mach cone & Beat 2A Li-Po thermal runaway VFX."""
    _ = env_root; fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel")
    trigger, brand, bullet, casing = by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    for act in list(bpy.data.actions):
        if "V27_" in act.name or "V37_" in act.name: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None:
            sk.animation_data_clear()
            for kb in sk.key_blocks:
                if kb.name != "Basis": kb.value = 0.0
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE)); gun_meshes.append(rest_obj)
    crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    for o in gun_meshes: SA.keyframe_visibility(o, [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2B_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]], total_frames=tf)
    _upgrade_bullet_9mm_y(bullet, C); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf)
    mm, lipo = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_lipo_runaway_vfx(fx_col, C, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand,
            "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "brass": casing, "bullet_tracker": trk,
            "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **lipo}
