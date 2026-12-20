"""
studio_animation.py — Pure-Python Motion Curves & Blender 5.3 Animation Primitives.

Importable without `bpy` (lazy `import bpy` / `mathutils` ONLY inside Blender helpers)
so contracts, framing verifiers, and audio scripts share deterministic motion math.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Sequence

Vec3 = tuple[float, float, float]


# ── Pure-Python Motion & Easing Primitives ──────────────────────────────────

def clamp(x: float, lo: float, hi: float) -> float:
    """Clamp scalar `x` into inclusive `[lo, hi]`."""
    return lo if x < lo else (hi if x > hi else x)


def lerp(a: float, b: float, t: float) -> float:
    """Linearly interpolate between scalars `a` and `b` at parameter `t`."""
    return float(a) + (float(b) - float(a)) * float(t)


def lerp3(a: Sequence[float], b: Sequence[float], t: float) -> Vec3:
    """Linearly interpolate between two 3D vectors `(x, y, z)` at parameter `t`."""
    tf = float(t)
    return (lerp(a[0], b[0], tf), lerp(a[1], b[1], tf), lerp(a[2], b[2], tf))


def smoothstep(e0: float, e1: float, x: float) -> float:
    """Hermite C1 smoothstep mapping `x` from `[e0, e1]` onto `[0, 1]`."""
    if abs(e1 - e0) < 1e-12:
        return 1.0 if x >= e1 else 0.0
    t = clamp((float(x) - float(e0)) / (float(e1) - float(e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smootherstep(e0: float, e1: float, x: float) -> float:
    """Ken Perlin C2 smootherstep mapping `x` from `[e0, e1]` onto `[0, 1]`."""
    if abs(e1 - e0) < 1e-12:
        return 1.0 if x >= e1 else 0.0
    t = clamp((float(x) - float(e0)) / (float(e1) - float(e0)), 0.0, 1.0)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def ease_anticipation_overshoot(u: float, anticipate: float = 0.08, overshoot: float = 0.10) -> float:
    """Disney anticipation + overshoot curve (`u in [0,1]`, exact `0->0`, `1->1`)."""
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    ant, ovr = max(0.0, float(anticipate)), max(0.0, float(overshoot))
    if ant == 0.0 and ovr == 0.0:
        return smootherstep(0.0, 1.0, u)
    u_a, u_o = (0.18 if ant > 0.0 else 0.0), (0.78 if ovr > 0.0 else 1.0)
    if u_a > 0.0 and u <= u_a:
        return lerp(0.0, -ant, smootherstep(0.0, u_a, u))
    if u <= u_o:
        return lerp(-ant, 1.0 + ovr, smootherstep(u_a, u_o, u))
    return lerp(1.0 + ovr, 1.0, smootherstep(u_o, 1.0, u))


def damped_spring_step(u: float, freq_hz: float = 2.6, decay: float = 4.5) -> float:
    """Underdamped physical spring step (`0 -> 1` with overshoot and exact settle)."""
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    uf, d = float(u), max(0.0, float(decay))
    w = max(1e-4, 2.0 * math.pi * float(freq_hz))
    err = math.exp(-d * uf) * (math.cos(w * uf) + (d / w) * math.sin(w * uf))
    return 1.0 - err * (1.0 - smootherstep(0.85, 1.0, uf))


def recoil_impulse(dt_frames: float, peak_frame: float = 6.0, settle_frames: float = 28.0, back_overshoot: float = 0.12) -> float:
    """Impulse envelope: `0` outside `(0, settle_frames)`, `1` at `peak_frame`, optional dip."""
    if settle_frames <= 0.0 or dt_frames <= 0.0 or dt_frames >= settle_frames:
        return 0.0
    pf = clamp(float(peak_frame), 1e-4, float(settle_frames) - 1e-4)
    if dt_frames <= pf:
        return math.sin(0.5 * math.pi * (float(dt_frames) / pf))
    u = (float(dt_frames) - pf) / (float(settle_frames) - pf)
    bo = max(0.0, float(back_overshoot))
    if bo == 0.0:
        return 1.0 - smootherstep(0.0, 1.0, u)
    if u <= 0.62:
        return lerp(1.0, -bo, smootherstep(0.0, 0.62, u))
    return lerp(-bo, 0.0, smootherstep(0.62, 1.0, u))


def kinetic_chain_phase(f: float, f0: float, lag_frames: float, dur_frames: float) -> float:
    """Normalized staggered joint phase in `[0, 1]` starting at `f0 + lag_frames`."""
    start = float(f0) + float(lag_frames)
    if dur_frames <= 0.0:
        return 1.0 if f >= start else 0.0
    return clamp((float(f) - start) / float(dur_frames), 0.0, 1.0)


def parabolic_arc_point(p0: Sequence[float], p1: Sequence[float], u: float, arc_height_m: float = 0.06) -> Vec3:
    """World-space parabolic handoff arc peaking `+arc_height_m` at `u = 0.5`."""
    t = clamp(float(u), 0.0, 1.0)
    x, y, z = lerp3(p0, p1, t)
    return (x, y, z + 4.0 * float(arc_height_m) * t * (1.0 - t))


def unwrap_angle(angle: float, ref: float) -> float:
    """Wrap radian `angle` into the nearest `2*pi` branch of `ref`."""
    return float(ref) + ((float(angle) - float(ref) + math.pi) % (2.0 * math.pi) - math.pi)


def unwrap_euler_xyz(euler: Sequence[float], prev_euler: Sequence[float] | None) -> Vec3:
    """Continuously unwrap `(rx, ry, rz)` Euler radians against `prev_euler`."""
    cur = (float(euler[0]), float(euler[1]), float(euler[2]))
    if prev_euler is None:
        return cur
    return (unwrap_angle(cur[0], prev_euler[0]), unwrap_angle(cur[1], prev_euler[1]), unwrap_angle(cur[2], prev_euler[2]))


def _unpack_shake_window(win: Sequence[Any]) -> tuple[float, float, float, float]:
    off = 1 if isinstance(win[0], str) else 0
    return (float(win[off]), float(win[off + 1]), float(win[off + 2]), float(win[off + 3]) if len(win) > off + 3 else 0.29)


def impact_shake_offset(
    f: float,
    windows: Sequence[Sequence[Any]],
    hard_cut_pre_frames: Iterable[int] = frozenset(),
    total_frames: int = 1800,
    max_amp_m: float = 0.0025,
    decay_k: float = 2.8,
) -> Vec3:
    """Decaying 3-axis micro-shake; strict `(0, 0, 0)` on `f<=1`, `f>=total`, and hard cuts."""
    fi = int(round(f))
    cuts = hard_cut_pre_frames if isinstance(hard_cut_pre_frames, (set, frozenset)) else set(hard_cut_pre_frames)
    if f <= 1.0 or f >= float(total_frames) or fi in cuts:
        return (0.0, 0.0, 0.0)
    sx = sy = sz = 0.0
    for win in windows:
        f0, dur, amp_m, freq_cpf = _unpack_shake_window(win)
        if dur > 0.0 and f0 <= f <= (f0 + dur):
            dt = float(f) - f0
            u = dt / dur
            env = math.exp(-float(decay_k) * u) * (1.0 - u)
            sx += amp_m * env * math.sin(2.0 * math.pi * freq_cpf * dt + 0.65)
            sz += amp_m * env * math.sin(2.0 * math.pi * (freq_cpf * 1.27) * dt + 1.57)
            sy += (0.30 * amp_m) * env * math.sin(2.0 * math.pi * (freq_cpf * 0.89) * dt + 2.45)
    lim = abs(float(max_amp_m))
    return (clamp(sx, -lim, lim), clamp(sy, -lim, lim), clamp(sz, -lim, lim))


def collect_adaptive_keyframes(
    total_frames: int,
    hard_cut_pre_frames: Iterable[int] = frozenset(),
    base_step: int = 4,
    dense_windows: Sequence[tuple[int, int]] = (),
) -> list[int]:
    """Sorted unique keyframes: `base_step` + `{fc-1, fc, fc+1}` cuts + `1f` dense windows."""
    tf, step = max(1, int(total_frames)), max(1, int(base_step))
    kfs: set[int] = set(range(1, tf + 1, step)) | {1, tf}
    for fc in hard_cut_pre_frames:
        kfs.update(c for c in (int(fc) - 1, int(fc), int(fc) + 1) if 1 <= c <= tf)
    for f0, f1 in dense_windows:
        kfs.update(range(max(1, int(f0)), min(tf, int(f1)) + 1))
    return sorted(kfs)


# ── Blender 5.3 Safe Animation Helpers ──────────────────────────────────────

def iter_action_fcurves(action: Any, slot: Any = None) -> list[Any]:
    """Return F-curves from a Blender 5.3 Slotted Action (slot-scoped when given; 4.x fallback)."""
    if action is None:
        return []
    if slot is not None:
        try:
            from bpy_extras.anim_utils import action_get_channelbag_for_slot  # type: ignore[import-not-found]
            bag = action_get_channelbag_for_slot(action, slot)
            if bag is not None:
                return list(getattr(bag, "fcurves", []) or [])
        except Exception:
            pass
    fcurves: list[Any] = []
    seen: set[int] = set()
    for layer in getattr(action, "layers", []) or []:
        for strip in getattr(layer, "strips", []) or []:
            for bag in getattr(strip, "channelbags", []) or []:
                if slot is not None and getattr(bag, "slot", None) not in (None, slot):
                    continue
                for fc in getattr(bag, "fcurves", []) or []:
                    if id(fc) not in seen:
                        seen.add(id(fc))
                        fcurves.append(fc)
    if not fcurves and hasattr(action, "fcurves"):
        for fc in action.fcurves:
            if id(fc) not in seen:
                seen.add(id(fc))
                fcurves.append(fc)
    return fcurves


def set_fcurve_interp(
    id_blocks: Any, interp: str = "CONSTANT", frames: Iterable[int] | None = None,
    handle_type: str | None = None, data_paths: Iterable[str] | None = None,
) -> int:
    """Set keyframe interpolation & optional handle type across Blender ID block(s)."""
    if id_blocks is None:
        return 0
    blocks = [id_blocks] if hasattr(id_blocks, "animation_data") else list(id_blocks)
    fset = {int(round(f)) for f in frames} if frames is not None else None
    pset = set(data_paths) if data_paths is not None else None
    updated = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        for fc in iter_action_fcurves(ad.action, getattr(ad, "action_slot", None)):
            if pset is not None and getattr(fc, "data_path", "") not in pset:
                continue
            for kp in fc.keyframe_points:
                if fset is None or int(round(kp.co.x)) in fset:
                    kp.interpolation = interp
                    if handle_type is not None:
                        kp.handle_left_type = kp.handle_right_type = handle_type
                    updated += 1
    return updated


def keyframe_visibility(obj: Any, windows: Sequence[tuple[int, int]], total_frames: int = 1800) -> None:
    """Key `hide_render` & `hide_viewport` with `CONSTANT` interpolation for `(f0, f1)` or `(f, bool)` toggles."""
    tf = max(1, int(total_frames))
    if windows and all(isinstance(b, bool) for _, b in windows):
        evs = sorted((max(1, min(tf, int(a))), bool(b)) for a, b in windows)
        norm: list[tuple[int, int]] = []
        vis_start: int | None = None
        for fi, v in evs:
            if v and vis_start is None:
                vis_start = fi
            elif (not v) and vis_start is not None:
                if fi - 1 >= vis_start:
                    norm.append((vis_start, fi - 1))
                vis_start = None
        if vis_start is not None:
            norm.append((vis_start, tf))
    else:
        norm = [(max(1, int(a)), min(tf, int(b))) for a, b in windows if int(a) <= int(b)]
    marks: set[int] = {1, tf}
    for a, b in norm:
        marks.update(x for x in (a - 1, a, b, b + 1) if 1 <= x <= tf)
    for f in sorted(marks):
        obj.hide_render = obj.hide_viewport = not any(a <= f <= b for a, b in norm)
        obj.keyframe_insert("hide_render", frame=f)
        obj.keyframe_insert("hide_viewport", frame=f)
    set_fcurve_interp(obj, interp="CONSTANT", data_paths=("hide_render", "hide_viewport"))


def orient_camera_look_at(
    cam_obj: Any, cam_pos: Sequence[float], target_pos: Sequence[float],
    roll_deg: float = 0.0, prev_euler: Sequence[float] | None = None,
) -> Vec3:
    """Orient `cam_obj` at `cam_pos` toward `target_pos` with Dutch roll & Euler unwrap."""
    from mathutils import Euler, Quaternion, Vector  # type: ignore[import-not-found]
    cam_vec = Vector((float(cam_pos[0]), float(cam_pos[1]), float(cam_pos[2])))
    direction = Vector((float(target_pos[0]), float(target_pos[1]), float(target_pos[2]))) - cam_vec
    if direction.length > 1e-6:
        q = direction.to_track_quat("-Z", "Y")
        if abs(roll_deg) > 1e-6:
            q = q @ Quaternion((0.0, 0.0, 1.0), math.radians(float(roll_deg)))
        raw = q.to_euler("XYZ")
        raw_xyz = (float(raw.x), float(raw.y), float(raw.z))
    else:
        raw_xyz = (math.pi * 0.5, 0.0, 0.0)
    unwrapped = unwrap_euler_xyz(raw_xyz, prev_euler)
    cam_obj.rotation_mode = "XYZ"
    cam_obj.location = cam_vec
    cam_obj.rotation_euler = Euler(unwrapped, "XYZ")
    return unwrapped


def bake_camera_track(
    cam_obj: Any, pose_fn: Callable[[float], Sequence[Any]], keyframes: Sequence[int],
    hard_cut_pre_frames: Iterable[int] = frozenset(), shake_fn: Callable[[float], Vec3] | None = None,
) -> Any:
    """Bake camera transform/lens/DOF, resetting Euler on cuts & applying `CONSTANT`."""
    cuts = {int(f) for f in hard_cut_pre_frames}
    cam_data = cam_obj.data
    cam_data.dof.use_dof = True
    prev_euler: Vec3 | None = None
    for f in keyframes:
        fi = int(f)
        if (fi - 1) in cuts:
            prev_euler = None
        pose = pose_fn(float(fi))
        cam_pos, look_tgt, lens_mm, fstop, focus_dist = pose[:5]
        roll_deg = float(pose[5]) if len(pose) > 5 else 0.0
        if shake_fn is not None:
            sx, sy, sz = shake_fn(float(fi))
            cam_pos = (float(cam_pos[0]) + sx, float(cam_pos[1]) + sy, float(cam_pos[2]) + sz)
        prev_euler = orient_camera_look_at(cam_obj, cam_pos, look_tgt, roll_deg, prev_euler)
        cam_data.lens, cam_data.dof.aperture_fstop, cam_data.dof.focus_distance = float(lens_mm), float(fstop), float(focus_dist)
        for owner, prop in ((cam_obj, "location"), (cam_obj, "rotation_euler"), (cam_data, "lens"),
                            (cam_data.dof, "aperture_fstop"), (cam_data.dof, "focus_distance")):
            owner.keyframe_insert(prop, frame=fi)
    if cuts:
        set_fcurve_interp((cam_obj, cam_data, getattr(cam_data, "dof", None)), interp="CONSTANT", frames=cuts)
    return cam_obj


def animate_world_handoff(
    obj: Any, traj_fn: Callable[[float], Any], frames: Sequence[int], interp: str = "LINEAR",
    vis_windows: Sequence[tuple[int, int]] | None = None, total_frames: int = 1800,
) -> Any:
    """Key world-space `location` (and optional `rotation_euler`) from `traj_fn(f)`."""
    from mathutils import Euler, Vector  # type: ignore[import-not-found]
    prev_rot: Vec3 | None = None
    for f in frames:
        fi = int(f)
        res = traj_fn(float(fi))
        loc, rot = (res[0], res[1]) if (len(res) == 2 and isinstance(res[0], (tuple, list))) else (res, None)
        obj.location = Vector((float(loc[0]), float(loc[1]), float(loc[2])))
        obj.keyframe_insert("location", frame=fi)
        if rot is not None:
            prev_rot = unwrap_euler_xyz(rot, prev_rot)
            obj.rotation_mode = "XYZ"
            obj.rotation_euler = Euler(prev_rot, "XYZ")
            obj.keyframe_insert("rotation_euler", frame=fi)
    set_fcurve_interp(obj, interp=interp, frames=frames, data_paths=("location", "rotation_euler"))
    if vis_windows is not None:
        keyframe_visibility(obj, vis_windows, total_frames=total_frames)
    return obj


def apply_quat_pose_continuous(pose_bone: Any, q_new: Any, prev_quat: Any | None = None, frame: int | None = None) -> Any:
    """Apply quaternion rotation with hemisphere continuity (`dot < 0` negate) + keyframe."""
    from mathutils import Quaternion  # type: ignore[import-not-found]
    q = q_new.copy() if isinstance(q_new, Quaternion) else Quaternion(q_new)
    q.normalize()
    if prev_quat is not None:
        pq = prev_quat if isinstance(prev_quat, Quaternion) else Quaternion(prev_quat)
        if pq.dot(q) < 0.0:
            q = -q
    pose_bone.rotation_mode = "QUATERNION"
    pose_bone.rotation_quaternion = q
    if frame is not None:
        pose_bone.keyframe_insert("rotation_quaternion", frame=int(frame))
    return q


def animate_highlight_pulse(
    value_node: Any, f_start: int, f_peak: int, f_end: int, peak_val: float = 1.5, base_val: float = 0.0
) -> None:
    """Key a diegetic mesh highlight pulse (`base -> peak -> base`) on a `ShaderNodeValue`."""
    sock = value_node.outputs[0]
    for frame, val in ((int(f_start), float(base_val)), (int(f_peak), float(peak_val)), (int(f_end), float(base_val))):
        sock.default_value = val
        sock.keyframe_insert("default_value", frame=frame)
