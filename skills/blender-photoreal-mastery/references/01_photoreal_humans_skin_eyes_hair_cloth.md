# Reference 01 — Photoreal Humans: Skin, Eyes, Hair, Stubble, Loose Cloth, Hands & Acting (Blender 5.3)

Synthesized from live Blender 5.3 Cycles OptiX audits of `assets/goyal_hero_master.blend`, `src/studio_v4_character.py`, `src/goyal_hero_skin_eyes.py`, `src/goyal_hero_hair.py`, `src/goyal_hero_babyhair.py`, `src/mpfb_characters.py`, and `src/studio_rig_ik.py`.

---

## 1. Live-Action Human Skin (Random-Walk SSS + Dual-Lobe Sebum Coat)

### Exact V4 Bugs to Eliminate
- `studio_v4_character.py` unlinks `Hero_Skin_SSS` thickness map to a flat `Scale = 0.008`, drops `Subsurface Weight = 0.24` (76% hard diffuse plastic), omits `Subsurface Anisotropy`/`IOR`, leaves `Coat Weight = 0.0` (single-lobe specular), and stacks duplicate blush/bump on top of `goyal_hero_skin_eyes.py`.
- `mpfb_characters.py` still uses legacy `BURLEY` SSS instead of `RANDOM_WALK_SKIN`.

### Exact V5 Blender 5.3 Skin Shader Recipe
1. **True Full Random-Walk SSS**:
   - `bsdf.subsurface_method = 'RANDOM_WALK_SKIN'`
   - `Subsurface Weight`: `0.85–1.0` across face/neck/hands (`0.45–0.55` inside eye sockets & nostrils via local mask).
   - `Subsurface Radius`: `(1.0, 0.22, 0.10)` (physical red hemoglobin scattering, never chalky green/blue).
   - `Subsurface Scale`: **Preserve `Hero_Skin_SSS` thickness map** mapped `0.0035m` (brow/bridge/jawbone) → `0.0055m` (cheeks) → `0.0085m` (ears/nostril wings/lips). Never overwrite with a scalar!
   - `Subsurface IOR`: `1.40`.
   - `Subsurface Anisotropy`: **`0.78–0.82`** (preserves razor-sharp pore micro-contrast without waxy candle blur!).
2. **Oren-Nayar Base + Dual-Lobe Specular (Dry Skin + T-Zone Sebum)**:
   - `Diffuse Roughness`: `0.18–0.25` (Blender 5.3 Oren-Nayar kills CG Lambertian clay falloff).
   - **Primary Dielectric Lobe**: `IOR = 1.40`, `Roughness = 0.44–0.58` (driven by micro-pore cavity + cheek/nose mask), `Specular IOR Level = 0.36–0.44 * pore_cavity`.
   - **Secondary Sebum/Oil Lobe (`Coat`)**: Drive `Coat Weight` by T-zone mask (`0.05` matte cheeks → `0.18–0.24` forehead/nose bridge/chin; `0.45–0.65` drenched/sweaty climax), `Coat Roughness = 0.14–0.22`, `Coat IOR = 1.47`, wire `pore_bump` into **`Coat Normal`** too so oil breaks cleanly across pores.
3. **Single-Stack Micro-Pores, Peach Fuzz & Hemoglobin AO**:
   - **Single-Stack Bump** (NEVER duplicate): `Voronoi F1 (Scale=650–850, Str=0.14, Dist=0.00018m)` → `Noise (Scale=160–190, Detail=8, Str=0.09, Dist=0.00032m)`.
   - **Vellus Peach Fuzz (`Sheen`)**: `Sheen Weight = 0.08–0.16`, `Sheen Roughness = 0.48–0.56`, `Sheen Tint = (1.0, 0.90, 0.80)`.
   - **Hemoglobin Cavity AO**: Multiply `AmbientOcclusion(samples=8, dist=0.045, only_local=True)` tinted toward warm blood `(0.52, 0.24, 0.18)` (NEVER grey/black dirt in nasolabial folds or eyelids!).
   - **Preserve Root Shadow**: Never unlink `Hero_RootShadow_RMix` when splicing roughness.

---

