# PRODUCTION CONTRACT — `minigun-6000-rpm` (V19 Native 4K)

- **Episode Slug:** `minigun-6000-rpm`
- **Title:** How a Minigun Fires 6,000 Bullets/Min Without Melting
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`), `HARD_CUT_PRE_FRAMES = ()` (100% Continuous Bullet-Time One-Take).
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / `OIDN_GPU=1`), scene-referred `AgX - Punchy`, linear `Fog Glow` halation, 6-blade bokeh (`f/5.6..f/6.8`), `use_motion_blur = True`.
- **SSOT:** `src/minigun_contract.py` (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode & 4K `.exr` HDRI:** **Mode C — Golden-Hour Tactical Helicopter Doorway** powered by Poly Haven `industrial_sunset_02` 32-bit `.exr` HDRI (warm amber sunset rim light against deep cobalt dusk shadows) + crisp directional sunset key + helicopter cabin cool-amber practicals (`2600K` cabin gauge glow vs warm sky backlight).
2. **Hero Signature Money-Shot:** CNC-machined high-poly **M134 6-barrel Gatling rotary cannon** pointing along `+X` (rotor axis `(X, 0, 0)`) inside a helicopter pintle doorway, featuring a **translucent sapphire-glass rotary breech housing (`X = -0.14..+0.08, R = 0.068m`)** exposing all 6 reciprocating bolts riding the machined helical steel cam track — loading real Blendkit 7.62mm brass cartridges at **6 o'clock (`-90°`)**, locking & firing strictly at **12 o'clock (`+90°, Z = +0.038m`)**, and extracting spent brass at **3 o'clock (`180°, -Y` camera side)** — while the 1 active barrel glows molten cherry-red and the 5 resting barrels visibly cool through orange → amber → cool gunmetal blue!
3. **Narrative Angle & Direct Script (Word-1 Mechanism Hook, `58 words`, `16.00 s`, ZERO meta-intros):**
   - `B1 (0.10–3.85 s)`: *"Fire six thousand rounds a minute through one barrel, and solid steel melts in seconds."*
   - `B2 (3.95–7.90 s)`: *"Instead, an electric motor spins six barrels together inside a rotary housing."*
   - `B3 (8.05–12.15 s)`: *"As each barrel hits the top, a cam track locks a bolt, fires a round, and ejects the brass."*
   - `B4 (12.50–15.85 s)`: *"The other five barrels cool down in the air—keeping it firing nonstop."*
4. **Orchestral & Foley Sonic Palette (`v1_minigun_6000rpm_16s`):**
   - **BGM (`FluidSynth` + `FluidR3_GM.sf2`):** Tense low-string & contrabass mechanical ostinato + brass horn swells + taiko pulse, executing a razor-sharp **333 ms true digital silence (`f=716..736`, `peak = 0.00000`)** immediately before the `burst_finale (f=740)` brass-and-percussion climax.
   - **Foley & Sub-Bass (`±1f` synced to `EV`):** Electric motor high-torque whine (`motor_spinup=18`), heavy breech cam-lock clack (`cam_lock=300`), deep rotary cannon sub-braam shots (`shot_1..5` + `burst_finale`), metallic cascading brass casing clinks, and subtle helicopter turbine air rush.
5. **Diegetic Storytelling, Branding & Pixel-Locked Subtitles:**
   - **ZERO floating 3D text plaques.** Thermal physics read strictly through blackbody barrel glow (`barrel_heat(f, i)`), machined sapphire cutaway, cam-driven bolts, fiery AgX amber-gold muzzle jets, streaking copper tracers, and cascading ejected brass.
   - **In-World 3D Branding Only:** `"GOYAL S MO • M134"` physically engraved on the `-Y` rotary housing side plate (`X = -0.03, Y = -0.070, Z = -0.022`, zero 2D watermark).
   - **Subtitles (`@zackdfilms` spec):** `DejaVuSans-Bold.ttf`, `62 px`, natural sentence case, `1–4` words (`<= 24` chars), `#FFFFFF` + `4 px` `#000000` outline + `2 px` shadow, locked at `margin_v = 390` (`NDC Y = -0.562`).

---

## 2. Continuous 4-Beat One-Take Architecture (`1..960` @ `60 fps`, ZERO Cuts)

| Beat | Frames | Time (s) | Continuous Camera & Visual Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_SPINUP` | `1..230` | `0.00–3.83` | Dramatic front-3/4 helicopter door-gunner opening (`38→45 mm, f/5.8→6.4`) on the 6-barrel cluster spinning up; top barrel glows cherry-red hot while drive motor engages and fires initial slow-mo rounds | `motor_spinup=18`, `shot_1=90`, `shot_2=210` |
| `B2_CAM_BREECH` | `231..480` | `3.85–8.00` | Smooth macro glide (`45→48 mm, f/6.4→6.8`) into the translucent sapphire rotary housing showing all 6 bolts riding the helical cam track: feeding at 6 o'clock, locking & firing at 12 o'clock, extracting at 3 o'clock | `cam_lock=300`, `shot_3=340`, `shot_4=480` |
| `B3_MUZZLE_COOL` | `481..730` | `8.02–12.17` | Camera tracks forward (`48→44 mm, f/6.8→6.0`) along the spinning 6-barrel cluster & cooling clamp discs: fiery AgX muzzle jet + glowing copper tracers streak from 12 o'clock, brass cascades down, 5 resting barrels cool orange → gunmetal blue | `shot_5=620`, `bgm_silence_start=716` |
| `B4_SUNSET_HERO` | `731..960` | `12.18–16.00` | Dramatic slow-mo crane pull-back (`44→29 mm, f/6.0→5.6`) revealing the full M134 silhouette firing nonstop in the sunset helicopter doorway with `"GOYAL S MO • M134"` engraved on the housing plate | `bgm_resume=736`, `burst_finale=740` |

---

## 3. Canonical World Coordinates & Real Assets (`src/cc0_assets.py`)
- **Axis & Convention:** Bore points `+X` along `(X, 0, 0)`, Up `+Z`, Camera side `-Y`; rotor angle `theta` around `+X` maps `Y = R * cos(theta), Z = R * sin(theta)` so `+90°` = 12 o'clock firing (`Z = +0.038m`), `-90°` = 6 o'clock feed (`Z = -0.038m`), `180°` = 3 o'clock camera-side extraction (`Y = -0.038m`).
- **Geometry Envelope:** Electric drive motor & gearbox `X = -0.28..-0.14` (`R = 0.054m`) → Sapphire rotary breech housing & helical cam track `X = -0.14..+0.08` (`R = 0.068m`, bolt stroke `-0.108..+0.052m`) → 6 fluted barrels at `R_BARREL = 0.038m`, `X = +0.08..+0.64` (`L = 0.56m`) with 2 perforated rotary cooling clamp discs at `X = +0.34, +0.60`.
- **Verified Assets:**
  - **Cartridges (`.blend`):** Blendkit `833be23b-62ea-4ebb-8659-e3a642166907` (real sculpted brass cartridges for feed, chambering, and cascading ejection).
  - **Hero M134 Cannon:** Precision CNC-machined high-poly assembly (`hero_minigun.py`, `>= 24×48` smooth rings, beveled cooling clamp discs, fluted barrels, helical steel cam groove, sapphire housing).
  - **32-bit HDRI & 2K PBR:** Poly Haven `industrial_sunset_02` (`.exr`), `metal_plate` (weathered gunmetal/steel), `concrete_floor_worn_001` (helicopter deck/tactical floor detail).
- **QA Hero Frames:** `(22, 110, 260, 360, 500, 625, 760, 905)`.
