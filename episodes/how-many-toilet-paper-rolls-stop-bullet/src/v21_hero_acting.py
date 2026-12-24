"""v21_hero_acting.py — S3-11 V21 Seated Hero Master Rig, Grounded Eye-Pop, Coaxial Tunnel & Teardrop Sweat (<= 310 lines)."""
from __future__ import annotations

from collections import deque
import math, sys
from pathlib import Path
from typing import Any
import bmesh, bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build_goyal_hero_master as hero_master, goyal_hero_rig_facs as hero_facs  # noqa: E402
import studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E402
import v21_hero_hair_polish as hair_polish, v21_hero_poses as hero_poses, v21_hero_shaders as hero_shaders, v21_tp_contract as C  # noqa: E402

_HOLE_RADIUS, _COAX_PITCH = 0.0185, -2.3
_EYE_CTR_L, _EYE_CTR_R = Vector((0.0305, -0.1381, 1.6417)), Vector((-0.0305, -0.1381, 1.6417))
_STRIP_VGS = ("oculi01.L", "oculi01.R", "orbicularis03.L", "orbicularis03.R", "orbicularis04.L", "orbicularis04.R")
_F224_FACS = {"FACS_EyeWide_L": 1.18, "FACS_EyeWide_R": 1.18, "FACS_BrowUp_Inner": 1.28, "FACS_BrowUp_Outer": 1.18, "FACS_JawOpen_Gasp": 1.18, "FACS_NostrilFlare": 0.98, "FACS_NeckTension": 1.12}
_CATCH_FACS = {"FACS_EyeWide_L": 0.52, "FACS_EyeWide_R": 0.52, "FACS_CheekSquint_L": 0.28, "FACS_CheekSquint_R": 0.28, "FACS_BrowUp_Inner": 1.10, "FACS_BrowUp_Outer": 0.75, "FACS_BrowFurrow": 0.12, "FACS_JawOpen_Gasp": 0.52, "FACS_NostrilFlare": 0.78, "FACS_NeckTension": 0.88}


def _resolve_master_blend() -> Path:
    for p in (_EP_SRC.parent / "assets" / "goyal_hero_master.blend", _EP_SRC.parents[2] / "assets" / "goyal_hero_master.blend", Path("/opt/newton_repo/assets/goyal_hero_master.blend")):
        if p.is_file(): return p
    return _EP_SRC.parent / "assets" / "goyal_hero_master.blend"


def _configure_cycles_curves(scene: Any) -> None:
    if scene is None: return
    if (cc := getattr(scene, "cycles_curves", None)) is not None:
        if hasattr(cc, "shape"): cc.shape = "THICK"
        if hasattr(cc, "subdivisions"): cc.subdivisions = 2
    if hasattr(scene.render, "hair_type"): scene.render.hair_type = "STRAND"


def _move_before_arm(obj: Any, mod: Any) -> None:
    ai = next((i for i, m in enumerate(obj.modifiers) if m.type == "ARMATURE"), None)
    ci = next((i for i, m in enumerate(obj.modifiers) if m == mod), None)
    if ai is not None and ci is not None and ci > ai: obj.modifiers.move(ci, ai)


def _ensure_underclothes_shrink(body: Any) -> Any:
    """Keep UnderClothes_Shrink (-0.011) active BEFORE Armature; fade smoothly to 0 in open front V-neck."""
    mod = body.modifiers.get("UnderClothes_Shrink")
    if mod is None: mod = rig_ik.apply_underclothes_shrink(body, strength=-0.011, mod_name="UnderClothes_Shrink")
    else: mod.strength, mod.show_viewport, mod.show_render = -0.011, True, True; _move_before_arm(body, mod)
    if mod is not None and (vg := body.vertex_groups.get(mod.vertex_group)) is not None and not body.get("_v21_vneck_unshrunk"):
        for v in body.data.vertices:
            if v.co.z > 1.390 and abs(v.co.x) < 0.072 and v.co.y < -0.012:
                w0 = next((g.weight for g in v.groups if g.group == vg.index), 0.0)
                if w0 > 1e-4:
                    f_vn = C.smoothstep(1.390, 1.435, float(v.co.z)) * (1.0 - C.smoothstep(0.042, 0.072, abs(float(v.co.x)))) * C.smoothstep(-0.012, -0.045, float(v.co.y))
                    vg.add([v.index], w0 * (1.0 - f_vn), "REPLACE")
        body["_v21_vneck_unshrunk"] = True
    return mod


