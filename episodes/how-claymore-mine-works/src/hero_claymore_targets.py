"""hero_claymore_targets.py — 5 Sunlit Birch Plywood Silhouettes, Clean Punched Cavities & Splinters (<= 175 lines)."""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import claymore_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _import_glb(col: Any, filename: str) -> list[Any]:
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    out: list[Any] = []
    for name in sorted(set(bpy.data.objects.keys()) - before):
        obj = bpy.data.objects[name]
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        out.append(obj)
    return out


def _assign_mat(obj: Any, mat: Any) -> None:
    if obj is None or obj.type != "MESH" or mat is None:
        return
    if not obj.data.materials:
        obj.data.materials.append(mat)
    else:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat


def _mesh_obj(
    name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.type == "MESH" and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _add_jagged_shard(bm: Any, center: Vector, rot_m: Matrix, sx: float, sy: float, sz: float, rng: random.Random, mat_i: int) -> None:
    """Create one irregular fractured triangular/trapezoidal plywood shard (ZERO uniform rectangular matchsticks!)."""
    pts_local = (
        Vector((-sx * 0.5, -sy * rng.uniform(0.35, 0.65), -sz * 0.5)),
        Vector(( sx * 0.5, -sy * rng.uniform(0.25, 0.55), -sz * rng.uniform(0.38, 0.52))),
        Vector(( sx * 0.4,  sy * rng.uniform(0.35, 0.65), -sz * rng.uniform(0.20, 0.48))),
        Vector((-sx * 0.4,  sy * rng.uniform(0.20, 0.55), -sz * rng.uniform(0.30, 0.50))),
        Vector((-sx * 0.2, -sy * rng.uniform(0.05, 0.28),  sz * rng.uniform(0.40, 0.58))),
        Vector(( sx * 0.3,  sy * rng.uniform(0.05, 0.32),  sz * rng.uniform(0.32, 0.55))),
    )
    vs = [bm.verts.new(center + (rot_m @ p)) for p in pts_local]
    for f_vs in ((0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)):
        bm.faces.new(tuple(vs[i] for i in f_vs)).material_index = mat_i


def build_plywood_splinter_burst(col: Any, mats: dict[str, Any], parent: Any) -> Any:
    """1,050 vigorous fresh-wood & birch splinter ribbons exploding out all 5 human silhouettes (`1135`)."""
    bm, shards, rng = bmesh.new(), [], random.Random(9001)
    for _t_idx, (tx, ty, tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg)
        rad_dir, tan_dir = Vector((math.cos(az), math.sin(az), 0.0)), Vector((-math.sin(az), math.cos(az), 0.0))
        for s_i in range(210):
            start = Vector((tx, ty, tz)) + rad_dir * rng.uniform(0.0, 0.10) + tan_dir * rng.uniform(-0.22, 0.22) + Vector((0.0, 0.0, rng.uniform(-0.44, 0.46)))
            is_chip = (s_i % 3 == 0)
            sx = rng.uniform(0.0024, 0.0068)
            sy = rng.uniform(0.009, 0.025) if is_chip else rng.uniform(0.014, 0.046)
            sz = rng.uniform(0.020, 0.056) if is_chip else rng.uniform(0.055, 0.195)
            rot_m = Euler((rng.uniform(0, 6.28), rng.uniform(0, 6.28), az + rng.uniform(-1.5, 1.5)), "XYZ").to_matrix().to_4x4()
            v0 = len(bm.verts)
            mat_i = 0 if (s_i % 2 == 0) else (1 if (s_i % 5 != 0) else 2)
            _add_jagged_shard(bm, start, rot_m, sx, sy, sz, rng, mat_i)
            bm.verts.ensure_lookup_table()
            vel = rad_dir * rng.uniform(1.8, 5.8) + tan_dir * rng.uniform(-1.35, 1.35) + Vector((0.0, 0.0, rng.uniform(0.42, 2.05)))
            shards.append((v0, len(bm.verts), start, vel))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_fresh = mats.get("fresh_wood", mats.get("plywood_target"))
    obj = _mesh_obj("Plywood_SplinterChunks", bm, col, [m_fresh, mats.get("plywood_target"), mats.get("charred_wood", mats.get("plywood_target"))], parent=parent, smooth=False)
    sk0, sk_mid, sk_end = obj.shape_key_add(name="Basis", from_mix=False), obj.shape_key_add(name="Splinter_Mid", from_mix=False), obj.shape_key_add(name="Splinter_End", from_mix=False)
    for v0, v1, start, vel in shards:
        d_mid, d_end = vel * 0.48 + Vector((0.0, 0.0, -0.30)), vel * 1.22 + Vector((0.0, 0.0, -2.20))
        if start.z + d_end.z < 0.02:
            d_end.z = 0.02 - start.z
        for vi in range(v0, v1):
            sk_mid.data[vi].co, sk_end.data[vi].co = sk0.data[vi].co + d_mid, sk0.data[vi].co + d_end
    for f in sorted(set(range(1096, 1245, 4)) | {1098, 1118, 1135, 1158, 1244}):
        u = C.smoothstep(1096.0, 1172.0, float(f))
        sk_mid.value, sk_end.value = C.clamp(4.0 * u * (1.0 - u), 0.0, 1.0), C.clamp(u * u, 0.0, 1.0)
        sk_mid.keyframe_insert("value", frame=f); sk_end.keyframe_insert("value", frame=f)
    SA.set_fcurve_interp(obj.data.shape_keys, interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(obj, [(1098, 1244)], total_frames=C.TOTAL_FRAMES)
    return obj


def _silhouette_half_w(pz: float, use_human: bool) -> float:
    """Strict anatomical silhouette half-width so ZERO impact cavities overhang torso/calf edges."""
    if not use_human:
        return 0.145
    if pz > 1.12:
        return 0.044
    if pz > 1.04:
        return 0.032
    if pz > 0.72:
        return 0.132
    if pz > 0.54:
        return 0.098
    return 0.058


# Unique per-target ballistic impact cluster biases (count, cluster_centers[(y,z,sig_y,sig_z)]) -> ZERO cloned patterns!
_TARGET_HOLE_PROFILES: tuple[tuple[int, tuple[tuple[float, float, float, float], ...]], ...] = (
    (46, ((-0.05, 0.88, 0.06, 0.12), (0.06, 0.72, 0.05, 0.10))),
    (48, ((0.06, 0.96, 0.055, 0.11), (-0.04, 0.76, 0.065, 0.10), (0.02, 0.56, 0.04, 0.08))),
    (64, ((-0.03, 0.86, 0.075, 0.13), (0.04, 0.66, 0.060, 0.12), (-0.01, 1.08, 0.024, 0.06))),
    (52, ((-0.07, 0.94, 0.050, 0.10), (0.05, 0.80, 0.065, 0.11), (-0.03, 0.50, 0.035, 0.09))),
    (44, ((0.04, 0.90, 0.06, 0.12), (-0.05, 0.70, 0.05, 0.10))),
)


def _add_splintered_hole(bm: Any, py: float, pz: float, r: float, rng: random.Random) -> None:
    """Recessed jagged pitch-black through-hole (mat 0) + asymmetric star-burst raw birch tear wedges (mat 1)."""
    ret_c = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=7, radius1=r * 0.76, radius2=r * 0.88, depth=0.022,
        matrix=Matrix.Translation((0.0005, py, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    for v in ret_c["verts"]:
        v.co.y = py + (v.co.y - py) * rng.uniform(0.70, 1.30)
        v.co.z = pz + (v.co.z - pz) * rng.uniform(0.70, 1.30)
    for fc in {fc for v in ret_c["verts"] for fc in v.link_faces}:
        fc.material_index = 0
    # Asymmetric irregular star-burst raw plywood tear splinters (ZERO uniform circular white donut rings!)
    n_rays = rng.randint(5, 8)
    base_ang = rng.uniform(0.0, 2.0 * math.pi)
    for k in range(n_rays):
        ang = base_ang + (2.0 * math.pi * k / n_rays) + rng.uniform(-0.42, 0.42)
        sp_w = rng.uniform(0.0020, 0.0048)
        sp_l = rng.uniform(0.006, 0.022) + r * rng.uniform(0.45, 1.05)
        r_off = r * rng.uniform(0.85, 1.25)
        ent_c = Vector((-0.0108, py + math.cos(ang) * r_off, pz + math.sin(ang) * r_off))
        _add_jagged_shard(bm, ent_c, Euler((ang, rng.uniform(-0.22, 0.14), 0.0), "XYZ").to_matrix().to_4x4(), 0.0032, sp_w, sp_l, rng, 1)
        if k % 2 == 0:
            ex_c = Vector((0.0155, py + math.cos(ang) * (r_off * 1.08), pz + math.sin(ang) * (r_off * 1.08)))
            _add_jagged_shard(bm, ex_c, Euler((ang, rng.uniform(0.32, 0.72), 0.0), "XYZ").to_matrix().to_4x4(), 0.020, sp_w * 1.15, sp_l * 1.55, rng, 1)


def build_plywood_targets(col: Any, mats: dict[str, Any], parent: Any) -> list[Any]:
    """5 identical human birch silhouettes (fixes boxy Target #1 in 0820), jagged fresh-wood splinter holes & tracers."""
    m_ply = mats.get("plywood_target")
    m_core = mats.get("hole_core", mats.get("charred_wood", m_ply))
    m_fresh = mats.get("fresh_wood", m_ply)
    m_ink, m_streak, targets = mats.get("target_ink", m_core), mats.get("ball_streak"), []
    for idx, (tx, ty, _tz, ang_deg) in enumerate(C.TARGET_POSITIONS):
        az = math.radians(ang_deg)
        bm_base = bmesh.new()
        bmesh.ops.create_cube(bm_base, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.018)) @ Matrix.Diagonal((0.38, 0.44, 0.060, 1.0)))
        base_obj = _mesh_obj(f"PlywoodTarget_Base_{idx}", bm_base, col, [m_ply], parent=parent, loc=(tx, ty, C.GROUND_Z), smooth=False)
        base_obj.rotation_euler = Euler((0.0, 0.0, az), "XYZ")

        pivot = bpy.data.objects.new(f"PlywoodTarget_Pivot_{idx}", None)
        pivot.location, pivot.rotation_euler, pivot.parent = (tx, ty, C.GROUND_Z + 0.044), Euler((0.0, 0.0, az), "XYZ"), parent
        col.objects.link(pivot)

        # ALL 5 targets use exact realistic human wooden silhouette (ZERO boxy geometric Target #1!)
        use_human = True
        for o in _import_glb(col, "plywood_human_silhouette.glb"):
            o.parent, o.location = pivot, (0.0, 0.0, 0.036); _assign_mat(o, m_ply)

        bm = bmesh.new()
        for sy in (-0.11, 0.11):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.022, sy, 0.34)) @ Matrix.Diagonal((0.032, 0.032, 0.68, 1.0)))
        _mesh_obj(f"PlywoodTarget_Stand_{idx}", bm, col, [m_ply], parent=pivot, smooth=False)

        bm_r, zc_ring, x_face = bmesh.new(), 0.816, -0.0096
        for r_mid, hw in ((0.042, 0.0038), (0.092, 0.0040), (0.142, 0.0042)):
            segs = 28
            in_v = [bm_r.verts.new((x_face, (r_mid - hw) * math.cos(2.0 * math.pi * k / segs), zc_ring + (r_mid - hw) * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
            out_v = [bm_r.verts.new((x_face, (r_mid + hw) * math.cos(2.0 * math.pi * k / segs), zc_ring + (r_mid + hw) * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)]
            for k in range(segs):
                bm_r.faces.new((in_v[k], out_v[k], out_v[(k + 1) % segs], in_v[(k + 1) % segs]))
        for dy, dz, sy, sz in ((0.0, 0.0, 0.042, 0.0045), (0.0, 0.0, 0.0045, 0.042)):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((x_face - 0.0002, dy, zc_ring + dz)) @ Matrix.Diagonal((0.0008, sy, sz, 1.0)))
        bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
        rings_obj = _mesh_obj(f"PlywoodTarget_Rings_{idx}", bm_r, col, [m_ink], parent=pivot, smooth=False); rings_obj.visible_shadow = False

        bm_h, bm_tr, rng_t = bmesh.new(), bmesh.new(), random.Random(2719 + idx * 14923)
        uv_tr = bm_tr.loops.layers.uv.new("UVMap")
        n_holes, clusters = _TARGET_HOLE_PROFILES[idx % len(_TARGET_HOLE_PROFILES)]
        z_lo, z_hi = 0.38, 1.18
        for hi in range(n_holes):
            cy, cz, sy_c, sz_c = clusters[hi % len(clusters)]
            pz = C.clamp(rng_t.gauss(cz - 0.044, sz_c) if (hi < int(n_holes * 0.78)) else rng_t.uniform(z_lo, z_hi), z_lo, z_hi)
            half_w = _silhouette_half_w(pz + 0.044, use_human)
            py = C.clamp(rng_t.gauss(cy, sy_c) if (hi < int(n_holes * 0.78)) else rng_t.uniform(-half_w * 0.80, half_w * 0.80), -half_w * 0.82, half_w * 0.82)
            r = rng_t.uniform(0.0045, 0.0105) if hi >= 14 else rng_t.uniform(0.0085, 0.0145)
            _add_splintered_hole(bm_h, py, pz, r, rng_t)
            if hi < 12:
                t_len, x_mid = rng_t.uniform(0.28, 0.56), rng_t.uniform(0.04, 0.24)
                ret_t = bmesh.ops.create_cone(
                    bm_tr, cap_ends=True, cap_tris=False, segments=6, radius1=0.00010, radius2=0.00095, depth=t_len,
                    matrix=Matrix.Translation((x_mid, py, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
                )
                for fc in {fc for v in ret_t["verts"] for fc in v.link_faces}:
                    for lp in fc.loops:
                        lp[uv_tr].uv = (0.5, C.clamp((lp.vert.co.x - (x_mid - t_len * 0.5)) / t_len, 0.0, 1.0))
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        holes = _mesh_obj(f"PlywoodTarget_Holes_{idx}", bm_h, col, [m_core, m_fresh], parent=pivot, smooth=False)
        SA.keyframe_visibility(holes, [(1099 + idx * 2, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
        pierce = _mesh_obj(f"PlywoodTarget_PierceStreaks_{idx}", bm_tr, col, [m_streak], parent=pivot, smooth=True)
        pierce.visible_shadow = False
        SA.keyframe_visibility(pierce, [(1102, 1178)], total_frames=C.TOTAL_FRAMES)

        tilt_deg = 16.5 + (idx % 3) * 4.0 + (2.5 if idx == 2 else 0.0)
        for f in sorted(set(range(1096, 1210, 4)) | {1, 1098, 1120, 1135, 1158, 1205, C.TOTAL_FRAMES}):
            u = C.smoothstep(1096.0, 1148.0, float(f) - idx * 1.2) ** 0.78
            vib = math.sin(f * 1.1 + idx) * 2.6 * u * (1.0 - u)
            pivot.rotation_euler = Euler((0.0, math.radians(tilt_deg * u + vib), az), "XYZ"); pivot.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(pivot, interp="BEZIER", handle_type="AUTO_CLAMPED")
        targets.append(pivot)
    return targets
