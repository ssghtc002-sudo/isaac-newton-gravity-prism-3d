# S3-13 — "How Many Laptops Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-laptops-stop-bullet`
- **Status:** **Pre-Production + Broadcast Audio + SSOT Contract LOCKED — Ready for Step 2 (Modal EEVEE Animatic)**
- **SSOT Contract:** [`src/p13_contract.py`](src/p13_contract.py) (`FPS=60`, `TOTAL_FRAMES=1440`, `24.00s`, `1080×1920`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Zero-Clone Creative DNA & Verified Ballistics
1. **Lighting Mode:** **Mode C — Bright Architectural Modern Tech Studio / Home Office** (distinct from S3-12 nocturnal bedroom): 4K daylight `.exr` HDRI (`kloofendal_48d_partly_cloudy_puresky_4k.exr` + `studio_small_09_4k.exr` reflections) with crisp `0.8°` afternoon sun across warm oak workbench & architectural wood-slat wall, contrasted against a warm `3000K` articulated desk lamp and constant key/rim light on the hero gun.
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair) — standing behind workbench (`Y=1.18m`, eyes `Z=1.42m`), reacting cleanly above the backpack/laptop stack.
4. **Verified Science & Dimensions:**
   - **9×19mm 115gr FMJ** (`360 m/s`, `~480 J`, `9.02mm` diam) punches clean through **1 and 2 closed 14" CNC aluminum laptops** (`312 × 221 × 18mm`, ~`2.0 kg` each) in a backpack.
   - **Lithium-Ion Thermal Runaway:** Slicing through a multi-cell Li-Po pouch battery punctures the micro-thin separator, triggering an instant internal short circuit, bright electrical sparks, and exothermic venting of toxic white-hot smoke and amber-gold flame jets.
   - **3-Laptop Tight Stack Stop:** Stacking **3 CNC aluminum laptops** with zero gaps progressively mushrooms/flattens the soft copper-jacketed lead slug (`9.0mm → 12.2mm → 15.8mm → 17.4mm`), spreading kinetic energy over ~3.7× the area until it is too wide to shear Shell #3 and traps in a raised brushed-aluminum dome dent.
5. **Hero Money-Shot:** In-place circular optical X-ray cutaway (`72`-seg lens on `+X` side) tracking the 9mm flattening wider through Shells #1 and #2 as punctured Li-Ion pouches hiss white smoke → macro dent & dead-stop on Laptop #3 (`300.0 ms` exact `0.00000` BGM silence) → deadpan payoff hoisting the 6 kg 3-laptop backpack and wincing from lower-back strain.

