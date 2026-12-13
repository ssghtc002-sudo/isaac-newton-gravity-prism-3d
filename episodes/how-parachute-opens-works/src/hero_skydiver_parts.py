"""hero_skydiver_parts.py — Native Pre-Baked MPFB2 `.blend` Skydiver Loader, Pruning, AgX Skin & Harness Helpers (<= 350 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any
import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
import cc0_assets as cc0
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
            elif bc is not None: bc.default_value = (0.50, 0.30, 0.21, 1.0)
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


def _prune_covered_body_and_boots(parts: dict[str, Any]) -> None:
    """Eliminate 100% of covered skin (`z < 1.54m`) & boot-calf poke-through inside pant cuffs + 2.5mm garment Solidify."""
    body, boots, pants = parts.get("body"), parts.get("boots"), parts.get("pants")
    if body is not None and body.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(body.data)
        del_v = [v for v in bm.verts if v.co.z < 1.542]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        bm.to_mesh(body.data); bm.free(); body.data.update()
    if boots is not None and boots.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(boots.data)
        del_v = [v for v in bm.verts if v.co.z > 0.124]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        for v in bm.verts:
            if 0.092 <= v.co.z <= 0.124:
                u, cx = (v.co.z - 0.092) / 0.032, (0.196 if v.co.x >= 0.0 else -0.196)
                v.co.x = cx + (v.co.x - cx) * (1.0 - 0.28 * u)
                v.co.y = -0.020 + (v.co.y + 0.020) * (1.0 - 0.28 * u)
        bm.to_mesh(boots.data); bm.free(); boots.data.update()
    if pants is not None and pants.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(pants.data)
        del_v = [v for v in bm.verts if v.co.z < 0.134]
        if del_v: bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        for v in bm.verts:
            if 0.134 <= v.co.z <= 0.198:
                u, cx = 1.0 - (v.co.z - 0.134) / 0.064, (0.196 if v.co.x >= 0.0 else -0.196)
                dx, dy = v.co.x - cx, v.co.y + 0.020
                r = math.hypot(dx, dy)
                if r > 1e-4:
                    v.co.x += (dx / r) * 0.014 * u; v.co.y += (dy / r) * 0.014 * u
        bm.to_mesh(pants.data); bm.free(); pants.data.update()
    for gkey in ("jacket", "pants"):
        gobj = parts.get(gkey)
        if gobj is not None and gobj.type == "MESH":
            sol = gobj.modifiers.new("SuitThickness", "SOLIDIFY")
            sol.thickness, sol.offset, sol.use_even_offset = 0.0018, 1.0, False


def _style_flight_garments(parts: dict[str, Any], mats: dict[str, Any]) -> None:
    """Assign sleek 2K PBR navy ripstop flightsuit (ZERO jagged per-polygon peach/orange blobs!)."""
    m_navy = mats.get("jumpsuit_navy")
    for key in ("jacket", "pants"):
        obj = parts.get(key)
        if obj is not None and obj.type == "MESH" and m_navy is not None:
            set_mat([obj], m_navy)
    if parts.get("gloves") is not None:
        set_mat([parts["gloves"]], mats.get("harness_pad_leather"))
    if parts.get("boots") is not None:
        set_mat([parts["boots"]], mats.get("boots_leather"))


def load_mpfb2_skydiver(col: Any, mats: dict[str, Any], pivot: Any, local_root: Any) -> dict[str, Any]:
    """Append clean pre-baked native `assets/skydiver_mpfb.blend` via `bpy.data.libraries.load` (ZERO runtime `mpfb`!)."""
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
        if o.type == "MESH" and any(bad in o.name.lower() for bad in ("icosphere", "helper", "proxy", "cage")):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        link(col, o)
        low = o.name.lower()
        for key in ("body", "jacket", "pants", "boots", "gloves", "eyes", "eyebrows", "eyelashes", "hair", "teeth", "tongue"):
            if low.endswith(f"_{key}") or f"_{key}." in low:
                named[key] = o
                break

    rig.parent = pivot
    rig.location, rig.rotation_mode = Vector((0.0, 0.0, -1.06)), "XYZ"
    rig.rotation_euler, rig.scale = Euler((0.0, 0.0, 0.0), "XYZ"), Vector((1.0, 1.0, 1.0))

    rig_ik.force_rigify_fk_arms(rig)
    _prune_covered_body_and_boots(named)
    if named.get("body") is not None:
        _warm_grade_mpfb_skin(named["body"], local_root)
    _style_mpfb_eyes_and_hair(named)
    _style_flight_garments(named, mats)
    bpy.context.view_layer.update()
    return {"rig": rig, **named}


def _load_bold_font() -> Any | None:
    for p in (EP_DIR / "subtitles" / "fonts" / "DejaVuSans-Bold.ttf", Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")):
        if p.is_file():
            try:
                return bpy.data.fonts.load(str(p), check_existing=True)
            except Exception:
                continue
    return None


def build_brand_patch(
    col: Any, name: str, text_str: str, loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float], mats: dict[str, Any], parent: Any, conform_target: Any = None,
) -> Any:
    """100% flush (`0.5mm` offset) dark charcoal Cordura woven brand patch conformed directly onto container back flap."""
    pr = empty(col, f"{name}_Root", loc, parent)
    pr.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), "XYZ")
    if conform_target is not None and parent is not None:
        bpy.context.view_layer.update()
        p0_w = parent.matrix_world @ Vector((loc[0], loc[1] + 0.40, loc[2]))
        p1_w = parent.matrix_world @ Vector((loc[0], loc[1] - 0.30, loc[2]))
        inv = conform_target.matrix_world.inverted()
        hit, hit_l, norm_l, _ = conform_target.ray_cast(inv @ p0_w, (inv.to_3x3() @ (p1_w - p0_w).normalized()).normalized())
        if hit:
            p_inv = parent.matrix_world.inverted()
            hit_p = p_inv @ (conform_target.matrix_world @ hit_l)
            z_ax = (p_inv.to_3x3() @ (conform_target.matrix_world.to_3x3() @ norm_l)).normalized()
            y_ax = z_ax.cross(Vector((-1.0, 0.0, 0.0))).normalized()
            x_ax = y_ax.cross(z_ax).normalized()
            pr.location, pr.rotation_euler = hit_p + z_ax * 0.0005, Matrix((x_ax, y_ax, z_ax)).transposed().to_euler("XYZ")

    for suffix, dims, z0, bev, mkey in (
        ("Border", (0.214, 0.070, 0.0024), 0.0010, 0.0008, "stencil_patch_border"),
        ("Backing", (0.204, 0.062, 0.0024), 0.0018, 0.0006, "stencil_patch_backing"),
    ):
        bm_p = bmesh.new()
        for v in bmesh.ops.create_cube(bm_p, size=1.0)["verts"]:
            v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], z0 + v.co.z * dims[2]))
        bmesh.ops.bevel(bm_p, geom=list(bm_p.edges), offset=bev, segments=2, affect="EDGES")
        mesh(col, f"{name}_{suffix}", bm_p, [mats.get(mkey)], pr, smooth=False)

    cv = bpy.data.curves.new(f"{name}_TxtCurve", type="FONT")
    bold_f = _load_bold_font()
    if bold_f is not None: cv.font = bold_f
    cv.body = text_str.replace(" // ", " //\n") if " // " in text_str else text_str
    cv.align_x, cv.align_y, cv.size, cv.space_line, cv.extrude, cv.bevel_depth = "CENTER", "CENTER", 0.024, 1.15, 0.0014, 0.0003
    if mats.get("stencil_brand_patch") is not None: cv.materials.append(mats["stencil_brand_patch"])
    to = bpy.data.objects.new(f"{name}_Text", cv)
    to.location = Vector((0.0, 0.0, 0.0032))
    link(col, to, pr)
    return pr


def tube_along(col: Any, name: str, pts: list[Vector], rad: float, segs: int, mat: Any, parent: Any, cap_ball: float = 0.0) -> Any:
    bm, rings = bmesh.new(), []
    for idx, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        uv = tang.cross(Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))).normalized()
        vv = tang.cross(uv).normalized()
        rings.append([bm.verts.new(p + rad * (math.cos(2 * math.pi * k / segs) * uv + math.sin(2 * math.pi * k / segs) * vv)) for k in range(segs)])
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(segs): bm.faces.new((r0[k], r1[k], r1[(k + 1) % segs], r0[(k + 1) % segs]))
    if cap_ball > 0.0:
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cap_ball)["verts"]: v.co += pts[0]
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


def _add_ribbon(bm: Any, pts: list[Vector], half_w: float, half_t: float, side_ax: Vector) -> None:
    rings = []
    for i, p in enumerate(pts):
        tang = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        nrm = tang.cross(side_ax).normalized()
        w_v = nrm.cross(tang).normalized() * half_w
        t_v = nrm * half_t
        rings.append((bm.verts.new(p - w_v - t_v), bm.verts.new(p + w_v - t_v), bm.verts.new(p + w_v + t_v), bm.verts.new(p - w_v + t_v)))
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))


def build_mpfb_harness_and_toggles(
    col: Any, mats: dict[str, Any], rig: Any, world_root: Any,
) -> tuple[Any, list[Any], dict[str, Any], dict[str, Any]]:
    """Build flush contoured 3D harness webbing hugging exact jacket chest/shoulder/lateral contour, 4 risers & D-toggles."""
    sp3 = bone_world_pos(rig, "spine03")
    bm_h = bmesh.new()
    for sgn in (-1.0, 1.0):
        x = sgn * 0.118
        mlw = [sp3 + Vector((x, y, z)) for y, z in (
            (-0.194, 0.00), (-0.202, 0.06), (-0.212, 0.12), (-0.216, 0.18), (-0.218, 0.24), (-0.196, 0.30),
            (-0.152, 0.372), (-0.104, 0.420), (-0.030, 0.436), (0.048, 0.424), (0.110, 0.384), (0.152, 0.324),
        )]
        _add_ribbon(bm_h, mlw, 0.022, 0.005, Vector((1.0, 0.0, 0.0)))
        lat = [sp3 + Vector((sgn * lx, ly, 0.025)) for lx, ly in ((0.126, -0.192), (0.178, -0.110), (0.184, 0.00), (0.164, 0.105), (0.136, 0.150))]
        _add_ribbon(bm_h, lat, 0.019, 0.0045, Vector((0.0, 0.0, 1.0)))
    chest = [sp3 + Vector((cx, cy, 0.182)) for cx, cy in ((-0.122, -0.217), (-0.060, -0.222), (0.0, -0.224), (0.060, -0.222), (0.122, -0.217))]
    _add_ribbon(bm_h, chest, 0.020, 0.005, Vector((0.0, 0.0, 1.0)))
    bmesh.ops.recalc_face_normals(bm_h, faces=list(bm_h.faces))
    bmesh.ops.bevel(bm_h, geom=list(bm_h.edges), offset=0.0014, segments=2, affect="EDGES")
    harness = mesh(col, "Hero_Harness_Webbing", bm_h, [mats.get("harness_webbing")], None, smooth=True)
    parent_to_bone(harness, rig, "spine03")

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
    return harness, risers, toggles, brake_lines
