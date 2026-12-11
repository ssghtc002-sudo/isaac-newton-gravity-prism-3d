"""hero_cornershot.py — CornerShot 63° Articulated CNC Hinge, Linkage, Front Carriage & Blendkit Glock (<= 220 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import cornershot_contract as C
import hero_cornershot_chassis as HC
import studio_animation as SA


def _build_hinge_and_linkage(col: Any, mats: dict[str, Any], root: Any, front_pivot: Any) -> dict[str, Any]:
    bm_h = bmesh.new()
    for z0, z1, ri, ro in (
        (C.HINGE_Z_MIN - 0.004, C.HINGE_Z_MAX + 0.004, 0.0, 0.011), (C.HINGE_Z_MAX - 0.012, C.HINGE_Z_MAX, 0.010, C.HINGE_RADIUS),
        (C.HINGE_Z_MIN, C.HINGE_Z_MIN + 0.010, 0.010, C.HINGE_RADIUS), (C.HINGE_Z_MAX, C.HINGE_Z_MAX + 0.007, 0.0, 0.019),
        (C.HINGE_Z_MIN - 0.006, C.HINGE_Z_MIN, 0.0, 0.019),
    ):
        HC.add_cyl(bm_h, "Z", z0, z1, 0.0, 0.0, ri, ro, segs=48, mi=0)
    for k in range(6):
        ang = k * (math.pi / 3.0) + 0.25
        HC.add_cyl(bm_h, "Z", C.HINGE_Z_MAX - 0.001, C.HINGE_Z_MAX + 0.003, 0.024 * math.cos(ang), 0.024 * math.sin(ang), 0.0, 0.0026, segs=12, mi=0)
    hinge_steel = HC.finish_bmesh("CS_Hinge_CNC_Steel", bm_h, HC.mat_or(mats, "hinge_cnc_steel"), col, parent=root)

    bm_d = bmesh.new()
    HC.add_cyl(bm_d, "Z", C.HINGE_Z_MAX - 0.010, C.HINGE_Z_MAX + 0.012, 0.0, -0.020, 0.0, 0.0052, segs=24, mi=0)
    HC.add_cyl(bm_d, "Z", C.HINGE_Z_MAX + 0.009, C.HINGE_Z_MAX + 0.015, 0.0, -0.020, 0.0, 0.0078, segs=24, mi=0)
    detent_pin = HC.finish_bmesh("CS_Hinge_Detent_Latch", bm_d, HC.mat_or(mats, "linkage_chrome"), col, parent=root)

    bm_g = bmesh.new()
    HC.add_cyl(bm_g, "Z", C.HINGE_Z_MIN + 0.009, C.HINGE_Z_MAX - 0.011, 0.0, 0.0, 0.0272, C.HINGE_RADIUS, segs=48, mi=0)
    sapphire = HC.finish_bmesh("CS_Sapphire_Hinge_Cover", bm_g, HC.mat_or(mats, "sapphire_hinge_cover"), col, parent=root, cast_shadow=False)

    cam_rig = HC.make_empty("CS_Hinge_BellCrank_Rig", (0.0, 0.0, -0.026), col, parent=root)
    bm_cam = bmesh.new()
    HC.add_cyl(bm_cam, "Z", -0.008, 0.008, 0.0, 0.0, 0.0112, 0.0225, segs=44, mi=0)
    HC.add_blocks(bm_cam, (((-0.016, -0.008, 0.0), (0.018, 0.009, 0.011), 0), ((0.016, -0.008, 0.0), (0.018, 0.009, 0.011), 0)), bev=0.0012)
    for cx in (-0.018, 0.018):
        HC.add_cyl(bm_cam, "Z", -0.009, 0.009, cx, -0.014, 0.0, 0.0038, segs=20, mi=0)
    bell_crank = HC.finish_bmesh("CS_Hinge_BellCrank", bm_cam, HC.mat_or(mats, "linkage_chrome"), col, parent=cam_rig)

    bm_rp = bmesh.new()
    HC.add_cyl(bm_rp, "X", -0.156, -0.016, -0.014, -0.026, 0.0, 0.0036, segs=24, mi=0)
    HC.add_blocks(bm_rp, (((-0.156, -0.007, -0.026), (0.012, 0.018, 0.009), 0), ((-0.018, -0.014, -0.026), (0.012, 0.010, 0.010), 0)), bev=0.0010)
    rear_rod = HC.finish_bmesh("CS_Rear_Pushrod", bm_rp, HC.mat_or(mats, "linkage_chrome"), col, parent=root)

    bm_fp = bmesh.new()
    HC.add_cyl(bm_fp, "X", 0.016, 0.168, -0.015, -0.026, 0.0, 0.0036, segs=24, mi=0)
    HC.add_blocks(bm_fp, (((0.018, -0.014, -0.026), (0.012, 0.010, 0.010), 0), ((0.168, -0.015, -0.040), (0.008, 0.008, 0.032), 0), ((0.174, -0.008, -0.054), (0.012, 0.018, 0.007), 0)), bev=0.0010)
    front_rod = HC.finish_bmesh("CS_Front_Linkage_Bar", bm_fp, HC.mat_or(mats, "linkage_chrome"), col, parent=front_pivot)
    return {"hinge_steel": hinge_steel, "detent_pin": detent_pin, "sapphire": sapphire,
            "cam_rig": cam_rig, "bell_crank": bell_crank, "rear_rod": rear_rod, "front_rod": front_rod}


def _build_front_carriage_and_optics(col: Any, mats: dict[str, Any], front_pivot: Any) -> dict[str, Any]:
    bm = bmesh.new()
    HC.add_blocks(bm, (
        ((0.034, 0.000, -0.043), (0.038, 0.046, 0.016), 2), ((0.184, 0.000, -0.040), (0.304, 0.038, 0.010), 1),
        ((0.184, 0.021, -0.016), (0.296, 0.008, 0.046), 1), ((0.184, -0.019, -0.034), (0.280, 0.005, 0.012), 2),
        ((0.326, 0.000, -0.043), (0.026, 0.038, 0.036), 1), ((0.286, 0.000, -0.044), (0.106, 0.032, 0.022), 0),
        ((0.302, 0.000, -0.058), (0.074, 0.018, 0.013), 1),
    ), bev=0.0014)
    ox, oy, oz = C.OPTIC_LENS_LOCAL; lx, ly, lz = C.LASER_EMITTER_LOCAL
    HC.add_cyl(bm, "X", ox - 0.020, ox - 0.002, oy, oz, 0.0, 0.0115, segs=36, mi=2)
    HC.add_cyl(bm, "X", lx - 0.016, lx - 0.002, ly, lz, 0.0, 0.0058, segs=28, mi=2)
    for cx in (0.068, 0.145, 0.228, 0.305):
        HC.add_cyl(bm, "Z", -0.039, -0.029, cx, -0.020, 0.0, 0.0028, segs=12, mi=2)
    HC.add_cable_tube(bm, ((0.236, -0.016, -0.044), (0.160, -0.022, -0.044), (0.080, -0.024, -0.042), (0.022, -0.024, -0.036)), 0.0028, segs=16, mi=0)
    cradle = HC.finish_bmesh("CS_Front_Cradle", bm, (HC.mat_or(mats, "chassis_polymer"), HC.mat_or(mats, "chassis_anodized"), HC.mat_or(mats, "hinge_cnc_steel")), col, parent=front_pivot)

    bm_o = bmesh.new()
    dome = tuple((ox - 0.003 + 0.0042 * math.sin(0.5 * math.pi * i / 7.0), 0.0094 * math.cos(0.5 * math.pi * i / 7.0)) for i in range(8))
    HC.add_revolve(bm_o, ((ox - 0.003, 0.0), *dome), "X", oy, oz, segs=36, mi=0)
    HC.add_cyl(bm_o, "X", lx - 0.003, lx + 0.001, ly, lz, 0.0, 0.0036, segs=24, mi=0)
    optic_lens = HC.finish_bmesh("CS_Optic_Lens", bm_o, HC.mat_or(mats, "optic_lens"), col, parent=front_pivot, cast_shadow=False)
    return {"front_cradle": cradle, "optic_lens": optic_lens}


def _extract_submesh(src_uv: Any, face_list: list[Any], name: str, mat: Any, col: Any, parent: Any, offset: Vector = Vector((0, 0, 0))) -> Any:
    bm = bmesh.new(); uv_dst = bm.loops.layers.uv.new("UVMap") if src_uv is not None else None; vmap: dict[int, Any] = {}
    for f in face_list:
        nvs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = bm.verts.new(v.co - offset)
            nvs.append(vmap[v.index])
        try:
            nf = bm.faces.new(nvs); nf.smooth = f.smooth
            if uv_dst is not None:
                for lp_s, lp_d in zip(f.loops, nf.loops):
                    lp_d[uv_dst].uv = lp_s[src_uv].uv
        except ValueError:
            pass
    return HC.finish_bmesh(name, bm, mat, col, parent=parent)


def _load_and_split_glock(col: Any, mats: dict[str, Any], front_pivot: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["pistol_blendkit_id"], root_name="Glock_BK_Tmp", collection=col, ground_z0=False)
    src_obj = max((o for o in bk_root.children_recursive if o.type == "MESH"), key=lambda o: len(o.data.vertices))
    m_shift = Matrix.Translation((C.GLOCK_MOUNT_X, 0.0, 0.0)) @ Matrix(C.GLOCK_CANON_ROWS)
    bm = bmesh.new(); bm.from_mesh(src_obj.data); bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = m_shift @ v.co
    src_uv = bm.loops.layers.uv.active
    groups: dict[str, list[Any]] = {"barrel": [], "trigger": [], "slide": [], "frame_poly": [], "frame_steel": []}
    visited: set[int] = set()
    for v in bm.verts:
        if v.index in visited:
            continue
        stack, comp = [v], []; visited.add(v.index)
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index); stack.append(ov)
        xs, ys, zs = [c.co.x for c in comp], [c.co.y for c in comp], [c.co.z for c in comp]
        x0, x1, y_mid, z0, z1 = min(xs), max(xs), 0.5 * (min(ys) + max(ys)), min(zs), max(zs)
        tag = ("barrel" if (x1 > 0.324 and z0 > -0.016 and z1 < 0.016)
               else "trigger" if (x0 >= 0.150 and x1 <= 0.195 and z0 < -0.065 and z1 > -0.042 and abs(y_mid) < 0.006)
               else "slide" if ((len(comp) > 3000 and z0 > -0.040) or (z0 >= -0.020 and z1 >= 0.002 and x1 < 0.326) or (x1 < 0.070 and z0 > -0.022))
               else ("frame_poly" if z0 < -0.100 else "frame_steel"))
        seen_f: set[int] = set()
        for cv in comp:
            for f in cv.link_faces:
                if f.index not in seen_f:
                    seen_f.add(f.index); groups[tag].append(f)

    slide_rig = HC.make_empty("Front_Glock_Slide_Rig", (0.0, 0.0, 0.0), col, parent=front_pivot)
    trig_rig = HC.make_empty("Front_Glock_Trigger_Rig", C.GLOCK_TRIGGER_LOCAL, col, parent=front_pivot)
    parts = {
        "frame_poly": _extract_submesh(src_uv, groups["frame_poly"], "Glock_Frame_Polymer", HC.mat_or(mats, "chassis_polymer"), col, front_pivot),
        "frame_steel": _extract_submesh(src_uv, groups["frame_steel"], "Glock_Frame_Steel", HC.mat_or(mats, "glock_slide_steel"), col, front_pivot),
        "barrel": _extract_submesh(src_uv, groups["barrel"], "Glock_Barrel", HC.mat_or(mats, "hinge_cnc_steel"), col, front_pivot),
        "slide": _extract_submesh(src_uv, groups["slide"], "Glock_Slide", HC.mat_or(mats, "glock_slide_steel"), col, slide_rig),
        "trigger": _extract_submesh(src_uv, groups["trigger"], "Glock_Trigger", HC.mat_or(mats, "glock_slide_steel"), col, trig_rig, Vector(C.GLOCK_TRIGGER_LOCAL)),
    }
    bm.free()
    for tmp in [*list(bk_root.children_recursive), bk_root]:
        mdata = tmp.data if tmp.type == "MESH" else None
        bpy.data.objects.remove(tmp, do_unlink=True)
        if mdata is not None and mdata.users == 0:
            bpy.data.meshes.remove(mdata)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts.values() for c in o.bound_box]
    bbox = (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts))
    return {"parts": parts, "slide_rig": slide_rig, "trigger_rig": trig_rig, "bbox": bbox}


def _animate_cornershot(root: Any, front_pivot: Any, rear: dict[str, Any], hinge: dict[str, Any], glock: dict[str, Any]) -> None:
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, base_step=6, dense_windows=((24, 52), (195, 220), (500, 700), (752, 882)))
    for f in kfs:
        ff = float(f); h_rad, lk = math.radians(C.hinge_angle_deg(ff)), C.linkage_stroke(ff)
        root.location = (C.chassis_recoil_x(ff), 0.0, 0.0); root.keyframe_insert("location", frame=f)
        front_pivot.rotation_euler = (0.0, 0.0, h_rad); front_pivot.keyframe_insert("rotation_euler", frame=f)
        hinge["detent_pin"].location = (0.0, 0.0, C.hinge_latch_retract_m(ff)); hinge["detent_pin"].keyframe_insert("location", frame=f)
        rear["rear_trig_rig"].rotation_euler = (0.0, math.radians(24.0) * C.rear_trigger_t(ff), 0.0); rear["rear_trig_rig"].keyframe_insert("rotation_euler", frame=f)
        hinge["rear_rod"].location = (C.LINKAGE_STROKE_M * lk, 0.0, 0.0); hinge["rear_rod"].keyframe_insert("location", frame=f)
        hinge["cam_rig"].rotation_euler = (0.0, 0.0, 0.5 * h_rad + math.radians(34.0) * lk); hinge["cam_rig"].keyframe_insert("rotation_euler", frame=f)
        hinge["front_rod"].location = (-C.LINKAGE_STROKE_M * lk, 0.0, 0.0); hinge["front_rod"].keyframe_insert("location", frame=f)
        glock["trigger_rig"].rotation_euler = (0.0, math.radians(26.0) * C.front_trigger_t(ff), 0.0); glock["trigger_rig"].keyframe_insert("rotation_euler", frame=f)
        glock["slide_rig"].location = (C.slide_recoil_m(ff), 0.0, 0.0); glock["slide_rig"].keyframe_insert("location", frame=f)
    for obj, paths in ((root, ("location",)), (front_pivot, ("rotation_euler",)), (hinge["detent_pin"], ("location",)),
                       (rear["rear_trig_rig"], ("rotation_euler",)), (hinge["rear_rod"], ("location",)), (hinge["cam_rig"], ("rotation_euler",)),
                       (hinge["front_rod"], ("location",)), (glock["trigger_rig"], ("rotation_euler",)), (glock["slide_rig"], ("location",))):
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=paths)


def build_hero_cornershot(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble CornerShot CNC chassis, sculpted grip/stock, live LCD, 63° hinge & pivoting Blendkit Glock."""
    root = HC.make_empty("Hero_CornerShot_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    front_pivot = HC.make_empty("Front_Pivot_Empty", C.HINGE_POS, col, parent=root)
    rear = HC.build_rear_chassis_and_lcd(col, mats, root)
    hinge = _build_hinge_and_linkage(col, mats, root, front_pivot)
    front = _build_front_carriage_and_optics(col, mats, front_pivot)
    glock = _load_and_split_glock(col, mats, front_pivot)
    _animate_cornershot(root, front_pivot, rear, hinge, glock)
    return {"root": root, "front_pivot": front_pivot, "glock_parts": glock["parts"],
            "glock_slide_rig": glock["slide_rig"], "glock_trigger_rig": glock["trigger_rig"], "glock_bbox": glock["bbox"],
            **rear, **hinge, **front}
