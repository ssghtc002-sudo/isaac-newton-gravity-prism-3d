---
name: blender-photoreal-mastery
description: Live-action Hollywood photorealism craft manual for Blender 5.3.0 Cycles OptiX/CUDA + AgX (V7 Studio Standard). Covers physically-based human skin/eyes/hair/stubble/loose cloth/hands/acting, architectural environments, Kelvin lighting, Gobos, optical Halation & film grain, F0/F82 anisotropic metals, soft goods, Beer-Lambert liquids, V7 solid CNC mechanical cutaways, macro cavity lighting calibration, V7 3D see-through forehead bullet holes, 3-stage ballistics, Bullet-Time, and native 4K60 Cycles 5.3 render optimization. Invoke before look-dev, shader authoring, character refinement, set dressing, lighting, VFX, or render tuning.
---

# Blender 5.3 Photorealism Mastery Skill (V7 Live-Action Standard)

Production look-dev, shader, grooming, cloth, architecture, lighting, ballistics, CNC teardown, and Cycles 5.3 OptiX engineering manual built from domain research audits and live `Blender 5.3.0` production breakthroughs. Paired with [`AGENTS.md`](../../AGENTS.md) and [`skills/blender-cinema-animation/SKILL.md`](../blender-cinema-animation/SKILL.md).

---

## 1. Domain Reference Router (`get_skill_resources`)

Load ONLY the reference module(s) needed for your subagent's scope:

| Domain / Task | Bundled Reference | Primary Studio Targets |
|---|---|---|
| **Skin, Eyes, Hair, Stubble, Loose Cloth, Hands & Acting** | `references/01_photoreal_humans_skin_eyes_hair_cloth.md` | `goyal_hero_master.blend`, `studio_v4_character.py`, `goyal_hero_skin_eyes.py`, `goyal_hero_hair.py`, `studio_v7_headhole.py`, `studio_rig_ik.py` |
| **Architectural Sets, Trim, MEP, Kelvin Lighting, Gobos & AgX** | `references/02_photoreal_environments_lighting_agx.md` | `studio_arch_kit.py`, `studio_cinema_lookdev.py`, `studio_compositor.py`, `studio_v4_cinema.py`, `*_env*.py` |
| **Hard-Surface Metals, Guns, Gold, Screens, Decals, Soft Goods & Liquids** | `references/03_photoreal_materials_objects_liquids.md` | `goyal_zev_glock_master.blend`, `studio_bullet_cinema.py`, `studio_v4_gun_mount.py`, `studio_v4_decals.py`, `p21_v7_teardown.py`, hero props |
| **3-Stage Ballistics, Bullet-Time, Mach Haze, CNC Cutaways, Cycles 5.3 & Optics** | `references/04_ballistics_bullettime_xray_cycles53.md` | `studio_physics.py`, `studio_vfx.py`, `p21_v7_teardown.py`, `run_720p_aws_fast.py`, `sm_turbo_4k.py`, `cinema_camera.py` |

---

## 2. The 14 Non-Negotiable V7 Photorealism Laws (What Separates "Clean CG" from Live-Action)

