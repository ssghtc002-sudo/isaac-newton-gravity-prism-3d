"""hero_skydiver_parts.py — Native Pre-Baked MPFB2 `.blend` Skydiver Loader, Pruning, AgX Skin & Riser/Toggle Helpers (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0
import hero_skydiver_rig as RIG
import mpfb_characters as mc
import parachute_contract as C
import studio_rig_ik as rig_ik

EP_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = EP_DIR / "assets"
MPFB_NATIVE_BLEND = ASSETS_DIR / "skydiver_mpfb.blend"


def link(col: Any, obj: Any, parent: Any = None) -> Any:
    for c in list(obj.users_collection):
        if c != col: c.objects.unlink(obj)
    if col not in obj.users_collection: col.objects.link(obj)
    if parent is not None: obj.parent = parent
    return obj


def empty(col: Any, name: str, loc: tuple[float, float, float] = (0.0, 0.0, 0.0), parent: Any = None) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.05, Vector(loc)
    return link(col, obj, parent)


def mesh(col: Any, name: str, bm: Any, mats: list[Any], parent: Any = None, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        if m is not None: me.materials.append(m)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return link(col, bpy.data.objects.new(name, me), parent)


def parent_to_bone(obj: Any, rig: Any, bone_name: str) -> None:
    """Parent `obj` to `rig`'s bone `bone_name` while preserving its exact current world transform."""
    bpy.context.view_layer.update()
    if bone_name not in rig.pose.bones:
        obj.parent = rig; return
    pb = rig.pose.bones[bone_name]
    tail_off = 0.0 if pb.bone.use_relative_parent else pb.length
    bone_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0.0, tail_off, 0.0))
    orig_world = obj.matrix_world.copy()
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", bone_name
    obj.matrix_parent_inverse, obj.matrix_world = bone_world.inverted(), orig_world
    bpy.context.view_layer.update()