def _radial_shrink_mesh(ob: Any, z0: float, z1: float, shrink_m: float, *, strip_upper_comps: bool = False, keep_main: bool = True, strip_z: float | None = None, top_shrink_m: float = 0.0) -> dict[str, int]:
    """Strip detached upper-waist components & radially shrink verts toward (0,-0.02,z) with optional upper-waistband extra tuck."""
    if ob is None or ob.type != "MESH" or ob.get("_v21_rad_shrunk"): return {"deleted_verts": 0, "shrunk_verts": 0}
    if (old_m := ob.modifiers.get("UnderShirt_JeansShrink")) is not None: ob.modifiers.remove(old_m)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table(); del_cnt = 0
    if strip_upper_comps:
        vis: set[int] = set(); comps: list[list[Any]] = []
        for v in bm.verts:
            if v.index in vis: continue
            q, comp = deque([v]), []; vis.add(v.index)
            while q:
                cur = q.popleft(); comp.append(cur)
                for e in cur.link_edges:
                    if (ov := e.other_vert(cur)).index not in vis: vis.add(ov.index); q.append(ov)
            comps.append(comp)
        comps.sort(key=len, reverse=True); z_cut = float(z0 if strip_z is None else strip_z)
        to_del = [u for c in (comps[1:] if keep_main else comps) if (sum(v.co.z for v in c) / max(1, len(c))) > z_cut for u in c]
        if to_del: del_cnt = len(to_del); bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    shr_cnt, span = 0, max(1e-5, z1 - z0)
    for v in bm.verts:
        if (z := float(v.co.z)) <= z0: continue
        u = 1.0 if z1 <= z0 else min(1.0, (z - z0) / span); w = u * u * (3.0 - 2.0 * u)
        sh = float(shrink_m) * w + (float(top_shrink_m) * C.smoothstep(z1, z1 + 0.06, z) if top_shrink_m > 0.0 else 0.0)
        dx, dy = float(v.co.x), float(v.co.y) + 0.02; r = math.hypot(dx, dy)
        if r > 1e-5: sc = max(0.02, r - sh) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc; shr_cnt += 1
    bm.normal_update(); bm.to_mesh(ob.data); bm.free(); ob.data.update(); ob["_v21_rad_shrunk"] = True
    return {"deleted_verts": del_cnt, "shrunk_verts": shr_cnt}


