"""hero_jet_flares.py — True-Heading F-16 Target Drone, FLIR Twin, Camera-Facing Reticle & 8 Ballistic Flares (<= 330 lines)."""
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
    """Dual-layer coaxial 36x28 open-lathe supersonic afterburner + inner Mach shock-diamond core (X=-2.22..-5.05m)."""
    bm = bmesh.new()
    segs, rings = 36, 28
    for x_noz, length, r_base, r_tip, amp in ((-2.22, 2.84, 0.178, 0.022, 0.10), (-2.18, 2.15, 0.112, 0.014, 0.22)):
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
    """Recursively clone exact GLB empty+mesh transform tree under `ir_root` (zero-copy mesh data, 0.000mm drift)."""
    clone = bpy.data.objects.new(f"{src.name}_IR", src.data if src.type == "MESH" else None)
    clone.parent, clone.matrix_parent_inverse = new_parent, src.matrix_parent_inverse.copy()
    clone.location, clone.rotation_mode = src.location.copy(), src.rotation_mode
    clone.rotation_euler, clone.rotation_quaternion, clone.scale = src.rotation_euler.copy(), src.rotation_quaternion.copy(), src.scale.copy()
    col.objects.link(clone)
    if clone.type == "MESH":
        _set_obj_mat(clone, mats["jet_thermal_nozzle"] if "motor" in src.name.lower() else mats["jet_thermal_ir"])
        clone.visible_shadow = False; out_meshes.append(clone)
    for child in list(src.children):
        _clone_tree_ir(child, clone, col, mats, out_meshes)
    return clone


