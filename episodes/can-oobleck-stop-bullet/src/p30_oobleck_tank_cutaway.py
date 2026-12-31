"""p30_oobleck_tank_cutaway.py — Unified Acrylic Aquarium Tank, Localized 3D Shear-Jamming Cone & Climax Crater (<= 330L)."""
from __future__ import annotations

import math, random
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import p30_env_props_teardown as P30ENV  # type: ignore[import-not-found]
import p30_shaders_optics as P30SH  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_sets as W4SET  # type: ignore[import-not-found]


def _add_box(bm: Any, loc: Sequence[float], sz: Sequence[float], rot: Sequence[float] = (0.0, 0.0, 0.0), mi: int = 0) -> None:
    m = Matrix.Translation(loc) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*sz, 1.0))
    vs = set(bmesh.ops.create_cube(bm, size=1.0, matrix=m)["verts"])
    for f in bm.faces:
        if all(v in vs for v in f.verts):
            f.material_index = mi


def _build_bench_lock_clamps(col: Any, C: Any, m_frame: Any) -> list[Any]:
    """Two heavy anodized bench stop-clamps sliding snugly against tank base at f=518 (`EV['tank_lock']`)."""
    bz, hx, tf_end = float(C.Z_BENCH), 0.5 * float(C.TANK_W_OUT) + 0.008, int(C.STACK_DROP_FRAME)
    clamps: list[Any] = []
    for sgn, tag in ((-1.0, "L"), (1.0, "R")):
        bm = bmesh.new()
        _add_box(bm, (0.0, 0.0, 0.014), (0.022, 0.160, 0.028))
        _add_box(bm, (sgn * 0.018, 0.0, 0.006), (0.036, 0.180, 0.012))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
        ob = P30ENV.make_mesh(col, f"P30_BenchClamp_{tag}", bm, [m_frame], smooth=False)
        for fr in sorted(set(range(504, 524, 2)) | {445, 504, 518, tf_end}):
            u = C.tank_clamp_close_at(float(fr))
            x_pos = sgn * (hx + 0.011 + 0.038 * (1.0 - u))
            ob.location = Vector((x_pos, 0.0, bz)); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(445, tf_end)], total_frames=tf_end)
        clamps.append(ob)
    return clamps


