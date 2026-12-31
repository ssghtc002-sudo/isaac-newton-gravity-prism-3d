"""build_oobleck_scene.py — Master Blender 5.3.0 V7 Assembler for S3-30 `can-oobleck-stop-bullet` (<= 175L)."""
from __future__ import annotations

import argparse, os, sys, time
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p30_acting_camera_polish as P30_ACT  # noqa: E402
import p30_climax_polish as P30_CLX  # noqa: E402
import p30_contract as C  # noqa: E402
import p30_env_props_teardown as P30_ENV  # noqa: E402
import p30_oobleck_tank_cutaway as P30_TANK  # noqa: E402
import p30_shaders_optics as P30_SH  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_core as W4CORE  # noqa: E402
import studio_wave4_hero as W4HERO  # noqa: E402


def _configure_shutter_track(scene: Any) -> None:
    """Keyframe dynamic shutter speed: crisp 0.55 on open-air Bullet-Cam, 0.08 on cutaway macro, 0.42 normal."""
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    marks = (
        (1, 0.42), (21, 0.42), (22, 0.55), (76, 0.55), (77, 0.42), (376, 0.42),
        (377, 0.22), (444, 0.22), (445, 0.42), (561, 0.42), (562, 0.55), (593, 0.55),
        (594, 0.08), (1142, 0.08), (1143, 0.42), (C.TOTAL_FRAMES, 0.42),
    )
    for fr, sh in marks:
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))


def _animate_bullet_mushroom(sk_mush: Any) -> None:
    if sk_mush is None:
        return
    for fr, val in ((1, 0.0), (C.EV["grain_jam_crack"], 0.0), (954, 0.30), (C.EV["bullet_stop"], 0.60), (C.TOTAL_FRAMES, 0.60)):
        sk_mush.value = float(val); sk_mush.keyframe_insert("value", frame=int(fr))
    if sk_mush.id_data:
        SA.set_fcurve_interp(sk_mush.id_data, "BEZIER", handle_type="AUTO_CLAMPED")


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES", **kwargs: Any,
) -> dict[str, Any]:
    """Assemble S3-30 `can-oobleck-stop-bullet` V7 scene (1344f / 22.40s, 1080x1920 @ 60fps)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    tf, fps = int(C.TOTAL_FRAMES), int(C.FPS)
    scene.frame_start, scene.frame_end = 1, tf
    scene.render.fps = fps
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = int(C.RES_X), int(C.RES_Y), int(scale_pct)
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0

    col = scene.collection
    env_props = P30_ENV.build_oobleck_env_props(scene, col, C)
    gun = W4CORE.build_wave4_gun_and_bullet(
        scene, col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=C.BULLET_VIS_RANGES, table_z=C.Z_BENCH, prefix="P30", add_mushroom_sk="Mushroom",
    )
    _animate_bullet_mushroom(gun.get("mushroom_sk"))
    P30_SH.soften_rewind_trails_feathered(gun.get("rewind_rings", ()), C)
    P30_CLX.refine_copper_bullet_and_embedded_reveal(col, gun, C)
    tank = P30_TANK.build_unified_oobleck_tank_and_cutaway(col, C, env_props["mats"], gun["bullet_tracker"])
    env_props["tank"], env_props["tank_root"] = tank, tank["root"]

    cam_obj = W4CORE.build_wave4_camera(scene, col, C, dense_windows=C.CAM_DENSE_WINDOWS, name="Camera_P30")
    P30_ACT.refine_shot2_bullet_cam(scene, cam_obj, C)
    _configure_shutter_track(scene)
    cavity_lights = W4CORE.build_wave4_macro_cavity_lights(
        scene, col, C.CUTAWAY_CENTER, key_w=1.4, rim_w=1.8, bullet_rim_w=3.0,
        active_range=(C.EV["cutaway_start"], C.BEATS["5C_MICROSECOND_STOP_SILENCE"][1]),
        prefix="P30", bullet_tracker=gun["bullet_tracker"],
    )
    hero = W4HERO.build_wave4_hero_with_headshot(
        scene, col, C, hero_pos=C.HERO_ROOT_POS, yaw_rad=C.HERO_YAW_RAD,
        archetype="clean_espresso", shirt_rgb=(0.20, 0.22, 0.24),
        gaze_fn=C.hero_gaze_at, expr_beats=C.HERO_EXPR_BEATS, arm_pose_fn=None,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam_obj, keep_prop_objs=[tank["root"]],
    )
    P30_ACT.refine_headshot_tank_and_flash(scene, cam_obj, C)
    P30_CLX.refine_coaxial_ched_and_recoil(scene, col, hero, cam_obj, C)
    P30_CLX.refine_hair_and_headshot_flash(hero, C)
    ik_probes = P30_ACT.apply_real_finger_dip_and_tap_ik(scene, hero.get("rig"), hero.get("body"), C)
    P30_ACT.move_actor_off_firing_line(hero.get("rig"), C)

    render_info = W4CORE.finalize_wave4_render(
        scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.14,
        lift=(0.990, 0.995, 1.008, 1.0), gain=(1.020, 1.010, 0.992, 1.0),
    )
    if hasattr(scene, "cycles"):
        scene.cycles.transparent_max_bounces = 32
        scene.cycles.transmission_bounces = 18
        scene.cycles.glossy_bounces = 8
        scene.cycles.max_bounces = 18
        scene.cycles.blur_glossy = 0.0  # Kills frosted milk refraction blur on borosilicate glass & water!
    eng = str(engine or "CYCLES").upper()
    if animatic or eng != "CYCLES":
        for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
            try:
                scene.render.engine = cand; eng = cand; break
            except Exception:
                continue
    scene.frame_end = tf; scene.frame_set(1); bpy.context.view_layer.update()

    save_path = out_blend or str(kwargs.get("save_blend", ""))
    if save_path:
        bp = Path(save_path).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    print(
        f"[Build DONE] S3-30 V7 `{C.EPISODE_SLUG}` ({tf}f / {C.DURATION_S:.2f}s) "
        f"ray={gun['ray_err_mm']:.4f}mm ik={ik_probes} eng={eng} spp={render_info['samples']} in {time.time() - t0:.1f}s",
        flush=True,
    )
    return {
        "scene": scene, "camera": cam_obj, "env_props": env_props, "gun": gun,
        "cavity_lights": cavity_lights, "hero": hero, "ik_probes": ik_probes, "render": render_info, "engine": eng,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", "--save-blend", dest="out_blend", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--16bit", dest="use_8bit", action="store_false")
    ap.add_argument("--animatic", action="store_true", default=False)
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frames", "--preview-frames", dest="frames_csv", default="")
    ap.add_argument("--frame", type=int, default=0)
    ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p30_oobleck_frames")
    args = ap.parse_args(argv)

    built = build_scene(
        samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0):
        return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time(); scene.frame_set(f); scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
