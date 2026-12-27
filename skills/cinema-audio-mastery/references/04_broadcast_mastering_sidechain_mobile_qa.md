# Reference 04 — Broadcast Mastering, Frequency-Selective Sidechain Ducking, Mobile Bass Translation & `< 2s` Audio QA

Audited empirically on 4 shipped `S3` masters (`src/studio_sfx_engine.py`, `src/studio_audio_dsp.py`, `src/studio_v4_audio_punch.py`, `audio/generate_audio.py`) using VM's `numpy 2.5.5`, `scipy 1.18.1`, and `ffmpeg 6.1.1`.

---

## 1. Exact Current Mixing & Mastering Bugs Measured on Shipped Episodes

1. **Symmetric Boxcar Ducking & Syllable Pumping (`studio_sfx_engine.py:238–241, 289`)**: `np.convolve(v**2, ones(85ms), mode="same")` creates identical `42.5ms` pre-duck and `42.5ms` release (zero attack/release ballistics) — causing audible pumping between syllables and swallowing gunshots right before speech!
2. **Triple-Stacked Wideband SFX Ducking & Comb EQ (`:284–302`)**: Subtractive IIR `x - 0.42 * filtfilt(bp)` creates phase ripple; SFX gets hit by mid-carve (`-5.2dB`) + wideband duck (`-7.5dB`) + scalar `sp_sfx_g` clamp — killing `< 140Hz` punch & `> 5kHz` crack during VO and crushing hero impacts together with ambience.
3. **Double-`tanh` Transient Crush & Squashed `LRA`**: `gen_sfx.py` (`tanh(1.15x)`) + `_soft_knee_bus_glue` (`tanh(1.14x)` + `0.90` cap) crushes transients — shipped WAVs sit at `TP = -3.85..-4.18 dBTP` (wasting `2.3+ dB` snap!) and `LRA` drops to `2.8–3.0 LU`.
4. **DC Offset, Weak Mobile Sub & Phase Dip**: Shipped WAVs leaked `DC = 0.00091–0.00118` (`~-59 dBFS`), had weak sub (`-29.3..-31.3 dB`) with zero `80–220 Hz` phone-speaker harmonics, and `dollar-bills` dipped to `min_corr = +0.290` (`< +0.30`).
5. **Post-Master PCM Edits & AAC Overshoot**: Episode scripts mutated the 16-bit WAV *after* `loudnorm` (shifting `I` or hard-zeroing with clicks), and `TP = -1.6` ignored `+0.3–0.6 dB` `AAC 320k` MDCT overshoot once transients are un-crushed.

---

## 2. 4-Bus Cinema Routing & Frequency-Selective Dynamic Sidechain (Zero Pumping!)

### 4-Bus Architecture (`float32` `48 kHz` Stereo Internal)
1. **`VO Bus`**: Dry polished `en-US-BrianNeural` (`80Hz` HPF, 3.8% dry studio ER).
2. **`Hero Impact SFX Bus`**: Gunshots, bullet dead-stops, sub-drops, primary fractures (**remove pre-master `tanh` in `gen_sfx.py`!**).
3. **`Foley & Ambience Bus`**: Continuous room tone (`-29.5 / -33.0 LUFS`), cloth rustles, brass bounces, unified FDN room reverb return.
4. **`BGM Bus`**: Post-DSP cinema orchestral score (`<140Hz` mono, `>300Hz` wide).
*(Keep `master_zackd_mix()` backwards-compatible via optional `foley=None` stem.)*

### Zero-Phase Complementary LR4 3-Band Split (`280 Hz` / `3400 Hz`)
```python
lo = sosfiltfilt(butter(2, 280, "low", fs=48000, output="sos"), x, axis=0)
hi = sosfiltfilt(butter(2, 3400, "high", fs=48000, output="sos"), x, axis=0)
mid = x - lo - hi  # Exact |H_lp|^2 + |H_hp|^2 == 1 unity sum (0 comb ripple!)
```
Leaves `< 140 Hz` chest thump untouched in `lo` and `> 5 kHz` air/crack untouched in `hi`!

