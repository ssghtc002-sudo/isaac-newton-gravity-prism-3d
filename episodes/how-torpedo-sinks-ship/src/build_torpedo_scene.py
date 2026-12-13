"""build_torpedo_scene.py — Blender 5.3.0 Master Scene Builder for `how-torpedo-sinks-ship` (<= 240 lines)."""
from __future__ import annotations

import argparse
import math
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
import hero_torpedo  # noqa: E402
import hero_torpedo_vfx  # noqa: E402
import hero_warship  # noqa: E402
import studio_compositor  # noqa: E402
import torpedo_contract as C  # noqa: E402
import torpedo_env  # noqa: E402
import torpedo_materials  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.25
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    """Create canonical local-space coordinate roots shared by materials, environment, heroes & VFX."""
    torp = _make_empty("Torpedo_Root", (C.TORPEDO_START_X, 0.0, C.TORPEDO_APPROACH_Z), col)
    ship = _make_empty("Warship_Root", (0.0, 0.0, 0.0), col)
    env = _make_empty("Ocean_Env_Root", (0.0, 0.0, C.WATERLINE_Z), col)
    blast = _make_empty("Subsea_Blast_Root", C.DET_POS, col)
    jet = _make_empty("WaterHammer_Jet_Root", C.DET_POS, col)
    return {
        "hero": ship,
        "torpedo": torp,
        "flux": torp,
        "ship": ship,
        "env": env,
        "ocean": env,
        "blast": blast,
        "bubble": blast,
        "jet": jet,
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-torpedo-sinks-ship` Blender 5.3.0 Mode D subsea AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.45,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    studio_compositor.apply_native_4k_cycles_turbo(scene, scale_pct)
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    scene.cycles.volume_step_rate = 2.6
    scene.cycles.volume_max_steps = 48

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.18,
        glare_size=0.55,
        glare_strength=0.34,
        dispersion=0.002,
        vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(torpedo_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(torpedo_env, "build_environment", "build_environment_and_lighting")(col, mats, local_roots)
    torp_info = hero_torpedo.build_hero_torpedo(col, mats, local_roots)
    ship_info = hero_warship.build_hero_warship(col, mats, local_roots)
    vfx_info = hero_torpedo_vfx.build_hero_torpedo_vfx(col, mats, local_roots, torp_info["root"])
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s ({len(bpy.data.objects)} objs)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "torpedo": torp_info,
        "warship": ship_info,
        "vfx": vfx_info,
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


def _bvh_overlap(obj_a: Any, obj_b: Any, deps: Any) -> bool:
    import bmesh  # type: ignore[import-not-found]
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    if obj_a is None or obj_b is None or obj_a.hide_render or obj_b.hide_render:
        return False
    trees = []
    for o in (obj_a, obj_b):
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ev.matrix_world)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
        ev.to_mesh_clear()
    return len(trees[0].overlap(trees[1])) > 0


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    from mathutils import Vector  # type: ignore[import-not-found]
    import torpedo_cam_contract as CC

    scene, torp, ship, vfx, cam = built["scene"], built["torpedo"], built["warship"], built["vfx"], built["camera"]
    pre_det_open = C.nose_cutaway_open(float(C.EV["warhead_detonate"] - 1))
    assert pre_det_open == 0.0, f"Nose cutaway not sealed before detonation: {pre_det_open}"
    for lname in ("Light_B1_Macro_Key", "Light_B1_Macro_Rim", "Light_Ship_Top_Caustic",
                  "Light_Ship_Abyssal_Rim", "KeelBay_SteelRim_Light", "Light_Detonation_Blast"):
        lo = bpy.data.objects.get(lname)
        assert lo is not None and not lo.visible_glossy, f"Large AREA/blast light must have visible_glossy=False: {lname}"
    spec_lo = bpy.data.objects.get("Torpedo_FuseBay_SpecKey")
    assert spec_lo is not None and spec_lo.visible_glossy, "Torpedo_FuseBay_SpecKey must have visible_glossy=True"

    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| transparent_bounces={scene.cycles.transparent_max_bounces} | comp_dev={scene.render.compositor_device} "
        f"| motion_blur={scene.render.use_motion_blur} | brand='{torp['brand'].data.body}' "
        f"| pre_det_cutaway={pre_det_open:.1f} | large_area_glossy=False | fuse_spec=True ===",
        flush=True,
    )
    collisions: list[str] = []
    ray_occlusions: list[str] = []
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        tx, tz = torp["root"].location.x, torp["root"].location.z
        t_vis = int(not torp["root"].hide_render)
        bx, bz = ship["bow_root"].location.x, ship["bow_root"].location.z
        bp = math.degrees(-ship["bow_root"].rotation_euler.y)
        bub, jet = vfx["gas_bubble"]["bubble"], vfx["water_hammer"]["jet"]
        bub_r = bub.scale.x if not bub.hide_render else 0.0
        jet_h = jet.scale.z if not jet.hide_render else 0.0
        cx, cy = cam.location.x, cam.location.y

        if f <= 660:
            active_torp = torp["hull_cut"] if not torp["hull_cut"].hide_render else torp["hull_body"]
            if _bvh_overlap(active_torp, ship["intact_hull"], deps):
                collisions.append(f"f={f}: torpedo overlaps Destroyer_Intact_Hull")

        pose = CC.camera_pose_at(float(f))
        cam_p, tgt_p = cam.matrix_world.translation.copy(), Vector(pose["tgt"])
        rv = tgt_p - cam_p
        rd = rv.length
        hit, hloc, _, _, hobj, _ = scene.ray_cast(deps, cam_p, rv.normalized(), distance=max(0.05, rd - 0.02))
        hname = hobj.name if (hit and hobj is not None) else "CLEAR"
        blockers = ("Env_AbyssalSeabed", "GodRay_", "Destroyer_") if f <= 660 else ("Env_AbyssalSeabed", "GodRay_")
        if hit and hobj is not None and hobj.name.startswith(blockers) and (hloc - cam_p).length < (rd - 0.05):
            ray_occlusions.append(f"f={f}: ray blocked by `{hobj.name}`")
        print(
            f"  [f={f:4d}] cam=({cx:+6.1f},{cy:+6.1f}) torp=({tx:+5.1f},{tz:+5.1f},vis={t_vis}) "
            f"bow=(x={bx:+4.1f},z={bz:+5.1f},p={bp:+5.1f}d) bubR={bub_r:4.1f}m jetH={jet_h:4.1f}m ray={hname}",
            flush=True,
        )
    s0, s1 = C.ship_hull_state(1703.0), C.ship_hull_state(1704.0)
    z_pre = float(s0["heave_z"]) - 3.80 * float(s0["sag_u"])
    z_post = float(s1["bow_loc"][2])
    assert abs(z_post - z_pre) < 0.25, f"Snap Z jump f1703->f1704: {z_pre:.2f} -> {z_post:.2f}"
    print(f"=== SNAP CONTINUITY f1703->f1704 | z: {z_pre:+.2f}->{z_post:+.2f}m | pitch: {math.degrees(s0['bow_pitch_rad']):+.1f}->{math.degrees(s1['bow_pitch_rad']):+.1f}deg ===", flush=True)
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
    ap.add_argument("--frames-dir", default="/tmp/torpedo_frames")
    ap.add_argument("--use-8bit", action="store_true", default=True)
    ap.add_argument("--use-16bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    ap.add_argument("--render-fps", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    use_8bit = False if args.use_16bit else bool(args.use_8bit)
    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=use_8bit)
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
