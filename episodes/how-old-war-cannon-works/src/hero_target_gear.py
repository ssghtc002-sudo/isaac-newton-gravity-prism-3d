"""hero_target_gear.py — Crisp 3D Redcoat Cross-Belts, Rigid Brass Breastplate, Leather Gaiters & Skin/Eye Polish (<= 260 lines)."""
from __future__ import annotations

import math
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import cannon_contract as C
import studio_animation as SA


def link_obj(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj is not None and col not in obj.users_collection:
        col.objects.link(obj)
    if obj is not None and parent is not None:
        obj.parent = parent
    return obj


def mesh_obj(
    name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = False,
) -> Any:
    me = bpy.data.meshes.new(name)
    for m in mats:
        if m is not None:
            me.materials.append(m)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    col.objects.link(obj)
    if smooth and obj.data.polygons:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()
    return obj


def _chain_noise_bump(nt: Any, nrm: Any, ref_obj: Any, scale: float, detail: float, strength: float, dist: float, tag: str) -> None:
    if not nrm or (nrm.is_linked and nrm.links[0].from_node.name.startswith(tag)):
        return
    tc, ns, bmp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc.object, bmp.name = ref_obj, f"{tag}_Node"
    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = scale, detail, 0.60
    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = strength, dist
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
    if nrm.is_linked:
        prev = nrm.links[0].from_socket
        nt.links.remove(nrm.links[0])
        nt.links.new(prev, bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], nrm)


def warm_grade_skin(body_obj: Any, local_root: Any) -> None:
    """Mandatory AgX warm skin grading + brow/eyelid cavity AO + SSS(0.28) + micro-pore bump on MPFB2 skin."""
    if body_obj is None or not hasattr(body_obj, "material_slots"):
        return
    seen: set[int] = set()
    ref_obj = body_obj if body_obj is not None else local_root
    grp_vals = (("Roughness", 0.44), ("Clearcoat", 0.02), ("SSS strength", 0.28), ("Pore strength", 0.24))
    skin_vals = (("Roughness", 0.44), ("Specular IOR Level", 0.42), ("Subsurface Weight", 0.28), ("Coat Weight", 0.02))

    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen:
            return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                tag = f"{n.name} {n.label} {n.node_tree.name}".lower()
                if not any(s in tag for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for sock, val in grp_vals:
                        if sock in n.inputs and not n.inputs[sock].is_linked:
                            n.inputs[sock].default_value = val
                _walk(n.node_tree)
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.16, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.16, 0.84
                    ao, mx = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeMix")
                    ao.samples, ao.only_local, ao.inputs["Distance"].default_value = 8, True, 0.028
                    mx.name, mx.data_type, mx.blend_type, mx.inputs[0].default_value = "AgX_Warm_AO", "RGBA", "MULTIPLY", 0.22
                    nt.links.new(src, gam.inputs["Color"])
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], mx.inputs[6])
                    nt.links.new(ao.outputs["Color"], mx.inputs[7])
                    nt.links.new(mx.outputs[2], bc)
                for sock, val in skin_vals:
                    if sock in n.inputs and not n.inputs[sock].is_linked:
                        n.inputs[sock].default_value = val
                if "Subsurface Radius" in n.inputs:
                    n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                _chain_noise_bump(nt, n.inputs.get("Normal"), ref_obj, 680.0, 10.0, 0.14, 0.0003, "AgX_Pore_")

    for slot in body_obj.material_slots:
        if slot.material and slot.material.use_nodes:
            if slot.material.users > 1:
                slot.material = slot.material.copy()
            _walk(slot.material.node_tree)


def override_garment_mat(
    obj: Any, rgb: tuple[float, float, float], rough: float, sheen: float, root: Any,
    spec: float = 0.14, sheen_tint: tuple[float, float, float] | None = None,
) -> None:
    for slot in (obj.material_slots if obj and hasattr(obj, "material_slots") else ()):
        mat = slot.material
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        if mat.users > 1:
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        for lk in list(bsdf.inputs["Base Color"].links):
            nt.links.remove(lk)
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        for k, v in (("Roughness", rough), ("Sheen Weight", sheen), ("Sheen Roughness", 0.64), ("Specular IOR Level", spec), ("Coat Weight", 0.0)):
            if k in bsdf.inputs and not bsdf.inputs[k].is_linked:
                bsdf.inputs[k].default_value = v
        if sheen_tint is not None and "Sheen Tint" in bsdf.inputs and not bsdf.inputs["Sheen Tint"].is_linked:
            dv = bsdf.inputs["Sheen Tint"].default_value
            bsdf.inputs["Sheen Tint"].default_value = (*sheen_tint, 1.0) if hasattr(dv, "__len__") else sheen_tint[0]
        _chain_noise_bump(nt, bsdf.inputs.get("Normal"), root, 560.0, 7.0, 0.16, 0.0005, "Redcoat_Weave_")


