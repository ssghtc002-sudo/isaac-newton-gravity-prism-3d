"""p12_pillows_stack.py — S3-12 Sculpted 28x44 Cotton Pillows, 55-Feather Burst/Rewind, 8-Pillow Stack & Climax Bulge (<= 350 lines, Blender 5.3)."""
from __future__ import annotations
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_PBR = _EP_SRC.parent / "assets" / "pbr"
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402

_PALETTE: tuple[tuple[tuple[float, float, float, float], tuple[float, float, float, float], bool], ...] = (
    ((0.89, 0.86, 0.81, 1.0), (0.12, 0.17, 0.28, 1.0), False), ((0.91, 0.89, 0.85, 1.0), (0.30, 0.37, 0.34, 1.0), True),
    ((0.86, 0.81, 0.74, 1.0), (0.48, 0.30, 0.20, 1.0), False), ((0.88, 0.88, 0.86, 1.0), (0.20, 0.27, 0.38, 1.0), True),
    ((0.85, 0.80, 0.73, 1.0), (0.38, 0.31, 0.25, 1.0), False), ((0.91, 0.89, 0.85, 1.0), (0.17, 0.18, 0.21, 1.0), True),
    ((0.87, 0.83, 0.77, 1.0), (0.27, 0.33, 0.23, 1.0), False), ((0.90, 0.87, 0.81, 1.0), (0.44, 0.16, 0.14, 1.0), False),
)

