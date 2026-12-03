# 05 — CMU Mocap Retargeting, Auto Lip-Sync, Camera Presets, Continuity QA & Zero-GPU Playblast

Copy-pasteable V17 reference for the five zero-bloat animation accelerators in `src/studio_mocap_lipsync.py`, `src/studio_camera_presets.py`, and `skills/blender-cinema-animation/scripts/contract_playblast.py`.

---

## 1. CMU Mocap Catalog & Headless Retargeting (`src/studio_mocap_lipsync.py`)

Both `search_cmu_mocap` and `CMU_MOCAP_CATALOG` are **100% pure Python (zero `bpy`)**; `retarget_cmu_fbx_to_rig` imports `bpy` lazily and runs completely headlessly with Blender 5.3 Slotted-Action-safe Bezier curves and automatic FBX temp-object cleanup.

### Curated 15-Clip CMU Action Catalog (`gbionics/cmu-fbx`)

| Action Key | `clip_id` | Tags | Use Case |
| :--- | :--- | :--- | :--- |
| `walk` | `07_01` | `locomotion, walk, steady` | Steady forward walk cycle |
| `brisk_walk` | `08_01` | `locomotion, urgent, stride` | Purposeful stride with active arm swing |
| `run` | `09_01` | `locomotion, run, chase` | Balanced athletic forward run |
| `sprint` | `09_06` | `locomotion, sprint, escape` | High-speed forward sprint with torso lean |
| `jump` | `16_01` | `action, jump, landing` | Jump takeoff and cushioned landing |
| `crouch_walk` | `16_15` | `stealth, crouch, tactical` | Low-profile tactical stealth walk |
| `climb` | `01_01` | `action, climb, ladder` | Vertical climbing over ledges/rungs |
| `push_pull` | `13_29` | `interaction, push, pull, heavy` | Two-handed heavy push/pull strain |
| `grab_reach` | `13_11` | `interaction, grab, reach` | Forward reach, grasp & manipulation |
| `sit_stand` | `13_01` | `idle, sit, stand, chair` | Seated posture transition to standing |
| `turn_look` | `16_21` | `acting, turn, look, alert` | Torso pivot + alert head scan |
| `stumble_recoil` | `16_08` | `impact, stumble, recoil, shock` | Sudden off-balance shock recoil |
| `fall_collapse` | `15_04` | `impact, fall, collapse` | Loss of footing collapsing to floor |
| `crawl` | `14_08` | `locomotion, crawl, rescue` | Hands-and-knees low forward crawl |
| `box_punch` | `13_17` | `combat, punch, strike` | Boxing stance jab and cross punches |

### Search, Download, Headless Retarget & NLA Additive Layering

```python
import bpy
from cc0_assets import fetch_cmu_mocap_fbx
from studio_mocap_lipsync import search_cmu_mocap, retarget_cmu_fbx_to_rig

# 1. Discover clip ID (pure Python) and fetch cached FBX on /mnt/studio_cache/cc0/cmu_mocap
hits = search_cmu_mocap("recoil shock", limit=3)
clip_id = hits[0]["clip_id"]                      # e.g. "16_08"
fbx_path = fetch_cmu_mocap_fbx(clip_id)

# 2. Headless retarget onto MPFB2 (20 bones) or Rigify (19 bones) + push REPLACE NLA base strip
report = retarget_cmu_fbx_to_rig(
    fbx_path=fbx_path,
    target_rig=actor_rig,
    frame_start=1,
    frame_end=300,
    rig_type="mpfb2",            # "mpfb2" (default) or "rigify"
    motion_scale=1.0,            # scales Hips world translation when root_motion=True
    root_motion=True,
    push_to_nla=True,            # pushes REPLACE strip to NLA and clears ad.action
    strip_name="CMU_Base",
)
# report -> {"fbx_path", "rig_type", "mapped_bones", "frames", "keyframes", "action_name", "nla_track"}

# 3. NLA Additive Layering: layer procedural breathing / head-turn / recoil over CMU_Base
ad = actor_rig.animation_data_create()
over_act = bpy.data.actions.new(name=f"{actor_rig.name}_Additive_Acting")
ad.action = over_act
# ... keyframe procedural chest breath, eye saccades, head look-at, or impact recoil here ...
add_trk = ad.nla_tracks.new()
add_trk.name = "Procedural_Additive"
add_strip = add_trk.strips.new("Acting_Add", 1, over_act)
add_strip.blend_type = "ADD"     # stacks cleanly atop CMU_Base without overwriting locomotion
add_strip.influence = 1.0
ad.action = None
```

> **Tip**: Because `retarget_cmu_fbx_to_rig` applies quaternion hemisphere continuity (`dot < 0` negate) and `AUTO_CLAMPED` Bezier handles via `_iter_action_fcurves`, it works natively with Blender 5.3 Slotted Actions and never suffers 360° bone flips.

---

## 2. Voice-Driven Auto Lip-Sync (`src/studio_mocap_lipsync.py`)

Zero external Python dependencies (`wave` + `struct` stdlib only). Syncs directly to `en-US-BrianNeural` `audio/output/master_audio.wav` and optional `audio/output/voice_manifest.json` spoken-span gating so BGM/SFX tails never flap the jaw during silence.

