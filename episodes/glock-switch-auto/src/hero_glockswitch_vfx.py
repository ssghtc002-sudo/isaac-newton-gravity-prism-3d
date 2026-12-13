"""hero_glockswitch_vfx.py — 23 Blendkit 9mm Casings Fountain, Spinning Bullets, Strobing Flash & Powder Sparks (<= 335 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import glockswitch_contract as C
import studio_animation as SA

_IGNITION_RGB = (1.0, 0.46, 0.02)  # Pure AgX molten amber-gold (ZERO peach/salmon shift)
_RIFLING_TWIST_M = 0.250
_SHOT_FIRE_FRAMES = tuple(int(round(f)) for f in C._SHOT_FIRE_FRAMES)
_CASING_SEEDS = C._CASING_SEEDS


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _finish_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = False) -> Any:
    """Finalize watertight BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces: face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _loft_closed_x(name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float], n_u: int = 28, n_t: int = 26, cast_shadow: bool = False) -> Any:
    """Watertight closed manifold volumetric envelope revolved along local +X."""
    bm, rings = bmesh.new(), []
    for i in range(1, n_u):
        u = i / float(n_u); x = x_fn(u)
        rings.append([bm.verts.new((x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t), max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t))) for j in range(n_t)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t): bm.faces.new((r0[j], r0[(j + 1) % n_t], r1[(j + 1) % n_t], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new((x_fn(u_cap), 0.0, 0.0))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow)


def _extract_centered_mesh(src_objs: list[Any], name: str, mats_list: list[Any], rot_euler: Euler) -> Any:
    """Bake real Blendkit mesh(es) into a single centered, smoothly shaded mesh datablock."""
    bm, rot_m = bmesh.new(), rot_euler.to_matrix().to_4x4()
    all_pts = [o.matrix_world @ Vector(c) for o in src_objs for c in o.bound_box]
    center = Vector((0.5 * (min(p.x for p in all_pts) + max(p.x for p in all_pts)), 0.5 * (min(p.y for p in all_pts) + max(p.y for p in all_pts)), 0.5 * (min(p.z for p in all_pts) + max(p.z for p in all_pts))))
    for mi, src in enumerate(src_objs):
        bm_tmp = bmesh.new(); bm_tmp.from_mesh(src.data)
        bmesh.ops.transform(bm_tmp, matrix=rot_m @ Matrix.Translation(-center) @ src.matrix_world, verts=bm_tmp.verts)
        m_idx = min(mi, max(0, len(mats_list) - 1))
        vmap = [bm.verts.new(v.co) for v in bm_tmp.verts]
        for f in bm_tmp.faces:
            try:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index, nf.smooth = m_idx, True
            except ValueError: pass
        bm_tmp.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None: mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _load_9mm_ammo_meshes(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Load real Blendkit 9mm ammo (`4f000bdf-e84f-4f94-a880-c105f9ad4560`) into reusable casing & bullet meshes."""
    ammo_root = cc0.load_blendkit_model(C.ASSET_IDS["ammo_blendkit_id"], root_name="Ammo_9mm_BK_Temp", collection=col, ground_z0=False)
    bpy.context.view_layer.update()
    by_name = {o.name.lower().split(".")[0]: o for o in ammo_root.children_recursive if o.type == "MESH"}

    cas_objs = [o for k in ("casing", "primer") if (o := by_name.get(k)) is not None]
    bul_obj = by_name.get("bullet")
    if not cas_objs or bul_obj is None:
        raise RuntimeError(f"Blendkit 9mm asset missing expected Casing/bullet meshes (found {sorted(by_name)})")

    casing_mesh = _extract_centered_mesh(
        cas_objs, "Ammo_9mm_Casing_Mesh",
        [_mat(mats, "brass_casing"), _mat(mats, "connector_chrome")],
        Euler((0.0, math.pi * 0.5, 0.0), "XYZ"),
    )
    bullet_mesh = _extract_centered_mesh(
        [bul_obj], "Ammo_9mm_Bullet_Mesh",
        [_mat(mats, "copper_bullet")],
        Euler((0.0, math.pi * 0.5, 0.0), "XYZ"),
    )

    for ch in list(ammo_root.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ammo_root, do_unlink=True)
    return casing_mesh, bullet_mesh


def _build_casings_and_bullets(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """23 airborne 9mm brass casings (dramatic 20-casing Beat 4 fountain) + 23 spinning 9mm copper bullets."""
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    casing_mesh, bullet_mesh = _load_9mm_ammo_meshes(col, mats)

    casings: list[Any] = []
    for idx, seed in enumerate(_CASING_SEEDS):
        f0, dur = int(round(seed[0])), int(round(seed[1]))
        f1 = min(tf, f0 + dur)
        obj = bpy.data.objects.new(f"VFX_Casing_9mm_{idx:02d}", casing_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", True
        col.objects.link(obj)
        kfs = sorted(set(range(f0, f1 + 1, 2)) | {f0, f1})
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            _, loc, rot = C.casing_arc_pose(float(f), idx)
            prev_e = SA.unwrap_euler_xyz(rot, prev_e)
            _key(obj, f, loc=loc, rot=prev_e)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(obj, [(f0, f1)], total_frames=tf)
        casings.append(obj)

    bullets: list[Any] = []
    for idx, f_fire in enumerate(_SHOT_FIRE_FRAMES):
        dur = 10 if idx < 3 else 5
        dist = 0.34 if idx < 3 else 0.45
        f1 = min(tf, f_fire + dur)
        obj = bpy.data.objects.new(f"VFX_Bullet_9mm_{idx:02d}", bullet_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", True
        col.objects.link(obj)
        for f in range(f_fire, f1 + 1):
            u = (f - f_fire) / float(max(1, dur))
            x = (C.MUZZLE_X - 0.008) + dist * u
            spin = max(0.0, x - C.CHAMBER_X) * (2.0 * math.pi / _RIFLING_TWIST_M)
            _key(obj, f, loc=(x, C.BORE_Y, C.BORE_Z), rot=(spin, 0.0, 0.0))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(obj, [(f_fire, f1)], total_frames=tf)
        bullets.append(obj)
    return casings, bullets


def _build_starburst_mesh(col: Any, mat: Any) -> Any:
    """Crisp 8-petal 3D multi-spike molten amber-gold starburst mesh (axial lance + 7 radial supersonic petals)."""
    bm = bmesh.new()
    petals = (
        (0.052, 0.0052, 0.0, 0.0), (0.044, 0.0044, 24.0, 12.0), (0.040, 0.0042, -26.0, 18.0),
        (0.038, 0.0040, 48.0, -22.0), (0.036, 0.0038, -50.0, -16.0), (0.032, 0.0036, 66.0, 32.0),
        (0.030, 0.0034, -64.0, 28.0), (0.034, 0.0036, 8.0, -42.0),
    )
    segs, rings_u = 10, (0.0, 0.14, 0.36, 0.68, 1.0)
    r_prof = (0.28, 1.0, 0.72, 0.28, 0.02)
    for length, rad, el_deg, az_deg in petals:
        rot_m = Euler((0.0, -math.radians(el_deg), math.radians(az_deg)), "XYZ").to_matrix().to_4x4()
        rings = []
        for u, rf in zip(rings_u, r_prof):
            rr = max(1e-5, rad * rf)
            rings.append([bm.verts.new(rot_m @ Vector((length * u, rr * math.cos(2.0 * math.pi * k / segs), rr * math.sin(2.0 * math.pi * k / segs)))) for k in range(segs)])
        for i in range(len(rings) - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    return _finish_mesh("VFX_Muzzle_Starburst", bm, mat, col, cast_shadow=False)


def _build_muzzle_flash_and_smoke(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    """Compact spiky molten amber-gold volumetric core + 8-petal starburst + wispy translucent cordite smoke."""
    tf = C.TOTAL_FRAMES
    flash = _loft_closed_x(
        "VFX_Muzzle_Flash", _mat(mats, "blast_fire_vol"), col,
        lambda u: 0.045 * u,
        lambda u, th: (
            (0.0038 + 0.0175 * math.sin(math.pi * u) * (1.0 - 0.28 * u))
            * (0.62 + 0.74 * (abs(math.cos(3.0 * th + 2.2 * u)) ** 2.2) + 0.34 * (abs(math.sin(2.5 * th - 3.0 * u)) ** 2.0))
        ),
        n_u=24, n_t=28, cast_shadow=False,
    )
    flash.location = (C.MUZZLE_X + 0.002, C.BORE_Y, C.BORE_Z)
    star = _build_starburst_mesh(col, _mat(mats, "starburst_petal", "spark_glow"))
    star.location = (C.MUZZLE_X + 0.001, C.BORE_Y, C.BORE_Z)

    flash_wins = [(max(1, f - 1), min(tf, f + (4 if f >= 750 else 7))) for f in _SHOT_FIRE_FRAMES]
    flash_kfs = sorted({f for a, b in flash_wins for f in range(a, b + 1)} | {1, tf})
    for f in flash_kfs:
        env = C.muzzle_flash(float(f))
        s = max(0.02, (1.05 if f >= 750 else 0.96) * env)
        _key(flash, f, rot=(1.15 * f, 0.0, 0.0), scale=(s, s * 0.95, s * 0.95))
        _key(star, f, rot=(1.37 * f, 0.0, 0.0), scale=(s * 1.06, s * 1.02, s * 1.02))
    for ob in (flash, star):
        SA.set_fcurve_interp(ob, interp="LINEAR", data_paths=("rotation_euler", "scale"))
        SA.keyframe_visibility(ob, flash_wins, total_frames=tf)

    smoke = _loft_closed_x(
        "VFX_Muzzle_Smoke", _mat(mats, "blast_smoke_vol"), col,
        lambda u: 0.064 * u,
        lambda u, th: (
            (0.0045 + 0.021 * math.sin(math.pi * u) * (0.68 + 0.42 * u))
            * (1.0 + 0.24 * math.sin(3.0 * th + 6.0 * u) + 0.14 * math.cos(4.0 * th - 8.0 * u))
        ),
        n_u=22, n_t=22, cast_shadow=False,
    )
    smoke_wins = [(37, 64), (503, 532), (641, 668), (762, 944)]
    smoke_kfs = sorted({f for a, b in smoke_wins for f in range(a, b + 1, 2)} | {b for _, b in smoke_wins} | {1, tf})
    for f in smoke_kfs:
        env, drift_z = 0.0, 0.0
        for f_fire in _SHOT_FIRE_FRAMES:
            dt = f - f_fire
            if 1 <= dt <= 28:
                u = dt / 28.0
                e = SA.smoothstep(0.0, 0.16, u) * (1.0 - SA.smoothstep(0.35, 1.0, u))
                if e > env:
                    env, drift_z = e, 0.016 * u
        sx, syz = max(0.08, 0.34 + 0.68 * env), max(0.08, 0.30 + 0.56 * env)
        _key(smoke, f, loc=(C.MUZZLE_X + 0.006 + 0.012 * env, C.BORE_Y, C.BORE_Z + drift_z), rot=(0.06 * f, 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, smoke_wins, total_frames=tf)
    return flash, star, smoke


def _make_fx_mesh(name: str, radius: float, stretch: tuple[float, float, float], mat: Any) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(stretch), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    return mesh


def _build_muzzle_sparks(col: Any, mats: dict[str, Any]) -> list[Any]:
    """28 sharp flying molten amber-gold spark streaks (20 muzzle cone + 8 port) + 10 drifting embers."""
    tf, burst_fs, sparks = C.TOTAL_FRAMES, [f for f in _SHOT_FIRE_FRAMES if f >= 750], []
    spark_mesh = _make_fx_mesh("VFX_Powder_Spark_Mesh", 0.00095, (11.5, 0.55, 0.55), _mat(mats, "spark_glow", "blast_fire_vol"))
    ember_mesh = _make_fx_mesh("VFX_Heat_Ember_Mesh", 0.00080, (1.45, 1.0, 1.0), _mat(mats, "ember_glow", "spark_glow"))
    for i in range(28):
        obj = bpy.data.objects.new(f"VFX_Muzzle_Spark_{i:02d}", spark_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        from_port = (i >= 20)
        ox, oy, oz = (C.EJECT_PORT_POS if from_port else (C.MUZZLE_X + 0.004, C.BORE_Y, C.BORE_Z))
        if from_port:
            j = i - 20
            az, el = math.radians(-115.0 + 58.0 * ((j * 5 + 1) % 8) / 7.0), math.radians(18.0 + 46.0 * ((j * 7 + 2) % 8) / 7.0)
            spd = 0.040 + 0.030 * ((j * 3) % 5) / 4.0
        else:
            az = math.radians(-32.0 + 64.0 * ((i * 7 + 3) % 20) / 19.0)
            el = math.radians(-42.0 + 84.0 * ((i * 11 + 5) % 20) / 19.0)
            spd = 0.046 + 0.044 * ((i * 5) % 7) / 6.0
        vx, vy, vz, rot_e = spd * math.cos(el) * math.cos(az), spd * math.cos(el) * math.sin(az), spd * math.sin(el), (0.0, -el, az)
        wins: list[tuple[int, int]] = []
        for bi, f_fire in enumerate(burst_fs):
            if (i >= 10) and ((bi + i) % 2 != 0):
                continue
            f0, f1 = f_fire + (1 if from_port else 0), min(tf, f_fire + (5 if from_port else 4))
            wins.append((f0, f1))
            for f in range(f0, f1 + 1):
                u = (f - f0) / 4.0
                sc = max(0.14, (1.30 - 0.72 * u) * (0.80 + 0.48 * ((i + bi) % 3) / 2.0))
                _key(obj, f, loc=(ox + vx * (0.14 + u), oy + vy * (0.14 + u), oz + vz * (0.14 + u) - 0.009 * u * u), rot=rot_e, scale=(sc * (1.10 if from_port else 1.35), sc, sc))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, wins, total_frames=tf)
        sparks.append(obj)

    for i in range(10):
        obj = bpy.data.objects.new(f"VFX_Heat_Ember_{i:02d}", ember_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", False
        col.objects.link(obj)
        from_port = (i < 6)
        ox, oy, oz = (C.EJECT_PORT_POS if from_port else (C.MUZZLE_X + 0.008, C.BORE_Y, C.BORE_Z + 0.003))
        vx = (-0.040 - 0.026 * (i % 4) / 3.0) if from_port else (0.040 + 0.032 * (i % 3) / 2.0)
        vy, vz, wins_e = -0.042 - 0.028 * ((i * 3) % 5) / 4.0, 0.046 + 0.034 * ((i * 5) % 6) / 5.0, []
        for bi in range(i % 3, len(burst_fs), 3):
            f0, dur = burst_fs[bi] + 2, 13 + (i % 5)
            f1 = min(tf, f0 + dur)
            wins_e.append((f0, f1))
            for f in range(f0, f1 + 1, 2):
                u = (f - f0) / float(dur)
                sc = max(0.08, math.sin(math.pi * SA.clamp(u, 0.0, 1.0)) * (0.9 + 0.35 * (i % 3) / 2.0))
                _key(obj, f, loc=(ox + vx * u + 0.005 * math.sin(6.5 * u + i), oy + vy * u, oz + vz * u - 0.011 * u * u), rot=(0.0, 0.0, 0.5 * f), scale=(sc, sc, sc))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, wins_e, total_frames=tf)
        sparks.append(obj)
    return sparks


def _build_muzzle_flash_light(col: Any) -> Any:
    """Bore-aligned subtle warm molten-amber POINT light (zero -Y dust-cover glare; 0W outside shots)."""
    tf = C.TOTAL_FRAMES
    ld = bpy.data.lights.new("VFX_Muzzle_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size = _IGNITION_RGB, 0.022
    if hasattr(ld, "specular_factor"):
        ld.specular_factor = 0.22
    lo = bpy.data.objects.new("VFX_Muzzle_Flash_Light", ld)
    lo.location = (C.MUZZLE_X + 0.032, 0.0, C.BORE_Z + 0.002)
    col.objects.link(lo)
    kfs = sorted({f for f_fire in _SHOT_FIRE_FRAMES for f in range(max(1, f_fire - 3), min(tf, f_fire + (5 if f_fire >= 750 else 9)) + 1)} | {1, tf})
    for f in kfs:
        ld.energy = (7.2 if f >= 750 else 4.5) * C.muzzle_flash(float(f))
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return lo


def build_hero_glockswitch_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 23 Blendkit 9mm casings fountain, 23 bullets, spiky starburst + wispy smoke, 28 spark streaks & light."""
    _ = local_roots
    casings, bullets = _build_casings_and_bullets(col, mats)
    flash, star, smoke = _build_muzzle_flash_and_smoke(col, mats)
    sparks, flash_light = _build_muzzle_sparks(col, mats), _build_muzzle_flash_light(col)
    return {
        "casings": casings, "bullets": bullets, "sparks": sparks, "muzzle_flash": flash, "muzzle_starburst": star,
        "muzzle_smoke": smoke, "muzzle_light": flash_light, "all_objects": [*casings, *bullets, *sparks, flash, star, smoke, flash_light],
    }
