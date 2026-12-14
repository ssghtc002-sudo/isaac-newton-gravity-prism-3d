"""hero_jet_flares.py — True-Heading QF-16 Drone, FLIR Ironbow Twin & Sleek Target-Lock HUD (<= 220 lines)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
_EP_DIR = _EP_SRC.parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import cc0_assets  # noqa: E402
import cinema_camera as CAM  # noqa: E402
import hero_flares_debris as FD  # noqa: E402
import missile_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402


def _set_obj_mat(obj: Any, mat: Any) -> None:
    """Assign material via OBJECT-linked slots so sunlit & IR twins share zero-copy mesh data."""
    if obj.type != "MESH" or mat is None:
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    for slot in obj.material_slots:
        slot.link = "OBJECT"
        slot.material = mat


def _link_bm(
    name: str, bm: Any, col: Any, parent: Any | None, mats: list[Any], shadow: bool = True, smooth: bool = True
) -> Any:
    mesh = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            mesh.materials.append(m)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = smooth
    obj = bpy.data.objects.new(name, mesh)
    if parent is not None:
        obj.parent = parent
    obj.visible_shadow = shadow
    col.objects.link(obj)
    return obj


def _build_f16_afterburner_mesh() -> Any:
    """Dual-layer coaxial 36x28 open-lathe supersonic afterburner + inner Mach shock-diamond core."""
    bm = bmesh.new()
    segs, rings = 36, 28
    for x_noz, length, r_base, r_tip, amp in ((-2.22, 2.90, 0.180, 0.020, 0.12), (-2.18, 2.20, 0.114, 0.014, 0.24)):
        r_verts: list[list[Any]] = []
        for ri in range(rings):
            u = ri / float(rings - 1)
            x = (x_noz - length) + u * length
            mach = 1.0 + amp * math.sin(u * math.pi * 5.0) * math.sin(u * math.pi)
            rad = r_tip + r_base * (u ** 0.72) * mach
            r_verts.append([
                bm.verts.new((x, rad * math.cos(2.0 * math.pi * s / segs), rad * math.sin(2.0 * math.pi * s / segs)))
                for s in range(segs)
            ])
        for ri in range(rings - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _clone_tree_ir(src: Any, new_parent: Any, col: Any, mats: dict[str, Any], out_meshes: list[Any]) -> Any:
    """Recursively clone exact GLB transform tree under `ir_root` (zero-copy mesh data, 0.000mm drift)."""
    clone = bpy.data.objects.new(f"{src.name}_IR", src.data if src.type == "MESH" else None)
    clone.parent, clone.matrix_parent_inverse = new_parent, src.matrix_parent_inverse.copy()
    clone.location, clone.rotation_mode = src.location.copy(), src.rotation_mode
    clone.rotation_euler, clone.rotation_quaternion, clone.scale = src.rotation_euler.copy(), src.rotation_quaternion.copy(), src.scale.copy()
    col.objects.link(clone)
    if clone.type == "MESH":
        _set_obj_mat(clone, mats["jet_thermal_nozzle"] if "motor" in src.name.lower() else mats["jet_thermal_ir"])
        clone.visible_shadow = False
        out_meshes.append(clone)
    for child in list(src.children):
        _clone_tree_ir(child, clone, col, mats, out_meshes)
    return clone


def _build_f16_drone(col: Any, mats: dict[str, Any], drone_root: Any) -> dict[str, Any]:
    """Import real staged `f16_fighter_jet.glb` (+X nose, -X nozzle, 0 decals) + exact FLIR Ironbow twin."""
    sun_root = cc0_assets.import_3d_asset(
        _EP_DIR / "assets" / "f16_fighter_jet.glb", root_name="QF16_Drone_Sunlit",
        collection=col, target_max_dim_m=5.20, ground_z0=False,
    )
    sun_root.parent = drone_root
    sun_root.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), "XYZ")
    sun_root.location = Vector((0.0, 0.0, 0.343))

    bpy.context.view_layer.update()
    inv_d = drone_root.matrix_world.inverted()
    sun_meshes, ir_meshes, tail_objs, removed = [], [], [], 0
    noz_mat = mats.get("jet_exhaust_nozzle", mats["tungsten_vane"])
    for ch in list(sun_root.children_recursive):
        if ch.type != "MESH":
            continue
        low = ch.name.lower()
        if "decal" in low or len(ch.data.polygons) < 4:
            bpy.data.objects.remove(ch, do_unlink=True)
            removed += 1
            continue
        is_canopy, is_nozzle = ("glass" in low), ("motor" in low)
        is_tail = ("top wing" in low) or ("back wings" in low) or ("tail" in low) or ("rudder" in low)
        if low == "body":
            to_d = inv_d @ ch.matrix_world
            bm_b, bm_s = bmesh.new(), bmesh.new()
            bm_b.from_mesh(ch.data)
            stab_fs = [f for f in bm_b.faces if (to_d @ f.calc_center_median()).x < -1.52 and abs((to_d @ f.calc_center_median()).y) > 0.22]
            if stab_fs:
                vmap: dict[int, Any] = {}
                for f in stab_fs:
                    vs = [vmap.setdefault(v.index, bm_s.verts.new(v.co)) for v in f.verts]
                    try:
                        bm_s.faces.new(vs)
                    except ValueError:
                        pass
                bmesh.ops.delete(bm_b, geom=stab_fs, context="FACES")
                bm_b.normal_update()
                bm_b.to_mesh(ch.data)
                s_obj = _link_bm("QF16_Tail_Stabilators", bm_s, col, ch.parent, [mats["jet_airframe"]], shadow=True)
                s_obj.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
                s_obj.location, s_obj.rotation_mode = ch.location.copy(), ch.rotation_mode
                s_obj.rotation_euler, s_obj.rotation_quaternion, s_obj.scale = ch.rotation_euler.copy(), ch.rotation_quaternion.copy(), ch.scale.copy()
                _set_obj_mat(s_obj, mats["jet_airframe"])
                sun_meshes.append(s_obj)
                tail_objs.append(s_obj)
            else:
                bm_s.free()
            bm_b.free()

        _set_obj_mat(ch, mats["sapphire_dome"] if is_canopy else (noz_mat if is_nozzle else mats["jet_airframe"]))
        if is_canopy:
            ch.visible_shadow = False
        sun_meshes.append(ch)
        if is_tail:
            tail_objs.append(ch)

    ir_root = _clone_tree_ir(sun_root, drone_root, col, mats, ir_meshes)
    ir_root.name = "QF16_Drone_ThermalIR"
    afterburner = _link_bm("QF16_Afterburner_Plume", _build_f16_afterburner_mesh(), col, drone_root, [mats["jet_afterburner"]], shadow=False)
    for obj in sun_meshes:
        win = [(1, 599), (1429, C.EV["tail_blast"] - 1)] if obj in tail_objs else [(1, 599), (1429, C.TOTAL_FRAMES)]
        SA.keyframe_visibility(obj, win, total_frames=C.TOTAL_FRAMES)
    for obj in ir_meshes:
        SA.keyframe_visibility(obj, [(600, 1428)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(afterburner, [(1, C.EV["tail_blast"])], total_frames=C.TOTAL_FRAMES)
    return {"sun_root": sun_root, "ir_root": ir_root, "afterburner": afterburner, "tail_objs": tail_objs, "removed_decals": removed}


def _build_wing_lock_reticle(col: Any, drone_root: Any, mats: dict[str, Any]) -> Any:
    """Sleek military camera-facing IR target-lock HUD brackets + precision tick marks + lock diamond."""
    del drone_root
    ret_root = bpy.data.objects.new("IR_Wing_Lock_Reticle", None)
    col.objects.link(ret_root)

    bm = bmesh.new()
    bx, by, arm, thk = 2.08, 1.16, 0.44, 0.020
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * (bx - arm * 0.5), sy * by, 0.0)) @ Matrix.Diagonal((arm, thk, thk, 1.0)))
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx * bx, sy * (by - arm * 0.5), 0.0)) @ Matrix.Diagonal((thk, arm, thk, 1.0)))
    for tx, ty, dx, dy in ((0.0, by + 0.08, thk, 0.14), (0.0, -by - 0.08, thk, 0.14),
                           (bx + 0.08, 0.0, 0.14, thk), (-bx - 0.08, 0.0, 0.14, thk)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((tx, ty, 0.0)) @ Matrix.Diagonal((dx, dy, thk, 1.0)))
    ret_mesh = _link_bm("IR_Wing_Lock_Brackets", bm, col, ret_root, [mats["ir_lock_reticle"]], shadow=False)

    bm_d = bmesh.new()
    ds = 0.24
    for ang in (45.0, -45.0):
        for off in (-ds * 0.5, ds * 0.5):
            m = Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((0.0, off, 0.0)) @ Matrix.Diagonal((ds, thk * 0.9, thk * 0.9, 1.0))
            bmesh.ops.create_cube(bm_d, size=1.0, matrix=m)
    lock_dia = _link_bm("IR_Wing_Lock_Diamond", bm_d, col, ret_root, [mats["ir_lock_reticle"]], shadow=False)

    kfs = sorted({*range(756, 1429, 6), 756, 773, 830, 887, 898, 1080, 1300, 1428})
    prev_e: tuple[float, float, float] | None = None
    for fi in kfs:
        ff = float(fi)
        dp = Vector(C.drone_pose(ff)["loc"])
        cp = Vector(CAM.effective_camera_pose_at(ff)["loc"])
        v_cam = cp - dp
        dist = max(3.5, v_cam.length)
        dir_cam = v_cam / dist
        sc_base = 1.48 if fi <= 773 else (C.lerp(1.48, 0.86, C.smoothstep(773.0, 887.0, ff)) if fi < 887 else (
            C.lerp(0.86, 0.90, C.smoothstep(887.0, 898.0, ff)) if fi <= 898 else 0.90))
        off_m = min(dist * 0.55, 6.5)
        sc = sc_base * ((dist - off_m) / dist)
        eu = dir_cam.to_track_quat("Z", "Y").to_euler("XYZ")
        prev_e = SA.unwrap_euler_xyz((eu.x, eu.y, eu.z), prev_e)
        ret_root.location = dp + dir_cam * off_m
        ret_root.rotation_euler, ret_root.scale = Euler(prev_e, "XYZ"), Vector((sc, sc, sc))
        for prop in ("location", "rotation_euler", "scale"):
            ret_root.keyframe_insert(prop, frame=fi)

    SA.keyframe_visibility(ret_mesh, [(758, 1428)], total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(lock_dia, [(C.EV["wing_shape_lock"], 1428)], total_frames=C.TOTAL_FRAMES)
    return ret_root


def build_jet_and_flares(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble QF-16 target drone, FLIR Ironbow twin, sleek lock HUD, 8 multi-shell flares & molten-rim debris."""
    drone_root = local_roots["drone"]
    drone_root.hide_viewport = drone_root.hide_render = False
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=[(1870, 2040)])
    prev_rot: tuple[float, float, float] | None = None
    for fi in kfs:
        pose = C.drone_pose(float(fi))
        drone_root.location = Vector(pose["loc"])
        prev_rot = SA.unwrap_euler_xyz(pose["rot_rad"], prev_rot)
        drone_root.rotation_mode, drone_root.rotation_euler = "XYZ", Euler(prev_rot, "XYZ")
        drone_root.keyframe_insert("location", frame=fi)
        drone_root.keyframe_insert("rotation_euler", frame=fi)

    jet = _build_f16_drone(col, mats, drone_root)
    reticle = _build_wing_lock_reticle(col, drone_root, mats)
    flares = FD.build_8_decoy_flares(col, mats)
    debris = FD.build_tail_debris(col, mats)
    return {"root": drone_root, "jet": jet, "reticle": reticle, "flares": flares, "debris": debris}
