"""hero_v8_detail.py — 30-Station Catmull Headers, Finned Valve Covers, Spark-Plug Boots/Braided Leads & Pulleys (<= 295 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]


def _finish_bm(
    name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), crisp_deg: float | None = 30.0,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = loc, parent
    col.objects.link(obj)
    if crisp_deg is not None:
        es = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        es.use_edge_angle, es.split_angle = True, math.radians(crisp_deg)
    return obj


def _add_box(bm: Any, loc: tuple[float, float, float], dim: tuple[float, float, float], rot: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0) -> None:
    res = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=dim, verts=res["verts"])
    if any(abs(a) > 1e-6 for a in rot):
        m = Matrix.Rotation(rot[2], 3, "Z") @ Matrix.Rotation(rot[1], 3, "Y") @ Matrix.Rotation(rot[0], 3, "X")
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=m, verts=res["verts"])
    bmesh.ops.translate(bm, vec=loc, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index, f.smooth = mat_idx, False


def _add_cyl(
    bm: Any, loc: tuple[float, float, float], r1: float, r2: float, depth: float,
    segs: int = 28, axis: str = "Z", rot_extra: tuple[float, float, float] = (0.0, 0.0, 0.0), mat_idx: int = 0,
) -> None:
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    if axis == "X":
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=res["verts"])
    elif axis == "Y":
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "X"), verts=res["verts"])
    if any(abs(a) > 1e-6 for a in rot_extra):
        m = Matrix.Rotation(rot_extra[2], 3, "Z") @ Matrix.Rotation(rot_extra[1], 3, "Y") @ Matrix.Rotation(rot_extra[0], 3, "X")
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=m, verts=res["verts"])
    bmesh.ops.translate(bm, vec=loc, verts=res["verts"])
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
            f.smooth = (len(f.verts) == 4)


def _catmull_chain(ctrl: list[Vector], n_samples: int = 30) -> list[Vector]:
    """Evaluate smooth C1 Catmull-Rom spline with >= 28 stations (ZERO kinked exhaust elbows!)."""
    m = len(ctrl) - 1
    out: list[Vector] = []
    for k in range(n_samples + 1):
        u_glob = (k / float(n_samples)) * m
        seg = min(m - 1, int(u_glob))
        t = u_glob - seg
        p0, p1 = ctrl[max(0, seg - 1)], ctrl[seg]
        p2, p3 = ctrl[seg + 1], ctrl[min(m, seg + 2)]
        t2, t3 = t * t, t * t * t
        pt = 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
        out.append(pt)
    return out


def _add_flat_machined_pulley(bm: Any, center: tuple[float, float, float], r_out: float, depth: float, n_spokes: int) -> None:
    """Build authentic flat machined multi-rib serpentine pulley (hollow grooved outer rim, flat spokes, recessed hub)."""
    px, py, pz = center
    n_seg, hd = 40, 0.5 * depth
    r_in, r_gr, r_rib, r_fl = r_out * 0.78, r_out * 0.93, r_out * 1.00, r_out * 1.06
    prof = [
        (r_in, -hd), (r_fl, -hd), (r_fl, -hd * 0.80), (r_gr, -hd * 0.76),
        (r_rib, -hd * 0.56), (r_gr, -hd * 0.36), (r_rib, -hd * 0.16), (r_gr, 0.0),
        (r_rib, hd * 0.16), (r_gr, hd * 0.36), (r_rib, hd * 0.56), (r_gr, hd * 0.76),
        (r_fl, hd * 0.80), (r_fl, hd), (r_in, hd),
    ]
    rings = [
        [bm.verts.new((px + math.cos(2.0 * math.pi * s / n_seg) * r, py + dy, pz + math.sin(2.0 * math.pi * s / n_seg) * r)) for s in range(n_seg)]
        for r, dy in prof
    ]
    m = len(prof)
    for ip in range(m):
        r0, r1 = rings[ip], rings[(ip + 1) % m]
        is_flat = abs(prof[ip][1] - prof[(ip + 1) % m][1]) < 1e-5
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index, f.smooth = 0, (not is_flat)
    _add_cyl(bm, (px, py + depth * 0.18, pz), r_out * 0.79, r_out * 0.79, depth * 0.18, 36, "Y", mat_idx=1)
    _add_cyl(bm, (px, py - depth * 0.06, pz), r_out * 0.34, r_out * 0.34, depth * 0.42, 28, "Y", mat_idx=0)
    _add_cyl(bm, (px, py - depth * 0.32, pz), r_out * 0.15, r_out * 0.15, 0.011, 6, "Y", mat_idx=2)
    for s_i in range(n_spokes):
        ang = 2.0 * math.pi * s_i / n_spokes
        r_mid = r_out * 0.56
        _add_box(bm, (px + math.cos(ang) * r_mid, py - depth * 0.12, pz + math.sin(ang) * r_mid), (r_out * 0.46, depth * 0.18, r_out * 0.15), (0.0, -ang, 0.0), mat_idx=0)
    for b_i in range(6):
        ang = 2.0 * math.pi * b_i / 6.0
        _add_cyl(bm, (px + math.cos(ang) * (r_out * 0.24), py - depth * 0.30, pz + math.sin(ang) * (r_out * 0.24)), 0.0040, 0.0040, 0.007, 6, "Y", mat_idx=2)


def _add_swept_tube(bm: Any, pts: list[Vector], radius: float, segs: int = 20, mat_idx: int = 0) -> None:
    """Sweep smooth circular tubular exhaust header primary using rotation-minimizing parallel transport."""
    rings = []
    prev_u: Vector | None = None
    for i, p in enumerate(pts):
        t = (pts[1] - pts[0]).normalized() if i == 0 else ((pts[-1] - pts[-2]).normalized() if i == len(pts) - 1 else (pts[i + 1] - pts[i - 1]).normalized())
        if prev_u is None:
            up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((0.0, 1.0, 0.0))
            u = t.cross(up).normalized()
        else:
            u = (prev_u - t * prev_u.dot(t)).normalized()
        prev_u = u
        v = t.cross(u).normalized()
        rings.append([bm.verts.new(p + (u * math.cos(2.0 * math.pi * s / segs) + v * math.sin(2.0 * math.pi * s / segs)) * radius) for s in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth, f.material_index = True, mat_idx


def _build_curved_tubular_headers(cx: float, cy: float, cz: float, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Build smooth 30-station Catmull-Rom 4-into-1 tubular V8 exhaust headers (flange strictly below valve cover!)."""
    bm = bmesh.new()
    for side in (-1.0, 1.0):
        ang = side * math.radians(42.0)
        # Keep header flange cleanly on cylinder-head exhaust face (`fz = cz + 0.102`, height `0.036`, len `0.345`) -> ZERO brown corner poking into valve cover!
        fx, fz = cx + 0.04 + side * 0.214, cz + 0.102
        _add_box(bm, (fx, cy, fz), (0.012, 0.345, 0.036), (0.0, ang, 0.0), 0)
        col_pt = Vector((cx + 0.04 + side * 0.295, cy + 0.195, cz + 0.008))
        for iy in range(4):
            py = cy - 0.145 + iy * 0.096
            for dy_b in (-0.022, 0.022):
                _add_cyl(bm, (fx + side * 0.009, py + dy_b, fz + 0.006), 0.0044, 0.0044, 0.010, 6, "X", (0.0, ang, 0.0), 1)
            _add_cyl(bm, (fx + side * 0.010, py, fz), 0.0190, 0.0180, 0.012, 20, "X", (0.0, ang, 0.0), 0)
            p0 = Vector((fx + side * 0.008, py, fz))
            p1 = Vector((cx + 0.04 + side * (0.278 + 0.012 * (iy % 2)), py - 0.006, fz + 0.010))
            p2 = Vector((cx + 0.04 + side * (0.312 + 0.008 * (iy % 2)), py + 0.042, cz + 0.068))
            p3 = Vector((cx + 0.04 + side * 0.304, 0.5 * (py + col_pt.y) + 0.025, cz + 0.030))
            p4 = Vector((col_pt.x + side * (0.011 if iy < 2 else -0.011), col_pt.y - 0.042, col_pt.z + (0.011 if iy % 2 == 0 else -0.011)))
            pts = _catmull_chain([p0, p1, p2, p3, p4], n_samples=30)
            _add_swept_tube(bm, pts, 0.0155, 20, 0)
        _add_cyl(bm, (col_pt.x, col_pt.y + 0.020, col_pt.z), 0.036, 0.025, 0.105, 28, "Y", mat_idx=0)
        _add_cyl(bm, (col_pt.x, col_pt.y + 0.075, col_pt.z), 0.044, 0.044, 0.012, 6, "Y", mat_idx=0)
    return _finish_bm("Hero_V8_Tubular_Headers", bm, (mats["v8_exhaust"], mats["v8_aluminum"]), col, parent, crisp_deg=35.0)


