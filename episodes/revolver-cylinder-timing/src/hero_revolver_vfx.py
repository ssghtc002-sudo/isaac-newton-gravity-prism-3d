"""hero_revolver_vfx.py — Chamber Ignition, Bore Plasma, Hollow-Core Muzzle Blast, Mach Wake & Bullet Tracking Light (<= 340 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import revolver_contract as C
import studio_animation as SA

_AMBER_LIGHT_RGB = (1.0, 0.44, 0.045)  # AgX-calibrated molten amber-gold flash


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.visible_shadow, obj.rotation_mode = parent, False, "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 26, n_t: int = 22, parent: Any = None,
) -> Any:
    bm, rings = bmesh.new(), []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
        rings.append([
            bm.verts.new((x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                          max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t)))
            for j in range(n_t)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True
    return _finish_mesh(name, bm, mat, col, parent=parent)


def _loft_annular_plume(
    name: str, mat: Any, col: Any, length: float, r_in_base: float, r_out_max: float,
    phase: float = 0.0, n_u: int = 28, n_t: int = 40, parent: Any = None, sweep_vertical: bool = False,
) -> Any:
    """High-subdivision organically displaced hollow-core flame sunburst (open center keeps .357 bullet razor-sharp!)."""
    bm, dr = bmesh.new(), 0.5 * (r_out_max - r_in_base)
    prof = [
        (u, a, max(r_in_base, r_in_base + dr * (u ** 0.65) + dr * (max(0.0, math.sin(math.pi * u)) ** 0.62) * math.sin(a)))
        for k in range(n_u) for a in (2.0 * math.pi * k / n_u,) for u in (0.5 * (1.0 - math.cos(a)),)
    ]
    rings = []
    for j in range(n_t):
        th = 2.0 * math.pi * j / n_t
        v_clr = max(0.0, (abs(math.sin(th)) - 0.42) / 0.58) if sweep_vertical else 0.0
        x_mul = (0.58 + 0.84 * v_clr) if sweep_vertical else 1.0
        ring = []
        for u, a, r_k in prof:
            petal = 1.0 + 0.24 * math.sin(5.0 * th + phase) + 0.16 * math.cos(8.0 * th - 4.0 * u + phase) + 0.10 * math.sin(13.0 * th + 6.0 * u)
            rr = max(r_in_base, r_k * petal)
            x = length * x_mul * u + (0.0024 * math.sin(a) * math.sin(math.pi * u) if sweep_vertical else 0.0)
            ring.append(bm.verts.new((x, rr * math.cos(th), rr * math.sin(th))))
        rings.append(ring)
    for j in range(n_t):
        r0, r1 = rings[j], rings[(j + 1) % n_t]
        for k in range(n_u):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % n_u], r0[(k + 1) % n_u])).smooth = True
    return _finish_mesh(name, bm, mat, col, parent=parent)


def _build_chamber_and_bore_fire(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Fiery chamber-to-forcing-cone flash (active @ f=788) + 2-layer turbulent warped molten bore fire (ZERO dot rows!)."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")

    # 1. Fiery chamber-to-forcing-cone propellant flash bursting from brass case mouth (-0.0115) right behind bullet base (f=756..816)
    ch_ign = _loft_closed_x(
        "VFX_Chamber_Ignition", fire_mat, col, lambda u: u,
        lambda u, th: 0.0044 * (max(0.0, math.sin(math.pi * u)) ** 0.55) * (0.80 + 0.20 * math.sin(5.0 * th + 11.0 * u) + 0.10 * math.cos(9.0 * th - 7.0 * u)),
        32, 24, parent=parent,
    )
    for f in sorted(set(range(756, 817, 2)) | {756, 762, 774, 782, 788, 796, 806, 816}):
        bx = C.bullet_x(float(f))
        lx = max(0.006, min(0.030, (bx - 0.0066) - (-0.0115)))
        env = SA.smoothstep(755, 762, f) * (1.0 - 0.85 * SA.smoothstep(794, 816, f))
        _key(ch_ign, f, loc=(-0.0115, 0.0, 0.0), rot=(0.24 * (f - 756), 0.0, 0.0), scale=(lx, max(0.18, env), max(0.18, env)))
    SA.set_fcurve_interp(ch_ign, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(ch_ign, [(756, 816)], total_frames=tf)

    # 2. Dual-layer turbulent 2-stage warped molten amber-gold bore gas chasing bullet down cutaway rifled bore (f=778..864)
    bore_wake = _loft_closed_x(
        "VFX_Bore_Jet_Wake", fire_mat, col, lambda u: -u,
        lambda u, th: 0.00425 * (max(0.0, math.sin(math.pi * (u ** 0.68))) ** 0.52) * (0.76 + 0.20 * math.sin(4.0 * th + 13.0 * u) + 0.12 * math.cos(7.0 * th - 9.0 * u)),
        48, 28, parent=parent,
    )
    bore_core = _loft_closed_x(
        "VFX_Bore_Flame_Core", fire_mat, col, lambda u: -u,
        lambda u, th: 0.00270 * (max(0.0, math.sin(math.pi * (u ** 0.70))) ** 0.50) * (0.78 + 0.22 * math.cos(5.0 * th - 15.0 * u)),
        36, 22, parent=parent,
    )
    bf0, bf1 = 778, 864
    for f in sorted(set(range(bf0, bf1 + 1, 2)) | {bf0, 782, 788, 818, 842, 856, bf1}):
        bx = C.bullet_x(float(f))
        tip_x = min(C.MUZZLE_X - 0.001, bx - 0.0068)
        len_x = max(0.010, min(0.125, tip_x - (C.CYL_GAP_X - 0.003)))
        env = SA.smoothstep(bf0, 784, f) * (1.0 - 0.85 * SA.smoothstep(844, bf1, f))
        sc_r = max(0.16, env)
        _key(bore_wake, f, loc=(tip_x, 0.0, 0.0), rot=(0.20 * (f - bf0), 0.0, 0.0), scale=(len_x, sc_r, sc_r))
        _key(bore_core, f, loc=(tip_x, 0.0, 0.0), rot=(-0.27 * (f - bf0), 0.0, 0.0), scale=(0.92 * len_x, sc_r, sc_r))
    for obj in (bore_wake, bore_core):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(bf0, bf1)], total_frames=tf)
    return {"chamber_ignition": ch_ign, "bore_wake": bore_wake, "bore_core": bore_core}


def _build_gap_side_flash(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Hollow-center radial cylinder-gap flame starburst & wispy smoke at X=+0.0111m (bullet crossing gap stays razor-sharp!)."""
    tf = C.TOTAL_FRAMES
    fan_mat, smoke_mat = _mat(mats, "muzzle_blast_vol", "blast_fire_vol"), _mat(mats, "blast_smoke_vol", "blast_fire_vol")
    # Hollow inner radius 0.0068m > bullet radius 0.0046m so gap flash frames the forcing cone cleanly at f=788!
    fan = _loft_annular_plume("VFX_Gap_SideFlash_Fan", fan_mat, col, 0.010, 0.0068, 0.036, phase=0.6, n_u=24, n_t=36, parent=parent)
    smoke = _loft_annular_plume("VFX_Gap_Smoke_Plume", smoke_mat, col, 0.018, 0.0085, 0.048, phase=2.1, n_u=16, n_t=22, parent=parent)

    gf0, gf1 = 772, 864
    for f in sorted(set(range(gf0, gf1 + 1, 2)) | {gf0, 782, 788, 794, 820, gf1}):
        inten = C.gap_flash_intensity(float(f))
        s = max(0.06, 0.14 + 0.96 * (inten ** 0.72))
        _key(fan, f, loc=(C.CYL_GAP_X - 0.003, 0.0, 0.0), rot=(0.12 * (f - gf0), 0.0, 0.0), scale=(0.82 * s, s, s))
    SA.set_fcurve_interp(fan, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(fan, [(gf0, gf1)], total_frames=tf)

    sf0, sf1 = 796, tf
    for f in sorted(set(range(sf0, sf1 + 1, 4)) | {sf0, 820, 860, 915, sf1}):
        u = SA.smoothstep(sf0, 875, f)
        fade = 1.0 - 0.55 * SA.smoothstep(890, sf1, f)
        sr = max(0.10, (0.28 + 0.88 * u) * fade)
        _key(smoke, f, loc=(C.CYL_GAP_X - 0.004 + 0.008 * u, 0.0, 0.018 * SA.smoothstep(800, sf1, f)), rot=(0.03 * (f - sf0), 0.0, 0.0), scale=(sr, sr, sr))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(sf0, sf1)], total_frames=tf)
    return {"gap_flash_fan": fan, "gap_smoke_plume": smoke}


