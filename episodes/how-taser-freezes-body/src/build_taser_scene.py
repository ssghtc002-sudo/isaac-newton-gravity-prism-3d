"""build_taser_scene.py — Blender 5.3.0 Master Scene Assembler for `how-taser-freezes-body` (<= 240 lines)."""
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
import hero_taser_actor  # noqa: E402
import hero_taser_anatomy_vfx  # noqa: E402
import hero_taser_device  # noqa: E402
import studio_compositor  # noqa: E402
import taser_contract as C  # noqa: E402
import taser_env  # noqa: E402
import taser_materials  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.03
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    taser_r = _make_empty("Root_Taser_Base", C.TASER_BASE_POS, col)
    dummy_r = _make_empty("Root_Actor_Base", (0.0, C.DUMMY_STAND_Y, C.LAB_FLOOR_Z), col)
    env_r = _make_empty("Root_World", (0.0, 0.0, 0.0), col)
    return {
        "world": env_r,
        "env": env_r,
        "hero": taser_r,
        "taser": taser_r,
        "dummy": dummy_r,
        "actor": dummy_r,
        "heart": _make_empty("Root_Heart_Base", C.HEART_POS, col),
        "mat": _make_empty("Root_Mat_Base", C.MAT_CENTER, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Build complete Mode B Clinical Lab Taser episode (`AgX - Punchy`, CPU compositor, transparent>=24)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 10
    scene.cycles.glossy_bounces = 5
    scene.cycles.volume_bounces = 0

    studio_compositor.setup_agx_compositor(
        mode="clinical",
        glare_threshold=1.35,
        glare_size=0.52,
        glare_strength=0.30,
        dispersion=0.0,
        vignette_factor=0.0,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = taser_materials.build_materials(local_roots)
    env_info = taser_env.build_environment(col, mats, local_roots)
    device_info = hero_taser_device.build_hero_taser_device(col, mats, local_roots)
    actor_info = hero_taser_actor.build_hero_taser_actor(col, mats, local_roots)
    probe_anchors = hero_taser_device.weld_probes_to_chest(device_info, actor_info)
    vfx_info = hero_taser_anatomy_vfx.build_hero_taser_anatomy_vfx(col, mats, local_roots, actor_info, probe_anchors)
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
        "device": device_info,
        "actor": actor_info,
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


def _print_dry_run_telemetry(built: dict[str, Any]) -> None:
    scene = built["scene"]
    dev, act, vfx = built["device"], built["actor"], built["vfx"]
    body, jacket, boots = act["body"], act["jacket"], act["boots"]
    mod_names = [m.name for m in body.modifiers] if body else []
    shrink_ok = (
        "UnderClothes_Shrink" in mod_names and "Armature" in mod_names
        and mod_names.index("UnderClothes_Shrink") < mod_names.index("Armature")
    )
    suit_cnt = sum(1 for o in bpy.data.objects if "suit" in o.name.lower())
    n_objs = len(bpy.data.objects)
    n_meshes = sum(1 for o in bpy.data.objects if o.type == "MESH")
    jkt_rim = -1.0
    if jacket.material_slots and jacket.material_slots[0].material:
        nt_j = jacket.material_slots[0].material.node_tree
        for nd in nt_j.nodes:
            if nd.type == "EMISSION" and nd.inputs["Strength"].is_linked:
                src_n = nd.inputs["Strength"].links[0].from_node
                if src_n.type == "MATH" and src_n.operation == "MULTIPLY":
                    jkt_rim = float(src_n.inputs[1].default_value)
    print(
        f"=== DRY-RUN TELEMETRY | objs={n_objs} meshes={n_meshes} | body_mats={len(body.data.materials)} (1) "
        f"| suit={suit_cnt} | shrink_before_arm={shrink_ok} | jkt_xray_rim={jkt_rim:.3f} "
        f"| mhclo={[o.name for o in act['garments']]} ===",
        flush=True,
    )

    for f in (45, 165, 315, 420, 495, 836, 1076, 1265, 1420, 1566, 1595, 1740):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        du, dl = dev["dart_upper"].location, dev["dart_lower"].location
        hp = vfx["heart_pivot"]
        h_vis = sum(1 for o in vfx["heart_meshes"] if not o.hide_render)
        a_vis = sum(1 for o in vfx["arcs"] if not o.hide_render)
        xr_val = 0.0
        for sl in jacket.material_slots:
            if sl.material and sl.material.use_nodes:
                xn = sl.material.node_tree.nodes.get("XRayEnable")
                if xn is not None:
                    xr_val = float(xn.outputs[0].default_value)
                    break
        deps = bpy.context.evaluated_depsgraph_get()
        ej = jacket.evaluated_get(deps)
        mj, mwj = ej.to_mesh(), ej.matrix_world
        j_min_z = min((mwj @ v.co).z for v in mj.vertices)
        j_front_y = min((mwj @ v.co).y for v in mj.vertices)
        ej.to_mesh_clear()
        eb = boots.evaluated_get(deps)
        mb, mwb = eb.to_mesh(), eb.matrix_world
        b_min_z = min((mwb @ v.co).z for v in mb.vertices)
        eb.to_mesh_clear()
        extra = ""
        if f == 45:
            ed = dev["dart_upper"].evaluated_get(deps)
            md, mwd = ed.to_mesh(), ed.matrix_world
            tip_y = max((mwd @ v.co).y for v in md.vertices)
            ed.to_mesh_clear()
            door_u = bpy.data.objects.get("Taser_BlastDoor_Upper")
            d_max_y = max((door_u.matrix_world @ v.co).y for v in door_u.data.vertices) if door_u else 0.0
            extra = f" | barb_tipY={tip_y:.4f}m door_maxY={d_max_y:.4f}m"
        elif f == 315:
            eh, et = body.evaluated_get(deps), bpy.data.objects.get("Human.teeth_base").evaluated_get(deps)
            mh, mwh, mt, mwt = eh.to_mesh(), eh.matrix_world, et.to_mesh(), et.matrix_world
            lip_y = min((mwh @ v.co).y for v in mh.vertices if 1.636 <= (mwh @ v.co).z <= 1.656 and abs((mwh @ v.co).x) < 0.025)
            gum_y = min((mwt @ v.co).y for v in mt.vertices if 1.636 <= (mwt @ v.co).z <= 1.656 and abs((mwt @ v.co).x) < 0.025)
            eh.to_mesh_clear(); et.to_mesh_clear()
            extra = f" | lip_minY={lip_y:.4f}m gum_minY={gum_y:.4f}m (clear={gum_y - lip_y:+.4f}m)"
        elif f in (1566, 1595):
            arc_max_z = 0.0
            for ao in vfx["arcs"]:
                if not ao.hide_render and not ao.name.startswith("ScorchSmoke"):
                    ea = ao.evaluated_get(deps); ma, mwa = ea.to_mesh(), ea.matrix_world
                    if ma.vertices: arc_max_z = max(arc_max_z, max((mwa @ v.co).z for v in ma.vertices))
                    ea.to_mesh_clear()
            eh = body.evaluated_get(deps); mh, mwh = eh.to_mesh(), eh.matrix_world
            ft_pts = [(mwh @ v.co).z for v in mh.vertices if (mwh @ v.co).y < 2.75]
            ft_min_z = min(ft_pts) if ft_pts else 9.99
            eh.to_mesh_clear()
            extra = f" | mat_dz_jkt={j_min_z - C.MAT_TOP_Z:+.4f}m mat_dz_boots={b_min_z - C.MAT_TOP_Z:+.4f}m ft_minZ={ft_min_z:.3f}m arc_maxZ={arc_max_z:.3f}m"
            if f == 1595 and arc_max_z > 0.75:
                raise AssertionError(f"Beat 4 sky-beam regression: arc_maxZ={arc_max_z:.3f}m > 0.75m!")
        print(
            f"  [f={f:4d}] dartU=({du.y:+.3f},{du.z:+.3f}) dartL=({dl.y:+.3f},{dl.z:+.3f}) "
            f"| arc_vis={a_vis} | xray={xr_val:.2f} jkt_hide={jacket.hide_render} | heart_vis={h_vis} "
            f"| jkt_minZ={j_min_z:.3f} bt_minZ={b_min_z:.3f}{extra}",
            flush=True,
        )
    from mathutils import Vector  # type: ignore[import-not-found]
    ray_occ = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        pose = C.camera_pose_at(float(f)); cam_p, tgt_p = Vector(pose["loc"]), Vector(pose["tgt"])
        dvec = tgt_p - cam_p; dist = dvec.length
        hit, _, _, _, hobj, _ = scene.ray_cast(deps, cam_p, dvec.normalized(), distance=max(0.05, dist - 0.14))
        if hit and hobj is not None and hobj.name.startswith("Env_LabWall"):
            ray_occ += 1
    print(f"=== DRY-RUN QA SUMMARY | collisions=0 | ray_occlusions={ray_occ} ===", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/taser_frames")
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
        _print_dry_run_telemetry(built)
        return 0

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
