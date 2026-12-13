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
_IGNITION_RGB = (1.0, 0.54, 0.022)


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
    n_u: int = 32, n_t: int = 28, flip_winding: bool = False, y_scale: float = 1.0,
) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local X (optional `y_scale` for +Y cutaway fit)."""
    bm = bmesh.new()
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
        rings.append([
            bm.verts.new((
                x, y_scale * max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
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


def _make_spark_streak(name: str, mat: Any, col: Any, length: float = 0.0042, rad: float = 0.00028) -> Any:
    """Razor-thin tapered 6-sided micro-spark needle (exact total length, radius <= 0.4mm, NEVER a fat pill)."""
    bm = bmesh.new()
    hl, n = 0.5 * length, 6
    p0, p1 = bm.verts.new((-hl, 0.0, 0.0)), bm.verts.new((hl, 0.0, 0.0))
    r_a = [bm.verts.new((-0.28 * hl, rad * 0.85 * math.cos(2.0 * math.pi * k / n), rad * 0.85 * math.sin(2.0 * math.pi * k / n))) for k in range(n)]
    r_b = [bm.verts.new(( 0.28 * hl, rad * math.cos(2.0 * math.pi * k / n), rad * math.sin(2.0 * math.pi * k / n))) for k in range(n)]
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((p0, r_a[kn], r_a[k]))
        bm.faces.new((r_a[k], r_a[kn], r_b[kn], r_b[k]))
        bm.faces.new((r_b[k], r_b[kn], p1))
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_bore_and_chamber_plumes(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Explosive chamber detonation (f=26..80), recessed +Y bore jet/smoke, bullet heat halo & 10 bore sparks."""
    tf = C.TOTAL_FRAMES

    def _bore_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.08))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.16))
        base = SA.lerp(0.0036, 0.0041, SA.smoothstep(0.04, 0.60, u))
        rip = 0.08 * math.sin(3.0 * th + 10.0 * u) + 0.04 * math.cos(2.0 * th - 13.0 * u)
        return _soft_cap(base * c0 * c1 * (1.0 + min(c0, c1) * rip), 0.0041)

    # Strictly recessed inside +Y cutaway bore (Y in [+0.0006, +0.0043], ZERO overlap in front of Y=0 steel!)
    plasma = _loft_closed_x("VFX_Bore_Plasma_Trail", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True, y_scale=0.45)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Wake", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _bore_r, 32, 24, flip_winding=True, y_scale=0.45)

    for obj, f0, f1, max_len, rad_mul in ((plasma, 28, 265, 0.150, 0.96), (smoke, 31, 395, 0.215, 0.98)):
        kfs = sorted(set(range(f0, f1 + 1, 3)) | {f0, f0 + 3, 65, 235, 248, min(f1, 260), f1})
        for f in kfs:
            tip_x = min(C.MUZZLE_X + 0.015, C.bullet_x(float(f)) - 0.009)
            len_x = max(0.012, min(tip_x - (C.CHAMBER_X - 0.010), max_len))
            rise = SA.smoothstep(f0, f0 + 12, f)
            fade = SA.smoothstep(f1 - 36, f1, f)
            syz = max(0.10, rad_mul * SA.lerp(0.55, 1.0, rise) * (1.0 - 0.78 * fade))
            _key(obj, f, loc=(tip_x, 0.00245, 0.0), rot=(0.0, 0.0, 0.0), scale=(len_x, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Compact Beat 1 chamber propellant blast strictly behind bullet base (f=26..76 — keeps 3D copper bullet crisp!)
    chamber = _loft_closed_x(
        "VFX_Chamber_Ignition", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: -0.028 * u,
        lambda u, th: _soft_cap(0.0056 * math.sin(math.pi * u) * (1.0 + 0.24 * math.sin(5.0 * th + 8.0 * u)), 0.0062),
        24, 24, flip_winding=True,
    )
    ch_core = _loft_closed_x(
        "VFX_Chamber_Core", _mat(mats, "gas_port_core", "gas_plasma_vol"), col,
        lambda u: -0.018 * u,
        lambda u, th: _soft_cap(0.0032 * math.sin(math.pi * u) * (1.0 + 0.16 * math.sin(4.0 * th + 6.0 * u)), 0.0038),
        18, 20, flip_winding=True,
    )
    for f in sorted(set(range(26, 77, 2)) | {26, 28, 32, 38, 52, 76}):
        bx = C.bullet_x(float(f))
        env = SA.lerp(0.28, 1.05, SA.smoothstep(26, 30, f)) * (1.0 - 0.94 * SA.smoothstep(42, 76, f))
        s = max(0.05, env * (1.0 + 0.06 * math.sin(1.1 * (f - 26))))
        tail_x = bx - 0.0115
        _key(chamber, f, loc=(tail_x, 0.0, 0.0), rot=(0.24 * (f - 26), 0.0, 0.0), scale=(s, s, s))
        _key(ch_core, f, loc=(tail_x - 0.001, 0.0, 0.0), rot=(0.30 * (f - 26), 0.0, 0.0), scale=(s, s, s))
    for obj in (chamber, ch_core):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(26, 76)], total_frames=tf)

    # Incandescent bullet-base slipstream halo recessed inside +Y cutaway bore (Y >= +0.0006m)
    halo = _loft_closed_x(
        "VFX_Bullet_Heat_Halo", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col,
        lambda u: -0.022 * u,
        lambda u, th: _soft_cap(0.0039 * math.sin(math.pi * u) * (1.0 + 0.14 * math.sin(4.0 * th + 7.0 * u)), 0.0040),
        18, 20, flip_winding=True, y_scale=0.46,
    )
    for f in sorted(set(range(28, 380, 4)) | {28, 32, 235, 248, 378}):
        bx = C.bullet_x(float(f))
        s = SA.lerp(0.55, 0.95, SA.smoothstep(28, 46, f)) * (1.0 - 0.55 * SA.smoothstep(310, 380, f))
        _key(halo, f, loc=(bx - 0.011, 0.00245, 0.0), rot=(0.0, 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(halo, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(halo, [(28, 379)], total_frames=tf)

    out_objs: list[Any] = [plasma, smoke, chamber, ch_core, halo]
    spark_mat = _mat(mats, "hot_spark", "gas_plasma_vol")
    # 10 razor-thin molten amber micro-sparks strictly clamped INSIDE rifled bore behind copper bullet
    for si in range(10):
        f0 = 28 + (si % 5) * 6
        f1 = min(230, f0 + 72 + (si % 4) * 14)
        sp = _make_spark_streak(f"VFX_Bore_Spark_{si:02d}", spark_mat, col, length=0.0032 + 0.0009 * (si % 3), rad=0.00026)
        ang0 = si * 1.25
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, f1}):
            u = (f - f0) / max(1.0, float(f1 - f0))
            bx = C.bullet_x(float(f))
            x_hi = min(bx - 0.014, C.GAS_PORT_X - 0.008)
            x = max(C.CHAMBER_X + 0.003, x_hi - (0.006 + 0.036 * (si % 5) / 4.0) * u)
            r = 0.0010 + 0.0022 * ((si * 3) % 5) / 4.0
            th = ang0 + 9.0 * u
            sc = max(0.18, 1.0 - 0.72 * u)
            _key(sp, f, loc=(x, r * math.cos(th), r * math.sin(th)), rot=(0.0, 0.0, 0.0), scale=(sc, sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(sp, [(f0, f1)], total_frames=tf)
        out_objs.append(sp)
    return out_objs


def _build_gas_port_and_tube_plumes(col: Any, mats: dict[str, Any]) -> list[Any]:
    """Recessed dark-channel molten amber 45deg gas-port jet, +Y-clamped gas-tube plumes, piston flare & muzzle flash."""
    tf = C.TOTAL_FRAMES
    p0, p1 = Vector((0.2255, 0.0029, 0.0029)), Vector((0.2485, 0.0029, 0.0259))
    port_len = (p1 - p0).length
    port_rot = Vector((1.0, 0.0, 0.0)).rotation_difference((p1 - p0).normalized()).to_euler("XYZ")

    # Crisp molten amber-orange 45deg port jet strictly recessed inside 5.6mm dark-steel slot (Y in [+0.0010,+0.0048])
    jet = _loft_closed_x(
        "VFX_Gas_Port_Jet", _mat(mats, "gas_port_jet_vol", "gas_plasma_vol"), col, lambda u: port_len * u,
        lambda u, th: _soft_cap(0.00175 * math.sin(0.5 * math.pi * min(1.0, u / 0.10)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.10)) * (0.94 + 0.14 * u) * (1.0 + 0.10 * math.sin(3.0 * th + 9.0 * u)), 0.00180),
        24, 22,
    )
    jet.location = tuple(p0)
    for f in sorted(set(range(234, 449, 3)) | {234, 235, 244, 248, 260, 290, 340, 448}):
        fill, fade = C.gas_tube_fill(float(f)), 1.0 - SA.smoothstep(383, 448, f)
        ramp_in = SA.smoothstep(234, 244, f)
        sx = max(0.08, SA.lerp(0.24, 1.00, SA.smoothstep(234, 245, f)))
        syz = max(0.08, (0.86 + 0.14 * fill) * ramp_in * fade * (1.0 + 0.03 * math.sin(0.65 * f)))
        _key(jet, f, rot=(port_rot.x, port_rot.y, port_rot.z), scale=(sx, syz, syz))
    SA.set_fcurve_interp(jet, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(jet, [(234, 448)], total_frames=tf)

    def _tube_r(u: float, th: float) -> float:
        c0, c1 = math.sin(0.5 * math.pi * min(1.0, u / 0.09)), math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.12))
        w = 0.12 * math.sin(3.0 * th + 9.0 * u) + 0.06 * math.cos(4.0 * th - 12.0 * u)
        return _soft_cap(0.0064 * c0 * c1 * (0.80 + 0.22 * math.sin(math.pi * u)) * (1.0 + min(c0, c1) * w), 0.0064)

    # Strictly recessed inside +Y cutaway gas tube (Y in [+0.0006,+0.0068], ZERO protrusion in front of Y=0!)
    gt_plasma = _loft_closed_x("VFX_GasTube_Plasma", _mat(mats, "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True, y_scale=0.45)
    gt_smoke = _loft_closed_x("VFX_GasTube_Smoke", _mat(mats, "gas_smoke_vol", "gas_plasma_vol"), col, lambda u: -u, _tube_r, 34, 26, flip_winding=True, y_scale=0.45)
    for obj, f0, f1, rad_mul in ((gt_plasma, 237, 468, 0.92), (gt_smoke, 246, 720, 0.96)):
        obj.location = (0.251, 0.0036, C.GAS_TUBE_Z)
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 248, 260, 268, 290, 325, 340, 440, min(f1, 480), f1}):
            head_x = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f))
            gap_len = max(0.016, min(0.160, 0.251 - (head_x + 0.001)))
            fill, fade = C.gas_tube_fill(float(f)), 1.0 - 0.82 * SA.smoothstep(f1 - 75, f1, f)
            syz = max(0.10, rad_mul * (0.42 + 0.60 * fill) * fade * (1.0 + 0.04 * math.sin(0.38 * f)))
            _key(obj, f, rot=(0.0, 0.0, 0.0), scale=(gap_len, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # Swirling piston-head impingement flare strictly recessed inside +Y upper gas chamber (Y >= +0.0006m)
    p_flare = _loft_closed_x(
        "VFX_Piston_Impact_Flare", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col, lambda u: 0.016 * u - 0.002,
        lambda u, th: _soft_cap(0.0056 * math.sin(math.pi * u) * (1.0 + 0.20 * math.sin(6.0 * th + 6.0 * u)), 0.0058),
        20, 24, y_scale=0.41,
    )
    for f in sorted(set(range(240, 346, 3)) | {240, 248, 250, 260, 290, 305, 345}):
        hx = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f)) + 0.002
        env = SA.smoothstep(240, 254, f) * (1.0 - 0.90 * SA.smoothstep(298, 345, f))
        s = max(0.08, 1.12 * env * (1.0 + 0.06 * math.sin(0.9 * f)))
        _key(p_flare, f, loc=(hx, 0.0036, C.GAS_TUBE_Z), rot=(0.0, 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(p_flare, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(p_flare, [(240, 345)], total_frames=tf)

    # Dramatic multi-petal organic AgX molten amber-gold muzzle flash (f=375..445)
    muzzle = _loft_closed_x(
        "VFX_Muzzle_Flash", _mat(mats, "muzzle_flash_vol", "gas_plasma_vol"), col, lambda u: 0.145 * u,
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
    # 10 razor-thin molten amber micro-embers strictly inside cutaway gas tube AFTER f=248 (ZERO 45deg port slivers!)
    for si in range(10):
        f0 = 256 + (si % 5) * 9
        f1 = min(370, f0 + 66 + (si % 4) * 10)
        sp = _make_spark_streak(f"VFX_GasPort_Spark_{si:02d}", spark_mat, col, length=0.0032, rad=0.00024)
        ang = si * 1.42
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            u = (f - f0) / max(1.0, float(f1 - f0))
            head_x = C.PISTON_HEAD_X0 + C.piston_offset_x(float(f))
            x = max(head_x + 0.004, min(0.244, 0.244 - (0.036 + 0.068 * (si % 5) / 4.0) * u))
            r = 0.0018 + 0.0026 * ((si * 5) % 5) / 4.0
            loc = (x, max(0.0008, 0.0036 + 0.45 * r * math.cos(ang + 6.5 * u)), C.GAS_TUBE_Z + r * math.sin(ang + 6.5 * u))
            sc = max(0.16, 1.0 - 0.78 * u)
            _key(sp, f, loc=loc, scale=(sc, sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "scale"))
        SA.keyframe_visibility(sp, [(f0, f1)], total_frames=tf)
        out_objs.append(sp)

    # Razor-sharp Beat 4 bolt-clack breech glint spark (f=874..888)
    clack = _make_spark_streak("VFX_BoltClack_Glint", spark_mat, col, length=0.0042, rad=0.0009)
    clack.location = (C.CHAMBER_X - 0.012, -0.015, 0.004)
    for f, sc in ((874, 0.1), (876, 1.35), (881, 0.55), (888, 0.05)):
        _key(clack, f, scale=(sc, sc, sc))
    SA.set_fcurve_interp(clack, interp="LINEAR", data_paths=("scale",))
    SA.keyframe_visibility(clack, [(874, 888)], total_frames=tf)
    out_objs.append(clack)
    return out_objs


def _build_ignition_lights(col: Any) -> list[Any]:
    """Calibrated warm amber-gold POINT lights; gas-port light strictly behind Y=0 cutaway plane (N.L <= 0 on front face)."""
    tf = C.TOTAL_FRAMES
    specs = (
        ("VFX_Chamber_Ignition_Light", (C.CHAMBER_X - 0.004, -0.016, 0.010), 0.014, _IGNITION_RGB,
         ((1, 0.0), (26, 0.0), (28, 19.0), (42, 16.0), (58, 7.5), (78, 0.0), (tf, 0.0))),
        ("VFX_GasPort_Ignition_Light", (0.242, 0.0040, 0.0315), 0.0018, (1.0, 0.32, 0.008),
         ((1, 0.0), (233, 0.0), (242, 0.045), (295, 0.040), (325, 0.025), (360, 0.0), (tf, 0.0))),
        ("VFX_Muzzle_Flash_Light", (C.MUZZLE_X + 0.028, -0.015, 0.005), 0.020, _IGNITION_RGB,
         ((1, 0.0), (374, 0.0), (380, 62.0), (396, 36.0), (428, 0.0), (tf, 0.0))),
    )
    lights: list[Any] = []
    for name, loc, soft_r, rgb, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.color, ld.shadow_soft_size = rgb, soft_r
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
