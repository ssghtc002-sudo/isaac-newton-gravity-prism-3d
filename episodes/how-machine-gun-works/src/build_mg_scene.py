"""build_mg_scene.py — Blender 5.3.0 Master Scene Assembler for `how-machine-gun-works` (<= 240 lines)."""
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

import cinema_camera  # noqa: E402
import hero_mg_body  # noqa: E402
import hero_mg_internals  # noqa: E402
import hero_mg_vfx  # noqa: E402
import mg_contract as C  # noqa: E402
import mg_env  # noqa: E402
import mg_materials  # noqa: E402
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
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "receiver": _make_empty("Root_Receiver", (0.0, 0.0, 0.0), col),
        "chamber": _make_empty("Root_Chamber", (0.098, 0.0, 0.0), col),
        "gas_port": _make_empty("Root_GasPort", (C.GAS_PORT_X, 0.0, C.GAS_TUBE_Z), col),
        "muzzle": _make_empty("Root_Muzzle", C.MUZZLE_FIRE_POS, col),
        "env": _make_empty("Root_Env", (0.0, 0.0, C.DECK_Z), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Build complete Blender 5.3.0 Cycles AgX scene for `how-machine-gun-works`."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.05,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 5
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.25,
        glare_size=0.50,
        glare_strength=0.28,
        dispersion=0.0,
        vignette_factor=0.10,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = mg_materials.build_materials(local_roots)
    env_info = mg_env.build_environment(col, mats, local_roots)
    body_info = hero_mg_body.build_mg_body(col, mats, local_roots)
    internals_info = hero_mg_internals.build_mg_internals(col, mats, local_roots)
    vfx_info = hero_mg_vfx.build_mg_vfx(col, mats, local_roots)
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
        "body": body_info,
        "internals": internals_info,
        "vfx": vfx_info,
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


def _print_dry_run_telemetry(built: dict[str, Any]) -> None:
    from mathutils import Vector  # type: ignore[import-not-found]

    scene = built["scene"]
    body, intern, vfx = built["body"], built["internals"], built["vfx"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in meshes)
    tripod_min_z = min(
        (o.matrix_world @ Vector(c)).z for o in body["tripod"] for c in o.bound_box
    ) if body["tripod"] else 99.0
    brand = body["brand"]
    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | meshes={len(meshes)} | polys={total_polys:,} "
        f"| tripod_minZ={tripod_min_z:+.3f} (DECK_Z={C.DECK_Z:+.3f}) | brand='{brand.data.body}' @ "
        f"({brand.location.x:+.3f},{brand.location.y:+.3f},{brand.location.z:+.3f}) ===",
        flush=True,
    )
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        bx = intern["bolt"].location.x
        px = intern["piston"].location.x
        sear_deg = intern["sear"].rotation_euler.y * 57.2958
        muz_vis = not vfx["muzzle_flash"].hide_render
        gas_vis = not vfx["gas_jets"][0].hide_render
        wisp_vis = not vfx["cooling_wisps"][0].hide_render
        print(
            f"  [f={f:4d}] bolt_x={bx:+.3f} | piston_x={px:+.3f} | sear={sear_deg:+5.1f}deg "
            f"| gas_jet={gas_vis} | muzzle_flash={muz_vis} | cool_wisps={wisp_vis} | heat={C.chamber_heat_01(f):.2f}",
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
    ap.add_argument("--frames-dir", default="/tmp/mg_frames")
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
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
