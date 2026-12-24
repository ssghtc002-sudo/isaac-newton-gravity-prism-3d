"""build_pillows_scene.py — Master Blender 5.3.0 Assembler for S3-12 Pillow Ballistics (<= 180 lines)."""
from __future__ import annotations

import argparse, inspect, math, os, sys, time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import studio_animation as SA  # noqa: E402
import studio_compositor  # noqa: E402


def _invoke(mod: Any, preferred: tuple[str, ...], ctx: dict[str, Any]) -> Any:
    """Resolve and invoke a sibling scene module builder with signature-matched arguments."""
    fn = next((getattr(mod, n) for n in preferred if callable(getattr(mod, n, None))), None)
    if fn is None:
        cands = [getattr(mod, n) for n in dir(mod) if n.startswith(("build_", "setup_")) and callable(getattr(mod, n))]
        if not cands:
            raise AttributeError(f"{mod.__name__} exposes no builder matching {preferred}")
        fn = cands[0]
    args: list[Any] = []
    for p in inspect.signature(fn).parameters.values():
        nm = p.name.lower()
        if nm == "scene": args.append(ctx["scene"])
        elif nm in ("col", "collection"): args.append(ctx["col"])
        elif nm in ("c", "contract", "cfg"): args.append(ctx["C"])
        elif nm in ("env_root", "local_root", "root"): args.append(ctx["env_root"])
        elif nm in ("eye_ll_col", "ll_col"): args.append(ctx.get("eye_ll_col"))
        elif nm in ("gun_info", "gun"): args.append(ctx.get("gun"))
        elif nm in ("pillows_info", "pillows"): args.append(ctx.get("pillows"))
        elif nm in ("props_info", "props"): args.append(ctx.get("props"))
        elif nm in ("hero_info", "hero"): args.append(ctx.get("hero"))
        elif p.default is not inspect.Parameter.empty: break
        else: args.append(ctx["C"])
    return fn(*args)


def _p12_shake_offset(f: float, ev: dict[str, int], tf: int, cuts: set[int]) -> tuple[float, float, float]:
    """Subtle damped recoil shake on Shot 1, Pillow Hit, Head Pass & Shot 2; 0 on cuts/Bullet-Cam/X-Ray/finale."""
    fi = int(round(f))
    if f <= 1.0 or fi >= tf or fi in cuts or fi >= 520:
        return (0.0, 0.0, 0.0)
    ff = float(f); sx = sy = sz = 0.0
    for f0, dur, amp in (
        (float(ev.get("shot1_fire", 2)), 10.0, 0.55),
        (float(ev.get("single_pillow_hit", 148)), 8.0, 0.50),
        (float(ev.get("head_entry", 200)), 10.0, 0.65),
        (float(ev.get("shot2_fire", 502)), 10.0, 0.60),
    ):
        if f0 <= ff <= f0 + dur:
            dt = ff - f0; u = dt / dur; env = math.exp(-3.0 * u) * (1.0 - u) * amp
            sx += -0.0014 * env * math.sin(2.0 * math.pi * 0.30 * dt + 0.45)
            sy += 0.0006 * env * math.sin(2.0 * math.pi * 0.24 * dt + 1.25)
            sz += 0.0018 * env * math.sin(2.0 * math.pi * 0.36 * dt + 0.85)
    return (sx, sy, sz)


def _build_p12_camera(scene: Any, col: Any, C: Any) -> Any:
    """Bake 6-blade `Camera_P12` across 1..1350 with CONSTANT cuts & per-window motion-blur shutter."""
    cam_data = bpy.data.cameras.new("Camera_P12")
    cam_data.sensor_fit, cam_data.sensor_width, cam_data.sensor_height = "AUTO", 36.0, 36.0
    cam_data.clip_start, cam_data.clip_end = 0.003, 120.0
    studio_compositor.configure_cinema_dof(
        cam_data, focus_distance=float(C.dof_dist_at(1.0)), fstop=float(C.dof_fstop_at(1.0)),
        blades=6, ratio=1.04, rotation_rad=0.22,
    )
    cam_obj = bpy.data.objects.new("Camera_P12", cam_data); col.objects.link(cam_obj); scene.camera = cam_obj
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.34

    tf, ev = int(C.TOTAL_FRAMES), dict(C.EV)
    for fr, sh in (
        (1, 0.34), (72, 0.34), (73, 0.32), (165, 0.32), (166, 0.16), (255, 0.16),
        (256, 0.10), (345, 0.10), (346, 0.18), (495, 0.18), (496, 0.16), (570, 0.16),
        (571, 0.02), (860, 0.02), (861, 0.34), (tf, 0.34),
    ):
        scene.render.motion_blur_shutter = sh; scene.render.keyframe_insert("motion_blur_shutter", frame=fr)
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))

    cuts_tuple = tuple(int(x) for x in C.HARD_CUT_PRE_FRAMES); cuts_set = set(cuts_tuple)

    def _pose_at(f: float) -> tuple[Any, Any, float, float, float, float]:
        p = C.camera_pose_at(f)
        return (p["loc"], p["tgt"], float(p["lens_mm"]), float(C.dof_fstop_at(f)), float(C.dof_dist_at(f)), float(p.get("roll_deg", 0.0)))

    dense_w = ((1, 24), (144, 168), (195, 256), (256, 346), (496, 576), (855, 895), (1138, 1160), (1224, 1290))
    kfs = SA.collect_adaptive_keyframes(total_frames=tf, hard_cut_pre_frames=cuts_tuple, base_step=3, dense_windows=dense_w)
    SA.bake_camera_track(cam_obj, _pose_at, kfs, hard_cut_pre_frames=cuts_tuple,
                         shake_fn=lambda fr: _p12_shake_offset(fr, ev, tf, cuts_set))
    SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="BEZIER", handle_type="AUTO_CLAMPED")
    if cuts_tuple:
        SA.set_fcurve_interp((cam_obj, cam_data, cam_data.dof), interp="CONSTANT", frames=cuts_tuple)
    return cam_obj


