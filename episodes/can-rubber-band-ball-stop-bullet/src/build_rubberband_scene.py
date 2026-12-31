#!/usr/bin/env python3
"""build_rubberband_scene.py — S3-27 V7 Master Scene Builder (`can-rubber-band-ball-stop-bullet`, <= 335L)."""
from __future__ import annotations

import argparse, math, sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p27_contract as C  # noqa: E402
import p27_env_props_teardown as P27_ENV  # noqa: E402
import p27_qa4_polish as P27_QA4  # noqa: E402
import p27_qa5_polish as P27_QA5  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_v7_headhole as V7HH  # noqa: E402
import studio_wave4_core as W4C  # noqa: E402
import studio_wave4_hero as W4H  # noqa: E402


def _clear_scene() -> Any:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = int(C.FPS), 1.0
    scene.frame_start, scene.frame_end = 1, int(C.TOTAL_FRAMES)
    scene.frame_set(1)
    return scene


def _make_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _p27_arm_pose(rig: Any, fr: int, _pq: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Relaxed neutral arms in Acts 1-5 & left arm in Act 6 (right palm/fingers driven by p27_qa4_polish)."""
    del rig
    t = (fr - 1) / float(C.FPS)
    br = 0.55 * math.sin(math.tau * 0.28 * t)
    shk = SA.smoothstep(float(C.EV["headshot_impact"]), float(C.EV["headshot_impact"] + 8), float(fr))
    return {
        "upperarm01.L": (3.4 - 2.6 * shk + 0.8 * br, 30.2 - 1.5 * shk + 1.2 * br, 4.2 - 1.8 * shk),
        "lowerarm01.L": (34.2 - 3.5 * shk, 0.0, 3.8),
        "lowerarm02.L": (0.0, 2.5, 0.0),
        "wrist.L": (-1.5 * shk, 0.0, 0.0),
        "upperarm01.R": (5.0 - 2.8 * shk + 0.7 * br, -32.0 + 1.5 * shk - 1.1 * br, -5.6 + 1.8 * shk),
        "lowerarm01.R": (31.5 - 3.8 * shk, 0.0, -4.4),
        "lowerarm02.R": (0.0, -2.5, 0.0),
        "wrist.R": (-1.5 * shk, 0.0, 0.0),
    }


def _refine_climax_bullet_and_camera(scene: Any, cam: Any, hero: dict[str, Any], C_mod: Any) -> None:
    """Align f=1194 climax bullet strictly horizontally onto mid-forehead ched center & apply wide climax framing."""
    hs = hero.get("headshot") or {}
    f_shot, f_imp, tf = int(C_mod.EV["headshot_fire"]), int(hs.get("f_impact", C_mod.EV["headshot_fire"] + 3)), int(C_mod.TOTAL_FRAMES)
    p_en, p_ex = Vector(hs.get("p_entry", C_mod.HERO_FOREHEAD_WORLD)), Vector(hs.get("p_exit", (0.0, 0.59, 1.69)))
    mid = 0.5 * (p_en + p_ex)
    # 1. Align V6_Headshot_Bullet strictly horizontally along tunnel azimuth straight into mid-forehead p_entry!
    if (bul := bpy.data.objects.get("V6_Headshot_Bullet")) is not None:
        t_out = (p_ex - p_en).normalized() if (p_ex - p_en).length > 1e-4 else Vector((0.0, 1.0, 0.0))
        t_hor = Vector((t_out.x, t_out.y, 0.0))
        t_hor = t_hor.normalized() if t_hor.length > 1e-4 else Vector((0.0, 1.0, 0.0))
        q_in, q_out = Vector((0.0, 1.0, 0.0)).rotation_difference(t_hor), Vector((0.0, 1.0, 0.0)).rotation_difference(t_out)
        V7HH.clear_fcurves_from(bul, f_shot, ("location", "rotation_quaternion"))
        bul.rotation_mode = "QUATERNION"
        for k_i, (fr, pos, qb) in enumerate((
            (f_shot, p_en - t_hor * 0.038, q_in), (f_shot + 1, p_en - t_hor * 0.022, q_in), (f_shot + 2, p_en - t_hor * 0.006, q_in),
            (f_imp, p_en + t_out * 0.032, q_out), (f_imp + 1, mid, q_out), (f_imp + 2, p_ex + t_out * 0.030, q_out),
            (f_imp + 3, p_ex + t_out * 0.16, q_out), (f_imp + 5, p_ex + t_out * 0.42, q_out),
            (f_imp + 8, p_ex + t_out * 0.95, q_out), (min(tf, f_imp + 12), p_ex + t_out * 2.10, q_out),
        )):
            bul.location = pos
            bul.rotation_quaternion = (qb @ Euler((0.0, k_i * 1.85, 0.0), "XYZ").to_quaternion()).normalized()
            bul.keyframe_insert("location", frame=int(fr)); bul.keyframe_insert("rotation_quaternion", frame=int(fr))

    # 2. Override 62mm auto-closeup with contract wide 40.5-41.5mm climax framing (38-50% giant ball + unclipped shoulders!)
    V7HH.clear_fcurves_from(cam, f_shot, ("location", "rotation_euler", "rotation_quaternion"))
    V7HH.clear_fcurves_from(cam.data, f_shot, ("lens", "dof.focus_distance", "dof.aperture_fstop"))
    cam.rotation_mode = "QUATERNION"
    prev_q = None
    climax_kfs = sorted(set(range(f_shot, min(tf, f_imp + 14) + 1)) | set(range(f_imp + 16, tf + 1, 4)) | {tf})
    for fr in climax_kfs:
        loc_t, tgt_t, lens, fstop, _foc, _roll = C_mod.camera_pose_tuple(float(fr))
        loc0, tgt0 = Vector(loc_t), Vector(tgt_t)
        fwd = (tgt0 - loc0).normalized()
        q = fwd.to_track_quat("-Z", "Y")
        if f_imp <= fr <= f_imp + 12:
            dt = float(fr - f_imp); u = dt / 12.0; env = math.exp(-3.1 * u) * (1.0 - u)
            sx, sy, sz, sr = 0.0085 * env * math.sin(dt * 1.95 + 0.4), 0.0070 * env * math.sin(dt * 2.55 + 1.3), -0.0065 * env * math.sin(dt * 1.45), 0.0085 * env * math.sin(dt * 2.2)
            loc0 = loc0 + (q @ Vector((1, 0, 0))) * sx + (q @ Vector((0, 1, 0))) * sy + fwd * sz
            q = (Matrix.Rotation(sr, 3, fwd).to_quaternion() @ q).normalized()
        if prev_q is not None and q.dot(prev_q) < 0.0:
            q = -q
        prev_q, cam.location, cam.rotation_quaternion = q.copy(), loc0, q
        cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
        cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = float(lens), float(fstop), max(0.20, (loc0 - p_en).length)
        for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"):
            cam.data.keyframe_insert(dp, frame=fr)
    # Scope BEZIER strictly to climax frames so earlier 9 hard-cut CONSTANT keyframes stay 100% intact!
    SA.set_fcurve_interp([cam, cam.data], "BEZIER", frames=climax_kfs, handle_type="AUTO_CLAMPED")


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES",
) -> dict[str, Any]:
    """Build complete S3-27 V7 Cycles OptiX / AgX 9:16 scene."""
    scene = _clear_scene()
    col_env, col_props, col_fx, col_hero = (
        _make_col(scene, n) for n in ("P27_Studio_Env", "P27_RubberBalls_Cutaway", "P27_Gun_Bullet_Cam_FX", "P27_Hero_Actor")
    )

    props = P27_ENV.build_p27_env_props_teardown(scene, col_env, col_props, C)
    gun = W4C.build_wave4_gun_and_bullet(
        scene, col_fx, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_hero_scale_at,
        bullet_vis_ranges=C.BULLET_VIS_RANGES, table_z=C.Z_BENCH, prefix="P27", add_mushroom_sk="Mushroom",
    )
    cam = W4C.build_wave4_camera(scene, col_fx, C, dense_windows=C.CAM_DENSE_WINDOWS, name="P27_Cinema_Camera")
    P27_QA4.polish_bullet_cam_crown(scene, cam, C)
    cav_lights = W4C.build_wave4_macro_cavity_lights(
        scene, col_fx, center=C.P_GIANT, key_w=2.1, rim_w=1.8, bullet_rim_w=2.4,
        active_range=(C.EV["cutaway_start"], C.BEATS["5_CORE_DEAD_STOP"][1]),
        prefix="P27", bullet_tracker=gun["bullet_tracker"], bullet_ll_name="LL_P27_BulletOnly",
    )

    # Deep charcoal-navy shirt (0.014, 0.022, 0.038) + living acting + V7 3D forehead bullet hole!
    hero = W4H.build_wave4_hero_with_headshot(
        scene, col_hero, C,
        hero_pos=C.HERO_ROOT_POS, archetype="tousled_blonde", shirt_rgb=(0.014, 0.022, 0.038),
        gaze_fn=C.hero_gaze_target_at, expr_beats=C.HERO_EXPR_BEATS,
        arm_pose_fn=_p27_arm_pose, headshot_frame=C.EV["headshot_fire"],
        cam_obj=cam, keep_prop_objs=[props["giant_intact"]], yaw_rad=0.0,
    )
    P27_QA4.apply_deep_charcoal_navy_shirt(hero["shirt"])
    P27_QA4.snug_right_wrist_cuff(hero["shirt"], hero["body"], hero["rig"])
    P27_QA4.animate_hero_shift_and_flush_palm(hero["rig"], C)
    P27_QA4.tune_studio_and_act6_lights(props["env"], cav_lights, gun, hero, C)
    _refine_climax_bullet_and_camera(scene, cam, hero, C)
    P27_QA5.polish_rewind_shimmer_and_fireball(gun, C)
    P27_QA5.polish_climax_flash_and_pupils(scene, cam, hero, C)
    P27_QA4.lock_all_hard_cuts_zero_smear(scene, cam, hero["rig"], gun, C)

    render_info = W4C.finalize_wave4_render(
        scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.15,
        lift=(0.988, 0.994, 1.008, 1.0), gain=(1.024, 1.012, 0.990, 1.0),
    )
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if animatic or str(engine).upper() != "CYCLES":
        scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = max(8, min(32, int(samples)))
    if out_blend:
        dst = Path(out_blend).expanduser().resolve(); dst.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)
    scene.frame_set(1); bpy.context.view_layer.update()
    print(
        f"[S3-27 BUILD OK] {C.SLUG} | {C.TOTAL_FRAMES}f @ {C.FPS}fps | ray_err={gun['ray_err_mm']:.4f}mm | "
        f"objs={len(bpy.data.objects)} | mats={len(bpy.data.materials)} | "
        f"spp={render_info['samples']} scale={render_info['scale_pct']}% engine={scene.render.engine}",
        flush=True,
    )
    return {"scene": scene, "camera": cam, "props": props, "gun": gun, "cavity_lights": cav_lights, "hero": hero, "render": render_info}


def main(argv: list[str] | None = None) -> int:
    raw = argv if argv is not None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    ap = argparse.ArgumentParser(description="Build S3-27 can-rubber-band-ball-stop-bullet scene")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale-pct", type=int, default=100)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--out-blend", default="")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", default="CYCLES")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(raw)
    res = build_scene(samples=args.samples, scale_pct=args.scale_pct, use_8bit=not args.use_16bit, out_blend=args.out_blend, animatic=args.animatic, engine=args.engine)
    return P27_QA4.run_qa4_dry_run_probes(res, C) if args.dry_run else 0


if __name__ == "__main__":
    raise SystemExit(main())
