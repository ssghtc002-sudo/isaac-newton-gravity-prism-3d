"""hero_taser_muscles.py — V6 Organic Royal-Blue Branching Motor Neurons (+4.0mm Proud, Biological Spline Meander & Taper)."""
from __future__ import annotations

import math
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C


def animate_muscle_tetany(obj: Any, vis_windows: list[tuple[int, int]]) -> None:
    """Apply subtle 19-Hz neuromuscular contraction tremor to real Z-Anatomy muscle meshes."""
    base_sx, base_sy, base_sz = obj.scale.x, obj.scale.y, obj.scale.z
    for f in range(740, 1418, 2):
        ff = float(f)
        tet, p19 = C.muscle_tetany_factor(ff), C.pulse_19hz_wave(ff)
        obj.scale = (
            base_sx * (1.0 + 0.007 * tet + 0.005 * p19),
            base_sy * (1.0 + 0.012 * tet + 0.010 * p19),
            base_sz,
        )
        obj.keyframe_insert("scale", frame=f)
    SA.keyframe_visibility(obj, vis_windows, total_frames=C.TOTAL_FRAMES)


def _catmull_1d(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)


def _make_locked_poly_nerve(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any, taper_tip: bool = True, seed: int = 1,
) -> Any:
    """Build smooth BEZIER organic motor neuron curve with continuous distal axon taper (ZERO polygon facets!)."""
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 10, True
    cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 6
    cu.materials.append(mat)
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    n_last = max(1, len(pts) - 1)
    for i, (x, y, z, rad) in enumerate(pts):
        u = float(i) / float(n_last)
        tip_m = (1.0 - 0.92 * (u ** 1.38)) if taper_tip else (0.82 + 0.18 * math.sin(math.pi * u))
        node_m = 1.0 + 0.14 * math.sin(u * 21.0 + seed * 1.7)
        bp = sp.bezier_points[i]
        bp.co = (x, y, z)
        bp.radius = max(0.05, float(rad) * tip_m * node_m)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_bvh_list(muscle_objs: list[Any], pivot_root: Any) -> list[BVHTree]:
    """Build `pivot_root`-local BVHTrees at MAXIMUM tetany-expanded scale so nerves NEVER clip inside expanding muscles!"""
    tet_max = Matrix.Diagonal((1.015, 1.026, 1.0, 1.0))
    trees: list[BVHTree] = []
    for mo in muscle_objs:
        if mo is None or mo.type != "MESH" or len(mo.data.polygons) == 0:
            continue
        xform = mo.matrix_basis @ tet_max
        par = mo.parent
        while par is not None and par != pivot_root:
            xform = (Matrix.Translation(par.location) @ par.rotation_euler.to_matrix().to_4x4() @ Matrix.Diagonal((*par.scale, 1.0))) @ xform
            par = par.parent
        verts = [xform @ v.co for v in mo.data.vertices]
        polys = [tuple(p.vertices) for p in mo.data.polygons]
        trees.append(BVHTree.FromPolygons(verts, polys))
    return trees