def _build_relaxed_climax_oobleck(col: Any, C: Any, root: Any, m_wet: Any) -> dict[str, Any]:
    """Beat-6A/6B relaxed glossy creamy oobleck with centered TapDimple meniscus + horizontal front-face bullet collar."""
    w, wt, oh = float(C.TANK_W_OUT), float(C.TANK_WALL), float(C.Z_LIQUID_TOP - C.Z_TANK_INNER_FLOOR)
    wx, wy, z0, z1, nx, ny = w - 2.0 * wt - 0.002, float(C.TANK_D_INNER) - 0.002, wt, wt + oh, 30, 42
    bm = bmesh.new()
    top = [
        [bm.verts.new((xv, yv, z1 + 0.0018 * (max(abs(xv) / (0.5 * wx), abs(yv) / (0.5 * wy)) ** 5)))
         for iy in range(ny + 1) for yv in (-0.5 * wy + wy * (iy / float(ny)),)]
        for ix in range(nx + 1) for xv in (-0.5 * wx + wx * (ix / float(nx)),)
    ]
    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((top[ix][iy], top[ix + 1][iy], top[ix + 1][iy + 1], top[ix][iy + 1]))
    perim = [top[ix][0] for ix in range(nx)] + [top[nx][iy] for iy in range(ny)] + [top[ix][ny] for ix in range(nx, 0, -1)] + [top[0][iy] for iy in range(ny, 0, -1)]
    b_per = [bm.verts.new((vt.co.x, vt.co.y, z0)) for vt in perim]
    for i in range(len(perim)):
        j = (i + 1) % len(perim)
        bm.faces.new((b_per[i], b_per[j], perim[j], perim[i]))
    bm.faces.new(list(reversed(b_per)))
    oob_rel = P30ENV.make_mesh(col, "P30_Tank320_OobleckRelaxed", bm, [m_wet], smooth=True, parent=root)

    oob_rel.shape_key_add(name="Basis", from_mix=False)
    sk_tap = oob_rel.shape_key_add(name="TapDimple", from_mix=False)
    tx, ty = float(C.TANK_TAP_PT[0]), float(C.TANK_TAP_PT[1])
    for vb, vk in zip(oob_rel.data.vertices, sk_tap.data):
        if vb.co.z > z1 - 0.015:
            dd = math.hypot(vb.co.x - tx, vb.co.y - ty)
            dz = -0.0125 * math.exp(-((dd / 0.013) ** 2)) + 0.0038 * math.exp(-(((dd - 0.015) / 0.0075) ** 2)) + 0.0009 * math.exp(-(((dd - 0.032) / 0.015) ** 2))
            vk.co = Vector((vb.co.x, vb.co.y, vb.co.z + dz))
    for fr in sorted(set(range(1152, 1236, 3)) | {1143, C.EV["hero_tank_tap"], 1215, 1230, C.TOTAL_FRAMES}):
        sk_tap.value = C.tank_tap_depth_at(float(fr)); sk_tap.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(oob_rel.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(oob_rel, [(1143, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)

    bm_m, nu, nv, rm, tr_r = bmesh.new(), 36, 12, 0.0108, 0.0024
    ring_g = [
        [bm_m.verts.new(((rm * wob + tr_r * math.cos(b)) * math.cos(a), -tr_r * 0.75 * math.sin(b), (rm * wob + tr_r * math.cos(b)) * math.sin(a)))
         for j in range(nv) for b in (math.tau * j / nv,)]
        for i in range(nu) for a in (math.tau * i / nu,) for wob in (1.0 + 0.14 * math.sin(a * 4.0 + 0.5) + 0.08 * math.cos(a * 7.0),)
    ]
    for i in range(nu):
        for j in range(nv):
            bm_m.faces.new((ring_g[i][j], ring_g[(i + 1) % nu][j], ring_g[(i + 1) % nu][(j + 1) % nv], ring_g[i][(j + 1) % nv]))
    front_col = P30ENV.make_mesh(col, "P30_FrontBulletMeniscus", bm_m, [m_wet], smooth=True, loc=(0.0, float(C.Y_OOBLECK_FRONT) - 0.001, float(C.Z_LINE - C.Z_BENCH)), parent=root)
    SA.keyframe_visibility(front_col, [(1143, C.STACK_DROP_FRAME)], total_frames=C.STACK_DROP_FRAME)
    return {"oobleck_relaxed": oob_rel, "front_meniscus": front_col, "tap_ripples": []}


def _apply_smooth_subsurf(ob: Any, levels: int = 2) -> Any:
    """Enforce smooth shading on all polygons + Catmull-Clark SUBSURF(levels, render_levels) (ZERO flat facets!)."""
    for p in ob.data.polygons:
        p.use_smooth = True
    mod = ob.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = int(levels)
    mod.render_levels = int(levels)
    return ob


def _add_lumpy_granule(bm: Any, center: Sequence[float], rad: float, rng: random.Random, subdiv: int = 2) -> None:
    """Append a soft rounded organic ovoid cornstarch granule (~50% lower amp/roughness — ZERO pinched hex creases!)."""
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=float(rad))
    sx, sy, sz = rng.uniform(0.84, 1.20), rng.uniform(0.82, 1.24), rng.uniform(0.82, 1.18)
    p1, p2, p3 = rng.uniform(0.0, math.tau), rng.uniform(0.0, math.tau), rng.uniform(0.0, math.tau)
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    inv_r = 1.0 / max(1e-5, float(rad))
    for v in res["verts"]:
        nx, ny, nz = v.co.x * inv_r, v.co.y * inv_r, v.co.z * inv_r
        lump = 1.0 + 0.095 * math.sin(1.8 * nx + 1.5 * ny + p1) + 0.060 * math.cos(2.1 * nz - 1.6 * nx + p2) + 0.032 * math.sin(2.5 * ny + 1.9 * nz + p3)
        v.co = Vector((cx + v.co.x * sx * lump, cy + v.co.y * sy * lump, cz + v.co.z * sz * lump))


def _build_starch_cluster_burst(
    col: Any, name: str, center: Sequence[float], count: int, *, mat: Any, f_impact: int, f_end: int,
    vel_dir: Sequence[float], spread: float, size_range: tuple[float, float], seed: int,
) -> list[Any]:
    """Smooth Subsurf(2,2) rounded ovoid cornstarch micro-clusters drifting cleanly along the shear lock front."""
    rng, ctr = random.Random(int(seed)), Vector(center)
    f0, f1 = max(1, int(f_impact)), max(int(f_impact) + 2, int(f_end))
    fwd = Vector(vel_dir).normalized()
    u_ax = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    v_ax = u_ax.cross(fwd).normalized()
    kfs = sorted(set(range(f0, f1 + 1, max(3, (f1 - f0) // 10))) | {f0, min(f1, f0 + 3), f1})
    out: list[Any] = []
    for i in range(int(count)):
        rad = rng.uniform(float(size_range[0]), float(size_range[1]))
        bm = bmesh.new()
        _add_lumpy_granule(bm, (0.0, 0.0, 0.0), rad, rng, subdiv=1)
        _add_lumpy_granule(bm, (rad * rng.uniform(-0.55, 0.55), rad * rng.uniform(-0.55, 0.55), rad * rng.uniform(-0.45, 0.45)), rad * rng.uniform(0.55, 0.78), rng, subdiv=1)
        _add_lumpy_granule(bm, (rad * rng.uniform(-0.65, 0.65), rad * rng.uniform(-0.60, 0.60), rad * rng.uniform(-0.55, 0.55)), rad * rng.uniform(0.38, 0.58), rng, subdiv=1)
        ob = _apply_smooth_subsurf(P30ENV.make_mesh(col, f"{name}_{i:02d}", bm, [mat], smooth=True, loc=ctr), levels=2)
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = True
        spd = rng.uniform(0.18, 0.50)
        ang, rd = rng.uniform(0.0, math.tau), rng.uniform(0.18, 1.0) * float(spread)
        vel = (fwd * rng.uniform(0.45, 1.10) + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * rd + Vector((0.0, 0.0, rng.uniform(-0.20, 0.35)))).normalized() * spd
        p0 = ctr + Vector((rng.uniform(-0.004, 0.004), rng.uniform(-0.005, 0.006), rng.uniform(-0.008, 0.008)))
        rot0 = Vector((rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi), rng.uniform(-math.pi, math.pi)))
        w_rot = Vector((rng.uniform(-4.0, 4.0), rng.uniform(-4.0, 4.0), rng.uniform(-4.0, 4.0)))
        for fr in kfs:
            t = max(0.0, (fr - f0) / 60.0); drag = (1.0 - math.exp(-3.2 * t)) / 3.2
            ob.location = p0 + vel * drag + Vector((0.0, 0.0, -0.35 * t * t))
            ob.rotation_euler = Euler(rot0 + w_rot * t, "XYZ")
            sc = 0.45 + 0.55 * SA.smoothstep(float(f0), float(f0 + 4), float(fr))
            ob.scale = Vector((sc, sc, sc))
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("rotation_euler", frame=fr); ob.keyframe_insert("scale", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=f1 + 5)
        out.append(ob)
    return out


def _build_cutaway_slab_mesh(col: Any, C: Any, root: Any, m_cut: Any, bullet_tracker: Any, x_min: float, x_face: float, oh: float) -> Any:
    """Watertight half-tank oobleck slab with 130x56 smooth +X cutaway grid + GN concave U-trough & nose compression bulge."""
    wt, z_rel = float(C.TANK_WALL), float(C.Z_LINE - C.Z_BENCH)
    y0, y1, z0, z1, bv = -0.5 * (float(C.TANK_D_INNER) - 0.003), 0.5 * (float(C.TANK_D_INNER) - 0.003), wt, wt + oh, 0.0016
    ys = [y0 + bv + (0.146 - (y0 + bv)) * (i / 124.0) for i in range(125)] + [0.146 + (y1 - bv - 0.146) * (k / 5.0) for k in range(1, 6)]
    zs = [z0 + bv, 0.042, 0.084, 0.124, 0.150, 0.160] + [0.164 + (0.224 - 0.164) * (j / 48.0) for j in range(49)] + [z1 - bv]
    ny, nz = len(ys) - 1, len(zs) - 1
    bm = bmesh.new()
    grid = [[bm.verts.new((x_face, yv, zv)) for zv in zs] for yv in ys]
    for iy in range(ny):
        for iz in range(nz):
            f = bm.faces.new((grid[iy][iz], grid[iy + 1][iz], grid[iy + 1][iz + 1], grid[iy][iz + 1])); f.smooth = True
    perim = [grid[iy][0] for iy in range(ny)] + [grid[ny][iz] for iz in range(nz)] + [grid[iy][nz] for iy in range(ny, 0, -1)] + [grid[0][iz] for iz in range(nz, 0, -1)]
    r_bv = [bm.verts.new((x_face - bv, (y0 if vt.co.y <= y0 + bv + 1e-5 else (y1 if vt.co.y >= y1 - bv - 1e-5 else vt.co.y)), (z0 if vt.co.z <= z0 + bv + 1e-5 else (z1 if vt.co.z >= z1 - bv - 1e-5 else vt.co.z)))) for vt in perim]
    r_bk = [bm.verts.new((x_min, vb.co.y, vb.co.z)) for vb in r_bv]
    np_v = len(perim)
    for i in range(np_v):
        j = (i + 1) % np_v
        bm.faces.new((perim[i], r_bv[i], r_bv[j], perim[j])).smooth = True
        bm.faces.new((r_bv[i], r_bk[i], r_bk[j], r_bv[j])).smooth = (r_bv[i].co.y <= y0 + 1e-4 and r_bv[j].co.y <= y0 + 1e-4)
    bm.faces.new(list(reversed(r_bk))).smooth = False
    ob = P30ENV.make_mesh(col, "P30_Tank320_OobleckCutaway", bm, [m_cut], smooth=True, parent=root)
    for p in ob.data.polygons:
        p.use_smooth = (p.center.x > x_face - 0.008) or (p.center.y <= y0 + 0.001)
    P30SH.attach_cavitation_sculpt_gn(ob, bullet_tracker, x_face=x_face, z_max=z1, y_front=float(C.Y_OOBLECK_FRONT))
    return ob


def _build_localized_shear_cone_and_wake(
    col: Any, C: Any, root: Any, m_chalk: Any, m_wet: Any, f0: int, f1: int, oob_cut: Any,
) -> dict[str, Any]:
    """Smooth Subsurf(2,2) rounded entry collar + dense multi-scale ovoid cornstarch clusters (paired with sculpted U-trough!)."""
    tf, bz = int(C.TOTAL_FRAMES), float(C.Z_BENCH)
    z_rel = float(C.Z_LINE - bz)

    # 1. Smooth Subsurf(2,2) Creamy Entry Collar & Rounded Micro-Droplets at front entry (Y=Y_OOBLECK_FRONT, f=594..1142)
    bm_cr, rng_cr = bmesh.new(), random.Random(3048)
    for k in range(18):
        ang = -0.50 * math.pi + math.pi * (k / 17.0)
        rc = 0.0072 + 0.0015 * math.sin(k * 2.1)
        cx = -0.0024 + 0.0022 * abs(math.sin(ang))
        cy = 0.0008 - 0.0020 * (0.4 + 0.6 * abs(math.cos(ang)))
        _add_lumpy_granule(bm_cr, (cx, cy, rc * math.sin(ang)), rng_cr.uniform(0.0018, 0.0029), rng_cr, subdiv=2)
    for k in range(18):
        ang = -0.52 * math.pi + 1.04 * math.pi * ((k + rng_cr.uniform(-0.3, 0.3)) / 17.0)
        rc = rng_cr.uniform(0.0062, 0.0108)
        _add_lumpy_granule(bm_cr, (-0.0012 + rng_cr.uniform(-0.0012, 0.0018), rng_cr.uniform(-0.0018, 0.0020), rc * math.sin(ang)), rng_cr.uniform(0.0008, 0.0016), rng_cr, subdiv=1)
    crater = _apply_smooth_subsurf(P30ENV.make_mesh(col, "P30_CutawayEntryCrater", bm_cr, [m_wet], smooth=True, loc=(0.0, float(C.Y_OOBLECK_FRONT) + 0.001, z_rel), parent=root), levels=2)
    SA.keyframe_visibility(crater, [(f0, f1)], total_frames=tf)

    # 2. Smooth Subsurf(2,2) Multi-Scale Rounded Ovoid Cornstarch Lock Cluster Dome (34 ovoids + 56 dense micro-granules!)
    bmc, rng = bmesh.new(), random.Random(3044)
    for k in range(34):
        ang = -0.49 * math.pi + 0.98 * math.pi * ((k + rng.uniform(-0.35, 0.35)) / 33.0)
        tier = k % 3
        y_off = (0.0074 + 0.0058 * tier) + rng.uniform(-0.0016, 0.0022)
        rad_p = (0.0048 + 0.0052 * tier) * rng.uniform(0.76, 1.14)
        cx = min(0.0074, max(-0.0020, 0.0008 + 0.0028 * abs(math.sin(ang)) + 0.0009 * tier + rng.uniform(-0.0012, 0.0014)))
        g_rad = rng.uniform(0.0026, 0.0039) if k < 12 else rng.uniform(0.0017, 0.0028)
        _add_lumpy_granule(bmc, (cx, min(0.0255, max(0.0064, y_off)), rad_p * math.sin(ang)), g_rad, rng, subdiv=2)
    for k in range(56):
        ang = -0.52 * math.pi + 1.04 * math.pi * ((k + rng.uniform(-0.4, 0.4)) / 55.0)
        y_off = rng.uniform(0.0058, 0.0275)
        rad_p = rng.uniform(0.0028, 0.0175)
        cx = min(0.0080, max(0.0005, 0.0020 + 0.0024 * abs(math.sin(ang)) + rng.uniform(-0.0010, 0.0018)))
        _add_lumpy_granule(bmc, (cx, y_off, rad_p * math.sin(ang)), rng.uniform(0.00065, 0.00165), rng, subdiv=1)
    cone = _apply_smooth_subsurf(P30ENV.make_mesh(col, "P30_ShearJamCone", bmc, [m_chalk], smooth=True, loc=(0.0, float(C.Y_OOBLECK_FRONT), z_rel), parent=root), levels=2)

    for fr in sorted(set(range(f0, f1 + 1, 4)) | {f0, 608, 768, C.EV["grain_jam_crack"], 958, C.EV["bullet_stop"], 1120, f1}):
        by = C.bullet_y_at(float(fr))
        grow = C.smoothstep(608.0, 810.0, float(fr))
        lock_b = 0.14 * C.smoothstep(940.0, float(C.EV["bullet_stop"]), float(fr))
        slump = C.smoothstep(1118.0, float(f1), float(fr))
        sc_xy = max(0.14, 0.18 + 0.82 * grow + lock_b - 0.10 * slump)
        sc_z = max(0.14, sc_xy * (1.0 - 0.10 * slump))
        cone.location = Vector((0.0, by, z_rel - 0.0018 * slump))
        cone.scale = Vector((sc_xy, sc_xy, sc_z))
        cone.keyframe_insert("location", frame=fr); cone.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cone, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(cone, [(608, f1)], total_frames=tf)

    jam_shards = _build_starch_cluster_burst(col, "P30_StarchShards_Jam", (0.005, 0.022, C.Z_LINE), 16, mat=m_chalk, f_impact=C.EV["grain_jam_crack"], f_end=945, vel_dir=(0.48, 0.72, 0.18), spread=0.62, size_range=(0.0011, 0.0024), seed=304)
    stop_shards = _build_starch_cluster_burst(col, "P30_StarchShards_Stop", (0.005, C.Y_BULLET_STOP, C.Z_LINE), 14, mat=m_chalk, f_impact=C.EV["bullet_stop"], f_end=f1, vel_dir=(0.55, 0.48, 0.25), spread=0.62, size_range=(0.0010, 0.0022), seed=305)
    return {"wake": oob_cut, "entry_crater": crater, "cone": cone, "jam_shards": jam_shards, "stop_shards": stop_shards}


def build_unified_oobleck_tank_and_cutaway(
    col: Any, C: Any, mats: dict[str, Any], bullet_tracker: Any,
) -> dict[str, Any]:
    """100% Unified Clear Thick-Walled Acrylic Aquarium (f445..593, 1143..1349) + Unobstructed CNC Cutaway (f594..1142)!"""
    tf, tf_end = int(C.TOTAL_FRAMES), int(C.STACK_DROP_FRAME)
    bz, w, d, h, wt = float(C.Z_BENCH), float(C.TANK_W_OUT), float(C.TANK_D_OUT), float(C.TANK_H_OUT), float(C.TANK_WALL)
    hx, hy, f0, f1 = 0.5 * w, 0.5 * d, int(C.EV["cutaway_start"]), int(C.BEATS["5C_MICROSECOND_STOP_SILENCE"][1])
    m_acrylic, m_frame, m_crack, m_chalk = mats["acrylic"], mats["steel"], mats["crack"], mats["chalk"]
    m_silicone = P30SH.build_silicone_seam_mat("Mat_P30_AquariumSilicone")

    root = bpy.data.objects.new("P30_TankRoot", None); col.objects.link(root)
    for fr in sorted(set(range(445, 472, 2)) | {1, 445, 458, 472, 518, tf, tf_end}):
        root.location = Vector((0.0, 0.0, bz + C.tank_slide_offset_z(float(fr)))); root.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(root, "BEZIER", handle_type="AUTO_CLAMPED")

    # 1A. FULL 5-WALL CLEAR ACRYLIC TANK + SILICONE + 4-POST FRAME (f445..593 & f1143..1349 — preserved intact!)
    bmt = bmesh.new()
    for loc, sz in (
        ((0.0, 0.0, 0.5 * wt), (w, d, wt)), ((-hx + 0.5 * wt, 0.0, 0.5 * h), (wt, d, h)),
        ((hx - 0.5 * wt, 0.0, 0.5 * h), (wt, d, h)), ((0.0, -hy + 0.5 * wt, 0.5 * h), (w - 2 * wt, wt, h)),
        ((0.0, hy - 0.5 * wt, 0.5 * h), (w - 2 * wt, wt, h)),
    ):
        _add_box(bmt, loc, sz)
    bmesh.ops.bevel(bmt, geom=list(bmt.edges), offset=0.0022, segments=2, affect="EDGES", clamp_overlap=True)
    tank_ac = P30ENV.make_mesh(col, "P30_Tank320_Acrylic", bmt, [m_acrylic], smooth=False, parent=root)

    bmsil = bmesh.new()
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_box(bmsil, (sx * (hx - wt - 0.0015), sy * (hy - wt - 0.0015), 0.5 * (wt + h)), (0.0045, 0.0045, h - wt))
        _add_box(bmsil, (sx * (hx - wt - 0.0015), 0.0, wt + 0.0015), (0.0045, d - 2 * wt, 0.0045))
    for sy in (-1.0, 1.0):
        _add_box(bmsil, (0.0, sy * (hy - wt - 0.0015), wt + 0.0015), (w - 2 * wt, 0.0045, 0.0045))
    silicone = P30ENV.make_mesh(col, "P30_Tank320_SiliconeSeams", bmsil, [m_silicone], smooth=False, parent=root)

    bms = bmesh.new()
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            _add_box(bms, (sx * (hx + 0.002), sy * (hy + 0.002), 0.5 * h), (0.015, 0.015, h + 0.004))
        _add_box(bms, (sx * (hx + 0.003), 0.0, 0.012), (0.009, d + 0.014, 0.024))
    for sy in (-1.0, 1.0):
        _add_box(bms, (0.0, sy * (hy + 0.003), 0.012), (w + 0.014, 0.009, 0.024))
    for inch in range(13):
        ty = -0.5 * C.TANK_D_INNER + (inch / 12.0) * C.TANK_D_INNER
        _add_box(bms, (hx + 0.0085, ty, 0.014 if inch % 3 == 0 else 0.011), (0.0022, 0.0018, 0.014 if inch % 3 == 0 else 0.008))
    bmesh.ops.bevel(bms, geom=list(bms.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    brackets = P30ENV.make_mesh(col, "P30_Tank320_AnodizedFrame", bms, [m_frame], smooth=False, parent=root)
    for ob in (tank_ac, silicone, brackets):
        SA.keyframe_visibility(ob, [(445, f0 - 1), (f1 + 1, tf_end)], total_frames=tf_end)

    # 1B. OPEN-FACE CNC HALF-SECTION CUTAWAY SHELL (f594..1142 — ZERO +X pane/posts blocking bullet)
    x_cut = -0.0025; w_half = x_cut - (-hx); cx_h = -hx + 0.5 * w_half
    bmt_c = bmesh.new()
    for loc, sz in (
        ((cx_h, 0.0, 0.5 * wt), (w_half, d, wt)), ((-hx + 0.5 * wt, 0.0, 0.5 * h), (wt, d, h)),
        ((cx_h + 0.5 * wt, -hy + 0.5 * wt, 0.5 * h), (max(0.01, w_half - wt), wt, h)),
        ((cx_h + 0.5 * wt, hy - 0.5 * wt, 0.5 * h), (max(0.01, w_half - wt), wt, h)),
    ):
        _add_box(bmt_c, loc, sz)
    bmesh.ops.bevel(bmt_c, geom=list(bmt_c.edges), offset=0.0018, segments=2, affect="EDGES", clamp_overlap=True)
    tank_ac_cut = P30ENV.make_mesh(col, "P30_Tank320_Acrylic_Cut", bmt_c, [m_acrylic], smooth=False, parent=root)

    bms_c = bmesh.new()
    for sy in (-1.0, 1.0):
        _add_box(bms_c, (-hx - 0.002, sy * (hy + 0.002), 0.5 * h), (0.015, 0.015, h + 0.004))
        _add_box(bms_c, (cx_h, sy * (hy + 0.003), 0.012), (w_half + 0.008, 0.009, 0.024))
    _add_box(bms_c, (-hx - 0.003, 0.0, 0.012), (0.009, d + 0.014, 0.024))
    bmesh.ops.bevel(bms_c, geom=list(bms_c.edges), offset=0.0010, segments=2, affect="EDGES", clamp_overlap=True)
    brackets_cut = P30ENV.make_mesh(col, "P30_Tank320_Frame_Cut", bms_c, [m_frame], smooth=False, parent=root)
    for ob in (tank_ac_cut, brackets_cut):
        SA.keyframe_visibility(ob, [(f0, f1)], total_frames=tf_end)

    clamps = _build_bench_lock_clamps(col, C, m_frame)

    oh = float(C.Z_LIQUID_TOP - C.Z_TANK_INNER_FLOOR)
    m_wet = P30SH.build_oobleck_wet_mat("Mat_P30_OobleckTankWet", ref_obj=root, base_rgb=(0.42, 0.39, 0.34), rough=0.11, coat=0.90)
    bmo = bmesh.new()
    _add_box(bmo, (0.0, 0.0, wt + 0.5 * oh), (w - 2.0 * wt - 0.003, float(C.TANK_D_INNER) - 0.003, oh))
    bmesh.ops.bevel(bmo, geom=list(bmo.edges), offset=0.003, segments=2, affect="EDGES", clamp_overlap=True)
    oob_intact = P30ENV.make_mesh(col, "P30_Tank320_OobleckIntact", bmo, [m_wet], smooth=True, parent=root)
    SA.keyframe_visibility(oob_intact, [(445, 593)], total_frames=tf_end)

    m_cut = P30SH.build_oobleck_localized_jam_mat("Mat_P30_OobleckLocalizedJam", root, bullet_tracker, base_rgb=(0.34, 0.31, 0.265))
    crack_kfs = sorted(set(range(f0, f1 + 1, 16)) | {1, f0, 720, C.EV["grain_jam_crack"], 810, C.EV["bullet_stop"], 1118, f1, tf})
    P30SH.keyframe_oobleck_crack(m_cut, [(fr, C.oobleck_crack_at(float(fr))) for fr in crack_kfs])
    x_min, x_face = -hx + wt + 0.0015, -0.0028
    oob_cut = _build_cutaway_slab_mesh(col, C, root, m_cut, bullet_tracker, x_min, x_face, oh)
    SA.keyframe_visibility(oob_cut, [(f0, f1)], total_frames=tf_end)

    relaxed = _build_relaxed_climax_oobleck(col, C, root, m_wet)
    cone_fx = _build_localized_shear_cone_and_wake(col, C, root, m_chalk, m_wet, f0, f1, oob_cut)

    # Flush internal Fresnel acrylic fracture split at X=-0.003 so ZERO shards float in open cutaway (f=594..1142)!
    cr_l = P30ENV.build_starburst_crack(col, "P30_TankEntryCrack_L", (0.0, float(C.Y_TANK_FRONT), float(C.Z_LINE - bz)), m_crack, f_on=C.EV["tank_slam"], f_end=tf_end, radius=0.030, curve_r=0.0, side_sign=-1.0, seed=312, parent=root, wall_t=wt, x_clip=(-0.034, -0.0032), vis_windows=[(C.EV["tank_slam"], tf_end)])
    cr_r = P30ENV.build_starburst_crack(col, "P30_TankEntryCrack_R", (0.0, float(C.Y_TANK_FRONT), float(C.Z_LINE - bz)), m_crack, f_on=C.EV["tank_slam"], f_end=tf_end, radius=0.030, curve_r=0.0, side_sign=-1.0, seed=313, parent=root, wall_t=wt, x_clip=(-0.0028, 0.034), vis_windows=[(C.EV["tank_slam"], f0 - 1), (f1 + 1, tf_end)])
    slam_spall = W4SET.build_shatter_debris_burst(col, "P30_TankEntrySpall", (0.0, C.Y_TANK_FRONT, C.Z_LINE), 12, mat=m_acrylic, f_impact=C.EV["tank_slam"], f_end=612, vel_dir=(0.0, -0.75, 0.25), spread=0.72, size_range=(0.003, 0.009), seed=303)
    return {
        "root": root, "acrylic": tank_ac, "acrylic_cut": tank_ac_cut, "silicone": silicone,
        "brackets": brackets, "brackets_cut": brackets_cut, "clamps": clamps,
        "oobleck_intact": oob_intact, "oobleck_cutaway": oob_cut, **relaxed, **cone_fx,
        "entry_crack": (cr_l, cr_r), "slam_spall": slam_spall, "mat_cut": m_cut, "mat_wet": m_wet,
    }
