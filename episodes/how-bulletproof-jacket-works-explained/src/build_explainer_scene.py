"""
build_explainer_scene.py — Master Blender 5.3.0 V16 Scene Assembler & 16-Bit PNG CLI Renderer
for `how-bulletproof-jacket-works-explained`:
"How a Bulletproof Jacket Actually Works (All 7 Layers Explained)" (60 fps, 2700 frames, 45.0 s).

V16 Studio Engine Integration:
  - `src/cc0_assets.py`        -> Real 32-bit `.exr` HDRIs, 2K box-projected PBR maps & CC0 `.gltf` range props
  - `src/studio_compositor.py` -> 16-bit PNG (`color_depth='16'`), Blender 5.3 linear `AgX` Fog Glow + 6-blade bokeh
  - `src/studio_physics.py`    -> Baked deterministic 36-shard Voronoi SiC ceramic shatter across Stage 4C Climax!
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import bpy  # type: ignore[import-not-found]

_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_SRC = _SCRIPT_DIR.parents[2] / "src"
for _p in (str(_SCRIPT_DIR), str(_REPO_SRC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ballistics_weapons_asset  # noqa: E402
import characters  # noqa: E402
import cinema_camera  # noqa: E402
import explainer_contract as C  # noqa: E402
import explainer_materials  # noqa: E402
import layers_and_physics_asset  # noqa: E402
import range_env  # noqa: E402
import studio_compositor  # noqa: E402
import studio_physics  # noqa: E402

DEFAULT_PREVIEW_FRAMES: list[int] = [
    1,     # Beat 1A Frame-1 Mute Test: Glock 19 Gen 5 macro
    60,    # Beat 1A Gun Fire: 3-layer muzzle flash + cycling slide
    140,   # Beat 1B Supersonic 9mm bullet-ride / front-3/4 SWAT standoff
    214,   # Beat 1C Point-blank 9mm chest hit + kinetic recoil
    380,   # Beat 2 Mode A Cobalt-Teal: 7-layer floating bench exploding apart
    525,   # Beat 2 Exploded 7-layer peak + golden Kevlar edge-highlight pulse
    790,   # Beat 3 MONEY-SHOT: Supersonic 7,500 m/s stress-wave launching across 252 3D Kevlar yarns
    1020,  # Beat 3 Radial stress-wave engulfing woven golden spiderweb
    1480,  # Beat 4 Side cutaway: mushrooming 9mm + 34mm Roma Plastilina clay dent vs 44mm caliper
    1775,  # Beat 5A 5.56mm M855 green-tip slicing clean through soft Kevlar
    1968,  # Beat 5B 5.56mm hitting raw AR500 steel -> fiery upward spall past witness neck
    2164,  # Beat 6 CLIMAX Dwell: 5.56mm tip erosion sparks on 10mm SiC ceramic plate
    2210,  # Beat 6 CLIMAX Shatter: Baked 36-shard Voronoi SiC shatter cone caught by UHMWPE!
    2580,  # Beat 7 Stage 1 SWAT Operator survivor holding cracked Level IV ceramic plate
    2700,  # Beat 7B Seamless 0.000mm loop-lock return to Frame-1 Glock macro
]


def _get_or_create_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def build_scene(
    samples: int = 16,
    scale_pct: int = 200,
    total_frames: int = C.TOTAL_FRAMES,
    use_16bit_png: bool = True,
) -> bpy.types.Scene:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Configure Blender 5.3.0 Cycles OPTIX + GPU OIDN + 16-bit PNG + AgX linear compositor!
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=total_frames,
        shutter=0.42,
        use_16bit_png=use_16bit_png,
        look="AgX - Punchy",
        exposure=0.0,
    )
    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.18,
        glare_size=0.55,
        glare_strength=0.32,
        dispersion=0.0,  # Zero sclera chromatic fringing across portraits & macro stages!
        vignette_factor=0.14,
    )

    col_env = _get_or_create_collection("01_MultiStage_Proving_Environments")
    col_weapons = _get_or_create_collection("02_Hero_Weapons_Ballistics")
    col_armor = _get_or_create_collection("03_Hero_7Layer_Armor_Physics")
    col_chars = _get_or_create_collection("04_MPFB2_Characters")
    col_cam = _get_or_create_collection("05_Cinema_Camera")

    print("[Scene 1/6] Building Real 2K CC0 PBR & Anti-Toy BSDF Material Library...", flush=True)
    mats = explainer_materials.build_materials()

    print("[Scene 2/6] Building 4 Spatial Stages, 32-Bit EXR HDRI IBL & CC0 Range Props...", flush=True)
    range_env.build_environment(col_env, mats=mats, total_frames=total_frames)

    print("[Scene 3/6] Building Glock 19 Gen 5, 9mm Mushrooming Slug, 5.56mm M855 & Spall FX...", flush=True)
    ballistics_weapons_asset.build_weapons(col_weapons, mats=mats, total_frames=total_frames)

    print("[Scene 4/6] Building 7-Layer Exploded Bench, 252 3D Kevlar Yarns, NIJ Clay & 36-Shard SiC Voronoi...", flush=True)
    layers_and_physics_asset.build_armor_and_physics(col_armor, mats=mats, total_frames=total_frames)

    print("[Scene 5/6] Building 2 Distinct 4K MPFB2 Characters (AgX Warm Skin & Living Acting)...", flush=True)
    characters.build_characters(col_chars, mats=mats, total_frames=total_frames)

    print("[Scene 6/6] Building 7-Beat Cinema Camera (6-Blade Bokeh) & Baking Real Physics...", flush=True)
    cinema_camera.build_camera(col_cam, total_frames=total_frames)

    # Bake deterministic RigidBody Voronoi shatter across Beat 6 (fast headless point-cache bake!)
    studio_physics.bake_all_simulations(frame_start=1, frame_end=total_frames)

    # Zero-downgrade Native-4K Cycles speedups (persistent BVH/textures in GPU VRAM + adaptive sampling + smart bounces)
    scene.render.use_persistent_data = True
    scene.render.image_settings.compression = 15
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.adaptive_min_samples = min(6, max(1, int(samples)))
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.transparent_max_bounces = max(18, int(scene.cycles.transparent_max_bounces))
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[build_explainer_scene] Built V16 Native-4K scene in {time.time() - t0:.1f}s!", flush=True)
    return scene


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description="Build & render how-bulletproof-jacket-works-explained (V16)")
    ap.add_argument("--start-frame", type=int, default=1)
    ap.add_argument("--end-frame", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--frame-step", type=int, default=1)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", type=str, default="")
    ap.add_argument("--preview-frames", type=str, default="")
    ap.add_argument("--save-blend", type=str, default="")
    ap.add_argument("--use-8bit", action="store_true", help="Use 8-bit PNG for ultra-fast QA/draft transfers")
    return ap.parse_args(argv)


def main() -> int:
    args = _parse_args()
    scene = build_scene(
        samples=args.samples,
        scale_pct=args.scale,
        total_frames=C.TOTAL_FRAMES,
        use_16bit_png=not args.use_8bit,
    )

    if args.save_blend:
        Path(args.save_blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=args.save_blend)

    if not args.frames_dir:
        return 0

    out_dir = Path(args.frames_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.preview_frames:
        if args.preview_frames.strip().lower() == "default":
            target_frames = DEFAULT_PREVIEW_FRAMES
        else:
            target_frames = [int(x.strip()) for x in args.preview_frames.split(",") if x.strip()]
    else:
        target_frames = list(range(args.start_frame, args.end_frame + 1, max(1, args.frame_step)))

    skipped = 0
    for f in target_frames:
        fp = out_dir / f"frame_{f:04d}.png"
        if fp.is_file() and fp.stat().st_size > 8192:
            skipped += 1
            continue
        scene.frame_set(f)
        scene.render.filepath = str(fp)
        bpy.ops.render.render(write_still=True)
    if skipped:
        print(f"[build_explainer_scene] Resumed cleanly: skipped {skipped} already-rendered PNGs.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
