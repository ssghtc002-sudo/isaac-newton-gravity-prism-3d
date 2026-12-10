# PRODUCTION CONTRACT — `cornershot-hinge-gun` (V19 Native 4K)

- **Episode Slug:** `cornershot-hinge-gun` (Episode #7)
- **Title:** How a Gun Shoots Around Corners — CornerShot
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`)
- **Audio Version:** `v1_cornershot_hinge_16s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh `f/7.1–8.0`, `use_motion_blur = True`).
- **SSOT:** [`src/cornershot_contract.py`](src/cornershot_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — Urban Tactical Concrete Courtyard** (`courtyard_4k.exr` 32-bit HDRI driving brushed stainless steel hinge reflections, matte glass-filled polymer chassis, weathered chipped concrete corner pillar at `X = -0.48..+0.02, Y = +0.18..+0.80`, and crisp directional daylight shadows contrasting the emerald-cyan camera optic and glowing rear LCD reticle).
2. **Hero Signature Money-Shot:** Real 22-shell Blendkit Glock (`57046a86-0d6b-4253-a105-462afcfe3c26`) mounted inside the pivoting front carriage of a CNC-machined CornerShot chassis with a massive central **63° stainless steel hinge** (`0° → 60°` operational swing around the chipped concrete corner), under-barrel optical camera + laser pod feeding a fold-out rear LCD crosshair monitor, and **sapphire-cutaway hinge macro** revealing the articulated steel trigger-linkage pushrod & bell-crank cam snaking around the `60°` bend to pull the front Glock's own trigger before firing around the blind corner.
3. **Direct Word-1 Mechanism Script (`16.0 s`, ZERO meta-intros):**
   - **B1 (`0.08–3.92 s`):** *"A CornerShot rifle looks broken in half — until its steel hinge swings sixty degrees around a concrete wall."*
   - **B2 (`4.02–7.92 s`):** *"A tiny camera under the barrel feeds live video straight back to a fold-out screen behind cover."*
   - **B3 (`8.04–12.22 s`):** *"Squeeze the rear trigger, and a flexible steel linkage snakes through the hinge to pull the pistol's own trigger."*
   - **B4 (`12.40–15.92 s`):** *"The front pistol fires around the blind corner while the operator never exposes a single inch of their body."*
4. **Orchestral & Real-Foley Sonic Palette:** Taut urban-thriller string ostinato, muted low brass, and tactical pulse (`FluidSynth` orchestral score) + machined hinge latch unclick (`f=28`), hydraulic-steel `60°` pivot detent lock (`f=210`), optical servo & HUD lock-on chime (`f=340`), articulated linkage rod glide (`f=565`), crisp Glock trigger break (`f=685`), **exact `333 ms` digital BGM silence (`f=735..755`)**, explosive 9mm blind-corner gunshot (`f=756`), slide slam (`f=760`), and concrete-courtyard brass ping (`f=774`).
5. **In-World Branding & Diegetic Visuals:** ZERO floating 3D plaques, ZERO 2D watermark. Official channel mark **`"GOYAL S MO CS-07"`** physically engraved on the camera-facing (`-Y`) flat of the anodized CNC hinge housing at `(-0.048, -0.029, -0.004)`.
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` + `4 px` `#000000` outline, locked at `NDC Y = -0.562`.

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, `HARD_CUT_PRE_FRAMES = ()`)

| Beat | Frames | Time (s) | Unique One-Take Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_HINGE_SWING` | `1..240` | `0.00–4.00` | Tactical corner 3/4 arc (`34→36 mm, f/8.0`): hinge pin retracts (`f=28`), front carriage carrying real Glock swings `0° → 60°` (`f=45..210`) cleanly around chipped concrete corner (`+0.02, +0.18`) while rear stock stays behind cover | `hinge_unlock=28`, `swing_start=45`, `swing_lock_60=210` |
| `B2_OPTIC_FEED` | `241..480` | `4.02–8.00` | **Optic-to-LCD Signal Sweep (`36→42 mm, f/8.0`)**: pushes onto glowing emerald-cyan under-barrel camera + laser (`f=340`), then glides back along braided armored video cable through hinge to fold-out rear LCD crosshair display | `camera_lock_on=340` |
| `B3_LINKAGE_CUTAWAY` | `481..740` | `8.02–12.33` | **Signature Money-Shot (`42→44 mm, f/8.0`)**: rear trigger squeezes (`f=505`), sapphire-cutaway hinge reveals articulated steel pushrod & bell-crank snaking around `60°` pivot (`f=565`) to pull & break front Glock's own trigger (`f=685`) | `rear_trigger_pull=505`, `linkage_transfer=565`, `front_trigger_break=685` |
| `B4_BLIND_CORNER_FIRE` | `741..960` | `12.35–16.00` | **Blind-Corner Climax & Hero Reveal (`35→32 mm, f/8.0→7.1`)**: `333 ms` silence (`f=735..755`), molten amber-gold AgX muzzle flash & 9mm bullet fire along `60°` alley vector (`f=756`), slide blowback (`f=760`), spinning brass eject (`f=774`), full shielded-rear reveal | `bgm_silence_start=735`, `bgm_resume=755`, `shot_fire=756`, `slide_kick=760`, `casing_eject=774` |

---

## 3. Canonical World Coordinates & Blendkit Glock Mount
- **Central 63° Hinge Axis:** `(0.0, 0.0, 0.0)` vertical `+Z` pin (`R = 0.032 m`, `Z = -0.056..+0.038 m`); active operational swing `0° → +60°` (`+X` toward `+Y`).
- **Shielded Rear Chassis (`-X` behind concrete wall):** Buttstock `X = -0.440 m`, rear trigger `(-0.160, 0.0, -0.036)`, fold-out LCD display `(-0.175, -0.068, +0.028)` (`88×56 mm`), engraved mark `"GOYAL S MO CS-07"` at `(-0.048, -0.029, -0.004)`.
- **Pivoting Front Carriage (`lx = 0.0..+0.342 m`):** Blendkit Glock (`57046a86-0d6b-4253-a105-462afcfe3c26`, `GLOCK_CANON_ROWS` + `GLOCK_MOUNT_X = +0.328 m`) places slide rear at `lx = +0.060 m`, Glock trigger at `(+0.173, 0.0, -0.036)`, chamber at `lx = +0.210 m`, ejection port at `(+0.206, -0.012, +0.004)`, muzzle at `lx = +0.328 m` (`(+0.164, +0.284, 0.0)` at `60°`), under-barrel optic at `(+0.342, 0.0, -0.044)`.
- **Weathered Concrete Tactical Pillar:** `X = [-0.480, +0.020]`, `Y = [+0.180, +0.800]`, `Z = [-1.400, +1.800]` (leading chipped corner edge `(+0.020, +0.180)`, `>= 5.6 cm` carriage clearance at `60°`, zero camera-ray occlusion across all 960 frames).

---

## 4. Verified Real Assets & QA Hero Frames
- **Hero Pistol & Cartridge:** Blendkit `57046a86-0d6b-4253-a105-462afcfe3c26` (Glock, 22 separable shells) & `4f000bdf-e84f-4f94-a880-c105f9ad4560` (9mm Parabellum).
- **32-bit `.exr` HDRI & 2K PBR:** Poly Haven `courtyard` (`courtyard_4k.exr`), `metal_plate`, `concrete_floor_worn_001`, `asphalt_pit_lane`.
- **QA Hero Frames (`8`):** `(18, 120, 215, 340, 455, 615, 762, 910)`.
