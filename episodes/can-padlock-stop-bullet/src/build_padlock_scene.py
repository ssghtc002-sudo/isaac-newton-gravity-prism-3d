"""build_padlock_scene.py — Master Blender 5.3.0 V7 Assembler for S3-28 `can-padlock-stop-bullet` (<= 200L)."""
from __future__ import annotations

import argparse, math, sys, time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p28_contract as C  # noqa: E402
import p28_env_props_teardown as P28  # noqa: E402
import p28_hero_grip as P28H  # noqa: E402
import p28_qa4_fx as P28FX  # noqa: E402
import studio_animation as SA  # noqa: E402
from studio_wave4_core import (  # noqa: E402
    build_wave4_camera, build_wave4_gun_and_bullet, build_wave4_macro_cavity_lights, finalize_wave4_render,
)
from studio_wave4_hero import build_wave4_hero_with_headshot  # noqa: E402


def _new_col(scene: Any, name: str) -> Any:
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def _hero_gaze_at(f: float) -> tuple[float, float, float]:
    """Eye-led gaze: glances down at turning brass key (f1117..1154) -> snaps to camera with relaxed smirk (f1155..1241)."""
    if f < 1117.0:
        return C.TARGET_POS
    if f < 1155.0:
        return C.PADLOCK_HELD_POS
    loc, *_ = C.camera_pose_at(f)
    return loc


