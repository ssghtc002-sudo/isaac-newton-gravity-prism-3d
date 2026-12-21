"""build_dollars_scene.py — Blender 5.3.0 Master Scene Assembler for S3-01 `how-many-dollar-bills-stop-bullet` V3 (<= 320 lines)."""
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

import cinema_camera  # noqa: E402
import dollars_contract as C  # noqa: E402
import dollars_env  # noqa: E402
import dollars_materials  # noqa: E402
import dollars_scene_audit as AUDIT  # noqa: E402
import hero_bullet_vfx  # noqa: E402
import hero_clamp_and_bills  # noqa: E402
import hero_depth_caliper  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.025
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage": _make_empty("Root_Stage", (0.0, 0.0, 0.0), col),
        "bench": _make_empty("Root_WalnutBench", (C.STACK_CX, 0.46, C.Z_BENCH_TOP), col),
        "clamp": _make_empty("Root_SteelClamp", (0.0, 0.0, 0.0), col),
        "bills": _make_empty("Root_DollarBrick", (0.0, 0.0, 0.0), col),
        "bullet": _make_empty("Root_Bullet_9mm", (C.BULLET_SPAWN_X, 0.0, 0.0), col),
        "vfx": _make_empty("Root_ConfettiVFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-01 `how-many-dollar-bills-stop-bullet` Blender 5.3 Cycles AgX Mode A V4 scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.50, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 16
    scene.cycles.max_bounces = 24
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 10
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=2.20, glare_size=0.45, glare_strength=0.14, dispersion=0.0, vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = dollars_materials.build_materials(local_roots)
    env_info = dollars_env.build_environment(col, mats)
    clamp_bills = hero_clamp_and_bills.build_hero_clamp_and_bills(col, mats, local_roots)
    caliper_info = hero_depth_caliper.build_depth_caliper(col, mats, local_roots)
    bullet_vfx = hero_bullet_vfx.build_hero_bullet_and_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` V7 assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "clamp_bills": clamp_bills, "caliper": caliper_info, "bullet_vfx": bullet_vfx, "camera": cam_obj,
    }


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    b_root = built["local_roots"]["bullet"]
    mush_sk = built["bullet_vfx"]["deforming"]["mushroom_sk"]
    bulge_sk = built["clamp_bills"]["cutaway"]["bulge_sk"]
    cav_obj = built["clamp_bills"]["cutaway"]["cavity"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | "
        f"{len(built['materials'])} mats | transparent_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        bx = b_root.matrix_world.translation.x
        cav_x = cav_obj.matrix_world.translation.x + cav_obj.scale.x
        cam_p = cam.matrix_world.translation
        hl = C.fiber_highlight_weights(float(f))
        print(
            f"  [f={f:4d}] bullet_x={bx:+.4f} (bill={C.bullet_bill_depth(float(f)):5.1f}) cav_end={cav_x:+.4f} "
            f"mush={mush_sk.value:.2f} bulge={bulge_sk.value:.2f} hl=({hl['cotton']:.2f}/{hl['linen']:.2f}/{hl['wrap']:.2f}) "
            f"g4/5/6=({C.scale_mark_glow(400, float(f)):.1f}/{C.scale_mark_glow(500, float(f)):.1f}/{C.scale_mark_glow(600, float(f)):.1f}) "
            f"cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f})",
            flush=True,
        )
    errs, ray_occlusions = AUDIT.audit_scene_invariants(built)
    print(f"=== DRY-RUN QA GATE: invariant_errs={len(errs)} {errs} | ray_occlusions={ray_occlusions} ===", flush=True)
    return 0 if (not errs and ray_occlusions == 0) else 1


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
    ap.add_argument("--frames-dir", default="/tmp/dollars_frames")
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
        return _print_dry_run_telemetry(built)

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
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