1. **Full Random-Walk Skin + Dual-Lobe Sebum (`Coat`)**: Use `RANDOM_WALK_SKIN`, `Subsurface Weight = 0.85–1.0` (never flat `0.24`), `Subsurface Anisotropy = 0.78–0.82`, `Subsurface IOR = 1.40`, `Hero_Skin_SSS`-modulated `Scale = 0.0035–0.0085m`, Oren-Nayar `Diffuse Roughness = 0.18–0.25`, and a T-zone `Coat Weight = 0.05 -> 0.24` (`Coat IOR = 1.47`) grease lobe. NEVER stack duplicate bump/blush graphs.
2. **Optically True Eyes + Jet-Black Pupil**: Single-surface MPFB outer cornea uses `Refraction(IOR=1.10–1.14, Rough=0.006) + Glossy(0.006)` via `Fresnel(1.376)` with `Shadow|Diffuse|Backfacing` transparent bypass; hard `Diffuse(0,0,0)` pupil bypass; `Emission = 0.0` on inner eye; concave crescent tear meniscus bound to lower lid; `10:30` Eyes-Only pinpoint `DISK` catchlight (`0.026–0.036m`).
3. **HUANG Hair + Soft Hairline + Hybrid 3-Day Stubble**: NEVER `nt.nodes.clear()` over BabyHair/Brow/Stubble alpha fades; NEVER mix >5% Diffuse into hair; NEVER push main hair `Melanin > 0.88` in AgX (`0.68–0.80` espresso); keep `HUANG` physical lobes near `1.0` (`Refl=0.95, SecRefl=1.0, Trans=0.90`); clamp ALL `CURVES` `radius >= 1.2e-5` (CUDA/OptiX crash law) and taper tips via `HairInfo.Intercept` Transparent fade; pair stubble curves with skin-shader follicle shadow + Voronoi bump.
4. **Loose Real Garments (Zero Painted-On Wetsuits)**: NEVER `nt.nodes.clear()` over 2K UV PBR fabric maps; offset sleeve/torso ease `+5–10mm` + gravity underside hang; run `Armature(preserve_volume=True)` -> `CorrectiveSmooth(ORCO)` -> `Solidify(offset=+0.85, 1.4–3.0mm)`; set `Diffuse Roughness = 0.65–0.85`, lifted desaturated `Sheen Tint` (`luma 0.35–0.65`, NEVER `0.04`) × `AO`, and wet-cloth `Coat IOR = 1.333` with suppressed `Sheen`.
5. **Anatomical Hands, Forearm Twist & Overlapping Acting**: Bleed `55–65%` wrist Y-pronation into `lowerarm02.{L/R}` (never twist wrists alone); clamp IK `<= 0.995*(L1+L2)`, wrist `|FE| <= 45°`; prop-local rigid wrist frames + 3D SDF finger wrap; eye-led `+0f -> head +4..6f -> clavicle +6..8f -> spine +8..10f -> arms +10..14f` overlapping action + body recoil cascade; pass `<1s` 3D BVH hand-vs-prop probe (`>= -0.8mm`).
6. **Architectural Micro-Detail & Environment Dirt**: Zero knife-edge 90° walls (`1–5mm` bevels + `ShaderNodeBevel 2–4mm`); every room gets 2-step baseboards, crown/casings, outlets (`Z=0.32m`), switches (`Z=1.18m`), vents, cords, foreground bokeh framing (`|NDC X| = 0.76..1.0`), and auto-spliced `Env_*` `AO(0.22–0.35m) * Noise` + floor-scuff gradient + `Diffuse Roughness = 0.65–0.90`.
7. **Kelvin Blackbody + Gobo + Optical Halation + Micro Film Grain**: Set `ld.use_temperature = True; ld.color = (1,1,1)` (`2700–3200K` warm vs `6000–7200K` cool); flag Areas (`spread=30–55°`); use zero-geo `SPOT` Gobos + bounded volume shafts (`anisotropy=0.72`, `visible_volume_scatter=False` on all non-shaft fills); add true parallel optical **Halation** (warm crimson-orange pre-AgX glow `Fac=0.07–0.12`) + animated shadow-weighted **3D WhiteNoise film grain** (`0.010–0.015`) to kill OIDN plastic smoothness.
8. **Binary F0/F82 Anisotropic Metals + 3-Layer Imperfections**: `Metallic` strictly `0.0` or `1.0` (never `0.25–0.72` mud); always wire `ShaderNodeTangent` (`UV_MAP`/`RADIAL`) with `Anisotropic`, drive micro-machining with Blender 5.3 `ShaderNodeTexGabor`, layer oil smudges + micro-scratches + `Bevel` edge-wear mask, and pair 2K UV decals with `Non-Color` Metallic/Roughness/Height maps (no fake RGB drop-shadows baked into metal stamps).
9. **Physically-Based Soft Goods, Sand, Resin & Beer-Lambert Liquids**: Oren-Nayar `Diffuse Roughness = 0.45–0.85` globally; backlit `Translucent` cotton (kill fake `Emission=0.18` X-ray glow); `Incoming`-driven quartz sand glints; `Thin Film` pearl resin; colorless surface `Base Color=(0.99,0.99,0.99)` + Beer-Lambert `Volume Absorption` for cola/liquids, **relative `IOR = 0.746` (`1/1.34`) for submerged CO2 bubbles**, closed 8-seg spray tendrils, and 2-tier GN condensation droplets.
10. **Zero-Pop Ballistics, True `rbw.time_scale` Bullet-Time & V7 Solid Physical CNC Mechanical Cutaways**: Replace translucent ghost X-rays with **100% opaque beveled CNC half-section cutaways** revealing real multi-material internals — brushed steel mid-frames + bending peels, emerald FR-4 PCBs + gold traces/SMDs, dark charcoal-graphite NiMH cells + copper tabs, solid flying shards & sparks (`p21_v7_teardown.py` pattern). Pair with 3-stage impact Shape Keys (`ElasticDent -> PlasticCrater -> ExitPetal`), deformed-state Voronoi bisect (zero 1f pop-swap), ramped `rbw.time_scale` (`1.0 -> 0.025 -> 1.0`, shutter `0.45 -> 0.12`), and Camera-Ray-only `Refraction(IOR=1.02–1.05)` Mach heat-haze.
11. **V7 Macro Cavity Lighting Calibration (Anti-Blowout Law)**: Inside macro mechanical cutaways (`0.35–0.46m` working distance), NEVER place `16–24W` tight-spread `AREA` lights (`~260 W/m²` = `+4 EV` chalk-white blowout!). Calibrate macro cavity keys strictly to **`1.6–2.4W`** (`spread=64–76°`) paired with deep physical internal albedos `(0.016..0.095)` so brushed steel, PCB traces, and graphite cells hold crisp specular contrast without chalk wash.
12. **V7 Realistic 3D Forehead Bullet Hole (`src/studio_v7_headhole.py`)**: Never paste flat 2D wound decals or blinding face-whiteout flashes. Build a bone-locked (`head` bone, `<= 0.001 mm` rigid slip) **64-seg beveled dark inner-bore tunnel** + organic noise-feathered see-through forehead/scalp/hair shader cutout (real background visible straight through!) + charred/bruised skin rim + subtle **`18W` flash** (zero face whiteout) + fine asymmetric sparks + curling smoke wisps.
13. **Blender 5.3 Cycles OptiX Speed & Native 4K60 Clean Encode Lock**: ALWAYS enable `use_persistent_data=True` (`15–35%` faster), `use_animated_seed=True`, `adaptive_min_samples=max(8, spp//4)`, `use_light_tree=True`, `blur_glossy=0.75`, `sample_clamp_direct=12.0, indirect=8.0`, `denoising_quality='HIGH'`, `denoising_use_gpu=True`, `volume_biased=True, volume_step_rate=2.0–2.5`, `transparent_max_bounces=24–32`, and `BLACKMAN_HARRIS (1.30)`. Render **Native 4K60 clean** (`scale_pct=200` / `2160×3840 @ 100%`, **`518px` 4K compositor vignette blur**, **ZERO FFmpeg `scale`/`unsharp` halo**) and native `720×1280 @ 100%` for fast previews.
14. **Optical Diopter Rack-Focus & Loop-Periodic Handheld Breathing**: Pull focus linearly in optical power `1/d` (`smootherstep` over `18–36f`), layer `0.4–0.9 Hz` loop-periodic handheld breathing scaled by `min(1.0, 50/lens_mm)` (zeroed on macro cutaways & bullet-chase), and scale compositor vignette blur proportionally (`518px` at `2160px` width; `res_x * scale / 100`).

