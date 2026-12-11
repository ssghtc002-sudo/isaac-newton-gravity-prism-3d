"""hero_ak47_vfx.py — Explosive Beat 1-4 Volumetric Fire, Sparks, Piston Flare & Photoreal Mud (<= 310 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import ak47_contract as C
import hero_ak47_mud as MUD
import studio_animation as SA

_BORE_SAFE_R = 0.00465      # Strictly < 0.0052m crystal bore r_in
_GASTUBE_SAFE_R = 0.00725   # Strictly < 0.0080m glass gas tube r_in
_IGNITION_RGB = (1.0, 0.44, 0.04)


def _soft_cap(val: float, limit: float, margin: float = 0.0008) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _mat(mats: dict[str, Any], key: str, fallback: str = "gas_plasma_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False) -> Any:
    """Finalize BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 32, n_t: int = 28, flip_winding: bool = False,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local X."""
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
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (
                ((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole))
                if is_end else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j]))
            )
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _make_spark_streak(name: str, mat: Any, col: Any, length: float = 0.0085, rad: float = 0.00055) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * length, v.co.y * rad, v.co.z * rad))
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_bore_and_chamber_plumes(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Explosive chamber detonation (f=26..80), fiery bore jet/smoke, bullet heat halo & 16 bore sparks."""
    tf = C.TOTAL_FRAMES

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.08))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.16))
        base = SA.lerp(0.0038, _BORE_SAFE_R, SA.smoothstep(0.04, 0.60, u))
        rip = 0.10 * math.sin(3.0 * th + 10.0 * u) + 0.05 * math.cos(2.0 * th - 13.0 * u)
        return _soft_cap(base * c0 * c1 * (1.0 + min(c0, c1) * rip), _BORE_SAFE_R)

    plasma = _loft_closed_x("VFX_Bore_Plasma_Trail", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Wake", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True)

    for obj, f0, f1, max_len, rad_mul in ((plasma, 28, 265, 0.150, 0.96), (smoke, 31, 395, 0.215, 1.00)):
        kfs = sorted(set(range(f0, f1 + 1, 3)) | {f0, f0 + 3, 65, 235, min(f1, 260), f1})
        for f in kfs:
            tip_x = min(C.MUZZLE_X + 0.015, C.bullet_x(float(f)) - 0.009)
            len_x = max(0.012, min(tip_x - (C.CHAMBER_X - 0.010), max_len))
            rise = SA.smoothstep(f0, f0 + 12, f)
            fade = SA.smoothstep(f1 - 36, f1, f)
            syz = max(0.10, rad_mul * SA.lerp(0.55, 1.0, rise) * (1.0 - 0.78 * fade))
            _key(obj, f, loc=(tip_x, 0.0, 0.0), rot=(0.11 * (f - f0), 0.0, 0.0), scale=(len_x, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Explosive Beat 1 chamber/breech fiery blast crown erupting visibly through sapphire cutaway (f=26..80)
    chamber = _loft_closed_x(
        "VFX_Chamber_Ignition", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: 0.088 * u - 0.018,
        lambda u, th: _soft_cap(0.0165 * math.sin(math.pi * u) * (1.0 + 0.34 * math.sin(5.0 * th + 9.0 * u)), 0.0195),
        28, 28,
    )
    for f in sorted(set(range(26, 81, 2)) | {26, 28, 32, 38, 52, 80}):
        rx, _ = C.rifle_recoil_offset(float(f))
        env = SA.lerp(0.30, 1.38, SA.smoothstep(26, 29, f)) * (1.0 - 0.94 * SA.smoothstep(40, 80, f))
        s = max(0.06, env * (1.0 + 0.07 * math.sin(1.1 * (f - 26))))
        _key(chamber, f, loc=(C.CHAMBER_X + 0.010 + rx, -0.004, 0.011), rot=(0.24 * (f - 26), 0.0, 0.0), scale=(s * 1.28, s, s))
    SA.set_fcurve_interp(chamber, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(chamber, [(26, 80)], total_frames=tf)

    # Incandescent bullet-base slipstream halo racing tightly behind the 7.62mm copper projectile
    halo = _loft_closed_x(
        "VFX_Bullet_Heat_Halo", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: -0.024 * u,
        lambda u, th: _soft_cap(0.0044 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 7.0 * u)), _BORE_SAFE_R),
        18, 20, flip_winding=True,
    )
    for f in sorted(set(range(28, 380, 4)) | {28, 32, 235, 378}):
        bx = C.bullet_x(float(f))
        s = SA.lerp(0.65, 1.05, SA.smoothstep(28, 42, f)) * (1.0 - 0.55 * SA.smoothstep(310, 380, f))
        _key(halo, f, loc=(bx - 0.008, 0.0, 0.0), rot=(0.28 * (f - 28), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(halo, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(halo, [(28, 379)], total_frames=tf)

    out_objs: list[Any] = [plasma, smoke, chamber, halo]
    spark_mat = _mat(mats, "hot_spark", "gas_plasma_vol")
    for si in range(16):
        f0 = 28 + (si % 8) * 3
        f1 = min(232, f0 + (58 if si < 8 else 95) + (si % 4) * 10)
        sp = _make_spark_streak(f"VFX_Bore_Spark_{si:02d}", spark_mat, col, length=0.008 + 0.002 * (si % 3), rad=0.00060)
        ang0 = si * 1.15
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, f1}):
            u = (f - f0) / max(1.0, float(f1 - f0))
            if si < 8:
                # Visible ejection-port/cutaway fiery sparks bursting out at Beat 1 shot_fire
                loc = (C.CHAMBER_X + 0.015 + (0.045 * math.cos(ang0)) * u, -0.012 - (0.055 + 0.025 * (si % 3)) * u,
                       0.012 + (0.032 + 0.018 * (si % 4)) * u - 0.025 * u * u)
            else:
                bx = C.bullet_x(float(f))
                x = max(C.CHAMBER_X - 0.004, bx - 0.012 - (0.015 + 0.055 * (si % 5) / 4.0) * u)
                r = 0.0020 + 0.0022 * ((si * 3) % 5) / 4.0
                th = ang0 + 9.5 * u
                loc = (x, r * math.cos(th), r * math.sin(th))
            sc = max(0.15, 1.0 - 0.72 * u)
            _key(sp, f, loc=loc, rot=(0.0, 0.0, 0.0), scale=(sc, sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(sp, [(f0, f1)], total_frames=tf)
        out_objs.append(sp)
    return out_objs


def _build_gas_port_and_tube_plumes(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Incandescent gas port jet, piston impingement flare, 18 gas-tube sparks & multi-lobe muzzle flash."""
    tf = C.TOTAL_FRAMES
    p0, p1 = Vector((C.GAS_PORT_X - 0.004, 0.0, 0.002)), Vector((C.GAS_PORT_X + 0.003, 0.0, C.GAS_TUBE_Z))
    port_len = (p1 - p0).length
    port_rot = Vector((1.0, 0.0, 0.0)).rotation_difference((p1 - p0).normalized()).to_euler("XYZ")

    jet = _loft_closed_x(
        "VFX_Gas_Port_Jet", _mat(mats, "gas_plasma_vol"), col,
        lambda u: port_len * u,
        lambda u, th: _soft_cap(
            0.0030 * math.sin(0.5 * math.pi * min(1.0, u / 0.12)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
            * (0.88 + 0.36 * u) * (1.0 + 0.16 * math.sin(3.0 * th + 9.0 * u)),
            0.0031,
        ),
        24, 22,
    )
    jet.location = tuple(p0)
    for f in sorted(set(range(234, 448, 3)) | {234, 235, 248, 290, 340, 445}):
        fill, fade = C.gas_tube_fill(float(f)), 1.0 - SA.smoothstep(375, 448, f)
        sx = max(0.08, SA.lerp(0.18, 1.08, SA.smoothstep(234, 252, f)))
        syz = max(0.08, (0.42 + 0.72 * fill) * fade * (1.0 + 0.06 * math.sin(0.65 * f)))
        _key(jet, f, rot=(port_rot.x, port_rot.y, port_rot.z), scale=(sx, syz, syz))
    SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(jet, [(234, 448)], total_frames=tf)

    def _tube_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.09))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12))
        w = 0.12 * math.sin(3.0 * th + 9.0 * u) + 0.06 * math.cos(4.0 * th - 12.0 * u)
        return _soft_cap(_GASTUBE_SAFE_R * c0 * c1 * (0.80 + 0.26 * math.sin(math.pi * u)) * (1.0 + min(c0, c1) * w), _GASTUBE_SAFE_R)

    gt_plasma = _loft_closed_x("VFX_GasTube_Plasma", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True)
    gt_smoke = _loft_closed_x("VFX_GasTube_Smoke", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True)
    for obj, f0, f1, rad_mul, spin in ((gt_plasma, 237, 468, 0.92, 0.095), (gt_smoke, 246, 720, 1.00, -0.05)):
        obj.location = (C.GAS_PORT_X + 0.001, 0.0, C.GAS_TUBE_Z)
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 268, 290, 340, 440, min(f1, 480), f1}):
            head_x = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f))
            gap_len = max(0.012, min(0.150, (C.GAS_PORT_X + 0.002) - (head_x + 0.001)))
            fill, fade = C.gas_tube_fill(float(f)), 1.0 - 0.82 * SA.smoothstep(f1 - 75, f1, f)
            syz = max(0.10, rad_mul * (0.34 + 0.72 * fill) * fade * (1.0 + 0.04 * math.sin(0.38 * f)))
            _key(obj, f, rot=(spin * (f - f0), 0.0, 0.0), scale=(gap_len, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Blazing piston-head impingement shock flare riding right on the chrome piston face (f=240..345)
    p_flare = _loft_closed_x(
        "VFX_Piston_Impact_Flare", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: 0.016 * u - 0.004,
        lambda u, th: _soft_cap(0.0074 * math.sin(math.pi * u) * (1.0 + 0.24 * math.sin(6.0 * th + 6.0 * u)), _GASTUBE_SAFE_R),
        20, 24,
    )
    for f in sorted(set(range(240, 346, 3)) | {240, 250, 290, 305, 345}):
        hx = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f)) + 0.002
        env = SA.smoothstep(240, 256, f) * (1.0 - 0.90 * SA.smoothstep(298, 345, f))
        s = max(0.08, 1.15 * env * (1.0 + 0.08 * math.sin(0.9 * f)))
        _key(p_flare, f, loc=(hx, 0.0, C.GAS_TUBE_Z), rot=(0.25 * (f - 240), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(p_flare, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(p_flare, [(240, 345)], total_frames=tf)

    # Dramatic multi-petal organic AgX molten amber-gold muzzle flash (f=375..445)
    muzzle = _loft_closed_x(
        "VFX_Muzzle_Flash", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: 0.145 * u,
        lambda u, th: (0.007 + 0.036 * math.sin(math.pi * u)) * (1.0 + 0.42 * math.sin(5.0 * th + 6.0 * u)),
        28, 28,
    )
    muzzle.location = (C.MUZZLE_X + 0.003, 0.0, 0.0)
    for f in sorted(set(range(375, 446, 2)) | {375, 381, 396, 445}):
        env = SA.lerp(0.24, 1.38, SA.smoothstep(375, 382, f)) * (1.0 - 0.95 * SA.smoothstep(392, 445, f))
        s = max(0.05, env)
        _key(muzzle, f, rot=(0.28 * (f - 375), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(muzzle, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(muzzle, [(375, 445)], total_frames=tf)

    out_objs: list[Any] = [jet, gt_plasma, gt_smoke, p_flare, muzzle]
    spark_mat = _mat(mats, "hot_spark", "gas_plasma_vol")
    # 18 high-velocity micro-sparks blasting up gas port & ricocheting rearward off chrome piston head
    for si in range(18):
        f0 = 236 + (si % 9) * 5
        f1 = min(375, f0 + 78 + (si % 4) * 10)
        sp = _make_spark_streak(f"VFX_GasPort_Spark_{si:02d}", spark_mat, col, length=0.0065, rad=0.00050)
        ang = si * 1.35
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            u = (f - f0) / max(1.0, float(f1 - f0))
            if u < 0.26:
                v = u / 0.26
                loc = (C.GAS_PORT_X - 0.003 + 0.006 * v, 0.0022 * math.cos(ang), SA.lerp(0.004, C.GAS_TUBE_Z, v))
            else:
                v = (u - 0.26) / 0.74
                r = 0.0032 + 0.0034 * ((si * 5) % 5) / 4.0
                loc = (C.GAS_PORT_X - (0.045 + 0.075 * (si % 5) / 4.0) * v, r * math.cos(ang + 6.0 * v), C.GAS_TUBE_Z + r * math.sin(ang + 6.0 * v))
            sc = max(0.12, 1.0 - 0.80 * u)
            _key(sp, f, loc=loc, scale=(sc, sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(sp, [(f0, f1)], total_frames=tf)
        out_objs.append(sp)

    # Razor-sharp Beat 4 bolt-clack breech glint spark (f=874..888)
    clack = _make_spark_streak("VFX_BoltClack_Glint", spark_mat, col, length=0.005, rad=0.0022)
    clack.location = (C.CHAMBER_X - 0.012, -0.015, 0.004)
    for f, sc in ((874, 0.1), (876, 1.35), (881, 0.55), (888, 0.05)):
        _key(clack, f, scale=(sc, sc, sc))
    SA.set_fcurve_interp(clack, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(clack, [(874, 888)], total_frames=tf)
    out_objs.append(clack)
    return out_objs


def _build_ignition_lights(col: Any) -> list[Any]:
    """High-energy warm amber-gold POINT lights for Beat 1 chamber, Beat 2 gas-port & muzzle flash."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Chamber_Ignition_Light", (C.CHAMBER_X + 0.014, -0.012, 0.016), 0.010,
         ((1, 0.0), (26, 0.0), (28, 88.0), (42, 76.0), (58, 26.0), (80, 0.0), (tf, 0.0))),
        ("VFX_GasPort_Ignition_Light", (C.GAS_PORT_X - 0.004, -0.014, 0.022), 0.015,
         ((1, 0.0), (233, 0.0), (242, 115.0), (295, 105.0), (325, 34.0), (360, 0.0), (tf, 0.0))),
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.028, -0.015, 0.005), 0.020,
         ((1, 0.0), (374, 0.0), (380, 110.0), (396, 65.0), (428, 0.0), (tf, 0.0))),
    )
    lights: list[Any] = []
    for name, loc, soft_r, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = _IGNITION_RGB, soft_r
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        col.objects.link(lo)
        for f, pwr in keys:
            ld.energy = pwr
            ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
        lights.append(lo)
    return lights


def build_hero_ak47_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble photoreal craggy mud burst, explosive bore/gas/muzzle fire, sparks & dynamic lights."""
    parent = local_roots.get("hero")
    mud_chunks, mud_crusts = MUD.build_photoreal_mud_system(col, mats, parent)
    bore_objs = _build_bore_and_chamber_plumes(col, mats)
    gas_objs = _build_gas_port_and_tube_plumes(col, mats)
    lights = _build_ignition_lights(col)
    return {
        "mud_chunks": mud_chunks, "mud_smears": mud_crusts,
        "bore_vfx": bore_objs, "gas_vfx": gas_objs, "ignition_lights": lights,
        "all_objects": [*mud_chunks, *mud_crusts, *bore_objs, *gas_objs, *lights],
    }
