# Reference 02 — Cinema Orchestral BGM (`FluidSynth` + `FluidR3_GM.sf2`) & Broadcast Voiceover (`en-US-BrianNeural`)

Audited live on VM (`fluidsynth 2.3.4`, `FluidR3_GM.sf2` 148MB, `edge-tts 7.4.2`, `FFmpeg 6.1.1`, `SciPy 1.18.1`) across `S3-01` & `S3-12..S3-21`.

---

## 1. Cinema BGM: Making `FluidR3_GM.sf2` Sound Like a Live Hollywood Score

### Exact V4 BGM Gaps to Eliminate
- **Undamped Tiny-Room Freeverb & Lossy Pre-DSP**: Default `fluidsynth` renders `s16` through harsh metallic Freeverb (`room-size=0.20, damp=0.00, level=0.90`) then compresses to lossy OGG `-q:a 7` BEFORE bus processing.
- **Robotic Cloned MIDI**: `S3-12..S3-21` reuse the identical 8-note `cel_ost`/`piz_act` grid, zero micro-timing swing, binary 2-level velocities (`84/68`), un-strummed block chords, zero `CC64` sustain, zero Ch9 percussion kits (woodblock only), and only 1 coarse 12-step `CC11` climax ramp.
- **Missing Cold-Open Zero & Smeared Climax**: Omitted `0..0.48s` hard-zero for Frame-1 gunshot; slow `14ms` post-silence fade-in smeared the climax downbeat transient.

### Mandatory Dry Float Render + Layered Cinema MIDI Architecture
1. **Dry 32-bit Float Render (Kill Metallic Freeverb!)**:
   ```bash
   fluidsynth -ni -q -r 48000 -g 0.65 -o audio.file.format=float \
     -o synth.polyphony=256 -o synth.reverb.active=0 -o synth.chorus.active=0 \
     -F raw_f32.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 score.mid
   ```
   *(Upgrade our zero-dep Type-1 SMF writer with `CC0` Bank Select for Bank 8 melodic patches, Ch9 `0xC9 <kit>` for Bank 128 kits, `CC1/11/64/74`, and `PitchBend`; cache lossless WAV or encode OGG strictly AFTER bus DSP.)*
2. **Layered Instrument Stacks (`FluidR3_GM.sf2` Verified Bank:Prog)**:
   - *Spiccato/Marcato*: `P045` Pizz (`L46`, 60ms) + `P048` Strings (`R82`, 95ms accented) + `P042` Cello (`L42`).
   - *Low Anchor*: `P043` Contrabass (`C62`, `-12st`) + `P032/P033` Upright/Finger Bass (`C64`).
   - *Tension*: `P044` Tremolo (`L38/R90` doubled) + `P049` Slow Strings.
   - *Cinema Brass*: `P060` French Horns (`L50`) + `P057` Trombone (`R76`) + `P059` Muted Tpt (`R80`) + `P058` Tuba (`C60`).
   - *Impact Percussion*: `P047` Timpani + `P116` Taiko + `B8:P116` ConcertBD + `P117` MeloTom + Ch9 `B128:P48` OrchKit.
   - *Curiosity Hook*: `P012` Marimba + `P108` Kalimba + `P011` Vibes + `P004/B8:P04` Rhodes.
3. **Humanization, Expression & Voicing**:
   - **CC11 Expression**: `32–48` steps/phrase (S-curve swells `48 -> 118`, breath dips `-20%` under dense VO); `CC64` sustain (`127` at `+10ms`, `0` at `-25ms` pre-chord) on Rhodes/Harp/Vibes; `CC74` brightness (`55..98`) + `CC1` vibrato (`20..64`) on held strings/horns.
   - **Deterministic Micro-Timing & Velocity**: Velocity jitter `±12–22` (metric accent `+16` beat 1, `+8` beat 3, `-12` weak 16ths); timing jitter `±8–18ms` (bowed strings `+6..14ms` late, perc `-4..+6ms`, swing `56–62%`); chord strum `12–24ms` low-to-high; open voicings (Root+5th `C2–G3`, 3rd/7th/9th `D4–E5`) keeping `300–2800Hz` clean for VO; octave-doubled L/R (`36/92`) strings/brass detuned `±7ct` via PitchBend.

