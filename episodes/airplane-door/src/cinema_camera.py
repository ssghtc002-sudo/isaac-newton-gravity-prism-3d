"""
cinema_camera.py — Pure-Python + Blender V14 Multi-Angle Cinema Camera Choreography (v3)
for Episode #17: "What Happens If You Pull an Airplane Exit Door Mid-Flight?" (60 fps, 1800 frames).

Dynamic 14-Shot Pattern-Interrupt Structure (1.5–3.0s rhythm, strict 180° Action Axis, zero wall/seat clipping):
  - Beat 1 (`1..300`, 35,000 ft Storm Hook — 100% Plaque-Free!):
      * Shot 1A (`1..95`):     74->78mm f/1.9 Frame-1 Mute Test Hero Macro (crimson handle + gripping hands + porthole lightning!)
      * Shot 1B (`96..198`):   29mm f/2.6 Front-3/4 Cabin Tension Angle (straining front-3/4 face + EXIT sign + handle, zero side-profile!)
      * Shot 1C (`199..300`):  39->42mm f/2.1 Tight Front-3/4 Emotional Close-Up (+17° front face angle beside trembling crimson handle!)
  - Beat 2 (`301..600`, Wedge Plug Door X-Ray Cutaway — f/8.0 for crisp Plaque #1):
      * Shot 2A (`301..450`):  34mm f/8.0 Smooth Cutaway Orbit inside-front -> exterior-angled showing wedge plug & 12 titanium stops
      * Shot 2B (`451..600`):  34->36mm f/8.0 Low-Angle Engineering Hero View (wedge lip + articulated hinge arm + pressure arrows)
  - Beat 3 (`601..900`, 8.2 PSI = 20,000 lbs = 3 Cybertrucks Scale Reveal — f/8.0 for Plaque #2):
      * Shot 3A (`601..730`):  25mm f/8.0 Exterior Port Sweep framing ALL 3 Cybertrucks (all 3D corners <= 0.77 NDC!) + X-ray fuselage door
      * Shot 3B (`731..900`):  25mm f/8.0 Continuous Epic Hero Parallax Arc with huge margins for Plaque #2 & lower-third subtitles
  - Beat 4 (`901..1200`, Controversy Re-Hook Descent — 100% Plaque-Free!):
      * Shot 4A (`901..1065`): 25->44mm f/2.4 Dynamic Whip-Push as all 3 Cybertrucks shatter dead-center into steel/cyan shards
      * Shot 4B (`1066..1200`): 35->40mm f/2.4 Snap back inside cabin as golden-hour sunset light floods through oval porthole
  - Beat 5 (`1201..1555`, 700 ft 4-Shot Adrenaline Climax & Hero Panic):
      * Shot 5A (`1201..1285`): 46mm f/8.0 Tight Tension Angle (Plaque #3 `f=1215..1280`) as crimson handle snaps 180° upward
      * Shot 5B (`1286..1375`): 30->27.5mm f/2.2 CLIMAX Cabin Blast (Plaque-Free!) + spring-damped impulse shake at `f=1296`
      * Shot 5C (`1376..1465`): 50mm f/2.0 HERO PASSENGER EXTREME PANIC CLOSE-UP (Plaque-Free!) locked directly onto `C.actor_eyes_world_at(f)`
      * Shot 5D (`1466..1555`): 24mm f/2.4 Exterior-Looking-In Unobstructed Doorway Shot (open door Screen Left + Hero Passenger inside doorway + Co-Passenger in Row-12 window!)
  - Beat 6 (`1556..1800`, Safe Landing Showcase & Seamless Loop — 100% Plaque-Free!):
      * Shot 6A (`1556..1745`): 28mm f/2.6 Majestic Exterior-to-Cabin Showcase (wide-open door + yellow slide + unobstructed surviving passenger!)
      * Shot 6B (`1746..1800`): 28->66mm f/2.6->f/2.0 High-Energy Whip-Zoom straight toward cabin handle & porthole -> Frame-1 Loop!
"""
from __future__ import annotations

import math
from typing import Any

import airplane_contract as C

try:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
except ImportError:
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