- **V17 Jaw Safety Cap**: Hard-clamped to `<= 9.5°` speech limit (`default max_jaw_deg = 9.2°`), preserving photoreal tooth/lip clearance.
- **Smile Attenuation (`jaw_calm`)**: Automatically emits `jaw_calm = max(0.35, 1.0 - jaw_deg / 12.0)` for subtle cheek/mouth modulation.
- **Emphatic Micro-Nod**: Adds subtle syllable-onset `head` pitch nod (`<= 2.2°`) so talking actors never look frozen.

```python
from studio_mocap_lipsync import extract_lipsync_envelope, apply_lipsync_to_rig

# Step A — Pure-Python envelope extraction (can run outside Blender for QA or inside build_*_scene.py)
env = extract_lipsync_envelope(
    wav_path="episodes/<slug>/audio/output/master_audio.wav",
    fps=60,
    total_frames=1800,
    max_jaw_deg=9.2,             # hard-clamped <= 9.5 deg
    noise_floor=0.018,           # suppresses room tone / BGM floor
    smooth_radius=2,             # +/-2f moving average for organic syllable glide
    manifest_path="episodes/<slug>/audio/output/voice_manifest.json",  # gates to spoken windows
)
# Each frame entry: {"frame": 1..1800, "jaw_deg": 0..9.2, "jaw_calm": 0.35..1.0,
#                    "lip_narrow": 0..0.32, "head_nod_deg": 0..2.2}

# Step B — Keyframe onto MPFB2 (`jaw` + `head`) or Rigify (`jaw_master` + `head`)
n_keys = apply_lipsync_to_rig(
    rig=actor_rig,
    envelope=env,
    start_frame=1,
    rig_type="mpfb2",            # "mpfb2" -> "jaw", "rigify" -> "jaw_master"
    step=2,                      # 30 Hz keying on 60 fps timeline (smooth & fast)
)
```

---

## 3. Seven One-Line `@zackdfilms` Camera Shot Presets (`src/studio_camera_presets.py`)

**100% pure Python (zero `bpy`)** so `<slug>_contract.py`, `verify_framing.py`, `contract_playblast.py`, and `cinema_camera.py` share identical math. Every preset uses C2 `smootherstep` easing, preserves the `-Y` audience hemisphere (180° axis), and returns the canonical 6-tuple:

```text
(cam_pos, look_tgt, lens_mm, fstop, focus_dist, roll_deg)
```

| Preset Function | Default Lens / Aperture | Use Case & Geometry |
| :--- | :--- | :--- |
| `shot_macro_push_in(target, start_dist=0.45, end_dist=0.28, az_deg=-15, elev_deg=14, lens_mm=85, fstop=2.0, u=0)` | `85 mm`, `f/2.0` | Beat-1A macro Mute Test push-in on `-Y` hemisphere |
| `shot_bullet_ride(proj_pos_at, f, offset_side=0.14, offset_back=0.22, offset_z=0.03, lead_ahead=0.05, lens_mm=52, fstop=2.4, roll_deg=-6)` | `52 mm`, `f/2.4` | Orthonormal tangent-triad projectile chase-cam |
| `shot_ots_55_occluded(shoulder_pt, subject_pt, side_sign=1.0, dist_back=0.58, height_off=0.06, lens_mm=75, fstop=2.0, u=0)` | `75 mm`, `f/2.0` | `55%`-occluded over-the-shoulder with foreground bokeh |
| `shot_worms_eye_rise(base_pt, top_pt, dist=1.45, az_deg=0, z_start=0.14, z_end=0.68, lens_mm=22, fstop=6.8, u=0)` | `22 mm`, `f/6.8` | Low-angle vertical rise without gimbal-pole flip |
| `shot_cutaway_orbit(center, radius=0.85, az_start_deg=-32, az_end_deg=26, elev_deg=18, lens_mm=56, fstop=6.3, u=0)` | `56 mm`, `f/6.3` | 180°-axis-compliant cutaway orbit around hero |
| `shot_fpv_three_tier(eye_pos, look_dir=(0,1,-0.18), dutch_start_deg=18, dutch_end_deg=32, lens_mm=20, fstop=4.0, u=0)` | `20 mm`, `f/4.0` | 1st-person 3-tier POV with progressive Dutch roll |
| `shot_whip_pan_loop(pose_start, pose_frame1, u)` | Matches endpoints | Seamless C2 whip-pan returning `< 1e-9` to Frame 1 |

### Drop-In Contract Example (`<slug>_contract.py`)

