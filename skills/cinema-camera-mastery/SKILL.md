---
name: cinema-camera-mastery
description: Hollywood & viral 9:16 vertical cinematography craft for Blender 5.3.0. Covers portrait gate/sensor_fit=VERTICAL lock, lens psychology (24-135mm), zero-gap gunfire to 10f whip to locked rear-3/4 Bullet-Cam chase, 120-180 deg Matrix Bullet-Time sweeps (rbw.time_scale + adaptive shutter), -4.5 deg banked rewinds, physical diopter 1/d rack-focus, loop-periodic handheld breathing, damped-spring shakes, CONSTANT hard-cut hygiene, and <1s raycast/DoF/continuity QA. Invoke before designing or baking any camera rig.
---

# Cinema Camera & 9:16 Optics Mastery Skill (Blender 5.3.0)

Transforms rigid CG camera paths into dynamic, tactile, Hollywood & `@zackdfilms` 9:16 vertical cinematography (`S3-01` V38 gold-standard DNA). Audited against `src/cinema_camera.py`, `src/studio_camera_presets.py`, `src/studio_bullet_cinema.py`, `src/studio_v4_cinema.py`, and `src/studio_framing_qa.py`.

---

## 1. Exact V4 Camera Bugs to Eliminate Immediately

1. **Wrong `sensor_fit` & Impossible Apertures**: `93` scripts leave `sensor_fit = 'AUTO'` instead of `'VERTICAL'`; `S3-13/14/15/17/18` use impossible `f/0.65–1.2` or pinhole `f/26–44`; `S3-15..18` omit `audit_macro_dof_sharpness`.
2. **Unparented FG Depth Frames (`studio_v4_cinema.py:274`)**: `add_foreground_depth_frame` snapshots `cam_obj.matrix_world` once at `f=1` without `ob.parent = cam_obj` → `0/10` episodes actually had working 3-plane FG bokeh!
3. **Linear Meter Focus, Zero Handheld & Dead Holds**: `10/10` episodes lerp raw meters instead of optical diopter `1/d`; `0/10` use loop-periodic handheld breathing; `S3-18` held `61–62f` static at ending; `v38_shot1_cam_blend` dropped `66->31mm` in `10f` (`4.0–5.69 mm/f` zoom spike).
4. **Quaternion Carry-Over & Legacy Lens Dispersion**: `bake_camera_with_roll` (`studio_bullet_cinema.py:300`) omits `prev_q = None` reset after hard cuts; legacy scripts put `Lensdist` dispersion on faces (causing yellow-green sclera fringing).

---

## 2. 9:16 Portrait Gate Lock, Safe Bands & Lens Psychology Table

- **Mandatory Portrait Gate (`Blender 5.3`)**: `1080×1920` (4K `scale=200%`), **`cam.sensor_fit = 'VERTICAL'`**, `sensor_width = sensor_height = 36.0mm` (`H_eff=36.0mm, W_eff=20.25mm`), `clip_start = 0.005–0.015m`, 6-blade ARRI/Cooke iris (`aperture_blades = 6, aperture_ratio = 1.04–1.05, aperture_rotation = 0.22–0.26 rad`).
- **Vertical Safe Bands & 3-Plane Parallax**:
  - Eye-line **`NDC Y ∈ [+0.15, +0.42]`**; hero core **`[-0.24, +0.60]`**; crown **`<= +0.88`**; hands **`>= -0.50`**; **subtitle exclusion `NDC Y >= -0.52`** (`Y = 1470–1540px @ 1080p`); `180°` axis (`cam_y <= MAX_CAM_Y, tgt_y > cam_y`).
  - **3-Plane Cinema Depth**: **FG** soft bokeh frame (`ob.parent = cam_obj` OR physical world prop inside `|NDC X| = 0.76..1.00, d = 0.30–0.46m, visible_shadow = False`, muted on macro X-rays & Bullet-Cam) → crisp **MG** hero → `35–50°` diagonal bokeh **BG**.

| Focal Length | Shot Archetype & Emotional Psychology | Safe `f-stop` | Min Depth & Framing Law |
|---|---|---|---|
| **`24mm`** (`20–24`) | Heroic low-angle / worm's-eye / FPV (`Z≈0.14m`) | `f/4.0–5.6` | `>= 0.35m`; amplifies vertical scale & depth without zenith flip |
| **`35–42mm`** | Natural room context / front-3/4 stakes / stack | `f/2.8–4.0` | `>= 0.45m`; front-3/4 face `+20..35°`, crisp spatial geography |
| **`50–65mm`** | Waist-up action / `55%`-occluded OTS / med CU | `f/2.0–2.8` | `>= 0.40m`; creamy OTS shoulder bokeh + readable eye acting |
| **`85–105mm`** | Tight face portrait / macro gun / circular X-ray | `f/1.8–2.4` (face) / `f/5.6–11` (macro) | `>= 0.25m` face / `>= 0.05m` macro; thin-lens DoF slab `>= 75%` span |
| **`135mm`** (`100–135`) | Compressed slow-mo hero / telephoto drama | `f/2.8–4.0` | `>= 1.20m`; compresses background & boosts debris parallax |

---

## 3. Signature Hollywood & `@zackdfilms` Camera Moves (Exact Math & Keyframes)

