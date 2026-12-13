# PRODUCTION CONTRACT — `how-parachute-opens-works` (S2-26, V19 Native 4K)

- **Episode Slug:** `how-parachute-opens-works`
- **Title:** How a Parachute Opens Without Ripping Apart
- **Format:** Native 4K (`2160×3840`, 9:16 vertical), `60 fps`, `1740` frames (`29.00 s`)
- **Audio Version:** `v1_parachute_slider_29s`
- **Engine:** Blender `5.3.0` Cycles (`OPTIX` GPU / Warm SageMaker QA), scene-referred `AgX - Punchy` linear compositor (`Fog Glow`, 6-blade bokeh, `use_motion_blur = True`).
- **SSOT:** [`src/parachute_contract.py`](src/parachute_contract.py) (pure Python, zero `bpy`, shared by 3D, audio, subtitles, and framing QA).

---

## 1. Zero-Clone Creative DNA
1. **Lighting Mode:** **Mode C — High-Altitude Blue Sky Drop Zone (`10,000 ft / 3,048 m`)** (`kloofendal_48d_partly_cloudy_puresky` 4K `.exr` HDRI + crisp `0.8°` high-altitude sun above sunlit cumulus cloud deck at `Z = -45 m` and sculpted `128×128` sunlit patchwork farmland at `Z = -180 m`, ZERO grey volume haze blobs). All cutaway stress overlays & macro slider reveals occur **in-place inside the same sunlit high-altitude sky** — ZERO void teleports!
2. **Hero Signature Money-Shot:** True-scale **9-Cell Rectangular Ram-Air Parachute Rig (`7.40 m × 2.65 m` high-visibility navy/amber-orange/white ripstop nylon canopy + harness container pack & canopy stabilizer rib patch woven `"AIRBORNE // GOYAL S MO"`)** revealing the unsung hero of skydive physics — the **rectangular cloth slider**:
   - **Beat 1 — `120 mph` Freefall Ripcord Pull, Pilot Chute & Main Bag Extraction:** Belly-to-earth skydiver plummets at `120 mph` (`53.64 m/s`) pulling the steel ripcord (`f=150`); curved steel pin pops free (`f=296`) releasing a `0.72 m` spring-loaded pilot chute into the roaring airflow (`f=357`), yanking the folded nylon deployment bag off the harness pack (`f=439`) as four suspension-line groups pay out tautly.
   - **Beat 2 — Lethal `20-G` Opening Shock Cutaway & The Cloth Slider Secret:** In-place stress cutaway along taut lines & harness risers demonstrates why instant inflation at `120 mph` spikes deceleration past **`20 Gs`** (`f=651`), ripping fabric or bone (`f=717`); camera locks macro onto the **`0.68 × 0.52 m` rectangular ripstop cloth slider** (`f=915`) threaded over all 4 suspension-line groups via 4 machined stainless-steel corner grommets.
   - **Beat 3 — Aerodynamic Brake & Center-Out Cell Inflation:** Rushing upward wind pins the cloth slider high (`Z = 3.45 m`, `f=1048`), reefing the lines tight so air fills all 9 rectangular ram-air cells gradually from the center cell outward (`f=1121`) -> **exact `300 ms` (`18f`) `0.00000` digital BGM silence (`f=1203..1221`, `20.050..20.350 s`)** -> outward canopy inflation pressure overcomes wind drag (`f=1222`), pushing the slider smoothly down all `3.2 m` of suspension lines (`f=1313`) toward the risers like a 3-second aerodynamic brake!
   - **Beat 4 — Gentle `4-G` Sunlit Glide Payoff:** Wide sunlit sky sweep as the full 9-cell ram-air wing blooms completely overhead (`f=1470`), pitching the skydiver smoothly upright (`0° → +82°`, `f=1539`) into a peaceful `4-G` glide above the sunlit cloud deck & patchwork farmland horizon.