def _build_spark_leads(cx: float, cy: float, cz: float, col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """Smooth >= 24-pt Bezier rubber-insulated ignition wires arcing organically from molded spark-plug boots to distributor."""
    leads: list[Any] = []
    dist_pt = Vector((cx + 0.04, cy + 0.215, cz + 0.235))
    for side in (-1.0, 1.0):
        for iy in range(4):
            py = cy - 0.145 + iy * 0.096
            ctrl = (
                Vector((cx + 0.04 + side * 0.234, py, cz + 0.150)),
                Vector((cx + 0.04 + side * 0.258, py + 0.014, cz + 0.184)),
                Vector((cx + 0.04 + side * 0.222, py + 0.048, cz + 0.222)),
                Vector((cx + 0.04 + side * 0.145, py + 0.105 + 0.012 * (3 - iy), cz + 0.236)),
                Vector((cx + 0.04 + side * 0.072, cy + 0.175, cz + 0.244)),
                dist_pt + Vector((side * 0.022, -0.018 + iy * 0.011, 0.016)),
            )
            crv = bpy.data.curves.new(f"Hero_V8_Spark_Lead_{'L' if side < 0 else 'R'}_{iy}", type="CURVE")
            crv.dimensions, crv.resolution_u = "3D", 12  # 5 segments * 12 = 60 smooth Bezier subdivisions!
            crv.bevel_depth, crv.bevel_resolution = 0.0036, 8
            sp = crv.splines.new("BEZIER")
            sp.bezier_points.add(len(ctrl) - 1)
            for k, pt in enumerate(ctrl):
                bp = sp.bezier_points[k]
                bp.co = pt
                bp.handle_left_type = bp.handle_right_type = "AUTO"
            crv.materials.append(mats["v8_wire_braided"])
            o = bpy.data.objects.new(crv.name, crv)
            o.parent = parent
            col.objects.link(o)
            leads.append(o)
    return leads


def _build_diecast_valve_covers(cx: float, cy: float, cz: float, col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """Rounded die-cast aluminum valve covers (`Bevel 5 segs`), integral fins, perimeter hex flange bolts & billet oil cap."""
    # mat 0 = v8_valve_cover (die-cast aluminum), 1 = v8_aluminum (machined fin crests & bolts), 2 = door_epdm_seal (gasket/cap seal)
    bm = bmesh.new()
    for side in (-1.0, 1.0):
        ang = side * math.radians(42.0)
        rot_m = Matrix.Rotation(ang, 3, "Y")
        vx, vz = cx + 0.04 + side * 0.188, cz + 0.152
        ctr = Vector((vx, cy, vz))
        # Main rounded die-cast valve cover dome (beveled with 5 smooth segments!)
        pre_verts = set(bm.verts)
        r_dom = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.114, 0.412, 0.048), verts=r_dom["verts"])
        bmesh.ops.bevel(bm, geom=list({e for v in r_dom["verts"] for e in v.link_edges}), offset=0.0085, segments=5, affect="EDGES")
        dom_v = set(bm.verts) - pre_verts
        off_dom = rot_m @ Vector((0.0, 0.0, 0.026))
        for v in dom_v:
            v.co = ctr + off_dom + (rot_m @ v.co)
        for f in bm.faces:
            if all(v in dom_v for v in f.verts):
                f.material_index, f.smooth = 0, True

        # Stamped mounting base flange + dark neoprene gasket seated cleanly beneath the rounded cover
        _add_box(bm, (vx, cy, vz), (0.132, 0.430, 0.016), (0.0, ang, 0.0), 0)
        _add_box(bm, tuple(ctr + rot_m @ Vector((0.0, 0.0, -0.010))), (0.136, 0.434, 0.006), (0.0, ang, 0.0), 2)
        # 5 integral cast cooling fins running along the crowned top
        for rf in (-0.036, -0.018, 0.0, 0.018, 0.036):
            p_fin = ctr + rot_m @ Vector((rf, 0.0, 0.052))
            _add_box(bm, tuple(p_fin), (0.0065, 0.378, 0.0085), (0.0, ang, 0.0), 1)
        # 8 perimeter hex flange bolts seated in cast bolt bosses (4 lower rail + 4 upper rail)
        for bx_l in (-0.058, 0.058):
            for iy in range(4):
                py = cy - 0.165 + iy * 0.110
                p_boss = ctr + rot_m @ Vector((bx_l, py - cy, 0.010))
                p_bolt = ctr + rot_m @ Vector((bx_l, py - cy, 0.019))
                _add_cyl(bm, tuple(p_boss), 0.0075, 0.0075, 0.010, 14, "Z", (0.0, ang, 0.0), 0)
                _add_cyl(bm, tuple(p_bolt), 0.0046, 0.0046, 0.008, 6, "Z", (0.0, ang, 0.0), 1)
    # Detailed knurled billet oil-filler neck & cap seated cleanly on the left valve cover
    ang_l = math.radians(-42.0)
    rot_l = Matrix.Rotation(ang_l, 3, "Y")
    ctr_l = Vector((cx + 0.04 - 0.188, cy, cz + 0.152))
    p_neck = ctr_l + rot_l @ Vector((0.0, -0.135, 0.054))
    p_cap = ctr_l + rot_l @ Vector((0.0, -0.135, 0.068))
    _add_cyl(bm, tuple(p_neck), 0.019, 0.018, 0.016, 24, "Z", (0.0, ang_l, 0.0), 0)
    _add_cyl(bm, tuple(p_cap), 0.023, 0.021, 0.015, 24, "Z", (0.0, ang_l, 0.0), 1)
    _add_box(bm, tuple(ctr_l + rot_l @ Vector((0.0, -0.135, 0.077))), (0.034, 0.009, 0.006), (0.0, ang_l, 0.0), 1)
    return _finish_bm("Hero_V8_Valve_Covers", bm, (mats["v8_valve_cover"], mats["v8_aluminum"], mats["door_epdm_seal"]), col, parent, crisp_deg=34.0)


