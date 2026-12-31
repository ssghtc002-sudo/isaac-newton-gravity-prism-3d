# S3-24 — "How Many Coins Stop a Bullet?" — V7 Design Blueprint

- **Episode Slug / Prefix:** `how-many-coins-stop-bullet` / `p24_*` (`1080×1920`, `60 fps`, `~22.0s / 1320f` pre-TTS lock)
- **Pipeline Standard:** Blender 5.3.0 Cycles OptiX + `AgX - Punchy` | V7 Solid CNC Cutaway + V7 3D Forehead Hole
- **Locked Studio Masters:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` ZEV/TTI Glock 9mm) & `assets/goyal_hero_master.blend`

---

## 1. Verified Real-World US Quarter Dimensions & Ballistic Physics
- **US Quarter (25¢ Clad, 1965–present):** Diameter **`24.26 mm`** (`R = 12.13 mm`), thickness **`1.75 mm`**, **`119` reeded edge grooves** (`0.64 mm` pitch), mass **`5.670 g`**, density **`8.92 g/cm³`** (ductile FCC alloy, yield `~250–320 MPa`, `75–95 HB`).
- **Clad Sandwich Metallurgy (`91.67% Cu / 8.33% Ni` total):** Two outer **cupronickel (`75% Cu / 25% Ni`)** clad faces (`0.29 mm` each, `~1/6` thickness per face) roll-bonded over a **pure `100%` copper core** (`1.17 mm`, `~2/3` thickness), exposing the signature copper stripe across all `119` edge reeds and any sheared tear.
- **Projectile (`studio_bullet_cinema.py`):** `9×19mm` `115 gr` (`7.45 g`) FMJ (`9.02 mm` dia, `15.5 mm` len, `360 m/s`, `480 J`), 144-seg 3-groove ribbed golden-copper Hero Bullet (`1.38×` open flight, `1.70×` macro CNC cutaway, `1.00×` live contact).
- **1 Quarter (`1.75 mm`):** Zero ricochet — punches clean through, bending & tearing the thin clad disc like foil (`~25 J` absorbed, petaled exit lips flashing raw copper core).
- **~30 Stacked Clamped Quarters (`30 × 1.75 mm = 52.5 mm`, `170.1 g`, `$7.50`):** Stops 9mm dead inside coins `#26–#28` (`~46.0 mm` depth, `6.5 mm` intact behind). Clamped tight in a steel vise sleeve (preventing sideways scatter), each disc **dishes & cups plastically** into a **nested conical metal stack** (`11°–18°` cones absorbing energy via hoop-tension work-hardening + inter-coin friction) while the 9mm mushrooms (`9.0 → 14.2 mm`) to a dead halt.

---

## 2. Armored US Mint Vault Table Set & Mode D Lighting
- **Mode D Armored US Mint Vault Noir:** `studio_small_09_4k.exr` (`cc0_assets.apply_hdri_world`, crisp specular wrap on silver/copper/gunmetal) + warm **`3000K`** brass banker/vault directional spots vs cool **`6600K`** security rim lights + constant hero Glock key/rim & glossy `SpecStrip` (zero post-flash blackout; no large `visible_glossy=True` area washes).
- **Counting Table (`Z_TABLE = 0.780 m`):** Heavy armored steel Mint counting desk inlaid with dark green wool baize (`Rough 0.86`, `Sheen 0.45`, 2K fabric weave), recessed steel ballistic clamping vise/sleeve grounded flush on `Z_TABLE`, stacked & tipped `$10` US Mint rolled quarter tubes (`40` coins = `70.0 mm`, orange/kraft wrappers), brushed-steel coin sorting trays, and scattered spare quarters.
- **Vault Background (`f/1.8–f/2.2` Bokeh):** Spoked circular steel US Mint vault door, security bars, dark reinforced concrete/steel vault walls (`2K PBR`, `ROOM X=[-2.4,2.4], Y=[-2.5,2.4], Z=[0,2.9]`), zero flat untextured surfaces.

---

