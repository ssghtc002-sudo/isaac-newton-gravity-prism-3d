"""hero_opening_vfx.py — Beat 1 Explosive Night-Battlefield Tracer Streak, 52 Molten Sparks & 2 Ridge Arcs (<= 230 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import tracer_contract as C

_OPEN_END = 144
_CRIMSON_RGB = (1.0, 0.015, 0.004)
_MUZZLE_RGB = (1.0, 0.48, 0.035)


def _mat(mats: dict[str, Any], key: str, fallback: str = "strontium_mach_plume") -> Any:
    return mats.get(key) or mats.get(fallback)

def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)

def _finish(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj

def _loft_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 34, n_t: int = 24, flip: bool = False, parent: Any = None) -> Any:
    bm = bmesh.new()
    rings = [[bm.verts.new((x_fn(i / float(n_u)), max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t), max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)] for i in range(1, n_u)]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip else (r0[j], r0[jn], r1[jn], r1[j]))
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((((ring[j], pole, ring[jn]) if flip else (ring[j], ring[jn], pole)) if is_end else ((pole, ring[j], ring[jn]) if flip else (pole, ring[jn], ring[j]))))
    return _finish(name, bm, mat, col, parent=parent, cast_shadow=False)


def _add_petal(bm: Any, length: float, max_r: float, yaw_rad: float, pitch_rad: float, offset: tuple[float, float, float], phase: float) -> None:
    """Append a single razor-sharp tapered supersonic flame petal (ZERO opaque blob)."""
    n_u, n_t = 18, 12
    xf = Matrix.Translation(offset) @ Euler((0.0, pitch_rad, yaw_rad), "XYZ").to_matrix().to_4x4()
    rings = []
    for i in range(1, n_u):
        u = i / float(n_u)
        prof = math.sin(math.pi * (u ** 0.72)) * ((1.0 - u) ** 0.55)
        r_ring = []
        for j in range(n_t):
            th = 2.0 * math.pi * j / n_t
            w = max(0.00025, max_r * prof * (1.0 + 0.16 * math.sin(3.0 * th + 7.0 * u + phase)))
            r_ring.append(bm.verts.new(xf @ Vector((length * u, w * math.cos(th), w * 0.58 * math.sin(th)))))
        rings.append(r_ring)
    for i in range(len(rings) - 1):
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    p0, p1 = bm.verts.new(xf @ Vector((0.0, 0.0, 0.0))), bm.verts.new(xf @ Vector((length, 0.0, 0.0)))
    for j in range(n_t):
        jn = (j + 1) % n_t
        bm.faces.new((p0, rings[0][jn], rings[0][j]))
        bm.faces.new((rings[-1][j], rings[-1][jn], p1))


def _build_opening_bullet_and_ribbon(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Full 360 M17 tracer round + roaring laser flame ribbon + 52 spiraling molten sparks (f=1..144)."""
    tf = C.TOTAL_FRAMES
    m_cu, m_red = _mat(mats, "copper_jacket"), _mat(mats, "crimson_tip_paint")
    m_core, m_plume = _mat(mats, "strontium_nozzle_core"), _mat(mats, "strontium_mach_plume")
    m_vol, m_sparks = _mat(mats, "strontium_flare_vol"), _mat(mats, "molten_sparks")
    m_streak, m_halo = _mat(mats, "laser_streak_mat"), _mat(mats, "laser_halo_mat", "laser_streak_mat")

    bm_p = bmesh.new()
    us = (0.0, 0.007, 0.030, 0.0445, 0.052, 0.0587)
    rs = (0.0054, 0.0065, 0.0065, 0.0042, 0.0022, 0.0004)
    rings = [[bm_p.verts.new((u, r * math.cos(2.0 * math.pi * k / 32), r * math.sin(2.0 * math.pi * k / 32))) for k in range(32)] for u, r in zip(us, rs)]
    for i in range(len(us) - 1):
        mi = 1 if us[i] >= C.RED_TIP_U[0] - 1e-5 else 0
        for k in range(32):
            kn = (k + 1) % 32
            bm_p.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).material_index = mi
    bm_p.faces.new(list(reversed(rings[0])))
    bm_p.faces.new(rings[-1]).material_index = 1
    bullet = _finish("VFX_Open_Tracer_Bullet", bm_p, (m_cu, m_red), col, cast_shadow=False)

    def _plume_r(u: float, th: float) -> float:
        throat = 0.84 + 0.16 * C.smoothstep(0.0, 0.04, u)
        taper = (1.0 - u) ** 0.78
        w1 = 0.50 * math.sin(3.0 * th + 9.0 * u) + 0.35 * math.cos(5.0 * th - 13.0 * u)
        jagged = 1.0 + (0.04 + 0.14 * C.smoothstep(0.08, 0.45, u)) * math.sin(6.0 * th + 18.0 * u + w1) * min(1.0, (1.0 - u) * 3.0)
        return max(0.00020, 0.0058 * throat * taper * max(0.55, jagged))

    core = _loft_x("VFX_Open_Nozzle_Core", m_core, col, lambda u: -u, lambda u, th: 0.72 * _plume_r(u, th + 0.7), 24, 18, flip=True)
    plume = _loft_x("VFX_Open_Mach_Plume", m_plume, col, lambda u: -u, _plume_r, 38, 24, flip=True)
    aura = _loft_x("VFX_Open_Vol_Aura", m_vol, col, lambda u: -u, lambda u, th: 1.15 * _plume_r(u, th - 0.6), 26, 20, flip=True)
    ribbon = _loft_x(
        "VFX_Open_Laser_Ribbon", m_streak, col, lambda u: -u,
        lambda u, _th: 0.0046 * C.smoothstep(0.0, 0.06, u) * C.lerp(1.0, 0.28, u ** 0.70) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.08 + 0.04)),
        40, 18, flip=True,
    )
    halo = _loft_x(
        "VFX_Open_Laser_Halo", m_halo, col, lambda u: -u,
        lambda u, _th: 0.0110 * C.smoothstep(0.0, 0.08, u) * C.lerp(1.0, 0.28, u ** 0.70) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10 + 0.04)),
        40, 18, flip=True,
    )

    rng = random.Random(9028)
    bm_sp = bmesh.new()
    for idx in range(52):
        u = max(0.14, 0.14 + 0.96 * ((idx + rng.uniform(-0.30, 0.30)) / 52.0))
        ang = idx * 2.39996 + 2.0 * math.pi * 4.2 * u
        rad = max(0.0085, C.lerp(0.0088, 0.056, min(1.0, u) ** 0.85) * rng.uniform(0.75, 1.35))
        pitch, yaw = math.atan2(rad * 1.45 * math.cos(ang), 1.0), math.atan2(-rad * 1.45 * math.sin(ang), 1.0)
        slen, sthick = rng.uniform(0.032, 0.090), rng.uniform(0.0008, 0.0017)
        m = Matrix.Translation((-u, rad * math.cos(ang), rad * math.sin(ang))) @ Euler((ang, pitch, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((slen, sthick, sthick, 1.0))
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=m)
    sparks = _finish("VFX_Open_Molten_Sparks", bm_sp, m_sparks, col, cast_shadow=False)

    kfs = sorted(set(range(1, _OPEN_END + 1, 3)) | {1, 9, 28, 55, 95, 135, _OPEN_END})
    for f in kfs:
        ff = float(f)
        ox = C.opening_tracer_x(ff)
        spin = (ox - C.MUZZLE_EXIT_X) * C.RIFLING_RAD_PER_M * 1.35
        trail_avail = max(0.16, min(2.85, ox - C.MUZZLE_EXIT_X + 0.02))
        plume_len = min(0.42, 0.80 * trail_avail)
        fade = 1.0 - 0.85 * C.smoothstep(115.0, float(_OPEN_END), ff)
        flick = 0.94 + 0.06 * math.sin(ff * 0.72)
        _key(bullet, f, loc=(ox, 0.0, 0.0), rot=(spin, 0.0, 0.0))
        _key(core, f, loc=(ox + 0.001, 0.0, 0.0), rot=(-1.2 * spin, 0.0, 0.0), scale=(min(0.045, 0.11 * plume_len), 0.95 * fade, 0.95 * fade))
        _key(plume, f, loc=(ox + 0.001, 0.0, 0.0), rot=(1.3 * spin, 0.0, 0.0), scale=(plume_len, 1.02 * fade * flick, 1.02 * fade * flick))
        _key(aura, f, loc=(ox, 0.0, 0.0), rot=(0.8 * spin, 0.0, 0.0), scale=(plume_len * 1.08, 0.98 * fade, 0.98 * fade))
        rib_start = ox - 0.65 * plume_len
        rib_len = max(0.06, trail_avail - 0.65 * plume_len)
        _key(ribbon, f, loc=(rib_start, 0.0, 0.0), rot=(0.45 * spin, 0.0, 0.0), scale=(rib_len, 0.98 * fade * flick, 0.98 * fade * flick))
        _key(halo, f, loc=(rib_start - 0.003, 0.0, 0.0), rot=(-0.35 * spin, 0.0, 0.0), scale=(rib_len * 1.03, 0.98 * fade, 0.98 * fade))
        _key(sparks, f, loc=(ox - 0.002, 0.0, 0.0), rot=(1.15 * spin, 0.0, 0.0), scale=(min(1.15, trail_avail * 1.12), 1.12 * fade, 1.12 * fade))

    objs = [bullet, core, plume, aura, ribbon, halo, sparks]
    for o in objs:
        SA.set_fcurve_interp(o, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(o, [(1, _OPEN_END)], total_frames=tf)
    return objs


def _build_opening_muzzle_flash(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Razor-sharp transparent multi-petal AgX molten amber-gold muzzle flash + 45 incandescent spark streaks (f=1..62)."""
    tf = C.TOTAL_FRAMES
    m_petal = _mat(mats, "muzzle_flash_petal", "strontium_nozzle_core")
    m_sparks = _mat(mats, "molten_sparks")
    kfs = sorted(set(range(1, 63, 2)) | {1, 9, 28, 45, 62})

    # Multi-petal supersonic baffle jets (strictly outside brake ports, ZERO barrel wrapping!) + 6-petal forward crown
    mx0 = C.MUZZLE_EXIT_X
    bm_fl = bmesh.new()
    for bx, sy, yaw_deg, ln in (
        (0.556 - mx0, -0.025, -108.0, 0.098), (0.556 - mx0, 0.025, 108.0, 0.098),
        (0.592 - mx0, -0.025, -102.0, 0.106), (0.592 - mx0, 0.025, 102.0, 0.106),
    ):
        _add_petal(bm_fl, ln, 0.0115, math.radians(yaw_deg), 0.0, (bx, sy, 0.0), (bx + mx0) * 19.0)
        _add_petal(bm_fl, ln * 0.72, 0.0075, math.radians(yaw_deg * 0.94), math.radians(14.0), (bx, sy, 0.003), (bx + mx0) * 31.0)
        _add_petal(bm_fl, ln * 0.72, 0.0075, math.radians(yaw_deg * 0.94), math.radians(-14.0), (bx, sy, -0.003), (bx + mx0) * 43.0)
    # 6-petal forward star-burst crown + axial spear starting strictly ahead of muzzle face (+0.004m)
    _add_petal(bm_fl, 0.135, 0.0125, 0.0, 0.0, (0.004, 0.0, 0.0), 1.1)
    for k in range(6):
        ang = math.radians(k * 60.0 + 18.0)
        splay = math.radians(24.0 if k % 2 == 0 else 34.0)
        _add_petal(bm_fl, 0.092 if k % 2 == 0 else 0.074, 0.0092, splay * math.cos(ang), splay * math.sin(ang),
                   (0.005, 0.005 * math.cos(ang), 0.005 * math.sin(ang)), float(k) * 1.7)
    flash = _finish("VFX_Open_Muzzle_Petals", bm_fl, m_petal, col, cast_shadow=False)
    flash.location = (mx0, 0.0, 0.0)

    # 45 bright incandescent spark streaks spraying cleanly from muzzle brake side ports & bore exit
    rng = random.Random(2845)
    bm_ms = bmesh.new()
    for idx in range(45):
        if idx < 24:
            side = -1.0 if idx % 2 == 0 else 1.0
            bx = (0.556 if idx % 4 < 2 else 0.592) - mx0
            dist = rng.uniform(0.032, 0.245)
            yaw = math.radians(side * rng.uniform(86.0, 118.0))
            pitch = math.radians(rng.uniform(-34.0, 34.0))
            px = bx + dist * math.cos(yaw) * math.cos(pitch)
            py = side * 0.026 + dist * math.sin(yaw) * math.cos(pitch)
            pz = dist * math.sin(pitch)
        else:
            dist = rng.uniform(0.025, 0.340)
            ang = rng.uniform(0.0, 2.0 * math.pi)
            splay = math.radians(rng.uniform(4.0, 38.0))
            yaw, pitch = splay * math.cos(ang), splay * math.sin(ang)
            px = 0.006 + dist * math.cos(splay)
            py, pz = dist * math.sin(splay) * math.cos(ang), dist * math.sin(splay) * math.sin(ang)
        slen, sthick = rng.uniform(0.018, 0.056), rng.uniform(0.00055, 0.00115)
        m = Matrix.Translation((px, py, pz)) @ Euler((0.0, -pitch, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((slen, sthick, sthick, 1.0))
        bmesh.ops.create_icosphere(bm_ms, subdivisions=1, radius=1.0, matrix=m)
    muzzle_sparks = _finish("VFX_Open_Muzzle_Sparks", bm_ms, m_sparks, col, cast_shadow=False)

    for f in kfs:
        env = C.opening_flash_intensity(float(f))
        s = max(0.04, 1.08 * env)
        _key(flash, f, scale=(s, s, s))
        sp_s = max(0.06, 1.15 * (0.35 + 0.65 * env))
        _key(muzzle_sparks, f, loc=(mx0 + (1.0 - env) * 0.08, 0.0, 0.0), scale=(sp_s, sp_s, sp_s))
    for o in (flash, muzzle_sparks):
        SA.set_fcurve_interp(o, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(o, [(1, 62)], total_frames=tf)
    return [flash, muzzle_sparks]


def _build_distant_ridge_arcs(col: Any, mats: dict[str, Any]) -> list[Any]:
    """2 Beat-1 crimson ridge arcs + 3 subtle full-episode high-altitude sky tracer arcs lifting upper nocturnal depth."""
    tf = C.TOTAL_FRAMES
    m_streak, m_halo = _mat(mats, "laser_streak_mat"), _mat(mats, "laser_halo_mat", "laser_streak_mat")
    m_core, m_sky = _mat(mats, "strontium_nozzle_core"), _mat(mats, "distant_sky_arc_mat", "laser_streak_mat")
    out: list[Any] = []
    # (start_xyz, end_xyz, arc_lift_z, radius_mul, phase, f_start, f_end, is_high_sky)
    arc_specs = (
        ((1.8, 12.2, 1.55), (10.8, 9.8, 3.65), 0.34, 1.00, 0.18, 1, _OPEN_END, False),
        ((3.2, 15.0, 3.55), (13.6, 12.6, 6.15), 0.42, 1.15, 0.06, 1, _OPEN_END, False),
        ((-5.2, 18.5, 4.60), ( 7.2, 17.0, 7.85), 1.45, 0.58, 0.12, 1, tf, True),
        ((-2.8, 21.5, 6.20), (11.5, 19.5, 9.80), 1.85, 0.64, 0.44, 1, tf, True),
        (( 0.8, 19.8, 5.10), (16.5, 18.2, 8.90), 1.55, 0.60, 0.72, 1, tf, True),
    )
    for idx, (p0, p1, lift, rmul, ph, f0, f1, is_sky) in enumerate(arc_specs):
        root = bpy.data.objects.new(f"VFX_Open_RidgeArc_{idx:02d}", None)
        root.empty_display_type, root.empty_display_size, root.rotation_mode = "PLAIN_AXES", 0.1, "XYZ"
        col.objects.link(root)
        bmat = m_sky if is_sky else m_streak
        beam = _loft_x(
            f"VFX_Open_RidgeArc_Beam_{idx:02d}", bmat, col, lambda u: -u,
            lambda u, _th: rmul * C.lerp(0.010, 0.044, C.smoothstep(0.0, 0.12, u)) * C.lerp(1.0, 0.28, u ** 0.72) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10 + 0.05)),
            28, 14, flip=True, parent=root,
        )
        halo = _loft_x(
            f"VFX_Open_RidgeArc_Halo_{idx:02d}", m_halo, col, lambda u: -u,
            lambda u, _th: rmul * (0.55 if is_sky else 1.0) * C.lerp(0.018, 0.120, C.smoothstep(0.0, 0.14, u)) * C.lerp(1.0, 0.28, u ** 0.70) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10 + 0.05)),
            28, 14, flip=True, parent=root,
        )
        tip = _loft_x(
            f"VFX_Open_RidgeArc_Tip_{idx:02d}", m_core, col, lambda u: 0.16 - 0.44 * u,
            lambda u, _th: rmul * (0.036 if is_sky else 0.058) * math.sin(math.pi * u), 16, 14, flip=True, parent=root,
        )

        def _pos(u_t: float, s0: tuple[float, float, float] = p0, s1: tuple[float, float, float] = p1, lf: float = lift) -> tuple[float, float, float]:
            return (C.lerp(s0[0], s1[0], u_t), C.lerp(s0[1], s1[1], u_t), C.lerp(s0[2], s1[2], u_t) + lf * 4.0 * u_t * (1.0 - u_t))

        step = 12 if is_sky else 4
        kfs = sorted(set(range(f0, f1 + 1, step)) | {f0, f1} | ({28, 185, 296, 468, 562, 665, 815, 920} if is_sky else {28, 68, 112}))
        for f in kfs:
            if is_sky:
                u = 0.18 + 0.74 * (((ph + (float(f) - 1.0) / 720.0) % 1.0))
                fade = 0.78 * math.sin(math.pi * C.clamp((u - 0.14) / 0.78, 0.05, 0.95))
            else:
                u = C.clamp(ph + 0.82 * ((float(f) - 1.0) / float(_OPEN_END - 1)), 0.05, 1.0)
                fade = 1.0 - C.smoothstep(118.0, float(_OPEN_END), float(f))
            pos, pos_n = _pos(u), _pos(min(1.0, u + 0.02))
            dx, dy, dz = pos_n[0] - pos[0], pos_n[1] - pos[1], pos_n[2] - pos[2]
            yaw, pitch = math.atan2(dy, dx), -math.atan2(dz, max(1e-4, math.hypot(dx, dy)))
            blen = max(2.2, 4.2 + 2.8 * u)
            _key(root, f, loc=pos, rot=(0.0, pitch, yaw))
            for o, lm in ((beam, blen), (halo, blen * 1.06), (tip, max(0.05, fade))):
                _key(o, f, scale=(lm, max(0.05, fade), max(0.05, fade)))
        SA.set_fcurve_interp(root, interp="LINEAR", data_paths=("location", "rotation_euler"))
        for o in (beam, halo, tip):
            SA.set_fcurve_interp(o, interp="LINEAR", data_paths=("scale",))
            SA.keyframe_visibility(o, [(f0, f1)], total_frames=tf)
        out.extend([root, beam, halo, tip])
    return out


def _build_opening_lights(col: Any) -> list[Any]:
    """Beat 1 crimson sandbag wash + amber-gold muzzle rim light + subtle 0.15x neutral-warm tungsten breech fill."""
    tf = C.TOTAL_FRAMES
    lights: list[Any] = []
    specs = (
        ("VFX_Open_Tracer_Light", _CRIMSON_RGB, 0.06, (1.0, 0.0, 0.0)),
        ("VFX_Open_Sandbag_Wash", _CRIMSON_RGB, 0.20, (0.92, 0.34, 0.04)),
        ("VFX_Open_Muzzle_Light", _MUZZLE_RGB, 0.035, (0.66, -0.08, 0.035)),
        ("VFX_B1_Breech_Highlight", (1.0, 0.84, 0.62), 0.032, (-0.105, -0.075, 0.018)),
    )
    kfs = sorted(set(range(1, 250, 4)) | {1, 9, 28, 55, 62, 112, 144, 145, 150, 178, 185, 218, 246, 250, tf})
    for name, rgb, soft_r, loc0 in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = rgb, soft_r
        obj = bpy.data.objects.new(name, ld)
        obj.location = loc0
        col.objects.link(obj)
        for f in kfs:
            ff = float(f)
            if name == "VFX_Open_Tracer_Light":
                e = 136.0 * (1.0 - C.smoothstep(95.0, float(_OPEN_END), ff)) * (0.93 + 0.07 * math.sin(ff * 0.7)) if f <= _OPEN_END else 0.0
                _key(obj, f, loc=(C.opening_tracer_x(min(ff, float(_OPEN_END))) - 0.06, -0.02, 0.02))
            elif name == "VFX_Open_Sandbag_Wash":
                e = 85.0 * (1.0 - C.smoothstep(92.0, float(_OPEN_END), ff)) * (0.94 + 0.06 * math.cos(ff * 0.5)) if f <= _OPEN_END else 0.0
            elif name == "VFX_Open_Muzzle_Light":
                e = 72.0 * C.opening_flash_intensity(ff) if f <= 62 else 0.0
            else:
                e = 2.1 * C.b1_tail_highlight(ff)  # 0.15x neutral-warm tungsten (ZERO peach-pink breech wash!)
            ld.energy = e
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        if name == "VFX_Open_Tracer_Light":
            SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location",))
        lights.append(obj)
    return lights


def build_opening_tracer_vfx(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Assemble opening crimson tracer streak, multi-petal muzzle flash + 45 sparks, high sky arcs & calibrated lights."""
    objs: list[Any] = []
    objs.extend(_build_opening_bullet_and_ribbon(col, mats))
    objs.extend(_build_opening_muzzle_flash(col, mats))
    objs.extend(_build_distant_ridge_arcs(col, mats))
    objs.extend(_build_opening_lights(col))
    return objs
