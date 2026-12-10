"""hero_glockswitch.py — Real Blendkit Glock Cutaway, Safe-Action Internals & Selector (<= 330 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import glockswitch_contract as C
import studio_animation as SA

_TRIGGER_PIVOT = (0.0468, 0.0, -0.0272)
_DENSE_WINS = ((32, 145), (240, 412), (496, 656), (756, 904))


def _mat(mats: dict[str, Any], key: str, fallback: str = "glock_slide_steel") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size, emp.location, emp.parent, emp.rotation_mode = "PLAIN_AXES", 0.015, loc, parent, "XYZ"
    col.objects.link(emp)
    return emp


def _finish_bmesh(name: str, bm: Any, mats_in: Any, col: Any, parent: Any = None, cast_shadow: bool = True) -> Any:
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats_in if isinstance(mats_in, (list, tuple)) else (mats_in,)):
        if m is not None:
            mesh.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free(); mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent, obj.rotation_mode, obj.visible_shadow = parent, "XYZ", bool(cast_shadow)
    col.objects.link(obj)
    return obj


def _revolve_x(bm: Any, prof: tuple[tuple[float, float, int], ...], segs: int = 32, xform: Matrix | None = None) -> None:
    pt = (lambda p: xform @ Vector(p)) if xform is not None else (lambda p: p)
    step = 2.0 * math.pi / segs
    rings = [
        [bm.verts.new(pt((x, 0.0, 0.0)))] if r <= 1e-6 else [
            bm.verts.new(pt((x, r * math.cos(k * step), r * math.sin(k * step)))) for k in range(segs)
        ] for x, r, _ in prof
    ]
    for i in range(len(rings) - 1):
        r0, r1, mi, sm = rings[i], rings[i + 1], prof[i][2], abs(prof[i + 1][0] - prof[i][0]) >= 1e-5
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new(
                (r0[0], r1[kn], r1[k]) if len(r0) == 1
                else ((r0[k], r0[kn], r1[0]) if len(r1) == 1 else (r0[k], r0[kn], r1[kn], r1[k]))
            )
            f.material_index, f.smooth = mi, sm


def _add_beveled_blocks(bm: Any, specs: tuple[tuple[tuple[float, float, float], tuple[float, float, float], int], ...], bev: float) -> None:
    bverts: set[Any] = set()
    for loc, dims, mi in specs:
        res = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(loc) @ Matrix.Diagonal((*dims, 1.0)))
        for v in res["verts"]:
            bverts.add(v)
            for f in v.link_faces:
                f.material_index = mi
    edges = [e for e in bm.edges if e.verts[0] in bverts and e.verts[1] in bverts]
    bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=2, affect="EDGES", clamp_overlap=True)


def _add_coil_spring_x(bm: Any, length: float, coils: int, cr: float, wr: float, pts_per: int = 12, segs: int = 10) -> None:
    n_steps, rings = coils * pts_per, []
    for i in range(n_steps + 1):
        u, th = i / float(n_steps), 2.0 * math.pi * coils * (i / float(n_steps))
        rad = Vector((0.0, math.cos(th), math.sin(th)))
        tang = Vector((length, -2.0 * math.pi * coils * cr * math.sin(th), 2.0 * math.pi * coils * cr * math.cos(th))).normalized()
        bn, c = tang.cross(rad).normalized(), Vector((length * u, cr * math.cos(th), cr * math.sin(th)))
        rings.append([bm.verts.new(c + (rad * math.cos(2.0 * math.pi * k / segs) + bn * math.sin(2.0 * math.pi * k / segs)) * wr) for k in range(segs)])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k])).smooth = True
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])


def _extract_island_mesh(
    name: str, src_faces: list[Any], xf: Matrix, mats_in: Any, col: Any, parent: Any,
    cutaway_fn: Any = None, offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> Any:
    bm, vmap, off = bmesh.new(), {}, Vector(offset)
    for f in src_faces:
        verts = [vmap.setdefault(v.index, bm.verts.new((xf @ v.co) - off)) for v in f.verts]
        try:
            nf = bm.faces.new(verts)
            nf.smooth = f.smooth
            nf.material_index = 1 if (cutaway_fn is not None and cutaway_fn(xf @ f.calc_center_median())) else 0
        except ValueError:
            pass
    return _finish_bmesh(name, bm, mats_in, col, parent=parent)


def _load_and_split_glock(col: Any, mats: dict[str, Any], hero_root: Any, slide_rig: Any, trigger_rig: Any) -> dict[str, Any]:
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["glock_blendkit_id"], root_name="Glock_BK_Root", collection=col, ground_z0=False)
    bk_root.parent, bk_root.rotation_mode = hero_root, "XYZ"
    bk_root.rotation_euler = Euler(tuple(math.radians(a) for a in C.GLOCK_ALIGN_EULER_DEG), "XYZ")
    bk_root.scale = (C.GLOCK_SCALE, C.GLOCK_SCALE, C.GLOCK_SCALE)
    bpy.context.view_layer.update()

    src_obj = next(o for o in bk_root.children_recursive if o.type == "MESH")
    bm_src = bmesh.new(); bm_src.from_mesh(src_obj.data); bm_src.faces.ensure_lookup_table()
    vis, islands = set(), []
    for f in bm_src.faces:
        if f.index in vis:
            continue
        st, isl = [f], []
        vis.add(f.index)
        while st:
            cf = st.pop(); isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis:
                        vis.add(nf.index); st.append(nf)
        islands.append(isl)
    islands.sort(key=len, reverse=True)

    mw0 = src_obj.matrix_world.copy()
    barrel_isl = max(islands[:6], key=lambda isl: max((mw0 @ v.co).x for f in isl for v in f.verts))
    bpts = [mw0 @ v.co for f in barrel_isl for v in f.verts]
    shift = Vector((
        C.MUZZLE_X - max(p.x for p in bpts),
        C.BORE_Y - 0.5 * (min(p.y for p in bpts) + max(p.y for p in bpts)),
        C.BORE_Z - 0.5 * (min(p.z for p in bpts) + max(p.z for p in bpts)),
    ))
    xf = Matrix.Translation(shift) @ mw0

    buckets: dict[str, list[Any]] = {k: [] for k in ("slide", "slide_hw", "backplate", "barrel", "frame", "frame_poly", "frame_steel", "trigger")}
    all_pts: list[Vector] = []
    for isl in islands:
        pts = [xf @ v.co for f in isl for v in f.verts]
        all_pts.extend(pts)
        x0, x1, y0, y1, z0, z1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)
        nf = len(isl)
        if isl is barrel_isl:
            key = "barrel"
        elif nf > 4500 and z0 < -0.09:
            key = "frame"
        elif nf > 3000 and z1 > 0.005:
            key = "slide"
        elif x0 > 0.024 and x1 < 0.062 and z0 < -0.044 and z1 < -0.020 and abs(0.5 * (y0 + y1)) < 0.005:
            key = "trigger"
        elif x1 < -0.032 and z0 > -0.018 and z1 < 0.010:
            key = "backplate"
        elif z1 > 0.011 or (x0 > 0.012 and x1 < 0.044 and z0 > -0.004 and y1 < -0.003):
            key = "slide_hw"
        elif z0 < -0.115 or (x0 > 0.005 and x1 < 0.030 and z0 < -0.040):
            key = "frame_poly"
        else:
            key = "frame_steel"
        buckets[key].extend(isl)

    m_steel, m_poly, m_sapph = _mat(mats, "glock_slide_steel"), _mat(mats, "glock_polymer_frame"), _mat(mats, "sapphire_cutaway_slide")
    parts = {
        "slide": _extract_island_mesh("Glock_Slide", buckets["slide"], xf, (m_steel, m_sapph), col, slide_rig, cutaway_fn=lambda c: (-0.0385 <= c.x <= 0.0425 and c.y < -0.0012)),
        "slide_hardware": _extract_island_mesh("Glock_Slide_Hardware", buckets["slide_hw"], xf, m_steel, col, slide_rig),
        "backplate": _extract_island_mesh("Glock_Backplate", buckets["backplate"], xf, m_steel, col, slide_rig),
        "barrel": _extract_island_mesh("Glock_Barrel", buckets["barrel"], xf, m_steel, col, hero_root),
        "frame": _extract_island_mesh("Glock_Frame", buckets["frame"], xf, (m_poly, m_sapph), col, hero_root, cutaway_fn=lambda c: (-0.0415 <= c.x <= 0.0445 and c.y < -0.0020 and c.z >= -0.0320)),
        "frame_polymer": _extract_island_mesh("Glock_Mag_And_Controls", buckets["frame_poly"], xf, m_poly, col, hero_root),
        "frame_steel": _extract_island_mesh("Glock_Frame_Pins", buckets["frame_steel"], xf, m_steel, col, hero_root),
        "trigger": _extract_island_mesh("Glock_Trigger", buckets["trigger"], xf, m_poly, col, trigger_rig, offset=_TRIGGER_PIVOT),
    }
    bm_src.free()
    for ch in list(bk_root.children_recursive):
        bpy.data.objects.remove(ch, do_unlink=True)
    bbox = (min(p.x for p in all_pts), max(p.x for p in all_pts), min(p.y for p in all_pts), max(p.y for p in all_pts), min(p.z for p in all_pts), max(p.z for p in all_pts))
    return {"bk_root": bk_root, "parts": parts, "bbox": bbox}


def _build_safe_action_internals(col: Any, mats: dict[str, Any], hero_root: Any, slide_rig: Any, striker_rig: Any, tbar_rig: Any) -> dict[str, Any]:
    """Conceptual educational golden/chrome striker, spring, cruciform trigger bar & disconnector."""
    m_gold, m_chrome, m_steel = _mat(mats, "internal_sear_gold"), _mat(mats, "connector_chrome"), _mat(mats, "glock_slide_steel")
    bm_st = bmesh.new()
    _revolve_x(bm_st, (
        (-0.017, 0.0, 0), (-0.017, 0.0028, 0), (-0.003, 0.0028, 0), (0.002, 0.0036, 0),
        (0.012, 0.0036, 0), (0.013, 0.0017, 1), (0.030, 0.0015, 1), (0.032, 0.0008, 1), (0.032, 0.0, 1),
    ), segs=32)
    _add_beveled_blocks(bm_st, (((-0.0020, -0.0008, -0.0072), (0.0078, 0.0044, 0.0122), 0), ((-0.0010, -0.0022, -0.0126), (0.0064, 0.0046, 0.0038), 0)), bev=0.00045)
    striker_obj = _finish_bmesh("Glock_Striker_Assembly", bm_st, (m_gold, m_chrome), col, parent=striker_rig)

    spring_l0, bm_sp = 0.025, bmesh.new()
    _add_coil_spring_x(bm_sp, spring_l0, coils=11, cr=0.0042, wr=0.00072)
    striker_spring = _finish_bmesh("Glock_Striker_Spring", bm_sp, m_chrome, col, parent=slide_rig)
    striker_spring.location = (-0.0345, 0.0, C.STRIKER_Z)

    bm_tb = bmesh.new()
    _add_beveled_blocks(bm_tb, (
        (( 0.0145, -0.0054, -0.0030), (0.0560, 0.0022, 0.0038), 0),
        (( 0.0410, -0.0028, -0.0062), (0.0075, 0.0062, 0.0085), 0),
        ((-0.0165, -0.0012,  0.0000), (0.0155, 0.0108, 0.0034), 0),
        ((-0.0125, -0.0006,  0.0026), (0.0062, 0.0066, 0.0028), 0),
        ((-0.0265, -0.0036,  0.0006), (0.0085, 0.0042, 0.0032), 0),
    ), bev=0.00035)
    tbar_obj = _finish_bmesh("Glock_Trigger_Bar", bm_tb, m_gold, col, parent=tbar_rig)

    bm_dc = bmesh.new()
    _add_beveled_blocks(bm_dc, (
        (( 0.0000, 0.0000, -0.0035), (0.0046, 0.0024, 0.0155), 0),
        (( 0.0038, 0.0004,  0.0048), (0.0095, 0.0026, 0.0034), 0),
        ((-0.0022, 0.0012, -0.0105), (0.0072, 0.0038, 0.0032), 0),
    ), bev=0.00032)
    bmesh.ops.rotate(bm_dc, verts=bm_dc.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.radians(-16.0), 3, "Y"))
    disconnector = _finish_bmesh("Glock_Disconnector_Lever", bm_dc, m_chrome, col, parent=hero_root)
    disconnector.location = C.CONNECTOR_POS

    bm_rc = bmesh.new()
    _revolve_x(bm_rc, ((0.064, 0.0, 0), (0.064, 0.0030, 0), (0.146, 0.0030, 0), (0.146, 0.0, 0)), segs=24, xform=Matrix.Translation((0.0, 0.0, -0.0168)))
    recoil_rod = _finish_bmesh("Glock_Recoil_Guide", bm_rc, m_steel, col, parent=hero_root)
    return {"striker": striker_obj, "striker_spring": striker_spring, "striker_spring_l0": spring_l0, "trigger_bar": tbar_obj, "disconnector": disconnector, "recoil_rod": recoil_rod}


def _build_selector_and_brand(col: Any, mats: dict[str, Any], slide_rig: Any) -> dict[str, Any]:
    """Anodized crimson rear selector block, sliding cross-bolt button, pivoted trip arm & slide stencil."""
    m_red, m_chrome, m_gold = _mat(mats, "switch_crimson_anodized"), _mat(mats, "connector_chrome"), _mat(mats, "internal_sear_gold")
    sel_rig = _make_empty("Glock_Selector_Rig", C.SELECTOR_MOUNT_POS, col, parent=slide_rig)
    btn_rig = _make_empty("Glock_Selector_Button_Rig", (-0.0010, 0.0, -0.0010), col, parent=sel_rig)
    arm_rig = _make_empty("Glock_Auto_Sear_Rig", tuple(C.SEAR_ARM_PIVOT[i] - C.SELECTOR_MOUNT_POS[i] for i in range(3)), col, parent=sel_rig)

    bm_sw = bmesh.new()
    _add_beveled_blocks(bm_sw, (
        (( 0.0000,  0.0000,  0.0000), (0.0102, 0.0188, 0.0205), 0),
        (( 0.0044,  0.0000,  0.0002), (0.0028, 0.0146, 0.0176), 1),
        ((-0.0048,  0.0000,  0.0048), (0.0018, 0.0174, 0.0024), 0),
        ((-0.0048,  0.0000, -0.0056), (0.0018, 0.0174, 0.0024), 0),
        (( 0.0010, -0.0094,  0.0045), (0.0028, 0.0014, 0.0028), 1),
        (( 0.0010, -0.0094, -0.0045), (0.0028, 0.0014, 0.0028), 1),
    ), bev=0.00065)
    sw_obj = _finish_bmesh("Glock_Selector_Housing", bm_sw, (m_red, m_chrome), col, parent=sel_rig)

    bm_bt = bmesh.new()
    _revolve_x(bm_bt, (
        (-0.0112, 0.0, 0), (-0.0112, 0.0036, 0), (-0.0092, 0.0036, 0), (-0.0088, 0.0030, 1),
        ( 0.0088, 0.0030, 1), ( 0.0092, 0.0036, 0), ( 0.0112, 0.0036, 0), ( 0.0112, 0.0, 0),
    ), segs=28, xform=Matrix.Rotation(math.pi * 0.5, 4, "Z"))
    btn_obj = _finish_bmesh("Glock_Selector_Button", bm_bt, (m_red, m_chrome), col, parent=btn_rig)

    bm_ar = bmesh.new()
    _add_beveled_blocks(bm_ar, (((0.0085, 0.0, 0.0), (0.0190, 0.0030, 0.0034), 0), ((0.0172, 0.0, -0.0024), (0.0044, 0.0034, 0.0048), 0)), bev=0.00038)
    _revolve_x(bm_ar, ((-0.0036, 0.0, 1), (-0.0036, 0.0022, 1), (0.0036, 0.0022, 1), (0.0036, 0.0, 1)), segs=24, xform=Matrix.Rotation(math.pi * 0.5, 4, "Z"))
    arm_obj = _finish_bmesh("Glock_Auto_Sear_Arm", bm_ar, (m_gold, m_chrome), col, parent=arm_rig)

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True)
                 for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Glock_Brand_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0044, 0.0005, 0.00006, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.06
    if font is not None:
        curve.font = font
    brand_obj = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand_obj.location, brand_obj.rotation_euler, brand_obj.parent = C.BRAND_POS, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), slide_rig
    if _mat(mats, "brand_white") is not None:
        brand_obj.data.materials.append(_mat(mats, "brand_white"))
    col.objects.link(brand_obj)
    return {
        "selector_rig": sel_rig, "selector_housing": sw_obj, "selector_button_rig": btn_rig,
        "selector_button": btn_obj, "sear_arm_rig": arm_rig, "sear_arm": arm_obj, "engraving": brand_obj,
    }


def _animate_glock_mechanisms(
    slide_rig: Any, trigger_rig: Any, striker_rig: Any, tbar_rig: Any,
    internals: dict[str, Any], sel: dict[str, Any], backplate: Any,
) -> None:
    tf = C.TOTAL_FRAMES
    sp_obj, sp_l0 = internals["striker_spring"], float(internals["striker_spring_l0"])
    sel_rig, btn_rig, arm_rig = sel["selector_rig"], sel["selector_button_rig"], sel["sear_arm_rig"]
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=_DENSE_WINS):
        ff = float(f)
        sdx, tp, sx = C.slide_x(ff), C.trigger_pull_deg(ff), C.striker_x(ff)
        slide_rig.location = (sdx, 0.0, 0.0); slide_rig.keyframe_insert("location", frame=f)
        trigger_rig.rotation_euler = (0.0, math.radians(tp), 0.0); trigger_rig.keyframe_insert("rotation_euler", frame=f)
        striker_rig.location = (sx, 0.0, C.STRIKER_Z); striker_rig.keyframe_insert("location", frame=f)
        sp_obj.scale = (SA.clamp(max(0.008, (sx - 0.003) - (sdx - 0.0345)) / sp_l0, 0.32, 1.45), 1.0, 1.0); sp_obj.keyframe_insert("scale", frame=f)
        tbar_rig.location = (-0.0028 * (tp / 16.0), 0.0, C.trigger_bar_z(ff)); tbar_rig.keyframe_insert("location", frame=f)
        sel_rig.location = (C.SELECTOR_MOUNT_POS[0], C.SELECTOR_MOUNT_POS[1], C.SELECTOR_MOUNT_POS[2] + C.selector_install_z(ff)); sel_rig.keyframe_insert("location", frame=f)
        btn_rig.location = (-0.0010, C.selector_pos_y(ff), -0.0010); btn_rig.keyframe_insert("location", frame=f)
        arm_rig.rotation_euler = (0.0, -math.radians(C.sear_arm_angle_deg(ff)), 0.0); arm_rig.keyframe_insert("rotation_euler", frame=f)

    for blk, path in ((slide_rig, "location"), (trigger_rig, "rotation_euler"), (striker_rig, "location"), (sp_obj, "scale"), (tbar_rig, "location"), (sel_rig, "location"), (btn_rig, "location"), (arm_rig, "rotation_euler")):
        SA.set_fcurve_interp(blk, interp="LINEAR", data_paths=(path,))
    for obj in (sel["selector_housing"], sel["selector_button"], sel["sear_arm"]):
        SA.keyframe_visibility(obj, [(241, tf)], total_frames=tf)
    SA.keyframe_visibility(backplate, [(1, 312)], total_frames=tf)


def build_hero_glockswitch(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble aligned Blendkit Glock cutaway + golden internals + crimson rear selector & auto-sear."""
    hero_root = _make_empty("Hero_Glock_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    slide_rig = _make_empty("Glock_Slide_Rig", (0.0, 0.0, 0.0), col, parent=hero_root)
    trigger_rig = _make_empty("Glock_Trigger_Rig", _TRIGGER_PIVOT, col, parent=hero_root)
    striker_rig = _make_empty("Glock_Striker_Rig", (C.STRIKER_REST_X, 0.0, C.STRIKER_Z), col, parent=hero_root)
    tbar_rig = _make_empty("Glock_TriggerBar_Rig", (0.0, 0.0, C.TRIGGER_BAR_REST_Z), col, parent=hero_root)

    bk = _load_and_split_glock(col, mats, hero_root, slide_rig, trigger_rig)
    internals = _build_safe_action_internals(col, mats, hero_root, slide_rig, striker_rig, tbar_rig)
    sel = _build_selector_and_brand(col, mats, slide_rig)
    _animate_glock_mechanisms(slide_rig, trigger_rig, striker_rig, tbar_rig, internals, sel, bk["parts"]["backplate"])
    return {
        "root": hero_root, "bk_root": bk["bk_root"], "parts": bk["parts"], "bbox": bk["bbox"],
        "slide_rig": slide_rig, "trigger_rig": trigger_rig, "striker_rig": striker_rig,
        "trigger_bar_rig": tbar_rig, **internals, **sel,
    }
