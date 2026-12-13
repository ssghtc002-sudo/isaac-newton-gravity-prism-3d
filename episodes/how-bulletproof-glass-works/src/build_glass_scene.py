"""build_glass_scene.py — Blender 5.3.0 Master Scene Assembler for `how-bulletproof-glass-works` V2 (<= 260 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import glass_contract as C  # noqa: E402
import glass_env  # noqa: E402
import glass_materials  # noqa: E402
import hero_glass_bullet_vfx  # noqa: E402
import hero_glass_frame  # noqa: E402
import hero_glass_laminate  # noqa: E402
import hero_pistol_rig  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.025
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "pistol": _make_empty("Root_Pistol_9mm", (0.0, 0.0, 0.0), col),
        "glass": _make_empty("Root_Glass_Laminate", (0.0, 0.0, 0.0), col),
        "frame": _make_empty("Root_Steel_Frame", (0.0, 0.0, 0.0), col),
        "bullet": _make_empty("Root_Bullet_9mm", (C.BULLET_SPAWN_X, 0.0, 0.0), col),
        "cone": _make_empty("Root_Hertzian_Cone", (0.0, 0.0, 0.0), col),
        "polycarb": _make_empty("Root_Polycarb", (0.256, 0.0, 0.0), col),
        "bench": _make_empty("Root_Ballistics_Bench", (0.66, 0.20, -C.PANEL_HALF_Z - C.FRAME_RAIL_H - 0.042), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full V2.3 `how-bulletproof-glass-works` Blender 5.3 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.55, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 32
    scene.cycles.transmission_bounces = 24
    scene.cycles.max_bounces = 32
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 12
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=2.20, glare_size=0.48, glare_strength=0.14, dispersion=0.0, vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(glass_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(glass_env, "build_environment", "build_environment_and_lighting")(col, mats, local_roots)
    pistol_info = hero_pistol_rig.build_hero_pistol_rig(col, mats, local_roots)
    frame_info = hero_glass_frame.build_hero_frame(col, mats, local_roots)
    laminate_info = hero_glass_laminate.build_hero_laminate(col, mats, local_roots)
    bullet_info = hero_glass_bullet_vfx.build_hero_bullet_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` V2 assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "pistol": pistol_info, "frame": frame_info, "laminate": laminate_info, "bullet_vfx": bullet_info, "camera": cam_obj,
    }


def _obj_bvh(obj: Any, depsgraph: Any) -> BVHTree | None:
    if obj is None or obj.type != "MESH" or obj.hide_render:
        return None
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    if not mesh.polygons:
        eval_obj.to_mesh_clear()
        return None
    mw = eval_obj.matrix_world
    verts = [mw @ v.co for v in mesh.vertices]
    polys = [tuple(p.vertices) for p in mesh.polygons]
    eval_obj.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


def _audit_bvh_and_raycast(built: dict[str, Any]) -> tuple[int, int]:
    """Run real BVH mesh-overlap checks (pistol/clamp vs bench & adjacent plies) + camera-to-hero raycasts."""
    scene, cam = built["scene"], built["camera"]
    scene.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    collisions = 0
    bench = built["env"]["bench"]
    pistol_parts = list(built["pistol"]["glock"]["parts"].values()) + list(built["pistol"]["clamp"])
    bench_bvh = _obj_bvh(bench, dg)
    if bench_bvh is not None:
        for po in pistol_parts:
            pb = _obj_bvh(po, dg)
            if pb is not None and pb.overlap(bench_bvh):
                collisions += 1
                print(f"  [COLLISION] {po.name} overlaps {bench.name}", flush=True)
    # Check Ransom clamp vs pistol frame/slide clearance
    frame_bvh = _obj_bvh(built["pistol"]["glock"]["parts"]["frame"], dg)
    slide_bvh = _obj_bvh(built["pistol"]["glock"]["parts"]["slide"], dg)
    for co in built["pistol"]["clamp"]:
        cb = _obj_bvh(co, dg)
        if cb is None:
            continue
        if frame_bvh and cb.overlap(frame_bvh):
            collisions += 1
            print(f"  [COLLISION] {co.name} overlaps Hero_Pistol_Frame", flush=True)
        if slide_bvh and cb.overlap(slide_bvh):
            collisions += 1
            print(f"  [COLLISION] {co.name} overlaps Hero_Pistol_Slide", flush=True)
    # Check adjacent glass/PVB/polycarbonate plies never interpenetrate at rest
    plies = built["laminate"]["plies"]
    ply_names = [row[0] for row in C.LAYERS]
    ply_bvhs = {nm: _obj_bvh(plies[nm], dg) for nm in ply_names}
    for i in range(len(ply_names) - 1):
        a, b = ply_names[i], ply_names[i + 1]
        if ply_bvhs[a] and ply_bvhs[b] and ply_bvhs[a].overlap(ply_bvhs[b]):
            collisions += 1
            print(f"  [COLLISION] {a} overlaps {b}", flush=True)

    # Real Blender scene.ray_cast from camera to focal hero target across every QA hero frame
    ray_occlusions = 0
    hero_ok_prefixes = ("Hero_", "L1_", "L2_", "L3_", "L4_", "L5_", "L6_", "L7_", "CrackWeb_", "Pistol_", "Outer_Shard", "Trapped_", "Micro_Impact", "Impact_", "Ransom_")
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        dg_f = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        orig = cam.matrix_world.translation
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        dist = vec.length
        hit, hit_loc, _nrm, _idx, hit_obj, _mat = scene.ray_cast(dg_f, orig, vec.normalized(), distance=max(0.05, dist - 0.02))
        if hit and hit_obj is not None and not hit_obj.name.startswith(hero_ok_prefixes):
            ray_occlusions += 1
            print(f"  [OCCLUSION f={f}] camera ray blocked by {hit_obj.name} at d={(hit_loc - orig).length:.3f}m", flush=True)
    return collisions, ray_occlusions


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    scene, cam = built["scene"], built["camera"]
    b_root = built["local_roots"]["bullet"]
    mush_kb = built["bullet_vfx"]["mushroom_kb"]
    pvb_kb = built["laminate"]["shape_keys"]["L4_pvb_2"]
    poly_kb = built["laminate"]["shape_keys"]["L7_polycarb"]
    slide_rig = built["pistol"]["glock"]["slide_rig"]
    n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
    n_polys = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(
        f"=== DRY-RUN TELEMETRY: {n_mesh} meshes | {n_polys:,} base polys | "
        f"{len(built['materials'])} mats | transparent_bounces={scene.cycles.transparent_max_bounces} ===",
        flush=True,
    )
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        bx = b_root.matrix_world.translation.x
        sdx = slide_rig.location.x
        cam_p = cam.matrix_world.translation
        print(
            f"  [f={f:4d}] bullet_x={bx:+.4f} slide_dx={sdx:+.3f} mush={mush_kb.value:.2f} "
            f"shatter={C.outer_shatter_progress(f):.2f} cone={C.hertzian_cone_progress(f):.2f} "
            f"pvb={pvb_kb.value:.2f} poly_bulge={poly_kb.value * C.POLYCARB_MAX_BULGE_M * 1000.0:4.1f}mm "
            f"cam=({cam_p.x:+.3f},{cam_p.y:+.3f},{cam_p.z:+.3f})",
            flush=True,
        )
    collisions, ray_occlusions = _audit_bvh_and_raycast(built)
    print(f"=== DRY-RUN QA GATE: collisions={collisions} | ray_occlusions={ray_occlusions} ===", flush=True)
    return 0 if (collisions == 0 and ray_occlusions == 0) else 1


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


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/glass_frames")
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
        return _print_dry_run_telemetry(built)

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