## 3. Binary Anisotropic Cupronickel + Exposed Copper-Core Edge PBR Shader
- **100% Local-Space Sandwich Mask (`TexCoord.Object`):** Coin thickness along local `Y` (`±0.875 mm`): binary `abs(local_Y) < 0.000585 m` selects **pure copper core** (`1.17 mm` central band); `>= 0.000585 m` selects **cupronickel clad faces** (`0.02 mm` crisp roll-bond bevel); radial rim (`r > 11.95 mm`) drives `119`-groove sinusoidal reeding bump/displacement.
- **Cupronickel Clad (`Faces + Outer Reed Lips`):** `Metallic = 1.0`, `Anisotropic = 0.55`, `Roughness = 0.16` (micro-scratched `0.13–0.21`), **`ShaderNodeTangent` (`RADIAL` on coin axis)** for real cartwheel mint luster, linear silver-nickel `(0.76, 0.74, 0.69)` + embossed raised rim & relief bump.
- **Exposed Pure Copper Core (`Center Edge Band + Torn/Cut Sections`):** `Metallic = 1.0`, `Anisotropic = 0.55` (`ShaderNodeTangent`), `Roughness = 0.16` (`0.15–0.21`), warm copper linear `(0.86, 0.42, 0.24)` with fine shear striations on torn petals and CNC cut faces.

---

## 4. V7 100% Solid CNC Half-Section Cutaway (`p21_v7_teardown.py` Pattern)
- **Zero Translucent X-Ray Shells:** Crisp binary local-space `+X > +0.0015 m` CNC half-section slice (`CONSTANT` toggle during Act-3 cutaway) cleanly splits the steel clamping sleeve and all `30` quarters, backed by solid beveled CNC cut-face walls exposing the bright `1.17 mm` copper core inside **every single coin**.
- **Nested Dished Cone Anatomy (`64`-seg Profiles):** Coins `#1–#8` perforated with flared cupronickel/copper petals → `#9–#25` progressively dished/cupped `11°–18°` nested silver cones locking tight around the slug → `#26–#30` stretched intact cup halting the **flattened mushroomed 9mm FMJ nose** (`1.70×` macro scale, `f/16` deep DoF, solid sheared copper/nickel slivers + amber micro-sparks).
- **Calibrated Macro Cavity Lights (Anti-Wash):** `L_P24_V7_TeardownKey` **`1.8W`** (`3400K`, `visible_glossy=False`, `diff=0.55, spec=0.65`) + `L_P24_V7_TeardownRim` **`1.6W`** (`4600K`, `visible_glossy=True`, `diff=0.05, spec=1.60` catching silver cones & copper core stripes) + `L_P24_V7_BulletRim` **`2.4W`** (`3100K`, light-linked `LL_P24_BulletOnly`).

---

## 5. Hero Character (`veteran_salt_pepper`) & Acting Specs
- **Archetype (`studio_v5_character.py`):** `assets/goyal_hero_master.blend` configured with **`veteran_salt_pepper`** (`mel=(0.68, 0.78), red=0.14, rgh=(0.30, 0.40), silver=0.22, stub_on=True, stub_len=1.50, stub_skin=0.38`), `warm_grade_mpfb_skin` Random-Walk SSS, jet-black pupil bypass + off-axis `10:30` `95W` `LL_V5_EyesOnly` pinpoint catchlight.
- **Wardrobe:** **Dark charcoal overshirt** (loose UV woven twill folds, linear `(0.018, 0.020, 0.024)`, `Rough 0.80–0.88`, `Sheen 0.48`, hybrid side-clearance/rear-hug collar, zero wetsuit sleeves) over dark slate tee & charcoal trousers.
- **Placement & Performance:** Seated behind Mint desk facing `-Y` (`HERO_ROOT_POS = (0.000, 1.140, 0.000)`, `HERO_EYES = (0.000, 1.070, 1.385)`, `P_forehead = (0.000, 1.045, 1.432)`, `HERO_CROWN_Z = 1.525`, `NDC Y <= 0.88`); somatic blinks (`3f/5f`), `CheekSquint=0` on grins, `lowerarm02` forearm twist sharing, zero prop pass-through.

---

