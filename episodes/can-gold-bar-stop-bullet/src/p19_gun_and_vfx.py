"""p19_gun_and_vfx.py — S3-19 GOYAL S MO Glock 9mm, Mushrooming 9mm FMJ, Muzzle/Mach/Rewind & 24k Gold Shavings (<= 345L)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, studio_animation as SA, studio_bullet_cinema as SBC  # noqa: E402
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
# 14 radial curling 24k gold micro-shavings (ZERO steel sparks!): (ang_deg, len, wid, r_vel, y_back, z_boost, curl, phase)
_GOLD_SHAVINGS = (
    (12.0, 0.0115, 0.0020, 0.24, -0.14, 0.16, 2.3, 0.2), (38.0, 0.0095, 0.0017, 0.28, -0.18, 0.22, 2.6, 1.1), (66.0, 0.0125, 0.0022, 0.21, -0.11, 0.26, 2.1, 2.0), (94.0, 0.0085, 0.0015, 0.26, -0.16, 0.28, 2.8, 2.9),
    (122.0, 0.0110, 0.0019, 0.23, -0.13, 0.24, 2.4, 3.7), (148.0, 0.0130, 0.0023, 0.27, -0.17, 0.18, 2.0, 4.5), (176.0, 0.0090, 0.0016, 0.22, -0.15, 0.10, 2.7, 5.2), (204.0, 0.0120, 0.0021, 0.25, -0.12, 0.06, 2.2, 0.7),
    (232.0, 0.0080, 0.0014, 0.29, -0.19, 0.04, 2.9, 1.6), (258.0, 0.0105, 0.0018, 0.20, -0.10, 0.02, 2.5, 2.4), (284.0, 0.0118, 0.0021, 0.24, -0.14, 0.05, 2.1, 3.3), (310.0, 0.0092, 0.0016, 0.27, -0.16, 0.08, 2.6, 4.1),
    (334.0, 0.0128, 0.0022, 0.22, -0.12, 0.12, 2.3, 4.9), (352.0, 0.0088, 0.0015, 0.25, -0.15, 0.14, 2.7, 5.8),
)

def _kf(o: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(o, a, v); o.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in sorted(dict(keys).items()): nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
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
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float, z_table: float) -> bpy.types.Object:
    """Satin DLC slide + machined-steel ballistic test-bench rest grounded flush on Z_TABLE_TOP (zero float)."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s in (((0.0, 0.0, z_table + 0.008), (0.116, 0.140, 0.016)), ((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020)), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh)), ((0.0165, 0.0, jcz), (0.010, 0.052, jh))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        for f in list(bm.faces):
            if all(v in vp for v in f.verts): f.material_index, f.smooth = 2, False
    cyls = (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_table + 0.014), (0.0, 0.0, z_table + 0.025), 0.025, 0.021, 32, 0), ((0.0, 0.0, z_table + 0.021), (0.0, 0.0, z_mag - 0.016), 0.0155, 0.0155, 28, 1), *[((bx, by, z_table + 0.015), (bx, by, z_table + 0.021), 0.0052, 0.0048, 6, 1) for bx in (-0.044, 0.044) for by in (-0.056, 0.056)])
    for p0, p1, r0, r1, sg, mi in cyls:
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P19_BallisticRest"); obj = bpy.data.objects.new("Prop_P19_BallisticRest", me)
    for nm, rgb, mt, rg, ns, bs, an in (("Mat_P19_RestSteel", (0.022, 0.025, 0.030, 1.0), 0.88, 0.26, 380.0, 0.04, 0.36), ("Mat_P19_RestSS", (0.60, 0.63, 0.68, 1.0), 0.96, 0.18, 260.0, 0.04, 0.36), ("Mat_P19_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0)):
        me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback via C.gun_slide_recoil(f) on f2 + spinning brass casing ejection (f5..78, striking bench at f16)."""
    f_s1, f_br, f_b1a, z_tbl = int(C.EV["shot1_fire"]), int(C.EV["brass_casing_1"]), int(C.BEATS["1A_GLOCK_MACRO"][1]), float(getattr(C, "Z_TABLE_TOP", 1.000))
    sl_r, br_r, tr_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (Vector(trigger.location) if trigger else Vector()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = max(0.0, min(1.0, abs(sl) / 0.036)); wk = w ** 0.68
        return sl, 3.0 * wk, -0.0050 * wk, 1.6 * SA.smoothstep(0.003, 0.036, abs(sl))
    for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 30) + 1))):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0012 * (pd / 3.0))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None:
            tw = SA.smoothstep(f_s1 - 1, f_s1, fr) * (1.0 - SA.smoothstep(f_s1 + 6, f_s1 + 16, fr))
            _kf(trigger, fr, location=tr_r + Vector((-0.0030 * tw, 0.0, 0.0005 * tw)), rotation_euler=Euler((0.0, tr_y + math.radians(26.0 * tw), 0.0), "XYZ"))
    SA.set_fcurve_interp([o for o in (gun_root, slide, barrel, trigger) if o is not None], "BEZIER", handle_type="AUTO_CLAMPED")
    if casing is not None:
        casing.parent = None; casing.matrix_parent_inverse.identity(); casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
        f_ej, z_rest, ej = f_s1 + 3, z_tbl + 0.0048, Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008))
        t_hit, g_ej = max(0.05, (f_br - f_ej) / float(fps)), 15.2; vz0 = (z_rest - ej.z + 0.5 * g_ej * t_hit * t_hit) / t_hit
        for fr in range(f_ej, f_b1a + 1):
            t = (fr - f_ej) / float(fps)
            if fr <= f_br:
                ang = 11.0 * 2.0 * math.pi * t; pos, rot = Vector((ej.x + 0.36 * t, ej.y - 0.12 * t, max(z_rest, ej.z + vz0 * t - 0.5 * g_ej * t * t))), Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ")
            else:
                tb = (fr - f_br) / float(fps); d_r = (1.0 - math.exp(-4.5 * tb)) / 4.5
                bz = max(0.0, 0.58 * tb - 4.905 * tb * tb) if tb < 0.118 else (max(0.0, 0.26 * (tb - 0.118) - 4.905 * ((tb - 0.118) ** 2)) if tb < 0.172 else 0.0)
                pos, rot = Vector((ej.x + 0.36 * t_hit + 0.26 * d_r, ej.y - 0.12 * t_hit - 0.09 * d_r, z_rest + bz)), Euler((math.pi * 0.5, 1.6 * d_r, 0.65 + 0.8 * d_r), "XYZ")
            _kf(casing, fr, location=pos, rotation_euler=rot)
        SA.set_fcurve_interp(casing, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(casing, [(f_ej, f_b1a)], total_frames=tf)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown

def _animate_bullet_and_rim(bullet: Any, trk: Any, sk_mush: Any, rim_lights: list[Any], C: Any, tf: int) -> None:
    """Animate 144-seg ribbed 9mm FMJ (+Y spin -> 0 at 1056, Mushroom key, 1.38x/1.00x hero scale) + X-ray rim balance."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_li, f_rw0, f_rw1, f_si, f_stp = (int(C.EV[k]) for k in ("live_impact", "rewind_start", "rewind_end", "slow_impact", "bullet_stop"))
    spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75:
            if f_si <= fr <= f_stp: spin += dy * (2.0 * math.pi / 0.080) * (max(0.0, 1.0 - SA.smoothstep(float(f_si), float(f_stp), float(fr))) ** 1.5)
            elif fr < f_stp: spin += dy * (2.0 * math.pi / 0.075)
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    breaks, dense = sorted({1, 450, 624}), [(1, 100), (194, 212), (f_li - 2, f_li + 32), (365, 452), (624, f_si + 24), (f_stp - 12, f_stp + 8)]
    kfs = sorted(set(SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=dense)) | set(breaks))
    prev_q = None
    for fr in kfs:
        pos, q = Vector(C.bullet_pos_at(float(fr))), Matrix.Rotation(smap[fr], 3, "Y").to_quaternion()
        sc = float(C.bullet_hero_scale_at(float(fr)))
        if f_li - 1 <= fr <= f_li + 12: pos.y += 0.0038 * SA.smoothstep(float(f_li - 1), float(f_li), float(fr)) * (1.0 - SA.smoothstep(float(f_li), float(f_li + 10), float(fr)))
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); _kf(bullet, fr, location=pos, rotation_quaternion=q, scale=Vector((sc, sc, sc))); _kf(trk, fr, location=pos)
        if sk_mush is not None:
            bm_v = float(C.bullet_mushroom_at(float(fr)))
            sk_mush.value = (0.28 * SA.smoothstep(float(f_li - 1), float(f_li), float(fr)) + 0.72 * bm_v) if (f_li - 1 <= fr <= 306) else ((bm_v ** 1.55) if (f_si <= fr <= f_stp) else bm_v)
            sk_mush.keyframe_insert("value", frame=int(fr))
    targets = [bullet, trk] + ([bullet.data.shape_keys] if bullet.data.shape_keys is not None else [])
    SA.set_fcurve_interp(targets, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=breaks)
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    for lo in rim_lights:
        e0 = float(lo.data.energy)
        for fr, em in ((1, e0), (792, e0), (793, e0 * 0.45), (1134, e0 * 0.45), (1135, e0)): _kf(lo.data, fr, energy=em)
        SA.set_fcurve_interp(lo.data, "CONSTANT", data_paths=("energy",))

