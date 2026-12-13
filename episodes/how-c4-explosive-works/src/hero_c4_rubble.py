"""hero_c4_rubble.py — Violent Bench Obliteration, Bent Exposed Rebar, Star-Ray Scorch Crater & 96 Rubble Chunks (<= 350 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector, noise as mnoise  # type: ignore[import-not-found]

import c4_contract as C
import studio_animation as SA


def _build_exposed_rebar(col: Any, mats: dict[str, Any], root: Any, f_det: int) -> list[Any]:
    """10 jagged asymmetric bent dark steel rebar rods erupting from the obliterated concrete bench & piers."""
    bm = bmesh.new()
    specs = (
        ((-0.62, 0.06, 0.72), (-0.16, -0.18, 0.94), 0.14), ((-0.48, 0.26, 0.76), (-0.08, 0.36, 1.06), 0.17),
        ((-0.42, 0.12, 0.64), (-0.04, -0.06, 0.78), -0.11), (( 0.58, 0.14, 0.78), ( 0.20, -0.14, 0.98), 0.15),
        (( 0.46, 0.28, 0.70), ( 0.08, 0.38, 0.95), -0.13), (( 0.38, 0.18, 0.62), ( 0.04, 0.04, 0.74), 0.09),
        ((-0.78, 0.04, 0.42), (-1.06, -0.30, 0.66), 0.13), (( 0.70, 0.08, 0.48), ( 0.98, -0.20, 0.74), 0.15),
        ((-0.38, -0.14, 0.22), (-0.70, -0.48, 0.36), -0.09), (( 0.32, -0.08, 0.28), ( 0.62, -0.42, 0.42), 0.10),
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
    if mats.get("parkerized_steel") is not None: me.materials.append(mats["parkerized_steel"])
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("VFX_Bench_Exposed_Rebar", me); ob.parent = root; col.objects.link(ob)
    SA.keyframe_visibility(ob, [(max(f_det + 72, 1435), C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return [ob]


def _build_angular_shard_bm(dims: tuple[float, float, float], seed: float) -> Any:
    """Sharp angular fractured concrete shard via 7 cleavage bisect planes + aggregate micro-chip + 2-seg edge bevel."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0] * 1.26, v.co.y * dims[1] * 1.26, v.co.z * dims[2] * 1.26))
    # 7 asymmetric cleavage fracture planes creating crisp angular shattered concrete silhouettes
    planes = (
        (Vector((math.cos(seed * 1.7), math.sin(seed * 2.3), 0.58)).normalized(), 0.64),
        (Vector((-math.sin(seed * 2.9), math.cos(seed * 1.3), -0.46)).normalized(), 0.62),
        (Vector((0.42 * math.cos(seed * 1.1), -0.68, 0.60)).normalized(), 0.66),
        (Vector((-0.66, -0.48 * math.sin(seed * 1.9), 0.52)).normalized(), 0.68),
        (Vector((0.72, 0.54, -0.38 * math.cos(seed * 2.1))).normalized(), 0.65),
        (Vector((-0.34, 0.78, 0.44 * math.sin(seed * 2.7))).normalized(), 0.63),
        (Vector((0.28 * math.sin(seed * 3.1), -0.32, -0.88)).normalized(), 0.60),
    )
    for ci, (nrm, frac) in enumerate(planes):
        ext = math.sqrt((nrm.x * dims[0]) ** 2 + (nrm.y * dims[1]) ** 2 + (nrm.z * dims[2]) ** 2)
        off_d = ext * (frac + 0.14 * math.sin(seed * 3.7 + ci * 1.9))
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=nrm * off_d, plane_no=nrm, clear_outer=True)
        cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid]
        if cut_edges:
            bmesh.ops.edgeloop_fill(bm, edges=cut_edges)
    if bm.faces:
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-4)
    bm.normal_update()
    sharp_edges = [e for e in bm.edges if e.is_valid and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.42]
    if sharp_edges:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=max(0.0010, min(dims) * 0.025), segments=1, affect="EDGES", clamp_overlap=True)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    off = Vector((seed * 3.17, seed * -2.41 + 1.3, seed * 1.83 - 0.7))
    d_min = max(0.02, min(dims))
    amp_macro, amp_pit = C.clamp(d_min * 0.088, 0.0032, 0.0110), C.clamp(d_min * 0.036, 0.0014, 0.0046)
    for v in bm.verts:
        p_s = v.co * (1.0 / d_min)
        n_mac = mnoise.fractal(p_s * 1.85 + off, 0.65, 2.15, 3)
        n_pit = mnoise.noise(p_s * 5.2 + off * 1.7)
        v.co += v.normal * (amp_macro * n_mac + amp_pit * n_pit)
    bm.normal_update()
    crease_edges = [e for e in bm.edges if e.is_valid and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35.0)]
    if crease_edges:
        bmesh.ops.split_edges(bm, edges=crease_edges)
    bm.normal_update()
    return bm


