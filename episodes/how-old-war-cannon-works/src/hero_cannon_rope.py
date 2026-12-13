"""hero_cannon_rope.py — Smooth Catmull-Rom Bishop-Frame UV Breeching Rope (`n_pts=96, n_rad=16`, <= 140 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA


def _catmull_rom_resample(ctrl: list[Vector], n_out: int) -> list[Vector]:
    """Centripetal Catmull-Rom spline uniformly resampled by arc length to `n_out` points (C^1 kink-free)."""
    pts = [ctrl[0] * 2.0 - ctrl[1]] + list(ctrl) + [ctrl[-1] * 2.0 - ctrl[-2]]
    dense: list[Vector] = []
    sub = 12
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        t0 = 0.0
        t1 = t0 + max(1e-4, (p1 - p0).length ** 0.5)
        t2 = t1 + max(1e-4, (p2 - p1).length ** 0.5)
        t3 = t2 + max(1e-4, (p3 - p2).length ** 0.5)
        steps = sub + (1 if i == len(pts) - 3 else 0)
        for k in range(steps):
            t = t1 + (t2 - t1) * (k / float(sub))
            a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
            a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
            a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
            b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
            b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
            dense.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))

    arc = [0.0]
    for k in range(1, len(dense)):
        arc.append(arc[-1] + (dense[k] - dense[k - 1]).length)
    total = max(1e-6, arc[-1])
    out: list[Vector] = []
    j = 0
    for i in range(n_out):
        target = total * (i / float(max(1, n_out - 1)))
        while j < len(arc) - 2 and arc[j + 1] < target:
            j += 1
        span = max(1e-6, arc[j + 1] - arc[j])
        u = max(0.0, min(1.0, (target - arc[j]) / span))
        out.append(dense[j].lerp(dense[j + 1], u))
    return out


def _rope_centerline(f: float, n_pts: int = 96) -> list[Vector]:
    """Smooth centerline from stbd bulwark ringbolt -> cheek ringbolt -> cascabel neck -> port cheek -> port ringbolt."""
    rx = C.carriage_recoil_x(f)
    st = C.breeching_rope_state(f)
    sag, vib = st["sag_m"], st["vib_m"]
    z_floor = C.DECK_Z + C.ROPE_RADIUS_M + 0.006
    p_stbd = Vector((2.42, C.RINGBOLT_STBD[1], C.RINGBOLT_STBD[2])) + Vector((-0.025, 0.0, -0.025))
    p_port = Vector((2.42, C.RINGBOLT_PORT[1], C.RINGBOLT_PORT[2])) + Vector((-0.025, 0.0, -0.025))
    g_stbd = Vector((-0.08 + rx, -0.445, 0.56))
    g_port = Vector((-0.08 + rx, 0.445, 0.56))
    c_ctr, r_loop = Vector((C.CASCABEL_NECK_X + rx, 0.0, C.BORE_Z)), 0.068

    def _leg_pt(a: Vector, b: Vector, u: float, y_sgn: float) -> Vector:
        p = a.lerp(b, u)
        p.z = max(z_floor, p.z - 4.0 * sag * u * (1.0 - u) + vib * math.sin(math.pi * u))
        p.y += y_sgn * (0.075 * sag * math.sin(math.pi * u) + 0.48 * vib * math.sin(math.pi * u))
        return p

    ctrl: list[Vector] = [p_stbd]
    for u in (0.25, 0.50, 0.75):
        ctrl.append(_leg_pt(p_stbd, g_stbd, u, -1.0))
    ctrl.append(g_stbd)
    ctrl.append(Vector((-0.115 + rx, -0.24, 0.78)))
    for k in range(7):
        ang = math.radians(-90.0 + 180.0 * (k / 6.0))
        ctrl.append(Vector((c_ctr.x, r_loop * math.sin(ang), c_ctr.z + r_loop * math.cos(ang))))
    ctrl.append(Vector((-0.115 + rx, 0.24, 0.78)))
    ctrl.append(g_port)
    for u in (0.25, 0.50, 0.75):
        ctrl.append(_leg_pt(g_port, p_port, u, 1.0))
    ctrl.append(p_port)
    return _catmull_rom_resample(ctrl, n_pts)


def _rope_ring_verts(pts: list[Vector], n_rad: int = 16) -> tuple[list[Vector], list[float]]:
    """Parallel-transport (Bishop) frame rings with 3-strand twist relief & cumulative arc-length."""
    n = len(pts)
    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)
    t_prev = (pts[1] - pts[0]).normalized()
    n1 = t_prev.cross(Vector((0.0, 0.0, 1.0)))
    if n1.length < 1e-4:
        n1 = t_prev.cross(Vector((1.0, 0.0, 0.0)))
    n1.normalize()
    out: list[Vector] = []
    for i, p in enumerate(pts):
        t = (pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        if i > 0:
            axis = t_prev.cross(t)
            sin_a = axis.length
            if sin_a > 1e-6:
                ang = math.atan2(sin_a, max(-1.0, min(1.0, t_prev.dot(t))))
                ax = axis / sin_a
                ca, sa = math.cos(ang), math.sin(ang)
                n1 = (n1 * ca + ax.cross(n1) * sa + ax * (ax.dot(n1) * (1.0 - ca))).normalized()
            n1 = (n1 - t * n1.dot(t)).normalized()
        n2 = t.cross(n1).normalized()
        t_prev = t
        s_m = arc[i]
        for j in range(n_rad):
            th = 2.0 * math.pi * j / float(n_rad)
            rad = C.ROPE_RADIUS_M * (1.0 + 0.11 * math.cos(3.0 * th + 14.0 * s_m))
            out.append(p + (n1 * math.cos(th) + n2 * math.sin(th)) * rad)
    return out, arc


def build_breeching_rope(col: Any, mats: dict[str, Any], env_root: Any) -> Any:
    """Build smooth 96x16 Catmull-Rom braided hemp breeching rope with `(arc_length, theta)` UVs & recoil shape keys."""
    n_pts, n_rad = 96, 16
    base_pts = _rope_centerline(1.0, n_pts)
    base_co, arc = _rope_ring_verts(base_pts, n_rad)
    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    rings = [[bm.verts.new(base_co[i * n_rad + j]) for j in range(n_rad)] for i in range(n_pts)]
    for i in range(n_pts - 1):
        u0, u1 = arc[i] * 3.8, arc[i + 1] * 3.8
        for j in range(n_rad):
            j2 = (j + 1) % n_rad
            v0, v1 = (j / float(n_rad)) * 2.0, ((j + 1) / float(n_rad)) * 2.0
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Cannon_BreechingRope")
    rope_mat = mats.get("hemp_rope_uv") or mats.get("hemp_rope")
    if rope_mat is not None:
        me.materials.append(rope_mat)
    bm.to_mesh(me)
    bm.free()
    rope = bpy.data.objects.new("Cannon_BreechingRope", me)
    if env_root is not None:
        rope.parent = env_root
    col.objects.link(rope)
    if rope.data.polygons:
        rope.data.polygons.foreach_set("use_smooth", [True] * len(rope.data.polygons))
        rope.data.update()
    rope.shape_key_add(name="Basis", from_mix=False)

    sk_frames = (1002, 1080, 1288, 1325, 1365, 1405, 1445, 1468, 1478, 1482, 1487, 1492, 1498, 1506, 1516, 1534, 1560)
    for idx in range(1, len(sk_frames)):
        kf = sk_frames[idx]
        sk = rope.shape_key_add(name=f"Recoil_f{kf}", from_mix=False)
        ring_co, _ = _rope_ring_verts(_rope_centerline(float(kf), n_pts), n_rad)
        for vi, co in enumerate(ring_co):
            sk.data[vi].co = co
        marks = [(1, 0.0), (sk_frames[idx - 1], 0.0), (kf, 1.0)]
        if idx + 1 < len(sk_frames):
            marks.extend([(sk_frames[idx + 1], 0.0), (C.TOTAL_FRAMES, 0.0)])
        for f_mark, val in marks:
            sk.value = val
            sk.keyframe_insert("value", frame=f_mark)
    SA.set_fcurve_interp(rope.data.shape_keys, interp="LINEAR")
    return rope
