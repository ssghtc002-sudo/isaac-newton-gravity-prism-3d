# S3-21 — "Can a Nokia 3310 Really Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `can-nokia-3310-stop-bullet`
- **Status:** **Pre-Production + Broadcast Audio & Contract LOCKED — Ready for Modal EEVEE Animatic**
- **SSOT Module:** [`src/p21_contract.py`](src/p21_contract.py) (`FPS = 60`, `TOTAL_FRAMES = 1440`, `24.00s`, zero-`bpy`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

---

## 1. Zero-Clone Creative DNA & Verified Ballistics
1. **Lighting Mode:** Mode C/D Ballistic Workshop Lab — Poly Haven 4K `.exr` HDRI (`empty_workshop`, `studio_small_09` studio metal bounce) + warm `2800K` articulated desk task lamp (`desk_lamp_arm_01`) vs cool `6200K` skylight rim + constant nocturnal key/rim on the Glock slide so post-flash frames stay razor-sharp.
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`, clamped to a steel test-bench rest on the workbench (`Z_LINE = 1.125 m`, `Y_MUZZLE = -1.250 m`).
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair) behind the ballistic bench operating the vice and lifting untouched Phone #4 in the payoff.
4. **Verified Science & Dimensions:**
   - Real Nokia 3310 (2000): **`113 mm (H) × 48 mm (W) × 22 mm (D)`** (`0.048 × 0.022 × 0.113 m`). Internal 22 mm stack: `3.0 mm` polycarbonate faceplate + `3.5 mm` monochrome LCD/keypad/stamped stainless-steel inner mid-frame + `3.0 mm` multi-layer fiberglass PCB + `9.5 mm` dense metal-cased BMC-3 NiMH battery pack + `3.0 mm` rear polycarbonate cover.
   - Real live-range tests (FullMag / DemolitionRanch / Edwin Sarkissian) confirm a **115gr 9×19mm FMJ (~355 m/s)** punches clean through **1 Nokia 3310**, shredding its polycarbonate shell, PCB, and battery. Clamped **4 tight**, layered shells and dense NiMH batteries mushroom/flatten the copper-lead tip while stamped steel mid-frames spread the wider load, **stopping the mangled bullet dead inside Phone #3** so **Phone #4 stays untouched and boots up at full battery**.
5. **Hero Money-Shot:** 64 mm circular optical X-ray cutaway (`+X` side, L-to-R continuity) through the tight 4-Nokia stack as polycarbonate shells and dense batteries flatten the spinning 9mm nose and steel mid-frames spark and bend, wedging the mushroomed slug dead inside Phone #3 (`300 ms` exact `0.00000` digital BGM silence) → hero lifts untouched Phone #4 as its iconic backlit green monochrome LCD boots up with full 4-bar battery.

---

## 2. Locked Script (`docs/bullet_vs_series_scripts.md` S3-21 — 70 words, 24.00s @ 60 fps)
1. *"A 9mm punches clean through a Nokia 3310."*
2. *"Despite the legend, one phone just won't stop it."*
3. *"It shreds the thick plastic shell and circuit board."*
4. *"Now rewind, and stack four Nokias tight."*
5. *"Layered shells and dense batteries flatten the bullet's tip."*
6. *"Steel frames spread that wider punch, killing its speed."*
7. *"Inside phone three, the mangled bullet stops dead."*
8. *"And phone four? It's untouched and boots up with full battery."*

---

## 3. Verified Real 3D Asset & CC0 PBR Sources (ZERO Boxy `bmesh` Toys)
| Role | Source / Loader (`src/cc0_assets.py` / `src/asset_bank.py`) | Verified Asset ID / Path | Notes |
|---|---|---|---|
| **Nokia 3310 Hero Prop (×4)** | Blendkit (`load_blendkit_model`) | `63808777-3a75-430f-88a2-b767b64bc5e0` (`Nokia 3310`, 15,647 faces) | Normalize to exact `48×22×113 mm`; pair with CNC-cutaway interior layers (PCB, NiMH battery, steel frame) for X-ray & Voronoi shatter |
| **Hero 9mm Pistol** | Studio Master (`load_goyal_glock`) | `assets/goyal_zev_glock_master.blend` | Pre-embossed `GOYAL S MO` ZEV/TTI Glock 9mm |
| **Hero Actor** | Studio Master (`bpy.data.libraries.load`) | `assets/goyal_hero_master.blend` | Pre-baked MPFB2 actor (jet-black pupil bypass, warm skin, groomed hair) |
| **Ballistic Workbench** | Poly Haven CC0 (`load_polyhaven_model`) | `wooden_table_02` | Heavy timber bench top seated at `Z_BENCH = 0.880 m` |
| **Clamping Bench Vice** | Poly Haven CC0 (`load_polyhaven_model`) | `bench_vice_01` | Cast-iron machinist vice bolted flush at `Z = 0.880 m`, clamping lower `26 mm` of Nokia(s) |
| **Workshop Task Lamp** | Poly Haven CC0 (`load_polyhaven_model`) | `desk_lamp_arm_01` | Practical `2800K` articulated workshop lamp at `(-0.68, -0.18, 0.880)` |
| **4K HDRI IBL** | Poly Haven CC0 (`apply_hdri_world`) | `empty_workshop` (primary), `studio_small_09` (fallback) | Real 32-bit `.exr` reflections for Glock steel, Nokia acrylic lens & vice iron |
| **Workbench / Wall PBR** | Poly Haven CC0 (`build_pbr_material`) | `wood_table_worn`, `metal_plate`, `concrete_floor_worn_001` | 2K/4K Albedo/Roughness/NormalGL/AO, `box_projection=True` |
| **Shell / Frame PBR** | AmbientCG CC0 (`build_pbr_material`) | `Plastic013A`, `Plastic010`, `Plastic006`, `Metal064`, `Wood097` | Polycarbonate VDI-30 matte shell, silver bezel, brushed stainless mid-frame |

---

## 4. Beat Sheet, Audio & Subtitle Lock (`FPS = 60`, `1440f = 24.00s`)
| Beat | Frames | Time (s) | Visual Action & 9:16 Camera | VO / Audio Lock |
|---|---|---|---|---|
| **1A `1A_GLOCK_MACRO`** | `1–78` | `0.00–1.30` | Live Frame-1 ZEV Glock macro fire (`GOYAL S MO` slide recoil, 3-shell amber plume, brass) | `0.00–0.46s` speech-free 0ms 9mm crack → VO `b1a_hook` starts `0.46s` |
| **1B `1B_SINGLE_NOKIA_STAKES`** | `79–192` | `1.32–3.20` | Front-3/4 single Nokia 3310 clamped in `bench_vice_01`, green LCD lit, hero steps clear | VO `b1a_hook` finishes |
| **1C `1C_SINGLE_SHRED`** | `193–348` | `3.22–5.80` | `single_nokia_hit = f216` (`3.60s`): 9mm punches clean through 1 Nokia; polycarbonate, PCB & sparks blast out rear | VO `b1b_legend` |
| **2 `2_PCB_SHRED_MACRO`** | `349–488` | `5.82–8.13` | Tight macro orbit across shattered green PCB, copper traces & shredded thick plastic shell | VO `b1c_shreds` (`5.84–8.09s`) |
| **3A `3A_REWIND_TRACK`** | `489–542` | `8.15–9.03` | Coaxial time-rewind (`f491..540`): debris & bullet snap back into Glock muzzle | VO `b2_rewind_stack` ("Now rewind,") |
| **3B `3B_FOUR_NOKIA_STACK`** | `543–642` | `9.05–10.70` | Elevated front-3/4: 4 Nokias slide onto bench vice & clamp rock-solid zero-gap (`stack_lock = f616`) | VO ("and stack four Nokias tight.", `f543..611`) |
| **4A `4A_SHOT2_BULLET_CAM`** | `643–708` | `10.72–11.80` | `shot2_fire = f646` (`10.77s`) → 3/4 Bullet-Cam (`d(cam-bullet)/df == 0`) with Mach cone clearing Phone #1 by `>= 0.25 m` | Speech-free gunfire & Bullet-Cam (`10.19–11.16s`) |
| **4B `4B_XRAY_SHELLS_BATT`** | `709–832` | `11.82–13.87` | 64 mm circular X-ray (`+X` side, `stack_entry = f712`): shells & dense NiMH batteries flatten 9mm tip | VO `b3_shells_batt` (`11.16–13.73s`) |
| **4C `4C_XRAY_STEEL_FRAMES`** | `833–988` | `13.88–16.47` | X-ray continues through stamped steel mid-frames (`f842`) sparking & spreading widened slug, killing speed | VO `b4_steel_frames` (`13.88–16.31s`) |
| **5 `5_PHONE3_DEAD_STOP`** | `989–1146` | `16.48–19.10` | Macro silhouette of Phone #3 rear spine denting `1.8 mm` short of Phone #4 as mangled slug wedges dead (`f1110`) | VO `b5a_phone3` → **`300ms` `0.00000` BGM silence (`18.30–18.60s`)** → VO `b5b_stops_dead` |
| **6A `6A_PHONE4_REVEAL`** | `1147–1224` | `19.12–20.40` | Front-3/4 bench reveal: hero opens vice & lifts untouched Phone #4 (`f1168`) clear from smoking Phones #1–#3 | VO `b6a_phone4` (`19.46–20.12s`) |
| **6B `6B_PHONE4_BOOT_MACRO`** | `1225–1338` | `20.42–22.30` | Hero macro of pristine Phone #4 backlit green LCD booting up (`boot_chime = f1268`) with full 4-bar battery | VO `b6b_boots_up` (`20.30–22.32s`, subtitles end `22.30s`) |
| **6C `6C_HERO_SMIRK_HOLD`** | `1339–1440` | `22.32–24.00` | Front-3/4 hero deadpan nod/smirk holding glowing full-battery Nokia 3310 (`1.70s` clean silent finale, zero CTA) | Silent acoustic settle + soft workshop room tone |

---

## 5. Broadcast Audio & Pixel-Locked Subtitle Gates
- **Voice:** `en-US-BrianNeural`, `48 kHz`, waveform-anchored, `0.00..0.46s` speech-free, `max_atempo <= 1.18`, zero overlap (`>= 40 ms` gap).
- **Foley (`audio/gen_sfx.py`):** 100% real CC0 WAVs via `src/studio_sfx_engine.py`, **0 `audit_sfx_script()` violations**.
- **BGM (`audio/gen_bgm.py`):** FluidSynth MIDI (`/usr/share/sounds/sf2/FluidR3_GM.sf2`) → cached `audio/samples/bgm_nokia_v1.ogg` (taut industrial pizzicato/synth-bass/strings + playful retro-bell motif on Phone #4 boot-up, exact **`300 ms` `0.00000` digital silence** `f1098..1116`).
- **Master (`audio/output/master_audio.wav`):** Exact `24.0000s`, **`-14.0 ± 0.15 LUFS`**, **`TP <= -1.5 dBFS`**, **`VO_SNR >= +6.0 dB`**, temporary `*_stem.wav` deleted automatically.
- **Subtitles (`subtitles/subtitles.ass`):** `1080×1920`, `Y = 1510 px` (`margin_v = 410`), `DejaVuSans-Bold.ttf`, `62 px`, Natural Sentence Case, `1–4` words/single line, `#FFFFFF` + `3.5 px` `#000000` outline, subtitle-free during `0.00–0.46s`, `18.30–18.60s` silence, and final `>= 1.45s` hold.
