# PRODUCTION CONTRACT — S3-05 `how-many-water-jugs-stop-bullet`

## 1. Zero-Clone DNA (LOCKED)
- **Episode Slug / Builder**: `how-many-water-jugs-stop-bullet` / `build_waterjugs_scene.py`
- **Format**: 9:16 Vertical (`1080×1920` QA / `2160×3840 @ 60 fps` Native 4K), **`24.50 s` (`TOTAL_FRAMES = 1470 @ 60 fps`)**
- **Lighting Mode**: **Mode C — Bright Sunlit Outdoor Desert Proving Range** — 4K `kloofendal_48d_partly_cloudy_puresky.exr` HDRI IBL + crisp `0.9°` desert sun key (`4.6` energy, warm `5400K`) throwing sharp sunlit shadows across a weathered timber & dark-steel dual-tier proving-range bench, `dirt_floor` 2K PBR desert ground, and rolling `rock_face_03` desert berms (`ZERO` muddy grey volume haze).
- **Hero Money-Shot**: Dual-tier vertical 9:16 comparison rack holding **2 parallel stacked rows of 6 crystal-clear 1-gallon PET water jugs** (Top Row = fast pointed copper **5.56mm NATO** rifle bullet, blue twist caps; Bottom Row = slower rounded copper **9mm FMJ** bullet, red twist caps). Top Row violently explodes Jugs #1–#2 via hydrodynamic cavitation and shatters the 5.56 into **16 tumbling copper/lead fragments** stopped dead inside Jug #2–#3 (leaving Top Jugs #4–#6 untouched), while Bottom Row shows the intact mushroomed 9mm gliding cleanly all the way into **Jug #5–#6** with sparkling sunlit water jets streaming out.
- **In-World Channel Branding**: Neutral matte brushed-silver 3D **`GOYAL S MO`** stenciled flush on the center dark-steel cross-rail between the two water-jug rows (`Emission = 0.0`, `|NDC X| <= 0.80`, `NDC Y >= -0.46`, ZERO 2D overlay).
- **Sonic Palette**: FluidSynth (`/usr/share/sounds/sf2/FluidR3_GM.sf2`) **driving outdoor test-range acoustic guitar, warm orchestral strings, muted bass & crisp percussion** in E minor (`audio/samples/bgm_how_many_water_jugs_stop_bullet.ogg`), featuring an exact **`300 ms` digital silence (`peak = 0.00000`)** across `f=564..582` (`9.40s..9.70s`) right before `"It doesn't."`.

---

## 2. Locked Verbatim Voiceover Script (`en-US-BrianNeural`, `rate=+0%`, `atempo = 1.000`)
> "A slow 9mm and a rifle bullet almost three times faster fire into two rows of water jugs. You'd expect the faster rifle bullet to go way deeper. It doesn't. Water is 800 times denser than air, so the faster a bullet hits it, the harder the water pushes back. The rifle round shatters inside the first few jugs—while the slower 9mm stays intact and punches straight through more."

- **Audio Master Spec**: `-14.00 LUFS` (`±0.15`), True Peak `<= -1.5 dBFS`, VO-over-SFX SNR `>= +6.5 dB`, `0` synthetic Foley violations (`100%` real CC0 studio WAVs via `studio_sfx_engine`), exact `300 ms` BGM silence (`peak = 0.00000`).
- **Subtitles**: Natural sentence case, 1–3 word single-line chunks (`DejaVuSans-Bold.ttf`, `62 px`, `MarginV=395` → `Y=1525 px`, zero dangling prepositions), dropping `> 1.2 s` before the silent sunlit finale.

---

## 3. Single-Scene Continuous World, Beats & Camera Plan
| Beat / Shot | Frames (`60fps`) | Time (`s`) | Camera & 9:16 Action |
|---|---|---|---|
| **Shot 1A: Macro Dual-Bullet Race** | `1..150` | `0.00..2.50` | `80→74mm, f/2.6` front-3/4 sunlit macro tracking BOTH fired bullets simultaneously: sleek pointed 5.56 spire (Mach bow-wave!) overtakes stubbier rounded 9mm FMJ right before front jugs. |
| **Shot 1B: Dual-Tier 6-Jug Reveal** | `151..384` | `2.52..6.40` | **Hard Cut (`f=150`)** to `46→42mm, f/3.8` sweeping front-3/4 wide revealing ALL 12 jugs in 2 vertical tiers (`GOYAL S MO` center rail legible): 5.56 slams Top Jug #1 (`f=185`), slower 9mm enters Bottom Jug #1 (`f=290`). |
| **Shot 1C: Cavitation Explosion Twist** | `385..618` | `6.42..10.30` | **Hard Cut (`f=384`)** to `64→56mm, f/3.4` tight dynamic push-in on Jugs #1–#3: massive silver-white cavitation bubble swells → **300ms silence (`f=564..582`)** → `"It doesn't."` erupts Top Jugs #1–#2 into split plastic walls & sparkling sunlit spray while 9mm glides calmly below. |
| **Beat 2: Hydrodynamic Drag & Shatter** | `619..1158` | `10.32..19.30` | **Hard Cut (`f=618`)** to `62→56mm, f/3.8` close-up translucent cutaway tracking Jugs #1–#4: cyan-amber hydrodynamic drag force rings hammer the supersonic 5.56 nose until it **shatters into 16 tumbling copper/lead fragments** (`f=996`) stopping inside Jug #2–#3 while intact 9mm glides smoothly past Jug #3–#4. |
| **Beat 3: 6-Jug Side-by-Side Payoff** | `1159..1470` | `19.32..24.50` | **Hard Cut (`f=1158`)** to `42→38mm, f/4.2` rising crane pullback showing ALL 6 jug pairs: Top Row exploded & stopped by Jug #2–#3 (Top Jugs #4–#6 untouched), Bottom Row intact mushroomed 9mm punching through Jug #5 into Jug #6 with sunlit water jets streaming out. |

---

## 4. Real Assets & QA Hero Frames
- **CC0 HDRI / 2K PBR**: `kloofendal_48d_partly_cloudy_puresky` (4K `.exr`), `dirt_floor`, `rock_face_03`, `brown_planks_03`, `metal_plate_02`, `Metal048B` (copper), `Metal032` (dark rack steel), `Metal009` (matte brushed-silver `GOYAL S MO` & lead), `Plastic013A` (cap roughness).
- **QA Hero Frames (`11` frames)**: `(36, 118, 220, 320, 490, 586, 760, 910, 1035, 1245, 1410)`.
