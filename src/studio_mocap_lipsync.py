"""studio_mocap_lipsync.py — Pure-Python CMU Mocap Catalog, Headless FBX Retargeter & Auto Lip-Sync.

Importable in pure Python without `bpy` (lazy `bpy` import only inside Blender functions).
Supports Blender 5.3 Slotted Actions (with 4.x fallback).
"""
from __future__ import annotations

import json, math, struct, wave
from pathlib import Path
from typing import Any, Sequence

# ── 1. Curated CMU Mocap Catalog & Search ───────────────────────────────────

CMU_MOCAP_CATALOG: dict[str, dict[str, Any]] = {
    "walk": {"clip_id": "07_01", "tags": ["locomotion", "walk", "cycle", "steady"], "description": "Natural steady forward walk cycle."},
    "brisk_walk": {"clip_id": "08_01", "tags": ["locomotion", "walk", "brisk", "stride"], "description": "Brisk purposeful stride with active arm swing."},
    "run": {"clip_id": "09_01", "tags": ["locomotion", "run", "jog", "chase"], "description": "Balanced athletic forward run cycle."},
    "sprint": {"clip_id": "09_06", "tags": ["locomotion", "sprint", "fast", "dash"], "description": "High-speed forward sprint with leaning torso."},
    "jump": {"clip_id": "16_01", "tags": ["action", "jump", "leap", "landing"], "description": "Athletic jump takeoff and cushioned landing."},
    "crouch_walk": {"clip_id": "16_15", "tags": ["stealth", "crouch", "tactical", "low"], "description": "Low-profile crouched walk for stealth or cover."},
    "climb": {"clip_id": "01_01", "tags": ["action", "climb", "ladder", "vertical"], "description": "Vertical climbing motion over ledges and rungs."},
    "push_pull": {"clip_id": "13_29", "tags": ["interaction", "push", "pull", "heavy"], "description": "Two-handed heavy push and pull body strain."},
    "grab_reach": {"clip_id": "13_11", "tags": ["interaction", "grab", "reach", "pickup"], "description": "Forward reach, grasp, and object manipulation."},
    "sit_stand": {"clip_id": "13_01", "tags": ["idle", "sit", "stand", "chair"], "description": "Seated posture transition to standing upright."},
    "turn_look": {"clip_id": "16_21", "tags": ["acting", "turn", "look", "alert"], "description": "Torso pivot and head turn scanning surroundings."},
    "stumble_recoil": {"clip_id": "16_08", "tags": ["impact", "stumble", "recoil", "shock"], "description": "Sudden off-balance stumble and shock recoil."},
    "fall_collapse": {"clip_id": "15_04", "tags": ["impact", "fall", "collapse", "down"], "description": "Loss of footing collapsing down to the floor."},
    "crawl": {"clip_id": "14_08", "tags": ["locomotion", "crawl", "low", "rescue"], "description": "Hands-and-knees low forward crawl."},
    "box_punch": {"clip_id": "13_17", "tags": ["combat", "punch", "box", "strike"], "description": "Boxing stance with quick jab and cross punches."},
}


def search_cmu_mocap(query: str = "", limit: int = 10) -> list[dict[str, Any]]:
    """Search curated CMU mocap catalog by action key, tags, description, or clip ID."""
    lim = max(1, int(limit))
    q = (query or "").strip().lower()
    if not q:
        return [{"action": k, **v} for k, v in list(CMU_MOCAP_CATALOG.items())[:lim]]
    tokens = [t for t in q.replace("_", " ").replace("-", " ").split() if t]
    scored: list[tuple[int, str, dict[str, Any]]] = []
    for action, meta in CMU_MOCAP_CATALOG.items():
        act_l, cid_l = action.lower(), str(meta["clip_id"]).lower()
        tags_l = [str(t).lower() for t in meta.get("tags", [])]
        desc_l = str(meta.get("description", "")).lower()
        score = 12 if q in (act_l, cid_l) else 0
        for tok in tokens:
            score += 6 if (tok == act_l or tok in act_l.split("_")) else (4 if tok in act_l else 0)
            score += 5 if tok in cid_l else 0
            score += 5 if any(tok == tg for tg in tags_l) else (3 if any(tok in tg for tg in tags_l) else 0)
            score += 2 if tok in desc_l else 0
        if score > 0:
            scored.append((score, action, meta))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [{"action": a, **m} for _, a, m in scored[:lim]]