1. **0ms Gunfire → Whip → Locked Bullet-Cam Chase (`S3-01` V38 DNA)**:
   - **NEVER hold a static camera on an empty gun after firing!**
   - `f = 1..12` (`0.20s`): speech-free live gunshot (`f_fire = 2`) + spring kick `k1 = exp(-0.48*dt)*sin(2.4*dt)` + brass eject.
   - `f = 12..22` (`10–14f`, keep `|Δlens| <= 2.5mm/f`): C2 `smootherstep` whip-blend (`0.06–0.07m` arc, `-3.2° * sin(pi*w)` roll).
   - `f = 22..end`: **locked rear-3/4 Bullet-Cam Chase** (`d(cam - bullet)/df == 0`, `ang=18.5°`, `side=0.049m, back=0.146m, up=0.018m`, 144-seg ribbed Hero Bullet crisp at `NDC X ≈ -0.22..-0.26`, target looming at `+0.52..+0.68`, `1.38×` open-air flight). Shot 2 repeats `7f` recoil + `10f` whip.
2. **120–180° Matrix Bullet-Time Orbital Sweep**:
   - Animate `scene.rigidbody_world.time_scale` (`1.0 -> 0.025 -> 1.0`, `8f/10f`, NEVER `frame_map`) with unified monotonic `t_sim(f)` clock.
   - Sweep azimuth `120–180°` via C2 `smootherstep`; key **`scene.render.motion_blur_shutter`** from **`0.45 -> 0.12 -> 0.45`** (keeps frozen droplets/shards razor-sharp during fast orbital sweep; use `0.55–0.65` on full-speed projectiles).
3. **`-4.5°` Banked Rewind Pullback**:
   - `roll(f) = -4.5 * sin(pi * clamp((f - rw0)/(rw1 - rw0), 0, 1))` paired with C1 Hermite reverse bullet path + quadratic pullback arc; strictly `0.0°` outside rewind.
4. **Physical Optical Diopter Rack-Focus (`1 / d`)**:
   - Real lenses rack linearly in optical power `1/d`, NOT raw meters:
   - `u = smootherstep((f - f0)/(f1 - f0))` over `18–36f` → **`d(u) = 1.0 / ((1.0 - u)/d0 + u/d1)`**.
5. **Loop-Periodic Handheld Camera Breathing**:
   - Sum harmonics `k * 2*pi * (f - 1) / TOTAL_FRAMES` (`0.4–0.9 Hz`, `±1.5–4mm` XYZ, `±0.12–0.35°` pitch/roll) scaled by **`min(1.0, 50.0 / lens_mm)`**.
   - Strictly gate amplitude to **`0.0`** on locked Bullet-Cam chases, macro X-rays, `f=1`, `TOTAL_FRAMES`, and `HARD_CUT_PRE_FRAMES`.
6. **Damped-Spring Impact Shakes**:
   - `amp * exp(-2.7*u) * (1 - u) * sin(2*pi*freq*dt)` across 3 axes (`1.0× / 1.27× / 0.87×`, `10–16f`, `<= 2.5–10mm`), strictly `(0,0,0)` at `f=1`, `TOTAL_FRAMES`, and `HARD_CUT_PRE_FRAMES`.
7. **`CONSTANT` Hard-Cut Hygiene & Seamless Loop Closures**:
   - Key `{fc-1, fc, fc+1}` + `1f` whip/shake windows; **reset `prev_euler = None` / `prev_q = None` on `(f - 1) in cuts`**; set `CONSTANT` on `cuts` across `(cam_obj, cam_data, cam_data.dof[, tgt_obj])` via 5.3 slot-aware `iter_action_fcurves(ad.action, ad.action_slot)` (`BEZIER / AUTO_CLAMPED` elsewhere).
   - Keep `Lens Distortion = 0.0` (`<= 0.002` faces; `<= 0.006` wide action only).
   - Close loopable episodes via `18–54f` C2 `shot_whip_pan_loop` or silhouette match-cut back to exact Frame-1 `(loc, tgt, lens, fstop, focus, roll)` (`loop_err < 1e-6`).

---

## 4. Automated Framing, DoF & Continuity QA Gates (`< 1s`, 0 GPU)

1. **8-Corner AABB Gate (`studio_framing_qa.check_aabb_8corners`)**: Sweep `step=5` + subshot bounds asserting all 8 hero corners `|NDC X| <= 0.86`, `NDC Y ∈ [-0.52, +0.72]` (`<= +0.88` crown), `min_depth >= 0.12m` (`0.25m` faces, `0.05m` macro), hero center `[-0.24, +0.60]`, and `180°` axis lock.
2. **Raycast Sightline Clearance**: Run pure-Python `check_ray_clearance_y` + `< 1s` local Blender `scene.ray_cast()` asserting `0` camera-inside-mesh and `0` `> 30%` unintended foreground occlusion.
3. **Thin-Lens Macro DoF Slab Audit (`audit_macro_dof_sharpness`)**: Compute hyperfocal `H = f²/(N·c) + f` (`c=0.030mm`); for any `focus_dist < 0.85m`, enforce **`dof_m >= 0.75 * hero_depth_span_m`** + focus lock `|d_focus - d_hero| <= 12%`.
4. **Motion Continuity Gate (`audit_camera_motion_continuity`)**: Assert `0` unflagged single-frame teleports (`d_pos <= 0.35m/f`, `d_rot <= 22°/f`, `d_lens <= 2.5mm/f` outside `HARD_CUT_PRE_FRAMES`), gimbal guard `|fwd.z| <= 0.92`, static hold `<= 2.2s` (`<= 14f` dynamic beats), and `0` shake/winding carry-over across cuts.