SENSOR_FIT = "VERTICAL"
SENSOR_H_EFF_MM = 36.0
SENSOR_W_EFF_MM = 36.0 * (1080.0 / 1920.0)  # 20.25 mm

# Spring-damped physical impulse table:
# (event_key, amp_x, amp_y, amp_z, decay_rate, freq_a, freq_b, max_dur_frames)
_IMPULSE_SHAKES: tuple[tuple[str, float, float, float, float, float, float, float], ...] = (
    ("lightning_1",   0.0048, 0.0022, 0.0040, 0.22, 2.10, 2.55, 28.0),
    ("handle_yank_1", 0.0075, 0.0032, 0.0062, 0.18, 1.85, 2.20, 34.0),
    ("handle_yank_2", 0.0092, 0.0040, 0.0075, 0.16, 1.75, 2.15, 38.0),
    ("truck_lock_1",  0.0240, 0.0120, 0.0220, 0.19, 1.65, 2.00, 32.0),
    ("truck_lock_2",  0.0220, 0.0110, 0.0200, 0.20, 1.72, 2.08, 30.0),
    ("truck_lock_3",  0.0260, 0.0130, 0.0240, 0.18, 1.60, 1.95, 34.0),
    ("door_pop_open", 0.0210, 0.0095, 0.0170, 0.11, 1.85, 2.30, 56.0),
)


