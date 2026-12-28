"""p14_v3_qa_details.py — S3-14 V3 QA Details: Collar-Clear 3D Harness + Silver Duct Tape, Recessed Torn-Paper Crater & Beat-2 Wall Bounce (<= 290L)."""
from __future__ import annotations

import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import studio_animation as SA  # noqa: E402


def _h01(a: int, b: int) -> float:
    x = ((a * 2654435761) ^ (b * 2246822519)) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFF) / 65535.0


def _bm_obj(bm: Any, name: str, col: Any, mats: list[Any], parent: Any = None, loc: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Any:
    me = bpy.data.meshes.new(f"Mesh_{name}")
    for m in mats: me.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob.location = Vector(loc); col.objects.link(ob); ob.parent = parent
    return ob


_STRAP_STATIONS: dict[str, list[Any]] = {}
_TORSO_BANDS: dict[str, list[tuple[float, float, float, list[tuple[list[int], list[int], list[int], list[int]]]]]] = {}


def _add_tape_band(bm: Any, pts: list[tuple[float, float]], zc: float, width: float, thk: float, mi: int, ripple: float, tilt_rad: float = 0.0) -> list[tuple[list[Any], list[Any], list[Any], list[Any]]]:
    n, hw, co = len(pts), 0.5 * width, []
    st_v: list[tuple[list[Any], list[Any], list[Any], list[Any]]] = [([], [], [], []) for _ in range(n)]
    for i, (a, b) in enumerate(pts):
        p0, p1 = pts[(i - 1) % n], pts[(i + 1) % n]
        da, db = p1[0] - p0[0], p1[1] - p0[1]; ln = max(1e-6, math.hypot(da, db)); oa, ob = db / ln, -da / ln
        rp = ripple * (0.65 * math.sin(i * 1.7 + zc * 29.0) + 0.35 * math.cos(i * 3.1 - zc * 17.0))
        zt = zc + tilt_rad * b; z0, z1 = zt - hw + 0.25 * rp, zt + hw + 0.25 * rp
        co.extend([(a + oa * rp, b + ob * rp, z0), (a + oa * rp, b + ob * rp, z1), (a + oa * (thk + rp), b + ob * (thk + rp), z0), (a + oa * (thk + rp), b + ob * (thk + rp), z1)])
    def _mk(idx: int) -> Any:
        v = bm.verts.new(co[idx]); st_v[idx // 4][idx % 4].append(v); return v
    for grp, sm, qi in (("out", True, (2, 3)), ("inn", True, (0, 1)), ("e1", False, (1, 3)), ("e0", False, (2, 0))):
        ring = [(_mk(4 * i + qi[0]), _mk(4 * i + qi[1])) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            q = (ring[i][0], ring[j][0], ring[j][1], ring[i][1]) if grp == "out" else ((ring[j][0], ring[i][0], ring[i][1], ring[j][1]) if grp == "inn" else (ring[i][0], ring[i][1], ring[j][1], ring[j][0]))
            f = bm.faces.new(q); f.material_index, f.smooth = mi, sm
    return st_v


def build_curved_harness_and_tape(col: Any, parent: Any, C: Any, y_mid8: float, m_tape: Any, m_nyl: Any) -> tuple[Any, Any]:
    """Beat 6A/6B: Crinkled silver woven-scrim duct-tape book wraps + 2 continuous closed horizontal torso-wrap bands (0 V-horns!)."""
    _ = m_nyl
    bm, hx, tf = bmesh.new(), float(C.BOOK_HALF_X), int(C.TOTAL_FRAMES)
    yf, yb = float(C.Y_STACK_FRONT) - y_mid8, float(C.Y_STACK_BACK) - y_mid8

    def _rect_loop(pad: float) -> list[tuple[float, float]]:
        rx, y0, y1, cr = hx + pad, yf - pad, yb + pad, 0.0045
        return [
            (-rx + cr, y0), (-0.5 * rx, y0 - 0.0004), (0.0, y0 - 0.0006), (0.5 * rx, y0 - 0.0004), (rx - cr, y0),
            (rx, y0 + cr), (rx + 0.0004, y0 + 0.25 * (y1 - y0)), (rx + 0.0005, 0.5 * (y0 + y1)), (rx + 0.0004, y0 + 0.75 * (y1 - y0)), (rx, y1 - cr),
            (rx - cr, y1), (0.5 * rx, y1 + 0.0004), (0.0, y1 + 0.0006), (-0.5 * rx, y1 + 0.0004), (-rx + cr, y1),
            (-rx, y1 - cr), (-rx - 0.0004, y0 + 0.75 * (y1 - y0)), (-rx - 0.0005, 0.5 * (y0 + y1)), (-rx - 0.0004, y0 + 0.25 * (y1 - y0)), (-rx, y0 + cr),
        ]

    # Two continuous wrapped silver woven-scrim duct-tape bands binding the 8 books tightly together
    for dz, w_base, tilt in ((0.114, 0.036, 0.006), (-0.088, 0.038, -0.005)):
        _add_tape_band(bm, _rect_loop(0.0010), dz, w_base, 0.0012, 0, 0.00052, tilt_rad=tilt)
        _add_tape_band(bm, _rect_loop(0.0023), dz + (0.003 if dz > 0 else -0.003), w_base * 0.86, 0.0010, 0, 0.00066, tilt_rad=-tilt * 0.8)

    # Two continuous closed horizontal torso-wrap silver duct-tape bands (mid-chest dz=+0.042 & lower-rib dz=-0.088, cleanly below armpits!)
    # Stations 0..2 anchor behind Book #8; stations 3..19 wrap continuously around torso (conformed >=9mm outside V5 shirt SDF!)
    torso_pts = [
        (-0.104, yb + 0.001), (0.0, yb + 0.001), (0.104, yb + 0.001),
        (0.140, 1.240 - y_mid8), (0.178, 1.275 - y_mid8), (0.198, 1.320 - y_mid8), (0.204, 1.370 - y_mid8),
        (0.196, 1.425 - y_mid8), (0.172, 1.475 - y_mid8), (0.125, 1.515 - y_mid8), (0.064, 1.535 - y_mid8),
        (0.0, 1.542 - y_mid8),
        (-0.064, 1.535 - y_mid8), (-0.125, 1.515 - y_mid8), (-0.172, 1.475 - y_mid8), (-0.196, 1.425 - y_mid8),
        (-0.204, 1.370 - y_mid8), (-0.198, 1.320 - y_mid8), (-0.178, 1.275 - y_mid8), (-0.140, 1.240 - y_mid8),
    ]
    raw_bands: list[tuple[float, float, float, list[tuple[list[Any], list[Any], list[Any], list[Any]]]]] = []
    for dz_t, w_t, thk_t in ((0.006, 0.030, 0.0020), (-0.084, 0.030, 0.0020)):
        st_v = _add_tape_band(bm, torso_pts, dz_t, w_t, thk_t, 0, 0.00028, tilt_rad=0.0)
        raw_bands.append((dz_t, w_t, thk_t, st_v))

    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    band_idx = [(dz_t, w_t, thk_t, [([v.index for v in g[0]], [v.index for v in g[1]], [v.index for v in g[2]], [v.index for v in g[3]]) for g in st_v]) for dz_t, w_t, thk_t, st_v in raw_bands]
    obj = _bm_obj(bm, "P14_Stack8_ChestHarness", col, [m_tape], parent=parent)
    _TORSO_BANDS[obj.name] = band_idx
    obj.shape_key_add(name="Basis", from_mix=False); sk = obj.shape_key_add(name="Hunch6B", from_mix=False)
    for fr in sorted({1, 1272, 1280, 1344, tf}):
        sk.value = SA.smoothstep(1280.0, 1336.0, float(fr)); sk.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(obj.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    return obj, sk


def _make_crater_soot_mat(ref_obj: Any) -> Any:
    if (old := bpy.data.materials.get("Mat_P14_CraterSootHalo")) is not None: return old
    mat = bpy.data.materials.new("Mat_P14_CraterSootHalo"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); n = nt.nodes.new
    out, tc, sp, sqx, sqz, ad, sr, mr, ns, mul, bsdf, tr, mx, lp, mxs = (n(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath", "ShaderNodeMixShader"))
    tc.object, sqx.operation, sqz.operation, ad.operation, sr.operation, mul.operation, mul.use_clamp = ref_obj, "MULTIPLY", "MULTIPLY", "ADD", "SQRT", "MULTIPLY", True
    mr.interpolation_type, mr.clamp = "SMOOTHSTEP", True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0085, 0.0215, 0.72, 0.0
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 140.0, 6.0, 0.65
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Roughness"].default_value = (0.015, 0.012, 0.010, 1.0), 0.96
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.08
    for a, b in ((tc.outputs["Object"], sp.inputs["Vector"]), (tc.outputs["Object"], ns.inputs["Vector"]), (sp.outputs["X"], sqx.inputs[0]), (sp.outputs["X"], sqx.inputs[1]), (sp.outputs["Z"], sqz.inputs[0]), (sp.outputs["Z"], sqz.inputs[1]), (sqx.outputs["Value"], ad.inputs[0]), (sqz.outputs["Value"], ad.inputs[1]), (ad.outputs["Value"], sr.inputs[0]), (sr.outputs["Value"], mr.inputs["Value"]), (mr.outputs["Result"], mul.inputs[0]), (ns.outputs["Fac"], mul.inputs[1]), (mul.outputs["Value"], mx.inputs["Fac"]), (tr.outputs["BSDF"], mx.inputs[1]), (bsdf.outputs["BSDF"], mx.inputs[2]), (lp.outputs["Is Shadow Ray"], mxs.inputs["Fac"]), (mx.outputs["Shader"], mxs.inputs[1]), (tr.outputs["BSDF"], mxs.inputs[2]), (mxs.outputs["Shader"], out.inputs["Surface"])):
        nt.links.new(a, b)
    return mat


def _build_pierced_cover_mesh(book1: Any, col: Any, C: Any, mats: dict[str, Any], mesh_name: str = "P14_StackBook_1_PiercedBody") -> Any:
    """True perforated Book #1 front cover + 17mm open recessed paper bore (real Cycles shadows inside bullet crater!)."""
    hx, hz, thk = float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.BOOK_THICK)
    w, h, cov_t, y_fr, n_seg, h_sq, pg_d = 2.0 * hx, 2.0 * hz, 0.0022, -0.5 * thk, 32, 0.024, 0.0162
    bm = bmesh.new()
    def _bx(sz: tuple[float, float, float], ctr: tuple[float, float, float], mi: int, bv: float = 0.0004) -> None:
        prev = set(bm.faces); ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*sz, 1.0)))
        if bv > 0.0: bmesh.ops.bevel(bm, geom=list({e for v in ret["verts"] for e in v.link_edges}), offset=bv, segments=2, affect="EDGES", clamp_overlap=True)
        for f in (x for x in list(bm.faces) if x not in prev): f.material_index, f.smooth = mi, False
    for sz, ctr, mi, bv in (
        ((w, cov_t, h), (0.0, 0.5 * thk - 0.5 * cov_t, 0.0), 0, 0.0006), ((0.0046, thk - 0.0004, h), (-hx + 0.0018, 0.0, 0.0), 1, 0.0010),
        ((0.0048, thk - 0.0003, 0.022), (-hx + 0.0018, 0.0, hz - 0.022), 0, 0.0004), ((0.0048, thk - 0.0003, 0.016), (-hx + 0.0018, 0.0, -hz + 0.018), 0, 0.0004),
        ((w - 0.0042, thk - 2.0 * cov_t - 0.016, h - 0.0052), (0.0015, 0.008, 0.0), 2, 0.0003),
        ((w, cov_t, hz - h_sq), (0.0, y_fr + 0.5 * cov_t, 0.5 * (hz + h_sq)), 0, 0.0002), ((w, cov_t, hz - h_sq), (0.0, y_fr + 0.5 * cov_t, -0.5 * (hz + h_sq)), 0, 0.0002),
        ((hx - h_sq, cov_t, 2.0 * h_sq), (-0.5 * (hx + h_sq), y_fr + 0.5 * cov_t, 0.0), 0, 0.0002), ((hx - h_sq, cov_t, 2.0 * h_sq), (0.5 * (hx + h_sq), y_fr + 0.5 * cov_t, 0.0), 0, 0.0002),
        ((w - 0.0042, pg_d, hz - h_sq - 0.0026), (0.0015, y_fr + cov_t + 0.5 * pg_d, 0.5 * (hz - 0.0026 + h_sq)), 2, 0.0), ((w - 0.0042, pg_d, hz - h_sq - 0.0026), (0.0015, y_fr + cov_t + 0.5 * pg_d, -0.5 * (hz - 0.0026 + h_sq)), 2, 0.0),
        ((hx - h_sq - 0.0021, pg_d, 2.0 * h_sq), (-0.5 * (hx - 0.0021 + h_sq) + 0.0015, y_fr + cov_t + 0.5 * pg_d, 0.0), 2, 0.0), ((hx - h_sq - 0.0021, pg_d, 2.0 * h_sq), (0.5 * (hx - 0.0021 + h_sq) + 0.0015, y_fr + cov_t + 0.5 * pg_d, 0.0), 2, 0.0),
        ((w - 0.012, 0.0007, 0.058), (0.002, y_fr - 0.00035, hz - 0.073), 1, 0.0001), ((w - 0.012, 0.0007, 0.020), (0.002, y_fr - 0.00035, -hz + 0.036), 1, 0.0001),
        ((w - 0.022, 0.0006, 0.040), (0.002, 0.5 * thk + 0.0003, hz - 0.073), 1, 0.0001), ((w - 0.022, 0.0006, 0.016), (0.002, 0.5 * thk + 0.0003, -hz + 0.036), 1, 0.0001),
        ((w - 0.024, 0.0004, 0.0024), (0.002, y_fr - 0.00022, hz - 0.106), 1, 0.0001), ((w - 0.024, 0.0004, 0.0024), (0.002, y_fr - 0.00022, hz - 0.128), 1, 0.0001),
        ((w - 0.024, 0.0004, 0.0024), (0.002, y_fr - 0.00022, -0.042), 1, 0.0001), ((w - 0.024, 0.0004, 0.0024), (0.002, y_fr - 0.00022, -0.068), 1, 0.0001),
    ): _bx(sz, ctr, mi, bv)
    sq_ring, in_ring = [], []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / float(n_seg); ca, sa = math.cos(a), math.sin(a); sc = h_sq / max(abs(ca), abs(sa))
        sq_ring.append(bm.verts.new((ca * sc, y_fr, sa * sc)))
        r_irr = 0.0102 * (0.86 + 0.28 * _h01(k * 7 + 3, 19) + 0.10 * math.sin(3.0 * a + 0.8))
        in_ring.append(bm.verts.new((ca * r_irr, y_fr + 0.0006, sa * r_irr)))
    for k in range(n_seg):
        f = bm.faces.new((sq_ring[k], sq_ring[(k + 1) % n_seg], in_ring[(k + 1) % n_seg], in_ring[k])); f.material_index, f.smooth = 0, False
    prev_r = in_ring
    for si, (dy, rad_b, mi) in enumerate(((0.0024, 0.0096, 2), (0.0052, 0.0088, 2), (0.0084, 0.0078, 2), (0.0118, 0.0066, 3), (0.0150, 0.0052, 3), (0.0172, 0.0040, 3))):
        cur_r = [bm.verts.new((rad_b * (0.84 + 0.30 * _h01(k * 13 + si * 29, 31)) * math.cos(2.0 * math.pi * k / n_seg), y_fr + dy, rad_b * (0.84 + 0.30 * _h01(k * 13 + si * 29, 31)) * math.sin(2.0 * math.pi * k / n_seg))) for k in range(n_seg)]
        for k in range(n_seg):
            f = bm.faces.new((prev_r[k], prev_r[(k + 1) % n_seg], cur_r[(k + 1) % n_seg], cur_r[k])); f.material_index, f.smooth = mi, False
        prev_r = cur_r
    c_end = bm.verts.new((0.0, y_fr + 0.0182, 0.0))
    for k in range(n_seg):
        f = bm.faces.new((prev_r[k], prev_r[(k + 1) % n_seg], c_end)); f.material_index, f.smooth = 3, False
    return _bm_obj(bm, mesh_name, col, [mats["cover_y"], mats["cover_b"], mats["pages"], mats["char"]], parent=book1)


def build_ragged_paper_crater(name: str, parent: Any, col: Any, y_loc: float, sign: float, f_start: int, f_peak: int, f_r0: int, f_r1: int, m_cov: Any, m_crm: Any, m_char: Any, deep_recess: bool = False, exit_bulge: bool = False) -> Any:
    """Organic multi-layer ragged torn-paper crater (+ optional blown-out Book #6 rear frayed exit bulge)."""
    bm = bmesh.new()
    specs = (
        ((0, 10, 0.011, 0.058, 0.068, 0.0004), (1, 12, 0.009, 0.048, 0.060, 0.0065), (1, 10, 0.007, 0.036, 0.050, 0.0125))
        if exit_bulge else
        ((0, 7, 0.0094, 0.0195 if sign < 0 else 0.0280, 0.0052 if sign < 0 else 0.0170, 0.0002), (1, 9, 0.0084, 0.0160 if sign < 0 else 0.0220, 0.0038 if sign < 0 else 0.0125, -sign * 0.0022), (1, 8, 0.0072, 0.0128 if sign < 0 else 0.0165, 0.0024 if sign < 0 else 0.0085, -sign * 0.0050))
    )
    for mi, n_fl, r0, r_out_b, lift_b, y_off in specs:
        ang = 0.35 * n_fl
        for k in range(n_fl):
            span = (2.0 * math.pi / float(n_fl)) * (0.62 + 0.60 * _h01(k * 17 + n_fl * 5, 11))
            gap = (2.0 * math.pi / float(n_fl)) * (0.08 + 0.16 * _h01(k * 23 + n_fl, 13))
            a0, a1 = ang, ang + span; ang = a1 + gap
            r_tip = r_out_b * (0.72 + 0.56 * _h01(k * 19 + n_fl * 7, 17)); dy_t = sign * lift_b * (0.55 + 0.85 * _h01(k * 29 + n_fl * 3, 23))
            rows = []
            for iu in range(4):
                u = iu / 3.0; curl = (u * u) * dy_t * (1.0 - 0.25 * u); rad_u = r0 + (r_tip - r0) * (u ** 0.85); row = []
                for iw in range(3):
                    w = iw / 2.0; tap = 1.0 - 0.34 * u * (0.5 + 0.5 * _h01(k * 31 + iw, 7))
                    a_w = 0.5 * (a0 + a1) + (w - 0.5) * (a1 - a0) * tap; r_v = rad_u * (1.0 + (0.18 * (_h01(k * 41 + iu * 7 + iw, 37) - 0.45) if iu >= 2 else 0.0))
                    row.append(bm.verts.new((r_v * math.cos(a_w), y_off + curl + 0.0008 * (_h01(k * 13 + iu + iw, 43) - 0.5), r_v * math.sin(a_w))))
                rows.append(row)
            for iu in range(3):
                for iw in range(2):
                    q = (rows[iu][iw], rows[iu][iw + 1], rows[iu + 1][iw + 1], rows[iu + 1][iw])
                    f = bm.faces.new(q if sign > 0 else list(reversed(q))); f.material_index, f.smooth = mi, False
    if exit_bulge:
        n_s, r_b = 32, 0.062
        rings = [[bm.verts.new((r_b * (ir / 6.0) * math.cos(2.0 * math.pi * k / n_s), 0.046 * math.exp(-((ir / 3.4) ** 2)) * (1.0 - (ir / 6.0) ** 3), r_b * (ir / 6.0) * math.sin(2.0 * math.pi * k / n_s))) for k in range(n_s)] for ir in range(2, 7)]
        for ir in range(len(rings) - 1):
            for k in range(n_s): f = bm.faces.new((rings[ir][k], rings[ir + 1][k], rings[ir + 1][(k + 1) % n_s], rings[ir][(k + 1) % n_s])); f.material_index, f.smooth = 0, True
    if not deep_recess:
        n_s = 24
        r_in = [bm.verts.new((0.0086 * (0.88 + 0.22 * _h01(k, 59)) * math.cos(2.0 * math.pi * k / n_s), 0.0, 0.0086 * (0.88 + 0.22 * _h01(k, 59)) * math.sin(2.0 * math.pi * k / n_s))) for k in range(n_s)]
        c_b = bm.verts.new((0.0, -sign * 0.0012, 0.0))
        for k in range(n_s): f = bm.faces.new((r_in[k], r_in[(k + 1) % n_s], c_b)); f.material_index, f.smooth = 2, False
    o = _bm_obj(bm, name, col, [m_cov, m_crm, m_char], parent=parent, loc=(0.0, y_loc, 0.0))
    if deep_recess:
        bms, ns_r = bmesh.new(), 32
        r_a = [bms.verts.new((0.0096 * math.cos(2.0 * math.pi * k / ns_r), sign * 0.0006, 0.0096 * math.sin(2.0 * math.pi * k / ns_r))) for k in range(ns_r)]
        r_b = [bms.verts.new((0.0235 * math.cos(2.0 * math.pi * k / ns_r), sign * 0.0006, 0.0235 * math.sin(2.0 * math.pi * k / ns_r))) for k in range(ns_r)]
        for k in range(ns_r): f = bms.faces.new((r_a[k], r_a[(k + 1) % ns_r], r_b[(k + 1) % ns_r], r_b[k])); f.material_index, f.smooth = 0, True
        sh = _bm_obj(bms, f"{name}_SootHalo", col, [_make_crater_soot_mat(o)], parent=o); sh.visible_shadow = False
    for fr, sc in ([(1, 0.001), (max(1, f_start - 1), 0.001), (f_peak, 1.0)] + ([(f_r0, 1.0), (f_r1, 0.001)] if f_r0 > f_peak else [])):
        o.scale = (sc, sc, sc); o.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(o, "BEZIER", handle_type="AUTO_CLAMPED")
    return o


def attach_pierced_body_window(book_obj: Any, col: Any, C: Any, mats: dict[str, Any], tf: int, intact_wins: list[tuple[int, int]], pierced_wins: list[tuple[int, int]], mesh_name: str) -> Any:
    """Swap intact front Book_Body for 17mm open recessed dark charred bullet entry bore across pierced_wins."""
    intact_body = next((ch for ch in book_obj.children if "Book_Body" in ch.name), None)
    pierced = _build_pierced_cover_mesh(book_obj, col, C, mats, mesh_name=mesh_name)
    if intact_body is not None:
        intact_body.animation_data_clear()
        SA.keyframe_visibility(intact_body, intact_wins, total_frames=tf)
    SA.keyframe_visibility(pierced, pierced_wins, total_frames=tf)
    return pierced


def attach_pierced_book1_and_crater(book1: Any, col: Any, C: Any, mats: dict[str, Any], tf: int) -> tuple[Any, Any]:
    """Swap intact Book #1 body for true 17mm-deep perforated cover + ragged multi-layer torn-paper crater in Beats 6A/6B."""
    f_st0, f_b4b0, f_b51 = int(C.BEATS["3_EIGHT_BOOK_STACK"][0]), int(C.BEATS["4B_XRAY_PAPER_PLUG"][0]), int(C.BEATS["5_BOOK8_DEAD_STOP"][1])
    pierced = attach_pierced_body_window(book1, col, C, mats, tf, [(f_st0, f_b4b0 - 1)], [(f_b51 + 1, tf)], "P14_StackBook_1_PiercedBody")
    crater = build_ragged_paper_crater("P14_Book1_CharEntry", book1, col, -0.5 * float(C.BOOK_THICK) - 0.0004, -1.0, int(C.EV["stack_entry"]), int(C.EV["stack_entry"]) + 4, 0, 0, mats["cover_y"], mats["scrap_c"], mats["char"], deep_recess=True)
    for o in (crater, *crater.children): SA.keyframe_visibility(o, [(f_b51 + 1, tf)], total_frames=tf)
    return pierced, crater


def polish_two_books_entry_hole(scene: Any, C: Any, books_info: dict[str, Any], arch_mod: Any) -> int:
    """f0172 ONLY: shift P14_TwoBook_1 entry hole -7.5mm off METRO DIRECTORY bar, brighten torn petals & clear blocking confetti."""
    from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
    b2_0 = (books_info.get("two_books") or [None])[0]
    if not (scene.camera and b2_0 is not None): return 0
    dz_h, hx, hz, thk = -0.0075, float(C.BOOK_HALF_X), float(C.BOOK_HALF_Z), float(C.BOOK_THICK)
    if (cp := bpy.data.objects.get("P14_TwoBook_1_V4CoverPierced")) is not None and cp.data:
        cp.data = cp.data.copy(); x0, x1, z0, z1 = -hx + 0.0046, hx - 0.0012, -hz + 0.0012, hz - 0.0012
        for v in cp.data.vertices:
            if math.hypot(v.co.x, v.co.z) < 0.015: v.co.z += dz_h
        if cp.data.uv_layers.active:
            uvd = cp.data.uv_layers.active.data
            for poly in cp.data.polygons:
                for li in poly.loop_indices:
                    co = cp.data.vertices[cp.data.loops[li].vertex_index].co
                    uvd[li].uv = ((co.x - x0) / max(1e-6, x1 - x0), (co.z - z0) / max(1e-6, z1 - z0))
        cp.data.update()
    if (pb := bpy.data.objects.get("P14_TwoBook_1_PiercedBody")) is not None and pb.data:
        for v in pb.data.vertices:
            if math.hypot(v.co.x, v.co.z) < 0.014 and v.co.y < -0.5 * thk + 0.020: v.co.z += dz_h
        pb.data.update()
    if (er := bpy.data.objects.get("P14_Two_EntryRip")) is not None:
        er.location.z = dz_h
        m_br = bpy.data.materials.get("Mat_P14_TwoEntryBrightRim") or arch_mod._new_pbr("Mat_P14_TwoEntryBrightRim", (0.95, 0.92, 0.82, 1.0), rough=0.86, diff_r=0.78)
        if er.data and len(er.data.materials) >= 2: er.data.materials[1] = m_br
        if getattr(er, "animation_data", None) and er.animation_data.action:
            for fc in SA.iter_action_fcurves(er.animation_data.action, getattr(er.animation_data, "action_slot", None)):
                if fc.data_path == "scale":
                    sc_m = (1.26, 1.65, 1.26)[int(fc.array_index)]
                    for kp in fc.keyframe_points:
                        if kp.co.y > 0.5: kp.co.y *= sc_m; kp.handle_left.y *= sc_m; kp.handle_right.y *= sc_m
                    fc.update()
        if (sho := bpy.data.objects.get("P14_Two_EntryRip_SootHalo")) and sho.data and sho.data.materials and sho.data.materials[0]:
            shm = sho.data.materials[0].copy(); shm.name = "Mat_P14_TwoEntrySootHalo"; sho.data.materials[0] = shm
            for nd in (shm.node_tree.nodes if shm.use_nodes else ()):
                if nd.type == "MAP_RANGE": nd.inputs["From Max"].default_value, nd.inputs["To Min"].default_value = 0.0155, 0.28
    scene.frame_set(int(C.EV["two_books_hit"])); bpy.context.view_layer.update()
    hc, culled = world_to_camera_view(scene, scene.camera, b2_0.matrix_world @ Vector((0.0, -0.5 * thk, dz_h))), 0
    for cf in (books_info.get("two_confetti") or ()):
        cc = world_to_camera_view(scene, scene.camera, cf.matrix_world.translation)
        if math.hypot(2.0 * (cc.x - hc.x), 2.0 * (cc.y - hc.y)) < 0.17 or (cc.x > hc.x - 0.04 and abs(cc.y - hc.y) < 0.14):
            cf.animation_data_clear(); cf.hide_render = cf.hide_viewport = True; culled += 1
    return culled


def add_beat2_warm_wall_bounce(col: Any, C: Any) -> Any:
    """Warm golden workshop grazing bounce across -X wall during Beat 2 (f343..438) so f0420 wall is warm bokeh, not cold grey."""
    tf = int(C.TOTAL_FRAMES); b2_0, b2_1 = int(C.BEATS["2_REWIND_TRACK"][0]), int(C.BEATS["2_REWIND_TRACK"][1])
    ld = bpy.data.lights.new("L_P14_Beat2_WarmWallBounce", type="SPOT")
    ld.color, ld.energy, ld.shadow_soft_size, ld.spot_size, ld.spot_blend = (1.00, 0.66, 0.28), 115.0, 0.35, math.radians(82.0), 0.65
    if hasattr(ld, "specular_factor"): ld.specular_factor = 0.0
    lo = bpy.data.objects.new("L_P14_Beat2_WarmWallBounce", ld); lo.location = Vector((0.35, -0.45, 2.28))
    lo.rotation_euler = (Vector((-2.55, -0.82, 1.48)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = False
    if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
    col.objects.link(lo); SA.keyframe_visibility(lo, [(b2_0, b2_1)], total_frames=tf)
    return lo


def conform_harness_straps_to_shirt(scene: Any) -> dict[str, int]:
    """Deferred to p14_v4_choreo.conform_harness_multiframe after V5 loose shirt & Solidify are built."""
    _ = scene
    return {"snapped": 0}


def add_hair_warm_top_rim(col: Any, C: Any) -> list[Any]:
    """Beat-6B-ONLY (f>=1260, 0W earlier) tight 2700K golden L/R hair rims + gentle warm front-top espresso fill on LL_P14_HairOnly."""
    tf, f_on = int(C.TOTAL_FRAMES), 1260
    ll_hair = bpy.data.collections.get("LL_P14_HairOnly") or bpy.data.collections.new("LL_P14_HairOnly")
    for ob in bpy.data.objects:
        if ob.type == "CURVES" and "hair" in ob.name.lower() and not any(t in ob.name.lower() for t in ("brow", "lash", "stubble")) and ll_hair not in ob.users_collection: ll_hair.objects.link(ob)
    for stale in ("L_P14_HairTopRim", "L_P14_HairFrontSheen", "L_P14_HairRimL", "L_P14_HairRimR", "L_P14_HairFrontEspresso"):
        if (old := bpy.data.objects.get(stale)) is not None: bpy.data.objects.remove(old, do_unlink=True)
    created: list[Any] = []
    for nm, loc, tgt, en, sx, sy, rgb, sp_d, df, sf in (
        ("L_P14_HairRimL", (-0.72, 1.94, 2.16), (-0.04, 1.20, 1.59), 9.0, 0.20, 0.20, (1.00, 0.68, 0.34), 34.0, 0.88, 0.32),
        ("L_P14_HairRimR", (0.76, 1.78, 1.84), (0.09, 1.21, 1.55), 10.5, 0.20, 0.20, (1.00, 0.68, 0.34), 34.0, 0.88, 0.32),
        ("L_P14_HairFrontEspresso", (0.34, 0.36, 2.02), (0.015, 1.12, 1.59), 3.0, 0.42, 0.28, (1.00, 0.80, 0.58), 44.0, 1.00, 0.16),
    ):
        ld = bpy.data.lights.new(nm, type="AREA"); ld.shape, ld.size, ld.size_y, ld.color, ld.energy = "RECTANGLE", sx, sy, rgb, 0.0
        [setattr(ld, k, v) for k, v in (("spread", math.radians(sp_d)), ("diffuse_factor", df), ("specular_factor", sf)) if hasattr(ld, k)]
        for fr, val in ((1, 0.0), (f_on - 1, 0.0), (f_on, en), (tf, en)): ld.energy = float(val); ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
        lo = bpy.data.objects.new(nm, ld); lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        lo.visible_camera, lo.visible_glossy, lo.visible_diffuse = False, True, True
        if hasattr(lo, "visible_transmission"): lo.visible_transmission = False
        if hasattr(lo, "light_linking"): lo.light_linking.receiver_collection = ll_hair
        col.objects.link(lo); SA.keyframe_visibility(lo, [(f_on, tf)], total_frames=tf); created.append(lo)
    return created
