"""
cinema_camera.py — V3 Hollywood Dynamic 9:16 Portrait Camera Choreography
Episode: `how-bulletproof-vest-works` V3 Director's Cut (36.0s, 2160 frames @ 60fps)

Pure-Python at import time (lazy `import bpy` inside `build_cinema_camera`) so
`verify_framing.py` can run full mathematical projection & ray-clearance checks in <0.1s!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

import vest_contract as C  # noqa: E402

CAMERA_NAME = "Vest_CinemaCam"
SENSOR_FIT = "VERTICAL"
SENSOR_WIDTH_MM = 36.0
SENSOR_HEIGHT_MM = 36.0
CLIP_START_M = 0.015
CLIP_END_M = 200.0
STAGE1_BULLET_LEN_M = 0.0156 * 2.85  # 2.85x heroic Stage 1 9mm FMJ length (~0.0445 m)

# Hard-cut boundary pre-frames (set CONSTANT interpolation so Cycles motion blur never smears cuts!).
# Smooth continuous transitions (1B->2A bullet-tail chase @ 115/168, 3A->3B @ 510, 4A->4B @ 885,
# 5A->5B @ 1320, 6A->6B->6C @ 1640/1765/1905) are omitted so motion remains silky smooth with zero stutter.
HARD_CUT_PRE_FRAMES: tuple[int, ...] = (66, 282, 348, 660, 1005, 1140, 1500)


def _v_sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_len(v: tuple[float, float, float]) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def _camera_shake_at(f: float) -> tuple[float, float, float]:
    """Crisp realistic recoil/impact shake on gunshot (f=41..55), vest hit (f=305..319), and chest punch (f=1515..1533)."""
    dx = dy = dz = 0.0
    for f0, dur, amp, freq in (
        (C.EV["gunshot"], 14, 0.0034, 0.31),
        (C.EV["vest_chest_hit"], 14, 0.0038, 0.29),
        (C.EV["defender_punch"], 18, 0.0046, 0.26),
    ):
        dt = f - f0
        if 0.0 <= dt <= dur:
            env = math.exp(-3.2 * dt / dur)
            dx += amp * env * math.sin(2.0 * math.pi * freq * dt)
            dz += amp * env * math.cos(2.0 * math.pi * (freq * 1.17) * dt)
    return (dx, dy, dz)


def _bullet_tail_chase_core(
    f: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float], float, float, float]:
    """
    Core Hollywood Bullet-Tail Chase Camera (`f=115..282`, also evaluated for C1-smooth join at `f<115`):
    Swoops dynamically behind & slightly left-below the spinning copper 9mm bullet with subtle lateral
    parallax weave and rising acceleration arc so BOTH the foreground bullet AND the AAA 4K Officer's
    cap, shocked eyes, and black POLICE vest remain simultaneously razor-sharp and cleanly framed!
    """
    bx, by, bz, _ = C.stage1_bullet_world_at(f)
    u_chase = C.smoothstep(115.0, 282.0, f)
    swoop_arc = math.sin(math.pi * u_chase)

    # Trailing behind (-X) and left-below (-Y puts bullet screen-left & Officer screen-right;
    # subtle lateral/vertical swoop arc sells 800-mph velocity surge!).
    pos = (
        bx - C.lerp(0.176, 0.256, u_chase),
        by - C.lerp(0.084, 0.166, u_chase) - 0.014 * swoop_arc,
        bz - C.lerp(0.044, 0.040, u_chase) + 0.008 * swoop_arc,
    )
    tgt = (
        C.lerp(0.40, 0.42, u_chase),
        C.lerp(-0.008, -0.056, u_chase),
        C.lerp(1.410, 1.430, u_chase),
    )
    lens = C.lerp(29.4, 26.8, u_chase)
    fstop = 6.3

    # Exact optical diopter midpoint (harmonic mean) between foreground spinning bullet & Officer eyes ->
    # equal, tiny Circle of Confusion so BOTH bullet rifling and Officer face/POLICE vest read razor-crisp!
    bullet_mid = (bx - 0.5 * STAGE1_BULLET_LEN_M, by, bz)
    d_bullet = _v_len(_v_sub(bullet_mid, pos))
    d_eyes = _v_len(_v_sub(C.TARGET_EYES_REST, pos))
    focus_dist = (2.0 * d_bullet * d_eyes) / max(1e-4, d_bullet + d_eyes)
    return (pos, tgt, lens, fstop, focus_dist)


def camera_pose_at(f: float) -> dict[str, Any]:
    """
    Deterministic V3 Hollywood camera pose `(pos, target, lens_mm, fstop, focus_dist, shot_name)`
    across all beats for any frame `f in [1..2160]`.
    """
    sh = _camera_shake_at(f)

    # ── 1A (f=1..66, Q1=24, Q2=44): Curved Low-Angle Hero Push-In + 3/4 Orbit onto Tactical P320 & Gunfire ──
    if f <= 66.0:
        u = C.smoothstep(1.0, 66.0, f)
        arc = math.sin(math.pi * u)
        pos = (
            C.lerp(-0.52, -0.35, u) + sh[0],
            C.lerp(-0.88, -0.74, u) - 0.025 * arc + sh[1],
            C.lerp(1.22, 1.32, u) + sh[2],
        )
        tgt = (
            C.lerp(-0.41, -0.34, u),
            -0.14,
            C.lerp(1.29, 1.31, u),
        )
        lens = C.lerp(46.0, 53.0, u)
        fstop = 4.5
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "1A_gun_aim_fire"

    # ── 1B + 2A (f=67..282, Q3=155, Q4=245): CONTINUOUS HOLLYWOOD BULLET-TAIL CHASE CAM! ──
    elif f <= 282.0:
        p_chase, t_chase, l_chase, fs_chase, fd_chase = _bullet_tail_chase_core(f)
        if f < 115.0:
            # Kinetic banking whip-swoop diving beneath & swinging cleanly around the smoking muzzle
            # into C1-continuous lock right behind the spinning copper bullet's tail!
            u_sw = C.smoothstep(67.0, 115.0, f)
            p0 = (-0.34, -0.58, 1.295)
            t0 = (-0.18, -0.14, 1.32)
            arc_y = -0.072 * math.sin(math.pi * u_sw)
            arc_z = -0.022 * math.sin(math.pi * u_sw)
            pos = (
                C.lerp(p0[0], p_chase[0], u_sw),
                C.lerp(p0[1], p_chase[1], u_sw) + arc_y,
                C.lerp(p0[2], p_chase[2], u_sw) + arc_z,
            )
            tgt = C.lerp3(t0, t_chase, u_sw)
            lens = C.lerp(36.0, l_chase, u_sw)
            fstop = C.lerp(5.0, fs_chase, u_sw)
            focus_dist = C.lerp(_v_len(_v_sub(t0, p0)), fd_chase, u_sw)
            shot = "1B_whip_to_chase"
        else:
            pos, tgt, lens, fstop, focus_dist = p_chase, t_chase, l_chase, fs_chase, fd_chase
            shot = "1B_bullet_chase" if f <= 168.0 else "2A_bullet_chase_close"

    # ── 2B (f=283..348, Q5=308): Aggressive Low-Angle Crash Push-In on Direct POLICE Vest Impact (f=305) ──
    elif f <= 348.0:
        u = C.smoothstep(283.0, 348.0, f)
        arc = math.sin(math.pi * u)
        pos = (
            C.lerp(-0.04, 0.13, u) + sh[0],
            C.lerp(-0.82, -0.60, u) - 0.022 * arc + sh[1],
            C.lerp(1.20, 1.29, u) + sh[2],
        )
        tgt = (0.36, -0.13, C.lerp(1.315, 1.33, u))
        lens = C.lerp(52.0, 62.0, u)
        fstop = 4.0
        focus_dist = _v_len(_v_sub(C.TARGET_CHEST_HIT, pos))
        shot = "2B_vest_impact"

    # ── 3A (f=349..510) & 3B (f=511..660, Q6=520): Rich 25->8 deg 3/4 Parallax Orbit + Crane Climb Around 6 Vest Layers + 4 Alternating 2x2 Labels ──
    elif f <= 660.0:
        ox, oy, oz = C.STAGE2_ORIGIN
        u = C.smoothstep(349.0, 660.0, f)
        # Rich 17-degree 3/4 parallax sweep + rising crane climb showcasing upgraded MOLLE vest carrier L1,
        # quilted golden Kevlar, braided catch net, embossed trauma foam, poised bullet (dx=-0.153),
        # and all 4 BIG alternating 2x2 labels (half_w=0.0725m) comfortably inside |nx|<=0.89 across ALL frames!
        ang = math.radians(C.lerp(25.0, 8.0, u))
        orbit_r = C.lerp(0.935, 0.975, u)
        tgt_dx = C.lerp(-0.017, -0.005, u)
        tgt = (ox + tgt_dx, oy, oz + C.lerp(0.036, 0.042, u))
        pos = (
            tgt[0] - orbit_r * math.sin(ang),
            oy - orbit_r * math.cos(ang),
            oz + C.lerp(0.062, 0.132, u),
        )
        lens = C.lerp(40.0, 40.4, u)
        fstop = 6.3
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "3A_layers_open" if f <= 510.0 else "3B_layers_labels"

    # ── 4A (f=661..885, Q7=760) & 4B (f=886..1005, Q8=935): Dynamic Undulating Macro Tracking Glide Along Tearing Layers ──
    elif f <= 1005.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        # f<=715: crisp front-3/4 as bullet strikes L1 (frontmost panel, 100% clear).
        # f=715..748: smooth sweep around L1's curved rim into the 100% ray-clear corridor (+50mm X),
        # then dynamic undulating push-in glide + vertical wave across L2->L3 tear (Q7=760 & Q8=935)!
        t_gap = C.smoothstep(715.0, 748.0, f)
        u_tear = C.smoothstep(748.0, 1005.0, f)
        pos = (
            bx + C.lerp(-0.062, 0.050, t_gap),
            by - C.lerp(0.328, 0.288, u_tear) - 0.014 * math.sin(math.pi * u_tear),
            bz + C.lerp(0.036, 0.012, t_gap) + 0.018 * math.sin(math.pi * u_tear),
        )
        tgt = (bx + C.lerp(0.003, -0.005, t_gap), by, bz)
        lens = C.lerp(58.0, 66.0, C.smoothstep(661.0, 1005.0, f))
        fstop = 4.2
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4A_tear_l1_l2" if f <= 885.0 else "4B_tear_l3"

    # ── 4C (f=1006..1140, Q9=1075): Dramatic 27.5-deg Slow-Mo Orbital Push-In Onto Copper Mushroom Flower (L1..L3 Hidden!) ──
    elif f <= 1140.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(1006.0, 1140.0, f)
        ang = C.lerp(1.04, 0.56, u)
        rad = C.lerp(0.178, 0.132, u)
        pos = (
            bx - rad * math.cos(ang),
            by - rad * math.sin(ang),
            bz + C.lerp(0.052, 0.016, u),
        )
        tgt = (bx - 0.008, by, bz)
        lens = C.lerp(68.0, 80.0, u)
        fstop = 3.8
        focus_dist = _v_len(_v_sub(tgt, pos))
        shot = "4C_mushroom_cu"

    # ── 5A (f=1141..1320) & 5B (f=1321..1500, Q10=1335): Sweeping Front-3/4 Macro Glide Into L5 Net Cone + L6 Foam ──
    elif f <= 1500.0:
        st = C.stage2_bullet_state_at(f)
        bx, by, bz = st["x"], st["y"], st["z"]
        u = C.smoothstep(1141.0, 1500.0, f)
        # With L1..L4 hidden during f=1141..1500, glide dramatically from elevated tight 3/4 down & wide
        # in front (-X) of L5's stretched Kevlar cone shoulder, preserving 100% front-cone ray clearance!
        pos = (
            bx - C.lerp(0.158, 0.110, u),
            by - C.lerp(0.254, 0.334, u) - 0.012 * math.sin(math.pi * u),
            bz + C.lerp(0.058, 0.018, u),
        )
        tgt = (bx + C.lerp(0.006, 0.015, u), by, bz)
        lens = C.lerp(54.0, 62.0, u)
        fstop = 4.5
        focus_dist = _v_len(_v_sub((bx - 0.004, by, bz), pos))
        shot = "5A_net_stretch" if f <= 1320.0 else "5B_foam_dead_stop"

    # ── 6A (1501..1640), 6B (1641..1850, Q11=1735) & 6C (1851..2160, Q12=1895, END=2120): Punch -> Grab -> Flick -> Hero Push-In! ──
    else:
        if f <= 1640.0:
            # 6A: Dynamic chest-punch jolt + reactive low-to-eye tighten as Officer steadies
            u = C.smoothstep(1501.0, 1640.0, f)
            pos = (
                C.lerp(0.09, 0.02, u) + sh[0],
                C.lerp(-1.62, -1.44, u) + sh[1],
                C.lerp(1.38, 1.43, u) + sh[2],
            )
            tgt = (C.lerp(0.34, 0.36, u), C.lerp(-0.08, -0.10, u), C.lerp(1.40, 1.42, u))
            lens = C.lerp(41.0, 46.0, u)
            fstop = 3.8
        elif f <= 1765.0:
            # 6B: Tight hero close-medium push-in right onto the exact 0.000mm chest grab (Q11=1735)!
            u = C.smoothstep(1640.0, 1765.0, f)
            pos = (
                C.lerp(0.02, -0.015, u),
                C.lerp(-1.44, -1.28, u),
                C.lerp(1.43, 1.43, u),
            )
            tgt = (C.lerp(0.36, 0.378, u), C.lerp(-0.10, -0.11, u), C.lerp(1.42, 1.42, u))
            lens = C.lerp(46.0, 49.0, u)
            fstop = 3.8
        elif f <= 1935.0:
            # 6C: Sweeping curved whip-widen left tracking gloved hand & flicked copper slug across frame (Q12=1895),
            # holding poised through f=1935 while the flying copper slug sails cleanly out of the left edge!
            u = C.smoothstep(1765.0, 1905.0, f)
            arc_y = -0.040 * math.sin(math.pi * u)
            pos = (
                C.lerp(-0.015, -0.305, u),
                C.lerp(-1.28, -1.97, u) + arc_y,
                C.lerp(1.43, 1.44, u),
            )
            tgt = (C.lerp(0.378, 0.075, u), C.lerp(-0.11, -0.20, u), C.lerp(1.42, 1.37, u))
            lens = C.lerp(49.0, 33.8, u)
            fstop = C.lerp(3.8, 4.8, u)
        else:
            # Punchy rising-arc heroic medium close-up push-in onto Officer's face & black POLICE vest (f=1935..2160)!
            u = C.smoothstep(1935.0, 2150.0, f)
            arc_z = -0.024 * math.sin(math.pi * u)
            pos = (
                C.lerp(-0.305, 0.04, u),
                C.lerp(-1.97, -1.28, u),
                C.lerp(1.44, 1.48, u) + arc_z,
            )
            tgt = (C.lerp(0.075, 0.41, u), C.lerp(-0.20, -0.06, u), C.lerp(1.37, 1.46, u))
            lens = C.lerp(33.8, 48.0, u)
            fstop = C.lerp(4.8, 3.2, u)

        fdist_target = C.TARGET_EYES_REST
        focus_dist = _v_len(_v_sub(fdist_target, pos))
        if f <= 1640.0:
            shot = "6A_vest_punch"
        elif f <= 1850.0:
            shot = "6B_hero_pluck"
        else:
            shot = "6C_hero_flick"

    return {
        "pos": pos,
        "target": tgt,
        "lens_mm": lens,
        "fstop": fstop,
        "focus_dist": max(0.05, focus_dist),
        "shot": shot,
    }


def _iter_action_fcurves(action: Any) -> list[Any]:
    if action is None:
        return []
    out: list[Any] = []
    for lyr in getattr(action, "layers", []) or []:
        for st in getattr(lyr, "strips", []) or []:
            for bag in getattr(st, "channelbags", []) or []:
                out.extend(list(getattr(bag, "fcurves", []) or []))
    if not out and hasattr(action, "fcurves"):
        out.extend(list(action.fcurves))
    return out


def _unwrap_euler(prev: tuple[float, float, float], cur: tuple[float, float, float]) -> tuple[float, float, float]:
    res = []
    for p, c in zip(prev, cur):
        while c - p > math.pi:
            c -= 2.0 * math.pi
        while c - p < -math.pi:
            c += 2.0 * math.pi
        res.append(c)
    return (res[0], res[1], res[2])


def build_cinema_camera() -> Any:
    """Create & animate `Vest_CinemaCam` in Blender with 6-blade DoF and CONSTANT hard cuts."""
    import bpy  # noqa: PLC0415
    from mathutils import Euler, Vector  # noqa: PLC0415

    cam_data = bpy.data.cameras.new(CAMERA_NAME)
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.sensor_height = SENSOR_HEIGHT_MM
    cam_data.clip_start = CLIP_START_M
    cam_data.clip_end = CLIP_END_M
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_blades = 6
    cam_data.dof.aperture_ratio = 1.0

    cam_obj = bpy.data.objects.new(CAMERA_NAME, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj
    cam_obj.rotation_mode = "XYZ"

    # Build dense smooth keyframe schedule (step=4 base + step=2 chase/whip/gap-sweep + exact cuts + QA + shake windows)
    kf_set = set(range(1, C.TOTAL_FRAMES + 1, 4))
    kf_set.update({1, C.TOTAL_FRAMES})
    kf_set.update(C.QA_KEY_FRAMES)
    for fc in HARD_CUT_PRE_FRAMES:
        kf_set.update({fc - 1, fc, fc + 1})
    kf_set.update(range(38, 60))          # Gunshot recoil shake window
    kf_set.update(range(67, 283, 2))      # Whip-swoop & Bullet-Tail Chase Cam (tight 2f tracking!)
    kf_set.update(range(302, 324))        # Direct vest impact shake window
    kf_set.update(range(712, 754, 2))     # Beat 4 curved-panel rim sweep
    kf_set.update(range(1006, 1141, 3))   # Beat 4C mushroom orbital push-in
    kf_set.update(range(1512, 1538))      # Beat 6 defender vest punch shake window
    kf_set.update(range(1725, 1915, 2))   # Beat 6B/6C grab push-in & flick widen-arc
    kf_set.update(range(1915, 2161, 3))   # Beat 6C heroic medium close-up push-in finale
    kf_set.update({1930, 1935, 2120, 2150})
    frames = sorted(f for f in kf_set if 1 <= f <= C.TOTAL_FRAMES)

    prev_eul: tuple[float, float, float] | None = None
    cut_pre_set = set(HARD_CUT_PRE_FRAMES)

    for f in frames:
        pose = camera_pose_at(float(f))
        p_vec = Vector(pose["pos"])
        t_vec = Vector(pose["target"])
        direction = (t_vec - p_vec).normalized()
        eul = direction.to_track_quat("-Z", "Y").to_euler("XYZ")
        cur_tuple = (eul.x, eul.y, eul.z)
        if prev_eul is not None and (f - 1) not in cut_pre_set:
            cur_tuple = _unwrap_euler(prev_eul, cur_tuple)
        prev_eul = cur_tuple

        cam_obj.location = p_vec
        cam_obj.rotation_euler = Euler(cur_tuple, "XYZ")
        cam_data.lens = float(pose["lens_mm"])
        cam_data.dof.aperture_fstop = float(pose["fstop"])
        cam_data.dof.focus_distance = float(pose["focus_dist"])

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_euler", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)

    # Set CONSTANT interpolation on every hard-cut pre-frame (zero motion-blur smearing!)
    for datablock in (cam_obj, cam_data):
        if datablock.animation_data and datablock.animation_data.action:
            for fc in _iter_action_fcurves(datablock.animation_data.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in cut_pre_set:
                        kp.interpolation = "CONSTANT"

    print(f"[Camera] Built '{CAMERA_NAME}' V3 ({len(frames)} keyframes, 6-blade DoF, {len(cut_pre_set)} hard cuts)")
    return cam_obj

