"""build_smoke_scene.py — Blender 5.3.0 Master Scene Builder for `how-smoke-grenade-works` (<= 350 lines)."""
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
import hero_smoke_grenade  # noqa: E402
import hero_smoke_vfx  # noqa: E402
import smoke_contract as C  # noqa: E402
import smoke_env  # noqa: E402
import smoke_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size = "PLAIN_AXES", 0.05
    obj.rotation_mode = "XYZ"
    obj.location = Vector(loc)
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "env": _make_empty("Root_Smoke_ProvingYard", (0.0, 0.0, 0.0), col),
        "canister": _make_empty("Root_Smoke_Canister", C.CAN_POS, col),
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble full `how-smoke-grenade-works` Blender 5.3.0 Cycles AgX Mode C scene."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.50, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.06,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.50
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True

    # High transparent bounces + 6-bounce multi-scatter Cycles volumes for lush backlit emerald dye clouds
    scene.cycles.max_bounces = 16
    scene.cycles.transmission_bounces = 16
    scene.cycles.transparent_max_bounces = 28
    scene.cycles.diffuse_bounces = 5
    scene.cycles.glossy_bounces = 5
    scene.cycles.volume_bounces = 6
    scene.cycles.volume_step_rate, scene.cycles.volume_max_steps = 0.65, 192
    if hasattr(scene.cycles, "volume_biased"):  # Beats 1-3 unbiased (fast); Beat-4 wall biased ray-march (~14x faster)
        for f_k, on in ((1, False), (C.VOLUME_BIASED_FROM - 1, False), (C.VOLUME_BIASED_FROM, True)):
            scene.cycles.volume_biased = on
            scene.cycles.keyframe_insert("volume_biased", frame=f_k)

    studio_compositor.setup_agx_compositor(
        mode="action", glare_threshold=1.20, glare_size=0.54,
        glare_strength=0.34, dispersion=0.001, vignette_factor=0.12,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = smoke_materials.build_materials(local_roots)
    env_info = smoke_env.build_environment(col, mats, local_roots)

    hero_col = bpy.data.collections.new("Hero_Smoke_Assembly")
    col.children.link(hero_col)
    hero_info = hero_smoke_grenade.build_hero_smoke_grenade(hero_col, mats, local_roots)

    vfx_col = bpy.data.collections.new("VFX_Smoke_Assembly")
    col.children.link(vfx_col)
    vfx_info = hero_smoke_vfx.build_smoke_vfx(vfx_col, mats, local_roots)

    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.2f}s ({len(bpy.data.objects)} objects)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "hero": hero_info, "vfx": vfx_info, "camera": cam_obj,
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
    """Exact multi-mesh world-space triangle overlap check across distinct visible meshes via `BVHTree`."""
    ma, mb = _visible_meshes(obj_a), _visible_meshes(obj_b)
    sa = {id(o) for o in ma}
    sb = {id(o) for o in mb}
    ma = [o for o in ma if id(o) not in sb] or ma
    mb = [o for o in mb if id(o) not in sa]
    if not ma or not mb:
        return False
    ba, bb = _combined_bvh_world(ma, deps), _combined_bvh_world(mb, deps)
    return bool(ba and bb and ba.overlap(bb))


def _is_hero_or_vfx(obj: Any, prefixes: tuple[str, ...]) -> bool:
    cur = obj
    while cur is not None:
        if any(cur.name.startswith(p) for p in prefixes):
            return True
        cur = cur.parent
    return False


