"""build_crossbow_scene.py — Blender 5.3.0 Master Scene Builder for `how-crossbow-launches-bolt` (<= 350 lines)."""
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
import crossbow_contract as C  # noqa: E402
import crossbow_crank  # noqa: E402
import crossbow_env  # noqa: E402
import crossbow_materials  # noqa: E402
import crossbow_shooter  # noqa: E402
import crossbow_target  # noqa: E402
import hero_crossbow_body  # noqa: E402
import hero_crossbow_bolt_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.05
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    hero_e = _make_empty("Root_Crossbow_Hero", C.CROSSBOW_POS, col)
    return {
        "env": _make_empty("Root_Range_Env", (0.0, 0.0, 0.0), col),
        "crossbow": hero_e,
        "hero": hero_e,
        "target": _make_empty("Root_Target_8m", C.TARGET_POS, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-crossbow-launches-bolt` Blender 5.3.0 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.60, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.14,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.60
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
        mode="action", glare_threshold=1.20, glare_size=0.52,
        glare_strength=0.32, dispersion=0.001, vignette_factor=0.12,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = crossbow_materials.build_all_materials(local_roots)
    env_info = crossbow_env.build_environment(col, mats, local_roots)
    cb_info = hero_crossbow_body.build_hero_crossbow(col, mats, local_roots)
    bolt_vfx = hero_crossbow_bolt_vfx.build_bolt_and_vfx(col, mats, cb_info)
    cb_info["crank"] = crossbow_crank.build_crank_cocking_device(col, mats, cb_info)
    shooter_info = crossbow_shooter.build_crossbow_shooter(col, mats, cb_info)
    volunteer_info = crossbow_target.build_volunteer_and_apple(col, mats)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj
    _exclude_from_lights([shooter_info.get("gloves")], [env_info["lights"].get(k) for k in ("trigger_cutaway_key", "trigger_cutaway_fill")])

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "crossbow": cb_info, "bolt_vfx": bolt_vfx, "shooter": shooter_info, "volunteer": volunteer_info, "camera": cam_obj,
    }


def _exclude_from_lights(objs: list, lights: list) -> None:
    """Cycles light linking: matte gloves never blow out to pale clay under close macro cutaway keys."""
    objs = [o for o in objs if o is not None]
    rc = bpy.data.collections.new("LL_Exclude_Gloves")
    for o in objs:
        rc.objects.link(o)
    for co in getattr(rc, "collection_objects", []):
        co.light_linking.link_state = "EXCLUDE"
    for lo in (l for l in lights if l is not None):
        lo.light_linking.receiver_collection = rc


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
        va = [v.co.copy() for v in ma.vertices]
        pa = [tuple(p.vertices) for p in ma.polygons]
        vb = [v.co.copy() for v in mb.vertices]
        pb = [tuple(p.vertices) for p in mb.polygons]
        if not pa or not pb:
            return False
        return bool(BVHTree.FromPolygons(va, pa).overlap(BVHTree.FromPolygons(vb, pb)))
    finally:
        eval_a.to_mesh_clear()
        eval_b.to_mesh_clear()


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` BVH collision + camera-to-hero raycast clearance + telemetry audit."""
    scene, env, cb, bv, cam = built["scene"], built["env"], built["crossbow"], built["bolt_vfx"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    terrain = env["terrain"]
    target_root = env["target_obj"]
    target_mesh = env.get("target_face") or (next((o for o in target_root.children_recursive if o.type == "MESH" and "tautbullseye" in o.name.lower()), None) if target_root else None)
    bench_obj = env["bench_obj"]
    bench_mesh = bench_obj if (bench_obj and bench_obj.type == "MESH") else (next((o for o in bench_obj.children_recursive if o.type == "MESH"), None) if bench_obj else None)

    cad_map, trg_map = cb["cad"]["cad_map"], cb["cad"]["trg_map"]
    cut_box, obs_liner, axles, springs = cb["cut_box"], cb["obs_liner"], cb["axles"], cb["springs"]
    brand_plate = cb["brand_plate"]
    intact_rec, intact_cap = cad_map.get("cb_receiver_housing"), trg_map.get("trigger_cutaway_cap")
    forestock, riser, guard = cad_map.get("cb_forestock_rail"), cad_map.get("cb_riser_nose"), cad_map.get("cb_trigger_guard")
    nut, sear = trg_map.get("trigger_rolling_nut"), trg_map.get("trigger_sear_lever")
    blade, safety = trg_map.get("trigger_blade_tactical"), trg_map.get("trigger_safety_bar")
    limb_l, limb_r = cb["limbs"]
    bowstring, bolt_mesh = cb["bowstring"], bv["bolt_mesh"]
    q_spares = [o for o in bv["spares"] if "QuiverSpareBolt" in o.name]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| comp={comp_dev} | brand={cb['brand_stencil'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Crossbow_", "cb_", "trigger_", "Hero_Bolt", "VFX_", "Env_ArcheryTarget", "Env_Target_", "archery_straw", "target_timber", "Rope", "rope")
    occluder_prefixes = ("Env_Forest_Range_Terrain", "Env_PineTree_", "Env_PineSapling_", "Env_PineStump_", "Env_RangeCrate_", "Env_ShootingBench_", "Env_Range_Timber_Fence")

    # Verify exact bullseye strike-face alignment (|Z - 1.36| <= 0.12 -> X = 8.4000m +/- 1mm)
    if target_mesh is not None:
        deps0 = bpy.context.evaluated_depsgraph_get()
        ev_t = target_mesh.evaluated_get(deps0)
        me_t = ev_t.to_mesh()
        try:
            me_t.transform(ev_t.matrix_world)
            xs_c = [v.co.x for v in me_t.vertices if abs(v.co.z - C.TARGET_POS[2]) <= 0.12]
            face_x = min(xs_c) if xs_c else min(v.co.x for v in me_t.vertices)
            if abs(face_x - C.TARGET_POS[0]) > 0.0015:
                collisions.append(f"target bullseye strike face X={face_x:.4f}m != {C.TARGET_POS[0]:.4f}m")
        finally:
            ev_t.to_mesh_clear()

    sear_sp, trig_sp = cb["cad"]["trg"].get("sear_spring"), cb["cad"]["trg"].get("trig_spring")
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Cutaway visibility invariants
        is_cut_beat = (446 <= f <= 675) or (891 <= f <= 1083)
        cut_vis = not cut_box.hide_render
        if is_cut_beat and not cut_vis:
            collisions.append(f"f={f}: trigger cutaway must be open")
        if (not is_cut_beat) and cut_vis:
            collisions.append(f"f={f}: trigger cutaway must be 100% sealed")

        # 2. Exact world-space BVH collision checks across dynamic/static hero, trigger, springs, brand & quiver pairs
        pairs = [
            ("limb_l_vs_bench", limb_l, bench_mesh), ("bolt_vs_terrain", bolt_mesh, terrain), ("bolt_vs_forestock", bolt_mesh, forestock),
            ("brand_vs_riser", brand_plate, riser), ("brand_vs_bowstring", brand_plate, bowstring),
            ("brand_vs_limb_r", brand_plate, limb_r), ("brand_vs_bolt", brand_plate, bolt_mesh),
            ("nut_vs_sear", nut, sear), ("nut_vs_blade", nut, blade), ("nut_vs_safety", nut, safety),
            ("sear_vs_blade", sear, blade), ("sear_vs_safety", sear, safety), ("blade_vs_safety", blade, safety),
            ("nut_vs_axles", nut, axles), ("sear_vs_axles", sear, axles), ("blade_vs_axles", blade, axles),
            ("nut_vs_bowstring", nut, bowstring), ("nut_vs_bolt", nut, bolt_mesh),
            ("springs_vs_nut", springs, nut), ("springs_vs_sear", springs, sear), ("springs_vs_blade", springs, blade),
            ("springs_vs_liner", springs, obs_liner), ("springs_vs_cutbox", springs, cut_box),
            ("sear_sp_vs_sear", sear_sp, sear), ("sear_sp_vs_liner", sear_sp, obs_liner),
            ("trig_sp_vs_blade", trig_sp, blade), ("trig_sp_vs_liner", trig_sp, obs_liner),
            ("cutbox_vs_bowstring", cut_box, bowstring), ("cutbox_vs_bolt", cut_box, bolt_mesh),
            ("cutbox_vs_nut", cut_box, nut), ("cutbox_vs_sear", cut_box, sear),
            ("cutbox_vs_blade", cut_box, blade), ("cutbox_vs_safety", cut_box, safety),
            ("cutbox_vs_axles", cut_box, axles), ("liner_vs_bowstring", obs_liner, bowstring),
            ("liner_vs_bolt", obs_liner, bolt_mesh), ("liner_vs_nut", obs_liner, nut),
            ("liner_vs_sear", obs_liner, sear), ("liner_vs_blade", obs_liner, blade),
            ("liner_vs_axles", obs_liner, axles), ("liner_vs_cutbox", obs_liner, cut_box),
        ]
        for qi, sp in enumerate(q_spares, start=1):
            pairs.extend([
                (f"quiver{qi}_vs_riser", sp, riser), (f"quiver{qi}_vs_limb_l", sp, limb_l),
                (f"quiver{qi}_vs_forestock", sp, forestock), (f"quiver{qi}_vs_guard", sp, guard),
                (f"quiver{qi}_vs_cutbox", sp, cut_box),
            ])
        if f < C.EV["target_bullseye_hit"]:
            pairs.append(("bolt_prehit_vs_target", bolt_mesh, target_mesh))
        f_col = 0
        for label, oa, ob in pairs:
            if _bvh_overlap_world(oa, ob, deps):
                collisions.append(f"f={f}: BVH overlap `{label}`")
                f_col += 1
        if f >= C.EV["target_bullseye_hit"] and not _bvh_overlap_world(bolt_mesh, target_mesh, deps):
            collisions.append(f"f={f}: bolt must physically penetrate target bullseye")
            f_col += 1

        # 3. 3D camera-to-hero raycast clearance check
        _, _, hero_ctr = cinema_camera.hero_focus_aabb_at(float(f))
        cam_pos = cam.matrix_world.translation.copy()
        tgt_pos = Vector(hero_ctr)
        ray_vec = tgt_pos - cam_pos
        ray_dist = ray_vec.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.05, ray_dist - 0.015))
        f_occ = 0
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hit_d = (hit_loc - cam_pos).length
            is_bad_env = any(hit_obj.name.startswith(p) for p in occluder_prefixes)
            is_closed_cut = is_cut_beat and hit_obj in (intact_rec, intact_cap)
            allow_shooter = (683 <= f <= 890) and hit_obj.name.startswith(("Shooter_", "Human"))
            is_unknown = (not allow_shooter) and (not any(hit_obj.name.startswith(p) for p in allowed_prefixes))
            if (is_bad_env or is_closed_cut or is_unknown) and hit_d < (ray_dist - 0.03):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        bp = bv["bolt_root"].location
        draw = C.draw_progress(float(f))
        print(
            f"  [f={f:4d}] cut={cut_vis!s:5s} | draw={draw:+.2f} | bolt=({bp.x:5.2f},{bp.z:4.2f}) "
            f"| ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}",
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
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/crossbow_frames")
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
