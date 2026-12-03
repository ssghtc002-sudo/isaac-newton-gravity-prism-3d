# 01 — Blender 5.3 Motions, Movements & Character Acting Reference

Definitive, copy-pasteable animation reference for studio-grade, non-robotic `@zackdfilms` 9:16 60 fps Blender 5.3 Cycles shorts. Verified against `src/mpfb_characters.py`, `src/cc0_assets.py`, and production episodes (`bulletproof-jacket-v17`, `airplane-door`, `fighter-jet-ejection`, `falling-elevator`, `bulletproof-jacket-truth`, `how-bulletproof-jacket-works-explained`).

---

## 1. Disney 12 Principles in Python/Blender (`src/studio_animation.py`)

### Why Plain Linear & `smoothstep` Look Robotic
- **Linear (`lerp`)**: Infinite acceleration at start/end, zero mass, zero inertia — reads immediately as mechanical keyframes.
- **Plain `smoothstep` (`3t² − 2t³`)**: Symmetric ease-in/out with **zero anticipation**, **zero overshoot**, and **zero settle**. When every joint moves on the same `smoothstep(f0, f1, f)`, limbs start and stop in lockstep like an animatronic mannequin.
- **Fix**: Layer **Anticipation** (counter-move), **Asymmetric Impulse** (fast launch, long follow-through), **Overshoot + Damped Spring Settle**, **Hit-Stop / Speed Ramping**, and **Kinetic-Chain Stagger (`+2..6f` per joint)**.

### Core Curve Primitives (Drop-In for `src/studio_animation.py` or `*_contract.py`)
```python
from __future__ import annotations
import math

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)

def smootherstep(e0: float, e1: float, x: float) -> float:
    """Quintic C2 ease (6t^5 - 15t^4 + 10t^3): zero velocity AND zero acceleration at ends."""
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

def damped_spring_settle(
    t_s: float,
    omega: float = 16.0,
    zeta: float = 0.42,
) -> float:
    """
    Analytical 2nd-order unit step response (0 -> 1 with physical overshoot & settle):
      - zeta < 1.0 (underdamped): 0.35 -> ~31% overshoot, 0.55 -> ~12%, 0.68 -> ~5.4%
      - zeta == 1.0 (critically damped): fastest settle with zero overshoot
    Formula (0 < zeta < 1):
      y(t) = 1 - exp(-zeta*omega*t) * (cos(wd*t) + (zeta / sqrt(1 - zeta^2)) * sin(wd*t))
    """
    if t_s <= 0.0:
        return 0.0
    if zeta >= 0.999:
        return 1.0 - math.exp(-omega * t_s) * (1.0 + omega * t_s)
    wd = omega * math.sqrt(1.0 - zeta * zeta)
    decay = math.exp(-zeta * omega * t_s)
    return 1.0 - decay * (math.cos(wd * t_s) + (zeta / math.sqrt(1.0 - zeta * zeta)) * math.sin(wd * t_s))

def anticipation_overshoot(
    f: float,
    f_start: float,
    f_move: float,
    f_arrive: float,
    f_settle: float,
    antic_amt: float = 0.10,     # 6-15% counter-move over 4-8f before main move
    overshoot_amt: float = 0.08, # 5-12% overshoot past target before settling to 1.0
) -> float:
    """
    Full Disney action envelope (60 fps):
      [f_start..f_move]   4-8f anticipation dip (0 -> -antic_amt)
      [f_move..f_arrive]  Fast power stroke (-antic_amt -> 1.0 + overshoot_amt)
      [f_arrive..f_settle] Smooth damped settle (1.0 + overshoot_amt -> 1.0)
    """
    if f <= f_start:
        return 0.0
    if f < f_move:
        u = smootherstep(f_start, f_move, f)
        return -antic_amt * math.sin(u * math.pi * 0.5)
    if f < f_arrive:
        u = smootherstep(f_move, f_arrive, f)
        return -antic_amt + (1.0 + antic_amt + overshoot_amt) * u
    if f < f_settle:
        u = smootherstep(f_arrive, f_settle, f)
        return (1.0 + overshoot_amt) - overshoot_amt * u
    return 1.0

def hitstop_and_speed_ramp(
    f: float,
    f_hit: float,
    hitstop_frames: float = 2.5,  # 2-3f impact freeze sells massive kinetic weight
    slow_start: float = 12.0,     # frames after hitstop to enter bullet-time
    slow_end: float = 140.0,      # frames after hitstop to exit bullet-time
    slow_scale: float = 0.08,     # 1.0x -> 0.08x cinematic slow-mo
    fps: float = 60.0,
) -> float:
    """
    Continuous effective simulation time `sim_t` (seconds) integrating:
      1. 1.0x real-time up to `f_hit`
      2. 2-3f hard Hit-Stop freeze (`speed = 0.0` for impact shock)
      3. Smooth ramp `1.0x -> 0.08x -> 1.0x` with zero position discontinuity.
    """
    if f <= f_hit:
        return f / fps
    if f <= f_hit + hitstop_frames:
        return f_hit / fps
    # Integrate piecewise speed curve via 1-frame midpoint quadrature (deterministic & O(N))
    t_sim = f_hit / fps
    f0 = f_hit + hitstop_frames
    n_steps = max(1, int(math.ceil(f - f0)))
    df = (f - f0) / n_steps
    for i in range(n_steps):
        fm = f0 + (i + 0.5) * df - f0
        in_slow = smootherstep(0.0, slow_start, fm) * (1.0 - smootherstep(slow_end, slow_end + 18.0, fm))
        spd = 1.0 - (1.0 - slow_scale) * in_slow
        t_sim += (df / fps) * spd
    return t_sim

def chain_stagger_frame(f: float, joint_index: int, lag_frames: float = 3.0) -> float:
    """Overlapping action / kinetic-chain stagger: delay child joints by +2..6f per link."""
    return f - float(joint_index) * lag_frames
```

