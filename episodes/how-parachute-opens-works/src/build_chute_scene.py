"""build_chute_scene.py — Blender 5.3.0 Master Scene Builder for `how-parachute-opens-works` (<= 350 lines)."""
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

import chute_env  # noqa: E402
import chute_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_chute_canopy_vfx  # noqa: E402
import hero_chute_skydiver  # noqa: E402
import parachute_contract as C  # noqa: E402
import studio_compositor  # noqa: E402
import studio_framing_qa as QA  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.08
    obj.location = Vector(loc)
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    canopy_r = _make_empty("Hero_CanopySystem_Root", (0.0, 0.0, 0.0), col)
    return {
        "env": _make_empty("Env_HighAltitude_Root", (0.0, 0.0, 0.0), col),
        "skydiver": _make_empty("Hero_Skydiver_Root", C.SKYDIVER_POS, col),
        "pack": _make_empty("Hero_Pack_Root", (0.0, 0.0, 0.0), col),
        "canopy": canopy_r,
        "chute": canopy_r,
        "hero": canopy_r,
        "slider": _make_empty("Hero_Slider_Root", (0.0, 0.0, C.SLIDER_TOP_Z), col),
        "vfx": canopy_r,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-parachute-opens-works` Blender 5.3.0 Cycles AgX Mode C high-altitude scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=cinema_camera.MOTION_BLUR_SHUTTER, use_16bit_png=(not use_8bit),
        look="AgX - Punchy", exposure=-0.04,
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
        mode="cinema", glare_threshold=4.20, glare_size=0.35,
        glare_strength=0.04, dispersion=0.0, vignette_factor=0.08,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = chute_materials.build_materials(local_roots)
    env_info = chute_env.build_environment(col, mats, local_roots)
    diver_info = hero_chute_skydiver.build_hero_skydiver(col, mats, local_roots)
    chute_info = hero_chute_canopy_vfx.build_canopy_slider_and_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "skydiver": diver_info, "chute": chute_info, "camera": cam_obj,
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


def _eval_min_ndc_y(objs: list[Any], deps: Any, pose: dict[str, Any]) -> tuple[float, float]:
    """Return `(min_ndc_y, max_ndc_y)` across evaluated world vertices of `objs`."""
    ys: list[float] = []
    for o in objs:
        if o is None or o.type != "MESH" or o.hide_render:
            continue
        eo = o.evaluated_get(deps)
        me = eo.to_mesh()
        try:
            mw = eo.matrix_world
            n_v = len(me.vertices)
            step = max(1, n_v // 250)
            for idx in range(0, n_v, step):
                w = mw @ me.vertices[idx].co
                _, ny, nd = QA.project_world_to_ndc((w.x, w.y, w.z), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], 36.0, 20.25)
                if nd > 0.1:
                    ys.append(ny)
        finally:
            eo.to_mesh_clear()
    return (min(ys), max(ys)) if ys else (0.0, 0.0)


def _eval_world_z_bounds(objs: list[Any], deps: Any) -> tuple[float, float]:
    zs: list[float] = []
    for o in objs:
        if o is None or o.type != "MESH" or o.hide_render: continue
        eo = o.evaluated_get(deps); me = eo.to_mesh()
        try:
            mw = eo.matrix_world
            for idx in range(0, len(me.vertices), max(1, len(me.vertices) // 250)):
                zs.append((mw @ me.vertices[idx].co).z)
        finally:
            eo.to_mesh_clear()
    return (min(zs), max(zs)) if zs else (0.0, 0.0)


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive V2.3 `--dry-run` BVH, raycast, body-prune, 24-line grommet-routing, slider<helmet & NDC audit."""
    scene, div, ch, cam, env = built["scene"], built["skydiver"], built["chute"], built["camera"], built["env"]
    all_lines = [*(x[0] for x in ch["lower_lines"]), *(x[0] for x in ch["upper_lines"])]
    rig, h_root = div["rig"], div["helmet_root"]
    collisions, ray_occlusions, qa_fails = [], [], []
    body_obj = div.get("body_obj")
    bad_body_verts = sum(1 for v in body_obj.data.vertices if v.co.z < 1.54) if (body_obj and body_obj.type == "MESH") else -1
    if bad_body_verts != 0:
        qa_fails.append(f"body_prune: {bad_body_verts} body verts below z=1.54m (must be 0!)")
    print(f"=== DRY-RUN AUDIT V2.3 | objs={len(bpy.data.objects)} | mats={len(built['materials'])} | body_z<1.54={bad_body_verts} | comp={getattr(scene.render, 'compositor_device', 'CPU')} ===", flush=True)
    occluder_prefixes = ("Env_Patchwork_", "Env_Sunlit_", "Env_Cloud_", "Env_JumpPlane_")

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        pose = cinema_camera.camera_pose_at(float(f))

        group_pairs = [
            ("container_vs_body", div["container_meshes"], div["body_meshes"]),
            ("helmet_vs_container", div["helmet_meshes"], div["container_meshes"]),
            ("ripcord_vs_container", div["ripcord_meshes"], div["container_meshes"]),
            ("curved_pin_vs_container", [div["curved_pin"]], div["container_meshes"]),
            ("pilot_vs_container", [ch["pilot_mesh"]], div["container_meshes"]),
            ("dbag_vs_container", [ch["dbag_mesh"]], div["container_meshes"]),
            ("dbag_vs_lines", [ch["dbag_mesh"]], all_lines),
            ("dbag_vs_canopy", [ch["dbag_mesh"]], ch["cells"]),
            ("risers_vs_container", div["risers"], div["container_meshes"]),
            ("arms_vs_torso", div["arm_meshes"], [div["torso_mesh"]]),
            ("slider_vs_canopy", [ch["slider_cloth"], *ch["grommets"]], ch["cells"]),
            ("slider_vs_risers", [ch["slider_cloth"], *ch["grommets"]], div["risers"]),
            ("slider_vs_helmet", [ch["slider_cloth"], *ch["grommets"]], div["helmet_meshes"]),
            ("grommets_vs_slider_cloth", ch["grommets"], [ch["slider_cloth"]]),
            ("lines_vs_grommets", all_lines, ch["grommets"]),
            ("pilot_vs_canopy", [ch["pilot_mesh"]], ch["cells"]),
        ]
        f_col = 0
        for label, ga, gb in group_pairs:
            hit_pair = _bvh_overlap_groups(ga, gb, deps)
            if hit_pair is not None:
                collisions.append(f"f={f}: BVH overlap `{label}` ({hit_pair})"); f_col += 1

        _, _, hero_ctr = cinema_camera.hero_focus_aabb_at(float(f))
        cam_pos, tgt_pos = cam.matrix_world.translation.copy(), Vector(hero_ctr)
        ray_vec = tgt_pos - cam_pos; ray_dist = ray_vec.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_vec.normalized(), distance=max(0.05, ray_dist + 0.05))
        f_occ, hit_name = 0, (hit_obj.name if (hit and hit_obj is not None) else "CLEAR")
        if hit and hit_obj is not None and any(hit_obj.name.startswith(p) for p in occluder_prefixes) and (hit_loc - cam_pos).length < (ray_dist - 0.02):
            ray_occlusions.append(f"f={f}: ray blocked by `{hit_obj.name}`"); f_occ += 1

        head_w, helm_w = rig.matrix_world @ rig.pose.bones["head"].head, h_root.matrix_world.translation
        h_dist = (helm_w - head_w).length
        if h_dist > 0.095: qa_fails.append(f"f={f}: helmet detached (dist={h_dist:.3f}m)")
        if f in (1488, 1656) and not (0.02 <= (helm_w.z - head_w.z) <= 0.09): qa_fails.append(f"f={f}: upright helmet dz={helm_w.z - head_w.z:+.3f}m")
        div_lo_y, div_hi_y = _eval_min_ndc_y(div["body_meshes"], deps, pose)
        if f in (666, 1134, 1344) and div_lo_y < -0.48: qa_fails.append(f"f={f}: divY={div_lo_y:+.3f} < -0.48")
        if f in (1488, 1656) and div_lo_y < -0.46: qa_fails.append(f"f={f}: divY={div_lo_y:+.3f} < -0.46")

        extra = ""
        if f == 96 and env.get("jump_plane") is not None:
            jp = env["jump_plane"].matrix_world.translation
            jx, jy, _ = QA.project_world_to_ndc((jp.x, jp.y, jp.z), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], 36.0, 20.25)
            extra = f" | planeNDC=({jx:+.2f},{jy:+.2f})"
            if not (-0.85 <= jx <= -0.05 and 0.20 <= jy <= 0.85): qa_fails.append(f"f=96: planeNDC=({jx:+.2f},{jy:+.2f})")
        elif f == 924:
            s_up = (ch["slider_root"].matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0))).normalized()
            dot_top = s_up.dot((cam_pos - ch["slider_root"].matrix_world.translation).normalized())
            g_pos = {t: gr.matrix_world.translation.copy() for t, gr in ch["grommet_roots"].items()}
            errs = [((lo.matrix_world @ Vector((0.0, 0.0, 1.0))) - g_pos[t]).length for lo, t, _ in ch["lower_lines"]]
            errs.extend((lo.matrix_world.translation - g_pos[t]).length for lo, t, _, _, _ in ch["upper_lines"])
            max_g = max(errs) if errs else 0.0
            extra = f" | sliderTopDot={dot_top:+.2f} max_grommet_err={max_g*1000:.2f}mm"
            if dot_top < 0.50: qa_fails.append(f"f=924: sliderTopDot={dot_top:+.2f} < 0.50")
            if max_g >= 0.012: qa_fails.append(f"f=924: max_grommet_err={max_g:.4f}m >= 0.012m")
        elif f in (1134, 1344, 1488, 1656):
            c_top = ch["canopy_root"].matrix_world @ Vector((0.0, 0.0, 0.38))
            p_w, d_w = ch["pilot_root"].matrix_world.translation, ch["dbag_root"].matrix_world.translation
            extra = f" | pilY={p_w.y:+.2f} pilZ={p_w.z:+.2f}>{c_top.z:+.2f}"
            if p_w.y < c_top.y + 0.4 or d_w.y < c_top.y + 0.3: qa_fails.append(f"f={f}: pilot/dbag not aft of canopy top!")
            if p_w.z < c_top.z + 0.3 or d_w.z < c_top.z + 0.2: qa_fails.append(f"f={f}: pilot/dbag not above canopy top!")
            if not ch["ribbons"].hide_render: qa_fails.append(f"f={f}: wind streaks visible under canopy!")
            if f in (1488, 1656):
                _, h_z1 = _eval_world_z_bounds(div["helmet_meshes"], deps)
                sl_z0, _ = _eval_world_z_bounds([ch["slider_cloth"], ch["slider_tapes"], *ch["grommets"]], deps)
                extra += f" | slMinZ={sl_z0:.3f}>hMaxZ={h_z1:.3f}"
                if sl_z0 <= h_z1 + 0.05: qa_fails.append(f"f={f}: slider_min_z={sl_z0:.3f} <= helmet_max_z+0.05={h_z1+0.05:.3f}!")
        print(f"  [f={f:4d}] helm_d={h_dist:.3f}m | divY=[{div_lo_y:+.2f},{div_hi_y:+.2f}] | ray={hit_name:22s} | col={f_col} occ={f_occ}{extra}", flush=True)

    print(f"=== DRY-RUN RESULT | collisions={len(collisions)} | ray_occlusions={len(ray_occlusions)} | qa_fails={len(qa_fails)} ===", flush=True)
    for msg in collisions + ray_occlusions + qa_fails:
        print(f"  [FAIL] {msg}", flush=True)
    return 1 if (collisions or ray_occlusions or qa_fails) else 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--qa-frames", action="store_true")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/parachute_frames")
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