### Post-FluidSynth Cinema Bus Chain (`48kHz float32`, SciPy + FFmpeg)
1. **HPF & Vocal-Pocket EQ (`sosfilt`)**: 4th-order Butterworth HPF `32Hz`; surgical bell cuts `-2.5..-3.8dB @ 1.2–1.8kHz (Q=0.9)` + `-1.8dB @ 320Hz (Q=1.2)` (kills GM boxiness); `+2.2dB` high shelf `@ 7.5kHz` (bow air).
2. **Real Concert-Hall / Plate Reverb (`12–22%` wet send)**: Pre-delay `18–28ms` (hall) / `10ms` (plate), send BPF `220Hz–5.2kHz`; convolve via `scipy.signal.fftconvolve` (or `ffmpeg afir`) with decorrelated stereo FDN IR (`RT60=1.35s` orchestral / `0.75s` lounge, HF-damped).
3. **Mid-Side Cinema Width**: 4th-order Linkwitz-Riley split — **strict mono `< 140Hz`** (`S_lo = 0`), unity `140–300Hz`, **wide `> 300Hz`** (`S_hi *= 1.32–1.42`, `+1.5dB` side shelf `@ 6kHz`) carving dead-center open for VO & gunshots!
4. **Glue + Analog Tape Saturation**: Stereo RMS comp (`thresh=-14dBFS, ratio=2.4:1, atk=18ms, rel=110ms`, `2–3dB` GR) → 2× oversampled (`resample_poly`) asymmetric tape drive `tanh(g*x + 0.04*x^2)/tanh(g)` (`g=1.25–1.45`) → peak trim `-1.5dBFS`.
5. **Sample-Accurate Silence & Sting (RUN STRICTLY LAST!)**: Hard-zero `0.00..0.48s` (`8ms` cosine fade-in) for Frame-1 gunshot; across `bgm_silence_start..bgm_resume` (`250–400ms`, std `300ms`): `10ms` cosine fade-out → **exact `0.00000`** (`assert max==0.0`) → crisp **`3ms`** fade-in so `bgm_resume` timpani/sting transient hits full-punch; `350ms` cosine outro fade `>= 1.0s` before end.

### 5-Act Viral Musical Arc (`20–26s`) & 7 Studio Genre Palettes
- **Act 1 Hook (`0.0–4.5s`)**: `0..0.48s` dead quiet → `0.48s` signature groove (`CC11~88`), dark harmonic snap (`bVI/bII`) on 1st impact.
- **Act 2 Rewind & Escalation (`4.5–9.5s`)**: `P119` Reverse Cymbal + harp/marimba sweep on rewind; drop bass 1 bar on setup, re-enter `+2st` with Ch9 groove.
- **Act 3 X-Ray Science (`9.5–14.5s`)**: Strip drums `2s` (kalimba/marimba/pizz + `P043` pedal), then rebuild spiccato 16ths synced to bullet drag.
- **Act 4 Climax → Guillotine (`14.5–18.5s`)**: `3s` exponential build (`P044` tremolo + `P048/049` + `P060` `CC11 52->124` + `P047/116` roll) → **exact `300ms` `0.00000` drop**.
- **Act 5 Payoff Bloom & Deadpan Sting (`18.5–24.0s`)**: Instant `bgm_resume` timpani+sub+Lydian bloom (`0.8s`), pivoting into a cheeky genre button sting fading `>= 1.0s` pre-end.

| Genre Palette | Target Sets | BPM / Key | Signature `FluidR3_GM.sf2` Stack | Payoff Sting |
|---|---|---|---|---|
| **Bedroom Suspense** | `S3-12`, `S3-16` | 118 Dm→D | `P004+B8:P04` Rhodes, `P008` Celesta, `P045` Pizz, `P042+043`, `B128:P40` Brush | Music-box lullaby button |
| **Tech Thriller** | `S3-13` | 126 Em→E | `P012` Marimba + `P108` Kalimba 16ths, `P038+033`, `P089+098`, `B128:P24/25` | Sterile chime sting |
| **Bowling Retro Funk** | `S3-15` | 116 Em/G (58%) | `P007` Clavinet, `B8:P28` Funk Gtr, `P036` Slap Bass, `P011` Vibes, `P060+061`, `B128:P08` | Funky brass 7-10 sting |
| **Vault Heist Brass** | `S3-19` | 122 Dm→F | `P060` Horns + `P057` Tbn + `P059` Muted Tpt, `P043+032`, `B128:P48` + `P047` | Heavy `P058` Tuba slump |
| **Casino Jazz-Noir** | `S3-20` | 114 Em (62%) | `P032` Walking Bass, `P026` Jazz Gtr + `P004` Rhodes m9, `P059` + `P066` Sax, `B128:P40` | Smoky 2-7 fold cadence |
| **Patio Summer Groove** | `S3-18` | 120 G/Em (56%) | `P024/025` Nylon/Steel Gtr, `P012+108+114` Steel Drums, `P033`, `B128:P32` | Cheeky `P070` Bassoon splash |
| **Workshop Industrial** | `S3-21`, `S3-14`, `S3-17` | 128 Em/C#m | `P042+043` Marcato, `P116` Taiko + `B8:P116` ConcertBD + `B128:P16`, `P034+028` | `P009` Glock / `P070` irony |

---

## 2. Broadcast Voiceover (`en-US-BrianNeural` | `edge-tts 7.4.2`) & `±1f` Sync

