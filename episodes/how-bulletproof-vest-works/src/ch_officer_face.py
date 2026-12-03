"""
ch_officer_face.py — Rigify FACS Facial Expression Controller for `Target_Officer`
(`how-bulletproof-vest-works` V7.2):
  - Beat 1–2 (`shock`): True FACS AU1+2+4 terror brows (inner `.003`/`.002` pulled UP + INWARD,
    outer `.001` flat), wide panicked eyes, clenched jaw (`jaw_deg = 0.0`, `mouth_lock = 0.0`),
    and strongly downturned wide tense horizontal terror frown/grimace (ZERO center `"O"` hole!).
  - Beat 6B (`swallow`): Minimal lip parting (`jaw_deg <= 2.5°`) + gentle wide lip pull as flattened
    slug enters (`f=1384..1396`), closing to `0.0°` pressed-lip seal with sucked cheeks (`f=1398..1416`).
  - Beat 6C (`blast_wince`): Tight surprised squeeze-blink, shock-lifted brows, and puffed lips
    as comical smoke puffs out (`f=1434..1475`).
  - Beat 6D (`confused_smile`): Iconic bewildered asymmetrical brows (right raised & arched, left
    knitted down & furrowed), puzzled wide-vs-squint gaze, and awkward closed-mouth half-smile
    (`f=1490..1590`).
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
        "lip_t": "lip.T" if "lip.T" in pb else None,
        "lip_b": "lip.B" if "lip.B" in pb else None,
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
        "lid_t_r_side": [b for b in ("lid.T.R.001", "lid.T.R.003") if b in pb],
        "lid_b_r_mid": "lid.B.R.002" if "lid.B.R.002" in pb else None,
        "lid_b_r_side": [b for b in ("lid.B.R.001", "lid.B.R.003") if b in pb],
        "cheek_l": [b for b in ("cheek.T.L.001", "cheek.B.L.001") if b in pb],
        "cheek_r": [b for b in ("cheek.T.R.001", "cheek.B.R.001") if b in pb],
    }


def apply_officer_face_frame(
    arm: bpy.types.Object,
    basis: tuple[Vector, Vector, Vector],
    face_bones: dict[str, str | list[str] | None],
    *,
    jaw_deg: float,
    shock: float,
    smirk: float = 0.0,
    mouth_open_env: float = 0.0,
    swallow: float = 0.0,
    blast_wince: float = 0.0,
    confused_smile: float = 0.0,
    sarc_smile: float = 0.0,
    wink: float = 0.0,
    eye_df: float = 0.0,
    eye_dr: float = 0.0,
    eye_du: float = 0.0,
    frame: int = 1,
) -> None:
    """Keyframe all Rigify FACS facial controls cleanly for a single frame."""
    jaw_b = face_bones["jaw"]
    if isinstance(jaw_b, str) and jaw_b in arm.pose.bones:
        pb_j = arm.pose.bones[jaw_b]
        if "mouth_lock" in pb_j.keys():
            pb_j["mouth_lock"] = 0.0
        pb_j.rotation_mode = "XYZ"
        pb_j.rotation_euler = (math.radians(max(0.0, min(14.0, jaw_deg))), 0.0, 0.0)
        pb_j.keyframe_insert("rotation_euler", frame=frame)

    def _mv(bname: str | None, df: float = 0.0, dr: float = 0.0, du: float = 0.0) -> None:
        if isinstance(bname, str):
            _set_rig_bone_arm_loc(arm, bname, basis, df=df, dr=dr, du=du, frame=frame)

    _mv(face_bones["eyes"], df=eye_df, dr=eye_dr, du=eye_du)

    # Lip-press envelope activates only as jaw closes during Beat 6B swallow
    press = swallow * max(0.0, 1.0 - max(0.0, jaw_deg) / 6.0)

    # ── Eyebrows: AU1+2+4 terror brows on shock; shock lift on blast_wince; bewildered asymmetry on confused_smile ──
    for bb in face_bones["brow_l"] or []:
        if bb.endswith(".003"):
            du = 0.0052 * shock + 0.0038 * blast_wince - 0.0028 * confused_smile - 0.0008 * press - (0.0012 * sarc_smile + 0.0034 * wink) * 0.72
            dr = 0.0024 * shock + 0.0022 * confused_smile
        elif bb.endswith(".002"):
            du = 0.0040 * shock + 0.0038 * blast_wince - 0.0024 * confused_smile - (0.0012 * sarc_smile + 0.0034 * wink)
            dr = 0.0012 * shock + 0.0012 * confused_smile
        else:
            du = 0.0006 * shock + 0.0026 * blast_wince - 0.0012 * confused_smile - (0.0012 * sarc_smile + 0.0034 * wink) * 0.72
            dr = 0.0
        _mv(bb, dr=dr, du=du)

    for bb in face_bones["brow_r"] or []:
        if bb.endswith(".003"):
            du = 0.0052 * shock + 0.0038 * blast_wince + 0.0042 * confused_smile - 0.0008 * press + 0.0050 * sarc_smile * 0.68
            dr = -0.0024 * shock
        elif bb.endswith(".002"):
            du = 0.0040 * shock + 0.0038 * blast_wince + 0.0052 * confused_smile + 0.0050 * sarc_smile
            dr = -0.0012 * shock
        else:
            du = 0.0006 * shock + 0.0026 * blast_wince + 0.0034 * confused_smile + 0.0050 * sarc_smile * 0.68
            dr = 0.0
        _mv(bb, dr=dr, du=du)

    # ── Eyelids: wide panic on shock; squeeze-blink on blast_wince; puzzled asymmetry on confused_smile ──
    _mv(face_bones["lid_t_l_mid"], du=0.0028 * shock - 0.0055 * blast_wince - 0.0012 * confused_smile - 0.0010 * press - 0.0118 * wink)
    for lb in face_bones["lid_t_l_side"] or []:
        _mv(lb, du=0.0016 * shock - 0.0040 * blast_wince - 0.0007 * confused_smile - 0.0006 * press - 0.0080 * wink)

    _mv(face_bones["lid_b_l_mid"], du=0.0008 * shock + 0.0032 * blast_wince + 0.0012 * confused_smile + 0.0016 * sarc_smile + 0.0058 * wink)
    for lb in face_bones["lid_b_l_side"] or []:
        _mv(lb, du=0.0004 * shock + 0.0022 * blast_wince + 0.0007 * confused_smile + 0.0010 * sarc_smile + 0.0038 * wink)

    _mv(face_bones["lid_t_r_mid"], du=0.0028 * shock - 0.0055 * blast_wince + 0.0016 * confused_smile - 0.0010 * press + 0.0014 * sarc_smile)
    for lb in face_bones.get("lid_t_r_side") or []:
        _mv(lb, du=0.0016 * shock - 0.0040 * blast_wince + 0.0009 * confused_smile - 0.0006 * press + 0.0008 * sarc_smile)

    _mv(face_bones["lid_b_r_mid"], du=0.0008 * shock + 0.0032 * blast_wince + 0.0009 * sarc_smile)
    for lb in face_bones.get("lid_b_r_side") or []:
        _mv(lb, du=0.0004 * shock + 0.0022 * blast_wince + 0.0005 * sarc_smile)

    # ── Cheeks: subtle inward suction on swallow; puff on blast_wince; left lift on confused_smile ──
    for cb in face_bones["cheek_l"] or []:
        _mv(
            cb,
            df=-0.0012 * swallow + 0.0022 * blast_wince + 0.0012 * confused_smile + 0.0016 * sarc_smile,
            dr=0.0015 * swallow - 0.0018 * blast_wince - 0.0008 * confused_smile - 0.0010 * sarc_smile,
            du=0.0016 * blast_wince + 0.0034 * confused_smile + 0.0044 * sarc_smile + 0.0032 * wink,
        )
    for cb in face_bones.get("cheek_r") or []:
        _mv(
            cb,
            df=-0.0012 * swallow + 0.0022 * blast_wince,
            dr=-0.0015 * swallow + 0.0018 * blast_wince,
            du=0.0016 * blast_wince,
        )

    # ── Center lips: STRICTLY ZERO on shock (ZERO black center hole); press on swallow; puff forward on blast_wince ──
    _mv(face_bones.get("lip_t"), df=-0.0010 * press + 0.0035 * blast_wince, du=-0.0009 * press + 0.0006 * blast_wince)
    _mv(face_bones.get("lip_b"), df=-0.0010 * press + 0.0035 * blast_wince, du=0.0009 * press - 0.0006 * blast_wince)

    # ── Lateral & corner lips: clenched downturned terror frown -> clean wide swallow -> smoke puff -> awkward half-smile ──
    _mv(
        face_bones["lip_l"],
        df=-0.0040 * shock - 0.0010 * mouth_open_env - 0.0014 * press + 0.0026 * blast_wince - 0.0036 * confused_smile - 0.0022 * smirk - 0.0046 * sarc_smile,
        dr=-0.0085 * shock - 0.0055 * mouth_open_env + 0.0010 * press + 0.0022 * blast_wince - 0.0052 * confused_smile - 0.0025 * smirk - 0.0050 * sarc_smile,
        du=-0.0068 * shock + 0.0068 * confused_smile + 0.0042 * smirk + 0.0074 * sarc_smile + 0.0018 * wink,
    )
    _mv(
        face_bones["lip_t_l"],
        df=-0.0010 * shock - 0.0010 * press + 0.0032 * blast_wince - 0.0016 * confused_smile - 0.0022 * sarc_smile,
        dr=-0.0028 * shock - 0.0018 * mouth_open_env + 0.0008 * press + 0.0016 * blast_wince - 0.0024 * confused_smile - 0.0020 * sarc_smile,
        du=-0.0012 * shock - 0.0007 * press + 0.0026 * confused_smile + 0.0040 * sarc_smile + 0.0008 * wink,
    )
    _mv(
        face_bones["lip_b_l"],
        df=-0.0015 * shock - 0.0010 * press + 0.0032 * blast_wince - 0.0016 * confused_smile - 0.0022 * sarc_smile,
        dr=-0.0032 * shock - 0.0020 * mouth_open_env + 0.0008 * press + 0.0016 * blast_wince - 0.0024 * confused_smile - 0.0020 * sarc_smile,
        du=-0.0028 * shock - 0.0035 * mouth_open_env + 0.0007 * press + 0.0026 * confused_smile + 0.0040 * sarc_smile + 0.0008 * wink,
    )
    _mv(
        face_bones["lip_r"],
        df=-0.0040 * shock - 0.0010 * mouth_open_env - 0.0014 * press + 0.0026 * blast_wince - 0.0014 * confused_smile - 0.0010 * smirk + 0.0012 * sarc_smile,
        dr=0.0085 * shock + 0.0055 * mouth_open_env - 0.0010 * press - 0.0022 * blast_wince + 0.0032 * confused_smile + 0.0016 * smirk - 0.0026 * sarc_smile,
        du=-0.0068 * shock - 0.0014 * confused_smile + 0.0022 * smirk - 0.0040 * sarc_smile,
    )
    _mv(
        face_bones["lip_t_r"],
        df=-0.0010 * shock - 0.0010 * press + 0.0032 * blast_wince - 0.0006 * confused_smile + 0.0006 * sarc_smile,
        dr=0.0028 * shock + 0.0018 * mouth_open_env - 0.0008 * press - 0.0016 * blast_wince + 0.0014 * confused_smile - 0.0010 * sarc_smile,
        du=-0.0012 * shock - 0.0007 * press - 0.0006 * confused_smile - 0.0012 * sarc_smile,
    )
    _mv(
        face_bones["lip_b_r"],
        df=-0.0015 * shock - 0.0010 * press + 0.0032 * blast_wince - 0.0006 * confused_smile + 0.0006 * sarc_smile,
        dr=0.0032 * shock + 0.0020 * mouth_open_env - 0.0008 * press - 0.0016 * blast_wince + 0.0014 * confused_smile - 0.0010 * sarc_smile,
        du=-0.0028 * shock - 0.0035 * mouth_open_env + 0.0007 * press - 0.0006 * confused_smile - 0.0012 * sarc_smile,
    )