def _project_nerve_strict(
    ctrl: list[tuple[float, float, float]], trees: list[BVHTree],
    proud: float = 0.0040, seed: int = 1, jitter_m: float = 0.0048,
) -> list[tuple[float, float, float, float]]:
    """Catmull-Rom subdivide (`sub_n=12`) with multi-octave biological meander and ray-project proud of muscle surface."""
    n_c = len(ctrl)
    sub_n = 12
    raw: list[tuple[float, float, float]] = []
    for i in range(n_c - 1):
        c0 = ctrl[max(0, i - 1)]
        c1, c2 = ctrl[i], ctrl[i + 1]
        c3 = ctrl[min(n_c - 1, i + 2)]
        for s in range(sub_n):
            t = float(s) / float(sub_n)
            raw.append((
                _catmull_1d(c0[0], c1[0], c2[0], c3[0], t),
                _catmull_1d(c0[1], c1[1], c2[1], c3[1], t),
                max(0.08, c1[2] + (c2[2] - c1[2]) * t),
            ))
    raw.append(ctrl[-1])

    dense: list[tuple[float, float, float]] = []
    n_tot = max(1, len(raw) - 1)
    for i, (x, z, rad) in enumerate(raw):
        u = float(i) / float(n_tot)
        env = math.sin(min(1.0, u * 1.15) * math.pi * 0.85) * (0.28 + 0.72 * u)
        ip, inx = max(0, i - 1), min(n_tot, i + 1)
        tx, tz = raw[inx][0] - raw[ip][0], raw[inx][1] - raw[ip][1]
        tlen = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tlen, tx / tlen
        wiggle = jitter_m * env * (
            0.54 * math.sin(u * math.tau * 1.8 + seed * 1.31)
            + 0.30 * math.sin(u * math.tau * 3.9 + seed * 2.77)
            + 0.16 * math.cos(u * math.tau * 7.1 - seed * 0.93)
        )
        dense.append((x + nx * wiggle, z + nz * wiggle, rad))

    out: list[tuple[float, float, float, float]] = []
    d_ray = Vector((0.0, 1.0, 0.0))
    for x, z, rad in dense:
        p0 = Vector((x, -0.28, z))
        best_p: Vector | None = None
        best_n: Vector | None = None
        for bvh in trees:
            loc, norm, _, _ = bvh.ray_cast(p0, d_ray)
            if loc is not None and loc.y < 0.02 and (best_p is None or loc.y < best_p.y):
                best_p, best_n = loc, norm.normalized()
        if best_p is not None:
            ndir = (best_n + Vector((0.0, -0.65, 0.0))).normalized() if (best_n is not None and best_n.y < -0.10) else Vector((0.0, -1.0, 0.0))
            pf = best_p + ndir * proud
            if out:
                prev = Vector((out[-1][0], out[-1][1], out[-1][2]))
                if abs(pf.y - prev.y) > 0.014 or (pf - prev).length > 0.012:
                    continue
            out.append((pf.x, pf.y, pf.z, rad))
    return out


