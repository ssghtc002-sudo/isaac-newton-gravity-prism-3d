# Reference 01 — Hollywood Ballistic Gunfire, Bullet-Time DSP, Material Impacts & Room Tails (100% Real CC0 Foley)

Audited against `src/studio_sfx_engine.py`, `src/studio_v4_audio_punch.py`, `assets/sfx_library/`, and `S3-12..S3-21` `audio/gen_sfx.py`. **ZERO `np.sin()` / `np.cos()` / `randn` primary Foley synthesis — every sound is built from real CC0 WAV recordings.**

---

## 1. Exact V4 Audio Bugs to Eliminate Immediately

1. **Uncompensated WAV Onset Drift (`load_foley()`)**: `load_foley()` never trims leading silence — `fabric_whip_flapping` hits **`+292ms` late**, `metal_scrape_slide` **`+321ms` late**, `cinema_riser_tension` **`+1043ms` late** (so `dur=2.0s` cuts off BEFORE its `2.40s` climax peak!), `gun_click_sear` (`+18ms`), `gunshot_rifle` (`+15ms`), `punch_hit_heavy` (`+12ms`), `brass_casing_drop` (`+8ms`).
   - **Mandatory Fix**: Auto-trim all percussive WAVs at `|x| > -28 dBFS` keeping a clean `1.5ms` pre-ramp, and slice `cinema_sub_drop` strictly across its peak window `0.20..0.48s` (`cinema_riser_tension` from `0.95s` so its `2.40s` peak lands `15ms` before climax silence!).
2. **Thin Cap-Gun Shots & Broken Sub Punch**: `gunshot_9mm_crack_0ms` is `50.8%` treble / `0.1%` sub; `_sub_chest_weight` decays `cinema_sub_drop` (peaking at `254ms`) with `exp(-t/0.115)` killing the sub before it even peaks; `cannon_boom` (peak `533ms`) was sliced to `0.24s`.
3. **Cookie-Cutter Guns & Wrong Casing Surfaces**: Identical `rate=1.00/1.02` shots across all episodes; `gun_click_sear` at `0.000s` firing AFTER the `0.002s` blast; identical bright steel brass bounces on plush bedroom carpet & poker felt!
4. **Double Reverb, Comb Ringing & Silence Leaks**: Per-clip `_apply_room_reverb` stacked onto stem-wide `apply_room_acoustic_reverb` (with 0 Schroeder allpass diffusers) washes X-rays, adds metallic comb flutter, and leaks tails back into `0.00000` climax silence; `_write_sfx_wav` double-saturates (`tanh*1.15`) before mastering; `layer_climax_ending_foley` duplicates cues already in `gen_sfx.py`.

---

## 2. The 4-Layer Hollywood Gunfire Stack & Surface-Matched Brass Bounces

Always randomize playback `rate ±3–5%` + subtle micro-EQ between consecutive shots so no two rounds sound cloned:

| Layer | Exact Offset | Real CC0 Source & DSP | Pan / Bus |
|---|---|---|---|
| **L1 Transient Crack** | **`0 ms`** | `gunshot_9mm_crack_0ms` (9mm) / `gunshot_rifle` (5.56) / `gunshot_deagle_50ae_0ms` (.50AE): HPF `1.6kHz`, `+3.5dB @ 3.2kHz`, split-band transient punch (`+6dB` first `12ms` / `-3dB` sustain) + parallel `tanh(1.8x)` saturation (`30%` wet) | `pan=0.0` (dry + room send) |
| **L2 Mid-Low Body** | **`+2..4 ms`** | Trimmed `punch_hit_heavy` + `gunshot_heavy` (`BP 95–480Hz`, `+2.5dB @ 200Hz`, `dur=160ms`) — kills thin cap-gun sound! | `pan=0.0` (dry + room send) |
| **L3 Chest Sub-Weight** | **`+4..8 ms`** | Peak-sliced `cinema_sub_drop` (`0.20..0.48s`, `HPF 32Hz / LPF 85Hz`; 9mm `rate=1.0` ~52Hz, 5.56/.50 `rate=0.86` ~44Hz), `3ms` atk / `105ms` exp decay, `-3dB` vs L1 | **Mono `pan=0.0`, 0% room reverb!** |
| **L4 Mechanics & Tail** | `-14ms` / `+42ms` | Trimmed `gun_click_sear` at `-14ms` (Shot 2 ONLY — omit on Frame-1 `0.000s` cold open!) + `gun_cock_slide` at `+42ms` (`HPF 650Hz`, `pan ±0.18`) + single room-bus tail send (`pre-delay 4–35ms`) | `±0.18` + room bus |