def _animate_shutter(scene: Any, tf: int) -> None:
    """Per-beat motion-blur shutter (0.55 Bullet-Cam, 0.08 crisp CNC cutaway, 0.20 crisp headshot impact; START position)."""
    scene.render.use_motion_blur = True
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    for fr, sh in (
        (1, 0.42), (22, 0.55), (107, 0.42), (368, 0.20), (411, 0.42),
        (555, 0.55), (576, 0.08), (933, 0.34), (1117, 0.42), (1242, 0.20), (1261, 0.36), (tf, 0.36),
    ):
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, interp="CONSTANT", data_paths=("render.motion_blur_shutter",))


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES",
) -> dict[str, Any]:
    """Assemble S3-28 `can-padlock-stop-bullet` V7 10/10 cinema scene in Blender 5.3.0."""
    t0 = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = C.FPS, 1.0
    scene.frame_start, scene.frame_end = 1, C.TOTAL_FRAMES

    env_col, prop_col = _new_col(scene, "Env_P28"), _new_col(scene, "Props_P28")
    gun_col, hero_col, cam_col = _new_col(scene, "Gun_P28"), _new_col(scene, "Hero_P28"), _new_col(scene, "Camera_P28")

    # 1. Animated warehouse doors, zero-Z-fight hasp & gravity chains, fractured brass & laminated boron locks, cutaway & wispy VFX
    env, props = P28.build_p28_env_props_teardown(scene, env_col, prop_col, C)

    # 2. Exact collinear GOYAL S MO Glock + Ransom Rest + 144-seg 9mm FMJ (Act-1 nose deform only; pure ogive Shot 2!)
    gun = build_wave4_gun_and_bullet(
        scene, gun_col, C, muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=C.bullet_vis_ranges(), table_z=C.Z_BENCH, prefix="P28", add_mushroom_sk=None,
    )
    P28FX.add_act1_bullet_nose_deform(gun["bullet"], C)
    rw_patched = P28FX.polish_p28_rewind_trails(gun, C)

    # 3. 9:16 6-blade Cinema Camera + CONSTANT cuts + per-beat shutter (START)
    dense_w = [(1, 86), (105, 192), (272, 282), (366, 412), (500, 516), (536, 578), (744, 784), (1066, 1088), (1240, C.TOTAL_FRAMES)]
    cam = build_wave4_camera(scene, cam_col, C, dense_windows=dense_w, name="Camera_P28")
    _animate_shutter(scene, C.TOTAL_FRAMES)

    # 4. Calibrated 1.8W/1.6W/2.4W macro CNC cavity lights (zero +4 EV white blowout!)
    cav = build_wave4_macro_cavity_lights(
        scene, prop_col, (0.0, -0.004, C.Z_LINE), key_w=1.8, rim_w=1.6, bullet_rim_w=2.4,
        active_range=(C.EV["cutaway_start"], C.EV["cutaway_end"]), prefix="P28",
        bullet_tracker=gun["bullet_tracker"], bullet_ll_name="LL_P28_BulletOnly",
    )

    # 5. Veteran Salt-and-Pepper Hero Actor + Off-Lane Safety + Act-6 Lighting/Ched Sightline/Cuffs/Acting + SDF Hand Grips
    expr_beats = (
        (1, "curious"), (112, "flinch"), (411, "tense"), (506, "curious"),
        (1074, "relief"), (1117, "curious"), (1158, "smirk"), (1241, "smirk"),
    )
    hero = build_wave4_hero_with_headshot(
        scene, hero_col, C, hero_pos=C.HERO_ROOT_POS, yaw_rad=C.HERO_YAW_RAD,
        archetype="veteran_salt_pepper", shirt_rgb=(0.11, 0.14, 0.09),
        gaze_fn=_hero_gaze_at, expr_beats=expr_beats, arm_pose_fn=None,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam, keep_prop_objs=[props["boron_held_root"]],
    )
    hidden_cnt = P28H.hide_hero_during_firing_lane(scene, hero, C)
    act6_lights = P28H.rebalance_act6_lighting_and_backdrop(scene, env_col, env, hero, C)
    ched_info = P28H.polish_act6_ched_sightline_and_matte(scene, hero, cam, act6_lights, C)
    cuff_info = P28H.polish_act6_acting_and_cuffs(scene, hero, C)
    grip_probe = P28H.solve_act6_padlock_and_key_grips(scene, hero["rig"], props, C)

    # 6. AgX Compositor + Cycles 5.3 OptiX Lock (or EEVEE animatic override)
    ren = finalize_wave4_render(scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.16)
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    eng_u = str(engine).upper()
    if animatic or "EEVEE" in eng_u:
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"

    if out_blend:
        bp = Path(out_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp), compress=True)

    scene.frame_set(1); bpy.context.view_layer.update()
    dt = time.perf_counter() - t0
    print(f"[S3-28 Build OK] {len(bpy.data.objects)} objs | ray={gun['ray_err_mm']:.4f}mm | rw={rw_patched} | ched={ched_info} | grip={grip_probe} | {ren['samples']}spp | {dt:.2f}s", flush=True)
    return {
        "scene": scene, "camera": cam, "env": env, "props": props, "gun": gun,
        "cavity_lights": cav, "act6_lights": act6_lights, "hero": hero, "ched_info": ched_info, "grip_probe": grip_probe, "render": ren,
    }


