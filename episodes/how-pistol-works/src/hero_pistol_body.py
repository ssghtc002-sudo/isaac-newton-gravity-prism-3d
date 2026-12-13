"""hero_pistol_body.py — Solid CNC Boolean Cutaway Pistol, True 3D Rifling, Recoil Spring & Laser Brand (<= 340 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import pistol_contract as C
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
_DENSE_WINS = ((6, 140), (694, 790), (832, 892), (1300, 1392), (1392, 1440))


def _mat(mats: dict[str, Any], key: str, fallback: str = "gunmetal_slide") -> Any:
    return mats.get(key) or mats.get(fallback)


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type, emp.empty_display_size = "PLAIN_AXES", 0.015
    emp.location, emp.parent, emp.rotation_mode = loc, parent, "XYZ"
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


def _add_coil_spring_x(bm: Any, length: float, coils: int, cr: float, wr: float, pts_per: int = 10, segs: int = 8) -> None:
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
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0), clean_seam: bool = False,
) -> Any:
    bm, vmap, off = bmesh.new(), {}, Vector(offset)
    for f in src_faces:
        verts = [vmap[v.index] if v.index in vmap else vmap.setdefault(v.index, bm.verts.new((xf @ v.co) - off)) for v in f.verts]
        try:
            nf = bm.faces.new(verts)
            nf.smooth, nf.material_index = f.smooth, 0
        except ValueError:
            pass
    if clean_seam:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=6e-5)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(38.0):
            e.smooth = False
    return _finish_bmesh(name, bm, mats_in, col, parent=parent)


def _apply_single_boolean(
    target: Any, bm_cut: Any, cut_mat: Any, col: Any, parent: Any = None,
    solver: str = "EXACT", hole_tolerant: bool = False,
) -> None:
    """Apply ONE manifold convex Boolean DIFFERENCE cutter aligned in `target`'s parent space."""
    cutter = _finish_bmesh(f"_Cut_{target.name}", bm_cut, cut_mat, col, parent=parent, cast_shadow=False)
    cutter.hide_render = cutter.hide_viewport = True
    mod = target.modifiers.new("CNC_Cut", "BOOLEAN")
    mod.operation, mod.object = "DIFFERENCE", cutter
    if hasattr(mod, "solver"): mod.solver = solver
    if hole_tolerant and hasattr(mod, "use_hole_tolerant"): mod.use_hole_tolerant = True
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(target.evaluated_get(deps), depsgraph=deps)
    target.modifiers.remove(mod); old = target.data
    if len(baked.polygons) > 20:
        target.data = baked; bpy.data.meshes.remove(old)
    else:
        bpy.data.meshes.remove(baked)
    bpy.data.objects.remove(cutter, do_unlink=True)


def _bake_solidify(target: Any, thickness: float = 0.0020) -> None:
    sol = target.modifiers.new("PreSolid", "SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = thickness, -1.0, True
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(target.evaluated_get(deps), depsgraph=deps)
    target.modifiers.remove(sol); old = target.data
    target.data = baked; bpy.data.meshes.remove(old)


def _make_box_bm(xform: Matrix, dims: tuple[float, float, float], bev: float = 0.0004) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=xform @ Matrix.Diagonal((*dims, 1.0)))
    if bev > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect="EDGES", clamp_overlap=True)
    return bm


def _make_cyl_x_bm(x0: float, x1: float, z_c: float, rad: float) -> Any:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=36, radius1=rad, radius2=rad, depth=(x1 - x0),
                          matrix=Matrix.Translation((0.5 * (x0 + x1), 0.0, z_c)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    return bm


def _add_cnc_finish(obj: Any, bevel_w: float = 0.00020) -> None:
    if bevel_w > 0.0:
        bev = obj.modifiers.new("CNC_Bevel", "BEVEL")
        bev.width, bev.segments, bev.limit_method, bev.angle_limit = bevel_w, 2, "ANGLE", math.radians(36.0)
    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 50, True


def _import_pistol_glb(col: Any) -> tuple[Any, list[Any]]:
    glb = _ASSETS_DIR / "pistol_glock_9mm.glb"
    if glb.is_file():
        pre = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        new_objs = [o for o in bpy.data.objects if o not in pre]
        return max((o for o in new_objs if o.type == "MESH"), key=lambda o: len(o.data.polygons)), new_objs
    bk_root = cc0.load_blendkit_model(C.ASSET_IDS["pistol_blendkit_id"], root_name="Pistol_BK_Temp", collection=col, ground_z0=False)
    bpy.context.view_layer.update()
    objs = [bk_root] + list(bk_root.children_recursive)
    return max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.polygons)), objs


