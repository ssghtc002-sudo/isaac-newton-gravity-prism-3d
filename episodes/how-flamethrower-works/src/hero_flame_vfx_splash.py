"""hero_flame_vfx_splash.py — Broken-Up Burning Concrete Napalm Splash, Flaming Lower Drips, Black Smoke & Radial Embers (<= 210 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import flamethrower_contract as C
import studio_animation as SA


def build_concrete_splash_and_drips(col: Any, mats: dict[str, Any], parent: Any, vfx_mod: Any) -> dict[str, Any]:
    """Flush (<=1.8mm) pitch-black charred tar film + 9 slender glossy rivulets + chaotic wall flames & locked smoke."""
    wx, wz, f_hit = C.WALL_X - 0.0004, C.WALL_HIT_Z, C.EV["concrete_splash"]

    # Animate Mat_FT_Concrete_Wall Scorch_Strength (0 before impact -> 1.0 bold blackened concrete scorch halo!)
    wall_mat = mats.get("concrete_wall")
    if wall_mat and wall_mat.use_nodes:
        sc_n = wall_mat.node_tree.nodes.get("Scorch_Strength")
        if sc_n is not None:
            for fi, sv in ((1, 0.0), (f_hit - 2, 0.0), (f_hit + 12, 0.62), (f_hit + 36, 0.96), (1520, 1.0), (C.TOTAL_FRAMES, 1.0)):
                sc_n.outputs[0].default_value = sv
                sc_n.outputs[0].keyframe_insert("default_value", frame=fi)

    # Flush (1.8mm) irregular pitted pitch-black charred tar film adhering seamlessly to concrete (ZERO cutout shadow!)
    gel_patch = vfx_mod.make_viscous_splat(
        "VFX_ConcreteGelSplash", (0.0018, 0.36, 0.28), mats["splash_gel"], col,
        subdiv=4, amp=0.22, seed=2.7, smooth_pool=True, parent=parent,
    )
    gel_patch.location, gel_patch.rotation_euler = (wx, -0.02, wz - 0.02), (math.radians(-11.0), 0.0, 0.0)
    gel_patch.visible_shadow = False
    SA.keyframe_visibility(gel_patch, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    # 7 flush (1.3-1.8mm) streaked pitch-black tar arms + 16 radial perimeter droplets (visible_shadow=False)
    sats = []
    for si, (sy, sz, sx_t, ry, rz, rx_deg) in enumerate((
        (-0.34,  0.14, 0.0017, 0.22, 0.085,  28.0), ( 0.30,  0.15, 0.0016, 0.20, 0.080, -34.0),
        (-0.26, -0.22, 0.0018, 0.19, 0.115, -42.0), ( 0.24, -0.20, 0.0017, 0.15, 0.165,  22.0),
        (-0.08,  0.24, 0.0015, 0.13, 0.125,  14.0), ( 0.08, -0.26, 0.0018, 0.18, 0.105, -18.0),
        (-0.46, -0.05, 0.0014, 0.14, 0.062,  16.0),
    )):
        sat = vfx_mod.make_viscous_splat(
            f"VFX_ConcreteSplatLobe_{si}", (sx_t, ry, rz), mats["splash_gel"], col,
            subdiv=4, amp=0.24, seed=4.5 + si * 2.3, smooth_pool=True, parent=parent,
        )
        sat.location, sat.rotation_euler = (wx, sy, wz + sz), (math.radians(rx_deg), 0.0, 0.0)
        sat.visible_shadow = False
        SA.keyframe_visibility(sat, [(f_hit + 1 + (si % 2), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        sats.append(sat)

    for di, (sy, sz, ry, rz, rx_deg) in enumerate((
        (-0.54,  0.22, 0.044, 0.018,  26.0), (-0.60, -0.12, 0.038, 0.016, -16.0),
        (-0.46, -0.34, 0.046, 0.020, -42.0), ( 0.46,  0.26, 0.042, 0.018, -32.0),
        ( 0.54,  0.04, 0.046, 0.018,   6.0), ( 0.44, -0.25, 0.040, 0.019,  36.0),
        ( 0.32, -0.44, 0.028, 0.038,  16.0), (-0.18,  0.38, 0.024, 0.040, -14.0),
        ( 0.18,  0.36, 0.026, 0.036,  20.0), ( 0.56, -0.14, 0.030, 0.015, -15.0),
        (-0.36,  0.34, 0.034, 0.016,  44.0), ( 0.36,  0.34, 0.032, 0.015, -46.0),
        (-0.56,  0.04, 0.032, 0.014,   4.0), ( 0.50, -0.36, 0.026, 0.020,  48.0),
        (-0.28, -0.44, 0.022, 0.032, -24.0), ( 0.04,  0.42, 0.018, 0.032,   5.0),
    )):
        sd = vfx_mod.make_viscous_splat(
            f"VFX_ImpactSatDrop_{di:02d}", (0.0012, ry, rz), mats["splash_gel"], col,
            subdiv=3, amp=0.18, seed=13.7 + di * 1.9, smooth_pool=True, parent=parent,
        )
        sd.location, sd.rotation_euler = (wx, sy, wz + sz), (math.radians(rx_deg), 0.0, 0.0)
        sd.visible_shadow = False
        SA.keyframe_visibility(sd, [(f_hit + 2 + (di % 3), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        sats.append(sd)

    # 9 flush slender pitch-black glossy tar rivulets (<=1.8mm thick, ZERO pale wax drips or cutout drop shadow!)
    drips = []
    for i, (dy, dz0, len_m, wy_r, sx_d) in enumerate((
        (-0.36, -0.06, 0.44, 0.012, 0.0015), (-0.30, -0.10, 0.58, 0.014, 0.0016), (-0.23, -0.09, 0.66, 0.015, 0.0017),
        (-0.13, -0.07, 0.74, 0.016, 0.0018), (-0.02, -0.10, 0.56, 0.013, 0.0016), ( 0.10, -0.08, 0.70, 0.016, 0.0018),
        ( 0.22, -0.09, 0.52, 0.013, 0.0016), ( 0.29, -0.08, 0.60, 0.014, 0.0016), ( 0.35, -0.05, 0.38, 0.011, 0.0014),
    )):
        dr = vfx_mod.make_viscous_splat(
            f"VFX_ConcreteDrip_{i:02d}", (sx_d, wy_r, 0.48), mats["splash_gel"], col,
            subdiv=4, amp=0.08, seed=7.3 + i * 2.1, bulbous_drip=True, parent=parent,
        )
        dr.visible_shadow = False
        SA.keyframe_visibility(dr, [(f_hit + 2 + (i % 3), C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        drips.append((dr, dy, dz0, len_m))

    # Chaotic jagged upper wall flame tongues + delicate slender amber-orange licking rim wisps along tar rivulets
    core_m, fire_m = mats.get("splash_fire_core", mats["splash_fire"]), mats["splash_fire"]
    tongues = []
    for i, (ty, tz0, th, rx, ry, lean, roll_deg, is_lower, is_core) in enumerate((
        (-0.04,  0.02, 0.72, 0.085, 0.135,  0.14,  10.0, False, True),
        ( 0.04,  0.08, 1.56, 0.130, 0.215,  0.22, -12.0, False, False),
        (-0.34,  0.04, 0.96, 0.095, 0.145, -0.26,  24.0, False, False),
        (-0.20,  0.16, 1.34, 0.105, 0.165, -0.14,  14.0, False, False),
        ( 0.30,  0.02, 0.86, 0.090, 0.135,  0.28, -26.0, False, False),
        ( 0.18,  0.18, 1.22, 0.100, 0.155,  0.18, -16.0, False, False),
        (-0.10,  0.28, 1.06, 0.085, 0.130, -0.06,   8.0, False, False),
        ( 0.12,  0.06, 0.58, 0.075, 0.110,  0.12, -18.0, False, True),
        (-0.28, -0.22, 0.32, 0.028, 0.046, -0.08,  14.0, True,  False),
        ( 0.26, -0.20, 0.30, 0.028, 0.044,  0.08, -14.0, True,  False),
    )):
        loc = (wx - (0.058 if is_core else (0.024 if is_lower else 0.082)) - 0.012 * (i % 3), ty, wz + tz0)
        tg = vfx_mod.make_billowing_flame_plume(
            f"VFX_ConcreteFlamePlume_{i:02d}", th, rx, ry, core_m if is_core else fire_m, col,
            seed=3.7 + i * 2.9, lean_y=lean, lean_x=-0.12, parent=parent,
        )
        tg.location, tg.rotation_euler = loc, (math.radians(roll_deg), 0.0, 0.0)
        if hasattr(tg, "visible_glossy"):
            tg.visible_glossy = False
        SA.keyframe_visibility(tg, [(f_hit, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        tongues.append((tg, i, is_lower))

    # 5 locked billowing dark charcoal/black hydrocarbon smoke plumes rising up the scorched concrete wall (UNTOUCHED!)
    wall_soot = []
    for i, (sy, sz, sr, sh) in enumerate((
        (-0.28, 0.34, 0.25, 1.75), (-0.10, 0.44, 0.32, 2.15), (0.04, 0.52, 0.36, 2.35),
        ( 0.22, 0.38, 0.28, 1.90), ( 0.00, 0.26, 0.24, 1.65),
    )):
        sw = vfx_mod.make_soot_wisp(f"VFX_WallSoot_{i}", sh, sr, mats["soot_wisp"], col, 9.1 + i * 2.1, drift_x=-0.18)
        sw.location = (wx - 0.15 - 0.03 * (i % 3), sy, wz + sz)
        SA.keyframe_visibility(sw, [(f_hit + 4, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        wall_soot.append(sw)

    # Warm firelight glow with crisp subtle glossy glint (spec_fac=0.16) on wet pitch-black tar while scorched concrete stays matte
    wall_light = vfx_mod.make_point_light(
        "VFX_WallContactGlow", (C.WALL_X - 0.78, -0.32, wz + 0.16), (1.0, 0.36, 0.025), 0.34, col, spec_fac=0.16, hide_glossy=False,
    )
    for fi in sorted(set(range(f_hit - 2, C.TOTAL_FRAMES + 1, 6)) | {1, f_hit, 1520, 1562, 1644, C.TOTAL_FRAMES}):
        st = C.concrete_splash_state(float(fi))
        r_s, b_i = max(0.04, st["radius_m"] / 0.52), st["burn_intensity"]
        drip_f = C.clamp(st["drip_m"] / 0.37, 0.0, 1.0)
        gel_patch.scale = (1.0, r_s, r_s * 0.92)
        gel_patch.keyframe_insert("scale", frame=fi)
        for sat in sats:
            sat.scale = (1.0, r_s * 0.94, r_s * 0.94)
            sat.keyframe_insert("scale", frame=fi)
        wall_light.data.energy = 285.0 * b_i * (0.88 + 0.16 * math.sin(fi * 0.62))
        wall_light.data.keyframe_insert("energy", frame=fi)
        for tg, ti, is_lower in tongues:
            tf = 0.88 + 0.20 * math.sin(fi * 0.54 + ti * 1.3)
            lmul = (0.58 + 0.42 * drip_f) if is_lower else r_s
            sc_t = (max(0.06, b_i * lmul), max(0.06, b_i * lmul * tf), max(0.06, b_i * (0.84 + 0.22 * tf)))
            tg.scale = sc_t
            tg.keyframe_insert("scale", frame=fi)
        for idx, (dr, dy, dz0, len_m) in enumerate(drips):
            cur_len = len_m * (0.48 + 0.52 * drip_f)
            dr.location = (wx, dy, wz + dz0 - 0.46 * cur_len)
            dr.scale = (max(0.1, b_i), max(0.1, b_i * (0.94 + 0.06 * math.sin(fi * 0.45 + idx))), max(0.06, b_i * cur_len))
            dr.keyframe_insert("location", frame=fi)
            dr.keyframe_insert("scale", frame=fi)
    return {
        "gel_patch": gel_patch, "fire_blanket": tongues[0][0],
        "fire_tongues": [t[0] for t in tongues], "drips": [d[0] for d in drips],
        "wall_soot": wall_soot, "wall_light": wall_light,
    }


def build_sparks_and_droplets(col: Any, mats: dict[str, Any], vfx_mod: Any) -> list[Any]:
    """72 needle-thin amber-gold muzzle sparks (f=1170), 64 locked 360-deg wall sparks (f=1520) & dark glossy crude-tar droplets."""
    items: list[Any] = []
    for i in range(152):
        is_muzzle, is_wall = (i < 72), (72 <= i < 136)
        h1, h2 = vfx_mod.hash_val(i * 3.7 + 1.1), vfx_mod.hash_val(i * 7.3 + 2.9)
        h3, h4 = vfx_mod.hash_val(i * 11.9 + 5.3), vfx_mod.hash_val(i * 17.1 + 8.7)
        if is_muzzle:
            rad, slen = 0.00075 + 0.00090 * (h1 ** 1.5), 0.016 + 0.028 * (h2 ** 1.1)
            f0, dur = 1142 + int(h3 * 26), int(34 + 28 * h4)  # Guaranteed 100% active at f=1170!
        elif is_wall:
            rad, slen = 0.0016 + 0.0022 * (h1 ** 1.5), 0.014 + 0.026 * (h2 ** 1.2)
            f0, dur = 1488 + int(h3 * 28), int(36 + 30 * h4)  # Guaranteed 100% active at f=1520!
        else:
            rad, slen = 0.0015 + 0.0022 * (h1 ** 1.5), 0.012 + 0.022 * (h2 ** 1.3)
            f0, dur = C.EV["muzzle_ignite"] + 30 + int(h3 * 220), int(34 + 30 * h4)
        sp = vfx_mod.make_viscous_splat(f"VFX_Spark_{i:03d}", (slen, rad, rad), mats["spark_amber"], col, subdiv=2, amp=0.06, seed=i * 1.9)
        ang_360 = math.tau * ((i - 72) / 64.0 + 0.08 * (h1 - 0.5)) if is_wall else math.tau * h1
        az, el = (h1 - 0.5) * 2.2, (h2 - 0.55) * 1.40
        spd, grav = 0.72 + 1.55 * h4, 0.55 + 0.95 * h3
        u_spawn = (0.003 + 0.044 * (h2 ** 1.05)) if is_muzzle else (0.06 + 0.80 * h1)
        arc_base = vfx_mod.serpentine_arc_pt(u_spawn)
        SA.keyframe_visibility(sp, [(f0, min(C.TOTAL_FRAMES, f0 + dur))], total_frames=C.TOTAL_FRAMES)

        def _pos(u: float, muz: bool = is_muzzle, wall: bool = is_wall, a: float = az, e: float = el,
                 a360: float = ang_360, s: float = spd, g: float = grav, ab: Vector = arc_base) -> Vector:
            if wall:
                r_out = (0.35 + 1.55 * s) * (u ** 0.82)
                vx = -0.25 - 1.05 * s * (0.35 + 0.65 * abs(math.cos(a360)))
                vy = r_out * math.cos(a360)
                vz = r_out * math.sin(a360) - 1.15 * g * u * u
                return Vector((C.WALL_X - 0.06 + vx * u, vy, max(0.02, C.WALL_HIT_Z + 0.02 + vz)))
            if muz:
                return ab + Vector((0.88 * s * u, 0.18 * math.sin(a) * u, 0.28 * math.sin(e) * u - 0.44 * g * u * u))
            return ab + Vector((1.75 * s * u, 0.34 * math.sin(a) * u, 0.28 * math.sin(e) * u - 0.70 * g * u * u))

        for step in range(0, dur + 1, 3):
            fi, u = min(C.TOTAL_FRAMES, f0 + step), step / float(dur)
            p0, vel = _pos(u), _pos(min(1.0, u + 0.03)) - _pos(u)
            sp.location = p0
            if vel.length > 1e-5:
                sp.rotation_euler = vel.normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi)
            sp.keyframe_insert("rotation_euler", frame=fi)
        items.append(sp)

    # 12 glossy pitch-black crude-tar droplets shearing off the underside of near-muzzle jet (f=1170) + 8 wall droplets (f=1520)
    for j in range(20):
        is_wall, k = (j >= 12), (j - 12 if j >= 12 else j)
        dr = vfx_mod.make_viscous_splat(
            f"VFX_FlameDrop_{j:02d}", (0.0145 + 0.0035 * (k % 3), 0.0068, 0.0068) if not is_wall else (0.0105 + 0.0030 * (k % 3), 0.0052, 0.0052),
            mats["burning_liquid_core"] if is_wall else mats.get("muzzle_tar_jet", mats["burning_liquid_core"]), col,
            subdiv=2 if is_wall else 3, amp=0.14 if is_wall else 0.22, seed=11.0 + j,
        )
        wake = vfx_mod.make_viscous_splat(
            f"VFX_FlameDropWake_{j:02d}", (0.015, 0.0022, 0.0022),
            mats["spark_amber"], col, subdiv=2, amp=0.06, seed=31.0 + j,
        )
        f0, dur = ((1496 + k * 2) if is_wall else (1150 + (k % 5) * 3)), 40
        SA.keyframe_visibility(dr, [(f0, min(C.TOTAL_FRAMES, f0 + dur))], total_frames=C.TOTAL_FRAMES)
        wake_ranges = [(f0, min(C.TOTAL_FRAMES, f0 + dur))] if (is_wall or k >= 5) else []
        SA.keyframe_visibility(wake, wake_ranges, total_frames=C.TOTAL_FRAMES)
        p_orig = Vector((C.WALL_X - 0.08, -0.32 + 0.09 * k, C.WALL_HIT_Z + 0.06)) if is_wall else (
            vfx_mod.serpentine_arc_pt(0.0045 + 0.034 * (k / 11.0)) + Vector((0.0, -0.008 * (k % 3 - 1), -0.020 - 0.006 * (k % 3)))
        )
        vx, vy, vz0 = (
            (-0.68 - 0.28 * (k % 3), -0.48 + 0.14 * k, 0.40 + 0.22 * (k % 3))
            if is_wall else (0.92 + 0.28 * (k % 3), -0.06 + 0.012 * k, -0.14 - 0.06 * (k % 3))
        )
        for step in range(0, dur + 1, 3):
            fi, t = min(C.TOTAL_FRAMES, f0 + step), step / float(C.FPS)
            p0, vel = p_orig + Vector((vx * t, vy * t, vz0 * t - 4.9 * t * t)), Vector((vx, vy, vz0 - 9.8 * t))
            v_dir = vel.normalized() if vel.length > 1e-5 else Vector((1.0, 0.0, 0.0))
            rot = v_dir.to_track_quat("X", "Z").to_euler("XYZ")
            dr.location, dr.rotation_euler = (p0.x, p0.y, max(0.02, p0.z)), rot
            wake.location, wake.rotation_euler = (p0.x - v_dir.x * 0.014, p0.y - v_dir.y * 0.014, max(0.02, p0.z - v_dir.z * 0.014)), rot
            for obj in (dr, wake):
                obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        items.extend((dr, wake))
    return items
