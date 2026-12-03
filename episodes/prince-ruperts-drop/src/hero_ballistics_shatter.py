"""
hero_ballistics_shatter.py — Bullet Ballistics, Voronoi Shatter, Blendkit Pliers & Mach-5 Detonation
Episode: `prince-ruperts-drop` (Blender 5.3.0 Cycles AgX Standard, <= 330 lines).
"""
from __future__ import annotations

import math, random, sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets as cc0, prd_contract as C, studio_animation as sa, studio_physics as phys  # noqa: E402

DROP_Z, DROP_NOSE_X, DROP_TAIL_X = C.DROP_CENTER[2], C.DROP_NOSE_X, C.DROP_TAIL_TIP_X
PLIERS_ID = C.ASSET_IDS.get("blendkit_pliers") or C.ASSET_IDS.get("pliers") or "dd3d4185-4954-48f0-a847-8858d0929404"


def _bm_mesh(name: str, bm: Any, mats_list: list[Any], smooth: bool = True) -> Any:
    """Append materials BEFORE `bm.to_mesh()` (mandatory Blender 5.3 rule)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats_list:
        if m is not None:
            mesh.materials.append(m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def _bm_obj(name: str, bm: Any, mats_list: list[Any], col: Any, smooth: bool = True, shadow: bool = True) -> Any:
    obj = bpy.data.objects.new(name, _bm_mesh(name, bm, mats_list, smooth=smooth))
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _key_xform(obj: Any, fi: int, loc: Any = None, rot: Any = None, sc: Any = None) -> None:
    for attr, val in (("location", loc), ("rotation_euler", rot), ("scale", sc)):
        if val is not None:
            setattr(obj, attr, val)
            obj.keyframe_insert(attr, frame=fi)


def _finalize(obj: Any, paths: tuple[str, ...], wins: list[tuple[int, int]], jumps: tuple[int, ...] = ()) -> None:
    sa.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)
    if jumps:
        sa.set_fcurve_interp(obj, interp="CONSTANT", frames=jumps, data_paths=paths)
    sa.keyframe_visibility(obj, wins, C.TOTAL_FRAMES)


def _radial_yz(dy: float, dz: float, rng: random.Random) -> tuple[float, float]:
    rn = math.hypot(dy, dz)
    if rn < 1e-4:
        ang = rng.uniform(0.0, math.tau)
        return math.cos(ang), math.sin(ang)
    return dy / rn, dz / rn


def _build_bullet_geom(name: str, mats: dict[str, Any], col: Any) -> Any:
    """Revolved 22 mm x 36 mm copper-jacketed ogive bullet (+X nose at +3 mm, lead base at -33 mm)."""
    bm, segs = bmesh.new(), 36
    prof = [(-0.0330, 0.0086), (-0.0300, 0.0110), (-0.0210, 0.0110), (-0.0200, 0.0104), (-0.0185, 0.0104), (-0.0175, 0.0110), (-0.0135, 0.0110)] + [
        (sa.lerp(-0.0135, 0.0026, i / 10.0), max(0.0009, 0.0110 * (max(0.0, 1.0 - (i / 10.0) ** 1.72) ** 0.62))) for i in range(1, 11)
    ]
    rings = [[bm.verts.new((x, r * math.cos(math.tau * k / segs), r * math.sin(math.tau * k / segs))) for k in range(segs)] for x, r in prof]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segs):
            f = bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
            f.material_index, f.smooth = 0, True
    tip_v = bm.verts.new((0.0030, 0.0, 0.0))
    for k in range(segs):
        f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % segs], tip_v))
        f.material_index, f.smooth = 0, True
    bf = bm.faces.new(list(reversed(rings[0])))
    bf.material_index, bf.smooth = 1, False
    return _bm_obj(name, bm, [mats["bullet_copper"], mats["bullet_lead"]], col, smooth=False)


def _build_bullet_and_mach(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Animate `PRD_Bullet` (`45 deg/f` X-spin) + open-ended translucent Mach slipstream cone."""
    bullet = _build_bullet_geom("PRD_Bullet", mats, col)
    bullet.rotation_mode = "XYZ"
    kfs = sorted(set(range(1, 96, 2)) | {92, 95} | set(range(751, 814, 2)) | {810, 813} | set(range(1717, 1801, 2)) | {1800})
    for fi in kfs:
        _key_xform(bullet, fi, Vector(C.bullet_pos_at(fi)), Euler((math.radians(45.0 * (fi - 1)), 0.0, 0.0), "XYZ"))
    _finalize(bullet, ("location", "rotation_euler"), [(1, 95), (751, 813), (1717, 1800)], jumps=(95, 813))

    bm, depth = bmesh.new(), 0.145
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=36, radius1=0.0095, radius2=0.044, depth=depth)
    rot_m = Matrix.Translation((-0.006 - 0.5 * depth, 0.0, 0.0)) @ Matrix.Rotation(-math.pi * 0.5, 4, "Y")
    bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts[:])
    cone = _bm_obj("PRD_MachCone", bm, [mats["mach_streak"]], col, smooth=True, shadow=False)
    cone.parent = bullet
    sa.keyframe_visibility(cone, [(1, 93), (751, 811), (1717, 1800)], C.TOTAL_FRAMES)
    return bullet, cone


