"""p12_gun_m1911.py — S3-12 Sculpted Colt M1911A1 .45 ACP, Firing Cycle, Brass & 230gr FMJ Bullet (<= 330 lines)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402

MUZ_Y, MUZ_Z = 0.155, 0.042                 # Muzzle offset from grip-web recoil pivot (points straight +Y)
BORE_R, BULLET_R, BULLET_L = 0.005715, 0.005715, 0.0175   # Exact .45 ACP (11.43mm bore & 230gr RN-FMJ)
CASING_R, CASING_L = 0.00605, 0.0228                      # Exact .45 ACP brass (12.1 x 22.8 mm)
BRASS_VIS_WINDOWS, HAMMER_COCKED_DEG = ((3, 18), (503, 518)), 58.0

def _kf(obj: Any, fr: int, **vals: Any) -> None:
    for a, v in vals.items(): setattr(obj, a, v); obj.keyframe_insert(a, frame=int(fr))
def _no_blur(obj: Any, on: bool = False) -> None:
    if hasattr(obj, "cycles") and hasattr(obj.cycles, "use_motion_blur"): obj.cycles.use_motion_blur = on
def _math(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float, smooth: bool = True) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = ("SMOOTHSTEP" if smooth else "LINEAR"), True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix(nt: Any, dtype: str, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.clamp_factor = dtype, True
    if dtype == "RGBA": nd.blend_type = blend
    setattr(nd.inputs[0], "default_value", float(fac)) if isinstance(fac, (int, float)) else nt.links.new(fac, nd.inputs[0])
    idxs, oi = ((2, 3), 0) if dtype == "FLOAT" else ((6, 7), 2)
    for i, v in zip(idxs, (a, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[oi]
def _noise(nt: Any, vec: Any, scale: float, detail: float = 6.0, rough: float = 0.55) -> Any:
    nd = nt.nodes.new("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, rough
    nt.links.new(vec, nd.inputs["Vector"]); return nd
def _new_bsdf(name: str, **kw: Any) -> tuple[bpy.types.Material, Any, Any]:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
    out, bsdf = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat, nt, bsdf
def _ao_bump(nt: Any, col: Any, h: Any, bsdf: Any, dist: float, lo: float, b_str: float, b_dst: float) -> None:
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.only_local, ao.inputs["Distance"].default_value = True, dist
    setattr(ao.inputs["Color"], "default_value", col) if isinstance(col, tuple) else nt.links.new(col, ao.inputs["Color"])
    nt.links.new(_mix(nt, "RGBA", 1.0, ao.outputs["Color"], _mr(nt, ao.outputs["AO"], 0.0, 1.0, lo, 1.0, False), "MULTIPLY"), bsdf.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dst
    nt.links.new(h, bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
def _finish(name: str, bm: Any, mats: list[Any], col: Any, parent: Any, shadow: bool = True, blur: bool = False) -> bpy.types.Object:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Append BEFORE bm.to_mesh() (Blender 5.3)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = parent, shadow; _no_blur(obj, blur)
    col.objects.link(obj); return obj
def _loft(bm: Any, rings: list[list[Any]], mat_id: int | list[int] = 0, smooth: bool = True, close_v: bool = True, cap0: bool = False, cap1: bool = False) -> None:
    nv = len(rings[0]); lim = nv if close_v else nv - 1
    for k in range(len(rings) - 1):
        mi = mat_id[k] if isinstance(mat_id, list) else mat_id
        for j in range(lim):
            j1 = (j + 1) % nv; f = bm.faces.new((rings[k][j], rings[k][j1], rings[k + 1][j1], rings[k + 1][j])); f.material_index, f.smooth = mi, smooth
    if cap0: f = bm.faces.new(list(reversed(rings[0]))); f.material_index, f.smooth = (mat_id[0] if isinstance(mat_id, list) else mat_id), False
    if cap1: f = bm.faces.new(rings[-1]); f.material_index, f.smooth = (mat_id[-1] if isinstance(mat_id, list) else mat_id), False
def _add_chamfer_bar(bm: Any, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, bev: float = 0.0010, mat_id: int = 0, rot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
    hx, hy, hz, b = 0.5 * sx, 0.5 * sy, 0.5 * sz, min(bev, 0.28 * min(sx, sy, sz))
    prof = ((-hx + b, -hz), (hx - b, -hz), (hx, -hz + b), (hx, hz - b), (hx - b, hz), (-hx + b, hz), (-hx, hz - b), (-hx, -hz + b))
    rot_m, ctr = Euler(rot, "XYZ").to_matrix().to_4x4(), Vector((cx, cy, cz))
    ys = ((-hy, 1.0 - b / max(hx, 1e-5)), (-hy + b, 1.0), (hy - b, 1.0), (hy, 1.0 - b / max(hx, 1e-5)))
    _loft(bm, [[bm.verts.new(ctr + (rot_m @ Vector((px * sc, yy, pz * sc)))) for px, pz in prof] for yy, sc in ys], mat_id=mat_id, cap0=True, cap1=True)
def _add_cyl(bm: Any, p0: tuple[float, float, float], p1: tuple[float, float, float], r0: float, r1: float, segs: int = 32, mat_id: int = 0, cap0: bool = True, cap1: bool = True) -> None:
    v0, v1 = Vector(p0), Vector(p1); dv = v1 - v0; ln = dv.length
    if ln < 1e-7: return
    ax = dv / ln; ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized(); w = ax.cross(u).normalized(); ch = min(0.0005, 0.12 * min(r0, r1), 0.25 * ln)
    st = [(0.0, r0 * 0.92), (ch / ln, r0), (1.0 - ch / ln, r1), (1.0, r1 * 0.92)] if (cap0 and cap1 and ln > 0.002) else [(0.0, r0), (1.0, r1)]
    _loft(bm, [[bm.verts.new(v0 + dv * t + (u * math.cos(a) + w * math.sin(a)) * rr) for i in range(segs) for a in (2.0 * math.pi * i / segs,)] for t, rr in st], mat_id=mat_id, cap0=cap0, cap1=cap1)

def _find_oak_pbr() -> dict[str, Path]:
    for d in (_EP_SRC.parent / "assets/pbr/oak_veneer_01_2k", _EP_SRC.parents[2] / "episodes/how-many-toilet-paper-rolls-stop-bullet/assets/pbr/oak_veneer_01_2k",
              Path("/tmp/studio_cc0_cache/textures_ph/oak_veneer_01_2k"), Path("/mnt/studio_cache/cc0/textures_ph/oak_veneer_01_2k")):
        if d.is_dir():
            out = {k: fp for fp in sorted(d.iterdir()) for k, tok in (("albedo", "_diff"), ("albedo", "_color"), ("roughness", "_rough"), ("normal", "_nor_gl")) if tok in fp.stem.lower()}
            if "albedo" in out: return out
    return {}

def _make_m1911_materials(gun_root: Any) -> dict[str, bpy.types.Material]:
    def _tc(nt: Any) -> Any: tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = gun_root; return tc.outputs["Object"]
    def _brushed(name: str, c0: tuple[float, ...], c1: tuple[float, ...], met: float, r0: float, r1: float, aniso: float, n_sc: float) -> bpy.types.Material:
        mat, nt, bsdf = _new_bsdf(name, Metallic=met, Anisotropic=aniso); vec = _tc(nt)
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (24.0, 1.4, 24.0); nt.links.new(vec, mp.inputs["Vector"])
        nb, no = _noise(nt, mp.outputs["Vector"], n_sc, 7.0, 0.56), _noise(nt, vec, 45.0, 5.0, 0.52)
        _ao_bump(nt, _mix(nt, "RGBA", nb.outputs["Fac"], c0, c1), nb.outputs["Fac"], bsdf, 0.015, 0.42, 0.055, 0.00007)
        nt.links.new(_mr(nt, _mix(nt, "FLOAT", 0.38, nb.outputs["Fac"], no.outputs["Fac"]), 0.18, 0.82, r0, r1, False), bsdf.inputs["Roughness"]); return mat
    m_bl = _brushed("Mat_P12_M1911_BluedSlide", (0.032, 0.038, 0.052, 1.0), (0.062, 0.072, 0.094, 1.0), 0.94, 0.18, 0.28, 0.55, 210.0)
    m_ss = _brushed("Mat_P12_M1911_Stainless", (0.56, 0.57, 0.59, 1.0), (0.72, 0.73, 0.75, 1.0), 0.94, 0.18, 0.27, 0.55, 200.0)
    m_dk = _brushed("Mat_P12_M1911_DarkSteel", (0.020, 0.023, 0.030, 1.0), (0.038, 0.042, 0.052, 1.0), 0.82, 0.32, 0.44, 0.32, 250.0)
    m_br, _, b_br = _new_bsdf("Mat_P12_M1911_BrandSilver", Metallic=0.92, Roughness=0.25, Anisotropic=0.45); b_br.inputs["Base Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    m_tr, _, b_tr = _new_bsdf("Mat_P12_M1911_Tritium", Roughness=0.22, **{"Emission Color": (0.68, 0.96, 0.74, 1.0), "Emission Strength": 0.85}); b_tr.inputs["Base Color"].default_value = (0.85, 0.96, 0.88, 1.0)
    m_bo, _, b_bo = _new_bsdf("Mat_P12_M1911_BoreDark", Metallic=0.85, Roughness=0.46); b_bo.inputs["Base Color"].default_value = (0.012, 0.013, 0.016, 1.0)
    # Diamond-Checkered Oiled American Walnut Grips (real oak_veneer_01_2k PBR + crossed +/-45° diamond bump)
    m_wl, nt, bsdf = _new_bsdf("Mat_P12_M1911_WalnutGrip", Metallic=0.0, Roughness=0.46, **{"Specular IOR Level": 0.36, "Coat Weight": 0.14, "Coat Roughness": 0.30})
    vg, pbr = _tc(nt), _find_oak_pbr()
    if "albedo" in pbr:
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(pbr["albedo"]), check_existing=True); tex.projection, tex.projection_blend = "BOX", 0.25
        mp_w = nt.nodes.new("ShaderNodeMapping"); mp_w.inputs["Scale"].default_value = (6.0, 6.0, 6.0); nt.links.new(vg, mp_w.inputs["Vector"]); nt.links.new(mp_w.outputs["Vector"], tex.inputs["Vector"])
        wood_col = _mix(nt, "RGBA", 1.0, tex.outputs["Color"], (0.28, 0.125, 0.052, 1.0), "MULTIPLY")
    else:
        mp_w = nt.nodes.new("ShaderNodeMapping"); mp_w.inputs["Scale"].default_value = (4.0, 14.0, 3.0); nt.links.new(vg, mp_w.inputs["Vector"])
        wood_col = _mix(nt, "RGBA", _noise(nt, mp_w.outputs["Vector"], 18.0, 7.0, 0.62).outputs["Fac"], (0.085, 0.032, 0.012, 1.0), (0.24, 0.105, 0.040, 1.0))
    wvs = []
    for ang_d in (45.0, -45.0):
        mpv = nt.nodes.new("ShaderNodeMapping"); mpv.inputs["Rotation"].default_value = (math.radians(ang_d), 0.0, 0.0); nt.links.new(vg, mpv.inputs["Vector"])
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", "Y", "TRI"
        wv.inputs["Scale"].default_value, wv.inputs["Detail"].default_value = 96.0, 0.0; nt.links.new(mpv.outputs["Vector"], wv.inputs["Vector"]); wvs.append(wv.outputs["Fac"])
    chk = _math(nt, "MULTIPLY", wvs[0], wvs[1], clamp=True)
    _ao_bump(nt, _mix(nt, "RGBA", chk, (0.045, 0.018, 0.007, 1.0), wood_col), chk, bsdf, 0.014, 0.45, 0.68, 0.00055)
    nt.links.new(_mr(nt, chk, 0.0, 1.0, 0.62, 0.34, False), bsdf.inputs["Roughness"])
    return {"blued": m_bl, "stainless": m_ss, "dark": m_dk, "brand": m_br, "tritium": m_tr, "bore": m_bo, "walnut": m_wl}

def _slide_ring(bm: Any, y: float, w_half: float = 0.0116, z_bot: float = -0.0132, z_arch: float = 0.0040, open_port: bool = False) -> list[Any]:
    if not open_port:
        pts = [(-w_half + 0.0010, z_bot), (w_half - 0.0010, z_bot), (w_half, z_bot + 0.0012), (w_half, z_arch)] + \
              [(w_half * math.cos(a), z_arch + w_half * math.sin(a)) for i in range(1, 32) for a in (math.pi * i / 32.0,)] + [(-w_half, z_arch), (-w_half, z_bot + 0.0012)]
    else:
        t = 0.0028  # Real 2.8mm C-channel around flared upper-right (+X) ejection port (leaves full +X flat solid for GOYAL S MO!)
        pts = [(-w_half + 0.0010, z_bot), (w_half - 0.0010, z_bot), (w_half, z_bot + 0.0012), (w_half + 0.0005, z_arch + 0.0002),
               (w_half - t, z_arch + 0.0002), (w_half - t, z_bot + 0.0022), (-w_half + t, z_bot + 0.0022), (-w_half + t, z_arch)] + \
              [((w_half - t) * math.cos(a), z_arch + (w_half - t) * math.sin(a)) for i in range(16, 6, -1) for a in (math.pi * i / 16.0,)] + \
              [(w_half * math.cos(a), z_arch + w_half * math.sin(a)) for i in range(6, 17) for a in (math.pi * i / 16.0,)] + [(-w_half, z_bot + 0.0012)]
    return [bm.verts.new((px, MUZ_Y + y, MUZ_Z + pz)) for px, pz in pts]

def _build_slide(col: Any, slide_piv: Any, mats: dict[str, Any], brand_text: str) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    bm = bmesh.new()
    _loft(bm, [_slide_ring(bm, y, 0.0116 if y > -0.183 else 0.0110) for y in (-0.184, -0.182, -0.112)], mat_id=0, cap0=True, cap1=True)
    _loft(bm, [_slide_ring(bm, y, open_port=True) for y in (-0.112, -0.060)], mat_id=0, cap0=True, cap1=True)
    fr_r = [_slide_ring(bm, y, 0.0116 if y < -0.004 else 0.0109, -0.0132 if y < -0.040 else -0.0124) for y in (-0.060, -0.042, -0.004, -0.002)]
    in_f = [bm.verts.new((0.0086 * math.cos(a), MUZ_Y - 0.002, MUZ_Z + 0.0086 * math.sin(a))) for v in fr_r[-1] for a in (math.atan2(v.co.z - MUZ_Z, v.co.x),)]
    in_d = [bm.verts.new((0.0086 * math.cos(a), MUZ_Y - 0.018, MUZ_Z + 0.0086 * math.sin(a))) for v in fr_r[-1] for a in (math.atan2(v.co.z - MUZ_Z, v.co.x),)]
    _loft(bm, fr_r + [in_f, in_d], mat_id=0, cap0=True, cap1=False)
    _add_cyl(bm, (0.0, MUZ_Y - 0.072, MUZ_Z - 0.0158), (0.0, MUZ_Y - 0.003, MUZ_Z - 0.0158), 0.0068, 0.0066, 32, mat_id=0)
    _add_cyl(bm, (0.0, MUZ_Y - 0.004, MUZ_Z - 0.0158), (0.0, MUZ_Y - 0.0015, MUZ_Z - 0.0158), 0.0056, 0.0054, 32, mat_id=1)
    for sx in (-1.0, 1.0):  # 14 angled rear cocking serrations on both flanks
        for k in range(14): _add_chamfer_bar(bm, sx * 0.01175, MUZ_Y - 0.174 + k * 0.0031, MUZ_Z - 0.0034, 0.00075, 0.0014, 0.0145, 0.00022, mat_id=0, rot=(math.radians(-14.0), 0.0, 0.0))
    for sx in (-0.0046, 0.0046):  # Novak dovetail rear 2-dot tritium sight
        _add_chamfer_bar(bm, sx, MUZ_Y - 0.173, MUZ_Z + 0.0176, 0.0058, 0.0115, 0.0056, 0.0007, mat_id=1)
        _add_cyl(bm, (sx, MUZ_Y - 0.1790, MUZ_Z + 0.0182), (sx, MUZ_Y - 0.1782, MUZ_Z + 0.0182), 0.00085, 0.00085, 24, mat_id=2)
    _add_chamfer_bar(bm, 0.0, MUZ_Y - 0.173, MUZ_Z + 0.0158, 0.0148, 0.0110, 0.0022, 0.0005, mat_id=1)
    _add_chamfer_bar(bm, 0.0, MUZ_Y - 0.012, MUZ_Z + 0.0178, 0.0032, 0.0095, 0.0052, 0.0006, mat_id=1, rot=(math.radians(-16.0), 0.0, 0.0))
    _add_cyl(bm, (0.0, MUZ_Y - 0.0168, MUZ_Z + 0.0184), (0.0, MUZ_Y - 0.0160, MUZ_Z + 0.0184), 0.00085, 0.00085, 24, mat_id=2)
    slide_mesh = _finish("Hero_P12_M1911_Slide", bm, [mats["blued"], mats["dark"], mats["tritium"]], col, slide_piv)
    # Official In-World 3D Branding: GOYAL S MO flush on BOTH +X (Beat 1A camera, C.BRAND_POS) & -X slide flats (0.8mm extrude)
    fp = next((p for p in (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), _EP_SRC.parent / "subtitles/fonts/DejaVuSans-Bold.ttf") if p.is_file()), None)
    brands: list[bpy.types.Object] = []
    for tag, sx, rz in (("Brand_P12_GoyalSMo", 1.0, 0.5 * math.pi), ("Brand_P12_GoyalSMo_L", -1.0, -0.5 * math.pi)):
        fc = bpy.data.curves.new(f"{tag}_Curve", type="FONT"); fc.body, fc.align_x, fc.align_y, fc.resolution_u = brand_text, "CENTER", "CENTER", 12
        if fp is not None:
            try: fc.font = bpy.data.fonts.load(str(fp), check_existing=True)
            except Exception: pass
        fc.size, fc.extrude, fc.bevel_depth, fc.space_character, fc.space_word = 0.0078, 0.00040, 0.00008, 1.06, 1.18
        bo = bpy.data.objects.new(tag, fc); bo.parent, bo.visible_shadow = slide_piv, False; _no_blur(bo)
        bo.location, bo.rotation_euler = Vector((sx * 0.01165, MUZ_Y - 0.095, MUZ_Z - 0.0038)), Euler((0.5 * math.pi, 0.0, rz), "XYZ")
        bo.data.materials.append(mats["brand"]); col.objects.link(bo); brands.append(bo)
    return slide_mesh, brands

def _build_frame_barrel_grips(col: Any, gun_root: Any, mats: dict[str, Any]) -> list[bpy.types.Object]:
    objs: list[bpy.types.Object] = []
    # 1. Brushed Stainless Barrel (48-seg hollow 11.43mm bore, 11° crown, barrel hood & Colt barrel bushing)
    bm_b, segs = bmesh.new(), 48
    pb = ((-0.125, 0.0074, 0), (-0.002, 0.00735, 0), (0.000, 0.0071, 0), (0.000, 0.0063, 0), (-0.0014, BORE_R, 1), (-0.118, BORE_R, 1))
    _loft(bm_b, [[bm_b.verts.new((rr * math.cos(a), MUZ_Y + yy, MUZ_Z + rr * math.sin(a))) for i in range(segs) for a in (2.0 * math.pi * i / segs,)] for yy, rr, _ in pb], [pb[i][2] for i in range(len(pb) - 1)], cap1=True)
    _add_chamfer_bar(bm_b, 0.0, MUZ_Y - 0.087, MUZ_Z + 0.0038, 0.0156, 0.050, 0.0124, 0.0012, mat_id=0)
    bu_p = ((-0.015, 0.0076), (-0.015, 0.0091), (-0.0018, 0.0091), (-0.0012, 0.0085), (-0.0012, 0.0076))
    _loft(bm_b, [[bm_b.verts.new((rr * math.cos(a), MUZ_Y + yy, MUZ_Z + rr * math.sin(a))) for i in range(segs) for a in (2.0 * math.pi * i / segs,)] for yy, rr in bu_p], mat_id=0)
    _add_chamfer_bar(bm_b, 0.0, MUZ_Y - 0.0038, MUZ_Z - 0.0102, 0.0088, 0.0044, 0.0074, 0.0008, mat_id=0)
    objs.append(_finish("Hero_P12_M1911_Barrel", bm_b, [mats["stainless"], mats["bore"]], col, gun_root))
    # 2. Brushed Stainless Frame (dust cover, 18°-raked grip, arched backstrap, beaver-tail, swept guard & controls)
    bm_f = bmesh.new()
    dc = [(-0.0110, -0.0132), (0.0110, -0.0132), (0.0112, -0.0205)] + [(0.0102 * math.cos(a), -0.0205 - 0.0068 * math.sin(a)) for i in range(1, 16) for a in (math.pi * i / 16.0,)] + [(-0.0112, -0.0205)]
    _loft(bm_f, [[bm_f.verts.new((px, MUZ_Y + yy, MUZ_Z + pz)) for px, pz in dc] for yy in (-0.176, -0.106, -0.056)], mat_id=0, cap0=True, cap1=True)
    g_r = [[bm_f.verts.new((px, MUZ_Y + py, MUZ_Z - 0.022 - 0.084 * t)) for px, py in (
        [(0.0110 * math.cos(a), -0.106 - 0.0275 * t + 0.005 * math.sin(a)) for i in range(9) for a in (math.pi * i / 8.0,)] +
        [(0.0110 * math.cos(a), -0.156 - 0.0275 * t - 0.0032 * math.sin(math.pi * t) + 0.006 * math.sin(a)) for i in range(9) for a in (math.pi + math.pi * i / 8.0,)])]
           for k in range(10) for t in (k / 9.0,)]
    _loft(bm_f, g_r, mat_id=0, cap0=True, cap1=True)
    bt = ((-0.156, -0.022, 0.0105, 0.014), (-0.172, -0.016, 0.0094, 0.011), (-0.190, -0.011, 0.0076, 0.0075), (-0.204, -0.0085, 0.0052, 0.0042))
    _loft(bm_f, [[bm_f.verts.new((hx * math.cos(a), MUZ_Y + yy, MUZ_Z + zz + 0.5 * hz * math.sin(a))) for i in range(20) for a in (2.0 * math.pi * i / 20.0,)] for yy, zz, hx, hz in bt], mat_id=0, cap0=True, cap1=True)
    tg = ((-0.056, -0.023), (-0.058, -0.036), (-0.064, -0.048), (-0.078, -0.053), (-0.095, -0.052), (-0.108, -0.046), (-0.114, -0.036))
    tg_r = []
    for i, (ty, tz) in enumerate(tg):
        dv = Vector((0.0, tg[min(len(tg) - 1, i + 1)][0] - tg[max(0, i - 1)][0], tg[min(len(tg) - 1, i + 1)][1] - tg[max(0, i - 1)][1])).normalized(); nr = Vector((0.0, -dv.z, dv.y))
        tg_r.append([bm_f.verts.new((0.0052 * math.cos(a), MUZ_Y + ty + nr.y * 0.0019 * math.sin(a), MUZ_Z + tz + nr.z * 0.0019 * math.sin(a))) for j in range(16) for a in (2.0 * math.pi * j / 16.0,)])
    _loft(bm_f, tg_r, mat_id=0, cap0=True, cap1=True)
    for sx in (-1.0, 1.0): _add_chamfer_bar(bm_f, sx * 0.0138, MUZ_Y - 0.168, MUZ_Z - 0.014, 0.0046, 0.020, 0.0056, 0.0009, mat_id=1, rot=(math.radians(8.0), 0.0, 0.0))
    _add_chamfer_bar(bm_f, -0.0134, MUZ_Y - 0.104, MUZ_Z - 0.017, 0.0038, 0.028, 0.0050, 0.0008, mat_id=1)
    _add_cyl(bm_f, (-0.0145, MUZ_Y - 0.116, MUZ_Z - 0.035), (-0.0102, MUZ_Y - 0.116, MUZ_Z - 0.035), 0.0034, 0.0034, 32, mat_id=1)
    for py, pz, r in ((-0.172, -0.015, 0.0022), (-0.158, -0.022, 0.0018), (-0.092, -0.017, 0.0026)): _add_cyl(bm_f, (-0.0120, MUZ_Y + py, MUZ_Z + pz), (0.0120, MUZ_Y + py, MUZ_Z + pz), r, r, 24, mat_id=1)
    _add_chamfer_bar(bm_f, 0.0, MUZ_Y - 0.159, MUZ_Z - 0.110, 0.0215, 0.049, 0.0082, 0.0014, mat_id=1, rot=(math.radians(-18.0), 0.0, 0.0))
    objs.append(_finish("Hero_P12_M1911_Frame", bm_f, [mats["stainless"], mats["dark"]], col, gun_root))
    # 3. Contoured Diamond-Checkered Walnut Grips + 4 slotted blued grip screws
    bm_g = bmesh.new()
    for sx in (-1.0, 1.0):
        gr_r = [[bm_g.verts.new((sx * px, MUZ_Y + py, MUZ_Z - 0.027 - 0.075 * t)) for px, py in (
            (0.0108, -0.110 - 0.0245 * t), (0.0132, -0.113 - 0.0245 * t), (0.0158 * (0.72 + 0.28 * math.sin(math.pi * t)) + 0.0008, -0.1315 - 0.0245 * t),
            (0.0132, -0.150 - 0.0245 * t), (0.0108, -0.153 - 0.0245 * t))] for k in range(10) for t in (k / 9.0,)]
        _loft(bm_g, gr_r, mat_id=0, cap0=True, cap1=True)
        for sz, sy in ((-0.040, -0.134), (-0.088, -0.149)): _add_cyl(bm_g, (sx * 0.0110, MUZ_Y + sy, MUZ_Z + sz), (sx * 0.0160, MUZ_Y + sy, MUZ_Z + sz), 0.0032, 0.0030, 32, mat_id=1)
    objs.append(_finish("Hero_P12_M1911_WalnutGrips", bm_g, [mats["walnut"], mats["dark"]], col, gun_root)); return objs

def _build_hammer_trigger(col: Any, gun_root: Any, mats: dict[str, Any]) -> tuple[bpy.types.Object, bpy.types.Object, list[bpy.types.Object]]:
    ham_piv = bpy.data.objects.new("Hero_P12_M1911_HammerPiv", None); ham_piv.parent = gun_root
    ham_piv.location, ham_piv.hide_render, ham_piv.hide_viewport = Vector((0.0, MUZ_Y - 0.172, MUZ_Z - 0.015)), True, True; col.objects.link(ham_piv)
    bm_h = bmesh.new(); _add_chamfer_bar(bm_h, 0.0, -0.002, 0.009, 0.0072, 0.0085, 0.020, 0.0010, mat_id=0)
    h_r = [[bm_h.verts.new((0.0036 * math.cos(a), -0.009 + (0.009 + 0.0018 * math.sin(a)) * math.cos(b), 0.019 + (0.0068 + 0.0018 * math.sin(a)) * math.sin(b)))
            for j in range(16) for a in (2.0 * math.pi * j / 16.0,)] for i in range(24) for b in (2.0 * math.pi * i / 24.0,)]
    _loft(bm_h, h_r + [h_r[0]], mat_id=1); ham_obj = _finish("Hero_P12_M1911_Hammer", bm_h, [mats["stainless"], mats["dark"]], col, ham_piv)
    trig_piv = bpy.data.objects.new("Hero_P12_M1911_TriggerPiv", None); trig_piv.parent = gun_root
    trig_piv.location, trig_piv.hide_render, trig_piv.hide_viewport = Vector((0.0, MUZ_Y - 0.090, MUZ_Z - 0.036)), True, True; col.objects.link(trig_piv)
    bm_t = bmesh.new()
    t_r = [[bm_t.verts.new((0.0034 * math.cos(a), 0.003 * math.sin(math.pi * u) + 0.0045 * math.sin(a), 0.009 - 0.018 * u)) for j in range(16) for a in (2.0 * math.pi * j / 16.0,)] for k in range(10) for u in (k / 9.0,)]
    _loft(bm_t, t_r, mat_id=0, cap0=True, cap1=True); trig_obj = _finish("Hero_P12_M1911_Trigger", bm_t, [mats["dark"]], col, trig_piv)
    return ham_piv, trig_piv, [ham_obj, trig_obj]

def _build_bullet_45acp(col: Any, C: Any, tf: int) -> bpy.types.Object:
    """48-seg .45 ACP 230gr RN-FMJ (11.43x17.5mm, nose at local y=0.0 matching C.bullet_pos_at) w/ 6-groove helical rifling."""
    m_cu, nt, bsdf = _new_bsdf("Mat_P12_Copper45ACP", Metallic=0.96, Anisotropic=0.52)
    tc_cu, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc_cu.outputs["Object"], sep.inputs["Vector"])
    ns = _noise(nt, tc_cu.outputs["Object"], 240.0, 6.0, 0.52).outputs["Fac"]
    ang = _math(nt, "ARCTAN2", sep.outputs["Z"], sep.outputs["X"])
    grv = _mr(nt, _math(nt, "SINE", _math(nt, "ADD", _math(nt, "MULTIPLY", ang, 6.0), _math(nt, "MULTIPLY", sep.outputs["Y"], 145.0))), 0.52, 0.92, 0.0, 1.0)
    shk = _math(nt, "MULTIPLY", _mr(nt, sep.outputs["Y"], -0.0168, -0.0156, 0.0, 1.0), _mr(nt, sep.outputs["Y"], -0.0076, -0.0062, 1.0, 0.0), True)
    rif = _math(nt, "MULTIPLY", grv, shk, True)
    nt.links.new(_mix(nt, "RGBA", rif, _mix(nt, "RGBA", ns, (0.86, 0.40, 0.14, 1.0), (0.95, 0.50, 0.20, 1.0)), (0.98, 0.62, 0.28, 1.0)), bsdf.inputs["Base Color"])
    nt.links.new(_mix(nt, "FLOAT", rif, _mr(nt, ns, 0.2, 0.8, 0.13, 0.18, False), 0.10), bsdf.inputs["Roughness"])
    bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.15, 0.00009
    nt.links.new(_mix(nt, "FLOAT", 0.72, ns, rif), bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    m_ld, nt_l, bsdf_l = _new_bsdf("Mat_P12_LeadBase", Metallic=0.88, Roughness=0.38); tc_ld = nt_l.nodes.new("ShaderNodeTexCoord")
    nt_l.links.new(_mix(nt_l, "RGBA", _noise(nt_l, tc_ld.outputs["Object"], 220.0, 6.0, 0.58).outputs["Fac"], (0.11, 0.115, 0.125, 1.0), (0.20, 0.21, 0.22, 1.0)), bsdf_l.inputs["Base Color"])
    R, L, segs, bm, y0 = BULLET_R, BULLET_L, 48, bmesh.new(), -BULLET_L  # Base at -17.5mm, blunt round nose tip at 0.0!
    prof: list[tuple[float, float, int]] = [(y0 + 0.0007, 0.0002, 1), (y0 + 0.0006, R * 0.78, 1), (y0, R * 0.86, 0), (y0 + 0.0005, R * 0.99, 0),
                                            (y0 + 0.0042, R, 0), (y0 + 0.0046, R * 0.975, 0), (y0 + 0.0052, R, 0), (y0 + 0.0098, R * 0.996, 0)] + \
        [(y0 + 0.0098 + (L - 0.0098) * math.sin(th), max(0.00022, R * 0.996 * (max(0.0, math.cos(th)) ** 0.76)), 0) for k in range(1, 14) for th in (0.5 * math.pi * k / 13.0,)]
    rings = [[bm.verts.new((rr * math.cos(a), yy, rr * math.sin(a))) for i in range(segs) for a in (2.0 * math.pi * i / segs,)] for yy, rr, _ in prof]
    _loft(bm, rings, [prof[i][2] for i in range(len(prof) - 1)])
    c_tip, c_bas = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, y0 + 0.0007, 0.0))
    for i in range(segs):
        ft = bm.faces.new((rings[-1][i], rings[-1][(i + 1) % segs], c_tip)); ft.material_index, ft.smooth = 0, True
        fb = bm.faces.new((c_bas, rings[0][(i + 1) % segs], rings[0][i])); fb.material_index, fb.smooth = 1, False
    bul = _finish("Bullet_45ACP", bm, [m_cu, m_ld], col, None, shadow=True, blur=True); tc_cu.object = tc_ld.object = bul
    spin_rad, prev_y, spin_map, vis = 0.0, float(C.bullet_pos_at(1.0)[1]), {1: 0.0}, []
    for fr in range(1, tf + 1):
        py = float(C.bullet_pos_at(float(fr))[1]); dy = py - prev_y; prev_y = py
        if fr > 1 and abs(dy) < 0.75: spin_rad += dy * (2.0 * math.pi / 0.14)  # Slows w/ velocity, reverses in Rewind, stops dead at f876!
        spin_map[fr] = spin_rad; vis.append((fr, bool(C.bullet_visible_at(fr))))
    kfs = sorted(set(list(range(1, tf + 1, 2)) + list(range(1, 32)) + list(range(185, 245)) + list(range(255, 345)) + list(range(500, 575)) + list(range(820, 900)) + [tf]))
    for fr in kfs:
        p = C.bullet_pos_at(float(fr)); _kf(bul, fr, location=Vector((float(p[0]), float(p[1]), float(p[2]))), rotation_euler=Euler((0.0, spin_map[fr], 0.0), "XYZ"))
    SA.set_fcurve_interp(bul, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(bul, "CONSTANT", frames=[1, 340, 501])
    SA.keyframe_visibility(bul, [(fr, v) for i, (fr, v) in enumerate(vis) if i == 0 or v != vis[i - 1][1]], total_frames=tf); return bul

def _build_eject_brass45(col: Any, eject_world: tuple[float, float, float], fps: int, tf: int) -> bpy.types.Object:
    m_br, _, b1 = _new_bsdf("Mat_P12_Brass45", Metallic=0.96, Roughness=0.15, Anisotropic=0.48); b1.inputs["Base Color"].default_value = (0.94, 0.72, 0.22, 1.0)
    m_pr, _, b2 = _new_bsdf("Mat_P12_Primer45", Metallic=0.92, Roughness=0.25); b2.inputs["Base Color"].default_value = (0.68, 0.66, 0.62, 1.0)
    m_st, _, b3 = _new_bsdf("Mat_P12_BrassSoot45", Metallic=0.20, Roughness=0.78); b3.inputs["Base Color"].default_value = (0.020, 0.017, 0.014, 1.0)
    L, R, segs, bm = CASING_L, CASING_R, 48, bmesh.new()
    prof = ((-0.50 * L, 0.0004, 1), (-0.50 * L, 0.38 * R, 1), (-0.49 * L, 0.44 * R, 0), (-0.50 * L, 0.98 * R, 0), (-0.42 * L, 1.00 * R, 0),
            (-0.39 * L, 0.83 * R, 0), (-0.33 * L, 0.83 * R, 0), (-0.30 * L, 1.00 * R, 0), (0.48 * L, 0.99 * R, 0), (0.50 * L, 0.96 * R, 0),
            (0.50 * L, 0.86 * R, 2), (0.46 * L, 0.84 * R, 2), (-0.28 * L, 0.80 * R, 2), (-0.29 * L, 0.0003, 2))
    _loft(bm, [[bm.verts.new((rp * math.cos(a), yp, rp * math.sin(a))) for i in range(segs) for a in (2.0 * math.pi * i / segs,)] for yp, rp, _ in prof], [prof[i][2] for i in range(len(prof) - 1)])
    brass = _finish("Hero_P12_BrassCasing45", bm, [m_br, m_pr, m_st], col, None, shadow=True, blur=True); ej = Vector(eject_world)
    for si, (f0, f1) in enumerate(BRASS_VIS_WINDOWS):
        vel = Vector((0.88, -0.34, 1.08)) if si == 0 else Vector((0.92, -0.30, 1.14))
        for off in range(0, f1 - f0 + 1):
            t = off / float(fps); ang = 11.5 * 2.0 * math.pi * t
            _kf(brass, f0 + off, location=ej + vel * t + Vector((0.0, 0.0, -4.9 * t * t)), rotation_euler=Euler((0.42 + 0.72 * ang, -0.30 + 0.48 * ang, 0.65 - 0.85 * ang), "XYZ"))
    SA.set_fcurve_interp(brass, "BEZIER", handle_type="AUTO_CLAMPED"); SA.set_fcurve_interp(brass, "CONSTANT", frames=[18, 502])
    SA.keyframe_visibility(brass, list(BRASS_VIS_WINDOWS), total_frames=tf); return brass

def build_m1911_and_bullet(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build sculpted Colt M1911A1 .45 ACP, live firing cycle (Shot 1 f2 & Shot 2 f502), brass & Bullet_45ACP."""
    _ = scene; fps, tf = int(getattr(C, "FPS", 60)), int(getattr(C, "TOTAL_FRAMES", 1350))
    y_muz, z_line, brand_text = float(getattr(C, "Y_MUZZLE", -1.35)), float(getattr(C, "Z_LINE", 1.28)), str(getattr(C, "BRAND_TEXT", "GOYAL S MO"))
    rest_loc = Vector((0.0, y_muz - MUZ_Y, z_line - MUZ_Z))
    root = bpy.data.objects.new("Hero_P12_M1911Root", None); root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.02
    root.location, root.rotation_mode, root.hide_render, root.hide_viewport = rest_loc, "XYZ", True, True; col.objects.link(root)
    slide_piv = bpy.data.objects.new("Hero_P12_M1911_SlidePiv", None); slide_piv.parent = root
    slide_piv.hide_render = slide_piv.hide_viewport = True; col.objects.link(slide_piv)
    mats = _make_m1911_materials(root); slide_mesh, brands = _build_slide(col, slide_piv, mats, brand_text)
    frame_objs = _build_frame_barrel_grips(col, root, mats); ham_piv, trig_piv, ht_objs = _build_hammer_trigger(col, root, mats)
    recoil_seq = ((0, 0.0, 0.0, 0.0, HAMMER_COCKED_DEG, 0.0), (1, -0.002, 0.8, -0.006, 0.0, -0.0055), (3, -0.011, 4.8, -0.036, 52.0, -0.0055),
                  (5, -0.015, 6.5, -0.048, 64.0, -0.0045), (7, -0.012, 5.2, -0.034, 62.0, -0.0030), (11, -0.005, 2.2, 0.0, HAMMER_COCKED_DEG, -0.0010),
                  (15, 0.001, -0.65, 0.0, HAMMER_COCKED_DEG, 0.0), (22, 0.0, 0.0, 0.0, HAMMER_COCKED_DEG, 0.0))
    for base_f in (1, 501):
        if base_f > 1:
            _kf(root, base_f - 1, location=rest_loc, rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ")); _kf(slide_piv, base_f - 1, location=Vector((0.0, 0.0, 0.0)))
            _kf(ham_piv, base_f - 1, rotation_euler=Euler((math.radians(HAMMER_COCKED_DEG), 0.0, 0.0), "XYZ")); _kf(trig_piv, base_f - 1, location=Vector((0.0, MUZ_Y - 0.090, MUZ_Z - 0.036)))
        for off, dy_r, climb_d, dy_sl, ham_d, dy_tr in recoil_seq:
            fr = min(tf, base_f + off)
            _kf(root, fr, location=rest_loc + Vector((0.0, dy_r, 0.0)), rotation_euler=Euler((math.radians(climb_d), 0.0, 0.0), "XYZ"))
            _kf(slide_piv, fr, location=Vector((0.0, dy_sl, 0.0))); _kf(ham_piv, fr, rotation_euler=Euler((math.radians(ham_d), 0.0, 0.0), "XYZ"))
            _kf(trig_piv, fr, location=Vector((0.0, MUZ_Y - 0.090 + dy_tr, MUZ_Z - 0.036)))
    _kf(root, tf, location=rest_loc, rotation_euler=Euler((0.0, 0.0, 0.0), "XYZ"))
    SA.set_fcurve_interp([root, slide_piv, ham_piv, trig_piv], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([root, slide_piv, ham_piv, trig_piv], "CONSTANT", frames=[23, 500, 523])
    gun_meshes = [slide_mesh, *brands, *frame_objs, *ht_objs]
    if hasattr(C, "GUN_VIS_WINDOWS"):
        wins = [(int(a), int(b)) for a, b in C.GUN_VIS_WINDOWS]
        for o in gun_meshes: SA.keyframe_visibility(o, wins, total_frames=tf)
    bullet = _build_bullet_45acp(col, C, tf); brass = _build_eject_brass45(col, (0.013, y_muz - 0.084, z_line + 0.012), fps, tf)
    return {"gun_root": root, "slide": slide_piv, "slide_mesh": slide_mesh, "bullet": bullet,
            "brass": brass, "brand": brands[0], "brands": brands, "gun_meshes": gun_meshes, "muzzle_loc": (0.0, y_muz, z_line)}