### Surface-Matched Brass Casing Bounces (Trimmed `brass_casing_drop`, Decaying Bounce Train)
- **Bedroom Carpet (`S3-12`, `S3-16`)**: `LPF 1.8kHz`, 1 damped drop + soft `fabric_whip_flapping` (`BP 120–600Hz`), 1 faint bounce `@+90ms (-12dB)`.
- **Poker Felt (`S3-20`)**: `LPF 1.4kHz`, 2 muted taps (`0ms`, `+85ms`).
- **Wood / Loft / Workshop (`S3-13`, `S3-14`, `S3-15`, `S3-21`)**: `HPF 1.2kHz`, 4 decaying bounces (`0, +135ms [-4dB, +3% rate], +225ms [-9dB], +290ms [-15dB]`) + `wood_creak_snap` body tap (`BP 250–900Hz, -10dB`).
- **Steel Bank Vault (`S3-19`)**: `HPF 2.2kHz, +3dB @ 6.5kHz`, 5 bright ringing bounces (`0, 115, 200, 265, 315ms`).
- **Dirt Range / Patio (`S3-17`, `S3-18`)**: Dirt = `LPF 2.4kHz` + `debris_fall_dirt` (2 bounces); Patio stone = `HPF 1.6kHz` (4 crisp bounces).

---

## 3. Ten-Material Destruction Layering Matrix (`0ms` Transient | `+4..12ms` Shear | `+2..8ms` Sub | `+20..70ms` Debris)

| Target | L1 Transient (`0ms`) | L2 Body / Shear (`+4..12ms`) | L3 Sub (`+2..8ms`) | L4 Material Debris (`+20..70ms`) |
|---|---|---|---|---|
| **Pillows (`S3-12`)** | `paper_shred_pop_0ms` (`BP 1.2–6k`) | Trimmed `fabric_whip_flapping` (`BP 180–2.4k`) | `48Hz` damped sub (`-6dB`) | `parachute_canopy_snap` (`+14ms` feather puff) |
| **Laptops (`S3-13`)** | `glass_crack_impact` (`HPF 1.5k` LCD) | `car_crash_crunch` + `metal_clank_heavy` | `46Hz` sub | `electric_spark_zap` + `gas_hiss_pressurized` (`+18ms`, `HPF 2k`) |
| **Phone Books (`S3-14`)** | `paper_shred_pop_0ms` (spine) | `paper_card_rip_0ms` (`BP 400–5.5k` pulp) | `punch_hit_heavy` (`LP 450`) + `44Hz` | `paper_riffle_flip_0ms` (`+28ms` confetti flutter) |
| **Bowling Ball (`S3-15`)** | 9mm: `glass_crack_impact`; 5.56: `explosion_crack_c4` | 9mm: `concrete_crush` (`BP 220–3.2k`); 5.56: `glass_shatter_heavy` + `concrete_crush` | `46Hz` (9mm) / `42Hz` (5.56) | `debris_fall_dirt` (`+45ms` urethane spall) |
| **Mattresses (`S3-16`)** | Trimmed `fabric_whip_flapping` (quilt) | `spring_release` + `bowstring_twang` (`+6ms`, `BP 240–3.8k` coil) | `punch_hit_heavy` + `42Hz` foam sub | Slow steel coil ringout |
| **Sandbags (`S3-17`)** | `paper_shred_pop_0ms` (burlap rip) | `body_impact_thud` (`LPF 360Hz` dead mass) | `45Hz` sub | `debris_fall_dirt` + `smoke_hiss_vent` (`+20ms`, `BP 1.1–6.4k` sand stream) |
| **Soda Cans (`S3-18`)** | `metal_latch_snap` (`HPF 1.4k` puncture) | `airbag_pop_deploy` (`+3ms` hydro pop) + `pneumatic_release` (CO2) | `45Hz` sub | `water_splash_heavy` (`+12ms`) + `soda_can_clink_0ms` (`+25ms`) |
| **24K Gold (`S3-19`)** | **ZERO steel ricochet (`LPF 1.2kHz`)** — `punch_hit_heavy` (dead lead) | `metal_clank_heavy` (`rate=0.65, LPF 950Hz`) + `mud_squelch` (`+8ms`, `BP 180–1.5k`) | `42Hz` sub | `ship_hull_groan` (`+20ms` ductile yield) |
| **Playing Cards (`S3-20`)** | `paper_card_rip_0ms` (linen snap) | `paper_shred_pop_0ms` (`+4ms` dense deck) | `44Hz` sub | `paper_riffle_flip_0ms` + `paper_page_flip_0ms` (`+18ms`, stereo `-0.4->+0.4`) |
| **Nokia 3310 (`S3-21`)** | `glass_crack_impact` (polycarb) | `car_crash_crunch` + `wood_creak_snap` (`rate=1.45` PCB) + `metal_impact_clang` (`+8ms`) | `44Hz` sub | `electric_spark_zap` (`+14ms`) |