def _build_bullet_shatter_and_sparks(col: Any, mats: dict[str, Any]) -> tuple[list[Any], list[Any]]:
    """Shatter duplicate bullet into 26 beveled Voronoi shards + 36 incandescent sparks (1B & 3B)."""
    src = _build_bullet_geom("PRD_BulletShatter", mats, col)
    src.location = Vector((DROP_NOSE_X - 0.012, 0.0, DROP_Z))
    bpy.context.view_layer.update()
    shards = phys.shatter_mesh_voronoi(
        src, shard_count=26, bevel_width=0.0007, inner_material=mats["bullet_lead"], seed=101, collection=col
    )
    src_mesh = src.data
    bpy.data.objects.remove(src, do_unlink=True)
    bpy.data.meshes.remove(src_mesh)

    rng, shard_wins = random.Random(101), [(92, 192), (810, 900)]
    for s in shards:
        p0 = s.location.copy()
        ny, nz = _radial_yz(p0.y, p0.z - DROP_Z, rng)
        vr, vx = rng.uniform(0.060, 0.145), -rng.uniform(0.028, 0.120)
        vy, vz = (ny + rng.uniform(-0.22, 0.22)) * vr, (nz + rng.uniform(-0.22, 0.22)) * vr
        om, s.rotation_mode = tuple(rng.uniform(-13.0, 13.0) for _ in range(3)), "XYZ"
        for f0, f1 in shard_wins:
            dur = float(f1 - f0)
            for fi in sorted(set(range(f0, f1 + 1, 4)) | {f0, f0 + 1, f0 + 3, f1}):
                u = sa.clamp((fi - f0) / dur, 0.0, 1.0)
                dg = 1.0 - ((1.0 - u) ** 2.3)
                loc = Vector((p0.x + vx * dg, p0.y + vy * dg, max(0.004, p0.z + vz * dg - 0.028 * u * u)))
                _key_xform(s, fi, loc, Euler((om[0] * u, om[1] * u, om[2] * u), "XYZ"))
        _finalize(s, ("location", "rotation_euler"), shard_wins, jumps=(192,))

    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.0008)
    bmesh.ops.scale(bm_sp, vec=(4.8, 0.75, 0.75), verts=bm_sp.verts[:])
    sp_mesh = _bm_mesh("PRD_ImpactSpark", bm_sp, [mats["impact_spark"]], smooth=True)

    sparks, spark_wins, origin = [], [(92, 152), (810, 870)], Vector((DROP_NOSE_X - 0.002, 0.0, DROP_Z))
    for i in range(36):
        sp = bpy.data.objects.new(f"PRD_ImpactSpark_{i:02d}", sp_mesh)
        sp.visible_shadow, sp.rotation_mode = False, "XYZ"
        col.objects.link(sp)
        phi, ca = rng.uniform(0.0, math.tau), math.radians(rng.uniform(44.0, 118.0))
        dvec = Vector((math.cos(ca), math.sin(ca) * math.cos(phi), math.sin(ca) * math.sin(phi))).normalized()
        dist = rng.uniform(0.085, 0.235)
        sp.rotation_euler = dvec.to_track_quat("X", "Z").to_euler("XYZ")
        for f0, f1 in spark_wins:
            dur = float(f1 - f0)
            for fi in sorted(set(range(f0, f1 + 1, 5)) | {f0, f0 + 2, f0 + 6, f1}):
                u = sa.clamp((fi - f0) / dur, 0.0, 1.0)
                tr, sc = 1.0 - ((1.0 - u) ** 2.6), sa.lerp(1.15, 0.12, u)
                _key_xform(sp, fi, origin + dvec * (dist * tr) + Vector((0.0, 0.0, -0.022 * u * u)), sc=(sc, sc, sc))
        _finalize(sp, ("location", "scale"), spark_wins, jumps=(152,))
        sparks.append(sp)
    return shards, sparks


