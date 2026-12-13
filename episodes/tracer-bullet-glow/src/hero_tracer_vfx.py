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
_FLARE_LIGHT_RGB = (1.0, 0.015, 0.004)
_POWDER_LIGHT_RGB = (1.0, 0.48, 0.030)


def _mat(mats: dict[str, Any], key: str, fallback: str = "strontium_flare_vol") -> Any:
    return mats.get(key) or mats.get(fallback)

def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)

def _finish_mesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = False, subdiv: int = 0) -> Any:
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
    if subdiv > 0:
        mod = obj.modifiers.new("PlumeSmooth", "SUBSURF")
        mod.levels, mod.render_levels = min(1, subdiv), subdiv
    col.objects.link(obj)
    return obj

def _loft_closed_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 38, n_t: int = 30, flip: bool = False, parent: Any = None, subdiv: int = 0) -> Any:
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
    return _finish_mesh(name, bm, mat, col, parent=parent, cast_shadow=False, subdiv=subdiv)


def _build_chamber_and_muzzle_fire(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Chamber propellant fire (f=252..495) + swept razor-sharp muzzle-brake jets + amber sub-igniter delay wisp."""
    tf = C.TOTAL_FRAMES
    m_pow = _mat(mats, "powder_fire_vol")
    m_petal = _mat(mats, "muzzle_flash_petal", "powder_fire_vol")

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
    for idx, (bx, sy, yaw_deg) in enumerate(((0.556, -0.024, -108.0), (0.556, 0.024, 108.0), (0.592, -0.024, -102.0), (0.592, 0.024, 102.0))):
        mb = _loft_closed_x(
            f"VFX_Muzzle_Brake_Blast_{idx:02d}", m_petal, col,
            lambda u: 0.088 * u,
            lambda u, th: (0.0018 + 0.0095 * math.sin(math.pi * (u ** 0.72)) * ((1.0 - u) ** 0.45)) * (1.0 + 0.18 * math.sin(4.0 * th + 8.0 * u)),
            24, 20,
        )
        mb.location = (bx, sy, 0.0)
        for f in sorted(set(range(468, 517, 2)) | {468, 472, 478, 492, 516}):
            env = C.smoothstep(468.0, 475.0, float(f)) * (1.0 - 0.94 * C.smoothstep(480.0, 516.0, float(f)))
            s = max(0.04, 1.05 * env)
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


def _build_slipstream_sparks_mesh(col: Any, m_sparks: Any) -> Any:
    """Build 64 razor-thin supersonic ember streaks strictly outside the crimson plume envelope (ZERO interior speckles)."""
    rng = random.Random(5017)
    bm_sp = bmesh.new()
    for idx in range(64):
        u = max(0.16, 0.16 + 1.12 * ((idx + rng.uniform(-0.30, 0.30)) / 64.0))
        ang = idx * 2.39996 + rng.uniform(-0.4, 0.4)
        rad = max(0.0074, C.lerp(0.0078, 0.024, min(1.0, u) ** 0.85) * rng.uniform(0.80, 1.32))
        cy, cz = rad * math.cos(ang), rad * math.sin(ang)
        pitch = math.atan2(rad * 0.65 * math.cos(ang), 1.0)
        yaw = math.atan2(-rad * 0.65 * math.sin(ang), 1.0)
        slen = rng.uniform(0.022, 0.068) * (0.60 + 0.55 * min(1.0, u))
        sthick = rng.uniform(0.00046, 0.00095) * (1.08 - 0.40 * min(1.0, u))
        m = Matrix.Translation((-u, cy, cz)) @ Euler((ang, pitch, yaw), "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((slen, sthick, sthick, 1.0))
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=m)
    return _finish_mesh("VFX_Helical_Molten_Sparks", bm_sp, m_sparks, col)


def _build_strontium_jet_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Sleek caliber-tapered deep strontium-crimson feathered plume (subdiv=4) + 0-10% amber throat + exterior sparks."""
    tf = C.TOTAL_FRAMES
    m_core = _mat(mats, "strontium_nozzle_core", "strontium_flare_vol")
    m_plume = _mat(mats, "strontium_mach_plume", "strontium_flare_vol")
    m_vol = _mat(mats, "strontium_flare_vol")
    m_sparks = _mat(mats, "molten_sparks", "laser_streak_mat")
    m_streak = _mat(mats, "laser_streak_mat")
    m_halo = _mat(mats, "laser_halo_mat", "laser_streak_mat")

    def _plume_r(u: float, th: float) -> float:
        # Taper smoothly directly from bullet base caliber (0.0054m -> razor tip, ZERO bulbous belly swell!)
        throat = 0.84 + 0.16 * C.smoothstep(0.0, 0.03, u)
        taper = (1.0 - u) ** 0.78
        w1 = 0.55 * math.sin(3.0 * th + 9.0 * u) + 0.35 * math.cos(5.0 * th - 13.0 * u)
        w2 = math.sin(6.0 * th + 21.0 * u + 1.4 * w1) + 0.55 * math.cos(9.0 * th - 29.0 * u - 1.1 * w1)
        jagged = 1.0 + (0.03 + 0.18 * C.smoothstep(0.08, 0.45, u)) * (0.50 * w2) * min(1.0, (1.0 - u) * 3.0)
        return max(0.00015, 0.0054 * throat * taper * max(0.50, jagged))

    def _throat_r(u: float, th: float) -> float:
        return max(0.00014, 0.0040 * (0.85 + 0.15 * C.smoothstep(0.0, 0.06, u)) * ((1.0 - u) ** 0.85) * (1.0 + 0.06 * math.sin(4.0 * th + 10.0 * u)))

    nozzle_core = _loft_closed_x("VFX_Strontium_Nozzle_Core", m_core, col, lambda u: -u, _throat_r, 26, 18, flip=True, subdiv=2)
    mach_plume = _loft_closed_x("VFX_Strontium_Mach_Plume", m_plume, col, lambda u: -u, _plume_r, 22, 14, flip=True, subdiv=4)
    outer_aura = _loft_closed_x("VFX_Strontium_Outer_Aura", m_vol, col, lambda u: -u, lambda u, th: 1.12 * _plume_r(u, th - 0.5), 24, 18, flip=True, subdiv=1)
    molten_sparks = _build_slipstream_sparks_mesh(col, m_sparks)

    # Dead-straight razor-tapered deep crimson laser persistence trail (starts smoothly behind plume — ZERO double-stacking!)
    hero_streak = _loft_closed_x(
        "VFX_Hero_Laser_Streak", m_streak, col, lambda u: -u,
        lambda u, _th: 0.0038 * C.smoothstep(0.0, 0.05, u) * C.lerp(1.0, 0.18, u ** 0.78) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12 + 0.03)),
        44, 20, flip=True, subdiv=2,
    )
    hero_halo = _loft_closed_x(
        "VFX_Hero_Laser_Halo", m_halo, col, lambda u: -u,
        lambda u, _th: 0.0080 * C.smoothstep(0.0, 0.08, u) * C.lerp(1.0, 0.16, u ** 0.78) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14 + 0.03)),
        44, 20, flip=True, subdiv=2,
    )

    kfs = SA.collect_adaptive_keyframes(tf, base_step=3, dense_windows=((526, 585), (735, 845), (846, 915)))
    for f in kfs:
        if f < 528:
            continue
        ff = float(f)
        bx, spin, fl, st = C.bullet_x(ff), C.bullet_spin_rad(ff), C.strontium_flame_len(ff), C.streak_intensity(ff)
        rad_j = C.lerp(0.72, 1.00, C.smoothstep(528.0, 566.0, ff)) * C.lerp(1.0, 1.08, C.smoothstep(740.0, 880.0, ff))
        _key(nozzle_core, f, loc=(bx + 0.0012, 0.0, 0.0), rot=(-1.20 * spin, 0.0, 0.0), scale=(max(0.010, 0.11 * fl), 0.88 * rad_j, 0.88 * rad_j))
        _key(mach_plume, f, loc=(bx + 0.0010, 0.0, 0.0), rot=(1.30 * spin, 0.0, 0.0), scale=(max(0.032, 1.32 * fl), rad_j, rad_j))
        _key(outer_aura, f, loc=(bx + 0.0005, 0.0, 0.0), rot=(0.75 * spin, 0.0, 0.0), scale=(max(0.040, 1.38 * fl), 0.96 * rad_j, 0.96 * rad_j))
        sp_len = max(0.05, 1.45 * fl)
        sp_rad = max(0.26, (0.48 + 0.72 * st) * C.lerp(1.0, 1.18, C.smoothstep(740.0, 880.0, ff)))
        _key(molten_sparks, f, loc=(bx - 0.002, 0.0, 0.0), rot=(1.10 * spin, 0.0, 0.0), scale=(sp_len, sp_rad, sp_rad))
        handoff_x = bx - 0.82 * fl
        max_avail = max(0.04, handoff_x - C.MUZZLE_EXIT_X)
        target_len = C.lerp(0.14, 0.78, C.smoothstep(535.0, 740.0, ff)) + 3.00 * C.smoothstep(740.0, 910.0, ff)
        st_rad = max(0.24, (0.40 + 0.62 * st) * C.lerp(1.0, 1.24, C.smoothstep(740.0, 900.0, ff)))
        _key(hero_streak, f, loc=(handoff_x, 0.0, 0.0), rot=(0.30 * spin, 0.0, 0.0), scale=(min(max_avail, target_len), st_rad, st_rad))
        _key(hero_halo, f, loc=(handoff_x - 0.004, 0.0, 0.0), rot=(-0.25 * spin, 0.0, 0.0), scale=(min(max_avail, target_len * 1.04), st_rad, st_rad))

    for obj, f0 in ((nozzle_core, 528), (mach_plume, 528), (outer_aura, 528), (molten_sparks, 534), (hero_streak, 535), (hero_halo, 535)):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, tf)], total_frames=tf)
    return {
        "tail_jet": mach_plume, "inner_core": nozzle_core, "outer_aura": outer_aura,
        "molten_sparks": molten_sparks, "hero_streak": hero_streak, "hero_halo": hero_halo,
    }


