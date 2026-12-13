"""hero_airbag_car_dummy.py — Exploded Sedan Teardown, Steering Hub ('SRS // GOYAL S MO') & Real MPFB2 Driver (<= 350 lines).

Imports `modern_sedan_car.glb` & `car_steering_wheel.glb`, splits the hood & front-left fender cleanly for
Beat-1 animated exploded teardown, mounts `hero_airbag_teardown` (engine bay, radiator, battery, dashboard,
pedals, ECU & Yellow SRS Harness), keeps Beat-2's CNC steering hub & H-seam flaps, and seats the real
photoreal MPFB2 human driver in `car_driver_seat.glb` via `hero_driver_mpfb`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import airbag_contract as C
import hero_airbag_teardown
import hero_cutaway_wheel
import hero_driver_mpfb
import studio_animation as SA

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
STEERING_TILT_RAD = math.radians(22.0)
SEDAN_NOSE_OFFSET_X = 1.644  # 6mm clear of concrete barrier face X=1.650m (0 BVH overlap)


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if col not in obj.users_collection:
        col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _import_glb_meshes(col: Any, filename: str, root_name: str, parent: Any = None) -> tuple[Any, dict[str, Any]]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_ASSETS_DIR / filename))
    imported = [o for o in bpy.data.objects if o not in before]
    root = _link(col, bpy.data.objects.new(root_name, None), parent)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.10
    imp_set, meshes = set(imported), {}
    for obj in imported:
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True); continue
        _link(col, obj)
        if obj.parent is None or obj.parent not in imp_set:
            obj.parent = root
        if obj.type == "MESH":
            meshes[obj.name] = obj
    return root, meshes


def _assign_mat_all(obj: Any, mat: Any) -> None:
    if obj.data.materials:
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = mat
    else:
        obj.data.materials.append(mat)


def _cull_faces_pred(obj: Any, pred: Any) -> int:
    bm = bmesh.new(); bm.from_mesh(obj.data)
    to_del = [f for f in bm.faces if pred(*f.calc_center_median())]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    return len(to_del)


def _split_faces_pred(col: Any, obj: Any, new_name: str, pred: Any, parent: Any) -> Any:
    bm_a, bm_b = bmesh.new(), bmesh.new()
    bm_a.from_mesh(obj.data); bm_b.from_mesh(obj.data)
    del_a = [f for f in bm_a.faces if pred(*f.calc_center_median())]
    del_b = [f for f in bm_b.faces if not pred(*f.calc_center_median())]
    if del_a:
        bmesh.ops.delete(bm_a, geom=del_a, context="FACES")
    if del_b:
        bmesh.ops.delete(bm_b, geom=del_b, context="FACES")
    bm_a.to_mesh(obj.data); bm_a.free(); obj.data.update()
    me_b = bpy.data.meshes.new(f"{new_name}_Mesh")
    for m in obj.data.materials:
        me_b.materials.append(m)
    bm_b.to_mesh(me_b); bm_b.free()
    out = bpy.data.objects.new(new_name, me_b)
    out.location, out.rotation_euler, out.scale = obj.location.copy(), obj.rotation_euler.copy(), obj.scale.copy()
    return _link(col, out, parent)


def _split_wheel_neg_y(col: Any, wheel: Any, cut_y: float, mat_leather: Any, mat_steel: Any, parent: Any) -> Any:
    """Section `Hero_Steering_Wheel` at `y=cut_y`, cap solid dark leather around steel core, return hidden `-Y` arc."""
    wheel.data.materials.append(mat_leather)
    cap_idx = len(wheel.data.materials) - 1
    me_arc = wheel.data.copy()
    me_arc.name = "Hero_Steering_Wheel_Cutaway_Arc_Mesh"
    arc = bpy.data.objects.new("Hero_Steering_Wheel_Cutaway_Arc", me_arc)
    arc.location, arc.rotation_euler, arc.scale = wheel.location.copy(), wheel.rotation_euler.copy(), wheel.scale.copy()
    _link(col, arc, parent)
    cut_centers: list[Vector] = []
    for obj_i, clr_in, clr_out in ((wheel, True, False), (arc, False, True)):
        bm = bmesh.new(); bm.from_mesh(obj_i.data)
        res = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0.0, cut_y, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=clr_in, clear_outer=clr_out)
        cut_e = [g for g in res["geom_cut"] if isinstance(g, bmesh.types.BMEdge)]
        if clr_in and cut_e:
            vs = [v.co.copy() for e in cut_e for v in e.verts]
            for pred in (lambda p: p.z > 0.06, lambda p: p.z < -0.06):
                grp = [p for p in vs if pred(p)]
                if grp:
                    cut_centers.append(sum(grp, Vector()) / float(len(grp)))
        if cut_e:
            cap = bmesh.ops.holes_fill(bm, edges=cut_e, sides=0)
            for f in cap.get("faces", ()):
                f.material_index = cap_idx
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(obj_i.data); bm.free(); obj_i.data.update()
    # Solid dark pebbled leather bezel + machined dark steel core caps flush on upper/lower cut rim ends
    cut_win = ((C.EV["hub_cutaway_open"], C.EV["cutaway_close"] - 1),)
    for idx, ctr in enumerate(cut_centers):
        for tag, rad, dep, mat_c, dy in (("RimLeather", 0.0185, 0.005, mat_leather, 0.0), ("RimSteelCore", 0.0102, 0.006, mat_steel, -0.0008)):
            bm_c = bmesh.new()
            bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=24, radius1=rad, radius2=rad, depth=dep, matrix=Matrix.Rotation(math.radians(90.0), 4, "X"))
            cap_ob = _finish(col, f"Hero_Wheel_CutCap_{idx}_{tag}", bm_c, mat_c, parent, smooth=True, loc=(ctr.x, cut_y + dy, ctr.z))
            SA.keyframe_visibility(cap_ob, cut_win, total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(arc, ((1, C.EV["hub_cutaway_open"] - 1), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)
    return arc


def _add_crumple_shape_key(obj: Any, x_start: float, max_push: float, ripple_amp: float) -> Any:
    obj.shape_key_add(name="Basis", from_mix=False)
    sk = obj.shape_key_add(name="Crumple", from_mix=False)
    x_max = max((v.co.x for v in obj.data.vertices), default=0.0)
    span = max(0.05, x_max - x_start)
    for idx, v in enumerate(obj.data.vertices):
        co = v.co
        if co.x > x_start:
            u = C.clamp((co.x - x_start) / span, 0.0, 1.0)
            push = max_push * (u ** 1.35)
            dz = ripple_amp * u * math.sin(co.y * 16.0) * math.cos(co.x * 28.0)
            dy = (0.022 * u) * (1.0 if co.y >= 0.0 else -1.0)
            sk.data[idx].co = Vector((co.x - push, co.y + dy, co.z + dz))
    return sk


def _finish(col: Any, name: str, bm: Any, mat: Any, parent: Any, smooth: bool = False, loc: Any = None, rot: Any = None) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    if loc is not None:
        obj.location = Vector(loc)
    if rot is not None:
        obj.rotation_euler = rot
    return _link(col, obj, parent)


def _make_box(col: Any, name: str, b: tuple[float, float, float, float, float, float], mat: Any, parent: Any, bevel_w: float = 0.003) -> Any:
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    m = Matrix.Scale(max(1e-4, x1 - x0), 4, (1, 0, 0)) @ Matrix.Scale(max(1e-4, y1 - y0), 4, (0, 1, 0)) @ Matrix.Scale(max(1e-4, z1 - z0), 4, (0, 0, 1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if bevel_w > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel_w, segments=2, affect="EDGES")
    return _finish(col, name, bm, mat, parent, loc=(0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)))


def _make_3d_stencil(col: Any, name: str, text: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], size: float, extrude: float, mat: Any, parent: Any) -> Any:
    cd = bpy.data.curves.new(f"{name}_Curve", type="FONT")
    cd.body, cd.size, cd.extrude, cd.bevel_depth = text, float(size), float(extrude), float(extrude * 0.25)
    cd.align_x, cd.align_y = "CENTER", "CENTER"
    font_p = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    if font_p.is_file():
        cd.font = bpy.data.fonts.load(str(font_p), check_existing=True)
    tmp = bpy.data.objects.new(f"{name}_Tmp", cd)
    col.objects.link(tmp)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.name = f"{name}_Mesh"
    me.materials.append(mat)
    bpy.data.objects.remove(tmp, do_unlink=True)
    bpy.data.curves.remove(cd)
    obj = bpy.data.objects.new(name, me)
    obj.location, obj.rotation_euler = Vector(loc), Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    return _link(col, obj, parent)


def _build_hub_flaps_and_brand(col: Any, mats: dict[str, Any], hub_frame: Any) -> dict[str, Any]:
    """Solidly hinged VDI-30 steering hub H-seam flaps, knuckles, bag throat collar & 'SRS // GOYAL S MO' stencils."""
    bm_cup = bmesh.new()
    segs, r_in, r_out, x0, x1 = 32, 0.048, 0.056, -0.028, 0.036
    va, vb, vc, vd = [], [], [], []
    for i in range(segs + 1):
        ang = math.radians(-15.0 + 210.0 * (i / segs))
        cy, cz = math.sin(ang), math.cos(ang)
        va.append(bm_cup.verts.new((x0, r_in * cy, r_in * cz)))
        vb.append(bm_cup.verts.new((x0, r_out * cy, r_out * cz)))
        vc.append(bm_cup.verts.new((x1, r_out * cy, r_out * cz)))
        vd.append(bm_cup.verts.new((x1, r_in * cy, r_in * cz)))
    for i in range(segs):
        for q in ((va[i], vb[i], vb[i + 1], va[i + 1]), (vb[i], vc[i], vc[i + 1], vb[i + 1]), (vc[i], vd[i], vd[i + 1], vc[i + 1]), (vd[i], va[i], va[i + 1], vd[i + 1])):
            bm_cup.faces.new(q)
    bmesh.ops.recalc_face_normals(bm_cup, faces=list(bm_cup.faces))
    rear_cup = _finish(col, "Hero_Hub_Rear_Cup", bm_cup, mats["steering_hub_polymer"], hub_frame, smooth=True)
    _make_box(col, "Hero_Hub_Brand_Bezel", (-0.028, 0.056, -0.056, -0.044, 0.047, 0.062), mats["gloss_bezel_black"], hub_frame, bevel_w=0.0015)
    # Molded polymer hinge knuckles solidly anchoring upper/lower flaps to steering hub housing (ZERO floating gap!)
    _make_box(col, "Hero_Hub_Hinge_Upper", (-0.032, -0.022, -0.052, 0.052, 0.050, 0.058), mats["steering_hub_polymer"], hub_frame, bevel_w=0.0012)
    _make_box(col, "Hero_Hub_Hinge_Lower", (-0.032, -0.022, -0.052, 0.052, -0.058, -0.050), mats["steering_hub_polymer"], hub_frame, bevel_w=0.0012)
    # Stitched nylon bag-throat retainer sleeve bridging hub mouth straight into cushion throat (0.0mm visual gap!)
    bm_slv = bmesh.new()
    bmesh.ops.create_cone(bm_slv, cap_ends=False, cap_tris=False, segments=28, radius1=0.042, radius2=0.045, depth=0.062, matrix=Matrix.Translation((-0.026, 0.0, 0.0)) @ Matrix.Rotation(math.radians(90.0), 4, "Y"))
    bag_collar = _finish(col, "Hero_Hub_Bag_Mount_Collar", bm_slv, mats["airbag_nylon_fabric"], hub_frame, smooth=True)
    SA.keyframe_visibility(bag_collar, ((C.EV["cover_seam_pop"] - 2, C.TOTAL_FRAMES),), total_frames=C.TOTAL_FRAMES)

    cut_cap = _make_box(col, "Hero_Hub_Cutaway_Cap", (-0.026, 0.032, -0.058, -0.049, -0.046, 0.046), mats["steering_hub_polymer"], hub_frame, bevel_w=0.002)
    SA.keyframe_visibility(cut_cap, ((1, C.EV["hub_cutaway_open"] - 1), (C.EV["cutaway_close"], C.TOTAL_FRAMES)), total_frames=C.TOTAL_FRAMES)

    piv_u = _link(col, bpy.data.objects.new("Hero_Hub_Flap_Upper_Pivot", None), hub_frame)
    piv_u.location = (-0.028, 0.0, 0.054)
    flap_u = _make_box(col, "Hero_Hub_Flap_Upper", (-0.008, 0.000, -0.054, 0.054, -0.052, 0.002), mats["steering_hub_polymer"], piv_u, bevel_w=0.0015)
    piv_l = _link(col, bpy.data.objects.new("Hero_Hub_Flap_Lower_Pivot", None), hub_frame)
    piv_l.location = (-0.028, 0.0, -0.054)
    flap_l = _make_box(col, "Hero_Hub_Flap_Lower", (-0.008, 0.000, -0.054, 0.054, -0.002, 0.052), mats["steering_hub_polymer"], piv_l, bevel_w=0.0015)

    brand_rim = _make_3d_stencil(col, "Hero_Brand_Hub_Stencil", C.BRAND_MARK, (0.018, -0.0565, 0.0545), (90.0, 0.0, 0.0), 0.0072, 0.0008, mats["brand_hub_stencil"], hub_frame)
    _make_3d_stencil(col, "Hero_Brand_Flap_Upper", "SRS //", (-0.009, 0.0, -0.022), (90.0, 0.0, -90.0), 0.014, 0.0012, mats["brand_hub_stencil"], piv_u)
    _make_3d_stencil(col, "Hero_Brand_Flap_Lower", "GOYAL S MO", (-0.009, 0.0, 0.022), (90.0, 0.0, -90.0), 0.011, 0.0012, mats["brand_hub_stencil"], piv_l)

    # Closed/cracking at f=504 (4 deg), bursting outward on hinges at f=714 (30 deg), wide open at f=838+ (86 deg)
    f_pop = C.EV["cover_seam_pop"]
    for fi in sorted({1, 470, 504, 636, 695, 714, 760, f_pop - 2, *range(f_pop, f_pop + 30, 3), C.EV["bag_full_30ms"], C.TOTAL_FRAMES}):
        crack = 0.045 * C.smoothstep(470.0, 510.0, float(fi))
        ign_burst = 0.30 * C.smoothstep(685.0, 720.0, float(fi))
        full_open = C.airbag_and_dummy_state(float(fi))["cover_open"]
        ang = math.radians(86.0 * max(crack + ign_burst, full_open))
        piv_u.rotation_euler = Euler((0.0, ang, 0.0), "XYZ")
        piv_l.rotation_euler = Euler((0.0, -ang, 0.0), "XYZ")
        piv_u.keyframe_insert("rotation_euler", frame=fi); piv_l.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp((piv_u, piv_l), interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"rear_cup": rear_cup, "cutaway_cap": cut_cap, "flap_u": flap_u, "flap_l": flap_l, "brand_hub": brand_rim}


def _setup_sedan_teardown_panels(col: Any, body: Any, sedan_root: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Keep smooth intact dark-blue fender/hood at f=1..63 (ZERO arch tearing!), then lift/peel cleanly at f=64+."""
    bm_in = bmesh.new(); bm_in.from_mesh(body.data)
    for co, no in (
        ((-1.28, 0.0, 0.0), (1.0, 0.0, 0.0)), ((-2.78, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((0.0, -0.64, 0.0), (0.0, 1.0, 0.0)), ((0.0, 0.64, 0.0), (0.0, 1.0, 0.0)),
        ((0.0, 0.0, 0.30), (0.0, 0.0, 1.0)), ((0.0, 0.0, 0.68), (0.0, 0.0, 1.0)),
    ):
        bmesh.ops.bisect_plane(bm_in, geom=list(bm_in.verts) + list(bm_in.edges) + list(bm_in.faces), plane_co=co, plane_no=no, use_snap_center=False)
    # Remove ONLY cabin door window cutaway (x in [-2.78, -1.28]); keep front-left fender 100% smooth & intact!
    del_f = [f for f in bm_in.faces if (lambda x, y, z: y < -0.10 and -2.78 <= x <= -1.28 and 0.30 <= z <= 1.32)(*f.calc_center_median())]
    if del_f:
        bmesh.ops.delete(bm_in, geom=del_f, context="FACES")
    body.data.materials.append(mats["interior_dark_trim"])
    body.data.materials.append(mats["cutaway_section_rim"])
    for f in bm_in.faces:
        cx, cy, cz = f.calc_center_median()
        if (cz < 0.38 and abs(cy) < 0.78) or (abs(cy) < 0.72 and cz < 1.28 and f.normal.y * cy < 0.05):
            f.material_index = 1
    bm_in.to_mesh(body.data); bm_in.free(); body.data.update()

    # Split clean intact Hood & full smooth Front-Left Fender (including lower skirt & arch!) for f=64+ teardown
    hood = _split_faces_pred(col, body, "Hero_Sedan_Hood_Teardown", lambda x, y, z: -1.28 <= x <= -0.02 and abs(y) <= 0.65 and z >= 0.68, sedan_root)
    fender = _split_faces_pred(col, body, "Hero_Sedan_Fender_FL_Teardown", lambda x, y, z: -1.28 <= x <= -0.02 and y < -0.10 and z <= 0.96, sedan_root)
    for pnl in (body, hood, fender):
        sol = pnl.modifiers.new("Cutaway_Thickness", "SOLIDIFY")
        sol.thickness, sol.offset, sol.material_offset_rim = 0.008, -1.0, 2

    for fi in sorted({1, 54, 62, *range(66, 146, 6), 150, 396, 816, C.TOTAL_FRAMES}):
        td = C.teardown_state(float(fi))
        hl, fp = td["hood_lift"], td["fender_peel"]
        hood.location, hood.rotation_euler = (-0.18 * hl, 0.0, 0.56 * hl), Euler((0.0, math.radians(-26.0 * hl), 0.0), "XYZ")
        fender.location, fender.rotation_euler = (-0.08 * fp, -0.95 * fp, 0.14 * fp), Euler((math.radians(-18.0 * fp), 0.0, math.radians(-12.0 * fp)), "XYZ")
        hood.keyframe_insert("location", frame=fi); hood.keyframe_insert("rotation_euler", frame=fi)
        fender.keyframe_insert("location", frame=fi); fender.keyframe_insert("rotation_euler", frame=fi)
    SA.set_fcurve_interp((hood, fender), interp="BEZIER", handle_type="AUTO_CLAMPED")
    SA.keyframe_visibility(hood, ((1, 396),), total_frames=C.TOTAL_FRAMES)
    SA.keyframe_visibility(fender, ((1, 134),), total_frames=C.TOTAL_FRAMES)
    return hood, fender


def build_hero_car_and_dummy(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble smooth intact-to-teardown sedan, cutaway FL wheel, engine bay, hinged steering hub & MPFB2 driver."""
    sled_root = _link(col, bpy.data.objects.new("Hero_Sled_Root", None))
    sled_root.empty_display_type = "PLAIN_AXES"
    for fi in sorted({1, *range(1, 46, 3), 41, 42, 43, 51, C.TOTAL_FRAMES}):
        sled_root.location = (C.crash_and_mems_state(float(fi))["sled_x_m"], 0.0, 0.0)
        sled_root.keyframe_insert("location", frame=fi)
    SA.set_fcurve_interp(sled_root, interp="BEZIER", handle_type="AUTO_CLAMPED")

    sedan_root, sm = _import_glb_meshes(col, "modern_sedan_car.glb", "Hero_Sedan_Root", sled_root)
    sedan_root.location = (SEDAN_NOSE_OFFSET_X, 0.0, 0.0)
    body, bumper, cabin, wheels, glass = sm["Sedan_Body_Shell"], sm["Sedan_Front_Bumper"], sm["Sedan_Interior_Cabin"], sm["Sedan_Wheels_Tires"], sm["Sedan_Windshield_Glass"]
    body.name, bumper.name, cabin.name, wheels.name, glass.name = "Hero_Sedan_Body_Shell", "Hero_Sedan_Front_Bumper", "Hero_Sedan_Interior", "Hero_Sedan_Wheels", "Hero_Sedan_Windshield"
    for obj_m, mk in ((body, "sedan_body_paint"), (bumper, "sedan_bumper_paint"), (cabin, "interior_dark_trim"), (wheels, "sedan_tire_rubber"), (glass, "sedan_windshield_glass")):
        _assign_mat_all(obj_m, mats[mk])

    hood, fender = _setup_sedan_teardown_panels(col, body, sedan_root, mats)
    # Keep bumper 100% flush with fender at f=1..63 (ZERO gap!); peel FL corner cleanly at f=64+ for unobstructed f=276!
    bumper_fl = _split_faces_pred(col, bumper, "Hero_Sedan_Bumper_FL_Teardown", lambda x, y, z: x < -0.22 and y < -0.12, sedan_root)
    SA.keyframe_visibility(bumper_fl, ((1, 88),), total_frames=C.TOTAL_FRAMES)
    _cull_faces_pred(glass, lambda x, y, z: y < 0.06)
    _cull_faces_pred(cabin, lambda x, y, z: (y < 0.34 and x > -3.20) or (z > 0.305 and -2.65 <= x <= -1.20 and y < 0.36))
    # Hide bald FL donut wheel completely and mount high-detail cutaway treaded wheel/rotor/caliper/coilover!
    wheel_fl = _split_faces_pred(col, wheels, "Hero_Sedan_Wheel_FL", lambda x, y, z: y < -0.10 and x > -2.0, sedan_root)
    wheel_fl.hide_render = wheel_fl.hide_viewport = True
    hero_cutaway_wheel.build_cutaway_front_left_wheel(col, mats, sedan_root)

    sk_list = [_add_crumple_shape_key(bumper, -0.46, 0.19, 0.014), _add_crumple_shape_key(bumper_fl, -0.46, 0.19, 0.012),
               _add_crumple_shape_key(body, -0.46, 0.19, 0.010), _add_crumple_shape_key(hood, -0.46, 0.19, 0.010),
               _add_crumple_shape_key(fender, -0.46, 0.19, 0.010)]
    for fi in sorted({1, 40, 42, *range(44, 82, 2), 84, C.TOTAL_FRAMES}):
        cr_u = C.clamp(C.crash_and_mems_state(float(fi))["crumple_m"] / 0.26, 0.0, 1.0)
        sedan_root.location = (SEDAN_NOSE_OFFSET_X + 0.19 * cr_u, 0.0, 0.0)
        sedan_root.keyframe_insert("location", frame=fi)
        for sk in sk_list:
            sk.value = cr_u; sk.keyframe_insert("value", frame=fi)
    SA.set_fcurve_interp((sedan_root, bumper.data.shape_keys, bumper_fl.data.shape_keys, body.data.shape_keys, hood.data.shape_keys, fender.data.shape_keys), interp="BEZIER", handle_type="AUTO_CLAMPED")

    td_info = hero_airbag_teardown.build_car_teardown(col, mats, sled_root)
    sill_loc = (C.BRAND_SLED_OFFSET[0] - SEDAN_NOSE_OFFSET_X - 0.19, C.BRAND_SLED_OFFSET[1], C.BRAND_SLED_OFFSET[2])
    brand_sled = _make_3d_stencil(col, "Hero_Brand_Sled_Stencil", C.BRAND_MARK, sill_loc, (90.0, 0.0, 0.0), 0.052, 0.003, mats["brand_hub_stencil"], sedan_root)

    hub_frame = _link(col, bpy.data.objects.new("Hero_Steering_Hub_Frame", None), sled_root)
    hub_frame.location, hub_frame.rotation_euler = Vector(C.STEERING_HUB_POS), Euler((0.0, STEERING_TILT_RAD, 0.0), "XYZ")
    wheel_root, wheel_m = _import_glb_meshes(col, "car_steering_wheel.glb", "Hero_Steering_Wheel_Root", hub_frame)
    wheel_mesh = next(iter(wheel_m.values()))
    wheel_mesh.name = "Hero_Steering_Wheel"
    for slot in wheel_mesh.material_slots:
        slot.material = mats["cnc_machined_steel"] if "spoke" in (slot.material.name if slot.material else "").lower() else mats["steering_rim_leather"]
    wheel_arc = _split_wheel_neg_y(col, wheel_mesh, -0.055, mats["steering_rim_leather"], mats["cnc_machined_steel"], wheel_root)
    hub_info = _build_hub_flaps_and_brand(col, mats, hub_frame)
    drv_info = hero_driver_mpfb.build_mpfb_driver_and_seat(col, mats, sled_root, total_frames=C.TOTAL_FRAMES)

    return {
        "sled_root": sled_root, "sedan_root": sedan_root, "body": body, "bumper": bumper,
        "hood": hood, "fender": fender, "cabin": cabin, "wheels": wheels, "wheel_fl": wheel_fl, "glass": glass,
        "crumple_rail": td_info["crumple_rail"], "firewall": td_info["firewall"], "column": td_info["column"],
        "ecu": td_info["ecu"], "harness": td_info["harness"], "seat": drv_info["seat"], "hub_frame": hub_frame,
        "wheel": wheel_mesh, "wheel_arc": wheel_arc, "driver_rig": drv_info["rig"], "dummy_body": drv_info["dummy_body"],
        "dummy_head": drv_info["dummy_head"], "driver_equipped": drv_info["equipped"], "seatbelt": drv_info["seatbelt"],
        "brand_hub": hub_info["brand_hub"], "brand_sled": brand_sled, **hub_info,
    }
