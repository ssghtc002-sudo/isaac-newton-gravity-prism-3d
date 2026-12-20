"""hero_ballistics_vfx.py — Multi-Shell Organic Muzzle Plume, Gunpowder Smoke, Supersonic Shock Wake & Tapered Sparks (<= 225 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import chainmail_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, parent: Any) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.materials.append(mat)  # Blender 5.3: append materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    col.objects.link(obj)
    return obj


def _add_jagged_petal(
    bm: Any, length: float, rad: float, dir_vec: Vector, seed: float, flutes: int = 5,
) -> None:
    """Append an organically fluted, smoothly tapered ballistic fire tongue along `dir_vec` (ZERO flat barrel cuff!)."""
    n_u, n_v = 18, 18
    rot = dir_vec.normalized().to_track_quat("X", "Z").to_matrix().to_4x4()
    rings: list[list[Any]] = []
    for iu in range(n_u):
        u = iu / (n_u - 1)
        x = u * length
        env = (max(0.0, math.sin(u * math.pi)) ** 0.85) * (1.0 - 0.42 * u)
        if iu in (0, n_u - 1):
            env = 0.004
        loop = []
        for iv in range(n_v):
            ang = 2.0 * math.pi * iv / n_v
            ridge = 1.0 + 0.30 * math.sin(flutes * ang + u * 5.2 + seed) + 0.14 * math.cos(3.0 * ang - u * 8.0 + seed)
            rr = rad * env * ridge
            loop.append(bm.verts.new(rot @ Vector((x, rr * math.cos(ang), rr * math.sin(ang)))))
        rings.append(loop)
    for iu in range(n_u - 1):
        r0, r1 = rings[iu], rings[iu + 1]
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            f = bm.faces.new((r0[iv], r1[iv], r1[ivn], r0[ivn]))
            f.smooth = True
    bm.faces.new(list(reversed(rings[0]))).smooth = True
    bm.faces.new(rings[-1]).smooth = True


def build_muzzle_plume_system(col: Any, mats: dict[str, Any], pistol_root: Any) -> list[Any]:
    """Build sleek AgX molten amber-gold muzzle core & star petals inside ultra-subtle wispy dark gunpowder smoke."""
    objs: list[Any] = []
    m_origin = Vector((C.PISTOL_MUZZLE_X + 0.003, 0.0, 0.0))

    # 1. Tight tapered molten amber-gold axial jet + 4 slender star-venting flash petals (ZERO opaque barrel cuff!)
    bm_core = bmesh.new()
    _add_jagged_petal(bm_core, 0.072, 0.0155, Vector((1.0, 0.0, 0.0)), seed=1.1, flutes=5)
    for ang_deg, tilt_x, l_p, r_p, sd in (
        (22, 0.62, 0.044, 0.0095, 2.3), (110, 0.52, 0.038, 0.0085, 3.7),
        (204, 0.58, 0.046, 0.0100, 4.9), (296, 0.54, 0.040, 0.0090, 6.1),
    ):
        a = math.radians(ang_deg)
        _add_jagged_petal(bm_core, l_p, r_p, Vector((tilt_x, math.cos(a), math.sin(a))), seed=sd, flutes=4)
    core_obj = _finish_mesh("Hero_Glock_MuzzleCore", bm_core, mats["muzzle_core"], col, pistol_root)
    core_obj.location = m_origin
    SA.keyframe_visibility(core_obj, windows=[(552, 598)], total_frames=C.TOTAL_FRAMES)
    for f, sx, syz in ((552, 0.50, 0.52), (556, 1.18, 1.08), (566, 1.12, 1.02), (578, 1.05, 0.96), (588, 1.00, 0.92), (598, 0.28, 0.28)):
        core_obj.scale = (sx, syz, syz)
        core_obj.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(core_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    objs.append(core_obj)

    # 2. Outer feathered amber-orange flame halo (pure Emission + Transparent, ZERO white napkin!)
    bm_out = bmesh.new()
    _add_jagged_petal(bm_out, 0.082, 0.021, Vector((1.0, 0.03, 0.02)), seed=7.4, flutes=6)
    _add_jagged_petal(bm_out, 0.048, 0.014, Vector((0.48, 0.62, 0.62)), seed=8.8, flutes=5)
    _add_jagged_petal(bm_out, 0.046, 0.014, Vector((0.48, -0.58, -0.64)), seed=9.5, flutes=5)
    out_obj = _finish_mesh("Hero_Glock_MuzzleOuter", bm_out, mats["muzzle_outer"], col, pistol_root)
    out_obj.location = m_origin
    SA.keyframe_visibility(out_obj, windows=[(552, 600)], total_frames=C.TOTAL_FRAMES)
    for f, sx, syz in ((552, 0.44, 0.46), (558, 1.08, 1.02), (572, 1.14, 1.10), (588, 1.12, 1.12), (600, 0.55, 0.65)):
        out_obj.scale = (sx, syz, syz)
        out_obj.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(out_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    objs.append(out_obj)

    # 3. Ultra-subtle wispy dark-grey burnt-gunpowder smoke pushed forward of barrel tip (alpha <= 0.14)
    bm_sm = bmesh.new()
    for off, rad, sd in (
        ((0.034, 0.002, 0.004), 0.024, 1.2), ((0.056, -0.005, 0.009), 0.028, 2.7),
        ((0.042, 0.010, -0.008), 0.022, 4.1), ((0.066, 0.004, -0.010), 0.024, 5.5),
    ):
        res = bmesh.ops.create_icosphere(bm_sm, subdivisions=3, radius=rad)["verts"]
        for v in res:
            ang = math.atan2(v.co.z, v.co.y)
            wob = 1.0 + 0.22 * math.sin(4.0 * ang + sd) * math.cos(3.0 * v.co.x / max(1e-4, rad) + sd)
            v.co = v.co * wob + Vector(off)
    for f in bm_sm.faces:
        f.smooth = True
    smoke_obj = _finish_mesh("Hero_Glock_MuzzleSmoke", bm_sm, mats["gunpowder_smoke"], col, pistol_root)
    smoke_obj.location = m_origin
    SA.keyframe_visibility(smoke_obj, windows=[(554, 606)], total_frames=C.TOTAL_FRAMES)
    for f, sx, syz, dx in (
        (554, 0.25, 0.25, 0.0), (566, 0.68, 0.65, 0.006),
        (588, 1.08, 1.05, 0.014), (606, 1.35, 1.28, 0.024),
    ):
        smoke_obj.location = m_origin + Vector((dx, 0.0, 0.005 * (sx - 0.25)))
        smoke_obj.scale = (sx, syz, syz)
        smoke_obj.keyframe_insert("location", frame=f)
        smoke_obj.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(smoke_obj, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location", "scale"))
    objs.append(smoke_obj)

    # 4. Subtle muzzle-to-bullet supersonic ballistic air-wake trail connecting muzzle directly to bullet at f=588
    bm_w = bmesh.new()
    n_lu, n_lv = 20, 16
    wrings: list[list[Any]] = []
    for iu in range(n_lu):
        u = iu / (n_lu - 1)
        rr = 0.0095 * (1.0 - 0.55 * u) * (1.0 + 0.14 * math.sin(u * 14.0))
        wrings.append([bm_w.verts.new((u, rr * math.cos(2.0 * math.pi * iv / n_lv), rr * math.sin(2.0 * math.pi * iv / n_lv))) for iv in range(n_lv)])
    for iu in range(n_lu - 1):
        for iv in range(n_lv):
            ivn = (iv + 1) % n_lv
            f = bm_w.faces.new((wrings[iu][iv], wrings[iu + 1][iv], wrings[iu + 1][ivn], wrings[iu][ivn]))
            f.smooth = True
    wake = _finish_mesh("Hero_Muzzle_Bullet_Wake", bm_w, mats["muzzle_wake"], col, pistol_root)
    wake.location = (C.PISTOL_MUZZLE_X + 0.015, 0.0, 0.0)
    SA.keyframe_visibility(wake, windows=[(556, 596)], total_frames=C.TOTAL_FRAMES)
    for f in sorted(set(list(range(556, 597, 4)) + [556, 566, 588, 596])):
        span = max(0.01, (C.bullet_nose_x(f) - 0.012) - (C.PISTOL_MUZZLE_X + 0.015))
        wake.scale = (span, 1.0, 1.0)
        wake.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(wake, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))
    objs.append(wake)

    # 5. 14 incandescent muzzle ember sparks spraying forward/outward from barrel
    objs.extend(build_tapered_spark_burst(
        "Hero_Muzzle_Ember", (C.PISTOL_MUZZLE_X + 0.008, 0.0, 0.0), 552, 600,
        14, 0.095, 20269, col, mats["spark_amber"], pistol_root, forward_x=True,
    ))
    return objs


def build_bullet_shock_wake(col: Any, mat: Any, bullet_obj: Any) -> Any:
    """Wide-feathered translucent Fresnel supersonic Mach air-compression shimmer cone (ZERO sharp wire lines!)."""
    bm = bmesh.new()
    n_u, n_v = 32, 36
    rings: list[list[Any]] = []
    for iu in range(n_u):
        u = iu / (n_u - 1)
        x = -0.0010 - u * 0.044
        rr = 0.0046 + 0.0225 * (u ** 0.78)
        rings.append([bm.verts.new((x, rr * math.cos(2.0 * math.pi * iv / n_v), rr * math.sin(2.0 * math.pi * iv / n_v))) for iv in range(n_v)])
    for iu in range(n_u - 1):
        for iv in range(n_v):
            ivn = (iv + 1) % n_v
            f = bm.faces.new((rings[iu][iv], rings[iu + 1][iv], rings[iu + 1][ivn], rings[iu][ivn]))
            f.smooth = True
    shock = _finish_mesh("Hero_Bullet_ShockCone", bm, mat, col, bullet_obj)
    SA.keyframe_visibility(shock, windows=[(1, 78)], total_frames=C.TOTAL_FRAMES)
    return shock


def build_tapered_spark_burst(
    prefix: str, origin: tuple[float, float, float], f_start: int, f_end: int,
    n_sparks: int, spread_m: float, seed: int, col: Any, mat: Any, parent: Any,
    forward_x: bool = False, z_bounds: tuple[float, float] | None = None,
    multi_cone: bool = False, short_flecks: int = 0,
) -> list[Any]:
    """Build organically asymmetric varied-length molten orange-gold spark streaks + optional close hot ember flecks."""
    rng = random.Random(seed)
    sparks: list[Any] = []
    dur = max(1.0, float(f_end - f_start))
    lobes = (0.45, 1.85, 2.95, 4.10, 5.40) if multi_cone else (rng.uniform(0.2, 1.3), rng.uniform(2.1, 3.6), rng.uniform(4.2, 5.8))
    total_n = n_sparks + short_flecks
    for i in range(total_n):
        is_fleck = i >= n_sparks
        if is_fleck:
            length, r_head = rng.uniform(0.0018, 0.0052), rng.uniform(0.00022, 0.00038)
        elif spread_m >= 0.10:
            length, r_head = rng.uniform(0.014, 0.048), rng.uniform(0.00055, 0.00105)
        else:
            length = rng.uniform(0.0040, 0.024) * (1.12 if spread_m >= 0.08 else 0.78)
            r_head = rng.uniform(0.00014, 0.00034)
        bm = bmesh.new()
        n_s = 6
        prof = ((0.0, 0.04 * r_head), (0.45 * length, 0.40 * r_head), (0.86 * length, r_head), (length, 0.12 * r_head))
        srings = [
            [bm.verts.new((rad * math.cos(2.0 * math.pi * s / n_s), rad * math.sin(2.0 * math.pi * s / n_s), pz)) for s in range(n_s)]
            for pz, rad in prof
        ]
        for k in range(len(srings) - 1):
            for s in range(n_s):
                sn = (s + 1) % n_s
                f = bm.faces.new((srings[k][s], srings[k][sn], srings[k + 1][sn], srings[k + 1][s]))
                f.smooth = True
        bm.faces.new(list(reversed(srings[0]))).smooth = True
        bm.faces.new(srings[-1]).smooth = True
        sp = _finish_mesh(f"{prefix}_{i:02d}", bm, mat, col, parent)

        ang = lobes[i % len(lobes)] + rng.gauss(0.0, 0.48)
        spd = (rng.uniform(0.20, 0.52) if is_fleck else rng.uniform(0.35, 1.48)) * spread_m
        vx = (rng.uniform(0.55, 1.45) if forward_x else (-rng.uniform(0.15, 0.95) if not multi_cone else rng.uniform(-0.85, 0.35))) * spread_m
        vz = math.sin(ang) * spd
        if z_bounds is not None:
            vz = C.clamp(vz, -0.55 * spread_m, 0.45 * spread_m)
        vel = Vector((vx, math.cos(ang) * spd, vz))
        grav = Vector((0.0, 0.0, -0.055 if spread_m >= 0.08 else -0.032))
        u_lead = rng.uniform(0.0, 0.12 if is_fleck else 0.18)
        jitter = Vector((rng.uniform(-0.002, 0.002), rng.uniform(-0.004, 0.004), rng.uniform(-0.004, 0.004)))
        SA.keyframe_visibility(sp, windows=[(f_start, f_end)], total_frames=C.TOTAL_FRAMES)

        step = 3 if dur <= 45 else 4
        kfs = sorted(set(list(range(f_start, f_end + 1, step)) + [f_start, f_end]))
        for f in kfs:
            u = (f - f_start) / dur
            ut = u + u_lead
            pos = Vector(origin) + jitter + vel * ut + grav * (ut * ut)
            if z_bounds is not None:
                pos.z = C.clamp(pos.z, z_bounds[0], z_bounds[1])
            tang = vel + grav * (2.0 * ut)
            if tang.length < 1e-6:
                tang = Vector((1.0, 0.0, 0.0))
            sp.location = pos
            sp.rotation_euler = tang.normalized().to_track_quat("Z", "Y").to_euler()
            sc = max(0.08, 1.0 - 0.78 * (u ** 1.25))
            sp.scale = (sc, sc, sc * (1.28 - 0.42 * u))
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("rotation_euler", frame=f)
            sp.keyframe_insert("scale", frame=f)
        SA.set_fcurve_interp(sp, interp="BEZIER", handle_type="AUTO_CLAMPED")
        sparks.append(sp)
    return sparks
