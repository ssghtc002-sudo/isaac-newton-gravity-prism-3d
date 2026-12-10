"""hero_vfx.py — V8 Volumetric Chamber Ignition, Bullet Gas Plume, 7 Baffle Vortexes & Exit Wisp (<= 290 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable, Iterable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]

import silencer_contract as C
import studio_animation as sa

_WAKE_NOMINAL_LEN = 0.135
_SLEEVE_SAFE_R = 0.01595  # Strictly < 0.0162m even with breathing pulse (< 0.0168m glass sleeve r_in)


def _soft_cap(val: float, limit: float, margin: float = 0.0012) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _finish_mesh(
    name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = True, recalc_normals: bool = False,
) -> Any:
    """Finalize BMesh appending material(s) BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    if recalc_normals:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mat if isinstance(mat, (list, tuple)) else (mat,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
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


def _finalize_anim(
    obj: Any, windows: list[tuple[int, int]], data_paths: tuple[str, ...], cuts: Iterable[int] | None = None,
) -> None:
    sa.set_fcurve_interp(obj, interp="LINEAR", data_paths=data_paths)
    if cuts:
        sa.set_fcurve_interp(obj, interp="CONSTANT", frames=cuts, data_paths=data_paths)
    sa.keyframe_visibility(obj, windows, total_frames=C.TOTAL_FRAMES)


def _loft_revolved_obj(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int, n_t: int, flip_winding: bool = False, cap_start: bool = False, cap_end: bool = False,
    yz_off_fn: Callable[[float], tuple[float, float]] | None = None, cast_shadow: bool = False,
) -> Any:
    """Loft a revolved shell along X (`cap_start & cap_end` -> watertight manifold volume envelope)."""
    bm = bmesh.new()
    i0, i1 = (1 if cap_start else 0), (n_u if cap_end else n_u + 1)
    rings: list[list[Any]] = []
    for i in range(i0, i1):
        u = i / float(n_u)
        x, (oy, oz) = x_fn(u), (yz_off_fn(u) if yz_off_fn else (0.0, 0.0))
        rings.append([
            bm.verts.new((
                x, oy + max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                oz + max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
            )) for j in range(n_t)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for cap_on, u_cap, ring, is_end in ((cap_start, 0.0, rings[0], False), (cap_end, 1.0, rings[-1], True)):
        if not cap_on:
            continue
        oy, oz = yz_off_fn(u_cap) if yz_off_fn else (0.0, 0.0)
        pole = bm.verts.new((x_fn(u_cap), oy, oz))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = ((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole)) if is_end else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j]))
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow, recalc_normals=(cap_start and cap_end))


def _add_torus(
    bm: Any, maj_r: float, min_ryz: float, min_rx: float, n_u: int = 40, n_v: int = 20,
    seed: float = 0.0, max_r: float | None = None,
) -> None:
    """Build a closed manifold billowing volumetric torus envelope in the YZ plane."""
    rings: list[list[Any]] = []
    for i in range(n_u):
        phi = 2.0 * math.pi * i / n_u
        cp, sp = math.cos(phi), math.sin(phi)
        x_drift = 0.0007 * math.sin(2.0 * phi + seed)
        ring: list[Any] = []
        for j in range(n_v):
            th = 2.0 * math.pi * j / n_v
            c, s = math.cos(th), math.sin(th)
            mod = (
                1.0 + 0.085 * math.sin(3.0 * phi + seed)
                + 0.055 * math.cos(5.0 * phi - 2.0 * th + seed * 1.7)
                + 0.035 * math.sin(2.0 * phi + 3.0 * th - seed * 0.9)
            )
            r_yz = max(0.0036, maj_r + min_ryz * mod * c)
            r_yz = _soft_cap(r_yz, max_r) if max_r is not None else r_yz
            ring.append(bm.verts.new((min_rx * mod * s + x_drift, r_yz * cp, r_yz * sp)))
        rings.append(ring)
    for i in range(n_u):
        r0, r1 = rings[i], rings[(i + 1) % n_u]
        for j in range(n_v):
            jn = (j + 1) % n_v
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn])).smooth = True


