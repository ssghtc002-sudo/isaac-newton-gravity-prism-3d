"""p30_water_dish_fx.py — Act-1 Crystal Water Cylinder + Impact Cavitation/Spray & Beat-2 Shallow Oobleck Dish (<= 260L)."""
from __future__ import annotations

import math, random
from typing import Any, Sequence

import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import p30_shaders_optics as P30SH  # type: ignore[import-not-found]
import studio_animation as SA  # type: ignore[import-not-found]
import studio_wave4_sets as W4SET  # type: ignore[import-not-found]


def build_starburst_crack(
    col: Any, name: str, loc: Sequence[float], mat: Any, make_mesh_fn: Any, *,
    f_on: int, f_end: int, radius: float = 0.032, curve_r: float = 0.0, side_sign: float = -1.0, seed: int = 30,
    parent: Any = None, wall_t: float = 0.0048, x_clip: tuple[float, float] | None = None,
    vis_windows: list[tuple[int, int]] | None = None,
) -> Any:
    """Flush refracting internal glass-crack cleavage shards staying strictly inside wall thickness (ZERO air protrusion!)."""
    rng, bm = random.Random(int(seed)), bmesh.new()
    r_mid = max(0.010, float(curve_r) - 0.42 * float(wall_t)) if curve_r > 0.0 else 0.0
    in_dir = -float(side_sign)  # +Y for front (-Y) wall, -Y for back (+Y) wall — strictly INTO glass!
    y_in0, y_in1 = 0.22 * float(wall_t), 0.72 * float(wall_t)

    def _pt_in_wall(px: float, pz: float, depth_frac: float = 0.42) -> Vector:
        if curve_r > 0.0:
            rr_w = max(0.008, float(curve_r) - depth_frac * float(wall_t))
            px_c = max(-rr_w * 0.88, min(rr_w * 0.88, px))
            py = in_dir * (float(curve_r) - math.sqrt(max(1e-6, rr_w * rr_w - px_c * px_c)))
            return Vector((px_c, py, pz))
        return Vector((px, in_dir * (y_in0 + (y_in1 - y_in0) * depth_frac), pz))

    def _in_clip(px: float) -> bool:
        return True if x_clip is None else (x_clip[0] <= px <= x_clip[1])

    n_rays = 13
    for i in range(n_rays):
        ang = (math.tau * i / float(n_rays)) + rng.uniform(-0.16, 0.16)
        r_max = min(float(radius) * rng.uniform(0.55, 1.00), (r_mid * 0.62) if curve_r > 0.0 else float(radius))
        pts: list[tuple[Vector, float]] = []
        for s in range(7):
            u = s / 6.0
            rr = 0.0034 + (r_max - 0.0034) * u
            jag = ang + (0.0 if s == 0 else rng.uniform(-0.08, 0.08) * u)
            px, pz = rr * math.cos(jag), rr * math.sin(jag)
            if not _in_clip(px):
                continue
            pts.append((_pt_in_wall(px, pz, 0.28 + 0.18 * (s % 2)), u))
        for (p0, u0), (p1, u1) in zip(pts, pts[1:]):
            d = p1 - p0
            if d.length < 1e-6:
                continue
            w0, w1 = 0.00024 * (1.0 - 0.72 * u0), 0.00024 * (1.0 - 0.72 * u1)
            side = d.cross(Vector((0.0, 1.0, 0.0))).normalized()
            dp = Vector((0.0, in_dir * min(0.0022, 0.42 * float(wall_t)) * (1.0 - 0.55 * u0), 0.0))
            v0, v1 = bm.verts.new(p0 - side * w0), bm.verts.new(p0 + side * w0)
            v2, v3 = bm.verts.new(p1 + side * w1), bm.verts.new(p1 - side * w1)
            v4, v5 = bm.verts.new(p0 + dp - side * (w0 * 0.4)), bm.verts.new(p1 + dp - side * (w1 * 0.4))
            bm.faces.new((v0, v1, v2, v3))
            bm.faces.new((v0, v3, v5, v4))
    # Subtle irregular short tangential micro-cleavage chips near bore center (ZERO cartoony spiderweb bullseye rings!)
    for i in range(9):
        rc = rng.uniform(0.0052, min(0.0155, float(radius) * 0.50))
        a0 = rng.uniform(0.0, math.tau)
        da = rng.uniform(0.28, 0.58)
        p0x, p0z = rc * math.cos(a0), rc * math.sin(a0)
        p1x, p1z = rc * math.cos(a0 + da), rc * math.sin(a0 + da)
        if not (_in_clip(p0x) and _in_clip(p1x)):
            continue
        p0, p1 = _pt_in_wall(p0x, p0z, 0.36), _pt_in_wall(p1x, p1z, 0.56)
        side = (p1 - p0).cross(Vector((0.0, 1.0, 0.0))).normalized() * 0.00014
        dp = Vector((0.0, in_dir * min(0.0014, 0.28 * float(wall_t)), 0.0))
        v0, v1, v2, v3 = bm.verts.new(p0 - side), bm.verts.new(p0 + side), bm.verts.new(p1 + side), bm.verts.new(p1 - side)
        v4, v5 = bm.verts.new(p0 + dp), bm.verts.new(p1 + dp)
        bm.faces.new((v0, v1, v2, v3)); bm.faces.new((v0, v3, v5, v4))
    ob = make_mesh_fn(col, name, bm, [mat], smooth=False, loc=loc, parent=parent)
    ob.visible_shadow = False
    for fr, sc in ((f_on, 0.45), (min(f_end, f_on + 2), 0.82), (min(f_end, f_on + 4), 1.0), (f_end, 1.0)):
        sy = (sc * sc) if curve_r > 0.0 else 1.0  # Quadratic Y keeps curved shard flush inside cylinder during growth!
        ob.scale = Vector((sc, sy, sc)); ob.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
    wins = vis_windows if vis_windows is not None else [(f_on, f_end)]
    SA.keyframe_visibility(ob, wins, total_frames=max(f_end + 5, 1349))
    return ob


