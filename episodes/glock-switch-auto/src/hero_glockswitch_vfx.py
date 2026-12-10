"""hero_glockswitch_vfx.py — 7 Blendkit 9mm Casings, Spinning Bullets, Volumetric Flash & 60W Light (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import glockswitch_contract as C
import studio_animation as SA

_IGNITION_RGB = (1.0, 0.42, 0.05)  # Warm AgX amber-gold (ZERO salmon/pink blowout)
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
    for face in bm.faces:
        face.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), "XYZ"
    col.objects.link(obj)
    return obj


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 28, n_t: int = 26, cast_shadow: bool = False,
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
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow)


def _extract_centered_mesh(src_objs: list[Any], name: str, mats_list: list[Any], rot_euler: Euler) -> Any:
    """Bake real Blendkit mesh(es) into a single centered, smoothly shaded mesh datablock."""
    bm = bmesh.new()
    rot_m = rot_euler.to_matrix().to_4x4()
    all_pts = [o.matrix_world @ Vector(c) for o in src_objs for c in o.bound_box]
    center = Vector((
        0.5 * (min(p.x for p in all_pts) + max(p.x for p in all_pts)),
        0.5 * (min(p.y for p in all_pts) + max(p.y for p in all_pts)),
        0.5 * (min(p.z for p in all_pts) + max(p.z for p in all_pts)),
    ))
    for mi, src in enumerate(src_objs):
        bm_tmp = bmesh.new()
        bm_tmp.from_mesh(src.data)
        xf = rot_m @ Matrix.Translation(-center) @ src.matrix_world
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        for f in bm_tmp.faces:
            f.material_index = min(mi, max(0, len(mats_list) - 1))
            f.smooth = True
        vmap = [bm.verts.new(v.co) for v in bm_tmp.verts]
        for f in bm_tmp.faces:
            try:
                nf = bm.faces.new([vmap[v.index] for v in f.verts])
                nf.material_index, nf.smooth = f.material_index, True
            except ValueError:
                pass
        bm_tmp.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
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
        Euler((0.0, math.pi * 0.5, 0.0), "XYZ"),  # align mouth along +X before tumble
    )
    bullet_mesh = _extract_centered_mesh(
        [bul_obj], "Ammo_9mm_Bullet_Mesh",
        [_mat(mats, "copper_bullet")],
        Euler((0.0, math.pi * 0.5, 0.0), "XYZ"),  # align ogive tip cleanly along +X muzzle axis
    )

    for ch in list(ammo_root.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bpy.data.objects.remove(ammo_root, do_unlink=True)
    return casing_mesh, bullet_mesh


def _build_casings_and_bullets(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """7 airborne 9mm brass casings on exact `C.casing_arc_pose` + 7 spinning 9mm copper bullets."""
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    casing_mesh, bullet_mesh = _load_9mm_ammo_meshes(col, mats)

    casings: list[Any] = []
    for idx, seed in enumerate(_CASING_SEEDS):
        f0, dur = int(round(seed[0])), int(round(seed[1]))
        f1 = min(tf, f0 + dur)
        obj = bpy.data.objects.new(f"VFX_Casing_9mm_{idx:02d}", casing_mesh)
        obj.rotation_mode, obj.visible_shadow = "XYZ", True
        col.objects.link(obj)
        kfs = sorted(set(range(f0, f1 + 1, 2)) | {f0, min(f1, 882) if f0 <= 882 <= f1 else f0, f1})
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
        dur = 10 if idx < 3 else 8
        dist = 0.34 if idx < 3 else 0.42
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


def _build_muzzle_flash_and_smoke(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Watertight displaced volumetric muzzle flash (`blast_fire_vol`) + wispy smoke (`blast_smoke_vol`)."""
    tf = C.TOTAL_FRAMES
    flash = _loft_closed_x(
        "VFX_Muzzle_Flash", _mat(mats, "blast_fire_vol"), col,
        lambda u: 0.088 * u,
        lambda u, th: (
            (0.0042 + 0.0245 * math.sin(math.pi * u) * (1.0 - 0.22 * u))
            * (1.0 + 0.26 * math.sin(5.0 * th + 4.5 * u) + 0.14 * math.cos(3.0 * th - 7.0 * u))
        ),
        n_u=28, n_t=26, cast_shadow=False,
    )
    flash.location = (C.MUZZLE_X + 0.003, C.BORE_Y, C.BORE_Z)

    flash_wins = [(max(1, f - 1), min(tf, f + 8)) for f in _SHOT_FIRE_FRAMES]
    flash_kfs = sorted({f for a, b in flash_wins for f in range(a, b + 1)} | {1, tf})
    for f in flash_kfs:
        env = C.muzzle_flash(float(f))
        s = max(0.04, 1.12 * env)
        _key(flash, f, rot=(0.45 * f, 0.0, 0.0), scale=(s * 1.10, s, s))
    SA.set_fcurve_interp(flash, interp="LINEAR", data_paths=("rotation_euler", "scale"))
    SA.keyframe_visibility(flash, flash_wins, total_frames=tf)

    smoke = _loft_closed_x(
        "VFX_Muzzle_Smoke", _mat(mats, "blast_smoke_vol"), col,
        lambda u: 0.135 * u,
        lambda u, th: (
            (0.0065 + 0.036 * math.sin(math.pi * u) * (0.65 + 0.55 * u))
            * (1.0 + 0.20 * math.sin(3.0 * th + 6.0 * u) + 0.12 * math.cos(4.0 * th - 8.0 * u))
        ),
        n_u=26, n_t=24, cast_shadow=False,
    )
    smoke_wins = [(37, 68), (503, 536), (641, 672), (763, 926)]
    smoke_kfs = sorted({f for a, b in smoke_wins for f in range(a, b + 1, 2)} | {b for _, b in smoke_wins} | {1, tf})
    for f in smoke_kfs:
        env = 0.0
        drift_z = 0.0
        for f_fire in _SHOT_FIRE_FRAMES:
            dt = f - f_fire
            if 1 <= dt <= 32:
                u = dt / 32.0
                e = SA.smoothstep(0.0, 0.18, u) * (1.0 - SA.smoothstep(0.35, 1.0, u))
                if e > env:
                    env, drift_z = e, 0.018 * u
        sx = max(0.10, 0.38 + 0.85 * env)
        syz = max(0.10, 0.34 + 0.92 * env)
        _key(smoke, f, loc=(C.MUZZLE_X + 0.008 + 0.020 * env, C.BORE_Y, C.BORE_Z + drift_z), rot=(0.06 * f, 0.0, 0.0), scale=(sx, syz, syz))
    SA.set_fcurve_interp(smoke, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(smoke, smoke_wins, total_frames=tf)
    return flash, smoke


def _build_muzzle_flash_light(col: Any) -> Any:
    """Focused 60W warm amber POINT light synced strictly to `C.muzzle_flash(f)` across all 7 shots."""
    tf = C.TOTAL_FRAMES
    ld = bpy.data.lights.new("VFX_Muzzle_Flash_Light", type="POINT")
    ld.color, ld.shadow_soft_size = _IGNITION_RGB, 0.014
    lo = bpy.data.objects.new("VFX_Muzzle_Flash_Light", ld)
    lo.location = (C.MUZZLE_X + 0.022, -0.012, 0.004)
    col.objects.link(lo)

    kfs = sorted({f for f_fire in _SHOT_FIRE_FRAMES for f in range(max(1, f_fire - 2), min(tf, f_fire + 10) + 1)} | {1, tf})
    for f in kfs:
        ld.energy = 60.0 * C.muzzle_flash(float(f))
        ld.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(ld, interp="LINEAR", data_paths=("energy",))
    return lo


def build_hero_glockswitch_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build 7 Blendkit 9mm casings, 7 spinning bullets, volumetric muzzle flash/smoke & 60W amber light."""
    _ = local_roots
    casings, bullets = _build_casings_and_bullets(col, mats)
    flash, smoke = _build_muzzle_flash_and_smoke(col, mats)
    flash_light = _build_muzzle_flash_light(col)
    return {
        "casings": casings, "bullets": bullets,
        "muzzle_flash": flash, "muzzle_smoke": smoke, "muzzle_light": flash_light,
        "all_objects": [*casings, *bullets, flash, smoke, flash_light],
    }
