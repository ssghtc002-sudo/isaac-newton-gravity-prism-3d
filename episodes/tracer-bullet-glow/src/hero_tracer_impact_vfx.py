"""hero_tracer_impact_vfx.py — Smooth Organic Cavitation Tunnel, Razor-Thin Open Mach Cones, Kevlar Shards & Ballistic Sparks (<= 195 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import hero_tracer_skull as SK
import studio_animation as SA
import tracer_contract as C


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)


def _open_lathe_uv(name: str, x_fn: Any, r_fn: Any, nu: int, nc: int, mat: Any, col: Any, parent: Any, subdiv: int = 1) -> Any:
    """Build open-ended zero-pole surface of revolution (`end_fill_type=NOTHING`) with clean `(u, v)` UV for longitudinal fade."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []
    for iu in range(nu + 1):
        u = iu / float(nu)
        x = x_fn(u)
        row = []
        for k in range(nc):
            th = k * math.tau / nc
            rad = max(0.001, r_fn(u, th))
            row.append(bm.verts.new((x, rad * math.cos(th), rad * math.sin(th))))
        rings.append(row)
    for iu in range(nu):
        u0, u1 = iu / float(nu), (iu + 1) / float(nu)
        for k in range(nc):
            kn = (k + 1) % nc
            v0, v1 = k / float(nc), (k + 1) / float(nc)
            fc = bm.faces.new((rings[iu][k], rings[iu][kn], rings[iu + 1][kn], rings[iu + 1][k]))
            fc.smooth = True
            for lp, uv in zip(fc.loops, ((u0, v0), (u0, v1), (u1, v1), (u1, v0))):
                lp[uv_layer].uv = uv
    return SK.finish_mesh(name, bm, mat, col, parent=parent, cast_shadow=False, subdiv=subdiv)


