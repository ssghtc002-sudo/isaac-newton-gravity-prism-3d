"""build_era_scene.py — Blender 5.3.0 Master Scene Assembler & Dry-Run QA for S2-24 (<= 350 lines)."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Euler, Vector  # type: ignore[import-not-found]
from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import cinema_camera  # noqa: E402
import era_contract as C  # noqa: E402
import era_env  # noqa: E402
import era_materials  # noqa: E402
import hero_era_brick  # noqa: E402
import hero_era_rocket_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any, rot_y_deg: float = 0.0) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.05
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, math.radians(rot_y_deg), 0.0), "XYZ")
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    env_r = _make_empty("Root_World", (0.0, 0.0, 0.0), col)
    era_r = _make_empty("Root_ERA_Brick", C.ERA_BRICK_CENTER, col, rot_y_deg=30.0)
    # Centered on exact jet impact point on sloped RHA face so hull_scorch_splatter radial mask aligns 100%
    hull_r = _make_empty("Root_RHA_Hull", (C.MAIN_HULL_FACE_X, 0.0, C.JET_AXIS_Z), col, rot_y_deg=30.0)
    jet_r = _make_empty("Root_Copper_Jet", (0.0, 0.0, C.JET_AXIS_Z), col)
    vfx_r = _make_empty("Root_ERA_VFX", C.ERA_BRICK_CENTER, col)
    return {
        "world": env_r, "env": env_r, "hero": era_r,
        "era": era_r, "brick": era_r,
        "hull": hull_r, "armor": hull_r,
        "jet": jet_r, "rpg": jet_r, "vfx": vfx_r,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble Mode C Sunlit Arid Armored Proving Ground S2-24 scene (`AgX - Punchy`, CPU compositor)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.30, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.0,
    )
    scene.render.use_motion_blur, scene.render.motion_blur_shutter, scene.render.use_persistent_data = True, 0.30, True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 20, 6, 6
    scene.cycles.transmission_bounces, scene.cycles.transparent_max_bounces, scene.cycles.volume_bounces = 20, 28, 2
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 0.75
    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.18, glare_size=0.56, glare_strength=0.36, dispersion=0.0, vignette_factor=0.14)
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = era_materials.build_materials(local_roots)
    env_info = era_env.build_environment(col, mats, local_roots)
    brick_info = hero_era_brick.build_hero_era_brick(col, mats, local_roots)
    vfx_info = hero_era_rocket_vfx.build_hero_era_rocket_vfx(col, brick_info, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s ({len(bpy.data.objects)} objs)", flush=True)
    return {"scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info, "brick": brick_info, "vfx": vfx_info, "camera": cam_obj}


def _obj_bvh(deps: Any, obj: Any) -> Any:
    if obj is None or obj.type != "MESH" or obj.hide_render:
        return None
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if verts and polys else None


def _check_bvh_pairs(deps: Any, frame: int, pairs: list[tuple[str, Any, Any]], issues: list[str]) -> int:
    hits = 0
    cache: dict[int, Any] = {}
    for label, oa, ob in pairs:
        if oa is None or ob is None or oa.hide_render or ob.hide_render:
            continue
        ba = cache.setdefault(oa.as_pointer(), _obj_bvh(deps, oa))
        bb = cache.setdefault(ob.as_pointer(), _obj_bvh(deps, ob))
        if ba and bb and ba.overlap(bb):
            hits += 1
            issues.append(f"f={frame} BVH collision: {label} ({oa.name} x {ob.name})")
    return hits


def _run_dry_run_qa(built: dict[str, Any]) -> int:
    """Audit BVH clearance, V2.1 geometry/VFX invariants, cutaway seal & 0 camera-to-hero ray occlusions."""
    scene, br, vf, mats = built["scene"], built["brick"], built["vfx"], built["materials"]
    issues: list[str] = []
    bvh_collisions = 0

    st_mat = mats.get("stencil_brand")
    st_bsdf = next((n for n in st_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if st_mat else None
    if st_bsdf is None or float(st_bsdf.inputs["Emission Strength"].default_value) > 1e-6:
        issues.append("stencil_brand Emission Strength != 0.0")
    stencils = [o for o in bpy.data.objects if "BrandStencil" in o.name]
    if len(stencils) != 1:
        issues.append(f"BrandStencil count={len(stencils)} (expected 1)")
    if any("PaleSmoke" in o.name for o in bpy.data.objects):
        issues.append("VFX_ERA_PaleSmoke cotton-ball spheres still exist!")

    rpg_meshes = [o for o in ([vf["rpg"]["warhead"]] + list(vf["rpg"]["warhead"].children_recursive)) if o.type == "MESH"]
    rpg_main = rpg_meshes[0] if rpg_meshes else None
    mbt_meshes = [m for r in built["env"]["props"].get("m1a2_abrams", []) for m in ([r] + list(r.children_recursive)) if m.type == "MESH"]
    b1_meshes = [m for r in built["env"]["props"].get("beat1_mbt", []) for m in ([r] + list(r.children_recursive)) if m.type == "MESH"]
    gn = br["glacis_nose"]

    scene.frame_set(54); bpy.context.view_layer.update()
    if not br["cutaway_cover"].hide_render or not br["array_back"].hide_render:
        issues.append("f=54: ERA bricks visible in Beat 1A before Beat 2!")
    if not b1_meshes or all(m.hide_render for m in b1_meshes):
        issues.append("f=54: Hero_Beat1_M1A2_MBT missing/hidden in Beat 1A!")
    scene.frame_set(360); bpy.context.view_layer.update()
    if rpg_main is not None and not rpg_main.hide_render:
        issues.append("f=360: RPG warhead still frozen/visible in Beat 1C!")

    bvh_schedule: tuple[tuple[int, list[tuple[str, Any, Any]]], ...] = (
        (36, [("rpg_vs_booster", rpg_main, vf["rpg"]["tail"])] + [("rpg_vs_beat1_mbt", rpg_main, m) for m in b1_meshes]),
        (54, [("rpg_vs_booster", rpg_main, vf["rpg"]["tail"])] + [("rpg_vs_beat1_mbt", rpg_main, m) for m in b1_meshes]),
        (360, [
            ("ord_plate_vs_frame", br["ordinary"]["plate"], br["ordinary"]["frame"]),
            ("ord_plate_vs_liner", br["ordinary"]["plate"], br["ordinary"]["liner"]),
            ("ord_plate_vs_plug", br["ordinary"]["plate"], br["ordinary"]["plug"]),
            ("ord_liner_vs_plug", br["ordinary"]["liner"], br["ordinary"]["plug"]),
        ]),
        (560, [
            ("cover_vs_stencil", br["cutaway_cover"], br["stencil_hero"]), ("cover_vs_casing", br["cutaway_cover"], br["casing_back"]),
            ("cap_vs_bolts", br["outer_cap"], br["hex_bolts"]), ("cap_vs_outer_flyer", br["outer_cap"], br["outer_flyer"]),
            ("outer_flyer_vs_exp", br["outer_flyer"], br["explosive_sheet"]), ("exp_vs_inner_flyer", br["explosive_sheet"], br["inner_flyer"]),
            ("inner_flyer_vs_rear", br["inner_flyer"], br["rear_wall"]), ("studs_vs_rha", br["mount_studs"], br["rha_back"]),
            ("rha_back_vs_front", br["rha_back"], br["rha_front"]), ("rha_front_vs_interior", br["rha_front"], br["rha_interior"]),
            ("rha_front_vs_glacis", br["rha_front"], gn), ("array_back_vs_casing", br["array_back"], br["casing_back"]),
        ] + [("glacis_vs_mbt", gn, m) for m in mbt_meshes]),
        (780, [
            ("cap_vs_outer_flyer", br["outer_cap"], br["outer_flyer"]), ("outer_flyer_vs_exp", br["outer_flyer"], br["explosive_sheet"]),
            ("exp_vs_inner_flyer", br["explosive_sheet"], br["inner_flyer"]), ("inner_flyer_vs_rear", br["inner_flyer"], br["rear_wall"]),
            ("inner_flyer_vs_studs", br["inner_flyer"], br["mount_studs"]), ("studs_vs_rha", br["mount_studs"], br["rha_back"]),
            ("rha_back_vs_glacis", br["rha_back"], gn),
        ]),
        (1188, [
            ("outer_flyer_vs_casing_blast", br["outer_flyer"], br["casing_back"]),
            ("inner_flyer_vs_studs_blast", br["inner_flyer"], br["mount_studs"]),
            ("inner_flyer_vs_rha_blast", br["inner_flyer"], br["rha_back"]),
            ("inner_flyer_vs_array_back", br["inner_flyer"], br["array_back"]),
        ]),
        (1410, [
            ("outer_flyer_vs_casing_late", br["outer_flyer"], br["casing_back"]),
            ("inner_flyer_vs_studs_late", br["inner_flyer"], br["mount_studs"]),
            ("inner_flyer_vs_rha_late", br["inner_flyer"], br["rha_back"]),
            ("inner_flyer_vs_array_late", br["inner_flyer"], br["array_back"]),
        ]),
        (1518, [("sealed_rha_front_vs_back", br["rha_front"], br["rha_back"])]),
        (1710, [
            ("intact_rha_front_vs_back", br["rha_front"], br["rha_back"]), ("intact_rha_vs_scorch", br["rha_back"], vf["vfx"]["scorch"]),
            ("intact_rha_front_vs_scorch", br["rha_front"], vf["vfx"]["scorch"]), ("array_back_vs_front", br["array_back"], br["array_front"]),
            ("rha_front_vs_glacis", br["rha_front"], gn), ("rha_interior_vs_glacis", br["rha_interior"], gn),
            ("blown_payoff_vs_rha_back", br["blown_payoff"], br["rha_back"]), ("blown_payoff_vs_rha_front", br["blown_payoff"], br["rha_front"]),
        ] + [("glacis_vs_mbt", gn, m) for m in mbt_meshes]),
    )
    for fr, pairs in bvh_schedule:
        scene.frame_set(fr); bpy.context.view_layer.update()
        bvh_collisions += _check_bvh_pairs(bpy.context.evaluated_depsgraph_get(), fr, pairs, issues)

    # 3. Verify VFX_ERA_BlastWave min_Y >= +0.005 & monotonic 40-55cm flyer travel (NEVER reverses at f=1498!)
    wave = vf["vfx"]["wave"]
    wave_min_y = 99.0
    for fr in (1008, 1045, 1085):
        scene.frame_set(fr); bpy.context.view_layer.update()
        ev = wave.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        min_y = min((ev.matrix_world @ v.co).y for v in me.vertices)
        ev.to_mesh_clear()
        wave_min_y = min(wave_min_y, min_y)
    if wave_min_y < 0.005:
        issues.append(f"VFX_ERA_BlastWave min_Y={wave_min_y:+.4f} < +0.005!")

    d_1188 = abs(C.era_sandwich_and_flyer_state(1188.0)["outer_disp_m"])
    d_1498 = abs(C.era_sandwich_and_flyer_state(1498.0)["outer_disp_m"])
    if d_1498 < d_1188 or d_1498 < 0.40:
        issues.append(f"Flyer travel non-monotonic or <40cm: f1188={d_1188:.3f}m, f1498={d_1498:.3f}m")

    # 4. Verify Main RHA Hull 100% Sealed at EV["cutaway_close"]=1518
    scene.frame_set(C.EV["cutaway_close"]); bpy.context.view_layer.update()
    if br["rha_front"].hide_render:
        issues.append("Main RHA hull NOT sealed at EV['cutaway_close']=1518!")

    # 5. Camera-to-Hero, Stencil, Scorch & f=1188/1410 Both Flyer Plates Raycast Verification
    ray_occlusions = 0
    flyers_clear = True
    spot_targets: dict[int, tuple[Any, ...]] = {
        560: (br["cutaway_cover"], br["stencil_hero"]),
        1188: (br["outer_flyer"], br["inner_flyer"]),
        1410: (br["outer_flyer"], br["inner_flyer"]),
        1710: (vf["vfx"]["scorch"],),
    }
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        pose = cinema_camera.camera_pose_at(float(f))
        cam_p, tgt_p = Vector(pose["loc"]), Vector(pose["tgt"])
        vec = tgt_p - cam_p
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_p, vec.normalized(), distance=max(0.05, vec.length - 0.14))
        occluded = False
        if hit and hit_obj is not None:
            nm = hit_obj.name
            is_hero_or_vfx = (nm.startswith(("Hero_", "VFX_")) or "PG7" in nm) and nm != "Hero_ERA_ArrayFront"
            if not is_hero_or_vfx:
                occluded = True; ray_occlusions += 1
                issues.append(f"f={f}: camera-to-hero ray occluded by `{nm}` at d={(hit_loc - cam_p).length:.2f}m")
        if f in (1188, 1410) and not wave.hide_render:
            flyers_clear = False
            issues.append(f"f={f}: VFX_ERA_BlastWave still visible during flyer chop!")
        for tob in spot_targets.get(f, ()):
            if tob is None or tob.hide_render:
                continue
            tp = tob.matrix_world @ Vector((0.0, 0.002, 0.04)) if "FlyerPlate" in tob.name else tob.matrix_world.translation
            dv = tp - cam_p
            sh, sl, _, _, so, _ = scene.ray_cast(deps, cam_p, dv.normalized(), distance=max(0.05, dv.length - 0.004))
            if sh and so is not None and so is not tob:
                if "FlyerPlate" in tob.name or so.name == "Hero_ERA_ArrayFront":
                    if "FlyerPlate" in tob.name:
                        flyers_clear = False
                    occluded = True; ray_occlusions += 1
                    issues.append(f"f={f}: camera-to-{tob.name} ray occluded by `{so.name}` at d={(sl - cam_p).length:.2f}m")
        print(f"  [QA f={f:4d}] cam={tuple(round(x, 2) for x in cam_p)} -> tgt={tuple(round(x, 2) for x in tgt_p)} | hit={hit_obj.name if hit and hit_obj else 'CLEAR':28s} | occluded={occluded}", flush=True)

    print(
        f"=== DRY-RUN QA | objs={len(bpy.data.objects)} | mats={len(mats)} | bvh_collisions={bvh_collisions} | ray_occlusions={ray_occlusions} ===\n"
        f"=== V2 VERIFIED | BlastWave_minY={wave_min_y:+.4f}m | Flyer_f1498={d_1498*100:.1f}cm (monotonic) | BrandStencil={len(stencils)} | flyers_clear={flyers_clear} ===",
        flush=True,
    )
    if issues:
        for msg in issues:
            print(f"  [FAIL] {msg}", flush=True)
        return 1
    print("[DRY-RUN PASSED] 0 BVH collisions, 0 ray occlusions, all V2 invariants verified!", flush=True)
    return 0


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
    ap.add_argument("--frames-dir", default="/tmp/era_frames")
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=(not args.use_16bit))
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))
        print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        return _run_dry_run_qa(built)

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
