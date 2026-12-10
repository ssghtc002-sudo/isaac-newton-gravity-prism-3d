"""hero_revolver_vfx.py — Cylinder-Gap Side-Flash Plume, .357 Muzzle Crown Fireball, Smoke Wake & Blast Lights (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import revolver_contract as C
import studio_animation as SA

_AMBER_LIGHT_RGB = (1.0, 0.40, 0.045)  # AgX-calibrated molten amber-gold flash (zero milky pink/white)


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
    """Signature 0.15 mm cylinder-gap radial plasma fan, core ring & expanding gunsmoke plume at X=+0.0111m."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")
    smoke_mat = _mat(mats, "blast_smoke_vol", "blast_fire_vol")

    def _gap_fan_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        r_yz = math.hypot(ny, nz)
        # Supersonic multi-jet radial flare blasting sideways (-Y/+Y biased) out of the 0.15mm gap
        jets = 1.0 + 0.32 * math.cos(2.0 * th) + 0.22 * math.sin(5.0 * th + 0.4) + 0.14 * math.cos(8.0 * th - 0.7)
        turb = 1.0 + 0.12 * math.sin(6.5 * nx + 4.2 * th) + 0.08 * math.cos(9.0 * r_yz - 5.0 * th)
        rx = 0.0085 * (0.42 + 0.78 * (1.0 - 0.35 * r_yz)) * turb
        ry = 0.056 * jets * turb
        rz = 0.044 * jets * turb
        return (nx * rx, ny * ry, nz * rz)

    def _gap_core_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        rip = 1.0 + 0.20 * math.sin(6.0 * th + 0.8) + 0.12 * math.cos(9.0 * th - 3.0 * nx)
        return (nx * 0.0052 * rip, ny * 0.029 * rip, nz * 0.025 * rip)

    def _gap_smoke_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        billow = 1.0 + 0.26 * math.sin(4.0 * th + 1.1) + 0.16 * math.cos(7.0 * th + 4.0 * nx) + 0.09 * math.sin(10.0 * ny - 6.0 * nz)
        return (nx * 0.017 * billow, ny * 0.072 * billow, nz * 0.060 * billow)

    fan = _make_displaced_icosphere("VFX_Gap_SideFlash_Fan", fire_mat, col, subdiv=4, disp_fn=_gap_fan_disp, parent=parent)
    core = _make_displaced_icosphere("VFX_Gap_SideFlash_Core", fire_mat, col, subdiv=3, disp_fn=_gap_core_disp, parent=parent)
    smoke = _make_displaced_icosphere("VFX_Gap_Smoke_Plume", smoke_mat, col, subdiv=4, disp_fn=_gap_smoke_disp, parent=parent)

    for obj, f0, f1, x_shift, s_mul, spin in (
        (fan, 772, 872, 0.0005, 1.00, 0.095),
        (core, 772, 858, 0.0002, 1.00, -0.14),
    ):
        obj.location = (C.CYL_GAP_X + x_shift, C.BORE_Y, C.BORE_Z)
        kfs = sorted(set(range(f0, f1 + 1, 2)) | {f0, 778, 782, 788, 794, 815, f1})
        for f in kfs:
            inten = C.gap_flash_intensity(float(f))
            # Rapid supersonic radial bloom on f=772..794, then crisp ember decay
            s = max(0.04, s_mul * (0.14 + 1.02 * (inten ** 0.72)))
            sx = max(0.05, s * (0.85 + 0.25 * inten))
            _key(obj, f, rot=(spin * (f - f0), 0.0, 0.0), scale=(sx, s, s))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Expanding radial gap gunsmoke ring lingering after flash (f=778..960)
    sf0, sf1 = 778, tf
    for f in sorted(set(range(sf0, sf1 + 1, 4)) | {sf0, 784, 794, 820, 860, 915, sf1}):
        u = SA.smoothstep(sf0, 845, f)
        drift_z = 0.018 * SA.smoothstep(795, sf1, f)
        drift_x = 0.006 * SA.smoothstep(790, sf1, f)
        fade = 1.0 - 0.45 * SA.smoothstep(890, sf1, f)
        sr = max(0.10, (0.28 + 1.05 * u) * fade)
        sx = max(0.10, (0.35 + 0.85 * u) * fade)
        _key(smoke, f, loc=(C.CYL_GAP_X + drift_x, 0.0, drift_z), rot=(0.032 * (f - sf0), 0.0, 0.0), scale=(sx, sr, sr))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(sf0, sf1)], total_frames=tf)
    return {"gap_flash_fan": fan, "gap_flash_core": core, "gap_smoke_plume": smoke}