def _build_exit_mach_cone(col: Any, mat: Any, parent: Any) -> Any:
    """Razor-thin open-ended feathered supersonic Mach shock cone (`end_fill_type=NOTHING`, max alpha <= 0.26, ZERO beige center!)."""
    cone = _open_lathe_uv(
        "VFX_Exit_Shockwave_Cone",
        lambda u: u,
        lambda u, th: (0.016 + 0.088 * (u ** 0.85)) * (1.0 + 0.035 * math.sin(3.0 * th + 4.0 * u)),
        nu=28, nc=32, mat=mat, col=col, parent=parent, subdiv=1,
    )
    for f in sorted(set(range(874, C.TOTAL_FRAMES + 1, 3)) | {874, 880, 895, 905, 935, C.TOTAL_FRAMES}):
        u = C.clamp((f - 874.0) / 86.0, 0.0, 1.0)
        clen = C.lerp(0.040, 0.280, u ** 0.70)
        sw = C.lerp(0.45, 1.15, u ** 0.65) * (1.0 - 0.35 * C.smoothstep(910.0, 960.0, float(f)))
        _key(cone, f, loc=(C.HELMET_EXIT_X - C.HEAD_CENTER_X + 0.006, 0.0, 0.0), rot=(0.08 * (f - 874), 0.0, 0.0), scale=(clen, sw, sw))
    SA.set_fcurve_interp(cone, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(cone, [(874, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    return cone


def build_impact_vfx(col: Any, imats: dict[str, Any], impact_root: Any) -> dict[str, Any]:
    """Build smooth hydrodynamic skull cavitation tunnel, razor-thin Mach rings/cone, sharp Kevlar shards, sparks & bone splinters."""
    tf = C.TOTAL_FRAMES
    rng = random.Random(9070)

    # 1. Smooth Tapered Hydrodynamic Cavitation Tunnel (ZERO vertical accordion ribs! Bullet & crimson tail crystal-clear inside!)
    tunnel = _open_lathe_uv(
        "VFX_Skull_Shockwave_Tunnel",
        lambda u: u,
        lambda u, th: (0.0085 + 0.0155 * (max(0.0, math.sin(math.pi * (u ** 0.78))) ** 0.85)) * (1.0 + 0.045 * math.sin(3.0 * th + 5.0 * u) + 0.025 * math.cos(2.0 * th - 7.0 * u)),
        nu=40, nc=32, mat=imats["shock_tunnel"], col=col, parent=impact_root, subdiv=2,
    )
    for f in sorted(set(range(826, tf + 1, 2)) | {826, 835, 855, 875, 905, tf}):
        ff = float(f)
        x_end = min(C.HELMET_EXIT_X + 0.022, max(C.SKULL_ENTRY_X + 0.018, C.bullet_x(ff) + 0.032))
        tlen = max(0.018, x_end - (C.SKULL_ENTRY_X - 0.006))
        sw = 0.76 + 0.34 * C.smoothstep(828.0, 872.0, ff) * (1.0 - 0.48 * C.smoothstep(882.0, 922.0, ff))
        _key(tunnel, f, loc=(C.SKULL_ENTRY_X - 0.006 - C.HEAD_CENTER_X, 0.0, 0.0), rot=(0.09 * (f - 826), 0.0, 0.0), scale=(tlen, sw, sw))
    SA.set_fcurve_interp(tunnel, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(tunnel, [(826, tf)], total_frames=tf)

    # 2. Razor-Thin Open-Ended Supersonic Entry & Exit Shock Rings (ZERO thick donuts! ZERO opaque center!)
    entry_ring = _open_lathe_uv(
        "VFX_Entry_ShockRing",
        lambda u: -0.022 * u,
        lambda u, th: 0.018 + 0.046 * (u ** 0.82),
        nu=18, nc=36, mat=imats["shock_ring"], col=col, parent=impact_root, subdiv=1,
    )
    exit_ring = _open_lathe_uv(
        "VFX_Exit_ShockRing",
        lambda u: 0.036 * u,
        lambda u, th: 0.020 + 0.062 * (u ** 0.80),
        nu=18, nc=36, mat=imats["shock_ring"], col=col, parent=impact_root, subdiv=1,
    )
    for obj, f0, f1, x_off, s0, s1 in (
        (entry_ring, 824, 858, C.HELMET_ENTRY_X - C.HEAD_CENTER_X - 0.004, 0.35, 1.55),
        (exit_ring, 874, 938, C.HELMET_EXIT_X - C.HEAD_CENTER_X + 0.008, 0.38, 1.95),
    ):
        for f in range(f0, f1 + 1, 2):
            u = C.clamp((f - f0) / max(1.0, float(f1 - f0)), 0.0, 1.0)
            s = C.lerp(s0, s1, u ** 0.70)
            dx = (0.036 * u) if f0 > 850 else (-0.018 * u)
            _key(obj, f, loc=(x_off + dx, 0.0, 0.0), rot=(0.10 * (f - f0), 0.0, 0.0), scale=(0.80 + 0.65 * u, s, s))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
    exit_cone = _build_exit_mach_cone(col, imats["shock_ring"], impact_root)

    # 3. Crisp High-Velocity Ballistic Sparks, Sharp Angular Dark Kevlar Helmet Shards & Dry-Ivory Bone Micro-Splinters
    def _spray_burst(
        name: str, count: int, f0: int, f1: int, x_w: float, dir_x: float,
        v_lo: float, v_hi: float, c_lo: float, c_hi: float, mat_pair: Any, kind: str,
        grav: float = 1.40, bone_ratio: float = 0.0,
    ) -> list[Any]:
        objs: list[Any] = []
        for idx in range(count):
            ang = idx * 2.39996 + rng.uniform(-0.30, 0.30)
            cone = rng.uniform(c_lo, c_hi)
            spd = rng.uniform(v_lo, v_hi)
            vx, vy, vz = dir_x * math.cos(cone) * spd, math.sin(cone) * math.cos(ang) * spd, math.sin(cone) * math.sin(ang) * spd
            bm_p = bmesh.new()
            if kind == "spark":
                slen, sth = rng.uniform(0.022, 0.068), rng.uniform(0.00055, 0.00110)
                bmesh.ops.create_icosphere(bm_p, subdivisions=1, radius=1.0, matrix=Matrix.Diagonal((slen, sth, sth, 1.0)))
                obj = SK.finish_mesh(f"{name}_{idx:02d}", bm_p, mat_pair, col, parent=impact_root)
            else:
                is_bone_mix = (kind == "shard" and bone_ratio > 0.0 and (idx % 3 == 0))
                sx, sy, sz = (rng.uniform(0.011, 0.025), rng.uniform(0.007, 0.016), rng.uniform(0.0018, 0.0032)) if kind == "shard" else (rng.uniform(0.004, 0.010), rng.uniform(0.0025, 0.0060), rng.uniform(0.0014, 0.0026))
                bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
                for v in bm_p.verts:
                    v.co += Vector((rng.uniform(-0.30, 0.30) * sx, rng.uniform(-0.30, 0.30) * sy, rng.uniform(-0.16, 0.16) * sz))
                if kind == "shard":
                    bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=0.00032, segments=1, affect="EDGES")
                    bm_p.faces.ensure_lookup_table()
                    max_area = max((fc.calc_area() for fc in bm_p.faces), default=1e-6)
                    for fc in bm_p.faces:
                        # Outer & broad faces MUST stay dark matte Kevlar (slot 0); thin sheared bevel rims ONLY get subtle ember (slot 1)!
                        is_thin_rim = (not is_bone_mix) and (fc.calc_area() < 0.08 * max_area) and (abs(fc.normal.z) < 0.65)
                        fc.material_index = 1 if is_thin_rim else 0
                use_mats = imats["skull_bone"] if is_bone_mix else mat_pair
                obj = SK.finish_mesh(f"{name}_{idx:02d}", bm_p, use_mats, col, parent=impact_root)
            yaw = math.atan2(vy, max(1e-4, abs(vx))) * (1.0 if vx >= 0 else -1.0)
            pitch = -math.atan2(vz, math.hypot(vx, vy))
            spin_r = (rng.uniform(-0.24, 0.24), rng.uniform(-0.26, 0.26), rng.uniform(-0.24, 0.24)) if kind != "spark" else (0.0, 0.0, 0.0)
            r0_y, r0_z = rng.uniform(-0.007, 0.007), rng.uniform(-0.007, 0.007)
            for f in (f0, f0 + 4, (f0 + f1) // 2, f1):
                dt = max(0.0, (f - f0) / float(C.FPS))
                drag = (1.0 - math.exp(-dt * 2.0)) / 2.0
                px, py = (x_w - C.HEAD_CENTER_X) + vx * drag, r0_y + vy * drag
                pz = r0_z + vz * drag - 0.5 * (grav if kind != "spark" else 0.28) * dt * dt
                rot = (0.0, pitch, yaw) if kind == "spark" else (spin_r[0] * (f - f0), spin_r[1] * (f - f0), spin_r[2] * (f - f0))
                sc = (max(0.22, 1.0 - 0.58 * (dt / max(0.1, (f1 - f0) / float(C.FPS)))), 1.0, 1.0) if kind == "spark" else (1.0, 1.0, 1.0)
                _key(obj, f, loc=(px, py, pz), rot=rot, scale=sc)
            SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
            SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
            objs.append(obj)
        return objs

    # Entry sparks & dark matte Kevlar shards emerge visibly by f=825 (spawn f=821, crisp outward fan!)
    sp_in = _spray_burst("VFX_EntrySpark", 38, 823, 868, C.HELMET_ENTRY_X, -1.0, 0.36, 0.96, 0.16, 1.18, imats["impact_spark"], "spark")
    sh_in = _spray_burst("VFX_EntryShard", 22, 821, 905, C.HELMET_ENTRY_X, -1.0, 0.52, 1.12, 0.26, 1.18, (imats["helmet_shard"], imats["helmet_shard_edge"]), "shard")
    # Exit sparks & mixed dark-Kevlar / aged-ivory-bone shards fan outside c_lo >= 0.20 rad so bullet & trail stay unobstructed at f=905!
    sp_out = _spray_burst("VFX_ExitSpark", 56, 874, tf, C.HELMET_EXIT_X, 1.0, 0.52, 1.48, 0.20, 0.84, imats["impact_spark"], "spark")
    sh_out = _spray_burst("VFX_ExitShard", 28, 874, tf, C.HELMET_EXIT_X, 1.0, 0.32, 0.88, 0.24, 0.88, (imats["helmet_shard"], imats["helmet_shard_edge"]), "shard", bone_ratio=0.35)
    # Entry bone micro-splinters stay strictly inside cranial entry burst (f=831..845; 0 floating droplets above shoulder strap at f=855!)
    bn_in = _spray_burst("VFX_BoneSplinter_In", 8, 831, 845, C.SKULL_ENTRY_X + 0.008, 1.0, 0.16, 0.38, 0.14, 0.44, imats["skull_bone"], "bone", grav=0.25)
    bn_out = _spray_burst("VFX_BoneSplinter_Out", 18, 873, tf, C.SKULL_EXIT_X + 0.006, 1.0, 0.24, 0.68, 0.22, 0.80, imats["skull_bone"], "bone")

    # 4. Dynamic Entry & Exit Impact Flash Point Lights (strictly 0W on Beats 1-4; exit flash dialed back so f=905 brain stays crisp!)
    lights: list[Any] = []
    for nm, loc, rgb, peak, f0, fp, f1 in (
        ("Impact_Entry_Flash_Light", (C.HELMET_ENTRY_X - 0.028, -0.052, 0.010), (1.0, 0.28, 0.03), 105.0, 823, 826, 850),
        ("Impact_Exit_Flash_Light", (C.HELMET_EXIT_X + 0.072, -0.045, 0.010), (1.0, 0.14, 0.02), 74.0, 873, 882, 918),
    ):
        ld = bpy.data.lights.new(nm, type="POINT"); ld.color, ld.shadow_soft_size = rgb, 0.030
        lo = bpy.data.objects.new(nm, ld); lo.location = loc; col.objects.link(lo)
        for f in sorted({1, f0 - 1, f0, fp, fp + 6, (fp + f1) // 2, f1, tf}):
            e = 0.0 if (f < f0 or f > f1) else (peak if f == fp else peak * C.smoothstep(float(f0), float(fp), float(f)) * (1.0 - C.smoothstep(float(fp), float(f1), float(f))))
            ld.energy = e; ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)

    return {
        "tunnel": tunnel, "entry_ring": entry_ring, "exit_ring": exit_ring, "exit_cone": exit_cone,
        "sparks": sp_in + sp_out, "shards": sh_in + sh_out, "bone_splinters": bn_in + bn_out, "lights": lights,
    }
