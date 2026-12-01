"""
cinema_camera.py — Pure-Python + Blender 5.3 V16 Multi-Stage Cinema Camera Choreography
for `bulletproof-jacket-truth`: "How a Bulletproof Jacket Actually Works (The Controversial Truth)" (60 fps, 1800 frames).

100% pure Python at import time (lazy `import bpy` ONLY inside `build_camera`) so `verify_framing.py` runs in <0.2s!

Strict 180° Action Axis (camera always on `-Y` side looking toward `+Y`/hero axis; projectiles travel Screen Left -> Right):
  - Beat 1 (`1..300`, 3-Shot Rapid Hook — Stage 1 `X = 0.0`, Mode C Forensic Ballistic Lab):
      * Shot 1A (`1..78`, 0.0–1.3s):    85mm f/1.9 Frame-1 Mute Test! Front-3/4 macro on Glock 19 Gen 5 right-side
                                        ejection port, tritium sights, muzzle flash (`f=58`), & spinning brass eject (`f=62`).
      * Shot 1B (`79..192`, 1.3–3.2s):  34.5–41mm f/2.6 Front-3/4 Officer standoff medium-close (target X shifted +0.18m
                                        so Officer sits cleanly at NDC X = +0.20..+0.35 with generous right-side margin,
                                        crown <= 0.86 NDC, vest subtitle-clear) while the 9mm + cyan streak rockets in from left!
      * Shot 1C (`193..300`, 3.2–5.0s): 46–50mm f/2.0 Point-blank chest impact (`f=198`) + spring recoil shock shake,
                                        pulled back -0.25m in -Y with target Z = 1.44m so Officer's full head/hair crown
                                        (crown <= 0.76 NDC), stunned face, AND entire jet-black vest (`vest NDC Y ≈ -0.08`)
                                        stay 100% uncropped & clear of subtitles!
  - Beat 2 (`301..600`, Stage 2 `X = 20.0`, Mode A Teal Kevlar Macro):
      * 76mm f/2.0 3-Plane Macro Depth Sandwich angled 28° off-axis (pulled back ~0.19m) so viewers clearly see the
        dark black cutaway Cordura frame + 30-layer golden 3D Kevlar spiderweb + rich `#227e92` Mode A Teal Cyclorama
        backdrop framing the mushrooming 9mm!
  - Beat 3 (`601..900`, Stage 3 `X = 40.0`, Mode B High-Key Clinical OR 44mm BFD):
      * 65mm f/3.2 Clean clinical anatomical push-in keeping translucent ribs, pulsing heart, 44mm crater, and bare white
        `|← 44 mm →|` caliper tack-sharp, with rib-crack shock thump at `f=755`!
  - Beat 4 (`901..1200`, Stage 4 `X = 60.0`, Mode D Warm-Mauve Satin Knife Paradox):
      * 88mm f/1.9 Dramatic low satin-reflection macro framing BOTH the stopped flattened 9mm pancake (`Y = -0.045`) AND
        the gleaming CC0 steel knife (`Y = +0.030`) slicing clean through the golden 3D Kevlar weave with zero overlap!
  - Beat 5 (`1201..1530`, Stage 5 `X = 80.0`, Climax 0.08x Rifle vs SiC Ceramic Voronoi Shatter):
      * 82mm f/2.2 High-speed macro tracking incoming 5.56mm NATO green-tip into sustained climax shatter explosion at
        `f=1296` with crisp spring-damped impulse shake while UHMWPE backer traps all 32 Voronoi shards!
  - Beat 6 (`1531..1800`, Stage 1 `X = 0.0`, Mode C Lab Survivor Hero + Seamless Loop):
      * Shot 6A (`1531..1755`): 46mm f/2.4 Heroic survivor medium-close framing Officer's warm-lit eyes (crown <= 0.86 NDC)
                                AND cracked SiC plate at `OFFICER_PLATE_HOLD_WORLD` (clear of subtitles, NDC Y >= -0.45).
      * Shot 6B (`1755..1800`): Smooth seamless loop whip gliding straight back into Frame-1 Glock macro (`85mm f/1.9`)!
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import jacket_contract as C

SENSOR_FIT = "VERTICAL"
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = 36.0 * (9.0 / 16.0)  # 20.25 mm

# Hard-cut pre-frames (`f_cut` -> `f_cut + 1` jump): receive CONSTANT interpolation on `f_cut`
# so Cycles motion blur NEVER smears across stage jumps or beat cuts!
PRE_CUT_FRAMES: frozenset[int] = frozenset({78, 192, 300, 600, 900, 1200, 1530})

# Frame-1 exact starting pose (reused at `f=1800` for zero-seam YouTube Shorts loop!)
_FRAME1_CAM: tuple[float, float, float] = (-0.27, -1.10, 1.42)
_FRAME1_TGT: tuple[float, float, float] = (-0.67, 0.00, 1.355)
_FRAME1_LENS_MM: float = 85.0
_FRAME1_FSTOP: float = 1.9

# Spring-damped physical shock-shake impulse table (strictly bounded within each event's own shot):
# (event_key, amp_x, amp_y, amp_z, decay_rate, freq_a, freq_b, max_dur_frames)
_IMPULSE_SHAKES: tuple[tuple[str, float, float, float, float, float, float, float], ...] = (
    ("gun_fire",            0.0085, 0.0030, 0.0070, 0.24, 2.25, 2.75, 19.0),  # f=58..77 (ends before cut 78->79!)
    ("vest_hit_9mm",        0.0160, 0.0065, 0.0135, 0.16, 1.95, 2.40, 34.0),  # f=198..232 (point-blank chest slam)
    ("rib_crack_peak",      0.0065, 0.0025, 0.0055, 0.20, 2.05, 2.50, 26.0),  # f=755..781 (44mm BFD rib fracture)
    ("ceramic_shatter_hit", 0.0115, 0.0045, 0.0095, 0.12, 2.15, 2.65, 42.0),  # f=1296..1338 (climax Voronoi shatter!)
)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _vdist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _vlerp(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (_lerp(a[0], b[0], t), _lerp(a[1], b[1], t), _lerp(a[2], b[2], t))


def _range_smooth(f0: float, f1: float, f: float) -> float:
    span = f1 - f0
    if abs(span) < 1e-9:
        return 1.0 if f >= f1 else 0.0
    return C.smoothstep((f - f0) / span)


def _range_smoother(f0: float, f1: float, f: float) -> float:
    span = f1 - f0
    if abs(span) < 1e-9:
        return 1.0 if f >= f1 else 0.0
    return C.smootherstep((f - f0) / span)


def _spring_impulse_offset(ff: float) -> tuple[float, float, float]:
    """Deterministic spring-damped shock shake on gun fire, vest hit, rib crack, and ceramic shatter."""
    sx = 0.0
    sy = 0.0
    sz = 0.0
    for ev_key, ax, ay, az, decay, fa, fb, max_dur in _IMPULSE_SHAKES:
        t0 = float(C.EV[ev_key])
        dt = ff - t0
        if 0.0 <= dt <= max_dur:
            rise = _range_smooth(0.0, 1.5, dt)
            tail = 1.0 - _range_smooth(max_dur - 4.0, max_dur, dt)
            w = math.exp(-decay * dt) * rise * tail
            sx += ax * w * math.sin(dt * fa)
            sy += ay * w * math.cos(dt * (fa * 0.85))
            sz += az * w * math.cos(dt * fb)
    return (sx, sy, sz)


def camera_state_at(frame: float, include_motion_fx: bool = True) -> dict[str, Any]:
    """
    Return exact deterministic camera state at `frame`:
      `{"cam_pos": (x,y,z), "tgt_pos": (x,y,z), "lens_mm": float, "fstop": float, "focus_dist": float}`
    """
    ff = float(C.clamp(float(frame), 1.0, float(C.TOTAL_FRAMES)))
    t_s = (ff - 1.0) / float(C.FPS)

    cam_p: tuple[float, float, float]
    tgt_p: tuple[float, float, float]
    focus_pt: tuple[float, float, float]
    lens_mm: float
    fstop: float
    handheld_scale = 0.0

    # ── Beat 1 (`1..300`): 3-Shot Rapid Hook — Stage 1 (`X = 0.0`, Mode C Forensic Lab) ──
    if ff <= float(C.BEATS["beat1"][1]):
        if ff <= 78.0:
            # Shot 1A (`1..78`, 0.0–1.3s): Frame-1 Mute Test!
            # Tack-sharp 85mm f/1.9 front-3/4 macro framing Glock 19 Gen 5 right-side ejection port,
            # glowing tritium sights, muzzle flash (`f=58`), and spinning brass casing eject (`f=62`).
            u = _range_smoother(1.0, 78.0, ff)
            cam_p = _vlerp(_FRAME1_CAM, (-0.24, -1.06, 1.415), u)
            tgt_p = _vlerp(_FRAME1_TGT, (-0.65, 0.00, 1.36), u)
            lens_mm = _FRAME1_LENS_MM
            fstop = _FRAME1_FSTOP
            focus_pt = _vlerp(C.EJECTION_PORT_WORLD, C.MUZZLE_WORLD, 0.35)
            handheld_scale = 0.0007
        elif ff <= 192.0:
            # Shot 1B (`79..192`, 1.3–3.2s): Front-3/4 Officer Standoff + Incoming 9mm Streak (`34.5->41mm, f/2.6`)
            # Target X shifted `+0.18m` right (`0.78 -> 0.91`) with smooth dolly-in so Officer sits smoothly around
            # `NDC X = +0.20..+0.35` with generous right-side breathing room while the blazing 9mm bullet + glowing
            # cyan trail clearly rockets in from Screen Left (`f=135..192`)!
            u = _range_smoother(79.0, 192.0, ff)
            u_pan = u ** 2.20
            cam_p = _vlerp((0.32, -2.96, 1.47), (0.50, -2.18, 1.46), u)
            tgt_p = _vlerp((0.78, 0.00, 1.43), (0.91, 0.00, 1.43), u_pan)
            lens_mm = _lerp(34.5, 41.0, u)
            fstop = 2.6
            focus_pt = _vlerp(C.OFFICER_EYES_WORLD, C.OFFICER_VEST_HIT, 0.45)
            handheld_scale = 0.0014
        else:
            # Shot 1C (`193..300`, 3.2–5.0s): Point-Blank 9mm Impact & Kinetic Chest Recoil (`46->50mm, f/2.0`)
            # Widened to `46->50mm`, pulled back `-0.25m` in `-Y` (`-1.99 -> -1.89`), with target raised to `Z = 1.44m`
            # so BOTH Officer's full head + hair crown (`crown <= 0.76 NDC`) + expressive stunned face AND his entire
            # jet-black tactical vest with the smoking bullet hit (`vest NDC Y ≈ -0.08`) stay 100% uncropped & subtitle-clear!
            u = _range_smoother(193.0, 300.0, ff)
            rx = C.officer_recoil_x_at(ff)
            cam_p = _vlerp((0.48, -1.99, 1.46), (0.56, -1.89, 1.45), u)
            tgt_p = (
                _lerp(0.98, 1.00, u) + 0.55 * rx,
                0.00,
                1.44,
            )
            lens_mm = _lerp(46.0, 50.0, u)
            fstop = 2.0
            focus_pt = _vlerp(
                (C.OFFICER_VEST_HIT[0] + rx, C.OFFICER_VEST_HIT[1], C.OFFICER_VEST_HIT[2]),
                C.officer_eyes_world_at(ff),
                0.45,
            )
            handheld_scale = 0.0016

    # ── Beat 2 (`301..600`): Mode A Teal Kevlar Macro — Stage 2 (`X = 20.0`) ──
    elif ff <= float(C.BEATS["beat2"][1]):
        # 3-Plane Macro Depth Sandwich (`76mm, f/2.0`, `28°` off-axis): pulled back `~0.19m` so viewers clearly see
        # the dark black cutaway Cordura frame + 30-layer golden 3D Kevlar spiderweb + rich `#227e92` Mode A Teal
        # Cyclorama backdrop framing the spinning 9mm as it mushrooms flat inside the trampoline weave!
        u = _range_smoother(301.0, 600.0, ff)
        dist = _lerp(0.82, 0.75, u)
        az = math.radians(28.0)
        arc_y = -0.018 * math.sin(u * math.pi)
        tgt_p = (
            _lerp(20.005, 20.025, u),
            0.00,
            1.35,
        )
        cam_p = (
            tgt_p[0] - dist * math.sin(az),
            -dist * math.cos(az) + arc_y,
            _lerp(1.38, 1.375, u),
        )
        lens_mm = 76.0
        fstop = 2.0
        bx, by, bz = C.beat2_bullet_world_at(ff)
        focus_pt = (max(19.97, bx), by, bz)

    # ── Beat 3 (`601..900`): Mode B Clinical OR 44mm BFD — Stage 3 (`X = 40.0`) ──
    elif ff <= float(C.BEATS["beat3"][1]):
        # Clean clinical anatomical push-in (`65mm, f/3.2`) keeping translucent ribs, pulsing heart,
        # 44mm inward crater, and bare white `|← 44 mm →|` caliper tack-sharp & clear of subtitles!
        u = _range_smoother(601.0, 900.0, ff)
        cam_p = _vlerp((39.60, -0.74, 1.355), (39.66, -0.68, 1.350), u)
        tgt_p = _vlerp((40.035, 0.00, 1.318), (40.045, 0.00, 1.318), u)
        lens_mm = 65.0
        fstop = 3.2
        bfd_m = C.beat3_bfd_mm_at(ff) * 0.001
        focus_pt = (40.015 + 0.65 * bfd_m, 0.00, 1.35)

    # ── Beat 4 (`901..1200`): Mode D Warm-Mauve Satin Knife Paradox — Stage 4 (`X = 60.0`) ──
    elif ff <= float(C.BEATS["beat4"][1]):
        # Dramatic low satin-reflection macro (`88mm, f/1.9`): steepened front-left azimuth + low deck angle
        # (`cam_z = 1.28`) cleanly separates the foreground stopped 9mm pancake (`Y = -0.045`) from the
        # gleaming CC0 steel knife (`Y = +0.030`) slicing through the golden 3D Kevlar weave with ZERO overlap!
        u = _range_smoother(901.0, 1200.0, ff)
        cam_p = _vlerp((59.80, -0.90, 1.28), (59.90, -0.85, 1.285), u)
        tgt_p = _vlerp((60.00, -0.005, 1.35), (60.04, -0.005, 1.35), u)
        lens_mm = 88.0
        fstop = 1.9
        tip_x = C.clamp(C.beat4_knife_tip_x_at(ff), 59.98, 60.08)
        focus_pt = (tip_x, 0.010, 1.35)

    # ── Beat 5 (`1201..1530`): Climax 0.08x Rifle vs SiC Ceramic Voronoi Shatter — Stage 5 (`X = 80.0`) ──
    elif ff <= float(C.BEATS["beat5"][1]):
        # High-speed macro tracking (`82mm, f/2.2`) from approaching 5.56mm NATO green-tip + vortex rings
        # into sustained climax Voronoi shatter explosion (`f=1296`) & UHMWPE fragment capture!
        if ff <= float(C.EV["ceramic_shatter_hit"]):
            u_in = _range_smoother(1201.0, float(C.EV["ceramic_shatter_hit"]), ff)
            u_pan = u_in ** 1.45
            cam_p = _vlerp((79.48, -0.92, 1.39), (79.60, -0.78, 1.39), u_in)
            tgt_p = _vlerp((79.86, 0.00, 1.345), (80.01, 0.00, 1.345), u_pan)
            rx, ry, rz = C.beat5_rifle_round_world_at(ff)
            focus_pt = (C.clamp(rx, 79.88, 80.02), ry, rz)
        else:
            u_clx = _range_smoother(float(C.EV["ceramic_shatter_hit"]), 1530.0, ff)
            cam_p = _vlerp((79.60, -0.78, 1.39), (79.65, -0.71, 1.40), u_clx)
            tgt_p = _vlerp((80.01, 0.00, 1.345), (80.02, 0.00, 1.345), u_clx)
            focus_pt = (80.015, 0.00, 1.35)
        lens_mm = 82.0
        fstop = 2.2

    # ── Beat 6 (`1531..1800`): Mode C Lab Survivor Hero + Seamless Loop — Stage 1 (`X = 0.0`) ──
    else:
        loop_start = float(C.EV["loop_whip_start"])  # 1755
        if ff <= loop_start:
            # Shot 6A (`1531..1755`): Heroic survivor medium-close (`46mm, f/2.4`)
            # Frames Officer's warm-lit face + catchlit eyes (`crown <= 0.86 NDC`) AND cracked ceramic plate
            # held at `OFFICER_PLATE_HOLD_WORLD` (`NDC Y >= -0.45`, clear of lower-third subtitles!).
            u = _range_smoother(1531.0, loop_start, ff)
            cam_p = _vlerp((0.26, -1.72, 1.43), (0.20, -1.64, 1.44), u)
            tgt_p = _vlerp((0.94, -0.08, 1.39), (0.92, -0.08, 1.39), u)
            lens_mm = 46.0
            fstop = 2.4
            focus_pt = _vlerp(C.OFFICER_EYES_WORLD, C.OFFICER_PLATE_HOLD_WORLD, 0.32)
            handheld_scale = 0.0011
        else:
            # Shot 6B (`1755..1800`): Seamless loop whip gliding back onto Glock 19 barrel -> Frame-1 match!
            u = _range_smoother(loop_start, float(C.TOTAL_FRAMES), ff)
            cam_p = _vlerp((0.20, -1.64, 1.44), _FRAME1_CAM, u)
            tgt_p = _vlerp((0.92, -0.08, 1.39), _FRAME1_TGT, u)
            lens_mm = _lerp(46.0, _FRAME1_LENS_MM, u)
            fstop = _lerp(2.4, _FRAME1_FSTOP, u)
            focus_start = _vlerp(C.OFFICER_EYES_WORLD, C.OFFICER_PLATE_HOLD_WORLD, 0.32)
            focus_end = _vlerp(C.EJECTION_PORT_WORLD, C.MUZZLE_WORLD, 0.35)
            focus_pt = _vlerp(focus_start, focus_end, u)

    # ── Deterministic Motion FX (disabled when `include_motion_fx=False` for `verify_framing.py`) ──
    if include_motion_fx:
        sx, sy, sz = _spring_impulse_offset(ff)

        # Subtle organic handheld breathing on live Stage-1 human shots (zeroed at exact loop endpoints!)
        if handheld_scale > 0.0:
            loop_fade = _range_smooth(1.0, 12.0, ff) * (1.0 - _range_smooth(1740.0, 1755.0, ff))
            sx += handheld_scale * loop_fade * math.sin(t_s * 1.55)
            sz += handheld_scale * 0.75 * loop_fade * math.cos(t_s * 1.30)

        if abs(sx) > 1e-9 or abs(sy) > 1e-9 or abs(sz) > 1e-9:
            cam_p = (cam_p[0] + sx, cam_p[1] + sy, cam_p[2] + sz)
            tgt_p = (tgt_p[0] + sx * 0.30, tgt_p[1] + sy * 0.30, tgt_p[2] + sz * 0.30)

    return {
        "cam_pos": cam_p,
        "tgt_pos": tgt_p,
        "lens_mm": lens_mm,
        "fstop": fstop,
        "focus_dist": _vdist(cam_p, focus_pt),
    }


def project_ndc(
    world_pt: tuple[float, float, float],
    cam_pos: tuple[float, float, float],
    tgt_pos: tuple[float, float, float],
    lens_mm: float,
    sensor_w: float = 36.0,
    aspect_w_over_h: float = 9.0 / 16.0,
) -> tuple[float, float, float]:
    """
    Project a 3D world point into 9:16 portrait NDC `(ndc_x, ndc_y, depth_m)` in `[-1, +1]`,
    matching Blender's `sensor_fit='VERTICAL'` (or `'AUTO'` portrait) camera with 36mm long-edge sensor.
    """
    dx = tgt_pos[0] - cam_pos[0]
    dy = tgt_pos[1] - cam_pos[1]
    dz = tgt_pos[2] - cam_pos[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz) or 1e-9
    fwd = (dx / L, dy / L, dz / L)

    rx, ry = fwd[1], -fwd[0]
    rL = math.sqrt(rx * rx + ry * ry) or 1e-9
    right = (rx / rL, ry / rL, 0.0)

    up = (
        right[1] * fwd[2] - right[2] * fwd[1],
        right[2] * fwd[0] - right[0] * fwd[2],
        right[0] * fwd[1] - right[1] * fwd[0],
    )

    vx = world_pt[0] - cam_pos[0]
    vy = world_pt[1] - cam_pos[1]
    vz = world_pt[2] - cam_pos[2]
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-5:
        return (0.0, 0.0, depth)

    px = vx * right[0] + vy * right[1] + vz * right[2]
    py = vx * up[0] + vy * up[1] + vz * up[2]

    if aspect_w_over_h < 1.0:
        sensor_h_eff = float(sensor_w)
        sensor_w_eff = float(sensor_w) * float(aspect_w_over_h)
    else:
        sensor_w_eff = float(sensor_w)
        sensor_h_eff = float(sensor_w) / float(aspect_w_over_h)

    half_w = depth * (0.5 * sensor_w_eff / float(lens_mm))
    half_h = depth * (0.5 * sensor_h_eff / float(lens_mm))
    return (px / half_w, py / half_h, depth)


def build_camera(col: Any, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Create and animate the Cycles 9:16 portrait cinema camera with 6-blade bokeh & hard-cut protection."""
    import sys

    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    repo_src = str(Path(__file__).resolve().parents[3] / "src")
    if repo_src not in sys.path:
        sys.path.insert(0, repo_src)
    import studio_compositor  # noqa: E402

    cam_data = bpy.data.cameras.new("CinemaCam_Data")
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_height = SENSOR_H_EFF_MM
    cam_data.sensor_width = SENSOR_H_EFF_MM
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1000.0

    st1 = camera_state_at(1.0, include_motion_fx=True)
    studio_compositor.configure_cinema_dof(
        cam_data,
        focus_distance=float(st1["focus_dist"]),
        fstop=float(st1["fstop"]),
        blades=6,
        ratio=1.05,
    )

    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Every hard-cut boundary (`78->79, 192->193, 300->301, 600->601, 900->901, 1200->1201, 1530->1531`)
    # gets BOTH `f_cut` and `f_cut + 1` keyframed, with `CONSTANT` interpolation on `f_cut` so
    # Cycles motion blur NEVER smears across stage jumps!
    cut_frames: set[int] = set()
    for fc_idx in PRE_CUT_FRAMES:
        cut_frames.add(fc_idx)
        cut_frames.add(fc_idx + 1)
    # Continuous transition knots (Beat 5 impact & Beat 6 seamless loop whip)
    cut_frames.update({C.EV["ceramic_shatter_hit"], C.EV["loop_whip_start"], C.EV["loop_whip_start"] + 1})

    # Dense keyframe windows around spring-damped impulse shakes (`~440` total keyframes, fast build!)
    impulse_kfs: set[int] = set()
    impulse_kfs.update(range(C.EV["gun_fire"] - 1, min(78, C.EV["gun_fire"] + 20), 2))
    impulse_kfs.update(range(C.EV["vest_hit_9mm"] - 1, C.EV["vest_hit_9mm"] + 36, 2))
    impulse_kfs.update(range(C.EV["rib_crack_peak"] - 1, C.EV["rib_crack_peak"] + 28, 2))
    impulse_kfs.update(range(C.EV["ceramic_shatter_hit"] - 2, C.EV["ceramic_shatter_hit"] + 44, 1))

    kfs = sorted(
        kf
        for kf in (
            set(range(1, total_frames + 1, 5))
            | cut_frames
            | impulse_kfs
            | {1, total_frames}
        )
        if 1 <= kf <= total_frames
    )

    prev_q = None
    for f in kfs:
        if (f - 1) in PRE_CUT_FRAMES:
            prev_q = None
        st = camera_state_at(float(f), include_motion_fx=True)
        cp = Vector(st["cam_pos"])
        tp = Vector(st["tgt_pos"])
        q = (tp - cp).normalized().to_track_quat("-Z", "Y")
        if prev_q is not None and prev_q.dot(q) < 0.0:
            q = -q
        prev_q = q

        cam_obj.location = cp
        cam_obj.rotation_quaternion = q
        cam_data.lens = float(st["lens_mm"])
        cam_data.dof.focus_distance = float(st["focus_dist"])
        cam_data.dof.aperture_fstop = float(st["fstop"])

        cam_obj.keyframe_insert("location", frame=f)
        cam_obj.keyframe_insert("rotation_quaternion", frame=f)
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.keyframe_insert("focus_distance", frame=f)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

    # Set CONSTANT interpolation at every pre-cut keyframe (`78, 192, 300, 600, 900, 1200, 1530`)
    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in PRE_CUT_FRAMES:
                        kp.interpolation = "CONSTANT"

    return {"cam": cam_obj, "data": cam_data}
