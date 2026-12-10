"""hero_cornershot_vfx.py — CornerShot 60° Laser Beam, Blendkit 9mm Bullet/Casing & Volumetric Muzzle Flash (<= 330 lines)."""
from __future__ import annotations

import math
from typing import Any, Callable

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cornershot_contract as C
import studio_animation as SA

_RIFLING_TWIST_M = 0.250
_LASER_LEN_M = 2.20
_AMBER_FLASH_RGB = (1.0, 0.42, 0.06)
_EMERALD_OPTIC_RGB = (0.12, 1.0, 0.48)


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


def _loft_closed_x(
    name: str, mat: Any, col: Any, x_fn: Callable[[float], float], r_fn: Callable[[float, float], float],
    n_u: int = 32, n_t: int = 28, rot_mode: str = "XYZ", cast_shadow: bool = False,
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
    return _finish_mesh(name, bm, mat, col, cast_shadow=cast_shadow, rot_mode=rot_mode)


def _front_world_recoil(lx: float, ly: float, lz: float, f: float) -> tuple[float, float, float]:
    wx, wy, wz = C.front_local_to_world(lx, ly, lz, f)
    return (wx + C.chassis_recoil_x(f), wy, wz)


def _build_tactical_laser(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Glowing emerald targeting beam projecting from LASER_EMITTER_LOCAL along 60°-rotated carriage (f>=210)."""
    tf = C.TOTAL_FRAMES
    beam_mat = _mat(mats, "laser_beam", "optic_lens")
    beam = _loft_closed_x(
        "VFX_Laser_Beam", beam_mat, col,
        lambda u: _LASER_LEN_M * u,
        lambda u, _th: SA.lerp(0.0013, 0.0024, u) * math.sin(0.5 * math.pi * min(1.0, u / 0.02)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.02)),
        n_u=28, n_t=20, rot_mode="XYZ", cast_shadow=False,
    )
    core = _loft_closed_x(
        "VFX_Laser_Core", _mat(mats, "optic_lens", "laser_beam"), col,
        lambda u: _LASER_LEN_M * u,
        lambda u, _th: 0.00055 * math.sin(0.5 * math.pi * min(1.0, u / 0.015)) * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.015)),
        n_u=20, n_t=16, rot_mode="XYZ", cast_shadow=False,
    )
    kfs = sorted(set(range(208, tf + 1, 6)) | set(range(208, 232, 2)) | set(range(754, 856, 2)) | {208, 210, 224, tf})
    for obj in (beam, core):
        for f in kfs:
            ff = float(f)
            loc = _front_world_recoil(*C.LASER_EMITTER_LOCAL, ff)
            h_rad = math.radians(C.hinge_angle_deg(ff))
            ext = SA.smoothstep(210.0, 226.0, ff)
            rad_pulse = 0.90 + 0.10 * C.video_feed_pulse(ff)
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
            cas_obj = _finish_mesh(
                "VFX_Casing_9mm", bm_c,
                (_mat(mats, "brass_casing"), _mat(mats, "linkage_chrome", "brass_casing")),
                col, cast_shadow=True, rot_mode="XYZ",
            )
        for tmp in [*list(aroot.children_recursive), aroot]:
            mdata = tmp.data if tmp.type == "MESH" else None
            bpy.data.objects.remove(tmp, do_unlink=True)
            if mdata is not None and mdata.users == 0:
                bpy.data.meshes.remove(mdata)
    except Exception:
        pass

    if bul_obj is None:
        bul_obj = _loft_closed_x(
            "VFX_Bullet_9mm", _mat(mats, "copper_bullet"), col,
            lambda u: -0.0070 + 0.0150 * u,
            lambda u, _th: 0.0045 * (1.0 if u < 0.52 else math.cos(0.5 * math.pi * (u - 0.52) / 0.48)),
            n_u=24, n_t=36, rot_mode="XYZ", cast_shadow=True,
        )
    if cas_obj is None:
        cas_obj = _loft_closed_x(
            "VFX_Casing_9mm", _mat(mats, "brass_casing"), col,
            lambda u: -0.0095 + 0.0191 * u,
            lambda u, _th: 0.00495 if u < 0.08 else (0.0044 if u < 0.16 else SA.lerp(0.00495, 0.0048, u)),
            n_u=24, n_t=36, rot_mode="XYZ", cast_shadow=True,
        )
    return bul_obj, cas_obj


def _animate_9mm_ballistics(bul: Any, cas: Any) -> None:
    """Spinning 9mm copper bullet along C.bullet_world_pos(f) & tumbling brass casing along C.casing_eject_pose(f)."""
    tf = C.TOTAL_FRAMES
    p_start = Vector(C.bullet_world_pos(756.0))
    for f in sorted(set(range(754, tf + 1, 3)) | set(range(754, 816, 1)) | {754, 756, 792, tf}):
        ff = float(f)
        loc = C.bullet_world_pos(ff)
        travel = max(0.0, (Vector(loc) - p_start).length)
        spin_x = travel * (2.0 * math.pi / _RIFLING_TWIST_M)
        h_rad = math.radians(C.hinge_angle_deg(ff))
        _key(bul, f, loc=loc, rot=(spin_x, 0.0, h_rad))
    SA.set_fcurve_interp(bul, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(bul, [(755, tf)], total_frames=tf)

    prev_e: tuple[float, float, float] | None = None
    for f in sorted(set(range(772, 938, 2)) | {772, 774, 785, 810, 935, 937}):
        _, loc, rot = C.casing_eject_pose(float(f))
        prev_e = SA.unwrap_euler_xyz(rot, prev_e)
        _key(cas, f, loc=loc, rot=prev_e)
    SA.set_fcurve_interp(cas, interp="LINEAR", data_paths=("location", "rotation_euler"))
    SA.keyframe_visibility(cas, [(774, 935)], total_frames=tf)


def _build_muzzle_flash_and_lights(col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    """Watertight volumetric muzzle flash strictly along +X barrel axis + port puff + 60W amber muzzle light."""
    tf = C.TOTAL_FRAMES
    fire_mat = _mat(mats, "blast_fire_vol")

    # Watertight organic displaced muzzle flame spear centered at (GLOCK_MUZZLE_LX + 0.035, 0, 0) along +X (pitch=0°)
    muzzle_flash = _loft_closed_x(
        "VFX_Muzzle_Flash", fire_mat, col,
        lambda u: -0.032 + 0.165 * u,
        lambda u, th: (
            (0.0055 + 0.031 * math.sin(math.pi * (u ** 0.56)))
            * (1.0 + 0.42 * math.sin(5.0 * th + 6.5 * u) + 0.26 * math.cos(3.0 * th - 9.0 * u) + 0.14 * math.sin(7.0 * th + 13.0 * u))
            * math.sin(0.5 * math.pi * min(1.0, u / 0.06))
            * math.sin(0.5 * math.pi * min(1.0, (1.0 - u) / 0.14))
        ),
        n_u=38, n_t=32, rot_mode="XYZ", cast_shadow=False,
    )
    # Compact ejection-port gas puff as slide opens (f=760..784)
    port_puff = _loft_closed_x(
        "VFX_Port_Flash", fire_mat, col,
        lambda u: -0.008 + 0.034 * u,
        lambda u, th: 0.011 * math.sin(math.pi * u) * (1.0 + 0.22 * math.sin(4.0 * th + 6.0 * u)),
        n_u=20, n_t=20, rot_mode="XYZ", cast_shadow=False,
    )

    kfs_f = sorted(set(range(754, 801, 1)))
    for f in kfs_f:
        ff = float(f)
        env = C.muzzle_flash_intensity(ff)
        h_rad = math.radians(C.hinge_angle_deg(ff))
        m_loc = _front_world_recoil(C.GLOCK_MUZZLE_LX + 0.035, 0.0, 0.0, ff)
        sx = max(0.04, 0.20 + 0.96 * env)
        syz = max(0.04, 0.16 + 0.92 * env * (1.0 + 0.06 * math.sin(0.85 * (f - 756))))
        # XYZ Euler applies Rx(roll) first around local +X jet axis, Ry(0)=level pitch, Rz(h_rad)=60° bore yaw
        _key(muzzle_flash, f, loc=m_loc, rot=(0.24 * (f - 756), 0.0, h_rad), scale=(sx, syz, syz))

        p_env = SA.smoothstep(760.0, 766.0, ff) * (1.0 - SA.smoothstep(768.0, 784.0, ff))
        p_loc = _front_world_recoil(C.GLOCK_EJECT_LOCAL[0], C.GLOCK_EJECT_LOCAL[1] - 0.008, C.GLOCK_EJECT_LOCAL[2] + 0.004, ff)
        ps = max(0.03, 0.10 + 0.90 * p_env)
        _key(port_puff, f, loc=p_loc, rot=(0.18 * (f - 760), 0.0, h_rad - math.pi * 0.5), scale=(ps, ps, ps))

    SA.set_fcurve_interp(muzzle_flash, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(muzzle_flash, [(756, 798)], total_frames=tf)
    SA.set_fcurve_interp(port_puff, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
    SA.keyframe_visibility(port_puff, [(760, 784)], total_frames=tf)

    # Focused 60 W warm amber muzzle POINT light
    ld_m = bpy.data.lights.new("VFX_Muzzle_Flash_Light", type="POINT")
    ld_m.color, ld_m.shadow_soft_size = _AMBER_FLASH_RGB, 0.018
    lo_m = bpy.data.objects.new("VFX_Muzzle_Flash_Light", ld_m)
    col.objects.link(lo_m)
    for f in sorted(set(range(754, 801, 2)) | {1, 755, 756, 764, 774, 798, 799, tf}):
        ff = float(f)
        lo_m.location = _front_world_recoil(C.GLOCK_MUZZLE_LX + 0.035, -0.014, 0.006, ff)
        lo_m.keyframe_insert("location", frame=f)
        ld_m.energy = 60.0 * C.muzzle_flash_intensity(ff)
        ld_m.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_m, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_m, interp="LINEAR", data_paths=("energy",))

    # Subtle emerald micro-glint POINT light at the front optic lens during Beat 2 acquisition
    ld_o = bpy.data.lights.new("VFX_Optic_Glow_Light", type="POINT")
    ld_o.color, ld_o.shadow_soft_size = _EMERALD_OPTIC_RGB, 0.012
    lo_o = bpy.data.objects.new("VFX_Optic_Glow_Light", ld_o)
    col.objects.link(lo_o)
    for f in sorted(set(range(1, tf + 1, 12)) | {1, 210, 240, 340, 480, 756, tf}):
        ff = float(f)
        lo_o.location = _front_world_recoil(C.OPTIC_LENS_LOCAL[0] + 0.018, 0.0, C.OPTIC_LENS_LOCAL[2], ff)
        lo_o.keyframe_insert("location", frame=f)
        ld_o.energy = 3.5 * C.video_feed_pulse(ff)
        ld_o.keyframe_insert("energy", frame=f)
    SA.set_fcurve_interp(lo_o, interp="LINEAR", data_paths=("location",))
    SA.set_fcurve_interp(ld_o, interp="LINEAR", data_paths=("energy",))
    return muzzle_flash, port_puff, lo_m, lo_o


def build_hero_cornershot_vfx(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build & keyframe emerald tactical laser, spinning 9mm bullet, tumbling brass casing, muzzle flash & 60W amber light."""
    _ = local_roots  # Contract world-space poses remain synced with Hero_CornerShot_Root recoil & 60° hinge
    laser_beam, laser_core = _build_tactical_laser(col, mats)
    bullet, casing = _load_or_lathe_9mm_ammo(col, mats)
    _animate_9mm_ballistics(bullet, casing)
    muzzle_flash, port_puff, muzzle_light, optic_light = _build_muzzle_flash_and_lights(col, mats)
    return {
        "laser_beam": laser_beam, "laser_core": laser_core,
        "bullet": bullet, "casing": casing,
        "muzzle_flash": muzzle_flash, "port_puff": port_puff,
        "muzzle_light": muzzle_light, "optic_light": optic_light,
        "all_objects": [laser_beam, laser_core, bullet, casing, muzzle_flash, port_puff, muzzle_light, optic_light],
    }
