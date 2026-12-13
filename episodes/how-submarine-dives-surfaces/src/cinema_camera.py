"""cinema_camera.py — 9:16 Ocean-to-Abyss Cinema Camera Baker (`how-submarine-dives-surfaces`, <= 210 lines)."""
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

import studio_animation as SA  # noqa: E402
import studio_compositor as SC  # noqa: E402
import sub_contract as C  # noqa: E402

# Subtle hydrodynamic tremor on diving klaxon, vent eruption, vent slam, 4,500 PSI air blow & ocean breach
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("dive_klaxon", C.EV["dive_klaxon"], 20, 0.045, 0.28),
    ("top_vents_open", C.EV["top_vents_open"], 26, 0.065, 0.24),
    ("air_eruption", C.EV["air_eruption"], 48, 0.085, 0.22),
    ("seawater_flood", C.EV["seawater_flood"], 44, 0.075, 0.20),
    ("top_vents_slam", C.EV["top_vents_slam"], 22, 0.140, 0.34),
    ("air_blow_blast", C.EV["air_blow_blast"], 68, 0.240, 0.28),
    ("buoyant_surge", C.EV["buoyant_surge"], 42, 0.120, 0.20),
    ("surface_breach", C.EV["surface_breach"], 64, 0.380, 0.24),
    ("breach_splashdown", C.EV["breach_splashdown"], 48, 0.310, 0.20),
)

# 1-frame dense sampling windows around mechanical snaps, air-blow blast, hard cut & surface breach
IMPACT_DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (C.EV["cutaway_open_1"] - 2, C.EV["cutaway_open_1"] + 10),
    (C.EV["top_vents_open"] - 2, C.EV["top_vents_open"] + 18),
    (C.EV["air_eruption"] - 2, C.EV["air_eruption"] + 24),
    (C.EV["seawater_flood"] - 2, C.EV["seawater_flood"] + 20),
    (C.EV["top_vents_slam"] - 2, C.EV["top_vents_slam"] + 20),
    (C.EV["air_blow_blast"] - 4, C.EV["air_blow_blast"] + 60),
    (C.EV["cutaway_close_2"] - 2, C.EV["cutaway_close_2"] + 16),
    (C.EV["surface_breach"] - 4, C.EV["surface_breach"] + 64),
    (C.EV["breach_splashdown"] - 2, C.EV["breach_splashdown"] + 46),
)