# ── 2. Headless CMU FBX -> MPFB2 / Rigify Retargeter ────────────────────────

CMU_TO_MPFB2_BONES: dict[str, str] = {
    "Hips": "spine05", "Spine": "spine04", "Spine1": "spine02", "Spine2": "spine01",
    "Neck": "neck01", "Neck1": "neck02", "Head": "head",
    "LeftShoulder": "clavicle.L", "RightShoulder": "clavicle.R",
    "LeftArm": "upperarm01.L", "RightArm": "upperarm01.R",
    "LeftForeArm": "lowerarm01.L", "RightForeArm": "lowerarm01.R",
    "LeftHand": "wrist.L", "RightHand": "wrist.R",
    "LeftUpLeg": "upperleg01.L", "RightUpLeg": "upperleg01.R",
    "LeftLeg": "lowerleg01.L", "RightLeg": "lowerleg01.R",
    "LeftFoot": "foot.L", "RightFoot": "foot.R",
}

CMU_TO_RIGIFY_BONES: dict[str, str] = {
    "Hips": "torso", "Spine": "spine_fk", "Spine1": "spine_fk.001", "Spine2": "spine_fk.002",
    "Neck": "neck", "Head": "head",
    "LeftShoulder": "shoulder.L", "RightShoulder": "shoulder.R",
    "LeftArm": "upper_arm_fk.L", "RightArm": "upper_arm_fk.R",
    "LeftForeArm": "forearm_fk.L", "RightForeArm": "forearm_fk.R",
    "LeftHand": "hand_fk.L", "RightHand": "hand_fk.R",
    "LeftUpLeg": "thigh_fk.L", "RightUpLeg": "thigh_fk.R",
    "LeftLeg": "shin_fk.L", "RightLeg": "shin_fk.R",
    "LeftFoot": "foot_fk.L", "RightFoot": "foot_fk.R",
}


def _iter_action_fcurves(action: Any) -> list[Any]:
    """Blender 5.3 Slotted-Action-safe F-curve iterator with 4.x fallback."""
    if action is None:
        return []
    out, seen = [], set()
    for layer in getattr(action, "layers", []) or []:
        for strip in getattr(layer, "strips", []) or []:
            for bag in getattr(strip, "channelbags", []) or []:
                for fc in getattr(bag, "fcurves", []) or []:
                    if id(fc) not in seen:
                        seen.add(id(fc)); out.append(fc)
    if not out and hasattr(action, "fcurves"):
        for fc in action.fcurves:
            if id(fc) not in seen:
                seen.add(id(fc)); out.append(fc)
    return out


def _match_cmu_bone(bone_names: Sequence[str], canonical: str) -> str | None:
    """Case-insensitive CMU bone matcher handling `mixamorig:`, `Character1_`, etc."""
    cl = canonical.lower()
    for name in bone_names:
        tail = name.lower().split(":")[-1]
        if tail == cl or tail.endswith("_" + cl) or tail.endswith("." + cl):
            return name
    return None


