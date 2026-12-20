"""build_waterjugs_scene.py — Blender 5.3.0 Master Scene Assembler for S3-05 `how-many-water-jugs-stop-bullet` V2 (<= 290 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import hero_bullets_shatter  # noqa: E402
import hero_hydro_splash  # noqa: E402
import hero_hydro_vfx  # noqa: E402
import hero_water_jugs  # noqa: E402
import studio_compositor  # noqa: E402
import waterjugs_contract as C  # noqa: E402
import waterjugs_env  # noqa: E402
import waterjugs_materials  # noqa: E402
import waterjugs_qa_audit  # noqa: E402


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
        "stage": _make_empty("Root_DesertStage", (0.0, 0.0, 0.0), col),
        "rack": _make_empty("Root_DualTierRack", (0.0, 0.0, 0.0), col),
        "jugs": _make_empty("Root_WaterJugs", (0.0, 0.0, 0.0), col),
        "bullet_556": _make_empty("Root_Bullet_556", (-0.68, 0.0, C.Z_TOP_LINE), col),
        "bullet_9mm": _make_empty("Root_Bullet_9mm", (-0.51, 0.0, C.Z_BOT_LINE), col),
        "vfx": _make_empty("Root_HydroVFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full S3-05 `how-many-water-jugs-stop-bullet` V6 Blender 5.3 Cycles AgX Mode C scene."""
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
    scene.cycles.transparent_max_bounces, scene.cycles.transmission_bounces, scene.cycles.max_bounces = 32, 24, 32
    scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces, scene.cycles.volume_bounces = 4, 12, 0
    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.95, glare_size=0.45, glare_strength=0.14, dispersion=0.0, vignette_factor=0.08)

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = waterjugs_materials.build_materials(local_roots)
    env_info = waterjugs_env.build_environment(col, mats, local_roots)
    jugs_info = hero_water_jugs.build_hero_water_jugs(col, mats, local_roots)
    bullets_info = hero_bullets_shatter.build_hero_bullets_and_shatter(col, mats, local_roots)
    vfx_info = hero_hydro_vfx.build_hero_hydro_vfx(col, mats, local_roots)
    splash_info = hero_hydro_splash.build_hero_hydro_splash(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1); bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` V6 assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "jugs": jugs_info, "bullets": bullets_info, "vfx": vfx_info, "splash": splash_info, "camera": cam_obj,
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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/waterjugs_frames")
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
        return waterjugs_qa_audit.run_dry_run_telemetry(built)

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
