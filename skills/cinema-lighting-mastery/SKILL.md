---
name: cinema-lighting-mastery
description: Hollywood cinematography lighting, motivated Kelvin blackbody color temperature, 3:1 to 6:1 contrast ratios, flagged Area softboxes, HDRI window portals (ld.cycles.is_portal), Cycles Light Linking, zero-geometry SPOT Gobos, bounded volumetric shafts (volume_biased=True), AgX contrast split, clamped Fog Glow, parallel 35mm crimson-amber Halation, and animated 3D WhiteNoise film grain for Blender 5.3.0 Cycles OptiX. Invoke before lighting, look-dev, or compositor grading.
---

# Cinema Lighting, Color & 35mm Look-Dev Mastery Skill (Blender 5.3 Cycles OptiX + AgX)

Transforms flat, unflagged CG illumination into motivated, high-contrast live-action cinema cinematography. Audited against `src/studio_cinema_lookdev.py`, `src/studio_compositor.py`, `src/studio_v4_cinema.py`, `src/cc0_assets.py`, and `S3-01`..`S3-21`.

---

## 1. Exact V4 Lighting & Post Bugs to Eliminate

1. **Zero Kelvin Blackbody**: `0` lights used `ld.use_temperature = True` — hand-tinted RGB colors skewed skin & metal response under AgX.
2. **Unflagged Area Wash & Bloat**: Broad `72–115°` fills flattened 3D form; zero window HDRI portals (`ld.cycles.is_portal = True`); zero `SPOT` Gobos.
3. **Unlinked Flat Rims & Catchlight Collisions**: `V3_CinemaCoolRim/WarmAccent` lacked Light Linking (`rim_spec=0.0` washed faces) and stacked blindly over `V4_Rembrandt_*`; `V4_EyeCatchlight` used `SQUARE` instead of `DISK` and collided with per-episode catchlights.
4. **Triple Compositor Overwrites & Unbiased Volume Wash**: `setup_agx_compositor()` ran `3×` per episode with pixel-absolute blur `(220..260px)`, zero `Glare` clamp, zero Halation, zero film grain, and forced `AgX - Punchy` even on daylight skin (`S3-18`). `add_bounded_light_shaft_volume` left `volume_biased=False` and `visible_volume_scatter=True` on all fills.
5. **Muzzle-Flash Blackout Risk**: Muzzle `POINT` flashes cut `CONSTANT` to `0W` at `f+5` — hero/gun MUST always keep a motivated persistent base key + glossy `SpecStrip` after flash decay.

---

## 2. Motivated Kelvin Blackbody Law, Ratios & 7 Studio Set Presets

- **Native Kelvin Blackbody**: Set **`ld.use_temperature = True; ld.color = (1.0, 1.0, 1.0)`** on EVERY key, fill, rim, and tungsten practical (reserve RGB tints strictly for colored neon/LED strips).
- **Exposure & Separation Targets**: Hero face linear diffuse luma **`0.22–0.58`**; background **`-1.5` to `-2.5 EV`** behind hero (`2.8–5.6×` dimmer).
- **Flagging & Window Portals (Exact Blender 5.3 API!)**:
  - Flag `AREA` keys/rims with **`ld.spread = math.radians(30–55)`** (behaves like cinema softboxes with egg-crate grids).
  - On HDRI-backed window openings, set **`ld.cycles.is_portal = True`** (on `AreaLight.cycles`, NOT `ld.is_portal`!).
  - On ALL large diffuse fills facing glass, cans, resin, or glossy walls: **`ob.visible_glossy = False; ob.visible_transmission = False; ld.specular_factor = 0.0`**.
- **4 Core Studio Modes (`cc0_assets.apply_hdri_world`, real 4K 32-bit `.exr` IBL)**:
  - **Mode A (Teal/Cobalt Cyclorama)**: `studio_small_09` (`0.22–0.35`, `Is Camera Ray` gated to cyc), `3:1`, `4800–5200K` wrap key vs `6800K` fill & cyan rims.
  - **Mode B (Clinical OR/Lab)**: `hospital_room_2` (`0.8–1.0`), `2.5:1–3:1`, `5600–6000K` softbox + `7200K` cool bounce (`p50=0.62–0.72, p05>=0.28`, zero vignette).
  - **Mode C (Golden Outdoor/Patio)**: `kloofendal_48d`/`kloppenheim_06` (`0.9–1.1`), `3:1`, crisp `SUN` (`3400–4200K, angle=0.8–1.2°`) + `6500K` sky fill + `2600K` string practicals.
  - **Mode D (Noir/Interior/Vault/Workshop)**: `studio_small_09`/`empty_workshop` (`0.35–0.85`), `4:1–6:1`, `2400–3100K` warm practical pools vs `6200–7200K` moonlight/security rims.