## 2. Verified Real CC0 / Royalty-Free 3D Asset Plan (`src/cc0_assets.py` & `src/asset_bank.py`)
*Zero boxy `bmesh` props — all hero props sourced from real studio masters or verified BlendKit/Poly Haven assets:*
- **Hero Gun:** `assets/goyal_zev_glock_master.blend` (`asset_bank.load_goyal_glock()` — `GOYAL S MO` embossed slide).
- **Hero Actor:** `assets/goyal_hero_master.blend` (pre-baked MPFB2 + Rigify + 20 FACS).
- **CNC Aluminum Laptops (14"):**
  - Primary: BlendKit `Laptop 14 inches Aluminium` (`id=e68dc9f3-b6cb-4088-9960-6ec8182c1871`, 3,226 faces, clean CNC chassis ideal for 3-stack + custom X-ray cutaway interior with Li-Po pouches, copper heatpipes & PCB).
  - Hero Close-Up Alt: BlendKit `Macbook Pro 14 inch 2024` (`id=8a40e225-9f8a-48ac-aa9b-f240e0c3366e`, 465k faces) or `Macbook` (`id=6027e395-8cf0-4971-9b1b-17ad6ded9e1c`, 11,580 faces).
- **Fabric Backpack:**
  - Primary: BlendKit `Backpack` (`id=639cf1dc-24e8-46db-a181-6082910b72c2`, 87,511 faces) or `Grey Fabric Backpack with Leather` (`id=fa971768-8e7e-49dd-93e5-c225b578899e`, 366k faces).
- **Studio Desk & Environment Props:**
  - Desk: Poly Haven `wooden_table_02` (CC0) / `metal_office_desk` (CC0) or BlendKit `Metal Office Desk` (`id=0ab00d3f-db59-42cf-b000-e8a3ce25b12c`, CC0, 3,557 faces).
  - Practical Desk Lamp: BlendKit `Desk Lamp Arm 01` (`id=180b42d6-eea0-4729-8039-35f09af71f22`, CC0, rigged, 12,742 faces).
  - Office Accents: Poly Haven `office_notepads` (CC0), `modern_arm_chair_01` (CC0).

## 3. Locked S3-13 Script (73 Words, `24.00s` @ 60fps, `en-US-BrianNeural`)
> "One laptop in your backpack won't stop a 9mm. The bullet punches clean through a second one. Worse, it slices open the lithium pouch battery. That sparks a short, venting toxic white-hot smoke and fire. So rewind, and stack three laptops tight. Each solid aluminum shell flattens the soft bullet wider. Now it's too wide to pierce metal, so laptop three traps it. You'll survive, assuming three laptops don't break your back first."

## 4. 11-Beat 9:16 Continuous-World Breakdown (`FPS=60, TOTAL_FRAMES=1440`)
| Beat | Frames | Time (s) | Action & Camera Grammar |
| :--- | :--- | :--- | :--- |
| `1A_GLOCK_MACRO` | `1–72` | `0.00–1.20` | 0ms ZEV Glock live-fire (`f2`, speech-free `0.00–0.46s`), `GOYAL S MO` slide recoil + brass (`f16`). |
| `1B_BACKPACK_TWO_LAPTOPS` | `73–198` | `1.20–3.30` | Front-3/4 workbench: hero behind unzipped backpack; 9mm rips clean through Laptop #1 (`f156`). |
| `1C_LAPTOP2_BATTERY_SLICE` | `199–468` | `3.30–7.80` | Tight 3/4 macro: bullet punches Laptop #2 (`f264`) and slices silver Li-Po pouch battery (`f372`). |
| `2A_THERMAL_RUNAWAY_FIRE` | `469–642` | `7.80–10.70` | Electric short arc (`f480`) → toxic white-hot smoke jet (`f528`) + feathered lithium fire (`f576`). |
| `2B_REWIND_TRACK` | `643–706` | `10.70–11.77` | Coaxial reverse-track rewind (`f646–704`) pulling flame, smoke & slug straight back to Glock. |
| `3_THREE_LAPTOP_STACK` | `707–774` | `11.77–12.90` | Elevated front-3/4: 3 closed 14" CNC aluminum laptops slam & lock zero-gap tight (`f708–768`). |
| `4A_SHOT2_BULLET_CAM` | `775–828` | `12.90–13.80` | Speech-free Shot 2 (`f780`) → locked 3/4 side-profile Bullet-Cam (`f798`) clearing Laptop #1. |
| `4B_XRAY_FLATTEN` | `829–1026` | `13.80–17.10` | Macro circular optical X-ray (`f830–1024`): 9mm flattens `9→17.5mm` across CNC Shells #1–#2. |
| `5_SHELL3_DENT_TRAP` | `1027–1140` | `17.10–19.00` | Tight 3/4 macro on Laptop #3 rear lid: raised aluminum dent + dead-stop (`f1098`, `300ms` silence). |
| `6A_SURVIVE_RELIEF` | `1141–1236` | `19.00–20.60` | Front-3/4 stunned relief (`f1156`): hero stares at trapped flattened slug embedded in Shell #3. |
| `6B_HEAVY_BACKPACK_PAYOFF` | `1237–1440` | `20.60–24.00` | Continuous studio payoff: hero hoists heavy 3-laptop backpack (`f1248`) & winces holding lower back (`f1326`). |

## 5. Broadcast Audio & Subtitle Gates (Locked)
- **Voiceover:** `en-US-BrianNeural`, waveform-anchored, `0.00–0.46s` speech-free for 0ms gunfire, `12.92–13.56s` speech-free for Shot 2, `18.10–18.40s` exact 300ms silence, VO ends `<= 22.92s` (`>= 1.08s` silent comedy hold).
- **Foley:** 100% real CC0 WAVs via `src/studio_sfx_engine.py` (`0` synth violations in `audit_sfx_script()`).
- **BGM:** Real FluidSynth MIDI (`audio/samples/bgm_laptops_v1.ogg`) with exact `0.00000` digital silence across `f1086–1104`.
- **Master Mix:** `-14.0 ± 0.15 LUFS`, True Peak `<= -1.5 dBFS`, `VO_SNR >= +6.0 dB`, `48 kHz` stereo, stems deleted post-master.
- **Subtitles:** `subtitles/subtitles.ass` (`1080×1920`, `Y=1510px`, `DejaVuSans-Bold.ttf`, 62px, 1–4 word Natural Sentence Case, drops `>= 1.08s` early).
