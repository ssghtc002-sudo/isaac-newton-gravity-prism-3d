"""build_flamethrower_scene.py — Blender 5.3.0 Master Scene Assembler for `how-flamethrower-works` (<= 240 lines)."""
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
import flamethrower_contract as C  # noqa: E402
import flamethrower_env  # noqa: E402
import flamethrower_materials  # noqa: E402
import hero_flame_pack  # noqa: E402
import hero_flame_vfx  # noqa: E402
import hero_flame_wand  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, keep_eval: bool = False) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = not keep_eval
    obj.hide_viewport = not keep_eval
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "backpack": _make_empty("Root_Backpack", (C.PACK_X, 0.0, C.PACK_Z), col),
        "tank": _make_empty("Root_Tank", C.TANK_L_POS, col),
        "wand": _make_empty("Root_Wand", (0.0, 0.0, 0.0), col),
        "vfx": _make_empty("Root_VFX", (0.0, 0.0, 0.0), col),
        "wall": _make_empty("Root_Wall", (C.WALL_X, 0.0, C.WALL_HIT_Z), col, keep_eval=True),
        "env": _make_empty("Root_Env", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Build complete Blender 5.3.0 Cycles AgX Mode-D scene for `how-flamethrower-works`."""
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
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.55
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.transmission_bounces = 16
    scene.cycles.glossy_bounces = 8
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.15,
        glare_size=0.55,
        glare_strength=0.32,
        dispersion=0.0,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = flamethrower_materials.build_materials(local_roots)
    env_info = flamethrower_env.build_environment(col, mats, local_roots)
    pack_info = hero_flame_pack.build_flame_pack(col, mats, local_roots)
    wand_info = hero_flame_wand.build_flame_wand(col, mats, local_roots)
    vfx_info = hero_flame_vfx.build_flame_vfx(col, mats, local_roots)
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
        "pack": pack_info,
        "wand": wand_info,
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
    pack, wand, vfx, env = built["pack"], built["wand"], built["vfx"], built["env"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in meshes)
    brand = pack["brand"]
    bw = brand.matrix_world.translation
    plate = bpy.data.objects.get("Pack_BrandPlate")
    pw = plate.matrix_world.translation if plate else bw
    scene.frame_set(1520)
    bpy.context.view_layer.update()
    sw = vfx["gel_patch"].matrix_world.translation
    dw = vfx["drips"][0].matrix_world.translation if vfx.get("drips") else sw
    scene.frame_set(1)
    bpy.context.view_layer.update()
    wall_xs = [
        (o.matrix_world @ Vector(c)).x
        for r in env["bunker_wall"] for o in ([r] + list(r.children_recursive))
        if o.type == "MESH" and o.data and len(o.data.polygons) > 0 for c in o.bound_box
    ]
    wall_min_x = min(wall_xs) if wall_xs else float("nan")
    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | meshes={len(meshes)} | polys={total_polys:,} "
        f"| mats={len(built['materials'])} | brand='{brand.data.body}' @ "
        f"({bw.x:+.3f},{bw.y:+.3f},{bw.z:+.3f}) ===",
        flush=True,
    )
    print(
        f"=== WORLD CHECK | Pack_BrandPlate=({pw.x:+.3f},{pw.y:+.3f},{pw.z:+.3f}) "
        f"| VFX_ConcreteGelSplash@f1520=({sw.x:+.3f},{sw.y:+.3f},{sw.z:+.3f}) "
        f"| Drip0@f1520=({dw.x:+.3f},{dw.y:+.3f},{dw.z:+.3f}) | bunker_wall_min_x={wall_min_x:.3f} ===",
        flush=True,
    )
    for t_obj in env.get("tripods", []):
        pts = [
            o.matrix_world @ Vector(c)
            for o in ([t_obj] + list(t_obj.children_recursive))
            if o.type == "MESH" and o.data and len(o.data.polygons) > 0 for c in o.bound_box
        ]
        if pts:
            print(f"=== TRIPOD {t_obj.name} | min_y={min(p.y for p in pts):+.3f} | max_z={max(p.z for p in pts):.3f} ===", flush=True)
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        gel_h = pack["gel_column"].scale.z
        trig_deg = wand["trigger"].rotation_euler.y * 57.2958
        bar_len = wand["barrel_gel"].scale.x
        flare_on = not wand["flare_core"].hide_render
        arc_vis = sum(1 for o in vfx["flame_segments"] if not o.hide_render)
        splash_on = not vfx["fire_blanket"].hide_render
        print(
            f"  [f={f:4d}] gel_h={gel_h:.3f}m | trig={trig_deg:+5.1f}deg | barrel_gel={bar_len:.3f}m "
            f"| flare={flare_on} | arc_segs={arc_vis:2d}/24 | wall_splash={splash_on}",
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
    ap.add_argument("--frames-dir", default="/tmp/flamethrower_frames")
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