def _build_bullet_gas_cloud(col: Any, mats: dict[str, Any]) -> Any:
    """1. Watertight billowing golden volumetric smoke plume locked to bullet tail (f=28..740)."""
    f_fire, f_enter, f_exit, f_end = C.EV["shot_fire"], C.EV["bullet_enter_tube"], C.EV["bullet_exit_tube"], 740

    def _plume_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.065))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
        r_base = sa.lerp(0.0052, 0.0145, sa.smoothstep(0.04, 0.76, u))
        wave = (
            0.095 * math.sin(3.0 * th + 8.5 * u)
            + 0.055 * math.cos(2.0 * th - 11.5 * u + 0.6)
            + 0.030 * math.sin(5.0 * th + 14.0 * u)
        )
        return _soft_cap(r_base * c0 * c1 * (1.0 + min(c0, c1) * wave), _SLEEVE_SAFE_R)

    cloud = _loft_revolved_obj(
        "VFX_Bullet_Gas_Cloud", mats.get("gas_cloud_gold") or mats.get("gas_fire_orange"), col,
        lambda u: -u, _plume_r, 36, 28, flip_winding=True, cap_start=True, cap_end=True, cast_shadow=True,
    )
    kfs = sorted(
        set(range(f_fire, f_end + 1, 2))
        | {f_fire, 34, 44, 52, 132, f_enter, 250, 285, 475, 645, 708, f_exit, C.EV["wisp_exit"], f_end}
    )
    for f in kfs:
        tip_x = C.active_bullet_pose(float(f))[1] - 0.0068
        len_x = max(0.010, min(tip_x - (C.CHAMBER_X - 0.012), _WAKE_NOMINAL_LEN))
        syz = sa.lerp(0.24, 0.68, sa.smoothstep(f_fire, 64, f))
        syz = sa.lerp(syz, 1.00, sa.smoothstep(f_enter - 12, f_enter + 48, f))
        syz *= 1.0 - 0.88 * sa.smoothstep(f_exit - 12, f_end, f)
        syz = max(0.05, syz * (1.0 + 0.015 * math.sin(0.26 * f)))
        _key(cloud, f, loc=(tip_x, 0.0, 0.0), rot=(0.055 * (f - f_fire), 0.0, 0.0), scale=(len_x, syz, syz))
    _finalize_anim(cloud, [(f_fire, f_end)], ("location", "rotation_euler", "scale"))
    return cloud


def _build_baffle_vortexes_and_wisp(col: Any, mats: dict[str, Any]) -> tuple[list[Any], Any]:
    """2. 7 watertight swirling baffle vortexes (`gas_cloud_gold` cooling) & soft exit wisp (f=720..960)."""
    mat_vol = mats.get("gas_cloud_gold") or mats.get("gas_vortex_warm")
    tf, f_exit = C.TOTAL_FRAMES, C.EV["bullet_exit_tube"]
    vortexes: list[Any] = []
    for i in range(C.BAFFLE_COUNT):
        bm = bmesh.new()
        _add_torus(
            bm, maj_r=0.0104, min_ryz=0.0062, min_rx=0.0102,
            n_u=40, n_v=20, seed=1.73 * i + 0.45, max_r=_SLEEVE_SAFE_R,
        )
        v_obj = _finish_mesh(f"VFX_Baffle_Vortex_{i}", bm, mat_vol, col, cast_shadow=True, recalc_normals=True)
        v_obj.location = (C.BAFFLE_XS[i] - 0.011, 0.0, 0.0)
        f_pass = next(
            (f for f in range(190, tf + 1) if C.active_bullet_pose(float(f))[1] >= C.BAFFLE_XS[i] - 0.002),
            tf,
        )
        peak_s = 1.01 - 0.024 * i
        spin_rate = (1.0 if i % 2 == 0 else -1.0) * (0.095 - 0.007 * i)
        spin_ang, prev_f = 0.0, f_pass
        kfs = sorted(
            f for f in (
                set(range(f_pass, tf + 1, 3))
                | {f_pass, min(tf, f_pass + 9), min(tf, f_pass + 18), 285, 475, 645, f_exit, 775, 895, tf}
            ) if f >= f_pass
        )
        for f in kfs:
            rise, decay = sa.smoothstep(f_pass, f_pass + 18, f), sa.smoothstep(f_exit, tf, f)
            spin_ang += (f - prev_f) * spin_rate * (1.0 - 0.55 * decay)
            s_rad = peak_s * sa.lerp(0.16, 1.00, rise) * sa.lerp(1.00, 0.68, decay) * (1.0 + 0.015 * math.sin(0.24 * f + i))
            s_x = peak_s * sa.lerp(0.20, 1.00, rise) * sa.lerp(1.00, 0.76, decay)
            _key(v_obj, f, rot=(spin_ang, 0.0, 0.0), scale=(s_x, s_rad, s_rad))
            prev_f = f
        _finalize_anim(v_obj, [(f_pass, tf)], ("rotation_euler", "scale"))
        vortexes.append(v_obj)

    def _wisp_r(u: float, th: float) -> float:
        c0 = math.sin(0.5 * math.pi * min(1.0, u / 0.10))
        c1 = math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.18))
        return (0.0052 + 0.0245 * (u ** 1.08)) * c0 * c1 * (
            1.0 + 0.22 * math.sin(3.0 * th + 8.5 * u) + 0.12 * math.cos(2.0 * th - 6.0 * u)
        )

    wisp = _loft_revolved_obj(
        "VFX_Soft_Wisp", mats.get("gas_wisp"), col, lambda u: -0.115 * u, _wisp_r,
        30, 26, flip_winding=True, cap_start=True, cap_end=True, cast_shadow=False,
        yz_off_fn=lambda u: (0.0030 * math.sin(7.0 * u) * u, 0.0130 * (u ** 1.6)),
    )
    wisp.location = (C.SUPP_END_X, 0.0, 0.0)
    for f in sorted(set(range(f_exit, tf + 1, 3)) | {f_exit, C.EV["wisp_exit"], 750, 775, 850, 895, tf}):
        emerge = sa.smoothstep(f_exit, 760, f)
        bloom = sa.smoothstep(750, 850, f)
        fade = sa.smoothstep(855, tf, f)
        sx = (sa.lerp(0.05, 0.36, emerge) + 0.78 * bloom) * (1.0 - 0.22 * fade)
        syz = (sa.lerp(0.14, 0.50, emerge) + 0.62 * bloom) * (1.0 - 0.55 * fade)
        _key(wisp, f, rot=(0.004 * (f - f_exit), 0.0, math.pi), scale=(sx, syz, syz))
    _finalize_anim(wisp, [(f_exit, tf)], ("scale", "rotation_euler"))
    return vortexes, wisp


