---
name: blender-cinema-animation
description: Production Blender 5.3 3D animation, motion craft, character acting, 9:16 cinema camera choreography, baked Bullet/Cloth/Voronoi physics, cutaways, local-space VFX, lighting, and scene assembly playbook for AGENTS.md viral science & action shorts. Invoke before writing any Blender animation, motion curve, character rig, camera rig, physics/cutaway, or scene build script.
---

# Blender Cinema Animation Skill (V17.2 / Blender 5.3 Standard)

Master execution manual and reusable Python animation toolkit paired with `AGENTS.md` for creating studio-grade, non-robotic 3D animations (`2160×3840 @ 60 fps`, `1800` frames / `30.0s`, 9:16 vertical, Cycles AgX).

---

## 1. When to Load Which Bundled Reference (`get_skill_resources`)

Pull only the domain reference(s) needed for your current subagent task:

| Domain / Task | Bundled Resource (`get_skill_resources`) | Shared Repo Modules / Scripts |
|---|---|---|
| **Motions, Easing, MPFB2/Rigify Rigs & Facial Acting** | `references/01_motions_and_character_acting.md` | `src/studio_animation.py`, `src/studio_rig_ik.py`, `src/mpfb_characters.py` |
| **9:16 Camera Actions, Cuts, DoF, Shake & Framing QA** | `references/02_camera_actions_and_framing.md` | `src/studio_animation.py`, `src/studio_camera_presets.py`, `src/studio_framing_qa.py` |
| **Prop Handoffs, Baked Physics, Cutaways & VFX** | `references/03_actions_physics_and_vfx.md` | `src/studio_physics.py`, `src/studio_vfx.py`, `src/studio_animation.py` |
| **Scene Assembly, 9-Source Assets, Lighting & 5.3 Traps** | `references/04_scenes_lighting_and_blender53.md` | `src/cc0_assets.py`, `src/studio_compositor.py`, `src/studio_modal.py`, `src/qa_strip.py` |
| **CMU Mocap, WAV Lip-Sync, Shot Presets & Playblast** | `references/05_mocap_lipsync_presets_playblast.md` | `src/studio_mocap_lipsync.py`, `src/studio_camera_presets.py`, `scripts/contract_playblast.py` |
| **V2 Rig/IK, VFX, Optical Macro-DoF, Audio DSP & 5.3** | `references/06_v2_rig_ik_vfx_dof_blender53.md` | `src/studio_rig_ik.py`, `src/studio_vfx.py`, `src/studio_framing_qa.py`, `src/studio_audio_dsp.py`, `scripts/init_episode.py` |

### Bundled Executable Scripts (`scripts/`)
1. `scripts/init_episode.py <slug> [--mode A|B|C|D]` — 1-second V17 modular episode scaffolder (`<= 140` lines/file, passes `audit_animation_scene.py` & `verify_framing.py` out of the box).
2. `scripts/audit_animation_scene.py <episode_src_dir>` — Zero-`bpy` pre-render linter checking `<= 350` lines/file, AST syntax, all Blender 5.3 breaking traps (incl. `vertices[::n]`, post-bevel faces, unclamped `sin**frac`, `OPTIX`/`OIDN_GPU`), blocked domains, camera `CONSTANT` cut hygiene, motion blur, and jaw caps.
3. `scripts/contract_playblast.py <contract.py> [--out /tmp/playblast.mp4]` — Zero-GPU `< 3s` CPU 9:16 wireframe + HUD motion preview MP4 with safe-zone guides, `EV` flashes, cut markers, AND `audit_camera_motion_continuity` telemetry.
4. `scripts/motion_curves_ref.py` — Pure-Python self-test & ASCII reference for `src/studio_animation.py` Disney curves.

---

## 2. Shared Animation & QA Engine Quick Reference (`src/`, ALL `<= 350` Lines & Zero-`bpy` Importable)

