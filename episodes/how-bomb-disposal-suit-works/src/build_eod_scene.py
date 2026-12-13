"""build_eod_scene.py — Blender 5.3.0 Master Scene Assembler for `how-bomb-disposal-suit-works` (<= 290 lines)."""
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
import eod_contract as C  # noqa: E402
import eod_env  # noqa: E402
import eod_materials  # noqa: E402
import hero_eod_anatomy_robot  # noqa: E402
import hero_eod_suit  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.05
    obj.location = Vector(loc)
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    env_r = _make_empty("Root_World", (0.0, 0.0, 0.0), col)
    suit_r = _make_empty("Hero_EOD_Suit_Root", C.TECH_POS, col)
    lungs_r = _make_empty("Hero_NIH_Lungs_Root", C.TECH_LUNGS_POS, col)
    ear_r = _make_empty("Hero_InnerEar_Root", hero_eod_anatomy_robot.INNER_EAR_POS, col)
    rob_r = _make_empty("Hero_EOD_Robot_Root", (-3.60, 0.0, 0.0), col)
    return {
        "world": env_r, "env": env_r, "stage1": env_r,
        "hero": suit_r, "suit": suit_r, "lungs": lungs_r,
        "inner_ear": ear_r, "robot": rob_r,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble Mode C Sunlit Concrete Desert EOD Proving Pad episode (`AgX - Punchy`, CPU compositor)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.40,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.40
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.max_bounces = 20
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 6
    scene.cycles.transmission_bounces = 20
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.18,
        glare_size=0.56,
        glare_strength=0.36,
        dispersion=0.0,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = eod_materials.build_materials(local_roots)
    env_info = eod_env.build_environment(col, mats, local_roots)
    suit_info = hero_eod_suit.build_hero_eod_suit(col, mats, local_roots)
    anat_rob_info = hero_eod_anatomy_robot.build_hero_eod_anatomy_robot(col, suit_info, mats, local_roots)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "suit": suit_info, "anatomy_robot": anat_rob_info, "camera": cam_obj,
    }


def _world_bbox_center(obj: Any) -> Vector:
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return sum(pts, Vector((0.0, 0.0, 0.0))) / max(1, len(pts))


def _obj_bvh(deps: Any, obj: Any) -> Any:
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if verts and polys else None


def _check_bvh_pairs(deps: Any, pairs: list[tuple[str, Any, Any]], issues: list[str]) -> int:
    hits = 0
    cache: dict[int, Any] = {}
    for label, oa, ob in pairs:
        if oa is None or ob is None:
            continue
        ba = cache.setdefault(oa.as_pointer(), _obj_bvh(deps, oa))
        bb = cache.setdefault(ob.as_pointer(), _obj_bvh(deps, ob))
        if ba and bb and ba.overlap(bb):
            hits += 1
            issues.append(f"BVH collision: {label} ({oa.name} x {ob.name})")
    return hits


def _eval_world_verts(deps: Any, obj: Any) -> list[Vector]:
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    pts = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


