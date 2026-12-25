"""p13_gun_and_vfx.py — S3-13 ZEV/TTI Glock 9mm, Deforming 9mm FMJ, Muzzle/Mach, Spall, Rewind & Li-Po Runaway VFX (<= 350 lines)."""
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
_MUZ_SPARKS = ((0.007, 0.008, 0.014, 0.010, 0.11, 0.30, 0.21), (0.016, -0.009, 0.018, 0.013, -0.14, 0.38, 0.25), (0.011, 0.011, 0.016, -0.008, 0.15, 0.29, -0.16), (0.021, -0.008, 0.021, -0.011, -0.12, 0.36, -0.19),
               (0.008, 0.012, 0.019, 0.012, 0.16, 0.32, 0.19), (0.018, -0.006, 0.022, 0.007, -0.09, 0.40, 0.14), (0.013, 0.005, 0.017, -0.013, 0.08, 0.33, -0.22), (0.020, -0.012, 0.020, 0.004, -0.17, 0.37, 0.09))
_LIPO_SPARK_DIRS = ((0.09, -0.07, 0.22), (-0.08, -0.06, 0.25), (0.14, -0.04, 0.15), (-0.13, -0.06, 0.17), (0.06, -0.11, 0.19), (-0.05, -0.09, 0.27),
                    (0.17, -0.03, 0.11), (-0.16, -0.05, 0.12), (0.11, 0.04, 0.21), (-0.10, 0.03, 0.23), (0.04, -0.13, 0.14), (-0.03, 0.06, 0.26))
def _kf(o: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(o, a, v); o.keyframe_insert(a, frame=int(fr))
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")
def _set_blur(o: Any, on: bool) -> None:
    if o is not None and hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = bool(on)
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dt: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True
    if dt == "RGBA": nd.blend_type = blend
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    for i, v in zip(((2, 3) if dt == "FLOAT" else (6, 7)), (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[0 if dt == "FLOAT" else 2]
def _noise(nt: Any, vec: Any, sc: float, det: float = 5.5, rough: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, det, rough; nt.links.new(vec, nd.inputs["Vector"]); return nd
def _warped_noise(nt: Any, vec: Any, w_sc: float, w_amp: float, m_sc: float, det: float = 5.5) -> Any:
    nw, sc, add = _noise(nt, vec, w_sc, 3.5, 0.55), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, add.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", w_amp
    nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, add.inputs[0]); nt.links.new(sc.outputs["Vector"], add.inputs[1]); return _noise(nt, add.outputs["Vector"], m_sc, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    geo, dot = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"; nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1]); return _math(nt, "ABSOLUTE", dot.outputs["Value"], clamp=True)
def _out_bypass(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf:
        geo, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(geo.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.parent, o.location, o.hide_render, o.hide_viewport = "PLAIN_AXES", 0.015, parent, Vector(loc), True, True; col.objects.link(o); return o
def _pt_light(name: str, col: Any, parent: Any, loc: tuple[float, float, float], rgb: tuple[float, float, float], soft: float, keys: list[tuple[int, float]], wins: list[tuple[int, int]], tf: int, interp: str = "BEZIER", glossy: bool = False) -> bpy.types.Object:
    ld = bpy.data.lights.new(f"{name}_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = rgb, soft, 0.0; lo = bpy.data.objects.new(name, ld); lo.parent, lo.location, lo.visible_glossy = parent, Vector(loc), glossy; col.objects.link(lo)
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
def _loft_uv(bm: Any, rings: list[list[Any]], uv_l: Any, wrap_u: bool = False) -> None:
    nu, nv = (len(rings) if wrap_u else len(rings) - 1), len(rings[0])
    for i in range(nu):
        i1, u0, u1 = (i + 1) % len(rings), i / float(max(1, nu)), (i + 1) / float(max(1, nu))
        for j in range(nv):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[i][j], rings[i1][j], rings[i1][j1], rings[i][j1])); f.smooth = True
            for lp, uv in zip(f.loops, ((u0, j / float(nv)), (u1, j / float(nv)), (u1, (j + 1) / float(nv)), (u0, (j + 1) / float(nv)))): lp[uv_l].uv = uv
def _simple_metal(mat: Any, ref_obj: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34, spec: float | None = None) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref_obj is not None: tc.object = ref_obj
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    for k, v in (("Coat Weight", 0.0), ("Anisotropic", aniso), *((("Specular IOR Level", spec),) if spec is not None else ())):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _uv_emit_mat(name: str, c0: tuple[float, ...], c1: tuple[float, ...], strength: float, mode: str = "rise", max_a: float = 1.0, w_keys: list[tuple[int, float]] | None = None, ni_pow: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, tc, sp, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nt.links.new(tc.outputs["UV"], sp.inputs["Vector"]); u = sp.outputs["X"]; nt.links.new(_mix(nt, "RGBA", u, c0, c1), em.inputs["Color"])
    fac = _math(nt, "POWER", _math(nt, "MAXIMUM", u, 1e-4), 1.2, clamp=True) if mode == "rise" else (_mr(nt, u, 0.65, 1.0, 1.0, 0.0) if mode == "tail" else _math(nt, "MULTIPLY", _mr(nt, u, 0.0, 0.35, 0.0, 1.0), _mr(nt, u, 0.65, 1.0, 1.0, 0.0), clamp=True))
    if ni_pow > 0.0: fac = _math(nt, "MULTIPLY", fac, _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), ni_pow, clamp=True), clamp=True)
    fac = _math(nt, "MULTIPLY", fac, max_a, clamp=True)
    if w_keys: wn = nt.nodes.new("ShaderNodeValue"); _kf_val(wn, w_keys, nt); fac = _math(nt, "MULTIPLY", fac, wn.outputs[0], clamp=True); nt.links.new(_math(nt, "MULTIPLY", wn.outputs[0], strength), em.inputs["Strength"])
    else: em.inputs["Strength"].default_value = float(strength)
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bypass(nt, out, mx.outputs["Shader"], False); return mat
def _make_smoke_mat(name: str, root: Any, w_keys: list[tuple[int, float]], max_a: float, pow_ni: float, n_sc: float, scroll: list[tuple[int, float]] | None = None, fi_keys: list[tuple[int, float]] | None = None, use_uv: bool = True) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); os_, tc, mp, sp, ws, bsdf, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(tc.outputs["UV"], sp.inputs["Vector"])
    if scroll:
        for fr, zv in scroll: mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "LINEAR")
    _kf_val(ws, w_keys, nt); wisp = _mr(nt, _warped_noise(nt, mp.outputs["Vector"], 14.0, 0.036, n_sc, 5.5), 0.36, 0.78, 0.0, 1.0)
    alf = _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), pow_ni, clamp=True), wisp, clamp=True)
    if use_uv: alf = _math(nt, "MULTIPLY", alf, _math(nt, "MULTIPLY", _mr(nt, sp.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(nt, sp.outputs["X"], 0.42, 1.0, 1.0, 0.0), clamp=True), clamp=True)
    alf = _math(nt, "MULTIPLY", alf, _math(nt, "MULTIPLY", ws.outputs[0], max_a, clamp=True), clamp=True); bsdf.inputs["Roughness"].default_value = 0.94; nt.links.new(_mix(nt, "RGBA", wisp, (0.58, 0.63, 0.69, 1.0), (0.82, 0.85, 0.89, 1.0)), bsdf.inputs["Base Color"])
    if fi_keys and "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
        wf = nt.nodes.new("ShaderNodeValue"); _kf_val(wf, fi_keys, nt); bsdf.inputs["Emission Color"].default_value = (1.0, 0.42, 0.04, 1.0); nt.links.new(_math(nt, "MULTIPLY", wf.outputs[0], 0.08), bsdf.inputs["Emission Strength"])
    nt.links.new(alf, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2]); _out_bypass(nt, os_, mx.outputs["Shader"]); return mat
