"""build_flashbang_scene.py — Blender 5.3.0 Master Scene Assembler for `how-flashbang-works` (<= 240 lines)."""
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
import flashbang_contract as C  # noqa: E402
import flashbang_env  # noqa: E402
import flashbang_materials  # noqa: E402
import hero_flashbang_anatomy  # noqa: E402
import hero_flashbang_dummy_vfx  # noqa: E402
import hero_flashbang_m84  # noqa: E402
import studio_compositor  # noqa: E402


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
    env_r = _make_empty("Root_World", (0.0, 0.0, 0.0), col)
    m84_r = _make_empty("Root_M84_Grenade", C.GRENADE_POS, col)
    dum_r = _make_empty("Dummy_Pivot_Root", C.DUMMY_STAND_POS, col)
    eye_r = _make_empty("Root_Eye_Macro", (-0.032, 1.778, 1.635), col)
    ear_r = _make_empty("Root_InnerEar_Macro", C.INNER_EAR_POS, col)
    mat_r = _make_empty("Root_Mat_Base", C.MAT_CENTER, col)
    return {
        "world": env_r,
        "env": env_r,
        "hero": m84_r,
        "grenade": m84_r,
        "m84": m84_r,
        "dummy": dum_r,
        "actor": dum_r,
        "eye": eye_r,
        "inner_ear": ear_r,
        "mat": mat_r,
    }


def build_scene(samples: int = 20, scale_pct: int = 100, use_8bit: bool = True) -> dict[str, Any]:
    """Build Mode D Dark Concrete Tactical Breach Room Flashbang episode (`AgX - Punchy`, CPU compositor)."""
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.44,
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
        mode="cinema",
        glare_threshold=1.15,
        glare_size=0.58,
        glare_strength=0.40,
        dispersion=0.0,
        vignette_factor=0.14,
    )
    if hasattr(scene.render, "compositor_device"):
        scene.render.compositor_device = "CPU"

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = flashbang_materials.build_materials(local_roots)
    env_info = flashbang_env.build_environment(col, mats, local_roots)
    m84_info = hero_flashbang_m84.build_hero_flashbang_m84(col, mats, local_roots)
    anat_info = hero_flashbang_anatomy.build_hero_flashbang_anatomy(col, mats, local_roots)
    dummy_info = hero_flashbang_dummy_vfx.build_hero_flashbang_dummy_vfx(col, mats, local_roots)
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
        "m84": m84_info,
        "anatomy": anat_info,
        "dummy_vfx": dummy_info,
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
    m84, anat, dum = built["m84"], built["anatomy"], built["dummy_vfx"]
    body, jacket = dum["body"], dum["jacket"]
    mod_names = [m.name for m in body.modifiers] if body else []
    shrink_ok = (
        "UnderClothes_Shrink" in mod_names and "Armature" in mod_names
        and mod_names.index("UnderClothes_Shrink") < mod_names.index("Armature")
    )
    suit_cnt = sum(1 for o in bpy.data.objects if "suit" in o.name.lower())
    n_objs = len(bpy.data.objects)
    n_meshes = sum(1 for o in bpy.data.objects if o.type == "MESH")
    print(
        f"=== DRY-RUN TELEMETRY | objs={n_objs} meshes={n_meshes} | body_mats={len(body.data.materials)} (1) "
        f"| suit={suit_cnt} | shrink_before_arm={shrink_ok} | mhclo={[o.name for o in dum['garments']]} ===",
        flush=True,
    )

    for f in (75, 160, 290, 560, 774, 845, 1072, 1140, 1288, 1378, 1528, 1635, 1741, 1755):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pin_x = m84["pin_pivot"].location.x
        lv_x = m84["lever_pivot"].location.x
        sealed = not m84["body"].hide_render
        jet_vis = sum(1 for o in dum["vfx"]["vent_jets"] if not o.hide_render)
        eye_vis = not anat["eye"]["bleach_shell"].hide_render
        ear_vis = sum(1 for o in anat["ear"]["fluid_rings"] if not o.hide_render)
        deps = bpy.context.evaluated_depsgraph_get()
        ej = jacket.evaluated_get(deps)
        mj, mwj = ej.to_mesh(), ej.matrix_world
        j_min_z = min((mwj @ v.co).z for v in mj.vertices)
        ej.to_mesh_clear()
        print(
            f"  [f={f:4d}] pinX={pin_x:+.3f} lvX={lv_x:+.3f} sealed={sealed} | jets={jet_vis:2d} "
            f"| eye={int(eye_vis)} ear_rings={ear_vis} | dummy_vis={int(not jacket.hide_render)} j_minZ={j_min_z:.3f}",
            flush=True,
        )
    _assert_dry_run_geometry_gates(built)