def _lerp3(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (C.lerp(a[0], b[0], t), C.lerp(a[1], b[1], t), C.lerp(a[2], b[2], t))


def effective_camera_pose_at(f: float) -> dict[str, Any]:
    """9:16 cinema pose driven by `sub_contract.camera_pose_at` with pitch-aware B3 bow tracking & sharp f-stops."""
    ff = C.clamp(float(f), 1.0, float(C.TOTAL_FRAMES))
    base = C.camera_pose_at(ff)
    loc = (float(base["loc"][0]), float(base["loc"][1]), float(base["loc"][2]))
    tgt = (float(base["tgt"][0]), float(base["tgt"][1]), float(base["tgt"][2]))
    lens = float(base["lens"])
    fstop = max(4.0, float(base["fstop"]))
    roll = float(base["roll_deg"])

    # Gentle lens breathing during cutaway so top vents, brass air flasks, pressure hull & keel grates all read clearly
    cut_w = C.cutaway_open(ff)
    if ff <= 1756.0 and cut_w > 1e-4:
        lens = C.lerp(lens, max(22.0, lens * 0.94), cut_w)

    # Smooth tracking lock onto pitched forward bow & diving planes across B3 (f=1009..1482)
    # Bridges f=1008->1009 & f=1482->1483 cleanly so both MBT cutaway and bow diving planes stay inside |NDC X| <= 0.86
    if 960.0 <= ff <= 1530.0:
        w_in = C.smoothstep(960.0, 1045.0, ff)
        w_out = 1.0 - C.smoothstep(1445.0, 1530.0, ff)
        w_b3 = w_in * w_out
        w_bridge = C.clamp(
            math.exp(-((ff - 1008.5) / 26.0) ** 2) + math.exp(-((ff - 1482.5) / 26.0) ** 2),
            0.0,
            1.0,
        )
        spose = C.sub_pose(ff)
        sx, _, sz = spose["loc"]
        cp, sp = math.cos(spose["pitch_rad"]), math.sin(spose["pitch_rad"])
        if w_b3 > 1e-4:
            u_dp = C.smoothstep(1250.0, 1315.0, ff)
            sail_x = sx + 15.0 * cp - 6.0 * sp
            sail_z = sz + 15.0 * sp + 6.0 * cp
            sail_tgt = (sail_x, 0.0, sail_z - 0.3)
            sail_loc = (sail_x + 16.5, -41.5, max(2.2, sail_z + 4.8))
            bow_x = sx + 28.0 * cp - 1.5 * sp
            bow_z = sz + 28.0 * sp + 1.5 * cp
            bow_tgt = (bow_x, 0.0, bow_z - 0.6)
            bow_loc = (bow_x + 23.0, -51.5, bow_z + 8.5)
            b3_loc = _lerp3(sail_loc, bow_loc, u_dp)
            b3_tgt = _lerp3(sail_tgt, bow_tgt, u_dp)
            b3_lens = C.lerp(34.5, 27.5, u_dp)
            loc = _lerp3(loc, b3_loc, w_b3)
            tgt = _lerp3(tgt, b3_tgt, w_b3)
            lens = C.lerp(lens, b3_lens, w_b3)
        if w_bridge > 1e-4:
            br_x = sx + 12.5 * cp
            br_z = sz + 12.5 * sp
            br_tgt = (br_x, 0.0, br_z + 0.2)
            br_loc = (br_x + 16.0, -86.0, br_z + 4.0)
            loc = _lerp3(loc, br_loc, w_bridge)
            tgt = _lerp3(tgt, br_tgt, w_bridge)
            lens = C.lerp(lens, 22.0, w_bridge)

    # Breach framing lift so ascending hull & spray crown stay cleanly above subtitle band (f/7.6 crisp foreground sea)
    if ff >= 1757.0:
        spose = C.sub_pose(ff)
        a0, a1 = C.hero_aabb_at(ff)
        cx, cz = 0.5 * (a0[0] + a1[0]), 0.5 * (a0[2] + a1[2])
        u_br = C.smoothstep(1757.0, 1865.0, ff)
        tgt = (C.lerp(tgt[0], cx, 0.65), 0.0, C.lerp(cz - 2.2, cz - 1.2, u_br))
        fstop = max(7.6, fstop)

    return {
        "subshot": base["subshot"],
        "loc": loc,
        "tgt": tgt,
        "lens": lens,
        "fstop": fstop,
        "roll_deg": roll,
    }


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Decaying 3-axis subsea/breach camera shake offset (strictly zero on endpoints and hard cut `f=1756`)."""
    return SA.impact_shake_offset(
        f,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.42,
        decay_k=2.5,
    )


def collect_camera_keyframes() -> list[int]:
    """Adaptive camera keyframes (`step=4` smooth + exact `f=1756->1757` hard cut + 1f impact windows)."""
    return SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=4,
        dense_windows=IMPACT_DENSE_WINDOWS,
    )


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Apply smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted F-curves; `CONSTANT` on hard cuts."""
    fcurve_count = bezier_keys = cut_keys = 0
    for block in blocks:
        ad = getattr(block, "animation_data", None)
        if ad is None or ad.action is None:
            continue
        fcurves = SA.iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
        fcurve_count += len(fcurves)
        for fc in fcurves:
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) in cut_frames:
                    kp.interpolation = "CONSTANT"
                    cut_keys += 1
                else:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_cinema_camera(col: Any) -> Any:
    """Create & bake 9:16 `Cinema_Camera` (6-blade bokeh, motion blur 0.45, subsea/breach shake, CONSTANT cut)."""
    import bpy  # type: ignore[import-not-found]

    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.10
    cam_data.clip_end = 3500.0
    SC.configure_cinema_dof(cam_data, focus_distance=38.0, fstop=4.5, blades=6, ratio=1.05, rotation_rad=0.26)

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)
    scene = getattr(bpy.context, "scene", None)
    if scene is not None:
        scene.camera = cam_obj
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = 0.45

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}
    prev_euler: tuple[float, float, float] | None = None

    for fi in keyframes:
        if (fi - 1) in cut_set:
            prev_euler = None
        pose = effective_camera_pose_at(float(fi))
        loc, tgt = pose["loc"], pose["tgt"]
        sx, sy, sz = shake_offset_at(float(fi))
        shaken_loc = (loc[0] + sx, loc[1] + sy, loc[2] + sz)

        prev_euler = SA.orient_camera_look_at(
            cam_obj, shaken_loc, tgt, roll_deg=pose["roll_deg"], prev_euler=prev_euler,
        )
        cam_data.lens = pose["lens"]
        focus_tgt = tgt
        if fi >= 1757:
            sp_b = C.sub_pose(float(fi))
            focus_tgt = (float(sp_b["loc"][0]), -3.0, max(0.0, float(sp_b["loc"][2]) * 0.55))
        cam_data.dof.focus_distance = max(2.0, math.dist(shaken_loc, focus_tgt))
        cam_data.dof.aperture_fstop = 7.6 if fi >= 1757 else pose["fstop"]

        cam_obj.keyframe_insert("location", frame=fi)
        cam_obj.keyframe_insert("rotation_euler", frame=fi)
        cam_data.keyframe_insert("lens", frame=fi)
        cam_data.dof.keyframe_insert("focus_distance", frame=fi)
        cam_data.dof.keyframe_insert("aperture_fstop", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys on {sorted(cut_set)}).",
        flush=True,
    )
    return cam_obj