def _build_water_spray_tendrils(col: Any, C: Any, m_water: Any, make_mesh_fn: Any) -> list[Any]:
    """Closed 8-seg tapered liquid splash tendrils + smooth water droplets erupting coherently along +Y."""
    f_imp, f_end, fps = int(C.EV["water_splash"]), 182, float(C.FPS)
    orig, rng, objs = Vector((0.0, C.Y_JAR_BACK + 0.004, C.Z_LINE)), random.Random(3088), []
    kfs = sorted(set(range(f_imp, f_end + 1, 3)) | {f_imp, f_imp + 1, f_imp + 2, f_end})
    for i in range(12):
        ang = (math.tau * i / 12.0) + rng.uniform(-0.22, 0.22)
        spr = rng.uniform(0.18, 0.56)
        vdir = Vector((math.cos(ang) * spr, 1.0, math.sin(ang) * spr + 0.14)).normalized()
        spd = rng.uniform(1.65, 3.10)
        bm, n_r, n_s = bmesh.new(), 9, 8
        length, r0 = rng.uniform(0.036, 0.078), rng.uniform(0.0024, 0.0044)
        rings = []
        for ir in range(n_r):
            u = ir / float(n_r - 1)
            rr = max(0.0005, r0 * (1.0 - 0.72 * u) * (1.0 + 0.22 * math.sin(u * math.tau * 1.5)))
            cx = 0.0028 * math.sin(u * math.pi * 1.6 + i)
            rings.append([bm.verts.new((cx + rr * math.cos(math.tau * k / n_s), length * u, rr * math.sin(math.tau * k / n_s))) for k in range(n_s)])
        for ir in range(n_r - 1):
            for k in range(n_s):
                bm.faces.new((rings[ir][k], rings[ir][(k + 1) % n_s], rings[ir + 1][(k + 1) % n_s], rings[ir + 1][k]))
        bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
        ob = make_mesh_fn(col, f"P30_WaterTendril_{i:02d}", bm, [m_water], smooth=True, loc=orig)
        ob.rotation_mode = "QUATERNION"; ob.visible_shadow = False
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = True
        for fr in kfs:
            t = max(0.0, (fr - f_imp) / fps); drag = (1.0 - math.exp(-1.9 * t)) / 1.9
            p = orig + vdir * (spd * drag) + Vector((0.0, 0.0, -4.905 * t * t)); p.z = max(C.Z_BENCH + 0.005, p.z)
            vc = vdir * (spd * math.exp(-1.9 * t)) + Vector((0.0, 0.0, -9.81 * t))
            sc_y = 0.22 + 1.15 * SA.smoothstep(float(f_imp), float(f_imp + 12), float(fr))
            sc_r = max(0.30, 1.0 - 0.55 * t)
            ob.location, ob.scale = p, Vector((sc_r, sc_y, sc_r))
            ob.rotation_quaternion = Vector((0.0, 1.0, 0.0)).rotation_difference(vc.normalized() if vc.length > 1e-4 else vdir)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f_imp, f_end)], total_frames=C.TOTAL_FRAMES)
        objs.append(ob)
    for i in range(24):
        is_back = (i < 6)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rng.uniform(0.0024, 0.0066))
        ob = make_mesh_fn(col, f"P30_WaterDrop_{i:02d}", bm, [m_water], smooth=True, loc=orig)
        ob.rotation_mode = "QUATERNION"; ob.visible_shadow = False
        f0 = C.EV["water_tank_hit"] if is_back else f_imp
        p_st = Vector((0.0, C.Y_JAR_FRONT - 0.005, C.Z_LINE)) if is_back else orig
        ang, spr = rng.uniform(0.0, math.tau), rng.uniform(0.15, 0.72)
        vd = Vector((math.cos(ang) * spr, -0.85 if is_back else 1.0, math.sin(ang) * spr + 0.22)).normalized()
        spd = rng.uniform(1.3, 3.2)
        for fr in sorted(set(range(f0, f_end + 1, 3)) | {f0, f_end}):
            t = max(0.0, (fr - f0) / fps); drag = (1.0 - math.exp(-1.6 * t)) / 1.6
            p = p_st + vd * (spd * drag) + Vector((0.0, 0.0, -4.905 * t * t)); p.z = max(C.Z_BENCH + 0.004, p.z)
            vc = vd * (spd * math.exp(-1.6 * t)) + Vector((0.0, 0.0, -9.81 * t))
            ob.location, ob.scale = p, Vector((0.82, 1.55, 0.82))
            ob.rotation_quaternion = Vector((0.0, 1.0, 0.0)).rotation_difference(vc.normalized() if vc.length > 1e-4 else vd)
            ob.keyframe_insert("location", frame=fr); ob.keyframe_insert("scale", frame=fr); ob.keyframe_insert("rotation_quaternion", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(f0, f_end)], total_frames=C.TOTAL_FRAMES)
        objs.append(ob)
    return objs


