"""p17_gun_and_vfx.py — S3-17 GOYAL S MO Glock 9mm, 9x19mm FMJ, Muzzle/Mach & Brick/Burlap Impact VFX (<= 350 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, studio_animation as SA  # noqa: E402
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL, _FIRE_KEYS = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0)), ("shot1_fire", "shot2_fire", "burst_shot_1", "burst_shot_2", "burst_shot_3")
_MUZ_SPARKS = ((0.009, 0.008, 0.014, 0.010, 0.10, 0.30, 0.20), (0.011, -0.009, 0.018, 0.013, -0.12, 0.34, 0.24), (0.009, 0.011, 0.016, -0.008, 0.14, 0.28, -0.16), (0.012, -0.008, 0.020, -0.011, -0.11, 0.32, -0.18), (0.010, 0.012, 0.019, 0.012, 0.15, 0.31, 0.18), (0.010, -0.006, 0.021, 0.007, -0.08, 0.34, 0.14))
_BRICK_CHIPS = ((0.0085, 0.42, -0.58, 1.15, 12.0, -9.0, 8.5, 0.3), (0.0070, -0.48, -0.64, 1.28, -14.0, 10.5, -7.2, 1.1), (0.0095, 0.24, -0.46, 1.48, 9.5, 13.0, -11.0, 2.0), (0.0060, -0.34, -0.72, 0.96, -11.0, -12.5, 13.5, 2.8), (0.0075, 0.54, -0.42, 0.84, 15.0, -6.5, 9.0, 3.6), (0.0090, -0.58, -0.48, 1.08, -13.0, 8.2, 11.5, 4.4), (0.0052, 0.16, -0.82, 0.68, 10.5, 14.0, -9.5, 5.1), (0.0068, -0.18, -0.54, 1.56, -9.0, -11.0, -14.0, 5.9), (0.0048, 0.64, -0.36, 1.22, 16.0, 7.5, -10.0, 0.9), (0.0062, -0.50, -0.60, 0.74, -15.5, 12.0, 6.5, 2.4))
def _kf(o: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(o, a, v); o.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in sorted(dict(keys).items()): nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None)
def _fin_win(o: Any, wins: list[tuple[int, int]], tf: int) -> None:
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED")
    if len(wins) > 1: SA.set_fcurve_interp(o, "CONSTANT", frames=[w[1] for w in wins[:-1]])
    SA.keyframe_visibility(o, wins, total_frames=tf)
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
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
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
def _finish_fx(nm: str, bm: Any, mats: Any, col: Any, parent: Any, blur: bool = False, recalc: bool = True, shadow: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{nm}")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)): me.materials.append(m)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nm, me); o.parent, o.visible_shadow = parent, shadow
    if not shadow: [setattr(o, a, False) for a in ("visible_diffuse", "visible_glossy", "visible_volume_scatter") if hasattr(o, a)]
    _set_blur(o, blur); col.objects.link(o); return o
def _loft_uv(bm: Any, rings: list[list[Any]], uv_l: Any) -> None:
    nu, nv = len(rings) - 1, len(rings[0])
    for i in range(nu):
        u0, u1 = i / float(max(1, nu)), (i + 1) / float(max(1, nu))
        for j in range(nv):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1])); f.smooth = True
            for lp, uv in zip(f.loops, ((u0, j / float(nv)), (u1, j / float(nv)), (u1, (j + 1) / float(nv)), (u0, (j + 1) / float(nv)))): lp[uv_l].uv = uv
def _puff_bm(us: int, vs: int, amp: float, seed: int) -> Any:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=us, v_segments=vs, radius=1.0)
    for v in bm.verts: v.co = v.co * (1.0 + amp * math.sin(3.2 * v.co.x + 2.5 * v.co.z + seed * 1.9) + 0.72 * amp * math.cos(4.0 * v.co.y - 3.1 * v.co.x + seed))
    for f in bm.faces: f.smooth = True
    return bm
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float) -> bpy.types.Object:
    """Satin black DLC slide + sleek dark machined steel shooting bench rest grounded flush on Z=0.0."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s, rz in (((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0, 0.0, z_mag - 0.048), (0.028, 0.038, 0.058), 0.0), *(((0.130 * math.cos(math.radians(d)), 0.130 * math.sin(math.radians(d)), 0.011), (0.21, 0.026, 0.022), math.radians(d)) for d in (30.0, 150.0, 270.0))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0020, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    prev_f = set(bm.faces)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vp and e.verts[1] in vp], offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True)
    for f in set(bm.faces) - prev_f: f.material_index, f.smooth = 2, False
    for p0, p1, r0, r1, sg, mi in (
        ((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1),
        ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_mag - 0.155), (0.0, 0.0, z_mag - 0.072), 0.016, 0.016, 28, 1),
        ((0.0, 0.0, z_mag - 0.168), (0.0, 0.0, z_mag - 0.145), 0.025, 0.023, 28, 0), ((0.0, 0.0, 0.040), (0.0, 0.0, z_mag - 0.160), 0.023, 0.021, 32, 0),
        ((0.0, 0.0, 0.0), (0.0, 0.0, 0.046), 0.064, 0.046, 36, 0), *(((0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.0), (0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.008), 0.016, 0.014, 20, 2) for d in (30.0, 150.0, 270.0)),
    ):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P17_BallisticRest"); obj = bpy.data.objects.new("Prop_P17_BallisticRest", me)
    for nm, rgb, mt, rg, ns, bs, an in (("Mat_P17_RestBlk", (0.020, 0.022, 0.026, 1.0), 0.86, 0.28, 380.0, 0.04, 0.34), ("Mat_P17_RestSS", (0.58, 0.61, 0.65, 1.0), 0.96, 0.19, 260.0, 0.04, 0.34), ("Mat_P17_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0)):
        me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _upgrade_bullet_9mm_y(bullet: Any, C: Any) -> None:
    """48-seg brushed copper 9x19mm FMJ (+Y nose at local y=0, body [-L, 0]) + dark oxidized lead base."""
    m_cu, nt = _new_mat("Mat_P17_BulletCopper"); out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), cl=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"]); nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008; nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_mat(bpy.data.materials.new("Mat_P17_BulletLeadBase"), bullet, (0.010, 0.010, 0.012, 1.0), 0.0, 0.95, 280.0, 0.14, 0.0)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.990 * L, 0.30 * R, 1, False), (-0.990 * L, 0.62 * R, 1, False), (-0.990 * L, 0.76 * R, 1, False), (-0.993 * L, 0.77 * R, 0, False), (-1.000 * L, 0.79 * R, 0, False),
            (-1.000 * L, 0.91 * R, 0, False), (-0.993 * L, 0.97 * R, 0, True), (-0.968 * L, 0.996 * R, 0, True), (-0.820 * L, 1.000 * R, 0, True), (-0.675 * L, 1.000 * R, 0, True),
            (-0.665 * L, 0.982 * R, 0, True), (-0.652 * L, 1.000 * R, 0, True), (-0.365 * L, 1.000 * R, 0, True), (-0.348 * L, 0.990 * R, 0, True),
            *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0, True) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.990 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P17_Bullet"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback via C.gun_slide_recoil(f) on all 5 shots + spinning brass casings on brass_casing_1/2 & burst."""
    fire_fs = [int(C.EV[k]) for k in _FIRE_KEYS]
    sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | {f for f0 in fire_fs for f in range(max(1, f0 - 2), min(tf, f0 + 22) + 1)}):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(f0 - 2, f0, fr) * (1.0 - SA.smoothstep(f0 + 6, f0 + 16, fr)) for f0 in fire_fs)), 0.0), "XYZ"))
    objs = [o for o in (gun_root, slide, barrel, trigger) if o is not None]; SA.set_fcurve_interp(objs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(objs, "CONSTANT", frames=[min(tf, f0 + 22) for f0 in fire_fs[:-1]])
    if casing is not None:
        casing.parent = None; casing.matrix_parent_inverse.identity(); casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
        ej = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008))
        wins = [(fire_fs[0] + 3, min(tf, int(C.EV["brass_casing_1"]) + 14)), (fire_fs[1] + 3, min(tf, max(int(C.EV["brass_casing_2"]) + 6, int(C.EV["bullet_cam_2"]) + 2))), *((sf + 3, min(tf, sf + 22)) for sf in fire_fs[2:])]
        for si, (fa, fb) in enumerate(wins):
            vel = Vector((0.38 + 0.03 * (si % 2), -0.14 - 0.01 * (si % 3), 0.92 + 0.03 * (si % 2)))
            for off in range(0, fb - fa + 1):
                t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t
                _kf(casing, fa + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
        _fin_win(casing, wins, tf)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown

def _animate_bullet_and_rim(bullet: Any, col: Any, C: Any, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Animate Hero_P17_Bullet (+Y nose at C.bullet_pos_at(f), rifling spin) + specular rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_bh1, f_ss1, f_s2, f_ent, f_stp = (int(C.EV[k]) for k in ("brick_hit_1", "sandbag_stop_1", "shot2_fire", "bag_entry", "bullet_stop"))
    b_fs = [int(C.EV[k]) for k in ("burst_shot_1", "burst_shot_2", "burst_shot_3")]; spin, p0, smap, vlist = 0.0, C.bullet_pos_at(1.0), {1: 0.0}, []
    for fr in range(1, tf + 1):
        p = C.bullet_pos_at(float(fr)); dx, dy = float(p[0]) - float(p0[0]), float(p[1]) - float(p0[1]); dist = math.hypot(dx, dy)
        if fr > 1 and dist < 0.75 and dy > 0.0: spin += dist * (2.0 * math.pi / 0.14) * (1.0 - 0.85 * SA.smoothstep(float(f_ent), float(f_stp), float(fr)))
        p0, smap[fr] = p, spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    breaks = sorted({1, max(1, f_ss1 - 19), max(1, f_s2 - 1), *[max(1, fb - 1) for fb in b_fs], *[min(tf, fb + 14) for fb in b_fs]})
    dense = [(1, f_bh1 + 4), (f_ss1 - 19, f_ss1 + 8), (f_s2 - 2, int(C.EV["xray_end"]) + 8), *[(fb - 1, fb + 15) for fb in b_fs]]
    kfs = sorted(set(SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)) | set(breaks))
    trk, prev_q = _empty("VFX_P17_BulletTrackRoot", C.bullet_pos_at(1.0), col), None
    for fr in kfs:
        pos, q = Vector(C.bullet_pos_at(float(fr))), Matrix.Rotation(smap[fr], 3, "Y").to_quaternion()
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); _kf(bullet, fr, location=pos, rotation_quaternion=q); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=breaks)
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    ra, rb, rims = f_s2, int(C.BEATS["4_XRAY_STOP"][1]), []
    for nm, loc, rgb, en in (("Light_P17_BulletWarmRim", (0.14, -0.02, 0.08), (1.00, 0.80, 0.50), 2.4), ("Light_P17_BulletCoolRim", (-0.11, -0.02, 0.09), (0.76, 0.90, 1.00), 1.5)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(45.0)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.08
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, Vector(loc), False, False, True; lo.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        for fr, val in ((1, 0.0), (max(1, ra - 1), 0.0), (ra, en), (rb, en), (min(tf, rb + 1), 0.0), (tf, 0.0)): _kf(ld, fr, energy=val)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, [(ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims

def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 22.0, 0.016, nsc, 5.5)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.2, cl=True), _mr(nt, ns, soot, 0.74, 0.0, 1.0), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.16, 0.001, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.74, (1.0, 0.52, 0.015, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.74, s0, s1), em.inputs["Strength"])
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested amber-gold teardrop muzzle plumes on all 5 shots + sparks + Facing^3.8 Mach cone (f2..96 & f384..536)."""
    fire_fs = [int(C.EV[k]) for k in _FIRE_KEYS]; f_s1, f_bh1, f_s2, f_ent = fire_fs[0], int(C.EV["brick_hit_1"]), fire_fs[1], int(C.EV["bag_entry"])
    fw, sw = [(sf, min(tf, sf + 4)) for sf in fire_fs], [(sf, min(tf, sf + 6)) for sf in fire_fs]
    muz = _empty("VFX_P17_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in fire_fs for f in range(max(1, sf - 1), min(tf, sf + 22) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[min(tf, sf + 22) for sf in fire_fs[:-1]])
    mc, mo = _make_fire_mat("Mat_P17_MuzzleCore", muz, 10.2, 12.0, 0.43, 0.86, 30.0), _make_fire_mat("Mat_P17_MuzzleOuter", muz, 9.5, 11.2, 0.46, 0.64, 38.0)
    flashes: list[bpy.types.Object] = []
    for i, (nm, off, rx, ry, rz, tb, ph, mt) in enumerate((("VFX_P17_MuzzleCore", 0.015, 0.013, 0.017, 0.013, 0.16, 0.4, mc), ("VFX_P17_MuzzleJet", 0.025, 0.018, 0.024, 0.018, 0.15, 2.1, mo), ("VFX_P17_MuzzleSideFlare", 0.010, 0.022, 0.013, 0.022, 0.18, 4.2, mo))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr_n = 1.0 + tb * (0.48 * math.sin(3.0 * ang + 3.4 * uy + ph) + 0.32 * math.cos(5.0 * ang - 4.6 * uy + ph)); env = 0.42 + 0.62 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8)
            v.co = Vector((rx * ux * env * tr_n, off + ry * uy, rz * uz * env * tr_n))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for si, sf in enumerate(fire_fs):
            bst = 1.12 if si == 1 else 1.0
            for o_, sc in ((0, 1.05), (1, 1.24), (2, 1.10), (3, 0.64), (4, 0.28)): s = sc * bst * (1.0 + 0.03 * i); _kf(fl, sf + o_, scale=Vector((s * 0.96, s * (1.08 if si == 1 else 1.0), s * 0.96)))
        _fin_win(fl, fw, tf); flashes.append(fl)
    ld = bpy.data.lights.new("Light_P17_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.34, 0.02), 0.05, 0.0
    ml = bpy.data.objects.new("Light_P17_MuzzleFlash", ld); ml.parent, ml.location, ml.visible_glossy = muz, Vector((0.0, 0.032, 0.006)), False; col.objects.link(ml)
    lk = [(1, 0.0), (tf, 0.0)] + [p for si, sf in enumerate(fire_fs) for g in (1.14 if si == 1 else 1.0,) for p in ((max(1, sf - 1), 0.0), (sf, 300.0 * g), (sf + 1, 345.0 * g), (sf + 2, 240.0 * g), (sf + 3, 110.0 * g), (sf + 4, 45.0 * g), (sf + 5, 0.0))]
    for fr, en in sorted(dict(lk).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(ml, fw, total_frames=tf)
    m_sp, nts = _new_mat("Mat_P17_MuzzleSpark"); os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 11.5; nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.24, 0.004, 1.0), (1.0, 0.62, 0.025, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 1.2, cl=True), mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"], False)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00072; _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P17_MuzzleSpark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in fire_fs:
            for o_, sc in ((0, 0.72), (1, 1.0), (4, 0.72), (6, 0.30)): _kf(sp, sf + o_, location=(p1 + vel * max(0.0, (o_ - 1) / float(fps)) if o_ >= 1 else p1 * 0.45), scale=Vector((sc, sc, sc)))
        _fin_win(sp, sw, tf); sparks.append(sp)
    mc_mat, ntm = _new_mat("Mat_P17_MachCone"); om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]; _kf_val(fdm, [(1, 0.0), (f_s1, 0.85), (f_s1 + 4, 1.0), (f_bh1 - 3, 1.0), (f_bh1 + 1, 0.0), (f_s2 - 1, 0.0), (f_s2 + 2, 0.90), (f_s2 + 6, 1.0), (f_ent - 4, 1.0), (f_ent + 1, 0.0)], ntm)
    L = float(getattr(C, "BULLET_LEN", 0.0155)); y_fr, y_bk = -L - 0.0015, -L - 0.098  # Behind bullet [-L, 0]: 0.0 veil over body, apex at nose (0.0)
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.13, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.6; ntm.links.new(alf, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in ((-yv) * 0.325,)], bm.loops.layers.uv.verify()); bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P17_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_s1, f_bh1), (f_s2, f_ent)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach}

def _make_dust_mat(nm: str, root: Any, c0: tuple[float, ...], c1: tuple[float, ...], max_a: float, nsc: float, keys: list[tuple[int, float]]) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, bsdf, tr, mx, fv = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 8.5, 0.08, nsc, 5.0); nt.links.new(_mix(nt, "RGBA", ns, c0, c1), bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value, bsdf.inputs["Metallic"].default_value = 0.95, 0.0; _kf_val(fv, keys, nt)
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.05
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.1, cl=True), _mr(nt, ns, 0.34, 0.78, 0.0, 1.0), cl=True), _math(nt, "MULTIPLY", fv.outputs[0], max_a, cl=True), cl=True)
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat

def _build_impact_vfx(col: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """Feathered terracotta dust & grounded crumbs (brick hits) + directional tan sand spray/plumes/jute strips (bag hits)."""
    bh = [int(C.EV[k]) for k in ("brick_hit_1", "brick_hit_2", "brick_hit_3", "brick_shatter")]; bx, by, bz, z_bench = *(float(v) for v in C.BRICK_HIT_POS), float(getattr(C, "Z_BENCH", 0.860))
    pools = (("A", [(bh[0], bh[0] + 46, (bx, by - 0.004, bz), 1.0), (bh[2], min(tf, 378), (bx - 0.026, by - 0.004, bz - 0.016), 1.15)]),
             ("B", [(bh[1], bh[3] - 2, (bx + 0.024, by - 0.004, bz + 0.016), 1.08), (bh[3], min(tf, 378), (bx, by - 0.004, bz), 1.48)]))
    m_chip, ntc = _new_mat("Mat_P17_BrickChip"); oc, bc, tcc, bmpc = (ntc.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    nsc = _noise(ntc, tcc.outputs["Object"], 180.0, 7.0, 0.68).outputs["Fac"]; ntc.links.new(_mix(ntc, "RGBA", nsc, (0.052, 0.012, 0.004, 1.0), (0.082, 0.021, 0.008, 1.0)), bc.inputs["Base Color"])
    bc.inputs["Roughness"].default_value, bc.inputs["Metallic"].default_value, bmpc.inputs["Strength"].default_value, bmpc.inputs["Distance"].default_value = 0.90, 0.0, 0.45, 0.0018
    if "Specular IOR Level" in bc.inputs: bc.inputs["Specular IOR Level"].default_value = 0.05
    ntc.links.new(nsc, bmpc.inputs["Height"]); ntc.links.new(bmpc.outputs["Normal"], bc.inputs["Normal"]); ntc.links.new(bc.outputs["BSDF"], oc.inputs["Surface"])
    brick_puffs, brick_chips, roots = [], [], []
    for pid, evs in pools:
        rt = _empty(f"VFX_P17_BrickPool_{pid}", (bx, by, bz), col); roots.append(rt); wins = [(fa, fb) for fa, fb, _, _ in evs]
        md = _make_dust_mat(f"Mat_P17_BrickDust_{pid}", rt, (0.30, 0.085, 0.036, 1.0), (0.48, 0.175, 0.085, 1.0), 0.15, 13.0, [(1, 0.0), (tf, 0.0)] + [p for fa, fb, _, _ in evs for p in ((max(1, fa - 1), 0.0), (fa, 0.85), (fa + 3, 1.0), (min(fb, fa + 14), 0.72), (fb, 0.0))])
        for j, (ox, oz, vx, vy, vz, r0, r1) in enumerate(((0.072, 0.072, 0.24, -0.22, 0.30, 0.034, 0.130), (0.098, 0.095, 0.36, -0.18, 0.38, 0.030, 0.120), (0.058, 0.105, 0.16, -0.16, 0.42, 0.028, 0.115), (0.110, 0.052, 0.34, -0.20, 0.22, 0.026, 0.110))):
            pf = _finish_fx(f"VFX_P17_BrickDust_{pid}_{j}", _puff_bm(20, 14, 0.26, j), md, col, None)
            for fa, fb, pos, sc_m in evs:
                p0, span = Vector(pos) + Vector((ox, -0.014, oz)), fb - fa
                for step in sorted(set(range(0, span + 1, 3)) | {span}): t, u = step / float(fps), step / float(max(1, span)); r = (r0 + (r1 - r0) * (1.0 - (1.0 - u) ** 2.2)) * sc_m; _kf(pf, fa + step, location=p0 + Vector((vx * t * sc_m, vy * t * sc_m, vz * t * sc_m)), scale=Vector((r, r * 0.85, r)))
            _fin_win(pf, wins, tf); brick_puffs.append(pf)
        for ci, (cr, vx, vy, vz, wx, wy, wz, ph) in enumerate(_BRICK_CHIPS):
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cr)
            for vi, v in enumerate(bm.verts): m = 0.68 + 0.42 * abs(math.sin(vi * 2.17 + ph)); v.co = Vector((v.co.x * m * 1.12, v.co.y * m * 0.72, v.co.z * m * 0.65))
            ch = _finish_fx(f"VFX_P17_BrickChip_{pid}_{ci:02d}", bm, m_chip, col, None, blur=True, shadow=True)
            for fa, fb, pos, sc_m in evs:
                p0, sp, span, landed, cs, dt0 = Vector(pos) + Vector((0.024 * math.cos(ph), -0.012, 0.024 * math.sin(ph))), 0.78 + 0.28 * sc_m, fb - fa, None, min(1.05, sc_m), 0.020 + 0.012 * (ci % 4)
                for step in sorted(set(range(0, span + 1, 2)) | {span}):
                    t = step / float(fps) + dt0; p = p0 + Vector((vx * sp * t, vy * sp * t, vz * sp * t - 4.905 * t * t))
                    fl_z = (z_bench + cr * 0.55) if (-1.32 <= p.x <= 1.02 and 0.205 <= p.y <= 0.855) else max(0.015, cr * 0.55)
                    if p.z <= fl_z and landed is None: landed = Vector((p.x, p.y, fl_z))
                    _kf(ch, fa + step, location=(landed if landed is not None else Vector((p.x, p.y, max(fl_z, p.z)))), rotation_euler=(Euler((0.0, 0.0, ph), "XYZ") if landed is not None else Euler((ph + wx * t, -ph + wy * t, wz * t), "XYZ")), scale=Vector((cs, cs, cs)))
            _fin_win(ch, wins, tf); brick_chips.append(ch)
    sb_fs = [int(C.EV[k]) for k in ("sandbag_stop_1", "burst_shot_1", "burst_shot_2", "burst_shot_3")]; sb_wins = [(sb_fs[0], sb_fs[0] + 34), (sb_fs[1], sb_fs[1] + 24), (sb_fs[2], sb_fs[2] + 24), (sb_fs[3], min(tf, sb_fs[3] + 32))]
    sb_rt = _empty("VFX_P17_BurlapRoot", C.BAG_HOLE_POS, col); roots.append(sb_rt); burlap_puffs, burlap_fibers, bh_v = [], [], Vector(C.BAG_HOLE_POS) + Vector((0.0, -0.014, 0.0))
    m_bp = _make_dust_mat("Mat_P17_BurlapPuff", sb_rt, (0.72, 0.58, 0.34, 1.0), (0.92, 0.80, 0.56, 1.0), 0.17, 15.0, [(1, 0.0), (tf, 0.0)] + [p for fa, fb in sb_wins for p in ((max(1, fa - 1), 0.0), (fa, 0.88), (fa + 2, 1.0), (min(fb, fa + 12), 0.72), (fb, 0.0))])
    m_bf = _simple_mat(bpy.data.materials.new("Mat_P17_BurlapFiber"), sb_rt, (0.24, 0.16, 0.082, 1.0), 0.0, 0.92, 240.0, 0.24, 0.0)
    m_sg, ntsg = _new_mat("Mat_P17_SandSprayGrain"); osg, bsg, oig, tcsg, bmsg = (ntsg.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeObjectInfo", "ShaderNodeTexCoord", "ShaderNodeBump"))
    tcsg.object = sb_rt; ntsg.links.new(_mix(ntsg, "RGBA", oig.outputs["Random"], (0.56, 0.44, 0.24, 1.0), (0.86, 0.74, 0.48, 1.0)), bsg.inputs["Base Color"]); bsg.inputs["Roughness"].default_value, bsg.inputs["Metallic"].default_value, bmsg.inputs["Strength"].default_value, bmsg.inputs["Distance"].default_value = 0.58, 0.0, 0.18, 0.0002
    if "Specular IOR Level" in bsg.inputs: bsg.inputs["Specular IOR Level"].default_value = 0.36
    ntsg.links.new(_noise(ntsg, tcsg.outputs["Object"], 320.0, 5.0, 0.58).outputs["Fac"], bmsg.inputs["Height"]); ntsg.links.new(bmsg.outputs["Normal"], bsg.inputs["Normal"]); ntsg.links.new(bsg.outputs["BSDF"], osg.inputs["Surface"])
    for j, (ox, oz, vx, vy, vz, r0, r1) in enumerate(((0.036, 0.030, 0.18, -0.22, 0.20, 0.036, 0.132), (-0.042, 0.038, -0.20, -0.20, 0.24, 0.034, 0.124), (0.018, 0.058, 0.12, -0.18, 0.28, 0.030, 0.118), (0.064, -0.012, 0.22, -0.24, 0.10, 0.028, 0.110), (-0.054, -0.008, -0.20, -0.22, 0.14, 0.028, 0.108))):
        pf = _finish_fx(f"VFX_P17_BurlapPuff_{j}", _puff_bm(18, 12, 0.24, j + 7), m_bp, col, None)
        for wi, (fa, fb) in enumerate(sb_wins):
            sc_m, span = (0.74 if wi == 0 else (0.90 + 0.12 * wi)), fb - fa
            for step in sorted(set(range(0, span + 1, 2)) | {span}): t, u = step / float(fps), step / float(max(1, span)); r = (r0 + (r1 - r0) * (1.0 - (1.0 - u) ** 2.1)) * sc_m; _kf(pf, fa + step, location=bh_v + Vector((ox + vx * t * sc_m, vy * t * sc_m, oz + vz * t * sc_m)), scale=Vector((r, r * 0.88, r)))
        _fin_win(pf, sb_wins, tf); burlap_puffs.append(pf)
    _w_cfg = ((0.62, 0.85, 0.018, 0.0), (0.88, 0.96, 0.022, 0.35), (1.05, 1.04, 0.026, 1.15), (1.18, 1.12, 0.030, 2.05))
    for fi in range(6):
        ang, bm = 1.05 * fi + 0.4, bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0022 + 0.00035 * (fi % 3))
        for vi, v in enumerate(bm.verts): s = 0.72 + 0.36 * abs(math.sin(vi * 2.1 + fi)); v.co = Vector((v.co.x * s * 1.35, v.co.y * s * 0.38, v.co.z * s * 0.95))
        fk = _finish_fx(f"VFX_P17_BurlapFleck_{fi:02d}", bm, m_bf, col, None, blur=False, shadow=False)
        for wi, (fa, fb) in enumerate(sb_wins):
            m, sc_f, r_st, rot = _w_cfg[wi]; a_w, span = ang + rot, fb - fa; vr = Vector(((0.45 + 0.18 * (fi % 3)) * math.cos(a_w), -0.48 - 0.14 * (fi % 2), (0.42 + 0.16 * (fi % 3)) * math.sin(a_w) + 0.25))
            for step in sorted(set(range(0, span + 1, 2)) | {span}): t = step / float(fps); d = (1.0 - math.exp(-4.0 * t)) / 4.0; p = bh_v + vr.normalized() * (r_st + 0.008 * (fi % 3)) + vr * (m * d) + Vector((0.0, 0.0, -2.6 * t * t)); _kf(fk, fa + step, location=Vector((p.x, p.y, max(z_bench + 0.005, p.z))), rotation_euler=Euler((fi + 8.5 * t, -fi + 7.0 * t, 9.5 * t), "XYZ"), scale=Vector((sc_f, sc_f, sc_f)))
        _fin_win(fk, sb_wins, tf); burlap_fibers.append(fk)
    for si in range(44):
        h1, h2, h3 = (math.sin(si * 12.9898 + 1.3) * 43758.5453) % 1.0, (math.sin(si * 78.233 + 2.7) * 24634.6345) % 1.0, (math.sin(si * 39.425 + 4.1) * 19532.3127) % 1.0
        bm_s = bmesh.new(); bmesh.ops.create_icosphere(bm_s, subdivisions=1, radius=0.00072 + 0.00042 * h1)
        for vi, v in enumerate(bm_s.verts): k = 0.78 + 0.30 * abs(math.sin(vi * 1.9 + si * 0.73)); v.co = Vector((v.co.x * k * (0.86 + 0.34 * h2), v.co.y * k * (0.82 + 0.32 * h3), v.co.z * k * (0.84 + 0.32 * h1)))
        for f in bm_s.faces: f.smooth = False
        sp_o = _finish_fx(f"VFX_P17_SandGrain_{si:02d}", bm_s, m_sg, col, None, blur=(si % 5 == 0), shadow=False)
        for wi, (fa, fb) in enumerate(sb_wins):
            m, sc_s, r_st, rot = _w_cfg[wi]; span, a_w, el = fb - fa, si * 2.39996 + rot + 0.45 * h2, -0.32 + 1.15 * h3; spd = (0.36 + 0.56 * h1) * (0.72 if si % 5 == 0 else 1.0)
            vr = Vector((spd * math.cos(a_w) * (0.65 + 0.55 * abs(math.cos(el))), -(0.32 + 0.52 * h2), spd * math.sin(a_w) * 0.85 + 0.35 * el + 0.22)); p_off, dt0 = Vector(((0.010 + 0.036 * h3) * math.cos(a_w + 0.3), -0.008 - 0.026 * h1, (0.010 + 0.034 * h2) * math.sin(a_w - 0.2))), 0.010 + 0.075 * ((h1 + h2 + 0.27 * wi) % 1.0)
            for step in sorted(set(range(0, span + 1, 2)) | {span}): t = step / float(fps) + dt0; d = (1.0 - math.exp(-3.4 * t)) / 3.4; p = bh_v + p_off + vr * (m * d) + Vector((0.0, 0.0, -3.8 * t * t)); fl_z = (z_bench + 0.003) if (-1.32 <= p.x <= 1.02 and 0.205 <= p.y <= 0.855) else 0.015; _kf(sp_o, fa + step, location=Vector((p.x, p.y, max(fl_z, p.z))), rotation_euler=Euler((h1 * 6.28 + 5.0 * t, h2 * 6.28 - 4.0 * t, h3 * 6.28 + 6.0 * t), "XYZ"), scale=Vector((sc_s, sc_s, sc_s)))
        _fin_win(sp_o, sb_wins, tf); burlap_fibers.append(sp_o)
    return {"brick_dust_puffs": brick_puffs, "brick_chips": brick_chips, "burlap_puffs": burlap_puffs, "burlap_fibers": burlap_fibers, "impact_roots": roots}
def build_gun_and_vfx(scene: Any, col: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, grounded CNC steel bench rest, Hero_P17_Bullet & muzzle/Mach/impact VFX."""
    _ = env_root
    if C is None: import p17_contract as C  # noqa: PLC0415
    fps, tf, fx_col, glock_pos, rot_z = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection), tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z)); glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P17_Bullet", bpy.data.meshes.new("Mesh_Hero_P17_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P17_Bullet"
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None: sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE)); gun_meshes.append(rest_obj); crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    _upgrade_bullet_9mm_y(bullet, C); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf); mm, imp = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_impact_vfx(fx_col, C, fps, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **imp}
