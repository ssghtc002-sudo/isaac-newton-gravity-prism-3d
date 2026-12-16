"""build_claymore_scene.py — Blender 5.3.0 Master Scene Builder for `how-claymore-mine-works` (<= 240 lines)."""
from __future__ import annotations

import argparse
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
import claymore_characters  # noqa: E402
import claymore_contract as C  # noqa: E402
import claymore_env  # noqa: E402
import claymore_materials  # noqa: E402
import hero_claymore_fan_targets  # noqa: E402
import hero_claymore_mine  # noqa: E402
import hero_claymore_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    stage = _make_empty("Root_Stage", (0.0, 0.0, 0.0), col)
    mine = _make_empty("Root_ClaymoreMine", (0.0, 0.0, 0.0), col)
    clacker = _make_empty("Root_M57Clacker", C.CLACKER_POS, col)
    return {
        "stage": stage,
        "env": stage,
        "hero": mine,
        "mine": mine,
        "c4": mine,
        "clacker": clacker,
        "wire": stage,
        "fan": stage,
        "targets": _make_empty("Root_Targets", (C.TARGET_ARC_R_M, 0.0, 0.0), col),
        "backblast": _make_empty("Root_Backblast", (-0.80, 0.0, 0.25), col),
        "berm": _make_empty("Root_Berm", (C.BERM_X, 0.0, 0.0), col),
        "soldier": _make_empty("Root_Soldier", C.SOLDIER_POS, col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-claymore-mine-works` Blender 5.3.0 Cycles AgX scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.38,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.04,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.diffuse_bounces = 6
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 4
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.20,
        glare_size=0.52,
        glare_strength=0.32,
        dispersion=0.002,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(claymore_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(claymore_env, "build_environment", "build_env")(col, mats, local_roots)
    mine_info = hero_claymore_mine.build_hero_claymore_mine(col, mats, local_roots)
    fan_info = hero_claymore_fan_targets.build_hero_fan_and_targets(col, mats, local_roots)
    vfx_info = hero_claymore_vfx.build_claymore_vfx(col, mats, local_roots)
    soldier_info = claymore_characters.build_claymore_soldier(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "mine": mine_info,
        "fan": fan_info,
        "vfx": vfx_info,
        "soldier": soldier_info,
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


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    from mathutils import Vector  # type: ignore[import-not-found]
    scene, mine, fan, vfx, soldier, cam = built["scene"], built["mine"], built["fan"], built["vfx"], built["soldier"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    balls_d, casing, cnc_rear = fan["balls"], mine["casing"], mine["cutaway"]["cnc_rear"]
    brand, lever_piv = mine["brand"], mine["clacker"]["pivot"]
    sk_fan, plume0 = balls_d["obj"].data.shape_keys.key_blocks["Fan_Launch_60deg"], vfx["backblast_plumes"][3]
    n_wgt = sum(1 for o in bpy.data.objects if o.name.upper().startswith(("WGT-", "WGT_", "CS_", "WGTS_")))
    env_l = built["env"]["lights"]
    fb_l, sw_l = vfx["forward_blast"]["light"], vfx["forward_blast"]["sweep_light"]

    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} | WGTs={n_wgt} "
        f"| transparent_bounces={scene.cycles.transparent_max_bounces} | comp={comp_dev} "
        f"| brand={brand.name} | balls={balls_d['count']} (neg_x={balls_d['neg_x_count']}) "
        f"| soldier_meshes={len(soldier['meshes'])} ===",
        flush=True,
    )
    collisions: list[str] = []
    ray_occlusions: list[str] = []
    if n_wgt > 0:
        collisions.append(f"Leftover Rigify WGT objects: {n_wgt}")
    cap = mine["blasting_cap"]
    scene.frame_set(330); bpy.context.view_layer.update()
    cap_xmax = max((cap.matrix_world @ v.co).x for v in cap.data.vertices)
    print(f"  [CAP CHECK f=330] Claymore_M4_BlastingCap world x_max={cap_xmax:+.5f}m (limit <= +0.00100m)", flush=True)
    if cap_xmax > 0.001:
        collisions.append(f"M4 BlastingCap protrudes past front shell: x_max={cap_xmax:+.5f}m > +0.001m")
    scene.frame_set(78); bpy.context.view_layer.update()
    cl_body = mine["clacker"]["body"]
    if cl_body is not None:
        cl_ymin = min((cl_body.matrix_world @ v.co).y for v in cl_body.data.vertices)
        cl_ymax = max((cl_body.matrix_world @ v.co).y for v in cl_body.data.vertices)
        arm = soldier["armature"]
        rh_p = arm.matrix_world @ arm.pose.bones["hand_fk.R"].head
        print(f"  [M57 CHECK f=78] body_Y=[{cl_ymin:+.4f},{cl_ymax:+.4f}] | hand_fk.R=({rh_p.x:+.4f},{rh_p.y:+.4f},{rh_p.z:+.4f})", flush=True)

    occ_prefixes = ("Env_Pine", "Env_Berm", "Env_Forest", "Env_Moss", "Env_SupplyCrate", "Env_AmmoBox", "Env_Sandbag")
    for f in (78, 155, 175, 210, 324, 590, 820, 930, 984, 990, 1005, 1135, 1248, 1460):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f))
        cam_p, tgt_p = cam.matrix_world.translation.copy(), Vector(pose["tgt"])
        ray_v = tgt_p - cam_p
        ray_d = ray_v.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_p, ray_v.normalized(), distance=max(0.05, ray_d - 0.04))
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None and hit_obj.name.startswith(occ_prefixes):
            hd = (hit_loc - cam_p).length
            if hd < (ray_d - 0.08):
                ray_occlusions.append(f"f={f}: ray blocked at {hd:.3f}m/{ray_d:.3f}m by `{hit_obj.name}`")
        lev_deg = lever_piv.rotation_euler.y * 57.2958
        intact_vis = (not casing.hide_render) if casing is not None else False
        cut_vis = not cnc_rear.hide_render
        cf_w, cs_w = env_l["cutaway_fill"].data.energy, env_l["cutaway_spec"].data.energy
        print(
            f"  [f={f:4d}] lev={lev_deg:4.1f}d | intact={intact_vis!s:5s} cut={cut_vis!s:5s} "
            f"| cutL=({cf_w:.0f}W,{cs_w:.0f}W) blastL=({fb_l.data.energy:.0f}W,{sw_l.data.energy:.0f}W) "
            f"| sk={sk_fan.value:.2f} bbX={plume0.location.x:+.2f}m | ray={hit_name}",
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
    ap.add_argument("--frames-dir", default="/tmp/claymore_frames")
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
