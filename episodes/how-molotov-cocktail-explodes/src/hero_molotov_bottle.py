"""hero_molotov_bottle.py — Proving-Yard Launcher, Hero Bottle, Cutaway, Folded Terry Rag, Layered Flame & O2 (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import molotov_contract as C
import molotov_materials as MM
import studio_animation as SA

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
Vec3 = tuple[float, float, float]


def set_val_node(mat: Any, node_name: str, value: float, frame: int | None = None) -> None:
    if mat is None or not mat.use_nodes or mat.node_tree is None: return
    nd = mat.node_tree.nodes.get(node_name)
    if nd is not None and nd.type == "VALUE":
        nd.outputs[0].default_value = float(value)
        if frame is not None: nd.outputs[0].keyframe_insert("default_value", frame=int(frame))


def _make_box(col: Any, name: str, loc: Vec3, dims: Vec3, mat: Any, bevel: float = 0.005, parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((dims[0], dims[1], dims[2], 1.0)))
    if bevel > 0.0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = False
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent = Vector(loc), parent; col.objects.link(obj)
    return obj


def _make_cyl(col: Any, name: str, loc: Vec3, rad: float, depth: float, mat: Any, segs: int = 32, rot_deg: Vec3 = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    mesh = bpy.data.meshes.new(name)
    if mat is not None: mesh.materials.append(mat)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=depth)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and len(e.link_faces) == 2], offset=min(0.002, rad * 0.12), segments=2, affect="EDGES", clamp_overlap=True)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location, obj.parent, obj.rotation_euler = Vector(loc), parent, Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    col.objects.link(obj)
    return obj


def _make_hose(col: Any, name: str, pts: tuple[Vec3, ...], rad: float, mat: Any, parent: Any) -> Any:
    bm, segs, rings_v = bmesh.new(), 10, []
    for i, pt in enumerate(pts):
        p = Vector(pt)
        t = (Vector(pts[min(len(pts) - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        u = t.cross(Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else Vector((0.0, 1.0, 0.0))).normalized()
        v = t.cross(u).normalized()
        rings_v.append([bm.verts.new(p + rad * (math.cos(2.0 * math.pi * s / segs) * u + math.sin(2.0 * math.pi * s / segs) * v)) for s in range(segs)])
    for i in range(len(rings_v) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings_v[i][s], rings_v[i][sn], rings_v[i + 1][sn], rings_v[i + 1][s]))
    return _finish_bm(col, name, bm, mat, parent, smooth=True)


def _build_launch_pedestal(col: Any, mats: dict[str, Any]) -> dict[str, Any]:
    root = bpy.data.objects.new("Hero_Launcher_Root", None)
    root.empty_display_type, root.empty_display_size = "PLAIN_AXES", 0.12
    col.objects.link(root)
    st, mach, haz = mats["launcher_steel"], mats["launcher_machined"], mats["hazard_paint"]
    base = _make_box(col, "Hero_Launcher_Base", (0.0, 0.0, 0.0205), (0.48, 0.44, 0.036), st, 0.006, root)
    for idx, (bx, by) in enumerate(((-0.19, -0.17), (0.19, -0.17), (-0.19, 0.17), (0.19, 0.17))):
        _make_cyl(col, f"Hero_Launcher_Bolt_{idx}", (bx, by, 0.044), 0.012, 0.016, mach, 6, parent=root)
    _make_box(col, "Hero_Launcher_Column", (-0.03, 0.02, 0.51), (0.16, 0.15, 0.94), st, 0.008, root)
    for side, sy in (("L", -0.09), ("R", 0.09)):
        _make_box(col, f"Hero_Launcher_Gusset_{side}", (-0.03, sy, 0.22), (0.28, 0.024, 0.36), st, 0.004, root)
    _make_box(col, "Hero_Launcher_Yoke", (-0.02, 0.02, 1.02), (0.22, 0.20, 0.11), st, 0.008, root)
    _make_cyl(col, "Hero_Launcher_Pneumatic_Cyl", (-0.11, 0.05, 0.72), 0.032, 0.42, st, 24, (0.0, 14.0, 0.0), root)
    for ci, cz in enumerate((0.58, 0.84)):
        _make_cyl(col, f"Hero_Launcher_Cyl_Collar_{ci}", (-0.11 + 0.24 * (cz - 0.72), 0.05, cz), 0.039, 0.024, mach, 24, (0.0, 14.0, 0.0), root)
    _make_cyl(col, "Hero_Launcher_Piston_Rod", (-0.06, 0.05, 0.96), 0.013, 0.24, mach, 20, (0.0, 14.0, 0.0), root)
    _make_hose(col, "Hero_Launcher_Pneumatic_Hose", (
        (-0.14, 0.06, 0.56), (-0.19, 0.08, 0.68), (-0.17, 0.09, 0.84), (-0.10, 0.08, 0.96), (-0.04, 0.06, 1.03),
    ), 0.0085, haz, root)

    arm_pivot = bpy.data.objects.new("Hero_Launcher_Arm_Pivot", None)
    arm_pivot.empty_display_type, arm_pivot.empty_display_size = "PLAIN_AXES", 0.08
    arm_pivot.location, arm_pivot.parent = Vector((0.0, 0.0, 1.02)), root
    col.objects.link(arm_pivot)
    _make_cyl(col, "Hero_Launcher_Axle", (0.0, 0.0, 0.0), 0.022, 0.24, mach, 24, (90.0, 0.0, 0.0), arm_pivot)
    # Detailed dark gunmetal strut: twin chamfered rails + recessed web + 3 lightening-slot pockets + collar bands + hex bolts
    _make_box(col, "Hero_Launcher_Arm_Strut", (0.0, 0.060, 0.145), (0.052, 0.022, 0.285), st, 0.004, arm_pivot)
    for sgn, sx in (("L", -0.028), ("R", 0.028)):
        _make_box(col, f"Hero_Launcher_Rail_{sgn}", (sx, 0.054, 0.148), (0.016, 0.038, 0.288), st, 0.0035, arm_pivot)
    for zi, sz in enumerate((0.068, 0.145, 0.222)):
        _make_box(col, f"Hero_Launcher_Slot_Rib_{zi}", (0.0, 0.046, sz), (0.042, 0.010, 0.016), st, 0.002, arm_pivot)
        for bx in (-0.028, 0.028):
            _make_cyl(col, f"Hero_Launcher_Rail_Bolt_{zi}_{'L' if bx < 0 else 'R'}", (bx, 0.034, sz), 0.0048, 0.009, mach, 6, (90.0, 0.0, 0.0), arm_pivot)
    for bi, bz in enumerate((0.106, 0.184, 0.264)):
        _make_box(col, f"Hero_Launcher_Collar_Band_{bi}", (0.0, 0.055, bz), (0.078, 0.044, 0.014), st, 0.0025, arm_pivot)
    cradle = _make_cyl(col, "Hero_Launcher_Cradle_Plate", (0.0, 0.0, 0.290), 0.048, 0.016, st, 48, parent=arm_pivot)
    grips = [
        _make_box(col, "Hero_Launcher_Grip_Back", (0.0, 0.046, 0.326), (0.056, 0.014, 0.068), st, 0.003, arm_pivot),
        _make_box(col, "Hero_Launcher_Grip_Left", (-0.044, 0.012, 0.318), (0.012, 0.036, 0.044), st, 0.0025, arm_pivot),
        _make_box(col, "Hero_Launcher_Grip_Right", (0.044, 0.012, 0.318), (0.012, 0.036, 0.044), st, 0.0025, arm_pivot),
    ]
    _make_box(col, "Hero_Launcher_Clamp_Bridge_L", (-0.028, 0.036, 0.318), (0.038, 0.012, 0.024), st, 0.002, arm_pivot)
    _make_box(col, "Hero_Launcher_Clamp_Bridge_R", (0.028, 0.036, 0.318), (0.038, 0.012, 0.024), st, 0.002, arm_pivot)
    for tag, bx in (("L", -0.052), ("R", 0.052)):
        _make_cyl(col, f"Hero_Launcher_Clamp_Bolt_{tag}", (bx, 0.012, 0.318), 0.0055, 0.012, mach, 6, (0.0, 90.0, 0.0), arm_pivot)

    for f in sorted(set(list(range(1, C.TOTAL_FRAMES + 1, 10)) + list(range(805, 860)) + [1, C.TOTAL_FRAMES])):
        arm_pivot.rotation_euler = Euler((0.0, math.radians(C.bottle_kinematics_at(float(f))["arm_deg"]), 0.0), "XYZ")
        arm_pivot.keyframe_insert("rotation_euler", frame=f)
    SA.set_fcurve_interp(arm_pivot, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {"root": root, "base": base, "arm_pivot": arm_pivot, "cradle": cradle, "grips": grips}


def _import_hero_bottle(col: Any, mats: dict[str, Any], bottle_root: Any) -> dict[str, Any]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS_DIR / "molotov_bottle.glb"))
    glass_obj = fuel_obj = None
    for obj in [o for o in bpy.data.objects if o not in before]:
        for c in list(obj.users_collection): c.objects.unlink(obj)
        col.objects.link(obj)
        if obj.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"):
            bpy.data.objects.remove(obj, do_unlink=True); continue
        if obj.parent is None: obj.parent = bottle_root
        if obj.type == "MESH":
            low = obj.name.lower()
            if "fuel" in low or "liquid" in low: fuel_obj = obj
            elif "glass" in low or "bottle" in low: glass_obj = obj

    if glass_obj is not None:
        glass_obj.name = "Hero_Molotov_Glass"
        if glass_obj.data.materials: glass_obj.data.materials[0] = mats["bottle_glass"]
        else: glass_obj.data.materials.append(mats["bottle_glass"])
        for poly in glass_obj.data.polygons: poly.use_smooth = True
        sub = glass_obj.modifiers.new("Bottle_Smooth_Subsurf", "SUBSURF"); sub.levels, sub.render_levels = 1, 1
        sol = glass_obj.modifiers.new("Bottle_Wall_Solidify", "SOLIDIFY"); sol.thickness, sol.offset = 0.0026, -1.0
        bev = glass_obj.modifiers.new("Bottle_Rim_Bevel", "BEVEL"); bev.width, bev.segments = 0.0005, 2

    if fuel_obj is not None:
        fuel_obj.name = "Hero_Molotov_Fuel_Liquid"
        if fuel_obj.data.materials: fuel_obj.data.materials[0] = mats["gasoline_fuel"]
        else: fuel_obj.data.materials.append(mats["gasoline_fuel"])
        bm_f, segs_f = bmesh.new(), 48
        # Smooth continuous heel over punt + +0.5mm Cycles wetting overlap (ZERO air gap & ZERO lower 15% seam!)
        body_zs = (0.022, 0.032, 0.048, 0.072, 0.100, 0.128, 0.154, 0.172, 0.184, 0.1862)
        prof = (
            [(0.0140, 0.0120), (0.0148, 0.0220), (0.0166, 0.0286), (0.0190, 0.0316)]
            + [(z, C.bottle_inner_radius(z) + 0.0005) for z in body_zs]
            + [(0.1856, 0.0328), (0.1847, 0.0285), (0.1841, 0.0190), (0.1838, 0.0078)]
        )
        rf = [[bm_f.verts.new((r * math.cos(2.0 * math.pi * s / segs_f), r * math.sin(2.0 * math.pi * s / segs_f), z)) for s in range(segs_f)] for z, r in prof]
        for ri in range(len(rf) - 1):
            for si in range(segs_f):
                bm_f.faces.new((rf[ri][si], rf[ri][(si + 1) % segs_f], rf[ri + 1][(si + 1) % segs_f], rf[ri + 1][si]))
        bm_f.faces.new(rf[0][::-1]); bm_f.faces.new(rf[-1])
        for fc_f in bm_f.faces: fc_f.smooth = True
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        bm_f.to_mesh(fuel_obj.data); bm_f.free()
        fuel_obj.location, fuel_obj.scale, fuel_obj.rotation_euler = Vector((0.0, 0.0, 0.0)), (1.0, 1.0, 1.0), Euler((0.0, 0.0, 0.0), "XYZ")
        fuel_obj.shape_key_add(name="Basis", from_mix=False)
        sk_slosh = fuel_obj.shape_key_add(name="Slosh_Tilt", from_mix=False)
        sk_surge = fuel_obj.shape_key_add(name="Tumble_Surge", from_mix=False)
        sk_slosh.slider_min, sk_slosh.slider_max = -1.0, 1.0
        for v_pt, v_sg in zip(sk_slosh.data, sk_surge.data):
            if v_pt.co.z > 0.150:
                w = C.clamp((v_pt.co.z - 0.150) / 0.036, 0.0, 1.0)
                ang = math.atan2(v_pt.co.y, v_pt.co.x)
                dz_t = w * (v_pt.co.x * 0.42 + 0.0022 * math.sin(ang * 2.0))
                v_pt.co.z = C.clamp(v_pt.co.z + dz_t, 0.140, 0.194)
                r_t, r_lim = math.hypot(v_pt.co.x, v_pt.co.y), C.bottle_inner_radius(v_pt.co.z) + 0.00045
                if r_t > r_lim: v_pt.co.x *= r_lim / r_t; v_pt.co.y *= r_lim / r_t
                dz_s = w * (0.011 * math.cos(ang - 0.4) + 0.005 * math.sin(ang * 3.0) + 0.004)
                v_sg.co.z = C.clamp(v_sg.co.z + dz_s, 0.140, 0.196)
                r_s, r_ls = math.hypot(v_sg.co.x, v_sg.co.y), C.bottle_inner_radius(v_sg.co.z) + 0.00045
                if r_s > r_ls: v_sg.co.x *= r_ls / r_s; v_sg.co.y *= r_ls / r_s
        for f in sorted(set(list(range(1, 834, 8)) + list(range(832, 874, 2)) + [873])):
            ts = C.tumble_slosh_state(float(f))
            sk_slosh.value, sk_surge.value = ts["tilt"], ts["surge"]
            sk_slosh.keyframe_insert("value", frame=f); sk_surge.keyframe_insert("value", frame=f)

    fc = bpy.data.curves.new("Hero_Brand_Emboss_Curve", type="FONT")
    fc.body, fc.size, fc.extrude, fc.bevel_depth = C.BRAND_MARK, 0.0090, 0.00072, 0.00024
    fc.align_x, fc.align_y, fc.space_character = "CENTER", "CENTER", 0.96
    emboss_piv = bpy.data.objects.new("Hero_Brand_Emboss_Pivot", None)
    emboss_piv.location, emboss_piv.parent, emboss_piv.hide_render, emboss_piv.hide_viewport = Vector(C.BRAND_BOTTLE_LOCAL), bottle_root, True, True
    col.objects.link(emboss_piv)
    emboss = bpy.data.objects.new("Hero_Brand_Emboss", fc)
    emboss.data.materials.append(mats["bottle_glass_emboss"])
    emboss.location, emboss.parent = Vector(C.BRAND_BOTTLE_LOCAL), bottle_root
    emboss.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), "XYZ")
    bend = emboss.modifiers.new("Wrap_Bottle_Cylinder", "SIMPLE_DEFORM")
    bend.deform_method, bend.deform_axis, bend.origin, bend.angle = "BEND", "Z", emboss_piv, math.radians(42.0)
    col.objects.link(emboss)

    xray_kfs = sorted(set([1, 185, 192, 195, 204, 210, 222, 300, 620, 795, 810, 822, 830, 873] + list(range(190, 226, 3)) + list(range(796, 825, 3))))
    for f in xray_kfs:
        xr = C.cutaway_and_headspace_state(float(f))["cutaway"]
        set_val_node(mats["bottle_glass"], "XRay_Amount", xr, frame=f)
        set_val_node(mats["bottle_glass_emboss"], "XRay_Fade", xr, frame=f)
    for f, gv in ((1, 0.04), (192, 0.05), (222, 0.12), (430, 0.10), (455, 0.36), (520, 0.14), (822, 0.04)):
        set_val_node(mats["gasoline_fuel"], "Fuel_Glow", gv, frame=f)
    return {"glass": glass_obj, "glass_cut": None, "fuel": fuel_obj, "emboss": emboss, "cutter": None}


from hero_molotov_wick import (
    build_cotton_wick_mesh, build_o2_diatomic_mesh, build_wick_flame_mesh, build_wick_soot_curl, finish_bm as _finish_bm,
)
_build_wick_soot_curl = build_wick_soot_curl


def _build_headspace_and_o2(col: Any, mats: dict[str, Any], bottle_root: Any) -> dict[str, Any]:
    """Soft swirling golden-amber vapor strictly clamped `< inner_glass_r - 2.3mm` + 20 3D sapphire O=O."""
    bm = bmesh.new()
    for ri_idx in range(12):
        ang0, r_base = ri_idx * (2.0 * math.pi / 12.0) + 0.15, 0.015 + 0.005 * (ri_idx % 3)
        z0, z1, width = 0.186 + 0.002 * (ri_idx % 2), 0.272 + 0.004 * (ri_idx % 3), 0.009 + 0.002 * (ri_idx % 2)
        prev_l = prev_r = None
        for k in range(16):
            u = k / 15.0
            z = C.lerp(z0, z1, u)
            r_cap = max(0.0022, C.bottle_inner_radius(z) - 0.0038)
            r_cur = min(r_cap, r_base * (1.0 - 0.55 * u))
            ang = ang0 + u * 3.4 + 0.30 * math.sin(u * 5.2 + ri_idx)
            cx, cy = r_cur * math.cos(ang), r_cur * math.sin(ang)
            hw = min(r_cap * 0.65, width * math.sin(math.pi * C.clamp(u * 0.90 + 0.05, 0.05, 0.95)))
            tx, ty = -math.sin(ang) * hw, math.cos(ang) * hw
            vl, vr = bm.verts.new((cx - tx, cy - ty, z)), bm.verts.new((cx + tx, cy + ty, z))
            if prev_l is not None: bm.faces.new((prev_l, prev_r, vr, vl))
            prev_l, prev_r = vl, vr
    for px, py, pz, rx, ry, rz in (
        (0.006, -0.005, 0.194, 0.014, 0.013, 0.012), (-0.006, 0.005, 0.196, 0.014, 0.013, 0.012),
        (0.000, -0.001, 0.204, 0.012, 0.012, 0.012), (0.001, 0.002, 0.216, 0.008, 0.008, 0.013),
        (-0.001, -0.001, 0.242, 0.0055, 0.0055, 0.015), (0.000, 0.001, 0.266, 0.0050, 0.0050, 0.012),
    ):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((rx, ry, rz, 1.0)))
    # Hard vertex clamp: guarantee 100% of headspace vapor stays strictly `< inner_glass_r - 2.3mm`!
    for v in bm.verts:
        r_lim = max(0.0018, C.bottle_inner_radius(v.co.z) - 0.0023)
        r_xy = math.hypot(v.co.x, v.co.y)
        if r_xy > r_lim:
            sc_v = r_lim / r_xy; v.co.x *= sc_v; v.co.y *= sc_v
    vapor_obj = _finish_bm(col, "VFX_Headspace_Vapor", bm, mats["headspace_vapor"], bottle_root, smooth=True)
    SA.keyframe_visibility(vapor_obj, ((194, 821),), total_frames=C.TOTAL_FRAMES)

    for f in range(192, 824, 6):
        t_s = f / float(C.FPS)
        ramp_early = C.smoothstep(215.0, 296.0, float(f))
        ramp_full = C.smoothstep(296.0, 440.0, float(f))
        fade_out = 1.0 - C.smoothstep(794.0, 822.0, float(f))
        v_dens = (C.lerp(0.10, 0.90, ramp_early) + 0.36 * ramp_full) * fade_out
        set_val_node(mats["headspace_vapor"], "Vapor_Density", v_dens, frame=f)
        set_val_node(mats["headspace_vapor"], "Vapor_Phase", t_s * 2.2, frame=f)
        set_val_node(mats["cotton_wick"], "Capillary_Rise", C.smoothstep(225.0, 480.0, float(f)) * fade_out, frame=f)
        set_val_node(mats["o2_molecule"], "O2_Pulse", C.lerp(1.15, 1.75, C.smoothstep(480.0, 660.0, float(f))) * fade_out, frame=f)

    o2_mesh, o2_objs = build_o2_diatomic_mesh(mats["o2_molecule"]), []
    kfs_o2 = sorted(set(list(range(194, 823, 8)) + [210, 300, 356, 396, 542, 684, 821]))
    for i in range(12):
        ob = bpy.data.objects.new(f"VFX_O2_Inner_{i:02d}", o2_mesh); ob.parent = bottle_root; col.objects.link(ob)
        SA.keyframe_visibility(ob, ((194, 465),), total_frames=C.TOTAL_FRAMES)
        a0, r0 = i * (2.0 * math.pi / 12.0) + 0.35, (0.015 if i < 7 else 0.0055)
        z0 = (0.195 + 0.0040 * i) if i < 7 else (0.228 + 0.0085 * (i - 7))
        for f in [k for k in kfs_o2 if k <= 465]:
            t_s, rep = f / float(C.FPS), C.cutaway_and_headspace_state(float(f))["o2_repel"]
            fade_in, crowd_out = C.smoothstep(194.0, 224.0, float(f)), 1.0 - C.smoothstep(365.0, 448.0, float(f))
            ang, z_cur = a0 + t_s * (1.2 + 0.18 * (i % 3)), z0 + 0.056 * rep + 0.004 * math.sin(t_s * 3.8 + i)
            r_cap = max(0.0032, C.bottle_inner_radius(z_cur) - 0.0046) if z_cur < 0.296 else 0.036
            r_cur = min(r_cap, r0 * (1.0 - 0.35 * rep) if z_cur < 0.296 else (0.018 + 0.024 * rep))
            ob.location, ob.rotation_euler = Vector((r_cur * math.cos(ang), r_cur * math.sin(ang), z_cur)), Euler((t_s * 2.1 + i, t_s * 1.7, ang), "XYZ")
            sc = max(0.01, fade_in * crowd_out * (1.05 - 0.10 * (i % 2))); ob.scale = (sc, sc, sc)
            for p in ("location", "rotation_euler", "scale"): ob.keyframe_insert(p, frame=f)
        o2_objs.append(ob)
    for i in range(8):
        ob = bpy.data.objects.new(f"VFX_O2_Air_{i:02d}", o2_mesh); ob.parent = bottle_root; col.objects.link(ob)
        SA.keyframe_visibility(ob, ((194, 821),), total_frames=C.TOTAL_FRAMES)
        a0, r_base, z_base = i * (2.0 * math.pi / 8.0) + 0.22, 0.030 + 0.008 * (i % 3), 0.312 + 0.013 * i
        for f in kfs_o2:
            t_s, draw_in = f / float(C.FPS), C.smoothstep(520.0, 680.0, float(f))
            vis_env = C.smoothstep(196.0, 232.0, float(f)) * (1.0 - C.smoothstep(794.0, 821.0, float(f)))
            ang = a0 + t_s * (1.55 + 0.22 * (i % 3))
            r_cur = C.lerp(r_base + 0.010, r_base - 0.004, draw_in) + 0.004 * math.sin(t_s * 4.2 + i)
            ob.location = Vector((r_cur * math.cos(ang), r_cur * math.sin(ang), z_base + 0.008 * math.cos(t_s * 3.1 + i * 1.3)))
            ob.rotation_euler = Euler((t_s * 2.4 + i, t_s * 1.9, ang), "XYZ")
            sc = max(0.01, vis_env * (1.05 + 0.14 * draw_in)); ob.scale = (sc, sc, sc)
            for p in ("location", "rotation_euler", "scale"): ob.keyframe_insert(p, frame=f)
        o2_objs.append(ob)
    return {"vapor": vapor_obj, "o2_molecules": o2_objs}


def build_hero_molotov_bottle(col: Any, mats: dict[str, Any], local_roots: dict[str, Any], lights: dict[str, Any]) -> dict[str, Any]:
    launcher, bottle_root = _build_launch_pedestal(col, mats), local_roots["bottle"]
    bottle_root.location = Vector(C.BOTTLE_HOLD_POS)
    parts = _import_hero_bottle(col, mats, bottle_root)
    wick_cloth_root = bpy.data.objects.new("Hero_Wick_Cloth_Root", None)
    wick_cloth_root.empty_display_type, wick_cloth_root.empty_display_size = "PLAIN_AXES", 0.04
    wick_cloth_root.location, wick_cloth_root.parent = Vector((0.0, 0.0, C.BOTTLE_H_M)), bottle_root
    col.objects.link(wick_cloth_root)
    MM.bind_material_coord_object(mats["cotton_wick"], wick_cloth_root, "Wick_Coord")
    wick_mesh = build_cotton_wick_mesh(col, "Hero_Cotton_Wick", mats["cotton_wick"], parent=wick_cloth_root)
    flame_root = local_roots["wick"]
    flame_obj = build_wick_flame_mesh(col, "VFX_Wick_Flame_Attached", mats["wick_flame"], parent=flame_root)
    soot_obj = _build_wick_soot_curl(col, "VFX_Wick_Soot_Curl", mats["wick_soot_curl"], parent=flame_root)
    headspace = _build_headspace_and_o2(col, mats, bottle_root)
    for ob in (parts["glass"], parts["emboss"], parts["fuel"], wick_mesh, flame_obj, soot_obj):
        if ob is not None: SA.keyframe_visibility(ob, ((1, 873),), total_frames=C.TOTAL_FRAMES)

    wick_light, throw_rim = lights.get("wick_practical"), lights.get("throw_rim")
    for f in sorted(set(list(range(1, 874, 4)) + list(range(808, 874)) + [1, 822, 834, 873])):
        bk, t_s = C.bottle_kinematics_at(float(f)), f / float(C.FPS)
        bottle_root.location, bottle_root.rotation_euler = Vector(bk["pos"]), Euler((0.0, math.radians(bk["pitch_deg"]), 0.0), "XYZ")
        bottle_root.keyframe_insert("location", frame=f); bottle_root.keyframe_insert("rotation_euler", frame=f)
        rad = math.radians(bk["pitch_deg"])
        fx, fz = bk["pos"][0] + 0.352 * math.sin(rad), bk["pos"][2] + 0.352 * math.cos(rad)
        sc = 1.0 + 0.07 * math.sin(t_s * 19.0) + 0.04 * math.cos(t_s * 31.0)
        in_flight = C.smoothstep(float(C.EV["bottle_toss"]), float(C.EV["bottle_toss"] + 6), float(f))
        trail_pitch = C.lerp(bk["pitch_deg"] * 0.22 + 3.5 * math.sin(t_s * 14.0), -64.0, in_flight)
        flame_root.location, flame_root.rotation_euler = Vector((fx, 0.0, fz)), Euler((0.0, math.radians(trail_pitch), 0.0), "XYZ")
        flame_root.scale = (sc, sc, C.lerp(1.0 + 0.11 * math.sin(t_s * 15.0 + 0.7), 1.55, in_flight))
        for prop in ("location", "rotation_euler", "scale"): flame_root.keyframe_insert(prop, frame=f)
        flk = 1.0 + 0.14 * math.sin(t_s * 23.0) + 0.08 * math.cos(t_s * 37.0)
        set_val_node(mats["wick_flame"], "Flame_Phase", t_s * 2.2, frame=f)
        set_val_node(mats["wick_soot_curl"], "Flame_Phase", t_s * 1.9, frame=f)
        set_val_node(mats["wick_flame"], "Flame_Gain", 1.02 * flk, frame=f)
        set_val_node(mats["cotton_wick"], "Wick_Glow", 2.1 * flk, frame=f)
        if wick_light is not None:
            wick_light.location, wick_light.data.energy = Vector((fx, -0.02, fz + 0.045)), C.lerp(28.0, 92.0, in_flight) * flk
            wick_light.keyframe_insert("location", frame=f); wick_light.data.keyframe_insert("energy", frame=f)
        if throw_rim is not None and f >= 826:
            bp = Vector(C.bottle_center_at(float(f)))
            throw_rim.location = Vector((bp.x - 0.55, 1.15, bp.z + 0.65))
            throw_rim.rotation_euler = (bp - throw_rim.location).to_track_quat("-Z", "Y").to_euler()
            throw_rim.data.energy = 420.0 * in_flight if f <= 872 else 0.0
            throw_rim.keyframe_insert("location", frame=f); throw_rim.keyframe_insert("rotation_euler", frame=f); throw_rim.data.keyframe_insert("energy", frame=f)

    SA.set_fcurve_interp(bottle_root, interp="BEZIER", handle_type="AUTO_CLAMPED")
    return {
        "launcher": launcher, "bottle_root": bottle_root, "glass": parts["glass"], "glass_cut": None,
        "fuel": parts["fuel"], "emboss": parts["emboss"], "cutter": None, "wick_cloth_root": wick_cloth_root,
        "wick_mesh": wick_mesh, "flame_root": flame_root, "flame_obj": flame_obj, "headspace": headspace,
    }
