# 06 — V2 Super-Upgrade Reference: Rig/IK, VFX/Dispersion, Macro-DoF QA, Audio DSP, Blender 5.3 Guardrails & 1-Second Scaffolder

Copy-pasteable engineering manual covering the V2 shared studio modules (`src/studio_rig_ik.py`, `src/studio_vfx.py`, `src/studio_framing_qa.py`, `src/studio_audio_dsp.py`, `src/studio_modal.py`, `src/studio_animation.py`) and `skills/blender-cinema-animation/scripts/init_episode.py`.

---

## 1. Character Rigging, Analytical 2-Bone IK, Wardrobe, Facial Presets & COM Tumble (`src/studio_rig_ik.py`)

Pure-Python importable (zero top-level `bpy` / `mathutils`). Handles headless Rigify FK switching, MPFB2 wardrobe anti-clipping, `< 1.5 mm` world-space 2-bone IK without IK constraints, anatomically clamped facial presets, converged gaze, and true-COM rigid-body tumbles.

### A. Headless Rigify FK Switch & MPFB2 Wardrobe Hygiene

```python
from studio_rig_ik import force_rigify_fk_arms, apply_underclothes_shrink, cinch_shirt_cuffs

# 1. Headless Rigify: forces IK_FK=1.0, strips arm constraint drivers, mutes _ik, enables _fk
n_fixed = force_rigify_fk_arms(rigify_arm)

# 2. MPFB2 body skin shrink BEFORE ARMATURE (excludes wrist/hand/finger/neck/head/foot)
shrink_mod = apply_underclothes_shrink(body_mesh_obj, strength=-0.011, mod_name="UnderClothes_Shrink")

# 3. Taper flared sleeve cuffs radially inward around both world wrist centers
n_moved = cinch_shirt_cuffs(
    shirt_obj,
    wrist_world_pts=[wrist_l_world, wrist_r_world],
    radius_m=0.075,
    cinch_factor=0.76,
)
```

### B. Analytical Closed-Loop 2-Bone IK (`< 1.5 mm` World Error, Zero IK Constraints)

```python
from studio_rig_ik import solve_two_bone_ik_world

prev_quats = {}
for f in range(1, 301, 2):
    err_m = solve_two_bone_ik_world(
        rig=actor_rig,
        upper_name="upperarm01.R",
        lower_name="lowerarm01.R",
        end_name="wrist.R",
        target_world=handle_grip_world_at(f),
        pole_world=elbow_pole_world_at(f),
        twist_names=("upperarm02.R", "lowerarm02.R"),  # reset twist bones cleanly
        prev_quats=prev_quats,                         # quaternion hemisphere continuity
        frame=f,
    )
    assert err_m < 0.0015, f"f={f}: IK residual {err_m*1000:.2f}mm >= 1.5mm"
```

### C. Calibrated Facial Presets & `0.7°` Converged Gaze

| Preset (`CALIBRATED_FACE_PRESETS`) | `jaw_deg` | Key Anatomical Feature |
| :--- | :--- | :--- |
| `shock_gasp` | `6.5°` (`<= 6.5°`) | Wide pulled corners (`+7.2 mm`), lifted brows (`+6.5 mm`), wide lids (`-8.5°`) — **ZERO pursed "O"!** |
| `sneeze_scrunch` | `1.8°` | Tight `0.92` squint, brow pinch (`-5.5 mm`), cheek lift (`+5.0 mm`) |
| `pain_wince` | `2.4°` | `0.75` squint, brow pinch (`-4.5 mm`), tense corner pull (`+4.8 mm`) |
| `smirk` | `0.8°` | Asymmetric left brow (`+6.0 mm`) + left corner (`+6.8 mm`) + cheek (`+3.2 mm`) |
| `wink` | `0.8°` | Left upper-lid drop (`-11.5 mm`), lower-lid lift (`+5.5 mm`), opposite right brow lift |

```python
from studio_rig_ik import CALIBRATED_FACE_PRESETS, apply_calibrated_face_preset, solve_world_gaze_angles

# Apply preset on MPFB2 ("mpfb2") or Rigify ("rigify") with automatic jaw_calm safety
apply_calibrated_face_preset(actor_rig, "shock_gasp", intensity=1.0, frame=900, rig_type="mpfb2")

# Pure-Python world gaze with 0.7° binocular inward convergence (MPFB2 rest faces -Y)
gaze = solve_world_gaze_angles(
    eye_world=actor_eyes_world_at(f),
    target_world=hero_target_at(f),
    head_fwd_xy=(0.0, -1.0),
    max_yaw_deg=18.0,
    max_pitch_deg=14.0,
    converge_deg=0.7,
)
# -> {"yaw_deg": ..., "pitch_deg": ..., "left_yaw_deg": yaw-0.7, "right_yaw_deg": yaw+0.7}
```

