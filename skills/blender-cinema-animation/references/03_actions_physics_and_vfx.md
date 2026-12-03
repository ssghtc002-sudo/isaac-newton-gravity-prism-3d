# 03 — Blender 5.3 Actions, Prop Handoffs, Baked Real Physics, Cutaways & Volumetric VFX

Definitive, copy-pasteable reference for deterministic kinematics, zero-jump prop handoffs, real cached Blender 5.3.0 physics (`src/studio_physics.py`), 3-tier cutaways, local-space shaders, and volumetric VFX.

> **Blender 5.3.0 Non-Negotiables**
> - **Slotted Actions**: Iterate F-curves via `iter_action_fcurves(action)` (`layers → strips → channelbags → fcurves`, fallback `.fcurves`). Never assume `action.fcurves` is populated.
> - **Materials Before `bm.to_mesh()`**: Always `mesh.materials.append(mat)` *before* `bm.to_mesh(mesh)`. Never call `mesh.materials.clear()` after assigning face `material_index`.
> - **`ShaderNodeMix` Sockets**: Index from `inputs[2:]` (`FLOAT=[2],[3]`, `VECTOR=[4],[5]`, `RGBA=[6],[7]`). Never filter by `.type == "VALUE"`.
> - **Transparency Bounces**: Set `scene.cycles.transparent_max_bounces >= 16` whenever peepholes, X-ray shells, or layered FX exist.

---

## 1. Pure-Python Contract Kinematics (`*_contract.py` SSOT)

Keep `src/<slug>_contract.py` **100% zero-`bpy`** so 3D builders, `cinema_camera.py`, `verify_framing.py`, and `audio/gen_*.py` share one deterministic timeline.

### 1.1 Timeline, Multi-Stage `+40 m` Isolation & Slotted-Action Helpers

```python
from __future__ import annotations
import math
from typing import Any

FPS = 60
TOTAL_FRAMES = 1800
DURATION_S = TOTAL_FRAMES / float(FPS)  # 30.0 s

# Multi-stage X-isolation (+40 m spacing prevents cross-stage bounce/shadow leak)
STAGE1_ORIGIN = (0.0, 0.0, 0.0)       # Wide action / hero exterior
STAGE2_ORIGIN = (40.0, 0.0, 1.20)     # Macro cutaway / vacuum chamber / armor stack
STAGE3_ORIGIN = (80.0, 0.0, 0.0)      # Clinical OR / anatomical stage (Mode B)

BEATS: dict[str, tuple[int, int]] = {
    "beat1": (1, 300),      # 0.0–5.0s  (3-shot hook: 1A / 1B / 1C)
    "beat2": (301, 630),    # 5.0–10.5s
    "beat3": (631, 1050),   # 10.5–17.5s (12s re-hook + climax)
    "beat4": (1051, 1350),  # 17.5–22.5s
    "beat5": (1351, 1650),  # 22.5–27.5s
    "beat6": (1651, 1800),  # 27.5–30.0s (loop back to f=1)
}

SUBSHOTS: dict[str, tuple[int, int]] = {
    "1A": (1, 80), "1B": (81, 192), "1C": (193, 300),
    "2A": (301, 465), "2B": (466, 630),
    "3A": (631, 840), "3B": (841, 1050),
    "4A": (1051, 1350), "5A": (1351, 1650), "6A": (1651, 1800),
}

# Pre-cut frames force CONSTANT interpolation on camera/light keys across hard cuts
HARD_CUT_PRE_FRAMES: frozenset[int] = frozenset({80, 192, 300, 465, 630, 840, 1050, 1350, 1650})

# Frame-locked milestones synced ±1f (16.7 ms) with audio/output/master_audio.wav
EV: dict[str, int] = {
    "hook_trigger": 8,
    "impact_start": 745,
    "bgm_silence_start": 868,   # 250–400 ms BGM mute window around peak impact
    "climax_peak": 876,
    "bgm_resume": 888,          # 20 frames = 333 ms mute
    "loop_whip_start": 1752,
}

def ev_s(name: str) -> float:
    return (EV[name] - 1) / float(FPS)

def iter_action_fcurves(action: Any) -> list[Any]:
    """Blender 5.3.0 Slotted Action safe F-curve iterator (with 4.x fallback)."""
    if action is None:
        return []
    out: list[Any] = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", ()):
                for bag in getattr(strip, "channelbags", ()):
                    out.extend(list(getattr(bag, "fcurves", ())))
    if not out and hasattr(action, "fcurves"):
        out.extend(list(action.fcurves))
    return out
```

### 1.2 Verified Kinematic Curves (Copy-Paste Ready)