| Preset | Key Kelvin | Fill / Rim Kelvin | Ratio | BG Sep | 4K `.exr` HDRI (Str) | AgX Look |
|---|---|---|---|---|---|---|
| `twilight_bedroom` | `2600K` bedside lamp | `6800K` moon portal+rim | `5:1` | `-2.2 EV` | `studio_small_09 (0.35)` | `Punchy` |
| `golden_outdoor` | `3600K` low sun (`1.0°`) | `6800K` sky + `2600K` bulbs | `3:1` | `-1.5 EV` | `kloofendal_48d (1.0)` | `Medium High Contrast` |
| `gold_vault` | `3000K` spots + gold bounce | `6600K` security rim | `5:1` | `-2.0 EV` | `studio_small_09 (1.1)` | `Punchy` |
| `industrial_workshop` | `2800K` task lamp | `6200K` skylight+rim | `4.5:1` | `-1.8 EV` | `empty_workshop (0.75)` | `Punchy` |
| `study_noir` | `2700K` banker lamp | `6500K` blind-gobo moon | `5:1` | `-2.2 EV` | `studio_small_09 (0.40)` | `Punchy` |
| `vegas_poker` | `2400K` sconces + pendant | `6200K` edge rim | `4.5:1` | `-2.0 EV` | `studio_small_09 (0.45)` | `Punchy` |
| `neon_alley` | `3200K` practical + neon | `7000K` cool back rim | `6:1` | `-2.5 EV` | `studio_small_09 (0.35)` | `Punchy` |

---

## 3. Sculpting Form: Light Linking, Zero-Geo `SPOT` Gobos & Bounded Shafts

1. **Three Isolated Cycles Light-Linking Layers (`ob.light_linking.receiver_collection`)**:
   - **`LL_HeroRim`**: `spread=36–48°`, `6500–7200K` — cleanly carves hair, cheek, and loose garment silhouettes without washing back walls.
   - **`LL_GlockSpecOnly` & `LL_BulletOnly`**: Glossy-only strips (`diffuse_factor=0.0, visible_diffuse=False, visible_glossy=True, spread=46–48°`); place 3 forward bullet rims so rear lead cap (`dot(N,L)<0`) never shows flat white glare.
   - **`LL_EyesOnly` (`10:30` Pinpoint Catchlight — 1 UNIQUE Light per Scene)**: **`DISK`** shape (`size=0.026–0.036m`, `5800K`, `65–95W`, `diffuse_factor=0.0, visible_diffuse=False, visible_transmission=False`), tracked to reflection vector `n10 = norm(ef + 0.21*cu - 0.16*cr)` (never dead-center over pupil!).
   *(Skip `blocker_collection` where simple `spread` works — keeps BVH traversal fast.)*
2. **Zero-Geometry Cycles `SPOT` Gobos (`ld.use_nodes = True`)**:
   - Wire `TexCoord.Normal -> Mapping -> Pattern -> MapRange -> Emission` with **`ld.shadow_soft_size = 0.015–0.04m`** (controls crispness with zero shadow-mesh cost): Venetian blinds (`TexWave BANDS`), tree canopy (`TexNoise Scale=5–8 -> ColorRamp`), bank vault grille (`Brick/Voronoi`), workshop window mullions (cross-bar mask).
3. **Bounded Volumetric Light Shafts (Zero Grey Fog Wash)**:
   - Tight box mesh (`visible_shadow=visible_diffuse=visible_glossy=False`), `Principled Volume` **`Anisotropy = 0.72` (`0.70–0.78`), `Density = 0.004–0.010`**, radially feathered via `SMOOTHERSTEP` to `0.0` before faces + `TexNoise(1.8)`.
   - Set **`ob.visible_volume_scatter = False`** on ALL non-shaft fills, rims, and practicals so ONLY the hero sun/window/lamp beam lights the dust.
   - Lock Blender 5.3 volume speed: **`cycles.volume_biased = True, volume_step_rate = 2.0–2.5, volume_max_steps = 64, volume_bounces = 0`**.
