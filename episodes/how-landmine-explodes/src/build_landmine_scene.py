"""build_landmine_scene.py — Blender 5.3.0 Master Scene Builder for `how-landmine-explodes` (<= 240 lines)."""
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
import hero_landmine_body  # noqa: E402
import hero_landmine_dummy  # noqa: E402
import hero_landmine_vfx  # noqa: E402
import landmine_contract as C  # noqa: E402
import landmine_env  # noqa: E402
import landmine_materials  # noqa: E402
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
    canister = _make_empty("Canister_Root", (0.0, 0.0, C.CANISTER_BURIED_Z), col)
    return {
        "stage": stage,
        "env": stage,
        "hero": canister,
        "mine": _make_empty("Root_Mine", (0.0, 0.0, 0.0), col),
        "canister": canister,
        "boot": _make_empty("CombatBoot_Pivot", (-0.14, 0.02, 0.24), col),
        "tether": _make_empty("Root_Tether", (0.0, 0.0, C.TETHER_ANCHOR_Z), col),
        "lift_jet": _make_empty("LiftJet_Root", (0.0, -0.005, C.LIFT_CHARGE_Z), col),
        "airburst": _make_empty("Airburst_Root", (0.0, 0.0, C.CANISTER_APEX_Z), col),
        "dummy": _make_empty("CrashDummy_Pivot", (C.DUMMY_START_X, 0.06, 0.88), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-landmine-explodes` Blender 5.3.0 Cycles AgX scene."""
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
        exposure=-0.05,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 4
    scene.cycles.volume_bounces = 2
    scene.cycles.volume_step_rate = 1.0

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
    mats = _resolve(landmine_materials, "build_materials", "build_all_materials")(local_roots)
    env_info = _resolve(landmine_env, "build_environment", "build_env")(col, mats, local_roots)
    mine_info = hero_landmine_body.build_hero_landmine(col, mats, local_roots)
    dummy_info = hero_landmine_dummy.build_hero_dummy(col, mats, local_roots)
    vfx_info = hero_landmine_vfx.build_landmine_vfx(col, mats, local_roots)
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
        "dummy": dummy_info,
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


def _bvh_overlap(obj_a: Any, objs_b: list[Any], deps: Any) -> bool:
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    if obj_a is None or obj_a.hide_render:
        return False
    ea = obj_a.evaluated_get(deps)
    ma = ea.to_mesh()
    if not ma.polygons:
        ea.to_mesh_clear()
        return False
    mwa = ea.matrix_world
    ta = BVHTree.FromPolygons([mwa @ v.co for v in ma.vertices], [tuple(p.vertices) for p in ma.polygons])
    ea.to_mesh_clear()
    for ob in objs_b:
        if ob is None or ob.hide_render or ob.type != "MESH":
            continue
        eb = ob.evaluated_get(deps)
        mb = eb.to_mesh()
        if mb.polygons:
            mwb = eb.matrix_world
            tb = BVHTree.FromPolygons([mwb @ v.co for v in mb.vertices], [tuple(p.vertices) for p in mb.polygons])
            hit = bool(ta.overlap(tb))
            eb.to_mesh_clear()
            if hit:
                return True
        else:
            eb.to_mesh_clear()
    return False


def _min_mesh_dist(obj_a: Any, obj_b: Any, deps: Any) -> float:
    from mathutils.bvhtree import BVHTree  # type: ignore[import-not-found]
    if obj_a is None or obj_b is None or obj_a.hide_render or obj_b.hide_render:
        return 99.0
    ea, eb = obj_a.evaluated_get(deps), obj_b.evaluated_get(deps)
    ma, mb = ea.to_mesh(), eb.to_mesh()
    va = [ea.matrix_world @ v.co for v in ma.vertices]
    vb = [eb.matrix_world @ v.co for v in mb.vertices]
    tb = BVHTree.FromPolygons(vb, [tuple(p.vertices) for p in mb.polygons]) if mb.polygons else None
    ea.to_mesh_clear(); eb.to_mesh_clear()
    if not va or tb is None:
        return 99.0
    step = max(1, len(va) // 400)
    return min((tb.find_nearest(va[i])[3] for i in range(0, len(va), step)), default=99.0)


def _print_dry_run_telemetry(built: dict[str, Any]) -> int:
    from mathutils import Vector  # type: ignore[import-not-found]
    scene, mine, dummy_d, cam = built["scene"], built["mine"], built["dummy"], built["camera"]
    can_root, tether, stencil = mine["canister_root"], mine["tether"], mine["stencil"]
    dummy_obj, helmet_obj, arm_obj = dummy_d["dummy"], dummy_d["helmet"], dummy_d["armature"]
    boots_obj = bpy.data.objects.get("Dummy_MHCLO_Boots")
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    n_wgt = sum(1 for o in bpy.data.objects if o.name.upper().startswith(("WGT-", "WGT_", "CS_", "WGTS_")))
    print(
        f"=== DRY-RUN TELEMETRY | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| WGTs={n_wgt} | vol_bounces={scene.cycles.volume_bounces} | comp={comp_dev} | stencil={stencil.name} ===",
        flush=True,
    )
    berm_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("Env_SandbagBerm")]
    occ_prefixes = ("Env_Sandbag", "Env_Concrete", "Env_BlastCage", "Env_MilitaryCrate", "Env_AmmoBox", "Env_WarningSign")
    collisions: list[str] = []
    ray_occlusions: list[str] = []
    if n_wgt > 0:
        collisions.append(f"Leftover Rigify WGT objects: {n_wgt}")
    for f in (*C.QA_HERO_FRAMES, C.TOTAL_FRAMES):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        cz, hz = can_root.location.z, helmet_obj.location.z
        d_min_z = -99.0
        extra = ""
        if dummy_obj is not None and not dummy_obj.hide_render:
            ev = dummy_obj.evaluated_get(deps)
            me = ev.to_mesh()
            d_min_z = min((ev.matrix_world @ v.co).z for v in me.vertices) if me.vertices else -99.0
            ev.to_mesh_clear()
            if _bvh_overlap(dummy_obj, berm_meshes, deps):
                collisions.append(f"f={f}: dummy overlaps sandbag berm")
            if d_min_z < -0.05:
                collisions.append(f"f={f}: dummy sinks below terrain ({d_min_z:+.3f}m)")
        if helmet_obj is not None and not helmet_obj.hide_render and _bvh_overlap(helmet_obj, berm_meshes, deps):
            collisions.append(f"f={f}: helmet overlaps sandbag berm")
        if f == 1215 and boots_obj and berm_meshes:
            bd = min(_min_mesh_dist(boots_obj, b, deps) for b in berm_meshes)
            extra = f" | boot_berm={bd:.3f}m"
            if bd < 0.25:
                collisions.append(f"f=1215: boot-to-sandbag clearance {bd:.3f}m < 0.25m")
        if f == 1434 and boots_obj and helmet_obj:
            hd_b = _min_mesh_dist(helmet_obj, boots_obj, deps)
            hl = arm_obj.matrix_world @ arm_obj.pose.bones["hand_fk.L"].tail
            hr = arm_obj.matrix_world @ arm_obj.pose.bones["hand_fk.R"].tail
            hd_h = min((helmet_obj.location - hl).length, (helmet_obj.location - hr).length)
            pz = dummy_d["pivot"].location.z
            extra = f" | pivZ={pz:.2f}m | helm_boot={hd_b:.3f}m | helm_hand={hd_h:.3f}m"
            if hd_b < 0.55:
                collisions.append(f"f=1434: helmet-to-boot dist {hd_b:.3f}m < 0.55m")
            if hd_h < 0.30:
                collisions.append(f"f=1434: helmet-to-hand dist {hd_h:.3f}m < 0.30m")
        pose = C.camera_pose_at(float(f))
        cam_pos, tgt_pos = cam.matrix_world.translation.copy(), Vector(pose["tgt"])
        ray_v = tgt_pos - cam_pos
        ray_d = ray_v.length
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_pos, ray_v.normalized(), distance=max(0.05, ray_d - 0.02))
        hit_name = hit_obj.name if (hit and hit_obj is not None) else "CLEAR"
        if hit and hit_obj is not None:
            hd = (hit_loc - cam_pos).length
            if hit_obj.name.startswith(occ_prefixes) and hd < (ray_d - 0.04):
                ray_occlusions.append(f"f={f}: ray blocked at {hd:.3f}m/{ray_d:.3f}m by `{hit_obj.name}`")
        if f == 651:
            st_v = stencil.matrix_world.translation - cam_pos
            hs, _, _, _, ho, _ = scene.ray_cast(deps, cam_pos, st_v.normalized(), distance=max(0.05, st_v.length - 0.03))
            if hs and ho and ho.name.startswith("SoilChunk"):
                ray_occlusions.append(f"f=651: stencil ray blocked by `{ho.name}`")
            extra = f" | stencil_ray={ho.name if (hs and ho) else 'CLEAR'}"
        print(
            f"  [f={f:4d}] canZ={cz:+.3f}m | tether(vis={not tether.hide_render},len={tether.scale.z:.3f}m) "
            f"| dummy_minZ={d_min_z:+.3f}m | helmetZ={hz:+.3f}m | ray={hit_name}{extra}",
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
    ap.add_argument("--frames-dir", default="/tmp/landmine_frames")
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
