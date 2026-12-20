"""build_pan_scene.py — Blender 5.3.0 Master Scene Assembler for S3-07 `can-frying-pan-stop-bullet` (<= 240 lines)."""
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
import hero_skillet  # noqa: E402
import hero_spall_vfx  # noqa: E402
import pan_contract as C  # noqa: E402
import pan_env  # noqa: E402
import pan_materials  # noqa: E402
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
        "pan": _make_empty("Root_CastIron_Pan", (0.0, 0.0, 0.0), col),
        "vise": _make_empty("Root_Machinist_Vise", (0.0, 0.0, 0.0), col),
        "bench": _make_empty("Root_ButcherBlock_Bench", (0.0, 0.0, C.Z_BENCH_TOP), col),
        "bullet": _make_empty("Root_Bullet_9mm", (C.BULLET_SPAWN_X, 0.0, 0.0), col),
        "spall": _make_empty("Root_Spall_VFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-07 `can-frying-pan-stop-bullet` Blender 5.3 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.55,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 12
    scene.cycles.max_bounces = 16
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=2.10,
        glare_size=0.48,
        glare_strength=0.18,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = pan_materials.build_materials(local_roots)
    env_info = pan_env.build_environment(col, mats, local_roots)
    skillet_info = hero_skillet.build_hero_skillet(col, mats, local_roots)
    spall_info = hero_spall_vfx.build_hero_spall_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "skillet": skillet_info,
        "spall": spall_info,
        "camera": cam_obj,
    }


def _audit_raycast_and_telemetry(built: dict[str, Any]) -> int:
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
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg, orig, vec.normalized(), distance=max(0.05, vec.length - 0.03))
        occluded = bool(hit and hit_obj is not None and not hit_obj.name.startswith(("Hero_", "Brand_")))
        if occluded:
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
        bx = b_root.matrix_world.translation.x
        cam_p = cam.matrix_world.translation
        print(
            f"  [f={f:4d}] sub={pose['subshot']:24s} bullet_x={bx:+.4f} veins={C.stress_vein_progress(f):.2f} "
            f"rim={C.rim_glow_intensity(f):.2f} spall={C.spall_progress(f):.2f} "
            f"cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f})",
            flush=True,
        )
    print(f"=== DRY-RUN QA GATE: ray_occlusions={ray_occlusions} ===", flush=True)
    return 0 if ray_occlusions == 0 else 1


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
    ap.add_argument("--frames-dir", default="/tmp/pan_frames")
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
        return _audit_raycast_and_telemetry(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.preview_frames:
        frames = _parse_frames_csv(args.preview_frames, C.TOTAL_FRAMES)
    else:
        n_out = int(round(args.frame_end / ratio))
        frames = [max(1, min(C.TOTAL_FRAMES, int(round(1 + (i - 1) * ratio)))) for i in range(args.frame_start, n_out + 1)]

    for idx, fi in enumerate(frames, start=1):
        scene.frame_set(fi)
        out_name = f"frame_{fi:04d}.png" if args.preview_frames else f"frame_{args.frame_start + idx - 1:04d}.png"
        scene.render.filepath = str(out_dir / out_name)
        bpy.ops.render.render(write_still=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