def _build_fallback_pliers(col: Any, mats: dict[str, Any]) -> Any:
    """Sleek forged-steel twin-jaw pliers fallback if Blendkit network fetch fails."""
    root = bpy.data.objects.new("PRD_PliersRoot", None)
    col.objects.link(root)
    steel = mats.get("clamp_steel") or mats.get("steel") or mats["bullet_lead"]
    pts = [(-0.078, 0.002, 0.0025), (-0.036, 0.007, 0.006), (0.0, 0.010, 0.008), (0.095, 0.014, 0.009)]
    for side, sgn in (("Upper", 1.0), ("Lower", -1.0)):
        bm = bmesh.new()
        for (x0, w0, h0), (x1, w1, h1) in zip(pts, pts[1:]):
            for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
                t = 0.0 if v.co.x < 0.0 else 1.0
                v.co.x, v.co.y = sa.lerp(x0, x1, t), v.co.y * sa.lerp(w0, w1, t)
                v.co.z = v.co.z * sa.lerp(h0, h1, t) + sgn * sa.lerp(0.003, 0.018, max(0.0, (v.co.x + 0.078) / 0.173))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.0014, segments=2, affect="EDGES", clamp_overlap=True)
        jaw = _bm_obj(f"PRD_PliersJaw_{side}", bm, [steel], col)
        jaw.parent = root
    return root


