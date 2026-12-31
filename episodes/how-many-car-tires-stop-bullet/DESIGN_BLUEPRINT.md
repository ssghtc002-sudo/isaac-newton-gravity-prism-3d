# S3-29 — "How Many Car Tires Stop a Bullet?" — Design Blueprint (V7 Master)

- **Slug:** `how-many-car-tires-stop-bullet` · **Format:** `1080×1920` (4K60 `2160×3840`), `FPS = 60`, `TOTAL_FRAMES = 1320` (`22.00s`)
- **Studio Masters:** `assets/goyal_zev_glock_master.blend` (`GOYAL S MO` ZEV/TTI 9mm) · `assets/goyal_hero_master.blend` (`rugged_chestnut_3day` + `workshop_shirt`)
- **Standards:** 0% X-ray (100% solid physical half-section tire-tread cutaway) · Zero-gap S3-01 V38 Bullet-Cam · Dead-center V7 3D forehead bullet-hole climax (`src/studio_v7_headhole.py`)

---

## 1. Verified Tire Dimensions & Ballistic Physics
- **Passenger Car Tire (`225/55R17`):** **`680 mm` OD** (`R = 340 mm`), **`225 mm` tread/section width**, `17"` (`431.8 mm`, `R = 215.9 mm`) 5-spoke alloy rim, `124 mm` sidewall height, inflated to **`32 PSI` (`220 kPa`)** on Act-1 wheel.
- **Sidewall vs. Tread Cross-Section:**
  - **Thin Sidewall (`8 mm`):** Flexible vulcanized rubber + 2-ply polyester radial cord — **zero steel belts**.
  - **Thick Tread Crown (`16 mm`):** `8.5 mm` deep directional tread blocks + `2.5 mm` undertread + **dual cross-angled braided steel-wire belts (`±22°`)** + 2-ply polyester carcass + `2 mm` butyl inner liner.
- **Verified 9mm Ballistics (`115gr 9×19mm FMJ`, `Ø 9.02 × 15.5 mm`, `~355 m/s`, `470 J`):**
  1. **1 Inflated Tire (Sidewall Shot):** 9mm punches cleanly through **BOTH thin `8 mm` polyester sidewalls** with minimal deceleration, violently rupturing the `32 PSI` chamber into an explosive pressurized air blowout, rubber dust plume, and rapid hiss-deflation.
  2. **3 Steel-Belted Treads Inline:** Rotating tires tread-first forces the slug through stacked `16 mm` steel-belted walls (`6` walls total). Elastic rubber compresses behind the nose while **high-tensile braided steel cords peel, tear, and wrap around the copper jacket**, yawing & tumbling the 9mm end-over-end (`0° → 35° → 78°`) until tangled steel wire & rubber drag trap it dead inside **Tire #3** (`5th` tread wall; rear of Tire #3 untouched).

---

## 2. Auto Garage Bay Set, Lighting & Day-1 Cinema PBR
- **Environment (`Mode C/D` Auto Garage Bay, `X = ±2.80 m`, `Y = -2.60..+3.20 m`, `Z = 0.00..3.25 m`):**
  - **4K 32-Bit HDRI IBL:** Poly Haven **`skylit_garage_4k.exr`** (`strength = 0.68`, `rot_z = 145°`; `aircraft_workshop_01` fallback).
  - **Key/Fill Motivation:** **`2900K` warm shop work light** (overhead bay pendant + articulated shop lamp) vs. **`6200K` cool overhead garage skylight** (`4:1` contrast) + constant Glock key/rim + `SpecStrip` (zero post-flash blackout) + off-axis 10:30 `LL_P29_EyesOnly` pinpoint catchlight (`95W`, `0.032 m`).
  - **Set Dressing (CC0 Models + 2K/4K PBR, `box_projection=True`):** Speckled **epoxy shop floor** (`Z = 0.000 m`, `Rough 0.28–0.42`), **red rolling tool chest** (`(-1.35, 2.15, 0.0)`), **two-post hydraulic lift posts** in soft bokeh BG (`(±1.48, 2.55, 0.0)`), heavy welded steel tire test cradle (`Z_CRADLE = 0.780 m`), pneumatic impact wrench & oil drain pan.