def _make_jagged_chunk_mesh(name: str, dims: tuple[float, float, float], seed: float, blast_dir: Vector, mats: dict[str, Any]) -> Any:
    """Crisp flat-faceted fractured concrete slab shard (split_edges >35deg + use_smooth=False)."""
    bm = _build_angular_shard_bm(dims, seed)
    bdir = blast_dir.normalized() if blast_dir.length > 1e-4 else Vector((0.0, 0.0, 1.0))
    for fa in list(bm.faces):
        fa.material_index = 0 if (fa.normal.dot(bdir) > -0.25 or fa.normal.z > 0.20) else 1
    me = bpy.data.meshes.new(name)
    for mk in ("concrete_scorched_crater", "concrete_rubble_charred"):
        if mats.get(mk) is not None:
            me.materials.append(mats[mk])
    bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    return me


def _beat4a_sharp_t(f: int, f0: int, pull_back: float = 0.0) -> float:
    """Damp Beat-4A motion-blur velocity & pull closest shards into crisp DoF at f=1398 (identical to t_raw for f>=1480)."""
    t_raw = max(0.0, (f - f0) / float(C.FPS))
    u_rec = C.smoothstep(1408.0, 1480.0, float(f))
    dt_b = (float(f) - 1398.0) / float(C.FPS)
    bell = math.exp(-0.5 * ((float(f) - 1398.0) / 7.5) ** 2)
    return max(0.0, t_raw - (0.50 * dt_b * bell) - (pull_back * t_raw * (1.0 - u_rec)))


def _ballistic_chunk_pose(
    p0: Vector, v0: Vector, w0_deg: tuple[float, float, float], dt: float, rest_z: float,
) -> tuple[Vector, Euler]:
    """Ballistic airborne flight at f=1398 -> single damped bounce & frictional skid settling before f=1548."""
    g = 7.4
    a, b, c = 0.5 * g, -v0.z, rest_z - p0.z
    t_hit = (-b + math.sqrt(max(0.0, b * b - 4.0 * a * c))) / (2.0 * a)
    if dt <= t_hit:
        pos = Vector((p0.x + v0.x * dt, p0.y + v0.y * dt, p0.z + v0.z * dt - 0.5 * g * dt * dt))
        rot_t = dt
    else:
        ts = dt - t_hit
        slide = (1.0 - math.exp(-4.2 * ts)) / 4.2
        vz_imp = abs(v0.z - g * t_hit) * 0.22
        t_b = 2.0 * vz_imp / g
        z = (rest_z + vz_imp * ts - 0.5 * g * ts * ts) if ts < t_b else rest_z
        pos = Vector((p0.x + v0.x * (t_hit + 0.30 * slide), p0.y + v0.y * (t_hit + 0.30 * slide), max(rest_z, z)))
        rot_t = t_hit + 0.22 * slide
    rot = Euler((math.radians(w0_deg[0] * rot_t), math.radians(w0_deg[1] * rot_t), math.radians(w0_deg[2] * rot_t)), "XYZ")
    return pos, rot