### Exact V4 VO Bugs to Eliminate
- Wrong `115Hz` boom EQ (misses `160–220Hz` chest), zero `250–350Hz` mud cut, missing split-band de-esser, missing fast peak catcher, aggressive `-37dBFS` trim clipping soft `s/f/h/th` consonants & breaths, `0.46s` VO start violating `0.48s` cold open, formant-smearing `atempo` (`1.18×`), and stretched `WordBoundary` spans causing `20–80ms` subtitle/`EV` drift!
- **Critical `edge-tts 7.4.2` Facts**: Outputs `24kHz 48kbps MP3` (`12kHz` Nyquist) and XML-escapes raw text (inline `<break>` SSML is spoken literally — use phrase-split `(phrase, rate, pitch, pause_s)` tuples!).

### Verified Broadcast VO Signal Chain (`FFmpeg 6.1.1` + `SciPy 1.18.1`, `48kHz`)
1. **Decode & Formant-Safe Tempo**: `aresample=48000:resampler=soxr:precision=28`; if timing adjustment is needed, strictly **`rubberband=tempo=<1.00..1.08>:formant=preserved:transients=crisp:pitchq=quality`** (NEVER `atempo`, NEVER hard-slice!).
2. **Breath-Safe Trim (ZERO `agate`!)**: `10ms` RMS at `thr=0.004` (`-48dBFS`), `LEAD_PAD=22ms`, `TAIL_PAD=45ms`, `6ms` in / `14ms` out raised-cosine fades; normalize active phrase RMS to **`-18.5 dBFS`** (peak cap `-3 dBFS`) before timeline assembly.
3. **Full-Stem Broadcast Chain (`FFmpeg 6.1.1` verified `rc=0`)**:
   - `highpass=f=80:p=2` (12dB/oct sub-rumble & plosive cut)
   - `equalizer=f=185:t=q:w=1.1:g=1.8` (`160–220Hz` warm close-mic chest)
   - `equalizer=f=300:t=q:w=1.8:g=-2.6` (`250–350Hz` surgical mud/boxiness cut)
   - `equalizer=f=3400:t=q:w=1.3:g=2.4` (`2.8–4.2kHz` crisp vocal presence & phone clarity)
   - **Dynamic De-Esser (`5.5–8.5kHz`)**: SciPy split-band (`butter(2,[5500,8500],bp)` -> `3ms` atk / `35ms` rel RMS, `thr=-24dBFS`, `ratio=4.5:1`, max `-6.5dB` band GR — leaves `10kHz` air pristine) or FFmpeg `deesser=i=0.25:m=0.40:f=0.55:s=o` strictly BEFORE air shelf.
   - `highshelf=f=10000:t=s:w=0.7:g=1.8,lowpass=f=11600:p=2` (`10kHz` air guarded under `12kHz` MP3 Nyquist)
   - **Stage 1 Optical Leveler**: `acompressor=threshold=-20dB:ratio=2.4:attack=18:release=140:knee=6dB:detection=rms:makeup=2.2dB` (`2–4dB` smooth GR, preserves breaths)
   - **Stage 2 Peak Catcher + Ceiling**: `acompressor=threshold=-10dB:ratio=4.5:attack=2.5:release=55:knee=3dB:detection=peak:makeup=1.0dB,alimiter=limit=-1.5dB:attack=1.5:release=40:level=false`
4. **Dry Studio Glue (`3.8%` wet)**: 4-tap decorrelated stereo ER `((6.2,7.8,0.45),(11.4,13.6,0.30),(17.9,20.4,0.18),(24.8,27.9,0.10))` ms/gain (`BPF 250–4500Hz`, wet `0.038`), then re-zero `0..0.48s` & climax silence (`0.00000`, `4ms` cosine ramps).

### Retention Pacing & True `±1f` (`16.7ms`) `EV` / Subtitle Lock
- **Protected Windows**: `0.00..0.48s` (`f1–29`) 100% speech-free gunfire cold open (`t0 >= 0.50s`); zero VO/subs across climax silence; `>= 1.25s` silent payoff hold.
- **Phrase-Split Prosody**: Hook/Action `rate="+6%..+10%"`, `pitch="+1Hz/-2Hz"`; X-Ray `rate="+2%..+6%"`, `pitch="+0..+1Hz"`; Number/Payoff reveals `rate="-2%..-6%"`, `pitch="-2..-3Hz"` + `140–240ms` pre-reveal `pause_s`. Cap native `rate <= +14%`.
- **Exact Word Anchor (Zero Interior Drift)**: `wt0 = phrase_t0 + LEAD_PAD_S + (wb_t0 - wb0) / tempo_scale`. Back-solve reveal phrases (`phrase_t0 = EV[k]/60.0 - rel_word_t0`) so visual hits lock **`<= 16.6ms` (`±1f`)**; record `ev_frames` & `word_sync_drift_ms` in `voice_manifest.json` and assert `<= 1f` in `audit_voice_manifest_overlaps()`. Drive `1–4` word (`<= 26` char) Natural Sentence Case `.ass` cards directly from anchored timestamps.
