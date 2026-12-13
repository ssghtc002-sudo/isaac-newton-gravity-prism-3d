"""hero_c4_rubble.py — Violent Bench Obliteration, Bent Exposed Rebar, Star-Ray Scorch Crater & 96 Rubble Chunks (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA


def _build_exposed_rebar(col: Any, mats: dict[str, Any], root: Any, f_det: int) -> list[Any]:
    """10 jagged bent exposed dark steel rebar rods erupting from the obliterated concrete bench & piers."""
    bm = bmesh.new()
    specs = (
        ((-0.58, 0.08, 0.74), (-0.18, -0.14, 0.92), 0.14), ((-0.52, 0.22, 0.78), (-0.12, 0.34, 1.04), 0.16),
        ((-0.46, 0.14, 0.68), (-0.06, -0.04, 0.80), -0.10), (( 0.56, 0.10, 0.76), ( 0.16, -0.18, 0.96), 0.15),
        (( 0.50, 0.24, 0.72), ( 0.10, 0.36, 0.98), -0.12), (( 0.44, 0.16, 0.66), ( 0.06, 0.02, 0.78), 0.10),
        ((-0.72, 0.02, 0.44), (-0.98, -0.26, 0.68), 0.12), (( 0.74, 0.04, 0.46), ( 1.04, -0.24, 0.72), 0.14),
        ((-0.34, -0.12, 0.24), (-0.64, -0.44, 0.38), -0.08), (( 0.36, -0.10, 0.26), ( 0.68, -0.46, 0.40), 0.09),
    )
    for p0, p1, bend in specs:
        v0, v1 = Vector(p0), Vector(p1)
        mid = v0.lerp(v1, 0.52) + Vector((0.0, bend * 0.5, abs(bend)))
        for a, b in ((v0, mid), (mid, v1)):
            dv = b - a
            if dv.length > 1e-3:
                bmesh.ops.create_cone(
                    bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.0075, radius2=0.0065, depth=dv.length,
                    matrix=Matrix.Translation((a + b) * 0.5) @ dv.normalized().to_track_quat("Z", "X").to_matrix().to_4x4(),
                )
    me = bpy.data.meshes.new("VFX_Bench_Exposed_Rebar")
    if mats.get("parkerized_steel") is not None:
        me.materials.append(mats["parkerized_steel"])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("VFX_Bench_Exposed_Rebar", me)
    ob.parent = root
    col.objects.link(ob)
    SA.keyframe_visibility(ob, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return [ob]


def _build_fractured_bench_halves(col: Any, mats: dict[str, Any], root: Any, f_det: int) -> list[Any]:
    """Violently obliterate concrete bench slab at f=1398 into 4 jagged slabs + rebar + star-ray feathered crater."""
    for nm in ("Env_TestTable_TopSlab", "Env_TestTable_SteelRim"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            SA.keyframe_visibility(ob, [(1, f_det - 1)], C.TOTAL_FRAMES)
    for nm, dloc, drot in (
        ("Env_TestTable_Pier_L", (-0.34, 0.22, -0.10), (22.0, -34.0, 18.0)),
        ("Env_TestTable_Pier_R", ( 0.38, 0.30, -0.09), (-18.0, 30.0, -22.0)),
        ("Env_TestTable_SteelBrace", (0.08, -0.45, -0.22), (32.0, -18.0, 26.0)),
    ):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            l0, r0 = ob.location.copy(), ob.rotation_euler.copy()
            for f in (1, f_det, f_det + 12, 1398, 1455, 1548, 1680):
                u = 1.0 - math.exp(-max(0.0, (f - f_det) / float(C.FPS)) * 4.4) if f >= f_det else 0.0
                ob.location = l0 + Vector((dloc[0] * u, dloc[1] * u, dloc[2] * u))
                ob.rotation_euler = Euler((r0.x + math.radians(drot[0] * u), r0.y + math.radians(drot[1] * u), r0.z + math.radians(drot[2] * u)), "XYZ")
                ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)

    parts: list[Any] = []
    tb_y, tb_d, top_t = 0.13, 0.68, 0.140
    # 4 violently blasted jagged concrete slab chunks (2 outer tumbling + 2 central vaulted flying slabs at f=1398)
    slab_specs = (
        ("OuterL", -0.66, 0.62, (-0.72, -0.42, -0.68), (38.0, -54.0, 28.0), 0.36),
        ("OuterR",  0.66, 0.62, ( 0.68,  0.34, -0.64), (-28.0, 48.0, -34.0), 0.32),
        ("MidL",   -0.22, 0.44, (-1.18, -1.42, -0.78), (112.0, -86.0, 64.0), 0.92),
        ("MidR",    0.22, 0.44, ( 1.04, -1.16, -0.76), (-98.0, 92.0, -78.0), 0.86),
    )
    for tag, x0, wx, dloc, drot, lift in slab_specs:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=4, use_grid_fill=True)
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            jag = 0.048 * math.sin(uy * 14.0 + uz * 18.0 + x0 * 7.0) + 0.024 * math.cos(ux * 19.0 - uy * 23.0)
            v.co = Vector((x0 + ux * wx + jag * (0.4 + 0.6 * abs(ux)), tb_y + uy * tb_d * 0.92 + jag * 0.35, (C.BENCH_TOP_Z - top_t * 0.5) + uz * top_t))
        for fa in bm.faces:
            fa.material_index = 1 if abs(fa.calc_center_median().x) < 0.42 else 0
        me = bpy.data.meshes.new(f"VFX_Table_Slab_Fractured_{tag}")
        for mk in ("concrete_table_macro", "concrete_scorched_crater"):
            if mats.get(mk) is not None:
                me.materials.append(mats[mk])
        bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"VFX_Table_Slab_Fractured_{tag}", me)
        ob.parent = root; col.objects.link(ob)
        for f in sorted(set([f_det, f_det + 8, f_det + 18, 1398, 1435, 1485, 1548, 1680])):
            dt = max(0.0, (f - f_det) / float(C.FPS))
            u = 1.0 - math.exp(-dt * 4.8)
            arc = lift * math.sin(math.pi * min(1.0, dt * 1.12)) * math.exp(-dt * 0.45)
            ob.location = Vector((dloc[0] * u, dloc[1] * u, max(-0.78, dloc[2] * u + arc)))
            ob.rotation_euler = Euler((math.radians(drot[0] * u), math.radians(drot[1] * u), math.radians(drot[2] * u)), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        parts.append(ob)

    parts.extend(_build_exposed_rebar(col, mats, root, f_det))

    # Alpha-feathered irregular star-ray radial scorch disc (r=3.10m mesh, fades to 0.0 by r=1.6..2.8m, ZERO circular edge)
    bm_cr = bmesh.new()
    segs, rings = 48, 6
    ctr_v = bm_cr.verts.new((0.0, 0.0, 0.004))
    rv = [[bm_cr.verts.new((3.10 * (ri / float(rings)) * math.cos(2.0 * math.pi * si / segs), 3.10 * (ri / float(rings)) * math.sin(2.0 * math.pi * si / segs), 0.004)) for si in range(segs)] for ri in range(1, rings + 1)]
    for si in range(segs):
        s2 = (si + 1) % segs
        bm_cr.faces.new((ctr_v, rv[0][si], rv[0][s2]))
        for ri in range(rings - 1):
            bm_cr.faces.new((rv[ri][si], rv[ri + 1][si], rv[ri + 1][s2], rv[ri][s2]))
    me_cr = bpy.data.meshes.new("VFX_Blast_Crater_Scorch")
    if mats.get("blast_crater_scorch") is not None:
        me_cr.materials.append(mats["blast_crater_scorch"])
    bm_cr.to_mesh(me_cr); bm_cr.free()
    cr = bpy.data.objects.new("VFX_Blast_Crater_Scorch", me_cr)
    cr.parent, cr.location = root, Vector((0.0, 0.14, 0.002))
    col.objects.link(cr)
    SA.keyframe_visibility(cr, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return [*parts, cr]


def _make_concrete_chunk_protos(mats: dict[str, Any]) -> list[Any]:
    specs = (
        ("VFX_Concrete_Chunk_Proto_0", (0.072, 0.046, 0.032), "concrete_table_macro", 0.38),
        ("VFX_Concrete_Chunk_Proto_1", (0.058, 0.052, 0.040), "concrete_scorched_crater", 0.44),
        ("VFX_Concrete_Chunk_Proto_2", (0.088, 0.038, 0.026), "concrete_cracked_wall", 0.40),
    )
    protos: list[Any] = []
    for idx, (nm, dims, mat_key, jag) in enumerate(specs):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for vi, v in enumerate(bm.verts):
            f1 = 1.0 + jag * math.sin(vi * 2.7 + idx * 1.9) * math.cos(vi * 1.4 - idx)
            v.co = Vector((v.co.x * dims[0] * f1, v.co.y * dims[1] * f1, v.co.z * dims[2] * f1))
        me = bpy.data.meshes.new(nm)
        if mats.get(mat_key) is not None:
            me.materials.append(mats[mat_key])
        bm.to_mesh(me); bm.free()
        protos.append(me)
    return protos


def animate_aftermath_destruction(col: Any, mats: dict[str, Any], root: Any, env_info: dict[str, Any] | None) -> list[Any]:
    """Obliterate bench, topple cinder blocks/drums + 96 dense asymmetric crushed concrete chunks across foreground pad."""
    f_det = C.EV["c4_detonation_boom"]
    bench_parts = _build_fractured_bench_halves(col, mats, root, f_det)
    if env_info:
        props = env_info.get("props") or {}
        cb_trajs = (
            (-1.28, 0.42, 0.09, ( 92.0, -48.0,  36.0)), ( 1.04, 0.78, 0.11, (-84.0,  64.0, -52.0)),
            (-0.62, 0.56, 0.10, ( 88.0,  28.0,  72.0)), (-1.12, 0.92, 0.12, (-96.0, -74.0,  44.0)),
            ( 0.74, 0.34, 0.10, ( 86.0, -56.0, -68.0)), ( 1.36, 0.88, 0.11, (-92.0,  42.0,  84.0)),
        )
        for idx, cb in enumerate(props.get("cinder_block_target", ())):
            loc0, rot0 = cb.location.copy(), cb.rotation_euler.copy()
            dx, dy, z_end, drot = cb_trajs[idx % len(cb_trajs)]
            for f in (1, f_det, f_det + 14, 1398, 1455, 1548, 1680):
                u = 1.0 - math.exp(-max(0.0, (f - f_det) / float(C.FPS)) * 3.2) if f >= f_det else 0.0
                arc = (0.34 + 0.16 * (idx % 3)) * math.sin(math.pi * min(1.0, u))
                cb.location = Vector((loc0.x + dx * u, loc0.y + dy * u, max(z_end, C.lerp(loc0.z, z_end, u) + arc)))
                cb.rotation_euler = Euler((rot0.x + math.radians(drot[0] * u), rot0.y + math.radians(drot[1] * u), rot0.z + math.radians(drot[2] * u)), "XYZ")
                cb.keyframe_insert("location", frame=f); cb.keyframe_insert("rotation_euler", frame=f)
        for idx, dr in enumerate(props.get("explosive_steel_drum", ())):
            loc0, rot0 = dr.location.copy(), dr.rotation_euler.copy()
            sgn = -1.0 if loc0.x < 0.0 else 1.0
            for f in (1, f_det, f_det + 18, 1470, 1548, 1680):
                u = C.smoothstep(float(f_det + 5), 1540.0, float(f))
                dr.location = Vector((loc0.x + sgn * (0.55 + 0.18 * idx) * u, loc0.y + 0.48 * u, max(0.0, loc0.z + 0.30 * u)))
                dr.rotation_euler = Euler((rot0.x + math.radians((84.0 + 14.0 * idx) * u), rot0.y + math.radians(sgn * 70.0 * u), rot0.z), "XYZ")
                dr.keyframe_insert("location", frame=f); dr.keyframe_insert("rotation_euler", frame=f)

    protos = _make_concrete_chunk_protos(mats)
    debris: list[Any] = list(bench_parts)
    for idx in range(96):
        ob = bpy.data.objects.new(f"VFX_Concrete_Chunk_{idx:02d}", protos[idx % len(protos)])
        ob.parent = root; col.objects.link(ob)
        is_fg = idx >= 58  # 38 chunks blasted forward/sideways onto foreground concrete pad
        ang = ((idx * 2.39996) % (2.0 * math.pi)) if not is_fg else (-math.pi * 0.88 + ((idx - 58) / 38.0) * math.pi * 0.76 + 0.14 * math.sin(idx * 3.1))
        spd = (2.2 + (idx % 8) * 0.56) if not is_fg else (1.45 + (idx % 7) * 0.42)
        ox, oy, oz = 0.48 * math.cos(ang * 1.7) * ((idx % 5) / 4.0), 0.08 + 0.22 * math.sin(ang * 1.3), 0.78 + 0.20 * ((idx % 4) / 3.0)
        vx, vy = spd * math.cos(ang), (0.42 * spd * math.sin(ang) + 0.28) if not is_fg else (spd * math.sin(ang) - 0.55)
        vz = (2.15 + (idx % 7) * 0.58) if not is_fg else (1.35 + (idx % 5) * 0.36)
        sc = (0.48 + 0.96 * ((idx % 6) / 5.0)) * (1.15 if is_fg and (idx % 3 == 0) else 0.95)
        ob.scale = (sc, sc * (0.76 + 0.16 * (idx % 3)), sc * (0.64 + 0.18 * ((idx + 1) % 3)))
        f0 = f_det + 1 + (idx % 4)
        for f in range(f0, C.TOTAL_FRAMES + 1, 8):
            t_raw = (f - f0) / float(C.FPS)
            t = t_raw if t_raw < 0.58 else 0.58 + (t_raw - 0.58) * 0.34
            z_raw = oz + vz * t - 4.70 * t * t
            z_pos = z_raw if z_raw >= 0.032 else (0.032 + abs(z_raw - 0.032) * 0.16 * math.exp(-max(0.0, t - 0.75) * 2.8))
            ob.location = Vector((ox + vx * t, oy + vy * t, max(0.028, z_pos)))
            ob.rotation_euler = Euler((t * (6.2 + (idx % 5) * 0.9), t * (4.8 - (idx % 4) * 0.8), t * (5.1 + (idx % 3))), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f0, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        debris.append(ob)
    return debris