---

## 3. Master Banned Anti-Patterns (Instant Reject in QA)

| Banned CG / Legacy Anti-Pattern | Exact V7 Fix |
|---|---|
| `nt.nodes.clear()` on Hair/Fabric mats (wipes alpha fades & 2K PBR) | Splice/grade existing node graph or rebuild full UV PBR + `Intercept` alpha |
| `Subsurface Weight = 0.24` / unlinked `Hero_Skin_SSS` / `BURLEY` | `RANDOM_WALK_SKIN`, `Weight=0.85–1.0`, `Aniso=0.80`, `Hero_Skin_SSS -> Scale` |
| `Emission > 0` on inner eyes or cutaway cotton cavities | `Emission = 0.0`; light eyes optically + backlit `Translucent(0.28)` cotton |
| `r = 0.0` endpoints on `CURVES` | Clamp `radius >= 1.2e-5` + `Intercept` Transparent tip fade |
| `Metallic` between `0.15` and `0.80` on solid parts / uniform metallic ink | Binary `0.0` / `1.0` + 2K `Non-Color` Metallic/Coat decal masks |
| `Anisotropic > 0` with unlinked `Tangent` socket | Always wire `ShaderNodeTangent(UV_MAP` or `RADIAL)` |
| Flat scalar `Roughness` on hero metals, glass, keycaps, screens | 3-layer `Noise` oil smudge + `Gabor`/scratch + `AO` crevice map |
| Submerged air bubbles with `IOR = 1.333` / dark surface `Base Color` cola | Bubbles `IOR = 0.746` (`1/1.34`); cola white `Base=(0.99,0.99,0.99)` + `Volume Absorption` |
| Flat 3-vert spray ribbons / 1-frame intact->shattered mesh pop | Closed 8-seg tapered liquid tendrils / 3-stage elastic morph + deformed Voronoi |
| Translucent ghost X-rays on mechanical hardware teardowns | **V7 100% opaque beveled CNC half-section cutaway** w/ steel/FR-4 PCB/NiMH/copper internals (`p21_v7_teardown.py`) |
| **Macro Cavity Lighting Trap**: `16–24W` tight-spread `AREA` at `0.35–0.46m` (`~260 W/m²`, `+4 EV` chalk blowout) | Calibrate macro cavity keys to **`1.6–2.4W`** (`spread=64–76°`) + deep albedos `(0.016..0.095)` |
| Flat 2D wound decals or over-bright face-whiteout headshot flashes | **`studio_v7_headhole.py`**: bone-locked 64-seg inner-bore (`<=0.001mm` slip), see-through cutout, charred/bruised rim, `18W` flash, sparks & smoke wisps |
| `Env_*` skipped by AO/scuff pass / `bevel = 0.0` architectural edges | Auto-splice `Env_*` AO + Z-scuff + Oren-Nayar; universal `1–5mm` bevels |
| `volume_biased = False` on light-shaft boxes / double `setup_agx_compositor` | `volume_biased=True, step_rate=2.0–2.5`, `visible_volume_scatter=False` on fills; single compositor pass |
| `scale=67%` or FFmpeg `scale`/`unsharp` halo on 720p or 4K60 encodes | Native `2160×3840 @ 100%` (`scale_pct=200`, `518px` vignette blur) or native `720×1280 @ 100%`, `BLACKMAN_HARRIS 1.30`, **ZERO FFmpeg `scale`/`unsharp`** |

