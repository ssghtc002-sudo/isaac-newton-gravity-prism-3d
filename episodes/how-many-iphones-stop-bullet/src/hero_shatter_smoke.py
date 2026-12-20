"""hero_shatter_smoke.py — Strike Shock, Refractive Gorilla Glass Cracks, Voronoi Craters, 76+ Shards & VFX Orchestrator (<= 235 lines)."""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if Path(_p).exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import hero_ballistic_damage as BD  # noqa: E402
import hero_phone_layers as PL  # noqa: E402
import hero_thermal_vfx as TVFX  # noqa: E402
import iphones_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _build_strike_shock_and_sparks(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Build frame_0024 feathered Fresnel air-shock micro-rim + 14 initial strike micro-sparks at Phone #1 nose hit."""
    objs: list[bpy.types.Object] = []
    px_hit = C.PHONE_XS[0] - C.PHONE_HALF_T - 0.0012
    bm = bmesh.new()
    n_seg = 36
    rings = [
        [bm.verts.new((xv, math.cos(2.0 * math.pi * s / n_seg) * rad, math.sin(2.0 * math.pi * s / n_seg) * rad)) for s in range(n_seg)]
        for xv, rad in ((-0.022, 0.032), (-0.011, 0.022), (-0.003, 0.015), (0.001, 0.011))
    ]
    for i in range(len(rings) - 1):
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.smooth = True
    shock = PL.finish_mesh("Hero_Impact_ShockRim", bm, [mats["shock_rim"]], col, parent)
    shock.visible_shadow = False
    shock.location = Vector((px_hit, 0.0, 0.0))
    for fr, sc in ((22, 0.35), (24, 0.92), (28, 1.38), (34, 1.85)):
        shock.scale = Vector((sc * 0.85, sc, sc))
        shock.keyframe_insert("scale", frame=fr)
    SA.set_fcurve_interp(shock, "BEZIER")
    SA.keyframe_visibility(shock, [(22, 34)], C.TOTAL_FRAMES)
    objs.append(shock)

    rng = random.Random(24019)
    for k in range(14):
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=6, radius1=0.0009, radius2=0.00018, depth=rng.uniform(0.012, 0.022))
        sp = PL.finish_mesh(f"Hero_StrikeSpark_{k:02d}", bm_s, [mats["thermal_spark"]], col, parent)
        ang = 2.0 * math.pi * k / 14.0 + rng.uniform(-0.18, 0.18)
        spd = rng.uniform(0.16, 0.36)
        vx, vy, vz = rng.uniform(-0.22, -0.05), math.cos(ang) * spd, math.sin(ang) * spd
        f0 = 23 + (k % 3)
        for df in (0, 4, 9, 14):
            t = df / float(C.FPS)
            sp.location = Vector((px_hit + vx * t, vy * t, vz * t))
            sp.rotation_euler = Euler((math.atan2(vy, max(0.05, abs(vz))), -math.atan2(vx, max(0.05, spd)), ang), "XYZ")
            sp.keyframe_insert("location", frame=f0 + df)
            sp.keyframe_insert("rotation_euler", frame=f0 + df)
        SA.set_fcurve_interp(sp, "BEZIER")
        SA.keyframe_visibility(sp, [(f0, f0 + 14)], C.TOTAL_FRAMES)
        objs.append(sp)
    return objs


