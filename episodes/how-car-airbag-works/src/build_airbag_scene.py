"""build_airbag_scene.py — Blender 5.3.0 Master Scene Builder for `how-car-airbag-works` (S2-27, <= 350 lines)."""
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

import airbag_contract as C  # noqa: E402
import airbag_env  # noqa: E402
import airbag_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_airbag_car_dummy  # noqa: E402
import hero_airbag_inflator_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.08
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    hero_root = _make_empty("Root_Airbag_Hero", (0.0, 0.0, 0.0), col)
    infl_root = _make_empty("Root_Inflator_Local", C.INFLATOR_POS, col)
    bag_root = _make_empty("Root_Airbag_Local", C.BAG_CENTER_POS, col)
    return {
        "env": _make_empty("Root_Lab_Env", (0.0, 0.0, 0.0), col),
        "sedan": _make_empty("Root_Sedan_Local", (1.644, 0.0, 0.0), col),
        "mems": _make_empty("Root_MEMS_Local", C.MEMS_SENSOR_POS, col),
        "inflator": infl_root,
        "steering": infl_root,
        "airbag": bag_root,
        "vent": bag_root,
        "dummy": _make_empty("Root_Dummy_Local", C.DUMMY_HIP_POS, col),
        "hero": hero_root,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-car-airbag-works` Blender 5.3.0 Cycles AgX Mode B Clinical Crash-Lab scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=cinema_camera.MOTION_BLUR_SHUTTER, use_16bit_png=(not use_8bit),
        look="AgX - Punchy", exposure=-0.25,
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
        mode="clinical", glare_threshold=2.20, glare_size=0.48,
        glare_strength=0.18, dispersion=0.0, vignette_factor=0.0,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = airbag_materials.build_materials(local_roots)
    env_info = airbag_env.build_environment_and_lighting(col, mats, local_roots)
    car_info = hero_airbag_car_dummy.build_hero_car_and_dummy(col, mats, local_roots)
    vfx_info = hero_airbag_inflator_vfx.build_inflator_and_airbag_vfx(col, mats, local_roots, car_info)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "car": car_info, "vfx": vfx_info, "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        if "-" in tok:
            a, b = tok.split("-", 1); out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(tok))
    return sorted(set(f for f in out if 1 <= f <= max_frame))


def _bvh_overlap_world(obj_a: Any, obj_b: Any, deps: Any) -> bool:
    """Exact world-space triangle overlap check between two visible meshes via `BVHTree`."""
    if obj_a is None or obj_b is None or obj_a.hide_render or obj_b.hide_render or obj_a.type != "MESH" or obj_b.type != "MESH":
        return False
    eval_a, eval_b = obj_a.evaluated_get(deps), obj_b.evaluated_get(deps)
    ma, mb = eval_a.to_mesh(), eval_b.to_mesh()
    try:
        ma.transform(eval_a.matrix_world); mb.transform(eval_b.matrix_world)
        va, pa = [v.co.copy() for v in ma.vertices], [tuple(p.vertices) for p in ma.polygons]
        vb, pb = [v.co.copy() for v in mb.vertices], [tuple(p.vertices) for p in mb.polygons]
        return bool(pa and pb and BVHTree.FromPolygons(va, pa).overlap(BVHTree.FromPolygons(vb, pb)))
    finally:
        eval_a.to_mesh_clear(); eval_b.to_mesh_clear()


def _bvh_overlap_groups(objs_a: list[Any], objs_b: list[Any], deps: Any) -> str | None:
    for oa in objs_a:
        if oa is None or oa.type != "MESH" or oa.hide_render:
            continue
        for ob in objs_b:
            if ob is not None and ob.type == "MESH" and not ob.hide_render and oa is not ob and _bvh_overlap_world(oa, ob, deps):
                return f"{oa.name} x {ob.name}"
    return None


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` BVH collision + 3D camera-to-hero raycast clearance audit."""
    scene, env, car, vfx, cam = built["scene"], built["env"], built["car"], built["vfx"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")

    barrier = env["barrier"]
    inf = vfx["inflator"]
    bag = vfx["airbag"]["bag"]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| comp={comp_dev} | brand={car['brand_hub'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_")
    occluder_prefixes = ("Env_",)

    for f in sorted(set(C.QA_HERO_FRAMES) | {325}):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Cutaway seal visibility invariants (sealed Beat 1 & Beat 4; open Beat 2)
        is_cut_open = C.inflator_cutaway_state(float(f))["cutaway"] > 0.95
        seal_vis = not inf["seal"].hide_render
        if is_cut_open and seal_vis:
            collisions.append(f"f={f}: inflator cutaway seal must be hidden while open")
        if f in (54, 1344, 1548) and not seal_vis:
            collisions.append(f"f={f}: inflator cutaway seal must be closed/visible")

        # 2. World-space BVH collision suite across mechanical & dynamic hero pairs
        shoes_obj = (car.get("driver_equipped") or {}).get("Shoes")
        group_pairs = [
            ("bumper_vs_barrier", [car["bumper"], car["body"]], [barrier]),
            ("driver_vs_cabin", [car["dummy_body"], *( [shoes_obj] if shoes_obj else [] )], [car["cabin"]]),
            ("head_vs_airbag", [car["dummy_head"]], [bag]),
            ("airbag_vs_wheel", [bag], [car["wheel"]]),
            ("flaps_vs_wheel_canister", [car["flap_u"], car["flap_l"]], [car["wheel"], inf["canister"]]),
            ("seal_vs_canister", [inf["seal"]], [inf["canister"]]),
            ("pellets_vs_filter", [inf["pellets"]], [inf["filter_mesh"]]),
            ("column_vs_canister", [car["column"]], [inf["canister"]]),
            ("mems_proof_vs_comb", [vfx["mems"]["proof_mass"]], vfx["mems"]["combs"]),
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
            is_bad_env = any(hit_obj.name.startswith(p) for p in occluder_prefixes) and f != 54
            is_closed_cut = is_cut_open and hit_obj.name in ("Hero_Inflator_Cutaway_Seal", "Hero_Hub_Cutaway_Cap")
            is_unknown = not any(hit_obj.name.startswith(p) for p in allowed_prefixes) and not (f == 54 and hit_obj.name == "Env_IIHS_CrashBarrier")
            is_sedan_blocking_interior = f >= 276 and hit_obj.name in ("Hero_Sedan_Body_Shell", "Hero_Sedan_Hood_Teardown", "Hero_Sedan_Fender_FL_Teardown", "Hero_Sedan_Windshield", "Hero_Sedan_Interior", "Hero_Sedan_Wheels", "Hero_Sedan_Wheel_FL")
            is_wheel_blocking_b2 = (397 <= f <= 816) and (hit_obj.name in ("Hero_Steering_Wheel", "Hero_Steering_Wheel_Cutaway_Arc") or "Driver" in hit_obj.name)
            if (is_bad_env or is_closed_cut or is_unknown or is_sedan_blocking_interior or is_wheel_blocking_b2) and hit_d < (ray_dist - 0.02):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        if f in (504, 714, 912, 1188, 1344, 1548):
            rig = car.get("driver_rig")
            if rig and "wrist.L" in rig.pose.bones and "wrist.R" in rig.pose.bones:
                hl = rig.matrix_world @ rig.pose.bones["wrist.L"].head
                hr = rig.matrix_world @ rig.pose.bones["wrist.R"].head
                print(f"  [f={f:4d} HANDS-QA] L=({hl.x:+.2f},{hl.y:+.2f},{hl.z:+.2f}) R=({hr.x:+.2f},{hr.y:+.2f},{hr.z:+.2f})", flush=True)
        if f in (912, 1344, 1548):
            chk_obj = shoes_obj if shoes_obj is not None else car["dummy_body"]
            ev_d = chk_obj.evaluated_get(deps)
            md = ev_d.to_mesh(); md.transform(ev_d.matrix_world)
            d_min_z = min(v.co.z for v in md.vertices)
            ev_d.to_mesh_clear()
            clr = d_min_z - C.CABIN_FLOOR_Z
            print(f"  [f={f:4d} FLOOR-QA] {chk_obj.name} min_z={d_min_z:.4f}m vs cabin_floor_z={C.CABIN_FLOOR_Z:.4f}m (clearance={clr:+.4f}m)", flush=True)
            if clr < -0.005:
                collisions.append(f"f={f}: driver boots clip cabin floor ({d_min_z:.4f}m < {C.CABIN_FLOOR_Z:.4f}m)")
            rig = car.get("driver_rig")
            if rig and "eye.R" in rig.pose.bones and f in (1344, 1548):
                ev_b = bag.evaluated_get(deps); mb = ev_b.to_mesh(); mb.transform(ev_b.matrix_world)
                bag_rear_x = min(v.co.x for v in mb.vertices); ev_b.to_mesh_clear()
                eye_p = rig.matrix_world @ rig.pose.bones["eye.R"].head
                ev_hd = car["dummy_body"].evaluated_get(deps); mhd = ev_hd.to_mesh(); mhd.transform(ev_hd.matrix_world)
                face_xs = [v.co.x for v in mhd.vertices if abs(v.co.y) < 0.06 and abs(v.co.z - eye_p.z) < 0.08]
                driver_nose_x = max(face_xs) if face_xs else (eye_p.x + 0.032)
                ev_hd.to_mesh_clear()
                bury = driver_nose_x - bag_rear_x
                print(f"  [f={f:4d} FACE-BAG] eye=({eye_p.x:+.3f},{eye_p.z:+.3f}) nose_x={driver_nose_x:+.3f}m vs bag_rear_x={bag_rear_x:+.3f}m (bury={bury:+.3f}m)", flush=True)
                if f == 1344 and bury < 0.035:
                    collisions.append(f"f={f}: driver_nose_x ({driver_nose_x:+.3f}m) < bag_rear_x + 0.035m ({bag_rear_x + 0.035:+.3f}m)")
                if f == 1548 and bury > 0.020:
                    collisions.append(f"f={f}: driver head failed to rebound clear of deflated bag (bury={bury:+.3f}m)")

        if f in (912, 1188, 1344, 1548):
            ev_b = bag.evaluated_get(deps); mb = ev_b.to_mesh(); mb.transform(ev_b.matrix_world)
            bag_max_x = max(v.co.x for v in mb.vertices)
            worst_clr = min(C.windshield_roof_z_at(v.co.x) - v.co.z for v in mb.vertices)
            bag_max_z = max(v.co.z for v in mb.vertices)
            ev_b.to_mesh_clear()
            print(f"  [f={f:4d} BAG-QA] max_z={bag_max_z:.3f}m min_ws_clr={worst_clr:+.3f}m hub_max_x={bag_max_x:+.3f}m", flush=True)
            if worst_clr < 0.040:
                collisions.append(f"f={f}: airbag violates windshield clearance ({worst_clr:+.3f}m < +0.040m)")
            collar_ok = bpy.data.objects.get("Hero_Hub_Bag_Mount_Collar") is not None and not bpy.data.objects["Hero_Hub_Bag_Mount_Collar"].hide_render
            if f >= 1188 and (bag_max_x < 0.088 or not collar_ok):
                collisions.append(f"f={f}: airbag throat detached from hub (max_x={bag_max_x:.3f}m, collar_ok={collar_ok})")

        ab = C.airbag_and_dummy_state(float(f))
        print(
            f"  [f={f:4d}] cut={C.inflator_cutaway_state(float(f))['cutaway']:.2f} | seal={seal_vis!s:5s} "
            f"| bag={ab['inflate']:.2f} | pitch={ab['head_pitch_deg']:4.1f}d | ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}",
            flush=True,
        )

    # Static Wardrobe (dark linear RGB < 0.05) + 3-Point Lap Belt QA invariants
    eq = car.get("driver_equipped") or {}
    for role in ("Shirt", "Pants"):
        ob_c = eq.get(role)
        mat_c = ob_c.material_slots[0].material if (ob_c and ob_c.material_slots) else None
        mix_c = next((n for n in (mat_c.node_tree.nodes if mat_c and mat_c.use_nodes else ()) if n.type == "MIX" and n.data_type == "RGBA"), None)
        rgb = tuple(round(float(c), 4) for c in (mix_c.inputs[7].default_value[:3] if mix_c else (1.0, 1.0, 1.0)))
        print(f"  [WARDROBE-QA] {role} ({mat_c.name if mat_c else None}) linear_rgb={rgb}", flush=True)
        if max(rgb) >= 0.05:
            collisions.append(f"Wardrobe {role} too bright: linear_rgb={rgb} >= 0.05")
    belt_ob = car.get("seatbelt")
    has_lap = belt_ob is not None and len(belt_ob.data.vertices) >= 168 and bpy.data.objects.get("Hero_Seatbelt_Buckle_Stalk") is not None
    print(f"  [SEATBELT-QA] lap_belt_present={has_lap} verts={len(belt_ob.data.vertices) if belt_ob else 0}", flush=True)
    if not has_lap:
        collisions.append("3-point seatbelt missing lap strap or anchored buckle stalk")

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
    ap.add_argument("--frames-dir", default="/tmp/car_airbag_frames")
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