```python
def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def lerp3(
    a: tuple[float, float, float], b: tuple[float, float, float], t: float
) -> tuple[float, float, float]:
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t))

def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def spring_drop_z_offset(
    frame: float, start_f: float, dur_f: float = 24.0, drop_h: float = 0.22
) -> float:
    """Parabolic drop (`0..0.55`) + single damped settle bounce (`0.55..1.0`) to 0.0."""
    if frame <= start_f:
        return drop_h
    u = (frame - start_f) / max(1.0, dur_f)
    if u >= 1.0:
        return 0.0
    if u < 0.55:
        t = u / 0.55
        return drop_h * (1.0 - t * t)
    b = (u - 0.55) / 0.45
    return drop_h * 0.11 * math.sin(math.pi * b) * (1.0 - b)

def explode_factor_at(
    f: float, f_open0: float = 306.0, f_open1: float = 385.0,
    f_settle0: float = 540.0, f_settle1: float = 584.0, settled: float = 0.78,
) -> float:
    """Piecewise cutaway explode: 0 -> 1.0 (full showcase) -> hold -> settle at `settled`."""
    if f < f_open0:
        return 0.0
    if f <= f_open1:
        return smoothstep(f_open0, f_open1, f)
    if f <= f_settle0:
        return 1.0
    if f <= f_settle1:
        return lerp(1.0, settled, smoothstep(f_settle0, f_settle1, f))
    return settled

def decelerating_spin_rad_at(
    f: float, f_start: float, f_stop: float, omega0_rad_s: float, shudder: bool = True
) -> float:
    """
    Exact integral of linear deceleration `omega(t) = omega0 * (1 - t)`:
      theta(t) = omega0 * dur_s * (t - 0.5 * t^2)   -> exact 0 RPM at t = 1.0!
    """
    if f <= f_start:
        return 0.0
    dur_f = max(1.0, f_stop - f_start)
    dur_s = dur_f / float(FPS)
    if f <= f_stop:
        t = (f - f_start) / dur_f
        return omega0_rad_s * dur_s * (t - 0.5 * t * t)
    theta_stop = 0.5 * omega0_rad_s * dur_s
    if not shudder:
        return theta_stop
    dt_f = f - f_stop
    return theta_stop + 0.05 * math.exp(-0.26 * dt_f) * math.sin(dt_f * 2.2)

def heart_beat_phase_at(f: float, bpm: float = 76.8) -> float:
    """Physiological double-peak LUB-DUB cardiac contraction pulse in [0.0..1.0]."""
    cyc = ((f / float(FPS)) * (bpm / 60.0)) % 1.0
    lub = math.exp(-((cyc - 0.14) / 0.055) ** 2)
    dub = 0.62 * math.exp(-((cyc - 0.34) / 0.065) ** 2)
    return clamp(lub + dub, 0.0, 1.0)
```

---

## 2. World-Space Prop Handoffs & Zero-Jump Parenting

### 2.1 Asset Normalization, Giant-Mesh Stripping & Zero-Jump Re-Parenting

Imported `.blend`/`.glb` scenes often contain studio backdrops (`> 18 m`) or arbitrary axis orientations. Always strip giant stray meshes, normalize to a metric target box, ground `min_z = bottom_z`, and preserve world transforms when re-parenting.

```python
import math
import bpy
from mathutils import Euler, Vector

def strip_giant_meshes(root_obj, limit_m: float = 18.0) -> None:
    """Delete stray studio cycloramas/floors imported inside Blendkit/PolyHaven assets."""
    bpy.context.view_layer.update()
    for o in list(getattr(root_obj, "children_recursive", ())):
        if o.type == "MESH" and max(o.dimensions.x, o.dimensions.y) > limit_m:
            bpy.data.objects.remove(o, do_unlink=True)

def world_bbox(root_obj) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mn, mx = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    found = False
    for o in [root_obj, *getattr(root_obj, "children_recursive", ())]:
        if o.type == "MESH" and not o.hide_render:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                mn.x, mn.y, mn.z = min(mn.x, w.x), min(mn.y, w.y), min(mn.z, w.z)
                mx.x, mx.y, mx.z = max(mx.x, w.x), max(mx.y, w.y), max(mx.z, w.z)
                found = True
    if not found:
        p = root_obj.matrix_world.translation
        return p - Vector((0.02, 0.02, 0.02)), p + Vector((0.02, 0.02, 0.02))
    return mn, mx

def normalize_hierarchy_to_box(
    root_obj, target_dims: tuple[float, float, float],
    center_xy: tuple[float, float] = (0.0, 0.0), bottom_z: float = 0.0,
    uniform_fit: bool = True, align_longest_to_x: bool = False,
) -> tuple[Vector, Vector]:
    """Align principal axes, fit scale, center XY, and ground `min_z == bottom_z`."""
    strip_giant_meshes(root_obj)
    mn, mx = world_bbox(root_obj)
    dims = mx - mn
    if align_longest_to_x:
        want_flat_z = target_dims[2] <= min(target_dims[0], target_dims[1]) * 0.65
        cands = (
            ((0, 0, 0), (0, 0, 90), (90, 0, 0), (90, 0, 90), (0, 90, 0), (0, 90, 90))
            if (want_flat_z or dims.z > max(dims.x, dims.y))
            else ((0, 0, 0), (0, 0, 90))
        )
        best_eul, best_score = root_obj.rotation_euler.copy(), -1e9
        for rx, ry, rz in cands:
            root_obj.rotation_euler = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), "XYZ")
            b_mn, b_mx = world_bbox(root_obj)
            d = b_mx - b_mn
            score = d.x - 0.35 * d.y - (1.5 * d.z if want_flat_z else 0.0)
            if score > best_score:
                best_score, best_eul = score, root_obj.rotation_euler.copy()
        root_obj.rotation_euler = best_eul
        mn, mx = world_bbox(root_obj)
        dims = mx - mn

    sx, sy, sz = (target_dims[i] / max(dims[i], 1e-6) for i in range(3))
    if uniform_fit:
        s = min(sx, sy, sz) if target_dims[1] >= target_dims[0] * 0.99 else min(sx, sy)
        root_obj.scale = (root_obj.scale.x * s, root_obj.scale.y * s, root_obj.scale.z * s)
    else:
        root_obj.scale = (root_obj.scale.x * sx, root_obj.scale.y * sy, root_obj.scale.z * sz)

    mn, mx = world_bbox(root_obj)
    root_obj.location.x += center_xy[0] - 0.5 * (mn.x + mx.x)
    root_obj.location.y += center_xy[1] - 0.5 * (mn.y + mx.y)
    root_obj.location.z += bottom_z - mn.z
    return world_bbox(root_obj)

def reparent_keep_world(child, new_parent) -> None:
    """Zero-jump re-parenting preserving exact world transform."""
    bpy.context.view_layer.update()
    child.parent = new_parent
    child.matrix_parent_inverse = new_parent.matrix_world.inverted()
```

