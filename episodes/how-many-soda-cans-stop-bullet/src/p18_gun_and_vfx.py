"""p18_gun_and_vfx.py — S3-18 GOYAL S MO Glock 9mm, Deforming 9x19mm FMJ, 3-Shell Muzzle, Mach & Rewind Trails (<=350L)."""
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

_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL, _FIRE_KEYS = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0)), ("shot1_fire", "shot2_fire")
_MUZ_SPARKS = (
    (0.018, 0.008, 0.014, 0.009, 0.14, 0.52, 0.24), (0.022, -0.009, 0.018, 0.013, -0.16, 0.58, 0.28), (0.019, 0.011, 0.016, -0.009, 0.18, 0.48, -0.22), (0.024, -0.008, 0.020, -0.011, -0.14, 0.56, -0.24),
    (0.021, 0.013, 0.019, 0.012, 0.21, 0.54, 0.22), (0.020, -0.007, 0.022, 0.008, -0.13, 0.60, 0.18), (0.025, 0.005, 0.024, 0.016, 0.10, 0.66, 0.34), (0.023, -0.012, 0.017, -0.014, -0.22, 0.50, -0.28),
    (0.017, 0.015, 0.015, 0.004, 0.26, 0.46, 0.08), (0.026, -0.004, 0.025, -0.006, -0.09, 0.68, -0.14), (0.019, 0.009, 0.021, -0.015, 0.17, 0.55, -0.30), (0.021, -0.011, 0.023, 0.015, -0.20, 0.62, 0.31),
)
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
    nw, sc, ad = _noise(nt, vec, ws, 3.5, 0.55), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath")
    sc.operation, ad.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", wa
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, ad.inputs[0]); nt.links.new(sc.outputs["Vector"], ad.inputs[1])
    return _noise(nt, ad.outputs["Vector"], ms, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1]); return _math(nt, "ABSOLUTE", d.outputs["Value"], cl=True)
