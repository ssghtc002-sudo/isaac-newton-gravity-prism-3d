"""build_railgun_scene.py — Blender 5.3.0 Master Scene Builder for `how-navy-railgun-works` (<= 350 lines)."""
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
import hero_railgun_barrel  # noqa: E402
import hero_railgun_vfx_target  # noqa: E402
import railgun_contract as C  # noqa: E402
import railgun_env  # noqa: E402
import railgun_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.08
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    rail_root = _make_empty("Root_Railgun_Hero", (0.0, 0.0, 0.0), col)
    return {
        "env": _make_empty("Root_Coastal_Env", (0.0, 0.0, 0.0), col),
        "railgun": rail_root,
        "hero": rail_root,
        "vfx": _make_empty("Root_Electrodynamics_VFX", (0.0, 0.0, 0.0), col),
        "dart": _make_empty("Root_Tungsten_Dart", (C.ARMATURE_START_X, 0.0, C.BARREL_Z), col),
        "target": _make_empty("Root_Armor_Target", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-navy-railgun-works` Blender 5.3.0 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=cinema_camera.MOTION_BLUR_SHUTTER, use_16bit_png=(not use_8bit),
        look="AgX - Punchy", exposure=0.08,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = cinema_camera.MOTION_BLUR_SHUTTER
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.max_bounces = 20
    scene.cycles.transmission_bounces = 20
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action", glare_threshold=1.12, glare_size=0.56,
        glare_strength=0.38, dispersion=0.001, vignette_factor=0.11,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = railgun_materials.build_materials(local_roots)
    env_info = railgun_env.build_environment(col, mats, local_roots)
    barrel_info = hero_railgun_barrel.build_hero_railgun_barrel(col, mats, local_roots)
    vfx_info = hero_railgun_vfx_target.build_railgun_vfx_and_target(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "barrel": barrel_info, "vfx": vfx_info, "camera": cam_obj,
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
    """Comprehensive `--dry-run` BVH collision + camera-to-hero raycast clearance + telemetry audit."""
    scene, env, brl, vfx, cam = built["scene"], built["env"], built["barrel"], built["vfx"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")

    deck_fwd = bpy.data.objects.get("Env_Deck_FwdTurret")
    deck_aft = bpy.data.objects.get("Env_Deck_AftMain")
    hatch_meshes = [o for o in env["cutaway_hatch"].children_recursive if o.type == "MESH"]
    rails_all = [brl["rail1"], brl["rail2"], *brl["rail_bores"]]
    armor_all = [*vfx["plates_intact"], *vfx["plates_breached"]]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| comp={comp_dev} | brand={brl['brand_stencil'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_", "Tungsten_", "Env_HV_", "Env_CapBay_", "Env_Target")
    occluder_prefixes = ("Env_Deck_", "Env_Hatch_", "Env_Hull_", "Env_ProvingBarrier_", "Env_Coastal")

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Cutaway door & deck hatch visibility invariants
        is_cut_open = C.cutaway_state(float(f)) > 0.95
        door_vis = not brl["cutaway_door"].hide_render
        if is_cut_open and door_vis:
            collisions.append(f"f={f}: cutaway door must be hidden while open")
        if f in (54, 1380, int(C.EV["armor_plate3_punch"])) and not door_vis:
            collisions.append(f"f={f}: cutaway door must be sealed/visible")

        # 2. World-space BVH collision suite across all mechanical & dynamic pairs
        group_pairs = [
            ("turret_vs_deck", brl["turret_meshes"], [deck_fwd, deck_aft]),
            ("turret_vs_cradle", brl["turret_meshes"], brl["cradle_objs"]),
            ("cradle_vs_shroud", brl["cradle_objs"], brl["shroud_main"]),
            ("cradle_vs_busbars", brl["cradle_objs"], brl["busbars"]),
            ("busbars_vs_hatch", brl["busbars"], hatch_meshes),
            ("busbars_vs_rails", brl["busbars"][:2], rails_all),
            ("door_vs_shroud", [brl["cutaway_door"]], brl["shroud_main"]),
            ("dart_vs_shroud", brl["dart_meshes"], brl["shroud_main"]),
            ("sled_vs_shroud", brl["sled_meshes"], brl["shroud_main"]),
            ("rails_vs_shroud", rails_all, brl["shroud_main"]),
            ("sled_vs_rails", brl["sled_meshes"], rails_all),
            ("dart_vs_rails", brl["dart_meshes"], rails_all),
            ("dart_vs_sled", brl["dart_meshes"], brl["sled_meshes"]),
            ("dart_vs_petals", brl["dart_meshes"], brl["sabot_petals"]),
            ("petals_vs_rails", brl["sabot_petals"], rails_all),
            ("dart_vs_armor", brl["dart_meshes"], armor_all),
        ]
        f_col = 0
        for label, ga, gb in group_pairs:
            hit_pair = _bvh_overlap_groups(ga, gb, deps)
            if hit_pair is not None:
                collisions.append(f"f={f}: BVH overlap `{label}` ({hit_pair})")
                f_col += 1

        # 3. 3D camera-to-hero raycast clearance check
        _, _, hero_ctr = cinema_camera.hero_focus_aabb_at(float(f))
        cam_pos, tgt_pos = cam.matrix_world.translation.copy(), Vector(hero_ctr)
        ray_vec = tgt_pos - cam_pos
        ray_dist = ray_vec.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.05, ray_dist + 0.05))
        f_occ = 0
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hit_d = (hit_loc - cam_pos).length
            is_bad_env = any(hit_obj.name.startswith(p) for p in occluder_prefixes)
            is_closed_cut = is_cut_open and hit_obj.name == "Hero_Shroud_CutawayDoor"
            is_unknown = not any(hit_obj.name.startswith(p) for p in allowed_prefixes)
            if (is_bad_env or is_closed_cut or is_unknown) and hit_d < (ray_dist - 0.02):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        pk = C.projectile_kinematics(float(f))
        print(
            f"  [f={f:4d}] cut={C.cutaway_state(float(f)):.2f} | door={door_vis!s:5s} | dartX={pk['dart_x']:6.2f}m "
            f"| mach={pk['mach']:4.1f} | ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}",
            flush=True,
        )

    bus_f, bus_r = brl["busbars"][0], brl["busbars"][1]
    mf_name = bus_f.data.materials[0].name if bus_f.data.materials else "NONE"
    mr_name = bus_r.data.materials[0].name if bus_r.data.materials else "NONE"
    if mf_name == mr_name:
        collisions.append(f"bus_feed and bus_ret share material `{mf_name}`")
    travel_1266 = C.projectile_kinematics(1266.0)["dart_x"] - C.ARMATURE_START_X
    if travel_1266 < 1.0:
        collisions.append(f"f=1266 dart travel {travel_1266:.3f}m < 1.0m")
    removed_bad = [o.name for o in bpy.data.objects if any(k in o.name for k in ("BusbarPipes", "PowerTransformer", "PowerBox_Deck", "ArleighBurke", "ShockWake"))]
    if removed_bad:
        collisions.append(f"removed assets still present: {removed_bad}")
    print(f"=== R2 VERIFY | bus_feed={mf_name} != bus_ret={mr_name} | f1266_travel={travel_1266:.3f}m | removed_bad={len(removed_bad)} ===", flush=True)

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
    ap.add_argument("--frames-dir", default="/tmp/navy_railgun_frames")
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
