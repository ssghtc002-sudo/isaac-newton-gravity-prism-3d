"""build_c4_scene.py — Blender 5.3.0 Master Scene Builder for `how-c4-explosive-works` (<= 350 lines)."""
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

import c4_contract as C  # noqa: E402
import c4_env  # noqa: E402
import c4_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_c4_block  # noqa: E402
import hero_c4_detonation_vfx  # noqa: E402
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
        "env": _make_empty("Root_C4_Range", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_C4_Block", C.C4_POS, col),
        "cutaway": _make_empty("Root_RDX_Cutaway", C.CUTAWAY_CENTER, col),
        "cap": _make_empty("Root_Blasting_Cap", C.BLASTING_CAP_POS, col),
        "shockwave": _make_empty("Root_Shockwave_Front", (-0.030, 0.0, 0.9425), col),
        "ibeam": _make_empty("Root_IBeam_Target", c4_env.IBEAM_REST_POS, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-c4-explosive-works` Blender 5.3.0 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.60, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=-0.04,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.60
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    # Required for translucent RDX crystal atoms, feathered Mach blast ring & layered smoke/fireball
    scene.cycles.max_bounces = 20
    scene.cycles.transmission_bounces = 20
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.diffuse_bounces = 6
    scene.cycles.glossy_bounces = 6
    scene.cycles.volume_bounces = 1
    if hasattr(scene.cycles, "volume_step_rate"): scene.cycles.volume_step_rate = 4.0
    if hasattr(scene.cycles, "volume_max_steps"): scene.cycles.volume_max_steps = 32

    studio_compositor.setup_agx_compositor(
        mode="action", glare_threshold=1.22, glare_size=0.54,
        glare_strength=0.34, dispersion=0.001, vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = c4_materials.build_materials(local_roots)
    env_info = c4_env.build_environment(col, mats, local_roots, include_hero_ibeam=False)

    hero_col = bpy.data.collections.new("Hero_C4_Assembly")
    col.children.link(hero_col)
    hero_info = hero_c4_block.build_hero_c4_block(hero_col, mats, local_roots)
    vfx_info = hero_c4_detonation_vfx.build_c4_detonation_vfx(hero_col, mats, local_roots, env_info=env_info)

    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info,
        "hero": hero_info, "vfx": vfx_info, "camera": cam_obj,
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


def _visible_meshes(obj: Any) -> list[Any]:
    roots = [] if obj is None else (list(obj) if isinstance(obj, (list, tuple)) else [obj])
    seen, out = set(), []
    for r in roots:
        for c in ((r, *r.children_recursive) if r is not None else ()):
            if c.type == "MESH" and not c.hide_render and id(c) not in seen:
                seen.add(id(c))
                out.append(c)
    return out


def _combined_bvh_world(objs: list[Any], deps: Any) -> Any:
    verts, polys = [], []
    for o in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        try:
            me.transform(ev.matrix_world)
            off = len(verts)
            verts.extend(v.co.copy() for v in me.vertices)
            polys.extend(tuple(off + vi for vi in p.vertices) for p in me.polygons)
        finally:
            ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


def _bvh_overlap_world(obj_a: Any, obj_b: Any, deps: Any) -> bool:
    """Exact multi-mesh world-space triangle overlap check across ALL visible child meshes via `BVHTree`."""
    ma, mb = _visible_meshes(obj_a), _visible_meshes(obj_b)
    if not ma or not mb:
        return False
    ba, bb = _combined_bvh_world(ma, deps), _combined_bvh_world(mb, deps)
    return bool(ba and bb and ba.overlap(bb))


def _audit_static_geometry(hero: dict[str, Any], vfx: dict[str, Any], scene: Any) -> list[str]:
    """Verify blowtorch aim, I-beam cap/intact swap/separation, Mach ring fade, missing textures & shock light."""
    errs: list[str] = []
    # 0 missing textures across all materials assigned to scene meshes
    used_mats = {s.material for o in bpy.data.objects if o.type == "MESH" for s in o.material_slots if s.material}
    miss_tex = [f"{m.name}:{n.name}" for m in used_mats if m.use_nodes and m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and c4_env._is_missing_img(n.image)]
    if miss_tex:
        errs.append(f"missing textures ({len(miss_tex)}): {miss_tex[:3]}")
    scene.frame_set(48)
    bpy.context.view_layer.update()
    mw = hero["torch"]["torch_glb"].matrix_world
    tip_w, neck_w = mw @ Vector((-0.0321, 0.0, 0.3228)), mw @ Vector((-0.0125, 0.0, 0.2965))
    want_w = (Vector(C.TORCH_IMPACT_POS) - Vector(C.TORCH_NOZZLE_POS)).normalized()
    tip_err, ang_err = (tip_w - Vector(C.TORCH_NOZZLE_POS)).length, abs((tip_w - neck_w).normalized().angle(want_w)) * 57.29578
    if tip_err > 0.003 or ang_err > 3.0:
        errs.append(f"f=48: blowtorch nozzle misalign tip_err={tip_err*1000:.2f}mm ang={ang_err:.2f}deg")
    for tag, obj in (("IBeam_Left", vfx["ibeam_left"]), ("IBeam_Right", vfx["ibeam_right"])):
        cap_faces = [p for p in obj.data.polygons if p.material_index == 1]
        if not cap_faces:
            errs.append(f"{tag}: missing cut-plane cap faces (material_index=1)")
        bridging = [p for p in cap_faces if 0.04 < p.center.z < 0.18 and abs(p.center.y) > 0.014]
        if bridging:
            errs.append(f"{tag}: {len(bridging)} cut-plane cap faces bridge concave I-section bays")
    sh_max = 0.0
    for fs in (976, 1128, 1176, 1262):
        scene.frame_set(fs)
        sh_max = max(sh_max, float(vfx["shock_light"].data.energy))
    if sh_max > 2.0:
        errs.append(f"Light_C4_Shock_Wave max={sh_max:.2f}W > 2.0W")
    ib_int, ib_l, ib_r = vfx["ibeam_intact"], vfx["ibeam_left"], vfx["ibeam_right"]
    for f_ok in (1, 48, 300, 1362):
        scene.frame_set(f_ok)
        if ib_int.hide_render or (not ib_l.hide_render) or (not ib_r.hide_render):
            errs.append(f"f={f_ok}: Hero_IBeam_Intact must be visible & split halves hidden")
    scene.frame_set(1363)
    if (not ib_int.hide_render) or ib_l.hide_render or ib_r.hide_render:
        errs.append("f=1363: Hero_IBeam_Intact must hide & split halves appear")
    scene.frame_set(1460)
    bpy.context.view_layer.update()
    mr = vfx["mach_ring"]
    mr_mat = mr.data.materials[0] if mr.data.materials else None
    mr_nt = getattr(mr_mat, "node_tree", None) if mr_mat is not None else None
    mr_op = mr_nt.nodes["Blast_Ring_Opacity"].outputs[0].default_value if mr_nt is not None else 0.0
    if (not mr.hide_render) or mr_op > 1e-4:
        errs.append(f"f=1460: Mach ring must hide & fade (hide={mr.hide_render}, op={mr_op:.4f})")
    scene.frame_set(1548)
    bpy.context.view_layer.update()
    dx_1548 = 0.5 * abs(ib_r.location.x - ib_l.location.x)
    fb_z_1548 = float(vfx["fireball"].location.z)
    if dx_1548 < 1.15:
        errs.append(f"f=1548: I-beam half-separation dx={dx_1548:.3f}m < 1.15m")
    print(f"  [Audit] missing_textures={len(miss_tex)} | Light_C4_Shock_Wave_max={sh_max:.2f}W | Hero_IBeam_Intact=f1..1362 | f1548_dx={dx_1548:.3f}m | f1548_fbZ={fb_z_1548:.2f}m", flush=True)
    return errs


def _is_hero_or_vfx(obj: Any, prefixes: tuple[str, ...]) -> bool:
    cur = obj
    while cur is not None:
        if any(cur.name.startswith(p) for p in prefixes):
            return True
        cur = cur.parent
    return False


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` multi-mesh BVH collision + 3D camera-to-hero raycast clearance audit."""
    scene, hero, vfx, cam = built["scene"], built["hero"], built["vfx"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    table_top, pier_l, pier_r = (bpy.data.objects.get(n) for n in ("Env_TestTable_TopSlab", "Env_CinderPier_TableL", "Env_CinderPier_TableR"))
    putty, plate, wrapper, stencil, obsidian = hero["putty"], hero["baseplate"], hero["wrapper"], hero["stencil"], hero["obsidian"]
    rdx_objs = tuple(o for u in hero["rdx"]["units"] for o in (u["atoms"], u["bonds"]))
    cap_tube, torch_m, ham_m = hero["rdx"]["cap_tube"], hero["torch"]["torch_glb"], hero["hammer"]["hammer"]
    ib_int, ib_l, ib_r = vfx["ibeam_intact"], vfx["ibeam_left"], vfx["ibeam_right"]
    print(f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} | bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} | comp={comp_dev} | brand={stencil.name} ===", flush=True)

    collisions: list[str] = _audit_static_geometry(hero, vfx, scene)
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_")
    occluder_prefixes = ("Env_Barrier_", "Env_Sandbag_", "Env_SteelDrum_", "Env_MilCrate_", "Env_AmmoBox_", "Env_WarnSign_", "Env_DesertBoulder_", "Env_TestTable_")
    pairs = (
        ("putty_vs_baseplate", putty, plate), ("baseplate_vs_table", plate, table_top), ("wrapper_vs_putty", wrapper, putty),
        ("wrapper_vs_baseplate", wrapper, plate), ("stencil_vs_wrapper", stencil, wrapper), ("obsidian_vs_putty", obsidian, putty),
        ("rdx_vs_obsidian", rdx_objs, obsidian), ("rdx_vs_putty", rdx_objs, putty), ("cap_vs_obsidian", cap_tube, obsidian),
        ("hammer_vs_putty", ham_m, putty), ("hammer_vs_table", ham_m, table_top), ("torch_vs_table", torch_m, table_top),
        ("ibeam_intact_vs_pierL", ib_int, pier_l), ("ibeam_intact_vs_pierR", ib_int, pier_r),
        ("ibeam_left_vs_right", ib_l, ib_r), ("ibeam_left_vs_pierL", ib_l, pier_l), ("ibeam_right_vs_pierR", ib_r, pier_r),
    )

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        is_cut = (C.EV["cutaway_open"] <= f < C.EV["cutaway_close"])
        cut_mod = putty.modifiers.get("Beat2B_Solid_Cutaway") if putty is not None else None
        cut_on = bool(cut_mod.show_render) if cut_mod is not None else False
        if is_cut and not cut_on:
            collisions.append(f"f={f}: Beat 2B/3 solid cutaway must be OPEN")
        if (not is_cut) and cut_on:
            collisions.append(f"f={f}: solid cutaway must be SEALED outside Beat 2B/3")
        if f < C.EV["c4_detonation_boom"] and putty.hide_render:
            collisions.append(f"f={f}: C-4 putty must be visible before EV['c4_detonation_boom']")
        if f >= C.EV["c4_detonation_boom"] and not putty.hide_render:
            collisions.append(f"f={f}: C-4 putty must hide at EV['c4_detonation_boom']")
        f_col = 0
        for label, oa, ob in pairs:
            if _bvh_overlap_world(oa, ob, deps):
                collisions.append(f"f={f}: BVH overlap `{label}`")
                f_col += 1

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
            is_unknown = not _is_hero_or_vfx(hit_obj, allowed_prefixes)
            is_closed_putty = is_cut and (hit_obj == putty) and (hit_d < ray_dist - 0.015)
            if (is_bad_env or is_unknown or is_closed_putty) and hit_d < (ray_dist - 0.005):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        print(
            f"  [f={f:4d}] cut={cut_on!s:5s} | intact={not putty.hide_render!s:5s} "
            f"| ray={hit_name:28s} | bvh_col={f_col} occ={f_occ}",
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
    ap.add_argument("--frames-dir", default="/tmp/c4_frames")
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
