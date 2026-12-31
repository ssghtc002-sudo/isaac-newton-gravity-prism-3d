"""build_bricks_scene.py — S3-31 `how-many-bricks-stop-bullet` Master V7 Scene Assembler (Blender 5.3; <= 300L)."""
from __future__ import annotations

import argparse, math, os, random, sys, time
from pathlib import Path
from typing import Any
import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Matrix, Vector  # type: ignore[import-not-found]

_EP_SRC = Path(__file__).resolve().parent
for _p in (str(_EP_SRC), str(_EP_SRC.parents[2] / "src"), "/opt/newton_repo/src"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p31_climax_polish as P31P  # noqa: E402
import p31_contract as C  # noqa: E402
import p31_env_props_teardown as ENV31  # noqa: E402
import studio_animation as SA  # noqa: E402
import studio_wave4_core as W4C  # noqa: E402
import studio_wave4_hero as W4H  # noqa: E402


def _enhance_bullet_pancake_mushroom(gun: dict[str, Any]) -> None:
    """Heavily pancake & flare 9mm copper FMJ nose (-5.8mm crush, 2.05x flared ragged petals) inside Brick #2."""
    sk, bul = gun.get("mushroom_sk"), gun.get("bullet")
    if sk is None or bul is None or not getattr(bul.data, "shape_keys", None):
        return
    L, R = float(C.BULLET_LEN), float(C.BULLET_RAD)
    y_off = 0.5 * L
    for idx, v in enumerate(bul.data.vertices):
        av = float(v.co.y - y_off)
        ux, uz = float(v.co.x), float(v.co.z)
        ang = math.atan2(uz, ux)
        rn = max(0.0, min(1.0, math.hypot(ux, uz) / max(1e-5, R)))
        w_nose = C._ss(-0.56 * L, -0.02 * L, av)
        w_flare = C._ss(-0.58 * L, -0.16 * L, av)
        petals = 1.0 + 0.18 * math.sin(5.0 * ang + 0.9) + 0.12 * math.cos(7.0 * ang - 1.3)
        da = -0.0058 * (w_nose ** 1.10) * (0.88 + 0.16 * rn * petals)
        rsc = 1.0 + 1.05 * w_flare * petals
        sk.data[idx].co = Vector((ux * rsc, av + y_off + da, uz * rsc))
    for fr in (1, 559, 560, 580, 650, 744, 830, 870, 920, 980, 1026, C.TOTAL_FRAMES):
        sk.value = float(C.bullet_mushroom_at(float(fr)))
        sk.keyframe_insert("value", frame=int(fr))
    SA.set_fcurve_interp(bul.data.shape_keys, "BEZIER", handle_type="AUTO_CLAMPED")


def _harmonize_shot1_shot2_glock_lights(gun: dict[str, Any]) -> None:
    """Match Shot-1/Shot-2 Glock Kelvin & light-link gun/flash lights strictly to Glock+Rest (zero bench plank glare!)."""
    ll_gun = bpy.data.collections.get("LL_P31_GunAndRestOnly") or bpy.data.collections.new("LL_P31_GunAndRestOnly")
    for ob in list(gun.get("gun_meshes") or ()) + list(gun.get("casings") or ()):
        if ob is not None and ob.name not in ll_gun.objects:
            ll_gun.objects.link(ob)
    for k, kelv, en in (("glock_key", 4600.0, 9.0), ("glock_rim", 5000.0, 11.5)):
        if (lo := gun.get(k)) is not None and getattr(lo, "data", None):
            lo.data.energy = en
            if hasattr(lo.data, "temperature"):
                lo.data.use_temperature, lo.data.temperature, lo.data.color = True, kelv, (1.0, 1.0, 1.0)
            if hasattr(lo, "light_linking"):
                lo.light_linking.receiver_collection = ll_gun
    if (ml := gun.get("muzzle_light")) is not None and getattr(ml, "data", None):
        if hasattr(ml.data, "specular_factor"):
            ml.data.specular_factor = 0.25
        if hasattr(ml, "light_linking"):
            ml.light_linking.receiver_collection = ll_gun


def _add_bore_cavity_fill_light(scene: Any, col: Any, C: Any) -> Any:
    """Subtle 1.8W warm 3200K horizontal bore cavity fill (f=560..1065 only) eliminating #000000 recessed clay shadows."""
    nm = "L_P31_BoreCavityFill"
    if (old := bpy.data.objects.get(nm)) is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    ld = bpy.data.lights.new(f"{nm}_Data", type="AREA")
    ld.shape, ld.size, ld.size_y, ld.energy = "RECTANGLE", 0.18, 0.055, 0.0
    for k, v in (("use_temperature", True), ("temperature", 3200.0), ("color", (1.0, 1.0, 1.0)), ("spread", math.radians(50.0)), ("diffuse_factor", 0.45), ("specular_factor", 0.0)):
        if hasattr(ld, k):
            setattr(ld, k, v)
    lo = bpy.data.objects.new(nm, ld)
    lo.location = Vector((0.52, 0.33, C.Z_LINE))
    lo.rotation_euler = (Vector((-0.02, 0.33, C.Z_LINE)) - lo.location).normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
    lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
    if hasattr(lo, "visible_volume_scatter"):
        lo.visible_volume_scatter = False
    col.objects.link(lo)
    f0, f1, tf = int(C.CUTAWAY_WIN[0]), int(C.CUTAWAY_WIN[1]), int(C.TOTAL_FRAMES)
    for fr, en in ((1, 0.0), (f0 - 1, 0.0), (f0, 1.8), (f1, 1.8), (min(tf, f1 + 1), 0.0), (tf, 0.0)):
        ld.energy = float(en)
        ld.keyframe_insert("energy", frame=int(fr))
    SA.set_fcurve_interp(ld, "CONSTANT", data_paths=("energy",))
    SA.keyframe_visibility(lo, [(f0, f1)], total_frames=tf)
    return lo


def _key_cutaway_hdri_ibl(scene: Any, C: Any, base_str: float = 0.46, cut_str: float = 0.26) -> None:
    """Cut non-camera HDRI sunset IBL -0.8 EV strictly during cutaway (f=560..1065) while keeping sky camera ray untouched."""
    w = getattr(scene, "world", None)
    if w is None or not getattr(w, "node_tree", None):
        return
    nt = w.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None)
    bg_cam = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if out is None or bg_cam is None or not bg_cam.inputs["Color"].is_linked:
        return
    env_sock = bg_cam.inputs["Color"].links[0].from_socket
    bg_ibl = nt.nodes.new("ShaderNodeBackground")
    lp, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(env_sock, bg_ibl.inputs["Color"])
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
    nt.links.new(bg_ibl.outputs["Background"], mx.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], out.inputs["Surface"])
    f0, f1, tf = int(C.CUTAWAY_WIN[0]), int(C.CUTAWAY_WIN[1]), int(C.TOTAL_FRAMES)
    for fr, val in ((1, base_str), (f0 - 1, base_str), (f0, cut_str), (f1, cut_str), (min(tf, f1 + 1), base_str), (tf, base_str)):
        bg_ibl.inputs["Strength"].default_value = float(val)
        bg_ibl.inputs["Strength"].keyframe_insert("default_value", frame=int(fr))
    SA.set_fcurve_interp(nt, "CONSTANT")


