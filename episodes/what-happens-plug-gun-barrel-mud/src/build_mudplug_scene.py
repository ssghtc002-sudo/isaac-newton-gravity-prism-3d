"""build_mudplug_scene.py — Blender 5.3.0 Master Scene Orchestrator for `what-happens-plug-gun-barrel-mud` (S2-30, <= 350 lines)."""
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
import hero_mudplug_operator  # noqa: E402
import hero_mudplug_rifle  # noqa: E402
import hero_mudplug_vfx  # noqa: E402
import mudplug_contract as C  # noqa: E402
import mudplug_env  # noqa: E402
import mudplug_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, parent: Any = None) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.12
    obj.rotation_mode = "XYZ"
    obj.location = Vector(loc)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    env_root = _make_empty("Root_MudPlug_Env", (0.0, 0.0, 0.0), col)
    rifle_root = _make_empty("Root_Rifle_Pivot", (C.VISE_POS[0], C.BORE_Y, C.BORE_Z), col)
    rupt_root = _make_empty("Root_Muzzle_Rupture", (C.PEEL_ZONE_X[0] - C.VISE_POS[0], 0.0, 0.0), col, parent=rifle_root)
    return {
        "env": env_root,
        "range": env_root,
        "rifle": rifle_root,
        "hero": rifle_root,
        "bore": rifle_root,
        "vfx": rifle_root,
        "rupture": rupt_root,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `what-happens-plug-gun-barrel-mud` Blender 5.3.0 Cycles AgX Mode C Proving Range scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=cinema_camera.MOTION_BLUR_SHUTTER, use_16bit_png=(not use_8bit),
        look="AgX - Punchy", exposure=0.05,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = cinema_camera.MOTION_BLUR_SHUTTER
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.max_bounces = 14
    scene.cycles.transmission_bounces = 14
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 5
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema", glare_threshold=1.18, glare_size=0.55,
        glare_strength=0.34, dispersion=0.0, vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = mudplug_materials.build_materials(local_roots)
    env_info = mudplug_env.build_environment(col, mats, local_roots)
    rifle_info = hero_mudplug_rifle.build_hero_rifle_assembly(col, mats, local_roots)
    op_info = hero_mudplug_operator.build_remote_operator(col, mats, local_roots, lanyard_obj=rifle_info["extras"]["lanyard"])
    vfx_info = hero_mudplug_vfx.build_mudplug_vfx(col, mats, local_roots, rifle_info)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "rifle": rifle_info, "operator": op_info, "vfx": vfx_info, "camera": cam_obj,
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


def _mesh_children(root: Any) -> list[Any]:
    out: list[Any] = []
    if root is None:
        return out
    stack = [root]
    while stack:
        o = stack.pop()
        if o.type == "MESH":
            out.append(o)
        stack.extend(list(o.children))
    return out


def _bvh_overlap_world(obj_a: Any, obj_b: Any, deps: Any) -> bool:
    """Exact world-space triangle overlap check between two visible meshes via `BVHTree`."""
    if obj_a is None or obj_b is None or obj_a.hide_render or obj_b.hide_render:
        return False
    if obj_a.type != "MESH" or obj_b.type != "MESH":
        return False
    eval_a, eval_b = obj_a.evaluated_get(deps), obj_b.evaluated_get(deps)
    ma, mb = eval_a.to_mesh(), eval_b.to_mesh()
    try:
        ma.transform(eval_a.matrix_world)
        mb.transform(eval_b.matrix_world)
        va, pa = [v.co.copy() for v in ma.vertices], [tuple(p.vertices) for p in ma.polygons]
        vb, pb = [v.co.copy() for v in mb.vertices], [tuple(p.vertices) for p in mb.polygons]
        if not pa or not pb:
            return False
        return bool(BVHTree.FromPolygons(va, pa).overlap(BVHTree.FromPolygons(vb, pb)))
    finally:
        eval_a.to_mesh_clear()
        eval_b.to_mesh_clear()


def _bvh_overlap_groups(objs_a: list[Any], objs_b: list[Any], deps: Any) -> str | None:
    for oa in objs_a:
        if oa is None or oa.type != "MESH" or oa.hide_render:
            continue
        for ob in objs_b:
            if ob is None or ob.type != "MESH" or ob.hide_render or oa is ob:
                continue
            if _bvh_overlap_world(oa, ob, deps):
                return f"{oa.name} x {ob.name}"
    return None


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` BVH collision + 3D camera-to-hero raycast clearance audit across all QA frames."""
    scene, env, rifle, op, cam = built["scene"], built["env"], built["rifle"], built["operator"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    b_main = rifle["barrel"]["main"]
    petals = rifle["barrel"]["petals"]
    bal = rifle["barrel"]["ballistics"]
    mud = rifle["mud"]
    vise_meshes = list(rifle["vise"]["parts"].values())
    bench_meshes = _mesh_children(env["props"]["bench"])
    shield_meshes = _mesh_children(env["props"]["shield"])
    chassis = rifle["m40"]["chassis"]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| vol={scene.cycles.volume_bounces} | comp={comp_dev} | brand={rifle['m40']['stencil'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_")
    occluder_prefixes = ("Env_",)

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Cutaway Closure Law invariants (sealed Beat 1 via seamless tube & Beat 4 via door; open Beats 2-3)
        cs = C.cutaway_state(float(f))
        door_vis = (not b_main["door"].hide_render) or (not b_main["sealed_b1"].hide_render)
        if cs > 0.95 and door_vis:
            collisions.append(f"f={f}: barrel cutaway door must be hidden while open")
        if cs < 0.01 and not door_vis:
            collisions.append(f"f={f}: barrel cutaway door must be sealed/visible")

        # 2. World-space BVH mechanical collision suite (including dipped barrel vs wooden mud trough frame!)
        group_pairs = [
            ("barrel_vs_door", [b_main["back"], b_main["seamless"]], [b_main["door"]]),
            ("barrel_vs_petals", [b_main["back"], b_main["door"], b_main["seamless"]], petals),
            ("barrel_vs_trough_frame", [b_main["sealed_b1"], b_main["seamless"], b_main["back"], b_main["door"]] + petals, [mud["trough_frame"]]),
            ("petal_12_vs_34", petals[:2], petals[2:]),
            ("petal_1_vs_2", [petals[0]], [petals[1]]),
            ("petal_3_vs_4", [petals[2]], [petals[3]]),
            ("bullet_vs_barrel_mud", [bal["bullet"]], [b_main["seamless"], b_main["back"], b_main["door"], mud["mud_plug"]] + petals),
            ("vise_vs_chassis", vise_meshes, [chassis]),
            ("vise_vs_bench", vise_meshes, bench_meshes),
            ("trough_vs_bench", [mud["trough_frame"]], bench_meshes),
            ("operator_vs_shield", op["parts"], shield_meshes),
        ]
        f_col = 0
        for label, ga, gb in group_pairs:
            hit_pair = _bvh_overlap_groups(ga, gb, deps)
            if hit_pair is not None:
                collisions.append(f"f={f}: BVH overlap `{label}` ({hit_pair})")
                f_col += 1

        # 2b. V2.1 QA invariants: no soap-bubble halo, exited bullet hidden at f=1385, bore VFX <= 4.05mm at f=960
        if f == 1258 and bpy.data.objects.get("VFX_Mach_Shockwave_Halo") is not None:
            collisions.append("f=1258: VFX_Mach_Shockwave_Halo soap-bubble sphere must be deleted")
        if f == 1385 and not bal["bullet"].hide_render:
            collisions.append("f=1385: Hero_Bullet_308 must be hidden after exiting off-screen")
        if f == 960:
            for vnm in ("VFX_Collision_Spike_Core", "VFX_Overpressure_Fireball", "VFX_Pressure_Spike_Ring_01", "VFX_Pressure_Spike_Ring_02", "VFX_Pressure_Spike_Ring_03"):
                vo = bpy.data.objects.get(vnm)
                if vo and not vo.hide_render:
                    ev_v = vo.evaluated_get(deps)
                    pts = [ev_v.matrix_world @ Vector(b) for b in ev_v.bound_box]
                    max_r = max(max(abs(p.y - C.BORE_Y), abs(p.z - C.BORE_Z)) for p in pts)
                    if max_r > 0.00405:
                        collisions.append(f"f=960: `{vnm}` rad_yz={max_r*1000:.2f}mm > 4.05mm bore limit")

        # 3. 3D camera-to-hero raycast clearance check
        _, _, hero_ctr = cinema_camera.hero_focus_aabb_at(float(f))
        cam_pos, tgt_pos = cam.matrix_world.translation.copy(), Vector(hero_ctr)
        ray_vec = tgt_pos - cam_pos
        ray_dist = ray_vec.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.08, ray_dist + 0.08))
        f_occ = 0
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hit_d = (hit_loc - cam_pos).length
            is_env_block = any(hit_obj.name.startswith(p) for p in occluder_prefixes)
            is_closed_cut = cs > 0.95 and hit_obj.name == "Hero_Barrel_Cutaway_Door"
            is_unknown = not any(hit_obj.name.startswith(p) for p in allowed_prefixes)
            if (is_env_block or is_closed_cut or is_unknown) and hit_d < (ray_dist - 0.02):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        bs = C.ballistic_state(float(f))
        print(
            f"  [f={f:4d}] cut={cs:.2f} | door={door_vis!s:5s} | bulX={bs['bullet_x']:+.3f} "
            f"| air={bs['air_compress']:.2f} | peel={bs['peel_progress']:.2f} | ray={hit_name:28s} | bvh={f_col} occ={f_occ}",
            flush=True,
        )

    print(f"=== DRY-RUN RESULT | collisions={len(collisions)} | ray_occlusions={len(ray_occlusions)} ===", flush=True)
    for msg in collisions + ray_occlusions:
        print(f"  [FAIL] {msg}", flush=True)
    return 1 if (collisions or ray_occlusions) else 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/mudplug_frames")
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
        return _run_dry_run_audit(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.qa_frames:
        flist, ratio = list(C.QA_HERO_FRAMES), 1.0
    elif args.preview_frames:
        flist = _parse_frames_csv(args.preview_frames, max_out_f)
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
