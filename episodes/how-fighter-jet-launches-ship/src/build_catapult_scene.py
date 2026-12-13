"""build_catapult_scene.py — Blender 5.3.0 Master Scene Assembler for `how-fighter-jet-launches-ship` (<= 260 lines)."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Vector  # type: ignore[import-not-found]


def _ensure_paths() -> None:
    ep_src = Path(__file__).resolve().parent
    repo_src = ep_src.parents[2] / "src"
    for p in (ep_src, repo_src, Path("/opt/newton_repo/src")):
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))


_ensure_paths()

import catapult_contract as C  # noqa: E402
import catapult_env  # noqa: E402
import catapult_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_catapult_c13_vfx  # noqa: E402
import hero_catapult_jet  # noqa: E402
import studio_compositor  # noqa: E402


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
    return {
        "env": _make_empty("Root_Env", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "jet": _make_empty("Root_Jet", (0.0, 0.0, 0.0), col),
        "c13": _make_empty("Root_C13", (0.0, 0.0, 0.0), col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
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
        exposure=-0.12,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="action",
        glare_threshold=1.35,
        glare_size=0.48,
        glare_strength=0.26,
        dispersion=0.0,
        vignette_factor=0.10,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = catapult_materials.build_materials(local_roots)
    env_info = catapult_env.build_environment(col, mats, local_roots)
    jet_info = hero_catapult_jet.build_hero_catapult_jet(col, mats, local_roots)
    c13_info = hero_catapult_c13_vfx.build_hero_c13_and_vfx(col, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene,
        "local_roots": local_roots,
        "materials": mats,
        "env": env_info,
        "jet": jet_info,
        "c13": c13_info,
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


def _is_vfx_or_hero(obj: Any) -> bool:
    cur = obj
    while cur is not None:
        if cur.name.startswith("Hero_"):
            return True
        cur = cur.parent
    return False


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    scene = built["scene"]
    jet_info, c13_info, cam_obj = built["jet"], built["c13"], built["camera"]
    failures: list[str] = []

    # 1. Verify F/A-18E nose strictly points forward along +X & tires grounded at Z=0.000m
    scene.frame_set(189)
    bpy.context.view_layer.update()
    air = jet_info["air_meshes"][0]
    mw = air.matrix_world
    radome_xs, nozzle_xs = [], []
    for p in air.data.polygons:
        m = air.data.materials[p.material_index] if p.material_index < len(air.data.materials) else None
        if m is None:
            continue
        cx = (mw @ p.center).x
        if "Radome" in m.name:
            radome_xs.append(cx)
        elif "Nozzle" in m.name:
            nozzle_xs.append(cx)
    nose_x = sum(radome_xs) / max(1, len(radome_xs))
    noz_x = sum(nozzle_xs) / max(1, len(nozzle_xs))
    print(f"[Audit F/A-18E @ f=189] nose_radome_X={nose_x:+.3f}m, exhaust_nozzle_X={noz_x:+.3f}m (delta={nose_x - noz_x:+.3f}m)", flush=True)
    if nose_x <= noz_x + 12.0:
        failures.append(f"F/A-18E nose orientation wrong! nose_x={nose_x:.2f} vs noz_x={noz_x:.2f}")

    for tf in (189, 680, 1074):
        scene.frame_set(tf)
        bpy.context.view_layer.update()
        tire_min_z = min((o.matrix_world @ v.co).z for o in jet_info["gear_meshes"] if "Tire" in o.name for v in o.data.vertices)
        print(f"[Audit LandingGear @ f={tf}] tire_contact_min_Z={tire_min_z:+.4f}m", flush=True)
        if abs(tire_min_z) > 0.025:
            failures.append(f"f={tf}: Landing gear tires not grounded at Z=0: min_z={tire_min_z:+.4f}m")

    # 2. Verify shuttle/piston sync, holdback pop, JBD lift, water-brake spear plunge & skyward pitch-up
    for f in (189, 528, 1177, 1260, 1620, 1852, 1883, 1960):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        sx = jet_info["shuttle_root"].matrix_world.translation.x
        px = c13_info["pistons_root"].matrix_world.translation.x
        if abs(sx - px) > 0.005:
            failures.append(f"f={f}: shuttle_x={sx:.3f} != piston_x={px:.3f}")
    scene.frame_set(1883)
    bpy.context.view_layer.update()
    sp = c13_info["spears"][0]
    sp_xs = [(sp.matrix_world @ v.co).x for v in sp.data.vertices]
    print(f"[Audit BowWaterBrake @ f=1883] spear_X=[{min(sp_xs):.2f}..{max(sp_xs):.2f}]m inside chamber [88.60..91.42]m", flush=True)
    if min(sp_xs) < 88.50 or max(sp_xs) > 91.48:
        failures.append(f"Water-brake spear out of bow chamber bounds: [{min(sp_xs):.2f}..{max(sp_xs):.2f}]")

    scene.frame_set(2040)
    bpy.context.view_layer.update()
    mw2 = air.matrix_world
    nose_z = max((mw2 @ v.co).z for v in air.data.vertices if (mw2 @ v.co).x > mw2.translation.x + 5.0)
    tail_z = min((mw2 @ v.co).z for v in air.data.vertices if (mw2 @ v.co).x < mw2.translation.x - 5.0)
    print(f"[Audit SkywardClimb @ f=2040] nose_Z={nose_z:.2f}m > tail_Z={tail_z:.2f}m", flush=True)
    if nose_z <= tail_z + 2.0:
        failures.append(f"Jet failed to pitch UP skyward at f=2040 (nose_z={nose_z:.2f}, tail_z={tail_z:.2f})")

    # 3. Round-4 Checks: Env_Bow_CutawayCover @ f=1955, Hero_Afterburner_Glow==0W @ f=520, Island BridgeGlass bounds & Holdback clearance @ f=120
    bow_cov = bpy.data.objects.get("Env_Bow_CutawayCover")
    scene.frame_set(1868); bpy.context.view_layer.update()
    bow_open_1868 = bool(bow_cov and bow_cov.hide_render)
    scene.frame_set(1955); bpy.context.view_layer.update()
    bow_vis_1955 = bool(bow_cov and not bow_cov.hide_render)
    gear_scale_1955 = tuple(round(v, 3) for v in jet_info["gear_root"].scale)
    print(f"[Audit BowCutaway] f=1868_open={bow_open_1868} | f=1955_visible={bow_vis_1955} | gear_scale@1955={gear_scale_1955}", flush=True)
    if not (bow_open_1868 and bow_vis_1955):
        failures.append(f"Env_Bow_CutawayCover visibility wrong: open@1868={bow_open_1868}, visible@1955={bow_vis_1955}")
    if gear_scale_1955 != (1.0, 1.0, 1.0):
        failures.append(f"Gear Z-squashed at f=1955: scale={gear_scale_1955}")

    scene.frame_set(520); bpy.context.view_layer.update()
    ab_en = [round(lo.data.energy, 3) for lo in jet_info["ab_lights"]]
    print(f"[Audit AfterburnerGlow @ f=520] energies_W={ab_en}", flush=True)
    if any(e > 0.0 for e in ab_en):
        failures.append(f"Hero_Afterburner_Glow != 0W at f=520: {ab_en}")

    tower_obj = bpy.data.objects.get("CVN78_Island_Tower")
    isl_ok = True
    if tower_obj is not None:
        t_pts = [tower_obj.matrix_local @ v.co for v in tower_obj.data.vertices]
        tx0, tx1 = min(p.x for p in t_pts), max(p.x for p in t_pts)
        ty0, ty1 = min(p.y for p in t_pts), max(p.y for p in t_pts)
        tz0, tz1 = min(p.z for p in t_pts), max(p.z for p in t_pts)
        for bi in range(1, 5):
            bg = bpy.data.objects.get(f"Env_Island_BridgeGlass_{bi}")
            if bg is None:
                isl_ok = False; failures.append(f"Missing Env_Island_BridgeGlass_{bi}"); continue
            bpts = [bg.matrix_local @ v.co for v in bg.data.vertices]
            in_b = (min(p.x for p in bpts) >= tx0 and max(p.x for p in bpts) <= tx1 + 0.05 and
                    min(p.y for p in bpts) >= ty0 and max(p.y for p in bpts) <= ty1 + 0.05 and
                    min(p.z for p in bpts) >= tz0 and max(p.z for p in bpts) <= tz1)
            if not in_b:
                isl_ok = False; failures.append(f"Env_Island_BridgeGlass_{bi} protrudes outside island tower bounds!")
        print(f"[Audit IslandBridgeGlass] inside_island_bounds={isl_ok} (tower X=[{tx0:.1f},{tx1:.1f}] Y=[{ty0:.1f},{ty1:.1f}] Z=[{tz0:.1f},{tz1:.1f}])", flush=True)

    # Check holdback arm vs nose tires clearance at f=120 (0 collisions!)
    from mathutils.bvhtree import BVHTree  # noqa: PLC0415
    scene.frame_set(120); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    hb_objs = [o for o in jet_info["holdback_arm"].children_recursive if o.type == "MESH"]
    nt_objs = [o for o in jet_info["gear_meshes"] if "Nose_Tire" in o.name]
    collisions = 0
    for ho in hb_objs:
        bh = BVHTree.FromPolygons([ho.matrix_world @ v.co for v in ho.data.vertices], [tuple(p.vertices) for p in ho.data.polygons])
        for to in nt_objs:
            bt = BVHTree.FromPolygons([to.matrix_world @ v.co for v in to.data.vertices], [tuple(p.vertices) for p in to.data.polygons])
            if bh.overlap(bt):
                collisions += 1
                failures.append(f"f=120 collision between {ho.name} and {to.name}")

    # 4. 3D Blender Ray-Cast Camera-to-Hero Occlusion Audit across ALL QA_HERO_FRAMES
    occ_count = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pose = cinema_camera.effective_camera_pose(float(f))
        orig = cam_obj.matrix_world.translation.copy()
        tgt = Vector(pose["tgt"])
        vec = tgt - orig
        dist = vec.length
        hit, loc, _nrm, _idx, obj, _mat = scene.ray_cast(deps, orig, vec.normalized(), distance=max(0.05, dist - 0.15))
        occluded = bool(hit and obj is not None and not _is_vfx_or_hero(obj) and (loc - orig).length < dist - 0.35)
        stat = "OCCLUDED" if occluded else "CLEAR"
        hit_info = f"{obj.name}@{((loc - orig).length):.2f}m" if (hit and obj) else "none"
        print(f"  [Raycast QA f={f:4d}] {stat:8s} | dist={dist:5.2f}m | hit={hit_info}", flush=True)
        if occluded:
            occ_count += 1
            failures.append(f"f={f}: camera ray occluded by {obj.name} at {(loc - orig).length:.2f}m (tgt {dist:.2f}m)")

    n_qa = len(C.QA_HERO_FRAMES)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    print(f"[DryRun Summary] meshes={len(meshes)}, materials={len(bpy.data.materials)}, {collisions} collisions | {occ_count} ray_occlusions ({occ_count}/{n_qa})", flush=True)
    if failures:
        for msg in failures:
            print(f"  [FAIL] {msg}", flush=True)
        return 1
    print(f"[DryRun PASSED] 0 collisions | 0 ray_occlusions | Env_Bow_CutawayCover@1955=VISIBLE | Hero_Afterburner_Glow@520=0W | IslandBridgeGlass=INSIDE!", flush=True)
    return 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/catapult_frames")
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