def _build_chamber_ignition(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """3. Fiery deep-amber chamber plasma burst (f=26..64) + focused 52W warm orange POINT light."""
    flash = _loft_revolved_obj(
        "VFX_Chamber_Flash", mats.get("muzzle_plasma_vol") or mats.get("gas_fire_orange"), col,
        lambda u: 0.044 * u - 0.010,
        lambda u, th: 0.0095 * math.sin(math.pi * u) * (
            1.0 + 0.16 * math.sin(4.0 * th + 8.0 * u) + 0.06 * math.cos(3.0 * th - 6.0 * u)
        ),
        24, 24, flip_winding=False, cap_start=True, cap_end=True, cast_shadow=False,
    )
    flash.location = (C.CHAMBER_X + 0.002, 0.0, 0.0)
    for f in sorted(set(range(26, 65, 2)) | {26, 28, 30, 34, 38, 44, 52, 62, 64}):
        rise = sa.smoothstep(26, 30, f)
        decay = sa.smoothstep(38, 64, f)
        pulse = 1.0 + 0.035 * math.sin(0.85 * (f - 26))
        env = sa.lerp(0.20, 1.18, rise) * (1.0 - 0.94 * decay) * pulse
        s_yz = max(0.05, env)
        s_x = max(0.05, env * 1.12)
        _key(flash, f, rot=(0.18 * (f - 26), 0.0, 0.0), scale=(s_x, s_yz, s_yz))
    _finalize_anim(flash, [(26, 64)], ("rotation_euler", "scale"))

    ldata = bpy.data.lights.new("VFX_Ignition_Light", type="POINT")
    ldata.color, ldata.shadow_soft_size = (1.0, 0.36, 0.04), 0.012
    lobj = bpy.data.objects.new("VFX_Ignition_Light", ldata)
    lobj.location = (C.CHAMBER_X + 0.010, -0.010, 0.004)
    col.objects.link(lobj)
    for f, pwr in (
        (1, 0.0), (25, 0.0), (28, 52.0), (34, 52.0),
        (44, 22.0), (62, 0.0), (C.TOTAL_FRAMES, 0.0),
    ):
        ldata.energy = pwr
        ldata.keyframe_insert("energy", frame=f)
    sa.set_fcurve_interp(ldata, interp="LINEAR", data_paths=("energy",))
    return flash, lobj


def build_hero_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe V8 chamber ignition, volumetric gas plume, 7 baffle vortexes & exit wisp."""
    _ = local_roots
    bc = _build_bullet_gas_cloud(col, mats)
    bv, sw = _build_baffle_vortexes_and_wisp(col, mats)
    cf, il = _build_chamber_ignition(col, mats)
    return {
        "bullet_gas_cloud": bc, "barrel_flame": bc, "chamber_flash": cf, "ignition_light": il,
        "baffle_vortexes": bv, "soft_wisp": sw,
        "all_objects": [bc, cf, il, *bv, sw],
    }
