"""p14_gun_and_vfx.py — S3-14 ZEV/TTI Glock 9mm, 9mm FMJ, Muzzle/Rewind/Mach & Dust/Smoke VFX (<= 350 lines)."""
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
_MUZ_SPARKS = ((0.009, 0.008, 0.014, 0.010, 0.10, 0.30, 0.20), (0.010, -0.009, 0.018, 0.013, -0.12, 0.34, 0.24), (0.009, 0.011, 0.016, -0.008, 0.14, 0.28, -0.16), (0.010, -0.008, 0.020, -0.011, -0.11, 0.32, -0.18), (0.009, 0.012, 0.019, 0.012, 0.15, 0.31, 0.18), (0.009, -0.006, 0.021, 0.007, -0.08, 0.34, 0.14))
def _kf(o: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(o, a, v); o.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in keys: nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None)
def _set_blur(o: Any, on: bool) -> None:
    if o is not None and hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = bool(on)
def _new_mat(nm: str) -> tuple[bpy.types.Material, Any]:
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def _math(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dt: str, fac: Any, a: Any, b: Any, bl: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True
    if dt == "RGBA": nd.blend_type = bl
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    for i, v in zip(((2, 3) if dt == "FLOAT" else (6, 7)), (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[0 if dt == "FLOAT" else 2]
def _noise(nt: Any, vec: Any, sc: float, det: float = 5.5, rgh: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, det, rgh; nt.links.new(vec, nd.inputs["Vector"]); return nd
def _wn(nt: Any, vec: Any, ws: float, wa: float, ms: float, det: float = 5.5) -> Any:
    nw, sc, ad = _noise(nt, vec, ws, 3.5, 0.55), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, ad.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", wa
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, ad.inputs[0]); nt.links.new(sc.outputs["Vector"], ad.inputs[1]); return _noise(nt, ad.outputs["Vector"], ms, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1]); return _math(nt, "ABSOLUTE", d.outputs["Value"], cl=True)
def _out_bp(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf:
        g, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _empty(nm: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    o = bpy.data.objects.new(nm, None); o.empty_display_type, o.empty_display_size, o.parent, o.location, o.hide_render, o.hide_viewport = "PLAIN_AXES", 0.015, parent, Vector(loc), True, True; col.objects.link(o); return o
def _pt_light(nm: str, col: Any, parent: Any, loc: tuple[float, float, float], rgb: tuple[float, float, float], soft: float, keys: list[tuple[int, float]], wins: list[tuple[int, int]], tf: int, interp: str = "BEZIER", glossy: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(f"{nm}_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = rgb, soft, 0.0; lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_glossy = parent, Vector(loc), glossy; col.objects.link(lo)
    for fr, en in sorted(dict(keys).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None); SA.keyframe_visibility(lo, wins, total_frames=tf); return lo
def _finish_fx(nm: str, bm: Any, mats: Any, col: Any, parent: Any, blur: bool = False, recalc: bool = True) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{nm}")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)): me.materials.append(m)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); o.parent, o.visible_shadow = parent, False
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
def _simple_metal(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34, em: tuple[tuple[float, ...], float] | None = None) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    if em is not None and "Emission Color" in bsdf.inputs: bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = em[0], em[1]
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float, z_bench: float) -> bpy.types.Object:
    """Satin DLC slide + CNC beveled ballistic vise clamp (rubber jaw pads, stainless T-knob & grounded pedestal)."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_metal(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s, rz in (((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0, 0.0, z_mag - 0.048), (0.028, 0.038, 0.058), 0.0), ((0.0, 0.0, z_bench + 0.012), (0.110, 0.130, 0.024), 0.0), *(((0.125 * math.cos(math.radians(d)), 0.125 * math.sin(math.radians(d)), 0.022), (0.20, 0.026, 0.020), math.radians(d)) for d in (30.0, 150.0, 270.0))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0020, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    prev_f = set(bm.faces)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vp and e.verts[1] in vp], offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True)
    for f in set(bm.faces) - prev_f: f.material_index, f.smooth = 2, False
    for p0, p1, r0, r1, sg, mi in (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_bench + 0.020), (0.0, 0.0, z_mag - 0.072), 0.017, 0.017, 28, 1), ((0.0, 0.0, z_bench + 0.022), (0.0, 0.0, z_bench + 0.036), 0.024, 0.021, 28, 0), ((0.0, 0.0, 0.042), (0.0, 0.0, z_bench + 0.002), 0.024, 0.022, 32, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.045), 0.062, 0.046, 36, 0)):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P14_BallisticRest"); obj = bpy.data.objects.new("Prop_P14_BallisticRest", me)
    for nm, rgb, mt, rg, ns, bs, an in (("Mat_P14_RestBlk", (0.022, 0.024, 0.028, 1.0), 0.86, 0.28, 380.0, 0.04, 0.34), ("Mat_P14_RestSS", (0.58, 0.61, 0.65, 1.0), 0.96, 0.19, 260.0, 0.04, 0.34), ("Mat_P14_RestRubber", (0.016, 0.016, 0.018, 1.0), 0.02, 0.82, 420.0, 0.14, 0.0)):
        me.materials.append(_simple_metal(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _upgrade_bullet_9mm_y(bullet: Any, C: Any) -> None:
    """48-seg 9x19mm FMJ copper jacket + solid recessed flat-base oxidized dark metallic lead core (0.04, 0.04, 0.05)."""
    m_cu, nt = _new_mat("Mat_P14_BulletCopper"); out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), cl=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"]); nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008; nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_metal(bpy.data.materials.new("Mat_P14_BulletLeadCore"), bullet, (0.04, 0.04, 0.05, 1.0), 0.75, 0.48, 280.0, 0.14, 0.10)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.990 * L, 0.30 * R, 1, False), (-0.990 * L, 0.62 * R, 1, False), (-0.990 * L, 0.76 * R, 1, False), (-0.993 * L, 0.77 * R, 0, False), (-1.000 * L, 0.79 * R, 0, False), (-1.000 * L, 0.91 * R, 0, False), (-0.993 * L, 0.97 * R, 0, True), (-0.968 * L, 0.996 * R, 0, True), (-0.820 * L, 1.000 * R, 0, True), (-0.675 * L, 1.000 * R, 0, True), (-0.665 * L, 0.982 * R, 0, True), (-0.652 * L, 1.000 * R, 0, True), (-0.365 * L, 1.000 * R, 0, True), (-0.348 * L, 0.990 * R, 0, True), *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0, True) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.990 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P14_Bullet9mmFMJ"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback via C.gun_slide_recoil(f) on shot1_fire/shot2_fire + spinning brass at brass_casing_1/2."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]); sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | {f for f0 in (f_s1, f_s2) for f in range(max(1, f0 - 2), min(tf, f0 + 28) + 1)}):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(f0 - 2, f0, fr) * (1.0 - SA.smoothstep(f0 + 6, f0 + 16, fr)) for f0 in (f_s1, f_s2))), 0.0), "XYZ"))
    objs = [o for o in (gun_root, slide, barrel, trigger) if o is not None]; SA.set_fcurve_interp(objs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(objs, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 2)])
    if casing is not None:
        casing.parent = None; casing.matrix_parent_inverse.identity(); casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
        ej, wins = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008)), [(f_s1 + 3, min(tf, int(C.EV["brass_casing_1"]) + 14)), (f_s2 + 3, min(tf, max(int(C.EV["brass_casing_2"]) + 4, int(C.EV["bullet_cam_2"]) + 1)))]
        for si, (fa, fb) in enumerate(wins):
            vel = Vector((0.38, -0.14, 0.92)) if si == 0 else Vector((0.42, -0.15, 0.95))
            for off in range(0, fb - fa + 1):
                t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t; _kf(casing, fa + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
        SA.set_fcurve_interp(casing, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(casing, "CONSTANT", frames=[wins[0][1], max(1, wins[1][0] - 1)]); SA.keyframe_visibility(casing, wins, total_frames=tf)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown

def _animate_bullet_and_rim(bullet: Any, col: Any, C: Any, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Animate 9mm FMJ via C.bullet_pos_at/bullet_visible_at + non-spinning tracker & 4A/4B/5 glossy rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "XYZ", True; _set_blur(bullet, True)
    f_s1, f_rw0, f_rw1, f_s2, f_stp = (int(C.EV[k]) for k in ("shot1_fire", "rewind_start", "rewind_end", "shot2_fire", "bullet_stop"))
    flat_fn = getattr(C, "bullet_flatten_scale_at", None); spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.12)
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    kfs, trk = SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=2, dense_windows=[(1, f_s1 + 20), (f_rw0 - 2, f_rw1 + 4), (f_s2 - 2, f_stp + 8)]), _empty("VFX_P14_BulletTrackRoot", C.bullet_pos_at(1.0), col)
    for fr in kfs:
        pos = Vector(C.bullet_pos_at(float(fr))); rw_sc = 1.0 + 0.35 * (SA.smoothstep(f_rw0, f_rw0 + 4, fr) * (1.0 - SA.smoothstep(f_rw1 - 4, f_rw1, fr))) if f_rw0 <= fr <= f_rw1 else 1.0
        sc = (Vector(flat_fn(float(fr))) if callable(flat_fn) else Vector((1.0, 1.0, 1.0))) * rw_sc
        _kf(bullet, fr, location=pos, rotation_euler=Euler((0.0, smap[fr], 0.0), "XYZ"), scale=sc); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=[max(1, f_s1 - 1), f_rw1, max(1, f_s2 - 1)])
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf); ra, rb, rims = int(C.EV["bullet_cam_2"]) - 4, int(C.BEATS["5_BOOK8_DEAD_STOP"][1]), []
    for nm, loc, rgb, en, en_rw in (("Light_P14_BulletWarmRim", (0.14, -0.02, 0.08), (1.00, 0.80, 0.50), 2.2, 6.0), ("Light_P14_BulletCoolRim", (-0.11, -0.02, 0.09), (0.78, 0.90, 1.00), 1.4, 3.0)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(45.0)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.08
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, Vector(loc), False, False, True; lo.rotation_euler = (Vector((0.0, -0.006, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr, val in ((1, 0.0), (max(1, f_rw0 - 1), 0.0), (f_rw0, en_rw), (f_rw1, en_rw), (min(tf, f_rw1 + 1), 0.0), (max(1, ra - 1), 0.0), (ra, en), (rb, en), (min(tf, rb + 1), 0.0), (tf, 0.0)): _kf(ld, fr, energy=val)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, [(f_rw0, f_rw1), (ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims

def _make_fire_mat(nm: str, root: Any, pni: float, s0: float, s1: float, soot: float, ma: float, nsc: float, s2b: tuple[int, float]) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, cr2, em, tr, mx, bv, sw = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue", "ShaderNodeValue"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 22.0, 0.016, nsc, 5.5)
    _kf_val(bv, [(1, 1.0), (s2b[0] - 2, 1.0), (s2b[0] - 1, s2b[1]), (s2b[0] + 6, s2b[1])], nt, "CONSTANT")
    _kf_val(sw, [(1, 0.0), (s2b[0] - 2, 0.0), (s2b[0] - 1, 1.0), (s2b[0] + 6, 1.0)], nt, "CONSTANT")
    ma_eff = _mix(nt, "FLOAT", sw.outputs[0], ma, min(0.96, ma * 1.14))
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), pni, cl=True), _mr(nt, ns, soot, 0.74, 0.0, 1.0), cl=True), ma_eff, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.28, 0.003, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.74, (1.0, 0.66, 0.030, 1.0)
    cr2.color_ramp.elements[0].position, cr2.color_ramp.elements[0].color = soot, (1.0, 0.36, 0.008, 1.0); cr2.color_ramp.elements[1].position, cr2.color_ramp.elements[1].color = 0.74, (1.0, 0.68, 0.035, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(ns, cr2.inputs["Fac"]); nt.links.new(_mix(nt, "RGBA", sw.outputs[0], cr.outputs["Color"], cr2.outputs["Color"]), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mr(nt, ns, soot, 0.74, s0, s1), bv.outputs[0]), em.inputs["Strength"])
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested teardrop muzzle plumes (Beat 1A untouched, Shot 2 boosted 14..20em amber-gold) + sparks + gossamer Facing^3.8 Mach cone."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]); fw, sw = [(f_s1, f_s1 + 3), (f_s2, f_s2 + 3)], [(f_s1, f_s1 + 6), (f_s2, f_s2 + 6)]
    muz = _empty("VFX_P14_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in (f_s1, f_s2) for f in range(max(1, sf - 1), min(tf, sf + 28) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 1)])
    mc, mo = _make_fire_mat("Mat_P14_MuzzleCore", muz, 2.2, 10.5, 15.0, 0.43, 0.86, 30.0, (f_s2, 1.3333)), _make_fire_mat("Mat_P14_MuzzleOuter", muz, 2.2, 6.8, 11.0, 0.46, 0.64, 38.0, (f_s2, 1.72))
    flashes: list[bpy.types.Object] = []
    for i, (nm, off, rx, ry, rz, tb, ph, mt) in enumerate((("VFX_P14_MuzzleCore", 0.015, 0.013, 0.017, 0.013, 0.16, 0.4, mc), ("VFX_P14_MuzzleJet", 0.025, 0.018, 0.024, 0.018, 0.15, 2.1, mo), ("VFX_P14_MuzzleSideFlare", 0.010, 0.022, 0.013, 0.022, 0.18, 4.2, mo))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr = 1.0 + tb * (0.48 * math.sin(3.0 * ang + 3.4 * uy + ph) + 0.32 * math.cos(5.0 * ang - 4.6 * uy + ph)); env = 0.42 + 0.62 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8)
            v.co = Vector((rx * ux * env * tr, off + ry * uy, rz * uz * env * tr))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for o_, sc in ((0, 1.05), (1, 1.18), (2, 1.00), (3, 0.36)): s = sc * (1.0 + 0.03 * i); _kf(fl, f_s1 + o_, scale=Vector((s * 0.96, s, s * 0.96)))
        for o_, sc in ((0, 1.38), (1, 1.58), (2, 1.56), (3, 0.58)): s = sc * (1.0 + 0.03 * i); _kf(fl, f_s2 + o_, scale=Vector((s * 0.96, s * 1.14, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[f_s1 + 3, max(1, f_s2 - 1)]); SA.keyframe_visibility(fl, fw, total_frames=tf); flashes.append(fl)
    lk = [(1, 0.0), (tf, 0.0), (max(1, f_s1 - 1), 0.0), (f_s1, 320.0), (f_s1 + 1, 350.0), (f_s1 + 2, 260.0), (f_s1 + 3, 85.0), (f_s1 + 4, 0.0), (f_s2 - 1, 0.0), (f_s2, 460.0), (f_s2 + 1, 520.0), (f_s2 + 2, 480.0), (f_s2 + 3, 150.0), (f_s2 + 4, 0.0)]
    ml = _pt_light("Light_P14_MuzzleFlash", col, muz, (0.0, 0.032, 0.006), (1.0, 0.34, 0.02), 0.05, lk, fw, tf, "CONSTANT"); m_sp, nts = _new_mat("Mat_P14_MuzzleSpark")
    os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 12.5; nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.34, 0.006, 1.0), (1.0, 0.68, 0.032, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 1.2, cl=True), mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"], False)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00075; _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P14_MuzzleSpark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in (f_s1, f_s2):
            for o_, sc in ((0, 0.72), (1, 1.0), (4, 0.75), (6, 0.35)): _kf(sp, sf + o_, location=(p1 + vel * max(0.0, (o_ - 1) / float(fps)) if o_ >= 1 else p1 * 0.45), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[f_s1 + 6, max(1, f_s2 - 1)]); SA.keyframe_visibility(sp, sw, total_frames=tf); sparks.append(sp)
    f_bc0, f_bc1 = int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]); mc_mat, ntm = _new_mat("Mat_P14_MachCone")
    om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]; _kf_val(fdm, [(max(1, f_bc0 - 1), 0.0), (f_bc0 + 4, 1.0), (f_bc1 - 4, 1.0), (f_bc1, 0.0)], ntm)
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], -0.032, -0.020, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], -0.116, -0.032, 0.0, 1.0), cl=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.13, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.8; ntm.links.new(alf, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), -0.020 - 0.095 * u, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for rad in (0.0052 + (0.0365 - 0.0052) * (u ** 0.92),)], uv_l)
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P14_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_bc0, f_bc1)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach}

def _build_rewind_vfx(col: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beat 2 (f348..428): 3 razor-thin trailing coaxial shock rings (apex near nose -> -Y, alpha=0.11) + jagged torn newsprint strips."""
    f0, f1 = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]); win, span = [(f0, f1)], float(max(1, f1 - f0))
    fd_k = [(max(1, f0 - 1), 0.0), (f0 + 4, 1.0), (f1 - 6, 1.0), (min(tf, f1 + 1), 0.0)]; m_rw, nt = _new_mat("Mat_P14_RewindCyanRing")
    out, lw, em, tr, mx, fd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value = 0.42; _kf_val(fd, fd_k, nt)
    fres = _mix(nt, "FLOAT", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.2, cl=True), 0.12, 1.0)
    nt.links.new(_mix(nt, "RGBA", fres, (0.10, 0.78, 1.0, 1.0), (0.42, 0.92, 1.0, 1.0)), em.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", _mr(nt, fres, 0.12, 1.0, 2.2, 5.2), fd.outputs[0]), em.inputs["Strength"])
    nt.links.new(_math(nt, "MULTIPLY", fres, _math(nt, "MULTIPLY", fd.outputs[0], 0.11, cl=True), cl=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"], True)
    rings_out, tr_m = [], 0.00095
    for i, (rm, yo, ph) in enumerate(((0.014, -0.006, 0.0), (0.026, -0.026, 2.1), (0.040, -0.048, 4.2))):
        bm, nu, nv = bmesh.new(), 64, 16
        grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), yo + tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (2.0 * math.pi * j / float(nv),)] for s in range(nu) for a in (2.0 * math.pi * s / float(nu),)]
        for s in range(nu):
            s1 = (s + 1) % nu
            for j in range(nv):
                j1 = (j + 1) % nv; bm.faces.new((grid[s][j], grid[s1][j], grid[s1][j1], grid[s][j1])).smooth = True
        ro = _finish_fx(f"VFX_P14_RewindRing_{i}", bm, m_rw, col, trk, blur=False, recalc=True)
        for fr in range(f0, f1 + 1, 4):
            sc = (0.98 + 0.04 * math.sin(2.0 * math.pi * 2.2 * ((fr - f0) / span) + ph)) * (1.0 - 0.45 * SA.smoothstep(f1 - 8, f1, fr)); _kf(ro, fr, location=Vector((0.0, 0.0, 0.0)), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, win, total_frames=tf); rings_out.append(ro)
    def _paper_mat(nm: str, c0: tuple[float, ...], c1: tuple[float, ...], rgh: float, ink_w: float) -> bpy.types.Material:
        mp_, ntp = _new_mat(nm); op_, tcp, mpp, bsp, bmpp = (ntp.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeBsdfPrincipled", "ShaderNodeBump"))
        tcp.object, mpp.inputs["Scale"].default_value = trk, (26.0, 88.0, 26.0); ntp.links.new(tcp.outputs["Object"], mpp.inputs["Vector"]); nsp = _noise(ntp, mpp.outputs["Vector"], 38.0, 6.0, 0.65).outputs["Fac"]
        ink = _mr(ntp, _noise(ntp, mpp.outputs["Vector"], 115.0, 5.5, 0.68).outputs["Fac"], 0.56, 0.72, 0.0, ink_w); ntp.links.new(_mix(ntp, "RGBA", ink, _mix(ntp, "RGBA", nsp, c0, c1), (0.14, 0.13, 0.12, 1.0)), bsp.inputs["Base Color"])
        bsp.inputs["Metallic"].default_value, bsp.inputs["Roughness"].default_value = 0.0, rgh; (setattr(bsp.inputs["Sheen Weight"], "default_value", 0.42) if "Sheen Weight" in bsp.inputs else None)
        bmpp.inputs["Strength"].default_value, bmpp.inputs["Distance"].default_value = 0.22, 0.00025; ntp.links.new(nsp, bmpp.inputs["Height"]); ntp.links.new(bmpp.outputs["Normal"], bsp.inputs["Normal"]); ntp.links.new(bsp.outputs["BSDF"], op_.inputs["Surface"]); return mp_
    m_cov, m_pg = _paper_mat("Mat_P14_RewindYellowScrap", (0.76, 0.46, 0.014, 1.0), (0.94, 0.66, 0.036, 1.0), 0.80, 0.24), _paper_mat("Mat_P14_RewindCreamScrap", (0.66, 0.58, 0.41, 1.0), (0.84, 0.77, 0.59, 1.0), 0.91, 0.48)
    bm_p = bmesh.new()
    for k in range(34):
        a, rk, yk = k * 2.39996, 0.024 + 0.056 * ((k % 7) / 6.0), 0.022 + 0.300 * (k / 33.0)
        ln, hw0, mi = 0.011 + 0.013 * ((k % 5) / 4.0), 0.0013 + 0.0018 * (((k + 1) % 4) / 3.0), (0 if k % 5 in (0, 3) else 1)
        mp, rows = Matrix.Translation((rk * math.cos(a), yk, rk * math.sin(a))) @ Euler((0.65 * k, 1.15 * k, 0.48 * k), "XYZ").to_matrix().to_4x4(), []
        for s in range(7):
            u = s / 6.0; notch = 0.58 if (s in (0, 6) and (k + s) % 2 == 0) else (0.74 if (s == 3 and k % 3 == 0) else 1.0)
            jag, tw, cl = notch * (0.78 + 0.38 * abs(math.sin(3.9 * s + k * 2.1))), (0.75 if k % 2 == 0 else -0.82) * (u - 0.5), 0.0022 * math.sin(3.8 * u + k)
            hw, ca, sa = hw0 * jag, math.cos(tw), math.sin(tw); x = (u - 0.5) * ln
            rows.append((bm_p.verts.new(mp @ Vector((x, cl - hw * sa, -hw * ca))), bm_p.verts.new(mp @ Vector((x, cl + hw * sa, hw * ca)))))
        for s in range(6): f = bm_p.faces.new((rows[s][0], rows[s + 1][0], rows[s + 1][1], rows[s][1])); f.smooth, f.material_index = False, mi
    scrp = _finish_fx("VFX_P14_RewindPaperScraps", bm_p, [m_cov, m_pg], col, trk, blur=False)
    for fr in (f0, f0 + 20, (f0 + f1) // 2, f1 - 12, f1): sc = 1.0 - 0.35 * SA.smoothstep(f1 - 10, f1, fr); _kf(scrp, fr, rotation_euler=Euler((0.0, -2.4 * ((fr - f0) / span), 0.0), "XYZ"), scale=Vector((sc, sc, sc)))
    SA.set_fcurve_interp(scrp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(scrp, win, total_frames=tf)
    for o in [o for o in bpy.data.objects if o.name.startswith(("P14_SixConfettiFront_", "P14_SixConfettiRear_"))]:
        [_kf(o, fr, hide_render=True, hide_viewport=True) for fr in (384, 388, 389)]; SA.set_fcurve_interp(o, "CONSTANT", data_paths=("hide_render", "hide_viewport"))
    rl = _pt_light("Light_P14_RewindCyanRim", col, trk, (0.06, 0.035, 0.045), (0.14, 0.86, 1.0), 0.05, [(1, 0.0), (f0 - 1, 0.0), (f0 + 3, 12.0), (f1 - 5, 12.0), (f1 + 1, 0.0), (tf, 0.0)], win, tf, "BEZIER", glossy=True)
    return {"rewind_rings": rings_out, "rewind_streaks": [scrp], "rewind_light": rl}

def _spawn_smoke_group(col: Any, root_nm: str, loc: tuple[float, float, float], mat_nm: str, axis: str, c0: tuple[float, ...], c1: tuple[float, ...], pni: float, ma: float, nsc: float, scroll: list[tuple[int, tuple[float, float, float]]], w_keys: list[tuple[int, float]], sc_keys: list[tuple[int, float]], win: tuple[int, int], specs: tuple[tuple[str, float, float, float, float, float, float], ...], tf: int, rim_em: float = 0.0) -> list[bpy.types.Object]:
    """Feathered soft-alpha paper-dust / rim-lit wispy smoke group: |N.I|^pow * warped_noise * u_env + rim sheen."""
    root = _empty(root_nm, loc, col); mat, nt = _new_mat(mat_nm); out, tc, mp, sp, wv, bsdf, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
    for fr, lc in scroll: mp.inputs["Location"].default_value = lc; mp.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "LINEAR"); _kf_val(wv, w_keys, nt); wisp = _mr(nt, _wn(nt, mp.outputs["Vector"], 15.0, 0.024, nsc, 5.5), 0.30, 0.76, 0.0, 1.0)
    u_env = _math(nt, "MULTIPLY", _mr(nt, sp.outputs["X"], 0.0, 0.12, 0.0, 1.0), _mr(nt, sp.outputs["X"], 0.44, 1.0, 1.0, 0.0), cl=True)
    alf = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), pni, cl=True), wisp, cl=True), u_env, cl=True), _math(nt, "MULTIPLY", wv.outputs[0], ma, cl=True), cl=True)
    bsdf.inputs["Roughness"].default_value = 0.92; nt.links.new(_mix(nt, "RGBA", wisp, c0, c1), bsdf.inputs["Base Color"]); surf = bsdf.outputs["BSDF"]
    if rim_em > 0.0:
        lw, em, ad = (nt.nodes.new(t) for t in ("ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeAddShader")); lw.inputs["Blend"].default_value = 0.48; em.inputs["Color"].default_value = c1
        nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 1.45, cl=True), _math(nt, "MULTIPLY", wisp, rim_em)), em.inputs["Strength"]); nt.links.new(surf, ad.inputs[0]); nt.links.new(em.outputs["Emission"], ad.inputs[1]); surf = ad.outputs["Shader"]
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(surf, mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); out_objs: list[bpy.types.Object] = []
    for nm, ln, r0, r1, d1, d2, ph in specs:
        bm, nu, nv, mc_ = bmesh.new(), 28, 20, (abs(ln) < 0.04 and axis == "Z"); uv_l = bm.loops.layers.uv.verify()
        def _sp(u: float) -> tuple[float, float]: return (d1 * (u ** 1.12) + (0.0012 if mc_ else 0.011) * math.sin(4.6 * u + ph) * u, d2 * (u ** 1.12) + ((0.0042 * math.sin(6.283 * u + ph)) if mc_ else (0.010 * math.cos(3.8 * u + ph))) * u)
        def _pt(u: float, a: float, ru: float, lb: float) -> tuple[float, float, float]:
            c1_, c2_ = _sp(u); p1, p2 = c1_ + ru * lb * math.cos(a), c2_ + ru * lb * math.sin(a); return (p1, ln * u, p2) if axis == "Y" else (p1, p2, ln * u)
        _loft_uv(bm, [[bm.verts.new(_pt(u, a, ru, 1.0 + 0.24 * math.sin(3.0 * a + 5.0 * u + ph))) for j in range(nv) for a in (-2.0 * math.pi * j / nv,)] for i in range(nu + 1) for u in (i / float(nu),) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], uv_l)
        bm.normal_update()
        for f in bm.faces:
            cm = f.calc_center_median(); u = max(0.0, min(1.0, (cm.y if axis == "Y" else cm.z) / (ln if abs(ln) > 1e-6 else 1.0))); c1_, c2_ = _sp(u)
            if f.normal.dot(cm - (Vector((c1_, ln * u, c2_)) if axis == "Y" else Vector((c1_, c2_, ln * u)))) < 0.0: f.normal_flip()
        o = _finish_fx(nm, bm, mat, col, root, recalc=False)
        for fr, sc in sc_keys: _kf(o, fr, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [win], total_frames=tf); out_objs.append(o)
    return out_objs