def _audit_static_rules(built: dict[str, Any]) -> list[str]:
    """Verify non-emissive physical stencil, zero Principled Volume, and rotation_mode='XYZ' on animated hero parts."""
    errs: list[str] = []
    mats, hero = built["materials"], built["hero"]
    st_mat = mats.get("canister_stencil")
    if st_mat and st_mat.node_tree:
        bsdf = next((n for n in st_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is not None and float(bsdf.inputs["Emission Strength"].default_value) > 1e-6:
            errs.append(f"canister_stencil Emission Strength={bsdf.inputs['Emission Strength'].default_value} != 0.0")
    allowed_vol_mats = {"Mat_Smoke_Beat3_Vent_Volume", "Mat_Smoke_Beat4_Wall_Volume", "Mat_Smoke_Primer_Ignition_Puff"}
    for m in bpy.data.materials:
        if m.node_tree and m.name not in allowed_vol_mats:
            for n in m.node_tree.nodes:
                if n.type == "VOLUME_PRINCIPLED":
                    errs.append(f"FORBIDDEN Principled Volume in non-cloud material `{m.name}`")
    for key in ("fuze_head", "spoon_pivot", "spoon", "pin_pivot", "pull_ring", "striker_pivot", "canister_front"):
        obj = hero.get(key)
        if obj is not None and obj.rotation_mode != "XYZ":
            errs.append(f"hero['{key}'] rotation_mode={obj.rotation_mode} != 'XYZ'")
    return errs


def _run_dry_run_audit(built: dict[str, Any]) -> int:
    """Comprehensive `--dry-run` multi-mesh BVH collision + 3D camera-to-hero raycast clearance audit."""
    scene, hero, env, cam = built["scene"], built["hero"], built["env"], built["camera"]
    comp_dev = getattr(scene.render, "compositor_device", "CPU")
    pad = env["concrete_pad"]
    can_i, can_b, can_f, stencil = hero["canister_intact"], hero["canister_back"], hero["canister_front"], hero["stencil"]
    fuze_h, spoon, glove = hero["fuze_head"], hero["spoon"], hero["glove"]
    obsidian, cake, dye, striker = hero["obsidian"], hero["chem_cake"], hero["dye_matrix"], hero["striker"]
    specks = built["vfx"].get("dye_specks")

    print(
        f"=== DRY-RUN AUDIT | objs={len(bpy.data.objects)} | mats={len(built['materials'])} "
        f"| bounces={scene.cycles.max_bounces}/{scene.cycles.transmission_bounces}/{scene.cycles.transparent_max_bounces} "
        f"| vol={scene.cycles.volume_bounces} | comp={comp_dev} | brand={stencil.name} ===",
        flush=True,
    )

    collisions: list[str] = _audit_static_rules(built)
    if specks is None or specks.name != "VFX_Condensed_Dye_Specks":
        collisions.append("VFX_Condensed_Dye_Specks missing from built vfx")
    ray_occlusions: list[str] = []
    allowed_prefixes = ("Hero_", "VFX_")
    occluder_prefixes = (
        "Env_HeroBarrier", "Env_Jersey", "Env_BlastBlocks", "Env_Sandbag",
        "Env_MilCrate", "Env_AmmoBox", "Env_Barrel", "Env_TargetRack",
        "Env_Jerrycan", "Env_Chainlink", "Env_Smoke_Concrete_Pad", "Env_Smoke_Perimeter_Berm",
    )
    pairs = (
        ("can_intact_vs_pad", can_i, pad),
        ("can_back_vs_pad", can_b, pad),
        ("can_front_vs_pad", can_f, pad),
        ("can_front_vs_back", can_f, can_b),
        ("stencil_vs_intact", stencil, can_i),
        ("stencil_vs_front", stencil, can_f),
        ("spoon_vs_pad", spoon, pad),
        ("spoon_vs_can_intact", spoon, can_i),
        ("spoon_vs_can_back", spoon, can_b),
        ("fuze_vs_can_intact", fuze_h, can_i),
        ("fuze_vs_can_back", fuze_h, can_b),
        ("obsidian_vs_can_back", obsidian, can_b),
        ("cake_vs_obsidian", cake, obsidian),
        ("dye_vs_obsidian", dye, obsidian),
        ("glove_vs_can_front", glove, can_f),
        ("glove_vs_can_back", glove, can_b),
        ("striker_vs_can_back", striker, can_b),
    )

    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()

        # 1. Seamless Intact vs CNC Cutaway Closure Law verification + VFX_Condensed_Dye_Specks at f=1146
        expect_open = (C.EV["cutaway_open"] + 16 <= f <= C.EV["cutaway_close"] - 16)
        is_open = bool(can_i.hide_render) and bool(can_f.hide_render) and (not bool(can_b.hide_render))
        is_sealed = (not bool(can_i.hide_render)) and bool(can_f.hide_render) and bool(can_b.hide_render)
        if expect_open and not is_open:
            collisions.append(f"f={f}: CNC cutaway must be OPEN (can_b visible, can_i & can_f hidden)")
        if (not expect_open) and not is_sealed:
            collisions.append(f"f={f}: seamless 360-deg canister_intact must be SEALED")
        if f == 1146 and (specks is None or bool(specks.hide_render)):
            collisions.append("f=1146: VFX_Condensed_Dye_Specks must be present & visible")

        # 2. Exact world-space multi-mesh BVHTree collision audit
        f_col = 0
        for label, oa, ob in pairs:
            if _bvh_overlap_world(oa, ob, deps):
                collisions.append(f"f={f}: BVH overlap `{label}`")
                f_col += 1

        # 3. 3D camera-to-hero raycast clearance audit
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
            if (is_bad_env or is_unknown) and hit_d < (ray_dist - 0.005):
                ray_occlusions.append(f"f={f}: ray blocked at {hit_d:.3f}m/{ray_dist:.3f}m by `{hit_obj.name}`")
                f_occ += 1

        sp_vis = (specks is not None and not bool(specks.hide_render))
        print(
            f"  [f={f:4d}] cut_open={is_open!s:5s} | sealed={is_sealed!s:5s} | specks={sp_vis!s:5s} "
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
    ap.add_argument("--frames-dir", default="/tmp/smoke_frames")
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
