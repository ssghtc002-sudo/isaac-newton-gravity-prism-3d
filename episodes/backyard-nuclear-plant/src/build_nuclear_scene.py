"""
Master Scene Integrator for Episode:
"How a Hole in Your Yard Becomes a Nuclear Power Plant" (15.0 s @ 60 fps, 900 frames).

Unifies all specialist 3D modules strictly from `nuclear_contract.py`:
  1. `nuclear_materials.py`  — CC0 2K Box-projected PBR & Cycles volumetric/optical shaders
  2. `backyard_env.py`       — Mode C sunny suburban daylight HDRI, mowed striped lawn cutaway pit & houses
  3. `nuclear_assets.py`     — Cutaway RPV, U-tube steam generator, turbine, containment dome,
                               Cherenkov spent-fuel pool, hyperbolic cooling tower, CC0 garden gnome & power grid
  4. `cinema_camera.py`      — 9:16 portrait 6-blade bokeh cinema camera driven 100% by contract
  5. `studio_compositor.py`  — 16-bit PNG + Blender 5.3.0 Cycles OPTIX/OIDN + scene-referred AgX Fog Glow

CLI Flags:
  --start-frame       First frame to render (default: 1)
  --end-frame         Last frame to render (default: 900)
  --frame-step        Frame stride (default: 1; use 2 for 30 fps draft previews)
  --preview-frames    Comma-separated exact frame list (e.g. 1,68,140,225,285,435,595,675,850)
  --samples           Cycles samples per pixel (default: 16)
  --scale             Resolution percentage (100=1080x1920, 200=2160x3840 Native 4K; default: 100)
  --frames-dir        Directory for 16-bit PNG frames (`frame_{f:04d}.png`)
  --save-blend        Optional output path to save the assembled `.blend` file
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
EPISODE_DIR = SCRIPT_DIR.parent
REPO_ROOT = EPISODE_DIR.parent.parent

for _p in (str(SCRIPT_DIR), str(REPO_ROOT / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import nuclear_contract as C  # noqa: E402

try:
    import bpy  # type: ignore[import-not-found]
except ImportError:
    bpy = None  # type: ignore[assignment]

if bpy is not None:
    import backyard_env  # noqa: E402
    import cinema_camera  # noqa: E402
    import nuclear_assets  # noqa: E402
    import nuclear_materials  # noqa: E402
    import studio_compositor  # noqa: E402
else:
    backyard_env = None  # type: ignore[assignment]
    cinema_camera = None  # type: ignore[assignment]
    nuclear_assets = None  # type: ignore[assignment]
    nuclear_materials = None  # type: ignore[assignment]
    studio_compositor = None  # type: ignore[assignment]

FPS: int = C.FPS
TOTAL_FRAMES: int = C.TOTAL_FRAMES

DEFAULT_PREVIEW_FRAMES: tuple[int, ...] = (
    1,    # Beat 1A: Frame-1 Mute Test (cutaway backyard pit + uranium core)
    68,   # Beat 1A: Control rods lock into reactor core
    140,  # Beat 1B: Cutaway U-tube steam generator -> spinning turbine
    225,  # Beat 1C: Pipe flange vapor burst peak
    285,  # Beat 1C: 4-ft concrete containment dome sealed down
    435,  # Beat 2:  Hero Money-Shot — Cherenkov electric-blue spent-fuel pool
    595,  # Beat 3A: Hyperbolic cooling tower locked + rising white steam plume
    675,  # Beat 3B: CC0 Garden Gnome + glowing fingertip UO2 pellet vs coal pile
    850,  # Beat 4:  Grand crane pullback — full backyard nuclear plant & lit town
)


def _require_bpy() -> None:
    if bpy is None:
        raise RuntimeError(
            "Blender 'bpy' module is required to build or render the scene; "
            "run via: blender --background --python src/build_nuclear_scene.py -- ..."
        )


def _make_collection(name: str) -> Any:
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def build_master_scene(
    samples: int = 16,
    scale: int = 100,
    device: str = "",
) -> dict[str, Any]:
    """Assemble the complete 900-frame Backyard Nuclear Plant Blender 5.3.0 scene."""
    _require_bpy()
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Configure 16-bit PNG + Cycles OPTIX/GPU OIDN + AgX - Punchy & linear optical compositor
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=True,
        look="AgX - Punchy",
        exposure=0.05,
    )
    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.15,
        glare_size=0.55,
        glare_strength=0.35,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    # Allow volumetric sunlit scattering for white steam plume & pipe vapor bursts
    scene.cycles.volume_bounces = max(2, int(getattr(scene.cycles, "volume_bounces", 2)))
    scene.cycles.transparent_max_bounces = max(18, int(scene.cycles.transparent_max_bounces))

    if device and device.upper() == "CPU":
        scene.cycles.device = "CPU"
        if hasattr(scene.cycles, "denoising_use_gpu"):
            try:
                scene.cycles.denoising_use_gpu = False
            except Exception:  # noqa: BLE001
                pass

    col_env = _make_collection("01_Backyard_Env")
    col_plant = _make_collection("02_Nuclear_Plant_Assets")
    col_scale = _make_collection("03_Gnome_Scale_And_Grid")
    col_cam = _make_collection("04_Cinema_Camera")

    print("[Scene 1/5] Building CC0 2K Box-Projected PBR & Optical/Volumetric Material Library...", flush=True)
    mats = nuclear_materials.build_all_materials()

    print("[Scene 2/5] Building Mode C Sunny Backyard HDRI, Cutaway Lawn Pit, Suburban Houses & CC0 Trees...", flush=True)
    backyard_env.setup_daylight_world_and_lights(col_env)
    backyard_env.build_lawn_and_cutaway_pit(mats, col_env)
    env_ctx = backyard_env.build_backyard_context(mats, col_env)
    pole_anchors = env_ctx["pole_anchors"]

    print("[Scene 3/5] Building Cutaway RPV, U-Tube Steam Gen, Turbine, Containment Dome, Cherenkov Pool & Tower...", flush=True)
    rpv = nuclear_assets.build_reactor_vessel(mats, col_plant)
    steam_gen = nuclear_assets.build_steam_generator_and_burst(mats, col_plant)
    turbine = nuclear_assets.build_turbine_and_diesel_gen(mats, col_plant)
    dome = nuclear_assets.build_containment_dome(mats, col_plant)
    pool = nuclear_assets.build_spent_fuel_pool(mats, col_plant)
    tower = nuclear_assets.build_cooling_tower(mats, col_plant)

    print("[Scene 4/5] Building CC0 Garden Gnome Pellet-vs-Coal Macro & Security Fence / Town Power Grid...", flush=True)
    gnome = nuclear_assets.build_gnome_and_fuel_scale(mats, col_scale)
    grid = nuclear_assets.build_security_fence_and_power_grid(mats, col_scale, pole_anchors)

    print("[Scene 5/5] Building 9:16 Portrait 6-Blade Bokeh Cinema Camera Rig...", flush=True)
    cam_obj = cinema_camera.build_cinema_camera(col_cam)

    scene.camera = cam_obj
    scene.frame_set(1)
    bpy.context.view_layer.update()

    print(
        f"[Master] Scene built in {time.time() - t0:.1f}s | "
        f"device={scene.cycles.device} | scale={scale}% ({int(1080 * scale // 100)}x{int(1920 * scale // 100)}) | "
        f"samples={samples} | 16-bit PNG",
        flush=True,
    )
    return {
        "materials": mats,
        "env": env_ctx,
        "rpv": rpv,
        "steam_gen": steam_gen,
        "turbine": turbine,
        "dome": dome,
        "pool": pool,
        "tower": tower,
        "gnome": gnome,
        "grid": grid,
        "camera": cam_obj,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    if argv is None:
        if "--" in sys.argv:
            argv = sys.argv[sys.argv.index("--") + 1 :]
        elif bpy is None:
            argv = sys.argv[1:]
        else:
            argv = []

    p = argparse.ArgumentParser(
        description=f"Build & Render '{C.EPISODE_TITLE}' ({C.FPS}fps, {C.TOTAL_FRAMES} frames)"
    )
    p.add_argument("--start-frame", type=int, default=1, help="First frame to render (1-indexed)")
    p.add_argument("--end-frame", type=int, default=TOTAL_FRAMES, help="Last frame to render (inclusive)")
    p.add_argument("--frame-step", type=int, default=1, help="Frame stride (default: 1)")
    p.add_argument(
        "--preview-frames",
        type=str,
        default="",
        help="Comma-separated exact frame list (e.g. 1,68,140,225,285,435,595,675,850)",
    )
    p.add_argument("--frames", type=str, default="", help="Alias for --preview-frames")
    p.add_argument("--preview", action="store_true", help="Render default 9-frame beat QA set")
    p.add_argument("--samples", type=int, default=16, help="Cycles samples per pixel (default: 16)")
    p.add_argument("--scale", type=int, default=100, help="Resolution percentage (default: 100)")
    p.add_argument("--frames-dir", type=str, default="/tmp/nuclear_frames", help="Output directory for 16-bit PNGs")
    p.add_argument("--save-blend", type=str, default="", help="Optional path to save .blend file")
    p.add_argument("--device", type=str, default="", help="Optional device override (e.g. CPU)")
    p.add_argument("--no-render", action="store_true", help="Build scene (and optionally --save-blend) without rendering")
    return p.parse_args(argv)


def resolve_frame_list(args: argparse.Namespace) -> list[int]:
    csv_spec = (args.preview_frames or args.frames or "").strip()
    if csv_spec:
        frames: list[int] = []
        seen: set[int] = set()
        for token in csv_spec.split(","):
            tok = token.strip()
            if not tok:
                continue
            f_num = int(tok)
            if not (1 <= f_num <= TOTAL_FRAMES):
                raise ValueError(f"Frame {f_num} out of range 1..{TOTAL_FRAMES}")
            if f_num not in seen:
                seen.add(f_num)
                frames.append(f_num)
        return frames

    if args.preview:
        return list(DEFAULT_PREVIEW_FRAMES)

    start_f = max(1, int(args.start_frame))
    end_f = min(TOTAL_FRAMES, int(args.end_frame))
    step_f = max(1, int(args.frame_step))
    if end_f < start_f:
        return []
    return list(range(start_f, end_f + 1, step_f))


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    _require_bpy()

    build_master_scene(
        samples=args.samples,
        scale=args.scale,
        device=args.device,
    )

    if args.save_blend:
        blend_path = Path(args.save_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[Master] Saved .blend -> {blend_path}", flush=True)

    if args.no_render:
        return

    frames = resolve_frame_list(args)
    os.makedirs(args.frames_dir, exist_ok=True)
    scene = bpy.context.scene

    for f in frames:
        t_f = time.time()
        scene.frame_set(f)
        out_path = os.path.join(args.frames_dir, f"frame_{f:04d}.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[Rendered] frame_{f:04d}.png ({time.time() - t_f:.2f}s)", flush=True)


if __name__ == "__main__":
    main()