### D. True-COM Ballistic Tumble (`loc = p_com - R @ com_local`)

Eliminates eccentric wobble when spinning asymmetric props (weapons, helmets, tools, fragments) whose object origin does not coincide with their center of mass:

```python
from studio_rig_ik import animate_com_ballistic_tumble

animate_com_ballistic_tumble(
    obj=debris_obj,
    com_local=(0.0, 0.045, -0.012),          # local-space COM offset from origin
    pos_fn=lambda f: com_parabola_at(f),     # world COM trajectory
    rot_euler_fn=lambda f: (0.12 * f, 0.05 * f, 0.08 * f),  # XYZ radians (auto-unwrapped)
    frames=range(600, 780, 2),
    interp="LINEAR",
)
```

---

## 2. VFX, Modulo Tiles, Shape-Key Deformers, Cutaways, Dispersion & GeoNodes (`src/studio_vfx.py`)

### A. Zero-Smear Modulo-Scroll Environment Tiling

`animate_modulo_scroll_tiles` inserts `CONSTANT` interpolation **ONLY on wrap pre-frames (`f - 1`)** and `LINEAR` everywhere else via `studio_animation.iter_action_fcurves`, completely eliminating Cycles backward motion-blur streaks on infinite roads, clouds, walls, or conveyors:

```python
from studio_vfx import animate_modulo_scroll_tiles

n_wraps = animate_modulo_scroll_tiles(
    tiles=road_tile_objs,
    axis_idx=0,            # 0=X, 1=Y, 2=Z
    loop_span_m=48.0,      # total repeating span
    speed_m_per_f=-0.28,   # m/frame
    frame_start=1,
    frame_end=1800,
)
```

### B. Dual-Path Tube, Wave Superposition & Razor-Straight Optical Rays

```python
from studio_vfx import (
    build_dual_path_shapekey_tube,
    build_wave_superposition_mesh,
    build_straight_optical_ray,
    animate_ray_endpoints,
)

# 1. Single-topology lofted tube (sutures, cables, ropes) with 'Tight' shape key (0 -> 1)
suture = build_dual_path_shapekey_tube("Suture_01", pts_open, pts_closed, radius_m=0.0016, segs=10, mat=mat_thread)
suture.data.shape_keys.key_blocks["Tight"].value = 1.0

# 2. Exact destructive interference: Wave_Incident (+A sin) + Wave_Cancel (-A sin) -> +1 + (-1) = 0
wave = build_wave_superposition_mesh("ANC_Wave", length_m=0.60, width_m=0.05, segs=96, amp_m=0.024, freq_cycles=4.0, mat=mat_wave)
wave.data.shape_keys.key_blocks["Wave_Incident"].value = 1.0
wave.data.shape_keys.key_blocks["Wave_Cancel"].value = 1.0  # cancels to exact flat 0.0!

# 3. Open-ended unit-Z optical ray cylinder (visible_shadow=False) with quaternion-continuous endpoints
ray = build_straight_optical_ray("Laser_Ray", p0, p1, radius_m=0.0018, mat=mat_laser)
animate_ray_endpoints(ray, start_fn=emitter_at, end_fn=hit_pt_at, frames=range(301, 601, 2), interp="LINEAR")
```

### C. Spatial Sphere X-Ray, Axial Shockwave & Blender 5.3 Native TIR Dispersion Glass

```python
from studio_vfx import inject_spatial_xray, build_axial_shockwave_mat, build_tir_dispersion_glass_mat

# 1. Non-destructive sphere-masked hollow Fresnel X-ray (keyframe XRayRadius / XRayEnable Value nodes)
patched_mats = inject_spatial_xray(hero_obj, mask_empty=xray_empty, radius_m=0.14, feather_m=0.025, rim_color=(0.14, 0.85, 1.0), rim_strength=1.8)

# 2. Local-space axial shockwave heatmap (keyframe WavePos / WaveWidth; emission capped <= 1.95)
shock_mat = build_axial_shockwave_mat("Mat_Shockwave", local_root=root_hero, axis="Z", peak_emission=1.85)

# 3. Blender 5.3 native Principled BSDF `Dispersion` glass + Is Shadow Ray transparent bypass
prism_mat = build_tir_dispersion_glass_mat("Mat_Fiber_Glass", ior=1.46, dispersion=0.06, roughness=0.025)
```

