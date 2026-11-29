"""
cinema_camera.py — Unified 1:1 Seamless Fly-Through Portrait Cinema Camera & Exact DOF Rig (V3 Pro)
for Episode #5: "Why a Helicopter With a Dead Engine DOESN'T Fall Like a Rock" (60 fps, 1800 frames).

V3 Unified 1:1 Single-Take & Heli-Relative Choreography:
  - ACT 1 (`1..570`, 9.5 s, ZERO HARD CUTS!):
      * Beat 1A (`1..92`): Tight exterior tracking alongside the 1:1 Airbus H145 as its starboard dorsal
        turbine explodes in turbulent flame, sparks & dark soot smoke (`f/7.5`).
      * Seamless Windshield Fly-Through (`92..126`): Camera curves cleanly around the anti-glare nose and
        glides STRAIGHT THROUGH the center windshield corridor into the cabin!
      * Beat 1B (`126..234`): Locked in Heli-local space (zero motion-blur smear!) facing BOTH olive-tactical
        pilots, flashing crimson `ENG OUT`, crashing 3D `ENG 0%` needle & gloved collective slam (`f/7.5`).
      * Seamless Roof Rise (`234..290`): Camera glides smoothly UP above the cabin roof right as local-space
        X-ray sweeps back the dorsal fairing onto the 12 golden cam sprags directly above the pilots' helmets!
      * Beat 2 (`290..570`): Orbiting macro inspection of the 1:1 seized crimson turbine gear & 12 golden
        chamfered cam sprags unlocking (`f/7.8`).
  - ACT 2 (`571..960`, cut @ 571): Wide golden-hour aerial tracking arc of the full 11.5 m 1:1 H145 gliding
    past curtain-wall glass skyscrapers with 6 smooth 64-segment emerald upward airflow ribbons (`f/7.8`).
  - ACT 3 (`961..1290`, cut @ 961): Forced-perspective macro side-by-side: detailed botanical 3D maple seed
    (~2.6 m foreground-left) matched to full-scale 1:1 H145 (~17 m right mid-ground) (`f/7.8`).
  - ACT 4 (`1291..1450`, cut @ 1291): Intimate label-free `f/3.6` shallow-DOF bokeh close-up INSIDE the same
    descending 1:1 H145 cockpit as radar altimeter drops `128 -> 31 ft` and Pilot pulls collective UP!
  - ACT 5 (`1451..1800`, cut @ 1451, ZERO CUT BETWEEN FLARE & TOUCHDOWN!):
      * Continuous heroic low-angle exterior tracking beside the 18 m weathered rooftop helipad as the 1:1
        H145 flares nose-up `+22°` (`f/8.0`) and settles smoothly to exact `0.000 mm` flush skid touchdown (`f/7.5`)!

Pure-Python safe (zero `bpy` needed for `camera_state_at` & `project_ndc`).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Sequence

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import heli_contract as C  # noqa: E402

try:
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]
except ImportError:
    bpy = None  # type: ignore[assignment]
    Vector = None  # type: ignore[assignment]

RES_X: int = 1080
RES_Y: int = 1920
ASPECT: float = RES_X / float(RES_Y)  # 0.5625
SENSOR_WIDTH_MM: float = 36.0
SENSOR_H_EFF_MM: float = SENSOR_WIDTH_MM
SENSOR_W_EFF_MM: float = SENSOR_WIDTH_MM * ASPECT  # 20.25 mm

HARD_CUT_FRAMES: tuple[int, ...] = C.HARD_CUT_FRAMES
Vec3 = tuple[float, float, float]


def _sub3(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add3(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _dot3(a: Sequence[float], b: Sequence[float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross3(a: Sequence[float], b: Sequence[float]) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _len3(a: Sequence[float]) -> float:
    return math.sqrt(_dot3(a, a))


def _norm3(a: Sequence[float]) -> Vec3:
    L = _len3(a)
    if L < 1e-9:
        return (0.0, 1.0, 0.0)
    return (a[0] / L, a[1] / L, a[2] / L)


def _lerp3(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t,
    )


def _eval_piecewise_scalar(kfs: Sequence[tuple[float, float]], f: float) -> float:
    if f <= kfs[0][0]:
        return kfs[0][1]
    if f >= kfs[-1][0]:
        return kfs[-1][1]
    for (f0, v0), (f1, v1) in zip(kfs, kfs[1:]):
        if f <= f1:
            return C.lerp(v0, v1, C.smootherstep(f0, f1, f))
    return kfs[-1][1]


def _eval_piecewise_vec3(kfs: Sequence[tuple[float, Vec3]], f: float) -> Vec3:
    if f <= kfs[0][0]:
        return kfs[0][1]
    if f >= kfs[-1][0]:
        return kfs[-1][1]
    for (f0, v0), (f1, v1) in zip(kfs, kfs[1:]):
        if f <= f1:
            return _lerp3(v0, v1, C.smootherstep(f0, f1, f))
    return kfs[-1][1]


def project_ndc(
    pt_w: Sequence[float],
    cam_pos: Sequence[float],
    tgt_pos: Sequence[float],
    lens_mm: float,
) -> tuple[float, float, float]:
    """Project a 3D world point into 9:16 portrait NDC [-1, +1] matching Blender sensor_fit='AUTO'."""
    fwd = _norm3(_sub3(tgt_pos, cam_pos))
    right = _norm3(_cross3(fwd, (0.0, 0.0, 1.0)))
    up = _cross3(right, fwd)
    rel = _sub3(pt_w, cam_pos)
    z = _dot3(rel, fwd)
    x = _dot3(rel, right)
    y = _dot3(rel, up)
    if z <= 0.01:
        return (99.0, 99.0, z)
    ndc_x = (x / z) * (lens_mm / (0.5 * SENSOR_W_EFF_MM))
    ndc_y = (y / z) * (lens_mm / (0.5 * SENSOR_H_EFF_MM))
    return (ndc_x, ndc_y, z)


# ==============================================================================
# SUBTLE CINEMA CAMERA IMPULSE FX (BOUNDED CLEANLY INSIDE ACTS)
# ==============================================================================
def _motion_fx(f: float) -> tuple[Vec3, Vec3, float]:
    cx = cy = cz = 0.0
    tx = ty = tz = 0.0
    lens_d = 0.0

    # Beat 1A (`f=18..74`): Compressor-stall explosion camera punch!
    f_eng = float(C.EV["b1_engine_flameout"])
    if f_eng <= f <= f_eng + 56.0:
        dt = f - f_eng
        env = C.smoothstep(f_eng, f_eng + 2.0, f) * math.exp(-0.075 * dt) * (1.0 - C.smoothstep(f_eng + 40.0, f_eng + 56.0, f))
        cx += 0.095 * env * math.sin(dt * 2.1)
        cz += 0.080 * env * math.cos(dt * 2.4)
        lens_d += 0.60 * env

    # Beat 1B (`f=122..168`): Subtle enclosed-cockpit cabin vibration
    if 122.0 <= f <= 168.0:
        dt = f - 122.0
        env = C.smoothstep(122.0, 126.0, f) * (1.0 - C.smoothstep(154.0, 168.0, f))
        cx += 0.008 * env * math.sin(dt * 1.9)
        cz += 0.007 * env * math.cos(dt * 2.3)

    # Beat 2 (`f=345..382`): Seized turbine gear dead-stop micro-jolt
    f_sz = float(C.EV["b2_shaft_seize"])
    if f_sz <= f <= f_sz + 37.0:
        dt = f - f_sz
        env = C.smoothstep(f_sz, f_sz + 2.0, f) * math.exp(-0.12 * dt) * (1.0 - C.smoothstep(f_sz + 25.0, f_sz + 37.0, f))
        cx += -0.018 * env * math.sin(dt * 2.1)
        cz += 0.014 * env * math.cos(dt * 1.8)

    # Beat 5B (`f=1462..1524`): 30-foot flare air-wall shockwave punch
    f_fl = float(C.EV["b5_flare_bite"])
    if f_fl <= f <= f_fl + 62.0:
        dt = f - f_fl
        env = C.smoothstep(f_fl, f_fl + 4.0, f) * math.exp(-0.07 * dt) * (1.0 - C.smoothstep(f_fl + 44.0, f_fl + 62.0, f))
        cz += 0.065 * env * math.sin(dt * 1.2)
        lens_d += 0.45 * env

    # Beat 6 (`f=1685..1720`): Cushioned rooftop touchdown settle
    f_td = float(C.EV["b6_skid_touchdown"])
    if f_td <= f <= f_td + 35.0:
        dt = f - f_td
        env = C.smoothstep(f_td, f_td + 2.0, f) * math.exp(-0.14 * dt) * (1.0 - C.smoothstep(f_td + 24.0, f_td + 35.0, f))
        cz += -0.042 * env * math.sin(dt * 1.4)

    return (cx, cy, cz), (tx, ty, tz), lens_d


# ==============================================================================
# ACT 1 (`1..570`): CONTINUOUS HELI-LOCAL SINGLE-TAKE FLY-THROUGH!
#   Exterior Flaming H145 -> Through Center Windshield Into Pilots -> Up Through Roof Into X-Ray Clutch!
#   All waypoints are in `Heli_Root` LOCAL coordinates -> ZERO clipping, ZERO face motion-blur smear!
# ==============================================================================
_ACT1_LOCAL_CAM_KFS: list[tuple[float, Vec3]] = [
    # Beat 1A Exterior (3/4 front-starboard tracking: shows full H145 + flaming starboard turbine + pilots in glass!)
    (1.0, (5.20, -11.40, 2.35)),
    (55.0, (4.35, -10.50, 2.15)),
    (92.0, (3.15, -8.80, 1.85)),
    # Seamless Windshield Fly-Through Corridor (curves cleanly in front of nose -> center windshield!)
    (108.0, (0.75, -5.20, 1.46)),
    (124.0, (-0.06, -3.28, 1.38)),
    # Beat 1B Enclosed Cockpit (locked cleanly facing BOTH olive-tactical pilots + crashing ENG 0% needle!)
    (175.0, (0.04, -3.16, 1.35)),
    (234.0, (0.10, -3.12, 1.35)),
    # Seamless Roof Rise Out Into Dorsal X-Ray Transmission Bay (directly above pilots' helmets!)
    (262.0, (-0.85, -3.55, 2.45)),
    (295.0, (-1.65, -3.20, 3.05)),
    # Beat 2 Macro X-Ray Orbit on Seized Crimson Turbine + 12 Golden Cam Sprags!
    (415.0, (-0.55, -2.85, 2.96)),
    (570.0, (0.85, -2.75, 2.88)),
]
_ACT1_LOCAL_TGT_KFS: list[tuple[float, Vec3]] = [
    (1.0, (0.15, 0.25, 1.35)),
    (55.0, (0.20, 0.25, 1.38)),
    (92.0, (0.15, -0.35, 1.32)),
    (108.0, (0.04, -1.45, 1.20)),
    (124.0, (0.00, -1.62, 1.15)),
    (175.0, (0.03, -1.65, 1.13)),
    (234.0, (0.05, -1.65, 1.13)),
    (262.0, (0.04, -0.95, 1.65)),
    (295.0, (0.04, -0.20, 1.96)),
    (415.0, (0.04, -0.18, 1.96)),
    (570.0, (0.04, -0.15, 1.96)),
]
_ACT1_LENS_KFS: list[tuple[float, float]] = [
    (1.0, 26.0),
    (92.0, 27.5),
    (124.0, 22.8),
    (234.0, 23.8),
    (295.0, 31.0),
    (425.0, 33.5),
    (570.0, 35.0),
]

# ==============================================================================
# ACT 2 (`571..960`): WIDE GOLDEN-HOUR AUTOROTATION GLIDE (World Space)
# ==============================================================================
_B3_CAM_KFS: list[tuple[float, Vec3]] = [
    (571.0, (-4.2, -14.8, 41.5)),
    (765.0, (0.0, -14.6, 36.8)),
    (960.0, (4.2, -14.2, 32.0)),
]
_B3_TGT_KFS: list[tuple[float, Vec3]] = [
    (571.0, (-2.8, 3.0, 44.2)),
    (765.0, (-0.3, 1.0, 39.2)),
    (960.0, (2.2, -1.2, 34.2)),
]
_B3_LENS_KFS: list[tuple[float, float]] = [
    (571.0, 23.5),
    (765.0, 24.5),
    (960.0, 25.5),
]

# ==============================================================================
# ACT 3 (`961..1290`): FORCED-PERSPECTIVE MAPLE SEED (LEFT) VS 1:1 H145 (RIGHT)
# ==============================================================================
_B4_CAM_KFS: list[tuple[float, Vec3]] = [
    (961.0, (-0.45, -16.60, 35.80)),
    (1125.0, (-0.35, -16.80, 32.55)),
    (1290.0, (-0.25, -17.00, 29.35)),
]
_B4_TGT_KFS: list[tuple[float, Vec3]] = [
    (961.0, (-0.20, -11.50, 35.80)),
    (1125.0, (-0.15, -11.65, 32.55)),
    (1290.0, (-0.10, -11.80, 29.35)),
]
_B4_LENS_KFS: list[tuple[float, float]] = [
    (961.0, 22.8),
    (1125.0, 23.2),
    (1290.0, 23.8),
]

# ==============================================================================
# ACT 4 (`1291..1450`): INTIMATE LABEL-FREE f/3.6 BOKEH COCKPIT FLARE PULL (Heli-Local!)
# ==============================================================================
_B5A_LOCAL_CAM_KFS: list[tuple[float, Vec3]] = [
    (1291.0, (0.14, -3.22, 1.38)),
    (1370.0, (0.08, -3.14, 1.38)),
    (1450.0, (0.04, -3.08, 1.39)),
]
_B5A_LOCAL_TGT_KFS: list[tuple[float, Vec3]] = [
    (1291.0, (0.06, -1.60, 1.18)),
    (1370.0, (0.04, -1.60, 1.18)),
    (1450.0, (0.02, -1.60, 1.17)),
]
_B5A_LENS_KFS: list[tuple[float, float]] = [
    (1291.0, 22.6),
    (1370.0, 23.2),
    (1450.0, 23.8),
]

# ==============================================================================
# ACT 5 (`1451..1800`): ONE CONTINUOUS HEROIC FLARE-TO-TOUCHDOWN ARC (World Space!)
#   Zero cut between Beat 5B 30-Ft Flare & Beat 6 Flush Rooftop Landing!
# ==============================================================================
_ACT5_CAM_KFS: list[tuple[float, Vec3]] = [
    (1451.0, (-5.8, -17.8, 20.6)),
    (1525.0, (-3.6, -17.0, 20.4)),
    (1585.0, (-1.6, -16.4, 20.6)),
    (1685.0, (1.4, -15.6, 20.8)),
    (1800.0, (3.8, -15.0, 20.6)),
]
_ACT5_TGT_KFS: list[tuple[float, Vec3]] = [
    (1451.0, (-2.6, 1.6, 23.2)),
    (1525.0, (-1.1, 0.8, 21.8)),
    (1585.0, (-0.2, 0.2, 20.8)),
    (1685.0, (0.0, 0.0, 19.4)),
    (1800.0, (0.0, 0.0, 19.3)),
]
_ACT5_LENS_KFS: list[tuple[float, float]] = [
    (1451.0, 24.0),
    (1580.0, 24.8),
    (1685.0, 25.4),
    (1800.0, 26.0),
]


def _fstop_at(f: float) -> float:
    """f/7.5..f/8.0 on all labeled / wide shots; creamy f/3.6 bokeh exclusively on label-free Beat 5A!"""
    if f <= 240.0:
        return 7.5
    if f <= 960.0:
        return 7.8
    if f <= 1290.0:
        return 7.8
    if f <= float(C.B5_COCKPIT_END):
        return 3.6
    if f <= 1580.0:
        return 8.0
    return 7.5


def camera_state_at(f: float, include_motion_fx: bool = True) -> dict[str, Any]:
    """Evaluate exact world-space camera state at frame `f` (1..1800)."""
    f = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    if f <= 570.0:
        cp_loc = _eval_piecewise_vec3(_ACT1_LOCAL_CAM_KFS, f)
        tp_loc = _eval_piecewise_vec3(_ACT1_LOCAL_TGT_KFS, f)
        cp = C.heli_local_to_world(cp_loc, f)
        tp = C.heli_local_to_world(tp_loc, f)
        ln = _eval_piecewise_scalar(_ACT1_LENS_KFS, f)
    elif f <= 960.0:
        cp = _eval_piecewise_vec3(_B3_CAM_KFS, f)
        tp = _eval_piecewise_vec3(_B3_TGT_KFS, f)
        ln = _eval_piecewise_scalar(_B3_LENS_KFS, f)
    elif f <= 1290.0:
        cp = _eval_piecewise_vec3(_B4_CAM_KFS, f)
        tp = _eval_piecewise_vec3(_B4_TGT_KFS, f)
        ln = _eval_piecewise_scalar(_B4_LENS_KFS, f)
    elif f <= float(C.B5_COCKPIT_END):
        cp_loc = _eval_piecewise_vec3(_B5A_LOCAL_CAM_KFS, f)
        tp_loc = _eval_piecewise_vec3(_B5A_LOCAL_TGT_KFS, f)
        cp = C.heli_local_to_world(cp_loc, f)
        tp = C.heli_local_to_world(tp_loc, f)
        ln = _eval_piecewise_scalar(_B5A_LENS_KFS, f)
    else:
        cp = _eval_piecewise_vec3(_ACT5_CAM_KFS, f)
        tp = _eval_piecewise_vec3(_ACT5_TGT_KFS, f)
        ln = _eval_piecewise_scalar(_ACT5_LENS_KFS, f)

    if include_motion_fx:
        dc, dt, dl = _motion_fx(f)
        cp = _add3(cp, dc)
        tp = _add3(tp, dt)
        ln = max(16.0, ln + dl)

    fdist = max(0.55, _len3(_sub3(tp, cp)))
    return {
        "cam_pos": cp,
        "tgt_pos": tp,
        "lens_mm": ln,
        "focus_dist": fdist,
        "fstop": _fstop_at(f),
    }


def _mark_hard_cut_fcurves(obj: Any, cut_frames: Sequence[int]) -> None:
    ad = getattr(obj, "animation_data", None)
    if not ad or not ad.action:
        return
    pre_cuts = {int(c) - 1 for c in cut_frames}
    for fc in C.iter_action_fcurves(ad.action):
        for kp in fc.keyframe_points:
            if int(round(kp.co.x)) in pre_cuts:
                kp.interpolation = "CONSTANT"
            else:
                kp.interpolation = "LINEAR"


def build_camera(col: Any, total_frames: int = C.TOTAL_FRAMES) -> dict[str, Any]:
    """Create & keyframe the V3 Unified 1:1 Seamless Fly-Through Cinema Camera + exact DOF focus rig."""
    if bpy is None:
        raise RuntimeError("build_camera() requires Blender bpy.")

    cam_data = bpy.data.cameras.new("CinemaCam_Heli_Data")
    cam_data.sensor_fit = "AUTO"
    cam_data.sensor_width = SENSOR_WIDTH_MM
    cam_data.clip_start = 0.08
    cam_data.clip_end = 900.0
    cam_data.dof.use_dof = True

    cam_obj = bpy.data.objects.new("CinemaCam_Heli", cam_data)
    col.objects.link(cam_obj)

    tgt_obj = bpy.data.objects.new("CinemaCam_Heli_Target", None)
    tgt_obj.empty_display_type = "PLAIN_AXES"
    tgt_obj.empty_display_size = 0.40
    col.objects.link(tgt_obj)

    trk = cam_obj.constraints.new("TRACK_TO")
    trk.target = tgt_obj
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Dense keyframe schedule + exact pre-cut/cut frame pairs + dense fly-through corridor (step=1)!
    kfs: set[int] = set(range(1, total_frames + 1, 3)) | {1, total_frames}
    kfs.update(range(88, 134))   # Windshield fly-through corridor @ 60fps precision
    kfs.update(range(230, 300))  # Cabin roof rise into X-ray transmission @ 60fps precision
    for cf in C.HARD_CUT_FRAMES:
        for df in (-2, -1, 0, 1):
            ff = cf + df
            if 1 <= ff <= total_frames:
                kfs.add(ff)
    for ev_f in C.EV.values():
        for ff in range(max(1, ev_f - 2), min(total_frames, ev_f + 46) + 1, 2):
            kfs.add(ff)

    for f in sorted(kfs):
        st = camera_state_at(float(f), include_motion_fx=True)
        cam_obj.location = Vector(st["cam_pos"])
        cam_obj.keyframe_insert("location", frame=f)
        tgt_obj.location = Vector(st["tgt_pos"])
        tgt_obj.keyframe_insert("location", frame=f)

        cam_data.lens = float(st["lens_mm"])
        cam_data.keyframe_insert("lens", frame=f)
        cam_data.dof.focus_distance = float(st["focus_dist"])
        cam_data.dof.keyframe_insert("focus_distance", frame=f)
        cam_data.dof.aperture_fstop = float(st["fstop"])
        cam_data.dof.keyframe_insert("aperture_fstop", frame=f)

    _mark_hard_cut_fcurves(cam_obj, C.HARD_CUT_FRAMES)
    _mark_hard_cut_fcurves(tgt_obj, C.HARD_CUT_FRAMES)
    _mark_hard_cut_fcurves(cam_data, C.HARD_CUT_FRAMES)

    return {"camera": cam_obj, "target": tgt_obj, "data": cam_data}
