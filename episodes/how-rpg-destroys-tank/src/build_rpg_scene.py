"""build_rpg_scene.py — Blender 5.3.0 Master Scene Assembler for `how-rpg-destroys-tank` (Episode #04, <= 240 lines)."""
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
import hero_rpg_launcher  # noqa: E402
import hero_rpg_vfx  # noqa: E402
import hero_rpg_warhead  # noqa: E402
import rpg_contract as C  # noqa: E402
import rpg_env  # noqa: E402
import rpg_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    """Origin-locked local roots for deterministic TexCoord(Object) shaders & zero double-translation."""
    return {
        "stage": _make_empty("Root_Stage", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "launcher": _make_empty("Root_Launcher", (0.0, 0.0, 0.0), col),
        "rocket": _make_empty("Root_Rocket", (0.0, 0.0, 0.0), col),
        "warhead": _make_empty("Root_Warhead", (0.0, 0.0, 0.0), col),
        "cutaway": _make_empty("Root_Cutaway", (0.0, 0.0, 0.0), col),
        "armor": _make_empty("Root_Armor", (0.0, 0.0, 0.0), col),
        "env": _make_empty("Root_Env", (0.0, 0.0, 0.0), col),
        "vfx": _make_empty("Root_VFX", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full Episode #04 Cycles AgX-Punchy scene (`2160x3840 @ 60fps` at scale=200)."""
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
        exposure=-0.04,
    )
    scene.render.use_motion_blur = True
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
        mode="action",
        glare_threshold=1.20,
        glare_size=0.52,
        glare_strength=0.30,
        dispersion=0.0,
        vignette_factor=0.12,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = rpg_materials.build_materials(local_roots)
    env_info = rpg_env.build_environment(col, mats, local_roots)
    launcher_info = hero_rpg_launcher.build_launcher(col, mats, local_roots)
    warhead_info = hero_rpg_warhead.build_warhead_and_armor(col, mats, local_roots)
    vfx_info = hero_rpg_vfx.build_vfx(col, mats, local_roots, warhead_info)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objs, {len(mats)} mats)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "launcher": launcher_info,
        "warhead": warhead_info,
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
    import math
    scene = built["scene"]
    launcher = built["launcher"]
    warhead = built["warhead"]
    vfx = built["vfx"]
    stencil = launcher["stencil"]
    r_root = warhead["rocket_root"]
    fin0 = warhead["flight"]["fins"][0]
    cone = warhead["cutaway"]["cone"]
    spear = warhead["cutaway"]["spear"]
    core = warhead["armor"]["core_plug"]
    jolt = vfx["cutaway"]["jolt"]

    print(
        f"=== DRY-RUN TELEMETRY | mats={len(built['materials'])} | stencil='{stencil.data.body}' "
        f"@ ({stencil.location.x:+.3f},{stencil.location.y:+.4f},{stencil.location.z:+.3f}) "
        f"| comp_dev={getattr(scene.render, 'compositor_device', 'CPU')} "
        f"| trans_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(int(f))
        bpy.context.view_layer.update()
        fin_deg = math.degrees(fin0.rotation_euler.y)
        sk_val = cone.data.shape_keys.key_blocks["Inverted_Jet"].value
        cut_vis = not warhead["cutaway"]["casing"].hide_render
        jolt_vis = not jolt.hide_render
        print(
            f"  [f={f:4d}] rocketX={r_root.location.x:6.3f}m | fin={fin_deg:5.1f}deg | cut={int(cut_vis)} "
            f"| jolt={int(jolt_vis)} | cone_inv={sk_val:.2f} | spearX={spear.location.x:6.3f}m | pen={core.location.x*1000:5.1f}mm",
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
    ap.add_argument("--frames-dir", default="/tmp/rpg_frames")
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