def _gen_hairline_fractures(idx: int) -> list[tuple[float, float, float, float, float]]:
    """Generate razor-thin photoreal organic Gorilla Glass fracture hairlines (`w <= 0.00024m`, ZERO thick chalk sticks!)."""
    rng = random.Random(9410 + idx * 73)
    max_y, max_z = C.PHONE_HALF_W - 0.009, C.PHONE_HALF_H - 0.011
    n_rays = 28 if idx == 0 else 18
    angles = sorted(rng.uniform(0.0, 2.0 * math.pi) for _ in range(n_rays))
    segs: list[tuple[float, float, float, float, float]] = []
    ray_pts: list[list[tuple[float, float]]] = []

    for base_ang in angles:
        ang = base_ang
        r_max = min(rng.uniform(0.068, 0.168), max_y / max(0.14, abs(math.cos(ang))), max_z / max(0.14, abs(math.sin(ang))))
        cy, cz = 0.010 * math.cos(ang), 0.010 * math.sin(ang)
        pts, r_cur = [(cy, cz)], 0.010
        while r_cur < r_max:
            r_next = min(r_max, r_cur + rng.uniform(0.011, 0.024))
            ang += rng.uniform(-0.22, 0.22)
            ny = C.clamp(cy + (r_next - r_cur) * math.cos(ang), -max_y, max_y)
            nz = C.clamp(cz + (r_next - r_cur) * math.sin(ang), -max_z, max_z)
            taper = 1.0 - 0.65 * (r_cur / max(0.04, r_max))
            w = rng.uniform(0.00010, 0.00024) * taper
            segs.append((cy, cz, ny, nz, w))
            if 0.018 < r_cur < 0.120 and rng.random() < 0.45:
                b_ang = ang + rng.choice((-1.0, 1.0)) * rng.uniform(0.32, 0.80)
                b_len = rng.uniform(0.012, 0.036)
                by1, bz1 = C.clamp(ny + b_len * math.cos(b_ang), -max_y, max_y), C.clamp(nz + b_len * math.sin(b_ang), -max_z, max_z)
                segs.append((ny, nz, by1, bz1, w * 0.62))
            cy, cz, r_cur = ny, nz, r_next
            pts.append((cy, cz))
        ray_pts.append(pts)

    for k in range(n_rays):
        p_a, p_b = ray_pts[k], ray_pts[(k + 1) % n_rays]
        for j in range(1, min(len(p_a), len(p_b))):
            if rng.random() < 0.42:
                jb = int(C.clamp(j + rng.choice((-1, 0, 1)), 1, len(p_b) - 1))
                ay, az = p_a[j]
                by, bz = p_b[jb]
                if math.hypot(by - ay, bz - az) < 0.052:
                    segs.append((ay, az, by, bz, rng.uniform(0.00008, 0.00016)))
    return segs


def _segs_to_mesh(name: str, segs: list[tuple[float, float, float, float, float]], y_min: float | None, col: Any, mat: Any, parent: Any) -> bpy.types.Object:
    bm = bmesh.new()
    for y0, z0, y1, z1, w in segs:
        if y_min is not None and (y0 < y_min or y1 < y_min):
            continue
        dy, dz = y1 - y0, z1 - z0
        ln = math.hypot(dy, dz)
        if ln < 1e-5:
            continue
        ny, nz = -dz / ln * w, dy / ln * w
        c = ((y0 + ny, z0 + nz), (y0 - ny, z0 - nz), (y1 - ny, z1 - nz), (y1 + ny, z1 + nz))
        vf = [bm.verts.new((-0.00006, py, pz)) for py, pz in c]
        vb = [bm.verts.new((0.00006, py, pz)) for py, pz in c]
        bm.faces.new(vf)
        bm.faces.new(list(reversed(vb)))
    obj = PL.finish_mesh(name, bm, [mat], col, parent)
    obj.visible_shadow = False
    return obj


