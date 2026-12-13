"""build_hollowpoint_scene.py — Blender 5.3.0 Master Action-Scene Assembler for `hollow-point-mushroom` (<= 215 lines)."""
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
import hero_hollowpoint  # noqa: E402
import hero_hollowpoint_vfx  # noqa: E402
import hero_hp_actor  # noqa: E402
import hero_hp_gun  # noqa: E402
import hero_hp_ragdoll  # noqa: E402
import hero_hp_b4_audit  # noqa: E402
import hollowpoint_contract as C  # noqa: E402
import hollowpoint_env  # noqa: E402
import hollowpoint_materials  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: Any) -> Any:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type, obj.empty_display_size, obj.location = "PLAIN_AXES", 0.025, loc
    obj.hide_render = obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: Any) -> dict[str, Any]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", (0.0, 0.0, 0.0), col),
        "gel": _make_empty("Root_XRayTorso", C.XRAY_CENTER, col),
        "entry": _make_empty("Root_ChestEntry", (C.CHEST_ENTRY_X, C.BORE_Y, C.BORE_Z), col),
        "lab": _make_empty("Root_Warehouse", (0.0, 0.0, C.FLOOR_Z), col),
    }


def _resolve(mod: Any, *names: str) -> Any:
    for name in names:
        fn = getattr(mod, name, None)
        if callable(fn):
            return fn
    raise AttributeError(f"{mod.__name__} missing expected builder ({', '.join(names)})")


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = studio_compositor.configure_16bit_agx_render(
        samples=samples, scale_pct=scale_pct, fps=C.FPS, total_frames=C.TOTAL_FRAMES,
        shutter=0.44, use_16bit_png=(not use_8bit), look="AgX - Punchy", exposure=0.05,
    )
    scene.render.use_persistent_data = True
    if os.environ.get("BLENDER_FAST_TMP_PNG", "0") == "1":
        scene.render.image_settings.compression = 0
    if hasattr(scene.cycles, "use_light_tree"):
        scene.cycles.use_light_tree = True
    scene.cycles.transparent_max_bounces, scene.cycles.transmission_bounces, scene.cycles.glossy_bounces, scene.cycles.volume_bounces = 20, 8, 5, 0
    studio_compositor.setup_agx_compositor(mode="cinema", glare_threshold=1.65, glare_size=0.45, glare_strength=0.16, dispersion=0.0, vignette_factor=0.14)

    col = scene.collection
    local_roots = _create_local_roots(col)
    mats = _resolve(hollowpoint_materials, "build_all_materials", "build_materials")(local_roots)
    env_info = _resolve(hollowpoint_env, "build_environment_and_lighting", "build_environment")(col, mats, local_roots)
    gun_info = hero_hp_gun.build_hero_glock(col, mats, local_roots)
    actor_info = hero_hp_actor.build_hero_actor(col, mats, local_roots)
    hero_info = _resolve(hero_hollowpoint, "build_hero_hollowpoint", "build_hero")(col, mats, local_roots)
    vfx_info = _resolve(hero_hollowpoint_vfx, "build_hero_hollowpoint_vfx", "build_vfx")(col, mats, local_roots)
    vfx_info.update(hero_hp_ragdoll.build_beat4_vfx(col, actor_info["xray_root"], local_roots["hero"], arm=actor_info["armature"]))
    cam_obj = cinema_camera.build_cinema_camera(col)
    scene.camera = cam_obj
    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] `{C.EPISODE_SLUG}` action scene assembled in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info, "gun": gun_info, "actor": actor_info, "hero": hero_info, "vfx": vfx_info, "camera": cam_obj}


def _eval_bounds(deps: Any, objs: list[Any], z_range: tuple[float, float] | None = None, torso_only_x_max: float = 99.0) -> tuple[float, ...] | None:
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for obj in objs:
        if obj is None or obj.type != "MESH":
            continue
        eo = obj.evaluated_get(deps)
        mw = eo.matrix_world
        if z_range is None and torso_only_x_max >= 90.0:
            from mathutils import Vector  # type: ignore[import-not-found]
            for c in eo.bound_box:
                wp = mw @ Vector(c)
                xs.append(wp.x); ys.append(wp.y); zs.append(wp.z)
            continue
        me = eo.to_mesh()
        for v in me.vertices:
            wp = mw @ v.co
            if z_range is not None and not (z_range[0] <= wp.z <= z_range[1]):
                continue
            if wp.x > torso_only_x_max:
                continue
            xs.append(wp.x)
            ys.append(wp.y)
            zs.append(wp.z)
        eo.to_mesh_clear()
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)) if xs else None