def _set_action_bezier(action: Any, path_prefixes: Sequence[str] | None = None) -> None:
    """Set BEZIER + AUTO_CLAMPED handles safely across Blender 5.3 Slotted Actions."""
    for fc in _iter_action_fcurves(action):
        dp = getattr(fc, "data_path", "")
        if path_prefixes and not any(dp.startswith(p) for p in path_prefixes):
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def retarget_cmu_fbx_to_rig(
    fbx_path: str | Path, target_rig: Any, frame_start: int = 1, frame_end: int = 300,
    rig_type: str = "mpfb2", motion_scale: float = 1.0, root_motion: bool = True,
    push_to_nla: bool = True, strip_name: str = "CMU_Base",
) -> dict[str, Any]:
    """Import a CMU `.fbx` headlessly, retarget to MPFB2/Rigify, and push to NLA."""
    import bpy  # type: ignore[import-not-found]

    bone_map = CMU_TO_RIGIFY_BONES if rig_type.lower() == "rigify" else CMU_TO_MPFB2_BONES
    before_objs, before_arms, before_acts = set(bpy.data.objects), set(bpy.data.armatures), set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    src_rig = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if src_rig is None:
        for o in new_objs:
            bpy.data.objects.remove(o, do_unlink=True)
        raise RuntimeError(f"No Armature found in FBX: {fbx_path}")

    f0, f1 = int(frame_start), max(int(frame_start), int(frame_end))
    src_names = list(src_rig.pose.bones.keys())
    mapped = [
        (canon, s, d) for canon, d in bone_map.items()
        if d in target_rig.pose.bones and (s := _match_cmu_bone(src_names, canon))
    ]
    ad = target_rig.animation_data_create()
    act = bpy.data.actions.new(name=f"{target_rig.name}_{strip_name}")
    ad.action = act
    scene, r_src_obj = bpy.context.scene, src_rig.matrix_world.to_3x3().normalized()
    prev_q: dict[str, Any] = {}
    hip_ref, keys = None, 0

    try:
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            for canon, src_n, dst_n in mapped:
                sb, db = src_rig.pose.bones[src_n], target_rig.pose.bones[dst_n]
                db.rotation_mode = "QUATERNION"
                m_src_rest = r_src_obj @ src_rig.data.bones[src_n].matrix_local.to_3x3()
                r_src_world = m_src_rest @ sb.matrix_basis.to_3x3() @ m_src_rest.inverted()
                m_dst_rest = target_rig.data.bones[dst_n].matrix_local.to_3x3()
                q = (m_dst_rest.inverted() @ r_src_world @ m_dst_rest).to_quaternion().normalized()
                pq = prev_q.get(dst_n)
                if pq is not None and pq.dot(q) < 0.0:
                    q = -q
                prev_q[dst_n] = q.copy()
                db.rotation_quaternion = q
                db.keyframe_insert("rotation_quaternion", frame=f)
                keys += 1
                if root_motion and canon == "Hips":
                    wpos = src_rig.matrix_world @ sb.matrix.translation
                    hip_ref = wpos.copy() if hip_ref is None else hip_ref
                    db.location = m_dst_rest.inverted() @ ((wpos - hip_ref) * float(motion_scale))
                    db.keyframe_insert("location", frame=f)
                    keys += 1
        _set_action_bezier(act)
        if push_to_nla:
            trk = ad.nla_tracks.new()
            trk.name = strip_name
            trk.strips.new(strip_name, f0, act).blend_type = "REPLACE"
            ad.action = None
    finally:
        for o in new_objs:
            if o.name in bpy.data.objects: bpy.data.objects.remove(o, do_unlink=True)
        for arm in list(bpy.data.armatures):
            if arm not in before_arms and arm.users == 0: bpy.data.armatures.remove(arm)
        for a in list(bpy.data.actions):
            if a not in before_acts and a != act and a.users == 0: bpy.data.actions.remove(a)
    return {
        "fbx_path": str(fbx_path), "rig_type": rig_type, "mapped_bones": {s: d for _, s, d in mapped},
        "frames": f1 - f0 + 1, "keyframes": keys, "action_name": act.name, "nla_track": strip_name if push_to_nla else None,
    }


# ── 3. Pure-Python Voice-Driven Auto Lip-Sync Engine ────────────────────────