def build_flush_motor_nerves(
    pivot_root: Any, col: Any, mats: dict[str, Any],
    main_muscles: list[Any], cover_muscles: list[Any],
) -> list[Any]:
    """Build organic royal-blue BEZIER motor-neuron arbors with biological curvature, dendritic twigs & fine distal taper."""
    pec_r = [m for m in main_muscles if m.name.startswith("ZAnat_MusclePec")]
    ab_muscles = [m for m in main_muscles if m.name.startswith("ZAnat_MuscleOblique")] or [m for m in main_muscles if not m.name.startswith("ZAnat_MusclePec")]
    pec_r_trees = _build_bvh_list(pec_r, pivot_root)
    ab_trees = _build_bvh_list(ab_muscles, pivot_root)
    cover_trees = _build_bvh_list(cover_muscles, pivot_root)

    # 1. Right Pectoralis (`0836 + 1076`) — organic radiating motor arbor from upper probe (-0.058, 1.340)
    pec_r_branches: list[tuple[str, list[tuple[float, float, float]], float]] = [
        ("PecR_MainTrunk", [(-0.058, 1.340, 1.10), (-0.086, 1.338, 0.92), (-0.118, 1.318, 0.72), (-0.146, 1.304, 0.46), (-0.165, 1.278, 0.20)], 0.00136),
        ("PecR_Medial",    [(-0.058, 1.340, 0.96), (-0.035, 1.334, 0.78), (-0.022, 1.314, 0.56), (-0.021, 1.284, 0.36), (-0.032, 1.254, 0.16)], 0.00122),
        ("PecR_Upper",     [(-0.058, 1.340, 0.88), (-0.080, 1.362, 0.68), (-0.114, 1.374, 0.44), (-0.142, 1.365, 0.18)], 0.00114),
        ("PecR_Inf1",      [(-0.058, 1.340, 0.90), (-0.066, 1.306, 0.74), (-0.084, 1.268, 0.52), (-0.098, 1.236, 0.20)], 0.00120),
        ("PecR_Inf2",      [(-0.086, 1.338, 0.74), (-0.108, 1.298, 0.56), (-0.129, 1.258, 0.34), (-0.138, 1.226, 0.15)], 0.00102),
        ("PecR_Twig1",     [(-0.066, 1.306, 0.66), (-0.046, 1.282, 0.46), (-0.034, 1.246, 0.18)], 0.00092),
        ("PecR_Twig2",     [(-0.118, 1.318, 0.58), (-0.136, 1.334, 0.36), (-0.156, 1.338, 0.14)], 0.00084),
    ]
    # 2. Left Pectoralis (`0836` only, hides cleanly with ZAnat_CoverPec at f=925)
    cover_branches: list[tuple[str, list[tuple[float, float, float]], float]] = [
        ("CoverPecL_Main",  [(0.024, 1.336, 1.02), (0.056, 1.336, 0.88), (0.094, 1.316, 0.68), (0.126, 1.300, 0.44), (0.148, 1.276, 0.18)], 0.00132),
        ("CoverPecL_Upper", [(0.056, 1.336, 0.78), (0.090, 1.358, 0.58), (0.124, 1.364, 0.36), (0.146, 1.356, 0.16)], 0.00108),
        ("CoverPecL_Med",   [(0.024, 1.336, 0.82), (0.036, 1.296, 0.66), (0.044, 1.258, 0.44), (0.054, 1.230, 0.18)], 0.00112),
        ("CoverPecL_Lat",   [(0.094, 1.316, 0.70), (0.112, 1.278, 0.50), (0.128, 1.242, 0.18)], 0.00098),
    ]
    # 3. Organic Asymmetric Dendritic Thoracoabdominal Motor Arbors (`0836 + 1076 + 1265` — ZERO K-joints, ZERO midline bar!)
    ab_branches: list[tuple[str, list[tuple[float, float, float]], float]] = [
        # Left abdominal arbor (+X): curving oblique sweep from lower probe (+0.022, 1.118) with organic Y-forks & fine twigs
        ("AbL_SweepUp",   [(0.022, 1.118, 0.96), (0.042, 1.136, 0.80), (0.068, 1.162, 0.56), (0.092, 1.186, 0.30), (0.110, 1.196, 0.12)], 0.00092),
        ("AbL_ForkSup",   [(0.042, 1.136, 0.72), (0.049, 1.166, 0.52), (0.042, 1.188, 0.28), (0.030, 1.199, 0.11)], 0.00076),
        ("AbL_ForkMid",   [(0.068, 1.162, 0.58), (0.090, 1.156, 0.40), (0.112, 1.142, 0.18)], 0.00070),
        ("AbL_SweepLow",  [(0.022, 1.118, 0.92), (0.050, 1.104, 0.72), (0.082, 1.096, 0.46), (0.108, 1.084, 0.16)], 0.00086),
        ("AbL_DropMed",   [(0.022, 1.118, 0.84), (0.034, 1.086, 0.64), (0.048, 1.052, 0.38), (0.056, 1.022, 0.14)], 0.00082),
        ("AbL_TwigUp",    [(0.049, 1.166, 0.48), (0.066, 1.184, 0.28), (0.080, 1.196, 0.10)], 0.00062),
        ("AbL_TwigLow",   [(0.050, 1.104, 0.52), (0.068, 1.076, 0.30), (0.086, 1.054, 0.11)], 0.00064),
        # Right abdominal arbor (-X): naturally asymmetric curving mirror sweep & dendritic sub-twigs
        ("AbR_SweepUp",   [(-0.028, 1.126, 0.92), (-0.048, 1.148, 0.76), (-0.074, 1.170, 0.52), (-0.098, 1.190, 0.26), (-0.114, 1.196, 0.11)], 0.00088),
        ("AbR_ForkSup",   [(-0.048, 1.148, 0.68), (-0.044, 1.174, 0.48), (-0.034, 1.194, 0.24), (-0.022, 1.201, 0.10)], 0.00074),
        ("AbR_ForkMid",   [(-0.074, 1.170, 0.54), (-0.096, 1.158, 0.36), (-0.116, 1.140, 0.15)], 0.00068),
        ("AbR_SweepLow",  [(-0.028, 1.126, 0.88), (-0.058, 1.110, 0.68), (-0.088, 1.098, 0.42), (-0.112, 1.082, 0.14)], 0.00084),
        ("AbR_DropMed",   [(-0.028, 1.126, 0.80), (-0.040, 1.092, 0.60), (-0.046, 1.056, 0.36), (-0.052, 1.024, 0.14)], 0.00080),
        ("AbR_TwigUp",    [(-0.044, 1.174, 0.46), (-0.062, 1.190, 0.26), (-0.078, 1.197, 0.10)], 0.00060),
        ("AbR_TwigLow",   [(-0.058, 1.110, 0.50), (-0.076, 1.080, 0.28), (-0.092, 1.056, 0.10)], 0.00062),
    ]

    nerve_objs: list[Any] = []
    for idx, (nname, ctrl, br) in enumerate(pec_r_branches, start=1):
        pts = _project_nerve_strict(ctrl, pec_r_trees, proud=0.0040, seed=idx * 7 + 3, jitter_m=0.0046)
        if len(pts) >= 3:
            nobj = _make_locked_poly_nerve(f"Nerve_{nname}", pts, br, mats["nerve_pulse_19hz"], col, pivot_root, seed=idx)
            SA.keyframe_visibility(nobj, [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)
            nerve_objs.append(nobj)
    for idx, (nname, ctrl, br) in enumerate(cover_branches, start=21):
        pts = _project_nerve_strict(ctrl, cover_trees, proud=0.0040, seed=idx * 7 + 5, jitter_m=0.0044)
        if len(pts) >= 3:
            nobj = _make_locked_poly_nerve(f"Nerve_{nname}", pts, br, mats["nerve_pulse_19hz"], col, pivot_root, seed=idx)
            SA.keyframe_visibility(nobj, [(740, 924)], total_frames=C.TOTAL_FRAMES)
            nerve_objs.append(nobj)
    for idx, (nname, ctrl, br) in enumerate(ab_branches, start=41):
        pts = _project_nerve_strict(ctrl, ab_trees, proud=0.0038, seed=idx * 11 + 2, jitter_m=0.0056)
        if len(pts) >= 3:
            nobj = _make_locked_poly_nerve(f"Nerve_{nname}", pts, br, mats["nerve_pulse_19hz"], col, pivot_root, taper_tip=True, seed=idx)
            SA.keyframe_visibility(nobj, [(740, 1174), (1381, 1418)], total_frames=C.TOTAL_FRAMES)
            nerve_objs.append(nobj)
    return nerve_objs


def _eval_bvh_in_pivot(obj: Any, pivot_root: Any) -> BVHTree:
    """Build BVHTree from evaluated post-modifier mesh in `pivot_root`-local space (includes tetany max margin)."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    piv_inv = pivot_root.matrix_world.inverted()
    tet_max = Matrix.Diagonal((1.015, 1.026, 1.0, 1.0))
    xf = piv_inv @ ev.matrix_world @ tet_max
    verts = [xf @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def _project_silky_1265(
    ctrl: list[tuple[float, float, float]], bvh: BVHTree, proud: float = 0.0034, seed: int = 1,
    anchor_start: Vector | None = None,
) -> list[tuple[float, float, float, float]]:
    """Sample gentle organic S-curve, project onto evaluated oblique BVH, Laplacian-smooth, and emit clean Bezier knots."""
    n_c, sub_n = len(ctrl), 8
    raw: list[tuple[float, float, float]] = []
    for i in range(n_c - 1):
        c0, c1, c2, c3 = ctrl[max(0, i - 1)], ctrl[i], ctrl[i + 1], ctrl[min(n_c - 1, i + 2)]
        for s in range(sub_n):
            t = float(s) / float(sub_n)
            raw.append((_catmull_1d(c0[0], c1[0], c2[0], c3[0], t), _catmull_1d(c0[1], c1[1], c2[1], c3[1], t), c1[2] + (c2[2] - c1[2]) * t))
    raw.append(ctrl[-1])

    proj: list[tuple[Vector, float]] = []
    d_ray = Vector((0.0, 1.0, 0.0))
    n_tot = max(1, len(raw) - 1)
    for i, (x, z, rad) in enumerate(raw):
        u = float(i) / float(n_tot)
        ip, inx = max(0, i - 1), min(n_tot, i + 1)
        tx, tz = raw[inx][0] - raw[ip][0], raw[inx][1] - raw[ip][1]
        tlen = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tlen, tx / tlen
        sway = 0.0018 * math.sin(u * math.pi) * math.sin(u * math.tau * 1.15 + seed * 1.37)
        qx, qz = x + nx * sway, z + nz * sway
        loc, norm, _, _ = bvh.ray_cast(Vector((qx, -0.28, qz)), d_ray)
        if loc is not None and loc.y < 0.02:
            nd = (norm.normalized() + Vector((0.0, -0.75, 0.0))).normalized() if norm.y < -0.10 else Vector((0.0, -1.0, 0.0))
            proj.append((loc + nd * proud, rad))
    if len(proj) < 4:
        return [(p.x, p.y, p.z, r) for p, r in proj]

    pts = [p.copy() for p, _ in proj]
    if anchor_start is not None:
        pts[0] = anchor_start.copy()
    rads = [r for _, r in proj]
    for _ in range(5):
        nxt = [pts[0]]
        for i in range(1, len(pts) - 1):
            sm = pts[i - 1] * 0.25 + pts[i] * 0.50 + pts[i + 1] * 0.25
            loc, norm, _, _ = bvh.ray_cast(Vector((sm.x, -0.28, sm.z)), d_ray)
            if loc is not None and loc.y < 0.02:
                nd = (norm.normalized() + Vector((0.0, -0.75, 0.0))).normalized() if norm.y < -0.10 else Vector((0.0, -1.0, 0.0))
                sm.y = min(sm.y, (loc + nd * (proud * 0.90)).y)
            nxt.append(sm)
        nxt.append(pts[-1])
        pts = nxt

    step = max(2, len(pts) // 9)
    idxs = list(range(0, len(pts) - 1, step))
    if len(pts) - 1 - idxs[-1] < max(2, step // 2):
        idxs[-1] = len(pts) - 1
    else:
        idxs.append(len(pts) - 1)
    return [(pts[i].x, pts[i].y, pts[i].z, rads[i]) for i in idxs]


def _make_silky_bezier_nerve(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any,
) -> Any:
    """High-resolution silky BEZIER curve (`resolution_u=28`, `AUTO` handles) with smooth trunk-to-twig radius taper."""
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 28, True
    cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 8
    cu.materials.append(mat)
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (x, y, z, rad) in enumerate(pts):
        bp = sp.bezier_points[i]
        bp.co, bp.radius = (x, y, z), max(0.24, float(rad))
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def build_1265_organic_nerves(pivot_root: Any, col: Any, mats: dict[str, Any], obl_1265: Any) -> list[Any]:
    """V8 1265-only silky royal-blue S-curve abdominal nerves (0mm seamless trunk junctions, smooth 1.0->0.26 taper, >=150 deg)."""
    bvh, mat = _eval_bvh_in_pivot(obl_1265, pivot_root), mats["nerve_1265_royal"]
    arbors = (
        ("Ab1265_R", 81, [(-0.022, 1.052, 1.00), (-0.036, 1.096, 0.84), (-0.056, 1.136, 0.64), (-0.084, 1.164, 0.44), (-0.114, 1.178, 0.26)], (
            ("MedTwig", 3, [(-0.036, 1.128, 0.56), (-0.031, 1.158, 0.40), (-0.024, 1.184, 0.26)], 0.00084),
            ("MidTwig", 5, [(-0.062, 1.158, 0.44), (-0.065, 1.184, 0.26)], 0.00074),
            ("LatTwig", 4, [(-0.066, 1.138, 0.50), (-0.094, 1.146, 0.36), (-0.118, 1.140, 0.25)], 0.00078),
        )),
        ("Ab1265_L", 91, [(0.024, 1.054, 1.00), (0.040, 1.100, 0.84), (0.060, 1.140, 0.64), (0.084, 1.164, 0.44), (0.104, 1.172, 0.26)], (
            ("MedTwig", 3, [(0.038, 1.132, 0.56), (0.032, 1.160, 0.40), (0.026, 1.186, 0.26)], 0.00084),
            ("MidTwig", 5, [(0.066, 1.162, 0.42), (0.062, 1.184, 0.26)], 0.00072),
            ("LatTwig", 4, [(0.070, 1.140, 0.48), (0.094, 1.146, 0.35), (0.112, 1.140, 0.25)], 0.00076),
        )),
    )
    out: list[Any] = []
    for side, seed0, trunk_ctrl, twigs in arbors:
        t_pts = _project_silky_1265(trunk_ctrl, bvh, proud=0.0034, seed=seed0 * 7 + 3)
        if len(t_pts) >= 3:
            tobj = _make_silky_bezier_nerve(f"Nerve_{side}_Trunk", t_pts, 0.00108, mat, col, pivot_root)
            SA.keyframe_visibility(tobj, [(1175, 1380)], total_frames=C.TOTAL_FRAMES)
            out.append(tobj)
            for ti, (tname, k_idx, tail, br) in enumerate(twigs, start=1):
                ka = min(len(t_pts) - 2, max(1, k_idx))
                ax, ay, az, ar = t_pts[ka]
                tw_ctrl = [(ax, az, min(0.76, ar * 0.90)), *tail]
                tw_pts = _project_silky_1265(tw_ctrl, bvh, proud=0.0034, seed=(seed0 + ti) * 7 + 5, anchor_start=Vector((ax, ay, az)))
                if len(tw_pts) >= 3:
                    nobj = _make_silky_bezier_nerve(f"Nerve_{side}_{tname}", tw_pts, br, mat, col, pivot_root)
                    SA.keyframe_visibility(nobj, [(1175, 1380)], total_frames=C.TOTAL_FRAMES)
                    out.append(nobj)
    return out