def _build_paper_dust_and_smoke(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Crisp feathered pale paper-dust puffs at f172/f224/f316 + cavity-confined S-curved stop smoke f1098..1194."""
    f_two, f_ent6, f_exit, f_rw0, f_stp = (int(C.EV[k]) for k in ("two_books_hit", "six_books_entry", "six_books_exit", "rewind_start", "bullet_stop"))
    f_b1b, f_b5, f_6a0, f_6a1 = int(C.BEATS["1B_CHEST_TWO_BOOKS"][1]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1]), int(C.BEATS["6A_PROUD_REVEAL"][0]), int(C.BEATS["6A_PROUD_REVEAL"][1])
    f_erw, p0, p1 = min(int(C.EV["rewind_end"]), f_rw0 + 28), (0.94, 0.90, 0.78, 1.0), (1.0, 0.98, 0.92, 1.0)
    cfgs = (
        ("two_books_dust", "VFX_P14_TwoBooksDustRoot", (0.0, float(C.Y_TWO_FRONT) - 0.008, float(C.Z_LINE)), "Mat_P14_TwoBooksDustSmoke", "Y", p0, p1, 1.85, 0.54, 22.0, [(f_two, (0.0, 0.0, 0.0)), (f_b1b, (0.0, 0.24, -0.06))], [(f_two - 1, 0.0), (f_two, 0.96), (f_two + 4, 1.0), (f_two + 12, 0.85), (f_b1b, 0.24)], [(f_two, 0.78), (f_two + 4, 1.18), (f_two + 12, 1.36), (f_b1b, 1.46)], (f_two, f_b1b), (("VFX_P14_TwoBooksDustCore", -0.19, 0.014, 0.082, 0.024, 0.024, 0.5), ("VFX_P14_TwoBooksDustFlare", -0.16, 0.014, 0.094, -0.032, 0.018, 2.7), ("VFX_P14_TwoBooksDustSide", -0.15, 0.012, 0.076, 0.056, 0.032, 4.4)), 0.48),
        ("six_books_entry_dust", "VFX_P14_SixEntryDustRoot", (0.0, float(C.Y_SIX_FRONT) - 0.008, float(C.Z_LINE)), "Mat_P14_SixEntryDustSmoke", "Y", p0, p1, 1.85, 0.54, 22.0, [(f_ent6, (0.0, 0.0, 0.0)), (f_ent6 + 48, (0.0, 0.26, -0.06))], [(f_ent6 - 1, 0.0), (f_ent6, 0.96), (f_ent6 + 4, 1.0), (f_ent6 + 26, 0.62), (f_ent6 + 48, 0.0)], [(f_ent6, 0.78), (f_ent6 + 5, 1.16), (f_ent6 + 22, 1.34), (f_ent6 + 48, 1.44)], (f_ent6, f_ent6 + 48), (("VFX_P14_SixEntryDustCore", -0.19, 0.014, 0.080, 0.020, 0.022, 0.9), ("VFX_P14_SixEntryDustUp", -0.15, 0.012, 0.074, 0.048, 0.038, 2.9), ("VFX_P14_SixEntryDustLow", -0.16, 0.012, 0.072, -0.036, -0.024, 4.8)), 0.48),
        ("six_books_exit_plume", "VFX_P14_SixExitPlumeRoot", (0.0, float(C.Y_STACK_BACK) + 0.008, float(C.Z_LINE)), "Mat_P14_SixExitPlumeSmoke", "Y", p0, p1, 1.85, 0.56, 20.0, [(f_exit, (0.0, 0.0, 0.0)), (f_rw0, (0.0, -0.38, -0.08)), (f_erw, (0.0, 0.02, 0.0))], [(f_exit - 1, 0.0), (f_exit, 0.96), (f_exit + 4, 1.0), (f_rw0, 0.88), (f_erw - 2, 0.24), (f_erw, 0.0)], [(f_exit, 0.76), (f_exit + 6, 1.18), (f_exit + 18, 1.36), (f_rw0, 1.40), (f_rw0 + 14, 0.62), (f_erw, 0.05)], (f_exit, f_erw), (("VFX_P14_SixExitPlumeCore", 0.31, 0.016, 0.092, 0.016, 0.022, 0.3), ("VFX_P14_SixExitPlumeLeft", 0.27, 0.014, 0.078, -0.052, 0.016, 2.2), ("VFX_P14_SixExitPlumeRight", 0.28, 0.014, 0.084, 0.058, -0.014, 4.1)), 0.52),
        ("stop_cavity_smoke", "VFX_P14_StopCavitySmokeRoot", (0.0005, float(C.Y_BULLET_STOP) - 0.008, float(C.Z_LINE) + 0.002), "Mat_P14_StopCavitySmoke", "Z", (0.76, 0.80, 0.86, 1.0), (0.92, 0.94, 0.97, 1.0), 2.6, 0.34, 48.0, [(f_stp, (0.0, 0.0, 0.0)), (f_b5, (0.0, 0.0, -0.18))], [(f_stp - 1, 0.0), (f_stp, 0.65), (f_stp + 8, 0.96), (f_b5 - 10, 0.90), (f_b5, 0.82)], [(f_stp, 0.55), (f_stp + 8, 0.84), (f_stp + 24, 0.96), (f_b5, 1.00)], (f_stp, f_b5), (("VFX_P14_StopCavitySmoke", 0.022, 0.0016, 0.0038, 0.0, -0.004, 1.1), ("VFX_P14_StopCavityWisp", 0.018, 0.0013, 0.0030, -0.0005, -0.002, 3.6)), 0.0),
        ("entry_hole_smoke", "VFX_P14_EntryHoleSmokeRoot", (0.0, float(C.Y_STACK_FRONT) - 0.006, float(C.Z_LINE) + 0.004), "Mat_P14_EntryHoleSmoke", "Z", (0.80, 0.84, 0.90, 1.0), (0.96, 0.97, 0.99, 1.0), 2.1, 0.38, 24.0, [(f_6a0, (0.0, 0.0, 0.0)), (f_6a1, (0.0, 0.0, -0.32))], [(f_6a0 - 1, 0.0), (f_6a0 + 4, 0.92), (f_6a1 - 8, 0.78), (f_6a1, 0.0)], [(f_6a0, 0.78), (f_6a0 + 36, 1.00), (f_6a1, 1.12)], (f_6a0, f_6a1), (("VFX_P14_EntryHoleSmokeMain", 0.21, 0.006, 0.032, -0.028, -0.048, 0.7), ("VFX_P14_EntryHoleSmokeWisp", 0.17, 0.005, 0.024, 0.018, -0.036, 3.1)), 0.85),
    )
    res = {k: _spawn_smoke_group(col, *args[:-1], tf, args[-1]) for k, *args in cfgs}; res["stop_cavity_smoke"] = res["stop_cavity_smoke"][0]; return res

def build_gun_and_vfx(scene: Any, col: Any, C: Any, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, 9mm FMJ, muzzle/rewind/Mach cone & dynamic paper-dust/smoke VFX."""
    _ = env_root; fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None:
            sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE), float(getattr(C, "Z_BENCH_TOP", 0.900))); gun_meshes.append(rest_obj)
    crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    for o in gun_meshes: SA.keyframe_visibility(o, [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]], total_frames=tf)
    _upgrade_bullet_9mm_y(bullet, C); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf)
    mm, rw, smoke = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_rewind_vfx(fx_col, trk, C, tf), _build_paper_dust_and_smoke(fx_col, C, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw, **smoke}