def _verify_bullet_9ray_clearance(scene: Any, deps: Any, built: dict[str, Any]) -> None:
    """Cast 9 rays (center + 6 petal tips + base + nose) at f=540, 620, 762 and ASSERT 0 occluding hits!"""
    from mathutils import Vector  # type: ignore[import-not-found]
    import studio_framing_qa as QA

    hero = built["hero"]
    bullet_root, petals = hero["bullet_root"], hero["petals"]
    bullet_names = {"Bullet_Jacket_Base", "Bullet_Lead_Core"} | {m.name for p in petals for m in p["meshes"]}
    # Ignore ONLY transparent crystal-clear VFX shells around the bullet (NEVER ignore organs/bones/jacket/arms!)
    vfx_shells = {
        "VFX_Stretch_Cavity", "VFX_Hydraulic_Wedge", "VFX_Hydraulic_Spray_Crown",
        "VFX_Tear_Stress_Filaments", "VFX_Kinetic_Dump_Ripple_0", "VFX_Kinetic_Dump_Ripple_1",
    }
    print("\n=== [DRY-RUN AUDIT] MANDATORY 9/9 BULLET RAYCAST & SCREEN-WIDTH PROOF ===", flush=True)
    failures: list[str] = []
    for f in (540, 620, 762):
        scene.frame_set(f)
        deps.update()
        cam_pos = scene.camera.matrix_world.translation.copy()
        bc = bullet_root.matrix_world.translation.copy()
        targets: list[tuple[str, Any]] = [("center", bc)]
        all_pts: list[Any] = [bc]
        for i, p in enumerate(petals):
            tm = p["meshes"][-1].evaluated_get(deps)
            me = tm.to_mesh()
            best = max((tm.matrix_world @ v.co for v in me.vertices), key=lambda q: (q - bc).length)
            all_pts.append(best)
            tm.to_mesh_clear()
            targets.append((f"petal_{i}", best))
        b_base, b_nose = bc + Vector((-0.018, 0.0, 0.0)), bc + Vector((0.014, 0.0, 0.0))
        all_pts.extend((b_base, b_nose))
        targets.extend((("base", b_base), ("nose", b_nose)))

        # Compute projected 9:16 screen-width % of blooming hero bullet
        pose = C.camera_pose_at(float(f))
        ndc_xs = [QA.project_world_to_ndc(tuple(pt), pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"], 36.0, 20.25)[0] for pt in all_pts]
        width_pct = 50.0 * (max(ndc_xs) - min(ndc_xs))

        clear_n = 0
        for label, tgt in targets:
            rd = tgt - cam_pos
            rd.normalize()
            cur = cam_pos + rd * 0.005
            blockers: list[str] = []
            for _ in range(16):
                rem = (tgt - cur).length - 0.002
                if rem <= 0.001:
                    break
                ok, loc, _norm, _idx, obj, _mat = scene.ray_cast(deps, cur, rd, distance=rem)
                if not ok or obj.name in bullet_names:
                    break
                if obj.name not in vfx_shells and not obj.name.startswith("VFX_Cavity_Bubble"):
                    blockers.append(obj.name)
                cur = loc + rd * 0.0015
            if blockers:
                failures.append(f"f={f} ray[{label}] BLOCKED by {blockers}")
            else:
                clear_n += 1
        print(f"  f={f:3d} bullet_X={bc.x:+.3f} width={width_pct:5.1f}% | raycast={clear_n}/9 CLEAR", flush=True)
    if failures:
        for msg in failures:
            print(f"  [RAYCAST FAIL] {msg}", flush=True)
        raise RuntimeError(f"Bullet 9/9 raycast proof FAILED ({len(failures)} blocked rays)!")
    print("  [RAYCAST PASS] 27/27 rays (9/9 @ f=540, 620, 762) 100% UNOBSTRUCTED!", flush=True)


def _run_dry_run_audit(built: dict[str, Any]) -> None:
    """Print character & Glock material slots, torso vs anatomy bounds, arm clearance & 9/9 raycast proof."""
    import studio_framing_qa as QA

    scene, actor, gun = built["scene"], built["actor"], built["gun"]
    print("\n=== [DRY-RUN AUDIT] GLOCK & CHARACTER MESHES + MATERIAL SLOTS ===", flush=True)
    for obj in [gun["frame"], gun["slide"], gun["engraving"]] + list(actor["meshes"]):
        if obj is None or not hasattr(obj.data, "materials"):
            continue
        nv = len(obj.data.vertices) if obj.type == "MESH" else 0
        print(f"  OBJ: {obj.name!r} ({obj.type}, verts={nv})", flush=True)
        for i, sl in enumerate(obj.material_slots):
            m = sl.material
            texs = [n.image.name for n in (m.node_tree.nodes if (m and m.node_tree) else []) if n.type == "TEX_IMAGE" and n.image]
            print(f"    slot[{i}]={m.name if m else None} tex={texs}", flush=True)

    for o in [c for r in (actor["lung_root"], actor["heart_root"]) for c in r.children_recursive]:
        for md in o.modifiers:
            if md.type == "SUBSURF":
                md.levels = 0  # Dry-run viewport speed only (render_levels=2 untouched & asserted!)
    deps = bpy.context.evaluated_depsgraph_get()
    suit_obj = next((o for o in actor["meshes"] if "suit" in o.name.lower()), None)
    arm = actor["armature"]
    print("\n=== [DRY-RUN AUDIT] TORSO vs ANATOMY WORLD BOUNDS & ARM CLEARANCE ===", flush=True)
    for f in (262, 370, 540, 620, 762, 910):
        scene.frame_set(f)
        deps.update()
        pose = C.camera_pose_at(float(f))
        loc, tgt, lens, roll = pose["loc"], pose["tgt"], pose["lens"], pose["roll_deg"]
        arm_str = ""
        for bn in ("shoulder.L", "upper_arm_fk.L", "forearm_fk.L"):
            pb = arm.pose.bones.get(bn)
            if pb is not None:
                wt = arm.matrix_world @ pb.tail
                nx, ny, nd = QA.project_world_to_ndc(tuple(wt), loc, tgt, lens, roll, sensor_h_mm=36.0, sensor_w_mm=20.25)
                arm_str += f" {bn}.tail=NDC({nx:+.2f},{ny:+.2f},d={nd:.2f})"
        print(f"  f={f:3d} camX={loc[0]:+.3f} camY={loc[1]:+.3f} lens={lens:.1f} |{arm_str}", flush=True)
        if f in (540, 910):
            tb = _eval_bounds(deps, [suit_obj], z_range=(1.24, 1.50), torso_only_x_max=0.33)
            rb = _eval_bounds(deps, [actor.get("ribcage")])
            lb = _eval_bounds(deps, [o for o in actor["lung_root"].children_recursive if o.type == "MESH" and not o.hide_render])
            hb = _eval_bounds(deps, [o for o in actor["heart_root"].children_recursive if o.type == "MESH"])
            pt = actor.get("pulmonary_trees")
            pb_b = _eval_bounds(deps, pt if isinstance(pt, list) else [pt])
            vb = _eval_bounds(deps, actor.get("vascular_vessels", []))
            for label, b in (("torso_jacket", tb), ("ribcage", rb), ("lungs", lb), ("heart", hb), ("pulm_trees", pb_b), ("snap_vessels", vb)):
                fmt = f"X=[{b[0]:+.3f},{b[1]:+.3f}] Y=[{b[2]:+.3f},{b[3]:+.3f}] Z=[{b[4]:+.3f},{b[5]:+.3f}]" if b else "None"
                print(f"    [{f}] {label:13s}: {fmt}", flush=True)
    _verify_bullet_9ray_clearance(scene, deps, built)
    _verify_round7_assertions(scene, deps, built)


def _verify_round7_assertions(scene: Any, deps: Any, built: dict[str, Any]) -> None:
    """Assert ALL Round-7 visual/geometric/shader invariants cleanly in --dry-run."""
    import studio_framing_qa as QA

    bg_signs = [o.name for o in bpy.data.objects if "wall_stencil" in o.name.lower() or "range-06" in o.name.lower()]
    assert not bg_signs, f"Background wall sign still present: {bg_signs}"
    bad_hair = [o.name for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and any(k in o.name.lower() for k in ("afro", "hair", "dread", "wig"))]
    assert not bad_hair, f"Banana-peel hair mesh still visible: {bad_hair}"
    ebs = [bpy.data.objects.get(n) for n in ("Actor_Eyebrow_L", "Actor_Eyebrow_R")]
    assert all(e is not None and not e.hide_render and e.parent_type == "BONE" and e.parent_bone == "DEF-spine.006" for e in ebs), f"2 fitted eyebrows missing: {ebs}"
    comb_rods = [o.name for o in bpy.data.objects if o.name.startswith("VFX_Vascular_")]
    assert not comb_rods, f"Picket-fence comb rods still present: {comb_rods}"
    soap = [o.name for o in bpy.data.objects if any(k in o.name for k in ("Cavity_Bubble", "Micro_Bubble", "Energy_Shock_Ring", "Impact_Dust"))]
    assert not soap, f"Deleted soap bubbles / white shock rings / dust discs still present: {soap}"
    clav = bpy.data.objects.get("Actor_XRay_Clavicles")
    assert clav is not None and clav.type == "MESH" and len(clav.data.vertices) > 100, "Actor_XRay_Clavicles missing"
    m_lc = bpy.data.materials.get("Mat_HP_Lead_Core")
    bs_lc = next((n for n in m_lc.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (m_lc and m_lc.node_tree) else None
    lead_met = float(bs_lc.inputs["Metallic"].default_value) if bs_lc is not None else 0.0
    assert lead_met >= 0.85, f"Mat_HP_Lead_Core Metallic={lead_met:.2f} < 0.85"
    for mname in ("Mat_HP_XRay_Lung_Front", "Mat_HP_XRay_Lung_Rear", "Mat_HP_XRay_Heart"):
        mm = bpy.data.materials.get(mname)
        bs = next((n for n in mm.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if (mm and mm.node_tree) else None
        assert bs is not None and bs.inputs["Transmission Weight"].default_value == 0.0, f"{mname} Transmission != 0.0"
    actor = built["actor"]
    org_meshes = [o for r in (actor["lung_root"], actor["heart_root"]) for o in r.children_recursive if o.type == "MESH"]
    min_sub = min((max((m.render_levels for m in o.modifiers if m.type == "SUBSURF"), default=0) for o in org_meshes), default=0)
    assert org_meshes and min_sub >= 2, f"Organ SUBSURF render_levels={min_sub} < 2"
    m_mach = bpy.data.materials.get("Mat_HP_Mach_Wake")
    assert sum(1 for n in m_mach.node_tree.nodes if n.type == "BSDF_PRINCIPLED") == 0, "Mat_HP_Mach_Wake has Principled BSDF"
    scene.frame_set(15); deps.update()
    muzzle_em = bpy.data.materials.get("Mat_HP_Muzzle_Flash").node_tree.nodes.get("MuzzleStrength").outputs[0].default_value
    assert muzzle_em <= 11.0, f"MuzzleStrength peak={muzzle_em:.2f} > 11.0"
    for fv in (370, 540):
        scene.frame_set(fv); deps.update()
        rb = _eval_bounds(deps, [actor.get("ribcage"), actor.get("ribcage_front")])
        vb = _eval_bounds(deps, list(actor.get("pulmonary_trees", [])) + list(actor.get("vascular_vessels", [])))
        assert rb and vb and vb[0] >= rb[0] - 0.004 and vb[1] <= rb[1] + 0.004 and vb[4] >= rb[4] - 0.004 and vb[5] <= rb[5] + 0.004, f"f={fv} vessels outside ribcage: ves={vb} rib={rb}"
    print(f"  [R7 PASS] bg_sign_objects=0 | eyebrow_objects=2 | comb_rods=0 | lead_core_metallic={lead_met:.2f}>=0.85 | clavicles=1 | organ_subsurf={min_sub}>=2", flush=True)
    hero_hp_b4_audit.audit_beat4_dry_run(scene, deps, built)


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
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/hollowpoint_frames")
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
        _run_dry_run_audit(built)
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