def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float) -> bpy.types.Object:
    """Satin black DLC steel on Glock slide + smoothly beveled CNC ballistic vise & steel pedestal to Z=0.0."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_metal(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    for c, s, rz in (((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.052, jh), 0.0), ((0.0, 0.0, z_mag - 0.048), (0.028, 0.038, 0.058), 0.0), *(((0.125 * math.cos(math.radians(d)), 0.125 * math.sin(math.radians(d)), 0.022), (0.20, 0.026, 0.020), math.radians(d)) for d in (30.0, 150.0, 270.0))):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0024, segments=3, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = True
    for p0, p1, r0, r1, sg, mi in (((-0.026, 0.0, z_mag - 0.010), (0.034, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.030, 0.0, z_mag - 0.010), (0.039, 0.0, z_mag - 0.010), 0.0082, 0.0074, 24, 1), ((0.0, 0.0, z_mag - 0.145), (0.0, 0.0, z_mag - 0.074), 0.017, 0.017, 32, 1), ((0.0, 0.0, 0.042), (0.0, 0.0, z_mag - 0.140), 0.024, 0.022, 36, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.045), 0.062, 0.046, 40, 0)):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in bm.faces:
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P13_BallisticRest"); obj = bpy.data.objects.new("Prop_P13_BallisticRest", me)
    me.materials.append(_simple_metal(bpy.data.materials.new("Mat_P13_RestBlk"), obj, (0.018, 0.020, 0.024, 1.0), 0.85, 0.30, 380.0)); me.materials.append(_simple_metal(bpy.data.materials.new("Mat_P13_RestSS"), obj, (0.56, 0.59, 0.63, 1.0), 0.96, 0.20, 260.0))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj
def _upgrade_bullet_9mm_y(bullet: Any, col: Any, C: Any, tf: int) -> bpy.types.Object:
    """High-res 48-seg 9x19mm FMJ copper jacket + soot-charred gunmetal lead core + wide flared copper mushroom lip."""
    m_cu = bpy.data.materials.new("Mat_P13_BulletCopper"); m_cu.use_nodes = True; nt = m_cu.node_tree; nt.nodes.clear()
    out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), clamp=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"]); nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008; nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_metal(bpy.data.materials.new("Mat_P13_BulletLeadCore"), bullet, (0.010, 0.010, 0.012, 1.0), 0.0, 0.95, 220.0, 0.18, 0.0, 0.02)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.968 * L, 0.18 * R, 1), (-0.974 * L, 0.44 * R, 1), (-0.980 * L, 0.68 * R, 1), (-0.994 * L, 0.71 * R, 0), (-1.000 * L, 0.84 * R, 0), (-0.992 * L, 0.94 * R, 0), (-0.960 * L, 0.995 * R, 0), (-0.820 * L, 1.000 * R, 0), (-0.675 * L, 1.000 * R, 0), (-0.665 * L, 0.982 * R, 0), (-0.652 * L, 1.000 * R, 0), (-0.365 * L, 1.000 * R, 0), (-0.348 * L, 0.990 * R, 0), *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.966 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = True, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg): sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = True, prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P13_Bullet9mmFMJ"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)
    bm_l = bmesh.new(); uv_l = bm_l.loops.layers.uv.verify(); l_rings = [[bm_l.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for jag in (max(0.0, 0.5 + 0.5 * math.sin(7.0 * a + 0.55 * math.sin(3.0 * a))) ** 1.25,) for rt, yt in (((1.32 + 0.24 * jag) * R, (-0.28 - 0.15 * jag) * L),) for yv, rad in (((-0.34 * L, 0.78 * R), (-0.04 * L, 0.72 * R), (0.030 * L, 0.96 * R), (-0.03 * L, (1.18 + 0.14 * jag) * R), (-0.14 * L, rt), (yt, 0.98 * rt), (yt + 0.048 * L, 0.86 * rt), (-0.35 * L, 0.90 * R))[kr],)] for kr in range(8)]
    _loft_uv(bm_l, l_rings, uv_l, wrap_u=True); bmesh.ops.recalc_face_normals(bm_l, faces=list(bm_l.faces)); bm_l.normal_update(); me_l = bpy.data.meshes.new("Mesh_Hero_P13_BulletMushroomLip"); me_l.materials.append(m_cu); bm_l.to_mesh(me_l); bm_l.free()
    lip = bpy.data.objects.new("Hero_P13_BulletMushroomLip", me_l); lip.parent, lip.visible_shadow = bullet, True; _set_blur(lip, True); col.objects.link(lip); f_ent, f_stp = int(C.EV["stack_entry"]), int(C.EV["bullet_stop"])
    for fr in sorted({1, f_ent - 1, *range(f_ent, f_stp + 1, 8), 926, 960, 1018, f_stp, 1236, tf}):
        w1, w2, w3 = SA.smoothstep(f_ent, 926, fr), SA.smoothstep(926, 980, fr), SA.smoothstep(1026, f_stp, fr); rs, ls = 0.60 + 0.58 * (w1 ** 0.55) + 0.08 * w2 - 0.20 * w3, 0.48 + 0.62 * (w1 ** 0.55) + 0.15 * w2; _kf(lip, fr, scale=Vector((rs, ls, rs)))
    SA.set_fcurve_interp(lip, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(lip, [(f_ent, 1026), (1095, 1236)], total_frames=tf); return lip
def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback strictly from C.gun_slide_recoil(f) on Shot 1/2 + spinning brass at brass_casing_1/2."""
    f_s1, f_s2, sl_r, br_r, tr_y = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]), (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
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
        ej, wins = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008)), [(f_s1 + 3, min(tf, int(C.EV["brass_casing_1"]) + 12)), (f_s2 + 3, min(tf, max(int(C.EV["brass_casing_2"]) + 5, int(C.EV["bullet_cam_2"]) + 1)))]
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
    """Animate 9mm FMJ via bullet_pos_at/visible_at/flatten_scale_at + Beat 1C window offset + f1027..1094 sealed-dome hide."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "XYZ", True; _set_blur(bullet, True)
    f_s1, f_rw0, f_rw1, f_s2, f_stp = (int(C.EV[k]) for k in ("shot1_fire", "rewind_start", "rewind_end", "shot2_fire", "bullet_stop")); spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    _dy1c = lambda fr: 0.015 * SA.smoothstep(210.0, 264.0, fr) + 0.007 * SA.smoothstep(264.0, 372.0, fr) - 0.022 * SA.smoothstep(372.0, 450.0, fr)
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]) + _dy1c(float(fr)); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.12)
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr)) and not (1027 <= fr <= 1094)))
    kfs, trk = SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=2, dense_windows=[(1, f_s1 + 20), (210, 452), (f_rw0 - 2, f_rw1 + 4), (f_s2 - 2, f_stp + 8)]), _empty("VFX_P13_BulletTrackRoot", C.bullet_pos_at(1.0), col)
    for fr in kfs: pos = Vector(C.bullet_pos_at(float(fr))) + Vector((0.0, _dy1c(float(fr)), 0.0)); _kf(bullet, fr, location=pos, rotation_euler=Euler((0.0, smap[fr], 0.0), "XYZ"), scale=Vector(C.bullet_flatten_scale_at(float(fr)))); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=[max(1, f_s1 - 1), f_rw1, max(1, f_s2 - 1)])
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    b1c, b5, ra, rb, rims = C.BEATS["1C_LAPTOP2_BATTERY_SLICE"], C.BEATS["5_SHELL3_DENT_TRAP"], int(C.EV["bullet_cam_2"]) - 4, int(C.BEATS["5_SHELL3_DENT_TRAP"][1]), []
    for nm, l4, l1, rgb, e4, e1 in (("Light_P13_BulletWarmRim", (0.14, -0.02, 0.08), (0.11, 0.08, 0.07), (1.00, 0.80, 0.50), 2.2, 3.6), ("Light_P13_BulletCoolRim", (-0.11, -0.02, 0.09), (-0.08, 0.08, 0.08), (0.78, 0.90, 1.00), 1.4, 2.2)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0
        for a, v in (("spread", math.radians(45.0)), ("diffuse_factor", 0.08)):
            if hasattr(ld, a): setattr(ld, a, v)
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, False, False, True; col.objects.link(lo); r4, r1 = ((Vector((0.0, -0.006, 0.0)) - Vector(lp)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ") for lp in (l4, l1))
        for fr, lp, rp, en in ((1, l4, r4, 0.0), (b1c[0], l1, r1, e1), (b1c[1] + 1, l4, r4, 0.0), (ra, l4, r4, e4), (b5[0], l1, r1, 0.30), (min(tf, rb + 1), l4, r4, 0.0), (tf, l4, r4, 0.0)):
            _kf(lo, fr, location=Vector(lp), rotation_euler=rp); _kf(ld, fr, energy=en)
        SA.set_fcurve_interp([lo, ld], "CONSTANT"); SA.keyframe_visibility(lo, [b1c, (ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims
def _make_fire_mat(name: str, root: Any, pow_ni: float, s0: float, s1: float, soot: float, max_a: float, n_sc: float, scroll: list[tuple[int, float]] | None = None, w_keys: list[tuple[int, float]] | None = None, c0: tuple[float, ...] = (1.0, 0.24, 0.002, 1.0), c1: tuple[float, ...] = (1.0, 0.64, 0.028, 1.0)) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, tc, mp, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader")); tc.object = root; nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    if scroll:
        for fr, zv in scroll: mp.inputs["Location"].default_value = (0.0, 0.0, zv); mp.inputs["Location"].keyframe_insert("default_value", frame=fr)
        SA.set_fcurve_interp(nt, "LINEAR")
    ns = _warped_noise(nt, mp.outputs["Vector"], 22.0, 0.018, n_sc, 5.5); fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), pow_ni, clamp=True), _mr(nt, ns, soot, 0.74, 0.0, 1.0), clamp=True), max_a, clamp=True)
    if w_keys: wn = nt.nodes.new("ShaderNodeValue"); _kf_val(wn, w_keys, nt); fac = _math(nt, "MULTIPLY", fac, wn.outputs[0], clamp=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, c0; cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.74, c1
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.74, s0, s1), em.inputs["Strength"]); nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bypass(nt, out, mx.outputs["Shader"]); return mat
def _make_teardrop(name: str, axis: str, off: float, rx: float, ry: float, rz: float, turb: float, ph: float, mat: Any, col: Any, parent: Any, rounded: bool = False) -> bpy.types.Object:
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    for v in bm.verts:
        ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ax_u, a1, a2 = (uy, ux, uz) if axis == "Y" else (uz, ux, uy); ang, u01 = math.atan2(a2, a1), max(0.0, 0.5 * (ax_u + 1.0))
        if rounded: tr, env = 1.0 + turb * (0.44 * math.sin(3.0 * ang + 2.8 * ax_u + ph) + 0.30 * math.cos(5.0 * ang - 3.6 * ax_u + 1.3 * ph) + 0.16 * math.sin(2.0 * ang + 5.0 * u01)), 0.52 + 0.54 * math.sin(math.pi * (u01 ** 0.78)) + 0.22 * (u01 ** 1.6); v.co = Vector((rx * ux * env * tr + 0.15 * rx * (u01 ** 1.3) * math.sin(2.4 * u01 + ph), ry * uy * env * tr + 0.14 * ry * (u01 ** 1.3) * math.cos(2.1 * u01 - ph), off + rz * uz + 0.08 * rz * turb * math.sin(3.0 * ang + ph) * (u01 ** 0.8)))
        else: tr, env = 1.0 + turb * (0.48 * math.sin(3.0 * ang + 3.4 * ax_u + ph) + 0.32 * math.cos(5.0 * ang - 4.6 * ax_u + ph)), 0.42 + 0.62 * math.sin(math.pi * (u01 ** 0.62)) - 0.28 * (u01 ** 1.8); v.co = Vector((rx * ux * env * tr, off + ry * uy, rz * uz * env * tr)) if axis == "Y" else Vector((rx * ux * env * tr, ry * uy * env * tr, off + rz * uz))
    for f in bm.faces: f.smooth = True
    return _finish_fx(name, bm, mat, col, parent)
def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested teardrop muzzle plumes (Shot 1 locked, Shot 2 boosted) + slim varied flecks + untouched Facing^3.8 Mach cone."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]); fw1, fw2, sw1, sw2, muz = [(f_s1, f_s1 + 3)], [(f_s2, f_s2 + 3)], [(f_s1, f_s1 + 6)], [(f_s2, f_s2 + 6)], _empty("VFX_P13_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in (f_s1, f_s2) for f in range(max(1, sf - 1), min(tf, sf + 28) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 1)])
    mc, mo, c2a, c2b = _make_fire_mat("Mat_P13_MuzzleCore", muz, 2.2, 10.5, 15.0, 0.43, 0.86, 30.0), _make_fire_mat("Mat_P13_MuzzleOuter", muz, 2.2, 6.8, 11.0, 0.46, 0.64, 38.0), (1.0, 0.36, 0.008, 1.0), (1.0, 0.68, 0.035, 1.0)
    mc2, mo2 = _make_fire_mat("Mat_P13_Muzzle2Core", muz, 2.2, 11.0, 14.0, 0.43, 0.92, 28.0, c0=c2a, c1=c2b), _make_fire_mat("Mat_P13_Muzzle2Outer", muz, 2.2, 9.0, 11.5, 0.45, 0.76, 36.0, c0=c2a, c1=c2b)
    flashes = [_make_teardrop("VFX_P13_MuzzleCore", "Y", 0.015, 0.013, 0.017, 0.013, 0.16, 0.4, mc, col, muz), _make_teardrop("VFX_P13_MuzzleJet", "Y", 0.025, 0.018, 0.024, 0.018, 0.15, 2.1, mo, col, muz), _make_teardrop("VFX_P13_MuzzleSideFlare", "Y", 0.010, 0.022, 0.013, 0.022, 0.18, 4.2, mo, col, muz)]
    flashes2 = [_make_teardrop("VFX_P13_Muzzle2Core", "Y", 0.016, 0.015, 0.020, 0.015, 0.18, 0.7, mc2, col, muz), _make_teardrop("VFX_P13_Muzzle2Jet", "Y", 0.028, 0.021, 0.028, 0.021, 0.16, 2.5, mo2, col, muz), _make_teardrop("VFX_P13_Muzzle2Flare", "Y", 0.012, 0.025, 0.015, 0.025, 0.20, 4.6, mo2, col, muz)]
    for grp, sf, prof, ym, vis in ((flashes, f_s1, ((0, 1.05), (1, 1.18), (2, 1.00), (3, 0.36)), 1.0, fw1), (flashes2, f_s2, ((0, 1.38), (1, 1.66), (2, 1.72), (3, 0.68)), 1.24, fw2)):
        for i, fl in enumerate(grp):
            for off, sc in prof: s = sc * (1.0 + 0.03 * i); _kf(fl, sf + off, scale=Vector((s * 0.96, s * ym, s * 0.96)))
            SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, vis, total_frames=tf)
    lk = [(1, 0.0), (tf, 0.0), (max(1, f_s1 - 1), 0.0), (f_s1, 320.0), (f_s1 + 1, 350.0), (f_s1 + 2, 260.0), (f_s1 + 3, 85.0), (f_s1 + 4, 0.0), (f_s2 - 1, 0.0), (f_s2, 360.0), (f_s2 + 1, 420.0), (f_s2 + 2, 390.0), (f_s2 + 3, 130.0), (f_s2 + 4, 0.0)]
    ml, m_sp, m_sp2, sparks = _pt_light("Light_P13_MuzzleFlash", col, muz, (0.0, 0.032, 0.006), (1.0, 0.34, 0.02), 0.05, lk, fw1 + fw2, tf, "CONSTANT"), _uv_emit_mat("Mat_P13_MuzzleSpark", (1.0, 0.34, 0.006, 1.0), (1.0, 0.68, 0.032, 1.0), 12.0, "rise"), _uv_emit_mat("Mat_P13_Muzzle2Spark", c2a, c2b, 11.0, "rise", 0.95, ni_pow=1.1), []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00072 + 0.00018 * (k % 3); uv_l = bm.loops.layers.uv.verify()
        _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], uv_l)
        sp, vel, p1, vm = _finish_fx(f"VFX_P13_MuzzleSpark_{k:02d}", bm, m_sp, col, muz), Vector((vx, vy, vz)), Vector((x1, y1, z1)), 0.72 + 0.52 * ((k * 5 % 7) / 6.0); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf, sr, sl in ((f_s1, 1.0, 1.0), (f_s2, 0.56 * vm, 1.18 * vm)):
            for off, sc in ((0, 0.72), (1, 1.0), (4, 0.78), (6, 0.36)): dt = max(0.0, (off - 1) / float(fps)); _kf(sp, sf + off, location=(p1 + vel * dt if off >= 1 else p1 * 0.45), scale=Vector((sc * sr, sc * sl, sc * sr)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[f_s1 + 6, max(1, f_s2 - 1)]); SA.keyframe_visibility(sp, sw1 + sw2, total_frames=tf); sparks.append(sp)
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(((0.011, 0.014, 0.016, 0.012, 0.21, 0.42, 0.17), (0.018, -0.012, 0.020, -0.014, -0.19, 0.48, -0.21), (0.009, 0.006, 0.022, -0.015, 0.12, 0.45, -0.24), (0.015, -0.015, 0.014, 0.015, -0.24, 0.39, 0.22))):
        bm, rs = bmesh.new(), 0.00038 + 0.00010 * (k % 2); uv_l = bm.loops.layers.uv.verify()
        _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.3, rs), (0.5, 0.10 * rs))], uv_l)
        sp, vel, p1 = _finish_fx(f"VFX_P13_Muzzle2Fleck_{k:02d}", bm, m_sp2, col, muz), Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for off, sc in ((0, 0.65), (1, 1.05), (4, 0.80), (6, 0.28)): dt = max(0.0, (off - 1) / float(fps)); _kf(sp, f_s2 + off, location=(p1 + vel * dt if off >= 1 else p1 * 0.45), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp, sw2, total_frames=tf); sparks.append(sp)
    f_bc0, f_bc1 = int(C.EV["bullet_cam_2"]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]); mc_mat = bpy.data.materials.new("Mat_P13_MachCone"); mc_mat.use_nodes = True; ntm = mc_mat.node_tree; ntm.nodes.clear()
    om, tcm, spm, lwm, mpm, emm, trm, addm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeAddShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (32.0, 8.0, 32.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.5, 6.0, 0.65).outputs["Fac"]; _kf_val(fdm, [(max(1, f_bc0 - 1), 0.0), (f_bc0 + 4, 0.95), (f_bc1 - 4, 1.0), (f_bc1, 0.0)], ntm)
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], -0.030, -0.017, 1.0, 0.0), _math(ntm, "POWER", _math(ntm, "MAXIMUM", _mr(ntm, spm.outputs["Y"], -0.098, -0.030, 0.0, 1.0), 1e-4), 1.85, clamp=True), clamp=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, clamp=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.32, 0.80, 0.05, 1.0), clamp=True), clamp=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.11, clamp=True), clamp=True)
    emm.inputs["Color"].default_value = (0.72, 0.92, 1.0, 1.0); ntm.links.new(_math(ntm, "MULTIPLY", alf, 1.55), emm.inputs["Strength"]); ntm.links.new(trm.outputs["BSDF"], addm.inputs[0]); ntm.links.new(emm.outputs["Emission"], addm.inputs[1]); _out_bypass(ntm, om, addm.outputs["Shader"])
    bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
    _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), -0.017 - 0.097 * u, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(18) for u in (iu / 17.0,) for rad in (0.0064 + 0.0256 * (u ** 0.92),)], uv_l); bm.normal_update()
    for f in bm.faces:
        if f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P13_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_bc0, f_bc1)], total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes + flashes2, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach}
def _build_impact_spall_and_rewind(col: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """Beat 1B/1C gold/cyan sparks + spall + exit arcs/droplets + airy exit smoke + large ice-cyan rewind rings & streaks."""
    _ = trk; f_rw0, f_rw1 = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]); rw_k, rw_root = [(f_rw0 - 1, 0.0), (f_rw0 + 4, 1.0), (f_rw1 - 5, 1.0), (f_rw1, 0.0)], _empty("VFX_P13_RewindRoot", (0.0, 0.535, float(C.Z_LINE)), col)
    for fr in range(f_rw0, f_rw1 + 1, 2): _kf(rw_root, fr, location=Vector((0.0, max(float(C.Y_MUZZLE) + 0.14, min(float(C.bullet_pos_at(float(fr))[1]) - 0.13, 0.535 - 0.030 * SA.smoothstep(f_rw0, 676, fr))), float(C.Z_LINE))))
    SA.set_fcurve_interp(rw_root, "BEZIER", handle_type="AUTO_CLAMPED"); m_rw = bpy.data.materials.new("Mat_P13_RewindRing"); m_rw.use_nodes = True; ntr = m_rw.node_tree; ntr.nodes.clear()
    or_, tcr, spr, lwr, emr, trr, mxr, fdr = (ntr.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    tcr.object, lwr.inputs["Blend"].default_value = rw_root, 0.45; ntr.links.new(tcr.outputs["UV"], spr.inputs["Vector"]); _kf_val(fdr, rw_k, ntr); u_r = _math(ntr, "MULTIPLY", _mr(ntr, spr.outputs["X"], 0.0, 0.38, 0.0, 1.0), _mr(ntr, spr.outputs["X"], 0.62, 1.0, 1.0, 0.0), clamp=True)
    sh_r = _mr(ntr, _noise(ntr, tcr.outputs["Object"], 22.0, 4.0, 0.55).outputs["Fac"], 0.25, 0.78, 0.62, 1.0); a_r = _math(ntr, "MULTIPLY", _math(ntr, "MULTIPLY", _math(ntr, "POWER", _math(ntr, "MAXIMUM", lwr.outputs["Facing"], 1e-4), 2.20, clamp=True), _math(ntr, "MULTIPLY", u_r, sh_r, clamp=True), clamp=True), _math(ntr, "MULTIPLY", fdr.outputs[0], 0.18, clamp=True), clamp=True)
    emr.inputs["Color"].default_value, emr.inputs["Strength"].default_value = (0.04, 0.72, 1.0, 1.0), 9.5; ntr.links.new(a_r, mxr.inputs["Fac"]); ntr.links.new(trr.outputs["BSDF"], mxr.inputs[1]); ntr.links.new(emr.outputs["Emission"], mxr.inputs[2]); _out_bypass(ntr, or_, mxr.outputs["Shader"], False)
    m_st, rw_rings, rw_streaks = _uv_emit_mat("Mat_P13_RewindStreak", (0.04, 0.72, 1.0, 1.0), (0.30, 0.90, 1.0, 1.0), 8.5, "mid", 0.34, rw_k, 1.4), [], []
    for i, (rmaj, hw, yc) in enumerate(((0.075, 0.008, 0.0), (0.110, 0.010, -0.055), (0.145, 0.012, -0.115))):
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), (2.0 * u - 1.0) * hw, rad * math.sin(a))) for s in range(64) for a in (2.0 * math.pi * s / 64.0,)] for k in range(9) for u in (k / 8.0,) for rad in (rmaj * (1.0 + 0.03 * math.sin(math.pi * u)),)], uv_l)
        rg = _finish_fx(f"VFX_P13_RewindRing_{i:02d}", bm, m_rw, col, rw_root, blur=True, recalc=False)
        for fr in range(f_rw0, f_rw1 + 1, 3): u = (fr - f_rw0) / float(max(1, f_rw1 - f_rw0)); sc = 0.94 + 0.09 * math.sin(math.pi * ((u * 2.0 + 0.33 * i) % 1.0)); _kf(rg, fr, location=Vector((0.0, yc + 0.010 * math.cos(2.0 * math.pi * u + i * 2.1), 0.0)), scale=Vector((sc, 1.0, sc)))
        SA.set_fcurve_interp(rg, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(rg, [(f_rw0, f_rw1)], total_frames=tf); rw_rings.append(rg)
    for k in range(12):
        ang, rad, ln, bm, rs = 2.0 * math.pi * k / 12.0 + 0.16, 0.045 + 0.025 * (k % 4), 0.35 + 0.10 * (k % 3), bmesh.new(), 0.0011 + 0.0003 * (k % 2); uv_l = bm.loops.layers.uv.verify(); _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for uy, rr in ((-0.5, 0.02 * rs), (-0.34, 0.32 * rs), (-0.15, 0.82 * rs), (0.0, rs), (0.15, 0.82 * rs), (0.34, 0.32 * rs), (0.5, 0.02 * rs))], uv_l)
        st = _finish_fx(f"VFX_P13_RewindStreak_{k:02d}", bm, m_st, col, rw_root, blur=True)
        for fr in range(f_rw0, f_rw1 + 1, 4): u = (fr - f_rw0) / float(max(1, f_rw1 - f_rw0)); _kf(st, fr, location=Vector((rad * math.cos(ang), (-0.01 - 0.5 * ln) + 0.02 * (1 - (k % 3)) - 0.06 * u, rad * math.sin(ang))))
        SA.set_fcurve_interp(st, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(st, [(f_rw0, f_rw1)], total_frames=tf); rw_streaks.append(st)
    m_isp, m_csp = _uv_emit_mat("Mat_P13_ImpactSpark", (1.0, 0.40, 0.01, 1.0), (1.0, 0.74, 0.14, 1.0), 13.5, "rise", 0.94, ni_pow=1.2), _uv_emit_mat("Mat_P13_CyanMicroSpark", (0.02, 0.48, 1.0, 1.0), (0.06, 0.64, 1.0, 1.0), 7.5, "tail", 0.96, ni_pow=1.2)
    m_alu, imp_sparks, imp_spall = _simple_metal(bpy.data.materials.new("Mat_P13_AluSpall"), None, (0.76, 0.80, 0.86, 1.0), 0.96, 0.18, 280.0, 0.06, 0.45), [], []
    def _spark_burst(nm: str, pos: tuple[float, float, float], dyb: float, fa: int, fp: int, fb: int, n_rays: int = 8, cyan: bool = False, exit_arc: bool = False) -> bpy.types.Object:
        bm = bmesh.new(); uv_l = bm.loops.layers.uv.verify()
        for r in range(n_rays):
            ang, ln, rs = 2.0 * math.pi * r / float(n_rays) + 0.35 * (r % 2), (0.022 if cyan else 0.018) + 0.024 * ((r * 37 % 11) / 10.0), (0.00050 if exit_arc else ((0.00058 if (cyan and r < 5) else (0.00038 if cyan else 0.00044)) + 0.00012 * (r % 2)))
            dv = Vector((0.35 + 0.72 * math.cos(ang), dyb * (0.45 + 0.40 * (r % 3) / 2.0), 0.72 * math.sin(ang))).normalized(); ua = dv.cross(Vector((0.0, 0.0, 1.0)) if abs(dv.z) < 0.85 else Vector((1.0, 0.0, 0.0))).normalized(); va = dv.cross(ua).normalized()
            if exit_arc or (cyan and r < 5):
                n_st = 11 if exit_arc else 9; pts = [dv * (0.003 + ln * u) + 0.0045 * math.sin(math.pi * u) * (math.sin(10.0 * u + 1.8 * r) * ua + math.cos(12.0 * u - 1.4 * r) * va) for i in range(n_st) for u in (i / float(n_st - 1),)]
                _loft_uv(bm, [[bm.verts.new(pts[i] + (rs * (1.0 - (0.80 if exit_arc else 0.78) * (i / float(n_st - 1)))) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for i in range(n_st)], uv_l)
                if exit_arc and r % 2 == 0: b0, bd = pts[4], (dv * (0.48 * ln) + (0.012 if r % 4 == 0 else -0.012) * ua + 0.008 * va); _loft_uv(bm, [[bm.verts.new(b0 + bd * u + 0.0022 * math.sin(math.pi * u) * math.sin(9.0 * u + r) * va + (0.00032 * (1.0 - 0.80 * u)) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for i in range(7) for u in (i / 6.0,)], uv_l)
            else: _loft_uv(bm, [[bm.verts.new(dv * (0.004 + ln * u) + (rr * rs) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for u, rr in ((0.0, 0.12), (0.55, 0.92), (0.85, 1.0), (1.0, 0.08))], uv_l)
        for d in (range(10) if exit_arc else ()):
            ang, dist, rd, dl = 2.0 * math.pi * d / 10.0 + 0.41, 0.020 + 0.036 * ((d * 29 % 11) / 10.0), 0.00050 + 0.00018 * (d % 2), 0.0018 + 0.0007 * (d % 2); dv = Vector((0.35 + 0.68 * math.cos(ang), 0.50 + 0.40 * (d % 3) / 2.0, 0.68 * math.sin(ang))).normalized(); ua = dv.cross(Vector((0.0, 0.0, 1.0)) if abs(dv.z) < 0.85 else Vector((1.0, 0.0, 0.0))).normalized(); va = dv.cross(ua).normalized(); pc = dv * dist
            _loft_uv(bm, [[bm.verts.new(pc + dv * (t * dl) + (rr * rd) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for t, rr in ((-0.5, 0.15), (-0.22, 0.85), (0.0, 1.0), (0.22, 0.85), (0.5, 0.15))], uv_l)
        obj = _finish_fx(nm, bm, m_csp if cyan else m_isp, col, None, blur=(not exit_arc)); obj.location = Vector(pos)
        for fr, sc in ((fa, 0.82), (fp, 1.12 if not exit_arc else 1.04), (min(fb - 1, fp + 6), 0.74), (fb, 0.16)): _kf(obj, fr, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(fa, fb)], total_frames=tf); return obj
    for tag, fh, yp, dyb, cy in (("Lap1", int(C.EV["lap1_hit"]), float(C.Y_LAP1_SHOT1) - 0.008, -1.0, False), ("Lap2", int(C.EV["lap2_hit"]), float(C.Y_LAP2_SHOT1) - 0.006, -0.35, False), ("Batt", int(C.EV["battery_slice"]), float(C.Y_BATT2_SHOT1) + 0.006, 1.0, True)):
        if tag != "Lap1": imp_sparks.append(_spark_burst(f"VFX_P13_ImpactSparks_{tag}", (0.0, yp, float(C.Z_LINE)), dyb, fh, fh + 2, fh + 14, 12 if cy else 8, cyan=cy))
        for k in range(5):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.0024 + 0.0014 * (k % 3), 0.0006, 0.0016 + 0.0010 * ((k + 1) % 3), 1.0))); bmesh.ops.scale(bm, vec=Vector((1.35, 1.0, 0.65)), verts=bm.verts[:4])
            me = bpy.data.meshes.new(f"Mesh_VFX_P13_Spall_{tag}_{k:02d}"); me.materials.append(m_alu); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free(); sh = bpy.data.objects.new(f"VFX_P13_Spall_{tag}_{k:02d}", me); sh.visible_shadow = True; _set_blur(sh, True); col.objects.link(sh)
            ang = 0.55 + 1.18 * k; vel, p0 = Vector((0.36 + 0.42 * math.cos(ang), dyb * (0.28 + 0.25 * (k % 3)), 0.34 * math.sin(ang) + 0.22)), Vector((0.0, yp, float(C.Z_LINE)))
            for off in (0, 2, 6, 12, 22): t = (off + 2.0) / float(fps); _kf(sh, fh + off, location=p0 + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((18.0 * t + k, -22.0 * t, 14.0 * t), "XYZ"))
            SA.set_fcurve_interp(sh, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sh, [(fh, fh + 22)], total_frames=tf); imp_spall.append(sh)
    ex_root = _empty("VFX_P13_ExitSmokeRoot", (0.0, float(C.Y_BATT2_SHOT1) + 0.012, float(C.Z_LINE)), col)
    m_ex, bm_e = _make_smoke_mat("Mat_P13_ExitSmoke", ex_root, [(424, 0.0), (446, 1.0), (464, 0.85), (469, 0.0)], 0.20, 2.8, 26.0), bmesh.new(); uv_e = bm_e.loops.layers.uv.verify()
    _loft_uv(bm_e, [[bm_e.verts.new((0.014 * u + ru * (1.0 + 0.22 * math.sin(3.0 * a + 5.0 * u)) * math.cos(a), 0.145 * u, 0.022 * (u ** 1.2) + ru * (1.0 + 0.22 * math.sin(3.0 * a + 5.0 * u)) * math.sin(a))) for j in range(18) for a in (2.0 * math.pi * j / 18.0,)] for i in range(21) for u in (i / 20.0,) for ru in (0.008 + 0.042 * (u ** 0.72),)], uv_e)
    ex_smk = _finish_fx("VFX_P13_ExitSmoke", bm_e, m_ex, col, ex_root, recalc=False)
    for fr, sc in ((426, 0.25), (450, 1.08), (468, 1.28)): _kf(ex_smk, fr, scale=Vector((sc, sc, sc)))
    SA.set_fcurve_interp(ex_smk, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ex_smk, [(426, 468)], total_frames=tf)
    return {"rewind_rings": rw_rings, "rewind_streaks": rw_streaks, "impact_sparks": imp_sparks, "impact_spall": imp_spall, "exit_fx": [ex_smk, _spark_burst("VFX_P13_ExitSparks", (0.0, float(C.Y_BATT2_SHOT1) + 0.024, float(C.Z_LINE)), 1.0, 438, 450, 468, 8, cyan=True, exit_arc=True)]}
def _build_lipo_runaway_vfx(col: Any, C: Any, tf: int) -> dict[str, Any]:
    """Beat 2A Li-Po runaway: electric-cyan arcs (rad=0.0007m, em=7.5), translucent rounded smoke (0.20), molten amber-gold flames (em=9.5..12.5)."""
    f_sp, f_sm, f_fi, f_rw0, f_rw1 = (int(C.EV[k]) for k in ("short_spark", "smoke_vent", "fire_jet", "rewind_start", "rewind_end")); f_rev_end, root = min(f_rw1, f_rw0 + 38), _empty("VFX_P13_LiPoRunawayRoot", (0.0, float(C.Y_BATT2_SHOT1), float(C.Z_LINE) + 0.075), col)
    samp = sorted(set(range(f_sp - 8, f_rw1 + 2, 3)) | {1, 410, 450, 468, 473, f_sp - 8, f_sp - 6, f_sp - 4, f_sp, f_sp + 2, 510, 512, f_sm, 550, 556, f_fi, 642, f_rw0, f_rw0 + 18, f_rw0 + 36, f_rev_end, f_rw1, tf})
    sp_k, sm_k, fi_k = [(fr, C.battery_runaway_at(fr)[0] * (1.0 - 0.62 * SA.smoothstep(548, 568, fr))) for fr in samp], [(fr, C.battery_runaway_at(fr)[1]) for fr in samp], [(fr, C.battery_runaway_at(fr)[2]) for fr in samp]
    m_arc, lipo_sparks = _uv_emit_mat("Mat_P13_LiPoShortArc", (0.02, 0.48, 1.0, 1.0), (0.06, 0.64, 1.0, 1.0), 7.5, "tail", 0.96, [(fr, v * (0.82 + 0.18 * abs(math.sin(fr * 1.7)))) for fr, v in sp_k], 1.15), []
    for k, d in enumerate(_LIPO_SPARK_DIRS):
        bm, dvec = bmesh.new(), Vector(d); uv_l = bm.loops.layers.uv.verify(); ua = dvec.cross(Vector((1.0, 0.0, 0.0)) if abs(dvec.normalized().z) > 0.8 else Vector((0.0, 0.0, 1.0))).normalized(); va = dvec.cross(ua).normalized()
        pts = [dvec * u + 0.018 * math.sin(math.pi * u) * (math.sin(11.5 * u + 1.9 * k) * ua + math.cos(13.3 * u - 1.3 * k) * va) for i in range(11) for u in (i / 10.0,)]
        _loft_uv(bm, [[bm.verts.new(pts[i] + (0.0007 * (1.0 - 0.78 * (i / 10.0))) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for i in range(11)], uv_l)
        if k % 2 == 0:
            b0, bd = pts[4], (dvec * 0.50 + (0.048 if k % 4 == 0 else -0.048) * ua + 0.028 * va)
            _loft_uv(bm, [[bm.verts.new(b0 + bd * u + 0.009 * math.sin(math.pi * u) * math.sin(9.0 * u + k) * va + (0.00045 * (1.0 - 0.80 * u)) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for i in range(7) for u in (i / 6.0,)], uv_l)
        sd, s0 = (dvec * 0.46 + (0.026 if k % 2 else -0.026) * va), pts[2]; _loft_uv(bm, [[bm.verts.new(s0 + sd * u + (rr * 0.00038) * (math.cos(a) * ua + math.sin(a) * va)) for s in range(6) for a in (2.0 * math.pi * s / 6.0,)] for u, rr in ((0.0, 0.12), (0.6, 1.0), (1.0, 0.08))], uv_l)
        arc = _finish_fx(f"VFX_P13_LiPoSparkArc_{k:02d}", bm, m_arc, col, root)
        for fr, sw in sp_k: sc = max(0.01, sw * (0.88 + 0.18 * math.sin(fr * 1.4 + k * 1.1))); _kf(arc, fr, scale=Vector((sc, sc, sc)), rotation_euler=Euler((0.0, 0.0, 0.14 * math.sin(fr * 0.9 + k)), "XYZ"))
        SA.set_fcurve_interp(arc, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(arc, [(474, f_rev_end)], total_frames=tf); lipo_sparks.append(arc)
    m_smk, lipo_smoke = _make_smoke_mat("Mat_P13_LiPoWhiteSmoke", root, sm_k, 0.20, 3.0, 20.0, [(510, 0.0), (f_rw0, -0.78), (f_rev_end, 0.05)], fi_k, use_uv=False), []
    for nm, loc, oz, rx, ry, rz, ph in (("VFX_P13_LiPoSmokeCore", (0.008, 0.040, 0.0), 0.23, 0.090, 0.084, 0.190, 0.5), ("VFX_P13_LiPoSmokeLeft", (-0.064, 0.026, 0.0), 0.19, 0.070, 0.066, 0.158, 2.1), ("VFX_P13_LiPoSmokeRight", (0.056, 0.044, 0.0), 0.20, 0.072, 0.068, 0.165, 3.8)):
        sm_o = _make_teardrop(nm, "Z", oz, rx, ry, rz, 0.18, ph, m_smk, col, root, rounded=True); sm_o.location = Vector(loc)
        for fr, sw in sm_k: sc = max(0.01, 0.14 + 0.86 * sw); _kf(sm_o, fr, scale=Vector((sc, sc, max(0.01, sw))))
        SA.set_fcurve_interp(sm_o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sm_o, [(510, f_rev_end)], total_frames=tf); lipo_smoke.append(sm_o)
    f_scroll, fc0, fc1 = [(556, 0.0), (f_rw0, -0.60), (f_rev_end, 0.05)], (1.0, 0.14, 0.001, 1.0), (1.0, 0.45, 0.012, 1.0)
    mf_in, mf_out, lipo_flames = _make_fire_mat("Mat_P13_LiPoFlameCore", root, 2.2, 10.5, 12.5, 0.44, 0.92, 18.0, f_scroll, fi_k, fc0, fc1), _make_fire_mat("Mat_P13_LiPoFlameOuter", root, 2.2, 9.5, 11.2, 0.46, 0.74, 24.0, f_scroll, fi_k, fc0, fc1), []
    for nm, oz, rx, ry, rz, ry_r, rx_r, ph, mat in (("VFX_P13_LiPoFlameCore", 0.125, 0.048, 0.046, 0.140, 0.05, -0.18, 0.5, mf_in), ("VFX_P13_LiPoFlameJet", 0.180, 0.072, 0.066, 0.195, -0.08, -0.24, 2.4, mf_out), ("VFX_P13_LiPoFlameFlare", 0.105, 0.086, 0.078, 0.124, 0.13, -0.14, 4.3, mf_out)):
        fl = _make_teardrop(nm, "Z", oz, rx, ry, rz, 0.24, ph, mat, col, root, rounded=True); fl.rotation_euler = Euler((rx_r, ry_r, 0.0), "XYZ")
        for fr, fw in fi_k: s = max(0.01, fw * (1.0 + 0.08 * math.sin(fr * 0.85 + ph))); _kf(fl, fr, scale=Vector((s * 0.94, s * 0.94, s)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(556, f_rev_end)], total_frames=tf); lipo_flames.append(fl)
    lipo_lights = [_pt_light("Light_P13_ShortSpark", col, root, (0.02, -0.05, 0.035), (0.02, 0.48, 1.0), 0.025, [(fr, 0.0 if fr <= 473 else 12.0 * w * (0.93 + 0.07 * math.sin(fr * 1.1))) for fr, w in sp_k], [(474, f_rev_end)], tf, glossy=True), _pt_light("Light_P13_LiPoFire", col, root, (0.04, -0.07, 0.14), (1.0, 0.26, 0.012), 0.08, [(fr, 62.0 * w * (0.93 + 0.07 * math.sin(fr * 1.1))) for fr, w in fi_k], [(556, f_rev_end)], tf)]
    return {"lipo_root": root, "lipo_sparks": lipo_sparks, "lipo_smoke": lipo_smoke, "lipo_flames": lipo_flames, "lipo_lights": lipo_lights}
def build_gun_and_vfx(scene: Any, col: Any, C: Any, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, deforming 9mm FMJ, muzzle/Mach cone, spall, rewind & Beat 2A Li-Po runaway VFX."""
    _ = env_root; fps, tf, fx_col, glock_pos, rot_z = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection), tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z)); glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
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
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE)); gun_meshes.append(rest_obj); crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    for o in gun_meshes: SA.keyframe_visibility(o, [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2B_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]], total_frames=tf)
    lip = _upgrade_bullet_9mm_y(bullet, fx_col, C, tf); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf); mm, ir, lipo = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_impact_spall_and_rewind(fx_col, trk, C, fps, tf), _build_lipo_runaway_vfx(fx_col, C, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "bullet_mushroom_lip": lip, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **ir, **lipo}
