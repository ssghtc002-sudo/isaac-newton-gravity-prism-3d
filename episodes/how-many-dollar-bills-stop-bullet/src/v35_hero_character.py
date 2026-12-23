"""v35_hero_character.py — V35 Goyal S Mo Signature Hero Rig (197 bones + 20 FACS shape keys, Blender 5.3)."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master  # noqa: E402
import goyal_hero_rig_facs as hero_facs  # noqa: E402
import mpfb_characters as mc  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_rig_ik as rig_ik  # noqa: E402

try:
    import v35_contract as C  # type: ignore[import-not-found]
except Exception:  # noqa: BLE001
    C = None

_CHAR_POS: tuple[float, float, float] = tuple(getattr(C, "CHAR_POS", (0.460, 0.0, -1.655)))
_CHAR_YAW: float = float(getattr(C, "CHAR_YAW_RAD", -math.pi * 0.5))
_TOTAL_F: int = int(getattr(C, "TOTAL_FRAMES", 1188))
_MASTER_BLEND: Path = _EP_SRC.parent / "assets" / "goyal_hero_master.blend"
_HOLE_Y_CENTER: float = -0.050


def _set_in(node: Any, name: str, val: Any) -> None:
    if (s := node.inputs.get(name)) is not None and not s.is_linked: s.default_value = val


def _configure_cycles_curves(scene: Any) -> None:
    if scene is None: return
    if (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "RIBBONS"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"


def _set_q_local(rig: Any, bn: str, q: Quaternion, f: int, pq: dict[str, Quaternion]) -> None:
    if (pb := rig.pose.bones.get(bn)) is None: return
    qn = q.normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(qn) < 0.0: qn = -qn
    pq[bn] = qn.copy()
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", qn
    pb.keyframe_insert("rotation_quaternion", frame=int(f))


def _set_q(rig: Any, bn: str, rx: float, ry: float, rz: float, f: int, pq: dict[str, Quaternion]) -> None:
    if bn not in rig.pose.bones: return
    mr = rig.data.bones[bn].matrix_local.to_3x3()
    q = (mr.inverted() @ Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ").to_matrix() @ mr).to_quaternion()
    _set_q_local(rig, bn, q, f, pq)


def _bone_parent_head(obj: Any, rig: Any, local_origin: Vector) -> None:
    target_w = rig.matrix_world @ Matrix.Translation(local_origin)
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", "head"
    obj.matrix_parent_inverse, obj.matrix_basis = Matrix.Identity(4), Matrix.Identity(4)
    bpy.context.view_layer.update()
    obj.matrix_parent_inverse = obj.matrix_world.inverted() @ target_w
    bpy.context.view_layer.update()


def _build_hole_mats(local_root: Any) -> tuple[Any, Any]:
    def _mk(name: str, rgba: tuple[float, float, float, float], rgh: float, spec: float, sss: float) -> Any:
        m = bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        out, bsdf, tc, ns, bmp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeBump"))
        tc.object = local_root
        ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value = 340.0, 6.0
        bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.06, 0.0003
        for a, b in ((tc.outputs["Object"], ns.inputs["Vector"]), (ns.outputs["Fac"], bmp.inputs["Height"]), (bmp.outputs["Normal"], bsdf.inputs["Normal"]), (bsdf.outputs["BSDF"], out.inputs["Surface"])):
            nt.links.new(a, b)
        bsdf.inputs["Base Color"].default_value = rgba
        for k, v in (("Roughness", rgh), ("Specular IOR Level", spec), ("Subsurface Weight", sss), ("Subsurface Scale", 0.008), ("Subsurface Radius", (1.0, 0.36, 0.20))):
            _set_in(bsdf, k, v)
        if hasattr(bsdf, "subsurface_method"): bsdf.subsurface_method = "RANDOM_WALK_SKIN"
        return m
    return (_mk("Mat_V35_HoleBore", (0.008, 0.006, 0.006, 1.0), 0.95, 0.02, 0.0), _mk("Mat_V35_HoleSkinRim", (0.045, 0.025, 0.018, 1.0), 0.72, 0.10, 0.08))


def _build_tension_sweat_beads(rig: Any, body: Any, col: Any, total_f: int) -> list[Any]:
    """Build 2 raycast-flush glossy teardrop sweat beads on camera-facing temple & upper cheek (`f=468..960`, in-frame at `f=912..926`)."""
    mat = bpy.data.materials.new("Mat_V37_SweatBead"); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out, bsdf, trans, mix_s, lp = (nt.nodes.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeBsdfPrincipled", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeLightPath"))
    bsdf.inputs["Base Color"].default_value = (0.97, 0.99, 1.0, 1.0)
    for k, v in (("Roughness", 0.015), ("IOR", 1.333), ("Specular IOR Level", 0.85), ("Transmission Weight", 0.96), ("Coat Weight", 1.0), ("Coat Roughness", 0.01)): _set_in(bsdf, k, v)
    for a, b in ((lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"]), (bsdf.outputs["BSDF"], mix_s.inputs[1]), (trans.outputs["BSDF"], mix_s.inputs[2]), (mix_s.outputs["Shader"], out.inputs["Surface"])): nt.links.new(a, b)
    bpy.context.view_layer.update()
    eb, hole_z, beads = body.evaluated_get(bpy.context.evaluated_depsgraph_get()), -float(_CHAR_POS[2]) / max(0.5, float(rig.scale.z)), []
    for idx, (bx, bz, rad, slide_z, seat_off) in enumerate(((0.036, hole_z - 0.002, 0.0018, -0.008, 0.0002), (0.036, hole_z - 0.046, 0.0017, -0.008, 0.0018))):
        h0, p0, n0, _ = eb.ray_cast(Vector((bx, -0.30, bz)), Vector((0.0, 1.0, 0.0)), distance=0.45)
        h1, p1, n1, _ = eb.ray_cast(Vector((bx, -0.30, bz + slide_z)), Vector((0.0, 1.0, 0.0)), distance=0.45)
        nrm = n0.normalized() if h0 else Vector((0.30, -0.94, 0.14)).normalized()
        surf0 = (p0 + nrm * seat_off) if h0 else Vector((bx, -0.140, bz))
        surf1 = (p1 + n1.normalized() * seat_off) if h1 else (surf0 + Vector((0.0, 0.0, slide_z)))
        delta, rot = surf1 - surf0, Vector((0.0, -1.0, 0.0)).rotation_difference(nrm).to_matrix()
        me, bm = bpy.data.meshes.new(f"Hero_V37_SweatBead_{idx}_Mesh"), bmesh.new()
        me.materials.append(mat)
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad)
        for v in bm.verts:
            tp = 1.0 - 0.35 * max(0.0, v.co.z / max(1e-5, rad))
            v.co = rot @ Vector((v.co.x * tp, v.co.y * 0.62 * tp, v.co.z * 1.48))
        for fc in bm.faces: fc.smooth = True
        bm.normal_update(); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"Hero_V37_SweatBead_{idx}", me)
        col.objects.link(ob); _bone_parent_head(ob, rig, surf0)
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
        for fr, t in ((1, 0.0), (468, 0.0), (636, 0.28), (912, 0.90), (955, 1.0), (total_f, 0.0)):
            ob.location = (delta.x * t, delta.y * t, delta.z * t); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.keyframe_visibility(ob, [(468, 960)], total_frames=total_f)
        beads.append(ob)
    return beads


def _part_rear_hair_around_hole(hair_obj: Any, hole_origin: Vector, y_back: float, radius: float = 0.0108) -> float:
    """Part rear-scalp Curves points (y > 0.015) radially outside `radius` with smooth 7mm falloff."""
    if hair_obj is None or hair_obj.type != "CURVES": return 999.0
    pos_d = hair_obj.data.attributes["position"].data
    n_pts = len(pos_d); buf = np.empty(n_pts * 3, dtype=np.float32); pos_d.foreach_get("vector", buf)
    pts, hx, hz, r_target, r_out = buf.reshape(-1, 3), float(hole_origin.x), float(hole_origin.z), float(radius) + 0.0005, float(radius) + 0.0070
    rear, dx, dz = pts[:, 1] > 0.015, pts[:, 0] - hx, pts[:, 2] - hz
    r = np.hypot(dx, dz)
    ux, uz = np.where(r > 1e-6, dx / np.maximum(r, 1e-6), 1.0), np.where(r > 1e-6, dz / np.maximum(r, 1e-6), 0.0)
    n_c = len(hair_obj.data.curves)
    if n_c > 0 and n_pts % n_c == 0:
        k = n_pts // n_c; p3, r3, rear3 = pts.reshape(n_c, k, 3), r.reshape(n_c, k), rear.reshape(n_c, k)
        hit_c = np.any(rear3 & (r3 < r_target + 0.0015), axis=1)
        if np.any(hit_c):
            mx, mz = p3[hit_c, :, 0].mean(axis=1) - hx, p3[hit_c, :, 2].mean(axis=1) - hz
            ml = np.hypot(mx, mz)
            cx, cz = np.where(ml > 1e-5, mx / np.maximum(ml, 1e-5), 1.0)[:, None], np.where(ml > 1e-5, mz / np.maximum(ml, 1e-5), 0.0)[:, None]
            ux3, uz3, dx3, dz3 = ux.reshape(n_c, k), uz.reshape(n_c, k), dx.reshape(n_c, k), dz.reshape(n_c, k)
            flip = (dx3[hit_c] * cx + dz3[hit_c] * cz) < (0.50 * r3[hit_c])
            bx, bz = dx3[hit_c] + (r3[hit_c] + 0.008) * cx, dz3[hit_c] + (r3[hit_c] + 0.008) * cz
            bl = np.maximum(np.hypot(bx, bz), 1e-6)
            ux3[hit_c], uz3[hit_c] = np.where(flip, bx / bl, ux3[hit_c]), np.where(flip, bz / bl, uz3[hit_c])
    mask = rear & (r < r_out)
    if np.any(mask):
        s = np.clip(1.0 - r[mask] / r_out, 0.0, 1.0)
        new_r = r[mask] + r_target * (s * s * (3.0 - 2.0 * s))
        pts[mask, 0], pts[mask, 2] = hx + ux[mask] * new_r, hz + uz[mask] * new_r
        pts[mask, 1] = np.minimum(pts[mask, 1], float(y_back) + 0.006) - (new_r * new_r - r[mask] * r[mask]) / 0.19
        pos_d.foreach_set("vector", pts.astype(np.float32).ravel()); hair_obj.data.update_tag()
    r_after = np.hypot(pts[:, 0] - hx, pts[:, 2] - hz)
    return float(r_after[rear].min()) if np.any(rear) else 999.0


def _build_head_through_hole(rig: Any, body: Any, scalp_cap: Any, hair: Any, col: Any, local_root: Any, total_f: int) -> dict[str, Any]:
    """Real 3D 48-seg Boolean through-hole (`f=148..248`, static 1.0 scale, MB off) + raycast-flush tunnel."""
    hole_z = -float(_CHAR_POS[2]) / max(0.5, float(rig.scale.z))
    hole_origin = Vector((0.0, _HOLE_Y_CENTER, hole_z))
    bpy.context.view_layer.update()
    eb = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    _ry = lambda px, pz, sy, dy, fb: float(r[1].y) if (r := eb.ray_cast(Vector((px, sy, pz)), Vector((0.0, dy, 0.0)), distance=0.60))[0] else fb
    y_front, y_back = _ry(0.0, hole_z, -0.35, 1.0, -0.1558), _ry(0.0, hole_z, 0.35, -1.0, 0.0455)
    me_c, bm = bpy.data.meshes.new("V35_HeadHoleCutter_Mesh"), bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.0112, radius2=0.0112, depth=0.34, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    bm.normal_update(); bm.to_mesh(me_c); bm.free()
    cutter = bpy.data.objects.new("V35_HeadHoleCutter", me_c)
    col.objects.link(cutter); _bone_parent_head(cutter, rig, hole_origin); cutter.hide_render = cutter.hide_viewport = True

    mat_bore, mat_rim = _build_hole_mats(local_root)
    me_t = bpy.data.meshes.new("V35_HeadHoleTunnel_Mesh"); me_t.materials.append(mat_bore); me_t.materials.append(mat_rim)
    bm_t, segs = bmesh.new(), 48
    y_ends = [(max(y_front, _ry(0.0116 * math.cos(a := 2.0 * math.pi * k / segs), hole_z + 0.0116 * math.sin(a), -0.35, 1.0, y_front)) + 0.0004 - _HOLE_Y_CENTER,
               min(y_back, _ry(0.0116 * math.cos(a), hole_z + 0.0116 * math.sin(a), 0.35, -1.0, y_back)) - 0.0008 - _HOLE_Y_CENTER) for k in range(segs)]
    prof = ((0, 0.0012, 0.0102), (0, 0.0003, 0.0106), (0, 0.0, 0.0112), (0, 0.0008, 0.0120), (0, 0.0140, 0.0118), (1, -0.0140, 0.0118), (1, -0.0008, 0.0120), (1, 0.0, 0.0112), (1, -0.0003, 0.0106), (1, -0.0012, 0.0102), (1, -0.0140, 0.0102), (0, 0.0140, 0.0102))
    rings = [[bm_t.verts.new((r * math.cos(2.0 * math.pi * k / segs), y_ends[k][ei] + dy, r * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)] for ei, dy, r in prof]
    for i in range(len(rings)):
        r0, r1, is_rim = rings[i], rings[(i + 1) % len(rings)], i in (0, 1, 2, 6, 7, 8)
        for k in range(segs):
            fc = bm_t.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
            fc.smooth, fc.material_index = True, (1 if is_rim else 0)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces); bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free()
    tunnel = bpy.data.objects.new("V35_HeadHoleTunnel", me_t)
    col.objects.link(tunnel); _bone_parent_head(tunnel, rig, hole_origin)
    for ob in (tunnel, cutter):
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False

    bool_mods: list[tuple[Any, Any]] = []
    for target in (body, scalp_cap):
        if target is None or target.type != "MESH": continue
        mod = target.modifiers.new("V35_HeadHoleBool", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "FLOAT", cutter
        bool_mods.append((target, mod))
    cutter.scale = tunnel.scale = (1.0, 1.0, 1.0)
    SA.keyframe_visibility(tunnel, [(148, 248)], total_frames=total_f)
    for target, mod in bool_mods:
        dp_r, dp_v = f'modifiers["{mod.name}"].show_render', f'modifiers["{mod.name}"].show_viewport'
        for fr, vis in ((1, False), (147, False), (148, True), (248, True), (249, False), (total_f, False)):
            mod.show_render = mod.show_viewport = vis
            target.keyframe_insert(dp_r, frame=fr); target.keyframe_insert(dp_v, frame=fr)
        ad = getattr(target, "animation_data", None)
        for fc in SA.iter_action_fcurves(getattr(ad, "action", None), getattr(ad, "action_slot", None)):
            if fc.data_path in (dp_r, dp_v):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

    min_hair_dist = _part_rear_hair_around_hole(hair, hole_origin, y_back, radius=0.0108)
    t_y0, t_y1 = min(v.co.y for v in me_t.vertices) + _HOLE_Y_CENTER, max(v.co.y for v in me_t.vertices) + _HOLE_Y_CENTER
    return {"cutter": cutter, "tunnel": tunnel, "bool_mods": [m for _, m in bool_mods], "hole_local_origin": hole_origin, "y_front": y_front, "y_back": y_back, "tunnel_y0": t_y0, "tunnel_y1": t_y1, "min_rear_hair_dist_m": min_hair_dist}


def _apply_thumbs_up_fingers(rig: Any, side: str, f: int) -> None:
    """Curl fingers 2..5 into a natural fist (58/68/48 deg, zero dorsal poke-through) and extend thumb UP (+Z)."""
    spec = [(f"finger{fi}-{s}.{side}", deg) for fi in (2, 3, 4, 5) for s, deg in ((1, 58.0), (2, 68.0), (3, 48.0))]
    spec += [(f"finger1-{s}.{side}", a) for s, a in ((1, -38.0), (2, -14.0), (3, -8.0))]
    for bn, deg in spec:
        if (pb := rig.pose.bones.get(bn)) is not None:
            pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg), 0.0, 0.0), "XYZ")
            pb.keyframe_insert("rotation_euler", frame=int(f))


def _pose_thumbs_up_arm_l(rig: Any, f: int, pq: dict[str, Quaternion], dz: float = 0.0) -> None:
    """Solve zero-occlusion foreground Left-arm Thumbs-Up IK + heroic side-profile forearm/wrist roll."""
    q_id = Quaternion((1.0, 0.0, 0.0, 0.0))
    for bn in ("upperarm01.L", "upperarm02.L", "lowerarm01.L", "lowerarm02.L", "wrist.L"):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", q_id.copy()
    _set_q(rig, "clavicle.L", 4.5, -5.0, -2.5, f, pq)
    bpy.context.view_layer.update()
    rig_ik.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", (0.365, -0.275, -0.145 + dz), (1.25, -0.40, -0.75), twist_names=("upperarm02.L", "lowerarm02.L"), prev_quats=pq, frame=f)
    _set_q_local(rig, "lowerarm02.L", Euler((0.0, math.radians(-56.0), 0.0), "XYZ").to_quaternion(), f, pq)
    _set_q_local(rig, "wrist.L", Euler((math.radians(-12.0), math.radians(-64.0), math.radians(22.0)), "XYZ").to_quaternion(), f, pq)


def _key_beat(
    rig: Any, body: Any, f: int, pq: dict[str, Quaternion], facs: dict[str, float] | None = None, *,
    spine: float = 0.0, neck: float = 0.0, neck_yaw: float = 0.0, head: tuple[float, float, float] = (0.0, 0.0, 0.0),
    clav: float = 1.5, arm_lift: float = 0.0, upperarm: tuple[float, float] = (12.0, 34.0), lowerarm: float = 20.0,
    thumbs_up_dz: float | None = None, jaw: float = 0.0, eye_conv: float = 0.7, eye_yaw: float = 0.0, eye_p: float = 0.0,
    lid_l: tuple[float, float] | float = (0.0, 0.0), lid_r: tuple[float, float] | float = (0.0, 0.0), breath: float = 0.0,
) -> None:
    ll_u, ll_d = lid_l if isinstance(lid_l, tuple) else (float(lid_l), 0.0)
    lr_u, lr_d = lid_r if isinstance(lid_r, tuple) else (float(lid_r), 0.0)
    q_id = Quaternion((1.0, 0.0, 0.0, 0.0))
    bones: list[tuple[str, float, float, float]] = [
        ("spine02", spine + breath * 0.6, 0.0, 0.0), ("spine03", breath * 0.8, 0.0, 0.0),
        ("neck01", neck, 0.0, neck_yaw), ("head", *head),
        ("clavicle.R", clav, arm_lift, 2.0), ("upperarm01.R", upperarm[0], -upperarm[1], 0.0), ("lowerarm01.R", lowerarm, 0.0, 0.0),
        ("jaw", max(0.0, min(14.0, jaw)), 0.0, 0.0), ("eye.L", eye_p, 0.0, eye_yaw - eye_conv), ("eye.R", eye_p, 0.0, eye_yaw + eye_conv),
        ("orbicularis03.L", ll_u, 0.0, 0.0), ("orbicularis04.L", ll_d, 0.0, 0.0), ("orbicularis03.R", lr_u, 0.0, 0.0), ("orbicularis04.R", lr_d, 0.0, 0.0),
    ]
    if thumbs_up_dz is None:
        bones.extend((("clavicle.L", clav, -arm_lift, -2.0), ("upperarm01.L", upperarm[0], upperarm[1], 0.0), ("lowerarm01.L", lowerarm, 0.0, 0.0)))
    for bn, rx, ry, rz in bones: _set_q(rig, bn, rx, ry, rz, f, pq)
    if thumbs_up_dz is None:
        for bn in ("upperarm02.L", "lowerarm02.L", "wrist.L"): _set_q_local(rig, bn, q_id, f, pq)
    else:
        _pose_thumbs_up_arm_l(rig, f, pq, dz=thumbs_up_dz)
    src = facs or {}
    hero_facs.keyframe_facs_values(body, {k: float(src.get(k, 0.0)) for k in hero_facs.FACS_KEY_NAMES}, f)


def _animate_timeline(rig: Any, body: Any, total_f: int) -> float:
    rig.animation_data_clear()
    if body.data.shape_keys and body.data.shape_keys.animation_data: body.data.shape_keys.animation_data_clear()
    bpy.context.view_layer.update()
    conv_deg, pq = 4.5, {}
    f_shock = {"FACS_EyeWide_L": 1.0, "FACS_EyeWide_R": 1.0, "FACS_BrowUp_Inner": 1.0, "FACS_BrowUp_Outer": 0.92, "FACS_JawOpen_Gasp": 0.95, "FACS_NostrilFlare": 0.90, "FACS_NeckTension": 0.90}
    p_transit = dict(spine=0.0, neck=0.0, head=(-1.5, 0.0, 0.0), clav=5.5, arm_lift=6.0, lowerarm=-12.0, jaw=10.5, eye_conv=0.4, lid_l=(-6.5, -0.5), lid_r=(-6.5, -0.5))
    p_shock = dict(spine=0.0, neck=-0.5, head=(-1.8, 0.0, 0.0), clav=6.8, arm_lift=8.5, lowerarm=-18.0, jaw=11.0, eye_conv=0.4, lid_l=(-6.5, -0.5), lid_r=(-6.5, -0.5))
    f_brace = {"FACS_Blink_Both": 1.05, "FACS_BrowFurrow": 1.05, "FACS_NoseScrunch": 0.78, "FACS_LipPress": 0.96, "FACS_NeckTension": 0.72, "FACS_CheekSquint_L": 0.30, "FACS_CheekSquint_R": 0.30}
    p_brace = dict(spine=-3.2, neck=-1.8, head=(-4.2, 0.0, 0.0), clav=6.5, arm_lift=3.0, upperarm=(14.0, 32.0), lowerarm=20.0, jaw=0.5, lid_l=(4.0, -1.0), lid_r=(4.0, -1.0))
    f_fl1 = {**f_brace, "FACS_Blink_Both": 1.12, "FACS_BrowFurrow": 1.12, "FACS_NoseScrunch": 0.90, "FACS_LipPress": 1.05, "FACS_NeckTension": 0.90, "FACS_CheekSquint_L": 0.44, "FACS_CheekSquint_R": 0.44}
    f_fl2 = {**f_brace, "FACS_Blink_Both": 1.12, "FACS_BrowFurrow": 1.12, "FACS_NoseScrunch": 0.92, "FACS_LipPress": 1.04, "FACS_NeckTension": 0.92, "FACS_CheekSquint_L": 0.46, "FACS_CheekSquint_R": 0.46}
    f_peek = {"FACS_Wink_R": 1.0, "FACS_EyeWide_L": 0.82, "FACS_BrowUp_Outer": 0.95, "FACS_CheekSquint_R": 0.35, "FACS_Smirk_Cheeky": 0.38, "FACS_LipPart_Teeth": 0.14}
    p_peek = dict(spine=0.3, neck=-0.6, neck_yaw=7.5, head=(-5.0, 4.5, 22.0), clav=1.2, jaw=0.5, eye_conv=4.5, eye_p=-1.5, lid_l=(-6.5, 0.5), lid_r=(4.0, 0.0))
    f_dt = {"FACS_EyeWide_L": 0.90, "FACS_EyeWide_R": 0.90, "FACS_BrowUp_Inner": 0.72, "FACS_BrowUp_Outer": 0.62, "FACS_Smile_Big": 0.40, "FACS_LipPart_Teeth": 0.30}
    p_dt = dict(spine=-0.4, neck=-1.4, neck_yaw=7.0, head=(-6.5, -1.5, 20.0), clav=2.0, jaw=4.0, eye_conv=3.0, eye_yaw=10.0, eye_p=1.2, lid_l=(-6.5, -0.2), lid_r=(-6.5, -0.2))
    f_pay = {"FACS_Smile_Big": 0.72, "FACS_Smirk_Cheeky": 0.0, "FACS_LipPress": 1.0, "FACS_EyeWide_L": 0.16, "FACS_EyeWide_R": 0.16, "FACS_CheekSquint_L": 0.12, "FACS_CheekSquint_R": 0.12, "FACS_BrowUp_Inner": 0.16, "FACS_BrowUp_Outer": 0.44, "FACS_LipPart_Teeth": 0.0}
    p_pay = dict(spine=0.4, neck=-0.6, neck_yaw=8.0, head=(-2.5, -2.0, 24.0), clav=1.2, upperarm=(3.0, 31.0), jaw=0.0, eye_conv=0.4, eye_yaw=13.0, eye_p=-4.5, lid_l=(-3.4, 0.0), lid_r=(-3.4, 0.0), thumbs_up_dz=0.0)
    f_coffin = {"FACS_Wink_R": 0.96, "FACS_EyeWide_L": 0.22, "FACS_Smile_Big": 0.78, "FACS_Smirk_Cheeky": 0.24, "FACS_BrowUp_Outer": 0.55, "FACS_CheekSquint_L": 0.14, "FACS_CheekSquint_R": 0.14, "FACS_LipPart_Teeth": 0.18}
    p_coffin = dict(spine=0.5, neck=-0.4, neck_yaw=5.0, head=(-1.5, 4.5, 13.0), clav=1.2, upperarm=(3.0, 31.0), jaw=0.6, eye_conv=0.8, eye_yaw=-8.0, eye_p=1.0, lid_l=(-6.2, -0.5), lid_r=(3.0, 0.0), thumbs_up_dz=0.010)

    beats: tuple[tuple[int, dict[str, float], dict[str, Any]], ...] = (
        (1, {}, dict(breath=0.0)), (64, {}, dict(breath=0.8)), (68, {"FACS_Blink_Both": 1.0}, dict(breath=0.8)), (73, {}, dict(breath=0.7)),
        (132, {"FACS_BrowUp_Inner": 0.16, "FACS_BrowUp_Outer": 0.14}, dict(breath=-0.5)),
        (145, {"FACS_EyeWide_L": 0.64, "FACS_EyeWide_R": 0.64, "FACS_BrowUp_Inner": 0.60, "FACS_BrowUp_Outer": 0.48, "FACS_JawOpen_Gasp": 0.48, "FACS_NostrilFlare": 0.45}, dict(spine=0.0, neck=0.0, head=(-1.5, 0.0, 0.0), clav=2.8, arm_lift=2.5, lowerarm=4.0, jaw=3.6, eye_conv=0.5, lid_l=(-4.0, 0.0), lid_r=(-4.0, 0.0))),
        (148, {**f_shock, "FACS_JawOpen_Gasp": 0.96}, {**p_transit, "clav": 4.8, "arm_lift": 5.0, "lowerarm": -8.0, "jaw": 9.5}),
        (152, f_shock, p_transit), (162, f_shock, {**p_transit, "clav": 5.8, "arm_lift": 6.5, "lowerarm": -14.0}),
        (174, f_shock, p_shock), (182, f_shock, {**p_shock, "head": (-1.9, 0.0, 0.0)}), (204, f_shock, p_shock), (212, f_shock, p_shock),
        (234, f_shock, p_transit),
        (244, {**f_shock, "FACS_JawOpen_Gasp": 0.78}, {**p_transit, "clav": 4.4, "arm_lift": 4.5, "lowerarm": -6.0, "jaw": 8.0}),
        (252, {"FACS_EyeWide_L": 0.28, "FACS_EyeWide_R": 0.28, "FACS_BrowUp_Inner": 0.24, "FACS_JawOpen_Gasp": 0.20, "FACS_NostrilFlare": 0.18}, dict(spine=0.0, neck=0.0, head=(-1.5, 0.0, 0.0), clav=2.0, arm_lift=1.5, lowerarm=10.0, jaw=2.2, eye_conv=0.6)),
        (334, {}, dict(breath=0.3)), (338, {"FACS_Blink_Both": 1.0}, dict(breath=0.3)), (342, {}, dict(breath=0.2)),
        (366, f_brace, p_brace), (468, f_brace, {**p_brace, "spine": -3.4, "clav": 6.8, "arm_lift": 3.2}), (630, f_brace, p_brace),
        (636, f_fl1, {**p_brace, "spine": -4.4, "neck": -2.8, "head": (-6.0, 0.0, 0.0), "clav": 7.6, "arm_lift": 3.5, "jaw": 1.2}),
        (652, f_brace, p_brace), (816, f_brace, p_brace),
        (822, {**f_fl1, "FACS_NoseScrunch": 0.84}, {**p_brace, "spine": -3.8, "neck": -2.2, "head": (-5.0, 0.0, 0.0), "clav": 7.2, "arm_lift": 3.2, "jaw": 1.0}),
        (838, f_brace, p_brace), (904, f_brace, p_brace),
        (912, f_fl2, {**p_brace, "spine": -4.5, "neck": -3.0, "head": (-6.4, 0.0, 0.0), "clav": 7.8, "arm_lift": 3.6, "jaw": 1.4}),
        (935, {**f_brace, "FACS_BrowFurrow": 0.82, "FACS_LipPress": 0.75}, {**p_brace, "spine": -2.4, "clav": 5.5, "arm_lift": 2.4}),
        (946, {"FACS_JawOpen_Gasp": 0.82, "FACS_NostrilFlare": 0.85, "FACS_BrowUp_Inner": 0.68, "FACS_Blink_Both": 0.22}, dict(spine=0.4, neck=-0.4, head=(-1.0, 0.0, 0.0), clav=1.5, arm_lift=1.2, lowerarm=-8.0, jaw=7.5)),
        (975, {"FACS_Wink_R": 0.45, "FACS_BrowUp_Outer": 0.35, "FACS_CheekSquint_R": 0.18}, dict(spine=0.2, neck=-0.2, neck_yaw=3.5, head=(-2.4, 1.5, 11.0), clav=1.2, jaw=0.8, eye_conv=2.0, eye_p=-0.8)),
        (1005, f_peek, p_peek), (1020, f_peek, p_peek), (1038, f_peek, {**p_peek, "eye_conv": 5.0}),
        (1048, f_dt, p_dt), (1064, f_dt, {**p_dt, "head": (-5.8, -1.5, 21.0), "jaw": 3.4}),
        (1078, f_pay, {**p_pay, "spine": 0.3, "thumbs_up_dz": -0.006}),
        (1083, {**f_pay, "FACS_BrowUp_Inner": 0.34}, {**p_pay, "head": (-0.7, -2.0, 24.0), "breath": 1.0, "thumbs_up_dz": -0.003}),
        (1095, f_pay, p_pay), (1122, f_pay, {**p_pay, "spine": 0.2, "breath": -0.5, "thumbs_up_dz": 0.004}),
        (1145, f_coffin, p_coffin), (1160, f_coffin, {**p_coffin, "breath": 0.35, "thumbs_up_dz": 0.010}),
        (1168, {"FACS_Smile_Big": 0.24, "FACS_Smirk_Cheeky": 0.20}, dict(spine=0.1, neck=0.0, neck_yaw=2.5, head=(-1.0, 0.5, 5.5), clav=1.2, jaw=0.4, eye_conv=1.4, eye_yaw=-3.0)),
        (1178, {}, dict(breath=0.1)), (total_f, {}, dict(breath=0.0)),
    )
    for fr, facs, kw in beats: _key_beat(rig, body, fr, pq, facs, **kw)
    for side in ("L", "R"):
        for fr in (1, 132, 252, 970, 1064, 1174, total_f): mc.apply_hand_gesture(rig, side, "relaxed", frame=fr)
        for fr in (152, 212): mc.apply_hand_gesture(rig, side, "shock", frame=fr)
    for fr in (1078, 1095, 1145, 1160): _apply_thumbs_up_fingers(rig, "L", fr)
    for fr, dx in ((1, 0.0), (974, 0.0), (1010, 0.022), (1162, 0.022), (total_f, 0.0)):
        rig.location = Vector((_CHAR_POS[0] + dx, _CHAR_POS[1], _CHAR_POS[2])); rig.keyframe_insert("location", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")
    return conv_deg


def build_v35_casual_character(scene: Any, col: Any, local_root: Any = None) -> dict[str, Any]:
    """Load Goyal S Mo Signature Hero Rig (`goyal_hero_master.blend`), add V35 through-hole, sweat beads & 197-bone/20-FACS acting."""
    _configure_cycles_curves(scene)
    total_f = int(getattr(C, "TOTAL_FRAMES", _TOTAL_F))
    hero = hero_master.load_goyal_hero_master(col, pos=_CHAR_POS, yaw_rad=_CHAR_YAW, blend_path=_MASTER_BLEND)
    rig, body = hero["rig"], hero["body"]
    hero_facs.build_goyal_facs_shapekeys(body, rig)
    rig_ik.force_rigify_fk_arms(rig)
    for ob in [hero.get(k) for k in ("body", "hair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    root_ref = local_root if local_root is not None else rig
    hole_objs = _build_head_through_hole(rig, body, hero.get("scalp_cap"), hero.get("hair"), col, root_ref, total_f)
    sweat_beads = _build_tension_sweat_beads(rig, body, col, total_f)
    conv_deg = _animate_timeline(rig, body, total_f)
    if scene is not None: scene.frame_set(1)
    bpy.context.view_layer.update()
    parts = {k: hero[k] for k in ("eyes", "teeth", "hair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}
    parts["sweat_beads"] = sweat_beads
    if len(tms := hero.get("tear_meniscus") or []) >= 2: parts["tear_meniscus_l"], parts["tear_meniscus_r"] = tms[0], tms[1]
    el, er = rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector((0.331, 0.0, -0.027))
    return {"rig": rig, "body": body, "parts": parts, "hole_objs": hole_objs, "sweat_beads": sweat_beads, "eye_mid": eye_mid, "cross_eye_deg": conv_deg, "is_goyal_master": True}