### Overlapping Action Stagger Schedule (60 fps)
| Joint Link | Lag (`Δf`) | Example Application |
|---|---|---|
| Root / Pelvis (`spine05`) | `+0f` | Impulse origin (impact recoil, jump push-off, pull) |
| Mid/Upper Spine (`spine03..01`) | `+2f` | Thoracic snap or lean wave |
| Clavicles & Shoulders | `+3f` | Reactive shrug, brace, or balance flare |
| Neck (`neck01/02`) | `+3–4f` | Inertial dip before snapping back |
| Head (`head`) | `+4–6f` | Whiplash follow-through (lags eyes by `4–6f` on turns!) |
| Forearm / Wrist / Fingers | `+4–8f` | Dragged wrist trail, flick release, finger uncurl |

### 3-Pass Studio Animation Workflow
1. **Pass 1 — Blocking (`CONSTANT` interpolation)**: Lock storytelling silhouettes, framing hits, hand contacts, and exact `EV` impact frames. Verify with `verify_framing.py` and `--qa-frames` that every beat reads on Mute.
2. **Pass 2 — Spline (`BEZIER` + `AUTO_CLAMPED`)**: Convert non-cut keys to `BEZIER`, add `4–8f` anticipation counter-moves, `5–12%` overshoot/settle, curved arcs (never straight-line hand drags), and `+2..6f` joint stagger.
3. **Pass 3 — Micro-Life Polish**: Layer continuous breathing (`0.25–0.5 Hz`), contrapposto weight drift, asymmetric blinks (`155 ms`, `15 ms` L/R lag), stepped eye saccades (`4–6f` ahead of head turns), and `1–2f` dense sampling around impact windows.

---

## 2. Blender 5.3 Slotted Actions & F-Curve Discipline

Blender 5.3 uses **Slotted Actions** (`action.layers -> strips -> channelbags -> fcurves`). Direct `action.fcurves` fails or returns empty on slotted actions — ALWAYS use `iter_action_fcurves(action)`!

### Exact `iter_action_fcurves` & Keyframe Interpolation Rules
```python
from typing import Any
import bpy
from mathutils import Euler, Quaternion

def iter_action_fcurves(action: Any) -> list[Any]:
    """Walk Blender 5.3 Slotted Actions cleanly, with automatic Blender 4.x fallback."""
    if action is None:
        return []
    out: list[Any] = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for bag in getattr(strip, "channelbags", []):
                    out.extend(list(getattr(bag, "fcurves", [])))
    if not out and hasattr(action, "fcurves"):
        try:
            out.extend(list(action.fcurves))
        except Exception:
            pass
    return out

def set_fcurve_constant(obj: Any, data_path: str) -> None:
    """Force CONSTANT on visibility/boolean switches (`hide_render`, `hide_viewport`)."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        if fc.data_path == data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"

def set_fcurve_constant_at_frames(obj: Any, cut_frames: set[int]) -> None:
    """Force CONSTANT at hard-cut pre-frames (`cut_frame - 1`) to kill cross-cut motion-blur smear."""
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    for fc in iter_action_fcurves(ad.action):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in cut_frames:
                kp.interpolation = "CONSTANT"

def polish_action_interpolation(
    obj: Any,
    cut_frames: set[int],
    dense_ranges: list[tuple[int, int]] | None = None,
) -> None:
    """
    F-Curve interpolation discipline:
      - `hide_render` / `hide_viewport` & `cut_frames`: CONSTANT
      - Dense 1-2f sampled windows (`dense_ranges`): LINEAR (zero Bezier ringing/spikes)
      - Organic pose keyframes (step >= 4f): BEZIER + AUTO_CLAMPED handles
    """
    ad = getattr(obj, "animation_data", None)
    if ad is None or ad.action is None:
        return
    dense_ranges = dense_ranges or []
    for fc in iter_action_fcurves(ad.action):
        if fc.data_path in ("hide_render", "hide_viewport"):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
            continue
        for kp in fc.keyframe_points:
            fi = int(round(kp.co.x))
            if fi in cut_frames:
                kp.interpolation = "CONSTANT"
            elif any(lo <= fi <= hi for lo, hi in dense_ranges):
                kp.interpolation = "LINEAR"
            else:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
```

### Quaternion Hemisphere Continuity (Kills 360° Flips)
`q` and `-q` represent the exact same 3D orientation, but Blender's F-curve evaluator interpolates `(w, x, y, z)` component-wise. A sign flip between consecutive keyframes spins a limb/head **360°** in 2 frames and explodes motion blur. Always enforce `prev.dot(q_new) >= 0`:

