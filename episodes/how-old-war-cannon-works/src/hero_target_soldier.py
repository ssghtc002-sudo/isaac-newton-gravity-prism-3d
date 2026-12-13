"""hero_target_soldier.py — Real MPFB2 Redcoat Soldier & Floating Enemy Wooden Target Deck (<= 335 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import cannon_contract as C
import mpfb_characters as mc
import studio_animation as SA
import studio_rig_ik as rig_ik

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _link(col: Any, obj: Any, parent: Any = None) -> Any:
    if obj is not None and col not in obj.users_collection:
        col.objects.link(obj)
    if obj is not None and parent is not None:
        obj.parent = parent
    return obj


def _mesh_obj(name: str, bm: Any, col: Any, mats: list[Any], parent: Any = None,
              loc: tuple[float, float, float] = (0.0, 0.0, 0.0), smooth: bool = False) -> Any:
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


def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None


def _load_packed_redcoat_rig(col: Any) -> dict[str, Any]:
    """Append pre-baked MPFB2 Redcoat rig + packed textures from `assets/redcoat_soldier_rig.blend` (ZERO mpfb addon at runtime)."""
    blend_path = _ASSETS_DIR / "redcoat_soldier_rig.blend"
    if not blend_path.is_file():
        raise FileNotFoundError(f"Missing baked Redcoat rig: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if n.startswith("Hero_Target_Redcoat")]
    loaded = [o for o in data_to.objects if o is not None]
    for obj in loaded:
        _link(col, obj)
    rig = next((o for o in loaded if o.type == "ARMATURE"), None)
    body = next((o for o in loaded if o.name.startswith("Hero_Target_Redcoat_Body")), None)
    if rig is None or body is None:
        raise RuntimeError(f"Loaded {len(loaded)} objects from {blend_path.name} but missing rig/body")
    equipped = {k: h for k in ("Eyes", "Eyelashes", "Eyebrows", "Teeth", "Tongue", "Hair", "Pants", "Shirt", "Shoes", "Beard")
                if (h := next((o for o in loaded if o.name.startswith(f"Hero_Target_Redcoat_{k}")), None)) is not None}
    return {"rig": rig, "body": body, "equipped": equipped}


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


def _warm_grade_skin(body_obj: Any, local_root: Any) -> None:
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


def _override_garment_mat(obj: Any, rgb: tuple[float, float, float], rough: float, sheen: float, root: Any, spec: float = 0.14, sheen_tint: tuple[float, float, float] | None = None) -> None:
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


def _bind_garment_to_mesh(obj: Any, src_obj: Any, rig: Any, offset_m: float, thick_m: float, bevel_m: float = 0.0) -> None:
    """Copy exact nearest-face vertex weights + DATA_TRANSFER + ARMATURE + SHRINKWRAP + SOLIDIFY for 100% flush skinning."""
    for vg in src_obj.vertex_groups:
        obj.vertex_groups.new(name=vg.name)
    bm_s = bmesh.new()
    bm_s.from_mesh(src_obj.data)
    bvh_s = BVHTree.FromBMesh(bm_s)
    src_verts, src_polys, src_names = src_obj.data.vertices, src_obj.data.polygons, [g.name for g in src_obj.vertex_groups]
    for v in obj.data.vertices:
        _, _, fidx, _ = bvh_s.find_nearest(v.co)
        if fidx is not None and fidx < len(src_polys):
            best_sv = min((src_verts[vi] for vi in src_polys[fidx].vertices), key=lambda sv: (sv.co - v.co).length_squared)
            for ge in best_sv.groups:
                if ge.weight > 1e-4:
                    obj.vertex_groups[src_names[ge.group]].add([v.index], ge.weight, "REPLACE")
    bm_s.free()
    dt = obj.modifiers.new("TransferWeights", type="DATA_TRANSFER")
    dt.object, dt.use_object_transform, dt.use_vert_data, dt.data_types_verts, dt.vert_mapping = src_obj, False, True, {"VGROUP_WEIGHTS"}, "POLYINTERP_NEAREST"
    obj.modifiers.new("RigArmature", type="ARMATURE").object = rig
    sw = obj.modifiers.new("SurfaceHug", type="SHRINKWRAP")
    sw.target, sw.wrap_method, sw.wrap_mode, sw.offset = src_obj, "NEAREST_SURFACEPOINT", "OUTSIDE_SURFACE", offset_m
    sol = obj.modifiers.new("LeatherThick", type="SOLIDIFY")
    sol.thickness, sol.offset, sol.use_rim = thick_m, 1.0, True
    if bevel_m > 0.0:
        bv = obj.modifiers.new("EdgeBevel", type="BEVEL")
        bv.width, bv.segments, bv.limit_method, bv.angle_limit = bevel_m, 2, "ANGLE", math.radians(40.0)
    SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)


def _project_pt(bvh: BVHTree, origin: Vector, direction: Vector, fallback: Vector) -> Vector:
    hit, _, _, _ = bvh.ray_cast(origin, direction, 0.85)
    return hit if hit is not None else fallback


def _build_fitted_redcoat_harness(col: Any, rig: Any, shirt: Any, mats: dict[str, Any]) -> tuple[Any, Any]:
    """Flush white buff-leather cross-belts & waist belt + brass center buckle plate snugly shrinkwrapped to Redcoat shirt."""
    bm_s = bmesh.new()
    bm_s.from_mesh(shirt.data)
    bvh = BVHTree.FromBMesh(bm_s)

    bm = bmesh.new()
    # 1. Two curved diagonal buff-leather cross-belts trimmed cleanly at waist belt (z=1.038) & shoulder seams (z=1.452)
    for sgn in (-1.0, 1.0):
        rows = []
        for i in range(19):
            u = i / 18.0
            cx, cz = sgn * (-0.116 + 0.228 * u), 1.038 + 0.414 * u
            t_vec = Vector((sgn * 0.228, 0.0, 0.414)).normalized()
            n_lat = Vector((-t_vec.z, 0.0, t_vec.x))
            row = []
            for w_f in (-1.0, 0.0, 1.0):
                px, pz = cx + n_lat.x * 0.021 * w_f, cz + n_lat.z * 0.021 * w_f
                hit = _project_pt(bvh, Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), Vector((px, -0.155, pz)))
                row.append(bm.verts.new(hit + Vector((0.0, -0.0005 if sgn > 0 else 0.0, 0.0))))
            rows.append(row)
        for i in range(18):
            for k in range(2):
                bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))

    # 2. Flush horizontal buff-leather waist belt wrapping cleanly around front & sides of coat (z=1.015..1.060)
    w_rows = []
    for iz, pz in enumerate((1.016, 1.038, 1.060)):
        ring = []
        for ia in range(25):
            ang = math.radians(-115.0 + 230.0 * (ia / 24.0))
            d_in = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
            orig = Vector((0.0, -0.02, pz)) - d_in * 0.42
            ring.append(bm.verts.new(_project_pt(bvh, orig, d_in, Vector((0.16 * math.sin(ang), -0.16 * math.cos(ang), pz)))))
        w_rows.append(ring)
    for iz in range(2):
        for ia in range(24):
            bm.faces.new((w_rows[iz][ia], w_rows[iz][ia + 1], w_rows[iz + 1][ia + 1], w_rows[iz + 1][ia]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    harness = _mesh_obj("Hero_Target_Redcoat_CrossBelts", bm, col, [mats["white_wool"]], parent=rig, smooth=True)
    _bind_garment_to_mesh(harness, shirt, rig, offset_m=0.0030, thick_m=0.0030)

    # 3. Flush curved antique-brass center cross-belt buckle plate sitting cleanly atop X-crossing (offset 0.0066m)
    bm_p = bmesh.new()
    p_rows = []
    for iz in range(5):
        pz = 1.222 + 0.068 * (iz / 4.0)
        row = []
        for ix in range(5):
            px = -0.029 + 0.058 * (ix / 4.0)
            row.append(bm_p.verts.new(_project_pt(bvh, Vector((px, -0.45, pz)), Vector((0.0, 1.0, 0.0)), Vector((px, -0.175, pz)))))
        p_rows.append(row)
    for iz in range(4):
        for ix in range(4):
            bm_p.faces.new((p_rows[iz][ix], p_rows[iz][ix + 1], p_rows[iz + 1][ix + 1], p_rows[iz + 1][ix]))
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    plate = _mesh_obj("Hero_Target_Redcoat_BeltPlate", bm_p, col, [mats["redcoat_brass"]], parent=rig, smooth=True)
    _bind_garment_to_mesh(plate, shirt, rig, offset_m=0.0066, thick_m=0.0026, bevel_m=0.0010)
    bm_s.free()
    return harness, plate


def _build_rigged_leather_gaiters(col: Any, rig: Any, pants: Any, mats: dict[str, Any]) -> Any:
    """Armature-bound closed-cuff dark leather 18th-century gaiters hugging both shins cleanly into MPFB2 shoes."""
    bm_p = bmesh.new()
    bm_p.from_mesh(pants.data)
    bvh_p = BVHTree.FromBMesh(bm_p)
    bm = bmesh.new()
    n_c = 22
    z_levels = (0.115, 0.145, 0.185, 0.230, 0.275, 0.320, 0.360, 0.372)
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
                # Closed top cuff turns tightly inward onto trousers so zero open cylinder rim is ever visible
                inward = -0.0025 if iz == len(z_levels) - 1 else 0.0
                row.append(bm.verts.new(hit + d_out * inward))
            rings.append(row)
        for iz in range(len(rings) - 1):
            for ic in range(n_c):
                ic2 = (ic + 1) % n_c
                bm.faces.new((rings[iz][ic], rings[iz][ic2], rings[iz + 1][ic2], rings[iz + 1][ic]))
    bm_p.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    gaiters = _mesh_obj("Hero_Target_Redcoat_Gaiters", bm, col, [mats["leather_gear"]], parent=rig, smooth=True)
    _bind_garment_to_mesh(gaiters, pants, rig, offset_m=0.0032, thick_m=0.0032)
    return gaiters


def _area_light(name: str, loc: Vector, tgt: Vector, size: float, energy: float, col_rgb: tuple[float, float, float], diff: float, spec: float, col: Any, root: Any, vis: tuple[int, int]) -> Any:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape, ld.size, ld.energy, ld.color = "DISK", size, energy, col_rgb
    if hasattr(ld, "diffuse_factor"): ld.diffuse_factor = diff
    if hasattr(ld, "specular_factor"): ld.specular_factor = spec
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.visible_camera = loc, False
    lo.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    _link(col, lo, root)
    SA.keyframe_visibility(lo, [vis], total_frames=C.TOTAL_FRAMES)
    return lo


def _enhance_eyes(equipped: dict[str, Any], rig: Any, col: Any, root: Any) -> dict[str, Any]:
    """Shadow-free photoreal eyes, warm ivory sclera (0.95,0.92,0.89), natural catchlight & impact rim light."""
    for key in ("Eyes", "Eyelashes", "Eyebrows", "Beard"):
        if equipped.get(key) is not None:
            equipped[key].visible_shadow = False
    for slot in (equipped["Eyes"].material_slots if equipped.get("Eyes") else ()):
        if not slot.material or not slot.material.use_nodes:
            continue
        for n in slot.material.node_tree.nodes:
            if n.type == "GROUP" and "EnhancedEye" in (n.name + n.label) and n.node_tree:
                if n.node_tree.users > 1:
                    n.node_tree = n.node_tree.copy()
                eye_vals = (
                    ("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0)), ("OuterLayerRoughness", 0.014),
                    ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22), ("Clearcoat", 0.18), ("Clearcoat Roughness", 0.05),
                )
                for k, v in eye_vals:
                    if k in n.inputs:
                        n.inputs[k].default_value = v
                inner_bsdf = n.node_tree.nodes.get("Principled BSDF")
                if inner_bsdf and "Emission Strength" in inner_bsdf.inputs:
                    inner_bsdf.inputs["Emission Strength"].default_value = 0.025
    lo = _area_light("Target_Eye_Catchlight", Vector((C.TARGET_X - 0.55, -0.58, C.BORE_Z + 0.26)), Vector((C.TARGET_X + 0.08, -0.06, C.BORE_Z + 0.02)), 0.42, 56.0, (1.0, 0.96, 0.92), 0.14, 1.75, col, root, (1100, C.TOTAL_FRAMES))
    lbo = _area_light("Light_Impact_BallRim", Vector((C.TARGET_X - 0.35, 0.55, C.BORE_Z + 0.65)), Vector((C.TARGET_X - 0.10, -0.15, C.BORE_Z + 0.16)), 0.55, 65.0, (1.0, 0.92, 0.78), 0.20, 2.10, col, root, (1215, 1270))
    return {"catchlight": lo, "ball_rim": lbo}


def _pose_redcoat_frame(rig: Any, f: int, base_loc: Vector, base_rot_z: float) -> None:
    """Guard stance -> wide-eyed shock recoil (clean sleeves, right hand strictly clear of ball at f=1236) -> tumble."""
    t = (f - 1) / float(C.FPS)
    rd = C.target_ragdoll_state(float(f))
    panic, imp = rd["panic"], rd["impact"]
    breath = math.sin(t * 2.8) * 0.6

    rig.location = base_loc + Vector((rd["dx"], rd["dy"], rd["dz"]))
    rig.rotation_euler = Euler((math.radians(rd["pitch_deg"] * 0.14), math.radians(rd["pitch_deg"]), base_rot_z + math.radians(rd["yaw_deg"])), "XYZ")
    rig.keyframe_insert("location", frame=f)
    rig.keyframe_insert("rotation_euler", frame=f)

    for b, w_p, w_i in (("spine05", -2.0, -5.5), ("spine04", -2.5, -6.0), ("spine03", -3.0, -6.5), ("spine02", -2.5, -5.5), ("spine01", -2.0, -4.5)):
        mc.set_bone_char_rot(rig, b, w_p * panic + w_i * imp + breath * 0.3, 0.0, 0.0, frame=f)
    mc.set_bone_char_rot(rig, "neck01", -4.0 * panic - 8.5 * imp, 0.0, 4.0 * imp, frame=f)
    mc.set_bone_char_rot(rig, "head", -3.0 * panic - 10.0 * imp, 0.0, 10.0 * imp + 4.0 * panic * math.sin(t * 12.0), frame=f)

    flail = math.sin(t * 22.0) * 14.0 * imp
    ua_l = (C.lerp(16.0, -34.0, panic) - 10.0 * imp + flail * 0.3, C.lerp(14.0, 46.0, panic) + 14.0 * imp, C.lerp(-4.0, -8.0, panic))
    la_l = (C.lerp(-22.0, -36.0, panic) + 12.0 * imp, 8.0, -6.0)
    ua_r = (C.lerp(16.0, -14.0, panic) + 14.0 * imp - flail * 0.3, -(C.lerp(14.0, 42.0, panic) + 16.0 * imp), C.lerp(4.0, 8.0, panic))
    la_r = (C.lerp(-22.0, -30.0, panic) + 10.0 * imp, -8.0, 6.0)
    mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=f)
    mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=f)
    for su in ("l", "r"):
        mc.apply_hand_gesture(rig, su, "shock" if panic > 0.3 else "relaxed", frame=f)

    kick = math.sin(t * 22.0) * 20.0 * imp
    for su, sgn in (("L", 1.0), ("R", -1.0)):
        mc.set_bone_char_rot(rig, f"upperleg01.{su}", -4.0 * panic - 40.0 * imp + sgn * kick, sgn * (4.0 + 14.0 * imp), sgn * 6.0, frame=f)
        mc.set_bone_char_rot(rig, f"lowerleg01.{su}", 8.0 * panic + 34.0 * imp - sgn * kick * 0.5, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, f"foot.{su}", -14.0 * imp, 0.0, 0.0, frame=f)

    jaw = min(9.6, 0.6 + 9.0 * panic)
    mc.apply_facial_acting(
        rig, t, frame=f, jaw_open_deg=jaw, brow_lift=0.10 + 0.85 * panic,
        smile=0.0, blink_period=5.5, blink_phase=0.8, eye_yaw_deg=-10.0 * panic, eye_pitch_deg=2.0 * imp,
    )
    if panic > 0.15:
        for su in ("L", "R"):
            mc.set_bone_char_rot(rig, f"orbicularis03.{su}", -6.8 * panic, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"orbicularis04.{su}", -2.2 * panic, 0.0, 0.0, frame=f)


def build_target_redcoat_soldier(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Spawn enemy warship gun-deck + authentic 1776 crimson-scarlet Redcoat with flush cross-belts & rigged leather boots."""
    import hero_target_deck as TDECK

    env_root = local_roots.get("env")
    deck_info = TDECK.build_enemy_warship_deck(col, mats, env_root)
    res = _load_packed_redcoat_rig(col)
    rig, body, equipped = res["rig"], res["body"], res["equipped"]
    rig.parent = env_root
    rig.location = Vector((C.TARGET_X, C.TARGET_Y, C.TARGET_DECK_Z))
    rig.rotation_euler = Euler((0.0, 0.0, math.radians(-68.0)), "XYZ")
    rig_ik.force_rigify_fk_arms(rig)
    _warm_grade_skin(body, env_root)
    rig_ik.apply_underclothes_shrink(body, strength=-0.011)

    _override_garment_mat(equipped.get("Shirt"), (0.24, 0.015, 0.013), 0.84, 0.45, env_root, spec=0.10, sheen_tint=(0.24, 0.025, 0.020))
    _override_garment_mat(equipped.get("Pants"), (0.76, 0.72, 0.62), 0.84, 0.30, env_root, spec=0.12)
    _override_garment_mat(equipped.get("Shoes"), (0.020, 0.011, 0.007), 0.40, 0.05, env_root, spec=0.34)
    _override_garment_mat(equipped.get("Hair"), (0.028, 0.016, 0.009), 0.64, 0.04, env_root, spec=0.10)
    _override_garment_mat(equipped.get("Eyebrows"), (0.022, 0.013, 0.008), 0.70, 0.02, env_root, spec=0.06)
    harness, plate = _build_fitted_redcoat_harness(col, rig, equipped["Shirt"], mats)
    gaiters = _build_rigged_leather_gaiters(col, rig, equipped["Pants"], mats)

    base_rot_z = float(rig.rotation_euler.z)
    _pose_redcoat_frame(rig, 1120, rig.location.copy(), base_rot_z)
    bpy.context.view_layer.update()
    eye_l, eye_r = _bone_world(rig, "eye.L"), _bone_world(rig, "eye.R")
    if eye_l is not None and eye_r is not None:
        rig.location += Vector((C.TARGET_X, C.TARGET_Y, C.BORE_Z)) - 0.5 * (eye_l + eye_r)
        bpy.context.view_layer.update()
    base_loc = rig.location.copy()
    eye_fx = _enhance_eyes(equipped, rig, col, env_root)

    kfs = sorted(set(range(1100, 1218, 6)) | set(range(1218, 1272, 2)) | {1100, 1185, 1222, C.TARGET_IMPACT_F, 1236, 1266})
    for fi in kfs:
        _pose_redcoat_frame(rig, fi, base_loc, base_rot_z)
    for obj in (body, *equipped.values()):
        if obj is not None:
            SA.keyframe_visibility(obj, [(1100, 1270)], total_frames=C.TOTAL_FRAMES)

    return {"rig": rig, "body": body, "equipped": equipped, "harness": harness, "plate": plate, "gaiters": gaiters, "base_loc": base_loc, **deck_info, **eye_fx}
