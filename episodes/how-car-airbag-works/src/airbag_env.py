"""airbag_env.py — Mode B Bright Clinical IIHS Crash-Test Barrier Lab Environment (S2-27, <= 350 lines).

Builds 4K `hospital_room_2_4k.exr` clinical HDRI + overhead 6000K softbox gantry lighting + Mode B
powder-blue floor bounce (100% `visible_glossy = False` and `visible_camera = False` on all AREA lights!),
high-visibility yellow/black chevron concrete crash barrier (`X = 1.650 m`) flanked by
`concrete_crash_barrier.glb`, worn concrete lab floor (`concrete_floor_worn_001`) with black/yellow
distance ticks & recessed sled rail, overhead `lab_ceiling_fluorescent.glb`, and staged
`high_speed_camera.glb` on `lab_tripod_full.glb`, `studio_flood_light.glb`, `lab_safety_cone.glb`, and
`lab_floor_cables.glb` strictly on `+Y` (`Y >= +1.80 m`), 100% clear of the `-Y` camera corridor.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import airbag_mat_vfx as MV
import cc0_assets as cc0

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

LAB_ANCHORS: dict[str, Any] = {
    "floor_z": C.LAB_FLOOR_Z,
    "barrier_face_x": C.BARRIER_FACE_X,
    "barrier_center": C.BARRIER_POS,
    "barrier_y_bounds": (-0.76, 1.48),
    "sled_rail_x_bounds": (-7.20, 1.64),
    "sled_rail_y_half": 0.135,
    "rear_wall_y": 4.60,
    "camera_back_wall_y": -5.80,
    "ceiling_z": 4.55,
    "gantry_z": 3.68,
    "camera_corridor_y_range": (-3.20, -0.18),
    "tripod_cam_primary": (0.48, 2.38, 0.0),
    "tripod_cam_secondary": (-1.58, 2.68, 0.0),
    "flood_left": (-0.68, 3.05, 0.0),
    "flood_right": (1.65, 2.95, 0.0),
}


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any = None, *, uv_scale: float = 0.5, bevel_w: float = 0.0) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bm = bmesh.new()
    m = Matrix.Scale(max(1e-4, x1 - x0), 4, (1, 0, 0)) @ Matrix.Scale(max(1e-4, y1 - y0), 4, (0, 1, 0)) @ Matrix.Scale(max(1e-4, z1 - z0), 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    uv_l = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        for lp in f.loops:
            p = lp.vert.co
            lp[uv_l].uv = ((p.x + cx) * uv_scale, (p.y + cy) * uv_scale) if abs(n.z) >= max(abs(n.x), abs(n.y)) else (((p.x + cx) * uv_scale, (p.z + cz) * uv_scale) if abs(n.y) >= abs(n.x) else ((p.y + cy) * uv_scale, (p.z + cz) * uv_scale))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = (cx, cy, cz)
    return _link(col, obj, parent)


def _make_fiducial_disc(col: Any, name: str, loc: tuple[float, float, float], radius: float, mat: Any, parent: Any = None) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=32, radius1=radius, radius2=radius, depth=0.004, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    return _link(col, obj, parent)


def _import_glb(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, list[Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.12
    _link(col, root, parent)
    imp_set = set(imported)
    meshes: list[Any] = []
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
        if obj.type == "MESH":
            meshes.append(obj)
    return root, meshes


def _instance_glb_root(col: Any, src_root: Any, meshes: list[Any], new_name: str, parent: Any = None) -> Any:
    bpy.context.view_layer.update()
    inv_root = src_root.matrix_world.inverted()
    root = bpy.data.objects.new(new_name, None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.12
    _link(col, root, parent)
    for idx, m in enumerate(meshes):
        dup = m.copy()
        dup.name = f"{new_name}_M{idx:02d}"
        dup.matrix_basis = inv_root @ m.matrix_world
        _link(col, dup, root)
    return root


def _patch_glass_slot(meshes: list[Any], slot_sub: str, replacement_mat: Any = None) -> None:
    sub_l = slot_sub.lower()
    for m in meshes:
        for slot in m.material_slots:
            mat = slot.material
            if mat is None or sub_l not in mat.name.lower():
                continue
            if replacement_mat is not None:
                slot.material = replacement_mat
            elif mat.use_nodes and mat.node_tree and not any(n.type == "LIGHT_PATH" for n in mat.node_tree.nodes):
                nt = mat.node_tree
                bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
                if bsdf is not None and out is not None:
                    MV.shadow_bypass(nt, bsdf.outputs["BSDF"], out)


def _setup_mode_b_world() -> Any:
    aid, exr = C.ASSET_IDS["hdri_lab_primary"], None
    for cand in ("studio_small_09", aid, "hospital_room_2"):
        for res in ("4k", "2k"):
            p = cc0.DEFAULT_CACHE_DIR / "hdris" / f"{cand}_{res}.exr"
            if p.is_file() and p.stat().st_size > 0:
                aid, exr = cand, p
                break
        if exr is not None:
            break
    try:
        return cc0.apply_hdri_world(aid, res="4k", strength=0.86, rot_z_deg=32.0, exr_path_override=exr)
    except Exception:  # noqa: BLE001
        w = bpy.context.scene.world or bpy.data.worlds.new("Airbag_ModeB_World")
        bpy.context.scene.world, w.use_nodes = w, True
        return w


def _make_area(col: Any, parent: Any, name: str, loc: tuple[float, float, float], tgt: tuple[float, float, float], energy: float, color: tuple[float, float, float], sx: float, sy: float, spread_deg: float = 95.0) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.color, ld.shape, ld.size, ld.size_y = float(energy), color, "RECTANGLE", float(sx), float(sy)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ") if d.length > 1e-6 else Euler()
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    if hasattr(obj, "visible_glossy"):
        obj.visible_glossy = False
    return _link(col, obj, parent)


def _build_clinical_lighting(col: Any, root: Any) -> dict[str, Any]:
    """Bright high-contrast crash-lab gantry rig: vibrant metallic clearcoat + crisp crumple modeling + sculpted warm skin."""
    c_6k, c_warm, c_bnc, c_rim = (0.96, 0.98, 1.00), (1.00, 0.94, 0.88), (0.82, 0.91, 1.00), (0.88, 0.95, 1.00)
    return {
        "overhead_main": _make_area(col, root, "Lab_Overhead_Softbox_Main", (0.55, -0.30, 3.40), (0.45, 0.0, 0.85), 310.0, c_6k, 2.8, 1.6, 58.0),
        "front_key": _make_area(col, root, "Lab_Front_Clinical_Key", (-0.18, -3.10, 2.40), (0.25, 0.0, 0.92), 95.0, c_warm, 1.9, 1.3, 56.0),
        "floor_bounce": _make_area(col, root, "Lab_PowderBlue_Bounce", (0.80, -3.10, 0.55), (0.40, 0.0, 0.85), 42.0, c_bnc, 3.2, 1.4, 92.0),
        "rear_rim": _make_area(col, root, "Lab_Rear_Gantry_Rim", (0.10, 2.75, 2.65), (0.05, 0.0, 0.98), 220.0, c_rim, 2.8, 1.2, 56.0),
        "barrier_flood": _make_area(col, root, "Lab_Barrier_Impact_Flood", (1.20, -2.35, 2.30), (1.15, 0.05, 0.55), 225.0, c_6k, 1.9, 1.3, 58.0),
        "engine_rim": _make_area(col, root, "Lab_Engine_Metallic_Rim", (1.28, 1.45, 1.85), (1.12, 0.20, 0.55), 195.0, c_rim, 1.4, 0.9, 50.0),
        "driver_key": _make_area(col, root, "Lab_Driver_Sculpt_Key", (0.12, -1.65, 2.15), (-0.42, 0.0, 1.08), 34.0, c_warm, 0.85, 0.65, 50.0),
        "inflator_fill": _make_area(col, root, "Lab_Inflator_Macro_Fill", (0.10, -1.35, 1.45), C.INFLATOR_POS, 42.0, c_6k, 0.78, 0.58, 54.0),
    }


def _build_hall_and_track(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    objs: dict[str, Any] = {
        "floor": _make_box(col, "Env_Lab_Floor", (-10.0, 8.0, -6.5, 8.0, -0.10, 0.0), mats["lab_epoxy_floor"], root, uv_scale=0.35),
        "wall_rear": _make_box(col, "Env_Lab_Wall_Rear", (-10.0, 8.0, 4.60, 4.82, 0.0, 4.60), mats["lab_clinical_wall"], root, uv_scale=0.35),
        "wall_cam_back": _make_box(col, "Env_Lab_Wall_CamBack", (-10.0, 8.0, -5.95, -5.75, 0.0, 4.60), mats["lab_clinical_wall"], root, uv_scale=0.35),
        "wall_east": _make_box(col, "Env_Lab_Wall_East", (5.20, 5.42, -6.0, 5.0, 0.0, 4.60), mats["lab_clinical_wall"], root, uv_scale=0.35),
        "wall_west": _make_box(col, "Env_Lab_Wall_West", (-8.60, -8.38, -6.0, 5.0, 0.0, 4.60), mats["lab_clinical_wall"], root, uv_scale=0.35),
        "ceiling": _make_box(col, "Env_Lab_Ceiling", (-10.0, 8.0, -6.5, 8.0, 4.55, 4.75), mats["lab_clinical_wall"], root, uv_scale=0.35),
    }
    m_rail, m_yel, m_blk = mats["sled_forged_steel"], mats["floor_tape_yellow"], mats["floor_tape_black"]
    _make_box(col, "Env_SledRail_Left", (-7.20, 1.64, -0.155, -0.105, 0.0, 0.014), m_rail, root, bevel_w=0.002)
    _make_box(col, "Env_SledRail_Right", (-7.20, 1.64, 0.105, 0.155, 0.0, 0.014), m_rail, root, bevel_w=0.002)
    _make_box(col, "Env_SledRail_Slot", (-7.20, 1.64, -0.042, 0.042, 0.0, 0.004), m_blk, root)
    for i, tx in enumerate((-6.4, -5.6, -4.8, -4.0, -3.2, -2.4, -1.6, -0.8, 0.0, 0.8, 1.45)):
        _make_box(col, f"Env_SledTie_{i:02d}", (tx - 0.04, tx + 0.04, -0.19, 0.19, 0.0, 0.009), m_rail, root, bevel_w=0.001)
    _make_box(col, "Env_LaneLine_PosY", (-5.5, 1.64, 1.18, 1.25, 0.0, 0.002), m_yel, root)
    _make_box(col, "Env_LaneLine_NegY", (-5.5, 1.64, -1.25, -1.18, 0.0, 0.002), m_yel, root)
    for idx in range(10):
        tx = -3.0 + idx * 0.50
        _make_box(col, f"Env_DistTick_{idx:02d}", (tx - 0.035, tx + 0.035, 1.04, 1.38, 0.0, 0.0025), m_blk if idx % 2 == 0 else m_yel, root)
    _make_box(col, "Env_RearCalib_Bar", (-3.2, 3.6, 4.55, 4.59, 1.18, 1.32), m_blk, root)
    for idx in range(14):
        cx = -3.0 + idx * 0.50
        _make_box(col, f"Env_RearCalib_Seg_{idx:02d}", (cx - 0.12, cx + 0.12, 4.54, 4.59, 1.19, 1.31), m_yel if idx % 2 == 0 else m_blk, root)
    for idx, fx in enumerate((-2.20, -0.60, 0.90, 2.40)):
        _make_fiducial_disc(col, f"Env_WallFiducial_{idx:02d}", (fx, 4.54, 1.56), 0.11, mats["dummy_fiducial_target"], root)
    for idx, gy in enumerate((-0.95, 0.95, 2.35)):
        _make_box(col, f"Env_GantryBeam_{idx:02d}", (-5.5, 4.5, gy - 0.06, gy + 0.06, 3.68, 3.84), mats["lab_gantry_steel"], root, bevel_w=0.005)
    for idx, gx in enumerate((-3.5, -1.0, 1.5, 3.8)):
        _make_box(col, f"Env_GantryCross_{idx:02d}", (gx - 0.05, gx + 0.05, -1.05, 2.45, 3.74, 3.88), mats["lab_gantry_steel"], root, bevel_w=0.004)
    return objs


def _build_main_barrier(col: Any, mats: dict[str, Any], root: Any) -> Any:
    x0, x1, y0, y1, z0, z1 = C.BARRIER_FACE_X, C.BARRIER_FACE_X + 1.20, -0.76, 1.48, 0.0, 2.05
    bm = bmesh.new()
    m = Matrix.Scale(x1 - x0, 4, (1, 0, 0)) @ Matrix.Scale(y1 - y0, 4, (0, 1, 0)) @ Matrix.Scale(z1 - z0, 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=2, affect="EDGES")
    for face in bm.faces:
        face.material_index = 0 if (face.normal.x < -0.5 or face.normal.y < -0.5) else 1
    me = bpy.data.meshes.new("Env_IIHS_CrashBarrier_Mesh")
    me.materials.append(mats["barrier_concrete_chevron"])
    me.materials.append(mats["barrier_concrete_raw"])
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("Env_IIHS_CrashBarrier", me)
    obj.location = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
    _link(col, obj, root)
    _make_box(col, "Env_Barrier_Plinth", (x0 + 0.005, x1 + 0.04, y0 - 0.02, y1 + 0.02, 0.0, 0.12), mats["sled_forged_steel"], root, bevel_w=0.004)
    _make_fiducial_disc(col, "Env_Barrier_Fiducial", (x0 + 0.32, y0 - 0.004, 1.12), 0.085, mats["dummy_fiducial_target"], root)
    return obj


def _build_staged_lab_props(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    staged: dict[str, Any] = {}
    bar_r, bar_m = _import_glb(col, "concrete_crash_barrier.glb", "Env_FlankBarrier_Wing", root)
    bar_r.location, bar_r.rotation_euler = (2.25, 2.32, 0.0), Euler((0.0, 0.0, math.radians(90.0)), "XYZ")
    for nm, loc in (("Env_FlankBarrier_RearL", (-1.60, 3.78, 0.0)), ("Env_FlankBarrier_RearR", (0.28, 3.78, 0.0))):
        _instance_glb_root(col, bar_r, bar_m, nm, root).location = loc
    staged["flank_barriers"] = bar_r

    fl_r, fl_m = _import_glb(col, "lab_ceiling_fluorescent.glb", "Env_Fluorescent_00", root)
    _patch_glass_slot(fl_m, "glass", mats["lab_fluorescent_emit"])
    fl_pts = ((-1.6, -0.95, 3.66), (0.4, -0.95, 3.66), (2.2, -0.95, 3.66), (-1.6, 0.95, 3.66), (0.4, 0.95, 3.66), (2.2, 0.95, 3.66))
    fl_r.location = fl_pts[0]
    for i, pos in enumerate(fl_pts[1:], start=1):
        _instance_glb_root(col, fl_r, fl_m, f"Env_Fluorescent_{i:02d}", root).location = pos
    staged["fluorescents"] = fl_r

    tri_r, tri_m = _import_glb(col, "lab_tripod_full.glb", "Env_Tripod_Primary", root)
    cam_r, cam_m = _import_glb(col, "high_speed_camera.glb", "Env_HighSpeedCam_Primary", root)
    _patch_glass_slot(cam_m, "glass", None)
    p1, p2 = LAB_ANCHORS["tripod_cam_primary"], LAB_ANCHORS["tripod_cam_secondary"]
    tri_r.location, cam_r.location, cam_r.rotation_euler = p1, (p1[0], p1[1], 1.289), Euler((0.0, 0.0, math.radians(-12.0)), "XYZ")
    _instance_glb_root(col, tri_r, tri_m, "Env_Tripod_Secondary", root).location = p2
    cam_s = _instance_glb_root(col, cam_r, cam_m, "Env_HighSpeedCam_Secondary", root)
    cam_s.location, cam_s.rotation_euler = (p2[0], p2[1], 1.289), Euler((0.0, 0.0, math.radians(26.0)), "XYZ")
    staged["high_speed_cams"] = (cam_r, cam_s)

    fld_r, fld_m = _import_glb(col, "studio_flood_light.glb", "Env_FloodLight_Left", root)
    _patch_glass_slot(fld_m, "glass", mats["lab_fluorescent_emit"])
    fld_r.location, fld_r.rotation_euler = LAB_ANCHORS["flood_left"], Euler((0.0, 0.0, math.radians(-158.0)), "XYZ")
    fld_2 = _instance_glb_root(col, fld_r, fld_m, "Env_FloodLight_Right", root)
    fld_2.location, fld_2.rotation_euler = LAB_ANCHORS["flood_right"], Euler((0.0, 0.0, math.radians(148.0)), "XYZ")
    staged["flood_lights"] = (fld_r, fld_2)

    cone_r, cone_m = _import_glb(col, "lab_safety_cone.glb", "Env_SafetyCone_00", root)
    c_pts = ((-2.05, 2.02, 0.0), (1.22, 2.04, 0.0), (3.15, 2.08, 0.0))
    cone_r.location, cone_r.scale = c_pts[0], (0.72, 0.72, 0.72)
    for i, pos in enumerate(c_pts[1:], start=1):
        inst = _instance_glb_root(col, cone_r, cone_m, f"Env_SafetyCone_{i:02d}", root)
        inst.location, inst.scale = pos, (0.72, 0.72, 0.72)
    staged["safety_cones"] = cone_r

    cab_r, cab_m = _import_glb(col, "lab_floor_cables.glb", "Env_FloorCables_00", root)
    c_specs = (((0.55, 2.78, 0.0), 12.0), ((-1.45, 3.05, 0.0), -24.0), ((1.85, 1.86, 0.0), 78.0))
    cab_r.location, cab_r.rotation_euler = c_specs[0][0], Euler((0.0, 0.0, math.radians(c_specs[0][1])), "XYZ")
    for i, (pos, yaw) in enumerate(c_specs[1:], start=1):
        inst = _instance_glb_root(col, cab_r, cab_m, f"Env_FloorCables_{i:02d}", root)
        inst.location, inst.rotation_euler = pos, Euler((0.0, 0.0, math.radians(yaw)), "XYZ")
    staged["floor_cables"] = cab_r
    return staged


def build_environment_and_lighting(col: Any, mats: dict[str, Any], local_roots: dict[str, Any] | None = None) -> dict[str, Any]:
    """Assemble the Mode B IIHS Crash-Test Barrier Lab environment and clinical lighting."""
    env_root = bpy.data.objects.new("Env_CrashLab_Root", None)
    env_root.empty_display_type = "PLAIN_AXES"
    _link(col, env_root)
    return {
        "root": env_root,
        "world": _setup_mode_b_world(),
        "lights": _build_clinical_lighting(col, env_root),
        "hall": _build_hall_and_track(col, mats, env_root),
        "barrier": _build_main_barrier(col, mats, env_root),
        "props": _build_staged_lab_props(col, mats, env_root),
        "anchors": LAB_ANCHORS,
    }


build_env = build_environment_and_lighting