```python
def set_quat_continuous(
    pb: bpy.types.PoseBone,
    q_new: Quaternion,
    prev_quats: dict[str, Quaternion],
    frame: int | None = None,
) -> None:
    """Enforce quaternion hemisphere continuity before keyframing."""
    prev = prev_quats.get(pb.name)
    if prev is not None and prev.dot(q_new) < 0.0:
        q_new = -q_new
    prev_quats[pb.name] = q_new.copy()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = q_new
    if frame is not None:
        pb.keyframe_insert("rotation_quaternion", frame=frame)
```

### Pre-Matching Poses at `cut_frame - 1` (Hidden-Stage Re-Entry Rule)
When an actor is hidden during an intermediate stage (e.g., Stage 2 cutaway `f=301..2040`) and re-enters at `f=2041`, Cycles `use_motion_blur=True` samples `[2040.7, 2041.3]`. If `f=2040` still holds the Beat-1 pose, frame `2041` gets violently smeared. **Fix**: evaluate `f=2040` using `f=2041`'s exact pose AND mark `{300, 2040}` as `CONSTANT`:

```python
b1_end, b5_end, b6_start = 300, 2040, 2041
for f in frames:
    eff_f = float(b6_start) if f == b5_end else float(f)  # Pre-match re-entry pose at cut_frame - 1!
    pose_actor_at(root, rig, eff_f, keyframe=f)
set_fcurve_constant_at_frames(root, {b1_end, b5_end})
set_fcurve_constant_at_frames(rig, {b1_end, b5_end})
```

---

## 3. MPFB2 163-Bone & Rigify Canonical Rigs (`src/mpfb_characters.py` & V17 Rigify)

### Exact `-Y` Rest-Facing Coordinate Convention
Both MPFB2 and canonical Blender Rigify spawn facing **`-Y`**:
- **`yaw = 0°`** → faces **`-Y`** (directly toward a camera at `-Y` looking `+Y`)
- **`yaw = +90°`** → faces **`+X`** (Screen Right)
- **`yaw = -90°`** → faces **`-X`** (Screen Left)
- **`yaw = 180°`** → faces **`+Y`** (away from camera)
- **Character-local axes**: **`+X` = Character's Left** (Screen Right at `yaw=0°`), **`-Y` = Forward**, **`+Z` = Up**.
  - `+rz_deg` rotates face toward `+X` (Character's Left); `-rz_deg` turns toward `-X` (Character's Right).
  - For imported Blendkit Rigify assets whose rest axis may vary, inspect face/toe bones (`_detect_rest_forward_xy`) and compute world yaw via `atan2(tgt_y, tgt_x) - atan2(rest_y, rest_x)`.

### Canonical Bone Tables

#### A. MPFB2 163-Bone Default Rig (`src/mpfb_characters.py`)
| Region | Exact Bone Names | Notes |
|---|---|---|
| **Spine / Pelvis** | `pelvis`, `spine05` (lumbar) → `spine04` → `spine03` (thorax/breath) → `spine02` → `spine01` (upper chest) | `spine05` = bottom, `spine01` = top! Unlock `spine04..01` in `EDIT` mode for compression. |
| **Neck / Head** | `neck01`, `neck02`, `head` | Split head turns ~35% `neck01`, ~15% `neck02`, ~50% `head`. |
| **Arms** | `clavicle.L/R`, `upperarm01.L/R`, `upperarm02.L/R` (twist), `lowerarm01.L/R`, `lowerarm02.L/R` (twist), `wrist.L/R` | Zero `upperarm02`/`lowerarm02` during analytical IK. |
| **Hands (15 phalanges)** | `finger1-1..1-3.L/R` (**THUMB!**), `finger2-1..2-3` (index), `finger3-1..3-3` (middle), `finger4-1..4-3` (ring), `finger5-1..5-3` (pinky) | Note: `finger1` is **thumb** when `finger5-1` exists! (`thumb02/03` fallback on older rigs.) |
| **Legs** | `upperleg01.L/R`, `upperleg02.L/R` (twist), `lowerleg01.L/R`, `lowerleg02.L/R` (twist), `foot.L/R`, `toe1-1.L/R` | Zero-sum grounded crouch: `thigh_rx + shin_rx + foot_rx == 0`. |
| **Eyes & Lids** | `eye.L`, `eye.R`, `orbicularis03.L/R` (upper lid rot X), `orbicularis04.L/R` (lower lid loc Z) | Alert baseline `orbicularis03 = -5.0°`; blink `27.5–28.5°`; terror `-11.5°`. |
| **Brows** | `oculi01.L/R` (inner brow), `oculi02.L/R` (outer brow) | `loc` in meters (`±2..9 mm`); `-X` is inward toward glabella on `.L`. |
| **Mouth & Cheeks** | `jaw` (rot X `<= 14.0°`), `risorius03.L/R` (corners), `oris02` (upper lip), `oris06` (lower lip), `levator05.L/R` (Duchenne cheek lift) | Forward lip rounding = `-Y` in MPFB2! |

