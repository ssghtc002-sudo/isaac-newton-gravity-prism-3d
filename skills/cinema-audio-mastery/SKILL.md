---
name: cinema-audio-mastery
description: Hollywood & viral 9:16 3D Shorts audio production manual (48 kHz stereo, -14.0 LUFS, 100% real CC0 Foley). Covers 4-layer ballistic gunfire, surface-matched brass bounces, 10-material destruction stacks, Bullet-Time/Doppler/rubberband DSP, dry-float FluidSynth cinema orchestral BGM (7 genres + 5-act arc), BrianNeural broadcast VO polish & ±1f sync, 3D NDC-panned spatial acoustics, room ambience beds, CC0 Foley variation/ingest, LR4 frequency-selective sidechain ducking, phone-speaker harmonic bass, and <2s automated audio QA. Invoke before editing any gen_sfx.py, gen_bgm.py, gen_voice.py, or mastering script.
---

# Cinema Audio, Foley, Orchestral BGM & Mastering Skill (V5 Standard)

Live-audited against `src/studio_sfx_engine.py`, `src/studio_audio_dsp.py`, `src/studio_v4_audio_punch.py`, `assets/sfx_library/`, `FluidR3_GM.sf2`, `edge-tts 7.4.2`, `FFmpeg 6.1.1`, and `SciPy 1.18.1`. Eliminates cap-gun shots, robotic MIDI, near-mono dead-vacuum rooms, syllable-pumping ducking, and phone-speaker bass loss.

---

## 1. Domain Reference Router (`get_skill_resources`)

| Domain / Task | Bundled Reference | Primary Studio Targets |
|---|---|---|
| **4-Layer Gunfire, Casing Surfaces, 10-Material Impacts, Bullet-Time & Doppler DSP** | `references/01_ballistic_sfx_bullettime_material_impacts.md` | `src/studio_sfx_engine.py`, `episodes/*/audio/gen_sfx.py` |
| **Dry-Float `FluidSynth` Cinema BGM (7 Genres, 5-Act Arc) & `BrianNeural` VO Chain** | `references/02_orchestral_bgm_fluidsynth_and_voiceover.md` | `episodes/*/audio/gen_bgm.py`, `gen_voice.py`, `gen_subtitles.py` |
| **3D NDC Spatial Acoustics, FDN Room IRs, Ambience Beds & CC0 Foley Library/Variation** | `references/03_spatial_acoustics_ambience_and_foley_library.md` | `src/studio_spatial_audio.py`, `assets/sfx_library/`, `manifest.json` |
| **4-Bus Routing, LR4 Frequency-Selective Sidechain, Mobile Bass & `< 2s` Audio QA** | `references/04_broadcast_mastering_sidechain_mobile_qa.md` | `src/studio_sfx_engine.py`, `src/studio_audio_dsp.py`, `generate_audio.py` |

---

## 2. The 10 Non-Negotiable V5 Cinema Audio Laws