- **`src/studio_animation.py`**: Disney curves (`ease_anticipation_overshoot`, `damped_spring_step`, `recoil_impulse`, `kinetic_chain_phase`, `parabolic_arc_point`), slot-aware Blender 5.3 `iter_action_fcurves(action, slot)` (`action_get_channelbag_for_slot` fast path), `set_fcurve_interp`, `keyframe_visibility`, `apply_quat_pose_continuous`, `bake_camera_track`, `impact_shake_offset`, `animate_world_handoff`, `animate_highlight_pulse`.
- **`src/studio_camera_presets.py`**: 7 `@zackdfilms` 9:16 presets (`shot_macro_push_in`, `shot_bullet_ride`, `shot_ots_55_occluded`, `shot_worms_eye_rise`, `shot_cutaway_orbit`, `shot_fpv_three_tier`, `shot_whip_pan_loop`) + `audit_camera_motion_continuity`.
- **`src/studio_mocap_lipsync.py`**: 15-action `CMU_MOCAP_CATALOG` + `search_cmu_mocap`, headless `retarget_cmu_fbx_to_rig` (NLA `REPLACE` base strip), and zero-dependency WAV 60fps `extract_lipsync_envelope` + `apply_lipsync_to_rig`.
- **`src/studio_rig_ik.py`**: `force_rigify_fk_arms` (kills headless `--background` T-pose freeze), `apply_underclothes_shrink` (`-0.011` before `ARMATURE`), `cinch_shirt_cuffs`, closed-loop analytical `solve_two_bone_ik_world` (`< 1.5 mm`), `CALIBRATED_FACE_PRESETS` (`shock_gasp` `jaw<=6.5°` anti-pursed-O, `sneeze_scrunch`, `pain_wince`, `smirk`, `wink`), `solve_world_gaze_angles` (`0.7°` convergence), `animate_com_ballistic_tumble`.
- **`src/studio_vfx.py`**: `animate_modulo_scroll_tiles` (`CONSTANT` ONLY on wrap frame `f-1`), `build_dual_path_shapekey_tube`, `build_wave_superposition_mesh` (`+1 + (-1) = 0`), `build_straight_optical_ray` + `animate_ray_endpoints`, `inject_spatial_xray`, `build_axial_shockwave_mat`, `build_tir_dispersion_glass_mat` (Blender 5.3 native `Dispersion`).
- **`src/studio_framing_qa.py`**: Universal `project_world_to_ndc`, optical thin-lens `compute_dof_slab_m` & `audit_macro_dof_sharpness` (catches soft macro `f/2.0` before Modal!), `check_aabb_8corners`, `check_ray_clearance_y`, `run_contract_framing_qa`.
- **`src/studio_audio_dsp.py`**: `safe_pow` (zero `NaN` on negative epsilon), `mix_into_buffer` (auto-clipping), `audit_voice_manifest_overlaps` (catches VO overlaps, over-sped `atempo`, and `EV` frame drift).
- **`src/studio_modal.py`**: V6.4 Turbo constants & helpers (`TURBO_GPU_POOL`, `SHARED_STUDIO_MODULES`, `interleave_frames`, `get_optix_worker_env`).

---

## 3. Standard 5-Step Production Animation Workflow

1. **Scaffold & Lock Contract**: Run `scripts/init_episode.py <slug> --mode A|B|C|D`, then lock `BEATS`, `SUBSHOTS`, `HARD_CUT_PRE_FRAMES`, `EV` (`±1f` synced to audio), `+40m` multi-stage isolation, `camera_pose_at(f)`, and exact loop closure (`f=1 == f=TOTAL_FRAMES`).
2. **Instant Motion Pre-Viz (`< 3s`, Zero GPU)**:
   ```bash
   python3 skills/blender-cinema-animation/scripts/contract_playblast.py episodes/<ep>/src/<slug>_contract.py --out /tmp/previz.mp4
   ```
3. **3-Pass Animation Build (Modular `<= 350` lines/file)**:
   - **Pass 1 (Blocking)**: Real assets (`cc0_assets.py`), `EV` milestones, `-Y` facing & `force_rigify_fk_arms()`, `apply_underclothes_shrink()`, `studio_physics.bake_all_simulations()`.
   - **Pass 2 (Spline & Camera)**: `ease_anticipation_overshoot` / `damped_spring_step` / `recoil_impulse` / `solve_two_bone_ik_world`; `bake_camera_track` with `collect_adaptive_keyframes` + `CONSTANT` cuts + 6-blade DoF + `use_motion_blur=True`.
   - **Pass 3 (Micro-Life & VFX)**: CMU mocap base + additive breathing (`0.25–0.5 Hz`), asymmetric blinks (`55ms/100ms`), `4–6f` lead saccades (`0.7°` convergence), WAV lip-sync (`apply_lipsync_to_rig`), `CALIBRATED_FACE_PRESETS`, `impact_shake_offset`, and `studio_vfx` cutaways/rays/waves.
4. **Automated Pre-Render Audit Gate (MANDATORY before Modal GPU)**:
   ```bash
   python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/<ep>/src
   python3 episodes/<ep>/src/verify_framing.py
   ```
5. **Visual Cycles QA (`--qa-frames` + `--qa-strip`)**: Render 60-frame `0.5s` contact sheet (`>= 724×1286, samples >= 16`), verify `qa_telemetry.json` (`passed=True`), inspect with `view_file`, then ship Native 4K (`--scale 200`).

---

## 4. Non-Negotiable Blender 5.3 Rules (Zero-Tolerance Checklist)

- **Compositor**: ALWAYS `scene.compositing_node_group` + `NodeGroupOutput` + `compositor_device = "CPU"` (NEVER `scene.node_tree` / `.glare_type`).
- **Slotted Actions**: ALWAYS `studio_animation.iter_action_fcurves(action, slot)` (`action_get_channelbag_for_slot` fast path — NEVER bare `action.fcurves`).
- **`ShaderNodeMix`**: ALWAYS index `inputs[2],[3]` (FLOAT) or `inputs[6],[7]` → `outputs[2]` (RGBA).
- **BMesh & Mesh Collections**: ALWAYS `mesh.materials.append(...)` BEFORE `bm.to_mesh(mesh)`; NEVER stepped-slice `mesh.vertices[::n]` (crashes 5.3); re-query faces after `bmesh.ops.bevel`; clamp before fractional `**` (`safe_pow`).
- **Local-Space & Shadows**: ALWAYS `TexCoord(object=local_root).Object`; `LightPath.Is Shadow Ray -> Transparent BSDF` on glass/FX; `cycles.transparent_max_bounces >= 18`; `eb.use_connect = False` in `EDIT` mode.
- **Line Cap**: EVERY episode `.py` / `.md` file MUST be `<= 350` lines.