3. **Exact Director-Approved Verbatim Script (`88 words`, `29.00 s`, ZERO meta-intros, `en-US-BrianNeural`, uniform `rate = +4%`, `atempo = 1.000`):**
   - **B1 (`0.06–9.32 s`):** *"Falling at one hundred twenty miles per hour, you pull the ripcord. A tiny spring pilot chute pops straight into the roaring wind. Its drag yanks the folded main canopy off your back."*
   - **B2 (`9.48–16.58 s`):** *"Snapping open now hits with twenty G-forces, ripping fabric or bone. Instead, a small cloth square called a slider hugs the lines tight."*
   - **B3 (`16.76–23.54 s`):** *"Upward wind pins it high, letting air fill each cell slowly. As you slow, outward pressure pushes the slider down the lines."*
   - **B4 (`23.74–26.84 s` + `2.16 s` serene sunlit glide payoff):** *"The full canopy blooms wide, leaving a gentle four-G glide."*
4. **Orchestral & Real-Foley Sonic Palette:** Original **D-Major / B-Minor Soaring High-Altitude Aerial Orchestral** FluidSynth score (`FluidR3_GM.sf2`, cached to `audio/samples/bgm_parachute.ogg`) featuring Contrabass, driving Cello freefall ostinato, Celeste/Harp aerodynamic shimmer, Tremolo Strings (`20-G` danger), Full String Ensemble, French Horns, Brass, Choir Aahs majestic canopy bloom, Timpani, and Taiko with **exact `300 ms` `0.00000` digital BGM silence (`f=1203..1221`, `20.050..20.350 s`)** right before slider descent; layered real CC0/PD Foley (`cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_gunshot_a/b/c.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`) synced `±0f` to `EV`.
5. **Diegetic Storytelling & Channel Branding:** ZERO floating 3D text plaques; aerodynamics shown purely via upward airflow ribbons, `20-G` crimson tension pulses on lines, golden slider-grommet highlight pulse, and progressive 9-cell inflation. Official channel mark **`"AIRBORNE // GOYAL S MO"`** physically woven onto both the ballistic nylon harness pack flap (`BRAND_PACK_OFFSET = (0.0, -0.145, 0.245)`) and center canopy upper leading-edge panel (`BRAND_CANOPY_RIB_OFFSET = (0.0, -1.14, 4.72)`, zero 2D overlay).
6. **Pixel-Locked Subtitles:** Natural sentence case, `1–3` word single-line chunks, `DejaVuSans-Bold.ttf`, `font_size = 62`, `margin_v = 390`, `#FFFFFF` fill + `4 px` `#000000` outline + `2 px` shadow, locked at `Y = 1470–1540 px` (`NDC Y = -0.562`), dropping `> 2.1 s` early on the serene glide finale.

---

## 2. 4-Beat Cinematic Architecture (`1..1740` @ `60 fps`, `29.00 s`)

