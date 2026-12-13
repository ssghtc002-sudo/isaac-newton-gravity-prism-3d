"""hero_range_dummy.py — Articulated Startled Range Dummy, Clean Clothing, Espresso Hair & Normalized Cap (<= 340 lines)."""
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
from hero_dummy_face import build_cap_seams_and_stitching as _build_cap_seams, clean_face_expression as _clean_face_expression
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


def _split_glasses_frame_and_lenses(glasses_obj: Any, m_frame: Any, m_lens: Any) -> None:
    """Assign dark `polymer_frame` to glasses frame/temples and crystal-clear `dummy_glasses` ONLY to lenses."""
    bm = bmesh.new(); bm.from_mesh(glasses_obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.faces.ensure_lookup_table()
    vis, islands = set(), []
    for f in bm.faces:
        if f.index in vis: continue
        st, isl = [f], []
        vis.add(f.index)
        while st:
            cf = st.pop(); isl.append(cf)
            for e in cf.edges:
                for nf in e.link_faces:
                    if nf.index not in vis: vis.add(nf.index); st.append(nf)
        islands.append(isl)
    for isl in islands:
        pts = [v.co for f in isl for v in f.verts]
        x0, x1, y0, y1, z0, z1 = min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)
        mi = 1 if (55 <= len(isl) <= 180 and abs(x0) < 0.072 and abs(x1) < 0.072 and (y1 - y0) < 0.026 and (z1 - z0) > 0.022 and y1 < -0.100) else 0
        for f in isl: f.material_index, f.smooth = mi, True
    me = bpy.data.meshes.new(f"{glasses_obj.name}_SplitMesh")
    for m in (m_frame, m_lens):
        if m is not None: me.materials.append(m)  # Blender 5.3: append ALL materials BEFORE bm.to_mesh
    bm.to_mesh(me); bm.free(); me.update()
    old = glasses_obj.data; glasses_obj.data = me; bpy.data.meshes.remove(old)
    glasses_obj.visible_shadow = False