### 2.2 `0.000 mm` World-Space Handoffs & `CONSTANT` Visibility Windows

Never use `ChildOf` influence blending across hard cuts (causes matrix drift). Unparent transferring props (`prop.parent = None`), evaluate the actor's exact bone world position at `f_grab`, derive the pre-grab anchor backwards from `grab_world`, track fingertips while held, then launch directly from `release_world` on an analytical trajectory.

```python
def keyframe_visibility(obj, windows: list[tuple[int, int]], total_frames: int = 1800) -> None:
    """Show `obj` ONLY on inclusive `[f0, f1]` windows via CONSTANT keys at {1, f0-1, f0, f1, f1+1, TOTAL}."""
    pts: dict[int, bool] = {1: True}
    for f0, f1 in windows:
        f0, f1 = max(1, int(f0)), min(total_frames, int(f1))
        if f0 > 1:
            pts.setdefault(f0 - 1, True)
        pts[f0] = False
        pts[f1] = False
        if f1 < total_frames:
            pts[f1 + 1] = True
    pts.setdefault(total_frames, not any(f0 <= total_frames <= f1 for f0, f1 in windows))
    for fr in sorted(pts):
        obj.hide_render = obj.hide_viewport = pts[fr]
        obj.keyframe_insert("hide_render", frame=fr)
        obj.keyframe_insert("hide_viewport", frame=fr)
    ad = getattr(obj, "animation_data", None)
    if ad and ad.action:
        for fc in iter_action_fcurves(ad.action):
            if fc.data_path in ("hide_render", "hide_viewport"):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
```

**Trajectory Archetype A — Unscrew + Parabolic Arc (e.g., M2 screw to tray):**
```python
# Phase 1 (f=1..18): Axial unscrew + 2 full CCW turns
# Phase 2 (f=18..52): Smooth parabolic arc `lerp(p0, p1, u) + (0, 0, h * sin(pi * u))`
for fr in sorted(set(range(1, 53, 2)) | {1, 18, 52}):
    if fr <= 18:
        u = smoothstep(1.0, 18.0, float(fr))
        loc = (p0[0], p0[1], p0[2] + 0.012 * u)
        rot = (0.0, 0.0, math.radians(-720.0 * u))
    else:
        u = smoothstep(18.0, 52.0, float(fr))
        loc = (
            lerp(p0[0], p1[0], u),
            lerp(p0[1], p1[1], u),
            lerp(p0[2] + 0.012, p1[2], u) + 0.068 * math.sin(math.pi * u),
        )
        rot = (math.radians(180.0 * u), 0.0, math.radians(-720.0 - 360.0 * u))
    screw.location, screw.rotation_euler = loc, rot
    screw.keyframe_insert("location", frame=fr)
    screw.keyframe_insert("rotation_euler", frame=fr)
```

**Trajectory Archetype B — `0.000 mm` Bone Grab → Track → Ballistic Throw:**
```python
def eval_bone_world(arm_obj, bone_name: str, frame: int) -> Vector:
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    arm_eval = arm_obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pb = arm_eval.pose.bones[bone_name]
    return arm_eval.matrix_world @ pb.tail

# 1) Unparent prop & anchor pre-grab rest pos directly from evaluated grab bone (0.000 mm gap!)
prop.parent = None
grab_w = eval_bone_world(actor_arm, "finger2-3.R", f_grab)
rest_base = grab_w - Vector(body_recoil_at(f_grab))

# 2) Pre-grab (f_start..f_grab-1): rest_base + body_recoil_at(f)
# 3) Held (f_grab..f_throw): sample `eval_bone_world(actor_arm, "finger2-3.R", f)` every 2 frames
# 4) Ballistic throw (f_throw+1..f_exit): exact `z0 + vz*t - 0.5*g*t^2` from `release_w`
release_w = eval_bone_world(actor_arm, "finger2-3.R", f_throw)
vx, vy, vz, g = -1.78, -1.05, 0.85, 5.30  # m/s, scaled gravity for slow-mo readability
for fr in range(f_throw + 1, f_exit + 1, 2):
    t = (fr - f_throw) / float(FPS)
    prop.location = Vector((
        release_w.x + vx * t,
        release_w.y + vy * t,
        release_w.z + vz * t - 0.5 * g * t * t,
    ))
    prop.rotation_euler = (math.radians(820 * t), math.radians(620 * t), math.radians(960 * t))
    prop.keyframe_insert("location", frame=fr)
    prop.keyframe_insert("rotation_euler", frame=fr)
keyframe_visibility(prop, [(f_start, f_exit)], TOTAL_FRAMES)
```

