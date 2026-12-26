"""p21_gun_and_vfx.py — S3-21 Charcoal ZEV Glock 9mm, Feathered Amber Muzzle, Mach Cone, Jagged Shards+Smoke, Cyan Rewind & 22 Molten Sparks."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
[sys.path.insert(0, str(_p)) for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parents[3] / "src", Path("/opt/newton_repo/src")) if _p.exists() and str(_p) not in sys.path]
import asset_bank, studio_animation as SA  # noqa: E402
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
_SHARDS = (  # 18 solid 3D jagged Nokia chunks (1.6-2.6mm thick): (kind[0=navy,1=pcb,2=steel], ang, sx, sy, sz, rv, yv, zb, spin, ph)
    (0, 14.0, 0.0098, 0.0074, 0.0025, 0.068, 0.184, 0.024, 10.5, 0.3), (0, 56.0, 0.0086, 0.0066, 0.0024, 0.076, 0.168, 0.032, 11.8, 1.2), (0, 118.0, 0.0102, 0.0078, 0.0026, 0.062, 0.198, 0.020, 9.8, 2.4), (0, 174.0, 0.0082, 0.0062, 0.0022, 0.074, 0.162, -0.010, 11.2, 3.6), (0, 224.0, 0.0094, 0.0070, 0.0025, 0.070, 0.176, -0.018, 10.2, 4.7), (0, 276.0, 0.0084, 0.0064, 0.0023, 0.080, 0.190, -0.008, 12.6, 5.5), (0, 326.0, 0.0090, 0.0068, 0.0022, 0.072, 0.180, 0.016, 11.5, 0.9), (0, 88.0, 0.0078, 0.0058, 0.0021, 0.082, 0.158, 0.036, 13.0, 2.8), (0, 298.0, 0.0074, 0.0056, 0.0020, 0.075, 0.172, 0.004, 10.8, 4.1),
    (1, 34.0, 0.0088, 0.0068, 0.0020, 0.058, 0.204, 0.026, 13.2, 0.8), (1, 102.0, 0.0078, 0.0060, 0.0019, 0.066, 0.194, 0.028, 12.4, 1.9), (1, 156.0, 0.0092, 0.0072, 0.0021, 0.054, 0.214, 0.006, 14.0, 3.1), (1, 210.0, 0.0072, 0.0056, 0.0018, 0.064, 0.188, -0.014, 11.8, 4.2), (1, 260.0, 0.0082, 0.0064, 0.0019, 0.060, 0.200, -0.012, 12.8, 5.1), (1, 344.0, 0.0076, 0.0058, 0.0017, 0.062, 0.196, 0.012, 13.6, 1.6), (2, 72.0, 0.0104, 0.0038, 0.0018, 0.074, 0.178, 0.032, 14.4, 1.4), (2, 188.0, 0.0092, 0.0034, 0.0016, 0.078, 0.186, -0.004, 13.8, 2.9), (2, 312.0, 0.0098, 0.0036, 0.0017, 0.068, 0.168, -0.014, 14.8, 4.5))
_SPARKS = (  # 22 hair-thin randomized fiery molten amber-orange sparks (f842/f960 LOCKED PASS)
    (-19, -17, 29, 0.0024, -0.0225, 0.0112, 0.0178, 0.0128, 0.00038), (-15, -20, 27, -0.0036, -0.0198, -0.0142, 0.0192, 0.0112, 0.00034), (-11, -13, 25, 0.0041, -0.0145, 0.0196, 0.0168, 0.0094, 0.00032), (-7, -9, 22, -0.0018, -0.0118, -0.0204, 0.0184, 0.0076, 0.00030), (-21, -18, 33, 0.0009, -0.0242, 0.0034, 0.0164, 0.0138, 0.00042), (-13, -15, 26, -0.0044, -0.0216, -0.0068, 0.0196, 0.0102, 0.00036), (-17, -12, 30, 0.0032, -0.0064, 0.0228, 0.0204, 0.0116, 0.00036), (-8, -14, 24, -0.0048, -0.0082, -0.0192, 0.0172, 0.0082, 0.00031), (-16, -19, 31, 0.0016, 0.0186, 0.0148, 0.0188, 0.0124, 0.00040), (-5, -8, 21, -0.0029, 0.0154, -0.0162, 0.0166, 0.0068, 0.00030), (-14, -11, 28, 0.0046, -0.0172, 0.0164, 0.0212, 0.0108, 0.00038),
    (-4, -6, 19, -0.0007, -0.0126, -0.0148, 0.0182, 0.0056, 0.00031), (-12, -16, 27, 0.0028, 0.0092, 0.0214, 0.0176, 0.0098, 0.00034), (-9, -10, 26, -0.0032, 0.0048, -0.0226, 0.0198, 0.0088, 0.00033), (-20, -21, 34, 0.0011, -0.0238, -0.0024, 0.0162, 0.0142, 0.00044), (-3, -5, 18, -0.0021, -0.0164, -0.0114, 0.0190, 0.0048, 0.00030), (-10, -14, 26, 0.0042, -0.0032, 0.0208, 0.0186, 0.0092, 0.00035), (-18, -15, 31, -0.0041, 0.0138, -0.0178, 0.0170, 0.0120, 0.00040), (-6, -9, 23, 0.0022, 0.0212, 0.0074, 0.0206, 0.0074, 0.00032), (-15, -13, 29, -0.0014, 0.0194, -0.0086, 0.0174, 0.0110, 0.00037), (-4, -7, 20, 0.0035, -0.0094, 0.0138, 0.0216, 0.0052, 0.00031), (-13, -18, 28, -0.0026, -0.0184, -0.0128, 0.0180, 0.0104, 0.00036))
_CHIPS = (  # 10 tiny fiery molten ember flecks (f842/f960 LOCKED PASS)
    (-16, -14, 29, 0.0026, -0.0195, 0.0124, 0.0172, 0.00056, 0.4), (-11, -15, 26, -0.0034, -0.0162, -0.0148, 0.0184, 0.00048, 1.3), (-18, -12, 31, 0.0038, -0.0114, 0.0188, 0.0166, 0.00058, 2.2), (-7, -9, 23, -0.0022, 0.0142, -0.0156, 0.0190, 0.00042, 3.1), (-14, -17, 28, 0.0012, -0.0220, 0.0046, 0.0178, 0.00052, 4.0), (-6, -10, 22, -0.0018, -0.0148, -0.0092, 0.0186, 0.00040, 4.9), (-13, -11, 27, 0.0044, -0.0054, 0.0196, 0.0196, 0.00050, 5.7), (-19, -16, 32, -0.0042, -0.0086, -0.0184, 0.0174, 0.00060, 0.8), (-9, -13, 25, 0.0024, 0.0182, 0.0098, 0.0182, 0.00046, 1.9), (-15, -18, 30, -0.0028, 0.0168, -0.0104, 0.0192, 0.00054, 2.7))
_MUZ_SPARKS = (  # 14 directional molten orange-gold muzzle sparks for Shot 1 (f2..5 ONLY, 0.50-0.75mm rad, ~1.8x len, |NDC X|<=0.85)
    (0.010, 0.032, 0.048, 0.040, 0.023, 0.00064), (-0.008, 0.029, 0.046, 0.052, 0.020, 0.00054), (0.018, 0.035, 0.049, 0.018, 0.025, 0.00072), (-0.012, 0.030, 0.045, -0.042, 0.022, 0.00059), (0.007, 0.036, 0.049, -0.024, 0.025, 0.00069), (0.022, 0.027, 0.047, -0.036, 0.020, 0.00052), (-0.015, 0.026, 0.043, 0.029, 0.018, 0.00056),
    (0.013, 0.038, 0.050, 0.006, 0.027, 0.00075), (-0.005, 0.033, 0.047, 0.058, 0.022, 0.00062), (0.020, 0.031, 0.048, 0.045, 0.020, 0.00050), (-0.011, 0.035, 0.047, -0.011, 0.023, 0.00067), (0.003, 0.028, 0.045, -0.054, 0.020, 0.00055), (0.015, 0.032, 0.048, -0.046, 0.022, 0.00060), (-0.006, 0.037, 0.049, 0.024, 0.023, 0.00070))
def _kf(o: Any, fr: int, **vals: Any) -> None:
    [setattr(o, a, v) or o.keyframe_insert(a, frame=int(fr)) for a, v in vals.items()]
def _kf_val(nd: Any, keys: list[tuple[int, float]], nt: Any, interp: str = "BEZIER") -> None:
    for fr, v in sorted(dict(keys).items()): nd.outputs[0].default_value = float(v); nd.outputs[0].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None)
def _set_blur(o: Any, on: bool) -> None:
    if o is not None and hasattr(o, "cycles") and hasattr(o.cycles, "use_motion_blur"): o.cycles.use_motion_blur = bool(on)
def _new_mat(nm: str) -> tuple[bpy.types.Material, Any]:
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt
def _math(nt: Any, op: str, a: Any, b: Any = None, cl: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, cl; [setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]) for i, v in enumerate((a, b)) if v is not None]; return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True; nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1); nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dt: str, fac: Any, a: Any, b: Any, bl: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dt, True; (setattr(nd, "blend_type", bl) if dt == "RGBA" else None); (setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])); [setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]) for i, v in zip(((2, 3) if dt == "FLOAT" else (6, 7)), (a, b))]; return nd.outputs[0 if dt == "FLOAT" else 2]
def _noise(nt: Any, vec: Any, sc: float, det: float = 5.5, rgh: float = 0.58) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = sc, det, rgh; nt.links.new(vec, nd.inputs["Vector"]); return nd
def _wn(nt: Any, vec: Any, ws: float, wa: float, ms: float, det: float = 5.5) -> Any:
    nw, sc, ad = _noise(nt, vec, ws, 3.5, 0.55), nt.nodes.new("ShaderNodeVectorMath"), nt.nodes.new("ShaderNodeVectorMath"); sc.operation, ad.operation, sc.inputs["Scale"].default_value = "SCALE", "ADD", wa; nt.links.new(nw.outputs["Color"], sc.inputs[0]); nt.links.new(vec, ad.inputs[0]); nt.links.new(sc.outputs["Vector"], ad.inputs[1]); return _noise(nt, ad.outputs["Vector"], ms, det, 0.60).outputs["Fac"]
def _abs_ni(nt: Any) -> Any:
    g, d = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; nt.links.new(g.outputs["Normal"], d.inputs[0]); nt.links.new(g.outputs["Incoming"], d.inputs[1]); return _math(nt, "ABSOLUTE", d.outputs["Value"], cl=True)
def _out_bp(nt: Any, out: Any, surf: Any, cull_bf: bool = True) -> None:
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    if cull_bf: g, bf = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(g.outputs["Backfacing"], bf.inputs["Fac"]); nt.links.new(surf, bf.inputs[1]); nt.links.new(tr.outputs["BSDF"], bf.inputs[2]); surf = bf.outputs["Shader"]
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _empty(nm: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> bpy.types.Object:
    o = bpy.data.objects.new(nm, None); o.empty_display_type, o.empty_display_size, o.parent, o.location, o.hide_render, o.hide_viewport = "PLAIN_AXES", 0.015, parent, Vector(loc), True, True; col.objects.link(o); return o
def _pt_light(nm: str, col: Any, parent: Any, loc: tuple[float, float, float], rgb: tuple[float, float, float], soft: float, glossy: bool, keys: list[tuple[int, float]], wins: list[tuple[int, int]], tf: int, interp: str = "BEZIER") -> bpy.types.Object:
    ld = bpy.data.lights.new(f"{nm}_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = rgb, soft, 0.0; lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_glossy = parent, Vector(loc), glossy; col.objects.link(lo)
    [_kf(ld, fr, energy=en) for fr, en in sorted(dict(keys).items())]; SA.set_fcurve_interp(ld, interp, handle_type="AUTO_CLAMPED" if interp == "BEZIER" else None); SA.keyframe_visibility(lo, wins, total_frames=tf); return lo
def _finish_fx(nm: str, bm: Any, mats: Any, col: Any, parent: Any, blur: bool = False, recalc: bool = True, shadow: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{nm}"); [me.materials.append(m) for m in (mats if isinstance(mats, (list, tuple)) else (mats,))]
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
            [setattr(lp[uv_l], "uv", uv) for lp, uv in zip(f.loops, ((u0, j / float(nv)), (u1, j / float(nv)), (u1, (j + 1) / float(nv)), (u0, (j + 1) / float(nv))))]
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34, ior: float = 1.45) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = rgb, met, rgh, ior; [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Coat Weight", 0.0), ("Anisotropic", aniso)) if k in bsdf.inputs]; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _patch_polymer_charcoal(mat: Any, ref: Any) -> None:
    """Rich dark charcoal VDI-30 stippled Glock polymer (lin 0.010..0.014, IOR 1.49, Noise+Voronoi bump 0.0005m)."""
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); out, bsdf, tc, vor, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    vor.inputs["Scale"].default_value = 980.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); stp = _math(nt, "ADD", _math(nt, "MULTIPLY", _noise(nt, tc.outputs["Object"], 640.0, 6.0, 0.62).outputs["Fac"], 0.55), _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.45), cl=True)
    nt.links.new(_mix(nt, "RGBA", stp, (0.009, 0.010, 0.012, 1.0), (0.014, 0.015, 0.018, 1.0)), bsdf.inputs["Base Color"]); bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = 0.02, 0.50, 1.49; [setattr(bsdf.inputs[k], "default_value", v) for k, v in (("Specular IOR Level", 0.44), ("Coat Weight", 0.0)) if k in bsdf.inputs]; bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.16, 0.0005; nt.links.new(stp, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
def _patch_slide_and_build_rest(col: Any, slide: Any, frame: Any, glock_pos: tuple[float, float, float], z_line: float, z_bench: float) -> bpy.types.Object:
    """Satin DLC slide + rich dark charcoal VDI-30 polymer frame + CNC steel ballistic rest bolted flush to Z_BENCH."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34)
    if (m_fde := bpy.data.materials.get("Mat_V37_GlockFrame_FDE")) is not None: _patch_polymer_charcoal(m_fde, frame or slide)
    z_top, z_mag, bm = z_line - 0.1055, z_line - 0.1195, bmesh.new(); jh = z_top - (z_mag - 0.001); jcz = z_mag - 0.001 + 0.5 * jh
    [bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))) for c, s in (((0.0, 0.0, z_bench + 0.008), (0.116, 0.140, 0.016)), ((0.0, 0.0, z_mag - 0.010), (0.044, 0.060, 0.020)), ((-0.0165, 0.0, jcz), (0.010, 0.052, jh)), ((0.0165, 0.0, jcz), (0.010, 0.052, jh)))]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0018, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00018)
    for sx in (-0.0112, 0.0112):
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.0, jcz)) @ Matrix.Diagonal((0.0022, 0.046, jh - 0.003, 1.0)))["verts"])
        for f in list(bm.faces):
            if all(v in vp for v in f.verts): f.material_index, f.smooth = 2, False
    cyls = (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_bench + 0.014), (0.0, 0.0, z_bench + 0.025), 0.025, 0.021, 32, 0), ((0.0, 0.0, z_bench + 0.021), (0.0, 0.0, z_mag - 0.016), 0.0155, 0.0155, 28, 1), *[((bx, by, z_bench + 0.015), (bx, by, z_bench + 0.021), 0.0052, 0.0048, 6, 1) for bx in (-0.044, 0.044) for by in (-0.056, 0.056)])
    for p0, p1, r0, r1, sg, mi in cyls:
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P21_BallisticRest"); obj = bpy.data.objects.new("Prop_P21_BallisticRest", me)
    [me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an)) for nm, rgb, mt, rg, ns, bs, an in (("Mat_P21_RestSteel", (0.022, 0.025, 0.030, 1.0), 0.88, 0.26, 380.0, 0.04, 0.36), ("Mat_P21_RestSS", (0.60, 0.63, 0.68, 1.0), 0.96, 0.18, 260.0, 0.04, 0.36), ("Mat_P21_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0))]
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj
def _upgrade_bullet_9mm_y(bullet: Any, C: Any) -> Any:
    """48-seg copper 9x19mm FMJ (+Y nose at y=0) + Mushroom shape key (rad 1.0->1.80x, len 1.0->0.58x)."""
    m_cu, nt = _new_mat("Mat_P21_BulletCopper"); out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), cl=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.62, 0.22, 1.0), (0.76, 0.38, 0.11, 1.0)), ao.inputs["Color"]); nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008; nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld, L, R, n_seg, twist = _simple_mat(bpy.data.materials.new("Mat_P21_BulletLeadCore"), bullet, (0.04, 0.04, 0.05, 1.0), 0.75, 0.48, 280.0, 0.14, 0.10), float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25
    prof = [(-0.990 * L, 0.30 * R, 1, False), (-0.990 * L, 0.62 * R, 1, False), (-0.990 * L, 0.76 * R, 1, False), (-0.993 * L, 0.77 * R, 0, False), (-1.000 * L, 0.79 * R, 0, False), (-1.000 * L, 0.91 * R, 0, False), (-0.993 * L, 0.97 * R, 0, True), (-0.968 * L, 0.996 * R, 0, True), (-0.820 * L, 1.000 * R, 0, True), (-0.675 * L, 1.000 * R, 0, True), (-0.665 * L, 0.982 * R, 0, True), (-0.652 * L, 1.000 * R, 0, True), (-0.365 * L, 1.000 * R, 0, True), (-0.348 * L, 0.990 * R, 0, True), *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0, True) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.990 * L, 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg): sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg): sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P21_Bullet9mmFMJ"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)
    bullet.shape_key_add(name="Basis", from_mix=False); sk_mush = bullet.shape_key_add(name="Mushroom", from_mix=False)
    for kb_pt, v in zip(sk_mush.data, me.vertices):
        x, y, z = float(v.co.x), float(v.co.y), float(v.co.z); u, ang = max(0.0, min(1.0, (y + L) / L)), math.atan2(z, x); flare = SA.smoothstep(0.15, 0.65, u)
        y_new = (-0.58 * L * (1.0 - 0.90 * (u / 0.78))) if u <= 0.78 else (-0.058 * L * (max(0.0, 1.0 - (u - 0.78) / 0.22) ** 1.6))
        rm = ((1.03 + 0.69 * flare) if u <= 0.70 else (1.72 + 0.08 * SA.smoothstep(0.70, 0.96, u))) * (1.0 + 0.052 * flare * math.sin(6.0 * ang + 0.4) + 0.024 * flare * math.cos(11.0 * ang - 0.9)); kb_pt.co = Vector((x * rm, y_new, z * rm))
    sk_mush.value = 0.0; return sk_mush