def _load_and_split_pistol(col: Any, mats: dict[str, Any], hero_root: Any, slide_rig: Any, barrel_rig: Any, trigger_rig: Any) -> dict[str, Any]:
    src_obj, temp_objs = _import_pistol_glb(col)
    bm_src = bmesh.new(); bm_src.from_mesh(src_obj.data)
    bmesh.ops.remove_doubles(bm_src, verts=bm_src.verts, dist=1e-5)
    bm_src.faces.ensure_lookup_table()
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

    rot = Euler(tuple(math.radians(a) for a in C.PISTOL_ALIGN_EULER_DEG), "XYZ").to_matrix().to_4x4()
    mw0 = Matrix.Scale(C.PISTOL_SCALE, 4) @ rot @ src_obj.matrix_world
    barrel_isl = max(islands[:6], key=lambda isl: max((mw0 @ v.co).x for f in isl for v in f.verts))
    bpts = [mw0 @ v.co for f in barrel_isl for v in f.verts]
    shift = Vector((C.MUZZLE_X - max(p.x for p in bpts), C.BORE_Y - 0.5 * (min(p.y for p in bpts) + max(p.y for p in bpts)), C.BORE_Z - 0.5 * (min(p.z for p in bpts) + max(p.z for p in bpts))))
    xf = Matrix.Translation(shift) @ mw0

    buckets: dict[str, list[Any]] = {k: [] for k in ("frame", "slide", "barrel", "slide_hw", "trigger", "frame_pins")}
    for isl in islands:
        pts = [xf @ v.co for f in isl for v in f.verts]
        x0, x1, y0, z0, z1, nf = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts), len(isl)
        if isl is barrel_isl: key = "barrel"
        elif nf > 8000 and z0 < -0.09: key = "frame"
        elif nf > 6000 and z1 > 0.005: key = "slide"
        elif 0.025 < x0 and x1 < 0.058 and z0 < -0.045 and z1 < -0.020: key = "trigger"
        elif z0 < -0.123 or (x0 > 0.105 and z1 < -0.011): continue
        elif y0 < -0.004 and -0.036 <= x0 <= 0.068 and z0 > -0.026 and z1 < 0.008: continue
        elif z1 > 0.007 or x1 < -0.032: key = "slide_hw"
        else: key = "frame_pins"
        buckets[key].extend(isl)

    m_slide, m_poly = _mat(mats, "gunmetal_slide"), _mat(mats, "polymer_frame")
    m_cut, m_int = _mat(mats, "steel_cutaway"), _mat(mats, "steel_internal")
    m_trig = _mat(mats, "hi_trigger_poly", "polymer_frame")
    parts = {
        "slide": _extract_island_mesh("Pistol_Slide", buckets["slide"], xf, (m_slide, m_cut), col, slide_rig),
        "slide_hw": _extract_island_mesh("Pistol_Slide_Sights", buckets["slide_hw"], xf, m_slide, col, slide_rig),
        "barrel": _extract_island_mesh("Pistol_Barrel", buckets["barrel"], xf, (m_slide, m_cut), col, barrel_rig, offset=C.BARREL_PIVOT),
        "frame": _extract_island_mesh("Pistol_Frame", buckets["frame"], xf, (m_poly, m_cut), col, hero_root, clean_seam=True),
        "frame_pins": _extract_island_mesh("Pistol_Frame_Pins", buckets["frame_pins"], xf, m_int, col, hero_root),
        "trigger": _extract_island_mesh("Pistol_Trigger", buckets["trigger"], xf, m_trig, col, trigger_rig, offset=C.TRIGGER_PIVOT),
    }
    bm_src.free()
    for o in temp_objs:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    # Trigger safety blade (recessed Glock dingus blade on trigger face!)
    bm_sb = bmesh.new()
    bmesh.ops.create_cube(bm_sb, size=1.0, matrix=Matrix.Translation((0.0145, -0.0004, -0.0175)) @ Matrix.Rotation(math.radians(-16.0), 4, "Y") @ Matrix.Diagonal((0.0030, 0.0018, 0.0145, 1.0)))
    bmesh.ops.bevel(bm_sb, geom=list(bm_sb.edges), offset=0.0004, segments=2, affect="EDGES", clamp_overlap=True)
    parts["trigger_blade"] = _finish_bmesh("Pistol_Trigger_SafetyBlade", bm_sb, m_trig, col, parent=trigger_rig)

    # 1) Solid CNC Slide Cutaway (rear + front bore + chamber recess X=0.0256..0.0480 removing vertical breech bulkhead!)
    _apply_single_boolean(parts["slide"], _make_box_bm(Matrix.Translation((0.0150, -0.01025, -0.0037)), (0.1000, 0.0195, 0.0198), bev=0.0), m_cut, col, parent=slide_rig, hole_tolerant=True)
    _apply_single_boolean(parts["slide"], _make_box_bm(Matrix.Translation((0.1005, -0.01025,  0.0009)), (0.0910, 0.0195, 0.0106), bev=0.0), m_cut, col, parent=slide_rig, hole_tolerant=True)
    _apply_single_boolean(parts["slide"], _make_box_bm(Matrix.Translation((0.0368, -0.00320,  0.0000)), (0.0224, 0.0176, 0.0124), bev=0.0), m_cut, col, parent=slide_rig, hole_tolerant=True)
    _add_cnc_finish(parts["slide"], bevel_w=0.00020)

    # 2) Solid CNC Barrel Stepped Chamber + Rifled Bore + Extended -Y Cutaway
    px, py, pz = C.BARREL_PIVOT
    _apply_single_boolean(parts["barrel"], _make_cyl_x_bm(0.0245 - px, 0.0470 - px, -pz, 0.00515), m_cut, col, parent=barrel_rig)
    _apply_single_boolean(parts["barrel"], _make_cyl_x_bm(0.0460 - px, 0.1580 - px, -pz, 0.00462), m_cut, col, parent=barrel_rig)
    _apply_single_boolean(parts["barrel"], _make_box_bm(Matrix.Translation((0.0865 - px, -0.0072 - py, -pz)), (0.1240, 0.0144, 0.0112)), m_cut, col, parent=barrel_rig)
    _add_cnc_finish(parts["barrel"], bevel_w=0.00018)

    # 3) Solidified Polymer Frame + 3 Clean EXACT Convex Boolean Cutters (ZERO diagonal shards, SOLID grip heel!)
    _bake_solidify(parts["frame"], thickness=0.0020)
    dx, dz = C.MAG_AXIS_TOP[0] - C.MAG_AXIS_BOT[0], C.MAG_AXIS_TOP[2] - C.MAG_AXIS_BOT[2]
    mag_tilt = math.atan2(dx, dz)
    mag_mid = (0.5 * (C.MAG_AXIS_TOP[0] + C.MAG_AXIS_BOT[0]) + 0.001, -0.009, 0.5 * (C.MAG_AXIS_TOP[2] + C.MAG_AXIS_BOT[2]) + 0.004)
    _apply_single_boolean(parts["frame"], _make_box_bm(Matrix.Translation((0.003, -0.009, -0.0195)), (0.068, 0.018, 0.018), bev=0.0), m_cut, col, parent=hero_root, hole_tolerant=True)
    _apply_single_boolean(parts["frame"], _make_box_bm(Matrix.Translation((0.100, -0.009, -0.0165)), (0.094, 0.018, 0.012), bev=0.0), m_cut, col, parent=hero_root, hole_tolerant=True)
    _apply_single_boolean(parts["frame"], _make_box_bm(Matrix.Translation(mag_mid) @ Matrix.Rotation(mag_tilt, 4, "Y"), (0.030, 0.018, 0.082), bev=0.0), m_cut, col, parent=hero_root, hole_tolerant=True)
    _add_cnc_finish(parts["frame"], bevel_w=0.00018)
    return parts


