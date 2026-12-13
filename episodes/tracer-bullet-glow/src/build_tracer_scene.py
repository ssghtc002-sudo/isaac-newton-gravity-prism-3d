"""build_tracer_scene.py — Blender 5.3.0 Master Scene Assembler for `tracer-bullet-glow` (<= 220 lines)."""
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
import hero_tracer  # noqa: E402
import hero_tracer_impact  # noqa: E402
import hero_tracer_vfx  # noqa: E402
import studio_compositor  # noqa: E402
import tracer_contract as C  # noqa: E402
import tracer_env  # noqa: E402
import tracer_materials  # noqa: E402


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
        "breech": _make_empty("Root_Breech", (C.BULLET_SEAT_X, 0.0, 0.0), col),
        "barrel": _make_empty("Root_Barrel", (C.BARREL_START_X, 0.0, 0.0), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_BRAKE_START_X, 0.0, 0.0), col),
        "flight": _make_empty("Root_Flight", (C.MUZZLE_EXIT_X, 0.0, 0.0), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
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
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 1.15
    scene.cycles.volume_max_steps = 64

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.10,
        glare_size=0.55,
        glare_strength=0.35,
        dispersion=0.0,
        vignette_factor=0.12,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(tracer_materials, "build_all_materials", "build_tracer_materials")(local_roots)
    env_info = _resolve(tracer_env, "build_environment_and_lighting", "build_tracer_environment", "build_env")(
        col, mats, local_roots,
    )
    tracer_info = _resolve(hero_tracer, "build_hero_tracer", "build_tracer", "build_hero")(
        col, mats, local_roots,
    )
    vfx_info = _resolve(hero_tracer_vfx, "build_hero_tracer_vfx", "build_hero_vfx", "build_tracer_vfx", "build_vfx")(
        col, mats, local_roots,
    )
    impact_info = hero_tracer_impact.build_hero_tracer_impact(col, mats, local_roots)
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
        "tracer": tracer_info,
        "vfx": vfx_info,
        "impact": impact_info,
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

    scene, cam = built["scene"], built["camera"]
    b_root = built["tracer"]["bullet_root"]
    helm = built["impact"]["helmet"]
    skull = built["impact"]["skull"]
    print("=== DRY-RUN BEAT 5 IMPACT & PASS-THROUGH TELEMETRY ===", flush=True)
    for tag, f in (("ENTRY_IMPACT", 825), ("XRAY_MID_SKULL", 855), ("EXIT_PUNCH", 875), ("EXIT_BURST_QA", 905)):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        bx = b_root.matrix_world.translation.x
        tip_x = bx + C.TRACER_BULLET_LEN
        h_pts = [helm.matrix_world @ Vector(c) for c in helm.bound_box]
        s_pts = [skull.matrix_world @ Vector(c) for c in skull.bound_box]
        cam_p = cam.matrix_world.translation
        cam_clr = (cam_p - Vector(C.HEAD_CENTER)).length
        print(
            f"  [f={f:3d} {tag:14s}] bullet=[{bx:.3f}..{tip_x:.3f}] "
            f"helmet_X=[{min(p.x for p in h_pts):.3f}..{max(p.x for p in h_pts):.3f}] "
            f"skull_X=[{min(p.x for p in s_pts):.3f}..{max(p.x for p in s_pts):.3f}] "
            f"xray={C.impact_xray_factor(float(f)):.2f} cam_dist={cam_clr:.3f}m cam_y={cam_p.y:+.3f}",
            flush=True,
        )
    print("=== DRY-RUN BEAT 5 TACTICAL MATERIAL & CHIN-SPIKE AUDIT ===", flush=True)
    for oname in ("Helmet_Shell", "Helmet_Hardware", "Tactical_PlateCarrier_Vest", "Human", "Tactical_MockNeck_Collar"):
        obj = bpy.data.objects.get(oname)
        if obj is None:
            print(f"  [MISSING] {oname}", flush=True)
            continue
        for idx, ms in enumerate(obj.material_slots):
            m = ms.material
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m and m.node_tree) else None
            if bsdf is None:
                print(f"  {oname}[{idx}]={m.name if m else None} (no BSDF)", flush=True)
                continue
            bc = bsdf.inputs["Base Color"]
            bc_s = f"LINK({bc.links[0].from_node.type})" if bc.is_linked else str(tuple(round(x, 4) for x in bc.default_value[:3]))
            if bc.is_linked and bc.links[0].from_node.type == "MIX":
                mn = bc.links[0].from_node
                bc_s += f" A={tuple(round(x, 4) for x in mn.inputs[6].default_value[:3])} B={tuple(round(x, 4) for x in mn.inputs[7].default_value[:3])}"
            sh_t = tuple(round(x, 3) for x in bsdf.inputs["Sheen Tint"].default_value[:3]) if "Sheen Tint" in bsdf.inputs else None
            sp_t = tuple(round(x, 3) for x in bsdf.inputs["Specular Tint"].default_value[:3]) if "Specular Tint" in bsdf.inputs else None
            print(f"  {oname}[{idx}]={m.name}: BC={bc_s} R={bsdf.inputs['Roughness'].default_value:.2f} Met={bsdf.inputs['Metallic'].default_value:.2f} Sp={bsdf.inputs['Specular IOR Level'].default_value:.2f} SpT={sp_t} Sh={bsdf.inputs['Sheen Weight'].default_value:.2f} ShT={sh_t}", flush=True)
    hw = bpy.data.objects.get("Helmet_Hardware")
    if hw is not None:
        spikes = [v for v in hw.data.vertices if v.co.z < -0.120 or (v.co.z < -0.112 and abs(v.co.y) < 0.065 and v.co.x < -0.058)]
        print(f"  [CHIN-SPIKE CHECK] Helmet_Hardware chin-zone protrusions: {len(spikes)} (min_z={min(v.co.z for v in hw.data.vertices):+.4f}m)", flush=True)
    scene.frame_set(855); bpy.context.view_layer.update()
    vis_in = sum(1 for o in bpy.data.objects if o.name.startswith("VFX_BoneSplinter_In_") and not o.hide_render)
    sh0 = bpy.data.objects.get("VFX_EntryShard_00")
    sh_cnt = {i: sum(1 for p in sh0.data.polygons if p.material_index == i) for i in (0, 1)} if sh0 else {}
    scene.frame_set(905); bpy.context.view_layer.update()
    ex_lt = bpy.data.objects.get("Impact_Exit_Flash_Light")
    ex_w = ex_lt.data.energy if ex_lt else -1.0
    print(f"  [DEBRIS/FLASH CHECK] f=855 BoneSplinter_In visible={vis_in} | EntryShard_00 faces(outer:rim)={sh_cnt} | f=905 ExitFlash={ex_w:.1f}W", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/tracer_frames")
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
