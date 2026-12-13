"""build_molotov_scene.py — Blender 5.3.0 Master Scene Builder for `how-molotov-cocktail-explodes` (<= 350 lines)."""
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
import hero_molotov_bottle  # noqa: E402
import hero_molotov_shatter_vfx  # noqa: E402
import molotov_contract as C  # noqa: E402
import molotov_env  # noqa: E402
import molotov_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.06
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_Proving_Yard", (0.0, 0.0, 0.0), col),
        "bottle": _make_empty("Root_Molotov_Bottle", C.BOTTLE_HOLD_POS, col),
        "wick": _make_empty("Root_Wick_Flame", (0.0, 0.0, C.BOTTLE_HOLD_POS[2] + 0.365), col),
        "impact": _make_empty("Root_Wall_Impact", (C.WALL_X, 0.0, C.WALL_IMPACT_POS[2]), col),
        "vapor_cloud": _make_empty("Root_Vapor_Cloud", (C.WALL_X - 0.56, 0.0, C.WALL_IMPACT_POS[2]), col),
        "fireball": _make_empty("Root_Fireball", (C.WALL_X - 0.50, 0.0, C.WALL_IMPACT_POS[2]), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-molotov-cocktail-explodes` Blender 5.3.0 Cycles AgX Mode D scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.58, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=-0.05,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.58
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    # Critical for double-walled refractive emerald glass + golden fuel + 36 refractive glass shards
    scene.cycles.max_bounces = 24
    scene.cycles.transmission_bounces = 24
    scene.cycles.transparent_max_bounces = 30
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 1.25
        scene.cycles.volume_preview_step_rate = 1.25

    studio_compositor.setup_agx_compositor(
        mode="action", glare_threshold=2.20, glare_size=0.52,
        glare_strength=0.18, dispersion=0.001, vignette_factor=0.16,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = molotov_materials.build_molotov_materials(local_roots)
    env_info = molotov_env.build_molotov_environment(mats)

    hero_col = bpy.data.collections.new("Hero_Molotov_Assembly")
    col.children.link(hero_col)
    bottle_info = hero_molotov_bottle.build_hero_molotov_bottle(hero_col, mats, local_roots, env_info["lights"])
    vfx_info = hero_molotov_shatter_vfx.build_molotov_shatter_vfx(hero_col, mats, local_roots, env_info["lights"])

    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "bottle": bottle_info, "vfx": vfx_info, "camera": cam_obj,
    }


def _parse_frames_csv(csv_str: str, max_frame: int) -> list[int]:
    out: list[int] = []
    for tok in (t.strip() for t in csv_str.split(",") if t.strip()):
        if "-" in tok:
            a, b = tok.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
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
        pa, pb = [tuple(p.vertices) for p in ma.polygons], [tuple(p.vertices) for p in mb.polygons]
        if not pa or not pb:
            return False
        va, vb = [v.co.copy() for v in ma.vertices], [v.co.copy() for v in mb.vertices]
        return bool(BVHTree.FromPolygons(va, pa).overlap(BVHTree.FromPolygons(vb, pb)))
    finally:
        eval_a.to_mesh_clear(); eval_b.to_mesh_clear()


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` BVH collision + 3D camera-to-hero raycast clearance audit."""
    scene, env, btl, vfx, cam = built["scene"], built["env"], built["bottle"], built["vfx"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")

    glass, glass_cut, fuel, wick = btl["glass"], btl.get("glass_cut"), btl["fuel"], btl["wick_mesh"]
    cradle, base, grips = btl["launcher"]["cradle"], btl["launcher"]["base"], btl["launcher"]["grips"]
    wall, asphalt, apron = env["target_wall"], env["asphalt"], env["apron"]
    t_wick, shards = vfx["tumbling_wick"]["wick"], vfx["shards"]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| comp={comp_dev} | brand={btl['emboss'].name} & {env['wall_stencil'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_", "ProvingYard_Target_Wall", "Brand_Wall_Stencil")
    occluder_prefixes = (
        "Perimeter_Barrier_", "Sandbag_Berm_", "Oil_Drum_", "Range_Crate_",
        "Fence_", "Tripod_Worklight_", "Rubble_Pile_", "Target_Barrier_", "Cinder_",
    )

    # Static architectural clearance: wall/pilasters vs target barriers, cinder piers & rubble piles
    scene.frame_set(1)
    bpy.context.view_layer.update()
    deps0 = bpy.context.evaluated_depsgraph_get()
    wall_objs = [wall] + [o for o in bpy.data.objects if o.name.startswith("Target_Wall_Pilaster_")]
    prop_pfx = ("Target_Barrier_", "Cinder_", "Rubble_Pile_")
    prop_objs = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(prop_pfx) or (o.parent and o.parent.name.startswith(prop_pfx)))]
    for wo in wall_objs:
        for po in prop_objs:
            if _bvh_overlap_world(wo, po, deps0):
                collisions.append(f"static: BVH overlap `{wo.name}` vs `{po.name}`")

    audit_frames = sorted(set(C.QA_HERO_FRAMES) | {830, 874})
    for f in audit_frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. V2 Direct Transparent Glass X-Ray & shatter handoff invariants (ZERO half-sliced cutaway pop-in!)
        is_xray = (222 <= f <= 795)
        if glass_cut is not None:
            collisions.append(f"f={f}: half-sliced glass_cut must be removed in V2")
        xr_nd = built["materials"]["bottle_glass"].node_tree.nodes.get("XRay_Amount")
        xr_val = float(xr_nd.outputs[0].default_value) if xr_nd is not None else -1.0
        if is_xray and xr_val < 0.95:
            collisions.append(f"f={f}: bottle_glass XRay_Amount={xr_val:.2f} < 0.95 during transparent Beat 1B/1C")
        if (f <= 190 or f >= 822) and xr_val > 0.02:
            collisions.append(f"f={f}: bottle_glass XRay_Amount={xr_val:.2f} > 0.02 outside transparent window")
        if f < C.EV["glass_shatter"] and glass.hide_render:
            collisions.append(f"f={f}: intact bottle must remain continuously visible before EV['glass_shatter']")
        if f >= C.EV["glass_shatter"] and not glass.hide_render:
            collisions.append(f"f={f}: intact bottle must hide at EV['glass_shatter']")

        # 2. Exact world-space BVH collision checks (fuel uses +0.5mm Cycles inner wetting overlap; outer glass checked below)
        pairs: list[tuple[str, Any, Any]] = [
            ("bottle_vs_cradle", glass, cradle), ("bottle_vs_wick", glass, wick),
            ("bottle_vs_wall", glass, wall), ("bottle_vs_apron", glass, apron),
            ("launcher_base_vs_asphalt", base, asphalt), ("launcher_base_vs_apron", base, apron),
            ("tumbling_wick_vs_wall", t_wick, wall),
        ]
        pairs.extend((f"bottle_vs_{g.name}", glass, g) for g in grips)
        if f >= C.EV["glass_shatter"]:
            for idx, sh in enumerate(shards):
                pairs.extend(((f"shard{idx:02d}_vs_wall", sh, wall), (f"shard{idx:02d}_vs_apron", sh, apron)))
        f_col = 0
        for label, oa, ob in pairs:
            if _bvh_overlap_world(oa, ob, deps):
                collisions.append(f"f={f}: BVH overlap `{label}`")
                f_col += 1

        # 3. 3D camera-to-hero raycast clearance check (transparent Hero_Molotov_Glass IS the hero!)
        _, _, hero_ctr = cinema_camera.hero_focus_aabb_at(float(f))
        cam_pos = cam.matrix_world.translation.copy()
        tgt_pos = Vector(hero_ctr)
        ray_vec = tgt_pos - cam_pos
        ray_dist = ray_vec.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.05, ray_dist + 0.03))
        f_occ = 0
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hit_d = (hit_loc - cam_pos).length
            is_bad_env = any(hit_obj.name.startswith(p) for p in occluder_prefixes)
            is_unknown = not any(hit_obj.name.startswith(p) for p in allowed_prefixes)
            if (is_bad_env or is_unknown) and hit_d < (ray_dist - 0.005):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        bp = btl["bottle_root"].location
        print(
            f"  [f={f:4d}] xray={xr_val:4.2f} | intact={not glass.hide_render!s:5s} | btl=({bp.x:4.2f},{bp.z:4.2f}) "
            f"| ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}", flush=True,
        )

    from bpy_extras.object_utils import world_to_camera_view  # type: ignore[import-not-found]
    import math

    fb_l = env["lights"].get("fireball_practical")
    max_fb_w = 0.0
    for f_chk in range(C.EV["wick_vapor_touch"], C.TOTAL_FRAMES + 1, 10):
        scene.frame_set(f_chk)
        if fb_l is not None: max_fb_w = max(max_fb_w, float(fb_l.data.energy))
    if max_fb_w > 500.0 or max_fb_w < 200.0:
        collisions.append(f"Light_Fireball_Practical peak={max_fb_w:.1f}W outside [200, 500]W")

    ring_removed = (bpy.data.objects.get("VFX_Flash_Ignition_Ring") is None) and (bpy.data.materials.get("Mat_Flash_Ignition_Ring") is None)
    if not ring_removed: collisions.append("VFX_Flash_Ignition_Ring or Mat_Flash_Ignition_Ring still exists!")
    if bpy.data.objects.get("VFX_Ground_Fuel_Puddle") is not None:
        collisions.append("VFX_Ground_Fuel_Puddle plane must be removed in V2.2 (blended into asphalt shader)")

    rubble_stripped = int(env["props"].get("rubble_stripped_faces", 0))
    if rubble_stripped <= 0: collisions.append(f"concrete_rubble_pile base disk NOT stripped (removed={rubble_stripped})")

    # V2.5: Verify headspace vapor_r < inner_glass_r - 2mm & liquid fuel outer-wall containment + wetting overlap
    vap_ob = btl["headspace"]["vapor"]
    max_vap_excess = max((math.hypot(v.co.x, v.co.y) - (C.bottle_inner_radius(v.co.z) - 0.0020)) for v in vap_ob.data.vertices)
    if max_vap_excess >= 0.0:
        collisions.append(f"VFX_Headspace_Vapor exceeds inner_glass_r - 2mm by {max_vap_excess*1000:.2f}mm")
    scene.frame_set(855); bpy.context.view_layer.update()
    ef = fuel.evaluated_get(bpy.context.evaluated_depsgraph_get()); mf = ef.to_mesh()
    try:
        max_fuel_out = max((math.hypot(v.co.x, v.co.y) - (C.bottle_outer_radius(v.co.z) - 0.0012)) for v in mf.vertices if v.co.z >= 0.020)
    finally:
        ef.to_mesh_clear()
    if max_fuel_out > 0.0:
        collisions.append(f"Hero_Molotov_Fuel_Liquid exceeds outer glass safety margin by {max_fuel_out*1000:.2f}mm")

    scene.frame_set(620); bpy.context.view_layer.update()
    eg = glass.evaluated_get(bpy.context.evaluated_depsgraph_get()); mg = eg.to_mesh()
    try:
        min_ndc_y_620 = min((2.0 * world_to_camera_view(scene, cam, eg.matrix_world @ v.co).y - 1.0 for v in mg.vertices if v.co.z >= 0.220), default=-1.0)
    finally:
        eg.to_mesh_clear()
    if min_ndc_y_620 < -0.50: collisions.append(f"sub_frame_0620 macro neck min_ndc_y={min_ndc_y_620:+.3f} < -0.50")

    wgb_1215 = float(C.fireball_and_wall_burn_state(1215.0)["wall_gel_burn"])
    scene.frame_set(1215); bpy.context.view_layer.update()
    riv_ob = vfx["wall_vfx"]["rivulets"]
    if wgb_1215 != 0.0 or not riv_ob.hide_render:
        collisions.append(f"f=1215 pre-ignition fire violation: wall_gel_burn={wgb_1215:.3f}, riv_hidden={riv_ob.hide_render}")
    scene.frame_set(300); bpy.context.view_layer.update()
    vd_300 = float(built["materials"]["headspace_vapor"].node_tree.nodes["Vapor_Density"].outputs[0].default_value)
    if vd_300 < 0.75: collisions.append(f"f=300 headspace Vapor_Density={vd_300:.3f} < 0.75")

    print(
        f"=== V2.6 VERIFY | fb_peak={max_fb_w:.0f}W | shutter={scene.render.motion_blur_shutter:.2f} | ring_rm={ring_removed} "
        f"| vap_margin={-max_vap_excess*1000:+.2f}mm | f620_neckY={min_ndc_y_620:+.3f} "
        f"| f1215_wall_gel_burn={wgb_1215:.3f} (riv_hidden={riv_ob.hide_render}) | f300_vapor_dens={vd_300:.3f} ===", flush=True,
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
    ap.add_argument("--frames-dir", default="/tmp/molotov_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve(); bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp)); print(f"[Save] {bp}", flush=True)
    if args.dry_run:
        return _run_dry_run_audit(built)

    ratio = (C.FPS / float(args.render_fps)) if (args.render_fps and args.render_fps != C.FPS) else 1.0
    max_out_f = int(round(C.TOTAL_FRAMES / ratio)) if ratio != 1.0 else C.TOTAL_FRAMES
    out_dir = Path(args.frames_dir).resolve(); out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames, max_out_f)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    )
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio) if ratio != 1.0 else float(f)
        if ratio != 1.0:
            fi = int(src_f); scene.frame_set(fi, subframe=src_f - fi)
        else:
            scene.frame_set(f)
        scene.render.motion_blur_shutter = 0.38 if (829.0 <= src_f <= 873.0) else 0.54
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