def _ensure_under_shirt_jeans_shrink(jeans: Any, jeans_stitch: Any, undershirt: Any = None, shirt: Any = None) -> dict[str, Any]:
    """Strip waist loops, preserve crotch (z0=0.945, shrink=6mm), lift shirt hem (+48mm), widen collar tuck & drop/tuck undershirt neck (-32mm)."""
    st = {
        "jeans": _radial_shrink_mesh(jeans, 0.925, 0.995, 0.012, strip_upper_comps=True, keep_main=True, strip_z=0.85, top_shrink_m=0.030),
        "jeans_stitch": _radial_shrink_mesh(jeans_stitch, 0.925, 0.995, 0.014, strip_upper_comps=True, keep_main=False, strip_z=0.85, top_shrink_m=0.030),
        "undershirt": _radial_shrink_mesh(undershirt, 0.88, 0.88, 0.008, strip_upper_comps=False),
        "shirt_hem_lifted": 0, "shirt_collar_tucked": 0, "undershirt_neck_dropped": 0,
    }
    if shirt is not None and shirt.type == "MESH" and not shirt.get("_v21_hem_smoothed"):
        bm = bmesh.new(); bm.from_mesh(shirt.data); cnt, c_cnt = 0, 0
        for v in bm.verts:
            if v.co.y < -0.05 and abs(v.co.x) < 0.16 and v.co.z < 0.945:
                w = (1.0 - C.smoothstep(0.0, 0.16, abs(float(v.co.x)))) * (1.0 - C.smoothstep(0.868, 0.945, float(v.co.z)))
                if w > 1e-4: v.co.z += 0.048 * w; v.co.y -= 0.012 * w; cnt += 1
            elif v.co.y > 0.00 and v.co.z < 0.975:
                wr = C.smoothstep(0.00, 0.080, float(v.co.y)) * (1.0 - C.smoothstep(0.900, 0.975, float(v.co.z)))
                if wr > 1e-4:
                    v.co.z += 0.038 * wr; dx, dy = float(v.co.x), float(v.co.y) + 0.02; r = math.hypot(dx, dy)
                    if r > 1e-5: sc = (r + 0.010 * wr) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc
                    cnt += 1
            elif v.co.z > 1.445 and abs(v.co.x) < 0.145:
                z0_c, ax0_c, y0_c = float(v.co.z), abs(float(v.co.x)), float(v.co.y)
                w_col = C.smoothstep(1.445, 1.500, z0_c) * (1.0 - C.smoothstep(0.095, 0.145, ax0_c))
                if w_col > 1e-4:
                    w_bk = C.smoothstep(0.008, 0.032, y0_c); z_cap = 1.512 * (1.0 - w_bk) + 1.498 * w_bk
                    if z0_c > z_cap: v.co.z = z_cap + (z0_c - z_cap) * (0.38 * (1.0 - w_bk) + 0.18 * w_bk)
                    if y0_c > -0.065:
                        wy = C.smoothstep(-0.065, -0.020, y0_c); dx, dy = float(v.co.x), y0_c + 0.026; r = math.hypot(dx, dy)
                        if r > 1e-5:
                            w_r = w_col * wy; r_floor = 0.072 * (1.0 - w_bk) + 0.058 * w_bk
                            r_tgt = max(r + 0.004 * w_r * (1.0 - w_bk), r_floor * w_r + r * (1.0 - w_r))
                            sc = r_tgt / r; v.co.x, v.co.y = dx * sc, -0.026 + dy * sc
                    c_cnt += 1
        bm.normal_update(); bm.to_mesh(shirt.data); bm.free(); shirt.data.update(); shirt["_v21_hem_smoothed"] = True
        st["shirt_hem_lifted"], st["shirt_collar_tucked"] = cnt, c_cnt
    if undershirt is not None and undershirt.type == "MESH" and not undershirt.get("_v21_us_neck_dropped"):
        bm_u = bmesh.new(); bm_u.from_mesh(undershirt.data); u_cnt = 0
        for v in bm_u.verts:
            z0_u = float(v.co.z)
            if (wu := C.smoothstep(1.360, 1.430, z0_u)) > 1e-4:
                v.co.z -= 0.032 * wu
                v.co.y += 0.006 * wu * C.smoothstep(0.0, 0.02, -float(v.co.y))
                if (wr := C.smoothstep(1.380, 1.435, z0_u)) > 1e-4:
                    dx, dy = float(v.co.x), float(v.co.y) + 0.02; r = math.hypot(dx, dy)
                    if r > 1e-5: sc = max(0.02, r - 0.012 * wr) / r; v.co.x, v.co.y = dx * sc, -0.02 + dy * sc
                u_cnt += 1
        bm_u.normal_update(); bm_u.to_mesh(undershirt.data); bm_u.free(); undershirt.data.update(); undershirt["_v21_us_neck_dropped"] = True
        st["undershirt_neck_dropped"] = u_cnt
    return st


def _ensure_shadow_free_eyes(hero: dict[str, Any]) -> None:
    targets = [hero.get("eyes"), hero.get("lashes"), hero.get("brows")] + list(hero.get("tear_meniscus") or ()) + [o for o in (hero.get("objects") or ()) if o and ("lash" in o.name.lower() or "brow" in o.name.lower())]
    for ob in targets:
        if ob is not None and hasattr(ob, "visible_shadow"): ob.visible_shadow = False


