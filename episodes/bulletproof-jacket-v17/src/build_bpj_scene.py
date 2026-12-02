"""
build_bpj_scene.py — Master Blender 5.3.0 Cycles Scene Assembler for
`bulletproof-jacket-v17`: "How 1 Inch of Armor Stops an AK-47 Bullet"
(38.0 s, 2280 frames @ 60 fps, 9:16 Portrait, V17 Real-Asset & Native-4K Standard).

CLI Usage:
  blender --background --python-exit-code 1 --python src/build_bpj_scene.py -- \
    --preview-frames 1,28,135,245,420,520,860,1210,1480,1710,1920,2130 \
    --samples 16 --scale 67 --frames-dir /tmp/qa_frames --use-8bit
"""
from __future__ import annotations

import argparse
import os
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

import bpj_contract as C  # noqa: E402
import bpj_env  # noqa: E402
import bpj_materials  # noqa: E402
import characters  # noqa: E402
import cinema_camera  # noqa: E402
import hero_armor_weapons_asset  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.06
    obj.location = loc
    col.objects.link(obj)
    return obj


def _create_local_roots(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    """Create local-space root Empties so 100% of procedural shaders bind to TexCoord.Object."""
    z0 = C.STAGE2_CENTER_Z
    roots: dict[str, bpy.types.Object] = {
        "stage2": _make_empty("Root_Stage2_Origin", C.STAGE2_ORIGIN, col),
        "cordura": _make_empty("Root_Cordura", (C.LAYER_X["cordura_shell"], 0.0, z0), col),
        "ceramic": _make_empty("Root_Ceramic", (C.LAYER_X["ceramic_plate"], 0.0, z0), col),
        "kevlar": _make_empty("Root_Kevlar", (C.LAYER_X["kevlar_weave"], 0.0, z0), col),
        "uhmwpe": _make_empty("Root_UHMWPE", (C.LAYER_X["uhmwpe_backer"], 0.0, z0), col),
        "trauma_foam": _make_empty("Root_TraumaFoam", (C.LAYER_X["trauma_foam"], 0.0, z0), col),
        "spacer_mesh": _make_empty("Root_SpacerMesh", (C.LAYER_X["trauma_foam"] + 0.008, 0.0, z0), col),
        "heart": _make_empty("Root_Heart", (C.LAYER_X["beating_heart"], 0.0, z0), col),
        "bone": _make_empty("Root_Bone", (C.LAYER_X["sternum_ribs"], 0.0, z0), col),
        "muzzle_flash": _make_empty("Root_MuzzleFlash", C.AK47_MUZZLE_WORLD, col),
        "peephole": _make_empty("Root_ChestPeephole", C.DEFENDER_CHEST_HIT_WORLD, col),
    }
    return roots


def build_scene(
    samples: int = 16,
    scale_pct: int = 200,
    use_8bit: bool = False,
) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Configure Blender 5.3.0 Cycles OPTIX/CUDA + GPU OIDN + 16-bit PNG + AgX linear optical compositor
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Medium High Contrast",
        exposure=-0.35,
    )
    scene.render.use_persistent_data = True
    scene.cycles.transparent_max_bounces = 20
    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.20,
        glare_size=0.55,
        glare_strength=0.28,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)

    print("[Build 1/5] Building V17 Local-Space PBR Materials...", flush=True)
    mats = bpj_materials.build_all_materials(local_roots)

    print("[Build 2/5] Building Stage 1 Golden-Hour Range & Stage 2 Living-Chest Studio...", flush=True)
    env_info = bpj_env.build_environment_and_lighting(col)

    print("[Build 3/5] Building Real Blendkit Weapons, 36-Shard Voronoi Ceramic, 260-Spline Kevlar & Real HRA/Z-Anatomy...", flush=True)
    assets_info = hero_armor_weapons_asset.build_hero_assets(col, mats, local_roots)

    print("[Build 4/5] Building Real PKO Studio 4K Rigify Defender & Shooter + Beat 1C Chest Peephole...", flush=True)
    chars_info = characters.build_characters(col, local_roots["peephole"])

    print("[Build 5/5] Building Cinema Camera (6-Blade Bokeh, Hard-Cut CONSTANT Keys, Impact Shake)...", flush=True)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] Scene assembled cleanly in {time.time() - t0:.1f}s!", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "assets": assets_info,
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
    ap = argparse.ArgumentParser(description="Build and render bulletproof-jacket-v17 in Blender 5.3.0 Cycles.")
    ap.add_argument("--preview-frames", default="", help="Comma-separated frame list (e.g. '1,28,135')")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/bpj_v17_frames")
    ap.add_argument("--use-8bit", action="store_true", help="Write 8-bit PNGs (used for 720p draft/QA)")
    ap.add_argument("--save-blend", default="", help="Optional path to save .blend file")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]

    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Build] Saved .blend -> {bp}", flush=True)

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.preview_frames:
        flist = _parse_frames_csv(args.preview_frames)
    else:
        flist = list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))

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