def _build_steel_pliers_and_flash(col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Load Blendkit steel pliers, animate Beat 1C tease + Beat 4B snap-clamp + cyan snap flash."""
    try:
        pliers = cc0.load_blendkit_model(
            PLIERS_ID, root_name="PRD_PliersRoot", collection=col, target_max_dim_m=0.22, ground_z0=False
        )
    except Exception:
        pliers = _build_fallback_pliers(col, mats)

    bpy.context.view_layer.update()
    meshes, half_len = [o for o in pliers.children_recursive if o.type == "MESH"], 0.095
    if meshes:
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        dx, dy, dz = (max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        if dy > max(dx, dz):
            for c in pliers.children:
                c.rotation_euler.z += math.pi * 0.5
        elif dz > max(dx, dy):
            for c in pliers.children:
                c.rotation_euler.y += math.pi * 0.5
        half_len = 0.45 * max(dx, dy, dz)

    # Enter diagonally from +X/+Z/+Y so jaws kiss tail tip and NEVER block -Y camera sightlines
    base_rot = (math.radians(8.0), math.radians(-38.0), math.radians(10.0))
    jdir = Euler(base_rot, "XYZ").to_matrix() @ Vector((half_len, 0.0, 0.0))
    clamp_loc = Vector((DROP_TAIL_X - 0.012 + abs(jdir.x), 0.008 + abs(jdir.y), DROP_Z + abs(jdir.z)))
    pliers.rotation_mode, f_snap = "XYZ", float(C.EV["pliers_snap"])
    kfs = sorted(set(range(193, 301, 3)) | {300} | set(range(1051, 1251, 3)) | {1130, 1144, 1145, 1147, 1150, 1168, 1250})
    for fi in kfs:
        grip = C.pliers_grip_at(fi)
        if fi <= 300:
            u = sa.ease_anticipation_overshoot(sa.clamp((fi - 193.0) / 92.0, 0.0, 1.0), 0.05, 0.04)
            off = Vector((0.055 * (1.0 - u), 0.012 * (1.0 - u), 0.046 * (1.0 - u)))
            rd = (0.0, math.radians(-9.0 * (1.0 - grip)), math.radians(5.0 * (1.0 - u)))
        else:
            u = sa.ease_anticipation_overshoot(sa.clamp((fi - 1051.0) / 79.0, 0.0, 1.0), 0.06, 0.03)
            rec = sa.recoil_impulse(fi - f_snap, peak_frame=4.0, settle_frames=24.0, back_overshoot=0.16)
            off = Vector((0.060 * (1.0 - u) + 0.015 * rec, 0.014 * (1.0 - u) + 0.004 * rec, 0.050 * (1.0 - u) + 0.013 * rec))
            rd = (math.radians(-4.0 * rec), math.radians(-8.0 * (1.0 - grip) + 7.5 * rec), math.radians(4.0 * (1.0 - u)))
        _key_xform(pliers, fi, clamp_loc + off, Euler((base_rot[0] + rd[0], base_rot[1] + rd[1], base_rot[2] + rd[2]), "XYZ"))
    vis_wins = [(193, 300), (1051, 1250)]
    _finalize(pliers, ("location", "rotation_euler"), vis_wins, jumps=(300,))
    for child in pliers.children_recursive:
        sa.keyframe_visibility(child, vis_wins, C.TOTAL_FRAMES)

    bm_f = bmesh.new()
    bmesh.ops.create_icosphere(bm_f, subdivisions=3, radius=0.010)
    flash = _bm_obj("PRD_TailSnapFlash", bm_f, [mats["shock_ring"]], col, smooth=True, shadow=False)
    flash.location = Vector((DROP_TAIL_X - 0.010, 0.0, DROP_Z))
    for fi, sc in ((1145, 0.25), (1148, 2.35), (1153, 1.55), (1160, 0.65), (1168, 0.06)):
        _key_xform(flash, fi, sc=(sc, sc, sc))
    _finalize(flash, ("scale",), [(1145, 1168)])
    return pliers, flash


def _build_climax_detonation(col: Any, mats: dict[str, Any], hero_drop_obj: Any) -> tuple[list[Any], list[Any], Any]:
    """Mach-5 glass drop powder detonation (38 Voronoi shards + 120 powder grains + cyan shockwave ring)."""
    src_mesh = hero_drop_obj.data.copy()
    src_drop = bpy.data.objects.new("PRD_DropShatter", src_mesh)
    src_drop.matrix_world = hero_drop_obj.matrix_world.copy()
    col.objects.link(src_drop)
    bpy.context.view_layer.update()
    shards = phys.shatter_mesh_voronoi(
        src_drop, shard_count=38, bevel_width=0.0010, inner_material=mats["glass_shard"], seed=707, collection=col
    )
    bpy.data.objects.remove(src_drop, do_unlink=True)
    bpy.data.meshes.remove(src_mesh)

    rng = random.Random(707)
    s_kfs = sorted(set(range(1352, 1412, 3)) | set(range(1412, 1562, 6)) | set(range(1562, 1717, 15)) | {1352, 1530, 1716})
    for s in shards:
        p0 = s.location.copy()
        ny, nz = _radial_yz(p0.y, p0.z - DROP_Z, rng)
        hb = 1.25 if p0.x < 0.02 else 0.85
        rm = rng.uniform(0.060, 0.165) * hb
        vx, vy, vz = rng.uniform(-0.065, 0.055) * hb, ny * rm, nz * rm + rng.uniform(0.015, 0.055)
        om, s.rotation_mode, landed_u = tuple(rng.uniform(-16.0, 16.0) for _ in range(3)), "XYZ", None
        for fi in s_kfs:
            u, tg = sa.clamp((fi - 1352.0) / 182.0, 0.0, 1.0), sa.clamp((fi - 1352.0) / 195.0, 0.0, 1.0)
            z_raw = p0.z + vz * (1.0 - (1.0 - u) ** 2.2) - 0.28 * tg * tg
            if z_raw <= 0.004 and landed_u is None:
                landed_u = u
            ue = landed_u + 0.08 * (u - landed_u) if landed_u is not None else u
            ee = 1.0 - ((1.0 - sa.clamp(ue, 0.0, 1.0)) ** 2.2)
            _key_xform(s, fi, Vector((p0.x + vx * ee, p0.y + vy * ee, max(0.004, z_raw))), Euler((om[0] * ue, om[1] * ue, om[2] * ue), "XYZ"))
        _finalize(s, ("location", "rotation_euler"), [(1352, 1716)])

    bm_g = bmesh.new()
    bmesh.ops.create_icosphere(bm_g, subdivisions=1, radius=0.0019)
    bmesh.ops.scale(bm_g, vec=(1.25, 0.85, 0.65), verts=bm_g.verts[:])
    bmesh.ops.bevel(bm_g, geom=bm_g.edges[:], offset=0.00025, segments=1, affect="EDGES", clamp_overlap=True)
    g_mesh = _bm_mesh("PRD_PowderGrain", bm_g, [mats.get("glass_powder") or mats["glass_shard"]], smooth=False)

    powder, p_kfs = [], (1352, 1354, 1358, 1364, 1372, 1384, 1400, 1425, 1460, 1500, 1530, 1560, 1620, 1716)
    for i in range(120):
        p = bpy.data.objects.new(f"PRD_Powder_{i:03d}", g_mesh)
        col.objects.link(p)
        u_d, th = rng.random() ** 0.72, rng.uniform(0.0, math.tau)
        x0, r0 = sa.lerp(DROP_NOSE_X, DROP_TAIL_X, u_d), C.drop_profile_radius(u_d) * rng.uniform(0.2, 1.0)
        p0, sp = Vector((x0, r0 * math.cos(th), DROP_Z + r0 * math.sin(th))), rng.uniform(0.06, 0.21)
        vx, vy, vz = rng.uniform(-0.07, 0.07), math.cos(th) * sp, math.sin(th) * sp * 0.75 + rng.uniform(0.02, 0.07)
        sc = rng.uniform(0.55, 1.35)
        p.scale, p.rotation_euler = (sc, sc, sc), Euler(tuple(rng.uniform(0.0, math.tau) for _ in range(3)), "XYZ")
        land_u: float | None = None
        for fi in p_kfs:
            u = sa.clamp((fi - 1352.0) / 185.0, 0.0, 1.0)
            z_raw = p0.z + vz * (1.0 - (1.0 - u) ** 2.5) - 0.27 * (u ** 1.85)
            if z_raw <= 0.002 and land_u is None:
                land_u = u
            ue = land_u + 0.05 * (u - land_u) if land_u is not None else u
            ee = 1.0 - ((1.0 - sa.clamp(ue, 0.0, 1.0)) ** 2.5)
            _key_xform(p, fi, Vector((p0.x + vx * ee, p0.y + vy * ee, max(0.002, z_raw))))
        _finalize(p, ("location",), [(1352, 1716)])
        powder.append(p)

    bm_r, segs = bmesh.new(), 48
    rt = [bm_r.verts.new((math.cos(math.tau * k / segs), math.sin(math.tau * k / segs), 0.035)) for k in range(segs)]
    rb = [bm_r.verts.new((math.cos(math.tau * k / segs), math.sin(math.tau * k / segs), -0.035)) for k in range(segs)]
    for k in range(segs):
        bm_r.faces.new((rb[k], rb[(k + 1) % segs], rt[(k + 1) % segs], rt[k]))
    ring = _bm_obj("PRD_ExplosionRing", bm_r, [mats["shock_ring"]], col, smooth=True, shadow=False)
    ring.location, ring.rotation_euler = Vector((C.DROP_HEAD_CENTER_X, 0.0, DROP_Z)), Euler((math.radians(72.0), math.radians(12.0), 0.0), "XYZ")
    for fi in sorted(set(range(1352, 1411, 3)) | {1352, 1410}):
        u = sa.clamp((fi - 1352.0) / 58.0, 0.0, 1.0)
        rad = sa.lerp(0.02, 0.28, 1.0 - ((1.0 - u) ** 2.1))
        _key_xform(ring, fi, sc=(rad, rad, rad * sa.lerp(1.0, 0.35, u)))
    _finalize(ring, ("scale",), [(1352, 1410)])
    return shards, powder, ring


def build_hero_ballistics_and_shatter(
    col: Any, mats: dict[str, Any], local_roots: dict[str, Any], hero_drop_obj: Any
) -> dict[str, Any]:
    """Build bullet, Mach cone, bullet shatter + sparks, Blendkit pliers + flash, and climax detonation."""
    bullet, mach_cone = _build_bullet_and_mach(col, mats)
    bullet_shards, impact_sparks = _build_bullet_shatter_and_sparks(col, mats)
    pliers_root, snap_flash = _build_steel_pliers_and_flash(col, mats)
    drop_shards, glass_powder, explosion_ring = _build_climax_detonation(col, mats, hero_drop_obj)
    if isinstance(local_roots, dict):
        local_roots.setdefault("bullet", bullet)
        local_roots.setdefault("pliers", pliers_root)
        local_roots.setdefault("explosion_ring", explosion_ring)
    return {
        "bullet": bullet, "mach_cone": mach_cone,
        "bullet_shards": bullet_shards, "impact_sparks": impact_sparks,
        "pliers_root": pliers_root, "tail_snap_flash": snap_flash,
        "drop_shards": drop_shards, "glass_powder": glass_powder, "explosion_ring": explosion_ring,
    }