| Beat | Frames | Time (s) | Camera & Mechanical Action | Key Events (`EV`) |
|---|---:|---:|---|---|
| `B1_FREEFALL_PILOT_CHUTE` | `1..564` | `0.00–9.40` | Mode C High-Altitude Sky (`36→38→30 mm`): `1A (1..200)` macro Mute Test on skydiver pulling ripcord beside `"AIRBORNE // GOYAL S MO"` woven pack; `1B (201..564)` curved pin pops (`f=296`), spring pilot chute catches `120 mph` wind (`f=357`) and yanks folded main bag off pack (`f=439`) | `ripcord_pull=150`, `curved_pin_pop=296`, `pilot_chute_catch=357`, `main_bag_yank=439` |
| `B2_TWENTY_G_AND_SLIDER_SECRET` | `565..1000` | `9.42–16.67` | `20-G` Cutaway & Slider Macro (`30→31→72 mm`): `2A (565..798)` in-place stress cutaway shows lethal `20-G` snap (`f=651`, `f=717`); `2B (799..1000)` tight macro locks onto rectangular nylon slider (`f=915`) & 4 steel corner grommets hugging the 4 line groups | `twenty_g_shock_warn=651`, `fabric_rip_snap=717`, `slider_macro_lock=915` |
| `B3_AERODYNAMIC_BRAKE_DESCENT` | `1001..1418` | `16.68–23.63` | Aerodynamic Brake & Slider Descent (`34→32→29 mm`): `3A (1001..1220)` upward wind pins slider high (`f=1048`) while 9 ram-air cells fill slowly center-outward (`f=1121`) -> **exact `300 ms` `0.00000` BGM silence (`f=1203..1221`)**; `3B (1221..1418)` outward pressure pushes slider smoothly down all 4 line groups (`f=1222`, `f=1313`) | `wind_pins_slider=1048`, `cells_fill_slowly=1121`, `bgm_silence_start=1203`, `bgm_resume=1221`, `slider_descent_start=1222`, `slider_slides_down=1313` |
| `B4_GENTLE_4G_GLIDE_PAYOFF` | `1419..1740` | `23.65–29.00` | **Hero Sunlit Glide Payoff (`28→27 mm`)**: `4A (1419..1560)` full 9-cell ram-air canopy blooms wide overhead (`f=1470`) showing `"AIRBORNE // GOYAL S MO"` upper panel patch; `4B (1561..1740)` skydiver pitches upright (`f=1539`) into a peaceful `4-G` glide above sunlit clouds & farmland | `canopy_bloom_wide=1470`, `gentle_glide_settle=1539` |

---

## 3. Canonical World Coordinates & Verified Parachute Aerodynamics
- **Skydiver-Relative High-Altitude Frame:** Skydiver harness center `SKYDIVER_POS = (0.0, 0.0, 0.0)`, pack container `(0.0, 0.0, 0.24)`, sunlit cumulus cloud deck `CLOUD_DECK_Z = -45.0 m`, sculpted patchwork farmland `FARMLAND_Z = -180.0 m`; camera strictly on `-Y` looking `+Y` (180° axis).
- **9-Cell Ram-Air Wing & Cloth Slider:** Span `7.40 m`, chord `2.65 m`, `LINE_LENGTH_M = 3.80 m` (4 Dyneema/Spectra line groups), canopy base `Z = 4.35 m`, spring pilot chute diameter `0.72 m`, rectangular ripstop nylon slider `0.68 × 0.52 × 0.012 m` sliding smoothly from `SLIDER_TOP_Z = 3.45 m` down to `SLIDER_BOTTOM_Z = 0.58 m` above harness risers (`RISER_TOP_Z = 0.56 m`).
- **Verified Deceleration Physics:** `120 mph` (`53.64 m/s`) terminal velocity; unreefed instant snap spikes to `15–20+ Gs`; slider-reefed gradual `~3 s` center-out inflation reduces peak opening deceleration to a smooth **`3–5 G` (`4-G`)** upright glide.

---

## 4. Verified Asset Targets & QA Hero Frames
- **32-bit `.exr` HDRI:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (4K brilliant sunlit blue sky & cumulus clouds).
- **2K Box-Projected PBR Materials:** `fabric_pattern_07` (ripstop nylon canopy & cloth slider), `fabric_pattern_05` (ballistic nylon harness container & webbing), `Metal038` / `Metal049A` (stainless ripcord, curved pin, 4 corner grommets, 3-ring release hardware), `aerial_rocks_04` (distant sunlit farmland/terrain relief).
- **Audio Samples (`audio/samples/`):** `bgm_parachute.ogg`, `cc0_howling_wind.wav`, `cc0_glass_tap.wav`, `cc0_sub_braam.wav`, `pd_explosion_blast.wav`, `pd_explosion_heavy.wav`, `pd_gunshot_a.wav`, `pd_gunshot_b.wav`, `pd_gunshot_c.wav`.
- **QA Hero Frames (`8`):** `(96, 366, 666, 924, 1134, 1344, 1488, 1656)`.
