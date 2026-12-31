"""build_coins_scene.py — Master Blender 5.3.0 V7 Assembler for S3-24 `how-many-coins-stop-bullet` (<= 220L)."""
from __future__ import annotations

import argparse, math, sys, time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (_EP_SRC, _EP_SRC.parents[2] / "src", Path("/opt/newton_repo/src")):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import p24_climax_polish as POL  # noqa: E402
import p24_contract as C  # noqa: E402
import p24_env_props_teardown as ENV  # noqa: E402
import p24_hero_grip as GRIP  # noqa: E402
import p24_materials as MAT  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_bullet_cinema as SBC  # noqa: E402
import studio_wave4_core as W4CORE  # noqa: E402
import studio_wave4_hero as W4HERO  # noqa: E402


def _ensure_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _upgrade_bullet_cam_rear_3q(scene: Any, cam: Any) -> None:
    """Keep f=1..10 & f=479..487 Glock shots 100% locked; upgrade Bullet-Cam chase to true 22-deg rear-3/4 angle!"""
    for f_hold, f_w0, f_w1, f_end, tgt_p in ((10, 10, 20, 78, C.ACT1_TARGET_POS), (487, 487, 497, 525, (0.0, C.Y_STACK_FRONT, C.Z_LINE))):
        scene.frame_set(f_hold); bpy.context.view_layer.update()
        g_loc, g_q = cam.location.copy(), cam.rotation_quaternion.copy().normalized()
        g_tgt = g_loc + (g_q @ Vector((0.0, 0.0, -1.0))) * max(0.35, float(cam.data.dof.focus_distance))
        g_lens, g_fs, g_foc = float(cam.data.lens), float(cam.data.dof.aperture_fstop), float(cam.data.dof.focus_distance)
        POL._clear_fcs_range(cam, f_w0 + 1, f_end, ("location", "rotation_quaternion"))
        POL._clear_fcs_range(cam.data, f_w0 + 1, f_end, ("lens", "dof.aperture_fstop", "dof.focus_distance"))
        prev_q = g_q.copy()
        for fr in range(f_w0 + 1, f_end + 1):
            bp = C.bullet_pos_at(float(fr))
            bc_l, bc_t = SBC._bullet_cam_frame(bp, C.ACT1_MUZZLE_DIR, side_sign=1.0, side_off=0.056, back_off=0.138, up_off=0.016, lead_off=0.140, lens_bc=31.0, tgt_z=0.002, target_pos=tgt_p)
            bl, bt = Vector(bc_l), Vector(bc_t); bfoc = max(0.05, (Vector(bp) - bl).length)
            w, wt = C.smoothstep(float(f_w0), float(f_w1), float(fr)), C.smoothstep(float(f_w0), float(f_w0) + 0.72 * float(f_w1 - f_w0), float(fr))
            loc = g_loc.lerp(bl, w) + Vector((0.045 * math.sin(math.pi * w), 0.0, 0.008 * math.sin(math.pi * w)))
            fwd = (g_tgt.lerp(bt, wt) - loc).normalized(); q = fwd.to_track_quat("-Z", "Y")
            roll = -2.4 * math.sin(math.pi * w)
            if abs(roll) > 1e-4: q = Matrix.Rotation(math.radians(roll), 3, fwd).to_quaternion() @ q
            if q.dot(prev_q) < 0.0: q = -q
            prev_q = q.copy(); cam.location, cam.rotation_quaternion = loc, q
            cam.keyframe_insert("location", frame=fr); cam.keyframe_insert("rotation_quaternion", frame=fr)
            cam.data.lens, cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = g_lens + (31.0 - g_lens) * w, g_fs + (5.6 - g_fs) * w, max(0.04, g_foc + (bfoc - g_foc) * wt)
            for dp in ("lens", "dof.aperture_fstop", "dof.focus_distance"): cam.data.keyframe_insert(dp, frame=fr)
    SA.set_fcurve_interp([cam, cam.data], "BEZIER", handle_type="AUTO_CLAMPED")
    SA.set_fcurve_interp([cam, cam.data], "CONSTANT", frames=list(C.HARD_CUT_PRE_FRAMES))