## 2. Optically True Eyes, Jet-Black Pupil & Concave Tear Meniscus

### Exact V4 Bugs to Eliminate
- `goyal_hero_skin_eyes.py` sets `OuterLayerTransmission = 0.0`, drives cornea reflection with `MAX(Fresnel, LayerWeight 0.34)` (milky veil over iris), adds `Emission = 0.025` on inner eye (kills upper-eyelid shadow!), and places a rigid round tube tear line that clips during blinks.

### Exact V5 Eye Stack
- **Shadow Flags**: `eye_obj.visible_shadow = False`, `lash_obj.visible_shadow = False`, `brow_obj.visible_shadow = False`.
- **Single-Surface Outer Cornea (`MPFB` outer shell)**:
  - Blend `ShaderNodeBsdfRefraction(IOR=1.10–1.14, Roughness=0.006)` + `ShaderNodeBsdfGlossy(Roughness=0.006)` via **`Fresnel(IOR=1.376)`** (NOT `LayerWeight 0.34`!).
  - Bypass `LightPath` (`max(Is Shadow Ray, Is Diffuse Ray, Backfacing) -> Transparent BSDF`) so indirect light illuminates the iris cleanly without double-refraction blackout.
- **Inner Iris + Hard Jet-Black Pupil + Warm Sclera**:
  - **`Emission Strength = 0.0`** (restore real upper-lid cast shadow across top of iris!).
  - Splice hard **`Diffuse BSDF (0, 0, 0)` pupil bypass** on the exact pupil UV radius (`Specular IOR Level = 0.02` on inner eye).
  - Warm ivory sclera `(0.95, 0.92, 0.89)` with subtle limbus darkening and **`Subsurface Weight = 0.22–0.30, Scale = 0.003m`**.
- **Concave Tear Meniscus**: Replace rigid round tube with a **concave crescent fillet** (`Glass BSDF IOR = 1.333, Roughness = 0.005, Coat = 0.0`) bound to lower-lid blink deformation (`SurfaceDeform` / shape key synchronized to blink).
- **Pinpoint Eyes-Only Catchlight**: Light-linked `DISK` area light (`size = 0.026–0.036m`, `65–95W`, `spread = 42°`, positioned `10:30` off-axis — NEVER dead-center over pupil).

---

## 3. HUANG Hair, Soft Hairline, Lashes, Hybrid 3-Day Stubble & 4 Archetypes

### Exact V4 Bugs to Eliminate
- `studio_v4_character.py:174–185` runs `nt.nodes.clear()` on ALL 5 `CURVES` materials — stripping BabyHair/Brow/Stubble `Intercept` transparent fades, setting disabled `CHIANG`-only sockets (`Radial Roughness`, `Coat`) on `HUANG`, throttling `Reflection=0.30 / SecRefl=0.28 / Trans=0.18`, and mixing 20% flat `Diffuse` (chalky helmet).
- `goyal_hero_hair.py:232` uses `r0 = 305um` (`0.61mm` = 6× real hair!), starts front density at 18% at `d_hl=0`, and hard-clamps front points to `z_hl+1mm` (razor wall). Double-dark scalp (`ScalpCap` + `58%` root shadow) creates a harsh helmet band.
- `goyal_hero_babyhair.py` writes `1,900` `r = 0.0` endpoints (OptiX/CUDA crash hazard!).

