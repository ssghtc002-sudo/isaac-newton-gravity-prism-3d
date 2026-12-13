"""hero_taser_anatomy.py — Round-5 NIH Heart+Lungs Orchestrator delegating Thorax & Muscles+Nerves (<= 175 lines)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_taser_muscles as MUSC
import hero_taser_thorax as THX
import studio_animation as SA
import taser_contract as C

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_HEART_GLB = _ASSETS_DIR / "hra_human_heart.glb"
_LUNG_GLB = _ASSETS_DIR / "hra_human_lungs.glb"


def _make_capped_tube(
    name: str, pts: list[tuple[float, float, float, float]], bevel_r: float,
    mat: Any, col: Any, parent: Any,
) -> Any:
    cu = bpy.data.curves.new(f"{name}_Curve", "CURVE")
    cu.dimensions, cu.resolution_u, cu.use_fill_caps = "3D", 14, True
    cu.bevel_depth, cu.bevel_resolution = float(bevel_r), 6
    cu.materials.append(mat)
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
    for i, (x, y, z, rad) in enumerate(pts):
        sp.points[i].co, sp.points[i].radius = (x, y, z, 1.0), float(rad)
    obj = bpy.data.objects.new(name, cu)
    obj.parent, obj.visible_shadow = parent, False
    col.objects.link(obj)
    return obj


def _build_nih_heart(pivot_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Import real 82K-vert NIH HuBMAP Male Heart + deeply seated great vessels beating calmly at 72 BPM."""
    if not _HEART_GLB.is_file():
        raise FileNotFoundError(f"Missing staged NIH heart GLB: {_HEART_GLB}")
    heart_pivot = bpy.data.objects.new("Hero_NIH_Heart_Pivot", None)
    heart_pivot.parent = pivot_root
    heart_pivot.location = (C.HEART_POS[0], C.HEART_POS[1] - C.DUMMY_STAND_Y, C.HEART_POS[2] - C.LAB_FLOOR_Z)
    col.objects.link(heart_pivot)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_HEART_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    mesh_objs = [o for o in new_objs if o.type == "MESH"]
    hvs = [o.matrix_world @ v.co for o in mesh_objs for v in o.data.vertices]
    hc = (
        Vector((
            0.5 * (min(v.x for v in hvs) + max(v.x for v in hvs)),
            0.5 * (min(v.y for v in hvs) + max(v.y for v in hvs)),
            0.5 * (min(v.z for v in hvs) + max(v.z for v in hvs)),
        ))
        if hvs else Vector((0.0187, -0.0376, 0.4761))
    )

    heart_meshes: list[Any] = []
    for obj in mesh_objs:
        mw = obj.matrix_world.copy()
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.parent, obj.matrix_parent_inverse = heart_pivot, Matrix.Identity(4)
        obj.matrix_basis = Matrix.Translation(-hc) @ mw
        while len(obj.data.materials) > 0:
            obj.data.materials.pop()
        obj.data.materials.append(mats["heart_tissue"])
        for p in obj.data.polygons:
            p.material_index = 0
        obj.data.update()
        obj.visible_shadow = False
        SA.keyframe_visibility(obj, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        heart_meshes.append(obj)
    for obj in list(new_objs):
        if obj.type != "MESH" and obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)

    vessels = (
        ("Heart_AorticArch", [(-0.004, -0.006, 0.000, 1.06), (-0.006, -0.002, 0.036, 1.02), (0.005, 0.008, 0.054, 0.98), (0.019, 0.022, 0.048, 0.94), (0.016, 0.036, -0.004, 0.90)], 0.0112, mats["aorta_tissue"]),
        ("Heart_SVC", [(-0.022, -0.004, -0.004, 1.04), (-0.025, 0.002, 0.026, 1.00), (-0.027, 0.010, 0.052, 0.98), (-0.025, 0.020, 0.076, 0.96), (-0.022, 0.030, 0.098, 0.94)], 0.0092, mats["vena_cava"]),
        ("Heart_PulmTrunk", [(0.004, -0.022, -0.004, 1.04), (0.012, -0.012, 0.028, 0.98), (0.026, 0.004, 0.038, 0.94), (0.044, 0.016, 0.036, 0.90)], 0.0090, mats["vena_cava"]),
    )

    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    bvh_trees = [
        BVHTree.FromPolygons([mo.matrix_basis @ v.co for v in mo.data.vertices], [p.vertices for p in mo.data.polygons])
        for mo in heart_meshes if mo.type == "MESH" and len(mo.data.polygons) > 0
    ]

    def _project_anterior(x: float, z: float, offset: float = 0.0003) -> tuple[float, float, float]:
        best_p: Vector | None = None
        best_n: Vector | None = None
        p0, d0 = Vector((x, -0.18, z)), Vector((0.0, 1.0, 0.0))
        for bvh in bvh_trees:
            loc, norm, _, _ = bvh.ray_cast(p0, d0)
            if loc is not None and (best_p is None or loc.y < best_p.y):
                best_p, best_n = loc, norm.normalized()
        if best_p is not None and best_n is not None:
            out_dir = best_n if best_n.y < -0.15 else Vector((0.0, -1.0, 0.0))
            p_out = best_p + out_dir * offset
            return (p_out.x, p_out.y, p_out.z)
        return (x, -0.044, z)

    cor_mat = mats.get("coronary_vessel", mats["aorta_tissue"])
    coronary_specs = (
        # Sinuous tortuous LAD & RCA main trunks (8-10 pts, smooth taper 0.0018m -> 0.00045m, 0.3mm proud on epicardium)
        ("Heart_Coronary_LAD", [(0.000, 0.022, 1.00), (0.004, 0.015, 0.92), (0.003, 0.008, 0.84), (0.008, 0.001, 0.76), (0.009, -0.006, 0.68), (0.014, -0.013, 0.60), (0.015, -0.020, 0.52), (0.020, -0.027, 0.42), (0.021, -0.034, 0.33), (0.025, -0.040, 0.25)], 0.0018),
        ("Heart_Coronary_Diag1", [(0.008, 0.001, 0.86), (0.013, -0.002, 0.78), (0.016, -0.006, 0.68), (0.021, -0.009, 0.58), (0.024, -0.013, 0.48), (0.028, -0.016, 0.39), (0.031, -0.021, 0.32), (0.034, -0.024, 0.26)], 0.00125),
        ("Heart_Coronary_Diag2", [(0.014, -0.013, 0.82), (0.018, -0.016, 0.72), (0.021, -0.020, 0.62), (0.025, -0.022, 0.52), (0.028, -0.026, 0.43), (0.032, -0.029, 0.35), (0.034, -0.033, 0.28), (0.037, -0.036, 0.24)], 0.00105),
        ("Heart_Coronary_RCA", [(-0.012, 0.016, 0.96), (-0.017, 0.010, 0.88), (-0.019, 0.003, 0.80), (-0.023, -0.004, 0.72), (-0.021, -0.011, 0.64), (-0.023, -0.018, 0.54), (-0.019, -0.025, 0.44), (-0.018, -0.031, 0.34), (-0.014, -0.037, 0.26)], 0.0017),
        ("Heart_Coronary_RMarg", [(-0.023, -0.004, 0.82), (-0.018, -0.008, 0.72), (-0.016, -0.013, 0.62), (-0.011, -0.017, 0.52), (-0.009, -0.022, 0.43), (-0.005, -0.026, 0.35), (-0.003, -0.031, 0.28), (0.000, -0.035, 0.24)], 0.00105),
        # Fine side epicardial arterioles
        ("Heart_Coronary_ArtLAD", [(0.009, -0.006, 0.80), (0.004, -0.010, 0.66), (0.002, -0.016, 0.52), (-0.002, -0.021, 0.40), (-0.004, -0.026, 0.30)], 0.00068),
        ("Heart_Coronary_ArtD1", [(0.021, -0.009, 0.78), (0.024, -0.005, 0.64), (0.028, -0.003, 0.50), (0.032, -0.006, 0.38), (0.035, -0.009, 0.28)], 0.00062),
        ("Heart_Coronary_ArtRCA", [(-0.021, -0.011, 0.78), (-0.026, -0.015, 0.64), (-0.029, -0.021, 0.50), (-0.027, -0.027, 0.38), (-0.025, -0.032, 0.28)], 0.00064),
    )
    coronaries = [
        (cname, [(*_project_anterior(x, z), r) for x, z, r in cpts], cr, cor_mat)
        for cname, cpts, cr in coronary_specs
    ]
    for vname, vpts, vr, vmat in (*vessels, *coronaries):
        vo = _make_capped_tube(vname, vpts, vr, vmat, col, heart_pivot)
        SA.keyframe_visibility(vo, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        heart_meshes.append(vo)

    for f in sorted(set(range(920, 1421, 2)) | {1, C.EV["heartbeat_lub1"], C.TOTAL_FRAMES}):
        s = C.heart_beat_scale(float(f))
        heart_pivot.scale = (s, s * 0.996, 1.0 + (s - 1.0) * 0.85)
        heart_pivot.keyframe_insert("scale", frame=f)
    SA.set_fcurve_interp(heart_pivot, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("scale",))

    lights = []
    for nm, loc, col_rgb, e_max, soft in (
        ("Light_Heart_WarmKey", (-0.08, -0.11, 0.05), (1.0, 0.44, 0.22), 2.1, 0.105),
        ("Light_Heart_WarmRim", (0.10, 0.06, 0.05), (1.0, 0.28, 0.14), 1.2, 0.095),
    ):
        ld = bpy.data.lights.new(nm, "POINT")
        ld.color, ld.shadow_soft_size = col_rgb, soft
        lo = bpy.data.objects.new(nm, ld)
        lo.parent, lo.location = heart_pivot, loc
        col.objects.link(lo)
        for f in (1, 920, 960, 1180, 1214, 1265, 1380, 1418, C.TOTAL_FRAMES):
            ld.energy = e_max * C.xray_opacity(float(f)) * (0.88 + 2.4 * max(0.0, C.heart_beat_scale(float(f)) - 0.992))
            ld.keyframe_insert("energy", frame=f)
        lights.append(lo)
    return {"heart_pivot": heart_pivot, "heart_meshes": heart_meshes, "heart_light": lights[0], "heart_center": hc}


def _build_nih_lungs(pivot_root: Any, col: Any, mats: dict[str, Any], hc: Vector) -> list[Any]:
    """Import real NIH HuBMAP male lung lobes flanking the beating heart cleanly inside the thoracic cavity."""
    lung_path = _LUNG_GLB if _LUNG_GLB.is_file() else (cc0.DEFAULT_CACHE_DIR / "hra_organs" / "3d-vh-m-lung.glb")
    if not lung_path.is_file():
        try:
            lung_path = cc0.fetch_hra_organ("3d-vh-m-lung")
        except Exception:
            return []
    lung_pivot = bpy.data.objects.new("Hero_NIH_Lungs_Pivot", None)
    lung_pivot.parent = pivot_root
    lung_pivot.location = (C.HEART_POS[0], C.HEART_POS[1] - C.DUMMY_STAND_Y + 0.026, C.HEART_POS[2] - C.LAB_FLOOR_Z + 0.004)
    lung_pivot.scale = (1.06, 0.88, 0.94)
    col.objects.link(lung_pivot)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(lung_path))
    lungs: list[Any] = []
    for obj in [o for o in bpy.data.objects if o not in before]:
        if obj.type != "MESH" or "segment" not in obj.name.lower():
            if obj.name in bpy.data.objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            continue
        mw = obj.matrix_world.copy()
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
        obj.parent, obj.matrix_parent_inverse = lung_pivot, Matrix.Identity(4)
        obj.matrix_basis = Matrix.Translation(-hc) @ mw
        while len(obj.data.materials) > 0:
            obj.data.materials.pop()
        obj.data.materials.append(mats["lung_tissue"])
        for p in obj.data.polygons:
            p.material_index = 0
            p.use_smooth = True
        sub = obj.modifiers.new("SmoothLung", "SUBSURF")
        sub.levels, sub.render_levels = 1, 1
        obj.data.update()
        obj.visible_shadow = False
        SA.keyframe_visibility(obj, [(920, 1418)], total_frames=C.TOTAL_FRAMES)
        lungs.append(obj)
    return lungs


def build_anatomy(pivot_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    """Assemble NIH heart+vessels, NIH lungs, dark thoracic cavity+spine+diaphragm, ribs, sculpted muscles & flush nerves."""
    heart = _build_nih_heart(pivot_root, col, mats)
    lungs = _build_nih_lungs(pivot_root, col, mats, heart["heart_center"])
    cavity = THX.build_thoracic_cavity_spine_diaphragm(pivot_root, col, mats)
    ribs = THX.build_costal_ribs(pivot_root, col, mats)
    muscles = MUSC.build_sculpted_musculature(pivot_root, col, mats)
    nerves = MUSC.build_flush_motor_nerves(pivot_root, col, mats)
    return {**heart, "lungs": lungs, "cavity": cavity, "ribs": ribs, "muscles": muscles, "nerves": nerves, "nerve_beads": []}