def _build_companion_tracers(col: Any, mats: dict[str, Any]) -> list[Any]:
    """2 companion nocturnal tracer rounds (`C.companion_tracer_pos`) painting pure deep crimson laser arcs (f=735..960)."""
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

        flare = _loft_closed_x(f"Companion_Flare_{idx:02d}", m_plume, col, lambda u: -0.34 * u,
                               lambda u, th: 0.0054 * (0.85 + 0.15 * C.smoothstep(0.0, 0.04, u)) * ((1.0 - u) ** 0.78) * (1.0 + 0.06 * math.sin(4.0 * th + 12.0 * u)), 24, 16, flip=True, parent=root, subdiv=2)
        streak = _loft_closed_x(f"Companion_Laser_Streak_{idx:02d}", m_streak, col, lambda u: -0.22 - u,
                                lambda u, _th: 0.0044 * C.smoothstep(0.0, 0.06, u) * C.lerp(1.0, 0.22, u ** 0.76) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10 + 0.04)), 34, 18, flip=True, parent=root, subdiv=1)

        kfs = sorted(set(range(735, tf + 1, 4)) | {735, 755, 815, 910, tf})
        for f in kfs:
            ff = float(f)
            _, pos = C.companion_tracer_pos(ff, idx)
            _, pos_n = C.companion_tracer_pos(min(float(tf), ff + 2.0), idx)
            dx, dy, dz = max(1e-4, pos_n[0] - pos[0]), pos_n[1] - pos[1], pos_n[2] - pos[2]
            yaw, pitch = math.atan2(dy, dx), -math.atan2(dz, math.hypot(dx, dy))
            _key(root, f, loc=pos, rot=(0.35 * (f - 735), pitch, yaw))
            st_len = max(0.22, min(2.60, pos[0] - C.MUZZLE_EXIT_X + 0.10))
            _key(streak, f, scale=(st_len, 1.0, 1.0))
        SA.set_fcurve_interp(root, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.set_fcurve_interp(streak, interp="LINEAR", data_paths=("scale",))
        for obj in (proj, flare, streak):
            SA.keyframe_visibility(obj, [(735, tf)], total_frames=tf)
        companions.append(root)
    return companions


def _build_dynamic_flare_lights(col: Any, local_roots: dict[str, Any]) -> dict[str, Any]:
    """Deep-crimson moving strontium tail light (91W) + halo light (37.5W) — gritty crimson rim on burlap, ZERO peach wash."""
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
    hl_obj, hld = _make_flare_pt("VFX_Strontium_Halo_Light", -0.145, 0.075, _FLARE_LIGHT_RGB)

    for f in SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((285, 315), (525, 575), (735, 780))):
        ff = float(f)
        if ff < 285.0:
            pwr, hpwr = 0.0, 0.0
        elif ff < 528.0:
            pwr, hpwr = 5.2 * C.sub_igniter_glow(ff), 0.0
        elif ff < 548.0:
            t = C.smoothstep(528.0, 548.0, ff)
            pwr, hpwr = C.lerp(5.2, 30.0, t), C.lerp(0.0, 11.7, t)
        else:
            flick = 0.94 + 0.06 * math.sin(0.75 * ff)
            t = C.smoothstep(548.0, 562.0, ff)
            pwr, hpwr = C.lerp(30.0, 91.0, t) * flick, C.lerp(11.7, 37.5, t) * flick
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
    """Assemble opening tracer streak, chamber propellant fire, crimson supersonic jet wake, sparks, laser ribbon & lights."""
    import hero_opening_vfx  # noqa: PLC0415

    opening = hero_opening_vfx.build_opening_tracer_vfx(col, mats)
    fire = _build_chamber_and_muzzle_fire(col, mats)
    jet = _build_strontium_jet_and_sparks(col, mats)
    companions = _build_companion_tracers(col, mats)
    lights = _build_dynamic_flare_lights(col, local_roots)
    return {
        "opening": opening, **fire, **jet, "companions": companions, **lights,
        "all_objects": [
            *opening, fire["chamber_fire"], *fire["muzzle_blasts"], fire["sub_igniter_wisp"],
            jet["tail_jet"], jet["inner_core"], jet["outer_aura"], jet["molten_sparks"],
            jet["hero_streak"], jet["hero_halo"], *companions,
            lights["flare_light"], lights["halo_light"], lights["chamber_light"], lights["muzzle_light"],
        ],
    }