def _make_decal_disc(
    name: str, target_obj: Any, ray_orig: tuple[float, float, float], ray_dir: tuple[float, float, float],
    fallback_loc: tuple[float, float, float], fallback_rot_deg: tuple[float, float, float],
    rad: float, mat: Any, col: Any, parent: Any, offset_out: float = 0.0028,
) -> Any:
    """Build smooth 48-seg disc projected cleanly along average chest normal (zero crease snapping or corner clips)."""
    bm, segs = bmesh.new(), 48
    c0, c1 = bm.verts.new((0.0, 0.0, 0.0)), bm.verts.new((0.0, -0.0008, 0.0))
    r_mid0, r_mid1, r_out0, r_out1 = [], [], [], []
    for k in range(segs):
        th = 2.0 * math.pi * k / segs
        ca, sa = math.cos(th), math.sin(th)
        r_mid0.append(bm.verts.new((0.55 * rad * ca, 0.0, 0.55 * rad * sa)))
        r_mid1.append(bm.verts.new((0.55 * rad * ca, -0.0008, 0.55 * rad * sa)))
        r_out0.append(bm.verts.new((rad * ca, 0.0, rad * sa)))
        r_out1.append(bm.verts.new((rad * ca, -0.0008, rad * sa)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((c1, r_mid1[k], r_mid1[kn])); bm.faces.new((r_mid1[k], r_out1[k], r_out1[kn], r_mid1[kn]))
        bm.faces.new((c0, r_mid0[kn], r_mid0[k])); bm.faces.new((r_mid0[k], r_mid0[kn], r_out0[kn], r_out0[k]))
        bm.faces.new((r_out0[k], r_out0[kn], r_out1[kn], r_out1[k]))
    loc, rot = Vector(fallback_loc), Euler(tuple(math.radians(a) for a in fallback_rot_deg), "XYZ")
    rdir_n = Vector(ray_dir).normalized()
    avg_n = -rdir_n
    s_bvh, eval_o = None, None
    if target_obj is not None:
        deps = bpy.context.evaluated_depsgraph_get()
        eval_o = target_obj.evaluated_get(deps); eval_me = eval_o.to_mesh()
        s_bvh = BVHTree.FromPolygons([v.co for v in eval_me.vertices], [list(p.vertices) for p in eval_me.polygons])
        hloc, hnorm, _, _ = s_bvh.ray_cast(Vector(ray_orig), rdir_n)
        if hloc is not None:
            n_acc = Vector((0.0, 0.0, 0.0))
            for ox in (-0.018, 0.0, 0.018):
                for oz in (-0.018, 0.0, 0.018):
                    _, sn, _, _ = s_bvh.ray_cast(Vector((ray_orig[0] + ox, ray_orig[1], ray_orig[2] + oz)), rdir_n)
                    if sn is not None:
                        n_acc += (-sn.normalized() if sn.dot(rdir_n) > 0.0 else sn.normalized())
            avg_n = n_acc.normalized() if n_acc.length > 1e-4 else (-hnorm.normalized() if hnorm.dot(rdir_n) > 0.0 else hnorm.normalized())
            loc, rot = hloc, avg_n.to_track_quat("-Y", "Z").to_euler("XYZ")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ rot.to_matrix().to_4x4(), verts=bm.verts)
    if s_bvh is not None:
        # Project along uniform `avg_n` using smooth convex chest envelope (zero local triangle crease snapping!)
        pairs = ((c0, c1, 0.0), *((r_mid0[k], r_mid1[k], 0.55) for k in range(segs)), *((r_out0[k], r_out1[k], 1.0) for k in range(segs)))
        for v0, v1, rf in pairs:
            ploc, _, _, _ = s_bvh.ray_cast(v0.co + avg_n * 0.035, -avg_n)
            s_hit = (ploc - loc).dot(avg_n) if ploc is not None else 0.0
            s_smooth = max(s_hit, -0.0022 * (rf * rf))
            tang = (v0.co - loc) - avg_n * (v0.co - loc).dot(avg_n)
            v0.co = loc + tang + avg_n * (s_smooth + offset_out)
            v1.co = v0.co + avg_n * 0.0008
        eval_o.to_mesh_clear()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    me = bpy.data.meshes.new(f"{name}_Mesh")
    if mat is not None: me.materials.append(mat)
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); ob.parent, ob.visible_shadow = parent, False
    col.objects.link(ob); return ob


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
        "shoulder.L":  ((0.0, 2.0, 1.5),     (-4.0, -7.0, -5.0),   (0.0, -3.0, -2.0)),
        "shoulder.R":  ((0.0, -2.0, -1.5),   (-4.0, 7.0, 5.0),     (0.0, 3.0, 2.0)),
        "upper_arm.L": ((-6.0, 12.0, -6.0),  (-20.0, 16.0, -12.0), (-10.0, 14.0, -8.0)),
        "upper_arm.R": ((-8.0, -12.0, 6.0),  (-20.0, -16.0, 12.0), (-12.0, -14.0, 8.0)),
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
            ls.location = (0.0, 0.0, 0.0026 * wp + 0.0008 * wr); ls.keyframe_insert("location", frame=f)
    SA.set_fcurve_interp(arm_obj, interp="BEZIER")
    for ob in lash_objs: SA.set_fcurve_interp(ob, interp="BEZIER", data_paths=("location",))


