# 04 — Blender 5.3 Scene Assembly, 9-Source Real Assets, 4 Lighting Modes, 16-Bit AgX & API Traps

Definitive copy-pasteable engineering reference for Blender 5.3.0 Cycles (`OPTIX` + GPU `OIDN`, Native 4K `2160×3840 @ 60 fps`, 16-bit PNG + scene-referred linear `AgX`) across this studio repository.

---

## 1. Deterministic 9-Step `build_*_scene.py` Architecture & `<= 350` Lines/File Layout

Every episode's master builder (`episodes/<slug>/src/build_<slug>_scene.py`) MUST be deterministic, idempotent, and `<= 350` lines.

### Exact 9-Step Build Order

1. **Reset clean**: `bpy.ops.wm.read_factory_settings(use_empty=True)`
2. **16-bit AgX + Cycles GPU**: `studio_compositor.configure_16bit_agx_render(...)`, `scene.render.use_persistent_data = True`, `scene.cycles.transparent_max_bounces = 20` (`>= 18`)
3. **Linear-Light Compositor**: `studio_compositor.setup_agx_compositor(mode="cinema"|"clinical"|"action", ...)`
4. **Local-Space Roots**: `_create_local_roots(col)` — hidden `PLAIN_AXES` Empties bound to `TexCoord.Object` so procedural shaders, `TexWave`, peepholes, and scanlines never drift in World Space
5. **Materials**: `<slug>_materials.build_all_materials(local_roots)`
6. **Environment & Lighting**: `<slug>_env.build_environment_and_lighting(col, mats, local_roots)`
7. **Hero Assets & VFX**: `hero_<slug>.build_hero_assets(col, mats, local_roots)`
8. **Characters (if present)**: `characters.build_characters(col, mats, local_roots)` (after environment/props so hand/contact IK matches exact world coords)
9. **Camera & Depsgraph Lock**: `cam_obj = cinema_camera.build_cinema_camera(col)`, `scene.camera = cam_obj`, `scene.frame_set(1)`, `bpy.context.view_layer.update()`

### Copy-Pasteable `build_<slug>_scene.py` + Mandatory CLI Contract

Every scene builder MUST expose the exact 8 CLI flags below after Blender's `--` separator (`blender -b -P src/build_<slug>_scene.py -- --preview-frames 1,90,600 --scale 80 --samples 16`).

