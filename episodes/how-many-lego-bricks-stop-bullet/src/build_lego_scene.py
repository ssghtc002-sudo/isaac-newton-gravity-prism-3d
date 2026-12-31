"""build_lego_scene.py — S3-23 Day-1 V7 Scene Builder (`how-many-lego-bricks-stop-bullet`; <= 245L)."""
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

import p23_contract as C  # noqa: E402
import p23_env_props_teardown as P23ENV  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_bullet_cinema as SBC  # noqa: E402
import studio_compositor as SCOMP  # noqa: E402
import studio_framing_qa as QA  # noqa: E402
import studio_wave4_core as W4CORE  # noqa: E402
import studio_wave4_hero as W4HERO  # noqa: E402


def _make_col(scene: Any, name: str) -> Any:
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def _gaze_target_at(fr: float) -> tuple[float, float, float]:
    ff = float(fr)
    if ff < 439.0: return (0.0, 0.0, C.Z_LINE)
    if ff < 1135.0: return (0.0, 0.01, C.Z_LINE)
    if ff < 1174.0: return C.HERO_BRICK_POS  # Curious glance at held red brick -> proud turn to camera!
    cam_loc = C.camera_pose_tuple(ff)[0]
    return (cam_loc[0], cam_loc[1], cam_loc[2] - 0.03)


def _key_local_q(rig: Any, bn: str, eu_deg: tuple[float, float, float], fr: int, pq: dict[str, Any], order: str = "YXZ") -> None:
    if bn not in rig.pose.bones: return
    pb = rig.pose.bones[bn]
    q = Euler(tuple(math.radians(a) for a in eu_deg), order).to_quaternion().normalized()
    if (prev := pq.get(bn)) is not None and prev.dot(q) < 0.0: q = -q
    pq[bn], pb.rotation_mode, pb.rotation_quaternion = q.copy(), "QUATERNION", q
    pb.keyframe_insert("rotation_quaternion", frame=int(fr))


def _hero_arm_pose(rig: Any, fr: int, pq: dict[str, Any]) -> dict[str, tuple[float, float, float]]:
    """Relaxed arms at hips -> supinated red-brick pinch lift + subtle relaxed right-arm posture (f1118..1296)."""
    ff = float(fr)
    fl = SA.smoothstep(120.0, 128.0, ff) * (1.0 - SA.smoothstep(170.0, 210.0, ff))
    lift = SA.smoothstep(1118.0, 1152.0, ff)
    shk = SA.smoothstep(1226.0, 1230.0, ff) * (1.0 - 0.50 * SA.smoothstep(1232.0, 1256.0, ff))
    # Pure biomechanical local-Y forearm supination (lowerarm02.L takes ~72%, wrist.L takes ~28% + gentle extension)
    _key_local_q(rig, "lowerarm02.L", (0.0, -68.0 * lift + 4.0 * fl, 0.0), fr, pq, order="YXZ")
    _key_local_q(rig, "wrist.L", (-18.0 * lift - 2.0 * shk, -26.0 * lift, 10.0 * lift), fr, pq, order="YXZ")
    return {
        "upperarm01.L": (2.0 - 14.0 * fl - 58.0 * lift - 2.5 * shk, 34.0 - 4.0 * fl + 10.0 * lift, -2.0 - 4.0 * fl - 12.0 * lift),
        "lowerarm01.L": (26.0 - 30.0 * fl - 56.0 * lift - 2.0 * shk, 58.0 * lift, -6.0 * fl - 56.0 * lift),
        "upperarm01.R": (2.0 - 14.0 * fl + 7.5 * lift - 7.0 * shk, -34.0 + 4.0 * fl + 3.5 * lift + 3.0 * shk, 2.0 + 4.0 * fl - 6.5 * lift + 3.0 * shk),
        "lowerarm01.R": (26.0 - 30.0 * fl + 16.0 * lift - 12.0 * shk, -8.0 * lift, 6.0 * fl - 8.0 * lift),
        "lowerarm02.R": (0.0, -10.0 - 4.0 * fl - 12.0 * lift, 0.0),
    }