def _sample_rest_face_weights(bvh_s: BVHTree, src_obj: Any, pt: Vector, allowed_substr: tuple[str, ...] | None = None) -> dict[str, float]:
    """Smooth inverse-distance interpolated bone weights from rest-pose `src_obj` (ZERO live DATA_TRANSFER distortion!)."""
    _, _, fidx, _ = bvh_s.find_nearest(pt)
    if fidx is None or fidx >= len(src_obj.data.polygons):
        return {}
    src_verts, src_names = src_obj.data.vertices, [g.name for g in src_obj.vertex_groups]
    acc: dict[str, float] = {}
    w_sum = 0.0
    for vi in src_obj.data.polygons[fidx].vertices:
        sv = src_verts[vi]
        inv_d = 1.0 / max(1e-4, (sv.co - pt).length)
        for ge in sv.groups:
            if ge.weight <= 1e-4:
                continue
            gname = src_names[ge.group]
            if allowed_substr is not None and not any(tok in gname for tok in allowed_substr):
                continue
            acc[gname] = acc.get(gname, 0.0) + ge.weight * inv_d
            w_sum += ge.weight * inv_d
    if w_sum <= 1e-6:
        return {}
    return {k: v / w_sum for k, v in acc.items()}


def _bind_garment_rest_weights(
    obj: Any, src_obj: Any, rig: Any, offset_m: float, thick_m: float,
    bevel_m: float = 0.0009, rigid_anchor: Vector | None = None,
    allowed_substr: tuple[str, ...] | None = None, use_shrinkwrap: bool = True,
) -> None:
    """Bind leather gear strictly via rest-pose interpolated bone weights + ARMATURE + optional SHRINKWRAP + SOLIDIFY + BEVEL."""
    for vg in src_obj.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    bm_s = bmesh.new()
    bm_s.from_mesh(src_obj.data)
    bvh_s = BVHTree.FromBMesh(bm_s)
    if rigid_anchor is not None:
        wmap = _sample_rest_face_weights(bvh_s, src_obj, rigid_anchor, allowed_substr)
        all_idx = [v.index for v in obj.data.vertices]
        for gname, wval in wmap.items():
            obj.vertex_groups[gname].add(all_idx, wval, "REPLACE")
    else:
        for v in obj.data.vertices:
            wmap = _sample_rest_face_weights(bvh_s, src_obj, v.co, allowed_substr)
            for gname, wval in wmap.items():
                obj.vertex_groups[gname].add([v.index], wval, "REPLACE")
    bm_s.free()
    obj.modifiers.new("RigArmature", type="ARMATURE").object = rig
    if use_shrinkwrap and offset_m > 0.0:
        sw = obj.modifiers.new("SurfaceHug", type="SHRINKWRAP")
        sw.target, sw.wrap_method, sw.wrap_mode, sw.offset = src_obj, "NEAREST_SURFACEPOINT", "OUTSIDE_SURFACE", offset_m
    if thick_m > 0.0:
        sol = obj.modifiers.new("LeatherThick", type="SOLIDIFY")
        sol.thickness, sol.offset, sol.use_rim = thick_m, 1.0, True
    if bevel_m > 0.0:
        bv = obj.modifiers.new("EdgeBevel", type="BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_m, 2, "ANGLE", math.radians(38.0)
    SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)


def _project_pt(bvh: BVHTree, origin: Vector, direction: Vector, fallback: Vector) -> Vector:
    hit, _, _, _ = bvh.ray_cast(origin, direction, 0.85)
    return hit if hit is not None else fallback


