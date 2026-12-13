"""hero_ak47_mud.py — Cohesive Dark Espresso Crevice Sludge, Varied Mud Splatter & Wispy Gunsmoke (<= 240 lines)."""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector, noise as mnoise  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import ak47_contract as C
import studio_animation as SA


def _finish_mud_mesh(name: str, bm: Any, mat: Any, col: Any, cast_shadow: bool = True, smooth: bool = True) -> Any:
    """Finalize wet mud BMesh appending material BEFORE `bm.to_mesh` (Blender 5.3 rule)."""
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


def _snap_to_surface(pt: tuple[float, float, float], targets: list[Any], embed_m: float = 0.0004) -> tuple[float, float, float]:
    """Project `pt` onto nearest solid rifle mesh surface via BVHTree so crevice mud NEVER levitates (0.0mm gap)."""
    best_p, best_n, best_d = Vector(pt), Vector((0.0, -1.0, 0.0)), 1e9
    for obj in targets:
        if obj is None or obj.type != "MESH" or not obj.data.polygons:
            continue
        mw = obj.matrix_world
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(mw)
        bvh = BVHTree.FromBMesh(bm)
        loc, nrm, _, dist = bvh.find_nearest(Vector(pt))
        bm.free()
        if loc is not None and dist is not None and dist < best_d:
            best_p, best_n, best_d = loc, (nrm.normalized() if nrm.length > 1e-6 else Vector((0.0, -1.0, 0.0))), dist
    snapped = best_p - best_n * embed_m
    return (snapped.x, snapped.y, snapped.z)


