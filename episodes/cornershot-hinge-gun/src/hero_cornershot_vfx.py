"""hero_cornershot_vfx.py — CornerShot 60° Emerald Laser, Blendkit 9mm Ballistics, Explosive AgX Muzzle Starburst & Sparks (<= 345 lines)."""
from __future__ import annotations

import math
import random
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cornershot_contract as C
import studio_animation as SA

_RIFLING_TWIST_M = 0.250
_LASER_LEN_M = 2.60
_AMBER_FLASH_RGB = (1.0, 0.48, 0.07)
_EMERALD_OPTIC_RGB = (0.10, 1.0, 0.44)


def _mat(mats: dict[str, Any], key: str, fallback: str = "blast_fire_vol") -> Any:
    return mats.get(key) or mats.get(fallback)


def _finish_mesh(
    name: str, bm: Any, mats_in: Any, col: Any, cast_shadow: bool = False, rot_mode: str = "XYZ",
) -> Any:
    """Finalize BMesh appending ALL materials BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.visible_shadow, obj.rotation_mode = bool(cast_shadow), rot_mode
    col.objects.link(obj)
    return obj


def _key(obj: Any, frame: int, loc: Any = None, rot: Any = None, scale: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", scale)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=frame)


def _add_loft_x(
    bm: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 32, n_t: int = 28, xform: Matrix | None = None,
) -> None:
    """Append a watertight closed manifold revolved/sculpted along local +X into `bm`."""
    xf = xform if xform is not None else Matrix.Identity(4)
    rings: list[list[Any]] = []
    for i in range(1, n_u):
        u = i / float(n_u)
        x = x_fn(u)
        rings.append([
            bm.verts.new(xf @ Vector((
                x, max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.cos(2.0 * math.pi * j / n_t),
                max(1e-5, r_fn(u, 2.0 * math.pi * j / n_t)) * math.sin(2.0 * math.pi * j / n_t),
            ))) for j in range(n_t)
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).smooth = True
    for u_cap, ring, is_end in ((0.0, rings[0], False), (1.0, rings[-1], True)):
        pole = bm.verts.new(xf @ Vector((x_fn(u_cap), 0.0, 0.0)))
        for j in range(n_t):
            jn = (j + 1) % n_t
            bm.faces.new((ring[j], ring[jn], pole) if is_end else (pole, ring[jn], ring[j])).smooth = True


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 32, n_t: int = 28, rot_mode: str = "XYZ", cast_shadow: bool = False,
) -> Any:
    bm = bmesh.new()
    _add_loft_x(bm, x_fn, r_fn, n_u=n_u, n_t=n_t)
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow, rot_mode=rot_mode)


def _front_world_recoil(lx: float, ly: float, lz: float, f: float) -> tuple[float, float, float]:
    wx, wy, wz = C.front_local_to_world(lx, ly, lz, f)
    return (wx + C.chassis_recoil_x(f), wy, wz)


def _build_tactical_laser(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Razor-sharp glowing emerald targeting laser beam from LASER_EMITTER_LOCAL along 60° carriage (f>=210)."""
    tf = C.TOTAL_FRAMES
    beam = _loft_closed_x(
        "VFX_Laser_Beam", _mat(mats, "laser_beam", "optic_lens"), col,
        lambda u: _LASER_LEN_M * u,
        lambda u, _th: SA.lerp(0.0016, 0.0028, u) * math.sin(0.5 * math.pi * min(1.0, u / 0.015)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.02)),
        n_u=28, n_t=20, rot_mode="XYZ", cast_shadow=False,
    )
    core = _loft_closed_x(
        "VFX_Laser_Core", _mat(mats, "optic_lens", "laser_beam"), col,
        lambda u: _LASER_LEN_M * u,
        lambda u, _th: 0.00070 * math.sin(0.5 * math.pi * min(1.0, u / 0.012)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.015)),
        n_u=20, n_t=16, rot_mode="XYZ", cast_shadow=False,
    )
    kfs = sorted(set(range(208, tf + 1, 6)) | set(range(208, 232, 2)) | set(range(754, 856, 2)) | {208, 210, 224, tf})
    for obj in (beam, core):
        for f in kfs:
            ff = float(f)
            loc = _front_world_recoil(*C.LASER_EMITTER_LOCAL, ff)
            h_rad = math.radians(C.hinge_angle_deg(ff))
            ext = SA.smoothstep(210.0, 226.0, ff)
            rad_pulse = 0.92 + 0.08 * C.video_feed_pulse(ff)
            _key(obj, f, loc=loc, rot=(0.0, 0.0, h_rad), scale=(max(0.01, ext), rad_pulse, rad_pulse))
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [(210, tf)], total_frames=tf)
    return beam, core