def build_scene(samples: int = 16, scale_pct: int = 100, use_8bit: bool = True, out_blend: str = "") -> dict[str, Any]:
    """Assemble S3-12 Blender 5.3 Cycles AgX Bedroom Pillow Ballistics scene (1350f / 22.50s, 1080x1920 @ 60fps)."""
    import p12_contract as C
    import p12_bedroom_env, p12_bedroom_props, p12_gun_m1911, p12_gun_vfx
    import p12_pillows_stack, p12_xray_snowball, p12_hero_acting

    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=fps, total_frames=tf, shutter=0.34,
        use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.frame_start, scene.frame_end, scene.render.fps = 1, tf, fps
    scene.render.resolution_x, scene.render.resolution_y = int(C.RES_X), int(C.RES_Y)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.use_persistent_data = True, 0.34, False
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1": scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"): scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces, scene.cycles.max_bounces = 24, 10
    scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.transmission_bounces, scene.cycles.volume_bounces = 4, 4, 12, 0

    col = scene.collection
    ctx: dict[str, Any] = {"scene": scene, "col": col, "C": C, "env_root": None, "eye_ll_col": None}
    env_info = _invoke(p12_bedroom_env, ("build_bedroom_env",), ctx)
    ctx["env_root"] = (env_info.get("env_root") or env_info.get("local_root")) if isinstance(env_info, dict) else None
    ctx["eye_ll_col"] = (env_info.get("eye_ll_col") if isinstance(env_info, dict) else None) or bpy.data.collections.get("LL_P12_EyesOnly")

    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.55, glare_size=0.46, glare_strength=0.18, dispersion=0.0, vignette_factor=0.10,
    )
    if hasattr(scene.render, "compositor_device"): scene.render.compositor_device = "CPU"

    props = _invoke(p12_bedroom_props, ("build_bedroom_props",), ctx); ctx["props"] = props
    gun = _invoke(p12_gun_m1911, ("build_m1911_and_bullet",), ctx); ctx["gun"] = gun
    gun_vfx = _invoke(p12_gun_vfx, ("build_gun_vfx",), ctx); ctx["gun_vfx"] = gun_vfx
    pillows = _invoke(p12_pillows_stack, ("build_pillows_and_feathers",), ctx); ctx["pillows"] = pillows
    xray = _invoke(p12_xray_snowball, ("build_xray_snowball", "build_p12_xray_snowball", "build_xray_lens"), ctx); ctx["xray"] = xray
    hero = _invoke(p12_hero_acting, ("build_hero_character", "build_hero_acting"), ctx); ctx["hero"] = hero

    cam_obj = _build_p12_camera(scene, col, C)
    scene.frame_set(1); bpy.context.view_layer.update()
    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    print(f"[Build DONE] S3-12 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) assembled in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "env": env_info, "props": props, "gun": gun, "gun_vfx": gun_vfx,
            "pillows": pillows, "xray": xray, "hero": hero, "camera": cam_obj}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        out.extend(range(int(tok.split("-", 1)[0]), int(tok.split("-", 1)[1]) + 1) if "-" in tok else (int(tok),))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def main() -> int:
    import p12_contract as C
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default="")
    ap.add_argument("--samples", type=int, default=16); ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True); ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--qa-frames", action="store_true"); ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0); ap.add_argument("--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p12_pillows_frames")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, out_blend=args.out_blend)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0): return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
