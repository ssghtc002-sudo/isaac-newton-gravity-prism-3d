"""p15_weapons_vfx.py — S3-15 GOYAL S MO Glock 9mm, BlendKit M4 5.56mm, Rests, Bullets & Muzzle/Mach VFX (<= 350 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import asset_bank, cc0_assets, p15_contract as _C_DEFAULT, studio_animation as SA, studio_bullet_cinema as SBC  # noqa: E402

_BARREL_PIVOT_LOCAL, _BARREL_CROWN_IN_BARREL = Vector((-0.020, 0.0, 0.048)), Vector((0.0970, 0.0, 0.0))
_M4_BK_IDS = ("46da008d-7f35-4c3a-830a-c8d44ec7d430", "1376bffe-3bb9-44ce-813a-84b62c944e06")
_MUZ_SPARKS = ((0.016, 0.010, 0.020, 0.011, 0.14, 0.42, 0.24), (0.018, -0.010, 0.022, 0.013, -0.15, 0.44, 0.26), (0.017, 0.012, 0.021, -0.010, 0.17, 0.40, -0.20), (0.019, -0.009, 0.024, -0.012, -0.14, 0.43, -0.22), (0.020, 0.014, 0.026, 0.012, 0.19, 0.48, 0.20), (0.017, -0.007, 0.025, 0.008, -0.11, 0.45, 0.16), (0.022, 0.006, 0.028, 0.016, 0.09, 0.50, 0.28), (0.020, -0.005, 0.027, -0.015, -0.09, 0.48, -0.25))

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
    for i, v in zip(((2, 3) if dt == "FLOAT" else (6, 7)), (a, b)):
        setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i])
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
def _pt_light(nm: str, col: Any, parent: Any, loc: tuple[float, float, float], rgb: tuple[float, float, float], soft: float, keys: list[tuple[int, float]], wins: list[tuple[int, int]], tf: int) -> bpy.types.Object:
    ld = bpy.data.lights.new(f"{nm}_Data", type="POINT"); ld.color, ld.shadow_soft_size, ld.energy = rgb, soft, 0.0; lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_glossy = parent, Vector(loc), False; col.objects.link(lo)
    for fr, en in sorted(dict(keys).items()): _kf(ld, fr, energy=en)
    SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, wins, total_frames=tf); return lo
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
def _simple_metal(mat: Any, ref: Any, rgb: tuple[float, ...], met: float, rgh: float, n_sc: float, bmp_s: float = 0.04, aniso: float = 0.38) -> Any:
    mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, tc, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgb, met, rgh
    if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.0
    if "Anisotropic" in bsdf.inputs: bsdf.inputs["Anisotropic"].default_value = aniso
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = bmp_s, 0.0001; nt.links.new(_noise(nt, tc.outputs["Object"], n_sc, 5.5, 0.56).outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
def _make_vdi30_polymer(nm: str, ref: Any) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, bsdf, tc, vor, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexVoronoi", "ShaderNodeBump"))
    if ref is not None: tc.object = ref
    vor.inputs["Scale"].default_value = 950.0; nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    ns_f, ns_b = _noise(nt, tc.outputs["Object"], 550.0, 6.0, 0.62).outputs["Fac"], _noise(nt, tc.outputs["Object"], 68.0, 4.0, 0.55).outputs["Fac"]
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value, bsdf.inputs["IOR"].default_value = (0.0055, 0.0058, 0.0066, 1.0), 0.0, 0.45, 1.49; nt.links.new(_mix(nt, "RGBA", ns_b, (0.0045, 0.0048, 0.0056, 1.0), (0.0068, 0.0072, 0.0082, 1.0)), bsdf.inputs["Base Color"])
    for k, v in (("Specular IOR Level", 0.28), ("Specular Tint", (0.28, 0.31, 0.36, 1.0)), ("Diffuse Roughness", 0.34), ("Coat Weight", 0.0), ("Sheen Weight", 0.0)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(_mr(nt, ns_b, 0.2, 0.8, 0.42, 0.48), bsdf.inputs["Roughness"]); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.36, 0.00050
    nt.links.new(_math(nt, "ADD", _math(nt, "MULTIPLY", ns_f, 0.45), _math(nt, "MULTIPLY", vor.outputs["Distance"], 0.55), cl=True), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat

def _build_rest_mesh(nm: str, pfx: str, loc: tuple[float, float, float], boxes: list[Any], pads: list[Any], cyls: list[Any], col: Any, dark_anod: bool = False) -> bpy.types.Object:
    """Shared CNC-beveled dark anodized steel + machined shaft + rubber-pad grounded shooting rest builder."""
    bm = bmesh.new()
    for c, s, rot in boxes:
        rm = Euler(rot, "XYZ").to_matrix().to_4x4() if isinstance(rot, tuple) else Matrix.Rotation(rot, 4, "Z")
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ rm @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0020, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for f in list(bm.faces): f.material_index, f.smooth = 0, (f.calc_area() < 0.00020)
    prev_f = set(bm.faces)
    for c, s in pads:
        vp = set(bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)))["verts"])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in vp and e.verts[1] in vp], offset=0.0005, segments=1, affect="EDGES", clamp_overlap=True)
    for f in set(bm.faces) - prev_f: f.material_index, f.smooth = 2, False
    for p0, p1, r0, r1, sg, mi in cyls:
        v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0
        if dv.length < 1e-5: continue
        vs = set(bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sg, radius1=r0, radius2=r1, depth=dv.length, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4())["verts"])
        for f in list(bm.faces):
            if all(v in vs for v in f.verts): f.material_index, f.smooth = mi, (len(f.verts) <= 4)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(f"Mesh_{nm}"); obj = bpy.data.objects.new(nm, me)
    pal = (("AnodBlk", (0.032, 0.036, 0.042, 1.0), 0.88, 0.34, 420.0, 0.06, 0.38), ("DarkShaft", (0.032, 0.036, 0.042, 1.0), 0.88, 0.34, 320.0, 0.05, 0.42), ("Rubber", (0.012, 0.014, 0.016, 1.0), 0.0, 0.86, 480.0, 0.16, 0.0)) if dark_anod else (("BlkSteel", (0.022, 0.025, 0.030, 1.0), 0.88, 0.27, 360.0, 0.04, 0.36), ("Stainless", (0.56, 0.60, 0.65, 1.0), 0.96, 0.18, 260.0, 0.04, 0.40), ("Rubber", (0.015, 0.015, 0.017, 1.0), 0.02, 0.84, 420.0, 0.14, 0.0))
    for n, c, mt, rg, ns, bs, an in pal: me.materials.append(_simple_metal(bpy.data.materials.new(f"Mat_{pfx}_{n}"), obj, c, mt, rg, ns, bs, an))
    bm.to_mesh(me); bm.free(); obj.location, obj.visible_shadow = Vector(loc), True; _set_blur(obj, False); col.objects.link(obj); return obj

def _build_glock_rest(col: Any, glock_pos: tuple[float, float, float], z_line: float) -> bpy.types.Object:
    z_b, z_m, z_t = 0.900, z_line - 0.1195, z_line - 0.100; jh = z_t - (z_m - 0.001); jcz = z_m - 0.001 + 0.5 * jh
    boxes = [((0.0, 0.0, z_m - 0.010), (0.046, 0.062, 0.020), 0.0), ((-0.0165, 0.0, jcz), (0.010, 0.054, jh), 0.0), ((0.0165, 0.0, jcz), (0.010, 0.054, jh), 0.0), ((0.0, 0.0, z_m - 0.048), (0.030, 0.040, 0.058), 0.0), ((0.0, 0.0, z_b + 0.012), (0.116, 0.136, 0.024), 0.0), *(((0.130 * math.cos(math.radians(d)), 0.130 * math.sin(math.radians(d)), 0.020), (0.22, 0.028, 0.022), math.radians(d)) for d in (30.0, 150.0, 270.0))]
    pads = [((-0.0112, 0.0, jcz), (0.0022, 0.048, jh - 0.003)), ((0.0112, 0.0, jcz), (0.0022, 0.048, jh - 0.003))]
    cyls = [((-0.028, 0.0, z_m - 0.010), (0.042, 0.0, z_m - 0.010), 0.0045, 0.0045, 24, 1), ((0.038, 0.0, z_m - 0.010), (0.046, 0.0, z_m - 0.010), 0.0085, 0.0080, 24, 1), ((0.042, -0.024, z_m - 0.010), (0.042, 0.024, z_m - 0.010), 0.0032, 0.0032, 16, 1), ((0.0, 0.0, z_b + 0.020), (0.0, 0.0, z_m - 0.072), 0.017, 0.017, 28, 1), ((0.0, 0.0, 0.042), (0.0, 0.0, z_b + 0.004), 0.026, 0.022, 32, 0), ((0.0, 0.0, 0.0), (0.0, 0.0, 0.046), 0.064, 0.048, 36, 0)]
    return _build_rest_mesh("Prop_P15_GlockRest", "P15_GlockRest", (glock_pos[0], glock_pos[1] - 0.077, 0.0), boxes, pads, cyls, col)
def _build_rifle_rest(col: Any, x_f: float, y_f: float, z_f: float, x_r: float, y_r: float, z_r: float) -> bpy.types.Object:
    """Sculpted matte dark-anodized CNC tactical shooting rest: beveled Y-yoke rear cup (0mm gap) & sleek low-profile front saddle."""
    yc, z_rail = 0.5 * (y_f + y_r), 0.960; dy_f, dy_r = y_f - yc, y_r - yc
    boxes = [((0.0, 0.0, z_rail), (0.042, abs(y_f - y_r) + 0.064, 0.026), 0.0), ((0.0, 0.0, z_rail + 0.016), (0.028, abs(y_f - y_r) + 0.042, 0.008), 0.0), ((x_f, dy_f, z_f - 0.0085), (0.044, 0.034, 0.013), 0.0), ((x_f - 0.029, dy_f, z_f + 0.003), (0.006, 0.030, 0.014), (0.0, math.radians(-28.0), 0.0)), ((x_f + 0.029, dy_f, z_f + 0.003), (0.006, 0.030, 0.014), (0.0, math.radians(28.0), 0.0)), ((x_r, dy_r, z_r - 0.0090), (0.046, 0.036, 0.014), 0.0), ((x_r - 0.028, dy_r, z_r + 0.008), (0.007, 0.032, 0.024), (0.0, math.radians(-16.0), 0.0)), ((x_r + 0.028, dy_r, z_r + 0.008), (0.007, 0.032, 0.024), (0.0, math.radians(16.0), 0.0)), *(((0.16 * math.cos(math.radians(d)), 0.19 * math.sin(math.radians(d)), 0.020), (0.28, 0.030, 0.022), math.radians(d)) for d in (25.0, 155.0, 270.0))]
    pads = [((x_f, dy_f, z_f - 0.0015), (0.042, 0.030, 0.004)), ((x_r, dy_r, z_r - 0.0015), (0.038, 0.032, 0.004))]
    cyls = [((0.0, 0.0, 0.0), (0.0, 0.0, 0.052), 0.072, 0.052, 36, 0), ((0.0, 0.0, 0.048), (0.0, 0.0, z_rail - 0.012), 0.026, 0.022, 32, 0), ((x_f, dy_f, z_rail + 0.016), (x_f, dy_f, z_f - 0.014), 0.011, 0.010, 28, 1), ((x_r, dy_r, z_rail + 0.016), (x_r, dy_r, z_r - 0.015), 0.011, 0.010, 28, 1), ((x_f, dy_f, z_rail + 0.018), (x_f, dy_f, z_rail + 0.042), 0.021, 0.021, 24, 0), ((x_r, dy_r, z_rail + 0.018), (x_r, dy_r, z_rail + 0.042), 0.021, 0.021, 24, 0)]
    return _build_rest_mesh("Prop_P15_RifleRest", "P15_RifleRest", (0.0, yc, 0.0), boxes, pads, cyls, col, dark_anod=True)
def _lathe_bullet(nm: str, prof: list[tuple[float, float, int, bool]], mats: tuple[Any, ...], n_seg: int, twist: float, L: float, R: float) -> bpy.types.Mesh:
    bm, rings = bmesh.new(), []
    for yv, br, _, _ in prof:
        band = SA.smoothstep(-0.90 * L, -0.84 * L, yv) * (1.0 - SA.smoothstep(-0.42 * L, -0.37 * L, yv)) if (twist > 0.0 and br >= 0.995 * R) else 0.0
        rings.append([bm.verts.new((rad * math.cos(a), yv, rad * math.sin(a))) for s in range(n_seg) for a in (2.0 * math.pi * s / float(n_seg),) for rad in (br + band * (-0.000042 * SA.smoothstep(0.25, 0.55, math.cos(6.0 * (a - twist * (yv + L))))),)])
    cb, cn = bm.verts.new((0.0, prof[0][0], 0.0)), bm.verts.new((0.0, 0.0, 0.0))
    for s in range(n_seg):
        sn = (s + 1) % n_seg; fb = bm.faces.new((cb, rings[0][s], rings[0][sn])); fb.smooth, fb.material_index = False, 1
        fn = bm.faces.new((rings[-1][sn], rings[-1][s], cn)); fn.smooth, fn.material_index = True, 0
    for i in range(len(rings) - 1):
        for s in range(n_seg): sn = (s + 1) % n_seg; f = bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])); f.smooth, f.material_index = prof[i + 1][3], prof[i + 1][2]
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new(nm)
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh!
    bm.to_mesh(me); bm.free(); return me
def _build_bullets_and_mach(bullet9_obj: Any, col: Any, C: Any, tf: int) -> dict[str, Any]:
    """V38 144-seg ribbed 9mm Hero Bullet (1.38x flight / 1.00x X-ray) + gleaming 5.56mm + light-linked glossy rims + non-veiling Mach cone."""
    L5, R5 = float(C.BULLET556_LEN), float(C.BULLET556_RAD)
    b9 = bullet9_obj if bullet9_obj is not None else bpy.data.objects.new("Hero_P15_Bullet9", bpy.data.meshes.new("TmpB9")); b9.name = "Hero_P15_Bullet9"
    if b9.name not in col.objects: col.objects.link(b9)
    b9.parent = None; b9.matrix_parent_inverse.identity(); trk9 = _empty("VFX_P15_Bullet9Track", C.bullet_pos_at(2.0), col)
    v38_b9 = SBC.upgrade_to_v38_hero_bullet(b9, trk9, col, C, axis="+Y", prefix="P15", rim_windows=[(2, 558)], add_mushroom_sk="Mushroom", centered_y=False)
    sk_m = v38_b9["mushroom_sk"]
    for fr in (1, 233, 234, 290, 380, 460, 516, 558): sk_m.value = SA.smoothstep(234.0, 516.0, float(fr)); sk_m.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(b9.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    b5 = bpy.data.objects.new("Hero_P15_Bullet556", bpy.data.meshes.new("TmpB5")); col.objects.link(b5); mats5 = SBC._make_v38_bullet_mats(b5, prefix="P15_556")
    for nd in mats5[0].node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX": nd.inputs[6].default_value, nd.inputs[7].default_value = (0.86, 0.44, 0.075, 1.0), (0.20, 0.10, 0.020, 1.0)
    for nd in mats5[1].node_tree.nodes:
        if nd.type == "MIX" and getattr(nd, "data_type", "") == "RGBA" and getattr(nd, "blend_type", "") == "MIX": nd.inputs[6].default_value, nd.inputs[7].default_value = (0.060, 0.060, 0.065, 1.0), (0.112, 0.115, 0.125, 1.0)
        elif nd.type == "BSDF_PRINCIPLED": nd.inputs["Metallic"].default_value, nd.inputs["Roughness"].default_value = 0.82, 0.40
        elif nd.type == "MAP_RANGE": nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = (0.68, 1.0) if nd.inputs["To Max"].default_value > 0.9 else (0.36, 0.44)
        elif nd.type == "BUMP": nd.inputs["Strength"].default_value = 0.22
    prof5 = [(-0.989 * L5, 0.30 * R5, 1, True), (-0.992 * L5, 0.62 * R5, 1, True), (-0.996 * L5, 0.67 * R5, 0, True), (-1.000 * L5, 0.72 * R5, 0, True), (-1.000 * L5, 0.77 * R5, 0, True), (-0.994 * L5, 0.81 * R5, 0, True), (-0.840 * L5, 0.995 * R5, 0, True), (-0.618 * L5, 1.000 * R5, 0, True), (-0.610 * L5, 0.920 * R5, 2, True), (-0.592 * L5, 0.920 * R5, 2, True), (-0.584 * L5, 1.000 * R5, 0, True), (-0.555 * L5, 1.000 * R5, 0, True), *[(-0.555 * L5 * (1.0 - u), max(0.010, (max(0.0, 1.0 - (u ** 1.38)) ** 0.82)) * R5, 0, True) for u in (0.10, 0.22, 0.34, 0.46, 0.58, 0.70, 0.81, 0.90, 0.96, 1.0)]]
    old5 = b5.data; b5.data = _lathe_bullet("Mesh_Hero_P15_Bullet556", prof5, mats5, 96, 2.0 * math.pi / 0.18, L5, R5)
    if old5 is not None and old5.users == 0: bpy.data.meshes.remove(old5)
    for b in (b9, b5): b.rotation_mode, b.visible_shadow, b.scale = "XYZ", True, Vector((1.0, 1.0, 1.0)); _set_blur(b, True)
    s9, y9 = 0.0, float(C.bullet_pos_at(2.0)[1])
    for fr in SA.collect_adaptive_keyframes(558, [76, 174, 396], base_step=2, dense_windows=[(1, 80), (228, 250), (396, 412), (506, 524)]):
        p, sc9 = Vector(C.bullet_pos_at(float(fr))), float(C.bullet_hero_scale_at(float(fr)))
        s9 += max(0.0, p.y - y9) * (2.0 * math.pi / 0.12); y9 = p.y; _kf(b9, fr, location=p, rotation_euler=Euler((0.0, s9, 0.0), "XYZ"), scale=Vector((sc9, sc9, sc9))); _kf(trk9, fr, location=p)
    SA.set_fcurve_interp([b9, trk9], "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(b9, [(2, 558)], total_frames=tf)
    trk5, s5, y5 = _empty("VFX_P15_Bullet556Track", C.bullet_pos_at(714.0), col), 0.0, float(C.bullet_pos_at(714.0)[1])
    for fr in sorted({714, 1120} | set(range(714, 916)) | set(range(916, 1121, 2)) | set(range(910, 952)) | set(range(1042, 1066))):
        p, sc5 = Vector(C.bullet_pos_at(float(fr))), float(C.bullet556_hero_scale_at(float(fr)))
        s5 += max(0.0, p.y - y5) * (2.0 * math.pi / 0.09); y5 = p.y; _kf(b5, fr, location=p, rotation_euler=Euler((0.0, s5, 0.0), "XYZ"), scale=Vector((sc5, sc5, sc5))); _kf(trk5, fr, location=p)
    SA.set_fcurve_interp([b5, trk5], "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(b5, [(714, 1120)], total_frames=tf)
    f_mc0, f_mc1 = int(C.EV["rifle_cam"]), int(C.BEATS["4B_MACH_BULLET_CAM"][1]); mc_mat, ntm = _new_mat("Mat_P15_MachCone")
    om, tcm, spm, mpm, emm, trm, mxm, fdm = (ntm.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapping", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    mpm.inputs["Scale"].default_value = (18.0, 5.5, 18.0); ntm.links.new(tcm.outputs["Object"], spm.inputs["Vector"]); ntm.links.new(tcm.outputs["Object"], mpm.inputs["Vector"])
    nsm = _wn(ntm, mpm.outputs["Vector"], 6.0, 0.14, 10.0, 4.5); _kf_val(fdm, [(max(1, f_mc0 - 1), 0.0), (f_mc0 + 4, 1.0), (f_mc1 - 4, 1.0), (f_mc1, 0.0)], ntm)
    ax = _math(ntm, "MULTIPLY", _mr(ntm, spm.outputs["Y"], -0.048, -0.034, 1.0, 0.0), _math(ntm, "POWER", _math(ntm, "MAXIMUM", _mr(ntm, spm.outputs["Y"], -0.138, -0.048, 0.0, 1.0), 1e-4), 2.4, cl=True), cl=True)
    alf = _math(ntm, "MULTIPLY", _math(ntm, "MULTIPLY", _math(ntm, "POWER", _math(ntm, "MAXIMUM", _abs_ni(ntm), 1e-4), 2.8, cl=True), _math(ntm, "MULTIPLY", ax, _mr(ntm, nsm, 0.34, 0.80, 0.0, 1.0), cl=True), cl=True), _math(ntm, "MULTIPLY", fdm.outputs[0], 0.055, cl=True), cl=True)
    emm.inputs["Color"].default_value, emm.inputs["Strength"].default_value = (0.72, 0.88, 1.0, 1.0), 1.35; ntm.links.new(alf, mxm.inputs["Fac"]); ntm.links.new(trm.outputs["BSDF"], mxm.inputs[1]); ntm.links.new(emm.outputs["Emission"], mxm.inputs[2]); _out_bp(ntm, om, mxm.outputs["Shader"])
    bm = bmesh.new(); _loft_uv(bm, [[bm.verts.new((rad * math.cos(a), -0.034 - 0.104 * u, rad * math.sin(a))) for i in range(64) for a in (2.0 * math.pi * i / 64.0,)] for iu in range(16) for u in (iu / 15.0,) for rad in (0.0020 + 0.028 * (u ** 1.35),)], bm.loops.layers.uv.verify()); bm.normal_update()
    [f.normal_flip() for f in bm.faces if f.normal.x * f.calc_center_median().x + f.normal.z * f.calc_center_median().z < 0.0]
    mach = _finish_fx("VFX_P15_MachCone", bm, mc_mat, col, trk5, blur=True, recalc=False); tcm.object = mach; SA.keyframe_visibility(mach, [(f_mc0, f_mc1)], total_frames=tf)
    ll_b5, rims5 = (bpy.data.collections.get("LL_P15_Bullet556Only") or bpy.data.collections.new("LL_P15_Bullet556Only")), []
    if b5.name not in ll_b5.objects: ll_b5.objects.link(b5)
    for nm, loc, tgt_y, rgb, en, sz, df in (("L_P15_B556GoldKey", (0.18, 0.10, 0.14), -0.011, (1.00, 0.82, 0.44), 3.6, (0.14, 0.05), 0.0), ("L_P15_B556TopStrip", (0.02, 0.12, 0.20), -0.011, (1.00, 0.94, 0.84), 2.8, (0.04, 0.16), 0.0), ("L_P15_B556CoolRim", (-0.16, 0.10, 0.09), -0.011, (0.68, 0.88, 1.00), 2.0, (0.09, 0.05), 0.0), ("L_P15_B556UnderWarm", (0.14, 0.09, -0.10), -0.011, (1.00, 0.74, 0.36), 1.8, (0.10, 0.05), 0.0), ("L_P15_B556RearBase", (-0.08, -0.18, -0.01), -L5, (0.86, 0.90, 0.98), 2.4, (0.22, 0.18), 0.25)):
        ld = bpy.data.lights.new(f"{nm}_Data", type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sz[0], sz[1], rgb, en
        for ak, av in (("spread", math.radians(52.0)), ("diffuse_factor", df)): (setattr(ld, ak, av) if hasattr(ld, ak) else None)
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location, lo.visible_camera, lo.visible_diffuse, lo.visible_glossy = trk5, Vector(loc), False, (df > 0.0), True
        lo.rotation_euler = (Vector((0.0, tgt_y, 0.0)) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_b5
        col.objects.link(lo); SA.keyframe_visibility(lo, [(714, 1044)], total_frames=tf); rims5.append(lo)
    return {"bullet9": b9, "bullet9_tracker": trk9, "bullet556": b5, "bullet556_tracker": trk5, "mach_cone": mach, "bullet_rim_lights": [*v38_b9["rim_lights"], *rims5]}
def _make_fire_mat(nm: str, root: Any, s0: float, s1: float, soot: float, ma: float, nsc: float, c0: tuple[float, ...] = (1.0, 0.24, 0.002, 1.0), c1: tuple[float, ...] = (1.0, 0.70, 0.036, 1.0), ni_p: float = 2.0, ws: float = 18.0, wa: float = 0.016, hi: float = 0.72) -> bpy.types.Material:
    mat, nt = _new_mat(nm); out, tc, cr, em, tr, mx = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tc.object = root; ns = _wn(nt, tc.outputs["Object"], ws, wa, nsc, 5.5)
    fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", _math(nt, "POWER", _math(nt, "MAXIMUM", _abs_ni(nt), 1e-4), ni_p, cl=True), _mr(nt, ns, soot, hi, 0.0, 1.0), cl=True), ma, cl=True)
    cr.color_ramp.elements[0].position, cr.color_ramp.elements[0].color = soot, c0; cr.color_ramp.elements[1].position, cr.color_ramp.elements[1].color = hi, c1
    nt.links.new(ns, cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], em.inputs["Color"]); nt.links.new(_mr(nt, ns, soot, hi, s0, s1), em.inputs["Strength"]); nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(em.outputs["Emission"], mx.inputs[2]); _out_bp(nt, out, mx.outputs["Shader"]); return mat
def _spawn_muzzle_plume(col: Any, tag: str, crown_fn: Any, f0: int, f1: int, sc_m: float, l_pk: float, fps: int, tf: int, vibrant: bool = True, y_sc: float = 1.0, y_off: float = 0.0) -> dict[str, Any]:
    """3 nested organic teardrop amber-gold muzzle plumes + keyed point light + blazing hot spark streaks flush on barrel crown."""
    muz, dur = _empty(f"VFX_P15_{tag}MuzzleRoot", crown_fn(float(f0)), col), max(1, f1 - f0)
    for fr in range(max(1, f0 - 1), min(tf, f1 + 12) + 1): _kf(muz, fr, location=Vector(crown_fn(float(fr))))
    SA.set_fcurve_interp(muz, "BEZIER", handle_type="AUTO_CLAMPED")
    c0, c1 = ((1.0, 0.28, 0.003, 1.0), (1.0, 0.72, 0.042, 1.0)) if vibrant else ((1.0, 0.18, 0.002, 1.0), (1.0, 0.56, 0.018, 1.0))
    mc = _make_fire_mat(f"Mat_P15_{tag}MuzzleCore", muz, 12.0, 16.0, 0.44, 0.84, 28.0, c0, c1, 2.3, 20.0, 0.022, 0.74)
    mo = _make_fire_mat(f"Mat_P15_{tag}MuzzleOuter", muz, 9.5, 13.5, 0.48, 0.62, 34.0, c0, c1, 2.5, 24.0, 0.024, 0.76)
    shells, flashes = (("Core", 0.018, 0.018, 0.022, 0.018, 0.30, 0.4, mc), ("Jet", 0.034, 0.026, 0.036, 0.026, 0.36, 2.1, mo), ("SideFlare", 0.014, 0.038, 0.022, 0.038, 0.38, 4.2, mo)), []
    for i, (suf, off, rx, ry, rz, tb, ph, mt) in enumerate(shells):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=22, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = float(v.co.x), float(v.co.y), float(v.co.z); ang, u01 = math.atan2(uz, ux), max(0.0, 0.5 * (uy + 1.0))
            tr = 1.0 + tb * (0.46 * math.sin(3.0 * ang + 3.2 * uy + ph) + 0.34 * math.cos(5.0 * ang - 4.6 * uy + ph) + 0.20 * math.sin(7.0 * ang + 2.4 * uy))
            env = (0.48 + 0.62 * math.sin(math.pi * (u01 ** 0.72))) * (1.0 - 0.18 * (u01 ** 1.8))
            yc = (off + ry * uy * (1.0 + 0.24 * tb * math.cos(4.0 * ang + ph))) * sc_m * y_sc + y_off
            v.co = Vector((rx * sc_m * ux * env * tr, yc if yc >= y_off - 0.006 else (y_off - 0.006 + 0.25 * (yc - (y_off - 0.006))), rz * sc_m * uz * env * tr))
        for f in bm.faces: f.smooth = True
        fl = _finish_fx(f"VFX_P15_{tag}Muzzle{suf}", bm, mt, col, muz)
        for fr in range(f0, f1 + 1):
            u = (fr - f0) / float(dur); sc = (1.04 + 0.24 * math.sin(math.pi * min(1.0, u * 1.15)) - 0.62 * (u ** 2.0)) * (1.0 + 0.03 * i); _kf(fl, fr, scale=Vector((sc * 0.98, sc * 1.04, sc * 0.98)))
        SA.set_fcurve_interp(fl, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(fl, [(f0, f1)], total_frames=tf); flashes.append(fl)
    lk = [(1, 0.0), (max(1, f0 - 1), 0.0), (min(tf, f1 + 1), 0.0), (tf, 0.0), *[(fr, l_pk * max(0.24, math.sin(math.pi * min(1.0, 0.25 + 0.75 * ((fr - f0) / float(dur)))))) for fr in range(f0, f1 + 1)]]
    ml = _pt_light(f"Light_P15_{tag}MuzzleFlash", col, muz, (0.0, 0.040 * sc_m, 0.008), (1.0, 0.48, 0.04), 0.055, lk, [(f0, f1)], tf)
    m_sp, nts = _new_mat(f"Mat_P15_{tag}Spark"); os_, tcs, sps, ems, trs, mxs = (nts.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    nts.links.new(tcs.outputs["UV"], sps.inputs["Vector"]); ems.inputs["Strength"].default_value = 18.5; nts.links.new(_mix(nts, "RGBA", sps.outputs["X"], (1.0, 0.34, 0.005, 1.0), (1.0, 0.80, 0.070, 1.0)), ems.inputs["Color"])
    nts.links.new(_math(nts, "POWER", _math(nts, "MAXIMUM", sps.outputs["X"], 1e-4), 1.1, cl=True), mxs.inputs["Fac"]); nts.links.new(trs.outputs["BSDF"], mxs.inputs[1]); nts.links.new(ems.outputs["Emission"], mxs.inputs[2]); _out_bp(nts, os_, mxs.outputs["Shader"], False)
    sparks = []
    for k, (ln, x1, y1, z1, vx, vy, vz) in enumerate(_MUZ_SPARKS):
        bm, rs = bmesh.new(), 0.00105 * sc_m; _loft_uv(bm, [[bm.verts.new((rr * math.cos(a), uy * ln * sc_m, rr * math.sin(a))) for s in range(8) for a in (2.0 * math.pi * s / 8.0,)] for uy, rr in ((-0.5, 0.10 * rs), (0.2, 0.94 * rs), (0.42, rs), (0.5, 0.14 * rs))], bm.loops.layers.uv.verify())
        sp = _finish_fx(f"VFX_P15_{tag}Spark_{k:02d}", bm, m_sp, col, muz); vel, p1 = Vector((vx, vy, vz)) * sc_m, Vector((x1, y1, z1)) * sc_m; sp.rotation_euler = vel.to_track_quat("Y", "Z").to_euler("XYZ")
        for o_, sc in ((0, 1.05), (1, 1.18), (3, 0.82), (min(6, dur + 2), 0.30)): _kf(sp, f0 + o_, location=(p1 + vel * (max(0.32, float(o_)) / float(fps))), scale=Vector((sc, sc, sc)))
        SA.set_fcurve_interp(sp, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(sp, [(f0, min(tf, f1 + 2))], total_frames=tf); sparks.append(sp)
    return {"root": muz, "flashes": flashes, "light": ml, "sparks": sparks}

def _build_brass_556(col: Any, ej_loc: Vector, f_fire: int, f_peak: int, fps: int, tf: int) -> bpy.types.Object:
    bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(a), y - 0.022, r * math.sin(a))) for s in range(36) for a in (2.0 * math.pi * s / 36.0,)] for y, r in ((0.0, 0.0047), (0.0014, 0.0047), (0.0018, 0.0040), (0.0030, 0.0047), (0.0365, 0.0044), (0.0405, 0.0031), (0.0445, 0.0031))]
    cb, ct = bm.verts.new((0.0, -0.022, 0.0)), bm.verts.new((0.0, 0.0225, 0.0))
    for s in range(36): sn = (s + 1) % 36; bm.faces.new((cb, rings[0][s], rings[0][sn])).smooth = False; bm.faces.new((rings[-1][sn], rings[-1][s], ct)).smooth = False
    for i in range(len(rings) - 1):
        for s in range(36): sn = (s + 1) % 36; bm.faces.new((rings[i][sn], rings[i][s], rings[i + 1][s], rings[i + 1][sn])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); me = bpy.data.meshes.new("Mesh_Hero_P15_Brass556"); obj = bpy.data.objects.new("Hero_P15_Brass556", me)
    me.materials.append(_simple_metal(bpy.data.materials.new("Mat_P15_Brass556"), obj, (0.94, 0.72, 0.24, 1.0), 0.95, 0.18, 220.0, 0.04, 0.45)); bm.to_mesh(me); bm.free()
    obj.rotation_mode, obj.visible_shadow = "XYZ", True; _set_blur(obj, True); col.objects.link(obj); fa, fb, vel = f_fire + 2, min(tf, f_peak + 16), Vector((0.52, -0.18, 1.05))
    for off in range(0, fb - fa + 1):
        t = off / float(fps); ang = 12.5 * 2.0 * math.pi * t; _kf(obj, fa + off, location=ej_loc + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.30 + 0.82 * ang, -0.22 + 0.56 * ang, 0.48 - 0.92 * ang), "XYZ"))
    SA.set_fcurve_interp(obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(obj, [(fa, fb)], total_frames=tf); return obj

def _load_and_orient_rifle(col: Any, C: Any, fps: int, tf: int) -> dict[str, Any]:
    """Load BlendKit Modular M4 Rifle (HK416 fallback), apply VDI-30 polymer & Type III gunmetal, seat flush on CNC rest."""
    rifle_root = None
    for aid in _M4_BK_IDS:
        try: rifle_root = cc0_assets.load_blendkit_model(aid, root_name="Hero_P15_M4Rifle", collection=col, target_max_dim_m=0.76, ground_z0=False); break
        except Exception: continue
    if rifle_root is None: raise RuntimeError("Failed to load BlendKit M4 / HK416 rifle")
    for ch in list(rifle_root.children_recursive):
        if ch.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"): bpy.data.objects.remove(ch, do_unlink=True)
    meshes = [o for o in rifle_root.children_recursive if o.type == "MESH"]
    m_poly, m_gun, m_brl = _make_vdi30_polymer("Mat_P15_M4Polymer", rifle_root), _simple_metal(bpy.data.materials.new("Mat_P15_M4Gunmetal"), rifle_root, (0.032, 0.035, 0.042, 1.0), 0.90, 0.28, 380.0, 0.06, 0.48), _simple_metal(bpy.data.materials.new("Mat_P15_M4Barrel"), rifle_root, (0.028, 0.031, 0.038, 1.0), 0.90, 0.27, 340.0, 0.05, 0.52)
    for o in meshes:
        _set_blur(o, False); onl = o.name.lower(); is_poly, is_brl = (onl == "stock" or any(k in onl for k in ("pistol_grip", "gas_block", "handguard", "grip", "forend"))), any(k in onl for k in ("barrel", "flash", "muzzle"))
        if not o.data.materials: o.data.materials.append(m_poly if is_poly else (m_brl if is_brl else m_gun))
        for idx, m in enumerate(o.data.materials): o.data.materials[idx] = m_poly if (is_poly or (m is not None and "borracha" in m.name.lower())) else (m_brl if is_brl else m_gun)
        for sl in o.material_slots:
            if sl.link != "DATA": sl.link = "DATA"
    bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    rx0 = (0.0, -0.5 * math.pi, math.pi) if (max(p.x for p in pts) - min(p.x for p in pts)) > (max(p.z for p in pts) - min(p.z for p in pts)) * 1.35 else (0.0, 0.0, math.pi)
    rifle_root.rotation_euler = Euler(rx0, "XYZ"); bpy.context.view_layer.update()
    barrels = [o for o in meshes if any(k in o.name.lower() for k in ("rifle_barrel", "flash hider", "barrel"))]
    b_cs = [(barrels[0] if barrels else max(meshes, key=lambda m: max((m.matrix_world @ Vector(c)).y for c in m.bound_box))).matrix_world @ Vector(c) for c in (barrels[0] if barrels else max(meshes, key=lambda m: max((m.matrix_world @ Vector(c)).y for c in m.bound_box))).bound_box]
    base_loc = Vector((-0.5 * (min(p.x for p in b_cs) + max(p.x for p in b_cs)), float(C.Y_MUZZLE_RIFLE) - max(p.y for p in b_cs), float(C.Z_LINE) - 0.5 * (min(p.z for p in b_cs) + max(p.z for p in b_cs))))
    rifle_root.location = base_loc; bpy.context.view_layer.update()
    def _band_xz(objs: list[Any], yc_: float, hw: float, fb_z: float) -> tuple[float, float]:
        vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices if abs((o.matrix_world @ v.co).y - yc_) <= hw]
        if not vs: return (0.0, fb_z)
        zmn = min(p.z for p in vs); bxs = [p.x for p in vs if p.z <= zmn + 0.020]; return (0.5 * (min(bxs) + max(bxs)), zmn)
    y_f, y_r = float(C.Y_MUZZLE_RIFLE) - 0.295, float(C.Y_MUZZLE_RIFLE) - 0.635
    x_f, z_f = _band_xz([o for o in meshes if any(k in o.name.lower() for k in ("gas_block", "handguard"))] or meshes, y_f, 0.014, float(C.Z_LINE) - 0.033)
    x_r, z_r = _band_xz([o for o in meshes if o.name.lower() in ("stock", "stock_release_lever")] or meshes, y_r, 0.014, float(C.Z_LINE) - 0.054)
    rest_r, f_rk, f_rf = _build_rifle_rest(col, x_f, y_f, z_f, x_r, y_r, z_r), int(C.EV["rifle_rack"]), int(C.EV["rifle_fire"])
    for fr in sorted({559, tf} | set(range(f_rk - 2, f_rk + 20)) | set(range(f_rf - 2, min(tf, f_rf + 28) + 1))):
        dy = float(C.rifle_recoil_y(float(fr))); rk = -0.008 * math.sin(math.pi * SA.clamp((fr - f_rk) / 14.0, 0.0, 1.0)) if f_rk <= fr <= f_rk + 14 else 0.0; w = min(1.0, abs(dy) / 0.048)
        _kf(rifle_root, fr, location=base_loc + Vector((0.0, dy + rk, 0.0015 * w)), rotation_euler=Euler((rx0[0] + math.radians(1.9 * w), rx0[1], rx0[2]), "XYZ"))
    SA.set_fcurve_interp(rifle_root, "BEZIER", handle_type="AUTO_CLAMPED")
    for o in [*meshes, rest_r]: SA.keyframe_visibility(o, [(559, tf)], total_frames=tf)
    brass5 = _build_brass_556(col, Vector((0.024, float(C.Y_MUZZLE_RIFLE) - 0.405, float(C.Z_LINE) + 0.004)), f_rf, int(C.EV["brass_casing_2"]), fps, tf)
    def _crown_r(fr: float) -> tuple[float, float, float]:
        dy = float(C.rifle_recoil_y(float(fr))); return (0.0, float(C.Y_MUZZLE_RIFLE) + dy, float(C.Z_LINE) + 0.003 * min(1.0, abs(dy) / 0.048))
    return {"rifle_root": rifle_root, "rifle_meshes": meshes, "rifle_rest": rest_r, "brass556": brass5, "rifle_crown_fn": _crown_r}

def _build_weapon_station_lights(col: Any, C: Any, tf: int) -> list[bpy.types.Object]:
    out_l, zl = [], float(C.Z_LINE)
    if (wk := bpy.data.objects.get("L_P15_WeaponKey3800K")) is not None: SA.keyframe_visibility(wk, [(77, 558), (769, tf)], total_frames=tf)
    for nm, ltype, loc, tgt, rgb, en, sz, sp, wins, df, sf in (
        ("Light_P15_WeaponKey", "AREA", (0.58, -1.68, 1.88), (0.0, -1.48, zl - 0.02), (1.0, 0.88, 0.72), 12.0, (0.32, 0.24), 48.0, [(1, 76)], 0.18, 1.35),
        ("Light_P15_WeaponRim", "AREA", (-0.82, -1.92, 1.66), (0.0, -1.52, zl - 0.01), (0.68, 0.88, 1.0), 36.0, (0.36, 0.20), 68.0, [(1, 76)], 0.10, 1.50),
        ("L_P15_M4Key", "AREA", (0.96, -1.28, 1.78), (0.0, -1.62, zl - 0.01), (1.0, 0.92, 0.82), 28.0, (0.72, 0.36), 56.0, [(559, 648), (703, 768)], 0.35, 1.45),
        ("L_P15_M4TopBevelRim", "AREA", (-0.34, -1.62, zl + 0.54), (0.0, -1.62, zl + 0.02), (0.84, 0.92, 1.0), 42.0, (0.86, 0.14), 52.0, [(559, 648), (703, 768)], 0.08, 1.80),
        ("Light_P15_M4KeySpot", "SPOT", (1.05, -0.95, 2.08), (0.0, -1.62, zl - 0.01), (1.0, 0.92, 0.82), 38.0, (0.14, 0.14), 52.0, [(559, 648), (703, 768)], 0.22, 1.45),
        ("Light_P15_M4CoolRimSpot", "SPOT", (-0.92, -2.28, 1.98), (0.0, -1.62, zl), (0.66, 0.86, 1.0), 64.0, (0.12, 0.12), 46.0, [(559, 648), (703, 768)], 0.12, 1.60),
    ):
        ld = bpy.data.lights.new(f"{nm}_Data", type=ltype); ld.color, ld.energy = rgb, en
        if ltype == "AREA": ld.shape, ld.size, ld.size_y = "RECTANGLE", sz[0], sz[1]; (setattr(ld, "spread", math.radians(sp)) if hasattr(ld, "spread") else None)
        else: ld.shadow_soft_size, ld.spot_size, ld.spot_blend = sz[0], math.radians(sp), 0.52
        for ak, av in (("diffuse_factor", df), ("specular_factor", sf)): (setattr(ld, ak, av) if hasattr(ld, ak) else None)
        lo = bpy.data.objects.new(nm, ld); lo.location, lo.visible_camera, lo.visible_glossy = Vector(loc), False, True; lo.rotation_euler = (Vector(tgt) - Vector(loc)).normalized().to_track_quat("-Z", "Y").to_euler("XYZ"); col.objects.link(lo); SA.keyframe_visibility(lo, wins, total_frames=tf); out_l.append(lo)
    return out_l

def build_weapons_and_vfx(scene: Any, col: Any = None, C: Any = None) -> dict[str, Any]:
    """Build GOYAL S MO Glock 9mm, BlendKit M4 5.56mm, rests, 9mm/5.56 bullets, muzzle plumes & feathered slipstream."""
    C = C or _C_DEFAULT; fps, tf, fx_col, glock_pos = int(C.FPS), int(C.TOTAL_FRAMES), (col or scene.collection), tuple(float(v) for v in C.GLOCK_ROOT_POS)
    glock = asset_bank.load_goyal_glock(scene, location=glock_pos, rotation=(0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))))
    glock_root, by_name, gun_col = glock["root"], glock["by_name"], glock.get("collection") or fx_col
    gun_root, slide, barrel, trigger, brand, bullet9_raw, casing9 = by_name.get("Hero_V27_GunRoot", glock_root), by_name.get("Hero_V27_GlockSlide"), by_name.get("Hero_V27_GlockBarrel"), by_name.get("Hero_V27_GlockTrigger"), by_name.get("Brand_V27_GoyalSMo"), glock["bullet"], glock["casing"]
    for act in [a for a in bpy.data.actions if "V27_" in a.name or "V37_" in a.name]: bpy.data.actions.remove(act, do_unlink=True)
    gun_meshes = []
    for o in glock["objects"]:
        o.animation_data_clear()
        if getattr(o, "data", None) is not None and hasattr(o.data, "animation_data_clear"): o.data.animation_data_clear()
        if (sk := getattr(getattr(o, "data", None), "shape_keys", None)) is not None:
            sk.animation_data_clear(); [setattr(kb, "value", 0.0) for kb in sk.key_blocks if kb.name != "Basis"]
        if "PowderGlint" in o.name: o.hide_render = o.hide_viewport = True; continue
        if o not in (bullet9_raw, casing9) and o.type in ("MESH", "FONT"): _set_blur(o, False); gun_meshes.append(o)
    if (m_dlc := bpy.data.materials.get("Mat_V37_GlockSlide_DLC")) is not None: _simple_metal(m_dlc, slide, (0.010, 0.011, 0.014, 1.0), 0.90, 0.21, 650.0, 0.04, 0.36)
    glock_rest = _build_glock_rest(gun_col, glock_pos, float(C.Z_LINE)); gun_meshes.append(glock_rest)
    sl_r, br_r, tr_y, f_s1 = (Vector(slide.location) if slide else Vector()), (Euler(barrel.rotation_euler, "XYZ") if barrel else Euler()), (float(trigger.rotation_euler.y) if trigger else math.radians(10.0)), int(C.EV["shot1_fire"])
    def _g_rec(fr: float) -> tuple[float, float, float, float]:
        sl = float(C.gun_slide_recoil(fr)); w = min(1.0, abs(sl) / 0.036); return sl, 2.8 * w, -0.0045 * w, 1.5 * SA.smoothstep(0.004, 0.036, abs(sl))
    for fr in sorted({1, 558} | set(range(1, min(558, f_s1 + 29)))):
        sl, pd, kx, td = _g_rec(float(fr)); _kf(gun_root, fr, location=Vector((kx, 0.0, 0.0010 * (pd / 2.8))), rotation_euler=Euler((0.0, -math.radians(pd), 0.0), "XYZ"))
        if slide is not None: _kf(slide, fr, location=sl_r + Vector((sl, 0.0, 0.0)))
        if barrel is not None: _kf(barrel, fr, rotation_euler=Euler((br_r.x, br_r.y - math.radians(td), br_r.z), "XYZ"))
        if trigger is not None: _kf(trigger, fr, rotation_euler=Euler((0.0, tr_y + math.radians(14.0 * SA.smoothstep(f_s1 - 1, f_s1, fr) * (1.0 - SA.smoothstep(f_s1 + 6, f_s1 + 16, fr))), 0.0), "XYZ"))
    SA.set_fcurve_interp([o for o in (gun_root, slide, barrel, trigger) if o is not None], "BEZIER", handle_type="AUTO_CLAMPED")
    for o in gun_meshes: SA.keyframe_visibility(o, [(1, 558)], total_frames=tf)
    if casing9 is not None:
        casing9.parent = None; casing9.matrix_parent_inverse.identity(); casing9.scale, casing9.rotation_mode, casing9.visible_shadow = Vector((1.0, 1.0, 1.0)), "XYZ", True; _set_blur(casing9, True)
        ej9, fa9, fb9, vel9 = Vector((0.011, float(C.Y_MUZZLE_9MM) - 0.088, float(C.Z_LINE) + 0.008)), f_s1 + 3, int(C.EV["brass_casing_1"]) + 16, Vector((0.38, -0.14, 0.92))
        for off in range(0, fb9 - fa9 + 1): t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t; _kf(casing9, fa9 + off, location=ej9 + vel9 * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.35 + 0.78 * ang, -0.25 + 0.52 * ang, 0.55 - 0.88 * ang), "XYZ"))
        SA.set_fcurve_interp(casing9, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(casing9, [(fa9, fb9)], total_frames=tf)
    m_gl = Matrix.Translation(glock_pos) @ Euler((0.0, 0.0, math.radians(float(C.GLOCK_ROOT_ROT_Z_DEG))), "XYZ").to_matrix().to_4x4()
    def _glock_crown(fr: float) -> tuple[float, float, float]:
        _sl, pd, kx, td = _g_rec(float(fr)); p = m_gl @ Matrix.Translation((kx, 0.0, 0.0010 * (pd / 2.8))) @ Euler((0.0, -math.radians(pd), 0.0), "XYZ").to_matrix().to_4x4() @ Matrix.Translation(_BARREL_PIVOT_LOCAL) @ Euler((0.0, -math.radians(td), 0.0), "XYZ").to_matrix().to_4x4() @ _BARREL_CROWN_IN_BARREL; return (float(p.x), float(p.y), float(p.z))
    rifle_info, proj_info = _load_and_orient_rifle(fx_col, C, fps, tf), _build_bullets_and_mach(bullet9_raw, fx_col, C, tf)
    muz_glock, muz_rifle = _spawn_muzzle_plume(fx_col, "Glock", _glock_crown, f_s1, f_s1 + 4, 0.94, 360.0, fps, tf, vibrant=True, y_sc=0.84, y_off=-0.004), _spawn_muzzle_plume(fx_col, "Rifle", rifle_info["rifle_crown_fn"], int(C.EV["rifle_fire"]), int(C.EV["rifle_fire"]) + 5, 1.18, 480.0, fps, tf, vibrant=True, y_sc=0.88, y_off=-0.004)
    wep_lights = [*_build_weapon_station_lights(fx_col, C, tf), SBC.add_v38_gun_spec_strip(fx_col, gun_meshes, glock_pos, float(C.Z_LINE), [(1, 76)], tf, prefix="P15")]
    return {"glock_root": glock_root, "gun_root": gun_root, "slide": slide, "barrel": barrel, "trigger": trigger, "brand": brand, "glock_rest": glock_rest, "glock_meshes": gun_meshes, "brass9": casing9, "glock_muzzle": muz_glock, "rifle_muzzle": muz_rifle, "weapon_lights": wep_lights, **rifle_info, **proj_info}