def _hide_hero_acts1_to_4(hero: dict[str, Any], col_hero: Any) -> int:
    skip_toks = ("v6_", "v7_", "pocket", "headhole", "headspark", "holesmoke")
    seen, hidden = set(), 0
    for ob in list(hero.get("objects") or ()) + (list(col_hero.objects) if col_hero else []):
        if ob is None or id(ob) in seen or ob.type not in ("MESH", "CURVES"): continue
        seen.add(id(ob))
        if any(t in ob.name.lower() for t in skip_toks) or (ob.hide_render and ob.animation_data is None): continue
        SA.keyframe_visibility(ob, [(1055, int(C.STACK_DROP_FRAME))], total_frames=int(C.STACK_DROP_FRAME))
        hidden += 1
    return hidden


def _apply_animatic_clay() -> None:
    """Fast readable clay override for animatic timing previews (preserving muzzle flashes, bullet & eye shaders)."""
    def _mk(nm: str, rgba: tuple[float, float, float, float], rough: float = 0.72, met: float = 0.0) -> Any:
        m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out, bs = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = rgba, rough, met
        nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); return m

    cl = {
        "coin": _mk("Mat_P24_ClayCoin", (0.76, 0.74, 0.68, 1.0), 0.32, 0.45),
        "dark": _mk("Mat_P24_ClayDark", (0.16, 0.18, 0.22, 1.0), 0.68, 0.10),
        "warm": _mk("Mat_P24_ClayWarm", (0.56, 0.50, 0.44, 1.0), 0.72, 0.0),
        "room": _mk("Mat_P24_ClayRoom", (0.28, 0.32, 0.34, 1.0), 0.78, 0.0),
    }
    keep = ("bullet", "muzzle", "flash", "spark", "eye", "lash", "brow", "slip", "shimmer", "headhole")
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.data or any(k in ob.name.lower() for k in keep):
            continue
        low = ob.name.lower()
        mat = cl["coin"] if any(k in low for k in ("quarter", "coin", "cone", "welded")) else (
            cl["dark"] if any(k in low for k in ("glock", "gun", "vise", "vault")) else (
                cl["warm"] if any(k in low for k in ("hero", "driver", "shirt", "body")) else cl["room"]
            )
        )
        for i in range(len(ob.data.materials)):
            ob.data.materials[i] = mat


