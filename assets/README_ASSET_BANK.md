# Asset Bank — Reusable Master `.blend` Files

Extracted headless (Blender 5.3.0, no rendering) from the shipped **S3-01 Dollar Bills V38** build
(`episodes/how-many-dollar-bills-stop-bullet/src/build_dollars_v35.py::build_scene`, which chains
`v35_studio_env`, `v27_studio_mats`, `v35_scene_props` → `v27_hero_gun_bullet`, `v37_gun_and_rewind`
+ `v37_gun_details`, `v36_onbill_fibers` → `v38_macro_lens_bullet`, `v36_stack_and_stop`,
`v36_funeral_payoff`, `v35_rewind_vfx`, `v38_tactile_vfx`). All images packed (`file.pack_all`).
Units: metres, Z-up.

## 1. `goyal_zev_glock_master.blend` (~4.2 MB)
- Collection `GOYAL_ZEV_GLOCK`, root empty **`GOYAL_ZEV_GLOCK_ROOT`** at world origin.
- Child `Hero_V27_GunRoot` (identity under root, snapshot of frame 1) → slide, frame, barrel, trigger,
  V37 details: `Hero_V37_SlideSerrations`, `Hero_V37_SlidePortWindow`, `Hero_V37_SpiralFlutedBarrel`,
  `Hero_V37_GoldBarrelMuzzle`, `Hero_V37_GoldChamberHood`, `Hero_V37_GoldShieldCrest`,
  `Hero_V37_SuppressorSights`, tritium dots, `Hero_V37_FrameHardware`, `Hero_V37_TriggerSafetyBlade`,
  embossed **`Brand_V27_GoyalSMo`** (GOYAL S MO, satin gold).
- `Hero_V27_Bullet` (9mm) and `Hero_V27_BrassCasing`: hidden (viewport+render), parented to root at origin;
  unhide and move them yourself.
- 29 objects (26 meshes), ~37k verts. Bounding box ≈ X −0.106..0.082, Y −0.013..0.012, Z −0.071..0.065 m.
- **Forward axis: muzzle points +X** (muzzle centre ≈ (0.077, 0, 0.048)), up +Z, thin axis Y.
- No animation, cameras, lights or world. Muzzle flash / sparks / smoke VFX excluded.

## 2. `dollar_bill_studio_setup.blend` (~10.7 MB, Git-safe)
- V38 studio: `Env_V35_LocalRoot` hierarchy, `Env_V35_ZackDCyclorama`, 7 lights `L_V35_*`
  (SoftKey, SoftFill, WarmRim, CyanRim, SpecStrip, RearHoleRim, EyeCatchlight),
  world `StudioHDRIWorld` (`studio_small_09_4k.exr`), AgX - Punchy view + cinema compositor
  (CPU), Cycles settings from the build.
- Bill stack & macro: `Hero_V27_Stack*`, `Hero_V27_SingleBill*`, `Hero_V27_MacroCotton*/Linen*`,
  `Hero_V35_FiberBackdrop`, `Hero_V36_OnBill_*`, `Hero_V36_ScanLensRing` (X-ray macro lens),
  `Hero_V38_MacroLensBullet`, `Hero_V38_MacroSnareStrands`, impact VFX (funeral/coffin + rewind removed).
- `Cinema_Camera` keeps its baked V38 track; file saved at hero frame **636** (stack impact).
- 343 objects (318 meshes, 7 lights, 1 camera), ~87k verts. Character, gun, bullet/casing excluded.
- Animation is retained (the bill/VFX rigs are keyframed); clear `animation_data` if you need static.
- HDRI `studio_small_09_4k.exr` is NOT packed (all bill/prop textures are). `asset_bank.load_dollar_studio`
  relinks it from `/tmp/studio_cc0_cache/hdris/` (or `$STUDIO_CC0_CACHE`), else calls
  `cc0_assets.apply_hdri_world("studio_small_09", res="4k")`; offline it degrades gracefully.

## 3. `goyal_hero_master.blend` (79.5 MB — kept OUT of Git)
Present locally only; regenerate via `src/goyal_hero_*.py` (sculpt, skin_eyes, hair, babyhair, wardrobe, rig_facs).

## Appending
```python
import sys; sys.path.insert(0, "src")
import bpy, asset_bank
g = asset_bank.load_goyal_glock(bpy.context.scene, (0, 0, 1.0), (0, 0, 0))
s = asset_bank.load_dollar_studio(bpy.context.scene, use_world=True, use_camera=True)
```
Raw API:
```python
with bpy.data.libraries.load("assets/goyal_zev_glock_master.blend", link=False) as (src, dst):
    dst.objects = list(src.objects)
col = bpy.data.collections.new("GOYAL_ZEV_GLOCK"); bpy.context.scene.collection.children.link(col)
for o in dst.objects: col.objects.link(o)
```
Studio render/compositor settings live on the source Scene; append `dst.scenes = ["Scene"]` if you
need them verbatim.
