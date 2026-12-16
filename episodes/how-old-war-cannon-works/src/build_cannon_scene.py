"""build_cannon_scene.py — Blender 5.3.0 Master Scene Builder for `how-old-war-cannon-works` (<= 240 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cannon_contract as C  # noqa: E402
import cannon_env  # noqa: E402
import cannon_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_cannon_body  # noqa: E402
import hero_cannon_charge_vfx  # noqa: E402
import hero_cannon_xray_vfx  # noqa: E402
import hero_target_debris  # noqa: E402
import hero_target_soldier  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.08
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    stage = _make_empty("Root_WarshipDeck", (0.0, 0.0, 0.0), col)
    hero = _make_empty("Root_NavalCannon_Recoil", (0.0, 0.0, 0.0), col)
    return {
        "stage1": stage,
        "env": stage,
        "hero": hero,
        "cannon": hero,
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-old-war-cannon-works` V2 Blender 5.3.0 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.04,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 4
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.18,
        glare_size=0.52,
        glare_strength=0.34,
        dispersion=0.002,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(cannon_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(cannon_env, "build_environment", "build_env")(col, mats, local_roots)
    body_info = hero_cannon_body.build_hero_cannon_body(col, mats, local_roots)
    charge_vfx = hero_cannon_charge_vfx.build_hero_charge_and_vfx(col, mats, local_roots)
    xray_vfx = hero_cannon_xray_vfx.build_xray_bore_vfx(col, mats, local_roots)
    target_soldier = hero_target_soldier.build_target_redcoat_soldier(col, mats, local_roots)
    target_debris = hero_target_debris.build_target_debris_and_impact_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` V2 assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "body": body_info,
        "charge_vfx": charge_vfx,
        "xray_vfx": xray_vfx,
        "target_soldier": target_soldier,
        "target_debris": target_debris,
        "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in csv_str.split(","):
        tok = tok.strip()
        if not tok:
            continue
        if "-" in tok:
            a, b = tok.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def _hero_ray_targets(f: int) -> list[tuple[str, tuple[float, float, float], tuple[str, ...]]]:
    """Return real per-frame hero targets and strictly allowed target object prefixes (NO carriage/wheel whitelist)."""
    rx = C.carriage_recoil_x(float(f))
    if f == 110:
        return [("bag", (C.powder_bag_x(110.0), -0.069, C.BORE_Z), ("Cannon_PowderBag", "Cannon_PowderGrains"))]
    if f == 340:
        return [
            ("ball", (C.cannonball_pose(340.0)[1], -0.070, C.BORE_Z), ("Cannon_IronBall", "Cannon_Hemp_Wadding")),
            ("brand", C.BRAND_POS, ("Cannon_Brand_Relief", "Cannon_Brand_Plaque")),
        ]
    if f == 545:
        return [("touchhole", (C.TOUCHHOLE_X, 0.004, C.BORE_Z + 0.110), ("Cannon_Touchhole_VentChannel", "Cannon_PrimingPowder", "VFX_Touchhole_", "VFX_MatchEmber", "Cannon_SlowMatch", "Cannon_Linstock_Jaws"))]
    if f == 840:
        return [("breech_gas", (0.22, -0.04, C.BORE_Z), ("VFX_BreechGas_", "VFX_Breech_", "Cannon_PowderBag", "Cannon_PowderGrains", "VFX_Vent_FlameJet"))]
    if f == 1028:
        return [("xray_bore_ball", (C.cannonball_pose(1028.0)[1], 0.0, C.BORE_Z), ("Cannon_Barrel_XRay", "Cannon_IronBall", "VFX_Bore_"))]
    if f == 1054:
        return [
            ("muzzle_solid", (C.MUZZLE_X + rx, -0.02, C.BORE_Z - 0.102), ("Cannon_Barrel_Sealed", "Cannon_IronBall", "VFX_Muzzle_")),
            ("exit_ball", (C.cannonball_pose(1054.0)[1], 0.0, C.BORE_Z), ("Cannon_IronBall", "VFX_Muzzle_")),
        ]
    if f == 1236:
        rd = C.target_ragdoll_state(1236.0)
        by, bz = C.cannonball_yz(1236.0)
        return [
            ("impact_ball", (C.cannonball_pose(1236.0)[1], by, bz), ("Cannon_IronBall", "Hero_Target_Redcoat", "VFX_Impact_", "Debris_")),
            ("redcoat_torso", (C.TARGET_X + rd["dx"] + 0.15, 0.0, C.BORE_Z - 0.15), ("Hero_Target_Redcoat", "Cannon_IronBall", "Debris_", "VFX_Impact_")),
        ]
    return [("brand_recoil", (C.BRAND_POS[0] + rx, C.BRAND_POS[1], C.BRAND_POS[2]), ("Cannon_Brand_Relief", "Cannon_Brand_Plaque", "Cannon_Barrel_Sealed", "VFX_ResidualSmoke_"))]


def _print_dry_run_telemetry(built: dict[str, Any]) -> None:
    import studio_framing_qa as QA

    scene, body, cv, cam = built["scene"], built["body"], built["charge_vfx"], built["camera"]
    cut_b, xray_b, seal_b = body["barrels"]["cutaway"], body["barrels"]["xray"], body["barrels"]["sealed"]
    root, bag, wad, ball, rope = body["root"], cv["bag"], cv["wadding"], cv["ball"], body["rope"]
    pad = body["brand"].parent
    sw, sh = 36.0 * (float(C.RES_X) / float(C.RES_Y)), 36.0
    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| debris={len(built['target_debris']['debris_pieces'])} "
        f"| transparent_bounces={scene.cycles.transparent_max_bounces} | comp={getattr(scene.render, 'compositor_device', 'CPU')} "
        f"| brand={body['brand'].name} tilt={round(pad.rotation_euler.x * 57.2958, 1)}deg ===",
        flush=True,
    )
    occlusions = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        orig = cam.matrix_world.translation
        ray_notes = []
        for label, t_xyz, allowed in _hero_ray_targets(f):
            vec = Vector(t_xyz) - orig
            hit, _, _, _, hobj, _ = scene.ray_cast(deps, orig, vec.normalized(), distance=max(0.05, vec.length + 0.02))
            if not hit or hobj is None or hobj.name.startswith(allowed):
                ray_notes.append(f"{label}:CLEAR({hobj.name if hobj else 'none'})")
            else:
                occlusions += 1
                ray_notes.append(f"{label}:OCCLUDED_BY({hobj.name})")
        if f == 1054 and (seal_b.hide_render or not xray_b.hide_render):
            raise RuntimeError("f=1054 barrel must be 100% solid bronze (seal=True, xray=False)!")
        print(
            f"  [f={f:4d}] cut={not cut_b.hide_render!s:5s} xray={not xray_b.hide_render!s:5s} seal={not seal_b.hide_render!s:5s} "
            f"| bagX={bag.location.x:+.2f}m ballX={ball.location.x:+.2f}m recoilX={root.location.x:+.2f}m "
            f"| {'; '.join(ray_notes)}",
            flush=True,
        )

    # Verify f=1236 Redcoat head & ball NDC and f=1485 full recoiled cannon muzzle NDC <= 0.84
    scene.frame_set(1236)
    bpy.context.view_layer.update()
    rig = built["target_soldier"]["rig"]
    pb_h = rig.pose.bones.get("head")
    head_w = rig.matrix_world @ (0.5 * (pb_h.head + pb_h.tail)) if pb_h else rig.matrix_world.translation
    pose36 = C.camera_pose_at(1236.0)
    hx, hy, hd = QA.project_world_to_ndc(tuple(head_w), pose36["loc"], pose36["tgt"], float(pose36["lens"]), float(pose36["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
    bx36, by36, _ = QA.project_world_to_ndc((ball.location.x, ball.location.y, ball.location.z), pose36["loc"], pose36["tgt"], float(pose36["lens"]), float(pose36["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
    head_ok = (-0.15 <= hx <= 0.60) and (-0.30 <= hy <= 0.55)
    pose85 = C.camera_pose_at(1485.0)
    rx85 = C.carriage_recoil_x(1485.0)
    mx85, my85, _ = QA.project_world_to_ndc((C.MUZZLE_X + rx85, 0.0, C.BORE_Z), pose85["loc"], pose85["tgt"], float(pose85["lens"]), float(pose85["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
    cx85, _, _ = QA.project_world_to_ndc((C.CASCABEL_TIP_X + rx85, 0.0, C.BORE_Z), pose85["loc"], pose85["tgt"], float(pose85["lens"]), float(pose85["roll_deg"]), sensor_h_mm=sh, sensor_w_mm=sw)
    outro_ok = (abs(mx85) <= 0.84) and (abs(cx85) <= 0.84)
    print(
        f"=== F1236 REDCOAT HEAD NDC | head_ndc=({hx:+.3f},{hy:+.3f}) depth={hd:.2f}m | ball_ndc=({bx36:+.3f},{by36:+.3f}) | OK={head_ok} ===\n"
        f"=== F1485 OUTRO FULL CANNON | cascabel_x={cx85:+.3f} muzzle_x={mx85:+.3f} muzzle_y={my85:+.3f} | IN_|X|<=0.84={outro_ok} ===",
        flush=True,
    )
    if not head_ok:
        raise RuntimeError(f"f=1236 Redcoat head NDC ({hx:+.3f},{hy:+.3f}) outside [-0.15..+0.60, -0.30..+0.55]!")
    if not outro_ok:
        raise RuntimeError(f"f=1485 full cannon cascabel={cx85:+.3f} muzzle={mx85:+.3f} outside |NDC X|<=0.84!")

    scene.frame_set(396)
    bpy.context.view_layer.update()
    bag_gap_mm = ((wad.location.x - C.WADDING_LEN_M * 0.5) - (bag.location.x + C.BAG_LEN_M * 0.5)) * 1000.0
    ball_gap_mm = ((ball.location.x - C.BALL_R_M) - (wad.location.x + C.WADDING_LEN_M * 0.5)) * 1000.0
    pad_r_mm = ((pad.location.y ** 2 + (pad.location.z - C.BORE_Z) ** 2) ** 0.5) * 1000.0
    rope_btn_hits = sum(1 for v in rope.data.vertices if v.co.x < -0.175 and ((v.co.y ** 2 + (v.co.z - C.BORE_Z) ** 2) ** 0.5) < 0.056)
    collisions = int(bag_gap_mm < 0.0) + int(ball_gap_mm < 0.0) + int(rope_btn_hits > 0)
    print(
        f"=== CLEARANCES | wad-bag={bag_gap_mm:+.1f}mm wad-ball={ball_gap_mm:+.1f}mm "
        f"| plaque_r={pad_r_mm:.1f}mm | rope_button_hits={rope_btn_hits} "
        f"| collisions={collisions} | ray_occlusions={occlusions} ===",
        flush=True,
    )


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/cannon_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        _print_dry_run_telemetry(built)
        return 0

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames, max_out_f)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    )
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
            fi = int(src_f)
            scene.frame_set(fi, subframe=src_f - fi)
            eff_f = src_f
        else:
            scene.frame_set(f)
            eff_f = float(f)
        scene.render.motion_blur_shutter = 0.55 if 1044.0 <= eff_f <= 1225.0 else (0.42 if 1232.0 <= eff_f <= 1240.0 else 0.48)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