def _configure_shutter_and_engine(scene: Any, engine: str, samples: int, animatic: bool, use_8bit: bool) -> str:
    """Key cinema motion-blur shutter (0.55 Bullet-Cam, 0.08 macro cutaway, 0.42 action) & configure engine."""
    scene.render.use_motion_blur = not animatic
    scene.render.motion_blur_shutter = 0.42
    if hasattr(scene.render, "motion_blur_position"):
        scene.render.motion_blur_position = "START"
    for fr, sh in (
        (1, 0.42), (21, 0.42), (22, 0.56), (106, 0.56), (107, 0.42), (359, 0.42),
        (360, 0.16), (402, 0.16), (403, 0.42), (519, 0.42), (520, 0.42), (537, 0.56),
        (559, 0.56), (560, 0.08), (1065, 0.08), (1066, 0.42), (C.TOTAL_FRAMES, 0.42),
    ):
        scene.render.motion_blur_shutter = float(sh)
        scene.render.keyframe_insert("motion_blur_shutter", frame=int(fr))
    SA.set_fcurve_interp(scene, "CONSTANT", data_paths=("render.motion_blur_shutter",))

    scene.render.image_settings.color_depth = "8" if use_8bit else "16"
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0

    req = (engine or "CYCLES").strip().upper()
    avail = [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]
    eng = next((c for c in (req, "BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if c in avail), "CYCLES") if "EEVEE" in req else (req if req in avail else "CYCLES")
    scene.render.engine = eng
    if "EEVEE" in eng and hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = min(max(1, int(samples)), 8) if animatic else max(1, int(samples))
        for k, v in (("use_shadows", True), ("use_raytracing", not animatic), ("shadow_ray_count", 1), ("shadow_step_count", 4)):
            if hasattr(scene.eevee, k):
                setattr(scene.eevee, k, v)
    elif hasattr(scene, "cycles"):
        scene.cycles.samples = max(1, int(samples))
        scene.cycles.max_bounces = max(24, int(scene.cycles.max_bounces))
        scene.cycles.transparent_max_bounces = max(48, int(scene.cycles.transparent_max_bounces))
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"
    return eng


def build_scene(
    samples: int = 36, scale_pct: int = 100, use_8bit: bool = True,
    out_blend: str = "", animatic: bool = False, engine: str = "CYCLES", **kwargs: Any,
) -> dict[str, Any]:
    """Build S3-31 `how-many-bricks-stop-bullet` Day-1 V7 cinema scene (1254f / 20.90s @ 60 fps)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.render.fps = 1, int(C.TOTAL_FRAMES), int(C.FPS)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = int(C.RES_X), int(C.RES_Y), int(scale_pct)
    col = scene.collection

    world_info = ENV31.build_p31_env_props_teardown(scene, col, C)
    _key_cutaway_hdri_ibl(scene, C, base_str=0.46, cut_str=0.26)
    gun = W4C.build_wave4_gun_and_bullet(
        scene, col, C,
        muzzle_pos=C.ACT1_MUZZLE_POS, target_pos=C.ACT1_TARGET_POS,
        shot_frames=(C.EV["shot1_fire"], C.EV["shot2_fire"]),
        rewind_range=(C.EV["rewind_start"], C.EV["rewind_end"]),
        bullet_pos_fn=C.bullet_pos_at, bullet_scale_fn=C.bullet_scale_at,
        bullet_vis_ranges=C.BULLET_VIS_WINS, table_z=C.Z_BENCH, prefix="P31", add_mushroom_sk="Mushroom",
    )
    _enhance_bullet_pancake_mushroom(gun)
    _harmonize_shot1_shot2_glock_lights(gun)
    if (slip := gun.get("slipstream")) is not None:
        SA.keyframe_visibility(slip, [(2, 240), (360, 402), (520, 559)], total_frames=int(C.TOTAL_FRAMES))

    dense_w = [(1, 106), (107, 144), (358, 404), (420, 488), (518, 566), (738, 754), (900, 916), (1004, 1038), (1178, C.TOTAL_FRAMES)]
    cam = W4C.build_wave4_camera(scene, col, C, dense_windows=dense_w, name="Camera_P31")
    P31P.polish_bullet_cam_crown_margin(scene, cam, C)
    # Cut front cutaway lights ~0.8 EV (0.28W/0.24W) + 1.8W 3200K bore cavity fill so dark kiln brick matches f=0559!
    cavity = W4C.build_wave4_macro_cavity_lights(
        scene, col, C.BRICK_CENTER, key_w=0.28, rim_w=0.24, bullet_rim_w=2.4,
        active_range=C.CUTAWAY_WIN, prefix="P31", bullet_tracker=gun["bullet_tracker"],
    )
    cavity["bore_fill"] = _add_bore_cavity_fill_light(scene, col, C)
    hero = W4H.build_wave4_hero_with_headshot(
        scene, col, C,
        hero_pos=C.HERO_POS, archetype="veteran_salt_pepper", shirt_rgb=(0.14, 0.11, 0.075),
        gaze_fn=C.hero_gaze_world_at, expr_beats=C.HERO_EXPR_BEATS, arm_pose_fn=P31P.p31_hero_arm_pose,
        headshot_frame=C.EV["headshot_fire"], cam_obj=cam,
        keep_prop_objs=[world_info["bricks"]["keep_anchor"]], yaw_rad=C.HERO_YAW_RAD,
    )
    P31P.damp_rewind_and_cutaway_rims(C)
    climax = P31P.polish_p31_climax(scene, col, cam, hero, C)

    render_info = W4C.finalize_wave4_render(
        scene, samples=samples, scale_pct=scale_pct, look="AgX - Medium High Contrast", vignette=0.14,
        lift=(0.992, 0.995, 1.004, 1.0), gain=(1.015, 1.006, 0.992, 1.0),
    )
    scene.view_settings.exposure = -0.45
    eng = _configure_shutter_and_engine(scene, engine, samples, animatic, use_8bit)
    scene.frame_end = int(C.TOTAL_FRAMES)
    scene.frame_set(1)
    bpy.context.view_layer.update()

    save_path = out_blend or str(kwargs.get("save_blend", ""))
    if save_path:
        bp = Path(save_path).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    print(
        f"[Build DONE] S3-31 V7 `{C.EPISODE_SLUG}` ({C.TOTAL_FRAMES}f / {C.DURATION_S:.2f}s) "
        f"ray={gun['ray_err_mm']:.4f}mm exp={scene.view_settings.exposure:+.2f} engine={eng} in {time.time() - t0:.1f}s",
        flush=True,
    )
    return {"scene": scene, "env": world_info, "gun": gun, "camera": cam, "cavity": cavity, "hero": hero, "climax": climax, "render": render_info, "engine": eng}


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    toks = [t.strip() for t in csv_str.split(",") if t.strip()]
    return sorted({f for t in toks for f in (range(int(t.split("-", 1)[0]), int(t.split("-", 1)[1]) + 1) if "-" in t else (int(t),)) if 1 <= f <= max_frame})


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build S3-31 how-many-bricks-stop-bullet V7 scene")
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
    ap.add_argument("--output-dir", "--frames-dir", "--out-dir", dest="frames_dir", default="/tmp/p31_bricks_frames")
    args = ap.parse_args(argv)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit, out_blend=args.out_blend, animatic=args.animatic, engine=args.engine)
    if args.dry_run or not (args.qa_frames or args.frames_csv or args.frame > 0):
        return 0
    scene, out_dir = built["scene"], Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = list(C.QA_HERO_FRAMES) if args.qa_frames else ([args.frame] if args.frame > 0 else _parse_frames_csv(args.frames_csv, int(C.TOTAL_FRAMES)))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
