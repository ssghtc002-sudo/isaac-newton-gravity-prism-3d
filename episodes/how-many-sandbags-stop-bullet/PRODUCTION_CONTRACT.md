# S3-17 — "How Many Sandbags Stop a Bullet?" — Production Contract (V1 Master)

- **Episode Slug:** `how-many-sandbags-stop-bullet`
- **Status:** **Pre-Production + Broadcast Audio/Subtitles + SSOT Contract Ready → Next: Grey-Shader EEVEE Animatic**
- **SSOT Module:** [`src/p17_contract.py`](src/p17_contract.py) (`FPS = 60`, `TOTAL_FRAMES = 1440`, `24.00s`, `1080×1920`)
- **Checklists:** [`docs/SHORTS_SCRIPT_CHECKLIST.md`](../../docs/SHORTS_SCRIPT_CHECKLIST.md) (`15/15`) · [`docs/SHORTS_3D_QA_CHECKPOINTS.md`](../../docs/SHORTS_3D_QA_CHECKPOINTS.md) (`76` points)

## 1. Zero-Clone Creative DNA & Verified Ballistics
1. **Lighting Mode (Mode C — Outdoor Tactical Shooting Range):** Crisp golden-afternoon 4K `.exr` HDRI sky (`kloofendal_48d_partly_cloudy_puresky`) + sharp `0.8°` sun key (`5400K`) vs cool sky fill (`7600K`) + constant fill/rim so dark polymer slide (`GOYAL S MO`) stays crisp after every muzzle flash.
2. **Hero Gun (Permanent Studio Default):** **`GOYAL S MO` Custom ZEV/TTI Glock 9mm** loaded from `assets/goyal_zev_glock_master.blend` via `src/asset_bank.load_goyal_glock()`.
3. **Hero Actor:** Permanent **`assets/goyal_hero_master.blend`** (75k verts, 197 bones, 20 FACS, groomed hair; crouched behind the sandbag at `Y = 1.02m`, eyes peeking cleanly `45mm` above top until bag drains flat).
4. **Verified Science (US Army FM 5-103 / Box O' Truth / Granular Jamming Physics):**
   - Rigid clay brick (`compressive ~20 MPa`, zero tensile ductility) cannot dissipate localized impact shock — 9mm FMJ (`115gr @ ~350 m/s`) induces brittle tensile spalling and chips the face apart on repeated shots.
   - Loose dry quartz sand (`SiO2`, grain diameter `0.25–0.60 mm`, Mohs 7) stops 9mm FMJ in **4–6 inches (`~12.5 cm / 4.9 in`)** via **dynamic granular jamming**: grains lock into **branching force/friction chains** that redirect axial momentum laterally and dissipate kinetic energy through inter-granular friction rather than brittle fracture.
   - **Tactical Failure Mode:** Repeated rounds into the same burlap tear widen the hole so gravity drains loose sand out (`~2–3 s` rapid pour), collapsing the sandbag into an empty cloth sack with zero ballistic protection.
5. **Hero Money-Shot:** Continuous outdoor shooting bench with solid red brick pier (`X = -0.58m`) beside one plump `10.2 in` military burlap sandbag (`X = 0.00m`) → 72-seg optical circular X-ray cutaway filled with dense real quartz grains locking into glowing amber branching friction chains stopping the 9mm at `4.9 in` → exact `300ms` (`0.00000`) BGM silence pivot → 3-round burst ripping the same hole → golden quartz sand waterfall draining the bag flat → hero crouched behind an empty limp sack deadpan-glancing at the brick pier.

## 2. Verified Real CC0 Assets & PBR Sources (`src/cc0_assets.py` — ZERO Boxy `bmesh` Toys)
- **Studio Master Bank (`src/asset_bank.py`):**
  - Hero Gun: `assets/goyal_zev_glock_master.blend` (`load_goyal_glock()`) — `GOYAL S MO` embossed slide.
  - Hero Character: `assets/goyal_hero_master.blend` (pre-baked MPFB2 actor).
- **3D Models (Blendkit Free CC0 + Poly Haven CC0):**
  - Sandbag Base Mesh (Blendkit CC0): `Small burlap sack` (`b162f2bc-c966-4420-afc7-9d73aab6f3a1`), `Big burlap sack` (`a215f08f-250e-430a-b034-60f2e20dc47c`), `50kg burlap sacks of grain` (`4636c678-151c-444a-86ac-a1d21f477456`).
  - Range Bench & Tactical Props (Poly Haven CC0): `old_military_crate`, `wooden_crate_01`, `cement_bag`, `sand_rocks_small_01`.
- **2K/4K PBR Material Sets (Poly Haven + AmbientCG CC0, `box_projection=True`):**
  - Military Burlap / Hessian Weave: Poly Haven `hessian_380` (coarse outer bag, `Rough 0.88, Sheen 0.42`), `hessian_230` (inner seam/tie detail).
  - Red Clay Brick Pier: Poly Haven `red_brick_03` / `red_brick` (exterior mortared brick), AmbientCG `Bricks105` / `Bricks113A` (chipped terracotta fracture interior).
  - Loose Quartz Sand & Pour Stream: Poly Haven `sand_01` / `coast_sand_01`, AmbientCG `Ground054` / `Ground080` (granular quartz normal/roughness + specular micro-glint).
  - Outdoor Tactical Range Ground & Berm: Poly Haven `sandy_gravel_02`, `gravelly_sand`, `gravel_concrete_03`.
- **4K 32-Bit HDRI IBL:** Poly Haven `kloofendal_48d_partly_cloudy_puresky` (`4k.exr`).

## 3. Locked S3-17 Script (73 words, `15/15` Checklist PASS, `24.00s @ 60fps`)
1. *"A bullet cracks solid brick, yet one sandbag stops it dead."* (`0.46–3.66s`)
2. *"Stiff brick can't flex, so gunfire chips it apart."* (`3.76–6.22s`)
3. *"So how does soft sand stop a 9mm in inches?"* (`6.32–9.02s`)
4. *"Millions of loose quartz grains lock into branching friction chains."* (`9.12–12.06s`)
5. *"They spread energy sideways instead of shattering."* (`12.16–14.32s`)
6. *"There's one catch:"* (`14.42–15.36s`) → **`[300ms exact 0.00000 BGM silence: 15.40–15.70s]`** → *"keep shooting the same hole."* (`15.74–17.28s`)
7. *"Sand pours right out, draining your shield."* (`17.38–19.58s`)
8. *"Now you're hiding behind an empty sack, wishing you'd picked brick."* (`19.68–22.72s`) → **`[1.28s silent comedic hold: 22.72–24.00s]`**

## 4. 10-Beat Single-Scene Continuous Choreography (`1440f @ 60fps`, 1:1 `voice_manifest.json` Synced)
| Beat | Frames | Time (s) | Camera & Action |
|---|---|---|---|
| `1A_GLOCK_MACRO` | `1–72` | `0.00–1.20` | `66–70mm` macro `GOYAL S MO` Glock live fire (`f2`, `0ms` audio attack, speech-free `0.00–0.46s`). |
| `1B_BRICK_VS_BAG` | `73–216` | `1.22–3.60` | Front-3/4 bench stakes: red brick cracks (`f96`, `"brick"`) vs plump sandbag stops shot dead (`f172`, `"stops"`). |
| `1C_BRICK_CHIPS` | `217–378` | `3.62–6.30` | Tight 3/4 macro on rigid brick pier as rapid rounds (`f308, f336, f356`) chip Voronoi clay chunks. |
| `2_BULLET_CAM` | `379–540` | `6.32–9.00` | Shot on sandbag (`f384`) → 40° 3/4 Bullet-Cam + Mach cone tracking 9mm to burlap face (`f536`, cuts clean). |
| `3_XRAY_CHAINS` | `541–726` | `9.02–12.10` | `+X` 72-seg optical X-ray cutaway: dense quartz grains locking into glowing branching friction chains (`f632`). |
| `4_XRAY_STOP` | `727–864` | `12.12–14.40` | X-ray pulls slightly wider showing radial sideways energy dispersion; 9mm stops dead at `4.9 in` (`f828`). |
| `5_REPEAT_HOLE` | `865–1038` | `14.42–17.30` | `"There's one catch:"` → `300ms` exact silence (`f924–942`) → 3-round rapid burst (`f948, f976, f1004`) widens tear. |
| `6_SAND_POUR` | `1039–1176` | `17.32–19.60` | Macro torn burlap hole pouring steady golden sand waterfall (`f1044–1172`) as bag deflates flat. |
| `7A_EMPTY_SACK` | `1177–1296` | `19.62–21.60` | Front-3/4 reveal of hero crouched behind limp empty burlap sack over sand pile (`f1200`). |
| `7B_BRICK_GLANCE` | `1297–1440` | `21.62–24.00` | Deadpan side-eye glance (`f1308`, `"picked brick"`) toward chipped brick pier; silent hold (`22.60–24.00s`). |

## 5. Broadcast Audio & Pixel-Locked Subtitle Targets
- **VO:** `en-US-BrianNeural`, `0.00–0.46s` speech-free hook, `15.40–15.70s` exact `300ms` climax silence, `22.72–24.00s` silent finale.
- **SFX (`gen_sfx.py`):** 100% real CC0 WAVs (`assets/sfx_library/` via `studio_sfx_engine`), `0` AST synth violations.
- **BGM (`gen_bgm.py`):** FluidSynth (`FluidR3_GM.sf2`) tactical pizzicato/percussion/cello score cached to `audio/samples/bgm_sandbags_v1.ogg`, exact `300.0ms` (`0.00000` peak) silence `f924–942`.
- **Master (`master_audio.wav`):** `-14.0 ± 0.15 LUFS`, `TP <= -1.5 dBFS`, `VO >= +6.0 dB` over SFX, `24.0000s @ 48 kHz`.
- **Subtitles (`subtitles/subtitles.ass`):** `DejaVuSans-Bold.ttf`, `62 px`, `MarginV = 410` (`Y = 1510 px`), 1–4 word Natural Sentence Case, `#FFFFFF` + `3.5 px` `#000000` outline, drop by `22.72s`.