#### B. Rigify Canonical Control Rig (Blendkit / Blender Studio V17)
| Region | Exact Bone Names (with `DEF-` Fallbacks) | Notes |
|---|---|---|
| **Torso / Spine** | `torso`, `chest` (`spine_fk.003` / `DEF-spine.003`), `spine_fk.001` | Use `torso` for root hip pitch/drop, `chest` for breathing & upper recoil. |
| **Neck / Head** | `neck` (`DEF-spine.004`), `head` (`DEF-spine.006`) | Split yaw/pitch across `neck` (40%) and `head` (60%). |
| **Arms (FK)** | `shoulder.L/R`, `upper_arm_fk.L/R`, `forearm_fk.L/R`, `hand_fk.L/R` | Must run `_switch_rigify_arms_to_fk(arm)` in headless `--background`! |
| **Hands** | `thumb.01..03.L/R`, `f_index.01..03.L/R`, `f_middle.01..03.L/R`, `f_ring.01..03.L/R`, `f_pinky.01..03.L/R` | Local `+X` Euler curls fingers smoothly into grip/pinch. |
| **Face** | `jaw_master`, `eyes` (loc target), `lid.T.L/R.*`, `lid.B.L/R.*`, `brow.T.L/R.*`, `lip.L/R`, `lip.T`, `lip.B` | Translate `eyes` in `(df, dr, du)` armature basis; rotate `jaw_master` `<= 12–14°`. |

### Roll-Proof Character-Space Bone Math
Never assign raw local Euler angles to MPFB2 or Rigify bones — every bone has an arbitrary rest roll (`matrix_local`). Conjugate character-space rotations by `m_rest`:

```python
import math
from mathutils import Euler, Matrix, Quaternion, Vector

def set_bone_char_rot(rig, bone_name: str, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0, prev_quats=None, frame=None):
    """Roll-proof character-space rotation: q_local = (M_rest^-1 @ R_char @ M_rest).to_quaternion()."""
    if bone_name not in rig.pose.bones:
        return
    pb = rig.pose.bones[bone_name]
    m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    r_char = Euler((math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ").to_matrix()
    q_local = (m_rest.inverted() @ r_char @ m_rest).to_quaternion()
    if prev_quats is not None:
        set_quat_continuous(pb, q_local, prev_quats, frame=frame)
    else:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q_local
        if frame is not None:
            pb.keyframe_insert("rotation_quaternion", frame=frame)

def set_bone_char_loc(rig, bone_name: str, dx=0.0, dy=0.0, dz=0.0, frame=None):
    """Roll-proof character-space translation (meters): loc = M_rest^-1 @ delta_char."""
    if bone_name not in rig.pose.bones:
        return
    pb = rig.pose.bones[bone_name]
    m_rest = rig.data.bones[bone_name].matrix_local.to_3x3()
    pb.location = m_rest.inverted() @ Vector((dx, dy, dz))
    if frame is not None:
        pb.keyframe_insert("location", frame=frame)
```

For Rigify rigs whose armature rest basis may be rotated relative to world space, compute `(fwd, right, up)` from `arm.matrix_world` (`right = fwd.cross(up)`) and build `r_arm = (Quaternion(up, yaw) @ Quaternion(right, pitch) @ Quaternion(fwd, roll)).to_matrix()`, then apply `q_local = (m_rest.inverted() @ r_arm @ m_rest).to_quaternion()`.

### Zero A-Pose, Rigify Headless FK Fix & `UnderClothes_Shrink`

1. **MPFB2 Clavicle-Coupled Arms & Lowercase Hand Gestures (`src/mpfb_characters.py`)**:
```python
import mpfb_characters as mc

# Automatic 18-24% clavicle elevation (clamped <= 9.5 deg) + wrist counter-alignment:
mc.apply_arm_with_clavicle(rig, "L", ua_deg=(-14.0, -44.0, 8.0), la_deg=(-34.0, 0.0, 14.0), frame=f)
mc.apply_arm_with_clavicle(rig, "R", ua_deg=(-16.0, +44.0, -8.0), la_deg=(-36.0, 0.0, -14.0), frame=f)

# Always pass lowercase hand side & preset ("relaxed" | "present" | "point" | "shock"):
mc.apply_hand_gesture(rig, "l", "relaxed", frame=f)
mc.apply_hand_gesture(rig, "r", "point", frame=f)
```

2. **Rigify Headless `--background` FK Fix (`_switch_rigify_arms_to_fk`)**:
Rigify Python UI drivers often fail to evaluate in `--background` headless renders, leaving arms frozen in T-pose. Strip arm constraint drivers, mute `_ik`, and force `_fk = 1.0`:

```python
def _switch_rigify_arms_to_fk(arm: bpy.types.Object | None) -> bool:
    """Force Rigify arms to FK (`IK_FK=1.0`, strip drivers, mute `_ik`, force `_fk=1.0`) for headless Blender."""
    if arm is None or arm.pose is None:
        return False
    switched = False
    for pb in arm.pose.bones:
        low = pb.name.lower()
        if "IK_FK" in pb.keys() and ("arm" in low or "hand" in low):
            pb["IK_FK"] = 1.0
            switched = True
        if "FK_limb_follow" in pb.keys() and "arm" in low:
            pb["FK_limb_follow"] = 0.0
        if "IK_Stretch" in pb.keys() and "arm" in low:
            pb["IK_Stretch"] = 0.0

    # Strip Rigify constraint-influence drivers on arm bones so manual overrides stick!
    ad = getattr(arm, "animation_data", None)
    if ad is not None and getattr(ad, "drivers", None):
        for drv in list(ad.drivers):
            low_dp = getattr(drv, "data_path", "").lower()
            if "constraints[" in low_dp and any(t in low_dp for t in ("upper_arm", "forearm", "hand")):
                ad.drivers.remove(drv)

    for pb in arm.pose.bones:
        low = pb.name.lower()
        if not any(t in low for t in ("upper_arm", "forearm", "hand")):
            continue
        for con in pb.constraints:
            sub, cname = getattr(con, "subtarget", "").lower(), con.name.lower()
            if "_ik" in sub or "ik_" in sub or con.type == "IK" or ("ik" in cname and "fk" not in cname):
                con.influence, con.mute, switched = 0.0, True, True
            elif "_fk" in sub or "fk_" in sub or ("fk" in cname and "ik" not in cname):
                con.influence, con.mute, switched = 1.0, False, True
    return switched
```