def build_act1_water_jar(col: Any, C: Any, mats: dict[str, Any], helpers: tuple[Any, Any, Any]) -> dict[str, Any]:
    """Act-1 crystal-clear 64-seg borosilicate cylinder + capillary meniscus + cavitation bubbles + spray (f1..182 ONLY!)."""
    make_mesh_fn, lathe_fn, wall_fn = helpers
    m_glass, m_water, m_cav, m_crack = mats["glass"], mats["water"], mats["cav"], mats["crack"]
    bz, tf, r, h, w = float(C.Z_BENCH), int(C.TOTAL_FRAMES), float(C.JAR_RAD), float(C.JAR_H), float(C.JAR_WALL)
    z_base = w + 0.005
    prof_j = (
        [(0.012, 0.0), (r - 0.004, 0.0), (r - 0.001, 0.0015)]
        + wall_fn(r, 0.003, h - 0.004, n=10)
        + [(r + 0.0016, h - 0.001), (r - 0.5 * w, h + 0.0005), (r - w, h - 0.001)]
        + list(reversed(wall_fn(r - w, z_base + 0.002, h - 0.004, n=10)))
        + [(r - w - 0.003, z_base), (0.012, z_base)]
    )
    bmj = bmesh.new(); lathe_fn(bmj, prof_j, segs=64)
    jar = make_mesh_fn(col, "P30_Act1_WaterJar", bmj, [m_glass], smooth=True, loc=(0.0, 0.0, bz))

    rw, zw0, zw1 = r - w + 0.0003, z_base - 0.0002, h - 0.024
    prof_w = (
        [(0.010, zw0), (rw - 0.002, zw0)]
        + wall_fn(rw, zw0 + 0.002, zw1 + 0.0035, n=8)
        + [(rw - 0.0035, zw1 + 0.0012), (rw - 0.011, zw1), (0.028, zw1), (0.010, zw1)]
    )
    bmw = bmesh.new(); lathe_fn(bmw, prof_w, segs=64)
    wat = make_mesh_fn(col, "P30_Act1_WaterVolume", bmw, [m_water], smooth=True, loc=(0.0, 0.0, bz))
    for ob in (jar, wat):
        SA.keyframe_visibility(ob, [(1, 182)], total_frames=tf)

    cr_in = build_starburst_crack(col, "P30_JarEntryCrack", (0.0, C.Y_JAR_FRONT, C.Z_LINE), m_crack, make_mesh_fn, f_on=C.EV["water_tank_hit"], f_end=182, radius=0.028, curve_r=r, side_sign=-1.0, seed=310, wall_t=w)
    cr_ex = build_starburst_crack(col, "P30_JarExitCrack", (0.0, C.Y_JAR_BACK, C.Z_LINE), m_crack, make_mesh_fn, f_on=C.EV["water_splash"], f_end=182, radius=0.032, curve_r=r, side_sign=1.0, seed=311, wall_t=w)

    bm_c, n_u, n_v = bmesh.new(), 18, 28
    L_cav = float(C.Y_JAR_BACK - C.Y_JAR_FRONT) - 0.004
    c_rings = []
    for iu in range(n_u):
        u = iu / float(n_u - 1)
        rc = 0.0045 + 0.0145 * math.sin(math.pi * (u ** 0.72)) + 0.0022 * math.sin(u * math.tau * 3.0)
        c_rings.append([bm_c.verts.new((rc * (1.0 + 0.14 * math.sin(k * 3.0 + u * 8.0)) * math.cos(math.tau * k / n_v), L_cav * u, rc * (1.0 + 0.12 * math.cos(k * 2.0 - u * 6.0)) * math.sin(math.tau * k / n_v))) for k in range(n_v)])
    for iu in range(n_u - 1):
        for k in range(n_v):
            bm_c.faces.new((c_rings[iu][k], c_rings[iu][(k + 1) % n_v], c_rings[iu + 1][(k + 1) % n_v], c_rings[iu + 1][k]))
    bm_c.faces.new(list(reversed(c_rings[0]))); bm_c.faces.new(c_rings[-1])
    cav = make_mesh_fn(col, "P30_WaterCavitationTunnel", bm_c, [m_cav], smooth=True, loc=(0.0, C.Y_JAR_FRONT + 0.002, C.Z_LINE))
    cav.visible_shadow = False
    for fr in sorted(set(range(C.EV["water_tank_hit"], 183, 3)) | {C.EV["water_tank_hit"], C.EV["water_splash"], 136, 182}):
        by = C.bullet_y_at(float(fr))
        sy = max(0.06, min(1.0, (by - C.Y_JAR_FRONT) / max(1e-4, L_cav)))
        sr = 0.30 + 0.85 * SA.smoothstep(float(C.EV["water_tank_hit"]), 138.0, float(fr)) * (1.0 - 0.18 * SA.smoothstep(145.0, 182.0, float(fr)))
        cav.scale = Vector((sr, sy, sr)); cav.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(cav, "BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(cav, [(C.EV["water_tank_hit"], 182)], total_frames=tf)

    # Dynamic rising clear cavitation micro-bubbles inside the crystal water column (f=98..182)
    rng_b, bubbles = random.Random(3099), []
    for bi in range(16):
        bmb = bmesh.new(); bmesh.ops.create_icosphere(bmb, subdivisions=2, radius=rng_b.uniform(0.0018, 0.0046))
        ob_b = make_mesh_fn(col, f"P30_CavBubble_{bi:02d}", bmb, [m_cav], smooth=True, loc=(0.0, 0.0, C.Z_LINE))
        ob_b.visible_shadow = False
        f0_b = C.EV["water_tank_hit"] + 2 + (bi % 14)
        bx0 = rng_b.uniform(-0.022, 0.022)
        by0 = C.Y_JAR_FRONT + 0.012 + (L_cav - 0.024) * (bi / 15.0)
        bz0 = C.Z_LINE + rng_b.uniform(-0.018, 0.018)
        for fr in (f0_b, min(182, f0_b + 30), 182):
            dt = max(0.0, (fr - f0_b) / float(C.FPS))
            ob_b.location = Vector((bx0 + 0.004 * math.sin(dt * 9.0 + bi), by0 + 0.018 * dt, min(bz + zw1 - 0.006, bz0 + 0.036 * dt)))
            ob_b.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob_b, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob_b, [(f0_b, 182)], total_frames=tf)
        bubbles.append(ob_b)

    g_spall = W4SET.build_shatter_debris_burst(col, "P30_JarGlassSpall", (0.0, C.Y_JAR_FRONT, C.Z_LINE), 14, mat=m_glass, f_impact=C.EV["water_tank_hit"], f_end=182, vel_dir=(0.0, 0.78, 0.24), spread=0.88, size_range=(0.003, 0.011), seed=301)
    spray = _build_water_spray_tendrils(col, C, m_water, make_mesh_fn)
    return {"jar": jar, "water": wat, "cracks": (cr_in, cr_ex), "cavitation": cav, "bubbles": bubbles, "spall": g_spall, "splash": spray}