def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, col: Any, C: Any, fps: int, tf: int) -> tuple[Any, list[Any]]:
    """Slide blowback on Shot 1 (f2) & Shot 2 (f646) + dual spinning brass casing ejects (f16, f660)."""
    f_s1, f_s2, f_br1, f_br2 = (int(C.EV[k]) for k in ("shot1_fire", "shot2_fire", "brass_casing_1", "brass_casing_2")); f_b1a, f_b4a, z_bn = int(C.BEATS["1A_GLOCK_MACRO"][1]), int(C.BEATS["4A_SHOT2_BULLET_CAM"][1]), float(getattr(C, "Z_BENCH", 0.880))
    sl_r, br_r, tr_y = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0))
    def _recoil(fr: float) -> tuple[float, float, float, float]: sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 30) + 1)) | set(range(max(1, f_s2 - 2), min(tf, f_s2 + 26) + 1))):
        sl, pd, kx, td = _recoil(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * max(SA.smoothstep(f_s1 - 1, f_s1, fr) * (1.0 - SA.smoothstep(f_s1 + 6, f_s1 + 16, fr)), SA.smoothstep(f_s2 - 1, f_s2, fr) * (1.0 - SA.smoothstep(f_s2 + 6, f_s2 + 16, fr)))), 0.0), "XYZ"))
    SA.set_fcurve_interp([o for o in (gun_root, slide, barrel, trigger) if o is not None], "BEZIER", handle_type="AUTO_CLAMPED"); casings: list[Any] = []
    if casing is not None:
        c2 = bpy.data.objects.new("Hero_P21_BrassCasing_2", casing.data); col.objects.link(c2); casing.name = "Hero_P21_BrassCasing_1"; ej, z_rest, g_ej = Vector((0.011, float(C.Y_MUZZLE) - 0.088, float(C.Z_LINE) + 0.008)), z_bn + 0.0048, 24.0
        for idx, (cs, f_sh, f_hit, f_end) in enumerate(((casing, f_s1, f_br1, f_b1a), (c2, f_s2, f_br2, f_b4a))):
            cs.parent = None; cs.matrix_parent_inverse.identity(); cs.scale, cs.rotation_mode, cs.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(cs, True)
            f_ej = f_sh + 3; t_hit = max(0.05, (f_hit - f_ej) / float(fps)); vz0 = (z_rest - ej.z + 0.5 * g_ej * t_hit * t_hit) / t_hit; vx, vy = 0.36 + 0.04 * idx, -0.12 - 0.02 * idx
            for fr in range(f_ej, f_end + 1):
                t = (fr - f_ej) / float(fps)
                if fr <= f_hit: ang = 11.0 * 2.0 * math.pi * t; pos, rot = Vector((ej.x + vx * t, ej.y + vy * t, max(z_rest, ej.z + vz0 * t - 0.5 * g_ej * t * t))), Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ")
                else: tb = (fr - f_hit) / float(fps); d_r = (1.0 - math.exp(-4.5 * tb)) / 4.5; bz = max(0.0, 0.56 * tb - 4.905 * tb * tb) if tb < 0.114 else (max(0.0, 0.24 * (tb - 0.114) - 4.905 * ((tb - 0.114) ** 2)) if tb < 0.163 else 0.0); pos, rot = Vector((ej.x + vx * t_hit + 0.24 * d_r, ej.y + vy * t_hit - 0.09 * d_r, z_rest + bz)), Euler((math.pi * 0.5, 1.6 * d_r, 0.65 + 0.8 * d_r), "XYZ")
                _kf(cs, fr, location=pos, rotation_euler=rot)
            SA.set_fcurve_interp(cs, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(cs, [(f_ej, f_end)], total_frames=tf); casings.append(cs)
    m_gl = Matrix.Translation(tuple(float(v) for v in C.GLOCK_ROOT_POS)) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _crown(fr: float) -> tuple[float, float, float]: _sl, pd, kx, td = _recoil(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    return _crown, casings
def _animate_bullet_and_rim(bullet: Any, sk_mush: Any, col: Any, C: Any, tf: int) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Animate 9mm FMJ (+Y spin stopping dead at bullet_stop=1110, Mushroom shape key) + glossy rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_sh, f_rw0, f_rw1, f_s2, f_ent, f_stp = (int(C.EV[k]) for k in ("single_nokia_hit", "rewind_start", "rewind_end", "shot2_fire", "stack_entry", "bullet_stop")); spin, py0, smap, vlist = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75:
            if f_ent <= fr <= f_stp: spin += dy * (2.0 * math.pi / 0.14) * (max(0.0, 1.0 - SA.smoothstep(float(f_ent), float(f_stp), float(fr))) ** 1.5)
            elif fr < f_stp: spin += dy * (2.0 * math.pi / 0.14)
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr))))
    breaks, dense = sorted({1, f_rw1 + 1, f_s2 - 1}), [(1, 22), (f_sh - 4, f_sh + 32), (f_rw0 - 2, f_rw1 + 3), (f_s2 - 2, f_ent + 16), (f_stp - 16, f_stp + 8)]
    kfs = sorted(set(SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=3, dense_windows=dense)) | set(breaks)); trk, prev_q = _empty("VFX_P21_BulletTrackRoot", C.bullet_pos_at(1.0), col), None
    for fr in kfs:
        pos, q = Vector(C.bullet_pos_at(float(fr))), Matrix.Rotation(smap[fr], 3, "Y").to_quaternion()
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy(); _kf(bullet, fr, location=pos, rotation_quaternion=q); _kf(trk, fr, location=pos); sk_mush.value = float(C.bullet_mushroom_at(float(fr))); sk_mush.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp([bullet, trk, bullet.data.shape_keys], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=breaks); SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    wins, rims = [(79, 348), (489, 542), (f_s2, 1146)], []
    for nm, loc, rgb, en in (("Light_P21_BulletWarmRim", (0.14, -0.02, 0.08), (1.00, 0.80, 0.48), 2.8), ("Light_P21_BulletCoolRim", (-0.11, -0.02, 0.09), (0.76, 0.90, 1.00), 1.6)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0; [setattr(ld, k, v) for k, v in (("spread", math.radians(45.0)), ("diffuse_factor", 0.08)) if hasattr(ld, k)]
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, Vector(loc), False, False, True; lo.rotation_euler = (Vector((0.0, -0.006, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        [_kf(ld, fr, energy=val) for fr, val in sorted(dict([(1, 0.0), (tf, 0.0)] + [p for wa, wb in wins for p in ((max(1, wa - 1), 0.0), (wa, en), (wb, en), (min(tf, wb + 1), 0.0))]).items())]; SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, wins, total_frames=tf); rims.append(lo)
    return trk, rims
def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float, s1_p: tuple[float, float, float, float], f_s2: int, tf: int) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx, cr1, em1, mx1, mxg, g1 = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue"))
    tc.object = root; ns, ani, (a0, a1, st1, ma1) = _wn(nt, tc.outputs["Object"], 24.0, 0.014, nsc, 5.5), _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), s1_p
    fac2, fac1 = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", ani, 2.35, cl=True), _mr(nt, ns, soot, 0.78, 0.0, 1.0), cl=True), ma, cl=True), _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", ani, 1.10, cl=True), _mr(nt, ns, st1, 0.62, 0.0, 1.0), cl=True), ma1, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = soot, (1.0, 0.24, 0.003, 1.0), 0.78, (1.0, 0.54, 0.015, 1.0)
    cr1.color_ramp.elements[0].position, cr1.color_ramp.elements[0].color, cr1.color_ramp.elements[1].position, cr1.color_ramp.elements[1].color = st1, (0.38, 0.025, 0.000, 1.0), 0.76, (1.0, 0.36, 0.002, 1.0); cr1.color_ramp.elements.new(0.45 * st1 + 0.55 * 0.76).color = (0.96, 0.14, 0.000, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.78, s0, s1), em.inputs["Strength"]); nt.links.new(fac2, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(ns, cr1.inputs["Fac"]); nt.links.new(cr1.outputs["Color"], em1.inputs["Color"]); nt.links.new(_mr(nt, ns, st1, 0.76, a0, a1), em1.inputs["Strength"]); nt.links.new(fac1, mx1.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx1.inputs[1]); nt.links.new(em1.outputs["Emission"], mx1.inputs[2])
    _kf_val(g1, [(1, 1.0), (f_s2 - 2, 0.0), (tf, 0.0)], nt, "CONSTANT"); nt.links.new(g1.outputs[0], mxg.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mxg.inputs[1]); nt.links.new(mx1.outputs["Shader"], mxg.inputs[2]); _out_bp(nt, out, mxg.outputs["Shader"]); return mat
def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """3 nested feathered amber-gold AgX teardrop plumes (fiery Shot-1 f2..6 + 14 sparks, locked Shot-2 f648) + protected f690 Mach cone."""
    f_s1, f_s2, f_sh, f_ent = (int(C.EV[k]) for k in ("shot1_fire", "shot2_fire", "single_nokia_hit", "stack_entry")); f_b1b, f_m2a = int(C.BEATS["1B_SINGLE_NOKIA_STAKES"][0]), f_s2 + 4
    muz = _empty("VFX_P21_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | set(range(1, min(tf, f_s1 + 26) + 1)) | set(range(max(1, f_s2 - 2), min(tf, f_s2 + 24) + 1))): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED")
    mc, mj, mo = _make_fire_mat("Mat_P21_MuzzleCore", muz, 7.2, 8.5, 0.43, 0.74, 34.0, (4.2, 6.8, 0.34, 0.98), f_s2, tf), _make_fire_mat("Mat_P21_MuzzleJet", muz, 6.8, 8.0, 0.45, 0.54, 42.0, (3.2, 5.4, 0.36, 0.94), f_s2, tf), _make_fire_mat("Mat_P21_MuzzleOuter", muz, 6.5, 7.4, 0.47, 0.40, 48.0, (2.2, 4.0, 0.38, 0.86), f_s2, tf)
    flashes, fl_wins = [], [(f_s1, f_s1 + 5), (f_s2, f_s2 + 5)]
    for i, (nm, off, rx, ry, rz, tb, ph, mt) in enumerate((("VFX_P21_MuzzleCore", 0.011, 0.010, 0.0135, 0.010, 0.07, 0.4, mc), ("VFX_P21_MuzzleJet", 0.019, 0.0135, 0.0190, 0.0135, 0.08, 2.1, mj), ("VFX_P21_MuzzleSideFlare", 0.0085, 0.0165, 0.0110, 0.0165, 0.09, 4.2, mo))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr_n = 1.0 + tb * (0.45 * math.sin(3.0 * ang + 2.8 * uy + ph) + 0.30 * math.cos(5.0 * ang - 3.6 * uy + ph)); env = (max(0.0, math.sin(math.pi * (u01 ** 0.54))) ** 1.12) * (1.0 - 0.30 * u01)
            v.co = Vector((rx * ux * env * tr_n, off + ry * uy, rz * uz * env * tr_n))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for fs, k_sc, ky_m in ((f_s1, 1.80, 0.85 if i == 1 else 1.0), (f_s2, 0.94, 1.0)):
            for o_, sc in ((0, 1.00), (1, 1.10), (2, 0.98), (3, 0.60), (4, 0.30), (5, 0.12)): s = sc * k_sc * (1.0 + 0.02 * i); _kf(fl, fs + o_, scale=Vector((s * 0.96, s * ky_m, s * 0.96)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[f_s1 + 5]); SA.keyframe_visibility(fl, fl_wins, total_frames=tf); flashes.append(fl)
    ml_keys = [(1, 0.0), (tf, 0.0)] + [(f_s1 + o_, en) for o_, en in ((-1, 0.0), (0, 26.0), (1, 30.0), (2, 18.0), (3, 7.0), (4, 2.5), (5, 0.0)) if f_s1 + o_ >= 1] + [(f_s2 + o_, en) for o_, en in ((-1, 0.0), (0, 9.0), (1, 11.5), (2, 8.5), (3, 4.5), (4, 2.0), (5, 0.0))]
    ml = _pt_light("Light_P21_MuzzleFlash", col, muz, (0.0, 0.032, 0.006), (1.0, 0.34, 0.015), 0.045, True, ml_keys, fl_wins, tf, "CONSTANT")
    m_msp, ntms = _new_mat("Mat_P21_MuzzleSparks"); omsp, tcmsp, spmsp, emmsp, trmsp, mxmsp = (ntms.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    ntms.links.new(tcmsp.outputs["UV"], spmsp.inputs["Vector"]); msp_e = _math(ntms, "MULTIPLY", _mr(ntms, spmsp.outputs["X"], 0.0, 0.45, 0.45, 1.0), _mr(ntms, spmsp.outputs["X"], 0.90, 1.0, 1.0, 0.0), cl=True)
    ntms.links.new(_mix(ntms, "RGBA", msp_e, (0.90, 0.14, 0.000, 1.0), (1.0, 0.36, 0.002, 1.0)), emmsp.inputs["Color"]); ntms.links.new(_mr(ntms, msp_e, 0.0, 1.0, 4.2, 7.2), emmsp.inputs["Strength"]); ntms.links.new(_math(ntms, "MULTIPLY", _math(ntms, "POWER", _math(ntms, "MAXIMUM", _abs_ni(ntms), 1e-4), 0.30, cl=True), msp_e, cl=True), mxmsp.inputs["Fac"]); ntms.links.new(trmsp.outputs["BSDF"], mxmsp.inputs[1]); ntms.links.new(emmsp.outputs["Emission"], mxmsp.inputs[2]); _out_bp(ntms, omsp, mxmsp.outputs["Shader"], False)
    m_sparks = []
    for k, (dx, dy0, dy1, dz, sln, srad) in enumerate(_MUZ_SPARKS):
        bm_ms = bmesh.new(); _loft_uv(bm_ms, [[bm_ms.verts.new((sr * math.cos(a), (u - 0.5) * sln, sr * math.sin(a))) for j in range(6) for a in (2.0 * math.pi * j / 6.0,)] for i in range(6) for u in (i / 5.0,) for sr in (max(0.00004, srad * (0.16 + 0.84 * (u ** 0.7)) * (1.0 - SA.smoothstep(0.84, 1.0, u))),)], bm_ms.loops.layers.uv.verify()); ms = _finish_fx(f"VFX_P21_MuzzleSpark_{k:02d}", bm_ms, m_msp, col, muz)
        for o_, (u, sr_, sl_) in enumerate(((0.0, 0.96, 1.04), (0.38, 1.00, 1.12), (0.72, 0.78, 0.90), (1.0, 0.46, 0.56))): vel = Vector((0.72 * dx, dy1 - dy0, 0.72 * dz - 0.005 * u)); _kf(ms, f_s1 + o_, location=Vector((dx * (0.28 + 0.72 * u), dy0 + (dy1 - dy0) * u, dz * (0.28 + 0.72 * u) - 0.0025 * u * u)), rotation_euler=vel.normalized().to_track_quat("Y", "Z").to_euler("XYZ"), scale=Vector((sr_, sl_, sr_)))
        SA.set_fcurve_interp(ms, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ms, [(f_s1, f_s1 + 3)], total_frames=tf); m_sparks.append(ms)
    m_sm, nts = _new_mat("Mat_P21_MuzzleSmoke"); os_, tcs, mps, sps, wvs, bss, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeSeparateXYZ", "ShaderNodeValue", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tcs.object = muz; nts.links.new(tcs.outputs["Object"], mps.inputs["Vector"]); nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"])
    for fr, lc in ((f_s1, (0.0, 0.0, 0.0)), (f_s1 + 16, (0.0, -0.18, -0.06)), (f_s2 - 1, (0.0, 0.0, 0.0)), (f_s2, (0.0, 0.0, 0.0)), (f_s2 + 16, (0.0, -0.18, -0.06))): mps.inputs["Location"].default_value = lc; mps.inputs["Location"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nts, "LINEAR"); _kf_val(wvs, [(1, 0.0), (f_s1 + 1, 0.0), (f_s1 + 4, 1.0), (f_s1 + 10, 0.72), (f_s1 + 16, 0.0), (f_s2 - 1, 0.0), (f_s2, 0.45), (f_s2 + 4, 1.0), (f_s2 + 10, 0.72), (f_s2 + 16, 0.0), (tf, 0.0)], nts)
    wisp = _mr(nts, _wn(nts, mps.outputs["Vector"], 16.0, 0.022, 26.0, 5.5), 0.32, 0.78, 0.0, 1.0); u_ev = _math(nts, "MULTIPLY", _mr(nts, sps.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(nts, sps.outputs["X"], 0.42, 1.0, 1.0, 0.0), cl=True)
    alf_s = _math(nts, "MULTIPLY", _math(nts, "MULTIPLY", _math(nts, "POWER", _math(nts, "MAXIMUM", _abs_ni(nts), 1e-4), 2.1, cl=True), _math(nts, "MULTIPLY", wisp, u_ev, cl=True), cl=True), _math(nts, "MULTIPLY", wvs.outputs[0], 0.30, cl=True), cl=True)
    bss.inputs["Roughness"].default_value = 0.94; nts.links.new(_mix(nts, "RGBA", wisp, (0.56, 0.60, 0.66, 1.0), (0.86, 0.88, 0.91, 1.0)), bss.inputs["Base Color"]); nts.links.new(alf_s, mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(bss.outputs["BSDF"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"])
    smokes, sm_wins = [], [(f_s1, f_s1 + 16), (f_s2, f_s2 + 16)]
    for nm, ln, r0, r1, dx, dz, ph in (("VFX_P21_MuzzleSmokeMain", 0.13, 0.007, 0.036, 0.010, 0.030, 0.6), ("VFX_P21_MuzzleSmokeWisp", 0.10, 0.005, 0.026, -0.014, 0.040, 2.8)):
        bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((dx * u + ru * lb * math.cos(a), 0.005 + ln * u, dz * (u ** 1.2) + ru * lb * math.sin(a))) for j in range(18) for a in (2.0 * math.pi * j / 18.0,) for lb in (1.0 + 0.22 * math.sin(3.0 * a + 4.8 * u + ph),)] for i in range(22) for u in (i / 21.0,) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], bm.loops.layers.uv.verify())
        so = _finish_fx(nm, bm, m_sm, col, muz)
        for fs in (f_s1, f_s2):
            for o_, sc in ((0, 0.42), (5, 1.00), (12, 1.24), (16, 1.38)): _kf(so, fs + o_, scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(so, "CONSTANT", frames=[f_s1 + 16]); SA.keyframe_visibility(so, sm_wins, total_frames=tf); smokes.append(so)
    mach_wins, mach_fd = [(f_b1b, f_sh), (f_m2a, f_ent)], [(1, 0.0), (f_b1b - 1, 0.0), (f_b1b + 4, 1.0), (f_sh - 4, 1.0), (f_sh, 0.0), (f_m2a - 1, 0.0), (f_m2a + 4, 1.0), (f_ent - 4, 1.0), (f_ent, 0.0), (tf, 0.0)]
    mc_mat, ntm = _new_mat("Mat_P21_MachCone"); om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"]); _kf_val(fdm, mach_fd, ntm)
    L, R = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)); y_fr, y_bk = -L - 0.0015, -L - 0.098  # PROTECTED f690 Mach cone!
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf_m = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"], 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.13, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.8; ntm.links.new(alf_m, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in ((-yv) * 0.325,)], bm.loops.layers.uv.verify()); bm.normal_update()
    for f in bm.faces:
        if f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z < 0.0: f.normal_flip()
    mach = _finish_fx("VFX_P21_MachCone", bm, mc_mat, col, trk, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, mach_wins, total_frames=tf)
    wk_mat, ntw = _new_mat("Mat_P21_RiflingWake"); ow, tcw, spw, emw, trw, mxw, fdw = (ntw.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    ntw.links.new(tcw.outputs["UV"], spw.inputs["Vector"]); _kf_val(fdw, mach_fd, ntw); w_ax = _math(ntw, "MULTIPLY", _mr(ntw, spw.outputs["X"], 0.0, 0.14, 0.0, 1.0), _mr(ntw, spw.outputs["X"], 0.25, 1.0, 1.0, 0.0), cl=True)
    emw.inputs["Color"].default_value, emw.inputs["Strength"].default_value = (0.80, 0.92, 1.0, 1.0), 1.8; ntw.links.new(_math(ntw, "MULTIPLY", _math(ntw, "POWER", _math(ntw, "MAXIMUM", _abs_ni(ntw), 1e-4), 2.4, cl=True), _math(ntw, "MULTIPLY", w_ax, _math(ntw, "MULTIPLY", fdw.outputs[0], 0.09, cl=True), cl=True), cl=True), mxw.inputs["Fac"]); ntw.links.new(trw.outputs["BSDF"], mxw.inputs[1]); ntw.links.new(emw.outputs["Emission"], mxw.inputs[2]); _out_bp(ntw, ow, mxw.outputs["Shader"], False)
    bm_w = bmesh.new(); uv_w = bm_w.loops.layers.uv.verify()
    for ph in (0.0, math.pi): _loft_uv(bm_w, [[bm_w.verts.new((rad * math.cos(th) + tr_r * math.cos(a), yv, rad * math.sin(th) + tr_r * math.sin(a))) for j in range(6) for a in (2.0 * math.pi * j / 6.0,)] for iu in range(36) for u in (iu / 35.0,) for yv, rad, th, tr_r in ((-L - 0.003 - 0.125 * u, R * (0.85 + 2.0 * u), ph + 2.5 * 2.0 * math.pi * u, 0.00055 * (1.0 + 1.3 * u)),)], uv_w)
    wake = _finish_fx("VFX_P21_RiflingWake", bm_w, wk_mat, col, trk, blur=True, recalc=True)
    for wa, wb in mach_wins:
        for fr in (wa, (wa + wb) // 2, wb): _kf(wake, fr, rotation_euler=Euler((0.0, 2.0 * math.pi * 6.0 * ((fr - wa) / float(max(1, wb - wa))), 0.0), "XYZ"))
    SA.set_fcurve_interp(wake, "LINEAR"); SA.set_fcurve_interp(wake, "CONSTANT", frames=[f_sh]); SA.keyframe_visibility(wake, mach_wins, total_frames=tf)
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": m_sparks, "muzzle_smoke": smokes, "mach_cone": mach, "rifling_wake": wake}
def _make_pcb_shard_mat(ref: Any) -> bpy.types.Material:
    m, nt = _new_mat("Mat_P21_DebrisPCB"); out, bs, tc, wv1, wv2, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexWave", "ShaderNodeTexWave", "ShaderNodeBump"))
    tc.object = ref; wv1.wave_type, wv1.bands_direction, wv1.inputs["Scale"].default_value, wv1.inputs["Distortion"].default_value = "BANDS", "X", 145.0, 0.45; wv2.wave_type, wv2.bands_direction, wv2.inputs["Scale"].default_value, wv2.inputs["Distortion"].default_value = "BANDS", "Y", 175.0, 0.40
    nt.links.new(tc.outputs["Object"], wv1.inputs["Vector"]); nt.links.new(tc.outputs["Object"], wv2.inputs["Vector"]); trc = _math(nt, "MAXIMUM", _mr(nt, wv1.outputs["Fac"], 0.84, 0.92, 0.0, 1.0), _mr(nt, wv2.outputs["Fac"], 0.86, 0.93, 0.0, 1.0), cl=True)
    nt.links.new(_mix(nt, "RGBA", trc, (0.016, 0.21, 0.068, 1.0), (0.94, 0.70, 0.15, 1.0)), bs.inputs["Base Color"]); nt.links.new(_mr(nt, trc, 0.0, 1.0, 0.04, 0.95), bs.inputs["Metallic"]); nt.links.new(_mr(nt, trc, 0.0, 1.0, 0.36, 0.16), bs.inputs["Roughness"])
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.10, 0.00012; nt.links.new(trc, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m
def _make_shard_bm(kind: int, sx: float, sy: float, sz: float, ph: float) -> Any:
    bm = bmesh.new()
    if kind in (0, 1):
        nv, hz = (8 if kind == 0 else 7), 0.5 * sz
        pts = [(0.5 * sx * r * math.cos(a), 0.5 * sy * r * math.sin(a), hz * (0.76 + 0.24 * math.sin(2.3 * i + ph))) for i in range(nv) for a in (2.0 * math.pi * i / nv + 0.24 * math.sin(ph + 1.7 * i),) for r in (0.50 + 0.48 * abs(math.cos(2.7 * i + ph)) - 0.14 * (i % 2),)]
        vt = [bm.verts.new((px + 0.06 * sx * math.cos(ph + i), py + 0.06 * sy * math.sin(ph - i), pz)) for i, (px, py, pz) in enumerate(pts)]
        vb = [bm.verts.new((px - 0.06 * sx * math.sin(ph + i), py - 0.06 * sy * math.cos(ph - i), -pz * (0.78 + 0.22 * math.cos(1.9 * i - ph)))) for i, (px, py, pz) in enumerate(pts)]
        ct, cb = bm.verts.new((0.12 * sx * math.cos(ph), 0.10 * sy * math.sin(ph), 1.04 * hz)), bm.verts.new((-0.10 * sx * math.sin(ph), -0.08 * sy * math.cos(ph), -1.00 * hz))
        [bm.faces.new(f) for i in range(nv) for j in ((i + 1) % nv,) for f in ((ct, vt[i], vt[j]), (cb, vb[j], vb[i]), (vt[i], vb[i], vb[j], vt[j]))]
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sz * 0.14, 0.00026), segments=1, profile=0.5, affect="EDGES", clamp_overlap=True); [setattr(f, "smooth", False) for f in list(bm.faces)]
    else:
        rows = [(bm.verts.new((px, -0.5 * sy * (0.75 + 0.25 * math.cos(4.0 * u + ph)), 0.0016 * (u - 0.5) ** 2)), bm.verts.new((px, 0.5 * sy * (0.55 + 0.45 * math.sin(math.pi * u + ph)), 0.0016 * (u - 0.5) ** 2))) for s in range(6) for u in (s / 5.0,) for px in ((u - 0.5) * sx,)]
        [bm.faces.new((rows[s][0], rows[s + 1][0], rows[s + 1][1], rows[s][1])) for s in range(5)]; bm.normal_update(); bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=sz); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sz * 0.14, 0.00024), segments=1, profile=0.5, affect="EDGES", clamp_overlap=True); [setattr(f, "smooth", False) for f in list(bm.faces)]
    return bm