### 2.3 Shape-Key Deformation Sync (`Basis` + Radial Gaussian `BackfaceBulge`)

```python
panel_obj.shape_key_add(name="Basis", from_mix=False)
sk = panel_obj.shape_key_add(name="BackfaceBulge", from_mix=False)
amp_m, sigma_m = 0.016, 0.052  # 16 mm bulge, 52 mm Gaussian half-width
for i, v in enumerate(panel_obj.data.vertices):
    d = math.hypot(v.co.y - impact_local_y, v.co.z - impact_local_z)
    sk.data[i].co = Vector((v.co.x + amp_m * math.exp(-((d / sigma_m) ** 2)), v.co.y, v.co.z))

for fr in range(f_impact - 4, f_end + 1, 4):
    sk.value = clamp(backface_bulge_m_at(fr) / amp_m, 0.0, 1.0)
    sk.keyframe_insert("value", frame=fr)
```

---

## 3. Baked Real Physics (`src/studio_physics.py`) — NEVER Fake `sin/cos` Shatter

Use `src/studio_physics.py` for real Bullet RigidBody trajectories, pure-`bmesh` Voronoi fracture, Cloth/Wind inflation, and Live `EXACT` Booleans. **Always call `bake_all_simulations()` at the end of scene build** so all 10 parallel Modal GPU workers evaluate identical cached frames.

### 3.1 Verified API Summary (`src/studio_physics.py`)

| Function | Exact Signature & Key Parameters | Use Case |
|---|---|---|
| `setup_rigidbody_world` | `(frame_start=1, frame_end=1800, substeps_per_frame=10, solver_iterations=20)` | Deterministic 60 fps Bullet world (`RigidBodyWorld` collection). |
| `add_rigidbody` | `(obj, body_type="ACTIVE", mass=1.0, shape="CONVEX_HULL", friction=0.60, restitution=0.22, collision_margin=0.001, kinematic_until_frame=None)` | Kinematic-to-dynamic handoff: follows exact keyframes through `f-1`, switches to real gravity/impulse at `f`. Use `body_type="PASSIVE", shape="MESH"` for floors/walls. |
| `shatter_mesh_voronoi` | `(target_obj, shard_count=30, bevel_width=0.0008, inner_material=None, seed=42, collection=None, hide_original_at_frame=None)` | Pure-`bmesh` iterative `bisect_plane` + `edgeloop_fill` cap + 2-seg bevel (`25–40` shards). Appends `inner_material` before `to_mesh()`. |
| `add_cloth_sim` | `(obj, preset="cotton"\|"silk"\|"kevlar"\|"airbag", pin_vertex_group="", pressure_force=0.0, quality_steps=8, frame_start=1, frame_end=1800)` | Real Cloth billowing/pinning; set `pressure_force > 0` (`3.0–18.0`) for airbags, lungs, parachutes, eardrums. |
| `add_wind_force` | `(location=(0,0,1), rotation_euler=(0,1.5708,0), strength=160.0, noise=2.0, collection=None)` | Directional Wind effector driving both Cloth and RigidBody debris. |
| `add_live_boolean_cutaway` | `(target_obj, cutter_obj, inner_cap_material=None, bevel_cut_m=0.0010)` | Hides `cutter_obj` from all Cycles rays, adds `DIFFERENCE` + `EXACT` Boolean (`material_mode="TRANSFER"`) + angle-limited 32° bevel. |
| `bake_all_simulations` | `(frame_start=1, frame_end=1800)` | Runs `bpy.ops.ptcache.free_bake_all()` + `bpy.ops.ptcache.bake_all(bake=True)` headlessly. **Mandatory before Modal parallel render.** |

### 3.2 Complete Voronoi Shatter + Kinematic-to-Dynamic Impulse Recipe

```python
import studio_physics as phys

f_hit = C.EV["plate_shatter"]
phys.setup_rigidbody_world(frame_start=1, frame_end=C.TOTAL_FRAMES, substeps_per_frame=10, solver_iterations=20)
phys.add_rigidbody(floor_obj, body_type="PASSIVE", shape="MESH", friction=0.75, restitution=0.18)

# 1) Fracture plate into 32 beveled shards (original hides at f_hit, shards appear at f_hit)
shards = phys.shatter_mesh_voronoi(
    ceramic_plate, shard_count=32, bevel_width=0.0008,
    inner_material=mats["ceramic_fracture"], seed=42,
    collection=col, hide_original_at_frame=f_hit,
)

# 2) Keep shards frozen until f_hit, then release into Bullet physics
for s in shards:
    phys.add_rigidbody(s, body_type="ACTIVE", mass=0.035, shape="CONVEX_HULL",
                       friction=0.55, restitution=0.28, kinematic_until_frame=f_hit)

# 3) Kinematic projectile ramming through shards at f_hit delivers real radial scatter velocity
phys.add_rigidbody(bullet_kicker, body_type="ACTIVE", mass=0.25, shape="CONVEX_HULL",
                   kinematic_until_frame=f_hit + 12)

# 4) Cloth + Wind example (e.g., Kevlar weave / jacket / airbag)
phys.add_cloth_sim(fabric_obj, preset="kevlar", pin_vertex_group="PinBorder", pressure_force=0.0)
phys.add_wind_force(location=(39.6, 0.0, 1.35), rotation_euler=(0.0, math.radians(90.0), 0.0), strength=180.0, noise=2.5)

# 5) MANDATORY deterministic cache bake before saving .blend / launching 10 Modal workers!
phys.bake_all_simulations(frame_start=1, frame_end=C.TOTAL_FRAMES)
```