3. **Bind-Space `UnderClothes_Shrink (-0.011)` BEFORE `ARMATURE` (`_apply_underclothes_shrink_v17`)**:
Prevents skin poking through shirts/vests/pants during extreme bends while preserving exposed wrists, hands, and neck:

```python
def _apply_underclothes_shrink_v17(body_obj: bpy.types.Object, strength: float = -0.011) -> None:
    """Displace skin inward BEFORE Armature on torso/legs/upperarm/lowerarm (stop before wrist/hand/neck)."""
    shrink_tokens = ("spine", "pelvis", "breast", "clavicle", "upperarm", "lowerarm",
                     "upperleg", "lowerleg", "thigh", "shin", "hip")
    exclude_tokens = ("wrist", "hand", "finger", "thumb", "neck", "head", "jaw", "eye", "foot", "toe")

    vg = body_obj.vertex_groups.get("UnderClothes_Shrink") or body_obj.vertex_groups.new(name="UnderClothes_Shrink")
    sel = {g.index for g in body_obj.vertex_groups
           if any(t in g.name.lower() for t in shrink_tokens)
           and not any(ex in g.name.lower() for ex in exclude_tokens)}
    if not sel:
        return
    for v in body_obj.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in sel)
        if w > 0.15:
            vg.add([v.index], min(1.0, w), "REPLACE")

    mod = body_obj.modifiers.new(name="UnderClothes_Shrink", type="DISPLACE")
    mod.vertex_group, mod.strength, mod.mid_level = vg.name, strength, 0.0
    arm_idx = next((i for i, m in enumerate(body_obj.modifiers) if m.type == "ARMATURE"), None)
    if arm_idx is not None:
        body_obj.modifiers.move(len(body_obj.modifiers) - 1, arm_idx)
```

### Spinal Compression, Analytical 2-Bone Arm/Leg IK & Grounded Hip Drop

1. **Spinal Compression (`EDIT` mode `use_connect = False`)**:
Connected bones ignore `.location`. Unlock `spine04..01` strictly via `edit_bones` in `EDIT` mode:
```python
def unlock_spine_for_compression(rig: bpy.types.Object, bones=("spine04", "spine03", "spine02", "spine01")) -> None:
    targets = [b for b in bones if b in rig.data.bones and rig.data.bones[b].use_connect]
    if not targets:
        return
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for bname in targets:
        eb = rig.data.edit_bones.get(bname)
        if eb is not None:
            eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
# Then distribute axial compression across unlocked vertebrae (e.g., -3.5 cm total -> -0.00875 m each):
# set_bone_char_loc(rig, bname, 0.0, 0.0, -comp_m / len(targets), frame=f)
```

2. **Analytical 2-Bone Arm IK (`< 1.2 mm` palm lock) & Leg IK (`knee splay >= 0.155 m`)**:
```python
def solve_2bone_law_of_cosines(
    S: Vector, tgt: Vector, pole_dir: Vector, L1: float, L2: float
) -> tuple[Vector, Vector, Vector]:
    """Return `(elbow_or_knee_E, end_W, hinge_x)` in rig space via exact law of cosines."""
    D = tgt - S
    d = min(max(D.length, abs(L1 - L2) + 0.008), L1 + L2 - 0.003)
    u_dir = D.normalized() if D.length > 1e-6 else Vector((0.0, -1.0, 0.0))
    p_perp = pole_dir - u_dir * pole_dir.dot(u_dir)
    p_perp.normalize()
    cos_a = max(-0.998, min(0.998, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    E = S + u_dir * (L1 * cos_a) + p_perp * (L1 * sin_a)
    W = S + u_dir * d
    hinge_x = u_dir.cross(p_perp).normalized()
    return E, W, hinge_x
```
- **Arm IK (`< 1.2 mm` palm wrap)**: Zero twist bones (`upperarm02`, `lowerarm02`), offset `wrist_tgt = grip_tgt - tgt_fwd * grip_dist - tgt_palm * palm_offset_m`, run **2 iterations** correcting `wrist_tgt += (grip_tgt - pb_knuckle.head) * 0.90` after `view_layer.update()` until `err.length < 0.0012`.
- **Seated/Crouched Leg IK (Knee Splay `>= 0.155 m`)**: Iterate outward pole weight `splay_w` from `0.24` (`+= 0.14`, max 6 steps) with `pole_r = Vector((side_sgn * splay_w, -0.90, 0.36)).normalized()` until `abs(E.x) >= 0.155` so thighs clear cockpit handles / harnesses cleanly.

