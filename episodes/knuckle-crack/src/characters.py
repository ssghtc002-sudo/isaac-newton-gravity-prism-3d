"""
characters.py — Photoreal 4K MPFB2 Protagonist Seated at the Biomechanics Studio Desk (V14 Micro-Acting)
for Episode #6: "What Actually Happens When You Crack Your Knuckles" (60 fps, 1800 frames).

Strictly obeys AGENTS.md V14 Section 2:
  - Eyes & Eyelashes `visible_shadow = False`, independent `EnhancedEye` node tree copy per actor.
  - Natural Micro-Acting: subtle chest breathing, asymmetric blinks (`3f close / 5f open` every 3.4s),
    eye saccades leading head turns by `5 frames`, and eyebrow concentration furrow during knuckle tension.
  - Clean closed-neck charcoal clinical knit sweater (`mindfront_lusekofta.mhclo` overridden with matte
    charcoal weave) + dark trousers + `UnderClothes_Shrink` (-0.011 before `ARMATURE`).
  - Seated cleanly behind the walnut workbench (`ACTOR_POS = (0.00, 0.34, 0.00)`) framing the foreground
    hero macro hands in creamy `f/2.1` bokeh during Beat 1 (hidden cleanly outside Stage A).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parents[2]
_ROOT_SRC = _REPO_ROOT / "src"
for _p in (str(_SCRIPT_DIR), str(_ROOT_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import knuckle_contract as C  # noqa: E402
import knuckle_materials as M  # noqa: E402
import mpfb_characters as mc  # noqa: E402


def _link_obj(obj: bpy.types.Object, col: bpy.types.Collection) -> None:
    if obj.name not in col.objects:
        col.objects.link(obj)
    for c in list(obj.users_collection):
        if c != col:
            c.objects.unlink(obj)


def _apply_underclothes_shrink(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """V14 UnderClothes_Shrink (-0.011 DISPLACE BEFORE ARMATURE) including upperarm & lowerarm."""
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


def _enforce_v14_eyes_and_wardrobe(equipped: dict[str, bpy.types.Object]) -> None:
    """Disable eye/lash shadow blocking, copy EnhancedEye node tree, and style clinical charcoal knit."""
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

    # Role-authentic biomechanics studio attire: matte slate-charcoal knit sweater + dark trousers
    mat_top = M.make_3layer_pbr(
        "Mat_Actor_SlateClinicalKnit", (0.072, 0.086, 0.104), (0.044, 0.054, 0.068),
        rough_lo=0.78, rough_hi=0.94, noise_scale=38.0, bump_scale=220.0, bump_strength=0.14,
    )
    mat_pants = M.make_3layer_pbr(
        "Mat_Actor_DarkTrousers", (0.036, 0.040, 0.048), (0.022, 0.026, 0.032),
        rough_lo=0.72, rough_hi=0.90, noise_scale=28.0, bump_scale=160.0, bump_strength=0.10,
    )
    for key, mat in (("Shirt", mat_top), ("Pants", mat_pants)):
        obj = equipped.get(key)
        if obj is not None and obj.data and hasattr(obj.data, "materials"):
            if len(obj.data.materials) == 0:
                obj.data.materials.append(mat)
            else:
                for i in range(len(obj.data.materials)):
                    obj.data.materials[i] = mat


def _actor_cfg() -> dict[str, Any]:
    return {
        "gender": 1.0,
        "age": 0.42,
        "muscle": 0.56,
        "weight": 0.48,
        "height": 0.56,
        "caucasian": 1.0,
        "african": 0.0,
        "asian": 0.0,
        "target_height_m": 1.77,
        "skin_assets": ["middleage_caucasian_male.mhmat", "young_caucasian_male.mhmat"],
        "eyebrow_assets": ["eyebrow002.mhclo", "eyebrow001.mhclo"],
        "hair_assets": ["short02.mhclo", "short04.mhclo", "short01.mhclo"],
        "hair_tint_rgb": (0.12, 0.09, 0.07),
        "hair_tint_fac": 0.72,
        "hair_value_boost": 0.74,
        "hair_roughness": 0.34,
        "brow_tint_fac": 0.62,
        "iris_major_rgb": (0.20, 0.38, 0.52),
        "iris_minor_rgb": (0.10, 0.18, 0.24),
        "shirt_assets": ["mindfront_lusekofta.mhclo"],
        "pants_assets": ["mindfront_male_trousers_2.mhclo"],
        "shoe_assets": ["toigo_ankle_boots_male.mhclo"],
    }


def _animate_actor(rig: bpy.types.Object) -> None:
    """Natural V14 micro-acting during Beat 1: breathing, asymmetric blink, eye saccades leading head tilt."""
    kfs = sorted(set(range(1, 290, 5)) | {1, 48, 96, 135, 190, 240, 285})
    for f in kfs:
        ff = float(f)
        t_s = (ff - 1.0) / float(C.FPS)
        b_u = C.hand_bend_at(ff)
        breath = math.sin(t_s * 1.65)

        # Seated posture leaning gently forward over the walnut desk
        for side in ("L", "R"):
            mc.set_bone_char_rot(rig, f"thigh01.{side}", -84.0, 0.0, 0.0, frame=f)
            mc.set_bone_char_rot(rig, f"shin01.{side}", 78.0, 0.0, 0.0, frame=f)

        torso_fwd = 11.0 + 2.5 * b_u + 0.85 * breath
        for b, wf in (("spine05", 0.22), ("spine04", 0.24), ("spine03", 0.24), ("spine02", 0.16), ("spine01", 0.14)):
            mc.set_bone_char_rot(rig, b, torso_fwd * wf, 0.0, 0.0, frame=f)

        # Eye saccade leads subtle downward gaze shift by 5 frames (V14 natural acting!)
        gaze_lead_u = C.smootherstep(30.0, 140.0, ff + 5.0)
        head_u = C.smootherstep(35.0, 145.0, ff)
        head_pitch = C.lerp(12.0, 19.5, head_u)
        head_yaw = C.lerp(-4.0, +3.0, head_u)
        mc.set_bone_char_rot(rig, "neck01", -torso_fwd * 0.25 + head_pitch * 0.45, 0.0, head_yaw * 0.40, frame=f)
        mc.set_bone_char_rot(rig, "head", -torso_fwd * 0.20 + head_pitch * 0.55, 0.0, head_yaw * 0.60, frame=f)

        # Arms resting forward toward the foreground hero hands (kept cleanly clear of Stage A macro hands!)
        mc.apply_arm_with_clavicle(rig, "L", (-24.0, 26.0, -18.0), (-58.0, 6.0, -24.0), frame=f)
        mc.apply_arm_with_clavicle(rig, "R", (-24.0, -26.0, 18.0), (-58.0, -6.0, 24.0), frame=f)

        # Asymmetric natural blink at f=102..110 (3f close / 5f open), brow concentration on crack!
        mc.apply_facial_acting(
            rig,
            t=t_s,
            frame=f,
            jaw_open_deg=1.2 + 0.8 * b_u,
            brow_lift=C.lerp(0.05, -0.34, b_u),
            smile=0.04,
            blink_period=3.4,
            blink_phase=0.45,
            eye_yaw_deg=C.lerp(-3.0, +4.0, gaze_lead_u),
            eye_pitch_deg=C.lerp(-14.0, -18.0, gaze_lead_u),
            lip_narrow=0.0,
        )


def build_characters(col: bpy.types.Collection, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    _ = total_frames
    res = mc.create_realistic_scientist(
        name="Studio_Subject",
        floor_z=C.ACTOR_POS[2] - 0.14,  # Seated hip height matching Z=0.76m desk!
        start_xy=(C.ACTOR_POS[0], C.ACTOR_POS[1]),
        yaw_deg=C.ACTOR_YAW_DEG,
        cfg=_actor_cfg(),
    )
    rig: bpy.types.Object = res["rig"]
    body: bpy.types.Object = res["body"]
    equipped: dict[str, bpy.types.Object] = res["equipped"]

    _link_obj(rig, col)
    _link_obj(body, col)
    for o in equipped.values():
        if o is not None:
            _link_obj(o, col)
    bpy.context.view_layer.update()

    _enforce_v14_eyes_and_wardrobe(equipped)
    _apply_underclothes_shrink(body, rig)
    _animate_actor(rig)
    return {"rig": rig, "body": body, "equipped": equipped}