def _decode_pcm_mono(raw: bytes, sampwidth: int, nchannels: int) -> list[float]:
    """Decode 8/16/24/32-bit PCM WAV bytes into normalized mono floats in [-1.0, 1.0]."""
    ch = max(1, int(nchannels))
    if sampwidth in (2, 4):
        fmt, div = ("h", 32768.0) if sampwidth == 2 else ("i", 2147483648.0)
        vals = struct.unpack(f"<{len(raw) // sampwidth}{fmt}", raw)
        return [v / div for v in vals] if ch == 1 else [
            sum(vals[i : i + ch]) / (div * ch) for i in range(0, len(vals) - ch + 1, ch)
        ]
    if sampwidth == 3:
        out, step, inv = [], 3 * ch, 1.0 / (8388608.0 * ch)
        for i in range(0, len(raw) - step + 1, step):
            acc = 0
            for c in range(ch):
                o = i + c * 3
                v = raw[o] | (raw[o + 1] << 8) | (raw[o + 2] << 16)
                acc += v - 0x1000000 if (v & 0x800000) else v
            out.append(acc * inv)
        return out
    if sampwidth == 1:
        return [(sum(raw[i : i + ch]) / ch - 128.0) / 128.0 for i in range(0, len(raw) - ch + 1, ch)]
    raise ValueError(f"Unsupported WAV sample width: {sampwidth} bytes")


def _load_spoken_spans(manifest_path: str | Path | None) -> list[tuple[float, float]]:
    """Extract spoken (t0, t1) intervals from `voice_manifest.json` if provided."""
    if not manifest_path or not Path(manifest_path).is_file():
        return []
    data = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    spans: list[tuple[float, float]] = []
    for item in data.get("lines") or data.get("segments") or []:
        t0 = item.get("t0", item.get("start", item.get("start_s")))
        t1 = item.get("t1", item.get("end", item.get("end_s")))
        if t0 is not None and t1 is not None and float(t1) > float(t0):
            spans.append((float(t0) - 0.03, float(t1) + 0.03))
    return spans


def _moving_avg(vals: Sequence[float], radius: int) -> list[float]:
    r, n = max(0, int(radius)), len(vals)
    if r == 0 or n <= 1:
        return list(vals)
    return [sum(vals[max(0, i - r) : min(n, i + r + 1)]) / (min(n, i + r + 1) - max(0, i - r)) for i in range(n)]


