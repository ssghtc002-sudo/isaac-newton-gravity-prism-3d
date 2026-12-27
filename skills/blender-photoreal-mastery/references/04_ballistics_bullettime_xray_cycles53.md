# Reference 04 — Ballistics, Matrix Bullet-Time, Seamless X-Ray, Cycles 5.3 OptiX & Camera Optics

Synthesized from live Blender 5.3 Cycles OptiX audits of `src/studio_physics.py`, `src/studio_vfx.py`, `src/studio_v4_cinema.py`, `src/studio_bullet_cinema.py`, `scripts/run_720p_aws_fast.py`, and `src/sm_turbo_4k.py`.

---

## 1. Zero-Pop Ballistic Destruction & Radial Fracture Physics

### Eliminating the 1-Frame "Intact -> Shattered" CG Pop
1. **3-Stage Impact Shape-Key Pre-Deformation**:
   - Before fracture activation at impact frame `f_hit`, morph the intact hero surface continuously across 3 physical stages:
     - **`SK_ElasticDent`** (`f_hit - 4 .. f_hit - 1`): Local radial inward dimple + subtle Poisson ring bulge around bullet nose.
     - **`SK_PlasticCrater`** (`f_hit - 1 .. f_hit`): Sharp lip extrusion + material thinning at impact diameter.
     - **`SK_ExitPetal`** (`f_hit .. f_hit + 3`): Rear petaling / shear tear opening seamlessly as bullet exits.
2. **Deformed-State Voronoi Bisect (Zero Pop Seam)**:
   - Call `scene.frame_set(f_hit - 1)` and evaluate the deformed mesh (`ob.evaluated_get(depsgraph).to_mesh()`) **BEFORE** running Voronoi fracture bisect so fracture shards inherit the exact pre-dented silhouette at `f_hit`!
3. **Radial Fracture Zoning + Stable Bullet RigidBody**:
   - Split impact target into: (a) **Dense inner active shard zone** (`0.994×` pre-shrunk along shard centroid normals to eliminate inter-shard initial explosion), and (b) **Outer passive intact shell**.
   - Physics stability lock: `rbw.use_split_impulse = True`, `rb.collision_margin = 0.0004`, `rbw.substeps_per_frame = 20`, `rbw.solver_iterations = 20`, **mass-scaled angular damping `0.14–0.65`** (tiny chips spin fast; heavy chunks tumble with weight), and `kinematic_until_frame = f_hit`.

---

## 2. Matrix Bullet-Time, Camera-Ray Mach Haze & Seamless In-Place X-Rays

1. **True `rbw.time_scale` Bullet-Time (NEVER `frame_map`)**:
   - Animate `scene.rigidbody_world.time_scale` smoothly (`1.0 -> 0.025` over `8f` into ultra-slow-mo orbit, hold `0.025`, ramp `0.025 -> 1.0` over `10f`).
   - Drive ALL procedural bullets, brass shells, liquid tendrils, smoke drift, and dust via one **unified monotonic simulation clock `t_sim(f) = integral(time_scale(u) / FPS)`** so rigid bodies, cloth, particles, and projectiles stay 100% phase-locked!
   - **Adaptive Motion Blur Shutter**: Keyframe `scene.render.motion_blur_shutter` from **`0.45–0.55`** during full-speed fire down to **`0.12`** during Bullet-Time freeze orbit (prevents blurry frozen droplets during fast camera sweep!).
2. **Camera-Ray-Only Mach Shock Cone / Heat Haze (`~3× Faster`, Zero Dark Shadow)**:
   - Replace opaque cloudy shock rings with pure **`ShaderNodeBsdfRefraction(IOR = 1.02–1.05, Roughness = 0.01–0.03)`** distorted by high-speed scrolled local-space `Noise` along the bullet axis.
   - Gate strictly to **Camera Rays ONLY**: `MixShader(Transparent BSDF, Refraction BSDF, Fac = LightPath.Is Camera Ray * edge_fresnel)` (`Shadow`, `Diffuse`, `Glossy`, and `Transmission` rays pass straight through at 0 cost and 0 dark casting!).
3. **AgX-Safe Muzzle Fire, Sparks & Plume Smoke**:
   - Domain-warped local-space multi-shell feathered emission (`abs(dot(N,I))^2.1 * warped_noise`, **`Blackbody = 0`**, `Emission = 6–14`, amber-gold ramp `(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`, `Is Shadow Ray -> Transparent`).
   - Never use `Voronoi(DISTANCE_TO_EDGE)` on fire/plasma; never spawn smooth plastic spheres as debris.
4. **Seamless In-Place Ghost-Slice & CNC Cutaway X-Ray**:
   - **Ghost-Slice Shader (Zero Geometry Pop)**: Animate an empty `XRay_SlicePlane` sliding smoothly into the hero prop; shader reads `TexCoord(object=XRay_SlicePlane).Object.Z` -> `smoothstep(-0.006, +0.006, z)` transitioning the front half smoothly into smoked Fresnel glass (`alpha <= 0.14`, `Backfacing` & `Shadow -> Transparent`) while the rear half stays solid + real dense interior (cotton, copper windings, paper stacks, cola bubbles, PCB traces).
   - **CNC Cross-Section Alternative**: Use live `EXACT` Boolean modifier (`use_hole_tolerant=True`) with matching interior wall cap material + beveled edge highlight.