### Exact V5 `Principled Hair BSDF` (`HUANG`) & Soft Hairline Spec
- **Model & Enabled Sockets**: `HUANG` (`parametrization='MELANIN'`) — unified near/far field, cleaner at 16–36 spp. (Wet override: `HUANG` `Roughness 0.14–0.20, Melanin +0.10, Reflection 1.15`, or `CHIANG` `Coat 0.22–0.32`).
- **Anti-Helmet Espresso Hair Graph (0% or `<= 5%` Diffuse)**:
  - `HairInfo.Random -> MapRange(0..1 -> 0.68..0.80) - (HairInfo.Intercept * 0.06) -> Melanin` (**NEVER `> 0.88` on main hair in AgX!**).
  - `Fract(HairInfo.Random * 3.713 + 0.37) -> MapRange(0..1 -> 0.24..0.34) -> Roughness`; wire `HairInfo.Random -> Random`.
  - `Melanin Redness = 0.20–0.28`, `Tint = (0.98, 0.95, 0.92, 1.0)`, `Aspect Ratio = 0.85` (head) / `0.65` (brows/stubble), `IOR = 1.55`, `Offset = 0.0436 rad` (`2.5°`), `Random Color = 0.14`, `Random Roughness = 0.20`, **`Reflection = 0.95, Secondary Reflection = 1.0, Transmission = 0.90`**.
  - **Dual Output**: `Output(target='CYCLES') <- Hair BSDF`; `Output(target='EEVEE') <- Principled BSDF(dark brown, R=0.42, Spec=0.25)` so EEVEE never turns hair Vantablack.
- **Soft Hairline & Alpha-Tapered Tips**:
  - Cut main `r0` to **`95–145um`** (`55–85um` where `d_hl < 16mm`, taper to `22–35um`); ramp front density `0.0 -> 1.0` over `18mm` with `±5mm` 2-octave noise; drop hard `z_hl` clamp.
  - Push `ScalpCap` inset to `15mm`, multiply `scalp_alpha` by UV `TexNoise(140)`, warm albedo `(0.042, 0.026, 0.017)`, dial `RootShadow` fac `0.58 -> 0.34`.
  - **Preserve `Intercept` Transparency** (`Smoothstep(0..r_end, r_min..1) * Smoothstep(t_start..1, 1..t_min) -> MixShader(Transparent, Hair)`):
    - **BabyHair/Flyaways (1.6k + 300)**: `r0=42–55um -> 12um` clamp, `r_end=0.14 r_min=0.22`, `t_start=0.52 t_min=0.06`, `Mel -0.05`.
    - **Brows (2.2k)**: `visible_shadow=False`, `r0=85–110um -> 14um`, `Mel 0.76–0.84, Rgh 0.34–0.44, AR=0.70`, `r_min=0.45, t_min=0.18`.
    - **Lashes (340)**: `visible_shadow=False`, `r0=65um -> 12um`, `Mel 0.90–0.96, Red=0.06, Rgh 0.28–0.36, AR=0.85, t_min=0.22` (remove 52% Diffuse).
- **Hybrid 3-Day Stubble**: (a) Curves (`4.5k–7k`, `1.3–2.0mm`, `r0=65–85um -> 16um`, `Mel 0.74–0.86, Rgh 0.38–0.48, AR=0.62`) + (b) Skin-Shader follicle bed (`TexCoord.Object=body` jaw/chin/lip SDF × `TexNoise(28)` × `Voronoi F1(Scale=1450, Rand=0.92, 0..0.34 -> 1..0)` -> BaseColor `MULTIPLY (0.38,0.34,0.33)` `fac=0.24–0.36`, `Roughness +0.06`, `Bump(Str=0.14, Dist=0.00022)`).
- **Cycles 5.3 Curve Safety**: `scene.cycles_curves.shape = 'THICK'` (close-up) / `'THICK_LINEAR'` (mid/wide), `subdivisions = 2`; **clamp ALL `radius >= 1.2e-5`** (zero `0.0` endpoints!); `transparent_max_bounces >= 24`, `transmission_bounces >= 8`, `glossy_bounces >= 5`; `ob.cycles.use_motion_blur = False` on `CURVES`.
- **4 Rig-Safe Archetypes** (zero 197-bone/UV/21-ShapeKey edits — GN + shader only):
  1. *Clean-Shaven Espresso* (Hero): Full Hair (`Mel 0.70–0.78`), BabyHair ON, Stubble OFF.
  2. *Rugged Chestnut 3-Day*: Hair GN wave (`Scale=22, Amp=2.5mm*Intercept`), `Mel 0.50–0.62, Red 0.34`, Stubble `1.4mm` + skin `fac=0.28`.
  3. *Veteran Salt-&-Pepper Crop*: GN `TrimCurve(End=0.26..0.38 by Z)` + 22% silver (`Random>0.78 -> Mel 0.04`), Heavy Stubble `2.0mm` (`loc_tbn 1.5x`) + skin `fac=0.36`.
  4. *Sun-Bleached Tousled Blonde*: GN tousled wave (`Scale=16, Amp=4.2mm*Intercept`), `Mel 0.26–0.38` (tips `-0.08`), Light Stubble `loc_tbn 0.65x` + skin `fac=0.10`.

