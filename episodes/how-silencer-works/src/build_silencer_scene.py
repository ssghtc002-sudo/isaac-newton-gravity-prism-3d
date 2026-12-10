"""build_silencer_scene.py — 9-Step Blender 5.3.0 Master Scene Assembler for `how-silencer-works` (<= 220 lines)."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import hero_pistol  # noqa: E402
import hero_suppressor  # noqa: E402
import hero_vfx  # noqa: E402
import silencer_contract as C  # noqa: E402
import silencer_env  # noqa: E402
import silencer_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "suppressor": _make_empty("Root_Suppressor", (C.SUPP_START_X, 0.0, 0.0), col),
    }


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # Step 1

    scene = studio_compositor.configure_16bit_agx_render(  # Step 2
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.05,
    )
    scene.render.use_persistent_data = True
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.15
    scene.cycles.volume_max_steps = 64

    studio_compositor.setup_agx_compositor(  # Step 3
        mode="cinema",
        glare_threshold=1.35,
        glare_size=0.48,
        glare_strength=0.26,
        dispersion=0.0,
        vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)                                         # Step 4
    mats = silencer_materials.build_all_materials(local_roots)                     # Step 5
    env_info = silencer_env.build_environment_and_lighting(col, mats, local_roots) # Step 6
    pistol_info = hero_pistol.build_hero_pistol(col, mats, local_roots)            # Step 7a
    supp_info = hero_suppressor.build_hero_suppressor(col, mats, local_roots)      # Step 7b
    vfx_info = hero_vfx.build_hero_vfx(col, mats, local_roots)                     # Step 7c
    cam_obj = cinema_camera.build_cinema_camera(col)                               # Step 9
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "pistol": pistol_info,
        "suppressor": supp_info,
        "vfx": vfx_info,
        "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str) -> list[int]:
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
    return sorted(set(f for f in out if 1 <= f <= C.TOTAL_FRAMES))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/silencer_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))
    )
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
