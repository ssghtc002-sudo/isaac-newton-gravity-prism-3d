# PRODUCTION CONTRACT — `kriss-vector-recoil` (V19 Native 4K)

- **Episode Slug:** `kriss-vector-recoil`
- **Title:** How a No-Recoil Gun Works — KRISS Vector Super V
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_kriss_vector_recoil_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/6.3–9.0`, `use_motion_blur = True`).
- **SSOT:** [`src/vector_contract.py`](src/vector_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C/A — Modern Aerospace Testing Hangar** (`hangar_interior` 4K `.exr` HDRI driving brushed titanium/steel speculars, flat-dark-earth/charcoal polymer micro-grain, sapphire cutaway glass, and tungsten counterweight sheen; cool steel-blue skylight key vs warm amber overhead work lamps, brushed aluminum ballistics test rig at `Y = +0.28..+1.40 m`, deep dark hangar bokeh at `Y = +1.80..+9.00 m`).
2. **Hero Signature Money-Shot:** High-precision CNC-machined **KRISS Vector .45 ACP Super-V** (`32–48` seg beveled polymer/steel receiver, angled forward magazine well, ultra-low bore axis at `Z = 0.0`, full top Picatinny rail, sapphire-glass camera-facing cutaway side housing) exposing the **Super V Recoil Mitigation System**: horizontal delayed-blowback bolt slamming rearward (`-0.056 m`) onto an articulated pivoting steel slider arm (`+18° → -48°`), driving a heavy tungsten/steel counterweight block **STRAIGHT DOWNWARD (`-0.072 m`)** along twin vertical machined guide rails behind the magazine well to crush the vertical coiled recoil spring and physically cancel upward muzzle climb.
3. **Direct Word-1 Mechanism Script (`66 words`, `16.0 s`, ZERO meta-intros):**
   - **B1 (`0.08–3.92 s`):** *"Normal guns kick backward and flip your muzzle toward the sky — but the KRISS Vector breaks that rule."*
   - **B2 (`4.02–7.88 s`):** *"Inside its chunky frame sits a slanted steel track called the Super V system."*
   - **B3 (`7.98–12.18 s`):** *"When the bolt slams backward, curved cams force a heavy steel counterweight straight down behind the magazine."*
   - **B4 (`12.52–15.92 s`):** *"By redirecting recoil straight down instead of up, twelve hundred rounds a minute stay dead on target."*
4. **Orchestral & Real-Foley Sonic Palette:** Taut cyber-industrial low strings, brass pulse & metallic percussion (`FluidSynth` orchestral score) + crisp `.45 ACP` sub-punch shots, sapphire cutaway mechanical lock, heavy steel cam slide, tungsten counterweight vertical thud, coiled spring rebound, **exact `333 ms` true digital BGM silence (`f = 735..755`)**, and a rhythmic `1,200 RPM` slow-mo 3-round sewing-machine burst crescendo.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D plaques, ZERO 2D watermark. Mechanics explained purely through sapphire-glass cutaway housing, AgX molten amber-gold breech flash, glowing curved V-cam rails, and real vertical counterweight displacement. Official mark **`"GOYAL S MO SUPER-V"`** laser-etched/molded along the upper receiver rail at `(-0.012, -0.023, +0.048)`.
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_FLAT_SHOT` | `1..240` | `0.00–4.00` | Low front-3/4 hangar exterior (`36→43 mm, f/8.0–9.0`): iconic angular KRISS Vector fires crisp `.45 ACP` shot (`f=42`) while low-bore barrel stays laser-flat (`pitch <= 0.32°`); smooth side orbit to cutaway | `shot1_fire=42` |
| `B2_SUPERV_REVEAL` | `241..480` | `4.02–8.00` | **Sapphire Cutaway Push-In (`43 mm, f/9.0`)**: camera-facing housing transitions crystal clear (`f=236..282`), zooming tightly onto slanted steel V-cam rails, horizontal bolt, pivot slider & vertical counterweight | `cam_reveal=245` |
| `B3_DOWNWARD_SLAM` | `481..740` | `8.02–12.33` | **Money-Shot Vertical Crane Drop (`43→42 mm, f/9.0–8.5`)**: ultra-slow-mo `.45` ignition (`f=492`) drives bolt rearward (`f=516`), pivots slider down (`f=548`), slams tungsten block `-0.072 m` straight down (`f=632`) crushing vertical spring (`scale_z = 0.28`), rebounding (`f=672`) | `shot2_ignite=492`, `bolt_rear_start=516`, `slider_deflect_down=548`, `counterweight_bottom=632`, `spring_rebound=672` |
| `B4_BURST_TARGET` | `741..960` | `12.35–16.00` | **Climax Silence → Level-Burst Pull-Back (`42→32 mm, f/8.5–6.3`)**: `333 ms` silence (`f=735..755`), 3-round slow-mo burst (`f=765, 816, 867`) pumping counterweight vertically like a sewing machine as 3 copper `.45` bullets fly dead-level past `"GOYAL S MO SUPER-V"` | `bgm_silence_start=735`, `bgm_resume=755`, `burst_shot_1=765`, `burst_shot_2=816`, `burst_shot_3=867` |

---

## 3. Canonical World Coordinates & Mechanical Geometry

- **Weapon Alignment:** Upright along `+X` (stock `-0.340 m` → muzzle `+0.245 m`, length `0.585 m`); low bore axis at `(Y = 0, Z = 0)`; camera stays strictly on `-Y` side (`180°` axis).
- **Receiver & Magwell:** Receiver half-width `0.022 m`, top Picatinny rail `Z = +0.068 m`, lower vertical housing floor `Z = -0.158 m`; angled `.45 ACP` magazine well canted `14°` forward from `(+0.010, 0, -0.018)` to `(+0.062, 0, -0.225)`.
- **Super V Internal Tracks (Behind Magwell):**
  - Horizontal delayed-blowback bolt (`Z = 0.0`): `X = -0.018 m` (locked) → `-0.074 m` (full rear stroke, `-0.056 m`).
  - Pivoting steel slider arm: hinged at `(-0.046, 0, -0.022)`, sweeps `+18.0° → -48.0°`.
  - Heavy tungsten/steel counterweight (`X = -0.034 m`, half-height `0.018 m`): `Z = -0.038 m` (top) → `-0.110 m` (bottom, exact **`-0.072 m`** vertical drop).
  - Vertical coiled recoil spring (`X = -0.034 m`, floor `Z = -0.156 m`, rest length `0.100 m`): compresses strictly `1.000 → 0.280`.
- **In-World Channel Mark:** `"GOYAL S MO SUPER-V"` laser-etched on upper receiver rail at `(-0.012, -0.023, +0.048)`.

---

## 4. Verified Real Assets & PBR Cache (`src/cc0_assets.py`)
- **32-bit `.exr` HDRI:** Poly Haven `hangar_interior` (`hangar_interior_4k.exr`) — modern aerospace testing hangar IBL.
- **2K/4K Box-Projected PBR Maps:** `metal_plate` (machined steel V-cam rails & tungsten counterweight), `concrete_floor_worn_001` (hangar bay floor), `brushed_metal` (aluminum ballistics test rig & upper rail).
- **Precision Hero Geometry:** CNC-machined `32–48` seg beveled polymer/steel shells, Picatinny rail, sapphire-glass cutaway panel (`LightPath.Is Shadow Ray -> Transparent`), `.45 ACP` copper/brass cartridges.
- **QA Hero Frames (`8`):** `(18, 48, 285, 420, 555, 632, 818, 912)`.
