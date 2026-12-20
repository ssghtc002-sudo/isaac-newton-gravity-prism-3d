"""hero_vfx_sparks.py — Incandescent Spark Streaks, Soft Contact Glow, Molten Droplets & Mach Wake (<= 285 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cardoor_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def finish_bm(
    name: str, bm: Any, mats: tuple[Any, ...], col: Any, parent: Any,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), no_shadow: bool = False,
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
    if no_shadow:
        obj.visible_shadow = False
    col.objects.link(obj)
    return obj


def kf_vis(obj: Any, vis: bool, frame: int) -> None:
    obj.hide_render = obj.hide_viewport = not vis
    obj.keyframe_insert("hide_render", frame=frame)
    obj.keyframe_insert("hide_viewport", frame=frame)


def const_vis(obj: Any) -> None:
    SA.set_fcurve_interp(obj, "CONSTANT", data_paths=("hide_render", "hide_viewport"))


def add_radial_jet_spike(
    bm: Any, start: tuple[float, float, float], direction: tuple[float, float, float],
    length: float, radius: float, phase: float, mat_idx: int,
) -> None:
    """Build sharp tapered wispy plasma/gas jet tongue along `direction` (locked for Glock muzzle flash!)."""
    d_vec = Vector(direction).normalized()
    up = Vector((0.0, 0.0, 1.0)) if abs(d_vec.z) < 0.92 else Vector((0.0, 1.0, 0.0))
    u_ax = d_vec.cross(up).normalized()
    v_ax = d_vec.cross(u_ax).normalized()
    p0 = Vector(start)
    n_seg, n_rings = 14, 10
    rings: list[list[Any]] = []
    for ir in range(n_rings + 1):
        t = ir / float(n_rings)
        prof = math.sin(math.pi * (t ** 0.65)) * ((1.0 - t) ** 0.55)
        r_loc = max(0.00025, radius * prof)
        c_pt = p0 + d_vec * (length * t)
        row = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            turb = 1.0 + 0.24 * math.sin(3.0 * ang + 5.0 * t + phase) * math.cos(2.0 * ang - 4.0 * t + phase)
            pt = c_pt + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * (r_loc * turb)
            row.append(bm.verts.new(pt))
        rings.append(row)
    for ir in range(n_rings):
        r0, r1 = rings[ir], rings[ir + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.smooth, f.material_index = True, mat_idx


def add_fire_lobe(bm: Any, center: tuple[float, float, float], scale_xyz: tuple[float, float, float], phase: float, mat_idx: int, taper_amt: float = 0.36) -> None:
    """Organic perturbed wispy volume shell (used for subtle smoke/dust puffs, shadow_bypass)."""
    res = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    for v in res["verts"]:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        taper = 1.0 - taper_amt * max(0.0, vx)
        turb = 1.0 + 0.18 * math.sin(4.2 * vx + 3.1 * vy + phase) * math.cos(3.6 * vz - 2.2 * vy + phase)
        v.co = Vector((center[0] + vx * scale_xyz[0] * turb, center[1] + vy * scale_xyz[1] * taper * turb, center[2] + vz * scale_xyz[2] * taper * turb))
    vset = set(res["verts"])
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.smooth, f.material_index = True, mat_idx


def build_curved_mach_ring(col: Any, mat: Any, parent: Any) -> Any:
    """Build sleek curved parabolic supersonic Mach shock cone behind bullet ogive (48x12, alpha <= 0.14)."""
    bm, n_seg, n_rings = bmesh.new(), 48, 12
    rings = []
    for ir in range(n_rings + 1):
        t = ir / float(n_rings)
        xv, rad = -0.002 - 0.068 * t, 0.0062 + 0.0235 * (t ** 0.64)
        rings.append([bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)])
    for ir in range(n_rings):
        r0, r1 = rings[ir], rings[ir + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).smooth = True
    return finish_bm("Hero_Bullet_Mach_Wake", bm, (mat,), col, parent, no_shadow=True)


def build_impact_flash(
    name: str, pos: tuple[float, float, float], f_start: int, f_end: int, scale: float,
    mat_outer: Any, mat_core: Any, col: Any, parent: Any, ring_mode: bool = False,
) -> Any:
    """Build tight impact spark-splash flare for door strike (`f = 78..100`, pure Transparent+Emission)."""
    bm, rng = bmesh.new(), random.Random(int(f_start * 17 + scale * 100))
    n_rays = 9
    for i in range(n_rays):
        ang = (2.0 * math.pi * i / n_rays) + rng.uniform(-0.14, 0.14)
        dy, dz = math.cos(ang), math.sin(ang)
        dir_v = (-rng.uniform(0.32, 0.72), dy * rng.uniform(0.75, 1.05), dz * rng.uniform(0.75, 1.05))
        s_pt = (-0.003, dy * 0.002, dz * 0.002)
        ray_len, ray_rad = rng.uniform(0.020, 0.042), rng.uniform(0.0034, 0.0058)
        add_radial_jet_spike(bm, s_pt, dir_v, ray_len, ray_rad, float(i) * 1.1, 0)
        if i % 2 == 0:
            add_radial_jet_spike(bm, s_pt, dir_v, ray_len * 0.54, ray_rad * 0.52, float(i) * 1.7 + 0.5, 1)
    add_radial_jet_spike(bm, (0.0, 0.0, 0.0), (-1.0, 0.0, 0.0), 0.020, 0.0055, 0.4, 1)
    obj = finish_bm(name, bm, (mat_outer, mat_core), col, parent, pos, no_shadow=True)
    for fi in sorted({1, f_start - 1, f_start, f_start + 3, (f_start + f_end) // 2, f_end, f_end + 1, C.TOTAL_FRAMES}):
        vis = f_start <= fi <= f_end
        kf_vis(obj, vis, fi)
        if vis:
            u = C.clamp((fi - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
            sc = scale * (1.0 - 0.52 * u)
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert("scale", frame=fi)
    const_vis(obj)
    return obj


def build_soft_contact_glow(
    name: str, pos: tuple[float, float, float], f_start: int, f_end: int, mat_glow: Any, col: Any, parent: Any,
) -> Any:
    """Tight physically soft incandescent contact glow ring on V8 impact rim (ZERO spiky starfish 'POW!' badge!)."""
    bm = bmesh.new()
    # Flat feathered elliptical incandescent halo pressed right against the bullet-to-iron contact rim
    add_fire_lobe(bm, (-0.004, 0.0, 0.0), (0.007, 0.024, 0.024), 0.6, 0, 0.12)
    add_fire_lobe(bm, (-0.007, 0.0, 0.0), (0.005, 0.016, 0.016), 2.1, 0, 0.08)
    obj = finish_bm(name, bm, (mat_glow,), col, parent, pos, no_shadow=True)
    for fi in sorted({1, f_start - 1, f_start, f_start + 2, f_start + 6, f_end, f_end + 1, C.TOTAL_FRAMES}):
        vis = f_start <= fi <= f_end
        kf_vis(obj, vis, fi)
        if vis:
            u = C.clamp((fi - f_start) / max(1.0, float(f_end - f_start)), 0.0, 1.0)
            sc = 1.05 - 0.55 * u
            obj.scale = (sc, sc, sc)
            obj.keyframe_insert("scale", frame=fi)
    const_vis(obj)
    return obj


def _hits_aabb(p: Vector, aabb: tuple[tuple[float, float, float], tuple[float, float, float]]) -> bool:
    mn, mx = aabb
    return mn[0] <= p.x <= mx[0] and mn[1] <= p.y <= mx[1] and mn[2] <= p.z <= mx[2]


def build_incandescent_spark_streaks(
    name: str, origin: tuple[float, float, float], f_start: int, f_dur: int,
    dir_bias: tuple[float, float, float], count: int, speed: float, seed: int, mat: Any, col: Any, parent: Any,
    len_range: tuple[float, float] = (0.016, 0.042),
    rad_range: tuple[float, float] = (0.00022, 0.00042),
    x_clamp: tuple[float, float] | None = None,
    avoid_aabb: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
    spread_xyz: tuple[float, float, float] = (0.75, 0.85, 0.72),
    radial_360: bool = False,
) -> list[Any]:
    """Ultra-thin (0.4-0.9mm) velocity-aligned incandescent spark streaks (supports tight 360-deg contact fan!)."""
    rng, sparks, bvec, orig_v = random.Random(seed), [], Vector(dir_bias).normalized(), Vector(origin)
    grav = 1.45
    for i in range(count):
        vel = None
        for _attempt in range(36):
            if radial_360:
                ang = (2.0 * math.pi * i / max(1, count)) + rng.uniform(-0.22, 0.22)
                cand_dir = Vector((-rng.uniform(0.22, 0.78), math.cos(ang) * rng.uniform(0.75, 1.05), math.sin(ang) * rng.uniform(0.75, 1.05)))
            else:
                spread = Vector((rng.uniform(-spread_xyz[0], spread_xyz[0]), rng.uniform(-spread_xyz[1], spread_xyz[1]), rng.uniform(-spread_xyz[2], spread_xyz[2])))
                cand_dir = bvec + spread * 0.82
            if cand_dir.length < 1e-4:
                continue
            cand_vel = cand_dir.normalized() * (speed * rng.uniform(0.55, 1.38))
            if avoid_aabb is not None:
                blocked = False
                for step_k in range(1, 13):
                    tk = (step_k / 12.0) * (f_dur / float(C.FPS))
                    pt_k = orig_v + cand_vel * tk + Vector((0.0, 0.0, -grav * tk * tk))
                    if _hits_aabb(pt_k, avoid_aabb):
                        blocked = True
                        break
                if blocked:
                    continue
            vel = cand_vel
            break
        if vel is None:
            vel = Vector((-abs(bvec.x) - 0.5, -0.65, -0.35)).normalized() * speed

        bm = bmesh.new()
        rad, slen = rng.uniform(rad_range[0], rad_range[1]), rng.uniform(len_range[0], len_range[1])
        r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.00008, radius2=rad, depth=slen)
        bmesh.ops.rotate(bm, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(0.5 * math.pi, 3, "Y"), verts=r["verts"])
        bmesh.ops.translate(bm, vec=(0.5 * slen, 0.0, 0.0), verts=r["verts"])
        for f in bm.faces:
            f.smooth = True
        so = finish_bm(f"{name}_{i:02d}", bm, (mat,), col, parent, no_shadow=True)

        life = max(10, int(f_dur * rng.uniform(0.62, 1.0)))
        f_end = min(C.TOTAL_FRAMES, f_start + life)
        frames = sorted({1, max(1, f_start - 1), *range(f_start, f_end + 1, 2), f_end, min(C.TOTAL_FRAMES, f_end + 1)})
        prev_eu: Euler | None = None
        for fi in frames:
            vis = f_start <= fi <= f_end
            kf_vis(so, vis, fi)
            if vis:
                t = (fi - f_start) / float(C.FPS)
                pos = orig_v + vel * t + Vector((0.0, 0.0, -grav * t * t))
                v_inst = vel + Vector((0.0, 0.0, -2.0 * grav * t))
                if x_clamp is not None:
                    if pos.x > x_clamp[1]:
                        pos.x = x_clamp[1] - 0.25 * (pos.x - x_clamp[1])
                        v_inst.x = -abs(v_inst.x) * 0.25
                    pos.x = C.clamp(pos.x, x_clamp[0], x_clamp[1])
                so.location = pos
                q = v_inst.normalized().to_track_quat("X", "Z") if v_inst.length > 1e-4 else vel.normalized().to_track_quat("X", "Z")
                eu = q.to_euler("XYZ", prev_eu) if prev_eu is not None else q.to_euler("XYZ")
                prev_eu = eu.copy()
                so.rotation_euler = eu
                u = (fi - f_start) / float(max(1, life))
                so.scale = (max(0.25, 1.10 - 0.72 * u), max(0.35, 1.0 - 0.55 * u), max(0.35, 1.0 - 0.55 * u))
                so.keyframe_insert("location", frame=fi)
                so.keyframe_insert("rotation_euler", frame=fi)
                so.keyframe_insert("scale", frame=fi)
        const_vis(so)
        sparks.append(so)
    return sparks


def build_molten_droplets(
    name: str, origin: tuple[float, float, float], f_start: int, f_dur: int,
    count: int, seed: int, mat_hot: Any, mat_lead: Any, col: Any, parent: Any,
    avoid_aabb: tuple[tuple[float, float, float], tuple[float, float, float]] | None = None,
) -> list[Any]:
    """Build tight radial micro-droplets of incandescent & molten lead splashing directly off the V8 contact rim."""
    rng, drops, orig_v = random.Random(seed), [], Vector(origin)
    for i in range(count):
        ang = (2.0 * math.pi * i / max(1, count)) + rng.uniform(-0.25, 0.25)
        vel = Vector((-rng.uniform(0.18, 0.52), math.cos(ang) * rng.uniform(0.22, 0.68), math.sin(ang) * rng.uniform(0.22, 0.68)))
        if avoid_aabb is not None and _hits_aabb(orig_v + vel * 0.10, avoid_aabb):
            vel.z = -abs(vel.z)
        bm = bmesh.new()
        rad = rng.uniform(0.0005, 0.0013)
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad)
        bmesh.ops.scale(bm, vec=(rng.uniform(1.4, 2.6), 1.0, 1.0), verts=res["verts"])
        for f in bm.faces:
            f.smooth = True
        do = finish_bm(f"{name}_{i:02d}", bm, (mat_hot if i % 2 == 0 else mat_lead,), col, parent, no_shadow=True)
        f_end = min(C.TOTAL_FRAMES, f_start + f_dur)
        for fi in sorted({1, f_start - 1, f_start, f_start + 3, f_start + 6, f_end, f_end + 1}):
            vis = f_start <= fi <= f_end
            kf_vis(do, vis, fi)
            if vis:
                t = (fi - f_start) / float(C.FPS)
                do.location = orig_v + vel * t + Vector((0.0, 0.0, -1.6 * t * t))
                do.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
                do.keyframe_insert("location", frame=fi)
                do.keyframe_insert("rotation_euler", frame=fi)
        const_vis(do)
        drops.append(do)
    return drops