## 6. Exact Collinear Act-1 Coordinates & V7 Shock Climax
- **Glock 9mm (`GOYAL S MO`):** `GLOCK_ROOT_POS = (0.000, -1.177, 1.102)`, `GLOCK_ROOT_ROT_Z_DEG = +90.0°` (`+Y` bore), `Z_LINE = 1.150 m`, `Y_MUZZLE = -1.100 m`, Ransom-Rest hinge `_HINGE_LOC = (-0.080, 0.0, -0.104)`, stencil `(0.0093, -1.171, 1.1495)`.
- **Act-1 Collinear Single-Coin Ray (`theta = 0.000°, yaw = 0.000°`, `<= 0.05 mm` error, `0` cut smear):**
  - `P_muzzle = (0.000, -1.100, 1.150)` → Single Quarter #1 in brass bench clip **`P_coin1 = (0.000, 0.360, 1.150)`** → clean exit through `Y = 0.720 m`.
  - **Zero-Gap Bullet-Cam (`S3-01` V38 DNA):** `f1..12` (`0.20s`) 0ms Glock fire + spring recoil + brass eject → `f12..22` (`10f` whip-blend) → locked rear-3/4 Bullet-Cam chase (`d(cam-bullet)/df == 0`, bullet `NDC X ≈ -0.22`); same `10f` whip-chase on Shot 2.
- **Shot 2 Clamped 30-Quarter Stack (Horizontal Collinear on `Z_LINE = 1.150 m`):**
  - `Y_STACK_FRONT = 0.4800 m`, `STACK_LEN = 0.0525 m`, `Y_STACK_BACK = 0.5325 m`, **`Y_BULLET_STOP = 0.5260 m`** (coin `#27`).
- **Act-5 Dead-Center V7 3D Forehead Bullet-Hole Shock Climax (`studio_v7_headhole.py` + `p20_v6_act1_ray.py`):**
  - Direct cut (`1.2–1.8s`, ZERO 4s filler!) after dead-stop silence: hero smugly holds/taps ONE lucky quarter flat against his forehead (`payoff coin preserved`), while Glock pitches via Ransom-Rest hinge solve (`~+7.5°`, `<= 0.1 mm` ray error) straight to `P_forehead = (0.000, 1.045, 1.432)`.
  - Surprise 9mm punches dead-center through the single coin into a rigidly `head`-bone-parented 64-seg **V7 3D see-through forehead tunnel** (`V7_HeadHole_Axis`, organic noise-feathered rim, `18W` no-whiteout flash, copper sparks + curling smoke), triggering **centered straight-back recoil** (zero sideways slump!) framed by adaptive `38–68 mm` raycast-clamped close-up (`motion_blur_position='START'`).

---

## 7. 5-Act Viral Arc, Audio & QA Gates
| Act | Window | Core Visual Beat & Mechanics |
| :--- | :---: | :--- |
| **1. Hook** | `0.0–5.0s` | `0.00–0.48s` speech-free 0ms Glock fire → `10f` whip Bullet-Cam → 1 quarter bends & tears like foil (`f` peak) |
| **2. Pivot** | `5.0–9.0s` | `-4.5°` banked rewind → brass/steel vise clamps `30` quarters (`52.5 mm`, `$7.50`) tight on green baize desk |
| **3. CNC Cut** | `9.0–15.5s` | Shot 2 `10f` whip → **100% solid CNC half-section cutaway** (`1.8W/1.6W` lights): 30 dished silver/copper cones nest |
| **4. Stop** | `15.5–17.5s` | Flattened mushroomed 9mm locks dead in coin `#27` (`46 mm`) inside exact `300 ms` `0.00000` digital BGM silence |
| **5. Shock** | `17.5–22.0s` | Direct-cut 1-quarter forehead brag → V7 dead-center 3D forehead bullet hole + straight-back recoil + `<= 1.2s` hold |

- **Broadcast Audio (`-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `0.00000` floor):** `studio_pro_bgm.py` Mixkit commercial BGM + 100% real CC0 Foley (`0` synth violations, `±1f` lock, metallic coin chimes/ringing/tear) + `en-US-BrianNeural` VO (`>= +6 dB` SNR).
- **Subtitles & QA Locks:** `1080×1920` Natural Sentence Case (`Y = 1510 px`, 1–4 words, drop `1.0s` early); `STACK_DROP_FRAME = TOTAL_FRAMES + 5`; pass `verify_framing.py`, P1–P5 probes, 76-pt + 5s 100%-frame `qa_full_video_5s.py`, and CloudFront invalidation.
