"""
build_vest_scene.py — Master Blender 5.3.0 Cycles Scene Assembler for
`how-bulletproof-vest-works` V5 30s Cinema Master: "How a Bulletproof Vest Works"
(30.0 s, 1800 frames @ 60 fps, 9:16 Portrait, Clean Sky-Blue Studio & Native-4K Standard).

CLI Usage:
  blender --background --python-exit-code 1 --python src/build_vest_scene.py -- \
    --preview-frames 18,36,130,205,258,460,670,815,905,1120,1455,1585 \
    --samples 20 --scale 100 --frames-dir /tmp/qa_frames --use-8bit
"""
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

import characters  # noqa: E402
import cinema_camera  # noqa: E402
import hero_gun_and_layers  # noqa: E402
import studio_compositor  # noqa: E402
import vest_contract as C  # noqa: E402
import vest_env  # noqa: E402
import vest_materials  # noqa: E402


def build_scene(
    samples: int = 16,
    scale_pct: int = 200,
    use_8bit: bool = False,
    active_frames: list[int] | None = None,
) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Configure Blender 5.3.0 Cycles OPTIX/CUDA + GPU OIDN + 16-bit PNG (or 8-bit) + AgX
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.38,
        use_16bit_png=(not use_8bit),
        look="AgX - Medium High Contrast",
        exposure=0.0,
    )
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = int(scale_pct)
    scene.render.fps = C.FPS
    scene.frame_start = 1
    scene.frame_end = C.TOTAL_FRAMES
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.38
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 16
    studio_compositor.apply_native_4k_cycles_turbo(scene, scale_pct)

    # Clean, bright sky-blue studio AgX linear optical compositor (zero sclera CA, crisp highlights)
    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.35,
        glare_size=0.50,
        glare_strength=0.20,
        dispersion=0.0,
        vignette_factor=0.06,
        shadow_lift_rgba=(0.995, 0.998, 1.005, 1.0),
        highlight_gain_rgba=(1.010, 1.005, 1.000, 1.0),
    )

    print("[Build 1/5] Building Clean Studio PBR Materials...", flush=True)
    mats = vest_materials.build_all_materials()

    print("[Build 2/5] Building Sky-Blue Studio World & Soft Daylight Lighting...", flush=True)
    env_info = vest_env.build_studio_lighting()

    stage2_lo = C.BEATS["beat3_layers_labels"][0]  # 295
    stage2_hi = C.BEATS["beat5_net_stop"][1]       # 1206
    skip_stage2 = (
        active_frames is not None
        and 0 < len(active_frames) <= 12
        and not any(stage2_lo <= f <= stage2_hi for f in active_frames)
    )
    if skip_stage2:
        print(
            f"[Build 3/5] Building Glock, Bullets & Vest Crater "
            f"(Smart QA Skip: Stage 2 f={stage2_lo}..{stage2_hi} unused)...",
            flush=True,
        )
        col = bpy.data.collections.new("Hero_Props_Collection")
        bpy.context.scene.collection.children.link(col)
        props_info = {
            "collection": col,
            "glock": hero_gun_and_layers.build_hero_glock(col, mats),
            "bullets": hero_gun_and_layers.build_bullets(col, mats),
            "layers": {},
            "vest_crater": hero_gun_and_layers.build_officer_vest_crater(col, mats),
            "swallow_blast": hero_gun_and_layers.build_swallow_blast_vfx(col, mats),
        }
    else:
        print("[Build 3/5] Building Real 4K Blendkit Glock 9mm, Copper Bullet & 6-Layer Kevlar Stack...", flush=True)
        props_info = hero_gun_and_layers.build_all_hero_props(mats)

    print("[Build 4/5] Building AAA Officer (Vest), Shooter Hand Grip & Beat 6 Heroic Slug Handoff...", flush=True)
    chars_info = characters.build_characters(gun_info=props_info["glock"])
    handoff_info = hero_gun_and_layers.attach_beat6_heroic_slug_handoff(
        props_info["bullets"]["beat6_lodged"],
        chars_info["target_rig"],
        chars_info["target_root"],
    )
    import hg_vest_crater  # noqa: E402
    hg_vest_crater.sync_crater_beat6_anchor(
        props_info.get("vest_crater", {}).get("root"),
        handoff_info.get("lodged_base"),
    )

    print("[Build 5/5] Building Cinema Camera (6-Blade Bokeh, Hard-Cut CONSTANT Keys, Recoil Shake)...", flush=True)
    cam_obj = cinema_camera.build_cinema_camera()
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] Scene assembled cleanly in {time.time() - t0:.1f}s!", flush=True)
    return {
        "scene": scene,
        "materials": mats,
        "env": env_info,
        "props": props_info,
        "characters": chars_info,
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
    ap = argparse.ArgumentParser(description="Build and render how-bulletproof-vest-works in Blender 5.3.0 Cycles.")
    ap.add_argument("--preview-frames", default="", help="Comma-separated frame list (e.g. '18,36,130,205')")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/how_bulletproof_vest_works_frames")
    ap.add_argument("--use-8bit", action="store_true", help="Write 8-bit PNGs (used for draft/QA)")
    ap.add_argument("--save-blend", default="", help="Optional path to save .blend file")
    args = ap.parse_args(argv)

    if args.preview_frames:
        flist = _parse_frames_csv(args.preview_frames)
    else:
        flist = list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))

    active_frames = flist if (args.preview_frames and len(flist) <= 12 and not args.save_blend) else None
    built = build_scene(
        samples=args.samples,
        scale_pct=args.scale,
        use_8bit=args.use_8bit,
        active_frames=active_frames,
    )
    scene = built["scene"]

    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Build] Saved .blend -> {bp}", flush=True)

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    t_r0 = time.time()
    for idx, f in enumerate(flist, start=1):
        tf = time.time()
        scene.frame_set(f)
        out_path = out_dir / f"frame_{f:04d}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        if idx == 1 or idx % 10 == 0 or idx == len(flist):
            print(
                f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - tf:.1f}s; elapsed {time.time() - t_r0:.1f}s)",
                flush=True,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