_PINCH_FINGERS: dict[str, tuple[float, float, float]] = {
    "finger1-1.L": (10.0, 0.0, -14.0), "finger1-2.L": (18.0, 0.0, 0.0), "finger1-3.L": (12.0, 0.0, 0.0),
    "finger2-1.L": (14.0, 0.0, 4.0), "finger2-2.L": (22.0, 0.0, 0.0), "finger2-3.L": (14.0, 0.0, 0.0),
    "finger3-1.L": (64.0, 0.0, 0.0), "finger3-2.L": (78.0, 0.0, 0.0), "finger3-3.L": (48.0, 0.0, 0.0),
    "finger4-1.L": (72.0, 0.0, -2.0), "finger4-2.L": (84.0, 0.0, 0.0), "finger4-3.L": (54.0, 0.0, 0.0),
    "finger5-1.L": (78.0, 0.0, -4.0), "finger5-2.L": (88.0, 0.0, 0.0), "finger5-3.L": (58.0, 0.0, 0.0),
}


def _anchor_hand_brick_and_pinch(scene: Any, hero: dict[str, Any], world_props: dict[str, Any]) -> dict[str, Any]:
    """Pose thumb+index pinch ABOVE knuckles & lock intact red 2x4 LEGO brick (studs to camera) through f1296!"""
    rig, brick = hero.get("rig"), world_props.get("hero_brick")
    info: dict[str, Any] = {"brick_pos": C.HERO_BRICK_POS, "occluded_6a": None, "occluded_6b": None, "gap_mm": 0.0}
    if rig is None or brick is None or "wrist.L" not in rig.pose.bones:
        return info

    # Transition left hand smoothly from relaxed (f1..1116) -> crisp thumb+index pinch (f1152..TOTAL_FRAMES)
    scene.frame_set(1); bpy.context.view_layer.update()
    rel_rot = {bn: rig.pose.bones[bn].rotation_euler.copy() for bn in _PINCH_FINGERS if bn in rig.pose.bones}
    for bn, degs in _PINCH_FINGERS.items():
        if bn not in rig.pose.bones: continue
        pb = rig.pose.bones[bn]; pb.rotation_mode = "XYZ"
        eu_pinch = Euler(tuple(math.radians(a) for a in degs), "XYZ")
        for fr, eu in ((1, rel_rot[bn]), (1116, rel_rot[bn]), (1152, eu_pinch), (C.TOTAL_FRAMES, eu_pinch)):
            pb.rotation_euler = eu; pb.keyframe_insert("rotation_euler", frame=fr)
    SA.set_fcurve_interp(rig, "BEZIER", handle_type="AUTO_CLAMPED")

    # Evaluate exact posed fingertips at f1200 and align brick +X along thumb->index, +Z (8 studs!) straight toward camera!
    scene.frame_set(1200); bpy.context.view_layer.update()
    mw = rig.matrix_world; wr = rig.pose.bones["wrist.L"]
    p_th = mw @ rig.pose.bones["finger1-3.L"].tail
    p_ix = mw @ rig.pose.bones["finger2-3.L"].tail
    p_kn = mw @ rig.pose.bones["finger3-1.L"].head
    u_x = (p_ix - p_th).normalized()
    cam_6a = Vector(C.camera_pose_tuple(1200.0)[0])
    to_cam = (cam_6a - 0.5 * (p_th + p_ix)).normalized()
    # Stud axis (+Z) tilted ~18 deg up from camera ray so all 8 red studs catch bright studio speculars!
    z_raw = (to_cam * 0.94 + Vector((0.0, 0.0, 0.34))).normalized()
    u_z = (z_raw - u_x * z_raw.dot(u_x)).normalized()
    u_y = u_z.cross(u_x).normalized()
    p_mid = 0.5 * (p_th + p_ix) + u_z * 0.0022
    rot_w = Matrix((u_x, u_y, u_z)).transposed().to_4x4()
    w_mat = Matrix.Translation(p_mid) @ rot_w

    # Rigid BONE parent onto wrist.L (Blender BONE parent frame origin sits at wrist.L tail!)
    wr_par = mw @ wr.matrix @ Matrix.Translation((0.0, wr.length, 0.0))
    brick.parent, brick.parent_type, brick.parent_bone = rig, "BONE", "wrist.L"
    brick.matrix_parent_inverse.identity()
    brick.matrix_basis = wr_par.inverted() @ w_mat
    scene.frame_set(1200); bpy.context.view_layer.update()

    # Probe raycast visibility & NDC on BOTH 6A (f1200) and 6B climax close-up (f1260)!
    cam_ob = scene.camera
    for tag, fr in (("6a", 1200), ("6b", 1260)):
        scene.frame_set(fr); bpy.context.view_layer.update()
        bp = brick.matrix_world.translation.copy()
        cp = cam_ob.matrix_world.translation.copy()
        deps = bpy.context.evaluated_depsgraph_get()
        hit, _, _, _, hobj, _ = scene.ray_cast(deps, cp, (bp - cp).normalized(), distance=max(0.05, (bp - cp).length - 0.012))
        occ = bool(hit and hobj is not None and hobj != brick)
        info[f"occluded_{tag}"] = occ
        info[f"pos_{tag}"] = tuple(round(float(v), 3) for v in bp)
        if cam_ob is not None:
            loc_c = tuple(cp); fwd_c = (cam_ob.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
            ndc = QA.project_world_to_ndc(tuple(bp), loc_c, tuple(cp + fwd_c), float(cam_ob.data.lens), 0.0, 36.0, 20.25)
            info[f"ndc_{tag}"] = (round(ndc[0], 2), round(ndc[1], 2))
    info["brick_pos"] = tuple(round(float(v), 4) for v in p_mid)
    info["gap_mm"] = round((p_ix - p_th).length * 1000.0, 1)
    info["above_knuckle_mm"] = round((p_mid.z - p_kn.z) * 1000.0, 1)
    scene.frame_set(1); bpy.context.view_layer.update()
    return info


def _key_hero_offstage_clear(rig: Any) -> None:
    """Shift standing hero cleanly clear of Bullet-Cam & blast/cutaway edge on non-hero beats (CONSTANT at hard cuts)."""
    if rig is None: return
    on_p, off_p = Vector(C.HERO_ROOT_POS), Vector(C.HERO_OFFSTAGE_POS)
    # On-stage ONLY for 1B (67..114), 3A..3B (383..550), and 6A..6B (1135..TOTAL_FRAMES)!
    steps = (
        (1, off_p), (66, off_p), (67, on_p), (114, on_p), (115, off_p), (382, off_p),
        (383, on_p), (550, on_p), (551, off_p), (1134, off_p), (1135, on_p), (C.TOTAL_FRAMES, on_p),
    )
    for fr, loc in steps:
        rig.location = loc; rig.keyframe_insert("location", frame=int(fr))
    SA.set_fcurve_interp(rig, "CONSTANT", data_paths=("location",))


def _build_p23_camera(scene: Any, cam_col: Any) -> Any:
    """Bake 9:16 VERTICAL 6-blade DoF camera directly from C.camera_pose_at (100% SSOT, exact 15.5 deg Bullet-Cam!)."""
    cd = bpy.data.cameras.new("P23_Cinema_Camera_Data")
    cd.sensor_fit, cd.sensor_width, cd.sensor_height, cd.clip_start, cd.clip_end = "VERTICAL", 36.0, 36.0, 0.004, 250.0
    SCOMP.configure_cinema_dof(cd, focus_distance=1.2, fstop=2.8, blades=6)
    cam = bpy.data.objects.new("P23_Cinema_Camera", cd); cam_col.objects.link(cam); scene.camera = cam
    SBC.bake_camera_with_roll(
        cam, C.camera_pose_at, int(C.TOTAL_FRAMES), hard_cuts=C.HARD_CUT_PRE_FRAMES,
        dense_windows=[(1, 70), (118, 150), (382, 438), (551, 604), (788, 796), (1042, 1086), (1220, 1244)],
    )
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42
    if hasattr(scene.render, "motion_blur_position"): scene.render.motion_blur_position = "START"
    return cam


def _probe_arm_coords(scene: Any, rig: Any) -> dict[str, tuple[float, float, float]]:
    """Sample world elbow & wrist Z at relaxed (f90) and brick-lift (f1190) beats for zero-T-pose verification."""
    out: dict[str, tuple[float, float, float]] = {}
    if rig is None: return out
    for tag, fr in (("relax_f90", 90), ("lift_f1190", 1190)):
        scene.frame_set(fr); bpy.context.view_layer.update()
        for bn in ("lowerarm01.L", "wrist.L", "lowerarm01.R", "wrist.R"):
            if bn in rig.pose.bones:
                p = rig.matrix_world @ rig.pose.bones[bn].head
                out[f"{tag}_{bn}"] = (round(float(p.x), 3), round(float(p.y), 3), round(float(p.z), 3))
    scene.frame_set(1); bpy.context.view_layer.update()
    return out


def build_scene(
    samples: int = 36,
    scale_pct: int = 100,
    use_8bit: bool = True,
    out_blend: str = "",
    animatic: bool = False,
    engine: str = "CYCLES",
) -> dict[str, Any]:
    """Build complete S3-23 V7 scene: sunlit LEGO workshop, Glock, Bullet-Cam, hollow CNC cutaway & V7 headshot."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.frame_step = 1, int(C.TOTAL_FRAMES), 1
    scene.render.fps, scene.render.fps_base = int(C.FPS), 1.0
    scene.render.use_motion_blur, scene.render.motion_blur_shutter = True, 0.42

    env_col, prop_col = _make_col(scene, "P23_Env"), _make_col(scene, "P23_Props")
    gun_col, hero_col = _make_col(scene, "P23_Gun"), _make_col(scene, "P23_Hero")
    fx_col, cam_col = _make_col(scene, "P23_FX"), _make_col(scene, "P23_Camera")

    world_props = P23ENV.build_lego_world_and_props(scene, env_col, prop_col, fx_col, C)

    f_td0, f_td1 = int(C.BEATS["4B_CUTAWAY_CRUSH"][0]), int(C.BEATS["5_STUD14_DEAD_STOP"][1])
    gun = W4CORE.build_wave4_gun_and_bullet(
        scene, gun_col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_hero_scale_at,
        bullet_vis_ranges=[(2, 436), (C.EV["shot2_fire"], f_td1)],
        table_z=C.Z_BENCH, prefix="P23", add_mushroom_sk="Mushroom",
    )
    # Hide open-air slipstream cone inside the 14-stud cutaway (ZERO stray translucent wake behind bullet!)
    if (slip := gun.get("slipstream")) is not None:
        SA.keyframe_visibility(slip, [(2, 436), (C.EV["shot2_fire"], f_td0 - 1)], total_frames=C.TOTAL_FRAMES)
    # Keep constant warm workshop key on Glock during Shot-2 pre-flash (f551..597) while 100% protecting f1..6!
    if (gk := gun.get("glock_key")) is not None and gk.data is not None:
        P23ENV._key_light_steps(gk, ((1, 10.0), (550, 10.0), (551, 38.0), (597, 38.0), (598, 10.0), (C.TOTAL_FRAMES, 10.0)), int(C.TOTAL_FRAMES))
    s2f_d = bpy.data.lights.new("L_P23_Shot2PreFill_Data", "AREA")
    s2f_d.shape, s2f_d.size, s2f_d.size_y, s2f_d.energy = "RECTANGLE", 0.90, 0.55, 0.0
    for attr, val in (("use_temperature", True), ("temperature", 3500.0), ("spread", math.radians(68.0)), ("diffuse_factor", 0.85), ("specular_factor", 0.35)):
        if hasattr(s2f_d, attr): setattr(s2f_d, attr, val)
    s2f_o = bpy.data.objects.new("L_P23_Shot2PreFill", s2f_d); fx_col.objects.link(s2f_o)
    s2f_o.location = Vector((0.88, -1.62, 1.56))
    s2f_o.rotation_euler = (Vector((0.0, -1.33, 1.04)) - s2f_o.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    s2f_o.visible_camera = s2f_o.visible_glossy = s2f_o.visible_transmission = False
    P23ENV._key_light_steps(s2f_o, ((1, 0.0), (550, 0.0), (551, 24.0), (597, 24.0), (598, 0.0), (C.TOTAL_FRAMES, 0.0)), int(C.TOTAL_FRAMES))

    if (sk_m := gun.get("mushroom_sk")) is not None:
        for fr in sorted(set(range(f_td0, f_td1 + 1, 14)) | {1, f_td0 - 1, f_td0, 828, 1045, 1076, f_td1, C.TOTAL_FRAMES}):
            sk_m.value = float(C.bullet_mushroom_at(fr))
            sk_m.keyframe_insert("value", frame=int(fr))
        if gun["bullet"].data.shape_keys is not None:
            SA.set_fcurve_interp(gun["bullet"].data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")

    cam = _build_p23_camera(scene, cam_col)

    macro_lights = W4CORE.build_wave4_macro_cavity_lights(
        scene, fx_col, (0.0, 0.0, C.Z_LINE),
        key_w=1.5, rim_w=1.8, bullet_rim_w=2.4,
        active_range=(f_td0, f_td1), prefix="P23", bullet_tracker=gun["bullet_tracker"],
    )

    expr_beats = (
        (1, "curious"), (96, "tense"), (126, "flinch"), (240, "curious"),
        (442, "curious"), (534, "tense"), (1076, "curious"),
        (1135, "curious"), (1176, "relief"), (1208, "smirk"), (C.TOTAL_FRAMES, "shock"),
    )
    hero = W4HERO.build_wave4_hero_with_headshot(
        scene, hero_col, C,
        hero_pos=C.HERO_ROOT_POS, archetype="tousled_blonde", shirt_rgb=(0.055, 0.068, 0.088),
        gaze_fn=_gaze_target_at, expr_beats=expr_beats, arm_pose_fn=_hero_arm_pose,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=[world_props["hero_brick"]], yaw_rad=math.radians(C.HERO_YAW_DEG),
    )
    hand_brick_info = _anchor_hand_brick_and_pinch(scene, hero, world_props)
    _key_hero_offstage_clear(hero.get("rig"))
    arm_probe = _probe_arm_coords(scene, hero.get("rig"))

    render_info = W4CORE.finalize_wave4_render(scene, samples=int(samples), scale_pct=int(scale_pct))
    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if animatic or str(engine).upper().startswith("BLENDER_EEVEE"):
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items else "BLENDER_EEVEE"
        scene.render.use_motion_blur = False
    scene.frame_set(1); bpy.context.view_layer.update()

    if out_blend:
        bp = Path(out_blend).expanduser().resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))

    return {
        "scene": scene, "camera": cam, "world_props": world_props, "gun": gun,
        "macro_lights": macro_lights, "hero": hero, "hand_brick": hand_brick_info,
        "arm_probe": arm_probe, "render_info": render_info, "ray_err_mm": gun["ray_err_mm"],
    }


def main(argv: list[str] | None = None) -> int:
    raw = argv if argv is not None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    ap = argparse.ArgumentParser(description="Build S3-23 LEGO Bullet Scene (V7)")
    ap.add_argument("--dry-run", action="store_true", help="Build & validate scene in memory without rendering")
    ap.add_argument("--samples", type=int, default=36)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--out-blend", type=str, default="")
    ap.add_argument("--animatic", action="store_true")
    ap.add_argument("--engine", type=str, default="CYCLES")
    args = ap.parse_args(raw)

    res = build_scene(
        samples=args.samples, scale_pct=args.scale, use_8bit=True,
        out_blend=args.out_blend, animatic=args.animatic, engine=args.engine,
    )
    sc, ap_d, hb = res["scene"], res["arm_probe"], res["hand_brick"]
    assert res["ray_err_mm"] <= 0.1, f"Collinear Act-1 ray error too high: {res['ray_err_mm']} mm"
    print(
        f"[build_lego_scene V7 {'DRY-RUN ' if args.dry_run else ''}OK] "
        f"frames={sc.frame_start}..{sc.frame_end}@{sc.render.fps}fps | objs={len(bpy.data.objects)} | "
        f"ray_err={res['ray_err_mm']:.4f}mm | hand_brick={hb['brick_pos']} gap={hb['gap_mm']}mm "
        f"above_kn={hb['above_knuckle_mm']}mm occ6a={hb['occluded_6a']} occ6b={hb['occluded_6b']} "
        f"ndc6a={hb.get('ndc_6a')} ndc6b={hb.get('ndc_6b')} | "
        f"relax_wrL={ap_d.get('relax_f90_wrist.L')} lift_wrL={ap_d.get('lift_f1190_wrist.L')} | "
        f"device={res['render_info']['device']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
