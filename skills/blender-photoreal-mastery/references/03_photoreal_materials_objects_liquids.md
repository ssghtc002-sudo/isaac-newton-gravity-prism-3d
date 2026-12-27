# Reference 03 — Photoreal Hard-Surface Metals, Decals, Screens, Soft Goods, Sand, Resin & Liquids (Blender 5.3)

Synthesized from live Blender 5.3 Cycles audits of `goyal_zev_glock_master.blend`, `studio_bullet_cinema.py`, `studio_v4_gun_mount.py`, `studio_v4_decals.py`, and all 10 hero props (`S3-12`..`S3-21`).

---

## 1. Physically-Based Metals: Binary Metallic, F0/F82, Tangent + Gabor & 3-Layer Wear

### Core Blender 5.3 Metal Rules
1. **Strictly Binary `Metallic`**: Keep `Metallic` strictly **`0.0`** (dielectric/paint/oxide/ink) or **`1.0`** (bare metal). NEVER use `0.25–0.72` mid-metals on solid parts! Set `Principled BSDF` `Specular Tint` to F82 (or use `ShaderNodeBsdfMetallic` `F82_TINT`/`PHYSICAL_CONDUCTOR`, which supports native `Thin Film` in Blender 5.3).
2. **Verified Linear F0 / F82 Conductor Table**:
   - **24K Gold**: F0 `(1.000, 0.735, 0.353)` / F82 `(0.993, 1.000, 1.000)`
   - **Copper (FMJ Bullet)**: F0 `(0.972, 0.694, 0.486)` / F82 `(0.961, 0.969, 0.942)`
   - **Cartridge Brass**: F0 `(0.910, 0.778, 0.423)` / F82 `(0.980, 0.970, 0.920)`
   - **6061 Aluminum**: F0 `(0.911, 0.912, 0.917)` / F82 `(0.848, 0.877, 0.916)`
   - **Machined Steel**: F0 `(0.560, 0.570, 0.580)` / F82 `(0.900, 0.910, 0.920)`
   - **Chrome**: F0 `(0.654, 0.685, 0.701)` / F82 `(0.940, 0.950, 0.960)`
   - **Cast-Iron Oxide**: Dielectric `M = 0.0`, F0 `(0.027, 0.026, 0.026)`
3. **Mandatory `ShaderNodeTangent` + `ShaderNodeTexGabor` Grain**:
   - ALWAYS wire `ShaderNodeTangent` into `Tangent` whenever `Anisotropic = 0.35–0.75` (`UV_MAP` for brushed gun slides/laptops/gold bars; `RADIAL` `Z`/`Y`/`X` for cans/bullets/knobs/barrels; adjust `Anisotropic Rotation ±0.25`).
   - Drive micro-machining streaks (`Bump Str=0.03–0.08, Dist=0.00015m`) with Blender 5.3 **`ShaderNodeTexGabor` (`Anisotropy = 0.88–0.98`)**.
4. **3-Layer Imperfection Stack (ZERO Scalar Roughness)**:
   - Base finish range + low-freq `Noise(Scale=8–18)` oil/fingerprint smudges (`±0.06–0.14` roughness delta, `0` albedo change) + high-freq `Gabor`/stretched-`Noise` scratches (`±0.03`) + `AO(only_local=True, dist=0.008–0.025m)` crevice darkening (never route albedo through `ao.Color`).
   - Feed **`ShaderNodeBevel(samples=4, Radius=0.0006–0.0018m)`** into `Bump.Normal` on hero close-ups; compute `clamp((1 - dot(Bevel.N, Geom.N)) * Noise)` to expose brighter/smoother bare metal (`R -0.10`) along worn convex edges.
5. **Four Reference Hard-Surface Profiles**:
   - **24K Cast Gold (`p19`)**: `M=1.0, Coat=0.0` (kill plastic clearcoat!), `R=0.14–0.28` (sheared impact petals `0.06–0.13`), `Aniso=0.35–0.45`, cast micro-pits (`Voronoi Str=0.05`) + low-freq pour ripples.
   - **Blued / DLC Gunmetal (`Glock`)**: `M=1.0, F0=(0.045,0.050,0.060), R=0.22–0.36`, oil sheen `Coat=0.14 (CoatR=0.08–0.20)`, optional `Thin Film=90–160nm`.
   - **VDI-30 Gun Polymer (`Glock`)**: `M=0.0, IOR=1.49, SpecIOR=0.45, DiffuseRough=0.28, R=0.36–0.54` (glossy palm-oil wear `0.26`), `Noise+Voronoi` stipple bump (`Str=0.14, Dist=0.00045m`).
   - **Cast-Iron Vise (`Ransom-Rest`)**: Sand-cast oxide (`M=0.0, R=0.62–0.82, DiffuseRough=0.55`, `Noise+Voronoi Str=0.35, Dist=0.0012m`) edge-wear blended via `Bevel` mask into burnished iron (`M=1.0, F0=(0.48,0.49,0.51), R=0.22–0.34`).

