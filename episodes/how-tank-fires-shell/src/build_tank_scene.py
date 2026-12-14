"""build_tank_scene.py — Blender 5.3.0 Master Scene Builder for `how-tank-fires-shell` (<= 240 lines)."""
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
import hero_tank_breech  # noqa: E402
import hero_tank_shell  # noqa: E402
import hero_tank_vfx  # noqa: E402
import studio_compositor  # noqa: E402
import tank_contract as C  # noqa: E402
import tank_env  # noqa: E402
import tank_materials  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.05
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "env": _make_empty("Root_Env", (0.0, 0.0, 0.0), col),
        "turret": _make_empty("Root_Turret", (0.0, 0.0, 0.0), col),
        "breech": _make_empty("Root_Breech", (0.0, 0.0, 0.0), col),
        "chamber": _make_empty("Root_Chamber", (0.5 * (C.CHAMBER_START_X + C.CHAMBER_END_X), 0.0, 0.0), col),
        "recoil": _make_empty("Root_Recoil", (C.RECOIL_CYL_X0, 0.0, 0.0), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_X, 0.0, 0.0), col),
        "desert": _make_empty("Root_Desert", (C.MUZZLE_X, 0.0, 0.0), col),
        "stub": _make_empty("Root_Stub", (C.CHAMBER_START_X, 0.0, 0.0), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-tank-fires-shell` Blender 5.3.0 AgX scene (Mode D -> Mode C)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    studio_compositor.apply_native_4k_cycles_turbo(scene, scale_pct)
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 2

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=3.20,
        glare_size=0.46,
        glare_strength=0.14,
        dispersion=0.002,
        vignette_factor=0.16,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(tank_materials, "build_materials", "build_all_materials", "build_tank_materials")(local_roots)
    env_info = _resolve(tank_env, "build_environment", "build_environment_and_lighting", "build_tank_environment")(
        col, mats, local_roots
    )
    breech_info = hero_tank_breech.build_hero_tank_breech(col, mats, local_roots)
    shell_info = hero_tank_shell.build_hero_tank_shell(col, mats, local_roots)
    vfx_info = hero_tank_vfx.build_hero_tank_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s ({len(bpy.data.objects)} objs)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "breech": breech_info,
        "shell": shell_info,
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
    scene = built["scene"]
    breech = built["breech"]
    shell = built["shell"]
    vfx = built["vfx"]
    cam = built["camera"]
    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| transparent_bounces={scene.cycles.transparent_max_bounces} | comp_dev={scene.render.compositor_device} "
        f"| motion_blur={scene.render.use_motion_blur} | brand='{breech['brand'].data.body}' ===",
        flush=True,
    )
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        rx = breech["recoil_root"].location.x
        wz = breech["wedge_root"].location.z
        sx, sz = shell["stub_root"].location.x, shell["stub_root"].location.z
        dx = shell["dart_root"].location.x
        cx, cy = cam.location.x, cam.location.y
        cf_vis = not vfx["chamber_fire"].hide_render
        mb_vis = not vfx["muzzle_blast"].hide_render
        print(
            f"  [f={f:4d}] cam=({cx:+.2f},{cy:+.2f}) recoilX={rx:+.3f} wedgeZ={wz:+.3f} "
            f"stub=({sx:+.2f},{sz:+.2f}) dartX={dx:+.2f} fire={int(cf_vis)} blast={int(mb_vis)}",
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
    ap.add_argument("--frames-dir", default="/tmp/tank_frames")
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    use_8bit = False if args.use_16bit else bool(args.use_8bit)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=use_8bit)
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
