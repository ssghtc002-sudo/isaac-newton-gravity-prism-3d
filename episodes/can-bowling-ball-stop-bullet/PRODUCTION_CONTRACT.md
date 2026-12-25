# S3-15 — "Can a Bowling Ball Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `can-bowling-ball-stop-bullet`
- **SSOT Module:** [`src/p15_contract.py`](src/p15_contract.py) (`60 fps`, `1440f` = `24.00s`, `1080×1920` / 4K60 `2160×3840`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15 YES`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Creative DNA & Single-Scene Continuous World
1. **Lighting Mode:** Mode C/D Retro-Modern Bowling Alley (`brown_photostudio_02_4k.exr` / `studio_small_09_4k.exr` HDRI + warm `3200K` overhead lane pendants + magenta/cyan gutter neon accents + constant warm hero key/rim so both guns and hero face stay cleanly lit post-flash).
2. **Hero Pistol (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()` (`GOYAL S MO` embossed 100% in-world on slide).
3. **Hero Character:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair; standing behind ball shield at `Y = 1.180`, eyes `Z = 1.560` cleanly clear above `Z_BALL_TOP = 1.349`).
4. **Verified Ballistic Science:**
   - **USBC 15–16 lb Bowling Ball:** `218.3 mm` diameter (`R = 0.10915 m`), hard curved urethane/reactive coverstock (`~14 mm`) over a dense polyester/resin filler & solid high-density core.
   - **9×19mm FMJ (`~360 m/s`, `~490 J`):** Live range tests (Demolition Ranch, Edwin Sarkissian, Garand Thumb) confirm 9mm cracks the curved outer shell, penetrates `~4–6 cm` into the dense resin core, mushrooms, and **stops dead inside one ball**.
   - **5.56×45mm NATO Rifle (`~970 m/s`, `~1,750 J`):** Flies **nearly 3× faster** (`~2.7×`) with `~3.5×` kinetic energy. Rigid thermoset resin cannot flex at high strain rates — brittle radial fracture **explodes the ball clean in half**, blasting chunks down the lane.
5. **Hero Money-Shot:** In-place circular X-ray (`f942..1044`) cracking the rigid resin core → **exact 300 ms `0.00000` BGM silence (`f1044..1062`)** → `f1056` catastrophic cleave splitting the bowling ball cleanly in half → spinning left/right halves rolling down the maple lane to simultaneously knock down the **7–10 split** (`f1314`) → hero deadpan smirk (`f1369..1440`).

## 2. Locked Script (`71 words`, `24.00s` @ 60fps, `15/15` Checklist PASS)
1. *"Grab a bowling ball as a bullet shield. You'll actually survive."* (`0.46s–3.63s`, `0.00–0.46s` speech-free for 0ms 9mm blast)
2. *"A 9mm only cracks the hard curved shell. Inside, one dense resin core stops it dead."* (`3.90s–9.05s`)
3. *"But swap that pistol for a rifle, and you're done."* (`9.30s–11.44s`, followed by speech-free `11.44–12.50s` 5.56mm rifle blast!)
4. *"A rifle round flies nearly three times faster. That solid core can't flex fast enough."* (`12.50s–17.34s`)
5. *[Exact 300ms `0.00000` BGM silence `17.40–17.70s` | `ball_explode = 17.60s`]*
6. *"It explodes clean in half, blasting chunks down the lane."* (`17.74s–20.42s`)
7. *"Good news: both halves just picked up your split."* (`20.60s–22.55s`, followed by `1.45s` silent deadpan visual hold!)

## 3. Verified Real CC0 / Studio Master 3D Asset Sources (Zero Boxy `bmesh`)
| Asset | Verified Source / ID | Loader / Notes |
|---|---|---|
| Hero 9mm Pistol | `assets/goyal_zev_glock_master.blend` | `asset_bank.load_goyal_glock()` (`GOYAL S MO` slide) |
| Hero Character | `assets/goyal_hero_master.blend` | `bpy.data.libraries.load()` (197 bones, 20 FACS) |
| 5.56mm Rifle | Blendkit Free: **Modular M4 Rifle** (`46da008d-7f35-4c3a-830a-c8d44ec7d430`) / fallback **HK416 Rifle** (`1376bffe-3bb9-44ce-813a-84b62c944e06`) | `cc0_assets.load_blendkit_model()`, strip stray lights/cams |
| Bowling Ball | Blendkit Free: **Bowling Ball** (`0a8d56e6-19b9-4759-89ac-785ff7eabe7e`) / (`32dc55fd-9aef-4842-bb41-4939251b189a`) + Voronoi split halves (`studio_physics.shatter_mesh_voronoi`) | Solid core + glossy swirl urethane coverstock shader |
| Bowling Pins (7 & 10) | Blendkit Free: **Bowling Pin** (`fef908a0-f6cf-4386-849c-dcda8a9f21a7`) / (`5e6f2646-fc33-49b6-bb45-ff99e05c11f2`) | USBC `381 mm` tall, baked Bullet RigidBody pins |
| Ball Return / Alley Props | Blendkit Free: **Bowling ball return** (`0c835f9e-6c96-44ad-9433-1e4c7bf416cc`) | Background depth prop flanking approach |
| Oiled Maple Lane & Wood PBR | Poly Haven CC0: `wood_floor`, `wood_table_001`, `wood_cabinet_worn_long` (2K/4K Albedo/Rough/Normal) | `cc0_assets.build_pbr_material(..., box_projection=True)` |
| Alley HDRI IBL | Poly Haven CC0: `brown_photostudio_02` (4K `.exr`) / `studio_small_09` (4K `.exr`) | `cc0_assets.apply_hdri_world()` |

## 4. 12-Beat 9:16 Shot List & Audio Spec
- **Beats (`src/p15_contract.py`):** `1A_GLOCK_MACRO (1–76)` → `1B_HERO_SHIELD (77–174)` → `1C_9MM_CRACK_SHELL (175–396)` → `2_XRAY_9MM_STOP (397–558)` → `3_SWAP_RIFLE (559–702)` → `4A_RIFLE_BLAST (703–768)` → `4B_MACH_BULLET_CAM (769–912)` → `5A_XRAY_CORE_SNAP (913–1044)` → `5B_BALL_CLEAVE_EXPLODE (1045–1188)` → `6A_HALVES_ROLL_LANE (1189–1284)` → `6B_SEVEN_TEN_STRIKE (1285–1368)` → `6C_DEADPAN_PAYOFF (1369–1440)`.
- **Audio & Subtitles:** `en-US-BrianNeural` VO + 100% real CC0 Foley (`studio_sfx_engine`, 0 synth violations) + FluidSynth MIDI BGM (`audio/samples/bgm_bowling_v1.ogg`, exact 300ms `0.00000` silence `17.40–17.70s`) → mastered `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO >= +6.0 dB` over SFX; subtitles `1–4w` Natural Sentence Case at `Y = 1510 px` (`margin_v = 410`).
