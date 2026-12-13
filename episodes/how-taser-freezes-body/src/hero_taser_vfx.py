"""hero_taser_vfx.py — V2.1 Organic Fractal Lightning, Shoulder/Chest Beat4 Arcs, Micro-Spark Droplets & Wispy Smoke."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C


def _det_rand(seed: int) -> float:
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return (x - math.floor(x)) * 2.0 - 1.0


def _chest_front_y(x: float, z: float, proud: float = 0.008) -> float:
    """Contoured anterior jacket/chest surface in `pivot_root` local coords so arcs hug chest & shoulders."""
    y_ctr = -0.138 + 0.36 * ((z - 1.24) ** 2) + (0.65 * ((z - 1.34) ** 2) if z > 1.34 else 0.0)
    return y_ctr + 1.85 * (x * x) - proud


def _fractal_surface_pts(
    p0: Vector, p1: Vector, depth: int, jitter: float, seed: int, hug_surface: bool = True, proud: float = 0.009,
) -> list[Vector]:
    """Recursive midpoint-displacement organic jagged lightning curve hugging torso/shoulder surface."""
    pts, step_j = [p0.copy(), p1.copy()], jitter
    seg_dir = (p1 - p0).normalized() if (p1 - p0).length > 1e-6 else Vector((0.0, 0.0, -1.0))
    perp_xz = Vector((-seg_dir.z, 0.0, seg_dir.x))
    if perp_xz.length < 1e-4: perp_xz = Vector((1.0, 0.0, 0.0))
    else: perp_xz.normalize()
    for lvl in range(depth):
        nxt = [pts[0]]
        for i in range(len(pts) - 1):
            mid = (pts[i] + pts[i + 1]) * 0.5
            k = seed * 997 + lvl * 137 + i * 41
            off = perp_xz * (_det_rand(k) * step_j) + Vector((_det_rand(k + 19) * step_j * 0.25, -abs(_det_rand(k + 11)) * step_j * 0.26, _det_rand(k + 29) * step_j * 0.22))
            cand = mid + off
            if hug_surface:
                y_surf = _chest_front_y(cand.x, cand.z, proud=proud)
                cand.y = min(cand.y, y_surf) if abs(cand.x) < 0.26 else (y_surf + 0.014 * max(0.0, abs(cand.x) - 0.26))
            nxt.append(cand); nxt.append(pts[i + 1])
        pts, step_j = nxt, step_j * 0.55
    return pts


def _make_poly_bolt(
    name: str, pts: list[Vector], radius_m: float, mat: Any, col: Any, parent: Any, taper: bool = False,
) -> Any:
    """Build razor-sharp jagged `POLY` lightning filament."""
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", float(radius_m), 3
    cu.materials.append(mat)
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    n_last = max(1, len(pts) - 1)
    for i, p in enumerate(pts):
        u = float(i) / float(n_last)
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
        sp.points[i].radius = max(0.06, 1.0 - 0.92 * (u ** 0.85)) if taper else (0.76 + 0.30 * math.sin(math.pi * u))
    obj = bpy.data.objects.new(name, cu); obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_fractal_lightning_bolt(
    tag: str, p_up: Vector, p_lo: Vector, seed: int, core_r: float, sheath_r: float,
    jitter: float, n_forks: int, core_mat: Any, sheath_mat: Any, col: Any, parent: Any,
    wins: list[tuple[int, int]], arm_reach: bool = False,
) -> list[Any]:
    """Build organic fractal jagged lightning bolt (thin core + feathered corona + irregular acute forks)."""
    # Add organic curved bend midpoint so bolts meander naturally instead of running like straight vertical ladders
    bend_x = _det_rand(seed * 13 + 7) * 0.036
    bend_z = 0.5 * (p_up.z + p_lo.z) + _det_rand(seed * 17 + 3) * 0.040
    p_mid = Vector((0.5 * (p_up.x + p_lo.x) + bend_x, _chest_front_y(bend_x, bend_z, proud=0.011), bend_z))
    pts_top = _fractal_surface_pts(p_up, p_mid, depth=4, jitter=jitter, seed=seed)
    pts_bot = _fractal_surface_pts(p_mid, p_lo, depth=4, jitter=jitter, seed=seed + 53)
    main_pts = pts_top + pts_bot[1:]

    created = [
        _make_poly_bolt(f"{tag}_Core", main_pts, core_r, core_mat, col, parent, taper=False),
        _make_poly_bolt(f"{tag}_Sheath", main_pts, sheath_r, sheath_mat, col, parent, taper=False),
    ]
    n_m = len(main_pts)
    for fi in range(n_forks):
        # Non-uniform irregular split placement + natural acute downward/diagonal lightning angles (ZERO 90-deg centipede!)
        frac = C.clamp(0.12 + 0.76 * (0.5 + 0.5 * _det_rand(seed * 31 + fi * 43)), 0.08, 0.90)
        idx = max(2, min(n_m - 3, int(frac * (n_m - 1))))
        root_p = main_pts[idx]
        sgn = -1.0 if (_det_rand(seed * 19 + fi * 67) < 0.0) else 1.0
        z_dir = 1.0 if (arm_reach and fi < 2) else (-1.0 if (_det_rand(seed * 23 + fi * 17) < 0.72) else 1.0)
        ang_deg = 22.0 + 34.0 * abs(_det_rand(seed * 41 + fi * 29))  # 22..56 deg acute branching from vertical
        length = (0.095 + 0.095 * abs(_det_rand(seed * 59 + fi * 13))) if (arm_reach and fi < 2) else (0.048 + 0.068 * abs(_det_rand(seed * 59 + fi * 13)))
        dx = sgn * length * math.sin(math.radians(ang_deg))
        dz = z_dir * length * math.cos(math.radians(ang_deg))
        end_x, end_z = C.clamp(root_p.x + dx, -0.27, 0.27), C.clamp(root_p.z + dz, 0.98, 1.50)
        end_p = Vector((end_x, _chest_front_y(end_x, end_z, proud=0.008), end_z))
        f_pts = _fractal_surface_pts(root_p, end_p, depth=3, jitter=jitter * 0.45, seed=seed * 29 + fi * 71, proud=0.008)
        f_cr = C.clamp(core_r * (0.42 + 0.16 * abs(_det_rand(seed + fi * 11))), 0.00032, 0.00072)
        f_sr = f_cr * 4.0
        created.append(_make_poly_bolt(f"{tag}_Fork{fi}_Core", f_pts, f_cr, core_mat, col, parent, taper=True))
        created.append(_make_poly_bolt(f"{tag}_Fork{fi}_Sheath", f_pts, f_sr, sheath_mat, col, parent, taper=True))
        if len(f_pts) > 4 and (fi % 2 == 0):
            sr = f_pts[max(2, len(f_pts) // 2)]
            sub_ang = ang_deg + (16.0 if _det_rand(seed + fi * 83) > 0 else -18.0)
            sub_l = length * (0.38 + 0.20 * abs(_det_rand(seed + fi * 97)))
            sx = C.clamp(sr.x + sgn * sub_l * math.sin(math.radians(sub_ang)), -0.28, 0.28)
            sz = C.clamp(sr.z + z_dir * sub_l * math.cos(math.radians(sub_ang)), 0.96, 1.50)
            sf_pts = _fractal_surface_pts(sr, Vector((sx, _chest_front_y(sx, sz, proud=0.007), sz)), depth=2, jitter=jitter * 0.25, seed=seed * 37 + fi * 53, proud=0.007)
            created.append(_make_poly_bolt(f"{tag}_Sub{fi}_Core", sf_pts, max(0.00028, f_cr * 0.65), core_mat, col, parent, taper=True))
            created.append(_make_poly_bolt(f"{tag}_Sub{fi}_Sheath", sf_pts, max(0.0011, f_sr * 0.65), sheath_mat, col, parent, taper=True))
    for o in created:
        SA.keyframe_visibility(o, wins, total_frames=C.TOTAL_FRAMES)
    return created


def _exact_wire_local_pt(key: str, u: float, f: float) -> Vector:
    """Evaluate exact Beat-2 standing `Taser_Wire` catenary point in `pivot_root` local coords."""
    p0 = Vector((0.0, 0.060 - C.DUMMY_STAND_Y, C.MUZZLE_Z + (0.014 if key == "upper" else -0.014)))
    hit = C.DART_UPPER_HIT if key == "upper" else C.DART_LOWER_HIT
    pt = p0.lerp(Vector((hit[0], hit[1] - C.DUMMY_STAND_Y - 0.012, hit[2])), u)
    pt.z -= C.wire_sag_m(f) * 4.0 * u * (1.0 - u)
    return pt


def _build_wire_catenary_microsparks(
    pivot_root: Any, col: Any, mats: dict[str, Any], b2_wins: list[tuple[int, int]],
) -> list[Any]:
    """Subtle Beat-2 ONLY crackling micro-sparks near dart-wire junction (STRICTLY OFF in Beat 4 -> ZERO sky beams!)."""
    out: list[Any] = []
    specs = (
        ("50kV", 495.0, [(420, 726)], mats["arc_50kv_core"], mats["arc_50kv"], 0.00038, 0.0015, 610),
        ("19Hz", 836.0, b2_wins, mats["pulse_19hz_core"], mats["pulse_19hz"], 0.00034, 0.0014, 730),
    )
    for mode, ref_f, wins, cmat, smat, cr, sr, s0 in specs:
        for w_idx, key in enumerate(("upper", "lower")):
            pts: list[Vector] = []
            for i in range(19):
                u, env, k = 0.90 + 0.10 * (i / 18.0), math.sin(math.pi * (i / 18.0)), s0 + w_idx * 101 + i * 23
                pts.append(_exact_wire_local_pt(key, u, ref_f) + Vector((_det_rand(k) * 0.0016 * env, _det_rand(k + 7) * 0.0008 * env, _det_rand(k + 13) * 0.0016 * env)))
            for o in (_make_poly_bolt(f"WireSpark_{mode}_{key}_Core", pts, cr, cmat, col, pivot_root), _make_poly_bolt(f"WireSpark_{mode}_{key}_Sheath", pts, sr, smat, col, pivot_root)):
                SA.keyframe_visibility(o, wins, total_frames=C.TOTAL_FRAMES); out.append(o)
    return out


def _build_scorch_smoke_wisp(
    name: str, hub: Any, col: Any, mat: Any, seed: int, height_m: float, rad0: float, rad1: float,
) -> Any:
    """Ultra-wispy curling scorch smoke plume counter-rotated to always drift upward in World +Z (ZERO cotton-worms!)."""
    bm, n_ring, n_seg, rings = bmesh.new(), 20, 28, []
    for ir in range(n_ring + 1):
        u = float(ir) / float(n_ring); z = height_m * u
        cx, cy = 0.014 * (u ** 1.35) * math.sin(u * 5.6 + seed), -0.006 - 0.016 * (u ** 1.15) + 0.007 * math.cos(u * 4.8 + seed)
        rad, ring = rad0 + (rad1 - rad0) * (u ** 0.78), []
        for k in range(n_seg):
            th = (k / float(n_seg)) * math.tau
            billow = 0.52 * math.sin(th * 3.0 + u * 9.5 + seed) + 0.34 * math.cos(th * 5.0 - u * 13.0 + seed)
            rr = max(0.0010, rad * (1.0 + 0.32 * u * billow))
            ring.append(bm.verts.new((cx + rr * math.cos(th), cy + rr * math.sin(th), z)))
        rings.append(ring)
    for ir in range(n_ring):
        for k in range(n_seg):
            kn = (k + 1) % n_seg; bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])).smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh"); me.materials.append(mat); bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me); obj.parent, obj.visible_shadow = hub, False; col.objects.link(obj)
    SA.keyframe_visibility(obj, [(430, 924), (1402, 1680)], total_frames=C.TOTAL_FRAMES)
    for f in (430, 495, 680, 836, 924, 1402, 1486, 1525, 1566, 1595, 1640, 1680):
        ff = float(f); grow = C.smoothstep(430.0, 520.0, ff) if f <= 924 else (0.75 * (1.0 - 0.75 * C.smoothstep(1608.0, 1680.0, ff)))
        sway = 0.14 * math.sin(ff * 0.055 + seed)
        tip_rad = math.radians(C.dummy_tip_angle_deg(ff))  # Counter-rotate so smoke rises straight up in World +Z!
        obj.scale = (max(0.05, grow), max(0.05, grow), max(0.05, grow * (0.85 + 0.20 * math.sin(ff * 0.04 + seed))))
        obj.rotation_euler = (tip_rad + sway, 0.08 * math.cos(ff * 0.05 + seed), 0.10 * sway)
        obj.keyframe_insert("scale", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
    return obj


def _build_microsparks_and_coronas(
    pivot_root: Any, p_up: Vector, p_lo: Vector, col: Any, mats: dict[str, Any],
) -> tuple[list[Any], list[Any]]:
    """Build tiny directional golden-white micro-spark droplets, ember rings, ultra-wispy smoke & pinpoint halos (ZERO spiders!)."""
    extras, sparks = [], []
    for s_idx, (tag, pt) in enumerate((("Upper", p_up), ("Lower", p_lo))):
        hub = bpy.data.objects.new(f"Probe_Corona_{tag}", None); hub.parent, hub.location = pivot_root, tuple(pt); col.objects.link(hub)
        # 1. Tiny sharp directional golden-white micro-spark droplets detached along ballistic splash arcs
        for si in range(16):
            ang = -0.70 * math.pi + _det_rand(s_idx * 97 + si * 37) * 1.40 * math.pi
            d0 = 0.0045 + 0.016 * (abs(_det_rand(s_idx * 109 + si * 29)) ** 1.3)
            streak_l = 0.0032 + 0.0058 * abs(_det_rand(s_idx * 131 + si * 19))
            y0 = -0.004 - 0.012 * abs(_det_rand(s_idx * 137 + si * 17))
            p_start = Vector((math.cos(ang) * d0, y0, math.sin(ang) * d0 - 0.004))
            dir_v = Vector((math.cos(ang), -0.35 - 0.25 * abs(_det_rand(si * 23)), math.sin(ang) - 0.42)).normalized()
            p_mid = p_start + dir_v * (streak_l * 0.5)
            p_end = p_start + dir_v * streak_l + Vector((0.0, 0.0, -0.0018))
            sp_mat = mats["pulse_19hz_core"] if (si % 6 == 0) else mats["spark_penetration"]
            sp_obj = _make_poly_bolt(f"MicroSpark_{tag}_{si}", [p_start, p_mid, p_end], 0.00024 + 0.00018 * abs(_det_rand(si * 11)), sp_mat, col, hub, taper=True)
            wins_sp = [(420, 924), (1402, 1608)] if (si % 2 == 0) else [(420, 740), (1460, 1608)]
            SA.keyframe_visibility(sp_obj, wins_sp, total_frames=C.TOTAL_FRAMES)
            extras.append(sp_obj)
        # 2. Tight glowing molten amber-gold cloth scorch ember ring seated flush at dart entry hole
        bm_e = bmesh.new(); bmesh.ops.create_icosphere(bm_e, subdivisions=2, radius=0.0048)
        for v in bm_e.verts: v.co.y *= 0.26
        for fc in bm_e.faces: fc.smooth = True
        me_e = bpy.data.meshes.new(f"ScorchEmber_{tag}_Mesh"); me_e.materials.append(mats["scorch_ember"]); bm_e.to_mesh(me_e); bm_e.free(); me_e.update()
        emb = bpy.data.objects.new(f"ScorchEmber_{tag}", me_e); emb.parent, emb.location, emb.visible_shadow = hub, (0.0, 0.001, 0.0), False; col.objects.link(emb)
        SA.keyframe_visibility(emb, [(420, 924), (1402, 1650)], total_frames=C.TOTAL_FRAMES); extras.append(emb)
        # 3. Ultra-wispy curling burnt-denim smoke plumes (world +Z rising, alpha <= 0.14)
        extras.append(_build_scorch_smoke_wisp(f"ScorchSmoke_{tag}_0", hub, col, mats["scorch_smoke"], s_idx * 31 + 17, 0.095, 0.0038, 0.022))
        # 4. Crisp pinpoint cyan-white contact glow at barb tips (ZERO spider legs!)
        bm_h = bmesh.new(); bmesh.ops.create_uvsphere(bm_h, u_segments=14, v_segments=10, radius=0.0036)
        for fc in bm_h.faces: fc.smooth = True
        me_h = bpy.data.meshes.new(f"ProbeHalo19Hz_{tag}_Mesh"); me_h.materials.append(mats["probe_halo_19hz"]); bm_h.to_mesh(me_h); bm_h.free(); me_h.update()
        halo = bpy.data.objects.new(f"ProbeHalo19Hz_{tag}", me_h); halo.parent, halo.location, halo.visible_shadow = hub, (0.0, -0.001, 0.0), False; col.objects.link(halo)
        SA.keyframe_visibility(halo, [(420, 924), (1402, 1608)], total_frames=C.TOTAL_FRAMES); extras.append(halo)
        for f in range(420, 1612, 1):
            ff = float(f); amp = max(C.arc_50kv_intensity(ff) * 1.15, C.pulse_19hz_wave(ff) * 1.10, 0.78 if (1402 <= f <= 1608) else 0.0)
            s = max(0.01, amp); hub.scale = (s, s, s); hub.keyframe_insert("scale", frame=f)
        sparks.append(hub)
    return extras, sparks


def _build_50kv_and_19hz_lightning(pivot_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Build organic fractal 50kV & 19Hz chest + Beat-4 shoulder/bicep lightning (4x wide plasma sheath)."""
    p_up = Vector((C.DART_UPPER_HIT[0], C.DART_UPPER_HIT[1] - C.DUMMY_STAND_Y - 0.006, C.DART_UPPER_HIT[2]))
    p_lo = Vector((C.DART_LOWER_HIT[0], C.DART_LOWER_HIT[1] - C.DUMMY_STAND_Y - 0.006, C.DART_LOWER_HIT[2]))
    arcs: list[Any] = []

    # 1. Violent 50,000 V fractal lightning (core 0.85-1.0mm, luminous sapphire sheath 3.6-4.2mm = 4x core)
    for idx in range(4):
        wins = [(f, min(726, f + 1)) for f in range(420 + idx * 2, 726, 8)] + ([(494, 496)] if idx == 0 else [])
        arcs.extend(_build_fractal_lightning_bolt(f"Arc50kV_{idx}", p_up, p_lo, 107 + idx * 43, 0.0010, 0.0042, 0.036, 4, mats["arc_50kv_core"], mats["arc_50kv"], col, pivot_root, wins))
    arcs.extend(_build_fractal_lightning_bolt("Arc50kV_Sec", p_up, p_lo, 241, 0.00085, 0.0036, 0.048, 3, mats["arc_50kv_core"], mats["arc_50kv"], col, pivot_root, [(474, 520), (580, 620)], arm_reach=True))

    # 2. High-impact electric cyan 19Hz fractal bolts across Beat 2 (420..924) & Beat 4 (1402..1608)
    b2_crests = [f for f in range(716, 925) if C.pulse_19hz_wave(float(f)) >= 0.35]
    b4_crests = [f for f in range(1402, 1609) if (f % 3 == 0) or C.pulse_19hz_wave(float(f)) >= 0.30]
    for idx in range(4):
        wins = [(f, min(924, f + 1)) for i, f in enumerate(b2_crests) if i % 4 == idx]
        wins.extend((f, min(1608, f + 1)) for i, f in enumerate(b4_crests) if i % 4 == idx)
        if idx == 0: wins.extend(((835, 837), (1485, 1487), (1565, 1567), (1594, 1596)))
        elif idx == 1: wins.extend(((835, 837), (1594, 1596)))
        if wins:
            arcs.extend(_build_fractal_lightning_bolt(f"Pulse19Hz_Chest_{idx}", p_up, p_lo, 313 + idx * 59, 0.0010 if idx == 0 else 0.00085, 0.0042 if idx == 0 else 0.0036, 0.034 + 0.008 * idx, 4, mats["pulse_19hz_core"], mats["pulse_19hz"], col, pivot_root, wins, arm_reach=(idx == 0)))

    # 3. Dedicated Beat-4 organic shoulder/bicep surface arcs crawling across shoulders & upper arms (hug fallen torso!)
    for s_idx, (side, sgn) in enumerate((("L", 1.0), ("R", -1.0))):
        p_sh = Vector((sgn * 0.21, _chest_front_y(sgn * 0.21, 1.43, proud=0.009), 1.43))
        p_bi = Vector((sgn * 0.27, _chest_front_y(sgn * 0.27, 1.24, proud=0.010), 1.24))
        b4_sh_wins = [(f, min(1608, f + 2)) for f in range(1404 + s_idx * 4, 1608, 8)] + [(1594, 1596)]
        arcs.extend(_build_fractal_lightning_bolt(f"Pulse19Hz_Shoulder_{side}", p_up, p_sh, 509 + s_idx * 73, 0.00090, 0.0038, 0.022, 2, mats["pulse_19hz_core"], mats["pulse_19hz"], col, pivot_root, b4_sh_wins))
        arcs.extend(_build_fractal_lightning_bolt(f"Pulse19Hz_Bicep_{side}", p_sh, p_bi, 617 + s_idx * 89, 0.00085, 0.0036, 0.018, 2, mats["pulse_19hz_core"], mats["pulse_19hz"], col, pivot_root, b4_sh_wins))

    arcs.extend(_build_wire_catenary_microsparks(pivot_root, col, mats, [(f, min(924, f + 1)) for f in b2_crests]))
    pen_extras, sparks = _build_microsparks_and_coronas(pivot_root, p_up, p_lo, col, mats)
    arcs.extend(pen_extras)

    # Crisp electric sapphire-cyan probe strobes lighting up dark denim folds & chin (0W in cardiac focus & after cutoff)
    arc_lights = []
    for nm, pt, e50, e19 in (("Light_Arc_Upper", p_up + Vector((-0.035, -0.065, 0.01)), 70.0, 66.0), ("Light_Arc_Lower", p_lo + Vector((-0.035, -0.065, 0.0)), 58.0, 54.0)):
        ld = bpy.data.lights.new(nm, "POINT"); ld.shadow_soft_size = 0.036
        lo = bpy.data.objects.new(nm, ld); lo.parent, lo.location = pivot_root, tuple(pt); col.objects.link(lo)
        for f in sorted(set(range(418, 1614, 1)) | {1, C.TOTAL_FRAMES}):
            ff = float(f); hide_cardiac = 0.0 if (1175 <= f <= 1375) else 1.0
            a50, p19 = C.arc_50kv_intensity(ff), C.pulse_19hz_wave(ff)
            p19_eff = max(p19, 0.62) if (1402 <= f <= 1608) else (max(p19, 0.30) if (716 <= f <= 924) else p19)
            ld.energy = hide_cardiac * (e50 * a50 + e19 * p19_eff) if f <= 1608 else 0.0
            ld.keyframe_insert("energy", frame=f)
        for f, col_rgb in ((1, (0.04, 0.36, 1.0)), (700, (0.04, 0.36, 1.0)), (740, (0.03, 0.68, 1.0)), (C.TOTAL_FRAMES, (0.03, 0.68, 1.0))):
            ld.color = col_rgb; ld.keyframe_insert("color", frame=f)
        arc_lights.append(lo)
    return {"arcs": arcs, "sparks": sparks, "arc_light": arc_lights[0]}


