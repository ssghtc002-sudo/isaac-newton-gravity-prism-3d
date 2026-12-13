"""cinema_camera.py — 9:16 Cinema Camera Baker (`how-fighter-jet-launches-ship`, Blender 5.3.0, <= 200 lines).

Driven by `catapult_contract.camera_pose_at(f)` with smooth hero-tracking alignment for the
below-deck rocketing pistons (`f=1178..1390`), 165-mph flight-deck blast (`f=1391..1810`),
and bow water-brake -> skyward F/A-18E climb (`f=1811..2040`). Pure-Python pose/shake API
is importable without `bpy` for `verify_framing.py`.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_REPO_SRC = _EP_SRC.parents[2] / "src"
for _p in (_EP_SRC, _REPO_SRC, Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import catapult_contract as C  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402

# Tactile carrier-deck camera recoil & afterburner shudder windows (zero on endpoints & hard cuts)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("shuttle_lock", C.EV["shuttle_lock"], 18, 0.008, 0.34),
    ("holdback_pin", C.EV["holdback_pin"], 14, 0.006, 0.32),
    ("jbd_locked", C.EV["jbd_locked"], 16, 0.009, 0.28),
    ("afterburner_ignite", C.EV["afterburner_ignite"], 118, 0.018, 0.38),
    ("holdback_pop", C.EV["holdback_pop"], 13, 0.022, 0.36),
    ("catapult_blast", C.EV["deck_emerge"] + 2, 412, 0.016, 0.33),
    ("water_brake_hit", C.EV["water_brake_hit"], 34, 0.024, 0.35),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["shuttle_lock"] - 2, C.EV["shuttle_lock"] + 20),
    (C.EV["afterburner_ignite"] - 2, C.EV["deck_shake_peak"] + 26),
    (C.EV["holdback_pop"] - 2, C.EV["holdback_pop"] + 30),
    (C.EV["water_brake_hit"] - 2, C.EV["shuttle_stop"] + 24),
)


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def effective_camera_pose(f: float) -> dict[str, Any]:
    """Return 9:16 cinema camera pose driven by `C.camera_pose_at(f)` with hero-lock tracking."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    base = C.camera_pose_at(ff)
    loc = tuple(float(v) for v in base["loc"])
    tgt = tuple(float(v) for v in base["tgt"])
    lens = float(base["lens"])
    fstop = float(base["fstop"])
    roll = float(base["roll_deg"])

    if ff <= 380.0:
        # Keep nose wheels, launch bar, deck shuttle, holdback bar & stencil cleanly inside 8-corner safe band
        u = C.smoothstep(110.0, 297.0, ff)
        loc = (loc[0] + 0.55 * u, min(loc[1], C.lerp(loc[1], -4.15, u)), loc[2] + 0.18 * u)
        tgt = (C.lerp(tgt[0], 0.06, u), 0.0, C.lerp(tgt[2], 0.40, u))
        lens = C.lerp(min(lens, 38.0), 33.0, u)
        fstop = 3.2
    elif ff <= 785.0:
        # Dramatic 3/4 aft-starboard clearing JBD top edge & framing full aft fuselage, twin tails & twin nozzles cleanly
        u_jbd = 1.0 - C.smoothstep(695.0, 775.0, ff)
        u_ab = C.smoothstep(520.0, 680.0, ff)
        jbd_loc = (C.lerp(-22.20, -22.80, u_ab), C.lerp(-13.80, -13.40, u_ab), 3.15)
        loc = _lerp3(loc, jbd_loc, u_jbd)
        tgt = _lerp3(tgt, (-13.60, 0.0, 1.92), u_jbd)
        lens = C.lerp(min(lens, 38.0), 21.5, u_jbd)
        fstop = C.lerp(5.4, 2.9, u_jbd)
    elif ff <= 1390.0:
        # Below-deck C-13 cutaway (f=0960 locked) -> steady snap-hold plateau @ f=1187..1195 (ZERO pan smear on plaque!) -> piston chase
        sx = C.shuttle_x(ff)
        u_dive = C.smoothstep(782.0, 848.0, ff)
        u_snap = C.smoothstep(1177.0, 1187.0, ff)
        u_chase = C.smoothstep(1196.0, 1236.0, ff)
        dive_loc = (C.lerp(loc[0], 1.15, u_dive), C.lerp(loc[1], -3.95, u_dive), C.lerp(loc[2], 0.08, u_dive))
        dive_tgt = (C.lerp(tgt[0], -0.35, u_dive), 0.0, C.lerp(tgt[2], -0.62, u_dive))
        snap_loc, snap_tgt = (1.62, -4.08, 0.07), (0.22, 0.0, -0.62)
        track_loc, track_tgt = (sx + 1.12, -4.15, 0.06), (sx - 0.18, 0.0, -0.64)
        hold_loc = _lerp3(dive_loc, snap_loc, u_snap)
        hold_tgt = _lerp3(dive_tgt, snap_tgt, u_snap)
        loc = _lerp3(hold_loc, track_loc, u_chase)
        tgt = _lerp3(hold_tgt, track_tgt, u_chase)
        lens = C.lerp(C.lerp(C.lerp(38.0, 36.5, u_dive), 35.4, u_snap), 35.0, u_chase)
        fstop = C.lerp(5.6, 6.2, u_snap * (1.0 - u_chase))
    elif ff <= 1810.0:
        # Low-angle dramatic front-3/4 deck-chase (0 -> 165 mph): looming jet fills NDC Y=-0.16..+0.34 inside |NDC X|<=0.85
        jp = C.jet_pose(ff)["loc"]
        jx = float(jp[0])
        loc = (jx + 17.2, -9.2, 1.44)
        tgt = (jx - 0.15, 0.0, 1.28)
        lens = 19.6
        fstop = 2.9
    else:
        # Clean 3/4 bow water-brake cutaway inside bay (X=87.95, Y=-4.05, Z=+0.05 -> machined ribs + glowing hydraulic bore + chrome lance)
        jp = C.jet_pose(ff)["loc"]
        jx, jz = float(jp[0]), float(jp[2])
        wb_loc = (87.95, -4.05, 0.05)
        wb_tgt = (89.80, 0.0, -0.60)
        u_climb = C.smoothstep(1955.0, 2040.0, ff)
        sky_loc = (91.50 + 0.55 * max(0.0, jx - 98.0), -27.5, 4.60 + 0.22 * jz)
        sky_tgt = (C.lerp(jx - 1.40, jx + 0.10, u_climb), 0.0, C.lerp(jz + 1.25, jz + 1.85, u_climb))
        u_pan = C.smoothstep(1892.0, 1924.0, ff)
        loc = _lerp3(wb_loc, sky_loc, u_pan)
        tgt = _lerp3(wb_tgt, sky_tgt, u_pan)
        lens = C.lerp(21.6, 24.0, u_pan)
        fstop = C.lerp(5.4, 3.0, u_pan)

    return {
        "subshot": str(base["subshot"]),
        "loc": loc,
        "tgt": tgt,
        "lens": lens,
        "fstop": fstop,
        "roll_deg": roll,
    }


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis carrier recoil/afterburner shake (zero on endpoints & hard cuts)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.026,
        decay_k=2.6,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive camera keyframes (`step=3` + cuts + 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Slotted Action F-curves; `CONSTANT` on hard cuts."""
    n_fc = n_bez = n_cut = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        n_fc += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    n_cut += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    n_bez += 1
            if hasattr(fc, "update"):
                fc.update()
    return n_fc, n_bez, n_cut


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 `Cinema_Camera` with 6-blade DoF, motion blur (`0.38`) & `CONSTANT` cuts."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 1800.0
    SC.configure_cinema_dof(cam_data, focus_distance=4.0, fstop=4.8, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.38

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = effective_camera_pose(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken = (loc[0] + sx, loc[1] + sy, loc[2] + sz)
        prev_euler = SA.orient_camera_look_at(cam_obj, shaken, tgt, roll_deg=pose["roll_deg"], prev_euler=prev_euler)
        cam_data.lens = float(pose["lens"])
        f_dist = math.dist(shaken, tgt)
        if 1185 <= fi <= 1198:
            u_f = C.smoothstep(1185.0, 1188.0, float(fi)) * (1.0 - C.smoothstep(1195.0, 1198.0, float(fi)))
            f_dist = C.lerp(f_dist, math.dist(shaken, (-0.35, 0.05, -0.04)), u_f)
        cam_data.dof.focus_distance = max(0.25, f_dist)
        cam_data.dof.aperture_fstop = float(pose["fstop"])
        for owner, prop in (
            (cam_obj, "location"),
            (cam_obj, "rotation_euler"),
            (cam_data, "lens"),
            (cam_data.dof, "focus_distance"),
            (cam_data.dof, "aperture_fstop"),
        ):
            owner.keyframe_insert(prop, frame=fi)

    n_fc, n_bez, n_cut = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cut} CONSTANT cut keys on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