def build_fitted_redcoat_harness(col: Any, rig: Any, shirt: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Crisp 3D beveled white buff-leather cross-belts & waist belt + rigid antique-brass breastplate (ZERO warp on f=1236)."""
    bm_s = bmesh.new()
    bm_s.from_mesh(shirt.data)
    bvh = BVHTree.FromBMesh(bm_s)

    bm = bmesh.new()
    # 1. Two curved diagonal buff-leather cross-belts wrapping cleanly waist (z=1.036) -> shoulder ridges (z=1.462)
    for sgn in (-1.0, 1.0):
        rows = []
        for i in range(21):
            u = i / 20.0
            cx = sgn * (-0.118 + 0.232 * u)
            cz = 1.036 + 0.426 * u
            t_vec = Vector((sgn * 0.232, 0.0, 0.426)).normalized()
            n_lat = Vector((-t_vec.z, 0.0, t_vec.x))
            row = []
            for w_f in (-1.0, -0.35, 0.35, 1.0):
                px, pz = cx + n_lat.x * 0.023 * w_f, cz + n_lat.z * 0.023 * w_f
                hit = _project_pt(bvh, Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), Vector((px, -0.155, pz)))
                # Subtle front-layer lift on +1 strap so the X-crossing overlaps cleanly with crisp shadow separation
                y_layer = -0.0022 if (sgn > 0.0 and 0.32 <= u <= 0.68) else 0.0
                row.append(bm.verts.new(hit + Vector((0.0, y_layer, 0.0))))
            rows.append(row)
        for i in range(20):
            for k in range(3):
                bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))

    # 2. Crisp horizontal buff-leather waist belt wrapping smoothly around front & sides of redcoat (z=1.012..1.060)
    w_rows = []
    for pz in (1.012, 1.028, 1.044, 1.060):
        ring = []
        for ia in range(29):
            ang = math.radians(-125.0 + 250.0 * (ia / 28.0))
            d_in = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
            orig = Vector((0.0, -0.02, pz)) - d_in * 0.42
            ring.append(bm.verts.new(_project_pt(bvh, orig, d_in, Vector((0.16 * math.sin(ang), -0.16 * math.cos(ang), pz)))))
        w_rows.append(ring)
    for iz in range(3):
        for ia in range(28):
            bm.faces.new((w_rows[iz][ia], w_rows[iz][ia + 1], w_rows[iz + 1][ia + 1], w_rows[iz + 1][ia]))
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(Vector((c.x, c.y + 0.02, 0.0))) < 0.0:
            f.normal_flip()
    harness = mesh_obj("Hero_Target_Redcoat_CrossBelts", bm, col, [mats["white_wool"]], parent=rig, smooth=True)
    _bind_garment_rest_weights(
        harness, shirt, rig, offset_m=0.0032, thick_m=0.0040, bevel_m=0.0010,
        allowed_substr=("spine", "pelvis", "clavicle"), use_shrinkwrap=True,
    )

    # 3. Rigid curved antique-brass X-belt breastplate (6.0x7.2cm, uniform sternum bone weights -> ZERO stretching on f=1236!)
    bm_p = bmesh.new()
    p_rows = []
    for iz in range(5):
        pz = 1.218 + 0.072 * (iz / 4.0)
        row = []
        for ix in range(5):
            px = -0.030 + 0.060 * (ix / 4.0)
            hit = _project_pt(bvh, Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), Vector((px, -0.178, pz)))
            row.append(bm_p.verts.new(hit + Vector((0.0, -0.0080, 0.0))))
        p_rows.append(row)
    for iz in range(4):
        for ix in range(4):
            bm_p.faces.new((p_rows[iz][ix], p_rows[iz][ix + 1], p_rows[iz + 1][ix + 1], p_rows[iz + 1][ix]))
    for f in bm_p.faces:
        if f.normal.y > 0.0:
            f.normal_flip()
    plate = mesh_obj("Hero_Target_Redcoat_BeltPlate", bm_p, col, [mats["redcoat_brass"]], parent=rig, smooth=True)
    center_hit = _project_pt(bvh, Vector((0.0, -0.45, 1.254)), Vector((0.0, 1.0, 0.0)), Vector((0.0, -0.180, 1.254)))
    _bind_garment_rest_weights(
        plate, shirt, rig, offset_m=0.0, thick_m=0.0032, bevel_m=0.0011,
        rigid_anchor=center_hit, allowed_substr=("spine",), use_shrinkwrap=False,
    )
    bm_s.free()
    return harness, plate


def build_rigged_leather_gaiters(col: Any, rig: Any, pants: Any, mats: dict[str, Any]) -> Any:
    """Armature-bound closed-cuff dark leather 18th-century gaiters hugging both shins cleanly into MPFB2 boots."""
    bm_p = bmesh.new()
    bm_p.from_mesh(pants.data)
    bvh_p = BVHTree.FromBMesh(bm_p)
    bm = bmesh.new()
    n_c = 24
    z_levels = (0.112, 0.145, 0.185, 0.230, 0.275, 0.320, 0.360, 0.376)
    for side in ("L", "R"):
        b_lo, b_hi = rig.data.bones.get(f"lowerleg02.{side}"), rig.data.bones.get(f"lowerleg01.{side}")
        if b_lo is None or b_hi is None:
            continue
        p0, p1 = b_lo.tail_local, b_hi.head_local
        rings = []
        for iz, zz in enumerate(z_levels):
            u = max(0.0, min(1.0, (zz - p0.z) / max(1e-4, p1.z - p0.z)))
            ctr = p0.lerp(p1, u)
            row = []
            for ic in range(n_c):
                ang = 2.0 * math.pi * ic / float(n_c)
                d_out = Vector((math.cos(ang), math.sin(ang), 0.0))
                hit = _project_pt(bvh_p, ctr + d_out * 0.20, -d_out, ctr + d_out * 0.055)
                inward = -0.0025 if iz == len(z_levels) - 1 else 0.0
                row.append(bm.verts.new(hit + d_out * inward))
            rings.append(row)
        for iz in range(len(rings) - 1):
            for ic in range(n_c):
                ic2 = (ic + 1) % n_c
                bm.faces.new((rings[iz][ic], rings[iz][ic2], rings[iz + 1][ic2], rings[iz + 1][ic]))
    bm_p.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gaiters = mesh_obj("Hero_Target_Redcoat_Gaiters", bm, col, [mats["leather_gear"]], parent=rig, smooth=True)
    _bind_garment_rest_weights(
        gaiters, pants, rig, offset_m=0.0032, thick_m=0.0034, bevel_m=0.0008,
        allowed_substr=("lowerleg", "upperleg", "foot"), use_shrinkwrap=True,
    )
    return gaiters