---

## 4. Matrix Bullet-Time, Doppler Flyby, Whip-Rewind & X-Ray DSP (100% Real WAVs)

- **Bullet-Time Varispeed Dive (`NumPy`/`SciPy`)**: On gunshot tail + `bullet_cam_whoosh_0ms`, integrate `idx = np.cumsum(0.28 + 0.72 * np.exp(-4.2 * u))` across `240–320ms` and resample via 2×-oversampled `CubicSpline`. For crisp `4×` slow-mo debris without chipmunk artifacts, run VM's compiled **`ffmpeg -af "rubberband=tempo=0.25:pitch=0.65:transients=crisp:window=short"`**.
- **Doppler Flyby + Supersonic Mach Whip-Crack**: Process `bullet_whizz` + `bullet_cam_whoosh_0ms` in `12ms` Hann OLA frames across `t_pass ± 0.35s`: sweep 2-pole LPF **`18kHz -> 600Hz -> 18kHz`** (X-ray dive/exit) or `18k -> 600Hz` receding, varispeed `rate 1.24 -> 0.76` (±4 semitones sigmoid), stereo pan `-0.75 -> +0.75`, plus trimmed `cable_snap_whip` (`HPF 2.5kHz`) at exact `t_pass` for the Mach N-wave crack.
- **Whip-Pan Rewind**: Reversed trimmed impact/whoosh with accelerating varispeed (`0.65 -> 1.65`) + upward LPF (`450Hz -> 12kHz`) slamming cleanly into dry `gun_cock_slide`.
- **In-Place X-Ray Sub-Space**: **`0%` room reverb**, `underwater_rumble` (`LPF 160Hz`) + decelerating material ticks (`rate 1.18 -> 0.62`, spacing `u**1.35`).
- **Climax Guillotine Silence (`0.00000`)**: Slice `cinema_riser_tension` from `0.95s` so its `2.40s` peak hits `t_sil0 - 15ms` → `12ms` ramp to **exact `0.00000` for `280–340ms` applied STRICTLY AFTER room reverb** → `0ms` climax impact + peak-sliced `cinema_sub_drop`.

---

## 5. Room-Matched Impact Tail Presets (Single Send-Bus — Kill Per-Clip Double Reverb!)

Eliminate per-clip `_apply_room_reverb`; route ONLY live diegetic hits/guns/casings (`HPF 120Hz` on send; keep sub, X-ray & risers 100% dry) into ONE unified room convolution / FDN bus (see `Reference 03` for full Hadamard FDN + Schroeder IR math):
- **Dry Bedroom (`S3-12`, `S3-16`)**: `pre-delay 4–6ms`, `RT60 0.25–0.34s`, `LPF 2.2–2.4kHz`, `wet 9–12%`.
- **Steel Bank Vault (`S3-19`)**: `pre-delay 6–12ms`, `RT60 1.20–1.45s`, `LPF 7.2–8.0kHz` (`+3dB @ 650Hz & 2.2kHz` metallic ring), `wet 20–28%`.
- **Bowling Alley (`S3-15`)**: `pre-delay 20–24ms`, `RT60 1.30–1.65s`, wide ER `18–85ms`, `LPF 5.2–5.6kHz`, `wet 18–26%`.
- **Open Range / Patio (`S3-17`, `S3-18`)**: Range `pre-delay 32–35ms`, `RT60 0.40–0.78s`, `LPF 2.8kHz`, `wet 7–11%` (zero close wall box); Patio adds single `16ms` stucco wall slap, `LPF 4.4kHz`, `wet 11–14%`.
- **Loft / Workshop / Casino (`S3-13`, `S3-14`, `S3-20`, `S3-21`)**: Loft/Shop `pre-delay 10–11ms`, `RT60 0.52–0.88s`, `LPF 4.2–5.0kHz`, `wet 13–20%`; Casino Lounge `pre-delay 7–9ms`, `RT60 0.32–0.68s`, `LPF 2.8–3.0kHz`, `wet 10–17%`.