- **Hero Materials (100% Local-Space `TexCoord(object=root).Object`):**
  - **Vulcanized Carbon-Black Rubber:** Base linear `(0.014, 0.014, 0.015)`, **`Roughness = 0.72`**, **`Diffuse Roughness = 0.78`** (powdery matte Oren-Nayar scatter), `Spec IOR = 0.34`, deep sculpted tread blocks/sipes + sidewall ribs + fine vulcanized mold bump.
  - **17" Alloy Wheel Rim (Act-1):** 5-spoke machined aluminum (`Metallic = 0.96`, `Rough = 0.19`, `Aniso = 0.50`), lug nuts, brass valve stem.
  - **Exposed Braided Steel Belt Wires:** **`Metallic = 1.0`**, `Rough = 0.16`, `Aniso = 0.65`, bright steel `(0.76, 0.78, 0.82)` multi-strand helical bundles that fray, kink, and coil visibly around the tumbled copper slug.
  - **Hero Actor (`assets/goyal_hero_master.blend`):** **`rugged_chestnut_3day`** archetype (`studio_v5_character.py`), **dark-blue mechanic button-up shirt** (`workshop_shirt`, linear `(0.024, 0.044, 0.082)`, `Rough 0.82–0.90`, `Sheen 0.48`, hybrid flush collar), dark work jeans/boots, jet-black pupil bypass, warm Random-Walk SSS skin, somatic blinks (`3f/5f`).

---

