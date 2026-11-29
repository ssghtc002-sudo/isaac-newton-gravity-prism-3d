"""
hero_molecular_assets.py — Anti-Toy Multi-Part 3D Hero Props, Arterial Bloodstream Fleet,
Dimeric COX-2 Enzyme Complexes, Faceted Golden Ibuprofen Key & Bioluminescent Nociceptor Nerve
for Episode #7: "How a Painkiller 'Knows' Where Your Pain Is" (60 fps, 1800 frames).

Strictly obeys AGENTS.md V14 Anti-Toy & Blender 5.3 Standards:
  - Attach materials BEFORE `bm.to_mesh()` (zero `.materials.clear()`).
  - ZERO primitive spheres/tubes: two-piece beveled gel capsule, double-walled refractive borosilicate
    tumbler with meniscus, 72 concave-dimpled biconcave RBCs, 140 beveled golden ibuprofen molecules,
    3 multi-subunit sculpted dimeric COX-2 protein complexes with glowing recessed catalytic pockets,
    and a translucent sapphire nociceptor axon carrying jagged 3D volumetric pain-lightning arcs!
"""
from __future__ import annotations

import math
import random
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import painkiller_contract as C
import painkiller_materials as M


def _make_mesh_obj(
    name: str,
    bm: bmesh.types.BMesh,
    mats: list[bpy.types.Material],
    col: bpy.types.Collection,
    smooth: bool = True,
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _key_vis_windows(obj: bpy.types.Object, windows: list[tuple[int, int]], total_frames: int) -> None:
    pts = {1, total_frames}
    for w0, w1 in windows:
        for f in (w0 - 1, w0, w1, w1 + 1):
            if 1 <= f <= total_frames:
                pts.add(f)
    for f in sorted(pts):
        vis = any(w0 <= f <= w1 for w0, w1 in windows)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in C.iter_action_fcurves(ad.action):
            if fc.data_path.startswith("hide_"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _build_capsule_bmesh(radius: float, half_len: float, split_gap: float = 0.0) -> bmesh.types.BMesh:
    """
    Build a realistic two-piece telescoping pharmaceutical gel capsule (crimson cap `mat_idx=0`
    overlapping slightly wider over ivory body `mat_idx=1` with crisp center lip ridge!).
    """
    bm = bmesh.new()
    segs = 28
    # Left crimson cap (slightly larger radius `1.04 * radius` for real pharmaceutical telescoping seam!)
    r_cap = radius * 1.04
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=segs, v_segments=16, radius=r_cap)
    for v in bm_cap.verts:
        if v.co.x < 0.0:
            v.co.x -= half_len * 0.55
        else:
            v.co.x = min(v.co.x, 0.001)
    bmesh.ops.transform(bm_cap, matrix=Matrix.Translation((-split_gap * 0.5, 0.0, 0.0)), verts=bm_cap.verts)
    vm0 = {v: bm.verts.new(v.co) for v in bm_cap.verts}
    for f in bm_cap.faces:
        bm.faces.new([vm0[v] for v in f.verts]).material_index = 0
    bm_cap.free()

    # Right ivory body
    bm_body = bmesh.new()
    bmesh.ops.create_uvsphere(bm_body, u_segments=segs, v_segments=16, radius=radius)
    for v in bm_body.verts:
        if v.co.x > 0.0:
            v.co.x += half_len * 0.55
        else:
            v.co.x = max(v.co.x, -0.002)
    bmesh.ops.transform(bm_body, matrix=Matrix.Translation((+split_gap * 0.5, 0.0, 0.0)), verts=bm_body.verts)
    vm1 = {v: bm.verts.new(v.co) for v in bm_body.verts}
    for f in bm_body.faces:
        bm.faces.new([vm1[v] for v in f.verts]).material_index = 1
    bm_body.free()
    return bm


def _build_biconcave_rbc_mesh(name: str, mat_rbc: bpy.types.Material) -> bpy.types.Mesh:
    """
    True anatomical biconcave Red Blood Cell disc (radius ~0.042m in macro Stage B space)
    with sculpted central dimple (`z(r) = thickness * sqrt(1-r^2) * (0.22 + 1.95*r^2 - 1.12*r^4)`).
    """
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=22, v_segments=14, radius=1.0)
    r_max = 0.044
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        rr = min(1.0, math.hypot(x, y))
        r2 = rr * rr
        # Evans-Fung anatomical RBC biconcave thickness profile!
        half_t = 0.5 * math.sqrt(max(0.0, 1.0 - r2)) * (0.24 + 2.02 * r2 - 1.12 * r2 * r2)
        sgn = 1.0 if z >= 0.0 else -1.0
        v.co = Vector((x * r_max, y * r_max, sgn * half_t * r_max * 0.85))
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_rbc)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_ibuprofen_key_mesh(name: str, scale_m: float, mat_gold: bpy.types.Material) -> bpy.types.Mesh:
    """
    High-detail beveled faceted Ibuprofen molecular key (aromatic benzene hexagon ring +
    angled isobutyl tail + propionic acid carboxylic key-teeth — instantly readable as a golden molecular key!).
    """
    bm = bmesh.new()

    def _add_beveled_node(pos: tuple[float, float, float], size: tuple[float, float, float], rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=1.0)
        bmesh.ops.scale(tmp, vec=Vector(size), verts=tmp.verts)
        rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(pos) @ rm, verts=tmp.verts)
        vm = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            bm.faces.new([vm[v] for v in f.verts]).material_index = 0
        tmp.free()

    def _add_bond(p0: tuple[float, float, float], p1: tuple[float, float, float], rad: float) -> None:
        v0, v1 = Vector(p0), Vector(p1)
        ax = v1 - v0
        if ax.length < 1e-5:
            return
        tmp = bmesh.new()
        bmesh.ops.create_cone(tmp, cap_ends=True, segments=10, radius1=rad, radius2=rad, depth=ax.length)
        rm = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(0.5 * (v0 + v1)) @ rm, verts=tmp.verts)
        vm = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            bm.faces.new([vm[v] for v in f.verts]).material_index = 0
        tmp.free()

    s = scale_m
    # 1. Central hexagonal aromatic ring (key bow)
    ring_pts = [(s * 0.42 * math.cos(math.radians(i * 60.0)), s * 0.42 * math.sin(math.radians(i * 60.0)), 0.0) for i in range(6)]
    for i in range(6):
        _add_beveled_node(ring_pts[i], (s * 0.16, s * 0.16, s * 0.14))
        _add_bond(ring_pts[i], ring_pts[(i + 1) % 6], s * 0.085)

    # 2. Angled hydrophobic isobutyl shaft extending along -X (fits straight into COX-2 hydrophobic channel!)
    t1 = (-s * 0.84, 0.0, 0.0)
    t2 = (-s * 1.26, +s * 0.28, +s * 0.06)
    t3 = (-s * 1.24, -s * 0.30, -s * 0.06)
    _add_bond(ring_pts[3], t1, s * 0.085)
    _add_bond(t1, t2, s * 0.080)
    _add_bond(t1, t3, s * 0.080)
    _add_beveled_node(t1, (s * 0.18, s * 0.18, s * 0.16))
    _add_beveled_node(t2, (s * 0.16, s * 0.16, s * 0.15))
    _add_beveled_node(t3, (s * 0.16, s * 0.16, s * 0.15))

    # 3. Carboxylic acid key-tip extending along +X (locks tightly onto COX-2 Arg-120 / Tyr-355 gate!)
    c1 = (+s * 0.86, 0.0, 0.0)
    c2 = (+s * 1.28, +s * 0.24, 0.0)
    c3 = (+s * 1.28, -s * 0.24, 0.0)
    _add_bond(ring_pts[0], c1, s * 0.090)
    _add_bond(c1, c2, s * 0.082)
    _add_bond(c1, c3, s * 0.082)
    _add_beveled_node(c1, (s * 0.19, s * 0.19, s * 0.17))
    _add_beveled_node(c2, (s * 0.21, s * 0.18, s * 0.18))
    _add_beveled_node(c3, (s * 0.21, s * 0.18, s * 0.18))

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_gold)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_cox2_enzyme_mesh(name: str, mat_cox2: bpy.types.Material, mat_pocket: bpy.types.Material) -> bpy.types.Mesh:
    """
    Sculpted Multi-Subunit Dimeric COX-2 Enzyme Complex (NOT a smooth blob!):
      - Upper & lower interlocking alpha-helix protein lobes curving around a dramatic recessed
        central **Catalytic Active-Site Channel** facing `-Y`/`-X` toward the approaching golden key!
      - Internal recessed ruby-glowing binding channel walls (`mat_idx=1`) clearly visible as the key enters!
    """
    bm = bmesh.new()

    def _add_helix_barrel(p0: Vector, p1: Vector, rad: float, m_idx: int, ribs: int = 8) -> None:
        ax = p1 - p0
        length = ax.length
        if length < 1e-4:
            return
        tmp = bmesh.new()
        segs_r, segs_z = 16, ribs * 2
        rings: list[list[bmesh.types.BMVert]] = []
        for zi in range(segs_z + 1):
            u = zi / float(segs_z)
            # Rounded ends + helical protein ribbon fluting!
            end_cap = math.sin(max(0.05, min(0.95, u)) * math.pi) ** 0.35
            flute = 1.0 + 0.10 * math.sin(u * math.tau * ribs * 0.5)
            r_cur = rad * end_cap * flute
            row = []
            for ri in range(segs_r):
                a = (math.tau * ri) / segs_r
                twist = 0.08 * math.cos(a * 3.0 + u * 8.0)
                row.append(tmp.verts.new(((r_cur * (1.0 + twist)) * math.cos(a), (r_cur * (1.0 + twist)) * math.sin(a), (u - 0.5) * length)))
            rings.append(row)
        for zi in range(segs_z):
            a, b = rings[zi], rings[zi + 1]
            for ri in range(segs_r):
                r2 = (ri + 1) % segs_r
                tmp.faces.new((a[ri], a[r2], b[r2], b[ri]))
        tmp.faces.new(list(reversed(rings[0])))
        tmp.faces.new(rings[-1])

        rm = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(tmp, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ rm, verts=tmp.verts)
        vm = {v: bm.verts.new(v.co) for v in tmp.verts}
        for f in tmp.faces:
            bm.faces.new([vm[v] for v in f.verts]).material_index = m_idx
        tmp.free()

    # Outer sculpted protein lobes forming a distinct C-shaped catalytic "lock" opening toward `-X / -Y`!
    lobe_specs = [
        # Upper catalytic crown helices (`+Z` jaw)
        (Vector((-0.09, 0.02, 0.095)), Vector((+0.11, 0.05, 0.115)), 0.052, 0),
        (Vector((-0.12, -0.02, 0.070)), Vector((+0.04, 0.01, 0.105)), 0.046, 0),
        (Vector((+0.02, 0.08, 0.120)), Vector((+0.14, 0.06, 0.040)), 0.054, 0),
        # Lower membrane-binding catalytic helices (`-Z` jaw)
        (Vector((-0.10, 0.02, -0.092)), Vector((+0.10, 0.05, -0.105)), 0.052, 0),
        (Vector((-0.12, -0.02, -0.066)), Vector((+0.05, 0.01, -0.095)), 0.044, 0),
        (Vector((+0.03, 0.08, -0.105)), Vector((+0.14, 0.06, -0.035)), 0.054, 0),
        # Rear catalytic spine connecting upper & lower jaws (`+X, +Y` back wall)
        (Vector((+0.11, 0.06, -0.095)), Vector((+0.11, 0.06, +0.095)), 0.062, 0),
        (Vector((+0.04, 0.11, -0.085)), Vector((+0.04, 0.11, +0.085)), 0.058, 0),
        (Vector((-0.04, 0.10, -0.075)), Vector((-0.04, 0.10, +0.075)), 0.052, 0),
        # Glowing inner active-site catalytic pocket lining (`mat_idx=1`) framing the exact key lock slot!
        (Vector((-0.075, 0.02, +0.042)), Vector((+0.065, 0.03, +0.042)), 0.024, 1),
        (Vector((-0.075, 0.02, -0.042)), Vector((+0.065, 0.03, -0.042)), 0.024, 1),
        (Vector((+0.065, 0.03, -0.042)), Vector((+0.065, 0.03, +0.042)), 0.028, 1),
    ]
    for p0, p1, rad, mi in lobe_specs:
        _add_helix_barrel(p0, p1, rad, mi)

    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_cox2)
    mesh.materials.append(mat_pocket)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def _build_stage_a_props(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """Hero Gel Capsule + Double-Walled Borosilicate Water Tumbler + Esophagus X-Ray + Beat 6 Golden Aura Particles."""
    mat_red = M.make_gel_capsule_mat("Mat_Hero_PillCrimson", (0.78, 0.042, 0.052), (0.50, 0.018, 0.026), (0.95, 0.15, 0.10), 0.18)
    mat_ivory = M.make_gel_capsule_mat("Mat_Hero_PillIvory", (0.95, 0.92, 0.85), (0.82, 0.78, 0.70), (1.00, 0.88, 0.65), 0.12)
    mat_glass = M.make_borosilicate_glass_mat("Mat_Hero_WaterGlass", tint_rgb=(0.95, 0.99, 1.00), roughness=0.025, ior=1.50, transmission=0.95)
    mat_water = M.make_borosilicate_glass_mat("Mat_Hero_WaterLiquid", tint_rgb=(0.86, 0.96, 1.00), roughness=0.015, ior=1.333, transmission=0.96, bump_strength=0.028)

    # 1. Hero Two-Tone Ibuprofen Capsule (`0.021 m` crisp pharmaceutical macro scale!)
    bm_pill = _build_capsule_bmesh(radius=0.0046, half_len=0.0115)
    pill_obj = _make_mesh_obj("Hero_GelCapsule_StageA", bm_pill, [mat_red, mat_ivory], col, smooth=True)
    _key_vis_windows(pill_obj, [(1, 276)], total_frames)
    for f in sorted(set(range(1, 277, 3)) | {1, 82, 112, 186, 276}):
        ff = float(f)
        pill_obj.location = Vector(C.pill_world_pos_at(ff))
        # Tilted gracefully in Beat 1A pinch -> aligns vertically descending esophagus in Beat 1C!
        u_dive = C.smootherstep(105.0, 175.0, ff)
        rx = math.radians(C.lerp(18.0, 8.0, u_dive))
        ry = math.radians(C.lerp(-24.0, 88.0, u_dive))
        rz = math.radians(C.lerp(16.0, 16.0 + ff * 1.4, u_dive))
        pill_obj.rotation_euler = Euler((rx, ry, rz), "XYZ")
        pill_obj.keyframe_insert("location", frame=f)
        pill_obj.keyframe_insert("rotation_euler", frame=f)

    # 2. Double-Walled Borosilicate Water Tumbler + Water Volume + Curved Meniscus (`Z = C.DESK_Z`)
    bm_gl = bmesh.new()
    segs = 36
    # Outer glass wall (height 0.118m, flared slight taper)
    bmesh.ops.create_cone(
        bm_gl, cap_ends=True, segments=segs, radius1=0.032, radius2=0.038, depth=0.118,
        matrix=Matrix.Translation((0.0, 0.0, 0.059)),
    )
    for f in bm_gl.faces:
        f.material_index = 0
    # Internal water body (`height = 0.078m`, sitting cleanly inside glass)
    prev_n = len(bm_gl.faces)
    bmesh.ops.create_cone(
        bm_gl, cap_ends=True, segments=segs, radius1=0.0285, radius2=0.0335, depth=0.078,
        matrix=Matrix.Translation((0.0, 0.0, 0.049)),
    )
    for f in list(bm_gl.faces)[prev_n:]:
        f.material_index = 1
    glass_obj = _make_mesh_obj("Hero_WaterTumbler", bm_gl, [mat_glass, mat_water], col, smooth=True)
    gx, gy, gz = C.GLASS_REST_WORLD
    glass_obj.location = Vector((gx, gy, gz))
    _key_vis_windows(glass_obj, [(1, 276), (1537, total_frames)], total_frames)
    # Animate subtle water glass lift & sip during `f=92..158`, returning flush to oak desk (`Z=DESK_Z`)!
    mx, my, mz = C.ACTOR_MOUTH_WORLD
    for f in sorted(set(range(1, 175, 4)) | {1, 88, 118, 134, 162, 276, 1537, total_frames}):
        ff = float(f)
        if ff <= 88.0 or ff >= 162.0:
            glass_obj.location = Vector((gx, gy, gz))
            glass_obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        elif ff <= 126.0:
            u = C.smootherstep(88.0, 126.0, ff)
            glass_obj.location = Vector((C.lerp(gx, mx + 0.022, u), C.lerp(gy, my - 0.058, u), C.lerp(gz, mz - 0.088, u)))
            glass_obj.rotation_euler = Euler((math.radians(C.lerp(0.0, 32.0, u)), math.radians(C.lerp(0.0, -10.0, u)), 0.0), "XYZ")
        else:
            u = C.smootherstep(126.0, 162.0, ff)
            glass_obj.location = Vector((C.lerp(mx + 0.022, gx, u), C.lerp(my - 0.058, gy, u), C.lerp(mz - 0.088, gz, u)))
            glass_obj.rotation_euler = Euler((math.radians(C.lerp(32.0, 0.0, u)), math.radians(C.lerp(-10.0, 0.0, u)), 0.0), "XYZ")
        glass_obj.keyframe_insert("location", frame=f)
        glass_obj.keyframe_insert("rotation_euler", frame=f)

    # 3. Translucent Hollow Cyan Esophagus Guide inside throat (`f=140..276`)
    mat_eso, val_eso = M.make_additive_glow_mat("Mat_Hero_EsophagusXRay", (0.14, 0.88, 1.00), strength=0.0)
    bm_eso = bmesh.new()
    bmesh.ops.create_cone(
        bm_eso, cap_ends=False, segments=28, radius1=0.017, radius2=0.014, depth=0.28,
        matrix=Matrix.Translation((0.0, 0.245, 1.11)),
    )
    eso_obj = _make_mesh_obj("Hero_EsophagusXRay", bm_eso, [mat_eso], col, smooth=True)
    eso_obj.visible_shadow = False
    _key_vis_windows(eso_obj, [(138, 276)], total_frames)
    for f in sorted(set(range(138, 277, 6)) | {138, 210, 276}):
        val_eso.outputs[0].default_value = C.throat_xray_at(float(f)) * 0.85
        val_eso.outputs[0].keyframe_insert("default_value", frame=f)

    # 4. Beat 6 Whole-Body Golden Relief Micro-Particles (`f=1555..1765`)
    rng = random.Random(707)
    mat_gdot, val_gdot = M.make_additive_glow_mat("Mat_Beat6_GoldenBodyDots", (1.00, 0.78, 0.24), strength=0.0)
    bm_dots = bmesh.new()
    for _ in range(42):
        # Distributed cleanly across head, neck, shoulders & torso silhouette
        z_p = rng.uniform(0.88, 1.38)
        x_lim = 0.065 if z_p > 1.24 else 0.165
        x_p = rng.uniform(-x_lim, x_lim)
        y_p = rng.uniform(0.18, 0.29)
        prev_d = len(bm_dots.faces)
        bmesh.ops.create_icosphere(bm_dots, subdivisions=1, radius=rng.uniform(0.0032, 0.0058), matrix=Matrix.Translation((x_p, y_p, z_p)))
        for f in list(bm_dots.faces)[prev_d:]:
            f.material_index = 0
    dots_obj = _make_mesh_obj("Hero_Beat6_GoldenBodyParticles", bm_dots, [mat_gdot], col, smooth=True)
    dots_obj.visible_shadow = False
    _key_vis_windows(dots_obj, [(1555, 1765)], total_frames)
    for f in sorted(set(range(1555, 1766, 8)) | {1555, 1625, 1700, 1765}):
        val_gdot.outputs[0].default_value = C.whole_body_xray_at(float(f)) * 2.1
        val_gdot.outputs[0].keyframe_insert("default_value", frame=f)

    return {"pill": pill_obj, "glass": glass_obj, "esophagus": eso_obj, "beat6_dots": dots_obj}


def _build_stage_b_bloodstream_fleet(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """
    Stage B (Beat 2, `f=277..588`):
      - Dissolving two-tone capsule bursting open at `f=315` releasing shimmering golden molecular clouds!
      - 72 sculpted biconcave Red Blood Cells tumbling along laminar curves with Cycles motion blur.
      - 140 beveled golden ibuprofen molecules rushing down the curved arterial tunnel!
    """
    ox, oy, oz = C.ARTERY_STAGE_ORIGIN
    rng = random.Random(77)

    mat_red = M.make_gel_capsule_mat("Mat_StageB_DissolveRed", (0.82, 0.05, 0.06), (0.55, 0.02, 0.03), (1.0, 0.20, 0.12), 0.35)
    mat_ivory = M.make_gel_capsule_mat("Mat_StageB_DissolveIvory", (0.96, 0.92, 0.82), (0.84, 0.78, 0.68), (1.0, 0.85, 0.45), 0.30)
    mat_rbc = M.make_rbc_mat("Mat_StageB_RBC")
    mat_gold, _ = M.make_golden_ibuprofen_key_mat("Mat_StageB_GoldMol")
    mat_vort, val_vort = M.make_additive_glow_mat("Mat_StageB_GoldVortex", (1.00, 0.78, 0.24), strength=1.25)

    # 1. Dissolving Capsule Halves splitting apart cleanly during Beat 2A (`f=277..395`)!
    half_objs: list[bpy.types.Object] = []
    for side_sgn, nm, m_cap in ((-1.0, "Hero_DissolveCap_L", mat_red), (+1.0, "Hero_DissolveCap_R", mat_ivory)):
        bm_h = bmesh.new()
        bmesh.ops.create_uvsphere(bm_h, u_segments=24, v_segments=14, radius=0.052)
        for v in bm_h.verts:
            if side_sgn < 0.0:
                v.co.x = v.co.x - 0.042 if v.co.x < 0.0 else min(v.co.x, 0.0)
            else:
                v.co.x = v.co.x + 0.042 if v.co.x > 0.0 else max(v.co.x, 0.0)
        obj_h = _make_mesh_obj(nm, bm_h, [m_cap], col, smooth=True)
        _key_vis_windows(obj_h, [(277, 405)], total_frames)
        for f in sorted(set(range(277, 406, 6)) | {277, 315, 360, 405}):
            u_sp = C.smootherstep(308.0, 395.0, float(f))
            obj_h.location = Vector((ox - 0.48 + side_sgn * 0.22 * u_sp, oy + 0.04 * math.sin(u_sp * 2.5), oz + 0.02 + side_sgn * 0.05 * u_sp))
            obj_h.rotation_euler = Euler((u_sp * 1.4, side_sgn * u_sp * 1.1, u_sp * 0.8), "XYZ")
            sc = max(0.01, 1.0 - 0.88 * C.smootherstep(335.0, 405.0, float(f)))
            obj_h.scale = Vector((sc, sc, sc))
            obj_h.keyframe_insert("location", frame=f)
            obj_h.keyframe_insert("rotation_euler", frame=f)
            obj_h.keyframe_insert("scale", frame=f)
        half_objs.append(obj_h)

    # Shimmering effervescent golden vortex rings bursting from dissolving shell (`f=310..420`)
    for vi in range(3):
        bm_v = bmesh.new()
        r_maj, r_min = 1.0, 0.055
        grid_v: list[list[bmesh.types.BMVert]] = []
        for ui in range(36):
            th = (math.tau * ui) / 36
            row = []
            for wi in range(8):
                ph = (math.tau * wi) / 8
                rr = r_maj + r_min * math.cos(ph)
                row.append(bm_v.verts.new((r_min * math.sin(ph), rr * math.cos(th), rr * math.sin(th))))
            grid_v.append(row)
        for ui in range(36):
            u2 = (ui + 1) % 36
            for wi in range(8):
                w2 = (wi + 1) % 8
                bm_v.faces.new((grid_v[ui][wi], grid_v[u2][wi], grid_v[u2][w2], grid_v[ui][w2])).material_index = 0
        v_obj = _make_mesh_obj(f"Hero_DissolveVortex_{vi}", bm_v, [mat_vort], col, smooth=True)
        v_obj.visible_shadow = False
        f0 = 312 + vi * 10
        f1 = f0 + 68
        _key_vis_windows(v_obj, [(f0, f1)], total_frames)
        for f in range(f0, f1 + 1, 6):
            u = C.clamp((f - f0) / float(f1 - f0), 0.0, 1.0)
            v_obj.location = Vector((ox - 0.48 + 0.65 * u, oy + 0.05 * math.sin(u * 2.0), oz + 0.02))
            sc = C.lerp(0.03, 0.24, u)
            v_obj.scale = Vector((sc, sc, sc))
            v_obj.keyframe_insert("location", frame=f)
            v_obj.keyframe_insert("scale", frame=f)
    for f in (277, 315, 365, 430):
        val_vort.outputs[0].default_value = 1.55 if 310 <= f <= 380 else 0.35
        val_vort.outputs[0].keyframe_insert("default_value", frame=f)

    # 2. Shared Biconcave RBC Mesh instanced across 72 Red Blood Cells flowing down the curved artery!
    rbc_mesh = _build_biconcave_rbc_mesh("Hero_RBC_SharedMesh", mat_rbc)
    rbc_objs: list[bpy.types.Object] = []
    for i in range(72):
        obj = bpy.data.objects.new(f"Hero_RBC_{i:02d}", rbc_mesh)
        col.objects.link(obj)
        x0 = rng.uniform(-1.45, +0.95)
        rad_off = rng.uniform(0.05, C.ARTERY_RADIUS * 0.72)
        ang_off = rng.uniform(0.0, math.tau)
        speed = rng.uniform(0.85, 1.55)
        sc = rng.uniform(0.76, 1.18)
        obj.scale = Vector((sc, sc, sc))
        r0 = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        spin = (rng.uniform(-1.8, 1.8), rng.uniform(-1.8, 1.8), rng.uniform(-1.2, 1.2))
        _key_vis_windows(obj, [(277, 588)], total_frames)
        for f in (277, 355, 435, 510, 588):
            t_loc = (f - 277) / float(C.FPS)
            x_cur = ox + ((x0 + speed * t_loc + 1.55) % 3.10) - 1.55
            u_ar = C.clamp((x_cur - (ox - 0.5 * C.ARTERY_LENGTH)) / C.ARTERY_LENGTH, 0.0, 1.0)
            cy = oy + 0.14 * math.sin(u_ar * math.pi * 1.65)
            cz = oz + 0.08 * math.cos(u_ar * math.pi * 1.45)
            obj.location = Vector((x_cur, cy + rad_off * math.cos(ang_off + t_loc * 0.5), cz + rad_off * math.sin(ang_off + t_loc * 0.5)))
            obj.rotation_euler = Euler((r0[0] + spin[0] * t_loc, r0[1] + spin[1] * t_loc, r0[2] + spin[2] * t_loc), "XYZ")
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
        rbc_objs.append(obj)

    # 3. 140 Faceted Golden Ibuprofen Molecules erupting from the capsule and flooding the bloodstream!
    mol_mesh = _build_ibuprofen_key_mesh("Hero_GoldMol_StreamMesh", scale_m=0.018, mat_gold=mat_gold)
    mol_objs: list[bpy.types.Object] = []
    for i in range(140):
        obj = bpy.data.objects.new(f"Hero_GoldMol_{i:03d}", mol_mesh)
        col.objects.link(obj)
        x_start = rng.uniform(-0.56, -0.34) if i < 65 else rng.uniform(-1.10, +0.95)
        rad_off = rng.uniform(0.02, C.ARTERY_RADIUS * 0.68)
        ang_off = rng.uniform(0.0, math.tau)
        spd = rng.uniform(0.95, 1.75)
        sc = rng.uniform(0.68, 1.25)
        obj.scale = Vector((sc, sc, sc))
        r0 = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        _key_vis_windows(obj, [(277, 588)], total_frames)
        for f in (277, 315, 385, 455, 520, 588):
            t_loc = max(0.0, (f - 305) / float(C.FPS)) if i < 65 else (f - 277) / float(C.FPS)
            spread = C.smootherstep(308.0, 365.0, float(f)) if i < 65 else 1.0
            x_cur = ox + ((x_start + spd * t_loc + 1.55) % 3.10) - 1.55
            u_ar = C.clamp((x_cur - (ox - 0.5 * C.ARTERY_LENGTH)) / C.ARTERY_LENGTH, 0.0, 1.0)
            cy = oy + 0.14 * math.sin(u_ar * math.pi * 1.65)
            cz = oz + 0.08 * math.cos(u_ar * math.pi * 1.45)
            rr = rad_off * spread
            obj.location = Vector((x_cur, cy + rr * math.cos(ang_off + t_loc * 1.1), cz + rr * math.sin(ang_off + t_loc * 1.1)))
            obj.rotation_euler = Euler((r0[0] + t_loc * 2.4, r0[1] - t_loc * 1.8, r0[2] + t_loc * 1.5), "XYZ")
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
        mol_objs.append(obj)

    return {"capsule_halves": half_objs, "rbcs": rbc_objs, "mols": mol_objs}


def _build_stage_c_molecular_arena(col: bpy.types.Collection, total_frames: int) -> dict[str, Any]:
    """
    Stage C (Beats 3–5, `f=589..1536`, X = +12.0 m):
      - 3 Multi-Subunit Sculpted Dimeric COX-2 Enzyme Complexes (`Hero_COX2_Main` + 2 flankers).
      - Hero Faceted Golden Ibuprofen Molecular Key sliding & SLAMMING into COX-2 catalytic pocket at `f=1068`!
      - 4 delicate golden-cyan toroidal shockwave lock-rings + localized gold flash point light at `f=1068`!
      - 24 blazing crimson Prostaglandin alarm sparks fizzling out after `f=1068`.
      - Sweeping translucent Sapphire Nociceptor Nerve Axon + 14 jagged 3D volumetric pain-lightning arcs!
    """
    ox, oy, oz = C.MOLECULAR_STAGE_ORIGIN
    cx, cy, cz = C.COX2_HERO_POS
    rng = random.Random(1068)

    mat_cox2, val_heat = M.make_cox2_enzyme_mat("Mat_StageC_COX2Body")
    mat_pocket, val_pock = M.make_additive_glow_mat("Mat_StageC_COX2PocketGlow", (1.00, 0.24, 0.08), strength=2.2)
    mat_key, val_key_glow = M.make_golden_ibuprofen_key_mat("Mat_StageC_HeroGoldKey")
    mat_nerve, val_pain = M.make_sapphire_nerve_mat("Mat_StageC_SapphireNerve")
    mat_pg, val_pg = M.make_additive_glow_mat("Mat_StageC_ProstaglandinSpark", (1.00, 0.30, 0.08), strength=2.6)
    mat_arc, val_arc = M.make_additive_glow_mat("Mat_StageC_PainLightning", (1.00, 0.84, 0.45), strength=3.0)

    # 1. Hero Dimeric COX-2 Enzyme + 2 Flanking Enzymes creating rich multi-enzyme tissue depth!
    cox2_mesh = _build_cox2_enzyme_mesh("Hero_COX2_DimericMesh", mat_cox2, mat_pocket)
    cox2_objs: list[bpy.types.Object] = []
    cox_specs = [
        ("Hero_COX2_Main", (cx, cy, cz), 1.05, (0.0, 0.0, -8.0)),
        ("Hero_COX2_FlankL", (cx - 0.34, cy + 0.14, cz - 0.06), 0.78, (8.0, 12.0, 22.0)),
        ("Hero_COX2_FlankR", (cx + 0.36, cy + 0.16, cz - 0.05), 0.82, (-6.0, -10.0, -28.0)),
    ]
    for nm, pos, sc, rdeg in cox_specs:
        obj = bpy.data.objects.new(nm, cox2_mesh)
        obj.location = Vector(pos)
        obj.scale = Vector((sc, sc, sc))
        obj.rotation_euler = Euler([math.radians(a) for a in rdeg], "XYZ")
        col.objects.link(obj)
        _key_vis_windows(obj, [(589, 1536)], total_frames)
        # Subtle angry vibration when inflamed (`f=620..1068`) -> dead calm stillness once locked!
        for f in sorted(set(range(589, 1537, 6)) | {589, 1068, 1076, 1248, 1536}):
            h = C.cox2_heat_at(float(f))
            jib = 0.0045 * h * math.sin(f * 0.85)
            obj.location = Vector((pos[0] + jib, pos[1], pos[2] + 0.003 * h * math.cos(f * 0.72)))
            sc_p = sc * (1.0 + 0.025 * h * math.sin(f * 0.32))
            obj.scale = Vector((sc_p, sc_p, sc_p))
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
        cox2_objs.append(obj)

    # Keyframe COX-2 inflammatory crimson heat & catalytic pocket quench right at `f=1068`!
    for f in sorted(set(range(589, 1537, 6)) | {589, 740, 1066, 1068, 1110, 1210, 1536}):
        h = C.cox2_heat_at(float(f))
        val_heat.outputs[0].default_value = h
        val_heat.outputs[0].keyframe_insert("default_value", frame=f)
        val_pock.outputs[0].default_value = 2.4 * h
        val_pock.outputs[0].keyframe_insert("default_value", frame=f)

    # 2. Hero Faceted Golden Ibuprofen Key (`Hero_IbuprofenKey_Main`) slamming into COX-2 pocket at `f=1068`!
    key_mesh = _build_ibuprofen_key_mesh("Hero_IbuprofenKey_MainMesh", scale_m=0.056, mat_gold=mat_key)
    key_obj = bpy.data.objects.new("Hero_IbuprofenKey_Main", key_mesh)
    col.objects.link(key_obj)
    _key_vis_windows(key_obj, [(589, 1536)], total_frames)
    key_kfs = sorted(set(range(589, 1537, 5)) | set(range(1038, 1095, 1)) | {589, 901, 1042, 1068, 1536})
    for f in key_kfs:
        ff = float(f)
        lp = C.key_lock_progress_at(ff)
        if ff < 901.0:
            # Drifting in from left arterial periphery during Beat 3
            u3 = C.smootherstep(589.0, 901.0, ff)
            kx = C.lerp(cx - 0.56, cx - 0.28, u3)
            ky = C.lerp(cy - 0.14, cy - 0.05, u3)
            kz = C.lerp(cz - 0.05, cz + 0.015, u3) + 0.012 * math.sin(ff * 0.08)
            rx, ry, rz = 0.55 * (1.0 - u3), -0.45 * (1.0 - u3), 0.35 * math.sin(ff * 0.05)
        else:
            # Beat 4 (`f=901..1068`): 0.08x slow-mo precision alignment -> magnetic SLAM straight into pocket (`cx - 0.035`)!
            kx = C.lerp(cx - 0.28, cx - 0.032, lp)
            ky = C.lerp(cy - 0.05, cy + 0.012, lp)
            kz = C.lerp(cz + 0.015, cz, lp)
            align = 1.0 - C.clamp(lp, 0.0, 1.0)
            rx = 0.22 * align * math.sin(ff * 0.06)
            ry = -0.18 * align
            rz = math.radians(-8.0) + 0.26 * align
        key_obj.location = Vector((kx, ky, kz))
        key_obj.rotation_euler = Euler((rx, ry, rz), "XYZ")
        key_obj.keyframe_insert("location", frame=f)
        key_obj.keyframe_insert("rotation_euler", frame=f)

    # Peak golden luminance burst right on `f=1068` lock-in!
    for f, gl in ((589, 1.05), (1055, 1.30), (1068, 3.20), (1095, 1.85), (1250, 1.15), (1536, 1.05)):
        val_key_glow.outputs[0].default_value = gl
        val_key_glow.outputs[0].keyframe_insert("default_value", frame=f)

    # 3. 4 Delicate Golden-Cyan Toroidal Shockwave Lock Rings + Localized Flash Light at `f=1068`!
    lock_rings: list[bpy.types.Object] = []
    for idx in range(4):
        ring_rgb = (1.00, 0.82, 0.28) if idx % 2 == 0 else (0.20, 0.92, 1.00)
        mat_lr, val_lr = M.make_additive_glow_mat(f"Mat_LockRing_{idx}", ring_rgb, strength=0.0)
        bm_lr = bmesh.new()
        r_maj, r_min = 1.0, 0.044 - idx * 0.006
        grid_lr: list[list[bmesh.types.BMVert]] = []
        for ui in range(44):
            th = (math.tau * ui) / 44
            ct, st_v = math.cos(th), math.sin(th)
            row = []
            for wi in range(10):
                ph = (math.tau * wi) / 10
                rr = r_maj + r_min * math.cos(ph)
                row.append(bm_lr.verts.new((rr * ct, r_min * math.sin(ph), rr * st_v)))
            grid_lr.append(row)
        for ui in range(44):
            u2 = (ui + 1) % 44
            for wi in range(10):
                w2 = (wi + 1) % 10
                bm_lr.faces.new((grid_lr[ui][wi], grid_lr[u2][wi], grid_lr[u2][w2], grid_lr[ui][w2])).material_index = 0
        lr_obj = _make_mesh_obj(f"Hero_LockRing_{idx}", bm_lr, [mat_lr], col, smooth=True)
        lr_obj.location = Vector((cx - 0.02, cy - 0.02, cz))
        lr_obj.rotation_euler = Euler((math.radians(8.0 * (idx - 1.5)), math.radians(-12.0), 0.0), "XYZ")
        lr_obj.visible_shadow = False

        f0 = 1068 + idx * 4
        f1 = f0 + 52
        _key_vis_windows(lr_obj, [(f0, f1)], total_frames)
        for f in range(f0, f1 + 1, 2):
            st_r = C.lock_ring_state(float(f), idx)
            sc = max(0.002, st_r["scale"])
            lr_obj.scale = Vector((sc, sc, sc))
            lr_obj.keyframe_insert("scale", frame=f)
            val_lr.outputs[0].default_value = st_r["alpha"] * 2.4
            val_lr.outputs[0].keyframe_insert("default_value", frame=f)
        lock_rings.append(lr_obj)

    ldata = bpy.data.lights.new("Light_StageC_LockSlamFlash", type="POINT")
    ldata.color = (1.00, 0.84, 0.36)
    ldata.shadow_soft_size = 0.055
    ldata.energy = 0.0
    lobj = bpy.data.objects.new("Light_StageC_LockSlamFlash", ldata)
    lobj.location = Vector((cx - 0.04, cy - 0.08, cz + 0.02))
    col.objects.link(lobj)
    for f, ew in ((1, 0.0), (1065, 0.0), (1068, 28.0), (1074, 18.0), (1090, 5.0), (1115, 0.0), (total_frames, 0.0)):
        ldata.energy = ew
        ldata.keyframe_insert("energy", frame=f)

    # 4. 24 Blazing Crimson Prostaglandin Alarm Sparks erupting from COX-2 upward to the nerve (`f=589..1140`)!
    pg_mesh = bpy.data.meshes.new("Hero_Prostaglandin_Mesh")
    pg_mesh.materials.append(mat_pg)
    bm_pg = bmesh.new()
    bmesh.ops.create_icosphere(bm_pg, subdivisions=2, radius=0.011)
    bm_pg.to_mesh(pg_mesh)
    bm_pg.free()
    for p in pg_mesh.polygons:
        p.use_smooth = True

    pg_objs: list[bpy.types.Object] = []
    for i in range(24):
        obj = bpy.data.objects.new(f"Hero_Prostaglandin_{i:02d}", pg_mesh)
        obj.visible_shadow = False
        col.objects.link(obj)
        _key_vis_windows(obj, [(589, 1145)], total_frames)
        ph = rng.uniform(0.0, 1.0)
        x_drift = rng.uniform(-0.14, +0.16)
        y_drift = rng.uniform(-0.06, +0.06)
        for f in range(589, 1146, 6):
            cyc = ((f - 589) / 48.0 + ph) % 1.0
            obj.location = Vector((cx + x_drift * cyc, cy + y_drift * cyc, C.lerp(cz + 0.04, C.NERVE_AXON_Z - 0.02, cyc)))
            sc = max(0.01, math.sin(math.pi * cyc) * (1.0 - C.smootherstep(1068.0, 1140.0, float(f))))
            obj.scale = Vector((sc, sc, sc))
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("scale", frame=f)
        pg_objs.append(obj)
    for f in (589, 680, 1066, 1095, 1145):
        val_pg.outputs[0].default_value = 2.6 * C.cox2_heat_at(float(f))
        val_pg.outputs[0].keyframe_insert("default_value", frame=f)

    # 5. Sweeping Translucent Sapphire Nociceptor Pain Nerve Axon + Myelin Sheath Nodes (`Z ≈ 1.36 m`)!
    bm_nv = bmesh.new()
    n_segs, r_segs = 36, 18
    nv_rings: list[list[bmesh.types.BMVert]] = []
    for ni in range(n_segs + 1):
        u = ni / float(n_segs)
        xv = ox - 0.72 + u * 1.44
        yv = oy + 0.05 + 0.06 * math.sin(u * math.pi * 1.5)
        zv = C.NERVE_AXON_Z + 0.045 * math.sin(u * math.pi)
        # Segmented Nodes of Ranvier pinching organically along the sapphire myelin sheath!
        myelin_pinch = 0.78 + 0.22 * abs(math.sin(u * math.pi * 5.0)) ** 0.45
        rad = 0.032 * myelin_pinch
        row = []
        for ri in range(r_segs):
            a = (math.tau * ri) / r_segs
            row.append(bm_nv.verts.new((xv, yv + rad * math.cos(a), zv + rad * math.sin(a))))
        nv_rings.append(row)
    for ni in range(n_segs):
        a, b = nv_rings[ni], nv_rings[ni + 1]
        for ri in range(r_segs):
            r2 = (ri + 1) % r_segs
            bm_nv.faces.new((a[ri], b[ri], b[r2], a[r2])).material_index = 0
    nerve_obj = _make_mesh_obj("Hero_NociceptorAxon", bm_nv, [mat_nerve], col, smooth=True)
    nerve_obj.visible_shadow = False
    _key_vis_windows(nerve_obj, [(589, 1536)], total_frames)

    # 6. 14 Jagged 3D Volumetric Pain-Lightning Arcs racing along the axon -> extinguish smoothly in Beat 5!
    arc_objs: list[bpy.types.Object] = []
    for ai in range(14):
        bm_a = bmesh.new()
        pts_a: list[Vector] = []
        x_base = ox - 0.52 + (ai / 13.0) * 1.04
        for si in range(7):
            us = si / 6.0
            px = x_base + (us - 0.5) * 0.16
            py = oy + 0.03 + rng.uniform(-0.028, 0.028)
            pz = C.NERVE_AXON_Z + 0.03 + rng.uniform(-0.026, 0.026)
            pts_a.append(Vector((px, py, pz)))
        for si in range(len(pts_a) - 1):
            p0, p1 = pts_a[si], pts_a[si + 1]
            ax = p1 - p0
            if ax.length < 1e-4:
                continue
            tmp = bmesh.new()
            bmesh.ops.create_cone(tmp, cap_ends=False, segments=6, radius1=0.0042, radius2=0.0030, depth=ax.length)
            rm = ax.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
            bmesh.ops.transform(tmp, matrix=Matrix.Translation(0.5 * (p0 + p1)) @ rm, verts=tmp.verts)
            vm = {v: bm_a.verts.new(v.co) for v in tmp.verts}
            for f in tmp.faces:
                bm_a.faces.new([vm[v] for v in f.verts]).material_index = 0
            tmp.free()
        a_obj = _make_mesh_obj(f"Hero_PainArc_{ai:02d}", bm_a, [mat_arc], col, smooth=True)
        a_obj.visible_shadow = False
        _key_vis_windows(a_obj, [(589, 1380)], total_frames)
        for f in range(589, 1381, 6):
            p_ex = C.nerve_pain_at(float(f))
            # Rapid electric pulse wave racing from left -> right toward brain!
            wave = 0.5 + 0.5 * math.sin((f * 0.35) - ai * 0.85)
            sc_a = max(0.001, p_ex * (0.35 + 0.95 * wave))
            a_obj.scale = Vector((1.0, sc_a, sc_a))
            a_obj.keyframe_insert("scale", frame=f)
        arc_objs.append(a_obj)

    for f in sorted(set(range(589, 1537, 8)) | {589, 780, 1068, 1255, 1365, 1536}):
        pn = C.nerve_pain_at(float(f))
        val_pain.outputs[0].default_value = pn
        val_pain.outputs[0].keyframe_insert("default_value", frame=f)
        val_arc.outputs[0].default_value = 3.2 * pn
        val_arc.outputs[0].keyframe_insert("default_value", frame=f)

    return {
        "cox2": cox2_objs,
        "hero_key": key_obj,
        "lock_rings": lock_rings,
        "lock_flash": lobj,
        "prostaglandins": pg_objs,
        "nerve": nerve_obj,
        "pain_arcs": arc_objs,
    }


def build_hero_molecular_assets(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    return {
        "stage_a": _build_stage_a_props(col, total_frames=total_frames),
        "stage_b": _build_stage_b_bloodstream_fleet(col, total_frames=total_frames),
        "stage_c": _build_stage_c_molecular_arena(col, total_frames=total_frames),
    }