```python
from __future__ import annotations

import argparse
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

import slug_contract as C  # noqa: E402
import slug_materials  # noqa: E402
import slug_env  # noqa: E402
import hero_slug  # noqa: E402
import cinema_camera  # noqa: E402
import studio_compositor  # noqa: E402


def _make_empty(name: str, loc: tuple[float, float, float], col: bpy.types.Collection) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.04
    obj.location = loc
    obj.hide_render = True
    obj.hide_viewport = True
    col.objects.link(obj)
    return obj


def _create_local_roots(col: bpy.types.Collection) -> dict[str, bpy.types.Object]:
    return {
        "stage1": _make_empty("Root_Stage1", (0.0, 0.0, 0.0), col),
        "hero": _make_empty("Root_Hero", C.HERO_ORIGIN, col),
        "stage2": _make_empty("Root_Stage2", C.STAGE2_ORIGIN, col),
    }


def build_scene(samples: int = 16, scale_pct: int = 200, use_8bit: bool = False) -> dict[str, Any]:
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)  # Step 1

    scene = studio_compositor.configure_16bit_agx_render(  # Step 2
        samples=samples,
        scale_pct=scale_pct,
        fps=C.FPS,
        total_frames=C.TOTAL_FRAMES,
        shutter=0.42,
        use_16bit_png=(not use_8bit),
        look="AgX - Punchy",
        exposure=0.0,
    )
    scene.render.use_persistent_data = True
    scene.cycles.transparent_max_bounces = 20

    studio_compositor.setup_agx_compositor(  # Step 3
        mode="cinema",
        glare_threshold=1.35,
        glare_size=0.50,
        glare_strength=0.28,
        dispersion=0.0,
        vignette_factor=0.14,
    )

    col = scene.collection
    local_roots = _create_local_roots(col)                                         # Step 4
    mats = slug_materials.build_all_materials(local_roots)                         # Step 5
    env_info = slug_env.build_environment_and_lighting(col, mats, local_roots)     # Step 6
    assets_info = hero_slug.build_hero_assets(col, mats, local_roots)              # Step 7
    # chars_info = characters.build_characters(col, mats, local_roots)             # Step 8 (if cast)
    cam_obj = cinema_camera.build_cinema_camera(col)                               # Step 9
    scene.camera = cam_obj

    scene.frame_set(1)
    bpy.context.view_layer.update()
    print(f"[Build DONE] Scene assembled in {time.time() - t0:.1f}s", flush=True)
    return {"scene": scene, "local_roots": local_roots, "materials": mats, "env": env_info, "assets": assets_info, "camera": cam_obj}


def _parse_frames_csv(csv_str: str) -> list[int]:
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
    return sorted(set(f for f in out if 1 <= f <= C.TOTAL_FRAMES))


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", default="")
    ap.add_argument("--frame-start", type=int, default=1)
    ap.add_argument("--frame-end", type=int, default=C.TOTAL_FRAMES)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--scale", type=int, default=200)
    ap.add_argument("--frames-dir", default="/tmp/episode_frames")
    ap.add_argument("--use-8bit", action="store_true")
    ap.add_argument("--save-blend", default="")
    args = ap.parse_args(argv)

    built = build_scene(samples=args.samples, scale_pct=args.scale, use_8bit=args.use_8bit)
    scene = built["scene"]
    if args.save_blend:
        bp = Path(args.save_blend).resolve()
        bp.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(bp))

    out_dir = Path(args.frames_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    flist = (
        _parse_frames_csv(args.preview_frames)
        if args.preview_frames
        else list(range(max(1, args.frame_start), min(C.TOTAL_FRAMES, args.frame_end) + 1))
    )
    for idx, f in enumerate(flist, start=1):
        scene.frame_set(f)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if idx == 1 or idx % 5 == 0 or idx == len(flist):
            print(f"[Render {idx}/{len(flist)}] frame_{f:04d}.png", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### Hard `<= 350` Lines/File Modular Splitting Pattern (Zero Exceptions)

NO file in an episode (`src/*.py`, `audio/*.py`, `render_on_modal.py`, `*.md`) may exceed `350` lines. Split every large domain behind a `40–70`-line thin facade:

```text
episodes/<slug>/src/
├── <slug>_contract.py       # Pure-Python SSOT (ZERO bpy): FPS, TOTAL_FRAMES, BEATS, EV, kinematics
├── <slug>_materials.py      # Thin facade (~55 lines) -> merges mat_nodes.py + mat_optics.py
│   ├── mat_nodes.py         # Real PBR loaders, metals, plastics, textiles, Blender 5.3 node helpers
│   └── mat_optics.py        # Glass, liquids, plasma, bio-gel, X-ray, animated emission shaders
├── <slug>_env.py            # Thin facade (~65 lines) -> merges env_stage1.py + env_stage2.py
│   ├── env_stage1.py        # Stage 1 set, HDRI world, area lights + keyframe_light_windows
│   └── env_stage2.py        # Stage 2 cutaway/macro/vacuum set + secondary lighting windows
├── hero_<slug>.py           # Thin facade (~45 lines) -> merges hero_*_zone1..3.py
│   ├── hero_<slug>_zone1.py # Beat 1–2 hero assembly
│   ├── hero_<slug>_zone2.py # Beat 3–4 hero assembly
│   └── hero_<slug>_zone3.py # Beat 5–6 climax/payoff assembly
├── characters.py            # MPFB2 / Blendkit rigged actors + somatic acting (split if >350 lines)
├── cinema_camera.py         # 3-shot hook + 3-speed cadence + CONSTANT cut interpolation
├── verify_framing.py        # Pure-Python <0.2s 8-corner + NDC + ray-plane clearance QA
└── build_<slug>_scene.py    # 9-step assembler (~150 lines)
```

**Thin Facade Example (`<slug>_materials.py`)**:
```python
from mat_nodes import build_surface_materials
from mat_optics import build_optical_materials

def build_all_materials(local_roots: dict[str, Any]) -> dict[str, Any]:
    mats: dict[str, Any] = {}
    mats.update(build_surface_materials(local_roots))
    mats.update(build_optical_materials(local_roots))
    return mats
```

---

## 2. 9-Source Real-Asset Discovery & 4K PBR (`src/cc0_assets.py`)

`src/cc0_assets.py` is zero-login, headless Modal-ready, and caches onto `/mnt/studio_cache/cc0` (`STUDIO_CC0_CACHE` env override, `/tmp/studio_cc0_cache` local fallback).

### Step-0 Mandatory CLI Discovery (Run BEFORE Writing Code)

```bash
# 1. Blendkit (25k+ free Cycles .blend models, 699 rigged characters, materials, HDRIs)
python3 src/cc0_assets.py search --source blendkit --type models --query "soldier rigged" --limit 12
python3 src/cc0_assets.py search --source blendkit --type materials --query "brushed steel" --cc0-only

# 2. Poly Haven (522 CC0 .gltf models, 4K PBR textures, 32-bit .exr HDRIs)
python3 src/cc0_assets.py search --source polyhaven --type models --query "microscope desk lamp"
python3 src/cc0_assets.py search --source polyhaven --type hdris  --query "hospital workshop studio"
python3 src/cc0_assets.py search --source polyhaven --type textures --query "concrete asphalt wood"

# 3. AmbientCG v2 (2K/4K/8K PBR Materials, Decals, HDRIs)
python3 src/cc0_assets.py search --source ambientcg --type textures --query "brushed metal carbon"
python3 src/cc0_assets.py search --source ambientcg --type decals --query "stain crack"

# 4. NIH HuBMAP HRA (71 clean .glb human organs, CC-BY 4.0)
python3 src/cc0_assets.py search --source hra --query "heart lung brain kidney eye"

# 5. NASA 3D Resources (257 Public-Domain .glb/.blend/.stl spacecraft, suits, asteroids)
python3 src/cc0_assets.py search --source nasa --query "apollo shuttle spacesuit"

# 6. Printables GraphQL (2M+ mechanical CAD .stl gears, locks, turbines, syringes)
python3 src/cc0_assets.py search --source printables --query "watch escapement turbine gear"

# 7. Icosa Gallery (open Google Poly .glb/.gltf props & vehicles)
python3 src/cc0_assets.py search --source icosa --query "helicopter submarine"

# 8. HDRMaps Freebies (214 unclipped 4K-10K 32-bit .exr skies)
python3 src/cc0_assets.py search --source hdrmaps --query "sunset overcast clear"

# 9. Sketchfab (optional; requires SKETCHFAB_API_TOKEN)
python3 src/cc0_assets.py search --source sketchfab --query "turbine cutaway"

# Pre-fetch & verify any asset into cache:
python3 src/cc0_assets.py fetch --source polyhaven --type hdri --id studio_small_09 --res 2k
```

### Exact One-Line Blender Loaders (`import cc0_assets as cc0`)

All `load_*` wrappers call `cc0.import_3d_asset(...)`, which automatically:
- Strips stray `CAMERA`, `LIGHT`, and `LIGHT_PROBE` objects from `.blend` files
- Hides rig bone widgets (`WGT-*`, `WGT_*`, `CS_*`, `WGTS_*`) while preserving Armature skinning
- Parents top-level objects under a single root Empty, scales to `target_max_dim_m`, grounds at `Z = 0.0` (when `ground_z0=True`), and patches imported glass (`Transmission > 0.5`) with a `LightPath.Is Shadow Ray -> Transparent BSDF` bypass.

```python
import cc0_assets as cc0

# 1. Blendkit free Cycles .blend model / rigged character & material
rig_root = cc0.load_blendkit_model("soldier rigged", root_name="Hero_Soldier", collection=col, target_max_dim_m=1.80, ground_z0=True)
bk_mat   = cc0.load_blendkit_material("brushed aluminum")

# 2. Poly Haven CC0 .gltf studio prop
lamp = cc0.load_polyhaven_model("industrial_wall_lamp", res="2k", root_name="PH_Lamp", collection=col, target_max_dim_m=0.35, ground_z0=True)

# 3. NIH HuBMAP Human Reference Atlas .glb organ ("heart", "lung", "brain", "kidney", "liver", "eye")
heart = cc0.load_hra_organ("heart", root_name="Hero_Heart", collection=col, target_max_dim_m=0.14, ground_z0=False)

# 4. Z-Anatomy selective .blend append (3,600+ labeled bones, teeth, jaw, cochlea, muscles, vessels)
jaw = cc0.load_zanatomy_part("mandible molar tooth", root_name="Hero_Jaw", collection=col, target_max_dim_m=0.12, ground_z0=False)

# 5. NASA 3D spacecraft / suit / asteroid (.glb/.blend/.stl)
iss = cc0.load_nasa_model("international_space_station", root_name="Hero_ISS", collection=col, target_max_dim_m=2.0, ground_z0=False)

# 6. Smithsonian 3D photogrammetry .glb (by package UUID from 3d-api.si.edu)
artifact = cc0.load_smithsonian_model("d8c62d28-4ebc-11ea-b77f-2e728ce88125", root_name="SI_Artifact", collection=col, target_max_dim_m=0.40, ground_z0=True)

# 7. Icosa Gallery .glb/.gltf
heli = cc0.load_icosa_model("helicopter", root_name="Hero_Heli", collection=col, target_max_dim_m=3.5, ground_z0=True)

# 8. Printables CAD mechanical .stl (by print ID or search query)
gear = cc0.load_printables_model("planetary gear", root_name="Hero_Gear", collection=col, target_max_dim_m=0.08, ground_z0=True)

# 9. Official MakeHuman / MPFB2 sculpted wardrobe packs & CMU .fbx mocap (2,546 clips)
pack_dir  = cc0.ensure_makehuman_packs(("equipment03", "shirts02", "suits03", "hats02", "hats04", "gloves01", "shoes03", "bodyparts05"))
mocap_fbx = cc0.fetch_cmu_mocap_fbx(clip_id="01_01")
```

### Real 2K/4K Box-Projected PBR (`fetch_polyhaven_pbr`, `fetch_ambientcg_pbr`, `build_pbr_material`)

```python
# Poly Haven PBR (2k or 4k)
ph_maps = cc0.fetch_polyhaven_pbr("concrete_floor_worn_001", res="2k")
mat_floor = cc0.build_pbr_material(
    name="Mat_ConcreteFloor",
    maps=ph_maps,
    scale=1.6,
    box_projection=True,
    box_blend=0.25,
    normal_strength=0.85,
    roughness_mult=1.0,
    tint_rgba=None,
    coord_object=local_roots["stage1"],  # Local-space binding!
)

# AmbientCG v2 PBR or Decal ("2K-JPG", "4K-JPG", "2K-PNG")
acg_maps = cc0.fetch_ambientcg_pbr("Metal034", res="2K-JPG")
mat_steel = cc0.build_pbr_material(
    name="Mat_BrushedSteel",
    maps=acg_maps,
    scale=2.5,
    box_projection=True,
    box_blend=0.25,
    normal_strength=0.70,
    roughness_mult=0.90,
    tint_rgba=(0.88, 0.90, 0.94, 1.0),
    coord_object=local_roots["hero"],
)
```

### Blocked Asset Domains (Enforced by `BLOCKED_ASSET_DOMAINS` in `cc0_assets.py`)

NEVER fetch from these domains (`_assert_safe_url()` raises `ValueError`):
- `ihdri.com` (hijacked domain)
- `freepbr.com` (non-commercial license)
- `rigmodels.com` (unauthorized game rips)
- `readyplayer.me` (dead / deprecated)
- `sharetextures.com` (blocked / broken automated downloads)

### Strict Zero-Boxy-`bmesh` Law

- **NEVER** hand-code `bmesh` cubes, cones, cylinders, or spheres for humans, clothes, tactical vests, helmets, firearms, vehicles, furniture, organs, teeth, animals, or spacecraft when real sculpted/scanned assets exist in the 9 catalogs (or `ai_3d_textured_gen_modal.py` → `cc0.resolve_ai_model(name, episode_dir)` as last-resort custom fallback).
- **Reserve `bmesh` strictly for**:
  1. Boolean cutaway cutters (`studio_physics.add_live_boolean_cutaway`) and clean laminated cutaway shells (`Solidify + Bevel`, `4–8mm` walls)
  2. Micro-beveled mechanical fasteners, knurling, calipers, rails, and stage walls (`bevel 0.0005–0.003m, segs=2–3`)
  3. Dense 3D curve/spline arrays (`50–250+` 3D tubes at `0.4–1.0mm` diameter for vessels, nerves, wiring, hair/filaments — NEVER flat alpha cards)

---

## 3. 4 Lighting Modes (A–D), 32-Bit `.exr` HDRI IBL & Keyframed Stage Windows

### Mandatory 32-Bit `.exr` HDRI World (`cc0_assets.apply_hdri_world`)

Always light reflective metals, wet organs, glass, and eyes with a real 32-bit `.exr` HDRI. Pass `camera_bg_linear` when you want clean studio/cyclorama camera rays while non-camera specular/glossy rays reflect the real `.exr` softboxes or sky!

```python
import cc0_assets as cc0

# Poly Haven .exr with decoupled studio camera background:
world = cc0.apply_hdri_world(
    asset_id="studio_small_09",           # or "hospital_room_2", "kloppenheim_06_puresky", "aircraft_workshop_01"
    res="2k",
    strength=0.45,
    rot_z_deg=32.0,
    camera_bg_linear=(0.016, 0.210, 0.286),  # None = show HDRI directly in camera
    camera_bg_strength=1.0,
)

# HDRMaps 4K/10K unclipped .exr sky override:
exr_4k = cc0.fetch_hdrmaps_exr("202", res="4K")  # "1K" | "2K" | "4K" | "10K"
world = cc0.apply_hdri_world(
    exr_path_override=exr_4k,
    strength=0.85,
    rot_z_deg=110.0,
    camera_bg_linear=None,
)
```

### The 4 Studio Lighting Modes (Exact Recipes & Luminance Targets)

| Mode | Use Case | Recommended `.exr` HDRI | Key / Fill / Practical Setup | Target Telemetry (`qa_strip.py`) |
| :--- | :--- | :--- | :--- | :--- |
| **Mode A: Teal Cyclorama** | Science explainers, hardware & physics demos | `studio_small_09` (`strength 0.35–0.65`) | Matte teal BG `#227e92` = `camera_bg_linear=(0.016, 0.210, 0.286)` (or radial cyan `#479fb5 -> #a7ccc4`) vs warm `3800–4500K` hero key; gate bright `#37edfd` skies via `LightPath.Is Camera Ray` | `mode="general"`: `p50 ≈ 0.30–0.55`, `clipped_white_pct <= 10%` |
| **Mode B: Clinical OR** | Medical, anatomy, dental, surgical cutaways | `hospital_room_2` (`strength 0.70–1.0`) | `1.5–2.0m` `6000K` overhead softbox + powder-blue bounce `linear (0.24, 0.50, 0.78)` + `8000K` shadow fill + cavity AO; compositor `mode="clinical"` (zero vignette, zero CA) | `mode="clinical"`: **`p50 = 0.62–0.72`**, **`p05 >= 0.28`** (hard gate: `p50 >= 0.58, p05 >= 0.28`) |
| **Mode C: Architectural / Outdoor / Workshop** | Vehicles, ballistics, labs, interiors, workbenches | `kloppenheim_06_puresky` / `aircraft_workshop_01` / HDRMaps `4K–10K` | `6000–8000K` `.exr` sky + crisp `0.6°–1.2°` Sun shadows vs `2600–3400K` practicals; **`5600K` LED troffers (`Strength 8–14`)** recessed in `#15161a` ceilings; **`2.5–3.5×` bright doorways**; real exterior behind windows | `mode="general"`: `p50 ≈ 0.22–0.52`, `p05 >= 0.04`, `clipped_white_pct <= 14%` |
| **Mode D: Nocturnal / Satin Macro / Space** | Night interiors, luxury/insect macro, orbital/vacuum | `studio_small_09` (`strength 0.12–0.28`) or black world for space | **Nocturnal**: `2000–2200K` micro-practical (`Radius 0.015–0.025m`) vs `sRGB (6, 9, 20)` shadows. **Satin Macro**: warm-mauve stage (`Metallic 0.40–0.55, Roughness 0.25–0.34`). **Space**: `#020202` void + `1.018×` Earth Fresnel limb + sharp Sun key | **Space**: `mode="space"` (**`p05 <= 0.06`**, target `< 0.008` / `< 2/255`). **Macro/Night**: `mode="general"`, `p50 >= 0.05` |

### `create_area_light` Aiming & `keyframe_light_windows` (`CONSTANT` Stage Switching)

When an episode uses multi-stage sets (e.g., Stage 1 Workbench + Stage 2 Vacuum Chamber), ALWAYS isolate each stage's lights with `CONSTANT` keyframes at `{f0 - 1, f0, f1, f1 + 1}` so lights snap cleanly across cuts with zero bleed or motion-blur ramps:

```python
import math
import bpy
from mathutils import Euler, Vector

def create_area_light(
    col: bpy.types.Collection,
    name: str,
    loc: tuple[float, float, float],
    tgt: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float],
    size: float,
    spread_deg: float = 92.0,
) -> bpy.types.Object:
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = float(energy)
    ld.color = color
    ld.shape = "SQUARE"
    ld.size = float(size)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    obj.rotation_euler = (
        d.normalized().to_track_quat("-Z", "Y").to_euler("XYZ")
        if d.length > 1e-6
        else Euler((0.0, 0.0, 0.0), "XYZ")
    )
    if hasattr(obj, "visible_camera"):
        obj.visible_camera = False
    col.objects.link(obj)
    return obj


def keyframe_light_windows(
    light_obj: bpy.types.Object,
    on_energy: float,
    windows: tuple[tuple[int, int], ...],
    total_frames: int = 1800,
) -> None:
    """Snap a light ON strictly inside `windows` using Blender 5.3 Slotted-Action CONSTANT keys."""
    ld = light_obj.data
    frames: set[int] = {1, total_frames}
    for f0, f1 in windows:
        frames.update(f for f in (f0 - 1, f0, f1, f1 + 1) if 1 <= f <= total_frames)
    for f in sorted(frames):
        is_on = any(f0 <= f <= f1 for f0, f1 in windows)
        ld.energy = float(on_energy if is_on else 0.0)
        ld.keyframe_insert("energy", frame=f)
        light_obj.hide_render = not is_on
        light_obj.hide_viewport = not is_on
        light_obj.keyframe_insert("hide_render", frame=f)
        light_obj.keyframe_insert("hide_viewport", frame=f)
    for id_blk, prefix in ((ld, "energy"), (light_obj, "hide_")):
        ad = getattr(id_blk, "animation_data", None)
        if ad and ad.action:
            for fc in iter_action_fcurves(ad.action):
                if fc.data_path.startswith(prefix):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
```

---

## 4. 16-Bit AgX Optical Compositor (`src/studio_compositor.py`), Skin & Eyes

### Exact `studio_compositor.py` Calls

```python
import studio_compositor

# 1. Configure 16-bit PNG + Cycles OPTIX/CUDA + GPU OIDN + AgX
scene = studio_compositor.configure_16bit_agx_render(
    samples=16,                   # 16 for QA/Native-4K; 8-10 for --draft-preview
    scale_pct=200,                # 200 -> 2160x3840 Native 4K; 67-80 -> 724x1286 / 864x1536 QA
    fps=60,
    total_frames=1800,
    shutter=0.42,                 # 0.35-0.50 standard; 0.55-0.65 projectiles/wheels/limbs
    use_16bit_png=True,           # color_depth="16", compression=15
    look="AgX - Punchy",          # or "AgX - Medium High Contrast" for specular macro
    exposure=0.0,                 # tune (-0.65..+0.35) if highlights clip
)

# 2. Build Blender 5.3 scene-referred linear CompositorNodeTree (runs on CPU for headless stability)
studio_compositor.setup_agx_compositor(
    mode="cinema",                # "cinema" | "clinical" | "action"
    glare_threshold=1.15,         # raise to 1.8-2.2 on bright emissive/laser scenes
    glare_size=0.55,
    glare_strength=0.35,          # lower to 0.15-0.20 on crisp macro text/dies
    dispersion=0.0,               # clamped <=0.002 in "cinema", 0.0 in "clinical", <=0.006 in "action"
    vignette_factor=0.18,         # forced 0.0 in "clinical" mode to protect p05 >= 0.28
    shadow_lift_rgba=(0.985, 0.992, 1.012, 1.0),
    highlight_gain_rgba=(1.025, 1.010, 0.988, 1.0),
)

# 3. 6-blade slightly anamorphic ARRI/Cooke polygonal cinema bokeh
studio_compositor.configure_cinema_dof(
    cam_data=cam_obj.data,
    focus_distance=1.5,
    fstop=2.0,
    blades=6,
    ratio=1.05,
    rotation_rad=0.26,
)
```

| `setup_agx_compositor` Mode | Lift / Gain | Vignette | Max Dispersion | Glare Threshold |
| :--- | :--- | :--- | :--- | :--- |
| `"clinical"` | Neutral `(1,1,1,1)` | Forced `0.0` | Forced `0.0` | `>= 1.6` |
| `"cinema"` | Cool lift / warm gain | `0.10–0.18` | Clamped `<= 0.002` (`0.0` preferred on faces/eyes) | `1.15–2.20` |
| `"action"` | Cool lift / warm gain | `0.15–0.22` | Clamped `<= 0.006` (wide vehicles/ballistics only) | `1.00–1.40` |

> Skip FFmpeg post-bloom when `setup_agx_compositor` Fog Glow is active so highlights never double-bloom.

### Mandatory AgX Warm Skin Grading (`warm_grade_mpfb_skin`)

MPFB2 4K `ENHANCED_SSS` skin renders chalky under `AgX` unless graded non-destructively inside every copied `Principled BSDF` group (preserving 100% of 4K pores, lips, and brow shading):

```python
def warm_grade_mpfb_skin(
    body_obj: bpy.types.Object,
    gamma: float = 1.16,
    hue: float = 0.495,
    saturation: float = 1.16,
    value: float = 0.84,
    sss_weight: float = 0.28,           # 0.22-0.35 base; boost 0.50-0.85 on backlit ears/fingertips
    sss_radius: tuple[float, float, float] = (1.0, 0.35, 0.20),  # (1.0, 0.22, 0.12) for backlit ears
) -> None:
    visited: set[int] = set()

    def _walk(nt) -> None:
        if nt is None or id(nt) in visited:
            return
        visited.add(id(nt))
        for node in nt.nodes:
            if node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if node.node_tree.users > 1:
                    node.node_tree = node.node_tree.copy()
                _walk(node.node_tree)
            elif node.type == "BSDF_PRINCIPLED":
                bc = node.inputs.get("Base Color")
                if bc is not None and bc.is_linked:
                    src_sock = bc.links[0].from_socket
                    nt.links.remove(bc.links[0])
                    gam = nt.nodes.new("ShaderNodeGamma")
                    gam.inputs["Gamma"].default_value = gamma
                    hsv = nt.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Hue"].default_value = hue
                    hsv.inputs["Saturation"].default_value = saturation
                    hsv.inputs["Value"].default_value = value
                    nt.links.new(src_sock, gam.inputs["Color"])
                    nt.links.new(gam.outputs["Color"], hsv.inputs["Color"])
                    nt.links.new(hsv.outputs["Color"], bc)
                if "Roughness" in node.inputs and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value = 0.44
                if "Specular IOR Level" in node.inputs and not node.inputs["Specular IOR Level"].is_linked:
                    node.inputs["Specular IOR Level"].default_value = 0.42
                if "Subsurface Weight" in node.inputs and not node.inputs["Subsurface Weight"].is_linked:
                    node.inputs["Subsurface Weight"].default_value = sss_weight
                if "Subsurface Radius" in node.inputs and not node.inputs["Subsurface Radius"].is_linked:
                    node.inputs["Subsurface Radius"].default_value = sss_radius
                if hasattr(node, "subsurface_method"):
                    node.subsurface_method = "RANDOM_WALK_SKIN"

    for slot in body_obj.material_slots:
        mat = slot.material
        if mat and mat.use_nodes and mat.node_tree:
            if mat.users > 1:
                mat = mat.copy()
                slot.material = mat
            _walk(mat.node_tree)
```

### Photoreal Eyes, Tear Meniscus & Catchlight Recipe (`src/mpfb_characters.py`)

Double-shell refractive corneas go pitch black in Cycles (`caustics_refractive = False`) unless patched:
1. **Disable shadow casting** on eyeballs & eyelashes: `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False`.
2. **Isolate per-actor node group**: unconditionally copy `node.node_tree = node.node_tree.copy()` on every `EnhancedEye` group so Actor B never overwrites Actor A.
3. **Inner sclera & iris (`IsInRange == 1`)**:
   - `EyeWhiteColor = (0.95, 0.92, 0.89, 1.0)` (warm ivory, never sterile white)
   - `PupilSize = 0.24`, `InnerLayerRoughness = 0.22`, `IrisToEyeWhiteRelation = 0.36`, `IrisBumpStrength = 0.28`
   - Wire `InnerOuterLayerColorSwitch.outputs["Color"]` → `inner_bsdf.inputs["Emission Color"]` with `Emission Strength = 0.025` (lifts shadowed sclera slightly while keeping the black pupil `0.0`).
4. **Outer wet cornea (`IsInRange == 0`)**:
   - `fac = LayerWeight(Blend=0.34).Fresnel * LightPath.IsCameraRay * (1.0 - Geometry.Backfacing)`
   - `MixShader(fac, TransparentBSDF, GlossyBSDF(Roughness=0.014))` — crisp wet catchlights with zero TIR blackout or shadow blocking.
5. **ECU Tear Meniscus & Catchlight `AREA`**:
   - Add a `0.8 mm` lower-lid curved fluid meniscus (`IOR = 1.333`, `Roughness = 0.02`, `Transmission Weight = 1.0` + shadow-ray bypass) on ECUs.
   - Aim a `0.42 m` square `AREA` catchlight at the eyes: `52 W` day / `62 W` night, `ld.diffuse_factor = 0.11–0.28`, `ld.specular_factor = 1.75–1.80`, `visible_camera = False`.

---

## 5. CRITICAL Blender 5.3 Breaking API Traps (Quick-Lookup Table)

| # | Broken 4.x Pattern (CRASHES / SILENT BUG in 5.3) | Verified Blender 5.3.0 Fix |
| :- | :--- | :--- |
| **1** | `scene.use_nodes = True; nt = scene.node_tree` + `CompositorNodeComposite` + `glare.glare_type = 'FOG_GLOW'` | Create `tree = bpy.data.node_groups.new("StudioAgXCompositor", "CompositorNodeTree")`; assign `scene.compositing_node_group = tree`; expose output socket `tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")`; terminate at `nodes.new("NodeGroupOutput")`; set `scene.render.compositor_device = "CPU"`; set `glare.inputs["Type"].default_value = "Fog Glow"` (`"Quality"`, `"Threshold"`, `"Size"`, `"Strength"` are all **input sockets**, not node attributes!). |
| **2** | Indexing `ShaderNodeMix` by name (`mix.inputs["A"]`) or filtering `[s for s in mix.inputs if s.type == "VALUE"]` (grabs `Factor` at index 0!) | Always slice `mix.inputs[2:]` or use exact socket indices: **`inputs[0]`** = Factor, **`inputs[2], inputs[3]`** = FLOAT A/B (`outputs[0]` = FLOAT Result), **`inputs[4], inputs[5]`** = VECTOR A/B (`outputs[1]` = VECTOR Result), **`inputs[6], inputs[7]`** = RGBA A/B (`outputs[2]` = RGBA Result). |
| **3** | Calling `bm.to_mesh(mesh)` BEFORE `mesh.materials.append(...)` (or calling `mesh.materials.clear()` afterwards) | **ALWAYS append every material slot to `mesh.materials` BEFORE calling `bm.to_mesh(mesh)`**, and NEVER call `mesh.materials.clear()` after `to_mesh` (clamps every face's `material_index` to `0`). |
| **4** | Direct `action.fcurves` access (removed/empty on Blender 5.x Slotted Actions) | Always iterate via `iter_action_fcurves(action)` walking `action.layers -> strip -> channelbags -> fcurves` (snippet below). |
| **5** | Default `cycles.transparent_max_bounces = 8` or solid refractive glass blocking Cycles shadows | Set `scene.cycles.transparent_max_bounces = 20` (`>= 16`) AND wire `LightPath.Is Shadow Ray -> MixShader(Fac, BSDF, TransparentBSDF)` on every glass (`Transmission > 0.5`), bio-gel wall, grate, and Fresnel X-ray shell. |
| **6** | Setting `pb.bone.use_connect = False` in `OBJECT` or `POSE` mode (`AttributeError` / read-only) | Switch the armature to **`EDIT` mode** (`bpy.ops.object.mode_set(mode="EDIT")`) and mutate `arm.data.edit_bones[name].use_connect = False`, then return to `OBJECT` mode. |

### Copy-Pasteable Blender 5.3 Safety Helpers

```python
from typing import Any, Iterator

def iter_action_fcurves(action: Any) -> Iterator[Any]:
    """Blender 5.3 Slotted-Action safe FCurve iterator (with 4.x fallback)."""
    if action is None:
        return
    if getattr(action, "fcurves", None) is not None:
        try:
            yield from action.fcurves
            return
        except Exception:  # noqa: BLE001
            pass
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            for cbag in getattr(strip, "channelbags", ()):
                yield from getattr(cbag, "fcurves", ())


def get_mix_sockets(mix_node: Any) -> tuple[Any, Any, Any]:
    """Return `(A, B, Result)` sockets for Blender 5.3 `ShaderNodeMix` without grabbing `Factor`."""
    dt = getattr(mix_node, "data_type", "FLOAT")
    if dt == "RGBA":
        return mix_node.inputs[6], mix_node.inputs[7], mix_node.outputs[2]
    if dt == "VECTOR":
        return mix_node.inputs[4], mix_node.inputs[5], mix_node.outputs[1]
    return mix_node.inputs[2], mix_node.inputs[3], mix_node.outputs[0]


def make_mesh_from_bmesh(name: str, bm: Any, mats: list[Any], col: Any) -> Any:
    """Append all material slots BEFORE `bm.to_mesh(mesh)` so multi-material indices survive."""
    import bpy
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    for m in mats:
        mesh.materials.append(m)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def add_shadow_ray_bypass(nt: Any, shader_out: Any) -> Any:
    """Route `LightPath.Is Shadow Ray` to `Transparent BSDF` on glass, bio-gel, grates & X-ray shells."""
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(shader_out, mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    return mix.outputs["Shader"]
```

---

## 6. Pre-Render 5-Gate QA & 60-Frame Modal Contact-Sheet Telemetry (`src/qa_strip.py`, `src/studio_modal.py`)

Pass **ALL 5 gates** before launching `--draft-preview` or Native 4K (`2160×3840 @ 60 fps`).

### Gate 1 — Syntax, AST, `<= 350`-Line Cap & Static Blender 5.3 Audit

```bash
cd episodes/<slug>
python3 -m compileall -q src audio
# Hard <= 350 lines/file check (ZERO files may exceed 350 lines):
wc -l src/*.py audio/*.py render_on_modal.py *.md | awk '$1 > 350 && $2 != "total" {print "FAIL >350:", $0; err=1} END {exit err}'
# Static Blender 5.3 & scene architecture audit:
python3 ../../skills/blender-cinema-animation/scripts/audit_animation_scene.py --episode-dir .
```

### Gate 2 — Ray-Verified 8-Corner Framing QA (`< 0.2s`, 100% PASSED)

```bash
python3 src/verify_framing.py
```
Must pass across EVERY beat/sub-shot:
- Hero / eyes inside `NDC Y ∈ [-0.24, +0.60]`, clear of subtitles (`NDC Y >= -0.52`), crown/helmet `NDC Y <= 0.88`
- All 8 bounding corners inside `|NDC X| <= 0.86`, `NDC Y ∈ [-0.52, +0.72]`
- 3D camera-to-hero ray-plane clearance (`_ray_y_at_x`) through doorways, windows, and cutaway portals

### Gate 3 — Live `0.2s` 4K FFmpeg Finishing Dry-Run

```bash
ffmpeg -y -f lavfi -i color=c=0x112233:s=2160x3840:r=60:d=0.2 \
  -i audio/output/master_audio.wav -t 0.2 \
  -filter_complex "[0:v]scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0,subtitles=subtitles/subtitles.ass:fontsdir=subtitles/fonts[v]" \
  -map "[v]" -map 1:a -c:v libx264 -profile:v high -level 5.2 -crf 15 -pix_fmt yuv420p \
  -c:a aac -b:a 320k -ar 48000 -movflags +faststart /tmp/dryrun_4k.mp4
```
*(Note: `scale=2160:3840:flags=lanczos` — never add `:accurate_rnd=1`; subtitles locked at `Y = 1470–1540 px`, `NDC Y = -0.560..-0.568`, Natural Sentence Case.)*

### Gate 4 — Audio Loudness & Event-Sync Audit

```bash
python3 audio/generate_audio.py --rebuild-all
ffmpeg -i audio/output/master_audio.wav -af ebur128=peak=true -f null - 2>&1 | tail -n 15
```
Verify: integrated loudness **`-14.0 ± 0.15 LUFS`**, true peak **`<= -1.5 dBFS`**, `±1f` (`16 ms`) `EV` Foley sync, `250–400 ms` climax BGM mute, continuous room-tone bed, zero voice truncation, and `voice_manifest.json` matching current `AUDIO_VERSION`.

### Gate 5 — Modal `720p+` HD Cycles QA, 60-Frame Contact Sheets & Telemetry (`src/qa_strip.py`, `src/studio_modal.py`)

Pre-warm shared studio assets once into the persistent NVMe Volume (`studio-cc0-volume` mounted at `/mnt/studio_cache`), then render hero frames + the 60-frame (`0.5 s` interval) HD contact sheets:

```bash
# Optional one-time warm-up of default HDRIs & PBR maps into persistent Modal Volume:
modal run src/studio_modal.py --warm-defaults
modal run src/studio_modal.py --list-cache

# Render hero beat frames (720p+ / scale>=67-80, samples>=16, Cycles OPTIX + GPU OIDN):
cd episodes/<slug>
modal run render_on_modal.py --qa-frames "1,90,220,450,780,1080,1380,1680" --samples 16

# Render full 60-frame 0.5s contact-sheet strip + qa_telemetry.json:
modal run render_on_modal.py --qa-strip --workers 10 --samples 16

# Or run telemetry/contact-sheet audit locally on any rendered PNG folder:
python3 ../../src/qa_strip.py --frames-dir qa_frames/ --out-dir qa_frames/ --fps 60 --mode general  # or clinical | space
```

#### Automated `qa_telemetry.json` Pass/Fail Thresholds (`src/qa_strip.py`)

| Condition | Mode | Hard Failure Threshold | Meaning |
| :--- | :--- | :--- | :--- |
| Dark / black frame | `general` / `clinical` | `p50 < 0.035` | Unlit frame, wrong stage light window, or camera inside wall |
| Clinical OR shadow floor | `clinical` | `p05 < 0.28` or `p50 < 0.58` | Shadows too dark for Mode B high-key clinical look |
| Space black floor | `space` | `p05 > 0.06` | Space void washed out (must stay `#020202`) |
| Blown highlights | All modes | `clipped_white_pct > 16.0%` (`luma >= 0.985`) | Overexposed lights, HDRI, or emissive glare |

#### Mandatory `view_file` Visual Inspection Checklist

Inspect **EVERY** rendered `--qa-frames` PNG and both `2160×3200` `qa_strip_p01_*.jpg` / `qa_strip_p02_*.jpg` contact sheets with `view_file` before proceeding:
1. **Frame-1 Mute Test**: `f=1` communicates silhouette, stakes, and curiosity in `< 0.5 s` with sound muted.
2. **AgX Human & Wardrobe Realism**: Warm-graded 4K skin (not pale/chalky), catchlit ivory eyes + tear meniscus, `-Y` rest-facing verified (no backward actors), zero A-pose, 100% real sculpted `.mhclo`/`.blend` garments (zero boxy `bmesh` vests/collars/pockets), clean helmet/mic clearance, crown `NDC Y <= 0.88`.
3. **Real-Asset & Ray-Clear Cinema**: Real Blendkit/PolyHaven/HRA/Z-Anatomy/NASA/Printables meshes, 2K/4K box-projected PBR + `.exr` HDRI reflections, 16-bit AgX `Fog Glow` + 6-blade bokeh, unobstructed doorways/cutaways, zero sclera CA, zero unsolicited 3D text plaques, and `passed=True` in `qa_telemetry.json`.