def _setup_tear_free_eye_pop(eyes: Any, total_f: int) -> dict[str, Any]:
    """Strip <=0.05 eyelid weights & bake grounded socket-wrapped EyePop_Out (-0.6mm, 1.020x) across f=76..106."""
    if eyes is None or eyes.type != "MESH": return {"stripped_weights": 0, "shape_key": None}
    stripped = 0
    for vg_name in _STRIP_VGS:
        if (vg := eyes.vertex_groups.get(vg_name)) is not None:
            if (rem := [v.index for v in eyes.data.vertices for g in v.groups if g.group == vg.index and g.weight <= 0.05]):
                vg.remove(rem); stripped += len(rem)
    if (vg_l := eyes.vertex_groups.get("eye.L")) and (vg_r := eyes.vertex_groups.get("eye.R")):
        vg_l.add([v.index for v in eyes.data.vertices if v.co.x > 0.0], 1.0, "REPLACE")
        vg_r.add([v.index for v in eyes.data.vertices if v.co.x <= 0.0], 1.0, "REPLACE")
    if not eyes.data.shape_keys: eyes.shape_key_add(name="Basis", from_mix=False)
    kb = eyes.data.shape_keys.key_blocks.get("EyePop_Out") or eyes.shape_key_add(name="EyePop_Out", from_mix=False)
    kb.slider_min, kb.slider_max, kb.value, pop_shift = -0.15, 1.20, 0.0, Vector((0.0, -0.0006, 0.0))
    for i, v in enumerate(eyes.data.vertices):
        c = _EYE_CTR_L if v.co.x > 0.0 else _EYE_CTR_R; kb.data[i].co = c + (v.co - c) * 1.020 + pop_shift
    eyes.data.update(); sk = eyes.data.shape_keys
    if sk.animation_data: sk.animation_data_clear()
    for fr in (1, 75, *range(76, 107), 107, int(total_f)):
        kb.value = max(kb.slider_min, min(kb.slider_max, float(C.eye_pop_factor(float(fr))))) if 76 <= fr <= 106 else 0.0
        kb.keyframe_insert(data_path="value", frame=fr)
    if (ad := getattr(sk, "animation_data", None)) and ad.action:
        for fc in SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR" if 76 <= int(round(kp.co.x)) <= 106 else "CONSTANT"
    return {"stripped_weights": stripped, "shape_key": kb.name, "peak_f92": float(C.eye_pop_factor(92.0))}


def _bone_parent_head_world(obj: Any, rig: Any, target_world_mat: Matrix) -> None:
    obj.parent, obj.parent_type, obj.parent_bone = rig, "BONE", "head"
    obj.matrix_parent_inverse, obj.matrix_basis = Matrix.Identity(4), Matrix.Identity(4); bpy.context.view_layer.update()
    obj.matrix_parent_inverse = obj.matrix_world.inverted() @ target_world_mat; bpy.context.view_layer.update()


def _key_mod_window(target: Any, mod: Any, f_on: int, f_off: int, total_f: int) -> None:
    dp_r, dp_v = f'modifiers["{mod.name}"].show_render', f'modifiers["{mod.name}"].show_viewport'
    for fr, vis in ((1, False), (f_on - 1, False), (f_on, True), (f_off, True), (f_off + 1, False), (int(total_f), False)):
        mod.show_render = mod.show_viewport = vis; target.keyframe_insert(dp_r, frame=fr); target.keyframe_insert(dp_v, frame=fr)
    ad = getattr(target, "animation_data", None)
    for fc in SA.iter_action_fcurves(getattr(ad, "action", None), getattr(ad, "action_slot", None)):
        if fc.data_path in (dp_r, dp_v):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def _clear_rear_hair_around_hole(curve_obj: Any, hole_exit_local: Vector, r_cut: float, total_f: int, tag: str) -> dict[str, Any]:
    """Delegate rear hole clearance to smooth radial deflection + point-only trimming in v21_hero_hair_polish."""
    return hair_polish.clear_rear_hair_around_hole(curve_obj, hole_exit_local, r_cut, total_f, tag, _key_mod_window)