---

## 3. Blender 5.3 Cycles OptiX Speed, Cleanliness & Anti-Boil Lock

### Exact V4 Pipeline Bugs to Fix (`scripts/run_720p_aws_fast.py`, `src/studio_v4_cinema.py`)
- `run_720p_aws_fast.py` omits `use_persistent_data = True` (losing `15–35%` render speed!), omits `use_animated_seed = True` (static fixed noise causes OIDN swimming!), omits `adaptive_min_samples`, `sample_clamp_indirect`, `denoising_quality = 'HIGH'`, and `volume_biased = True`.
- `n_workers = n_gpus * 2` + GPU OIDN risks 24GB L4 VRAM OOM on heavy V5 hair/subsurf/volume scenes → lock **`1 worker per GPU` + `use_persistent_data = True`**.
- `scale = 67%` renders `724×1286` then FFmpeg rescales to `720×1280` + applies `unsharp=0.35` (double-filter sharpening halo!).
- `studio_v4_cinema.py:274` `add_foreground_depth_frame` snaps `cam_obj.matrix_world` once instead of parenting; dust drift is non-periodic (breaks seamless loops).

### Exact V5 Cycles 5.3 OptiX Lock (Drop-In Settings)
```python
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.render.use_persistent_data = True       # +15-35% speed across multi-frame shards!
scene.cycles.use_animated_seed = True         # Kills static OIDN temporal pattern lock
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.015       # 0.012 for 4K hero
scene.cycles.adaptive_min_samples = max(8, spp // 4)
scene.cycles.use_light_tree = True            # Multi-practical speed & cleaner shadows
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
scene.cycles.denoising_quality = "HIGH"       # Mandatory in 5.3!
scene.cycles.denoising_use_gpu = True         # Defaults False in 5.3 CLI!
scene.cycles.blur_glossy = 0.75               # Kills specular fireflies cleanly
scene.cycles.sample_clamp_direct = 12.0       # Preserves muzzle/gold punch, kills NaN spikes
scene.cycles.sample_clamp_indirect = 8.0      # Clean bounce without dulling highlights
scene.cycles.volume_biased = True             # CRITICAL: 5.0+ defaults unbiased (slow!)
scene.cycles.volume_step_rate = 2.2
scene.cycles.volume_max_steps = 64
scene.cycles.volume_bounces = 0               # 0 for thin light-shaft boxes
scene.cycles.transparent_max_bounces = 28     # Prevents black hair/alpha/liquid cutouts
scene.cycles.transmission_bounces = 8
scene.cycles.glossy_bounces = 5
scene.cycles.pixel_filter_type = "BLACKMAN_HARRIS"
scene.cycles.filter_width = 1.30              # Crisp optical sampling, zero FFmpeg unsharp!
```
- **Native Resolution Rule**: Render native **`720×1280 @ 100%`** (for 720p30) or native **`2160×3840 @ 100%`** (for 4K60) — **ZERO FFmpeg post-rescale and ZERO `unsharp` filter!**
- *(Note on 5.3 hardware flags: `use_guiding` is CPU-only in 5.3; `DLSS 4.5` is viewport-only — stick to OptiX + GPU OIDN `HIGH`.)*

---

## 4. Cinema Optics: Diopter Rack-Focus, Loop-Periodic Handheld & Automated QA Gate

1. **Physical Diopter Rack-Focus**:
   - Real cinema lenses rack linearly in optical power `1 / d`, NOT raw meters (which surges fast near camera and crawls far away):
   - `u = smootherstep((f - f0) / (f1 - f0))` over `18–36f`
   - **`d(u) = 1.0 / ((1.0 - u) / d0 + u / d1)`**
   - Always drive 6-blade hexagonal bokeh (`aperture_blades = 6`, `aperture_ratio = 1.0–1.15` subtle anamorphic squeeze on hero wides).
2. **Loop-Periodic Handheld Camera Breathing**:
   - Layer organic micro-drift using **exact loop-periodic harmonics** (`k * 2*pi * (f - 1) / TOTAL_FRAMES` targeting `0.4–0.9 Hz`, `±1.5–4mm` translation, `±0.12–0.35°` roll/pitch).
   - Scale amplitude automatically by **`min(1.0, 50.0 / lens_mm)`** (never jitter a 105mm telephoto!) and gate amplitude to **`0.0`** on locked rear-3/4 Bullet-Cam chases & macro X-ray cutaways.
   - Make ambient dust mote drift loop-periodic (`sin/cos` integer cycles over `TOTAL_FRAMES`) so loop cuts match seamlessly.
3. **Foreground Depth Frame Fix**:
   - Parent any bokeh frame prop cleanly to `cam_obj` (or place real architectural foreground props in world space) — NEVER copy `cam_obj.matrix_world` on frame 1 only.
4. **Pre-Upload Automated Cinema QA Telemetry (`< 15s` post-render)**:
   - Verify across rendered frames: (a) `0` black/NaN/blank frames, (b) temporal luma boil delta `< 2.5%` on static holds, (c) focus plane sharpness on active hero ROI, (d) audio/muzzle-flash sync within `±1f`, (e) subtitle safe-zone lock (`Y = 1470–1540` @ 1080p) and `-14.0 ± 0.15 LUFS`.