def extract_lipsync_envelope(
    wav_path: str | Path, fps: int = 60, total_frames: int | None = None,
    max_jaw_deg: float = 9.2, noise_floor: float = 0.018, smooth_radius: int = 2,
    manifest_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Compute per-frame voice-driven lip-sync channels using stdlib `wave` + `struct` only."""
    with wave.open(str(wav_path), "rb") as wf:
        sr, sw, nch, raw = wf.getframerate(), wf.getsampwidth(), wf.getnchannels(), wf.readframes(wf.getnframes())
    mono = _decode_pcm_mono(raw, sw, nch)
    fps_i = max(1, int(fps))
    n_frames = max(1, int(total_frames)) if total_frames is not None else max(1, int(round((len(mono) / sr) * fps_i)))
    spf, spans = sr / float(fps_i), _load_spoken_spans(manifest_path)

    rms_raw, zcr_raw = [], []
    for i in range(n_frames):
        s0, s1 = int(i * spf), min(len(mono), max(int(i * spf) + 1, int((i + 1) * spf)))
        if s0 >= len(mono) or (spans and not any(a <= i / float(fps_i) <= b for a, b in spans)):
            rms_raw.append(0.0); zcr_raw.append(0.0); continue
        seg = mono[s0:s1]
        rms_raw.append(math.sqrt(sum(x * x for x in seg) / len(seg)))
        zcr_raw.append(sum(1 for a, b in zip(seg, seg[1:]) if (a >= 0.0) != (b >= 0.0)) / max(1, len(seg) - 1))

    s_rms = sorted(rms_raw)
    peak = s_rms[int(0.98 * (len(s_rms) - 1))] if s_rms else 0.0
    norm = [
        0.0 if (peak <= noise_floor or r <= noise_floor)
        else (min(1.0, (r - noise_floor) / max(1e-6, peak - noise_floor)) ** 0.78)
        for r in rms_raw
    ]
    sm_rms = _moving_avg(norm, smooth_radius)
    sm_zcr = _moving_avg(zcr_raw, max(1, smooth_radius))
    onsets = [max(0.0, sm_rms[i] - (sm_rms[i - 1] if i > 0 else 0.0)) for i in range(n_frames)]
    nod_env = _moving_avg([min(1.0, sm_rms[i] * 0.55 + onsets[i] * 2.4) for i in range(n_frames)], max(3, smooth_radius + 2))
    jaw_cap = max(0.0, min(float(max_jaw_deg), 9.5))

    envelope: list[dict[str, Any]] = []
    for i in range(n_frames):
        e = sm_rms[i]
        if e <= 1e-4:
            jaw, narrow, nod = 0.0, 0.0, 0.0
        else:
            jaw = min(jaw_cap, (e * 0.86 + min(1.0, onsets[i] * 2.5) * 0.20) * jaw_cap)
            vmod = 0.5 + 0.5 * math.sin((i / float(fps_i)) * 11.5 + sm_zcr[i] * 9.0)
            narrow = min(0.32, max(0.0, e * (0.14 + 0.18 * vmod)))
            nod = min(2.2, max(0.0, nod_env[i] * 2.2))
        envelope.append({
            "frame": i + 1, "jaw_deg": round(jaw, 4),
            "jaw_calm": round(max(0.35, 1.0 - jaw / 12.0), 4),
            "lip_narrow": round(narrow, 4), "head_nod_deg": round(nod, 4),
        })
    return envelope


def apply_lipsync_to_rig(
    rig: Any, envelope: Sequence[dict[str, Any]], start_frame: int = 1, rig_type: str = "mpfb2", step: int = 2,
) -> int:
    """Keyframe jaw opening and emphatic head micro-nod onto MPFB2 or Rigify rig."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Euler  # type: ignore[import-not-found]

    if not envelope:
        return 0
    jaw_bone = "jaw_master" if rig_type.lower() == "rigify" else "jaw"
    if jaw_bone not in rig.pose.bones:
        alt = "jaw" if jaw_bone == "jaw_master" else "jaw_master"
        jaw_bone = alt if alt in rig.pose.bones else jaw_bone
    idxs = list(range(0, len(envelope), max(1, int(step))))
    if idxs[-1] != len(envelope) - 1:
        idxs.append(len(envelope) - 1)
    rig.animation_data_create()
    prev_q: dict[str, Any] = {}
    keys = 0

    def _key_rx(bone_name: str, rx_deg: float, frame: int) -> None:
        nonlocal keys
        if bone_name not in rig.pose.bones:
            return
        pb = rig.pose.bones[bone_name]
        pb.rotation_mode = "QUATERNION"
        m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
        q = (m_rest.inverted() @ Euler((math.radians(rx_deg), 0.0, 0.0), "XYZ").to_matrix() @ m_rest).to_quaternion().normalized()
        pq = prev_q.get(bone_name)
        if pq is not None and pq.dot(q) < 0.0: q = -q
        prev_q[bone_name] = q.copy()
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        keys += 1

    for idx in idxs:
        entry = envelope[idx]
        f = int(start_frame) + int(entry["frame"]) - 1
        _key_rx(jaw_bone, min(9.5, max(0.0, float(entry["jaw_deg"]))), f)
        _key_rx("head", min(2.2, max(0.0, float(entry["head_nod_deg"]))), f)
    prefixes = [f'pose.bones["{b}"].' for b in (jaw_bone, "head") if b in rig.pose.bones]
    if rig.animation_data and rig.animation_data.action and prefixes:
        _set_action_bezier(rig.animation_data.action, prefixes)
    return keys
