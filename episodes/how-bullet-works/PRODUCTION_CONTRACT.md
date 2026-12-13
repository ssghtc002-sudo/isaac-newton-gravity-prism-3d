# PRODUCTION CONTRACT — `how-bullet-works` (Episode #02, Native 4K One-Take)

- **Episode Slug:** `how-bullet-works`
- **Title:** How a Bullet Works (9mm Brass Headstamp, Primer Anvil Spark, 35,000 PSI Seal & 80,000 RPM Rifling)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1560` frames (`26.00 s`), **ZERO hard cuts** (`HARD_CUT_PRE_FRAMES = ()`)
- **Audio Version:** `v1_bullet_works_26s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow` halation, 6-blade bokeh, zero closeup CA, `use_motion_blur = True`).
- **SSOT:** [`src/bullet_contract.py`](src/bullet_contract.py) (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode A — Dark Teal Gunsmith Cyclorama** (`linear (0.016, 0.210, 0.286)` matte dark-teal studio sweep with crisp warm-tungsten rim contrast and real 32-bit `.exr` HDRI `studio_small_09` IBL gated via `LightPath.Is Camera Ray`) contrasting richly against warm brushed cartridge brass, gleaming gilding-metal copper, oiled blued steel, and molten amber-gold `35,000 PSI` internal combustion (`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`).
2. **Hero Signature Money-Shot:** Precision CNC cutaway of a **`9×19mm Parabellum` cartridge** seated inside a **machined blued-steel chamber & cutaway rifled barrel** (`HERO_SCALE = 10.0`, `1 mm` physical = `0.010 m` macro studio world). The camera opens on the gleaming brass headstamp engraved **`"GOYAL S MO 9MM"`**, tracks the hardened-steel firing pin slamming into the soft Boxer primer cup to pinch the impact-sensitive pellet against the tripod brass anvil, dives through the `2.0 mm` flash-hole flame jet into hundreds of packed nitrocellulose smokeless powder flakes erupting into blistering `35,000 PSI` gas, watches the **brass case elastically swell outward into a gas-tight obturation seal** against the steel chamber wall, and rides beside the copper-jacketed FMJ bullet as **6 razor-sharp helical rifling lands** carve into the jacket, spinning it to **`80,000 RPM`** before bursting clean from the muzzle crown.
3. **Direct Word-1 Mechanism Script (`79 words`, `26.00 s`, `rate = +12%`, `atempo = 1.000`, ZERO meta-intros):**
   - `B1 (0.08–7.54 s)`: *"When a firing pin hits a cartridge, it crushes the soft primer. Inside, a tiny explosive pellet gets pinched against a metal anvil, sparking instantly."*
   - `B2 (7.72–14.35 s)`: *"Flame shoots through a flash hole into packed smokeless powder. That powder burns rapidly into blistering gas, swelling the brass case outward."*
   - `B3 (14.54–21.63 s)`: *"The tight seal blocks thirty-five thousand PSI from leaking backward. Trapped pressure shoves the copper-jacketed bullet into spiral barrel grooves."*
   - `B4 (21.86–25.33 s)`: *"Those grooves bite deep, spinning it eighty thousand RPM to fly straight."* *(+ `0.67 s` clean supersonic flight & orchestral decay outro)*
4. **Orchestral & Real-Foley Sonic Palette (`FluidSynth` + Curated CC0/PD WAVs):**
   - **Score (`gen_bgm.py`):** D-minor horological chamber-orchestra tension (pizzicato cellos/basses, crisp marimba/celesta micro-ticks, brooding French horns, accelerating bowed tremolo strings, low brass & taiko pressure pulse) → **EXACT `300 ms` true digital BGM silence (`0.00000`)** across `f = 1468..1486` (`24.467..24.767 s`) → radiant D-major full-orchestra brass & choir muzzle payoff. Cached portably as `audio/samples/bgm_how_bullet_works.ogg`.
   - **Foley (`gen_sfx.py`):** Hardened steel firing-pin sear click (`f = 59`), soft brass primer cup crush (`f = 114`), explosive pellet pinch & sharp anvil spark snap (`f = 412`), pressurized `2.0 mm` flash-hole flame whoosh (`f = 484`), roaring `35,000 PSI` smokeless combustion (`f = 604, 674, 988`), high-tension metallic brass-case expansion creak locking into gas-tight chamber seal (`f = 788, 904`), copper-on-steel helical rifling bite & `80,000 RPM` turbine whine (`f = 1348, 1418`), and supersonic `9mm` muzzle crack & air-slice tail (`f = 1485, 1500`).
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques and ZERO 2D watermark overlays. Channel branding is machined physically into the hero brass cartridge base headstamp **`"GOYAL S MO 9MM"`** (`X = -0.1915 m`, visible in Beat 1 opening macro) plus a secondary subtle engraving on the steel chamber collar (`"GOYAL S MO • 9MM"`).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks (`max_chars = 22`), `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390` (`Y = 1470–1540 px`, `NDC Y = -0.562`), `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, zero boxes.

