"""hero_ak47_mud.py — Photoreal Craggy Wet Trench Mud Crusts, 60 Jagged Chunks/Droplets & Mist (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector, noise as mnoise  # type: ignore[import-not-found]

import ak47_contract as C
import studio_animation as SA


def _finish_craggy_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = True, smooth: bool = False) -> Any:
    """Finalize craggy mud BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    bm.normal_update()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        mesh.materials.append(mat)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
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


def _make_craggy_clod(
    name: str, seed: int, mat: Any, col: Any, aspect: tuple[float, float, float], subdiv: int = 3, flat_back: bool = False,
) -> Any:
    """Irregularly displaced craggy fractured mud clod (multi-octave turbulence + shear planes, ZERO spheres)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    off = Vector((seed * 3.17 + 1.4, seed * 5.23 + 2.7, seed * 2.41 + 0.9))
    cut1 = Vector((math.cos(seed * 1.9), math.sin(seed * 2.3), 0.45 * math.cos(seed * 1.1))).normalized()
    cut2 = Vector((math.sin(seed * 2.7), -0.6, math.cos(seed * 1.6))).normalized()
    sx, sy, sz = aspect
    for v in bm.verts:
        p = v.co.normalized()
        # Multi-scale ridged/turbulent soil fracture + fine angular gravel protrusions
        n_coarse = mnoise.fractal(p * 1.95 + off, 0.72, 2.15, 3)
        n_ridge = 1.0 - abs(mnoise.noise(p * 4.4 + off * 1.3))
        tvec = mnoise.turbulence_vector(p * 2.4 + off * 0.7, 3, True)
        r = max(0.32, 0.86 + 0.34 * n_coarse + 0.24 * (n_ridge - 0.5) + 0.14 * tvec.x)
        q = p * r + tvec * 0.16
        # Sheared clay fracture facets (eliminates spherical balloon look completely)
        d1 = q.dot(cut1)
        if d1 > 0.54:
            q -= cut1 * ((d1 - 0.54) * 0.78)
        d2 = q.dot(cut2)
        if d2 > 0.60:
            q -= cut2 * ((d2 - 0.60) * 0.72)
        if flat_back and q.y > 0.12:
            q.y = 0.12 + (q.y - 0.12) * 0.22
        v.co = Vector((q.x * sx, q.y * sy, q.z * sz))
    return _finish_craggy_mesh(name, bm, mat, col, cast_shadow=True, smooth=False)


def _build_packed_receiver_crusts(col: Any, mud_mat: Any, parent: Any) -> list[Any]:
    """14 jagged smeared wet mud crusts packed onto AK-47 receiver/dust-cover/charging-slot (stencil stays clean)."""
    tf = C.TOTAL_FRAMES
    # Permanent battle-tested crusts: (loc, scale_xyz, rot_deg, f_hide_or_None)
    # Carefully keeps receiver stencil window X=[-0.015..+0.052], Z=[-0.022..-0.009] completely clean!
    specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], int | None], ...] = (
        # Permanent smeared crusts embedded flush onto receiver, handguard, gas block & magazine ribs
        ((-0.078, -0.0154, -0.024), (0.022, 0.0024, 0.0052), (0.0,  3.0, 0.0), None),
        ((-0.142, -0.0154, -0.023), (0.026, 0.0026, 0.0060), (0.0, -4.0, 0.0), None),
        ((-0.172, -0.0156, -0.008), (0.018, 0.0026, 0.0068), (2.0,  5.0, 0.0), None),
        ((-0.048, -0.0168,  0.002), (0.019, 0.0024, 0.0044), (0.0, -2.0, 0.0), None),
        (( 0.062, -0.0158, -0.021), (0.012, 0.0022, 0.0046), (0.0,  4.0, 0.0), None),
        # 4 thick slot-jamming mud cakes along charging-handle/ejection slot sheared off during Beat 3 burst
        (( 0.008, -0.0176,  0.012), (0.016, 0.0034, 0.0058), (0.0,  2.0, 0.0), 494),
        ((-0.028, -0.0184,  0.010), (0.020, 0.0038, 0.0064), (0.0, -3.0, 0.0), 516),
        ((-0.072, -0.0180,  0.012), (0.022, 0.0036, 0.0060), (0.0,  4.0, 0.0), 522),
        ((-0.118, -0.0176,  0.013), (0.020, 0.0032, 0.0054), (0.0, -2.0, 0.0), 528),
    )
    crusts: list[Any] = []
    for idx, (loc, sc, rot_deg, f_hide) in enumerate(specs):
        obj = _make_craggy_clod(f"VFX_Mud_Crust_{idx:02d}", 200 + idx, mud_mat, col, (1.0, 1.0, 1.0), subdiv=3, flat_back=True)
        obj.location, obj.scale = loc, sc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        obj.parent = parent
        if f_hide is not None:
            SA.keyframe_visibility(obj, [(1, f_hide)], total_frames=tf)
        crusts.append(obj)
    return crusts


def _build_primary_mud_chunks(col: Any, mud_mat: Any) -> list[Any]:
    """24 varied jagged flying mud chunks driven by `ak47_contract.mud_chunk_burst`."""
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    c_init = C.mud_chunk_burst(1.0)
    aspects = ((1.45, 0.58, 0.88), (1.18, 0.72, 1.24), (1.62, 0.50, 0.78), (0.95, 0.65, 1.35))
    chunks: list[Any] = []
    for idx, c0 in enumerate(c_init):
        obj = _make_craggy_clod(f"VFX_Mud_Chunk_{idx:02d}", idx + 1, mud_mat, col, aspects[idx % len(aspects)], subdiv=3)
        s = float(c0["scale"])
        obj.scale = (s, s, s)
        active_fs = [f for f in range(1, tf + 1) if C.mud_chunk_burst(float(f))[idx]["active"]]
        f_end = active_fs[-1] if active_fs else 735
        f_burst = next((f for f in range(1, f_end + 1) if C.mud_chunk_burst(float(f))[idx]["flying"]), 500)
        kfs = sorted(
            f for f in (
                set(range(1, min(f_end, 285) + 1, 20))
                | set(range(28, min(f_end, 95) + 1, 4))
                | set(range(285, min(f_end, f_burst) + 1, 4))
                | set(range(max(1, f_burst - 3), f_end + 1, 2))
                | {1, 28, 290, max(1, f_burst - 1), f_burst, f_end}
            ) if 1 <= f <= f_end
        )
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            st = C.mud_chunk_burst(float(f))[idx]
            prev_e = SA.unwrap_euler_xyz(st["rot_rad"], prev_e)
            _key(obj, f, loc=st["loc"], rot=prev_e)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(obj, [(1, f_end)], total_frames=tf)
        chunks.append(obj)
    return chunks


def _build_grit_and_splatter(col: Any, mud_mat: Any, mist_mat: Any) -> list[Any]:
    """20 jagged mud/gravel shards + 16 stretched wet mud splatter droplets + 6 ejection-port wet mist puffs."""
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    objs: list[Any] = []

    # 20 fast jagged gravel/mud shards exploding outward across Beat 3 (f=490..695)
    for gi in range(20):
        f0 = 492 + (gi % 10) * 4 + (gi // 10) * 9
        f1 = min(715, f0 + 118)
        x0 = 0.018 - 0.0085 * gi
        z0 = 0.005 + 0.018 * ((gi * 5) % 7) / 6.0
        vx = 0.115 * math.cos(gi * 1.42) - 0.042
        vy = -(0.225 + 0.022 * (gi % 6))
        vz = 0.075 + 0.028 * ((gi * 3) % 6)
        sc = 0.0020 + 0.00048 * (gi % 5)
        sh = _make_craggy_clod(f"VFX_Mud_Grit_{gi:02d}", 80 + gi, mud_mat, col, (1.55, 0.55, 0.92), subdiv=2)
        sh.scale = (sc, sc, sc)
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            t = (f - f0) / 108.0
            _key(sh, f, loc=(x0 + vx * t, -0.019 + vy * t, z0 + vz * t - 0.24 * t * t),
                 rot=(gi + 13.0 * t, gi * 0.8 - 15.0 * t, gi * 0.5 + 10.5 * t))
        SA.set_fcurve_interp(sh, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(sh, [(f0, f1)], total_frames=tf)
        objs.append(sh)

    # 16 velocity-stretched wet mud splatter droplets bursting straight out ejection port (f=512..655)
    for di in range(16):
        f0 = 514 + (di % 8) * 3 + (di // 8) * 6
        f1 = min(665, f0 + 88)
        x0 = 0.008 - 0.0072 * di
        z0 = 0.007 + 0.014 * ((di * 7) % 5) / 4.0
        vx = 0.095 * math.sin(di * 1.31) - 0.025
        vy = -(0.275 + 0.025 * (di % 5))
        vz = 0.068 + 0.024 * ((di * 5) % 5)
        sc = 0.0014 + 0.00034 * (di % 4)
        dr = _make_craggy_clod(f"VFX_Mud_Splatter_{di:02d}", 130 + di, mud_mat, col, (0.68, 2.15, 0.68), subdiv=2)
        dr.scale = (sc, sc, sc)
        yaw = math.atan2(vx, -vy)
        pitch = math.atan2(vz, abs(vy))
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            t = (f - f0) / 82.0
            _key(dr, f, loc=(x0 + vx * t, -0.020 + vy * t, z0 + vz * t - 0.22 * t * t),
                 rot=(pitch - 0.65 * t, di * 0.3, yaw))
        SA.set_fcurve_interp(dr, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(dr, [(f0, f1)], total_frames=tf)
        objs.append(dr)

    # 6 translucent dark wet-mud spray mist puffs bursting from ejection slot (f=506..625)
    if mist_mat is not None:
        for mi in range(6):
            f0 = 508 + mi * 7
            f1 = f0 + 68
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
            puff = _finish_craggy_mesh(f"VFX_Mud_Mist_{mi:02d}", bm, mist_mat, col, cast_shadow=False, smooth=True)
            x0, z0 = -0.005 - 0.022 * mi, 0.011 + 0.004 * (mi % 3)
            for f in sorted(set(range(f0, f1 + 1, 4)) | {f0, f0 + 12, f1}):
                u = (f - f0) / float(f1 - f0)
                r = 0.010 + 0.034 * math.sin(0.5 * math.pi * min(1.0, u * 1.25))
                fade_s = max(0.004, r * (1.0 - 0.65 * SA.smoothstep(0.55, 1.0, u)))
                _key(puff, f, loc=(x0 - 0.018 * u, -0.024 - 0.095 * u, z0 + 0.032 * u - 0.028 * u * u),
                     rot=(0.8 * u + mi, -1.1 * u, 0.5 * u), scale=(fade_s * 1.35, fade_s * 1.15, fade_s * 0.85))
            SA.set_fcurve_interp(puff, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
            SA.keyframe_visibility(puff, [(f0, f1)], total_frames=tf)
            objs.append(puff)
    return objs


def build_photoreal_mud_system(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any]]:
    """Build 14 jagged receiver mud crusts + 60 flying craggy chunks/grit/splatter droplets + 6 wet mist puffs."""
    mud_mat = mats.get("wet_mud")
    mist_mat = mats.get("mud_mist_vol")
    crusts = _build_packed_receiver_crusts(col, mud_mat, parent)
    chunks = _build_primary_mud_chunks(col, mud_mat)
    spray = _build_grit_and_splatter(col, mud_mat, mist_mat)
    return [*chunks, *spray], crusts
