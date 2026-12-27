# Reference 03 — 3D Spatial Acoustics, Environment Ambience Beds, CC0 Foley Library Audit & Variation Engine

Audited empirically across all 68 WAVs in `assets/sfx_library/`, `src/studio_sfx_engine.py`, `src/studio_v4_audio_punch.py`, and shipped `S3-12..S3-21` masters.

---

## 1. Continuous Environment Room-Tone Beds (`-28 to -34 LUFS`, Climax-Zeroed)

### Exact Current Spatial & Ambience Gaps
- Shipped masters fall into `-90.8..-108.4 dBFS` dead vacuum (`wind_rush_freefall` at `gain=0.004` sits at `-88 LUFS`), measure nearly mono (`Side/Mid = -27.4..-29.8 dB`), stack double reverb with `0` Schroeder allpasses (metallic comb flutter), and apply zero distance LPF or macro proximity!

### Dedicated `amb_stem` Bus Rules
Mix outside `sfx_stem` pre-duck; RMS-calibrate to **`-29.5 LUFS`** in gaps and duck `-3.5 dB` under VO → **`-33.0 LUFS`**. Apply `28Hz` HPF, `-3dB @ 300–3400Hz` vocal-pocket dip, true-stereo decorrelation (`L=t, R=t+1.37s` + 2-stage allpass `g=0.55`), 1 sparse diegetic micro-cue every `3–5s` (`pan ±0.45..0.75`), and exact `0.00000` mute (`12ms` out / `6ms` in) over `[bgm_silence_start, bgm_resume]`:

| Room (`room_key`) | Gap / VO LUFS | Primary CC0 Bed WAV (Library Fallback) | EQ Contour | Sparse Micro-Texture (`1×/3–5s`) |
|---|---|---|---|---|
| **Bedroom** (`bedroom`) | `-30.0 / -33.5` | `room_tone_bedroom_loop` (`wind_rush@0.45 + smoke_hiss@0.35`) | `BP 65–1400Hz`, `-6dB >700Hz` | Soft AC hum + faint clock/duvet |
| **Office/Loft** (`studio_loft`) | `-29.5 / -33.0` | `room_tone_studio_loop` (`machinery_servo@0.38 + smoke_hiss@0.55`) | `BP 80–2400Hz`, notch `250Hz` | Quiet PC fan whir + desk creak |
| **Bowling Alley** (`bowling_alley`) | `-28.0 / -31.5` | `amb_bowling_hall` (`underwater_rumble@0.70 + wind_rush@0.62`) | `BP 70–3200Hz, +2dB@180Hz` | Distant lane roll + faint pin hit |
| **Bank Vault** (`gold_vault`) | `-31.0 / -34.0` | `room_tone_vault_loop` (`ship_hull_groan@0.48 + rumble@0.50`) | `BP 45–950Hz, +2dB@95Hz` | Steel pressure hum + duct air |
| **Outdoor Range** (`outdoor_range`) | `-28.5 / -32.0` | `amb_outdoor_breeze` (`wind_rush@0.72 + debris_dirt@0.40`) | `BP 90–4800Hz`, `0.25Hz` gust | Open-sky breeze + dry grass |
| **Backyard Patio** (`patio`) | `-28.5 / -32.0` | `amb_patio_day` (`wind_rush@0.65 + water_tail@0.35`) | `BP 110–5400Hz, +1.5dB@2.2k` | Warm daytime breeze + distant air |
| **Casino** (`poker_lounge`) | `-29.0 / -32.5` | `amb_casino_lounge` (`fire_crackle@0.55 LP + smoke_hiss@0.48`) | `BP 90–2800Hz, -4dB@1.5k` | Distant chip clinks (`-36 dB`) |
| **Workshop** (`workshop`) | `-29.0 / -32.5` | `amb_workshop_hum` (`machinery_servo@0.52 + gas_hiss@0.42`) | `BP 75–3600Hz, +1.5dB@120` | Ballast hum (`120/240Hz`) + creak |

---

## 2. Camera-Locked 3D Spatial Audio Engine (`src/studio_spatial_audio.py`)