---

## 2. Canonical Macro World Coordinates (`HERO_SCALE = 10.0`: `1 mm` = `0.010 m`)

| Component / Zone | Real 9×19mm Spec | World X Range (m) | Key Dimensions & Physics |
|---|---|---|---|
| **Firing Pin Striker** | `2.2 mm` dia, `+0.75 mm` strike | `-0.2650 .. -0.1840` | Cocked `-0.265`, strikes primer cup at `f = 59`, crushes inward `+0.0075 m` (`f = 59..114`) |
| **Brass Headstamp** | `9.96 mm` rim OD | `-0.1915` (rear face) | Recessed machined circular stamp **`"GOYAL S MO 9MM"`** around Boxer primer pocket |
| **Boxer Primer Assembly** | `4.45 mm` dia × `3.05 mm` | `-0.1915 .. -0.1610` | Soft primer cup, explosive lead-styphnate pellet (`-0.180..-0.171`), 3-leg brass anvil (`-0.171..-0.161`) |
| **Flash Hole Port** | `2.00 mm` dia × `1.50 mm` | `-0.1610 .. -0.1460` | Machined brass vent jetting white-amber flame directly into powder chamber (`f = 484..604`) |
| **Brass Case & Powder** | `19.15 mm` case, `35,000 PSI` | `-0.1915 .. 0.0000` | `R = 0.0498 m`, solid `0.0040 m` CNC cutaway wall; radially swells `+0.0038 m` (`f = 788..904`) to seal steel chamber (`R = 0.0536 m`) |
| **Copper-Jacketed Bullet** | `9.02 mm` dia, `15.2 mm` len | `-0.0466` → `+1.5500` | Seated base `-0.0466`, nose `+0.1054`; breaks crimp at `f = 1142`, enters barrel throat `+0.020` at `f = 1274` |
| **Cutaway Rifled Barrel** | `6` lands, `1:10"` (`80k RPM`) | `+0.0200 .. +0.9200` | `0.900 m` scaled cutaway blued-steel bore (`R = 0.0451 m`), `6` helical lands twisting `2.0` turns (zero-slip lock) |
| **Muzzle Crown & Flight** | `~360 m/s` (`80,000 RPM`) | `+0.9200 .. +1.5500` | Erupts cleanly at `f = 1485` with amber crown flash, Mach shock cone & dead-straight gyro flight |

---

## 3. Continuous 4-Beat Gunsmith One-Take Choreography (`1..1560` @ `60 fps`)

| Beat | Frames | Time (s) | Camera & Physical Mechanism | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_PRIMER_IGNITION` | `1..460` | `0.00–7.67` | Macro 3/4 headstamp establish (`GOYAL S MO 9MM`) → steel firing pin slams soft primer cup → smooth macro push into cutaway primer pocket as explosive pellet pinches against brass anvil & sparks | `pin_cock=24`, `pin_strike=59`, `primer_crush=114`, `pellet_pinch=322`, `primer_spark=412` |
| `B2_POWDER_COMBUSTION` | `461..868` | `7.68–14.47` | Dive through `2.0 mm` flash-hole flame jet into packed smokeless powder flakes → rapid deflagration into blistering amber-gold gas → camera pulls slightly wider as brass case walls visibly swell outward | `flash_jet=484`, `powder_ignite=604`, `gas_roar=674`, `brass_swell=788` |
| `B3_PRESSURE_SEAL` | `869..1308` | `14.48–21.80` | Low-angle chamber cutaway macro showing brass obturation seal locking tight against steel chamber wall blocking `35,000 PSI` backward leak → tracks forward as trapped gas shoves copper bullet into rifling throat | `seal_lock=904`, `pressure_peak=988`, `bullet_shove=1142`, `rifling_enter=1274` |
| `B4_RIFLING_EXIT` | `1309..1560` | `21.82–26.00` | Dynamic Dutch-tilted track down cutaway rifled barrel as 6 helical lands bite deep into copper jacket (`0 → 80,000 RPM`) → `300 ms` silence (`1468..1486`) → muzzle crown eruption (`1485`) & straight gyro flight | `rifling_bite=1348`, `spin_80k=1418`, `bgm_silence_start=1468`, `muzzle_exit=1485`, `bgm_resume=1486`, `flight_cruise=1500` |

---

## 4. Verification & Hero QA Milestones
- **QA Hero Frames (`8`):** `(28, 120, 420, 620, 916, 1185, 1380, 1492)` spanning headstamp + pin approach, primer crush, anvil spark, smokeless powder eruption, 35,000 PSI brass seal lock, bullet crimp release, 80,000 RPM helical rifling carve, and muzzle-crown eruption/flight.
- **Audio & Subtitle QA Targets:** `-14.0 ± 0.15 LUFS`, true peak `<= -1.5 dBFS`, exact `300 ms` (`0.00000`) BGM silence (`f = 1468..1486`), `rate = +12%`, `atempo = 1.000`, `±1f` `EV` sync, and `0.25 s` live `ffmpeg` subtitle burn-in verification.
