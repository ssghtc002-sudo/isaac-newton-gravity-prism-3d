"""studio_zdf_shooter.py — Reusable V17 Pre-Baked MPFB2 Shooter Module (<= 300 lines, ZERO `mpfb` addon)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable, Sequence

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Quaternion, Vector  # type: ignore[import-not-found]

import cc0_assets as cc0, mpfb_characters as mc, studio_animation as SA, studio_rig_ik as rig_ik  # noqa: E401

_SKIN_VALS = (("Roughness", 0.47), ("Specular IOR Level", 0.35), ("Subsurface Weight", 0.24), ("SSS strength", 0.24), ("Subsurface Scale", 0.007), ("Coat Weight", 0.0), ("Clearcoat", 0.0))
_SLOT_RULES = (("Eyelashes", ("lash",)), ("Eyebrows", ("brow",)), ("Eyes", ("eye", "cornea", "iris")), ("Hair", ("hair",)), ("Shirt", ("shirt", "tshirt", "top", "jacket", "hoodie")), ("Pants", ("pant", "jean", "trouser")), ("Shoes", ("shoe", "boot")))


def _obj_vec(nt: Any, root: Any) -> Any:
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = root; return tc.outputs["Object"]

def _mr(nt: Any, val: Any, f0: float, f1: float, t0: float, t1: float) -> Any:
    nd = nt.nodes.new("ShaderNodeMapRange"); nd.interpolation_type, nd.clamp = "SMOOTHSTEP", True
    for k, v in (("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)): nd.inputs[k].default_value = float(v)
    nt.links.new(val, nd.inputs["Value"]); return nd.outputs["Result"]

def _mix_rgba(nt: Any, fac: Any, a: tuple[float, ...], b: tuple[float, ...]) -> Any:
    nd = nt.nodes.new("ShaderNodeMix"); nd.data_type, nd.blend_type, nd.clamp_factor = "RGBA", "MIX", True
    nt.links.new(fac, nd.inputs[0]); nd.inputs[6].default_value, nd.inputs[7].default_value = a, b; return nd.outputs[2]

def _bone_world(rig: Any, name: str, tail: bool = False) -> Vector | None:
    pb = rig.pose.bones.get(name) if rig and rig.pose else None
    return (rig.matrix_world @ (pb.tail if tail else pb.head)) if pb else None

def _load_prebaked_mpfb(blend_path: str | Path, col: Any, prefix: str) -> tuple[Any, Any, dict[str, Any], list[Any]]:
    bp = Path(blend_path)
    if not bp.is_file(): raise FileNotFoundError(f"Missing pre-baked MPFB2 shooter blend: {bp}")
    with bpy.data.libraries.load(str(bp), link=False) as (df, dt): dt.objects = list(df.objects)
    rig, body, equipped, all_objs = None, None, {}, []
    for obj in dt.objects:
        if obj is None: continue
        if obj.type in ("CAMERA", "LIGHT"): bpy.data.objects.remove(obj, do_unlink=True); continue
        if col not in obj.users_collection: col.objects.link(obj)
        low, role = obj.name.lower(), obj.get("mpfb_role")
        slot = str(obj["mpfb_slot"]) if obj.get("mpfb_slot") else next((k for k, ts in _SLOT_RULES if any(t in low for t in ts)), None)
        if role == "rig" or (rig is None and obj.type == "ARMATURE"): rig, obj.name = obj, f"{prefix}_Rig"
        elif role == "body" or (body is None and obj.type == "MESH" and "body" in low and not slot): body, obj.name = obj, f"{prefix}_Body"
        elif slot and slot not in equipped: equipped[slot], obj.name = obj, f"{prefix}_{slot}"
        else: obj.name = f"{prefix}_{obj.name}"
        all_objs.append(obj)
    if rig is None or body is None: raise RuntimeError(f"Pre-baked blend `{bp}` missing armature rig or body mesh")
    return rig, body, equipped, all_objs


def _warm_grade_agx_skin(body_obj: Any) -> None:
    """V17 AgX sculpted skin: Gamma 1.16 -> HSV(0.495, 1.22, 0.74), Rough 0.47, Spec 0.35, SSS 0.24, micro-pores."""
    seen: set[int] = set()

    def _walk(nt: Any) -> None:
        ptr = nt.as_pointer() if (nt and hasattr(nt, "as_pointer")) else id(nt)
        if not nt or ptr in seen: return
        seen.add(ptr)
        for n in list(nt.nodes):
            if n.type == "GROUP" and getattr(n, "node_tree", None):
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                if not any(s in f"{n.name} {n.label} {n.node_tree.name}".lower() for s in ("lip", "nail", "mouth", "teeth", "tongue", "eye")):
                    for k, v in _SKIN_VALS:
                        if k in n.inputs and not n.inputs[k].is_linked: n.inputs[k].default_value = v
                _walk(n.node_tree)
            elif n.type == "BSDF_PRINCIPLED":
                bc = n.inputs.get("Base Color")
                if bc and bc.is_linked and not bc.links[0].from_node.name.startswith("AgX_Warm_"):
                    src = bc.links[0].from_socket; nt.links.remove(bc.links[0])
                    gam, hsv = nt.nodes.new("ShaderNodeGamma"), nt.nodes.new("ShaderNodeHueSaturation")
                    gam.name, gam.inputs["Gamma"].default_value, hsv.name = "AgX_Warm_Gam", 1.16, "AgX_Warm_HSV"
                    hsv.inputs["Hue"].default_value, hsv.inputs["Saturation"].default_value, hsv.inputs["Value"].default_value = 0.495, 1.22, 0.74
                    nt.links.new(src, gam.inputs["Color"]); nt.links.new(gam.outputs["Color"], hsv.inputs["Color"]); nt.links.new(hsv.outputs["Color"], bc)
                for k, v in _SKIN_VALS:
                    if k in n.inputs and not n.inputs[k].is_linked: n.inputs[k].default_value = v
                if "Subsurface Radius" in n.inputs: n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.20)
                if hasattr(n, "subsurface_method"): n.subsurface_method = "RANDOM_WALK_SKIN"
                nrm = n.inputs.get("Normal")
                if nrm and not (nrm.is_linked and nrm.links[0].from_node.name.startswith("AgX_Pore_")):
                    ns, bmp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump"); bmp.name = "AgX_Pore_Bump"
                    ns.inputs["Scale"].default_value, ns.inputs["Detail"].default_value, ns.inputs["Roughness"].default_value = 260.0, 8.0, 0.62
                    bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.14, 0.00045
                    nt.links.new(_obj_vec(nt, body_obj), ns.inputs["Vector"]); nt.links.new(ns.outputs["Fac"], bmp.inputs["Height"])
                    if nrm.is_linked: prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
                    nt.links.new(bmp.outputs["Normal"], nrm)

    for sl in body_obj.material_slots:
        if sl.material and sl.material.use_nodes:
            if sl.material.users > 1: sl.material = sl.material.copy()
            _walk(sl.material.node_tree)


def _build_woven_mat(name: str, asset_id: str, rgb: Sequence[float], rough: float, sheen: float, scale: float, weave_rig: Any = None) -> Any:
    tint, maps = (float(rgb[0]), float(rgb[1]), float(rgb[2]), 1.0), None
    for fn, aid, res in ((cc0.fetch_polyhaven_pbr, asset_id, "2k"), (cc0.fetch_ambientcg_pbr, "Fabric031", "2K-JPG")):
        try:
            maps = fn(aid, res=res)
            if maps: break
        except Exception: continue  # noqa: BLE001
    mat = cc0.build_pbr_material(name, maps, scale=scale, box_projection=True, box_blend=0.25, normal_strength=1.10, tint_rgba=tint) if maps else bpy.data.materials.new(name)
    mat.use_nodes = True; nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if not maps: bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Metallic"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.0, 0.16
    if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = float(sheen)
    if "Sheen Roughness" in bsdf.inputs: bsdf.inputs["Sheen Roughness"].default_value = 0.55
    if bsdf.inputs["Roughness"].is_linked:
        src_r = bsdf.inputs["Roughness"].links[0].from_socket; nt.links.remove(bsdf.inputs["Roughness"].links[0])
        nt.links.new(_mr(nt, src_r, 0.12, 0.88, max(0.05, rough - 0.03), min(0.98, rough + 0.03)), bsdf.inputs["Roughness"])
    else: bsdf.inputs["Roughness"].default_value = float(rough)
    if weave_rig is not None:
        vec = _obj_vec(nt, weave_rig)
        wx, wy, mul = nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeTexWave"), nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        wx.wave_type, wx.bands_direction, wx.inputs["Scale"].default_value = "BANDS", "X", 155.0
        wy.wave_type, wy.bands_direction, wy.inputs["Scale"].default_value = "BANDS", "Z", 155.0
        nt.links.new(vec, wx.inputs["Vector"]); nt.links.new(vec, wy.inputs["Vector"]); nt.links.new(wx.outputs["Fac"], mul.inputs[0]); nt.links.new(wy.outputs["Fac"], mul.inputs[1])
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.24, 0.00045
        nt.links.new(mul.outputs["Value"], bmp.inputs["Height"]); nrm = bsdf.inputs["Normal"]
        if nrm.is_linked: prev = nrm.links[0].from_socket; nt.links.remove(nrm.links[0]); nt.links.new(prev, bmp.inputs["Normal"])
        nt.links.new(bmp.outputs["Normal"], nrm)
    return mat


def _shade_matte_hair(obj: Any, rgb: tuple[float, float, float], rig: Any, rough: float = 0.80) -> None:
    """Matte dark espresso hair (`BaseColor (0.018, 0.012, 0.008), Metallic=0.0, Roughness=0.80, Specular=0.10`)."""
    for sl in (obj.material_slots if obj and hasattr(obj, "material_slots") else ()):
        mat = sl.material
        if not mat or not mat.use_nodes: continue
        if mat.users > 1: mat = mat.copy(); sl.material = mat
        nt = mat.node_tree; bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None: continue
        for lk in list(bsdf.inputs["Base Color"].links) + list(bsdf.inputs["Roughness"].links): nt.links.remove(lk)
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type, wv.bands_direction = "BANDS", "X"
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value, wv.inputs["Detail"].default_value = 96.0, 6.5, 6.0
        nt.links.new(_obj_vec(nt, rig), wv.inputs["Vector"])
        nt.links.new(_mix_rgba(nt, wv.outputs["Fac"], (*rgb, 1.0), (rgb[0] * 1.32, rgb[1] * 1.28, rgb[2] * 1.24, 1.0)), bsdf.inputs["Base Color"])
        nt.links.new(_mr(nt, wv.outputs["Fac"], 0.15, 0.85, rough - 0.02, rough + 0.02), bsdf.inputs["Roughness"])
        bsdf.inputs["Metallic"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.0, 0.10
        for k in ("Coat Weight", "Clearcoat", "Sheen Weight"):
            if k in bsdf.inputs: bsdf.inputs[k].default_value = 0.0
        bmp = nt.nodes.new("ShaderNodeBump"); bmp.inputs["Strength"].default_value, bmp.inputs["Distance"].default_value = 0.26, 0.0005
        nt.links.new(wv.outputs["Fac"], bmp.inputs["Height"]); nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])


def _tune_eyes_and_wardrobe(rig: Any, body: Any, equipped: dict[str, Any], shirt_color: Sequence[float], prefix: str) -> dict[str, Any]:
    mats: dict[str, Any] = {}
    for key, aid, rgb, rough, sheen, sc, wr in (("Shirt", "rough_linen", shirt_color, 0.84, 0.45, 6.4, rig), ("Pants", "denim_fabric_06", (0.036, 0.048, 0.072), 0.88, 0.22, 5.8, None), ("Shoes", "leather_red_02", (0.055, 0.036, 0.024), 0.61, 0.10, 4.5, None)):
        m = _build_woven_mat(f"Mat_{prefix}_{key}", aid, rgb, rough, sheen, sc, weave_rig=wr); mats[key.lower()] = m; ob = equipped.get(key)
        if ob and hasattr(ob, "material_slots"):
            if not ob.material_slots: ob.data.materials.append(m)
            else:
                for sl in ob.material_slots: sl.material = m
    _shade_matte_hair(equipped.get("Hair"), (0.018, 0.012, 0.008), rig, rough=0.80)
    _shade_matte_hair(equipped.get("Eyebrows"), (0.010, 0.006, 0.004), rig, rough=0.80)
    for k in ("Eyes", "Eyelashes", "Eyebrows"):
        if equipped.get(k) is not None: equipped[k].visible_shadow = False
    for sl in (equipped["Eyes"].material_slots if equipped.get("Eyes") else ()):
        for n in (sl.material.node_tree.nodes if (sl.material and sl.material.use_nodes) else ()):
            if n.type == "GROUP" and "EnhancedEye" in (n.name + n.label) and n.node_tree:
                if n.node_tree.users > 1: n.node_tree = n.node_tree.copy()
                for k, v in (("EyeWhiteColor", (0.95, 0.92, 0.89, 1.0)), ("OuterLayerRoughness", 0.012), ("PupilSize", 0.24), ("InnerLayerRoughness", 0.22)):
                    if k in n.inputs: n.inputs[k].default_value = v
    rig_ik.apply_underclothes_shrink(body, strength=-0.012); bpy.context.view_layer.update()
    shirt, w_pts = equipped.get("Shirt"), [p for p in (_bone_world(rig, "wrist.L"), _bone_world(rig, "wrist.R")) if p is not None]
    if shirt is not None and w_pts:
        rig_ik.cinch_shirt_cuffs(shirt, w_pts, radius_m=0.068, cinch_factor=0.86)
        vg = shirt.vertex_groups.get("Cuff_Smooth") or shirt.vertex_groups.new(name="Cuff_Smooth")
        for v in shirt.data.vertices:
            dw = min((shirt.matrix_world @ v.co - wp).length for wp in w_pts)
            if dw < 0.088: vg.add([v.index], 1.0 - dw / 0.088, "REPLACE")
        sm = shirt.modifiers.new("Cuff_Smooth", "SMOOTH"); sm.vertex_group, sm.factor, sm.iterations = "Cuff_Smooth", 0.45, 3
    return mats


def _orient_hand_world(rig: Any, wn: str, kn: str, tn: str, pn: str, wf_in: Vector, wt_in: Vector, prev_q: dict[str, Quaternion], f: int) -> None:
    pb = rig.pose.bones.get(wn)
    if pb is None: return
    pb.rotation_mode, pb.rotation_quaternion = "QUATERNION", Quaternion((1.0, 0.0, 0.0, 0.0)); bpy.context.view_layer.update()
    pw, pk, pt, pp = (_bone_world(rig, n) for n in (wn, kn, tn, pn))
    if None in (pw, pk, pt, pp): return
    cf, wf = (pk - pw).normalized(), wf_in.normalized()
    ct, wt = ((pt - pp) - cf * (pt - pp).dot(cf)).normalized(), (wt_in - wf * wt_in.dot(wf)).normalized()
    r_w = Matrix((wf, wt, wf.cross(wt).normalized())).transposed() @ Matrix((cf, ct, cf.cross(ct).normalized()))
    mw, mb = rig.matrix_world.to_3x3().normalized(), pb.matrix.to_3x3().normalized()
    q = (mb.inverted() @ (mw.inverted() @ r_w @ mw) @ mb).to_quaternion().normalized()
    if prev_q.get(wn) is not None and prev_q[wn].dot(q) < 0.0: q = -q
    prev_q[wn] = q.copy(); pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)


def _pose_weaver_frame(rig: Any, f: int, base_loc: Vector, fwd: Vector, left: Vector, up: Vector, wr_r: Vector, wr_l: Vector, pole_r: Vector, pole_l: Vector, rec_n: float, trig: float, fps: float, prev_q: dict[str, Quaternion]) -> None:
    t, kb, lean = (f - 1) / max(1.0, float(fps)), 0.24, 14.0 - 2.2 * rec_n
    rig.location = base_loc - fwd * (0.003 * rec_n) - up * (0.86 * (1.0 - math.cos(math.radians(20.0 * kb)))); rig.keyframe_insert("location", frame=f)
    mc.apply_natural_stance(rig, frame=f, weight_shift=0.08 - 0.04 * rec_n, breath_phase=t * 1.8, knee_bend=kb)
    for bn, rx, ry, rz in (("spine02", lean * 0.45, 0.0, 2.5), ("spine01", lean * 0.55, 0.0, 3.0), ("clavicle.R", -3.5 - 1.4 * rec_n, 0.0, 15.0), ("clavicle.L", -3.5 - 1.2 * rec_n, 0.0, -15.0), ("neck01", -lean * 0.42, 0.0, 4.5), ("head", -lean * 0.45 + 3.5 - 1.0 * rec_n, 0.5, 6.0)):
        mc.set_bone_char_rot(rig, bn, rx, ry, rz, frame=f)
    bpy.context.view_layer.update()
    kick = -fwd * (0.0045 * rec_n) + up * (0.0028 * rec_n)
    rig_ik.solve_two_bone_ik_world(rig, "upperarm01.R", "lowerarm01.R", "wrist.R", wr_r + kick, pole_r, ("upperarm02.R", "lowerarm02.R"), prev_q, f)
    rig_ik.solve_two_bone_ik_world(rig, "upperarm01.L", "lowerarm01.L", "wrist.L", wr_l + kick, pole_l, ("upperarm02.L", "lowerarm02.L"), prev_q, f)
    _orient_hand_world(rig, "wrist.R", "finger3-1.R", "finger1-1.R", "finger5-1.R", fwd * 0.99 + left * 0.06 + up * (0.06 + 0.06 * rec_n), -fwd * 0.05 + left * 0.06 + up * 0.99, prev_q, f)
    _orient_hand_world(rig, "wrist.L", "finger3-1.L", "finger1-1.L", "finger5-1.L", fwd * 0.99 - left * 0.08 + up * (0.04 + 0.06 * rec_n), -fwd * 0.04 + left * 0.04 + up * 0.99, prev_q, f)

    def _sf(bn: str, deg: float, rz: float = 0.0) -> None:
        pb = rig.pose.bones.get(bn)
        if pb: pb.rotation_mode, pb.rotation_euler = "XYZ", Euler((math.radians(deg), 0.0, math.radians(rz)), "XYZ"); pb.keyframe_insert("rotation_euler", frame=f)
    for d, c1, c2, c3 in ((3, 44.0, 56.0, 32.0), (4, 46.0, 58.0, 34.0), (5, 48.0, 60.0, 36.0)):
        for s, deg in ((1, c1), (2, c2), (3, c3)): _sf(f"finger{d}-{s}.R", deg)
    for s, deg in ((1, 8.0 + 10.0 * trig), (2, 18.0 + 18.0 * trig), (3, 14.0 + 14.0 * trig)): _sf(f"finger2-{s}.R", deg)
    for s, deg in ((1, 10.0), (2, 14.0), (3, 8.0)): _sf(f"finger1-{s}.R", deg)
    for d, c1, c2, c3 in ((2, 34.0, 48.0, 28.0), (3, 38.0, 52.0, 30.0), (4, 42.0, 54.0, 32.0), (5, 44.0, 56.0, 34.0)):
        for s, deg in ((1, c1), (2, c2), (3, c3)): _sf(f"finger{d}-{s}.L", deg)
    for s, deg, rz in ((1, -6.0, -22.0), (2, 4.0, -8.0), (3, 4.0, 0.0)): _sf(f"finger1-{s}.L", deg, rz)
    mc.apply_facial_acting(rig, t, frame=f, jaw_open_deg=0.0, brow_lift=-0.38 - 0.10 * rec_n, smile=0.0, blink_period=12.0, blink_phase=6.0, eye_yaw_deg=3.5, eye_pitch_deg=-5.0)
    for side, sgn in (("L", 1.0), ("R", -1.0)):
        mc.set_bone_char_loc(rig, f"orbicularis04.{side}", 0.0, 0.0, 0.0014 + 0.0005 * rec_n, frame=f)
        mc.set_bone_char_rot(rig, f"orbicularis03.{side}", 2.8 + 1.2 * rec_n, 0.0, 0.0, frame=f)
        mc.set_bone_char_loc(rig, f"risorius03.{side}", sgn * 0.0010, 0.0005, -0.0006, frame=f)


def _add_gated_lights(col: Any, eye_mid: Vector, fwd: Vector, left: Vector, up: Vector, norm_ranges: list[tuple[int, int]], total_frames: int, prefix: str) -> list[Any]:
    tf = max(1, int(total_frames))
    marks = sorted({1, tf} | {x for a, b in norm_ranges for x in (a - 1, a, b, b + 1) if 1 <= x <= tf})
    specs = (
        (f"{prefix}_EyeCatchlight", "DISK", 0.36, 0.36, 46.0, (0.99, 0.96, 0.92), eye_mid + fwd * 0.36 - left * 0.58 + up * 0.12, eye_mid, 50.0, False, True),
        (f"{prefix}_PortraitKey45", "RECTANGLE", 0.58, 0.46, 22.0, (1.00, 0.93, 0.84), eye_mid + fwd * 0.58 - left * 0.94 + up * 0.61, eye_mid - fwd * 0.10 - up * 0.07, 36.0, True, False),
        (f"{prefix}_BackRim", "RECTANGLE", 0.65, 0.32, 24.0, (0.94, 0.97, 1.00), eye_mid - fwd * 0.40 + left * 0.73 + up * 0.53, eye_mid - fwd * 0.08 - up * 0.03, 44.0, True, False),
    )
    lights = []
    for name, shp, sx, sy, en, rgb, loc, tgt, spr, v_diff, v_glos in specs:
        ld = bpy.data.lights.new(name, type="AREA"); ld.shape, ld.size, ld.energy, ld.color = shp, sx, en, rgb
        if shp == "RECTANGLE": ld.size_y = sy
        if hasattr(ld, "spread"): ld.spread = math.radians(spr)
        lo = bpy.data.objects.new(name, ld); lo.location, lo.rotation_euler = loc, (tgt - loc).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        for attr, val in (("visible_camera", False), ("visible_transmission", False), ("visible_diffuse", v_diff), ("visible_glossy", v_glos)):
            if hasattr(lo, attr): setattr(lo, attr, val)
        col.objects.link(lo)
        for fr in marks: ld.energy = float(en) if any(a <= fr <= b for a, b in norm_ranges) else 0.0; ld.keyframe_insert("energy", frame=fr)
        SA.set_fcurve_interp(ld, "CONSTANT"); SA.keyframe_visibility(lo, norm_ranges, total_frames=tf); lights.append(lo)
    return lights


def build_zdf_shooter(
    blend_path: str | Path, col: Any, gun_grip_world: Sequence[float], gun_muzzle_world: Sequence[float],
    visible_ranges: Sequence[tuple[int, int]], total_frames: int, recoil_fn: Callable[[float], float] | None = None,
    shirt_color: tuple[float, float, float] = (0.028, 0.040, 0.064), stance_offset: tuple[float, float, float] = (-0.70, 0.048, 0.0),
    *, parent: Any = None, floor_z: float | None = None, fps: float = 60.0, scale: float = 1.055,
    yaw_offset_deg: float = -14.0, name_prefix: str = "ZDF_Shooter", keyframe_step: int = 4,
) -> dict[str, Any]:
    """Load pre-baked MPFB2 shooter `.blend`, apply V17 cinema shading, Weaver IK grip, recoil & gated lights."""
    tf = max(1, int(total_frames))
    norm_ranges = sorted((max(1, int(a)), min(tf, int(b))) for a, b in visible_ranges if max(1, int(a)) <= min(tf, int(b)))
    grip, muzz, up = Vector(tuple(map(float, gun_grip_world))), Vector(tuple(map(float, gun_muzzle_world))), Vector((0.0, 0.0, 1.0))
    fwd_xy = Vector((muzz.x - grip.x, muzz.y - grip.y, 0.0))
    fwd = fwd_xy.normalized() if fwd_xy.length > 1e-6 else Vector((1.0, 0.0, 0.0)); left = up.cross(fwd).normalized()

    rig, body, equipped, all_objs = _load_prebaked_mpfb(blend_path, col, name_prefix)
    if parent is not None: rig.parent = parent
    rig.rotation_mode, rig.scale = "XYZ", Vector((float(scale),) * 3)
    rig.rotation_euler = Euler((0.0, 0.0, math.atan2(fwd.y, fwd.x) + math.radians(90.0 + float(yaw_offset_deg))), "XYZ")
    stance_xy = grip + fwd * float(stance_offset[0]) + left * float(stance_offset[1])
    rig.location = Vector((stance_xy.x, stance_xy.y, 0.0)); rig_ik.force_rigify_fk_arms(rig); _warm_grade_agx_skin(body)
    mats = _tune_eyes_and_wardrobe(rig, body, equipped, shirt_color, name_prefix); bpy.context.view_layer.update()
    if floor_z is not None:
        ev = (equipped.get("Shoes") or body).evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh(); min_z = min((ev.matrix_world @ v.co).z for v in me.vertices); ev.to_mesh_clear()
        base_z = float(rig.location.z + (float(floor_z) + float(stance_offset[2]) - min_z))
    else:
        sr, sl = _bone_world(rig, "upperarm01.R"), _bone_world(rig, "upperarm01.L")
        base_z = float(rig.location.z + (grip.z + 0.145 + float(stance_offset[2]) - (0.5 * (sr.z + sl.z) if (sr and sl) else 1.45 * float(scale))))
    base_loc = Vector((stance_xy.x, stance_xy.y, base_z)); rig.location = base_loc
    wr_r, wr_l = grip - fwd * 0.110 - left * 0.036 - up * 0.022, grip - fwd * 0.100 + left * 0.038 - up * 0.032
    pole_r, pole_l = grip - fwd * 0.392 - left * 0.440 - up * 0.102, grip - fwd * 0.352 + left * 0.440 - up * 0.112

    anim_set = {x for a, b in norm_ranges for x in (*range(a, b + 1, max(1, int(keyframe_step))), a, b)}
    if recoil_fn is not None:
        anim_set.update(x for a, b in norm_ranges for f in range(a, b + 1) if abs(float(recoil_fn(float(f)))) > 1e-5 for x in (f - 2, f - 1, f, f + 1) if a <= x <= b)
    anim_frames = sorted(anim_set) or [1]
    raw_rec = {f: abs(float(recoil_fn(float(f)))) for f in anim_frames} if recoil_fn is not None else {}
    max_rec = max(raw_rec.values(), default=0.0); norm_div = max_rec if (0.0 < max_rec <= 0.12) else 1.0
    win_fire = {i: next((f for f in anim_frames if a <= f <= b and raw_rec.get(f, 0.0) > 0.05 * max_rec), None) for i, (a, b) in enumerate(norm_ranges)} if max_rec > 0.0 else {}

    prev_q: dict[str, Quaternion] = {}
    for fi in anim_frames:
        rec_n = SA.clamp(raw_rec.get(fi, 0.0) / norm_div, 0.0, 1.0) if max_rec > 0.0 else 0.0
        ff = next((win_fire.get(i) for i, (a, b) in enumerate(norm_ranges) if a <= fi <= b), None)
        trig = (SA.smoothstep(ff - 4.0, float(ff), float(fi)) * (1.0 - 0.55 * SA.smoothstep(ff + 19.0, ff + 37.0, float(fi)))) if ff is not None else 0.65
        _pose_weaver_frame(rig, fi, base_loc, fwd, left, up, wr_r, wr_l, pole_r, pole_l, rec_n, trig, fps, prev_q)
    SA.set_fcurve_interp(rig, "BEZIER")

    bpy.context.scene.frame_set(int(next((f for f in win_fire.values() if f is not None), anim_frames[0]))); bpy.context.view_layer.update()
    el, er = _bone_world(rig, "eye.L"), _bone_world(rig, "eye.R")
    eye_mid = 0.5 * (el + er) if (el and er) else (base_loc + up * (1.68 * float(scale)))
    lights = _add_gated_lights(col, eye_mid, fwd, left, up, norm_ranges, tf, name_prefix)
    vis_objs = list({id(o): o for o in (*all_objs, *rig.children_recursive)}.values())
    for o in vis_objs: SA.keyframe_visibility(o, norm_ranges, total_frames=tf)
    return {"rig": rig, "body": body, "equipped": equipped, "lights": lights, "all_objs": vis_objs, "eye_mid": eye_mid, "materials": mats, "wrist_targets": {"R": wr_r, "L": wr_l}, "visible_ranges": norm_ranges}