def _h01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF
    x ^= x >> 13; x = (x * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _mn(nt: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    nd = nt.nodes.new("ShaderNodeMath"); nd.operation, nd.use_clamp = op, clamp
    for i, v in enumerate((a, b)):
        if v is not None: (setattr(nd.inputs[i], "default_value", float(v)) if isinstance(v, (int, float)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs["Value"]
def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float = 0.0, t1: float = 1.0) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    nd.inputs["From Min"].default_value, nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value, nd.inputs["To Max"].default_value = float(f0), float(f1), float(t0), float(t1)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]
def _mix_c(nt: Any, fac: Any, a: Any, b: Any, blend: str = "MIX") -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", blend, True
    for i, v in ((0, fac), (6, a), (7, b)): (setattr(nd.inputs[i], "default_value", v) if isinstance(v, (int, float, tuple)) else nt.links.new(v, nd.inputs[i]))
    return nd.outputs[2]
def _kf_sock(sock: Any, keys: list[tuple[int, float]], nt: Any) -> None:
    for fr, v in keys: sock.default_value = float(v); sock.keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "BEZIER", handle_type="AUTO_CLAMPED")

def _load_cotton_pbr() -> dict[str, Path]:
    """Locate or fetch real 2K woven cotton PBR maps (`cotton_jersey_2k` / `Fabric003_2K-JPG`)."""
    for d in (_EP_PBR / "cotton_jersey_2k", _EP_PBR / "Fabric003_2K-JPG",
              cc0_assets.DEFAULT_CACHE_DIR / "textures_ph" / "cotton_jersey_2k", cc0_assets.DEFAULT_CACHE_DIR / "textures_acg" / "Fabric003_2K-JPG"):
        if d.is_dir():
            maps: dict[str, Path] = {}
            for fp in sorted(d.iterdir()):
                low = fp.name.lower()
                if fp.suffix.lower() not in (".jpg", ".jpeg", ".png"): continue
                if any(t in low for t in ("_diff", "_color", "_albedo")): maps["albedo"] = fp
                elif "_rough" in low: maps["roughness"] = fp
                elif "_nor_gl" in low or "_normalgl" in low: maps["normal"] = fp
                elif "_ao" in low: maps["ao"] = fp
            if "albedo" in maps: return maps
    for fn, args in ((cc0_assets.fetch_polyhaven_pbr, ("cotton_jersey", "2k")), (cc0_assets.fetch_ambientcg_pbr, ("Fabric003", "2K-JPG"))):
        try:
            if (got := fn(*args)): return got
        except Exception: pass
    return {}

def _build_cotton_mat(name: str, tint: tuple[float, ...], maps: dict[str, Path], striped: bool, local_obj: Any, sc_keys: list[tuple[int, float]], climax_back: bool, xray_cut: bool, tf: int) -> bpy.types.Material:
    """Real 2K woven cotton PBR + local-space bullet scorch + Beat 4B +X single-sided X-ray cutaway."""
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tc, mp = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled"), n("ShaderNodeTexCoord"), n("ShaderNodeMapping")
    tc.object = local_obj; mp.inputs["Scale"].default_value = (4.8, 3.4, 1.0); nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    def _img(fp: Path, nc: bool) -> Any:
        tx, im = n("ShaderNodeTexImage"), bpy.data.images.load(str(fp), check_existing=True)
        im.colorspace_settings.name = "Non-Color" if nc else "sRGB"; tx.image = im; nt.links.new(mp.outputs["Vector"], tx.inputs["Vector"]); return tx.outputs["Color"]
    col_s: Any = _mix_c(nt, 0.85, _img(maps["albedo"], False), tint, "MULTIPLY") if "albedo" in maps else tint
    if "ao" in maps: col_s = _mix_c(nt, 0.35, col_s, _img(maps["ao"], True), "MULTIPLY")
    if striped:
        wav = n("ShaderNodeTexWave"); wav.wave_type, wav.bands_direction = "BANDS", "X"
        wav.inputs["Scale"].default_value, wav.inputs["Distortion"].default_value = 22.0, 0.4; nt.links.new(tc.outputs["UV"], wav.inputs["Vector"])
        col_s = _mix_c(nt, _mr(nt, wav.outputs["Fac"], 0.40, 0.65, 0.0, 0.09), col_s, (0.68, 0.66, 0.63, 1.0))
    sep, ns = n("ShaderNodeSeparateXYZ"), n("ShaderNodeTexNoise"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 65.0, 6.0; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    r_xz = _mn(nt, "SQRT", _mn(nt, "MAXIMUM", _mn(nt, "ADD", _mn(nt, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]), _mn(nt, "MULTIPLY", sep.outputs["Z"], sep.outputs["Z"])), 1e-8))
    r_jit = _mn(nt, "ADD", r_xz, _mn(nt, "MULTIPLY", _mn(nt, "SUBTRACT", ns.outputs["Fac"], 0.5), 0.008))
    v_sc = n("ShaderNodeValue"); v_sc.name = "ScorchMask"; _kf_sock(v_sc.outputs[0], sc_keys, nt)
    sc_fac = _mn(nt, "MULTIPLY", v_sc.outputs[0], _mr(nt, sep.outputs["Y"], 0.010, 0.024, 0.0, 1.0) if climax_back else 1.0, True)
    if climax_back:
        col_s = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, r_jit, 0.006, 0.036, 0.42, 0.0), sc_fac, True), col_s, (0.36, 0.22, 0.10, 1.0))
    else:
        col_s = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, r_jit, 0.008, 0.025, 0.78, 0.0), sc_fac, True), col_s, (0.20, 0.12, 0.06, 1.0))
        col_s = _mix_c(nt, _mn(nt, "MULTIPLY", _mr(nt, r_jit, 0.005, 0.010, 0.96, 0.0), sc_fac, True), col_s, (0.012, 0.010, 0.009, 1.0))
    nt.links.new(col_s, bsdf.inputs["Base Color"])
    if "roughness" in maps: nt.links.new(_mr(nt, _img(maps["roughness"], True), 0.0, 1.0, 0.78, 0.92), bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = 0.84
    if "normal" in maps:
        nm = n("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.65; nt.links.new(_img(maps["normal"], True), nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bm_n = n("ShaderNodeBump"); bm_n.inputs["Strength"].default_value, bm_n.inputs["Distance"].default_value = 0.16, 0.0008; nt.links.new(ns.outputs["Fac"], bm_n.inputs["Height"]); nt.links.new(bm_n.outputs["Normal"], bsdf.inputs["Normal"])
    for k, val in (("Specular IOR Level", 0.22), ("Sheen Weight", 0.45), ("Sheen Roughness", 0.55), ("Subsurface Weight", 0.10), ("Subsurface Scale", 0.012)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = val
    if not xray_cut: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    # Beat 4B camera is at +X (0.54..0.62m) looking -X: cut +X side (local_x > -0.026) + Backfacing + Shadow Ray
    v_x = n("ShaderNodeValue"); v_x.name = "XRayCut"; _kf_sock(v_x.outputs[0], [(1, 0.0), (570, 0.0), (576, 1.0), (855, 1.0), (861, 0.0), (tf, 0.0)], nt)
    geom, lp, tr, mx = n("ShaderNodeNewGeometry"), n("ShaderNodeLightPath"), n("ShaderNodeBsdfTransparent"), n("ShaderNodeMixShader")
    cut_any = _mn(nt, "MAXIMUM", _mr(nt, sep.outputs["X"], -0.032, -0.018, 0.0, 1.0), _mn(nt, "MAXIMUM", geom.outputs["Backfacing"], lp.outputs["Is Shadow Ray"], True), True)
    nt.links.new(_mn(nt, "MULTIPLY", v_x.outputs[0], cut_any, True), mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat

def _build_piping_mat(name: str, rgba: tuple[float, ...], local_obj: Any, xray_cut: bool, tf: int) -> bpy.types.Material:
    mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf = n("ShaderNodeOutputMaterial"), n("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = rgba, 0.82
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.50
    if not xray_cut: nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    tc, sep, lp, tr, mx, v_x = (n(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeValue"))
    tc.object = local_obj; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    _kf_sock(v_x.outputs[0], [(1, 0.0), (570, 0.0), (576, 1.0), (855, 1.0), (861, 0.0), (tf, 0.0)], nt)
    nt.links.new(_mn(nt, "MULTIPLY", v_x.outputs[0], _mn(nt, "MAXIMUM", _mr(nt, sep.outputs["X"], -0.032, -0.018, 0.0, 1.0), lp.outputs["Is Shadow Ray"], True), True), mx.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat

def _make_pillow_mesh(name: str, w: float, h: float, thk: float, seed: int, compressed: bool, col: Any, add_pierce: bool = False, add_bulge: bool = False) -> bpy.types.Object:
    """Organic 28x44 sculpted plush pillow with cosine crown bulge, stitched flange, perimeter piping & wrinkles."""
    nx, nz, bm, exp_p, flange = 44, 28, bmesh.new(), (0.42 if compressed else 0.56), 0.010
    uv_l, ph1, ph2, ph3 = bm.loops.layers.uv.verify(), _h01(seed, 1) * 6.283, _h01(seed, 2) * 6.283, _h01(seed, 3) * 6.283
    def _pt(u: float, v: float, side: float) -> Vector:
        au, av = abs(u), abs(v); ear = 1.0 + 0.042 * ((au * av) ** 2.0)
        x, z = 0.5 * w * u * (1.0 + 0.030 * (1.0 - v * v)) * ear, 0.5 * h * v * (1.0 + 0.036 * (1.0 - u * u)) * ear
        dome = max(0.0, max(0.0, math.cos(0.5 * math.pi * min(1.0, au))) * max(0.0, math.cos(0.5 * math.pi * min(1.0, av)))) ** exp_p
        wr = 0.0036 * math.sin(2.8 * math.pi * u + ph1) * math.cos(2.3 * math.pi * v + ph2) + 0.0017 * math.sin(7.2 * math.pi * (u * 0.6 + v * 0.8) + ph3) * (1.0 - 0.5 * dome)
        return Vector((x, side * max(0.0, min(0.5 * thk + 0.0004, 0.5 * thk * dome + wr * (0.35 + 0.65 * dome))), z))
    fg = [[bm.verts.new(_pt(-1.0 + 2.0 * ix / nx, -1.0 + 2.0 * iz / nz, -1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    bg = [[fg[iz][ix] if (ix in (0, nx) or iz in (0, nz)) else bm.verts.new(_pt(-1.0 + 2.0 * ix / nx, -1.0 + 2.0 * iz / nz, 1.0)) for ix in range(nx + 1)] for iz in range(nz + 1)]
    for iz in range(nz):
        for ix in range(nx):
            uvs = ((ix / nx, iz / nz), ((ix + 1) / nx, iz / nz), ((ix + 1) / nx, (iz + 1) / nz), (ix / nx, (iz + 1) / nz))
            ff = bm.faces.new((fg[iz][ix], fg[iz][ix + 1], fg[iz + 1][ix + 1], fg[iz + 1][ix])); ff.smooth, ff.material_index = True, 0
            for lp, uv in zip(ff.loops, uvs): lp[uv_l].uv = uv
            fb = bm.faces.new((bg[iz][ix], bg[iz + 1][ix], bg[iz + 1][ix + 1], bg[iz][ix + 1])); fb.smooth, fb.material_index = True, 0
            for lp, uv in zip(fb.loops, (uvs[0], uvs[3], uvs[2], uvs[1])): lp[uv_l].uv = uv
    perim = [fg[0][ix] for ix in range(nx)] + [fg[iz][nx] for iz in range(nz)] + [fg[nz][ix] for ix in range(nx, 0, -1)] + [fg[iz][0] for iz in range(nz, 0, -1)]
    np_v = len(perim)
    fl_out = [bm.verts.new(Vector((v.co.x * (1.0 + flange / max(0.08, abs(v.co.x))), 0.0, v.co.z * (1.0 + flange / max(0.08, abs(v.co.z)))))) for v in perim]
    for i in range(np_v):
        j = (i + 1) % np_v; fc = bm.faces.new((perim[i], perim[j], fl_out[j], fl_out[i])); fc.smooth, fc.material_index = True, 0
        for lp in fc.loops: lp[uv_l].uv = (0.5 + lp.vert.co.x / max(0.1, w), 0.5 + lp.vert.co.z / max(0.1, h))
    n_tub, r_pip, rings, y_ax = 8, 0.0035, [], Vector((0.0, 1.0, 0.0))
    for i, vp in enumerate(perim):
        tv = (perim[(i + 1) % np_v].co - perim[(i - 1) % np_v].co).normalized(); on = Vector((tv.z, 0.0, -tv.x)).normalized()
        if on.dot(Vector((vp.co.x, 0.0, vp.co.z))) < 0.0: on = -on
        rings.append([bm.verts.new(vp.co + on * (r_pip * math.cos(a)) + y_ax * (r_pip * math.sin(a))) for k in range(n_tub) for a in (2.0 * math.pi * k / n_tub,)])
    for i in range(np_v):
        j = (i + 1) % np_v
        for k in range(n_tub):
            fp = bm.faces.new((rings[i][k], rings[j][k], rings[j][(k + 1) % n_tub], rings[i][(k + 1) % n_tub])); fp.smooth, fp.material_index = True, 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(bpy.data.materials.get("_TmpPil0") or bpy.data.materials.new("_TmpPil0"))
    me.materials.append(bpy.data.materials.get("_TmpPil1") or bpy.data.materials.new("_TmpPil1"))
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); obj = bpy.data.objects.new(name, me); col.objects.link(obj)
    if add_pierce:
        obj.shape_key_add(name="Basis", from_mix=False); sk = obj.shape_key_add(name="PierceDimple", from_mix=False)
        for idx, v in enumerate(me.vertices):
            r = math.hypot(v.co.x, v.co.z); g = math.exp(-((r / 0.042) ** 2.0)); rad = (0.008 * g) if r > 1e-4 else 0.0
            sk.data[idx].co = Vector((v.co.x + (v.co.x / max(1e-4, r)) * rad, v.co.y + (0.022 if v.co.y >= 0.0 else 0.018) * g, v.co.z + (v.co.z / max(1e-4, r)) * rad))
    if add_bulge:
        obj.shape_key_add(name="Basis", from_mix=False); sk = obj.shape_key_add(name="Bulge_Stop", from_mix=False)
        for idx, v in enumerate(me.vertices):
            if v.co.y > 0.004:
                r = math.hypot(v.co.x, v.co.z); sk.data[idx].co = Vector((v.co.x, v.co.y + 0.0405 * math.exp(-((r / 0.068) ** 2.0)) + 0.0110 * math.exp(-((r / 0.015) ** 2.0)), v.co.z))
            else: sk.data[idx].co = v.co.copy()
    return obj

def _make_feather_mesh(name: str, seed: int, mat: bpy.types.Material) -> bpy.types.Mesh:
    """Curved quill-and-barb white goose down feather silhouette (`bmesh`, backlit SSS)."""
    bm, ns = bmesh.new(), 14
    length, max_w, bend = 0.056 + 0.024 * _h01(seed, 1), 0.011 + 0.006 * _h01(seed, 2), 0.010 + 0.008 * _h01(seed, 3)
    ql, qr, vl, vr = [], [], [], []
    for i in range(ns + 1):
        u = i / float(ns); y, za, xs, qw = (u - 0.45) * length, bend * math.sin(math.pi * u), 0.0035 * math.sin(2.1 * math.pi * u + seed), 0.00055 * (1.0 - 0.65 * u)
        ve = 0.0 if u < 0.16 else (max(0.0, math.sin(math.pi * ((u - 0.16) / 0.84))) ** 0.72)
        wl = max_w * 0.88 * ve * (0.62 if (i in (5, 9) and _h01(seed, i) > 0.45) else 1.0)
        wr = max_w * 1.12 * ve * (0.68 if (i == 7 and _h01(seed, 19) > 0.45) else 1.0)
        ql.append(bm.verts.new((xs - qw, y, za + 0.0004))); qr.append(bm.verts.new((xs + qw, y, za + 0.0004)))
        vl.append(bm.verts.new((xs - qw - wl, y, za - 0.0018 * ve))); vr.append(bm.verts.new((xs + qw + wr, y, za - 0.0015 * ve)))
    for i in range(ns):
        for q in ((ql[i], qr[i], qr[i + 1], ql[i + 1]), (vl[i], ql[i], ql[i + 1], vl[i + 1]), (qr[i], vr[i], vr[i + 1], qr[i + 1])): bm.faces.new(q).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); me = bpy.data.meshes.new(name); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update(); return me

def _build_feather_mat() -> bpy.types.Material:
    mat = bpy.data.materials.new("Mat_P12_DownFeather"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, lp, tr, mx = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.97, 0.95, 0.91, 1.0), 0.66
    for k, v in (("Subsurface Weight", 0.65), ("Subsurface Scale", 0.015), ("Sheen Weight", 0.62), ("Specular IOR Level", 0.18)):
        if k in bsdf.inputs: bsdf.inputs[k].default_value = v
    nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs["Fac"]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[1]); nt.links.new(tr.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"]); return mat

def _add_corner_tags(idx: int, parent: Any, col: Any, m_tag: Any, m_num: Any, vis_w: list[tuple[int, int]], half_w: float, tf: int) -> list[Any]:
    """Diegetic woven fabric corner tags (`1`..`8`) sewn onto +X (camera-facing) & -X piping seams."""
    out: list[Any] = []
    for sgn, suf in ((1.0, "R"), (-1.0, "L")):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * 0.004, v.co.y * 0.036, v.co.z * 0.042))
        me = bpy.data.meshes.new(f"TagTab_{idx + 1}_{suf}_Mesh"); me.materials.append(m_tag); bm.to_mesh(me); bm.free()
        tab = bpy.data.objects.new(f"Hero_P12_CornerTag_{idx + 1}_{suf}", me); tab.parent, tab.location = parent, Vector((sgn * (half_w + 0.014), 0.0, 0.122)); col.objects.link(tab)
        SA.keyframe_visibility(tab, vis_w, total_frames=tf); out.append(tab)
        fc = bpy.data.curves.new(f"TagNum_{idx + 1}_{suf}_Curve", type="FONT")
        fc.body, fc.size, fc.extrude, fc.bevel_depth, fc.align_x, fc.align_y = str(idx + 1), 0.028, 0.0005, 0.00018, "CENTER", "CENTER"; fc.materials.append(m_num)
        num = bpy.data.objects.new(f"Hero_P12_TagNum_{idx + 1}_{suf}", fc); num.parent, num.location = tab, Vector((sgn * 0.0024, 0.0, 0.0))
        num.rotation_euler = Euler((0.5 * math.pi, 0.0, sgn * 0.5 * math.pi), "XYZ"); col.objects.link(num); SA.keyframe_visibility(num, vis_w, total_frames=tf); out.append(num)
    return out

def _build_smoke_curl(col: Any, z_line: float, tf: int) -> bpy.types.Object:
    """Feathered wispy 4D-noise smoke curl rising from Pillow #8 hot dent (f866..tf, shadow-bypassed)."""
    mat = bpy.data.materials.new("Mat_P12_StopSmokeCurl"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, bsdf, tr, mx, lp, lw, tc, sep, n4 = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeLayerWeight", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise"))
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value, lw.inputs["Blend"].default_value = (0.86, 0.83, 0.78, 1.0), 0.92, 0.40
    n4.noise_dimensions, n4.inputs["Scale"].default_value, n4.inputs["Detail"].default_value = "4D", 14.0, 6.0
    bm, ns, nr, rings = bmesh.new(), 26, 14, []
    for i in range(ns + 1):
        u = i / float(ns); z, rad = u * 0.24, 0.005 + 0.022 * (u ** 0.75)
        cx, cy = 0.018 * math.sin(4.2 * u) * u, 0.010 * math.cos(3.4 * u) * u
        rings.append([bm.verts.new((cx + rad * math.cos(a), cy + rad * math.sin(a), z)) for k in range(nr) for a in (2.0 * math.pi * k / nr,)])
    for i in range(ns):
        for k in range(nr): bm.faces.new((rings[i][k], rings[i][(k + 1) % nr], rings[i + 1][(k + 1) % nr], rings[i + 1][k])).smooth = True
    me = bpy.data.meshes.new("Hero_P12_StopSmokeCurl_Mesh"); me.materials.append(mat); bm.normal_update(); bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("Hero_P12_StopSmokeCurl", me); obj.location, obj.visible_shadow = Vector((0.0, 1.106, z_line + 0.008)), False; col.objects.link(obj)
    tc.object = obj; nt.links.new(tc.outputs["Object"], sep.inputs["Vector"]); nt.links.new(tc.outputs["Object"], n4.inputs["Vector"])
    _kf_sock(n4.inputs["W"], [(866, 0.0), (1100, 3.2), (tf, 6.4)], nt); v_sm = n("ShaderNodeValue")
    _kf_sock(v_sm.outputs[0], [(1, 0.0), (865, 0.0), (882, 0.36), (1180, 0.28), (tf, 0.20)], nt)
    core = _mn(nt, "POWER", _mn(nt, "SUBTRACT", 1.0, lw.outputs["Facing"], True), 2.1, True)
    fade = _mn(nt, "MULTIPLY", _mr(nt, sep.outputs["Z"], 0.0, 0.035, 0.0, 1.0), _mr(nt, sep.outputs["Z"], 0.14, 0.24, 1.0, 0.0), True)
    al = _mn(nt, "MULTIPLY", _mn(nt, "MULTIPLY", core, fade, True), _mn(nt, "MULTIPLY", _mr(nt, n4.outputs["Fac"], 0.36, 0.78, 0.0, 1.0), v_sm.outputs[0], True), True)
    nt.links.new(_mn(nt, "MULTIPLY", al, _mn(nt, "SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"], True), True), mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1]); nt.links.new(bsdf.outputs["BSDF"], mx.inputs[2]); nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    SA.keyframe_visibility(obj, [(866, tf)], total_frames=tf); return obj

def build_pillows_and_feathers(scene: Any, col: Any, C: Any) -> dict[str, Any]:
    """Build Single Pillow #1 + 55-Feather Burst/Rewind, 8-Pillow Zero-Gap Stack + Climax Bulge, and 18 Finale Feathers."""
    _ = scene
    tf, fps = int(getattr(C, "TOTAL_FRAMES", 1350)), float(getattr(C, "FPS", 60.0))
    y_single, z_line, y_front, pil_w, pil_h = float(getattr(C, "Y_SINGLE_PILLOW", 0.78)), float(getattr(C, "Z_LINE", 1.28)), float(getattr(C, "Y_STACK_FRONT", 0.22)), 0.54, 0.36
    maps = _load_cotton_pbr()
    stack_y = lambda i: float(C.pillow_stack_y(i)) if hasattr(C, "pillow_stack_y") else (y_front + (i + 0.5) * 0.105)
    stack_p = lambda i, f: float(C.stack_pillow_progress(i, f)) if hasattr(C, "stack_pillow_progress") else SA.smoothstep(350.0 + i * 14.5, 378.5 + i * 14.5, float(f))

    # 1) Single Pillow #1 (Beat 1B–2, f73..345): yanked up by f130, pierced at f148, rewinds intact f258..340, hidden >= f346
    single = _make_pillow_mesh("Hero_P12_SinglePillow", pil_w, pil_h, 0.14, 11, False, col, add_pierce=True)
    single.data.materials[0] = _build_cotton_mat("Mat_P12_SingleCotton", (0.89, 0.86, 0.80, 1.0), maps, False, single, [(1, 0.0), (147, 0.0), (151, 1.0), (258, 1.0), (336, 0.0), (tf, 0.0)], False, False, tf)
    single.data.materials[1] = _build_piping_mat("Mat_P12_SinglePiping", (0.14, 0.19, 0.30, 1.0), single, False, tf)
    p_rest, p_hold, sk_p = Vector((0.14, 0.96, 0.84)), Vector((0.0, y_single, z_line)), single.data.shape_keys.key_blocks["PierceDimple"]
    for fr in sorted(set(list(range(73, 346, 4)) + [73, 82, 126, 130, 135, 147, 148, 152, 160, 178, 255, 258, 336, 340, 345])):
        ff = float(fr)
        if fr <= 135:
            u = SA.ease_anticipation_overshoot(SA.clamp((ff - 80.0) / 50.0, 0.0, 1.0), 0.06, 0.08); sa = math.sin(math.pi * SA.clamp(u, 0.0, 1.0))
            loc, rot, sc, dp = p_rest.lerp(p_hold, u), Vector((0.26, -0.34, 0.40)) * (1.0 - SA.smoothstep(80.0, 130.0, ff)), Vector((1.0 - 0.04 * sa, 1.0 + 0.06 * sa, 1.0)), 0.0
        elif fr <= 257:
            k = SA.recoil_impulse(ff - 148.0, peak_frame=4.0, settle_frames=30.0, back_overshoot=0.14)
            loc, rot, sc, dp = p_hold + Vector((0.0, 0.032 * k, -0.008 * k)), Vector((0.11 * k, 0.0, 0.0)), Vector((1.0, 1.0 - 0.08 * max(0.0, k), 1.0)), SA.smoothstep(147.0, 152.0, ff)
        else: loc, rot, sc, dp = p_hold, Vector((0.0, 0.0, 0.0)), Vector((1.0, 1.0, 1.0)), 1.0 - SA.smootherstep(258.0, 338.0, ff)
        single.location, single.rotation_euler, single.scale, sk_p.value = loc, Euler(rot, "XYZ"), sc, dp
        single.keyframe_insert("location", frame=fr); single.keyframe_insert("rotation_euler", frame=fr); single.keyframe_insert("scale", frame=fr); sk_p.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp((single, single.data.shape_keys), "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(single, [(73, 345)], total_frames=tf)

    # 2) 16 Cotton Tufts & 55-Feather Volumetric Burst (f148..255 burst, f258..340 clean rewind!)
    m_fth = _build_feather_mat(); f_meshes = [_make_feather_mesh(f"P12_FeatherVar_{k}", 40 + k * 7, m_fth) for k in range(3)]
    m_tuft = bpy.data.materials.new("Mat_P12_CottonTuft"); m_tuft.use_nodes = True
    if (bt := m_tuft.node_tree.nodes.get("Principled BSDF")) is not None:
        bt.inputs["Base Color"].default_value, bt.inputs["Roughness"].default_value = (0.94, 0.91, 0.86, 1.0), 0.90
        if "Subsurface Weight" in bt.inputs: bt.inputs["Subsurface Weight"].default_value = 0.35
    bm_t = bmesh.new(); bmesh.ops.create_icosphere(bm_t, subdivisions=2, radius=0.011)
    for v in bm_t.verts: v.co *= 0.80 + 0.42 * math.sin(9.0 * v.co.x + 7.0 * v.co.y - 8.0 * v.co.z)
    for f in bm_t.faces: f.smooth = True
    me_t = bpy.data.meshes.new("P12_CottonTuft_Mesh"); me_t.materials.append(m_tuft); bm_t.to_mesh(me_t); bm_t.free()
    b_root = bpy.data.objects.new("Root_P12_FeatherBurst", None); b_root.hide_render = b_root.hide_viewport = True; col.objects.link(b_root)
    b_frs = sorted(set(list(range(148, 256, 8)) + [148, 152, 158, 168, 255, 258] + list(range(264, 341, 8)) + [338, 340]))
    t_pk = (255.0 - 148.0) / fps
    bt_fn = lambda fr: ((fr - 148.0) / fps) if fr <= 255 else (t_pk * (1.0 - SA.smootherstep(258.0, 338.0, float(fr))))
    tufts, b_fths = [], []
    for k in range(16):
        o = bpy.data.objects.new(f"Hero_P12_CottonTuft_{k + 1:02d}", me_t); o.parent, o.visible_shadow = b_root, False; col.objects.link(o)
        ang, sy0, vr, vy = 2.0 * math.pi * (k / 16.0) + 0.3 * _h01(k, 1), (0.85 if k >= 5 else 0.71), 0.25 + 0.45 * _h01(k, 2), (0.55 if k >= 5 else -0.35) * (0.7 + 0.6 * _h01(k, 3))
        for fr in b_frs:
            tt = bt_fn(fr); dr = (1.0 - math.exp(-3.6 * tt)) / 3.6; s = (0.65 + 0.75 * _h01(k, 4)) * SA.smoothstep(0.0, 0.08, tt)
            o.location, o.scale = Vector((vr * math.cos(ang) * dr, sy0 + vy * dr, z_line + vr * math.sin(ang) * dr - 0.10 * tt * tt)), Vector((s, s, s))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(148, 340)], total_frames=tf); tufts.append(o)
    for k in range(55):
        o = bpy.data.objects.new(f"Hero_P12_BurstFeather_{k + 1:02d}", f_meshes[k % 3]); o.parent, o.visible_shadow = b_root, False; col.objects.link(o)
        az, cone, spd = 2.0 * math.pi * _h01(k + 100, 1), 0.18 + 0.88 * (_h01(k + 100, 2) ** 0.75), 0.95 + 1.45 * _h01(k + 100, 3)
        vx, vy, vz = spd * math.sin(cone) * math.cos(az), spd * math.cos(cone) * (0.85 + 0.3 * _h01(k, 4)), spd * math.sin(cone) * math.sin(az) + 0.14
        ph, rx0, ry0, rz0, s0 = _h01(k, 5) * 6.283, _h01(k, 6) * 3.14, _h01(k, 7) * 3.14, _h01(k, 8) * 3.14, 0.78 + 0.56 * _h01(k, 9)
        for fr in b_frs:
            tt = bt_fn(fr); dr = (1.0 - math.exp(-3.1 * tt)) / 3.1; fl = 0.032 * math.sin(5.2 * tt + ph) * min(1.0, tt * 2.2); sv = s0 * SA.smoothstep(0.0, 0.045, tt)
            o.location = Vector((vx * dr + fl, 0.84 + vy * dr, z_line + vz * dr - 0.11 * tt * tt + 0.018 * math.cos(4.1 * tt + ph)))
            o.rotation_euler, o.scale = Euler((rx0 + 4.8 * tt, ry0 + 3.6 * tt, rz0 + 5.2 * tt), "XYZ"), Vector((sv, sv, sv))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(148, 340)], total_frames=tf); b_fths.append(o)

    # 3) 8-Pillow Zero-Gap Fortress Stack (Beat 3–6, f346..tf) + Diegetic Tags + Pillow #8 Bulge_Stop
    m_tag, m_num = bpy.data.materials.new("Mat_P12_WovenTag"), bpy.data.materials.new("Mat_P12_TagThread")
    for mm, c_v, r_v in ((m_tag, (0.86, 0.82, 0.74, 1.0), 0.88), (m_num, (0.06, 0.07, 0.09, 1.0), 0.86)):
        mm.use_nodes = True
        if (b0 := mm.node_tree.nodes.get("Principled BSDF")) is not None: b0.inputs["Base Color"].default_value, b0.inputs["Roughness"].default_value = c_v, r_v
    def _bulge_val(fr: float) -> float:
        if hasattr(C, "pillow8_bulge_at"):
            pk = max(float(C.pillow8_bulge_at(x)) for x in (878, 920, 1000)); raw = float(C.pillow8_bulge_at(fr))
            return SA.clamp(raw / 0.048, 0.0, 1.15) if (0.001 < pk <= 0.15) else SA.clamp(raw, 0.0, 1.15)
        return 0.0 if fr < 862.0 else SA.smoothstep(862.0, 878.0, fr)
    def _hit_frame(yt: float) -> int:
        if hasattr(C, "bullet_pos_at"):
            for fr in range(562, 876):
                if float(C.bullet_pos_at(float(fr))[1]) >= yt: return fr
        return int(round(562 + 300 * SA.clamp((yt - y_front) / 0.84, 0.0, 1.0)))

    stack_objs, tag_objs, slam_frs = [], [], sorted(set(list(range(346, 492, 4)) + [346, 480, 488, tf]))
    for i in range(8):
        tint, pip_c, striped = _PALETTE[i]; is_last, y_tgt = (i == 7), stack_y(i); f_hit = _hit_frame(y_tgt)
        sc_k = ([(1, 0.0), (861, 0.0), (878, 1.0), (tf, 1.0)] if is_last else [(1, 0.0), (f_hit - 1, 0.0), (f_hit + 4, 1.0), (tf, 1.0)])
        p_obj = _make_pillow_mesh(f"Hero_P12_StackPillow_{i + 1:02d}", pil_w, pil_h, 0.105, 200 + i * 19, True, col, add_bulge=is_last)
        p_obj.data.materials[0] = _build_cotton_mat(f"Mat_P12_StackCotton_{i + 1:02d}", tint, maps, striped, p_obj, sc_k, is_last, not is_last, tf)
        p_obj.data.materials[1] = _build_piping_mat(f"Mat_P12_StackPiping_{i + 1:02d}", pip_c, p_obj, not is_last, tf)
        x_start = 1.08 + 0.12 * (i % 3)
        for fr in slam_frs:
            pr = SA.clamp(stack_p(i, float(fr)), 0.0, 1.0); ov = SA.ease_anticipation_overshoot(pr, 0.0, 0.06) if pr < 1.0 else 1.0
            sq = math.sin(math.pi * SA.clamp((pr - 0.80) / 0.20, 0.0, 1.0)) if (0.80 < pr < 1.0) else 0.0
            p_obj.location = Vector((x_start * (1.0 - ov), y_tgt, z_line + 0.15 * math.sin(math.pi * pr)))
            p_obj.rotation_euler, p_obj.scale = Euler((0.18 * (1.0 - pr), -0.30 * (1.0 - pr), 0.35 * (1.0 - pr)), "XYZ"), Vector((1.0 - 0.06 * sq, 1.0 + 0.08 * sq, 1.0 + 0.04 * sq))
            p_obj.keyframe_insert("location", frame=fr); p_obj.keyframe_insert("rotation_euler", frame=fr); p_obj.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(p_obj, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(p_obj, [(346, tf)], total_frames=tf)
        if is_last:
            sk_b = p_obj.data.shape_keys.key_blocks["Bulge_Stop"]
            for fr in sorted(set([1, 860, 862] + list(range(863, 892, 2)) + [990, 1141, 1185, tf])): sk_b.value = _bulge_val(float(fr)); sk_b.keyframe_insert("value", frame=fr)
            SA.set_fcurve_interp(p_obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        tag_objs.extend(_add_corner_tags(i, p_obj, col, m_tag, m_num, [(346, tf)] if is_last else [(346, 570), (861, tf)], 0.5 * pil_w, tf)); stack_objs.append(p_obj)
    smoke = _build_smoke_curl(col, z_line, tf)

    # 4) 18 Gentle Finale Floating Feathers (Beat 6A–6C, f990..tf) softly framing lamp & sleepy face
    f_root = bpy.data.objects.new("Root_P12_FinaleFeathers", None); f_root.hide_render = f_root.hide_viewport = True; col.objects.link(f_root)
    fin_fths, fin_frs = [], sorted(set(list(range(990, tf + 1, 18)) + [990, tf]))
    for k in range(18):
        o = bpy.data.objects.new(f"Hero_P12_FinaleFeather_{k + 1:02d}", f_meshes[k % 3]); o.parent, o.visible_shadow = f_root, False; col.objects.link(o)
        sgn = -1.0 if (k % 2 == 0) else 1.0
        x0, y0, z0, vz, ph, sf = sgn * (0.16 + 0.24 * _h01(k + 300, 1)), 0.94 + 0.46 * _h01(k + 300, 2), z_line + 0.16 + 0.32 * _h01(k + 300, 3), 0.055 + 0.042 * _h01(k + 300, 4), _h01(k + 300, 5) * 6.283, 0.72 + 0.46 * _h01(k + 300, 6)
        for fr in fin_frs:
            tt = (fr - 990.0) / fps
            o.location = Vector((x0 + 0.042 * math.sin(1.45 * tt + ph), y0 + 0.022 * math.cos(1.15 * tt + ph), z0 - vz * tt))
            o.rotation_euler, o.scale = Euler((0.45 * math.sin(1.8 * tt + ph), 0.60 * math.cos(1.4 * tt + ph), ph + 0.7 * tt), "XYZ"), Vector((sf, sf, sf))
            o.keyframe_insert("location", frame=fr); o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(o, [(990, tf)], total_frames=tf); fin_fths.append(o)
    return {"single_pillow": single, "cotton_tufts": tufts, "burst_feathers": b_fths, "stack_pillows": stack_objs,
            "pillow8": stack_objs[-1], "corner_tags": tag_objs, "smoke_curl": smoke, "finale_feathers": fin_fths}
