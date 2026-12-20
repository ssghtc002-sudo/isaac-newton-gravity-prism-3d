"""build_gastank_scene.py — Blender 5.3.0 Master Scene Assembler for S3-10 `shoot-car-gas-tank-explode` (<= 220 lines)."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
import time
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

import cinema_camera  # noqa: E402
import gastank_contract as C  # noqa: E402
import gastank_env  # noqa: E402
import gastank_materials  # noqa: E402
import hero_fuel_vfx  # noqa: E402
import hero_gastank  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "tank": _make_empty("Root_GasTank", (0.0, 0.0, 0.0), col),
        "bullet": _make_empty("Root_Bullet_9mm", (C.BULLET_SPAWN_X, C.HOLE_Y, C.HOLE_Z), col),
        "wake": _make_empty("Root_Bullet_Wake", (C.BULLET_SPAWN_X, C.HOLE_Y, C.HOLE_Z), col),
        "puddle": _make_empty("Root_Gasoline_Puddle", C.PUDDLE_CENTER, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-10 `shoot-car-gas-tank-explode` Blender 5.3 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.55, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.transmission_bounces = 16
    scene.cycles.max_bounces = 24
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    # Blender 5.3 CPU compositor (`scene.compositing_node_group`), warm golden-hour AgX grade, zero closeup CA
    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.85, glare_size=0.52, glare_strength=0.16,
        dispersion=0.0, vignette_factor=0.14,
        shadow_lift_rgba=(0.985, 0.990, 1.008, 1.0), highlight_gain_rgba=(1.032, 1.012, 0.980, 1.0),
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = gastank_materials.build_materials(local_roots)
    env_info = gastank_env.build_environment(col, mats, local_roots)
    tank_info = hero_gastank.build_hero_gastank(col, mats, local_roots)
    vfx_info = hero_fuel_vfx.build_hero_fuel_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "tank": tank_info, "vfx": vfx_info, "camera": cam_obj,
    }


def _audit_dry_run(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    b_root = built["local_roots"]["bullet"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | "
        f"{len(built['materials'])} mats | transparent_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )
    ray_occlusions = 0
    cut_dists: dict[int, tuple[float, float, float]] = {}
    tank_ctr = Vector(C.TANK_CENTER)
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        dist = vec.length
        if f in (408, 540, 695):
            cut_dists[f] = (dist, (tank_ctr - orig).length, abs(orig.y))
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, dist - 0.04))
        if hit and hit_obj is not None and not hit_obj.name.startswith("Hero_"):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        bp = b_root.matrix_world.translation
        print(
            f"  [f={f:4d}] bullet=({bp.x:+.3f},{bp.y:+.3f},{bp.z:+.3f}) cut={C.cutaway_open_factor(f):.2f} "
            f"liq_hi={C.liquid_highlight_factor(f):.2f} vap_hi={C.vapor_highlight_factor(f):.2f} "
            f"leak={C.leak_stream_progress(f):.2f} pud_r={C.puddle_radius_at(f):.3f}m "
            f"cam=({orig.x:+.3f},{orig.y:+.3f},{orig.z:+.3f}) d_tgt={dist:.3f}m",
            flush=True,
        )
    # Verify monotonic cutaway camera distance (0408 >= 0540 >= 0695) & unobstructed f=695 bullet placement
    d408, d540, d695 = cut_dists[408], cut_dists[540], cut_dists[695]
    mono_ok = (d408[0] >= d540[0] >= d695[0]) and (d408[1] >= d540[1] >= d695[1]) and (d408[2] >= d540[2] >= d695[2])
    scene.frame_set(695)
    bpy.context.view_layer.update()
    bp695 = b_root.matrix_world.translation
    int_w = (C.TANK_X1 - 0.011) - (C.TANK_X0 + 0.011)
    x_pct = 100.0 * (bp695.x - (C.TANK_X0 + 0.011)) / int_w
    base_x = bp695.x - C.BULLET_LEN
    bul_ok = (60.0 <= x_pct <= 68.0) and (base_x > -0.020) and (bp695.x < C.BAFFLE_X - 0.04) and (bp695.y < -0.09) and (bp695.z < 0.855)
    print(
        f"=== CUTAWAY MONOTONIC: {mono_ok} (d_tgt {d408[0]:.3f}>={d540[0]:.3f}>={d695[0]:.3f}m | "
        f"|y| {d408[2]:.3f}>={d540[2]:.3f}>={d695[2]:.3f}m) ===",
        flush=True,
    )
    print(
        f"=== F695 BULLET UNOBSTRUCTED: {bul_ok} (X={bp695.x:+.3f}m [{x_pct:.1f}% width], base={base_x:+.3f}m > pump -0.042m, "
        f"Y={bp695.y:+.3f}m < pump +0.022m, Z={bp695.z:+.3f}m < float 0.871m) ===",
        flush=True,
    )
    print(f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} ===", flush=True)
    return 0 if (ray_occlusions == 0 and mono_ok and bul_ok) else 1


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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/gastank_frames")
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
        return _audit_dry_run(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    if args.preview_frames:
        frames = _parse_frames_csv(args.preview_frames, C.TOTAL_FRAMES)
    elif ratio > 1.0:
        n_out = int(round(C.DURATION_S * args.render_fps))
        frames = [max(1, min(C.TOTAL_FRAMES, int(round(1 + (i - 1) * ratio)))) for i in range(1, n_out + 1)]
        frames = [f for f in frames if args.frame_start <= f <= args.frame_end]
    else:
        frames = list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))

    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for idx, f in enumerate(frames, start=1):
        scene.frame_set(f)
        out_name = f"frame_{idx:05d}.png" if (ratio > 1.0 and not args.preview_frames) else f"frame_{f:05d}.png"
        scene.render.filepath = str(out_dir / out_name)
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