### D. 2D Planform Panel Seams (`Z * 0.0`) Trick (Zero Topographic Contour Rings)

On curved 3D wings, aircraft fuselages, helmets, or vehicle hoods, feeding 3D `TexCoord.Object` directly into Voronoi/Brick panel-seam shaders creates ugly topographic elevation rings wherever surface Z varies. Flatten `Z` to `0.0` in local object space first:

```python
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = local_root
flat_2d = nt.nodes.new("ShaderNodeVectorMath")
flat_2d.operation = "MULTIPLY"
flat_2d.inputs[1].default_value = (1.0, 1.0, 0.0)  # project onto 2D XY planform!
nt.links.new(tc.outputs["Object"], flat_2d.inputs[0])
# Feed flat_2d.outputs["Vector"] into Brick/Voronoi panel seam texture -> Bump
```

### E. Geometry Nodes Simulation Zones (Procedural Swarming / Jiggle / Trails)

For procedural particle swarms, acoustic jiggle, or aerodynamic trails without thousands of Python-keyed objects, build a headless `GeometryNodeTree` containing a paired `GeometryNodeSimulationInput` -> `GeometryNodeSimulationOutput` zone:

```python
mod = host_obj.modifiers.new("GN_SwarmSim", "NODES")
ng = bpy.data.node_groups.new("SwarmSimTree", "GeometryNodeTree")
mod.node_group = ng
ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

g_in, g_out = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
sim_in = ng.nodes.new("GeometryNodeSimulationInput")
sim_out = ng.nodes.new("GeometryNodeSimulationOutput")
sim_in.pair_with_output(sim_out)  # mandatory pairing in Blender 5.x!

set_pos = ng.nodes.new("GeometryNodeSetPosition")
noise = ng.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.5
scale_v = ng.nodes.new("ShaderNodeVectorMath"); scale_v.operation = "SCALE"; scale_v.inputs["Scale"].default_value = 0.008
ng.links.new(g_in.outputs["Geometry"], sim_in.inputs["Geometry"])
ng.links.new(sim_in.outputs["Geometry"], set_pos.inputs["Geometry"])
ng.links.new(noise.outputs["Color"], scale_v.inputs[0])
ng.links.new(scale_v.outputs["Vector"], set_pos.inputs["Offset"])
ng.links.new(set_pos.outputs["Geometry"], sim_out.inputs["Geometry"])
ng.links.new(sim_out.outputs["Geometry"], g_out.inputs["Geometry"])
```

---

## 3. Optical Macro-DoF Slab QA & Audio DSP Safety (`src/studio_framing_qa.py`, `src/studio_audio_dsp.py`)

### A. Universal 9:16 Framing, 8-Corner AABB, Ray Clearance & Thin-Lens Macro-DoF (`src/studio_framing_qa.py`)

Catches blurry close-ups mathematically BEFORE spending GPU budget (e.g., `85 mm f/2.0 @ 0.40 m` only has a `~4 mm` sharp slab!):

```python
from studio_framing_qa import compute_dof_slab_m, audit_macro_dof_sharpness, run_contract_framing_qa

near_m, far_m, dof_m = compute_dof_slab_m(focus_dist_m=0.45, lens_mm=85.0, fstop=2.0, coc_mm=0.030)
dof = audit_macro_dof_sharpness(focus_dist_m=0.45, lens_mm=85.0, fstop=2.0, hero_depth_span_m=0.025)
# -> {"passed": False, "dof_m": 0.0046, "coverage": 0.18, "recommended_fstop": 8.0, ...}

# Drop-in contract sweep (checks loop < 1e-6, 180° axis, subtitle floor -0.52, 8-corner AABB, Macro-DoF)
report = run_contract_framing_qa(contract_mod, subshot_aabbs=contract_mod.SUBSHOT_AABBS, max_cam_y=-0.05, step=5)
assert report["passed"], report["hard_issues"]
```

### B. Zero-NaN DSP Mixing & Voice Manifest Audit (`src/studio_audio_dsp.py`)