### 3.3 The 4 Physical Destruction Archetypes

1. **Progressive Hero Deformation**: Shape-keyed projectile mushrooming (`Basis → Mushroom_Mid → Mushroom_Flat`) + armor `BackfaceBulge` driven directly by `*_contract.py` curves; never pop geometry instantaneously.
2. **Petaled Sheet-Metal Puncture**: Subdivided entry/exit hole with 6–8 radial triangular petals curled outward along the velocity vector via shape keys (`0.0 → 1.0` over `6–10f`), showing bright exposed raw-metal edge material.
3. **Drywall / Ceramic Dust Burst**: Expanding backlit `Principled Volume` puff (`Density 0.14–0.22`, `Anisotropy 0.42`) + `12–20` small beveled active RigidBody chips released at `kinematic_until_frame=f_hit`.
4. **Voronoi Masonry / Ceramic / Glass Shatter**: `shatter_mesh_voronoi(..., shard_count=25..40, bevel_width=0.0008, inner_material=raw_fracture_mat, hide_original_at_frame=f_hit)` + passive ground collider + `bake_all_simulations()`.

---

## 4. Cutaway Hierarchy (3 Proven Production Methods)

Pick the highest-fidelity method the shot allows; never leave blurry grey transparent plastic over hero internals.

### Method 1 — Live `EXACT` Boolean / Solid Laminated (`Solidify + Bevel`, `4–8 mm` walls) / Cover Removal

Best for hard-surface machines, gun receivers, engines, batteries, and layered armor. Zero transparency sorting artifacts.

```python
# Option A: Solid laminated housing wall (4–8 mm real thickness) + live animated cutter
sol = housing_obj.modifiers.new("WallThickness", "SOLIDIFY")
sol.thickness = 0.006  # 6 mm solid wall
sol.offset = -1.0
phys.add_live_boolean_cutaway(
    target_obj=housing_obj, cutter_obj=cut_box,
    inner_cap_material=mats["machined_cross_section"], bevel_cut_m=0.0010,
)
# Animate cut_box sliding in over 24 frames (e.g., Beat 2 cutaway reveal)
cut_box.location.x = -0.35; cut_box.keyframe_insert("location", frame=300)
cut_box.location.x =  0.00; cut_box.keyframe_insert("location", frame=324)
```

### Method 2 — Soft Peephole Cutaway (Beat 1C / Medical / Armor Window)

Cuts a smooth circular glowing-rimmed window around `peephole_empty`. Strictly gated via `MapRange(0.0005..0.004)` so `PeepholeRadius == 0.0` guarantees **100% solid opaque original materials** on all other frames.

