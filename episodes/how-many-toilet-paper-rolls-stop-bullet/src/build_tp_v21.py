"""build_tp_v21.py — Master Blender 5.3.0 Assembler for S3-11 V21 Bathroom Comedy Master (<= 180 lines)."""
from __future__ import annotations

import argparse, math, os, sys, time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.025, loc
    obj.hide_render = obj.hide_viewport = True; col.objects.link(obj); return obj


def _v21_shake_offset(f: float, ev: dict[str, int], tf: int, cuts: set[int]) -> tuple[float, float, float]:
    """Subtle damped impact shake on Shot 1, Roll Shred, Head Pierce & Shot 2; 0 at cuts/macro/cutaway/end."""
    fi = int(round(f))
    if f <= 1.0 or fi >= tf or fi in cuts or (646 <= fi <= 1004):
        return (0.0, 0.0, 0.0)
    ff = float(f); sx = sy = sz = 0.0
    for f0, dur, amp in (
        (float(ev.get("shot1_fire", 2)), 10.0, 0.72),
        (float(ev.get("single_roll_hit", 168)), 8.0, 0.55),
        (float(ev.get("head_entry", 220)), 10.0, 0.75),
        (float(ev.get("shot2_fire", 610)), 10.0, 0.70),
    ):
        if f0 <= ff <= f0 + dur:
            dt = ff - f0; u = dt / dur; env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0016 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0007 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0020 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _build_v21_camera(scene: Any, col: Any, C: Any) -> Any:
    """Create and bake 6-blade `Camera_V21` across 1..1440 with CONSTANT cuts & per-window shutter control."""
    cam_data = bpy.data.cameras.new("Camera_V21")
    cam_data.sensor_fit, cam_data.sensor_width, cam_data.sensor_height = "AUTO", 36.0, 36.0
    cam_data.clip_start, cam_data.clip_end = 0.003, 150.0
    studio_compositor.configure_cinema_dof(
        cam_data, focus_distance=float(C.dof_dist_at(1.0)), fstop=float(C.dof_fstop_at(1.0)),
        blades=6, ratio=1.04, rotation_rad=0.22,
    )
    cam_obj = bpy.data.objects.new("Camera_V21", cam_data); col.objects.link(cam_obj); scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.32

    tf, ev = int(C.TOTAL_FRAMES), dict(C.EV)
    for fr, sh in (
        (1, 0.32), (14, 0.32), (15, 0.16), (47, 0.16), (48, 0.34), (155, 0.34), (156, 0.02), (198, 0.02),
        (199, 0.34), (247, 0.34), (248, 0.14), (262, 0.14), (263, 0.34), (335, 0.34), (336, 0.08), (375, 0.08), (376, 0.24), (415, 0.24), (416, 0.08), (435, 0.08),
        (436, 0.34), (467, 0.34), (468, 0.16), (598, 0.16), (599, 0.34), (609, 0.34), (610, 0.18), (618, 0.18),
        (619, 0.18), (645, 0.18), (646, 0.34), (875, 0.34), (876, 0.02), (1004, 0.02), (1005, 0.34), (tf, 0.34),
    ):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = tuple(int(x) for x in C.HARD_CUT_PRE_FRAMES); cuts_set = set(cuts_tuple)

    def _pose_at(f: float) -> tuple[Any, Any, float, float, float, float]:
        p = C.camera_pose_at(f)
        return (p["loc"], p["tgt"], float(p["lens_mm"]), float(C.dof_fstop_at(f)), float(C.dof_dist_at(f)), float(p.get("roll_deg", 0.0)))

    dense_windows = ((1, 48), (78, 106), (156, 265), (336, 437), (603, 646), (875, 1005), (1004, 1085), (1204, 1270))
    kfs = SA.collect_adaptive_keyframes(total_frames=tf, hard_cut_pre_frames=cuts_tuple, base_step=3, dense_windows=dense_windows)
    SA.bake_camera_track(cam_obj, _pose_at, kfs, hard_cut_pre_frames=cuts_tuple,
                         shake_fn=lambda fr: _v21_shake_offset(fr, ev, tf, cuts_set))
    SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="BEZIER", handle_type="AUTO_CLAMPED")
    if cuts_tuple:
        SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=cuts_tuple)
    return cam_obj


def build_scene(samples: int = 16, scale_pct: int = 100, use_8bit: bool = True, out_blend: str = "") -> dict[str, Any]:
    """Assemble S3-11 V21 Blender 5.3 Cycles AgX Bathroom Comedy scene (1440f / 24.00s, 1080x1920 @ 60fps)."""
    import v21_tp_contract as C
    import v21_bath_env
    import v21_bath_props
    import v21_deagle_and_bullet
    import v21_tp_rolls_and_stop
    import v21_tp_xray_lens
    import v21_hero_acting
    import v21_rewind_and_vfx

    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf, shutter=0.32,
        use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.frame_start, scene.frame_end, scene.render.fps = 1, tf, fps
    scene.render.resolution_x, scene.render.resolution_y = int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.use_persistent_data = True, 0.32, False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces, scene.cycles.max_bounces = 24, 10
    scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transmission_bounces, scene.cycles.volume_bounces = 4, 4, 12, 0

    col = scene.collection
    env_info = v21_bath_env.setup_v21_bathroom_env(scene, col)
    if isinstance(env_info, dict):
        env_root = env_info.get("env_root") or env_info.get("local_root") or env_info.get("root")
    else:
        env_root = env_info if (env_info is not None and hasattr(env_info, "name")) else None
    if env_root is None:
        env_root = _make_empty("Root_V21_Bathroom", (0.0, 0.0, 0.0), col)

    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.8, glare_size=0.42, glare_strength=0.14, dispersion=0.0, vignette_factor=0.06,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    props = v21_bath_props.build_v21_bathroom_props(scene, col, env_root)
    gun = v21_deagle_and_bullet.build_v21_deagle_and_bullet(scene, col, env_root)
    rolls = v21_tp_rolls_and_stop.build_v21_rolls_and_stop(scene, col, env_root)
    xray = v21_tp_xray_lens.build_v21_xray_lens(scene, col, env_root)
    hero = v21_hero_acting.build_v21_hero_character(scene, col, env_root)
    l_dp = bpy.data.objects.get("L_V21_DeadpanCatchlight")
    eyes_ob = hero.get("eyes") if isinstance(hero, dict) else None
    if l_dp is not None and eyes_ob is not None and hasattr(l_dp, "light_linking"):
        ll_col = bpy.data.collections.get("LL_V21_EyesOnly") or bpy.data.collections.new("LL_V21_EyesOnly")
        if eyes_ob.name not in ll_col.objects:
            ll_col.objects.link(eyes_ob)
        l_dp.light_linking.receiver_collection = ll_col
    vfx = v21_rewind_and_vfx.build_v21_rewind_and_vfx(
        scene, col, env_root, forehead_world_x=hero["hole_objs"]["x_front"],
    )
    cam_obj = _build_v21_camera(scene, col, C)

    scene.frame_set(1)
    bpy.context.view_layer.update()
    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] V21 Master `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "env_root": env_root, "local_root": env_root, "env": env_info, "props": props,
        "gun": gun, "rolls": rolls, "xray": xray, "hero": hero, "vfx": vfx, "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        out.extend(range(int(tok.split("-", 1)[0]), int(tok.split("-", 1)[1]) + 1) if "-" in tok else (int(tok),))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def main() -> int:
    import v21_tp_contract as C

    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default="")
    ap.add_argument("--samples", type=int, default=16); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/tp_v21_frames")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, out_blend=args.out_blend)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0):
        return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