### Exact Studio Hero Hard-Surface Fixes
- **Glock (`goyal_zev_glock_master.blend`)**: Fix non-PBR mid-metals — `BlackHardware_Steel` (`M=0.25` -> `1.0, R=0.26–0.38`), `SlideRecess_Dark` (`M=0.55` -> `1.0, R=0.42–0.58`), `TriggerSafety_Crimson` (`M=0.28` -> nylon `M=0.0, R=0.30–0.44` or anodized `1.0`), `Brand_SatinGold` (`R=0.16–0.28, Aniso=0.48`); wire `Tangent` + F82 + smudges on `GlockSlide_DLC` & `GoldTiN_Barrel` (`Thin Film=140nm, IOR=1.55`).
- **Hero Bullet (`studio_bullet_cinema.py`)**: Wire `Tangent(RADIAL, axis='X' if axis=='+X' else 'Y')` on `BulletCopperHero` (currently unlinked!) and swap `mp.Scale` to `(1.5, 32, 32)` when `axis=='+X'`; set Copper F82 `(0.961,0.969,0.942)`, smudge-mask `Coat=0.0..0.15`, replace flat `R=0.46` on `BulletGrooveDark` with `Noise`-mapped `0.38–0.56` + carbon AO.
- **Ransom-Rest (`studio_v4_gun_mount.py`)**: Wire `Tangent` + `Gabor` milling bump, `Bevel(4, 0.0012)` + edge wear, oil smudge `Noise(14)`; lift Chrome F0 `0.36..0.56 -> 0.66..0.78 (R=0.08–0.18)`; Steel `M=1.0`, F82, gun-oil `Coat=0.12`.
- **Gold Bar (`p19` + `studio_v4_decals.py`)**: Stop baking fake RGB drop-shadows into `v4_gold_stamp_2k.png` (causes muddy double-bump); emit a clean **`Non-Color` grayscale stamp height mask** driving crisp concave `Bump(invert=True, Str=0.65, Dist=0.00055m)`, cavity AO darkening, and recess `R=0.32–0.44`; set `Coat=0.0`.
- **Soda Cans (`p18` + `studio_v4_decals.py`)**: Replace uniform `Metallic=0.72` (turns Nutrition box metallic grey!) with a 2K `Non-Color` Metallic/Coat mask: opaque white ink/barcode **`M=0.0, R=0.22–0.32, Coat=0.35`**, candy-red lacquer **`M=0.92, Coat=0.88, CoatR=0.03–0.07`**, bare chimes **`M=1.0, Tangent(RADIAL,'Z'), Aniso=0.62, R=0.12–0.22`**.
- **Laptops (`p13`)**: Replace flat `R=0.07` (`LaptopScreen2K`) & `R=0.44` (`KeycapPBT`) with finger-oil `Noise(12–24)`; separate `v4_laptop_keyboard_emit.png` mask; wire `Tangent(UV_MAP)` + Aluminum F0/F82; fix `SlugCopper/SlugLead` `M=0.35 -> 0.96/0.86`.
- **Nokia 3310 (`p21`)**: Fix `NokiaKeypad2K` `M=0.04 -> 0.0` (`IOR=1.46, SSS=0.06` milky silicone keys, `DiffuseRough=0.35`, matte pad `R=0.46–0.62` vs glossy ink `0.24`); `SilverBezel` `M=0.92, Coat=0.55, CoatR=0.04–0.10, Aniso=0.48` + `Tangent`.

---

## 2. Precision 2K Decals, RGB Laptop Sub-Pixels & Retro Transflective STN LCD

- **Layered 2K UV Decals**: Pair `sRGB` Albedo (`Cubic`, `CLIP`) with `Non-Color` **Metallic / Roughness / Height** maps driving binary `Metallic` (`0` opaque ink vs `1` foil/metal), `Bump(Dist=0.00015–0.00045m)` print/emboss relief, and differential `Coat` over smudges.
- **Laptop RGB Sub-Pixel Grid + AR Glass (`p13`)**: Quantize UV (`floor(UV*res)/res` for pixel color, `fract(UV*res)` for sub-cell), mask 3 vertical R/G/B stripes (`0..0.30, 0.33..0.63, 0.66..0.96`) + `0.04/0.08` black matrix gaps, fade smoothly by `CameraData.View Z Depth` (`MapRange 0.12..0.45m -> 1..0` to eliminate moiré!), multiply subpixel `Emission × 2.6` into `Principled BSDF(Base=(0.01,0.012,0.015), R=0.05, Coat=1.0, CoatIOR=1.52, CoatR=0.02..0.09, Coat Tint=(0.94,0.98,1.0))`.
- **Nokia 3310 Transflective Green STN LCD (`p21`)**: Use **`Closest`** interpolation on `84×48` matrix (`0.06` grid gap) + sample UV shifted by `-Incoming_tangent * 0.0012` for a **recessed pixel drop-shadow** (`Mix MULTIPLY 0.45`) onto `MixShader(0.35)` brushed aluminum reflector (`M=1.0, Aniso=0.50, R=0.28`) + olive polarizer (`M=0.0, R=0.42`, backlight `Emission 1.45`). Float `AcrylicLens` `1.2mm` forward with Fresnel glass (`IOR=1.49, Glossy R=0.02..0.11` micro-scratch/thumb-smudge map, `Is Shadow Ray -> Transparent`).