def _hole_scale_at(fr: int) -> float:
    if fr <= 224: return 0.36 + 0.08 * ((fr - 220.0) / 4.0)
    if fr <= 240: return 0.44 + 0.56 * C.smoothstep(224.0, 240.0, float(fr))
    return 1.0 if fr <= 356 else max(0.20, 1.0 - 0.70 * C.smoothstep(356.0, 376.0, float(fr)))


def _build_head_through_hole(rig: Any, body: Any, scalp_cap: Any, hair: Any, babyhair: Any, col: Any, local_root: Any, total_f: int) -> dict[str, Any]:
    """Coaxial forehead tunnel w/ snug entry (s=0.36@220->0.44@224->1.0@240), sealing bore (0.65@366) & shader ScalpCap cutout."""
    r_bore, r_cut, r_ray, segs, cx_w = _HOLE_RADIUS, _HOLE_RADIUS + 0.0010, _HOLE_RADIUS + 0.0020, 48, 0.416
    for bn, deg in (("head", _COAX_PITCH), ("jaw", 14.0)):
        if (pb := rig.pose.bones.get(bn)) is not None:
            mr = rig.data.bones[bn].matrix_local.to_3x3(); pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = (mr.inverted() @ Euler((math.radians(deg), 0.0, 0.0), "XYZ").to_matrix() @ mr).to_quaternion()
    kbs = body.data.shape_keys.key_blocks if body.data.shape_keys else None
    if kbs is not None:
        for k, v in _F224_FACS.items():
            if k in kbs: kbs[k].value = v
    bpy.context.view_layer.update()
    w_frame = Matrix.Translation(Vector((cx_w, 0.0, 0.0))) @ Matrix.Rotation(float(C.CHAR_YAW_RAD), 4, "Z")
    eb, bm_inv = body.evaluated_get(bpy.context.evaluated_depsgraph_get()), body.matrix_world.inverted()

    def _ray_x(py: float, pz: float, sx: float, dx: float, fb: float) -> float:
        p0, p1 = bm_inv @ Vector((sx, py, pz)), bm_inv @ Vector((sx + dx * 0.60, py, pz))
        hit, loc, _, _ = eb.ray_cast(p0, (p1 - p0).normalized(), distance=0.60); return float((body.matrix_world @ loc).x) if hit else fb

    x_front, x_back = _ray_x(0.0, 0.0, -0.05, 1.0, 0.3125), _ray_x(0.0, 0.0, 0.85, -1.0, 0.5131)
    h_exit_local = (hair.matrix_world.inverted() @ Vector((x_back, 0.0, 0.0))) if (hair and hair.type == "CURVES") else Vector((0.0, 0.0443, 1.6747))
    bh_exit_local = (babyhair.matrix_world.inverted() @ Vector((x_back, 0.0, 0.0))) if (babyhair and babyhair.type == "CURVES") else h_exit_local
    mat_bore, mat_rim = hero_shaders.build_hole_mats(local_root)
    if mat_bore.name not in [m.name for m in body.data.materials if m is not None]:
        body.data.materials.append(mat_bore)
    me_c, bm = bpy.data.meshes.new("V21_HeadHoleCutter_Mesh"), bmesh.new(); me_c.materials.append(mat_bore)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_cut, radius2=r_cut, depth=0.34, matrix=Matrix.Rotation(math.pi * 0.5, 4, "X"))
    for fc in bm.faces: fc.material_index = 0
    bm.normal_update(); bm.to_mesh(me_c); bm.free()
    cutter = bpy.data.objects.new("V21_HeadHoleCutter", me_c); col.objects.link(cutter); _bone_parent_head_world(cutter, rig, w_frame); cutter.hide_render = cutter.hide_viewport = True

    me_t, bm_t = bpy.data.meshes.new("V21_HeadHoleTunnel_Mesh"), bmesh.new(); me_t.materials.append(mat_bore); me_t.materials.append(mat_rim)
    y_ends = [
        (max(x_front, _ray_x(-r_bore * math.cos(a := 2.0 * math.pi * k / segs), r_bore * math.sin(a), -0.05, 1.0, x_front),
             _ray_x(-r_ray * math.cos(a), r_ray * math.sin(a), -0.05, 1.0, x_front)) + 0.0032 - cx_w,
         min(x_back, _ray_x(-r_ray * math.cos(a), r_ray * math.sin(a), 0.85, -1.0, x_back)) - 0.0002 - cx_w)
        for k in range(segs)
    ]
    prof = ((0, 0.0012, r_bore), (0, 0.0003, r_bore + 0.0004), (0, 0.0, r_cut), (0, 0.0008, r_cut + 0.0008), (0, 0.0140, r_cut + 0.0006),
            (1, -0.0140, r_cut + 0.0006), (1, -0.0008, r_cut + 0.0008), (1, 0.0, r_cut), (1, -0.0003, r_bore + 0.0004), (1, -0.0005, r_bore), (1, -0.0140, r_bore), (0, 0.0140, r_bore))
    rings = [[bm_t.verts.new((r * math.cos(2.0 * math.pi * k / segs), y_ends[k][ei] + dy, r * math.sin(2.0 * math.pi * k / segs))) for k in range(segs)] for ei, dy, r in prof]
    for i in range(len(rings)):
        r0, r1, is_rim = rings[i], rings[(i + 1) % len(rings)], i in (0, 1, 2, 6, 7, 8)
        for k in range(segs): fc = bm_t.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k])); fc.smooth, fc.material_index = True, (1 if is_rim else 0)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces); bm_t.normal_update(); bm_t.to_mesh(me_t); bm_t.free()
    tunnel = bpy.data.objects.new("V21_HeadHoleTunnel", me_t); col.objects.link(tunnel); _bone_parent_head_world(tunnel, rig, w_frame)
    for bn in ("head", "jaw"):
        if (pb := rig.pose.bones.get(bn)) is not None: pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    if kbs is not None:
        for k in _F224_FACS:
            if k in kbs: kbs[k].value = 0.0
    bpy.context.view_layer.update()
    for ob in (tunnel, cutter):
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    mod_b = body.modifiers.new("V21_HeadHoleBool", "BOOLEAN"); mod_b.operation, mod_b.solver, mod_b.object = "DIFFERENCE", "EXACT", cutter
    if hasattr(mod_b, "use_hole_tolerant"): mod_b.use_hole_tolerant = True
    if scalp_cap is not None and scalp_cap.type == "MESH":
        for m in [m for m in scalp_cap.modifiers if m.type == "BOOLEAN" or m.name in ("V21_ScalpHoleCut", "V21_ScalpHoleBool")]: scalp_cap.modifiers.remove(m)
        if (gate_nd := hero_shaders.wire_scalp_hole_cutout(scalp_cap, cutter)) is not None:
            for fr, val in ((1, 0.0), (219, 0.0), *[(fr, _hole_scale_at(fr)) for fr in (*range(220, 241), 356, *range(357, 376))], (376, 0.0), (int(total_f), 0.0)):
                gate_nd.outputs[0].default_value = float(val); gate_nd.outputs[0].keyframe_insert("default_value", frame=fr)
            SA.set_fcurve_interp(gate_nd.id_data, "CONSTANT", frames=(1, 219, 375, 376))
    for ob in (cutter, tunnel):
        ob.scale = (1.0, 1.0, 1.0); ob.keyframe_insert("scale", frame=1)
        for fr in (*range(220, 241), 356, *range(357, 377)): s = _hole_scale_at(fr); ob.scale = (s, 1.0, s); ob.keyframe_insert("scale", frame=fr)
        ob.scale = (1.0, 1.0, 1.0); ob.keyframe_insert("scale", frame=int(total_f))
    for fr, dy in ((1, 0.0), (356, 0.0), (366, 0.0004), (375, 0.0014), (int(total_f), 0.0)):
        tunnel.location = (0.0, dy, 0.0); tunnel.keyframe_insert("location", frame=fr)
    SA.keyframe_visibility(tunnel, [(220, 375)], total_frames=int(total_f)); _key_mod_window(body, mod_b, 220, 375, total_f)
    return {"cutter": cutter, "tunnel": tunnel, "bool_mods": [mod_b], "x_front": x_front, "x_back": x_back,
            "hair_clear": _clear_rear_hair_around_hole(hair, h_exit_local, r_cut, total_f, "Hair"),
            "babyhair_clear": _clear_rear_hair_around_hole(babyhair, bh_exit_local, r_cut, total_f, "BabyHair")}