def _make_cap_bullet_hole(
    name: str, crown_obj: Any, ray_orig_w: tuple[float, float, float], ray_dir_w: tuple[float, float, float],
    is_exit: bool, mats: dict[str, Any], col: Any, cap_rig: Any,
) -> tuple[Any, Vector, bool]:
    """Build flush cap puncture: entry=clean 9mm + 4mm radial charred halo; exit=6 curled crimson flaps + 4mm charred halo."""
    mw, mwi = crown_obj.matrix_world, crown_obj.matrix_world.inverted()
    rdir_l = (mwi.to_3x3() @ Vector(ray_dir_w)).normalized()
    hit, hloc, hnorm, _ = crown_obj.ray_cast(mwi @ Vector(ray_orig_w), rdir_l)
    assert hit, f"[{name}] Bore raycast from {ray_orig_w} dir {ray_dir_w} MISSED Cap_Crown!"
    n_loc = -hnorm.normalized() if hnorm.dot(rdir_l) > 0.0 else hnorm.normalized()
    pos_w = mw @ hloc
    bm, segs = bmesh.new(), 32
    uv_lay = bm.loops.layers.uv.new("UVMap")
    r_core, r_halo, flare = (0.0064, 0.0110, 0.0046) if is_exit else (0.0052, 0.0094, 0.0)
    z_lift = 0.0006 if is_exit else 0.0005
    ctr = bm.verts.new((0.0, 0.0, z_lift))
    ring_c, ring_h, uv_u = [], [], {ctr: 0.0}
    for k in range(segs):
        th = 2.0 * math.pi * k / segs
        jag = (1.0 + 0.11 * math.sin(5.0 * th + 1.2) + 0.07 * math.cos(7.0 * th)) if is_exit else (1.0 + 0.03 * math.sin(5.0 * th) + 0.02 * math.cos(8.0 * th))
        vc = bm.verts.new((r_core * jag * math.cos(th), r_core * jag * math.sin(th), z_lift))
        vh = bm.verts.new((r_halo * math.cos(th), r_halo * math.sin(th), z_lift))
        ring_c.append(vc); ring_h.append(vh); uv_u[vc] = 0.48; uv_u[vh] = 1.0
    for k in range(segs):
        kn = (k + 1) % segs
        f0 = bm.faces.new((ctr, ring_c[k], ring_c[kn])); f0.material_index, f0.smooth = 0, True
        f1 = bm.faces.new((ring_c[k], ring_h[k], ring_h[kn], ring_c[kn])); f1.material_index, f1.smooth = 0, True
    flap_groups: list[tuple[list[Any], float]] = []
    if is_exit:  # 6 short soft organically curled smooth-shaded crimson cotton-twill flaps (<=4.6mm flare, r1<=11.4mm)
        for p in range(6):
            th, dth = 2.0 * math.pi * p / 6.0 + 0.22 * math.sin(2.1 * p), 0.36
            r0, rm = r_core * 0.94, r_core * 1.30
            r1 = min(0.0114, 0.0098 + 0.0014 * ((p * 5) % 3) / 2.0)
            z_m = flare * (0.72 + 0.14 * ((p * 3) % 3) / 2.0)
            z_t = min(0.0046, flare * (0.82 + 0.18 * ((p * 5) % 3) / 2.0))
            v0, v1 = bm.verts.new((r0 * math.cos(th - dth), r0 * math.sin(th - dth), z_lift)), bm.verts.new((r0 * math.cos(th + dth), r0 * math.sin(th + dth), z_lift))
            vm0, vm1 = bm.verts.new((rm * math.cos(th - dth * 0.78), rm * math.sin(th - dth * 0.78), z_lift + z_m)), bm.verts.new((rm * math.cos(th + dth * 0.78), rm * math.sin(th + dth * 0.78), z_lift + z_m))
            vt0, vt1 = bm.verts.new((r1 * math.cos(th - dth * 0.44), r1 * math.sin(th - dth * 0.44), z_lift + z_t)), bm.verts.new((r1 * math.cos(th + dth * 0.44), r1 * math.sin(th + dth * 0.44), z_lift + z_t))
            vtip = bm.verts.new(((r1 + 0.0005) * math.cos(th), (r1 + 0.0005) * math.sin(th), z_lift + z_t * 0.88))
            flap_groups.extend((([v0, v1], 0.0006), ([vm0, vm1], z_m), ([vt0, vt1], z_t), ([vtip], z_t * 0.88)))
            for face_vs in ((v0, v1, vm1, vm0), (vm0, vm1, vt1, vt0), (vt0, vt1, vtip)):
                fp = bm.faces.new(face_vs); fp.material_index, fp.smooth = 1, True
    xf = Matrix.Translation(hloc) @ n_loc.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
    for verts_l, lift in (([ctr], 0.0005), (ring_h, 0.0005), (ring_c, 0.0007 if is_exit else 0.0006), *flap_groups):
        for rv in verts_l:
            ok, cloc, _, _ = crown_obj.closest_point_on_mesh(rv.co)
            if ok: rv.co = cloc + n_loc * lift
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
    return ob, pos_w, bool(hit)