4. **Muzzle-Flash Continuity & Subtle Impact Flashes**: Muzzle `POINT` (`2200–2800K, visible_glossy=False`) peaks `180–320W` on `f..f+1`, decays `f+2..f+5` to `0W`, while persistent Hero Base Key + Cool Rim + `LL_GlockSpecOnly` keep the gun & actor richly sculpted after decay. On close-up headshot impacts (`src/studio_v7_headhole.py`), cap impact flash to **`<= 18W`** (`2–3f` decay) so face skin & forehead tunnel never white out!
5. **V7 Macro CNC Cutaway Cavity Lighting Law (Anti `+4 EV` Wash)**: Inside tight macro teardowns (`0.35–0.50m` lamp-to-cavity distance, e.g., `S3-21` Nokia CNC teardown), NEVER place `16–24W` tight-spread `AREA` lights (`~260 W/m²` = `+4 EV` chalk-white blowout!). Calibrate macro cavity keys strictly to **`1.6–2.4W`** (`spread=64–76°`, low diffuse `0.05–0.55`, specular rim `1.4–1.6`) over deep industrial albedos (`0.016–0.095`).

---

## 4. Single-Pass AgX Color Grading & 35mm Optical Film Emulation (`CPU` Compositor)

Call `setup_agx_compositor()` **STRICTLY ONCE** at final scene assembly (Blender 5.3 `scene.compositing_node_group` + `NodeGroupOutput` + `compositor_device = 'CPU'`):
1. **Scene-Matched AgX Look**: **`AgX - Medium High Contrast`** on daylight/patio/skin (`golden_outdoor`, `Mode B`); **`AgX - Punchy`** on noir/vault/workshop/casino/alley/cyclorama.
2. **Linear Color Balance + Clamped Fog Glow (Glare #1)**: Subtle cool-lift / warm-gain split (`CompositorNodeColorBalance` `inputs["Color Lift"]` idx 4 & `inputs["Color Gain"]` idx 8) → `CompositorNodeGlare` (`FOG_GLOW, Quality='High', Threshold=1.40–1.60, Smoothness=0.40, Size=0.52–0.62, Strength=0.18–0.28`, **`Clamp=True, Maximum=8.0`**) killing spark/gold firefly blowouts.
3. **True Parallel 35mm Optical Halation (Glare #2 — Pre-AgX Linear)**: Branch raw `RLayers -> Image` into a 2nd `FOG_GLOW` Glare (`Threshold=1.80–2.20, Smoothness=0.35, Size=0.28, Strength=1.0, Clamp=True, Maximum=10.0`, **`Tint=(1.0, 0.18, 0.04, 1.0)`**), then composite its isolated **`outputs["Glare"]`** (NOT `Image`!) via `ShaderNodeMix(RGBA, ADD, Fac=0.08–0.12)`.
4. **Resolution-Scaled Vignette & Zero Face CA**: `blur_px = round(0.24 * res_x * res_percentage / 100.0)` (`173px` @ 720p, `259px` @ 1080p, **`518px` @ Native 4K**) over `EllipseMask(0.92, 0.92)` (`MULTIPLY Fac=0.14–0.22`; `0.0` clinical). Keep `Lens Distortion = 0.0` (`<= 0.002` faces; max `0.004–0.006` wide action).
5. **Shadow-Weighted Animated 3D Micro Film Grain (Kills OIDN Plasticity!)**: In Blender 5.3 `CompositorNodeTree` (`ShaderNodeTexCoord` is invalid there!), wire **`CompositorNodeImageCoordinates.Pixel`** → `ShaderNodeTexWhiteNoise(noise_dimensions='3D', W=#frame)` → `MapRange(0..1 -> -0.5..+0.5)` × shadow weight `1.0 - 0.55 * clamp(CompositorNodeRGBToBW(Image), 0, 1)` → `ShaderNodeMix(RGBA, ADD, Fac=0.010–0.015)` into `NodeGroupOutput` (`frame % TOTAL_FRAMES` for loops).