def _run_dry_run_qa(built: dict[str, Any]) -> int:
    """Verify +X facing, locked visor flush bounds, anatomy centering, 0 BVH collisions & 0 ray occlusions."""
    scene, suit, ar, env_props = built["scene"], built["suit"], built["anatomy_robot"], built["env"]["props"]
    chest, issues, bvh_collisions = suit["chest"], [], 0

    # 1. Helmet facing + Beat 1A hero/ordnance BVH audit (f=54) + Locked Visor Flush Assert (f=104)
    scene.frame_set(54)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    h_base = next((o for o in suit["helmet_objs"] if "helmet_base" in o.name.lower()), None)
    h_visor = suit["visor_obj"]
    h_net = next((o for o in suit["helmet_objs"] if o.name.lower().endswith("net")), None)
    b_ctr, v_ctr = _world_bbox_center(h_base), _world_bbox_center(h_visor)
    n_ctr = _world_bbox_center(h_net) if h_net else v_ctr
    if not (v_ctr.x > b_ctr.x + 0.03 and n_ctr.x > b_ctr.x + 0.10):
        issues.append(f"Helmet NOT facing +X bomb: baseX={b_ctr.x:+.3f} visorX={v_ctr.x:+.3f} netX={n_ctr.x:+.3f}")

    cap_obj = bpy.data.objects.get("Env_BlastPedestal_SteelCap")
    collar_obj, web_obj = bpy.data.objects.get("EOD_Blast_Collar"), bpy.data.objects.get("EOD_Webbing_Straps")
    torso_obj = bpy.data.objects.get("EOD_Torso_Backpack")
    vest_obj = suit["vest_objs"][0] if suit["vest_objs"] else None
    bomb_objs = suit["vfx"]["bomb_objs"]
    pairs_54: list[tuple[str, Any, Any]] = [
        ("plate_vs_bezel", chest["plate"], chest["frame"]), ("plate_vs_flap", chest["plate"], chest["flap"]),
        ("bezel_vs_flap", chest["frame"], chest["flap"]), ("plate_vs_stencil", chest["plate"], chest["brand"]),
        ("bolts_vs_stencil", chest["bolts"], chest["brand"]), ("collar_vs_webbing", collar_obj, web_obj),
        ("helmet_vs_visor_f54", h_base, h_visor), ("collar_vs_helmet_net", collar_obj, h_net),
        ("collar_vs_helmet_base", collar_obj, h_base),
    ]
    for k_ply in chest["kevlar_plies"]:
        pairs_54.extend([("plate_vs_kevlar", chest["plate"], k_ply), ("bezel_vs_kevlar", chest["frame"], k_ply)])
    for bo in bomb_objs[:2]:
        pairs_54.extend([("bomb_vs_pedestal", bo, built["env"]["pedestal"]), ("bomb_vs_steelcap", bo, cap_obj)])
    if len(bomb_objs) >= 2:
        pairs_54.append(("c4_vs_pipebomb", bomb_objs[0], bomb_objs[1]))
    bvh_collisions += _check_bvh_pairs(deps, pairs_54, issues)

    # Assert vertically flush locked visor at f=104 (visor_max_x <= helmet_base_max_x + 0.045 & bottom Z ~ 1.545..1.595m)
    scene.frame_set(104)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    hb_pts, vis_pts = _eval_world_verts(deps, h_base), _eval_world_verts(deps, h_visor)
    hb_max_x, vis_max_x, vis_min_z = max(p.x for p in hb_pts), max(p.x for p in vis_pts), min(p.z for p in vis_pts)
    if vis_max_x > hb_max_x + 0.045:
        issues.append(f"Visor duck-bill protrude @f104: visor_max_x={vis_max_x:.3f} > base_max_x+0.045 ({hb_max_x+0.045:.3f})")
    if not (1.545 <= vis_min_z <= 1.595):
        issues.append(f"Visor bottom Z out of flush range [1.545..1.595] @f104: {vis_min_z:.3f}")
    bvh_collisions += _check_bvh_pairs(deps, [("helmet_vs_visor_f104", h_base, h_visor)], issues)

    # 2. Beat 2A Kevlar bulge, >=55mm green torso/vest recession & open peel flap BVH clearance (f=624)
    scene.frame_set(624)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    k0_pts = _eval_world_verts(deps, chest["kevlar_plies"][0])
    k0_min_x = min(p.x for p in k0_pts)
    for g_nm, g_obj in (("EOD_Torso_Backpack", torso_obj), ("EOD_Ballistic_Vest_Shell", vest_obj)):
        if g_obj is None:
            continue
        win_xs = [p.x for p in _eval_world_verts(deps, g_obj) if abs(p.y) < 0.086 and 1.19 < p.z < 1.35 and p.x > 0.0]
        if win_xs and max(win_xs) > k0_min_x - 0.055:
            issues.append(f"Green cutaway clip @f624: {g_nm} maxX={max(win_xs):.4f} > k0_minX-55mm ({k0_min_x - 0.055:.4f})")
    pairs_624 = [("bezel_vs_open_flap", chest["frame"], chest["flap"]), ("torso_vs_kevlar0", torso_obj, chest["kevlar_plies"][0]), ("vest_vs_kevlar0", vest_obj, chest["kevlar_plies"][0])] + [("plate_vs_bulged_kevlar", chest["plate"], kp) for kp in chest["kevlar_plies"]]
    bvh_collisions += _check_bvh_pairs(deps, pairs_624, issues)

    # 3. Beat 3B X-ray lung & inner ear centering + BVH clearance (f=1554)
    scene.frame_set(1554)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    lung_pts = [o.matrix_world @ Vector(c) for o in ar["anatomy"]["lung_meshes"].values() for c in o.bound_box]
    lung_ctr = sum(lung_pts, Vector((0.0, 0.0, 0.0))) / max(1, len(lung_pts))
    ear_pts = [o.matrix_world @ Vector(c) for o in ar["anatomy"]["ear_meshes"].values() for c in o.bound_box]
    ear_ctr = sum(ear_pts, Vector((0.0, 0.0, 0.0))) / max(1, len(ear_pts))
    if (lung_ctr - Vector(C.TECH_LUNGS_POS)).length > 0.04:
        issues.append(f"Lungs off-center: {tuple(round(x, 3) for x in lung_ctr)} vs {C.TECH_LUNGS_POS}")
    if (ear_ctr - Vector(hero_eod_anatomy_robot.INNER_EAR_POS)).length > 0.04:
        issues.append(f"Inner ear off-center: {tuple(round(x, 3) for x in ear_ctr)}")
    xr_vest = next((o for o in ar["anatomy"]["xray_objs"] if "vest" in o.name.lower()), None)
    xr_helm = next((o for o in ar["anatomy"]["xray_objs"] if "helmet_base" in o.name.lower()), None)
    pairs_1554 = [("lungs_vs_torso", lm, xr_vest) for lm in ar["anatomy"]["lung_meshes"].values()] + [("ear_vs_helmet", em, xr_helm) for em in list(ar["anatomy"]["ear_meshes"].values()) + ar["anatomy"]["ear_rings"]]
    bvh_collisions += _check_bvh_pairs(deps, pairs_1554, issues)

    # 4. Beat 4 robot & safe operator vs barriers BVH clearance (f=1812)
    scene.frame_set(1812)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    payoff, rob_main = ar["payoff"], ar["payoff"]["rob_meshes"][0]
    pairs_1812: list[tuple[str, Any, Any]] = [("robot_vs_beacon", rob_main, payoff["beacon_base"]), ("beacon_vs_strobe", payoff["beacon_base"], payoff["strobe"])] + [("robot_vs_operator", rob_main, op_o) for op_o in payoff["operator_objs"]]
    for grp in ("concrete_blast_barrier", "sandbag_barricade"):
        for root in env_props.get(grp, ()):
            for ch in root.children_recursive:
                if ch.type == "MESH":
                    pairs_1812.append((f"robot_vs_{ch.name}", rob_main, ch))
                    if "standoff" in root.name.lower():
                        pairs_1812.extend([(f"op_vs_{ch.name}", op_o, ch) for op_o in payoff["operator_objs"]])
    bvh_collisions += _check_bvh_pairs(deps, pairs_1812, issues)

    # 5. Camera-to-Hero 3D raycast occlusion check across ALL 8 QA_HERO_FRAMES
    ray_occlusions = 0
    ignore_prefixes = ("VFX_", "XRay_", "Env_Safe_Standoff_Line", "Spark_")
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        cam_p = Vector(cinema_camera.camera_pose_at(float(f))["loc"])
        if f <= 104 or (511 <= f <= 1008):
            tgt_p = Vector(C.TECH_CHEST_POS)
        elif f <= 510:
            tgt_p = Vector((0.26, 0.0, 1.31))
        elif f <= 1680:
            tgt_p = Vector(C.TECH_LUNGS_POS) if f >= 1348 else Vector(C.TECH_CHEST_POS)
        else:
            tgt_p = Vector((C.robot_pose_at(float(f))["x"], 0.0, 0.45))
        vec = tgt_p - cam_p
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_p, vec.normalized(), distance=max(0.05, vec.length - 0.18))
        occluded = False
        if hit and hit_obj is not None:
            nm = hit_obj.name
            is_hero_or_vfx = nm.startswith(ignore_prefixes) or any(
                k in nm for k in ("EOD", "Hero_", "Ballistic", "Helmet", "Visor", "Vest", "HRA_", "Cochlea", "Tympanic", "Shard", "Robot", "visor", "helmet_base")
            )
            if not is_hero_or_vfx:
                occluded = True
                ray_occlusions += 1
                issues.append(f"f={f}: camera-to-hero ray occluded by `{nm}` at d={(hit_loc - cam_p).length:.2f}m")
        print(f"  [QA f={f:4d}] cam={tuple(round(x,2) for x in cam_p)} -> tgt={tuple(round(x,2) for x in tgt_p)} | hit={hit_obj.name if hit and hit_obj else 'CLEAR':26s} | occluded={occluded}", flush=True)

    print(
        f"=== DRY-RUN QA | objs={len(bpy.data.objects)} | visor_dx={vis_max_x - hb_max_x:+.3f}m visor_minZ={vis_min_z:.3f}m | "
        f"lung_ctr={tuple(round(x,3) for x in lung_ctr)} | ear_ctr={tuple(round(x,3) for x in ear_ctr)} | "
        f"bvh_collisions={bvh_collisions} | ray_occlusions={ray_occlusions} ===",
        flush=True,
    )
    if issues:
        for msg in issues:
            print(f"  [FAIL] {msg}", flush=True)
        return 1
    print("[DRY-RUN PASSED] 0 BVH collisions, 0 ray occlusions, visor flush & anatomy centered!", flush=True)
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
    for flg, kw in (
        ("--preview-frames", {"default": ""}), ("--frame-start", {"type": int, "default": 1}),
        ("--frame-end", {"type": int, "default": C.TOTAL_FRAMES}), ("--samples", {"type": int, "default": 20}),
        ("--scale", {"type": int, "default": 100}), ("--frames-dir", {"default": "/tmp/eod_frames"}),
        ("--use-8bit", {"action": "store_true", "default": True}), ("--use-16bit", {"action": "store_true"}),
        ("--save-blend", {"default": ""}), ("--render-fps", {"type": int, "default": 0}),
        ("--dry-run", {"action": "store_true"}),
    ):
        ap.add_argument(flg, **kw)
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
    flist = _parse_frames_csv(args.preview_frames, max_out_f) if args.preview_frames else list(range(max(1, args.frame_start), min(max_out_f, args.frame_end) + 1))
    for idx, f in enumerate(flist, start=1):
        t_f = time.time()
        if ratio != 1.0:
            src_f = min(float(C.TOTAL_FRAMES), 1.0 + (f - 1) * ratio)
            scene.frame_set(int(src_f), subframe=src_f - int(src_f))
        else:
            scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png ({time.time() - t_f:.1f}s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