Bridge pure-Python `*_contract.py` (`camera_pose_tuple`, `bullet_pos_at`, `xray_weight_at`) + `studio_framing_qa.project_world_to_ndc()` at `60 Hz` → linear-interp to `48 kHz` (`0 bpy`!):
- **Dynamic NDC-X Panning + Binaural ITD/ILD + Doppler**:
  - `pan(t) = clip(ndc_x(t) * 0.85, -0.92, +0.92)` → time-varying equal-power `cos/sin` + contralateral fractional ITD delay `tau(t) = 0.62ms * |pan(t)|` (`np.interp`) + far-ear ILD 1-pole high-shelf `-4.5dB * |pan(t)| @ 3.2kHz` + flyby Doppler `rate = clip(1/(1 + v_rad/343), 0.88, 1.14)`. Lifts master `Side/Mid` from `-29 dB` to cinema `-11..-15 dB`!
- **Distance Attenuation, Air LPF & Macro Proximity (`d(t) = ||pos - cam_loc||` m)**:
  - Gain `g = clip((1.0 / max(d, 0.12))**0.85, 0.22, 1.65)`; ISO-9613 air LPF `fc(d) = clip(18500 * exp(-0.14 * max(0, d - 0.5)), 2400, 18500) Hz`; wet send `send(d) = clip(wet_nom * (0.25 + 0.75 * (d/(d + 1.15))**1.35), 0.02, 0.72)` (`0.15m` macro = ultra-dry `3%`; `3.5m` wide = `40%`).
  - **Proximity Bass Boost**: RBJ low-shelf **`+3.0 dB @ 120 Hz (Q=0.707)`** scaled by `max(smoothstep(0.45, 0.12, d), xray_weight)` on macro X-rays & Beat-6B sip (stereo width narrowed to `0.45` for `d < 0.25m`).
- **Unified Stereo 4×4 Hadamard FDN + Schroeder Allpass Convolution (`scipy.signal.fftconvolve` / `ffmpeg afir`)**:
  - Pre-delay → 6-tap asymmetric ER (`22%` crossfeed) + 4×4 Hadamard FDN (coprime `29..97ms` delays, per-tap 1-pole HF damping calibrated to `RT60`) + 2 cascaded Schroeder allpasses (`g=0.65`, kills comb flutter) + `140 Hz` HPF. Convolve `rev_bus` in `< 15ms`, then zero `rev_bus` & `amb_stem` over climax silence **post-convolution**!
  - **Room Matrix (`Pre-Delay` | `RT60` | `HF Damp` | `ER/Late` | `Nom Wet% @1.5m`)**:
    - `bedroom`: `6ms | 0.34s | 2.4kHz | 65/35 | 12%` | `studio_loft`: `10ms | 0.52s | 4.2kHz | 55/45 | 16%`
    - `bowling_alley`: `24ms | 1.65s | 5.6kHz | 35/65 | 26%` | `gold_vault`: `12ms | 1.45s | 7.2kHz | 40/60 | 28%`
    - `outdoor_range`: `32ms | 0.78s | 2.8kHz | 70/30 | 11%` | `patio`: `16ms | 0.58s | 4.4kHz | 62/38 | 14%`
    - `poker_lounge`: `9ms | 0.68s | 3.0kHz | 50/50 | 17%` | `workshop`: `11ms | 0.88s | 5.0kHz | 48/52 | 20%`

---

## 3. CC0 Foley Library Audit (`assets/sfx_library/`), Variation Engine & Legal Expansion

### Exact Library Defects Audited (68 WAVs Actual vs 64 in Stale `manifest.json`)
- **Corrupt / Mislabeled WAVs (Replace Immediately!)**: `cable_snap_whip.wav` (`87Hz` sub hum — NOT a whip!), `body_impact_thud.wav` (`9775Hz` phone grass hiss — NOT a thud!), `brass_casing_drop.wav` (coin clank `R15-81`, not shell).
- **14 Late-Head WAVs (`> 10ms` Silence — Must Re-Trim `< 2.0ms`)**: `metal_scrape_slide` (`274.9ms`), `fabric_whip_flapping` (`135.2ms` = `8.1f` late!), `gunshot_mg_burst` (`50ms`), `wood_creak_snap` (`17.6ms`), `gun_click_sear` (`17.3ms`), `flashbang_bang` (`14.3ms`), `explosion_crack_c4` (`14.1ms`), `metal_impact_clang` (`14.0ms`), `bottle_smash` (`13.5ms`), `electric_taser_arc` (`13.4ms`), `gunshot_rifle` (`13.0ms`), `grenade_launcher_thump` (`10.7ms`), `gun_cock_slide` (`9.7ms`), `gunshot_pistol` (`9.5ms`).
- **Engine Fixes**: Upgrade `_read_wav_stereo()` to support `24-bit` (`sw=3`) & `float32`; promote the 5 stranded `S3-01` `0ms` WAVs (`paper_card_rip`, `paper_page_flip`, `paper_riffle_flip`, `soda_can_clink`, `soda_can_open`) into `assets/sfx_library/` (kill `EXTRA_SAMPLES_DIR` hack).

