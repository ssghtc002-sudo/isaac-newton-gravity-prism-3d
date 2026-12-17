"""railgun_vfx_plasma.py — Beat-1A Ionized Muzzle Bore Pre-Charge Shimmer & 4-Layer AgX Mach-7 Muzzle Plasma + Filaments + Sparks (<= 220 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]

import hero_railgun_target as TGT
import railgun_contract as C
import studio_animation as SA


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.visible_shadow = False
    if col not in obj.users_collection:
        col.objects.link(obj)
    obj.parent = parent
    return obj


def _make_tapered_filament(col: Any, name: str, p0: Vector, p1: Vector, r0: float, r1: float, curl: float, seed: int, mat: Any, parent: Any) -> Any:
    """Organic curved, tapering incandescent plasma tongue/filament whipping out of muzzle or bore."""
    rng, steps, segs = random.Random(seed), 22, 8
    dv = p1 - p0
    u_ax = dv.normalized() if dv.length > 1e-6 else Vector((1, 0, 0))
    t1 = u_ax.cross(Vector((0, 0, 1)) if abs(u_ax.z) < 0.85 else Vector((0, 1, 0))).normalized()
    t2 = u_ax.cross(t1).normalized()
    ph1, ph2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, rings = bmesh.new(), []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(steps + 1):
        t = i / steps
        env = math.sin(math.pi * t) * (0.4 + 0.6 * t)
        w1 = curl * env * (0.65 * math.sin(t * 7.5 + ph1) + 0.35 * math.sin(t * 17.0 + ph2))
        w2 = curl * env * (0.65 * math.cos(t * 6.5 + ph2) + 0.35 * math.cos(t * 15.0 + ph1))
        ctr = p0.lerp(p1, t) + t1 * w1 + t2 * w2
        rad = max(0.0012, C.lerp(r0, r1, t ** 0.72) * (0.85 + 0.15 * math.sin(t * 11.0 + ph1)))
        rings.append([bm.verts.new(ctr + (t1 * math.cos(2 * math.pi * j / segs) + t2 * math.sin(2 * math.pi * j / segs)) * rad) for j in range(segs)])
    for i in range(steps):
        u0, u1 = i / steps, (i + 1) / steps
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    return _finish(col, name, bm, mat, parent)


def _make_billowing_plume(
    col: Any, name: str, length: float, r0: float, r1: float, turb: float, seed: int, mat: Any, parent: Any,
    *, segs: int = 40, rings_n: int = 28, flare_exp: float = 0.62,
) -> Any:
    """Multi-lobe turbulent organic plasma plume shell along +X (replaces smooth cotton-cigar cones!)."""
    rng = random.Random(seed)
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    bm, rings = bmesh.new(), []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        # Rapid turbulent muzzle flare + organic flame billows (NEVER a smooth straight cigar!)
        base_r = C.lerp(r0, r1, u ** flare_exp) * (1.0 - 0.18 * (u ** 3.0))
        lobe_wave = 1.0 + 0.22 * math.sin(u * 13.5 + p1) * math.sin(math.pi * u)
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            wob = 1.0 + turb * (
                0.48 * math.sin(3.0 * a + u * 8.5 + p1)
                + 0.34 * math.cos(5.0 * a - u * 13.0 + p2)
                + 0.18 * math.sin(8.0 * a + u * 19.0 + p3)
            ) * math.sin(math.pi * (0.12 + 0.88 * u))
            rr = max(0.005, base_r * lobe_wave * wob)
            ring.append(bm.verts.new((length * u, rr * math.cos(a), rr * math.sin(a))))
        rings.append(ring)
    for i in range(rings_n):
        u0, u1 = i / rings_n, (i + 1) / rings_n
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    return _finish(col, name, bm, mat, parent)


def _make_supersonic_muzzle_plume(
    col: Any, name: str, length: float, r0: float, r1: float, turb: float, seed: int, mat: Any, parent: Any,
    *, segs: int = 44, rings_n: int = 32, flare_exp: float = 0.68, tip_taper: float = 0.34,
    asym_y: float = 0.0, asym_z: float = 0.0,
) -> Any:
    """Smooth directional supersonic railgun plasma torch along +X (ZERO hourglass waist or symmetric shark-fins)."""
    rng = random.Random(seed)
    p1, p2, p3, p4 = (rng.uniform(0.0, 6.28) for _ in range(4))
    bm, rings = bmesh.new(), []
    uv_l = bm.loops.layers.uv.new("UVMap")
    for i in range(rings_n + 1):
        u = i / rings_n
        base_r = C.lerp(r0, r1, u ** flare_exp) * (1.0 - tip_taper * (u ** 2.2))
        cy, cz = asym_y * (u ** 1.45), asym_z * (u ** 1.45)
        env = math.sin(math.pi * (0.06 + 0.90 * u))
        ring = []
        for j in range(segs):
            a = 2.0 * math.pi * j / segs
            wob = 1.0 + turb * (
                0.38 * math.sin(2.0 * a + u * 3.8 + p1) + 0.32 * math.cos(3.0 * a - u * 5.2 + p2)
                + 0.20 * math.sin(5.0 * a + u * 8.4 + p3) + 0.10 * math.cos(7.0 * a - u * 11.0 + p4)
            ) * env
            rr = max(0.008, base_r * wob)
            ring.append(bm.verts.new((length * u, cy + rr * math.cos(a), cz + rr * math.sin(a))))
        rings.append(ring)
    for i in range(rings_n):
        u0, u1 = i / rings_n, (i + 1) / rings_n
        for j in range(segs):
            jn = (j + 1) % segs
            v0, v1 = j / segs, (j + 1) / segs
            f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][jn], rings[i][jn]))
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_l].uv = uv
    return _finish(col, name, bm, mat, parent)


def _set_val_keys(mat: Any, node_name: str, pairs: list[tuple[int, float]]) -> None:
    vn = mat.node_tree.nodes.get(node_name) if (mat and mat.use_nodes) else None
    if vn is None:
        return
    for fi, val in pairs:
        vn.outputs[0].default_value = float(val)
        vn.outputs[0].keyframe_insert("default_value", frame=int(fi))


def build_precharge_and_muzzle_plasma(
    col: Any, mats: dict[str, Any], root: Any, *, add_point_light_fn: Any,
) -> dict[str, Any]:
    """Build Beat-1A ionized copper-blue bore pre-charge shimmer (`0054`) + directional feathered AgX supersonic muzzle torch (`1380`)."""
    # 1. Beat-1A (f=1..126) Ionized copper-blue pre-charge shimmer deep inside muzzle bore (`0054` — LOCKED)
    pc_outer = _make_billowing_plume(col, "VFX_Muzzle_PreChargeGlow", 0.92, 0.048, 0.056, 0.16, 151, mats["muzzle_precharge_glow"], root, segs=24, rings_n=16, flare_exp=0.50)
    pc_core = _make_billowing_plume(col, "VFX_Muzzle_PreChargeCore", 0.78, 0.022, 0.028, 0.14, 152, mats["mach7_plasma_throat"], root, segs=20, rings_n=14, flare_exp=0.50)
    pc_outer.location, pc_core.location = (3.86, 0.0, C.BARREL_Z), (3.98, 0.0, C.BARREL_Z)
    pc_arcs = []
    for ai, (ax, ay, sd) in enumerate(((4.28, -0.028, 161), (4.46, 0.026, 162), (4.60, -0.018, 163), (4.70, 0.016, 164))):
        pa = _make_tapered_filament(col, f"VFX_Muzzle_PreChargeArc_{ai}", Vector((ax, ay, C.RAIL_TOP_Z - 0.040)), Vector((ax + 0.04, -ay * 0.6, C.RAIL_BOT_Z + 0.040)), 0.0044, 0.0020, 0.024, sd, mats["mach7_plasma_throat"], root)
        SA.keyframe_visibility(pa, ((1, 126),), total_frames=C.TOTAL_FRAMES)
        pc_arcs.append(pa)
    for po in (pc_outer, pc_core):
        SA.keyframe_visibility(po, ((1, 126),), total_frames=C.TOTAL_FRAMES)
    _set_val_keys(mats["muzzle_precharge_glow"], "PreCharge_Strength", [(1, 4.8), (31, 6.8), (54, 8.2), (126, 5.4), (127, 0.0)])

    # 2. Beat-4A (f=1338+) 5-Layer Feathered Supersonic Plasma Torch (white-gold/cyan throat -> molten amber flame -> wispy embers)
    f_ex = C.EV["mach7_plasma_crack"]
    throat = _make_supersonic_muzzle_plume(col, "VFX_Mach7_PlasmaThroat", 0.72, 0.080, 0.165, 0.15, 300, mats["muzzle_torch_throat"], root, segs=36, rings_n=24, flare_exp=0.62, tip_taper=0.38)
    core = _make_supersonic_muzzle_plume(col, "VFX_Mach7_MuzzleCore", 1.52, 0.078, 0.215, 0.18, 302, mats["muzzle_torch_core"], root, segs=40, rings_n=28, flare_exp=0.66, tip_taper=0.40, asym_z=0.02)
    flame_mid = _make_supersonic_muzzle_plume(col, "VFX_Mach7_FlameMid", 1.84, 0.098, 0.290, 0.23, 305, mats["muzzle_torch_fire"], root, segs=44, rings_n=30, flare_exp=0.68, tip_taper=0.36, asym_z=-0.045)
    plume = _make_supersonic_muzzle_plume(col, "VFX_Mach7_MuzzlePlume", 2.02, 0.112, 0.345, 0.26, 301, mats["muzzle_torch_fire"], root, segs=48, rings_n=32, flare_exp=0.68, tip_taper=0.34, asym_z=0.055)
    vortex = _make_supersonic_muzzle_plume(col, "VFX_Mach7_MuzzleVortex", 1.88, 0.122, 0.410, 0.28, 309, mats["muzzle_torch_wisps"], root, segs=44, rings_n=30, flare_exp=0.64, tip_taper=0.30, asym_y=-0.025, asym_z=0.075)
    throat.location = core.location = flame_mid.location = plume.location = vortex.location = C.MUZZLE_EXIT_POS
    for obj, dur in ((throat, 128), (core, 145), (flame_mid, 160), (plume, 170), (vortex, 160)):
        SA.keyframe_visibility(obj, ((f_ex - 1, f_ex + dur),), total_frames=C.TOTAL_FRAMES)

    # 2b. Six organic asymmetric fiery flame tongues trailing forward along +X from muzzle blast sheath
    tongue_specs = (
        (0.14, 0.04, 0.13, 2.08, -0.06, 0.32, 0.088, 0.012, 0.11, 511, "muzzle_torch_fire"),
        (0.18, -0.08, 0.11, 1.82, -0.14, 0.24, 0.074, 0.010, 0.09, 512, "muzzle_torch_wisps"),
        (0.12, 0.07, -0.12, 2.16, 0.09, -0.26, 0.084, 0.012, 0.10, 513, "muzzle_torch_fire"),
        (0.22, -0.09, -0.10, 1.72, -0.15, -0.22, 0.070, 0.010, 0.09, 514, "muzzle_torch_wisps"),
        (0.10, -0.11, 0.04, 2.28, -0.10, 0.12, 0.080, 0.010, 0.08, 515, "muzzle_torch_fire"),
        (0.26, 0.05, -0.04, 2.38, 0.04, -0.11, 0.072, 0.009, 0.07, 516, "muzzle_torch_wisps"),
    )
    tongues = []
    for ti, (x0, y0, z0, x1, y1, z1, r0, r1, cl, sd, mkey) in enumerate(tongue_specs):
        p0, p1 = Vector(C.MUZZLE_EXIT_POS) + Vector((x0, y0, z0)), Vector(C.MUZZLE_EXIT_POS) + Vector((x1, y1, z1))
        tg = _make_tapered_filament(col, f"VFX_Muzzle_FlameTongue_{ti:02d}", p0, p1, r0, r1, cl, sd, mats[mkey], root)
        SA.keyframe_visibility(tg, ((f_ex - 1, f_ex + 150),), total_frames=C.TOTAL_FRAMES)
        tongues.append(tg)

    # 3. Twelve organic tapered plasma filaments/tongues whipping radially & forward out of muzzle
    rng_m, m_arcs = random.Random(410), []
    for i in range(12):
        ang = 2.0 * math.pi * i / 12.0 + rng_m.uniform(-0.18, 0.18)
        dist_x, rad_out = rng_m.uniform(0.95, 2.25), rng_m.uniform(0.18, 0.48)
        p0 = Vector(C.MUZZLE_EXIT_POS) + Vector((0.02, 0.06 * math.cos(ang), 0.06 * math.sin(ang)))
        p1 = Vector(C.MUZZLE_EXIT_POS) + Vector((dist_x, rad_out * math.cos(ang), rad_out * math.sin(ang)))
        mat_f = mats["muzzle_copper_arc"] if (i % 3 != 0) else mats["mach7_plasma_core"]
        arc = _make_tapered_filament(col, f"VFX_Muzzle_PlasmaFilament_{i:02d}", p0, p1, rng_m.uniform(0.014, 0.026), 0.0018, rng_m.uniform(0.07, 0.14), 420 + i, mat_f, root)
        SA.keyframe_visibility(arc, ((f_ex - 1, f_ex + 125),), total_frames=C.TOTAL_FRAMES)
        m_arcs.append(arc)

    # 4. 160 dense molten amber-gold & white-hot streaking sparks bursting radially out of muzzle
    m_sparks = []
    for si in range(160):
        is_up = (si % 2 == 0)
        ang = rng_m.uniform(0.18, math.pi - 0.18) if is_up else rng_m.uniform(math.pi + 0.18, 2.0 * math.pi - 0.18)
        tier = si % 3
        spd = rng_m.uniform(4.2, 7.6) if tier == 0 else (rng_m.uniform(7.2, 11.8) if tier == 1 else rng_m.uniform(10.5, 16.5))
        s_len = rng_m.uniform(0.045, 0.095) if tier == 0 else (rng_m.uniform(0.095, 0.185) if tier == 1 else rng_m.uniform(0.18, 0.32))
        s_rad = rng_m.uniform(0.0028, 0.0052) if tier == 0 else rng_m.uniform(0.0046, 0.0085)
        cone_s = rng_m.uniform(0.20, 0.62)
        vx = spd * rng_m.uniform(0.76, 1.0)
        vy = math.cos(ang) * spd * cone_s * 0.72
        vz = math.sin(ang) * spd * cone_s + (rng_m.uniform(0.90, 2.25) if is_up else -rng_m.uniform(0.35, 1.30))
        sp = TGT._make_spark_streak(col, f"VFX_Muzzle_Spark_{si:03d}", s_len, s_rad, mats["armor_spall_sparks"], root)
        f0 = f_ex + (si % 38)
        for df in (0, 10, 24, 44, 72, 104):
            fi, dt = min(C.TOTAL_FRAMES, f0 + df), df / float(C.FPS)
            sp.location = (C.BARREL_MUZZLE_X + 0.05 + vx * dt, vy * dt, max(0.25, C.BARREL_Z + vz * dt - 1.2 * dt * dt))
            sp.rotation_euler = Vector((vx, vy, vz - 2.4 * dt)).normalized().to_track_quat("X", "Z").to_euler("XYZ")
            sp.keyframe_insert("location", frame=fi); sp.keyframe_insert("rotation_euler", frame=fi)
        SA.set_fcurve_interp(sp, "LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(sp, ((f0, min(C.TOTAL_FRAMES, f0 + 102)),), total_frames=C.TOTAL_FRAMES)
        m_sparks.append(sp)

    # 5. Hypersonic dart Mach-7 feathered shock cones, nose compression collar & molten tail wake (`1380`..`1830`)
    slip = _make_billowing_plume(col, "VFX_Dart_Slipstream", 1.28, 0.024, 0.095, 0.14, 303, mats["dart_slipstream"], root, segs=24, rings_n=18)
    tail = _make_billowing_plume(col, "VFX_Dart_PlasmaTail", 1.65, 0.036, 0.132, 0.22, 304, mats["mach7_plasma_plume"], root, segs=24, rings_n=18)
    m_out = _make_supersonic_muzzle_plume(col, "VFX_Dart_MachCone_Outer", 1.95, 0.028, 0.44, 0.08, 321, mats["mach7_shock_cone"], root, segs=36, rings_n=20, flare_exp=0.88, tip_taper=0.05)
    m_in = _make_supersonic_muzzle_plume(col, "VFX_Dart_MachCone_Inner", 1.35, 0.018, 0.24, 0.06, 322, mats["mach7_shock_cone"], root, segs=32, rings_n=16, flare_exp=0.85, tip_taper=0.04)
    for d_fx in (slip, tail, m_out, m_in):
        d_fx.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
        SA.keyframe_visibility(d_fx, ((f_ex, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    lt_m = add_point_light_fn(col, "VFX_Muzzle_FlashLight", (5.55, -0.55, C.BARREL_Z), (1.0, 0.48, 0.08), 0.45, root)
    f_p1 = C.EV["armor_plate1_punch"]
    for fi in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((f_ex - 2, f_ex + 80), (f_p1 - 6, C.TOTAL_FRAMES))):
        pk = C.projectile_kinematics(float(fi))
        pf, dx = pk["plasma"], pk["dart_x"]
        throat.scale = (0.35 + 0.85 * pf, 0.40 + 0.72 * pf, 0.40 + 0.72 * pf)
        core.scale = (0.30 + 0.88 * pf, 0.34 + 0.74 * pf, 0.34 + 0.74 * pf)
        flame_mid.scale = (0.34 + 0.88 * pf, 0.38 + 0.76 * pf, 0.38 + 0.76 * pf)
        plume.scale = (0.32 + 0.92 * pf, 0.38 + 0.78 * pf, 0.38 + 0.78 * pf)
        vortex.scale = (0.36 + 0.90 * pf, 0.44 + 0.80 * pf, 0.44 + 0.80 * pf)
        for obj in (throat, core, flame_mid, plume, vortex):
            obj.keyframe_insert("scale", frame=fi)
        slip.location, tail.location = (dx + 0.03, 0.0, C.BARREL_Z), (dx - 0.02, 0.0, C.BARREL_Z)
        m_out.location, m_in.location = (dx + C.DART_NOSE_OFFSET - 0.04, 0.0, C.BARREL_Z), (dx + C.DART_NOSE_OFFSET + 0.01, 0.0, C.BARREL_Z)
        for d_fx in (slip, tail, m_out, m_in):
            d_fx.keyframe_insert("location", frame=fi)
        lt_m.data.energy = 5800.0 * pf
        lt_m.data.keyframe_insert("energy", frame=fi)
    for d_fx in (slip, tail, m_out, m_in):
        SA.set_fcurve_interp(d_fx, "LINEAR", data_paths=("location",))

    _set_val_keys(mats["mach7_plasma_plume"], "Plume_Intensity", [(fi, 0.60 + 0.75 * C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, C.TOTAL_FRAMES + 1, 6)])
    _set_val_keys(mats["mach7_shock_cone"], "Shock_Cone_Str", [(1, 0.0), (f_ex - 2, 0.0), (f_ex + 4, 1.35), (f_p1, 1.55), (C.EV["armor_plate3_punch"], 2.10), (C.TOTAL_FRAMES, 1.65)])
    _set_val_keys(mats["mach7_plasma_throat"], "Throat_Strength", [(1, 8.5), (126, 8.5), (127, 0.0)])
    for mk, vn in (("muzzle_torch_throat", "Torch_Throat_Str"), ("muzzle_torch_core", "Torch_Core_Str"), ("muzzle_torch_fire", "Torch_Fire_Str"), ("muzzle_torch_wisps", "Torch_Wisp_Str")):
        _set_val_keys(mats[mk], vn, [(fi, C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, min(C.TOTAL_FRAMES, f_ex + 185), 6)])
    _set_val_keys(mats["muzzle_copper_arc"], "Muzzle_Arc_Strength", [(fi, 13.5 * C.projectile_kinematics(float(fi))["plasma"]) for fi in range(f_ex - 4, C.TOTAL_FRAMES + 1, 6)])
    return {
        "precharge_glow": [pc_outer, pc_core, *pc_arcs], "muzzle_throat": throat, "muzzle_plume": plume,
        "muzzle_vortex": vortex, "muzzle_core": core, "muzzle_shock": flame_mid, "muzzle_tongues": tongues,
        "muzzle_arcs": m_arcs, "muzzle_sparks": m_sparks, "dart_slipstream": slip, "dart_tail": tail,
        "dart_mach_cones": [m_out, m_in], "muzzle_light": lt_m,
    }