---

## 4. Loose Photoreal Garments, Woven Micro-Shaders & Wet Cloth

### Exact V4 Bugs to Eliminate
- `studio_v4_character.py:190,211–212` runs `nt.nodes.clear()` destroying baked 2K UV PBR (`Fabric030`/`denim_fabric_06`), hardcodes `Sheen Weight=0.08` with near-black `Sheen Tint`, uses `TexCoord.Object` (pattern swims during `Armature` bends!), omits `Diffuse Roughness`, and leaves sleeves at compression `0.7mm` clearance with inward-only `Solidify`.

### Exact V5 Loose Drape, Anti-Clip & Woven Shader Spec
- **Kill Compression Fit**: Offset rest normals outward `+5–10mm` sleeves/elbows, `+4–7mm` chest/back, `-4..-8mm` Z gravity hang on sleeve undersides (`vn.z < 0`), tapering to `+2.5mm` at collar/shoulders; sculpt `±3.5–6.0mm` elbow/waist/cuff bunching folds + `1.0–1.5mm` proud welt ridges along armholes/side seams/cuffs.
- **Default 60fps Modifier Stack**: `Subsurf(L1, boundary_smooth='ALL')` → `Displace` (pose-driven fold keys or UV `CLOUDS`, `0.004–0.007m`, `VG_LooseDrape` zeroed at seams/collar) → `Armature(use_deform_preserve_volume=True)` → `CorrectiveSmooth(0.55, iter=6, LENGTH_WEIGHTED, ORCO)` → **`Solidify` POST-Armature** (`1.4–2.0mm` cotton / `2.4–3.0mm` denim/flannel, **`offset=+0.85` outward**, `use_even_offset=True, use_rim=True, bevel_convex=0.45`).
- **Lightweight Pinned Cloth Sim (Wind / Hero Hem)**: `Armature -> Cloth -> CorrectiveSmooth(0.4,4) -> Solidify(offset=+1.0) -> Subsurf(L1)`. Pin `VG_ClothPin` (`1.0` collar/shoulders/chest/cuffs/waist, `0.35->0.0` hem); `quality=6, mass=0.35/0.65, tension=18, bending=0.8/2.5, shrink_min=-0.04, distance_min=0.004, self_collision=False`; collide against a hidden un-masked ~4k torso/arm proxy (`Armature` BEFORE `Collision`). Bind `ShirtPockets`/`JeansStitch` via `SurfaceDeform`.
- **Woven Micro-Shader (UV-Locked, Zero Swim)**:
  - Keep 2K UV PBR (`TexCoord.UV` for weaves/plaid; `Object` only for Z wear/wet gravity).
  - **`Diffuse Roughness = 0.65–0.85`** (Oren-Nayar!), `Specular IOR Level = 0.08–0.14`, `IOR = 1.48`, `Roughness`: twill/denim `0.80–0.88`, flannel/fleece `0.88–0.95`, poly `0.68–0.78`.
  - **Principled v2 Microfiber Sheen**: `Sheen Weight`: cotton/twill `0.45–0.58`, denim `0.40–0.52`, flannel/fleece `0.68–0.88`; `Sheen Roughness`: `0.50–0.62` (twill/denim), `0.32–0.44` (flannel/fleece); **`Sheen Tint = lerp(base_rgb_norm, (0.85,0.85,0.85), 0.55) * AO(8, dist=0.05)`** (`luma 0.35–0.65`, NEVER `0.04`!).
  - **Dual-Scale Bump**: 2K UV `NormalMap(0.75–0.95)` → UV yarn `Bump(Str=0.22–0.35, Dist=0.00028–0.00042m)` → macro fold `Bump(Str=0.25–0.40, Dist=0.004–0.006m)` + `Pointiness(0.51..0.58)*Noise(28)` seam fade (`Val 1.22x, Sat 0.86x`) + `Backfacing` interior (`0.72x` albedo, `R=0.92, Sheen=0.20`).