def _build_hollow_muzzle_blast(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Punchy high-subdivision hollow-core organic AgX molten amber-gold muzzle sunburst + trailing wispy smoke (ZERO Mach triangle!)."""
    tf = C.TOTAL_FRAMES
    muz_mat = _mat(mats, "muzzle_blast_vol", "blast_fire_vol")
    smoke_mat = _mat(mats, "blast_smoke_vol", "blast_fire_vol")

    # Dual counter-phased hollow-core sunbursts (r_in >= 0.0125m; vertical flame sweep keeps flying .357 bullet 100% razor-sharp!)
    crown = _loft_annular_plume("VFX_Muzzle_Crown_Ring", muz_mat, col, 0.022, 0.0125, 0.048, phase=0.4, n_u=32, n_t=48, parent=parent, sweep_vertical=True)
    outer = _loft_annular_plume("VFX_Muzzle_Flame_Outer", muz_mat, col, 0.024, 0.0135, 0.056, phase=2.3, n_u=28, n_t=44, parent=parent, sweep_vertical=True)
    m_smoke = _loft_annular_plume("VFX_Muzzle_Smoke_Ring", smoke_mat, col, 0.026, 0.0150, 0.050, phase=1.8, n_u=18, n_t=24, parent=parent)

    mf0, mf1 = 836, 916
    for f in sorted(set(range(mf0, mf1 + 1, 2)) | {mf0, 842, 850, 856, 875, mf1}):
        inten = C.muzzle_flash_intensity(float(f))
        s = max(0.06, 0.14 + 0.96 * (inten ** 0.70))
        _key(crown, f, loc=(C.MUZZLE_X - 0.002, 0.0, 0.0), rot=(0.05 * math.sin(0.25 * (f - mf0)), 0.0, 0.0), scale=(s, s, s))
        _key(outer, f, loc=(C.MUZZLE_X - 0.001, 0.0, 0.0), rot=(-0.05 * math.sin(0.22 * (f - mf0)), 0.0, 0.0), scale=(0.94 * s, s, s))
    for obj in (crown, outer):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(mf0, mf1)], total_frames=tf)

    # Start wispy cool gunsmoke cleanly AFTER peak flash (f=860..960) so f=856 is pure blazing amber-gold fire!
    sm0, sm1 = 860, tf
    for f in sorted(set(range(sm0, sm1 + 1, 4)) | {sm0, 880, 902, 926, sm1}):
        u = SA.smoothstep(sm0, 932, f)
        fade = 1.0 - 0.50 * SA.smoothstep(910, sm1, f)
        s = max(0.12, (0.34 + 0.84 * u) * fade)
        _key(m_smoke, f, loc=(C.MUZZLE_X - 0.004 + 0.014 * u, 0.004 * u, 0.016 * SA.smoothstep(868, sm1, f)), rot=(-0.03 * (f - sm0), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(m_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(m_smoke, [(sm0, sm1)], total_frames=tf)
    return {"muzzle_crown": crown, "muzzle_outer": outer, "muzzle_smoke": m_smoke}


def _build_spark_cluster(
    name: str, mat: Any, col: Any, parent: Any, origin: tuple[float, float, float],
    f0: int, f1: int, count: int, radial_mode: bool, seed: int,
) -> Any:
    """Thin high-velocity incandescent golden gunpowder spark streaks on outer cones (never obscure bullet centerline!)."""
    rng, bm = random.Random(seed), bmesh.new()
    z_axis = Vector((0.0, 0.0, 1.0))
    for _ in range(count):
        if radial_mode:
            th = rng.uniform(0.0, 2.0 * math.pi)
            d = Vector((rng.uniform(-0.12, 0.24), math.cos(th), math.sin(th))).normalized()
            r0 = rng.uniform(0.014, 0.068)
            slen, srad = rng.uniform(0.0075, 0.0165), rng.uniform(0.00038, 0.00072)
        else:
            # Outer cone angles (18..54 deg) so sparks frame the flying .357 bullet cleanly without crossing its nose!
            ang, phi = rng.uniform(0.32, 0.94), rng.uniform(0.0, 2.0 * math.pi)
            d = Vector((math.cos(ang), math.sin(ang) * math.cos(phi), math.sin(ang) * math.sin(phi))).normalized()
            r0 = rng.uniform(0.018, 0.110)
            slen, srad = rng.uniform(0.0095, 0.0205), rng.uniform(0.00042, 0.00078)
        rot_m = z_axis.rotation_difference(d).to_matrix().to_4x4()
        mat_s = Matrix.Translation(d * r0) @ rot_m @ Matrix.Diagonal((srad, srad, slen * 0.5, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=mat_s)
    obj = _finish_mesh(name, bm, mat, col, parent=parent)
    tf = C.TOTAL_FRAMES
    for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, f1}):
        u = SA.smoothstep(f0, f1, f)
        fade = 1.0 - 0.78 * SA.smoothstep(f0 + 0.52 * (f1 - f0), f1, f)
        sc = max(0.05, (0.24 + 1.38 * (u ** 0.65)) * fade)
        drift_x = (0.0 if radial_mode else 0.036 * u)
        _key(obj, f, loc=(origin[0] + drift_x, origin[1], origin[2] - 0.006 * u * u), scale=(sc, sc, sc))
    SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "scale"))
    SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
    return obj


def _build_blast_and_bullet_lights(col: Any) -> tuple[Any, Any, Any]:
    """Gap & muzzle amber flash lights + dedicated bullet rim-tracking accent light so copper .357 gleams in bore & air."""
    tf, lights = C.TOTAL_FRAMES, []
    specs = (
        ("VFX_Gap_Flash_Light", (C.CYL_GAP_X + 0.004, -0.026, 0.006), 0.012, 16.0, C.gap_flash_intensity, 770, 870),
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.024, -0.028, 0.008), 0.018, 22.0, C.muzzle_flash_intensity, 834, 936),
    )
    for name, loc, soft_r, peak_w, fn, f0, f1 in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = _AMBER_LIGHT_RGB, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        for f in sorted({1, f0 - 1, f0, f1, min(tf, f1 + 1), tf} | set(range(f0, f1 + 1, 2))):
            ld.energy = peak_w * fn(float(f))
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)

    # Dedicated bullet rim-tracking light (f=756..960) illuminating copper jacket & rifling grooves down bore & in desert flight
    ld_b = bpy.data.lights.new("VFX_Bullet_Rim_Light", type="POINT")
    ld_b.color, ld_b.shadow_soft_size = (1.0, 0.90, 0.72), 0.014
    if hasattr(ld_b, "use_custom_distance"):
        ld_b.use_custom_distance, ld_b.cutoff_distance = True, 0.14
    lo_b = bpy.data.objects.new("VFX_Bullet_Rim_Light", ld_b)
    col.objects.link(lo_b)
    for f in sorted({1, 755, 756, 782, 818, 842, 856, 902, tf} | set(range(756, tf + 1, 4))):
        bx = C.bullet_x(float(f))
        lo_b.location = (bx + 0.010, -0.028, 0.020)
        lo_b.keyframe_insert("location", frame=f)
        ld_b.energy = 3.8 * SA.smoothstep(755, 764, f)
        ld_b.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_b, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_b, interp="LINEAR", data_paths=("energy",))
    return lights[0], lights[1], lo_b


def build_hero_revolver_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe chamber/bore turbulent molten fire, hollow gap/muzzle sunbursts, sparks & bullet rim light."""
    parent = local_roots.get("hero")
    spark_mat = _mat(mats, "spark_ember", "blast_fire_vol")
    bore = _build_chamber_and_bore_fire(col, mats, parent)
    gap = _build_gap_side_flash(col, mats, parent)
    muz = _build_hollow_muzzle_blast(col, mats, parent)
    gap_sparks = _build_spark_cluster("VFX_Gap_Sparks", spark_mat, col, parent, (C.CYL_GAP_X + 0.0005, 0.0, 0.0), 776, 864, 24, True, 35701)
    muz_sparks = _build_spark_cluster("VFX_Muzzle_Sparks", spark_mat, col, parent, (C.MUZZLE_X + 0.004, 0.0, 0.0), 838, 932, 42, False, 35702)
    gap_light, muzzle_light, bullet_light = _build_blast_and_bullet_lights(col)
    return {
        **bore, **gap, **muz, "gap_sparks": gap_sparks, "muzzle_sparks": muz_sparks,
        "gap_light": gap_light, "muzzle_light": muzzle_light, "bullet_light": bullet_light,
        "all_objects": [
            bore["chamber_ignition"], bore["bore_wake"], bore["bore_core"],
            gap["gap_flash_fan"], gap["gap_smoke_plume"],
            muz["muzzle_crown"], muz["muzzle_outer"], muz["muzzle_smoke"],
            gap_sparks, muz_sparks, gap_light, muzzle_light, bullet_light,
        ],
    }
