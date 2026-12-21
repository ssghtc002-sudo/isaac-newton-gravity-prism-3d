"""cinema_camera.py — 9:16 Continuous Cinema Camera for S3-11 `how-many-toilet-paper-rolls-stop-bullet` (<= 160 lines)."""
from __future__ import annotations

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
import tp_contract as C  # noqa: E402

# Subtle tactile impact recoil impulses on both .50 AE firings & Roll #1 impacts (strictly zero at cuts/ortho holds)
SHAKE_WINDOWS: tuple[tuple[str, int, int, float, float], ...] = (
    ("shot1_fire", C.EV["shot1_fire"], 14, 0.0032, 0.34),
    ("shot1_impact", C.EV["shot1_impact"], 16, 0.0030, 0.32),
    ("shot2_fire", C.EV["shot2_fire"], 14, 0.0032, 0.34),
    ("shot2_impact", C.EV["shot2_impact"], 14, 0.0028, 0.32),
)

DENSE_WINDOWS: tuple[tuple[int, int], ...] = (
    (max(1, C.EV["shot1_fire"] - 2), C.EV["shot1_fire"] + 16),
    (C.EV["shot1_impact"] - 2, C.EV["shot1_impact"] + 18),
    (C.EV["lane1_stop_16"] - 6, C.EV["lane1_stop_16"] + 16),
    (C.EV["shot2_fire"] - 1, C.EV["shot2_fire"] + 16),
    (C.EV["shot2_impact"] - 2, C.EV["shot2_impact"] + 16),
    (1192, 1227),
    (C.EV["lane2_stop_26"] - 6, C.EV["lane2_stop_26"] + 16),
    (1344, 1350),
)


def shake_offset_at(f: float) -> tuple[float, float, float]:
    """Return decaying 3-axis recoil micro-shake at frame `f` (strictly zero on ortho caliper shots & cuts)."""
    ff = float(f)
    if ff <= 1.0 or ff >= float(C.TOTAL_FRAMES) or (399.0 <= ff <= 894.0) or (1228.0 <= ff <= 1345.0):
        return (0.0, 0.0, 0.0)
    return SA.impact_shake_offset(
        ff,
        SHAKE_WINDOWS,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        total_frames=C.TOTAL_FRAMES,
        max_amp_m=0.0038,
        decay_k=2.9,
    )


def collect_camera_keyframes() -> list[int]:
    """Return sorted adaptive keyframes (`step=3` + 1f cut brackets + impact/stop dense windows)."""
    base = SA.collect_adaptive_keyframes(
        total_frames=C.TOTAL_FRAMES,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        base_step=3,
        dense_windows=DENSE_WINDOWS,
    )
    return sorted(set(base) | {int(f) for f in C.QA_HERO_FRAMES})


def _pose_tuple_at(f: float) -> tuple[Any, ...]:
    """Adapt `tp_contract.camera_pose_at` + `focus_distance_at` for `studio_animation.bake_camera_track`."""
    pose = C.camera_pose_at(float(f))
    loc, tgt = pose["loc"], pose["tgt"]
    fdist = C.focus_distance_at(float(f), loc, tgt)
    return (loc, tgt, float(pose["lens"]), float(pose["fstop"]), float(fdist), float(pose["roll_deg"]))


def _apply_fcurve_interp(blocks: tuple[Any, ...], cut_frames: set[int]) -> tuple[int, int, int]:
    """Enforce smooth `BEZIER` (`AUTO_CLAMPED`) across Blender 5.3 Slotted Actions & `CONSTANT` on hard cuts."""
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
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
                    bezier_keys += 1
            if hasattr(fc, "update"):
                fc.update()
    return fcurve_count, bezier_keys, cut_keys


def build_camera(scene: Any) -> tuple[Any, Any]:
    """Create & bake 9:16 `Cinema_Camera` + `Cinema_Camera_Target` (6-blade bokeh, keyframed shutter, CONSTANT cuts)."""
    import bpy  # type: ignore[import-not-found]
    from mathutils import Vector  # type: ignore[import-not-found]

    col = scene.collection
    cam_data = bpy.data.cameras.new("Cinema_Camera")
    cam_data.sensor_fit = "AUTO"  # 9:16 (1080x1920): 36.0mm vertical, 20.25mm horizontal
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 180.0
    SC.configure_cinema_dof(
        cam_data,
        focus_distance=1.22,
        fstop=4.0,
        blades=6,
        ratio=1.04,
        rotation_rad=0.22,
    )

    cam_obj = bpy.data.objects.new("Cinema_Camera", cam_data)
    col.objects.link(cam_obj)

    tgt_obj = bpy.data.objects.new("Cinema_Camera_Target", None)
    tgt_obj.empty_display_type = "PLAIN_AXES"
    tgt_obj.empty_display_size = 0.03
    tgt_obj.hide_render = True
    tgt_obj.hide_viewport = True
    col.objects.link(tgt_obj)

    scene.camera = cam_obj
    scene.render.use_motion_blur = True
    shutter_keys = ((1, 0.50), (1137, 0.50), (1138, 0.12), (1227, 0.12), (1228, 0.38), (C.TOTAL_FRAMES, 0.38))
    for fr, sh_val in shutter_keys:
        scene.render.motion_blur_shutter = float(sh_val)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT")

    keyframes = collect_camera_keyframes()
    cut_set = {int(fc) for fc in C.HARD_CUT_PRE_FRAMES}

    SA.bake_camera_track(
        cam_obj,
        pose_fn=_pose_tuple_at,
        keyframes=keyframes,
        hard_cut_pre_frames=C.HARD_CUT_PRE_FRAMES,
        shake_fn=shake_offset_at,
    )
    for fi in keyframes:
        tgt = C.camera_pose_at(float(fi))["tgt"]
        tgt_obj.location = Vector((float(tgt[0]), float(tgt[1]), float(tgt[2])))
        tgt_obj.keyframe_insert("location", frame=fi)

    n_fc, n_bez, n_cuts = _apply_fcurve_interp((cam_obj, cam_data, tgt_obj), cut_set)
    print(
        f"[Cinema_Camera] Baked {len(keyframes)} keyframes across {n_fc} Slotted F-curves "
        f"({n_bez} BEZIER, {n_cuts} CONSTANT cut keys; shutter 0.50/0.12/0.38).",
        flush=True,
    )
    return cam_obj, tgt_obj