def _build_gorilla_fracture(idx: int, col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Build flush refractive Gorilla Glass hairline cracks + procedural Voronoi crushed-powder entry crater."""
    f_imp, segs = C.phone_impact_frame(idx), _gen_hairline_fractures(idx)
    x_flush = C.PHONE_XS[idx] - C.PHONE_HALF_T - 0.00014
    full_obj = _segs_to_mesh(f"Hero_Phone{idx + 1}_CrackFull", segs, None, col, mats["crack_hairline"], parent)
    cut_obj = _segs_to_mesh(f"Hero_Phone{idx + 1}_CrackCut", segs, PL.Y_CUT + 0.0015, col, mats["crack_hairline"], parent)

    bm_cr = bmesh.new()
    n_c = 28
    ring = [bm_cr.verts.new((0.0, 0.056 * math.cos(2.0 * math.pi * s / n_c), 0.056 * math.sin(2.0 * math.pi * s / n_c))) for s in range(n_c)]
    bm_cr.faces.new(list(reversed(ring)))
    crater = PL.finish_mesh(f"Hero_Phone{idx + 1}_VoronoiCrater", bm_cr, [mats["impact_crater"]], col, parent)
    crater.visible_shadow = False

    for obj in (full_obj, cut_obj, crater):
        obj.location = Vector((x_flush, 0.0, 0.0))
        for dt_f, sc in ((0, 0.20), (4, 0.72), (10, 1.00)):
            obj.scale = Vector((1.0, sc, sc))
            obj.keyframe_insert("scale", frame=f_imp + dt_f)
        SA.set_fcurve_interp(obj, "BEZIER")

    full_vis = ([(f_imp, C.EV["cutaway_open"] - 1)] if f_imp < C.EV["cutaway_open"] else []) + [(C.CUTAWAY_END_FRAME + 1, C.TOTAL_FRAMES)]
    cut_start = max(f_imp, C.EV["cutaway_open"])
    SA.keyframe_visibility(full_obj, full_vis, C.TOTAL_FRAMES)
    SA.keyframe_visibility(crater, full_vis, C.TOTAL_FRAMES)
    SA.keyframe_visibility(cut_obj, [(cut_start, C.CUTAWAY_END_FRAME)] if cut_start <= C.CUTAWAY_END_FRAME else [], C.TOTAL_FRAMES)
    return [full_obj, cut_obj, crater]


def _build_shatter_shards(col: Any, mats: dict[str, Any], parent: Any) -> list[bpy.types.Object]:
    """Build 76+ tumbling refractive Gorilla Glass shards on Phone #1 (peaking at f=56 AND f=152!) + Phones #2-#5."""
    shards: list[bpy.types.Object] = []
    rng = random.Random(202619)
    for p_idx, count in enumerate((76, 16, 28, 16, 12)):
        f_imp, px0 = C.phone_impact_frame(p_idx), C.PHONE_XS[p_idx] - C.PHONE_HALF_T
        for k in range(count):
            is_metal = (p_idx >= 1 and k % 5 == 4)
            bm = bmesh.new()
            sz = rng.uniform(0.0032, 0.0125) if p_idx in (0, 2) else rng.uniform(0.0030, 0.0085)
            thick, n_sides = sz * 0.20, rng.choice((3, 4))
            pts = sorted(
                [(rng.uniform(0.45, 1.0) * sz * math.cos(a), rng.uniform(0.45, 1.0) * sz * math.sin(a))
                 for a in (2.0 * math.pi * s / n_sides + rng.uniform(-0.35, 0.35) for s in range(n_sides))],
                key=lambda p: math.atan2(p[1], p[0]),
            )
            vf, vb = [bm.verts.new((-thick, py, pz)) for py, pz in pts], [bm.verts.new((thick, py, pz)) for py, pz in pts]
            bm.faces.new(vf)
            bm.faces.new(list(reversed(vb)))
            for i in range(n_sides):
                j = (i + 1) % n_sides
                bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
            sh = PL.finish_mesh(f"Hero_Shard_P{p_idx + 1}_{k:02d}", bm, [mats["alum_midframe"] if is_metal else mats["shard_glass"]], col, parent)

            wave2 = (p_idx == 0 and k >= 44)
            back_spray = (p_idx == 0 and k < 38) or (wave2 and k < 62) or (p_idx == 2 and k < 14) or (p_idx == 4)
            f0 = (122 + rng.randint(0, 16)) if wave2 else (f_imp + (rng.randint(0, 10) if p_idx == 0 else rng.randint(0, 5)))
            if (not back_spray) and p_idx <= 3:
                f0 = max(f0, C.phone_exit_frame(p_idx))
            ang = rng.uniform(0.0, 2.0 * math.pi)
            spd_rad = rng.uniform(0.14, 0.42) if wave2 else (rng.uniform(0.10, 0.34) if p_idx == 0 else rng.uniform(0.14, 0.36))
            vx = rng.uniform(-0.42, -0.10) if back_spray else rng.uniform(0.14, 0.34)
            vy = math.cos(ang) * spd_rad - (0.08 if (p_idx == 2 or wave2) else 0.0)
            vz = math.sin(ang) * spd_rad + rng.uniform(0.04, 0.18)
            p0 = Vector((px0 - 0.002 if back_spray else C.PHONE_XS[p_idx] + C.PHONE_HALF_T + 0.002, rng.uniform(-0.016, 0.016), rng.uniform(-0.016, 0.016)))
            spin = Vector((rng.uniform(-16.0, 16.0), rng.uniform(-18.0, 18.0), rng.uniform(-16.0, 16.0)))
            x_cap = (C.PHONE_XS[p_idx + 1] - C.PHONE_HALF_T - 0.004) if ((not back_spray) and p_idx <= 3) else 9.0
            life = 88 if p_idx == 0 else 44
            if not back_spray and p_idx <= 3:
                life = min(life, max(8, int(((x_cap - p0.x) / max(0.05, vx)) * float(C.FPS))))
            for df in range(0, life + 1, 5):
                t = df / float(C.FPS)
                nx = min(x_cap, p0.x + vx * t) if (not back_spray) else (p0.x + vx * t)
                sh.location = Vector((nx, p0.y + vy * t, max(C.Z_BENCH_TOP + 0.004, p0.z + vz * t - 0.68 * t * t)))
                sh.rotation_euler = Euler((spin.x * t, spin.y * t, spin.z * t), "XYZ")
                sh.keyframe_insert("location", frame=f0 + df)
                sh.keyframe_insert("rotation_euler", frame=f0 + df)
            SA.set_fcurve_interp(sh, "BEZIER")
            SA.keyframe_visibility(sh, [(f0, min(C.TOTAL_FRAMES, f0 + life))], C.TOTAL_FRAMES)
            shards.append(sh)
    return shards


def build_hero_shatter_smoke(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble splitting-copper/lead 9mm bullet, strike shock, cracks, tunnels, craters, flames & acrid smoke."""
    bullet_info = BD.build_fmj_splitting_bullet(col, mats, local_roots["bullet"])
    strike_fx = _build_strike_shock_and_sparks(col, mats, local_roots["vfx"])
    webs = [o for i in range(5) for o in _build_gorilla_fracture(i, col, mats, local_roots["vfx"])]
    shards = _build_shatter_shards(col, mats, local_roots["vfx"])
    tunnels = BD.build_cutaway_perforation_tunnels(col, mats, local_roots["vfx"])
    gap_jets = BD.build_interphone_debris_jets(col, mats, local_roots["vfx"])
    ext_craters = BD.build_persistent_exterior_destruction(col, mats, local_roots["vfx"])
    flames_sparks = TVFX.build_thermal_flames_and_sparks(col, mats, local_roots["smoke"])
    plumes = [
        TVFX.build_acrid_smoke_plume(p_idx, s_idx, col, mats["smoke_core" if s_idx == 0 else "smoke_outer"], local_roots["smoke"])
        for p_idx in range(4) for s_idx in (0, 1)
    ]
    return {
        "bullet": bullet_info, "strike_fx": strike_fx, "webs": webs, "shards": shards,
        "tunnels": tunnels, "gap_jets": gap_jets, "ext_craters": ext_craters,
        "sparks": flames_sparks, "plumes": plumes,
    }