def _out_bp(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf:
        g, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(g.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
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
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34, spec: float | None = None) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    if spec is not None and "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001
    nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float) -> bpy.types.Object:
    """Satin black DLC slide + sleek dark machined CNC steel shooting bench rest grounded flush on Z=0.0."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s, rz in (((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0, 0.0, z_mag - 0.048), (0.028, 0.038, 0.058), 0.0), *(((0.130 * math.cos(math.radians(d)), 0.130 * math.sin(math.radians(d)), 0.011), (0.21, 0.026, 0.022), math.radians(d)) for d in (30.0, 150.0, 270.0))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0020, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        pad_vs = vp | set(bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vp and e.verts[1] in vp], offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True).get("verts", ()))
        for f in list(bm.faces):
            if all(v in pad_vs for v in f.verts): f.material_index, f.smooth = 2, False
    for p0, p1, r0, r1, sg, mi in (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_mag - 0.155), (0.0, 0.0, z_mag - 0.072), 0.016, 0.016, 28, 1), ((0.0, 0.0, z_mag - 0.168), (0.0, 0.0, z_mag - 0.145), 0.025, 0.023, 28, 0), ((0.0, 0.0, 0.040), (0.0, 0.0, z_mag - 0.160), 0.023, 0.021, 32, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.046), 0.064, 0.046, 36, 0), *(((0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.0), (0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.008), 0.016, 0.014, 20, 2) for d in (30.0, 150.0, 270.0))):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P18_BallisticRest"); obj = bpy.data.objects.new("Prop_P18_BallisticRest", me)
    for nm, rgb, mt, rg, ns, bs, an in (("Mat_P18_RestBlk", (0.020, 0.022, 0.026, 1.0), 0.86, 0.28, 380.0, 0.04, 0.34), ("Mat_P18_RestSS", (0.58, 0.61, 0.65, 1.0), 0.96, 0.19, 260.0, 0.04, 0.34), ("Mat_P18_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0)):
        me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _upgrade_bullet_9mm_y(bullet: Any, C: Any, tf: int) -> Any:
    """48-seg brushed copper 9x19mm FMJ (+Y nose) + oxidized lead base + Flatten shape key via C.bullet_flatten_at(f)."""
    m_cu, nt = _new_mat("Mat_P18_BulletCopper")
    out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), cl=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"])
    nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008
    nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_mat(bpy.data.materials.new("Mat_P18_BulletLeadBase"), bullet, (0.010, 0.010, 0.012, 1.0), 0.10, 0.92, 280.0, 0.14, 0.0, spec=0.03)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.990 * L, 0.30 * R, 1, False), (-0.990 * L, 0.62 * R, 1, False), (-0.990 * L, 0.76 * R, 1, False), (-0.993 * L, 0.77 * R, 0, False), (-1.000 * L, 0.79 * R, 0, False), (-1.000 * L, 0.91 * R, 0, False), (-0.993 * L, 0.97 * R, 0, True), (-0.968 * L, 0.996 * R, 0, True), (-0.820 * L, 1.000 * R, 0, True), (-0.675 * L, 1.000 * R, 0, True), (-0.665 * L, 0.982 * R, 0, True), (-0.652 * L, 1.000 * R, 0, True), (-0.365 * L, 1.000 * R, 0, True), (-0.348 * L, 0.990 * R, 0, True), *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0, True) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new()
    rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.990 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P18_Bullet"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free()
    old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)
    bullet.shape_key_add(name="Basis", from_mix=False); sk_flat = bullet.shape_key_add(name="Flatten", from_mix=False)
    for i, v in enumerate(me.vertices):
        vx, vy, vz = float(v.co.x), float(v.co.y), float(v.co.z); t = max(0.0, min(1.0, (vy + L) / L)); r = math.hypot(vx, vz); ang = math.atan2(vz, vx)
        y_new = -0.82 * L + 0.58 * L * (0.12 * t + 0.88 * (1.0 - max(0.0, 1.0 - t) ** 2.35))
        s_r = 1.08 + 0.64 * SA.smoothstep(0.18, 0.82, t) * (1.0 + 0.09 * math.sin(5.0 * ang + 0.7) + 0.05 * math.cos(7.0 * ang - 1.1))
        sk_flat.data[i].co = Vector((vx * s_r, y_new, vz * s_r)) if r > 1e-7 else Vector((0.0, y_new, 0.0))
    f_re, f_stp, f_drp = int(C.EV["can1_reentry"]), int(C.EV["bullet_stop"]), int(C.EV["bullet_drop_floor"])
    for fr in sorted({1, max(1, f_re - 1), f_re, f_stp, f_drp, tf} | set(range(f_re, f_stp + 1, 4))):
        sk_flat.value = float(C.bullet_flatten_at(float(fr))); sk_flat.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp(bullet.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return sk_flat

def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback via C.gun_slide_recoil(f) on Shot 1 (f2) & Shot 2 (f540) + spinning brass at f16 & f554."""
    fire_fs = [int(C.EV[k]) for k in _FIRE_KEYS]
    sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | {f for f0 in fire_fs for f in range(max(1, f0 - 2), min(tf, f0 + 28) + 1)}):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(f0 - 1, f0, fr) * (1.0 - SA.smoothstep(f0 + 6, f0 + 16, fr)) for f0 in fire_fs)), 0.0), "XYZ"))
    objs = [o for o in (gun_root, slide, barrel, trigger) if o is not None]
    SA.set_fcurve_interp(objs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(objs, "CONSTANT", frames=[min(tf, fire_fs[0] + 28)])
    if casing is not None:
        casing.parent = None; casing.matrix_parent_inverse.identity(); casing.scale, casing.rotation_mode, casing.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing, True)
        ej = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008))
        wins = [(fire_fs[0] + 3, min(tf, int(C.EV["brass_casing_1"]) + 14)), (fire_fs[1] + 3, min(tf, max(int(C.EV["brass_casing_2"]) + 6, int(C.EV["bullet_cam_2"]) + 2)))]
        for si, (fa, fb) in enumerate(wins):
            vel = Vector((0.38 + 0.03 * si, -0.14 - 0.01 * si, 0.92 + 0.03 * si))
            for off in range(0, fb - fa + 1):
                t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t
                _kf(casing, fa + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
        _fin_win(casing, wins, tf)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown

def _animate_bullet_and_rim(bullet: Any, col: Any, C: Any, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Animate Hero_P18_Bullet (+Y nose ALWAYS at C.bullet_pos_at(f), incl. Beat 2 Rewind) + glare-free point rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_c1, f_rw0, f_s2, f_re, f_stp, f_drp = (int(C.EV[k]) for k in ("can1_hit", "rewind_start", "shot2_fire", "can1_reentry", "bullet_stop", "bullet_drop_floor"))
    spin, p0, smap, vlist = 0.0, C.bullet_pos_at(1.0), {1: 0.0}, []
    for fr in range(1, tf + 1):
        p = C.bullet_pos_at(float(fr)); dy = float(p[1]) - float(p0[1])
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.14) * (1.0 - 0.90 * SA.smoothstep(float(f_re), float(f_stp), float(fr)) if fr >= f_s2 else 1.0)
        p0, smap[fr] = p, spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    breaks = sorted({1, max(1, f_s2 - 1)}); dense = [(1, 14), (f_c1 - 4, f_c1 + 6), (f_rw0 - 4, f_s2 + 6), (int(C.EV["bullet_cam_2"]) - 2, f_re + 18), (636, 1016), (f_stp - 10, f_drp + 6)]
    kfs = sorted(set(SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=4, dense_windows=dense)) | set(breaks))
    trk, prev_q = _empty("VFX_P18_BulletTrackRoot", C.bullet_pos_at(1.0), col), None
    for fr in kfs:
        pos, q = Vector(C.bullet_pos_at(float(fr))), Matrix.Rotation(smap[fr], 3, "Y").to_quaternion()
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); _kf(bullet, fr, location=pos, rotation_quaternion=q); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=breaks)
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    ra, rb, rims = f_s2, int(C.BEATS["5_CAN11_DEAD_STOP"][1]), []
    ll_b = bpy.data.collections.get("LL_P18_BulletRimOnly") or bpy.data.collections.new("LL_P18_BulletRimOnly")
    if bullet.name not in ll_b.objects: ll_b.objects.link(bullet)
    for nm, loc, rgb, en in (("Light_P18_BulletWarmRim", (0.08, -0.015, 0.055), (1.00, 0.80, 0.48), 1.4), ("Light_P18_BulletCoolRim", (-0.07, -0.015, 0.060), (0.78, 0.90, 1.00), 0.9)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="POINT"); ld.shadow_soft_size, ld.color, ld.energy = 0.008, rgb, 0.0
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, Vector(loc), False, False, True
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_b
        col.objects.link(lo)
        for fr, val in ((1, 0.0), (max(1, ra - 1), 0.0), (ra, en), (rb, en), (min(tf, rb + 1), 0.0), (tf, 0.0)): _kf(ld, fr, energy=val)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, [(ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims
def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 18.0, 0.022, nsc, 5.5)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), 2.2, cl=True), _mr(nt, ns, soot, 0.76, 0.0, 1.0), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.30, 0.006, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.76, (1.0, 0.68, 0.035, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.76, s0, s1), em.inputs["Strength"])
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat

