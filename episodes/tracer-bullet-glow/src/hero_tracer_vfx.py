"""hero_tracer_vfx.py — Chamber Propellant Fire, 2000°C Crimson Strontium Tail Jet, Corkscrew Sparks, Laser Arcs & 85W Flare Light (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import tracer_contract as C

_BORE_SAFE_R = 0.00605
_FLARE_LIGHT_RGB = (1.0, 0.14, 0.04)
_POWDER_LIGHT_RGB = (1.0, 0.46, 0.05)


def _mat(mats: dict[str, Any], key: str, fallback: str = "strontium_flare_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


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


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 36, n_t: int = 28, flip: bool = False, parent: Any = None,
) -> Any:
    """Watertight displaced manifold volumetric envelope revolved along local X."""
    bm = bmesh.new()
    rings = [
        [bm.verts.new((
            x_fn(i / float(n_u)),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
            max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
        )) for j in range(n_t)]
        for i in range(1, n_u)
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip else (r0[j], r0[jn], r1[jn], r1[j]))
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (((ring[j], pole, ring[jn]) if flip else (ring[j], ring[jn], pole))
                   if is_end else ((pole, ring[j], ring[jn]) if flip else (pole, ring[jn], ring[j])))
            bm.faces.new(tri)
    return _finish_mesh(name, bm, mat, col, parent=parent, cast_shadow=False)


def _build_chamber_and_muzzle_fire(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Chamber propellant fire (f=254..495) blasting into 2mm base orifice + muzzle brake gas blast + sub-igniter wisp."""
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

    # Dual swept-back muzzle-brake gas blast plumes (f=468..516)
    m_blasts: list[Any] = []
    for idx, (bx, sy, yaw_deg) in enumerate(((0.556, -0.020, -142.0), (0.556, 0.020, 142.0), (0.592, -0.020, -135.0), (0.592, 0.020, 135.0))):
        mb = _loft_closed_x(
            f"VFX_Muzzle_Brake_Blast_{idx:02d}", m_pow, col,
            lambda u: 0.088 * u,
            lambda u, th: (0.0042 + 0.0165 * math.sin(math.pi * u)) * (1.0 + 0.22 * math.sin(4.0 * th + 8.0 * u)),
            24, 22,
        )
        mb.location = (bx, sy, 0.0)
        for f in sorted(set(range(468, 517, 2)) | {468, 472, 478, 492, 516}):
            env = C.smoothstep(468.0, 475.0, float(f)) * (1.0 - 0.94 * C.smoothstep(480.0, 516.0, float(f)))
            s = max(0.05, 1.15 * env)
            _key(mb, f, rot=(0.18 * (f - 468), 0.0, math.radians(yaw_deg)), scale=(s * 1.12, s, s))
        SA.set_fcurve_interp(mb, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(mb, [(468, 516)], total_frames=tf)
        m_blasts.append(mb)

    # Amber sub-igniter delay spark wisp (f=292..554) bridging base orifice to main strontium eruption
    wisp = _loft_closed_x(
        "VFX_SubIgniter_Spark_Wisp", m_pow, col,
        lambda u: -u,
        lambda u, th: 0.0028 * math.sin(0.5 * math.pi * min(1.0, u / 0.14)) * (1.0 - 0.72 * u) * (1.0 + 0.20 * math.sin(3.0 * th + 12.0 * u)),
        24, 20, flip=True,
    )
    for f in sorted(set(range(292, 555, 3)) | {292, 296, 340, 472, 528, 548, 554}):
        ff = float(f)
        gl = C.sub_igniter_glow(ff)
        lx = max(0.006, 0.032 * gl * (1.0 + 0.12 * math.sin(0.8 * ff)))
        syz = max(0.12, 0.95 * gl)
        _key(wisp, f, loc=(C.bullet_x(ff) + 0.001, 0.0, 0.0), rot=(1.2 * C.bullet_spin_rad(ff), 0.0, 0.0), scale=(lx, syz, syz))
    SA.set_fcurve_interp(wisp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wisp, [(292, 554)], total_frames=tf)
    return {"chamber_fire": chamber_fire, "muzzle_blasts": m_blasts, "sub_igniter_wisp": wisp}


def _build_strontium_jet_and_sparks(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """2000°C Crimson Strontium Rocket Tail Jet (f=528..960) + Corkscrew Spark Ribbon + Nocturnal Laser Streak."""
    tf = C.TOTAL_FRAMES
    m_flare, m_streak = _mat(mats, "strontium_flare_vol"), _mat(mats, "laser_streak_mat")

    def _jet_r(u: float, th: float) -> float:
        noz = math.sin(0.5 * math.pi * min(1.0, u / 0.06))
        tail = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.22))
        mach = 1.0 + 0.20 * abs(math.sin(3.5 * math.pi * u)) * (1.0 - 0.45 * u)
        base_r = C.lerp(0.0022, 0.0115, C.smoothstep(0.0, 0.28, u)) * (1.0 - 0.52 * u)
        turb = 0.13 * math.sin(3.0 * th + 12.0 * u) + 0.08 * math.cos(5.0 * th - 16.0 * u)
        return max(0.00025, base_r * noz * tail * mach * (1.0 + min(noz, tail) * turb))

    tail_jet = _loft_closed_x("VFX_Strontium_Tail_Jet", m_flare, col, lambda u: -u, _jet_r, 42, 32, flip=True)
    inner_core = _loft_closed_x("VFX_Strontium_Inner_Core", m_flare, col, lambda u: -u, lambda u, th: 0.46 * _jet_r(u, th + 1.1), 32, 24, flip=True)

    # Dual intertwined 3.5-turn corkscrew aerodynamic magnesium spark ribbons + 16 orbiting incandescent spark shards
    bm_sp = bmesh.new()
    n_s, n_c = 72, 6
    for phase in (0.0, math.pi):
        rings = []
        for i in range(n_s + 1):
            u = i / float(n_s)
            x, ang = -u, phase + 2.0 * math.pi * 3.5 * u
            hr = C.lerp(0.0022, 0.0195, u ** 0.85)
            tr = 0.00145 * math.sin(math.pi * u) * (1.0 - 0.30 * u) + 0.00018
            ctr = Vector((x, hr * math.cos(ang), hr * math.sin(ang)))
            rad = Vector((0.0, math.cos(ang), math.sin(ang)))
            bn = Vector((0.0, -math.sin(ang), math.cos(ang)))
            rings.append([bm_sp.verts.new(ctr + (rad * math.cos(2.0 * math.pi * k / n_c) + bn * math.sin(2.0 * math.pi * k / n_c)) * tr) for k in range(n_c)])
        for i in range(n_s):
            for k in range(n_c):
                kn = (k + 1) % n_c
                bm_sp.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
        bm_sp.faces.new(list(reversed(rings[0]))); bm_sp.faces.new(rings[-1])
    for idx in range(16):
        u = 0.06 + 0.88 * (idx / 15.0)
        ang = idx * 2.39996
        hr = C.lerp(0.0038, 0.0280, u) * (0.85 + 0.25 * math.sin(idx * 1.9))
        m = Matrix.Translation((-u, hr * math.cos(ang), hr * math.sin(ang))) @ Matrix.Rotation(ang, 4, "X") @ Matrix.Diagonal((0.022, 0.0014, 0.0014, 1.0))
        bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0, matrix=m)
    corkscrew = _finish_mesh("VFX_Corkscrew_Sparks", bm_sp, m_streak, col)

    # Tapered nocturnal crimson laser persistence streak (local X in [-1..0], Generated.X=0 tail fade -> 1.0 blazing head!)
    hero_streak = _loft_closed_x(
        "VFX_Hero_Laser_Streak", m_streak, col,
        lambda u: -u,
        lambda u, _th: C.lerp(0.0052, 0.0014, u ** 0.75) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.08 + 0.05)),
        36, 18, flip=True,
    )

    kfs = SA.collect_adaptive_keyframes(tf, base_step=3, dense_windows=((526, 585), (735, 845)))
    for f in kfs:
        if f < 528:
            continue
        ff = float(f)
        bx, spin, fl, st = C.bullet_x(ff), C.bullet_spin_rad(ff), C.strontium_flame_len(ff), C.streak_intensity(ff)
        rad_j = C.lerp(0.58, 1.18, C.smoothstep(528.0, 568.0, ff)) * C.lerp(1.0, 1.55, C.smoothstep(740.0, 880.0, ff))
        _key(tail_jet, f, loc=(bx + 0.0015, 0.0, 0.0), rot=(1.45 * spin, 0.0, 0.0), scale=(max(0.015, fl), rad_j, rad_j))
        _key(inner_core, f, loc=(bx + 0.0015, 0.0, 0.0), rot=(-1.25 * spin, 0.0, 0.0), scale=(max(0.008, 0.44 * fl), 0.92 * rad_j, 0.92 * rad_j))
        sp_len = max(0.03, 1.25 * fl)
        sp_rad = max(0.15, (0.30 + 0.85 * st) * C.lerp(1.0, 1.50, C.smoothstep(740.0, 880.0, ff)))
        _key(corkscrew, f, loc=(bx - 0.001, 0.0, 0.0), rot=(1.15 * spin, 0.0, 0.0), scale=(sp_len, sp_rad, sp_rad))
        max_avail = max(0.06, bx - C.MUZZLE_EXIT_X)
        target_len = C.lerp(0.12, 0.68, C.smoothstep(535.0, 740.0, ff)) + 2.85 * C.smoothstep(740.0, 910.0, ff)
        st_rad = max(0.10, (0.28 + 0.95 * st) * C.lerp(1.0, 2.20, C.smoothstep(740.0, 900.0, ff)))
        _key(hero_streak, f, loc=(bx - 0.003, 0.0, 0.0), rot=(0.45 * spin, 0.0, 0.0), scale=(min(max_avail, target_len), st_rad, st_rad))

    for obj, f0 in ((tail_jet, 528), (inner_core, 528), (corkscrew, 535), (hero_streak, 535)):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, tf)], total_frames=tf)
    return {"tail_jet": tail_jet, "inner_core": inner_core, "corkscrew": corkscrew, "hero_streak": hero_streak}