def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 20.0, 0.015, nsc, 5.5)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.4, cl=True), _mr(nt, ns, soot, 0.76, 0.0, 1.0), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.24, 0.003, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.76, (1.0, 0.56, 0.018, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.76, s0, s1), em.inputs["Strength"])
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """3 nested +Y-axis smooth amber-gold teardrops + post-flash wispy smoke + animated dissipating Mach slipstream."""
    f_s1, f_bc0, f_li = int(C.EV["shot1_fire"]), 14, int(C.EV["live_impact"])
    muz = _empty("VFX_P19_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 26) + 1))): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED")
    mc, mo = _make_fire_mat("Mat_P19_MuzzleCore", muz, 8.0, 10.0, 0.44, 0.86, 28.0), _make_fire_mat("Mat_P19_MuzzleOuter", muz, 7.0, 8.6, 0.47, 0.62, 34.0)
    flashes: list[bpy.types.Object] = []
    for i, (nm, y0, ln, rx, rz, tb, ph, mt) in enumerate((("VFX_P19_MuzzleCore", 0.000, 0.038, 0.014, 0.014, 0.11, 0.4, mc), ("VFX_P19_MuzzleJet", 0.002, 0.062, 0.020, 0.019, 0.13, 2.1, mo), ("VFX_P19_MuzzleSideFlare", -0.001, 0.026, 0.025, 0.024, 0.14, 4.2, mo))):
        bm, nu, nv = bmesh.new(), 20, 28; uv_l = bm.loops.layers.uv.verify()
        rings = [[bm.verts.new((rx * env * tr_n * math.cos(a), y0 + ln * u, rz * env * tr_n * math.sin(a))) for j in range(nv) for a in (2.0 * math.pi * j / float(nv),) for tr_n in (1.0 + tb * math.sin(math.pi * u) * (0.42 * math.sin(3.0 * a + 3.2 * u + ph) + 0.26 * math.cos(5.0 * a - 4.0 * u + ph)),)] for k in range(1, nu) for u in (k / float(nu),) for env in ((max(0.0, math.sin(math.pi * u)) ** 0.78) * (1.0 - 0.30 * (u ** 1.6)),)]
        _loft_uv(bm, rings, uv_l); c0, c1 = bm.verts.new((0.0, y0, 0.0)), bm.verts.new((0.0, y0 + ln, 0.0))
        for j in range(nv):
            j1 = (j + 1) % nv; bm.faces.new((c0, rings[0][j1], rings[0][j])).smooth = True; bm.faces.new((rings[-1][j], rings[-1][j1], c1)).smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for o_, sc in ((0, 1.12), (1, 1.30), (2, 1.22), (3, 0.72), (4, 0.34), (5, 0.14)): s = sc * (1.0 + 0.04 * i); _kf(fl, f_s1 + o_, scale=Vector((s * 0.96, s * 1.10, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(f_s1, f_s1 + 5)], total_frames=tf); flashes.append(fl)
    ld = bpy.data.lights.new("Light_P19_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.34, 0.015), 0.06, 0.0
    ml = bpy.data.objects.new("Light_P19_MuzzleFlash", ld); ml.parent, ml.location, ml.visible_glossy = muz, Vector((0.0, 0.032, 0.006)), False; col.objects.link(ml)
    for fr, en in ((1, 0.0), (f_s1, 280.0), (f_s1 + 1, 320.0), (f_s1 + 2, 210.0), (f_s1 + 3, 95.0), (f_s1 + 4, 38.0), (f_s1 + 5, 0.0), (tf, 0.0)): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(ml, [(f_s1, f_s1 + 5)], total_frames=tf)
    m_sm, nts = _new_mat("Mat_P19_MuzzleSmoke"); os_, tcs, mps, sps, wvs, bss, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tcs.object = muz; nts.links.new(tcs.outputs["Object"], mps.inputs["Vector"]); nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"])
    for fr, lc in ((f_s1 + 3, (0.0, 0.0, 0.0)), (18, (0.0, -0.18, -0.06))): mps.inputs["Location"].default_value = lc; mps.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nts, "LINEAR"); _kf_val(wvs, [(1, 0.0), (f_s1 + 2, 0.0), (f_s1 + 4, 0.55), (11, 0.85), (18, 0.0), (tf, 0.0)], nts)
    wisp = _mr(nts, _wn(nts, mps.outputs["Vector"], 16.0, 0.022, 26.0, 5.5), 0.36, 0.80, 0.0, 1.0)
    u_ev = _math(nts, "MULTIPLY", _mr(nts, sps.outputs["X"], 0.0, 0.16, 0.0, 1.0), _mr(nts, sps.outputs["X"], 0.38, 1.0, 1.0, 0.0), cl=True)
    alf_s = _math(nts, "MULTIPLY", _math(nts, "MULTIPLY", _math(nts, "POWER", _math(nts, "MAXIMUM", _abs_ni(nts), 1e-4), 2.3, cl=True), _math(nts, "MULTIPLY", wisp, u_ev, cl=True), cl=True), _math(nts, "MULTIPLY", wvs.outputs[0], 0.22, cl=True), cl=True)
    bss.inputs["Roughness"].default_value = 0.94; nts.links.new(_mix(nts, "RGBA", wisp, (0.24, 0.27, 0.32, 1.0), (0.48, 0.51, 0.56, 1.0)), bss.inputs["Base Color"])
    nts.links.new(alf_s, mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(bss.outputs["BSDF"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"])
    smokes: list[bpy.types.Object] = []
    for nm, ln, r0, r1, dx, dz, ph in (("VFX_P19_MuzzleSmokeMain", 0.15, 0.007, 0.036, 0.010, 0.028, 0.6), ("VFX_P19_MuzzleSmokeWisp", 0.11, 0.005, 0.026, -0.014, 0.036, 2.8)):
        bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((dx * u + ru * lb * math.cos(a), 0.008 + ln * u, dz * (u ** 1.2) + ru * lb * math.sin(a))) for j in range(18) for a in (2.0 * math.pi * j / 18.0,) for lb in (1.0 + 0.16 * math.sin(math.pi * u) * math.sin(3.0 * a + 4.2 * u + ph),)] for i in range(22) for u in (i / 21.0,) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], bm.loops.layers.uv.verify())
        so = _finish_fx(nm, bm, m_sm, col, muz)
        for fr, sc in ((f_s1 + 3, 0.55), (f_s1 + 6, 1.05), (14, 1.32), (18, 1.48)): _kf(so, fr, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, [(f_s1 + 3, 18)], total_frames=tf); smokes.append(so)
    mc_mat, ntm = _new_mat("Mat_P19_MachCone"); om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]; _kf_val(fdm, [(1, 0.0), (f_bc0 - 1, 0.0), (f_bc0 + 6, 1.0), (f_li - 5, 1.0), (f_li, 0.0), (tf, 0.0)], ntm)
    L, R = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)); y_fr, y_bk = -1.38 * L - 0.0025, -1.38 * L - 0.095
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf_m = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.075, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.4; ntm.links.new(alf_m, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in ((-yv) * 0.325,)], bm.loops.layers.uv.verify()); bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P19_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_bc0, f_li)], total_frames=tf)
    # Animated domain-warped dissipating slipstream vapor (ZERO rigid static white plastic ribbon!)
    wk_mat, ntw = _new_mat("Mat_P19_RiflingWake"); ow, tcw, mpw, spw, emw, trw, mxw, fdw = (ntw.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    ntw.links.new(tcw.outputs["UV"], spw.inputs["Vector"]); ntw.links.new(tcw.outputs["UV"], mpw.inputs["Vector"]); mpw.inputs["Scale"].default_value = (4.5, 2.2, 1.0)
    for fr, lx in ((f_bc0, 0.0), (f_li, -9.5)): mpw.inputs["Location"].default_value = (lx, 0.0, 0.0); mpw.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(ntw, "LINEAR"); _kf_val(fdw, [(1, 0.0), (f_bc0 - 1, 0.0), (f_bc0 + 6, 1.0), (f_li - 6, 1.0), (f_li, 0.0), (tf, 0.0)], ntw)
    w_wisp = _mr(ntw, _wn(ntw, mpw.outputs["Vector"], 3.2, 0.42, 7.5, 5.0), 0.36, 0.78, 0.0, 1.0)
    w_ax = _math(ntw, "MULTIPLY", _mr(ntw, spw.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(ntw, spw.outputs["X"], 0.18, 0.88, 1.0, 0.0), cl=True)
    w_alf = _math(ntw, "MULTIPLY", _math(ntw, "POWER", _math(ntw, "MAXIMUM", _abs_ni(ntw), 1e-4), 2.4, cl=True), _math(ntw, "MULTIPLY", _math(ntw, "MULTIPLY", w_ax, w_wisp, cl=True), _math(ntw, "MULTIPLY", fdw.outputs[0], 0.068, cl=True), cl=True), cl=True)
    emw.inputs["Color"].default_value, emw.inputs["Strength"].default_value = (0.94, 0.90, 0.84, 1.0), 1.65; ntw.links.new(w_alf, mxw.inputs["Fac"]); ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1]); ntw.links.new(emw.outputs["Emission"], mxw.inputs[2]); _out_bp(ntw, ow, mxw.outputs["Shader"], False)
    bm_w = bmesh.new(); uv_w = bm_w.loops.layers.uv.verify()
    for ph in (0.0, math.pi):
        _loft_uv(bm_w, [[bm_w.verts.new((rad * math.cos(th) + tr_r * math.cos(a), yv, rad * math.sin(th) + tr_r * math.sin(a))) for j in range(8) for a in (2.0 * math.pi * j / 8.0,)] for iu in range(32) for u in (iu / 31.0,) for yv, rad, th, tr_r in ((-1.38 * L - 0.005 - 0.088 * u, R * (0.92 + 2.4 * u), ph + 2.2 * 2.0 * math.pi * u, 0.0012 * (1.0 + 2.4 * u)),)], uv_w)
    wake = _finish_fx("VFX_P19_RiflingWake", bm_w, wk_mat, col, trk, blur=True, recalc=True)
    for fr in (f_bc0, (f_bc0 + f_li) // 2, f_li): _kf(wake, fr, rotation_euler=Euler((0.0, 2.0 * math.pi * 11.0 * ((fr - f_bc0) / float(max(1, f_li - f_bc0))), 0.0), "XYZ"))
    SA.set_fcurve_interp(wake, "LINEAR"); SA.keyframe_visibility(wake, [(f_bc0, f_li)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_smoke": smokes, "mach_cone": mach, "rifling_wake": wake}

def _build_rewind_and_gold_shavings(col: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """Feathered rewind rings (f372..446), 14 chunky 3D gold spall droplets & feathered molten amber f636 impact flash + streaks."""
    f_rw0, f_rw1, f_li, f_si, f_b4a = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.EV["live_impact"]), int(C.EV["slow_impact"]), int(C.BEATS["4A_CLAY_CRATER_PEEL"][1])
    y_fr, z_ln, z_tbl = float(C.Y_BAR_FRONT), float(C.Z_LINE), float(getattr(C, "Z_TABLE_TOP", 1.000))
    m_rw, nt = _new_mat("Mat_P19_RewindCyanRing"); out, lw, em, tr, mx, fd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value = 0.44; _kf_val(fd, [(1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 1.0), (f_rw1 + 4, 1.0), (f_rw1 + 9, 0.0), (tf, 0.0)], nt)
    fres = _mix(nt, "FLOAT", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.0, cl=True), 0.16, 1.0)
    nt.links.new(_mix(nt, "RGBA", fres, (0.98, 0.86, 0.62, 1.0), (1.0, 0.96, 0.88, 1.0)), em.inputs["Color"]); nt.links.new(_math(nt, "MULTIPLY", _mr(nt, fres, 0.16, 1.0, 2.8, 5.2), fd.outputs[0]), em.inputs["Strength"])
    nt.links.new(_math(nt, "MULTIPLY", fres, _math(nt, "MULTIPLY", fd.outputs[0], 0.24, cl=True), cl=True), mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"], True)
    rw_root, rings_out = _empty("VFX_P19_RewindRoot", (0.0, 0.0, z_ln), col), []
    for i, (fa, fb) in enumerate(((f_rw0, f_rw0 + 32), (f_rw0 + 10, f_rw0 + 42), (f_rw0 + 20, f_rw0 + 52), (f_rw0 + 30, f_rw0 + 62), (f_rw0 + 40, f_rw1 + 6), (f_rw0 + 50, f_rw1 + 9))):
        bm, nu, nv, rm, tr_m = bmesh.new(), 64, 16, 0.028, 0.00145
        grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (2.0 * math.pi * j / float(nv),)] for s in range(nu) for a in (2.0 * math.pi * s / float(nu),)]
        for s in range(nu):
            s1 = (s + 1) % nu
            for j in range(nv): bm.faces.new((grid[s][j], grid[s1][j], grid[s1][(j + 1) % nv], grid[s][(j + 1) % nv])).smooth = True
        ro = _finish_fx(f"VFX_P19_RewindRing_{i:02d}", bm, m_rw, col, rw_root, blur=True, recalc=True)
        for fr in sorted(set(range(fa, fb + 1, 2)) | {fb}):
            u = (fr - fa) / float(max(1, fb - fa)); by = float(C.bullet_pos_at(float(fr))[1])
            y_pos, r_sc = (y_fr - 0.004) + ((by - 0.022) - (y_fr - 0.004)) * u, (0.45 + 0.95 * u) * (1.0 - 0.25 * SA.smoothstep(0.82, 1.0, u))
            _kf(ro, fr, location=Vector((0.0, y_pos, 0.0)), scale=Vector((r_sc, 1.0, r_sc)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(fa, fb)], total_frames=tf); rings_out.append(ro)
    ld_rw = bpy.data.lights.new("Light_P19_RewindCyanRim_Data", type="POINT"); ld_rw.color, ld_rw.shadow_soft_size, ld_rw.energy = (1.0, 0.92, 0.78), 0.045, 0.0
    rl = bpy.data.objects.new("Light_P19_RewindCyanRim", ld_rw); rl.parent, rl.location, rl.visible_glossy = trk, Vector((0.052, -0.042, 0.024)), True; col.objects.link(rl)
    for fr, en in ((1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 18.0), (f_rw1 + 4, 22.0), (f_rw1 + 9, 0.0), (tf, 0.0)): _kf(ld_rw, fr, energy=en)
    SA.set_fcurve_interp(ld_rw, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rl, [(f_rw0, f_rw1 + 8)], total_frames=tf)
    sh_root, (m_au, nta) = _empty("VFX_P19_GoldShavingsRoot", (0.0, y_fr, z_ln), col), _new_mat("Mat_P19_GoldShaving")
    oa, bsa, tca, bmpa = (nta.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump")); tca.object = sh_root
    nsa = _noise(nta, tca.outputs["Object"], 180.0, 6.0, 0.56).outputs["Fac"]; nta.links.new(_mix(nta, "RGBA", nsa, (1.00, 0.78, 0.32, 1.0), (0.95, 0.70, 0.24, 1.0)), bsa.inputs["Base Color"])
    bsa.inputs["Metallic"].default_value = 1.0; nta.links.new(_mr(nta, nsa, 0.2, 0.8, 0.08, 0.16), bsa.inputs["Roughness"])
    if "Anisotropic" in bsa.inputs: bsa.inputs["Anisotropic"].default_value = 0.36
    bmpa.inputs["Strength"].default_value, bmpa.inputs["Distance"].default_value = 0.06, 0.0001; nta.links.new(nsa, bmpa.inputs["Height"]); nta.links.new(bmpa.outputs["Normal"], bsa.inputs["Normal"]); nta.links.new(bsa.outputs["BSDF"], oa.inputs["Surface"])
    shavings, sh_wins = [], [(f_li, 434), (f_si + 2, f_b4a)]  # 14 chunky 3D 24k gold spall droplets (ZERO paper strips!)
    for k, (adeg, ln, wd, rv, ybv, zb, crl, ph) in enumerate(_GOLD_SHAVINGS):
        ang, rad0, bm_g = math.radians(adeg), 0.00125 + 0.00055 * ((k % 4) / 3.0), bmesh.new(); ca, sa = math.cos(ang), math.sin(ang)
        bmesh.ops.create_icosphere(bm_g, subdivisions=2, radius=rad0)
        for v in bm_g.verts:
            lb = 1.0 + 0.24 * math.sin(3.0 * v.co.x / rad0 + ph) * math.cos(2.5 * v.co.z / rad0 - ph) + 0.14 * math.sin(4.0 * v.co.y / rad0 + k)
            v.co = Vector((v.co.x * (1.85 + 0.35 * (k % 2)) * lb, v.co.y * (0.95 + 0.20 * ((k + 1) % 3)) * lb, v.co.z * (0.85 + 0.25 * (k % 3)) * lb))
        [setattr(f, "smooth", True) for f in bm_g.faces]; sh = _finish_fx(f"VFX_P19_GoldShaving_{k:02d}", bm_g, m_au, col, None, blur=True, recalc=True, shadow=True)
        for fr in sorted(set(range(f_li, 367, 3)) | set(range(f_rw0, 435, 4)) | {366, 405, 434}):
            t = min(0.52, max(0.0, ((fr - f_li) / float(fps) + 0.032) if fr <= 366 else (1.0 - SA.smoothstep(392.0, 434.0, float(fr))) * ((366 - f_li) / float(fps) + 0.032)))
            d = (1.0 - math.exp(-5.8 * t)) / 5.8; r_off = 0.0052 + rv * d; z_p = max(z_tbl + 0.002, z_ln + r_off * sa + zb * d - 2.6 * t * t)
            sc = (0.55 + 0.55 * SA.smoothstep(float(f_li), float(f_li + 5), float(fr))) * (1.0 - SA.smoothstep(424.0, 434.0, float(fr)))
            _kf(sh, fr, location=Vector((r_off * ca, y_fr - 0.002 + ybv * d, z_p)), rotation_euler=Euler((ph + 4.8 * t, -ang + 2.4 * t, ang + 3.2 * t), "XYZ"), scale=Vector((sc, sc, sc)))
        for fr in sorted(set(range(f_si + 2, f_b4a + 1, 3)) | {f_si + 2, 688, 690, 692, 722, 724, 726, f_b4a}):
            u = (fr - f_si) / float(max(1, f_b4a - f_si)); e_u = 1.0 - (1.0 - u) ** 1.15; r_off = 0.0076 + (0.068 + 0.056 * ((k % 4) / 3.0)) * e_u; sc = 0.45 + 0.80 * SA.smoothstep(0.0, 0.16, u)
            _kf(sh, fr, location=Vector((r_off * ca, y_fr - 0.003 - (0.042 + 0.058 * ((k % 3) / 2.0)) * e_u, z_ln + r_off * sa + 0.012 * e_u - 0.022 * u * u)), rotation_euler=Euler((ph + 7.2 * u, -ang + 4.8 * u, ang + 5.6 * u), "XYZ"), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sh, "CONSTANT", frames=[434, f_si + 1]); SA.keyframe_visibility(sh, sh_wins, total_frames=tf); shavings.append(sh)
    m_core, bm_ic = _make_fire_mat("Mat_P19_SlowImpactCore", sh_root, 7.6, 11.8, 0.36, 0.88, 44.0), bmesh.new(); bmesh.ops.create_icosphere(bm_ic, subdivisions=3, radius=0.0086)
    for v in bm_ic.verts: lb = 1.0 + 0.24 * math.sin(4.0 * math.atan2(v.co.z, v.co.x)) * math.cos(5.0 * v.co.y * 140.0); v.co = Vector((v.co.x * 1.18 * lb, -abs(v.co.y) * 1.05 - 0.0014, v.co.z * 1.18 * lb))
    ic_o = _finish_fx("VFX_P19_SlowImpactCore", bm_ic, m_core, col, sh_root, blur=True, recalc=True, shadow=False)
    [_kf(ic_o, fr, scale=Vector((sc, sc, sc))) for fr, sc in ((f_si - 1, 0.12), (f_si, 1.24), (f_si + 4, 1.52), (f_si + 11, 0.65), (f_si + 17, 0.08))]
    SA.set_fcurve_interp(ic_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ic_o, [(f_si, f_si + 16)], total_frames=tf)
    m_sp, nt_sp = _new_mat("Mat_P19_ImpactSparkGold"); o_sp, tc_sp, sp_sp, cr_sp, em_sp, tr_sp, mx_sp = (nt_sp.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nt_sp.links.new(tc_sp.outputs["UV"], sp_sp.inputs["Vector"]); u_sp = sp_sp.outputs["X"]
    cr_sp.color_ramp.elements[0].position, cr_sp.color_ramp.elements[0].color = 0.0, (1.0, 0.72, 0.14, 1.0); cr_sp.color_ramp.elements.new(0.42).color = (1.0, 0.44, 0.018, 1.0); cr_sp.color_ramp.elements[-1].position, cr_sp.color_ramp.elements[-1].color = 1.0, (0.98, 0.18, 0.004, 1.0)
    a_sp = _math(nt_sp, "MULTIPLY", _math(nt_sp, "MULTIPLY", _mr(nt_sp, u_sp, 0.0, 0.10, 0.0, 1.0), _mr(nt_sp, u_sp, 0.30, 1.0, 1.0, 0.0), cl=True), _math(nt_sp, "POWER", _math(nt_sp, "MAXIMUM", _abs_ni(nt_sp), 1e-4), 1.25, cl=True), cl=True)
    nt_sp.links.new(u_sp, cr_sp.inputs["Fac"]); nt_sp.links.new(cr_sp.outputs["Color"], em_sp.inputs["Color"]); nt_sp.links.new(_mr(nt_sp, u_sp, 0.0, 1.0, 13.5, 4.2), em_sp.inputs["Strength"]); nt_sp.links.new(a_sp, mx_sp.inputs["Fac"]); nt_sp.links.new(tr_sp.outputs["BSDF"], mx_sp.inputs[1]); nt_sp.links.new(em_sp.outputs["Emission"], mx_sp.inputs[2]); _out_bp(nt_sp, o_sp, mx_sp.outputs["Shader"], False)
    bm_sp = bmesh.new(); uv_sp = bm_sp.loops.layers.uv.verify()
    for k in range(28):
        ang = math.radians(k * (360.0 / 28.0) + 6.5 * math.sin(k * 2.3)); ca, sa = math.cos(ang), math.sin(ang)
        r0, ln_s, y_sp, z_sag = 0.0044 + 0.0032 * (k % 3), 0.0115 + 0.0135 * ((k * 7) % 5) / 4.0, -0.0038 - 0.0095 * ((k + 1) % 3) / 2.0, -0.0022 * ((k % 3) + 1)
        pts = [Vector(((r0 + ln_s * u) * ca, -0.0014 + y_sp * (u ** 1.15), (r0 + ln_s * u) * sa + z_sag * (u ** 2))) for u in (0.0, 0.25, 0.50, 0.75, 1.0)]; rgs = []
        for iu, p in enumerate(pts):
            u = iu / 4.0; rr = 0.00056 * (1.0 - 0.74 * u) * (0.68 + 0.32 * math.sin(math.pi * u))
            t_v = (pts[min(4, iu + 1)] - pts[max(0, iu - 1)]).normalized(); n1 = t_v.cross(Vector((0.0, 1.0, 0.0))); n1 = n1.normalized() if n1.length > 1e-5 else Vector((1.0, 0.0, 0.0)); n2 = t_v.cross(n1).normalized()
            rgs.append([bm_sp.verts.new(p + rr * (math.cos(a) * n1 + math.sin(a) * n2)) for j in range(6) for a in (math.tau * j / 6.0,)])
        _loft_uv(bm_sp, rgs, uv_sp)
    sp_o = _finish_fx("VFX_P19_SlowImpactSparks", bm_sp, m_sp, col, sh_root, blur=True, recalc=True, shadow=False)
    [_kf(sp_o, fr, scale=Vector((sc, sc, sc))) for fr, sc in ((f_si - 1, 0.25), (f_si, 1.32), (f_si + 5, 1.72), (f_si + 14, 2.25), (f_si + 22, 0.12))]
    SA.set_fcurve_interp(sp_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp_o, [(f_si, f_si + 20)], total_frames=tf)
    return {"rewind_root": rw_root, "rewind_rings": rings_out, "rewind_light": rl, "gold_shavings_root": sh_root, "gold_shavings": shavings, "slow_impact_core": ic_o, "slow_sparks": sp_o}

def build_gun_and_vfx(col: Any = None, scene: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO Glock 9mm, SpecStrip, 144-seg ribbed V38 hero bullet, muzzle/Mach/rewind & 24k gold shavings."""
    _ = env_root
    if col is not None and hasattr(col, "render") and hasattr(col, "collection"): scene, col = col, scene
    scene = scene or bpy.context.scene
    if C is None: import p19_contract as C  # noqa: PLC0415
    fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P19_Bullet", bpy.data.meshes.new("Mesh_Hero_P19_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P19_Bullet"
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None:
            sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE), float(getattr(C, "Z_TABLE_TOP", 1.000))); gun_meshes.append(rest_obj)
    spec_strip = SBC.add_v38_gun_spec_strip(gun_col, gun_meshes, glock_pos, float(C.Z_LINE), [(1, 78)], tf, prefix="P19")
    crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    trk = _empty("VFX_P19_BulletTrackRoot", C.bullet_pos_at(1.0), fx_col)
    v38_b = SBC.upgrade_to_v38_hero_bullet(bullet, trk, fx_col, C, axis="+Y", prefix="P19", rim_windows=[(2, 450), (625, 1134)], add_mushroom_sk="Mushroom", centered_y=False)
    sk_mush, rim_lights = v38_b["mushroom_sk"], v38_b["rim_lights"]
    _animate_bullet_and_rim(bullet, trk, sk_mush, rim_lights, C, tf)
    mm, rw_sh = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, tf), _build_rewind_and_gold_shavings(fx_col, trk, C, fps, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_spec_strip": spec_strip, "gun_meshes": gun_meshes, "bullet": bullet, "mushroom_key": sk_mush, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw_sh}
