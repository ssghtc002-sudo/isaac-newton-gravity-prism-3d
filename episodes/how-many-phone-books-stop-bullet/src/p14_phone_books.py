"""p14_phone_books.py — S3-14 QA6 Yellow Pages, Silver Duct Tape, Walnut/Steel Pedestal, Sculpted C-Clamps & Flushed Harness (<= 350L)."""
from __future__ import annotations
import math, os, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path: sys.path.insert(0, str(_p))
import cc0_assets, studio_animation as SA  # type: ignore[import-not-found]  # noqa: E402
def _h01(a: int, b: int) -> float:
    x = (((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF); x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0
def _mk_empty(name: str, col: Any, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    o = bpy.data.objects.new(name, None); o.empty_display_type, o.empty_display_size, o.location = "PLAIN_AXES", 0.04, loc; col.objects.link(o); o.parent = parent; return o
def _vis_tree(root: Any, windows: list[tuple[int, int]], tf: int, exclude: set[Any] | None = None) -> None:
    ex = exclude or set()
    for o in (x for x in [root, *root.children_recursive] if x not in ex): SA.keyframe_visibility(o, windows, total_frames=tf)
def _bm_to_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats: mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(mesh); bm.free(); mesh.update()
    o = bpy.data.objects.new(name, mesh); o.location = loc; col.objects.link(o); o.parent = parent; return o
def _add_box(bm: Any, sz: tuple[float, float, float], ctr: tuple[float, float, float], bw: float, segs: int, mi: int = 0) -> None:
    prev = set(bm.faces); ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
    if bw > 0.0: bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=bw, segments=segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    for f in (x for x in list(bm.faces) if x not in prev): f.material_index, f.smooth = mi, (bw > 0.0 and max(abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)) < 0.96)
def _add_cyl(bm: Any, rad: float, length: float, ctr: tuple[float, float, float], axis: str = "Y", segs: int = 20, mi: int = 0) -> None:
    prev, rot = set(bm.faces), (Matrix.Rotation(math.pi * 0.5, 4, "X") if axis == "Y" else (Matrix.Rotation(math.pi * 0.5, 4, "Y") if axis == "X" else Matrix.Identity(4)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=length, matrix=Matrix.Translation(ctr) @ rot)
    for f in (x for x in list(bm.faces) if x not in prev): f.material_index, f.smooth = mi, True
def _ribbon_coords(pts: list[tuple[float, float]], mid: float, w: float, thk: float, plane: str, closed: bool, ripple: float) -> list[tuple[float, float, float]]:
    n, hw, out = len(pts), 0.5 * w, []
    for i, (a, b) in enumerate(pts):
        p0, p1 = (pts[(i - 1) % n] if closed else pts[max(0, i - 1)]), (pts[(i + 1) % n] if closed else pts[min(n - 1, i + 1)])
        da, db = p1[0] - p0[0], p1[1] - p0[1]; ln = max(1e-6, math.hypot(da, db))
        oa, ob = (db / ln, -da / ln) if plane == "XY" else (-db / ln, da / ln); rp = ripple * math.sin(i * 1.9 + mid * 31.0)
        if plane == "XY":
            z0, z1 = mid - hw + 0.25 * rp, mid + hw + 0.25 * rp
            out.extend([(a + oa * rp, b + ob * rp, z0), (a + oa * rp, b + ob * rp, z1), (a + oa * (thk + rp), b + ob * (thk + rp), z0), (a + oa * (thk + rp), b + ob * (thk + rp), z1)])
        else: out.extend([(mid - hw, a, b), (mid + hw, a, b), (mid - hw, a + oa * thk, b + ob * thk), (mid + hw, a + oa * thk, b + ob * thk)])
    return out
def _add_ribbon(bm: Any, pts: list[tuple[float, float]], mid: float, w: float, thk: float, mi: int = 0, plane: str = "XY", closed: bool = True, ripple: float = 0.0, alt_pts: list[tuple[float, float]] | None = None) -> list[tuple[Any, tuple[float, float, float]]]:
    n, co0 = len(pts), _ribbon_coords(pts, mid, w, thk, plane, closed, ripple)
    co1, pairs = (_ribbon_coords(alt_pts, mid, w, thk, plane, closed, ripple) if alt_pts is not None else None), []
    def _mk(idx: int) -> Any:
        v = bm.verts.new(co0[idx])
        if co1 is not None: pairs.append((v, co1[idx]))
        return v
    for grp, sm, q_idx in (("out", True, (2, 3)), ("inn", True, (0, 1)), ("e1", False, (1, 3) if plane == "XY" else (0, 2)), ("e0", False, (2, 0) if plane == "XY" else (3, 1))):
        ring = [(_mk(4 * i + q_idx[0]), _mk(4 * i + q_idx[1])) for i in range(n)]
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            q = (ring[i][0], ring[j][0], ring[j][1], ring[i][1]) if grp == "out" else ((ring[j][0], ring[i][0], ring[i][1], ring[j][1]) if grp == "inn" else (ring[i][0], ring[i][1], ring[j][1], ring[j][0]))
            f = bm.faces.new(q); f.material_index, f.smooth = mi, sm
    if not closed:
        for st, ks in ((0, (0, 1, 3, 2)), (n - 1, (1, 0, 2, 3))): f = bm.faces.new([_mk(4 * st + k) for k in ks]); f.material_index, f.smooth = mi, False
    return pairs
def _fetch_acg_maps(asset_ids: tuple[str, ...]) -> dict[str, Path]:
    cache = Path(os.environ.get("STUDIO_CC0_CACHE", str(cc0_assets.DEFAULT_CACHE_DIR)))
    toks = (("albedo", ("_color", "_albedo")), ("roughness", ("_roughness",)), ("normal", ("_normalgl",)), ("ao", ("_ambientocclusion", "_ao")), ("metallic", ("_metalness", "_metallic")))
    for aid in asset_ids:
        for base in (cache / "textures_acg", Path("/tmp/studio_cc0_cache/textures_acg"), Path("/mnt/studio_cache/cc0/textures_acg")):
            folder = base / f"{aid}_2K-JPG"
            if folder.is_dir():
                maps = {k: fp for fp in sorted(folder.iterdir()) if fp.suffix.lower() in (".jpg", ".jpeg", ".png") for k, ks in toks if any(t in fp.name.lower() for t in ks)}
                if "albedo" in maps: return maps
        try:
            if (maps := cc0_assets.fetch_ambientcg_pbr(aid, res="2K-JPG")): return maps
        except Exception: continue
    return {}
def _build_materials(env_root: Any) -> dict[str, Any]:
    def _proc(name: str, rgba: tuple[float, ...], metal: float, rough: float, sc: tuple[float, ...] = (32.0, 32.0, 32.0), b_str: float = 0.12, b_dst: float = 0.0005, coat: float = 0.0, sheen: float = 0.0, spec: float = 0.45, aniso: float = 0.0, r_var: tuple[float, float] | None = None) -> Any:
        mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear()
        out, bsdf, tc, mp, ns = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise"))
        tc.object, mp.inputs["Scale"].default_value, ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = env_root, sc, 3.5, 6.0
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dst
        nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value, bsdf.inputs["Roughness"].default_value = rgba, metal, rough
        if r_var is not None:
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True; mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.28, 0.72
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = r_var[0], r_var[1]; nt.links.new(ns.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        for k, v in (("Specular IOR Level", spec), ("Coat Weight", coat), ("Sheen Weight", sheen), ("Anisotropic", aniso)):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); return mat
    def _pbr_acg(name: str, aids: tuple[str, ...], tint: tuple[float, ...], scale: float, rough_m: float, n_str: float, metal: float = 0.0, coat: float = 0.0, sheen: float = 0.0, min_r: float = 0.0, max_r: float = 1.0, spec: float = 0.42) -> Any:
        if not (maps := _fetch_acg_maps(aids)): return _proc(name, tint, metal, max(min_r, min(max_r, 0.68 * rough_m)), b_str=0.14 * n_str, coat=coat, sheen=sheen, spec=spec)
        m = cc0_assets.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=n_str, roughness_mult=rough_m, tint_rgba=tint, coord_object=env_root)
        nt = m.node_tree; bsdf = next((nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None:
            if not bsdf.inputs["Metallic"].is_linked: bsdf.inputs["Metallic"].default_value = metal
            if min_r > 0.0 or max_r < 1.0:
                ri = bsdf.inputs["Roughness"]
                if ri.is_linked:
                    src = ri.links[0].from_socket; nt.links.remove(ri.links[0]); cl = nt.nodes.new("ShaderNodeClamp")
                    cl.inputs["Min"].default_value, cl.inputs["Max"].default_value = min_r, max_r; nt.links.new(src, cl.inputs["Value"]); nt.links.new(cl.outputs["Result"], ri)
                else: ri.default_value = max(min_r, min(max_r, float(ri.default_value)))
            for k, v in (("Specular IOR Level", spec), ("Coat Weight", coat), ("Sheen Weight", sheen)):
                if k in bsdf.inputs: bsdf.inputs[k].default_value = v
        return m
    def _mul_color(mat: Any, fac_sock: Any, dark_rgba: tuple[float, float, float, float]) -> None:
        nt = mat.node_tree; bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"); mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type, mx.clamp_factor = "RGBA", "MULTIPLY", True; mx.inputs[7].default_value = dark_rgba; nt.links.new(fac_sock, mx.inputs[0])
        if bsdf.inputs["Base Color"].is_linked:
            prev = bsdf.inputs["Base Color"].links[0].from_socket; nt.links.remove(bsdf.inputs["Base Color"].links[0]); nt.links.new(prev, mx.inputs[6])
        else: mx.inputs[6].default_value = tuple(bsdf.inputs["Base Color"].default_value)
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    def _chain_bump(mat: Any, h_sock: Any, b_str: float, b_dst: float) -> None:
        nt = mat.node_tree; bsdf = next(nd for nd in nt.nodes if nd.type == "BSDF_PRINCIPLED"); bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = b_str, b_dst; nt.links.new(h_sock, bmp.inputs["Height"])
        if bsdf.inputs["Normal"].is_linked: pn = bsdf.inputs["Normal"].links[0].from_socket; nt.links.remove(bsdf.inputs["Normal"].links[0]); nt.links.new(pn, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    def _add_wave_bump(mat: Any, b_dir: str, sc: float, dst: float, det: float, b_str: float, b_dst: float) -> Any:
        nt = mat.node_tree; tc, wv = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexWave"); tc.object = env_root; wv.wave_type, wv.bands_direction, wv.wave_profile = "BANDS", b_dir, "SIN"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = sc, dst, det; nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); _chain_bump(mat, wv.outputs["Fac"], b_str, b_dst); return wv
    def _add_noise(mat: Any, sc: float, det: float) -> Any:
        nt = mat.node_tree; tc, ns = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"); tc.object = env_root; ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = sc, det; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"]); return ns
    pages = _pbr_acg("Mat_P14_PageBlock", ("Paper006", "Paper003"), (0.95, 0.89, 0.68, 1.0), 5.2, 1.12, 0.36, sheen=0.14, min_r=0.78, max_r=0.95, spec=0.28)
    _mul_color(pages, _add_wave_bump(pages, "Y", 440.0, 0.45, 4.0, 0.48, 0.00055).outputs["Fac"], (0.78, 0.72, 0.54, 1.0)); _mul_color(pages, _add_wave_bump(pages, "Y", 92.0, 0.32, 2.0, 0.26, 0.00085).outputs["Fac"], (0.86, 0.80, 0.64, 1.0))
    cover_y = _pbr_acg("Mat_P14_CoverYellow", ("Paper006", "Paper003"), (0.96, 0.63, 0.022, 1.0), 4.6, 1.02, 0.24, coat=0.02, sheen=0.08, min_r=0.58, max_r=0.78, spec=0.34)
    tape = _proc("Mat_P14_DuctTape", (0.52, 0.55, 0.58, 1.0), 0.65, 0.26, (44.0, 44.0, 44.0), 0.14, 0.00032, coat=0.28, sheen=0.05, spec=0.58, r_var=(0.23, 0.29))
    _add_wave_bump(tape, "X", 460.0, 0.0, 2.0, 0.24, 0.00024); _add_wave_bump(tape, "Z", 460.0, 0.0, 2.0, 0.22, 0.00024); _chain_bump(tape, _add_noise(tape, 55.0, 6.0).outputs["Fac"], 0.18, 0.00035)
    harness = _proc("Mat_P14_HarnessNylon", (0.025, 0.028, 0.035, 1.0), 0.0, 0.80, (140.0, 140.0, 140.0), 0.08, 0.00025, sheen=0.02, spec=0.20)
    if (bs_h := next((nd for nd in harness.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) and "Sheen Tint" in bs_h.inputs: bs_h.inputs["Sheen Tint"].default_value = (0.06, 0.07, 0.09, 1.0)
    _add_wave_bump(harness, "DIAGONAL", 280.0, 0.0, 2.0, 0.28, 0.00038); _add_wave_bump(harness, "X", 260.0, 0.0, 2.0, 0.16, 0.00025)
    steel = _proc("Mat_P14_ClampSteel", (0.68, 0.70, 0.74, 1.0), 0.95, 0.20, (280.0, 24.0, 280.0), 0.06, 0.00016, spec=0.64, aniso=0.55, r_var=(0.17, 0.23))
    steel_dk = _proc("Mat_P14_ClampSteelDark", (0.34, 0.36, 0.40, 1.0), 0.92, 0.27, (140.0, 28.0, 140.0), 0.06, 0.00018, spec=0.56, aniso=0.48, r_var=(0.24, 0.30))
    scrap_c = _proc("Mat_P14_ScrapCream", (0.94, 0.89, 0.72, 1.0), 0.0, 0.90, (160.0, 160.0, 160.0), 0.28, 0.0006, sheen=0.12, spec=0.16); _mul_color(scrap_c, _add_noise(scrap_c, 135.0, 6.0).outputs["Fac"], (0.76, 0.72, 0.60, 1.0))
    scrap_y = _proc("Mat_P14_ScrapYellow", (0.95, 0.64, 0.032, 1.0), 0.0, 0.88, (150.0, 150.0, 150.0), 0.26, 0.0005, sheen=0.10, spec=0.18); _mul_color(scrap_y, _add_noise(scrap_y, 120.0, 5.0).outputs["Fac"], (0.82, 0.68, 0.42, 1.0))
    walnut = _pbr_acg("Mat_P14_PedestalWalnut", ("Wood051", "Wood089", "Wood096"), (1.0, 0.84, 0.62, 1.0), 3.0, 0.58, 0.68, coat=0.08, min_r=0.35, max_r=0.42, spec=0.45)
    if (wbs := next((nd for nd in walnut.node_tree.nodes if nd.type == "BSDF_PRINCIPLED"), None)) and wbs.inputs["Base Color"].is_linked:
        wnt = walnut.node_tree; wp = wbs.inputs["Base Color"].links[0].from_socket; wnt.links.remove(wbs.inputs["Base Color"].links[0])
        whs = wnt.nodes.new("ShaderNodeHueSaturation"); whs.inputs["Saturation"].default_value, whs.inputs["Value"].default_value = 1.08, 2.6; wnt.links.new(wp, whs.inputs["Color"]); wnt.links.new(whs.outputs["Color"], wbs.inputs["Base Color"])
    shop_steel = _proc("Mat_P14_PedestalSteel", (0.56, 0.59, 0.63, 1.0), 0.92, 0.22, (240.0, 26.0, 240.0), 0.07, 0.00018, spec=0.60, aniso=0.52, r_var=(0.20, 0.24))
    return {"cover_y": cover_y, "pages": pages, "tape": tape, "harness": harness, "steel": steel, "steel_dk": steel_dk, "scrap_y": scrap_y, "scrap_c": scrap_c, "walnut": walnut, "shop_steel": shop_steel,
            "cover_b": _proc("Mat_P14_CoverBlack", (0.015, 0.016, 0.019, 1.0), 0.0, 0.68, (60.0, 60.0, 60.0), 0.05, 0.0002, spec=0.28), "groove": _proc("Mat_P14_PageGroove", (0.52, 0.45, 0.30, 1.0), 0.0, 0.94, (110.0, 110.0, 110.0), 0.16, 0.0004, spec=0.22),
            "buckle": _proc("Mat_P14_BuckleMatte", (0.022, 0.024, 0.030, 1.0), 0.35, 0.42, (90.0, 90.0, 90.0), 0.06, 0.00025, spec=0.36), "timber": _pbr_acg("Mat_P14_CradleTimber", ("Wood096", "Wood089", "Wood051"), (0.78, 0.62, 0.44, 1.0), 1.4, 0.96, 0.46, min_r=0.44, max_r=0.68),
            "ink_y": _proc("Mat_P14_InkYellow", (1.00, 0.74, 0.035, 1.0), 0.0, 0.44, b_str=0.01, spec=0.34), "ink_w": _proc("Mat_P14_InkWhite", (0.96, 0.94, 0.88, 1.0), 0.0, 0.50, b_str=0.02, spec=0.30), "char": _proc("Mat_P14_CharredPaper", (0.012, 0.009, 0.007, 1.0), 0.0, 0.96, (160.0, 160.0, 160.0), 0.48, 0.0012, spec=0.14)}
def _load_bold_font() -> Any:
    p = next((fp for fp in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if os.path.isfile(fp)), "")
    return bpy.data.fonts.load(p, check_existing=True) if p else None
def _build_phone_book_template(col: Any, C: Any, mats: dict[str, Any]) -> Any:
    hx, hz, thk = float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.BOOK_THICK)
    w, h, cov_t, root, bm = 2.0 * hx, 2.0 * hz, 0.0020, _mk_empty("P14_Book_Template", col), bmesh.new()
    pg_span, n_sig = thk - 2.0 * cov_t, 5; sig_t = pg_span / float(n_sig)
    for k in range(n_sig):
        yc, jit = -0.5 * pg_span + (k + 0.5) * sig_t, (0.00025 if (k % 2 == 0) else -0.00018)
        _add_box(bm, (w - 0.005 + jit, sig_t - 0.00025, h - 0.006 + jit), (0.0015, yc, 0.0), 0.0002, 1, 2)
        if k < n_sig - 1: _add_box(bm, (w - 0.0065, 0.00028, h - 0.0075), (0.0015, yc + 0.5 * sig_t, 0.0), 0.0, 1, 3)
    for sz, ctr, bw, sg, mi in (((w, cov_t, h), (0.0, -0.5 * thk + 0.5 * cov_t, 0.0), 0.0005, 2, 0), ((w, cov_t, h), (0.0, 0.5 * thk - 0.5 * cov_t, 0.0), 0.0005, 2, 0), ((0.0046, thk + 0.0003, h), (-hx + 0.0018, 0.0, 0.0), 0.0010, 3, 1), ((0.0048, thk + 0.0004, 0.022), (-hx + 0.0018, 0.0, hz - 0.022), 0.0004, 1, 0), ((0.0048, thk + 0.0004, 0.016), (-hx + 0.0018, 0.0, -hz + 0.018), 0.0004, 1, 0), ((w - 0.012, 0.0007, 0.058), (0.002, -0.5 * thk - 0.00035, hz - 0.073), 0.0002, 1, 1), ((w - 0.012, 0.0007, 0.020), (0.002, -0.5 * thk - 0.00035, -hz + 0.036), 0.0002, 1, 1), ((w - 0.022, 0.0006, 0.040), (0.002, 0.5 * thk + 0.0003, hz - 0.073), 0.0002, 1, 1), ((w - 0.022, 0.0006, 0.016), (0.002, 0.5 * thk + 0.0003, -hz + 0.036), 0.0002, 1, 1)): _add_box(bm, sz, ctr, bw, sg, mi)
    for rz in (hz - 0.106, hz - 0.128, -0.042, -0.068): _add_box(bm, (w - 0.024, 0.0004, 0.0024), (0.002, -0.5 * thk - 0.00022, rz), 0.0001, 1, 1)
    _bm_to_obj(bm, "P14_Book_Body", col, [mats["cover_y"], mats["cover_b"], mats["pages"], mats["groove"], mats["ink_w"]], parent=root)
    yf_t, yf_m, f_bold = -0.5 * thk - 0.0014, -0.5 * thk - 0.00065, _load_bold_font()
    for tag, body, sz, loc, rot, mk in (("Title", "YELLOW\nPAGES", 0.0245, (0.002, yf_t, hz - 0.073), (math.pi * 0.5, 0.0, 0.0), "ink_y"), ("Sub", "METRO DIRECTORY", 0.0112, (0.002, yf_m, hz - 0.117), (math.pi * 0.5, 0.0, 0.0), "cover_b"), ("Cat", "AUTO • HOME • BUSINESS", 0.0086, (0.002, yf_m, -0.055), (math.pi * 0.5, 0.0, 0.0), "cover_b"), ("Foot", "A-Z BUSINESS & RESIDENTIAL", 0.0082, (0.002, yf_t, -hz + 0.036), (math.pi * 0.5, 0.0, 0.0), "ink_w"), ("Spine", "YELLOW PAGES", 0.0135, (-hx - 0.0012, 0.0, 0.0), (0.0, -math.pi * 0.5, 0.0), "ink_y")):
        fd = bpy.data.curves.new(f"P14_BookFont_{tag}", type="FONT"); fd.body, fd.size, fd.extrude, fd.align_x, fd.align_y, fd.space_line = body, sz, 0.00040, "CENTER", "CENTER", 0.94
        if f_bold is not None: fd.font = f_bold
        fd.materials.append(mats[mk]); to = bpy.data.objects.new(f"P14_BookText_{tag}", fd); col.objects.link(to); to.parent = root; to.location, to.rotation_mode, to.rotation_euler = loc, "XYZ", Euler(rot, "XYZ")
    return root
def _clone_book(src: Any, name: str, col: Any, parent: Any, loc: tuple[float, float, float]) -> Any:
    dst = _mk_empty(name, col, loc=loc, parent=parent)
    for o in src.children_recursive:
        if o.type in ("MESH", "FONT"):
            dup = o.copy(); dup.data = o.data.copy(); dup.animation_data_clear(); dup.name = f"{name}_{o.name}"; col.objects.link(dup); dup.parent = dst; dup.matrix_basis = o.matrix_basis.copy()
    return dst
def _build_rip_petal(name: str, parent: Any, col: Any, y_loc: float, sign: float, f_start: int, f_peak: int, f_r0: int, f_r1: int, m_cov: Any, m_crm: Any, m_char: Any) -> Any:
    bm = bmesh.new()
    for ring, n_p, r0, r1_b, dy_b, mi in ((0, 16, 0.0090, 0.036 if sign > 0 else 0.025, 0.024 if sign > 0 else 0.013, 0), (1, 14, 0.0080, 0.026 if sign > 0 else 0.018, 0.019 if sign > 0 else 0.010, 1), (2, 12, 0.0068, 0.016 if sign > 0 else 0.013, 0.009 if sign > 0 else 0.006, 2)):
        for k in range(n_p):
            a0 = 2.0 * math.pi * (k + 0.17 * ring) / n_p; sp = (2.0 * math.pi / n_p) * (0.48 + 0.34 * _h01(k + ring * 13, 5))
            a1, am = a0 + sp, a0 + sp * (0.30 + 0.40 * _h01(k + ring * 23, 3))
            r1, dy = r1_b * (0.65 + 0.62 * _h01(k + ring * 17, 9)), sign * dy_b * (0.62 + 0.58 * _h01(k + ring * 7, 11))
            vs = [bm.verts.new(p) for p in ((r0 * math.cos(a0), 0.0, r0 * math.sin(a0)), (r0 * math.cos(a1), 0.0, r0 * math.sin(a1)), (r1 * math.cos(am), dy, r1 * math.sin(am)))]
            f = bm.faces.new(vs if sign > 0 else list(reversed(vs))); f.material_index, f.smooth = mi, False
    _add_cyl(bm, 0.0120, 0.016, (0.0, -sign * 0.0040, 0.0), "Y", 20, 2); o = _bm_to_obj(bm, name, col, [m_cov, m_crm, m_char], parent=parent, loc=(0.0, y_loc, 0.0))
    for fr, sc in ([(1, 0.001), (max(1, f_start - 1), 0.001), (f_peak, 1.0)] + ([(f_r0, 1.0), (f_r1, 0.001)] if f_r0 > f_peak else [])): o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED"); return o
def _shred_mesh(nm: str, mt: Any, v: int) -> Any:
    bm, ar, lng = bmesh.new(), 1.4 + 1.8 * _h01(v + 3, 7), 0.022 + 0.018 * _h01(v + 5, 11)
    hx_s, hz_s, t0, t1, sk = 0.5 * lng, 0.5 * (lng / ar), 0.72 + 0.42 * _h01(v, 13), 0.72 + 0.42 * _h01(v, 17), 0.18 * (_h01(v, 19) - 0.5)
    curl, twist, nu, nv, grid = (0.0038 + 0.0034 * _h01(v, 23)) * (1.0 if v % 2 == 0 else -1.0), 0.0026 * (_h01(v, 29) - 0.5), 5, 3, []
    for iu in range(nu):
        u, row = -1.0 + 2.0 * iu / float(nu - 1), []; tap = t0 + (t1 - t0) * (0.5 * (u + 1.0))
        for iw in range(nv):
            w = -1.0 + 2.0 * iw / float(nv - 1); edge = (iu in (0, nu - 1)) or (iw in (0, nv - 1))
            jx = (0.18 * (_h01(v * 31 + iu * 7 + iw, 37) - 0.5) - (0.24 if (iu == nu - 1 and iw == nv - 1 and v % 3 == 0) else 0.0)) if edge else 0.0
            jz = (0.26 * (_h01(v * 41 + iu * 11 + iw, 43) - 0.5) - (0.30 if (iu == 2 and iw == 0 and v % 2 == 1) else 0.0)) if edge else 0.0
            row.append(bm.verts.new((hx_s * (u + jx + sk * w), curl * (u * u - 0.35) + twist * u * w + 0.0014 * (_h01(v * 17 + iu * 5 + iw, 53) - 0.5), hz_s * tap * (w + jz))))
        grid.append(row)
    for iu in range(nu - 1):
        for iw in range(nv - 1): bm.faces.new((grid[iu][iw], grid[iu + 1][iw], grid[iu + 1][iw + 1], grid[iu][iw + 1])).smooth = False
    me = bpy.data.meshes.new(nm); me.materials.append(mt); bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(me); bm.free(); me.update(); return me
def _cull_cam_ndc(pt: tuple[float, float, float], cp: tuple[Any, ...]) -> bool:
    cl, ct, ln = Vector(cp[0]), Vector(cp[1]), float(cp[2]); v = Vector(pt) - cl
    if v.length < 0.60: return True
    fwd = (ct - cl).normalized(); rgt = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized(); up = rgt.cross(fwd); zc = v.dot(fwd)
    return zc > 0.01 and ((v.dot(rgt) * ln / (zc * 10.125)) > 0.45 and (v.dot(up) * ln / (zc * 18.0)) < -0.45)
def _build_shred_burst(prefix: str, n: int, parent: Any, col: Any, orig_f: tuple[float, float, float], orig_b: tuple[float, float, float], f_burst: int, f_end: int, m_y: Any, m_c: Any, tf: int, z_floor: float, mode: str = "rear_blast", t_lead: float = 0.02, reach: float = 0.36, rewind_pair: tuple[int, int] | None = None, max_x: float | None = None, cam_pose: tuple[Any, ...] | None = None) -> list[Any]:
    mes_y, mes_c = [_shred_mesh(f"{prefix}_Y{v}", m_y, v) for v in range(8)], [_shred_mesh(f"{prefix}_C{v}", m_c, v) for v in range(8)]
    scraps, (f_r0, f_r1) = [], (rewind_pair if rewind_pair else (0, 0))
    kfs, vis_end = sorted({*range(f_burst, f_end + 1, 2), f_end} | (set(range(f_r0, f_r1 + 1, 2)) | {f_r0, f_r1} if rewind_pair else set())), (f_r1 if rewind_pair else f_end)
    for i in range(n):
        ang, sr, sy = 2.0 * math.pi * _h01(i + 17, n * 3 + 1), 0.28 + 0.72 * _h01(i + 53, 5), 0.14 + 0.96 * _h01(i + 91, 7)
        if mode == "front_fan":
            is_f = (i % 4 != 3)
            org = (orig_f[0] + 0.04 * (_h01(i, 41) - 0.5), orig_f[1] - 0.004, orig_f[2] + 0.04 * (_h01(i, 43) - 0.5)) if is_f else (orig_b[0] + (0.11 if i % 2 == 0 else -0.11), orig_b[1] - 0.015, orig_b[2] + 0.05 * (_h01(i, 47) - 0.5))
            vx, vy, vz = ((sr * math.cos(ang)) if is_f else ((0.75 + 0.45 * sr) * (1.0 if i % 2 == 0 else -1.0))), (-0.72 * sy if is_f else -0.18 * sy), sr * math.sin(ang) + 0.18
        elif mode == "front":
            org = (orig_f[0] + 0.04 * (_h01(i, 41) - 0.5), orig_f[1] - 0.004, orig_f[2] + 0.04 * (_h01(i, 43) - 0.5)); vx, vy, vz = sr * math.cos(ang), -0.62 * sy, sr * math.sin(ang) + 0.22
        else:
            org = (orig_b[0] + 0.024 * (_h01(i, 41) - 0.5), orig_b[1] + 0.004 * _h01(i, 43), orig_b[2] + 0.024 * (_h01(i, 47) - 0.5)); vx, vy, vz = 0.74 * sr * math.cos(ang), 0.16 + 1.05 * sy, 0.78 * sr * math.sin(ang) + 0.12
        def _pr(fr: float, org=org, vx=vx, vy=vy, vz=vz, wx=13.0 * (_h01(i, 11) - 0.5), wy=15.0 * (_h01(i, 13) - 0.5), wz=12.0 * (_h01(i, 19) - 0.5)) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
            t_pk = t_lead + max(0.0, (float(f_end) - float(f_burst)) / 60.0)
            t = t_pk * (1.0 - SA.smoothstep(float(f_r0), float(f_r1), fr)) if (rewind_pair and fr > f_end) else (t_lead + max(0.0, (min(fr, float(f_end)) - float(f_burst)) / 60.0))
            d = 1.0 - math.exp(-4.4 * t)
            return ((org[0] + vx * d * reach, org[1] + vy * d * (reach * 1.18), max(z_floor, org[2] + vz * d * (reach * 0.94) - 0.14 * t * t)), (wx * t, wy * t, wz * t))
        if any((max_x is not None and _pr(fr)[0][0] > max_x) or (cam_pose is not None and _cull_cam_ndc(_pr(fr)[0], cam_pose)) for fr in (f_burst, min(316, f_end), f_end)): continue
        sc = 0.65 + 0.65 * _h01(i + 3, 29); o = bpy.data.objects.new(f"{prefix}_{i:02d}", mes_y[i % 8] if (i % 3 == 0) else mes_c[i % 8]); o.parent = parent; o.scale = (sc, sc, sc); col.objects.link(o)
        SA.animate_world_handoff(o, _pr, kfs, interp="BEZIER", vis_windows=[(f_burst, vis_end)], total_frames=tf); scraps.append(o)
    return scraps
def _build_bench_cradle(name: str, col: Any, parent: Any, C: Any, y0: float, y1: float, m_wd: Any, m_st: Any, m_dk: Any, straps: bool = False) -> Any:
    bm, zb, zs, hx, ym, dp = bmesh.new(), float(C.Z_BENCH_TOP), float(C.Z_STACK_BASE), float(C.BOOK_HALF_X), 0.5 * (y0 + y1), y1 - y0
    ped_h = (zs - zb) - 0.032; _add_box(bm, (0.296, dp, 0.016), (0.0, ym, zb + 0.008), 0.002, 2, 2); _add_box(bm, (0.256, dp - 0.014, ped_h), (0.0, ym, zb + 0.016 + 0.5 * ped_h), 0.003, 2, 0)
    for sx in (-0.132, 0.132): [_add_cyl(bm, 0.008, 0.012, (sx, sy, zb + 0.018), "Z", 6, 1) for sy in (y0 + 0.024, y1 - 0.024)]
    _add_box(bm, (0.264, dp, 0.016), (0.0, ym, zs - 0.008), 0.002, 2, 2 if straps else 1); [_add_box(bm, (0.012, dp - 0.008, 0.032), (sx, ym, zs + 0.016), 0.0018, 2, 1) for sx in (-(hx + 0.011), hx + 0.011)]
    if straps: [_add_box(bm, (0.014, 0.014, ped_h + 0.004), (sx, sy, zb + 0.016 + 0.5 * ped_h), 0.0015, 2, 2) for sx, sy in ((-0.128, y0 + 0.010), (-0.128, y1 - 0.010), (0.128, y0 + 0.010), (0.128, y1 - 0.010))]
    return _bm_to_obj(bm, name, col, [m_wd, m_st, m_dk], parent=parent)
def _build_clamp_bars(name: str, col: Any, parent: Any, C: Any, y0: float, y1: float, zc: float, m_st: Any, m_dk: Any) -> Any:
    bm, hx, hz, ym, span = bmesh.new(), float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), 0.5 * (y0 + y1), (y1 - y0) + 0.044
    for sy in (y0 - 0.007, y1 + 0.007):
        [_add_box(bm, (2.0 * hx + 0.044, 0.011, 0.022), (0.0, sy, sz), 0.0018, 2, 0) for sz in (zc - hz + 0.014, zc + hz - 0.014)]
        [_add_box(bm, (0.018, 0.011, 2.0 * hz - 0.004), (sx, sy, zc), 0.0018, 2, 0) for sx in (-(hx + 0.012), hx + 0.012)]
    for sx in (-(hx + 0.014), hx + 0.014):
        for sz in (zc - hz + 0.014, zc + hz - 0.014): _add_cyl(bm, 0.0050, span, (sx, ym, sz), "Y", 14, 0); [_add_cyl(bm, 0.0095, 0.008, (sx, sy, sz), "Y", 6, 0) for sy in (y0 - 0.017, y1 + 0.017)]
        _add_cyl(bm, 0.0055, 0.032, (sx, y0 - 0.032, zc + hz - 0.014), "Y", 12, 0); _add_cyl(bm, 0.0036, 0.052, (sx, y0 - 0.046, zc + hz - 0.014), "X", 10, 1)
    return _bm_to_obj(bm, name, col, [m_st, m_dk], parent=parent)
def _add_c_spindle(bm: Any, x: float, y0: float, y1: float, z: float, t_axis: str = "X", y_boss: float = 0.034) -> None:
    _add_cyl(bm, 0.0160, 0.0055, (x, y0 - 0.0038, z), "Y", 24, 0); _add_cyl(bm, 0.0080, 0.008, (x, y0 - 0.0095, z), "Y", 16, 0); _add_cyl(bm, 0.0155, 0.0070, (x, y1 + 0.0042, z), "Y", 24, 0)
    _add_cyl(bm, 0.0120, 0.020, (x, y0 - y_boss, z), "Y", 20, 0); _add_cyl(bm, 0.0050, y_boss + 0.044, (x, y0 - 0.5 * (y_boss + 0.048), z), "Y", 18, 0); _add_cyl(bm, 0.0080, 0.013, (x, y0 - y_boss - 0.044, z), "Y", 16, 0); _add_cyl(bm, 0.0035, 0.056, (x, y0 - y_boss - 0.044, z), t_axis, 12, 0)
    for k in range(8): _add_cyl(bm, 0.0060, 0.0020, (x, y0 - 0.015 - k * 0.0076, z), "Y", 16, 1)
    for s in (-0.028, 0.028): _add_cyl(bm, 0.0055, 0.007, (x + (s if t_axis == "X" else 0.0), y0 - y_boss - 0.044, z + (s if t_axis == "Z" else 0.0)), t_axis, 12, 0)
def _build_sculpted_c_clamps(name: str, col: Any, parent: Any, C: Any, y0: float, y1: float, m_st: Any, m_dk: Any) -> Any:
    bm, hx, hz = bmesh.new(), float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z)
    top_yz = [(y0 - 0.032, -0.020), (y0 - 0.034, 0.042), (y0 - 0.030, 0.106), (y0 - 0.016, hz + 0.014), (y0 + 0.022, hz + 0.026), (0.0, hz + 0.032), (y1 - 0.022, hz + 0.026), (y1 + 0.014, hz + 0.014), (y1 + 0.022, 0.106), (y1 + 0.020, 0.042), (y1 + 0.008, -0.020)]
    top_out = [(y + (0.0 if 3 <= i <= 7 else (-0.011 if i < 3 else 0.011)), z + (0.011 if 3 <= i <= 7 else 0.0)) for i, (y, z) in enumerate(top_yz)]
    for cx in (-0.086, 0.104):
        _add_ribbon(bm, top_yz, cx, 0.008, 0.014, 1, "YZ", False); _add_ribbon(bm, top_yz, cx, 0.015, 0.0042, 0, "YZ", False); _add_ribbon(bm, top_out, cx, 0.015, 0.0042, 0, "YZ", False); _add_c_spindle(bm, cx, y0, y1, -0.020, "X", 0.034)
    for s in (-1.0, 1.0):
        lo_xy = [(s * 0.068, y0 - 0.042), (s * (hx + 0.016), y0 - 0.040), (s * (hx + 0.028), y0 - 0.018), (s * (hx + 0.032), 0.0), (s * (hx + 0.026), y1 + 0.016), (s * (hx + 0.012), y1 + 0.024), (s * 0.068, y1 + 0.008)]
        pts = lo_xy if s > 0 else list(reversed(lo_xy)); out_p = [(x + s * 0.012, y) if abs(x) > hx else (x, y + (-0.012 if y < 0 else 0.012)) for x, y in pts]
        _add_ribbon(bm, pts, -0.084, 0.009, 0.014, 1, "XY", False); _add_ribbon(bm, pts, -0.084, 0.016, 0.0042, 0, "XY", False); _add_ribbon(bm, out_p, -0.084, 0.016, 0.0042, 0, "XY", False); _add_c_spindle(bm, s * 0.068, y0, y1, -0.084, "Z", 0.044)
    return _bm_to_obj(bm, name, col, [m_st, m_dk], parent=parent)
def _build_chest_tape_wrap(col: Any, parent: Any, C: Any, y2_f: float, y2_b: float, y_piv: float, m_tape: Any) -> Any:
    """Beat 1B: 2 flush silver woven duct-tape straps (+3.5..5.5mm torso clearance, 0 poke, Recoil1B shape key at f172)."""
    bm, hx, yf, yb, tf, f_t2 = bmesh.new(), float(C.BOOK_HALF_X), y2_f - y_piv, y2_b - y_piv, int(C.TOTAL_FRAMES), int(C.EV["two_books_hit"])
    _lp = lambda cr, cl, ybk: [(-hx - 0.001, yf - 0.001), (0.0, yf - 0.0012), (hx + 0.001, yf - 0.001), (hx + 0.0012, yf + 0.008), (hx + 0.0012, 0.5 * (yf + yb)), (hx + 0.0012, yb + 0.001), *cr, (0.0, ybk), *reversed(cl), (-hx - 0.0012, yb + 0.001), (-hx - 0.0012, 0.5 * (yf + yb)), (-hx - 0.0012, yf + 0.008)]
    lo0r, lo0l = ((0.107, -0.100), (0.132, -0.070), (0.151, -0.040), (0.161, -0.010), (0.162, 0.020), (0.157, 0.050), (0.150, 0.080), (0.125, 0.110), (0.078, 0.130)), ((-0.114, -0.100), (-0.138, -0.070), (-0.155, -0.040), (-0.162, -0.010), (-0.163, 0.020), (-0.161, 0.050), (-0.152, 0.080), (-0.130, 0.110), (-0.091, 0.130))
    lo1r, lo1l = ((0.102, -0.100), (0.136, -0.070), (0.155, -0.040), (0.164, -0.010), (0.166, 0.020), (0.162, 0.050), (0.153, 0.080), (0.127, 0.110), (0.083, 0.126)), ((-0.109, -0.100), (-0.137, -0.070), (-0.151, -0.040), (-0.158, -0.010), (-0.158, 0.020), (-0.154, 0.050), (-0.150, 0.080), (-0.127, 0.110), (-0.082, 0.126))
    hi0r, hi0l = ((0.134, -0.100), (0.152, -0.070), (0.160, -0.040), (0.167, -0.010), (0.169, 0.020), (0.167, 0.050), (0.156, 0.080), (0.136, 0.110), (0.115, 0.134)), ((-0.137, -0.100), (-0.156, -0.070), (-0.163, -0.040), (-0.168, -0.010), (-0.169, 0.020), (-0.167, 0.050), (-0.163, 0.080), (-0.146, 0.110), (-0.113, 0.134))
    hi1r, hi1l = ((0.130, -0.100), (0.149, -0.070), (0.162, -0.040), (0.170, -0.010), (0.172, 0.020), (0.170, 0.050), (0.160, 0.080), (0.148, 0.110), (0.117, 0.135)), ((-0.128, -0.100), (-0.154, -0.070), (-0.160, -0.040), (-0.165, -0.010), (-0.166, 0.020), (-0.165, 0.050), (-0.156, 0.080), (-0.134, 0.110), (-0.112, 0.135))
    morph = [p for dz, cr0, cl0, y0, cr1, cl1, y1 in ((-0.080, lo0r, lo0l, 0.131, lo1r, lo1l, 0.125), (-0.015, hi0r, hi0l, 0.138, hi1r, hi1l, 0.139)) for p in _add_ribbon(bm, _lp(cr0, cl0, y0), dz, 0.036, 0.0011, 0, "XY", True, 0.00028, alt_pts=_lp(cr1, cl1, y1))]
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); idx_map = {v.index: co for v, co in morph}
    obj = _bm_to_obj(bm, "P14_TwoBooks_DuctTape", col, [m_tape], parent=parent); obj.shape_key_add(name="Basis", from_mix=False); sk = obj.shape_key_add(name="Recoil1B", from_mix=False)
    for vi, co in idx_map.items(): sk.data[vi].co = Vector(co)
    for fr, val in ((1, 0.0), (166, 0.0), (f_t2, 1.0), (182, 1.0), (190, 0.65), (193, 0.0), (tf, 0.0)): sk.value = val; sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return obj
def _build_nylon_harness(col: Any, parent: Any, C: Any, y_mid8: float, m_nyl: Any, m_bkl: Any) -> tuple[Any, Any]:
    bm, hx, hz, zc, tf = bmesh.new(), float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.Z_STACK_CENTER), int(C.TOTAL_FRAMES)
    yf, yb = float(C.Y_STACK_FRONT) - y_mid8, float(C.Y_STACK_BACK) - y_mid8
    bk_pts = [(-hx - 0.001, yf - 0.002), (0.0, yf - 0.0025), (hx + 0.001, yf - 0.002), (hx + 0.0025, yf + 0.008), (hx + 0.0025, yb - 0.008), (hx + 0.001, yb + 0.002), (-hx - 0.001, yb + 0.002), (-hx - 0.0025, yb - 0.008), (-hx - 0.0025, yf + 0.008)]
    for dz in (-0.074, 0.068): _add_ribbon(bm, bk_pts, dz, 0.040, 0.0026, 0, "XY", True, 0.00015)
    rib_up = [(-0.098, yb + 0.002), (0.0, yb + 0.002), (0.098, yb + 0.002), (0.116, 1.262 - y_mid8), (0.144, 1.318 - y_mid8), (0.160, 1.380 - y_mid8), (0.152, 1.442 - y_mid8), (0.114, 1.496 - y_mid8), (0.0, 1.506 - y_mid8), (-0.114, 1.496 - y_mid8), (-0.152, 1.442 - y_mid8), (-0.160, 1.380 - y_mid8), (-0.144, 1.318 - y_mid8), (-0.116, 1.262 - y_mid8)]
    rib_hn = [(x, y if y <= yb + 0.005 else (y - 0.032)) for x, y in rib_up]
    def _inv_rx(y_w: float, dz_w: float, deg: float = 2.5) -> tuple[float, float]:
        dy, a = y_w - y_mid8, math.radians(deg); c, s = math.cos(a), math.sin(a); return (dy * c - dz_w * s, dy * s + dz_w * c)
    book_yz = [(yb + 0.002, -hz - 0.0025), (0.0, -hz - 0.003), (yf - 0.0025, -hz - 0.0025), (yf - 0.0035, -0.055), (yf - 0.0035, 0.055), (yf - 0.0025, hz + 0.0025), (0.0, hz + 0.003), (yb + 0.002, hz + 0.0025)]
    sh_up = [(1.216 - y_mid8, 1.412 - zc), (1.290 - y_mid8, 1.443 - zc), (1.365 - y_mid8, 1.474 - zc), (1.398 - y_mid8, 1.479 - zc), (1.430 - y_mid8, 1.480 - zc), (1.462 - y_mid8, 1.466 - zc), (1.492 - y_mid8, 1.428 - zc), (1.508 - y_mid8, 1.344 - zc), (1.500 - y_mid8, 1.152 - zc)]
    sh_hn = [_inv_rx(yw, dzw) for yw, dzw in ((1.228, 0.168), (1.268, 0.204), (1.302, 0.218), (1.336, 0.226), (1.370, 0.214), (1.402, 0.185), (1.434, 0.144), (1.462, 0.098), (1.468, -0.088))]
    morph: list[tuple[Any, tuple[float, float, float]]] = [*_add_ribbon(bm, rib_up, -0.088, 0.034, 0.0024, 0, "XY", True, 0.00015, alt_pts=rib_hn)]
    for sx in (-0.112, 0.112): morph.extend(_add_ribbon(bm, book_yz + sh_up, sx, 0.030, 0.0026, 0, "YZ", False, alt_pts=book_yz + sh_hn))
    for sx in (-0.086, 0.086):
        for dz in (-0.074, 0.068): _add_box(bm, (0.046, 0.010, 0.048), (sx, yf - 0.0055, dz), 0.0016, 2, 1); _add_box(bm, (0.050, 0.006, 0.012), (sx, yf - 0.0065, dz), 0.0009, 1, 1)
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); idx_map = {v.index: co for v, co in morph}
    obj = _bm_to_obj(bm, "P14_Stack8_ChestHarness", col, [m_nyl, m_bkl], parent=parent)
    obj.shape_key_add(name="Basis", from_mix=False); sk = obj.shape_key_add(name="Hunch6B", from_mix=False)
    for vi, co in idx_map.items(): sk.data[vi].co = Vector(co)
    for fr in sorted({1, 1272, 1280, *range(1284, 1344, 4), 1344, tf}): sk.value = SA.smoothstep(1280.0, 1336.0, float(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return obj, sk
def _build_book8_bulge(b8_parent: Any, col: Any, C: Any, m_cov: Any) -> tuple[Any, Any]:
    n_seg, n_ring, r_max, y_b = 48, 16, 0.056, 0.5 * float(C.BOOK_THICK) + 0.0003
    bm = bmesh.new(); ctr = bm.verts.new((0.0, y_b, 0.0))
    rings = [[bm.verts.new((r_max * ((ir / float(n_ring)) ** 1.15) * math.cos(2.0 * math.pi * s / n_seg), y_b, r_max * ((ir / float(n_ring)) ** 1.15) * math.sin(2.0 * math.pi * s / n_seg))) for s in range(n_seg)] for ir in range(1, n_ring + 1)]
    for s in range(n_seg): bm.faces.new((ctr, rings[0][s], rings[0][(s + 1) % n_seg])).smooth = True
    for ir in range(n_ring - 1):
        for s in range(n_seg): bm.faces.new((rings[ir][s], rings[ir + 1][s], rings[ir + 1][(s + 1) % n_seg], rings[ir][(s + 1) % n_seg])).smooth = True
    bulge_o = _bm_to_obj(bm, "P14_Book8_ExitBulge", col, [m_cov], parent=b8_parent); bulge_o.shape_key_add(name="Basis", from_mix=False); sk = bulge_o.shape_key_add(name="ExitBulge", from_mix=False)
    for i, v in enumerate(bulge_o.data.vertices): r = math.hypot(v.co.x, v.co.z); sk.data[i].co = Vector((v.co.x, v.co.y + 0.0115 * math.exp(-((r / 0.022) ** 2.1)) * (1.0 - SA.smoothstep(0.70, 1.0, min(1.0, r / r_max))), v.co.z))
    for fr in sorted({1, 1018, *range(1020, int(C.EV["bullet_stop"]) + 4, 3), int(C.EV["bullet_stop"]), int(C.TOTAL_FRAMES)}): sk.value = float(C.book8_bulge_at(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(bulge_o.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED"); return bulge_o, sk
def build_phone_books(scene: Any, col: Any, C: Any, env_root: Any) -> dict[str, Any]:
    tf, mats, z_fl, hz, thk, zc = int(C.TOTAL_FRAMES), _build_materials(env_root), float(C.Z_BENCH_TOP) + 0.015, float(C.BOOK_HALF_Z), float(C.BOOK_THICK), float(C.Z_STACK_CENTER)
    tpl, y2_b, y2_f, y_piv2 = _build_phone_book_template(col, C, mats), 1.202, 1.202 - int(C.N_BOOKS_HOOK) * thk, 1.330
    two_root = _mk_empty("P14_TwoBooks_Root", col, loc=(0.0, y_piv2, zc))
    two_books = [_clone_book(tpl, f"P14_TwoBook_{i + 1}", col, two_root, (0.0, (y2_f + (i + 0.5) * thk) - y_piv2, 0.0)) for i in range(int(C.N_BOOKS_HOOK))]
    two_tape, f_t2 = _build_chest_tape_wrap(col, two_root, C, y2_f, y2_b, y_piv2, mats["tape"]), int(C.EV["two_books_hit"])
    two_tears = [_build_rip_petal("P14_Two_EntryRip", two_books[0], col, -0.5 * thk - 0.0009, -1.0, f_t2 - 3, f_t2, 0, 0, mats["cover_y"], mats["scrap_c"], mats["char"]), _build_rip_petal("P14_Two_ExitRip", two_books[1], col, 0.5 * thk + 0.0009, 1.0, f_t2 - 2, f_t2 + 1, 0, 0, mats["cover_y"], mats["scrap_c"], mats["char"])]
    for fr, dx, dy, dz, rx, ry, rz in ((1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (166, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (f_t2, -0.014, 0.079, -0.015, -8.8, -2.3, -3.9), (182, -0.014, 0.078, -0.016, -9.0, -2.5, -4.2), (190, -0.008, 0.062, -0.015, -5.6, -1.5, -2.6), (tf, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)):
        two_root.location, two_root.rotation_euler = (dx, y_piv2 + dy, zc + dz), Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ"); two_root.keyframe_insert("location", frame=fr); two_root.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(two_root, "BEZIER", handle_type="AUTO_CLAMPED"); _vis_tree(two_root, [C.BEATS["1B_CHEST_TWO_BOOKS"]], tf)
    two_confetti = _build_shred_burst("P14_TwoConfetti", 56, two_root, col, (0.0, y2_f - y_piv2 - 0.006, 0.0), (0.0, y2_b - y_piv2 + 0.006, 0.0), f_t2, C.BEATS["1B_CHEST_TWO_BOOKS"][1], mats["scrap_y"], mats["scrap_c"], tf, z_fl - zc, mode="front_fan", t_lead=0.075, reach=0.38)
    six_root, cam316_p = _mk_empty("P14_SixBooks_Root", col), C.camera_pose_tuple(316)
    six_books = [_clone_book(tpl, f"P14_SixBook_{i + 1}", col, six_root, (0.0, C.Y_SIX_FRONT + (i + 0.5) * thk, zc)) for i in range(int(C.N_BOOKS_SIX))]
    six_cradle = _build_bench_cradle("P14_SixBooks_BenchCradle", col, six_root, C, 0.840, 1.160, mats["timber"], mats["steel"], mats["steel_dk"])
    six_clamps = _build_clamp_bars("P14_SixBooks_Clamps", col, six_root, C, C.Y_SIX_FRONT, C.Y_STACK_BACK, zc, mats["steel"], mats["steel_dk"])
    f_6e, f_6x, f_rw0 = int(C.EV["six_books_entry"]), int(C.EV["six_books_exit"]), int(C.EV["rewind_start"])
    six_tears = [_build_rip_petal("P14_Six_EntryRip", six_books[0], col, -0.5 * thk - 0.0009, -1.0, f_6e - 2, f_6e + 3, 370, 384, mats["cover_y"], mats["scrap_c"], mats["char"]), _build_rip_petal("P14_Six_ExitRip", six_books[-1], col, 0.5 * thk + 0.0009, 1.0, 308, f_6x, f_rw0, 366, mats["cover_y"], mats["scrap_c"], mats["char"])]
    _vis_tree(six_root, [(C.BEATS["1C_SIX_BOOKS_RIP"][0], C.BEATS["2_REWIND_TRACK"][1])], tf)
    six_confetti = [*_build_shred_burst("P14_SixConfettiFront", 24, six_root, col, (0.0, C.Y_SIX_FRONT - 0.005, zc + 0.014), (0.0, C.Y_SIX_FRONT + 0.04, zc + 0.02), f_6e, C.BEATS["1C_SIX_BOOKS_RIP"][1], mats["scrap_y"], mats["scrap_c"], tf, z_fl, mode="front", t_lead=0.045, reach=0.28, rewind_pair=(f_rw0, 388), max_x=0.33, cam_pose=cam316_p), *_build_shred_burst("P14_SixConfettiRear", 56, six_root, col, (0.0, C.Y_STACK_BACK + 0.004, zc), (0.0, C.Y_STACK_BACK + 0.004, zc), 311, C.BEATS["1C_SIX_BOOKS_RIP"][1], mats["scrap_y"], mats["scrap_c"], tf, z_fl, mode="rear_blast", t_lead=0.012, reach=0.34, rewind_pair=(f_rw0, 388), max_x=0.33, cam_pose=cam316_p)]
    stack_root, y_mid8, y_mid_b3 = _mk_empty("P14_Stack8_Root", col), 0.5 * (C.Y_STACK_FRONT + C.Y_STACK_BACK), 0.972 - 0.5 * float(C.N_BOOKS) * thk
    motion_root = _mk_empty("P14_Stack8_MotionRoot", col, loc=(0.0, y_mid8, zc), parent=stack_root)
    f_st0, f_st1, f_lock, f_b4b0, f_b51, f_walk = C.BEATS["3_EIGHT_BOOK_STACK"][0], C.BEATS["3_EIGHT_BOOK_STACK"][1], C.EV["stack_lock"], C.BEATS["4B_XRAY_PAPER_PLUG"][0], C.BEATS["5_BOOK8_DEAD_STOP"][1], C.EV["walk_attempt"]
    kfs_slam, stack_books, stack_labels = sorted({1, f_st0, *range(C.EV["stack_start"], f_lock + 4, 2), f_lock + 4, f_st1, f_st1 + 1, tf}), [], []
    for i in range(int(C.N_BOOKS)):
        bk = _clone_book(tpl, f"P14_StackBook_{i + 1}", col, motion_root, (0.0, C.book_stack_y(i) - y_mid8, 0.0))
        bm_tb = bmesh.new(); _add_box(bm_tb, (0.032, 0.030, 0.0005), (0.068, 0.0, hz + 0.0003), 0.0001, 1, 0); _bm_to_obj(bm_tb, f"P14_TopTab_{i + 1}", col, [mats["ink_w"]], parent=bk)
        fd = bpy.data.curves.new(f"P14_Label_{i + 1}", type="FONT"); fd.body, fd.size, fd.extrude, fd.align_x, fd.align_y = f"#{i + 1}", 0.016, 0.00035, "CENTER", "CENTER"; fd.materials.append(mats["cover_b"])
        lb = bpy.data.objects.new(f"P14_TopMark_{i + 1}", fd); lb.location = (0.068, 0.0, hz + 0.0007); col.objects.link(lb); lb.parent = bk
        SA.animate_world_handoff(bk, lambda fr, idx=i: (0.0, (C.book_stack_y(idx) - y_mid8) - (0.008 * (1.0 - C.stack_book_progress(idx, fr)) if fr <= f_st1 else 0.0) * float(C.N_BOOKS - 1 - idx), 0.0), kfs_slam, interp="BEZIER", total_frames=tf)
        stack_books.append(bk); stack_labels.append(lb)
    _vis_tree(tpl, [], tf)
    b1_bore = _build_rip_petal("P14_Book1_CharEntry", stack_books[0], col, -0.5 * thk - 0.0009, -1.0, C.EV["stack_entry"], C.EV["stack_entry"] + 4, 0, 0, mats["cover_y"], mats["scrap_c"], mats["char"])
    bulge_o, bulge_sk = _build_book8_bulge(stack_books[-1], col, C, mats["cover_y"])
    eight_cradle = _build_bench_cradle("P14_Stack8_BenchCradle", col, stack_root, C, 0.545, 1.000, mats["walnut"], mats["steel"], mats["shop_steel"], straps=True)
    eight_clamps = _build_sculpted_c_clamps("P14_Stack8_Clamps", col, motion_root, C, C.Y_STACK_FRONT - y_mid8, C.Y_STACK_BACK - y_mid8, mats["steel"], mats["steel_dk"])
    for fr, sc_y in ((f_st0, 1.05), (f_lock - 20, 1.03), (f_lock, 1.0), (tf, 1.0)): eight_clamps.scale = (1.0, sc_y, 1.0); eight_clamps.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(eight_clamps, "BEZIER", handle_type="AUTO_CLAMPED")
    eight_harness, harness_sk = _build_nylon_harness(col, motion_root, C, y_mid8, mats["harness"], mats["buckle"])
    kfs_walk = sorted({1, f_st0, f_st1, f_st1 + 1, f_walk - 1, *range(f_walk, tf + 1, 3), tf})
    def _walk_traj(fr: float) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        if fr <= f_st1: return ((0.0, y_mid_b3, zc), (0.0, 0.0, 0.0))
        dz, dx = C.hero_heavy_walk_offset(fr); slump, u = SA.smoothstep(float(f_walk), float(C.EV["knees_buckle"]) + 20.0, fr), SA.clamp((fr - float(f_walk)) / 140.0, 0.0, 1.0)
        return ((dx, y_mid8, zc + dz), (math.radians(-2.5 * slump), math.radians(3.2 * math.sin(u * math.pi * 2.0) * slump), math.radians(-2.2 * math.sin(u * math.pi * 1.5) * slump)))
    SA.animate_world_handoff(motion_root, _walk_traj, kfs_walk, interp="BEZIER", total_frames=tf); SA.set_fcurve_interp(motion_root, "CONSTANT", frames=(f_st1,))
    _vis_tree(stack_root, [(f_st0, f_b4b0 - 1), (f_b51 + 1, tf)], tf, exclude={eight_cradle, eight_clamps, eight_harness, b1_bore, bulge_o})
    for obj, win in ((eight_cradle, [(f_st0, f_b4b0 - 1)]), (eight_clamps, [(f_st0, f_b4b0 - 1)]), (eight_harness, [(f_b51 + 1, tf)]), (b1_bore, [(f_b51 + 1, tf)]), (bulge_o, [(f_b51 + 1, tf)])): SA.keyframe_visibility(obj, win, total_frames=tf)
    return {"two_books_root": two_root, "two_books": two_books, "two_tape": two_tape, "two_tears": two_tears, "two_confetti": two_confetti, "six_books_root": six_root, "six_books": six_books, "six_clamp_frame": [six_cradle, six_clamps], "six_tears": six_tears, "six_confetti": six_confetti, "stack_root": stack_root, "stack_motion_root": motion_root, "stack_books": stack_books, "stack_labels": stack_labels, "stack_bench_cradle": eight_cradle, "stack_clamps": eight_clamps, "stack_harness": eight_harness, "stack_harness_sk": harness_sk, "book1_entry_bore": b1_bore, "book8_cutaway": None, "book8_bulge_obj": bulge_o, "book8_bulge_sk": bulge_sk, "materials": mats}
