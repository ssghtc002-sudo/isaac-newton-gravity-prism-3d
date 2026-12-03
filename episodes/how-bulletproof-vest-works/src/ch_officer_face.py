"""
ch_officer_face.py — Rigify Facial Expression Controller for `Target_Officer`
(`how-bulletproof-vest-works`):
  - Beat 1–2 (`shock`): Clean anatomical `jaw_master` local `+X` opening (`<= 11.5°`),
    subtle realistic brow lift (`+2.6 mm`) & upper-lid lift (`+1.3 mm`), ZERO vertical
    `lip.T`/`lip.B` center tearing.
  - Beat 6B (`smirk`): Confident subtle smile as he inspects the flattened slug.
  - Beat 6C (`sarc_smile` + `wink`): Right as he flicks the bullet aside (`f=1460`),
    a quirky lopsided sarcastic smirk curls up his left corner with a cocked sceptical
    right eyebrow, followed by a crisp left-eye wink (`f=1494..1538`, peak `f=1506..1524`)
    inside the hero close-up!
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

from ch_rig_pose import _set_rig_bone_arm_loc
from ch_rig_utils import _find_bone_name


def collect_officer_face_bones(arm: bpy.types.Object) -> dict[str, str | list[str] | None]:
    """Resolve available Rigify face control bones once before the keyframe loop."""
    pb = arm.pose.bones
    return {
        "jaw": _find_bone_name(arm, ("jaw_master", "jaw", "DEF-jaw")),
        "eyes": _find_bone_name(arm, ("eyes",)),
        "lip_l": _find_bone_name(arm, ("lip.L", "lips.L")),
        "lip_r": _find_bone_name(arm, ("lip.R", "lips.R")),
        "lip_t_l": "lip.T.L.001" if "lip.T.L.001" in pb else None,
        "lip_b_l": "lip.B.L.001" if "lip.B.L.001" in pb else None,
        "lip_t_r": "lip.T.R.001" if "lip.T.R.001" in pb else None,
        "lip_b_r": "lip.B.R.001" if "lip.B.R.001" in pb else None,
        "brow_l": [b for b in ("brow.T.L.001", "brow.T.L.002", "brow.T.L.003") if b in pb],
        "brow_r": [b for b in ("brow.T.R.001", "brow.T.R.002", "brow.T.R.003") if b in pb],
        "lid_t_l_mid": "lid.T.L.002" if "lid.T.L.002" in pb else None,
        "lid_t_l_side": [b for b in ("lid.T.L.001", "lid.T.L.003") if b in pb],
        "lid_b_l_mid": "lid.B.L.002" if "lid.B.L.002" in pb else None,
        "lid_b_l_side": [b for b in ("lid.B.L.001", "lid.B.L.003") if b in pb],
        "lid_t_r_mid": "lid.T.R.002" if "lid.T.R.002" in pb else None,
        "lid_b_r_mid": "lid.B.R.002" if "lid.B.R.002" in pb else None,
        "cheek_l": [b for b in ("cheek.T.L.001", "cheek.B.L.001") if b in pb],
    }


def apply_officer_face_frame(
    arm: bpy.types.Object,
    basis: tuple[Vector, Vector, Vector],
    face_bones: dict[str, str | list[str] | None],
    *,
    jaw_deg: float,
    shock: float,
    smirk: float,
    sarc_smile: float,
    wink: float,
    eye_df: float,
    eye_dr: float,
    eye_du: float,
    frame: int,
) -> None:
    """Keyframe all Rigify facial controls cleanly for a single frame."""
    jaw_b = face_bones["jaw"]
    if isinstance(jaw_b, str) and jaw_b in arm.pose.bones:
        pb_j = arm.pose.bones[jaw_b]
        pb_j.rotation_mode = "XYZ"
        pb_j.rotation_euler = (math.radians(max(0.0, min(14.0, jaw_deg))), 0.0, 0.0)
        pb_j.keyframe_insert("rotation_euler", frame=frame)

    eyes_b = face_bones["eyes"]
    if isinstance(eyes_b, str):
        _set_rig_bone_arm_loc(arm, eyes_b, basis, df=eye_df, dr=eye_dr, du=eye_du, frame=frame)

    # ── Eyebrows: subtle startled lift on shock; sceptical cocked right brow + winking left brow dip ──
    for bb in face_bones["brow_l"] or []:
        w_mid = 1.0 if bb.endswith(".002") else 0.72
        du = 0.0026 * shock - (0.0012 * sarc_smile + 0.0034 * wink) * w_mid
        _set_rig_bone_arm_loc(arm, bb, basis, df=0.0, dr=0.0, du=du, frame=frame)

    for bb in face_bones["brow_r"] or []:
        w_mid = 1.0 if bb.endswith(".002") else 0.68
        du = 0.0026 * shock + 0.0050 * sarc_smile * w_mid
        _set_rig_bone_arm_loc(arm, bb, basis, df=0.0, dr=0.0, du=du, frame=frame)

    # ── Eyelids: left eye winks cleanly shut; right eye stays alert & cheeky ──
    lid_t_l_mid = face_bones["lid_t_l_mid"]
    if isinstance(lid_t_l_mid, str):
        _set_rig_bone_arm_loc(
            arm, lid_t_l_mid, basis,
            df=0.0, dr=0.0, du=0.0013 * shock - 0.0118 * wink, frame=frame,
        )
    for lb in face_bones["lid_t_l_side"] or []:
        _set_rig_bone_arm_loc(arm, lb, basis, df=0.0, dr=0.0, du=-0.0080 * wink, frame=frame)

    lid_b_l_mid = face_bones["lid_b_l_mid"]
    if isinstance(lid_b_l_mid, str):
        _set_rig_bone_arm_loc(
            arm, lid_b_l_mid, basis,
            df=0.0, dr=0.0, du=0.0016 * sarc_smile + 0.0058 * wink, frame=frame,
        )
    for lb in face_bones["lid_b_l_side"] or []:
        _set_rig_bone_arm_loc(
            arm, lb, basis,
            df=0.0, dr=0.0, du=0.0010 * sarc_smile + 0.0038 * wink, frame=frame,
        )

    lid_t_r_mid = face_bones["lid_t_r_mid"]
    if isinstance(lid_t_r_mid, str):
        _set_rig_bone_arm_loc(
            arm, lid_t_r_mid, basis,
            df=0.0, dr=0.0, du=0.0013 * shock + 0.0014 * sarc_smile, frame=frame,
        )
    lid_b_r_mid = face_bones["lid_b_r_mid"]
    if isinstance(lid_b_r_mid, str):
        _set_rig_bone_arm_loc(arm, lid_b_r_mid, basis, df=0.0, dr=0.0, du=0.0009 * sarc_smile, frame=frame)

    # ── Left cheek zygomatic lift (bunches naturally under the winking eye & crooked smirk) ──
    for cb in face_bones["cheek_l"] or []:
        _set_rig_bone_arm_loc(
            arm, cb, basis,
            df=0.0016 * sarc_smile,
            dr=-0.0010 * sarc_smile,
            du=0.0044 * sarc_smile + 0.0032 * wink,
            frame=frame,
        )

    # ── Lips: wide tense horizontal shock gasp -> mild hero smirk -> quirky sarcastic crooked grin ──
    lip_l = face_bones["lip_l"]
    if isinstance(lip_l, str):
        _set_rig_bone_arm_loc(
            arm, lip_l, basis,
            df=-0.0022 * smirk - 0.0046 * sarc_smile - 0.0038 * shock,
            dr=-0.0025 * smirk - 0.0050 * sarc_smile - 0.0072 * shock,
            du=0.0042 * smirk + 0.0074 * sarc_smile + 0.0018 * wink - 0.0032 * shock,
            frame=frame,
        )
    lip_t_l = face_bones["lip_t_l"]
    if isinstance(lip_t_l, str):
        _set_rig_bone_arm_loc(
            arm, lip_t_l, basis,
            df=-0.0022 * sarc_smile - 0.0012 * shock,
            dr=-0.0020 * sarc_smile - 0.0034 * shock,
            du=0.0040 * sarc_smile + 0.0008 * wink + 0.0016 * shock,
            frame=frame,
        )
    lip_b_l = face_bones["lip_b_l"]
    if isinstance(lip_b_l, str):
        _set_rig_bone_arm_loc(
            arm, lip_b_l, basis,
            df=-0.0022 * sarc_smile - 0.0016 * shock,
            dr=-0.0020 * sarc_smile - 0.0036 * shock,
            du=0.0040 * sarc_smile + 0.0008 * wink - 0.0028 * shock,
            frame=frame,
        )

    lip_r = face_bones["lip_r"]
    if isinstance(lip_r, str):
        _set_rig_bone_arm_loc(
            arm, lip_r, basis,
            df=-0.0010 * smirk + 0.0012 * sarc_smile - 0.0038 * shock,
            dr=0.0016 * smirk - 0.0026 * sarc_smile + 0.0072 * shock,
            du=0.0022 * smirk - 0.0040 * sarc_smile - 0.0032 * shock,
            frame=frame,
        )
    lip_t_r = face_bones["lip_t_r"]
    if isinstance(lip_t_r, str):
        _set_rig_bone_arm_loc(
            arm, lip_t_r, basis,
            df=0.0006 * sarc_smile - 0.0012 * shock,
            dr=-0.0010 * sarc_smile + 0.0034 * shock,
            du=-0.0012 * sarc_smile + 0.0016 * shock,
            frame=frame,
        )
    lip_b_r = face_bones["lip_b_r"]
    if isinstance(lip_b_r, str):
        _set_rig_bone_arm_loc(
            arm, lip_b_r, basis,
            df=0.0006 * sarc_smile - 0.0016 * shock,
            dr=-0.0010 * sarc_smile + 0.0036 * shock,
            du=-0.0012 * sarc_smile - 0.0028 * shock,
            frame=frame,
        )