---

## 4. V7 Pre-Render Automated Verification Gates (`< 2s` Local, 0 GPU)

Before launching ANY cloud GPU job, run local Blender `--background` read-only checks asserting:
1. **Character/Rig & Headhole Probes (P1–P5)**: Wrist `|FE| <= 45°`, `lowerarm02` twist ratio `0.50–0.70`, IK reach `<= 0.995`, evaluated `BVHTree` hand-vs-prop clearance `>= -0.8mm` (`>= 3` digits within `5mm`), garment-over-skin `>= 0.8mm`, boot floor contact `±3mm`, anti-freeze `RMS >= 0.15°/2s`, and `V7_HeadHole_Axis` bone-locked slip `<= 0.001 mm`.
2. **Shader, Cavity Light & Curve Safety**: `0` `CURVES` with `radius < 1.2e-5`; `0` unlinked `Tangent` when `Anisotropic > 0.1`; `0` `Env_*` matte surfaces with `Diffuse Roughness < 0.5`; `0` macro cavity `AREA` lights `> 2.4W` within `0.50m` of cutaway target; `0` non-shaft fills with `visible_volume_scatter = True`; `use_persistent_data = True`, `volume_biased = True`, `denoising_use_gpu = True`, and 4K vignette blur scaled to `518px`.
3. **Optics & Framing**: Every hero beat passes `verify_framing.py`, raycast clearance `> 0`, focus plane on active hero (`|d_focus - d_hero| <= 12%`), zero close-up recoil edge clipping, and `f=1 == f=TOTAL_FRAMES` for loopable episodes.

