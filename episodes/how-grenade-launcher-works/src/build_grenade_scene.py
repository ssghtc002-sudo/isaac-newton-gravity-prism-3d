"""build_grenade_scene.py — Blender 5.3.0 Master Scene Builder for `how-grenade-launcher-works` (<= 350 lines)."""
from __future__ import annotations

import argparse
import math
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
import grenade_contract as C  # noqa: E402
import hero_launcher_grenade  # noqa: E402
import hero_launcher_m203  # noqa: E402
import hero_launcher_vfx  # noqa: E402
import launcher_env  # noqa: E402
import launcher_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.05
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_Range_Env", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_M203_Hero", C.BREECH_POS, col),
        "plywood": _make_empty("Root_Plywood_5m", C.PLYWOOD_5M_POS, col),
        "sandbag": _make_empty("Root_Sandbag_22m", C.SANDBAG_22M_POS, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-grenade-launcher-works` Blender 5.3.0 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.38, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=-0.05,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.38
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
        mode="action", glare_threshold=1.22, glare_size=0.52,
        glare_strength=0.32, dispersion=0.001, vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = launcher_materials.build_all_materials(local_roots)
    env_info = launcher_env.build_environment(col, mats, local_roots)
    m203_info = hero_launcher_m203.build_hero_m203(col, mats, local_roots)
    grenade_info = hero_launcher_grenade.build_hero_grenade(col, mats, m203_info["recoil_root"], local_roots)
    vfx_info = hero_launcher_vfx.build_launcher_vfx(col, mats, m203_info, grenade_info, env_info)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "m203": m203_info, "grenade": grenade_info, "vfx": vfx_info, "camera": cam_obj,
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


def _world_bvh(obj: Any, deps: Any) -> Any | None:
    if obj is None or obj.type != "MESH" or obj.hide_render:
        return None
    bvh = BVHTree.FromObject(obj, deps)
    return bvh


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


def _bvh_overlap_groups(objs_a: list[Any], objs_b: list[Any], deps: Any) -> str | None:
    """World-space BVH overlap check between two mesh lists (skips hidden or non-mesh objects)."""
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
    scene, env, m203, gr, cam = built["scene"], built["env"], built["m203"], built["grenade"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")

    terrain = env["terrain"]
    ply_sheet = next((o for o in env["plywood_5m_root"].children_recursive if o.name == "Env_Plywood_5m_Sheet"), None)
    bench_main = env["props"].get("military_range_crate", [None])[0]
    bench_mesh = next((o for o in bench_main.children_recursive if o.type == "MESH"), None) if bench_main else None
    stand_mesh = m203["stand_objs"][0]
    cut_objs = m203["cutaway_objs"]
    barrel_cut, rifling_obj, obsidian_obj, breech_wall = cut_objs[0], cut_objs[1], cut_objs[2], cut_objs[4]
    m203_intact = m203["intact_swap"][0] if m203["intact_swap"] else None
    dud_mesh = next((o for o in gr["dud_glb"].children_recursive if o.type == "MESH"), None)
    intact_gr_mesh = next((o for o in gr["intact_glb"].children_recursive if o.type == "MESH"), None)
    bc, wh, mech = gr["breech_case"], gr["warhead"], m203["mech"]

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| comp={comp_dev} | brand={m203['brand_stencil'].name} ===",
        flush=True,
    )

    collisions: list[str] = []
    ray_occlusions: list[str] = []
    allowed_prefixes = ("M203_", "M406_", "Hero_M4_", "Hero_M203_", "VFX_", "Env_Plywood_5m_", "Env_Berm_")
    occluder_prefixes = ("Env_Hillside_", "Env_Pine_", "Env_Boulder_", "Env_FiringBench_", "Env_AmmoCan_", "Hero_Range_TestStand")
    m203_all = [*m203["intact_swap"], *cut_objs, m203["collar"], mech["guard"], mech["trigger_mesh"]]

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Cutaway, brand stencil & plywood visibility invariants
        is_cut_beat = (111 <= f <= 863) or (1051 <= f <= 1257)
        ply_vis = (not ply_sheet.hide_render) if ply_sheet is not None else False
        if f < 1495 and ply_vis:
            collisions.append(f"f={f}: 5m plywood must be hidden before Beat 3C")
        if f >= 1495 and not ply_vis:
            collisions.append(f"f={f}: 5m plywood must be visible on Beat 3C")
        if is_cut_beat and (not m203["brand_rib"].hide_render or not m203["brand_stencil"].hide_render):
            collisions.append(f"f={f}: brand plate/stencil must be hidden during cutaway")

        # 2. Expanded BVH world-space collision suite (static, dynamic & internal precision pairs)
        group_pairs = [
            ("stand_vs_barrel", [stand_mesh], [barrel_cut, m203_intact]),
            ("m203_vs_bench", [m203_intact], [bench_mesh]),
            ("m4_vs_m203", m203["m4_meshes"], m203_all),
            ("m4_vs_stand", m203["m4_meshes"], m203["stand_objs"]),
            ("case_vs_barrel", [bc["case"]], [barrel_cut, obsidian_obj]),
            ("disk_vs_cup", [bc["disk"]], [bc["cup"]]),
            ("pin_vs_breech", [mech["firing_pin"]], [breech_wall]),
            ("warhead_band_vs_rifling", [wh["olive_cut"], wh["ogive_cut"], wh["spin_band"]], [rifling_obj, barrel_cut, bc["case"]]),
            ("weights_vs_rotor", wh["weights"], [wh["rotor"], wh["det_core"]]),
            ("weights_springs_vs_ogive", [*wh["weights"], *wh["springs"]], [wh["ogive_cut"], wh["olive_cut"]]),
            ("warhead_vs_terrain_ply", [wh["olive_cut"], intact_gr_mesh], [terrain, ply_sheet]),
            ("dud_vs_terrain_ply", [dud_mesh], [terrain, ply_sheet]),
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
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.05, ray_dist + 0.025))
        f_occ = 0
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hit_d = (hit_loc - cam_pos).length
            is_bad_env = any(hit_obj.name.startswith(p) for p in occluder_prefixes)
            is_closed_cut = is_cut_beat and (
                hit_obj in m203["intact_swap"]
                or (hit_obj.name in ("M203_Cutaway_Barrel", "M203_Cutaway_Handguard") and hit_d < ray_dist - 0.005)
            )
            is_unknown = not any(hit_obj.name.startswith(p) for p in allowed_prefixes)
            if (is_bad_env or is_closed_cut or is_unknown) and hit_d < (ray_dist - 0.005):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        rx = C.recoil_and_launch_state(float(f))["recoil_x_m"]
        gp = gr["dud_root"].location if f >= 1495 else gr["flight_root"].location
        print(
            f"  [f={f:4d}] cut={not barrel_cut.hide_render!s:5s} | ply={ply_vis!s:5s} | recX={rx*1000:+5.1f}mm "
            f"| gr=({gp.x:5.2f},{gp.z:4.2f}) | ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}",
            flush=True,
        )

    # 4. Verify dud_glb nose kisses X=4.99m at BONK impact frame f=1533 with 0 BVH overlap against plywood
    f_bonk = C.EV["plywood_bonk_dud"]
    scene.frame_set(f_bonk)
    bpy.context.view_layer.update()
    deps_b = bpy.context.evaluated_depsgraph_get()
    dud_nose_x = max((dud_mesh.matrix_world @ Vector(c)).x for c in dud_mesh.bound_box) if dud_mesh else 0.0
    if not (4.980 <= dud_nose_x <= 4.995):
        collisions.append(f"f={f_bonk}: dud_glb nose X={dud_nose_x:.4f}m not kissing 4.99m plywood face")
    if _bvh_overlap_world(dud_mesh, ply_sheet, deps_b):
        collisions.append(f"f={f_bonk}: BVH overlap `dud_vs_plywood` at BONK impact")
    print(f"  [BONK f={f_bonk}] dud_nose_x={dud_nose_x:.4f}m (target ~4.990m, plywood front=4.9905m)", flush=True)

    # 5. Round-3 Surgical Verification: f=1398 helical spring >= 5.5mm, spin arcs clear of -Y, polymer charcoal <= 0.02
    scene.frame_set(1398)
    bpy.context.view_layer.update()
    sp_top = wh["springs"][0]
    sp_inv = gr["flight_root"].matrix_world.inverted()
    sp_zs = [(sp_inv @ sp_top.matrix_world @ v.co).z for v in sp_top.data.vertices]
    sp_len_mm = (max(sp_zs) - min(sp_zs)) * 1000.0
    if sp_len_mm < 5.5:
        collisions.append(f"f=1398: M406_SafetySpring_Top length={sp_len_mm:.2f}mm < 5.5mm")
    spin_arcs = built["vfx"]["airburst"]["spin_arcs"]
    sa_pts = [sp_inv @ spin_arcs.matrix_world @ v.co for v in spin_arcs.data.vertices]
    sa_min_y, sa_max_x = min(p.y for p in sa_pts), max(p.x for p in sa_pts)
    if sa_min_y <= 0.0 or sa_max_x >= -0.014:
        collisions.append(f"f=1398: VFX_SpinArming_ExteriorArcs invades -Y/fuze (min_y={sa_min_y:.4f}m, max_x={sa_max_x:.4f}m)")
    poly_mat = built["materials"]["handguard_polymer"]
    poly_bsdf = next(n for n in poly_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    poly_rgb = tuple(float(c) for c in poly_bsdf.inputs["Base Color"].default_value[:3])
    if max(poly_rgb) > 0.02:
        collisions.append(f"Mat_M203_Handguard_Polymer charcoal RGB={poly_rgb} > 0.02")
    print(f"  [R3 QA] f=1398 spring_len={sp_len_mm:.2f}mm (>=5.5mm) | spin_arcs min_y={sa_min_y:+.4f}m max_x={sa_max_x:+.4f}m | polymer_rgb=({poly_rgb[0]:.3f},{poly_rgb[1]:.3f},{poly_rgb[2]:.3f})", flush=True)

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
    ap.add_argument("--frames-dir", default="/tmp/grenade_launcher_frames")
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