def _build_tension_sweat_beads(rig: Any, body: Any, col: Any, total_f: int) -> list[Any]:
    """Build 5 eyebrow-clear open-back teardrop forehead/temple sweat domes (dz>=+0.014 or temple bx>=0.057, shadow=True)."""
    mat, kbs = hero_shaders.build_sweat_mat(), (body.data.shape_keys.key_blocks if body.data.shape_keys else None)
    for k, v in (_CATCH_FACS.items() if kbs is not None else ()):
        if k in kbs: kbs[k].value = v
    bpy.context.view_layer.update()
    eb, hole_z, beads, specs = body.evaluated_get(bpy.context.evaluated_depsgraph_get()), -float(C.CHAR_POS[2]), [], (
        (0.036, 0.022, 0.0021, -0.011), (0.022, 0.029, 0.0018, -0.010), (0.052, 0.015, 0.0020, -0.010),
        (0.057, 0.005, 0.0016, -0.007), (0.028, 0.014, 0.0016, -0.005),
    )
    for idx, (bx, dz, rad, slide_z) in enumerate(specs):
        bz, seat_off = hole_z + dz, -0.00015
        def _pt(t: float) -> tuple[Vector, Vector]:
            h, p, n, _ = eb.ray_cast(Vector((bx, -0.30, bz + slide_z * t)), Vector((0.0, 1.0, 0.0)), distance=0.45)
            nm = n.normalized() if h else Vector((0.68, -0.68, 0.28)).normalized()
            return ((p + nm * seat_off) if h else Vector((bx, -0.135, bz + slide_z * t)), nm)
        surf0, ey = _pt(0.0); ex = ey.cross(Vector((0.0, 0.0, 1.0))).normalized(); ez = ex.cross(ey).normalized()
        rot = Matrix(((ex.x, ey.x, ez.x), (ex.y, ey.y, ez.y), (ex.z, ey.z, ez.z))); rot_inv = rot.inverted()
        me, bm = bpy.data.meshes.new(f"Hero_V21_SweatBead_{idx}_Mesh"), bmesh.new(); me.materials.append(mat)
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=rad)
        for v in bm.verts:
            tp = 1.0 - 0.42 * max(0.0, v.co.z / max(1e-5, rad)); v.co = Vector((v.co.x * tp, max(0.0, v.co.y) * 1.05 * tp, v.co.z * 1.72))
        if (back_f := [fc for fc in bm.faces if all(v.co.y <= 1e-5 for v in fc.verts)]):
            bmesh.ops.delete(bm, geom=back_f, context="FACES")
        if (loose_v := [v for v in bm.verts if not v.link_faces]):
            bmesh.ops.delete(bm, geom=loose_v, context="VERTS")
        bm.normal_update()
        for fc in bm.faces:
            if fc.normal.y < 0.0: fc.normal_flip()
            fc.smooth = True
        bm.normal_update(); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"Hero_V21_SweatBead_{idx}", me); col.objects.link(ob); ob.visible_shadow = True
        _bone_parent_head_world(ob, rig, rig.matrix_world @ Matrix.Translation(surf0) @ rot.to_4x4())
        if hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
        for fr, t in ((1, 0.0), (996 + idx * 3, 0.0), (1035, 0.42), (1062, 0.78), (1105, 1.0), (int(total_f), 0.0)):
            dloc = rot_inv @ (_pt(t)[0] - surf0); ob.location = (dloc.x, dloc.y, dloc.z); ob.keyframe_insert("location", frame=fr)
        SA.set_fcurve_interp(ob, "BEZIER", handle_type="AUTO_CLAMPED"); SA.keyframe_visibility(ob, [(995, 1115)], total_frames=int(total_f)); beads.append(ob)
    for k in (_CATCH_FACS if kbs is not None else ()):
        if k in kbs: kbs[k].value = 0.0
    bpy.context.view_layer.update(); return beads


