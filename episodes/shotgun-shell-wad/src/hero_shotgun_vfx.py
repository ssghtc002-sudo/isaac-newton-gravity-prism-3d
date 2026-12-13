"""hero_shotgun_vfx.py — Primer Jet, Turbulent Bore Fire, Annular Muzzle Blast+Smoke, 44 Sparks & Pellet/Wad Wakes."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

import shotgun_contract as C
import studio_animation as SA

_BORE_SAFE_R, _SHELL_SAFE_R = 0.00850, 0.00865
_BORE_SPARK_COUNT, _EMBER_COUNT = 24, 44


def _soft_cap(val: float, limit: float, margin: float = 0.0007) -> float:
    r_soft = limit - margin
    return val if val <= r_soft else r_soft + margin * math.tanh((val - r_soft) / margin)


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)  # Blender 5.3: append material BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val); obj.keyframe_insert(attr, frame=frame)


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 24, n_t: int = 24, flip_winding: bool = False,
) -> Any:
    bm = bmesh.new()
    rings = [
        [bm.verts.new((x_fn(i / float(n_u)),
                       max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                       max(1e-5, r_fn(i / float(n_u), 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t)))
         for j in range(n_t)]
        for i in range(1, n_u)
    ]
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]) if flip_winding else (r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            tri = (((ring[j], pole, ring[jn]) if flip_winding else (ring[j], ring[jn], pole)) if is_end
                   else ((pole, ring[j], ring[jn]) if flip_winding else (pole, ring[jn], ring[j])))
            bm.faces.new(tri).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _add_flame_petal(bm: Any, base: Vector, direction: Vector, length: float, r_base: float, twist: float, segs_u: int = 10, segs_t: int = 10) -> None:
    """Append one organic primer-ignition flame jet along `direction`."""
    d = direction.normalized()
    b1 = d.cross(Vector((0.0, 0.0, 1.0)) if abs(d.z) < 0.85 else Vector((0.0, 1.0, 0.0))).normalized()
    b2 = d.cross(b1).normalized()
    rings = [
        [bm.verts.new(base + d * (length * (i / segs_u)) + b1 * (0.0022 * math.sin(5.0 * (i / segs_u) + twist) * (i / segs_u))
                      + (b1 * math.cos(2.0 * math.pi * j / segs_t) + b2 * math.sin(2.0 * math.pi * j / segs_t))
                      * max(0.00025, r_base * ((max(0.0, math.sin(math.pi * ((i / segs_u) ** 0.72))) ** 0.85) * (1.0 - 0.55 * (i / segs_u)))
                            * (1.0 + 0.34 * math.sin(3.0 * (2.0 * math.pi * j / segs_t) + 4.0 * (i / segs_u) + twist))))
         for j in range(segs_t)]
        for i in range(1, segs_u)
    ]
    for i in range(len(rings) - 1):
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j])).smooth = True
    p0, p1 = bm.verts.new(base), bm.verts.new(base + d * length)
    for j in range(segs_t):
        jn = (j + 1) % segs_t
        bm.faces.new((p0, rings[0][jn], rings[0][j])).smooth = True
        bm.faces.new((rings[-1][j], rings[-1][jn], p1)).smooth = True


def _build_primer_and_bore_plasma(col: Any, mats: dict[str, Any]) -> tuple[Any, ...]:
    """f=156 blazing molten amber-gold primer jet & fire front + f=258 compressed bore gas & 24 swirling sparks."""
    tf = C.TOTAL_FRAMES
    primer = _loft_closed_x(
        "VFX_Primer_Flash", _mat(mats, "blast_fire_vol"), col, lambda u: 0.032 * u,
        lambda u, th: _soft_cap(0.0086 * (max(0.0, math.sin(math.pi * u)) ** 0.72) * (1.0 + 0.22 * math.sin(5.0 * th + 9.0 * u)), _SHELL_SAFE_R), 24, 24,
    )
    primer.location = (C.PRIMER_X + 0.0032, 0.0, 0.0)
    for f in sorted(set(range(154, 232, 3)) | {154, 155, 156, 162, 178, 198, 230}):
        grow = SA.smoothstep(154, 156, f)
        fade = 1.0 - 0.76 * SA.smoothstep(198, 230, f)
        sx = max(0.08, SA.lerp(0.35, 1.15, grow) * (1.0 + 0.22 * SA.smoothstep(156, 195, f)) * fade)
        syz = max(0.08, SA.lerp(0.40, 1.02, grow) * fade)
        _key(primer, f, rot=(0.20 * (f - 154), 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(primer, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(primer, [(154, 230)], total_frames=tf)

    # Blazing directional molten amber-gold primer spark jet (peaking right at f=156 inside brass head & red hull)
    bm_pc = bmesh.new()
    for k, ang in enumerate((0.0, 0.55, 1.15, 1.85, 2.55, 3.25, 4.05, 4.85, 5.55)):
        cone = math.radians(10.0 + 26.0 * ((k % 3) / 2.0))
        d = Vector((math.cos(cone), math.sin(cone) * math.cos(ang), math.sin(cone) * math.sin(ang)))
        _add_flame_petal(bm_pc, Vector((0.0, 0.0, 0.0)), d, 0.022 + 0.006 * (k % 2), 0.0028, k * 1.1, segs_u=10, segs_t=10)
    p_core = _finish_mesh("VFX_Primer_Spark_Core", bm_pc, _mat(mats, "primer_spark_core", "muzzle_starburst"), col, cast_shadow=False)
    p_core.location = (C.PRIMER_X + 0.0038, 0.0, 0.0)
    for f in sorted({154, 155, 156, 160, 170, 185, 205, 220}):
        sc = max(0.06, SA.lerp(0.55, 1.18, SA.smoothstep(154, 156, f)) * (1.0 - 0.88 * SA.smoothstep(172, 220, f)))
        _key(p_core, f, rot=(0.24 * (f - 154), 0.0, 0.0), scale=(sc * 1.12, sc, sc))
    SA.set_fcurve_interp(p_core, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(p_core, [(154, 220)], total_frames=tf)

    bm_sp, rng_p = bmesh.new(), random.Random(209156)
    for k in range(16):
        phi, cone = (2.0 * math.pi * k / 16.0) + rng_p.uniform(-0.16, 0.16), math.radians(rng_p.uniform(8.0, 38.0))
        d = Vector((math.cos(cone), math.sin(cone) * math.cos(phi), math.sin(cone) * math.sin(phi))).normalized()
        rmat = Vector((1.0, 0.0, 0.0)).rotation_difference(d).to_matrix().to_4x4()
        res = bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=1.0)
        for v in res["verts"]:
            v.co = rmat @ Vector(((v.co.x + 1.0) * 0.0115 + 0.002, v.co.y * 0.00055, v.co.z * 0.00055))
    p_rays = _finish_mesh("VFX_Primer_Spark_Burst", bm_sp, _mat(mats, "primer_spark_streak", "ember_spark"), col, cast_shadow=False)
    p_rays.location = (C.PRIMER_X + 0.0035, 0.0, 0.0)
    for f in sorted({154, 155, 156, 160, 170, 184, 204}):
        u = SA.smoothstep(154, 176, f)
        sc = max(0.06, SA.lerp(0.60, 1.28, SA.smoothstep(154, 157, f)) * (1.0 - 0.88 * SA.smoothstep(168, 204, f)))
        _key(p_rays, f, rot=(0.14 * (f - 154), 0.0, 0.0), scale=(sc * (0.95 + 0.45 * u), sc, sc))
    SA.set_fcurve_interp(p_rays, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(p_rays, [(154, 204)], total_frames=tf)

    def _bore_r(u: float, th: float) -> float:
        env = max(0.0, math.sin(math.pi * (u ** 0.72))) ** 0.52
        w = 0.70 + 0.22 * math.sin(4.0 * th + 13.0 * u) + 0.12 * math.cos(7.0 * th - 19.0 * u)
        return _soft_cap(_BORE_SAFE_R * env * w, _BORE_SAFE_R)

    plasma = _loft_closed_x("VFX_Propellant_Plasma", _mat(mats, "blast_fire_vol"), col, lambda u: -u, _bore_r, 32, 26, flip_winding=True)
    core_jet = _loft_closed_x("VFX_Bore_Fire_Core", _mat(mats, "bore_fire_core"), col, lambda u: -u,
                              lambda u, th: _soft_cap(0.0056 * (max(0.0, math.sin(math.pi * u)) ** 0.65) * (0.76 + 0.34 * math.sin(5.0 * th + 16.0 * u)), 0.0068),
                              28, 24, flip_winding=True)
    smoke = _loft_closed_x("VFX_Bore_Smoke_Trail", _mat(mats, "blast_smoke_vol", "blast_fire_vol"), col, lambda u: -u, _bore_r, 28, 22, flip_winding=True)
    for obj, f0, f1, max_len, rad_mul, spin in ((plasma, 185, 530, 0.280, 0.98, 0.085), (core_jet, 190, 526, 0.105, 0.94, 0.16), (smoke, 235, 565, 0.340, 0.96, -0.04)):
        for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, 205, 255, 258, 385, 515, f1}):
            st = C.gas_cloud_state(float(f))
            x1 = min(C.MUZZLE_X - 0.001, st["bore_fill_x1"] + 0.0005)
            lx = max(0.016, min(x1 - st["bore_fill_x0"], max_len))
            syz = max(0.10, rad_mul * SA.lerp(0.55, 1.0, SA.smoothstep(f0, f0 + 16, f)) * (1.0 - 0.72 * SA.smoothstep(f1 - 36, f1, f)))
            _key(obj, f, loc=(x1, 0.0, 0.0), rot=(spin * (f - f0), 0.0, 0.0), scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)

    # 24 swirling incandescent powder sparks visibly pushing behind white wad gas seal down dark steel bore
    rng_b, b_mat, bore_sparks = random.Random(258004), _mat(mats, "ember_spark"), []
    kfs_b = sorted(set(range(192, 526, 6)) | {192, 225, 258, 320, 390, 460, 515, 524})
    for idx in range(_BORE_SPARK_COUNT):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= 0.0020; v.co.y *= 0.00030; v.co.z *= 0.00030
        sp = _finish_mesh(f"VFX_Bore_Spark_{idx:02d}", bm, b_mat, col, cast_shadow=False)
        lag, phi0, omega, r_orb, sc0 = rng_b.uniform(0.004, 0.092), rng_b.uniform(0.0, 2.0 * math.pi), rng_b.uniform(0.09, 0.22), rng_b.uniform(0.0022, 0.0076), rng_b.uniform(0.75, 1.35)
        for f in kfs_b:
            wx = C.wad_x(float(f))
            sx = max(C.CHAMBER_START_X + 0.010, wx - lag * (0.55 + 0.45 * SA.smoothstep(200, 380, f)))
            ang = phi0 + omega * (f - 192)
            vis = SA.smoothstep(192, 212, f) * (1.0 - 0.85 * SA.smoothstep(495, 524, f))
            _key(sp, f, loc=(sx, r_orb * math.cos(ang), r_orb * math.sin(ang)), rot=(ang, 0.0, 0.0), scale=(sc0 * max(0.1, vis), sc0 * max(0.1, vis), sc0 * max(0.1, vis)))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(sp, [(192, 524)], total_frames=tf)
        bore_sparks.append(sp)
    return primer, p_core, p_rays, plasma, core_jet, smoke, bore_sparks


def _loft_annular_plume(
    name: str, mat: Any, col: Any, length: float, r_in_base: float, r_out_max: float,
    phase: float = 0.0, n_u: int = 24, n_t: int = 28,
) -> Any:
    """Closed manifold hollow-core toroidal/conical plume (open center keeps exiting wad razor-sharp)."""
    bm, dr = bmesh.new(), 0.5 * (r_out_max - r_in_base)
    prof = [
        (length * u, max(r_in_base, r_in_base + dr * (u ** 0.72) + dr * (max(0.0, math.sin(math.pi * u)) ** 0.68) * math.sin(a)), u)
        for k in range(n_u) for a in (2.0 * math.pi * k / n_u,) for u in (0.5 * (1.0 - math.cos(a)),)
    ]
    rings = [
        [bm.verts.new((x, rr * math.cos(th), rr * math.sin(th)))
         for x, r_k, u in prof
         for rr in (max(r_in_base, r_k * (1.0 + 0.16 * math.sin(3.0 * th + 5.0 * u + phase) + 0.09 * math.cos(5.0 * th - 7.0 * u))),)]
        for j in range(n_t) for th in (2.0 * math.pi * j / n_t,)
    ]
    for j in range(n_t):
        r0, r1 = rings[j], rings[(j + 1) % n_t]
        for k in range(n_u):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % n_u], r0[(k + 1) % n_u])).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_muzzle_starburst_and_sparks(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, list[Any]]:
    """f=522 semi-translucent hollow molten amber-gold muzzle blast + wispy dark charcoal smoke + 44 thin sparks."""
    tf = C.TOTAL_FRAMES
    star = _loft_annular_plume("VFX_Muzzle_Starburst", _mat(mats, "muzzle_starburst"), col, 0.078, 0.0135, 0.052, phase=0.4)
    star.location = (C.MUZZLE_X - 0.002, 0.0, 0.0)
    for f in sorted(set(range(514, 566, 2)) | {515, 520, 522, 528, 542, 564}):
        s = max(0.08, SA.lerp(0.32, 1.05, SA.smoothstep(514, 522, f)) * (0.10 + 0.90 * (1.0 - SA.smoothstep(528, 564, f))))
        _key(star, f, rot=(0.06 * (f - 515), 0.0, 0.0), scale=(s * 1.06, s, s))
    SA.set_fcurve_interp(star, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(star, [(515, 564)], total_frames=tf)

    smoke = _loft_annular_plume("VFX_Muzzle_Smoke_Wake", _mat(mats, "blast_smoke_vol"), col, 0.095, 0.0155, 0.064, phase=1.9, n_u=20, n_t=24)
    for f in sorted(set(range(515, 650, 7)) | {515, 522, 535, 560, 595, 648}):
        drift = SA.smoothstep(515, 648, f)
        s = max(0.14, SA.lerp(0.55, 1.18, SA.smoothstep(515, 548, f)) * (0.16 + 0.84 * (1.0 - SA.smoothstep(575, 648, f))))
        _key(smoke, f, loc=(C.MUZZLE_X - 0.004 + 0.018 * drift, 0.004 * drift, 0.011 * drift), rot=(-0.03 * (f - 515), 0.0, 0.0), scale=(s, s, s))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, [(515, 648)], total_frames=tf)

    rng, e_mat, sparks = random.Random(120044), _mat(mats, "ember_spark"), []
    for idx in range(_EMBER_COUNT):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co.x *= 0.0062; v.co.y *= 0.00028; v.co.z *= 0.00028
        sp = _finish_mesh(f"VFX_Ember_Spark_{idx:02d}", bm, e_mat, col, cast_shadow=False)
        phi, cone, spd = (2.0 * math.pi * idx / float(_EMBER_COUNT)) + rng.uniform(-0.10, 0.10), math.radians(rng.uniform(16.0, 58.0)), rng.uniform(0.14, 0.40)
        vx, vy, vz = spd * math.cos(cone), spd * math.sin(cone) * math.cos(phi), spd * math.sin(cone) * math.sin(phi)
        r0, f_end, sz_base = rng.uniform(0.0115, 0.0160), rng.randint(572, 648), rng.uniform(0.75, 1.35)
        rot_e = Vector((1.0, 0.0, 0.0)).rotation_difference(Vector((vx, vy, vz)).normalized()).to_euler("XYZ")
        for f in sorted({515, 519, 522, 530, 545, 565, min(f_end, 598), f_end}):
            u = SA.clamp((f - 515.0) / max(1.0, float(f_end - 515)), 0.0, 1.0)
            drag = 1.0 - (1.0 - u) * (1.0 - u)
            sc = max(0.05, sz_base * SA.smoothstep(514, 518, f) * (1.0 - 0.90 * SA.smoothstep(515 + 0.45 * (f_end - 515), f_end, f)))
            _key(sp, f, loc=(C.MUZZLE_X + 0.002 + vx * drag, r0 * math.cos(phi) + vy * drag, r0 * math.sin(phi) + vz * drag - 0.018 * (u * u)),
                 rot=(rot_e.x, rot_e.y, rot_e.z), scale=(sc * (1.35 - 0.55 * u), sc, sc))
        SA.set_fcurve_interp(sp, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(sp, [(515, f_end)], total_frames=tf)
        sparks.append(sp)
    return star, smoke, sparks


def _make_wake_mesh(name: str, mat: Any, col: Any, length: float, r_head: float, r_mid: float, wobble: float, phase: float) -> Any:
    bm, n_u, n_t = bmesh.new(), 18, 16
    rings = [
        [bm.verts.new((-length * u, wobble * u * math.sin(6.0 * u + phase) + r * math.cos(2.0 * math.pi * j / n_t),
                       wobble * u * math.cos(5.0 * u - phase) + r * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)]
        for i in range(n_u + 1) for u in (i / float(n_u),)
        for r in ((r_head * (1.0 - 0.65 * u) + r_mid * (max(0.0, math.sin(math.pi * (u ** 0.65))) ** 0.95)) * (1.0 - 0.40 * u * u),)
    ]
    for i in range(n_u):
        for j in range(n_t):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % n_t], rings[i + 1][(j + 1) % n_t], rings[i + 1][j])).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=False)


def _build_pellet_and_wad_wakes(col: Any, wake_mat: Any, wad_wake_mat: Any) -> tuple[list[Any], Any]:
    """9 gossamer translucent pellet velocity vapor trails + 1 sleek tapered tumbling-wad slipstream wake."""
    tf, wakes = C.TOTAL_FRAMES, []
    kfs = sorted(set(range(536, tf + 1, 8)) | {536, 555, 590, 635, 700, 745, 775, 795, 808, 816, 824, 860, 925, tf})
    for idx in range(C.PELLET_COUNT):
        obj = _make_wake_mesh(f"VFX_Pellet_Wake_{idx}", wake_mat, col, 0.086, 0.0018, 0.0024, 0.0005, idx * 1.17)
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            ff = float(f)
            p_cur, p_prv = Vector(C.pellet_pos(ff, idx)), Vector(C.pellet_pos(max(515.0, ff - 2.0), idx))
            vel = p_cur - p_prv
            dir_v = vel.normalized() if vel.length > 1e-6 else Vector((1.0, 0.0, 0.0))
            rot = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((rot.x, rot.y, rot.z), prev_e)
            tr = C.gas_cloud_state(ff)["pellet_trails"]
            lx = max(0.08, SA.lerp(0.20, 1.45, SA.smoothstep(536, 700, f)) * (0.60 + 0.40 * tr) * (1.0 - 0.88 * SA.smoothstep(705, 738, f)))
            syz = max(0.10, (0.65 + 0.45 * tr) * (1.0 - 0.85 * SA.smoothstep(705, 738, f)))
            _key(obj, f, loc=tuple(p_cur - dir_v * 0.0044), rot=prev_e, scale=(lx, syz, syz))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(536, 738)], total_frames=tf)
        wakes.append(obj)

    wad_wake = _make_wake_mesh("VFX_Wad_Vapor_Wake", wad_wake_mat or wake_mat, col, 0.132, 0.0052, 0.0108, 0.0018, 0.85)
    prev_w: tuple[float, float, float] | None = None
    for f in kfs:
        ff = float(f)
        w_cur, _ = C.wad_tumble_pose(ff)
        w_prv, _ = C.wad_tumble_pose(max(515.0, ff - 3.0))
        vel = Vector(w_cur) - Vector(w_prv)
        dir_v = vel.normalized() if vel.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        rot = Vector((1.0, 0.0, 0.0)).rotation_difference(dir_v).to_euler("XYZ")
        prev_w = SA.unwrap_euler_xyz((rot.x, rot.y, rot.z), prev_w)
        grow = SA.smoothstep(536, 635, f)
        fade = 1.0 - 0.35 * SA.smoothstep(810, tf, f)
        _key(wad_wake, f, loc=tuple(Vector(w_cur) - dir_v * 0.004), rot=prev_w,
             scale=(max(0.22, SA.lerp(0.24, 1.08, grow) * fade), max(0.35, SA.lerp(0.50, 1.15, grow) * fade), max(0.35, SA.lerp(0.50, 1.15, grow) * fade)))
    SA.set_fcurve_interp(wad_wake, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(wad_wake, [(536, tf)], total_frames=tf)
    return wakes, wad_wake


def _build_ignition_lights(col: Any) -> tuple[Any, Any, Any]:
    """Calibrated molten amber-gold primer, bore-tracking propellant & tightened muzzle rim POINT lights."""
    tf, lights = C.TOTAL_FRAMES, []
    specs = (
        ("VFX_Primer_Ignition_Light", (-0.068, -0.016, 0.004), 0.012, (1.0, 0.50, 0.040), 1.0, 0.0,
         ((1, 0.0), (153, 0.0), (156, 62.0), (170, 54.0), (198, 46.0), (225, 22.0), (245, 0.0), (tf, 0.0))),
        ("VFX_Muzzle_Blast_Light", (0.514, -0.022, 0.008), 0.030, (1.0, 0.48, 0.035), 0.25, 0.22,
         ((1, 0.0), (513, 0.0), (518, 5.5), (524, 7.0), (540, 3.5), (558, 1.0), (575, 0.0), (tf, 0.0))),
    )
    for name, loc, soft_r, rgb, spec_f, cut_d, keys in specs:
        ld = bpy.data.lights.new(name, type="POINT"); ld.color, ld.shadow_soft_size = rgb, soft_r
        if hasattr(ld, "specular_factor"): ld.specular_factor = spec_f
        if cut_d > 0.0 and hasattr(ld, "use_custom_distance"): ld.use_custom_distance, ld.cutoff_distance = True, cut_d
        lo = bpy.data.objects.new(name, ld); lo.location = loc; col.objects.link(lo)
        for f, pwr in keys: ld.energy = pwr; ld.keyframe_insert("energy", frame=f)
        SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",)); lights.append(lo)
    ld_b = bpy.data.lights.new("VFX_Bore_Fire_Light", type="POINT"); ld_b.color, ld_b.shadow_soft_size = (1.0, 0.44, 0.025), 0.018
    if hasattr(ld_b, "specular_factor"): ld_b.specular_factor = 0.22
    lo_b = bpy.data.objects.new("VFX_Bore_Fire_Light", ld_b); col.objects.link(lo_b)
    for f in sorted(set(range(190, 526, 8)) | {1, 189, 195, 258, 390, 515, 525, tf}):
        lo_b.location = (max(C.CHAMBER_START_X + 0.012, C.wad_x(float(f)) - 0.022), -0.014, 0.002); lo_b.keyframe_insert("location", frame=f)
        ld_b.energy = 6.0 * SA.smoothstep(189, 205, f) * (1.0 - SA.smoothstep(508, 525, f)); ld_b.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_b, interp="LINEAR", data_paths=("location",)); SA.set_fcurve_interp(ld_b, interp="LINEAR", data_paths=("energy",))
    return lights[0], lo_b, lights[1]


def build_hero_shotgun_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build molten primer jet, bore fireball+24 sparks, annular muzzle blast+smoke+44 sparks & pellet/wad wakes."""
    del local_roots
    primer, p_core, p_rays, bore_plasma, bore_core, bore_smoke, bore_sparks = _build_primer_and_bore_plasma(col, mats)
    starburst, muzzle_smoke, embers = _build_muzzle_starburst_and_sparks(col, mats)
    pellet_wakes, wad_wake = _build_pellet_and_wad_wakes(col, _mat(mats, "pellet_wake"), _mat(mats, "wad_wake", "pellet_wake"))
    primer_light, bore_light, muzzle_light = _build_ignition_lights(col)
    return {
        "primer_flash": primer, "primer_spark_core": p_core, "primer_spark_burst": p_rays,
        "propellant_plasma": bore_plasma, "bore_fire_core": bore_core, "bore_smoke": bore_smoke,
        "bore_sparks": bore_sparks, "muzzle_starburst": starburst, "muzzle_smoke": muzzle_smoke,
        "ember_sparks": embers, "pellet_wakes": pellet_wakes, "wad_wake": wad_wake,
        "primer_light": primer_light, "bore_light": bore_light, "muzzle_light": muzzle_light,
        "all_objects": [primer, p_core, p_rays, bore_plasma, bore_core, bore_smoke, *bore_sparks, starburst, muzzle_smoke, *embers, *pellet_wakes, wad_wake, primer_light, bore_light, muzzle_light],
    }
