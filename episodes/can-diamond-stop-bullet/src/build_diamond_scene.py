"""build_diamond_scene.py — S3-26 (`can-diamond-stop-bullet`) V7 Overhaul Cinema Scene Orchestrator (Blender 5.3; <= 200L)."""
from __future__ import annotations

import argparse, sys
from pathlib import Path
from typing import Any

_EP_SRC = Path(__file__).resolve().parent
_STUDIO_SRC = _EP_SRC.parents[2] / "src"
for _p in (str(_EP_SRC), str(_STUDIO_SRC), "/opt/newton_repo/src"):
    if Path(_p).exists() and _p not in sys.path:
        sys.path.insert(0, _p)

import p26_contract as C  # noqa: E402


def _clear_scene() -> Any:
    import bpy  # type: ignore[import-not-found]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.frame_current = 1, int(C.TOTAL_FRAMES), 1
    scene.render.fps, scene.render.fps_base = int(C.FPS), 1.0
    return scene


def _make_col(scene: Any, name: str) -> Any:
    import bpy  # type: ignore[import-not-found]
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _configure_diamond_dispersion_and_engine(
    scene: Any, *, samples: int, scale_pct: int, use_8bit: bool, animatic: bool, engine: str,
) -> dict[str, Any]:
    import studio_wave4_core as W4C  # type: ignore[import-not-found]
    if animatic or str(engine).upper().startswith("EEVEE"):
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1080, 1920, int(scale_pct)
        scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
        scene.render.image_settings.color_depth = "8" if use_8bit else "16"
        scene.render.use_motion_blur = False
        if hasattr(scene, "eevee"):
            scene.eevee.taa_render_samples = max(16, min(64, int(samples)))
        return {"engine": scene.render.engine, "samples": int(samples), "scale_pct": int(scale_pct), "device": "EEVEE"}

    rinfo = W4C.finalize_wave4_render(
        scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.16,
        lift=(0.985, 0.990, 1.008, 1.0), gain=(1.022, 1.008, 0.988, 1.0),
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    # High optical bounce budget so IOR 2.417 brilliant diamonds blaze icy-white with zero TIR black extinction!
    c = scene.cycles
    c.transparent_max_bounces = max(32, int(c.transparent_max_bounces))
    c.transmission_bounces = max(18, int(c.transmission_bounces))
    c.glossy_bounces = max(10, int(c.glossy_bounces))
    c.max_bounces = max(20, int(c.max_bounces))
    c.sample_clamp_indirect = 9.0
    return rinfo


def build_scene(
    samples: int = 36,
    scale_pct: int = 100,
    use_8bit: bool = True,
    out_blend: str = "",
    animatic: bool = False,
    engine: str = "CYCLES",
) -> dict[str, Any]:
    """Build complete S3-26 (`can-diamond-stop-bullet`) V7 Overhaul Cinema Scene in Blender 5.3."""
    import bpy  # type: ignore[import-not-found]
    import p26_env_props_teardown as ENV  # noqa: E402
    import p26_post_polish as PP  # noqa: E402
    import studio_animation as SA  # noqa: E402
    import studio_wave4_core as W4C  # noqa: E402
    import studio_wave4_hero as W4H  # noqa: E402

    scene = _clear_scene()
    col_env, col_gun, col_cam, col_fx, col_hero = (
        _make_col(scene, nm) for nm in ("P26_VaultEnvProps", "P26_GunBullet", "P26_Camera", "P26_MacroFX", "P26_Hero")
    )

    env_res = ENV.build_p26_env_props_teardown(scene, col_env, C)
    gun_res = W4C.build_wave4_gun_and_bullet(
        scene, col_gun, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(363, C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=((2, 217), (363, 421), (533, 1078)),
        table_z=C.Z_BENCH, prefix="P26", add_mushroom_sk="Mushroom",
    )
    # Visible copper bullet jacket nose deformation/mushrooming on Diamond #1, Cutaway #2 (f=768..972) & Climax impacts!
    if (sk_m := gun_res.get("mushroom_sk")) is not None:
        mush_keys = (
            (1, 0.0), (127, 0.0), (140, 0.35), (217, 0.38), (363, 0.38), (380, 0.0),
            (605, 0.0), (618, 0.22), (766, 0.22), (788, 0.72), (845, 0.90), (912, 0.98), (972, 0.98),
            (973, 0.0), (984, 0.0), (992, 0.42), (1008, 0.86), (C.TOTAL_FRAMES, 0.86),
        )
        for fr, val in mush_keys:
            sk_m.value = float(val)
            sk_m.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(gun_res["bullet"].data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
        SA.set_fcurve_interp(gun_res["bullet"].data.shape_keys, "CONSTANT", frames=(972,))

    cam = W4C.build_wave4_camera(
        scene, col_cam, C,
        dense_windows=[(1, 96), (363, 422), (531, 576), (760, 795), (973, 1025), (1180, 1215)],
        name="P26_Cinema_Camera",
    )
    macro_lights = W4C.build_wave4_macro_cavity_lights(
        scene, col_fx, C.DIAMOND2_POS, key_w=1.8, rim_w=1.6, bullet_rim_w=2.2,
        active_range=(577, 972), prefix="P26", bullet_tracker=gun_res["bullet_tracker"],
    )
    hero_res = W4H.build_wave4_hero_with_headshot(
        scene, col_hero, C,
        hero_pos=C.HERO_BASE_POS, archetype="clean_espresso", shirt_rgb=(0.055, 0.062, 0.078),
        gaze_fn=C.hero_gaze_target_at, expr_beats=C.HERO_EXPR_BEATS,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=env_res["keep_props"], yaw_rad=0.0,
    )
    light_cal = PP.calibrate_p26_lighting_and_eyes(scene, hero_res, C)
    fx_pol = PP.polish_p26_climax_camera_and_fx(scene, col_fx, cam, hero_res, C, env_res["m_dia"], env_res["ll_diamond"])
    render_res = _configure_diamond_dispersion_and_engine(
        scene, samples=samples, scale_pct=scale_pct, use_8bit=use_8bit, animatic=animatic, engine=engine,
    )
    scene.frame_set(1)
    bpy.context.view_layer.update()

    if out_blend:
        bp = Path(out_blend).expanduser().resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))

    summary = {
        "episode": C.EPISODE_ID, "slug": C.EPISODE_SLUG, "total_frames": C.TOTAL_FRAMES,
        "ray_err_mm": gun_res["ray_err_mm"], "debris_count": env_res["debris_count"],
        "macro_lights": list(macro_lights.keys()), "light_cal": light_cal, "fx_polish": fx_pol,
        "headshot": hero_res.get("headshot"), "render": render_res,
        "objects_total": len(bpy.data.objects), "out_blend": out_blend,
    }
    print(f"[S3-26 Build OK] objs={summary['objects_total']} ray_err={summary['ray_err_mm']:.4f}mm debris={summary['debris_count']} headshot_ray={bool((summary['headshot'] or {}).get('ray_hit'))} device={render_res.get('device')}", flush=True)
    return summary


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="S3-26 Can a Diamond Stop a Bullet? Scene Builder")
    ap.add_argument("--dry-run", action="store_true", help="Build & validate scene graph only (NO render)")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale-pct", type=int, default=100)
    ap.add_argument("--16bit", dest="use_16bit", action="store_true")
    ap.add_argument("--out-blend", type=str, default="")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", type=str, default="CYCLES")
    return ap.parse_args(argv)


def main() -> int:
    args = _parse_args()
    summary = build_scene(
        samples=args.samples, scale_pct=args.scale_pct, use_8bit=not args.use_16bit,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    if args.dry_run:
        import bpy  # type: ignore[import-not-found]
        scene = bpy.context.scene
        for probe_f in (1, 22, 128, 132, 146, 220, 390, 450, 520, 577, 720, 768, 985, 1001, 1110, 1185, 1193, 1200, C.TOTAL_FRAMES):
            scene.frame_set(probe_f)
            bpy.context.view_layer.update()
        print(f"[S3-26 Dry-Run PASS] 19 timeline probes evaluated cleanly (ray_err={summary['ray_err_mm']:.4f}mm).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
