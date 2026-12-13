"""hero_glass_fracture.py — Multi-Scale Crystalline Glass Cleavage Webs, Broken Hoop Arcs & Torn Puncture Collars (<= 260 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import glass_contract as C  # noqa: E402


def _add_cleavage_ribbon(
    bm: Any, tip_attr: list[float], p0: Vector, p1: Vector,
    span0: float, span1: float, tilt: float, dx_max: float,
    thick: float = 0.00038, u0: float = 0.0, u1: float = 1.0,
) -> None:
    """Append a razor-thin (`0.25–0.7mm`) angled internal glass cleavage ribbon recording `crack_tip_u` per vertex."""
    d = p1 - p0
    if d.length < 1e-5:
        return
    t = d.normalized()
    u_ref = Vector((0.0, 1.0, 0.0)) if abs(t.y) < 0.85 else Vector((0.0, 0.0, 1.0))
    u0_v = t.cross(u_ref).normalized()
    w_dir = (u0_v * math.cos(tilt) + t.cross(u0_v).normalized() * math.sin(tilt)).normalized()
    n_dir, ht = t.cross(w_dir).normalized(), 0.5 * thick

    def _cl(pt: Vector) -> Vector:
        return Vector((
            C.clamp(pt.x, 0.0006, dx_max),
            max(0.0002, pt.y),
            C.clamp(pt.z, -C.PANEL_HALF_Z + 0.010, C.PANEL_HALF_Z - 0.010),
        ))

    r0 = [bm.verts.new(_cl(p0 + w_dir * (sw * 0.5 * span0) + n_dir * (sn * ht))) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r1 = [bm.verts.new(_cl(p1 + w_dir * (sw * 0.5 * span1) + n_dir * (sn * ht))) for sw, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tip_attr.extend((u0, u0, u0, u0, u1, u1, u1, u1))
    for k in range(4):
        bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k])).smooth = False
    bm.faces.new(r1).smooth = False


def _finalize_crack_mesh(
    name: str, bm: Any, tip_attr: list[float], mat: Any, col: Any, parent: Any, x_anchor: float,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    if len(tip_attr) == len(mesh.vertices):
        attr = mesh.attributes.new(name="crack_tip_u", type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", tip_attr)
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = (x_anchor, 0.0, 0.0), parent
    col.objects.link(obj)
    return obj


def build_spiderweb_crack_fins(
    name: str, x_anchor: float, dx_max: float, r_in: float, r_max: float, n_rays: int,
    mat: Any, col: Any, parent: Any, seed: int, add_crater: bool = False,
) -> Any:
    """Build translucent crystalline cleavage web: tight frosted core, hairline radial cracks & 100% ray-connected hoop chords."""
    rng, bm, tip_u = random.Random(seed), bmesh.new(), []
    tan_48 = math.tan(math.radians(48.0))

    # 1. Irregular multi-scale branching radial cleavage cracks (~45% slimmer ribbons tapering to razor-sharp hairlines)
    ray_pts: list[list[Vector]] = []
    ray_reach: list[float] = []
    for i in range(n_rays):
        ang = -0.492 * math.pi + 0.984 * math.pi * (i / max(1, n_rays - 1)) + rng.uniform(-0.042, 0.042)
        tier = rng.random()
        if tier < 0.24:
            reach = rng.uniform(0.76, 1.02)
        elif tier < 0.64:
            reach = rng.uniform(0.46, 0.76)
        else:
            reach = rng.uniform(0.24, 0.46)
        x_reach = rng.uniform(0.55, 1.00) if reach > 0.50 else rng.uniform(0.32, 0.78)
        slope = tan_48 * rng.uniform(0.58, 1.38)
        span_root = rng.uniform(0.00105, 0.00205)
        thick_r = rng.uniform(0.00018, 0.00032)
        tilt = rng.uniform(-1.35, 1.35)
        r0_s = r_in * rng.uniform(0.30, 0.88)
        x_start = rng.uniform(0.0008, dx_max * 0.20)
        pts = [Vector((x_start, max(0.0003, math.cos(ang) * r0_s), math.sin(ang) * r0_s))]
        cur_ang = ang
        n_steps = 6
        for step_i in range(1, n_steps + 1):
            u_prev, u = (step_i - 1) / float(n_steps), step_i / float(n_steps)
            lx = C.clamp(x_start + (dx_max * x_reach - x_start) * (u ** rng.uniform(0.78, 1.15)), 0.0008, dx_max * 0.98)
            rad = min(r_max * reach, r0_s + (lx - x_start) * slope + rng.uniform(-0.005, 0.005) * u)
            cur_ang += rng.uniform(-0.09, 0.09)
            nxt = Vector((lx, max(0.0003, math.cos(cur_ang) * rad), math.sin(cur_ang) * rad))
            s0 = C.lerp(span_root, 0.00038, u_prev)
            s1 = C.lerp(span_root, 0.00014, u)
            _add_cleavage_ribbon(
                bm, tip_u, pts[-1], nxt, s0, s1, tilt + rng.uniform(-0.32, 0.32),
                dx_max, thick=C.lerp(thick_r, 0.00014, u), u0=u_prev * 0.85, u1=min(1.0, u ** 1.05),
            )
            pts.append(nxt)
            if step_i in (1, 2, 3, 4) and rng.random() < 0.68:
                fa = cur_ang + rng.choice((-1.0, 1.0)) * rng.uniform(0.20, 0.50)
                f_len = rng.uniform(0.012, 0.038) * reach
                f_lx = C.clamp(lx + rng.uniform(0.004, dx_max * 0.26), 0.001, dx_max * 0.96)
                f_rad = min(r_max * reach * 1.00, rad + f_len)
                f_mid = Vector((0.5 * (lx + f_lx), max(0.0003, math.cos(fa) * 0.5 * (rad + f_rad)), math.sin(fa) * 0.5 * (rad + f_rad)))
                f_tip = Vector((f_lx, max(0.0003, math.cos(fa + rng.uniform(-0.10, 0.10)) * f_rad), math.sin(fa + rng.uniform(-0.10, 0.10)) * f_rad))
                _add_cleavage_ribbon(bm, tip_u, nxt, f_mid, s1 * 0.85, 0.00042, tilt + 0.65, dx_max, thick=0.00018, u0=0.35, u1=0.72)
                _add_cleavage_ribbon(bm, tip_u, f_mid, f_tip, 0.00042, 0.00014, tilt + 0.88, dx_max, thick=0.00014, u0=0.72, u1=1.0)
        ray_pts.append(pts)
        ray_reach.append(reach)

    # 2. Organic jagged cutaway-plane hairline cleavage fractures near Y=0
    for sz in (-1.0, 1.0):
        for b_idx in range(7):
            z0 = sz * (r_in * rng.uniform(0.22, 1.05) + 0.004 * b_idx)
            x_end = dx_max * rng.uniform(0.34, 0.94)
            z_reach = r_max * rng.uniform(0.32, 0.90)
            c_pts = [Vector((rng.uniform(0.001, dx_max * 0.14), 0.0004, z0))]
            for k in range(1, 5):
                up, u = (k - 1) / 4.0, k / 4.0
                nx = C.lerp(c_pts[0].x, x_end, u) + rng.uniform(-0.0022, 0.0022)
                nz = C.lerp(z0, sz * z_reach, u ** rng.uniform(0.82, 1.18)) + rng.uniform(-0.006, 0.006)
                nxt = Vector((C.clamp(nx, 0.001, dx_max * 0.97), rng.uniform(0.0003, 0.0020), nz))
                _add_cleavage_ribbon(
                    bm, tip_u, c_pts[-1], nxt, C.lerp(0.00120, 0.00032, up), C.lerp(0.00120, 0.00014, u),
                    rng.uniform(-0.45, 0.45), dx_max, thick=0.00020, u0=up * 0.80, u1=u,
                )
                c_pts.append(nxt)

    # 3. Vertex-to-vertex spiderweb hoop chords bridging STRICTLY between adjacent radial rays (ZERO detached floating squiggles!)
    hoop_ring_specs = (
        (1, 0.26, 0.62, 0.040, 0.00086, 0.24),
        (2, 0.40, 0.56, 0.046, 0.00076, 0.38),
        (3, 0.56, 0.48, 0.050, 0.00066, 0.54),
        (4, 0.72, 0.38, 0.052, 0.00054, 0.70),
    )
    for st, min_reach, prob, max_dist, sp_w, u_val in hoop_ring_specs:
        for i in range(len(ray_pts) - 1):
            if min(ray_reach[i], ray_reach[i + 1]) < min_reach or rng.random() > prob:
                continue
            pa, pb = ray_pts[i][st], ray_pts[i + 1][st]
            dist = (pa - pb).length
            if dist < 0.003 or dist > max_dist:
                continue
            mid = 0.5 * (pa + pb) + Vector((rng.uniform(-0.0016, 0.0016), rng.uniform(-0.0014, 0.0014), rng.uniform(-0.0020, 0.0020)))
            mid.y = max(0.0003, mid.y)
            tilt_h = rng.uniform(-1.05, 1.05)
            _add_cleavage_ribbon(bm, tip_u, pa, mid, sp_w, sp_w * 0.78, tilt_h, dx_max, thick=0.00018, u0=u_val, u1=min(0.92, u_val + 0.10))
            _add_cleavage_ribbon(bm, tip_u, mid, pb, sp_w * 0.78, sp_w, tilt_h + rng.uniform(-0.25, 0.25), dx_max, thick=0.00018, u0=min(0.92, u_val + 0.10), u1=u_val)

    # 4. Tight pulverized frosted-glass impact core localized strictly around the bullet entry epicenter (`crack_tip_u <= 0.18`)
    n_core = 36 if add_crater else 22
    for k in range(n_core):
        a0 = -0.48 * math.pi + 0.96 * math.pi * (k / float(max(1, n_core - 1))) + rng.uniform(-0.07, 0.07)
        a1 = a0 + rng.uniform(-0.22, 0.22)
        r0 = rng.uniform(0.003, max(0.011, r_in * 0.75))
        r1 = rng.uniform(0.009, max(0.022, r_in * 1.18))
        pa = Vector((rng.uniform(0.0008, dx_max * 0.34), max(0.0003, math.cos(a0) * r0), math.sin(a0) * r0))
        pb = Vector((rng.uniform(dx_max * 0.12, dx_max * 0.66), max(0.0003, math.cos(a1) * r1), math.sin(a1) * r1))
        _add_cleavage_ribbon(bm, tip_u, pa, pb, 0.00135, 0.00055, rng.uniform(-1.1, 1.1), dx_max, thick=0.00026, u0=0.0, u1=0.16)

    return _finalize_crack_mesh(name, bm, tip_u, mat, col, parent, x_anchor)


def build_l1_impact_star(mat: Any, col: Any, parent: Any) -> Any:
    """Razor-thin jagged crystalline impact cleavage star erupting around L1 nose entry at f=72 (100% connected chords)."""
    rng, bm, tip_u = random.Random(7201), bmesh.new(), []
    star_rays: list[list[Vector]] = []
    for i in range(28):
        ang = -0.49 * math.pi + 0.98 * math.pi * (i / 27.0) + rng.uniform(-0.05, 0.05)
        r_len = rng.uniform(0.020, 0.072) if (i % 3 != 0) else rng.uniform(0.044, 0.088)
        pts = [Vector((0.0009, max(0.0003, math.cos(ang) * 0.006), math.sin(ang) * 0.006))]
        cur_a = ang
        for s in range(1, 5):
            up, u = (s - 1) / 4.0, s / 4.0
            cur_a += rng.uniform(-0.09, 0.09)
            rad = C.lerp(0.006, r_len, u)
            lx = 0.0009 + rng.uniform(0.001, 0.014) * u
            nxt = Vector((lx, max(0.0003, math.cos(cur_a) * rad), math.sin(cur_a) * rad))
            _add_cleavage_ribbon(
                bm, tip_u, pts[-1], nxt, C.lerp(0.00145, 0.00040, up), C.lerp(0.00145, 0.00016, u),
                rng.uniform(-0.85, 0.85), 0.024, thick=0.00022, u0=up * 0.78, u1=u,
            )
            pts.append(nxt)
        star_rays.append(pts)
    # Vertex-to-vertex spiderweb chords bridging strictly between adjacent star rays (ZERO detached rings!)
    for st, prob, sp_w, uv in ((1, 0.58, 0.00088, 0.22), (2, 0.45, 0.00072, 0.44)):
        for i in range(len(star_rays) - 1):
            if rng.random() > prob:
                continue
            pa, pb = star_rays[i][st], star_rays[i + 1][st]
            if 0.002 < (pa - pb).length < 0.026:
                mid = 0.5 * (pa + pb) + Vector((rng.uniform(-0.001, 0.001), rng.uniform(-0.001, 0.001), rng.uniform(-0.0012, 0.0012)))
                mid.y = max(0.0003, mid.y)
                _add_cleavage_ribbon(bm, tip_u, pa, mid, sp_w, sp_w * 0.78, 0.30, 0.020, thick=0.00018, u0=uv, u1=uv + 0.12)
                _add_cleavage_ribbon(bm, tip_u, mid, pb, sp_w * 0.78, sp_w, -0.22, 0.020, thick=0.00018, u0=uv + 0.12, u1=uv)
    return _finalize_crack_mesh("CrackWeb_ImpactStar_L1", bm, tip_u, mat, col, parent, 0.0005)


def build_puncture_collar(
    name: str, x_anchor: float, r_bore: float, length_x: float, mat: Any, col: Any, parent: Any, seed: int,
) -> Any:
    """Build ragged torn/stretched polycarbonate exit perforation collar along Y>=0 cutaway."""
    rng, bm = random.Random(seed), bmesh.new()
    n_ang, n_rings = 36, 7
    rings: list[list[Any]] = []
    for ir in range(n_rings):
        u = ir / float(n_rings - 1)
        row = []
        for ia in range(n_ang + 1):
            a = -0.50 * math.pi + math.pi * (ia / float(n_ang))
            tear = (
                0.24 * math.sin(5.0 * a + seed * 0.37)
                + 0.16 * math.cos(9.0 * a - seed * 0.21)
                + 0.08 * math.sin(15.0 * a + 1.1)
            )
            lx = u * length_x * (0.72 + 0.45 * max(-0.4, tear) * u)
            rad = C.lerp(r_bore * 1.85, r_bore * 0.94, u ** 0.55) + (0.0068 * (u ** 2.2) * (1.0 + 0.65 * tear))
            row.append(bm.verts.new((lx, max(0.0002, math.cos(a) * rad), math.sin(a) * rad)))
        rings.append(row)
    for ir in range(n_rings - 1):
        for ia in range(n_ang):
            bm.faces.new((rings[ir][ia], rings[ir][ia + 1], rings[ir + 1][ia + 1], rings[ir + 1][ia])).smooth = True
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0020)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = (x_anchor, 0.0, 0.0), parent
    col.objects.link(obj)
    return obj