def build_range_dummy_and_cap(col: Any, mats: dict[str, Any], local_roots: dict[str, Any]) -> dict[str, Any]:
    """Load 1.72m tactical range dummy (`range_dummy.glb`), clean sleeves/face, rig startled recoil & 6-panel pierced cap."""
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
        ("hair", "dummy_hair", True), ("glasses", "dummy_glasses", False), ("shirt", "dummy_cloth", True),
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
        if "glasses" in low: _split_glasses_frame_and_lenses(o, _mat(mats, "polymer_frame"), _mat(mats, "dummy_glasses"))
        else: _assign_mat(o, _mat(mats, mkey)); o.visible_shadow = shd
        o.parent = bust_rig; parts.append(o)

    body_o, shirt_o = (by_role.get("body") or [None])[0], (by_role.get("shirt") or [None])[0]
    _clean_clothing_and_hair(body_o, shirt_o, (by_role.get("pants") or [None])[0], (by_role.get("hair") or [None])[0])
    _clean_face_expression(body_o, (by_role.get("brow") or [None])[0], (by_role.get("lash") or [None])[0], (by_role.get("teeth") or [None])[0])
    bpy.context.view_layer.update()

    m_dec = _mat(mats, "dummy_decal", "gold_highlight")
    decals = [_make_decal_disc("RangeDummy_Decal_Chest", shirt_o, (0.0, -0.45, 0.355), (0.0, 1.0, 0.0), (0.0, -0.152, 0.355), (-6.0, 0.0, 0.0), 0.036, m_dec, col, bust_rig)]
    arm_obj = _create_dummy_armature(col, bust_rig)
    _bind_armature_weights(arm_obj, by_role, decals)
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
    cap_xf = Matrix.Rotation(math.radians(4.5), 4, "X") @ Matrix.Diagonal((0.86, 0.92, 0.93, 1.0)) @ Matrix.Translation((0.0, -0.058, 0.0))
    crown_o = None
    for o in _import_glb("range_cap.glb"):
        if o.type != "MESH": bpy.data.objects.remove(o, do_unlink=True); continue
        for c_old in list(o.users_collection): c_old.objects.unlink(o)
        col.objects.link(o)
        _assign_mat(o, _mat(mats, "cap_strap" if "strap" in o.name.lower() else "cap_red"))
        o.matrix_world = Matrix.Identity(4); o.data.transform(cap_xf); o.data.update()
        o.parent, o.visible_shadow = cap_rig, True
        if "crown" in o.name.lower(): crown_o = o

    bpy.context.view_layer.update()
    assert crown_o is not None, "Cap_Crown missing from range_cap.glb!"
    _build_cap_seams(crown_o, _mat(mats, "cap_stitch", "cap_red"), col, cap_rig)
    h_in, entry_w, hit_in = _make_cap_bullet_hole("VFX_Cap_EntryHole", crown_o, (0.8, C.BORE_Y, C.BORE_Z), (1.0, 0.0, 0.0), False, mats, col, cap_rig)
    # Pull exit puncture forward (-Y) onto camera-facing front-right crown curvature so BOTH entry & curled exit are unmistakably visible!
    h_out, exit_w, hit_out = _make_cap_bullet_hole("VFX_Cap_ExitHole", crown_o, (2.2, -0.052, -0.002), (-1.0, 0.0, 0.0), True, mats, col, cap_rig)
    print(f"[CapSeat] seat={tuple(round(v,4) for v in seat_pos)} brow_z={brow_z:.4f} skull_z={skull_top_z:.4f} bore_above_skull={(0.0-skull_top_z)*1000:.1f}mm", flush=True)
    return {
        "dummy_root": dummy_root, "bust_rig": bust_rig, "armature": arm_obj, "parts": parts, "decals": decals,
        "cap": cap_rig, "cap_mount": cap_mount, "cap_holes": [h_in, h_out],
        "entry_pos_w": tuple(entry_w), "exit_pos_w": tuple(exit_w), "entry_hit": hit_in, "exit_hit": hit_out,
    }