def build_scene(
    samples: int = 36,
    scale_pct: int = 100,
    use_8bit: bool = True,
    out_blend: str = "",
    animatic: bool = False,
    engine: str = "CYCLES",
) -> dict[str, Any]:
    """Assemble full S3-24 V7 Blender 5.3 scene (Armored Mint Vault, Glock, 30-Coin CNC Cutaway & Hero Headshot)."""
    t0 = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = int(C.FPS), 1.0
    scene.frame_start, scene.frame_end = 1, int(C.TOTAL_FRAMES)
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"

    col_env = _ensure_col(scene, "P24_MintVault_Props")
    col_gun = _ensure_col(scene, "P24_Glock_Ballistics")
    col_cam = _ensure_col(scene, "P24_Camera_Lights")
    col_hero = _ensure_col(scene, "P24_Hero_Veteran")

    # 1. Armored US Mint Vault Set, Unblocked Quarter Stand, Open Top-Loading Vise + Kraft Rolls & 64-Seg CNC Cutaway
    env = ENV.build_p24_env_and_props(scene, col_env, C)

    # 2. Collinear GOYAL S MO Glock 9mm + Ransom Rest + 0ms Flash + Brass + 144-Seg Ribbed Hero Bullet
    gun = W4CORE.build_wave4_gun_and_bullet(
        scene, col_gun, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=[(2, 369), (481, 1054)],
        table_z=C.Z_TABLE, prefix="P24", add_mushroom_sk="Mushroom",
    )
    if (m_sk := gun.get("mushroom_sk")) is not None:
        for fr in sorted(set(range(540, 1055, 8)) | {1, 525, 560, 702, 738, 739, 864, 960, 989, 1001, 1054}):
            m_sk.value = float(C.bullet_mushroom_at(float(fr)))
            m_sk.keyframe_insert("value", frame=fr)
        SA.set_fcurve_interp(gun["bullet"].data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")
    MAT.soften_rewind_trails(C)

    # 3. 9:16 VERTICAL-Gate Cinema Camera + True Rear-3/4 Bullet-Cam + Per-Beat Shutter + Macro Cavity Lights
    dense_w = [(1, 82), (112, 144), (314, 372), (464, 530), (736, 742), (958, 1012), (1052, 1072), (1160, 1200)]
    cam = W4CORE.build_wave4_camera(scene, col_cam, C, dense_windows=dense_w, name="P24_Cinema_Camera")
    _upgrade_bullet_cam_rear_3q(scene, cam)
    for fr, sh in (
        (1, 0.42), (22, 0.55), (79, 0.42), (316, 0.18), (370, 0.42),
        (481, 0.42), (499, 0.55), (526, 0.06), (739, 0.08), (961, 0.24), (1055, 0.40), (int(C.TOTAL_FRAMES), 0.40),
    ):
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))

    cavity_lights = W4CORE.build_wave4_macro_cavity_lights(
        scene, col_cam, center=(0.0, C.Y_STACK_MID, C.Z_LINE),
        key_w=1.8, rim_w=1.6, bullet_rim_w=2.4, active_range=(526, 1054),
        prefix="P24", bullet_tracker=gun["bullet_tracker"], bullet_ll_name="LL_P24_BulletOnly",
    )

    # 4. Veteran Salt-and-Pepper Hero + Broadside 60-Deg Cone Grip + Dark-Slate Shirt/Cuff + Balanced Climax & See-Through Ched
    hero = W4HERO.build_wave4_hero_with_headshot(
        scene, col_hero, C,
        hero_pos=C.HERO_ROOT_POS, archetype="veteran_salt_pepper",
        shirt_rgb=(0.055, 0.068, 0.088), gaze_fn=C.hero_gaze_at,
        expr_beats=C.HERO_EXPR_BEATS, arm_pose_fn=GRIP.p24_hero_arms,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=[env["payoff_cone"]], yaw_rad=0.0,
    )
    rig = hero.get("rig")
    grip_info = GRIP.attach_cone_and_curled_grip(scene, rig, env["payoff_cone"], int(C.TOTAL_FRAMES), cam_obj=cam)
    GRIP.polish_hero_gaze_and_lids(scene, rig, hero.get("body"), cam, int(C.TOTAL_FRAMES))
    POL.polish_hero_shirt_cuff_skin_and_eyes(hero, rig)
    climax_info = POL.balance_climax_lighting_and_ched_sightline(scene, col_cam, col_env, rig, cam, env, C)
    _hide_hero_acts1_to_4(hero, col_hero)

    if animatic:
        _apply_animatic_clay()

    render_info = W4CORE.finalize_wave4_render(
        scene, samples=int(samples), scale_pct=int(scale_pct), look="AgX - Punchy", vignette=0.16,
    )
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    eng_u = str(engine or "CYCLES").upper()
    if eng_u != "CYCLES":
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "EEVEE" in eng_u else eng_u

    if out_blend:
        obp = Path(out_blend).expanduser().resolve()
        obp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(obp), compress=True)

    scene.frame_set(1); bpy.context.view_layer.update()
    elapsed = time.perf_counter() - t0
    return {
        "scene": scene, "camera": cam, "env": env, "gun": gun, "hero": hero, "grip": grip_info,
        "climax": climax_info, "cavity_lights": cavity_lights, "render": render_info, "elapsed_s": round(elapsed, 2),
    }


def _parse_cli() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="S3-24 V7 Coins Ballistics Blender 5.3 Builder")
    ap.add_argument("--dry-run", action="store_true", help="Build and validate scene headless without rendering")
    ap.add_argument("--out-blend", default="", help="Optional output .blend file path")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", default="CYCLES")
    return ap.parse_args(argv)


if __name__ == "__main__":
    args = _parse_cli()
    res = build_scene(
        samples=args.samples, scale_pct=args.scale, use_8bit=True,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    hs = (res["hero"].get("headshot") or {})
    sc = res["scene"]
    print(
        f"[S3-24 BUILD OK] objs={len(bpy.data.objects)} tf={C.TOTAL_FRAMES} "
        f"ray_err={res['gun']['ray_err_mm']}mm cnc_coins={len(res['env']['cnc_coins'])} "
        f"headhole_ray={hs.get('ray_hit')} thick={hs.get('thickness_mm')}mm "
        f"blur_glossy={getattr(sc.cycles, 'blur_glossy', None)} mb_pos={getattr(sc.render, 'motion_blur_position', None)} "
        f"dry_run={args.dry_run} ({res['elapsed_s']:.2f}s)",
        flush=True,
    )
    if args.dry_run:
        probe = GRIP.probe_palm_cone_and_eyes(sc, res["hero"]["rig"], res["env"]["payoff_cone"], res["camera"])
        for k, v in probe.items():
            print(f"  [PROBE {k}] {v}", flush=True)