```python
def apply_peephole_cutaway(obj, peephole_empty, f_open: int, f_close: int, max_radius_m: float = 0.115):
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        if mat.users > 1:  # Isolate shared mats so other actors stay solid
            mat = mat.copy()
            slot.material = mat
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        orig_sock = out.inputs["Surface"].links[0].from_socket
        nt.links.remove(out.inputs["Surface"].links[0])

        tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = peephole_empty
        vlen = nt.nodes.new("ShaderNodeVectorMath"); vlen.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], vlen.inputs[0])

        val_r = nt.nodes.new("ShaderNodeValue"); val_r.name = "PeepholeRadius"
        for fr, rv in ((1, 0.0), (f_open, 0.0), (f_open + 20, max_radius_m), (f_close, max_radius_m), (f_close + 1, 0.0)):
            val_r.outputs[0].default_value = rv
            val_r.outputs[0].keyframe_insert("default_value", frame=fr)

        # Gate: strictly 0.0 when PeepholeRadius <= 0.0005
        mr_open = nt.nodes.new("ShaderNodeMapRange"); mr_open.clamp = True
        mr_open.inputs["From Min"].default_value, mr_open.inputs["From Max"].default_value = 0.0005, 0.004
        nt.links.new(val_r.outputs[0], mr_open.inputs["Value"])

        # Smoothstep hole: [max(0, R - 0.009), max(0.0002, R)]
        r_out = nt.nodes.new("ShaderNodeMath"); r_out.operation = "MAXIMUM"; r_out.inputs[1].default_value = 0.0002
        r_sub = nt.nodes.new("ShaderNodeMath"); r_sub.operation = "SUBTRACT"; r_sub.inputs[1].default_value = 0.009
        r_in  = nt.nodes.new("ShaderNodeMath"); r_in.operation = "MAXIMUM"; r_in.inputs[1].default_value = 0.0
        nt.links.new(val_r.outputs[0], r_out.inputs[0])
        nt.links.new(r_out.outputs["Value"], r_sub.inputs[0])
        nt.links.new(r_sub.outputs["Value"], r_in.inputs[0])

        mr_cut = nt.nodes.new("ShaderNodeMapRange"); mr_cut.interpolation_type = "SMOOTHSTEP"; mr_cut.clamp = True
        nt.links.new(vlen.outputs["Value"], mr_cut.inputs["Value"])
        nt.links.new(r_in.outputs["Value"], mr_cut.inputs["From Min"])
        nt.links.new(r_out.outputs["Value"], mr_cut.inputs["From Max"])

        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.use_clamp = True; inv.inputs[0].default_value = 1.0
        nt.links.new(mr_cut.outputs["Result"], inv.inputs[1])
        hole_fac = nt.nodes.new("ShaderNodeMath"); hole_fac.operation = "MULTIPLY"; hole_fac.use_clamp = True
        nt.links.new(inv.outputs["Value"], hole_fac.inputs[0])
        nt.links.new(mr_open.outputs["Result"], hole_fac.inputs[1])

        # Glowing cyan rim around |dist - R| <= 6.5 mm
        d_sub = nt.nodes.new("ShaderNodeMath"); d_sub.operation = "SUBTRACT"
        d_abs = nt.nodes.new("ShaderNodeMath"); d_abs.operation = "ABSOLUTE"
        nt.links.new(vlen.outputs["Value"], d_sub.inputs[0]); nt.links.new(val_r.outputs[0], d_sub.inputs[1])
        nt.links.new(d_sub.outputs["Value"], d_abs.inputs[0])
        mr_rim = nt.nodes.new("ShaderNodeMapRange"); mr_rim.interpolation_type = "SMOOTHSTEP"; mr_rim.clamp = True
        mr_rim.inputs["From Min"].default_value, mr_rim.inputs["From Max"].default_value = 0.0, 0.0065
        mr_rim.inputs["To Min"].default_value, mr_rim.inputs["To Max"].default_value = 4.2, 0.0
        nt.links.new(d_abs.outputs["Value"], mr_rim.inputs["Value"])
        rim_str = nt.nodes.new("ShaderNodeMath"); rim_str.operation = "MULTIPLY"
        nt.links.new(mr_rim.outputs["Result"], rim_str.inputs[0]); nt.links.new(mr_open.outputs["Result"], rim_str.inputs[1])

        em_rim = nt.nodes.new("ShaderNodeEmission"); em_rim.inputs["Color"].default_value = (0.12, 0.88, 1.0, 1.0)
        nt.links.new(rim_str.outputs["Value"], em_rim.inputs["Strength"])
        add_rim = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(orig_sock, add_rim.inputs[0]); nt.links.new(em_rim.outputs["Emission"], add_rim.inputs[1])

        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(hole_fac.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(add_rim.outputs["Shader"], mix.inputs[1]); nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
```

### Method 3 — Hollow Fresnel X-Ray (Skeleton / Fuselage Only)

Rules: (1) Fade clothes, hair, brows, lashes, eyes, and teeth to **100% transparent** (`is_fade_out=True`) before peak X-ray; (2) Keep body/fuselage shell hollow via `AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * pow(LayerWeight.Facing, 3.8))`; (3) Conditional shadow-ray bypass whenever `XRayBody > 0`; (4) Force **`XRayBody = 0.0` on Beat 6**; (5) Enclosed glass opacity `<= 0.24` (`front_glass <= 0.14`).