3. **Exact Analytical Grounded Hip Drop (`drop_z`)**:
Prevents boots from floating or sinking through `FLOOR_Z` during squats, braces, or seated transitions:
```python
def apply_grounded_hip_drop(
    rig, base_z: float, l_thigh: float, l_shin: float,
    loc_x: float, loc_y: float,
    thigh_l_rx: float, shin_l_rx: float,
    thigh_r_rx: float, shin_r_rx: float,
    abduct_deg: float, prev_quats: dict, frame: int,
) -> float:
    """Exact 0.000mm floor grounding: drop_z = h0 - max(h_l, h_r), foot_rx = -(thigh_rx + shin_rx)."""
    h0 = l_thigh + l_shin
    cos_abd = math.cos(math.radians(abduct_deg))
    h_l = (l_thigh * math.cos(math.radians(thigh_l_rx))
           + l_shin * math.cos(math.radians(thigh_l_rx + shin_l_rx))) * cos_abd
    h_r = (l_thigh * math.cos(math.radians(thigh_r_rx))
           + l_shin * math.cos(math.radians(thigh_r_rx + shin_r_rx))) * cos_abd
    drop_z = max(0.0, h0 - max(h_l, h_r))

    rig.location = Vector((loc_x, loc_y, base_z - drop_z))
    rig.keyframe_insert("location", frame=frame)

    for side, sgn, t_rx, s_rx in (("L", 1.0, thigh_l_rx, shin_l_rx), ("R", -1.0, thigh_r_rx, shin_r_rx)):
        abd_ry = -sgn * abduct_deg
        set_bone_char_rot(rig, f"upperleg01.{side}", t_rx, abd_ry, sgn * 5.0, prev_quats, frame=frame)
        set_bone_char_rot(rig, f"lowerleg01.{side}", s_rx, 0.0, 0.0, prev_quats, frame=frame)
        set_bone_char_rot(rig, f"foot.{side}", -(t_rx + s_rx), -abd_ry, 0.0, prev_quats, frame=frame)
    return drop_z
```

---

## 4. Somatic Micro-Life, Facial Acting & Kinetic-Chain Recoil

### A. Continuous Thoracic Breathing & Contrapposto (`apply_natural_stance`)
- **Frequency**: `0.25–0.50 Hz` (`phase = t_s * 1.6..3.14 rad/s`; `2.2 rad/s` calm guard, `3.4 rad/s` high-adrenaline).
- **Ribcage wave**: `breath_rx = -math.sin(breath_phase) * 1.15°` on `spine03` + `breath_rx * 0.25` on `spine04`.
- **Contrapposto S-curve**: `weight_shift` (`-1..+1`) tilts `spine05` `(0, +2.4°*ws, -1.5°*ws)` and counter-balances `spine03` `(breath_rx, -1.8°*ws, +1.2°*ws)` so feet stay planted.

### B. Organic Asymmetric Blinks (`155 ms`, `15 ms` L/R Lag)
```python
def blink_envelope(t_s: float, period: float = 3.2, phase: float = 0.8) -> float:
    """Crisp 55ms sine lid close + smooth 100ms cos^1.35 reopen = 155ms total."""
    cyc = (t_s + phase) % max(0.5, period)
    if cyc < 0.055:
        return math.sin((cyc / 0.055) * math.pi * 0.5)
    if cyc < 0.155:
        u = (cyc - 0.055) / 0.100
        return math.cos(u * math.pi * 0.5) ** 1.35
    return 0.0

# Natural 0.015s L/R asymmetry; suppress auto-blinks during peak wide-eyed shock:
suppress = 1.0 - 0.90 * clamp((wide_amt - 0.55) / 0.45)
blink_l = max(blink_envelope(t_s, period=3.2, phase=phase) * suppress, forced_blink)
blink_r = max(blink_envelope(t_s - 0.015, period=3.2, phase=phase) * suppress, forced_blink * 0.96)
```
> **QA Frame Protection**: Choose `blink_phase` (or suppress via `manual_blinks`) so NO auto-blink lands within `±6f` of any hero close-up QA frame!

### C. Eye Saccades Leading Head Turns (`4–6f` Lead) & `0.7°` Convergence
- **Biological rule**: Eyes dart to a new target **`4–6 frames` (`67–100 ms`) BEFORE** the head rotates.
- **Stepped micro-saccades**: `~1.7 s` fixations with crisp `0.12 s` transitions (`±1.6°` yaw, `±0.85°` pitch) — never continuous sinusoidal wandering.
- **Hard clamps**: `|eye_yaw| <= 18.0°`, `|eye_pitch| <= 14.0°` (beyond this, rotate neck/head so sclera never over-rotates).
- **Inward convergence (`0.7°`)**: kills dead CG wall-eyed stare on close-ups:
  ```python
  eye_yaw_l = clamp(final_eye_yaw - 0.7, -18.0, 18.0)  # L turns slightly toward -X (inward)
  eye_yaw_r = clamp(final_eye_yaw + 0.7, -18.0, 18.0)  # R turns slightly toward +X (inward)
  set_bone_char_rot(rig, "eye.L", final_eye_pitch, 0.0, eye_yaw_l, prev_quats, frame=f)
  set_bone_char_rot(rig, "eye.R", final_eye_pitch, 0.0, eye_yaw_r, prev_quats, frame=f)
  ```