def _build_companion_tracers(col: Any, mats: dict[str, Any]) -> list[Any]:
    """2 companion nocturnal tracer rounds (`C.companion_tracer_pos`) painting parallel crimson laser arcs (f=735..960)."""
    tf = C.TOTAL_FRAMES
    m_cu, m_red = _mat(mats, "copper_jacket"), _mat(mats, "crimson_tip_paint")
    m_streak, m_flare = _mat(mats, "laser_streak_mat"), _mat(mats, "strontium_flare_vol")
    companions: list[Any] = []

    for idx in (0, 1):
        root = bpy.data.objects.new(f"Companion_Tracer_{idx:02d}", None)
        root.empty_display_type, root.empty_display_size, root.rotation_mode = "PLAIN_AXES", 0.02, "XYZ"
        col.objects.link(root)

        # Solid crimson-tipped .50 BMG companion projectile + crimson flare + 1.8m laser streak
        bm_p = bmesh.new()
        us = (0.0, 0.007, 0.030, 0.0445, 0.052, 0.0587)
        rs = (0.0054, 0.0065, 0.0065, 0.0042, 0.0022, 0.0004)
        rings = [[bm_p.verts.new((u, r * math.cos(2.0 * math.pi * k / 20), r * math.sin(2.0 * math.pi * k / 20))) for k in range(20)] for u, r in zip(us, rs)]
        for i in range(len(us) - 1):
            mi = 1 if us[i] >= C.RED_TIP_U[0] - 1e-5 else 0
            for k in range(20):
                kn = (k + 1) % 20
                bm_p.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).material_index = mi
        bm_p.faces.new(list(reversed(rings[0]))); bm_p.faces.new(rings[-1]).material_index = 1
        proj = _finish_mesh(f"Companion_Projectile_{idx:02d}", bm_p, (m_cu, m_red), col, parent=root, cast_shadow=False)

        flare = _loft_closed_x(f"Companion_Flare_{idx:02d}", m_flare, col, lambda u: -0.58 * u,
                               lambda u, th: 0.011 * math.sin(math.pi * u) * (1.0 + 0.14 * math.sin(3.0 * th + 8.0 * u)), 24, 18, flip=True, parent=root)
        streak = _loft_closed_x(f"Companion_Laser_Streak_{idx:02d}", m_streak, col, lambda u: -u,
                                lambda u, _th: C.lerp(0.0105, 0.0028, u ** 0.75) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.08 + 0.05)), 28, 16, flip=True, parent=root)

        kfs = sorted(set(range(735, tf + 1, 4)) | {735, 755, 815, 910, tf})
        for f in kfs:
            ff = float(f)
            _, pos = C.companion_tracer_pos(ff, idx)
            _, pos_n = C.companion_tracer_pos(min(float(tf), ff + 2.0), idx)
            dx, dy, dz = max(1e-4, pos_n[0] - pos[0]), pos_n[1] - pos[1], pos_n[2] - pos[2]
            yaw, pitch = math.atan2(dy, dx), -math.atan2(dz, math.hypot(dx, dy))
            _key(root, f, loc=pos, rot=(0.35 * (f - 735), pitch, yaw))
            st_len = max(0.18, min(2.40, pos[0] - C.MUZZLE_EXIT_X + 0.25))
            _key(streak, f, scale=(st_len, 1.0, 1.0))
        SA.set_fcurve_interp(root, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.set_fcurve_interp(streak, interp="LINEAR", data_paths=("scale",))
        for obj in (proj, flare, streak):
            SA.keyframe_visibility(obj, [(735, tf)], total_frames=tf)
        companions.append(root)
    return companions


def _build_dynamic_flare_lights(col: Any, local_roots: dict[str, Any]) -> dict[str, Any]:
    """Moving 85W crimson-orange POINT light parented behind bullet tail (0W->85W @ f=548) + chamber/muzzle flash lights."""
    tf = C.TOTAL_FRAMES
    bullet_root = local_roots.get("bullet") or bpy.data.objects.get("Bullet_Root")

    # 1. Dynamic Moving 85W Crimson-Orange Strontium Tail Flare Light (parented behind bullet tail)
    ld = bpy.data.lights.new("VFX_Strontium_Flare_Light", type="POINT")
    ld.color, ld.shadow_soft_size = _FLARE_LIGHT_RGB, 0.018
    fl_obj = bpy.data.objects.new("VFX_Strontium_Flare_Light", ld)
    fl_obj.parent, fl_obj.location = bullet_root, (-0.024, 0.0, 0.0) if bullet_root is not None else (C.BULLET_SEAT_X - 0.024, 0.0, 0.0)
    col.objects.link(fl_obj)

    for f in SA.collect_adaptive_keyframes(tf, base_step=6, dense_windows=((285, 315), (525, 575), (735, 780))):
        ff = float(f)
        if ff < 285.0:
            pwr = 0.0
        elif ff < 528.0:
            pwr = 6.5 * C.sub_igniter_glow(ff)
        elif ff < 548.0:
            pwr = C.lerp(6.5, 28.0, C.smoothstep(528.0, 548.0, ff))
        else:
            pwr = C.lerp(28.0, 85.0, C.smoothstep(548.0, 562.0, ff)) * (0.95 + 0.05 * math.sin(0.75 * ff))
        ld.energy = pwr; ld.keyframe_insert("energy", frame=f)
        if bullet_root is None:
            _key(fl_obj, f, loc=(C.bullet_x(ff) - 0.024, 0.0, 0.0))
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))

    # 2. Chamber & Muzzle-Exit Amber Propellant Flash Lights (f=252..516)
    aux_lights: list[Any] = []
    for name, loc, peak, f0, f1 in (
        ("VFX_Chamber_Flash_Light", (-0.128, -0.015, 0.006), 55.0, 252, 495),
        ("VFX_Muzzle_Flash_Light", (0.585, -0.018, 0.006), 48.0, 466, 518),
    ):
        ad = bpy.data.lights.new(name, type="POINT")
        ad.color, ad.shadow_soft_size = _POWDER_LIGHT_RGB, 0.014
        ao = bpy.data.objects.new(name, ad)
        ao.location = loc; col.objects.link(ao)
        for f in sorted(set(range(f0, f1 + 1, 3)) | {1, f0 - 1, f0, f1, f1 + 1, tf}):
            ff = float(f)
            if name.startswith("VFX_Chamber"):
                e = peak * C.powder_gas_intensity(ff) if f0 <= f <= f1 else 0.0
            else:
                e = peak * C.smoothstep(468.0, 474.0, ff) * (1.0 - C.smoothstep(478.0, 515.0, ff)) if f0 <= f <= f1 else 0.0
            ad.energy = e; ad.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ad, interp="LINEAR", data_paths=("energy",))
        aux_lights.append(ao)
    return {"flare_light": fl_obj, "chamber_light": aux_lights[0], "muzzle_light": aux_lights[1]}


def build_hero_tracer_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble chamber propellant fire, 2000°C strontium tail jet, corkscrew sparks, laser arcs & 85W flare light."""
    fire = _build_chamber_and_muzzle_fire(col, mats)
    jet = _build_strontium_jet_and_sparks(col, mats)
    companions = _build_companion_tracers(col, mats)
    lights = _build_dynamic_flare_lights(col, local_roots)
    return {
        **fire, **jet, "companions": companions, **lights,
        "all_objects": [
            fire["chamber_fire"], *fire["muzzle_blasts"], fire["sub_igniter_wisp"],
            jet["tail_jet"], jet["inner_core"], jet["corkscrew"], jet["hero_streak"],
            *companions, lights["flare_light"], lights["chamber_light"], lights["muzzle_light"],
        ],
    }