def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested feathered teardrop amber-gold AgX muzzle plumes flush on barrel crown + 12 sparks + Facing^3.8 Mach cone."""
    fire_fs = [int(C.EV[k]) for k in _FIRE_KEYS]; f_s1, f_c1, f_s2, f_re = fire_fs[0], int(C.EV["can1_hit"]), fire_fs[1], int(C.EV["can1_reentry"])
    fw, sw = [(sf, min(tf, sf + 4)) for sf in fire_fs], [(sf, min(tf, sf + 6)) for sf in fire_fs]
    muz = _empty("VFX_P18_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in fire_fs for f in range(max(1, sf - 1), min(tf, sf + 28) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[min(tf, f_s1 + 28)])
    mc, mj, ms = _make_fire_mat("Mat_P18_MuzzleCore", muz, 12.5, 16.0, 0.42, 0.90, 22.0), _make_fire_mat("Mat_P18_MuzzleJet", muz, 10.5, 14.0, 0.45, 0.78, 26.0), _make_fire_mat("Mat_P18_MuzzleSide", muz, 9.5, 12.5, 0.47, 0.66, 30.0)
    flashes: list[bpy.types.Object] = []
    for i, (nm, off, rx, ry, rz, tb, ph, mt) in enumerate((("VFX_P18_MuzzleCore", 0.022, 0.016, 0.026, 0.016, 0.16, 0.4, mc), ("VFX_P18_MuzzleJet", 0.044, 0.026, 0.045, 0.026, 0.22, 2.1, mj), ("VFX_P18_MuzzleSideFlare", 0.016, 0.035, 0.020, 0.035, 0.24, 4.2, ms))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr_n = 1.0 + tb * (0.52 * math.sin(3.0 * ang + 3.8 * uy + ph) + 0.34 * math.cos(5.0 * ang - 5.2 * uy + ph))
            td = (0.28 + 0.92 * math.sin(math.pi * (u01 ** 0.55))) * (1.0 - 0.48 * (u01 ** 1.45))
            v.co = Vector((rx * ux * td * tr_n, max(0.0, off + ry * uy), rz * uz * td * tr_n))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for si, sf in enumerate(fire_fs):
            bst = 1.06 if si == 1 else 1.02
            for o_, sc in ((0, 1.10), (1, 1.22), (2, 1.10), (3, 0.64), (4, 0.26)): s = sc * bst * (1.0 + 0.03 * i); _kf(fl, sf + o_, scale=Vector((s * 0.96, s * 1.04, s * 0.96)))
        _fin_win(fl, fw, tf); flashes.append(fl)
    ld = bpy.data.lights.new("Light_P18_MuzzleFlash_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.42, 0.03), 0.06, 0.0
    ml = bpy.data.objects.new("Light_P18_MuzzleFlash", ld); ml.parent, ml.location, ml.visible_glossy = muz, Vector((0.0, 0.042, 0.008)), False; col.objects.link(ml)
    lk = [(1, 0.0), (tf, 0.0)] + [p for si, sf in enumerate(fire_fs) for g in (1.12 if si == 1 else 1.0,) for p in ((max(1, sf - 1), 0.0), (sf, 340.0 * g), (sf + 1, 380.0 * g), (sf + 2, 265.0 * g), (sf + 3, 120.0 * g), (sf + 4, 48.0 * g), (sf + 5, 0.0))]
    for fr, en in sorted(dict(lk).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(ml, fw, total_frames=tf)
    m_sp, nts = _new_mat("Mat_P18_MuzzleSpark"); os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 14.0; nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.30, 0.005, 1.0), (1.0, 0.72, 0.045, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 1.1, cl=True), mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"], False)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00095; _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P18_MuzzleSpark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in fire_fs:
            for o_, sc in ((0, 0.95), (1, 1.15), (2, 1.0), (4, 0.72), (6, 0.28)): _kf(sp, sf + o_, location=(p1 + vel * (max(0.25, float(o_)) / float(fps))), scale=Vector((sc, sc, sc)))
        _fin_win(sp, sw, tf); sparks.append(sp)
    mc_mat, ntm = _new_mat("Mat_P18_MachCone"); om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]; _kf_val(fdm, [(1, 0.0), (f_s1, 0.85), (f_s1 + 4, 1.0), (f_c1 - 3, 1.0), (f_c1 + 1, 0.0), (f_s2 - 1, 0.0), (f_s2 + 2, 0.90), (f_s2 + 6, 1.0), (f_re - 4, 1.0), (f_re + 1, 0.0)], ntm)
    L = float(getattr(C, "BULLET_LEN", 0.0155)); y_fr, y_bk = -L - 0.0015, -L - 0.098
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.13, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.6; ntm.links.new(alf, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in ((-yv) * 0.325,)], bm.loops.layers.uv.verify()); bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P18_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_s1, f_c1), (f_s2, f_re)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach}

def _build_rewind_rings(col: Any, trk: Any, C: Any, tf: int, gun_meshes: list[Any]) -> dict[str, Any]:
    """Beat 2..Shot2 (f436..549): saturated AgX cyan coaxial rings/trails (em=3.6, Facing^2.4) + f542 Glock slide rim lights."""
    f0, f1, f_s2 = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]), int(C.EV["shot2_fire"])
    f_end, win, span = min(tf, f_s2 + 9), [(f0, min(tf, f_s2 + 9))], float(max(1, f1 - f0))
    fd_k = [(1, 0.0), (max(1, f0 - 1), 0.0), (f0 + 3, 1.0), (f1, 1.0), (f_s2 + 3, 0.96), (f_end, 0.0), (tf, 0.0)]
    m_rw, nt = _new_mat("Mat_P18_RewindCyanRing"); out, lw, em, tr, mx, fd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value, em.inputs["Color"].default_value = 0.50, (0.0, 0.78, 1.0, 1.0); _kf_val(fd, fd_k, nt)
    nt.links.new(_math(nt, "MULTIPLY", fd.outputs[0], 3.6), em.inputs["Strength"]); nt.links.new(_math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.4, cl=True), fd.outputs[0], cl=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"], False)
    rings_out, k_frs = [], sorted(set(range(f0, f_end + 1, 3)) | {f1, f_s2, f_s2 + 2, f_s2 + 3, f_end})
    for i, (rm, yo, tr_m, ph, ys2, sr2) in enumerate(((0.036, 0.020, 0.0046, 0.0, 0.026, 0.78), (0.062, 0.088, 0.0052, 1.6, -0.022, 0.72), (0.092, 0.175, 0.0056, 3.2, -0.082, 0.62), (0.125, 0.275, 0.0060, 4.8, -0.148, 0.54))):
        bm, nu, nv = bmesh.new(), 64, 14
        grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (math.tau * j / float(nv),)] for s in range(nu) for a in (math.tau * s / float(nu),)]
        for s in range(nu):
            for j in range(nv): bm.faces.new((grid[s][j], grid[(s + 1) % nu][j], grid[(s + 1) % nu][(j + 1) % nv], grid[s][(j + 1) % nv])).smooth = True
        ro = _finish_fx(f"VFX_P18_RewindRing_{i}", bm, m_rw, col, trk, blur=False, recalc=True)
        for fr in k_frs:
            conv, es = SA.smoothstep(float(f1 - 16), float(f1 + 4), float(fr)), SA.smoothstep(float(f_s2 + 3), float(f_end), float(fr))
            s_r = SA.lerp(0.96 + 0.06 * math.sin(math.tau * 2.5 * ((fr - f0) / span) + ph), sr2, conv) * (1.0 - 0.62 * es)
            _kf(ro, fr, location=Vector((0.0, SA.lerp(yo, ys2, conv), 0.0)), scale=Vector((s_r, max(0.35, s_r), s_r)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, win, total_frames=tf); rings_out.append(ro)
    m_tr, ntt = _new_mat("Mat_P18_RewindTrail"); ot, tct, spt, lwt, emt, trt, mxt, fdt = (ntt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    ntt.links.new(tct.outputs["UV"], spt.inputs["Vector"]); lwt.inputs["Blend"].default_value, emt.inputs["Color"].default_value = 0.52, (0.0, 0.74, 1.0, 1.0); _kf_val(fdt, fd_k, ntt)
    u_fade = _math(ntt, "MULTIPLY", _mr(ntt, spt.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(ntt, spt.outputs["X"], 0.62, 1.0, 1.0, 0.0), cl=True)
    ntt.links.new(_math(ntt, "MULTIPLY", fdt.outputs[0], 3.4), emt.inputs["Strength"]); ntt.links.new(_math(ntt, "MULTIPLY", _math(ntt, "MULTIPLY", u_fade, _math(ntt, "POWER", _math(ntt, "MAXIMUM", lwt.outputs["Facing"], 1e-4), 1.8, cl=True), cl=True), fdt.outputs[0], cl=True), mxt.inputs["Fac"])
    ntt.links.new(trt.outputs["BSDF"], mxt.inputs[1]); ntt.links.new(emt.outputs["Emission"], mxt.inputs[2]); _out_bp(ntt, ot, mxt.outputs["Shader"], False)
    bm_t = bmesh.new(); uv_t = bm_t.loops.layers.uv.verify()
    for k in range(6):
        a0, ln, r_s, r_e = math.tau * k / 6.0 + 0.25, 0.34 + 0.05 * (k % 3), 0.010 + 0.003 * (k % 2), 0.088 + 0.018 * (k % 3)
        _loft_uv(bm_t, [[bm_t.verts.new((SA.lerp(r_s, r_e, (iu / 19.0) ** 0.78) * math.cos(a0 + 1.35 * (iu / 19.0)) + 0.0028 * (1.0 - 0.50 * (iu / 19.0)) * math.cos(b), 0.005 + ln * (iu / 19.0), SA.lerp(r_s, r_e, (iu / 19.0) ** 0.78) * math.sin(a0 + 1.35 * (iu / 19.0)) + 0.0028 * (1.0 - 0.50 * (iu / 19.0)) * math.sin(b))) for j in range(6) for b in (math.tau * j / 6.0,)] for iu in range(20)], uv_t)
    tr_o = _finish_fx("VFX_P18_RewindTrails", bm_t, m_tr, col, trk, blur=False, recalc=True)
    for fr in k_frs:
        conv, es = SA.smoothstep(float(f1 - 16), float(f1 + 4), float(fr)), SA.smoothstep(float(f_s2 + 3), float(f_end), float(fr))
        sr, sy = SA.lerp(1.0, 0.66, conv) * (1.0 - 0.60 * es), SA.lerp(1.0, 0.72, conv) * (1.0 - 0.55 * es)
        _kf(tr_o, fr, location=Vector((0.0, -0.17 * conv, 0.0)), scale=Vector((sr, sy, sr)), rotation_euler=Euler((0.0, 0.06 * (fr - f0), 0.0), "XYZ"))
    SA.set_fcurve_interp(tr_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(tr_o, win, total_frames=tf); rings_out.append(tr_o)
    ld = bpy.data.lights.new("Light_P18_RewindCyanRim_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = (0.0, 0.76, 1.0), 0.05, 0.0
    rl = bpy.data.objects.new("Light_P18_RewindCyanRim", ld); rl.parent, rl.location, rl.visible_diffuse, rl.visible_glossy = trk, Vector((0.06, 0.035, 0.045)), False, True; col.objects.link(rl)
    for fr, en in ((1, 0.0), (max(1, f0 - 1), 0.0), (f0 + 3, 14.0), (f_s2 + 3, 16.0), (f_end, 0.0), (tf, 0.0)): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rl, win, total_frames=tf)
    ll_g = bpy.data.collections.get("LL_P18_GunSlideRim") or bpy.data.collections.new("LL_P18_GunSlideRim")
    [ll_g.objects.link(o) for o in gun_meshes if o is not None and o.name not in ll_g.objects]; s2_w, s2_ls = [(f_s2 - 3, f_s2 + 14)], []
    for nm, lt, loc, aim, rgb, pwr, sz, spf, dff in (("Light_P18_SlideTopRim", "SPOT", (-0.34, -1.36, 1.50), (0.0, -1.20, float(C.Z_LINE) + 0.004), (0.86, 0.94, 1.0), 195.0, 0.16, 1.60, 0.65), ("Light_P18_SlideBevelKick", "AREA", (-0.46, -0.90, 1.40), (0.0, -1.16, float(C.Z_LINE) + 0.004), (0.90, 0.96, 1.0), 42.0, 0.22, 1.80, 0.40)):
        sl_d = bpy.data.lights.new(f"{nm}_Data", type=lt); sl_d.color, sl_d.energy = rgb, 0.0
        if lt == "SPOT": sl_d.shadow_soft_size, sl_d.spot_size, sl_d.spot_blend = sz, math.radians(48.0), 0.55
        else: sl_d.shape, sl_d.size, sl_d.size_y = "RECTANGLE", sz, 0.12
        for k_, v_ in (("specular_factor", spf), ("diffuse_factor", dff)): hasattr(sl_d, k_) and setattr(sl_d, k_, v_)
        sl_o = bpy.data.objects.new(nm, sl_d); sl_o.location, sl_o.visible_camera, sl_o.visible_glossy, sl_o.visible_diffuse = Vector(loc), False, True, True
        sl_o.rotation_euler = (Vector(aim) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(sl_o)
        if hasattr(sl_o, "light_linking"): sl_o.light_linking.receiver_collection = ll_g
        for fr, en in ((1, 0.0), (f_s2 - 4, 0.0), (f_s2 - 3, pwr), (f_s2 + 14, pwr), (f_s2 + 15, 0.0), (tf, 0.0)): _kf(sl_d, fr, energy=en)
        SA.set_fcurve_interp(sl_d, "CONSTANT"); SA.keyframe_visibility(sl_o, s2_w, total_frames=tf); s2_ls.append(sl_o)
    return {"rewind_rings": rings_out, "rewind_light": rl, "slide_rim_lights": s2_ls}

def build_gun_and_vfx(scene: Any, col: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, CNC bench rest, deforming Hero_P18_Bullet, 3-shell muzzle, Mach & rewind VFX."""
    _ = env_root
    if C is None: import p18_contract as C  # noqa: PLC0415
    fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P18_Bullet", bpy.data.meshes.new("Mesh_Hero_P18_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P18_Bullet"
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None: sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE)); gun_meshes.append(rest_obj)
    crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    sk_flat = _upgrade_bullet_9mm_y(bullet, C, tf); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf)
    mm, rw = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_rewind_rings(fx_col, trk, C, tf, gun_meshes)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "bullet_flatten_sk": sk_flat, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw}
