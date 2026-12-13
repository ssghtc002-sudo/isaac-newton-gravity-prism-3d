"""hero_rpg_tank_hull.py — Grounded Cutaway Tank Glacis, Dark Shadowed Crew Compartment & Blasted Warhead Debris (<= 240 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import rpg_contract as C
import studio_animation as SA


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_obj(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None, smooth: bool = False) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and mesh.polygons:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    return _link(col, bpy.data.objects.new(name, mesh), parent)


def _add_cut_box(
    bm: Any, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    ext_mi: int = 0, cut_mi: int = 1, int_mi: int = 2, cut_y_threshold: float = 0.002,
) -> None:
    """Create a beveled structural steel hull plate; faces on Y<=cut_y_threshold get CNC cut material."""
    mat = Matrix.Translation(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = set(ret["verts"])
    for f in bm.faces:
        if all(v in verts for v in f.verts):
            fc = f.calc_center_median()
            if f.normal.y < -0.75 and fc.y <= cut_y_threshold:
                f.material_index = cut_mi
            elif fc.x > C.ARMOR_THICKNESS_M + 0.02 and (f.normal.z < -0.5 or f.normal.z > 0.5 or f.normal.y < -0.4):
                f.material_index = int_mi
            else:
                f.material_index = ext_mi


def build_grounded_tank_hull(col: Any, mats: dict[str, Any], armor_root: Any) -> dict[str, Any]:
    """Build grounded cutaway tank glacis, heavy weld seams & enclosed dark shadowed crew compartment behind X=16.26m."""
    t = C.ARMOR_THICKNESS_M  # 0.260m in armor_root local space (X=0 is 16.00m, X=0.260 is 16.26m)
    hull_root = _link(col, bpy.data.objects.new("Tank_Cutaway_Hull_Root", None), armor_root)
    m_ext = mats["rha_armor"]
    m_cut = mats["rha_cut"]
    m_int = mats.get("tank_interior_dark", mats["tube_steel"])
    m_amb = mats.get("tank_instr_amber", mats["gold_highlight"])

    # 1. Grounded upper/lower glacis framing + thick CNC-cut hull roof, floor & grounded lower belly skirt (Z=-1.52..+0.95)
    bm_hull = bmesh.new()
    # Upper glacis crown & roof deck extending from Z=+0.428 up to Z=+0.92 and back to X=2.20m
    _add_cut_box(bm_hull, -0.004, t + 0.02, 0.000, 1.85, 0.428, 0.620, ext_mi=0, cut_mi=1, int_mi=2)
    _add_cut_box(bm_hull, 0.060, 2.20, 0.000, 1.85, 0.560, 0.780, ext_mi=0, cut_mi=1, int_mi=2)
    # Turret-ring armored cheek / collar sitting on upper deck
    _add_cut_box(bm_hull, 0.480, 2.15, 0.020, 1.80, 0.770, 1.180, ext_mi=0, cut_mi=1, int_mi=2)
    # Lower glacis apron & armored hull belly planted solidly into terrain (Z=-1.52)
    _add_cut_box(bm_hull, -0.004, t + 0.04, 0.000, 1.85, -0.660, -0.428, ext_mi=0, cut_mi=1, int_mi=2)
    _add_cut_box(bm_hull, 0.050, 2.20, 0.000, 1.85, -1.520, -0.580, ext_mi=0, cut_mi=1, int_mi=2)
    # Wide +Y exterior glacis wing extending behind main slab so f=756..1296 NEVER show a floating board edge!
    _add_cut_box(bm_hull, 0.000, t, 0.640, 2.10, -1.500, 0.820, ext_mi=0, cut_mi=0, int_mi=2)
    # Enclosed dark shadowed crew-compartment interior walls (+Y far bulkhead, rear bulkhead, deep ceiling/floor shroud)
    _add_cut_box(bm_hull, t - 0.01, 2.20, 1.380, 1.85, -1.500, 1.250, ext_mi=2, cut_mi=2, int_mi=2)
    _add_cut_box(bm_hull, 2.020, 2.24, 0.000, 1.85, -1.500, 1.250, ext_mi=2, cut_mi=1, int_mi=2)
    hull_obj = _make_obj("Tank_Grounded_Cutaway_Hull", bm_hull, [m_ext, m_cut, m_int], col, hull_root, smooth=False)

    # 2. Heavy cast weld beads, glacis reactive-armor bolts & tow lugs on exterior armor face
    bm_det = bmesh.new()
    for wz in (-0.428, 0.428):
        bmesh.ops.create_cone(
            bm_det, cap_ends=True, cap_tris=False, segments=16, radius1=0.014, radius2=0.014, depth=1.80,
            matrix=Matrix.Translation((0.002, 0.90, wz)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        )
    for by in (0.18, 0.42, 0.72, 1.04, 1.38):
        for bz in (-0.50, 0.50):
            bmesh.ops.create_cone(
                bm_det, cap_ends=True, cap_tris=False, segments=6, radius1=0.018, radius2=0.016, depth=0.022,
                matrix=Matrix.Translation((-0.010, by, bz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
            )
    # Exterior glacis horizontal applique bar & tow shackle block
    bmesh.ops.create_cube(bm_det, size=1.0, matrix=Matrix.Translation((-0.014, 0.85, 0.36)) @ Matrix.Diagonal((0.024, 1.60, 0.036, 1.0)))
    bmesh.ops.create_cube(bm_det, size=1.0, matrix=Matrix.Translation((-0.014, 0.85, -0.36)) @ Matrix.Diagonal((0.024, 1.60, 0.036, 1.0)))
    details_obj = _make_obj("Tank_Glacis_Welds_Bolts", bm_det, [m_ext], col, hull_root, smooth=True)

    # 3. Dark crew-compartment interior structural ribs, armored breech/rack & hydraulic conduits
    bm_int = bmesh.new()
    for rx in (0.48, 0.86, 1.26, 1.66):
        bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((rx, 1.32, 0.0)) @ Matrix.Diagonal((0.055, 0.12, 1.18, 1.0)))
        bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((rx, 0.72, 0.54)) @ Matrix.Diagonal((0.050, 1.30, 0.06, 1.0)))
    # Horizontal hydraulic conduit pipes along far crew bulkhead
    for pz in (-0.28, -0.20, 0.34):
        bmesh.ops.create_cone(
            bm_int, cap_ends=True, cap_tris=False, segments=14, radius1=0.016, radius2=0.016, depth=1.68,
            matrix=Matrix.Translation((1.14, 1.24, pz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        )
    # Shadowed main gun breech / stowage rack mass in deep crew interior
    bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((1.18, 0.96, 0.08)) @ Matrix.Diagonal((0.72, 0.44, 0.34, 1.0)))
    bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((0.68, 1.08, -0.34)) @ Matrix.Diagonal((0.46, 0.36, 0.28, 1.0)))
    # Tactical fire-control instrument console box + dark recessed bezel frame on crew bulkhead
    bmesh.ops.create_cube(bm_int, size=1.0, matrix=Matrix.Translation((0.58, 1.18, 0.18)) @ Matrix.Diagonal((0.24, 0.12, 0.18, 1.0)))
    for dx in (-0.055, 0.0, 0.055):
        bmesh.ops.create_cone(
            bm_int, cap_ends=True, cap_tris=False, segments=16, radius1=0.0145, radius2=0.0135, depth=0.010,
            matrix=Matrix.Translation((0.58 + dx, 1.116, 0.215)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        )
    interior_obj = _make_obj("Tank_Crew_Interior_Ribs", bm_int, [m_int], col, hull_root, smooth=False)

    # 4. Small realistic recessed cockpit indicator dials (0.022m) & micro status LEDs (0.014m)
    bm_led = bmesh.new()
    for dx in (-0.055, 0.0, 0.055):
        bmesh.ops.create_cone(
            bm_led, cap_ends=True, cap_tris=False, segments=16, radius1=0.0105, radius2=0.0105, depth=0.005,
            matrix=Matrix.Translation((0.58 + dx, 1.113, 0.215)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        )
    for dx in (-0.068, -0.024, 0.024, 0.068):
        bmesh.ops.create_cube(
            bm_led, size=1.0,
            matrix=Matrix.Translation((0.58 + dx, 1.117, 0.145)) @ Matrix.Diagonal((0.014, 0.005, 0.008, 1.0)),
        )
    instr_obj = _make_obj("Tank_Crew_InstrGlow", bm_led, [m_amb], col, hull_root, smooth=False)

    ld = bpy.data.lights.new("Light_Tank_Interior_Amber", type="POINT")
    ld.color, ld.shadow_soft_size, ld.energy = (1.0, 0.32, 0.05), 0.14, 4.2
    int_light = _link(col, bpy.data.objects.new("Light_Tank_Interior_Amber", ld), hull_root)
    int_light.location = Vector((0.62, 0.68, 0.14))

    return {"hull_root": hull_root, "hull": hull_obj, "details": details_obj, "interior": interior_obj, "instr": instr_obj, "light": int_light}


def build_blasted_warhead_debris(col: Any, mats: dict[str, Any], cut_root: Any) -> list[Any]:
    """14 blackened torn warhead/aluminum nose-cone fragments blasting outward at f>=1340 (ZERO intact nose at f=1510!)."""
    f_blast = int(C.EV["spear_formation"]) + 14  # f=1340
    debris: list[Any] = []
    for i in range(14):
        side_z = 1.0 if (i % 2 == 0) else -1.0
        bm = bmesh.new()
        sx = 0.024 + 0.022 * ((i * 5) % 4) / 3.0
        sy = 0.003 + 0.002 * (i % 2)
        sz = 0.014 + 0.012 * ((i * 3) % 5) / 4.0
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
        for v in ret["verts"]:
            v.co.z += 0.004 * math.sin(v.co.x * 95.0 + i)
            v.co.y += 0.003 * math.cos(v.co.z * 110.0 - i)
        mat = mats["tube_steel"] if (i % 3 != 0) else mats["warhead_inner"]
        d_obj = _make_obj(f"PG7V_Blasted_Debris_{i:02d}", bm, [mat], col, cut_root, smooth=False)
        SA.keyframe_visibility(d_obj, [(f_blast, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

        x0 = -0.025 - 0.024 * (i % 7)
        z0 = side_z * (0.016 + 0.010 * (i % 3))
        vx = -0.065 - 0.095 * ((i * 7) % 5) / 4.0
        vy = 0.040 + 0.065 * ((i * 3) % 4) / 3.0
        vz = side_z * (0.145 + 0.165 * ((i * 11) % 5) / 4.0)
        for f in range(f_blast, C.TOTAL_FRAMES + 1, 8):
            u = C.clamp((f - f_blast) / 220.0, 0.0, 1.0)
            d_obj.location = Vector((x0 + vx * u, 0.008 + vy * u, z0 + vz * u - 0.04 * u * u))
            d_obj.rotation_euler = Euler((u * 5.2 + i, u * 7.4 * side_z, u * 4.1 - i), "XYZ")
            d_obj.keyframe_insert("location", frame=f)
            d_obj.keyframe_insert("rotation_euler", frame=f)
        debris.append(d_obj)
    SA.set_fcurve_interp(tuple(debris), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return debris
