"""hero_range_dummy.py — Articulated Startled Range Dummy, Optical Glasses, Recessed Cap Holes & Flush Chest Print (<= 345 lines)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

import pistol_contract as C
import studio_animation as SA
import hero_dummy_details as HD
from hero_dummy_face import (
    build_cap_seams_and_stitching as _build_cap_seams,
    clean_face_expression as _clean_face_expression,
    recess_cap_hole_crown as _recess_cap_hole_crown,
    split_glasses_frame_and_lenses as _split_glasses_frame_and_lenses,
)
from hero_dummy_skin import BONE_SPECS as _BONE_SPECS, bind_armature_weights as _bind_armature_weights, clean_clothing_and_hair as _clean_clothing_and_hair

_ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _mat(mats: dict[str, Any], key: str, fallback: str = "dummy_cloth") -> Any:
    return mats.get(key) or mats.get(fallback)


def _assign_mat(obj: Any, mat: Any) -> None:
    if mat is None or obj.type != "MESH" or obj.data is None: return
    me = obj.data
    if len(me.materials) == 0: me.materials.append(mat)
    else:
        for idx in range(len(me.materials)): me.materials[idx] = mat
    for p in me.polygons: p.use_smooth = True


def _import_glb(filename: str) -> list[Any]:
    path = _ASSETS_DIR / filename
    if not path.is_file(): raise FileNotFoundError(f"Missing staged GLB: {path}")
    pre = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return [o for o in bpy.data.objects if o not in pre]


def _attach_chest_decal_ref(shirt_o: Any, bust_rig: Any, arm_obj: Any, mats: dict[str, Any], col: Any) -> Any:
    """Create chest-bone-locked coordinate empty driving the shader-projected 4-quadrant emblem inside Mat_Pistol_Dummy_Shirt."""
    bpy.context.view_layer.update()
    loc_l, out_n = Vector((0.0, -0.152, 0.355)), Vector((0.0, -1.0, 0.0))
    if shirt_o is not None:
        deps = bpy.context.evaluated_depsgraph_get()
        ev = shirt_o.evaluated_get(deps); me = ev.to_mesh()
        bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
        hloc, hnorm, _, _ = bvh.ray_cast(Vector((0.0, -0.45, 0.355)), Vector((0.0, 1.0, 0.0)))
        if hloc is not None:
            loc_l = hloc
            out_n = -hnorm.normalized() if hnorm.y > 0.0 else hnorm.normalized()
        ev.to_mesh_clear()
    ref = bpy.data.objects.new("RangeDummy_ChestDecal_Ref", None)
    ref.empty_display_type, ref.empty_display_size = "PLAIN_AXES", 0.02
    ref.hide_render, ref.hide_viewport = True, True
    col.objects.link(ref)
    pb_c = arm_obj.pose.bones["chest"]
    m_chest_tail = arm_obj.matrix_world @ pb_c.matrix @ Matrix.Translation((0.0, pb_c.length, 0.0))
    ref.parent, ref.parent_type, ref.parent_bone = arm_obj, "BONE", "chest"
    ref.matrix_parent_inverse = m_chest_tail.inverted()
    m_local = Matrix.Translation(loc_l) @ out_n.to_track_quat("-Y", "Z").to_matrix().to_4x4()
    ref.matrix_world = bust_rig.matrix_world @ m_local
    m_sh = mats.get("dummy_cloth")
    if m_sh and m_sh.use_nodes and (tc_d := m_sh.node_tree.nodes.get("ChestDecalCoord")) is not None:
        tc_d.object = ref
    return ref


def _create_dummy_armature(col: Any, bust_rig: Any) -> Any:
    arm_data = bpy.data.armatures.new("RangeDummy_ArmatureData")
    arm_obj = bpy.data.objects.new("RangeDummy_Armature", arm_data); arm_obj.parent = bust_rig
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebs: dict[str, Any] = {}
    for name, par, head, tail in _BONE_SPECS:
        eb = arm_data.edit_bones.new(name)
        eb.head, eb.tail, eb.use_connect = Vector(head), Vector(tail), False
        if par is not None: eb.parent = ebs[par]
        ebs[name] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _animate_startled_recoil(arm_obj: Any, body_obj: Any, brows_objs: list[Any], lash_objs: list[Any]) -> None:
    """Startled wide-eyed flinch/gasp across f=1531..1630 with capped <=4 deg pitch & forehead-conformed ShockedArch."""
    poses: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]] = {
        "chest":       ((-0.5, 0.0, 1.5),    (-1.5, -2.0, 5.0),    (-1.0, -0.8, 3.0)),
        "neck":        ((-0.5, 0.0, 0.0),    (-1.0, 1.5, -2.0),    (1.0, 0.0, -1.0)),
        "head":        ((-0.5, 0.5, -1.5),   (-1.5, 2.5, -3.5),    (1.5, 1.0, -2.0)),
        "jaw":         ((0.4, 0.0, 0.0),     (7.0, 0.0, 0.0),      (3.0, 0.0, 0.0)),
        "shoulder.L":  ((0.0, 11.0, 1.5),    (-2.0, 9.0, -3.0),    (0.0, 10.0, -1.0)),
        "shoulder.R":  ((0.0, -11.0, -1.5),  (-2.0, -11.0, 3.0),   (0.0, -10.0, 1.0)),
        "upper_arm.L": ((-6.0, 5.0, -6.0),   (-22.0, 6.0, -10.0),  (-10.0, 6.0, -7.0)),
        "upper_arm.R": ((-8.0, -5.0, 6.0),   (-22.0, -6.0, 10.0),  (-12.0, -6.0, 7.0)),
        "forearm.L":   ((-14.0, 0.0, -10.0), (-42.0, 4.0, -14.0),  (-20.0, 0.0, -12.0)),
        "forearm.R":   ((-14.0, 0.0, 10.0),  (-42.0, -4.0, 14.0),  (-20.0, 0.0, 12.0)),
    }
    rest_m = {nm: arm_obj.pose.bones[nm].bone.matrix_local.to_3x3() for nm in poses}
    for nm in poses: arm_obj.pose.bones[nm].rotation_mode = "XYZ"
    sk_eye = body_obj.data.shape_keys.key_blocks.get("StartledWideEyes") if (body_obj and body_obj.data.shape_keys) else None
    keys = (
        (1, 0.0, 0.0), (1528, 0.0, 0.0), (1532, 0.22, 0.0), (1536, 0.62, 0.0),
        (1541, 0.90, 0.0), (1546, 1.00, 0.0), (1556, 0.92, 0.06), (1572, 0.60, 0.36),
        (1590, 0.26, 0.72), (1612, 0.08, 0.92), (1638, 0.0, 1.0), (1680, 0.0, 1.0),
    )
    for f, wp, wr in keys:
        w0 = max(0.0, 1.0 - wp - wr)
        for nm, (p0, pp, pr) in poses.items():
            r_char = Euler(tuple(math.radians(w0 * p0[i] + wp * pp[i] + wr * pr[i]) for i in range(3)), "XYZ").to_matrix()
            pb = arm_obj.pose.bones[nm]
            pb.rotation_euler = (rest_m[nm].inverted() @ r_char @ rest_m[nm]).to_euler("XYZ")
            pb.keyframe_insert("rotation_euler", frame=f)
        if sk_eye is not None:
            sk_eye.value = min(1.0, 1.05 * wp + 0.35 * wr); sk_eye.keyframe_insert("value", frame=f)
        for br in brows_objs:
            if br.data.shape_keys and (sk_br := br.data.shape_keys.key_blocks.get("ShockedArch")):
                sk_br.value = min(1.0, wp + 0.30 * wr); sk_br.keyframe_insert("value", frame=f)
        for ls in lash_objs:
            ls.location = (0.0, 0.0, 0.0032 * wp + 0.0010 * wr); ls.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(arm_obj, interp="BEZIER")
    for ob in lash_objs: SA.set_fcurve_interp(ob, interp="BEZIER", data_paths=("location",))


def _make_cap_bullet_hole(
    name: str, crown_obj: Any, ray_orig_w: tuple[float, float, float], ray_dir_w: tuple[float, float, float],
    is_exit: bool, mats: dict[str, Any], col: Any, cap_rig: Any,
) -> tuple[Any, Vector, bool]:
    """True 3D recessed bullet tunnel: entry=recessed blackened bore + inward-curled charred twill lip + singe; exit=recessed + 6 curled flaps."""
    mw, mwi = crown_obj.matrix_world, crown_obj.matrix_world.inverted()
    rdir_l = (mwi.to_3x3() @ Vector(ray_dir_w)).normalized()
    hit, hloc, hnorm, _ = crown_obj.ray_cast(mwi @ Vector(ray_orig_w), rdir_l)
    assert hit, f"[{name}] Bore raycast from {ray_orig_w} dir {ray_dir_w} MISSED Cap_Crown!"
    n_loc = -hnorm.normalized() if hnorm.dot(rdir_l) > 0.0 else hnorm.normalized()
    pos_w = mw @ hloc
    bm, segs = bmesh.new(), 32
    uv_lay = bm.loops.layers.uv.new("UVMap")
    r_core, r_halo, flare = (0.0064, 0.0112, 0.0046) if is_exit else (0.0056, 0.0118, 0.0)
    z_deep = -0.0042 if is_exit else -0.0046
    ctr = bm.verts.new((0.0, 0.0, z_deep))
    ring_d, ring_c, ring_h, uv_u = [], [], [], {ctr: 0.0}
    for k in range(segs):
        th = 2.0 * math.pi * k / segs
        jag = (1.0 + 0.11 * math.sin(5.0 * th + 1.2) + 0.07 * math.cos(7.0 * th)) if is_exit else (1.0 + 0.08 * math.sin(5.0 * th + 0.6) + 0.05 * math.cos(8.0 * th))
        vd = bm.verts.new((r_core * 0.72 * jag * math.cos(th), r_core * 0.72 * jag * math.sin(th), z_deep * 0.62))
        vc = bm.verts.new((r_core * jag * math.cos(th), r_core * jag * math.sin(th), 0.0007))
        vh = bm.verts.new((r_halo * math.cos(th), r_halo * math.sin(th), 0.0004))
        ring_d.append(vd); ring_c.append(vc); ring_h.append(vh)
        uv_u[vd], uv_u[vc], uv_u[vh] = 0.22, 0.46, 1.0
    for k in range(segs):
        kn = (k + 1) % segs
        for vs in ((ctr, ring_d[k], ring_d[kn]), (ring_d[k], ring_c[k], ring_c[kn], ring_d[kn]), (ring_c[k], ring_h[k], ring_h[kn], ring_c[kn])):
            f = bm.faces.new(vs); f.material_index, f.smooth = 0, True
    flap_groups: list[tuple[list[Any], float]] = []
    if is_exit:
        for p in range(6):
            th, dth = 2.0 * math.pi * p / 6.0 + 0.22 * math.sin(2.1 * p), 0.36
            r0, rm = r_core * 0.94, r_core * 1.30
            r1 = min(0.0114, 0.0098 + 0.0014 * ((p * 5) % 3) / 2.0)
            z_m, z_t = flare * (0.72 + 0.14 * ((p * 3) % 3) / 2.0), min(0.0046, flare * (0.82 + 0.18 * ((p * 5) % 3) / 2.0))
            v0, v1 = bm.verts.new((r0 * math.cos(th - dth), r0 * math.sin(th - dth), 0.0006)), bm.verts.new((r0 * math.cos(th + dth), r0 * math.sin(th + dth), 0.0006))
            vm0, vm1 = bm.verts.new((rm * math.cos(th - dth * 0.78), rm * math.sin(th - dth * 0.78), 0.0006 + z_m)), bm.verts.new((rm * math.cos(th + dth * 0.78), rm * math.sin(th + dth * 0.78), 0.0006 + z_m))
            vt0, vt1 = bm.verts.new((r1 * math.cos(th - dth * 0.44), r1 * math.sin(th - dth * 0.44), 0.0006 + z_t)), bm.verts.new((r1 * math.cos(th + dth * 0.44), r1 * math.sin(th + dth * 0.44), 0.0006 + z_t))
            vtip = bm.verts.new(((r1 + 0.0005) * math.cos(th), (r1 + 0.0005) * math.sin(th), 0.0006 + z_t * 0.88))
            flap_groups.extend((([v0, v1], 0.0006), ([vm0, vm1], z_m), ([vt0, vt1], z_t), ([vtip], z_t * 0.88)))
            for face_vs in ((v0, v1, vm1, vm0), (vm0, vm1, vt1, vt0), (vt0, vt1, vtip)):
                fp = bm.faces.new(face_vs); fp.material_index, fp.smooth = 1, True
    xf = Matrix.Translation(hloc) @ n_loc.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    for verts_l, lift in ((ring_h, 0.00050), (ring_c, 0.00105), *flap_groups):
        for rv in verts_l:
            ok, cloc, _, _ = crown_obj.closest_point_on_mesh(rv.co)
            if ok: rv.co = cloc + n_loc * lift
    # Indent Cap_Crown AFTER rim projection so the curled rim stays proud while the interior tunnel recesses cleanly!
    _recess_cap_hole_crown(crown_obj, hloc, n_loc, 0.0094 if is_exit else 0.0088, 0.0082 if is_exit else 0.0086)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
        for lp in f.loops: lp[uv_lay].uv = (uv_u.get(lp.vert, 0.0), 0.0)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    for mk in ("cap_burn_hole", "cap_shred"):
        if (m := _mat(mats, mk, "cap_red")) is not None: me.materials.append(m)  # Blender 5.3: append BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); ob.parent, ob.visible_shadow = cap_rig, False
    col.objects.link(ob)
    SA.keyframe_visibility(ob, [(C.EV["dummy_hat_bonk"], C.TOTAL_FRAMES)], total_frames=C.TOTAL_FRAMES)
    fray_nm = "VFX_Cap_RimFray_Out" if is_exit else "VFX_Cap_RimFray_In"
    HD.build_cap_hole_fray(fray_nm, crown_obj, hloc, n_loc, r_core, is_exit, _mat(mats, "cap_shred", "cap_red"), _mat(mats, "cap_burn_hole", "cap_strap"), col, cap_rig)
    return ob, pos_w, bool(hit)


def build_range_dummy_and_cap(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Load 1.72m tactical range dummy (`range_dummy.glb`), build feathered hair, ribbed collar/cuffs, shader decal & pierced cap."""
    dummy_root = bpy.data.objects.new("RangeDummy_Root", None)
    dummy_root.location, dummy_root.rotation_mode = C.DUMMY_BASE_POS, "XYZ"
    dummy_root.rotation_euler, dummy_root.parent = (0.0, 0.0, math.radians(C.DUMMY_YAW_DEG)), local_roots.get("dummy")
    col.objects.link(dummy_root)

    bust_rig = bpy.data.objects.new("RangeDummy_BustRig", None)
    bust_rig.location, bust_rig.rotation_mode, bust_rig.parent = (0.0, 0.0, 0.95), "XYZ", dummy_root
    col.objects.link(bust_rig)

    imported = _import_glb("range_dummy.glb")
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    baked_meshes = []
    for o in imported:
        if o.type == "MESH":
            ev = o.evaluated_get(deps)
            me = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
            me.transform(Matrix.Translation((0.0, 0.0, -0.95)) @ ev.matrix_world); me.update()
            baked_meshes.append((o, me))
    for o in list(imported):
        if o.type != "MESH" and o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)

    mat_rules = (
        ("eye", "dummy_eyes", False), ("brow", "dummy_brow_hair", False), ("lash", "dummy_brow_hair", False),
        ("hair", "dummy_hair", False), ("glasses", "dummy_glasses", False), ("shirt", "dummy_cloth", True),
        ("pants", "dummy_pants", True), ("boots", "dummy_boots", True), ("teeth", "dummy_teeth", False), ("body", "dummy_skin", True),
    )
    parts, by_role = [], {}
    for o, me in baked_meshes:
        old = o.data; o.modifiers.clear(); o.parent = None; o.matrix_world = Matrix.Identity(4); o.data = me
        if old and old.users == 0: bpy.data.meshes.remove(old)
        for c_old in list(o.users_collection): c_old.objects.unlink(o)
        col.objects.link(o)
        low, mkey, shd = o.name.lower(), "dummy_skin", True
        for tok, mk, sh in mat_rules:
            if tok in low: mkey, shd = mk, sh; by_role.setdefault(tok, []).append(o); break
        if "glasses" in low: _split_glasses_frame_and_lenses(o, _mat(mats, "dummy_glasses_frame", "polymer_frame"), _mat(mats, "dummy_glasses"))
        else: _assign_mat(o, _mat(mats, mkey)); o.visible_shadow = shd
        o.parent = bust_rig; parts.append(o)

    body_o, shirt_o = (by_role.get("body") or [None])[0], (by_role.get("shirt") or [None])[0]
    hair_o = (by_role.get("hair") or [None])[0]
    _clean_clothing_and_hair(body_o, shirt_o, (by_role.get("pants") or [None])[0], hair_o)
    _clean_face_expression(body_o, (by_role.get("brow") or [None])[0], (by_role.get("lash") or [None])[0], (by_role.get("teeth") or [None])[0])
    HD.build_feathered_hair_cards(hair_o, body_o, _mat(mats, "dummy_hair"))
    extra_shirt = HD.build_ribbed_collar_and_cuffs(col, bust_rig, body_o, shirt_o, _mat(mats, "dummy_shirt_rib", "dummy_cloth"), _mat(mats, "dummy_shirt_rib", "dummy_cloth"))
    tear_o, mouth_o = HD.build_tear_meniscus_and_mouth(col, bust_rig, _mat(mats, "dummy_tear"), _mat(mats, "dummy_mouth"))
    by_role["tear"], by_role["mouth"] = [tear_o], [mouth_o]
    parts.extend((*extra_shirt, tear_o, mouth_o))
    bpy.context.view_layer.update()

    arm_obj = _create_dummy_armature(col, bust_rig)
    chest_ref = _attach_chest_decal_ref(shirt_o, bust_rig, arm_obj, mats, col)
    decals: list[Any] = []  # Zero overlapping mesh decal — projected directly inside Mat_Pistol_Dummy_Shirt!
    _bind_armature_weights(arm_obj, by_role, decals, extra_shirt=extra_shirt)
    _animate_startled_recoil(arm_obj, body_o, by_role.get("brow", []), by_role.get("lash", []))

    bpy.context.view_layer.update()
    deps_r = bpy.context.evaluated_depsgraph_get()
    brow_z = max((o.evaluated_get(deps_r).matrix_world @ v.co).z for k in ("brow", "glasses") for o in by_role.get(k, ()) for v in o.data.vertices)
    ev_b = body_o.evaluated_get(deps_r); me_b = ev_b.to_mesh()
    h_pts = [ev_b.matrix_world @ v.co for v in me_b.vertices if v.co.z >= 0.69]
    skull_top_z, head_cx, head_cy = max(p.z for p in h_pts), 0.5 * (min(p.x for p in h_pts) + max(p.x for p in h_pts)), 0.5 * (min(p.y for p in h_pts) + max(p.y for p in h_pts))
    ev_b.to_mesh_clear()
    seat_pos = (head_cx, head_cy, brow_z + 0.017)

    cap_mount = bpy.data.objects.new("RangeDummy_Cap_Mount", None); cap_mount.rotation_mode = "XYZ"
    col.objects.link(cap_mount)
    pb_h = arm_obj.pose.bones["head"]
    m_head_tail = arm_obj.matrix_world @ pb_h.matrix @ Matrix.Translation((0.0, pb_h.length, 0.0))
    cap_mount.parent, cap_mount.parent_type, cap_mount.parent_bone = arm_obj, "BONE", "head"
    cap_mount.matrix_parent_inverse = m_head_tail.inverted()
    cap_mount.location, cap_mount.rotation_euler = seat_pos, (0.0, 0.0, math.radians(C.DUMMY_YAW_DEG))

    cap_rig = bpy.data.objects.new("RangeDummy_Cap_Rig", None); cap_rig.rotation_mode = "XYZ"
    cap_rig.parent = cap_mount; col.objects.link(cap_rig)
    cap_xf = Matrix.Rotation(math.radians(4.5), 4, "X") @ Matrix.Diagonal((0.86, 0.91, 0.89, 1.0)) @ Matrix.Translation((0.0, -0.058, 0.0))
    crown_o = None
    for o in _import_glb("range_cap.glb"):
        if o.type != "MESH": bpy.data.objects.remove(o, do_unlink=True); continue
        for c_old in list(o.users_collection): c_old.objects.unlink(o)
        col.objects.link(o)
        _assign_mat(o, _mat(mats, "cap_strap" if "strap" in o.name.lower() else "cap_red"))
        o.matrix_world = Matrix.Identity(4); o.data.transform(cap_xf)
        if "crown" in o.name.lower():
            for md in [m for m in o.modifiers if m.type == "EDGE_SPLIT"]: o.modifiers.remove(md)
            for anm in ("custom_normal", "sharp_edge", "sharp_face"):
                if anm in o.data.attributes: o.data.attributes.remove(o.data.attributes[anm])
            bm_c = bmesh.new(); bm_c.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm_c, verts=bm_c.verts, dist=1e-4)
            for v in bm_c.verts:
                if v.co.z > 0.022 and v.co.y < -0.025 and abs(v.co.x) < 0.050:
                    ax = abs(v.co.x)
                    wz = C.smoothstep(0.022, 0.040, v.co.z) * C.smoothstep(0.124, 0.108, v.co.z)
                    v.co.y += 0.36 * (math.sqrt(ax * ax + 0.016 ** 2) - ax - 0.0095) * math.exp(-((ax / 0.028) ** 2)) * wz
                if v.co.z > 0.040 and v.co.y > -0.095:
                    tp = C.smoothstep(0.040, 0.125, v.co.z)
                    v.co.x *= (1.0 - 0.075 * tp)
                    v.co.y = 0.014 + (v.co.y - 0.014) * (1.0 - 0.050 * tp)
                    v.co.z = 0.040 + (v.co.z - 0.040) * (1.0 - 0.045 * tp)  # ~4.5% lower snug dome profile
                    r_ap = math.hypot(v.co.x, v.co.y - 0.017)
                    if r_ap < 0.015 and v.co.z > 0.118:  # Flatten any GLB top nipple so squatchee button seats 100% flush
                        v.co.z -= 0.0028 * (1.0 - C.smoothstep(0.002, 0.015, r_ap))
            for e in bm_c.edges: e.smooth = True
            for f in bm_c.faces: f.smooth = True
            bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
            bm_c.to_mesh(o.data); bm_c.free()
            o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
            crown_o = o
        o.data.update(); o.parent, o.visible_shadow = cap_rig, True

    bpy.context.view_layer.update()
    assert crown_o is not None, "Cap_Crown missing from range_cap.glb!"
    _build_cap_seams(crown_o, _mat(mats, "cap_stitch", "cap_red"), _mat(mats, "cap_burn_hole", "cap_strap"), _mat(mats, "cap_red"), col, cap_rig)
    h_in, entry_w, hit_in = _make_cap_bullet_hole("VFX_Cap_EntryHole", crown_o, (0.8, C.BORE_Y, C.BORE_Z), (1.0, 0.0, 0.0), False, mats, col, cap_rig)
    h_out, exit_w, hit_out = _make_cap_bullet_hole("VFX_Cap_ExitHole", crown_o, (2.2, -0.052, -0.002), (-1.0, 0.0, 0.0), True, mats, col, cap_rig)
    print(f"[CapSeat] seat={tuple(round(v,4) for v in seat_pos)} brow_z={brow_z:.4f} skull_z={skull_top_z:.4f} bore_above_skull={(0.0-skull_top_z)*1000:.1f}mm", flush=True)
    return {
        "dummy_root": dummy_root, "bust_rig": bust_rig, "armature": arm_obj, "parts": parts, "decals": decals, "chest_ref": chest_ref,
        "cap": cap_rig, "cap_mount": cap_mount, "cap_holes": [h_in, h_out],
        "entry_pos_w": tuple(entry_w), "exit_pos_w": tuple(exit_w), "entry_hit": hit_in, "exit_hit": hit_out,
    }