def build_v21_hero_character(scene: Any, col: Any, local_root: Any = None) -> dict[str, Any]:
    """Load seated Goyal Hero Master w/ intact jeans crotch, polished HUANG hair, shader ScalpCap cutout, snug bore & acting."""
    _configure_cycles_curves(scene); total_f = int(C.TOTAL_FRAMES)
    hero = hero_master.load_goyal_hero_master(col, pos=C.CHAR_POS, yaw_rad=C.CHAR_YAW_RAD, blend_path=_resolve_master_blend())
    rig, body, eyes = hero["rig"], hero["body"], hero["eyes"]
    if not body.data.shape_keys or not all(k in body.data.shape_keys.key_blocks for k in hero_facs.FACS_KEY_NAMES): hero_facs.build_goyal_facs_shapekeys(body, rig)
    rig_ik.force_rigify_fk_arms(rig); _ensure_underclothes_shrink(body)
    _ensure_under_shirt_jeans_shrink(hero.get("jeans"), hero.get("jeans_stitch"), hero.get("undershirt"), hero.get("shirt"))
    wardrobe_tint = hero_shaders.apply_olive_khaki_wardrobe(hero.get("shirt"), hero.get("pockets"), hero.get("undershirt"), hero.get("jeans_stitch"))
    mat_patch = hero_shaders.patch_hair_and_skin_materials(hero); _ensure_shadow_free_eyes(hero)
    hair_polish_info = hair_polish.polish_goyal_hair_curves(hero.get("hair"), hero.get("babyhair"), hero.get("brows"), hero.get("lashes"))
    for ob in [hero.get(k) for k in ("body", "hair", "babyhair", "brows", "lashes", "stubble", "scalp_cap", "eyes", "teeth", "tongue")] + list(hero.get("tear_meniscus") or ()):
        if ob is not None and hasattr(ob, "cycles"): ob.cycles.use_motion_blur = False
    eye_pop_info, hole_objs = _setup_tear_free_eye_pop(eyes, total_f), _build_head_through_hole(rig, body, hero.get("scalp_cap"), hero.get("hair"), hero.get("babyhair"), col, local_root or rig, total_f)
    sweat_beads = _build_tension_sweat_beads(rig, body, col, total_f)
    pose_info = hero_poses.animate_v21_hero_timeline(rig, body, total_f, mute_objs=list(hero.get("objects") or ()))
    if scene is not None: scene.frame_set(1)
    bpy.context.view_layer.update()
    parts = {k: hero.get(k) for k in ("eyes", "teeth", "hair", "babyhair", "brows", "lashes", "stubble", "shirt", "jeans", "boots", "pockets", "undershirt", "jeans_stitch", "scalp_cap", "tongue", "tear_meniscus")}
    parts["sweat_beads"], el, er = sweat_beads, rig.pose.bones.get("eye.L"), rig.pose.bones.get("eye.R")
    eye_mid = (((rig.matrix_world @ el.head) + (rig.matrix_world @ er.head)) * 0.5) if (el and er) else Vector(C.CHAR_EYES_WORLD)
    return {"rig": rig, "body": body, "eyes": eyes, "parts": parts, "hole_objs": hole_objs, "sweat_beads": sweat_beads,
            "wardrobe_tint": wardrobe_tint, "mat_patch": mat_patch, "hair_polish": hair_polish_info, "eye_pop_info": eye_pop_info, "pose_info": pose_info, "eye_mid": eye_mid, "is_goyal_master": True}