def _parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Build S3-28 can-padlock-stop-bullet Blender 5.3 scene.")
    ap.add_argument("--dry-run", action="store_true", help="Build & run <1s read-only local diagnostics (NO render).")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale-pct", type=int, default=100)
    ap.add_argument("--out-blend", type=str, default="")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", type=str, default="CYCLES")
    return ap.parse_args(argv)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ns = _parse_args(argv)
    built = build_scene(samples=ns.samples, scale_pct=ns.scale_pct, out_blend=ns.out_blend, animatic=ns.animatic, engine=ns.engine)
    if ns.dry_run:
        from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
        sc, props, env, bul, cam, hero = built["scene"], built["props"], built["env"], built["gun"]["bullet"], built["camera"], built["hero"]
        sc.frame_set(160); bpy.context.view_layer.update()
        bul_y_160, sk_160 = bul.matrix_world.translation.y, bul.data.shape_keys.key_blocks["SK_Act1NoseFlat"].value
        sc.frame_set(240); bpy.context.view_layer.update()
        ch_zmin = min((c.matrix_world @ v.co).z for c in env["chains"] for v in c.data.vertices)
        sc.frame_set(660); bpy.context.view_layer.update()
        sk_660 = bul.data.shape_keys.key_blocks["SK_Act1NoseFlat"].value
        plates = bpy.data.objects["P28_CutawayLaminatedPlates"]
        x0_boron = sum(1 for p in plates.data.polygons if abs(p.center.x) < 0.0002 and p.normal.x > 0.9 and plates.data.materials[p.material_index].name == "Mat_P28_BoronBlack")
        x0_core = sum(1 for p in plates.data.polygons if abs(p.center.x) < 0.0002 and p.normal.x > 0.9 and plates.data.materials[p.material_index].name == "Mat_P28_CutawaySteelCore")
        shrd_top = [v.co for v in plates.data.vertices if v.co.z > max(u.co.z for u in plates.data.vertices) - 0.010]
        shrd_clr_mm = (-0.0225 - max(v.x for v in shrd_top)) * 1000.0
        cf = bpy.data.objects.get("L_P28_CutawayCavityFill")
        cf_660 = (float(cf.data.energy), bool(cf.visible_glossy)) if cf else (0.0, True)
        sc.frame_set(930); bpy.context.view_layer.update()
        inv_r = props["cutaway"]["root"].matrix_world.inverted()
        peel_ymin = min((inv_r @ ob.matrix_world @ v.co).y for ob in props["peels"] for v in ob.data.vertices) * 1000.0
        peel_rmax = max(math.hypot((inv_r @ ob.matrix_world @ v.co).x, (inv_r @ ob.matrix_world @ v.co).z + 0.062) for ob in props["peels"] for v in ob.data.vertices) * 1000.0
        cr_ys = [(inv_r @ props["cutaway"]["crater"].matrix_world @ v.co).y * 1000.0 for v in props["cutaway"]["crater"].data.vertices]
        sc.frame_set(1170); bpy.context.view_layer.update()
        k_ndc_min = min((world_to_camera_view(sc, cam, props["boron_held_key"].matrix_world @ v.co).y * 2.0 - 1.0) for v in props["boron_held_key"].data.vertices)
        key_ob, body, kb_hits = props["boron_held_key"], hero["body"], {}
        for fr_k in (1245, 1250):
            sc.frame_set(fr_k); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            bcs = [world_to_camera_view(sc, cam, key_ob.matrix_world @ Vector((x, y, z))) for x in (-0.016, 0.016) for y in (-0.0026, 0.0026) for z in (-0.0815, -0.0515)]
            u0, u1, v0, v1 = min(p.x for p in bcs), max(p.x for p in bcs), min(p.y for p in bcs), max(p.y for p in bcs)
            tr, br, bl, tl = [cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)]; cp = cam.matrix_world.translation
            kb_hits[fr_k] = sum(1 for iy in range(10) for ix in range(10) if sc.ray_cast(dg, cp, (bl.lerp(br, u0 + (u1 - u0) * (ix + 0.5) / 10).lerp(tl.lerp(tr, u0 + (u1 - u0) * (ix + 0.5) / 10), v0 + (v1 - v0) * (iy + 0.5) / 10) - cp).normalized(), distance=3.0)[4] == body)
        print(
            f"[DRY-RUN PROBE] bul_y160={bul_y_160:+.3f}m(sk={sk_160:.2f},sk660={sk_660:.2f}) chain_zmin_f240={ch_zmin:.3f}m "
            f"key_ndc_ymin_f1170={k_ndc_min:+.3f} ched={built['ched_info']} grip={built['grip_probe']}\n"
            f"[4-ITEM VERIFY] 1_core=(boron_x0={x0_boron},core_x0={x0_core},cav_fill={cf_660}) "
            f"2_shrd_clr={shrd_clr_mm:+.2f}mm 3_splat=(n={len(props['peels'])},ymin={peel_ymin:.1f}mm,rmax={peel_rmax:.1f}mm,crater_y={min(cr_ys):.1f}..{max(cr_ys):.1f}mm) "
            f"4_keybow_body_hits={kb_hits}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
