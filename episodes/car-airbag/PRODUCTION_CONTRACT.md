# PRODUCTION CONTRACT — `car-airbag` (Episode #11 | V18 Next-Level 10,000 FPS Crash-Lab)

- **Title:** *There's a Live Explosive Inside Your Steering Wheel*
- **Format:** `9:16` Vertical | Native 4K `2160×3840 @ 60 fps` | `1800` frames (`30.000s`) | Cycles OPTIX + 16-bit AgX
- **Zero-Clone DNA:**
  1. **Lighting Modes + `.exr` HDRIs:** Mode C Crash-Test Lab (`kloppenheim_06_puresky` `.exr` + `5600K` LED strobe troffers) on Stage 1 `(0,0,0)` + Mode D Macro Inflator Chamber (`studio_small_09` `.exr` + `2200K` squib spark vs steel/cyan `N2`) on Stage 2 `(40,0,0)`.
  2. **Hero Money-Shot:** Live `0.000s → 0.065s` diegetic tabular millisecond odometer + `EXACT` boolean cutaway into burning propellant canister + **Cornea Reflection Eye Macro** (*faster than a blink*) + **Rewind "Brick Wall vs Pillow" Rear-Vent Deflation Twist** + `0.012s` Seatbelt Pretensioner.
  3. **Narrative Angle:** 2nd-person `"you"` millisecond countdown thriller (`98` words, `en-US-BrianNeural`, seamless `30s → 0s` loop).
  4. **Sonic Palette:** Impact sub-drop (`120→32 Hz`) → micro-chamber near-silence (`tick-ZAP!`) → **`333 ms` full BGM mute (`f=976..996`)** → `45 Hz` pyrotechnic *THOOM* + nylon *CRACK* + soft vent *PSSSSSHHH*.
- **Real V17 Asset Registry (`src/cc0_assets.py`):**
  - Hero Sedan: Blendkit `b501e06a-f9fa-47b3-a164-de6300c64ac9` (*Volvo S90*)
  - Hero Steering Wheel: Blendkit `7a7fb30d-0de7-4f34-b20f-483ca9e2e742` (*Sports steering wheel*)
  - Crash Barrier & Lab Track: Poly Haven `concrete_road_barrier`, `street_lamp_01`, `asphalt_pit_lane` PBR
  - Driver: MPFB2 4K warm-graded AgX male (`-Y` rest), real `.mhclo` garments, catchlit `EnhancedEye` + `0.8mm` tear meniscus
  - Baked Physics (`src/studio_physics.py`): Cloth `pressure_force` airbag w/ center tether dimple, Voronoi headlight glass shatter, `EXACT` boolean canister cutaway.
- **Audio & Subtitle Lock:** `48 kHz` stereo, `-14.0 ± 0.15 LUFS`, peak `<= -1.5 dBFS`, natural sentence-case `DejaVuSans-Bold.ttf` at `NDC Y = -0.562` (`Y=1504 px`), dropped `1.0s` early (`29.0s`).
- **QA & 4K Render Target:** Google Colab 1-Click GPU Runner (`src/colab_render_runner.py` `--mode qa --qa-frames strip` → `--mode draft` → `--mode 4k`/`4k_up`) + Modal fallback (`render_on_modal.py`).
