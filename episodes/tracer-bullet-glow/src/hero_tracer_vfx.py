"""hero_tracer_vfx.py — Blazing Crimson Strontium Rocket Flare, 76 Helical Molten Sparks, Laser Light-Ribbon & 140W Flare Light (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import tracer_contract as C

_BORE_SAFE_R = 0.00605
_FLARE_LIGHT_RGB = (1.0, 0.05, 0.02)
_POWDER_LIGHT_RGB = (1.0, 0.46, 0.05)


def _mat(mats: dict[str, Any], key: str, fallback: str = "strontium_flare_vol") -> Any:
    return mats.get(key) or mats.get(fallback)

def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)

def _finish_mesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = False) -> Any:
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

def _loft_closed_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 38, n_t: int = 30, flip: bool = False, parent: Any = None) -> Any:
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
    return _finish_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _build_chamber_and_muzzle_fire(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Chamber propellant fire (f=252..495) + swept muzzle-brake gas blasts + amber sub-igniter delay wisp."""
    tf = C.TOTAL_FRAMES
    m_pow = _mat(mats, "powder_fire_vol")

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.09))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
        rip = 0.10 * math.sin(3.0 * th + 10.0 * u) + 0.05 * math.cos(4.0 * th - 14.0 * u)
        return min(_BORE_SAFE_R, _BORE_SAFE_R * c0 * c1 * (0.86 + 0.14 * u) * (1.0 + min(c0, c1) * rip))

    chamber_fire = _loft_closed_x("VFX_Chamber_Propellant_Fire", m_pow, col, lambda u: -u, _bore_r, 36, 26, flip=True)
    for f in sorted(set(range(252, 496, 3)) | {252, 256, 274, 296, 335, 472, 490, 495}):
        ff = float(f)
        pwr = C.powder_gas_intensity(ff)
        bx = min(C.MUZZLE_EXIT_X - 0.004, C.bullet_x(ff) + (0.0032 if ff < 320.0 else -0.001))
        plen = max(0.018, min(0.240, bx - (C.CASING_BASE_X + 0.018)))
        syz = max(0.10, (0.35 + 0.72 * pwr) * (1.0 + 0.05 * math.sin(0.65 * ff)))
        _key(chamber_fire, f, loc=(bx, 0.0, 0.0), rot=(0.14 * (f - 252), 0.0, 0.0), scale=(plen, syz, syz))
    SA.set_fcurve_interp(chamber_fire, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(chamber_fire, [(252, 495)], total_frames=tf)

    m_blasts: list[Any] = []
    for idx, (bx, sy, yaw_deg) in enumerate(((0.556, -0.020, -142.0), (0.556, 0.020, 142.0), (0.592, -0.020, -135.0), (0.592, 0.020, 135.0))):
        mb = _loft_closed_x(
            f"VFX_Muzzle_Brake_Blast_{idx:02d}", m_pow, col,
            lambda u: 0.095 * u,
            lambda u, th: (0.0046 + 0.0185 * math.sin(math.pi * u)) * (1.0 + 0.22 * math.sin(4.0 * th + 8.0 * u)),
            24, 22,
        )
        mb.location = (bx, sy, 0.0)
        for f in sorted(set(range(468, 517, 2)) | {468, 472, 478, 492, 516}):
            env = C.smoothstep(468.0, 475.0, float(f)) * (1.0 - 0.94 * C.smoothstep(480.0, 516.0, float(f)))
            s = max(0.05, 1.20 * env)
            _key(mb, f, rot=(0.18 * (f - 468), 0.0, math.radians(yaw_deg)), scale=(s * 1.15, s, s))
        SA.set_fcurve_interp(mb, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(mb, [(468, 516)], total_frames=tf)
        m_blasts.append(mb)

    wisp = _loft_closed_x(
        "VFX_SubIgniter_Spark_Wisp", m_pow, col,
        lambda u: -u,
        lambda u, th: 0.0032 * math.sin(0.5 * math.pi * min(1.0, u / 0.14)) * (1.0 - 0.72 * u) * (1.0 + 0.20 * math.sin(3.0 * th + 12.0 * u)),
        24, 20, flip=True,
    )
    for f in sorted(set(range(292, 555, 3)) | {292, 296, 340, 472, 528, 548, 554}):
        ff = float(f)
        gl = C.sub_igniter_glow(ff)
        lx = max(0.008, 0.036 * gl * (1.0 + 0.12 * math.sin(0.8 * ff)))
        syz = max(0.14, 1.05 * gl)
        _key(wisp, f, loc=(C.bullet_x(ff) + 0.001, 0.0, 0.0), rot=(1.2 * C.bullet_spin_rad(ff), 0.0, 0.0), scale=(lx, syz, syz))
    SA.set_fcurve_interp(wisp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wisp, [(292, 554)], total_frames=tf)
    return {"chamber_fire": chamber_fire, "muzzle_blasts": m_blasts, "sub_igniter_wisp": wisp}


def _build_helical_sparks_mesh(col: Any, m_sparks: Any, m_streak: Any) -> tuple[Any, Any]:
    """Build 76 streaking molten spark needles in a 100k+ RPM expanding helical spiral + dual plasma corkscrew ribbons."""
    rng = random.Random(5017)
    bm_sp = bmesh.new()
    # 76 velocity-stretched molten spark streaks spiraling off the spinning bullet tail
    for idx in range(76):
        u = 0.03 + 1.28 * ((idx + rng.uniform(-0.35, 0.35)) / 76.0)
        u = max(0.025, u)
        helix_ang = idx * 2.39996 + 2.0 * math.pi * 4.5 * u
        rad = C.lerp(0.0034, 0.044, min(1.0, u) ** 0.90) * rng.uniform(0.55, 1.38)
        cy, cz = rad * math.cos(helix_ang), rad * math.sin(helix_ang)
        # Tangential + rearward velocity-aligned streak orientation
        pitch = math.atan2(rad * 1.45 * math.cos(helix_ang), 1.0) * rng.uniform(0.6, 1.2)
        yaw = math.atan2(-rad * 1.45 * math.sin(helix_ang), 1.0) * rng.uniform(0.6, 1.2)
        slen = rng.uniform(0.026, 0.082) * (0.65 + 0.65 * min(1.0, u))
        sthick = rng.uniform(0.00075, 0.00165) * (1.15 - 0.45 * min(1.0, u))
        # Tapered spindle (sharp leading head, streaking glowing tail)
        m = Matrix.Translation((-u, cy, cz)) @ Euler((helix_ang, pitch, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((slen, sthick, sthick, 1.0))
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=m)
    molten_sparks = _finish_mesh("VFX_Helical_Molten_Sparks", bm_sp, m_sparks, col)

    # Dual intertwined 4.0-turn crimson plasma vortex ribbons hugging the rocket wake
    bm_rb = bmesh.new()
    n_s, n_c = 84, 6
    for phase in (0.0, math.pi):
        rings = []
        for i in range(n_s + 1):
            u = i / float(n_s)
            x, ang = -u, phase + 2.0 * math.pi * 4.0 * u
            hr = C.lerp(0.0028, 0.0245, u ** 0.85)
            tr = 0.0020 * math.sin(math.pi * u) * (1.0 - 0.25 * u) + 0.00022
            ctr = Vector((x, hr * math.cos(ang), hr * math.sin(ang)))
            rad_v, bn_v = Vector((0.0, math.cos(ang), math.sin(ang))), Vector((0.0, -math.sin(ang), math.cos(ang)))
            rings.append([bm_rb.verts.new(ctr + (rad_v * math.cos(2.0 * math.pi * k / n_c) + bn_v * math.sin(2.0 * math.pi * k / n_c)) * tr) for k in range(n_c)])
        for i in range(n_s):
            for k in range(n_c):
                kn = (k + 1) % n_c
                bm_rb.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
        bm_rb.faces.new(list(reversed(rings[0]))); bm_rb.faces.new(rings[-1])
    corkscrew = _finish_mesh("VFX_Corkscrew_Plasma", bm_rb, m_streak, col)
    return molten_sparks, corkscrew


def _build_strontium_jet_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Hollywood crimson-scarlet rocket-flare wake (f=528..960): white-hot core + Mach plume + vol aura + 76 helical sparks + laser ribbon."""
    tf = C.TOTAL_FRAMES
    m_core = _mat(mats, "strontium_nozzle_core", "strontium_flare_vol")
    m_plume = _mat(mats, "strontium_mach_plume", "strontium_flare_vol")
    m_vol = _mat(mats, "strontium_flare_vol")
    m_sparks = _mat(mats, "molten_sparks", "laser_streak_mat")
    m_streak = _mat(mats, "laser_streak_mat")
    m_halo = _mat(mats, "laser_halo_mat", "laser_streak_mat")

    def _plume_r(u: float, th: float) -> float:
        noz = math.sin(0.5 * math.pi * min(1.0, u / 0.05))
        tail = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.24))
        mach = 1.0 + 0.30 * abs(math.sin(4.5 * math.pi * u)) * (1.0 - 0.35 * u)
        base_r = C.lerp(0.0026, 0.0138, C.smoothstep(0.0, 0.24, u)) * (1.0 - 0.50 * u)
        turb = 0.16 * math.sin(3.0 * th + 13.0 * u) + 0.10 * math.cos(5.0 * th - 17.0 * u)
        return max(0.00032, base_r * noz * tail * mach * (1.0 + min(noz, tail) * turb))

    nozzle_core = _loft_closed_x("VFX_Strontium_Nozzle_Core", m_core, col, lambda u: -u, lambda u, th: 0.34 * _plume_r(u, th + 0.9), 36, 28, flip=True)
    mach_plume = _loft_closed_x("VFX_Strontium_Mach_Plume", m_plume, col, lambda u: -u, _plume_r, 48, 34, flip=True)
    outer_aura = _loft_closed_x("VFX_Strontium_Outer_Aura", m_vol, col, lambda u: -u, lambda u, th: 1.55 * _plume_r(u, th - 0.7), 36, 26, flip=True)
    molten_sparks, corkscrew = _build_helical_sparks_mesh(col, m_sparks, m_streak)

    # Dual-layer dramatic luminous crimson laser light-ribbon trail (blazing inner filament + soft ruby outer ribbon)
    hero_streak = _loft_closed_x(
        "VFX_Hero_Laser_Streak", m_streak, col, lambda u: -u,
        lambda u, _th: C.lerp(0.0056, 0.0018, u ** 0.72) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.06 + 0.05)),
        40, 20, flip=True,
    )
    hero_halo = _loft_closed_x(
        "VFX_Hero_Laser_Halo", m_halo, col, lambda u: -u,
        lambda u, _th: C.lerp(0.0185, 0.0058, u ** 0.70) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.08 + 0.05)),
        40, 20, flip=True,
    )

    kfs = SA.collect_adaptive_keyframes(tf, base_step=3, dense_windows=((526, 585), (735, 845)))
    for f in kfs:
        if f < 528:
            continue
        ff = float(f)
        bx, spin, fl, st = C.bullet_x(ff), C.bullet_spin_rad(ff), C.strontium_flame_len(ff), C.streak_intensity(ff)
        rad_j = C.lerp(0.68, 1.32, C.smoothstep(528.0, 566.0, ff)) * C.lerp(1.0, 1.65, C.smoothstep(740.0, 880.0, ff))
        _key(nozzle_core, f, loc=(bx + 0.0015, 0.0, 0.0), rot=(-1.35 * spin, 0.0, 0.0), scale=(max(0.016, 0.56 * fl), 0.96 * rad_j, 0.96 * rad_j))
        _key(mach_plume, f, loc=(bx + 0.0015, 0.0, 0.0), rot=(1.45 * spin, 0.0, 0.0), scale=(max(0.032, 1.36 * fl), rad_j, rad_j))
        _key(outer_aura, f, loc=(bx + 0.0010, 0.0, 0.0), rot=(0.85 * spin, 0.0, 0.0), scale=(max(0.045, 1.65 * fl), 1.08 * rad_j, 1.08 * rad_j))
        sp_len = max(0.05, 1.50 * fl)
        sp_rad = max(0.22, (0.45 + 0.95 * st) * C.lerp(1.0, 1.55, C.smoothstep(740.0, 880.0, ff)))
        _key(molten_sparks, f, loc=(bx - 0.001, 0.0, 0.0), rot=(1.25 * spin, 0.0, 0.0), scale=(sp_len, sp_rad, sp_rad))
        _key(corkscrew, f, loc=(bx - 0.001, 0.0, 0.0), rot=(1.15 * spin, 0.0, 0.0), scale=(max(0.04, 1.35 * fl), 0.92 * sp_rad, 0.92 * sp_rad))
        max_avail = max(0.08, bx - C.MUZZLE_EXIT_X)
        target_len = C.lerp(0.22, 0.92, C.smoothstep(535.0, 740.0, ff)) + 3.10 * C.smoothstep(740.0, 910.0, ff)
        st_rad = max(0.20, (0.42 + 0.96 * st) * C.lerp(1.0, 2.25, C.smoothstep(740.0, 900.0, ff)))
        _key(hero_streak, f, loc=(bx - 0.002, 0.0, 0.0), rot=(0.45 * spin, 0.0, 0.0), scale=(min(max_avail, target_len), st_rad, st_rad))
        _key(hero_halo, f, loc=(bx - 0.003, 0.0, 0.0), rot=(-0.35 * spin, 0.0, 0.0), scale=(min(max_avail, target_len * 1.04), st_rad, st_rad))

    for obj, f0 in ((nozzle_core, 528), (mach_plume, 528), (outer_aura, 528), (molten_sparks, 534), (corkscrew, 535), (hero_streak, 535), (hero_halo, 535)):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, tf)], total_frames=tf)
    return {
        "tail_jet": mach_plume, "inner_core": nozzle_core, "outer_aura": outer_aura,
        "molten_sparks": molten_sparks, "corkscrew": corkscrew, "hero_streak": hero_streak, "hero_halo": hero_halo,
    }


def _build_companion_tracers(col: Any, mats: dict[str, Any]) -> list[Any]:
    """2 companion nocturnal tracer rounds (`C.companion_tracer_pos`) painting parallel crimson laser arcs (f=735..960)."""
    tf = C.TOTAL_FRAMES
    m_cu, m_red = _mat(mats, "copper_jacket"), _mat(mats, "crimson_tip_paint")
    m_streak, m_plume = _mat(mats, "laser_streak_mat"), _mat(mats, "strontium_mach_plume", "strontium_flare_vol")
    companions: list[Any] = []

    for idx in (0, 1):
        root = bpy.data.objects.new(f"Companion_Tracer_{idx:02d}", None)
        root.empty_display_type, root.empty_display_size, root.rotation_mode = "PLAIN_AXES", 0.02, "XYZ"
        col.objects.link(root)

        bm_p = bmesh.new()
        us = (0.0, 0.007, 0.030, 0.0445, 0.052, 0.0587)
        rs = (0.0054, 0.0065, 0.0065, 0.0042, 0.0022, 0.0004)
        rings = [[bm_p.verts.new((u, r * math.cos(2.0 * math.pi * k / 28), r * math.sin(2.0 * math.pi * k / 28))) for k in range(28)] for u, r in zip(us, rs)]
        for i in range(len(us) - 1):
            mi = 1 if us[i] >= C.RED_TIP_U[0] - 1e-5 else 0
            for k in range(28):
                kn = (k + 1) % 28
                bm_p.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).material_index = mi
        bm_p.faces.new(list(reversed(rings[0]))); bm_p.faces.new(rings[-1]).material_index = 1
        proj = _finish_mesh(f"Companion_Projectile_{idx:02d}", bm_p, (m_cu, m_red), col, parent=root, cast_shadow=False)

        flare = _loft_closed_x(f"Companion_Flare_{idx:02d}", m_plume, col, lambda u: -0.68 * u,
                               lambda u, th: 0.015 * math.sin(math.pi * u) * (1.0 + 0.14 * math.sin(3.0 * th + 8.0 * u)), 24, 20, flip=True, parent=root)
        streak = _loft_closed_x(f"Companion_Laser_Streak_{idx:02d}", m_streak, col, lambda u: -u,
                                lambda u, _th: C.lerp(0.0125, 0.0032, u ** 0.72) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.08 + 0.05)), 28, 16, flip=True, parent=root)

        kfs = sorted(set(range(735, tf + 1, 4)) | {735, 755, 815, 910, tf})
        for f in kfs:
            ff = float(f)
            _, pos = C.companion_tracer_pos(ff, idx)
            _, pos_n = C.companion_tracer_pos(min(float(tf), ff + 2.0), idx)
            dx, dy, dz = max(1e-4, pos_n[0] - pos[0]), pos_n[1] - pos[1], pos_n[2] - pos[2]
            yaw, pitch = math.atan2(dy, dx), -math.atan2(dz, math.hypot(dx, dy))
            _key(root, f, loc=pos, rot=(0.35 * (f - 735), pitch, yaw))
            st_len = max(0.22, min(2.60, pos[0] - C.MUZZLE_EXIT_X + 0.30))
            _key(streak, f, scale=(st_len, 1.0, 1.0))
        SA.set_fcurve_interp(root, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.set_fcurve_interp(streak, interp="LINEAR", data_paths=("scale",))
        for obj in (proj, flare, streak):
            SA.keyframe_visibility(obj, [(735, tf)], total_frames=tf)
        companions.append(root)
    return companions


def _build_dynamic_flare_lights(col: Any, local_roots: dict[str, Any]) -> dict[str, Any]:
    """Moving 140W crimson strontium tail light + 55W trailing crimson glow light + chamber/muzzle flash lights."""
    tf = C.TOTAL_FRAMES
    bullet_root = local_roots.get("bullet") or bpy.data.objects.get("Bullet_Root")

    def _make_flare_pt(name: str, off_x: float, soft_r: float, color: tuple[float, float, float]) -> tuple[Any, Any]:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = color, soft_r
        obj = bpy.data.objects.new(name, ld)
        obj.parent, obj.location = bullet_root, (off_x, 0.0, 0.0) if bullet_root is not None else (C.BULLET_SEAT_X + off_x, 0.0, 0.0)
        col.objects.link(obj)
        return obj, ld

    fl_obj, ld = _make_flare_pt("VFX_Strontium_Flare_Light", -0.028, 0.022, _FLARE_LIGHT_RGB)
    hl_obj, hld = _make_flare_pt("VFX_Strontium_Halo_Light", -0.145, 0.075, (1.0, 0.028, 0.015))

    for f in SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((285, 315), (525, 575), (735, 780))):
        ff = float(f)
        if ff < 285.0:
            pwr, hpwr = 0.0, 0.0
        elif ff < 528.0:
            pwr, hpwr = 8.0 * C.sub_igniter_glow(ff), 0.0
        elif ff < 548.0:
            t = C.smoothstep(528.0, 548.0, ff)
            pwr, hpwr = C.lerp(8.0, 46.0, t), C.lerp(0.0, 18.0, t)
        else:
            flick = 0.94 + 0.06 * math.sin(0.75 * ff)
            t = C.smoothstep(548.0, 562.0, ff)
            pwr, hpwr = C.lerp(46.0, 140.0, t) * flick, C.lerp(18.0, 58.0, t) * flick
        ld.energy = pwr; ld.keyframe_insert("energy", frame=f)
        hld.energy = hpwr; hld.keyframe_insert("energy", frame=f)
        if bullet_root is None:
            _key(fl_obj, f, loc=(C.bullet_x(ff) - 0.028, 0.0, 0.0))
            _key(hl_obj, f, loc=(C.bullet_x(ff) - 0.145, 0.0, 0.0))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    SA.set_fcurve_interp(hld, interp="LINEAR", data_paths=("energy",))

    aux_lights: list[Any] = []
    for name, loc, peak, f0, f1 in (
        ("VFX_Chamber_Flash_Light", (-0.128, -0.015, 0.006), 62.0, 252, 495),
        ("VFX_Muzzle_Flash_Light", (0.585, -0.018, 0.006), 54.0, 466, 518),
    ):
        ad = bpy.data.lights.new(name, type="POINT")
        ad.color, ad.shadow_soft_size = _POWDER_LIGHT_RGB, 0.014
        ao = bpy.data.objects.new(name, ad)
        ao.location = loc; col.objects.link(ao)
        for f in sorted(set(range(f0, f1 + 1, 3)) | {1, f0 - 1, f0, f1, f1 + 1, tf}):
            ff = float(f)
            e = (peak * C.powder_gas_intensity(ff) if name.startswith("VFX_Chamber")
                 else peak * C.smoothstep(468.0, 474.0, ff) * (1.0 - C.smoothstep(478.0, 515.0, ff))) if f0 <= f <= f1 else 0.0
            ad.energy = e; ad.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ad, interp="LINEAR", data_paths=("energy",))
        aux_lights.append(ao)
    return {"flare_light": fl_obj, "halo_light": hl_obj, "chamber_light": aux_lights[0], "muzzle_light": aux_lights[1]}


def build_hero_tracer_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble chamber propellant fire, blazing crimson rocket-flare wake, 76 helical molten sparks, laser ribbon & 140W light."""
    fire = _build_chamber_and_muzzle_fire(col, mats)
    jet = _build_strontium_jet_and_sparks(col, mats)
    companions = _build_companion_tracers(col, mats)
    lights = _build_dynamic_flare_lights(col, local_roots)
    return {
        **fire, **jet, "companions": companions, **lights,
        "all_objects": [
            fire["chamber_fire"], *fire["muzzle_blasts"], fire["sub_igniter_wisp"],
            jet["tail_jet"], jet["inner_core"], jet["outer_aura"], jet["molten_sparks"], jet["corkscrew"],
            jet["hero_streak"], jet["hero_halo"], *companions,
            lights["flare_light"], lights["halo_light"], lights["chamber_light"], lights["muzzle_light"],
        ],
    }
