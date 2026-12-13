"""hero_rpg_flight.py — Watertight Matte Olive-Drab PG-7VM Flight Rocket, Ordnance Band, 4 Swept Fins & 6 Canted Nozzles."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import rpg_contract as C
import studio_animation as SA

_EP_DIR = Path(__file__).resolve().parents[1]


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj.name not in col.objects:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def make_obj(name: str, bm: Any, mats_list: list[Any], col: Any, parent: Any = None, smooth: bool = True) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats_list:
        mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth and mesh.polygons:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    return link_obj(col, bpy.data.objects.new(name, mesh), parent)


def _import_glb_asset(glb_path: Path, root_name: str, col: Any, target_max_dim_m: float) -> tuple[Any, list[Any]]:
    asset_root = cc0.import_3d_asset(glb_path, root_name=root_name, collection=col, target_max_dim_m=target_max_dim_m, ground_z0=False)
    meshes, stack = [], [asset_root]
    while stack:
        cur = stack.pop()
        stack.extend(cur.children)
        if cur.type == "MESH":
            meshes.append(cur)
    return asset_root, meshes


def _fin_angle_deg(f: float) -> float:
    f_exit, f_snap, f_lock = float(C.EV["tube_exit"]), float(C.EV["fin_snap"]), float(C.EV["fin_lock"])
    if f < f_exit:
        return 0.0
    if f < f_snap:
        return 18.0 * C.smoothstep(f_exit, f_exit + 32.0, f)
    return (18.0 + (72.0 / 90.0) * C.tail_fin_deploy_deg(f)) if f < f_lock else C.tail_fin_deploy_deg(f)


def _build_swept_steel_fin_blade(name: str, mat: Any, col: Any, hinge_parent: Any) -> Any:
    bm = bmesh.new()
    span, thk = 0.138, 0.0012
    pts_lo = [(0.0, -thk, -0.020), (0.0, -thk, 0.022), (span, -thk * 0.7, -0.016), (span, -thk * 0.7, -0.038)]
    pts_hi = [(0.0, thk, -0.020), (0.0, thk, 0.022), (span, thk * 0.7, -0.016), (span, thk * 0.7, -0.038)]
    vl, vh = [bm.verts.new(p) for p in pts_lo], [bm.verts.new(p) for p in pts_hi]
    bm.faces.new((vl[3], vl[2], vl[1], vl[0]))
    bm.faces.new((vh[0], vh[1], vh[2], vh[3]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vl[i], vl[j], vh[j], vh[i]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.00045, segments=2, affect="EDGES")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.0046, radius2=0.0046, depth=0.011, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    return make_obj(name, bm, [mat], col, hinge_parent, smooth=False)


def _assign_flight_warhead_zones(full_meshes: list[Any], mats: dict[str, Any]) -> None:
    """Assign matte Soviet olive-drab warhead + yellow ordnance band + dark parkerized gunmetal nose & motor tube."""
    bpy.context.view_layer.update()
    for o in full_meshes:
        me = o.data
        if len(me.materials) > 0:
            me.materials[0] = mats["olive_warhead"]
        else:
            me.materials.append(mats["olive_warhead"])
        idx_tail = len(me.materials)
        me.materials.append(mats["tail_gunmetal"])
        idx_nose = len(me.materials)
        me.materials.append(mats["tube_steel"])
        idx_band = len(me.materials)
        me.materials.append(mats.get("ordnance_band", mats["gold_highlight"]))
        mw = o.matrix_world
        for poly in me.polygons:
            wx = (mw @ poly.center).x
            if wx > -0.048:
                poly.material_index = idx_nose
            elif -0.194 < wx < -0.178:
                poly.material_index = idx_band
            elif wx > -0.375:
                poly.material_index = 0
            else:
                poly.material_index = idx_tail
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()


def build_flight_rocket(col: Any, mats: dict[str, Any], root: Any) -> dict[str, Any]:
    """100% sealed watertight matte Soviet olive-drab PG-7VM flight rocket, 4 swept fins & 6 canted sustainer nozzles."""
    spin_pivot = link_obj(col, bpy.data.objects.new("Rocket_Spin_Pivot", None), root)
    full_root, full_meshes = _import_glb_asset(_EP_DIR / "assets" / "pg7vm_rocket_full.glb", "Hero_PG7VM_Root", col, C.WARHEAD_LEN_M)
    full_root.parent = spin_pivot
    full_root.location, full_root.rotation_euler = Vector((-0.4625, 0.0, 0.0)), Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
    _assign_flight_warhead_zones(full_meshes, mats)

    bm_noz = bmesh.new()
    for i in range(6):
        ang = math.radians(i * 60.0 + 30.0)
        m_noz = Matrix.Rotation(ang, 4, "X") @ Matrix.Translation((C.SUSTAINER_NOZZLE_LOCAL_X, 0.0, 0.022)) @ Matrix.Rotation(math.radians(-68.0), 4, "Y")
        bmesh.ops.create_cone(bm_noz, cap_ends=True, cap_tris=False, segments=20, radius1=0.0052, radius2=0.0085, depth=0.024, matrix=m_noz)
    bmesh.ops.create_cone(bm_noz, cap_ends=True, cap_tris=False, segments=28, radius1=0.0155, radius2=0.0155, depth=0.028, matrix=Matrix.Translation((C.TAIL_FIN_HINGE_LOCAL_X, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    nozzles = make_obj("PG7V_Sustainer_Nozzles", bm_noz, [mats["tube_steel"]], col, spin_pivot)

    fins: list[Any] = []
    for i in range(4):
        mount = link_obj(col, bpy.data.objects.new(f"PG7V_FinMount_{i}", None), spin_pivot)
        mount.location = Vector((C.TAIL_FIN_HINGE_LOCAL_X, 0.0, 0.0))
        mount.rotation_euler = Euler((math.radians(45.0 + i * 90.0), 0.0, 0.0), "XYZ")
        hinge = link_obj(col, bpy.data.objects.new(f"PG7V_FinHinge_{i}", None), mount)
        hinge.location = Vector((0.0, 0.0, 0.0145))
        _build_swept_steel_fin_blade(f"PG7V_Fin_{i}", mats["tail_gunmetal"], col, hinge)
        fins.append(hinge)

    swap_f = int(C.EV["nose_impact"]) - 4
    for o in full_meshes + [nozzles]:
        SA.keyframe_visibility(o, [(1, swap_f)], total_frames=C.TOTAL_FRAMES)

    kf_move = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=4, dense_windows=[(C.EV["booster_fire"] - 2, C.EV["fin_lock"] + 20), (C.EV["sustainer_ignite"] - 4, C.EV["nose_impact"] + 4)])
    for f in kf_move:
        root.location = Vector((C.rocket_nose_x(float(f)), 0.0, 0.0))
        root.keyframe_insert("location", frame=f)
        spin_pivot.rotation_euler = Euler((math.radians(C.rocket_spin_deg(float(f))), 0.0, 0.0), "XYZ")
        spin_pivot.keyframe_insert("rotation_euler", frame=f)
        ang_rad = math.radians(_fin_angle_deg(float(f)))
        for h in fins:
            h.rotation_euler = Euler((0.0, -ang_rad, 0.0), "XYZ")
            h.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp((root, spin_pivot, *fins), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"spin_pivot": spin_pivot, "full_meshes": full_meshes, "head_meshes": [], "fins": fins, "nozzles": nozzles}