def build_v8_machined_top_end(cx: float, cy: float, cz: float, col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Rounded die-cast valve covers, molded spark-plug boots & 60-seg Bezier leads, 8-runner intake, pulleys & headers."""
    bm_al = bmesh.new()
    for side in (-1.0, 1.0):
        ang = side * math.radians(42.0)
        # Cast-iron cylinder head deck
        _add_box(bm_al, (cx + 0.04 + side * 0.160, cy, cz + 0.105), (0.145, 0.44, 0.075), (0.0, ang, 0.0), 1)
        # Ceramic spark plugs + angled molded matte-black rubber boots nestled cleanly into cylinder head bosses
        for iy in range(4):
            py = cy - 0.145 + iy * 0.096
            _add_cyl(bm_al, (cx + 0.04 + side * 0.214, py, cz + 0.140), 0.0070, 0.0070, 0.020, 16, "X", (0.0, -side * 0.35, 0.0), 4)
            _add_cyl(bm_al, (cx + 0.04 + side * 0.228, py, cz + 0.146), 0.0102, 0.0084, 0.026, 18, "X", (0.0, -side * 0.35, 0.0), 2)
            _add_cyl(bm_al, (cx + 0.04 + side * 0.236, py, cz + 0.156), 0.0080, 0.0068, 0.020, 16, "Z", (0.0, side * 0.28, 0.0), 2)
    # Rear HEI distributor cap
    _add_cyl(bm_al, (cx + 0.04, cy + 0.215, cz + 0.235), 0.042, 0.038, 0.054, 24, "Z", mat_idx=2)

    # 8-runner cast intake plenum, fuel rails, throttle body & round air cleaner
    _add_box(bm_al, (cx + 0.04, cy + 0.01, cz + 0.180), (0.185, 0.40, 0.072), mat_idx=3)
    for ir in range(5):
        _add_box(bm_al, (cx + 0.04 + (-0.064 + ir * 0.032), cy + 0.01, cz + 0.222), (0.012, 0.37, 0.014), mat_idx=0)
    for iy in range(4):
        py = cy - 0.135 + iy * 0.090
        for side in (-1.0, 1.0):
            _add_cyl(bm_al, (cx + 0.04 + side * 0.096, py, cz + 0.168), 0.021, 0.019, 0.105, 20, "X", mat_idx=3)
            _add_cyl(bm_al, (cx + 0.04 + side * 0.105, py, cz + 0.205), 0.008, 0.008, 0.042, 12, "Z", (0.0, side * 0.28, 0.0), 2)
    for side in (-1.0, 1.0):
        _add_box(bm_al, (cx + 0.04 + side * 0.102, cy + 0.01, cz + 0.226), (0.018, 0.38, 0.018), mat_idx=0)
    _add_cyl(bm_al, (cx + 0.04, cy - 0.225, cz + 0.190), 0.046, 0.044, 0.088, 28, "Y", mat_idx=3)
    _add_cyl(bm_al, (cx + 0.04, cy - 0.272, cz + 0.190), 0.038, 0.038, 0.012, 24, "Y", mat_idx=1)
    _add_cyl(bm_al, (cx + 0.04, cy + 0.02, cz + 0.260), 0.118, 0.112, 0.056, 36, "Z", mat_idx=1)
    _add_cyl(bm_al, (cx + 0.04, cy + 0.02, cz + 0.292), 0.114, 0.114, 0.008, 36, "Z", mat_idx=0)
    _add_cyl(bm_al, (cx + 0.04, cy + 0.02, cz + 0.300), 0.014, 0.014, 0.014, 6, "Z", mat_idx=0)

    py_f = cy - 0.258
    _add_cyl(bm_al, (cx + 0.04, py_f + 0.055, cz + 0.030), 0.068, 0.062, 0.064, 28, "Y", mat_idx=3)
    _add_cyl(bm_al, (cx - 0.125, py_f + 0.072, cz + 0.072), 0.064, 0.064, 0.108, 28, "Y", mat_idx=3)
    for dy_v in (0.035, 0.070, 0.105):
        _add_cyl(bm_al, (cx - 0.125, py_f + dy_v, cz + 0.072), 0.067, 0.067, 0.007, 28, "Y", mat_idx=1)
    _add_box(bm_al, (cx - 0.045, py_f + 0.072, cz + 0.055), (0.095, 0.024, 0.028), mat_idx=3)
    _add_cyl(bm_al, (cx + 0.12, py_f + 0.04, cz + 0.115), 0.022, 0.022, 0.095, 20, "Y", (0.25, 0.0, -0.35), 2)
    _add_cyl(bm_al, (cx - 0.155, cy + 0.16, cz - 0.155), 0.038, 0.036, 0.098, 24, "Z", (0.0, math.radians(-22.0), 0.0), 1)
    al_obj = _finish_bm("Hero_V8_Machined_TopEnd", bm_al, (mats["v8_aluminum"], mats["v8_cast_iron"], mats["door_epdm_seal"], mats["v8_valve_cover"], mats["v8_spark_ceramic"]), col, parent, crisp_deg=30.0)
    vc_obj = _build_diecast_valve_covers(cx, cy, cz, col, mats, parent)

    bm_pul = bmesh.new()
    _add_flat_machined_pulley(bm_pul, (cx + 0.040, py_f, cz - 0.105), 0.076, 0.036, 6)
    _add_flat_machined_pulley(bm_pul, (cx + 0.040, py_f, cz + 0.032), 0.058, 0.034, 5)
    _add_flat_machined_pulley(bm_pul, (cx - 0.125, py_f, cz + 0.072), 0.042, 0.034, 5)
    _add_flat_machined_pulley(bm_pul, (cx + 0.190, py_f, cz + 0.024), 0.038, 0.032, 4)
    pulleys_obj = _finish_bm("Hero_V8_Pulleys", bm_pul, (mats["v8_pulley_steel"], mats["v8_cast_iron"], mats["v8_aluminum"]), col, parent, crisp_deg=28.0)

    crv = bpy.data.curves.new("Hero_V8_Serpentine_Belt", type="CURVE")
    crv.dimensions, crv.extrude, crv.bevel_depth, crv.bevel_resolution = "3D", 0.011, 0.0028, 3
    sp = crv.splines.new("POLY")
    sp.use_cyclic_u = True
    bpts = (
        (cx + 0.040, py_f, cz - 0.179), (cx - 0.032, py_f, cz - 0.115),
        (cx - 0.165, py_f, cz + 0.072), (cx - 0.112, py_f, cz + 0.112),
        (cx + 0.040, py_f, cz + 0.088), (cx + 0.212, py_f, cz + 0.056),
        (cx + 0.226, py_f, cz - 0.006), (cx + 0.114, py_f, cz - 0.130),
    )
    sp.points.add(len(bpts) - 1)
    for i, pt in enumerate(bpts):
        sp.points[i].co = (*pt, 1.0)
    crv.materials.append(mats["v8_belt"])
    belt_obj = bpy.data.objects.new("Hero_V8_Serpentine_Belt", crv)
    belt_obj.parent = parent
    col.objects.link(belt_obj)

    headers_obj = _build_curved_tubular_headers(cx, cy, cz, col, mats, parent)
    leads = _build_spark_leads(cx, cy, cz, col, mats, parent)
    return {"aluminum": al_obj, "valve_covers": vc_obj, "pulleys": pulleys_obj, "belt": belt_obj, "exhaust": headers_obj, "spark_leads": leads}