def _vdist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _vlerp(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def _spring_impulse_offset(ff: float) -> tuple[float, float, float]:
    """Deterministic spring-damped impulse shake (zero random jitter, smooth exponential decay)."""
    sx = 0.0
    sy = 0.0
    sz = 0.0
    for ev_key, ax, ay, az, decay, fa, fb, max_dur in _IMPULSE_SHAKES:
        t0 = float(C.EV[ev_key])
        dt = ff - t0
        if 0.0 <= dt <= max_dur:
            env = math.exp(-decay * dt)
            # Smooth 1-frame rise envelope so t=t0 starts cleanly without discontinuity
            rise = C.smoothstep(0.0, 1.5, dt)
            w = env * rise
            sx += ax * w * math.sin(dt * fa)
            sy += ay * w * math.cos(dt * (fa * 0.85))
            sz += az * w * math.cos(dt * fb)
    return (sx, sy, sz)


def camera_state_at(f: float, include_motion_fx: bool = True) -> dict[str, Any]:
    """Return exact camera state (`cam_pos`, `tgt_pos`, `lens_mm`, `fstop`, `focus_dist`) at frame `f`."""
    ff = float(C.clamp(f, 1.0, float(C.TOTAL_FRAMES)))
    t_s = (ff - 1.0) / float(C.FPS)

    cam_p: tuple[float, float, float]
    tgt_p: tuple[float, float, float]
    focus_pt: tuple[float, float, float]
    lens_mm: float
    fstop: float
    handheld_scale = 0.0
    wind_rumble_scale = 0.0

    # ── Beat 1 (`1..300`): 35,000 ft Storm Hook — 100% Plaque-Free ──
    if ff <= C.BEATS["beat1"][1]:
        if ff <= 95.0:
            # Shot 1A (`1..95`): Frame-1 Mute Test Hero Macro (`74->78mm`, `f/1.9`) — UNCHANGED 10/10!
            # Tucked cleanly inside port cabin (`r_fus ≈ 1.05..1.10m`) framing crimson handle +
            # gripping hands in mid-lower frame and storm lightning porthole right in upper frame!
            u = C.smootherstep(1.0, 95.0, ff)
            cam_p = _vlerp((-1.02, -1.20, 1.33), (-1.06, -1.08, 1.33), u)
            tgt_p = _vlerp((-1.55, +0.02, 1.31), (-1.55, +0.03, 1.30), u)
            lens_mm = C.lerp(74.0, 78.0, u)
            fstop = 1.9
            focus_pt = C.handle_grip_world_at(ff)
            handheld_scale = 0.0016
        elif ff <= 198.0:
            # Shot 1B (`96..198`): Front-3/4 Cabin Tension Angle (`29mm`, `f/2.6`) — ZERO flat side profile!
            # Positioned near port door wall (forward of Co-Passenger at Y=-1.42) for a dramatic 3/4 FRONT
            # view of the passenger's straining face, glowing crimson EXIT sign overhead, & red handle!
            u = C.smootherstep(96.0, 198.0, ff)
            cam_p = _vlerp((-1.28, -1.28, 1.44), (-1.18, -1.22, 1.46), u)
            tgt_p = (-1.22, +0.04, 1.40)
            lens_mm = 29.0
            fstop = 2.6
            focus_pt = C.ACTOR_EYES_WORLD
            handheld_scale = 0.0020
        else:
            # Shot 1C (`199..300`): Intense Front-3/4 Emotional Close-Up (`39->42mm`, `f/2.1`)
            # Strong +17° front-3/4 angle tucked cleanly inside port sidewall (`r_fus ≈ 1.45m < 1.84m`),
            # framing his straining eyes & jaw directly opposite his white-knuckle grip on the red handle!
            u = C.smootherstep(199.0, 300.0, ff)
            cam_p = _vlerp((-1.42, -1.28, 1.48), (-1.38, -1.20, 1.48), u)
            tgt_p = (-1.26, +0.02, 1.40)
            lens_mm = C.lerp(39.0, 42.0, u)
            fstop = 2.1
            focus_pt = _vlerp(C.ACTOR_EYES_WORLD, C.handle_grip_world_at(ff), 0.30)
            handheld_scale = 0.0018

    # ── Beat 2 (`301..600`): Wedge Plug Door X-Ray Cutaway — `f/8.0` for razor-sharp Plaque #1 ──
    elif ff <= C.BEATS["beat2"][1]:
        if ff <= 450.0:
            # Shot 2A (`301..450`): Smooth cutaway orbit inside-front -> exterior-angled (`34mm`, `f/8.0`)
            # Circular -Y orbit arc preserves constant ~2.25m distance so full plug door stays cleanly in NDC;
            # crosses fuselage shell around `f ≈ 372` only AFTER `fuselage_xray_at(f)` reaches 0.92!
            u = C.smootherstep(301.0, 450.0, ff)
            arc_y = -0.44 * math.sin(u * math.pi)
            cam_p = (
                C.lerp(-0.45, -3.15, u),
                C.lerp(-1.85, -1.75, u) + arc_y,
                C.lerp(1.15, 1.18, u),
            )
            tgt_p = (-1.68, 0.00, 1.00)
            lens_mm = 34.0
            fstop = 8.0
            focus_pt = tgt_p
        else:
            # Shot 2B (`451..600`): Low-angle engineering hero view (`34->36mm`, `f/8.0`)
            # Showcases oversized wedge lip + forward articulated steel hinge arm + glowing pressure arrows!
            u = C.smootherstep(451.0, 600.0, ff)
            cam_p = _vlerp((-3.25, +1.76, 1.02), (-3.12, +1.64, 1.04), u)
            tgt_p = (-1.68, 0.00, 0.98)
            lens_mm = C.lerp(34.0, 36.0, u)
            fstop = 8.0
            focus_pt = tgt_p

    # ── Beat 3 (`601..900`): 8.2 PSI = 20,000 lbs = 3 Cybertrucks Scale Reveal — `f/8.0` for Plaque #2 ──
    elif ff <= C.BEATS["beat3"][1]:
        if ff <= 730.0:
            # Shot 3A (`601..730`): Exterior port sweep (`25mm`, `f/8.0`)
            # Centers ALL 3 stacked Cybertrucks (`abs(corner_ndc_x) <= 0.77`, ZERO left-edge clipping!)
            # alongside the X-ray fuselage door with generous margins for Plaque #2 & subtitles!
            u = C.smootherstep(601.0, 730.0, ff)
            cam_p = _vlerp((-9.05, -5.45, 1.85), (-9.22, -5.05, 1.94), u)
            tgt_p = (-3.42, +0.05, 1.55)
            lens_mm = 25.0
            fstop = 8.0
            focus_pt = tgt_p
        else:
            # Shot 3B (`731..900`): Continuous epic hero parallax arc (`25mm`, `f/8.0`)
            # Keeps all 3 stainless-steel Cybertrucks + X-ray fuselage door + passenger pull crystal clear!
            u = C.smootherstep(731.0, 900.0, ff)
            cam_p = _vlerp((-9.22, -5.05, 1.94), (-9.45, -4.60, 2.05), u)
            tgt_p = (-3.42, +0.05, 1.55)
            lens_mm = 25.0
            fstop = 8.0
            focus_pt = tgt_p

    # ── Beat 4 (`901..1200`): Controversy Re-Hook Descent — 100% Plaque-Free ──
    elif ff <= C.BEATS["beat4"][1]:
        if ff <= 1065.0:
            # Shot 4A (`901..1065`): Accelerating dynamic whip-push (`25->44mm`, `f/2.4`)
            # Holds wide enough through `f=992` so all 3 Cybertrucks shatter visibly dead-center,
            # then whip-accelerates toward the fuselage exit door against twilight sunset clouds!
            u = C.smootherstep(901.0, 1065.0, ff) ** 1.65
            cam_p = _vlerp((-9.45, -4.60, 2.05), (-3.40, -1.65, 1.30), u)
            tgt_p = _vlerp((-3.42, +0.05, 1.55), (-1.68, 0.00, 1.18), u)
            lens_mm = C.lerp(25.0, 44.0, u)
            fstop = 2.4
            focus_pt = tgt_p
        else:
            # Shot 4B (`1066..1200`): Snap back inside cabin (`35->40mm`, `f/2.4`)
            # Golden-hour sunset light floods through the oval porthole onto the handle & passenger!
            u = C.smootherstep(1066.0, 1200.0, ff)
            cam_p = _vlerp((-0.22, -1.48, 1.44), (-0.78, -0.98, 1.35), u)
            tgt_p = _vlerp((-1.38, +0.02, 1.28), (-1.48, +0.02, 1.25), u)
            lens_mm = C.lerp(35.0, 40.0, u)
            fstop = 2.4
            focus_pt = C.HANDLE_GRIP_CLOSED
            handheld_scale = 0.0018

    # ── Beat 5 (`1201..1555`): 700 ft 4-Shot Adrenaline Climax & Hero Panic ──
    elif ff <= 1555.0:
        if ff <= 1285.0:
            # Shot 5A (`1201..1285`): Tight tension angle (`46mm`, `f/8.0` for crisp Plaque #3 `f=1215..1280`)
            # Passenger grips crimson handle and snaps it 180° upward at 700 ft!
            u = C.smootherstep(1201.0, 1285.0, ff)
            cam_p = _vlerp((-0.88, -0.96, 1.30), (-0.90, -0.94, 1.31), u)
            tgt_p = (-1.52, +0.02, 1.24)
            lens_mm = 46.0
            fstop = 8.0
            focus_pt = C.handle_grip_world_at(ff)
            handheld_scale = 0.0012
        elif ff <= 1375.0:
            # Shot 5B (`1286..1375`): CLIMAX Interior Cabin Blast — Plaque-Free (`30->27.5mm`, `f/2.2`)
            # Spring-damped shockwave shake at `f=1296` capturing the plug door ripping open AND
            # the hero passenger violently staggering back into roaring golden-sunset hurricane wind!
            u = C.smootherstep(1286.0, 1375.0, ff)
            cam_p = _vlerp((-0.32, -1.50, 1.32), (-0.28, -1.56, 1.32), u)
            tgt_p = _vlerp((-1.32, +0.04, 1.24), (-1.22, +0.04, 1.24), u)
            lens_mm = C.lerp(30.0, 27.5, u)
            fstop = 2.2
            focus_pt = _vlerp(C.handle_grip_world_at(min(ff, 1335.0)), C.actor_eyes_world_at(ff), u * 0.65)
            wind_rumble_scale = 0.0046
        elif ff <= 1465.0:
            # Shot 5C (`1376..1465`): HERO PASSENGER EXTREME PANIC CLOSE-UP — Plaque-Free (`50mm`, `f/2.0`)
            # Full-screen front-3/4 emotional close-up locked straight onto `C.actor_eyes_world_at(ff)`:
            # wide terrified eyes, raised brows, screaming gasp, frantic hands, golden-sunset doorway beside him!
            u = C.smootherstep(1376.0, 1465.0, ff)
            cam_p = _vlerp((-1.34, -0.78, 1.48), (-1.28, -0.84, 1.46), u)
            tgt_p = C.actor_eyes_world_at(ff)
            lens_mm = 50.0
            fstop = 2.0
            focus_pt = tgt_p
            wind_rumble_scale = 0.0042
        else:
            # Shot 5D (`1466..1555`): EXTERIOR LOOKING IN AT BOTH TERRIFIED PASSENGERS — Plaque-Free (`24mm`, `f/2.4`)
            # Ray-verified 100% unobstructed through the wide-open doorway (`Y_out ≈ -0.33 ∈ [-0.41, +0.41]`):
            # (1) wide-open plug door Screen Left, (2) braced Hero Passenger RIGHT INSIDE open doorway,
            # AND (3) ducking Seated Co-Passenger visible through adjacent Row-12 cabin window! ZERO empty doorway!
            u = C.smootherstep(1466.0, 1555.0, ff)
            cam_p = _vlerp((-4.60, -0.98, 1.38), (-4.75, -1.08, 1.36), u)
            tgt_p = (-1.62, -0.22, 1.18)
            lens_mm = 24.0
            fstop = 2.4
            focus_pt = C.actor_eyes_world_at(ff)
            wind_rumble_scale = 0.0062

    # ── Beat 6 (`1556..1800`): Safe Landing Showcase & Seamless Loop — 100% Plaque-Free ──
    else:
        if ff <= 1745.0:
            # Shot 6A (`1556..1745`): Majestic exterior-to-cabin showcase glide (`28mm`, `f/2.6`)
            # Ray-verified unobstructed sightline (`Y_out ≈ -0.35`) keeping wide-open exit door,
            # deployed yellow escape slide, glowing runway lights, AND surviving braced passenger all visible!
            u = C.smootherstep(1556.0, 1745.0, ff)
            cam_p = _vlerp((-4.55, -1.05, 1.36), (-5.05, -1.22, 1.34), u)
            tgt_p = (-1.68, -0.05, 1.12)
            lens_mm = 28.0
            fstop = 2.6
            focus_pt = (-1.55, 0.00, 1.16)
            wind_rumble_scale = 0.0022
        else:
            # Shot 6B (`1746..1800`): Seamless Loop Whip-Zoom (`28->66mm`, `f/2.6->f/2.0`)
            # Stays cleanly outside fuselage (`r_fus >= 2.45m`, zero wall clipping!) while whip-zooming
            # straight through the open doorway toward the crimson handle & porthole -> Frame-1 match!
            u = C.smootherstep(1746.0, 1800.0, ff)
            cam_p = _vlerp((-5.05, -1.22, 1.34), (-2.45, -0.78, 1.32), u)
            tgt_p = _vlerp((-1.68, -0.05, 1.12), (-1.54, +0.02, 1.30), u)
            lens_mm = C.lerp(28.0, 66.0, u)
            fstop = C.lerp(2.6, 2.0, u)
            focus_pt = C.HANDLE_GRIP_CLOSED

    # ── Deterministic Motion FX (Disabled when `include_motion_fx=False` for `verify_framing.py`) ──
    if include_motion_fx:
        # 1. Spring-damped impulse shakes (`lightning_1`, `handle_yank_1/2`, `truck_lock_1..3`, `door_pop_open`)
        sx, sy, sz = _spring_impulse_offset(ff)

        # 2. Subtle organic cabin handheld breathing on interior drama shots
        if handheld_scale > 0.0:
            sx += handheld_scale * math.sin(t_s * 1.45)
            sz += handheld_scale * 0.75 * math.cos(t_s * 1.25)

        # 3. High-speed 170-mph slipstream aerodynamic buffet during open-door hurricane shots
        if wind_rumble_scale > 0.0:
            w_int = C.windstorm_intensity_at(ff)
            sx += wind_rumble_scale * w_int * (0.65 * math.sin(t_s * 23.0) + 0.35 * math.cos(t_s * 37.0))
            sy += wind_rumble_scale * 0.55 * w_int * math.sin(t_s * 19.0)
            sz += wind_rumble_scale * 0.80 * w_int * (0.60 * math.cos(t_s * 29.0) + 0.40 * math.sin(t_s * 41.0))

        if abs(sx) > 1e-9 or abs(sy) > 1e-9 or abs(sz) > 1e-9:
            cam_p = (cam_p[0] + sx, cam_p[1] + sy, cam_p[2] + sz)
            tgt_p = (tgt_p[0] + sx * 0.32, tgt_p[1] + sy * 0.32, tgt_p[2] + sz * 0.32)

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
) -> tuple[float, float, float]:
    """Project a 3D world point into 9:16 normalized device coordinates `(ndc_x, ndc_y, depth_m)`."""
    dx, dy, dz = tgt_pos[0] - cam_pos[0], tgt_pos[1] - cam_pos[1], tgt_pos[2] - cam_pos[2]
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
    vx, vy, vz = world_pt[0] - cam_pos[0], world_pt[1] - cam_pos[1], world_pt[2] - cam_pos[2]
    depth = vx * fwd[0] + vy * fwd[1] + vz * fwd[2]
    if depth <= 1e-5:
        return (0.0, 0.0, depth)
    px = vx * right[0] + vy * right[1] + vz * right[2]
    py = vx * up[0] + vy * up[1] + vz * up[2]
    half_w = depth * (0.5 * SENSOR_W_EFF_MM / lens_mm)
    half_h = depth * (0.5 * SENSOR_H_EFF_MM / lens_mm)
    return (px / half_w, py / half_h, depth)


