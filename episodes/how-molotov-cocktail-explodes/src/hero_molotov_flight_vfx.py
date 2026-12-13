"""hero_molotov_flight_vfx.py — Drifting Wick Embers, Fine Flight Sparks/Drops, Fluid Splash Crown & Asphalt Pool Fire (<= 300 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import hero_molotov_wick as HMW
import molotov_contract as C
import studio_animation as SA


def build_wick_drifting_embers(col: Any, mats: dict[str, Any], bottle_root: Any) -> list[Any]:
    """16 delicate drifting micro embers rising lazily from charred cloth tip (f=1..834)."""
    rng = random.Random(210054)
    mesh = bpy.data.meshes.new("Mesh_Wick_Micro_Ember")
    mesh.materials.append(mats["ember_spark"])
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.00085, matrix=Matrix.Diagonal((1.0, 1.0, 2.2, 1.0)))
    for fc in bm.faces:
        fc.smooth = True
    bm.to_mesh(mesh)
    bm.free()

    objs: list[Any] = []
    kfs = list(range(1, C.EV["bottle_toss"] + 1, 6))
    if C.EV["bottle_toss"] not in kfs:
        kfs.append(C.EV["bottle_toss"])
    for i in range(16):
        ob = bpy.data.objects.new(f"VFX_Wick_Ember_{i:02d}", mesh)
        ob.parent = bottle_root
        col.objects.link(ob)
        SA.keyframe_visibility(ob, ((1, C.EV["bottle_toss"]),), total_frames=C.TOTAL_FRAMES)
        ph, ang0 = rng.uniform(0.0, 1.0), rng.uniform(0.0, 2.0 * math.pi)
        r_spread, period = rng.uniform(0.008, 0.026), rng.uniform(42.0, 74.0)
        for f in kfs:
            u = ((float(f) / period) + ph) % 1.0
            ang = ang0 + u * 4.5 + 0.6 * math.sin(f * 0.08 + i)
            rad = 0.004 + r_spread * (u ** 0.78)
            z = 0.355 + 0.165 * u
            sc = max(0.01, math.sin(math.pi * C.clamp(u, 0.01, 0.99)) * rng.uniform(0.75, 1.25))
            ob.location = Vector((rad * math.cos(ang), rad * math.sin(ang), z))
            ob.scale = (sc, sc, sc)
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("scale", frame=f)
        objs.append(ob)
    return objs


def build_wick_exposed_vapor_wisps(col: Any, mats: dict[str, Any], bottle_root: Any) -> Any:
    """Two ultra-soft open-flared rising vapor veils around soaked wick (feathered via LayerWeight^3, ZERO frosty cocoon rim!)."""
    bm = bmesh.new()
    rings, segs = 24, 28
    for li, (r0, r1, z0, z1) in enumerate((
        (0.0155, 0.0290, 0.302, 0.386),
        (0.0200, 0.0385, 0.310, 0.394),
    )):
        grid = []
        for ri in range(rings):
            u = ri / (rings - 1)
            z = C.lerp(z0, z1, u)
            r_cur = C.lerp(r0, r1, u ** 0.72) * (0.72 + 0.28 * math.sin(math.pi * C.clamp(u, 0.02, 0.98)))
            row = []
            for si in range(segs):
                a = 2.0 * math.pi * si / segs
                wob = 1.0 + 0.18 * math.sin(3.0 * a + u * 6.5 + li * 2.1) + 0.10 * math.cos(5.0 * a - u * 4.5)
                row.append(bm.verts.new((r_cur * wob * math.cos(a), r_cur * wob * math.sin(a), z)))
            grid.append(row)
        for ri in range(rings - 1):
            for si in range(segs):
                sn = (si + 1) % segs
                bm.faces.new((grid[ri][si], grid[ri][sn], grid[ri + 1][sn], grid[ri + 1][si]))
    obj = HMW.finish_bm(col, "VFX_Wick_Vapor_Wisps", bm, mats["wick_vapor_wisps"], parent=bottle_root, smooth=True)
    SA.keyframe_visibility(obj, ((194, 821),), total_frames=C.TOTAL_FRAMES)
    return obj


def _wick_tip_world(f: float) -> Vector:
    bk = C.bottle_kinematics_at(f)
    rad = math.radians(bk["pitch_deg"])
    p = bk["pos"]
    return Vector((p[0] + 0.376 * math.sin(rad), p[1], p[2] + 0.376 * math.cos(rad)))


def build_flight_ember_and_droplet_trail(col: Any, mats: dict[str, Any]) -> list[Any]:
    """1.5-2.5mm pinpoint incandescent embers + fine droplets (streak into razor-thin hairlines under shutter=0.38, ZERO planks!)."""
    rng = random.Random(210855)
    f0, f1 = C.EV["bottle_toss"], C.EV["glass_shatter"] - 1
    out: list[Any] = []

    def _streak_mesh(nm: str, mat: Any, rad: float, diag: tuple[float, float, float]) -> Any:
        m = bpy.data.meshes.new(nm)
        m.materials.append(mat)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad, matrix=Matrix.Diagonal((*diag, 1.0)))
        for fc in bm.faces:
            fc.smooth = True
        bm.to_mesh(m)
        bm.free()
        return m

    # True tiny pinpoint spheres (r=0.8-1.1mm): Cycles motion blur draws razor-thin incandescent hairlines along velocity!
    ember_mesh = _streak_mesh("Mesh_Flight_Ember_Streak", mats["flight_ember_spark"], 0.00085, (1.15, 1.0, 1.0))
    fdrop_mesh = _streak_mesh("Mesh_Flight_Flaming_Drop", mats["flight_ember_spark"], 0.00072, (1.10, 1.0, 1.0))
    rdrop_mesh = _streak_mesh("Mesh_Flight_Fuel_Drop", mats["fuel_mist_droplet"], 0.00105, (1.15, 1.0, 1.0))

    kfs = list(range(f0, f1 + 1, 2))
    if f1 not in kfs:
        kfs.append(f1)

    for pfx, m, count in (("VFX_Flight_Ember", ember_mesh, 40), ("VFX_Flight_FlameDrop", fdrop_mesh, 16), ("VFX_Flight_Drop", rdrop_mesh, 14)):
        for i in range(count):
            ob = bpy.data.objects.new(f"{pfx}_{i:02d}", m)
            col.objects.link(ob)
            SA.keyframe_visibility(ob, ((f0, f1),), total_frames=C.TOTAL_FRAMES)
            lag_f = rng.uniform(0.35, 9.5)
            lat_y = rng.uniform(-0.026, 0.026)  # Keep tightly in focal plane so ZERO chunky out-of-focus bokeh blobs!
            drag_z = rng.uniform(-0.040, 0.068)
            spin_amp = rng.uniform(0.012, 0.042)
            ph, sc_base = rng.uniform(0.0, 6.28), rng.uniform(0.65, 1.20)
            for f in kfs:
                f_emit = max(float(f0), float(f) - lag_f)
                dt = max(0.0, float(f) - f_emit) / float(C.FPS)
                tip = _wick_tip_world(f_emit)
                tip_prev = _wick_tip_world(max(float(f0), f_emit - 1.0))
                tan_v = tip - tip_prev
                vel_dir = -(tan_v.normalized() if tan_v.length >= 1e-4 else Vector((0.95, 0.0, 0.30)))
                pos = Vector((
                    tip.x - 0.14 * dt * (1.0 + 0.45 * (i % 3)) + spin_amp * math.sin(dt * 18.0 + ph) * min(1.0, dt * 6.0),
                    tip.y + lat_y * min(1.0, dt * 5.2),
                    max(0.18, tip.z + drag_z * min(1.0, dt * 5.5) - 1.85 * dt * dt),
                ))
                vis_sc = sc_base * C.smoothstep(0.0, 0.010, dt) * (1.0 - 0.55 * C.clamp(dt / 0.20, 0.0, 1.0))
                ob.location = pos
                ob.rotation_euler = vel_dir.to_track_quat("X", "Z").to_euler()
                ob.scale = (max(0.01, vis_sc), max(0.01, vis_sc), max(0.01, vis_sc))
                for pr in ("location", "rotation_euler", "scale"):
                    ob.keyframe_insert(pr, frame=f)
            out.append(ob)
    return out


def build_asphalt_pool_fire(col: Any, mats: dict[str, Any]) -> Any:
    """Continuous low-lying irregular burning liquid-gasoline puddle sheet on wet asphalt (ZERO detached floor cones!)."""
    bm = bmesh.new()
    # 3 layered undulating continuous burning liquid-spill flame sheets flowing seamlessly from wall base out across wet spill
    sheet_layers = (
        (5.26, -0.04, 1.05, 1.18, 0.16, 0.08, 0.6),
        (5.16, -0.10, 1.18, 1.32, 0.28, 0.16, 2.1),
        (5.36, -0.02, 0.92, 1.04, 0.44, 0.24, 3.8),
    )
    n_r, n_a = 18, 64
    for cx, cy, rx, ry, h_max, h_wave, seed in sheet_layers:
        grid = []
        for ri in range(n_r):
            u = ri / (n_r - 1)  # 0=center, 1=ragged wet-spill perimeter
            row = []
            for ai in range(n_a):
                a = 2.0 * math.pi * ai / float(n_a)
                # Irregular organic gasoline spill boundary (lobe fingers toward camera-left wet tarmac, ZERO isolated islands!)
                perim = (
                    1.0
                    + 0.24 * math.sin(2.0 * a + seed)
                    + 0.18 * math.cos(3.0 * a - seed * 0.7)
                    + 0.14 * math.sin(5.0 * a + 1.2)
                    + 0.08 * math.cos(7.0 * a - 0.5)
                )
                r_frac = max(0.02, u * perim)
                px = min(C.WALL_X - 0.02, cx + rx * r_frac * math.cos(a))
                py = cy + ry * r_frac * math.sin(a)
                # Low continuous flame carpet tapering smoothly to z=0.004 at spill edge with organic flickering wave crests
                env = ((1.0 - u) ** 0.72) * (0.45 + 0.55 * math.sin(math.pi * C.clamp(u * 0.92 + 0.04, 0.04, 0.96)))
                lick = 0.50 + 0.50 * (
                    0.55 * math.sin(4.0 * a + u * 8.5 + seed)
                    + 0.30 * math.cos(7.0 * a - u * 11.0 + seed * 1.3)
                    + 0.15 * math.sin(11.0 * a + u * 6.0)
                )
                pz = max(0.003, (h_max * env + h_wave * env * lick) * (1.0 - 0.85 * C.smoothstep(0.84, 1.0, u)))
                row.append(bm.verts.new((px, py, pz)))
            grid.append(row)
        for ri in range(n_r - 1):
            for ai in range(n_a):
                an = (ai + 1) % n_a
                bm.faces.new((grid[ri][ai], grid[ri][an], grid[ri + 1][an], grid[ri + 1][ai]))
        bm.faces.new(grid[0])

    obj = HMW.finish_bm(col, "VFX_Asphalt_Pool_Fire", bm, mats["wall_fire_rivulet"], smooth=True)
    f0 = C.EV["wick_vapor_touch"] + 28
    SA.keyframe_visibility(obj, ((f0, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)
    for f in sorted(set([f0, C.EV["fireball_ignite"], 1440, 1485, C.TOTAL_FRAMES] + list(range(f0, C.TOTAL_FRAMES + 1, 8)))):
        u = C.smoothstep(float(f0), float(C.EV["fireball_ignite"] + 34), float(f))
        obj.scale = (1.0, 1.0, max(0.06, 0.22 + 0.88 * u))
        obj.keyframe_insert("scale", frame=f)
    return obj


def build_liquid_sheets_and_ligaments(col: Any, mats: dict[str, Any], rng: random.Random) -> list[Any]:
    """Thin watertight razor-tapered wall-splat pool + 8 torn fluid webs + 32 pinched ligaments + 280 teardrops (ZERO SOLIDIFY!)."""
    f_hit, f_ign = C.EV["glass_shatter"], C.EV["fireball_ignite"]
    wall_anchor = Vector((C.WALL_X - 0.006, 0.0, C.WALL_IMPACT_POS[2]))
    kfs = sorted(set(list(range(f_hit, f_ign + 1, 10)) + list(range(948, 974, 2)) + [f_hit, 900, 960, C.EV["vapor_cloud_bloom"], f_ign]))
    bm_disc, bm_crown, bm_ligs, bm_beads = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

    def _perim_r(a: float) -> float:
        return 0.28 + 0.058 * math.sin(3.0 * a + 0.5) + 0.042 * math.cos(5.0 * a - 1.0) + 0.028 * math.sin(8.0 * a + 2.1) + 0.014 * math.cos(11.0 * a)

    # 1. Thin glistening wall-splat meniscus pool (closed tapered film: thick center -> razor 0mm edge flush with concrete, ZERO Solidify!)
    n_dr, n_da = 12, 56
    df_grid, db_grid = [], []
    for ri in range(n_dr):
        u = ri / (n_dr - 1)
        rf_row, rb_row = [], []
        for ai in range(n_da):
            a = 2.0 * math.pi * ai / float(n_da)
            rr = max(0.008, u * _perim_r(a))
            py, pz = rr * math.cos(a), rr * math.sin(a) - 0.016 * (u ** 1.5)
            rip = 0.0038 * math.sin(u * 13.0 + 4.0 * a) * math.sin(math.pi * u)
            thick = 0.0065 * ((1.0 - u) ** 0.75) * (0.75 + 0.25 * math.cos(6.0 * a + 0.7)) + abs(rip)
            if ri == n_dr - 1:
                v_edge = bm_disc.verts.new((-0.0012, py, pz))
                rf_row.append(v_edge); rb_row.append(v_edge)
            else:
                rf_row.append(bm_disc.verts.new((-0.0012 - thick, py, pz)))
                rb_row.append(bm_disc.verts.new((-0.0008, py, pz)))
        df_grid.append(rf_row); db_grid.append(rb_row)
    for ri in range(n_dr - 1):
        for ai in range(n_da):
            an = (ai + 1) % n_da
            bm_disc.faces.new((df_grid[ri][ai], df_grid[ri][an], df_grid[ri + 1][an], df_grid[ri + 1][ai]))
            if ri < n_dr - 2:
                bm_disc.faces.new((db_grid[ri][ai], db_grid[ri + 1][ai], db_grid[ri + 1][an], db_grid[ri][an]))
            else:
                bm_disc.faces.new((db_grid[ri][ai], df_grid[ri + 1][ai], df_grid[ri + 1][an], db_grid[ri][an]))
    bm_disc.faces.new(df_grid[0]); bm_disc.faces.new(db_grid[0][::-1])

    # 2. 8 narrow organic wave-displaced torn fluid splash webs (watertight double surface pinching to 0mm razor rims, ZERO Solidify!)
    sheet_specs = (
        (-2.82, 0.44, 0.24, 0.26, 0.5), (-2.04, 0.52, 0.30, 0.32, 1.8),
        (-1.24, 0.48, 0.33, 0.35, 3.1), (-0.42, 0.46, 0.28, 0.30, 4.4),
        ( 0.38, 0.50, 0.31, 0.33, 5.7), ( 1.18, 0.44, 0.27, 0.29, 7.0),
        ( 1.94, 0.52, 0.32, 0.34, 8.3), ( 2.68, 0.42, 0.25, 0.27, 9.6),
    )
    crest_tips: list[tuple[float, float, float, float]] = []
    n_u, n_v = 14, 16
    for a0, arc, r_ext, x_throw, sd in sheet_specs:
        gf, gb = [], []
        for ui in range(n_u):
            u = ui / (n_u - 1)
            row_f, row_b = [], []
            for vi in range(n_v):
                v = vi / (n_v - 1)
                a = a0 + (v - 0.5) * arc * (0.95 - 0.18 * u + 0.16 * math.sin(u * 4.5 + sd))
                edge_v = max(0.0, math.sin(math.pi * C.clamp(v, 0.0, 1.0))) ** 0.72
                finger = 0.62 + 0.38 * edge_v * (1.0 + 0.36 * math.sin(v * math.pi * 3.0 + sd) + 0.22 * math.cos(v * math.pi * 5.0 - sd))
                r0 = _perim_r(a) * 0.86
                rad = r0 + r_ext * finger * (u ** 0.88)
                w1 = 0.018 * (u ** 1.2) * math.sin(v * math.pi * 5.0 + u * 7.5 + sd)
                w2 = 0.009 * (u ** 1.4) * math.cos(v * math.pi * 9.0 - u * 11.0 + sd * 1.3)
                px = -0.008 - x_throw * (u ** 1.18) * (0.58 + 0.42 * finger) + w1 + w2
                py, pz = rad * math.cos(a), rad * math.sin(a) - 0.052 * (u ** 1.55)
                # Razor-thin fluid thickness: 2.2mm rib core -> 0.0mm welded knife edge along side borders & outer torn tips!
                th = 0.0022 * edge_v * max(0.0, 1.0 - (u ** 1.45)) * (0.65 + 0.35 * abs(math.sin(v * math.pi * 4.0 + sd)))
                is_rim = (vi == 0 or vi == n_v - 1 or ui == n_u - 1)
                if is_rim:
                    ve = bm_crown.verts.new((px, py, pz)); row_f.append(ve); row_b.append(ve)
                else:
                    row_f.append(bm_crown.verts.new((px - th, py, pz))); row_b.append(bm_crown.verts.new((px + th, py, pz)))
                if ui == n_u - 1 and vi in (2, 5, 10, 13):
                    crest_tips.append((a, rad, px, pz))
            gf.append(row_f); gb.append(row_b)
        for ui in range(n_u - 1):
            for vi in range(n_v - 1):
                for q in ((gf[ui][vi], gf[ui][vi + 1], gf[ui + 1][vi + 1], gf[ui + 1][vi]),
                          (gb[ui][vi], gb[ui + 1][vi], gb[ui + 1][vi + 1], gb[ui][vi + 1])):
                    if len(set(q)) >= 3: bm_crown.faces.new(tuple(dict.fromkeys(q)))
        for vi in range(n_v - 1):
            q_r = (gf[0][vi], gb[0][vi], gb[0][vi + 1], gf[0][vi + 1])
            if len(set(q_r)) >= 3: bm_crown.faces.new(tuple(dict.fromkeys(q_r)))

    # 3. 32 slender pinched Rayleigh-Plateau fluid ligaments & threads breaking into teardrop heads
    for li, (az, r0, x0, z0) in enumerate(crest_tips):
        seg_len, w_root = rng.uniform(0.095, 0.255), rng.uniform(0.0048, 0.0115)
        segs_r, rings_r, r_grid = 8, 14, []
        a_drift, x_step = rng.uniform(-0.16, 0.16), rng.uniform(0.075, 0.195)
        for k in range(rings_r):
            u = k / (rings_r - 1)
            a_c, rr = az + a_drift * u + 0.065 * math.sin(u * 5.2 + li), r0 * 0.94 + seg_len * u
            beads = 1.0 + 0.34 * math.sin(u * math.pi * 3.5 + li * 0.7)
            tip_bulb = 0.58 * math.exp(-((u - 0.87) / 0.11) ** 2)
            rad_t = max(0.0009, w_root * ((1.0 - 0.76 * C.smoothstep(0.04, 0.74, u)) * beads + tip_bulb) * (1.0 - 0.78 * C.smoothstep(0.90, 1.0, u)))
            cx, cy, cz = x0 - x_step * (u ** 1.15) + 0.015 * math.sin(u * 6.0 + li), rr * math.cos(a_c), rr * math.sin(a_c) - 0.056 * (u ** 1.55)
            d_rad = Vector((-0.52, math.cos(a_c), math.sin(a_c))).normalized()
            u_ax = d_rad.cross(Vector((1.0, 0.0, 0.0))).normalized(); v_ax = d_rad.cross(u_ax).normalized()
            r_grid.append([bm_ligs.verts.new(Vector((cx, cy, cz)) + rad_t * (math.cos(2.0 * math.pi * s / segs_r) * u_ax + math.sin(2.0 * math.pi * s / segs_r) * v_ax)) for s in range(segs_r)])
        for k in range(rings_r - 1):
            for s in range(segs_r):
                sn = (s + 1) % segs_r; bm_ligs.faces.new((r_grid[k][s], r_grid[k][sn], r_grid[k + 1][sn], r_grid[k + 1][s]))
        bm_ligs.faces.new(r_grid[0][::-1]); bm_ligs.faces.new(r_grid[-1])

    # 4. 280 pure refractive stretched teardrop & spherical amber droplets detaching off ligaments & rim
    for bi in range(280):
        az, tier = (2.0 * math.pi * bi / 280.0) + rng.uniform(-0.07, 0.07), bi % 7
        u_b = 0.66 + 0.15 * tier + rng.uniform(-0.05, 0.08)
        rad_b = (_perim_r(az) + 0.15 * math.sin(3.0 * az + 0.7)) * (0.74 + 0.48 * u_b) + rng.uniform(-0.035, 0.045)
        px = -0.040 - (0.17 + 0.15 * rng.random()) * (u_b ** 1.14) + rng.uniform(-0.055, 0.035)
        py, pz = rad_b * math.cos(az) + rng.uniform(-0.028, 0.028), rad_b * math.sin(az) - 0.068 * (u_b ** 1.48) + rng.uniform(-0.028, 0.028)
        drop_r = rng.uniform(0.0030, 0.0064) if tier < 2 else rng.uniform(0.0014, 0.0036)
        elong = rng.uniform(1.30, 2.05) if tier < 3 else rng.uniform(1.06, 1.48)
        rot_m = Vector((-0.42, math.cos(az) * 0.84, math.sin(az) * 0.84)).normalized().to_track_quat("X", "Z").to_matrix().to_4x4()
        bmesh.ops.create_icosphere(bm_beads, subdivisions=2, radius=drop_r, matrix=Matrix.Translation((px, py, pz)) @ rot_m @ Matrix.Diagonal((elong, 0.92, 0.92, 1.0)))

    objs = []
    for nm, bm, s_peak, sub_lv in (("VFX_Fuel_Splash_Disc", bm_disc, 1.04, 2), ("VFX_Fuel_Splash_Core", bm_crown, 1.06, 2),
                                   ("VFX_Fuel_Splash_Ribbons", bm_ligs, 1.08, 1), ("VFX_Fuel_Ligaments", bm_beads, 1.15, 0)):
        ob = HMW.finish_bm(col, nm, bm, mats["fuel_splash_liquid"], smooth=True)
        ob.location = wall_anchor
        if sub_lv > 0:
            sub = ob.modifiers.new("Liquid_Smooth", "SUBSURF"); sub.levels, sub.render_levels = sub_lv, sub_lv
        SA.keyframe_visibility(ob, ((f_hit, C.EV["vapor_cloud_bloom"] + 30),), total_frames=C.TOTAL_FRAMES)
        for f in kfs:
            if f > C.EV["vapor_cloud_bloom"] + 30: continue
            mr = C.shatter_and_vapor_cloud_state(float(f))["mist_r_m"]
            evap = 1.0 - 0.84 * C.smoothstep(float(C.EV["mist_atomize"] + 22), float(C.EV["vapor_cloud_bloom"] + 28), float(f))
            sc = max(0.06, (0.40 + mr * s_peak) * evap); ob.scale = (sc, sc, sc); ob.keyframe_insert("scale", frame=f)
        objs.append(ob)
    return objs