def build_beat2_oobleck_dish(col: Any, C: Any, m_glass: Any, helpers: tuple[Any, Any, Any]) -> dict[str, Any]:
    """Beat-2 shallow borosilicate lab dish + high-res sculpted fluid meniscus dimple & viscous pull (ZERO flat bullseye rings!)."""
    make_mesh_fn, lathe_fn, wall_fn = helpers
    tf, pos, r, h, w = int(C.TOTAL_FRAMES), C.DISH_POS, float(C.DISH_RAD), float(C.DISH_H), float(C.DISH_WALL)
    root = bpy.data.objects.new("P30_DishRoot", None); root.location = Vector(pos); col.objects.link(root)
    m_wet = P30SH.build_oobleck_wet_mat("Mat_P30_OobleckDishWet", ref_obj=root, base_rgb=(0.40, 0.37, 0.32), rough=0.10, coat=0.95)

    prof_d = (
        [(0.015, 0.0), (r - 0.005, 0.0), (r - 0.001, 0.002)]
        + wall_fn(r, 0.004, h - 0.003, n=6)
        + [(r + 0.0014, h - 0.001), (r - 0.5 * w, h + 0.0005), (r - w, h - 0.001)]
        + list(reversed(wall_fn(r - w, 0.007, h - 0.003, n=6)))
        + [(r - w - 0.004, 0.006), (0.015, 0.006)]
    )
    bmb = bmesh.new(); lathe_fn(bmb, prof_d, segs=64)
    bowl = make_mesh_fn(col, "P30_OobleckDishGlass", bmb, [m_glass], smooth=True, parent=root)

    rl, zl0, zl1 = r - w + 0.0002, 0.0062, float(C.DISH_LIQUID_Z - C.Z_BENCH)
    bmo, segs, n_rad = bmesh.new(), 64, 32
    bot_r = [bmo.verts.new((rl * math.cos(math.tau * i / segs), rl * math.sin(math.tau * i / segs), zl0)) for i in range(segs)]
    side_m = [bmo.verts.new((rl * math.cos(math.tau * i / segs), rl * math.sin(math.tau * i / segs), 0.5 * (zl0 + zl1))) for i in range(segs)]
    top_rings = []
    for ir in range(1, n_rad + 1):
        u_r = ir / float(n_rad)
        rr = rl * (u_r ** 1.55)  # Dense ~1.2mm ring spacing around central finger meniscus!
        men = 0.0018 * (u_r ** 5)
        top_rings.append([bmo.verts.new((rr * math.cos(math.tau * i / segs), rr * math.sin(math.tau * i / segs), zl1 + men)) for i in range(segs)])
    v_bc, v_tc = bmo.verts.new((0.0, 0.0, zl0)), bmo.verts.new((0.0, 0.0, zl1))
    for i in range(segs):
        j = (i + 1) % segs
        bmo.faces.new((bot_r[j], bot_r[i], v_bc))
        bmo.faces.new((bot_r[i], bot_r[j], side_m[j], side_m[i]))
        bmo.faces.new((side_m[i], side_m[j], top_rings[-1][j], top_rings[-1][i]))
        bmo.faces.new((top_rings[0][i], top_rings[0][j], v_tc))
    for r0, r1 in zip(top_rings, top_rings[1:]):
        for i in range(segs):
            bmo.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    liq = make_mesh_fn(col, "P30_OobleckDishCream", bmo, [m_wet], smooth=True, parent=root)

    liq.shape_key_add(name="Basis", from_mix=False)
    sk_dip = liq.shape_key_add(name="DipDimple", from_mix=False)
    sk_pull = liq.shape_key_add(name="PullMeniscus", from_mix=False)
    dx_c, dy_c = float(C.DISH_DIP_PT[0] - pos[0]), float(C.DISH_DIP_PT[1] - pos[1])
    for v_b, v_k, v_p in zip(liq.data.vertices, sk_dip.data, sk_pull.data):
        if v_b.co.z > zl1 - 0.004:
            rx, ry = v_b.co.x - dx_c, v_b.co.y - dy_c
            dd = math.hypot(rx, ry)
            ang = math.atan2(ry, rx)
            # Deep physical fluid funnel + raised glossy capillary collar + subtle asymmetric viscous swell (zero hard bullseye!)
            dz = (
                -0.0145 * math.exp(-((dd / 0.0125) ** 2))
                + 0.0046 * math.exp(-(((dd - 0.0138) / 0.0062) ** 2))
                + 0.0011 * (0.6 + 0.4 * math.cos(3.0 * ang + 0.7)) * math.exp(-(((dd - 0.028) / 0.016) ** 2))
            )
            v_k.co = Vector((v_b.co.x, v_b.co.y, v_b.co.z + dz))
            # Viscous peak clinging upward as finger withdraws slowly (f=314..346)
            dz_p = 0.0088 * math.exp(-((dd / 0.0105) ** 2)) - 0.0020 * math.exp(-(((dd - 0.018) / 0.009) ** 2))
            v_p.co = Vector((v_b.co.x, v_b.co.y, v_b.co.z + dz_p))
    for fr in sorted(set(range(194, 356, 3)) | {183, 204, 260, 314, 320, 330, 344, 376}):
        sk_dip.value = C.dip_depth_at(float(fr)); sk_dip.keyframe_insert("value", frame=fr)
        pull_v = C.smoothstep(314.0, 326.0, float(fr)) * (1.0 - C.smoothstep(330.0, 348.0, float(fr)))
        sk_pull.value = pull_v; sk_pull.keyframe_insert("value", frame=fr)
    SA.set_fcurve_interp(liq.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    for ob in (bowl, liq):
        SA.keyframe_visibility(ob, [(183, 376)], total_frames=tf)
    return {"root": root, "bowl": bowl, "liquid": liq, "ripples": []}