```python
def patch_hollow_fresnel_xray(objs, is_fade_out: bool, xray_nodes: list) -> None:
    for obj in objs:
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            if mat.users > 1:
                mat = mat.copy(); slot.material = mat
            nt = mat.node_tree
            out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            orig = out.inputs["Surface"].links[0].from_socket
            nt.links.remove(out.inputs["Surface"].links[0])

            val = nt.nodes.new("ShaderNodeValue"); val.name = "XRayBody"; val.outputs[0].default_value = 0.0
            lp = nt.nodes.new("ShaderNodeLightPath")
            tr_clear = nt.nodes.new("ShaderNodeBsdfTransparent")

            if is_fade_out:
                # Clothes, hair, eyes, teeth fade 100% clear (zero ghost teeth/eyeballs!)
                sh = nt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY"; sh.use_clamp = True
                nt.links.new(val.outputs[0], sh.inputs[0]); nt.links.new(lp.outputs["Is Shadow Ray"], sh.inputs[1])
                fac = nt.nodes.new("ShaderNodeMath"); fac.operation = "MAXIMUM"; fac.use_clamp = True
                nt.links.new(val.outputs[0], fac.inputs[0]); nt.links.new(sh.outputs["Value"], fac.inputs[1])
                mix = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(fac.outputs["Value"], mix.inputs["Fac"])
                nt.links.new(orig, mix.inputs[1]); nt.links.new(tr_clear.outputs["BSDF"], mix.inputs[2])
                nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
            else:
                # Hollow shell: AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * Facing^3.8)
                geom = nt.nodes.new("ShaderNodeNewGeometry")
                not_bf = nt.nodes.new("ShaderNodeMath"); not_bf.operation = "SUBTRACT"; not_bf.use_clamp = True; not_bf.inputs[0].default_value = 1.0
                nt.links.new(geom.outputs["Backfacing"], not_bf.inputs[1])

                lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
                pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.use_clamp = True; pw.inputs[1].default_value = 3.8
                nt.links.new(lw.outputs["Facing"], pw.inputs[0])

                cf = nt.nodes.new("ShaderNodeMath"); cf.operation = "MULTIPLY"; cf.use_clamp = True
                nt.links.new(lp.outputs["Is Camera Ray"], cf.inputs[0]); nt.links.new(not_bf.outputs["Value"], cf.inputs[1])
                rg = nt.nodes.new("ShaderNodeMath"); rg.operation = "MULTIPLY"; rg.use_clamp = True
                nt.links.new(cf.outputs["Value"], rg.inputs[0]); nt.links.new(pw.outputs["Value"], rg.inputs[1])
                rs = nt.nodes.new("ShaderNodeMath"); rs.operation = "MULTIPLY"; rs.inputs[1].default_value = 1.15
                nt.links.new(rg.outputs["Value"], rs.inputs[0])

                tr_x = nt.nodes.new("ShaderNodeBsdfTransparent"); tr_x.inputs["Color"].default_value = (0.96, 0.99, 1.0, 1.0)
                em_x = nt.nodes.new("ShaderNodeEmission"); em_x.inputs["Color"].default_value = (0.08, 0.68, 1.0, 1.0)
                nt.links.new(rs.outputs["Value"], em_x.inputs["Strength"])
                add_x = nt.nodes.new("ShaderNodeAddShader")
                nt.links.new(tr_x.outputs["BSDF"], add_x.inputs[0]); nt.links.new(em_x.outputs["Emission"], add_x.inputs[1])

                body_mix = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(val.outputs[0], body_mix.inputs["Fac"])
                nt.links.new(orig, body_mix.inputs[1]); nt.links.new(add_x.outputs["Shader"], body_mix.inputs[2])

                # Conditional shadow bypass: active whenever XRayBody > 0
                sh_on = nt.nodes.new("ShaderNodeMapRange"); sh_on.clamp = True
                sh_on.inputs["From Min"].default_value, sh_on.inputs["From Max"].default_value = 0.0, 0.05
                nt.links.new(val.outputs[0], sh_on.inputs["Value"])
                sh_gate = nt.nodes.new("ShaderNodeMath"); sh_gate.operation = "MULTIPLY"; sh_gate.use_clamp = True
                nt.links.new(sh_on.outputs["Result"], sh_gate.inputs[0]); nt.links.new(lp.outputs["Is Shadow Ray"], sh_gate.inputs[1])

                final = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(sh_gate.outputs["Value"], final.inputs["Fac"])
                nt.links.new(body_mix.outputs["Shader"], final.inputs[1]); nt.links.new(tr_clear.outputs["BSDF"], final.inputs[2])
                nt.links.new(final.outputs["Shader"], out.inputs["Surface"])
            xray_nodes.append(val)
```

---

## 5. 100% Local-Space Shaders & Volumetric VFX

### 5.1 Local-Space Binding Law (`ScanZ`, `BurnZ`, `TexWave`, 4D `TexNoise(W)`)

**NEVER** use `Geometry.Position` (World Space) for `ScanZ`, `BurnZ`, `TexWave`, plasma, or bump — any prop translation, tumble, or multi-stage `+40 m` offset will make the texture swim. Always bind `ShaderNodeTexCoord.object = local_root_empty` and use `tc.outputs["Object"]` (sync `local_root_empty` with exploded panel motion!).

```python
# Local-space ScanZ / BurnZ vertical sweep (locked to moving prop root!)
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.object = prop_root_empty
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])

scan_z = nt.nodes.new("ShaderNodeValue"); scan_z.name = "ScanZ"  # Keyframe linearly across local Z!
sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
nt.links.new(sep.outputs["Z"], sub.inputs[0]); nt.links.new(scan_z.outputs[0], sub.inputs[1])
mask = nt.nodes.new("ShaderNodeMapRange"); mask.clamp = True
mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = -0.0028, 0.0038
nt.links.new(sub.outputs["Value"], mask.inputs["Value"])  # 0 below ScanZ, 1 above ScanZ

# 4D Local-Space Plasma / Boiling Energy (`TexNoise(4D)` with keyframed W)
n4d = nt.nodes.new("ShaderNodeTexNoise")
n4d.noise_dimensions = "4D"
n4d.inputs["Scale"].default_value, n4d.inputs["Detail"].default_value = 14.5, 8.0
nt.links.new(tc.outputs["Object"], n4d.inputs["Vector"])
for fr, w in ((1, 0.0), (630, 0.5), (1050, 9.5), (1800, 12.0)):
    n4d.inputs["W"].default_value = w
    n4d.inputs["W"].keyframe_insert("default_value", frame=fr)
```

### 5.2 Diegetic Visual Storytelling (ZERO Floating 3D Plaques by Default)