def _assert_dry_run_geometry_gates(built: dict[str, Any]) -> None:
    """HARD V2 gates: M84 cutaway raycasts, character eye/ear ray-clearance, eye spike<=1.5mm, ear arc & Beat-4 ground."""
    from mathutils import Vector  # type: ignore[import-not-found]

    scene, anat, dum = built["scene"], built["anatomy"], built["dummy_vfx"]
    blocked = {"M84_Hex_Body_Cutaway", "M84_Fuze_Head_Cutaway", "M84_Hex_Steel_Body", "M84_M201A1_Fuze_Head"}
    allowed_internal = {
        "M84_Delay_Column_Housing", "M84_Delay_Powder_Train", "M84_Magnesium_Core_Glow",
        "M84_Magnesium_Powder_Bed", "M84_Fuse_Ember", "M84_Core_Cutaway",
    }
    ray_occlusions = 0
    for f in (75, 290, 560):
        scene.frame_set(f); bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        orig = Vector(C.camera_pose_at(float(f))["loc"])
        for tgt in (Vector((0.0, 0.0, 1.05)), Vector((0.0, 0.0, 1.075))):
            hit, loc, _, _, obj, _ = scene.ray_cast(deps, orig, (tgt - orig).normalized())
            hit_name = obj.name if (hit and obj is not None) else "NONE"
            print(f"  [RAY f={f:3d} -> z={tgt.z:.3f}] hit={hit_name} at ({loc.x:+.4f},{loc.y:+.4f},{loc.z:+.4f})", flush=True)
            assert hit and obj is not None, f"M84 raycast missed at f={f} target={tgt}!"
            assert hit_name not in blocked, f"M84 cutaway BLOCKED by {hit_name} at f={f}!"
            assert hit_name in allowed_internal, f"Unexpected M84 hit {hit_name} at f={f} (expected internal mechanics)!"

    # V2 Character direct eye (f=1072) & ear (f=1378) visibility + zero-occlusion raycast gate
    arm_c = dum["armature"]
    for f, bone_n, fallback_pt, label in ((1072, None, C.CHAR_EYE_R_POS, "CHAR_EYE_R"), (1378, "ear.R", C.CHAR_EAR_R_POS, "CHAR_EAR_R")):
        scene.frame_set(f); bpy.context.view_layer.update()
        assert not dum["body"].hide_render, f"Character hidden at f={f} ({label})!"
        deps = bpy.context.evaluated_depsgraph_get()
        tgt_v = (arm_c.matrix_world @ arm_c.pose.bones[bone_n].head) if (bone_n and bone_n in arm_c.pose.bones) else Vector(fallback_pt)
        orig = Vector(C.camera_pose_at(float(f))["loc"])
        hit, loc, _, _, obj, _ = scene.ray_cast(deps, orig, (tgt_v - orig).normalized())
        hn = obj.name if (hit and obj is not None) else "NONE"
        print(f"  [CHAR RAY f={f:4d} -> {label}] hit={hn} at ({loc.x:+.3f},{loc.y:+.3f},{loc.z:+.3f})", flush=True)
        if not (hit and obj is not None and any(k in hn.lower() for k in ("human", "default simple", "eyelash", "eyebrow", "char_eyeflash", "char_175db"))):
            ray_occlusions += 1
    assert ray_occlusions == 0, f"Character eye/ear ray_occlusions={ray_occlusions}!"

    # Eye anatomical zero-spike gate (max vertex-to-neighbor-centroid excursion <= 1.5mm)
    scene.frame_set(1140); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    max_eye_exc_mm = 0.0
    for name, obj in anat["eye"]["meshes"].items():
        if obj.hide_render:
            continue
        ev = obj.evaluated_get(deps); me, mw = ev.to_mesh(), ev.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        adj: list[list[int]] = [[] for _ in range(len(pts))]
        for e in me.edges:
            adj[e.vertices[0]].append(e.vertices[1]); adj[e.vertices[1]].append(e.vertices[0])
        for i, nbs in enumerate(adj):
            if not nbs:
                continue
            ctr = sum((pts[j] for j in nbs), Vector((0.0, 0.0, 0.0))) / float(len(nbs))
            exc_mm = (pts[i] - ctr).length * 1000.0
            if exc_mm > max_eye_exc_mm:
                max_eye_exc_mm = exc_mm
        ev.to_mesh_clear()
    print(f"  [EYE SPIKE GATE f=1140] max_vertex_excursion={max_eye_exc_mm:.3f}mm (limit <= 1.500mm)", flush=True)
    assert max_eye_exc_mm <= 1.5, f"Eye mesh spike excursion {max_eye_exc_mm:.3f}mm > 1.5mm!"

    # Ear gossamer acoustic arc clearance gate (all visible vertices strictly x < -0.095 -> ZERO bone clipping!)
    scene.frame_set(1635); bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    max_arc_x = -9.9
    for obj in dum["vfx"]["ear_waves"]:
        if obj.hide_render:
            continue
        ev = obj.evaluated_get(deps); me, mw = ev.to_mesh(), ev.matrix_world
        for v in me.vertices:
            wx = (mw @ v.co).x
            if wx > max_arc_x:
                max_arc_x = wx
        ev.to_mesh_clear()
    print(f"  [EAR ARC GATE f=1635] max_world_x={max_arc_x:+.4f}m (limit < -0.0950m)", flush=True)
    assert max_arc_x < -0.095, f"Ear acoustic arc clips eardrum/bone: max_world_x={max_arc_x:+.4f}m >= -0.095m!"

    bead_cnt = sum(1 for o in bpy.data.objects if o.name.startswith("Ear_CyanBead"))
    assert bead_cnt == 0, f"Found {bead_cnt} Ear_CyanBead objects!"
    st_mat = bpy.data.materials.get("Mat_FB_Stencil_Brand")
    st_bsdf = next((n for n in st_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if st_mat else None
    st_em = float(st_bsdf.inputs["Emission Strength"].default_value) if st_bsdf else -1.0
    assert abs(st_em) < 1e-6, f"Mat_FB_Stencil_Brand Emission={st_em} != 0.0!"

    # P0 Ticket #1: Zero-protrusion nose/philtrum gate (UnderClothes_Shrink z>1.48 == 0 & teeth recessed behind philtrum)
    body_o = dum["body"]
    uc_vg = body_o.vertex_groups.get("UnderClothes_Shrink")
    uc_head = sum(1 for v in body_o.data.vertices if v.co.z > 1.48 and uc_vg and any(g.group == uc_vg.index and g.weight > 1e-4 for g in v.groups))
    assert uc_head == 0, f"UnderClothes_Shrink leaked onto {uc_head} head/neck vertices (z > 1.48)!"
    teeth_o = next((o for o in dum["meshes"] if "teeth" in o.name.lower()), None)
    for f_n in (1072, 1378):
        scene.frame_set(f_n); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
        def _slice_min_y(o: Any) -> float:
            ev = o.evaluated_get(deps); me, mw = ev.to_mesh(), ev.matrix_world
            ys = [(mw @ v.co).y for v in me.vertices if abs((mw @ v.co).x - C.CHAR_FACE_POS[0]) < 0.04 and 1.61 <= (mw @ v.co).z <= 1.69]
            ev.to_mesh_clear(); return min(ys) if ys else 9.9
        b_y, t_y = _slice_min_y(body_o), (_slice_min_y(teeth_o) if teeth_o else 9.9)
        print(f"  [NOSE/MOUTH GATE f={f_n}] uc_head={uc_head} | body_front_y={b_y:.4f} teeth_front_y={t_y:.4f} (recess={t_y - b_y:+.4f}m)", flush=True)
        assert t_y - b_y >= 0.006, f"Teeth/gums too close to upper lip at f={f_n}: recess={t_y - b_y:+.4f}m!"

    # P0 Tickets #5 & #6: Wall stencil unclipped + >=15cm left of door + multi-point Beat-4 ground contact
    import studio_framing_qa as QA
    scene.frame_set(1755); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    st_o = built["env"]["drop_mat"]["wall_stencil"]; door_o = built["env"]["props"].get("breach_door")
    p1755 = C.camera_pose_at(1755.0); st_ev = st_o.evaluated_get(deps); st_m = st_ev.to_mesh()
    st_w = [st_ev.matrix_world @ v.co for v in st_m.vertices]; st_ev.to_mesh_clear()
    st_ndc_x = [QA.project_world_to_ndc(tuple(w), p1755["loc"], p1755["tgt"], p1755["lens"], p1755["roll_deg"], 36.0, 20.25)[0] for w in st_w]
    door_min_x = min((o.matrix_world @ Vector(c)).x for o in (door_o, *door_o.children_recursive) if o.type == "MESH" for c in o.bound_box) if door_o else 9.9
    st_clear = door_min_x - max(w.x for w in st_w)
    print(f"  [STENCIL GATE f=1755] NDC_X=[{min(st_ndc_x):+.3f},{max(st_ndc_x):+.3f}] (in [-0.72,+0.20]) | door_clear={st_clear:+.3f}m (>=0.15m)", flush=True)
    assert min(st_ndc_x) >= -0.72 and max(st_ndc_x) <= 0.20, f"Wall stencil NDC_X out of [-0.72,+0.20]: [{min(st_ndc_x):+.3f},{max(st_ndc_x):+.3f}]!"
    assert st_clear >= 0.15, f"Wall stencil too close to BreachMetalDoor: {st_clear:.3f}m < 0.15m!"

    def _min_z(o: Any) -> float:
        ev = o.evaluated_get(deps); me, mw = ev.to_mesh(), ev.matrix_world
        mz = min((mw @ v.co).z for v in me.vertices); ev.to_mesh_clear(); return mz
    b_min_z, j_min_z, p_min_z = _min_z(dum["boots"]), _min_z(dum["jacket"]), _min_z(dum["pants"])
    print(f"  [V2.2 BEAT-4 GROUND GATE f=1755] pelvis_min_z={p_min_z:.4f} torso_min_z={j_min_z:.4f} boots_min_z={b_min_z:.4f} (all in [0.075,0.135]m)", flush=True)
    for lbl, val in (("pelvis_min_z", p_min_z), ("torso_min_z", j_min_z), ("boots_min_z", b_min_z)):
        assert 0.075 <= val <= 0.135, f"f=1755 {lbl}={val:.4f}m outside [0.075, 0.135]m!"
    print("  [ALL V2.2 DRY-RUN GATES PASSED | collisions=0 | ray_occlusions=0]", flush=True)


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=20)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--frames-dir", default="/tmp/flashbang_frames")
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