def _build_nitrogen_gas_burst(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build multi-layered turbulent cryogenic N2 vapor plumes (peak @ f=165, ZERO solid yellow rupture cone!)."""
    puffs: list[Any] = []
    for idx, (r0, r1, depth, off_y, disp) in enumerate(((0.004, 0.020, 0.145, 0.044, 0.003), (0.006, 0.034, 0.215, 0.080, 0.005), (0.009, 0.050, 0.265, 0.108, 0.007))):
        bm, n_ring, n_seg, rings = bmesh.new(), 26, 56, []
        for ir in range(n_ring + 1):
            u = float(ir) / float(n_ring); y, rad, ring = -0.5 * depth + depth * u, r0 + (r1 - r0) * (u ** 0.80), []
            for k in range(n_seg):
                th = (k / float(n_seg)) * math.tau
                billow = 0.55 * math.sin(th * 4.0 + u * 13.0 + idx * 1.7) + 0.35 * math.cos(th * 7.0 - u * 19.0 + idx * 2.3) + 0.28 * math.sin(th * 11.0 + u * 27.0 - idx)
                rr = max(0.0012, rad + disp * (0.25 + 0.85 * u) * billow)
                ring.append(bm.verts.new((rr * math.cos(th), y + disp * 0.42 * u * math.cos(th * 5.0 + u * 15.0 + idx), rr * math.sin(th))))
            rings.append(ring)
        for ir in range(n_ring):
            for k in range(n_seg):
                kn = (k + 1) % n_seg; bm.faces.new((rings[ir][k], rings[ir][kn], rings[ir + 1][kn], rings[ir + 1][k])).smooth = True
        me = bpy.data.meshes.new(f"Taser_N2_Jet_{idx}_Mesh"); me.materials.append(mats["nitrogen_puff"]); bm.to_mesh(me); bm.free(); me.update()
        obj = bpy.data.objects.new(f"Taser_N2_Jet_{idx}", me); obj.visible_shadow = False; col.objects.link(obj)
        for f in range(136, 216, 2):
            ff = float(f); u, inten = C.clamp((ff - 138.0) / 72.0, 0.0, 1.0), C.nitrogen_burst_intensity(ff)
            sx, sy = (0.40 + 0.50 * u) * max(0.02, inten), (0.35 + 0.80 * u) * max(0.02, inten)
            obj.location, obj.scale = (0.0, C.MUZZLE_Y - 0.025 + off_y + (0.10 + 0.03 * idx) * u, C.MUZZLE_Z), (sx, sy, sx)
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(obj, [(138, 214)], total_frames=C.TOTAL_FRAMES); puffs.append(obj)
    ld = bpy.data.lights.new("Light_N2_Burst", "POINT"); ld.color, ld.shadow_soft_size = (0.58, 0.86, 1.0), 0.045
    lo = bpy.data.objects.new("Light_N2_Burst", ld); lo.location = (-0.04, 0.11, C.MUZZLE_Z); col.objects.link(lo)
    for f in (1, 136, 138, 148, 165, 184, 214, C.TOTAL_FRAMES):
        ld.energy = 9.0 * C.nitrogen_burst_intensity(float(f)); ld.keyframe_insert("energy", frame=f)
    return puffs


def _animate_vfx_shader_hooks(mats: dict[str, Any]) -> None:
    """Keyframe V2.2 VFX shader hooks (ArcGain, Pulse19Gain, Cardiac-Dimmed TetanyGlow, Nerve PulseGain, TriggerGlow)."""
    def _key_val(mkey: str, nname: str, pairs: list[tuple[int, float]]) -> None:
        mat = mats.get(mkey); node = mat.node_tree.nodes.get(nname) if (mat and mat.use_nodes) else None
        if node is not None:
            for f, v in pairs: node.outputs[0].default_value = float(v); node.outputs[0].keyframe_insert("default_value", frame=f)

    fr_arc = sorted(set(range(418, 1614, 1)) | {1, C.TOTAL_FRAMES})
    _key_val("arc_50kv", "ArcGain", [(f, C.arc_50kv_intensity(float(f))) for f in fr_arc])
    _key_val("arc_50kv_core", "ArcGain", [(f, C.arc_50kv_intensity(float(f))) for f in fr_arc])
    _key_val("spark_penetration", "SparkGain", [(f, max(C.arc_50kv_intensity(float(f)), 0.72 * C.pulse_19hz_wave(float(f)), 0.68 if 1402 <= f <= 1608 else 0.0) if 420 <= f <= 1608 else 0.0) for f in fr_arc])
    p19_pairs = [
        (f, (max(0.85 * C.arc_50kv_intensity(float(f)), C.pulse_19hz_wave(float(f))) if f < 716
             else (0.42 + 0.92 * C.pulse_19hz_wave(float(f)) if f <= 924
                   else (0.68 + 0.85 * C.pulse_19hz_wave(float(f)) if 1402 <= f <= 1608 else C.pulse_19hz_wave(float(f)))))
         if 420 <= f <= 1608 else 0.0)
        for f in fr_arc
    ]
    for mk in ("pulse_19hz", "pulse_19hz_core", "probe_halo_19hz"): _key_val(mk, "Pulse19Gain", p19_pairs)
    _key_val("scorch_smoke", "SmokeGain", [(1, 0.0), (428, 0.0), (470, 0.85), (720, 0.95), (924, 0.75), (930, 0.0), (1400, 0.0), (1430, 0.80), (1608, 0.75), (1680, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("scorch_ember", "EmberGain", [(1, 0.0), (419, 0.0), (450, 1.0), (924, 0.85), (928, 0.0), (1401, 0.0), (1410, 0.95), (1608, 0.85), (1650, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("nerve_pulse_19hz", "PulseGain", [(f, 0.94 + 0.18 * C.pulse_19hz_wave(float(f))) for f in range(920, 1420, 1)])
    _key_val("nerve_pulse_19hz", "PulsePhase", [(920, 0.0), (1420, 28.0)])
    tet_pairs = [(f, C.smoothstep(948.0, 996.0, float(f)) * (1.0 - C.smoothstep(1390.0, 1414.0, float(f))) * C.lerp(0.90 + 0.90 * C.pulse_19hz_wave(float(f)), 0.08, C.smoothstep(1158.0, 1182.0, float(f)) * (1.0 - C.smoothstep(1372.0, 1392.0, float(f))))) for f in range(920, 1420, 1)]
    for mk in ("muscle_tissue", "muscle_pec", "muscle_rectus", "muscle_oblique"): _key_val(mk, "TetanyGlow", tet_pairs)
    _key_val("nitrogen_puff", "PuffGain", [(f, C.nitrogen_burst_intensity(float(f))) for f in (1, 136, 138, 146, 154, 165, 174, 192, 214, C.TOTAL_FRAMES)])
    _key_val("taser_trigger", "TriggerGlow", [(1, 0.0), (24, 0.0), (45, 2.60), (66, 2.35), (104, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("nitrogen_steel", "N2Glow", [(1, 0.0), (35, 0.0), (45, 0.28), (128, 0.48), (144, 0.95), (176, 0.0), (C.TOTAL_FRAMES, 0.0)])
    _key_val("copper_wire", "WireCharge", [(f, 0.22 * C.arc_50kv_intensity(float(f)) + 0.34 * C.pulse_19hz_wave(float(f)) + (0.28 if 1402 <= f <= 1608 else 0.0)) for f in fr_arc])
    _key_val("heart_tissue", "HeartPulse", [(f, 0.14 + 2.6 * max(0.0, C.heart_beat_scale(float(f)) - 0.992)) for f in range(920, 1420, 2)])


def build_vfx(pivot_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble V2.1 organic fractal lightning, Beat-4 shoulder/chest arcs, micro-spark droplets, wispy smoke & N2 plumes."""
    arc = _build_50kv_and_19hz_lightning(pivot_root, col, mats)
    puffs = _build_nitrogen_gas_burst(col, mats)
    _animate_vfx_shader_hooks(mats)
    return {**arc, "n2_puffs": puffs}