### Zero-Repetition Real-Foley Variation Engine (0 `audit_sfx_script` AST Violations!)
*CRITICAL: `audit_sfx_script()` bans `sin`/`cos`/`randn`/`normal`/`uniform`/`gauss` calls — use deterministic golden-ratio quasi-random `u(k) = ((k * 0.6180339887 + seed) % 1.0)` and smoothstep `w = t*t*(3 - 2*t)`!*
1. **High-Res Micro-Pitch (`±1.5–4.0%`)**: `np.interp` on 4×-oversampled `resample_poly(sig, 4, 1)` (replaces coarse `limit_denominator(64)`).
2. **Transient-Preserving `16ms` Split**: `6ms` smoothstep xfade keeping `0..16ms` snap at `1.00 ± 0.015` while sculpting `> 16ms` sustain (`0.93..1.07`) + attack tilt `±2dB` & HPF shift (`60..140Hz`).
3. **3-Layer Phase-Aligned Stacking (`Transient + Body + Tail`)**: Align by onset peak `idx_pk = argmax(|mono[:720]|)`; guard polarity: `if np.dot(L_trans[:240], L_body[:240]) < 0: L_body = -L_body`.
4. **Formant/Modal Sculpt & Velocity Mapping**: Cascade `sosfilt` `iirpeak`/`iirnotch` (`Q=1.4..2.8`) shifting modal peaks `±12–18%` per hit + round-robin `>= 2` WAVs + velocity `v_k ∈ [0.45..1.0]` mapping `gain = v^0.8`, `LPF = 1800 + 12000*v`, `pitch = 1.04 - 0.08*(1 - v)`, `sub_gain = v^1.3`.

### Verified Legal Headless CC0 Expansion Sources & Ingest Standard
- **Verified `HTTP 200` CC0 1.0 Sources (Zero Login/CAPTCHA)**:
  1. `archive.org` CC0 1.0 (`82× Designers-Choice-Collection-*`, `73× Red_Library_*`) — gate strictly on `metadata.licenseurl == .../publicdomain/zero/1.0/`.
  2. `opengameart.org` (`tid=4` CC0): Kenney packs (`kenney_casino-audio.zip`, `512-sound-effects-8-bit-style.zip`, `scorchers-foley-sounds`).
  3. `commons.wikimedia.org/w/api.php` (`incategory:CC-Zero`, send descriptive `User-Agent`).
  4. GitHub CC0-1.0 SFX repos (`facebookincubator/Meta-open-sound`, `wyzowl/sfx-kit`, `Robj1925/free-sfx-library`).
- **Blocked / Non-CC0 (BANNED)**: `bbcrewind.co.uk` (RemArc non-commercial ONLY!), `pixabay.com` (403), `freesound.org/apiv2` (needs API key), `mixkit`/`sonniss`/`bigsoundbank`/`zapsplat` (custom RF / login).
- **Ingest Gate**: `48000 Hz PCM_16`, **Mono (`1ch`)** for dry point-source impacts vs **True Stereo (`2ch`, corr `< 0.90`)** for room tones/wide shatters, `20 Hz` HPF DC strip, peak **`-1.0 dBFS`**, auto-trim head **`< 2.0ms`** (`-30 dB` below peak, `0.4ms` fade-in), reject `BW95 < 6 kHz` phone-mic hiss, update `manifest.json` (`SHA256`, `licenseurl`, `crest`, `BW95`, `head_ms`).