def _build_f16_drone(col: Any, mats: dict[str, Any], drone_root: Any) -> dict[str, Any]:
    """Import real staged `f16_fighter_jet.glb` (+X nose, -X nozzle, 0 decals/belly quads) + exact FLIR twin."""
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
            bpy.data.objects.remove(ch, do_unlink=True); removed += 1; continue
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
                    try: bm_s.faces.new(vs)
                    except ValueError: pass
                bmesh.ops.delete(bm_b, geom=stab_fs, context="FACES")
                bm_b.normal_update(); bm_b.to_mesh(ch.data)
                s_obj = _link_bm("QF16_Tail_Stabilators", bm_s, col, ch.parent, [mats["jet_airframe"]], shadow=True)
                s_obj.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
                s_obj.location, s_obj.rotation_mode = ch.location.copy(), ch.rotation_mode
                s_obj.rotation_euler, s_obj.rotation_quaternion, s_obj.scale = ch.rotation_euler.copy(), ch.rotation_quaternion.copy(), ch.scale.copy()
                _set_obj_mat(s_obj, mats["jet_airframe"])
                sun_meshes.append(s_obj); tail_objs.append(s_obj)
            else:
                bm_s.free()
            bm_b.free()

        _set_obj_mat(ch, mats["sapphire_dome"] if is_canopy else (noz_mat if is_nozzle else mats["jet_airframe"]))
        if is_canopy: ch.visible_shadow = False
        sun_meshes.append(ch)
        if is_tail: tail_objs.append(ch)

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
    """Camera-facing slender IR corner brackets seated cleanly inside |NDC X| <= 0.78 (wing heat driven in shader)."""
    ret_root = bpy.data.objects.new("IR_Wing_Lock_Reticle", None)
    col.objects.link(ret_root)

    # 4 slender crisp corner L-brackets in local X-Y plane (+Z tracks camera -> NEVER stabs fuselage!)
    bm = bmesh.new()
    bx, by, arm, thk = 1.92, 1.18, 0.42, 0.022
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            m1 = Matrix.Translation((sx * (bx - arm * 0.5), sy * by, 0.0)) @ Matrix.Diagonal((arm, thk, thk, 1.0))
            m2 = Matrix.Translation((sx * bx, sy * (by - arm * 0.5), 0.0)) @ Matrix.Diagonal((thk, arm, thk, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m1)
            bmesh.ops.create_cube(bm, size=1.0, matrix=m2)
    ret_mesh = _link_bm("IR_Wing_Lock_Brackets", bm, col, ret_root, [mats["ir_lock_reticle"]], shadow=False)

    kfs = sorted({*range(756, 1429, 6), 756, 773, 830, 887, 898, 1080, 1300, 1428})
    prev_e: tuple[float, float, float] | None = None
    for fi in kfs:
        ff = float(fi)
        dp = Vector(C.drone_pose(ff)["loc"])
        cp = Vector(CAM.effective_camera_pose_at(ff)["loc"])
        sc = 1.50 if fi <= 773 else (C.lerp(1.50, 0.88, C.smoothstep(773.0, 887.0, ff)) if fi < 887 else (
            C.lerp(0.88, 0.90, C.smoothstep(887.0, 898.0, ff)) if fi <= 898 else 0.90))
        to_cam = (cp - dp).normalized()
        eu = to_cam.to_track_quat("Z", "Y").to_euler("XYZ")
        prev_e = SA.unwrap_euler_xyz((eu.x, eu.y, eu.z), prev_e)
        ret_root.location = dp
        ret_root.rotation_euler = Euler(prev_e, "XYZ")
        ret_root.scale = Vector((sc, sc, sc))
        for prop in ("location", "rotation_euler", "scale"):
            ret_root.keyframe_insert(prop, frame=fi)

    SA.keyframe_visibility(ret_mesh, [(758, 1428)], total_frames=C.TOTAL_FRAMES)
    return ret_root


def _build_curved_smoke_mesh(side: float) -> Any:
    """Curving multi-segment smoke ribbon arching upward/forward from flare core back toward jet wake."""
    bm = bmesh.new()
    segs, rings = 14, 16
    r_verts: list[list[Any]] = []
    for ri in range(rings):
        u = ri / float(rings - 1)  # 0 at hot flare core -> 1 trailing back up toward jet wake
        cx = 2.60 * u
        cy = -side * 0.45 * (u ** 1.3) + 0.14 * math.sin(u * 4.2)
        cz = 1.65 * (u ** 1.25)
        rad = 0.055 + 0.24 * (u ** 0.85)
        r_verts.append([
            bm.verts.new((cx, cy + rad * math.cos(2.0 * math.pi * s / segs), cz + rad * math.sin(2.0 * math.pi * s / segs)))
            for s in range(segs)
        ])
    for ri in range(rings - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r_verts[ri][s], r_verts[ri + 1][s], r_verts[ri + 1][sn], r_verts[ri][sn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_8_decoy_flares(col: Any, mats: dict[str, Any]) -> list[dict[str, Any]]:
    """8 staggered ballistic MTV decoy flares (2 salvos) + curving smoke trails + camera-facing deep-crimson X boxes."""
    pop_frames = (C.EV["flare_pop_1"], C.EV["flare_pop_2"] + 4, C.EV["flare_pop_3"] + 8, C.EV["flare_pop_4"] + 12,
                  1158, 1192, 1224, 1252)
    flares: list[dict[str, Any]] = []
    for fid, f0 in enumerate(pop_frames):
        f1 = min(1428, f0 + 300)
        side = -1.0 if fid % 2 == 0 else 1.0

        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.135)
        core = _link_bm(f"Decoy_Flare_Core_{fid:02d}", bm_c, col, None, [mats["decoy_flare"]], shadow=False)

        smoke = _link_bm(f"Decoy_Flare_Smoke_{fid:02d}", _build_curved_smoke_mesh(side), col, core, [mats["flare_smoke"]], shadow=False)

        # Camera-facing crisp deep-crimson square + diagonal X cross-out (local X-Y plane, +Z tracks camera)
        bm_r = bmesh.new()
        s, t = 0.34, 0.022
        for a, b, dx, dy in ((0, s, s * 2, t), (0, -s, s * 2, t), (s, 0, t, s * 2), (-s, 0, t, s * 2)):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Translation((a, b, 0.0)) @ Matrix.Diagonal((dx, dy, t, 1.0)))
        for ang in (45.0, -45.0):
            bmesh.ops.create_cube(bm_r, size=1.0, matrix=Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Diagonal((s * 2.55, t, t, 1.0)))
        rej = _link_bm(f"Decoy_Reject_Box_{fid:02d}", bm_r, col, None, [mats["decoy_reject_reticle"]], shadow=False)

        kfs = sorted(set(list(range(f0, f1 + 1, 6)) + [f0, f0 + 3, 1080, 1300, f1]))
        prev_e: tuple[float, float, float] | None = None
        for fi in kfs:
            if fi < f0 or fi > f1:
                continue
            fl = C.flare_poses(float(fi))[fid]
            loc = Vector(fl["loc"])
            sc = 0.30 + 0.90 * float(fl["intensity"])
            core.location = loc
            core.scale = Vector((sc, sc, sc))
            core.keyframe_insert("location", frame=fi)
            core.keyframe_insert("scale", frame=fi)

            cp = Vector(CAM.effective_camera_pose_at(float(fi))["loc"])
            eu = (cp - loc).normalized().to_track_quat("Z", "Y").to_euler("XYZ")
            prev_e = SA.unwrap_euler_xyz((eu.x, eu.y, eu.z), prev_e)
            rej.location = loc
            rej.rotation_euler = Euler(prev_e, "XYZ")
            rej.keyframe_insert("location", frame=fi)
            rej.keyframe_insert("rotation_euler", frame=fi)

        tag_f = max(f0 + 14, C.EV["fake_dots_tagged"] + (fid % 4) * 10)
        rej_end = min(f1, 1428)
        SA.keyframe_visibility(core, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(smoke, [(f0, f1)], total_frames=C.TOTAL_FRAMES)
        SA.keyframe_visibility(rej, [(tag_f, rej_end)], total_frames=C.TOTAL_FRAMES)
        flares.append({"core": core, "smoke": smoke, "reject_box": rej, "f0": f0})
    return flares


def _build_tail_debris(col: Any, mats: dict[str, Any]) -> list[Any]:
    """20 flat-shaded structural debris pieces anchored dead-center at tail impact: tailfin, stabilator, nozzle petals & panels."""
    f0 = int(C.EV["tail_blast"])
    blast_origin = Vector(C.drone_tail_impact_world(float(f0)))
    fin_pts = ((-0.36, -0.23, 0.017), (-0.10, -0.20, 0.016), (0.14, -0.24, 0.017), (0.36, -0.21, 0.016), (0.04, 0.24, 0.008), (-0.30, 0.24, 0.008))
    stab_pts = ((-0.30, -0.17, 0.013), (-0.06, -0.15, 0.013), (0.15, -0.18, 0.013), (0.30, -0.16, 0.012), (-0.02, 0.17, 0.006), (-0.26, 0.17, 0.006))
    petal_pts = ((-0.14, -0.07, 0.009), (0.14, -0.06, 0.009), (0.10, 0.08, 0.007), (-0.11, 0.07, 0.007))
    debris: list[Any] = []
    for i in range(20):
        bm = bmesh.new()
        if i in (0, 1, 2, 3):
            pts = fin_pts if i == 0 else (stab_pts if i == 1 else petal_pts)
            vt = [bm.verts.new((px, py, t)) for px, py, t in pts]
            vb = [bm.verts.new((px, py, -t)) for px, py, t in pts]
            mat = mats["tail_debris"] if i in (0, 1) else mats["tungsten_vane"]
        else:
            rad = 0.062 + 0.072 * ((i * 0.618) % 1.0)
            thk = 0.007 + 0.005 * (i % 2)
            poly = []
            for k in range(5):
                a = k * (2.0 * math.pi / 5.0) + 0.36 * math.sin(i * 2.3 + k * 1.9)
                r = rad * (0.48 + 0.76 * ((i * 0.37 + k * 0.31) % 1.0))
                poly.append((r * math.cos(a), r * math.sin(a), 0.018 * math.sin(a * 2.0 + i * 1.3)))
            vt = [bm.verts.new((px, py, pz + thk)) for px, py, pz in poly]
            vb = [bm.verts.new((px, py, pz - thk)) for px, py, pz in poly]
            mat = mats["tail_debris"] if (i % 3 != 0) else mats["missile_cut"]
        bm.faces.new(vt); bm.faces.new(list(reversed(vb)))
        for k in range(len(vt)):
            j = (k + 1) % len(vt)
            bm.faces.new((vt[k], vb[k], vb[j], vt[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        obj = _link_bm(f"Drone_Tail_Debris_{i:02d}", bm, col, None, [mat], shadow=False, smooth=False)

        if i == 0:
            vx, vy, vz, r0, w = -1.6, 2.3, 6.6, (0.24, 0.20, -0.31), (2.4, -2.8, 2.0)
        elif i == 1:
            vx, vy, vz, r0, w = -3.9, 1.9, -0.5, (1.98, -1.83, 0.67), (-3.0, 2.6, -2.2)
        elif i in (2, 3):
            s = -1.0 if i == 2 else 1.0
            vx, vy, vz, r0, w = -3.2, s * 3.1, 2.4 + s * 1.2, (0.4 * s, 0.7, -0.5), (6.5 * s, -5.2, 4.8)
        else:
            ang = i * (2.0 * math.pi / 16.0) + 0.38
            spd = 4.4 + 2.5 * (i % 4)
            vx, vy, vz = -2.0 + 2.5 * math.cos(ang), spd * math.sin(ang), 2.1 + 2.8 * math.cos(ang * 1.3)
            r0, w = (0.0, 0.0, 0.0), (5.6 + i * 0.7, -6.8 + i * 0.6, 5.8 - i * 0.5)
        for fi in range(f0, C.TOTAL_FRAMES + 1, 4):
            dt = (fi - f0) / float(C.FPS)
            obj.location = Vector((blast_origin.x + vx * dt, blast_origin.y + vy * dt, blast_origin.z + vz * dt - 4.9 * dt * dt))
            obj.rotation_euler = Euler((r0[0] + w[0] * dt, r0[1] + w[1] * dt, r0[2] + w[2] * dt), "XYZ")
            obj.keyframe_insert("location", frame=fi); obj.keyframe_insert("rotation_euler", frame=fi)
        SA.keyframe_visibility(obj, [(f0, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        debris.append(obj)
    return debris


def build_jet_and_flares(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble true-heading QF-16 target drone, FLIR twin, camera-facing reticle, 8 ballistic flares & debris."""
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
    flares = _build_8_decoy_flares(col, mats)
    debris = _build_tail_debris(col, mats)
    return {"root": drone_root, "jet": jet, "reticle": reticle, "flares": flares, "debris": debris}