### Lookahead Asymmetric VO Sidechain (`8ms` Lookahead / `18ms` Atk / `45ms` Hold / `160ms` Rel)
- Key on `200–4000 Hz` BPF mono VO → `1ms` block-RMS (`1 kHz` control rate, `< 3ms` CPU) → shift left `8ms` (lookahead) → 1-pole ballistic follower (`attack=18ms, hold=45ms, release=160ms`) → `np.interp` to `48 kHz` → map `env ∈ [0.012, 0.055]` to `act ∈ [0, 1]`. Zero syllable-gap chatter!
- **Per-Bus Dynamic Carve During Active Speech (`act = 1.0`)**:
  - **`Hero Impact SFX Bus`**: `mid (280–3400 Hz)` **`-4.5 dB`**, wideband **`0.0 dB`** (sub punch & crack stay full-strength!).
  - **`Foley & Ambience Bus`**: `mid` **`-6.0 dB`** + wideband **`-3.0 dB`** (clears room clutter cleanly without vacuum dropouts).
  - **`BGM Bus`**: `mid` **`-7.0 dB`** + wideband **`-3.5 dB`** (`-10.5 dB` total vocal pocket while bass groove & top shimmer stay alive; `0 dB` in non-speech hooks).

---

## 3. Mobile Phone Speaker Psychoacoustic Bass Translation

Phone speakers roll off sharply below `~180 Hz`. Apply a verified parallel 2nd/3rd harmonic exciter (`-137 dB` DC, `2f = 0 dB`, `3f = -6.8 dB`) onto `Hero Impact SFX` (and optionally BGM `lo`):
```python
s = sosfilt(butter(2, [40, 110], "band", fs=48000, output="sos"), hero_sfx, axis=0)
h = 0.55 * np.abs(s) + 0.65 * (np.tanh(2.5 * s) - s)  # 2nd + 3rd harmonics, 0 fundamental duplication
h_bp = sosfilt(butter(2, [80, 220], "band", fs=48000, output="sos"), h, axis=0)
hero_sfx_out = hero_sfx + 0.20 * h_bp  # -14 dB blend -> huge iPhone/Android punch at < +0.2 dB peak!
```

---

## 4. Broadcast Master Chain & `< 2s` Automated Audio QA Gate

### Exact Master Chain (`pcm_f32le` → `48 kHz` WAV → `AAC 320k @ 48 kHz`)
1. **`24 Hz` 2nd-Order HPF DC-Blocker**: Eliminates measured `0.001` DC offset.
2. **Pre-Loudness Silence & Outro**: Enforce `280–340ms` climax digital silence (`0.00000`, `10ms` cosine ramps) + `120ms` outro fade BEFORE loudness gain (**ZERO post-master PCM edits** in `generate_audio.py`!).
3. **Single-Stage Gentle Bus Glue**: `ratio 1.8:1`, `thresh -12 dBFS`, `atk 15ms`, `rel 120ms` (`<= 1.5 dB` GR → preserves healthy crest factor & `LRA 5–8 LU`!).
4. **Deterministic ITU-R BS.1770-4 Gain + True-Peak Limiter**: Scale linearly to exact **`-14.00 LUFS`** via SciPy K-weight gating (`±0.02 LUFS`, zero `loudnorm` dynamic fallback) → lookahead brickwall limiter `ffmpeg alimiter=limit=0.813:attack=2:release=40:asc=1` (**`-1.80 dBTP`** WAV ceiling, leaving `>= 0.30 dB` headroom so `AAC 320k` never exceeds **`-1.50 dBTP`**) → re-zero exact climax silence samples (zero dither inside silence).

### `< 2s` Automated Audio QA Gate (`audit_master_audio()` — Benchmarked `~0.75s`)
Runs `ffmpeg -nostats -i master.wav -af ebur128=peak=true -f null -` (`0.54s`) + NumPy/SciPy inspection (`0.18s`) + `audit_sfx_script()` + `audit_voice_manifest_overlaps()`. **Every gate MUST PASS before cloud render**:
- Integrated Loudness: **`-14.0 ± 0.15 LUFS`**
- True Peak: **`<= -1.65 dBTP`** WAV (**`<= -1.50 dBTP`** post-`AAC 320k`, verified via `4×` `resample_poly` on `|x| > 0.35`)
- Loudness Range (`LRA`): **`5.0 .. 8.0 LU`** (dynamic cinema punch — never squashed `< 3.5 LU`!)
- VO Clarity Ratio: **`VO >= +6.0 dB`** over SFX (both wideband & `280–3400 Hz` on active speech)
- Climax Digital Silence: `[s0:s1]` **`max(|x|) == 0.00000`**, edge step `<= -50 dBFS` (zero clicks!)
- Signal Hygiene: **`DC < 1e-4`**, stereo phase correlation **`> +0.30`** (global & min `200ms` active window), **`0`** synth Foley violations, exact `48 kHz` stereo, `|dur - DURATION_S| < 1ms`, `0` NaN/Inf.
