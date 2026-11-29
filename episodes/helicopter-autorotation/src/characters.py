"""
characters.py — Photoreal 4K MPFB2 Olive-Tactical Airbus H145 Rescue Pilots Physically Inside `Heli_Root` (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

V3 Pro Overhaul:
  - Both 4K MPFB2 aviators (`Heli_Pilot` & `Heli_CoPilot`) are parented DIRECTLY inside `Heli_Root` at
    `(±0.42, -1.52, 0.00)` facing `-Y` (`yaw_deg = 0.0`), remaining VISIBLE across ALL 1800 frames so they
    are clearly seen through the H145's panoramic cockpit glass from outside AND up close in Beats 1B / 5A!
  - Professional Olive-Tactical Helicopter Pilot Uniform:
      * Matte olive-drab Nomex woven-twill flight suits (`#2D3624`) overriding default shirt/pants textures.
      * Full sculpted olive-drab tactical survival vest + high zipped flight collar + chest placket
        (completely covering the underlying Henley V-neck & buttons!), utility pouches, 4-point black
        harness straps, rotary quick-release steel buckle, and high-vis rescue crimson patches!
      * Form-fitting charcoal-olive tactical flight gloves (applied directly to hand/wrist/finger faces of
        the MPFB2 body mesh PLUS sculpted padded knuckle guards & wrist Velcro cuffs — ZERO bare pink hands!).
      * Matte olive-charcoal HGU-56/P aviation helmets with glossy curved smoked half-visors resting cleanly
        above the eyes, NVG forehead mounts, padded comms earcups, and slim curved boom mics below eye level!
  - Strictly obeys V12 Eye & Facial Realism (`visible_shadow = False`, per-actor `EnhancedEye` copy,
    relaxed `-5.0 deg` / alert `-7.0 deg` upper lids, jaw `<= 14 deg`, `UnderClothes_Shrink` before `ARMATURE`).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bmesh  # type: ignore[import-not-found]
import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parents[2]
_ROOT_SRC = _REPO_ROOT / "src"
for _p in (str(_SCRIPT_DIR), str(_ROOT_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import heli_contract as C  # noqa: E402
import heli_fuselage as HF  # noqa: E402
import heli_materials as M  # noqa: E402
import mpfb_characters as mc  # noqa: E402

_HERO_BLINK_EXCL: tuple[int, ...] = (116, 130, 152, 185, 225, 1291, 1345, 1410, 1450)


def _attach_to_bone(obj: bpy.types.Object, rig: bpy.types.Object, bone_name: str) -> None:
    bpy.context.view_layer.update()
    world_mat = obj.matrix_world.copy()
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_world = world_mat


def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """Apply UnderClothes_Shrink (-0.011 DISPLACE BEFORE ARMATURE) including upperarm & lowerarm."""
    inv_rig = rig.matrix_world.inverted()
    xf = inv_rig @ body.matrix_world
    pts = [xf @ v.co for v in body.data.vertices]
    if not pts:
        return
    z_foot = min(p.z for p in pts)
    z_crown = max(p.z for p in pts)
    scale_h = max(0.5, z_crown - z_foot) / 1.78
    z_lo = z_foot + 0.45 * scale_h
    z_hi = z_crown - 0.28 * scale_h

    excl_prefixes = ("head", "neck", "wrist", "hand", "finger", "thumb", "lowerleg", "foot", "toe")
    excl_weights: dict[int, float] = {}
    for vg in body.vertex_groups:
        vname = vg.name.lower()
        if any(vname.startswith(pref) for pref in excl_prefixes):
            idx = vg.index
            for v in body.data.vertices:
                for g in v.groups:
                    if g.group == idx and g.weight > 0.0:
                        excl_weights[v.index] = excl_weights.get(v.index, 0.0) + g.weight
                        break

    excluded_vids = {vid for vid, ew in excl_weights.items() if ew > 0.05}
    vg_shrink = body.vertex_groups.get("UnderClothes_Shrink") or body.vertex_groups.new(name="UnderClothes_Shrink")
    taper = 0.045 * scale_h
    for v, p in zip(body.data.vertices, pts):
        if v.index in excluded_vids or abs(p.x) >= 0.85 * scale_h or p.z < z_lo or p.z > z_hi:
            w = 0.0
        else:
            wx = 1.0 - C.smoothstep(0.75 * scale_h, 0.85 * scale_h, abs(p.x))
            wz_lo = C.smoothstep(z_lo, z_lo + taper, p.z)
            wz_hi = 1.0 - C.smoothstep(z_hi - taper, z_hi, p.z)
            w_excl = 1.0 - C.smoothstep(0.0, 0.05, excl_weights.get(v.index, 0.0))
            w = wx * wz_lo * wz_hi * w_excl
        if w > 0.001:
            vg_shrink.add([v.index], w, "REPLACE")

    mod = body.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.direction = "NORMAL"
    mod.mid_level = 0.0
    mod.strength = -0.011
    mod.vertex_group = vg_shrink.name

    arm_idx = next((i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        cur_idx = list(body.modifiers).index(mod)
        if cur_idx > arm_idx and hasattr(body.modifiers, "move"):
            body.modifiers.move(cur_idx, arm_idx)


def _enforce_v12_eyes(equipped: dict[str, bpy.types.Object]) -> None:
    """Disable eye/lash shadow blocking & ensure independent EnhancedEye node tree per actor."""
    for k in ("Eyes", "Eyelashes", "Eyebrows"):
        obj = equipped.get(k)
        if obj is not None:
            obj.visible_shadow = False
    eye_obj = equipped.get("Eyes")
    if eye_obj is not None and eye_obj.data:
        for mat in eye_obj.data.materials:
            if mat and mat.use_nodes and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "GROUP" and node.node_tree is not None:
                        node.node_tree = node.node_tree.copy()


def _apply_olive_suit_and_gloves(body: bpy.types.Object, equipped: dict[str, bpy.types.Object], tag: str) -> None:
    """
    1. Override Shirt/Pants with matte olive-drab Nomex woven-twill flight suit (`#2D3624`) + dark flight boots!
    2. Re-shade every hand/wrist/finger polygon on `body` with matte charcoal-olive Nomex/leather flight-glove
       material so BOTH pilots wear realistic articulated flight gloves with ZERO bare pink hand skin showing!
    """
    mat_suit = M.make_nomex_twill_mat(f"Mat_{tag}_OliveNomexSuit", (0.108, 0.138, 0.082), roughness=0.89)
    mat_boot = M.make_pbr(f"Mat_{tag}_TacticalBoot", (0.022, 0.024, 0.026), roughness=0.46)
    for k, m in (("Shirt", mat_suit), ("Pants", mat_suit), ("Shoes", mat_boot)):
        obj = equipped.get(k)
        if obj is not None and obj.data and hasattr(obj.data, "materials"):
            if len(obj.data.materials) == 0:
                obj.data.materials.append(m)
            else:
                for i in range(len(obj.data.materials)):
                    obj.data.materials[i] = m

    # Form-fitting Nomex/leather tactical flight glove shader mapped directly onto hand/wrist/finger vertices!
    mat_glove = M.make_nomex_twill_mat(f"Mat_{tag}_FlightGlove", (0.052, 0.062, 0.048), roughness=0.72)
    hand_prefs = ("wrist", "hand", "finger", "thumb", "metacarpal", "carpal")
    hand_vg_idxs = {vg.index for vg in body.vertex_groups if any(p in vg.name.lower() for p in hand_prefs)}
    if hand_vg_idxs and body.data and hasattr(body.data, "polygons"):
        glove_vids: set[int] = set()
        for v in body.data.vertices:
            w_sum = sum(g.weight for g in v.groups if g.group in hand_vg_idxs)
            if w_sum >= 0.22:
                glove_vids.add(v.index)
        if glove_vids:
            slot_idx = len(body.data.materials)
            body.data.materials.append(mat_glove)
            for poly in body.data.polygons:
                if any(vid in glove_vids for vid in poly.vertices):
                    poly.material_index = slot_idx


def _build_glove_cuffs_and_knuckles(name: str, rig: bpy.types.Object, col: bpy.types.Collection) -> list[bpy.types.Object]:
    """Add tactile Velcro wrist gauntlet cuffs & padded knuckle armor onto both gloved hands."""
    mat_cuff = M.make_nomex_twill_mat(f"Mat_{name}_GloveCuff", (0.042, 0.048, 0.038), roughness=0.78)
    mat_pad = M.make_pbr(f"Mat_{name}_KnucklePad", (0.030, 0.034, 0.032), roughness=0.45)
    out: list[bpy.types.Object] = []
    bpy.context.view_layer.update()
    for side in ("L", "R"):
        bname = f"wrist.{side}" if f"wrist.{side}" in rig.pose.bones else f"lowerarm02.{side}"
        if bname not in rig.pose.bones:
            continue
        wc = rig.matrix_world @ rig.pose.bones[bname].head
        bm = bmesh.new()
        HF.add_box(bm, (wc.x, wc.y, wc.z), (0.072, 0.072, 0.068), mat_idx=0, bevel_w=0.016)
        HF.add_box(bm, (wc.x, wc.y - 0.028, wc.z + 0.010), (0.056, 0.020, 0.022), mat_idx=1, bevel_w=0.005)
        obj = HF.new_bmesh_obj(f"{name}_{side}", bm, [mat_cuff, mat_pad], col, smooth=True)
        _attach_to_bone(obj, rig, bname)
        out.append(obj)
    return out


def _build_tactical_vest_and_harness(name: str, rig: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    """
    Professional Olive-Tactical Flight Survival Vest + High Zipped Nomex Collar + Utility Pouches +
    4-Point Black Harness + Metallic Quick-Release Rotary Buckle + Rescue Crimson Patches!
    Sits cleanly outside chest mesh, completely eliminating any Henley shirt V-neck or buttons.
    """
    mat_olive = M.make_nomex_twill_mat(f"Mat_{name}_VestOlive", (0.095, 0.122, 0.072), roughness=0.86)
    mat_dark = M.make_pbr(f"Mat_{name}_HarnessWeb", (0.032, 0.036, 0.040), roughness=0.74)
    mat_steel = M.make_pbr(f"Mat_{name}_BuckleSteel", (0.66, 0.70, 0.75), metallic=0.90, roughness=0.22)
    mat_red = M.make_pbr(f"Mat_{name}_RescuePatch", (0.78, 0.07, 0.05), roughness=0.48)

    bpy.context.view_layer.update()
    sc = rig.matrix_world @ rig.pose.bones["spine03"].head
    bm = bmesh.new()

    # 1. High Zipped Tactical Flight Collar + Full Chest Placket (100% covers Henley V-neck!)
    HF.add_box(bm, (sc.x, sc.y - 0.036, sc.z + 0.172), (0.176, 0.168, 0.110), mat_idx=0, bevel_w=0.018)
    HF.add_box(bm, (sc.x, sc.y - 0.146, sc.z + 0.048), (0.285, 0.068, 0.275), mat_idx=0, bevel_w=0.018)
    # Center metallic flight-suit zipper track
    HF.add_box(bm, (sc.x, sc.y - 0.181, sc.z + 0.060), (0.016, 0.010, 0.245), mat_idx=2, bevel_w=0.003)

    # 2. Sculpted Tactical Survival Vest Front Panels, MOLLE Loops & Zippered Chest Pouches
    for sx in (-1.0, +1.0):
        # Vest torso panel + shoulder pad yoke
        HF.add_box(bm, (sc.x + sx * 0.105, sc.y - 0.156, sc.z + 0.015), (0.126, 0.054, 0.295), mat_idx=0, bevel_w=0.014)
        HF.add_box(bm, (sc.x + sx * 0.132, sc.y - 0.062, sc.z + 0.148), (0.078, 0.125, 0.036), mat_idx=0, bevel_w=0.010)
        # Tactical survival utility pockets (lower chest) + radio/strobe clip (upper chest)
        HF.add_box(bm, (sc.x + sx * 0.118, sc.y - 0.184, sc.z - 0.055), (0.088, 0.032, 0.102), mat_idx=1, bevel_w=0.008)
        HF.add_box(bm, (sc.x + sx * 0.118, sc.y - 0.182, sc.z + 0.068), (0.074, 0.024, 0.052), mat_idx=1, bevel_w=0.006)
        # 4-Point Black Cockpit Harness Straps (tilted -8 deg matching chest contour)
        HF.add_box(bm, (sc.x + sx * 0.092, sc.y - 0.178, sc.z + 0.025), (0.048, 0.022, 0.300), mat_idx=1, bevel_w=0.004, rot_deg=(-8.0, 0.0, sx * -10.0))
        # High-visibility rescue crimson shoulder tab
        HF.add_box(bm, (sc.x + sx * 0.142, sc.y - 0.070, sc.z + 0.168), (0.066, 0.042, 0.014), mat_idx=3, bevel_w=0.003)

    # Center aviation rotary quick-release harness buckle + crimson RESCUE chest patch
    HF.add_box(bm, (sc.x, sc.y - 0.196, sc.z - 0.092), (0.074, 0.028, 0.074), mat_idx=2, bevel_w=0.012)
    HF.add_box(bm, (sc.x + 0.102, sc.y - 0.194, sc.z + 0.072), (0.064, 0.012, 0.026), mat_idx=3, bevel_w=0.002)

    obj = HF.new_bmesh_obj(name, bm, [mat_olive, mat_dark, mat_steel, mat_red], col, smooth=True)
    _attach_to_bone(obj, rig, "spine03")
    return obj


def _build_hgu56_helmet(
    name: str,
    rig: bpy.types.Object,
    col: bpy.types.Collection,
    accent_rgb: tuple[float, float, float],
) -> bpy.types.Object:
    """Matte Olive-Charcoal HGU-56/P Aviation Helmet with Glossy Smoked Half-Visor, NVG Mount & Eye-Clear Boom Mic."""
    mat_shell = M.make_weathered_aircraft_paint(
        f"Mat_{name}_ShellOlive", (0.088, 0.106, 0.072), (0.048, 0.058, 0.040),
        rough_lo=0.38, rough_hi=0.58, metallic=0.08, coat=0.14, bump_str=0.03,
    )
    mat_stripe = M.make_pbr(f"Mat_{name}_Stripe", accent_rgb, metallic=0.14, roughness=0.28, coat=0.45)
    mat_visor = M.make_pbr(f"Mat_{name}_SmokedVisor", (0.022, 0.032, 0.046), metallic=0.52, roughness=0.04, coat=0.95)
    mat_blk = M.make_pbr(f"Mat_{name}_CommsBlk", (0.022, 0.024, 0.028), metallic=0.25, roughness=0.46)

    bpy.context.view_layer.update()
    hc = rig.matrix_world @ rig.pose.bones["head"].head
    cz = hc.z + 0.098
    cy = hc.y + 0.006
    bm = bmesh.new()

    bmesh.ops.create_uvsphere(
        bm, u_segments=26, v_segments=18, radius=1.0,
        matrix=Matrix.Translation((hc.x, cy, cz)) @ Matrix.Diagonal((0.106, 0.118, 0.106, 1.0)),
    )
    del_faces = []
    for f in bm.faces:
        fc = f.calc_center_median()
        if fc.y < cy - 0.042 and fc.z < cz + 0.038:
            del_faces.append(f)
        elif fc.z < cz - 0.056:
            del_faces.append(f)
        else:
            f.material_index = 1 if abs(fc.x - hc.x) < 0.018 else 0
    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")

    # Curved glossy smoked visor housing + NVG forehead mount bracket (rests cleanly ABOVE eyes!)
    HF.add_box(bm, (hc.x, cy - 0.098, cz + 0.044), (0.152, 0.048, 0.046), mat_idx=2, bevel_w=0.014, rot_deg=(-20.0, 0.0, 0.0))
    HF.add_box(bm, (hc.x, cy - 0.118, cz + 0.068), (0.044, 0.028, 0.032), mat_idx=3, bevel_w=0.004, rot_deg=(-12.0, 0.0, 0.0))

    # Padded comms earcups + slim curved boom microphone strictly below eye level (`hc.z - 0.008`)!
    for sx in (-1.0, +1.0):
        HF.add_box(bm, (hc.x + sx * 0.102, cy - 0.004, hc.z + 0.062), (0.030, 0.068, 0.080), mat_idx=3, bevel_w=0.009)
    p0 = Vector((hc.x - 0.098, cy - 0.018, hc.z + 0.024))
    p1 = Vector((hc.x - 0.076, cy - 0.108, hc.z - 0.004))
    p2 = Vector((hc.x - 0.030, cy - 0.118, hc.z - 0.008))
    HF.add_strut(bm, p0, p1, 0.0040, 0.0040, mat_idx=3, segs=8)
    HF.add_strut(bm, p1, p2, 0.0040, 0.0040, mat_idx=3, segs=8)
    HF.add_box(bm, (p2.x, p2.y, p2.z), (0.020, 0.015, 0.015), mat_idx=3, bevel_w=0.004)

    obj = HF.new_bmesh_obj(name, bm, [mat_shell, mat_stripe, mat_visor, mat_blk], col, smooth=True)
    _attach_to_bone(obj, rig, "head")
    return obj


def _apply_actor_face(
    rig: bpy.types.Object,
    f: int,
    jaw_deg: float,
    brow_lift: float,
    smile: float,
    eye_yaw_deg: float,
    eye_pitch_deg: float,
    force_alert_lids: bool = False,
) -> None:
    jaw_clamped = C.clamp(jaw_deg, 0.0, 14.0)
    t_val = (f - 1) / float(C.FPS)
    suppress_blink = force_alert_lids or any(abs(f - h) <= 6 for h in _HERO_BLINK_EXCL)
    mc.apply_facial_acting(
        rig,
        t=t_val,
        frame=f,
        jaw_open_deg=jaw_clamped,
        brow_lift=brow_lift,
        smile=smile,
        blink_period=999.0 if suppress_blink else 3.8,
        blink_phase=0.35,
        eye_yaw_deg=eye_yaw_deg,
        eye_pitch_deg=eye_pitch_deg,
        lip_narrow=0.0,
    )
    if suppress_blink:
        lid_open = -7.0 if force_alert_lids else -5.0
        mc.set_bone_char_rot(rig, "orbicularis03.L", lid_open, 0.0, 0.0, frame=f)
        mc.set_bone_char_rot(rig, "orbicularis03.R", lid_open, 0.0, 0.0, frame=f)


def _pose_seated_body(
    rig: bpy.types.Object,
    torso_fwd_deg: float,
    torso_twist_deg: float,
    head_pitch_deg: float,
    head_yaw_deg: float,
    frame: int,
) -> None:
    for side in ("L", "R"):
        mc.set_bone_char_rot(rig, f"thigh01.{side}", -82.0, 0.0, 0.0, frame=frame)
        mc.set_bone_char_rot(rig, f"shin01.{side}", 76.0, 0.0, 0.0, frame=frame)
    for b, w_f, w_t in (("spine05", 0.25, 0.25), ("spine04", 0.25, 0.25), ("spine03", 0.20, 0.25), ("spine02", 0.15, 0.15), ("spine01", 0.15, 0.10)):
        mc.set_bone_char_rot(rig, b, torso_fwd_deg * w_f, 0.0, torso_twist_deg * w_t, frame=frame)
    mc.set_bone_char_rot(rig, "neck01", -torso_fwd_deg * 0.30 + head_pitch_deg * 0.45, 0.0, head_yaw_deg * 0.40, frame=frame)
    mc.set_bone_char_rot(rig, "head", -torso_fwd_deg * 0.25 + head_pitch_deg * 0.55, 0.0, head_yaw_deg * 0.60, frame=frame)


def _pose_arms_fk(
    rig: bpy.types.Object,
    ua_l: tuple[float, float, float],
    la_l: tuple[float, float, float],
    ua_r: tuple[float, float, float],
    la_r: tuple[float, float, float],
    hand_l: str,
    hand_r: str,
    frame: int,
) -> None:
    for tw in ("upperarm02.L", "lowerarm02.L", "upperarm02.R", "lowerarm02.R"):
        if tw in rig.pose.bones:
            pb_tw = rig.pose.bones[tw]
            pb_tw.rotation_mode = "QUATERNION"
            pb_tw.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb_tw.keyframe_insert("rotation_quaternion", frame=frame)
    mc.apply_arm_with_clavicle(rig, "L", ua_l, la_l, frame=frame)
    mc.apply_arm_with_clavicle(rig, "R", ua_r, la_r, frame=frame)
    mc.apply_hand_gesture(rig, "L", hand_l.lower(), frame=frame)
    mc.apply_hand_gesture(rig, "R", hand_r.lower(), frame=frame)


def _animate_pilot(rig: bpy.types.Object) -> None:
    """Pilot (Right Seat PIC, X=+0.42 m): panic slam collective DOWN in Beat 1B -> focus & haul UP + relief in Beat 5A!"""
    kfs = sorted(
        {1, 60, 100}
        | set(range(114, 244, 4))
        | {320, 600, 960, 1280}
        | set(range(1291, 1452, 4))
        | {1520, 1685, 1800}
    )
    for f in kfs:
        ff = float(f)
        if ff <= 250.0:
            slam_u = C.smootherstep(138.0, 178.0, ff)
            shudder = 2.4 * math.exp(-0.08 * max(0.0, ff - 116.0)) * math.sin((ff - 116.0) * 1.4) if ff >= 114.0 else 0.0
            torso_fwd = C.lerp(7.0, 12.0, slam_u) + shudder * 0.5
            head_yaw = C.lerp(-14.0, -4.0, C.smootherstep(148.0, 210.0, ff)) if ff >= 114.0 else -6.0
            head_pitch = C.lerp(10.0, 5.0, C.smootherstep(148.0, 210.0, ff)) if ff >= 114.0 else 4.0
            _pose_seated_body(rig, torso_fwd, -5.0, head_pitch, head_yaw, frame=f)
            ua_l = (-14.0, 32.0, -14.0)
            la_l = (-34.0, 8.0, -22.0)
            ua_r = (C.lerp(-18.0, -10.0, slam_u), -32.0, 12.0)
            la_r = (C.lerp(-32.0, -18.0, slam_u), -6.0, 16.0)
            _pose_arms_fk(rig, ua_l, la_l, ua_r, la_r, "fist", "fist", frame=f)
            jaw = 8.5 + 2.5 * math.sin((ff - 116.0) * 0.22) if 114.0 <= ff < 195.0 else 4.5
            _apply_actor_face(rig, f, jaw_deg=jaw, brow_lift=-0.80, smile=0.0, eye_yaw_deg=head_yaw * 0.8, eye_pitch_deg=-10.0, force_alert_lids=True)
        elif ff < 1291.0:
            _pose_seated_body(rig, 9.0, -4.0, 5.0, -4.0, frame=f)
            _pose_arms_fk(rig, (-14.0, 32.0, -14.0), (-34.0, 8.0, -22.0), (-10.0, -32.0, 12.0), (-20.0, -6.0, 16.0), "fist", "fist", frame=f)
            _apply_actor_face(rig, f, jaw_deg=2.5, brow_lift=-0.42, smile=0.0, eye_yaw_deg=-3.0, eye_pitch_deg=-5.0, force_alert_lids=False)
        else:
            pull_u = C.smootherstep(1335.0, 1418.0, ff)
            relief_u = C.smootherstep(1414.0, 1448.0, ff)
            _pose_seated_body(rig, C.lerp(10.0, 4.5, pull_u), -4.0, C.lerp(6.5, 1.5, pull_u) + 3.0 * math.sin(math.pi * relief_u), C.lerp(-3.0, -8.0, relief_u), frame=f)
            ua_l = (C.lerp(-14.0, -12.0, pull_u), 32.0, -14.0)
            la_l = (C.lerp(-34.0, -40.0, pull_u), 8.0, -22.0)
            ua_r = (C.lerp(-10.0, -24.0, pull_u), -32.0, 12.0)
            la_r = (C.lerp(-20.0, -42.0, pull_u), -6.0, 16.0)
            _pose_arms_fk(rig, ua_l, la_l, ua_r, la_r, "fist", "fist", frame=f)
            _apply_actor_face(
                rig, f,
                jaw_deg=C.lerp(2.8, 1.2, relief_u),
                brow_lift=C.lerp(-0.48, 0.24, relief_u),
                smile=C.lerp(0.0, 0.46, relief_u),
                eye_yaw_deg=C.lerp(-3.0, -8.0, relief_u),
                eye_pitch_deg=-3.0,
                force_alert_lids=(ff < 1415.0),
            )


def _animate_copilot(rig: bpy.types.Object) -> None:
    """Co-Pilot (Left Seat, X=-0.42 m): urgent emergency checklist & pointing forward -> relieved smile & nod!"""
    kfs = sorted(
        {1, 60, 100}
        | set(range(114, 244, 4))
        | {320, 600, 960, 1280}
        | set(range(1291, 1452, 4))
        | {1520, 1685, 1800}
    )
    for f in kfs:
        ff = float(f)
        if ff <= 250.0:
            pt_u = C.smootherstep(122.0, 158.0, ff)
            _pose_seated_body(rig, 9.5, 6.0, C.lerp(7.0, 11.0, pt_u), C.lerp(18.0, 8.0, pt_u), frame=f)
            ua_l = (-14.0, 32.0, -12.0)
            la_l = (-34.0, 6.0, -18.0)
            ua_r = (C.lerp(-20.0, -44.0, pt_u), -24.0, C.lerp(12.0, 22.0, pt_u))
            la_r = (C.lerp(-36.0, -14.0, pt_u), 0.0, C.lerp(14.0, 10.0, pt_u))
            _pose_arms_fk(rig, ua_l, la_l, ua_r, la_r, "fist", "point", frame=f)
            jaw = 7.5 + 3.0 * math.sin((ff - 116.0) * 0.28) if ff >= 114.0 else 3.5
            _apply_actor_face(rig, f, jaw_deg=jaw, brow_lift=-0.72, smile=0.0, eye_yaw_deg=12.0, eye_pitch_deg=-9.0, force_alert_lids=True)
        elif ff < 1291.0:
            _pose_seated_body(rig, 8.0, 6.0, 6.0, 10.0, frame=f)
            _pose_arms_fk(rig, (-14.0, 32.0, -12.0), (-34.0, 6.0, -18.0), (-18.0, -28.0, 14.0), (-36.0, -6.0, 16.0), "fist", "fist", frame=f)
            _apply_actor_face(rig, f, jaw_deg=2.2, brow_lift=-0.35, smile=0.0, eye_yaw_deg=10.0, eye_pitch_deg=-6.0, force_alert_lids=False)
        else:
            call_u = C.smootherstep(1320.0, 1385.0, ff)
            relief_u = C.smootherstep(1412.0, 1448.0, ff)
            _pose_seated_body(rig, 7.0, 8.0, 4.0 + 4.5 * math.sin(math.pi * relief_u), C.lerp(14.0, 20.0, relief_u), frame=f)
            _pose_arms_fk(rig, (-14.0, 32.0, -12.0), (-34.0, 6.0, -18.0), (-16.0, -30.0, 14.0), (-36.0, -6.0, 16.0), "open", "fist", frame=f)
            _apply_actor_face(
                rig, f,
                jaw_deg=C.lerp(7.0, 1.5, relief_u) if call_u > 0.1 else 2.5,
                brow_lift=C.lerp(-0.32, 0.28, relief_u),
                smile=C.lerp(0.0, 0.50, relief_u),
                eye_yaw_deg=14.0,
                eye_pitch_deg=-4.0,
                force_alert_lids=(ff < 1412.0),
            )


def _aviator_cfg(height_m: float, iris_rgb: tuple[float, float, float]) -> dict[str, Any]:
    return {
        "gender": 1.0,
        "age": 0.54,
        "muscle": 0.64,
        "weight": 0.46,
        "height": 0.58,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": float(height_m),
        "skin_assets": ["middleage_caucasian_male.mhmat", "old_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow003.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short04.mhclo", "short02.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.10, 0.08, 0.06),
        "hair_tint_fac": 0.70,
        "hair_value_boost": 0.72,
        "hair_roughness": 0.30,
        "brow_tint_fac": 0.60,
        "iris_major_rgb": iris_rgb,
        "iris_minor_rgb": (iris_rgb[0] * 0.45, iris_rgb[1] * 0.45, iris_rgb[2] * 0.45),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo", "mindfront_male_trousers_1.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo", "punkduck_medieval_boots.mhclo"],
    }


def _spawn_aviator_in_heli(
    name: str,
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    local_pos: tuple[float, float, float],
    yaw_deg: float,
    height_m: float,
    iris_rgb: tuple[float, float, float],
    helmet_accent: tuple[float, float, float],
    tag: str,
) -> dict[str, Any]:
    """Spawn MPFB2 aviator inside `Heli_Root` (at World Identity), equip Olive-Tactical Flight Gear, and parent to `Heli_Root`!"""
    res = mc.create_realistic_scientist(
        name=name,
        floor_z=float(local_pos[2]) - 0.335,
        start_xy=(float(local_pos[0]), float(local_pos[1])),
        yaw_deg=float(yaw_deg),
        cfg=_aviator_cfg(height_m=height_m, iris_rgb=iris_rgb),
    )
    rig: bpy.types.Object = res["rig"]
    body: bpy.types.Object = res["body"]
    equipped: dict[str, bpy.types.Object] = res["equipped"]
    HF.link_obj(rig, col)
    HF.link_obj(body, col)
    for o in equipped.values():
        if o is not None:
            HF.link_obj(o, col)
    bpy.context.view_layer.update()

    _enforce_v12_eyes(equipped)
    _apply_olive_suit_and_gloves(body, equipped, tag)
    _apply_underclothes_shrink(body, rig)
    helmet = _build_hgu56_helmet(f"Char_H145_{tag}Helmet", rig, col, accent_rgb=helmet_accent)
    vest = _build_tactical_vest_and_harness(f"Char_H145_{tag}Vest", rig, col)
    cuffs = _build_glove_cuffs_and_knuckles(f"Char_H145_{tag}Glove", rig, col)

    # Parent rig directly to `Heli_Root` (which is at World Identity `(0,0,0)` during build!)
    rig.parent = heli_root
    rig.matrix_parent_inverse = Matrix.Identity(4)
    return {"rig": rig, "body": body, "helmet": helmet, "vest": vest, "cuffs": cuffs, "equipped": equipped}


def build_characters(
    heli_root: bpy.types.Object,
    col: bpy.types.Collection,
    total_frames: int = C.TOTAL_FRAMES,
) -> dict[str, Any]:
    """Build 2 Photoreal 4K MPFB2 Olive-Tactical Pilots physically seated & parented inside `Heli_Root`!"""
    _ = total_frames
    pilot = _spawn_aviator_in_heli(
        name="Heli_Pilot",
        heli_root=heli_root,
        col=col,
        local_pos=C.CREW["pilot_pos"],
        yaw_deg=float(C.CREW["pilot_yaw_deg"]),
        height_m=1.78,
        iris_rgb=(0.18, 0.36, 0.54),
        helmet_accent=(0.76, 0.07, 0.05),
        tag="Pilot",
    )
    _animate_pilot(pilot["rig"])

    copilot = _spawn_aviator_in_heli(
        name="Heli_CoPilot",
        heli_root=heli_root,
        col=col,
        local_pos=C.CREW["copilot_pos"],
        yaw_deg=float(C.CREW["copilot_yaw_deg"]),
        height_m=1.75,
        iris_rgb=(0.38, 0.28, 0.14),
        helmet_accent=(0.88, 0.64, 0.08),
        tag="CoPilot",
    )
    _animate_copilot(copilot["rig"])
    return {"pilot": pilot, "copilot": copilot}