def _build_fractured_bench_halves(col: Any, mats: dict[str, Any], root: Any, f_det: int) -> list[Any]:
    """Obliterate ALL 7 intact bench/pier/foot slabs into 10 strictly asymmetric charred jagged chunks + rebar + crater."""
    for nm in (
        "Env_TestTable_TopSlab", "Env_TestTable_SteelRim", "Env_TestTable_SteelBrace",
        "Env_TestTable_Pier_L", "Env_TestTable_Pier_R",
        "Env_TestTable_Foot_L", "Env_TestTable_Foot_R",
    ):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            SA.keyframe_visibility(ob, [(1, f_det - 1)], C.TOTAL_FRAMES)

    parts: list[Any] = []
    chunk_specs = (
        ("A", (-0.42, -0.04, 0.86), (-1.15, -1.55, 2.35), ( 170.0, -210.0,  125.0), (0.20, 0.15, 0.095), 0.068,  1.3),
        ("B", ( 0.36,  0.04, 0.88), ( 1.32, -1.12, 2.68), (-195.0,  160.0, -145.0), (0.21, 0.15, 0.110), 0.068,  2.7),
        ("C", (-0.12, -0.08, 0.84), (-0.48, -1.95, 1.95), ( 225.0,  130.0, -180.0), (0.17, 0.13, 0.078), 0.058,  4.1),
        ("D", ( 0.16, -0.06, 0.86), ( 0.24, -2.35, 1.75), (-155.0, -240.0,  105.0), (0.18, 0.13, 0.078), 0.055,  5.4),
        ("E", (-0.58,  0.10, 0.84), (-1.42, -0.78, 1.85), ( 140.0, -175.0,  205.0), (0.20, 0.14, 0.095), 0.064,  6.8),
        ("F", ( 0.52, -0.02, 0.85), ( 1.10, -0.82, 2.55), (-210.0,  125.0,  165.0), (0.16, 0.12, 0.076), 0.054,  8.2),
        ("G", (-0.22,  0.08, 0.86), (-0.86, -1.10, 3.15), ( 250.0, -185.0, -110.0), (0.15, 0.12, 0.078), 0.055,  9.6),
        ("H", (-0.82,  0.06, 0.48), (-0.28, -2.45, 2.75), ( 155.0, -175.0,  112.0), (0.21, 0.15, 0.105), 0.074, 11.4),
        ("I", ( 0.72,  0.14, 0.52), ( 1.32, -2.12, 2.48), (-170.0,  142.0, -150.0), (0.19, 0.14, 0.098), 0.072, 13.7),
        ("J", (-0.34,  0.18, 0.44), (-0.42, -1.86, 2.90), ( 205.0,  118.0, -178.0), (0.20, 0.14, 0.096), 0.064, 16.2),
    )
    slab_4a = {
        "A": ( 0.00, 0.65, -0.38, 0.90), "B": ( 0.08, 0.30,  0.55, 0.92), "C": (-0.04, -0.06, -0.05, 0.88),
        "D": ( 0.04, 0.12, -0.44, 0.80), "E": (-0.06, 0.48, -0.24, 0.88), "F": ( 0.06,  0.50, -0.42, 0.86),
        "G": (-0.08, 0.28,  0.66, 0.92), "H": (-0.10,-0.28, -0.34, 0.84), "I": ( 0.04,  0.38, -0.36, 0.78),
        "J": ( 0.02, 0.58, -0.26, 0.86),
    }
    chunk_frames = sorted(set(list(range(f_det, 1560, 4)) + list(range(1392, 1405, 2)) + [1548, 1680]))
    for tag, p0_t, v0_t, w0_d, dims, rz, seed in chunk_specs:
        p0, v0 = Vector(p0_t), Vector(v0_t)
        me = _make_jagged_chunk_mesh(f"VFX_Table_Slab_Fractured_{tag}", dims, seed, Vector(C.C4_POS) - p0, mats)
        ob = bpy.data.objects.new(f"VFX_Table_Slab_Fractured_{tag}", me)
        ob.parent = root; col.objects.link(ob)
        pb, (dx4, dy4, dz4, sc4) = 0.12 if tag in ("C", "D", "H", "I") else 0.06, slab_4a[tag]
        for f in chunk_frames:
            pos, rot = _ballistic_chunk_pose(p0, v0, w0_d, _beat4a_sharp_t(f, f_det, pb), rz)
            b4 = C.smoothstep(float(f_det), 1378.0, float(f)) * (1.0 - C.smoothstep(1408.0, 1480.0, float(f)))
            ob.location = Vector((pos.x + dx4 * b4, pos.y + dy4 * b4, max(rz, pos.z + dz4 * b4)))
            ob.rotation_euler, s_k = rot, C.lerp(1.0, sc4, b4)
            ob.scale = (s_k, s_k, s_k)
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f); ob.keyframe_insert("scale", frame=f)
        SA.keyframe_visibility(ob, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        parts.append(ob)

    parts.extend(_build_exposed_rebar(col, mats, root, f_det))

    bm_cr = bmesh.new()
    segs, rings = 56, 8
    ctr_v = bm_cr.verts.new((0.0, 0.0, 0.004))
    rv = [[bm_cr.verts.new((4.35 * (ri / float(rings)) * math.cos(2.0 * math.pi * si / segs), 4.35 * (ri / float(rings)) * math.sin(2.0 * math.pi * si / segs), 0.004)) for si in range(segs)] for ri in range(1, rings + 1)]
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
    cr.parent, cr.location = root, Vector((-0.08, -0.24, 0.004))
    col.objects.link(cr)
    SA.keyframe_visibility(cr, [(f_det, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
    return [*parts, cr]


def _make_concrete_chunk_protos(mats: dict[str, Any]) -> list[Any]:
    """4 crisp flat-faceted fractured concrete shard prototypes (split_edges >35deg + use_smooth=False)."""
    specs = (
        ("VFX_Concrete_Chunk_Proto_0", (0.074, 0.048, 0.034), "concrete_rubble_charred", 2.3),
        ("VFX_Concrete_Chunk_Proto_1", (0.060, 0.052, 0.042), "concrete_scorched_crater", 5.7),
        ("VFX_Concrete_Chunk_Proto_2", (0.088, 0.040, 0.028), "concrete_scorched_crater", 9.1),
        ("VFX_Concrete_Chunk_Proto_3", (0.068, 0.054, 0.036), "concrete_scorched_crater", 13.4),
    )
    protos: list[Any] = []
    for nm, dims, mat_key, seed in specs:
        bm = _build_angular_shard_bm(dims, seed)
        me = bpy.data.meshes.new(nm)
        if mats.get(mat_key) is not None:
            me.materials.append(mats[mat_key])
        bm.to_mesh(me); bm.free()
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        protos.append(me)
    return protos


def _build_beat4a_splinters_and_wisps(col: Any, mats: dict[str, Any], root: Any, f_det: int, protos: list[Any]) -> list[Any]:
    """168 Beat-4A-only crisp angular concrete chips, splinters & micro-pebbles across y=48%..76% (hidden f=1540)."""
    out: list[Any] = []
    for i in range(168):
        sp = bpy.data.objects.new(f"VFX_Concrete_Gravel_Splinter_{i:03d}", protos[i % len(protos)])
        sp.parent = root; col.objects.link(sp); tier = i % 3
        ang = -math.pi * 0.96 + ((i % 56) / 55.0) * math.pi * 0.92 + 0.14 * math.sin(i * 4.3)
        spd = (1.15 + (i % 7) * 0.34) if tier == 0 else ((1.65 + (i % 8) * 0.42) if tier == 1 else (1.95 + (i % 6) * 0.44))
        ox, oy = 0.56 * math.cos(ang * 1.35 + tier * 0.5), -0.05 + 0.24 * math.sin(i * 2.1)
        oz = (0.28 + 0.36 * ((i % 5) / 4.0)) if tier == 0 else ((0.64 + 0.44 * ((i % 6) / 5.0)) if tier == 1 else (0.98 + 0.46 * ((i % 5) / 4.0)))
        vx, vy = spd * math.cos(ang) * (1.05 if tier != 0 else 0.92), spd * math.sin(ang) * 0.72 - (0.88 if tier == 0 else (0.64 if tier == 1 else 0.32))
        vz = (0.68 + (i % 5) * 0.32) if tier == 0 else ((1.22 + (i % 6) * 0.46) if tier == 1 else (1.68 + (i % 5) * 0.48))
        sc, f0 = (0.09 + 0.11 * ((i % 5) / 4.0)) if tier == 0 else ((0.14 + 0.18 * ((i % 6) / 5.0)) if tier == 1 else (0.11 + 0.14 * ((i % 4) / 3.0))), f_det + 1 + (i % 6)
        sp.scale = (sc, sc * (0.64 + 0.24 * (i % 2)), sc * (0.42 + 0.26 * ((i + 1) % 2)))
        for f in sorted(set(list(range(f0, 1541, 10)) + [1394, 1396, 1398, 1400, 1402])):
            t = _beat4a_sharp_t(f, f0, 0.08 if tier == 0 else 0.04)
            sp.location, sp.rotation_euler = Vector((ox + vx * t, oy + vy * t, max(0.015, oz + vz * t - 4.70 * t * t))), Euler((t * (5.2 + i % 5), t * (4.1 - i % 4), t * (4.6 + i % 4)), "XYZ")
            sp.keyframe_insert("location", frame=f); sp.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(sp, [(f0, 1540)], C.TOTAL_FRAMES); out.append(sp)
    return out


def _key_beat4a_shard_lighting(mats: dict[str, Any], env_info: dict[str, Any] | None, f_det: int) -> None:
    """Suppress frontal fills, enable crisp backlit shard PBR, pad/crater scorch & sandbag scorch ONLY during Beat 4A."""
    lights = (env_info or {}).get("lights") or {}
    for lkey, e_norm, e_blast in (("macro_fill", 42.0, 0.0), ("range_fill", 26.0, 8.0), ("pad_bounce", 14.0, 4.0)):
        lobj = lights.get(lkey)
        if lobj is not None and getattr(lobj, "data", None) is not None:
            for f, val in ((1, e_norm), (f_det - 1, e_norm), (f_det, e_blast), (1460, e_blast), (1525, e_norm), (C.TOTAL_FRAMES, e_norm)):
                lobj.data.energy = float(val); lobj.data.keyframe_insert("energy", frame=int(f))
    for mk, n_name in (("concrete_scorched_crater", "Beat4A_Backlit_Char"), ("concrete_rubble_charred", "Beat4A_Backlit_Char"), ("sandbag_burlap", "Beat4A_Sandbag_Scorch"), ("concrete_test_slab", "Beat4A_Pad_Scorch"), ("blast_crater_scorch", "Beat4A_Pad_Scorch")):
        mat = mats.get(mk)
        node = mat.node_tree.nodes.get(n_name) if (mat and mat.use_nodes and mat.node_tree) else None
        if node is not None:
            for f, val in ((1, 0.0), (f_det - 1, 0.0), (f_det, 1.0), (1460, 1.0), (1520, 0.0), (C.TOTAL_FRAMES, 0.0)):
                node.outputs[0].default_value = float(val); node.outputs[0].keyframe_insert("default_value", frame=int(f))


def animate_aftermath_destruction(col: Any, mats: dict[str, Any], root: Any, env_info: dict[str, Any] | None) -> list[Any]:
    """Obliterate bench, hide/scorch center sandbags during Beat 4A, scatter props + 96 shards + 168 gravel splinters."""
    f_det = C.EV["c4_detonation_boom"]
    _key_beat4a_shard_lighting(mats, env_info, f_det)
    bench_parts = _build_fractured_bench_halves(col, mats, root, f_det)
    if env_info:
        props = env_info.get("props") or {}
        for sb in props.get("sandbag_barricade", ()):
            if sb.name.endswith("_2"):
                for ob_s in (sb, *sb.children_recursive): SA.keyframe_visibility(ob_s, [(1, f_det - 1), (1481, C.TOTAL_FRAMES)], C.TOTAL_FRAMES)
        cb_trajs = ((-1.28, 0.42, 0.09, (92.0, -48.0, 36.0)), (1.04, 0.78, 0.11, (-84.0, 64.0, -52.0)), (-0.62, 0.56, 0.10, (88.0, 28.0, 72.0)), (-1.12, 0.92, 0.12, (-96.0, -74.0, 44.0)), (0.74, 0.34, 0.10, (86.0, -56.0, -68.0)), (1.36, 0.88, 0.11, (-92.0, 42.0, 84.0)))
        for idx, cb in enumerate(props.get("cinder_block_target", ())):
            loc0, rot0, (dx, dy, z_end, drot) = cb.location.copy(), cb.rotation_euler.copy(), cb_trajs[idx % len(cb_trajs)]
            for f in (1, f_det, f_det + 14, 1398, 1455, 1548, 1680):
                u = 1.0 - math.exp(-max(0.0, (f - f_det) / float(C.FPS)) * 3.2) if f >= f_det else 0.0
                cb.location = Vector((loc0.x + dx * u, loc0.y + dy * u, max(z_end, C.lerp(loc0.z, z_end, u) + (0.34 + 0.16 * (idx % 3)) * math.sin(math.pi * min(1.0, u)))))
                cb.rotation_euler = Euler((rot0.x + math.radians(drot[0] * u), rot0.y + math.radians(drot[1] * u), rot0.z + math.radians(drot[2] * u)), "XYZ")
                cb.keyframe_insert("location", frame=f); cb.keyframe_insert("rotation_euler", frame=f)
        drum_specs = ((-0.62, 0.48, 0.30, (86.0, -76.0, 18.0), f_det + 1.0, 1432.0), (0.14, 0.34, 0.04, (22.0, 26.0, -34.0), f_det + 24.0, 1540.0), (0.60, 0.68, 0.28, (94.0, 62.0, -24.0), f_det + 10.0, 1495.0))
        for idx, dr in enumerate(props.get("explosive_steel_drum", ())):
            loc0, rot0, (dx, dy, dz, drot, f0_d, f1_d) = dr.location.copy(), dr.rotation_euler.copy(), drum_specs[idx % len(drum_specs)]
            for f in (1, f_det, f_det + 14, 1398, 1445, 1548, 1680):
                u = C.smoothstep(f0_d, f1_d, float(f))
                dr.location, dr.rotation_euler = Vector((loc0.x + dx * u, loc0.y + dy * u, max(0.0, loc0.z + dz * u))), Euler((rot0.x + math.radians(drot[0] * u), rot0.y + math.radians(drot[1] * u), rot0.z + math.radians(drot[2] * u)), "XYZ")
                dr.keyframe_insert("location", frame=f); dr.keyframe_insert("rotation_euler", frame=f)
        for ab in props.get("ordnance_ammo_box", ()):
            if ab.name == "Env_AmmoBox_TableEdge":
                l0, r0 = ab.location.copy(), ab.rotation_euler.copy()
                for f in (1, f_det, f_det + 16, 1398, 1445, 1548, 1680):
                    u = 1.0 - math.exp(-max(0.0, (f - f_det) / float(C.FPS)) * 3.4) if f >= f_det else 0.0
                    ab.location = Vector((l0.x - 0.62 * u, l0.y - 0.58 * u, max(0.0, C.lerp(l0.z, 0.0, u) + 0.28 * math.sin(math.pi * min(1.0, u)))))
                    ab.rotation_euler = Euler((r0.x - math.radians(78.0 * u), r0.y + math.radians(42.0 * u), r0.z + math.radians(110.0 * u)), "XYZ")
                    ab.keyframe_insert("location", frame=f); ab.keyframe_insert("rotation_euler", frame=f)
        for cr_ob in props.get("demolition_military_crate", ()):
            if cr_ob.name == "Env_MilCrate_E0":
                l0, r0 = cr_ob.location.copy(), cr_ob.rotation_euler.copy()
                for f in (1, f_det, 1460, 1548, 1680):
                    u = C.smoothstep(float(f_det + 4), 1480.0, float(f))
                    cr_ob.location, cr_ob.rotation_euler = Vector((l0.x + 0.24 * u, l0.y + 0.22 * u, l0.z)), Euler((r0.x, r0.y, r0.z - math.radians(26.0 * u)), "XYZ")
                    cr_ob.keyframe_insert("location", frame=f); cr_ob.keyframe_insert("rotation_euler", frame=f)
        for ws in props.get("explosive_warning_sign", ()):
            r0 = ws.rotation_euler.copy()
            for f in (1, f_det, 1440, 1548, 1680):
                u = C.smoothstep(float(f_det + 6), 1455.0, float(f))
                ws.rotation_euler = Euler((r0.x + math.radians(7.0 * u), r0.y - math.radians(9.0 * u), r0.z + math.radians(5.0 * u)), "XYZ")
                ws.keyframe_insert("rotation_euler", frame=f)

    protos, debris = _make_concrete_chunk_protos(mats), list(bench_parts)
    hero_fg_ids = {68, 69, 74, 75, 76, 80, 81, 82, 83, 89}
    for idx in range(96):
        ob = bpy.data.objects.new(f"VFX_Concrete_Chunk_{idx:02d}", protos[idx % len(protos)])
        ob.parent = root; col.objects.link(ob); is_fg = idx >= 58
        ang = ((idx * 2.39996) % (2.0 * math.pi)) if not is_fg else (-math.pi * 0.88 + ((idx - 58) / 38.0) * math.pi * 0.76 + 0.14 * math.sin(idx * 3.1))
        spd = (2.2 + (idx % 8) * 0.56) if not is_fg else (1.45 + (idx % 7) * 0.42)
        ox, oy, oz = 0.48 * math.cos(ang * 1.7) * ((idx % 5) / 4.0), 0.08 + 0.22 * math.sin(ang * 1.3), 0.78 + 0.20 * ((idx % 4) / 3.0)
        vx, vy = spd * math.cos(ang), (0.42 * spd * math.sin(ang) + 0.28) if not is_fg else (spd * math.sin(ang) - 0.55)
        vz = (2.15 + (idx % 7) * 0.58) if not is_fg else (1.35 + (idx % 5) * 0.36)
        sc = (0.48 + 0.96 * ((idx % 6) / 5.0)) * (1.15 if is_fg and (idx % 3 == 0) else 0.95)
        ob.scale = (sc, sc * (0.76 + 0.16 * (idx % 3)), sc * (0.64 + 0.18 * ((idx + 1) % 3)))
        f0, pb = f_det + 1 + (idx % 4), (0.22 if idx in hero_fg_ids else (0.08 if is_fg else 0.0))
        # Beat-4A-only 3-plane depth/height stagger (b4==0 for f>=1480 -> 100% locked f=1548): veiled in dust / high arc / low scatter
        m4 = idx % 3
        dy4 = (0.78 + 0.28 * (idx % 4) / 3.0) if (is_fg and m4 == 0) else ((0.32 if m4 == 1 else -0.18) if is_fg else 0.0)
        dz4 = (0.58 + 0.42 * ((idx % 5) / 4.0)) if (is_fg and m4 == 1) else ((-0.26 - 0.22 * ((idx % 4) / 3.0)) if (is_fg and m4 == 2) else (-0.18 if is_fg else 0.0))
        for f in sorted(set(list(range(f0, C.TOTAL_FRAMES + 1, 8)) + [1394, 1396, 1398, 1400, 1402])):
            if f < f0: continue
            t_raw = _beat4a_sharp_t(f, f0, pb)
            t = t_raw if t_raw < 0.58 else 0.58 + (t_raw - 0.58) * 0.34
            z_raw = oz + vz * t - 4.70 * t * t
            z_pos = z_raw if z_raw >= 0.032 else (0.032 + abs(z_raw - 0.032) * 0.16 * math.exp(-max(0.0, t - 0.75) * 2.8))
            b4 = C.smoothstep(float(f_det), 1378.0, float(f)) * (1.0 - C.smoothstep(1408.0, 1480.0, float(f)))
            ob.location = Vector((ox + vx * t, oy + vy * t + dy4 * b4, max(0.028, z_pos + dz4 * b4)))
            ob.rotation_euler = Euler((t * (6.2 + (idx % 5) * 0.9), t * (4.8 - (idx % 4) * 0.8), t * (5.1 + (idx % 3))), "XYZ")
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(ob, [(f0, C.TOTAL_FRAMES)], C.TOTAL_FRAMES); debris.append(ob)
    import hero_c4_beat4a_fx as B4FX
    debris.extend(_build_beat4a_splinters_and_wisps(col, mats, root, f_det, protos) + B4FX.build_beat4a_fg_grit_and_wisps(col, mats, root, f_det, protos))
    return debris