def _copy_blendkit_mesh(src_obj: Any, dst_bm: Any, xform: Matrix, mat_idx: int) -> None:
    tmp = bmesh.new()
    tmp.from_mesh(src_obj.data)
    vmap: dict[int, Any] = {}
    for f in tmp.faces:
        nvs = []
        for v in f.verts:
            nv = vmap.get(v.index)
            if nv is None:
                nv = dst_bm.verts.new(xform @ (src_obj.matrix_world @ v.co))
                vmap[v.index] = nv
            nvs.append(nv)
        try:
            nf = dst_bm.faces.new(nvs)
            nf.material_index, nf.smooth = mat_idx, True
        except ValueError:
            pass
    tmp.free()


def _load_or_lathe_9mm_ammo(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Load real Blendkit 9mm Parabellum bullet + brass casing (oriented nose-forward along +X)."""
    rot_z_to_x = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    bul_obj: Any = None
    cas_obj: Any = None
    try:
        aroot = cc0.load_blendkit_model(C.ASSET_IDS["ammo_blendkit_id"], root_name="Ammo9mm_BK_Tmp", collection=col, ground_z0=False)
        bpy.context.view_layer.update()
        by_name = {o.name.lower().split(".")[0]: o for o in aroot.children_recursive if o.type == "MESH"}
        if "bullet" in by_name:
            bm_b = bmesh.new()
            _copy_blendkit_mesh(by_name["bullet"], bm_b, rot_z_to_x @ Matrix.Translation((0.0, 0.0, -0.0078)), 0)
            bul_obj = _finish_mesh("VFX_Bullet_9mm", bm_b, _mat(mats, "copper_bullet"), col, cast_shadow=True, rot_mode="XYZ")
        if "casing" in by_name:
            bm_c = bmesh.new()
            _copy_blendkit_mesh(by_name["casing"], bm_c, rot_z_to_x @ Matrix.Translation((0.0, 0.0, 0.0052)), 0)
            if "primer" in by_name:
                _copy_blendkit_mesh(by_name["primer"], bm_c, rot_z_to_x @ Matrix.Translation((0.0, 0.0, 0.0052)), 1)
            cas_obj = _finish_mesh("VFX_Casing_9mm", bm_c, (_mat(mats, "brass_casing"), _mat(mats, "linkage_chrome", "brass_casing")), col, cast_shadow=True, rot_mode="XYZ")
        for tmp in [*list(aroot.children_recursive), aroot]:
            mdata = tmp.data if tmp.type == "MESH" else None
            bpy.data.objects.remove(tmp, do_unlink=True)
            if mdata is not None and mdata.users == 0:
                bpy.data.meshes.remove(mdata)
    except Exception:
        pass

    if bul_obj is None:
        bul_obj = _loft_closed_x("VFX_Bullet_9mm", _mat(mats, "copper_bullet"), col, lambda u: -0.0070 + 0.0150 * u,
                                 lambda u, _th: 0.0045 * (1.0 if u < 0.52 else math.cos(0.5 * math.pi * (u - 0.52) / 0.48)), n_u=24, n_t=36, cast_shadow=True)
    if cas_obj is None:
        cas_obj = _loft_closed_x("VFX_Casing_9mm", _mat(mats, "brass_casing"), col, lambda u: -0.0095 + 0.0191 * u,
                                 lambda u, _th: 0.00495 if u < 0.08 else (0.0044 if u < 0.16 else SA.lerp(0.00495, 0.0048, u)), n_u=24, n_t=36, cast_shadow=True)
    return bul_obj, cas_obj


def _animate_9mm_ballistics(bul: Any, cas: Any) -> None:
    """Spinning 9mm copper bullet along C.bullet_world_pos(f) & tumbling brass casing along C.casing_eject_pose(f)."""
    tf = C.TOTAL_FRAMES
    p_start = Vector(C.bullet_world_pos(756.0))
    for f in sorted(set(range(754, tf + 1, 3)) | set(range(754, 816, 1)) | {754, 756, 792, tf}):
        ff = float(f)
        loc = C.bullet_world_pos(ff)
        travel = max(0.0, (Vector(loc) - p_start).length)
        _key(bul, f, loc=loc, rot=(travel * (2.0 * math.pi / _RIFLING_TWIST_M), 0.0, math.radians(C.hinge_angle_deg(ff))))
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bul, [(755, tf)], total_frames=tf)

    prev_e: tuple[float, float, float] | None = None
    for f in sorted(set(range(772, 938, 2)) | {772, 774, 785, 810, 935, 937}):
        _, loc, rot = C.casing_eject_pose(float(f))
        prev_e = SA.unwrap_euler_xyz(rot, prev_e)
        _key(cas, f, loc=loc, rot=prev_e)
    SA.set_fcurve_interp(cas, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(cas, [(774, 935)], total_frames=tf)


def _build_starburst_mesh(col: Any, mat: Any) -> Any:
    """Multi-lobe explosive AgX molten amber-gold radial muzzle starburst + forward supersonic flame spear."""
    bm = bmesh.new()
    # Main jagged supersonic forward jet spear (0.195m along +X)
    _add_loft_x(
        bm, lambda u: -0.008 + 0.198 * u,
        lambda u, th: (
            (0.007 + 0.036 * math.sin(math.pi * (u ** 0.52)))
            * (1.0 + 0.48 * math.cos(5.0 * th + 3.2 * u) + 0.24 * math.sin(3.0 * th - 7.0 * u))
            * math.sin(0.5 * math.pi * min(1.0, u / 0.05))
            * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.18))
        ),
        n_u=34, n_t=32,
    )
    # 5 radial explosive compensator starburst flame spikes fanning out from muzzle crown
    for k in range(5):
        roll = k * (2.0 * math.pi / 5.0) + 0.35
        sp_len = 0.095 if (k % 2 == 0) else 0.072
        xf = Matrix.Translation((0.012, 0.0, 0.0)) @ Matrix.Rotation(roll, 4, "X") @ Matrix.Rotation(math.radians(-68.0), 4, "Y")
        _add_loft_x(
            bm, lambda u, L=sp_len: L * u,
            lambda u, th: (0.004 + 0.019 * math.sin(math.pi * (u ** 0.58))) * (1.0 + 0.35 * math.sin(4.0 * th + 5.0 * u)) * math.sin(0.5 * math.pi * min(1.0, u / 0.08)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.20)),
            n_u=18, n_t=16, xform=xf,
        )
    return _finish_mesh("VFX_Muzzle_Starburst", bm, mat, col, cast_shadow=False, rot_mode="XYZ")


def _build_muzzle_sparks(col: Any, mat: Any) -> Any:
    """28 high-velocity stretched incandescent molten gold-amber spark streaks bursting forward & near corner."""
    tf = C.TOTAL_FRAMES
    rng, bm = random.Random(7601), bmesh.new()
    for i in range(28):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spread = rng.uniform(0.10, 0.68) if i < 22 else rng.uniform(0.75, 1.35)
        dist = rng.uniform(0.045, 0.260)
        slen = rng.uniform(0.014, 0.036)
        srad = rng.uniform(0.0009, 0.0020)
        dx = math.cos(spread)
        dy, dz = math.sin(spread) * math.cos(ang), math.sin(spread) * math.sin(ang)
        dvec = Vector((dx, dy, dz)).normalized()
        q = Vector((1.0, 0.0, 0.0)).rotation_difference(dvec)
        xf = Matrix.Translation(dvec * dist) @ q.to_matrix().to_4x4()
        _add_loft_x(bm, lambda u, L=slen: (u - 0.5) * L, lambda u, _th, R=srad: R * math.sin(math.pi * u), n_u=6, n_t=8, xform=xf)
    sparks = _finish_mesh("VFX_Muzzle_Sparks", bm, mat, col, cast_shadow=False, rot_mode="XYZ")

    for f in range(754, 804):
        ff = float(f)
        dt = max(0.0, (ff - 756.0) / 40.0)
        h_rad = math.radians(C.hinge_angle_deg(ff))
        m_loc = _front_world_recoil(C.GLOCK_MUZZLE_LX + 0.012, 0.0, -0.018 * dt * dt, ff)
        sc = max(0.05, 0.35 + 1.45 * dt)
        _key(sparks, f, loc=m_loc, rot=(0.06 * (f - 756), 0.0, h_rad), scale=(sc, sc, sc))
    SA.set_fcurve_interp(sparks, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(sparks, [(756, 798)], total_frames=tf)
    return sparks


def _build_muzzle_flash_and_lights(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any, Any, Any]:
    """Explosive AgX starburst + volumetric flame plume + sparks + ejection port flash + 145W amber muzzle light."""
    tf = C.TOTAL_FRAMES
    fire_mat, core_mat = _mat(mats, "blast_fire_vol"), _mat(mats, "muzzle_core", "blast_fire_vol")

    starburst = _build_starburst_mesh(col, core_mat)
    muzzle_flash = _loft_closed_x(
        "VFX_Muzzle_Flash", fire_mat, col,
        lambda u: -0.025 + 0.225 * u,
        lambda u, th: (
            (0.008 + 0.048 * math.sin(math.pi * (u ** 0.56)))
            * (1.0 + 0.44 * math.sin(5.0 * th + 6.5 * u) + 0.26 * math.cos(3.0 * th - 9.0 * u))
            * math.sin(0.5 * math.pi * min(1.0, u / 0.06))
            * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
        ),
        n_u=36, n_t=32, rot_mode="XYZ", cast_shadow=False,
    )
    port_puff = _loft_closed_x(
        "VFX_Port_Flash", core_mat, col,
        lambda u: -0.006 + 0.042 * u,
        lambda u, th: 0.015 * math.sin(math.pi * u) * (1.0 + 0.30 * math.sin(4.0 * th + 6.0 * u)),
        n_u=18, n_t=18, rot_mode="XYZ", cast_shadow=False,
    )
    sparks = _build_muzzle_sparks(col, _mat(mats, "muzzle_spark", "muzzle_core"))

    for f in range(754, 801):
        ff = float(f)
        env = C.muzzle_flash_intensity(ff)
        h_rad = math.radians(C.hinge_angle_deg(ff))
        m_loc = _front_world_recoil(C.GLOCK_MUZZLE_LX + 0.008, 0.0, 0.0, ff)
        sx = max(0.05, 0.25 + 1.05 * env)
        syz = max(0.05, 0.20 + 0.98 * env * (1.0 + 0.08 * math.sin(0.95 * (f - 756))))
        _key(starburst, f, loc=m_loc, rot=(0.32 * (f - 756), 0.0, h_rad), scale=(sx, syz, syz))
        _key(muzzle_flash, f, loc=_front_world_recoil(C.GLOCK_MUZZLE_LX + 0.028, 0.0, 0.0, ff), rot=(0.22 * (f - 756), 0.0, h_rad), scale=(sx, syz, syz))

        p_env = SA.smoothstep(760.0, 765.0, ff) * (1.0 - SA.smoothstep(768.0, 784.0, ff))
        p_loc = _front_world_recoil(C.GLOCK_EJECT_LOCAL[0], C.GLOCK_EJECT_LOCAL[1] - 0.006, C.GLOCK_EJECT_LOCAL[2] + 0.004, ff)
        ps = max(0.03, 0.12 + 0.95 * p_env)
        _key(port_puff, f, loc=p_loc, rot=(0.20 * (f - 760), 0.0, h_rad - math.pi * 0.5), scale=(ps, ps, ps))

    for obj, win in ((starburst, (756, 792)), (muzzle_flash, (756, 798)), (port_puff, (760, 784))):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
        SA.keyframe_visibility(obj, [win], total_frames=tf)

    # Focused 145 W explosive molten amber-gold muzzle POINT light
    ld_m = bpy.data.lights.new("VFX_Muzzle_Flash_Light", type="POINT")
    ld_m.color, ld_m.shadow_soft_size = _AMBER_FLASH_RGB, 0.022
    lo_m = bpy.data.objects.new("VFX_Muzzle_Flash_Light", ld_m)
    col.objects.link(lo_m)
    for f in sorted(set(range(754, 801, 2)) | {1, 755, 756, 764, 774, 798, 799, tf}):
        ff = float(f)
        lo_m.location = _front_world_recoil(C.GLOCK_MUZZLE_LX + 0.038, -0.014, 0.008, ff)
        lo_m.keyframe_insert("location", frame=f)
        ld_m.energy = 145.0 * C.muzzle_flash_intensity(ff)
        ld_m.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_m, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_m, interp="LINEAR", data_paths=("energy",))

    # Emerald micro-glint POINT light at the front optic lens during Beat 2 acquisition
    ld_o = bpy.data.lights.new("VFX_Optic_Glow_Light", type="POINT")
    ld_o.color, ld_o.shadow_soft_size = _EMERALD_OPTIC_RGB, 0.012
    lo_o = bpy.data.objects.new("VFX_Optic_Glow_Light", ld_o)
    col.objects.link(lo_o)
    for f in sorted(set(range(1, tf + 1, 12)) | {1, 210, 240, 340, 480, 756, tf}):
        ff = float(f)
        lo_o.location = _front_world_recoil(C.OPTIC_LENS_LOCAL[0] + 0.018, 0.0, C.OPTIC_LENS_LOCAL[2], ff)
        lo_o.keyframe_insert("location", frame=f)
        ld_o.energy = 4.2 * C.video_feed_pulse(ff)
        ld_o.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_o, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_o, interp="LINEAR", data_paths=("energy",))
    return starburst, muzzle_flash, port_puff, sparks, lo_m, lo_o


def build_hero_cornershot_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe emerald tactical laser, spinning 9mm bullet, brass casing, starburst flash & sparks."""
    _ = local_roots
    laser_beam, laser_core = _build_tactical_laser(col, mats)
    bullet, casing = _load_or_lathe_9mm_ammo(col, mats)
    _animate_9mm_ballistics(bullet, casing)
    starburst, muzzle_flash, port_puff, sparks, muzzle_light, optic_light = _build_muzzle_flash_and_lights(col, mats)
    return {
        "laser_beam": laser_beam, "laser_core": laser_core,
        "bullet": bullet, "casing": casing,
        "muzzle_starburst": starburst, "muzzle_flash": muzzle_flash, "port_puff": port_puff, "sparks": sparks,
        "muzzle_light": muzzle_light, "optic_light": optic_light,
        "all_objects": [laser_beam, laser_core, bullet, casing, starburst, muzzle_flash, port_puff, sparks, muzzle_light, optic_light],
    }