```python
from studio_camera_presets import (
    shot_macro_push_in, shot_bullet_ride, shot_ots_55_occluded,
    shot_worms_eye_rise, shot_cutaway_orbit, shot_fpv_three_tier, shot_whip_pan_loop,
)

def camera_pose_at(f: float):
    fi = max(1.0, min(1800.0, float(f)))
    if fi <= 80.0:
        return shot_macro_push_in(HERO_PT, u=(fi - 1.0) / 79.0)
    if fi <= 240.0:
        return shot_ots_55_occluded(SHOULDER_PT, ACTOR_EYE_PT, u=(fi - 81.0) / 159.0)
    if fi <= 600.0:
        return shot_bullet_ride(projectile_pos_at, fi, lens_mm=52.0, roll_deg=-6.0)
    if fi <= 1050.0:
        return shot_cutaway_orbit(CUTAWAY_CTR, radius=0.85, u=(fi - 601.0) / 449.0)
    if fi <= 1450.0:
        return shot_worms_eye_rise(BASE_PT, TOP_PT, u=(fi - 1051.0) / 399.0)
    if fi <= 1746.0:
        return shot_fpv_three_tier(EYE_PT, u=(fi - 1451.0) / 295.0)
    return shot_whip_pan_loop(camera_pose_at(1746.0), camera_pose_at(1.0), u=(fi - 1746.0) / 54.0)
```

---

## 4. Automated Motion Continuity & Dead-Frame Detector (`audit_camera_motion_continuity`)

Pure-Python per-frame trajectory auditor in `src/studio_camera_presets.py` (`< 0.05 s` for 1,800 frames). Catches unmarked cuts, velocity/lens spikes, gimbal poles, dead static holds, and broken loop closures **before** launching Blender or Modal GPUs.

### Default Gate Thresholds

| Check | Default Threshold | Severity | What It Catches |
| :--- | :--- | :--- | :--- |
| Position step (`max_pos_step_m`) | `0.35 m/frame` | `FAIL` | Unlisted hard cuts or teleporting camera bugs |
| Rotation step (`max_rot_step_deg`) | `22.0°/frame` | `FAIL` | Target-snap glitches or broken look-at continuity |
| Lens jump (`max_lens_step_mm`) | `2.5 mm/frame` | `FAIL` | Missing `HARD_CUT_PRE_FRAMES` entry on lens cut |
| Loop closure (`check_loop_closure`) | `loop_err < 1e-5` | `FAIL` | Visible seam between `f=1` and `f=TOTAL_FRAMES` |
| Static hold (`max_static_sec`) | `> 2.2 s` (`d_cam<1e-4, d_tgt<1e-4, d_lens<1e-3`) | `WARN` | Dead frozen shots hurting 9:16 retention |
| Gimbal pole (`|fwd.z|`) | `> 0.92` (`~67°` pitch) | `WARN` | Up-vector twist instability on near-vertical pitches |

### Drop-In `verify_framing.py` / Contract Self-Test

```python
from studio_camera_presets import audit_camera_motion_continuity

report = audit_camera_motion_continuity(
    pose_fn=camera_pose_at,               # accepts 5-tuple or 6-tuple poses
    total_frames=TOTAL_FRAMES,
    fps=FPS,
    hard_cut_pre_frames=HARD_CUT_PRE_FRAMES,
    max_pos_step_m=0.35,
    max_rot_step_deg=22.0,
    max_lens_step_mm=2.5,
    max_static_sec=2.2,
    check_loop_closure=True,
)
assert report["passed"], f"Continuity FAILED: {report['hard_issues']}"
print("Continuity stats:", report["stats"], "| warnings:", report["warnings"])
```

---

## 5. 2-Second Zero-GPU Motion Playblast (`scripts/contract_playblast.py`)

Renders a real-motion 9:16 wireframe MP4 (`540×960 @ 15 fps` by default) directly from any episode's `*_contract.py` on CPU in **`< 3 s`** (Pillow + `ffmpeg` pipe, **zero `bpy`**, **zero GPU cost**), then automatically runs `audit_camera_motion_continuity` and prints the full summary to stdout.

### CLI Usage

```bash
python3 skills/blender-cinema-animation/scripts/contract_playblast.py \
    episodes/<episode-slug>/src/<slug>_contract.py \
    --out /tmp/playblast.mp4 --fps 15 --width 540 --height 960
```

### What the Playblast Overlays Verify at a Glance

- **9:16 Safe-Zone Canvas**:
  - **Amber band (`NDC Y = -0.560..-0.568`)** + dashed **`-0.52` subtitle floor**: confirms hero/hands never collide with `@zackdfilms` captions.
  - **Teal hero sweet spot (`-0.24..+0.60`)**, **coral crown ceiling (`+0.88`)**, and **`|NDC X| = 0.86` borders**.
- **Projected 3D Wireframe Stage**:
  - Dynamic `z=0` floor grid snapped around `look_tgt` XY (`0.25 m` macro / `1.0 m` wide) + vertical plumb line to `look_tgt`.
  - **`0.30 m` cyan reference cube** + **RGB world XYZ triad (`0.20 m`)** + **yellow sightline reticle** at `look_tgt`, making parallax, focal-length breathing, cuts, Dutch roll, and loop closure immediately readable in motion.
- **Top HUD Telemetry**:
  - Active `Beat / Subshot`, `f=XXXX (time)`, `lens mm`, `f-stop`, camera speed (`m/s`), target distance (`m`).
  - Red **`CUT`** badge on `HARD_CUT_PRE_FRAMES` boundaries and green **`EV: <name>`** flash within `±3 f` of every `EV` audio/action milestone.
