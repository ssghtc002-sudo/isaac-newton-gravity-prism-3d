"""hero_revolver_vfx.py — Crisp AgX Cylinder-Gap Flame Jet, .357 Muzzle Crown, Incandescent Sparks & Blast Lights (<= 330 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import revolver_contract as C
import studio_animation as SA

_AMBER_LIGHT_RGB = (1.0, 0.44, 0.045)  # AgX-calibrated molten amber-gold flash (zero milky pink/white)


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any = None) -> Any:
    """Finalize watertight VFX manifold, appending material BEFORE `bm.to_mesh` (Blender 5.3)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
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


def _make_displaced_icosphere(
    name: str, mat: Any, col: Any, subdiv: int, disp_fn: Callable[[float, float, float], tuple[float, float, float]],
    parent: Any = None,
) -> Any:
    """Watertight high-subdivision displaced volumetric manifold (zero basic spheres, zero Voronoi webs)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        v.co = Vector(disp_fn(v.co.x, v.co.y, v.co.z))
    return _finish_mesh(name, bm, mat, col, parent=parent)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 32, n_t: int = 28, parent: Any = None,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local +X."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
        rings.append([
            bm.verts.new((
                x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
            )) for j in range(n_t)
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


def _build_gap_side_flash(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Signature 0.15 mm cylinder-gap supersonic radial flame fan, hot core & trailing gunsmoke at X=+0.0111m."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")
    smoke_mat = _mat(mats, "blast_smoke_vol", "blast_fire_vol")

    def _gap_fan_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        r_yz = math.hypot(ny, nz)
        # Sharp supersonic radial flame tongues jetting up/down/sideways out of the 0.15 mm gap
        jets = 0.72 + 0.44 * (max(0.0, 0.5 + 0.5 * math.cos(4.0 * th + 0.25)) ** 1.4) + 0.24 * math.sin(7.0 * th - 0.5)
        turb = 1.0 + 0.14 * math.sin(7.5 * nx + 5.0 * th) + 0.08 * math.cos(10.0 * r_yz - 6.0 * th)
        rx = 0.0105 * (0.45 + 0.75 * (1.0 - 0.35 * r_yz)) * turb
        return (nx * rx, ny * 0.058 * jets * turb, nz * 0.062 * jets * turb)

    def _gap_core_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        rip = 1.0 + 0.22 * math.sin(6.0 * th + 0.8) + 0.12 * math.cos(9.0 * th - 3.0 * nx)
        return (nx * 0.0068 * rip, ny * 0.032 * rip, nz * 0.034 * rip)

    def _gap_smoke_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        billow = 1.0 + 0.26 * math.sin(4.0 * th + 1.1) + 0.16 * math.cos(7.0 * th + 4.0 * nx) + 0.09 * math.sin(10.0 * ny - 6.0 * nz)
        return (nx * 0.018 * billow, ny * 0.068 * billow, nz * 0.058 * billow)

    fan = _make_displaced_icosphere("VFX_Gap_SideFlash_Fan", fire_mat, col, subdiv=4, disp_fn=_gap_fan_disp, parent=parent)
    core = _make_displaced_icosphere("VFX_Gap_SideFlash_Core", fire_mat, col, subdiv=3, disp_fn=_gap_core_disp, parent=parent)
    smoke = _make_displaced_icosphere("VFX_Gap_Smoke_Plume", smoke_mat, col, subdiv=4, disp_fn=_gap_smoke_disp, parent=parent)

    for obj, f0, f1, x_shift, s_mul, spin in (
        (fan, 772, 868, 0.0012, 1.00, 0.11),
        (core, 772, 854, 0.0008, 1.00, -0.15),
    ):
        obj.location = (C.CYL_GAP_X + x_shift, C.BORE_Y, C.BORE_Z)
        kfs = sorted(set(range(f0, f1 + 1, 2)) | {f0, 778, 782, 788, 794, 815, f1})
        for f in kfs:
            inten = C.gap_flash_intensity(float(f))
            s = max(0.04, s_mul * (0.14 + 1.04 * (inten ** 0.70)))
            sx = max(0.05, s * (0.85 + 0.25 * inten))
            _key(obj, f, rot=(spin * (f - f0), 0.0, 0.0), scale=(sx, s, s))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Wispy radial gap gunsmoke trailing cleanly AFTER peak flash (f=788..960)
    sf0, sf1 = 788, tf
    for f in sorted(set(range(sf0, sf1 + 1, 4)) | {sf0, 794, 820, 860, 915, sf1}):
        u = SA.smoothstep(sf0, 860, f)
        drift_z = 0.022 * SA.smoothstep(795, sf1, f)
        drift_x = 0.008 * SA.smoothstep(790, sf1, f)
        fade = 1.0 - 0.48 * SA.smoothstep(890, sf1, f)
        sr = max(0.08, (0.24 + 0.98 * u) * fade)
        sx = max(0.08, (0.30 + 0.80 * u) * fade)
        _key(smoke, f, loc=(C.CYL_GAP_X + drift_x, 0.0, drift_z), rot=(0.032 * (f - sf0), 0.0, 0.0), scale=(sx, sr, sr))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(sf0, sf1)], total_frames=tf)
    return {"gap_flash_fan": fan, "gap_flash_core": core, "gap_smoke_plume": smoke}


def _build_muzzle_flash_and_smoke(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Crisp subdiv=4 .357 Mach-diamond forward flame lance, 6-petal star crown, trailing smoke & bore jet."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")
    smoke_mat = _mat(mats, "blast_smoke_vol", "blast_fire_vol")

    def _fireball_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        u_fwd = 0.5 * (nx + 1.0)
        # Crisp supersonic Mach-diamond forward lance taper
        taper = (0.38 + 0.72 * math.sin(math.pi * max(0.0, min(1.0, u_fwd)))) * (1.0 - 0.28 * u_fwd)
        tongues = (
            1.0 + 0.28 * math.sin(5.0 * th + 3.6 * nx)
            + 0.18 * math.cos(7.0 * th - 5.2 * nx)
            + 0.10 * math.sin(11.0 * nz + 6.5 * ny)
        )
        return (nx * 0.072 * (1.0 + 0.12 * math.sin(4.0 * th)), ny * 0.032 * taper * tongues, nz * 0.032 * taper * tongues)

    def _crown_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        petals = 0.46 + 0.68 * (max(0.0, 0.5 + 0.5 * math.cos(6.0 * th + 0.35)) ** 1.8)
        turb = 1.0 + 0.16 * math.sin(9.0 * th + 5.0 * nx) + 0.08 * math.cos(12.0 * nz)
        return (nx * 0.014 * turb, ny * 0.056 * petals * turb, nz * 0.056 * petals * turb)

    def _muzzle_smoke_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        billow = 1.0 + 0.28 * math.sin(4.0 * th + 3.4 * nx) + 0.18 * math.cos(6.0 * th - 5.2 * ny) + 0.10 * math.sin(9.0 * nz + 4.0 * nx)
        return (nx * 0.072 * billow, ny * 0.044 * billow, nz * 0.044 * billow)

    fireball = _make_displaced_icosphere("VFX_Muzzle_Fireball", fire_mat, col, subdiv=4, disp_fn=_fireball_disp, parent=parent)
    crown = _make_displaced_icosphere("VFX_Muzzle_Crown_Petals", fire_mat, col, subdiv=4, disp_fn=_crown_disp, parent=parent)
    m_smoke = _make_displaced_icosphere("VFX_Muzzle_Smoke_Wake", smoke_mat, col, subdiv=4, disp_fn=_muzzle_smoke_disp, parent=parent)

    mf0, mf1 = 834, 944
    mkfs = sorted(set(range(mf0, mf1 + 1, 2)) | {mf0, 840, 842, 850, 856, 858, 880, 910, mf1})
    for f in mkfs:
        inten = C.muzzle_flash_intensity(float(f))
        s = max(0.04, 0.12 + 1.06 * (inten ** 0.68))
        reach = 0.058 * s
        _key(fireball, f, loc=(C.MUZZLE_X + 0.004 + reach, 0.0, 0.0), rot=(0.15 * (f - mf0), 0.0, 0.0), scale=(s * 1.12, s, s))
        sc = max(0.04, 0.12 + 1.04 * (inten ** 0.65))
        _key(crown, f, loc=(C.MUZZLE_X + 0.010, 0.0, 0.0), rot=(-0.12 * (f - mf0), 0.0, 0.0), scale=(sc, sc, sc))
    for obj in (fireball, crown):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(mf0, mf1)], total_frames=tf)

    # Trailing muzzle smoke delayed slightly after peak flash (f=852..960) so fireball stays razor-clean
    sm0, sm1 = 852, tf
    for f in sorted(set(range(sm0, sm1 + 1, 3)) | {sm0, 858, 875, 910, sm1}):
        u = SA.smoothstep(sm0, 926, f)
        fade = 1.0 - 0.38 * SA.smoothstep(915, sm1, f)
        sx = max(0.10, (0.26 + 1.08 * u) * fade)
        syz = max(0.10, (0.22 + 1.02 * u) * fade)
        _key(
            m_smoke, f,
            loc=(C.MUZZLE_X + 0.042 + 0.072 * u, 0.0, 0.016 * SA.smoothstep(862, sm1, f)),
            rot=(0.04 * (f - sm0), 0.0, 0.0), scale=(sx, syz, syz),
        )
    SA.set_fcurve_interp(m_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(m_smoke, [(sm0, sm1)], total_frames=tf)

    # Incandescent bore wake trailing behind spinning .357 copper bullet (f=780..885)
    bore_wake = _loft_closed_x(
        "VFX_Bore_Jet_Wake", fire_mat, col,
        lambda u: -u,
        lambda u, th: 0.0040 * math.sin(math.pi * max(0.0, min(1.0, u))) * (1.0 + 0.14 * math.sin(4.0 * th + 8.0 * u)),
        n_u=24, n_t=20, parent=parent,
    )
    bf0, bf1 = 780, 885
    for f in sorted(set(range(bf0, bf1 + 1, 3)) | {bf0, 784, 842, 856, bf1}):
        bx = C.bullet_x(float(f))
        tip_x = min(C.MUZZLE_X + 0.085, bx - 0.006)
        len_x = max(0.008, min(0.082, tip_x - C.CYL_GAP_X))
        env = max(0.06, max(C.gap_flash_intensity(float(f)), C.muzzle_flash_intensity(float(f))))
        _key(bore_wake, f, loc=(tip_x, 0.0, 0.0), rot=(0.16 * (f - bf0), 0.0, 0.0), scale=(len_x, env, env))
    SA.set_fcurve_interp(bore_wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(bore_wake, [(bf0, bf1)], total_frames=tf)
    return {"muzzle_fireball": fireball, "muzzle_crown": crown, "muzzle_smoke": m_smoke, "bore_wake": bore_wake}


def _build_spark_cluster(
    name: str, mat: Any, col: Any, parent: Any, origin: tuple[float, float, float],
    f0: int, f1: int, count: int, radial_mode: bool, seed: int,
) -> Any:
    """High-velocity stretched incandescent gunpowder spark streaks expanding outward along ballistic vectors."""
    rng, bm = random.Random(seed), bmesh.new()
    z_axis = Vector((0.0, 0.0, 1.0))
    for _ in range(count):
        if radial_mode:
            th = rng.uniform(0.0, 2.0 * math.pi)
            d = Vector((rng.uniform(-0.14, 0.28), math.cos(th), math.sin(th))).normalized()
            r0 = rng.uniform(0.016, 0.078)
            slen, srad = rng.uniform(0.0090, 0.0195), rng.uniform(0.00072, 0.00135)
        else:
            ang, phi = rng.uniform(0.05, 0.48), rng.uniform(0.0, 2.0 * math.pi)
            d = Vector((math.cos(ang), math.sin(ang) * math.cos(phi), math.sin(ang) * math.sin(phi))).normalized()
            r0 = rng.uniform(0.020, 0.125)
            slen, srad = rng.uniform(0.0110, 0.0240), rng.uniform(0.00080, 0.00150)
        rot_m = z_axis.rotation_difference(d).to_matrix().to_4x4()
        mat_s = Matrix.Translation(d * r0) @ rot_m @ Matrix.Diagonal((srad, srad, slen * 0.5, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0, matrix=mat_s)
    obj = _finish_mesh(name, bm, mat, col, parent=parent)
    tf = C.TOTAL_FRAMES
    for f in sorted(set(range(f0, f1 + 1, 2)) | {f0, f1}):
        u = SA.smoothstep(f0, f1, f)
        fade = 1.0 - 0.72 * SA.smoothstep(f0 + 0.58 * (f1 - f0), f1, f)
        sc = max(0.05, (0.22 + 1.45 * (u ** 0.65)) * fade)
        drift_x = (0.0 if radial_mode else 0.042 * u)
        _key(obj, f, loc=(origin[0] + drift_x, origin[1], origin[2] - 0.006 * u * u), scale=(sc, sc, sc))
    SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "scale"))
    SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
    return obj


def _build_blast_lights(col: Any) -> tuple[Any, Any]:
    """18W amber cylinder-gap POINT light + 28W amber muzzle POINT light keyed strictly to contract intensities."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Gap_Flash_Light", (C.CYL_GAP_X + 0.004, -0.028, 0.006), 0.014, 18.0, C.gap_flash_intensity, 770, 876),
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.034, -0.030, 0.008), 0.020, 28.0, C.muzzle_flash_intensity, 832, 952),
    )
    lights: list[Any] = []
    for name, loc, soft_r, peak_w, fn, f0, f1 in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = _AMBER_LIGHT_RGB, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        kfs = sorted({1, f0 - 1, f0, f1, min(tf, f1 + 1), tf} | set(range(f0, f1 + 1, 2)))
        for f in kfs:
            ld.energy = peak_w * fn(float(f))
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return lights[0], lights[1]


