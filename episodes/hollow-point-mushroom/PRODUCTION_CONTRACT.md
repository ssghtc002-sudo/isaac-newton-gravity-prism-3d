# PRODUCTION CONTRACT — `hollow-point-mushroom` (V19 Native 4K)

- **Episode Slug:** `hollow-point-mushroom`
- **Title:** How a Hollow-Point Bullet Mushrooms Inside a Target
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_hollow_point_mushroom_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/5.6–6.5`, `use_motion_blur = True`).
- **SSOT:** [`src/hollowpoint_contract.py`](src/hollowpoint_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode A/B — High-Speed Phantom Camera Ballistics Lab** (`studio_small_09` 4K 32-bit `.exr` HDRI driving brushed-copper jacket glints, brushed dark-steel lab table, and crisp gelatin caustics, paired with cool-slate backdrop `#0d1822` + calibrated 1 cm laser grid + dual glowing cyan/amber high-speed Phantom studio strobes).
2. **Hero Signature Money-Shot:** Precision-sculpted 9mm JHP (**Jacketed Hollow-Point**, inspired by Blendkit `4f000bdf-e84f-4f94-a880-c105f9ad4560`, `1.45×` macro display scale for 9:16 mobile clarity) with 6 radial pre-scored copper jacket skives, scooped-out hollow nose cavity, and soft silver-grey lead core firing into a crystal-clear amber-gold **10% Ordnance Ballistic Gelatin Block** (`0.38 × 0.16 × 0.16 m`, `IOR = 1.38`). Tracked by a **100% Continuous Phantom Macro-to-Gel One-Take**: extreme `90 mm` macro orbiting the spinning nose cuts in air → impact shock ripples on gel entry (`X = -0.12 m, f = 260`) → hydraulic wedge filling the cavity → ultra-slow-mo inside translucent gel as all **6 copper petals peel smoothly outward to `105°`** like a metallic rose inside a pulsing `0.058 m` temporary stretch cavity → cavity collapse flash (`f = 760`) & dead stop at `X = +0.11 m` (`f = 860`, `0.15 m` clear of rear exit).
3. **Direct Word-1 Mechanism Script (`74 words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.08–3.92 s`):** *"Look closely at the tip of a hollow-point bullet — that tiny scooped-out nose hides six razor-thin copper cuts."*
   - **B2 (`4.05–7.90 s`):** *"The instant it hits soft gel, intense fluid pressure rushes inside the hollow nose like a hydraulic wedge."*
   - **B3 (`8.05–12.22 s`):** *"From the inside out, all six copper petals peel violently backward, doubling the bullet's diameter into a jagged mushroom."*
   - **B4 (`12.60–15.88 s`):** *"That huge surface area acts like a parachute, dumping all its energy inside and stopping dead without passing through."*
4. **Orchestral & Real-Foley Sonic Palette:** Taut high-speed laboratory pulse (cellos, muted brass, high tremolos via `FluidSynth`) + supersonic air whiz, resonant gel impact thump, pressurized hydraulic rush, tearing metallic copper peel, expanding sub-bass cavity balloon, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, cavitation implosion shock pop (`f = 760`), and settling bubble decay.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D plaques; mechanics read purely through exposed copper skives, translucent amber gel caustics, hydraulic wedge flow, and real 6-petal deformation. Official channel marks physically engraved in-world: **`"GOYAL S MO 9MM JHP"`** on the brass casing headstamp rim & **`"GOYAL S MO LAB-06"`** on the anodized lab calibration rail at `(0.045, -0.096, -0.086)` (zero 2D watermark).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique Phantom One-Take Camera & Ballistic Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_NOSE_MACRO` | `1..240` | `0.00–4.00` | **90 mm Nose-Cone Macro Mute Test (`88→92→80 mm, f/5.6–6.0`)**: front-3/4 macro orbit around spinning supersonic 9mm JHP (`X = -0.240 → -0.130 m`), cyan/amber glints on 6 copper skives, gleaming gel block ahead | `bullet_spin_approach=12`, `nose_macro_lock=96` |
| `B2_GEL_HYDRAULIC` | `241..480` | `4.02–8.00` | **Gel Entry & Hydraulic Wedge (`74→62 mm, f/6.2–6.4`)**: bullet pierces gel face (`X = -0.120 m, f = 260`), concentric translucent ripples race across entry face while amber fluid packs the hollow nose | `gel_impact=260`, `hydraulic_fill=340` |
| `B3_MUSHROOM_BLOOM` | `481..740` | `8.02–12.33` | **Front-3/4 Copper Rose Money-Shot (`62→52 mm, f/6.4–6.5`)**: camera leads ahead of nose inside translucent gel as all 6 copper petals peel smoothly `0° → 105°`, exposing flattened lead core inside `0.058 m` stretch cavity | `petals_start_peel=485`, `cavity_peak=670`, `bgm_silence_start=735` |
| `B4_CAVITY_STOP` | `741..960` | `12.35–16.00` | **Implosion Flash → Lab Crane Reveal (`48→40 mm, f/6.2–5.8`)**: `333 ms` digital mute (`735..755`), cavity implosion flash (`f = 760`) + bubble trail as copper flower stops dead at `X = +0.110 m` (`f = 860`) above `"GOYAL S MO LAB-06"` | `bgm_resume=755`, `cavity_collapse=760`, `bullet_stop=860` |

---

## 3. Canonical World Coordinates & Verified Assets

- **Flight Axis:** `+X` along `(Y = 0, Z = 0)`; camera strictly `Y < 0` looking toward `+Y` (`180°` axis locked).
- **10% Ordnance Gel Block (`0.380 × 0.160 × 0.160 m`):** `X ∈ [-0.120, +0.260]`, `Y ∈ [-0.080, +0.080]`, `Z ∈ [-0.080, +0.080]`, `IOR = 1.38`.
- **Lab Table & Backdrop:** Brushed-steel table top `Z = -0.080 m`; anodized calibration rail `"GOYAL S MO LAB-06"` at `(0.045, -0.096, -0.086)`; cool-slate laser grid backdrop (`#0d1822`, `1 cm` grid) at `Y = +0.420 m`.
- **Real Assets & PBR (`src/cc0_assets.py`):** Blendkit 9mm cartridge `4f000bdf-e84f-4f94-a880-c105f9ad4560` + custom 6-petal deforming JHP mesh, Poly Haven 4K `studio_small_09` `.exr` HDRI, 2K box-projected `metal_plate` PBR.
- **QA Hero Frames (`8`):** `(24, 115, 264, 370, 540, 670, 762, 910)`.