---

## 3. Photoreal Soft Goods, Paper, Cards, Burlap, Quartz Sand, Resin & Liquids

*Global rule across all dielectric organic/matte props: set Blender 5.3 Oren-Nayar **`Diffuse Roughness = 0.45–0.85`** and multi-bounce `RANDOM_WALK` SSS.*

- **Pillows & Mattresses (`p12`, `p16`)**:
  - **Kill `Emission = 0.18` fake glow** on `Mat_P12_XRay_CottonChamber`; replace with backlit **`Translucent BSDF (0.28)` + `Random Walk SSS (0.35)`** so internal light looks like real sunlit cotton batting.
  - Add **`Ø7–9mm` perimeter piping welt** (`Curve` along seam), diamond **tufting dimples** (`p16` mattress + plush pillow seam creases), micro-weave cotton `Sheen = 0.55`, and **chevron feather barbule anisotropy (`Aniso = 0.55`)** on loose bursting feathers.
- **Phone Books & Playing Cards (`p14`, `p20`)**:
  - Stacked paper block edges: **`TexWave(BANDS, Z, Scale=220–400)`** fine page striation + `0.3–0.8mm` edge warble + yellowed fiber `Noise` patina + **`12–18% Translucent BSDF`** on curling/bursting loose pages.
  - Bicycle-style Playing Cards (`p20`): Air-cushion **`Voronoi(Scale=480)`** linen micro-emboss bump under glossy **`Coat = 0.75, Coat Roughness = 0.10`** with `0.35×` damped `Coat Normal` so light shimmers across linen dimples like real casino stock.
- **Burlap Sandbags & Sparkle Quartz Sand (`p17`)**:
  - Stop overriding 2K hessian texture with `0.76` plain `TexWave`! Preserve real 2K burlap weave, raise **`Sheen = 0.48, Diffuse Roughness = 0.85`**, and scatter **`900–1500` short rim fuzz curves** (`r = 45um -> 15um`) along silhouette creases & torn bullet exit lip.
  - Upgrade `Mat_V4_P17_QuartzSand` with per-grain mineral **`Voronoi(Scale=750–1100)`** color variation + **view-dependent sparkle glint**: `Mix(ObjectCoord, Incoming, 0.045) -> Voronoi F1(Scale=1100) -> MapRange(0.92..1.0)` boosting `Specular`/`Roughness = 0.06` on sunlit silica crystal facets!
- **Bowling Ball Pearl Resin (`p15`)**:
  - Domain-warped 3D swirl marbling + **`Subsurface Weight = 0.22`** (gives deep translucent candy-resin body instead of painted plastic) + Blender 5.3 **`Thin Film Thickness = 360–520nm, IOR = 1.48`** subtle pearl iridescence + mirror **`Coat = 1.0, Coat Roughness = 0.02`** with lane-scuff micro-scratches.
- **Cola, Submerged CO2 Bubbles, Liquid Tendrils & Condensation Dew (`p18`)**:
  - **Beer-Lambert Cola**: Surface `Principled BSDF` MUST use **colorless `Base Color = (0.99, 0.99, 0.99)`, `Transmission Weight = 1.0`, `Roughness = 0.01`, `IOR = 1.340`, `Coat = 0.0`** — drive deep amber-caramel color strictly via **`Volume Absorption(Color=(0.88, 0.42, 0.04), Density=65–110)`** so thin splashes glow warm golden-amber while deep pools read rich espresso-cola!
  - **Submerged CO2 Bubbles**: NEVER use `IOR = 1.333` (air-to-water backwards)! Inside cola (`n = 1.34`), air bubbles MUST use **relative `IOR = 1.0 / 1.34 = 0.746`** so Total Internal Reflection yields silvery live-action fizz!
  - **Closed Spray Tendrils**: Replace flat 3-vert open ribbons with **closed 8-segment tapered liquid tendrils** (`Glass/Cola Beer-Lambert` shader) + detached spherical droplets.
  - **2-Tier GN Condensation Dew**: Scatter large flattened droplets (`r = 0.9–1.8mm`) + fine micro-mist beads (`r = 0.15–0.45mm`) via Poisson-Disk Geometry Nodes over vertical **glossy runnel roughness trails** (`Roughness 0.30 -> 0.06`) on the chilled aluminum can wall.