def build_hero_revolver_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe cylinder-gap flame jet, .357 muzzle crown, incandescent sparks, smoke & amber lights."""
    parent = local_roots.get("hero")
    spark_mat = _mat(mats, "spark_ember", "blast_fire_vol")
    gap = _build_gap_side_flash(col, mats, parent)
    muz = _build_muzzle_flash_and_smoke(col, mats, parent)
    gap_sparks = _build_spark_cluster("VFX_Gap_Sparks", spark_mat, col, parent, (C.CYL_GAP_X + 0.0005, 0.0, 0.0), 776, 868, 26, True, 35701)
    muz_sparks = _build_spark_cluster("VFX_Muzzle_Sparks", spark_mat, col, parent, (C.MUZZLE_X + 0.006, 0.0, 0.0), 838, 948, 38, False, 35702)
    gap_light, muzzle_light = _build_blast_lights(col)
    return {
        **gap, **muz, "gap_sparks": gap_sparks, "muzzle_sparks": muz_sparks,
        "gap_light": gap_light, "muzzle_light": muzzle_light,
        "all_objects": [
            gap["gap_flash_fan"], gap["gap_flash_core"], gap["gap_smoke_plume"],
            muz["muzzle_fireball"], muz["muzzle_crown"], muz["muzzle_smoke"], muz["bore_wake"],
            gap_sparks, muz_sparks, gap_light, muzzle_light,
        ],
    }