```python
from studio_audio_dsp import safe_pow, mix_into_buffer, audit_voice_manifest_overlaps

env = safe_pow(raw_envelope, 0.65)              # clamps < 0.0 -> 0.0 before ** (zero NaNs!)
mix_into_buffer(master_stereo, foley_mono, start_idx=int(ev_f / 60 * 48000), gain=0.85)  # safe clip + stereo broadcast

qa = audit_voice_manifest_overlaps(
    manifest_path="audio/output/voice_manifest.json",
    ev_dict=C.EV,
    fps=60,
    min_gap_ms=40.0,
    max_atempo=1.12,
    max_ev_drift_frames=1,
)
assert qa["passed"], qa["issues"]
```

---

## 4. Blender 5.3 Official Slotted Actions, Crash Guardrails & V6.4 Turbo Modal

### A. Official Slot-Scoped Channelbag API (Blender 5.3)

Always scope F-curve reads to the datablock's `action_slot` when multiple IDs share an Action — `studio_animation.iter_action_fcurves(ad.action, ad.action_slot)` wraps this with automatic 4.x fallback:

```python
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from studio_animation import iter_action_fcurves

bag = action_get_channelbag_for_slot(ad.action, ad.action_slot)
fcurves = list(bag.fcurves) if bag is not None else []
# Or simply:
fcurves = iter_action_fcurves(ad.action, getattr(ad, "action_slot", None))
```

### B. 3 Silent Blender 5.3 / Python Crash Guardrails

1. **NO `mesh.vertices[::n]` stepped slices**: Blender RNA `bpy_prop_collection` does NOT support stepped slicing (`[::2]`). Use `for i in range(0, len(mesh.vertices), step): v = mesh.vertices[i]` or `foreach_get("co", buf)`.
2. **Re-query faces AFTER `bmesh.ops.bevel`**: Beveling destroys/replaces topology and invalidates previously cached `BMFace` lists. Always call `bm.faces.ensure_lookup_table()` and iterate `bm.faces` (or `res["faces"]`) *after* `bmesh.ops.bevel(...)`.
3. **Clamp before fractional `**`**: Tiny floating-point underflows (`-1e-16 ** 0.5`) yield complex numbers in Python or `NaN` in NumPy, silently poisoning audio buffers and easing curves. Always write `max(0.0, x) ** p` or `studio_audio_dsp.safe_pow(x, p)`.

### C. V6.4 Turbo Modal Cloud Helpers (`src/studio_modal.py`)

Eliminate heavy-frame straggler workers (`interleave_frames`) and guarantee `OPTIX` + GPU `OIDN` + `/mnt/studio_cache/cc0` across all workers:

```python
from studio_modal import TURBO_GPU_POOL, QA_GPU_POOL, BATCH_SCALEDOWN_S, SHARED_STUDIO_MODULES, interleave_frames, get_optix_worker_env, get_volume_mounts

# TURBO_GPU_POOL    -> ["RTX-PRO-6000", "L40S"] (4th/3rd-gen RT Cores; ~7–14 min 1800f Native 4K)
# QA_GPU_POOL       -> ["L40S", "L4"]           (fast cheap QA/Draft; NEVER non-RT A100/H100/B200!)
# BATCH_SCALEDOWN_S -> 15                       (prevents $2.80+ idle GPU burn after batch completion)
chunks = interleave_frames(list(range(1, 1801)), n_workers=10)   # round-robin stripe [f0::10], [f1::10], ...
env = get_optix_worker_env("/mnt/studio_cache/cc0")              # CYCLES_BACKEND=OPTIX, OIDN_GPU=1, STUDIO_CC0_CACHE
```

---

## 5. 1-Second Modular Episode Scaffolder (`scripts/init_episode.py`)

Generate a complete, audit-passing V17 episode (`PRODUCTION_CONTRACT.md`, `*_contract.py`, `cinema_camera.py`, `verify_framing.py`, `build_*_scene.py` — every file `<= 140` lines, exact `< 1e-9` loop closure, all 8 mandatory render CLI flags) in `< 1 s`:

```bash
# 1. Dry-run preview (writes nothing)
python3 skills/blender-cinema-animation/scripts/init_episode.py my-new-short --mode B --dry-run

# 2. Scaffold into episodes/my-new-short/ (refuses overwrite unless --force is passed)
python3 skills/blender-cinema-animation/scripts/init_episode.py my-new-short --mode B --out-root episodes

# 3. Verify 100% PASS out of the box (0 GPU cost, < 3 s)
python3 skills/blender-cinema-animation/scripts/audit_animation_scene.py episodes/my-new-short/src
python3 episodes/my-new-short/src/verify_framing.py
python3 skills/blender-cinema-animation/scripts/contract_playblast.py episodes/my-new-short/src/my_new_short_contract.py --out /tmp/previz.mp4
```
