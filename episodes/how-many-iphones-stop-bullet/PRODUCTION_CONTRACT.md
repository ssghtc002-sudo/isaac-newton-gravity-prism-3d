# PRODUCTION CONTRACT — S3-09 `how-many-iphones-stop-bullet`

## 1. Zero-Clone DNA (LOCKED)
- **Episode Slug / Builder**: `how-many-iphones-stop-bullet` / `build_iphones_scene.py`
- **Format**: 9:16 Vertical (`1080×1920` QA / `2160×3840 @ 60 fps` Native 4K), **`20.00 s` (`TOTAL_FRAMES = 1200 @ 60 fps`)**
- **Lighting Mode**: **Mode B Bright Clinical Ballistic Tech Lab** — 4K `hospital_room_2.exr` HDRI IBL + crisp `6000K` overhead softbox (`visible_glossy=False`) + powder-blue lower bounce fill (`p50 ~0.64, p05 >= 0.28`) + `8000K` cool edge rims.
- **Hero Money-Shot**: Mushroomed 9mm FMJ bullet dead-stopped embedded inside **Phone #5** (with Phones #6–#7 untouched and glowing), followed immediately by the thermal-runaway twist where punctured silver-black lithium-ion pouch batteries inside Phones #1–#4 visibly swell, hiss orange-amber sparks, and erupt into multi-shell feathered organic grey-white smoke plumes.
- **In-World Channel Branding**: Physical CNC-engraved 3D **`GOYAL S MO`** plate flush on the front anodized side rail of the 7-phone test rack (`|NDC X| <= 0.82`, `NDC Y >= -0.46`, ZERO 2D overlay).
- **Sonic Palette**: FluidSynth (`/usr/share/sounds/sf2/FluidR3_GM.sf2`) **crisp synth-marimba pulse + glass harp + tense sub bass** in D minor with exact **`350 ms` digital silence (`peak = 0.00000`)** across `f=810..831` (`13.50s..13.85s`) right as the bullet stops inside Phone #5.

---

## 2. Locked Verbatim Voiceover Script (`en-US-BrianNeural`, `atempo = 1.000`)
> "A bullet slams into a row of iPhones. Phone one shatters instantly. Inside each phone, the bullet has to tear through glass, aluminum, and a dense lithium battery. Every phone steals more speed until the bullet finally stops inside phone five. Then the punctured batteries begin to hiss, swell, and burst into smoke."

- **Audio Master Spec**: `-14.00 LUFS` (`±0.15`), True Peak `<= -1.5 dBFS`, VO-over-SFX SNR `>= +6.5 dB` (`+18.75 dB` achieved), `0` synthetic Foley violations (`100%` real CC0 studio WAVs via `studio_sfx_engine`).
- **Subtitles**: Natural sentence case, 1–3 word single-line chunks (`DejaVuSans-Bold.ttf`, `62 px`, `MarginV=395` → `Y=1525 px`), ending at `18.25 s` (`1.75 s` clean visual finale).

---

## 3. Single-Scene Continuous World, Beats & Camera Plan
| Beat / Shot | Frames (`60fps`) | Time (`s`) | Camera & 9:16 Action |
|---|---|---|---|
| **Shot 1A: Macro OLED Impact** | `1..78` | `0.00..1.30` | `85mm, f/2.1–2.2` front-3/4 macro of 9mm slamming into Phone #1's glowing OLED screen (`f=24`); instant diamond spiderweb glass fracture & shards exploding outward. |
| **Shot 1B: 7-Phone Row Reveal** | `79..246` | `1.32..4.10` | **Hard Cut (`f=78`)** to `50–53mm, f/3.2` Side-3/4 revealing all 7 iPhones in the CNC rack (`GOYAL S MO` legible) as Phones #1 → #2 shatter sequentially (`f=178, 216`). |
| **Beat 2: Side Cutaway Dive** | `247..564` | `4.12..9.40` | **Hard Cut (`f=246`)** to `65–68mm, f/4.0` in-place side cutaway inside Phones #2–#4 showing glowing highlighted sandwich layers: cyan front glass (`f=390`) → brushed silver aluminum mid-frame (`f=430`) → amber dense lithium pouch battery (`f=486`). |
| **Beat 3: Decel & Dead Stop #5** | `565..864` | `9.42..14.40` | Continuous tracking glide (`65→55mm, f/3.6`) as bullet mushrooms through Phone #4 (`f=605`) and grinds to a dead stop inside **Phone #5** (`f=815`, 350ms BGM silence `f=810..831`), with Phones #6–#7 pristine. |
| **Beat 4: Thermal Runaway Twist** | `865..1200` | `14.42..20.00` | **Hard Cut (`f=864`)** to rising 3/4 clinical wide (`48→44mm, f/3.6–3.8`): punctured batteries inside Phones #1–#4 hiss amber sparks (`f=976`), visibly swell (`f=1004`), and erupt into multi-shell feathered organic grey-white smoke plumes (`f=1042..1200`). |

---

## 4. Real Assets & QA Hero Frames
- **GLB Assets (`assets/`)**: `bullet_9mm_parabellum.glb`, `pistol_glock_9mm.glb`, `high_speed_camera.glb`.
- **CC0 HDRI / 2K PBR**: `hospital_room_2` (4K `.exr`), `Metal009` (titanium/aluminum), `Metal048B` (9mm copper), `Metal032` (anodized CNC rack & lithium pouch), `concrete_floor_02` (clinical ballistic optical bench).
- **QA Hero Frames (`11` frames)**: `(24, 56, 152, 310, 404, 444, 496, 630, 818, 1020, 1130)`.