def _make_irregular_mud_clod(
    name: str, seed: int, mat: Any, col: Any, aspect: tuple[float, float, float],
    subdiv: int = 3, craggy: float = 1.0, crevice_flat: bool = False,
) -> Any:
    """Heavily displaced irregular wet mud clod/splat with torn lobes & ridges (ZERO uniform coffee-bean spheres)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    rng = random.Random(seed * 7919 + 13)
    off = Vector((seed * 2.71 + 1.3, seed * 4.19 + 2.1, seed * 1.93 + 0.7))
    lobe_a = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
    lobe_b = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
    sx, sy, sz = aspect
    for v in bm.verts:
        p = v.co.normalized()
        n_coarse = mnoise.fractal(p * 1.95 + off, 0.72, 2.15, 4)
        n_ridge = 1.0 - 2.0 * abs(mnoise.noise(p * 3.8 + off * 1.4))
        n_fine = mnoise.noise(p * 8.4 + off * 0.7)
        lobe = 0.28 * max(0.0, p.dot(lobe_a)) ** 2.2 - 0.18 * max(0.0, p.dot(lobe_b)) ** 1.8
        r = max(0.32, 0.84 + craggy * (0.34 * n_coarse + 0.20 * n_ridge + 0.09 * n_fine + lobe))
        if crevice_flat:
            # Organic smeared sludge hugging solid steel crevice (flat back, lumpy uneven front)
            qy = (-0.75 * abs(p.y) * r) if p.y < 0.0 else (0.18 * p.y * r)
            v.co = Vector((p.x * r * sx, qy * sy, p.z * r * sz))
        else:
            v.co = Vector((p.x * r * sx, p.y * r * sy, p.z * r * sz))
    return _finish_mud_mesh(name, bm, mat, col, cast_shadow=True, smooth=True)


def _build_crevice_sludge(col: Any, mud_mat: Any, parent: Any) -> list[Any]:
    """Low-profile dark wet mud tucked strictly inside rail channel & BVH-snapped magwell seam (ZERO floating chips)."""
    tf = C.TOTAL_FRAMES
    objs: list[Any] = []
    targets = [bpy.data.objects.get(n) for n in ("Receiver", "Plane.001")]

    # 4 recessed dark espresso wet mud ridges tucked tightly inside receiver rail slot -> sheared cleanly in Beat 3
    rail_specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...] = (
        (( 0.008, -0.0145, 0.0056), (0.011, 0.0014, 0.0015), 494),
        ((-0.032, -0.0146, 0.0054), (0.013, 0.0015, 0.0017), 512),
        ((-0.078, -0.0146, 0.0055), (0.014, 0.0014, 0.0016), 522),
        ((-0.124, -0.0144, 0.0054), (0.012, 0.0013, 0.0015), 530),
    )
    for idx, (loc, sc, f_hide) in enumerate(rail_specs):
        obj = _make_irregular_mud_clod(f"VFX_Mud_Rail_{idx:02d}", 200 + idx, mud_mat, col, (1.0, 1.0, 1.0), subdiv=3, craggy=0.85, crevice_flat=True)
        obj.location, obj.scale, obj.parent = loc, sc, parent
        SA.keyframe_visibility(obj, [(1, f_hide)], total_frames=tf)
        objs.append(obj)

    # 2 organic wet crevice smears BVH-snapped 0.0mm flush into solid magwell/receiver seam (clear of brand pad!)
    seam_specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float]], ...] = (
        ((-0.052, -0.0140, -0.0255), (0.0085, 0.0012, 0.0018)),
        ((-0.148, -0.0172, -0.0215), (0.0090, 0.0011, 0.0016)),
    )
    for idx, (raw_loc, sc) in enumerate(seam_specs):
        snapped = _snap_to_surface(raw_loc, targets, embed_m=0.0005)
        obj = _make_irregular_mud_clod(f"VFX_Mud_Crevice_{idx:02d}", 240 + idx, mud_mat, col, (1.0, 1.0, 1.0), subdiv=3, craggy=0.90, crevice_flat=True)
        obj.location, obj.scale, obj.parent = snapped, sc, parent
        objs.append(obj)
    return objs


def _build_primary_mud_chunks(col: Any, mud_mat: Any) -> list[Any]:
    """24 varied-size torn irregular dark wet espresso mud clods (1.2mm..5.4mm, ZERO uniform coffee beans)."""
    tf, lrs = C.TOTAL_FRAMES, ("location", "rotation_euler", "scale")
    c_init = C.mud_chunk_burst(1.0)
    aspects = (
        (1.48, 0.62, 0.85), (0.78, 1.32, 0.65), (1.35, 0.72, 1.24),
        (0.68, 0.88, 1.46), (1.62, 0.56, 0.74), (0.92, 1.44, 0.62),
    )
    chunks: list[Any] = []
    for idx, c0 in enumerate(c_init):
        obj = _make_irregular_mud_clod(
            f"VFX_Mud_Clod_{idx:02d}", idx + 11, mud_mat, col,
            aspects[idx % len(aspects)], subdiv=3, craggy=1.18,
        )
        s = float(c0["scale"])
        active_fs = [f for f in range(1, tf + 1) if C.mud_chunk_burst(float(f))[idx]["active"]]
        f_end = active_fs[-1] if active_fs else 735
        f_burst = next((f for f in range(1, f_end + 1) if C.mud_chunk_burst(float(f))[idx]["flying"]), 500)
        kfs = sorted(
            f for f in (
                set(range(max(1, f_burst - 6), f_end + 1, 2))
                | {1, 28, 290, max(1, f_burst - 2), f_burst, min(f_end, f_burst + 6), f_end}
            ) if 1 <= f <= f_end
        )
        prev_e: tuple[float, float, float] | None = None
        for f in kfs:
            st = C.mud_chunk_burst(float(f))[idx]
            prev_e = SA.unwrap_euler_xyz(st["rot_rad"], prev_e)
            u_pop = SA.smoothstep(f_burst - 2, f_burst + 5, f)
            # Keep recessed & slim before burst so ZERO puffy mounds pile up at f=32/85; explode irregularly at Beat 3
            sc = (s * SA.lerp(0.65, 1.12, u_pop), s * SA.lerp(0.26, 0.92, u_pop), s * SA.lerp(0.30, 0.96, u_pop))
            _key(obj, f, loc=st["loc"], rot=prev_e, scale=sc)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=lrs)
        # Only show larger clods pre-burst inside rail gap; show all tiny/medium splats dynamically from f_burst-2
        vis_start = 1 if (idx % 3 == 0) else max(1, f_burst - 2)
        SA.keyframe_visibility(obj, [(vis_start, f_end)], total_frames=tf)
        chunks.append(obj)
    return chunks


def _build_splatter_and_gunsmoke(col: Any, mud_mat: Any, mist_mat: Any, smoke_mat: Any) -> list[Any]:
    """28 irregular varied-size splattering mud droplets/ligaments + wispy Beat 3 ejection gunsmoke & mud mist."""
    tf, lr = C.TOTAL_FRAMES, ("location", "rotation_euler")
    objs: list[Any] = []
    rng = random.Random(55547)

    # 28 irregular varied-size wet splatter droplets & elongated splash ligaments (0.5mm..2.1mm — ZERO uniform spheres!)
    for di in range(28):
        f0 = 492 + (di % 14) * 3 + (di // 14) * 14
        f1 = min(690, f0 + rng.randint(76, 118))
        x0 = 0.016 - 0.0052 * di + rng.uniform(-0.004, 0.004)
        z0 = 0.004 + rng.uniform(0.0, 0.013)
        vx = rng.uniform(-0.135, 0.115)
        vy = -rng.uniform(0.205, 0.345)
        vz = rng.uniform(0.048, 0.168)
        sc = rng.uniform(0.00055, 0.00215)
        elong = rng.uniform(1.65, 3.35) if (di % 2 == 0) else rng.uniform(0.85, 1.45)
        asp = (rng.uniform(0.45, 0.85), elong, rng.uniform(0.42, 0.82))
        dr = _make_irregular_mud_clod(f"VFX_Mud_Splat_{di:02d}", 120 + di, mud_mat, col, asp, subdiv=2, craggy=1.05)
        dr.scale = (sc, sc, sc)
        yaw, pitch = math.atan2(vx, -vy), math.atan2(vz, abs(vy))
        for f in sorted(set(range(f0, f1 + 1, 3)) | {f0, f1}):
            t = (f - f0) / 86.0
            _key(dr, f, loc=(x0 + vx * t, -0.017 + vy * t, z0 + vz * t - 0.24 * t * t),
                 rot=(pitch - 0.85 * t + di * 0.2, di * 0.7 + 4.5 * t, yaw))
        SA.set_fcurve_interp(dr, interp="LINEAR", data_paths=lr)
        SA.keyframe_visibility(dr, [(f0, f1)], total_frames=tf)
        objs.append(dr)

    # 6 tight, irregular noise-displaced wispy gunsmoke tendrils hugging ONLY right near the ejection port (f=472..640)
    if smoke_mat is not None:
        for gi in range(6):
            f0, f1 = 472 + gi * 10, 572 + gi * 11
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
            off = Vector((gi * 2.3 + 1.1, gi * 3.7 + 0.8, gi * 1.9 + 2.4))
            for v in bm.verts:
                p = v.co.normalized()
                disp = max(0.45, 0.86 + 0.34 * mnoise.fractal(p * 2.2 + off, 0.72, 2.0, 3))
                v.co = p * disp
            plume = _finish_mud_mesh(f"VFX_Eject_Gunsmoke_{gi:02d}", bm, smoke_mat, col, cast_shadow=False, smooth=True)
            x0, z0 = -0.008 - 0.011 * gi, 0.010 + 0.0025 * (gi % 3)
            for f in sorted(set(range(f0, f1 + 1, 5)) | {f0, f0 + 16, f1}):
                u = (f - f0) / float(f1 - f0)
                r = 0.0045 + 0.0135 * math.sin(0.5 * math.pi * min(1.0, u * 1.2))
                sc = max(0.003, r * (1.0 - 0.65 * SA.smoothstep(0.52, 1.0, u)))
                _key(plume, f, loc=(x0 - 0.012 * u, -0.016 - 0.026 * u, z0 + 0.019 * u),
                     rot=(0.7 * u + gi, -0.8 * u, 0.5 * u), scale=(sc * 1.45, sc * 0.78, sc * 0.96))
            SA.set_fcurve_interp(plume, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
            SA.keyframe_visibility(plume, [(f0, f1)], total_frames=tf)
            objs.append(plume)

    # 4 compact wet mud aerosol mist wisps trailing right behind the ejection blast
    if mist_mat is not None:
        for mi in range(4):
            f0, f1 = 508 + mi * 10, 578 + mi * 9
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
            pl_off = Vector((mi * 3.1 + 4.2, mi * 1.7 + 2.1, mi * 2.9 + 0.6))
            for v in bm.verts:
                p = v.co.normalized()
                v.co = p * max(0.45, 0.88 + 0.30 * mnoise.fractal(p * 2.1 + pl_off, 0.72, 2.0, 3))
            puff = _finish_mud_mesh(f"VFX_Mud_Mist_{mi:02d}", bm, mist_mat, col, cast_shadow=False, smooth=True)
            x0, z0 = -0.010 - 0.020 * mi, 0.009 + 0.002 * (mi % 2)
            for f in sorted(set(range(f0, f1 + 1, 5)) | {f0, f0 + 14, f1}):
                u = (f - f0) / float(f1 - f0)
                sc = max(0.003, (0.0055 + 0.0145 * math.sin(0.5 * math.pi * min(1.0, u * 1.2))) * (1.0 - 0.68 * SA.smoothstep(0.52, 1.0, u)))
                _key(puff, f, loc=(x0 - 0.014 * u, -0.020 - 0.044 * u, z0 + 0.014 * u - 0.014 * u * u),
                     rot=(0.7 * u + mi, -1.0 * u, 0.4 * u), scale=(sc * 1.30, sc * 0.88, sc * 0.75))
            SA.set_fcurve_interp(puff, interp="LINEAR", data_paths=("location", "rotation_euler", "scale"))
            SA.keyframe_visibility(puff, [(f0, f1)], total_frames=tf)
            objs.append(puff)
    return objs


def build_photoreal_mud_system(col: Any, mats: dict[str, Any], parent: Any) -> tuple[list[Any], list[Any]]:
    """Build BVH-snapped dark espresso crevice sludge, irregular varied-size mud spray & wispy gunsmoke."""
    mud_mat, mist_mat, smoke_mat = mats.get("wet_mud"), mats.get("mud_mist_vol"), mats.get("gunsmoke_vol")
    crusts = _build_crevice_sludge(col, mud_mat, parent)
    chunks = _build_primary_mud_chunks(col, mud_mat)
    spray = _build_splatter_and_gunsmoke(col, mud_mat, mist_mat, smoke_mat)
    return [*chunks, *spray], crusts
