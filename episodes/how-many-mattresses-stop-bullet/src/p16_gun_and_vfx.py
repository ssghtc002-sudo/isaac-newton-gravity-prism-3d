"""p16_gun_and_vfx.py — S3-16 GOYAL S MO Glock 9mm, Tumbling 9mm FMJ, Muzzle/Mach/Rewind & Coil-Spark VFX (<= 350 lines)."""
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
_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.1017, 0.0, 0.0))
_MUZ_SPARKS = ((0.012, 0.008, 0.016, 0.010, 0.10, 0.34, 0.22), (0.014, -0.009, 0.020, 0.013, -0.12, 0.38, 0.26), (0.011, 0.011, 0.018, -0.008, 0.14, 0.32, -0.18), (0.014, -0.008, 0.022, -0.011, -0.11, 0.36, -0.20),
               (0.012, 0.012, 0.021, 0.012, 0.16, 0.35, 0.20), (0.011, -0.006, 0.023, 0.007, -0.08, 0.38, 0.16), (0.013, 0.005, 0.026, -0.004, 0.07, 0.42, -0.08), (0.012, -0.004, 0.024, 0.014, -0.06, 0.40, 0.24))
# 24 razor-thin molten coil-clip spark needles (len_m 2.8..9.2mm, 3.5x slimmer rad_m, vx, vy, vz, dly_f, life_f; r<=0.036m)
_COIL_SPARKS = ((0.0092, 0.00033, 0.048, 0.56, 0.34, 0, 28), (0.0085, 0.00031, 0.044, 0.62, 0.12, 0, 30), (0.0088, 0.00032, 0.046, 0.54, -0.30, 0, 29), (0.0078, 0.00030, 0.040, 0.46, 0.48, 0, 27),
                (0.0080, 0.00030, 0.042, 0.48, -0.45, 0, 26), (0.0072, 0.00028, 0.050, 0.36, 0.54, 0, 25), (0.0075, 0.00029, 0.046, 0.38, -0.52, 0, 26), (0.0070, 0.00028, 0.036, 0.64, -0.05, 0, 30),
                (0.0064, 0.00027, 0.042, 0.42, 0.24, 0, 24), (0.0066, 0.00027, 0.038, 0.44, -0.18, 0, 25), (0.0060, 0.00026, 0.032, 0.28, 0.58, 0, 23), (0.0062, 0.00026, 0.034, 0.30, -0.55, 0, 24),
                (0.0054, 0.00025, 0.044, 0.34, 0.40, 0, 22), (0.0056, 0.00025, 0.040, 0.32, -0.36, 0, 23), (0.0052, 0.00024, 0.028, 0.50, 0.04, 0, 27), (0.0048, 0.00024, 0.050, 0.22, 0.46, 0, 21),
                (0.0046, 0.00023, 0.046, 0.24, -0.42, 0, 22), (0.0042, 0.00022, 0.026, 0.18, 0.36, 0, 20), (0.0040, 0.00023, 0.036, 0.58, 0.22, 1, 25), (0.0038, 0.00023, 0.034, 0.54, -0.22, 1, 24),
                (0.0035, 0.00022, 0.030, 0.40, 0.44, 1, 23), (0.0032, 0.00022, 0.032, 0.38, -0.40, 1, 22), (0.0030, 0.00021, 0.040, 0.30, 0.10, 1, 21), (0.0028, 0.00021, 0.036, 0.28, -0.12, 1, 20))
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
def _simple_mat(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.34, spec: float | None = None) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if spec is not None: [setattr(bsdf.inputs[sk], "default_value", float(spec)) for sk in ("Specular IOR Level", "Specular") if sk in bsdf.inputs]
    [setattr(bsdf.inputs[zk], "default_value", 0.0) for zk in ("Coat Weight", "Sheen Weight") if zk in bsdf.inputs]
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _s2_dark_override(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, spec: float = 0.42, aniso: float = 0.0, bmp_s: float = 0.04, bmp_d: float = 0.0001, stipple: bool = False) -> None:
    if mat is None or not mat.use_nodes: return
    nt = mat.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None or not out.inputs["Surface"].is_linked: return
    orig = out.inputs["Surface"].links[0].from_socket; nt.links.remove(out.inputs["Surface"].links[0])
    bs, tc, bmp, mx, sv = (nt.nodes.new(t) for t in ("ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump", "ShaderNodeMixShader", "ShaderNodeValue"))
    if ref is not None: tc.object = ref
    bs.inputs["Base Color"].default_value, bs.inputs["Metallic"].default_value, bs.inputs["Roughness"].default_value = rgb, met, rgh
    [setattr(bs.inputs[k], "default_value", spec) for k in ("Specular IOR Level", "Specular") if k in bs.inputs]; [setattr(bs.inputs[k], "default_value", 0.0) for k in ("Coat Weight", "Sheen Weight") if k in bs.inputs]
    if aniso > 0.0 and "Anisotropic" in bs.inputs: bs.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, bmp_d
    if stipple: vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 2200.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); h = _math(nt, "ADD", _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.65), _math(nt, "MULTIPLY", _noise(nt, tc.outputs["Object"], 900.0, 5.5, 0.58).outputs["Fac"], 0.35), cl=True); nt.links.new(_mr(nt, h, 0.15, 0.85, 0.54, 0.68), bs.inputs["Roughness"]); nt.links.new(h, bmp.inputs["Height"])
    else: nt.links.new(_noise(nt, tc.outputs["Object"], 520.0, 5.5, 0.58).outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bs.inputs["Normal"]); _kf_val(sv, [(1, 0.0), (672, 0.0), (673, 1.0), (692, 1.0), (693, 0.0)], nt, "CONSTANT"); nt.links.new(sv.outputs[0], mx.inputs["Fac"]); nt.links.new(orig, mx.inputs[1]); nt.links.new(bs.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
def _patch_slide_and_build_rest(col: Any, slide: Any, glock_pos: tuple[float, float, float], z_line: float, tf: int = 1440) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Satin DLC slide + Beat-4 (673..692) charcoal VDI-30 polymer, brushed gunmetal slide/vise, grazing top-rear rim & brand rim."""
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_mat(m_dlc, slide, (0.016, 0.017, 0.020, 1.0), 0.88, 0.24, 650.0, 0.04, 0.34); _s2_dark_override(m_dlc, slide, (0.080, 0.085, 0.095, 1.0), 0.90, 0.25, 0.50, 0.45, 0.04, 0.0001)
    if (m_fde := bpy.data.materials.get("Mat_V37_GlockFrame_FDE")) is not None: _s2_dark_override(m_fde, bpy.data.objects.get("Hero_V27_GlockFrame") or slide, (0.011, 0.012, 0.014, 1.0), 0.0, 0.62, 0.14, 0.0, 0.22, 0.00025, True)
    if (m_hw := bpy.data.materials.get("Mat_V37_BlackHardware_Steel")) is not None: _s2_dark_override(m_hw, slide, (0.080, 0.085, 0.095, 1.0), 0.90, 0.25, 0.50, 0.45, 0.04, 0.0001)
    if (m_br := bpy.data.materials.get("Mat_V37_Brand_SatinGold")) is not None: _simple_mat(m_br, slide, (0.98, 0.82, 0.34, 1.0), 0.94, 0.17, 480.0, 0.02, 0.42)
    def _mk_rim(nm: str, keys: tuple[tuple[int, float], ...], ll_objs: tuple[str, ...] = (), loc: tuple[float, float, float] | None = None, tgt: tuple[float, float, float] | None = None, sz: tuple[float, float] = (0.14, 0.06), sp: float = 36.0, rgb: tuple[float, float, float] = (1.0, 0.94, 0.80), vd: bool = False, df: float | None = None) -> bpy.types.Object:
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sz[0], sz[1], rgb, keys[0][1]
        if hasattr(ld, "spread"): ld.spread = math.radians(sp)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = (0.0 if ll_objs else 0.05) if df is None else df
        [_kf(ld, fr, energy=en) for fr, en in keys]; SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
        rm = bpy.data.objects.new(nm, ld); rm.location = Vector(loc or (0.42, glock_pos[1] + 0.14, z_line + 0.03)); rm.rotation_euler = (Vector(tgt or (0.010, glock_pos[1] + 0.006, z_line - 0.001)) - rm.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); rm.visible_camera, rm.visible_diffuse, rm.visible_glossy = False, vd, True; col.objects.link(rm)
        if ll_objs and hasattr(rm, "light_linking"):
            llc = bpy.data.collections.get("LL_P16_BrandOnly") or bpy.data.collections.new("LL_P16_BrandOnly"); [llc.objects.link(ob) for onm in ll_objs if (ob := bpy.data.objects.get(onm)) is not None and ob.name not in llc.objects]; rm.light_linking.receiver_collection = llc
        return rm
    rim = _mk_rim("Light_P16_SlideBrandRim", ((1, 18.0), (78, 18.0), (79, 0.0), (tf, 0.0))); SA.keyframe_visibility(_mk_rim("Light_P16_S2BrandOnly", ((1, 0.0), (672, 0.0), (673, 6.5), (692, 6.5), (693, 0.0), (tf, 0.0)), ("Brand_V27_GoyalSMo", "Hero_V37_GoldShieldCrest")), [(673, 692)], total_frames=tf)
    SA.keyframe_visibility(_mk_rim("Light_P16_S2GunKeyRim", ((1, 0.0), (672, 0.0), (673, 9.0), (692, 9.0), (693, 0.0), (tf, 0.0)), (), (-0.06, glock_pos[1] - 0.44, z_line + 0.64), (0.0, glock_pos[1] + 0.02, z_line + 0.01), (0.24, 0.16), 32.0, (0.94, 0.96, 1.00), True, 0.35), [(673, 692)], total_frames=tf)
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
    for p0, p1, r0, r1, sg, mi in (((-0.028, 0.0, z_mag - 0.010), (0.040, 0.0, z_mag - 0.010), 0.0045, 0.0045, 24, 1), ((0.036, 0.0, z_mag - 0.010), (0.044, 0.0, z_mag - 0.010), 0.0085, 0.0080, 24, 1), ((0.040, -0.024, z_mag - 0.010), (0.040, 0.024, z_mag - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_mag - 0.155), (0.0, 0.0, z_mag - 0.072), 0.016, 0.016, 28, 1),
                                   ((0.0, 0.0, z_mag - 0.168), (0.0, 0.0, z_mag - 0.145), 0.025, 0.023, 28, 0), ((0.0, 0.0, 0.040), (0.0, 0.0, z_mag - 0.160), 0.023, 0.021, 32, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.046), 0.064, 0.046, 36, 0), *(((0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.0), (0.220 * math.cos(math.radians(d)), 0.220 * math.sin(math.radians(d)), 0.008), 0.016, 0.014, 20, 2) for d in (30.0, 150.0, 270.0))):
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Prop_P16_BallisticRest"); obj = bpy.data.objects.new("Prop_P16_BallisticRest", me)
    for nm, rgb, mt, rg, ns, bs, an in (("Mat_P16_RestBlk", (0.020, 0.022, 0.026, 1.0), 0.86, 0.28, 380.0, 0.04, 0.34), ("Mat_P16_RestSS", (0.58, 0.61, 0.65, 1.0), 0.96, 0.19, 260.0, 0.04, 0.34), ("Mat_P16_RestRubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0)):
        me.materials.append(_simple_mat(bpy.data.materials.new(nm), obj, rgb, mt, rg, ns, bs, an))
    _s2_dark_override(me.materials[0], obj, (0.055, 0.060, 0.070, 1.0), 0.88, 0.28, 0.50, 0.40, 0.04, 0.0001); bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector((glock_pos[0], glock_pos[1] - 0.077, 0.0)), True; _set_blur(obj, False); col.objects.link(obj); return obj, rim
def _upgrade_bullet_9mm_y(bullet: Any, C: Any) -> None:
    """Centered 48-seg 9x19mm FMJ copper jacket (+Y nose) + dark oxidized lead base (M=0.15, R=0.92, Spec=0.03)."""
    m_cu, nt = _new_mat("Mat_P16_BulletCopper"); out, bsdf, tc, mp, ao, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeAmbientOcclusion", "ShaderNodeBump"))
    tc.object, mp.inputs["Scale"].default_value = bullet, (28.0, 2.0, 28.0); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    ns_b, ns_w = _noise(nt, mp.outputs["Vector"], 130.0, 6.5, 0.58).outputs["Fac"], _noise(nt, tc.outputs["Object"], 36.0, 5.0, 0.60).outputs["Fac"]
    mf = _math(nt, "ADD", _math(nt, "MULTIPLY", ns_w, 0.65), _math(nt, "MULTIPLY", ns_b, 0.35), cl=True); ao.only_local, ao.inputs["Distance"].default_value = True, 0.004
    nt.links.new(_mix(nt, "RGBA", mf, (0.98, 0.66, 0.20, 1.0), (0.78, 0.44, 0.11, 1.0)), ao.inputs["Color"]); nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, 0.68, 1.0), "MULTIPLY"), bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.95; nt.links.new(_mr(nt, mf, 0.15, 0.85, 0.12, 0.23), bsdf.inputs["Roughness"])
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = 0.52
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.08, 0.00008; nt.links.new(ns_b, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m_ld = _simple_mat(bpy.data.materials.new("Mat_P16_BulletLeadBase"), bullet, (0.010, 0.010, 0.012, 1.0), 0.15, 0.92, 280.0, 0.12, 0.0, spec=0.03)
    L, R, n_seg, twist = float(getattr(C, "BULLET_LEN", 0.0155)), float(getattr(C, "BULLET_RAD", 0.00451)), 48, 2.0 * math.pi / 0.25; y_off = 0.5 * L
    prof = [(-0.990 * L, 0.30 * R, 1, False), (-0.990 * L, 0.62 * R, 1, False), (-0.990 * L, 0.76 * R, 1, False), (-0.993 * L, 0.77 * R, 0, False), (-1.000 * L, 0.79 * R, 0, False), (-1.000 * L, 0.91 * R, 0, False), (-0.993 * L, 0.97 * R, 0, True), (-0.968 * L, 0.996 * R, 0, True), (-0.820 * L, 1.000 * R, 0, True), (-0.675 * L, 1.000 * R, 0, True),
            (-0.665 * L, 0.982 * R, 0, True), (-0.652 * L, 1.000 * R, 0, True), (-0.365 * L, 1.000 * R, 0, True), (-0.348 * L, 0.990 * R, 0, True), *[(-0.348 * L * (1.0 - u), max(0.025, 0.990 * (max(0.0, 1.0 - (u ** 2.12)) ** 0.49)) * R, 0, True) for u in (0.12, 0.25, 0.38, 0.52, 0.65, 0.77, 0.87, 0.94, 0.985, 1.0)]]
    bm = bmesh.new(); rings = [[bm.verts.new((rad * math.cos(a), yv + y_off, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + ((SA.smoothstep(-0.93 * L, -0.89 * L, yv) * (1.0 - SA.smoothstep(-0.395 * L, -0.365 * L, yv))) if br >= 0.995 * R else 0.0) * (-0.000045 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)] for yv, br, _, _ in prof]
    c_base, c_nose = bm.verts.new((0.0, -0.990 * L + y_off, 0.0)), bm.verts.new((0.0, y_off, 0.0))
    for s in range(n_seg): sn = (s + 1) % n_seg; fb = bm.faces.new((c_base, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1; fn = bm.faces.new((rings[-1][sn], rings[-1][s], c_nose)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg): sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P16_Bullet"); me.materials.append(m_cu); me.materials.append(m_ld); bm.to_mesh(me); bm.free(); old = bullet.data; bullet.data = me
    if old is not None and old.users == 0: bpy.data.meshes.remove(old)
def _animate_glock_and_brass(gun_root: Any, slide: Any, barrel: Any, trigger: Any, casing: Any, C: Any, fps: int, tf: int) -> Any:
    """Slide blowback via C.gun_slide_recoil(f) on Shot 1 (f2) & Shot 2 (f680) + spinning brass at brass_casing_1/2."""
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
    """Animate Hero_P16_Bullet (hide 1B, clear 1D exit & Beat-2 rewind front of mattress, 0->88 deg tumble) + rim lights."""
    bullet.parent = None; bullet.matrix_parent_inverse.identity(); bullet.rotation_mode, bullet.visible_shadow = "QUATERNION", True; _set_blur(bullet, True)
    f_s1, f_rw0, f_rw1, f_s2, f_stp = (int(C.EV[k]) for k in ("shot1_fire", "rewind_start", "rewind_end", "shot2_fire", "bullet_stop"))
    b1b_a, b1b_b, y_sb, zl = int(C.BEATS["1B_FLIPPED_MATTRESS"][0]), int(C.BEATS["1B_FLIPPED_MATTRESS"][1]), float(C.Y_SINGLE_BACK), float(C.Z_LINE)
    def _bpos(fr: float) -> tuple[float, float, float]:
        if 392.0 < fr < 504.0:
            return (0.0, (y_sb + (1.155 - y_sb) * ((fr - 392.0) / 50.0)) if fr <= 442.0 else (1.155 + (1.720 - 1.155) * ((fr - 442.0) / 62.0)), zl)
        return C.bullet_pos_at(fr)
    spin, py0, smap, vlist = 0.0, float(_bpos(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(_bpos(float(fr))[1]); dy, py0 = py - py0, py
        if fr > 1 and abs(dy) < 0.75: spin += dy * (2.0 * math.pi / 0.14) * (1.0 - 0.85 * SA.smoothstep(924.0, float(f_stp), float(fr)))
        smap[fr] = spin; vlist.append((fr, bool(C.bullet_visible_at(fr)) and not (b1b_a <= fr <= b1b_b)))
    kfs = SA.collect_adaptive_keyframes(tf, C.HARD_CUT_PRE_FRAMES, base_step=2, dense_windows=[(1, f_s1 + 20), (390, 470), (f_rw0 - 2, f_rw1 + 4), (f_s2 - 2, f_stp + 8)])
    trk, phi = _empty("VFX_P16_BulletTrackRoot", _bpos(1.0), col), math.radians(22.0); tumble_axis, prev_q = Vector((math.cos(phi), 0.0, -math.sin(phi))), None
    for fr in kfs:
        pos, yaw_rad = Vector(_bpos(float(fr))), math.radians(float(C.bullet_tumble_yaw_deg(float(fr))))
        q: Quaternion = (Matrix.Rotation(yaw_rad, 3, tumble_axis) @ Matrix.Rotation(smap[fr], 3, "Y")).to_quaternion()
        if prev_q is not None and q.dot(prev_q) < 0.0: q = -q
        prev_q = q.copy()
        sc = (1.0 + 0.65 * (SA.smoothstep(392, 396, fr) * (1.0 - SA.smoothstep(462, 468, fr)))) if 392 <= fr <= 468 else ((1.0 + 0.65 * (SA.smoothstep(f_rw0, f_rw0 + 4, fr) * (1.0 - SA.smoothstep(f_rw1 - 4, f_rw1, fr)))) if f_rw0 <= fr <= f_rw1 else 1.0)
        _kf(bullet, fr, location=pos, rotation_quaternion=q, scale=Vector((sc, sc, sc))); _kf(trk, fr, location=pos)
    SA.set_fcurve_interp([bullet, trk], "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp([bullet, trk], "CONSTANT", frames=[max(1, f_s1 - 1), f_rw1, max(1, f_s2 - 1)])
    SA.keyframe_visibility(bullet, [(fr, v) for i, (fr, v) in enumerate(vlist) if i == 0 or v != vlist[i - 1][1]], total_frames=tf)
    ll_b = bpy.data.collections.get("LL_P16_BulletOnly") or bpy.data.collections.new("LL_P16_BulletOnly")
    if bullet.name not in ll_b.objects: ll_b.objects.link(bullet)
    ra, rb, rims = int(C.EV["bullet_cam_2"]) - 4, int(C.BEATS["5_XRAY_FOAM_STOP"][1]), []
    for nm, loc, rgb, en, en_hi in (("Light_P16_BulletWarmRim", (0.14, -0.02, 0.08), (1.00, 0.80, 0.50), 2.4, 2.2), ("Light_P16_BulletCoolRim", (-0.11, -0.02, 0.09), (0.76, 0.90, 1.00), 1.5, 1.2)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.color, ld.energy = "SQUARE", 0.06, rgb, 0.0
        if hasattr(ld, "spread"): ld.spread = math.radians(45.0)
        if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = 0.08
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk, Vector(loc), False, False, True; lo.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo)
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_b
        for fr, val in ((1, 0.0), (391, 0.0), (392, en_hi), (468, en_hi), (469, 0.0), (max(1, f_rw0 - 1), 0.0), (f_rw0, en_hi), (f_rw1, en_hi), (min(tf, f_rw1 + 1), 0.0), (max(1, ra - 1), 0.0), (ra, en), (rb, en), (min(tf, rb + 1), 0.0), (tf, 0.0)): _kf(ld, fr, energy=val)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, [(392, 468), (f_rw0, f_rw1), (ra, rb)], total_frames=tf); rims.append(lo)
    return trk, rims
def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float, s2_em: float = 14.5, ma2: float = 0.86) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], 26.0, 0.020, nsc, 6.0); ani = _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", ani, 2.2, cl=True), _math(nt, "POWER", _mr(nt, ns, soot, 0.72, 0.0, 1.0), 1.15, cl=True), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, (1.0, 0.14, 0.000, 1.0); cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = 0.76, (1.0, 0.64, 0.028, 1.0); cr.color_ramp.elements.new(soot + 0.45 * (0.76 - soot)).color = (1.0, 0.22, 0.002, 1.0)
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, 0.76, s0, s1), em.inputs["Strength"]); nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2])
    cr2, em2, mx2, mxs, sv = (nt.nodes.new(t) for t in ("ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeMixShader", "ShaderNodeMixShader", "ShaderNodeValue")); sc2 = soot
    cr2.color_ramp.elements[0].position, cr2.color_ramp.elements[0].color = sc2, (1.0, 0.08, 0.000, 1.0); cr2.color_ramp.elements[1].position, cr2.color_ramp.elements[1].color = 0.78, (1.0, 0.44, 0.001, 1.0); cr2.color_ramp.elements.new(sc2 + 0.48 * (0.78 - sc2)).color = (1.0, 0.22, 0.000, 1.0)
    f2 = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", ani, 2.0, cl=True), _mr(nt, ns, sc2, 0.72, 0.0, 1.0), cl=True), ma2, cl=True)
    nt.links.new(ns, cr2.inputs["Fac"]); nt.links.new(cr2.outputs["Color"], em2.inputs["Color"]); em2.inputs["Strength"].default_value = float(s2_em); nt.links.new(f2, mx2.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx2.inputs[1]); nt.links.new(em2.outputs["Emission"], mx2.inputs[2])
    _kf_val(sv, [(1, 0.0), (672, 0.0), (673, 1.0), (692, 1.0), (693, 0.0)], nt, "CONSTANT"); nt.links.new(sv.outputs[0], mxs.inputs["Fac"]); nt.links.new(mx.outputs["Shader"], mxs.inputs[1]); nt.links.new(mx2.outputs["Shader"], mxs.inputs[2]); _out_bp(nt, out, mxs.outputs["Shader"]); return mat
def _build_muzzle_and_mach(col: Any, crown_fn: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """3 nested molten amber-gold teardrop muzzle plumes (f2..6 & f680..684) + sparks + Facing^3.8 Mach cone."""
    f_s1, f_s2 = int(C.EV["shot1_fire"]), int(C.EV["shot2_fire"]); fw, sw = [(f_s1, f_s1 + 4), (f_s2, f_s2 + 4)], [(f_s1, f_s1 + 6), (f_s2, f_s2 + 6)]; muz = _empty("VFX_P16_MuzzleRoot", crown_fn(1.0), col)
    for fr in sorted({1, tf} | {f for sf in (f_s1, f_s2) for f in range(max(1, sf - 1), min(tf, sf + 28) + 1)}): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(muz, "CONSTANT", frames=[f_s1 + 28, max(1, f_s2 - 1)])
    mc, mo = _make_fire_mat("Mat_P16_MuzzleCore", muz, 12.5, 15.0, 0.44, 0.95, 42.0, 8.8, 0.88), _make_fire_mat("Mat_P16_MuzzleOuter", muz, 11.0, 13.5, 0.48, 0.82, 54.0, 6.2, 0.72); flashes: list[bpy.types.Object] = []
    for i, (nm, off, rx, ry, rz, tb, ph, mt) in enumerate((("VFX_P16_MuzzleCore", 0.018, 0.010, 0.022, 0.010, 0.22, 0.4, mc), ("VFX_P16_MuzzleJet", 0.032, 0.015, 0.034, 0.015, 0.24, 2.1, mo), ("VFX_P16_MuzzleSideFlare", 0.008, 0.024, 0.011, 0.024, 0.28, 4.2, mo))):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr = 1.0 + tb * (0.52 * math.sin(3.0 * ang + 3.8 * uy + ph) + 0.36 * math.cos(5.0 * ang - 5.2 * uy + ph)); env = 0.28 + 0.76 * math.sin(math.pi * (u01 ** 0.56)) - 0.36 * (u01 ** 1.7)
            v.co = Vector((rx * ux * env * tr, off + ry * uy, rz * uz * env * tr))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(nm, bm, mt, col, muz)
        for o_, sc in ((0, 1.05), (1, 1.24), (2, 1.10), (3, 0.64), (4, 0.28)): s = sc * (1.0 + 0.03 * i); _kf(fl, f_s1 + o_, scale=Vector((s * 0.94, s * 1.06, s * 0.94)))
        for o_, sc in ((0, 1.16), (1, 1.36), (2, 1.24), (3, 0.72), (4, 0.32)): s = sc * (1.0 + 0.03 * i); _kf(fl, f_s2 + o_, scale=Vector((s * 0.94, s * 1.14, s * 0.94)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(fl, "CONSTANT", frames=[f_s1 + 4, max(1, f_s2 - 1)]); SA.keyframe_visibility(fl, fw, total_frames=tf); flashes.append(fl)
    lk = [(1, 0.0), (tf, 0.0), (max(1, f_s1 - 1), 0.0), (f_s1, 300.0), (f_s1 + 1, 340.0), (f_s1 + 2, 240.0), (f_s1 + 3, 110.0), (f_s1 + 4, 45.0), (f_s1 + 5, 0.0), (f_s2 - 1, 0.0), (f_s2, 9.0), (f_s2 + 1, 11.0), (f_s2 + 2, 7.5), (f_s2 + 3, 4.0), (f_s2 + 4, 1.5), (f_s2 + 5, 0.0)]
    ml = _pt_light("Light_P16_MuzzleFlash", col, muz, (0.0, 0.032, 0.006), (1.0, 0.28, 0.008), 0.04, lk, fw, tf, "CONSTANT")
    _pt_light("Light_P16_S2MuzzleBounce", col, muz, (0.030, 0.095, 0.018), (1.0, 0.28, 0.008), 0.035, [(1, 0.0), (f_s2 - 1, 0.0), (f_s2, 14.0), (f_s2 + 1, 16.0), (f_s2 + 2, 14.0), (f_s2 + 3, 7.0), (f_s2 + 4, 3.0), (f_s2 + 5, 0.0), (tf, 0.0)], [(f_s2, f_s2 + 4)], tf, "CONSTANT", glossy=True)
    m_sp, nts = _new_mat("Mat_P16_MuzzleSpark"); os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 15.0; nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.24, 0.002, 1.0), (1.0, 0.66, 0.028, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 0.90, cl=True), mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"], False)
    sparks: list[bpy.types.Object] = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00080; _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.08 * rs), (0.2, 0.92 * rs), (0.42, rs), (0.5, 0.12 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P16_MuzzleSpark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)), Vector((x1, y1, z1)); sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for sf in (f_s1, f_s2):
            for o_, sc in ((0, 0.78), (1, 1.05), (4, 0.74), (6, 0.30)): _kf(sp, sf + o_, location=(p1 + vel * max(0.0, (o_ - 1) / float(fps)) if o_ >= 1 else p1 * 0.45), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(sp, "CONSTANT", frames=[f_s1 + 6, max(1, f_s2 - 1)]); SA.keyframe_visibility(sp, sw, total_frames=tf); sparks.append(sp)
    b1b_a, b1b_b = int(C.BEATS["1B_FLIPPED_MATTRESS"][0]), int(C.BEATS["1B_FLIPPED_MATTRESS"][1])
    m_wins, (mc_mat, ntm) = [(f_s1, b1b_a - 1), (b1b_b + 1, 391), (f_s2 + 5, int(C.EV["stack_entry"]))], _new_mat("Mat_P16_MachCone")
    om, tcm, spm, lwm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLayerWeight", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lwm.inputs["Blend"].default_value, mpm.inputs["Scale"].default_value = 0.42, (28.0, 7.0, 28.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _noise(ntm, mpm.outputs["Vector"], 8.0, 5.5, 0.62).outputs["Fac"]
    _kf_val(fdm, [(1, 0.0), (f_s1, 0.85), (f_s1 + 4, 1.0), (b1b_a - 1, 1.0), (b1b_a, 0.0), (b1b_b + 1, 1.0), (391, 1.0), (395, 1.95), (460, 1.95), (469, 0.0), (f_s2 + 4, 0.0), (f_s2 + 6, 0.85), (f_s2 + 10, 1.0), (738, 1.0), (743, 0.0)], ntm)
    y_nose = 0.5 * float(getattr(C, "BULLET_LEN", 0.0155)); y_fr, y_bk = -y_nose - 0.0015, -y_nose - 0.098
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], y_fr - 0.014, y_fr, 1.0, 0.0), _mr(ntm, spm.outputs["Y"], y_bk, y_fr - 0.014, 0.0, 1.0), cl=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", lwm.outputs["Facing"], 1e-4), 3.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.30, 0.80, 0.14, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.13, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.76, 0.94, 1.0, 1.0), 2.8; ntm.links.new(alf, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    def _mk_cone(nm: str, slope: float, wins: list[tuple[int, int]]) -> bpy.types.Object:
        bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for yv in (y_fr + (y_bk - y_fr) * u,) for rad in ((y_nose - yv) * slope,)], bm.loops.layers.uv.verify()); bm.normal_update()
        for f in bm.faces:
            c = f.calc_center_median()
            if f.normal.x * c.x + f.normal.z * c.z < 0.0: f.normal_flip()
        o = _finish_fx(nm, bm, mc_mat, col, trk, blur=True, recalc=False); SA.keyframe_visibility(o, wins, total_frames=tf); return o
    tcm.object = trk; mach, streak = _mk_cone("VFX_P16_MachCone", 0.325, m_wins), _mk_cone("VFX_P16_ExitMachStreak", 0.215, [(392, 468)])
    return {"muzzle_root": muz, "muzzle_flashes": flashes, "muzzle_light": ml, "muzzle_sparks": sparks, "mach_cone": mach, "exit_mach_streak": streak}
def _build_rewind_and_coil_vfx(col: Any, trk: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """Beat 2 pure cyan emission rewind rings (0.0014m, blur=True, em=9.5, clamp(0.45+0.50*Facing^1.4)) + 24 coil sparks."""
    f0, f1 = int(C.EV["rewind_start"]), int(C.EV["rewind_end"]); win, span = [(f0, f1)], float(max(1, f1 - f0))
    fd_k, (m_rw, nt) = [(max(1, f0 - 1), 0.0), (f0 + 4, 1.0), (f1 - 6, 1.0), (min(tf, f1 + 1), 0.0)], _new_mat("Mat_P16_RewindRing")
    out, lw, em, tr, mx, fd = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeLayerWeight", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    lw.inputs["Blend"].default_value = 0.50; _kf_val(fd, fd_k, nt); em.inputs["Color"].default_value = (0.0, 0.82, 1.0, 1.0)
    fres = _math(nt, "ADD", 0.45, _math(nt, "MULTIPLY", 0.50, _math(nt, "POWER", _math(nt, "MAXIMUM", lw.outputs["Facing"], 1e-4), 1.4, cl=True), cl=True), cl=True)
    nt.links.new(_math(nt, "MULTIPLY", 9.5, fd.outputs[0]), em.inputs["Strength"]); nt.links.new(_math(nt, "MULTIPLY", fres, fd.outputs[0], cl=True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"], True)
    rings_out, tr_m = [], 0.0014
    for i, (rm, yo, ph) in enumerate(((0.022, -0.002, 0.0), (0.036, 0.032, 2.1), (0.052, 0.074, 4.2))):
        bm, nu, nv = bmesh.new(), 64, 16; grid = [[bm.verts.new(((rm + tr_m * math.cos(b)) * math.cos(a), yo + tr_m * math.sin(b), (rm + tr_m * math.cos(b)) * math.sin(a))) for j in range(nv) for b in (2.0 * math.pi * j / float(nv),)] for s in range(nu) for a in (2.0 * math.pi * s / float(nu),)]
        for s in range(nu):
            s1 = (s + 1) % nu
            for j in range(nv): j1 = (j + 1) % nv; bm.faces.new((grid[s][j], grid[s1][j], grid[s1][j1], grid[s][j1])).smooth = True
        ro = _finish_fx(f"VFX_P16_RewindRing_{i}", bm, m_rw, col, trk, blur=True, recalc=True)
        for fr in range(f0, f1 + 1, 4): sc = (0.98 + 0.04 * math.sin(2.0 * math.pi * 2.2 * ((fr - f0) / span) + ph)) * (1.0 - 0.42 * SA.smoothstep(f1 - 8, f1, fr)); _kf(ro, fr, location=Vector((0.0, 0.0, 0.0)), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(ro, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ro, win, total_frames=tf); rings_out.append(ro)
    rld = bpy.data.lights.new("Light_P16_RewindCyanRim_Data", type="AREA"); rld.shape, rld.size, rld.color, rld.energy = "SQUARE", 0.045, (0.005, 0.55, 1.0), 0.0
    if hasattr(rld, "spread"): rld.spread = math.radians(35.0)
    if hasattr(rld, "diffuse_factor"): rld.diffuse_factor = 0.0
    rl = bpy.data.objects.new("Light_P16_RewindCyanRim", rld); rl.parent, rl.location = trk, Vector((0.09, -0.04, 0.05)); rl.rotation_euler = (-rl.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); rl.visible_camera, rl.visible_diffuse, rl.visible_glossy = False, False, True; col.objects.link(rl)
    if hasattr(rl, "light_linking") and (ll_b := bpy.data.collections.get("LL_P16_BulletOnly")): rl.light_linking.receiver_collection = ll_b
    for fr, val in ((1, 0.0), (f0 - 1, 0.0), (f0, 4.2), (f1, 4.2), (min(tf, f1 + 1), 0.0), (tf, 0.0)): _kf(rld, fr, energy=val)
    SA.set_fcurve_interp(rld, "CONSTANT"); SA.keyframe_visibility(rl, win, total_frames=tf)
    f_cc = int(C.EV["coil_clip"]); f_st, f_ce = max(1, f_cc - 2), min(tf, f_cc + 32)
    c_root, (m_cs, ntc) = _empty("VFX_P16_CoilSparkRoot", C.bullet_pos_at(float(f_cc)), col), _new_mat("Mat_P16_CoilSpark")
    oc, tcc, spc, emc, trc, mxc, wvc = (ntc.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    ntc.links.new(tcc.outputs["UV"], spc.inputs["Vector"]); _kf_val(wvc, [(max(1, f_st - 1), 0.0), (f_st, 1.0), (f_cc + 6, 1.0), (f_cc + 18, 0.72), (f_ce, 0.0)], ntc)
    emc.inputs["Color"].default_value = (1.0, 0.14, 0.001, 1.0); ntc.links.new(_math(ntc, "MULTIPLY", 7.2, wvc.outputs[0]), emc.inputs["Strength"])
    ntc.links.new(_math(ntc, "MULTIPLY", _math(ntc, "POWER", _math(ntc, "MAXIMUM", spc.outputs["X"], 1e-4), 0.30, cl=True), wvc.outputs[0], cl=True), mxc.inputs["Fac"])
    ntc.links.new(trc.outputs["BSDF"], mxc.inputs[1]); ntc.links.new(emc.outputs["Emission"], mxc.inputs[2]); _out_bp(ntc, oc, mxc.outputs["Shader"], False)
    coil_sparks, origin, drag = [], Vector((0.0045, 0.0035, 0.0030)), 6.0
    for k, (ln, rs, vx, vy, vz, dly, life) in enumerate(_COIL_SPARKS):
        bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.05 * rs), (-0.1, 0.42 * rs), (0.28, rs), (0.44, 0.72 * rs), (0.5, 0.05 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P16_CoilSpark_{k:02d}", bm, m_cs, col, c_root, blur=True); vel, fa, fb = Vector((vx, vy, vz)), f_st + dly, min(f_ce, f_st + dly + life)
        offs = sorted(set(list(range(0, min(5, fb - fa + 1))) + list(range(4, fb - fa + 1, 2)) + [fb - fa]))
        for off in offs:
            t, u = off / float(fps), off / float(max(1, fb - fa)); ed = (1.0 - math.exp(-drag * t)) / drag
            p, v_now = origin + vel * ed + Vector((0.0, 0.0, -0.55 * t * t)), vel * math.exp(-drag * t) + Vector((0.0, 0.0, -1.1 * t))
            rmax, r_yz = max(0.004, 0.0355 - 0.55 * ln), math.hypot(p.y, p.z)
            if r_yz > rmax: p = Vector((p.x, p.y * (rmax / r_yz), p.z * (rmax / r_yz)))
            sc = (0.85 + 0.25 * SA.smoothstep(0.0, 0.10, u)) * (1.0 - 0.78 * SA.smoothstep(0.50, 1.0, u)); _kf(sp, fa + off, location=p, rotation_euler=v_now.normalized().to_track_quat("Y", "Z").to_euler("XYZ"), scale=Vector((sc, sc * (1.05 - 0.30 * u), sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp, [(fa, fb)], total_frames=tf); coil_sparks.append(sp)
    cl = _pt_light("Light_P16_CoilSparkFlash", col, c_root, (0.012, 0.006, 0.006), (1.0, 0.22, 0.004), 0.012, [(1, 0.0), (f_st - 1, 0.0), (f_st, 2.4), (f_cc, 3.6), (f_cc + 4, 2.7), (f_cc + 14, 0.9), (f_cc + 22, 0.0), (tf, 0.0)], [(f_st, min(f_ce, f_cc + 22))], tf, "BEZIER", glossy=True)
    return {"rewind_rings": rings_out, "rewind_light": rl, "coil_spark_root": c_root, "coil_sparks": coil_sparks, "coil_spark_light": cl}
def build_gun_and_vfx(scene: Any, col: Any = None, C: Any = None, env_root: Any = None) -> dict[str, Any]:
    """Load GOYAL S MO ZEV/TTI Glock 9mm, grounded CNC bench rest, Hero_P16_Bullet & muzzle/Mach/rewind/coil-spark VFX."""
    _ = env_root
    if C is None: import p16_contract as C  # noqa: PLC0415
    fps, tf, fx_col = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1440)), (col or scene.collection)
    glock_pos, rot_z = tuple(float(v) for v in C.GLOCK_ROOT_POS), math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, rot_z))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet, casing = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    if bullet is None: bullet = bpy.data.objects.new("Hero_P16_Bullet", bpy.data.meshes.new("Mesh_Hero_P16_Bullet_Init")); fx_col.objects.link(bullet)
    else: bullet.name = "Hero_P16_Bullet"
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes: list[Any] = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None:
            sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet, casing) and o.type in ("MESH", "FONT"): o.hide_render = o.hide_viewport = False; _set_blur(o, False); gun_meshes.append(o)
    rest_obj, brand_rim = _patch_slide_and_build_rest(gun_col, slide, glock_pos, float(C.Z_LINE), tf); gun_meshes.extend((rest_obj, brand_rim))
    crown_fn = _animate_glock_and_brass(gun_root, slide, barrel, trigger, casing, C, fps, tf)
    for o in gun_meshes: SA.keyframe_visibility(o, [C.BEATS["1A_GLOCK_MACRO"], C.BEATS["2_REWIND_TRACK"], C.BEATS["4A_SHOT2_BULLET_CAM"]], total_frames=tf)
    _upgrade_bullet_9mm_y(bullet, C); trk, rim_lights = _animate_bullet_and_rim(bullet, fx_col, C, tf)
    mm, rw = _build_muzzle_and_mach(fx_col, crown_fn, trk, C, fps, tf), _build_rewind_and_coil_vfx(fx_col, trk, C, fps, tf)
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "brand_rim_light": brand_rim, "ballistic_rest": rest_obj, "gun_meshes": gun_meshes, "bullet": bullet, "brass": casing, "bullet_tracker": trk, "bullet_rim_lights": rim_lights, "crown_pos_fn": crown_fn, "muzzle_loc": crown_fn(1.0), **mm, **rw}
