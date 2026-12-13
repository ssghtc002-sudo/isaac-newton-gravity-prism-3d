"""build_shotgun_scene.py — Blender 5.3.0 Master Scene Assembler for `shotgun-shell-wad` (<= 220 lines)."""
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
import hero_shotgun  # noqa: E402
import hero_shotgun_target  # noqa: E402
import hero_shotgun_vfx  # noqa: E402
import shotgun_contract as C  # noqa: E402
import shotgun_env  # noqa: E402
import shotgun_materials  # noqa: E402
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
        "breech": _make_empty("Root_Breech", (C.BREECH_X, 0.0, 0.0), col),
        "chamber": _make_empty("Root_Chamber", (C.CHAMBER_START_X, 0.0, 0.0), col),
        "barrel": _make_empty("Root_Barrel", (C.BARREL_START_X, 0.0, 0.0), col),
        "muzzle": _make_empty("Root_Muzzle", (C.MUZZLE_X, 0.0, 0.0), col),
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
        shutter=0.55,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=-0.05,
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
        glare_threshold=1.30,
        glare_size=0.48,
        glare_strength=0.25,
        dispersion=0.0,
        vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(shotgun_materials, "build_all_materials", "build_shotgun_materials", "build_materials")(
        local_roots,
    )
    env_info = _resolve(
        shotgun_env, "build_environment_and_lighting", "build_shotgun_environment", "build_shotgun_env",
    )(col, mats, local_roots)
    shotgun_info = _resolve(hero_shotgun, "build_hero_shotgun", "build_shotgun")(col, mats, local_roots)
    vfx_info = _resolve(hero_shotgun_vfx, "build_hero_shotgun_vfx", "build_hero_vfx", "build_shotgun_vfx")(
        col, mats, local_roots,
    )
    target_info = hero_shotgun_target.build_shotgun_target(col, mats, local_roots)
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
        "shotgun": shotgun_info,
        "vfx": vfx_info,
        "target": target_info,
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


def verify_wad_pellet_clearance(scene: Any) -> dict[str, Any]:
    """Mathematical BVHTree proof: ZERO pellet-vs-wad intersections across barrel + f=500..850 (step=5)."""
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]

    wad_names = ("Wad_Gas_Seal", "Wad_Cushion", "Wad_Cup_Floor", "Wad_Petal_0", "Wad_Petal_1", "Wad_Petal_2", "Wad_Petal_3")
    wad_objs = [bpy.data.objects[n] for n in wad_names]
    pellets = [bpy.data.objects[f"Pellet_{i}"] for i in range(C.PELLET_COUNT)]
    cup_base = bpy.data.objects["Wad_Cup_Base"]
    check_frames = [1, 258, 390] + list(range(500, 855, 5))
    hits, min_clr_m, worst_info, min_pp_m = 0, 1e9, (0, 0, ""), 1e9
    for f in check_frames:
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        trees = []
        for obj in wad_objs:
            ev = obj.evaluated_get(deps)
            me = ev.to_mesh()
            verts = [ev.matrix_world @ v.co for v in me.vertices]
            polys = [p.vertices[:] for p in me.polygons]
            trees.append((obj.name, BVHTree.FromPolygons(verts, polys)))
            ev.to_mesh_clear()
        cup_inv = cup_base.evaluated_get(deps).matrix_world.inverted()
        p_world = [p.evaluated_get(deps).matrix_world.translation.copy() for p in pellets]
        for i, pc in enumerate(p_world):
            for j in range(i + 1, len(p_world)):
                min_pp_m = min(min_pp_m, (pc - p_world[j]).length - 2.0 * C.PELLET_RADIUS)
            if f <= 525:
                pl = cup_inv @ pc
                r_loc = (pl.y * pl.y + pl.z * pl.z) ** 0.5
                assert pl.x >= C.WAD_CUP_FLOOR_X + C.PELLET_RADIUS + 0.0006, f"f={f} P{i} x_local={pl.x*1000:.2f}mm behind floor margin"
                assert r_loc <= C.WAD_CUP_INNER_R - C.PELLET_RADIUS - 0.0003, f"f={f} P{i} r_local={r_loc*1000:.2f}mm exceeds cup wall margin"
            for wname, bvh in trees:
                _, _, _, dist = bvh.find_nearest(pc)
                clr = dist - C.PELLET_RADIUS
                if clr < min_clr_m:
                    min_clr_m, worst_info = clr, (f, i, wname)
                if clr < 0.0:
                    hits += 1
                    print(f"[COLLISION FAIL] f={f} Pellet_{i} vs {wname}: clr={clr*1000:+.3f}mm", flush=True)
    assert hits == 0, f"Pellet-vs-wad collision proof FAILED: {hits} intersections (worst {min_clr_m*1000:+.3f}mm at f={worst_info[0]} P{worst_info[1]} vs {worst_info[2]})"
    assert min_pp_m >= 0.0, f"Pellet-vs-pellet overlap detected: {min_pp_m*1000:+.3f}mm"
    print(
        f"[COLLISION PROOF PASSED] 0 intersections across {len(check_frames)} frames (barrel + f=500..850 step=5) | "
        f"min wad-pellet clearance={min_clr_m*1000:+.3f}mm (f={worst_info[0]} Pellet_{worst_info[1]} vs {worst_info[2]}) | "
        f"min pellet-pellet gap={min_pp_m*1000:+.3f}mm",
        flush=True,
    )
    return {"frames_checked": len(check_frames), "hits": hits, "min_clr_mm": min_clr_m * 1000.0, "min_pp_mm": min_pp_m * 1000.0}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/shotgun_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        verify_wad_pellet_clearance(scene)
        hero_shotgun_target.audit_target_dry_run(scene)
        return 0

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.preview_frames:
        flist = _parse_frames_csv(args.preview_frames, max_out_f)
    elif args.qa_frames:
        flist = [f for f in C.QA_HERO_FRAMES if 1 <= f <= max_out_f]
    else:
        flist = list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))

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