### D. Facial Limits, Smirk & Charismatic Wink
| Feature / Bone | Neutral / Alert | Active / Peak Range | Hard Limit / Rule |
|---|---|---|---|
| **Jaw (`jaw` / `jaw_master`)** | `0.8–2.0°` | Speech `8.5–9.5°`; Shock gasp `10.5–13.5°` | **`<= 14.0°`** always; widen corners (`risorius03`) instead of vertical lip stretch. |
| **Smile Attenuation** | `jaw_calm = 1.0` | `jaw_calm = max(0.35, 1.0 - jaw_deg / 12.0)` | Prevents Joker-stretched corners during open-mouth speech/gasps. |
| **Upper Lid (`orbicularis03.L/R`)** | **`-5.0°`** alert open | Closed blink **`27.5–28.5°`**; Terror wide **`-11.5°`** | Cap `<= 30.0°`; add gaze coupling `clamp(eye_pitch * 0.22, -3.0, 3.5)`. |
| **Lower Lid (`orbicularis04.L/R`)** | `0.0 mm` | Smile/squint `+0.5 mm`; Terror drop `-0.85 mm` | Never crowd iris or obscure wet catchlights. |
| **Terror Brow Pinch (`oculi01/02`)** | `0.0 mm` | `oculi01.L`: `dx = -2.2 mm, dz = +6.8..8.6 mm` | AU 1+2+4: inner brows rocket UP & pinch INWARD. |
| **Asymmetric Smirk** | `0.0` | Camera-side `oculi01.L +8.6 mm` vs `.R -2.4 mm`; `risorius03.L (+3.8, +3.2, +6.8) mm`, `levator05.L (+1.5, -1.6, +3.4) mm` | Keep `jaw <= 1.5°` for composed cocky confidence. |
| **Deliberate Wink (`44–54f` total)** | `-5.0°` | `8–10f` close → **`18f` hold** (`orbicularis03 = 27.5°` + cheek lift `levator05 +2.2 mm`) → `18–26f` reopen | Slightly widen non-winking eye (`-6.5°`) + `3–5°` head roll toward wink side! |

### E. Kinetic-Chain Recoil Timeline (`60 fps`, `dt = f - f_impact`)
```python
def evaluate_impact_recoil(dt: float) -> dict[str, float]:
    """
    Studio kinetic-chain chest/body recoil timeline (dt = f - f_impact at 60 fps):
      - dt=0..14f  : Chest/spine snaps backward (`u_chest` peaks dt=10..14f)
      - dt=+3f     : Shoulders/arms balance stagger lags +2.5..3f (`u_arm` peaks dt=14..18f)
      - dt=+2..6f  : Head inertia dips FORWARD (dt=0..6f), then whips BACK (dt=5..20f)
      - dt=1..7f   : Involuntary reflex blink (lid=28.0 deg)
      - dt=7..14f  : Eyes snap WIDE OPEN in disbelief (orbicularis03=-11.5 deg, jaw=11.5-13.5 deg)
    """
    u_chest = smootherstep(0.0, 12.0, dt) * (1.0 - 0.72 * smootherstep(18.0, 74.0, dt))
    u_arm = smootherstep(3.0, 15.0, dt) * (1.0 - 0.65 * smootherstep(22.0, 82.0, dt))
    u_head_dip = math.sin(math.pi * clamp(dt / 6.5)) if 0.0 <= dt <= 6.5 else 0.0
    u_head_snap = smootherstep(4.5, 18.0, dt) * (1.0 - smootherstep(24.0, 62.0, dt))
    u_reflex_blink = smootherstep(1.0, 3.0, dt) * (1.0 - smootherstep(4.5, 7.5, dt))
    u_disbelief = smootherstep(7.0, 14.0, dt) * (1.0 - smootherstep(34.0, 64.0, dt))
    return {
        "u_chest": u_chest,
        "u_arm": u_arm,
        "head_pitch_deg": +5.5 * u_head_dip - 16.5 * u_head_snap,
        "forced_blink": u_reflex_blink,
        "wide_amt": u_disbelief,
        "jaw_deg": clamp(1.0 + 11.8 * max(u_head_snap, u_disbelief * 0.85), 0.0, 13.5),
    }
```

---

## 5. CMU Mocap + Additive Procedural Layering (`cc0_assets.fetch_cmu_mocap_fbx`)

Use real human motion-capture from `gbionics/cmu-fbx` for base locomotion/gestures, then layer procedural breathing, look-at, recoil, and exact hand IK additively via Blender's NLA stack so contact points stay 100% locked to `*_contract.py`:

```python
import bpy
import cc0_assets as cc0

# Core CMU -> MPFB2 (or Rigify) bone map for base torso & limb retargeting
CMU_TO_MPFB_MAP = {
    "Hips": "pelvis", "LowerBack": "spine05", "Spine": "spine03", "Spine1": "spine01",
    "Neck": "neck01", "Head": "head",
    "LeftShoulder": "clavicle.L", "LeftArm": "upperarm01.L", "LeftForeArm": "lowerarm01.L",
    "RightShoulder": "clavicle.R", "RightArm": "upperarm01.R", "RightForeArm": "lowerarm01.R",
    "LeftUpLeg": "upperleg01.L", "LeftLeg": "lowerleg01.L", "LeftFoot": "foot.L",
    "RightUpLeg": "upperleg01.R", "RightLeg": "lowerleg01.R", "RightFoot": "foot.R",
}

def layer_cmu_mocap_with_additive_nla(
    target_rig: bpy.types.Object,
    clip_id: str = "01_01",
    frame_start: int = 1,
    frame_end: int = 180,
    procedural_additive_action: bpy.types.Action | None = None,
) -> bpy.types.Object:
    """
    1. Fetch cached CMU `.fbx` via `cc0.fetch_cmu_mocap_fbx(clip_id)` (`/mnt/studio_cache/cc0/cmu_mocap/`).
    2. Import source FBX armature, constrain mapped target bones (`COPY_ROTATION`, WORLD->WORLD),
       and bake to a clean `Base_Mocap` Action on `target_rig` (then remove temporary constraints/FBX).
    3. Push `Base_Mocap` to NLA Track 1 (`blend_type='REPLACE'`), then stack `procedural_additive_action`
       (breathing, eye saccades, recoil, hand IK polish) on NLA Track 2 (`blend_type='COMBINE'`, `influence=1.0`).
    """
    fbx_path = cc0.fetch_cmu_mocap_fbx(clip_id)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path), automatic_bone_orientation=True)
    imported = [o for o in bpy.data.objects if o not in before]
    src_arm = next(o for o in imported if o.type == "ARMATURE")

    # 1. Constrain core bones & bake base mocap action cleanly
    added_cons = []
    for src_b, dst_b in CMU_TO_MPFB_MAP.items():
        if src_b in src_arm.pose.bones and dst_b in target_rig.pose.bones:
            pb = target_rig.pose.bones[dst_b]
            con = pb.constraints.new("COPY_ROTATION")
            con.target, con.subtarget = src_arm, src_b
            con.target_space, con.owner_space = "WORLD", "WORLD"
            added_cons.append((pb, con))

    bpy.context.view_layer.objects.active = target_rig
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.nla.bake(
        frame_start=frame_start, frame_end=frame_end, step=2,
        only_selected=True, visual_keying=True, clear_constraints=False,
        bake_types={"POSE"},
    )
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb, con in added_cons:
        pb.constraints.remove(con)
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)

    # 2. Build NLA stack: Base Mocap (REPLACE) + Procedural Polish (COMBINE / ADD)
    ad = target_rig.animation_data_create()
    base_action = ad.action
    base_action.name = f"{target_rig.name}_CMU_{clip_id}"
    ad.action = None

    t_base = ad.nla_tracks.new()
    t_base.name = "01_Base_CMU_Mocap"
    s_base = t_base.strips.new(base_action.name, frame_start, base_action)
    s_base.blend_type = "REPLACE"

    if procedural_additive_action is not None:
        t_add = ad.nla_tracks.new()
        t_add.name = "02_Additive_Acting_Polish"
        s_add = t_add.strips.new(procedural_additive_action.name, frame_start, procedural_additive_action)
        s_add.blend_type = "COMBINE"  # Proper quaternion composition for pose bones!
        s_add.influence = 1.0
    return target_rig
```
> **Note**: Use `blend_type = "COMBINE"` (not `"ADD"`) for quaternion bone strips so rotations compose multiplicatively without denormalizing `(w, x, y, z)`.

---

## 6. Quick Pre-Render Motion Checklist

- [ ] **No Robotic Ease**: Every major beat has `4–8f` anticipation, `5–12%` overshoot/spring settle, and `+2..6f` kinetic-chain joint stagger (zero simultaneous lockstep `smoothstep`).
- [ ] **Blender 5.3 Slotted Actions**: All F-curve loops use `iter_action_fcurves(action)`; `hide_render`/`hide_viewport` and hard-cut pre-frames (`cut_frame - 1`) are `CONSTANT`; dense `1–2f` impact windows are `LINEAR`; organic curves are `BEZIER` + `AUTO_CLAMPED`.
- [ ] **Zero 360° Flips & Smears**: Quaternion hemisphere continuity (`prev.dot(q_new) < 0 -> -q_new`) applied to every posed bone; re-entering actors pre-matched at `cut_frame - 1`.
- [ ] **Facing & Zero A-Pose / T-Pose**: MPFB2 `-Y` rest-facing verified against camera/targets; Rigify arms switched to FK via `_switch_rigify_arms_to_fk(arm)` (drivers stripped, `_ik` muted, `_fk = 1.0`); `apply_arm_with_clavicle` + lowercase `apply_hand_gesture(..., hand.lower())` applied.
- [ ] **Zero Cloth Clipping & Grounded Feet**: `UnderClothes_Shrink (-0.011)` placed strictly **BEFORE** `ARMATURE` (stopping before wrist/hand/neck); `drop_z = h0 - max(h_l, h_r)` keeps soles flat on `FLOOR_Z`; seated leg IK enforces knee splay `>= 0.155 m`; spinal compression unlocks `spine04..01` in `EDIT` mode.
- [ ] **Photoreal Living Face**: Breathing (`spine03` `-1.15°`), asymmetric `155 ms` blinks (`15 ms` L/R lag, **no blink on QA frames!**), eye saccades leading head turns by `4–6f`, `0.7°` inward convergence, `|yaw| <= 18°`, `|pitch| <= 14°`, `jaw <= 14.0°` with `jaw_calm`, alert `orbicularis03 = -5.0°` (terror `-11.5°`, blink `27.5–28.5°`), `visible_shadow = False` on eyes/lashes.
- [ ] **Loop & Impact Sync**: Impact recoil/hit-stop (`2–3f`) locked `±1f` to `EV` audio events; `f = TOTAL_FRAMES` matches `f = 1` cleanly when looping.