Replace floating text boxes with physics-native visual cues:
- **Mesh Highlight Pulses**: Keyframe `Emission Strength` `0.0 → 0.8–1.8 → 0.0` over `0.8–1.5 s` on the active internal component (or silicon nano-grid).
- **Wave Contours (`TexWave`)**: Local-space `ShaderNodeTexWave(wave_type="RINGS")` + animated `"Phase Offset"` or `"WaveRadius"` Value node for shockwaves and backface craters.
- **Vascular / Nerve 3D Splines**: Real 3D beveled `CURVE` tubes (`bevel_depth = 0.0002–0.0005 m` → `0.4–1.0 mm` Ø, `Emission 4.5–6.0`) inside backlit SSS organs (zero alpha cards).
- **Diegetic Hazard Lamps**: Crimson/cyan emissives recessed inside switches, gauges, or chambers.
- **3D Scale Props**: Physical anchors (digital caliper readout, 3 stacked vehicles, 180-ton brass weight, salt crystal) instead of text callouts.

### 5.3 Trails, 3-Layer Fire, Sage Vapor, Lasers & Mandatory Shadow Bypass

**Mandatory Shadow-Ray Bypass Helper (required on ALL glass, grates, bio-gel walls, lasers, vortex rings, flames, and X-ray shells):**
```python
def wrap_shadow_bypass(nt, surface_sock, out_node, obj=None) -> None:
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(surface_sock, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out_node.inputs["Surface"])
    if obj is not None:
        obj.visible_shadow = False  # Double guarantee against dark Cycles shadow acne
```

**Mach Trails (Hollow Cyan Vortex Tori `< 0.6 m` → Open Ribbed Slipstream Cone `> 1.5 m`):**
- Close-range (`< 0.6 m` from muzzle/hero): 6–8 wavy hollow cyan torus rings (`AddShader(Transparent, Emission * CameraRay * (1 - Backfacing) * Facing * Noise * 3.2)`), blurred nicely into `0.25–0.45 m` shallow DOF bokeh.
- Long-range (`> 1.5 m`): Open-ended ribbed slipstream cone built with `bmesh.ops.create_cone(..., cap_ends=False)` (or `bpy.ops.mesh.primitive_cone_add(..., end_fill_type="NOTHING")` — **NEVER capped flat discs!**), `visible_shadow = False`.

**3-Layer Fire (Muzzle Flash / Combustion / Thruster):**
1. **3D Displaced Blackbody Flame**: Multi-lobe displaced mesh (`Emission` color ramp: yellow-white core `(1.00, 0.86, 0.30)` → orange-gold `(1.00, 0.52, 0.12)` → deep ember `(0.58, 0.05, 0.004)`), soft edge falloff `pow(1.0 - LayerWeight.Facing, 2.6)` gated to front-facing `Camera + Glossy` rays + shadow bypass.
2. **Backlit `Principled Volume` Smoke**: Soft OIDN-clean plume (`Density 0.14–0.22`, `Anisotropy 0.42`, `QUADRATIC_SPHERE` gradient × 3D `TexNoise(Detail=8, Distortion=1.6)`).
3. **Ember / Spark Streaks**: `3400K` emissive capsules (`Emission 18–24`, `visible_shadow = False`) moving fast with **`scene.render.motion_blur_shutter = 0.55–0.65`** for true optical motion streaks.

**Desaturated Sage Vapor (`Sat <= 22%`, `#89aa89` — NEVER Neon Green or Flat Cards):**
```python
def build_sage_vapor_volume(name="Mat_SageVapor", density: float = 0.24):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.25, 0.40, 0.25, 1.0)  # Linear for #89aa89 (Sat <= 22%)
    vol.inputs["Anisotropy"].default_value = 0.42

    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 2.2, 8.0
    n.inputs["Roughness"].default_value, n.inputs["Distortion"].default_value = 0.68, 1.65
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange"); mr.clamp = True
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.34, 0.78
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], m1.inputs[0]); nt.links.new(mr.outputs["Result"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = density
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(m2.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat
```

**Additive Fresnel Laser Beam (`Transparent + Emission`, Shadow-Bypassed):**
```python
def build_fresnel_laser(name="Mat_Laser", col_edge=(1.0, 0.16, 0.04, 1.0), col_core=(1.0, 0.54, 0.18, 1.0), strength=5.5):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.38
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.use_clamp = True; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    core = nt.nodes.new("ShaderNodeMath"); core.operation = "POWER"; core.use_clamp = True; core.inputs[1].default_value = 1.65
    nt.links.new(inv.outputs["Value"], core.inputs[0])

    # Blender 5.3 ShaderNodeMix RGBA -> inputs[0]=Fac, [6]=A, [7]=B
    mix_c = nt.nodes.new("ShaderNodeMix"); mix_c.data_type = "RGBA"
    mix_c.inputs[6].default_value, mix_c.inputs[7].default_value = col_edge, col_core
    nt.links.new(core.outputs["Value"], mix_c.inputs[0])

    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix_c.outputs[2], em.inputs["Color"])
    s_mul = nt.nodes.new("ShaderNodeMath"); s_mul.operation = "MULTIPLY"; s_mul.inputs[1].default_value = strength
    nt.links.new(core.outputs["Value"], s_mul.inputs[0])
    nt.links.new(s_mul.outputs["Value"], em.inputs["Strength"])

    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs["BSDF"], add.inputs[0]); nt.links.new(em.outputs["Emission"], add.inputs[1])
    wrap_shadow_bypass(nt, add.outputs["Shader"], out)
    return mat
```