- **Physically-Based Wet/Soaked Patch (`W` + Capillary Halo `H`)**:
  - Gravity Z-stretched `Noise(Scale=(6,6,1.8), Detail=6)` → `W = smoothstep(0.42, 0.62, raw)`, `H = max(0, smoothstep(0.32, 0.48, raw) - W)`.
  - Inside `W`: `HueSat(Sat=1.22, Val=0.35–0.42)` (`H`: `Val=0.68` matte), `Sheen Weight -> 0.02`, `Roughness -> 0.24–0.36`, `Diffuse Roughness -> 0.35`, **`Coat Weight = 0.55–0.78 * W, Coat Roughness = 0.08–0.15, Coat IOR = 1.333`**, micro-weave bump `× 0.65`.
- **Silhouette > Recolor**: Drive `WhiteUndershirt` collar peek, rolled-forearm cuff (`6mm`), tucked vs untucked waist (`VG_WaistTuck`), jeans cuff stacking, and real `.mhclo` toppers (flannel overshirt, fleece hoodie, quilted vest) bound via `SurfaceDeform`.

---

## 5. Anatomical Hands, Forearm Pronation, Overlapping Acting & 3D Probes

- **Rig & IK Rules (`studio_rig_ik.py`)**: `eb.use_connect = False`, `force_rigify_fk_arms()`, `use_deform_preserve_volume = True`, `UnderClothes_Shrink(-0.0135)` pre-Armature. Clamp 2-bone IK `d <= 0.995 * (L1 + L2)` (elbow `8°..145°`), clavicle follow `18–24%` (cap `<= 9.5°`).
- **Forearm Twist Sharing (Kills Candy-Wrapper Wrists!)**: Promote `_orient_wrist_frame` into `studio_rig_ik.py`: swing-twist decompose (`YXZ`), bleed **`55–65%`** of local-Y pronation/supination into `lowerarm02.{L/R}` (+`15–20%` into `lowerarm01` when `> 90°`). Hard ROM caps: **`|FE| <= 45°`**, radial `<= 20°`, ulnar `<= 30°`, residual wrist Y `<= 20°`.
- **Zero-Penetration Prop Grips**: Lock wrist in prop-local rigid frame (`w_w = cp + R_prop @ w_loc`), 2-iteration palm lock (`< 1.5mm`), 11-step 3D bisection finger wrap against cylinder/OBB SDF `+2.2–4.0mm` skin thickness.
- **Overlapping Action Cascades (60fps)**:
  - *Gaze/Turn*: Eyes saccade `+0f` → head/neck `+4..6f` (VOR counter-rotate `+8..12f`) → clavicle `+6..8f` → spine `+8..10f` → arms `+10..14f`.
  - *Recoil / Shock Cascade*: Pelvis `+0f` → spine `+2..3f` → arm `+3..4f` → head `+5..6f` → wrist `+7..9f` → fingers `+8..11f`. Break L/R twinning by `±3..6f`.
  - *Micro-Life*: Asymmetric breathing (`0.24–0.32 Hz`: `0.55*sin(ph) - 0.14*sin(2*ph)`), subtle contrapposto weight shift, somatic blinks (`3f` close / `5f` open).
- **Mandatory `< 1s` Local 3D Probes (P1–P5)**:
  - **P1 (Wrist/Forearm)**: `|FE| <= 45°`, `lowerarm02` twist share `0.50–0.70`.
  - **P2 (IK & Quat)**: Reach ratio `<= 0.995`, no `> 90°` 1-frame quaternion flips.
  - **P3 (Hand-vs-Prop BVH)**: Evaluated depsgraph `BVHTree` signed clearance `>= -0.8mm`, `>= 3` fingertips within `5mm` of held prop, garment-over-skin `>= 0.8mm`.
  - **P4 (Grounding)**: Boot soles within `±3mm` of floor plane.
  - **P5 (Anti-Freeze)**: Head/face/hand angular velocity `RMS >= 0.15°` across any 2.0s hero window.