1. **100% Real CC0 Foley & `< 2ms` Trimmed Heads**: NEVER use `np.sin()` / `np.cos()` / `randn` primary synthesis (`audit_sfx_script() == 0` violations). Auto-trim percussive WAV heads at `|x| > -28..-30 dBFS` (`< 2ms` head lag — fixes `+135ms` `fabric_whip_flapping`, `+275ms` `metal_scrape_slide`, `+1043ms` `cinema_riser_tension`). Replace corrupt WAVs (`cable_snap_whip`, `body_impact_thud`, `brass_casing_drop`).
2. **4-Layer Ballistic Gunfire + Surface-Matched Brass**: Every shot stacks `L1 Transient Crack (0ms)` + `L2 Mid-Low Body (+2..4ms, 95–480Hz)` + `L3 Peak-Sliced Sub-Weight (+4..8ms, 32–85Hz, mono, 0% reverb)` + `L4 Mechanics/Room Tail`, randomized `±3–5%` per shot. Match brass bounce EQ/count to exact floor (carpet vs felt vs wood vs vault steel vs patio/dirt).
3. **Zero-Repetition Real-Foley Variation Engine**: Use deterministic golden-ratio jitter `u(k) = (k*0.6180339887 + seed) % 1.0` + smoothstep `w*w*(3-2*w)` (0 AST violations), `4×`-oversampled micro-pitch (`±1.5–4%`), `16ms` transient/body split, polarity-checked 3-layer stacking, formant/bandpass shifts, and velocity mapping so 5 consecutive hits never sound cloned.
4. **Bullet-Time, Doppler & Crisp `rubberband` Slow-Mo**: Use integrated varispeed `CubicSpline` curves + `ffmpeg rubberband=tempo=0.25:pitch=0.65:transients=crisp` for 4× debris without chipmunking; run `12ms` Hann OLA Doppler LPF sweeps (`18kHz -> 600Hz -> 18kHz`) + stereo pan trajectories.
5. **Dry-Float `FluidSynth` Cinema BGM (Kill Metallic Freeverb!)**: Render `fluidsynth -o audio.file.format=float -o synth.reverb.active=0 -o synth.chorus.active=0` with layered GM Bank 0/8/128 stacks, `CC11/CC64/CC74` expression, velocity (`±12–22`) & timing (`±8–18ms`) humanization, vocal-pocket EQ (`-3dB @ 1.5kHz`), stereo FDN hall/plate IR, strict mono `< 140Hz` / wide `> 300Hz` mid-side spread, 2× oversampled tape saturation, `0.00..0.48s` cold-open zero, and 7 distinct set-matched genre palettes.
6. **Broadcast `BrianNeural` VO Polish & `±1f` (`16.7ms`) Sync**: Decode via `soxr` (`rubberband:formant=preserved <= 1.08×`, NEVER `atempo`), breath-safe trim (`-48dBFS`, zero `agate`), `80Hz` HPF + `+1.8dB @ 185Hz` chest + `-2.6dB @ 300Hz` mud cut + `+2.4dB @ 3.4kHz` presence + split-band `5.5–8.5kHz` de-esser + `+1.8dB @ 10kHz` (`11.6kHz` LPF) + 2-stage optical/peak compression + `3.8%` dry studio ER. Phrase-split `(phrase, rate, pitch, pause_s)` (`edge-tts` escapes inline `<break>`) and anchor word boundaries directly from measured speech onset (`<= 1f` drift).
7. **Continuous Room-Tone Beds & 3D Camera-Locked Spatial Audio**: Never drop into `-90 dBFS` dead vacuum! Run a dedicated stereo `amb_stem` (`-29.5 LUFS` gaps / `-33.0 LUFS` under VO, zeroed cleanly at climax silence). Drive dynamic `pan(t) = clip(ndc_x*0.85, -0.92, 0.92)` + binaural ITD/ILD + distance air-LPF + inverse-square wet send + `+3dB @ 120Hz` macro proximity boost into ONE unified 4×4 Hadamard FDN + Schroeder allpass stereo room bus (kills per-clip double-reverb & comb ringing, lifting master `Side/Mid` from `-29 dB` to `-11..-15 dB`).
8. **4-Bus Routing & Zero-Phase LR4 Frequency-Selective Sidechain**: Route `VO`, `Hero Impact SFX`, `Foley & Ambience`, and `BGM` in `float32 48 kHz`. Split `280 Hz / 3400 Hz` via complementary `sosfiltfilt` LR4 and drive an `8ms` lookahead / `18ms` atk / `45ms` hold / `160ms` rel VO envelope carving ONLY `280–3400 Hz` on `Hero SFX` (`-4.5dB`, keeping `<140Hz` punch & `>5kHz` crack alive!) and `BGM` (`-7dB mid / -3.5dB wide`). Remove pre-master `tanh` in `gen_sfx.py`.
9. **Mobile Phone-Speaker Psychoacoustic Bass Exciter**: Isolate `40–110 Hz` on `Hero Impact SFX` → generate clean 2nd/3rd harmonics `h = 0.55*|s| + 0.65*(tanh(2.5*s) - s)` → band-limit `80–220 Hz` → blend at **`-14 dB` (`0.20`)** so 9mm shots & drops punch through tiny iPhone/Android speakers!
10. **Broadcast Master Spec & `< 2s` Automated Audio QA Gate**: `24Hz` DC-blocker → pre-loudness exact **`280–340ms` `0.00000` climax silence** (STRICTLY post-reverb, `10ms` out / `3ms` in cosine ramps, zero post-master PCM edits!) → gentle `1.8:1` bus glue → deterministic ITU-R BS.1770-4 gain to **`-14.0 ± 0.15 LUFS`** → lookahead limiter **`-1.80 dBTP`** WAV ceiling (guarantees `AAC 320k @ 48 kHz` stays **`<= -1.50 dBTP`**) → assert `LRA 5.0–8.0 LU`, `VO >= +6.0 dB` over SFX, `DC < 1e-4`, stereo correlation `> +0.30`, `0` synth Foley.
