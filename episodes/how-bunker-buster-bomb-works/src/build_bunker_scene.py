"""build_bunker_scene.py — Blender 5.3.0 Master Scene Assembler & Dry-Run QA for S2-23 (<= 350 lines)."""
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

import bunker_contract as C  # noqa: E402
import bunker_env  # noqa: E402
import bunker_materials  # noqa: E402
import cinema_camera  # noqa: E402
import hero_bunker_gbu28  # noqa: E402
import hero_bunker_vfx  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.08
    obj.location = Vector(loc)
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    env_r = _make_empty("Root_Bunker_World", (0.0, 0.0, 0.0), col)
    gbu_r = _make_empty("Hero_GBU28_Root", (0.0, 0.0, 36.0), col)
    fuze_r = _make_empty("Hero_HTVSF_Fuze_Root", (0.0, 0.0, float(C.TAIL_FUZE_LOCAL_Z)), col)
    roof_r = _make_empty("Root_Roof_Scorch", (float(C.NORMAL_BOMB_X), 0.0, float(C.ROOF_SLAB_TOP_Z)), col)
    vault_r = _make_empty("Root_Vault_Blast", C.VAULT_DETONATION_POS, col)
    vfx_r = _make_empty("Root_Bunker_VFX", (0.0, 0.0, 0.0), col)
    return {
        "world": env_r, "env": env_r, "bunker": env_r,
        "hero": gbu_r, "gbu28": gbu_r, "fuze": fuze_r,
        "roof": roof_r, "vault": vault_r, "vfx": vfx_r,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Assemble Mode C Desert -> Mode D Subterranean 3-Floor Bunker S2-23 scene (`AgX - Punchy`, CPU comp)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.55,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.55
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
    scene.cycles.volume_bounces = 2
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 1.5
    if hasattr(scene.cycles, "volume_max_steps"):
        scene.cycles.volume_max_steps = 128

    studio_compositor.setup_agx_compositor(
        mode="cinema",
        glare_threshold=1.18,
        glare_size=0.56,
        glare_strength=0.38,
        dispersion=0.0,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = bunker_materials.build_all_materials(local_roots)
    env_info = bunker_env.build_environment(col, mats, local_roots)
    hero_info = hero_bunker_gbu28.build_hero_gbu28(col, mats, local_roots)
    import bunker_env_details
    bunker_env_details.link_hero_lights_to_gbu28(env_info["lights"], hero_info, env_info)
    vfx_info = hero_bunker_vfx.build_hero_bunker_vfx(col, hero_info, env_info, mats)
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` assembled in {time.time() - t0:.1f}s ({len(bpy.data.objects)} objs)", flush=True)
    return {
        "scene": scene, "local_roots": local_roots, "materials": mats,
        "env": env_info, "hero": hero_info, "vfx": vfx_info, "camera": cam_obj,
    }


def _obj_bvh(deps: Any, obj: Any) -> Any:
    if obj is None or obj.type != "MESH" or obj.hide_render:
        return None
    ev = obj.evaluated_get(deps)
    me = ev.to_mesh()
    verts = [ev.matrix_world @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if verts and polys else None


def _check_bvh_pairs(deps: Any, frame: int, pairs: list[tuple[str, Any, Any]], issues: list[str]) -> int:
    hits = 0
    cache: dict[int, Any] = {}
    for label, oa, ob in pairs:
        if oa is None or ob is None or oa.hide_render or ob.hide_render:
            continue
        ba = cache.setdefault(oa.as_pointer(), _obj_bvh(deps, oa))
        bb = cache.setdefault(ob.as_pointer(), _obj_bvh(deps, ob))
        if ba and bb and ba.overlap(bb):
            hits += 1
            issues.append(f"f={frame} BVH collision: {label} ({oa.name} x {ob.name})")
    return hits


def _first_mesh(root: Any) -> Any:
    if root is None:
        return None
    if root.type == "MESH":
        return root
    for ch in root.children_recursive:
        if ch.type == "MESH":
            return ch
    return None


def _run_dry_run_qa(built: dict[str, Any]) -> int:
    """Audit BVH clearance (0 collisions), stencil physics, cutaway seal & 0 camera-to-hero ray occlusions."""
    scene, env, hr, vf, mats = built["scene"], built["env"], built["hero"], built["vfx"], built["materials"]
    issues: list[str] = []
    bvh_collisions = 0

    # 1. Verify physical non-emissive stencil "GBU-28 // GOYAL S MO"
    st_mat = mats.get("gbu_stencil_mark")
    st_bsdf = next((n for n in st_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if st_mat else None
    if st_bsdf is None or float(st_bsdf.inputs["Emission Strength"].default_value) > 1e-6:
        issues.append("gbu_stencil_mark Emission Strength != 0.0 (must be physical non-emissive)")

    # 2. Multi-frame BVH Collision Audit across all beats
    cut, ht, slabs = hr["cutaway"], hr["htvsf"], env["structure"]["floor_slabs"]
    mk82_m = _first_mesh(hr["mk82"])
    apron_f, apron_b = env["structure"]["apron_fore"], env["structure"]["apron_back"]
    apron_b_parts = list(apron_b.values()) if isinstance(apron_b, dict) else [apron_b]
    rebar_g = env["structure"]["rebar_grid"]
    rebar_meshes = (
        [(f"rebar_{k}_{s}", p) for k, d in rebar_g.items() for s, p in d.items() if p is not None]
        if isinstance(rebar_g, dict) else [("rebar_grid", rebar_g)]
    )

    internal_pairs = [
        ("stencil_vs_cut_casing", hr["stencil"], cut["cut_casing"]),
        ("cut_nose_vs_cut_casing", cut["cut_nose"], cut["cut_casing"]),
        ("cut_casing_vs_pbxn109", cut["cut_casing"], cut["pbxn109"]),
        ("cut_nose_vs_pbxn109", cut["cut_nose"], cut["pbxn109"]),
        ("cut_casing_vs_cut_tail", cut["cut_casing"], cut["cut_tail"]),
        ("cut_tail_vs_htvsf_pcb", cut["cut_tail"], ht["pcb"]),
        ("htvsf_pcb_vs_ic", ht["pcb"], ht["ic"]),
        ("htvsf_ic_vs_leads", ht["ic"], ht["leads"]),
        ("htvsf_pcb_vs_leads", ht["pcb"], ht["leads"]),
        ("htvsf_pcb_vs_smd", ht["pcb"], ht["smd"]),
        ("htvsf_pcb_vs_traces", ht["pcb"], ht["traces"]),
        ("htvsf_pcb_vs_led1", ht["pcb"], ht["leds"]["floor_1"]),
        ("htvsf_pcb_vs_led2", ht["pcb"], ht["leds"]["floor_2"]),
        ("htvsf_pcb_vs_led3", ht["pcb"], ht["leds"]["floor_3"]),
        ("htvsf_pcb_vs_led_arm", ht["pcb"], ht["leds"]["arm"]),
        ("htvsf_pcb_vs_cradle", ht["pcb"], ht.get("cradle")),
        ("cut_tail_vs_cradle", cut["cut_tail"], ht.get("cradle")),
    ]

    st = env["structure"]
    dyn_env = [(p.name, p) for p in st.get("borehole_plugs", []) + st.get("intact_rebar", []) + st.get("sheared_stubs", []) + st.get("shaft_liners", []) + st.get("spall_craters", [])]
    slab_meshes = [
        (f"{k}_{side}", part)
        for k in ("apron_back", "roof_slab", "bedrock_overburden", "floor1_slab", "floor2_slab")
        for side, part in slabs[k].items()
        if part is not None
    ] + [("terrain_main", env["terrain"])] + rebar_meshes + dyn_env
    hw = cut.get("hardware") or {}
    gbu_parts = [("nose", cut["cut_nose"]), ("casing", cut["cut_casing"]), ("tail", cut["cut_tail"]), ("bolts", hw.get("bolts")), ("lugs", hw.get("lugs")), ("canards", hw.get("canards"))] + [(f"glb_{o.name}", o) for o in hr["glb_ext"]["closed"] + hr["glb_ext"]["persist"]]
    borehole_pairs = [(f"gbu_{gn}_vs_{sn}", go, so) for gn, go in gbu_parts for sn, so in slab_meshes]
    sealed_stencil_pairs = [(f"sealed_stencil_vs_{o.name}", hr["stencil"], o) for o in hr["glb_ext"]["closed"]]
    vault_props = [o for grp in ("server_racks", "blast_doors") for r in env["props"].get(grp, []) if "Vault" in r.name or "F3" in r.name for o in ([r] + list(r.children_recursive)) if o.type == "MESH"]
    vault_prop_pairs = [(f"{vp.name}_vs_{vc.name}", vp, vc) for vp in vault_props for vc in env["structure"]["vault_columns"]]

    bvh_schedule: tuple[tuple[int, list[tuple[str, Any, Any]]], ...] = (
        (138, [("mk82_vs_apron_fore", mk82_m, apron_f), ("scorch_fore_vs_apron", vf["mk82"]["scorch_fore"], apron_f)] + [(f"mk82_vs_{p.name}", mk82_m, p) for p in apron_b_parts]),
        (318, internal_pairs + [(f"scorch_back_vs_{p.name}", vf["mk82"]["scorch_back"], p) for p in apron_b_parts]),
        (520, internal_pairs + borehole_pairs), (740, internal_pairs + borehole_pairs),
        (960, internal_pairs + borehole_pairs), (1360, internal_pairs + borehole_pairs),
        (1605, internal_pairs + borehole_pairs + vault_prop_pairs), (1635, sealed_stencil_pairs + borehole_pairs),
    )
    for fr, pairs in bvh_schedule:
        scene.frame_set(fr); bpy.context.view_layer.update()
        bvh_collisions += _check_bvh_pairs(bpy.context.evaluated_depsgraph_get(), fr, pairs, issues)

    # 3. Verify Cutaway 100% SEALED + Round-2 surgical checks (f=1360 sparks, f=1850 collapse, soot_cut, subtitles)
    scene.frame_set(int(C.EV["bgm_silence_start"])); bpy.context.view_layer.update()
    if not cut["cut_casing"].hide_render or not cut["door"].hide_render:
        issues.append("Cutaway NOT 100% sealed at EV['bgm_silence_start']=1632!")
    if hr["glb_ext"]["closed"] and all(o.hide_render for o in hr["glb_ext"]["closed"]):
        issues.append("Closed GBU-28 exterior shell NOT visible at EV['bgm_silence_start']=1632!")

    scene.frame_set(1360); bpy.context.view_layer.update()
    sparks_hidden_1360 = bool(vf["penetration"]["sparks"].hide_render)
    if not sparks_hidden_1360:
        issues.append("f=1360 VFX_Rebar_Shear_Sparks NOT hidden in Floor 2 open air!")
    scene.frame_set(1850); bpy.context.view_layer.update()
    f2_left = slabs["floor2_slab"]["left"]
    f2_drop_1850 = abs(float(f2_left.location.z))
    if f2_drop_1850 < 1.0:
        issues.append(f"f=1850 Floor 2 V-collapse drop={f2_drop_1850:.2f}m < 1.0m!")
    soot_vals = [float(mats[k].node_tree.nodes["Fire_Soot_Cut"].inputs["From Min"].default_value) for k in ("mk82_surface_fireball", "vault_detonation_fireball")]
    if any(not (0.42 <= v <= 0.50) for v in soot_vals):
        issues.append(f"Fireball soot_cut={soot_vals} outside V2.3 [0.42, 0.50]!")
    sub_txt = (Path(__file__).resolve().parents[1] / "subtitles/subtitles.ass").read_text(encoding="utf-8")
    has_floor_two = "Floor two." in sub_txt and "two Floor three" not in sub_txt
    if not has_floor_two:
        issues.append("subtitles/subtitles.ass missing clean 'Floor two.' card!")
    print(f"  [R2 CHECKS] f1360_sparks_hidden={sparks_hidden_1360} | f1850_floor2_drop={f2_drop_1850:.2f}m | soot_cut={soot_vals} | sub_floor_two={has_floor_two}", flush=True)

    # 4. 3D Camera-to-Hero Raycast Clearance Audit across ALL 8 QA_HERO_FRAMES
    ray_occlusions = 0
    for f in C.QA_HERO_FRAMES:
        scene.frame_set(f); bpy.context.view_layer.update()
        deps, pose = bpy.context.evaluated_depsgraph_get(), cinema_camera.camera_pose_at(float(f))
        cam_p, tgt_p = Vector(pose["loc"]), Vector(pose["tgt"])
        vec = tgt_p - cam_p
        hit, hit_loc, _, _, hit_obj, _ = scene.ray_cast(deps, cam_p, vec.normalized(), distance=max(0.05, vec.length - 0.22))
        occluded = False
        if hit and hit_obj is not None and not hit_obj.name.startswith(("Hero_", "VFX_", "GBU_", "MK82_")):
            occluded = True; ray_occlusions += 1
            issues.append(f"f={f}: camera-to-hero ray occluded by `{hit_obj.name}` at d={(hit_loc - cam_p).length:.2f}m")
        print(f"  [QA f={f:4d}] cam={tuple(round(x, 2) for x in cam_p)} -> tgt={tuple(round(x, 2) for x in tgt_p)} | hit={hit_obj.name if hit and hit_obj else 'CLEAR':28s} | occluded={occluded}", flush=True)

    print(f"=== DRY-RUN QA | objs={len(bpy.data.objects)} | mats={len(mats)} | bvh_collisions={bvh_collisions} | ray_occlusions={ray_occlusions} ===", flush=True)
    if issues:
        for msg in issues: print(f"  [FAIL] {msg}", flush=True)
        return 1
    print("[DRY-RUN PASSED] 0 BVH collisions, 0 ray occlusions, R2 checks & cutaway seal verified!", flush=True)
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
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/bunker_frames")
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
        return _run_dry_run_qa(built)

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