def _build_muzzle_flash_and_smoke(col: Any, mats: dict[str, Any], parent: Any) -> dict[str, Any]:
    """Watertight subdiv=4 .357 muzzle forward fireball, 6-petal radial crown, smoke wake & bore jet."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")
    smoke_mat = _mat(mats, "blast_smoke_vol", "blast_fire_vol")

    def _fireball_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        # Elongated turbulent forward fireball surging out of the .357 muzzle crown
        u_fwd = 0.5 * (nx + 1.0)  # 0 at muzzle rear, 1 at forward tip
        taper = 0.52 + 0.68 * math.sin(math.pi * max(0.0, min(1.0, u_fwd)))
        tongues = (
            1.0 + 0.24 * math.sin(5.0 * th + 3.2 * nx)
            + 0.16 * math.cos(7.0 * th - 4.8 * nx)
            + 0.10 * math.sin(11.0 * nz + 6.5 * ny)
        )
        return (nx * 0.064 * (1.0 + 0.12 * math.sin(4.0 * th)), ny * 0.036 * taper * tongues, nz * 0.036 * taper * tongues)

    def _crown_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        # 6-lobe radial muzzle crown petals flaring perpendicular to barrel axis
        petals = 0.58 + 0.54 * (max(0.0, 0.5 + 0.5 * math.cos(6.0 * th + 0.35)) ** 1.6)
        turb = 1.0 + 0.14 * math.sin(9.0 * th + 5.0 * nx) + 0.08 * math.cos(12.0 * nz)
        return (nx * 0.016 * turb, ny * 0.054 * petals * turb, nz * 0.054 * petals * turb)

    def _muzzle_smoke_disp(nx: float, ny: float, nz: float) -> tuple[float, float, float]:
        th = math.atan2(nz, ny)
        billow = 1.0 + 0.28 * math.sin(4.0 * th + 3.4 * nx) + 0.18 * math.cos(6.0 * th - 5.2 * ny) + 0.10 * math.sin(9.0 * nz + 4.0 * nx)
        return (nx * 0.078 * billow, ny * 0.048 * billow, nz * 0.048 * billow)

    fireball = _make_displaced_icosphere("VFX_Muzzle_Fireball", fire_mat, col, subdiv=4, disp_fn=_fireball_disp, parent=parent)
    crown = _make_displaced_icosphere("VFX_Muzzle_Crown_Petals", fire_mat, col, subdiv=4, disp_fn=_crown_disp, parent=parent)
    m_smoke = _make_displaced_icosphere("VFX_Muzzle_Smoke_Wake", smoke_mat, col, subdiv=4, disp_fn=_muzzle_smoke_disp, parent=parent)

    mf0, mf1 = 834, 948
    mkfs = sorted(set(range(mf0, mf1 + 1, 2)) | {mf0, 840, 842, 850, 856, 858, 880, 910, mf1})
    for f in mkfs:
        inten = C.muzzle_flash_intensity(float(f))
        s = max(0.04, 0.14 + 1.06 * (inten ** 0.70))
        reach = 0.056 * s
        _key(fireball, f, loc=(C.MUZZLE_X + 0.004 + reach, 0.0, 0.0), rot=(0.14 * (f - mf0), 0.0, 0.0), scale=(s * 1.10, s, s))
        sc = max(0.04, 0.12 + 1.02 * (inten ** 0.65))
        _key(crown, f, loc=(C.MUZZLE_X + 0.012, 0.0, 0.0), rot=(-0.11 * (f - mf0), 0.0, 0.0), scale=(sc, sc, sc))
    for obj in (fireball, crown):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(mf0, mf1)], total_frames=tf)

    # Billowing .357 muzzle smoke wake trailing forward along +X behind bullet (f=840..960)
    sm0, sm1 = 840, tf
    for f in sorted(set(range(sm0, sm1 + 1, 3)) | {sm0, 844, 856, 875, 910, sm1}):
        u = SA.smoothstep(sm0, 920, f)
        fade = 1.0 - 0.35 * SA.smoothstep(915, sm1, f)
        sx = max(0.12, (0.30 + 1.15 * u) * fade)
        syz = max(0.12, (0.26 + 1.10 * u) * fade)
        _key(
            m_smoke, f,
            loc=(C.MUZZLE_X + 0.036 + 0.072 * u, 0.0, 0.014 * SA.smoothstep(855, sm1, f)),
            rot=(0.04 * (f - sm0), 0.0, 0.0), scale=(sx, syz, syz),
        )
    SA.set_fcurve_interp(m_smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(m_smoke, [(sm0, sm1)], total_frames=tf)

    # Incandescent bore wake trailing behind bullet inside forcing cone & muzzle exit (f=780..885)
    bore_wake = _loft_closed_x(
        "VFX_Bore_Jet_Wake", fire_mat, col,
        lambda u: -u,
        lambda u, th: 0.0041 * math.sin(math.pi * max(0.0, min(1.0, u))) * (1.0 + 0.14 * math.sin(4.0 * th + 8.0 * u)),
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


def _build_blast_lights(col: Any) -> tuple[Any, Any]:
    """9W amber cylinder-gap POINT light + 14W amber muzzle POINT light keyed strictly to contract intensities."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Gap_Flash_Light", (C.CYL_GAP_X + 0.004, -0.028, 0.006), 0.014, 9.0, C.gap_flash_intensity, 770, 876),
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.032, -0.030, 0.008), 0.020, 14.0, C.muzzle_flash_intensity, 832, 952),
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
    """Build & keyframe cylinder-gap side-flash plume, .357 muzzle crown fireball, smoke wakes & 55W/65W amber lights."""
    parent = local_roots.get("hero")
    gap = _build_gap_side_flash(col, mats, parent)
    muz = _build_muzzle_flash_and_smoke(col, mats, parent)
    gap_light, muzzle_light = _build_blast_lights(col)
    return {
        **gap, **muz, "gap_light": gap_light, "muzzle_light": muzzle_light,
        "all_objects": [
            gap["gap_flash_fan"], gap["gap_flash_core"], gap["gap_smoke_plume"],
            muz["muzzle_fireball"], muz["muzzle_crown"], muz["muzzle_smoke"], muz["bore_wake"],
            gap_light, muzzle_light,
        ],
    }
