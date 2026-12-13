"""hero_taser_device.py — V3 Staged 5-Part Taser CEW, 3D Recessed Blast Doors, Crisp GOYAL S MO Stencil & Chest-Welded Probes."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import studio_animation as SA
import taser_contract as C

_TASER_GLB = Path(__file__).resolve().parents[1] / "assets" / "taser_body_real.glb"


def _finish_mesh(
    name: str, bm: Any, mats: Any, col: Any, parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = True, shadow: bool = True,
) -> Any:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = smooth
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in (mats if isinstance(mats, (list, tuple)) else (mats,)):
        if m is not None: me.materials.append(m)
    bm.to_mesh(me); bm.free(); me.update()
    obj = bpy.data.objects.new(name, me)
    obj.parent, obj.location, obj.rotation_mode, obj.visible_shadow = parent, loc, "XYZ", bool(shadow)
    col.objects.link(obj)
    return obj


def _import_taser_glb(col: Any, taser_root: Any, mats: dict[str, Any]) -> dict[str, Any]:
    if not _TASER_GLB.is_file(): raise FileNotFoundError(f"Missing staged Taser GLB: {_TASER_GLB}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(_TASER_GLB))
    new_objs = [o for o in bpy.data.objects if o not in before]
    parts: dict[str, Any] = {}
    for obj in list(new_objs):
        if obj.type != "MESH": continue
        mw = obj.matrix_world.copy()
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        obj.parent, obj.matrix_parent_inverse, obj.matrix_basis = taser_root, Matrix.Identity(4), mw
        low = obj.name.lower()
        mat = mats["taser_yellow"] if ("body_lower" in low or "body_upper" in low) else (mats["taser_trigger"] if "trigger" in low else mats["taser_black"])
        while len(obj.data.materials) > 0: obj.data.materials.pop()
        obj.data.materials.append(mat)
        for p in obj.data.polygons: p.material_index = 0
        obj.data.update(); parts[obj.name] = obj
    for obj in list(new_objs):
        if obj.type != "MESH" and obj.name in bpy.data.objects: bpy.data.objects.remove(obj, do_unlink=True)
    return parts


def _apply_cartridge_cutaway(parts: dict[str, Any], taser_root: Any, col: Any, mats: dict[str, Any]) -> Any:
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * 0.043 - 0.0115, v.co.y * 0.058 + 0.058, v.co.z * 0.054 + 0.068))
    cutter = _finish_mesh("Taser_Cutaway_Cutter", bm, mats["taser_cut"], col, parent=taser_root, smooth=False, shadow=False)
    cutter.hide_render = cutter.hide_viewport = True
    for pname, obj in parts.items():
        if "cartridge" in pname.lower() or "body_upper" in pname.lower():
            if len(obj.data.materials) < 2: obj.data.materials.append(mats["taser_cut"])
            mod = obj.modifiers.new("Bay_Cutaway", "BOOLEAN")
            mod.operation, mod.solver, mod.object = "DIFFERENCE", "FLOAT", cutter
    return cutter


def _animate_trigger_and_actuator(parts: dict[str, Any], taser_root: Any, col: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    trig = next((o for k, o in parts.items() if "trigger" in k.lower()), None)
    t_kfs = (1, 24, 26, 36, 45, 56, 66, 96, 140, 420, 1606, 1608, 1626, 1644, C.TOTAL_FRAMES)
    pivot_loc = Vector((0.0, -0.0238, 0.0778))
    if trig is not None:
        vs = [trig.matrix_basis @ v.co for v in trig.data.vertices]
        pivot_loc = Vector((0.0, sum(p.y for p in vs) / max(1, len(vs)), max(p.z for p in vs) - 0.002))
    piv = bpy.data.objects.new("Taser_Trigger_Pivot", None)
    piv.parent, piv.location, piv.rotation_mode = taser_root, pivot_loc, "XYZ"
    col.objects.link(piv)
    if trig is not None:
        trig.parent, trig.matrix_parent_inverse, trig.matrix_basis = piv, Matrix.Identity(4), Matrix.Translation(-pivot_loc) @ trig.matrix_basis
    bm_tb = bmesh.new()
    bmesh.ops.create_cube(bm_tb, size=1.0, matrix=Matrix.Translation((0.0, -0.0242 - pivot_loc.y, 0.0645 - pivot_loc.z)) @ Matrix.Rotation(math.radians(10.0), 4, "X") @ Matrix.Diagonal((0.0082, 0.0072, 0.0185, 1.0)))
    bmesh.ops.bevel(bm_tb, geom=list(bm_tb.edges), offset=0.0014, segments=3, affect="EDGES", clamp_overlap=True)
    _finish_mesh("Taser_Trigger_Blade", bm_tb, mats["taser_trigger"], col, parent=piv, smooth=True)
    for f in t_kfs:
        piv.rotation_euler = Euler((-math.radians(C.trigger_pull_deg(float(f))), 0.0, 0.0), "XYZ")
        piv.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(piv, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("rotation_euler",))

    bm_a = bmesh.new()
    bmesh.ops.create_cube(bm_a, size=1.0, matrix=Matrix.Translation((0.0, 0.010, 0.082)) @ Matrix.Diagonal((0.0036, 0.022, 0.0036, 1.0)))
    bmesh.ops.bevel(bm_a, geom=list(bm_a.edges), offset=0.0004, segments=2, affect="EDGES")
    act = _finish_mesh("Taser_Trigger_Actuator", bm_a, mats["taser_clamp"], col, parent=taser_root)
    for f in t_kfs:
        act.location = (0.0, -0.0040 * (C.trigger_pull_deg(float(f)) / 18.0), 0.0)
        act.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(act, interp="BEZIER", handle_type="AUTO_CLAMPED", data_paths=("location",))
    return piv, act


def _build_recessed_blast_doors(taser_root: Any, col: Any, mats: dict[str, Any]) -> list[Any]:
    """Build machined recessed cartridge nose bezel pocket + sculpted 3D molded blast doors with ribs & alignment lugs."""
    bm_bz = bmesh.new()
    # Recessed perimeter bezel frame surrounding the twin blast-door pocket at Y=0.091..0.0958
    for cx, cz, sx, sz in (
        (0.0, 0.0892, 0.0295, 0.0034), (0.0, 0.0508, 0.0295, 0.0034),
        (-0.0132, 0.0700, 0.0032, 0.0390), (0.0132, 0.0700, 0.0032, 0.0390),
        (0.0, 0.0700, 0.0245, 0.0022),  # Central horizontal recessed divider bar between upper/lower blast pockets
    ):
        bmesh.ops.create_cube(bm_bz, size=1.0, matrix=Matrix.Translation((cx, 0.0938, cz)) @ Matrix.Diagonal((sx, 0.0052, sz, 1.0)))
    bmesh.ops.bevel(bm_bz, geom=list(bm_bz.edges), offset=0.00045, segments=2, affect="EDGES", clamp_overlap=True)
    _finish_mesh("Taser_Cartridge_NozzleBezel", bm_bz, mats["taser_black"], col, parent=taser_root, smooth=False)

    # Sculpted 3D recessed blast doors (outer beveled shell + recessed reinforcement ribs + rear locator lugs)
    doors = []
    for sgn, tag, z0, dz, dy_s in ((1.0, "Upper", 0.0794, 0.105, 0.145), (-1.0, "Lower", 0.0606, -0.135, 0.165)):
        bm_d = bmesh.new()
        bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Diagonal((0.0226, 0.0032, 0.0156, 1.0)))
        bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((0.0, 0.0014, 0.0)) @ Matrix.Diagonal((0.0180, 0.0012, 0.0040, 1.0)))
        for sx_l in (-0.0082, 0.0082):
            bmesh.ops.create_cube(bm_d, size=1.0, matrix=Matrix.Translation((sx_l, -0.0022, 0.0)) @ Matrix.Diagonal((0.0028, 0.0026, 0.0110, 1.0)))
        bmesh.ops.bevel(bm_d, geom=list(bm_d.edges), offset=0.00035, segments=2, affect="EDGES", clamp_overlap=True)
        door = _finish_mesh(f"Taser_BlastDoor_{tag}", bm_d, mats["taser_black"], col, parent=taser_root, smooth=False)
        for f in (1, 143, 144, 152, 165, 180, 198):
            u = C.clamp((f - 144.0) / 50.0, 0.0, 1.0)
            door.location = (sgn * (0.014 * u), 0.0934 + dy_s * u, z0 + dz * u - 0.04 * u * u)
            door.rotation_euler = Euler((sgn * u * 3.2, u * 1.6, sgn * u * 1.9), "XYZ")
            door.keyframe_insert("location", frame=f); door.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(door, [(1, 178)], total_frames=C.TOTAL_FRAMES)
        doors.append(door)
    return doors


def _build_internal_n2_bay(taser_root: Any, col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    bm, n_seg, rings = bmesh.new(), 32, []
    prof = ((0.032, 0.0018), (0.0335, 0.0062), (0.036, 0.0076), (0.052, 0.0076), (0.0555, 0.0056), (0.0585, 0.0034), (0.0615, 0.0032), (0.062, 0.0010))
    for y, r in prof:
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * k / n_seg), y, 0.070 + r * math.sin(2.0 * math.pi * k / n_seg))) for k in range(n_seg)])
    for i in range(len(rings) - 1):
        for k in range(n_seg):
            kn = (k + 1) % n_seg; bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    n2_cap = _finish_mesh("Taser_N2_Capsule", bm, mats["nitrogen_steel"], col, parent=taser_root)

    bm_pin = bmesh.new()
    bmesh.ops.create_cone(bm_pin, cap_ends=True, cap_tris=False, segments=20, radius1=0.0020, radius2=0.0005, depth=0.010, matrix=Matrix.Translation((0.0, 0.0685, 0.070)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    pin = _finish_mesh("Taser_N2_FiringPin", bm_pin, mats["dart_steel"], col, parent=taser_root)
    for f, dy in ((1, 0.0), (134, 0.0), (138, -0.0045), (144, -0.0035), (200, -0.0035), (C.TOTAL_FRAMES, -0.0035)):
        pin.location = (0.0, dy, 0.0); pin.keyframe_insert("location", frame=f)

    spools = []
    for tag, zc in (("Upper", 0.084), ("Lower", 0.056)):
        bm_s = bmesh.new()
        bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=24, radius1=0.0055, radius2=0.0055, depth=0.018, matrix=Matrix.Translation((0.002, 0.051, zc)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
        spools.append(_finish_mesh(f"Taser_WireSpool_{tag}", bm_s, mats["copper_wire"], col, parent=taser_root))

    doors = _build_recessed_blast_doors(taser_root, col, mats)
    afids = []
    afid_specs = ((-0.020, 0.22, 0.068), (0.018, 0.28, 0.042), (-0.014, 0.34, -0.054), (0.022, 0.25, -0.072), (-0.025, 0.19, 0.016), (0.012, 0.31, 0.088), (-0.016, 0.26, -0.022), (0.024, 0.38, 0.028), (-0.010, 0.17, -0.064), (0.015, 0.29, -0.086))
    for idx, (vx, vy, vz) in enumerate(afid_specs):
        bm_af = bmesh.new(); bmesh.ops.create_cube(bm_af, size=1.0, matrix=Matrix.Diagonal((0.0036, 0.0024, 0.0004, 1.0)))
        af = _finish_mesh(f"Taser_AFID_{idx:02d}", bm_af, mats["afid_confetti"], col, parent=taser_root, smooth=False, shadow=False)
        for f in (143, 144, 155, 165, 185, 215, 240):
            u = C.clamp((f - 144.0) / 72.0, 0.0, 1.0)
            af.location = (vx * u * 1.4, 0.095 + vy * u * 1.5, 0.070 + vz * u * 1.3 - 0.05 * u * u)
            af.rotation_euler = Euler((u * (5.0 + idx), u * (3.5 + idx * 0.7), u * (4.2 - idx * 0.5)), "XYZ")
            af.keyframe_insert("location", frame=f); af.keyframe_insert("rotation_euler", frame=f)
        SA.keyframe_visibility(af, [(144, 238)], total_frames=C.TOTAL_FRAMES); afids.append(af)
    return {"n2_capsule": n2_cap, "firing_pin": pin, "spools": spools, "blast_doors": doors, "afids": afids}


def _build_grip_brand_and_cnc_clamp(taser_root: Any, col: Any, mats: dict[str, Any]) -> tuple[Any, Any, Any]:
    curve = bpy.data.curves.new("Taser_Brand_Stencil_Curve", "FONT")
    curve.body, curve.size, curve.extrude, curve.bevel_depth = C.BRAND_MARK, 0.0056, 0.00075, 0.00008
    curve.align_x, curve.align_y, curve.space_character, curve.space_word = "CENTER", "CENTER", 1.15, 1.38
    curve.materials.append(mats["stencil_brand"])
    brand = bpy.data.objects.new("Taser_Brand_Stencil", curve)
    brand.parent, brand.visible_shadow = taser_root, False
    brand.location = tuple(C.BRAND_POS[i] - C.TASER_BASE_POS[i] for i in range(3))
    brand.rotation_euler = Euler((math.pi * 0.5, 0.0, -math.pi * 0.5), "XYZ")
    col.objects.link(brand)

    bm_g = bmesh.new()
    for sx in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((sx * 0.0196, -0.068, 0.036)) @ Matrix.Rotation(math.radians(-11.0), 4, "X") @ Matrix.Diagonal((0.0028, 0.032, 0.044, 1.0)))
        for ri in range(4):
            bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((sx * 0.0211, -0.068 + ri * 0.0014, 0.024 + ri * 0.008)) @ Matrix.Diagonal((0.0009, 0.025, 0.0026, 1.0)))
    bmesh.ops.create_cube(bm_g, size=1.0, matrix=Matrix.Translation((-0.0208, -0.064, 0.066)) @ Matrix.Diagonal((0.0026, 0.011, 0.005, 1.0)))
    bmesh.ops.bevel(bm_g, geom=list(bm_g.edges), offset=0.0004, segments=2, affect="EDGES")
    grip = _finish_mesh("Taser_Rubber_GripPanels", bm_g, mats["taser_black"], col, parent=taser_root, smooth=False)

    bm_c = bmesh.new()
    bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.0, -0.064, -0.012)) @ Matrix.Diagonal((0.056, 0.066, 0.022, 1.0)))
    for sx in (-1.0, 1.0):
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((sx * 0.0245, -0.064, 0.006)) @ Matrix.Diagonal((0.009, 0.054, 0.024, 1.0)))
    bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.0, -0.064, -0.640)) @ Matrix.Diagonal((0.024, 0.030, 1.240, 1.0)))
    for zc in (-0.034, -0.140, -1.245):
        bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation((0.0, -0.064, zc)) @ Matrix.Diagonal((0.036, 0.042, 0.018, 1.0)))
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=32, radius1=0.16, radius2=0.145, depth=0.022, matrix=Matrix.Translation((0.0, -0.064, -1.269)))
    bmesh.ops.bevel(bm_c, geom=list(bm_c.edges), offset=0.0014, segments=2, affect="EDGES")
    res_k = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=24, radius1=0.0095, radius2=0.0095, depth=0.014, matrix=Matrix.Translation((-0.035, -0.064, 0.006)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    res_s = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=16, radius1=0.0038, radius2=0.0038, depth=0.018, matrix=Matrix.Translation((-0.026, -0.064, 0.006)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    for f in bm_c.faces: f.material_index = 0
    for grp in (res_k["verts"], res_s["verts"]):
        for v in grp:
            for f in v.link_faces: f.material_index = 1
    stand = _finish_mesh("Taser_CNC_Test_Mount", bm_c, [mats["taser_clamp"], mats["dart_steel"]], col, parent=taser_root, smooth=False)
    return brand, grip, stand


def _build_barbed_dart(name: str, col: Any, mats: dict[str, Any]) -> Any:
    bm, n_seg, rings = bmesh.new(), 24, []
    prof = ((-0.020, 0.0014, 1), (-0.0185, 0.0028, 1), (-0.0145, 0.0028, 1), (-0.0135, 0.0026, 0), (-0.002, 0.0026, 0), (0.002, 0.0011, 0), (0.011, 0.0010, 0), (0.0125, 0.0016, 0), (0.016, 0.0002, 0))
    for y, r, _ in prof:
        rings.append([bm.verts.new((r * math.cos(2.0 * math.pi * k / n_seg), y, r * math.sin(2.0 * math.pi * k / n_seg))) for k in range(n_seg)])
    for i in range(len(rings) - 1):
        mi = prof[i][2]
        for k in range(n_seg):
            kn = (k + 1) % n_seg; bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k])).material_index = mi
    bm.faces.new(list(reversed(rings[0]))).material_index = 1; bm.faces.new(rings[-1]).material_index = 0
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=0.0014, radius2=0.0002, depth=0.0045, matrix=Matrix.Translation((0.0, 0.0115, 0.0014)) @ Matrix.Rotation(math.radians(-62.0), 4, "X"))
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = 0
    return _finish_mesh(name, bm, [mats["dart_steel"], mats["copper_wire"]], col)


def _animate_darts_and_wires(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    dart_u, dart_l = _build_barbed_dart("Taser_Dart_Upper", col, mats), _build_barbed_dart("Taser_Dart_Lower", col, mats)
    kfs = SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((142, 180), (414, 428), (1484, 1618)))
    for key, obj, pitch_base in (("upper", dart_u, 0.0), ("lower", dart_l, -math.radians(C.DART_SPREAD_DEG))):
        for f in kfs:
            ff = float(f); tip = -math.radians(C.dummy_tip_angle_deg(ff)) if ff > 420.0 else 0.0
            obj.location = C.dart_poses(ff)[key]; obj.rotation_euler = Euler((pitch_base + tip, 0.0, 0.0), "XYZ")
            obj.keyframe_insert("location", frame=f); obj.keyframe_insert("rotation_euler", frame=f)
        SA.set_fcurve_interp(obj, interp="LINEAR", data_paths=("location", "rotation_euler"))
        SA.keyframe_visibility(obj, [(1, 1174), (1376, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)

    wires, n_pts = {}, 16
    wire_kfs = [f for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=8, dense_windows=((144, 184), (414, 420))) if f <= 420]
    for key, z_off, phase in (("upper", 0.014, 0.0), ("lower", -0.014, 1.7)):
        cu = bpy.data.curves.new(f"Taser_Wire_{key}_Curve", "CURVE")
        cu.dimensions, cu.resolution_u, cu.bevel_depth, cu.bevel_resolution = "3D", 10, 0.00072, 4
        cu.materials.append(mats["copper_wire"])
        sp = cu.splines.new("NURBS"); sp.points.add(n_pts - 1); sp.use_endpoint_u, sp.order_u = True, 4
        wobj = bpy.data.objects.new(f"Taser_Wire_{key.capitalize()}", cu); wobj.visible_shadow = True; col.objects.link(wobj)
        p0 = Vector((0.0, 0.060, C.MUZZLE_Z + z_off))
        for f in wire_kfs:
            ff = float(f); dp = Vector(C.dart_poses(ff)[key])
            p1 = dp + Vector((0.0, -0.018, 0.0))
            sag = C.wire_sag_m(ff); whip = 0.005 * math.sin(ff * 0.24 + phase) if 145.0 <= ff <= 420.0 else 0.0
            for i in range(n_pts):
                u = float(i) / float(n_pts - 1); pt, arc = p0.lerp(p1, u), 4.0 * u * (1.0 - u)
                pt.z -= sag * arc
                pt.x += whip * math.sin(u * math.pi * 2.0 + phase) * arc
                sp.points[i].co = (pt.x, pt.y, pt.z, 1.0); sp.points[i].keyframe_insert("co", frame=f)
        SA.keyframe_visibility(wobj, [(C.EV["darts_launch"], 1174), (1376, C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
        wires[key] = wobj
    return {"dart_upper": dart_u, "dart_lower": dart_l, "wires": wires}


def weld_probes_to_chest(dev_info: dict[str, Any], actor_info: dict[str, Any]) -> dict[str, Any]:
    """Weld upper/lower darts & wires flush to deformed chest bones (0836/1076 anterior pec clearance & 1595 fist clearance)."""
    scene, arm, shirt = bpy.context.scene, actor_info["armature"], actor_info["jacket"]
    pb_u = arm.pose.bones.get("DEF-spine.003") or arm.pose.bones.get("chest")
    pb_l = arm.pose.bones.get("DEF-spine.002") or arm.pose.bones.get("DEF-spine.001")
    if pb_u is None or pb_l is None:
        return {}
    scene.frame_set(495); bpy.context.view_layer.update()
    ev = shirt.evaluated_get(bpy.context.evaluated_depsgraph_get()); me, mw_s = ev.to_mesh(), ev.matrix_world
    w_pts = [mw_s @ v.co for v in me.vertices]; ev.to_mesh_clear()
    def _snap(tgt: tuple[float, float, float]) -> Vector:
        tv = Vector(tgt)
        cands = [p for p in w_pts if abs(p.x - tv.x) < 0.032 and abs(p.z - tv.z) < 0.032 and p.y < 2.38]
        return min(cands, key=lambda p: (p.x - tv.x) ** 2 + (p.z - tv.z) ** 2) if cands else tv
    p_u0, p_l0 = _snap(C.DART_UPPER_HIT), _snap(C.DART_LOWER_HIT)
    off_u = (arm.matrix_world @ pb_u.matrix).inverted() @ p_u0
    off_l = (arm.matrix_world @ pb_l.matrix).inverted() @ p_l0

    kfs = sorted({495, 836, 1076, 1566, 1595} | {f for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=6, dense_windows=((420, 428), (744, 816), (1484, 1618))) if f >= 421})
    wkfs = {495, 836, 1076, 1566, 1595} | {f for f in SA.collect_adaptive_keyframes(C.TOTAL_FRAMES, hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES, base_step=8, dense_windows=((420, 428), (744, 816), (1486, 1600))) if f >= 421}
    du, dl, wires = dev_info["dart_upper"], dev_info["dart_lower"], dev_info["wires"]
    p0_u, p0_l = Vector((0.0, 0.060, C.MUZZLE_Z + 0.014)), Vector((0.0, 0.060, C.MUZZLE_Z - 0.014))
    for f in kfs:
        scene.frame_set(f); bpy.context.view_layer.update()
        ff = float(f)
        xr = C.xray_opacity(ff)
        xr_dy = 0.014 * xr
        wu = (arm.matrix_world @ pb_u.matrix @ off_u) + Vector((0.0, xr_dy, 0.0))
        wl = (arm.matrix_world @ pb_l.matrix @ off_l) + Vector((0.0, xr_dy * 0.90, 0.0))
        du.location, dl.location = wu, wl
        du.keyframe_insert("location", frame=f); dl.keyframe_insert("location", frame=f)
        if f in wkfs:
            bpy.context.view_layer.update()
            sag, fall_b = C.wire_sag_m(ff), C.smoothstep(1480.0, 1560.0, ff)
            fer_u = du.matrix_world @ Vector((0.0, -0.019, 0.0))
            fer_l = dl.matrix_world @ Vector((0.0, -0.019, 0.0))
            for key, p0, p1, x_drape in (("upper", p0_u, fer_u, -0.018), ("lower", p0_l, fer_l, 0.016)):
                sp = wires[key].data.splines[0]; n_pts = len(sp.points)
                for i in range(n_pts):
                    u = float(i) / float(n_pts - 1); pt, arc = p0.lerp(p1, u), 4.0 * u * (1.0 - u)
                    near_body = (u ** 1.65) * ((1.0 - u) ** 0.65) * 4.2
                    # Anterior (-Y) bow on upper wire during X-ray beats (0836/1076) -> 0 medial pec/cartilage clipping!
                    if key == "upper" and xr > 0.01 and fall_b < 0.05:
                        ant_w = C.smoothstep(0.55, 0.88, u) * C.smoothstep(1.0, 0.93, u)
                        pt.y -= 0.026 * xr * ant_w
                        pt.z += 0.008 * xr * ant_w
                    # Beat 4 (1595): route wires cleanly MEDIAL of both fists (|X|<0.080) & +0.08m ABOVE max_fist_Z (0.659m)!
                    pt.x += x_drape * fall_b * near_body
                    pt.z += (-sag * arc * (1.0 - fall_b) + 0.185 * fall_b * near_body)
                    if fall_b > 0.20 and 0.48 <= u <= 0.94:
                        body_clr = C.smoothstep(0.48, 0.66, u) * C.smoothstep(0.95, 0.86, u)
                        pt.z = max(pt.z, C.lerp(pt.z, 0.840, fall_b * body_clr))
                    elif fall_b > 0.10 and u > 0.45:
                        pt.z = max(C.MAT_TOP_Z + 0.035, pt.z)
                    sp.points[i].co = (pt.x, pt.y, pt.z, 1.0); sp.points[i].keyframe_insert("co", frame=f)
    scene.frame_set(495); bpy.context.view_layer.update()
    inv_piv = actor_info["pivot_root"].matrix_world.inverted()
    return {"bone_upper": pb_u.name, "bone_lower": pb_l.name, "off_upper": off_u, "off_lower": off_l, "p_up_piv": inv_piv @ p_u0, "p_lo_piv": inv_piv @ p_l0}


def build_hero_taser_device(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Assemble V3 Taser CEW, CNC vice, trigger actuator, 3D recessed blast doors, crisp GOYAL S MO stencil & darts."""
    taser_root = bpy.data.objects.new("Hero_Taser_Root", None)
    taser_root.location, taser_root.rotation_mode = C.TASER_BASE_POS, "XYZ"
    col.objects.link(taser_root); local_roots["taser"] = taser_root
    parts = _import_taser_glb(col, taser_root, mats)
    cutter = _apply_cartridge_cutaway(parts, taser_root, col, mats)
    trigger_pivot, actuator = _animate_trigger_and_actuator(parts, taser_root, col, mats)
    bay = _build_internal_n2_bay(taser_root, col, mats)
    brand, grip, stand = _build_grip_brand_and_cnc_clamp(taser_root, col, mats)
    proj = _animate_darts_and_wires(col, mats)
    print(f"[Taser] Built V3 CEW ({len(parts)} meshes), 3D recessed blast doors, CNC vice, 10 AFIDs & '{C.BRAND_MARK}'.", flush=True)
    return {"root": taser_root, "parts": parts, "cutter": cutter, "trigger_pivot": trigger_pivot, "actuator": actuator, "brand": brand, "grip": grip, "stand": stand, **bay, **proj}