## 3. Exact Collinear Act-1 Coordinates & 3-Tire Layout (`<= 1 mm` Ray Lock)
| Landmark / Prop | Exact World Coordinates `(X, Y, Z)` (m) | Ballistic / Mechanical Alignment |
|---|---|---|
| **Glock Root & Muzzle** | Root `(0.000, -1.427, 1.072)`, `RotZ = +90°`; **`P_muzzle = (0.000, -1.350, 1.120)`** | Horizontal collinear bore along `+Y` (`Z_LINE = 1.120 m`, `<= 0.1 mm` ray error) |
| **Act-1 Inflated Tire (`32 PSI`)** | Hub `(0.000, +0.250, 0.850)` (axis `+Y`, bottom `Z = 0.510 m`) | Upper sidewall `r = +0.270 m` hits **`Z_LINE = 1.120 m`** dead-center between rim (`0.216 m`) & tread (`0.324 m`); Entry `Y = +0.1375`, Exit `Y = +0.3625` |
| **Act 2–4 Three Tires (Edge-On)** | Centers **`(0.0, -0.020, 1.120)`**, **`(0.0, +0.660, 1.120)`**, **`(0.0, +1.340, 1.120)`** | Axes along `X`, unmounted `680 mm` OD resting on steel cradle (`Z = 0.780 m`), zero-gap tread seams at `Y = +0.320` & `+1.000 m` |
| **Cutaway Dead Stop (`Y_STOP`)** | **`(0.000, +1.014, 1.120)`** (inside Tire #3 entry tread, `14 mm` deep) | Frames Tire #2 rear + Tire #3 front double-tread seam (`Y = 0.96..1.05 m`) in one tight solid half-section macro |
| **Hero Actor & Forehead Target** | Feet `(0.000, +1.960, 0.000)` facing `-Y`; **Eyes `(0.000, +1.905, 1.615)`**, **Forehead `(0.000, +1.875, 1.640)`** | Stands behind Tire #3 rear tread (`Y = +1.680 m`); crown `Z = 1.750 m` (`NDC Y <= 0.88`) |

---

## 4. 100% Solid Physical Half-Section Tire-Tread Cutaway (Beat 4B–4C)
- **Zero Translucent X-Ray:** Uses binary local-space `+X > +0.002 m` CNC half-section clip (`p21_v7_teardown.py` pattern) active ONLY during `f697..1014`, capped with solid beveled vulcanized rubber walls, polyester plies, butyl inner liner, and **3D helical dual braided steel-wire belt layers** (`Metallic = 1.0`).
- **Tactile Kinetic Destruction:** `1.70×` golden-copper 144-seg ribbed 9mm slug rips through Tire #2's rear tread (`Y = 0.984..1.000`), snapping steel belt strands that whip and coil tight around the yawing copper nose (`0° → 78°` tumble) with rubber crumbs + amber metallic sparks, wedging dead `14 mm` inside Tire #3's front tread (`Y = +1.014 m`).
- **Calibrated Macro Cavity Lights (Zero `+4 EV` Wash):**
  - `L_P29_CutawayKey`: **`1.8 W`**, `3400K`, `AREA 0.22×0.16 m`, `vis_glossy = False`, soft rubber-cavity modeling.
  - `L_P29_SteelWireRim`: **`1.6 W`**, `4800K`, `AREA 0.06×0.26 m`, `vis_glossy = True`, `diff = 0.05, spec = 1.60` (makes braided steel cords glint sharply against matte black rubber).
  - `L_P29_BulletRim`: **`2.4 W`**, `3100K`, parented to `BulletTrackRoot`, light-linked `LL_P29_BulletOnly`.

---

## 5. Locked Script Draft (71 Words, `15/15` Gate) & 10-Beat Choreography (`1320f = 22.00s`)
> *"A 9mm punches straight through both sidewalls of a car tire. The thin rubber has zero steel, blowing out all thirty-two PSI instantly. Rewind, and line up three tires tread-first. Now the bullet hits thick rubber backed by braided steel wire belts. Those steel cords peel, snag, and wrap around the spinning slug. Forced sideways into a violent tumble, it stops dead inside tire three. Safe behind rubber—just watch your head."*

| Beat | Frames (`60fps`) | Time (s) | Camera & Visual Action |
|---|---|---|---|
| `1A_GLOCK_BULLETCAM` | `1–68` | `0.00–1.13` | `0.00–0.46s` speech-free 0ms Glock fire (`f2`, recoil `k1`, brass) → `f12..22` whip → rear-3/4 Bullet-Cam (`31mm, f/5.6`) |
| `1B_SIDEWALL_PUNCH` | `69–174` | `1.15–2.90` | Collinear punch cleanly through front (`f86`) & rear (`f112`) thin `8 mm` sidewalls of 17" alloy-mounted tire |
| `1C_BLOWOUT_BLAST` | `175–318` | `2.92–5.30` | Violent `32 PSI` pressurized air blowout (`f182`): billowing rubber-dust shock cone, flapping sidewall tear, rapid deflation |
| `2_REWIND_ROTATE` | `319–408` | `5.32–6.80` | `-4.5°` banked coaxial rewind (`f322..396`) snapping bullet & rubber back into Glock muzzle |
| `3_THREE_TIRES_LOCK` | `409–588` | `6.82–9.80` | Elevated front-3/4 garage reveal: 3 unmounted 225/55R17 tires slam tread-to-tread into steel cradle (`lock = f552`) |
| `4A_SHOT2_BULLETCAM` | `589–696` | `9.82–11.60` | Shot 2 (`f592`) → `10f` whip into Bullet-Cam (`f602..696`) racing into Tire #1's grooved `16 mm` tread crown |
| `4B_CUTAWAY_WIRE_SNAG` | `697–852` | `11.62–14.20` | `+X` solid half-section cutaway (`f/16`, `1.8W/1.6W` lights): dual braided steel belts peel, spark & wrap around spinning slug |
| `4C_TUMBLE_DEAD_STOP` | `853–1014` | `14.22–16.90` | Forced `78°` tumble across Tire #2/Tire #3 seam; **`300 ms` `0.00000` BGM silence (`f960..978`)** → slug stops dead at `Y = +1.014` (`f972`) |
| `5A_HERO_RELIEF` | `1015–1128` | `16.92–18.80` | Direct-cut zero-filler payoff (`1.88s`): mechanic hero behind Tire #3 pats untouched rear tread with relieved smirk |
| `5B_V7_HEADSHOT_CLIMAX` | `1129–1320` | `18.82–22.00` | Stray round (`f1132`, impact `f1136`): **dead-center V7 3D see-through forehead tunnel** (`studio_v7_headhole.py`), centered straight-back recoil, `38..68 mm` raycast-clamped close-up (`START` blur), `18W` flash (zero whiteout), sparks + curling smoke, Tire #3 visible below |

---

## 6. Broadcast Audio, Subtitles & QA Lock
- **Audio (`48 kHz`, `-14.0 ± 0.15 LUFS`, `TP <= -1.65 dBTP`, `0.00000` floor):** `en-US-BrianNeural` VO (`>= +6 dB` over SFX, `0.00–0.46s` speech-free); 100% real CC0 Foley via `studio_sfx_engine.py` (0 synth violations: 9mm crack, pressurized tire blowout hiss, rubber thumps, wire-snap metallic twangs, shock climax hit); Mixkit Free License Pro BGM (`studio_pro_bgm.py`) with exact `300 ms` (`0.00000`) silence at `f960..978`.
- **Subtitles (`subtitles/subtitles.ass`):** `Y = 1510 px` (`MarginV = 410`), `62 px` `DejaVuSans-Bold.ttf`, Natural Sentence Case, 1–4 words/line, `#FFFFFF` + `3.5 px` `#000000` outline, drops `>= 1.0s` before final frame (`<= 20.5s`).
- **QA Gates:** `verify_framing.py` (`100% PASS`) + `<1s` local probes (`P1–P5`, collinear `<= 1 mm` ray check, `f=TOTAL_FRAMES` inclusive visibility check) + Modal Dual QA + mandatory `qa_full_video_5s.py` 100%-frame 5s contact sheets (`0 P0`, `0 P1`).