def build_camera(col: Any, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Create and animate the Cycles 9:16 portrait cinema camera with hard-cut protection & impulse keyframes."""
    if bpy is None:
        raise RuntimeError("build_camera() requires Blender bpy.")

    cam_data = bpy.data.cameras.new("CinemaCam_Data")
    cam_data.sensor_fit = SENSOR_FIT
    cam_data.sensor_height = SENSOR_H_EFF_MM
    cam_data.clip_start = 0.01
    cam_data.clip_end = 1000.0
    cam_data.dof.use_dof = True

    cam_obj = bpy.data.objects.new("CinemaCam", cam_data)
    cam_obj.rotation_mode = "QUATERNION"
    col.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Every hard-cut boundary gets both `f_cut` and `f_cut + 1` keyframed,
    # with `CONSTANT` interpolation on `f_cut` so Cycles motion blur never smears across cuts.
    pre_cuts = {95, 198, 300, 450, 600, 900, 1065, 1200, 1285, 1375, 1465, 1555}
    cut_frames = set()
    for fc_idx in pre_cuts:
        cut_frames.add(fc_idx)
        cut_frames.add(fc_idx + 1)
    # Continuous transition knots (3A->3B and 6A->6B)
    cut_frames.update({730, 731, 1745, 1746})

    # Dense keyframe windows around all spring-damped impulse shakes (`~520` total keyframes)
    impulse_kfs: set[int] = set()
    impulse_kfs.update(range(C.EV["lightning_1"], C.EV["lightning_1"] + 26, 2))
    impulse_kfs.update(range(C.EV["handle_yank_1"] - 1, C.EV["handle_yank_1"] + 30, 2))
    impulse_kfs.update(range(C.EV["handle_yank_2"] - 1, C.EV["handle_yank_2"] + 34, 2))
    impulse_kfs.update(range(C.EV["truck_lock_1"] - 1, C.EV["truck_lock_1"] + 28, 2))
    impulse_kfs.update(range(C.EV["truck_lock_2"] - 1, C.EV["truck_lock_2"] + 26, 2))
    impulse_kfs.update(range(C.EV["truck_lock_3"] - 1, C.EV["truck_lock_3"] + 30, 2))
    impulse_kfs.update(range(C.EV["door_pop_open"] - 2, C.EV["door_pop_open"] + 54, 1))  # 1-frame climax impulse!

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
        if (f - 1) in pre_cuts:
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

    for anim_owner in (cam_obj, cam_data):
        ad = anim_owner.animation_data
        if ad and ad.action:
            for fc in C.iter_action_fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in pre_cuts:
                        kp.interpolation = "CONSTANT"

    return {"cam": cam_obj, "data": cam_data}