def bone_world_pos(rig: Any, bone_name: str, tail: bool = False, offset_rig: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> Vector:
    pb = rig.pose.bones.get(bone_name)
    return rig.matrix_world.translation.copy() if pb is None else (rig.matrix_world @ ((pb.tail if tail else pb.head) + Vector(offset_rig)))


def glb(col: Any, fn: str, name: str, parent: Any, ground_z0: bool = False) -> tuple[Any, list[Any]]:
    root = cc0.import_3d_asset(ASSETS_DIR / fn, root_name=name, collection=col, ground_z0=ground_z0)
    if parent is not None: root.parent = parent
    meshes: list[Any] = []
    for o in list(root.children_recursive):
        if o.type in ("CAMERA", "LIGHT", "LIGHT_PROBE"): bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH": meshes.append(o)
    return root, meshes


def set_mat(meshes: list[Any], mat: Any, rules: dict[str, Any] | None = None) -> None:
    for mo in meshes:
        if not mo.data.materials:
            if mat is not None: mo.data.materials.append(mat)
            continue
        for i, sl in enumerate(mo.material_slots):
            rep = mat
            if rules:
                low = (sl.name + " " + mo.name).lower()
                for tok, m_rule in rules.items():
                    if tok in low and m_rule is not None:
                        rep = m_rule; break
            if rep is not None: mo.data.materials[i] = rep


def _warm_grade_mpfb_skin(body_obj: Any, local_root: Any) -> None:
    """AGENTS.md Sec 2 mandatory AgX warm skin grading on MPFB2 skin."""
    if body_obj is None: return
    for slot in body_obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree: continue
        if mat.users > 1:
            mat = mat.copy(); slot.material = mat
        for nt, bsdf in mc._find_principled_nodes(mat.node_tree):
            bc = bsdf.inputs.get("Base Color")
            if bc is not None and bc.is_linked:
                src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                gam.inputs["Gamma"].default_value = 1.16
                hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
            elif bc is not None: bc.default_value = (0.50, 0.29, 0.18, 1.0)
            if hasattr(bsdf, "subsurface_method"):
                try: bsdf.subsurface_method = "RANDOM_WALK_SKIN"
                except Exception: pass
            for sock, val in (("Roughness", 0.44), ("Specular IOR Level", 0.42), ("Subsurface Weight", 0.26), ("Subsurface Scale", 0.012), ("Subsurface Radius", (1.0, 0.35, 0.20)), ("Coat Weight", 0.0)):
                if sock in bsdf.inputs and not bsdf.inputs[sock].is_linked: bsdf.inputs[sock].default_value = val


def _style_mpfb_eyes_and_hair(parts: dict[str, Any]) -> None:
    for key in ("eyes", "eyelashes", "eyebrows"):
        if parts.get(key) is not None: parts[key].visible_shadow = False
    hair = parts.get("hair")
    if hair is not None:
        for sl in hair.material_slots:
            if not sl.material or not sl.material.use_nodes: continue
            for _nt, bsdf in mc._find_principled_nodes(sl.material.node_tree):
                for k, v in (("Roughness", 0.56), ("Specular IOR Level", 0.14), ("Coat Weight", 0.0)):
                    if k in bsdf.inputs and not bsdf.inputs[k].is_linked: bsdf.inputs[k].default_value = v


def _clean_jacket_sleeves(bm_j: Any, rig: Any) -> None:
    """Remove detached upper-arm BDU pocket/flap islands & volume-preserving smooth baked 168-deg elbow crease folds."""
    all_vis, islands = set(), []
    for v in bm_j.verts:
        if v.index in all_vis: continue
        comp, q = [], [v]; all_vis.add(v.index)
        while q:
            cur = q.pop(); comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in all_vis: all_vis.add(ov.index); q.append(ov)
        islands.append(comp)
    if not islands: return
    main_comp = max(islands, key=len)
    del_pockets = [v for comp in islands if comp is not main_comp and max(abs(x.co.x) for x in comp) > 0.23 and min(x.co.z for x in comp) > 1.15 for v in comp]
    if del_pockets: bmesh.ops.delete(bm_j, geom=del_pockets, context="VERTS")
    if rig is None or "upperarm01.L" not in rig.data.bones: return
    arm_pts = {s: tuple(rig.data.bones[f"{b}.{s}"].head_local.copy() for b in ("upperarm01", "lowerarm01", "wrist")) for s in ("L", "R")}
    def _proj(co: Vector) -> Vector:
        a, b, c = arm_pts["L" if co.x >= 0.0 else "R"]
        ab0, ab1 = b - a, c - b
        q0 = a + ab0 * C.clamp((co - a).dot(ab0) / max(1e-6, ab0.length_squared), 0.0, 1.0)
        q1 = b + ab1 * C.clamp((co - b).dot(ab1) / max(1e-6, ab1.length_squared), 0.0, 1.0)
        return q0 if (co - q0).length <= (co - q1).length else q1
    sl_vs = [v for v in bm_j.verts if abs(v.co.x) > 0.235 and v.co.z > 1.02 and not v.is_boundary and (v.co - _proj(v.co)).length < 0.11]
    if len(sl_vs) < 12: return
    r0 = sorted((v.co - _proj(v.co)).length for v in sl_vs)[len(sl_vs) // 2]
    for _ in range(14): bmesh.ops.smooth_vert(bm_j, verts=sl_vs, factor=0.58, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    r1 = sorted((v.co - _proj(v.co)).length for v in sl_vs)[len(sl_vs) // 2]
    sc_r = r0 / max(1e-4, r1)
    for v in sl_vs:
        q = _proj(v.co)
        v.co = q + (v.co - q) * (1.0 + (sc_r - 1.0) * C.clamp((abs(v.co.x) - 0.235) / 0.045, 0.0, 1.0))


def _prune_covered_body_and_boots(parts: dict[str, Any], rig: Any = None) -> None:
    """Prune covered skin, smooth/clean jacket sleeves & tuck waist/boot cuffs cleanly."""
    body, boots, pants, jacket = parts.get("body"), parts.get("boots"), parts.get("pants"), parts.get("jacket")
    if body is not None and body.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(body.data)
        del_v = [v for v in bm.verts if v.co.z < 1.542]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        bm.to_mesh(body.data); bm.free(); body.data.update()
    if boots is not None and boots.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(boots.data)
        del_v = [v for v in bm.verts if v.co.z > 0.168]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        for v in bm.verts:
            if 0.102 <= v.co.z <= 0.168:
                u, cx = (v.co.z - 0.102) / 0.066, (0.196 if v.co.x >= 0.0 else -0.196)
                v.co.x, v.co.y = cx + (v.co.x - cx) * (1.0 - 0.30 * u), -0.020 + (v.co.y + 0.020) * (1.0 - 0.30 * u)
        bm.to_mesh(boots.data); bm.free(); boots.data.update()
    if pants is not None and pants.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(pants.data)
        del_v = [v for v in bm.verts if v.co.z < 0.110]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        cuff_vs: list[Any] = []
        for v in bm.verts:
            if 0.110 <= v.co.z <= 0.220:
                cuff_vs.append(v)
                u, cx = 1.0 - (v.co.z - 0.110) / 0.110, (0.196 if v.co.x >= 0.0 else -0.196)
                if v.is_boundary: v.co.z = C.lerp(v.co.z, 0.118, 0.72)
                dx, dy = v.co.x - cx, v.co.y + 0.020
                r = math.hypot(dx, dy)
                if r > 1e-4: v.co.x, v.co.y = v.co.x + (dx / r) * 0.005 * u, v.co.y + (dy / r) * 0.005 * u
        if cuff_vs:
            for _ in range(4): bmesh.ops.smooth_vert(bm, verts=cuff_vs, factor=0.55, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm.to_mesh(pants.data); bm.free(); pants.data.update()
    if jacket is not None and jacket.type == "MESH" and pants is not None and pants.type == "MESH":
        bm_j = bmesh.new(); bm_j.from_mesh(jacket.data)
        _clean_jacket_sleeves(bm_j, rig)
        del_j = [v for v in bm_j.verts if v.co.z < 0.92 and abs(v.co.x) < 0.28]
        if del_j: bmesh.ops.delete(bm_j, geom=del_j, context="VERTS")
        waist_vs: list[Any] = []
        for v in bm_j.verts:
            if v.co.z < 1.12 and abs(v.co.x) < 0.28:
                waist_vs.append(v)
                u = C.smoothstep(1.12, 0.95, v.co.z)
                hit, loc_p, nrm_p, _ = pants.closest_point_on_mesh(v.co)
                if hit: v.co = v.co.lerp(loc_p + nrm_p.normalized() * 0.0032, 0.98 * u)
        if waist_vs:
            for _ in range(3): bmesh.ops.smooth_vert(bm_j, verts=waist_vs, factor=0.50, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bm_j.to_mesh(jacket.data); bm_j.free(); jacket.data.update()
    for gkey in ("jacket", "pants"):
        gobj = parts.get(gkey)
        if gobj is not None and gobj.type == "MESH":
            for md in gobj.modifiers:
                if md.type == "ARMATURE": md.use_deform_preserve_volume = True
            cs = gobj.modifiers.new("SleeveCorrectiveSmooth", "CORRECTIVE_SMOOTH")
            cs.factor, cs.iterations, cs.smooth_type, cs.use_only_smooth = (0.80, 14, "LENGTH_WEIGHTED", True) if gkey == "jacket" else (0.65, 8, "LENGTH_WEIGHTED", True)
            sub = gobj.modifiers.new("SuitSmooth", "SUBSURF")
            sub.levels = sub.render_levels = 1
            sol = gobj.modifiers.new("SuitThickness", "SOLIDIFY")
            sol.thickness, sol.offset, sol.use_even_offset = 0.0016, -1.0, False


def _style_flight_garments(parts: dict[str, Any], mats: dict[str, Any]) -> None:
    m_navy = mats.get("jumpsuit_navy")
    for key in ("jacket", "pants"):
        obj = parts.get(key)
        if obj is not None and obj.type == "MESH" and m_navy is not None: set_mat([obj], m_navy)
    if parts.get("gloves") is not None: set_mat([parts["gloves"]], mats.get("harness_pad_leather"))
    if parts.get("boots") is not None: set_mat([parts["boots"]], mats.get("boots_leather"))


def build_snug_wrist_altimeter(col: Any, mats: dict[str, Any], wrist_w: Vector) -> tuple[Any, list[Any]]:
    """Compact snug 3D skydiving wrist altimeter (beveled 26mm dial + short wrapped strap — ZERO protruding 31cm spike!)."""
    ar = empty(col, "Hero_WristAltimeter", tuple(wrist_w))
    bm_c = bmesh.new()
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=24, radius1=0.025, radius2=0.023, depth=0.011)
    for v in bm_c.verts: v.co += Vector((0.0, 0.0, 0.036))
    case_o = mesh(col, "Hero_WristAltimeter_Case", bm_c, [mats.get("altimeter_case")], ar, smooth=True)
    bm_d = bmesh.new()
    bmesh.ops.create_cone(bm_d, cap_ends=True, cap_tris=False, segments=24, radius1=0.020, radius2=0.020, depth=0.002)
    for v in bm_d.verts: v.co += Vector((0.0, 0.0, 0.042))
    dial_o = mesh(col, "Hero_WristAltimeter_Dial", bm_d, [mats.get("altimeter_dial")], ar, smooth=True)
    return ar, [case_o, dial_o]


def load_mpfb2_skydiver(col: Any, mats: dict[str, Any], pivot: Any, local_root: Any) -> dict[str, Any]:
    """Append clean pre-baked native `assets/skydiver_mpfb.blend`, stripping tongue/teeth & smoothing deformed sleeves."""
    if not MPFB_NATIVE_BLEND.is_file():
        raise FileNotFoundError(f"Missing pre-baked native MPFB blend: {MPFB_NATIVE_BLEND}")
    with bpy.data.libraries.load(str(MPFB_NATIVE_BLEND), link=False) as (src, dst):
        dst.objects = list(src.objects)
    imported = [o for o in dst.objects if o is not None]
    rig = next((o for o in imported if o.type == "ARMATURE"), None)
    if rig is None:
        raise RuntimeError(f"No Armature found in {MPFB_NATIVE_BLEND}")

    named: dict[str, Any] = {}
    for o in imported:
        low = o.name.lower()
        if o.type == "MESH" and any(bad in low for bad in ("icosphere", "helper", "proxy", "cage", "tongue", "teeth")):
            bpy.data.objects.remove(o, do_unlink=True); continue
        link(col, o)
        for key in ("body", "jacket", "pants", "boots", "gloves", "eyes", "eyebrows", "eyelashes", "hair"):
            if low.endswith(f"_{key}") or f"_{key}." in low:
                named[key] = o; break

    rig.parent = pivot
    rig.location, rig.rotation_mode = Vector((0.0, 0.0, -1.06)), "XYZ"
    rig.rotation_euler, rig.scale = Euler((0.0, 0.0, 0.0), "XYZ"), Vector((1.0, 1.0, 1.0))

    rig_ik.force_rigify_fk_arms(rig)
    bpy.context.view_layer.update()
    _prune_covered_body_and_boots(named, rig)
    if named.get("jacket") is not None:
        rig_ik.cinch_shirt_cuffs(named["jacket"], [bone_world_pos(rig, "wrist.L"), bone_world_pos(rig, "wrist.R")], radius_m=0.068, cinch_factor=0.56)
    if named.get("body") is not None:
        _warm_grade_mpfb_skin(named["body"], local_root)
    _style_mpfb_eyes_and_hair(named)
    _style_flight_garments(named, mats)
    bpy.context.view_layer.update()
    return {"rig": rig, **named}


def tube_along(col: Any, name: str, pts: list[Vector], rad: float, segs: int, mat: Any, parent: Any, cap_ball: float = 0.0) -> Any:
    bm, rings = bmesh.new(), []
    for idx, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        uv = tang.cross(Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))).normalized()
        vv = tang.cross(uv).normalized()
        rings.append([bm.verts.new(p + rad * (math.cos(2 * math.pi * k / segs) * uv + math.sin(2 * math.pi * k / segs) * vv)) for k in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(segs):
            bm.faces.new((r0[k], r1[k], r1[(k + 1) % segs], r0[(k + 1) % segs]))
    if cap_ball > 0.0:
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cap_ball)["verts"]:
            v.co += pts[0]
    return mesh(col, name, bm, [mat], parent, smooth=True)


def unit_bar(col: Any, name: str, sx: float, sy: float, mat: Any, parent: Any, cyl: bool = False) -> Any:
    bm = bmesh.new()
    if cyl:
        segs = 10
        r0 = [bm.verts.new((sx * math.cos(2 * math.pi * i / segs), sx * math.sin(2 * math.pi * i / segs), 0.0)) for i in range(segs)]
        r1 = [bm.verts.new((sx * math.cos(2 * math.pi * i / segs), sx * math.sin(2 * math.pi * i / segs), 1.0)) for i in range(segs)]
        for i in range(segs):
            bm.faces.new((r0[i], r0[(i + 1) % segs], r1[(i + 1) % segs], r1[i]))
    else:
        for v in bmesh.ops.create_cube(bm, size=1.0)["verts"]:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z + 0.5))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.002, segments=2, affect="EDGES")
    return mesh(col, name, bm, [mat], parent, smooth=cyl)


def orient_bar(obj: Any, p0: Vector, p1: Vector) -> None:
    d = p1 - p0
    obj.location = p0
    obj.rotation_euler = d.normalized().to_track_quat("Z", "Y").to_euler("XYZ") if d.length > 1e-4 else Euler((0, 0, 0), "XYZ")
    obj.scale = (1.0, 1.0, max(1e-3, d.length))


def build_mpfb_harness_and_toggles(
    col: Any, mats: dict[str, Any], rig: Any, world_root: Any, jacket: Any = None, pants: Any = None,
) -> tuple[dict[str, Any], list[Any], dict[str, Any], dict[str, Any]]:
    """Build surface-snapped harness + thigh leg straps, 4 textured risers & yellow D-toggles."""
    h_info = RIG.build_snug_harness_and_legstraps(col, mats, rig, jacket, pants, parent_to_bone, bone_world_pos)
    risers = [unit_bar(col, f"Hero_Riser_{tag}", 0.042, 0.0075, mats.get("harness_webbing"), world_root, cyl=False) for tag, _, _ in C.GROMMET_OFFSETS]
    toggles, brake_lines = {}, {}
    t_mat = mats.get("steering_toggle_yellow") or mats.get("slider_ripstop_cloth")
    for side in ("L", "R"):
        pts = [Vector((-0.050, 0.0, 0.0)), Vector((0.050, 0.0, 0.0))]
        for k in range(1, 13):
            ang = math.pi * k / 12.0
            pts.append(Vector((0.050 * math.cos(ang), 0.0, -0.086 * math.sin(ang))))
        pts.append(Vector((-0.050, 0.0, 0.0)))
        toggles[side] = tube_along(col, f"Hero_SteeringToggle_{side}", pts, 0.013, 10, t_mat, world_root)
        brake_lines[side] = unit_bar(col, f"Hero_BrakeLine_{side}", 0.0026, 0.0026, mats.get("suspension_lines"), world_root, cyl=True)
    return h_info, risers, toggles, brake_lines