def _build_rifling_recoil_and_brand(col: Any, mats: dict[str, Any], hero_root: Any, slide_rig: Any, barrel_rig: Any, slide_obj: Any = None) -> dict[str, Any]:
    m_int, m_cut = _mat(mats, "steel_internal"), _mat(mats, "steel_cutaway")
    m_slide, m_brand = _mat(mats, "gunmetal_slide"), _mat(mats, "stencil_brand")
    m_rec = _mat(mats, "hi_recoil_spring", "spring_steel_dark")

    # Clean 3D solid raised spiral rifling lands seated FLUSH on +Y inner bore (`y >= +0.0012`, ZERO floating ribbons!)
    px, _, pz = C.BARREL_PIVOT
    bm_rf = bmesh.new()
    r_in, r_out, dw = 0.00436, 0.00466, 0.14
    for land in range(6):
        ang0 = -math.pi * 0.42 + land * (math.pi / 3.0)
        for s in range(28):
            u0, u1 = s / 28.0, (s + 1) / 28.0
            x0, x1 = (0.0485 - px) + 0.101 * u0, (0.0485 - px) + 0.101 * u1
            a0, a1 = ang0 + u0 * 2.5, ang0 + u1 * 2.5
            # Keep strictly seated on +Y rear bore wall (`y >= +0.0012` at all corners!)
            if min(r_in * math.cos(a0), r_in * math.cos(a0 + dw), r_in * math.cos(a1), r_in * math.cos(a1 + dw)) < 0.0012:
                continue
            def _ring(x: float, a: float) -> list[Any]:
                return [bm_rf.verts.new((x, r * math.cos(t), -pz + r * math.sin(t))) for r, t in ((r_in, a), (r_in, a + dw), (r_out, a + dw), (r_out, a))]
            c0, c1 = _ring(x0, a0), _ring(x1, a1)
            for k in range(4):
                kn = (k + 1) % 4
                bm_rf.faces.new((c0[k], c0[kn], c1[kn], c1[k])).smooth = False
            bm_rf.faces.new((c0[3], c0[2], c0[1], c0[0])); bm_rf.faces.new((c1[0], c1[1], c1[2], c1[3]))
    rifling = _finish_bmesh("Pistol_Barrel_Rifling", bm_rf, m_cut, col, parent=barrel_rig)

    bm_rod = bmesh.new()
    _revolve_x(bm_rod, (
        (C.RECOIL_ROD_X0 - 0.002, 0.0, 0), (C.RECOIL_ROD_X0 - 0.002, 0.0042, 0), (C.RECOIL_ROD_X0 + 0.002, 0.0042, 0),
        (C.RECOIL_ROD_X0 + 0.002, 0.0019, 0), (C.RECOIL_ROD_X1, 0.0019, 0), (C.RECOIL_ROD_X1, 0.0038, 1),
        (C.RECOIL_ROD_X1 + 0.004, 0.0038, 1), (C.RECOIL_ROD_X1 + 0.004, 0.0, 1),
    ), segs=28, xform=Matrix.Translation((0.0, 0.0, C.RECOIL_ROD_Z)))
    recoil_rod = _finish_bmesh("Pistol_Recoil_GuideRod", bm_rod, (m_int, m_cut), col, parent=hero_root)

    bm_sp = bmesh.new()
    _add_coil_spring_x(bm_sp, (C.RECOIL_ROD_X1 - C.RECOIL_ROD_X0) - 0.002, coils=19, cr=0.0032, wr=0.00060)
    recoil_spring = _finish_bmesh("Pistol_Recoil_Spring", bm_sp, m_rec, col, parent=hero_root)
    recoil_spring.location = (C.RECOIL_ROD_X0 + 0.0015, 0.0, C.RECOIL_ROD_Z)
    bm_ln = bmesh.new()
    bmesh.ops.create_cube(bm_ln, size=1.0, matrix=Matrix.Translation((0.008, 0.0064, -0.0038)) @ Matrix.Diagonal((0.088, 0.0014, 0.0172, 1.0)))
    cavity_liner = _finish_bmesh("Pistol_Cavity_Liner", bm_ln, m_slide, col, parent=slide_rig, cast_shadow=False)

    # Non-emissive laser-etched `GOYAL S MO 9MM` centered on solid lower slide cheek (`Z=-0.0138..-0.0052`)
    bpy.context.view_layer.update()
    cheek_vs = [v.co for v in slide_obj.data.vertices if 0.068 <= v.co.x <= 0.145 and -0.0142 <= v.co.z <= -0.0050 and v.co.y < -0.008] if slide_obj is not None else []
    hit_ck, loc_ck, _, _ = slide_obj.ray_cast(Vector((C.BRAND_POS[0], -0.050, -0.0095)), Vector((0.0, 1.0, 0.0)), depsgraph=bpy.context.evaluated_depsgraph_get()) if slide_obj is not None else (False, Vector(), Vector(), -1)
    slide_min_y = loc_ck.y if hit_ck else min((v.y for v in cheek_vs), default=-0.01025)
    slide_min_z = max(-0.0138, min((v.z for v in cheek_vs), default=-0.0138))
    brand_pos = (C.BRAND_POS[0], slide_min_y - 0.00007, 0.5 * (slide_min_z + (-0.0052)))
    C.BRAND_POS = brand_pos

    ep_font = Path(__file__).resolve().parents[1] / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf"
    font = next((bpy.data.fonts.load(str(p), check_existing=True) for p in (ep_font, Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")) if p.is_file()), None)
    curve = bpy.data.curves.new("Pistol_Brand_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth, curve.bevel_resolution = C.BRAND_MARK, 0.0034, 0.00012, 0.00003, 2
    curve.align_x, curve.align_y, curve.space_character = "CENTER", "CENTER", 1.06
    if font is not None:
        curve.font = font
    brand_obj = bpy.data.objects.new("Engraving_GoyalSMo", curve)
    brand_obj.location, brand_obj.rotation_euler, brand_obj.parent = brand_pos, Euler((math.pi * 0.5, 0.0, 0.0), "XYZ"), slide_rig
    if m_brand is not None:
        brand_obj.data.materials.append(m_brand)
    col.objects.link(brand_obj)
    return {"rifling": rifling, "recoil_rod": recoil_rod, "recoil_spring": recoil_spring, "cavity_liner": cavity_liner, "engraving": brand_obj}


def _animate_body(slide_rig: Any, barrel_rig: Any, trigger_rig: Any, recoil_spring: Any) -> None:
    tf, (px, py, pz) = C.TOTAL_FRAMES, C.BARREL_PIVOT
    for f in SA.collect_adaptive_keyframes(tf, base_step=4, dense_windows=_DENSE_WINS):
        ff = float(f)
        sdx, tilt = C.slide_x(ff), C.barrel_tilt_deg(ff)
        slide_rig.location = (sdx, 0.0, 0.0); slide_rig.keyframe_insert("location", frame=f)
        b_lock_dx = max(-0.0045, sdx) if ff < 1378.0 else 0.0
        barrel_rig.location = (px + b_lock_dx, py, pz - 0.0012 * (tilt / 3.6))
        barrel_rig.rotation_euler = (0.0, -math.radians(tilt), 0.0)
        barrel_rig.keyframe_insert("location", frame=f); barrel_rig.keyframe_insert("rotation_euler", frame=f)
        trigger_rig.rotation_euler = (0.0, math.radians(C.trigger_pull_deg(ff)), 0.0); trigger_rig.keyframe_insert("rotation_euler", frame=f)
        recoil_spring.scale = (C.recoil_spring_scale(ff), 1.0, 1.0); recoil_spring.keyframe_insert("scale", frame=f)
    for blk, path in ((slide_rig, "location"), (barrel_rig, "location"), (barrel_rig, "rotation_euler"), (trigger_rig, "rotation_euler"), (recoil_spring, "scale")):
        SA.set_fcurve_interp(blk, interp="LINEAR", data_paths=(path,))


def build_hero_pistol_body(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Build real staged 9mm pistol with solid CNC Boolean cutaways, 3D rifling, recoil spring & titanium brand."""
    hero_root = _make_empty("Hero_Pistol_Root", (0.0, 0.0, 0.0), col, parent=local_roots.get("hero"))
    slide_rig = _make_empty("Pistol_Slide_Rig", (0.0, 0.0, 0.0), col, parent=hero_root)
    barrel_rig = _make_empty("Pistol_Barrel_Rig", C.BARREL_PIVOT, col, parent=hero_root)
    trigger_rig = _make_empty("Pistol_Trigger_Rig", C.TRIGGER_PIVOT, col, parent=hero_root)
    parts = _load_and_split_pistol(col, mats, hero_root, slide_rig, barrel_rig, trigger_rig)
    extras = _build_rifling_recoil_and_brand(col, mats, hero_root, slide_rig, barrel_rig, slide_obj=parts["slide"])
    _animate_body(slide_rig, barrel_rig, trigger_rig, extras["recoil_spring"])
    return {"root": hero_root, "slide_rig": slide_rig, "barrel_rig": barrel_rig, "trigger_rig": trigger_rig, "parts": parts, **extras}