def _build_shatter_rewind_and_sparks(col: Any, trk: Any, C: Any, tf: int) -> dict[str, Any]:
    """Bright cyan rewind rings (f491..540) + 18 3D jagged shards & wispy grey-amber smoke (f216..526) + 22 sparks & 10 chips (f842/960)."""
    f_sh, f_rw0, f_rw1, f_sfh, f_x1 = (int(C.EV[k]) for k in ("single_nokia_hit", "rewind_start", "rewind_end", "steel_frame_hit", "xray_end")); y_bk, z_ln, z_bn = float(C.Y_SINGLE_BACK), float(C.Z_LINE), float(getattr(C, "Z_BENCH", 0.880))
    m_rw, nt = _new_mat("Mat_P21_RewindCyanRing"); out, lw, em, tr, mx, mxf, fd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value = 0.45; _kf_val(fd, [(1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 2, 1.0), (f_rw1 - 3, 1.0), (f_rw1 + 1, 0.0), (tf, 0.0)], nt); em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.0, 0.78, 1.0, 1.0), 4.4
    nt.links.new(_math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 2.2, cl=True), mx.inputs["Fac"]); nt.links.new(em.outputs["Emission"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(fd.outputs[0], mxf.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mxf.inputs[1]); nt.links.new(mx.outputs["Shader"], mxf.inputs[2]); _out_bp(nt, out, mxf.outputs["Shader"], False)
    rw_root, rings_out = _empty("VFX_P21_RewindRoot", (0.0, 0.0, z_ln), col), []
    for i, (fa, fb) in enumerate(((f_rw0, f_rw0 + 22), (f_rw0 + 7, f_rw0 + 29), (f_rw0 + 14, f_rw0 + 36), (f_rw0 + 21, f_rw0 + 43), (f_rw1 - 22, f_rw1))):
        bm, nu, nv, rm, tr_m = bmesh.new(), 64, 16, 0.030, 0.0008  # Thin crisp 0.8mm cyan torus rim!
        grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (2.0 * math.pi * j / float(nv),)] for s in range(nu) for a in (2.0 * math.pi * s / float(nu),)]
        for s in range(nu):
            for j in range(nv): bm.faces.new((grid[s][j], grid[(s + 1) % nu][j], grid[(s + 1) % nu][(j + 1) % nv], grid[s][(j + 1) % nv])).smooth = True
        ro = _finish_fx(f"VFX_P21_RewindRing_{i:02d}", bm, m_rw, col, rw_root, blur=False, recalc=True)
        for fr in sorted(set(range(fa, fb + 1, 2)) | {fb}):
            u = (fr - fa) / float(max(1, fb - fa)); by = float(C.bullet_pos_at(float(fr))[1]); r_sc = (0.36 + 1.05 * u) * (1.0 - 0.45 * SA.smoothstep(0.76, 1.0, u)); _kf(ro, fr, location=Vector((0.0, (y_bk + 0.004) + ((by - 0.075) - (y_bk + 0.004)) * u, 0.0)), scale=Vector((r_sc, 1.0, r_sc)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, [(fa, fb)], total_frames=tf); rings_out.append(ro)
    rl = _pt_light("Light_P21_RewindCyanRim", col, trk, (0.06, 0.035, 0.045), (0.0, 0.78, 1.0), 0.05, True, [(1, 0.0), (f_rw0 - 1, 0.0), (f_rw0 + 3, 12.0), (f_rw1 - 4, 12.0), (f_rw1 + 1, 0.0), (tf, 0.0)], [(f_rw0, f_rw1)], tf)
    sh_root = _empty("VFX_P21_NokiaDebrisRoot", (0.0, y_bk, z_ln), col)
    s_mats = (_simple_mat(bpy.data.materials.new("Mat_P21_DebrisNavy"), sh_root, (0.024, 0.040, 0.084, 1.0), 0.0, 0.36, 360.0, 0.06, 0.0, 1.49), _make_pcb_shard_mat(sh_root), _simple_mat(bpy.data.materials.new("Mat_P21_DebrisSteel"), sh_root, (0.30, 0.33, 0.38, 1.0), 0.90, 0.26, 280.0, 0.05, 0.38, 1.45))
    shards, sh_kfs = [], sorted(set(range(f_sh, 234, 3)) | set(range(234, 249)) | set(range(250, 266, 3)) | set(range(266, 489, 8)) | set(range(f_rw0, 527, 2)) | {216, 240, 360, 488, f_rw0, 526})
    for k, (kind, adeg, sx, sy, sz, rv, yv, zb, spn, ph) in enumerate(_SHARDS):
        ang = math.radians(adeg); ca, sa = math.cos(ang), math.sin(ang); so = _finish_fx(f"VFX_P21_NokiaShard_{k:02d}", _make_shard_bm(kind, sx, sy, sz, ph), s_mats[kind], col, None, blur=True, recalc=True, shadow=True)
        for fr in sh_kfs:
            ff = float(fr); tau = (0.06 * SA.smoothstep(float(f_sh), 232.0, ff) + 0.72 * SA.smoothstep(232.0, 250.0, ff) + 0.22 * SA.smoothstep(250.0, 488.0, ff)) if fr <= 488 else (1.0 - SA.smoothstep(float(f_rw0), 524.0, ff))
            d = 1.0 - (1.0 - max(0.0, min(1.0, tau))) ** 1.45; r_o = 0.005 + rv * d; z_p = max(z_bn + 0.004, z_ln + r_o * sa + zb * d - 0.022 * tau * tau); sc = SA.smoothstep(float(f_sh), float(f_sh + 4), ff) * (1.0 - SA.smoothstep(518.0, 526.0, ff))
            _kf(so, fr, location=Vector((r_o * ca, y_bk + 0.002 + yv * d, z_p)), rotation_euler=Euler((ph + spn * tau, -ang + 0.65 * spn * tau, ang + 0.85 * spn * tau), "XYZ"), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(so, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(so, [(f_sh, 526)], total_frames=tf); shards.append(so)
    m_ism, nti = _new_mat("Mat_P21_ImpactSmoke"); oi, tci, spi, bsi, tri, mxi, fdi = (nti.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    tci.object = sh_root; nti.links.new(tci.outputs["UV"], spi.inputs["Vector"]); _kf_val(fdi, [(1, 0.0), (f_sh - 1, 0.0), (228, 0.35), (240, 1.0), (264, 0.86), (348, 0.26), (488, 0.20), (f_rw0 + 8, 0.55), (524, 0.0), (tf, 0.0)], nti)
    wn_i, u_is = _mr(nti, _wn(nti, tci.outputs["Object"], 22.0, 0.026, 40.0, 6.0), 0.42, 0.80, 0.0, 1.0), _math(nti, "MULTIPLY", _mr(nti, spi.outputs["X"], 0.0, 0.18, 0.0, 1.0), _mr(nti, spi.outputs["X"], 0.40, 1.0, 1.0, 0.0), cl=True)
    bsi.inputs["Roughness"].default_value = 0.98; (setattr(bsi.inputs["Specular IOR Level"], "default_value", 0.04) if "Specular IOR Level" in bsi.inputs else None); nti.links.new(_mix(nti, "RGBA", wn_i, (0.09, 0.082, 0.072, 1.0), (0.28, 0.24, 0.19, 1.0)), bsi.inputs["Base Color"])
    nti.links.new(_math(nti, "MULTIPLY", _math(nti, "POWER", _math(nti, "MAXIMUM", _abs_ni(nti), 1e-4), 2.2, cl=True), _math(nti, "MULTIPLY", _math(nti, "MULTIPLY", wn_i, u_is, cl=True), _math(nti, "MULTIPLY", fdi.outputs[0], 0.26, cl=True), cl=True), cl=True), mxi.inputs["Fac"]); nti.links.new(tri.outputs["BSDF"], mxi.inputs[1]); nti.links.new(bsi.outputs["BSDF"], mxi.inputs[2]); _out_bp(nti, oi, mxi.outputs["Shader"])
    imp_smokes = []
    for k, (ln, r0, r1, dx, dz, ph) in enumerate(((0.118, 0.006, 0.027, 0.008, 0.014, 0.4), (0.096, 0.005, 0.021, -0.016, 0.028, 2.3), (0.090, 0.005, 0.019, 0.018, -0.022, 4.1))):
        bm_i = bmesh.new(); _loft_uv(bm_i, [[bm_i.verts.new((dx * u + ru * lb * math.cos(a), 0.003 + ln * u, dz * (u ** 1.15) + ru * lb * math.sin(a))) for j in range(18) for a in (2.0 * math.pi * j / 18.0,) for lb in (1.0 + 0.30 * math.sin(3.0 * a + 5.2 * u + ph) + 0.16 * math.cos(5.0 * a - 3.8 * u),)] for i in range(20) for u in (i / 19.0,) for ru in (r0 + (r1 - r0) * (u ** 0.72),)], bm_i.loops.layers.uv.verify()); iso = _finish_fx(f"VFX_P21_ImpactSmoke_{k:02d}", bm_i, m_ism, col, sh_root, blur=True, recalc=True)
        for fr in (f_sh, 228, 240, 268, 348, 488, f_rw0, 512, 524): tau = SA.smoothstep(float(f_sh), 268.0, float(fr)) if fr <= 488 else (1.0 - SA.smoothstep(float(f_rw0), 524.0, float(fr))); sc = 0.25 + 0.95 * tau; _kf(iso, fr, location=Vector((0.0, 0.008 * tau, 0.0)), scale=Vector((sc, sc * 1.12, sc)))
        SA.set_fcurve_interp(iso, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(iso, [(f_sh, 524)], total_frames=tf); imp_smokes.append(iso)
    m_sp, nts = _new_mat("Mat_P21_SteelSparks"); osp, tcsp, spsp, emsp, trsp, mxsp = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcsp.outputs["UV"], spsp.inputs["Vector"]); sp_env = _math(nts, "MULTIPLY", _mr(nts, spsp.outputs["X"], 0.0, 0.65, 0.08, 1.0), _mr(nts, spsp.outputs["X"], 0.88, 1.0, 1.0, 0.0), cl=True)
    nts.links.new(_mix(nts, "RGBA", sp_env, (1.0, 0.16, 0.001, 1.0), (1.0, 0.36, 0.004, 1.0)), emsp.inputs["Color"]); nts.links.new(_mr(nts, sp_env, 0.0, 1.0, 7.5, 10.5), emsp.inputs["Strength"]); nts.links.new(_math(nts, "MULTIPLY", _math(nts, "POWER", _math(nts, "MAXIMUM", _abs_ni(nts), 1e-4), 1.35, cl=True), sp_env, cl=True), mxsp.inputs["Fac"]); nts.links.new(trsp.outputs["BSDF"], mxsp.inputs[1]); nts.links.new(emsp.outputs["Emission"], mxsp.inputs[2]); _out_bp(nts, osp, mxsp.outputs["Shader"], False)
    m_ch, ntc = _new_mat("Mat_P21_MoltenChips"); och, bsc = ntc.nodes.new("ShaderNodeOutputMaterial"), ntc.nodes.new("ShaderNodeBsdfPrincipled"); bsc.inputs["Base Color"].default_value, bsc.inputs["Metallic"].default_value, bsc.inputs["Roughness"].default_value = (0.36, 0.14, 0.04, 1.0), 0.85, 0.36
    if "Emission Color" in bsc.inputs: bsc.inputs["Emission Color"].default_value, bsc.inputs["Emission Strength"].default_value = (1.0, 0.18, 0.001, 1.0), 7.8
    _out_bp(ntc, och, bsc.outputs["BSDF"], False); sp_root, sparks, chips, f_w2 = _empty("VFX_P21_SteelSparksRoot", (0.0, 0.0, z_ln), col), [], [], 960
    def _clip_lens(dy_: float, dz_: float, rmax: float = 0.0245) -> tuple[float, float]: rr = math.hypot(dy_, dz_); return (dy_, dz_) if rr <= rmax else (dy_ * rmax / rr, dz_ * rmax / rr)
    def _rot_w(k_: int, wi_: int, dy_: float, dz_: float, rm: float) -> tuple[float, float]:
        if wi_ == 0: return _clip_lens(dy_, dz_, rm)
        th, sz_ = 0.55 * math.sin(2.1 * k_ + 0.9), (-1.0 if k_ % 3 == 0 else 1.0); c_, s_ = math.cos(th), math.sin(th); return _clip_lens(dy_ * c_ - dz_ * sz_ * s_, dy_ * s_ + dz_ * sz_ * c_, rm)
    for k, (w1o, w2o, dur, z0, dy, dz, x_out, sln, srad) in enumerate(_SPARKS):
        fa1, fb1, fa2, fb2 = max(820, f_sfh + w1o), min(912, f_sfh + w1o + dur), max(928, f_w2 + w2o), min(f_x1 - 2, f_w2 + w2o + dur); bm_s = bmesh.new()
        _loft_uv(bm_s, [[bm_s.verts.new((sr * math.cos(a), (u - 0.5) * sln, sr * math.sin(a))) for j in range(6) for a in (2.0 * math.pi * j / 6.0,)] for i in range(6) for u in (i / 5.0,) for sr in (max(0.00004, srad * (0.14 + 0.86 * (u ** 0.72)) * (1.0 - SA.smoothstep(0.84, 1.0, u))),)], bm_s.loops.layers.uv.verify()); sp = _finish_fx(f"VFX_P21_SteelSpark_{k:02d}", bm_s, m_sp, col, None, blur=False, recalc=True)
        for wi, (fa, fb) in enumerate(((fa1, fb1), (fa2, fb2))):
            by0, (dyc, dzc), y_j = float(C.bullet_pos_at(float(fa))[1]), _rot_w(k, wi, dy, dz, 0.0205 if wi == 0 else 0.0175), 0.0018 * math.cos(1.7 * k + wi)
            for fr in sorted(set(range(fa, fb + 1, 2)) | {fb}):
                u = (fr - fa) / float(max(1, fb - fa)); e = 1.0 - (1.0 - u) ** 1.45; vel = Vector((x_out - 0.0135, dyc, dzc - 0.015 * u))
                sc_r, sc_l = 0.50 + 0.45 * SA.smoothstep(0.0, 0.16, u) * (1.0 - SA.smoothstep(0.70, 1.0, u)), 0.45 + 0.68 * SA.smoothstep(0.0, 0.20, u) * (1.0 - 0.55 * SA.smoothstep(0.72, 1.0, u))
                _kf(sp, fr, location=Vector((SA.lerp(0.0135, x_out, e), by0 + y_j + dyc * e, z_ln + z0 + dzc * e - 0.0075 * u * u)), rotation_euler=vel.normalized().to_track_quat("Y", "Z").to_euler("XYZ"), scale=Vector((sc_r, sc_l, sc_r)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[fb1]); SA.keyframe_visibility(sp, [(fa1, fb1), (fa2, fb2)], total_frames=tf); sparks.append(sp)
    for k, (w1o, w2o, dur, z0, dy, dz, x_out, sz, ph) in enumerate(_CHIPS):
        fa1, fb1, fa2, fb2 = max(820, f_sfh + w1o), min(912, f_sfh + w1o + dur), max(928, f_w2 + w2o), min(f_x1 - 2, f_w2 + w2o + dur); bm_c = bmesh.new(); bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=sz)
        [setattr(v, "co", Vector((v.co.x * 0.55, v.co.y * 1.45, v.co.z * (0.75 + 0.45 * math.sin(3.0 * v.co.x / max(1e-5, sz) + ph))))) for v in bm_c.verts]; [setattr(f, "smooth", False) for f in bm_c.faces]; co = _finish_fx(f"VFX_P21_MoltenChip_{k:02d}", bm_c, m_ch, col, None, blur=False, recalc=True)
        for wi, (fa, fb) in enumerate(((fa1, fb1), (fa2, fb2))):
            by0, (dyc, dzc) = float(C.bullet_pos_at(float(fa))[1]), _rot_w(k + 5, wi, dy, dz, 0.0195)
            for fr in sorted(set(range(fa, fb + 1, 3)) | {fb}):
                u = (fr - fa) / float(max(1, fb - fa)); e = 1.0 - (1.0 - u) ** 1.5; sc = SA.smoothstep(0.0, 0.14, u) * (1.0 - SA.smoothstep(0.76, 1.0, u)); _kf(co, fr, location=Vector((SA.lerp(0.0132, x_out, e), by0 + 0.0015 + dyc * e, z_ln + z0 + dzc * e - 0.0065 * u * u)), rotation_euler=Euler((ph + 9.0 * u, -ph + 7.0 * u, 11.0 * u), "XYZ"), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(co, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(co, "CONSTANT", frames=[fb1]); SA.keyframe_visibility(co, [(fa1, fb1), (fa2, fb2)], total_frames=tf); chips.append(co)
    spl = _pt_light("Light_P21_SteelSparkFlash", col, trk, (0.016, 0.004, 0.008), (1.0, 0.22, 0.003), 0.018, False, [(1, 0.0), (f_sfh - 14, 0.0), (f_sfh, 0.65), (f_sfh + 24, 0.40), (924, 0.25), (960, 0.65), (f_x1 - 2, 0.0), (tf, 0.0)], [(f_sfh - 14, f_x1 - 2)], tf)
    return {"rewind_root": rw_root, "rewind_rings": rings_out, "rewind_light": rl, "debris_root": sh_root, "nokia_shards": shards, "impact_smoke": imp_smokes, "sparks_root": sp_root, "steel_sparks": sparks, "molten_chips": chips, "spark_light": spl}
def build_gun_and_vfx(col: Any = None, scene: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO Glock 9mm (charcoal VDI-30 polymer), grounded bench rest, 9mm FMJ, muzzle/Mach/rewind, jagged shards+smoke & 22 sparks."""
    if col is not None and hasattr(col, "render") and hasattr(col, "collection"): scene, col = col, scene
    scene = scene or bpy.context.scene; _ = env_root
    if C is None: import p21_contract as C  # noqa: PLC0415
    fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock = asset_bank.load_goyal_glock(scene, location=tuple(float(v) for v in C.GLOCK_ROOT_POS), rotation=(0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG)))); glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, frame, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockFrame"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P21_Bullet", bpy.data.meshes.new("Mesh_Hero_P21_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P21_Bullet"
    [bpy.data.actions.remove(a, do_unlink=True) for a in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]]; gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None: sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj = _patch_slide_and_build_rest(gun_col, slide, frame, tuple(float(v) for v in C.GLOCK_ROOT_POS), float(C.Z_LINE), float(getattr(C, "Z_BENCH", 0.880))); gun_meshes.append(rest_obj)
    crown_fn, casings = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, gun_col, C, fps, tf); sk_mush = _upgrade_bullet_9mm_y(bullet, C); trk, rim_lights = _animate_bullet_and_rim(bullet, sk_mush, fx_col, C, tf); mm, rw_fx = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, tf), _build_shatter_rewind_and_sparks(fx_col, trk, C, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "mushroom_key": sk_mush, "brass": (casings[0] if casings else casing), "brass_casings": casings, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw_fx}
