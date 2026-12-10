# PRODUCTION CONTRACT — `sniper-rifling-spin` (Episode #3, Native 4K One-Take)

- **Episode Slug:** `sniper-rifling-spin`
- **Title:** How a Sniper Bullet Spins at 150,000 RPM (Crystal-Sapphire Rifling & Alpine Gyro-Flight)
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `960` frames (`16.00 s`), **ZERO hard cuts** (`HARD_CUT_PRE_FRAMES = ()`)
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / CPU), scene-referred `AgX - Punchy` linear compositor (`Fog Glow` halation, 6-blade bokeh, zero closeup CA, `use_motion_blur = True`).
- **SSOT:** `src/sniper_contract.py` (pure Python, zero `bpy`, shared across 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — High-Altitude Alpine Sunlight** driven by real 32-bit `.exr` HDRI `alps_field` (Poly Haven sunlit alpine sky & snow-capped peaks) paired with crisp `0.8°` alpine sun shadows, sculpted alpine granite ridge textured with true-scale 2K PBR `aerial_rocks_04`, weathered gunmetal PBR `metal_plate`, and deep-amber internal combustion practicals (`2200–2800K`) — **ZERO muddy grey cloud/haze volumes**.
2. **Hero Signature Money-Shot:** Real **Blendkit M40 Sniper Rifle** (`f74a2209-1c8a-477f-9db8-67e1258f993d`, `1.15m` along `+X`) perched on a sunlit alpine granite ridge with its `0.70m` barrel rendered as a **precision crystal-sapphire refractive tube** (`X = -0.14..+0.56`, `R_bore = 0.0065m`) revealing **6 luminous helical rifling lands twisting `2.5` full turns** carving spiral grooves straight into a gleaming **`.50 BMG` copper bullet** (`833be23b-62ea-4ebb-8659-e3a642166907`) as deep-amber turbulent gas blasts it to `150,000 RPM`, bursting through twin side-port muzzle brake gas jets into shimmering helical alpine slipstream ribbons.
3. **Narrative Angle & Direct Word-1 Hook (`~54 words`, `~3.4 wps`, `AUDIO_VERSION = "v1_sniper_rifling_16s"`):**
   - `B1 (0.10–3.85s)`: *"Without spin, a sniper bullet would tumble end-over-end and miss completely."*
   - `B2 (3.95–7.95s)`: *"Inside the barrel, razor-sharp spiral grooves called rifling bite straight into the soft copper jacket."*
   - `B3 (8.10–12.10s)`: *"As superheated gas blasts it forward, those grooves twist the bullet to one hundred fifty thousand RPM."*
   - `B4 (12.45–15.85s)`: *"That gyroscopic spin locks the tip dead-straight—cutting cleanly through wind for miles."*
4. **Orchestral & Sonic Palette (`FluidSynth` + Real CC0 Foley):**
   - **Score (`gen_bgm.py`):** High-altitude tension strings (Contrabass + Cello ostinato + Tremolo Violins) swelling with heroic French Horns & Alpine Brass + Timpani; exact **`333 ms` true digital BGM silence (`0.00000`)** across `f = 664..684` (`bgm_silence_start..bgm_resume`) right before the muzzle-brake eruption swell.
   - **Foley (`gen_sfx.py`):** Crisp steel firing-pin click (`f = 32`), deep chamber ignition thump (`f = 38`), metallic helical copper-bite scrape (`f = 235`), rising turbine-like gyroscopic whine (`f = 520`), twin-port supersonic muzzle-brake crack (`f = 680`), and crisp alpine wind-slice whoosh (`f = 780`).
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; physics shown via crystal-sapphire barrel wall, 6 glowing helical rifling lands, zero-slip coupled bullet twist (`2.5` turns / `0.70m`), AgX-calibrated molten amber-gold gas (`(1.0, 0.36, 0.008) -> (1.0, 0.68, 0.035)`), twin muzzle-brake side jets, and translucent helical slipstream ribbons. In-world 3D channel engraving **`"GOYAL S MO • .50"`** machined onto the rifle receiver / barrel collar (`X ≈ -0.155`, ZERO 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–4` word single-line chunks (`max_chars = 24`), `DejaVuSans-Bold.ttf`, `62 px`, `#FFFFFF` + `4 px` `#000000` outline + `2 px` shadow, locked at `NDC Y = -0.562` (`margin_v = 390`).

---

## 2. Canonical World Coordinates & Verified Blendkit Asset Bounds

| Component / Zone | World X Range (m) | Key Dimensions & Physics |
|---|---|---|
| **M40 Sniper Rifle (Overall)** | `-0.530 .. +0.620` (`1.150m`) | Aligned along `+X`, bore axis `Y = 0, Z = 0`; Blendkit `f74a2209-1c8a-477f-9db8-67e1258f993d` (`main`: 5,429 verts, `bullet`: 680 verts; native Y-axis `1.1474m`, X `0.0586m`, Z `0.2340m`) |
| **Breech / Bolt & Primer** | `-0.260 .. -0.140` | Chamber center `X = -0.180`, `.50` primer at `X = -0.248`, firing pin travel `+8mm` (`f = 20..32`), `"GOYAL S MO • .50"` engraving at `(-0.155, -0.021, -0.006)` |
| **`.50 BMG` Cartridge & Bullet** | Chamber `-0.180` → Flight `+1.350` | Blendkit `833be23b-62ea-4ebb-8659-e3a642166907` (native Z-axis `0.1378m`: `Bullet` 704 verts `r = 0.0065m, len = 0.0404m`; `Casing` 832 verts `r = 0.0107m, len = 0.1005m`) |
| **Crystal-Sapphire Rifled Barrel** | `-0.140 .. +0.560` (`0.700m`) | Inner bore `R = 0.0065m`, outer `R = 0.0175m`, `6` helical rifling lands twisting `2.5` full turns (`22.44 rad/m`, zero-slip kinematic lock to bullet spin; represents real `.50 BMG` `~900–950 m/s` → `150,000 RPM`) |
| **Machined Muzzle Brake** | `+0.560 .. +0.620` (`0.060m`) | Dual-chamber side-port brake venting twin high-pressure amber gas jets (`muzzle_jet_scale(f)` peaking at `f = 685..686`) |
| **Alpine Free-Flight Zone** | `+0.620 .. +1.350` (`0.730m`) | Constant-velocity C1-matched supersonic cruise with shimmering helical gyroscopic slipstream ribbons (`slipstream_alpha(f)`) |

---

## 3. Continuous 4-Beat Alpine One-Take Choreography (`1..960` @ `60 fps`)

| Beat / Subshot | Frames | Time (s) | Unique Alpine One-Take Camera & Visual Action | Synced Events (`EV`) |
|---|---:|---:|---|---|
| `B1_IGNITE` (`1_ridge_ignition`) | `1..220` | `0.00–3.67` | High-left alpine ridge crane (`32mm, f/5.6, roll +5.5°`) overlooking M40 on sunlit granite peaks → smooth dive into breech & `"GOYAL S MO • .50"` receiver (`42mm, f/5.9`): pin strikes primer, deep-amber propellant ignites and drives copper bullet into barrel throat | `pin_strike = 32`, `shot_fire = 38` |
| `B2_RIFLING_BITE` (`2_sapphire_rifling`) | `221..480` | `3.68–8.00` | Low-slung Dutch-tilted macro dive (`44mm, f/6.6–6.8, roll -9.5°`) gliding right along the crystal-sapphire barrel as 6 luminous spiral lands bite into the soft copper jacket and initiate zero-slip rotation | `rifling_bite = 235` |
| `B3_SPIN_EXIT` (`3_spin_muzzle_exit`) | `481..730` | `8.02–12.17` | Bullet accelerates down helical sapphire bore (`0 → 150,000 RPM` spin lock) trailing turbulent amber gas → camera cranes slightly higher & wider (`41.5mm, f/6.2`) as bullet erupts cleanly out of machined muzzle brake with twin side-port gas jets | `spin_peak = 520`, `bgm_silence_start = 664`, `muzzle_exit = 680`, `bgm_resume = 684` |
| `B4_ALPINE_FLIGHT` (`4_alpine_gyro_flight`) | `731..960` | `12.18–16.00` | Airborne front-3/4 chase track (`45→44mm, f/6.0→5.8, roll -3.5°→+4.0°`) gliding alongside the dead-straight spinning `.50` copper bullet slicing crisp alpine air with shimmering helical slipstream ribbons | `flight_cruise = 780` |

---

## 4. Verification & Hero QA Milestones
- **QA Hero Frames (`QA_HERO_FRAMES`):** `(18, 52, 245, 380, 525, 685, 795, 910)` spanning ridge establish, chamber ignition, rifling throat bite, mid-barrel spiral carve, peak spin surge, muzzle-brake twin-jet eruption, early alpine slipstream cruise, and late triumphant gyro-flight.
- **Framing & Optical Guarantees:** 100% of frames `1..960` maintain `cam_y < 0` (180° axis lock), `fstop` in `5.6..6.8`, `|NDC X| <= 0.86`, `-0.52 <= NDC Y <= +0.72` (clear of `-0.562` subtitle band), and continuous Catmull-Rom motion with zero hard cuts.
